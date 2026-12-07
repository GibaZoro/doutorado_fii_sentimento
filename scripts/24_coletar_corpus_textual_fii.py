#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""24_coletar_corpus_textual_fii.py — ingestão auditável do corpus textual.

O script NÃO classifica sentimento e NÃO força vínculo com FII. Ele apenas coleta/normaliza,
preserva proveniência, resolve timestamps explicitamente declarados e marca duplicatas.
Fontes sem regra verificável de ``available_at`` permanecem com disponibilidade desconhecida;
nunca se usa a data de coleta de 2026 como disponibilidade histórica.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import pandas as pd  # noqa: E402
from gilberto import common as C  # noqa: E402
from gilberto import texto as T  # noqa: E402

RAW = RAIZ / "data" / "text_corpus" / "raw"
PROC = RAIZ / "data" / "text_corpus" / "processed"
REPORTS = RAIZ / "outputs" / "reports"

CANON = ["title", "text", "published_at", "available_at", "url", "author", "language"]


def mapear_colunas(df: pd.DataFrame, src: Dict[str, Any]) -> pd.DataFrame:
    mp = src.get("column_map") or {}
    out = pd.DataFrame(index=df.index)
    for c in CANON:
        origem = mp.get(c)
        out[c] = df[origem] if origem and origem in df.columns else None
    return out


def ler_local(src: Dict[str, Any]) -> pd.DataFrame:
    path = RAIZ / str(src.get("path", ""))
    if not path.exists():
        raise SystemExit(f"24: fonte local ausente [{src['id']}]: {path}")
    adapter = src["adapter"]
    if adapter == "local_csv":
        d = pd.read_csv(path)
    elif adapter == "local_jsonl":
        d = pd.read_json(path, lines=True)
    elif adapter == "local_parquet":
        d = pd.read_parquet(path)
    else:
        raise SystemExit(f"24: adapter local desconhecido: {adapter}")
    return mapear_colunas(d, src)


def ler_rss(src: Dict[str, Any]) -> pd.DataFrame:
    try:
        import feedparser
    except ImportError as e:
        raise SystemExit("24: feedparser não instalado; use env/requirements_doutorado.txt") from e
    url = src.get("url")
    if not url:
        raise SystemExit(f"24: fonte RSS {src['id']} sem url")
    feed = feedparser.parse(url)
    if getattr(feed, "bozo", False) and not getattr(feed, "entries", []):
        raise SystemExit(f"24: falha ao ler RSS {src['id']}: {getattr(feed, 'bozo_exception', '')}")
    rows = []
    for e in feed.entries:
        pub = e.get("published") or e.get("updated")
        rows.append({
            "title": e.get("title", ""),
            "text": e.get("summary") or e.get("description") or "",
            "published_at": pub,
            "available_at": pub if src.get("available_equals_published") is True else None,
            "url": e.get("link", ""), "author": e.get("author", ""),
            "language": src.get("language"),
        })
    return pd.DataFrame(rows, columns=CANON)


def resolver_disponibilidade(d: pd.DataFrame, src: Dict[str, Any]) -> pd.DataFrame:
    d = d.copy()
    if src.get("available_equals_published") is True:
        d["available_at"] = d["available_at"].where(d["available_at"].notna(), d["published_at"])
    # Sem regra explícita, disponibilidade continua ausente. Não usa collected_at.
    d["published_at"] = pd.to_datetime(d["published_at"], errors="coerce", utc=True)
    d["available_at"] = pd.to_datetime(d["available_at"], errors="coerce", utc=True)
    return d


def marcar_duplicatas(d: pd.DataFrame) -> pd.DataFrame:
    d = d.copy().reset_index(drop=True)
    d["is_canonical"] = True
    d["duplicate_of"] = ""
    vistos: Dict[tuple, str] = {}
    for i, r in d.iterrows():
        keys = []
        if pd.notna(r.get("url")) and str(r.get("url")).strip():
            keys.append(("url", str(r["url"]).strip()))
        keys += [("raw_hash", r["raw_hash"]), ("clean_hash", r["clean_hash"])]
        parent = next((vistos[k] for k in keys if k in vistos and k[1]), None)
        if parent:
            d.at[i, "is_canonical"] = False; d.at[i, "duplicate_of"] = parent
        else:
            for k in keys:
                if k[1]: vistos[k] = r["document_id"]
    return d


def main() -> int:
    ap = argparse.ArgumentParser(description="24 — coleta/normaliza corpus textual de FIIs.")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(); t0 = time.time()
    cfg = C.carregar_yaml(RAIZ / "config" / "doutorado.yaml")
    fcfg = C.carregar_yaml(RAIZ / C.exigir(cfg, "texto.fontes_config"))
    fontes = [x for x in fcfg.get("fontes", []) if x.get("ativo") is True]
    if not fontes:
        raise SystemExit(
            "24: nenhuma fonte textual ativa em config/fontes_textuais.yaml. "
            "Isso é intencional: uma fonte real deve ser verificada antes de entrar no experimento."
        )
    ids = [x.get("id") for x in fontes]
    if None in ids or len(set(ids)) != len(ids):
        raise SystemExit("24: toda fonte ativa precisa de id único")

    PROC.mkdir(parents=True, exist_ok=True); REPORTS.mkdir(parents=True, exist_ok=True)
    out = PROC / "24_corpus_textual.parquet"
    if out.exists() and not args.force:
        raise SystemExit(f"24: {out.name} já existe; use --force")

    partes: List[pd.DataFrame] = []
    coletado = datetime.now(timezone.utc)
    for src in fontes:
        adapter = src.get("adapter")
        if adapter in {"local_csv", "local_jsonl", "local_parquet"}:
            d = ler_local(src)
        elif adapter == "rss":
            d = ler_rss(src)
        else:
            raise SystemExit(f"24: adapter não implementado [{src['id']}]: {adapter}")
        d = resolver_disponibilidade(d, src)
        d["source_id"] = src["id"]; d["source_type"] = src.get("tipo", "")
        d["adapter"] = adapter; d["collected_at"] = coletado
        d["license_note"] = src.get("license_note", "")
        partes.append(d)

    d = pd.concat(partes, ignore_index=True)
    d["title"] = d["title"].map(T.limpar_texto)
    d["text_raw"] = d["text"].map(T.limpar_texto)
    d["text_clean"] = (d["title"].fillna("") + "\n" + d["text_raw"].fillna("")).map(T.limpar_texto)
    d["raw_hash"] = d["text_raw"].map(T.hash_texto)
    d["clean_hash"] = d["text_clean"].map(T.hash_texto)
    d["document_id"] = [C.hash_obj([s, u, h])[:24] for s, u, h in zip(d.source_id, d.url.fillna(""), d.clean_hash)]
    d["text_len"] = d["text_clean"].str.len().astype("int32")
    d["available_known"] = d["available_at"].notna()
    d["published_known"] = d["published_at"].notna()
    d.drop(columns=["text"], inplace=True, errors="ignore")
    d = marcar_duplicatas(d)

    if d.document_id.duplicated().any():
        raise SystemExit("24: document_id duplicado após normalização")
    d.to_parquet(out, index=False)
    canonical = d[d.is_canonical].copy()
    canonical.to_parquet(PROC / "24_corpus_textual_canonico.parquet", index=False)

    rep = (d.groupby(["source_id", "source_type"], dropna=False)
           .agg(n_documentos=("document_id", "size"), n_canonicos=("is_canonical", "sum"),
                n_available_known=("available_known", "sum"),
                published_min=("published_at", "min"), published_max=("published_at", "max"))
           .reset_index())
    rep["pct_available_known"] = rep.n_available_known / rep.n_documentos
    rep.to_csv(REPORTS / "24_cobertura_fontes_textuais.csv", index=False)

    C.manifesto(RAIZ, "24", "coletar_corpus_textual_fii",
                [RAIZ / "config/doutorado.yaml", RAIZ / "config/fontes_textuais.yaml"],
                [out, PROC / "24_corpus_textual_canonico.parquet",
                 REPORTS / "24_cobertura_fontes_textuais.csv"], t0,
                {"fontes_ativas": ids, "n_documentos": len(d), "n_canonicos": len(canonical),
                 "available_at_nao_imputado_por_collected_at": True})
    print(f"24 · {len(d)} documentos · {len(canonical)} canônicos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
