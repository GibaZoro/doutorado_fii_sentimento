"""32 — Ledoit-Wolf com janela estritamente passada; GARCH requer rotina adicional (sem alegar estimativa)."""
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
NUM="32"
REQUIRE={'lookback': 'risco.lookback_weeks', 'minobs': 'risco.minimo_observacoes', 'alpha': 'risco.cvar_alpha', 'garchp': 'risco.garch.p', 'garchq': 'risco.garch.q'}
def main(cfg,t0):
    from sklearn.covariance import LedoitWolf
    from gilberto.risco import nearest_psd, downside_cov, historical_cvar, garch_conditional_cov
    src=C.exigir_arquivo(ROOT/'data/processed/05_painel_mercado_minimo.parquet')
    pred=C.exigir_arquivo(ROOT/'outputs/results/doutorado/31_previsoes_portfolio.parquet')
    raw=pd.read_parquet(src); forecasts=pd.read_parquet(pred)
    col=C.exigir(cfg,'risco.retorno_coluna')
    if not {'FII','week',col}.issubset(raw): raise SystemExit('32: painel de retornos sem colunas exigidas')
    raw['week']=pd.to_datetime(raw.week); forecasts['week']=pd.to_datetime(forecasts.week)
    window=int(C.exigir(cfg,'risco.lookback_weeks')); minimum=int(C.exigir(cfg,'risco.minimo_observacoes'))
    if window<minimum or minimum<3:raise SystemExit('32: janela e mínimo incompatíveis')
    alpha=float(C.exigir(cfg,'risco.cvar_alpha'))
    if not 0<alpha<1:raise SystemExit('32: cvar_alpha fora de (0,1)')
    ret=raw.pivot(index='week',columns='FII',values=col).sort_index()
    outs=[]; tails=[]
    for week,g in forecasts.groupby('week'):
        names=sorted(set(g.FII))
        hist=ret.loc[ret.index<week,names].tail(window)
        complete=hist.dropna(axis=1,thresh=minimum)
        absent=set(names)-set(complete.columns)
        if absent:raise SystemExit(f'32: histórico insuficiente dos ativos {sorted(absent)} em {week}; não excluir ativos silenciosamente')
        complete=complete.dropna(axis=0,how='any')
        if len(complete)<minimum: raise SystemExit(f'32: sem histórico suficiente em {week}')
        estimates={'ledoit_wolf': nearest_psd(LedoitWolf().fit(complete.to_numpy(float)).covariance_),
                   'downside': downside_cov(complete, float(C.exigir(cfg,'risco.downside_threshold'))).to_numpy(float)}
        if C.obter(cfg,'risco.garch.ativo'):
            estimates['garch_corr_shrink']=garch_conditional_cov(
                complete, int(C.exigir(cfg,'risco.garch.p')),
                int(C.exigir(cfg,'risco.garch.q')),
                str(C.exigir(cfg,'risco.garch.mean')),
                str(C.exigir(cfg,'risco.garch.dist')))
        for method,cov in estimates.items():
            for i,a in enumerate(complete.columns):
                for j,b in enumerate(complete.columns):
                    outs.append({'week':week,'FII_i':a,'FII_j':b,'cov':float(cov[i,j]),'method':method,'n_history':len(complete)})
        for name in complete.columns:
            tails.append({'week':week,'FII':name,'cvar_loss':historical_cvar(complete[name],alpha),
                          'alpha_confidence':alpha,'n_history':len(complete)})
    out=ROOT/'outputs/results/doutorado/32_covariancia_oos.parquet';out.parent.mkdir(parents=True,exist_ok=True)
    pd.DataFrame(outs).to_parquet(out,index=False)
    tailout=out.with_name('32_cvar_historico_oos.parquet');pd.DataFrame(tails).to_parquet(tailout,index=False)
    C.manifesto(ROOT,'32','estimar_risco_covariancia',[src,pred,CFG],[out,tailout],t0,
                {'metodos':sorted(set(x['method'] for x in outs)),'regra':'history < week',
                 'cvar':'historical per asset; not portfolio CVaR'})

if __name__=="__main__":
    raise SystemExit(run())
