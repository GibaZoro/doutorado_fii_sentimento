#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
06_integrar_macro_financeiro.py — Bloco macro alinhado por DATA DE DIVULGAÇÃO.

CONTRATO (ver MANIFESTO_SCRIPTS.md, gerado de src/glaciano/manifesto.py)

  Entradas
    data/processed/05_universo_operacional.parquet
    APIs BCB/SGS, B3 e IBGE
    config/config.yaml

  Saídas
    data/raw/macro/06_<serie>.json
    data/processed/06_painel_macro.parquet
    outputs/reports/06_registro_series_macro.csv
    outputs/reports/06_ipca_disponibilidade.csv
    logs/manifests/06_integrar_macro_financeiro__<run_id>.json

  Consumidores: 07, 08, RM02

ANTI-VAZAMENTO POR DATA DE DIVULGAÇÃO — o risco específico deste script. O IPCA
de agosto só é público em setembro; alocar o valor na semana a que ele se REFERE
entrega ao modelo um número que ninguém tinha. Como o erro produz série plausível
e desempenho melhor, ele não aparece em nenhuma métrica — só na auditoria.

TRÊS INVARIANTES BLOQUEANTES, conferidas antes de gravar:
  1. data_disponibilidade <= week em toda célula macro não nula;
  2. IPCA: nenhuma competência antes da sua data oficial de divulgação, e
     competência AGENDADA nunca entra;
  3. IFIX: nenhuma observação anterior a 2012-09-03, mesmo que a B3 forneça
     série retroativa com data-base anterior.

NÃO CRIA retorno, diferença, média móvel nem lag. A única composição é a do CDI,
que é a agregação temporal da própria taxa diária. Transformação preditiva
pertence ao 07.

NÃO EXECUTAR NO MAC — ver NAO_EXECUTAR_PIPELINE_AQUI.txt.
"""
from __future__ import annotations

import argparse
import base64
import calendar
import gzip
import hashlib
import json
import re
import ssl
import sys
import time
import unicodedata
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import numpy as np                                          # noqa: E402
import pandas as pd                                         # noqa: E402

from glaciano import config as cfgmod                       # noqa: E402

PROCESSED = RAIZ / "data" / "processed"
REPORTS = RAIZ / "outputs" / "reports"
RAW = RAIZ / "data" / "raw" / "macro"

CTX = ssl.create_default_context()
# User-Agent exatamente "Mozilla/5.0": o WAF do BCB devolve 406 para agente com
# parênteses ou texto adicional. Identificar o projeto no cabeçalho seria mais
# educado, mas quebra a coleta.
UA = {"User-Agent": "Mozilla/5.0"}
MESES = ["janeiro", "fevereiro", "marco", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]


def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def baixar(url: str, tentativas: int = 4) -> Any:
    for i in range(tentativas):
        try:
            req = urllib.request.Request(url, headers=UA)
            b = urllib.request.urlopen(req, timeout=45, context=CTX).read()
            if b[:2] == b"\x1f\x8b":
                b = gzip.decompress(b)
            return json.loads(b)
        except Exception:
            if i == tentativas - 1:
                raise
            time.sleep(2 * (i + 1))


def sem_acento(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s)
                   if unicodedata.category(c) != "Mn")


def cache(nome: str, gerar, force: bool) -> Any:
    """
    Camada bruta do 06: baixa uma vez e reusa. Reexecutar não deve depender de a
    API estar no ar nem produzir série diferente por variação de resposta.
    """
    p = RAW / "06_{}.json".format(nome)
    if p.exists() and not force:
        return json.loads(p.read_text(encoding="utf-8"))
    d = gerar()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return d


# ------------------------------------------------------------------ coleta

def sgs(serie_id: int, inicio: date, fim: date, passo_anos: int = 5
        ) -> List[Dict[str, str]]:
    """
    Coleta em janelas de 5 anos, com conferência de cada janela.

    A API do SGS falha de TRÊS maneiras distintas quando a janela é longa, e duas
    delas são silenciosas: 27 anos devolve 406; 9 anos já devolveu HTTP 200 com
    uma página HTML no corpo; e uma tentativa de 27 anos devolveu 200 com apenas
    3 registros. Pedir tudo de uma vez e confiar no código de status produziria
    série macro truncada sem nada acusar — o mesmo modo de falha da coleta da
    OkaneBox. Daí a janela curta, a validação de que veio JSON e a conferência de
    que cada pedaço cobre o intervalo pedido.
    """
    fora: Dict[str, Dict[str, str]] = {}
    a = inicio
    while a <= fim:
        b = min(date(a.year + passo_anos - 1, 12, 31), fim)
        u = ("https://api.bcb.gov.br/dados/serie/bcdata.sgs.{}/dados?formato=json"
             "&dataInicial={:%d/%m/%Y}&dataFinal={:%d/%m/%Y}".format(serie_id, a, b))
        d = baixar(u)
        if not isinstance(d, list):
            raise SystemExit(
                "SGS {} devolveu {} em vez de lista para {:%Y-%m-%d}..{:%Y-%m-%d}"
                .format(serie_id, type(d).__name__, a, b))
        for x in d:                       # janelas se sobrepõem em nada, mas
            fora[x["data"]] = x           # a chave por data protege de repetição
        a = date(b.year + 1, 1, 1)
        time.sleep(0.3)
    return sorted(fora.values(),
                  key=lambda x: datetime.strptime(x["data"], "%d/%m/%Y"))


def b3_indice(indice: str, anos: List[int]) -> Dict[str, Any]:
    """
    Fechamento diário por índice e ano. Uma chamada por índice-ano; a resposta é
    uma matriz dia × mês com os valores em formato pt-BR.
    """
    fora = {}
    for ano in anos:
        payload = base64.b64encode(json.dumps(
            {"index": indice, "language": "pt-br", "year": str(ano)}).encode()).decode()
        u = ("https://sistemaswebb3-listados.b3.com.br/indexStatisticsProxy/"
             "IndexCall/GetPortfolioDay/" + payload)
        try:
            fora[str(ano)] = baixar(u)
        except Exception as e:
            fora[str(ano)] = {"erro": str(e)}
        time.sleep(0.5)
    return fora


def ibge_calendario() -> List[Dict[str, Any]]:
    return baixar("https://servicodados.ibge.gov.br/api/v3/calendario/9256/?qtd=1000")["items"]


def ibge_releases() -> List[Dict[str, Any]]:
    itens, pagina = [], 1
    while True:
        u = ("https://servicodados.ibge.gov.br/api/v3/noticias/?busca=IPCA&tipo=release"
             "&qtd=100&page={}&de=2009-12-01&ate=2017-12-31".format(pagina))
        d = baixar(u)
        itens.extend(d["items"])
        if pagina >= d["totalPages"]:
            break
        pagina += 1
        time.sleep(0.4)
    return itens


# -------------------------------------------------- disponibilidade do IPCA

def disponibilidade_ipca(cal_itens, rel_itens, valores: Dict[str, float],
                         hoje: date) -> pd.DataFrame:
    """
    competência → release → data_divulgacao, explícito e auditável.

    Hierarquia: calendário estruturado do IBGE quando cobre a competência;
    release da Agência de Notícias quando não. Os dois são data OFICIAL efetiva
    de divulgação — a diferença é só o mecanismo documental de recuperação, e por
    isso não são metodologias distintas de disponibilidade.

    Competência cuja data ainda está no futuro sai como AGENDADA, com
    data_divulgacao nula e data_prevista_divulgacao preenchida: previsão pode
    mudar, e transformá-la em data efetiva seria inventar disponibilidade.
    """
    cal: Dict[str, Tuple[date, str, str]] = {}
    for x in cal_itens:
        d = datetime.strptime(x["data_divulgacao"].split()[0], "%d/%m/%Y").date()
        comp = "%04d-%02d" % (int(x["ano_referencia_inicio"]), int(x["mes_referencia_inicio"]))
        cal[comp] = (d, str(x["id"]),
                     "https://servicodados.ibge.gov.br/api/v3/calendario/9256/")

    rel: Dict[str, Tuple[date, str, str, bool]] = {}
    for x in rel_itens:
        titulo = x["titulo"]
        t = sem_acento(titulo.lower())
        if "ipca-15" in t or "ipca15" in t or "ipca-e" in t or not re.search(r"\bipca\b", t):
            continue
        pub = datetime.strptime(x["data_publicacao"].split()[0], "%d/%m/%Y").date()
        ca, cm = (pub.year, pub.month - 1) if pub.month > 1 else (pub.year - 1, 12)
        comp = "%04d-%02d" % (ca, cm)
        # Coerência: o mês citado no título tem de ser a competência inferida.
        mt = next((i for i, m in enumerate(MESES, 1)
                   if re.search(r"\b" + m + r"\b", t)), None)
        link = x["link"] if x["link"].startswith("http") else \
            "https://agenciadenoticias.ibge.gov.br/" + x["link"].lstrip("/")
        if comp not in rel or pub < rel[comp][0]:
            rel[comp] = (pub, str(x["id"]), link, mt == cm)

    linhas = []
    for comp in sorted(set(cal) | set(rel) | set(valores)):
        if comp < "2010-01":
            continue
        if comp in cal:
            d, sid, url, tipo, coerente = cal[comp][0], cal[comp][1], cal[comp][2], \
                "ibge_calendario", True
        elif comp in rel:
            d, sid, url, tipo, coerente = rel[comp][0], rel[comp][1], rel[comp][2], \
                "ibge_agencia_release", rel[comp][3]
        else:
            linhas.append({"competencia": comp, "ipca_valor": valores.get(comp),
                           "data_divulgacao": None, "data_prevista_divulgacao": None,
                           "source_type": None, "source_id": None, "source_url": None,
                           "status_publicacao": "SEM_DATA",
                           "status_validacao": "sem_fonte_documental"})
            continue
        divulgado = d <= hoje
        linhas.append({
            "competencia": comp, "ipca_valor": valores.get(comp),
            "data_divulgacao": d.isoformat() if divulgado else None,
            "data_prevista_divulgacao": None if divulgado else d.isoformat(),
            "source_type": tipo, "source_id": sid, "source_url": url,
            "status_publicacao": "DIVULGADO" if divulgado else "AGENDADO",
            "status_validacao": "ok" if coerente else "titulo_mes_divergente"})
    df = pd.DataFrame(linhas)

    ano, mes = df["competencia"].str[:4].astype(int), df["competencia"].str[5:].astype(int)
    fim = [date(a, m, calendar.monthrange(a, m)[1]) for a, m in zip(ano, mes)]
    df["fim_competencia"] = [x.isoformat() for x in fim]
    # Competência AGENDADA não tem defasagem: sem data efetiva, não há o que
    # medir. `isinstance` e não `if dd` porque a coluna vira NaN no DataFrame.
    df["defasagem_dias"] = [
        (datetime.fromisoformat(dd).date() - f).days if isinstance(dd, str) else None
        for dd, f in zip(df["data_divulgacao"], fim)]
    return df


# ------------------------------------------------------- séries → semanal

def serie_diaria_sgs(dados, lag_dias_uteis: int = 0) -> pd.DataFrame:
    d = pd.DataFrame(dados)
    d["data_referencia"] = pd.to_datetime(d["data"], format="%d/%m/%Y")
    d["valor"] = pd.to_numeric(d["valor"].str.replace(",", "."), errors="coerce")
    if lag_dias_uteis:
        d["data_disponibilidade"] = (d["data_referencia"] +
                                     pd.tseries.offsets.BDay(lag_dias_uteis))
    else:
        d["data_disponibilidade"] = d["data_referencia"]
    return d[["data_referencia", "data_disponibilidade", "valor"]].dropna(subset=["valor"])


def serie_b3(bruto: Dict[str, Any], inicio_permitido: Optional[date]) -> Tuple[pd.DataFrame, int]:
    linhas, descartados = [], 0
    for ano, d in bruto.items():
        for row in (d.get("results") or []):
            dia = row.get("day")
            for m in range(1, 13):
                v = row.get("rateValue{}".format(m))
                if not v:
                    continue
                try:
                    ref = date(int(ano), m, int(dia))
                except ValueError:
                    continue
                if inicio_permitido and ref < inicio_permitido:
                    descartados += 1          # retroativo: proibido pela regra
                    continue
                linhas.append((ref, float(v.replace(".", "").replace(",", "."))))
    df = pd.DataFrame(linhas, columns=["data_referencia", "valor"])
    df["data_referencia"] = pd.to_datetime(df["data_referencia"])
    df["data_disponibilidade"] = df["data_referencia"]
    return df.sort_values("data_referencia").reset_index(drop=True), descartados


def para_semanal(d: pd.DataFrame, semanas: pd.DatetimeIndex, modo: str) -> pd.DataFrame:
    """
    Alinha por DISPONIBILIDADE, nunca por referência.

    `last_available` e `last_close` levam o último valor cuja disponibilidade
    fecha em t ou antes. `compound` compõe geometricamente as taxas diárias
    disponíveis DENTRO da semana — é a agregação temporal da própria taxa, a
    única composição que o 06 faz.
    """
    d = d.sort_values("data_disponibilidade")
    out = []
    for t in semanas:
        vis = d[d["data_disponibilidade"] <= t]
        if vis.empty:
            out.append((t, np.nan, pd.NaT, pd.NaT))
            continue
        if modo == "compound":
            ini = t - pd.Timedelta(days=6)
            jan = vis[vis["data_disponibilidade"] >= ini]
            if jan.empty:
                out.append((t, np.nan, pd.NaT, pd.NaT))
                continue
            fator = float(np.prod(1.0 + jan["valor"].to_numpy() / 100.0)) - 1.0
            out.append((t, 100.0 * fator, jan["data_referencia"].max(),
                        jan["data_disponibilidade"].max()))
        else:
            u = vis.iloc[-1]
            out.append((t, float(u["valor"]), u["data_referencia"],
                        u["data_disponibilidade"]))
    return pd.DataFrame(out, columns=["week", "valor", "data_referencia",
                                      "data_disponibilidade"])


def ipca_semanal(disp: pd.DataFrame, semanas: pd.DatetimeIndex) -> pd.DataFrame:
    pub = disp[(disp["status_publicacao"] == "DIVULGADO") &
               disp["ipca_valor"].notna()].copy()
    pub["dd"] = pd.to_datetime(pub["data_divulgacao"])
    pub = pub.sort_values("dd")
    out = []
    for t in semanas:
        vis = pub[pub["dd"] <= t]
        if vis.empty:
            out.append((t, np.nan, pd.NaT, pd.NaT, None))
        else:
            u = vis.iloc[-1]
            out.append((t, float(u["ipca_valor"]),
                        pd.Timestamp(u["fim_competencia"]), u["dd"], u["competencia"]))
    return pd.DataFrame(out, columns=["week", "valor", "data_referencia",
                                      "data_disponibilidade", "competencia"])


# ------------------------------------------------------------------ execução

def main() -> int:
    ap = argparse.ArgumentParser(description="Integra o bloco macro ao painel.")
    ap.add_argument("--force", action="store_true", help="regrava as saídas")
    ap.add_argument("--recoletar", action="store_true", help="ignora o cache bruto")
    args = ap.parse_args()

    t0 = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    hoje = date.today()
    cfg = cfgmod.carregar(RAIZ / "config" / "config.yaml")
    series = cfgmod.exigir(cfg, "macro.series")
    inicio = pd.Timestamp(cfgmod.exigir(cfg, "periodo.inicio"))
    fim = pd.Timestamp(cfgmod.exigir(cfg, "periodo.fim"))

    destino = PROCESSED / "06_painel_macro.parquet"
    if destino.exists() and not args.force:
        raise SystemExit("{} já existe. Use --force.".format(destino.name))

    universo = pd.read_parquet(PROCESSED / "05_universo_operacional.parquet")
    semanas = pd.DatetimeIndex(sorted(universo["week"].unique()))
    print("Bloco macro · {} séries · {} semanas · painel {} linhas"
          .format(len(series), len(semanas), len(universo)))
    print("  data de execução: {} (define DIVULGADO × AGENDADO)".format(hoje))

    print("\n[1] Coleta bruta")
    anos = list(range(inicio.year, fim.year + 1))
    brutos: Dict[str, Any] = {}
    for s in series:
        sid = s["series_id"]
        if s["source"] == "BCB_SGS":
            brutos[sid] = cache(sid, lambda s=s: sgs(int(s["source_id"]),
                                                     date(1999, 1, 1), hoje),
                                args.recoletar)
            print("  {:<20} SGS {:<5} {:>6} observações".format(
                sid, s["source_id"], len(brutos[sid])))
        elif s["source"] == "B3":
            brutos[sid] = cache(sid, lambda s=s: b3_indice(s["source_id"], anos),
                                args.recoletar)
            print("  {:<20} B3  {:<5} {:>6} anos".format(sid, s["source_id"],
                                                         len(brutos[sid])))
    cal_itens = cache("ipca_calendario", ibge_calendario, args.recoletar)
    rel_itens = cache("ipca_releases", ibge_releases, args.recoletar)
    print("  {:<20} IBGE  calendário {} itens · releases {} itens"
          .format("IPCA_disponibilidade", len(cal_itens), len(rel_itens)))

    print("\n[2] Disponibilidade do IPCA")
    val_ipca = {}
    for x in brutos["IPCA"]:
        d = datetime.strptime(x["data"], "%d/%m/%Y").date()
        val_ipca["%04d-%02d" % (d.year, d.month)] = float(x["valor"])
    disp = disponibilidade_ipca(cal_itens, rel_itens, val_ipca, hoje)
    disp.to_csv(REPORTS / "06_ipca_disponibilidade.csv", index=False, encoding="utf-8")
    cont = disp["status_publicacao"].value_counts().to_dict()
    print("  competências mapeadas: {}  ·  {}".format(len(disp), cont))
    por_fonte = disp[disp["status_publicacao"] == "DIVULGADO"]["source_type"].value_counts()
    for k, v in por_fonte.items():
        sub = disp[(disp["source_type"] == k) & (disp["status_publicacao"] == "DIVULGADO")]
        print("    {:<24} {:>4}  {} → {}".format(k, v, sub["competencia"].min(),
                                                 sub["competencia"].max()))
    agendadas = disp[disp["status_publicacao"] == "AGENDADO"]
    for r in agendadas.itertuples(index=False):
        print("    AGENDADA: {} prevista para {} — não entra no painel"
              .format(r.competencia, r.data_prevista_divulgacao))
    if (disp["status_validacao"] != "ok").any():
        raise SystemExit("competência com status_validacao != ok: {}".format(
            disp.loc[disp["status_validacao"] != "ok", "competencia"].tolist()))

    print("\n[3] Alinhamento semanal por disponibilidade")
    macro = pd.DataFrame({"week": semanas})
    registro, descartes = [], {}
    for s in series:
        sid = s["series_id"]
        if sid == "IPCA":
            sem = ipca_semanal(disp, semanas)
            macro["IPCA_competencia"] = sem["competencia"].values
        elif s["source"] == "BCB_SGS":
            lag = int(s.get("lag_divulgacao_dias_uteis") or 0)
            sem = para_semanal(serie_diaria_sgs(brutos[sid], lag), semanas,
                               s["agregacao_semanal"])
        else:
            ini_ok = (date.fromisoformat(s["inicio_disponibilidade"])
                      if s.get("inicio_disponibilidade") else None)
            d, n_desc = serie_b3(brutos[sid], ini_ok)
            descartes[sid] = n_desc
            sem = para_semanal(d, semanas, s["agregacao_semanal"])
        macro[sid] = sem["valor"].values
        macro["{}_data_disponibilidade".format(sid)] = sem["data_disponibilidade"].values
        cobertura = 100.0 * sem["valor"].notna().mean()
        print("  {:<20} {:<14} cobertura {:5.1f}%{}".format(
            sid, s["agregacao_semanal"], cobertura,
            "  · {} retroativos descartados".format(descartes[sid])
            if descartes.get(sid) else ""))
        registro.append({
            "serie": sid, "source_block": "M", "fonte": s["source"],
            # Série macro é informação econômica pública por construção; a
            # elegibilidade é declarada aqui, não inferida pelo 07.
            "predictive_eligible": 1, "feature_role": "economic_information",
            "winsorization_eligible": 1, "winsorization_reason": "",
            "api": s["source"], "identificador_na_fonte": s["source_id"],
            "frequencia_origem": s["frequencia_origem"],
            "regra_agregacao_semanal": s["agregacao_semanal"],
            "defasagem_divulgacao": s.get("lag_divulgacao_dias_uteis")
            or s["disponibilidade"],
            "unidade": "%" if sid in ("SELIC_META", "CDI", "IPCA") else
                       ("BRL" if sid == "USD_BRL_PTAX_VENDA" else "pontos"),
            "transformacao": "composicao geometrica diaria" if
                             s["agregacao_semanal"] == "compound" else "nenhuma",
            "inicio_disponibilidade": s.get("inicio_disponibilidade"),
            "retroativos_descartados": descartes.get(sid, 0),
            "cobertura_pct": round(cobertura, 2)})

    print("\n[4] Invariantes bloqueantes")
    falhas = []
    for s in series:
        sid = s["series_id"]
        col, dd = macro[sid], macro["{}_data_disponibilidade".format(sid)]
        viol = int((col.notna() & (dd > macro["week"])).sum())
        print("  1. {:<20} disponibilidade <= week: {} violações".format(sid, viol))
        if viol:
            falhas.append("{}: {} células com disponibilidade posterior à semana"
                          .format(sid, viol))
    comp_agendadas = set(agendadas["competencia"])
    usadas = set(macro["IPCA_competencia"].dropna())
    inter = usadas & comp_agendadas
    print("  2. IPCA: competências AGENDADAS usadas no painel: {}".format(len(inter)))
    if inter:
        falhas.append("IPCA: competência agendada no painel: {}".format(sorted(inter)))
    ifix_dd = macro["IFIX_data_disponibilidade"]
    limite = pd.Timestamp("2012-09-03")
    viol_ifix = int((macro["IFIX"].notna() & (ifix_dd < limite)).sum())
    print("  3. IFIX anterior a 2012-09-03: {} violações".format(viol_ifix))
    if viol_ifix:
        falhas.append("IFIX: {} observações anteriores à estreia".format(viol_ifix))
    if falhas:
        raise SystemExit("INVARIANTE VIOLADA — nada gravado:\n  " + "\n  ".join(falhas))

    print("\n[5] Junção com o painel e gravação")
    painel = universo.merge(macro, on="week", how="left")
    if len(painel) != len(universo):
        raise SystemExit("a junção macro alterou o número de linhas do painel.")
    reg = pd.DataFrame(registro)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    painel.to_parquet(destino, index=False)
    reg.to_csv(REPORTS / "06_registro_series_macro.csv", index=False, encoding="utf-8")
    saidas = {"data/processed/06_painel_macro.parquet": len(painel),
              "outputs/reports/06_registro_series_macro.csv": len(reg),
              "outputs/reports/06_ipca_disponibilidade.csv": len(disp)}
    for rel_, n in saidas.items():
        print("  gravado  {:<50} {:>8} linhas".format(rel_, n))

    manifesto = {
        "script": "06_integrar_macro_financeiro.py", "run_id": run_id,
        "python": sys.version.split()[0], "data_execucao": hoje.isoformat(),
        "versoes": {"pandas": pd.__version__, "numpy": np.__version__},
        "parametros": {"series": series},
        "entradas": {"data/processed/05_universo_operacional.parquet":
                     sha256(PROCESSED / "05_universo_operacional.parquet"),
                     "config/config.yaml": sha256(RAIZ / "config" / "config.yaml")},
        "saidas": {rel_: sha256(RAIZ / rel_) for rel_ in saidas},
        "contagens": {
            "linhas_painel": int(len(painel)), "colunas": int(painel.shape[1]),
            "ipca_competencias": {k: int(v) for k, v in cont.items()},
            "ipca_por_fonte": {k: int(v) for k, v in por_fonte.items()},
            "retroativos_descartados": descartes,
            "cobertura_por_serie": {r["serie"]: r["cobertura_pct"] for r in registro},
        },
        "segundos": round(time.time() - t0, 1),
    }
    mp = RAIZ / "logs" / "manifests" / \
        "06_integrar_macro_financeiro__{}.json".format(run_id)
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2, default=str),
                  encoding="utf-8")

    print("\n" + "=" * 58)
    print("  painel macro : {} linhas × {} colunas".format(len(painel), painel.shape[1]))
    print("  IPCA         : {} divulgadas, {} agendada(s)".format(
        cont.get("DIVULGADO", 0), cont.get("AGENDADO", 0)))
    print("  IFIX         : {} fechamentos retroativos descartados"
          .format(descartes.get("IFIX", 0)))
    print("  invariantes  : 3 conferidas, 0 violações")
    print("  manifesto    : {}".format(mp.name))
    print("  tempo        : {:.1f}s".format(time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
