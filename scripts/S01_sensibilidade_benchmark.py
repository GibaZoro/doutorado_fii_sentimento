#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
S01_sensibilidade_benchmark.py — ETAPA 2 da camada secundária da Fase 5.

Recalcula o R2 OOS de cada modelo contra CADA UM dos quatro benchmarks
congelados, sobre as previsões que já existem. Nenhum ajuste novo.

PERGUNTA: a classificação aparente de desempenho muda com a definição do
benchmark? Leow e Lindenthal reportam R2_oos de até 5,01% para REITs dos EUA,
mas o denominador deles é soma(r^2) — previsão ZERO. O nosso R2 congelado usa a
média histórica fora da amostra. Mesmo nome, grandezas diferentes.

    R2_OOS,b = 1 - SSE(modelo) / SSE(benchmark)      no MESMO suporte

SUPORTE PRINCIPAL = interseção, dentro de cada modelo x target x horizonte, das
observações válidas de y, da predição do modelo e das predições dos QUATRO
benchmarks. Se cada benchmark usasse suporte próprio, uma mudança no R2 poderia
vir da REFERÊNCIA ou da AMOSTRA — e é justamente essa a pergunta. O suporte
pareado por benchmark fica como diagnóstico secundário.

R2 NÃO SE MEDIA ENTRE JANELAS: é razão de somas. Constrói-se o suporte, depois o
SSE.

DESCRITIVO, sem inferência. `R2 > 0` significa MENOR SSE que o benchmark naquele
suporte — nunca "superior estatisticamente". A fonte das afirmações inferenciais
contra a media_historica_train_global continua sendo o 17-Fase 4.

TRAVA CONTRA PISO EX POST: o 0,514% derivado da Tabela 11 de Leow e Lindenthal
NÃO é benchmark válido nem "piso gratuito". Uma constante igual à média
REALIZADA do próprio período de teste seria ex post. O que este desenho tem de
válido é a media_historica_train_global, construída só com informação anterior.
O contraste é "zero versus histórico EX ANTE".

Camada secundária pós-hoc. Não treina, não recalibra, não altera nada das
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
import yaml                                                 # noqa: E402

from glaciano import benchmarks as B                        # noqa: E402

REPORTS = RAIZ / "outputs" / "reports"
PRED = RAIZ / "outputs" / "predictions"
DIAGNOSTICO = {"ols"}
RX = re.compile(r"1[12]_pred__(.+?)__(.+?)__h(\d+)__(j\d+)\.parquet$")


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def exigir(cfg: dict, caminho: str):
    no = cfg
    for parte in caminho.split("."):
        if not isinstance(no, dict) or parte not in no:
            raise SystemExit("protocolo sem a chave %r" % caminho)
        no = no[parte]
    if no is None:
        raise SystemExit("decisão %r está nula no protocolo — o script não arbitra"
                         % caminho)
    return no


def carregar_painel(alvo: str, h: int) -> dict:
    """Painel de teste, finito, por modelo, para um target x horizonte."""
    saida = {}
    for f in sorted(PRED.glob("1[12]_pred__*__%s__h%d__j*.parquet" % (alvo, h))):
        m = RX.search(f.name)
        modelo = m.group(1)
        d = pd.read_parquet(f, columns=["FII", "week", "split_role",
                                        "y_true", "y_pred"])
        d = d[(d.split_role == "test") & np.isfinite(d.y_true)
              & np.isfinite(d.y_pred)]
        saida.setdefault(modelo, []).append(d[["FII", "week", "y_true", "y_pred"]])
    return {k: pd.concat(v, ignore_index=True) for k, v in saida.items()}


def main() -> int:
    ap = argparse.ArgumentParser(description="Sensibilidade ao benchmark.")
    ap.add_argument("--preflight", nargs="*", default=None,
                    metavar="target:h",
                    help="roda só as células indicadas e não grava artefato")
    args = ap.parse_args()
    t0 = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    prot = yaml.safe_load(open(RAIZ / "config" / "protocolo_fase5_secundaria.yaml",
                               encoding="utf-8"))
    it = prot["item_1_harmonizacao_benchmarks"]
    if exigir(it, "inferencia") is not False:
        raise SystemExit("o S01 é DESCRITIVO; inferencia deve ser false")
    BENCHS = list(exigir(it, "benchmarks"))
    N_MIN = int(exigir(it, "celulas_inadmissiveis.n_minimo_por_metrica"))
    print("S01 · sensibilidade ao benchmark | %d benchmarks | n_minimo %d | "
          "inferência %s" % (len(BENCHS), N_MIN, it["inferencia"]))

    alvos = sorted({RX.search(f.name).group(2) for f in PRED.glob("1[12]_pred__*.parquet")})
    horizontes = sorted({int(RX.search(f.name).group(3))
                         for f in PRED.glob("1[12]_pred__*.parquet")})
    celulas = [(a, h) for a in alvos for h in horizontes]
    if args.preflight is not None:
        pedidas = {(x.split(":")[0], int(x.split(":")[1])) for x in args.preflight}
        celulas = [c for c in celulas if c in pedidas]
        print("  PREFLIGHT em %s — nenhum artefato será gravado" % (celulas,))

    principal, diag = [], []
    for alvo, h in celulas:
        preds = carregar_painel(alvo, h)
        faltam = [b for b in BENCHS if b not in preds]
        if faltam:
            raise SystemExit("benchmark ausente em %s h%d: %s" % (alvo, h, faltam))
        # y_true tem de ser o MESMO objeto para a mesma (FII, semana): se dois
        # modelos discordarem do realizado, a comparação inteira é inválida.
        ref = preds[BENCHS[0]].set_index(["FII", "week"]).y_true
        for mo, d in preds.items():
            j = d.set_index(["FII", "week"]).y_true.reindex(ref.index).dropna()
            if len(j) and not np.allclose(j.values, ref.reindex(j.index).values,
                                          rtol=0, atol=0):
                raise SystemExit("y_true divergente entre modelos em %s h%d (%s)"
                                 % (alvo, h, mo))
        for mo in sorted(preds):
            if mo in DIAGNOSTICO:
                continue
            s = B.suporte_comum(preds, mo, BENCHS)
            if s[["FII", "week"]].duplicated().any():
                raise SystemExit("chaves FII x semana duplicadas no suporte principal")
            suporte_sha256 = hashlib.sha256(s[["FII", "week"]].sort_values(["FII", "week"]).to_csv(index=False).encode("utf-8")).hexdigest()
            y = s.y_true.to_numpy(float)
            pm = s.pred_modelo.to_numpy(float)
            for b in BENCHS:
                r = B.r2_contra(y, pm, s["pred_%s" % b].to_numpy(float),
                                N_MIN, e_referencia=(mo == b))
                principal.append({
                    "model": mo, "target": alvo, "horizon": h, "benchmark": b,
                    "n_obs_modelo_original": int(len(preds[mo])),
                    "n_obs_benchmark_original": int(len(preds[b])),
                    "n_obs_suporte_principal": int(len(s)),
                    "suporte_sha256": suporte_sha256,
                    "coverage_common": len(s) / len(preds[mo]) if len(preds[mo]) else np.nan,
                    **r})
                # diagnóstico: suporte máximo pareado só com aquele benchmark
                sp = B.suporte_comum(preds, mo, [b])
                rp = B.r2_contra(sp.y_true.to_numpy(float),
                                 sp.pred_modelo.to_numpy(float),
                                 sp["pred_%s" % b].to_numpy(float),
                                 N_MIN, e_referencia=(mo == b))
                diag.append({"model": mo, "target": alvo, "horizon": h,
                             "benchmark": b, "n_obs_pareado": int(len(sp)), **rp})

    d = pd.DataFrame(principal)
    dg = pd.DataFrame(diag)
    d["sinal"] = d.r2_oos_benchmark.map(B.sinal)
    d["conta_como_vitoria"] = (d.status == B.OK) & (d.r2_oos_benchmark > 0)

    # ------------------------------------------------------------- travas
    erros = []
    esperado = len(celulas) * 13 * len(BENCHS)
    if len(d) != esperado:
        erros.append("linhas %d, esperado %d" % (len(d), esperado))
    if d.duplicated(["model", "target", "horizon", "benchmark"]).any():
        erros.append("chave duplicada")
    if set(d.model) & DIAGNOSTICO:
        erros.append("modelo diagnóstico no principal")
    if not d.status.isin([B.OK, B.SUPORTE_INSUF, B.DENOM_ZERO, B.NAO_FINITO,
                          B.REFERENCIA]).all():
        erros.append("status fora dos cinco declarados")
    if (d.status == B.NAO_FINITO).any():
        erros.append("NAO_FINITO após a filtragem declarada é falha de integridade")
    if not d[d.status != B.OK].pipe(
            lambda x: x[x.status != B.REFERENCIA]).r2_oos_benchmark.isna().all():
        erros.append("não estimável sem NaN")
    if not np.isfinite(d[d.status == B.OK].r2_oos_benchmark).all():
        erros.append("OK com R2 não finito")
    ref = d[d.status == B.REFERENCIA]
    if len(ref) != len(celulas) * len(BENCHS):
        erros.append("linhas REFERENCIA = %d, esperado %d"
                     % (len(ref), len(celulas) * len(BENCHS)))
    if not (ref.r2_oos_benchmark == 0).all() or ref.conta_como_vitoria.any():
        erros.append("REFERENCIA mal marcada")
    # o suporte principal é o MESMO para os quatro benchmarks de um modelo
    v = d.groupby(["model", "target", "horizon"]).n_obs_suporte_principal.nunique()
    if (v > 1).any():
        erros.append("suporte principal varia entre benchmarks do mesmo modelo")
    if (d.n_obs_suporte_principal > d.n_obs_modelo_original).any():
        erros.append("suporte comum maior que o painel do modelo")
    if (dg.n_obs_pareado < d.n_obs_suporte_principal.values).any():
        erros.append("suporte pareado menor que o comum")
    if erros:
        raise SystemExit("travas violadas: %s" % erros)

    if args.preflight is not None:
        print("\n=== PREFLIGHT ===")
        print(d[["model", "benchmark", "n_obs_suporte_principal", "coverage_common",
                 "r2_oos_benchmark", "status"]].to_string(index=False))
        print("\n  travas: OK · nenhum artefato gravado")
        return 0

    tr = B.transicoes_de_sinal(d, BENCHS)
    rk = B.sensibilidade_do_ranking(d, BENCHS)
    for idx, linha in rk.iterrows():
        g = d[(d.target == linha["target"]) & (d.horizon == linha["horizon"]) & (d.status == B.OK)]
        w = g.pivot_table(index="model", columns="benchmark", values="r2_oos_benchmark", aggfunc="first")
        cols = [b for b in BENCHS if b in w.columns]
        modelos_comparaveis = w[cols].dropna().index
        hashes = g[g.model.isin(modelos_comparaveis)].groupby("model").suporte_sha256.first()
        rk.at[idx, "suporte_identico_na_celula"] = bool(len(hashes) == len(modelos_comparaveis) and hashes.nunique() == 1)
    sm = d[["model", "target", "horizon", "benchmark", "r2_oos_benchmark",
            "sinal", "status"]]
    d.to_parquet(REPORTS / "S01_sensibilidade_benchmark.parquet", index=False)
    dg.to_parquet(REPORTS / "S01_suporte_pareado_diagnostico.parquet", index=False)
    sm.to_csv(REPORTS / "S01_sign_matrix.csv", index=False)
    tr.to_csv(REPORTS / "S01_sign_transition.csv", index=False)
    rk.to_csv(REPORTS / "S01_ranking_sensitivity.csv", index=False)

    nomes = ["S01_sensibilidade_benchmark.parquet",
             "S01_suporte_pareado_diagnostico.parquet", "S01_sign_matrix.csv",
             "S01_sign_transition.csv", "S01_ranking_sensitivity.csv"]
    manifesto = {
        "script": "S01_sensibilidade_benchmark.py", "run_id": run_id,
        "etapa": "ETAPA 2 da camada secundaria da Fase 5",
        "pre_especificado": False, "natureza": "DESCRITIVA_SECUNDARIA",
        "inferencia": False,
        "fonte_das_afirmacoes_inferenciais": "17-Fase 4",
        "reabre_congelamento": False, "reabre_fases_1_a_4": False,
        "hash_script": sha256(RAIZ / "scripts" / "S01_sensibilidade_benchmark.py"),
        "matriz_literatura_sha256": sha256(
            REPORTS / "fase5_matriz_literatura_protocolos.csv"),
        "benchmarks": BENCHS, "n_minimo": N_MIN,
        "unidade": "modelo x target x horizonte x benchmark",
        "suporte_principal": "intersecao com os QUATRO benchmarks",
        "media_de_r2_entre_janelas": False,
        "fallback_de_suporte": False, "epsilon_no_denominador": False,
        "trava_contra_piso_ex_post":
            "o 0,514% da Tabela 11 de Leow e Lindenthal NAO e benchmark valido: "
            "constante igual a media REALIZADA do periodo de teste e ex post. O "
            "contraste valido e zero versus historico EX ANTE",
        "contagens": {
            "linhas": int(len(d)), "celulas": len(celulas),
            "modelos": int(d.model.nunique()),
            "por_status": d.status.value_counts().to_dict(),
            "por_sinal": d[d.status == B.OK].sinal.value_counts().to_dict(),
            "celulas_com_transicao_de_sinal": int(tr.houve_transicao.sum()),
            "linhas_ranking": int(len(rk))},
        "versoes": {m: __import__(m).__version__ for m in ("numpy", "pandas", "pyarrow")},
        "recursos": {"tempo_s": round(time.time() - t0, 1),
                     "uso_de_infraestrutura_paga": False, "custo_externo_usd": 0.0},
        "hashes_artefatos": {n: sha256(REPORTS / n) for n in nomes},
    }
    mp = RAIZ / "logs" / "manifests" / ("S01_sensibilidade_benchmark__%s.json" % run_id)
    mp.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2, default=str),
                  encoding="utf-8")
    print("  linhas %d · células %d · transições de sinal %d · %.1f s"
          % (len(d), len(celulas), int(tr.houve_transicao.sum()), time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
