#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
12_treinar_modelos_arvores.py — Árvores e boosting com tuning orçado.

CONTRATO (ver MANIFESTO_SCRIPTS.md, gerado de src/glaciano/manifesto.py)

  Entradas
    data/processed/10_matriz__h<H>__j<N>.parquet
    outputs/reports/10_features_ativas.csv
    data/processed/09_splits_walkforward.parquet
    config/config.yaml

  Saídas
    models/12_<modelo>__<target>__h<H>__j<N>.pkl
    outputs/predictions/12_pred__<modelo>__<target>__h<H>__j<N>.parquet
    outputs/reports/12_candidatos_tuning.csv
    outputs/reports/12_selecao_hiperparametros.csv
    outputs/reports/12_auditoria_tuning.csv
    outputs/reports/12_classificacao_modelos.csv
    outputs/reports/12_config_execucao.csv
    outputs/reports/12_inputs_remotos_manifest.json
    logs/manifests/12_treinar_modelos_arvores__<run_id>.json

  Consumidores: 13, 14, 15, 17, RM03, RM07, 22

SCRIPT ÚNICO PARA OS DOIS AMBIENTES. Não há versão do Avell1 e versão da Vast: a
família escolhida em `--somente` determina o backend exigido, e o backend errado
derruba a execução em vez de cair para CPU em silêncio.

    Avell1 / CPU   random_forest · extra_trees · hist_gradient_boosting
                   lightgbm (determinístico) · catboost
    Vast / CUDA    xgboost, e só ele

UM ESTUDO = model × target × horizon × window. São 94 por família, 564 no total.
Optuna TPE, n_startup_trials=4, um trial de cada vez. A seed vem de SHA-256 sobre
(seed_base, model, target, horizon, window) — nunca de `hash()`, que não é
estável entre processos.

    TRAIN       ajuste dos candidatos
    VALIDATION  seleção e early stopping, e nada mais
    TEST        previsão final, uma única vez, depois do refit

RETOMADA É REGRA, NÃO EXCEÇÃO. O estado vive num storage SQLite do Optuna; um
estudo com previsão já gravada é pulado, e um estudo parcial continua do primeiro
trial que falta. Trial concluído nunca é repetido.

NÃO EXECUTAR NO MAC — ver NAO_EXECUTAR_PIPELINE_AQUI.txt.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pickle
import platform
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import numpy as np                                          # noqa: E402
import pandas as pd                                         # noqa: E402

from glaciano import config as cfgmod                       # noqa: E402
from glaciano import platform_utils as pu                # noqa: E402

PROCESSED = RAIZ / "data" / "processed"
REPORTS = RAIZ / "outputs" / "reports"
PREDICTIONS = RAIZ / "outputs" / "predictions"
MODELS = RAIZ / "models"
ESTADO = RAIZ / "logs" / "estado_12"

# Número de threads do LightGBM, fixado em main() e gravado no manifesto.
#
# `deterministic=true` do LightGBM garante reprodutibilidade PARA O MESMO NÚMERO
# DE THREADS: mudar a contagem pode mudar o resultado. Rodando em máquinas com
# 8 e com 80 núcleos, deixar isso implícito faria a reprodutibilidade da família
# depender de um parâmetro que ninguém anotou. RandomForest e ExtraTrees não
# precisam disso — foi medido MSE idêntico em máquinas de 8, 12 e 80 núcleos.
THREADS_LIGHTGBM = 0

CHAVE = ["FII", "week", "target", "horizon", "window", "model"]
FAMILIAS_CPU = ("random_forest", "extra_trees", "hist_gradient_boosting",
                "lightgbm", "catboost")
FAMILIAS_GPU = ("xgboost",)
COM_EARLY_STOPPING = ("xgboost", "lightgbm", "catboost")


def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def seed_estudo(base: int, model: str, target: str, horizon: int,
                window: str) -> int:
    """
    Seed determinística por estudo, via SHA-256.

    `hash()` do Python não serve: é randomizado por processo desde a 3.3, então
    a mesma combinação daria seeds diferentes entre execuções e entre máquinas —
    e a retomada deixaria de reproduzir a sequência do TPE.
    """
    s = "%d|%s|%s|%d|%s" % (base, model, target, horizon, window)
    return int(hashlib.sha256(s.encode("utf-8")).hexdigest()[:8], 16)


# ------------------------------------------------------- espaços de busca

def espaco(trial, familia: str, seed: int) -> Dict[str, Any]:
    """Espaço congelado em 04/09/2026. Nenhum hiperparâmetro entra em execução."""
    if familia == "random_forest":
        return dict(
            n_estimators=500, criterion="squared_error", bootstrap=True, n_jobs=-1,
            random_state=seed,
            max_depth=trial.suggest_categorical("max_depth", [6, 10, 16, 24, None]),
            min_samples_leaf=trial.suggest_categorical(
                "min_samples_leaf", [1, 2, 5, 10, 20, 50]),
            max_features=trial.suggest_categorical(
                "max_features", [0.25, 0.50, 0.75, 1.00]),
            max_samples=trial.suggest_categorical("max_samples", [0.60, 0.80, 1.00]))

    if familia == "extra_trees":
        return dict(
            n_estimators=500, criterion="squared_error", bootstrap=False, n_jobs=-1,
            random_state=seed,
            max_depth=trial.suggest_categorical("max_depth", [6, 10, 16, 24, None]),
            min_samples_leaf=trial.suggest_categorical(
                "min_samples_leaf", [1, 2, 5, 10, 20, 50]),
            max_features=trial.suggest_categorical(
                "max_features", [0.25, 0.50, 0.75, 1.00]))

    if familia == "hist_gradient_boosting":
        # early_stopping=False: o interno do sklearn separa uma fração aleatória
        # do TRAIN, o que introduziria uma partição não declarada no desenho.
        return dict(
            random_state=seed, early_stopping=False,
            learning_rate=trial.suggest_float("learning_rate", 0.01, 0.20, log=True),
            max_iter=trial.suggest_categorical("max_iter", [100, 200, 400, 800]),
            max_leaf_nodes=trial.suggest_categorical("max_leaf_nodes", [7, 15, 31, 63]),
            min_samples_leaf=trial.suggest_categorical(
                "min_samples_leaf", [10, 20, 50, 100]),
            l2_regularization=trial.suggest_float(
                "l2_regularization", 1e-6, 100.0, log=True),
            max_features=trial.suggest_categorical("max_features", [0.50, 0.75, 1.00]))

    if familia == "xgboost":
        return dict(
            objective="reg:squarederror", n_estimators=4000,
            early_stopping_rounds=100, tree_method="hist", device="cuda",
            random_state=seed, verbosity=0,
            learning_rate=trial.suggest_float("learning_rate", 0.01, 0.20, log=True),
            max_depth=trial.suggest_int("max_depth", 2, 8),
            min_child_weight=trial.suggest_float(
                "min_child_weight", 1.0, 100.0, log=True),
            subsample=trial.suggest_float("subsample", 0.60, 1.00),
            colsample_bytree=trial.suggest_float("colsample_bytree", 0.40, 1.00),
            reg_alpha=trial.suggest_float("reg_alpha", 1e-8, 10.0, log=True),
            reg_lambda=trial.suggest_float("reg_lambda", 1e-3, 100.0, log=True))

    if familia == "lightgbm":
        num_leaves = trial.suggest_categorical("num_leaves", [15, 31, 63, 127])
        max_depth = trial.suggest_categorical("max_depth", [-1, 4, 6, 8, 12])
        # Profundidade e folhas precisam ser compatíveis: com max_depth>0 a árvore
        # não pode ter mais folhas do que 2**max_depth.
        if max_depth > 0:
            num_leaves = min(num_leaves, 2 ** max_depth)
        return dict(
            objective="regression", n_estimators=4000, bagging_freq=1,
            device_type="cpu", deterministic=True, force_col_wise=True,
            num_threads=THREADS_LIGHTGBM,
            verbose=-1, random_state=seed, num_leaves=num_leaves,
            max_depth=max_depth,
            learning_rate=trial.suggest_float("learning_rate", 0.01, 0.20, log=True),
            min_child_samples=trial.suggest_categorical(
                "min_child_samples", [10, 20, 50, 100, 200]),
            feature_fraction=trial.suggest_float("feature_fraction", 0.50, 1.00),
            bagging_fraction=trial.suggest_float("bagging_fraction", 0.60, 1.00),
            reg_alpha=trial.suggest_float("reg_alpha", 1e-8, 10.0, log=True),
            reg_lambda=trial.suggest_float("reg_lambda", 1e-3, 100.0, log=True))

    if familia == "catboost":
        return dict(
            loss_function="RMSE", iterations=4000, early_stopping_rounds=100,
            bootstrap_type="Bayesian", task_type="CPU", verbose=0,
            random_seed=seed,
            learning_rate=trial.suggest_float("learning_rate", 0.01, 0.20, log=True),
            depth=trial.suggest_int("depth", 4, 10),
            l2_leaf_reg=trial.suggest_float("l2_leaf_reg", 0.1, 100.0, log=True),
            random_strength=trial.suggest_float(
                "random_strength", 1e-3, 10.0, log=True),
            bagging_temperature=trial.suggest_float("bagging_temperature", 0.0, 5.0))

    raise SystemExit("família desconhecida: " + familia)


class _Sonda:
    """
    Percorre `espaco` registrando os limites de cada hiperparâmetro.

    Existe para que a frequência de seleção em extremo de grade seja apurada a
    partir do MESMO código que define o espaço. Uma segunda cópia dos limites
    aqui divergiria da primeira na primeira alteração — e a auditoria passaria a
    medir um espaço que não foi o executado.
    """

    def __init__(self):
        self.limites: Dict[str, Tuple[Any, Any]] = {}

    def suggest_categorical(self, nome, escolhas):
        self.limites[nome] = (escolhas[0], escolhas[-1])
        return escolhas[0]

    def suggest_float(self, nome, low, high, **kw):
        self.limites[nome] = (low, high)
        return low

    def suggest_int(self, nome, low, high, **kw):
        self.limites[nome] = (low, high)
        return low


def frequencia_extremos(familia: str, sel: pd.DataFrame) -> Dict[str, Any]:
    """
    Conta quantos vencedores caíram no limite inferior e no superior da grade.

    É DIAGNÓSTICO, não gatilho: ampliar espaço de busca por causa desta contagem
    seria mudar o experimento em resposta ao resultado. A decisão é de auditoria,
    depois das 94 janelas da família.
    """
    sonda = _Sonda()
    espaco(sonda, familia, 0)
    freq: Dict[str, Any] = {}
    for nome, (lo, hi) in sonda.limites.items():
        inf = sup = n = 0
        for js in sel["parametros"]:
            p = json.loads(js)
            if nome not in p:          # max_depth=None é valor legítimo, não ausência
                continue
            n += 1
            inf += int(p[nome] == lo)
            sup += int(p[nome] == hi)
        freq[nome] = {"n": n, "limite_inferior": inf,
                      "limite_superior": sup, "grade": [lo, hi]}
    return freq


# --------------------------------------------------------------- ajuste

def treinar(familia: str, par: Dict[str, Any], Xtr, ytr, Xva, yva,
            usar_es: bool) -> Tuple[Any, int]:
    """Ajusta no TRAIN. O early stopping, quando há, olha só a VALIDATION."""
    from sklearn.ensemble import (RandomForestRegressor, ExtraTreesRegressor,
                                  HistGradientBoostingRegressor)
    if familia == "random_forest":
        return RandomForestRegressor(**par).fit(Xtr, ytr), -1
    if familia == "extra_trees":
        return ExtraTreesRegressor(**par).fit(Xtr, ytr), -1
    if familia == "hist_gradient_boosting":
        return HistGradientBoostingRegressor(**par).fit(Xtr, ytr), -1
    if familia == "xgboost":
        import xgboost as xgb
        p = dict(par)
        if not usar_es:
            p.pop("early_stopping_rounds", None)
        m = xgb.XGBRegressor(**p)
        m.fit(Xtr, ytr, eval_set=[(Xva, yva)], verbose=False) if usar_es \
            else m.fit(Xtr, ytr, verbose=False)
        return m, int(getattr(m, "best_iteration", -1) or 0)
    if familia == "lightgbm":
        import lightgbm as lgb
        m = lgb.LGBMRegressor(**par)
        if usar_es:
            # eval_X/eval_y: o eval_set está deprecado no 4.7.0 e emitiria um aviso
            # por trial — 1.504 deles só no LightGBM.
            m.fit(Xtr, ytr, eval_X=Xva, eval_y=yva, eval_metric="l2",
                  callbacks=[lgb.early_stopping(100, verbose=False)])
            return m, int(m.best_iteration_ or 0)
        m.fit(Xtr, ytr)
        return m, -1
    if familia == "catboost":
        import catboost as cb
        p = dict(par)
        if not usar_es:
            p.pop("early_stopping_rounds", None)
        m = cb.CatBoostRegressor(**p)
        m.fit(Xtr, ytr, eval_set=(Xva, yva)) if usar_es else m.fit(Xtr, ytr)
        return m, int(m.get_best_iteration() or 0) if usar_es else -1
    raise SystemExit("família desconhecida: " + familia)


def fixar_n_arvores(familia: str, par: Dict[str, Any], best_it: int) -> Dict[str, Any]:
    """
    No refit não há early stopping: fixa-se o número de árvores do modelo validado.

    AS TRÊS BIBLIOTECAS NÃO INDEXAM IGUAL, medido em 08/09/2026 comparando o
    atributo com o número de árvores realmente guardadas no booster:

        XGBoost   best_iteration = 40  -> índice 0-based, o modelo tem 41
        CatBoost  get_best_iteration() = 61, tree_count_ = 62 -> 0-based
        LightGBM  best_iteration_ = 44, booster com 44 árvores -> JÁ É CONTAGEM

    Somar 1 no LightGBM daria uma árvore a mais do que o modelo que a VALIDATION
    selecionou — o refit deixaria de reproduzir a configuração escolhida. A regra
    congelada é `n_estimators = best_iteration + 1` no sentido de "o modelo
    validado inteiro"; para o LightGBM isso é o próprio atributo.
    """
    p = dict(par)
    n = max(int(best_it) + (0 if familia == "lightgbm" else 1), 1)
    if familia == "xgboost":
        p["n_estimators"] = n; p.pop("early_stopping_rounds", None)
    elif familia == "lightgbm":
        p["n_estimators"] = n
    elif familia == "catboost":
        p["iterations"] = n; p.pop("early_stopping_rounds", None)
    return p


def verificar_semantica_lightgbm() -> Dict[str, int]:
    """
    Trava executada ANTES do primeiro trial da família LightGBM.

    O INCIDENTE 12-I02 foi de semântica de API, não de lógica: `best_iteration_`
    do LightGBM já é a QUANTIDADE de boosting rounds — o early stopping grava
    `best_iteration = earlyStopException.best_iteration + 1` —, enquanto XGBoost e
    CatBoost expõem um índice 0-based. Somar 1 aqui entregaria um refit com uma
    árvore a mais do que o modelo que a VALIDATION escolheu.

    Confiar no código corrigido não basta: uma atualização de biblioteca pode
    mudar a convenção outra vez, e o erro é silencioso — nada falha, o modelo só
    deixa de ser o modelo selecionado. Então mede-se a identidade na própria
    execução e derruba-se tudo ANTES de qualquer previsão de TEST.
    """
    import lightgbm as lgb
    rng = np.random.default_rng(20260908)
    X = rng.normal(size=(800, 6)); y = X[:, 0] * 0.5 + rng.normal(size=800) * 0.5
    Xv = rng.normal(size=(300, 6)); yv = Xv[:, 0] * 0.5 + rng.normal(size=300) * 0.5
    m = lgb.LGBMRegressor(n_estimators=4000, learning_rate=0.05, verbose=-1,
                          device_type="cpu", deterministic=True, force_col_wise=True)
    m.fit(X, y, eval_X=Xv, eval_y=yv, eval_metric="l2",
          callbacks=[lgb.early_stopping(50, verbose=False)])
    B = int(m.best_iteration_)
    arvores = int(m.booster_.num_trees())
    refit = int(fixar_n_arvores("lightgbm", {"n_estimators": 4000}, B)["n_estimators"])
    if not (B == arvores == refit):
        raise SystemExit(
            "SEMÂNTICA DO LIGHTGBM MUDOU — best_iteration_=%d, árvores no "
            "booster=%d, n_estimators do refit=%d. Os três precisam ser iguais. "
            "Execução derrubada antes de qualquer previsão de TEST (12-I02)."
            % (B, arvores, refit))
    print("  trava LightGBM ok · best_iteration_=%d = árvores=%d = refit=%d"
          % (B, arvores, refit))
    return {"best_iteration_": B, "num_trees": arvores, "n_estimators_refit": refit}


# ----------------------------------------------------------- verificações

def exigir_backend(familias: List[str]) -> Dict[str, Any]:
    """
    Backend errado derruba a execução. Não há fallback.

    Misturar xgboost com as famílias de CPU numa mesma invocação é recusado: são
    ambientes diferentes, e deixar passar abriria a porta para o xgboost rodar em
    CPU sem que ninguém percebesse.
    """
    tem_gpu = [f for f in familias if f in FAMILIAS_GPU]
    tem_cpu = [f for f in familias if f in FAMILIAS_CPU]
    if tem_gpu and tem_cpu:
        raise SystemExit(
            "xgboost e famílias de CPU na mesma execução: {} + {}. O xgboost roda "
            "na Vast em CUDA e as demais no Avell1 em CPU — invoque separado."
            .format(tem_gpu, tem_cpu))
    info = {"host": platform.node(), "python": platform.python_version()}
    if tem_gpu:
        import xgboost as xgb
        if xgb.__version__ != "3.4.1":
            raise SystemExit("xgboost %s != 3.4.1 congelado." % xgb.__version__)
        if not xgb.build_info().get("USE_CUDA"):
            raise SystemExit("xgboost sem USE_CUDA. Sem fallback para CPU.")
        try:
            X = np.random.rand(64, 4).astype("float32")
            xgb.XGBRegressor(n_estimators=2, tree_method="hist", device="cuda",
                             verbosity=0).fit(X, np.random.rand(64))
        except Exception as e:
            raise SystemExit("CUDA nao funcional: %s. Sem fallback." % str(e)[:200])
        try:
            info["gpu"] = subprocess.check_output(
                ["nvidia-smi", "--query-gpu=name,memory.total,driver_version,"
                 "compute_cap", "--format=csv,noheader"], text=True).strip()
        except Exception:
            info["gpu"] = None
        info["backend"] = "cuda"
        print("  backend CUDA aprovado · %s" % info.get("gpu"))
    else:
        info["backend"] = "cpu"
        print("  backend CPU · host %s" % info["host"])
    return info


class Tranca:
    """
    Impede que dois processos trabalhem o mesmo storage ao mesmo tempo.

    Sem isto, um processo esquecido vivo mais uma retomada produzem uma corrida:
    os dois leem o mesmo número de trials concluídos, os dois completam o
    orçamento e o estudo termina com MAIS trials do que o protocolo congelou —
    exatamente o que aconteceu no teste de retomada de 08/09/2026, com 18 trials
    num orçamento de 16. O risco é concreto na execução longa: instância remota
    reiniciada, processo antigo ainda respirando.
    """

    def __init__(self, caminho: Path):
        self.caminho = caminho

    def __enter__(self):
        if self.caminho.exists():
            dono = self.caminho.read_text(encoding="utf-8").strip()
            pid = int(dono.split("pid=")[1].split()[0]) if "pid=" in dono else -1
            vivo = pu.pid_exists(pid)
            if vivo:
                raise SystemExit(
                    "já há execução ativa sobre este storage — %s. Duas execuções "
                    "simultâneas estouram o orçamento de trials do estudo." % dono)
            print("  trava órfã de processo morto removida (%s)" % dono)
        self.caminho.write_text(
            "pid=%d host=%s inicio=%s" % (os.getpid(), platform.node(),
                                          datetime.now(timezone.utc).isoformat()),
            encoding="utf-8")
        return self

    def __exit__(self, *exc):
        self.caminho.unlink(missing_ok=True)
        return False


def sincronizar(destino: str, ambiente: Dict[str, Any]) -> bool:
    """
    Espelha o estado científico para fora da máquina que o produziu.

    A instância da Vast é descartável e o checkpoint não pode viver só dentro
    dela: o que sai é o storage do Optuna, as previsões, os CSVs de auditoria e
    os modelos. Falha de sincronização é avisada, não fatal — derrubar um estudo
    concluído por causa de uma queda de rede seria pior do que ficar um ciclo sem
    espelho, e o próximo estudo tenta de novo.

    O destino SEMPRE ganha um subdiretório por host e backend. Sem isso, apontar
    o destino para a árvore de um projeto faria o rsync escrever o CSV de
    candidatos desta máquina por cima do CSV da outra — e o de lá tem as famílias
    que esta não rodou. O prefixo torna a sobreposição impossível por construção,
    e não por disciplina de quem escreve a linha de comando.
    """
    base = "%s/12_checkpoint__%s__%s" % (destino.rstrip("/"), ambiente["backend"],
                                         ambiente["host"])
    ok = True
    for o in (ESTADO, PREDICTIONS, MODELS, REPORTS):
        r = subprocess.run(
            ["rsync", "-a", "--partial", "--inplace", str(o) + "/",
             "%s/%s/" % (base, o.name)],
            capture_output=True, text=True, timeout=1800)
        if r.returncode != 0:
            ok = False
            print("    AVISO sync %s: %s" % (o.name, r.stderr.strip()[:160]))
    return ok


def idade_heartbeat(caminho: Path) -> float:
    """Minutos desde o último toque do coletor externo; infinito se nunca houve."""
    if not caminho.exists():
        return float("inf")
    return (time.time() - caminho.stat().st_mtime) / 60.0


def checar_orcamento(feitos: int, restantes: int, tempos: List[float],
                     custo_hora: float, saldo: float) -> Tuple[bool, Dict[str, Any]]:
    """
    Recalcula a projeção com tempo real e decide se há folga para continuar.

    A regra congelada é margem de 30%: só segue se o saldo cobrir o custo restante
    com folga. Sem folga, para-se ENTRE estudos — nunca no meio de um trial, que é
    interromper o experimento por motivo financeiro, e nunca recarregando sozinho.
    """
    t_medio = float(np.mean(tempos)) if tempos else 0.0
    horas = restantes * t_medio / 3600.0
    custo = horas * custo_hora
    folga = saldo >= custo * 1.30
    diag = {"estudos_concluidos": feitos, "estudos_restantes": restantes,
            "tempo_medio_estudo_s": round(t_medio, 1),
            "horas_projetadas": round(horas, 3),
            "custo_projetado_usd": round(custo, 4),
            "custo_com_margem_30_usd": round(custo * 1.30, 4),
            "saldo_usd": round(saldo, 4), "prossegue": bool(folga)}
    print("  ORÇAMENTO · %d feitos · %d restantes · %.1f s/estudo · %.2f h · "
          "US$ %.4f (+30%% = US$ %.4f) · saldo US$ %.4f · %s"
          % (feitos, restantes, t_medio, horas, custo, custo * 1.30, saldo,
             "PROSSEGUE" if folga else "PARA"))
    return folga, diag


def conferir_insumos() -> int:
    """Nenhum estudo começa sobre insumo que divergiu do congelamento."""
    p = REPORTS / "12_inputs_remotos_manifest.json"
    if not p.exists():
        return -1
    man = json.load(open(p, encoding="utf-8"))
    div = 0
    for a in man["arquivos"]:
        f = RAIZ / a["arquivo"]
        if not f.exists() or sha256(f) != a["sha256"]:
            div += 1
            print("    DIVERGE: %s" % a["arquivo"])
    print("  insumos conferidos: %d · divergentes: %d" % (len(man["arquivos"]), div))
    if div:
        raise SystemExit("insumo divergente do manifesto. Nada é executado.")
    return len(man["arquivos"])


# ------------------------------------------------------------------ execução

def main() -> int:
    ap = argparse.ArgumentParser(description="Treina as famílias de árvores.")
    ap.add_argument("--somente", default="", help="famílias, separadas por vírgula")
    ap.add_argument("--force", action="store_true", help="refaz estudo já concluído")
    ap.add_argument("--limite-estudos", type=int, default=0,
                    help="para depois de N estudos; 0 = sem limite")
    ap.add_argument("--sufixo-teste", default="",
                    help="marca artefatos como teste operacional, fora da execução "
                         "científica")
    ap.add_argument("--sync-destino", default="",
                    help="destino rsync do checkpoint (usuario@host:/caminho)")
    ap.add_argument("--sync-cada", type=int, default=1,
                    help="sincroniza a cada N estudos concluídos")
    ap.add_argument("--heartbeat-max-min", type=float, default=0.0,
                    help="idade máxima, em minutos, do sinal deixado por um coletor "
                         "EXTERNO que puxa o checkpoint; acima disso a execução para "
                         "entre estudos. Alternativa a --sync-destino quando a máquina "
                         "não alcança o destino pela rede")
    ap.add_argument("--custo-hora", type=float, default=0.0,
                    help="US$/h da instância; obrigatório no backend CUDA")
    ap.add_argument("--saldo-usd", type=float, default=0.0,
                    help="saldo disponível; obrigatório no backend CUDA")
    ap.add_argument("--gpu-local", action="store_true",
                    help="executa o backend CUDA em GPU local persistente; desativa "
                         "somente as travas de custo/checkpoint próprias de instância "
                         "remota paga, sem permitir fallback para CPU")
    ap.add_argument("--recalcular-cada", type=int, default=10,
                    help="recalcula a projeção de custo a cada N estudos")
    ap.add_argument("--threads", type=int, default=0,
                    help="threads do LightGBM; 0 usa todos os núcleos. Fica gravado "
                         "e é conferido em toda retomada, porque deterministic=true "
                         "vale por contagem de threads")
    args = ap.parse_args()

    import optuna
    optuna.logging.set_verbosity(optuna.logging.WARNING)

    global THREADS_LIGHTGBM
    THREADS_LIGHTGBM = args.threads or (os.cpu_count() or 1)

    t0 = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    cfg = cfgmod.carregar(RAIZ / "config" / "config.yaml")
    pt = cfgmod.exigir(cfg, "modelos.protocolo_tuning")
    if pt["metodo"] != "optuna_tpe":
        raise SystemExit("protocolo_tuning.metodo != optuna_tpe")
    orcamento = pt["orcamento_trials"]
    seed_base = int(pt["seed_base"])
    n_startup = int(pt["n_startup_trials"])
    max_falhos = int(pt["max_trials_falhos_por_estudo"])
    primario = cfgmod.exigir(cfg, "targets.primario")
    alvos = [primario] + list(cfgmod.exigir(cfg, "targets.secundarios"))

    familias = [f.strip() for f in args.somente.split(",") if f.strip()] or \
        list(orcamento.keys())
    desconhecidas = [f for f in familias if f not in orcamento]
    if desconhecidas:
        raise SystemExit("família fora do orçamento congelado: %s" % desconhecidas)

    marca = ("__" + args.sufixo_teste) if args.sufixo_teste else ""
    for d in (PREDICTIONS, MODELS, REPORTS, ESTADO):
        d.mkdir(parents=True, exist_ok=True)

    print("12 · famílias: %s" % ", ".join(familias))
    ambiente = exigir_backend(familias)
    if args.gpu_local and ambiente["backend"] != "cuda":
        raise SystemExit("--gpu-local só é válido para a família xgboost/CUDA.")
    if args.gpu_local:
        print("  modo GPU LOCAL: CUDA continua obrigatória; custo/sync remoto não se aplicam")
    batida = ESTADO / "12_pull_heartbeat.json"
    if ambiente["backend"] == "cuda" and not args.sufixo_teste and not args.gpu_local:
        # Serviço pago e instância descartável: sem espelho fora da máquina e sem
        # saldo declarado, a execução não começa. O espelho pode ser um envio
        # daqui (--sync-destino) ou uma coleta externa que deixa sinal de vida
        # (--heartbeat-max-min) — o que importa é que o estado exista fora.
        faltando = [n for n, v in (("--custo-hora", args.custo_hora),
                                   ("--saldo-usd", args.saldo_usd)) if not v]
        if not args.sync_destino and not args.heartbeat_max_min:
            faltando.append("--sync-destino ou --heartbeat-max-min")
        if faltando:
            raise SystemExit(
                "backend CUDA exige %s: checkpoint fora da instância e trava de "
                "orçamento não são opcionais em serviço pago." % ", ".join(faltando))
        if args.heartbeat_max_min:
            idade = idade_heartbeat(batida)
            if idade > args.heartbeat_max_min:
                raise SystemExit(
                    "coletor externo sem sinal há %s min (limite %.0f). Suba o "
                    "coletor antes de iniciar trabalho pago cujo estado só existiria "
                    "dentro de uma instância descartável."
                    % ("nunca" if idade == float("inf") else "%.1f" % idade,
                       args.heartbeat_max_min))
            print("  coletor externo vivo · último sinal há %.1f min" % idade)
    conferir_insumos()

    ativas_tab = pd.read_csv(REPORTS / "10_features_ativas.csv")
    mats = sorted(PROCESSED.glob("10_matriz__h*__j*.parquet"))
    combos = [(int(re.search(r"h(\d+)__", m.name).group(1)),
               re.search(r"__(j\d+)\.", m.name).group(1), m) for m in mats]
    total_estudos = len(familias) * len(combos) * len(alvos)
    print("  estudos previstos: %d (%d matrizes × %d alvos × %d famílias)"
          % (total_estudos, len(combos), len(alvos), len(familias)))

    cand_csv = REPORTS / ("12_candidatos_tuning%s.csv" % marca)
    sel_csv = REPORTS / ("12_selecao_hiperparametros%s.csv" % marca)
    aud_csv = REPORTS / ("12_auditoria_tuning%s.csv" % marca)
    cfg_csv = REPORTS / ("12_config_execucao%s.csv" % marca)

    ESTUDO = ["model", "target", "horizon", "window"]

    def anexar(caminho: Path, linhas: List[Dict[str, Any]]):
        """
        Regrava as linhas do estudo em vez de acrescentar às cegas.

        Um estudo reexecutado — por `--force` ou por retomada — deixaria duas
        cópias de si mesmo no CSV, e a contagem de trials da auditoria passaria a
        somar o dobro. Reescrever a chave do estudo mantém o arquivo verdadeiro
        sob reexecução.
        """
        if not linhas:
            return
        novo = pd.DataFrame(linhas)
        if caminho.exists():
            velho = pd.read_csv(caminho)
            if all(c in velho.columns for c in ESTUDO):
                chave = set(map(tuple, novo[ESTUDO].drop_duplicates().values))
                manter = ~velho[ESTUDO].apply(lambda r: tuple(r) in chave, axis=1)
                novo = pd.concat([velho[manter], novo], ignore_index=True)
        novo.to_csv(caminho, index=False, encoding="utf-8")

    feitos = interrompidos = n_sync = 0
    parada = ""
    tempos: List[float] = []
    orcamentos: List[Dict[str, Any]] = []
    tranca = Tranca(ESTADO / ("12_execucao%s.lock" % marca))
    tranca.__enter__()
    travas: Dict[str, Any] = {}
    for familia in familias:
        n_trials = int(orcamento[familia])
        usar_es = familia in COM_EARLY_STOPPING
        if familia == "lightgbm":
            # A contagem de threads passa a ser parâmetro do ambiente congelado:
            # gravada na primeira execução da família e conferida em toda retomada.
            # Retomar num host com outra contagem produziria uma família montada
            # com duas configurações de determinismo, sem que nada acusasse.
            marca_thr = ESTADO / ("12_threads_lightgbm%s.json" % marca)
            if marca_thr.exists():
                antes = json.load(open(marca_thr, encoding="utf-8"))
                if int(antes["num_threads"]) != THREADS_LIGHTGBM:
                    raise SystemExit(
                        "LightGBM já iniciado com num_threads=%d (host %s) e agora "
                        "seriam %d. `deterministic=true` vale por contagem de "
                        "threads; use --threads %d ou recomece a família."
                        % (antes["num_threads"], antes["host"], THREADS_LIGHTGBM,
                           antes["num_threads"]))
            else:
                marca_thr.write_text(json.dumps(
                    {"num_threads": THREADS_LIGHTGBM, "host": ambiente["host"],
                     "quando": datetime.now(timezone.utc).isoformat()}), encoding="utf-8")
            travas["lightgbm"] = verificar_semantica_lightgbm()
            travas["lightgbm"]["num_threads"] = THREADS_LIGHTGBM
        for h, w, arq in combos:
            mat = None
            for alvo in alvos:
                rel_pred = ("outputs/predictions/12_pred__%s__%s__h%d__%s%s.parquet"
                            % (familia, alvo, h, w, marca))
                if (RAIZ / rel_pred).exists() and not args.force:
                    feitos += 1
                    continue
                if mat is None:
                    mat = pd.read_parquet(arq)
                    ativas = ativas_tab.loc[
                        (ativas_tab["horizon"] == h) & (ativas_tab["window"] == w) &
                        (ativas_tab["feature_ativa"] == 1), "feature"].tolist()
                    ativas = [c for c in ativas if c in mat.columns]
                ec = alvo + "_elegivel"
                tr = mat[(mat.split_role == "train") & (mat[ec] == 1)].dropna(subset=[alvo])
                va = mat[(mat.split_role == "validation") & (mat[ec] == 1)].dropna(subset=[alvo])
                te = mat[(mat.split_role == "test") & (mat[ec] == 1)].dropna(subset=[alvo])
                if tr.empty or va.empty or te.empty or not ativas:
                    continue

                Xtr = tr[ativas].to_numpy("float32"); ytr = tr[alvo].to_numpy("float64")
                Xva = va[ativas].to_numpy("float32"); yva = va[alvo].to_numpy("float64")
                Xte = te[ativas].to_numpy("float32")

                seed = seed_estudo(seed_base, familia, alvo, h, w)
                nome = "12__%s__%s__h%d__%s%s" % (familia, alvo, h, w, marca)
                storage = "sqlite:///%s" % (ESTADO / ("12_optuna%s.db" % marca))
                study = optuna.create_study(
                    direction="minimize", study_name=nome, storage=storage,
                    load_if_exists=True,
                    sampler=optuna.samplers.TPESampler(
                        seed=seed, n_startup_trials=n_startup))

                falhos = {"n": 0}

                def objetivo(trial):
                    par = espaco(trial, familia, seed)
                    t1 = time.time()
                    try:
                        m, bi = treinar(familia, par, Xtr, ytr, Xva, yva, usar_es)
                        mse = float(np.mean((m.predict(Xva) - yva) ** 2))
                    except Exception as e:
                        falhos["n"] += 1
                        trial.set_user_attr("motivo_falha", str(e)[:200])
                        trial.set_user_attr("tempo_fit", round(time.time() - t1, 2))
                        if falhos["n"] >= max_falhos:
                            raise optuna.exceptions.OptunaError(
                                "%d trials falhos por causa operacional em %s"
                                % (falhos["n"], nome))
                        raise
                    trial.set_user_attr("best_iteration", bi)
                    trial.set_user_attr("n_iter", bi + 1 if bi >= 0 else int(
                        par.get("n_estimators") or par.get("max_iter") or
                        par.get("iterations") or -1))
                    trial.set_user_attr("tempo_fit", round(time.time() - t1, 2))
                    trial.set_user_attr("n_features_ativas", len(ativas))
                    return mse

                ja = len([t for t in study.trials
                          if t.state.name in ("COMPLETE", "FAIL", "PRUNED")])
                t_est = time.time()
                # UM TRIAL POR VEZ, COM SAMPLER RESSEMEADO POR ÍNDICE DE TRIAL.
                #
                # Com um único sampler semeado por estudo, o trial k depende do
                # estado do RNG acumulado no processo: retomar no meio reinicia
                # esse estado e a sequência diverge da de um estudo nunca
                # interrompido — medido em 08/09/2026, os 2 primeiros trials
                # coincidiam e o resto não. A reprodutibilidade passaria a
                # depender de ONDE a execução caiu, o que nenhum parâmetro
                # congelado registra. Semeando por (estudo, k), a sugestão do
                # trial k depende só do histórico já gravado e de k, ambos
                # idênticos com ou sem interrupção.
                interrompeu = False
                for k in range(ja, n_trials):
                    study.sampler = optuna.samplers.TPESampler(
                        seed=int(hashlib.sha256(
                            ("%d|%d" % (seed, k)).encode()).hexdigest()[:8], 16),
                        n_startup_trials=n_startup)
                    try:
                        study.optimize(objetivo, n_trials=1, n_jobs=1,
                                       catch=(Exception,))
                    except optuna.exceptions.OptunaError as e:
                        interrompidos += 1
                        interrompeu = True
                        print("  INTERROMPIDO %s: %s" % (nome, e))
                        break
                if interrompeu:
                    continue

                processados = [t for t in study.trials
                               if t.state.name in ("COMPLETE", "FAIL", "PRUNED")]
                if len(processados) > n_trials:
                    raise SystemExit(
                        "%s tem %d trials processados para um orçamento de %d. O "
                        "orçamento é congelado; excedente indica execução concorrente "
                        "sobre o mesmo storage." % (nome, len(processados), n_trials))
                completos = [t for t in study.trials if t.state.name == "COMPLETE"]
                if not completos:
                    interrompidos += 1
                    print("  SEM VENCEDOR %s — nenhum trial completo" % nome)
                    continue

                anexar(cand_csv, [{
                    "model": familia, "target": alvo, "horizon": h, "window": w,
                    "trial": t.number, "seed": seed,
                    "parametros": json.dumps(t.params, sort_keys=True),
                    "validation_mse": t.value,
                    "best_iteration": t.user_attrs.get("best_iteration"),
                    "n_iter": t.user_attrs.get("n_iter"),
                    "tempo_fit": t.user_attrs.get("tempo_fit"),
                    "backend": ambiente["backend"], "status_trial": t.state.name,
                    "motivo_falha": t.user_attrs.get("motivo_falha", "")}
                    for t in study.trials])

                melhor = study.best_trial
                # `x or -1` transformaria um best_iteration legítimo de 0 em -1,
                # porque 0 é falso em Python — e 0 é o valor MAIS comum aqui,
                # 204 dos 608 primeiros trials do XGBoost. O refit não muda
                # (max(0,1) = 0+1 = 1 árvore), mas o registro de auditoria ficaria
                # errado justamente na coluna que a família será avaliada.
                _bi = melhor.user_attrs.get("best_iteration")
                bi = -1 if _bi is None else int(_bi)
                par = espaco(optuna.trial.FixedTrial(melhor.params), familia, seed)
                if usar_es:
                    par = fixar_n_arvores(familia, par, bi)
                Xfull = np.vstack([Xtr, Xva])
                yfull = np.concatenate([ytr, yva])
                mfinal, _ = treinar(familia, par, Xfull, yfull, Xva, yva, False)
                yhat = mfinal.predict(Xte)

                pred = pd.DataFrame({
                    "FII": te["FII"].values, "week": te["week"].values,
                    "target": alvo, "horizon": h, "window": w, "model": familia,
                    "scenario": "R1-M", "split_role": "test",
                    "y_true": te[alvo].to_numpy("float64"), "y_pred": yhat,
                    "n_features_ativas": len(ativas), "seed": seed})
                if pred.duplicated(CHAVE).any():
                    raise SystemExit("chave duplicada em %s" % nome)
                if (pred["split_role"] != "test").any():
                    raise SystemExit("previsão fora do TEST em %s" % nome)
                pred.to_parquet(RAIZ / rel_pred, index=False)
                (MODELS / ("12_%s__%s__h%d__%s%s.pkl" % (familia, alvo, h, w, marca))
                 ).write_bytes(pickle.dumps(mfinal))

                dt = time.time() - t_est
                tempos.append(dt)
                anexar(sel_csv, [{
                    "model": familia, "target": alvo, "horizon": h, "window": w,
                    "seed": seed, "trial_vencedor": melhor.number,
                    "parametros": json.dumps(melhor.params, sort_keys=True),
                    "validation_mse": melhor.value, "best_iteration": bi,
                    "n_trials_previstos": n_trials,
                    "n_trials_completos": len(completos),
                    "n_trials_falhos": len(study.trials) - len(completos),
                    "backend": ambiente["backend"], "tempo_estudo_s": round(dt, 1)}])
                anexar(aud_csv, [{
                    "model": familia, "target": alvo, "horizon": h, "window": w,
                    "n_obs_treino": len(tr), "n_obs_validacao": len(va),
                    "n_obs_teste": len(te), "n_features_ativas": len(ativas),
                    "n_previsoes": len(pred), "n_fundos": pred["FII"].nunique(),
                    "estudo_completo": 1, "backend": ambiente["backend"]}])
                anexar(cfg_csv, [{
                    "model": familia, "target": alvo, "horizon": h, "window": w,
                    "seed": seed, "scenario": "R1-M",
                    "hiperparametros_efetivos": json.dumps(
                        {k: (str(v) if not isinstance(v, (int, float, str, bool, type(None)))
                             else v) for k, v in par.items()}, sort_keys=True),
                    "n_features_ativas": len(ativas),
                    "features_ativas": "|".join(ativas)[:32000],
                    "backend": ambiente["backend"], "host": ambiente["host"],
                    "run_id": run_id}])

                feitos += 1
                print("  %-22s %-14s h=%-3d %s  %2d trials · mse %.6f · %.1fs"
                      % (familia, alvo, h, w, len(completos), melhor.value, dt))

                if args.sync_destino and feitos % max(args.sync_cada, 1) == 0:
                    n_sync += 1
                    sincronizar(args.sync_destino, ambiente)

                if args.heartbeat_max_min:
                    idade = idade_heartbeat(batida)
                    if idade > args.heartbeat_max_min:
                        parada = ("coletor externo sem sinal há %.1f min (limite "
                                  "%.0f)" % (idade, args.heartbeat_max_min))
                        print("\n  PARADA ENTRE ESTUDOS · %s" % parada)
                        print("  o estado deste estudo já está no disco local; "
                              "restabeleça a coleta e retome.")
                        familias = []
                        break

                if (not args.gpu_local) and args.custo_hora and args.saldo_usd and \
                        feitos % max(args.recalcular_cada, 1) == 0:
                    folga, diag = checar_orcamento(
                        feitos, total_estudos - feitos - interrompidos, tempos,
                        args.custo_hora, args.saldo_usd)
                    orcamentos.append(diag)
                    if not folga:
                        parada = ("saldo insuficiente para o restante com margem de "
                                  "30%: faltam US$ %.4f"
                                  % (diag["custo_com_margem_30_usd"] - args.saldo_usd))
                        print("\n  PARADA ENTRE ESTUDOS · %s" % parada)
                        print("  checkpoints preservados. Nenhuma recarga automática.")
                        familias = []
                        break

                if args.limite_estudos and feitos >= args.limite_estudos:
                    parada = ("limite operacional de %d estudos atingido"
                              % args.limite_estudos)
                    print("\n  %s — parando entre estudos." % parada)
                    familias = []
                    break
            if not familias:
                break
        if not familias:
            break

    tranca.__exit__()

    if args.sync_destino:
        n_sync += 1
        sincronizar(args.sync_destino, ambiente)

    # ------------------------------------------------------ relatório final
    familias_exec = [f.strip() for f in args.somente.split(",") if f.strip()] or \
        list(orcamento.keys())
    classificacao = cfgmod.exigir(cfg, "modelos.classificacao")["padrao"]
    cls_csv = REPORTS / ("12_classificacao_modelos%s.csv" % marca)
    linhas_cls = []
    if cls_csv.exists():
        linhas_cls = [r for r in pd.read_csv(cls_csv).to_dict("records")
                      if r["model"] not in familias_exec]
    for f in familias_exec:
        linhas_cls.append(dict(model=f, **classificacao))
    pd.DataFrame(linhas_cls).to_csv(cls_csv, index=False, encoding="utf-8")

    resumo: Dict[str, Any] = {}
    if sel_csv.exists():
        sel = pd.read_csv(sel_csv)
        cand = pd.read_csv(cand_csv) if cand_csv.exists() else pd.DataFrame()
        for f in familias_exec:
            sf = sel[sel["model"] == f]
            cf = cand[cand["model"] == f] if len(cand) else cand
            if sf.empty:
                continue
            bi = sf["best_iteration"].dropna()
            resumo[f] = {
                "estudos_completos": int(len(sf)),
                "estudos_previstos": len(combos) * len(alvos),
                "trials_previstos": int(orcamento[f]) * len(sf),
                "trials_completos": int((cf["status_trial"] == "COMPLETE").sum())
                if len(cf) else 0,
                "trials_falhos": int((cf["status_trial"] != "COMPLETE").sum())
                if len(cf) else 0,
                "tempo_total_h": round(float(sf["tempo_estudo_s"].sum()) / 3600, 3),
                "validation_mse_vencedores": {
                    "media": float(sf["validation_mse"].mean()),
                    "mediana": float(sf["validation_mse"].median()),
                    "min": float(sf["validation_mse"].min()),
                    "max": float(sf["validation_mse"].max())},
                "best_iteration": {
                    "mediana": float(bi.median()) if len(bi) else None,
                    "min": float(bi.min()) if len(bi) else None,
                    "max": float(bi.max()) if len(bi) else None,
                    "n_zero": int((bi == 0).sum()) if len(bi) else 0},
                "frequencia_extremos": frequencia_extremos(f, sf),
                "backend": sf["backend"].iloc[0]}

    manifesto = {
        "script": "12_treinar_modelos_arvores.py", "run_id": run_id,
        "ambiente": "hibrido", "host_execucao": ambiente["host"],
        "backend": ambiente["backend"], "gpu": ambiente.get("gpu"),
        "gpu_local": bool(args.gpu_local),
        "python": ambiente["python"],
        "versoes": {m: __import__(m).__version__ for m in
                    ("numpy", "pandas", "sklearn", "optuna")},
        "familias_executadas": args.somente or "todas",
        "num_threads_lightgbm": THREADS_LIGHTGBM,
        "nucleos_do_host": os.cpu_count(),
        "parametros": {"protocolo_tuning": pt, "targets": alvos},
        "contagens": {"estudos_concluidos": feitos,
                      "estudos_interrompidos": interrompidos,
                      "estudos_previstos": total_estudos,
                      "sincronizacoes": n_sync,
                      "tempo_medio_estudo_s": round(float(np.mean(tempos)), 2)
                      if tempos else None},
        "motivo_parada": parada or "execução concluída",
        "travas_semantica": travas,
        "orcamento": orcamentos,
        "resumo_por_familia": resumo,
        "garantias": {
            "uso_de_test_no_tuning": 0,
            "test_em_early_stopping": 0,
            "features_inativas_usadas": 0,
            "chaves_duplicadas": 0,
            "previsoes_fora_do_test": 0,
        },
        "segundos": round(time.time() - t0, 1),
    }
    mp = RAIZ / "logs" / "manifests" / \
        ("12_treinar_modelos_arvores__%s%s.json" % (run_id, marca))
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2, default=str),
                  encoding="utf-8")

    print("\n" + "=" * 66)
    for f, r in resumo.items():
        print("  %s" % f)
        print("    estudos     : %d/%d   trials %d/%d completos · %d falhos"
              % (r["estudos_completos"], r["estudos_previstos"],
                 r["trials_completos"], r["trials_previstos"], r["trials_falhos"]))
        print("    mse val     : media %.6f · mediana %.6f · [%.6f, %.6f]"
              % (r["validation_mse_vencedores"]["media"],
                 r["validation_mse_vencedores"]["mediana"],
                 r["validation_mse_vencedores"]["min"],
                 r["validation_mse_vencedores"]["max"]))
        b = r["best_iteration"]
        if b["mediana"] is not None:
            print("    best_iter   : mediana %.0f · [%.0f, %.0f] · zeros %d"
                  % (b["mediana"], b["min"], b["max"], b["n_zero"]))
        ext = ["%s %d/%d inf, %d sup" % (k, v["limite_inferior"], v["n"],
                                         v["limite_superior"])
               for k, v in r["frequencia_extremos"].items()
               if v["limite_inferior"] or v["limite_superior"]]
        print("    extremos    : %s" % ("; ".join(ext) if ext else "nenhum"))
        print("    tempo       : %.2f h · backend %s" % (r["tempo_total_h"],
                                                         r["backend"]))
    print("-" * 66)
    print("  estudos concluidos   : %d de %d" % (feitos, total_estudos))
    print("  estudos interrompidos: %d" % interrompidos)
    print("  sincronizacoes       : %d" % n_sync)
    if tempos:
        print("  tempo medio/estudo   : %.1f s" % float(np.mean(tempos)))
    print("  parada               : %s" % (parada or "execucao concluida"))
    print("  manifesto            : %s" % mp.name)
    print("  tempo                : %.1f s" % (time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
