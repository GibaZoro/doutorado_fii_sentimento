#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
09_criar_splits_walk_forward.py — Janelas walk-forward com embargo por horizonte.

CONTRATO (ver MANIFESTO_SCRIPTS.md, gerado de src/glaciano/manifesto.py)

  Entradas
    data/processed/07_features.parquet
    data/processed/08_targets__h<N>.parquet
    data/processed/06_painel_macro.parquet
    config/config.yaml

  Saídas
    data/processed/09_splits_walkforward.parquet
    outputs/reports/09_cobertura_splits.csv
    logs/manifests/09_criar_splits_walk_forward__<run_id>.json

  Consumidores: 10, 11, 12, 13, 14, 15, 17, RM01, RM03

PRODUTOR ÚNICO DA PARTIÇÃO. Sete scripts a jusante dependem dele e NENHUM
reparticiona. Uma segunda definição de janela em qualquer um invalida a
comparação inteira sem produzir erro visível.

EMBARGO POR HORIZONTE, nunca constante: o target em t realiza em t+h, então as h
últimas semanas de treino já contêm realização do período seguinte. h=1, h=4,
h=13 e h=26 não compartilham um mesmo número arbitrário — cada combinação deriva
o embargo do seu próprio horizonte.

CINCO INVARIANTES BLOQUEANTES:
  1. train_end < validation_start;
  2. validation_end < test_start;
  3. nenhum target de treino/validação atravessa a fronteira do embargo, isto é
     train_end + h < validation_start e validation_end + h < test_start;
  4. nenhuma semana de teste pertence a duas janelas do mesmo (target, horizonte);
  5. passo_semanas == teste_semanas — teste OOS não sobreposto.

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

from glaciano import config as cfgmod                       # noqa: E402

PROCESSED = RAIZ / "data" / "processed"
REPORTS = RAIZ / "outputs" / "reports"


def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def geometria(semanas: List[pd.Timestamp], treino_min: int, n_val: int,
              n_teste: int, passo: int, h: int) -> List[Dict[str, Any]]:
    """
    Janelas expansivas: o treino cresce, validação e teste andam de ano em ano.

    A última janela precisa de h semanas ALÉM do fim do teste, senão o target da
    última semana testada não se realiza dentro do painel e a janela nasce sem
    alvo. Exigir isso aqui é o que impede uma janela vazia chegar ao 13 e virar
    métrica calculada sobre nada.
    """
    n = len(semanas)
    janelas = []
    j = 0
    while True:
        i_train_fim = treino_min - 1 + j * passo
        i_val_ini = i_train_fim + h + 1
        i_val_fim = i_val_ini + n_val - 1
        i_test_ini = i_val_fim + h + 1
        i_test_fim = i_test_ini + n_teste - 1
        if i_test_fim + h >= n:
            break
        janelas.append({
            "window": "j{:02d}".format(j + 1),
            "i_train_ini": 0, "i_train_fim": i_train_fim,
            "i_val_ini": i_val_ini, "i_val_fim": i_val_fim,
            "i_test_ini": i_test_ini, "i_test_fim": i_test_fim,
            "train_start": semanas[0], "train_end": semanas[i_train_fim],
            "validation_start": semanas[i_val_ini],
            "validation_end": semanas[i_val_fim],
            "test_start": semanas[i_test_ini], "test_end": semanas[i_test_fim],
            "embargo_semanas": h,
        })
        j += 1
    return janelas


def main() -> int:
    ap = argparse.ArgumentParser(description="Cria as janelas walk-forward.")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    t0 = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    cfg = cfgmod.carregar(RAIZ / "config" / "config.yaml")
    esquema = cfgmod.exigir(cfg, "splits.esquema")
    embargo_modo = cfgmod.exigir(cfg, "splits.embargo")
    treino_min = int(cfgmod.exigir(cfg, "splits.treino_min_semanas"))
    n_val = int(cfgmod.exigir(cfg, "splits.validacao_semanas"))
    n_teste = int(cfgmod.exigir(cfg, "splits.teste_semanas"))
    passo = int(cfgmod.exigir(cfg, "splits.passo_semanas"))
    principais = [int(x) for x in cfgmod.exigir(cfg, "targets.horizontes_principais")]
    primario = cfgmod.exigir(cfg, "targets.primario")
    secundarios = list(cfgmod.exigir(cfg, "targets.secundarios"))

    if esquema != "walk_forward":
        raise SystemExit("splits.esquema={!r}; o 09 implementa walk_forward.".format(esquema))
    if embargo_modo != "por_horizonte":
        raise SystemExit("splits.embargo={!r}; o 09 implementa por_horizonte.".format(embargo_modo))
    # Invariante 5, conferida antes de gerar qualquer janela.
    if passo != n_teste:
        raise SystemExit(
            "passo_semanas={} != teste_semanas={}: o cenário principal exige teste "
            "OOS não sobreposto. Janela móvel mais frequente é sensibilidade."
            .format(passo, n_teste))

    destino = PROCESSED / "09_splits_walkforward.parquet"
    if destino.exists() and not args.force:
        raise SystemExit("{} já existe. Use --force.".format(destino.name))

    universo = pd.read_parquet(PROCESSED / "06_painel_macro.parquet",
                               columns=["FII", "week", "elegivel", "universo_id"])
    semanas = sorted(universo["week"].unique())
    print("Splits walk-forward · {} semanas ({:%Y-%m-%d} a {:%Y-%m-%d})"
          .format(len(semanas), semanas[0], semanas[-1]))
    print("  treino mín {} · validação {} · teste {} · passo {} · embargo por horizonte"
          .format(treino_min, n_val, n_teste, passo))

    arquivos = sorted(PROCESSED.glob("08_targets__h*.parquet"),
                      key=lambda p: int(re.search(r"h(\d+)", p.name).group(1)))
    alvos = [primario] + secundarios

    linhas: List[Dict[str, Any]] = []
    cobertura: List[Dict[str, Any]] = []
    falhas: List[str] = []

    for arq in arquivos:
        h = int(re.search(r"h(\d+)", arq.name).group(1))
        tg = pd.read_parquet(arq)
        tg = tg.merge(universo, on=["FII", "week"], how="left")
        jan = geometria(semanas, treino_min, n_val, n_teste, passo, h)
        idx = {w: i for i, w in enumerate(semanas)}
        pos = tg["week"].map(idx).to_numpy()

        for alvo in alvos:
            eleg = ((tg["{}_elegivel".format(alvo)] == 1) &
                    (tg["elegivel"] == 1)).to_numpy()
            n_eleg = int(eleg.sum())
            usadas = np.zeros(len(semanas), dtype=bool)
            semanas_teste_vistas: Dict[int, str] = {}
            n_emb_obs = 0

            for w in jan:
                m_tr = eleg & (pos <= w["i_train_fim"])
                m_va = eleg & (pos >= w["i_val_ini"]) & (pos <= w["i_val_fim"])
                m_te = eleg & (pos >= w["i_test_ini"]) & (pos <= w["i_test_fim"])
                emb1 = eleg & (pos > w["i_train_fim"]) & (pos < w["i_val_ini"])
                emb2 = eleg & (pos > w["i_val_fim"]) & (pos < w["i_test_ini"])
                n_emb_obs += int(emb1.sum() + emb2.sum())

                # Invariantes 1 a 3.
                if not w["train_end"] < w["validation_start"]:
                    falhas.append("{} {} h={}: train_end >= validation_start"
                                  .format(alvo, w["window"], h))
                if not w["validation_end"] < w["test_start"]:
                    falhas.append("{} {} h={}: validation_end >= test_start"
                                  .format(alvo, w["window"], h))
                if not (w["i_train_fim"] + h < w["i_val_ini"] and
                        w["i_val_fim"] + h < w["i_test_ini"]):
                    falhas.append("{} {} h={}: target atravessa o embargo"
                                  .format(alvo, w["window"], h))
                # Invariante 4.
                for i in range(w["i_test_ini"], w["i_test_fim"] + 1):
                    if i in semanas_teste_vistas:
                        falhas.append("{} h={}: semana de teste {} em {} e {}".format(
                            alvo, h, semanas[i].date(), semanas_teste_vistas[i],
                            w["window"]))
                    semanas_teste_vistas[i] = w["window"]
                usadas[w["i_test_ini"]:w["i_test_fim"] + 1] = True

                linhas.append({
                    "window": w["window"], "target": alvo, "horizon": h,
                    "principal": h in principais,
                    "train_start": w["train_start"], "train_end": w["train_end"],
                    "validation_start": w["validation_start"],
                    "validation_end": w["validation_end"],
                    "test_start": w["test_start"], "test_end": w["test_end"],
                    "embargo_semanas": h,
                    "n_semanas_treino": w["i_train_fim"] + 1,
                    "n_semanas_validacao": n_val, "n_semanas_teste": n_teste,
                    "n_obs_treino": int(m_tr.sum()),
                    "n_obs_validacao": int(m_va.sum()),
                    "n_obs_teste": int(m_te.sum()),
                    "n_fundos_treino": int(tg.loc[m_tr, "FII"].nunique()),
                    "n_fundos_teste": int(tg.loc[m_te, "FII"].nunique()),
                    "n_obs_embargo": int(emb1.sum() + emb2.sum()),
                    "cobertura_teste_pct": (100.0 * m_te.sum() /
                                            max(1, ((pos >= w["i_test_ini"]) &
                                                    (pos <= w["i_test_fim"])).sum())),
                })

            n_tr_tot = sum(x["n_obs_treino"] for x in linhas
                           if x["target"] == alvo and x["horizon"] == h)
            n_te_tot = sum(x["n_obs_teste"] for x in linhas
                           if x["target"] == alvo and x["horizon"] == h)
            sem_suporte = [x["window"] for x in linhas
                           if x["target"] == alvo and x["horizon"] == h
                           and x["n_obs_teste"] == 0]
            fora = int((eleg & ~np.isin(pos, np.where(usadas)[0])).sum())
            cobertura.append({
                "target": alvo, "horizon": h, "principal": h in principais,
                "n_janelas": len(jan), "n_obs_elegiveis": n_eleg,
                "n_obs_treino": n_tr_tot, "n_obs_teste": n_te_tot,
                "n_obs_fora_de_janela": fora,
                "motivo": ("fora de qualquer bloco de teste OOS: aquecimento inicial "
                           "do treino, embargo ou cauda final sem realização"),
                "n_obs_embargo": n_emb_obs,
                "n_semanas_oos_unicas": int(usadas.sum()),
                "n_fundos": int(tg.loc[eleg, "FII"].nunique()),
                "n_semanas": int(tg.loc[eleg, "week"].nunique()),
                "data_min": tg.loc[eleg, "week"].min(),
                "data_max": tg.loc[eleg, "week"].max(),
                "janelas_sem_suporte": ";".join(sem_suporte),
            })

    if falhas:
        raise SystemExit("INVARIANTE VIOLADA — nada gravado:\n  " +
                         "\n  ".join(falhas[:10]))
    print("\n[1] Invariantes")
    for i, t in enumerate((
            "train_end < validation_start", "validation_end < test_start",
            "target não atravessa o embargo",
            "semana de teste em uma única janela",
            "passo == teste (OOS não sobreposto)"), 1):
        print("  {}. {:<44} OK".format(i, t))

    splits = pd.DataFrame(linhas)
    cob = pd.DataFrame(cobertura)
    splits.to_parquet(destino, index=False)
    cob.to_csv(REPORTS / "09_cobertura_splits.csv", index=False, encoding="utf-8")

    print("\n[2] Geometria por target × horizonte")
    for r in cob.itertuples(index=False):
        print("  {:<14} h={:<3} {:>2} janelas · OOS únicas {:>3} sem · treino {:>7} · "
              "teste {:>6} · fora {:>6}{}".format(
                  r.target, r.horizon, r.n_janelas, r.n_semanas_oos_unicas,
                  r.n_obs_treino, r.n_obs_teste, r.n_obs_fora_de_janela,
                  "" if r.principal else "  [S4]"))

    print("\n[3] Janelas do alvo primário, horizonte principal mais longo")
    hmax = max(principais)
    for r in splits[(splits["target"] == primario) &
                    (splits["horizon"] == hmax)].itertuples(index=False):
        print("  {}  treino {:%Y-%m-%d}→{:%Y-%m-%d} · val {:%Y-%m-%d}→{:%Y-%m-%d} · "
              "teste {:%Y-%m-%d}→{:%Y-%m-%d} · obs {:>6}/{:>5}/{:>5} · fundos {}/{}"
              .format(r.window, r.train_start, r.train_end, r.validation_start,
                      r.validation_end, r.test_start, r.test_end, r.n_obs_treino,
                      r.n_obs_validacao, r.n_obs_teste, r.n_fundos_treino,
                      r.n_fundos_teste))

    sem_sup = cob.loc[cob["janelas_sem_suporte"] != "", ["target", "horizon",
                                                         "janelas_sem_suporte"]]
    print("\n[4] Janelas sem suporte (n_obs_teste = 0): {}"
          .format("nenhuma" if sem_sup.empty else len(sem_sup)))
    for r in sem_sup.itertuples(index=False):
        print("    {} h={}: {}".format(r.target, r.horizon, r.janelas_sem_suporte))

    saidas = {"data/processed/09_splits_walkforward.parquet": len(splits),
              "outputs/reports/09_cobertura_splits.csv": len(cob)}
    manifesto = {
        "script": "09_criar_splits_walk_forward.py", "run_id": run_id,
        "python": sys.version.split()[0],
        "versoes": {"pandas": pd.__version__, "numpy": np.__version__},
        "parametros": {"esquema": esquema, "embargo": embargo_modo,
                       "treino_min_semanas": treino_min, "validacao_semanas": n_val,
                       "teste_semanas": n_teste, "passo_semanas": passo,
                       "horizontes_principais": principais,
                       "targets": alvos},
        "entradas": {rel: sha256(RAIZ / rel) for rel in [
            "data/processed/06_painel_macro.parquet",
            "data/processed/07_features.parquet", "config/config.yaml"]},
        "saidas": {rel: sha256(RAIZ / rel) for rel in saidas},
        "contagens": {"linhas_split": int(len(splits)),
                      "cobertura": cob.to_dict("records")},
        "segundos": round(time.time() - t0, 1),
    }
    mp = RAIZ / "logs" / "manifests" / \
        "09_criar_splits_walk_forward__{}.json".format(run_id)
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2, default=str),
                  encoding="utf-8")

    print("\n" + "=" * 58)
    print("  linhas de split : {}".format(len(splits)))
    print("  invariantes     : 5 conferidas, 0 violações")
    print("  manifesto       : {}".format(mp.name))
    print("  tempo           : {:.1f}s".format(time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
