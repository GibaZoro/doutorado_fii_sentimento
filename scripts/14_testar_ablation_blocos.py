#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
14_testar_ablation_blocos.py — Contribuição incremental dos blocos informacionais.

CONTRATO (ver MANIFESTO_SCRIPTS.md, gerado de src/glaciano/manifesto.py)

  Entradas
    data/processed/10_matriz__h<H>__j<N>.parquet
    outputs/reports/10_features_ativas.csv
    outputs/reports/02_validacao_blocos.csv
    outputs/reports/12_selecao_hiperparametros.csv
    outputs/predictions/12_pred__<modelo>__<target>__h<H>__j<N>.parquet
    outputs/predictions/11_pred__media_historica_train_global__*.parquet
    config/config.yaml

  Saídas
    outputs/predictions/14_pred__<cenario>__<target>__h<H>__j<N>.parquet
    outputs/reports/14_selecao_modelo_portador.csv
    outputs/reports/14_definicao_cenarios.csv
    outputs/reports/14_disponibilidade_blocos.csv
    outputs/reports/14_metricas_ablation.parquet
    outputs/reports/14_contrastes_blocos.parquet
    outputs/reports/14_auditoria_ablation.csv
    logs/manifests/14_testar_ablation_blocos__<run_id>.json

  Consumidor: RM04

RESPONDE À PERGUNTA CENTRAL DO MESTRADO — quais blocos informacionais melhoram a
previsão fora da amostra. A RM04 apenas consolida.

TRÊS CAMADAS INDEPENDENTES:

    PLANEJAR    resolve features e status de todos os cenários. NÃO TREINA.
    EXECUTAR    treina só o que está com status TREINAR; reutiliza o FULL do 12;
                pula duplicados e ausências.
    CONSOLIDAR  métricas pelo motor único, suporte pareado, contrastes, auditoria.

A separação existe para provar, ANTES da GPU, que as contagens fecham. Qualquer
alteração nelas aparece no planejamento, não no meio de uma corrida de horas.

DOIS ESTADOS, DUAS UNIDADES CONCEITUAIS, NUNCA MISTURADOS:

    status_cenario     TREINAR · COMPLETE · REUTILIZADO_FULL ·
                       DUPLICADO_DE_<cenario> · SEM_FEATURE
    status_contraste   ESTIMAVEL · BLOCO_SEM_FEATURE_ATIVA · ANCORA_VAZIA ·
                       CENARIO_AUSENTE · SUPORTE_COMUM_INSUFICIENTE

NÃO ESTIMÁVEL É NaN COM STATUS, NUNCA ZERO. Zero significa "efeito estimado e
igual a zero"; NaN com motivo significa "efeito não estimável". Confundir os dois
inverteria a leitura da RM04 sobre um bloco inteiro.

CHAVES CANÔNICAS

    unidade experimental   model × target × horizon × window × scenario
    contraste              target × horizon × window × bloco × tipo_contraste

O QUE ESTE SCRIPT NÃO FAZ, POR DECISÃO CONGELADA EM 09/09/2026

    Optuna, early stopping, novo pré-processamento, uso de TEST em qualquer
    decisão, retreino do FULL quando reutilizável, treino de cenário duplicado
    ou de bloco sem feature ativa, e uso de infraestrutura paga.

O portador da ablação sai SÓ da VALIDATION do 12 e NÃO é finalista do artigo. Os
hiperparâmetros e o número de árvores vêm congelados do 12: a ablação muda o
conjunto informacional mantendo família, protocolo e complexidade constantes,
senão o ganho atribuído ao bloco pode ser apenas nova otimização.

NÃO EXECUTAR NO MAC — ver NAO_EXECUTAR_PIPELINE_AQUI.txt.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import numpy as np                                          # noqa: E402
import pandas as pd                                         # noqa: E402

from glaciano import blocos as B                            # noqa: E402
from glaciano import config as cfgmod                       # noqa: E402
from glaciano import metricas as mt                         # noqa: E402

PROCESSED = RAIZ / "data" / "processed"
REPORTS = RAIZ / "outputs" / "reports"
PREDICTIONS = RAIZ / "outputs" / "predictions"
ESTADO = RAIZ / "logs" / "estado_14"

UNIDADE = ["model", "target", "horizon", "window", "scenario"]
CONTRASTE = ["target", "horizon", "window", "bloco", "tipo_contraste"]
FAMILIAS = ["random_forest", "extra_trees", "hist_gradient_boosting",
            "lightgbm", "catboost", "xgboost"]


def sha256_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def hash_features(fs: List[str]) -> str:
    """Identidade do conjunto informacional. Contagem igual NÃO é conjunto igual."""
    return hashlib.sha256("|".join(sorted(fs)).encode("utf-8")).hexdigest()


# ------------------------------------------------------- portador da ablação

def escolher_portador() -> tuple:
    """
    Ranqueia as seis famílias por MSE de VALIDATION. TEST não entra.

    O 13_metricas_oos.parquet é deliberadamente NÃO LIDO aqui: usar TEST para
    escolher o portador contaminaria a Fase 3 inteira antes de começar.
    """
    sel = pd.read_csv(REPORTS / "12_selecao_hiperparametros.csv")
    if set(sel.model.unique()) != set(FAMILIAS):
        raise SystemExit("famílias do 12 divergem do esperado: %s"
                         % sorted(sel.model.unique()))
    sel["rank"] = sel.groupby(["target", "horizon", "window"]).validation_mse.rank(
        method="average")
    r = sel.groupby("model").agg(
        mean_rank=("rank", "mean"), median_rank=("rank", "median"),
        n_rank1=("rank", lambda s: int((s == 1).sum())),
        n_celulas=("rank", "size")).reset_index()
    r = r.sort_values(["mean_rank", "median_rank", "n_rank1", "model"],
                      ascending=[True, True, False, True]).reset_index(drop=True)
    r["posicao"] = r.index + 1
    r["vencedor"] = (r.index == 0).astype(int)
    r["fonte"] = "12_selecao_hiperparametros.csv (VALIDATION)"
    r["test_usado"] = 0
    return r.model.iloc[0], r, sel


# ------------------------------------------------------------------ PLANEJAR

def planejar(portador: str, sel: pd.DataFrame) -> tuple:
    """Resolve features e status de TODAS as unidades. Não treina nada."""
    cfg = cfgmod.carregar(RAIZ / "config" / "config.yaml")
    mapa = B.catalogo(RAIZ, cfg)
    ativas_tab = pd.read_csv(REPORTS / "10_features_ativas.csv")
    por_feature = B.mapear(sorted(ativas_tab.feature.unique()), mapa)

    hp = sel[sel.model == portador].set_index(["target", "horizon", "window"])
    mats = sorted(PROCESSED.glob("10_matriz__h*__j*.parquet"))
    combos = [(int(re.search(r"h(\d+)__", m.name).group(1)),
               re.search(r"__(j\d+)\.", m.name).group(1)) for m in mats]
    alvos = [cfgmod.exigir(cfg, "targets.primario")] + \
        list(cfgmod.exigir(cfg, "targets.secundarios"))

    cenarios, disponibilidade = [], []
    for h, w in combos:
        at = ativas_tab[(ativas_tab.horizon == h) & (ativas_tab.window == w) &
                        (ativas_tab.feature_ativa == 1)]
        por_bloco = {b: sorted(f for f in at.feature if por_feature[f] == b)
                     for b in B.BLOCOS}
        for alvo in alvos:
            for b in B.BLOCOS:
                disponibilidade.append({
                    "target": alvo, "horizon": h, "window": w, "bloco": b,
                    "n_features_ativas": len(por_bloco[b]),
                    "disponivel": int(bool(por_bloco[b])),
                    "features_hash": hash_features(por_bloco[b]) if por_bloco[b] else "",
                })
            vistos: Dict[str, str] = {}
            chave = (alvo, h, w)
            # O XGBoost fechou 94/94 estudos no 12. Faltar hiperparâmetro aqui
            # não é ausência científica tolerável: é falha de integridade da
            # cadeia, e continuar com efeito não estimável esconderia isso.
            if chave not in hp.index:
                raise SystemExit(
                    "hiperparâmetros do %s ausentes no 12 para %s h%d %s — falha de "
                    "integridade da cadeia, não ausência de informação."
                    % (portador, alvo, h, w))
            for cen in B.CENARIOS:
                fs = B.features_do_cenario(cen, por_bloco)
                fh = hash_features(fs) if fs else ""
                if not fs:
                    st = "SEM_FEATURE"
                elif fh in vistos:
                    # DUPLICADO exige hash IGUAL e lista ordenada igual. Mesma
                    # contagem de features não é o mesmo conjunto.
                    st = "DUPLICADO_DE_%s" % vistos[fh]
                else:
                    vistos[fh] = cen
                    st = "REUTILIZADO_FULL" if cen == "FULL" else "TREINAR"
                linha = {"model": portador, "target": alvo, "horizon": h,
                         "window": w, "scenario": cen, "status_cenario": st,
                         "n_features": len(fs), "features_hash": fh,
                         "features_lista": "|".join(fs)[:60000],
                         "blocos": "+".join(B.CENARIOS[cen])}
                r = hp.loc[chave]
                # n_trees = best_iteration + 1, semântica do XGBoost fixada no
                # 12-I02. best_iteration = 0 é valor VÁLIDO e dá uma árvore.
                linha.update({"parametros_12": r.parametros, "seed": int(r.seed),
                              "best_iteration_12": int(r.best_iteration),
                              "n_trees_refit": max(int(r.best_iteration) + 1, 1)})
                cenarios.append(linha)

            # 14-I02: FULL como origem canonica das previsoes.
            # Quando FULL e CORE_PLUS_M sao informacionalmente identicos,
            # reutilizar o FULL auditado do script 12, sem novo refit.
            celula_cenarios = cenarios[-len(B.CENARIOS):]
            full_linha = next(
                x for x in celula_cenarios if x["scenario"] == "FULL"
            )
            if full_linha["status_cenario"] == "DUPLICADO_DE_CORE_PLUS_M":
                core_linha = next(
                    x for x in celula_cenarios
                    if x["scenario"] == "CORE_PLUS_M"
                )
                if (
                    core_linha["status_cenario"] != "TREINAR"
                    or core_linha["features_hash"] != full_linha["features_hash"]
                    or core_linha["features_lista"] != full_linha["features_lista"]
                ):
                    raise SystemExit(
                        "14-I02: identidade FULL/CORE_PLUS_M nao comprovada"
                    )
                full_linha["status_cenario"] = "REUTILIZADO_FULL"
                core_linha["status_cenario"] = "DUPLICADO_DE_FULL"
            elif full_linha["status_cenario"] != "REUTILIZADO_FULL":
                raise SystemExit(
                    "14-I02: status inesperado do FULL: %s"
                    % full_linha["status_cenario"]
                )
    return pd.DataFrame(cenarios), pd.DataFrame(disponibilidade), alvos, cfg


def plano_contrastes(cen: pd.DataFrame) -> pd.DataFrame:
    """Status de cada contraste, ANTES de qualquer métrica."""
    idx = cen.set_index(["target", "horizon", "window", "scenario"])
    linhas = []
    for (t, h, w), _ in cen.groupby(["target", "horizon", "window"]):
        for bloco, pares in B.CONTRASTES.items():
            for tipo, (anc, alt) in pares.items():
                sa = idx.loc[(t, h, w, anc)]
                sb = idx.loc[(t, h, w, alt)]
                if sa.n_features == 0 or sb.n_features == 0:
                    st = "ANCORA_VAZIA"
                elif sa.features_hash == sb.features_hash:
                    st = "CENARIO_REDUNDANTE_CONJUNTO_IGUAL"
                else:
                    st = "ESTIMAVEL"
                linhas.append({"target": t, "horizon": h, "window": w,
                               "bloco": bloco, "tipo_contraste": tipo,
                               "cenario_ancora": anc, "cenario_alternativo": alt,
                               "status_contraste": st})
    return pd.DataFrame(linhas)


def marcar_bloco_sem_feature(con: pd.DataFrame, disp: pd.DataFrame) -> pd.DataFrame:
    """Bloco sem feature ativa nunca vira efeito zero — vira efeito nulo."""
    d = disp.set_index(["target", "horizon", "window", "bloco"]).disponivel
    sem = [not bool(d.loc[(r.target, r.horizon, r.window, r.bloco)])
           for r in con.itertuples()]
    con = con.copy()
    con.loc[sem, "status_contraste"] = "BLOCO_SEM_FEATURE_ATIVA"
    return con


# ------------------------------------------------------------------ EXECUTAR

def treinar_cenario(linha, mat: pd.DataFrame, alvo: str) -> tuple:
    """Refit XGBoost com hiperparâmetros e n_trees CONGELADOS do 12."""
    import xgboost as xgb

    par = json.loads(linha.parametros_12)
    fs = linha.features_lista.split("|")
    ec = alvo + "_elegivel"
    tr = mat[(mat.split_role.isin(["train", "validation"])) & (mat[ec] == 1)].dropna(
        subset=[alvo])
    te = mat[(mat.split_role == "test") & (mat[ec] == 1)].dropna(subset=[alvo])

    p = dict(par)
    p.update(objective="reg:squarederror", tree_method="hist", device="cuda",
             random_state=int(linha.seed), verbosity=0,
             n_estimators=int(linha.n_trees_refit))
    # SEM early stopping: o número de árvores já foi determinado no 12 e o TEST
    # nunca participa dessa escolha.
    t0 = time.time()
    m = xgb.XGBRegressor(**p).fit(tr[fs].to_numpy("float32"),
                                  tr[alvo].to_numpy("float64"), verbose=False)
    t_fit = time.time() - t0
    cfg_booster = json.loads(m.get_booster().save_config())
    if not cfg_booster["learner"]["generic_param"]["device"].startswith("cuda"):
        raise SystemExit("fit saiu de CUDA — sem fallback silencioso")
    t0 = time.time()
    yhat = m.predict(te[fs].to_numpy("float32"))
    t_pred = time.time() - t0

    pred = pd.DataFrame({
        "FII": te["FII"].values, "week": te["week"].values, "target": alvo,
        "horizon": linha.horizon, "window": linha.window, "model": linha.model,
        "scenario": linha.scenario, "split_role": "test",
        "y_true": te[alvo].to_numpy("float64"), "y_pred": yhat,
        "n_features": len(fs), "seed": int(linha.seed),
        "n_trees": int(linha.n_trees_refit)})
    return pred, {"tempo_fit": round(t_fit, 3), "tempo_predict": round(t_pred, 3),
                  "n_train_mais_validation": len(tr), "n_test": len(te),
                  "n_trees_efetivas": int(m.get_booster().num_boosted_rounds())}


def reutilizar_full(linha, cfg_exec: pd.DataFrame) -> tuple:
    """
    Reaproveita o FULL do 12 — mas só depois de provar que é o MESMO experimento.

    Nome igual não basta. Se qualquer condição divergir, para para auditoria em
    vez de retreinar em silêncio: retreinar produziria uma segunda versão
    numericamente diferente do mesmo experimento, e a âncora do contraste de
    remoção deixaria de ser comparável.
    """
    f = PREDICTIONS / ("12_pred__%s__%s__h%d__%s.parquet"
                       % (linha.model, linha.target, linha.horizon, linha.window))
    if not f.exists():
        return None, {"reutilizado": False, "motivo": "arquivo do 12 ausente"}
    d = pd.read_parquet(f)
    c = cfg_exec[(cfg_exec.model == linha.model) & (cfg_exec.target == linha.target) &
                 (cfg_exec.horizon == linha.horizon) & (cfg_exec.window == linha.window)]
    divergencias = []
    if d.model.iloc[0] != linha.model:
        divergencias.append("familia")
    if (d.split_role != "test").any():
        divergencias.append("split_role")
    if int(d.n_features_ativas.iloc[0]) != int(linha.n_features):
        divergencias.append("n_features %d != %d"
                            % (d.n_features_ativas.iloc[0], linha.n_features))
    if int(d.seed.iloc[0]) != int(linha.seed):
        divergencias.append("seed")
    if len(c):
        fs12 = str(c.features_ativas.iloc[0]).split("|")
        if hash_features(fs12) != linha.features_hash:
            divergencias.append("conjunto de features")
    else:
        divergencias.append("sem linha em 12_config_execucao.csv")
    if divergencias:
        raise SystemExit(
            "FULL do 12 NÃO é reutilizável em %s h%d %s: %s. Pare e audite — "
            "não retreine em silêncio." % (linha.target, linha.horizon,
                                           linha.window, divergencias))
    pred = d.rename(columns={"n_features_ativas": "n_features"}).copy()
    pred["scenario"] = "FULL"
    pred["n_trees"] = int(linha.n_trees_refit)
    return pred, {"reutilizado": True, "origem": "12-Fase 2",
                  "arquivo_origem": f.name, "sha256_origem": sha256_arquivo(f),
                  "n_test": len(d)}



# ---------------------------------------------------------------- 14-I01

def resolver_previsao_cenario(celula: pd.DataFrame, scenario: str) -> tuple:
    """
    Cenário lógico → cenário que MATERIALIZOU a previsão.

    INCIDENTE 14-I01. Um cenário `DUPLICADO_DE_X` não tem arquivo próprio, por
    desenho: seu conjunto de features é idêntico ao de X, e treinar de novo
    produziria uma segunda cópia do mesmo experimento. A consolidação procurava
    a previsão pelo NOME LÓGICO, não achava, e marcava o contraste como
    CENARIO_AUSENTE — descartando 140 contrastes válidos.

    Isso não é ausência de cenário, é EQUIVALÊNCIA de cenário. Quando um bloco
    não tem feature ativa, `CORE = C+P` colapsa em `C_ONLY`: o contraste
    `CORE → CORE_PLUS_M` continua perfeitamente definido, e a previsão da âncora
    é, por definição, a de `C_ONLY`.

    Resolve em cadeia. Ciclo e origem inexistente FALHAM — nunca viram ausência.
    """
    idx = celula.set_index("scenario")
    vistos, atual = [], scenario
    while True:
        if atual not in idx.index:
            raise SystemExit("14-I01: origem inexistente na cadeia %s -> %s"
                             % (" -> ".join(vistos), atual))
        if atual in vistos:
            raise SystemExit("14-I01: ciclo de duplicados: %s -> %s"
                             % (" -> ".join(vistos), atual))
        vistos.append(atual)
        st = idx.loc[atual].status_cenario
        if st == "SEM_FEATURE":
            return None, vistos          # não se resolve para outro cenário
        if not st.startswith("DUPLICADO_DE_"):
            break
        atual = st.replace("DUPLICADO_DE_", "")

    if atual != scenario:
        # IDENTIDADE ANTES DE HERDAR. Contagem igual não basta.
        a, b = idx.loc[scenario], idx.loc[atual]
        if a.features_hash != b.features_hash:
            raise SystemExit("14-I01: %s herdaria de %s com features_hash diferente"
                             % (scenario, atual))
        if sorted(str(a.features_lista).split("|")) != \
                sorted(str(b.features_lista).split("|")):
            raise SystemExit("14-I01: %s herdaria de %s com lista de features "
                             "diferente" % (scenario, atual))
    return atual, vistos


# ---------------------------------------------------------------- CONSOLIDAR

def consolidar(cen: pd.DataFrame, con: pd.DataFrame, cfg: dict) -> tuple:
    """Métricas pelo motor único, suporte pareado e contrastes."""
    n_min = int(cfgmod.exigir(cfg, "avaliacao.n_minimo_por_metrica"))
    min_fundos = int(cfgmod.exigir(cfg, "avaliacao.rankic_minimo_fundos"))
    zero = cfgmod.exigir(cfg, "avaliacao.acerto_direcional_tratamento_zero")
    metodo = cfgmod.exigir(cfg, "avaliacao.rankic_metodo")
    referencia = cfgmod.exigir(cfg, "modelos.referencia_principal")

    metricas, contrastes = [], []
    for (t, h, w), g in cen.groupby(["target", "horizon", "window"]):
        # A referência do R2_OOS é a previsão JÁ CONGELADA do 11 na MESMA
        # observação do TEST. Não se cria média histórica específica do cenário.
        fr = PREDICTIONS / ("11_pred__%s__%s__h%d__%s.parquet" % (referencia, t, h, w))
        ref = pd.read_parquet(fr).set_index(["FII", "week"]) if fr.exists() else None

        # O NOME LÓGICO DO CENÁRIO É PRESERVADO. A previsão pode vir de outro
        # cenário equivalente, mas a definição experimental continua sendo a do
        # cenário lógico — o contraste nunca é renomeado.
        dados, origem = {}, {}
        for r in g.itertuples():
            mat, _ = resolver_previsao_cenario(g, r.scenario)
            if mat is None:
                continue
            p = PREDICTIONS / ("14_pred__%s__%s__h%d__%s.parquet" % (mat, t, h, w))
            if p.exists():
                dados[r.scenario] = pd.read_parquet(p).set_index(["FII", "week"])
                origem[r.scenario] = mat
        if not dados:
            continue
        for cenario, d in dados.items():
            u = d[mt.suporte_finito(d.y_true, d.y_pred)]
            y, pr = u.y_true.to_numpy("float64"), u.y_pred.to_numpy("float64")
            y_ref = None
            if ref is not None:
                rr = ref.reindex(u.index)
                if len(rr) and np.isfinite(rr.y_pred).all():
                    y_ref = rr.y_pred.to_numpy("float64")
            res = mt.escalares(y, pr, y_ref, n_min, zero)
            rk = mt.calcular_rankic_semanal(u.reset_index(), min_fundos, metodo)
            res["rankic"] = mt.agregar_rankic(rk, len(u))
            for met, r in res.items():
                mt.validar_status(met, r, "%s %s h%d %s" % (cenario, t, h, w))
                metricas.append({"model": g.model.iloc[0], "target": t, "horizon": h,
                                 "window": w, "scenario": cenario, "metric": met,
                                 "value": r["value"], "n_obs": r["n_obs"],
                                 "status_metrica": r["status"],
                                 "n_features": int(d.n_features.iloc[0]),
                                 "scenario_logico": cenario,
                                 "scenario_origem_previsao": origem[cenario],
                                 "origem_reutilizada": int(origem[cenario] != cenario)})

        sub = con[(con.target == t) & (con.horizon == h) & (con.window == w)]
        for r in sub.itertuples():
            base = {"target": t, "horizon": h, "window": w, "bloco": r.bloco,
                    "tipo_contraste": r.tipo_contraste,
                    "cenario_ancora": r.cenario_ancora,
                    "cenario_alternativo": r.cenario_alternativo,
                    "ancora_origem_previsao": origem.get(r.cenario_ancora),
                    "alternativo_origem_previsao":
                        origem.get(r.cenario_alternativo),
                    "ancora_reutilizada":
                        int(origem.get(r.cenario_ancora, r.cenario_ancora)
                            != r.cenario_ancora),
                    "alternativo_reutilizado":
                        int(origem.get(r.cenario_alternativo,
                                       r.cenario_alternativo)
                            != r.cenario_alternativo),
                    "status_contraste": r.status_contraste}
            a, b = dados.get(r.cenario_ancora), dados.get(r.cenario_alternativo)
            if r.status_contraste != "ESTIMAVEL" or a is None or b is None:
                # NAO ESTIMAVEL = NaN COM STATUS, NUNCA ZERO. Zero significa
                # "efeito estimado e igual a zero"; aqui significa "efeito não
                # estimável", e confundir os dois inverteria a leitura da RM04.
                contrastes.append({**{**base, "status_contraste":
                                      r.status_contraste
                                      if r.status_contraste != "ESTIMAVEL"
                                      else "CENARIO_AUSENTE"},
                                   "mse_ancora": np.nan, "mse_alternativo": np.nan,
                                   "efeito_mse": np.nan, "efeito_mse_pct": np.nan,
                                   "n_obs_ancora": np.nan, "n_obs_alternativo": np.nan,
                                   "n_obs_suporte_comum": np.nan,
                                   "cobertura_contraste": np.nan})
                continue
            ua = a[mt.suporte_finito(a.y_true, a.y_pred)]
            ub = b[mt.suporte_finito(b.y_true, b.y_pred)]
            comum = ua.index.intersection(ub.index)
            ca, cb = ua.loc[comum], ub.loc[comum]
            if len(comum) < n_min:
                contrastes.append({**base, "mse_ancora": np.nan,
                                   "mse_alternativo": np.nan, "efeito_mse": np.nan,
                                   "efeito_mse_pct": np.nan,
                                   "n_obs_ancora": len(ua), "n_obs_alternativo": len(ub),
                                   "n_obs_suporte_comum": len(comum),
                                   "cobertura_contraste": np.nan,
                                   "status_contraste": "SUPORTE_COMUM_INSUFICIENTE"})
                continue
            y = ca.y_true.to_numpy("float64")
            ma = mt.calcular_mse(y, ca.y_pred.to_numpy("float64"))
            mb = mt.calcular_mse(y, cb.y_pred.to_numpy("float64"))
            # adição: âncora sem o bloco -> alternativo com o bloco
            # remoção: âncora FULL -> alternativo FULL_MINUS_bloco
            efeito = (ma - mb) if r.tipo_contraste == "adicao" else (mb - ma)
            contrastes.append({**base, "mse_ancora": ma, "mse_alternativo": mb,
                               "efeito_mse": efeito,
                               "efeito_mse_pct": 100.0 * efeito / ma if ma else np.nan,
                               "denominador_pct": "mse_ancora",
                               "n_obs_ancora": len(ua), "n_obs_alternativo": len(ub),
                               "n_obs_suporte_comum": len(comum),
                               "cobertura_contraste": round(
                                   len(comum) / max(len(ua), len(ub)), 6)})
    return pd.DataFrame(metricas), pd.DataFrame(contrastes)


# ------------------------------------------------------------------ execução

def main() -> int:
    ap = argparse.ArgumentParser(description="Ablação por blocos informacionais.")
    ap.add_argument("--somente-celula", default="", help="target:horizon:window")
    ap.add_argument("--planejar", action="store_true",
                    help="só planeja e reporta contagens; não treina")
    ap.add_argument("--limite-unidades", type=int, default=0)
    ap.add_argument("--somente-consolidar", action="store_true",
                    help="14-I01: refaz métricas e contrastes sobre as previsões "
                         "já materializadas; nenhum fit é permitido")
    args = ap.parse_args()

    t0 = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for d in (PREDICTIONS, REPORTS, ESTADO):
        d.mkdir(parents=True, exist_ok=True)

    portador, ranking, sel = escolher_portador()
    print("14 · ablação por blocos | portador: %s (só VALIDATION do 12)" % portador)
    ranking.to_csv(REPORTS / "14_selecao_modelo_portador.csv", index=False)

    cen, disp, alvos, cfg = planejar(portador, sel)
    con = marcar_bloco_sem_feature(plano_contrastes(cen), disp)
    cen.to_csv(REPORTS / "14_definicao_cenarios.csv", index=False)
    disp.to_csv(REPORTS / "14_disponibilidade_blocos.csv", index=False)

    c = cen.status_cenario.value_counts()
    dup = int(sum(v for k, v in c.items() if k.startswith("DUPLICADO_DE_")))
    print("\n  PLANEJAMENTO — %d unidades experimentais possíveis" % len(cen))
    print("    TREINAR                 %4d" % c.get("TREINAR", 0))
    print("    REUTILIZADO_FULL        %4d" % c.get("REUTILIZADO_FULL", 0))
    print("    DUPLICADO_DE_*          %4d" % dup)
    print("    SEM_FEATURE             %4d" % c.get("SEM_FEATURE", 0))
    print("    refits efetivos         %4d" % c.get("TREINAR", 0))
    print("  contrastes: %d" % len(con))
    print(con.status_contraste.value_counts().to_string().replace("\n", "\n    "))
    if args.planejar:
        print("\n  --planejar: nada foi treinado.")
        return 0

    if args.somente_celula:
        t, h, w = args.somente_celula.split(":")
        cen = cen[(cen.target == t) & (cen.horizon == int(h)) & (cen.window == w)]
        con = con[(con.target == t) & (con.horizon == int(h)) & (con.window == w)]

    cfg_exec = pd.read_csv(REPORTS / "12_config_execucao.csv")
    auditoria, feitos = [], 0
    if args.somente_consolidar:
        cen_exec = cen.iloc[0:0]          # trava dura: zero fits
    else:
        cen_exec = cen
    for (h, w), g in cen_exec.groupby(["horizon", "window"]):
        mat = None
        for r in g.itertuples():
            alvo = r.target
            destino = PREDICTIONS / ("14_pred__%s__%s__h%d__%s.parquet"
                                     % (r.scenario, alvo, h, w))
            marca = ESTADO / ("%s__%s__h%d__%s.json" % (r.scenario, alvo, h, w))
            if marca.exists() and destino.exists():
                continue          # status_cenario = COMPLETE; nunca é refeito
            if r.status_cenario.startswith("DUPLICADO_DE_") or \
                    r.status_cenario == "SEM_FEATURE":
                auditoria.append({"model": r.model, "target": alvo, "horizon": h,
                                  "window": w, "scenario": r.scenario,
                                  "status_cenario": r.status_cenario,
                                  "treinado": 0, "n_features": r.n_features,
                                  "features_hash": r.features_hash})
                continue
            if r.status_cenario == "REUTILIZADO_FULL":
                pred, info = reutilizar_full(r, cfg_exec)
            else:
                if mat is None:
                    mat = pd.read_parquet(
                        PROCESSED / ("10_matriz__h%d__%s.parquet" % (h, w)))
                pred, info = treinar_cenario(r, mat, alvo)
            pred.to_parquet(destino, index=False)
            marca.write_text(json.dumps({"quando": datetime.now(timezone.utc)
                                         .isoformat(), **info}, default=str),
                             encoding="utf-8")
            auditoria.append({"model": r.model, "target": alvo, "horizon": h,
                              "window": w, "scenario": r.scenario,
                              "status_cenario": r.status_cenario, "treinado":
                              int(r.status_cenario == "TREINAR"),
                              "n_features": r.n_features,
                              "features_hash": r.features_hash,
                              "n_trees": r.n_trees_refit, **info})
            feitos += 1
            print("    %-16s %-14s h=%-3d %s  %4d features · %s"
                  % (r.scenario, alvo, h, w, r.n_features,
                     "reutilizado" if r.status_cenario == "REUTILIZADO_FULL"
                     else "%.2fs" % info.get("tempo_fit", 0)))
            if args.limite_unidades and feitos >= args.limite_unidades:
                break
        if args.limite_unidades and feitos >= args.limite_unidades:
            break

    if args.somente_consolidar:
        if feitos != 0:
            raise SystemExit("reconsolidação produziu %d fits — deveria ser 0" % feitos)
        aud = pd.read_csv(REPORTS / "14_auditoria_ablation.csv")
        print("  --somente-consolidar: 0 fits; auditoria preservada (%d linhas)"
              % len(aud))
    else:
        aud = pd.DataFrame(auditoria)
        aud.to_csv(REPORTS / "14_auditoria_ablation.csv", index=False)
    met, ctr = consolidar(cen, con, cfg)
    if len(met):
        met.to_parquet(REPORTS / "14_metricas_ablation.parquet", index=False)
    if len(ctr):
        ctr.to_parquet(REPORTS / "14_contrastes_blocos.parquet", index=False)

    manifesto = {
        "script": "14_testar_ablation_blocos.py", "run_id": run_id,
        "portador": portador,
        "selecao_do_portador": "somente VALIDATION do 12; 13_metricas_oos NÃO lido",
        "hiperparametros": "congelados do 12; sem Optuna, sem early stopping",
        "preprocessamento": "nenhum — subseleção de colunas da matriz do 10",
        "inferencia_estatistica": "proibida no 14; é do 17",
        "backend": "cuda", "unidades_possiveis": int(len(cen)),
        "unidades_processadas": feitos,
        "contagens": {k: int(v) for k, v in c.items()},
        "contrastes": {k: int(v) for k, v in
                       con.status_contraste.value_counts().items()},
        "versoes": {m: __import__(m).__version__ for m in
                    ("numpy", "pandas", "scipy", "xgboost")},
        "segundos": round(time.time() - t0, 1),
    }
    mp = RAIZ / "logs" / "manifests" / ("14_testar_ablation_blocos__%s.json" % run_id)
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2, default=str),
                  encoding="utf-8")
    print("\n  unidades processadas: %d | métricas: %d | contrastes: %d | %.1f s"
          % (feitos, len(met), len(ctr), time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
