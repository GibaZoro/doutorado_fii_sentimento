#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
rm03_resultados_previsao_oos.py — seção 4.3 do capítulo de Resultados.

RM03-I01: NÃO empilha as previsões. Elas já são produto canônico dos 1.316
parquets do 11 e do 12, e empilhá-las aqui produziria 9.079.523 linhas e 0,96 GB
de terceira cópia sem consumidor declarado. `outputs/predictions/` permanece a
ÚNICA fonte observação a observação; a RM03 grava um INVENTÁRIO, com SHA-256 de
cada arquivo de origem.

MÉDIA DE R2 ENTRE JANELAS NÃO É R2. O 13 calcula por janela; agregar por média
ou mediana produz outra grandeza. Aqui a regra de agregação é declarada em
coluna própria e o R2 sobre suporte reunido NÃO é recalculado — ele vive no S01
e no S06. Confundir os dois produziu, numa leitura anterior, uma mediana de
-0,343 onde o valor agrupado é -0,012.

O claim C03 entra pela porta do S03-Fase 5, consolidado. A decomposição NÃO é
refeita aqui.

Camada RM. Não treina, não recalcula previsão, não refaz SHAP, não reestima
inferência.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import numpy as np                                          # noqa: E402
import pandas as pd                                         # noqa: E402
import yaml                                                 # noqa: E402

from glaciano.consolidacao import Consolidador, sha256      # noqa: E402

SECAO = "4.3"
RX = re.compile(r"(1[12])_pred__(.+?)__(.+?)__h(\d+)__(j\d+)\.parquet$")
DIAGNOSTICO = {"ols"}


def main() -> int:
    argparse.ArgumentParser(description="RM03 — previsao OOS.").parse_args()
    c = Consolidador("RM03", "resultados_previsao_oos", SECAO, RAIZ, claims=["C03"])
    print("RM03 · %s Desempenho preditivo fora da amostra" % SECAO)

    # RM03-R01: preparar todos os produtos antes de gravar.
    pendentes = []

    def registrar(d, nome, ordenar, fonte, claim=""):
        pendentes.append((d, nome, ordenar, fonte, claim))


    cfg = yaml.safe_load(open(RAIZ / "config" / "config.yaml", encoding="utf-8"))
    ref = cfg["modelos"]["referencia_principal"]
    if not ref:
        raise SystemExit("modelos.referencia_principal nulo no config — decisão "
                         "científica, não do agente")
    print("  referência principal congelada: %s" % ref)

    c.exigir("outputs/reports/13_metricas_oos.parquet",
             "outputs/reports/13_rankic_semanal.parquet",
             "outputs/reports/13_definicao_metricas.csv",
             "outputs/reports/11_classificacao_modelos.csv",
             "outputs/reports/12_classificacao_modelos.csv",
             "data/processed/09_splits_walkforward.parquet",
             "outputs/reports/S03_decomposicao_por_celula.parquet",
             "outputs/reports/S03_decomposicao_por_janela.parquet")

    met = c.ler("outputs/reports/13_metricas_oos.parquet")
    ric = c.ler("outputs/reports/13_rankic_semanal.parquet")
    defm = c.ler("outputs/reports/13_definicao_metricas.csv")
    cl11 = c.ler("outputs/reports/11_classificacao_modelos.csv")
    cl12 = c.ler("outputs/reports/12_classificacao_modelos.csv")
    s3c = c.ler("outputs/reports/S03_decomposicao_por_celula.parquet")
    s3j = c.ler("outputs/reports/S03_decomposicao_por_janela.parquet")

    # ------------------------------------------------------- INVENTÁRIO
    linhas = []
    for f in sorted((RAIZ / "outputs" / "predictions").glob("1[12]_pred__*.parquet")):
        m = RX.search(f.name)
        prod, modelo, alvo, h, jan = m.groups()
        d = pd.read_parquet(f, columns=["FII", "week", "split_role", "y_true", "y_pred"])
        te = d[d.split_role == "test"]
        fin = np.isfinite(te.y_true) & np.isfinite(te.y_pred)
        linhas.append({
            "produtor": prod, "model": modelo, "target": alvo, "horizon": int(h),
            "window": jan, "arquivo_origem": "outputs/predictions/" + f.name,
            "sha256_origem": sha256(f),
            "n_linhas_arquivo": int(len(d)), "n_obs": int(len(te)),
            "n_obs_finitas": int(fin.sum()),
            "n_obs_nao_finitas": int(len(te) - fin.sum()),
            "n_fundos": int(te.FII.nunique()), "n_semanas": int(te.week.nunique()),
            "data_min": pd.to_datetime(te.week).min(),
            "data_max": pd.to_datetime(te.week).max(),
            "schema_fingerprint": hashlib.sha256(
                ",".join(map(str, d.columns)).encode()).hexdigest()[:16],
            "status": "OK" if len(te) and fin.any() else "SEM_SUPORTE_FINITO"})
    inv = pd.DataFrame(linhas)
    registrar(inv, "rm03_inventario_previsoes_oos.csv",
             ["produtor", "model", "target", "horizon", "window"],
             "outputs/predictions/1[12]_pred__*.parquet — fonte canônica "
             "observação a observação, NÃO duplicada aqui (RM03-I01)")

    # ------------------------------------------------- métricas por janela
    mj = met.copy()
    mj["escopo"] = np.where(mj.model.isin(DIAGNOSTICO), "DIAGNOSTICO", "PRINCIPAL")
    registrar(mj, "rm03_metricas_janela.csv",
             ["target", "horizon", "model", "window", "metric", "suporte"],
             "13_metricas_oos.parquet")

    # ------------------------------------------------------------ resumo
    ok = met[(met.status_metrica == "OK") & met.admissivel_comparacao_principal]
    res = (ok.groupby(["target", "horizon", "model", "metric", "suporte"])
           .agg(n_janelas=("value", "size"), mediana_das_janelas=("value", "median"),
                media_das_janelas=("value", "mean"), desvio_das_janelas=("value", "std"),
                minimo=("value", "min"), maximo=("value", "max"),
                n_obs_total=("n_obs", "sum")).reset_index())
    res["regra_de_agregacao"] = "estatistica_das_metricas_POR_JANELA"
    res["nao_e_metrica_sobre_suporte_reunido"] = True
    res["onde_esta_a_versao_agrupada"] = np.where(
        res.metric == "r2_oos",
        "S01_sensibilidade_benchmark.parquet e S06_sensibilidade_protocolo.parquet",
        "")
    registrar(res, "rm03_metricas_resumo.csv",
             ["target", "horizon", "metric", "suporte", "model"],
             "13_metricas_oos.parquet (agregação declarada em coluna própria)")

    # ------------------------------------------------------ RankIC semanal
    registrar(ric, "rm03_rankic_semanal.csv",
             ["target", "horizon", "model", "window", "week"],
             "13_rankic_semanal.parquet")

    # ------------------------------------------- comparação com a referência
    base = res[res.model == ref][["target", "horizon", "metric", "suporte",
                                  "mediana_das_janelas"]].rename(
        columns={"mediana_das_janelas": "referencia_mediana"})
    cmp_ = res.merge(base, on=["target", "horizon", "metric", "suporte"], how="left")
    cmp_["reference_model"] = ref
    cmp_["diferenca_mediana"] = cmp_.mediana_das_janelas - cmp_.referencia_mediana
    cmp_["natureza"] = "DESCRITIVA"
    cmp_["fonte_da_inferencia"] = "17-Fase 4, consolidado em RM06"
    cmp_ = cmp_[cmp_.model != ref]

    # RM03-R01: RankIC da referencia global constante e
    # matematicamente indefinido, nao igual a zero.
    # Preservar o valor ausente e registrar a razao.
    sem_referencia = cmp_.referencia_mediana.isna()

    if sem_referencia.any() and ref != "media_historica_train_global":
        raise SystemExit(
            "RM03: referencia ausente sem justificativa "
            "metodologica previamente validada"
        )

    if (
        sem_referencia
        & cmp_.metric.ne("rankic")
    ).any():
        raise SystemExit(
            "RM03: ausencia de referencia fora do RankIC"
        )

    if cmp_.loc[
        sem_referencia, "diferenca_mediana"
    ].notna().any():
        raise SystemExit(
            "RM03: diferenca calculada sem referencia valida"
        )

    if cmp_.loc[
        ~sem_referencia, "diferenca_mediana"
    ].isna().any():
        raise SystemExit(
            "RM03: diferenca ausente com referencia valida"
        )

    cmp_["status_comparacao_referencia"] = np.where(
        sem_referencia,
        "NAO_APLICAVEL_RANKIC_REFERENCIA_CONSTANTE",
        "APLICAVEL"
    )

    cmp_["motivo_nao_aplicabilidade"] = np.where(
        sem_referencia,
        "RankIC da referencia indefinido por ausencia "
        "de variacao transversal nas previsoes",
        ""
    )

    c.nota("comparacao_referencia_rankic", {
        "referencia_principal": ref,
        "n_comparacoes_aplicaveis": int(
            (~sem_referencia).sum()
        ),
        "n_comparacoes_nao_aplicaveis": int(
            sem_referencia.sum()
        ),
        "metrica_nao_aplicavel": "rankic",
        "motivo": (
            "Previsao constante entre FIIs implica "
            "variancia transversal nula; Spearman "
            "e indefinido"
        ),
        "valor_ausente_preservado": True,
        "valor_zero_imputado": False,
        "origem": (
            "11_treinar_linhas_referencia.py; "
            "13_metricas_oos.parquet; "
            "13_definicao_metricas.csv"
        )
    })

    registrar(cmp_, "rm03_comparacao_referencia.csv",
             ["target", "horizon", "metric", "suporte", "model"],
             "13_metricas_oos.parquet; referencia_principal do config.yaml")

    # ----------------------------------------------------- ranking descritivo
    rk = res.copy()
    maior_melhor = {"r2_oos": True, "acerto_direcional": True, "rankic": True,
                    "mae": False, "mse": False, "rmse": False}
    rk["maior_e_melhor"] = rk.metric.map(maior_melhor)
    # `ascending` é escalar por grupo: métricas de erro ordenam ao contrário das
    # métricas de acerto, e passar uma Series inteira ao rank silenciaria isso.
    rk["posicao"] = np.nan
    for met_, sub in rk.groupby("metric"):
        asc = not bool(maior_melhor.get(met_, True))
        rk.loc[sub.index, "posicao"] = (
            sub.groupby(["target", "horizon", "suporte"]).mediana_das_janelas
            .rank(ascending=asc, method="min"))
    rk["natureza"] = "DESCRITIVA"
    registrar(rk[["target", "horizon", "metric", "suporte", "model",
                 "mediana_das_janelas", "maior_e_melhor", "posicao", "n_janelas",
                 "natureza"]],
             "rm03_ranking_modelos.csv",
             ["target", "horizon", "metric", "suporte", "posicao"],
             "13_metricas_oos.parquet — ordenação por mediana das janelas")

    # ------------------------------------------ decomposição, vinda do S03
    dec = s3c.copy()
    dec["claim"] = "C03"
    dec["fonte"] = "S03-Fase 5"
    dec["refeita_no_RM03"] = False
    registrar(dec, "rm03_decomposicao_erro.csv",
             ["target", "horizon", "model"],
             "S03_decomposicao_por_celula.parquet — consolidado, NÃO refeito",
             claim="C03")

    # -------------------------------------------------------------- travas
    erros = []
    if len(inv) != 1316:
        erros.append("inventário com %d arquivos, esperado 1316" % len(inv))
    if inv.arquivo_origem.duplicated().any():
        erros.append("arquivo de origem duplicado no inventário")
    if inv.sha256_origem.isna().any():
        erros.append("arquivo de origem sem SHA-256")
    if (inv.n_obs_finitas > inv.n_obs).any():
        erros.append("mais observações finitas que observações de teste")
    # `suporte` E parte da chave: o 13 grava a mesma metrica em suporte proprio
    # e em suporte comum, e ignorar isso colapsaria duas grandezas numa so.
    if mj.duplicated(["target", "horizon", "model", "window", "metric",
                      "suporte"]).any():
        erros.append("métrica por janela duplicada")
    if res.duplicated(["target", "horizon", "model", "metric", "suporte"]).any():
        erros.append("resumo duplicado")
    if set(mj.suporte.unique()) != {"proprio", "comum"}:
        erros.append("suportes declarados diferentes de proprio e comum")
    if (res.regra_de_agregacao != "estatistica_das_metricas_POR_JANELA").any():
        erros.append("regra de agregação não declarada")
    if (cmp_.reference_model != ref).any():
        erros.append("reference_model divergente do config")
    if (cmp_.model == ref).any():
        erros.append("referência comparada consigo mesma")
    if len(dec) != len(s3c):
        erros.append("decomposição alterada ao consolidar")
    if not np.allclose(dec.mse.dropna(), s3c.mse.dropna(), rtol=0, atol=0):
        erros.append("valores da decomposição do S03 foram modificados")
    if (rk.posicao < 1).any():
        erros.append("posição de ranking inválida")
    if erros:
        raise SystemExit("RM03 travas violadas: %s" % erros)

    c.nota("rm03_i01", {
        "previsoes_empilhadas": False,
        "linhas_que_o_empilhamento_teria": 9079523,
        "tamanho_csv_evitado_GB": 0.96,
        "fonte_canonica_observacional": "outputs/predictions/",
        "inventario_linhas": int(len(inv))})
    c.nota("agregacao_de_metricas", {
        "regra": "estatistica_das_metricas_POR_JANELA",
        "r2_sobre_suporte_reunido": "NAO recalculado aqui; vive no S01 e no S06",
        "por_que": "media de R2 entre janelas e outra grandeza; a confusao produziu "
                   "uma mediana de -0,343 onde o valor agrupado e -0,012"})
    c.nota("referencia_principal", ref)
    c.nota("suporte_e_parte_da_chave", {
        "valores": sorted(mj.suporte.unique()),
        "por_que": "o 13 grava a mesma metrica sobre o suporte PROPRIO do modelo e "
                   "sobre o suporte COMUM ao par comparado; sao grandezas diferentes "
                   "e colapsa-las produziria uma duplicata silenciosa de 7.896 linhas"})
    c.nota("modelos", {"principais": int(mj[mj.escopo == "PRINCIPAL"].model.nunique()),
                       "diagnosticos": sorted(DIAGNOSTICO)})

    # RM03-R01: nenhuma saida e gravada antes das
    # verificacoes cientificas e estruturais.
    if len(pendentes) != 7:
        raise SystemExit(
            "RM03: quantidade inesperada de produtos"
        )

    nomes = [
        nome for _, nome, _, _, _ in pendentes
    ]

    if len(nomes) != len(set(nomes)):
        raise SystemExit(
            "RM03: produtos duplicados"
        )

    for d, nome, ordenar, fonte, claim in pendentes:

        if not nome.startswith("rm03_"):
            raise SystemExit(
                "RM03: nome de produto invalido: " + nome
            )

        faltantes = [
            col for col in ordenar
            if col not in d.columns
        ]

        if faltantes:
            raise SystemExit(
                "RM03: colunas de ordenacao ausentes "
                "em %s: %s" % (nome, faltantes)
            )

        if "run_id" in d.columns or "section_id" in d.columns:
            raise SystemExit(
                "RM03: metadados reservados ja presentes "
                "em " + nome
            )

    for d, nome, ordenar, fonte, claim in pendentes:
        c.gravar(d, nome, ordenar, fonte, claim)

    c.fechar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
