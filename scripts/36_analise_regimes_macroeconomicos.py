"""36 — Markov-Switching ex post, nunca usado como informação de decisão."""
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations
import argparse, sys, time, json
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'src'))
import numpy as np
import pandas as pd
from gilberto import common as C
CFG=ROOT/'config/doutorado.yaml'
def run():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--preflight',action='store_true',help='Verifica configuração sem executar')
    args=ap.parse_args()
    cfg=C.carregar_yaml(CFG)
    if args.preflight:
        pending={k:v for k,v in REQUIRE.items() if C.obter(cfg,v) is None}
        print(json.dumps({'script':NUM,'status':'bloqueado' if pending else 'configurado','pendencias':pending},ensure_ascii=False,indent=2))
        return 2 if pending else 0
    for key in REQUIRE.values(): C.exigir(cfg,key)
    t0=time.time()
    main(cfg,t0)
    return 0
NUM="36"
REQUIRE={'k': 'regimes.k_regimes', 'series': 'regimes.serie_markov'}
def main(cfg,t0):
    from statsmodels.tsa.regime_switching.markov_regression import MarkovRegression
    if C.obter(cfg,'regimes.markov_ex_post') is not True:raise SystemExit('36: apenas descrição ex post implementada; nunca usar regimes suavizados na decisão de carteira')
    src=C.exigir_arquivo(ROOT/'outputs/results/doutorado/36_serie_regimes.csv')
    d=pd.read_csv(src);series=str(C.exigir(cfg,'regimes.serie_markov'))
    if not {'week',series}.issubset(d):raise SystemExit('36: série não encontrada')
    d=d.sort_values('week').dropna(subset=[series])
    k=int(C.exigir(cfg,'regimes.k_regimes'))
    if k<2 or len(d)<max(30,10*k):raise SystemExit('36: k/amostra inadequados')
    fit=MarkovRegression(d[series].astype(float),k_regimes=k,trend='c',switching_variance=bool(C.obter(cfg,'regimes.switching_variance'))).fit(disp=False)
    prob=fit.smoothed_marginal_probabilities.copy();prob.columns=[f'regime_{i}_smoothed_expost' for i in range(k)]
    out=ROOT/'outputs/results/doutorado/36_regimes_expost.csv';out.parent.mkdir(parents=True,exist_ok=True)
    pd.concat([d[['week']].reset_index(drop=True),prob.reset_index(drop=True)],axis=1).to_csv(out,index=False)
    C.manifesto(ROOT,'36','analise_regimes_macroeconomicos',[src,CFG],[out],t0,{'expost_only':True})

if __name__=="__main__":
    raise SystemExit(run())
