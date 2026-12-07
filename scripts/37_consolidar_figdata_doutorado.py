"""37 — Consolida curva de retorno líquido acumulado para figura."""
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
NUM="37"
REQUIRE={}
def main(cfg,t0):
    src=C.exigir_arquivo(ROOT/'outputs/results/doutorado/34_retornos_portfolio.parquet')
    d=pd.read_parquet(src).sort_values('week')
    if not {'week','net'}.issubset(d):raise SystemExit('37: colunas faltantes')
    d['cumulative_net']=(1+d.net.astype(float)).cumprod()-1
    out=ROOT/'outputs/figdata/37_portfolio_cumulative.csv';out.parent.mkdir(parents=True,exist_ok=True);d[['week','cumulative_net']].to_csv(out,index=False)
    C.manifesto(ROOT,'37','consolidar_figdata_doutorado',[src],[out],t0)

if __name__=="__main__":
    raise SystemExit(run())
