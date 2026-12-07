#!/usr/bin/env python3
"""Diagnostico para a proposta de selecao do corpus de sentimento (somente leitura).

Le a publicacao cd04_v2 e grava, FORA do projeto, um perfil dos documentos D1 por
categoria/tipo/especie: contagens, tamanho, versoes e status, repeticao de frases entre
documentos (indicador de texto padronizado/boilerplate) e amostras de texto por tipo.
Nao altera nada no projeto.

Uso (na raiz do projeto, .venv_gilberto ativo):
  python <este arquivo> --root . --saida "<pasta fora do projeto>"
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

SEMENTE = 20261113
PUB = "data/text_corpus/registry/cd04_v2"
SEP_FRASE = re.compile(r"(?<=[.!?;])\s+|\n+")
DIGITOS = re.compile(r"\d+")
ESPACOS = re.compile(r"\s+")
# Indicador exploratorio (nao e lexico validado): termos de avaliacao ou perspectiva da gestao.
TERMOS_GESTAO = ["acreditamos", "entendemos", "esperamos", "avaliamos", "estimamos", "vemos",
                 "expectativa", "perspectiva", "perspectivas", "cenario", "cenário", "otimis",
                 "pessimis", "desafiador", "positivo", "negativo", "melhora", "piora",
                 "gestão", "gestor", "gestora", "estratégia", "oportunidade", "risco"]


def norm_frase(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).lower()
    s = DIGITOS.sub("0", s)
    return ESPACOS.sub(" ", s).strip()


def frases(texto: str) -> list[str]:
    return [f for f in (norm_frase(x) for x in SEP_FRASE.split(texto or "")) if len(f) >= 40]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--saida", type=Path, required=True)
    ap.add_argument("--min-docs-repeticao", type=int, default=5)
    a = ap.parse_args()
    raiz, saida = a.root.resolve(), a.saida.resolve()
    if saida.is_relative_to(raiz):
        print("ERRO: --saida precisa ficar fora do projeto")
        return 2
    saida.mkdir(parents=True, exist_ok=True)
    d = pd.read_parquet(raiz / PUB / "cd04_documentos.parquet")
    for c in ("categoria", "tipo", "especie", "status", "versao", "fiis", "motivo_fora_cd02", "texto",
              "available_at", "classe_extracao"):
        d[c] = d[c].astype("string").fillna("").astype(str)
    d["entra_cd02"] = d["motivo_fora_cd02"].eq("")
    d["ano"] = d["available_at"].str[:4]
    d["com_ocr"] = d["com_ocr"].fillna(False).astype(bool)

    # --- repeticao de frases entre documentos distintos (geral e dentro do mesmo FII)
    fr_doc = {int(i): frases(t) for i, t in zip(d["id"], d["texto"]) if t}
    ndocs_frase: Counter = Counter()
    for fs in fr_doc.values():
        ndocs_frase.update(set(fs))
    fii_de = dict(zip(d["id"].astype(int), d["fiis"]))
    ndocs_frase_fii: Counter = Counter()
    for i, fs in fr_doc.items():
        ndocs_frase_fii.update((fii_de[i], f) for f in set(fs))
    rep, rep_fii, nfr = {}, {}, {}
    for i, fs in fr_doc.items():
        tot = sum(len(f) for f in fs)
        nfr[i] = len(fs)
        if tot == 0:
            rep[i] = rep_fii[i] = None
            continue
        rep[i] = round(sum(len(f) for f in fs if ndocs_frase[f] >= a.min_docs_repeticao) / tot, 4)
        rep_fii[i] = round(sum(len(f) for f in fs if ndocs_frase_fii[(fii_de[i], f)] >= 2) / tot, 4)
    d["n_frases"] = d["id"].astype(int).map(nfr)
    d["frac_repetida_corpus"] = d["id"].astype(int).map(rep)
    d["frac_repetida_mesmo_fii"] = d["id"].astype(int).map(rep_fii)
    pal = d["texto"].str.lower().str.split()
    d["n_palavras"] = pal.map(len)
    d["termos_gestao_por_mil"] = [round(1000 * sum(1 for w in ws if any(w.startswith(t) for t in TERMOS_GESTAO))
                                        / len(ws), 2) if ws else None for ws in pal]

    chave = ["categoria", "tipo", "especie"]
    g = d.groupby(chave, dropna=False)
    tab = g.agg(n=("id", "size"), n_cd02=("entra_cd02", "sum"), n_com_ocr=("com_ocr", "sum"),
                n_fiis=("fiis", "nunique"), ano_min=("ano", "min"), ano_max=("ano", "max"),
                chars_mediana=("n_chars_texto", "median"),
                chars_p10=("n_chars_texto", lambda s: s.quantile(0.1)),
                chars_p90=("n_chars_texto", lambda s: s.quantile(0.9)),
                paginas_mediana=("n_paginas", "median"),
                frac_repetida_corpus_mediana=("frac_repetida_corpus", "median"),
                frac_repetida_mesmo_fii_mediana=("frac_repetida_mesmo_fii", "median"),
                termos_gestao_por_mil_mediana=("termos_gestao_por_mil", "median"),
                n_versao_maior_1=("versao", lambda s: int((s.astype(str) != "1").sum())),
                ).reset_index().sort_values(["categoria", "n"], ascending=[True, False])
    tab.to_csv(saida / "tipos.csv", index=False, encoding="utf-8-sig")
    sv = d.groupby(["categoria", "status", "versao"]).size().rename("n").reset_index()
    sv.to_csv(saida / "status_versoes.csv", index=False, encoding="utf-8-sig")
    d[["id", "categoria", "tipo", "especie", "status", "versao", "fiis", "ano", "classe_extracao",
       "entra_cd02", "com_ocr", "n_chars_texto", "n_paginas", "n_frases", "n_palavras",
       "frac_repetida_corpus", "frac_repetida_mesmo_fii", "termos_gestao_por_mil"]].to_csv(
        saida / "documentos.csv", index=False, encoding="utf-8-sig")

    rnd = random.Random(SEMENTE)
    with (saida / "amostras.jsonl").open("w", encoding="utf-8") as f:
        for k, grupo in d[d["entra_cd02"]].groupby(chave, dropna=False):
            ids = sorted(grupo["id"].astype(int).tolist())
            for i in rnd.sample(ids, min(3, len(ids))):
                r = d.loc[d["id"].astype(int).eq(i)].iloc[0]
                t = r["texto"]
                meio = len(t) // 2
                f.write(json.dumps({"categoria": k[0], "tipo": k[1], "especie": k[2], "id": i, "fiis": r["fiis"],
                                    "available_at": r["available_at"], "n_chars": int(r["n_chars_texto"]),
                                    "frac_repetida_corpus": r["frac_repetida_corpus"],
                                    "inicio": t[:2500], "meio": t[meio:meio + 1500]}, ensure_ascii=False) + "\n")
    pd.set_option("display.width", 250)
    pd.set_option("display.max_colwidth", 60)
    print(tab[["categoria", "tipo", "especie", "n", "n_cd02", "chars_mediana", "frac_repetida_corpus_mediana",
               "frac_repetida_mesmo_fii_mediana", "termos_gestao_por_mil_mediana", "n_versao_maior_1"]].to_string(index=False))
    print("\nstatus x versao:", d.groupby(["status", "versao"]).size().to_dict())
    print("GRAVADO EM:", saida)
    return 0


if __name__ == "__main__":
    sys.exit(main())
