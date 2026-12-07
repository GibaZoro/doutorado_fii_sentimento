#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
08_definir_targets_horizontes.py — Targets multi-horizonte com incerteza propagada.

CONTRATO (ver MANIFESTO_SCRIPTS.md, gerado de src/glaciano/manifesto.py)

  Entradas
    data/processed/06_painel_macro.parquet
    data/processed/03_proventos_proveniencia.parquet
    config/config.yaml

  Saídas
    data/processed/08_targets__h<N>.parquet
    data/processed/08_registro_targets.csv
    outputs/reports/08_cobertura_targets.csv
    logs/manifests/08_definir_targets_horizontes__<run_id>.json

  Consumidores: 09, 10, RM02

PRIMÁRIO retorno_total, holding period, sem presumir reinvestimento:

    retorno_total(t,h) = (P[t+h] - P[t] + proventos elegíveis em (t, t+h]) / P[t]

SECUNDÁRIO retorno_preco(t,h) = P[t+h]/P[t] - 1, que é o mesmo alvo sem os
proventos — é o contraste que permite verificar se o ganho informacional
encontrado no retorno total sobrevive quando a distribuição sai do alvo.

PROPAGAÇÃO DA INCERTEZA — regra `preservar_nao_imputar_propagar_contaminacao_v1`:
janela (t, t+h] que contenha evento NAO_RESOLVIDO ou AMBIGUO final recebe
retorno_total = NaN, elegibilidade 0 e motivo PROVENTO_NAO_CONFIRMADO. Não imputa,
não assume zero e não exclui o fundo: retorno de preço e features seguem
utilizáveis. Recibo de subscrição NÃO contamina — é instrumento identificado e
deliberadamente fora do painel.

AUXILIARES, não alvos de modelagem: yield futuro, risco futuro e ranking
transversal. Multiplicar o experimento 11–17 por cinco famílias de target
inflaria a multiplicidade inferencial sem responder nada a mais; o RankIC já é
métrica OOS sobre a previsão contínua.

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

PROCESSED = RAIZ / "data" / "processed"
REPORTS = RAIZ / "outputs" / "reports"


def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def janela_futura(df: pd.DataFrame, coluna: str, h: int) -> pd.Series:
    """
    Soma de `coluna` na janela ABERTA à esquerda (t, t+h], por FII.

    Comprar no fechamento de t dá direito ao provento cuja data com cai DEPOIS de
    t; incluir a própria semana t contaria um evento a que o comprador não teve
    direito. `cumsum` deslocado fecha a janela dos dois lados sem laço.
    """
    g = df.groupby("FII", observed=True)[coluna]
    cum = g.cumsum()
    cum_h = g.transform(lambda s: s.cumsum().shift(-h))
    return cum_h - cum


def preco_futuro(df: pd.DataFrame, coluna: str, h: int) -> pd.Series:
    return df.groupby("FII", observed=True)[coluna].shift(-h)


def risco_futuro(df: pd.DataFrame, h: int) -> pd.Series:
    """Desvio-padrão dos retornos semanais de preço em (t, t+h]."""
    if h < 2:
        return pd.Series(np.nan, index=df.index)
    r = df.groupby("FII", observed=True)["CPULT"].transform(lambda s: s.pct_change())
    r = r.replace([np.inf, -np.inf], np.nan)
    fut = (r.groupby(df["FII"], observed=True)
            .transform(lambda s: s.shift(-h).rolling(h, min_periods=h).std()))
    return fut


def main() -> int:
    ap = argparse.ArgumentParser(description="Define os targets multi-horizonte.")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    t0 = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    cfg = cfgmod.carregar(RAIZ / "config" / "config.yaml")
    primario = cfgmod.exigir(cfg, "targets.primario")
    secundarios = cfgmod.exigir(cfg, "targets.secundarios")
    horizontes = [int(x) for x in cfgmod.exigir(cfg, "targets.horizontes_principais")]
    h_sens = [int(x) for x in (cfgmod.obter(cfg, "targets.horizontes_sensibilidade") or [])]
    todos = sorted(set(horizontes) | set(h_sens))

    painel = pd.read_parquet(PROCESSED / "06_painel_macro.parquet")
    painel = painel.sort_values(["FII", "week"]).reset_index(drop=True)
    print("Targets · {} linhas · horizontes principais {} · sensibilidade {}"
          .format(len(painel), horizontes, h_sens))
    print("  primário: {} · secundários: {}".format(primario, secundarios))

    # Contaminação: NAO_RESOLVIDO e AMBIGUO final. Recibo de subscrição não entra,
    # conforme a semântica declarada na linhagem do 03.
    painel["_contamina"] = (painel["n_proventos_nao_resolvidos_semana"].fillna(0) +
                            painel["n_proventos_ambiguos_semana"].fillna(0))
    painel["_prov"] = painel["provento_validado_semana"].fillna(0.0)

    registro: List[Dict[str, Any]] = []
    cobertura: List[Dict[str, Any]] = []
    saidas: Dict[str, int] = {}

    for h in todos:
        p_t = painel["CPULT"]
        p_th = preco_futuro(painel, "CPULT", h)
        prov = janela_futura(painel, "_prov", h)
        contam = janela_futura(painel, "_contamina", h)
        stale_th = preco_futuro(painel, "preco_stale", h)

        preco_ok = p_t.notna() & p_th.notna() & (p_t > 0)
        contaminada = contam.fillna(0) > 0

        ret_preco = np.where(preco_ok, p_th / p_t - 1.0, np.nan)
        ret_total = np.where(preco_ok & ~contaminada,
                             (p_th - p_t + prov) / p_t, np.nan)

        motivo_total = np.where(
            ~preco_ok, "SEM_PRECO_NA_JANELA",
            np.where(contaminada, "PROVENTO_NAO_CONFIRMADO", ""))
        motivo_preco = np.where(preco_ok, "", "SEM_PRECO_NA_JANELA")

        t = pd.DataFrame({
            "FII": painel["FII"], "week": painel["week"], "horizon": h,
            "principal": h in horizontes,
            "preco_t": p_t, "preco_th": p_th,
            "preco_stale_t": painel["preco_stale"], "preco_stale_th": stale_th,
            "provento_janela": np.where(preco_ok, prov, np.nan),
            "n_eventos_contaminantes_janela": contam,
            "retorno_total": ret_total,
            "retorno_total_elegivel": (preco_ok & ~contaminada).astype("int8"),
            "retorno_total_motivo": motivo_total,
            "retorno_preco": ret_preco,
            "retorno_preco_elegivel": preco_ok.astype("int8"),
            "retorno_preco_motivo": motivo_preco,
            "yield_futuro": np.where(preco_ok, prov / p_t, np.nan),
            "risco_futuro": risco_futuro(painel, h),
        })
        t["rank_retorno_total"] = t.groupby("week", observed=True)["retorno_total"] \
                                   .rank(pct=True)

        rel = "data/processed/08_targets__h{}.parquet".format(h)
        t.to_parquet(RAIZ / rel, index=False)
        saidas[rel] = len(t)

        n = len(t)
        n_tot = int(t["retorno_total_elegivel"].sum())
        n_pre = int(t["retorno_preco_elegivel"].sum())
        n_cont = int((t["retorno_total_motivo"] == "PROVENTO_NAO_CONFIRMADO").sum())
        n_semp = int((t["retorno_total_motivo"] == "SEM_PRECO_NA_JANELA").sum())
        print("  h={:<3} elegível total {:>7} ({:5.1f}%) · preço {:>7} ({:5.1f}%) · "
              "perda por provento {:>5} ({:.2f}%)"
              .format(h, n_tot, 100*n_tot/n, n_pre, 100*n_pre/n, n_cont, 100*n_cont/n))
        cobertura.append({
            "horizon": h, "principal": h in horizontes, "n_observacoes": n,
            "n_retorno_total_elegivel": n_tot, "pct_retorno_total": 100.0*n_tot/n,
            "n_retorno_preco_elegivel": n_pre, "pct_retorno_preco": 100.0*n_pre/n,
            "n_sem_preco_na_janela": n_semp,
            "n_provento_nao_confirmado": n_cont,
            "pct_provento_nao_confirmado": 100.0*n_cont/n,
            "perda_relativa_ao_preco": (100.0*(n_pre-n_tot)/n_pre) if n_pre else np.nan,
            "n_fundos_com_target": int(t.loc[t["retorno_total_elegivel"] == 1,
                                             "FII"].nunique()),
        })

    for nome, papel, formula, unidade, requer in (
            ("retorno_total", "primario",
             "(P[t+h] - P[t] + proventos elegiveis em (t, t+h]) / P[t]", "razao", 1),
            ("retorno_preco", "secundario", "P[t+h]/P[t] - 1", "razao", 0),
            ("yield_futuro", "auxiliar",
             "soma dos proventos elegiveis em (t, t+h] / P[t]", "razao", 1),
            ("risco_futuro", "auxiliar",
             "desvio-padrao dos retornos semanais de preco em (t, t+h]", "razao", 0),
            ("rank_retorno_total", "auxiliar",
             "rank percentil transversal do retorno_total dentro da semana",
             "percentil", 1)):
        for h in todos:
            registro.append({
                "target": nome, "horizon": h, "papel": papel,
                "principal": h in horizontes, "definicao": formula, "formula": formula,
                "unidade": unidade, "componentes": "preco+provento" if requer else "preco",
                "requer_provento": requer,
                "regra_disponibilidade": "realizado em t+h; alvo, nunca feature",
                "regra_contaminacao": ("PROVENTO_NAO_CONFIRMADO quando a janela contem "
                                       "NAO_RESOLVIDO ou AMBIGUO" if requer else "nao se aplica")})

    reg = pd.DataFrame(registro)
    cob = pd.DataFrame(cobertura)
    reg.to_csv(PROCESSED / "08_registro_targets.csv", index=False, encoding="utf-8")
    cob.to_csv(REPORTS / "08_cobertura_targets.csv", index=False, encoding="utf-8")
    saidas["data/processed/08_registro_targets.csv"] = len(reg)
    saidas["outputs/reports/08_cobertura_targets.csv"] = len(cob)

    print("\n  perda por PROVENTO_NAO_CONFIRMADO, relativa ao retorno de preço:")
    for r in cob.itertuples(index=False):
        print("    h={:<3} {:.3f}%  ({} observações){}"
              .format(r.horizon, r.perda_relativa_ao_preco, r.n_provento_nao_confirmado,
                      "" if r.principal else "   [sensibilidade S4]"))

    manifesto = {
        "script": "08_definir_targets_horizontes.py", "run_id": run_id,
        "python": sys.version.split()[0],
        "versoes": {"pandas": pd.__version__, "numpy": np.__version__},
        "parametros": {"primario": primario, "secundarios": secundarios,
                       "horizontes_principais": horizontes,
                       "horizontes_sensibilidade": h_sens},
        "entradas": {rel: sha256(RAIZ / rel) for rel in [
            "data/processed/06_painel_macro.parquet",
            "data/processed/03_proventos_proveniencia.parquet",
            "config/config.yaml"]},
        "saidas": {rel: sha256(RAIZ / rel) for rel in saidas},
        "contagens": {"cobertura": cob.to_dict("records")},
        "segundos": round(time.time() - t0, 1),
    }
    mp = RAIZ / "logs" / "manifests" / \
        "08_definir_targets_horizontes__{}.json".format(run_id)
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2, default=str),
                  encoding="utf-8")

    print("\n" + "=" * 58)
    print("  horizontes  : {} principais + {} sensibilidade".format(len(horizontes),
                                                                    len(h_sens)))
    print("  arquivos    : {}".format(len(saidas)))
    print("  manifesto   : {}".format(mp.name))
    print("  tempo       : {:.1f}s".format(time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
