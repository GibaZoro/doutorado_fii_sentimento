#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
S06_sensibilidade_protocolo.py — ETAPA 5 da camada secundária da Fase 5.

SENSITIVITY TO PUBLISHED EVALUATION CONVENTIONS.

Este script NÃO replica os estudos publicados, e o nome importa: replicar
exigiria retreinar com os hiperparâmetros, o refit e as features de cada artigo.
O que ele faz é aplicar, às MESMAS previsões congeladas, apenas os componentes
de AVALIAÇÃO que a matriz da ETAPA 0 classificou como REPRODUZIVEL_EXATAMENTE e
que são matematicamente aplicáveis aos nossos artefatos.

    unidade conceitual = artigo x componente_avaliativo_harmonizavel

Não `artigo x modelo`, salvo quando a própria convenção publicada exigir.

DOIS PORTÕES, ambos declarados ANTES de calcular:

    1. estado na matriz   só REPRODUZIVEL_EXATAMENTE gera número;
                          PARCIAL, NAO_HARMONIZAVEL e INSUFICIENTE só descrevem.
    2. aplicabilidade     o componente tem de ser calculável sobre os nossos
                          artefatos sem alterar dados, target, horizonte,
                          previsão, modelo, tuning, treinamento, refit ou
                          features.

Artigo com ZERO componentes numéricos aplicáveis é RESULTADO LEGÍTIMO do
protocolo. Não se inventa harmonização para fazê-lo aparecer.

TRAVA DE HASH. A matriz canônica é a de S00-I01. O hash predecessor foi
SUPERSEDIDO e faz o preflight FALHAR explicitamente — substituir o número sem
deixar rastro seria pior do que falhar.

O QUE O S01 JÁ MOSTROU E O S06 NÃO PODE CONTRARIAR: zero e a média histórica
global produziram classificação praticamente idêntica no nosso corpus, com 0
discordâncias de sinal em 110 comparações. Portanto a divergência entre este
estudo e Leow e Lindenthal NÃO se atribui ao benchmark zero.

Camada secundária pós-hoc. Não treina, não reexecuta S01 a S04.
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
RX = re.compile(r"1[12]_pred__(.+?)__(.+?)__h(\d+)__(j\d+)\.parquet$")

HASH_CANONICO = "f33d07011c57b62d736960ea945f36b38f0acc1c409f4bf1362c33cc2282a8b1"
HASH_PREDECESSOR = "a60a78ac5064930e2881362130ab249334d5f955982e9a003a06ebb53d9eeb96"

EXATO = "REPRODUZIVEL_EXATAMENTE"

# Elementos da matriz que SÃO convenção de avaliação. Os demais descrevem o
# desenho do estudo e não podem ser "aplicados" a coisa alguma.
COMPONENTES_AVALIATIVOS = ["benchmark", "definicao_exata_da_metrica",
                           "pooling", "unidade_de_analise", "inferencia"]

# SEGUNDO PORTÃO, declarado antes de calcular. Um componente pode estar
# REPRODUZIVEL_EXATAMENTE na matriz e ainda assim não ser aplicável: descrever
# com exatidão o desenho alheio não o torna executável sobre os nossos produtos.
APLICABILIDADE = {
    ("leow_lindenthal_2025", "benchmark"): {
        "aplicavel": True,
        "artefato_nosso_consumido": "outputs/predictions/1[12]_pred__*.parquet",
        "transformacao_matematica": "R2 = 1 - soma(y - y_hat)^2 / soma(y^2)",
        "unidade": "modelo x target x horizonte, agrupando FII e semana",
        "justificativa": "a previsao zero existe no nosso conjunto como modelo "
                         "retorno_zero; o denominador soma(y^2) e exatamente o "
                         "R2 nao centralizado declarado por eles",
    },
    ("leow_lindenthal_2025", "definicao_exata_da_metrica"): {
        "aplicavel": True,
        "artefato_nosso_consumido": "outputs/predictions/1[12]_pred__*.parquet",
        "transformacao_matematica": "identica ao componente benchmark: "
                                    "R2_oos nao centralizado",
        "unidade": "modelo x target x horizonte",
        "justificativa": "a formula publicada e inequivoca e coincide com o "
                         "componente de benchmark; nao gera numero adicional",
        "gera_numero_proprio": False,
    },
    ("leow_lindenthal_2025", "pooling"): {
        "aplicavel": True,
        "artefato_nosso_consumido": "outputs/predictions/1[12]_pred__*.parquet",
        "transformacao_matematica": "agrupar erros entre ativos e ao longo do "
                                    "tempo antes de razao de somas",
        "unidade": "painel agrupado dentro de target x horizonte",
        "justificativa": "e a convencao de agregacao deles, e o nosso suporte "
                         "permite aplica-la sem alterar previsao",
        "gera_numero_proprio": False,
    },
    ("leow_lindenthal_2025", "unidade_de_analise"): {
        "aplicavel": False,
        "motivo": "REIT x MES. Aplicar exigiria mudar a frequencia dos nossos "
                  "produtos, o que o protocolo proibe. Diferenca de desenho, "
                  "registrada e nao emulada.",
    },
    ("jenett_et_al_2025", "benchmark"): {
        "aplicavel": True,
        "artefato_nosso_consumido": "outputs/predictions/1[12]_pred__*.parquet",
        "transformacao_matematica": "R2 = 1 - SSE(xgboost) / SSE(lasso), no "
                                    "suporte comum aos dois",
        "unidade": "target x horizonte",
        "justificativa": "o LASSO existe no nosso conjunto, a familia portadora "
                         "deles e XGBoost e a nossa unidade observacional ja e "
                         "ativo x semana, igual a deles",
        "metrica_usada": "a NOSSA, declarada, porque a publicada e ambigua "
                         "(S00-I01). O componente harmonizado e o BENCHMARK.",
    },
    ("jenett_et_al_2025", "unidade_de_analise"): {
        "aplicavel": True,
        "artefato_nosso_consumido": "outputs/predictions/1[12]_pred__*.parquet",
        "transformacao_matematica": "nenhuma: a unidade deles ja e a nossa",
        "unidade": "ativo x semana",
        "justificativa": "coincidencia de desenho, nao harmonizacao",
        "gera_numero_proprio": False,
    },
    ("goswami_uddin_2026", "unidade_de_analise"): {
        "aplicavel": False,
        "motivo": "firma x MES. Mudar a frequencia e proibido.",
    },
    ("habbab_et_al_2025", "benchmark"): {
        "aplicavel": False,
        "motivo": "HLTM, TBATS e ARIMA nao existem entre as nossas previsoes "
                  "congeladas, e produzi-las exigiria TREINAR, o que o "
                  "protocolo proibe. Alem disso o alvo deles e PRECO.",
    },
    ("habbab_et_al_2025", "unidade_de_analise"): {
        "aplicavel": False,
        "motivo": "ativo x DIA, e alvo PRECO.",
    },
    ("wu_wang_2024", "definicao_exata_da_metrica"): {
        "aplicavel": False,
        "motivo": "estatistica de Wald por quantil sobre serie de indice, "
                  "dentro da amostra. Nao ha previsao OOS a avaliar.",
    },
    ("wu_wang_2024", "unidade_de_analise"): {
        "aplicavel": False,
        "motivo": "serie temporal de INDICE agregado; nao ha corte transversal.",
    },
    ("wu_wang_2024", "inferencia"): {
        "aplicavel": False,
        "motivo": "inferencia causal dentro da amostra; nao harmonizavel com "
                  "avaliacao de previsao fora da amostra.",
    },
}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def carregar(alvo: str, h: int) -> dict:
    saida = {}
    for f in sorted(PRED.glob("1[12]_pred__*__%s__h%d__j*.parquet" % (alvo, h))):
        modelo = RX.search(f.name).group(1)
        d = pd.read_parquet(f, columns=["FII", "week", "split_role",
                                        "y_true", "y_pred"])
        d = d[(d.split_role == "test") & np.isfinite(d.y_true)
              & np.isfinite(d.y_pred)]
        saida.setdefault(modelo, []).append(d[["FII", "week", "y_true", "y_pred"]])
    return {k: pd.concat(v, ignore_index=True) for k, v in saida.items()}


def main() -> int:
    ap = argparse.ArgumentParser(description="Sensibilidade a convencoes publicadas.")
    ap.add_argument("--preflight", action="store_true")
    args = ap.parse_args()
    t0 = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    prot = yaml.safe_load(open(RAIZ / "config" / "protocolo_fase5_secundaria.yaml",
                               encoding="utf-8"))
    it = prot["item_6_sensibilidade_ao_protocolo"]
    regra = it["quais_protocolos_reproduzir"]["regra_de_inclusao_numerica"]
    if regra != "SOMENTE_REPRODUZIVEL_EXATAMENTE":
        raise SystemExit("regra de inclusão numérica não é a congelada")
    if it["como_reportar_a_divergencia"]["inferencia"] is not False:
        raise SystemExit("o S06 é DESCRITIVO; inferencia deve ser false")

    # ---- TRAVA DE HASH: o predecessor falha explicitamente
    mp = REPORTS / "fase5_matriz_literatura_protocolos.csv"
    h_atual = sha256(mp)
    if h_atual == HASH_PREDECESSOR:
        raise SystemExit(
            "matriz da ETAPA 0 é o hash PREDECESSOR %s, supersedido por S00-I01. "
            "O canônico é %s. Reexecute o S00 antes do S06."
            % (HASH_PREDECESSOR[:16], HASH_CANONICO[:16]))
    if h_atual != HASH_CANONICO:
        raise SystemExit("matriz da ETAPA 0 com hash inesperado %s; canônico %s"
                         % (h_atual[:16], HASH_CANONICO[:16]))
    print("S06 · sensibilidade a convenções publicadas | matriz %s (canônico)"
          % h_atual[:16])

    m = pd.read_csv(mp)
    ev = m[m.elemento.isin(COMPONENTES_AVALIATIVOS)].copy()
    ev["elegivel_por_estado"] = (ev.estado_harmonizacao == EXATO) & ev.entra_no_S06
    ev["aplicavel"] = [
        APLICABILIDADE.get((a, e), {}).get("aplicavel", False)
        for a, e in zip(ev.artigo, ev.elemento)]
    ev["gera_numero"] = [
        bool(ev.elegivel_por_estado.iloc[i]) and bool(ev.aplicavel.iloc[i])
        and APLICABILIDADE.get((ev.artigo.iloc[i], ev.elemento.iloc[i]), {})
        .get("gera_numero_proprio", True)
        for i in range(len(ev))]
    ev["motivo_nao_aplicavel"] = [
        APLICABILIDADE.get((a, e), {}).get("motivo", "")
        for a, e in zip(ev.artigo, ev.elemento)]
    for c in ("artefato_nosso_consumido", "transformacao_matematica", "unidade",
              "justificativa"):
        ev[c] = [APLICABILIDADE.get((a, e), {}).get(c, "")
                 for a, e in zip(ev.artigo, ev.elemento)]

    inv = (ev.groupby("artigo")
           .agg(n_componentes=("elemento", "size"),
                n_exatos=("elegivel_por_estado", "sum"),
                n_aplicaveis=("aplicavel", "sum"),
                n_geram_numero=("gera_numero", "sum")).reset_index())
    print("\n=== INVENTÁRIO DE COMPONENTES AVALIATIVOS ===")
    print(inv.to_string(index=False))
    for e in ("REPRODUZIVEL_PARCIALMENTE", "NAO_HARMONIZAVEL",
              "INFORMACAO_INSUFICIENTE"):
        n = int((ev.estado_harmonizacao == e).sum())
        print("  %-28s %d componentes — descrição apenas" % (e, n))

    # ---- travas do preflight
    erros = []
    if (ev[ev.artigo == "cohen_burinskas_fateye_2026"].gera_numero).any():
        erros.append("Cohen gerando número")
    nao_exato = ev[(ev.estado_harmonizacao != EXATO) & ev.gera_numero]
    if len(nao_exato):
        erros.append("cálculo associado a estado diferente de EXATO")
    if erros:
        raise SystemExit("travas violadas: %s" % erros)

    if args.preflight:
        print("\n  hash canônico conferido · predecessor faria falhar")
        print("  Cohen em cálculo numérico: 0")
        print("  cálculos com estado != EXATO: 0")
        print("  fórmula, suporte e artefato registrados ANTES do cálculo: sim")
        print("  travas: OK · nenhum artefato gravado")
        return 0

    # ---- CÁLCULO, só dos componentes que geram número
    alvos = sorted({RX.search(f.name).group(2) for f in PRED.glob("1[12]_pred__*.parquet")})
    horizs = sorted({int(RX.search(f.name).group(3)) for f in PRED.glob("1[12]_pred__*.parquet")})
    linhas = []
    for r in ev[ev.gera_numero].itertuples():
        for alvo in alvos:
            for h in horizs:
                preds = carregar(alvo, h)
                if r.artigo == "leow_lindenthal_2025":
                    bench, modelos = "retorno_zero", sorted(preds)
                else:
                    bench, modelos = "lasso", ["xgboost"]
                if bench not in preds:
                    continue
                for mo in modelos:
                    if mo in ("ols",):
                        continue
                    s = B.suporte_comum(preds, mo, [bench])
                    if not len(s):
                        continue
                    res = B.r2_contra(s.y_true.to_numpy(float),
                                      s.pred_modelo.to_numpy(float),
                                      s["pred_%s" % bench].to_numpy(float),
                                      30, e_referencia=(mo == bench))
                    linhas.append({
                        "artigo": r.artigo, "componente_avaliativo": r.elemento,
                        "convencao_publicada": r.valor[:160],
                        "transformacao_matematica": r.transformacao_matematica,
                        "unidade": r.unidade, "benchmark_aplicado": bench,
                        "model": mo, "target": alvo, "horizon": h,
                        "n_obs_suporte": int(len(s)), **res})
    d = pd.DataFrame(linhas)
    d["sinal"] = d.r2_oos_benchmark.map(B.sinal)

    ev.to_csv(REPORTS / "S06_inventario_componentes.csv", index=False)
    d.to_parquet(REPORTS / "S06_sensibilidade_protocolo.parquet", index=False)

    manifesto = {
        "script": "S06_sensibilidade_protocolo.py", "run_id": run_id,
        "etapa": "ETAPA 5 da camada secundaria da Fase 5",
        "pre_especificado": False, "natureza": "DESCRITIVA_SECUNDARIA",
        "inferencia": False,
        "nomenclatura": "sensitivity to published evaluation conventions",
        "nomenclatura_proibida": "replication of the published studies",
        "hash_script": sha256(RAIZ / "scripts" / "S06_sensibilidade_protocolo.py"),
        "matriz_literatura": {"sha256_canonico": h_atual,
                              "sha256_predecessor_supersedido": HASH_PREDECESSOR,
                              "incidente": "S00-I01"},
        "unidade_conceitual": "artigo x componente_avaliativo_harmonizavel",
        "dois_portoes": ["estado na matriz = REPRODUZIVEL_EXATAMENTE",
                         "aplicabilidade matematica aos nossos artefatos"],
        "nao_alterado": ["dados", "target", "horizonte", "previsao", "modelo",
                         "tuning", "treinamento", "refit", "features"],
        "cohen_em_calculo_numerico": False,
        "inventario": inv.to_dict("records"),
        "contagens": {"linhas": int(len(d)),
                      "artigos_com_numero": int(d.artigo.nunique()) if len(d) else 0,
                      "artigos_sem_numero": int(
                          len(inv) - (d.artigo.nunique() if len(d) else 0)),
                      "por_status": d.status.value_counts().to_dict() if len(d) else {}},
        "achado_do_S01_que_o_S06_nao_contraria":
            "zero e media_historica_train_global produziram classificacao "
            "praticamente identica, com 0 discordancias de sinal em 110 "
            "comparacoes. A divergencia com Leow e Lindenthal NAO se atribui ao "
            "benchmark zero.",
        "versoes": {x: __import__(x).__version__ for x in ("numpy", "pandas", "pyarrow")},
        "recursos": {"tempo_s": round(time.time() - t0, 1),
                     "uso_de_infraestrutura_paga": False, "custo_externo_usd": 0.0},
        "hashes_artefatos": {n: sha256(REPORTS / n) for n in (
            "S06_inventario_componentes.csv", "S06_sensibilidade_protocolo.parquet")},
    }
    mfp = RAIZ / "logs" / "manifests" / ("S06_sensibilidade_protocolo__%s.json" % run_id)
    mfp.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2, default=str),
                   encoding="utf-8")
    print("\n  linhas %d · artigos com número %d · %.1f s"
          % (len(d), d.artigo.nunique() if len(d) else 0, time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
