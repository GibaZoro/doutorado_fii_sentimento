"""38 — Consolida indicadores econômicos OOS."""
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
NUM="38"
REQUIRE={}
def main(cfg,t0):
    from gilberto.portfolio_stats import metricas
    src=C.exigir_arquivo(ROOT/'outputs/results/doutorado/34_retornos_portfolio.parquet')
    d=pd.read_parquet(src)
    metrics=metricas(d.net,52.0)
    metrics['mean_turnover']=float(d.turnover.mean());metrics['total_cost']=float(d.cost.sum())
    out=ROOT/'outputs/tabdata/38_metricas_portfolio.csv';out.parent.mkdir(parents=True,exist_ok=True)
    pd.DataFrame([metrics]).to_csv(out,index=False)
    C.manifesto(ROOT,'38','consolidar_tabdata_doutorado',[src],[out],t0)

if __name__=="__main__":
    raise SystemExit(run())
