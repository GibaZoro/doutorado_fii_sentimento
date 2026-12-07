# -*- coding: utf-8 -*-
"""
Motor de sensibilidade ao benchmark — S01-Fase 5.

Funções puras. Benchmarks, suporte mínimo e demais decisões entram como
argumento, lidos do protocolo pelo chamador.

R2 NÃO SE MEDIA ENTRE JANELAS. R2 é razão de somas, não soma de razões: a média
dos R2 das janelas é outra grandeza, e nada garante que preserve nem o sinal. O
suporte OOS é construído primeiro, o SSE depois.

SUPORTE COMUM AOS QUATRO BENCHMARKS, dentro de cada modelo x target x horizonte.
Se cada benchmark usasse o seu próprio suporte, uma mudança no R2 poderia vir da
REFERÊNCIA ou da AMOSTRA, e a pergunta de benchmark sensitivity ficaria
contaminada na raiz. O suporte pareado por benchmark existe como diagnóstico
secundário, nunca como análise principal.

DESCRITIVO. Nenhuma inferência nasce aqui: a fonte das afirmações inferenciais
contra a media_historica_train_global continua sendo o 17-Fase 4. Vocabulário
permitido: R2 > 0 significa MENOR SSE que o benchmark naquele suporte.
"""
from __future__ import annotations

from typing import Any, Dict, List, Sequence

import numpy as np
import pandas as pd

OK = "OK"
SUPORTE_INSUF = "SUPORTE_COMUM_INSUFICIENTE"
DENOM_ZERO = "DENOMINADOR_ZERO"
NAO_FINITO = "NAO_FINITO"
REFERENCIA = "REFERENCIA"

NEG, ZERO, POS = "NEGATIVO", "ZERO", "POSITIVO"


def suporte_comum(preds: Dict[str, pd.DataFrame], modelo: str,
                  benchmarks: Sequence[str]) -> pd.DataFrame:
    """
    Interseção FII x semana entre o modelo e TODOS os benchmarks.

    `preds` mapeia nome -> DataFrame com FII, week, y_true, y_pred já filtrados
    para finitos. Devolve o painel do modelo restrito ao suporte comum, com uma
    coluna de predição por benchmark.
    """
    base = preds[modelo][["FII", "week", "y_true", "y_pred"]].rename(
        columns={"y_pred": "pred_modelo"})
    for b in benchmarks:
        if b not in preds:
            return base.iloc[0:0]
        d = preds[b][["FII", "week", "y_pred"]].rename(
            columns={"y_pred": "pred_%s" % b})
        base = base.merge(d, on=["FII", "week"], how="inner")
    return base


def sse(y: np.ndarray, p: np.ndarray) -> float:
    return float(np.sum((y - p) ** 2))


def r2_contra(y: np.ndarray, p_modelo: np.ndarray, p_bench: np.ndarray,
              n_minimo: int, e_referencia: bool) -> Dict[str, Any]:
    """
    R2_OOS,b = 1 - SSE(modelo) / SSE(benchmark), no MESMO suporte.

    Denominador exatamente zero devolve NaN com status. Nenhum epsilon: fabricar
    denominador positivo produziria um número onde a razão não existe.
    """
    n = len(y)
    s_mod, s_ben = sse(y, p_modelo), sse(y, p_bench)
    base = {"n_obs": n, "sse_modelo": s_mod, "sse_benchmark": s_ben}
    if e_referencia:
        # linha preservada para a matriz ficar completa; não conta como vitória
        return {**base, "r2_oos_benchmark": 0.0, "status": REFERENCIA}
    if n < n_minimo:
        return {**base, "r2_oos_benchmark": np.nan, "status": SUPORTE_INSUF}
    if s_ben == 0.0:
        return {**base, "r2_oos_benchmark": np.nan, "status": DENOM_ZERO}
    r2 = 1.0 - s_mod / s_ben
    if not np.isfinite(r2):
        return {**base, "r2_oos_benchmark": np.nan, "status": NAO_FINITO}
    return {**base, "r2_oos_benchmark": float(r2), "status": OK}


def sinal(r2: float) -> str:
    """Sinal do R2 sem inferência: descreve o SSE, não significância."""
    if not np.isfinite(r2):
        return ""
    if r2 > 0:
        return POS
    if r2 < 0:
        return NEG
    return ZERO


def transicoes_de_sinal(d: pd.DataFrame, benchmarks: Sequence[str]) -> pd.DataFrame:
    """
    Para cada modelo x target x horizonte, o sinal sob cada benchmark e se houve
    transição entre eles. `d` já vem com r2_oos_benchmark e status.
    """
    chave = ["model", "target", "horizon"]
    est = d[d.status == OK]
    w = est.pivot_table(index=chave, columns="benchmark",
                        values="r2_oos_benchmark", aggfunc="first")
    cols = [b for b in benchmarks if b in w.columns]
    s = w[cols].map(sinal)
    s.columns = ["sinal_%s" % c for c in cols]
    out = w[cols].join(s).reset_index()
    presentes = s.notna().any()
    out["n_sinais_distintos"] = s.apply(
        lambda r: len(set(x for x in r if x)), axis=1).values
    out["houve_transicao"] = out.n_sinais_distintos > 1
    return out


def sensibilidade_do_ranking(d: pd.DataFrame, benchmarks: Sequence[str]) -> pd.DataFrame:
    """
    Quanto o ranking dos modelos muda quando muda o benchmark.

    NOTA ALGÉBRICA, registrada antes de rodar: com suporte COMUM a todos os
    modelos de uma célula, SSE(benchmark) é constante dentro da célula, e
    R2_b = 1 - SSE_modelo/SSE_b é transformação monótona de SSE_modelo. Nesse
    caso o ranking é INVARIANTE ao benchmark por construção, e observar zero
    inversões não é achado: é consequência. O ranking só pode mudar se o suporte
    variar entre modelos. Por isso a coluna `suporte_identico_na_celula` é
    gravada junto — sem ela o resultado seria mal lido.
    """
    chave = ["target", "horizon"]
    linhas = []
    est = d[d.status == OK]
    for (tg, h), g in est.groupby(chave):
        w = g.pivot_table(index="model", columns="benchmark",
                          values="r2_oos_benchmark", aggfunc="first")
        cols = [b for b in benchmarks if b in w.columns]
        if len(cols) < 2:
            continue
        w = w[cols].dropna()
        if len(w) < 2:
            continue
        rk = w.rank(ascending=False, method="average")
        nsup = g.groupby("model").n_obs.nunique()
        sup_unico = g.groupby("model").n_obs.first().nunique() == 1
        ref = rk[cols[0]]
        for b in cols[1:]:
            tau = ref.corr(rk[b], method="kendall")
            linhas.append({
                "target": tg, "horizon": h, "benchmark_a": cols[0],
                "benchmark_b": b, "n_modelos": int(len(w)),
                "kendall_tau": float(tau),
                "n_trocas_de_posicao": int((rk[cols[0]] != rk[b]).sum()),
                "suporte_identico_na_celula": bool(sup_unico and (nsup == 1).all()),
            })
    return pd.DataFrame(linhas)
