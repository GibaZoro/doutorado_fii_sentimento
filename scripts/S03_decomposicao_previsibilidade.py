#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
S03_decomposicao_previsibilidade.py — ETAPA 1 da camada secundária da Fase 5.

Decomposição NÍVEL x DISPERSÃO x CORRELAÇÃO do erro quadrático, sobre as
previsões OOS já congeladas.

PERGUNTA: por que um modelo pode ter RankIC positivo e, ao mesmo tempo, MSE e
R2_OOS ruins? "Acertam a ordem e erram a escala" é hipótese interpretativa. Este
script a demonstra ou a derruba — e, na execução de 10/09/2026, a DERRUBOU: o
termo de nível responde por 0,005% do MSE mediano, e a dispersão por 76,9%.

    MSE = (mu_y - mu_yhat)^2 + (sigma_y - sigma_yhat)^2 + 2 sigma_y sigma_yhat (1 - rho)
          \\________________/   \\____________________/   \\_________________________/
                 NÍVEL                 DISPERSÃO            CORRELAÇÃO / COVARIÂNCIA

INCIDENTE S03-I01 — o terceiro termo NÃO é "ordenação". Ele mede desacordo por
CORRELAÇÃO LINEAR de Pearson entre y e y_hat, agrupada no painel inteiro. O
RankIC é Spearman TRANSVERSAL SEMANAL, calculado dentro de cada semana entre
FIIs: outra grandeza, outro estimando, outra unidade. Chamar o terceiro termo de
ordenação faria a decomposição parecer explicar o RankIC, que ela não explica —
por isso o RankIC entra aqui como coluna SEPARADA, jamais como termo.

EVIDÊNCIA DE ENCOLHIMENTO é `dispersion_ratio = sd_pred / sd_y < 1`, e só ela.
`calibration_slope < 1` NÃO serve: o slope é cov/var_pred, ou seja rho vezes
sd_y/sd_pred, e portanto depende ao mesmo tempo da correlação e da razão de
dispersões. Com rho perto de zero o slope fica pequeno por razão diferente de
encolhimento.

A identidade é EXATA quando todos os momentos usam a mesma convenção. Aqui:
momentos populacionais (ddof = 0) sobre o MESMO conjunto de observações, e MSE
como média dos erros ao quadrado. A reconciliação é exigida, não presumida.

NÃO RECALIBRA. Recalibrar seria produzir um modelo novo depois de ver o erro.
NÃO FAZ INFERÊNCIA. Isso é o S02.
NÃO MODIFICA O ESTIMANDO DO RankIC — apenas agrega o que o 13 já gravou.

Escopo principal: 13 modelos cientificamente admissíveis x 2 targets x 5
horizontes = 130 células. O OLS fica FORA: o 11 registrou 74 de 94 ajustes com
posto deficiente e condition number mediano de 1,5e18, e o 13 já o marca com
admissivel_comparacao_principal = False. Ele permanece no arquivo por janela
com marcação própria, para auditoria, e nunca entra em agregado principal.

Camada secundária pós-hoc. Lê previsões congeladas; não escreve em nada das
Fases 1 a 4.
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

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import numpy as np                                          # noqa: E402
import pandas as pd                                         # noqa: E402

REPORTS = RAIZ / "outputs" / "reports"
PRED = RAIZ / "outputs" / "predictions"

DIAGNOSTICO = {"ols"}          # fora do escopo principal, preservado no arquivo
TOL_RECONC = 1e-9              # declarada ANTES de ver os resíduos da identidade


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def decompor(y: np.ndarray, p: np.ndarray) -> dict:
    """
    Momentos e decomposição sobre um conjunto de pares finitos.

    Convenção única: ddof = 0 em desvio e covariância, MSE como média dos erros
    ao quadrado. Misturar ddof entre os termos quebraria a identidade por uma
    quantidade pequena e plausível — exatamente o tipo de erro que passa por
    inspeção visual.
    """
    n = len(y)
    my, mp = float(y.mean()), float(p.mean())
    sy, sp = float(y.std(ddof=0)), float(p.std(ddof=0))
    bias = my - mp
    mse = float(np.mean((y - p) ** 2))
    cov = float(np.mean((y - my) * (p - mp)))
    rho = cov / (sy * sp) if sy > 0 and sp > 0 else np.nan

    t_nivel = bias ** 2
    t_disp = (sy - sp) ** 2
    t_ord = 2 * sy * sp * (1 - rho) if np.isfinite(rho) else np.nan
    # com sp = 0 a correlação é indefinida, mas a identidade continua fechando:
    # MSE = bias^2 + sy^2. O termo de correlação recebe o resíduo por construção
    # algébrica, não por ajuste numérico.
    if not np.isfinite(t_ord):
        t_ord = mse - t_nivel - t_disp

    constante = sp == 0.0
    if constante:
        slope, intercept = np.nan, np.nan
    else:
        slope = cov / (sp ** 2)
        intercept = my - slope * mp

    return {
        "n_obs": n, "mean_y": my, "mean_pred": mp, "bias": bias,
        "bias_squared": t_nivel, "sd_y": sy, "sd_pred": sp,
        "dispersion_ratio": sp / sy if sy > 0 else np.nan,
        "covariance": cov, "pearson_r": rho,
        "calibration_slope": slope, "calibration_intercept": intercept,
        "mse": mse,
        "termo_nivel": t_nivel, "termo_dispersao": t_disp, "termo_correlacao": t_ord,
        "soma_termos": t_nivel + t_disp + t_ord,
        "residuo_identidade": mse - (t_nivel + t_disp + t_ord),
        "status": "PREDICAO_CONSTANTE" if constante else "OK",
    }


def main() -> int:
    argparse.ArgumentParser(description="Decomposicao nivel x dispersao x correlacao.").parse_args()
    t0 = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    arquivos = sorted(PRED.glob("1[12]_pred__*.parquet"))
    print("S03 · decomposição da previsibilidade | %d arquivos de previsão"
          % len(arquivos))
    rx = re.compile(r"1[12]_pred__(.+?)__(.+?)__h(\d+)__(j\d+)\.parquet$")

    por_janela, bruto = [], []
    for f in arquivos:
        m = rx.search(f.name)
        if not m:
            raise SystemExit("nome fora do padrão: %s" % f.name)
        modelo, target, h, jan = m.group(1), m.group(2), int(m.group(3)), m.group(4)
        d = pd.read_parquet(f, columns=["FII", "week", "split_role", "y_true", "y_pred"])
        d = d[d.split_role == "test"]
        ok = np.isfinite(d.y_true) & np.isfinite(d.y_pred)
        n_esp, n_fin = len(d), int(ok.sum())
        d = d[ok]
        if n_fin == 0:
            por_janela.append({"model": modelo, "target": target, "horizon": h,
                               "window": jan, "n_obs_esperadas": n_esp, "n_obs": 0,
                               "status": "SEM_SUPORTE_FINITO"})
            continue
        r = decompor(d.y_true.to_numpy(float), d.y_pred.to_numpy(float))
        por_janela.append({"model": modelo, "target": target, "horizon": h,
                           "window": jan, "n_obs_esperadas": n_esp,
                           "n_obs_nao_finitas": n_esp - n_fin, **r})
        b = d[["FII", "week", "y_true", "y_pred"]].copy()
        b["model"], b["target"], b["horizon"] = modelo, target, h
        bruto.append(b)

    jw = pd.DataFrame(por_janela)
    todos = pd.concat(bruto, ignore_index=True)

    # ---- células: união das janelas, e a ausência de duplicação é PROVADA
    chave = ["model", "target", "horizon"]
    dup = todos.duplicated(chave + ["FII", "week"]).sum()
    if dup:
        raise SystemExit("união das janelas duplicaria %d observações FII x semana"
                         % dup)
    linhas = []
    for (mo, tg, h), g in todos.groupby(chave):
        r = decompor(g.y_true.to_numpy(float), g.y_pred.to_numpy(float))
        linhas.append({"model": mo, "target": tg, "horizon": h,
                       "n_janelas": int(jw[(jw.model == mo) & (jw.target == tg)
                                           & (jw.horizon == h)].window.nunique()),
                       **r})
    cel = pd.DataFrame(linhas)
    for d in (jw, cel):
        d["escopo"] = np.where(d.model.isin(DIAGNOSTICO), "DIAGNOSTICO", "PRINCIPAL")

    # ---- RankIC já gravado pelo 13, sem alterar o estimando
    met = pd.read_parquet(REPORTS / "13_metricas_oos.parquet")
    ric = (met[(met.metric == "rankic") & (met.status_metrica == "OK")
               & met.admissivel_comparacao_principal]
           .groupby(chave).value.mean().rename("rankic_medio").reset_index())
    cel = cel.merge(ric, on=chave, how="left")

    # ------------------------------------------------------------- travas
    erros = []
    p = cel[cel.escopo == "PRINCIPAL"]
    if len(p) != 130:
        erros.append("células principais = %d, esperado 130" % len(p))
    if p.model.nunique() != 13:
        erros.append("modelos principais = %d, esperado 13" % p.model.nunique())
    if set(p.model) & DIAGNOSTICO:
        erros.append("modelo diagnóstico dentro do escopo principal")
    for nome, d in (("janela", jw[jw.n_obs > 0]), ("célula", cel)):
        res = d.residuo_identidade.abs() / d.mse.clip(lower=1e-300)
        if (res > TOL_RECONC).any():
            erros.append("identidade não fecha em %d unidades de %s (máx rel %.3e)"
                         % (int((res > TOL_RECONC).sum()), nome, res.max()))
    cst = pd.concat([jw[jw.get("status", "") == "PREDICAO_CONSTANTE"],
                     cel[cel.status == "PREDICAO_CONSTANTE"]])
    if len(cst) and not cst.calibration_slope.isna().all():
        erros.append("slope forçado com predição constante")
    if cel[cel.status == "OK"].calibration_slope.isna().any():
        erros.append("slope NaN sem predição constante")
    if (cel.termo_nivel < 0).any() or (cel.termo_dispersao < 0).any():
        erros.append("termo de nível ou dispersão negativo")
    if erros:
        raise SystemExit("travas violadas: %s" % erros)

    jw.to_parquet(REPORTS / "S03_decomposicao_por_janela.parquet", index=False)
    cel.to_parquet(REPORTS / "S03_decomposicao_por_celula.parquet", index=False)

    manifesto = {
        "script": "S03_decomposicao_previsibilidade.py", "run_id": run_id,
        "etapa": "ETAPA 1 da camada secundaria da Fase 5",
        "pre_especificado": False, "natureza": "analise_secundaria_pos_hoc",
        "reabre_congelamento": False, "reabre_fases_1_a_4": False,
        "hash_script": sha256(RAIZ / "scripts" / "S03_decomposicao_previsibilidade.py"),
        "matriz_literatura_sha256": sha256(
            REPORTS / "fase5_matriz_literatura_protocolos.csv"),
        "convencao_de_momentos": "ddof = 0 em todos os termos; MSE como media dos erros ao quadrado",
        "tolerancia_de_reconciliacao_declarada_antes": TOL_RECONC,
        "recalibra_previsao": False, "faz_inferencia": False,
        "altera_estimando_do_rankic": False,
        "modelos_diagnosticos_fora_do_principal": sorted(DIAGNOSTICO),
        "contagens": {
            "arquivos_de_previsao": len(arquivos),
            "linhas_por_janela": int(len(jw)),
            "celulas": int(len(cel)),
            "celulas_principais": int(len(p)),
            "modelos_principais": int(p.model.nunique()),
            "obs_utilizadas": int(len(todos)),
            "status_por_celula": cel.status.value_counts().to_dict()},
        "identidade": {
            "residuo_relativo_max_celula": float(
                (cel.residuo_identidade.abs() / cel.mse.clip(lower=1e-300)).max()),
            "residuo_relativo_max_janela": float(
                (jw[jw.n_obs > 0].residuo_identidade.abs()
                 / jw[jw.n_obs > 0].mse.clip(lower=1e-300)).max())},
        "versoes": {m: __import__(m).__version__ for m in ("numpy", "pandas", "pyarrow")},
        "recursos": {"tempo_s": round(time.time() - t0, 1),
                     "uso_de_infraestrutura_paga": False, "custo_externo_usd": 0.0},
        "hashes_artefatos": {n: sha256(REPORTS / n) for n in (
            "S03_decomposicao_por_janela.parquet",
            "S03_decomposicao_por_celula.parquet")},
    }
    mp = RAIZ / "logs" / "manifests" / ("S03_decomposicao_previsibilidade__%s.json" % run_id)
    mp.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2, default=str),
                  encoding="utf-8")
    print("  janelas %d · células %d (principais %d) · obs %d · %.1f s"
          % (len(jw), len(cel), len(p), len(todos), time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
