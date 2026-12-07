#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
07_gerar_features_temporais.py — Features temporais sobre série as-of válida.

CONTRATO (ver MANIFESTO_SCRIPTS.md, gerado de src/glaciano/manifesto.py)

  Entradas
    data/processed/06_painel_macro.parquet
    data/processed/03_linhagem_variaveis.csv
    data/processed/03_registro_preenchimento.parquet
    outputs/reports/03_disponibilidade_dai.csv
    outputs/reports/05_registro_universo.csv
    outputs/reports/06_registro_series_macro.csv
    config/config.yaml

  Saídas
    data/processed/07_features.parquet
    data/processed/07_registro_features.csv
    logs/manifests/07_gerar_features_temporais__<run_id>.json

  Consumidores: 09, 10, 14, 15, 16, RM02, RM05

DUAS CAMADAS COM FUNÇÕES DISTINTAS. O 03 alinha D, A e I pela COMPETÊNCIA e
preserva o que a fonte informou — é a camada auditável. O 07 realinha pela DATA
EFETIVA DE DISPONIBILIDADE e é a camada que o modelo enxerga.

Por que realinhar em vez de mascarar: no painel do 03, 97,3% das células D estão
adiantadas em relação à sua entrega, com defasagem mediana de 5 semanas — o
informe de novembro chega em meados de dezembro, quando a competência de dezembro
já preenche a grade. Aplicar `data_disponibilidade > week → NaN` sobre a série
alinhada por referência deixaria 2,4% do bloco D; o realinhamento as-of preserva
90,4%. A pergunta certa não é "esta célula já estava entregue?", e sim "qual a
competência mais recente já entregue nesta semana?".

REGRA, na ordem:
  1. só competências com availability_status = DISPONIVEL;
  2. exigir week_disponibilidade <= t;
  3. escolher a COMPETÊNCIA MAIS RECENTE já disponível em t — a maior DTREF
     entregue até t, não a entrega mais recente: informe atrasado de competência
     antiga não pode sobrepor um mais novo já entregue;
  4. carregar os valores daquela competência até chegar outra;
  5. antes da primeira entrega, NaN;
  6. sem entrega documentada, nunca selecionada;
  7. só então aplicar os lags.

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

BLOCOS_ASOF = {"demonstrativos": "D", "ativos": "A", "imoveis": "I"}

# Roteamento por bloco. Não é toda transformação para toda variável: média móvel
# de informação carregada entre entregas mede principalmente repetição do último
# informe, não dinâmica semanal observada. D, A e I recebem só lags.
ROTEAMENTO: Dict[str, Dict[str, bool]] = {
    "C": {"lag": True,  "media_movel": True,  "volatilidade": True,  "momentum": True,
          "rank": True},
    "P": {"lag": True,  "media_movel": True,  "volatilidade": False, "momentum": False,
          "rank": False},
    "D": {"lag": True,  "media_movel": False, "volatilidade": False, "momentum": False,
          "rank": False},
    "A": {"lag": True,  "media_movel": False, "volatilidade": False, "momentum": False,
          "rank": False},
    "I": {"lag": True,  "media_movel": False, "volatilidade": False, "momentum": False,
          "rank": False},
    "M": {"lag": True,  "media_movel": True,  "volatilidade": True,  "momentum": True,
          "rank": False},
}

# Volatilidade e momentum do bloco macro só nas séries de NÍVEL, onde variação
# tem significado. SELIC_META, CDI e IPCA já são taxas — volatilidade de uma taxa
# e volatilidade de um índice não são a mesma grandeza, e tratá-las igual
# produziria feature com nome plausível e leitura errada.
MACRO_NIVEL = {"IFIX", "IBOV", "USD_BRL_PTAX_VENDA"}

# Séries de PREÇO/ÍNDICE: volatilidade e momentum se calculam sobre a variação.
# CQTOT e CVTOT ficam de fora de propósito — ver a nota em gerar().
NIVEL_PARA_RETORNO = {"CPABE", "CPMAX", "CPMIN", "CPMED", "CPULT",
                      "IFIX", "IBOV", "USD_BRL_PTAX_VENDA"}

# Regra de disponibilidade por bloco, escrita no registro de features.
REGRA_DISPONIBILIDADE = {
    "C": ("fechamento_da_semana", "painel_03"),
    "P": ("data_com_na_semana", "painel_03"),
    "D": ("cvm_data_entrega_next_week_if_friday", "cvm_inf_mensal_fii"),
    "A": ("cvm_data_entrega_next_week_if_friday", "cvm_inf_mensal_fii"),
    "I": ("cvm_data_entrega_next_week_if_friday", "cvm_inf_mensal_fii"),
    "M": ("serie_data_disponibilidade_do_06", "bcb_b3_ibge"),
}


def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# ------------------------------------------------------ realinhamento as-of

def competencias_por_bloco(painel: pd.DataFrame, registro: pd.DataFrame,
                           disp: pd.DataFrame, bloco: str,
                           colunas: List[str]) -> pd.DataFrame:
    """
    Recupera os valores POR COMPETÊNCIA a partir do painel do 03.

    A semana em que `metodo_preenchimento == 'observado'` é exatamente aquela em
    que o DTREF caiu na grade; os valores dessa linha são os da competência, sem
    carregamento. Reconstruir a agregação de A e I aqui duplicaria a lógica do
    03 e as duas cópias divergiriam na primeira alteração.
    """
    obs = registro[(registro["bloco"] == bloco) &
                   (registro["metodo_preenchimento"] == "observado")]
    comp = (painel.merge(obs[["FII", "week", "data_origem_valor"]],
                         on=["FII", "week"], how="inner")
            [["FII", "data_origem_valor"] + colunas]
            .rename(columns={"data_origem_valor": "DTREF"}))
    d = disp[disp["availability_status"] == "DISPONIVEL"][
        ["FII", "DTREF", "week_disponibilidade"]]
    comp = comp.merge(d, on=["FII", "DTREF"], how="inner")
    return comp.dropna(subset=["week_disponibilidade"])


def asof_bloco(chave: pd.DataFrame, comp: pd.DataFrame, bloco: str,
               colunas: List[str]) -> pd.DataFrame:
    """
    Para cada (FII, t): valores da competência MAIS RECENTE já entregue até t.

    `cummax` do DTREF sobre a ordem de disponibilidade é o que faz o passo 3 da
    regra: entre as competências já entregues, vence a mais recente, e a série
    nunca retrocede. Um `merge_asof` cru escolheria a ENTREGA mais recente, o que
    deixaria um informe atrasado de competência antiga sobrepor um mais novo já
    entregue.
    """
    c = comp.sort_values(["FII", "week_disponibilidade", "DTREF"]).copy()
    c["dtref_asof"] = c.groupby("FII", observed=True)["DTREF"].cummax()
    trilha = (c[["FII", "week_disponibilidade", "dtref_asof"]]
              .drop_duplicates(["FII", "week_disponibilidade"], keep="last")
              .rename(columns={"week_disponibilidade": "week"})
              .sort_values(["week", "FII"]))
    trilha["week"] = trilha["week"].astype("datetime64[ns]")

    alvo = chave.sort_values(["week", "FII"]).copy()
    alvo["week"] = alvo["week"].astype("datetime64[ns]")
    sel = pd.merge_asof(alvo, trilha, on="week", by="FII", direction="backward")

    valores = (c.sort_values(["FII", "DTREF", "week_disponibilidade"])
                .drop_duplicates(["FII", "DTREF"], keep="last")
                [["FII", "DTREF", "week_disponibilidade"] + colunas]
                .rename(columns={"DTREF": "dtref_asof",
                                 "week_disponibilidade": "src_disp"}))
    fora = sel.merge(valores, on=["FII", "dtref_asof"], how="left")
    letra = BLOCOS_ASOF[bloco]
    fora = fora.rename(columns={
        "dtref_asof": "{}_source_dtref".format(letra),
        "src_disp": "{}_source_week_disponibilidade".format(letra)})
    idade = (fora["week"] - fora["{}_source_week_disponibilidade".format(letra)])
    fora["{}_age_weeks".format(letra)] = (idade.dt.days / 7.0).astype("Float64")
    return fora


# ------------------------------------------------------------ transformações

def gerar(base: pd.DataFrame, col: str, letra: str, lags: List[int],
          janelas: List[int], regras: Dict[str, bool],
          registro: List[Dict[str, Any]], origem: str) -> Dict[str, pd.Series]:
    """
    Lags, médias móveis, volatilidade, momentum e rank, todos para trás.

    Nada aqui olha para a frente: `shift` é positivo, `rolling` fecha em t e o
    rank é transversal DENTRO da semana. O rank usa só os fundos cujo valor já
    está disponível em t, porque a base já chegou realinhada.
    """
    g = base.groupby("FII", observed=True)[col]
    fora: Dict[str, pd.Series] = {}
    disp_rule, disp_src = REGRA_DISPONIBILIDADE[letra]

    def anota(nome, transf, lag, janela, base_calculo="nivel"):
        registro.append({
            "feature": nome, "source_variable": col, "source_block": letra,
            "transformation": transf, "lag": lag, "window_length": janela,
            "base_calculo": base_calculo,
            "availability_rule": disp_rule, "availability_source": disp_src,
            "availability_status": "DISPONIVEL", "origem_valor": origem})

    if regras["lag"]:
        for k in lags:
            n = "{}__lag{}".format(col, k)
            fora[n] = g.shift(k)
            anota(n, "lag", k, None)
    if regras["media_movel"]:
        for w in janelas:
            n = "{}__ma{}".format(col, w)
            fora[n] = g.transform(lambda s, w=w: s.rolling(w, min_periods=w).mean())
            anota(n, "media_movel", None, w)
    if regras["volatilidade"]:
        # Volatilidade sobre VARIAÇÃO, não sobre nível. Desvio-padrão do nível de
        # um índice ou de uma cotação não é volatilidade: depende da escala e
        # cresce junto com o próprio nível. Séries de preço e de índice entram
        # como retorno semanal; quantidade negociada permanece em nível, porque
        # retorno de volume é indefinido nas 39,9% de semanas sem negócio e a
        # dispersão do volume em si é a grandeza econômica de interesse.
        sobre_retorno = col in NIVEL_PARA_RETORNO
        serie = (g.transform(lambda s: s.pct_change())
                 .replace([np.inf, -np.inf], np.nan) if sobre_retorno else base[col])
        gv = serie.groupby(base["FII"], observed=True)
        for w in janelas:
            n = "{}__vol{}".format(col, w)
            fora[n] = gv.transform(lambda s, w=w: s.rolling(w, min_periods=w).std())
            anota(n, "volatilidade", None, w,
                  base_calculo="retorno" if sobre_retorno else "nivel")
    if regras["momentum"]:
        for w in janelas:
            n = "{}__mom{}".format(col, w)
            fora[n] = g.transform(
                lambda s, w=w: s / s.shift(w) - 1.0).replace([np.inf, -np.inf], np.nan)
            anota(n, "momentum", None, w, base_calculo="retorno")
    if regras["rank"]:
        n = "{}__rank_cs".format(col)
        fora[n] = base.groupby("week", observed=True)[col].rank(pct=True)
        anota(n, "rank_transversal", None, None)
    return fora


# ------------------------------------------------------------------ execução

def main() -> int:
    ap = argparse.ArgumentParser(description="Gera as features temporais.")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    t0 = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    cfg = cfgmod.carregar(RAIZ / "config" / "config.yaml")
    lags = [int(x) for x in cfgmod.exigir(cfg, "features.lags")]
    janelas = [int(x) for x in cfgmod.exigir(cfg, "features.janelas_movel")]

    destino = PROCESSED / "07_features.parquet"
    if destino.exists() and not args.force:
        raise SystemExit("{} já existe. Use --force.".format(destino.name))

    painel = pd.read_parquet(PROCESSED / "06_painel_macro.parquet")
    linhagem = pd.read_csv(PROCESSED / "03_linhagem_variaveis.csv")
    registro_pre = pd.read_parquet(PROCESSED / "03_registro_preenchimento.parquet")
    disp = pd.read_csv(REPORTS / "03_disponibilidade_dai.csv",
                       parse_dates=["DTREF", "week_disponibilidade"])
    print("Features · painel {} linhas × {} colunas · lags {} · janelas {}"
          .format(len(painel), painel.shape[1], lags, janelas))

    tipo = dict(zip(linhagem["variavel_cientifica"], linhagem["tipo"]))
    bloco = dict(zip(linhagem["variavel_cientifica"], linhagem["source_block"]))
    reg_macro = pd.read_csv(REPORTS / "06_registro_series_macro.csv")
    macro = [x for x in reg_macro["serie"] if x in painel.columns]

    # ELEGIBILIDADE DECLARADA, nunca inferida do tipo. Ser quantitativa não torna
    # uma coluna candidata: contagem por status de reconciliação e marcador de
    # idade descrevem o processo de construção da base, não o estado econômico
    # disponível ao investidor. O roteamento COMEÇA por predictive_eligible.
    eleg: Dict[str, int] = dict(zip(linhagem["variavel_cientifica"],
                                    linhagem["predictive_eligible"]))
    papel: Dict[str, str] = dict(zip(linhagem["variavel_cientifica"],
                                     linhagem["feature_role"]))
    eleg.update(dict(zip(reg_macro["serie"], reg_macro["predictive_eligible"])))
    papel.update(dict(zip(reg_macro["serie"], reg_macro["feature_role"])))
    reg_uni = pd.read_csv(REPORTS / "05_registro_universo.csv")
    eleg.update(dict(zip(reg_uni["variavel"], reg_uni["predictive_eligible"])))
    papel.update(dict(zip(reg_uni["variavel"], reg_uni["feature_role"])))
    # Elegibilidade de winsorização é herdada da variável de origem: uma feature
    # derivada exclusivamente de contagem discreta continua sendo contagem.
    winz: Dict[str, int] = dict(zip(linhagem["variavel_cientifica"],
                                    linhagem["winsorization_eligible"]))
    winr: Dict[str, str] = dict(zip(linhagem["variavel_cientifica"],
                                    linhagem["winsorization_reason"].fillna("")))
    winz.update(dict(zip(reg_macro["serie"], reg_macro["winsorization_eligible"])))
    winr.update(dict(zip(reg_macro["serie"],
                         reg_macro["winsorization_reason"].fillna(""))))
    winz.update(dict(zip(reg_uni["variavel"], reg_uni["winsorization_eligible"])))
    winr.update(dict(zip(reg_uni["variavel"],
                         reg_uni["winsorization_reason"].fillna(""))))

    # Colunas de apoio criadas por 06 e 07: não são variáveis, não precisam de
    # declaração. Todo o resto precisa.
    APOIO = ("_data_disponibilidade", "_availability_status", "_source_dtref",
             "_source_week_disponibilidade", "_age_weeks")

    def candidata(c: str) -> bool:
        return not (c in ("FII", "week", "IPCA_competencia") or c.endswith(APOIO))

    faltando = [c for c in painel.columns if candidata(c) and c not in eleg]
    if faltando:
        raise SystemExit(
            "variável candidata sem predictive_eligible declarado: {}. Ausência "
            "do campo nunca é `true`.".format(faltando[:8]))

    def utilizavel(c: str) -> bool:
        return candidata(c) and int(eleg.get(c, 0)) == 1

    base = painel[["FII", "week"]].copy()
    print("\n[1] Realinhamento as-of de D, A e I")
    for nome, letra in BLOCOS_ASOF.items():
        cols = [c for c in painel.columns if utilizavel(c) and bloco.get(c) == letra]
        if not cols:
            continue
        comp = competencias_por_bloco(painel, registro_pre, disp, nome, cols)
        realinhado = asof_bloco(painel[["FII", "week"]], comp, nome, cols)
        realinhado = realinhado.sort_values(["FII", "week"]).reset_index(drop=True)
        base = base.sort_values(["FII", "week"]).reset_index(drop=True)
        for c in cols + ["{}_source_dtref".format(letra),
                         "{}_source_week_disponibilidade".format(letra),
                         "{}_age_weeks".format(letra)]:
            base[c] = realinhado[c].values
        cob_ref = painel[cols].notna().mean().mean() * 100
        cob_asof = base[cols].notna().mean().mean() * 100
        print("  {:<15} {:>3} variáveis · competências {:>6} · cobertura "
              "referência {:.1f}% → as-of {:.1f}%"
              .format(nome, len(cols), comp["DTREF"].nunique(), cob_ref, cob_asof))

    for c in painel.columns:
        if utilizavel(c) and bloco.get(c) not in ("D", "A", "I") and c not in base:
            base[c] = painel.sort_values(["FII", "week"])[c].values
    base = base.sort_values(["FII", "week"]).reset_index(drop=True)

    print("\n[2] Invariantes do realinhamento")
    falhas = []
    for nome, letra in BLOCOS_ASOF.items():
        sd = "{}_source_week_disponibilidade".format(letra)
        if sd not in base:
            continue
        tarde = int((base[sd].notna() & (base[sd] > base["week"])).sum())
        print("  {} disponibilidade da fonte <= week: {} violações".format(letra, tarde))
        if tarde:
            falhas.append("{}: {} células com fonte não entregue".format(letra, tarde))
        naodisp = set(disp.loc[disp["availability_status"] != "DISPONIVEL"]
                      .itertuples(index=False, name=None))
        usados = base[["FII", "{}_source_dtref".format(letra)]].dropna()
        chaves_usadas = set(map(tuple, usados.values))
        proibidas = set((r.FII, r.DTREF) for r in disp.itertuples(index=False)
                        if r.availability_status != "DISPONIVEL")
        inter = chaves_usadas & proibidas
        print("  {} competências sem entrega selecionadas: {}".format(letra, len(inter)))
        if inter:
            falhas.append("{}: competência sem entrega usada".format(letra))
        recua = base.groupby("FII", observed=True)["{}_source_dtref".format(letra)] \
                    .apply(lambda s: int((s.ffill().diff().dt.days < 0).sum())).sum()
        print("  {} competência selecionada retrocede: {}".format(letra, int(recua)))
        if recua:
            falhas.append("{}: DTREF selecionada retrocede".format(letra))
    if falhas:
        raise SystemExit("INVARIANTE VIOLADA — nada gravado:\n  " + "\n  ".join(falhas))

    print("\n[3] Transformações temporais")
    registro: List[Dict[str, Any]] = []
    novas: Dict[str, pd.Series] = {}
    por_bloco: Dict[str, int] = {}
    for c in [c for c in base.columns if utilizavel(c)]:
        letra = "M" if c in macro else bloco.get(c)
        if letra not in ROTEAMENTO:
            continue
        regras = dict(ROTEAMENTO[letra])
        if letra == "M" and c not in MACRO_NIVEL:
            regras["volatilidade"] = False
            regras["momentum"] = False
        origem = "asof_disponibilidade" if letra in ("D", "A", "I") else "painel_direto"
        f = gerar(base, c, letra, lags, janelas, regras, registro, origem)
        novas.update(f)
        por_bloco[letra] = por_bloco.get(letra, 0) + len(f)
    origens = {}
    for c in painel.columns:
        if not candidata(c):
            continue
        b_ = "M" if c in macro else bloco.get(c, "?")
        d_ = origens.setdefault(b_, {"elegiveis": 0, "auditoria": 0})
        d_["elegiveis" if int(eleg.get(c, 0)) == 1 else "auditoria"] += 1
    print("  {:<6} {:>10} {:>10} {:>5} {:>7} {:>5} {:>5} {:>5} {:>7}".format(
        "bloco", "origem_eleg", "origem_aud", "lag", "med_mov", "mom", "rank",
        "vol", "total"))
    for letra in ("C", "P", "D", "A", "I", "M"):
        if letra not in origens and letra not in por_bloco:
            continue
        sub = [r for r in registro if r["source_block"] == letra]
        conta = lambda t: sum(1 for r in sub if r["transformation"] == t)
        o = origens.get(letra, {"elegiveis": 0, "auditoria": 0})
        print("  {:<6} {:>10} {:>10} {:>5} {:>7} {:>5} {:>5} {:>5} {:>7}".format(
            letra, o["elegiveis"], o["auditoria"], conta("lag"),
            conta("media_movel"), conta("momentum"), conta("rank_transversal"),
            conta("volatilidade"), len(sub)))

    feats = pd.concat([base, pd.DataFrame(novas, index=base.index)], axis=1)
    reg = pd.DataFrame(registro)
    reg["feature_role"] = reg["source_variable"].map(papel)
    reg["winsorization_eligible"] = reg["source_variable"].map(winz).fillna(1).astype(int)
    reg["winsorization_reason"] = reg["source_variable"].map(winr).fillna("")

    # Verificação exigida: nenhuma feature pode nascer de variável não elegível.
    nao_eleg = reg.loc[reg["source_variable"].map(
        lambda v: int(eleg.get(v, 0)) != 1), "source_variable"].unique()
    if len(nao_eleg):
        raise SystemExit(
            "feature derivada de predictive_eligible=0: {}".format(list(nao_eleg)[:8]))
    print("  features derivadas de predictive_eligible=0: 0")
    if reg["availability_rule"].isna().any():
        raise SystemExit("feature sem availability_rule declarada.")

    print("\n[4] Gravação")
    feats.to_parquet(destino, index=False)
    reg.to_csv(PROCESSED / "07_registro_features.csv", index=False, encoding="utf-8")
    saidas = {"data/processed/07_features.parquet": len(feats),
              "data/processed/07_registro_features.csv": len(reg)}
    for rel, n in saidas.items():
        print("  gravado  {:<46} {:>8} linhas".format(rel, n))

    manifesto = {
        "script": "07_gerar_features_temporais.py", "run_id": run_id,
        "python": sys.version.split()[0],
        "versoes": {"pandas": pd.__version__, "numpy": np.__version__},
        "parametros": {"lags": lags, "janelas_movel": janelas,
                       "roteamento": ROTEAMENTO, "macro_nivel": sorted(MACRO_NIVEL)},
        "entradas": {rel: sha256(RAIZ / rel) for rel in [
            "data/processed/06_painel_macro.parquet",
            "data/processed/03_linhagem_variaveis.csv",
            "data/processed/03_registro_preenchimento.parquet",
            "outputs/reports/03_disponibilidade_dai.csv", "config/config.yaml"]},
        "saidas": {rel: sha256(RAIZ / rel) for rel in saidas},
        "contagens": {"linhas": int(len(feats)), "colunas": int(feats.shape[1]),
                      "features": int(len(reg)), "por_bloco": por_bloco},
        "segundos": round(time.time() - t0, 1),
    }
    mp = RAIZ / "logs" / "manifests" / \
        "07_gerar_features_temporais__{}.json".format(run_id)
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2, default=str),
                  encoding="utf-8")

    print("\n" + "=" * 58)
    print("  features    : {} declaradas · {} colunas no parquet"
          .format(len(reg), feats.shape[1]))
    print("  invariantes : 3 por bloco as-of, 0 violações")
    print("  manifesto   : {}".format(mp.name))
    print("  tempo       : {:.1f}s".format(time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
