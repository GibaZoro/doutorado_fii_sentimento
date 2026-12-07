#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
10_preprocessar_modelagem.py — Imputar, winsorizar e padronizar sem vazamento.

CONTRATO (ver MANIFESTO_SCRIPTS.md, gerado de src/glaciano/manifesto.py)

  Entradas
    data/processed/07_features.parquet
    data/processed/07_registro_features.csv
    data/processed/08_targets__h<N>.parquet
    data/processed/09_splits_walkforward.parquet
    data/processed/06_painel_macro.parquet
    config/config.yaml

  Saídas
    data/processed/10_matriz__h<H>__j<N>.parquet
    data/processed/10_mascara_imputacao__h<H>__j<N>.parquet
    data/processed/10_parametros_ajuste.json
    outputs/reports/10_features_ativas.csv
    logs/manifests/10_preprocessar_modelagem__<run_id>.json

  Consumidores: 11, 12, 14, 15

ORDEM CONGELADA, e não há outra:
  1. selecionar features ativas no split
  2. ajustar imputação no TREINO      3. imputar
  4. ajustar winsorização no TREINO   5. winsorizar
  6. ajustar padronização no TREINO   7. padronizar
  8. transformar validation/test com os parâmetros já congelados

FEATURE SEM SUPORTE NO TREINO fica INATIVA na janela e vale 0 depois da
transformação. É o caso de D, A e I nas primeiras janelas: esses blocos só
começam em 2016/2017, e o treino da j01 vai de 2010 a 2014. Calcular mediana de
nada — ou aproveitar um valor que só aparece em validation/test — seria vazamento
disfarçado de imputação. Variância zero no treino também inativa a feature.

A MÁSCARA DE IMPUTAÇÃO É AUDITORIA, nunca feature: o modelo não deve aprender
quais células foram preenchidas.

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

APOIO = ("_source_dtref", "_source_week_disponibilidade", "_age_weeks")


def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description="Pré-processa as matrizes de modelagem.")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    t0 = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    cfg = cfgmod.carregar(RAIZ / "config" / "config.yaml")
    if cfgmod.exigir(cfg, "preprocessamento.ajuste") != "apenas_treino":
        raise SystemExit("preprocessamento.ajuste precisa ser apenas_treino.")
    imp = cfgmod.exigir(cfg, "preprocessamento.imputacao")
    win = cfgmod.exigir(cfg, "preprocessamento.winsorizacao")
    pad = cfgmod.exigir(cfg, "preprocessamento.padronizacao")
    if imp["metodo"] != "mediana_treino" or win["metodo"] != "quantil_treino" \
            or pad["metodo"] != "zscore_treino":
        raise SystemExit("o 10 implementa mediana/quantil/zscore do treino.")
    q_lo, q_hi = float(win["inferior"]), float(win["superior"])
    primario = cfgmod.exigir(cfg, "targets.primario")
    secundarios = list(cfgmod.exigir(cfg, "targets.secundarios"))
    alvos = [primario] + secundarios

    if (PROCESSED / "10_parametros_ajuste.json").exists() and not args.force:
        raise SystemExit("10_parametros_ajuste.json já existe. Use --force.")

    feats = pd.read_parquet(PROCESSED / "07_features.parquet")
    reg_feat = pd.read_csv(PROCESSED / "07_registro_features.csv")
    splits = pd.read_parquet(PROCESSED / "09_splits_walkforward.parquet")
    universo = pd.read_parquet(PROCESSED / "06_painel_macro.parquet",
                               columns=["FII", "week", "elegivel"])

    colunas = [c for c in feats.columns
               if c not in ("FII", "week") and not c.endswith(APOIO)]
    # Ranks já saem normalizados em [0,1]: winsorizar um percentil é redundante e
    # distorce a própria escala que ele define.
    rank_cs = set(reg_feat.loc[reg_feat["transformation"] == "rank_transversal",
                               "feature"])
    # Elegibilidade DECLARADA pelo produtor, nunca inferida do nome aqui.
    lin = pd.read_csv(PROCESSED / "03_linhagem_variaveis.csv")
    win_ok: Dict[str, int] = dict(zip(lin["variavel_cientifica"],
                                      lin["winsorization_eligible"]))
    win_ok.update(dict(zip(reg_feat["feature"], reg_feat["winsorization_eligible"])))
    win_por = dict(zip(reg_feat["feature"], reg_feat["winsorization_reason"].fillna("")))
    win_por.update({k: v for k, v in zip(lin["variavel_cientifica"],
                                         lin["winsorization_reason"].fillna(""))
                    if k not in win_por})
    winsorizaveis = set(c for c in colunas
                        if c not in rank_cs and int(win_ok.get(c, 1)) == 1)
    nao_win = sorted(set(colunas) - winsorizaveis - rank_cs)
    print("  não winsorizáveis por declaração: {} ({})".format(
        len(nao_win), sorted(set(win_por.get(c, "?") for c in nao_win)) or "-"))
    print("Pré-processamento · {} features · {} splits declarados"
          .format(len(colunas), len(splits)))
    print("  ordem: imputar(mediana treino) → winsorizar(q{:g}–q{:g} treino) → "
          "z-score(treino)".format(q_lo, q_hi))

    feats = feats.merge(universo, on=["FII", "week"], how="left")
    base = feats[["FII", "week", "elegivel"]].copy()
    X = feats[colunas].astype("float32")
    del feats

    geo = (splits[splits["target"] == primario]
           [["horizon", "window", "train_start", "train_end", "validation_start",
             "validation_end", "test_start", "test_end"]]
           .drop_duplicates().reset_index(drop=True))

    parametros: List[Dict[str, Any]] = []
    ativas: List[Dict[str, Any]] = []
    resumo: List[Dict[str, Any]] = []
    saidas: Dict[str, int] = {}

    for h in [int(x) for x in sorted(geo["horizon"].unique())]:
        tg = pd.read_parquet(PROCESSED / "08_targets__h{}.parquet".format(h))
        cols_y = ["FII", "week"] + \
            ["{}{}".format(a, sfx) for a in alvos for sfx in ("", "_elegivel")]
        tg = tg[cols_y]
        y = base.merge(tg, on=["FII", "week"], how="left")

        for w in geo[geo["horizon"] == h].itertuples(index=False):
            m_tr = ((base["week"] <= w.train_end) & (base["elegivel"] == 1)).to_numpy()
            m_va = ((base["week"] >= w.validation_start) &
                    (base["week"] <= w.validation_end) &
                    (base["elegivel"] == 1)).to_numpy()
            m_te = ((base["week"] >= w.test_start) & (base["week"] <= w.test_end) &
                    (base["elegivel"] == 1)).to_numpy()
            m_all = m_tr | m_va | m_te

            Xtr = X.loc[m_tr]
            n_obs_tr = Xtr.notna().sum()
            var_tr = Xtr.var(skipna=True)
            ativa = (n_obs_tr > 0) & (var_tr.fillna(0) > 0)

            split_id = "h{}__{}".format(h, w.window)
            cols_ativas = [c for c, a in zip(colunas, ativa.to_numpy()) if a]
            Z = X.loc[m_all, cols_ativas].copy()
            mask_imp = Z.isna()

            # 2–3. imputação: mediana ajustada SOMENTE no treino.
            med = Xtr[cols_ativas].median()
            Z = Z.fillna(med)
            # 4–5. winsorização: quantis do treino, só onde o produtor declarou
            # a variável elegível.
            wcols = [c for c in cols_ativas if c in winsorizaveis]
            lo = Xtr[wcols].quantile(q_lo)
            hi = Xtr[wcols].quantile(q_hi)
            n_wins = int(((Z[wcols] < lo) | (Z[wcols] > hi)).to_numpy().sum())
            Z[wcols] = Z[wcols].clip(lower=lo, upper=hi, axis=1)

            Xtr_w = Xtr[cols_ativas].fillna(med)
            Xtr_w[wcols] = Xtr_w[wcols].clip(lower=lo, upper=hi, axis=1)

            # SEGUNDA VERIFICAÇÃO DE VARIÂNCIA, agora sobre o TREINO já imputado e
            # winsorizado. A primeira olha o dado bruto e deixa passar coluna que
            # só vira constante depois: imputar pela mediana e cortar nos quantis
            # pode colapsar uma variável esparsa. Padronizar isso dividiria por
            # zero e entregaria ao 11 uma feature sem informação marcada como
            # ativa. Vale para TODOS os blocos, não só o P.
            sd_pos = Xtr_w.std()
            viva = (sd_pos > 0) & sd_pos.notna()
            mortas = [c for c in cols_ativas if not bool(viva[c])]
            cols_ativas = [c for c in cols_ativas if bool(viva[c])]

            motivo_final = {}
            for c, n_o, at in zip(colunas, n_obs_tr.to_numpy(), ativa.to_numpy()):
                if n_o == 0:
                    motivo_final[c] = ("SEM_SUPORTE_NO_TREINO", 0)
                elif not at:
                    motivo_final[c] = ("VARIANCIA_ZERO", 0)
                elif c in set(mortas):
                    motivo_final[c] = ("VARIANCIA_ZERO_POS_TRANSFORMACAO", 0)
                else:
                    motivo_final[c] = ("ATIVA", 1)
            for c, n_o in zip(colunas, n_obs_tr.to_numpy()):
                mv, at = motivo_final[c]
                ativas.append({
                    "split_id": split_id, "horizon": h, "window": w.window,
                    "feature": c, "n_train_observado": int(n_o),
                    "missing_rate_train": 1.0 - (n_o / max(1, m_tr.sum())),
                    "feature_ativa": at, "motivo_inatividade": mv,
                    "winsorizada": int(c in wcols and at == 1),
                    "winsorization_reason": win_por.get(c, "")})

            # 6–7. padronização apenas do que continuou ativo.
            Z = Z[cols_ativas]
            mu, sd = Xtr_w[cols_ativas].mean(), Xtr_w[cols_ativas].std()
            Z = ((Z - mu) / sd).astype("float32")

            # Feature inativa entra como 0 — média do z-score, sem informação.
            # Todas de uma vez: inserir coluna a coluna fragmenta o frame e o
            # pandas passa a copiar o bloco inteiro a cada inserção.
            inativas = [c for c in colunas if c not in Z.columns]
            if inativas:
                Z = pd.concat([Z, pd.DataFrame(
                    np.zeros((len(Z), len(inativas)), dtype="float32"),
                    columns=inativas, index=Z.index)], axis=1)
            Z = Z[colunas]

            papel = np.where(m_tr[m_all], "train",
                             np.where(m_va[m_all], "validation", "test"))
            n_lin = int(m_all.sum())
            idx = pd.RangeIndex(n_lin)
            mat = pd.concat([
                base.loc[m_all, ["FII", "week"]].reset_index(drop=True),
                pd.DataFrame({"horizon": h, "window": w.window,
                              "split_role": papel}, index=idx),
                Z.reset_index(drop=True),
                y.loc[m_all, [c for c in y.columns
                              if c not in ("FII", "week", "elegivel")]]
                 .reset_index(drop=True)], axis=1)

            rel_m = "data/processed/10_matriz__h{}__{}.parquet".format(h, w.window)
            mat.to_parquet(RAIZ / rel_m, index=False)
            saidas[rel_m] = len(mat)

            mk = pd.concat([base.loc[m_all, ["FII", "week"]].reset_index(drop=True),
                            pd.DataFrame({"window": w.window, "horizon": h},
                                         index=idx),
                            mask_imp.reset_index(drop=True)], axis=1)
            rel_k = "data/processed/10_mascara_imputacao__h{}__{}.parquet".format(
                h, w.window)
            mk.to_parquet(RAIZ / rel_k, index=False)
            saidas[rel_k] = len(mk)

            for c in cols_ativas:
                parametros.append({
                    "split_id": split_id, "horizon": h, "window": w.window,
                    "feature": c, "mediana_treino": float(med[c]),
                    "q_inferior_treino": float(lo[c]) if c in wcols else None,
                    "q_superior_treino": float(hi[c]) if c in wcols else None,
                    "media_treino": float(mu[c]),
                    "desvio_treino": float(sd[c]) if pd.notna(sd[c]) else None,
                    "n_treino": int(m_tr.sum()),
                    "treino_de": str(pd.Timestamp(w.train_start).date()),
                    "treino_ate": str(pd.Timestamp(w.train_end).date()),
                    "ajustado_em": "train"})

            n_cel = int(mask_imp.to_numpy().sum())
            resumo.append({
                "split_id": split_id, "horizon": h, "window": w.window,
                "n_obs": int(m_all.sum()), "n_treino": int(m_tr.sum()),
                "n_validacao": int(m_va.sum()), "n_teste": int(m_te.sum()),
                "n_features_declaradas": len(colunas),
                "n_features_ativas": len(cols_ativas),
                "n_sem_suporte_treino": int((n_obs_tr == 0).sum()),
                "n_variancia_zero": int(((n_obs_tr > 0) & ~ativa).sum()),
                "n_variancia_zero_pos_transformacao": len(mortas),
                "pct_celulas_imputadas": 100.0 * n_cel / max(1, mask_imp.size),
                "pct_celulas_winsorizadas": 100.0 * n_wins /
                max(1, len(Z) * max(1, len(wcols))),
            })
            print("  h={:<3} {}  ativas {:>3}/{:<3} · sem suporte {:>3} · var0 {:>2} · "
                  "var0_pos {:>2} · obs {:>6} · imputado {:5.1f}% · winsorizado {:4.2f}%"
                  .format(h, w.window, len(cols_ativas), len(colunas),
                          int((n_obs_tr == 0).sum()),
                          int(((n_obs_tr > 0) & ~ativa).sum()), len(mortas),
                          int(m_all.sum()), resumo[-1]["pct_celulas_imputadas"],
                          resumo[-1]["pct_celulas_winsorizadas"]))

    par = pd.DataFrame(parametros)
    fora_treino = int((par["ajustado_em"] != "train").sum())
    print("\n[1] Trava: nenhuma feature ativa constante no TRAIN")
    constantes = 0
    for rel in [r for r in saidas if "10_matriz__" in r]:
        mm = pd.read_parquet(RAIZ / rel)
        h_ = int(mm["horizon"].iat[0]); w_ = mm["window"].iat[0]
        at = set(pd.DataFrame(ativas).query(
            "horizon == @h_ and window == @w_ and feature_ativa == 1")["feature"])
        cs = [c for c in mm.columns if c in at]
        constantes += int((mm.loc[mm["split_role"] == "train", cs].std() == 0).sum())
    print("  features ativas e constantes após todo o pré-processamento: {}"
          .format(constantes))
    if constantes:
        raise SystemExit("{} feature(s) ativa(s) constante(s) chegaria(m) ao 11."
                         .format(constantes))

    print("\n[2] Anti-vazamento")
    print("  parâmetros ajustados fora do TRAIN: {}".format(fora_treino))
    if fora_treino:
        raise SystemExit("parâmetro ajustado fora do treino.")

    atv = pd.DataFrame(ativas)
    res = pd.DataFrame(resumo)
    (PROCESSED / "10_parametros_ajuste.json").write_text(
        json.dumps(parametros, ensure_ascii=False, default=str), encoding="utf-8")
    atv.to_csv(REPORTS / "10_features_ativas.csv", index=False, encoding="utf-8")
    saidas["data/processed/10_parametros_ajuste.json"] = len(par)
    saidas["outputs/reports/10_features_ativas.csv"] = len(atv)

    manifesto = {
        "script": "10_preprocessar_modelagem.py", "run_id": run_id,
        "python": sys.version.split()[0],
        "versoes": {"pandas": pd.__version__, "numpy": np.__version__},
        "parametros": {"imputacao": imp, "winsorizacao": win, "padronizacao": pad,
                       "ordem": ["imputar", "winsorizar", "padronizar"]},
        "entradas": {rel: sha256(RAIZ / rel) for rel in [
            "data/processed/07_features.parquet",
            "data/processed/09_splits_walkforward.parquet",
            "data/processed/06_painel_macro.parquet", "config/config.yaml"]},
        "saidas": {"data/processed/10_parametros_ajuste.json":
                   sha256(PROCESSED / "10_parametros_ajuste.json"),
                   "outputs/reports/10_features_ativas.csv":
                   sha256(REPORTS / "10_features_ativas.csv")},
        "contagens": {"splits": len(res), "matrizes": len(res),
                      "features_declaradas": len(colunas),
                      "resumo": res.to_dict("records")},
        "segundos": round(time.time() - t0, 1),
    }
    mp = RAIZ / "logs" / "manifests" / \
        "10_preprocessar_modelagem__{}.json".format(run_id)
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2, default=str),
                  encoding="utf-8")

    print("\n" + "=" * 58)
    print("  matrizes    : {}".format(len(res)))
    print("  parâmetros  : {} linhas, todos ajustados no treino".format(len(par)))
    print("  manifesto   : {}".format(mp.name))
    print("  tempo       : {:.1f}s".format(time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
