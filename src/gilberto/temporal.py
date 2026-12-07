# -*- coding: utf-8 -*-
"""Utilidades para modelos temporais profundos sem vazamento entre FIIs."""
from __future__ import annotations

from typing import List, Tuple

import numpy as np
import pandas as pd


def construir_sequencias(df: pd.DataFrame, features: List[str], target: str,
                          seq_len: int) -> Tuple[np.ndarray, np.ndarray, pd.DataFrame]:
    if seq_len < 1:
        raise ValueError("sequence_length deve ser >= 1")
    xs, ys, keys = [], [], []
    for fii, g in df.sort_values(["FII", "week"]).groupby("FII", observed=True):
        g = g.reset_index(drop=True)
        X = g[features].to_numpy("float32")
        y = pd.to_numeric(g[target], errors="coerce").to_numpy("float64")
        for i in range(seq_len - 1, len(g)):
            if not np.isfinite(y[i]) or not np.isfinite(X[i-seq_len+1:i+1]).all():
                continue
            xs.append(X[i-seq_len+1:i+1])
            ys.append(y[i])
            keys.append({"FII": fii, "week": g.loc[i, "week"]})
    if not xs:
        return (np.empty((0, seq_len, len(features)), dtype="float32"),
                np.empty((0,), dtype="float64"), pd.DataFrame(columns=["FII", "week"]))
    return np.stack(xs), np.asarray(ys), pd.DataFrame(keys)


def require_torch():
    try:
        import torch
        return torch
    except ImportError as e:
        raise SystemExit("PyTorch não instalado; instale env/requirements_doutorado.txt") from e
