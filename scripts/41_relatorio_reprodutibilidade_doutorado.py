"""41 — Registro de proveniência, versões e decisões científicas pendentes."""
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
NUM="41"
REQUIRE={}
def main(cfg,t0):
    import importlib.metadata
    sources=[x for pat in ('scripts/*.py','src/gilberto/*.py','config/*.yaml','outputs/results/doutorado/*','outputs/figdata/37_*','outputs/tabdata/38_*','outputs/figures/39_*','outputs/tables/40_*') for x in ROOT.glob(pat) if x.is_file()]
    inv=[{'file':p.relative_to(ROOT).as_posix(),'sha256':C.sha256(p),'bytes':p.stat().st_size} for p in sorted(set(sources))]
    packages={}
    for name in ['numpy','pandas','scipy','statsmodels','scikit-learn','cvxpy','arch','torch','transformers']:
        try:packages[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:packages[name]=None
    report={'status':'inventario_nao_comprova_execucao_integral','modo':'reprodutibilidade_metodologica','git_commit':C.git_commit(ROOT),'environment':C.ambiente(),'packages':packages,'files':inv,'pending_config':[k for k,v in flatten(cfg).items() if v is None]}
    out=ROOT/'outputs/reports/41_reprodutibilidade_doutorado.json';C.gravar_json(out,report)
    C.manifesto(ROOT,'41','relatorio_reprodutibilidade_doutorado',sources,[out],t0)
def flatten(obj,prefix=''):
    result={}
    for k,v in obj.items():
        key=f'{prefix}.{k}' if prefix else k
        if isinstance(v,dict):result.update(flatten(v,key))
        else:result[key]=v
    return result

if __name__=="__main__":
    raise SystemExit(run())
