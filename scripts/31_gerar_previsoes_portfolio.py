"""31 — Monta matriz OOS de previsões já congeladas, sem ajustar modelos no TEST."""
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
NUM="31"
REQUIRE={'h': 'portfolio.horizon_weeks', 'target': 'portfolio.target_coluna', 'aggregation': 'retreino_finalistas.agregacao_modelos'}
def main(cfg,t0):
    src=C.exigir_arquivo(ROOT/'outputs/results/doutorado/30_previsoes_finalistas_oos.parquet')
    df=pd.read_parquet(src)
    cols={'FII','week','prediction','horizon','split'}
    if not cols.issubset(df):raise SystemExit(f'31: faltam {cols-set(df)}')
    if df.duplicated(['FII','week','horizon','split']).any():raise SystemExit('31: duplicatas por FII/data/horizonte/split')
    h=int(C.exigir(cfg,'portfolio.horizon_weeks'))
    df=df[(df.horizon==h)&(df.split=='TEST')].copy()
    if df.empty or not np.isfinite(df.prediction.astype(float)).all():raise SystemExit('31: TEST vazio ou previsões inválidas')
    out=ROOT/'outputs/results/doutorado/31_previsoes_portfolio.parquet';out.parent.mkdir(parents=True,exist_ok=True);df.to_parquet(out,index=False)
    C.manifesto(ROOT,'31','gerar_previsoes_portfolio',[src,CFG],[out],t0,{'horizonte':h,'test_so_aplicacao':True})

if __name__=="__main__":
    raise SystemExit(run())
