#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
S04_shap_versus_ablation.py — ETAPA 4 da camada secundária da Fase 5.

Aquilo que o SHAP diz ser importante é aquilo que realmente acrescenta previsão?

    S_bc = soma_{j in b} mean|SHAP_jc| / soma_j mean|SHAP_jc|     saliência
    U_bc = MSE(FULL_MINUS_b, c) - MSE(FULL, c)                    utilidade

    rho_c = Spearman(S_bc, U_bc) entre os blocos estimáveis da célula c

SOMENTE XGBOOST. O 14-Fase 3 usa XGBoost como portador da ablation; comparar
SHAP de CatBoost ou LightGBM com ablation do XGBoost mediria discordância entre
MODELOS, não entre CONCEITOS.

CONTRASTE DE REMOÇÃO. Âncora e alternativo referem-se ao mesmo FULL, de onde o
SHAP também deriva. O contraste de ADIÇÃO responde a outra pergunta e fica de
fora da correlação principal.

U > 0 significa APENAS que retirar o bloco elevou o erro fora da amostra.
Nenhuma linguagem causal.

A DISTINÇÃO QUE ESTE SCRIPT EXISTE PARA NÃO PERDER — mesma família do 16-I02:

    SHAPShare = 0 em bloco ATIVO   o modelo tinha o bloco e não o usou.
                                   RESULTADO. Entra.
    BLOCO_SEM_FEATURE_ATIVA        o bloco não existia na matriz da janela.
                                   AUSÊNCIA. Não entra, linha preservada.

SEM INFERÊNCIA. Com até seis blocos por célula, p-values individuais seriam
pouco úteis e abririam uma família pós-hoc que ninguém pediu.

Camada secundária pós-hoc. Não treina, não recalcula SHAP, não altera nada das
Fases 1 a 4.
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

from glaciano import concordancia as C                      # noqa: E402

REPORTS = RAIZ / "outputs" / "reports"
BLOCOS = ["C", "P", "D", "A", "I", "M"]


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
        raise SystemExit("decisão %r está nula no protocolo" % caminho)
    return no


def main() -> int:
    ap = argparse.ArgumentParser(description="Concordancia SHAP x ablation.")
    ap.add_argument("--preflight", nargs="*", default=None, metavar="target:h:janela")
    args = ap.parse_args()
    t0 = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    prot = yaml.safe_load(open(RAIZ / "config" / "protocolo_fase5_secundaria.yaml",
                               encoding="utf-8"))
    it = prot["item_4_shap_versus_ablation"]
    if exigir(it, "inferencia") is not False:
        raise SystemExit("o S04 é DESCRITIVO; inferencia deve ser false")
    if exigir(it, "estatistica_de_concordancia") != "Spearman":
        raise SystemExit("estatística declarada não é Spearman")
    FAM = exigir(it, "familia")
    MIN_B = int(exigir(it, "minimo_blocos_estimaveis"))
    print("S04 · SHAP x ablation | família %s | contraste %s | mínimo %d blocos | "
          "inferência %s" % (FAM, it["contraste"], MIN_B, it["inferencia"]))

    jan = pd.read_parquet(REPORTS / "15_shap_janela.parquet")
    jan = jan[jan.model == FAM]
    abl = pd.read_parquet(REPORTS / "14_contrastes_blocos.parquet")
    abl = abl[abl.tipo_contraste == "remocao"]
    if abl.cenario_ancora.nunique() != 1 or abl.cenario_ancora.iloc[0] != "FULL":
        raise SystemExit("contraste de remoção com âncora diferente de FULL")

    # ---- PLANEJAMENTO: toda célula x bloco esperada, antes de qualquer cálculo
    chave = ["target", "horizon", "window"]
    celulas = sorted(set(map(tuple, abl[chave].drop_duplicates().values)))
    if args.preflight is not None:
        ped = {(a, int(h), w) for a, h, w in
               (x.split(":") for x in args.preflight)}
        celulas = [c for c in celulas if c in ped]
        print("  PREFLIGHT em %s — nenhum artefato será gravado" % (celulas,))
    else:
        print("  planejamento: %d células x %d blocos = %d linhas esperadas"
              % (len(celulas), len(BLOCOS), len(celulas) * len(BLOCOS)))

    linhas, por_celula = [], []
    for tg, h, w in celulas:
        r = jan[(jan.target == tg) & (jan.horizon == h) & (jan.window == w)]
        a = abl[(abl.target == tg) & (abl.horizon == h) & (abl.window == w)]
        sh = C.shap_share(r, BLOCOS)
        est_shares, est_utils = {}, {}
        for b in BLOCOS:
            ab = a[a.bloco == b]
            estimavel_abl = (len(ab) == 1
                             and ab.status_contraste.iloc[0] == "ESTIMAVEL")
            presente_shap = b in sh
            if estimavel_abl and presente_shap:
                est_shares[b] = sh[b]
                est_utils[b] = float(ab.efeito_mse.iloc[0])
                estado = C.ESTIMAVEL
            else:
                estado = C.NAO_ESTIMAVEL
            linhas.append({
                "model": FAM, "target": tg, "horizon": h, "window": w, "bloco": b,
                "shap_share": sh.get(b, np.nan),
                "bloco_presente_no_shap": presente_shap,
                "shap_share_zero_em_bloco_ativo": bool(presente_shap and sh[b] == 0.0),
                "status_contraste_14": (ab.status_contraste.iloc[0]
                                        if len(ab) == 1 else "AUSENTE_NO_14"),
                "mse_full": float(ab.mse_ancora.iloc[0]) if len(ab) == 1 else np.nan,
                "mse_full_minus_b": (float(ab.mse_alternativo.iloc[0])
                                     if len(ab) == 1 else np.nan),
                "delta_mse_remove": (float(ab.efeito_mse.iloc[0])
                                     if len(ab) == 1 else np.nan),
                "estado": estado})
        por_celula.append({"model": FAM, "target": tg, "horizon": h, "window": w,
                           **C.concordancia_celula(est_shares, est_utils, MIN_B)})

    d = pd.DataFrame(linhas)
    cel = pd.DataFrame(por_celula)

    # ------------------------------------------------------------- travas
    erros = []
    if args.preflight is None:
        if len(d) != len(celulas) * len(BLOCOS):
            erros.append("linhas %d, esperado %d" % (len(d), len(celulas) * len(BLOCOS)))
        if len(cel) != 94:
            erros.append("células %d, esperado 94" % len(cel))
        if len(d) != 564:
            erros.append("linhas bloco x célula %d, esperado 564" % len(d))
    if d.duplicated(["target", "horizon", "window", "bloco"]).any():
        erros.append("chave duplicada")
    # a distinção do 16-I02, verificada nos dois sentidos
    z = d[d.shap_share_zero_em_bloco_ativo]
    if (z.estado == C.NAO_ESTIMAVEL).any() and (
            z[z.estado == C.NAO_ESTIMAVEL].status_contraste_14 == "ESTIMAVEL").any():
        erros.append("bloco ativo com share 0 excluído sem razão do lado da ablation")
    ne = d[d.estado == C.NAO_ESTIMAVEL]
    if (ne.delta_mse_remove.notna() & ne.bloco_presente_no_shap
            & (ne.status_contraste_14 == "ESTIMAVEL")).any():
        erros.append("linha estimável dos dois lados marcada NAO_ESTIMAVEL")
    if not d[d.status_contraste_14 == "BLOCO_SEM_FEATURE_ATIVA"].delta_mse_remove.isna().all():
        erros.append("BLOCO_SEM_FEATURE_ATIVA com delta_mse")
    if (d[d.estado == C.ESTIMAVEL].delta_mse_remove.isna()).any():
        erros.append("estimável sem delta_mse")
    if (d[d.estado == C.ESTIMAVEL].shap_share.isna()).any():
        erros.append("estimável sem shap_share")
    e = cel[cel.status == C.ESTIMAVEL]
    if (e.n_blocos_estimaveis < MIN_B).any():
        erros.append("estimável com menos de %d blocos" % MIN_B)
    if not ((e.rho_spearman >= -1) & (e.rho_spearman <= 1)).all():
        erros.append("rho fora de [-1,1]")
    if not cel[cel.status == C.SUPORTE_INSUF].rho_spearman.isna().all():
        erros.append("suporte insuficiente sem NaN")
    if not e.top1_agreement.isin([0, 1]).all():
        erros.append("top1_agreement fora de {0,1}")
    if erros:
        raise SystemExit("travas violadas: %s" % erros)

    if args.preflight is not None:
        print("\n=== PREFLIGHT ===")
        print(d[["target", "horizon", "window", "bloco", "shap_share",
                 "delta_mse_remove", "status_contraste_14", "estado"]].to_string(index=False))
        print()
        print(cel.to_string(index=False))
        print("\n  travas: OK · nenhum artefato gravado")
        return 0

    res = C.resumo(cel)
    ph = (cel[cel.status == C.ESTIMAVEL].groupby("horizon")
          .agg(n=("rho_spearman", "size"), mediana_rho=("rho_spearman", "median"),
               prop_positivo=("rho_spearman", lambda s: float((s > 0).mean())),
               top1=("top1_agreement", "mean")).reset_index())
    d.to_parquet(REPORTS / "S04_shap_versus_ablation.parquet", index=False)
    cel.to_parquet(REPORTS / "S04_concordancia_por_celula.parquet", index=False)
    ph.to_csv(REPORTS / "S04_resumo_por_horizonte.csv", index=False)

    manifesto = {
        "script": "S04_shap_versus_ablation.py", "run_id": run_id,
        "etapa": "ETAPA 4 da camada secundaria da Fase 5",
        "pre_especificado": False, "natureza": "DESCRITIVA_SECUNDARIA",
        "inferencia": False,
        "reabre_congelamento": False, "reabre_fases_1_a_4": False,
        "hash_script": sha256(RAIZ / "scripts" / "S04_shap_versus_ablation.py"),
        "familia": FAM, "contraste": "remocao",
        "razao_do_carrier_unico":
            "o 14 usa XGBoost como portador; misturar SHAP de outra familia "
            "mediria discordancia entre MODELOS, nao entre CONCEITOS",
        "unidade": "target x horizonte x janela",
        "minimo_blocos_estimaveis": MIN_B,
        "contraste_de_adicao_na_correlacao_principal": False,
        "linguagem_causal": False,
        "distincao_16_I02": {
            "shap_share_zero_em_bloco_ativo": "RESULTADO, entra na analise",
            "bloco_sem_feature_ativa": "AUSENCIA, nao entra, linha preservada",
            "n_share_zero_em_bloco_ativo": int(d.shap_share_zero_em_bloco_ativo.sum()),
            "n_bloco_sem_feature_ativa": int(
                (d.status_contraste_14 == "BLOCO_SEM_FEATURE_ATIVA").sum())},
        "contagens": {
            "linhas_bloco_x_celula": int(len(d)),
            "celulas": int(len(cel)),
            "por_estado_da_linha": d.estado.value_counts().to_dict(),
            "por_status_da_celula": cel.status.value_counts().to_dict(),
            "blocos_estimaveis_por_celula":
                cel.n_blocos_estimaveis.value_counts().sort_index().to_dict()},
        "resumo": res,
        "versoes": {m: __import__(m).__version__ for m in ("numpy", "pandas", "scipy", "pyarrow")},
        "recursos": {"tempo_s": round(time.time() - t0, 1),
                     "uso_de_infraestrutura_paga": False, "custo_externo_usd": 0.0},
        "hashes_artefatos": {n: sha256(REPORTS / n) for n in (
            "S04_shap_versus_ablation.parquet",
            "S04_concordancia_por_celula.parquet",
            "S04_resumo_por_horizonte.csv")},
    }
    mp = RAIZ / "logs" / "manifests" / ("S04_shap_versus_ablation__%s.json" % run_id)
    mp.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2, default=str),
                  encoding="utf-8")
    print("  linhas %d · células %d · estimáveis %d · mediana rho %.4f · "
          "top1 %.3f · %.1f s"
          % (len(d), len(cel), res["n_celulas_estimaveis"], res["mediana_rho"],
             res["top1_agreement"], time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
