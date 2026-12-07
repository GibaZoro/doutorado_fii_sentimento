#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
11_treinar_linhas_referencia.py — Linhas de referência da Fase 2.

CONTRATO (ver MANIFESTO_SCRIPTS.md, gerado de src/glaciano/manifesto.py)

  Entradas
    data/processed/10_matriz__h<H>__j<N>.parquet
    outputs/reports/10_features_ativas.csv
    data/processed/09_splits_walkforward.parquet
    data/processed/06_painel_macro.parquet
    config/config.yaml

  Saídas
    models/11_<modelo>__<target>__h<H>__j<N>.pkl
    outputs/predictions/11_pred__<modelo>__<target>__h<H>__j<N>.parquet
    outputs/reports/11_auditoria_previsoes.csv
    outputs/reports/11_selecao_hiperparametros.csv
    outputs/reports/11_fallbacks_media_por_fii.csv
    outputs/reports/11_diagnostico_ols.csv
    logs/manifests/11_treinar_linhas_referencia__<run_id>.json

  Consumidores: 13, 17, RM03

FASE 2. Consome o corpus congelado da Fase 1 e não o reconstrói.

ISOLAMENTO TEMPORAL
    TRAIN       ajuste de cada candidato
    VALIDATION  seleção do candidato, e nada mais
    TEST        uma única previsão OOS com o candidato selecionado

O TEST não participa de ajuste, seleção, hiperparâmetro, imputação,
padronização, winsorização, escolha de feature, escolha de benchmark nem
desempate.

OITO LINHAS DE REFERÊNCIA
    retorno_zero                    previsão constante zero
    media_historica_train_global    REFERÊNCIA PRINCIPAL — média do TRAIN inteiro
    media_historica_train_por_fii   média do TRAIN do próprio fundo, ≥ 26 obs
    ifix_lag_h                      retorno do IFIX em [t-h, t]
    ols ridge lasso elasticnet      sobre as features ativas do split

ifix_lag_h é baseline PREDITIVO RETROSPECTIVO — família market_momentum. Usa
somente informação disponível até t. O retorno do IFIX em (t, t+h] não é
conhecido em t e não entra aqui; se interessar comparar retorno realizado do FII
contra retorno realizado do índice, isso é resultado descritivo da RM03, não
previsão OOS.

NÃO EXECUTAR NO MAC — ver NAO_EXECUTAR_PIPELINE_AQUI.txt.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pickle
import re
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

PROCESSED = RAIZ / "data" / "processed"
REPORTS = RAIZ / "outputs" / "reports"
PREDICTIONS = RAIZ / "outputs" / "predictions"
MODELS = RAIZ / "models"

CHAVE = ["FII", "week", "target", "horizon", "window", "model"]
LINEARES = ("ols", "ridge", "lasso", "elasticnet")


def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# --------------------------------------------------- referências sem ajuste

def media_por_fii(y_tr: pd.Series, fii_tr: pd.Series, fii_te: pd.Series,
                  minimo: int) -> Tuple[np.ndarray, pd.Series]:
    """
    Média histórica do PRÓPRIO fundo no TRAIN, com suporte mínimo exigido.

    Abaixo do mínimo a previsão é NaN e o fundo fica registrado. NÃO há queda
    para a média global: isso trocaria uma linha de referência por outra sem que
    nada acusasse. Ausência de previsão aqui é indisponibilidade declarada
    daquela linha, não erro de execução.
    """
    g = y_tr.groupby(fii_tr, observed=True)
    med, n = g.mean(), g.size()
    validos = med[n >= minimo]
    pred = fii_te.map(validos).to_numpy(dtype="float64", na_value=np.nan)
    sem = sorted(set(fii_te) - set(validos.index))
    return pred, pd.Series({f: int(n.get(f, 0)) for f in sem}, dtype="int64")


def ifix_lag_h(macro: pd.DataFrame, semanas: pd.Series, h: int) -> np.ndarray:
    """Retorno observado do IFIX em [t-h, t]. Nada depois de t."""
    m = macro[["week", "IFIX"]].drop_duplicates("week").sort_values("week").copy()
    m["ret"] = m["IFIX"] / m["IFIX"].shift(h) - 1.0
    m = m.replace([np.inf, -np.inf], np.nan)
    return (pd.DataFrame({"week": semanas.values})
            .merge(m[["week", "ret"]], on="week", how="left")["ret"]
            .to_numpy(dtype="float64"))


# ------------------------------------------------------------- lineares

def alpha_max(X: np.ndarray, y_centrado: np.ndarray, l1_ratio: float) -> float:
    """
    Menor alpha que zera todos os coeficientes, calculado SÓ no TRAIN.

    alpha_max = max(|X'y|) / (n * l1_ratio) — parametrização do sklearn, em que
    o termo L1 entra como alpha * l1_ratio. Com l1_ratio = 1 reduz a
    max(|X'y|)/n, que é a fórmula do Lasso.
    """
    n = len(y_centrado)
    return float(np.max(np.abs(X.T @ y_centrado)) / (n * max(l1_ratio, 1e-12)))


def selecionar(cands: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Menor MSE de VALIDATION. Empate: mais regularizado (maior alpha); persistindo,
    menor complexidade efetiva (menos coeficientes não nulos). O TEST não entra.
    """
    melhor = min(cands, key=lambda c: (c["validation_mse"], -c["alpha"],
                                       c["n_coef_nao_nulos"]))
    return melhor


def ajustar_lineares(modelo: str, Xtr, ytr, Xva, yva, Xte, grade, cd,
                     candidatos: List[Dict[str, Any]], ctx: Dict[str, Any]
                     ) -> Tuple[np.ndarray, Dict[str, Any], Any]:
    from sklearn.linear_model import Ridge, LinearRegression
    from sklearn.linear_model import enet_path

    intercepto = float(np.mean(ytr))
    ytr_c = ytr - intercepto
    n_train = int(len(ytr))

    if modelo == "ols":
        est = LinearRegression().fit(Xtr, ytr)
        rank = int(np.linalg.matrix_rank(Xtr))
        cond = float(np.linalg.cond(Xtr)) if Xtr.shape[1] < 4000 else float("nan")
        info = {"alpha": np.nan, "l1_ratio": np.nan, "validation_mse": np.nan,
                "n_coef_nao_nulos": int(np.sum(est.coef_ != 0)),
                "rank_matrix": rank, "n_features": int(Xtr.shape[1]),
                "condition_number": cond, "solver": "lstsq (LinearRegression)",
                "posto_deficiente": int(rank < Xtr.shape[1]),
                "convergiu": 1, "status_cientifico": "diagnostico_numerico_pendente"}
        return est.predict(Xte), info, est

    max_iter = int(cd["max_iter"])
    cands = []
    if modelo == "ridge":
        # CONVENÇÃO DO RIDGE: o sklearn minimiza ||y-Xw||² + α||w||², sem dividir
        # por n. Um α fixo, portanto, regulariza menos à medida que o TRAIN cresce
        # — de ~9 mil observações na j01 a ~66 mil na j09. A grade é de lambda
        # normalizado e a conversão acontece aqui, em cada split.
        # Limite assintótico: com lambda → ∞ os coeficientes vão a zero e o Ridge
        # vira o intercepto, que é a média do TRAIN — exatamente
        # media_historica_train_global. Não é um modelo novo; serve para dizer se
        # o caminho do Ridge está convergindo para o benchmark constante.
        mse_limite = (float(np.mean((intercepto - yva) ** 2))
                      if len(yva) else np.nan)
        for lam in grade["ridge"]["lambda"]:
            alpha_est = float(lam) * n_train
            est = Ridge(alpha=alpha_est).fit(Xtr, ytr)
            mse = float(np.mean((est.predict(Xva) - yva) ** 2)) if len(yva) else np.inf
            c = {"alpha": alpha_est, "lambda_ridge": float(lam), "l1_ratio": np.nan,
                 "validation_mse": mse, "n_train": n_train,
                 "n_coef_nao_nulos": int(np.sum(est.coef_ != 0)),
                 "n_iter": np.nan, "duality_gap": np.nan, "convergiu": 1,
                 "alpha_relativo_alpha_max": np.nan,
                 "validation_mse_limite_assintotico": mse_limite,
                 "diferenca_para_limite": mse - mse_limite,
                 "coef_norma_l2": float(np.linalg.norm(est.coef_)),
                 "n_coef_relevantes": int(np.sum(np.abs(est.coef_) >
                                                 1e-3 * np.max(np.abs(est.coef_))
                                                 if np.max(np.abs(est.coef_)) > 0
                                                 else 0)),
                 "_est": est}
            cands.append(c)
            candidatos.append({**ctx, "model": modelo,
                               **{k: v for k, v in c.items() if not k.startswith("_")}})
    else:
        l1s = ([1.0] if modelo == "lasso"
               else [float(x) for x in grade["elasticnet"]["l1_ratio"]])
        rel = grade["lasso" if modelo == "lasso" else "elasticnet"][
            "alpha_relativo_alpha_max"]
        for l1 in l1s:
            amax = alpha_max(Xtr, ytr_c, l1)
            # Do MAIOR para o MENOR alpha: é essa ordem que dá sentido ao warm
            # start do caminho. O warm start vive DENTRO desta trajetória — não
            # atravessa janela, target, horizonte nem l1_ratio.
            alphas = np.array(sorted([amax * float(r) for r in rel], reverse=True))
            _, coefs, gaps, n_iters = enet_path(
                Xtr, ytr_c, l1_ratio=l1, alphas=alphas, max_iter=max_iter,
                return_n_iter=True)
            for j, a in enumerate(alphas):
                w = coefs[:, j]
                mse = (float(np.mean((Xva @ w + intercepto - yva) ** 2))
                       if len(yva) else np.inf)
                # Convergiu = parou pelo duality gap, não pelo teto de iterações.
                conv = int(n_iters[j] < max_iter)
                c = {"alpha": float(a), "lambda_ridge": np.nan, "l1_ratio": float(l1),
                     "validation_mse": mse, "n_train": n_train,
                     "n_coef_nao_nulos": int(np.sum(w != 0)),
                     "n_iter": int(n_iters[j]), "duality_gap": float(gaps[j]),
                     "convergiu": conv,
                     "alpha_relativo_alpha_max": float(a / amax) if amax else np.nan,
                     "_coef": w, "_intercepto": intercepto, "_alpha_max": amax}
                cands.append(c)
                candidatos.append({**ctx, "model": modelo,
                                   **{k: v for k, v in c.items() if not k.startswith("_")}})

    # Candidato NÃO CONVERGIDO não pode vencer: um coeficiente que parou no teto
    # de iterações não é a solução do problema que se pretendia resolver.
    validos = [c for c in cands if c["convergiu"] == 1 and np.isfinite(c["validation_mse"])]
    if not validos:
        raise SystemExit(
            "sem candidato convergido em {} · {} · h{} · {} — {} candidatos "
            "avaliados. Execução derrubada.".format(
                modelo, ctx["target"], ctx["horizon"], ctx["window"], len(cands)))
    melhor = selecionar(validos)
    if "_est" in melhor:
        est = melhor["_est"]
        yhat = est.predict(Xte)
    else:
        w = melhor["_coef"]
        yhat = Xte @ w + melhor["_intercepto"]
        est = {"coef": w, "intercepto": melhor["_intercepto"],
               "alpha": melhor["alpha"], "l1_ratio": melhor["l1_ratio"]}
    info = {k: v for k, v in melhor.items() if not k.startswith("_")}
    info["alpha_max_train"] = melhor.get("_alpha_max", np.nan)
    info["n_candidatos"] = len(cands)
    info["n_candidatos_convergidos"] = len(validos)
    info["alpha_no_limite"] = _no_limite(melhor, validos)
    info["status_cientifico"] = "ok"
    return yhat, info, est


def _no_limite(melhor, cands) -> str:
    """Sinaliza busca possivelmente truncada, sem ampliar a grade por conta própria."""
    alphas = sorted(c["alpha"] for c in cands)
    if melhor["alpha"] == alphas[0]:
        return "MINIMO_DA_GRADE"
    if melhor["alpha"] == alphas[-1]:
        return "MAXIMO_DA_GRADE"
    return ""


# ------------------------------------------------------------------ execução

def main() -> int:
    ap = argparse.ArgumentParser(description="Treina as linhas de referência.")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--somente", default="",
                    help="reexecuta apenas estes modelos, separados por vírgula; "
                         "os demais são preservados a partir dos parquets em disco")
    args = ap.parse_args()

    t0 = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    cfg = cfgmod.carregar(RAIZ / "config" / "config.yaml")

    referencia = cfgmod.exigir(cfg, "modelos.referencia_principal")
    cd = cfgmod.exigir(cfg, "modelos.coordinate_descent")
    grade = cfgmod.exigir(cfg, "modelos.grade_regularizacao")
    minimo_fii = int(cfgmod.exigir(cfg, "modelos.minimo_obs_treino_por_fii"))
    baselines = list(cfgmod.exigir(cfg, "modelos.baselines"))
    primario = cfgmod.exigir(cfg, "targets.primario")
    alvos = [primario] + list(cfgmod.exigir(cfg, "targets.secundarios"))
    if referencia not in baselines:
        raise SystemExit("referencia_principal {!r} não está em baselines."
                         .format(referencia))

    ativas_tab = pd.read_csv(REPORTS / "10_features_ativas.csv")
    macro = pd.read_parquet(PROCESSED / "06_painel_macro.parquet",
                            columns=["week", "IFIX"])
    mats = sorted(PROCESSED.glob("10_matriz__h*__j*.parquet"))
    for d in (PREDICTIONS, MODELS, REPORTS):
        d.mkdir(parents=True, exist_ok=True)

    somente = [m.strip() for m in args.somente.split(",") if m.strip()]
    if somente:
        desconhecidos = [m for m in somente if m not in baselines]
        if desconhecidos:
            raise SystemExit("--somente com modelo desconhecido: {}".format(desconhecidos))
    a_rodar = somente or baselines

    print("Linhas de referência · {} matrizes · {} baselines".format(
        len(mats), len(baselines)))
    if somente:
        print("  REEXECUÇÃO PARCIAL: {} · demais preservados em disco"
              .format(", ".join(somente)))
    print("  coordinate descent   : max_iter={} · warm start no caminho de alpha · {}"
          .format(cd["max_iter"], cd["selection"]))
    print("  referência principal : {}".format(referencia))
    print("  mínimo por FII       : {} observações no TRAIN".format(minimo_fii))

    auditoria: List[Dict[str, Any]] = []
    selecao: List[Dict[str, Any]] = []
    fallbacks: List[Dict[str, Any]] = []
    diag_ols: List[Dict[str, Any]] = []
    candidatos: List[Dict[str, Any]] = []
    n_arquivos = 0

    for arq in mats:
        h = int(re.search(r"h(\d+)__", arq.name).group(1))
        w = re.search(r"__(j\d+)\.", arq.name).group(1)
        mat = pd.read_parquet(arq)
        ativas = ativas_tab.loc[(ativas_tab["horizon"] == h) &
                                (ativas_tab["window"] == w) &
                                (ativas_tab["feature_ativa"] == 1), "feature"].tolist()
        ativas = [c for c in ativas if c in mat.columns]

        for alvo in alvos:
            ycol, ecol = alvo, "{}_elegivel".format(alvo)
            tr = mat[(mat["split_role"] == "train") & (mat[ecol] == 1)].dropna(subset=[ycol])
            va = mat[(mat["split_role"] == "validation") & (mat[ecol] == 1)].dropna(subset=[ycol])
            te = mat[(mat["split_role"] == "test") & (mat[ecol] == 1)].dropna(subset=[ycol])
            if tr.empty or te.empty:
                continue
            Xtr = tr[ativas].to_numpy(dtype="float64") if ativas else None
            Xva = va[ativas].to_numpy(dtype="float64") if ativas else None
            Xte = te[ativas].to_numpy(dtype="float64") if ativas else None
            ytr, yva = tr[ycol].to_numpy("float64"), va[ycol].to_numpy("float64")

            for modelo in a_rodar:
                ctx = {"window": w, "target": alvo, "horizon": h}
                info: Dict[str, Any] = {}
                est = None
                if modelo == "retorno_zero":
                    yhat = np.zeros(len(te))
                elif modelo == "media_historica_train_global":
                    yhat = np.full(len(te), float(ytr.mean()))
                elif modelo == "media_historica_train_por_fii":
                    yhat, sem = media_por_fii(tr[ycol], tr["FII"], te["FII"], minimo_fii)
                    for f, n in sem.items():
                        fallbacks.append({
                            "model": modelo, "target": alvo, "horizon": h, "window": w,
                            "FII": f, "n_obs_train_fii": int(n),
                            "minimo_exigido": minimo_fii, "y_pred": "NaN",
                            "fallback_aplicado": "NENHUM"})
                elif modelo == "ifix_lag_h":
                    yhat = ifix_lag_h(macro, te["week"], h)
                elif modelo in LINEARES:
                    if not ativas:
                        continue
                    yhat, info, est = ajustar_lineares(
                        modelo, Xtr, ytr, Xva, yva, Xte, grade, cd, candidatos, ctx)
                    if modelo == "ols":
                        diag_ols.append({"target": alvo, "horizon": h, "window": w,
                                         **{k: info[k] for k in
                                            ("rank_matrix", "n_features",
                                             "condition_number", "solver",
                                             "posto_deficiente")}})
                    else:
                        selecao.append({
                            "window": w, "target": alvo, "horizon": h, "model": modelo,
                            "alpha_estimador": info["alpha"],
                            "lambda_ridge": info.get("lambda_ridge"),
                            "l1_ratio": info["l1_ratio"],
                            "alpha_relativo_alpha_max": info.get(
                                "alpha_relativo_alpha_max"),
                            "alpha_max_train": info.get("alpha_max_train"),
                            "n_train": info.get("n_train"),
                            "validation_mse": info["validation_mse"],
                            "n_coef_nao_nulos": info["n_coef_nao_nulos"],
                            "n_iter": info.get("n_iter"),
                            "duality_gap": info.get("duality_gap"),
                            "convergiu": info.get("convergiu"),
                            "n_candidatos": info["n_candidatos"],
                            "n_candidatos_convergidos": info.get(
                                "n_candidatos_convergidos"),
                            "validation_mse_limite_assintotico": info.get(
                                "validation_mse_limite_assintotico"),
                            "diferenca_para_limite": info.get("diferenca_para_limite"),
                            "coef_norma_l2": info.get("coef_norma_l2"),
                            "n_coef_relevantes": info.get("n_coef_relevantes"),
                            "alpha_no_limite": info["alpha_no_limite"]})
                    if est is not None:
                        (MODELS / "11_{}__{}__h{}__{}.pkl".format(modelo, alvo, h, w)
                         ).write_bytes(pickle.dumps(est))
                else:
                    raise SystemExit("baseline não implementado: " + modelo)

                pred = pd.DataFrame({
                    "FII": te["FII"].values, "week": te["week"].values,
                    "target": alvo, "horizon": h, "window": w, "model": modelo,
                    "scenario": "R0-M", "split_role": "test",
                    "y_true": te[ycol].values, "y_pred": yhat,
                    "n_features_ativas": len(ativas)})
                if pred.duplicated(CHAVE).any():
                    raise SystemExit("chave duplicada em {} {} h{} {}".format(
                        modelo, alvo, h, w))
                if (pred["split_role"] != "test").any():
                    raise SystemExit("previsão fora do TEST")

                rel = ("outputs/predictions/11_pred__{}__{}__h{}__{}.parquet"
                       .format(modelo, alvo, h, w))
                pred.to_parquet(RAIZ / rel, index=False)
                n_arquivos += 1
                auditoria.append({
                    "model": modelo, "target": alvo, "horizon": h, "window": w,
                    "n_previsoes": len(pred),
                    "n_obs_validas": int(pred["y_pred"].notna().sum()),
                    "n_fundos": pred["FII"].nunique(),
                    "n_semanas": pred["week"].nunique(),
                    "n_features_ativas": len(ativas),
                    "n_obs_treino": len(tr), "n_obs_validacao": len(va)})
        print("  {} h={:<3} {}  ok".format(arq.name[:22], h, w))

    # Reexecução parcial: a auditoria consolidada tem de descrever TODOS os
    # modelos, não só os recalculados. Os demais são lidos dos parquets em disco.
    if somente:
        antiga = pd.read_csv(REPORTS / "11_auditoria_previsoes.csv")
        aud = pd.concat([antiga[~antiga["model"].isin(somente)],
                         pd.DataFrame(auditoria)], ignore_index=True)
        sel_antiga = pd.read_csv(REPORTS / "11_selecao_hiperparametros.csv")
        selecao = pd.concat([sel_antiga[~sel_antiga["model"].isin(somente)],
                             pd.DataFrame(selecao)], ignore_index=True)
        if not any(m in somente for m in ("media_historica_train_por_fii",)):
            fallbacks = pd.read_csv(REPORTS / "11_fallbacks_media_por_fii.csv")
        if "ols" not in somente:
            diag_ols = pd.read_csv(REPORTS / "11_diagnostico_ols.csv")
    else:
        aud = pd.DataFrame(auditoria)
        selecao = pd.DataFrame(selecao)
        fallbacks = pd.DataFrame(fallbacks)
        diag_ols = pd.DataFrame(diag_ols)
    aud = aud.sort_values(["model", "target", "horizon", "window"])
    aud.to_csv(REPORTS / "11_auditoria_previsoes.csv", index=False, encoding="utf-8")
    pd.DataFrame(selecao).to_csv(REPORTS / "11_selecao_hiperparametros.csv",
                                 index=False, encoding="utf-8")
    pd.DataFrame(fallbacks).to_csv(REPORTS / "11_fallbacks_media_por_fii.csv",
                                   index=False, encoding="utf-8")
    pd.DataFrame(diag_ols).to_csv(REPORTS / "11_diagnostico_ols.csv",
                                  index=False, encoding="utf-8")
    # Classificação científica declarada no config, nunca inferida aqui.
    classif = cfgmod.exigir(cfg, "modelos.classificacao")
    padrao = classif["padrao"]
    linhas_cl = []
    for m in baselines:
        c = classif.get(m, padrao)
        linhas_cl.append({"model": m, **c})
    pd.DataFrame(linhas_cl).to_csv(REPORTS / "11_classificacao_modelos.csv",
                                   index=False, encoding="utf-8")

    cand = pd.DataFrame(candidatos)
    if somente and (REPORTS / "11_candidatos_regularizacao.csv").exists():
        ant = pd.read_csv(REPORTS / "11_candidatos_regularizacao.csv")
        cand = pd.concat([ant[~ant["model"].isin(somente)], cand], ignore_index=True)
    cand.to_csv(REPORTS / "11_candidatos_regularizacao.csv", index=False,
                encoding="utf-8")

    nao_conv_sel = int((pd.DataFrame(selecao)["convergiu"] == 0).sum()) \
        if len(selecao) and "convergiu" in pd.DataFrame(selecao) else 0
    print("\n[1] Convergência")
    print("  candidatos avaliados            : {}".format(len(cand)))
    if len(cand):
        cd_only = cand[cand["model"].isin(["lasso", "elasticnet"])]
        if len(cd_only):
            print("  candidatos não convergidos     : {} de {} ({:.2f}%)".format(
                int((cd_only["convergiu"] == 0).sum()), len(cd_only),
                100 * (cd_only["convergiu"] == 0).mean()))
    print("  modelo selecionado sem convergir: {}".format(nao_conv_sel))
    if nao_conv_sel:
        raise SystemExit("modelo selecionado sem convergência.")

    saidas = {"outputs/reports/11_auditoria_previsoes.csv": len(aud),
              "outputs/reports/11_selecao_hiperparametros.csv": len(selecao),
              "outputs/reports/11_fallbacks_media_por_fii.csv": len(fallbacks),
              "outputs/reports/11_diagnostico_ols.csv": len(diag_ols),
              "outputs/reports/11_candidatos_regularizacao.csv": len(cand),
              "outputs/reports/11_classificacao_modelos.csv": len(linhas_cl)}
    manifesto = {
        "script": "11_treinar_linhas_referencia.py", "run_id": run_id,
        "python": sys.version.split()[0],
        "versoes": {"pandas": pd.__version__, "numpy": np.__version__},
        "parametros": {"referencia_principal": referencia, "baselines": baselines,
                       "minimo_obs_treino_por_fii": minimo_fii,
                       "grade_regularizacao": grade, "coordinate_descent": cd,
                       "reexecucao_parcial": somente or None, "targets": alvos},
        "entradas": {rel: sha256(RAIZ / rel) for rel in [
            "outputs/reports/10_features_ativas.csv",
            "data/processed/09_splits_walkforward.parquet",
            "data/processed/06_painel_macro.parquet", "config/config.yaml"]},
        "saidas": {rel: sha256(RAIZ / rel) for rel in saidas},
        "contagens": {"previsoes": int(aud["n_previsoes"].sum()),
                      "arquivos_previsao": n_arquivos,
                      "selecoes_hiperparametro": len(selecao),
                      "fallbacks_media_por_fii": len(fallbacks)},
        "segundos": round(time.time() - t0, 1),
    }
    mp = RAIZ / "logs" / "manifests" / \
        "11_treinar_linhas_referencia__{}.json".format(run_id)
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2, default=str),
                  encoding="utf-8")

    print("\n" + "=" * 58)
    print("  previsões : {} em {} arquivos".format(int(aud["n_previsoes"].sum()),
                                                   n_arquivos))
    print("  manifesto : {}".format(mp.name))
    print("  tempo     : {:.1f}s".format(time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
