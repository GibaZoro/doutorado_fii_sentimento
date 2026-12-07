#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""27_integrar_sentimento_painel.py — painel quantitativo + sentimento com lag anti-vazamento.

Ausência de texto NÃO é sentimento neutro: ``text_n_docs=0`` e as estatísticas de
sentimento permanecem NaN. Imputação/normalização pertencem ao TRAIN dos modelos posteriores.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from gilberto import common as C  # noqa: E402
from gilberto import texto as T  # noqa: E402

PROC_TEXT = RAIZ / "data" / "text_corpus" / "processed"
PROCESSED = RAIZ / "data" / "processed"
REPORTS = RAIZ / "outputs" / "reports"


def main() -> int:
    ap = argparse.ArgumentParser(description="27 — integra sentimento ao painel preditivo.")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(); t0 = time.time()
    cfg = C.carregar_yaml(RAIZ / "config/doutorado.yaml")
    lag = int(C.exigir(cfg, "texto.lag_min_semanas"))
    if lag < 1:
        raise SystemExit("27: o desenho conservador exige lag_min_semanas >= 1")

    corpus = C.exigir_arquivo(PROC_TEXT/"24_corpus_textual_canonico.parquet")
    links = C.exigir_arquivo(PROC_TEXT/"25_documento_fii.parquet")
    sent = C.exigir_arquivo(PROC_TEXT/"26_sentimento_documentos.parquet")
    feats = C.exigir_arquivo(PROCESSED/"07_features.parquet", "features legadas do 07")
    d = (pd.read_parquet(corpus, columns=["document_id","available_at","published_at","source_id","source_type"])
         .merge(pd.read_parquet(links), on="document_id", how="inner")
         .merge(pd.read_parquet(sent), on="document_id", how="inner"))
    d["available_at"] = pd.to_datetime(d.available_at, errors="coerce", utc=True)
    if bool(C.exigir(cfg, "texto.descartar_sem_available_at_na_integracao")):
        sem = int(d.available_at.isna().sum()); d = d[d.available_at.notna()].copy()
    else:
        sem = int(d.available_at.isna().sum())
        if sem:
            raise SystemExit("27: available_at ausente e descarte desativado; não há regra temporal segura")
    d["week_available"] = T.semana_sexta(d.available_at)
    d["week_modelo"] = T.defasar_semana(d.week_available, lag)
    T.validar_sem_lookahead(d, "available_at", "week_modelo")

    grp = ["FII", "week_modelo"]
    agg = d.groupby(grp, observed=True).agg(
        text_n_docs=("document_id","nunique"),
        text_sent_mean=("sentiment_score","mean"),
        text_sent_sd=("sentiment_score","std"),
        text_sent_median=("sentiment_score","median"),
        text_intensity_mean=("sentiment_intensity","mean"),
        text_entropy_mean=("sentiment_entropy","mean"),
        text_p_positive=("p_positivo","mean"),
        text_p_neutral=("p_neutro","mean"),
        text_p_negative=("p_negativo","mean"),
        text_n_sources=("source_id","nunique"),
    ).reset_index().rename(columns={"week_modelo":"week"})
    agg["text_n_docs"] = agg.text_n_docs.astype("int32")
    agg["text_n_sources"] = agg.text_n_sources.astype("int16")

    base = pd.read_parquet(feats)
    base["week"] = pd.to_datetime(base.week)
    agg["week"] = pd.to_datetime(agg.week)
    if agg.duplicated(["FII","week"]).any():
        raise SystemExit("27: agregação textual duplicou FII×week")
    out = base.merge(agg, on=["FII","week"], how="left")
    textcols = [c for c in out.columns if c.startswith("text_")]
    out["text_n_docs"] = out["text_n_docs"].fillna(0).astype("int32")
    out["text_n_sources"] = out["text_n_sources"].fillna(0).astype("int16")
    # As demais text_* permanecem NaN quando n_docs=0.
    if out.loc[out.text_n_docs.eq(0), [c for c in textcols if c not in {"text_n_docs","text_n_sources"}]].notna().any().any():
        raise SystemExit("27: semana sem texto contém estatística de sentimento")
    if len(out) != len(base) or out.duplicated(["FII","week"]).any():
        raise SystemExit("27: merge alterou cardinalidade/chave do painel 07")

    out.to_parquet(PROCESSED/"27_features_sentimento.parquet", index=False)
    reg = pd.DataFrame([{
        "feature": c, "source_block": "T", "transformation": "weekly_text_aggregation_lagged",
        "lag_weeks": lag, "missing_semantics": "no_text_observed" if c not in {"text_n_docs","text_n_sources"} else "zero_count",
        "available_rule": "available_at -> W-FRI -> +lag",
    } for c in textcols])
    reg.to_csv(PROCESSED/"27_registro_features_textuais.csv", index=False)
    cobertura = (out.groupby("week", observed=True)
                 .agg(n_fundos=("FII","nunique"), n_fundos_com_texto=("text_n_docs", lambda s: int((s>0).sum())),
                      n_documentos=("text_n_docs","sum")).reset_index())
    cobertura["pct_fundos_com_texto"] = cobertura.n_fundos_com_texto / cobertura.n_fundos
    cobertura.to_csv(REPORTS/"27_cobertura_sentimento.csv", index=False)
    C.manifesto(RAIZ, "27", "integrar_sentimento_painel", [corpus,links,sent,feats,RAIZ/"config/doutorado.yaml"],
                [PROCESSED/"27_features_sentimento.parquet", PROCESSED/"27_registro_features_textuais.csv",
                 REPORTS/"27_cobertura_sentimento.csv"], t0,
                {"lag_min_semanas": lag, "links_sem_available_at_descartados": sem,
                 "ausencia_texto_nao_e_neutro": True})
    print(f"27 · {len(out)} linhas · {len(textcols)} features textuais · lag={lag}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
