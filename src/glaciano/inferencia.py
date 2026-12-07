# -*- coding: utf-8 -*-
"""
Motor de inferência preditiva do 17-Fase 4.

Funções puras. As decisões científicas — método de correção, família, réplicas,
nível de confiança, piso do bloco — entram como ARGUMENTO, lidas do config pelo
chamador. Congeladas em 09/09/2026.

A UNIDADE TEMPORAL É A SEMANA, nunca a linha FII×semana. Para cada modelo ×
referência × target × horizonte constrói-se

    d_t = média transversal entre FIIs [ erro_modelo² − erro_referência² ]

no suporte PAREADO daquela semana, e só então as janelas OOS são concatenadas
cronologicamente. Aplicar Diebold-Mariano às centenas de milhares de linhas como
se fossem uma série temporal seria PSEUDORREPLICAÇÃO: milhares de observações
transversais tratadas como independentes no tempo, produzindo estatística
inflada com aparência de rigor.

Politis-White é implementado aqui em vez de importado para não acrescentar
dependência ao ambiente congelado.
"""
from __future__ import annotations

from typing import Any, Dict, Tuple

import numpy as np
import pandas as pd
from scipy import stats


# ------------------------------------------------------------ diferencial

def serie_dt(pred_modelo: pd.DataFrame, pred_ref: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
    """
    Série semanal do diferencial de perdas quadráticas, em suporte pareado.

    Devolve (d_t indexado por semana, diagnóstico). O suporte é a interseção
    (FII, week) com y_pred finito nos DOIS lados — comparar perdas calculadas
    sobre conjuntos diferentes não é comparação pareada.
    """
    a = pred_modelo.set_index(["FII", "week"])
    b = pred_ref.set_index(["FII", "week"])
    a = a[np.isfinite(a.y_true) & np.isfinite(a.y_pred)]
    b = b[np.isfinite(b.y_true) & np.isfinite(b.y_pred)]
    comum = a.index.intersection(b.index)
    a, b = a.loc[comum], b.loc[comum]
    if not np.allclose(a.y_true.values, b.y_true.values):
        raise SystemExit("y_true difere entre modelo e referência no suporte pareado")

    perda = pd.DataFrame({
        "week": a.index.get_level_values("week"),
        "d": (a.y_pred.values - a.y_true.values) ** 2
             - (b.y_pred.values - b.y_true.values) ** 2})
    d = perda.groupby("week", sort=True).agg(d_t=("d", "mean"),
                                             n_fundos=("d", "size")).reset_index()
    diag = {
        "n_obs_pareadas": int(len(a)),
        "n_semanas": int(len(d)),
        "semanas_duplicadas": int(d.week.duplicated().sum()),
        "ordem_temporal_estrita": bool(d.week.is_monotonic_increasing
                                       and d.week.is_unique),
        "d_t_nao_finito": int((~np.isfinite(d.d_t)).sum()),
        "n_fundos_mediana": int(d.n_fundos.median()) if len(d) else 0,
    }
    return d, diag


def acf(x: np.ndarray, nlags: int) -> np.ndarray:
    """Autocorrelação amostral, normalizada por n (estimador enviesado, padrão)."""
    x = np.asarray(x, dtype="float64")
    n = len(x)
    xc = x - x.mean()
    den = float(np.dot(xc, xc))
    if den == 0:
        return np.zeros(nlags + 1)
    return np.array([float(np.dot(xc[:n - k], xc[k:])) / den
                     for k in range(nlags + 1)])


# ------------------------------------------------- Diebold-Mariano e HLN

def newey_west_var(d: np.ndarray, lag: int) -> float:
    """Variância de longo prazo com kernel de Bartlett e lag explícito."""
    n = len(d)
    dc = d - d.mean()
    g0 = float(np.dot(dc, dc)) / n
    s = g0
    for k in range(1, lag + 1):
        gk = float(np.dot(dc[:n - k], dc[k:])) / n
        s += 2.0 * (1.0 - k / (lag + 1.0)) * gk
    return s


def diebold_mariano(d: np.ndarray, horizonte: int, lag: int | None = None) -> Dict[str, Any]:
    """
    DM sobre a série d_t, com a correção Harvey-Leybourne-Newbold como principal.

    O piso de lag h−1 vem da sobreposição dos retornos de h passos à frente: a
    previsão de h semanas usa janelas que se sobrepõem, e o diferencial herda
    autocorrelação até h−1 por construção.
    """
    n = len(d)
    if n < 3:
        return {"status": "N_INSUFICIENTE", "n_obs": n}
    lag_auto = int(np.floor(4 * (n / 100.0) ** (2.0 / 9.0)))     # regra usual
    lag_final = max(horizonte - 1, lag_auto) if lag is None else lag
    v = newey_west_var(d, lag_final)
    if v <= 0:
        return {"status": "VARIANCIA_NAO_POSITIVA", "n_obs": n,
                "lag_newey_west": lag_final}
    dm = float(d.mean()) / np.sqrt(v / n)
    # HLN: correção de amostra pequena e t com n−1 graus de liberdade
    h = horizonte
    fator = (n + 1 - 2 * h + h * (h - 1) / n) / n
    hln = dm * np.sqrt(max(fator, 1e-12))
    return {
        "status": "OK", "n_obs": n, "d_medio": float(d.mean()),
        "lag_automatico": lag_auto, "lag_newey_west": lag_final,
        "variancia_longo_prazo": v,
        "dm_statistic": dm,
        "dm_p_value": float(2 * (1 - stats.norm.cdf(abs(dm)))),
        "hln_statistic": float(hln),
        "hln_p_value": float(2 * (1 - stats.t.cdf(abs(hln), df=n - 1))),
        "fator_hln": float(fator),
    }


# --------------------------------------------------- Politis-White e bootstrap

def politis_white_block_length(x: np.ndarray) -> Dict[str, Any]:
    """
    Comprimento ótimo de bloco para o stationary bootstrap.

    Implementado aqui, e não importado, para não acrescentar dependência ao
    ambiente congelado. Segue a construção com janela flat-top: escolhe M pela
    primeira defasagem em que a autocorrelação some dentro da banda, e daí monta
    Ĝ e ĝ(0) para b = (2Ĝ²/D̂)^(1/3) · n^(1/3).
    """
    x = np.asarray(x, dtype="float64")
    n = len(x)
    if n < 10:
        return {"status": "N_INSUFICIENTE", "block_length": np.nan}
    kn = max(5, int(np.ceil(np.sqrt(np.log10(n)))))
    mmax = min(n - 1, int(np.ceil(np.sqrt(n)) + kn))
    r = acf(x, mmax)
    banda = 2.0 * np.sqrt(np.log10(n) / n)
    m = 0
    for j in range(1, mmax - kn + 1):
        if np.all(np.abs(r[j:j + kn]) < banda):
            m = j - 1
            break
    else:
        m = mmax - kn
    M = max(1, min(2 * max(m, 1), mmax))

    def flat_top(t):
        t = abs(t)
        return 1.0 if t <= 0.5 else (2.0 * (1.0 - t) if t <= 1.0 else 0.0)

    var = float(np.var(x, ddof=0))
    ks = np.arange(-M, M + 1)
    lam = np.array([flat_top(k / M) for k in ks])
    rk = np.array([r[abs(k)] for k in ks]) * var          # autocovariância
    g_hat = float(np.sum(lam * np.abs(ks) * rk))
    g0_hat = float(np.sum(lam * rk))
    d_sb = 2.0 * g0_hat ** 2
    if d_sb <= 0 or not np.isfinite(g_hat):
        return {"status": "FALHA_NUMERICA", "block_length": np.nan, "M": int(M)}
    b = (2.0 * g_hat ** 2 / d_sb) ** (1.0 / 3.0) * n ** (1.0 / 3.0)
    if not np.isfinite(b) or b <= 0:
        return {"status": "FALHA_NUMERICA", "block_length": np.nan, "M": int(M)}
    return {"status": "OK", "block_length": float(min(b, n / 2.0)),
            "M": int(M), "m_flat_top": int(m), "banda": float(banda)}


def stationary_bootstrap_ic(x: np.ndarray, b: float, n_rep: int,
                            confianca: float, seed: int) -> Dict[str, Any]:
    """
    IC percentil da média de x pelo stationary bootstrap de Politis-Romano.

    Blocos de comprimento geométrico com média b, envolvendo circularmente. O
    bootstrap i.i.d. sobre série autocorrelacionada estreitaria o intervalo.
    """
    x = np.asarray(x, dtype="float64")
    n = len(x)
    p = 1.0 / max(b, 1.0)
    rng = np.random.default_rng(seed)
    medias = np.empty(n_rep)
    for i in range(n_rep):
        idx = np.empty(n, dtype=np.int64)
        j = rng.integers(0, n)
        idx[0] = j
        novo = rng.random(n) < p
        saltos = rng.integers(0, n, size=n)
        for t in range(1, n):
            j = saltos[t] if novo[t] else (j + 1) % n
            idx[t] = j
        medias[i] = x[idx].mean()
    a = (1.0 - confianca) / 2.0
    return {"estimate": float(x.mean()),
            "ci_lower": float(np.quantile(medias, a)),
            "ci_upper": float(np.quantile(medias, 1 - a)),
            "confidence_level": confianca, "n_replications": n_rep,
            "bootstrap_method": "stationary", "block_length": float(b)}


# ------------------------------------------------------------ multiplicidade

def holm(p: np.ndarray) -> np.ndarray:
    """
    Holm-Bonferroni. Controla FWER, domina Bonferroni e não exige independência.

    Aplicado sobre a FAMÍLIA COMPLETA: corrigir antes de conhecer a família
    produz número errado com aparência de certo.
    """
    p = np.asarray(p, dtype="float64")
    n = len(p)
    ordem = np.argsort(p)
    ajust = np.empty(n)
    corrente = 0.0
    for i, k in enumerate(ordem):
        v = (n - i) * p[k]
        corrente = max(corrente, v)
        ajust[k] = min(corrente, 1.0)
    return ajust
