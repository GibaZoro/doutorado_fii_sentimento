#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
rm02_resultados_caracterizacao_painel.py — seção 4.2 do capítulo de Resultados.

Caracteriza o painel analítico: cobertura por bloco e por variável, descritivas
das variáveis e dos targets, e a composição de features por bloco.

CONSOLIDA, NÃO RECALCULA. A cobertura por variável já foi produzida pelo 04; a
elegibilidade dos targets, pelo 08; a linhagem de features, pelo 07. A RM02
agrega e reorganiza — não redefine bloco, não recomputa missing e não decide
elegibilidade.

DESCRITIVAS SÃO CALCULADAS AQUI porque são estatística de apresentação da
amostra, não resultado científico: média, desvio e quantis de variáveis já
congeladas não constituem nova análise nem nova decisão. O que seria proibido é
derivar delas qualquer critério — e nada aqui alimenta seleção, filtro ou
modelo.

PRECISÃO INTEGRAL no CSV. Arredondamento pertence ao 20 e ao 21.

Camada RM. Não treina, não recalcula previsão, não refaz SHAP, não reestima
inferência.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import numpy as np                                          # noqa: E402
import pandas as pd                                         # noqa: E402

from glaciano.consolidacao import Consolidador             # noqa: E402

SECAO = "4.2"
HORIZONTES = [1, 4, 12, 13, 26]
QUANTIS = [0.01, 0.05, 0.25, 0.50, 0.75, 0.95, 0.99]


def descritiva(s: pd.Series) -> dict:
    v = s.dropna().astype(float)
    d = {"n_nao_nulo": int(len(v)), "media": np.nan, "desvio": np.nan,
         "minimo": np.nan, "maximo": np.nan}
    for q in QUANTIS:
        d["q%02d" % int(q * 100)] = np.nan
    if len(v):
        d.update({"media": float(v.mean()),
                  "desvio": float(v.std(ddof=1)) if len(v) > 1 else np.nan,
                  "minimo": float(v.min()), "maximo": float(v.max())})
        for q in QUANTIS:
            d["q%02d" % int(q * 100)] = float(v.quantile(q))
    return d


def main() -> int:
    argparse.ArgumentParser(description="RM02 — caracterizacao do painel.").parse_args()
    c = Consolidador("RM02", "resultados_caracterizacao_painel", SECAO, RAIZ)
    print("RM02 · %s Caracterização do painel analítico" % SECAO)

    # RM02-R01: adiar gravacoes ate a aprovacao das travas.
    pendentes = []

    def registrar(d, nome, ordenar, fonte, claim=""):
        pendentes.append((d, nome, ordenar, fonte, claim))


    alvos = ["data/processed/08_targets__h%d.parquet" % h for h in HORIZONTES]
    c.exigir("outputs/reports/04_auditoria_cobertura.csv",
             "outputs/reports/04_extremos.csv",
             "data/processed/03_linhagem_variaveis.csv",
             "data/processed/05_universo_operacional.parquet",
             "data/processed/06_painel_macro.parquet",
             "outputs/reports/06_registro_series_macro.csv",
             "data/processed/07_registro_features.csv",
             "outputs/reports/08_cobertura_targets.csv",
             "outputs/reports/10_features_ativas.csv",
             *alvos)

    cob = c.ler("outputs/reports/04_auditoria_cobertura.csv")
    ext = c.ler("outputs/reports/04_extremos.csv")
    lin = c.ler("data/processed/03_linhagem_variaveis.csv")
    uni = c.ler("data/processed/05_universo_operacional.parquet")
    mac = c.ler("outputs/reports/06_registro_series_macro.csv")
    reg = c.ler("data/processed/07_registro_features.csv")
    cta = c.ler("outputs/reports/08_cobertura_targets.csv")
    ativ = c.ler("outputs/reports/10_features_ativas.csv")

    # ------------------------------------------------ cobertura por bloco
    cb = cob.groupby("bloco_origem").agg(
        n_variaveis=("variavel", "nunique"),
        n_total=("n_total", "sum"), n_nao_nulo=("n_nao_nulo", "sum"),
        n_missing=("n_missing", "sum"),
        cobertura_pct_media=("cobertura_pct", "mean"),
        cobertura_pct_mediana=("cobertura_pct", "median"),
        n_fundos_max=("n_fundos", "max")).reset_index()
    cb["cobertura_pct_agregada"] = 100 * cb.n_nao_nulo / cb.n_total
    cb = cb.rename(columns={"bloco_origem": "bloco"})
    registrar(cb, "rm02_cobertura_blocos.csv", ["bloco"],
             "04_auditoria_cobertura.csv")

    # --------------------------------------------- cobertura por variável
    cv = cob.copy()
    cv["n_extremos"] = cv.variavel.map(ext.groupby("variavel").size()).fillna(0).astype(int)
    cv = cv.merge(lin[["variavel_cientifica", "predictive_eligible", "feature_role"]]
                  .rename(columns={"variavel_cientifica": "variavel"}),
                  on="variavel", how="left")
    registrar(cv, "rm02_cobertura_variaveis.csv", ["bloco_origem", "variavel"],
             "04_auditoria_cobertura.csv, 04_extremos.csv e 03_linhagem_variaveis.csv")

    # ------------------------------------------- descritivas das variáveis
    quant = [v for v in cob.variavel.unique()
             if v in uni.columns and pd.api.types.is_numeric_dtype(uni[v])]
    linhas = []
    bloco_de = dict(zip(cob.variavel, cob.bloco_origem))
    for v in sorted(quant):
        linhas.append({"variavel": v, "bloco": bloco_de.get(v, ""),
                       "escopo": "painel_completo", **descritiva(uni[v])})
    dv = pd.DataFrame(linhas)
    registrar(dv, "rm02_descritiva_variaveis.csv", ["bloco", "variavel"],
             "05_universo_operacional.parquet (variáveis do 04)")

    # ---------------------------------------------- descritivas dos targets
    linhas = []
    for h, cam in zip(HORIZONTES, alvos):
        t = c.ler(cam)
        for alvo in ("retorno_total", "retorno_preco"):
            if alvo not in t.columns:
                continue
            eleg = "%s_elegivel" % alvo
            base = t[t[eleg] == 1] if eleg in t.columns else t
            linhas.append({"target": alvo, "horizon": h, "escopo": "elegivel",
                           "n_observacoes": int(len(base)),
                           "n_fundos": int(base.FII.nunique()),
                           **descritiva(base[alvo])})
    dt = pd.DataFrame(linhas)
    dt = dt.merge(cta.rename(columns={"horizon": "horizon"}), on="horizon", how="left",
                  suffixes=("", "_cob08"))
    registrar(dt, "rm02_descritiva_targets.csv", ["target", "horizon"],
             "08_targets__h<N>.parquet e 08_cobertura_targets.csv")

    # ------------------------------------------------- features por bloco
    fb = reg.groupby("source_block").agg(
        n_features=("feature", "nunique"),
        n_variaveis_origem=("source_variable", "nunique"),
        n_transformacoes=("transformation", "nunique")).reset_index()
    fb = fb.rename(columns={"source_block": "bloco"})
    at = ativ[ativ.feature_ativa == 1] if "feature_ativa" in ativ else ativ
    mapa = dict(zip(reg.feature, reg.source_block))
    at = at.assign(bloco=at.feature.map(mapa))
    fb["n_features_ativas_alguma_vez"] = fb.bloco.map(
        at.groupby("bloco").feature.nunique()).fillna(0).astype(int)
    fb["n_series_macro_declaradas"] = fb.bloco.map(
        mac.groupby("source_block").serie.nunique()).fillna(0).astype(int)
    registrar(fb, "rm02_features_por_bloco.csv", ["bloco"],
             "07_registro_features.csv, 10_features_ativas.csv e "
             "06_registro_series_macro.csv")

    # -------------------------------------------------------------- travas
    erros = []
    if not np.isclose(cb.n_nao_nulo.sum() + cb.n_missing.sum(), cb.n_total.sum()):
        erros.append("cobertura por bloco não fecha: não nulo + missing != total")
    if (cb.cobertura_pct_agregada > 100).any() or (cb.cobertura_pct_agregada < 0).any():
        erros.append("cobertura agregada fora de [0,100]")
    if cv.variavel.duplicated().any():
        erros.append("variável duplicada na cobertura")
    if (dv.n_nao_nulo > len(uni)).any():
        erros.append("mais observações não nulas que linhas do painel")
    if set(dt.horizon) != set(HORIZONTES):
        erros.append("descritiva de targets sem os cinco horizontes")
    if (dt.n_observacoes <= 0).any():
        erros.append("target elegível sem observação")
    if int(fb.n_features.sum()) != int(reg.feature.nunique()):
        erros.append("features por bloco não somam o registro do 07")
    if (fb.n_features_ativas_alguma_vez > fb.n_features).any():
        erros.append("mais features ativas que declaradas no bloco")
    for q1, q2 in zip(QUANTIS, QUANTIS[1:]):
        a, b = "q%02d" % int(q1 * 100), "q%02d" % int(q2 * 100)
        if (dv[a] > dv[b] + 1e-12).any() or (dt[a] > dt[b] + 1e-12).any():
            erros.append("quantis não monotônicos entre %s e %s" % (a, b))
    if erros:
        raise SystemExit("RM02 travas violadas: %s" % erros)

    c.nota("cobertura_por_bloco", cb.set_index("bloco").cobertura_pct_agregada
           .round(4).to_dict())
    c.nota("features_por_bloco", fb.set_index("bloco")
           [["n_features", "n_features_ativas_alguma_vez"]].to_dict("index"))
    c.nota("descritivas_calculadas_aqui",
           "media, desvio e quantis de variaveis e targets ja congelados. Nao "
           "alimentam selecao, filtro ou modelo; sao estatistica de apresentacao "
           "da amostra, nao resultado cientifico novo.")

    # RM02-R01: validar todos os produtos antes da escrita.
    if len(pendentes) != 5:
        raise SystemExit("RM02: quantidade de produtos inesperada")

    nomes = [nome for _, nome, _, _, _ in pendentes]

    if len(nomes) != len(set(nomes)):
        raise SystemExit("RM02: produtos duplicados")

    for d, nome, ordenar, fonte, claim in pendentes:
        if not nome.startswith("rm02_"):
            raise SystemExit("RM02: nome invalido: " + nome)

        faltantes = [c for c in ordenar if c not in d.columns]
        if faltantes:
            raise SystemExit(
                "RM02: colunas ausentes em %s: %s"
                % (nome, faltantes)
            )

    for d, nome, ordenar, fonte, claim in pendentes:
        c.gravar(d, nome, ordenar, fonte, claim)

    c.fechar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
