"""34 — Retornos líquidos OOS; requer previamente alinhamento explícito de períodos de holding."""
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
NUM="34"
REQUIRE={'cost': 'portfolio.custo_bps', 'h': 'portfolio.horizon_weeks', 'benchmark': 'portfolio.benchmark'}
def main(cfg,t0):
    src=C.exigir_arquivo(ROOT/'outputs/results/doutorado/33_pesos_oos.parquet')
    # Retornos realizados devem ter timestamp de liquidação/holding e retorno total validado.
    realized=C.exigir_arquivo(ROOT/'outputs/results/doutorado/34_retornos_realizados_alinhados.parquet')
    w=pd.read_parquet(src);r=pd.read_parquet(realized)
    if not {'week','FII','realized_return','holding_start','holding_end'}.issubset(r):raise SystemExit('34: retorno exige holding_start/holding_end verificáveis')
    r['week']=pd.to_datetime(r.week,utc=True);r['holding_start']=pd.to_datetime(r.holding_start,utc=True);r['holding_end']=pd.to_datetime(r.holding_end,utc=True)
    w['week']=pd.to_datetime(w.week,utc=True)
    if (r.holding_start<r.week).any() or (r.holding_end<=r.holding_start).any():raise SystemExit('34: período de retorno inválido ou anterior à decisão')
    if w.duplicated(['week','FII']).any() or r.duplicated(['week','FII']).any():raise SystemExit('34: chaves duplicadas')
    m=w.merge(r,on=['week','FII'],how='left',validate='one_to_one')
    if m.realized_return.isna().any():raise SystemExit('34: retorno não disponível para posição executada')
    m['contribution']=m.weight*m.realized_return
    rows=[];prev=pd.Series(dtype=float)
    for week,g in m.groupby('week',sort=True):
        cur=g.set_index('FII').weight; keys=prev.index.union(cur.index)
        turnover=float((cur.reindex(keys,fill_value=0)-prev.reindex(keys,fill_value=0)).abs().sum())
        gross=float(g.contribution.sum());cost=turnover*float(C.exigir(cfg,'portfolio.custo_bps'))/10000
        rows.append({'week':week,'gross':gross,'cost':cost,'net':gross-cost,'turnover':turnover});prev=cur
    out=ROOT/'outputs/results/doutorado/34_retornos_portfolio.parquet';pd.DataFrame(rows).to_parquet(out,index=False)
    C.manifesto(ROOT,'34','avaliar_portfolios_oos',[src,realized,CFG],[out],t0)

if __name__=="__main__":
    raise SystemExit(run())
