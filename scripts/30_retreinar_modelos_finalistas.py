#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""30 — Retreino de finalistas, janela a janela, sem seleção em TEST.

09 controla datas; 08 controla rótulos; 10 fornece transformação quantitativa
train-only; 27 fornece sentimento; 29 fornece features selecionadas por janela;
12 fornece espaços/hiperparâmetros de árvores e o construtor original.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'src'))
import numpy as np
import pandas as pd
from gilberto import common as C
from gilberto import walkforward as W
from gilberto.preprocess import TrainPreprocessor
from gilberto import legacy_models as L

CFG = ROOT / 'config/doutorado.yaml'
REQUIRE = {'target': 'portfolio.target_coluna', 'horizon': 'portfolio.horizon_weeks',
           'familias': 'retreino_finalistas.familias',
           'reuse': 'retreino_finalistas.reutilizar_hiperparametros_legado',
           'retune': 'retreino_finalistas.retunar_no_painel_enriquecido',
           'aggregation': 'retreino_finalistas.agregacao_modelos'}


def opcoes(cfg):
    for k in REQUIRE.values():
        C.exigir(cfg, k)
    target = str(C.exigir(cfg,'portfolio.target_coluna'))
    h = int(C.exigir(cfg,'portfolio.horizon_weeks'))
    families = C.exigir(cfg,'retreino_finalistas.familias')
    reuse = C.exigir(cfg,'retreino_finalistas.reutilizar_hiperparametros_legado')
    retune = C.exigir(cfg,'retreino_finalistas.retunar_no_painel_enriquecido')
    aggregator = C.exigir(cfg,'retreino_finalistas.agregacao_modelos')
    if type(reuse) is not bool or type(retune) is not bool or reuse == retune:
        raise SystemExit('30: escolha exatamente uma política booleana: reuso OU retuning')
    if not isinstance(families,list) or not families or len(set(families)) != len(families):
        raise SystemExit('30: famílias devem formar lista não vazia sem repetição')
    if aggregator not in ('mean','median'):
        raise SystemExit("30: agregacao_modelos aceita somente 'mean' ou 'median'")
    if h < 1:
        raise SystemExit('30: horizonte inválido')
    if retune:
        trials = C.exigir(cfg,'retreino_finalistas.n_trials_optuna')
        if type(trials) is not int or trials < 1:
            raise SystemExit('30: retuning exige n_trials_optuna inteiro positivo')
    return target,h,families,reuse,retune,aggregator


def features_por_janela(tab, w, target, horizon):
    needed = {'feature','target','horizon','window'}
    if not needed.issubset(tab):
        raise SystemExit('30: 29_features_selecionadas.csv precisa de '
                         'feature,target,horizon,window, com seleção VALIDATION '
                         'individual por janela; seleção global introduziria look-ahead')
    z = tab[(tab['target'] == target) &
            (tab['horizon'].astype(int) == horizon) & (tab['window'] == w.window)].copy()
    if z.empty:
        raise SystemExit(f'30: 29 não selecionou features para {target}/h{horizon}/{w.window}')
    if z.duplicated('feature').any():
        raise SystemExit('30: features repetidas na seleção da janela')
    if 'selection_source' not in z or not z['selection_source'].eq('VALIDATION').all():
        raise SystemExit('30: falta prova explícita de seleção baseada em VALIDATION no 29')
    if 'validation_end' not in z:
        raise SystemExit('30: seleção 29 deve declarar validation_end para auditoria as-of')
    ends = pd.to_datetime(z['validation_end'], errors='coerce')
    if ends.isna().any() or not ends.eq(w.validation_end).all():
        raise SystemExit('30: data de validação do 29 não corresponde à janela do 09')
    return z['feature'].astype(str).tolist()


def matriz_janela(root, panel, w, horizon, cols):
    p = root / f'data/processed/10_matriz__h{horizon}__{w.window}.parquet'
    if not p.exists():
        raise SystemExit(f'30: matriz do 10 ausente: {p}')
    quant = [c for c in cols if not c.startswith('text_')]
    # 10 é a fonte para as features legadas; não reexecutar padronização
    # global sobre TEST nem usar stats de TEST por acidente.
    mat = pd.read_parquet(p)
    if not {'FII','week','split_role'}.issubset(mat):
        raise SystemExit('30: matriz 10 sem chaves/roles')
    missing = sorted(set(quant)-set(mat.columns))
    if missing:
        raise SystemExit(f'30: features quantitativas selecionadas ausentes no 10: {missing}')
    mat['week'] = pd.to_datetime(mat['week'])
    if mat.duplicated(['FII','week']).any():
        raise SystemExit('30: duplicatas FII/week na matriz 10')
    q = panel.loc[panel['elegivel'].eq(1)].copy()
    q = q.merge(mat[['FII','week','split_role']+quant], on=['FII','week'],
                how='inner', validate='one_to_one', suffixes=('', '_legacy10'))
    # Colunas do 27 que já estavam no 07 são brutas; removê-las em favor do 10.
    for col in quant:
        c10 = col+'_legacy10'
        if c10 in q:
            q[col] = q.pop(c10)
    if q.empty:
        raise SystemExit('30: 10 e 27 não compartilharam observações elegíveis')
    for role in ('train','validation','test'):
        obs = q.loc[W.papel(q,w,role)]
        if obs.empty:
            raise SystemExit(f'30: janela {w.window} sem {role}')
        if not obs['split_role'].eq(role).all():
            raise SystemExit(f'30: papéis do 10 discordam da geometria do 09 ({role})')
    tcols = [c for c in cols if c.startswith('text_')]
    if tcols:
        missing = sorted(set(tcols)-set(q.columns))
        if missing:
            raise SystemExit(f'30: features textuais selecionadas ausentes no 27: {missing}')
        train = q.loc[W.papel(q,w,'train') & q.eligible_target]
        pre = TrainPreprocessor.fit(train[tcols], tcols)
        if set(pre.active) != set(tcols):
            raise SystemExit('30: texto selecionado ficou inativo no TRAIN')
        q.loc[:,tcols] = pre.transform(q[tcols]).astype(float)
        preproc = pre.as_dict()
    else:
        preproc = {'active':[], 'origin':'none'}
    if not np.isfinite(q[cols].to_numpy(float)).all():
        raise SystemExit('30: matriz X contém NaN/Inf (rever 10 ou 27)')
    return q, preproc


def construir_parametros(root, family, selection, cfg, Xtr, ytr, Xva, yva,
                         target, horizon, window, retune):
    mod = L.carregar_script12(root)
    if family not in tuple(mod.FAMILIAS_CPU) + tuple(mod.FAMILIAS_GPU):
        raise SystemExit(f'30: família não reconhecida pelo 12: {family}')
    seed_base = int(C.exigir(cfg,'execucao.seed_base'))
    seed = mod.seed_estudo(seed_base, family, target, horizon, window)
    if not retune:
        sel = L.linha_selecao(selection, family, target, horizon, window)
        params = L.parametros_efetivos(root, sel, seed)
        return params, {'origem':'12_validation', 'seed':seed,
                        'validation_mse_12':float(sel.validation_mse)}
    import optuna
    optuna.logging.set_verbosity(optuna.logging.ERROR)
    study = optuna.create_study(direction='minimize', sampler=optuna.samplers.TPESampler(seed=seed))
    failures = []
    def objective(trial):
        pars = mod.espaco(trial, family, seed)
        try:
            trained, best = mod.treinar(family, pars, Xtr, ytr, Xva, yva,
                                        family in mod.COM_EARLY_STOPPING)
            score = float(np.mean((trained.predict(Xva)-yva)**2))
            if not np.isfinite(score):
                raise ValueError('validation_mse inválido')
            trial.set_user_attr('best_iteration', int(best))
            return score
        except Exception as exc:
            failures.append(type(exc).__name__)
            raise
    study.optimize(objective, n_trials=int(C.exigir(cfg,'retreino_finalistas.n_trials_optuna')),
                   catch=(Exception,))
    completed = [t for t in study.trials if t.state.name == 'COMPLETE']
    if not completed:
        raise SystemExit(f'30: nenhum trial convergiu em {family}/{window}: {failures[:3]}')
    best = study.best_trial
    pars = mod.espaco(optuna.trial.FixedTrial(best.params), family, seed)
    if family in mod.COM_EARLY_STOPPING:
        pars = mod.fixar_n_arvores(family, pars, best.user_attrs['best_iteration'])
    return pars, {'origem':'retuning_validation', 'seed':seed,
                  'validation_mse':best.value,'n_trials_completos':len(completed)}


def executar(cfg, *, root=ROOT, limit_windows=0, persist=True):
    target,horizon,families,reuse,retune,aggregator = opcoes(cfg)
    splits = W.janelas(W.abrir_splits(root/'data/processed/09_splits_walkforward.parquet'),
                        target,horizon)
    if limit_windows:
        splits = splits.head(limit_windows)
    panel = W.carregar_painel(root,target,horizon)
    selected_path = root/'outputs/results/doutorado/29_features_selecionadas.csv'
    if not selected_path.exists():
        raise SystemExit('30: execute o 29 por janela antes do retreino')
    selections = pd.read_csv(selected_path)
    legacy_path = root/'outputs/reports/12_selecao_hiperparametros.csv'
    if reuse and not legacy_path.exists():
        raise SystemExit('30: política de reuso exige outputs/reports/12_selecao_hiperparametros.csv')
    legacy = pd.read_csv(legacy_path) if reuse else None
    all_predictions, audit = [], []
    for w in splits.itertuples(index=False):
        cols = features_por_janela(selections,w,target,horizon)
        data, parameters = matriz_janela(root,panel,w,horizon,cols)
        tr = data.loc[W.papel(data,w,'train') & data.eligible_target]
        va = data.loc[W.papel(data,w,'validation') & data.eligible_target]
        te = data.loc[W.papel(data,w,'test')]
        W.auditar_treino(tr,'validation',w,horizon,w.validation_start)
        W.auditar_treino(pd.concat([tr,va]),'test',w,horizon,w.test_start)
        if not len(va) or not len(te):
            raise SystemExit(f'30: validação ou TEST vazios em {w.window}')
        Xtr=tr[cols].to_numpy('float32');ytr=tr[target].to_numpy('float64')
        Xva=va[cols].to_numpy('float32');yva=va[target].to_numpy('float64')
        Xfit=np.vstack([Xtr,Xva]);yfit=np.concatenate([ytr,yva])
        Xte=te[cols].to_numpy('float32')
        for family in families:
            params, source = construir_parametros(root,family,legacy,cfg,Xtr,ytr,Xva,yva,
                                                  target,horizon,w.window,retune)
            model = L.treinar(root,family,params,Xfit,yfit)
            predictions = np.asarray(model.predict(Xte),dtype=float)
            if len(predictions)!=len(te) or not np.isfinite(predictions).all():
                raise SystemExit(f'30: previsão inválida em {family}/{w.window}')
            pred = te[['FII','week']].copy()
            pred['target'] = target
            pred['horizon'] = horizon
            pred['window'] = w.window
            pred['model'] = family
            pred['scenario'] = 'R1D'
            pred['split'] = 'TEST'
            pred['prediction'] = predictions
            # y_true é apenas auditoria/avaliação, não influenciou fit/previsão.
            pred['y_true'] = te[target].where(te.eligible_target).to_numpy(dtype=float)
            all_predictions.append(pred)
            audit.append(dict(target=target,horizon=horizon,window=w.window,model=family,
                              scenario='R1D',n_train=int(len(tr)),n_validation=int(len(va)),
                              n_test=int(len(te)),n_features=len(cols),
                              features=cols, text_preprocess=parameters,
                              training_end=str(w.validation_end.date()),
                              test_start=str(w.test_start.date()),
                              embargo_weeks=horizon, selection_source='VALIDATION',
                              hyperparams_source=source,params_effective=params))
    raw = pd.concat(all_predictions,ignore_index=True)
    keys = ['FII','week','target','horizon','window']
    if raw.duplicated(keys+['model','scenario']).any():
        raise SystemExit('30: previsão duplicada em modelo/janela')
    counts = raw.groupby(keys, observed=True)['model'].nunique()
    if (counts != len(families)).any():
        raise SystemExit('30: famílias ausentes no ensemble de algumas observações')
    grouped = raw.groupby(keys,observed=True)
    agg = grouped['prediction'].mean() if aggregator=='mean' else grouped['prediction'].median()
    final = agg.rename('prediction').reset_index()
    final['split']='TEST'
    final['scenario']='R1D'
    final['model']='ensemble_'+aggregator
    final['y_true'] = grouped['y_true'].first().values
    if final.duplicated(['FII','week','target','horizon']).any():
        raise SystemExit('30: sobreposição TEST em janelas do 09')
    if persist:
        dest=root/'outputs/results/doutorado';dest.mkdir(parents=True,exist_ok=True)
        paths=[dest/'30_previsoes_finalistas_oos.parquet',
               dest/'30_previsoes_por_modelo_oos.parquet',
               dest/'30_auditoria_retreino.json']
        final.to_parquet(paths[0],index=False)
        raw.to_parquet(paths[1],index=False)
        C.gravar_json(paths[2], audit)
        inputs=[root/'data/processed/09_splits_walkforward.parquet',
                root/f'data/processed/08_targets__h{horizon}.parquet',
                root/'data/processed/27_features_sentimento.parquet',selected_path,
                root/'config/doutorado.yaml']
        if reuse: inputs.append(legacy_path)
        C.manifesto(root,'30','retreino_finalistas_walkforward',inputs,paths,time.time(),
                    {'selection_source':'VALIDATION','fit_roles':['train','validation'],
                     'test_role':'predict_only','policy':'reuse' if reuse else 'retune',
                     'aggregate':aggregator,'limit_windows_diagnostico':limit_windows})
    return final, raw, audit


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--preflight',action='store_true')
    ap.add_argument('--limit-windows',type=int,default=0,
                    help='Diagnóstico restrito; não use para resultados científicos')
    args=ap.parse_args()
    cfg=C.carregar_yaml(CFG)
    if args.preflight:
        missing=[v for v in REQUIRE.values() if C.obter(cfg,v) is None]
        if C.obter(cfg,'retreino_finalistas.retunar_no_painel_enriquecido') is True and \
           C.obter(cfg,'retreino_finalistas.n_trials_optuna') is None:
            missing.append('retreino_finalistas.n_trials_optuna')
        print(json.dumps({'script':'30','status':'bloqueado' if missing else 'configurado',
                          'pendencias':missing,
                          'split_09_existe':(ROOT/'data/processed/09_splits_walkforward.parquet').exists(),
                          'features_29_existe':(ROOT/'outputs/results/doutorado/29_features_selecionadas.csv').exists()},
                          ensure_ascii=False, indent=2))
        return 2 if missing else 0
    executar(cfg, limit_windows=args.limit_windows)
    print('30 · finalistas retreinados usando TRAIN+VALIDATION; TEST reservado à aplicação')
    return 0

if __name__=='__main__':
    raise SystemExit(main())
