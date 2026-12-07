"""35 — Inferência HAC Newey-West; bootstrap e SPA permanecem pendentes de implementação."""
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
NUM="35"
REQUIRE={'benchmark': 'inferencia_portfolio.benchmark', 'boot': 'inferencia_portfolio.bootstrap_replicacoes', 'spa': 'inferencia_portfolio.spa_replicacoes'}
def main(cfg,t0):
    from gilberto.portfolio_stats import newey_west_mean, circular_block_bootstrap_mean, bootstrap_max_t_superiority
    src=C.exigir_arquivo(ROOT/'outputs/results/doutorado/34_retornos_portfolio.parquet')
    df=pd.read_parquet(src)
    name=C.exigir(cfg,'inferencia_portfolio.benchmark')
    if name not in df:raise SystemExit('35: benchmark não está na tabela; avaliação incremental bloqueada')
    if not {'week','net',name}.issubset(df):raise SystemExit('35: esquema de retornos incompleto')
    if df.week.duplicated().any():raise SystemExit('35: semanas repetidas')
    df=df.sort_values('week')
    spread=df.net.astype(float)-df[name].astype(float)
    if not np.isfinite(spread).all():raise SystemExit('35: retornos não finitos')
    if len(spread)<3:raise SystemExit('35: amostra insuficiente')
    import math
    lag=max(int(C.exigir(cfg,'portfolio.horizon_weeks'))-1,int(math.floor(4*(len(spread)/100)**(2/9))))
    stat=newey_west_mean(spread,lag)
    out=ROOT/'outputs/results/doutorado/35_newey_west.json';C.gravar_json(out,stat)
    reps=int(C.exigir(cfg,'inferencia_portfolio.bootstrap_replicacoes'))
    if reps<100:raise SystemExit('35: bootstrap requer >=100 replicações')
    seed=int(C.exigir(cfg,'execucao.seed_base'))
    boot=circular_block_bootstrap_mean(spread, max(1,lag+1),reps,seed,
                    float(C.exigir(cfg,'inferencia_portfolio.nivel_confianca')))
    other=out.with_name('35_bootstrap_blocos.json');C.gravar_json(other,boot)
    # SPA requer implementação do recentering de Hansen, ainda NÃO disponível.
    # Implementamos como diagnóstico alternativo um teste conjunto max-t.
    candidate_columns=[c for c in df.columns if c.startswith('net_')]
    artifacts=[out,other]
    if candidate_columns:
        candidate=df[candidate_columns].astype(float).sub(df[name].astype(float),axis=0)
        joint=bootstrap_max_t_superiority(candidate,max(1,lag+1),
                    int(C.exigir(cfg,'inferencia_portfolio.spa_replicacoes')),seed)
        jointout=out.with_name('35_bootstrap_max_t_nao_spa.json')
        C.gravar_json(jointout,joint);artifacts.append(jointout)
    C.manifesto(ROOT,'35','testes_estatisticos_portfolio',[src,CFG],artifacts,t0,
                {'spa':'não implementado; max-t alternativo, explicitamente distinto de SPA'})

if __name__=="__main__":
    raise SystemExit(run())
