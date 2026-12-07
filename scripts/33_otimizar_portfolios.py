"""33 — Otimização convexa com restrições explícitas e falha para liquidez indisponível."""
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
NUM="33"
REQUIRE={'objective': 'portfolio.estrategia_objetivo', 'lambda': 'portfolio.aversao_risco', 'max': 'portfolio.peso_maximo_ativo', 'turn': 'portfolio.turnover_maximo', 'cost': 'portfolio.custo_bps', 'participation': 'portfolio.participacao_max_volume', 'notional': 'portfolio.notional_brl', 'rebalance': 'portfolio.rebalance_every_weeks', 'minimum': 'portfolio.minimo_ativos'}
def main(cfg,t0):
    import cvxpy as cp
    from gilberto.portfolio import validar_pesos
    preds=C.exigir_arquivo(ROOT/'outputs/results/doutorado/31_previsoes_portfolio.parquet')
    covfile=C.exigir_arquivo(ROOT/'outputs/results/doutorado/32_covariancia_oos.parquet')
    if C.exigir(cfg,'portfolio.estrategia_objetivo')!='media_variancia':raise SystemExit('33: objetivo indisponível; somente media_variancia')
    df=pd.read_parquet(preds);mat=pd.read_parquet(covfile)
    # O método principal de risco não é escolhido com base no resultado do TEST.
    method=C.exigir(cfg,'risco.metodo_portfolio')
    if method not in set(mat.method):raise SystemExit(f'33: método de risco indisponível: {method}')
    mat=mat.loc[mat.method==method].copy()
    if df.duplicated(['week','FII']).any() or mat.duplicated(['week','FII_i','FII_j']).any():
        raise SystemExit('33: chaves duplicadas no painel de previsões/covariâncias')
    if C.exigir(cfg,'portfolio.participacao_max_volume') is not None:
        raise SystemExit('33: requer contrato de volume financeiro as-of para capacidade')
    wprev=pd.Series(dtype=float); rows=[]
    cap=float(C.exigir(cfg,'portfolio.peso_maximo_ativo')); risk=float(C.exigir(cfg,'portfolio.aversao_risco'))
    cost=float(C.exigir(cfg,'portfolio.custo_bps'))/10000; turn=float(C.exigir(cfg,'portfolio.turnover_maximo'))
    if cap<=0 or cap>1 or risk<0 or cost<0 or turn<0:raise SystemExit('33: parâmetros fora do domínio')
    for week,g in df.groupby('week',sort=True):
        names=sorted(g.FII.astype(str)); sub=mat[mat.week==week]; available=set(sub.FII_i)&set(sub.FII_j)
        missing=set(names)-available
        if missing:raise SystemExit(f'33: faltam covariâncias para {sorted(missing)} em {week}')
        if len(names)<int(C.exigir(cfg,'portfolio.minimo_ativos')):raise SystemExit('33: universo pequeno')
        mu=g.set_index('FII').loc[names,'prediction'].astype(float).values
        co=sub.pivot(index='FII_i',columns='FII_j',values='cov').loc[names,names].to_numpy(float)
        if not np.isfinite(mu).all() or not np.isfinite(co).all():
            raise SystemExit(f'33: previsão ou covariância não finita em {week}')
        if len(names)*cap<1:raise SystemExit('33: restrição de concentração inviável')
        # Giro inclui liquidação integral de posições que deixaram o universo.
        exiting=float(wprev.drop(index=names,errors='ignore').abs().sum())
        prev=wprev.reindex(names,fill_value=0).to_numpy(); w=cp.Variable(len(names))
        objective=cp.Maximize(mu@w-risk*cp.quad_form(w,cp.psd_wrap(co))-cost*cp.norm1(w-prev))
        constraints=[w>=0,w<=cap,cp.sum(w)==1,cp.norm1(w-prev)+exiting<=turn]
        pr=cp.Problem(objective,constraints);pr.solve(solver=C.exigir(cfg,'portfolio.solver'))
        if w.value is None:raise SystemExit(f'33: solver inviável {week} status={pr.status}')
        wprev=pd.Series(np.asarray(w.value).ravel(),index=names);validar_pesos(wprev,cap,tol=1e-5)
        rows += [{'week':week,'FII':name,'weight':float(weight)} for name,weight in wprev.items()]
    out=ROOT/'outputs/results/doutorado/33_pesos_oos.parquet';pd.DataFrame(rows).to_parquet(out,index=False)
    C.manifesto(ROOT,'33','otimizar_portfolios',[preds,covfile,CFG],[out],t0)

if __name__=="__main__":
    raise SystemExit(run())
