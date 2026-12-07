# -*- coding: utf-8 -*-
"""
Motor de estabilidade explicativa do 16-Fase 4.

Funções puras. K e demais decisões entram como argumento, lidas do config pelo
chamador.

TRÊS CONCEITOS DE SUPORTE, NUNCA MISTURADOS — incidente 16-I01:

    n_janelas_esperadas_celula    todas as janelas previstas para a célula
    n_janelas_validas_celula      as que têm SHAP admissível
    n_janelas_elegiveis_feature   entre as válidas, as que contêm a feature ativa

O denominador da persistência é o TERCEIRO. Usar a cobertura da célula
penalizaria a feature por janelas em que ela nem estava ativa: feature ativa em 3
das 8 janelas válidas e no top-K nas 3 tem persistência 3/3 = 1, não 3/8.

INDISPONIBILIDADE NÃO É INSTABILIDADE. AUSÊNCIA NÃO É SINAL ZERO. Par que
envolve janela sem SHAP admissível recebe NaN com status e NÃO é apagado — a
linha esperada permanece, para que a RM06 veja o que faltou e por quê.

INCIDENTE 16-I02 — o zero do SHAP tem dois papéis, e confundi-los era o defeito:

    no DENOMINADOR   mean_abs_shap = 0 é INFORMAÇÃO sobre o comportamento do
                     modelo — a feature estava disponível e não foi usada. A
                     feature permanece elegível. Trocar o denominador para
                     "janelas com SHAP não nulo" transformaria utilização rara em
                     persistência perfeita: feature presente em 8 janelas e usada
                     em 1 teria 1/1, não 1/8.

    no NUMERADOR     mean_abs_shap = 0 é importância global nula naquela janela.
                     Promovê-la ao conjunto das K mais importantes só para
                     completar K posições inventa importância que o dado não
                     contém, e faz o Jaccard medir ordem alfabética.

Daí k_effective = min(K, n_features com mean_abs_shap > 0). Comparação EXATA com
zero: nenhum epsilon, nenhum limiar numérico novo. O desempate pelo nome canônico
vale SÓ entre candidatas de importância positiva empatadas — nunca para ordenar
zeros e completar K.
"""
from __future__ import annotations

from itertools import combinations
from typing import Any, Dict, Iterable, List, Sequence

import numpy as np
import pandas as pd
from scipy import stats

SEM_SHAP = "SHAP_NAO_ADMISSIVEL_ADITIVIDADE"
SUPORTE_INSUF = "SUPORTE_COMUM_INSUFICIENTE"
RANKING_CONSTANTE = "RANKING_CONSTANTE"
TOPK_INDEFINIDO = "TOPK_INDEFINIDO_SEM_ATRIBUICAO"
SEM_SINAL = "SEM_SINAL_DIRECIONAL"


def candidatas(ranking: pd.DataFrame) -> pd.DataFrame:
    """Features com importância SHAP global positiva na janela — 16-I02."""
    return ranking[ranking.mean_abs_shap > 0]


def top_k(ranking: pd.DataFrame, k: int) -> List[str]:
    """
    As k_effective features de maior |SHAP|, com k_effective = min(K, não nulas).

    Devolve MENOS de K quando a janela não tem K features de importância
    positiva. Não completa o conjunto com zeros. O desempate pela identificação
    canônica opera apenas entre candidatas positivas empatadas, para que o
    conjunto tenha tamanho determinístico quando o corte cai sobre um empate.
    """
    d = candidatas(ranking).sort_values(["mean_abs_shap", "feature"],
                                        ascending=[False, True])
    return d.feature.head(k).tolist()


def jaccard(a: Sequence[str], b: Sequence[str]) -> float:
    sa, sb = set(a), set(b)
    u = sa | sb
    return float(len(sa & sb) / len(u)) if u else np.nan


def pares_de_janelas(janelas: Iterable[str]) -> List[tuple]:
    """Todos os pares ESPERADOS, incluindo os que envolvem janela inválida."""
    return list(combinations(sorted(janelas), 2))


def jaccard_par(rank_a, rank_b, k: int, valida_a: bool, valida_b: bool) -> Dict[str, Any]:
    """
    Jaccard entre os conjuntos EFETIVOS, com o suporte de cada lado registrado.

    Dois conjuntos vazios não são idênticos: são indefinidos. J = 1 ali afirmaria
    concordância perfeita entre duas janelas em que o modelo não atribuiu
    importância a nada.
    """
    if not (valida_a and valida_b):
        return {"k_requested": k, "jaccard": np.nan,
                "k_effective_a": np.nan, "k_effective_b": np.nan,
                "n_nonzero_a": np.nan, "n_nonzero_b": np.nan,
                "n_intersecao": np.nan, "status": SEM_SHAP}
    ta, tb = top_k(rank_a, k), top_k(rank_b, k)
    nza, nzb = int((rank_a.mean_abs_shap > 0).sum()), int((rank_b.mean_abs_shap > 0).sum())
    base = {"k_requested": k, "k_effective_a": len(ta), "k_effective_b": len(tb),
            "n_nonzero_a": nza, "n_nonzero_b": nzb,
            "n_intersecao": len(set(ta) & set(tb))}
    if not ta and not tb:
        return {**base, "jaccard": np.nan, "status": TOPK_INDEFINIDO}
    return {**base, "jaccard": jaccard(ta, tb), "status": "ESTIMAVEL"}


def correlacao_rankings(rank_a: pd.DataFrame, rank_b: pd.DataFrame,
                        valida_a: bool, valida_b: bool,
                        method: str = "spearman") -> Dict[str, Any]:
    """
    Spearman sobre o UNIVERSO COMUM de features PRESENTES nas duas janelas.

    O estimando NÃO muda para "só as não nulas" — restringir o universo às
    utilizadas mediria concordância condicional a ter sido usada, que é outra
    pergunta. Empate é tratado como empate, por posto médio; nunca desfeito por
    ordem lexical.

    Quatro estados distintos, porque as causas são distintas — 16-I02:

        SHAP_NAO_ADMISSIVEL_ADITIVIDADE  janela sem SHAP válido (15-I02)
        SUPORTE_COMUM_INSUFICIENTE       n_features_comuns < 2
        RANKING_CONSTANTE                comum >= 2, variância nula num dos lados
        ESTIMAVEL                        coeficiente definido
    """
    if not (valida_a and valida_b):
        return {"method": method, "correlation": np.nan,
                "n_features_janela_a": np.nan, "n_features_janela_b": np.nan,
                "n_features_comuns": np.nan, "ranking_constante_em": "",
                "status": SEM_SHAP, "motivo": "janela sem SHAP admissível (15-I02)"}
    a = rank_a.set_index("feature").mean_abs_shap
    b = rank_b.set_index("feature").mean_abs_shap
    comuns = sorted(set(a.index) & set(b.index))
    base = {"method": method, "n_features_janela_a": int(len(a)),
            "n_features_janela_b": int(len(b)), "n_features_comuns": len(comuns),
            "ranking_constante_em": ""}
    # Cardinalidade diferente entre janelas NÃO implica suporte comum menor que
    # dois; a causa é registrada, não presumida.
    if len(comuns) < 2:
        return {**base, "correlation": np.nan, "status": SUPORTE_INSUF,
                "motivo": "menos de 2 features no universo comum"}
    va, vb = a.loc[comuns], b.loc[comuns]
    ca, cb = va.nunique() < 2, vb.nunique() < 2
    if ca or cb:
        onde = "AMBAS" if ca and cb else ("A" if ca else "B")
        return {**base, "correlation": np.nan, "status": RANKING_CONSTANTE,
                "ranking_constante_em": onde,
                "motivo": "importância constante no universo comum na janela %s" % onde}
    rho = stats.spearmanr(va.values, vb.values).statistic
    if not np.isfinite(rho):
        return {**base, "correlation": np.nan, "status": RANKING_CONSTANTE,
                "ranking_constante_em": "INDETERMINADO",
                "motivo": "spearman não finito com universo comum >= 2 e variância positiva"}
    return {**base, "correlation": float(rho), "status": "ESTIMAVEL", "motivo": ""}


def persistencia(jan_validas: Dict[str, pd.DataFrame], k: int) -> pd.DataFrame:
    """
    Persistência no top-K, com o denominador da PRÓPRIA feature — 16-I01.

    `jan_validas` mapeia janela válida → ranking daquela janela. Janela inválida
    não entra aqui e portanto nunca entra em denominador algum.

    16-I02: o denominador conta PRESENÇA — feature disponível e não usada continua
    elegível. O numerador conta o top-K EFETIVO — feature de importância zero
    nunca entra. Feature sempre presente e nunca utilizada tem persistência 0.
    """
    n_validas = len(jan_validas)
    elegiveis: Dict[str, int] = {}
    nao_nulas: Dict[str, int] = {}
    no_topk: Dict[str, int] = {}
    for _, r in jan_validas.items():
        tk = set(top_k(r, k))
        for f, v in zip(r.feature, r.mean_abs_shap):
            elegiveis[f] = elegiveis.get(f, 0) + 1
            if v > 0:
                nao_nulas[f] = nao_nulas.get(f, 0) + 1
            if f in tk:
                no_topk[f] = no_topk.get(f, 0) + 1
    linhas = []
    for f, n_el in sorted(elegiveis.items()):
        n_tk = no_topk.get(f, 0)
        linhas.append({"feature": f, "k": k,
                       "n_janelas_validas_celula": n_validas,
                       "n_janelas_elegiveis_feature": n_el,
                       "n_janelas_shap_nao_nulo": nao_nulas.get(f, 0),
                       "n_janelas_topk": n_tk,
                       "persistencia_topk": n_tk / n_el if n_el else np.nan})
    return pd.DataFrame(linhas)


def estabilidade_sinal(jan_validas: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    Consistência de sinal sobre janelas VÁLIDAS em que a feature está ativa.

    16-I02: sinal indefinido NÃO é uma terceira direção ao lado de positivo e
    negativo. Feature que nunca recebeu atribuição apareceria, sob a contagem
    antiga, como perfeitamente estável em zero — estabilidade aparente construída
    a partir de ausência de evidência. A consistência passa a ter denominador
    n_sign_defined, e sem sinal definido é NaN com status, não 1,0.

    cobertura_sinal separa "o modelo usou pouco" de "usou de forma inconsistente":
    as duas coisas produziam o mesmo número e agora não produzem.
    """
    acc: Dict[str, Dict[str, int]] = {}
    for _, r in jan_validas.items():
        for f, s in zip(r.feature, r.mean_shap):
            d = acc.setdefault(f, {"n": 0, "pos": 0, "neg": 0})
            d["n"] += 1
            if s > 0:
                d["pos"] += 1
            elif s < 0:
                d["neg"] += 1
    linhas = []
    for f, d in sorted(acc.items()):
        definido = d["pos"] + d["neg"]
        indefinido = d["n"] - definido
        dom = 1 if d["pos"] > d["neg"] else (-1 if d["neg"] > d["pos"] else 0)
        linhas.append({
            "feature": f, "n_janelas_elegiveis_feature": d["n"],
            "n_sign_positive": d["pos"], "n_sign_negative": d["neg"],
            "n_sign_defined": definido, "n_sign_undefined": indefinido,
            "dominant_sign": dom,
            "consistencia_sinal": (max(d["pos"], d["neg"]) / definido
                                   if definido else np.nan),
            "cobertura_sinal": definido / d["n"] if d["n"] else np.nan,
            "status_sinal": "ESTIMAVEL" if definido else SEM_SINAL})
    return pd.DataFrame(linhas)
