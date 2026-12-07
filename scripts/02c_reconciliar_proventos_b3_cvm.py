#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
02c_reconciliar_proventos_b3_cvm.py — Mestrado Glaciano

Reconcilia os 13.084 proventos da OkaneBox contra fontes que trazem o Código ISIN.

MOTIVO — ver NOTA_PROVENTOS_DUPLICADOS.md.
A OkaneBox agrega, sob um único ticker, os proventos de TODOS os ISINs do fundo:
a cota principal e os recibos de subscrição das emissões em curso. Como ela
descarta o campo ISIN, o mesmo fundo aparece com dois ou três valores diferentes
para a mesma data-com. Confirmado na B3:

    AFHI11, aprovação 14/07/2026, competência Junho-2026
      BRAFHICTF005   1,03000000000   cota principal
      BRAFHIR16M11   0,73796668500   recibo, 16a emissão
      BRAFHIR17M10   0,30511913000   recibo, 17a emissão

Os três valores batem dígito a dígito com os da OkaneBox. Não são duplicatas nem
retificações: são títulos distintos. Somá-los infla o dividend yield em 9,4%; e o
yield é VARIÁVEL-ALVO, não feature.

ESTÁGIOS (cada um com cache em disco e retomada; use --estagio para rodar em partes)

  0 cvm    inf_mensal_fii_geral_{2016..2026}  ->  ISIN -> CNPJ pontuado
           A CVM entra como TABELA DE IDENTIDADE, não como árbitro de proventos:
           seu informe mensal não tem lista de eventos com ISIN.
  1 b3     GetListedSupplementFunds por fundo ->  catálogo de ISINs do fundo
           Cobre só os ~20 eventos mais recentes (~12 meses), mas é barato.
  2 fnet   pesquisarGerenciadorDocumentosDados?cnpjFundo=...  ->  ids dos informes
  3 doc    exibirDocumento?id=N  ->  ISIN, data-base, valor, tipo, pagamento
  4 recon  casamento com os proventos da OkaneBox por (data-base, valor)

SAÍDA PRINCIPAL
  data/interim/02c_proventos_reconciliados.csv   uma linha por provento da
  OkaneBox, com ISIN, fonte, evidência, motivo e status em três estados:

      VALIDADO       fonte externa casou (data-base, valor) num único ISIN
      AMBIGUO        casou em ISINs distintos — exige adjudicação metodológica
      NAO_RESOLVIDO  nenhuma fonte externa casou

  `usar_no_painel` vale 1 apenas para VALIDADO em cota principal. É esta a
  entrada do script 03 — nunca o 02_proventos.csv original.

O script NÃO descarta registro: marca. O descarte é do 03, com o motivo já anotado.

O script também NÃO adjudica. Quando dois ISINs disputam a mesma (data-base,
valor), grava AMBIGUO e falha ao final se `proventos.regra_adjudicacao` estiver
nula no config.yaml. Escolher "o primeiro", "o maior" ou "a soma" embutiria no
código uma decisão metodológica que precisa constar da seção de dados do artigo,
com justificativa e número de casos — ver NOTA_PROVENTOS_DUPLICADOS.md.

NOMES DOS ARTEFATOS
  Os downloads em cache (CVM, B3, FNET) mantêm o prefixo `02a_` com que foram
  gravados, quando este script ainda se chamava 02a: são ~520 arquivos já em
  disco e renomeá-los seria reprocessamento por estética. As saídas regeneradas
  a cada execução levam `02c_`.

Somente stdlib.
"""

from __future__ import annotations

import argparse
import base64
import csv
import gzip
import hashlib
import html
import io
import json
import re
import ssl
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from glaciano import config as cfgmod  # noqa: E402

# Saídas regeneradas a cada execução.
PREFIXO = "02c_"
# Downloads já em disco. Preservados com o prefixo antigo: renomear ~520 arquivos
# não muda conteúdo nem evita uma única requisição de rede.
PREFIXO_CACHE = "02a_"

CVM_INF = "https://dados.cvm.gov.br/dados/FII/DOC/INF_MENSAL/DADOS/inf_mensal_fii_{ano}.zip"
B3_SUP = ("https://sistemaswebb3-listados.b3.com.br/fundsProxy/fundsCall/"
          "GetListedSupplementFunds/{p}")
FNET_BUSCA = ("https://fnet.bmfbovespa.com.br/fnet/publico/"
              "pesquisarGerenciadorDocumentosDados")
FNET_DOC = "https://fnet.bmfbovespa.com.br/fnet/publico/exibirDocumento?id={id}&cvm=true"

# Categoria 14 / tipo 41 = "Aviso aos Cotistas - Estruturado / Rendimentos e Amortizações"
# l=200 e o teto: l=400 derruba o servidor com 500/timeout. Acima disso, pagina-se
# pelo offset `s`.
FNET_PAGINA = 200
FNET_PARAMS = {"d": "0", "s": "0", "l": str(FNET_PAGINA), "tipoFundo": "1",
               "idCategoriaDocumento": "14", "idTipoDocumento": "41"}

CAB = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
    "Accept": "application/json, text/javascript, text/html, */*; q=0.01",
    "Accept-Encoding": "gzip",
    # Sem Referer o FNET nao responde: a requisicao fica pendurada ate o timeout.
    "Referer": "https://fnet.bmfbovespa.com.br/fnet/publico/abrirGerenciadorDocumentosCVM",
}

ANOS_CVM = list(range(2016, 2027))

_lock = threading.Lock()
_prog = {"n": 0, "total": 0, "rotulo": ""}


# ------------------------------------------------------------------ HTTP

def baixar(url: str, timeout: int = 60, tentativas: int = 4,
           extra: Optional[Dict[str, str]] = None) -> Optional[bytes]:
    """GET com retry e backoff. Devolve None em falha definitiva."""
    cabecalhos = dict(CAB)
    if extra:
        cabecalhos.update(extra)
    ctx = ssl.create_default_context()
    for tentativa in range(1, tentativas + 1):
        try:
            req = urllib.request.Request(url, headers=cabecalhos)
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
                dados = r.read()
                if r.info().get("Content-Encoding") == "gzip":
                    dados = gzip.decompress(dados)
                return dados
        except urllib.error.HTTPError as e:
            if 400 <= e.code < 500 and e.code not in (408, 429):
                return None
        except Exception:
            pass
        if tentativa < tentativas:
            time.sleep(min(2.0 ** tentativa, 8.0))
    return None


def progresso(rotulo: str) -> None:
    with _lock:
        _prog["n"] += 1
        sys.stderr.write("\r  [{}/{}] {:<28}".format(_prog["n"], _prog["total"], rotulo[:28]))
        sys.stderr.flush()


def zerar(total: int) -> None:
    _prog["n"], _prog["total"] = 0, total


# ------------------------------------------------- estágio 0 — CVM (identidade)

def estagio_cvm(destino: Path) -> Dict[str, Dict[str, str]]:
    """
    Baixa os informes mensais da CVM e monta ISIN -> {cnpj, nome}.

    A CVM é usada aqui como TABELA DE IDENTIDADE. O `CNPJ_Fundo_Classe` já vem
    pontuado, que é justamente o formato exigido pelo filtro do FNET — o formato
    sem pontuação é silenciosamente ignorado pelo servidor.
    """
    destino.mkdir(parents=True, exist_ok=True)
    mapa: Dict[str, Dict[str, str]] = {}
    zerar(len(ANOS_CVM))

    for ano in ANOS_CVM:
        arq = destino / "{}cvm_inf_mensal_{}.zip".format(PREFIXO_CACHE, ano)
        if not arq.exists():
            dados = baixar(CVM_INF.format(ano=ano), timeout=180)
            if dados is None:
                progresso("cvm {} indisponivel".format(ano))
                continue
            arq.write_bytes(dados)
        progresso("cvm {}".format(ano))
        try:
            z = zipfile.ZipFile(arq)
        except Exception:
            continue
        nome = next((n for n in z.namelist() if "geral" in n), None)
        if not nome:
            continue
        with z.open(nome) as f:
            for linha in csv.DictReader(io.TextIOWrapper(f, encoding="latin-1"),
                                        delimiter=";"):
                isin = (linha.get("Codigo_ISIN") or "").strip()
                cnpj = (linha.get("CNPJ_Fundo_Classe") or "").strip()
                if isin and cnpj:
                    mapa.setdefault(isin, {"cnpj": cnpj,
                                           "nome": (linha.get("Nome_Fundo_Classe") or "").strip()})
    sys.stderr.write("\n")
    return mapa


RE_ISIN = re.compile(r"^BR[A-Z0-9]{9,10}$")


def isins_do_fundo(pasta: Path) -> List[str]:
    """
    ISINs declarados pelo fundo no bloco demonstrativos, do informe MAIS RECENTE
    para o mais antigo.

    A ordem importa: fundos que mudaram de nome carregam o ISIN antigo nos
    informes velhos — ALZC11 declara BRSIGRCTF004, de outro fundo. E o campo vem
    sujo em parte da base: ARRI11 traz "-", ARTE11 traz "0". Sem o filtro de
    formato, o "0" casa com algum CNPJ na CVM e a busca no FNET sai vazia sem
    erro nenhum.
    """
    try:
        dem = json.load(open(pasta / "01_demonstrativos.json", encoding="utf-8"))
    except Exception:
        return []
    if not isinstance(dem, dict):
        return []
    vistos: List[str] = []
    for data_ref in sorted(dem, reverse=True):
        info = dem[data_ref]
        if not isinstance(info, dict):
            continue
        i = (info.get("Codigo_ISIN") or "").strip().upper()
        if RE_ISIN.match(i) and i not in vistos:
            vistos.append(i)
    return vistos


# ------------------------------------------------------- estágio 1 — B3

def estagio_b3(tickers: List[str], destino: Path, workers: int) -> None:
    destino.mkdir(parents=True, exist_ok=True)
    zerar(len(tickers))

    def um(tic: str) -> None:
        arq = destino / tic / "{}b3_supplement.json".format(PREFIXO_CACHE)
        if arq.exists():
            progresso(tic)
            return
        codigo = tic[:-2] if tic.endswith("11") else tic
        p = base64.b64encode(json.dumps(
            {"typeFund": 7, "cnpj": "0", "identifierFund": codigo}).encode()).decode()
        dados = baixar(B3_SUP.format(p=urllib.parse.quote(p, safe="")))
        arq.parent.mkdir(parents=True, exist_ok=True)
        try:
            payload = json.loads(dados.decode("utf-8")) if dados else None
        except Exception:
            payload = None
        arq.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
        progresso(tic)
        time.sleep(0.2)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(as_completed(pool.submit(um, t) for t in tickers))
    sys.stderr.write("\n")


# ------------------------------------------------ estágio 2 — FNET metadados

def estagio_fnet_meta(cnpj_por_ticker: Dict[str, str], destino: Path,
                      workers: int) -> None:
    destino.mkdir(parents=True, exist_ok=True)
    zerar(len(cnpj_por_ticker))

    def um(item: Tuple[str, str]) -> None:
        tic, cnpj = item
        arq = destino / tic / "{}fnet_metadados.json".format(PREFIXO_CACHE)
        if arq.exists():
            progresso(tic)
            return
        registros: List[Dict[str, Any]] = []
        total, offset = None, 0
        while True:
            params = dict(FNET_PARAMS)
            params["cnpjFundo"] = cnpj
            params["s"] = str(offset)
            url = FNET_BUSCA + "?" + urllib.parse.urlencode(params)
            dados = baixar(url, extra={"X-Requested-With": "XMLHttpRequest"})
            try:
                pag = json.loads(dados.decode("utf-8")) if dados else None
            except Exception:
                pag = None
            if not pag:
                break
            if total is None:
                total = pag.get("recordsTotal") or 0
            lote = pag.get("data") or []
            registros.extend(lote)
            offset += FNET_PAGINA
            if not lote or offset >= (total or 0):
                break
            time.sleep(0.3)
        payload = {"recordsTotal": total, "data": registros} if total is not None else None
        arq.parent.mkdir(parents=True, exist_ok=True)
        arq.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
        progresso(tic)
        time.sleep(0.3)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(as_completed(pool.submit(um, it) for it in cnpj_por_ticker.items()))
    sys.stderr.write("\n")


# ------------------------------------------------- estágio 3 — FNET documentos

_ROTULOS = {
    "isin": "Código ISIN",
    "ticker": "Código de negociação",
    "data_base": "Data-base",
    "valor": "Valor do provento",
    "pagamento": "Data do pagamento",
    "periodo": "Período de referência",
    "cnpj": "CNPJ do Fundo",
}


def parse_documento(bruto: bytes) -> List[Dict[str, Any]]:
    """
    Extrai TODOS os proventos de um informe do FNET — um por Código ISIN.

    Um mesmo documento declara o provento da cota principal E o dos recibos de
    subscrição, em seções repetidas. AFHI11 em 14/07/2026 traz três:

        BRAFHICTF005  1,03           BRAFHIR17M10  0,30511913
        BRAFHIR16M11  0,737966685

    Achatar o documento numa linha só emparelha o ISIN da primeira seção com o
    valor da última — exatamente o erro que este script existe para evitar.
    """
    try:
        texto = bruto.decode("utf-8", errors="ignore")
    except Exception:
        return []

    def celulas(linha: str) -> List[str]:
        return [html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", c))).strip()
                for c in re.findall(r"<t[dh][^>]*>.*?</t[dh]>", linha, re.S)]

    registros: List[Dict[str, Any]] = []
    atual: Optional[Dict[str, Any]] = None
    col_tipo: Dict[int, str] = {}
    cabecalho: Dict[str, str] = {}

    for linha in re.findall(r"<tr[^>]*>.*?</tr>", texto, re.S):
        cs = celulas(linha)
        if not cs:
            continue

        for i, c in enumerate(cs):
            if c.startswith("CNPJ do Fundo") and i + 1 < len(cs):
                cabecalho["cnpj"] = cs[i + 1]
            if c.startswith("Nome do Fundo") and i + 1 < len(cs):
                cabecalho["nome_fundo"] = cs[i + 1]

        # nova seção começa a cada Código ISIN
        for i, c in enumerate(cs):
            if c.startswith("Código ISIN") and i + 1 < len(cs):
                if atual and atual.get("isin"):
                    registros.append(atual)
                atual = {"isin": cs[i + 1], "ticker": "", "data_base": "",
                         "valor": None, "pagamento": "", "periodo": "", "tipo": ""}
                atual.update(cabecalho)
                col_tipo = {}

        if atual is None:
            continue

        if "Rendimento" in cs and "Amortização" in cs:
            col_tipo = {i: c for i, c in enumerate(cs)
                        if c in ("Rendimento", "Amortização")}

        for i, c in enumerate(cs):
            if c.startswith("Código de negociação") and i + 1 < len(cs):
                atual["ticker"] = cs[i + 1]
            elif c.startswith("Data-base") and i + 1 < len(cs):
                atual["data_base"] = next((x for x in cs[i + 1:] if x), "")
            elif c.startswith("Data do pagamento") and i + 1 < len(cs):
                atual["pagamento"] = next((x for x in cs[i + 1:] if x), "")
            elif c.startswith("Período de referência") and i + 1 < len(cs):
                atual["periodo"] = next((x for x in cs[i + 1:] if x), "")
            elif c.startswith("Valor do provento"):
                for j in range(i + 1, len(cs)):
                    if cs[j]:
                        atual["valor"] = cs[j]
                        if col_tipo:
                            ordem = sorted(col_tipo)
                            idx = j - (i + 1)
                            if idx < len(ordem):
                                atual["tipo"] = col_tipo[ordem[idx]]
                        break

    if atual and atual.get("isin"):
        registros.append(atual)
    return [r for r in registros if r.get("valor") is not None]


def estagio_fnet_docs(tickers: List[str], destino: Path, workers: int) -> None:
    tarefas: List[Tuple[str, int]] = []
    for tic in tickers:
        meta = destino / tic / "{}fnet_metadados.json".format(PREFIXO_CACHE)
        if not meta.exists():
            continue
        try:
            d = json.load(open(meta, encoding="utf-8")) or {}
        except Exception:
            continue
        for r in (d.get("data") or []):
            if r.get("id"):
                tarefas.append((tic, int(r["id"])))
    zerar(len(tarefas))
    print("  documentos a buscar: {}".format(len(tarefas)))

    def um(t: Tuple[str, int]) -> None:
        tic, doc_id = t
        arq = destino / tic / "docs" / "{}fnet_doc_{}.json".format(PREFIXO_CACHE, doc_id)
        if arq.exists():
            progresso(tic)
            return
        # O FNET pendura requisicoes de forma intermitente. Timeout curto com
        # mais tentativas bate esperar 60s por uma conexao que ja morreu: medido,
        # a mesma sequencia rende 0,6s/doc quando anda e 13s/doc quando espera.
        dados = baixar(FNET_DOC.format(id=doc_id), timeout=15, tentativas=6)
        arq.parent.mkdir(parents=True, exist_ok=True)
        # Guarda o HTML bruto: camada bruta preserva o que a fonte devolveu, nao o
        # que se extraiu dela. Sem isso, qualquer ajuste de parser custa uma nova
        # rodada de rede — foi o que aconteceu na primeira versao deste script.
        if dados:
            (arq.parent / "{}fnet_doc_{}.html".format(PREFIXO_CACHE, doc_id)).write_bytes(dados)
        regs = parse_documento(dados) if dados else []
        arq.write_text(json.dumps({"id": doc_id, "ok": bool(regs), "n": len(regs),
                                   "registros": regs},
                                  ensure_ascii=False, indent=1), encoding="utf-8")
        progresso(tic)
        time.sleep(0.4)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(as_completed(pool.submit(um, t) for t in tarefas))
    sys.stderr.write("\n")


# ------------------------------------------------------ estágio 4 — reconciliação

RE_COTA = re.compile(r"^BR[A-Z0-9]{4}CTF\d+$")
RE_RECIBO = re.compile(r"^BR[A-Z0-9]{4}R\d+M\d+$")


def classificar_isin(isin: str) -> str:
    if RE_COTA.match(isin or ""):
        return "cota_principal"
    if RE_RECIBO.match(isin or ""):
        return "recibo_subscricao"
    return "outro"


def num(txt: Any) -> Optional[float]:
    """'1,03000000000' -> 1.03 ; tolera ponto decimal e vazio."""
    if txt is None or txt == "":
        return None
    if isinstance(txt, (int, float)):
        return float(txt)
    t = str(txt).strip().replace(".", "").replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return None


def data_iso(txt: str) -> str:
    """'14/07/2026' -> '2026-07-14'. Já-ISO passa direto."""
    t = (txt or "").strip()
    if re.match(r"^\d{4}-\d{2}-\d{2}", t):
        return t[:10]
    m = re.match(r"^(\d{2})/(\d{2})/(\d{4})$", t)
    return "{}-{}-{}".format(m.group(3), m.group(2), m.group(1)) if m else ""


def indexar_externo(tickers: List[str], b3_dir: Path, fnet_dir: Path
                    ) -> Dict[str, Dict[Tuple[str, float], List[Dict[str, str]]]]:
    """
    (ticker) -> {(data_base, valor): [ {isin, fonte, tipo, ticker, pagamento} ]}

    `ticker` é o `Código de negociação` do documento FNET e `pagamento` a data de
    pagamento declarada. Ambos são exigidos pela regra `identidade_instrumento_v1`
    congelada no config: o ticker é o discriminador do passo 1, e o pagamento é o
    campo econômico comparado no passo 5. A B3 não expõe ticker por evento — fica
    vazio, e a ausência significa candidato sem esse critério, não critério que
    discorda.
    """
    idx: Dict[str, Dict[Tuple[str, float], List[Dict[str, str]]]] = {}
    for tic in tickers:
        por_chave: Dict[Tuple[str, float], List[Dict[str, str]]] = {}

        for arq in sorted((fnet_dir / tic / "docs").glob("{}fnet_doc_*.json".format(PREFIXO_CACHE))):
            try:
                d = json.load(open(arq, encoding="utf-8"))
            except Exception:
                continue
            for c in (d.get("registros") or []):
                v, db = num(c.get("valor")), data_iso(c.get("data_base", ""))
                if v is None or not db:
                    continue
                por_chave.setdefault((db, round(v, 8)), []).append({
                    "isin": c.get("isin", ""), "fonte": "FNET",
                    "tipo": c.get("tipo", ""),
                    "ticker": (c.get("ticker") or "").strip().upper(),
                    "pagamento": data_iso(c.get("pagamento", ""))})

        arq = b3_dir / tic / "{}b3_supplement.json".format(PREFIXO_CACHE)
        if arq.exists():
            try:
                d = json.load(open(arq, encoding="utf-8")) or {}
            except Exception:
                d = {}
            for r in (d.get("cashDividends") or []):
                v, db = num(r.get("rate")), data_iso(r.get("lastDatePrior", ""))
                if v is None or not db:
                    continue
                por_chave.setdefault((db, round(v, 8)), []).append({
                    "isin": r.get("isinCode", ""), "fonte": "B3",
                    "tipo": r.get("label", ""), "ticker": "",
                    "pagamento": data_iso(r.get("paymentDate", ""))})
        idx[tic] = por_chave
    return idx


def adjudicar(tic: str, achados: List[Dict[str, str]], isins: List[str], fonte: str,
              db: str, valor_txt: Any, mapa: Dict[str, Dict[str, str]],
              cnpj_por_ticker: Dict[str, str]
              ) -> Tuple[str, str, str, str, str]:
    """
    Aplica `identidade_instrumento_v1` e devolve
    (isin, status, evidencia, motivo, tipo_override).

    Congelada no config.yaml em 2026-09-03, depois da caracterização dos 481
    casos AMBIGUO e da auditoria dos 14 sem critério objetivo. Cada passo exige
    um discriminador DOCUMENTAL; nenhum escolhe por posição, tamanho ou ordem.
    Sem discriminador, o caso permanece AMBIGUO — preservar a incerteza é o
    resultado previsto da regra, não uma falha dela.

    Função única de propósito: a reconciliação e o diagnóstico chamam esta
    mesma implementação. Duas cópias da adjudicação divergiriam, e a divergência
    apareceria como número diferente no artigo.
    """
    if not achados:
        return ("", "NAO_RESOLVIDO", "",
                "nenhuma fonte externa casou (data-base {}, valor {})".format(
                    db or "?", valor_txt), "")
    if len(isins) == 1:
        return (isins[0], "VALIDADO",
                "{} casou (data-base, valor) em {}".format(isins[0], fonte), "", "")

    # Dois ou mais ISINs declararam o MESMO valor na MESMA data-base: a chave
    # (data-base, valor) não os distingue.
    tipos = {i: classificar_isin(i) for i in isins}
    cotas = [i for i in isins if tipos[i] == "cota_principal"]
    tks = {i: {a.get("ticker", "") for a in achados
               if a["isin"] == i and a.get("ticker")} for i in isins}
    por_ticker = [i for i in isins if tic in tks[i]]
    cnpj_f = cnpj_por_ticker.get(tic, "")
    da_entidade = [i for i in isins
                   if cnpj_f and (mapa.get(i) or {}).get("cnpj") == cnpj_f]

    if len(por_ticker) == 1 and tipos[por_ticker[0]] == "cota_principal":
        return (por_ticker[0], "VALIDADO",
                "regra 1: codigo de negociacao {} aponta {} entre {} candidatos".format(
                    tic, por_ticker[0], len(isins)), "", "")
    if len(cotas) == 1:
        return (cotas[0], "VALIDADO",
                "regra 2: unica cota principal entre {} candidatos".format(len(isins)),
                "", "")
    if not cotas:
        # Elegibilidade economica vem ANTES de identidade documental. Um evento
        # pode ter identidade confirmada e mesmo assim nao pertencer ao
        # instrumento do painel: recibo de subscricao e outro titulo. Chamar isso
        # de VALIDADO misturaria as duas coisas — dai o status proprio.
        identificado = (por_ticker[0] if len(por_ticker) == 1 else
                        da_entidade[0] if len(da_entidade) == 1 else "")
        if identificado:
            return (identificado, "VALIDADO_IDENTIDADE_NAO_ELEGIVEL",
                    "regra 3: identidade de {} confirmada, mas e {} — nao e o "
                    "instrumento do painel".format(
                        identificado, classificar_isin(identificado)),
                    "identidade confirmada; instrumento nao elegivel", "")
        return ("", "NAO_ELEGIVEL_INSTRUMENTO",
                "regra 3: nenhum dos {} candidatos e cota principal".format(len(isins)),
                "instrumento nao elegivel ao painel (recibo ou outro)", "")
    cotas_da_entidade = [i for i in da_entidade if tipos[i] == "cota_principal"]
    if len(cotas_da_entidade) == 1:
        # A CVM so adjudica quando o candidato que ela identifica E a cota
        # principal. Identificar um recibo nao resolve o provento da cota.
        return (cotas_da_entidade[0], "VALIDADO",
                "regra 4: CVM associa a cota {} ao CNPJ {} do fundo".format(
                    cotas_da_entidade[0], cnpj_f), "", "")
    if len(da_entidade) > 1:
        # Vários ISINs sob o MESMO CNPJ — tipicamente denominação alterada. Não
        # se escolhe um: compara-se o evento econômico.
        pags = {a.get("pagamento", "") for a in achados
                if a["isin"] in da_entidade and a.get("pagamento")}
        if len(pags) <= 1:
            override = ("cota_principal"
                        if all(tipos[i] == "cota_principal" for i in da_entidade)
                        else "outro")
            return ("", "VALIDADO_ENTIDADE",
                    "regra 5a: {} ISINs sob o CNPJ {}, campos economicos iguais; "
                    "colapsado como evento unico da entidade".format(
                        len(da_entidade), cnpj_f), "", override)
        return ("", "AMBIGUO",
                "regra 5b: mesma entidade {}, datas de pagamento divergentes: {}".format(
                    cnpj_f, ", ".join(sorted(pags))),
                "campos economicos diferentes entre ISINs da entidade", "")
    return ("", "AMBIGUO", "regra 6: nenhum discriminador objetivo",
            "{} ISINs distintos; nem ticker, nem cota unica, nem CNPJ separam "
            "os candidatos".format(len(isins)), "")


def estagio_reconciliar(tickers: List[str], raw_ok: Path, b3_dir: Path,
                        fnet_dir: Path, saida: Path, reports: Path,
                        mapa: Dict[str, Dict[str, str]],
                        cnpj_por_ticker: Dict[str, str]) -> Dict[str, Any]:
    idx = indexar_externo(tickers, b3_dir, fnet_dir)
    linhas: List[Dict[str, Any]] = []
    contagem: Dict[str, int] = {}

    for tic in tickers:
        try:
            pro = json.load(open(raw_ok / tic / "01_proventos.json", encoding="utf-8"))
        except Exception:
            continue
        # grupos que a OkaneBox torna indistinguíveis
        grupos: Dict[Tuple[str, str, str], int] = {}
        for r in pro:
            k = (data_iso(r.get("DATA_COM", "")), r.get("TIPO_PROVENTO", ""),
                 r.get("INFO", ""))
            grupos[k] = grupos.get(k, 0) + 1

        for r in pro:
            db = data_iso(r.get("DATA_COM", ""))
            v = num(r.get("VALOR"))
            chave = (db, round(v, 8)) if v is not None else None
            achados = idx.get(tic, {}).get(chave, []) if chave else []
            em_grupo = grupos.get((db, r.get("TIPO_PROVENTO", ""), r.get("INFO", "")), 1) > 1

            fonte = "|".join(sorted({a["fonte"] for a in achados})) if achados else ""
            isins = sorted({a["isin"] for a in achados})
            isin, status, evidencia, motivo, tipo_override = adjudicar(
                tic, achados, isins, fonte, db, r.get("VALOR"), mapa, cnpj_por_ticker)

            tipo_isin = classificar_isin(isin) if isin else tipo_override
            linhas.append({
                "FII": tic, "DATA_COM": db,
                "DATA_PAGAMENTO": data_iso(r.get("DATA_PAGAMENTO", "")),
                "TIPO_PROVENTO": r.get("TIPO_PROVENTO", ""),
                "INFO": r.get("INFO", ""), "VALOR": r.get("VALOR"),
                "ISIN": isin, "isin_tipo": tipo_isin, "fonte": fonte,
                # Proveniência completa: todos os candidatos, sempre, mesmo quando
                # um único ISIN foi adjudicado. É o que permite reconstruir a
                # decisão a partir do CSV, sem reexecutar o script.
                "isins_candidatos": " | ".join(isins),
                "status": status, "evidencia": evidencia, "motivo": motivo,
                "em_grupo_ambiguo": int(em_grupo),
                # Só a cota principal entra no painel. Recibo de subscrição é
                # outro título: somá-lo ao rendimento da cota infla o yield.
                # AMBIGUO, NAO_RESOLVIDO e NAO_ELEGIVEL_INSTRUMENTO ficam fora.
                "usar_no_painel": int(status in ("VALIDADO", "VALIDADO_ENTIDADE")
                                      and tipo_isin == "cota_principal"),
            })
            contagem[status] = contagem.get(status, 0) + 1

    saida.parent.mkdir(parents=True, exist_ok=True)
    campos = ["FII", "DATA_COM", "DATA_PAGAMENTO", "TIPO_PROVENTO", "INFO", "VALOR",
              "ISIN", "isin_tipo", "fonte", "isins_candidatos", "status",
              "evidencia", "motivo", "em_grupo_ambiguo", "usar_no_painel"]
    with open(saida, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        for x in sorted(linhas, key=lambda y: (y["FII"], y["DATA_COM"])):
            w.writerow(x)

    reports.mkdir(parents=True, exist_ok=True)
    with open(reports / "{}exclusoes_proventos.csv".format(PREFIXO), "w",
              encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["FII", "DATA_COM", "VALOR", "ISIN",
                                          "stage", "exclusion_rule", "exclusion_reason"])
        w.writeheader()
        for x in linhas:
            if x["usar_no_painel"]:
                continue
            if x["status"] == "AMBIGUO":
                regra = "adjudicacao_sem_discriminador"
                motivo = x["motivo"] + " | " + x["evidencia"]
            elif x["status"] == "NAO_ELEGIVEL_INSTRUMENTO":
                regra = "instrumento_nao_elegivel"
                motivo = x["motivo"] + " | " + x["evidencia"]
            elif x["status"] == "VALIDADO_IDENTIDADE_NAO_ELEGIVEL":
                regra = "identidade_confirmada_instrumento_nao_elegivel"
                motivo = x["motivo"] + " | " + x["evidencia"]
            elif x["status"] == "NAO_RESOLVIDO":
                # `preservar_nao_imputar_propagar_contaminacao_v1`: o registro NAO
                # e apagado nem imputado. Fica fora do painel e a incerteza e
                # propagada ao target no script 08.
                regra = "isin_nao_identificado"
                motivo = x["motivo"]
            elif x["isin_tipo"] == "recibo_subscricao":
                regra = "provento_de_recibo_de_subscricao"
                motivo = ("ISIN {} e recibo de subscricao, titulo distinto da cota "
                          "negociada; nao compoe o provento da cota".format(x["ISIN"]))
            else:
                regra = "isin_fora_do_padrao_de_cota"
                motivo = "ISIN {} nao segue o padrao BR<COD>CTF<n>".format(x["ISIN"])
            w.writerow({"FII": x["FII"], "DATA_COM": x["DATA_COM"], "VALOR": x["VALOR"],
                        "ISIN": x["ISIN"], "stage": "02c_reconciliar",
                        "exclusion_rule": regra, "exclusion_reason": motivo})

    # Alerta de auditoria, NAO bloqueante. Alguns fundos têm documentos do FNET
    # cujo código de negociação pertence a outra raiz. Os ISINs atribuídos são os
    # próprios do fundo e o efeito é marginal, mas o fato fica registrado: é
    # COMPATÍVEL com alteração de denominação, sem confirmação documental
    # individual. Afirmar "renomeado" sem verificar cada caso seria conclusão
    # além da evidência.
    por_fii = {}
    for x in linhas:
        por_fii.setdefault(x["FII"], []).append(x)
    alertas = []
    for tic in tickers:
        tks = set()
        for arq in (fnet_dir / tic / "docs").glob("{}fnet_doc_*.json".format(PREFIXO_CACHE)):
            try:
                d = json.load(open(arq, encoding="utf-8"))
            except Exception:
                continue
            for c in (d.get("registros") or []):
                t = (c.get("ticker") or "").strip().upper()
                if t:
                    tks.add(t)
        if not tks or tic in tks or any(t.startswith(tic[:4]) for t in tks):
            continue
        g = por_fii.get(tic, [])
        alertas.append({
            "FII": tic, "alerta": "FNET_TICKER_HISTORICO_DIVERGENTE",
            "tickers_nos_documentos": ",".join(sorted(tks)[:8]),
            "n_registros_do_fundo": len(g),
            "n_no_painel": sum(x["usar_no_painel"] for x in g),
            "isins_atribuidos": ",".join(sorted({x["ISIN"] for x in g if x["ISIN"]})),
            "bloqueante": 0,
            "leitura": ("compativel com historico de alteracao de denominacao/ticker, "
                        "ainda sem confirmacao documental individual")})
    with open(reports / "{}alertas_auditoria.csv".format(PREFIXO), "w",
              encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=[
            "FII", "alerta", "tickers_nos_documentos", "n_registros_do_fundo",
            "n_no_painel", "isins_atribuidos", "bloqueante", "leitura"])
        w.writeheader()
        for x in sorted(alertas, key=lambda y: y["FII"]):
            w.writerow(x)

    return {"linhas": len(linhas), "status": contagem,
            "usar": sum(x["usar_no_painel"] for x in linhas),
            "ambiguos": contagem.get("AMBIGUO", 0),
            "alertas": len(alertas),
            "em_grupo_ambiguo": sum(x["em_grupo_ambiguo"] for x in linhas)}


# ------------------------------------------------- estágio 5 — diagnóstico
#
# SÓ OBSERVA. Não adjudica, não descarta registro, não altera `usar_no_painel`,
# não escreve no CSV reconciliado, não toca no config.yaml e não recomenda regra.
# Existe para instruir a decisão metodológica sobre os casos pendentes — não
# para tomá-la. Ver NOTA_PROVENTOS_DUPLICADOS.md, 'Enquanto nao se decide'.


# indexar_detalhado() existiu enquanto indexar_externo() descartava o código de
# negociação. Desde que a regra 1 da adjudicação passou a exigir esse campo, os
# dois índices seriam idênticos — e dois índices iguais divergem com o tempo.
# O diagnóstico usa o mesmo índice da reconciliação, por construção.


def classe_do_caso(tipos: List[str]) -> Tuple[str, str]:
    """
    Partição exaustiva e mutuamente exclusiva dos casos AMBIGUO pela composição
    de tipos de ISIN entre os candidatos.

    NÃO existe classe "candidatos com valores diferentes": o casamento usa a
    chave (data-base, valor), então todo candidato de um caso tem, por
    construção, o mesmo valor. Essa dimensão é reportada à parte, pelo campo
    `em_grupo_ambiguo`, que diz se o fundo tinha OUTROS registros com valores
    distintos na mesma data-com.
    """
    n_cota = sum(1 for t in tipos if t == "cota_principal")
    n_rec = sum(1 for t in tipos if t == "recibo_subscricao")
    n_out = sum(1 for t in tipos if t == "outro")
    if n_out:
        return "C7_outra", "envolve ISIN fora dos padroes de cota e de recibo"
    if n_cota >= 2:
        return "C4_multiplas_cotas", "dois ou mais ISINs de cota principal"
    if n_cota == 1 and n_rec == 1:
        return "C1_cota_x_recibo", "cota negociada versus um recibo"
    if n_cota == 1 and n_rec >= 2:
        return "C2_cota_x_multiplos_recibos", "cota negociada versus varios recibos"
    if n_cota == 0 and n_rec >= 2:
        return "C3_recibo_x_recibo", "recibos de emissoes distintas entre si"
    return "C7_outra", "composicao nao coberta pelas classes anteriores"


def estagio_diagnostico(tickers: List[str], raw_ok: Path, b3_dir: Path,
                        fnet_dir: Path, reports: Path,
                        mapa: Dict[str, Dict[str, str]],
                        cnpj_por_ticker: Dict[str, str]) -> Dict[str, Any]:
    """
    Recomputa o status chamando a MESMA adjudicar() da reconciliação e
    caracteriza o que restou pendente. Recomputar pela função comum, em vez de
    reimplementar, garante que a classificação descreve exatamente o que a
    reconciliação gravou; os totais são conferidos contra o CSV e divergência é
    reportada, não corrigida.
    """
    idx = indexar_externo(tickers, b3_dir, fnet_dir)
    ambiguos: List[Dict[str, Any]] = []
    nao_res: List[Dict[str, Any]] = []
    por_fundo: Dict[str, Dict[str, Any]] = {}
    contagem: Dict[str, int] = {}

    for tic in tickers:
        try:
            pro = json.load(open(raw_ok / tic / "01_proventos.json", encoding="utf-8"))
        except Exception:
            continue
        grupos: Dict[Tuple[str, str, str], int] = {}
        for r in pro:
            k = (data_iso(r.get("DATA_COM", "")), r.get("TIPO_PROVENTO", ""),
                 r.get("INFO", ""))
            grupos[k] = grupos.get(k, 0) + 1

        agr = por_fundo.setdefault(tic, {
            "n_total": 0, "valor_total": 0.0, "n_nr": 0, "valor_nr": 0.0,
            "datas_nr": [], "anos_nr": {}})

        for r in pro:
            db = data_iso(r.get("DATA_COM", ""))
            v = num(r.get("VALOR"))
            chave = (db, round(v, 8)) if v is not None else None
            achados = idx.get(tic, {}).get(chave, []) if chave else []
            isins = sorted({a["isin"] for a in achados})

            agr["n_total"] += 1
            agr["valor_total"] += v or 0.0

            fonte = "|".join(sorted({a["fonte"] for a in achados})) if achados else ""
            _, status, _, _, _ = adjudicar(tic, achados, isins, fonte, db,
                                           r.get("VALOR"), mapa, cnpj_por_ticker)
            contagem[status] = contagem.get(status, 0) + 1

            # Só interessam ao diagnóstico os que continuam pendentes de decisão.
            # NAO_ELEGIVEL_INSTRUMENTO é decisão tomada (regra 4), não pendência.
            if status not in ("AMBIGUO", "NAO_RESOLVIDO"):
                continue

            em_grupo = grupos.get((db, r.get("TIPO_PROVENTO", ""),
                                   r.get("INFO", "")), 1) > 1
            ano = (db or "????")[:4]
            base = {"FII": tic, "DATA_COM": db,
                    "DATA_PAGAMENTO": data_iso(r.get("DATA_PAGAMENTO", "")),
                    "TIPO_PROVENTO": r.get("TIPO_PROVENTO", ""),
                    "INFO": r.get("INFO", ""), "VALOR": r.get("VALOR"),
                    "ano": ano, "em_grupo_ambiguo": int(em_grupo)}

            if status == "NAO_RESOLVIDO":
                agr["n_nr"] += 1
                agr["valor_nr"] += v or 0.0
                if db:
                    agr["datas_nr"].append(db)
                agr["anos_nr"][ano] = agr["anos_nr"].get(ano, 0) + 1
                n_docs = len(list((fnet_dir / tic / "docs").glob(
                    "{}fnet_doc_*.json".format(PREFIXO_CACHE))))
                base.update({
                    "n_docs_fnet_do_fundo": n_docs,
                    "fundo_tem_evidencia_fnet": int(n_docs > 0),
                    "motivo": "nenhuma fonte externa casou (data-base, valor)"})
                nao_res.append(base)
                continue

            # AMBIGUO — caracterização
            tipos = [classificar_isin(i) for i in isins]
            classe, classe_desc = classe_do_caso(tipos)
            por_isin: Dict[str, Dict[str, str]] = {}
            for a in achados:
                d = por_isin.setdefault(a["isin"], {"fontes": set(), "tickers": set(),
                                                    "rotulos": set()})
                d["fontes"].add(a["fonte"])
                if a.get("ticker"):
                    d["tickers"].add(a["ticker"])
                if a.get("tipo"):
                    d["rotulos"].add(a["tipo"])
            cand_ticker_fundo = [i for i in isins if tic in por_isin[i]["tickers"]]
            cotas = [i for i, t in zip(isins, tipos) if t == "cota_principal"]

            if len(cand_ticker_fundo) == 1:
                criterio = "ticker_negociacao_unico"
            elif len(cotas) == 1:
                criterio = "cota_principal_unica"
            else:
                criterio = "nenhum"

            base.update({
                "n_candidatos": len(isins),
                "classe": classe, "classe_desc": classe_desc,
                "isins": " | ".join(isins),
                "isin_tipos": " | ".join(tipos),
                "tickers_fnet": " | ".join(
                    ",".join(sorted(por_isin[i]["tickers"])) or "-" for i in isins),
                "rotulos_fonte": " | ".join(
                    ",".join(sorted(por_isin[i]["rotulos"])) or "-" for i in isins),
                "fontes": " | ".join(
                    ",".join(sorted(por_isin[i]["fontes"])) for i in isins),
                "n_cota_principal": len(cotas),
                "n_recibo": sum(1 for t in tipos if t == "recibo_subscricao"),
                "n_outro": sum(1 for t in tipos if t == "outro"),
                "n_cand_com_ticker_do_fundo": len(cand_ticker_fundo),
                "isin_do_ticker_do_fundo": (cand_ticker_fundo[0]
                                            if len(cand_ticker_fundo) == 1 else ""),
                "criterio_objetivo_disponivel": criterio})
            ambiguos.append(base)

    reports.mkdir(parents=True, exist_ok=True)

    campos_amb = ["FII", "DATA_COM", "DATA_PAGAMENTO", "TIPO_PROVENTO", "INFO",
                  "VALOR", "ano", "n_candidatos", "classe", "classe_desc", "isins",
                  "isin_tipos", "tickers_fnet", "rotulos_fonte", "fontes",
                  "n_cota_principal", "n_recibo", "n_outro",
                  "n_cand_com_ticker_do_fundo", "isin_do_ticker_do_fundo",
                  "criterio_objetivo_disponivel", "em_grupo_ambiguo"]
    with open(reports / "{}ambiguos_caracterizacao.csv".format(PREFIXO), "w",
              encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos_amb)
        w.writeheader()
        for x in sorted(ambiguos, key=lambda y: (y["classe"], y["FII"], y["DATA_COM"])):
            w.writerow(x)

    campos_nr = ["FII", "DATA_COM", "DATA_PAGAMENTO", "TIPO_PROVENTO", "INFO",
                 "VALOR", "ano", "em_grupo_ambiguo", "n_docs_fnet_do_fundo",
                 "fundo_tem_evidencia_fnet", "motivo"]
    with open(reports / "{}nao_resolvidos_caracterizacao.csv".format(PREFIXO), "w",
              encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos_nr)
        w.writeheader()
        for x in sorted(nao_res, key=lambda y: (y["FII"], y["DATA_COM"])):
            w.writerow(x)

    # Resumo por fundo. O denominador de valor é a soma de TODOS os registros da
    # OkaneBox do fundo — inclui recibo de subscrição, porque é o que existe
    # antes da adjudicação. Não é o provento da cota; é a massa bruta.
    linhas_f: List[Dict[str, Any]] = []
    for tic, a in sorted(por_fundo.items()):
        if not a["n_nr"]:
            continue
        datas = sorted(a["datas_nr"])
        n_anos = len(a["anos_nr"])
        # Rótulos DESCRITIVOS, com corte declarado aqui e em lugar nenhum mais.
        # Não são regra congelada e não entram no config.yaml.
        if a["n_nr"] <= 2:
            padrao = "pontual"
        elif n_anos == 1:
            padrao = "concentrado"
        else:
            padrao = "sistematico"
        linhas_f.append({
            "FII": tic, "n_nao_resolvido": a["n_nr"],
            "n_proventos_total": a["n_total"],
            "pct_eventos": round(100.0 * a["n_nr"] / a["n_total"], 4) if a["n_total"] else "",
            "valor_nao_resolvido": round(a["valor_nr"], 8),
            "valor_total": round(a["valor_total"], 8),
            "pct_valor": (round(100.0 * a["valor_nr"] / a["valor_total"], 4)
                          if a["valor_total"] else ""),
            "primeira_data": datas[0] if datas else "",
            "ultima_data": datas[-1] if datas else "",
            "n_anos_afetados": n_anos,
            "anos": ",".join(sorted(a["anos_nr"])),
            "padrao_descritivo": padrao})
    campos_f = ["FII", "n_nao_resolvido", "n_proventos_total", "pct_eventos",
                "valor_nao_resolvido", "valor_total", "pct_valor", "primeira_data",
                "ultima_data", "n_anos_afetados", "anos", "padrao_descritivo"]
    with open(reports / "{}nao_resolvidos_por_fundo.csv".format(PREFIXO), "w",
              encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos_f)
        w.writeheader()
        for x in sorted(linhas_f, key=lambda y: -y["n_nao_resolvido"]):
            w.writerow(x)

    return {"contagem": contagem, "ambiguos": ambiguos, "nao_res": nao_res,
            "por_fundo": linhas_f}


# --------------------------------------------------- estágio 6 — auditoria
#
# Duas auditorias dirigidas, pedidas depois do diagnóstico. Como o estágio 5:
# SÓ OBSERVA. Não adjudica, não altera `usar_no_painel`, não escreve no CSV
# reconciliado, não toca no config.yaml.
#
# HORIZONTES: `targets.horizontes_principais` está null no config.yaml e o
# DESENHO_ESTRUTURA.md §8 registra horizontes como pendência que bloqueia o
# congelamento, com 1/4/12/26 semanas apenas PROPOSTOS. A contaminação é
# calculada para cada um desses valores e reportada como curva. Não é escolha
# do agente e não congela nada.

HORIZONTES_PROPOSTOS = (1, 4, 12, 26)


def sexta_da_semana(iso: str) -> Optional[date]:
    """
    Rótulo W-FRI de uma data: a sexta-feira NA data ou DEPOIS dela.

    É a convenção do `calendario.frequencia: W-FRI` do config, e a mesma do
    pandas com rótulo à direita. Declarada aqui porque o painel (script 03)
    ainda não existe — esta auditoria não o constrói, apenas usa a mesma grade
    para poder falar de "semana afetada".
    """
    if not iso or len(iso) < 10:
        return None
    try:
        d = date(int(iso[0:4]), int(iso[5:7]), int(iso[8:10]))
    except ValueError:
        return None
    return d + timedelta(days=(4 - d.weekday()) % 7)


def semanas_negociadas(pasta: Path, ini: str, fim: str) -> List[date]:
    """Semanas W-FRI distintas com pregão do fundo, dentro da janela DECIDIDA."""
    try:
        cot = json.load(open(pasta / "01_cotacoes.json", encoding="utf-8"))
    except Exception:
        return []
    vistas = set()
    for r in cot if isinstance(cot, list) else []:
        d = data_iso(r.get("DATPRG", ""))
        if not d or d < ini or d > fim:
            continue
        s = sexta_da_semana(d)
        if s:
            vistas.add(s)
    return sorted(vistas)


def estagio_auditoria(tickers: List[str], raw_ok: Path, cvm_dir: Path,
                      fnet_dir: Path, reports: Path, cfg: Dict[str, Any]
                      ) -> Dict[str, Any]:
    ini = cfgmod.obter(cfg, "periodo.inicio") or "1900-01-01"
    fim = cfgmod.obter(cfg, "periodo.fim") or "2999-12-31"

    # ---------- A) os 14 AMBIGUO sem critério objetivo ----------
    try:
        amb = list(csv.DictReader(
            open(reports / "{}ambiguos_caracterizacao.csv".format(PREFIXO),
                 encoding="utf-8")))
    except Exception:
        raise SystemExit("rode --estagio diagnostico antes de --estagio auditoria")
    alvos = [r for r in amb
             if r["criterio_objetivo_disponivel"] == "nenhum"
             and r["n_cota_principal"] != "0"]

    # A CVM é a fonte oficial de identidade: o informe mensal liga ISIN ao CNPJ
    # e ao nome do fundo. Se apenas um candidato pertence ao CNPJ do fundo, isso
    # é confirmação documental — não heurística.
    mapa = estagio_cvm(cvm_dir)
    cnpj_do_fundo: Dict[str, str] = {}
    nome_do_fundo: Dict[str, str] = {}
    for tic in {r["FII"] for r in alvos}:
        for isin in isins_do_fundo(raw_ok / tic):
            if isin in mapa:
                cnpj_do_fundo[tic] = mapa[isin]["cnpj"]
                nome_do_fundo[tic] = mapa[isin]["nome"]
                break

    linhas_a: List[Dict[str, Any]] = []
    for r in alvos:
        tic = r["FII"]
        isins = r["isins"].split(" | ")
        tipos = r["isin_tipos"].split(" | ")
        tks = r["tickers_fnet"].split(" | ")
        cnpj_f = cnpj_do_fundo.get(tic, "")
        for i, isin in enumerate(isins):
            info = mapa.get(isin, {})
            linhas_a.append({
                "FII": tic, "DATA_COM": r["DATA_COM"], "VALOR": r["VALOR"],
                "classe": r["classe"], "n_candidatos": r["n_candidatos"],
                "candidato_isin": isin,
                "candidato_tipo": tipos[i] if i < len(tipos) else "",
                "candidato_ticker_fnet": tks[i] if i < len(tks) else "",
                "cvm_cnpj_do_isin": info.get("cnpj", ""),
                "cvm_nome_do_isin": info.get("nome", ""),
                "isin_consta_na_cvm": int(bool(info)),
                "cnpj_do_fundo": cnpj_f,
                "nome_do_fundo": nome_do_fundo.get(tic, ""),
                "cnpj_confere": int(bool(cnpj_f) and info.get("cnpj") == cnpj_f)})

    # Veredito por caso: a CVM separa os candidatos?
    por_caso: Dict[Tuple[str, str, str], List[Dict[str, Any]]] = {}
    for x in linhas_a:
        por_caso.setdefault((x["FII"], x["DATA_COM"], x["VALOR"]), []).append(x)
    veredito: Dict[str, int] = {}
    for k, g in por_caso.items():
        n = sum(x["cnpj_confere"] for x in g)
        v = ("cvm_aponta_1" if n == 1 else
             "cvm_aponta_varios" if n > 1 else "cvm_nao_aponta_nenhum")
        for x in g:
            x["veredito_do_caso"] = v
        veredito[v] = veredito.get(v, 0) + 1

    campos_a = ["FII", "DATA_COM", "VALOR", "classe", "n_candidatos",
                "candidato_isin", "candidato_tipo", "candidato_ticker_fnet",
                "cvm_cnpj_do_isin", "cvm_nome_do_isin", "isin_consta_na_cvm",
                "cnpj_do_fundo", "nome_do_fundo", "cnpj_confere", "veredito_do_caso"]
    with open(reports / "{}ambiguos_sem_criterio_detalhe.csv".format(PREFIXO), "w",
              encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos_a)
        w.writeheader()
        for x in sorted(linhas_a, key=lambda y: (y["FII"], y["DATA_COM"],
                                                 y["candidato_isin"])):
            w.writerow(x)

    # ---------- B) fundos com >25% do VALOR não resolvido ----------
    pf = list(csv.DictReader(
        open(reports / "{}nao_resolvidos_por_fundo.csv".format(PREFIXO),
             encoding="utf-8")))
    nr = list(csv.DictReader(
        open(reports / "{}nao_resolvidos_caracterizacao.csv".format(PREFIXO),
             encoding="utf-8")))
    alvos_f = sorted([r for r in pf if r["pct_valor"] and float(r["pct_valor"]) > 25],
                     key=lambda y: -float(y["pct_valor"]))
    casos_por_fundo: Dict[str, List[Dict[str, str]]] = {}
    for r in nr:
        casos_por_fundo.setdefault(r["FII"], []).append(r)

    linhas_b: List[Dict[str, Any]] = []
    for r in alvos_f:
        tic = r["FII"]
        casos = sorted(casos_por_fundo.get(tic, []), key=lambda y: y["DATA_COM"])
        datas = [c["DATA_COM"] for c in casos if c["DATA_COM"]]

        # Todos os proventos do fundo, ordenados: posição relativa da ausência.
        try:
            pro = json.load(open(raw_ok / tic / "01_proventos.json", encoding="utf-8"))
        except Exception:
            pro = []
        todas = sorted({data_iso(x.get("DATA_COM", "")) for x in pro} - {""})
        pos = [todas.index(d) / max(len(todas) - 1, 1) for d in datas if d in todas]
        if not pos:
            local = "sem_serie"
        else:
            mn, mx = min(pos), max(pos)
            local = ("inicio" if mx <= 0.33 else "fim" if mn >= 0.67 else
                     "meio" if (mn >= 0.33 and mx <= 0.67) else "espalhado")

        # Corridas consecutivas na série de proventos do fundo.
        idx = sorted(todas.index(d) for d in datas if d in todas)
        corridas, atual = [], 1
        for a, b in zip(idx, idx[1:]):
            if b == a + 1:
                atual += 1
            else:
                corridas.append(atual)
                atual = 1
        if idx:
            corridas.append(atual)

        semanas = semanas_negociadas(raw_ok / tic, ini, fim)
        i_por_semana = {s: i for i, s in enumerate(semanas)}
        afetadas = sorted({sexta_da_semana(d) for d in datas} - {None})
        afet_idx = sorted({i_por_semana[s] for s in afetadas if s in i_por_semana})

        linha = {
            "FII": tic,
            "n_nao_resolvido": r["n_nao_resolvido"],
            "n_proventos_total": r["n_proventos_total"],
            "pct_eventos": r["pct_eventos"], "pct_valor": r["pct_valor"],
            "valor_nao_resolvido": r["valor_nao_resolvido"],
            "valor_total": r["valor_total"],
            "primeira_data": r["primeira_data"], "ultima_data": r["ultima_data"],
            "n_anos_afetados": r["n_anos_afetados"], "anos": r["anos"],
            "datas_afetadas": ";".join(datas),
            "valores_afetados": ";".join(c["VALOR"] for c in casos),
            "maior_corrida_consecutiva": max(corridas) if corridas else 0,
            "n_corridas": len(corridas),
            "posicao_na_serie": local,
            "n_semanas_negociadas": len(semanas),
            "n_semanas_afetadas": len(afet_idx),
            "semanas_fora_da_grade": len(afetadas) - len(afet_idx)}

        # Contaminação por horizonte. Convenção declarada: alvo com origem na
        # semana w e horizonte h cobre w+1..w+h; contamina se alguma semana
        # afetada cai nesse intervalo. Origens possíveis: 0..n-h-1.
        for h in HORIZONTES_PROPOSTOS:
            origens = max(len(semanas) - h, 0)
            contam = set()
            for i in afet_idx:
                for w in range(max(0, i - h), min(i, origens)):
                    contam.add(w)
            linha["origens_h{}".format(h)] = origens
            linha["contaminados_h{}".format(h)] = len(contam)
            linha["utilizaveis_h{}".format(h)] = origens - len(contam)
            linha["pct_contaminado_h{}".format(h)] = (
                round(100.0 * len(contam) / origens, 2) if origens else "")
        linhas_b.append(linha)

    campos_b = ["FII", "n_nao_resolvido", "n_proventos_total", "pct_eventos",
                "pct_valor", "valor_nao_resolvido", "valor_total", "primeira_data",
                "ultima_data", "n_anos_afetados", "anos", "datas_afetadas",
                "valores_afetados", "maior_corrida_consecutiva", "n_corridas",
                "posicao_na_serie", "n_semanas_negociadas", "n_semanas_afetadas",
                "semanas_fora_da_grade"]
    for h in HORIZONTES_PROPOSTOS:
        campos_b += ["origens_h{}".format(h), "contaminados_h{}".format(h),
                     "utilizaveis_h{}".format(h), "pct_contaminado_h{}".format(h)]
    with open(reports / "{}alto_impacto_valor_auditoria.csv".format(PREFIXO), "w",
              encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos_b)
        w.writeheader()
        for x in linhas_b:
            w.writerow(x)

    return {"casos_14": por_caso, "veredito": veredito, "detalhe_14": linhas_a,
            "fundos_25": linhas_b}


# ------------------------------------------------------------------ main

def main() -> None:
    p = argparse.ArgumentParser(
        description="Reconcilia os proventos da OkaneBox contra B3 e CVM/FNET (ISIN).")
    # `diagnostico` fica FORA de "todos": é leitura, não produção. Roda sob
    # demanda e nunca como efeito colateral da coleta.
    p.add_argument("--estagio", default="todos",
                   choices=["todos", "cvm", "b3", "fnet", "docs", "recon",
                            "diagnostico", "auditoria"])
    p.add_argument("--limite", type=int, default=0, help="piloto com N fundos")
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--config", default=str(RAIZ / "config" / "config.yaml"))
    args = p.parse_args()

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    raw_ok = RAIZ / "data" / "raw" / "okanebox"
    cvm_dir = RAIZ / "data" / "raw" / "cvm"
    b3_dir = RAIZ / "data" / "raw" / "b3"
    fnet_dir = RAIZ / "data" / "raw" / "fnet"
    reports = RAIZ / "outputs" / "reports"
    cfg = cfgmod.carregar(Path(args.config))   # valida que o config existe e parseia
    # Nula enquanto a decisão metodológica não estiver congelada. Não há padrão
    # implícito: sem regra, casos AMBIGUO fazem o script falhar ao final.
    regra_adjudicacao = cfgmod.obter(cfg, "proventos.regra_adjudicacao")
    regra_nao_resolvido = cfgmod.obter(cfg, "proventos.regra_nao_resolvido")

    tickers = sorted(d.name for d in raw_ok.iterdir() if d.is_dir())
    if args.limite:
        # No piloto, prioriza fundos COM conflito — são eles que testam a regra.
        com_conflito = []
        for tic in tickers:
            try:
                pro = json.load(open(raw_ok / tic / "01_proventos.json", encoding="utf-8"))
            except Exception:
                continue
            vistos = set()
            for r in pro:
                k = (r.get("DATA_COM"), r.get("TIPO_PROVENTO"), r.get("INFO"))
                if k in vistos:
                    com_conflito.append(tic)
                    break
                vistos.add(k)
        tickers = (com_conflito or tickers)[: args.limite]
    print("Fundos: {}\n".format(len(tickers)))

    fazer = args.estagio
    mapa: Dict[str, Dict[str, str]] = {}
    cnpj_por_ticker: Dict[str, str] = {}

    # `recon` entrou na lista: a regra 3 da adjudicação precisa da tabela de
    # identidade da CVM para associar candidato ao CNPJ do fundo. Os zips estão
    # em cache, então o custo é de leitura.
    if fazer in ("todos", "cvm", "fnet", "docs", "recon", "diagnostico"):
        print("[0] CVM — tabela de identidade ISIN -> CNPJ")
        mapa = estagio_cvm(cvm_dir)
        print("    {} ISINs mapeados".format(len(mapa)))
        for tic in tickers:
            for isin in isins_do_fundo(raw_ok / tic):
                if isin in mapa:
                    cnpj_por_ticker[tic] = mapa[isin]["cnpj"]
                    break
        print("    {} de {} fundos com CNPJ resolvido".format(
            len(cnpj_por_ticker), len(tickers)))

    if fazer in ("todos", "b3"):
        print("\n[1] B3 — catálogo de ISINs")
        estagio_b3(tickers, b3_dir, args.workers)

    if fazer in ("todos", "fnet"):
        print("\n[2] FNET — metadados dos informes")
        estagio_fnet_meta(cnpj_por_ticker, fnet_dir, args.workers)

    if fazer in ("todos", "docs"):
        print("\n[3] FNET — documentos")
        estagio_fnet_docs(tickers, fnet_dir, args.workers)

    if fazer in ("todos", "recon"):
        print("\n[4] Reconciliação")
        saida = RAIZ / "data" / "interim" / "{}proventos_reconciliados.csv".format(PREFIXO)
        st = estagio_reconciliar(tickers, raw_ok, b3_dir, fnet_dir, saida, reports,
                                 mapa, cnpj_por_ticker)

        man = {"script": "02c_reconciliar_proventos_b3_cvm.py", "run_id": run_id,
               "python": sys.version.split()[0], "n_fundos": len(tickers),
               "regra_adjudicacao": regra_adjudicacao,
               "regra_nao_resolvido": regra_nao_resolvido,
               "estatisticas": st, "saida": str(saida.relative_to(RAIZ))}
        mp = RAIZ / "logs" / "manifests" / \
            "02c_reconciliar_proventos_b3_cvm__{}.json".format(run_id)
        mp.parent.mkdir(parents=True, exist_ok=True)
        mp.write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")

        print("\n" + "=" * 58)
        print("  proventos processados : {}".format(st["linhas"]))
        for k in sorted(st["status"]):
            n = st["status"][k]
            print("    {:<18} {:>6}  ({:.1f}%)".format(k, n, 100.0*n/st["linhas"]))
        print("  em grupo ambiguo      : {}".format(st["em_grupo_ambiguo"]))
        print("  usar_no_painel=1      : {}".format(st["usar"]))
        print("  alertas de auditoria  : {} (nao bloqueantes)".format(st["alertas"]))
        print("  regra_adjudicacao     : {}".format(regra_adjudicacao))
        print("  regra_nao_resolvido   : {}".format(regra_nao_resolvido))
        print("  saida: {}".format(saida))

        # A auditoria fica em disco ANTES da falha: registrar, não apagar. Mas o
        # processo termina com erro para que nada a jusante — o script 03 — leia
        # um CSV com adjudicação pendente como se estivesse fechado.
        # Com as duas regras congeladas o script fecha normalmente. Casos AMBIGUO
        # remanescentes NÃO são falha: são o resultado previsto da regra 6 — não
        # há discriminador objetivo, e a regra manda preservar a incerteza em vez
        # de inventar critério. O que faz falhar é rodar SEM regra congelada.
        faltando = [nome for nome, valor, n in (
            ("proventos.regra_adjudicacao", regra_adjudicacao, st["ambiguos"]),
            ("proventos.regra_nao_resolvido", regra_nao_resolvido,
             st["status"].get("NAO_RESOLVIDO", 0)))
            if valor is None and n]
        if faltando:
            print("\n" + "!" * 58)
            print("  FALHA: decisao metodologica pendente no config.yaml:")
            for nome in faltando:
                print("    {} = null".format(nome))
            print("  Evidencia por caso: {}".format(
                reports / "{}exclusoes_proventos.csv".format(PREFIXO)))
            print("  Decisao do projeto, nao do agente — ver")
            print("  NOTA_PROVENTOS_DUPLICADOS.md, secao 'Enquanto nao se decide'.")
            print("!" * 58)
            sys.exit(1)

        print("\n  02c FECHADO. Os casos AMBIGUO remanescentes sao resultado da")
        print("  regra 6 (sem discriminador objetivo), preservados com")
        print("  usar_no_painel=0. Nada foi imputado.")


    if fazer == "diagnostico":
        print("\n[5] Diagnóstico dos pendentes — SOMENTE OBSERVAÇÃO")
        d = estagio_diagnostico(tickers, raw_ok, b3_dir, fnet_dir, reports,
                                mapa, cnpj_por_ticker)

        # Confere contra o CSV que a reconciliação produziu. Divergência aqui
        # significa que o diagnóstico não descreve o que foi gravado — nesse
        # caso o número a acreditar é o do CSV, e o diagnóstico é que está errado.
        saida = RAIZ / "data" / "interim" / "{}proventos_reconciliados.csv".format(PREFIXO)
        gravado: Dict[str, int] = {}
        try:
            for r in csv.DictReader(open(saida, encoding="utf-8")):
                gravado[r["status"]] = gravado.get(r["status"], 0) + 1
        except Exception:
            gravado = {}
        print("\n  conferencia contra o CSV reconciliado")
        ok = True
        for k in sorted(set(list(gravado) + list(d["contagem"]))):
            a, b = gravado.get(k, 0), d["contagem"].get(k, 0)
            marca = "ok" if a == b else "DIVERGE"
            if a != b:
                ok = False
            print("    {:<16} csv={:<7} diagnostico={:<7} {}".format(k, a, b, marca))
        if not ok:
            print("\n  ATENCAO: diagnostico diverge do CSV. Nao usar para decidir.")

        amb, nr, pf = d["ambiguos"], d["nao_res"], d["por_fundo"]

        print("\n" + "=" * 64)
        print("  AMBIGUO — {} casos, {} fundos".format(
            len(amb), len({x["FII"] for x in amb})))
        print("  Classes exaustivas e mutuamente exclusivas:\n")
        cls: Dict[str, List[Dict[str, Any]]] = {}
        for x in amb:
            cls.setdefault(x["classe"], []).append(x)
        print("    {:<30} {:>6} {:>7} {:>7} {:>10}".format(
            "classe", "casos", "% de " + str(len(amb)), "fundos", "cand/caso"))
        for c in sorted(cls):
            g = cls[c]
            ncand = [x["n_candidatos"] for x in g]
            print("    {:<30} {:>6} {:>6.1f}% {:>7} {:>10}".format(
                c, len(g), 100.0 * len(g) / len(amb), len({x["FII"] for x in g}),
                "{}-{}".format(min(ncand), max(ncand))))
        print("\n  Distribuicao temporal por classe:")
        for c in sorted(cls):
            anos: Dict[str, int] = {}
            for x in cls[c]:
                anos[x["ano"]] = anos.get(x["ano"], 0) + 1
            print("    {:<30} {}".format(
                c, "  ".join("{}:{}".format(a, anos[a]) for a in sorted(anos))))
        print("\n  Criterio objetivo disponivel nos dados:")
        crit: Dict[str, int] = {}
        for x in amb:
            crit[x["criterio_objetivo_disponivel"]] = \
                crit.get(x["criterio_objetivo_disponivel"], 0) + 1
        for k in sorted(crit):
            print("    {:<30} {:>6}  ({:.1f}%)".format(
                k, crit[k], 100.0 * crit[k] / len(amb)))
        print("\n  Dimensao transversal (NAO e classe — ver classe_do_caso):")
        eg = sum(x["em_grupo_ambiguo"] for x in amb)
        print("    todo caso AMBIGUO tem candidatos de MESMO valor, por construcao")
        print("    da chave (data-base, valor). {} de {} estao em grupo da OkaneBox"
              .format(eg, len(amb)))
        print("    com outros registros de valores distintos na mesma data-com.")
        print("\n  Exemplos por classe:")
        for c in sorted(cls):
            for x in cls[c][:2]:
                print("    [{}] {} {} valor={} cand={}".format(
                    c, x["FII"], x["DATA_COM"], x["VALOR"], x["n_candidatos"]))
                print("        isins   : {}".format(x["isins"]))
                print("        tipos   : {}".format(x["isin_tipos"]))
                print("        tickers : {}".format(x["tickers_fnet"]))

        print("\n" + "=" * 64)
        print("  NAO_RESOLVIDO — {} casos, {} fundos".format(
            len(nr), len({x["FII"] for x in nr})))
        for lim in (5, 10, 25, 50):
            q = [x for x in pf if x["pct_eventos"] != "" and x["pct_eventos"] > lim]
            qv = [x for x in pf if x["pct_valor"] != "" and x["pct_valor"] > lim]
            print("    fundos com >{:>2}% dos EVENTOS nao resolvidos: {:>3}"
                  "   |  >{:>2}% do VALOR: {:>3}".format(lim, len(q), lim, len(qv)))
        print("\n  Padrao descritivo (cortes: <=2 casos=pontual; 1 ano=concentrado;")
        print("  2+ anos=sistematico. Rotulo de leitura, nao regra congelada):")
        pad: Dict[str, int] = {}
        for x in pf:
            pad[x["padrao_descritivo"]] = pad.get(x["padrao_descritivo"], 0) + 1
        for k in sorted(pad):
            print("    {:<16} {:>4} fundos".format(k, pad[k]))
        print("\n  Os 12 fundos com maior participacao no VALOR:")
        top = sorted([x for x in pf if x["pct_valor"] != ""],
                     key=lambda y: -y["pct_valor"])[:12]
        print("    {:<10} {:>6} {:>7} {:>9} {:>9} {:>14}".format(
            "FII", "casos", "de", "%eventos", "%valor", "padrao"))
        for x in top:
            print("    {:<10} {:>6} {:>7} {:>8.1f}% {:>8.1f}% {:>14}".format(
                x["FII"], x["n_nao_resolvido"], x["n_proventos_total"],
                x["pct_eventos"], x["pct_valor"], x["padrao_descritivo"]))

        print("\n" + "=" * 64)
        print("  Arquivos gravados:")
        for nome in ("ambiguos_caracterizacao", "nao_resolvidos_caracterizacao",
                     "nao_resolvidos_por_fundo"):
            print("    {}".format(reports / "{}{}.csv".format(PREFIXO, nome)))
        print("\n  Nada foi adjudicado, descartado ou alterado. `usar_no_painel`")
        print("  intacto, config.yaml intacto, script 03 segue bloqueado.")
        print("  proventos.regra_adjudicacao   = {}".format(
            cfgmod.obter(cfg, "proventos.regra_adjudicacao")))
        print("  proventos.regra_nao_resolvido = {}".format(
            cfgmod.obter(cfg, "proventos.regra_nao_resolvido")))


    if fazer == "auditoria":
        print("\n[6] Auditoria dirigida — SOMENTE OBSERVAÇÃO")
        a = estagio_auditoria(tickers, raw_ok, cvm_dir, fnet_dir, reports, cfg)

        print("\n" + "=" * 68)
        print("  A) AMBIGUO sem criterio objetivo — {} casos".format(len(a["casos_14"])))
        print("     Fonte oficial consultada: informe mensal da CVM (ISIN -> CNPJ).")
        print("     Veredito por caso:")
        for k in sorted(a["veredito"]):
            print("       {:<24} {:>3}".format(k, a["veredito"][k]))
        print()
        atual = None
        for x in sorted(a["detalhe_14"], key=lambda y: (y["FII"], y["DATA_COM"],
                                                        y["candidato_isin"])):
            chave = (x["FII"], x["DATA_COM"], x["VALOR"])
            if chave != atual:
                atual = chave
                print("     {} {} valor={}  [{}]".format(
                    x["FII"], x["DATA_COM"], x["VALOR"], x["veredito_do_caso"]))
                print("       fundo: CNPJ {} — {}".format(
                    x["cnpj_do_fundo"] or "?", x["nome_do_fundo"] or "?"))
            marca = "<== CONFERE" if x["cnpj_confere"] else ""
            print("         {:<14} tk={:<12} cvm={:<20} {:.28} {}".format(
                x["candidato_isin"], x["candidato_ticker_fnet"] or "-",
                x["cvm_cnpj_do_isin"] or "AUSENTE NA CVM",
                x["cvm_nome_do_isin"] or "", marca))

        print("\n" + "=" * 68)
        fs = a["fundos_25"]
        print("  B) Fundos com >25% do VALOR nao resolvido — {} fundos".format(len(fs)))
        print("     Horizontes 1/4/12/26: PROPOSTA do DESENHO_ESTRUTURA §8,")
        print("     nao congelada. targets.horizontes_principais segue null.")
        print("     Alvo com origem em w cobre w+1..w+h; contamina se semana")
        print("     afetada cai no intervalo.\n")
        print("     {:<9} {:>5} {:>7} {:>7} {:>6} {:>5} {:>11}".format(
            "FII", "casos", "%event", "%valor", "sem_af", "corr", "posicao"))
        for x in fs:
            print("     {:<9} {:>5} {:>6.1f}% {:>6.1f}% {:>6} {:>5} {:>11}".format(
                x["FII"], x["n_nao_resolvido"], float(x["pct_eventos"]),
                float(x["pct_valor"]), x["n_semanas_afetadas"],
                x["maior_corrida_consecutiva"], x["posicao_na_serie"]))
        print("\n     Semanas de origem ainda utilizaveis, por horizonte:")
        print("     {:<9} {:>7} {:>15} {:>15} {:>15} {:>15}".format(
            "FII", "semanas", "h=1", "h=4", "h=12", "h=26"))
        for x in fs:
            cel = []
            for h in HORIZONTES_PROPOSTOS:
                u, o = x["utilizaveis_h{}".format(h)], x["origens_h{}".format(h)]
                p = x["pct_contaminado_h{}".format(h)]
                cel.append("{}/{} ({}%)".format(u, o, p if p != "" else "-"))
            print("     {:<9} {:>7} {:>15} {:>15} {:>15} {:>15}".format(
                x["FII"], x["n_semanas_negociadas"], *cel))

        print("\n" + "=" * 68)
        print("  Arquivos gravados:")
        for nome in ("ambiguos_sem_criterio_detalhe", "alto_impacto_valor_auditoria"):
            print("    {}".format(reports / "{}{}.csv".format(PREFIXO, nome)))
        print("\n  Nada adjudicado, nada descartado, nada congelado.")
        print("  proventos.regra_adjudicacao   = {}".format(
            cfgmod.obter(cfg, "proventos.regra_adjudicacao")))
        print("  proventos.regra_nao_resolvido = {}".format(
            cfgmod.obter(cfg, "proventos.regra_nao_resolvido")))
        print("  targets.horizontes_principais = {}".format(
            cfgmod.obter(cfg, "targets.horizontes_principais")))


if __name__ == "__main__":
    main()
