#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
rm06_resultados_estabilidade_inferencia.py — seção 4.6 do capítulo de Resultados.

Consolida TRÊS claims que vivem em produtores distintos e NÃO podem ser
misturados:

    C01   inferência sobre perda quadrática        17-Fase 4
    C04   inferência sobre RankIC transversal      S02-Fase 5
    C06   estabilidade explicativa entre janelas   16-Fase 4

São três estimandos, três unidades inferenciais e três famílias de hipóteses.
Um p-value do 17 e um p-value do S02 não são comparáveis nem somáveis, e a
RM06 nunca os empilha num único arquivo.

C06 usa SOMENTE resultados posteriores ao 16-I02: o Jaccard com preenchimento
por zeros não existe mais e não pode ser citado. `k_effective` viaja junto com
cada linha.

Camada RM. Não treina, não recalcula previsão, não refaz SHAP, não reestima
inferência — os p-values e os IC são transportados, não recalculados.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import numpy as np                                          # noqa: E402
import pandas as pd                                         # noqa: E402

from glaciano.consolidacao import Consolidador             # noqa: E402

SECAO = "4.6"


def main() -> int:
    argparse.ArgumentParser(description="RM06 — estabilidade e inferencia.").parse_args()
    c = Consolidador("RM06", "resultados_estabilidade_inferencia", SECAO, RAIZ,
                     claims=["C01", "C04", "C06"])
    print("RM06 · %s Estabilidade explicativa e inferência" % SECAO)

    c.exigir("outputs/reports/16_jaccard.parquet",
             "outputs/reports/16_correlacao_rankings.parquet",
             "outputs/reports/16_estabilidade_sinal.parquet",
             "outputs/reports/16_persistencia_features.parquet",
             "outputs/reports/16_incidentes.json",
             "outputs/reports/17_diebold_mariano.parquet",
             "outputs/reports/17_newey_west.parquet",
             "outputs/reports/17_bootstrap.parquet",
             "outputs/reports/17_familias_hipoteses.csv",
             "outputs/reports/S02_inferencia_rankic.parquet",
             "outputs/reports/S02_familias_hipoteses.csv",
             "outputs/reports/S06_consolidacao_claims.csv")

    jac = c.ler("outputs/reports/16_jaccard.parquet")
    cor = c.ler("outputs/reports/16_correlacao_rankings.parquet")
    sin = c.ler("outputs/reports/16_estabilidade_sinal.parquet")
    per = c.ler("outputs/reports/16_persistencia_features.parquet")
    dm = c.ler("outputs/reports/17_diebold_mariano.parquet")
    nw = c.ler("outputs/reports/17_newey_west.parquet")
    bs = c.ler("outputs/reports/17_bootstrap.parquet")
    fam17 = c.ler("outputs/reports/17_familias_hipoteses.csv")
    s2 = c.ler("outputs/reports/S02_inferencia_rankic.parquet")
    fam2 = c.ler("outputs/reports/S02_familias_hipoteses.csv")
    claims = c.ler("outputs/reports/S06_consolidacao_claims.csv")


    # R01: registro em memoria; nenhuma escrita antes das travas.
    pendentes = []

    def registrar(*args, **kwargs):
        pendentes.append((args, kwargs))

    # ------------------------------------------------- C06, estabilidade
    for d, nome, ordem in (
            (jac, "rm06_jaccard.csv",
             ["target", "horizon", "model", "window_a", "window_b", "k_requested"]),
            (cor, "rm06_correlacao_rankings.csv",
             ["target", "horizon", "model", "window_a", "window_b"]),
            (sin, "rm06_estabilidade_sinal.csv",
             ["target", "horizon", "model", "feature"]),
            (per, "rm06_persistencia_features.csv",
             ["target", "horizon", "model", "k", "feature"])):
        x = d.copy()
        x["claim"] = "C06"
        x["posterior_ao_16_I02"] = True
        registrar(x, nome, ordem, "16-Fase 4, resultados posteriores ao 16-I02",
                 claim="C06")

    # ------------------------------------------------------ C01, o 17
    for d, nome in ((dm, "rm06_diebold_mariano.csv"),
                    (nw, "rm06_newey_west.csv"), (bs, "rm06_bootstrap.csv")):
        x = d.copy()
        x["claim"] = "C01"
        x["estimando"] = "media temporal da diferenca semanal de perda quadratica"
        x["p_values_recalculados_no_RM06"] = False
        registrar(x, nome, ["target", "horizon", "model_a", "model_b"],
                 "17-Fase 4 — inferência transportada, não recalculada", claim="C01")

    # ------------------ resumo inferencial, com os dois claims SEPARADOS
    r17 = (dm.groupby("correction_family_id")
           .agg(target=("target", "first"), horizon=("horizon", "first"),
                n_hipoteses=("decision", "size"),
                n_significativas=("p_adjusted", lambda s: int((s < 0.05).sum())),
                n_referencia_melhor=("decision",
                                     lambda s: int((s == "referencia_melhor").sum())),
                n_sem_evidencia=("decision",
                                 lambda s: int((s == "sem_evidencia").sum())))
           .reset_index())
    r17["claim"] = "C01"
    r17["fonte"] = "17-Fase 4"
    r17["estimando"] = "perda quadratica"
    r17["unidade_inferencial"] = "serie semanal de d_t"
    r17["correcao"] = "Holm por target x horizonte"

    r2 = (s2.groupby("family_id")
          .agg(target=("target", "first"), horizon=("horizon", "first"),
               n_hipoteses=("status", "size"),
               n_significativas=("p_adjusted_holm", lambda s: int((s < 0.05).sum())),
               n_testaveis=("status", lambda s: int((s == "TESTAVEL").sum())))
          .reset_index().rename(columns={"family_id": "correction_family_id"}))
    r2["claim"] = "C04"
    r2["fonte"] = "S02-Fase 5"
    r2["estimando"] = "media temporal do RankIC semanal"
    r2["unidade_inferencial"] = "serie semanal de RankIC"
    r2["correcao"] = "Holm por target x horizonte"
    r2["n_referencia_melhor"] = np.nan
    r2["n_sem_evidencia"] = np.nan

    res = pd.concat([r17, r2], ignore_index=True)
    res["nao_comparavel_entre_claims"] = True
    registrar(res, "rm06_inferencia_resumo.csv",
             ["claim", "target", "horizon"],
             "17-Fase 4 (C01) e S02-Fase 5 (C04) — estimandos DIFERENTES, "
             "empilhados só para leitura, nunca somados")

    # -------------------------------------------------- C04, série completa
    x = s2.copy()
    x["claim"] = "C04"
    x["estimando"] = "media temporal do RankIC semanal"
    x["p_values_recalculados_no_RM06"] = False
    registrar(x, "rm06_inferencia_rankic.csv",
             ["target", "horizon", "model"],
             "S02_inferencia_rankic.parquet — inferência transportada", claim="C04")

    # -------------------------------------------------------------- travas
    erros = []
    nc = {r.claim_id: json.loads(r.numeros_centrais) for r in claims.itertuples()}
    if int((dm.decision == "referencia_melhor").sum()) != nc["C01"]["referencia_melhor"]:
        erros.append("C01 divergente da ETAPA 7")
    if int((s2.p_adjusted_holm < 0.05).sum()) != nc["C04"]["significativas_holm"]:
        erros.append("C04 divergente da ETAPA 7")
    ej = jac[jac.status == "ESTIMAVEL"]
    for k, v in nc["C06"]["jaccard_mediano_por_K"].items():
        obt = round(float(ej[ej.k_requested == int(k)].jaccard.median()), 4)
        if abs(obt - float(v)) > 1e-4:
            erros.append("C06 Jaccard K=%s: %s != ETAPA 7 %s" % (k, obt, v))
    if "k_effective_a" not in jac.columns:
        erros.append("Jaccard sem k_effective — resultado anterior ao 16-I02")
    if set(res.claim) != {"C01", "C04"}:
        erros.append("resumo inferencial com claim inesperado")
    if len(r17) != 10 or len(r2) != 10:
        erros.append("famílias: 17 tem %d e S02 tem %d, esperado 10 cada"
                     % (len(r17), len(r2)))
    if not np.allclose(dm.p_adjusted, c.ler("outputs/reports/17_diebold_mariano.parquet")
                       .p_adjusted, rtol=0, atol=0):
        erros.append("p ajustado do 17 foi alterado")

    # R01: auditoria de cobertura, familias e proveniencia.
    rm06_inc = json.loads(
        (RAIZ / "outputs/reports/16_incidentes.json").read_text(
            encoding="utf-8"
        )
    )
    rm06_ids = {
        v["incidente"]: v
        for v in rm06_inc
    } if isinstance(rm06_inc, list) else {}

    if set(rm06_ids) != {"16-I01", "16-I02"}:
        erros.append("16 incidentes declarados divergentes")
    else:
        if rm06_ids["16-I01"].get("status") != "FECHADO":
            erros.append("16-I01 nao fechado")
        i02 = rm06_ids["16-I02"]
        if i02.get("status") != "VALIDADO_NA_EXECUCAO":
            erros.append("16-I02 nao validado")
        if i02.get("topk_completado_com_shap_zero") is not False:
            erros.append("16-I02 top-K preenchido com zero")
        if i02.get("denominador_persistencia") != "n_janelas_elegiveis_feature":
            erros.append("16-I02 denominador de persistencia divergente")

    # C01: mesmas 120 comparacoes nos tres resultados do 17.
    rm06_chave17 = ["target", "horizon", "model_a", "model_b"]
    rm06_chaves17 = [
        set(d[rm06_chave17].itertuples(index=False, name=None))
        for d in (dm, nw, bs)
    ]
    if (
        len(dm) != 120 or len(nw) != 120 or len(bs) != 120
        or any(d.duplicated(rm06_chave17).any() for d in (dm, nw, bs))
        or not (rm06_chaves17[0] == rm06_chaves17[1] == rm06_chaves17[2])
    ):
        erros.append("C01 cobertura de 120 comparacoes divergente")

    if (
        int(dm.decision.eq("sem_evidencia").sum())
        != int(nc["C01"]["sem_evidencia"])
        or int(dm.decision.eq("modelo_melhor").sum())
        != int(nc["C01"]["modelo_melhor"])
        or int(dm.p_adjusted.lt(0.05).sum())
        != int(nc["C01"]["p_holm_menor_005"])
    ):
        erros.append("C01 decisoes ou p-Holm divergentes da ETAPA 7")

    if (
        dm.p_adjusted.isna().any()
        or not np.isfinite(dm.p_adjusted.to_numpy(dtype=float)).all()
        or not dm.p_adjusted.between(0, 1).all()
    ):
        erros.append("C01 p-values ajustados invalidos")

    # Familias C01: 10 familias de 12 hipoteses.
    if (
        len(fam17) != 10
        or fam17.correction_family_id.duplicated().any()
        or len(r17) != 10
        or set(fam17.correction_family_id) != set(r17.correction_family_id)
        or not r17.n_hipoteses.eq(12).all()
        or not fam17.n_hipoteses.eq(12).all()
        or not fam17.correction_method.str.lower().eq("holm").all()
    ):
        erros.append("C01 familias de hipoteses inconsistentes")
    else:
        rm06_f17 = fam17.set_index("correction_family_id")
        for z in r17.itertuples(index=False):
            f = rm06_f17.loc[z.correction_family_id]
            if (
                z.target != f.target
                or int(z.horizon) != int(f.horizon)
                or z.n_referencia_melhor + z.n_sem_evidencia != 12
            ):
                erros.append("C01 composicao da familia divergente")
                break

    # C04: RankIC e suas familias, sem reestimar inferencia.
    if (
        len(s2) != 100
        or s2.duplicated(["target", "horizon", "model"]).any()
        or int(s2.status.eq("TESTAVEL").sum()) != 100
        or int(s2.p_adjusted_holm.lt(0.05).sum())
        != int(nc["C04"]["significativas_holm"])
    ):
        erros.append("C04 cobertura ou significancia divergente")

    if (
        s2.p_adjusted_holm.isna().any()
        or not np.isfinite(s2.p_adjusted_holm.to_numpy(dtype=float)).all()
        or not s2.p_adjusted_holm.between(0, 1).all()
    ):
        erros.append("C04 p-values ajustados invalidos")

    if (
        len(fam2) != 10
        or fam2.family_id.duplicated().any()
        or len(r2) != 10
        or set(fam2.family_id) != set(r2.correction_family_id)
        or not r2.n_hipoteses.eq(10).all()
        or not r2.n_testaveis.eq(10).all()
    ):
        erros.append("C04 familias de hipoteses inconsistentes")
    else:
        rm06_f2 = fam2.set_index("family_id")
        for z in r2.itertuples(index=False):
            f = rm06_f2.loc[z.correction_family_id]
            if (
                z.n_hipoteses != int(f.n_planejadas)
                or z.n_testaveis != int(f.n_testaveis)
                or z.n_significativas != int(f.n_significativas)
            ):
                erros.append("C04 contagens por familia divergentes")
                break

    # C06: suporte efetivo, 1188 pares e 3 valores de K.
    rm06_par = ["target", "horizon", "model", "window_a", "window_b"]
    rm06_jkey = rm06_par + ["k_requested"]

    if (
        len(jac) != 3564
        or jac.duplicated(rm06_jkey).any()
        or len(cor) != 1188
        or cor.duplicated(rm06_par).any()
        or set(jac.k_requested) != {10, 20, 50}
        or set(jac[rm06_par].itertuples(index=False, name=None))
        != set(cor[rm06_par].itertuples(index=False, name=None))
    ):
        erros.append("C06 cobertura de pares e K divergente")

    rm06_ej = jac.loc[jac.status.eq("ESTIMAVEL")]
    rm06_inval = jac.loc[
        jac.status.eq("SHAP_NAO_ADMISSIVEL_ADITIVIDADE")
    ]

    if (
        len(rm06_ej) != int(nc["C06"]["estimaveis"])
        or len(rm06_inval) != 24
        or len(rm06_ej) + len(rm06_inval) != len(jac)
    ):
        erros.append("C06 status e quantidade de Jaccard divergentes")

    if (
        rm06_ej.jaccard.isna().any()
        or not np.isfinite(rm06_ej.jaccard.to_numpy(dtype=float)).all()
        or not rm06_ej.jaccard.between(0, 1).all()
        or rm06_ej[["k_effective_a", "k_effective_b"]].isna().any().any()
        or not rm06_ej.k_effective_a.gt(0).all()
        or not rm06_ej.k_effective_b.gt(0).all()
        or not rm06_ej.k_effective_a.le(rm06_ej.k_requested).all()
        or not rm06_ej.k_effective_b.le(rm06_ej.k_requested).all()
    ):
        erros.append("C06 Jaccard ou k_effective invalido")

    if (
        len(sin) != 17070
        or len(per) != 51210
        or set(per.k) != {10, 20, 50}
    ):
        erros.append("C06 cobertura sinal ou persistencia divergente")

    # Separacao dos dois estimandos no resumo.
    if (
        len(res) != 20
        or set(res.claim) != {"C01", "C04"}
        or res.duplicated(["claim", "target", "horizon"]).any()
        or not res.nao_comparavel_entre_claims.eq(True).all()
        or not res.loc[res.claim.eq("C01"), "fonte"].eq("17-Fase 4").all()
        or not res.loc[res.claim.eq("C04"), "fonte"].eq("S02-Fase 5").all()
        or not res.loc[res.claim.eq("C04"), "n_referencia_melhor"].isna().all()
        or not res.loc[res.claim.eq("C04"), "n_sem_evidencia"].isna().all()
        or not res.loc[res.claim.eq("C01"), "n_testaveis"].isna().all()
    ):
        erros.append("C01 e C04 estimandos ou familias misturados")

    if erros:
        raise SystemExit("RM06 travas violadas: %s" % erros)

    c.nota("tres_claims_separados", {
        "C01": {"fonte": "17-Fase 4", "estimando": "perda quadratica",
                "referencia_melhor": int((dm.decision == "referencia_melhor").sum()),
                "modelo_melhor": 0},
        "C04": {"fonte": "S02-Fase 5", "estimando": "RankIC",
                "significativas_holm": int((s2.p_adjusted_holm < 0.05).sum())},
        "C06": {"fonte": "16-Fase 4", "posterior_ao_16_I02": True,
                "jaccard_mediano_K20": float(
                    ej[ej.k_requested == 20].jaccard.median())},
        "AVISO": "tres estimandos, tres unidades inferenciais, tres familias. "
                 "p-values de claims diferentes nao sao comparaveis nem somaveis."})

    # R01: publicar somente apos todas as verificacoes.
    for args, kwargs in pendentes:
        c.gravar(*args, **kwargs)

    c.fechar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
