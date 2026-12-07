#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
18_consolidar_figdata_mestrado.py — dados das figuras do corpo do artigo.

TRANSFORMADOR, NÃO ANALISADOR. A única fonte é a camada RM01-RM07. Não lê
`outputs/predictions/`, nem o 13, 14, 15, 16, 17 ou qualquer Sxx: esses números
já têm dono, e reabri-los aqui criaria uma segunda origem.

    F1a  C01  RM06   desempenho OOS, inferência de perdas
    F1b  C02  RM07   sensibilidade ao benchmark
    F2   C03  RM03   decomposição do MSE
    F3   C04  RM06   RankIC por horizonte
    F4   C07  RM05   SHAP versus utilidade preditiva
    F5   C06  RM06   estabilidade explicativa, por ECDF

F5 É ECDF, NÃO BARRA DE MEDIANA. Existe massa real em zero — o Jaccard mediano
em K=10 é 0,0000 — e uma barra de mediana esconderia justamente a parte da
distribuição que importa. `k_effective` viaja em cada linha: K nominal não é
tamanho efetivo quando os dois diferem.

`suporte` NÃO SOME EM SILÊNCIO: filtro registrado no figdata e no manifesto.

Não gera PDF. Isso é o 20.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import numpy as np                                          # noqa: E402
import pandas as pd                                         # noqa: E402

from glaciano.consolidacao import Editorial                 # noqa: E402
from glaciano.rm07_gate import exigir_rm07

ORDEM_CANONICA = ["C", "P", "D", "A", "I", "M"]


def ecdf(v: pd.Series) -> pd.DataFrame:
    x = np.sort(v.dropna().to_numpy(float))
    return pd.DataFrame({"valor": x,
                         "ecdf": np.arange(1, len(x) + 1) / len(x)}) if len(x) \
        else pd.DataFrame(columns=["valor", "ecdf"])


def main() -> int:
    argparse.ArgumentParser(description="18 — figdata.").parse_args()
    exigir_rm07(RAIZ)  # gate obrigatorio RM07
    e = Editorial("18", "consolidar_figdata_mestrado", "figdata", RAIZ)
    print("18 · figdata do corpo do artigo | fonte única: %s" % e.FONTE_UNICA)

    # ---------------------------------------------- F1a · C01 · RM06
    dm = e.ler_rm("RM06_estabilidade_inferencia", "rm06_diebold_mariano.csv")
    f1a = dm[["target", "horizon", "model_a", "model_b", "d_medio", "statistic",
              "p_value", "p_adjusted", "decision", "correction_family_id",
              "estimando"]].copy()
    f1a["significativo_holm"] = f1a.p_adjusted < 0.05
    f1a["sentido"] = np.where(f1a.d_medio > 0, "referencia_melhor_em_perda",
                              "modelo_melhor_em_perda")
    e.gravar(f1a, "18_fig01a_desempenho_oos_inferencia.csv", "F1a", "C01",
             "RM06", ["target", "horizon", "model_a"],
             transformacoes=["rótulo significativo_holm e sentido do d_medio"])

    # ---------------------------------------------- F1b · C02 · RM07
    sen = e.ler_rm("RM07_sensibilidades_sintese", "rm07_sensibilidades.csv")
    ok = sen[sen.status == "OK"]
    f1b = (ok.groupby(["benchmark", "sinal"]).size().rename("n_celulas")
           .reset_index())
    tot = f1b.groupby("benchmark").n_celulas.transform("sum")
    f1b["pct"] = 100 * f1b.n_celulas / tot
    det = ok[["target", "horizon", "model", "benchmark", "r2_oos_benchmark",
              "sinal", "n_obs_suporte_principal"]].copy()
    det["agregado"] = False
    f1b["agregado"] = True
    f1b_full = pd.concat([f1b, det], ignore_index=True)
    e.gravar(f1b_full, "18_fig01b_sensibilidade_benchmark.csv", "F1b", "C02",
             "RM07", ["agregado", "benchmark", "target", "horizon", "model"],
             filtros={"status": "OK — REFERENCIA excluída da contagem de vitórias"},
             transformacoes=["contagem por benchmark x sinal e percentual"])

    # ----------------------------------------------- F2 · C03 · RM03
    dec = e.ler_rm("RM03_previsao_oos", "rm03_decomposicao_erro.csv")
    p = dec[dec.escopo == "PRINCIPAL"].copy()
    for t in ("termo_nivel", "termo_dispersao", "termo_correlacao"):
        p["share_" + t] = p[t] / p.mse
    f2 = p[["target", "horizon", "model", "mse", "termo_nivel", "termo_dispersao",
            "termo_correlacao", "share_termo_nivel", "share_termo_dispersao",
            "share_termo_correlacao", "dispersion_ratio", "pearson_r",
            "rankic_medio", "status"]]
    e.gravar(f2, "18_fig02_decomposicao_mse.csv", "F2", "C03", "RM03",
             ["target", "horizon", "model"],
             filtros={"escopo": "PRINCIPAL — OLS diagnóstico fora"},
             transformacoes=["share = termo / mse, normalização para escala "
                             "gráfica; os termos brutos permanecem na tabela"])

    # ----------------------------------------------- F3 · C04 · RM06
    ric = e.ler_rm("RM06_estabilidade_inferencia", "rm06_inferencia_rankic.csv")
    f3 = ric[["target", "horizon", "model", "family_id", "n_semanas_validas",
              "mean_rankic", "nw_t", "p_value_raw", "p_adjusted_holm",
              "bootstrap_ci_low", "bootstrap_ci_high", "decisao", "acf1",
              "lag_final", "block_length_final"]].copy()
    f3["significativo_holm"] = f3.p_adjusted_holm < 0.05
    resumo = (f3.groupby("horizon")
              .agg(n_hipoteses=("model", "size"),
                   n_significativas=("significativo_holm", "sum"),
                   mean_rankic_mediano=("mean_rankic", "median")).reset_index())
    resumo["agregado"] = True
    f3["agregado"] = False
    e.gravar(pd.concat([f3, resumo], ignore_index=True),
             "18_fig03_rankic_por_horizonte.csv", "F3", "C04", "RM06",
             ["agregado", "horizon", "target", "model"],
             transformacoes=["contagem de significativas por horizonte"])

    # ----------------------------------------------- F4 · C07 · RM05
    con = e.ler_rm("RM05_explicabilidade", "rm05_shap_versus_utilidade.csv")
    est = con[con.status == "ESTIMAVEL"]
    f4 = pd.concat([
        est[["target", "horizon", "window", "rho_spearman", "top1_agreement",
             "n_blocos_estimaveis", "top_shap", "top_utility"]].assign(serie="celula"),
        ecdf(est.rho_spearman).assign(serie="ecdf_rho"),
    ], ignore_index=True)
    e.gravar(f4, "18_fig04_shap_versus_utilidade.csv", "F4", "C07", "RM05",
             ["serie", "target", "horizon", "window", "valor"],
             filtros={"status": "ESTIMAVEL — SUPORTE_BLOCOS_INSUFICIENTE fora"},
             transformacoes=["ECDF do rho para leitura da distribuição"])

    # ----------------------------------------------- F5 · C06 · RM06, ECDF
    jac = e.ler_rm("RM06_estabilidade_inferencia", "rm06_jaccard.csv")
    ej = jac[jac.status == "ESTIMAVEL"]
    partes = []
    for k, g in ej.groupby("k_requested"):
        d = ecdf(g.jaccard)
        d["k_requested"] = k
        d["n_pares"] = len(g)
        d["k_effective_min"] = int(min(g.k_effective_a.min(), g.k_effective_b.min()))
        d["lados_com_k_effective_menor_que_K"] = int(
            (g.k_effective_a < k).sum() + (g.k_effective_b < k).sum())
        d["mediana"] = float(g.jaccard.median())
        d["serie"] = "ecdf"
        partes.append(d)
    bruto = ej[["target", "horizon", "model", "window_a", "window_b",
                "k_requested", "jaccard", "k_effective_a", "k_effective_b",
                "n_nonzero_a", "n_nonzero_b"]].assign(serie="par")
    f5 = pd.concat(partes + [bruto], ignore_index=True)
    e.gravar(f5, "18_fig05_estabilidade_ecdf.csv", "F5", "C06", "RM06",
             ["serie", "k_requested", "valor", "target", "horizon", "model"],
             filtros={"status": "ESTIMAVEL — SHAP_NAO_ADMISSIVEL fora, "
                                "e as 24 linhas do 15-I02 permanecem no RM06"},
             transformacoes=["ECDF por K; barras de mediana seriam enganosas "
                             "porque há massa real em zero"])

    # -------------------------------------------------------------- travas
    erros = []
    for cam in e.entradas:
        if not cam.startswith(e.FONTE_UNICA):
            erros.append("entrada fora da camada RM: %s" % cam)
    esperadas = {"F1a", "F1b", "F2", "F3", "F4", "F5"}
    obtidas = {i["peca"] for i in e.produzidos.values()}
    if obtidas != esperadas:
        erros.append("peças: %s, esperado %s" % (sorted(obtidas), sorted(esperadas)))
    mapa = {"F1a": ("C01", "RM06"), "F1b": ("C02", "RM07"), "F2": ("C03", "RM03"),
            "F3": ("C04", "RM06"), "F4": ("C07", "RM05"), "F5": ("C06", "RM06")}
    for n, i in e.produzidos.items():
        cl, rm = mapa[i["peca"]]
        if i["claim"] != cl or not i["rm_origem"].startswith(rm):
            erros.append("%s: claim/RM divergem do mapa congelado" % n)
        if i["calculo_cientifico_novo"]:
            erros.append("%s declarou cálculo científico novo" % n)
    # F5 sem k_effective seria resultado anterior ao 16-I02
    if "k_effective_a" not in e.produzidos[
            "18_fig05_estabilidade_ecdf.csv"]["colunas"]:
        erros.append("F5 sem k_effective")
    if erros:
        raise SystemExit("18 travas violadas: %s" % erros)

    e.fechar({
        "mapa_editorial": {k: {"claim": v[0], "rm": v[1]} for k, v in mapa.items()},
        "f5_desenho": "ECDF por K, nunca barra de mediana; ha massa real em zero "
                      "e o Jaccard mediano em K=10 e 0,0000",
        "suporte": "nenhuma peca do 18 consome produto do RM03 com a coluna "
                   "suporte; a F2 usa a decomposicao, que nao a possui",
        "nao_gerou": ["PDF", "tex"]})
    return 0



# RM07 T9: lock compartilhado cobre o gate e a execucao editorial.
import fcntl as _rm07_fcntl
import os as _rm07_os

_rm07_original_main = main

def main():
    _folder = RAIZ / "logs/locks"
    _lock = _folder / "rm07_publicacao.lock"

    if not _folder.is_dir() or _folder.is_symlink():
        raise SystemExit(
            "RM07_LOCK_BLOQUEADO: diretorio ausente"
        )

    try:
        _fd = _rm07_os.open(
            _lock, _rm07_os.O_RDONLY | _rm07_os.O_NOFOLLOW
        )
    except OSError as exc:
        raise SystemExit(
            "RM07_LOCK_BLOQUEADO: arquivo ausente ou invalido"
        ) from exc

    with _rm07_os.fdopen(_fd, "rb") as _handle:
        _rm07_fcntl.flock(_handle.fileno(), _rm07_fcntl.LOCK_SH)
        try:
            return _rm07_original_main()
        finally:
            _rm07_fcntl.flock(_handle.fileno(), _rm07_fcntl.LOCK_UN)

if __name__ == "__main__":
    sys.exit(main())
