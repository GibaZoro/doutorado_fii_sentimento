#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
17_testes_estatisticos_previsao.py — Diebold-Mariano, Newey-West e bootstrap.

CONTRATO (ver MANIFESTO_SCRIPTS.md, gerado de src/glaciano/manifesto.py)

  Entradas
    outputs/predictions/11_*.parquet
    outputs/predictions/12_*.parquet
    outputs/reports/11_classificacao_modelos.csv
    outputs/reports/12_classificacao_modelos.csv
    outputs/reports/13_metricas_oos.parquet
    data/processed/09_splits_walkforward.parquet
    config/config.yaml

  Saídas
    outputs/reports/17_diebold_mariano.parquet
    outputs/reports/17_newey_west.parquet
    outputs/reports/17_bootstrap.parquet
    outputs/reports/17_familias_hipoteses.csv
    logs/manifests/17_testes_estatisticos_previsao__<run_id>.json

  Consumidor: RM06

TODA A INFERÊNCIA NASCE AQUI: statistic, p_value, p_adjusted e IC. A RM06
consolida e nunca recalcula.

EXECUÇÃO EM CINCO FASES, NESTA ORDEM:

    1. carregar todas as comparações elegíveis
    2. executar os testes individuais
    3. formar as famílias de hipóteses conforme o config
    4. aplicar a correção múltipla DENTRO de cada família
    5. gravar

É PROIBIDO o fluxo testa-ajusta-grava por par: p_adjusted depende do conjunto a
que a hipótese pertence, e corrigir antes de conhecer a família produz número
errado com aparência de certo. A família precisa estar COMPLETA — 12 hipóteses —
antes de Holm tocar nela.

A UNIDADE TEMPORAL É A SEMANA. Ver glaciano.inferencia: aplicar DM às linhas
FII×semana seria pseudorreplicação.

NÃO EXECUTAR NO MAC — ver NAO_EXECUTAR_PIPELINE_AQUI.txt.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import numpy as np                                          # noqa: E402
import pandas as pd                                         # noqa: E402

from glaciano import config as cfgmod                       # noqa: E402
from glaciano import platform_utils as pu                       # noqa: E402
from glaciano import inferencia as inf                      # noqa: E402

REPORTS = RAIZ / "outputs" / "reports"
PREDICTIONS = RAIZ / "outputs" / "predictions"
CHAVE = ["target", "horizon", "model_a", "model_b"]


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def ram_gb() -> float:
    return pu.ram_peak_gb()


def carregar(modelo: str, target: str, h: int) -> pd.DataFrame:
    pref = "12_pred" if (PREDICTIONS / ("12_pred__%s__%s__h%d__j01.parquet"
                                        % (modelo, target, h))).exists() else "11_pred"
    fs = sorted(PREDICTIONS.glob("%s__%s__%s__h%d__j*.parquet" % (pref, modelo, target, h)))
    if not fs:
        raise SystemExit("sem previsões para %s %s h%d" % (modelo, target, h))
    return pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="Inferência sobre desempenho preditivo.")
    ap.add_argument("--replicacoes", type=int, default=0,
                    help="sobrescreve B só para diagnóstico; a análise usa o config")
    args = ap.parse_args()

    t0 = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    cfg = cfgmod.carregar(RAIZ / "config" / "config.yaml")
    ref = cfgmod.exigir(cfg, "inferencia.referencia")
    escopo = cfgmod.exigir(cfg, "inferencia.escopo_comparacoes")
    metrica = cfgmod.exigir(cfg, "avaliacao.metrica_principal")
    metodo = cfgmod.exigir(cfg, "inferencia.correcao_multiplas_comparacoes.metodo")
    familia_def = cfgmod.exigir(cfg, "inferencia.correcao_multiplas_comparacoes.familia")
    n_fam_esp = int(cfgmod.exigir(cfg,
                                  "inferencia.correcao_multiplas_comparacoes.n_familias"))
    n_hip_fam = int(cfgmod.exigir(
        cfg, "inferencia.correcao_multiplas_comparacoes.n_hipoteses_por_familia"))
    conf = float(cfgmod.exigir(cfg, "inferencia.nivel_confianca"))
    nrep = args.replicacoes or int(cfgmod.exigir(cfg, "inferencia.bootstrap_replicacoes"))
    alpha = round(1.0 - conf, 10)
    if escopo != "contra_referencia_principal":
        raise SystemExit("escopo %s não implementado" % escopo)
    if metodo != "holm":
        raise SystemExit("método de correção %s não implementado" % metodo)
    if familia_def != "target_x_horizonte":
        raise SystemExit("família %s não implementada" % familia_def)

    cls = pd.concat([pd.read_csv(REPORTS / "11_classificacao_modelos.csv"),
                     pd.read_csv(REPORTS / "12_classificacao_modelos.csv")],
                    ignore_index=True)
    admis = cls[cls.admissivel_comparacao_principal == 1].model.tolist()
    modelos = sorted(m for m in admis if m != ref)
    m13 = pd.read_parquet(REPORTS / "13_metricas_oos.parquet")
    alvos = sorted(m13.target.unique())
    horizontes = sorted(int(x) for x in m13.horizon.unique())

    print("17 · inferência sobre desempenho preditivo")
    print("  escopo %s | métrica %s | referência %s" % (escopo, metrica, ref))
    print("  %d modelos admissíveis não-referência × %d targets × %d horizontes = %d"
          % (len(modelos), len(alvos), len(horizontes),
             len(modelos) * len(alvos) * len(horizontes)))
    print("  Holm por %s | B=%d | confiança %.2f" % (familia_def, nrep, conf))

    # ---------------------------------------------------- FASE 1: elegíveis
    elegiveis = [(t, h, m) for t in alvos for h in horizontes for m in modelos]
    print("\n  FASE 1 · %d comparações elegíveis" % len(elegiveis))

    # ------------------------------------------- FASE 2: testes individuais
    print("  FASE 2 · testes individuais")
    dm_l, nw_l, bs_l = [], [], []
    cache_ref: Dict[Any, pd.DataFrame] = {}
    for i, (t, h, mod) in enumerate(elegiveis, 1):
        if (t, h) not in cache_ref:
            cache_ref[(t, h)] = carregar(ref, t, h)
        d, diag = inf.serie_dt(carregar(mod, t, h), cache_ref[(t, h)])
        if diag["semanas_duplicadas"] or not diag["ordem_temporal_estrita"]:
            raise SystemExit("série d_t inválida em %s %s h%d: %s" % (mod, t, h, diag))
        if diag["d_t_nao_finito"]:
            raise SystemExit("d_t não finito em %s %s h%d" % (mod, t, h))
        x = d.d_t.to_numpy("float64")
        r = inf.acf(x, min(30, max(2, len(x) - 2)))
        res = inf.diebold_mariano(x, horizonte=h)
        if res["status"] != "OK":
            raise SystemExit("DM falhou em %s %s h%d: %s" % (mod, t, h, res["status"]))

        pw = inf.politis_white_block_length(x)
        fallback = pw["status"] != "OK"
        b_fin = max(float(pw["block_length"]) if not fallback else float(h), float(h))
        # 17-R01: mesma convencao SHA-256 de seed_deterministica.
        seed_material = "|".join(
            str(v) for v in (20260907, "17", mod, t, h)
        )
        bootstrap_seed = int(
            hashlib.sha256(
                seed_material.encode("utf-8")
            ).hexdigest()[:8], 16
        )
        ic = inf.stationary_bootstrap_ic(
            x, b_fin, nrep, conf, seed=bootstrap_seed
        )

        base = {"target": t, "horizon": h, "model_a": mod, "model_b": ref}
        dm_l.append({**base, "loss": metrica, "statistic": res["hln_statistic"],
                     "p_value": res["hln_p_value"], "n_obs": res["n_obs"],
                     "d_medio": res["d_medio"], "variante": "harvey_leybourne_newbold",
                     "dm_sem_correcao_statistic": res["dm_statistic"],
                     "dm_sem_correcao_p_value": res["dm_p_value"],
                     "fator_hln": res["fator_hln"],
                     "n_obs_pareadas": diag["n_obs_pareadas"],
                     "acf1_dt": float(r[1]),
                     "correction_method": metodo, "alpha": alpha})
        nw_l.append({**base, "comparison": "%s_vs_%s" % (mod, ref),
                     "estimate": res["d_medio"],
                     "std_error": float(np.sqrt(res["variancia_longo_prazo"]
                                                / res["n_obs"])),
                     "statistic": res["dm_statistic"], "p_value": res["dm_p_value"],
                     "n_obs": res["n_obs"], "kernel": "bartlett",
                     "lag_automatico": res["lag_automatico"],
                     "lag": res["lag_newey_west"],
                     "correction_method": metodo, "alpha": alpha})
        bs_l.append({**base, "comparison": "%s_vs_%s" % (mod, ref), "metric": metrica,
                     "bootstrap_seed": bootstrap_seed,
                     **ic, "block_length_estimado": float(pw.get("block_length", np.nan)),
                     "block_length_final": b_fin, "fallback_block_length": fallback,
                     "block_length_method": "politis_white_automatic",
                     "n_obs": res["n_obs"],
                     "correction_method": metodo, "alpha": alpha})
        if i % 20 == 0:
            print("     %3d/%d · %.1f s" % (i, len(elegiveis), time.time() - t0))

    dm = pd.DataFrame(dm_l)
    nw = pd.DataFrame(nw_l)
    bs = pd.DataFrame(bs_l)

    # ------------------------------------------------- FASE 3: as famílias
    print("  FASE 3 · formando as famílias")
    dm["correction_family_id"] = dm.target + "__h" + dm.horizon.astype(str)
    nw["correction_family_id"] = dm.correction_family_id
    bs["correction_family_id"] = dm.correction_family_id
    fam = dm.groupby("correction_family_id").size()
    if len(fam) != n_fam_esp or not (fam == n_hip_fam).all():
        raise SystemExit(
            "famílias incompletas: %d famílias, tamanhos %s — Holm NÃO é aplicado "
            "sobre família incompleta" % (len(fam), sorted(set(fam))))
    print("     %d famílias × %d hipóteses, todas completas" % (len(fam), n_hip_fam))

    # --------------------------------- FASE 4: correção DENTRO de cada família
    print("  FASE 4 · Holm dentro de cada família")
    for d_ in (dm, nw):
        d_["p_adjusted"] = np.nan
        for fid, g in d_.groupby("correction_family_id"):
            d_.loc[g.index, "p_adjusted"] = inf.holm(g.p_value.values)
    dm["decision"] = np.where(dm.p_adjusted < alpha,
                              np.where(dm.statistic < 0, "modelo_melhor",
                                       "referencia_melhor"), "sem_evidencia")

    # ------------------------------------------------------- FASE 5: gravar
    print("  FASE 5 · gravando")
    fams = dm.groupby("correction_family_id").agg(
        target=("target", "first"), horizon=("horizon", "first"),
        n_hipoteses=("model_a", "size"),
        modelos=("model_a", lambda s: "|".join(sorted(s)))).reset_index()
    fams["correction_method"] = metodo
    fams["familia_definicao"] = familia_def
    fams["alpha"] = alpha

    for d_, nome in ((dm, "17_diebold_mariano.parquet"),
                     (nw, "17_newey_west.parquet"),
                     (bs, "17_bootstrap.parquet")):
        if d_.duplicated(CHAVE).any():
            raise SystemExit("chave duplicada em %s" % nome)
        d_.to_parquet(REPORTS / nome, index=False)
    fams.to_csv(REPORTS / "17_familias_hipoteses.csv", index=False)

    manifesto = {
        "script": "17_testes_estatisticos_previsao.py", "run_id": run_id,
        "hash_script": sha256(RAIZ / "scripts" / "17_testes_estatisticos_previsao.py"),
        "ambiente": "local", "backend": "cpu",
        "desenho_congelado": {
            "metrica_principal": metrica, "escopo": escopo, "referencia": ref,
            "unidade_temporal": "semana",
            "dm_principal": "harvey_leybourne_newbold",
            "dm_diagnostico": "diebold_mariano_sem_correcao",
            "newey_west": {"kernel": "bartlett", "lag_minimo": "horizonte_menos_um"},
            "correcao": metodo, "familia": familia_def, "alpha": alpha,
            "bootstrap": "stationary",
            "block_length_method": "politis_white_automatic",
            "replicacoes": nrep, "nivel_confianca": conf},
        "politica_semente_bootstrap": {
            "id": "17-R01",
            "origem": "convencao herdada de seed_deterministica",
            "seed_base": 20260907,
            "algoritmo": "sha256_primeiros_8_hex",
            "material": "20260907|17|{model}|{target}|{horizon}",
            "n_sementes_esperadas": 120,
            "registro": "17_bootstrap.parquet:bootstrap_seed",
            "usa_hash_python": False
        },
        "cinco_fases": "carregar elegíveis · testar · formar famílias · corrigir "
                       "dentro da família · gravar. Holm nunca toca família incompleta.",
        "contagens": {
            "hipoteses": int(len(dm)), "familias": int(len(fams)),
            "hipoteses_por_familia": int(n_hip_fam),
            "modelos_admissiveis": len(admis),
            "modelos_comparados": len(modelos),
            "p_adjusted_ausente": int(dm.p_adjusted.isna().sum()),
            "fallback_block_length": int(bs.fallback_block_length.sum()),
            "d_t_nao_finito": 0},
        "distribuicoes": {
            "lag_newey_west": nw.lag.value_counts().sort_index().to_dict(),
            "block_length_final": {
                "min": float(bs.block_length_final.min()),
                "mediana": float(bs.block_length_final.median()),
                "max": float(bs.block_length_final.max())},
            "acf1_dt": {"min": float(dm.acf1_dt.min()),
                        "mediana": float(dm.acf1_dt.median()),
                        "max": float(dm.acf1_dt.max())}},
        "versoes": {m: __import__(m).__version__ for m in
                    ("numpy", "pandas", "scipy", "pyarrow")},
        "recursos": {"tempo_s": round(time.time() - t0, 1),
                     "ram_pico_gb": round(ram_gb(), 2),
                     "uso_de_infraestrutura_paga": False, "custo_externo_usd": 0.0},
        "hashes_artefatos": {n: sha256(REPORTS / n) for n in (
            "17_diebold_mariano.parquet", "17_newey_west.parquet",
            "17_bootstrap.parquet", "17_familias_hipoteses.csv")},
    }
    mp = RAIZ / "logs" / "manifests" / ("17_testes_estatisticos_previsao__%s.json" % run_id)
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2, default=str),
                  encoding="utf-8")

    print("\n  hipóteses %d · famílias %d · p_adjusted ausente %d · fallback %d"
          % (len(dm), len(fams), int(dm.p_adjusted.isna().sum()),
             int(bs.fallback_block_length.sum())))
    print("  tempo %.1f s · RAM %.2f GB · manifesto %s"
          % (time.time() - t0, ram_gb(), mp.name))
    return 0


if __name__ == "__main__":
    sys.exit(main())
