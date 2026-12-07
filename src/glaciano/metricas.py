# -*- coding: utf-8 -*-
"""
Motor único de métricas OOS, compartilhado por 13-Fase 2 e 14-Fase 3.

FUNÇÕES PURAS DE CÁLCULO. Nenhuma decisão científica mora aqui: o mínimo de
fundos do RankIC, o mínimo de observações por métrica, o tratamento de zero e a
referência do R²_OOS entram como ARGUMENTO, lidos do config.yaml pelo chamador.
Número mágico dentro deste módulo faria a convenção divergir do congelamento sem
que nada acusasse.

O SUPORTE É DEFINIDO ANTES DO CÁLCULO e nunca delegado à `nan_policy` da
biblioteca. Esta regra não é estilo: os quatro incidentes de 09/09/2026 vieram
exatamente de confiar na convenção de biblioteca.

    13-I01  RankIC sem filtrar pares finitos — spearmanr propaga NaN e devolvia
            rho não finito, rotulado como variância transversal insuficiente
    13-I02  cobertura absoluta confundida com sobrevivência ao pareamento
    13-I03  valor não finito saindo com status OK
    13-I04  NaN de y_pred entrando no acerto direcional e sendo contado COMO ERRO

Alterar qualquer função aqui exige que os dez testes permanentes do 13 continuem
passando e que a comparação com os artefatos canônicos dê diferença zero.
"""
from __future__ import annotations

from typing import Any, Dict

import numpy as np
import pandas as pd
from scipy import stats


# ------------------------------------------------------------------ suporte

def suporte_finito(y_true, y_pred):
    """Máscara das observações que sustentam métrica: y_true E y_pred finitos."""
    return np.isfinite(y_true) & np.isfinite(y_pred)


def exigir_finito(y: np.ndarray, p: np.ndarray) -> None:
    if len(y) and not (np.isfinite(y).all() and np.isfinite(p).all()):
        raise SystemExit("métrica recebeu valor não finito — filtrar antes (13-I03)")


# ----------------------------------------------------------------- escalares

def calcular_mae(y, p):
    return float(np.mean(np.abs(p - y))) if len(y) else np.nan


def calcular_mse(y, p):
    return float(np.mean((p - y) ** 2)) if len(y) else np.nan


def calcular_rmse(y, p):
    return float(np.sqrt(np.mean((p - y) ** 2))) if len(y) else np.nan


def calcular_r2_oos(y, p, y_ref):
    """
    1 - SSE_modelo / SSE_referencia, no MESMO suporte observacional.

    Numerador e denominador sobre conjuntos distintos não formam razão válida.
    Devolve (valor, status).
    """
    if y_ref is None:
        return np.nan, "SEM_REFERENCIA_NO_SUPORTE"
    sse_ref = float(np.sum((y_ref - y) ** 2))
    if sse_ref == 0:
        return np.nan, "SSE_REFERENCIA_ZERO"
    return 1.0 - float(np.sum((p - y) ** 2)) / sse_ref, "OK"


def calcular_acerto_direcional(y, p, tratamento_zero: str, n_min: int):
    """
    Proporção de acerto de sinal, com os zeros fora do denominador.

    Contar zero como acerto ou como erro premiaria ou puniria previsão neutra
    por convenção. Devolve (valor, status, detalhe).
    """
    if tratamento_zero != "excluir_zeros":
        raise SystemExit("tratamento de zero não implementado: %s" % tratamento_zero)
    zt, zp = (y == 0), (p == 0)
    valido = ~(zt | zp)
    nd = int(valido.sum())
    det = {"n_obs_direcional": nd,
           "n_excluidos_zero_y_true": int((zt & ~zp).sum()),
           "n_excluidos_zero_y_pred": int((zp & ~zt).sum()),
           "n_excluidos_zero_ambos": int((zt & zp).sum())}
    if nd == 0:
        return np.nan, "SEM_SUPORTE_APOS_EXCLUSAO_ZERO", det
    if nd < n_min:
        return np.nan, "N_INSUFICIENTE", det
    return float(np.mean(np.sign(p[valido]) == np.sign(y[valido]))), "OK", det


def escalares(y: np.ndarray, p: np.ndarray, y_ref, n_min: int,
              tratamento_zero: str) -> Dict[str, Dict[str, Any]]:
    """As cinco métricas escalares sobre observações JÁ FILTRADAS."""
    exigir_finito(y, p)
    n = len(y)
    out: Dict[str, Dict[str, Any]] = {}
    for nome, fn in (("mae", calcular_mae), ("mse", calcular_mse),
                     ("rmse", calcular_rmse)):
        out[nome] = {"value": fn(y, p) if n >= n_min else np.nan, "n_obs": n,
                     "status": "OK" if n >= n_min else "N_INSUFICIENTE"}

    if y_ref is None or n < n_min:
        out["r2_oos"] = {"value": np.nan, "n_obs": n,
                         "status": "N_INSUFICIENTE" if n < n_min
                         else "SEM_REFERENCIA_NO_SUPORTE"}
    else:
        v, st = calcular_r2_oos(y, p, y_ref)
        out["r2_oos"] = {"value": v, "n_obs": n, "status": st}

    v, st, det = calcular_acerto_direcional(y, p, tratamento_zero, n_min)
    out["acerto_direcional"] = {"value": v, "n_obs": n, "status": st, **det}
    return out


# -------------------------------------------------------------------- rankic

def calcular_rankic_semanal(d: pd.DataFrame, min_fundos: int,
                            metodo: str = "spearman") -> pd.DataFrame:
    """
    Correlação de posto entre previsto e realizado, POR SEMANA.

    A unidade é o transversal: a pergunta é se o modelo ordena os FIIs daquela
    semana, não se acerta a magnitude. Filtra os pares finitos ANTES de contar
    fundos e de medir variância — 13-I01.
    """
    if metodo != "spearman":
        raise SystemExit("rankic_metodo=%s não implementado" % metodo)
    linhas = []
    for wk, g0 in d.groupby("week", sort=True):
        g = g0[suporte_finito(g0.y_true, g0.y_pred)]
        n, n_bruto = len(g), len(g0)
        if n < min_fundos:
            linhas.append((wk, np.nan, n, n_bruto, "INSUFICIENTE_FUNDOS"))
            continue
        if g.y_true.nunique() < 2 or g.y_pred.nunique() < 2:
            linhas.append((wk, np.nan, n, n_bruto,
                           "VARIANCIA_TRANSVERSAL_INSUFICIENTE"))
            continue
        rho = stats.spearmanr(g.y_pred.values, g.y_true.values).statistic
        if not np.isfinite(rho):
            linhas.append((wk, np.nan, n, n_bruto,
                           "VARIANCIA_TRANSVERSAL_INSUFICIENTE"))
        else:
            linhas.append((wk, float(rho), n, n_bruto, "OK"))
    return pd.DataFrame(linhas, columns=["week", "rankic", "n_funds",
                                         "n_funds_no_arquivo", "status_rankic"])


def agregar_rankic(rk: pd.DataFrame, n_obs: int) -> Dict[str, Any]:
    validas = rk[rk.status_rankic == "OK"]
    return {"value": float(validas.rankic.mean()) if len(validas) else np.nan,
            "n_obs": n_obs,
            "status": "OK" if len(validas) else "SEM_SEMANA_VALIDA",
            "n_semanas_rankic_validas": int(len(validas)),
            "n_semanas_rankic_invalidas": int(len(rk) - len(validas))}


# ----------------------------------------------------------------- cobertura

def calcular_cobertura(n_utilizaveis: int, n_elegiveis: int,
                       n_comum: int, n_proprio: int) -> Dict[str, float]:
    """
    Duas coberturas, que respondem perguntas diferentes e nunca se misturam.

    absoluta  quanto do TEST elegível o modelo cobre
    comum     quanto do próprio suporte sobrevive ao pareamento

    A coluna única da primeira versão do 13 dava 1,0 para um modelo que cobre
    61% do TEST — 13-I02.
    """
    return {
        "cobertura_absoluta": round(n_utilizaveis / n_elegiveis, 6) if n_elegiveis else 0.0,
        "cobertura_comum_relativa": round(n_comum / n_proprio, 6) if n_proprio else 0.0,
    }


def validar_status(metrica: str, resultado: Dict[str, Any], contexto: str) -> None:
    """Valor não finito com status OK derruba a execução — 13-I03."""
    if resultado["status"] == "OK" and not np.isfinite(resultado["value"]):
        raise SystemExit("valor não finito com status OK em %s · %s"
                         % (metrica, contexto))
