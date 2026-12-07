"""40 — Tabela LaTeX derivada de métricas observadas."""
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
NUM="40"
REQUIRE={}
def main(cfg,t0):
    src=C.exigir_arquivo(ROOT/'outputs/tabdata/38_metricas_portfolio.csv')
    d=pd.read_csv(src)
    out=ROOT/'outputs/tables/40_metricas_portfolio.tex';out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(d.to_latex(index=False,float_format=lambda x:f'{x:.4f}'),encoding='utf-8')
    C.manifesto(ROOT,'40','gerar_tabelas_tex_doutorado',[src],[out],t0)

if __name__=="__main__":
    raise SystemExit(run())
