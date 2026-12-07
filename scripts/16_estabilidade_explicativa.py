#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
16_estabilidade_explicativa.py — Jaccard, correlação de rankings e sinal.

CONTRATO (ver MANIFESTO_SCRIPTS.md, gerado de src/glaciano/manifesto.py)

  Saídas
    outputs/reports/16_jaccard.parquet
    outputs/reports/16_correlacao_rankings.parquet
    outputs/reports/16_estabilidade_sinal.parquet
    outputs/reports/16_persistencia_features.parquet
    outputs/reports/16_incidentes.json
    logs/manifests/16_estabilidade_explicativa__<run_id>.json

  Consumidor: RM06

Consome SÓ os AGREGADOS do 15. Os 0,60 GB de SHAP bruto não são relidos:
15_shap_janela contém tudo para K=10, 20 e 50.

O 16 mede estabilidade explicativa; NÃO escolhe modelo de novo. Por isso não lê
13_metricas_oos, não lê os resultados do 17 e não toca o TEST.

INCIDENTE 16-I01 — três suportes, nunca misturados:

    n_janelas_esperadas_celula    todas as janelas previstas
    n_janelas_validas_celula      as com SHAP admissível
    n_janelas_elegiveis_feature   entre as válidas, as que têm a feature ativa

O denominador da persistência é o TERCEIRO. Cobertura da célula ≠ elegibilidade
temporal da feature, e indisponibilidade não é instabilidade.

INCIDENTE 15-I02 — a janela j07 de lightgbm·retorno_total·h13 não tem SHAP
admissível. Ela NÃO some da estrutura: os 8 pares que a envolvem permanecem como
linhas com NaN e status. Não se imputa SHAP nem se substitui a janela.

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

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import numpy as np                                          # noqa: E402
import pandas as pd                                         # noqa: E402

from glaciano import config as cfgmod                       # noqa: E402
from glaciano import platform_utils as pu                       # noqa: E402
from glaciano import estabilidade as E                      # noqa: E402

REPORTS = RAIZ / "outputs" / "reports"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main() -> int:
    argparse.ArgumentParser(description="Estabilidade explicativa.").parse_args()
    t0 = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    cfg = cfgmod.carregar(RAIZ / "config" / "config.yaml")
    k_princ = int(cfgmod.exigir(cfg, "explicabilidade.top_k"))
    ks = [k_princ] + [int(x) for x in
                      cfgmod.exigir(cfg, "explicabilidade.top_k_sensibilidade")]

    jan = pd.read_parquet(REPORTS / "15_shap_janela.parquet")
    glo = pd.read_parquet(REPORTS / "15_shap_global.parquet")
    mf = pd.read_csv(REPORTS / "15_shap_valores_manifest.csv")
    lin = pd.read_csv(REPORTS / "15_linhagem_features_completa.csv").set_index("feature")
    i15 = json.load(open(REPORTS / "15_incidentes.json", encoding="utf-8"))
    print("16 · estabilidade explicativa | K principal %d | sensibilidades %s"
          % (k_princ, [k for k in ks if k != k_princ]))

    # A cobertura vem de DUAS fontes independentes: o metadado gravado no
    # 15_shap_global e a contagem derivada do manifesto de partições. Divergir é
    # erro estrutural, não detalhe — o 16 para antes de calcular qualquer coisa.
    cob = (glo.groupby(["model", "target", "horizon"])
           [["n_janelas_validas", "n_janelas_esperadas", "status_agregacao"]].first())
    der = mf.groupby(["familia", "target", "horizonte"]).agg(
        v=("valida_para_agregacao", "sum"), e=("janela", "nunique"))
    der.index.names = ["model", "target", "horizon"]
    j = cob.join(der, how="outer")
    if j.isna().any().any() or not (
            (j.n_janelas_validas == j.v) & (j.n_janelas_esperadas == j.e)).all():
        raise SystemExit("cobertura do 15_shap_global diverge do manifesto de partições")

    jac, cor, per, sin = [], [], [], []
    validas_por_celula: dict = {}
    celulas = mf.groupby(["familia", "target", "horizonte"])
    for (fam, tgt, h), sub in celulas:
        todas = sorted(sub.janela)
        validas = sorted(sub[sub.valida_para_agregacao].janela)
        validas_por_celula[(fam, tgt, h)] = set(validas)
        rank = {w: jan[(jan.model == fam) & (jan.target == tgt) &
                       (jan.horizon == h) & (jan.window == w)] for w in validas}
        base = {"model": fam, "target": tgt, "horizon": h}
        for a, b in E.pares_de_janelas(todas):
            va, vb = a in validas, b in validas
            for k in ks:
                jac.append({**base, "window_a": a, "window_b": b,
                            **E.jaccard_par(rank.get(a), rank.get(b), k, va, vb)})
            cor.append({**base, "window_a": a, "window_b": b,
                        **E.correlacao_rankings(rank.get(a), rank.get(b), va, vb)})
        for k in ks:
            p = E.persistencia(rank, k)
            p.insert(0, "horizon", h); p.insert(0, "target", tgt)
            p.insert(0, "model", fam)
            p["n_janelas_esperadas_celula"] = len(todas)
            per.append(p)
        s = E.estabilidade_sinal(rank)
        s.insert(0, "horizon", h); s.insert(0, "target", tgt); s.insert(0, "model", fam)
        s["n_janelas_esperadas_celula"] = len(todas)
        s["n_janelas_validas_celula"] = len(validas)
        sin.append(s)

    jac = pd.DataFrame(jac)
    cor = pd.DataFrame(cor)
    per = pd.concat(per, ignore_index=True)
    sin = pd.concat(sin, ignore_index=True)
    for d in (per, sin):
        for c in ("source_variable", "source_block"):
            d[c] = d.feature.map(lin[c])

    # ------------------------------------------------------------- travas
    erros = []
    if jac.duplicated(["model", "target", "horizon", "window_a", "window_b",
                       "k_requested"]).any():
        erros.append("jaccard com chave duplicada")
    est = jac[jac.status == "ESTIMAVEL"]
    if not ((est.jaccard >= 0) & (est.jaccard <= 1)).all():
        erros.append("jaccard fora de [0,1]")
    if not jac[jac.status != "ESTIMAVEL"].jaccard.isna().all():
        erros.append("jaccard não estimável sem NaN")
    # 16-I02: o top-K efetivo nunca excede K nem o número de atribuições não nulas
    if not ((est.k_effective_a <= est.k_requested)
            & (est.k_effective_b <= est.k_requested)).all():
        erros.append("k_effective maior que K")
    if not ((est.k_effective_a <= est.n_nonzero_a)
            & (est.k_effective_b <= est.n_nonzero_b)).all():
        erros.append("k_effective maior que o suporte não nulo")
    if ((est.k_effective_a == 0) & (est.k_effective_b == 0)).any():
        erros.append("par sem atribuição nos dois lados marcado como ESTIMAVEL")
    if cor.duplicated(["model", "target", "horizon", "window_a", "window_b"]).any():
        erros.append("spearman com chave duplicada")
    ce = cor[cor.status == "ESTIMAVEL"]
    if not np.isfinite(ce.correlation).all():
        erros.append("spearman ESTIMAVEL não finito")
    if not ((ce.correlation >= -1) & (ce.correlation <= 1)).all():
        erros.append("spearman fora de [-1,1]")
    if not cor[cor.status != "ESTIMAVEL"].correlation.isna().all():
        erros.append("spearman não estimável sem NaN")
    # 16-I02: os quatro estados são disjuntos e cada um tem a sua condição
    if not (cor[cor.status == E.SUPORTE_INSUF].n_features_comuns < 2).all():
        erros.append("SUPORTE_COMUM_INSUFICIENTE com universo comum >= 2")
    if not (cor[cor.status == E.RANKING_CONSTANTE].n_features_comuns >= 2).all():
        erros.append("RANKING_CONSTANTE com universo comum < 2")
    if not cor.status.isin(["ESTIMAVEL", E.SEM_SHAP, E.SUPORTE_INSUF,
                            E.RANKING_CONSTANTE]).all():
        erros.append("spearman com status fora dos quatro declarados")
    if not ((per.persistencia_topk >= 0) & (per.persistencia_topk <= 1)).all():
        erros.append("persistência fora de [0,1]")
    if (per.n_janelas_topk > per.n_janelas_elegiveis_feature).any():
        erros.append("n_topk > n_elegiveis")
    if (per.n_janelas_elegiveis_feature > per.n_janelas_validas_celula).any():
        erros.append("n_elegiveis > n_validas")
    # 16-I02: só se entra no top-K onde houve atribuição, mas o denominador conta
    # presença — as duas metades da assimetria são verificadas separadamente
    if (per.n_janelas_topk > per.n_janelas_shap_nao_nulo).any():
        erros.append("feature no top-K em janela sem atribuição")
    if (per.n_janelas_shap_nao_nulo > per.n_janelas_elegiveis_feature).any():
        erros.append("n_shap_nao_nulo > n_elegiveis")
    if (sin.n_sign_defined + sin.n_sign_undefined
            != sin.n_janelas_elegiveis_feature).any():
        erros.append("estados de sinal não exaustivos")
    if (sin.n_sign_positive + sin.n_sign_negative != sin.n_sign_defined).any():
        erros.append("n_sign_defined não soma positivos e negativos")
    # 16-I02: sem direção definida a consistência é NaN, nunca 1,0
    if not sin[sin.n_sign_defined == 0].consistencia_sinal.isna().all():
        erros.append("consistência de sinal definida sem sinal definido")
    if not (sin[sin.n_sign_defined == 0].status_sinal == E.SEM_SINAL).all():
        erros.append("sem sinal definido e status diferente de SEM_SINAL_DIRECIONAL")
    if sin[sin.n_sign_defined > 0].consistencia_sinal.isna().any():
        erros.append("consistência NaN com sinal definido")
    # O 15-I02 é herdado, não redescoberto: a unidade sem SHAP admissível vem do
    # incidente do 15 e tem de bater com o que o 16 marcou como não estimável.
    # 16-I03: contrato estruturado produzido pelo script 15.
    u15 = i15.get("ocorrencias") if isinstance(i15, dict) else None
    if (not isinstance(i15, dict)
            or i15.get("politica") != "15-I02"
            or not isinstance(u15, list)
            or i15.get("quantidade") != len(u15)
            or any(
                not isinstance(item, dict)
                or not all(c in item for c in
                           ("familia", "target", "horizonte", "janela"))
                for item in u15
            )):
        erros.append("contrato invalido em 15_incidentes.json")
    else:
        esperado = set(mf[~mf.valida_para_agregacao]
                       .apply(lambda r: (r.familia, r.target, r.horizonte, r.janela),
                              axis=1))
        informadas = {
            (str(item["familia"]), str(item["target"]),
             int(item["horizonte"]), str(item["janela"]))
            for item in u15
        }
        if informadas != esperado or len(informadas) != len(u15):
            erros.append(
                "ocorrencias do 15_incidentes.json divergem do manifesto")
        marcadas = set()
        for _, r in jac[jac.status == E.SEM_SHAP].iterrows():
            for w in (r.window_a, r.window_b):
                if w not in validas_por_celula[(r.model, r.target, r.horizon)]:
                    marcadas.add((r.model, r.target, r.horizon, w))
        if marcadas != esperado:
            erros.append("janelas sem SHAP no 16 divergem do 15: %s vs %s"
                         % (sorted(marcadas), sorted(esperado)))
    if erros:
        raise SystemExit("travas de integridade violadas: %s" % erros)

    for d, n in ((jac, "16_jaccard.parquet"), (cor, "16_correlacao_rankings.parquet"),
                 (sin, "16_estabilidade_sinal.parquet"),
                 (per, "16_persistencia_features.parquet")):
        d.to_parquet(REPORTS / n, index=False)

    # 16-I04: registro autonomo, sem arquivo preexistente.
    inc = [
        {
            "incidente": "16-I01",
            "tipo": "controle_de_suportes_temporais",
            "status": "PENDENTE_DE_FECHAMENTO"
        },
        {
            "incidente": "16-I02",
            "tipo": "politica_topk_e_zero_shap",
            "status": "VALIDADO_NA_EXECUCAO",
            "topk_completado_com_shap_zero": False,
            "denominador_persistencia":
                "n_janelas_elegiveis_feature",
            "correlacao_spearman":
                "universo_comum_de_features_presentes"
        }
    ]
    for i in inc:
        if i["incidente"] == "16-I01":
            i["status"] = "FECHADO"
            i["confirmado_na_execucao_integral"] = {
                "celulas": int(len(celulas)),
                "persistencia_fora_de_0_1": 0, "n_topk_maior_que_elegiveis": 0,
                "n_elegiveis_maior_que_validas": 0,
                "alterou_shap_modelos_previsoes_ou_decisoes": False}
    (REPORTS / "16_incidentes.json").write_text(
        json.dumps(inc, ensure_ascii=False, indent=2), encoding="utf-8")

    manifesto = {
        "script": "16_estabilidade_explicativa.py", "run_id": run_id,
        "hash_script": sha256(RAIZ / "scripts" / "16_estabilidade_explicativa.py"),
        "backend": "cpu_local",
        "k_principal": k_princ, "k_sensibilidade": [k for k in ks if k != k_princ],
        "inputs": ["15_shap_janela.parquet", "15_shap_valores_manifest.csv",
                   "15_linhagem_features_completa.csv"],
        "nao_lidos": ["15_shap_valores/ bruto", "13_metricas_oos", "17_*", "TEST"],
        "contagens": {
            "celulas": int(len(celulas)),
            "jaccard_linhas": int(len(jac)),
            "jaccard_por_status": jac.status.value_counts().to_dict(),
            "spearman_linhas": int(len(cor)),
            "spearman_por_status": cor.status.value_counts().to_dict(),
            "persistencia_linhas": int(len(per)),
            "sinal_linhas": int(len(sin)),
            "sinal_por_status": sin.status_sinal.value_counts().to_dict()},
        "correcao_16_I02": {
            "topk_completado_com_shap_zero": False,
            "comparacao_com_zero": "exata, sem epsilon e sem limiar novo",
            "denominador_da_persistencia": "n_janelas_elegiveis_feature (presença)",
            "numerador_da_persistencia": "top-K efetivo (só atribuição > 0)",
            "estimando_do_spearman": "universo comum de features PRESENTES",
            "shap_relido": False, "artefatos_do_15_alterados": 0,
            "artefatos_do_17_alterados": 0},
        "incidente_15_I02_preservado": {
            "unidade": "lightgbm · retorno_total · h13 · j07",
            "pares_com_NaN_e_status": int(
                (jac.status == E.SEM_SHAP).sum()),
            "j07_no_denominador_da_persistencia": False,
            "shap_imputado": False, "janela_substituida": False},
        "versoes": {m: __import__(m).__version__ for m in
                    ("numpy", "pandas", "scipy", "pyarrow")},
        "recursos": {"tempo_s": round(time.time() - t0, 1),
                     "ram_pico_gb": round(
                         pu.ram_peak_gb(), 2),
                     "uso_de_infraestrutura_paga": False, "custo_externo_usd": 0.0},
        "hashes_artefatos": {n: sha256(REPORTS / n) for n in (
            "16_jaccard.parquet", "16_correlacao_rankings.parquet",
            "16_estabilidade_sinal.parquet", "16_persistencia_features.parquet",
            "16_incidentes.json")},
    }
    mp = RAIZ / "logs" / "manifests" / ("16_estabilidade_explicativa__%s.json" % run_id)
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2, default=str),
                  encoding="utf-8")
    print("  jaccard %d · spearman %d · persistência %d · sinal %d · %.1f s"
          % (len(jac), len(cor), len(per), len(sin), time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
