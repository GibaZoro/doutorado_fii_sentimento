#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
15_explicabilidade_shap.py — SHAP global, temporal e por horizonte.

CONTRATO (ver MANIFESTO_SCRIPTS.md, gerado de src/glaciano/manifesto.py)

  Saídas
    outputs/reports/15_shap_valores/15_shap_valores__<fam>__<tgt>__h<H>__<jan>.parquet
    outputs/reports/15_shap_valores_manifest.csv
    outputs/reports/15_shap_global.parquet
    outputs/reports/15_shap_janela.parquet
    outputs/reports/15_shap_sinal.parquet
    outputs/reports/15_linhagem_features_completa.csv
    outputs/reports/15_incidentes.json
    logs/manifests/15_explicabilidade_shap__<run_id>.json

  Consumidores: 16, 22, RM05

TRÊS FINALISTAS CONGELADOS EX ANTE — xgboost, catboost, lightgbm — escolhidos SÓ
pela VALIDATION do 12. São 94 células cada, 282 modelos.

TreeSHAP NATIVO de cada biblioteca, não a biblioteca `shap`: evita acrescentar
dependência ao ambiente congelado, e os três caminhos são TreeSHAP de verdade.
Cair num explainer genérico seria problema de implementação, não detalhe — por
isso o caminho efetivo é REGISTRADO por família.

`top_k` NÃO participa deste script. SHAP é calculado para TODAS as features
ativas; K=10, 20 e 50 pertencem ao 16.

LINHAGEM pela hierarquia fechada no 15-I01, toda por igualdade exata:
07.feature → 07.source_variable residual → catálogo declarativo → FAIL.

TOLERÂNCIA DE ADITIVIDADE DECLARADA ANTES DA AUDITORIA, por dtype. Ajustar
tolerância depois de ver os erros seria escolher o resultado.

NÃO EXECUTAR NO MAC — ver NAO_EXECUTAR_PIPELINE_AQUI.txt.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pickle
import re
import subprocess
import sys
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import numpy as np                                          # noqa: E402
import pandas as pd                                         # noqa: E402

from glaciano import blocos as B                            # noqa: E402
from glaciano import config as cfgmod                       # noqa: E402
from glaciano import platform_utils as pu                       # noqa: E402

warnings.filterwarnings("ignore")
PROCESSED = RAIZ / "data" / "processed"
REPORTS = RAIZ / "outputs" / "reports"
MODELS = RAIZ / "models"
PARTICOES = REPORTS / "15_shap_valores"
ESTADO = RAIZ / "logs" / "estado_15"

# Declarada ANTES de qualquer medição. float32 acumula erro relativo maior na
# soma de centenas de contribuições; float64 exige tolerância bem mais estreita.
TOLERANCIA = {"float32": 1e-4, "float64": 1e-10}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def hash_lista(xs: List[str]) -> str:
    return hashlib.sha256("|".join(xs).encode("utf-8")).hexdigest()


def ram_gb() -> float:
    return pu.ram_peak_gb()


def vram_mib() -> int:
    try:
        o = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            text=True)
        return int(o.strip().split("\n")[0])
    except Exception:
        return -1


def shap_nativo(fam: str, modelo, X: np.ndarray, features: List[str]):
    """TreeSHAP pelo caminho nativo da biblioteca. Devolve (valores, base, caminho)."""
    if fam == "xgboost":
        import xgboost as xgb
        sv = modelo.get_booster().predict(
            xgb.DMatrix(X, feature_names=features), pred_contribs=True)
        return sv[:, :-1], sv[:, -1], "xgboost.Booster.predict(pred_contribs=True)"
    if fam == "lightgbm":
        sv = modelo.predict(X, pred_contrib=True)
        return sv[:, :-1], sv[:, -1], "lightgbm.Booster.predict(pred_contrib=True)"
    if fam == "catboost":
        import catboost as cb
        sv = modelo.get_feature_importance(cb.Pool(X), type="ShapValues")
        return (sv[:, :-1], sv[:, -1],
                "catboost.get_feature_importance(type='ShapValues')")
    raise SystemExit("família sem caminho TreeSHAP nativo: %s" % fam)


def main() -> int:
    ap = argparse.ArgumentParser(description="SHAP dos modelos finalistas.")
    ap.add_argument("--somente-celula", default="", help="target:horizon:window")
    args = ap.parse_args()

    t0 = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    cfg = cfgmod.carregar(RAIZ / "config" / "config.yaml")
    fin = cfgmod.exigir(cfg, "modelos.criterios_selecao_finalistas")
    familias = list(fin["finalistas"])
    if fin["fonte"] != "validation_12":
        raise SystemExit("fonte dos finalistas != validation_12")
    PARTICOES.mkdir(parents=True, exist_ok=True)
    ESTADO.mkdir(parents=True, exist_ok=True)

    ativas_tab = pd.read_csv(REPORTS / "10_features_ativas.csv")
    config_12 = pd.read_csv(REPORTS / "12_config_execucao.csv")
    chaves_12 = ["model", "target", "horizon", "window"]
    if config_12.duplicated(chaves_12).any():
        raise SystemExit("15-I03: configuracoes duplicadas no 12")
    lin = B.linhagem_completa(RAIZ, cfg, sorted(ativas_tab.feature.unique()))
    lin.to_csv(REPORTS / "15_linhagem_features_completa.csv", index=False)
    linmap = lin.set_index("feature")
    print("15 · SHAP dos finalistas: %s" % ", ".join(familias))
    print("  linhagem: %d features | %s"
          % (len(lin), lin.lineage_method.value_counts().to_dict()))

    mats = sorted(PROCESSED.glob("10_matriz__h*__j*.parquet"))
    combos = [(int(re.search(r"h(\d+)__", m.name).group(1)),
               re.search(r"__(j\d+)\.", m.name).group(1)) for m in mats]
    alvos = [cfgmod.exigir(cfg, "targets.primario")] + \
        list(cfgmod.exigir(cfg, "targets.secundarios"))
    if args.somente_celula:
        t_, h_, w_ = args.somente_celula.split(":")
        combos = [(int(h_), w_)]
        alvos = [t_]

    manif, glob_l, jan_l, sinal_l = [], [], [], []
    n_valores = 0
    for h, w in combos:
        mat = pd.read_parquet(PROCESSED / ("10_matriz__h%d__%s.parquet" % (h, w)))
        ativas = sorted(ativas_tab[(ativas_tab.horizon == h) &
                                   (ativas_tab.window == w) &
                                   (ativas_tab.feature_ativa == 1)].feature)
        ativas = [f for f in ativas if f in mat.columns]
        universo_ativas = set(ativas)
        for alvo in alvos:
            ordens_12 = {}
            for fam in familias:
                rec = config_12.loc[
                    config_12.model.eq(fam)
                    & config_12.target.eq(alvo)
                    & config_12.horizon.eq(h)
                    & config_12.window.eq(w)
                ]
                if len(rec) != 1:
                    raise SystemExit(
                        "15-I03: configuracao ausente/duplicada: "
                        + str((fam, alvo, h, w)))
                ordem = str(rec.iloc[0].features_ativas).split("|")
                if (len(ordem) != int(rec.iloc[0].n_features_ativas)
                        or len(ordem) != len(set(ordem))
                        or set(ordem) != universo_ativas):
                    raise SystemExit(
                        "15-I03: features incompativeis: "
                        + str((fam, alvo, h, w)))
                ordens_12[fam] = ordem
            if any(ordens_12[fam] != ordens_12[familias[0]]
                   for fam in familias[1:]):
                raise SystemExit(
                    "15-I03: ordem diferente entre finalistas: "
                    + str((alvo, h, w)))
            ativas = ordens_12[familias[0]]
            fh, foh = hash_lista(sorted(ativas)), hash_lista(ativas)
            ec = alvo + "_elegivel"
            te = mat[(mat.split_role == "test") & (mat[ec] == 1)].dropna(subset=[alvo])
            X = te[ativas].to_numpy("float32")
            for fam in familias:
                fmod = MODELS / ("12_%s__%s__h%d__%s.pkl" % (fam, alvo, h, w))
                if not fmod.exists():
                    raise SystemExit("modelo ausente: %s" % fmod.name)
                m = pickle.load(open(fmod, "rb"))
                sv, base, caminho = shap_nativo(fam, m, X, ativas)
                if sv.shape != (len(X), len(ativas)):
                    raise SystemExit("dimensão SHAP %s != %s em %s"
                                     % (sv.shape, (len(X), len(ativas)), fmod.name))
                if not np.isfinite(sv).all():
                    raise SystemExit("NaN/Inf em SHAP: %s" % fmod.name)

                dt = str(sv.dtype)
                tol = TOLERANCIA.get(dt, TOLERANCIA["float32"])
                err = float(np.abs(base + sv.sum(axis=1) - m.predict(X)).max())
                # VIOLAÇÃO É STATUS, NÃO INTERRUPÇÃO. A tolerância foi declarada
                # antes e não muda; a unidade é preservada em bruto para
                # auditoria e fica FORA dos agregados científicos. Nunca é
                # apagada em silêncio nem promovida a válida — 15-I02.
                valida = err <= tol
                status_ad = "OK" if valida else "VIOLA_TOLERANCIA_PREESPECIFICADA"

                # PARTIÇÃO WIDE, com as chaves canônicas da observação.
                part = pd.DataFrame(sv, columns=ativas)
                part.insert(0, "expected_value", base)
                part.insert(0, "week", te["week"].values)
                part.insert(0, "FII", te["FII"].values)
                part["status_aditividade"] = status_ad
                part["valida_para_agregacao"] = bool(valida)
                nome = ("15_shap_valores__%s__%s__h%d__%s.parquet" % (fam, alvo, h, w))
                part.to_parquet(PARTICOES / nome, index=False)
                n_valores += sv.size
                if not valida:
                    print("     %s · %s: %.3e > %.1e — FORA dos agregados"
                          % (status_ad, nome, err, tol))

                # AGREGADOS CALCULADOS DA PARTIÇÃO GRAVADA, não do array em
                # memória: a reconciliação bruto↔agregado passa a ser garantida
                # por construção, não verificada depois.
                if valida:
                    lido = pd.read_parquet(PARTICOES / nome, columns=ativas).to_numpy()
                    jan_l.append(pd.DataFrame({
                        "target": alvo, "horizon": h, "window": w, "model": fam,
                        "feature": ativas,
                        "mean_abs_shap": np.abs(lido).mean(axis=0),
                        "mean_shap": lido.mean(axis=0),
                        "median_shap": np.median(lido, axis=0),
                        "positive_share": (lido > 0).mean(axis=0),
                        "negative_share": (lido < 0).mean(axis=0),
                        "n_obs": len(X)}))
                manif.append({
                    "familia": fam, "target": alvo, "horizonte": h, "janela": w,
                    "arquivo": nome, "sha256": sha256(PARTICOES / nome),
                    "bytes": (PARTICOES / nome).stat().st_size,
                    "n_obs": int(len(X)), "n_features": len(ativas),
                    "n_shap_values": int(sv.size), "dtype": dt,
                    "feature_hash": fh, "feature_order_hash": foh,
                    "modelo_origem": fmod.name, "sha256_modelo": sha256(fmod),
                    "backend_shap": caminho,
                    "max_abs_error_aditividade": err,
                    "tolerancia": tol, "status_aditividade": status_ad,
                    "valida_para_agregacao": bool(valida)})
        print("  h=%-3d %s · %d modelos · %.1f s" % (h, w, len(alvos) * len(familias),
                                                     time.time() - t0))

    jan = pd.concat(jan_l, ignore_index=True)
    jan = jan.merge(linmap[["source_variable", "source_block", "transformation"]],
                    left_on="feature", right_index=True, how="left")
    if jan.source_block.isna().any():
        raise SystemExit("linhagem órfã no produto do 15")
    jan["dominant_sign"] = np.where(jan.positive_share > jan.negative_share, 1,
                                    np.where(jan.negative_share > jan.positive_share,
                                             -1, 0))
    jan["rank"] = jan.groupby(["target", "horizon", "window", "model"]) \
        .mean_abs_shap.rank(ascending=False, method="first")

    g = jan.groupby(["target", "horizon", "model", "feature", "source_variable",
                     "source_block"], as_index=False).agg(
        mean_abs_shap=("mean_abs_shap", "mean"), mean_shap=("mean_shap", "mean"),
        n_obs=("n_obs", "sum"), n_windows=("window", "nunique"))
    g["rank"] = g.groupby(["target", "horizon", "model"]).mean_abs_shap.rank(
        ascending=False, method="first")

    # COBERTURA DE JANELAS por célula. Sem isto, uma agregação parcial — como a
    # de qualquer familia, feita sobre menos janelas devido a uma violacao
    # observada de aditividade, pareceria completa. A coluna n_windows e POR
    # FEATURE e varia conforme onde cada feature esteve ativa; não responde
    # cobertura de célula.
    _mf = pd.DataFrame(manif)
    cob = _mf.groupby(["target", "horizonte", "familia"]).agg(
        n_janelas_esperadas=("janela", "nunique"),
        n_janelas_validas=("valida_para_agregacao", "sum")).reset_index().rename(
        columns={"horizonte": "horizon", "familia": "model"})
    _exc = _mf[~_mf.valida_para_agregacao].groupby(
        ["target", "horizonte", "familia"]).janela.apply(
        lambda s: "|".join(sorted(s))).reset_index().rename(
        columns={"horizonte": "horizon", "familia": "model",
                 "janela": "janelas_excluidas"})
    cob = cob.merge(_exc, on=["target", "horizon", "model"], how="left")
    cob["janelas_excluidas"] = cob.janelas_excluidas.fillna("")
    cob["cobertura_janelas"] = (cob.n_janelas_validas.astype(str) + "/"
                                + cob.n_janelas_esperadas.astype(str))
    _ok = cob.n_janelas_validas == cob.n_janelas_esperadas
    cob["status_agregacao"] = _ok.map({True: "COMPLETA",
                                       False: "PARCIAL_POR_ADITIVIDADE"})
    cob["motivo_agregacao_parcial"] = _ok.map({True: "", False: "15-I02"})
    g = g.merge(cob, on=["target", "horizon", "model"], how="left")
    if g.status_agregacao.isna().any():
        raise SystemExit("célula sem metadado de cobertura de janelas")

    sinal = jan[["target", "horizon", "window", "model", "feature", "source_variable",
                 "source_block", "mean_shap", "median_shap", "positive_share",
                 "negative_share", "dominant_sign"]].copy()

    jan.to_parquet(REPORTS / "15_shap_janela.parquet", index=False)
    g.to_parquet(REPORTS / "15_shap_global.parquet", index=False)
    sinal.to_parquet(REPORTS / "15_shap_sinal.parquet", index=False)
    mf = pd.DataFrame(manif)
    mf.to_csv(REPORTS / "15_shap_valores_manifest.csv", index=False)


    # Incidentes derivados exclusivamente desta execucao.
    colunas_incidentes = [
        "familia", "target", "horizonte", "janela",
        "max_abs_error_aditividade", "tolerancia",
        "status_aditividade"
    ]

    incidentes_aditividade = mf.loc[
        ~mf.valida_para_agregacao, colunas_incidentes
    ].to_dict("records")

    registro_incidentes = {
        "politica": "15-I02",
        "quantidade": len(incidentes_aditividade),
        "ocorrencias": incidentes_aditividade,
        "decisao": (
            "Preservar particao bruta e excluir dos agregados "
            "quando a tolerancia preespecificada for violada. "
            "Nao modificar tolerancias nem retreinar modelos."
        )
    }

    (REPORTS / "15_incidentes.json").write_text(
        json.dumps(
            registro_incidentes,
            ensure_ascii=False,
            indent=2,
            default=str
        ),
        encoding="utf-8"
    )

    # Identificacao do hardware local.
    # A presenca da GPU nao comprova que TreeSHAP a utilizou.
    try:
        gpu_detectada = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=name",
                "--format=csv,noheader"
            ],
            text=True
        ).strip().splitlines()[0]
    except Exception:
        gpu_detectada = "NAO_IDENTIFICADA"

    manifesto = {
        "script": "15_explicabilidade_shap.py", "run_id": run_id,
        "hash_script": sha256(RAIZ / "scripts" / "15_explicabilidade_shap.py"),
        "backend": "execucao_local", "gpu_detectada": gpu_detectada, "dispositivo_treeshap": "NAO_AUDITADO",
        "finalistas": familias, "fonte_dos_finalistas": "VALIDATION do 12",
        "top_k_usado_no_calculo": False,
        "tolerancia_aditividade_declarada_antes": TOLERANCIA,
        "shap_backend_por_familia": mf.groupby("familia").backend_shap.first().to_dict(),
        "politica_incidentes_aditividade": "15-I02",
        "incidentes_aditividade": registro_incidentes,
        "contagens": {
            "modelos": int(len(mf)), "por_familia": mf.familia.value_counts().to_dict(),
            "admissiveis_para_agregacao": int(mf.valida_para_agregacao.sum()),
            "viola_tolerancia": int((~mf.valida_para_agregacao).sum()),
            "particoes": int(len(mf)), "n_shap_values": int(n_valores),
            "bytes_particoes": int(mf.bytes.sum()),
            "nan_inf": 0, "dimensao_incorreta": 0,
            "aditividade_max": float(mf.max_abs_error_aditividade.max()),
            "linhagem": lin.lineage_method.value_counts().to_dict(),
            "linhagem_orfa": 0, "linhagem_multibloco": 0},
        "versoes": {m: __import__(m).__version__ for m in
                    ("numpy", "pandas", "xgboost", "lightgbm", "catboost")},
        "recursos": {"tempo_s": round(time.time() - t0, 1),
                     "ram_pico_gb": round(ram_gb(), 2), "vram_mib": vram_mib(),
                     "uso_de_infraestrutura_paga": False, "custo_externo_usd": 0.0},
        "hashes_artefatos": {n: sha256(REPORTS / n) for n in (
            "15_shap_global.parquet", "15_shap_janela.parquet",
            "15_shap_sinal.parquet", "15_shap_valores_manifest.csv",
            "15_linhagem_features_completa.csv",
            "15_incidentes.json")},
    }
    mp = RAIZ / "logs" / "manifests" / ("15_explicabilidade_shap__%s.json" % run_id)
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2, default=str),
                  encoding="utf-8")
    print("\n  %d partições · %.2e valores · %.2f GB · aditividade máx %.3e"
          % (len(mf), n_valores, mf.bytes.sum() / 1e9,
             mf.max_abs_error_aditividade.max()))
    print("  tempo %.1f s · RAM %.2f GB · VRAM %d MiB · manifesto %s"
          % (time.time() - t0, ram_gb(), vram_mib(), mp.name))
    return 0


if __name__ == "__main__":
    sys.exit(main())
