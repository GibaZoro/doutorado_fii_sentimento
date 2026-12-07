#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""28 — ARIMA/ARIMAX walk-forward como benchmarks de sensibilidade.

Seleção de ordem exclusivamente em VALIDATION; aplicação em TEST com ordem
congelada, embargo por horizonte e refit as-of sem rótulos de TEST. Os modelos
profundos continuam em protocolo separado, não são simulados por este script.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
import pandas as pd
from gilberto import common as C
from gilberto import walkforward as W

CFG = ROOT / "config/doutorado.yaml"
SPLITS = ROOT / "data/processed/09_splits_walkforward.parquet"
DEST = ROOT / "outputs/results/doutorado"
REQUIRE = {
    "target": "portfolio.target_coluna",
    "horizon": "portfolio.horizon_weeks",
    "min_obs": "modelos_temporais.minimo_observacoes_por_fii",
    "orders": "modelos_temporais.econometricos.arima.ordens_candidatas",
}


def config_validada(cfg):
    target = str(C.exigir(cfg, "portfolio.target_coluna"))
    horizon = int(C.exigir(cfg, "portfolio.horizon_weeks"))
    min_obs = int(C.exigir(cfg, "modelos_temporais.minimo_observacoes_por_fii"))
    if horizon < 1 or min_obs < 4:
        raise SystemExit("28: horizonte >= 1 e mínimo de observações >= 4")
    arima = C.obter(cfg, "modelos_temporais.econometricos.arima.ativo") is True
    arimax = C.obter(cfg, "modelos_temporais.econometricos.arimax.ativo") is True
    if not (arima or arimax):
        raise SystemExit("28: nenhum econométrico ativo")
    orders = C.exigir(cfg, "modelos_temporais.econometricos.arima.ordens_candidatas")
    if not isinstance(orders, list) or not orders:
        raise SystemExit("28: ordens_candidatas deve ser lista não vazia")
    candidates = []
    for o in orders:
        if not isinstance(o, (list, tuple)) or len(o) != 3 or any(type(v) is not int or v < 0 for v in o):
            raise SystemExit("28: cada ordem deve ser uma tripla de inteiros não negativos")
        candidates.append(tuple(o))
    if len(set(candidates)) != len(candidates):
        raise SystemExit("28: ordens ARIMA duplicadas")
    exog = []
    if arimax:
        exog = C.exigir(cfg, "modelos_temporais.econometricos.arimax.exog_features")
        if not isinstance(exog, list) or not exog or len(set(exog)) != len(exog):
            raise SystemExit("28: exog_features deve ser lista de nomes distintos")
    return target, horizon, min_obs, candidates, exog, arima, arimax


def previsao_asof(panel, fii, asof, w, target, horizon, min_obs, order, exog, role):
    """Prevê y(t) sem conhecer y(t) nem outros y(s) com s+h > t."""
    from statsmodels.tsa.statespace.sarimax import SARIMAX

    g = panel.loc[(panel.FII == fii) & panel.week.le(asof)].sort_values("week")
    if g.empty:
        return np.nan, "sem_historico", 0
    allowed_roles = ("train",) if role == "validation" else ("train", "validation")
    known = W.observacoes_maduras(g, w, horizon, asof, allowed_roles)
    W.auditar_treino(known, role, w, horizon, asof) if len(known) else None
    if len(known) < min_obs:
        return np.nan, "historico_insuficiente", len(known)
    end = pd.Timestamp(asof)
    start = pd.Timestamp(g.week.min())
    dates = pd.date_range(start, end, freq="7D")
    if end not in dates or any(t not in dates for t in known.week):
        return np.nan, "calendario_irregular", len(known)
    known_y = known.set_index("week")[target].astype(float)
    y = known_y.reindex(dates)
    # Até s+h a informação sobre y(s) não existe; datas futuras permanecem NaN.
    last = known.week.max()
    historic = dates <= last
    steps = int((~historic).sum())
    if not steps:
        raise SystemExit("28: falha do embargo: nenhuma distância até a previsão")
    x = None
    if exog:
        missing = sorted(set(exog) - set(g.columns))
        if missing:
            raise SystemExit(f"28: exógenas ausentes no 27: {missing}")
        # Mediana ajustada com TRAIN permitido somente; nunca estima em TEST.
        xm = g.set_index("week")[exog].apply(pd.to_numeric, errors="coerce")
        base_x = xm.reindex(known.week)
        median = base_x.median()
        if not np.isfinite(median.to_numpy(float)).all():
            return np.nan, "exog_sem_suporte_train", len(known)
        x = xm.reindex(dates).fillna(median)
        if not np.isfinite(x.to_numpy(float)).all():
            return np.nan, "exog_nao_finita", len(known)
    if order[1] > 0 and len(known) <= order[1] + 2:
        return np.nan, "historico_insuficiente_d", len(known)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            model = SARIMAX(y.loc[historic].to_numpy(float),
                            exog=None if x is None else x.loc[historic].to_numpy(float),
                            order=order, trend="c", enforce_stationarity=False,
                            enforce_invertibility=False)
            result = model.fit(disp=False, maxiter=200)
            if not bool(result.mle_retvals.get("converged", True)):
                return np.nan, "nao_convergiu", len(known)
            val = result.forecast(steps=steps,
                                  exog=None if x is None else x.loc[~historic].to_numpy(float))
        v = float(np.asarray(val)[-1])
    except (ValueError, TypeError, np.linalg.LinAlgError) as exc:
        return np.nan, f"falha_fit:{type(exc).__name__}", len(known)
    return (v, "ok" if np.isfinite(v) else "previsao_nao_finita", len(known))


def executar(cfg, *, windows_limit=0, max_predictions=0, persist=True, root=ROOT):
    target, horizon, min_obs, orders, exog, use_arima, use_arimax = config_validada(cfg)
    splits_path = root / "data/processed/09_splits_walkforward.parquet"
    windows = W.janelas(W.abrir_splits(splits_path), target, horizon)
    if windows_limit:
        windows = windows.head(windows_limit)
    panel = W.carregar_painel(root, target, horizon)
    models = ([('arima', [])] if use_arima else []) + ([('arimax', exog)] if use_arimax else [])
    selections, forecasts, audit = [], [], []
    n_total = 0
    for w in windows.itertuples(index=False):
        for model_name, model_exog in models:
            scores = []
            for order in orders:
                rows = []
                va = panel.loc[W.papel(panel, w, "validation") & panel.elegivel.eq(1)]
                for r in va.itertuples(index=False):
                    pred, status, n_train = previsao_asof(panel, r.FII, r.week, w,
                                                          target, horizon, min_obs,
                                                          order, model_exog, "validation")
                    audit.append(dict(model=model_name, window=w.window, horizon=horizon,
                                      target=target, split="VALIDATION", FII=r.FII, week=r.week,
                                      order=str(order), status=status, n_train=n_train))
                    # Elegibilidade futura apenas para SCORING, nunca para decidir prever.
                    if status == "ok" and bool(r.eligible_target):
                        rows.append((pred - float(getattr(r, target))) ** 2)
                if rows:
                    scores.append((float(np.mean(rows)), order, len(rows)))
            if not scores:
                raise SystemExit(f"28: sem forecasts VALIDATION válidos em {w.window}/{model_name}; "
                                 "não há autorização para escolher ordem via TEST")
            mse, winner, n_val = min(scores, key=lambda z: (z[0], z[1]))
            selections.append(dict(target=target, horizon=horizon, window=w.window,
                                   model=model_name, order=json.dumps(winner),
                                   validation_mse=mse, n_validation_scored=n_val,
                                   selection_source="VALIDATION"))
            te = panel.loc[W.papel(panel, w, "test") & panel.elegivel.eq(1)]
            for r in te.itertuples(index=False):
                pred, status, n_train = previsao_asof(panel, r.FII, r.week, w,
                                                      target, horizon, min_obs,
                                                      winner, model_exog, "test")
                audit.append(dict(model=model_name, window=w.window, horizon=horizon,
                                  target=target, split="TEST", FII=r.FII, week=r.week,
                                  order=str(winner), status=status, n_train=n_train))
                if status == "ok":
                    forecasts.append(dict(FII=r.FII, week=r.week, target=target,
                                          horizon=horizon, window=w.window, model=model_name,
                                          scenario="TEMPORAL_BENCHMARK", split="TEST",
                                          prediction=pred, y_true=float(getattr(r, target))
                                          if bool(r.eligible_target) else np.nan,
                                          n_training_labels=n_train, selection="VALIDATION"))
                n_total += 1
                if max_predictions and n_total >= max_predictions:
                    break
            if max_predictions and n_total >= max_predictions:
                break
        if max_predictions and n_total >= max_predictions:
            break
    if not forecasts:
        raise SystemExit("28: nenhuma previsão TEST válida; consulte auditoria/limites")
    out = pd.DataFrame(forecasts)
    if out.duplicated(['FII','week','target','horizon','window','model']).any():
        raise SystemExit("28: previsões OOS duplicadas")
    if persist:
        dest = root / 'outputs/results/doutorado'
        dest.mkdir(parents=True, exist_ok=True)
        files = [dest / '28_previsoes_temporais_oos.parquet',
                 dest / '28_ordens_validadas.csv', dest / '28_auditoria_asof.csv']
        out.to_parquet(files[0], index=False)
        pd.DataFrame(selections).to_csv(files[1], index=False)
        pd.DataFrame(audit).to_csv(files[2], index=False)
        C.manifesto(root, '28', 'modelos_temporais_walkforward',
                    [splits_path, root/'data/processed/27_features_sentimento.parquet',
                     root/f'data/processed/08_targets__h{horizon}.parquet', root/'config/doutorado.yaml'],
                    files, time.time(), {'selected_from': 'VALIDATION', 'test_no_fit': True,
                                         'asof_maturity': 'week + horizon <= prediction_week',
                                         'modelos': [m for m, _ in models],
                                         'experimento_limitado': bool(windows_limit or max_predictions)})
    return out, pd.DataFrame(selections), pd.DataFrame(audit)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--preflight', action='store_true')
    ap.add_argument('--limit-windows', type=int, default=0,
                    help='Execução diagnóstica; 0 = todas as janelas')
    ap.add_argument('--max-predictions', type=int, default=0,
                    help='Limite diagnóstico, 0 = sem limite; não use em análise científica')
    args = ap.parse_args()
    cfg = C.carregar_yaml(CFG)
    if args.preflight:
        keys = list(REQUIRE.values()) + (["modelos_temporais.econometricos.arimax.exog_features"]
                                        if C.obter(cfg, "modelos_temporais.econometricos.arimax.ativo") else [])
        missing = [k for k in keys if C.obter(cfg,k) is None]
        print(json.dumps({'script':'28','status':'bloqueado' if missing else 'configurado',
                          'pendencias':missing, 'split_09_existe':SPLITS.exists()},
                         ensure_ascii=False, indent=2))
        return 2 if missing else 0
    executar(cfg, windows_limit=args.limit_windows, max_predictions=args.max_predictions)
    print('28 · ordens escolhidas em VALIDATION, previsões TEST gravadas')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
