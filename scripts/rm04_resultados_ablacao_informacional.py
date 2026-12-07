#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
rm04_resultados_ablacao_informacional.py — seção 4.4 do capítulo de Resultados.

Consolida a contribuição incremental dos blocos informacionais: claims C05a
(remoção, âncora FULL), C05b (adição, âncora por grupo) e C05c (comparação no
suporte comum).

SEM PORTA S. Os três claims derivam todos do experimento de ablation do
14-Fase 3, e a RM04 o consome diretamente.

C05c É REPRODUZIDO, NÃO REDECIDIDO. A agregação sobre a interseção já foi
decidida na ETAPA 7 — interseção por elegibilidade, 54 células na remoção e 64
em A/D/I/M na adição, mesmas estatísticas descritivas. A RM04 refaz a conta e
EXIGE igualdade com os números congelados. Divergindo, FALHA: ela não decide
qual versão está certa.

DUAS COISAS QUE NÃO SÃO A MESMA:

    âncora    uniforme na remoção (FULL); heterogênea na adição
    suporte   desigual em ambos os casos

Por isso nenhum ranking agregado entre blocos é gravado sem a coluna que diz
sob qual âncora e sobre qual suporte ele foi construído.

Interpretação algébrica apenas. `efeito_mse > 0` significa que o cenário
alternativo teve MSE maior que a âncora — nada além disso.

Camada RM. Não treina, não recalcula previsão, não refaz SHAP, não reestima
inferência.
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

SECAO = "4.4"
ORDEM_CANONICA = ["C", "P", "D", "A", "I", "M"]
TOL = 1e-12          # igualdade com a ETAPA 7, declarada antes de comparar


def suporte_comum(sub: pd.DataFrame, blocos) -> dict:
    cel = {b: set(map(tuple, g[["target", "horizon", "window"]].values))
           for b, g in sub[sub.bloco.isin(blocos)].groupby("bloco")}
    inter = set.intersection(*cel.values())
    uniao = set.union(*cel.values())
    return {"celulas_por_bloco": {b: len(s) for b, s in sorted(cel.items())},
            "intersecao": inter, "n_intersecao": len(inter), "n_uniao": len(uniao),
            "suporte_identico": all(s == inter for s in cel.values())}


def estatisticas(v: pd.DataFrame) -> dict:
    return {
        "pct": v.groupby("bloco").efeito_mse
        .apply(lambda s: round(float((s < 0).mean()), 4)).to_dict(),
        "mediana": v.groupby("bloco").efeito_mse.median()
        .apply(lambda x: float("%.3g" % x)).to_dict()}


def main() -> int:
    argparse.ArgumentParser(description="RM04 — ablacao informacional.").parse_args()
    c = Consolidador("RM04", "resultados_ablacao_informacional", SECAO, RAIZ,
                     claims=["C05a", "C05b", "C05c"])
    print("RM04 · %s Contribuição incremental dos blocos" % SECAO)

    c.exigir("outputs/reports/14_contrastes_blocos.parquet",
             "outputs/reports/14_metricas_ablation.parquet",
             "outputs/reports/14_definicao_cenarios.csv",
             "outputs/reports/14_disponibilidade_blocos.csv",
             "outputs/reports/14_auditoria_ablation.csv",
             "outputs/reports/14_selecao_modelo_portador.csv",
             "outputs/reports/10_features_ativas.csv",
             "outputs/reports/S06_consolidacao_claims.csv")

    con = c.ler("outputs/reports/14_contrastes_blocos.parquet")
    mab = c.ler("outputs/reports/14_metricas_ablation.parquet")
    cen = c.ler("outputs/reports/14_definicao_cenarios.csv")
    dis = c.ler("outputs/reports/14_disponibilidade_blocos.csv")
    aud = c.ler("outputs/reports/14_auditoria_ablation.csv")
    por = c.ler("outputs/reports/14_selecao_modelo_portador.csv")
    claims = c.ler("outputs/reports/S06_consolidacao_claims.csv")

    # ------------------------------------------------------------ cenários
    ce = cen.merge(aud[["model", "target", "horizon", "window", "scenario",
                        "treinado"]],
                   on=["model", "target", "horizon", "window", "scenario"],
                   how="left")
    # RM04-C01: EXIGIR o portador, não degradar em NaN. Um CSV com a coluna
    # inteira nula pareceria completo e não seria — o mesmo padrão de falha que
    # o `x or -1` produziu no 12-I01.
    if "vencedor" not in por.columns:
        raise SystemExit("14_selecao_modelo_portador.csv sem a coluna `vencedor`")
    venc = por[por.vencedor == 1]
    if len(venc) != 1:
        raise SystemExit("portador não é unívoco: %d linhas com vencedor = 1"
                         % len(venc))
    portador = str(venc.model.iloc[0])
    if not portador or portador not in set(ce.model):
        raise SystemExit("portador %r ausente dos cenários do 14" % portador)
    ce["portador"] = ce.model == portador
    # RM04-R01: apenas registrar produtos em memoria.
    # Nenhuma gravacao oficial ocorre antes das travas.
    pendentes = []

    def registrar(d, nome, ordenar, fonte, claim=""):
        assert nome.startswith("rm04_") and nome.endswith(".csv")
        pendentes.append((d, nome, ordenar, fonte, claim))

    registrar(ce, "rm04_cenarios_ablacao.csv",
             ["target", "horizon", "window", "scenario"],
             "14_definicao_cenarios.csv, 14_auditoria_ablation.csv e "
             "14_selecao_modelo_portador.csv")

    registrar(mab, "rm04_metricas_ablacao.csv",
             ["target", "horizon", "window", "scenario", "metric"],
             "14_metricas_ablation.parquet")

    # ------------------------------------------- ganho incremental por bloco
    gi = con.copy()
    gi["ancora_uniforme_entre_blocos"] = gi.tipo_contraste.map(
        {"remocao": True, "adicao": False})
    estimavel = gi.status_contraste.eq("ESTIMAVEL")
    rem = gi.tipo_contraste.eq("remocao")
    adi = gi.tipo_contraste.eq("adicao")

    gi["interpretacao"] = np.select(
        [
            ~estimavel,
            estimavel & rem & gi.efeito_mse.gt(0),
            estimavel & rem & gi.efeito_mse.lt(0),
            estimavel & adi & gi.efeito_mse.gt(0),
            estimavel & adi & gi.efeito_mse.lt(0),
            estimavel & gi.efeito_mse.eq(0)
        ],
        [
            "NAO_ESTIMAVEL",
            "REMOCAO_AUMENTOU_MSE_BLOCO_FAVORAVEL",
            "REMOCAO_REDUZIU_MSE_BLOCO_DESFAVORAVEL",
            "ADICAO_REDUZIU_MSE_BLOCO_FAVORAVEL",
            "ADICAO_AUMENTOU_MSE_BLOCO_DESFAVORAVEL",
            "EFEITO_ESTIMADO_ZERO"
        ],
        default="INCONSISTENTE"
    )
    gi["leitura_causal"] = False
    registrar(gi, "rm04_ganho_incremental.csv",
             ["tipo_contraste", "target", "horizon", "window", "bloco"],
             "14_contrastes_blocos.parquet", claim="C05a e C05b")

    est = con[con.status_contraste == "ESTIMAVEL"]
    rm = est[est.tipo_contraste == "remocao"]
    ad = est[est.tipo_contraste == "adicao"]
    anc = ad.groupby("bloco").cenario_ancora.first()
    g1 = sorted(anc[anc == "CORE"].index)
    g2 = sorted(anc[anc != "CORE"].index)

    # ------------------------------------------------ consistência por bloco
    linhas = []
    for tipo, sub in (("remocao", rm), ("adicao", ad)):
        s = estatisticas(sub)
        for b in sorted(sub.bloco.unique()):
            v = sub[sub.bloco == b]
            linhas.append({
                "tipo_contraste": tipo, "bloco": b,
                "ancora": v.cenario_ancora.iloc[0],
                "alternativo": v.cenario_alternativo.iloc[0],
                "n_celulas_estimaveis": int(len(v)),
                "pct_efeito_negativo": s["pct"][b], "mediana_efeito": s["mediana"][b],
                "suporte": "DISPONIVEL_POR_BLOCO",
                "grupo_de_ancora": ("unico_FULL" if tipo == "remocao"
                                    else ("g1_CORE" if b in g1 else "g2_base_propria"))})
    cons = pd.DataFrame(linhas)
    registrar(cons, "rm04_consistencia_blocos.csv", ["tipo_contraste", "bloco"],
             "14_contrastes_blocos.parquet", claim="C05a e C05b")

    # -------------------------- C05c reproduzido e conferido contra a ETAPA 7
    sup_rm = suporte_comum(rm, ORDEM_CANONICA)
    sup_ad = suporte_comum(ad, g1)

    def no_comum(sub, blocos, inter):
        chave = sub[["target", "horizon", "window"]].apply(tuple, axis=1)
        return estatisticas(sub[chave.isin(inter) & sub.bloco.isin(blocos)])

    com_rm = no_comum(rm, ORDEM_CANONICA, sup_rm["intersecao"])
    com_ad = no_comum(ad, g1, sup_ad["intersecao"])

    linhas = []
    for tipo, blocos, sup, disp, com in (
            ("remocao", ORDEM_CANONICA, sup_rm, estatisticas(rm), com_rm),
            ("adicao_g1", g1, sup_ad, estatisticas(ad[ad.bloco.isin(g1)]), com_ad)):
        for b in [x for x in ORDEM_CANONICA if x in blocos]:
            linhas.append({
                "tipo_contraste": tipo, "bloco": b,
                "n_celulas_suporte_disponivel": sup["celulas_por_bloco"][b],
                "pct_suporte_disponivel": disp["pct"][b],
                "mediana_suporte_disponivel": disp["mediana"][b],
                "n_celulas_suporte_comum": sup["n_intersecao"],
                "pct_suporte_comum": com["pct"][b],
                "mediana_suporte_comum": com["mediana"][b],
                "suporte_identico_entre_blocos": sup["suporte_identico"],
                "comparabilidade": ("DIRETA_ENTRE_OS_BLOCOS" if sup["suporte_identico"]
                                    else "NAO_DIRETA_SUPORTE_DESIGUAL")})
    rb = pd.DataFrame(linhas)
    rb["ordem_canonica"] = rb.bloco.map({b: i for i, b in enumerate(ORDEM_CANONICA)})
    registrar(rb, "rm04_ranking_blocos.csv", ["tipo_contraste", "ordem_canonica"],
             "14_contrastes_blocos.parquet, reagregado na interseção conforme a "
             "regra congelada na ETAPA 7", claim="C05c")

    # -------------------------------------------------------------- travas
    erros = []

    if gi.interpretacao.eq("INCONSISTENTE").any():
        erros.append("interpretacao inconsistente com tipo e sinal")

    if int(gi.status_contraste.eq("ESTIMAVEL").sum()) != 848:
        erros.append("quantidade de contrastes estimaveis divergente")

    if int(gi.interpretacao.eq("NAO_ESTIMAVEL").sum()) != 280:
        erros.append("quantidade de contrastes nao estimaveis divergente")

    if int(gi.interpretacao.eq("EFEITO_ESTIMADO_ZERO").sum()) != 26:
        erros.append("quantidade de efeitos estimados iguais a zero divergente")

    if not gi.loc[
        gi.status_contraste.ne("ESTIMAVEL"), "efeito_mse"
    ].isna().all():
        erros.append("contraste nao estimavel com efeito numerico")

    n5c = json.loads(claims[claims.claim_id == "C05c"].iloc[0].numeros_centrais)
    n5a = json.loads(claims[claims.claim_id == "C05a"].iloc[0].numeros_centrais)
    n5b = json.loads(claims[claims.claim_id == "C05b"].iloc[0].numeros_centrais)

    def conferir(rotulo, obtido, congelado):
        for k, v in congelado.items():
            if k not in obtido:
                erros.append("%s: bloco %s ausente" % (rotulo, k))
            elif abs(float(obtido[k]) - float(v)) > TOL:
                erros.append("%s bloco %s: RM04 %s != ETAPA 7 %s"
                             % (rotulo, k, obtido[k], v))

    conferir("C05a pct", estatisticas(rm)["pct"], n5a["pct_efeito_negativo"])
    conferir("C05b g1 pct", estatisticas(ad[ad.bloco.isin(g1)])["pct"],
             n5b["grupo_1_pct_efeito_negativo"])
    conferir("C05c remocao pct", com_rm["pct"], n5c["remocao"]["pct_efeito_negativo"])
    conferir("C05c adicao pct", com_ad["pct"], n5c["adicao_g1"]["pct_efeito_negativo"])
    # RM04-R01: verificar tambem medianas e contagens.
    conferir("C05a mediana", estatisticas(rm)["mediana"],
             n5a["mediana"])
    conferir("C05a n por bloco",
             rm.groupby("bloco").size().to_dict(),
             n5a["suporte"]["celulas_por_bloco"])

    conferir("C05b g1 mediana",
             estatisticas(ad[ad.bloco.isin(g1)])["mediana"],
             n5b["grupo_1_mediana"])
    conferir("C05b g2 pct",
             estatisticas(ad[ad.bloco.isin(g2)])["pct"],
             n5b["grupo_2_pct_efeito_negativo"])
    conferir("C05b g2 mediana",
             estatisticas(ad[ad.bloco.isin(g2)])["mediana"],
             n5b["grupo_2_mediana"])

    conferir("C05c remocao mediana", com_rm["mediana"],
             n5c["remocao"]["mediana"])
    conferir("C05c adicao mediana", com_ad["mediana"],
             n5c["adicao_g1"]["mediana"])

    conferir("C05c remocao n por bloco",
             {b: sup_rm["n_intersecao"] for b in ORDEM_CANONICA},
             n5c["remocao"]["n_por_bloco"])
    conferir("C05c adicao n por bloco",
             {b: sup_ad["n_intersecao"] for b in g1},
             n5c["adicao_g1"]["n_por_bloco"])

    if set(g1) != set(n5b["grupo_1_ancora_CORE"]):
        erros.append("C05b grupo de ancora CORE divergente")

    if {b: anc[b] for b in g2} != n5b["grupo_2_ancoras"]:
        erros.append("C05b ancoras do grupo 2 divergentes")

    if sorted(rm.cenario_ancora.unique()) != n5a["ancora"]:
        erros.append("C05a ancora de remocao divergente")

    if sup_rm["n_intersecao"] != n5c["remocao"]["n_celulas_comuns"]:
        erros.append("interseção da remoção %d != ETAPA 7 %d"
                     % (sup_rm["n_intersecao"], n5c["remocao"]["n_celulas_comuns"]))
    if sup_ad["n_intersecao"] != n5c["adicao_g1"]["n_celulas_comuns"]:
        erros.append("interseção da adição %d != ETAPA 7 %d"
                     % (sup_ad["n_intersecao"], n5c["adicao_g1"]["n_celulas_comuns"]))
    if gi.duplicated(["tipo_contraste", "target", "horizon", "window", "bloco"]).any():
        erros.append("contraste duplicado")
    if len(gi) != len(con):
        erros.append("ganho incremental alterou o número de contrastes")
    if not con[con.status_contraste != "ESTIMAVEL"].efeito_mse.isna().all():
        erros.append("contraste não estimável com efeito não nulo")
    if (cons.groupby("tipo_contraste").bloco.nunique() != 6).any():
        erros.append("consistência sem os seis blocos em algum tipo")
    if erros:
        raise SystemExit("RM04 travas violadas: %s" % erros)

    c.nota("c05c_conferido_contra_etapa7", {
        "tolerancia": TOL, "divergencias": 0,
        "regra": "a RM04 REPRODUZ a agregação; não decide qual versão está certa"})
    c.nota("suporte", {
        "remocao": {k: v for k, v in sup_rm.items() if k != "intersecao"},
        "adicao_g1": {k: v for k, v in sup_ad.items() if k != "intersecao"}})
    c.nota("portador", {"modelo": portador,
                        "fonte": "14_selecao_modelo_portador.csv",
                        "exigido_explicitamente": True, "degradacao_para_NaN": False})
    c.nota("ancoras", {"remocao": sorted(rm.cenario_ancora.unique()),
                       "adicao_g1_CORE": g1,
                       "adicao_g2_base_propria": {b: anc[b] for b in g2}})
    c.nota("interpretacao_contrastes_R01", {
        "convencao_remocao": "mse_alternativo - mse_ancora",
        "convencao_adicao": "mse_ancora - mse_alternativo",
        "efeito_positivo": "favoravel_ao_bloco",
        "efeito_zero_distinto_de_ausente": True,
        "n_estimaveis": 848,
        "n_nao_estimaveis": 280,
        "n_efeitos_zero": 26,
        "fonte": "14_contrastes_blocos.parquet",
        "valores_cientificos_alterados": False
    })

    # A partir deste ponto, todas as travas foram aprovadas.
    assert len(pendentes) == 5
    nomes = [item[1] for item in pendentes]
    assert len(set(nomes)) == 5

    for quadro, nome, ordem, fonte, claim in pendentes:
        c.gravar(quadro, nome, ordem, fonte, claim=claim)

    c.fechar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
