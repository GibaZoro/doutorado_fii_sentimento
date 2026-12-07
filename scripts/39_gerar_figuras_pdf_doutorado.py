"""39 — Figura vetorial da carteira, sem números fabricados."""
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
NUM="39"
REQUIRE={}
def main(cfg,t0):
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    src=C.exigir_arquivo(ROOT/'outputs/figdata/37_portfolio_cumulative.csv')
    d=pd.read_csv(src)
    fig,ax=plt.subplots(figsize=(9,4.8));ax.plot(pd.to_datetime(d.week),d.cumulative_net)
    ax.set(xlabel='Semana',ylabel='Retorno líquido acumulado',title='Portfólio OOS');ax.grid(alpha=.2)
    out=ROOT/'outputs/figures/39_portfolio_cumulative.pdf';out.parent.mkdir(parents=True,exist_ok=True)
    fig.tight_layout();fig.savefig(out);plt.close(fig)
    C.manifesto(ROOT,'39','gerar_figuras_pdf_doutorado',[src],[out],t0)

if __name__=="__main__":
    raise SystemExit(run())
