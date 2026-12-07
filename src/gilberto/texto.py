# -*- coding: utf-8 -*-
"""Normalização, hashing e regras temporais do corpus textual."""
from __future__ import annotations

import hashlib
import html
import re
import unicodedata
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Tuple

import pandas as pd

TICKER_RE = re.compile(r"(?<![A-Z0-9])([A-Z]{4}\d{1,2})(?![A-Z0-9])", re.I)
WS = re.compile(r"\s+")
HTML_TAG = re.compile(r"<[^>]+>")


def limpar_texto(s: object) -> str:
    if s is None or (isinstance(s, float) and pd.isna(s)):
        return ""
    x = html.unescape(str(s))
    x = HTML_TAG.sub(" ", x)
    x = unicodedata.normalize("NFKC", x)
    return WS.sub(" ", x).strip()


def normalizar_busca(s: object) -> str:
    x = limpar_texto(s).upper()
    x = "".join(c for c in unicodedata.normalize("NFD", x)
                if unicodedata.category(c) != "Mn")
    return x


def hash_texto(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def extrair_tickers(texto: str) -> List[str]:
    return sorted(set(m.upper() for m in TICKER_RE.findall(texto or "")))


def semana_sexta(ts: pd.Series) -> pd.Series:
    """Semana W-FRI da disponibilidade. Timestamp inválido permanece NaT."""
    x = pd.to_datetime(ts, errors="coerce", utc=True)
    # Period remove timezone; isso é apenas rótulo de semana, não decisão intraday.
    naive = x.dt.tz_convert("UTC").dt.tz_localize(None)
    return naive.dt.to_period("W-FRI").dt.end_time.dt.normalize()


def defasar_semana(week: pd.Series, semanas: int) -> pd.Series:
    if semanas < 1:
        raise ValueError("lag textual deve ser >= 1 para a regra conservadora anti-vazamento")
    return pd.to_datetime(week) + pd.to_timedelta(7 * semanas, unit="D")


def validar_sem_lookahead(df: pd.DataFrame, available_col: str = "available_at",
                           week_col: str = "week_modelo") -> None:
    a = pd.to_datetime(df[available_col], errors="coerce", utc=True)
    w = pd.to_datetime(df[week_col], errors="coerce", utc=True)
    bad = a.notna() & w.notna() & (a >= w)
    # week_modelo representa 00:00 da sexta; como há lag >=1 semana, available_at
    # deve ser estritamente anterior ao início da semana de uso.
    if bad.any():
        ex = df.loc[bad, [available_col, week_col]].head(5).to_dict("records")
        raise SystemExit(f"look-ahead textual detectado em {int(bad.sum())} linhas: {ex}")
