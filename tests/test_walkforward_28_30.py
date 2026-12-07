"""Testes sintéticos sem dados financeiros reais, inclusive sem pyarrow.

Parquet é emulado somente dentro destes testes por pickle. Em produção o script
usa Parquet verdadeiro e a dependência pyarrow do ambiente legado.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from gilberto import walkforward as W
from gilberto import legacy_models as L


def carregar_script(numero):
    name=next((ROOT/'scripts').glob(f'{numero}_*.py'))
    spec=importlib.util.spec_from_file_location(f'teste_script_{numero}',name)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def fake_parquet(monkeypatch):
    def read(path, columns=None, **kwargs):
        x=pd.read_pickle(path)
        return x[columns] if columns is not None else x
    def write(self,path,**kwargs):
        self.to_pickle(path)
    monkeypatch.setattr(pd,'read_parquet',read)
    monkeypatch.setattr(pd.DataFrame,'to_parquet',write)


def fixture_projeto(tmp_path, *, h=1, variation=0):
    p=tmp_path
    for folder in ('data/processed','outputs/results/doutorado','outputs/reports'):
        (p/folder).mkdir(parents=True,exist_ok=True)
    weeks=pd.date_range('2021-01-01',periods=34,freq='7D')
    w={'target':'retorno_total','horizon':h,'window':'j01',
       'train_start':weeks[0],'train_end':weeks[12],
       'validation_start':weeks[14], 'validation_end':weeks[20],
       'test_start':weeks[22],'test_end':weeks[26], 'embargo_semanas':h}
    pd.DataFrame([w]).to_pickle(p/'data/processed/09_splits_walkforward.parquet')
    n=len(weeks)
    rng=np.random.default_rng(3)
    y=np.sin(np.arange(n)/5)+rng.normal(0,0.05,n)
    y[22:27] += variation
    base=pd.DataFrame({'FII':['TEST11']*n,'week':weeks,
                       'legacy_a':np.sin(np.arange(n)/7),
                       'text_sent_mean':np.cos(np.arange(n)/8),
                       'text_n_docs':[1]*n})
    base.to_pickle(p/'data/processed/27_features_sentimento.parquet')
    tg=pd.DataFrame({'FII':['TEST11']*n,'week':weeks,
                     'retorno_total':y,'retorno_total_elegivel':[1]*n})
    tg.to_pickle(p/'data/processed/08_targets__h1.parquet')
    pd.DataFrame({'FII':['TEST11']*n,'week':weeks,
                  'elegivel':[1]*n}).to_pickle(p/'data/processed/06_painel_macro.parquet')
    part=np.where(weeks<=w['train_end'],'train',
                  np.where((weeks>=w['validation_start']) &
                           (weeks<=w['validation_end']),'validation',
                           np.where((weeks>=w['test_start']) &
                                    (weeks<=w['test_end']),'test','embargo')))
    train_mat=base.loc[part!='embargo',['FII','week','legacy_a']].copy()
    train_mat['split_role']=part[part!='embargo']
    train_mat.to_pickle(p/'data/processed/10_matriz__h1__j01.parquet')
    pd.DataFrame([dict(feature='legacy_a',target='retorno_total',horizon=1,
                       window='j01',validation_end=w['validation_end'],
                       selection_source='VALIDATION',
                       ganho_validacao=.2, recorrencia_shap=.9,jaccard_shap=.8),
                  dict(feature='text_sent_mean',target='retorno_total',horizon=1,
                       window='j01',validation_end=w['validation_end'],
                       selection_source='VALIDATION',
                       ganho_validacao=.2,recorrencia_shap=.9,jaccard_shap=.8)]).to_csv(
          p/'outputs/results/doutorado/29_features_selecionadas.csv',index=False)
    pd.DataFrame([dict(model='random_forest',target='retorno_total',horizon=1,
                       window='j01',parametros='{}',validation_mse=.2,
                       best_iteration=-1)]).to_csv(
         p/'outputs/reports/12_selecao_hiperparametros.csv',index=False)
    return p, SimpleNamespace(**w)


def c28():
    return {'portfolio':{'target_coluna':'retorno_total','horizon_weeks':1},
            'modelos_temporais':{
                'minimo_observacoes_por_fii':6,
                'econometricos':{'arima':{'ativo':True,'ordens_candidatas':[[1,0,0]]},
                                'arimax':{'ativo':False}}}}


def c30():
    return {'portfolio':{'target_coluna':'retorno_total','horizon_weeks':1},
            'execucao':{'seed_base':12},
            'retreino_finalistas':{'familias':['random_forest'],
                                 'reutilizar_hiperparametros_legado':True,
                                 'retunar_no_painel_enriquecido':False,
                                 'agregacao_modelos':'mean'}}


def test_09_contract_and_embargo(fake_parquet,tmp_path):
    p,w=fixture_projeto(tmp_path)
    s=W.abrir_splits(p/'data/processed/09_splits_walkforward.parquet')
    assert len(W.janelas(s,'retorno_total',1))==1
    df=W.carregar_painel(p,'retorno_total',1)
    known=W.observacoes_maduras(df,w,1,w.test_start,('train','validation'))
    assert known.week.max()==w.validation_end
    assert (known.week+pd.Timedelta(weeks=1)<=w.test_start).all()
    with pytest.raises(ValueError,match='TEST'):
        W.observacoes_maduras(df,w,1,w.test_start,('test',))
    s.loc[0,'validation_start']=s.loc[0,'train_end']
    s.to_pickle(p/'data/processed/09_splits_walkforward.parquet')
    with pytest.raises(SystemExit,match='sobrepostos'):
        W.abrir_splits(p/'data/processed/09_splits_walkforward.parquet')


def test_28_nao_depende_do_target_test(fake_parquet,tmp_path):
    m=carregar_script('28')
    p1,_=fixture_projeto(tmp_path/'p1',variation=0)
    p2,_=fixture_projeto(tmp_path/'p2',variation=1000)
    a,sa,aa=m.executar(c28(),root=p1,persist=False)
    b,sb,ab=m.executar(c28(),root=p2,persist=False)
    assert len(a)==5 and len(b)==5
    assert sa.iloc[0].selection_source=='VALIDATION'
    assert np.allclose(a.prediction,b.prediction,atol=1e-8)
    assert (aa.loc[aa.split=='TEST','n_train']>0).all()


def test_30_reuso_e_previsao_sem_test_label(fake_parquet,monkeypatch,tmp_path):
    m=carregar_script('30')
    from sklearn.ensemble import RandomForestRegressor
    fake_mod=SimpleNamespace(FAMILIAS_CPU=('random_forest',), FAMILIAS_GPU=(),
                              seed_estudo=lambda *a:10)
    monkeypatch.setattr(L,'carregar_script12',lambda root:fake_mod)
    monkeypatch.setattr(L,'parametros_efetivos',lambda root,row,seed:{'n_estimators':8,'random_state':3})
    monkeypatch.setattr(L,'treinar',lambda root,family,params,Xtr,ytr:
                        RandomForestRegressor(**params).fit(Xtr,ytr))
    p1,_=fixture_projeto(tmp_path/'p1',variation=0)
    p2,_=fixture_projeto(tmp_path/'p2',variation=1000)
    a,_,audit_a=m.executar(c30(),root=p1,persist=False)
    b,_,audit_b=m.executar(c30(),root=p2,persist=False)
    assert len(a)==5
    assert np.allclose(a.prediction,b.prediction)
    assert not np.allclose(a.y_true,b.y_true)
    assert audit_a[0]['n_train']==13
    assert audit_a[0]['n_validation']==7
    assert audit_a[0]['test_start']=='2021-06-04'


def test_30_proibe_selecao_global(fake_parquet,tmp_path):
    m=carregar_script('30')
    p,w=fixture_projeto(tmp_path)
    d=pd.read_csv(p/'outputs/results/doutorado/29_features_selecionadas.csv')
    with pytest.raises(SystemExit,match='por janela'):
        m.features_por_janela(d.drop(columns=['window']),w,'retorno_total',1)


def test_28_bloqueia_sem_ordens_e_30_bloqueia_politica_ambigua():
    a=carregar_script('28');cfg=c28()
    cfg['modelos_temporais']['econometricos']['arima']['ordens_candidatas']=None
    with pytest.raises(SystemExit,match='decisão científica'):
        a.config_validada(cfg)
    b=carregar_script('30');cfg=c30()
    cfg['retreino_finalistas']['retunar_no_painel_enriquecido']=True
    with pytest.raises(SystemExit,match='exatamente uma'):
        b.opcoes(cfg)


def test_30_retuning_exclusivo_validation(fake_parquet,monkeypatch,tmp_path):
    m=carregar_script('30')
    from sklearn.ensemble import RandomForestRegressor
    def espaco(trial,family,seed):
        return {'n_estimators':trial.suggest_categorical('n_estimators',[6,8]),
                'random_state':seed}
    def treinar_12(family,params,Xtr,ytr,Xva,yva,use_es):
        return RandomForestRegressor(**params).fit(Xtr,ytr), -1
    fake_mod=SimpleNamespace(FAMILIAS_CPU=('random_forest',),FAMILIAS_GPU=(),
                             COM_EARLY_STOPPING=(),seed_estudo=lambda *a:17,
                             espaco=espaco,treinar=treinar_12)
    monkeypatch.setattr(L,'carregar_script12',lambda root:fake_mod)
    monkeypatch.setattr(L,'treinar',lambda root,family,params,Xtr,ytr:
                        RandomForestRegressor(**params).fit(Xtr,ytr))
    p1,_=fixture_projeto(tmp_path/'p1',variation=0)
    p2,_=fixture_projeto(tmp_path/'p2',variation=300)
    cfg=c30()
    cfg['retreino_finalistas'].update(
        reutilizar_hiperparametros_legado=False,
        retunar_no_painel_enriquecido=True,n_trials_optuna=2)
    a,_,audit_a=m.executar(cfg,root=p1,persist=False)
    b,_,audit_b=m.executar(cfg,root=p2,persist=False)
    assert np.allclose(a.prediction,b.prediction)
    assert audit_a[0]['hyperparams_source']['origem']=='retuning_validation'
    assert audit_a[0]['hyperparams_source']['validation_mse']==audit_b[0]['hyperparams_source']['validation_mse']


def test_29_exige_datas_e_metadados_validation(fake_parquet,monkeypatch,tmp_path):
    m=carregar_script('29')
    p,w=fixture_projeto(tmp_path)
    (p/'config').mkdir()
    (p/'config/doutorado.yaml').write_text('meta_selecao: {}')
    source=p/'outputs/reports/29_metricas_validacao_meta.csv'
    selected=pd.read_csv(p/'outputs/results/doutorado/29_features_selecionadas.csv')
    selected['split_role']='validation'
    selected.to_csv(source,index=False)
    monkeypatch.setattr(m,'ROOT',p)
    monkeypatch.setattr(m,'CFG',p/'config/doutorado.yaml')
    monkeypatch.setattr(m.C,'manifesto',lambda *a,**k:None)
    cfg={'meta_selecao':{'fonte_desempenho':'validation','usar_test_na_selecao':False,
         'k_shap':2,'minimo_recorrencia':.5,'minimo_estabilidade_jaccard':.5,
         'minimo_ganho_validacao':.1,'regra_combinacao':'conjuncao'}}
    m.main(cfg,0)
    output=pd.read_csv(p/'outputs/results/doutorado/29_features_selecionadas.csv')
    assert len(output)==2 and output.selection_source.eq('VALIDATION').all()
    selected['validation_end']='2030-01-01'
    selected.to_csv(source,index=False)
    with pytest.raises(SystemExit,match='não corresponde'):
        m.main(cfg,0)
