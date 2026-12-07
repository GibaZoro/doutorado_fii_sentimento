# -*- coding: utf-8 -*-
"""Validações independentes de solver para carteiras do doutorado."""
from __future__ import annotations

import numpy as np
import pandas as pd


def validar_pesos(w: pd.Series, max_weight: float, permitir_short: bool = False,
                   tol: float = 1e-7) -> None:
    x = w.astype(float).to_numpy()
    if not np.isfinite(x).all():
        raise SystemExit("pesos não finitos")
    if abs(float(x.sum()) - 1.0) > tol:
        raise SystemExit(f"pesos não somam 1: {x.sum()}")
    if not permitir_short and x.min() < -tol:
        raise SystemExit(f"peso negativo com short proibido: {x.min()}")
    if x.max() > max_weight + tol:
        raise SystemExit(f"peso acima do máximo: {x.max()} > {max_weight}")


def turnover(w: pd.Series, prev: pd.Series) -> float:
    idx = w.index.union(prev.index)
    a = w.reindex(idx, fill_value=0.0)
    b = prev.reindex(idx, fill_value=0.0)
    return float((a - b).abs().sum())
