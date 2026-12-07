"""29 — Seleção metaexplicável exclusivamente por evidências congeladas de VALIDATION."""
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
NUM="29"
REQUIRE={'k': 'meta_selecao.k_shap', 'recurrence': 'meta_selecao.minimo_recorrencia', 'jaccard': 'meta_selecao.minimo_estabilidade_jaccard', 'gain': 'meta_selecao.minimo_ganho_validacao', 'rule': 'meta_selecao.regra_combinacao', 'repeats': 'meta_selecao.permutation_repeats'}
def main(cfg,t0):
    # Seleção por (target, horizonte, janela) para impedir que uma validação
    # FUTURA escolha features de um TEST anterior.
    if C.obter(cfg,'meta_selecao.fonte_desempenho') != 'validation' or C.obter(cfg,'meta_selecao.usar_test_na_selecao') is not False:
        raise SystemExit('29: seleção só pode usar VALIDATION, nunca TEST')
    source=C.exigir_arquivo(ROOT/'outputs/reports/29_metricas_validacao_meta.csv',
                           'diagnóstico de validação para seleção')
    d=pd.read_csv(source)
    needed={'feature','ganho_validacao','recorrencia_shap','jaccard_shap',
            'target','horizon','window'}
    if not needed.issubset(d):
        raise SystemExit(f'29: faltam colunas {needed-set(d)}. É obrigatório selecionar por janela.')
    if 'split_role' not in d or not d['split_role'].eq('validation').all():
        raise SystemExit('29: relatório precisa declarar split_role=validation em todas as linhas')
    keys=['target','horizon','window','feature']
    if d.duplicated(keys).any(): raise SystemExit('29: feature duplicada dentro da janela')
    rule=C.exigir(cfg,'meta_selecao.regra_combinacao')
    if rule!='conjuncao':
        raise SystemExit('29: regra_combinacao não implementada; conjuncao exige aprovação prévia')
    from gilberto import walkforward as W
    splits=W.abrir_splits(ROOT/'data/processed/09_splits_walkforward.parquet')
    if d[['target','horizon','window']].isna().any().any():
        raise SystemExit('29: chave de janela com nulos')
    chosen=[]
    for (target,horizon,window),g in d.groupby(['target','horizon','window'],observed=True):
        geom=splits[(splits.target==target) & (splits.horizon.astype(int)==int(horizon)) &
                    (splits.window==window)]
        if len(geom)!=1:
            raise SystemExit(f'29: janela não corresponde ao 09: {target}/h{horizon}/{window}')
        w=geom.iloc[0]
        # Nem mesmo um relatório rotulado como validation basta sem corte temporal.
        if 'validation_end' not in g:
            raise SystemExit('29: informar validation_end do 09 no diagnóstico')
        dates=pd.to_datetime(g.validation_end,errors='coerce')
        if dates.isna().any() or not dates.eq(w.validation_end).all():
            raise SystemExit('29: data de validação não corresponde ao 09')
        mask=(g.ganho_validacao>=float(C.exigir(cfg,'meta_selecao.minimo_ganho_validacao')))&(g.recorrencia_shap>=float(C.exigir(cfg,'meta_selecao.minimo_recorrencia')))&(g.jaccard_shap>=float(C.exigir(cfg,'meta_selecao.minimo_estabilidade_jaccard')))
        group_chosen=(g.loc[mask].sort_values(['ganho_validacao','feature'],ascending=[False,True])
                      .head(int(C.exigir(cfg,'meta_selecao.k_shap'))).copy())
        if group_chosen.empty:
            raise SystemExit(f'29: nenhum atributo aprovado para {target}/h{horizon}/{window}')
        group_chosen['selection_source']='VALIDATION'
        chosen.append(group_chosen)
    out=ROOT/'outputs/results/doutorado/29_features_selecionadas.csv'
    out.parent.mkdir(parents=True,exist_ok=True)
    pd.concat(chosen,ignore_index=True).to_csv(out,index=False)
    C.manifesto(ROOT,'29','selecao_metaexplicavel_por_janela',
                [source,CFG,ROOT/'data/processed/09_splits_walkforward.parquet'],
                [out],t0,{'fonte':'validation','regra':rule,'por_janela':True})

if __name__=="__main__":
    raise SystemExit(run())
