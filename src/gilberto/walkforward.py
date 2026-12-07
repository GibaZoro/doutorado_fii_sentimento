# -*- coding: utf-8 -*-
"""Contrato de janelas do 09 + targets do 08, consumido por 28 e 30.

É proibido recalcular janelas a partir do painel enriquecido. O 09 é a
fonte normativa dos intervalos e do embargo por horizonte.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd


DATES = ("train_start", "train_end", "validation_start", "validation_end",
         "test_start", "test_end")
SPLIT_KEYS = ("target", "horizon", "window")


def abrir_splits(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise SystemExit(f"09 ausente: {path}. Execute o script 09 legado.")
    s = pd.read_parquet(path).copy()
    required = set(DATES) | set(SPLIT_KEYS) | {"embargo_semanas"}
    if not required.issubset(s):
        raise SystemExit(f"09: colunas ausentes: {sorted(required-set(s))}")
    for col in DATES:
        s[col] = pd.to_datetime(s[col], errors="coerce")
        if s[col].isna().any():
            raise SystemExit(f"09: datas inválidas em {col}")
    if s.duplicated(list(SPLIT_KEYS)).any():
        raise SystemExit("09: chave target/horizon/window duplicada")
    for w in s.itertuples(index=False):
        h = int(w.horizon)
        if h < 1 or int(w.embargo_semanas) != h:
            raise SystemExit(f"09: embargo não corresponde ao horizonte {h}")
        if not (w.train_start <= w.train_end < w.validation_start <= w.validation_end < w.test_start <= w.test_end):
            raise SystemExit(f"09: intervalos sobrepostos/invertidos em {w.window}")
        if w.train_end + pd.Timedelta(weeks=h) >= w.validation_start:
            raise SystemExit(f"09: embargo TRAIN→VALIDATION violado em {w.window}")
        if w.validation_end + pd.Timedelta(weeks=h) >= w.test_start:
            raise SystemExit(f"09: embargo VALIDATION→TEST violado em {w.window}")
    return s.sort_values(["target", "horizon", "test_start", "window"]).reset_index(drop=True)


def janelas(splits: pd.DataFrame, target: str, horizon: int) -> pd.DataFrame:
    z = splits.loc[(splits["target"] == target) &
                   (splits["horizon"].astype(int) == int(horizon))].copy()
    if z.empty:
        raise SystemExit(f"09 não contém target={target!r}, horizonte={horizon}")
    if z.duplicated(["target", "horizon", "window"]).any():
        raise SystemExit("09: janelas duplicadas")
    seen = pd.DatetimeIndex([])
    for w in z.itertuples(index=False):
        dates = pd.date_range(w.test_start, w.test_end, freq="7D")
        if seen.intersection(dates).size:
            raise SystemExit("09: TEST sobreposto entre janelas")
        seen = seen.append(dates)
    return z.sort_values("test_start").reset_index(drop=True)


def carregar_painel(root: Path, target: str, horizon: int) -> pd.DataFrame:
    p = root / "data/processed/27_features_sentimento.parquet"
    tp = root / f"data/processed/08_targets__h{int(horizon)}.parquet"
    up = root / "data/processed/06_painel_macro.parquet"
    for f in (p, tp, up):
        if not f.exists():
            raise SystemExit(f"entrada necessária ausente: {f}")
    features = pd.read_parquet(p)
    if target in features or f"{target}_elegivel" in features:
        raise SystemExit("27 contém target futuro: risco de vazamento; rever a linhagem")
    required = {"FII", "week"}
    if not required.issubset(features):
        raise SystemExit("27: chaves FII/week ausentes")
    tg = pd.read_parquet(tp, columns=["FII", "week", target, target + "_elegivel"])
    elig = pd.read_parquet(up, columns=["FII", "week", "elegivel"])
    for name, df in (("27", features), ("08", tg), ("06", elig)):
        df["week"] = pd.to_datetime(df["week"], errors="raise")
        if df.duplicated(["FII", "week"]).any():
            raise SystemExit(f"{name}: chave FII/week duplicada")
    panel = features.merge(tg, on=["FII", "week"], how="left", validate="one_to_one")
    panel = panel.merge(elig, on=["FII", "week"], how="left", validate="one_to_one")
    if len(panel) != len(features):
        raise SystemExit("merges alteraram cardinalidade do 27")
    panel["eligible_target"] = (panel["elegivel"].eq(1) &
                                panel[f"{target}_elegivel"].eq(1) &
                                np.isfinite(pd.to_numeric(panel[target], errors="coerce")))
    return panel.sort_values(["FII", "week"]).reset_index(drop=True)


def papel(df: pd.DataFrame, w, role: str) -> pd.Series:
    left, right = {"train": (w.train_start, w.train_end),
                   "validation": (w.validation_start, w.validation_end),
                   "test": (w.test_start, w.test_end)}[role]
    return df["week"].between(left, right, inclusive="both")


def observacoes_maduras(df: pd.DataFrame, w, horizon: int, asof,
                         roles: Iterable[str]) -> pd.DataFrame:
    """O alvo com origem s está disponível SOMENTE se s+h <= asof.

    Não permite labels TEST nos ajustes, inclusive labels TEST já realizados.
    """
    mask = pd.Series(False, index=df.index)
    for r in roles:
        if r == "test":
            raise ValueError("TEST é proibido como fonte de ajuste")
        mask |= papel(df, w, r)
    cutoff = pd.Timestamp(asof) - pd.Timedelta(weeks=int(horizon))
    return df.loc[mask & df["eligible_target"] & df["week"].le(cutoff)].copy()


def auditar_treino(amostra: pd.DataFrame, role: str, w, horizon: int, asof) -> None:
    if amostra.empty:
        raise SystemExit("amostra de treinamento vazia")
    allowed_end = w.train_end if role == "validation" else w.validation_end
    if amostra["week"].gt(allowed_end).any():
        raise SystemExit("ajuste atravessou limite TRAIN/VALIDATION")
    if (amostra["week"] + pd.to_timedelta(int(horizon) * 7, unit="D")
            > pd.Timestamp(asof)).any():
        raise SystemExit("ajuste usou target que ainda não havia se realizado")
