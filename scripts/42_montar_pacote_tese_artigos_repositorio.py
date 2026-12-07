"""42 — Pacote final condicionado à conclusão das decisões científicas."""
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
NUM="42"
REQUIRE={}
def main(cfg,t0):
    import zipfile
    report=C.exigir_arquivo(ROOT/'outputs/reports/41_reprodutibilidade_doutorado.json')
    state=json.loads(report.read_text(encoding='utf-8'))
    if state['pending_config']:raise SystemExit('42: configurações científicas pendentes; pacote final bloqueado: '+', '.join(state['pending_config']))
    required=[ROOT/f'outputs/{name}' for name in ['reports/22_reprodutibilidade.json','figures/39_portfolio_cumulative.pdf','tables/40_metricas_portfolio.tex']]
    for file in required:C.exigir_arquivo(file)
    out=ROOT/'outputs/package/42_tese_artigos_repositorio.zip';out.parent.mkdir(parents=True,exist_ok=True)
    files=[p for pattern in ['scripts/*.py','src/**/*.py','config/*.yaml','config/*.csv','env/*.txt','outputs/reports/22_*','outputs/reports/41_*','outputs/figures/39_*','outputs/tables/40_*'] for p in ROOT.glob(pattern) if p.is_file()]
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for file in sorted(set(files)):z.write(file,file.relative_to(ROOT))
    C.manifesto(ROOT,'42','montar_pacote_tese_artigos_repositorio',files,[out],t0)

if __name__=="__main__":
    raise SystemExit(run())
