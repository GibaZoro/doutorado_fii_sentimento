#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
rm07_resultados_sensibilidades_sintese.py — seção 4.7 do capítulo de Resultados.

Consolida as sensibilidades e a síntese, mantendo separados:

    C02   sensibilidade ao benchmark              S01-Fase 5
    C08   harmonização de convenções publicadas   S06-Fase 5
    —     matriz integral de literatura           S00-Fase 5

C02 E C08 NÃO SÃO O MESMO RESULTADO. O primeiro mede o que acontece quando se
troca a referência DENTRO do nosso desenho; o segundo, o que acontece quando se
adota uma convenção de avaliação PUBLICADA. Empilhá-los faria a divergência com
a literatura parecer um caso particular da sensibilidade interna.

E há um achado que o S01 produziu e que a síntese não pode contradizer: zero e
média histórica global deram classificação praticamente idêntica no nosso
corpus. A sensibilidade veio da média por FII e do IFIX, não do denominador.

A SÍNTESE NÃO CRIA CLAIM NOVO. `rm07_sintese_evidencias.csv` e
`rm07_resposta_pergunta_central.csv` transportam os 12 claims da ETAPA 7 com
sua natureza, seus artefatos e sua linguagem proibida — não os reescrevem, não
os agregam e não os promovem.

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

SECAO = "4.7"


def main() -> int:
    argparse.ArgumentParser(description="RM07 — sensibilidades e sintese.").parse_args()
    c = Consolidador("RM07", "resultados_sensibilidades_sintese", SECAO, RAIZ,
                     claims=["C02", "C08"])
    print("RM07 · %s Sensibilidades e síntese dos achados" % SECAO)

    c.exigir("outputs/reports/S01_sensibilidade_benchmark.parquet",
             "outputs/reports/S01_sign_transition.csv",
             "outputs/reports/S01_ranking_sensitivity.csv",
             "outputs/reports/S01_suporte_pareado_diagnostico.parquet",
             "outputs/reports/S06_sensibilidade_protocolo.parquet",
             "outputs/reports/S06_inventario_componentes.csv",
             "outputs/reports/S06_consolidacao_claims.csv",
             "outputs/reports/S06_arquitetura_narrativa.csv",
             "outputs/reports/fase5_matriz_literatura_protocolos.csv",
             "outputs/reports/05_config_universo.csv",
             "outputs/reports/12_config_execucao.csv")

    s1 = c.ler("outputs/reports/S01_sensibilidade_benchmark.parquet")
    tr = c.ler("outputs/reports/S01_sign_transition.csv")
    rk = c.ler("outputs/reports/S01_ranking_sensitivity.csv")
    s6 = c.ler("outputs/reports/S06_sensibilidade_protocolo.parquet")
    inv = c.ler("outputs/reports/S06_inventario_componentes.csv")
    claims = c.ler("outputs/reports/S06_consolidacao_claims.csv")
    arq = c.ler("outputs/reports/S06_arquitetura_narrativa.csv")
    mat = c.ler("outputs/reports/fase5_matriz_literatura_protocolos.csv")

    # ------------------------------------------- C02, sensibilidade interna
    a = s1.copy()
    a["claim"] = "C02"
    a["fonte"] = "S01-Fase 5"
    a["natureza"] = "DESCRITIVA_SECUNDARIA"
    a["inferencia"] = False
    a["eixo"] = "benchmark_interno"
    # R01: gravacao transferida para apos as travas

    # -------------------------- robustez de modelos: transições e ranking
    rm_ = tr.copy()
    rm_["claim"] = "C02"
    rm_["eixo"] = "mudanca_de_sinal_entre_referencias"
    # R01: gravacao transferida para apos as travas

    rb = rk.copy()
    rb["claim"] = "C02"
    rb["nota"] = ("invariancia do ranking sob suporte comum e CONSEQUENCIA "
                  "matematica de transformacao monotona, nao achado empirico")
    # R01: gravacao transferida para apos as travas

    # ---------------------------- C08, convenções publicadas, SEPARADO
    b = s6.copy()
    b["claim"] = "C08"
    b["fonte"] = "S06-Fase 5"
    b["eixo"] = "convencao_publicada"
    b["nao_e_replicacao"] = True
    # R01: gravacao transferida para apos as travas

    iv = inv.copy()
    iv["claim"] = "C08"
    # R01: gravacao transferida para apos as travas

    # ------------------------------- síntese: transporta, não reescreve
    sy = claims.copy()
    sy["transportado_sem_reescrita"] = True
    sy["promovido_a_claim_novo"] = False
    # R01: gravacao transferida para apos as travas

    pc = arq.copy()
    pc["transportado_sem_reescrita"] = True
    # R01: gravacao transferida para apos as travas

    # -------------------------------------------------------------- travas
    erros = []
    nc = {r.claim_id: json.loads(r.numeros_centrais) for r in claims.itertuples()}
    if int(tr.houve_transicao.sum()) != nc["C02"]["com_transicao"]:
        erros.append("C02 transições %d != ETAPA 7 %d"
                     % (int(tr.houve_transicao.sum()), nc["C02"]["com_transicao"]))
    if nc["C02"]["zero_vs_global_sinais_discordantes"] != 0:
        erros.append("a ETAPA 7 registrava zero discordâncias entre zero e média "
                     "global; a síntese não pode contradizê-la")
    L = b[(b.artigo == "leow_lindenthal_2025") & (b.status == "OK")]
    if int((L.r2_oos_benchmark > 0).sum()) != nc["C08"]["leow_positivas"]:
        erros.append("C08 Leow divergente da ETAPA 7")
    if int(b.artigo.nunique()) != nc["C08"]["artigos_com_numero"]:
        erros.append("C08 artigos com número divergente da ETAPA 7")
    if len(sy) != 12:
        erros.append("síntese com %d claims, esperado 12" % len(sy))
    if set(sy.claim_id) != set(claims.claim_id):
        erros.append("síntese alterou o conjunto de claims")
    if (b.artigo == "cohen_burinskas_fateye_2026").any():
        erros.append("Cohen em resultado numérico")
    if set(a.eixo) & set(b.eixo):
        erros.append("C02 e C08 compartilhando eixo — devem ficar separados")
    # R01: travas adicionais anteriores a qualquer publicacao.
    comparaveis = (
        tr.sinal_retorno_zero.notna()
        & tr.sinal_media_historica_train_global.notna()
    )
    n_comparaveis = int(comparaveis.sum())

    if n_comparaveis != int(nc["C02"]["zero_vs_global_n"]):
        erros.append("C02: denominador zero/global divergente")

    if n_comparaveis:
        discordancias = int((
            tr.loc[comparaveis, "sinal_retorno_zero"].astype("string")
            != tr.loc[
                comparaveis, "sinal_media_historica_train_global"
            ].astype("string")
        ).sum())
    else:
        discordancias = -1

    if discordancias != int(
        nc["C02"]["zero_vs_global_sinais_discordantes"]
    ):
        erros.append("C02: discordancias no suporte comparavel")

    excluidas = tr.loc[~comparaveis, "model"]

    if (
        len(excluidas) != 20
        or set(excluidas) != {
            "retorno_zero", "media_historica_train_global"
        }
    ):
        erros.append("C02: autorreferencias inesperadas")

    referencias = s1.status.eq("REFERENCIA")

    if (
        int(referencias.sum()) != 40
        or not s1.loc[referencias, "model"].eq(
            s1.loc[referencias, "benchmark"]
        ).all()
        or not s1.loc[referencias, "sinal"].eq("ZERO").all()
    ):
        erros.append("C02: autorreferencias dos quatro benchmarks")

    if (
        len(rk) != 30
        or not rk.n_trocas_de_posicao.eq(0).all()
        or not rk.suporte_identico_na_celula.astype(bool).all()
    ):
        erros.append("C02: ranking sob suporte comum divergente")

    pares_inv = set(
        inv[["artigo", "elemento"]].itertuples(
            index=False, name=None
        )
    )
    pares_mat = set(
        mat[["artigo", "elemento"]].itertuples(
            index=False, name=None
        )
    )

    if len(pares_inv) != 30 or not pares_inv.issubset(pares_mat):
        erros.append("C08: inventario nao coberto pela matriz")

    if (
        int(inv.artigo.nunique()) != int(
            nc["C08"]["artigos_na_matriz"]
        )
        or int(inv.artigo.nunique() - b.artigo.nunique())
        != int(nc["C08"]["artigos_so_descricao"])
    ):
        erros.append("C08: cobertura de literatura divergente")

    if (
        not claims.claim_id.is_unique
        or not arq.claim_que_responde.is_unique
        or not set(arq.claim_que_responde).issubset(
            set(claims.claim_id)
        )
    ):
        erros.append("Sintese: chaves ou referencias invalidas")

    # Preflight dos sete produtos: nenhuma escrita aqui.
    produtos_r01 = (
        (a, ("target", "horizon", "benchmark", "model")),
        (rm_, ("target", "horizon", "model")),
        (rb, ("target", "horizon", "benchmark_a", "benchmark_b")),
        (b, ("artigo", "componente_avaliativo",
             "target", "horizon", "model")),
        (iv, ("artigo", "elemento")),
        (sy, ("claim_id",)),
        (pc, ("claim_que_responde",)),
    )

    for quadro, chave in produtos_r01:
        if not quadro.columns.is_unique:
            erros.append("Produto: nomes de colunas duplicados")
            continue
        if "run_id" in quadro.columns or "section_id" in quadro.columns:
            erros.append("Produto: colunas reservadas preexistentes")
        if not set(chave).issubset(quadro.columns):
            erros.append("Produto: chave de ordenacao ausente")
            continue
        if quadro[list(chave)].isna().any().any():
            erros.append("Produto: chave nula")
        if quadro.duplicated(list(chave)).any():
            erros.append("Produto: chave duplicada")

    if c.saida.is_symlink():
        erros.append("Destino RM07: link simbolico")
    elif c.saida.exists():
        if (
            not c.saida.is_dir()
            or any(
                item.name != ".gitkeep"
                for item in c.saida.iterdir()
            )
        ):
            erros.append("Destino RM07: produtos preexistentes")

    pasta_man = RAIZ / "logs/manifests"
    pasta_aud = RAIZ / "logs/audits"

    if list(pasta_man.glob(
        "rm07_resultados_sensibilidades_sintese__*.json"
    )):
        erros.append("Manifesto RM07 preexistente")

    if list(pasta_aud.glob("rm07_*congelamento*.json")):
        erros.append("Selo RM07 preexistente")

    if erros:
        raise SystemExit("RM07 travas violadas: %s" % erros)

    c.nota("c02_e_c08_separados", {
        "C02": {"eixo": "benchmark_interno", "fonte": "S01-Fase 5",
                "celulas_com_transicao": int(tr.houve_transicao.sum()),
                "zero_vs_media_global_discordancias": int(
                    nc["C02"]["zero_vs_global_sinais_discordantes"]),
                "de_onde_veio_a_sensibilidade":
                    "media historica por FII e IFIX, NAO o denominador zero"},
        "C08": {"eixo": "convencao_publicada", "fonte": "S06-Fase 5",
                "artigos_com_numero": int(b.artigo.nunique()),
                "artigos_so_descricao": int(iv.artigo.nunique() - b.artigo.nunique())},
        "por_que_separados": "trocar a referencia DENTRO do nosso desenho e adotar "
                             "uma convencao PUBLICADA sao perguntas distintas; "
                             "empilha-las faria a divergencia com a literatura "
                             "parecer caso particular da sensibilidade interna"})
    c.nota("sintese", {"claims_transportados": int(len(sy)),
                       "reescritos": 0, "promovidos": 0,
                       "perguntas_da_arquitetura": int(len(pc))})
    # R01: publicar apenas depois das verificacoes e notas.
    c.gravar(a, "rm07_sensibilidades.csv",
             ["target", "horizon", "benchmark", "model"],
             "S01_sensibilidade_benchmark.parquet", claim="C02")
    c.gravar(rm_, "rm07_robustez_modelos.csv", ["target", "horizon", "model"],
             "S01_sign_transition.csv", claim="C02")
    c.gravar(rb, "rm07_robustez_blocos.csv",
             ["target", "horizon", "benchmark_a", "benchmark_b"],
             "S01_ranking_sensitivity.csv", claim="C02")
    c.gravar(b, "rm07_convencoes_publicadas.csv",
             ["artigo", "componente_avaliativo", "target", "horizon", "model"],
             "S06_sensibilidade_protocolo.parquet", claim="C08")
    c.gravar(iv, "rm07_inventario_literatura.csv", ["artigo", "elemento"],
             "S06_inventario_componentes.csv e "
             "fase5_matriz_literatura_protocolos.csv", claim="C08")
    c.gravar(sy, "rm07_sintese_evidencias.csv", ["claim_id"],
             "S06_consolidacao_claims.csv — ETAPA 7, transportada")
    c.gravar(pc, "rm07_resposta_pergunta_central.csv", ["claim_que_responde"],
             "S06_arquitetura_narrativa.csv — ETAPA 7, transportada")

    c.fechar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
