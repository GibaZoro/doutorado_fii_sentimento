#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
04_auditar_painel_amplo.py — Auditoria de cobertura, qualidade e chaves.

CONTRATO (ver MANIFESTO_SCRIPTS.md, gerado de src/glaciano/manifesto.py)

  Entradas
    data/processed/03_painel_semanal_amplo.parquet
    data/processed/03_registro_preenchimento.parquet
    data/processed/03_linhagem_variaveis.csv
    config/config.yaml

  Saídas
    outputs/reports/04_auditoria_cobertura.csv
    outputs/reports/04_flags_qualidade.csv
    outputs/reports/04_validacao_chaves_painel.csv
    outputs/reports/04_extremos.csv
    logs/manifests/04_auditar_painel_amplo__<run_id>.json

  Consumidores: 05, RM01, RM02

AUDITA, NÃO CORRIGE. Nenhuma linha sai do painel aqui. O script mede e sinaliza;
quem exclui é o 05, com regra congelada. Auditoria que já remove torna impossível
saber o que teria acontecido sem a remoção.

A flag de ELEGIBILIDADE não nasce aqui — é do 05. A RM01 junta as duas fontes.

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

# Os critérios de extremo vêm de `auditoria.criterios_extremo` no config.yaml —
# regra estrutural 3, nenhum parâmetro hardcoded. Cada critério traz `ativo` e os
# seus limites; o desligado permanece implementado, para que a escolha seja
# reversível sem reescrever código.
#
# EXTREMO DETECTADO NÃO SIGNIFICA OBSERVAÇÃO EXCLUÍDA. O 04 audita: não
# winsoriza, não remove e não corrige. Toda linha sai com
# status=sinalizado_nao_removido. Transformação pertence ao 10, ajustada somente
# na janela de treino.
CRITERIOS_CONHECIDOS = ("z_score", "percentil", "iqr")


def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as fh:
        for bloco in iter(lambda: fh.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


# ------------------------------------------------------------ [1] cobertura

def auditar_cobertura(painel: pd.DataFrame, linhagem: pd.DataFrame) -> pd.DataFrame:
    """
    Cobertura e missing por variável, com o bloco de origem vindo da linhagem.

    É a entrada direta de rm02_cobertura_variaveis, e a RM02 agrega por
    bloco_origem para rm02_cobertura_blocos sem reabrir o painel. Por isso a
    coluna de bloco vem do 03 e não é inferida do prefixo do nome aqui: inferir
    devolveria à camada científica a adivinhação que a linhagem existe para
    eliminar.
    """
    bloco = dict(zip(linhagem["variavel_cientifica"], linhagem["source_block"]))
    n_total = len(painel)
    linhas = []
    for col in painel.columns:
        if col in ("FII", "week"):
            continue
        s = painel[col]
        nao_nulo = s.notna()
        n_nn = int(nao_nulo.sum())
        semanas = painel.loc[nao_nulo, "week"]
        linhas.append({
            "variavel": col,
            "bloco_origem": bloco.get(col, ""),
            "n_total": n_total,
            "n_nao_nulo": n_nn,
            "n_missing": n_total - n_nn,
            "missing_pct": 100.0 * (n_total - n_nn) / n_total if n_total else np.nan,
            "cobertura_pct": 100.0 * n_nn / n_total if n_total else np.nan,
            "n_fundos": int(painel.loc[nao_nulo, "FII"].nunique()),
            "data_min": semanas.min() if n_nn else pd.NaT,
            "data_max": semanas.max() if n_nn else pd.NaT,
        })
    return pd.DataFrame(linhas)


# ---------------------------------------------------------------- [2] flags

def auditar_flags(painel: pd.DataFrame, registro: pd.DataFrame,
                  stale_max: int) -> pd.DataFrame:
    """
    Flags de qualidade no esquema que rm01_flags_qualidade consome 1:1.

    `escopo` distingue o que é contado: observação (FII, week), fundo ou painel
    inteiro. Sem ele, uma contagem de 80 fundos e uma de 80 observações ficam
    indistinguíveis na tabela do artigo.
    """
    n_obs, n_fii = len(painel), painel["FII"].nunique()
    linhas: List[Dict[str, Any]] = []

    def add(flag, escopo, status, n, n_total):
        linhas.append({"flag": flag, "escopo": escopo, "status": status,
                       "n": int(n), "n_total": int(n_total),
                       "percentual": 100.0 * n / n_total if n_total else np.nan})

    for bloco in ("demonstrativos", "ativos", "imoveis"):
        col = "preenchido_ffill_{}".format(bloco)
        if col in painel.columns:
            add("forward_fill_{}".format(bloco), "observacao", "preenchido",
                painel[col].sum(), n_obs)
        aus = registro.loc[registro["bloco"] == bloco, "metodo_preenchimento"]
        if len(aus):
            add("sem_dado_{}".format(bloco), "observacao", "ausente",
                (aus == "ausente").sum(), n_obs)

    add("stale_fill_preco", "observacao", "preenchido",
        painel["preco_stale"].sum(), n_obs)
    add("sem_negociacao", "observacao", "sem_negocio",
        (painel["negociou_semana"] == 0).sum(), n_obs)
    add("idade_preco_acima_limite", "observacao", "acima_de_{}_semanas".format(stale_max),
        (painel["idade_preco_semanas"] > stale_max).sum(), n_obs)
    add("sem_preco_valido", "observacao", "ausente",
        painel["CPULT"].isna().sum(), n_obs)

    # Escopo de fundo: 80 fundos entram no painel sem histórico de preço algum.
    # Não é o 04 que os exclui — é fato que o 05 vai precisar julgar.
    sem_preco = painel.groupby("FII", observed=True)["negociou_semana"].max().eq(0)
    add("fundo_sem_negociacao_no_periodo", "fundo", "nunca_negociou",
        sem_preco.sum(), n_fii)

    # Contaminação de provento, na semântica declarada pela linhagem do 03.
    add("provento_nao_resolvido", "observacao", "contamina_target",
        painel["tem_provento_nao_resolvido_semana"].sum(), n_obs)
    add("provento_ambiguo", "observacao", "contamina_target",
        painel["tem_provento_ambiguo_semana"].sum(), n_obs)
    add("evento_recibo_subscricao", "observacao", "nao_contamina_target",
        painel["tem_evento_recibo_subscricao_semana"].sum(), n_obs)

    add("observacoes_no_painel", "painel", "total", n_obs, n_obs)
    add("fundos_no_painel", "painel", "total", n_fii, n_fii)
    return pd.DataFrame(linhas)


# --------------------------------------------------------------- [3] chaves

def validar_chaves(painel: pd.DataFrame, inicio, fim) -> pd.DataFrame:
    """
    Os seis controles que rm01_validacao_chaves exige, sobre a grade (FII, week).

    O 02 valida as chaves da camada BRUTA, quando (FII, week) ainda não existe, e
    a grade W-FRI só pode ser conferida depois que o 03 a constrói. Sem este
    artefato a RM01 teria de recontar violações varrendo o painel, e o controle
    de chave do artigo passaria a ser calculado na camada que a Arquitetura
    proíbe de calcular.
    """
    fora_ordem = (painel.groupby("FII", observed=True)["week"]
                        .apply(lambda s: int((s.diff().dt.days <= 0).sum())).sum())
    checks = [
        ("duplicacao_fii_week", "observacao",
         int(painel.duplicated(["FII", "week"]).sum())),
        ("week_fora_w_fri", "observacao",
         int((painel["week"].dt.dayofweek != 4).sum())),
        ("data_fora_janela", "observacao",
         int((~painel["week"].between(inicio, fim)).sum())),
        ("ordenacao_temporal", "observacao", int(fora_ordem)),
        ("fii_vazio", "observacao",
         int(painel["FII"].isna().sum() + (painel["FII"] == "").sum())),
        ("week_vazio", "observacao", int(painel["week"].isna().sum())),
    ]
    return pd.DataFrame([
        {"check": c, "escopo": e, "n_violations": n,
         "status": "OK" if n == 0 else "VIOLADO"} for c, e, n in checks])


# ------------------------------------------------------------- [4] extremos

def criterios_ativos(cfg: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """
    Lê `auditoria.criterios_extremo` e devolve só os ativos, validando o que leu.

    Critério desconhecido no config é erro, não é ignorado em silêncio: uma
    chave com erro de digitação passaria despercebida e o extremo simplesmente
    não seria calculado, sem que nada acusasse.
    """
    bruto = cfgmod.exigir(cfg, "auditoria.criterios_extremo")
    desconhecidos = [k for k in bruto if k not in CRITERIOS_CONHECIDOS]
    if desconhecidos:
        raise SystemExit(
            "auditoria.criterios_extremo traz critério desconhecido: {}. "
            "Conhecidos: {}.".format(desconhecidos, list(CRITERIOS_CONHECIDOS)))
    ativos = {k: v for k, v in bruto.items() if v.get("ativo")}
    if not ativos:
        raise SystemExit(
            "nenhum critério de extremo ativo em auditoria.criterios_extremo. "
            "Auditoria sem régua não é auditoria.")
    return ativos


def auditar_extremos(painel: pd.DataFrame, linhagem: pd.DataFrame,
                     ativos: Dict[str, Dict[str, Any]]) -> pd.DataFrame:
    """
    Sinaliza e conserva. Uma linha por (variável, observação, critério).

    Cada critério ativo se identifica na coluna `criterio` e declara o seu
    limite efetivo na coluna `limite`. Nenhum deles remove nada: a régua que
    exclui é a do universo mínimo, no 05, e vem do config. Marcações binárias e
    contagens ficam de fora — extremo de uma flag 0/1 não quer dizer nada.
    """
    bloco = dict(zip(linhagem["variavel_cientifica"], linhagem["source_block"]))
    tipos = dict(zip(linhagem["variavel_cientifica"], linhagem["tipo"]))
    partes = []
    for col in painel.columns:
        if col in ("FII", "week") or tipos.get(col) in (None, "marcacao", "texto", "data"):
            continue
        s = pd.to_numeric(painel[col], errors="coerce")
        if s.notna().sum() < 20 or s.nunique(dropna=True) < 3:
            continue

        regras = {}
        if "z_score" in ativos:
            k = float(ativos["z_score"]["limite"])
            mu, sd = s.mean(), s.std()
            regras["z_score_{:g}".format(k)] = (
                (np.abs(s - mu) > k * sd) if sd and sd > 0
                else pd.Series(False, index=s.index),
                "|z| > {:g} (mu={:.6g}, sd={:.6g})".format(k, mu, sd if sd else 0))
        if "percentil" in ativos:
            lo_q = float(ativos["percentil"]["inferior"])
            hi_q = float(ativos["percentil"]["superior"])
            p_lo, p_hi = s.quantile(lo_q), s.quantile(hi_q)
            regras["percentil_{:g}_{:g}".format(lo_q, hi_q)] = (
                (s < p_lo) | (s > p_hi),
                "[{:.6g}, {:.6g}]".format(p_lo, p_hi))
        if "iqr" in ativos:
            m = float(ativos["iqr"]["multiplicador"])
            q1, q3 = s.quantile(0.25), s.quantile(0.75)
            iqr = q3 - q1
            regras["iqr_{:g}".format(m)] = (
                (s < q1 - m * iqr) | (s > q3 + m * iqr),
                "[{:.6g}, {:.6g}]".format(q1 - m * iqr, q3 + m * iqr))

        for criterio, (mascara, limite) in regras.items():
            mascara = mascara.fillna(False)
            if not mascara.any():
                continue
            partes.append(pd.DataFrame({
                "variavel": col, "bloco_origem": bloco.get(col, ""),
                "FII": painel.loc[mascara, "FII"].values,
                "week": painel.loc[mascara, "week"].values,
                "valor": s[mascara].values, "criterio": criterio,
                "limite": limite, "status": "sinalizado_nao_removido"}))
    if not partes:
        return pd.DataFrame(columns=["variavel", "bloco_origem", "FII", "week",
                                     "valor", "criterio", "limite", "status"])
    return pd.concat(partes, ignore_index=True)


# ------------------------------------------------------------------ execução

def main() -> int:
    ap = argparse.ArgumentParser(description="Audita o painel semanal amplo.")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    t0 = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    cfg = cfgmod.carregar(RAIZ / "config" / "config.yaml")
    inicio = pd.Timestamp(cfgmod.exigir(cfg, "periodo.inicio"))
    fim = pd.Timestamp(cfgmod.exigir(cfg, "periodo.fim"))
    stale_max = int(cfgmod.exigir(cfg, "painel.stale_fill_max_semanas"))
    ativos = criterios_ativos(cfg)

    destino = REPORTS / "04_auditoria_cobertura.csv"
    if destino.exists() and not args.force:
        raise SystemExit("{} já existe. Use --force para regravar.".format(destino.name))

    painel = pd.read_parquet(PROCESSED / "03_painel_semanal_amplo.parquet")
    registro = pd.read_parquet(PROCESSED / "03_registro_preenchimento.parquet")
    linhagem = pd.read_csv(PROCESSED / "03_linhagem_variaveis.csv")
    print("Auditoria do painel · {} linhas × {} colunas · {} fundos"
          .format(len(painel), painel.shape[1], painel["FII"].nunique()))

    print("\n[1] Cobertura por variável")
    cobertura = auditar_cobertura(painel, linhagem)
    sem_bloco = cobertura.loc[cobertura["bloco_origem"] == "", "variavel"]
    if len(sem_bloco):
        raise SystemExit(
            "variável sem bloco de origem na linhagem do 03: {}. A RM02 exige "
            "source_block para toda variável.".format(list(sem_bloco)[:8]))
    print("  variáveis auditadas: {}  ·  cobertura mediana: {:.1f}%"
          .format(len(cobertura), cobertura["cobertura_pct"].median()))

    print("\n[2] Flags de qualidade")
    flags = auditar_flags(painel, registro, stale_max)
    for r in flags.itertuples(index=False):
        print("  {:<34} {:<11} {:>8}  ({:.1f}%)"
              .format(r.flag, r.escopo, r.n, r.percentual))

    print("\n[3] Validação de chaves do painel")
    chaves = validar_chaves(painel, inicio, fim)
    for r in chaves.itertuples(index=False):
        print("  {:<22} {:>6} violações  {}".format(r.check, r.n_violations, r.status))

    print("\n[4] Extremos")
    extremos = auditar_extremos(painel, linhagem, ativos)
    print("  observações sinalizadas: {}  ·  variáveis com extremo: {}"
          .format(len(extremos), extremos["variavel"].nunique() if len(extremos) else 0))
    for c in sorted(extremos["criterio"].unique()) if len(extremos) else []:
        print("    {:<22} {:>7}".format(c, int((extremos["criterio"] == c).sum())))
    print("  critérios desligados no config: {}".format(
        [k for k in CRITERIOS_CONHECIDOS if k not in ativos] or "nenhum"))

    REPORTS.mkdir(parents=True, exist_ok=True)
    saidas = {
        "outputs/reports/04_auditoria_cobertura.csv": cobertura,
        "outputs/reports/04_flags_qualidade.csv": flags,
        "outputs/reports/04_validacao_chaves_painel.csv": chaves,
        "outputs/reports/04_extremos.csv": extremos,
    }
    print()
    for rel, df in saidas.items():
        df.to_csv(RAIZ / rel, index=False, encoding="utf-8")
        print("  gravado  {:<48} {:>8} linhas".format(rel, len(df)))

    violacoes = chaves.loc[chaves["status"] == "VIOLADO"]
    manifesto = {
        "script": "04_auditar_painel_amplo.py", "run_id": run_id,
        "python": sys.version.split()[0],
        "versoes": {"pandas": pd.__version__, "numpy": np.__version__},
        "parametros": {"periodo_inicio": str(inicio.date()),
                       "periodo_fim": str(fim.date()),
                       "stale_fill_max_semanas": stale_max,
                       "criterios_extremo": ativos,
                       "criterios_desligados": [k for k in CRITERIOS_CONHECIDOS
                                                if k not in ativos]},
        "entradas": {rel: sha256(RAIZ / rel) for rel in [
            "data/processed/03_painel_semanal_amplo.parquet",
            "data/processed/03_registro_preenchimento.parquet",
            "data/processed/03_linhagem_variaveis.csv", "config/config.yaml"]},
        "saidas": {rel: sha256(RAIZ / rel) for rel in saidas},
        "contagens": {
            "linhas_painel": int(len(painel)), "variaveis": int(len(cobertura)),
            "flags": int(len(flags)), "extremos": int(len(extremos)),
            "violacoes_de_chave": int(violacoes["n_violations"].sum()),
        },
        "segundos": round(time.time() - t0, 1),
    }
    mp = RAIZ / "logs" / "manifests" / "04_auditar_painel_amplo__{}.json".format(run_id)
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n" + "=" * 58)
    print("  variáveis auditadas : {}".format(len(cobertura)))
    print("  flags               : {}".format(len(flags)))
    print("  extremos            : {} sinalizados, 0 removidos".format(len(extremos)))
    print("  chaves              : {}".format(
        "todas OK" if violacoes.empty else "{} VIOLADAS".format(len(violacoes))))
    print("  manifesto           : {}".format(mp.name))
    print("  tempo               : {:.1f}s".format(time.time() - t0))
    # Violação de chave é defeito estrutural do painel, não achado de auditoria:
    # o 05 não deve construir universo sobre grade quebrada.
    return 1 if not violacoes.empty else 0


if __name__ == "__main__":
    sys.exit(main())
