# -*- coding: utf-8 -*-
"""Pré-processamento train-only para as extensões do doutorado."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List

import numpy as np
import pandas as pd


@dataclass
class TrainPreprocessor:
    features: List[str]
    median: Dict[str, float]
    q_lo: Dict[str, float]
    q_hi: Dict[str, float]
    mean: Dict[str, float]
    std: Dict[str, float]
    active: List[str]

    @classmethod
    def fit(cls, X: pd.DataFrame, features: Iterable[str], q_low: float = 0.001,
            q_high: float = 0.999) -> "TrainPreprocessor":
        features = [c for c in features if c in X.columns]
        if not features:
            raise SystemExit("nenhuma feature disponível para o pré-processamento")
        z = X[features].replace([np.inf, -np.inf], np.nan).astype(float)
        active = [c for c in features if z[c].notna().any() and float(z[c].var(skipna=True) or 0.0) > 0]
        if not active:
            raise SystemExit("nenhuma feature com suporte e variância no TRAIN")
        z = z[active]
        med = z.median(skipna=True)
        zi = z.fillna(med)
        lo = zi.quantile(q_low)
        hi = zi.quantile(q_high)
        zw = zi.clip(lo, hi, axis=1)
        mu = zw.mean()
        sd = zw.std(ddof=0).replace(0, np.nan)
        active2 = [c for c in active if np.isfinite(sd[c]) and sd[c] > 0]
        if not active2:
            raise SystemExit("nenhuma feature com desvio-padrão positivo no TRAIN")
        return cls(
            features=list(features),
            median={c: float(med[c]) for c in active2},
            q_lo={c: float(lo[c]) for c in active2},
            q_hi={c: float(hi[c]) for c in active2},
            mean={c: float(mu[c]) for c in active2},
            std={c: float(sd[c]) for c in active2},
            active=active2,
        )

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        out = pd.DataFrame(index=X.index)
        for c in self.active:
            s = pd.to_numeric(X[c], errors="coerce").replace([np.inf, -np.inf], np.nan)
            s = s.fillna(self.median[c]).clip(self.q_lo[c], self.q_hi[c])
            out[c] = (s - self.mean[c]) / self.std[c]
        if not np.isfinite(out.to_numpy(float)).all():
            raise SystemExit("pré-processamento produziu NaN/Inf")
        return out

    def as_dict(self) -> dict:
        return {
            "features_requested": self.features,
            "active": self.active,
            "median": self.median,
            "q_lo": self.q_lo,
            "q_hi": self.q_hi,
            "mean": self.mean,
            "std": self.std,
        }
