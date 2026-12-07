#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
S02_inferencia_rankic.py — ETAPA 3 da camada secundária da Fase 5.

Testa formalmente se a média temporal do RankIC semanal difere de zero.

    H0: E(RankIC_t) = 0        H1: E(RankIC_t) != 0

BILATERAL. O sinal positivo JÁ FOI OBSERVADO — em 96 de 100 células. Escolher
agora um teste unilateral na direção já vista seria construir a hipótese depois
do resultado, e o ganho de potência viria de fora do dado.

MOTOR REUTILIZADO DO 17-Fase 4, sem exceção: mesma regra de lag automático,
mesmo kernel de Bartlett, mesmo Politis-White, mesmo stationary bootstrap, mesmo
Holm. Criar aqui outra regra automática seria escolher um procedimento com o
resultado à vista.

CASCATA DE ELEGIBILIDADE, herdada do 13-Fase 2 e não redefinida aqui:

    semana com menos de 10 FIIs   -> a semana NÃO entra na série
    célula com menos de 30 semanas -> hipótese NÃO testável

PLANEJAMENTO ANTES DOS P-VALUES. As 100 células são planejadas e classificadas
em TESTAVEL ou INELEGIVEL_SUPORTE_TEMPORAL antes de qualquer teste. Holm só se
aplica às TESTAVEL, mas a célula inelegível permanece materializada: ela não
desaparece do denominador conceitual do planejamento, e é isso que permite a
quem lê a tabela saber o que faltou.

O QUE ESTE SCRIPT NÃO AUTORIZA A ESCREVER: "ML predicts FII returns". O S02
testa INFORMAÇÃO TRANSVERSAL DE RANKING, não previsão do nível do retorno. O
S03 mostrou viés praticamente nulo, dispersão fortemente comprimida e correlação
de Pearson perto de zero; um RankIC significativo não altera nada disso.

Camada secundária pós-hoc. Lê o RankIC semanal já gravado pelo 13 e não altera
o estimando.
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
import yaml                                                 # noqa: E402
from scipy import stats                                     # noqa: E402

from glaciano import inferencia as I                        # noqa: E402

REPORTS = RAIZ / "outputs" / "reports"

# O OLS fica FORA do escopo principal, pela mesma razão do S03 e do 13-Fase 2:
# 74 dos 94 ajustes do 11 tiveram posto deficiente, com condition number mediano
# de 1,5e18, e o 13 já o marca com admissivel_comparacao_principal = False. Ele
# tem série de RankIC gravada, o que levaria a 110 células; a exclusão é
# DECLARADA aqui e contada no manifesto, para não desaparecer em silêncio.
DIAGNOSTICO = {"ols"}

TESTAVEL = "TESTAVEL"
INELEGIVEL = "INELEGIVEL_SUPORTE_TEMPORAL"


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


def semente(*partes) -> int:
    """Seed determinística: mesma célula, mesmo sorteio, em qualquer máquina."""
    s = "|".join(str(x) for x in partes)
    return int(hashlib.sha256(s.encode()).hexdigest()[:8], 16)


def testar(x: np.ndarray, horizonte: int, b_rep: int, conf: float,
           seed: int) -> dict:
    """
    Média com erro-padrão Newey-West e IC por stationary bootstrap.

    O piso de lag h-1 e o piso de bloco h vêm da sobreposição dos retornos de h
    passos: a série semanal de RankIC de horizonte h herda autocorrelação até
    h-1 por construção, e ignorá-la estreitaria o erro-padrão.
    """
    n = len(x)
    lag_auto = int(np.floor(4 * (n / 100.0) ** (2.0 / 9.0)))   # regra do 17
    lag_final = max(horizonte - 1, lag_auto)
    v = I.newey_west_var(x, lag_final)
    if v <= 0:
        return {"status": "VARIANCIA_NAO_POSITIVA", "n_semanas_validas": n,
                "lag_automatico": lag_auto, "lag_final": lag_final}
    se = float(np.sqrt(v / n))
    t = float(x.mean()) / se
    pw = I.politis_white_block_length(x)
    b_est = pw.get("block_length")
    fallback = not (isinstance(b_est, (int, float)) and np.isfinite(b_est)
                    and b_est > 0)
    b_final = float(horizonte) if fallback else float(max(horizonte, b_est))
    bs = I.stationary_bootstrap_ic(x, b_final, b_rep, conf, seed)
    a = I.acf(x, 1)
    return {
        "status": TESTAVEL, "n_semanas_validas": n,
        "mean_rankic": float(x.mean()), "median_rankic": float(np.median(x)),
        "sd_rankic": float(x.std(ddof=1)) if n > 1 else np.nan,
        "acf1": float(a[1]) if len(a) > 1 else np.nan,
        "lag_automatico": lag_auto, "lag_final": lag_final,
        "nw_se": se, "nw_t": t,
        "p_value_raw": float(2 * (1 - stats.norm.cdf(abs(t)))),
        "block_length_estimado": (float(b_est) if not fallback else np.nan),
        "block_length_final": b_final, "fallback_block": fallback,
        "bootstrap_mean": bs["estimate"], "bootstrap_ci_low": bs["ci_lower"],
        "bootstrap_ci_high": bs["ci_upper"],
        "prop_semanas_positivas": float((x > 0).mean()),
        "prop_semanas_zero": float((x == 0).mean()),
        "prop_semanas_negativas": float((x < 0).mean()),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Inferencia do RankIC.")
    ap.add_argument("--preflight", nargs="*", default=None, metavar="modelo:target:h")
    args = ap.parse_args()
    t0 = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    prot = yaml.safe_load(open(RAIZ / "config" / "protocolo_fase5_secundaria.yaml",
                               encoding="utf-8"))
    it = prot["item_2_inferencia_rankic"]
    if exigir(it, "lateralidade") != "bilateral":
        raise SystemExit("o S02 é BILATERAL por decisão congelada")
    N_SEM = int(exigir(it, "n_semanas_validas_minimo"))
    N_FII = int(exigir(it, "rankic_semanal_minimo_de_fiis"))
    ALPHA = float(exigir(it, "alpha"))
    B_REP = int(exigir(it, "n_replicacoes"))
    CONF = float(exigir(it, "ic_bootstrap"))
    if exigir(it, "correcao_multiplicidade") != "Holm":
        raise SystemExit("correção declarada não é Holm")
    print("S02 · inferência do RankIC | bilateral | alpha %.2f | B %d | IC %.2f | "
          "min %d semanas, %d FIIs" % (ALPHA, B_REP, CONF, N_SEM, N_FII))

    d = pd.read_parquet(REPORTS / "13_rankic_semanal.parquet")
    # cascata herdada do 13: a semana só existe se já satisfazia o critério lá
    d = d[(d.status_rankic == "OK") & (d.n_funds >= N_FII) & np.isfinite(d.rankic)]
    n_com_diag = d.groupby(["model", "target", "horizon"]).ngroups
    d = d[~d.model.isin(DIAGNOSTICO)]
    n_principal = d.groupby(["model", "target", "horizon"]).ngroups
    print("  escopo: %d células com séries de RankIC · %d após excluir %s · "
          "%d excluídas" % (n_com_diag, n_principal, sorted(DIAGNOSTICO),
                            n_com_diag - n_principal))

    # ------ PLANEJAMENTO: as 100 células antes de qualquer p-value
    chave = ["model", "target", "horizon"]
    plano = []
    for (mo, tg, h), g in d.groupby(chave):
        g = g.sort_values("week")
        if g.week.duplicated().any():
            raise SystemExit("semana duplicada em %s %s h%d" % (mo, tg, h))
        plano.append({"model": mo, "target": tg, "horizon": h,
                      "family_id": "%s__h%d" % (tg, h),
                      "n_semanas_planejadas": int(len(g)),
                      "n_semanas_validas": int(len(g)),
                      "min_fundos_semana": int(g.n_funds.min()),
                      "median_fundos_semana": float(g.n_funds.median()),
                      "status_planejamento": TESTAVEL if len(g) >= N_SEM else INELEGIVEL,
                      "serie_rankic": g.rankic.to_numpy(float)})
    pl = pd.DataFrame(plano)
    if args.preflight is not None:
        ped = {tuple(x.split(":")) for x in args.preflight}
        ped = {(m, t, int(h)) for m, t, h in ped}
        pl = pl[[tuple(r) in ped for r in
                 zip(pl.model, pl.target, pl.horizon)]].reset_index(drop=True)
        print("  PREFLIGHT em %d célula(s) — nenhum artefato será gravado" % len(pl))
    else:
        print("  planejamento: %d células · %d famílias · %s por família"
              % (len(pl), pl.family_id.nunique(),
                 sorted(pl.groupby("family_id").size().unique())))
        print("  estados: %s" % pl.status_planejamento.value_counts().to_dict())

    # ------ TESTES, só nas TESTAVEL
    linhas = []
    for r in pl.itertuples():
        base = {k: getattr(r, k) for k in
                ("model", "target", "horizon", "family_id", "n_semanas_planejadas",
                 "n_semanas_validas", "min_fundos_semana", "median_fundos_semana")}
        if r.status_planejamento != TESTAVEL:
            linhas.append({**base, "status": INELEGIVEL, "p_value_raw": np.nan,
                           "p_adjusted_holm": np.nan, "alpha": ALPHA})
            continue
        res = testar(r.serie_rankic, r.horizon, B_REP, CONF,
                     semente("S02", r.model, r.target, r.horizon))
        linhas.append({**base, **res, "alpha": ALPHA})
    out = pd.DataFrame(linhas)

    # ------ HOLM, só com a família completa
    out["p_adjusted_holm"] = np.nan
    for fam, g in out.groupby("family_id"):
        planejadas = int((pl.family_id == fam).sum())
        if len(g) != planejadas:
            raise SystemExit("família %s incompleta: %d de %d"
                             % (fam, len(g), planejadas))
        m = g.status == TESTAVEL
        if m.any():
            out.loc[g[m].index, "p_adjusted_holm"] = I.holm(
                g[m].p_value_raw.to_numpy(float))
    out["decisao"] = np.where(
        out.status != TESTAVEL, "NAO_TESTAVEL",
        np.where(out.p_adjusted_holm < ALPHA,
                 np.where(out.mean_rankic > 0, "RANKIC_POSITIVO", "RANKIC_NEGATIVO"),
                 "SEM_EVIDENCIA"))

    # ------------------------------------------------------------- travas
    erros = []
    if args.preflight is None:
        if len(out) != 100:
            erros.append("células %d, esperado 100" % len(out))
        if out.family_id.nunique() != 10:
            erros.append("famílias %d, esperado 10" % out.family_id.nunique())
        if set(out.groupby("family_id").size().unique()) != {10}:
            erros.append("família com tamanho diferente de 10")
    if out.duplicated(["model", "target", "horizon"]).any():
        erros.append("célula duplicada")
    tv = out[out.status == TESTAVEL]
    if (tv.n_semanas_validas < N_SEM).any():
        erros.append("TESTAVEL com menos de %d semanas" % N_SEM)
    if (out.min_fundos_semana < N_FII).any():
        erros.append("semana com menos de %d FIIs entrou na série" % N_FII)
    if (tv.lag_final < tv.horizon - 1).any():
        erros.append("lag_final abaixo do piso h-1")
    if (tv.block_length_final < tv.horizon).any():
        erros.append("block_length_final abaixo do piso h")
    if not tv.p_adjusted_holm.notna().all():
        erros.append("TESTAVEL sem p ajustado")
    if (tv.p_adjusted_holm < tv.p_value_raw - 1e-12).any():
        erros.append("Holm reduziu p-value")
    if not out[out.status != TESTAVEL].p_adjusted_holm.isna().all():
        erros.append("não testável com p ajustado")
    if not ((tv.p_value_raw >= 0) & (tv.p_value_raw <= 1)).all():
        erros.append("p fora de [0,1]")
    if ((tv.bootstrap_ci_low > tv.bootstrap_mean)
            | (tv.bootstrap_ci_high < tv.bootstrap_mean)).any():
        erros.append("IC não contém a estimativa")
    if erros:
        raise SystemExit("travas violadas: %s" % erros)

    if args.preflight is not None:
        cols = ["model", "target", "horizon", "n_semanas_validas", "min_fundos_semana",
                "mean_rankic", "acf1", "lag_automatico", "lag_final", "nw_se", "nw_t",
                "p_value_raw", "block_length_estimado", "block_length_final",
                "fallback_block", "bootstrap_ci_low", "bootstrap_ci_high", "status"]
        print("\n=== PREFLIGHT ===")
        for r in out.itertuples():
            print("  %s · %s · h%d" % (r.model, r.target, r.horizon))
            for c in cols[3:]:
                print("    %-24s %s" % (c, getattr(r, c)))
        print("\n  travas: OK · nenhum artefato gravado")
        return 0

    fam = (out.groupby("family_id")
           .agg(n_planejadas=("model", "size"),
                n_testaveis=("status", lambda s: int((s == TESTAVEL).sum())),
                n_significativas=("decisao",
                                  lambda s: int(s.isin(["RANKIC_POSITIVO",
                                                        "RANKIC_NEGATIVO"]).sum())))
           .reset_index())
    out.to_parquet(
        REPORTS / "S02_inferencia_rankic.parquet", index=False)
    fam.to_csv(REPORTS / "S02_familias_hipoteses.csv", index=False)

    manifesto = {
        "script": "S02_inferencia_rankic.py", "run_id": run_id,
        "etapa": "ETAPA 3 da camada secundaria da Fase 5",
        "pre_especificado": False,
        "natureza": "POS_HOC_CONFIRMATORIA_SECUNDARIA",
        "lateralidade": "bilateral",
        "razao_da_bilateralidade":
            "o sinal positivo ja havia sido observado em 96 de 100 celulas",
        "reabre_congelamento": False, "reabre_fases_1_a_4": False,
        "hash_script": sha256(RAIZ / "scripts" / "S02_inferencia_rankic.py"),
        "motor_reutilizado_do_17": ["newey_west_var", "politis_white_block_length",
                                    "stationary_bootstrap_ic", "holm",
                                    "regra de lag automatico"],
        "estimando": "media temporal do RankIC semanal",
        "familia": "target x horizonte", "correcao": "Holm", "alpha": ALPHA,
        "n_replicacoes": B_REP, "confianca": CONF,
        "seed": "sha256(S02|modelo|target|horizonte), deterministica",
        "suporte": {"n_semanas_validas_minimo": N_SEM,
                    "rankic_semanal_minimo_de_fiis": N_FII,
                    "fallback_para_limiar_menor": False},
        "planejamento_antes_dos_p_values": True,
        "modelos_diagnosticos_excluidos": {
            "modelos": sorted(DIAGNOSTICO),
            "celulas_com_serie_de_rankic": int(n_com_diag),
            "celulas_no_escopo_principal": int(n_principal),
            "celulas_excluidas": int(n_com_diag - n_principal),
            "razao": "74 de 94 ajustes do 11 com posto deficiente e condition "
                     "number mediano de 1,5e18; o 13 marca "
                     "admissivel_comparacao_principal = False"},
        "contagens": {
            "celulas": int(len(out)), "familias": int(out.family_id.nunique()),
            "por_status": out.status.value_counts().to_dict(),
            "por_decisao": out.decisao.value_counts().to_dict(),
            "fallback_block": int(tv.fallback_block.sum()),
            "significativas_apos_holm": int(
                out.decisao.isin(["RANKIC_POSITIVO", "RANKIC_NEGATIVO"]).sum()),
            "p_bruto_abaixo_de_alpha": int((tv.p_value_raw < ALPHA).sum())},
        "interpretacao_proibida":
            "'ML predicts FII returns'. O S02 testa INFORMACAO TRANSVERSAL DE "
            "RANKING, nao previsao do nivel do retorno.",
        "versoes": {m: __import__(m).__version__ for m in
                    ("numpy", "pandas", "scipy", "pyarrow")},
        "recursos": {"tempo_s": round(time.time() - t0, 1),
                     "uso_de_infraestrutura_paga": False, "custo_externo_usd": 0.0},
        "hashes_artefatos": {n: sha256(REPORTS / n) for n in (
            "S02_inferencia_rankic.parquet", "S02_familias_hipoteses.csv")},
    }
    mp = RAIZ / "logs" / "manifests" / ("S02_inferencia_rankic__%s.json" % run_id)
    mp.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2, default=str),
                  encoding="utf-8")
    print("  células %d · significativas após Holm %d · %.1f s"
          % (len(out), int(out.decisao.isin(["RANKIC_POSITIVO",
                                             "RANKIC_NEGATIVO"]).sum()),
             time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
