#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
rm01_resultados_formacao_amostra.py — seção 4.1 do capítulo de Resultados.

CONSOLIDA, NÃO RECONSTRÓI. O painel não é refeito aqui: as contagens são
reconciliadas a partir dos artefatos que cada produtor já gravou.

PRODUTORES FORMAIS, um por estágio do funil: 01 (fundos coletados), 02
(fundos com dados), 03 (painel amplo), 05 (universo operacional), 04 e 05
(observações elegíveis) e 09 (amostra usada na modelagem). Antes do 09 não
existe conhecimento suficiente para dizer quais observações participam de
alguma janela walk-forward; a RM01 CONTA o que o 09 já decidiu e não
reparticiona nada.

RECONCILIAÇÃO DE PROVENTOS COM DOIS ESCOPOS OBRIGATÓRIOS. `corpus_total` são
todos os eventos que o 02c reconciliou; `janela_analitica` são os que o 03
admite no painel. Sem os dois, a diferença entre eles aparece como
inconsistência entre a reconciliação e o painel, quando é exclusão temporal
declarada.

Camada RM. Não treina, não recalcula previsão, não refaz SHAP, não reestima
inferência.
"""
from __future__ import annotations

import argparse
from collections import Counter
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import numpy as np                                          # noqa: E402
import pandas as pd                                         # noqa: E402

from glaciano.consolidacao import Consolidador             # noqa: E402

SECAO = "4.1"


def main() -> int:
    argparse.ArgumentParser(description="RM01 — formacao da amostra.").parse_args()
    c = Consolidador("RM01", "resultados_formacao_amostra", SECAO, RAIZ)
    print("RM01 · %s Formação do painel e da amostra analítica" % SECAO)

    # RM01-R01: preparar produtos em memoria.
    # Gravar apenas depois das verificacoes bloqueantes.
    pendentes = []

    def registrar(d, nome, ordenar, fonte, claim=""):
        pendentes.append((d, nome, ordenar, fonte, claim))

    c.exigir(
        "data/raw/okanebox/01_inventario_coleta.csv",
        "outputs/reports/02_exclusoes_fundos.csv",
        "outputs/reports/02_validacao_chaves.csv",
        "outputs/reports/02c_exclusoes_proventos.csv",
        "outputs/reports/02c_alertas_auditoria.csv",
        "data/interim/02c_proventos_reconciliados.csv",
        "data/processed/03_painel_semanal_amplo.parquet",
        "data/processed/03_proventos_proveniencia.parquet",
        "outputs/reports/03_exclusoes_observacoes.csv",
        "outputs/reports/04_flags_qualidade.csv",
        "outputs/reports/04_validacao_chaves_painel.csv",
        "data/processed/05_universo_operacional.parquet",
        "outputs/reports/05_exclusoes_fundos.csv",
        "outputs/reports/05_exclusoes_observacoes.csv",
        "outputs/reports/09_cobertura_splits.csv",
    )

    inv = c.ler("data/raw/okanebox/01_inventario_coleta.csv")
    ex02 = c.ler("outputs/reports/02_exclusoes_fundos.csv")
    ch02 = c.ler("outputs/reports/02_validacao_chaves.csv")
    exp = c.ler("outputs/reports/02c_exclusoes_proventos.csv")
    alr = c.ler("outputs/reports/02c_alertas_auditoria.csv")
    corp = c.ler("data/interim/02c_proventos_reconciliados.csv")
    pan = c.ler("data/processed/03_painel_semanal_amplo.parquet",
                columns=["FII", "week"])
    prov = c.ler("data/processed/03_proventos_proveniencia.parquet")
    ex03 = c.ler("outputs/reports/03_exclusoes_observacoes.csv")
    fl04 = c.ler("outputs/reports/04_flags_qualidade.csv")
    ch04 = c.ler("outputs/reports/04_validacao_chaves_painel.csv")
    uni = c.ler("data/processed/05_universo_operacional.parquet",
                columns=["FII", "week", "elegivel"])
    ex05f = c.ler("outputs/reports/05_exclusoes_fundos.csv")
    ex05o = c.ler("outputs/reports/05_exclusoes_observacoes.csv")
    cob09 = c.ler("outputs/reports/09_cobertura_splits.csv")

    # ---------------------------------------------------- funil da amostra
    incl02 = ex02[ex02.included == 1] if "included" in ex02 else ex02
    elegiveis = uni[uni.elegivel == 1] if "elegivel" in uni else uni

    fluxo = pd.DataFrame([
        {"ordem": 1, "estagio": "fundos_coletados", "produtor": "01",
         "n_fundos": int(inv.codigo.nunique()), "n_observacoes": np.nan,
         "artefato": "01_inventario_coleta.csv"},

        {"ordem": 2, "estagio": "fundos_com_dados", "produtor": "02",
         "n_fundos": int(incl02.FII.nunique()), "n_observacoes": np.nan,
         "artefato": "02_exclusoes_fundos.csv"},

        {"ordem": 3, "estagio": "painel_semanal_amplo", "produtor": "03",
         "n_fundos": int(pan.FII.nunique()),
         "n_observacoes": int(len(pan)),
         "artefato": "03_painel_semanal_amplo.parquet"},

        {"ordem": 4, "estagio": "universo_operacional", "produtor": "05",
         "n_fundos": int(uni.FII.nunique()),
         "n_observacoes": int(len(uni)),
         "artefato": "05_universo_operacional.parquet"},

        {"ordem": 5, "estagio": "observacoes_elegiveis",
         "produtor": "04 e 05",
         "n_fundos": int(elegiveis.FII.nunique()),
         "n_observacoes": int(len(elegiveis)),
         "artefato": "05_universo_operacional.parquet (elegivel = 1)"},

        {"ordem": 6, "estagio": "amostra_usada_na_modelagem",
         "produtor": "09",
         "n_fundos": np.nan,
         "n_observacoes": np.nan,
         "artefato": "09_cobertura_splits.csv (por target e horizon)"},
    ])

    registrar(
        fluxo,
        "rm01_fluxo_amostra.csv",
        ["ordem"],
        "01, 02, 03, 04, 05 e 09 — um produtor por estagio"
    )

    # Os suportes de modelagem sao diferentes por target e horizon.
    # O maximo e a soma nao representam uma amostra global unica.
    cobertura_modelagem = cob09.copy()

    registrar(
        cobertura_modelagem,
        "rm01_cobertura_modelagem.csv",
        ["target", "horizon"],
        "09_cobertura_splits.csv"
    )

    c.nota("amostra_modelagem", {
        "unidade": "target x horizon",
        "n_especificacoes": int(len(cob09)),
        "n_obs_global_distintas": None,
        "justificativa":
            "09_cobertura_splits informa suportes por especificacao; "
            "nao documenta a cardinalidade da uniao entre suportes"
    })

    # ---------------------------------------------------------- exclusões

    col_f = [
        "origem", "FII", "stage", "scenario_id", "included",
        "exclusion_rule", "exclusion_reason"
    ]

    ef = pd.concat([
        ex02.assign(
            origem="02",
            scenario_id=pd.NA
        )[col_f],

        ex05f.assign(
            origem="05"
        )[col_f],
    ], ignore_index=True)

    ef["motivo_declarado"] = np.where(
        ef.included == 0,
        ef.exclusion_reason.notna()
        & ef.exclusion_reason.astype(str).ne(""),
        True
    )

    registrar(
        ef,
        "rm01_exclusoes_fundos.csv",
        ["origem", "FII", "stage", "scenario_id"],
        "02_exclusoes_fundos.csv e 05_exclusoes_fundos.csv"
    )

    # Preservar todas as linhas por motivo e por cenario.
    col_o = [
        "origem", "FII", "week", "stage", "scenario_id",
        "rule", "reason", "motivo_exclusao"
    ]

    eo03 = ex03.assign(
        origem="03",
        scenario_id=pd.NA,
        motivo_exclusao=pd.NA
    )[col_o]

    eo05 = ex05o.loc[ex05o.elegivel.eq(0)].copy()

    eo05["origem"] = "05"
    eo05["rule"] = eo05["motivo_exclusao"]
    eo05["reason"] = eo05["motivo_exclusao"]

    eo05 = eo05[col_o]

    eo = pd.concat(
        [eo03, eo05],
        ignore_index=True
    )

    registrar(
        eo,
        "rm01_exclusoes_observacoes.csv",
        ["origem", "scenario_id", "FII", "week", "rule"],
        "03_exclusoes_observacoes.csv e 05_exclusoes_observacoes.csv"
    )

    # ------------------------------------------------- universo no tempo
    ut = (elegiveis.groupby("week").FII.nunique().rename("n_fundos_elegiveis")
          .reset_index())
    tot = pan.groupby("week").FII.nunique().rename("n_fundos_no_painel").reset_index()
    ut = tot.merge(ut, on="week", how="left")
    ut["n_fundos_elegiveis"] = ut.n_fundos_elegiveis.fillna(0).astype(int)
    ut["taxa_elegibilidade"] = ut.n_fundos_elegiveis / ut.n_fundos_no_painel
    registrar(ut, "rm01_universo_temporal.csv", ["week"],
             "03_painel_semanal_amplo.parquet e 05_universo_operacional.parquet")

    registrar(fl04, "rm01_flags_qualidade.csv", ["flag", "escopo"],
             "04_flags_qualidade.csv")

    chaves = pd.concat([
        ch02.assign(origem="02", camada="bruta")
        .rename(columns={"checagem": "check", "n_violacoes": "n_violations"})
        [["origem", "camada", "check", "n_violations", "status"]],
        ch04.assign(origem="04", camada="painel")
        [["origem", "camada", "check", "n_violations", "status"]],
    ], ignore_index=True)
    registrar(chaves, "rm01_validacao_chaves.csv", ["origem", "check"],
             "02_validacao_chaves.csv e 04_validacao_chaves_painel.csv")

    # ------------------------------------- reconciliação com DOIS escopos
    # RM01-I01: `corpus_total` vem da SAÍDA CANÔNICA do 02c, declarada no
    # manifesto daquele produtor — 13.084 linhas — e NÃO de uma soma feita aqui.
    # Reconstruir o total por aritmética transformaria uma identidade do produtor
    # numa inferência do consumidor.
    def agrega(d, col_status, scope):
        g = d.groupby(col_status).agg(
            n_registros=(col_status, "size"), n_fundos=("FII", "nunique"),
            n_usar_no_painel=("usar_no_painel", "sum")).reset_index()
        g = g.rename(columns={col_status: "status_reconciliacao"})
        g.insert(0, "scope", scope)
        return g

    rec = pd.concat([agrega(corp, "status", "corpus_total"),
                     agrega(prov, "status_reconciliacao", "janela_analitica")],
                    ignore_index=True)
    rec["percentual"] = rec.n_registros / rec.groupby("scope").n_registros.transform("sum")
    registrar(rec, "rm01_reconciliacao_proventos.csv",
             ["scope", "status_reconciliacao"],
             "data/interim/02c_proventos_reconciliados.csv (corpus_total) e "
             "03_proventos_proveniencia.parquet (janela_analitica)")

    n_corpus, n_janela = int(len(corp)), int(len(prov))

    temporal = ex03.loc[
        ex03.rule.eq("PROVENTO_FORA_DA_JANELA_ANALITICA")
    ].copy()

    n_temporal = int(len(temporal))

    def multiconjunto_eventos(d, coluna):
        datas = pd.to_datetime(
            d[coluna], errors="coerce"
        ).dt.strftime("%Y-%m-%d").fillna("<SEM_DATA>")

        return Counter(
            zip(d.FII.astype(str), datas)
        )

    eventos_corpus = multiconjunto_eventos(
        corp, "DATA_COM"
    )

    eventos_janela = multiconjunto_eventos(
        prov, "data_com"
    )

    eventos_removidos = eventos_corpus - eventos_janela

    # O script 03 registra week=NaT para proventos excluidos.
    # A data-com original permanece no campo reason.
    datas_reason = temporal.reason.astype(str).str.extract(
        r"data_com=(.*?) fora de \[",
        expand=False
    )

    datas_registradas = pd.to_datetime(
        datas_reason, errors="coerce"
    ).dt.strftime("%Y-%m-%d").fillna("<SEM_DATA>")

    eventos_registrados = Counter(
        zip(temporal.FII.astype(str), datas_registradas)
    )

    identidade = (
        not bool(eventos_janela - eventos_corpus)
        and eventos_removidos == eventos_registrados
        and sum(eventos_removidos.values()) == n_corpus - n_janela
        and n_corpus - n_janela == n_temporal
        and temporal.week.isna().all()
        and datas_reason.notna().all()
        and datas_registradas.ne("<SEM_DATA>").all()
    )

    c.nota("reconciliacao_proventos", {
        "corpus_total": {
            "n": n_corpus,
            "fonte":
                "data/interim/02c_proventos_reconciliados.csv",
            "derivado_por_aritmetica": False
        },
        "janela_analitica": {
            "n": n_janela,
            "fonte": "03_proventos_proveniencia.parquet"
        },
        "diferenca": n_corpus - n_janela,
        "excluidos_por_regra_temporal_do_03": n_temporal,
        "identidade_de_multiconjuntos_verificada": bool(identidade),
        "chave_da_reconciliacao": ["FII", "data_com"],
        "regras_de_exclusao_do_02c":
            int(exp.exclusion_rule.nunique()),
        "eventos_com_usar_no_painel_zero_no_02c":
            int((corp.usar_no_painel == 0).sum())
    })

    al = alr.copy()
    al["bloqueante"] = al.bloqueante.astype(str)
    registrar(al, "rm01_alertas_dados.csv", ["FII", "alerta"],
             "02c_alertas_auditoria.csv")

    # -------------------------------------------------------------- travas
    erros = []
    if not (fluxo.sort_values("ordem").n_fundos.dropna().diff().dropna() <= 0).all():
        erros.append("funil de fundos não é monotônico não crescente")
    if (ef.motivo_declarado == False).any():  # noqa: E712
        erros.append("fundo EXCLUÍDO sem motivo declarado")
    if (ut.taxa_elegibilidade > 1).any():
        erros.append("mais fundos elegíveis que fundos no painel")
    if rec.scope.nunique() != 2:
        erros.append("reconciliação sem os dois escopos obrigatórios")
    # RM01-R01: travas de proveniencia e granularidade.

    if not identidade:
        erros.append(
            "identidade dos proventos excluidos nao comprovada"
        )

    if ef.duplicated(
        ["origem", "FII", "stage", "scenario_id"]
    ).any():
        erros.append(
            "duplicacao nas exclusoes de fundos por cenario"
        )

    if len(ef) != len(ex02) + len(ex05f):
        erros.append(
            "perda ou multiplicacao de exclusoes de fundos"
        )

    if len(eo) != len(ex03) + int(ex05o.elegivel.eq(0).sum()):
        erros.append(
            "perda ou multiplicacao de motivos de exclusao"
        )

    if cob09.duplicated(["target", "horizon"]).any():
        erros.append(
            "duplicacao de especificacao no estagio 09"
        )

    if cobertura_modelagem.n_obs_elegiveis.isna().any():
        erros.append(
            "contagem elegivel ausente no estagio 09"
        )

    # A camada BRUTA pode ter violação declarada como INFO — ela não recorta a
    # janela analítica. O que não pode sobreviver é violação no PAINEL, que é a
    # base da modelagem.
    painel_ruim = chaves[(chaves.camada == "painel") & (chaves.n_violations > 0)]
    if len(painel_ruim):
        erros.append("violação de chave no PAINEL: %s"
                     % painel_ruim[["check", "n_violations"]].to_dict("records"))
    bruta_falha = chaves[(chaves.camada == "bruta") & (chaves.status == "FALHA")
                         & (chaves.n_violations > 0)]
    if erros:
        raise SystemExit("RM01 travas violadas: %s" % erros)

    c.nota("funil", fluxo.set_index("estagio")[["n_fundos", "n_observacoes"]]
           .to_dict("index"))
    # ACHADO HERDADO, registrado e NÃO engolido: o 02 gravou uma FALHA na camada
    # bruta. Ela não é recontada nem corrigida aqui — a RM01 apenas mostra que o
    # painel, que é o que a modelagem usa, tem zero violações.
    c.nota("falha_herdada_da_camada_bruta", {
        "registros": bruta_falha[["check", "n_violations", "status"]].to_dict("records"),
        "violacoes_no_painel": int(
            chaves[chaves.camada == "painel"].n_violations.sum()),
        "tratamento": "registrada e propagada em rm01_validacao_chaves.csv; a RM01 "
                      "NÃO a corrige nem a recalcula — decisão pertence ao produtor 02",
        "info_nao_bloqueante": chaves[(chaves.camada == "bruta")
                                      & (chaves.status == "INFO")]
                               [["check", "n_violations"]].to_dict("records")})
    # Gravar somente apos as verificacoes bloqueantes.

    nomes = [
        nome for _, nome, _, _, _ in pendentes
    ]

    if len(nomes) != len(set(nomes)):
        raise SystemExit(
            "RM01: nomes de produto duplicados"
        )

    for d, nome, ordenar, fonte, claim in pendentes:
        if not nome.startswith("rm01_"):
            raise SystemExit(
                "RM01: nome de produto invalido: " + nome
            )

        faltam = [
            col for col in ordenar
            if col not in d.columns
        ]

        if faltam:
            raise SystemExit(
                "RM01: colunas de ordenacao ausentes em %s: %s"
                % (nome, faltam)
            )

    for d, nome, ordenar, fonte, claim in pendentes:
        c.gravar(
            d, nome, ordenar, fonte, claim
        )

    c.fechar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
