#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
rm05_resultados_explicabilidade.py — seção 4.5 do capítulo de Resultados.

Consolida a explicabilidade das três finalistas e o claim C07.

C07 VEM DO PRODUTO CONGELADO DO S04-Fase 5. A RM05 NÃO lê
14_contrastes_blocos.parquet e NÃO reconstrói o cruzamento SHAP x ablation.
Cada análise científica acontece UMA vez: o S04 calcula, a RM05 consolida, o 18
vira figdata, o 20 desenha. Reabrir 14 e 15 aqui criaria uma segunda origem
para o mesmo resultado.

IMPORTÂNCIA NÃO É CAUSALIDADE, e saliência não é utilidade. Os dois avisos
ficam em coluna, não em comentário — quem ler o CSV sem ler o artigo precisa
encontrar a restrição no próprio dado.

HERANÇA DO 15-I02: a janela j07 de lightgbm x retorno_total x h13 não tem SHAP
admissível. Ela permanece visível na cobertura, com status próprio, e não é
substituída nem imputada.

HERANÇA DO 16-I02: `mean_abs_shap = 0` em bloco ATIVO é resultado, não
ausência. O top-K desta seção usa suporte efetivo.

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
import yaml                                                 # noqa: E402

from glaciano.consolidacao import Consolidador             # noqa: E402

SECAO = "4.5"
TOL = 1e-12


def main() -> int:
    argparse.ArgumentParser(description="RM05 — explicabilidade.").parse_args()
    c = Consolidador("RM05", "resultados_explicabilidade", SECAO, RAIZ,
                     claims=["C07"])
    print("RM05 · %s Explicabilidade dos modelos finalistas" % SECAO)

    cfg = yaml.safe_load(open(RAIZ / "config" / "config.yaml", encoding="utf-8"))
    k_princ = int(cfg["explicabilidade"]["top_k"])

    c.exigir("outputs/reports/15_shap_global.parquet",
             "outputs/reports/15_shap_janela.parquet",
             "outputs/reports/15_shap_sinal.parquet",
             "outputs/reports/15_linhagem_features_completa.csv",
             "outputs/reports/15_shap_valores_manifest.csv",
             "outputs/reports/S04_concordancia_por_celula.parquet",
             "outputs/reports/S04_shap_versus_ablation.parquet",
             "outputs/reports/S06_consolidacao_claims.csv",
             "data/processed/07_registro_features.csv")

    glo = c.ler("outputs/reports/15_shap_global.parquet")
    jan = c.ler("outputs/reports/15_shap_janela.parquet")
    sin = c.ler("outputs/reports/15_shap_sinal.parquet")
    lin = c.ler("outputs/reports/15_linhagem_features_completa.csv")
    mf = c.ler("outputs/reports/15_shap_valores_manifest.csv")
    s4c = c.ler("outputs/reports/S04_concordancia_por_celula.parquet")
    s4b = c.ler("outputs/reports/S04_shap_versus_ablation.parquet")
    claims = c.ler("outputs/reports/S06_consolidacao_claims.csv")

    aviso = "importancia NAO e causalidade; saliencia NAO e utilidade preditiva"

    # RM05-R01: preparar produtos em memoria.
    # Nenhum CSV e gravado antes das travas finais.
    pendentes = []

    def registrar(*args, **kwargs):
        pendentes.append((args, kwargs))

    # ------------------------------------------------------------ global
    g = glo.copy()
    g["aviso_interpretativo"] = aviso
    registrar(g, "rm05_shap_global.csv", ["target", "horizon", "model", "rank"],
             "15_shap_global.parquet")

    # ------------------------------------------------------------ janela
    j = jan.copy()
    j["shap_zero_em_feature_ativa"] = j.mean_abs_shap == 0
    registrar(j, "rm05_shap_janela.csv",
             ["target", "horizon", "model", "window", "rank"],
             "15_shap_janela.parquet")

    # -------------------------------------------------------- por bloco
    tot = jan.groupby(["target", "horizon", "model", "window"]).mean_abs_shap.sum()
    pb = (jan.groupby(["target", "horizon", "model", "window", "source_block"])
          .agg(soma_mean_abs_shap=("mean_abs_shap", "sum"),
               n_features=("feature", "nunique"),
               n_features_nao_nulas=("mean_abs_shap", lambda s: int((s > 0).sum())))
          .reset_index())
    pb["total_da_janela"] = pb.set_index(
        ["target", "horizon", "model", "window"]).index.map(tot).values
    pb["share"] = np.where(pb.total_da_janela > 0,
                           pb.soma_mean_abs_shap / pb.total_da_janela, 0.0)
    pb["aviso_interpretativo"] = aviso
    registrar(pb, "rm05_shap_bloco.csv",
             ["target", "horizon", "model", "window", "source_block"],
             "15_shap_janela.parquet agregado por bloco declarado")

    # ------------------------------------------------------ top features
    # 16-I02: só candidatas de atribuição POSITIVA entram no top-K.
    cand = jan[jan.mean_abs_shap > 0]
    top = (cand.sort_values(["mean_abs_shap", "feature"], ascending=[False, True])
           .groupby(["target", "horizon", "model", "window"]).head(k_princ)
           .copy())
    top["k_requested"] = k_princ
    top["k_effective_da_janela"] = top.set_index(
        ["target", "horizon", "model", "window"]).index.map(
        cand.groupby(["target", "horizon", "model", "window"]).size()).values
    top["k_effective_da_janela"] = np.minimum(top.k_effective_da_janela, k_princ)
    top["completado_com_zeros"] = False
    registrar(top, "rm05_top_features.csv",
             ["target", "horizon", "model", "window", "rank"],
             "15_shap_janela.parquet, top-K com suporte efetivo (16-I02)")

    # ---------------------------------------------------------- sinal
    s = sin.copy()
    s["ausencia_nao_e_sinal_zero"] = True
    registrar(s, "rm05_sinal_features.csv",
             ["target", "horizon", "model", "window", "feature"],
             "15_shap_sinal.parquet")

    # ------------------------------ C07, consolidado do S04 e NÃO refeito
    conc = s4c.copy()
    conc["claim"] = "C07"
    conc["fonte"] = "S04-Fase 5"
    conc["refeito_no_RM05"] = False
    conc["leu_14_contrastes_blocos"] = False
    conc["aviso_interpretativo"] = (
        "diferenca entre ATRIBUICAO DENTRO DO MODELO e CONTRIBUICAO PREDITIVA "
        "MARGINAL; NAO invalida o SHAP")
    registrar(conc, "rm05_shap_versus_utilidade.csv",
             ["target", "horizon", "window"],
             "S04_concordancia_por_celula.parquet — produto congelado, NÃO refeito",
             claim="C07")

    # -------------------------------------------------------------- travas
    erros = []
    if "14_contrastes_blocos.parquet" in " ".join(c.entradas):
        erros.append("RM05 declarou o 14 como entrada — proibido pelo ARQ-I01")
    if not np.allclose(conc.rho_spearman.dropna(),
                       s4c.rho_spearman.dropna(), rtol=0, atol=0):
        erros.append("valores do S04 alterados ao consolidar")
    n7 = json.loads(claims[claims.claim_id == "C07"].iloc[0].numeros_centrais)
    est = conc[conc.status == "ESTIMAVEL"]
    if abs(float(est.rho_spearman.median()) - n7["rho_mediano"]) > 1e-4:
        erros.append("rho mediano %s != ETAPA 7 %s"
                     % (est.rho_spearman.median(), n7["rho_mediano"]))
    if int(est.top1_agreement.sum()) != int(n7["top1_agreement"].split("/")[0]):
        erros.append("top1 agreement divergente da ETAPA 7")
    if len(est) != n7["estimaveis"]:
        erros.append("células estimáveis %d != ETAPA 7 %d" % (len(est), n7["estimaveis"]))
    if (pb.share < -TOL).any() or (pb.share > 1 + TOL).any():
        erros.append("share de bloco fora de [0,1]")
    soma = pb.groupby(["target", "horizon", "model", "window"]).share.sum()
    if not np.allclose(soma[soma > 0], 1.0, atol=1e-9):
        erros.append("shares de bloco não somam 1 dentro da janela")
    if (top.mean_abs_shap <= 0).any():
        erros.append("top-K com atribuição não positiva — viola 16-I02")
    if (top.groupby(["target", "horizon", "model", "window"]).size() > k_princ).any():
        erros.append("top-K maior que K")
    # 15-I02 permanece visível
    inval = mf[~mf.valida_para_agregacao]
    if len(inval) != 1:
        erros.append("cobertura do 15 com %d janelas inválidas, esperado 1" % len(inval))

    # RM05-R01: verificacoes adicionais antes de qualquer gravacao.

    # C07 — cobertura, estados e distribuicao congelados.
    if len(conc) != int(n7["celulas_planejadas"]):
        erros.append("C07 quantidade de celulas planejadas divergente")

    insuf = conc[
        conc.status == "SUPORTE_BLOCOS_INSUFICIENTE"
    ]

    if len(insuf) != int(n7["suporte_insuficiente"]):
        erros.append("C07 suporte insuficiente divergente")

    if not conc.status.isin([
        "ESTIMAVEL",
        "SUPORTE_BLOCOS_INSUFICIENTE"
    ]).all():
        erros.append("C07 estado de celula inesperado")

    if not conc.model.eq("xgboost").all():
        erros.append("C07 familia diferente do portador xgboost")

    if not est.rho_spearman.notna().all():
        erros.append("C07 celula estimavel sem rho")

    if not est.rho_spearman.between(-1, 1).all():
        erros.append("C07 rho fora de [-1,1]")

    if not insuf.rho_spearman.isna().all():
        erros.append("C07 suporte insuficiente com rho numerico")

    rho = est.rho_spearman

    if int(rho.gt(0).sum()) != int(n7["rho_positivo"]):
        erros.append("C07 quantidade de rho positivos divergente")

    if int(rho.lt(0).sum()) != int(n7["rho_negativo"]):
        erros.append("C07 quantidade de rho negativos divergente")

    if abs(float(rho.quantile(0.25)) - float(n7["q1"])) > 1e-4:
        erros.append("C07 primeiro quartil divergente")

    if abs(float(rho.quantile(0.75)) - float(n7["q3"])) > 1e-4:
        erros.append("C07 terceiro quartil divergente")

    if not est.top1_agreement.isin([0, 1]).all():
        erros.append("C07 concordancia top1 invalida")

    if not insuf.top1_agreement.isna().all():
        erros.append("C07 suporte insuficiente com top1 numerico")

    top1_denominador = int(n7["top1_agreement"].split("/")[1])

    if len(est) != top1_denominador:
        erros.append("C07 denominador top1 divergente")

    if len(est) > 0:
        pct_top1 = 100.0 * float(est.top1_agreement.sum()) / len(est)
        if abs(pct_top1 - float(n7["top1_pct"])) > 0.05:
            erros.append("C07 percentual top1 divergente")

    # O S04 deve entrar como produto congelado, sem recalculo.
    chave_s04 = ["model", "target", "horizon", "window"]

    if s4c.duplicated(chave_s04).any():
        erros.append("S04 concordancia com celulas duplicadas")

    if s4b.duplicated(chave_s04 + ["bloco"]).any():
        erros.append("S04 ablation com celula/bloco duplicado")

    if len(s4b) != 6 * len(s4c):
        erros.append("S04 cobertura de seis blocos divergente")

    if not s4b.model.eq("xgboost").all():
        erros.append("S04 ablation com familia diferente do portador")

    if not s4b.groupby(chave_s04).size().eq(6).all():
        erros.append("S04 cobertura por celula diferente de seis blocos")

    celulas_concordancia = set(
        s4c[chave_s04].itertuples(index=False, name=None)
    )
    celulas_ablacao = set(
        s4b[chave_s04].itertuples(index=False, name=None)
    )

    if celulas_concordancia != celulas_ablacao:
        erros.append("S04 celulas dos dois produtos divergentes")

    zero_ativo = s4b[
        s4b.shap_share_zero_em_bloco_ativo
    ]

    if (
        not zero_ativo.bloco_presente_no_shap.all()
        or not zero_ativo.shap_share.eq(0).all()
    ):
        erros.append("S04 SHAP zero em bloco ativo inconsistente")

    # Heranca 15-I02 — identidade da janela invalida.
    if len(inval) == 1:
        unidade = inval.iloc[0]
        identidade = (
            str(unidade.familia),
            str(unidade.target),
            int(unidade.horizonte),
            str(unidade.janela)
        )

        if identidade != (
            "lightgbm", "retorno_total", 13, "j07"
        ):
            erros.append("15-I02 identidade da janela invalida divergente")

    # A cobertura das janelas SHAP deve ser exatamente a cobertura
    # elegivel do manifesto, sem incluir janelas invalidas.
    manifesto_valido = mf[mf.valida_para_agregacao]

    unidades_manifesto = set(
        (
            z.target,
            int(z.horizonte),
            z.familia,
            z.janela
        )
        for z in manifesto_valido.itertuples(index=False)
    )

    unidades_shap = set(
        jan[["target", "horizon", "model", "window"]]
        .itertuples(index=False, name=None)
    )

    if unidades_manifesto != unidades_shap:
        erros.append("15-I02 cobertura SHAP divergente do manifesto")

    # Nao confundir SHAP zero com ausente.
    if (
        not np.isfinite(jan.mean_abs_shap).all()
        or jan.mean_abs_shap.lt(0).any()
    ):
        erros.append("SHAP por janela invalido")

    if not set(jan.feature).issubset(set(lin.feature)):
        erros.append("SHAP com feature sem linhagem declarada")

    # Compartimentos SHAP por bloco precisam ser numericamente validos.
    if not np.isfinite(
        pb[[
            "share",
            "soma_mean_abs_shap",
            "total_da_janela"
        ]].to_numpy(dtype=float)
    ).all():
        erros.append("SHAP por bloco contem valor nao finito")

    # Top-K efetivo — nenhuma posicao artificial preenchida com zero.
    chaves_janela = ["target", "horizon", "model", "window"]

    n_candidatas = cand.groupby(chaves_janela).size()
    n_esperado_top = int(
        n_candidatas.clip(upper=k_princ).sum()
    )

    if len(top) != n_esperado_top:
        erros.append("top-K quantidade de linhas divergente")

    if top.duplicated(chaves_janela + ["rank"]).any():
        erros.append("top-K rank duplicado")

    if not top.k_requested.eq(k_princ).all():
        erros.append("top-K parametro K divergente")

    if top.completado_com_zeros.any():
        erros.append("top-K completado artificialmente com zeros")

    n_por_janela = (
        top.groupby(chaves_janela).size()
    )

    if not n_por_janela.equals(
        n_candidatas.clip(upper=k_princ)
    ):
        erros.append("top-K suporte efetivo por janela divergente")

    esperado_efetivo = top.set_index(
        chaves_janela
    ).index.map(
        n_candidatas.clip(upper=k_princ)
    )

    if not np.array_equal(
        top.k_effective_da_janela.to_numpy(),
        np.asarray(esperado_efetivo)
    ):
        erros.append("top-K coluna k_effective divergente")

    if erros:
        raise SystemExit("RM05 travas violadas: %s" % erros)

    c.nota("c07", {"fonte": "S04-Fase 5", "refeito": False,
                   "leu_o_14": False,
                   "conferido_contra_etapa7": True,
                   "rho_mediano": float(est.rho_spearman.median()),
                   "top1_agreement": "%d/%d" % (int(est.top1_agreement.sum()), len(est))})
    c.nota("heranca_15_I02", {
        "janelas_sem_shap_admissivel": inval[["familia", "target", "horizonte",
                                              "janela"]].to_dict("records"),
        "substituida_ou_imputada": False})
    c.nota("heranca_16_I02", {
        "top_k_com_suporte_efetivo": True,
        "linhas_com_shap_zero_em_feature_ativa": int(j.shap_zero_em_feature_ativa.sum()),
        "essas_linhas_entram_no_denominador_e_nao_no_top_k": True})
    c.nota("finalistas", sorted(glo.model.unique()))
    # RM05-R01: publicar somente apos todas as travas.
    for args, kwargs in pendentes:
        c.gravar(*args, **kwargs)
    c.fechar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
