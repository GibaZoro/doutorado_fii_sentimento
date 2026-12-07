#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
13_avaliar_previsoes_oos.py — Métricas fora da amostra.

CONTRATO (ver MANIFESTO_SCRIPTS.md, gerado de src/glaciano/manifesto.py)

  Entradas
    outputs/predictions/11_*.parquet
    outputs/predictions/12_*.parquet
    outputs/reports/11_classificacao_modelos.csv
    outputs/reports/12_classificacao_modelos.csv
    data/processed/09_splits_walkforward.parquet
    config/config.yaml

  Saídas
    outputs/reports/13_metricas_oos.parquet
    outputs/reports/13_rankic_semanal.parquet
    outputs/reports/13_definicao_metricas.csv
    logs/manifests/13_avaliar_previsoes_oos__<run_id>.json

  Consumidores: 14, 17, RM03, RM04

NÃO RETREINA NADA. Lê previsões já congeladas pelo 11 e pelo 12; nenhum modelo
serializado é carregado. Observar o TEST aqui não pode voltar para trás — não se
amplia grade, não se troca referência, não se escolhe finalista.

CONVENÇÕES CONGELADAS EM 09/09/2026, lidas do config e nunca fixadas aqui:

    rankic_metodo                       spearman
    rankic_minimo_fundos                10
    n_minimo_por_metrica                30
    acerto_direcional_tratamento_zero   excluir_zeros

O SUPORTE É DEFINIDO ANTES DO CÁLCULO, EXPLICITAMENTE, E NUNCA DELEGADO À
`nan_policy` de biblioteca. Convenção de biblioteca não é definição científica:
foi exatamente confiar nela que produziu os quatro incidentes de 09/09/2026.

    escalares          y_true finito E y_pred finito
    acerto direcional  o anterior E y_true != 0 E y_pred != 0
    rankic semanal     pares finitos na semana E n_fundos >= 10
                       E variância transversal de y_true > 0
                       E variância transversal de y_pred > 0

CÉLULA SEM SUPORTE NÃO É CÉLULA AUSENTE. Toda combinação permanece no resultado
com valor nulo, `status_metrica` declarado e `n_obs` observado. Métrica inválida
nunca vira zero, nunca herda o valor da janela anterior e nunca desaparece. E
`status_metrica = OK` obriga valor finito — há guarda dura para isso.

DUAS COBERTURAS, QUE RESPONDEM PERGUNTAS DIFERENTES E NUNCA SE MISTURAM:

    cobertura_absoluta        = n_obs_utilizaveis / n_obs_test_elegiveis
                                quanto do TEST elegível o modelo cobre
    cobertura_comum_relativa  = n_obs_suporte_comum / n_obs_suporte_proprio
                                quanto do próprio suporte sobrevive ao pareamento

`media_historica_train_por_fii` tem cobertura_absoluta média de 0,6135 e
cobertura_comum_relativa de 1,0. A coluna única `cobertura_relativa` da primeira
versão dava 1,0 para um modelo que cobre 61% do TEST — ver 13-I02.

DOIS SUPORTES, SEMPRE. `proprio` usa as observações utilizáveis do modelo
avaliado; `comum` usa a interseção do que é utilizável em TODOS os modelos da
célula. O comum é a camada mais conservadora e fica limitado pela cobertura da
média por FII; para comparar modelos de cobertura integral entre si, o `proprio`
já é pareado, e `cobertura_absoluta` permite verificar isso célula a célula.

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
from scipy import stats                                     # noqa: E402

from glaciano import config as cfgmod                       # noqa: E402
from glaciano import metricas as mt                         # noqa: E402

PREDICTIONS = RAIZ / "outputs" / "predictions"
REPORTS = RAIZ / "outputs" / "reports"
PROCESSED = RAIZ / "data" / "processed"
# SAIDA separada de REPORTS: --saida-teste redireciona so a ESCRITA, para a
# prova de equivalencia nao poder tocar nem ler errado os artefatos canonicos.
SAIDA = REPORTS

ESCALARES = ["mae", "mse", "rmse", "r2_oos", "acerto_direcional"]
PADRAO = re.compile(r"^1[12]_pred__(.+?)__(retorno_\w+?)__h(\d+)__(j\d+)\.parquet$")


def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# --------------------------------------------------------------- métricas

def utilizavel(d: pd.DataFrame) -> pd.Series:
    """Delegado a glaciano.metricas — motor único, compartilhado com o 14."""
    return mt.suporte_finito(d.y_true, d.y_pred)


def escalares(y, p, y_ref, n_min: int, zero: str):
    return mt.escalares(y, p, y_ref, n_min, zero)


def rankic_semanal(d: pd.DataFrame, min_fundos: int) -> pd.DataFrame:
    return mt.calcular_rankic_semanal(d, min_fundos, "spearman")


# ------------------------------------------------------------------ execução

def main() -> int:
    ap = argparse.ArgumentParser(description="Avalia as previsões OOS do 11 e do 12.")
    ap.add_argument("--somente-celula", default="",
                    help="target:horizon:window, para diagnóstico")
    ap.add_argument("--saida-teste", default="",
                    help="diretório alternativo de saída, para prova de "
                         "equivalência sem tocar os artefatos canônicos")
    args = ap.parse_args()

    global SAIDA
    if args.saida_teste:
        SAIDA = Path(args.saida_teste)
        SAIDA.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    cfg = cfgmod.carregar(RAIZ / "config" / "config.yaml")

    metodo = cfgmod.exigir(cfg, "avaliacao.rankic_metodo")
    min_fundos = int(cfgmod.exigir(cfg, "avaliacao.rankic_minimo_fundos"))
    n_min = int(cfgmod.exigir(cfg, "avaliacao.n_minimo_por_metrica"))
    zero = cfgmod.exigir(cfg, "avaliacao.acerto_direcional_tratamento_zero")
    referencia = cfgmod.exigir(cfg, "modelos.referencia_principal")
    if metodo != "spearman":
        raise SystemExit("rankic_metodo=%s não implementado" % metodo)

    print("13 · avaliação OOS")
    print("  rankic            : %s, mínimo %d fundos por semana" % (metodo, min_fundos))
    print("  n mínimo métrica  : %d observações" % n_min)
    print("  acerto direcional : %s" % zero)
    print("  referência R²_OOS : %s" % referencia)

    cls = pd.concat([pd.read_csv(REPORTS / "11_classificacao_modelos.csv"),
                     pd.read_csv(REPORTS / "12_classificacao_modelos.csv")],
                    ignore_index=True)
    admis = cls.set_index("model")

    arquivos = sorted(list(PREDICTIONS.glob("11_pred__*.parquet")) +
                      list(PREDICTIONS.glob("12_pred__*.parquet")))
    idx = {}
    for f in arquivos:
        m = PADRAO.match(f.name)
        if not m:
            raise SystemExit("nome fora do padrão: %s" % f.name)
        modelo, target, h, w = m.group(1), m.group(2), int(m.group(3)), m.group(4)
        idx.setdefault((target, h, w), {})[modelo] = f
    print("  arquivos          : %d | células: %d | modelos: %d"
          % (len(arquivos), len(idx), len({m for c in idx.values() for m in c})))

    if args.somente_celula:
        t, h, w = args.somente_celula.split(":")
        idx = {k: v for k, v in idx.items() if k == (t, int(h), w)}

    metricas: List[Dict[str, Any]] = []
    rankics: List[pd.DataFrame] = []
    sem_referencia = []

    for (target, h, w), modelos in sorted(idx.items()):
        dados = {}
        for modelo, f in modelos.items():
            d = pd.read_parquet(f)
            if (d.split_role != "test").any():
                raise SystemExit("previsão fora do TEST em %s" % f.name)
            dados[modelo] = d.set_index(["FII", "week"]).sort_index()

        if referencia not in dados:
            sem_referencia.append((target, h, w))

        # ELEGÍVEIS é o TEST da célula; UTILIZÁVEL é o que cada modelo consegue
        # prever. Os dois números são diferentes e não podem virar um só.
        elegiveis = None
        for d in dados.values():
            elegiveis = d.index if elegiveis is None else elegiveis.union(d.index)
        n_elegiveis = len(elegiveis)

        uteis = {m: d[utilizavel(d)] for m, d in dados.items()}

        # Suporte comum: interseção do que é UTILIZÁVEL em todos os modelos —
        # é essa a base pareada. Interseccionar as linhas do arquivo daria uma
        # comparação entre conjuntos que um dos modelos não consegue prever.
        comum = None
        for d in uteis.values():
            comum = d.index if comum is None else comum.intersection(d.index)

        for modelo, d in sorted(dados.items()):
            info = admis.loc[modelo] if modelo in admis.index else None
            proprio = uteis[modelo]
            n_nao_finito = len(d) - len(proprio)
            for suporte, sub in (("proprio", proprio),
                                 ("comum", proprio.loc[proprio.index.isin(comum)])):
                y = sub.y_true.to_numpy("float64")
                p = sub.y_pred.to_numpy("float64")
                y_ref = None
                if referencia in uteis:
                    r = uteis[referencia].reindex(sub.index)
                    if len(r) and np.isfinite(r.y_pred).all():
                        y_ref = r.y_pred.to_numpy("float64")

                res = escalares(y, p, y_ref, n_min, zero)

                sw = sub.reset_index()
                rk = rankic_semanal(sw, min_fundos)
                validas = rk[rk.status_rankic == "OK"]
                if suporte == "proprio":
                    rk2 = rk.copy()
                    rk2.insert(0, "window", w); rk2.insert(0, "horizon", h)
                    rk2.insert(0, "target", target); rk2["model"] = modelo
                    rk2["scenario"] = sub.scenario.iloc[0] if len(sub) else None
                    rankics.append(rk2)
                res["rankic"] = mt.agregar_rankic(rk, len(sub))

                base = {"target": target, "horizon": h, "window": w,
                        "model": modelo,
                        "scenario": sub.scenario.iloc[0] if len(sub) else None,
                        "suporte": suporte,
                        "n_fundos": int(sw.FII.nunique()) if len(sw) else 0,
                        "n_semanas": int(sw.week.nunique()) if len(sw) else 0,
                        "n_obs_test_elegiveis": n_elegiveis,
                        "n_obs_utilizaveis": len(proprio),
                        "n_y_pred_nao_finito": n_nao_finito,
                        # DUAS COBERTURAS, NUNCA MISTURADAS. A absoluta responde
                        # "quanto do TEST elegível este modelo cobre"; a comum
                        # responde "quanto do próprio suporte sobrevive ao
                        # pareamento". Na primeira versão só existia a segunda,
                        # e ela dava 1,0 para um modelo que cobre 40% do TEST.
                        **mt.calcular_cobertura(len(proprio), n_elegiveis,
                                                len(sub), len(proprio)),
                        "status_modelo": None if info is None else info.status_modelo,
                        "admissivel_comparacao_principal":
                            None if info is None
                            else int(info.admissivel_comparacao_principal)}
                for met, r in res.items():
                    # Valor nulo com status OK foi o defeito central da primeira
                    # versão: 752 células apareciam como calculadas e não eram.
                    if r["status"] == "OK" and not np.isfinite(r["value"]):
                        raise SystemExit(
                            "valor não finito com status OK em %s %s h%d %s %s/%s"
                            % (met, modelo, h, w, target, suporte))
                    linha = dict(base)
                    linha["metric"] = met
                    linha["value"] = r["value"]
                    linha["n_obs"] = r["n_obs"]
                    linha["status_metrica"] = r["status"]
                    for extra in ("n_obs_direcional", "n_excluidos_zero_y_true",
                                  "n_excluidos_zero_y_pred", "n_excluidos_zero_ambos",
                                  "n_semanas_rankic_validas",
                                  "n_semanas_rankic_invalidas"):
                        linha[extra] = r.get(extra)
                    metricas.append(linha)
        print("  %-14s h=%-3d %s  %d modelos · elegíveis %d · suporte comum %d"
              % (target, h, w, len(dados), n_elegiveis, len(comum)))

    met = pd.DataFrame(metricas)
    rk = pd.concat(rankics, ignore_index=True)

    SAIDA.mkdir(parents=True, exist_ok=True)
    met.to_parquet(SAIDA / "13_metricas_oos.parquet", index=False)
    rk.to_parquet(SAIDA / "13_rankic_semanal.parquet", index=False)

    definicoes = pd.DataFrame([
        {"metrica": "mae", "formula": "mean(|y_pred - y_true|)",
         "unidade_observacional": "observacao OOS (FII x semana)",
         "agregacao": "media simples sobre as observacoes da celula",
         "direcao_favoravel": "menor_melhor", "n_minimo": n_min,
         "tratamento_missing": "observacao sem y_true nao entra; celula abaixo do "
                               "minimo recebe valor nulo com status N_INSUFICIENTE",
         "tratamento_zero": "nao se aplica", "referencia": ""},
        {"metrica": "mse", "formula": "mean((y_pred - y_true)^2)",
         "unidade_observacional": "observacao OOS (FII x semana)",
         "agregacao": "media simples sobre as observacoes da celula",
         "direcao_favoravel": "menor_melhor", "n_minimo": n_min,
         "tratamento_missing": "idem mae", "tratamento_zero": "nao se aplica",
         "referencia": ""},
        {"metrica": "rmse", "formula": "sqrt(mean((y_pred - y_true)^2))",
         "unidade_observacional": "observacao OOS (FII x semana)",
         "agregacao": "raiz da media simples", "direcao_favoravel": "menor_melhor",
         "n_minimo": n_min, "tratamento_missing": "idem mae",
         "tratamento_zero": "nao se aplica", "referencia": ""},
        {"metrica": "r2_oos", "formula": "1 - SSE_modelo / SSE_referencia",
         "unidade_observacional": "observacao OOS (FII x semana)",
         "agregacao": "razao de somas de quadrados no MESMO suporte do modelo",
         "direcao_favoravel": "maior_melhor", "n_minimo": n_min,
         "tratamento_missing": "sem referencia no suporte, status "
                               "SEM_REFERENCIA_NO_SUPORTE",
         "tratamento_zero": "SSE_referencia = 0 produz status SSE_REFERENCIA_ZERO",
         "referencia": referencia},
        {"metrica": "acerto_direcional",
         "formula": "mean(sign(y_pred) == sign(y_true)) sobre observacoes com "
                    "y_true != 0 e y_pred != 0",
         "unidade_observacional": "observacao OOS (FII x semana)",
         "agregacao": "proporcao sobre o suporte direcional",
         "direcao_favoravel": "maior_melhor", "n_minimo": n_min,
         "tratamento_missing": "idem mae",
         "tratamento_zero": "excluir_zeros — zero sai do denominador, nunca conta "
                            "como acerto nem como erro; modelo sem suporte apos a "
                            "exclusao recebe status SEM_SUPORTE_APOS_EXCLUSAO_ZERO",
         "referencia": ""},
        {"metrica": "rankic",
         "formula": "spearman(y_pred, y_true) no transversal da semana, media "
                    "sobre as semanas validas",
         "unidade_observacional": "transversal semanal (FIIs de uma semana)",
         "agregacao": "media das correlacoes semanais validas; a serie semanal e "
                      "preservada em 13_rankic_semanal.parquet e nunca substituida",
         "direcao_favoravel": "maior_melhor", "n_minimo": min_fundos,
         "tratamento_missing": "semana com menos de %d fundos entra no artefato "
                               "semanal com rankic nulo e status INSUFICIENTE_FUNDOS; "
                               "sem variacao transversal, status "
                               "VARIANCIA_TRANSVERSAL_INSUFICIENTE" % min_fundos,
         "tratamento_zero": "nao se aplica — postos, nao magnitudes",
         "referencia": ""},
    ])
    sup_escalar = "y_true finito AND y_pred finito"
    definicoes["suporte"] = [
        sup_escalar, sup_escalar, sup_escalar, sup_escalar,
        sup_escalar + " AND y_true != 0 AND y_pred != 0",
        "pares finitos na semana AND n_fundos >= %d AND variancia transversal de "
        "y_true > 0 AND variancia transversal de y_pred > 0" % min_fundos]
    definicoes["suporte_definido_antes_do_calculo"] = True
    definicoes["metodo"] = ["", "", "", "", "", metodo]
    definicoes["minimo_fundos"] = ["", "", "", "", "", min_fundos]
    definicoes.to_csv(SAIDA / "13_definicao_metricas.csv", index=False,
                      encoding="utf-8")

    incidentes = [
        {"incidente": "13-I01", "tipo": "definicao de suporte",
         "causa": "RankIC calculado sem filtrar previamente os pares finitos; "
                  "scipy.stats.spearmanr propaga NaN por padrao e devolvia rho "
                  "nao finito",
         "efeito": "media_historica_train_por_fii com RankIC falsamente indefinido "
                   "em 4.888 de 4.888 semanas, rotuladas como "
                   "VARIANCIA_TRANSVERSAL_INSUFICIENTE quando o transversal tinha "
                   "de 30 a 202 valores distintos",
         "artefatos_afetados": ["13_rankic_semanal.parquet", "13_metricas_oos.parquet"],
         "afetou_11": False, "afetou_12": False, "necessidade_de_retreinamento": False,
         "correcao": "filtrar y_true e y_pred finitos ANTES de contar fundos, medir "
                     "variancia e chamar Spearman",
         "evidencia_de_fechamento": "semanas que deveriam ser definidas 4.888; "
                                    "efetivamente definidas 4.888; divergencias 0"},
        {"incidente": "13-I02", "tipo": "semantica de metrica",
         "causa": "coluna unica cobertura_relativa media suporte_comum/suporte_proprio "
                  "e era lida como cobertura do TEST",
         "efeito": "cobertura_relativa = 1,0 para um modelo que cobre 61% do TEST "
                   "elegivel",
         "artefatos_afetados": ["13_metricas_oos.parquet"],
         "afetou_11": False, "afetou_12": False, "necessidade_de_retreinamento": False,
         "correcao": "separar cobertura_absoluta (n_obs_utilizaveis / "
                     "n_obs_test_elegiveis) de cobertura_comum_relativa "
                     "(n_obs_suporte_comum / n_obs_suporte_proprio)",
         "evidencia_de_fechamento": "media_historica_train_por_fii: "
                                    "cobertura_absoluta 0,3968 a 0,8927, media 0,6135; "
                                    "cobertura_comum_relativa 1,0; demais 13 modelos "
                                    "com cobertura_absoluta 1,0"},
        {"incidente": "13-I03", "tipo": "status inconsistente com valor",
         "causa": "status derivado apenas do tamanho do suporte, sem conferir se o "
                  "valor resultante era finito",
         "efeito": "752 celulas com valor NaN e status_metrica = OK — apareciam como "
                   "calculadas e nao eram",
         "artefatos_afetados": ["13_metricas_oos.parquet"],
         "afetou_11": False, "afetou_12": False, "necessidade_de_retreinamento": False,
         "correcao": "guarda dura: valor nao finito com status OK derruba a execucao",
         "evidencia_de_fechamento": "valores nao finitos com status OK: 0"},
        {"incidente": "13-I04", "tipo": "contaminacao silenciosa de metrica",
         "causa": "NaN de y_pred entrava no acerto direcional; NaN == 0 e falso, entao "
                  "a previsao ausente passava pelo filtro de zeros, virava sign(NaN) e "
                  "a comparacao com sign(y_true) resultava falsa",
         "efeito": "265.015 observacoes sem previsao CONTADAS IMPLICITAMENTE COMO ERRO, "
                   "produzindo valor plausivel e errado — nenhuma contagem de linhas "
                   "detectaria",
         "artefatos_afetados": ["13_metricas_oos.parquet"],
         "afetou_11": False, "afetou_12": False, "necessidade_de_retreinamento": False,
         "correcao": "filtrar pares finitos antes do tratamento dos zeros e antes de "
                     "sign()",
         "evidencia_de_fechamento": "acerto_direcional so sobre pares finitos e nao "
                                    "nulos; retorno_zero permanece "
                                    "SEM_SUPORTE_APOS_EXCLUSAO_ZERO em 94/94"},
    ]
    (SAIDA / "13_incidentes.json").write_text(
        json.dumps(incidentes, ensure_ascii=False, indent=2), encoding="utf-8")

    artefatos = {n: sha256(SAIDA / n) for n in
                 ("13_metricas_oos.parquet", "13_rankic_semanal.parquet",
                  "13_definicao_metricas.csv", "13_incidentes.json")}

    manifesto = {
        "script": "13_avaliar_previsoes_oos.py", "run_id": run_id,
        "ambiente": "local",
        "convencoes_congeladas": {
            "rankic_metodo": metodo, "rankic_minimo_fundos": min_fundos,
            "n_minimo_por_metrica": n_min,
            "acerto_direcional_tratamento_zero": zero,
            "r2_oos_referencia": referencia,
            "decidido_em": "2026-09-09"},
        "versoes": {m: __import__(m).__version__ for m in
                    ("numpy", "pandas", "scipy", "pyarrow")},
        "implementacao_rankic": "scipy.stats.spearmanr — empates por postos medios",
        "escopo": {
            "arquivos_de_previsao": len(arquivos),
            "celulas": len(idx),
            "modelos": int(met.model.nunique()),
            "linhas_metricas": len(met),
            "linhas_rankic_semanal": len(rk),
            "suportes": sorted(met.suporte.unique().tolist())},
        "definicao_de_suporte": {
            "escalares": "y_true finito AND y_pred finito",
            "acerto_direcional": "y_true finito AND y_pred finito AND y_true != 0 "
                                 "AND y_pred != 0",
            "rankic_semanal": "pares finitos na semana AND n_fundos >= %d AND "
                              "variancia transversal de y_true > 0 AND variancia "
                              "transversal de y_pred > 0" % min_fundos,
            "nan_policy_de_biblioteca_nao_e_definicao": True},
        "coberturas": {
            "cobertura_absoluta": "n_obs_utilizaveis / n_obs_test_elegiveis",
            "cobertura_comum_relativa":
                "n_obs_suporte_comum / n_obs_suporte_proprio",
            "nunca_misturadas": True},
        "incidentes": [i["incidente"] for i in incidentes],
        "hashes_artefatos": artefatos,
        "nao_retreina": True,
        "modelos_serializados_carregados": 0,
        "afetou_11": False, "afetou_12": False,
        "celulas_sem_referencia": sem_referencia,
        "segundos": round(time.time() - t0, 1),
    }
    mp = RAIZ / "logs" / "manifests" / ("13_avaliar_previsoes_oos__%s.json" % run_id)
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2, default=str),
                  encoding="utf-8")

    print("\n" + "=" * 66)
    print("  linhas de métrica      : %d" % len(met))
    print("  linhas de rankic semanal: %d" % len(rk))
    print("  modelos                : %d" % met.model.nunique())
    print("  células sem referência : %d" % len(sem_referencia))
    print("  manifesto              : %s" % mp.name)
    print("  tempo                  : %.1f s" % (time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
