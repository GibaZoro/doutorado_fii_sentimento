#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
05_construir_painel_mercado_minimo.py — Universo operacional mínimo.

CONTRATO (ver MANIFESTO_SCRIPTS.md, gerado de src/glaciano/manifesto.py)

  Entradas
    data/processed/03_painel_semanal_amplo.parquet
    outputs/reports/04_*.csv
    config/config.yaml

  Saídas
    data/processed/05_universo_operacional.parquet
    outputs/reports/05_registro_universo.csv
    outputs/reports/05_exclusoes_fundos.csv
    outputs/reports/05_exclusoes_observacoes.csv
    outputs/reports/05_config_universo.csv
    logs/manifests/05_construir_painel_mercado_minimo__<run_id>.json

  Consumidores: 06, RM01, RM02, RM07

REGRA PROSPECTIVA. A elegibilidade de (FII, t) usa somente informação conhecida
até t: contagem acumulada até t e atividade na janela [t-k+1, t]. Nenhum fundo é
excluído por informação futura; um fundo que só passa a negociar em 2020 é
inelegível em 2015 e elegível depois, na mesma série.

SEMANA SEM NEGOCIAÇÃO NÃO É, SOZINHA, EXCLUSÃO. O painel prevê stale fill de uma
semana, e painel amplo não é universo operacional. Quem decide é a conjunção dos
quatro critérios, não a ausência de negócio na semana.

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
from typing import Any, Dict, List, Tuple

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import numpy as np                                          # noqa: E402
import pandas as pd                                         # noqa: E402

from glaciano import config as cfgmod                       # noqa: E402

PROCESSED = RAIZ / "data" / "processed"
REPORTS = RAIZ / "outputs" / "reports"

MOTIVOS = ["SEM_PRECO_VALIDO", "PRECO_ACIMA_IDADE_MAXIMA",
           "HISTORICO_NEGOCIADO_INSUFICIENTE", "ATIVIDADE_RECENTE_INSUFICIENTE"]


def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as fh:
        for bloco in iter(lambda: fh.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


# --------------------------------------------------------------- config

def ler_cenarios(cfg: Dict[str, Any]) -> "Dict[str, Dict[str, Any]]":
    """
    Lê `universo.regra` e valida cada cenário antes de aplicar qualquer um.

    INVERSÃO DE CONVENÇÃO, deliberada e verificada aqui: em todo o resto do
    config `null` significa decisão pendente e o script falha. Dentro de um
    cenário de universo, `null` significa critério NÃO APLICADO naquele cenário —
    é o que define o S5. Para que a inversão não vire porta dos fundos, os dois
    campos de atividade recente têm de ser nulos JUNTOS: um só nulo é erro de
    escrita, não cenário.
    """
    regra = cfgmod.exigir(cfg, "universo.regra")
    if "principal" not in regra:
        raise SystemExit("universo.regra não declara o cenário `principal`.")

    cenarios: Dict[str, Dict[str, Any]] = {}
    for nome, c in regra.items():
        falta = [k for k in ("scenario_id", "minimo_semanas_negociadas_acumuladas",
                             "idade_preco_maxima_semanas", "exigir_preco_valido",
                             "modo_temporal") if c.get(k) is None]
        if falta:
            raise SystemExit(
                "cenário de universo {!r} sem {}: campo obrigatório nulo é decisão "
                "pendente, não critério desligado.".format(nome, falta))
        if c["modo_temporal"] != "as_of_week":
            raise SystemExit(
                "cenário {!r} pede modo_temporal={!r}; o 05 implementa somente "
                "as_of_week.".format(nome, c["modo_temporal"]))
        janela = c.get("janela_atividade_recente_semanas")
        minimo = c.get("minimo_semanas_negociadas_recentes")
        if (janela is None) != (minimo is None):
            raise SystemExit(
                "cenário {!r}: janela_atividade_recente_semanas e "
                "minimo_semanas_negociadas_recentes precisam ser nulos JUNTOS. "
                "Um só nulo não define cenário.".format(nome))
        cenarios[nome] = c
    ids = [c["scenario_id"] for c in cenarios.values()]
    if len(set(ids)) != len(ids):
        raise SystemExit("scenario_id repetido em universo.regra: {}".format(ids))
    return cenarios


# ----------------------------------------------------- componentes da regra

def componentes(painel: pd.DataFrame, janelas: List[int]) -> pd.DataFrame:
    """
    Calcula os COMPONENTES da regra, uma vez, para todos os cenários.

    O parquet leva os componentes e não apenas o veredito: a RM01 conta
    n_funds_eligible por semana e a RM07 compara cenários, e nenhuma das duas
    pode reaplicar a regra — reaplicar é decidir de novo.

    Tudo aqui é as-of: `cumsum` olha para trás e `rolling` fecha em t.
    """
    p = painel.sort_values(["FII", "week"]).reset_index(drop=True)
    g = p.groupby("FII", observed=True)["negociou_semana"]
    p["n_negociadas_acumuladas"] = g.cumsum().astype("int32")
    for k in janelas:
        col = "n_negociadas_ultimas_{}".format(k)
        p[col] = (g.rolling(k, min_periods=1).sum()
                   .reset_index(level=0, drop=True).astype("int32"))
    p["preco_valido"] = p["CPULT"].notna().astype("int8")
    return p


def aplicar_cenario(p: pd.DataFrame, c: Dict[str, Any]) -> Tuple[pd.Series, pd.DataFrame]:
    """
    Devolve a elegibilidade e a matriz de falhas — uma coluna por motivo.

    A matriz existe porque uma observação pode falhar em mais de um critério, e
    reduzir tudo a um rótulo único perderia as causas secundárias. O
    05_exclusoes_observacoes.csv sai em formato longo a partir dela: uma linha
    por (FII, week, cenário, motivo).
    """
    idade_max = float(c["idade_preco_maxima_semanas"])
    falhas = pd.DataFrame(index=p.index)

    falhas["SEM_PRECO_VALIDO"] = ((p["preco_valido"] == 0)
                                  if c["exigir_preco_valido"] else False)
    # idade ausente = nunca houve preço observado: falha, e não passa por omissão.
    falhas["PRECO_ACIMA_IDADE_MAXIMA"] = ~(p["idade_preco_semanas"] <= idade_max
                                           ).fillna(False)
    falhas["HISTORICO_NEGOCIADO_INSUFICIENTE"] = (
        p["n_negociadas_acumuladas"] < int(c["minimo_semanas_negociadas_acumuladas"]))

    janela = c.get("janela_atividade_recente_semanas")
    if janela is None:
        falhas["ATIVIDADE_RECENTE_INSUFICIENTE"] = False
    else:
        falhas["ATIVIDADE_RECENTE_INSUFICIENTE"] = (
            p["n_negociadas_ultimas_{}".format(int(janela))] <
            int(c["minimo_semanas_negociadas_recentes"]))

    falhas = falhas.astype(bool)
    elegivel = (~falhas.any(axis=1)).astype("int8")
    return elegivel, falhas


# ------------------------------------------------------------------ execução

def main() -> int:
    ap = argparse.ArgumentParser(description="Define o universo operacional mínimo.")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    t0 = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    cfg = cfgmod.carregar(RAIZ / "config" / "config.yaml")
    cenarios = ler_cenarios(cfg)
    principal = cenarios["principal"]

    destino = PROCESSED / "05_universo_operacional.parquet"
    if destino.exists() and not args.force:
        raise SystemExit("{} já existe. Use --force para regravar.".format(destino.name))

    painel = pd.read_parquet(PROCESSED / "03_painel_semanal_amplo.parquet")
    # O 04 não altera nada; é lido para provar que a grade auditada é esta, e
    # para o manifesto registrar de qual auditoria este universo nasceu.
    chaves = pd.read_csv(REPORTS / "04_validacao_chaves_painel.csv")
    violadas = chaves.loc[chaves["status"] == "VIOLADO", "check"].tolist()
    if violadas:
        raise SystemExit(
            "o 04 acusou violação de chave no painel: {}. O universo não se "
            "constrói sobre grade quebrada.".format(violadas))

    print("Universo operacional · painel com {} linhas × {} fundos"
          .format(len(painel), painel["FII"].nunique()))
    print("  cenários declarados: {}".format(
        ", ".join(c["scenario_id"] for c in cenarios.values())))

    janelas = sorted({int(c["janela_atividade_recente_semanas"])
                      for c in cenarios.values()
                      if c.get("janela_atividade_recente_semanas") is not None})
    print("\n[1] Componentes as-of (janelas: {})".format(janelas or "nenhuma"))
    p = componentes(painel, janelas)
    print("  n_negociadas_acumuladas: máx {}  ·  preço válido em {} observações"
          .format(int(p["n_negociadas_acumuladas"].max()), int(p["preco_valido"].sum())))

    print("\n[2] Elegibilidade por cenário")
    exc_obs: List[pd.DataFrame] = []
    exc_fundos: List[Dict[str, Any]] = []
    resumo: List[Dict[str, Any]] = []

    for nome, c in cenarios.items():
        sid = c["scenario_id"]
        elegivel, falhas = aplicar_cenario(p, c)
        p["elegivel__{}".format(sid)] = elegivel
        motivo = falhas.apply(
            lambda r: "|".join([m for m in MOTIVOS if r[m]]), axis=1)
        p["motivo_inelegibilidade__{}".format(sid)] = motivo

        n_el = int(elegivel.sum())
        fundos_el = p.loc[elegivel == 1, "FII"]
        semanas_el = p.loc[elegivel == 1, "week"]
        resumo.append({
            "universo_id": sid, "cenario": nome,
            "regra": "{}/{}/{}".format(
                c["minimo_semanas_negociadas_acumuladas"],
                c.get("minimo_semanas_negociadas_recentes") or "-",
                c["idade_preco_maxima_semanas"]),
            "minimo_semanas_negociadas_acumuladas": c["minimo_semanas_negociadas_acumuladas"],
            "janela_atividade_recente_semanas": c.get("janela_atividade_recente_semanas"),
            "minimo_semanas_negociadas_recentes": c.get("minimo_semanas_negociadas_recentes"),
            "idade_preco_maxima_semanas": c["idade_preco_maxima_semanas"],
            "exigir_preco_valido": c["exigir_preco_valido"],
            "modo_temporal": c["modo_temporal"],
            "n_fundos": int(fundos_el.nunique()),
            "n_observacoes": n_el,
            "pct_observacoes": round(100.0 * n_el / len(p), 2),
            "data_min": semanas_el.min() if n_el else pd.NaT,
            "data_max": semanas_el.max() if n_el else pd.NaT,
        })
        print("  {:<26} elegíveis: {:>7} obs ({:.1f}%)  ·  {} fundos"
              .format(sid, n_el, 100.0 * n_el / len(p), fundos_el.nunique()))
        for m in MOTIVOS:
            print("      {:<34} {:>7}".format(m, int(falhas[m].sum())))

        # Fundo que nunca é elegível sai no livro de FUNDOS, uma linha; os que são
        # elegíveis em parte do período saem no livro de OBSERVAÇÕES, semana a
        # semana. Enumerar 866 semanas de um fundo que nunca negociou encheria o
        # livro de observações com ruído e esconderia as perdas que importam.
        elegivel_alguma = p.assign(_e=elegivel).groupby("FII", observed=True)["_e"].max()
        for fii in elegivel_alguma[elegivel_alguma == 0].index:
            sub = falhas.loc[p["FII"] == fii]
            dominante = sub.sum().idxmax()
            exc_fundos.append({
                "FII": fii, "stage": "05_universo_operacional", "scenario_id": sid,
                "included": 0, "exclusion_rule": "NUNCA_ELEGIVEL_NO_PERIODO",
                "exclusion_reason": "nenhuma semana satisfez {}; motivo dominante {} "
                                    "em {} de {} semanas".format(
                                        sid, dominante, int(sub[dominante].sum()), len(sub)),
                "n_semanas_avaliadas": int(len(sub))})

        parciais = p["FII"].isin(elegivel_alguma[elegivel_alguma == 1].index)
        base = p.loc[parciais & (elegivel == 0)]
        fal = falhas.loc[base.index]
        for m in MOTIVOS:
            sel = fal[m]
            if not sel.any():
                continue
            b = base.loc[sel]
            exc_obs.append(pd.DataFrame({
                "FII": b["FII"].values, "week": b["week"].values, "scenario_id": sid,
                "elegivel": 0, "preco_valido": b["preco_valido"].values,
                "idade_preco_semanas": b["idade_preco_semanas"].values,
                "n_negociadas_acumuladas": b["n_negociadas_acumuladas"].values,
                "n_negociadas_ultimas_26": (
                    b["n_negociadas_ultimas_26"].values
                    if "n_negociadas_ultimas_26" in b.columns else np.nan),
                "motivo_exclusao": m,
                "stage": "05_universo_operacional"}))

    sid_principal = principal["scenario_id"]
    p["elegivel"] = p["elegivel__{}".format(sid_principal)]
    p["motivo_inelegibilidade"] = p["motivo_inelegibilidade__{}".format(sid_principal)]
    p["universo_id"] = sid_principal

    # As colunas que o 05 acrescenta são MECÂNICA do universo, não informação
    # econômica: componentes da regra, veredito e motivo. Declará-las como não
    # preditivas na origem impede que o 07 as roteie por serem quantitativas —
    # o modelo aprenderia a própria régua que forma o U0.
    reg_universo = [
        {"variavel": "n_negociadas_acumuladas", "source_block": "U",
         "predictive_eligible": 0, "feature_role": "audit_quality",
         "winsorization_eligible": 0, "winsorization_reason": "NAO_PREDITIVA",
         "descricao": "componente da regra do universo, contagem as-of"},
        {"variavel": "preco_valido", "source_block": "U",
         "predictive_eligible": 0, "feature_role": "audit_quality",
         "winsorization_eligible": 0, "winsorization_reason": "NAO_PREDITIVA",
         "descricao": "componente da regra do universo"},
    ]
    for k in janelas:
        reg_universo.append(
            {"variavel": "n_negociadas_ultimas_{}".format(k), "source_block": "U",
             "predictive_eligible": 0, "feature_role": "audit_quality",
         "winsorization_eligible": 0, "winsorization_reason": "NAO_PREDITIVA",
             "descricao": "componente da regra do universo, janela de {} semanas".format(k)})
    for c in cenarios.values():
        for pref, papel in (("elegivel__", "veredito do universo"),
                            ("motivo_inelegibilidade__", "motivo do veredito")):
            reg_universo.append(
                {"variavel": pref + c["scenario_id"], "source_block": "U",
                 "predictive_eligible": 0, "feature_role": "audit_quality",
         "winsorization_eligible": 0, "winsorization_reason": "NAO_PREDITIVA",
                 "descricao": papel + " do cenário " + c["scenario_id"]})
    for v, d in (("elegivel", "veredito do cenário principal"),
                 ("motivo_inelegibilidade", "motivo do cenário principal"),
                 ("universo_id", "identificador do cenário principal")):
        reg_universo.append({"variavel": v, "source_block": "U",
                             "predictive_eligible": 0, "feature_role": "audit_quality",
         "winsorization_eligible": 0, "winsorization_reason": "NAO_PREDITIVA",
                             "descricao": d})

    print("\n[3] Gravação")
    exclusoes_obs = (pd.concat(exc_obs, ignore_index=True) if exc_obs
                     else pd.DataFrame(columns=["FII", "week", "scenario_id"]))
    exclusoes_fundos = pd.DataFrame(exc_fundos)
    config_universo = pd.DataFrame(resumo)

    PROCESSED.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    p.to_parquet(destino, index=False)
    saidas = {"data/processed/05_universo_operacional.parquet": len(p)}
    for rel, df in (("outputs/reports/05_exclusoes_fundos.csv", exclusoes_fundos),
                    ("outputs/reports/05_exclusoes_observacoes.csv", exclusoes_obs),
                    ("outputs/reports/05_config_universo.csv", config_universo),
                    ("outputs/reports/05_registro_universo.csv",
                     pd.DataFrame(reg_universo))):
        df.to_csv(RAIZ / rel, index=False, encoding="utf-8")
        saidas[rel] = len(df)
    for rel, n in saidas.items():
        print("  gravado  {:<52} {:>8} linhas".format(rel, n))

    manifesto = {
        "script": "05_construir_painel_mercado_minimo.py", "run_id": run_id,
        "python": sys.version.split()[0],
        "versoes": {"pandas": pd.__version__, "numpy": np.__version__},
        "parametros": {"universo_id_principal": sid_principal, "cenarios": cenarios},
        "entradas": {rel: sha256(RAIZ / rel) for rel in [
            "data/processed/03_painel_semanal_amplo.parquet",
            "outputs/reports/04_validacao_chaves_painel.csv", "config/config.yaml"]},
        "saidas": {rel: sha256(RAIZ / rel) for rel in saidas},
        "contagens": {
            "linhas_painel": int(len(p)),
            "por_cenario": {r["universo_id"]: {
                "n_observacoes": r["n_observacoes"], "n_fundos": r["n_fundos"],
                "pct_observacoes": r["pct_observacoes"]} for r in resumo},
            "exclusoes_fundos": int(len(exclusoes_fundos)),
            "exclusoes_observacoes": int(len(exclusoes_obs)),
        },
        "segundos": round(time.time() - t0, 1),
    }
    mp = RAIZ / "logs" / "manifests" / \
        "05_construir_painel_mercado_minimo__{}.json".format(run_id)
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2,
                             default=str), encoding="utf-8")

    print("\n" + "=" * 58)
    for r in resumo:
        print("  {:<26} {:>7} obs · {:>3} fundos · {:.1f}%".format(
            r["universo_id"], r["n_observacoes"], r["n_fundos"], r["pct_observacoes"]))
    print("  universo principal  : {}".format(sid_principal))
    print("  exclusões de fundo  : {}".format(len(exclusoes_fundos)))
    print("  exclusões de obs    : {} linhas (formato longo, uma por motivo)"
          .format(len(exclusoes_obs)))
    print("  manifesto           : {}".format(mp.name))
    print("  tempo               : {:.1f}s".format(time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
