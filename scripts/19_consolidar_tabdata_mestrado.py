#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
19_consolidar_tabdata_mestrado.py — dados das tabelas do artigo.

TRANSFORMADOR, NÃO ANALISADOR. Fonte única: RM01-RM07.

    T1   RM01 + RM02   desenho experimental, funil e cobertura
    T2   C05a + C05c   blocos, suporte disponível E suporte comum, lado a lado

    Suplemento
    S1   C05b   RM04   adição por grupo de âncora
    S2   C08    RM07   convenções publicadas harmonizáveis
    S3   —      RM07   matriz integral de literatura

T2 É A PEÇA MAIS DELICADA. Ela existe para impedir que o leitor transforme
percentuais de suportes diferentes em ranking. Por isso:

    ordem CANÔNICA C, P, D, A, I, M — nunca por percentagem
    quatro colunas: n disponível, % disponível, n comum, % comum
    C05c NÃO é correção nem substituição de C05a: é outra pergunta

Precisão integral. Arredondamento é do 21.

Não gera .tex. Isso é o 21.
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


def main() -> int:
    argparse.ArgumentParser(description="19 — tabdata.").parse_args()
    exigir_rm07(RAIZ)  # gate obrigatorio RM07
    e = Editorial("19", "consolidar_tabdata_mestrado", "tabdata", RAIZ)
    print("19 · tabdata do artigo | fonte única: %s" % e.FONTE_UNICA)

    # ------------------------------------------ T1 · desenho, RM01 + RM02
    fl = e.ler_rm("RM01_formacao_amostra", "rm01_fluxo_amostra.csv")
    cb = e.ler_rm("RM02_caracterizacao_painel", "rm02_cobertura_blocos.csv")
    fb = e.ler_rm("RM02_caracterizacao_painel", "rm02_features_por_bloco.csv")
    dt = e.ler_rm("RM02_caracterizacao_painel", "rm02_descritiva_targets.csv")

    t1 = pd.concat([
        fl[["ordem", "estagio", "produtor", "n_fundos", "n_observacoes",
            "artefato"]].assign(painel="funil_da_amostra"),
        cb[["bloco", "n_variaveis", "cobertura_pct_agregada"]]
        .assign(painel="cobertura_por_bloco"),
        fb[["bloco", "n_features", "n_features_ativas_alguma_vez"]]
        .assign(painel="features_por_bloco"),
        dt[["target", "horizon", "n_observacoes", "n_fundos", "media", "desvio"]]
        .assign(painel="targets"),
    ], ignore_index=True)
    e.gravar(t1, "19_tab01_desenho_experimental.csv", "T1", "-",
             "RM01+RM02", ["painel", "ordem", "bloco", "target", "horizon"],
             transformacoes=["empilhamento de quatro painéis com coluna `painel`"])

    # -------------------------------- T2 · blocos, disponível E comum
    rb = e.ler_rm("RM04_ablacao_informacional", "rm04_ranking_blocos.csv")
    rem = rb[rb.tipo_contraste == "remocao"].copy()
    rem["ordem_canonica"] = rem.bloco.map({b: i for i, b in enumerate(ORDEM_CANONICA)})
    t2 = rem[["bloco", "ordem_canonica",
              "n_celulas_suporte_disponivel", "pct_suporte_disponivel",
              "mediana_suporte_disponivel",
              "n_celulas_suporte_comum", "pct_suporte_comum",
              "mediana_suporte_comum",
              "suporte_identico_entre_blocos", "comparabilidade"]].copy()
    t2["ancora"] = "FULL"
    t2["c05c_substitui_c05a"] = False
    t2["ordenado_por_percentagem"] = False
    e.gravar(t2, "19_tab02_blocos_suporte_disponivel_e_comum.csv", "T2",
             "C05a+C05c", "RM04", ["ordem_canonica"],
             filtros={"tipo_contraste": "remocao — âncora uniforme FULL"},
             transformacoes=["ordenação canônica C,P,D,A,I,M, nunca por percentagem"])

    # ------------------------------------------- S1 · C05b, adição
    ad = rb[rb.tipo_contraste == "adicao_g1"].copy()
    ad["ordem_canonica"] = ad.bloco.map({b: i for i, b in enumerate(ORDEM_CANONICA)})
    cons = e.ler_rm("RM04_ablacao_informacional", "rm04_consistencia_blocos.csv")
    g2 = cons[(cons.tipo_contraste == "adicao")
              & (cons.grupo_de_ancora == "g2_base_propria")]
    s1 = pd.concat([
        ad.assign(grupo="g1_ancora_CORE"),
        g2[["bloco", "ancora", "alternativo", "n_celulas_estimaveis",
            "pct_efeito_negativo", "mediana_efeito"]].assign(
            grupo="g2_base_propria", ordem_canonica=g2.bloco.map(
                {b: i for i, b in enumerate(ORDEM_CANONICA)})),
    ], ignore_index=True)
    s1["ranking_conjunto_dos_seis"] = False
    e.gravar(s1, "19_tab03_suplemento_adicao_por_ancora.csv", "S1", "C05b",
             "RM04", ["grupo", "ordem_canonica"],
             filtros={"tipo_contraste": "adicao — âncoras heterogêneas, "
                                        "grupos separados"},
             transformacoes=["separação g1 (CORE) e g2 (base própria)"])

    # ----------------------------------------- S2 · C08, convenções
    cv = e.ler_rm("RM07_sensibilidades_sintese", "rm07_convencoes_publicadas.csv")
    ok = cv[cv.status == "OK"]
    s2 = (ok.groupby(["artigo", "componente_avaliativo", "benchmark_aplicado",
                      "target", "horizon"])
          .agg(n_celulas=("model", "size"),
               n_positivas=("r2_oos_benchmark", lambda s: int((s > 0).sum())),
               mediana_r2=("r2_oos_benchmark", "median"),
               minimo_r2=("r2_oos_benchmark", "min"),
               maximo_r2=("r2_oos_benchmark", "max")).reset_index())
    s2["nao_e_replicacao"] = True
    e.gravar(s2, "19_tab04_suplemento_convencoes_publicadas.csv", "S2", "C08",
             "RM07", ["artigo", "target", "horizon"],
             filtros={"status": "OK — REFERENCIA fora"},
             transformacoes=["contagem de células positivas por artigo e célula"])

    # -------------------------------------- S3 · matriz de literatura
    mt = e.ler_rm("RM07_sensibilidades_sintese", "rm07_inventario_literatura.csv")
    e.gravar(mt, "19_tab05_suplemento_matriz_literatura.csv", "S3", "-",
             "RM07", ["artigo", "elemento"],
             transformacoes=["nenhuma; transporte integral"])

    # -------------------------------------------------------------- travas
    erros = []
    for cam in e.entradas:
        if not cam.startswith(e.FONTE_UNICA):
            erros.append("entrada fora da camada RM: %s" % cam)
    if list(t2.sort_values("ordem_canonica").bloco) != ORDEM_CANONICA:
        erros.append("T2 fora da ordem canônica")
    if len(t2) != 6:
        erros.append("T2 com %d blocos, esperado 6" % len(t2))
    for col in ("n_celulas_suporte_disponivel", "pct_suporte_disponivel",
                "n_celulas_suporte_comum", "pct_suporte_comum"):
        if col not in t2.columns or t2[col].isna().any():
            erros.append("T2 sem a coluna obrigatória %s" % col)
    if t2.c05c_substitui_c05a.any():
        erros.append("T2 apresentando C05c como substituição de C05a")
    if (t2.pct_suporte_disponivel.is_monotonic_decreasing
            and t2.pct_suporte_disponivel.nunique() > 1):
        erros.append("T2 aparentemente ordenada por percentagem")
    if len(s1[s1.grupo == "g1_ancora_CORE"]) != 4:
        erros.append("S1 grupo 1 com %d blocos, esperado 4"
                     % len(s1[s1.grupo == "g1_ancora_CORE"]))
    if s1.ranking_conjunto_dos_seis.any():
        erros.append("S1 formando ranking conjunto dos seis")
    if (cv.artigo == "cohen_burinskas_fateye_2026").any():
        erros.append("Cohen em tabela numérica")
    esperadas = {"T1", "T2", "S1", "S2", "S3"}
    if {i["peca"] for i in e.produzidos.values()} != esperadas:
        erros.append("peças diferentes das planejadas")
    if erros:
        raise SystemExit("19 travas violadas: %s" % erros)

    e.fechar({
        "t2": {"ordem": "CANONICA C,P,D,A,I,M", "ordenado_por_percentagem": False,
               "colunas_obrigatorias": ["n disponivel", "% disponivel",
                                        "n comum", "% comum"],
               "c05c_substitui_c05a": False,
               "por_que": "impedir que percentuais de suportes diferentes virem ranking"},
        "suporte": "nenhuma peca do 19 consome produto do RM03 com a coluna "
                   "suporte; a T1 usa funil e cobertura, a T2 usa ablation",
        "nao_gerou": ["tex", "PDF"]})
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
