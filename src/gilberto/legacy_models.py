# -*- coding: utf-8 -*-
"""Reuso controlado do construtor de modelos do script 12 legado.

Não duplica espaços de hiperparâmetros. O doutorado carrega o produtor original e
reconstitui o estimador com os parâmetros vencedores gravados pelo 12.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Any, Dict, Optional


def carregar_script12(raiz: Path):
    p = raiz / "scripts" / "12_treinar_modelos_arvores.py"
    if not p.exists():
        raise SystemExit(f"script 12 ausente: {p}")
    spec = importlib.util.spec_from_file_location("glaciano_script12_runtime", p)
    if spec is None or spec.loader is None:
        raise SystemExit("não foi possível carregar o script 12")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def linha_selecao(sel, model: str, target: str, horizon: int, window: str):
    q = sel[(sel.model == model) & (sel.target == target) &
            (sel.horizon.astype(int) == int(horizon)) & (sel.window == window)]
    if len(q) != 1:
        raise SystemExit(
            f"12_selecao_hiperparametros: esperado 1 registro para "
            f"{model}/{target}/h{horizon}/{window}; encontrado {len(q)}"
        )
    return q.iloc[0]


def parametros_efetivos(raiz: Path, row, seed: int) -> Dict[str, Any]:
    """Reconstitui parâmetros efetivos usando exatamente `espaco` e `fixar_n_arvores` do 12."""
    try:
        import optuna
    except ImportError as e:
        raise SystemExit("Optuna é necessário para reconstituir parâmetros do script 12") from e
    mod = carregar_script12(raiz)
    raw = json.loads(row.parametros) if isinstance(row.parametros, str) else dict(row.parametros)
    p = mod.espaco(optuna.trial.FixedTrial(raw), str(row.model), int(seed))
    if str(row.model) in getattr(mod, "COM_EARLY_STOPPING", ()):
        bi = int(row.best_iteration) if getattr(row, "best_iteration", None) == getattr(row, "best_iteration", None) else -1
        p = mod.fixar_n_arvores(str(row.model), p, bi)
    return p


def treinar(raiz: Path, family: str, params: Dict[str, Any], Xtr, ytr,
            Xva=None, yva=None):
    mod = carregar_script12(raiz)
    # Sem early stopping no retreino final: o número de árvores já foi congelado pelo 12.
    model, _ = mod.treinar(family, params, Xtr, ytr, Xva, yva, False)
    return model


def shap_nativo(family: str, model, X, features):
    if family == "xgboost":
        import xgboost as xgb
        v = model.get_booster().predict(xgb.DMatrix(X, feature_names=features), pred_contribs=True)
        return v[:, :-1]
    if family == "lightgbm":
        v = model.predict(X, pred_contrib=True)
        return v[:, :-1]
    if family == "catboost":
        import catboost as cb
        v = model.get_feature_importance(cb.Pool(X), type="ShapValues")
        return v[:, :-1]
    raise SystemExit(f"SHAP nativo não implementado para {family}")
