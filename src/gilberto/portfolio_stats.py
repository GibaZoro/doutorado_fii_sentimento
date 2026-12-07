# -*- coding: utf-8 -*-
"""Métricas e inferência auxiliares para resultados econômicos."""
from __future__ import annotations

import numpy as np
import pandas as pd


def max_drawdown(r: pd.Series) -> float:
    x = pd.Series(r).fillna(0.0).astype(float)
    wealth = (1.0 + x).cumprod()
    peak = wealth.cummax()
    dd = wealth / peak - 1.0
    return float(dd.min()) if len(dd) else float("nan")


def metricas(r: pd.Series, periods_per_year: float) -> dict:
    x = pd.Series(r).dropna().astype(float)
    if len(x) < 2:
        return {k: float("nan") for k in
                ["mean", "vol", "sharpe", "sortino", "max_drawdown", "cumulative_return"]} | {"n": int(len(x))}
    mu, sd = float(x.mean()), float(x.std(ddof=1))
    dn = x[x < 0]
    dsd = float(dn.std(ddof=1)) if len(dn) > 1 else float("nan")
    return {
        "n": int(len(x)), "mean": mu, "vol": sd,
        "sharpe": mu / sd * np.sqrt(periods_per_year) if sd > 0 else float("nan"),
        "sortino": mu / dsd * np.sqrt(periods_per_year) if dsd > 0 else float("nan"),
        "max_drawdown": max_drawdown(x),
        "cumulative_return": float((1.0 + x).prod() - 1.0),
    }


def newey_west_mean(x: pd.Series, lag: int) -> dict:
    a = pd.Series(x).dropna().astype(float).to_numpy()
    n = len(a)
    if n < 3:
        return {"n": n, "mean": float("nan"), "se": float("nan"), "t": float("nan")}
    u = a - a.mean()
    gamma0 = float(np.dot(u, u) / n)
    v = gamma0
    L = min(max(0, int(lag)), n - 1)
    for j in range(1, L + 1):
        gamma = float(np.dot(u[j:], u[:-j]) / n)
        v += 2.0 * (1.0 - j / (L + 1.0)) * gamma
    se = float(np.sqrt(max(v, 0.0) / n))
    return {"n": n, "mean": float(a.mean()), "se": se,
            "t": float(a.mean() / se) if se > 0 else float("nan"), "lag": L}


def circular_block_bootstrap_mean(x, block_length: int, replications: int, seed: int,
                                  confidence: float = 0.95) -> dict:
    """IC para a média via bootstrap circular de blocos, com dependência serial."""
    a = pd.Series(x).dropna().to_numpy(dtype=float)
    n = len(a)
    if n < 5 or not 1 <= block_length <= n or replications < 100:
        raise ValueError("amostra, bloco ou número de réplicas insuficiente")
    if not 0 < confidence < 1:
        raise ValueError("confidence fora de (0,1)")
    rng = np.random.default_rng(seed)
    means = np.empty(replications)
    blocks = int(np.ceil(n / block_length))
    for i in range(replications):
        starts = rng.integers(0, n, size=blocks)
        idx = (starts[:, None] + np.arange(block_length)) % n
        means[i] = a[idx.ravel()[:n]].mean()
    tail = (1 - confidence) / 2
    lo, hi = np.quantile(means, [tail, 1-tail])
    return {"n":n,"mean":float(a.mean()),"ci_lower":float(lo),"ci_upper":float(hi),
            "block_length":block_length,"replications":replications,"confidence":confidence,
            "method":"circular_moving_block_percentile"}


def bootstrap_max_t_superiority(differentials: pd.DataFrame, block_length: int,
                                replications: int, seed: int) -> dict:
    """Teste conjunto bootstrap max-t centrado, unilateral, para superioridade.

    Não é o SPA de Hansen: não há recentering seletivo da estatística SPA.
    Testa H0: todas as médias dos diferenciais <= 0, com controle conjunto.
    """
    x = differentials.astype(float)
    if x.empty or x.isna().any().any() or not np.isfinite(x.to_numpy()).all():
        raise ValueError("diferenciais requerem matriz completa e finita")
    n, k = x.shape
    if n < 10 or replications < 100 or not 1 <= block_length <= n:
        raise ValueError("amostra, bloco ou réplicas insuficientes")
    a=x.to_numpy()
    scale=a.std(axis=0,ddof=1)/np.sqrt(n)
    if np.any(scale <= 0):
        raise ValueError("diferenciais sem variância")
    t_obs=a.mean(axis=0)/scale
    centered=a-a.mean(axis=0)
    rng=np.random.default_rng(seed)
    maxima=np.empty(replications)
    blocks=int(np.ceil(n/block_length))
    for i in range(replications):
        starts=rng.integers(0,n,size=blocks)
        idx=((starts[:,None]+np.arange(block_length))%n).ravel()[:n]
        sample=centered[idx,:]
        sample_scale=sample.std(axis=0,ddof=1)/np.sqrt(n)
        safe=np.where(sample_scale>0,sample_scale,np.inf)
        maxima[i]=np.max(sample.mean(axis=0)/safe)
    observed=float(np.max(t_obs))
    return {"method":"centered_circular_block_max_t_not_SPA",
            "observed_max_t":observed,"p_value":float((1+np.count_nonzero(maxima>=observed))/(replications+1)),
            "per_model_t":dict(zip(x.columns,map(float,t_obs))),
            "replications":replications,"block_length":block_length}
