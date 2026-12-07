# -*- coding: utf-8 -*-
"""
Motor de concordância entre saliência SHAP e utilidade preditiva — S04-Fase 5.

Responde à pergunta: aquilo que o SHAP diz ser importante é aquilo que realmente
acrescenta previsão?

    S_bc = soma_{j in b} mean|SHAP_jc|  /  soma_j mean|SHAP_jc|
    U_bc = MSE(FULL_MINUS_b, c) - MSE(FULL, c)

U > 0 significa APENAS que retirar o bloco elevou o erro fora da amostra.
Nenhuma leitura causal: o contraste é entre dois ajustes, não entre dois mundos.

DUAS COISAS QUE PARECEM IGUAIS E NÃO SÃO — mesma família de erro do 16-I02:

    SHAPShare = 0 em bloco ATIVO      o modelo tinha o bloco e não o usou.
                                      É RESULTADO. Entra na análise.

    BLOCO_SEM_FEATURE_ATIVA           o bloco não existia na matriz daquela
                                      janela. É AUSÊNCIA. Não entra, e a linha
                                      é preservada com estado próprio.

Converter o segundo em zero fabricaria concordância ou discordância a partir de
ausência de evidência.

DESEMPATE LEXICAL É PROIBIDO no top-1. Empate entre blocos é resultado
científico: resolvê-lo por ordem alfabética inventaria um vencedor.
"""
from __future__ import annotations

from typing import Any, Dict, List, Sequence, Set

import numpy as np
import pandas as pd
from scipy import stats

ESTIMAVEL = "ESTIMAVEL"
NAO_ESTIMAVEL = "NAO_ESTIMAVEL_ESTRUTURAL"
SUPORTE_INSUF = "SUPORTE_BLOCOS_INSUFICIENTE"


def shap_share(ranking: pd.DataFrame, blocos: Sequence[str]) -> Dict[str, float]:
    """
    Participação de cada bloco no mean_abs_shap total da janela.

    Bloco PRESENTE na matriz mas sem atribuição recebe 0.0 — informação, não
    ausência. Bloco ausente da matriz não aparece no dicionário.
    """
    total = float(ranking.mean_abs_shap.sum())
    por_bloco = ranking.groupby("source_block").mean_abs_shap.sum()
    saida = {}
    for b in blocos:
        if b not in por_bloco.index:
            continue
        saida[b] = float(por_bloco[b] / total) if total > 0 else 0.0
    return saida


def top1_conjunto(valores: Dict[str, float]) -> Set[str]:
    """
    TODOS os blocos empatados no máximo, não um vencedor escolhido.

    Comparação exata: introduzir tolerância aqui seria decidir, por um número
    não declarado, quando dois blocos "empatam de verdade".
    """
    if not valores:
        return set()
    m = max(valores.values())
    return {b for b, v in valores.items() if v == m}


def concordancia_celula(shares: Dict[str, float], utils: Dict[str, float],
                        min_blocos: int) -> Dict[str, Any]:
    """
    Spearman entre saliência e utilidade, sobre os blocos ESTIMÁVEIS da célula.

    Sem inferência: com até seis blocos por célula, um p-value individual seria
    pouco informativo e abriria uma família pós-hoc que ninguém pediu.
    """
    comuns = sorted(set(shares) & set(utils))
    base = {"n_blocos_estimaveis": len(comuns),
            "blocos_estimaveis": ",".join(comuns)}
    if len(comuns) < min_blocos:
        return {**base, "rho_spearman": np.nan, "top1_agreement": np.nan,
                "top_shap": "", "top_utility": "", "status": SUPORTE_INSUF}
    s = np.array([shares[b] for b in comuns], dtype=float)
    u = np.array([utils[b] for b in comuns], dtype=float)
    # postos médios para empates; nunca desfeitos por ordem de bloco
    if len(set(s)) < 2 or len(set(u)) < 2:
        rho = np.nan
    else:
        rho = float(stats.spearmanr(s, u).statistic)
    ts = top1_conjunto({b: shares[b] for b in comuns})
    tu = top1_conjunto({b: utils[b] for b in comuns})
    return {**base,
            "rho_spearman": rho if np.isfinite(rho) else np.nan,
            "top_shap": ",".join(sorted(ts)), "top_utility": ",".join(sorted(tu)),
            "top1_agreement": int(bool(ts & tu)),
            "status": ESTIMAVEL if np.isfinite(rho) else "RANKING_CONSTANTE"}


def resumo(d: pd.DataFrame) -> Dict[str, Any]:
    """Resumo principal exigido pelo protocolo, sobre as células estimáveis."""
    e = d[d.status == ESTIMAVEL]
    r = e.rho_spearman.dropna()
    q1, q3 = (float(r.quantile(0.25)), float(r.quantile(0.75))) if len(r) else (np.nan, np.nan)
    t = d[d.top1_agreement.notna()].top1_agreement
    return {
        "n_celulas": int(len(d)),
        "n_celulas_estimaveis": int(len(e)),
        "mediana_rho": float(r.median()) if len(r) else np.nan,
        "iqr_rho": q3 - q1,
        "q1_rho": q1, "q3_rho": q3,
        "proporcao_rho_positivo": float((r > 0).mean()) if len(r) else np.nan,
        "proporcao_rho_negativo": float((r < 0).mean()) if len(r) else np.nan,
        "proporcao_rho_zero": float((r == 0).mean()) if len(r) else np.nan,
        "top1_agreement": float(t.mean()) if len(t) else np.nan,
        "n_top1_avaliadas": int(len(t)),
    }
