# -*- coding: utf-8 -*-
"""Estimadores de risco com controles numéricos explícitos."""
from __future__ import annotations

import numpy as np
import pandas as pd


def nearest_psd(a: np.ndarray, eps: float = 1e-10) -> np.ndarray:
    a = np.asarray(a, dtype=float)
    a = (a + a.T) / 2.0
    vals, vecs = np.linalg.eigh(a)
    vals = np.maximum(vals, eps)
    out = (vecs * vals) @ vecs.T
    return (out + out.T) / 2.0


def is_psd(a: np.ndarray, tol: float = 1e-8) -> bool:
    a = (np.asarray(a, float) + np.asarray(a, float).T) / 2.0
    return bool(np.linalg.eigvalsh(a).min() >= -tol)


def downside_cov(ret: pd.DataFrame, threshold: float = 0.0) -> pd.DataFrame:
    x = ret.astype(float).copy()
    x = x.where(x < threshold, threshold)
    c = x.cov(min_periods=2)
    arr = nearest_psd(c.fillna(0.0).to_numpy(float))
    return pd.DataFrame(arr, index=c.index, columns=c.columns)


def historical_cvar(s: pd.Series, alpha: float) -> float:
    if not 0 < alpha < 1:
        raise ValueError("alpha deve estar em (0,1)")
    x = pd.Series(s).dropna().astype(float)
    if x.empty:
        return float("nan")
    q = x.quantile(1 - alpha)
    tail = x[x <= q]
    return float(-tail.mean()) if len(tail) else float("nan")


def garch_conditional_cov(ret: pd.DataFrame, p: int, q: int,
                          mean: str = "Constant", dist: str = "normal") -> np.ndarray:
    """GARCH univariado por ativo + correlação Ledoit-Wolf histórica.

    Os retornos são expressos em % no ajuste e reconvertidos para fração.
    Usa apenas a janela recebida (que o chamador deve limitar a datas anteriores).
    """
    from arch import arch_model
    from sklearn.covariance import LedoitWolf
    if p < 1 or q < 1:
        raise ValueError("ordens GARCH devem ser positivas")
    x = ret.astype(float)
    if x.isna().any().any() or not np.isfinite(x.to_numpy()).all():
        raise ValueError("GARCH exige painel finito e completo")
    vols = []
    for col in x:
        model = arch_model(x[col].to_numpy() * 100.0, mean=mean,
                           vol="GARCH", p=p, q=q, dist=dist, rescale=False)
        fitted = model.fit(disp="off", show_warning=False)
        v = float(fitted.forecast(horizon=1, reindex=False).variance.iloc[-1, 0])
        if not np.isfinite(v) or v <= 0:
            raise ValueError(f"variância GARCH inválida para {col}")
        vols.append(np.sqrt(v) / 100.0)
    corr = LedoitWolf().fit(x.to_numpy()).covariance_
    std = np.sqrt(np.diag(corr))
    if np.any(std <= 0):
        raise ValueError("variância histórica nula; correlação não identificada")
    corr = corr / np.outer(std, std)
    np.fill_diagonal(corr, 1.0)
    return nearest_psd(np.outer(vols, vols) * corr)
