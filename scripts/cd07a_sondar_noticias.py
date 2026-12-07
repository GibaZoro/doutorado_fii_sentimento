#!/usr/bin/env python3
"""CD07a - sondagem das fontes de noticias e opinioes (contagens, sem montar corpus).

Proposta aprovada em 15/11/2026: documentacao/PROPOSTA_CD07a_sondagem_noticias_v1.md, que implementa o
primeiro passo da proposta CD07 (PROPOSTA_CD07_noticias_fontes_abertas_v1.md, aprovada em 15/11/2026, com
D1, D2 e D5). Escolhas aprovadas: E1 orcamento CC-NEWS 20 GB; E2 GDELT 1 arquivo por semana; E3 os 346
FIIs; E4 guardar os zips do GDELT; E5 BigQuery fora.

O que faz: conta quantas noticias e colunas citam os FIIs (tickers do CD01), por ano e por fonte.
O que NAO faz: nao monta corpus, nao guarda texto de noticia e nao acessa portal de noticias diretamente.
Guarda contagens, URLs, datas e ponteiros (arquivo, posicao e hash) para a coleta futura (D2: o texto de
arquivos publicos e processado so internamente).

Modulos:
  M1 GDELT 2.0, fluxo traduzido: 1 arquivo GKG por semana (semente fixa por semana), linhas com srclc:por;
     dominio, data do lote, URL, titulo (campo Extras, quando existe) e tom V1.5. Zips guardados em
     data/text_corpus/raw/gdelt_gkg_traducao/ (dado aberto; so acrescimos; md5 da lista conferido).
  M2 CC-NEWS: arquivos WARC estratificados por ano dentro de um orcamento de download, lidos em fluxo
     membro a membro (gzip por registro). Registros HTML em portugues do Brasil (dominio .br ou lang pt-BR):
     contagens por dominio, ticker (titulo e corpo), termos de FII, nome (menor confianca), secao de opiniao
     na URL e data declarada nas metatags. Guarda ponteiros (arquivo, posicao, tamanho, Record-ID,
     WARC-Date, digest). Nenhum texto.
  M3 Wayback (CDX): primeira captura por URL exata para ate N URLs sorteadas entre as achadas em M1/M2;
     uma consulta por dominio para os 20 dominios com mais mencoes (registra 200, 403 ou 429).
  M4 Noticias da CVM (gov.br, CC BY-ND 3.0): listagem paginada (b_start:int), titulo, data, resumo, URL;
     conferencia do rodape de licenca em cada pagina.
  M5 Datasets: inventario por metadados da API do Hugging Face e contagem nos titulos e descricoes do
     dataset lucasalmda/pt-br-financial-news-sentiment (copia guardada em data/text_corpus/raw/datasets/).

Estimativas: para M1 e M2, total do ano = total de arquivos do ano x media por arquivo da amostra; IC 95%
por bootstrap de arquivos (agregados). V-N1 preliminar por aproximacao de Poisson (ver resumo). Previa da
V-N3: WARC-Date x data declarada x primeira captura no Wayback.

Uso (raiz do projeto, .venv_gilberto ativo):
  python scripts/cd07a_sondar_noticias.py --ate 2026-11-15                 # previa: so listas e HEAD
  python scripts/cd07a_sondar_noticias.py --ate 2026-11-15 --write         # executa e publica
  python scripts/cd07a_sondar_noticias.py --self-test                      # testes offline
Opcoes: --modulos M1,M2,M3,M4,M5  --orcamento-gb 20  --gdelt-por-semana 1  --wayback-max 300
        --cvm-max-paginas 300  --semente 20261115  --output-dir  --raw-dir
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import gzip
import hashlib
import html as htmllib
import io
import json
import math
import os
import platform
import random
import re
import shutil
import socket
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zipfile
import zlib
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Iterator

import pandas as pd

VERSAO = "CD07a_v1"
REVISAO_SCRIPT = "1.0.0"
CD01_PADRAO = "data/text_corpus/registry/cd01_v1"
SAIDA_PADRAO = "data/text_corpus/registry/cd07a_sondagem_v1"
RAW_PADRAO = "data/text_corpus/raw"
SEMENTE_PADRAO = 20261115

GDELT_LISTA = "http://data.gdeltproject.org/gdeltv2/masterfilelist-translation.txt"
GDELT_INICIO = date(2015, 2, 16)              # segunda-feira da semana do primeiro lote (19/02/2015)
CCNEWS_BASE = "https://data.commoncrawl.org/"
CCNEWS_INICIO = (2016, 8)
WAYBACK_CDX = "https://web.archive.org/cdx/search/cdx"
CVM_LISTA = "https://www.gov.br/cvm/pt-br/assuntos/noticias"
HF_API = "https://huggingface.co/api/datasets"
HF_RESOLVE = "https://huggingface.co/datasets/{id}/resolve/main/{arq}"
HF_ALVO = "lucasalmda/pt-br-financial-news-sentiment"
HF_BUSCAS = ("financial news portuguese", "noticias financeiras", "mercado financeiro", "fundos imobiliarios",
             "fii", "brazilian financial", "brazilian stock", "b3", "sentimento financeiro", "noticias economia")
HF_LIMITE_BYTES = 300 * 1024 ** 2

UA = "Mozilla/5.0 (compatible; doutorado-fii-corpus/1.0; pesquisa academica; sondagem CD07a)"
PAUSA_S = 1.0
TENTATIVAS = 6
TIMEOUT_S = 90
MAX_MEMBRO = 50 * 1024 ** 2
DOMINIOS_TESTE_WAYBACK = 20
MAX_429_SEGUIDOS = 5
BOOTSTRAP_B = 2000
ANOS_VN1 = (2017, 2026)

DESLOC = {"M1": 21, "M2": 22, "M3": 23, "bootstrap": 24}
MODULOS = ("M1", "M2", "M3", "M4", "M5")

RE_TICKER_FORMA = re.compile(r"^[A-Z]{4}1[1-4]B?$")
RE_FII_TEXTO = re.compile(r"\bfundos?\s+(?:de\s+investimento\s+)?imobili[aá]rios?\b", re.I)
RE_FII_SIGLA = re.compile(r"(?<![A-Za-z0-9])(?:FIIs?|IFIX)(?![A-Za-z0-9])")
RE_FII_URL = re.compile(r"(?<![a-z0-9])(?:fiis?|ifix|fundos?-(?:de-)?(?:investimento-)?imobiliarios?)(?![a-z0-9])")
RE_OPINIAO_URL = re.compile(r"/(?:colunas?|colunistas?|opiniao|opinioes|analises?|blogs?)(?:/|$)")
RE_SCRIPT = re.compile(r"<(script|style|noscript)\b.*?</\1\s*>", re.S | re.I)
RE_COMENT = re.compile(r"<!--.*?-->", re.S)
RE_TAG = re.compile(r"<[^>]+>")
RE_ESPACO = re.compile(r"\s+")
RE_TITLE = re.compile(r"<title\b[^>]*>(.*?)</title\s*>", re.S | re.I)
RE_OG_TITLE = re.compile(r"<meta\b[^>]*property\s*=\s*[\"']og:title[\"'][^>]*content\s*=\s*[\"']([^\"']*)", re.I)
RE_LANG = re.compile(r"<html\b[^>]*\blang\s*=\s*[\"']?([A-Za-z]{2}(?:[-_][A-Za-z]{2})?)", re.I)
RE_CHARSET_META = re.compile(rb"<meta[^>]+charset\s*=\s*[\"']?([A-Za-z0-9_\-]+)", re.I)
RE_DATAS_DECL = (
    re.compile(r"<meta\b[^>]*(?:property|name|itemprop)\s*=\s*[\"'](?:article:published_time|datePublished|"
               r"publishdate|pubdate|date|dc\.date|parsely-pub-date)[\"'][^>]*content\s*=\s*[\"']([^\"']+)", re.I),
    re.compile(r"<meta\b[^>]*content\s*=\s*[\"']([^\"']+)[\"'][^>]*(?:property|name|itemprop)\s*=\s*[\"']"
               r"(?:article:published_time|datePublished|publishdate|pubdate)[\"']", re.I),
    re.compile(r"\"datePublished\"\s*:\s*\"([^\"]+)\"", re.I),
    re.compile(r"<time\b[^>]*itemprop\s*=\s*[\"']datePublished[\"'][^>]*datetime\s*=\s*[\"']([^\"']+)", re.I),
)
RE_PAGE_TITLE = re.compile(r"<PAGE_TITLE>(.*?)</PAGE_TITLE>", re.S)
RE_CVM_LINK = re.compile(r"<a\b[^>]*href\s*=\s*[\"']((?:https://www\.gov\.br)?/cvm/pt-br/assuntos/noticias/[^\"'#?]+)[\"']"
                         r"[^>]*>(.*?)</a>", re.S | re.I)
RE_DATA_BR = re.compile(r"\b(\d{2})/(\d{2})/(\d{4})\b")
RE_LICENCA_CVM = re.compile(r"Creative\s+Commons\s+Atribui[cç][aã]o-SemDeriva[cç][oõ]es\s+3\.0", re.I)

GENERICOS_NOME = ("fundo de investimento imobiliario", "fundo de investimento", "fundo imobiliario",
                  "classe de investimento imobiliario", "classe unica", "responsabilidade limitada", "fii",
                  "fic", "fof", "de investimento imobiliario", "investimento imobiliario")

try:
    from zoneinfo import ZoneInfo
    FUSO_BR = ZoneInfo("America/Sao_Paulo")
except Exception:  # pragma: no cover
    FUSO_BR = timezone(timedelta(hours=-3))


# ----------------------------------------------------------------- utilitarios

def agora_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def json_bytes(obj: Any) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n").encode("utf-8")


def csv_bytes(linhas: list[dict], campos: list[str]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=campos, quoting=csv.QUOTE_ALL, lineterminator="\r\n", extrasaction="ignore")
    w.writeheader()
    w.writerows(linhas)
    return ("﻿" + buf.getvalue()).encode("utf-8")


def versao_pacote(nome: str) -> str:
    try:
        from importlib.metadata import version
        return version(nome)
    except Exception:
        return "ausente"


def gb(n: float) -> str:
    return f"{n / 1024 ** 3:.2f} GB"


def host_de(url: str) -> str:
    try:
        h = (urllib.parse.urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""
    return h[4:] if h.startswith("www.") else h


def normalizar(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return RE_ESPACO.sub(" ", s).strip()


def para_utc(bruto: str) -> tuple[str, bool]:
    """Data declarada -> ISO UTC. Devolve (iso, fuso_assumido). '' se nao der para interpretar."""
    s = (bruto or "").strip()
    if not s:
        return "", False
    s2 = s.replace("Z", "+00:00")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s2):
        s2 += "T00:00:00"
    s2 = re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", s2)
    try:
        d = datetime.fromisoformat(s2)
    except ValueError:
        return "", False
    assumido = d.tzinfo is None
    if assumido:
        d = d.replace(tzinfo=FUSO_BR)
    return d.astimezone(timezone.utc).isoformat(timespec="seconds"), assumido


def ts14_para_utc(ts: str) -> str:
    try:
        return datetime.strptime(ts[:14], "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc).isoformat(timespec="seconds")
    except ValueError:
        return ""


def horas_entre(a_iso: str, b_iso: str) -> float | None:
    try:
        return (datetime.fromisoformat(a_iso) - datetime.fromisoformat(b_iso)).total_seconds() / 3600
    except (TypeError, ValueError):
        return None


def quantil(v: list[float], q: float) -> float | None:
    if not v:
        return None
    s = sorted(v)
    k = (len(s) - 1) * q
    i, f = int(math.floor(k)), k - math.floor(k)
    return s[i] if i + 1 >= len(s) else s[i] + (s[i + 1] - s[i]) * f


# ----------------------------------------------------------------- HTTP

class Resposta:
    def __init__(self, status: int, cabecalhos: dict[str, str], fluxo: Any):
        self.status = status
        self.cabecalhos = {k.lower(): v for k, v in (cabecalhos or {}).items()}
        self.fluxo = fluxo

    def ler(self) -> bytes:
        return self.fluxo.read() if self.fluxo is not None else b""

    def fechar(self) -> None:
        with contextlib.suppress(Exception):
            if self.fluxo is not None:
                self.fluxo.close()


def _abrir_urllib(url: str, metodo: str, cabecalhos: dict[str, str], timeout: float) -> Resposta:
    req = urllib.request.Request(url, method=metodo, headers=cabecalhos)
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        return Resposta(r.status, dict(r.headers.items()), r)
    except urllib.error.HTTPError as e:
        return Resposta(e.code, dict(e.headers.items()) if e.headers else {}, e)


class Http:
    """Uma conexao por vez, pausa por servico, ate 6 tentativas com espera crescente e Retry-After."""

    def __init__(self, abrir: Callable[..., Resposta] = _abrir_urllib, dormir: Callable[[float], None] = time.sleep,
                 pausa: float = PAUSA_S, tentativas: int = TENTATIVAS, timeout: float = TIMEOUT_S):
        self.abrir, self.dormir, self.pausa, self.tentativas, self.timeout = abrir, dormir, pausa, tentativas, timeout
        self.ultimo: dict[str, float] = {}
        self.pedidos: Counter = Counter()
        self.status: Counter = Counter()
        self.falhas: list[dict] = []
        self.bytes_baixados = 0

    def _esperar(self, host: str) -> None:
        t = self.ultimo.get(host)
        if t is not None:
            falta = self.pausa - (time.monotonic() - t)
            if falta > 0:
                self.dormir(falta)
        self.ultimo[host] = time.monotonic()

    def pedir(self, url: str, metodo: str = "GET", cabecalhos: dict | None = None, fluxo: bool = False,
              repetir_em: tuple[int, ...] = (429, 500, 502, 503, 504)) -> Resposta | None:
        host = urllib.parse.urlsplit(url).netloc
        cab = {"User-Agent": UA, "Accept-Encoding": "identity"}
        cab.update(cabecalhos or {})
        ultimo_erro = ""
        for k in range(self.tentativas):
            self._esperar(host)
            self.pedidos[host] += 1
            try:
                r = self.abrir(url, metodo, cab, self.timeout)
            except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError, OSError) as e:
                ultimo_erro = f"{type(e).__name__}: {e}"
                self.dormir(min(60.0, 2.0 ** k))
                continue
            self.status[f"{host} {r.status}"] += 1
            if r.status in repetir_em and k < self.tentativas - 1:
                ra = r.cabecalhos.get("retry-after", "")
                espera = float(ra) if ra.strip().isdigit() else min(60.0, 2.0 ** k)
                r.fechar()
                ultimo_erro = f"HTTP {r.status}"
                self.dormir(espera)
                continue
            if not fluxo and metodo != "HEAD":
                corpo = r.ler()
                r.fechar()
                self.bytes_baixados += len(corpo)
                r.fluxo = io.BytesIO(corpo)
            return r
        self.falhas.append({"url": url, "metodo": metodo, "erro": ultimo_erro, "quando": agora_utc()})
        return None

    def texto(self, url: str, **kw) -> tuple[int, str]:
        r = self.pedir(url, **kw)
        if r is None:
            return 0, ""
        corpo = r.ler()
        return r.status, corpo.decode("utf-8", errors="replace")

    def resumo(self) -> dict:
        return {"pedidos_por_servico": dict(self.pedidos), "status": dict(self.status), "falhas": self.falhas,
                "bytes_baixados_em_memoria": self.bytes_baixados}


# ----------------------------------------------------------------- CD01

def detectar_coluna_ticker(df: pd.DataFrame) -> str:
    melhores = []
    for c in df.columns:
        vals = [str(v).strip().upper() for v in df[c].dropna().tolist() if str(v).strip()]
        if not vals:
            continue
        frac = sum(1 for v in vals if RE_TICKER_FORMA.match(v)) / len(vals)
        if frac >= 0.9:
            prefer = 1 if re.search(r"ticker|codigo|cod_neg|negociacao", str(c), re.I) else 0
            melhores.append((prefer, len(set(vals)), str(c)))
    if not melhores:
        raise ValueError(f"Nenhuma coluna com tickers (formato AAAA11) em {list(df.columns)}")
    melhores.sort(reverse=True)
    return melhores[0][2]


def detectar_coluna_nome(df: pd.DataFrame, col_ticker: str) -> str | None:
    cands = []
    for c in df.columns:
        if c == col_ticker or not re.search(r"nome|denomina", str(c), re.I):
            continue
        vals = df[c].dropna().astype(str)
        if vals.empty or vals.str.len().median() < 6:
            continue
        cands.append((0 if re.search(r"norm", str(c), re.I) else 1, vals.nunique(), str(c)))
    if not cands:
        return None
    cands.sort(key=lambda t: (t[0], -t[1]))
    return cands[0][2]


def nome_para_busca(nome: str) -> str:
    n = " " + normalizar(nome) + " "
    for g in sorted(GENERICOS_NOME, key=len, reverse=True):
        n = n.replace(" " + g + " ", " ")
    n = RE_ESPACO.sub(" ", n).strip()
    return n if len(n) >= 12 and len(n.split()) >= 2 else ""


def ler_cd01(raiz: Path, cd01_rel: str) -> dict:
    pasta = raiz / cd01_rel
    man_p = pasta / "cd01_manifesto.json"
    if not man_p.exists():
        raise FileNotFoundError(f"Manifesto do CD01 ausente: {man_p}")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    esperados = man.get("outputs_sha256", {})
    shas = {}
    for nome in ("cd01_cadastro_fiis.parquet", "cd01_denominacoes_fiis.parquet"):
        p = pasta / nome
        if not p.exists():
            raise FileNotFoundError(f"Arquivo do CD01 ausente: {p}")
        shas[nome] = sha256_arquivo(p)
        if nome in esperados and esperados[nome] != shas[nome]:
            raise ValueError(f"sha256 de {nome} nao confere com o manifesto do CD01")
    cad = pd.read_parquet(pasta / "cd01_cadastro_fiis.parquet")
    col_t = detectar_coluna_ticker(cad)
    tickers = sorted({str(v).strip().upper() for v in cad[col_t].dropna() if RE_TICKER_FORMA.match(str(v).strip().upper())})
    den = pd.read_parquet(pasta / "cd01_denominacoes_fiis.parquet")
    nomes: list[tuple[str, str]] = []
    col_dt, col_dn = None, None
    try:
        col_dt = detectar_coluna_ticker(den)
        col_dn = detectar_coluna_nome(den, col_dt)
    except ValueError:
        pass
    excluidos_ambiguos = 0
    if col_dt and col_dn:
        por_nome: dict[str, set] = defaultdict(set)
        conj = set(tickers)
        for t, n in zip(den[col_dt].astype(str).str.strip().str.upper(), den[col_dn].astype(str)):
            b = nome_para_busca(n)
            if b and t in conj:
                por_nome[b].add(t)
        for b, ts in sorted(por_nome.items()):
            if len(ts) == 1:
                nomes.append((next(iter(ts)), b))
            else:
                excluidos_ambiguos += 1
    return {"tickers": tickers, "nomes": nomes, "sha256": shas, "colunas": {"cadastro_ticker": col_t,
            "denominacoes_ticker": col_dt, "denominacoes_nome": col_dn}, "nomes_ambiguos_excluidos": excluidos_ambiguos,
            "manifesto_cd01": str(man_p.relative_to(raiz))}


# ----------------------------------------------------------------- casamento

class Casador:
    def __init__(self, tickers: Iterable[str], nomes: Iterable[tuple[str, str]] = ()):
        ts = sorted({t.upper() for t in tickers}, key=lambda x: (-len(x), x))
        if not ts:
            raise ValueError("Lista de tickers vazia")
        alt = "|".join(re.escape(t) for t in ts)
        self.re_ticker = re.compile(r"(?<![A-Za-z0-9])(" + alt + r")(?![A-Za-z0-9])", re.I)
        self.nomes = [(t, " " + n + " ") for t, n in nomes]

    def tickers(self, texto: str) -> Counter:
        return Counter(m.group(1).upper() for m in self.re_ticker.finditer(texto or ""))

    def nomes_em(self, texto_norm: str) -> set[str]:
        alvo = " " + texto_norm + " "
        return {t for t, n in self.nomes if n in alvo}

    @staticmethod
    def termo_fii(texto: str) -> bool:
        return bool(RE_FII_TEXTO.search(texto or "") or RE_FII_SIGLA.search(texto or ""))

    @staticmethod
    def termo_fii_url(url: str) -> bool:
        return bool(RE_FII_URL.search((url or "").lower()))

    @staticmethod
    def opiniao_url(url: str) -> bool:
        try:
            caminho = urllib.parse.urlsplit(url).path.lower()
        except ValueError:
            return False
        return bool(RE_OPINIAO_URL.search(caminho))


def situacao_licenca(dominio: str) -> tuple[str, str]:
    d = dominio.lower()
    if d.endswith("gov.br"):
        return "aberta", "rodape gov.br: CC BY-ND 3.0 (conferido na CVM pelo M4)"
    if d.endswith("agenciabrasil.ebc.com.br") or d == "ebc.com.br" or d.endswith(".ebc.com.br"):
        return "jornalistica", "Agencia Brasil: reproducao para fins jornalisticos; uso em pesquisa a confirmar com a EBC"
    return "terceiros", "texto de terceiros; uso interno (D2, 15/11/2026)"


# ----------------------------------------------------------------- M1 GDELT

def ler_lista_gdelt(texto: str) -> list[dict]:
    itens = []
    for linha in texto.splitlines():
        partes = linha.strip().split()
        if len(partes) != 3 or not partes[2].endswith(".translation.gkg.csv.zip"):
            continue
        nome = partes[2].rsplit("/", 1)[-1]
        ts = nome.split(".", 1)[0]
        if not re.fullmatch(r"\d{14}", ts):
            continue
        try:
            tam = int(partes[0])
        except ValueError:
            continue
        itens.append({"ts": ts, "tamanho": tam, "md5": partes[1].lower(), "url": partes[2], "nome": nome})
    return itens


def semana_de(ts: str) -> date:
    d = date(int(ts[:4]), int(ts[4:6]), int(ts[6:8]))
    return d - timedelta(days=d.weekday())


def amostrar_gdelt(itens: list[dict], semente: int, por_semana: int, ate: date) -> list[dict]:
    grupos: dict[date, list[dict]] = defaultdict(list)
    for it in itens:
        s = semana_de(it["ts"])
        if s >= GDELT_INICIO and s + timedelta(days=6) <= ate:
            grupos[s].append(it)
    escolhidos = []
    for s in sorted(grupos):
        lst = sorted(grupos[s], key=lambda x: x["ts"])
        rnd = random.Random(f"{semente + DESLOC['M1']}|gdelt|{s.isoformat()}")
        for it in sorted(rnd.sample(lst, min(por_semana, len(lst))), key=lambda x: x["ts"]):
            escolhidos.append(dict(it, semana=s.isoformat(), ano=int(it["ts"][:4])))
    return escolhidos


def processar_gkg_zip(dados: bytes, casador: Casador, nome_arquivo: str) -> dict:
    r = {"n_linhas": 0, "n_pt": 0, "por_dominio": Counter(), "achados": [], "por_ticker_url": Counter(),
         "por_ticker_titulo": Counter(), "n_fii_url": 0, "n_fii_titulo": 0, "n_opiniao": 0, "n_com_titulo": 0}
    with zipfile.ZipFile(io.BytesIO(dados)) as z:
        nomes = [n for n in z.namelist() if n.lower().endswith(".csv")]
        if not nomes:
            raise ValueError("zip do GKG sem CSV")
        bruto = z.read(nomes[0])
    for linha in bruto.decode("utf-8", errors="replace").split("\n"):
        if not linha.strip():
            continue
        r["n_linhas"] += 1
        f = linha.rstrip("\r").split("\t")
        if len(f) < 5:
            continue
        ti = next((x for x in f[20:] if x.startswith("srclc:")), "")
        if not ti.startswith("srclc:por"):
            continue
        r["n_pt"] += 1
        url = f[4]
        dominio = (f[3] or host_de(url)).lower()
        dominio = dominio[4:] if dominio.startswith("www.") else dominio
        r["por_dominio"][dominio] += 1
        extras = f[26] if len(f) > 26 else ""
        mt = RE_PAGE_TITLE.search(extras)
        titulo = htmllib.unescape(mt.group(1)).strip() if mt else ""
        if titulo:
            r["n_com_titulo"] += 1
        t_url = casador.tickers(url.replace("-", " ").replace("/", " ").replace("_", " "))
        t_tit = casador.tickers(titulo)
        fii_url, fii_tit = casador.termo_fii_url(url), casador.termo_fii(titulo)
        opi = casador.opiniao_url(url)
        r["n_fii_url"] += fii_url
        r["n_fii_titulo"] += fii_tit
        r["n_opiniao"] += opi
        for t in t_url:
            r["por_ticker_url"][t] += 1
        for t in t_tit:
            r["por_ticker_titulo"][t] += 1
        if t_url or t_tit or fii_url or fii_tit:
            tom = ""
            if len(f) > 15 and f[15]:
                tom = f[15].split(",")[0]
            r["achados"].append({"data_lote": f[1], "data_lote_utc": ts14_para_utc(f[1]), "dominio": dominio, "url": url,
                                 "titulo_gdelt": titulo[:300], "tickers_url": ";".join(sorted(t_url)),
                                 "tickers_titulo": ";".join(sorted(t_tit)), "fii_termo_url": int(fii_url),
                                 "fii_termo_titulo": int(fii_tit), "opiniao_url": int(opi), "tom_v15": tom,
                                 "arquivo_gdelt": nome_arquivo})
    return r


def executar_m1(http: Http, casador: Casador, a: argparse.Namespace, raiz: Path, ate: date, write: bool) -> dict:
    t0 = time.monotonic()
    st, texto = http.texto(GDELT_LISTA)
    dur = max(time.monotonic() - t0, 1e-6)
    if st != 200 or not texto:
        return {"status": "falha", "motivo": f"lista do GDELT indisponivel (HTTP {st})"}
    itens = ler_lista_gdelt(texto)
    total_por_ano = Counter(int(it["ts"][:4]) for it in itens if semana_de(it["ts"]) + timedelta(days=6) <= ate)
    amostra = amostrar_gdelt(itens, a.semente, a.gdelt_por_semana, ate)
    plano = {"lista": GDELT_LISTA, "lista_bytes": len(texto.encode("utf-8")), "lista_sha256": sha256_bytes(texto.encode("utf-8")),
             "arquivos_na_lista": len(itens), "semanas": len({x["semana"] for x in amostra}), "arquivos_sorteados": len(amostra),
             "bytes_sorteados": sum(x["tamanho"] for x in amostra), "vazao_estimada_bps": len(texto.encode()) / dur,
             "total_arquivos_por_ano": dict(sorted(total_por_ano.items()))}
    if not write:
        return {"status": "previa", "plano": plano}
    raw = raiz / a.raw_dir / "gdelt_gkg_traducao"
    (raw / "_listas").mkdir(parents=True, exist_ok=True)
    lista_p = raw / "_listas" / f"masterfilelist-translation_{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.txt"
    lista_p.write_text(texto, encoding="utf-8")
    por_arquivo, achados, por_dominio_ano = [], [], Counter()
    for i, it in enumerate(amostra, 1):
        destino = raw / it["ts"][:4] / it["nome"]
        dados = None
        if destino.exists():
            dados = destino.read_bytes()
            if hashlib.md5(dados).hexdigest() != it["md5"]:
                por_arquivo.append(dict(it, ok=0, erro="arquivo local com md5 diferente da lista; nao sobrescrito"))
                continue
        else:
            r = http.pedir(it["url"])
            if r is None or r.status != 200:
                por_arquivo.append(dict(it, ok=0, erro=f"download falhou (HTTP {getattr(r, 'status', 0)})"))
                continue
            dados = r.ler()
            if hashlib.md5(dados).hexdigest() != it["md5"]:
                por_arquivo.append(dict(it, ok=0, erro="md5 do download difere da lista"))
                continue
            destino.parent.mkdir(parents=True, exist_ok=True)
            tmp = destino.with_suffix(".parcial")
            tmp.write_bytes(dados)
            os.replace(tmp, destino)
        try:
            res = processar_gkg_zip(dados, casador, it["nome"])
        except (zipfile.BadZipFile, ValueError) as e:
            por_arquivo.append(dict(it, ok=0, erro=f"leitura: {e}"))
            continue
        for d, n in res["por_dominio"].items():
            por_dominio_ano[(d, it["ano"])] += n
        achados.extend(dict(x, ano=it["ano"]) for x in res["achados"])
        por_arquivo.append(dict(it, ok=1, erro="", n_linhas=res["n_linhas"], n_pt=res["n_pt"],
                                n_com_titulo=res["n_com_titulo"], n_fii_url=res["n_fii_url"],
                                n_fii_titulo=res["n_fii_titulo"], n_opiniao=res["n_opiniao"],
                                n_achados=len(res["achados"]),
                                por_ticker_url=dict(res["por_ticker_url"]), por_ticker_titulo=dict(res["por_ticker_titulo"])))
        if i % 25 == 0 or i == len(amostra):
            print(f"  M1 {i}/{len(amostra)} arquivos; linhas PT acumuladas {sum(x.get('n_pt', 0) for x in por_arquivo)}; "
                  f"achados {len(achados)}", flush=True)
    return {"status": "ok", "plano": plano, "por_arquivo": por_arquivo, "achados": achados,
            "por_dominio_ano": por_dominio_ano, "lista_guardada": str(lista_p.relative_to(raiz)),
            "lista_guardada_sha256": sha256_arquivo(lista_p)}


# ----------------------------------------------------------------- M2 CC-NEWS

def meses_ccnews(ate: date) -> list[tuple[int, int]]:
    fim = (ate.year, ate.month - 1) if ate.month > 1 else (ate.year - 1, 12)
    a, m = CCNEWS_INICIO
    out = []
    while (a, m) <= fim:
        out.append((a, m))
        a, m = (a, m + 1) if m < 12 else (a + 1, 1)
    return out


def ler_paths_gz(dados: bytes) -> list[str]:
    try:
        texto = gzip.decompress(dados).decode("utf-8", errors="replace")
    except OSError:
        texto = dados.decode("utf-8", errors="replace")
    return [ln.strip() for ln in texto.splitlines() if ln.strip().endswith(".warc.gz")]


def amostrar_ccnews(paths_por_mes: dict[tuple[int, int], list[str]], tamanho: Callable[[str], int | None],
                    orcamento: int, semente: int) -> tuple[list[dict], dict]:
    anos = sorted({a for a, _ in paths_por_mes})
    if not anos:
        return [], {"heads": 0}
    orc_ano = orcamento // len(anos)
    escolhidos, heads = [], 0
    for ano in anos:
        rnd = random.Random(f"{semente + DESLOC['M2']}|ccnews|{ano}")
        meses = sorted(m for a, m in paths_por_mes if a == ano)
        listas = {m: rnd.sample(sorted(paths_por_mes[(ano, m)]), len(paths_por_mes[(ano, m)])) for m in meses}
        ordem = rnd.sample(meses, len(meses))
        acum, n_ano, parar = 0, 0, False
        rodada = 0
        while not parar and any(rodada < len(listas[m]) for m in ordem):
            for m in ordem:
                if rodada >= len(listas[m]):
                    continue
                p = listas[m][rodada]
                t = tamanho(p)
                heads += 1
                if t is None:
                    continue
                if n_ano and acum + t > orc_ano:
                    parar = True
                    break
                escolhidos.append({"path": p, "ano": ano, "mes": m, "bytes": t})
                acum += t
                n_ano += 1
            rodada += 1
    return escolhidos, {"heads": heads, "orcamento_por_ano": orc_ano}


def membros_gzip(fluxo: Any, bloco: int = 1 << 20) -> Iterator[tuple[int, int, bytes]]:
    """(posicao_comprimida, tamanho_comprimido, dados) de cada membro gzip de um fluxo (WARC.gz por registro)."""
    pos, usado_membro, saida, tam_saida = 0, 0, [], 0
    d = zlib.decompressobj(31)
    buf = b""
    while True:
        if not buf:
            buf = fluxo.read(bloco)
            if not buf:
                break
        antes = len(buf)
        out = d.decompress(buf)
        saida.append(out)
        tam_saida += len(out)
        if tam_saida > MAX_MEMBRO:
            raise ValueError("membro gzip grande demais (arquivo sem gzip por registro?)")
        if d.eof:
            usado = antes - len(d.unused_data)
            usado_membro += usado
            yield pos, usado_membro, b"".join(saida)
            pos += usado_membro
            buf = d.unused_data
            d, usado_membro, saida, tam_saida = zlib.decompressobj(31), 0, [], 0
        else:
            usado_membro += antes
            buf = b""
    if usado_membro:
        raise EOFError("fluxo terminou no meio de um membro gzip")


def ler_registro_warc(dados: bytes) -> tuple[dict, bytes] | None:
    i = dados.find(b"\r\n\r\n")
    if i < 0 or not dados.startswith(b"WARC/"):
        return None
    cab = {}
    for ln in dados[:i].decode("utf-8", errors="replace").split("\r\n")[1:]:
        if ":" in ln:
            k, v = ln.split(":", 1)
            cab[k.strip().lower()] = v.strip()
    try:
        n = int(cab.get("content-length", "0"))
    except ValueError:
        n = 0
    return cab, dados[i + 4: i + 4 + n]


def _desfazer_chunked(b: bytes) -> bytes:
    out, i = [], 0
    while i < len(b):
        j = b.find(b"\r\n", i)
        if j < 0:
            break
        try:
            n = int(b[i:j].split(b";")[0].strip() or b"0", 16)
        except ValueError:
            return b
        if n == 0:
            break
        out.append(b[j + 2: j + 2 + n])
        i = j + 2 + n + 2
    return b"".join(out)


def corpo_http(bloco: bytes) -> tuple[int, dict, bytes]:
    i = bloco.find(b"\r\n\r\n")
    if i < 0:
        return 0, {}, b""
    linhas = bloco[:i].decode("latin-1", errors="replace").split("\r\n")
    try:
        status = int(linhas[0].split()[1])
    except (IndexError, ValueError):
        status = 0
    cab = {}
    for ln in linhas[1:]:
        if ":" in ln:
            k, v = ln.split(":", 1)
            cab[k.strip().lower()] = v.strip()
    corpo = bloco[i + 4:]
    if "chunked" in cab.get("transfer-encoding", "").lower():
        corpo = _desfazer_chunked(corpo)
    if cab.get("content-encoding", "").lower() in ("gzip", "x-gzip"):
        with contextlib.suppress(OSError, EOFError, zlib.error):
            corpo = gzip.decompress(corpo)
    return status, cab, corpo


def decodificar_html(corpo: bytes, content_type: str) -> str:
    m = re.search(r"charset\s*=\s*[\"']?([A-Za-z0-9_\-]+)", content_type or "", re.I)
    cs = m.group(1) if m else None
    if not cs:
        mm = RE_CHARSET_META.search(corpo[:4096])
        cs = mm.group(1).decode("ascii", "ignore") if mm else "utf-8"
    try:
        return corpo.decode(cs, errors="replace")
    except LookupError:
        return corpo.decode("utf-8", errors="replace")


def texto_html(h: str) -> str:
    t = RE_COMENT.sub(" ", h)
    t = RE_SCRIPT.sub(" ", t)
    t = RE_TAG.sub(" ", t)
    return RE_ESPACO.sub(" ", htmllib.unescape(t)).strip()


def titulo_html(h: str) -> str:
    m = RE_TITLE.search(h)
    t = htmllib.unescape(RE_TAG.sub(" ", m.group(1))).strip() if m else ""
    if not t:
        m = RE_OG_TITLE.search(h)
        t = htmllib.unescape(m.group(1)).strip() if m else ""
    return RE_ESPACO.sub(" ", t)


def data_declarada(h: str) -> str:
    cabeca = h[:200000]
    for rx in RE_DATAS_DECL:
        m = rx.search(cabeca)
        if m:
            return m.group(1).strip()
    return ""


def grupo_lingua(host: str, corpo_inicio: bytes) -> str:
    m = RE_LANG.search(corpo_inicio.decode("ascii", "ignore"))
    lang = m.group(1).lower().replace("_", "-") if m else ""
    if host.endswith(".br") or lang == "pt-br":
        return "pt_br"
    if lang.startswith("pt") or host.endswith(".pt"):
        return "pt_outro"
    return ""


def processar_warc(fluxo: Any, path: str, casador: Casador) -> dict:
    r = {"path": path, "completo": 0, "erro": "", "n_membros": 0, "n_response_html": 0, "n_pt_br": 0, "n_pt_outro": 0,
         "por_dominio": {}, "por_ticker_titulo": Counter(), "por_ticker_corpo": Counter(), "por_ticker_nome": Counter(),
         "n_fii_termo": 0, "n_opiniao": 0, "n_com_data_declarada": 0, "ponteiros": []}
    dom: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0, 0])
    try:
        for pos, tam, dados in membros_gzip(fluxo):
            r["n_membros"] += 1
            reg = ler_registro_warc(dados)
            if reg is None:
                continue
            cab, bloco = reg
            if cab.get("warc-type") != "response":
                continue
            status, hcab, corpo = corpo_http(bloco)
            ct = hcab.get("content-type", "")
            if status != 200 or "html" not in ct.lower():
                continue
            r["n_response_html"] += 1
            uri = cab.get("warc-target-uri", "")
            host = host_de(uri)
            g = grupo_lingua(host, corpo[:5000])
            if g != "pt_br":
                if g == "pt_outro":
                    r["n_pt_outro"] += 1
                continue
            r["n_pt_br"] += 1
            h = decodificar_html(corpo, ct)
            titulo = titulo_html(h)
            texto = texto_html(h)
            tt, tc = casador.tickers(titulo), casador.tickers(texto)
            tn = casador.nomes_em(normalizar(titulo + " " + texto)) if casador.nomes else set()
            fii = casador.termo_fii(titulo) or casador.termo_fii(texto)
            opi = casador.opiniao_url(uri)
            decl = data_declarada(h)
            d = dom[host]
            d[0] += 1
            d[1] += int(fii)
            d[2] += int(bool(tt or tc))
            d[3] += int(opi)
            r["n_fii_termo"] += int(fii)
            r["n_opiniao"] += int(opi)
            r["n_com_data_declarada"] += int(bool(decl))
            for t in tt:
                r["por_ticker_titulo"][t] += 1
            for t in tc:
                r["por_ticker_corpo"][t] += 1
            for t in tn:
                r["por_ticker_nome"][t] += 1
            if tt or tc or tn:
                decl_utc, assumido = para_utc(decl)
                wd = cab.get("warc-date", "")
                r["ponteiros"].append({
                    "warc_path": path, "posicao": pos, "tamanho": tam, "warc_record_id": cab.get("warc-record-id", ""),
                    "warc_date": wd, "url": uri, "dominio": host, "payload_digest": cab.get("warc-payload-digest", ""),
                    "data_declarada_bruta": decl[:64], "data_declarada_utc": decl_utc, "fuso_assumido": int(assumido),
                    "tickers_titulo": ";".join(sorted(tt)), "tickers_corpo": ";".join(sorted(tc)),
                    "n_mencoes_corpo": sum(tc.values()), "tickers_nome": ";".join(sorted(tn)),
                    "fii_termo": int(fii), "opiniao_url": int(opi)})
        r["completo"] = 1
    except (EOFError, ValueError, zlib.error, OSError, socket.timeout, TimeoutError) as e:
        r["erro"] = f"{type(e).__name__}: {e}"
    r["por_dominio"] = {k: v for k, v in dom.items()}
    for k in ("por_ticker_titulo", "por_ticker_corpo", "por_ticker_nome"):
        r[k] = dict(r[k])
    return r


def executar_m2(http: Http, casador: Casador, a: argparse.Namespace, raiz: Path, ate: date, write: bool) -> dict:
    paths_por_mes: dict[tuple[int, int], list[str]] = {}
    falhas_lista = []
    for ano, mes in meses_ccnews(ate):
        url = f"{CCNEWS_BASE}crawl-data/CC-NEWS/{ano}/{mes:02d}/warc.paths.gz"
        r = http.pedir(url)
        if r is None or r.status != 200:
            falhas_lista.append(f"{ano}-{mes:02d}")
            continue
        paths = ler_paths_gz(r.ler())
        if paths:
            paths_por_mes[(ano, mes)] = paths
    if not paths_por_mes:
        return {"status": "falha", "motivo": "nenhuma lista warc.paths.gz disponivel", "meses_sem_lista": falhas_lista}
    total_por_ano = Counter()
    for (ano, _), lst in paths_por_mes.items():
        total_por_ano[ano] += len(lst)

    def tamanho(p: str) -> int | None:
        rr = http.pedir(CCNEWS_BASE + p, metodo="HEAD")
        if rr is None or rr.status != 200:
            return None
        try:
            return int(rr.cabecalhos.get("content-length", ""))
        except ValueError:
            return None

    orc = int(a.orcamento_gb * 1024 ** 3)
    amostra, info = amostrar_ccnews(paths_por_mes, tamanho, orc, a.semente)
    plano = {"meses_com_lista": len(paths_por_mes), "meses_sem_lista": falhas_lista,
             "total_arquivos_por_ano": dict(sorted(total_por_ano.items())), "arquivos_sorteados": len(amostra),
             "bytes_sorteados": sum(x["bytes"] for x in amostra), "orcamento_bytes": orc, **info,
             "sorteados_por_ano": dict(sorted(Counter(x["ano"] for x in amostra).items()))}
    if not write:
        return {"status": "previa", "plano": plano, "amostra": amostra}
    chave = sha256_bytes(json.dumps([a.semente, a.orcamento_gb, ate.isoformat(), len(casador.re_ticker.pattern),
                                     REVISAO_SCRIPT]).encode())[:12]
    parcial = raiz / "data/text_corpus/work" / f"cd07a_m2_{chave}"
    parcial.mkdir(parents=True, exist_ok=True)
    por_arquivo = []
    for i, it in enumerate(amostra, 1):
        cache = parcial / (hashlib.sha256(it["path"].encode()).hexdigest()[:20] + ".json")
        if cache.exists():
            res = json.loads(cache.read_text(encoding="utf-8"))
            if res.get("completo"):
                por_arquivo.append(dict(it, **res))
                continue
        rr = http.pedir(CCNEWS_BASE + it["path"], fluxo=True)
        if rr is None or rr.status != 200:
            por_arquivo.append(dict(it, completo=0, erro=f"download falhou (HTTP {getattr(rr, 'status', 0)})"))
            continue
        t0 = time.monotonic()
        res = processar_warc(rr.fluxo, it["path"], casador)
        rr.fechar()
        res["segundos"] = round(time.monotonic() - t0, 1)
        cache.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
        por_arquivo.append(dict(it, **res))
        print(f"  M2 {i}/{len(amostra)} {it['path'].rsplit('/', 1)[-1]}: PT-BR {res['n_pt_br']}, "
              f"ponteiros {len(res['ponteiros'])}, completo {res['completo']} ({res['segundos']} s)", flush=True)
    return {"status": "ok", "plano": plano, "por_arquivo": por_arquivo, "pasta_parcial": str(parcial.relative_to(raiz))}


# ----------------------------------------------------------------- M3 Wayback

def executar_m3(http: Http, a: argparse.Namespace, urls: list[str], dominios: list[str], write: bool) -> dict:
    plano = {"urls_candidatas": len(urls), "urls_max": a.wayback_max, "dominios_teste": dominios[:DOMINIOS_TESTE_WAYBACK]}
    if not write:
        return {"status": "previa", "plano": plano}
    rnd = random.Random(a.semente + DESLOC["M3"])
    amostra = sorted(rnd.sample(sorted(set(urls)), min(a.wayback_max, len(set(urls)))))
    linhas, seguidos_429, interrompido = [], 0, ""
    for u in amostra:
        q = urllib.parse.urlencode({"url": u, "output": "json", "limit": "1", "fl": "timestamp,original,statuscode"})
        r = http.pedir(f"{WAYBACK_CDX}?{q}")
        st = r.status if r is not None else 0
        ts = ""
        if r is not None and st == 200:
            with contextlib.suppress(ValueError):
                js = json.loads(r.ler().decode("utf-8", errors="replace") or "[]")
                if len(js) > 1 and js[1]:
                    ts = str(js[1][0])
        linhas.append({"tipo": "url", "alvo": u, "status_http": st, "primeira_captura": ts,
                       "primeira_captura_utc": ts14_para_utc(ts) if ts else ""})
        seguidos_429 = seguidos_429 + 1 if st == 429 else 0
        if seguidos_429 >= MAX_429_SEGUIDOS:
            interrompido = f"{MAX_429_SEGUIDOS} respostas 429 seguidas"
            break
    for d in dominios[:DOMINIOS_TESTE_WAYBACK]:
        if interrompido:
            break
        q = urllib.parse.urlencode({"url": d, "matchType": "domain", "output": "json", "limit": "1"})
        r = http.pedir(f"{WAYBACK_CDX}?{q}")
        st = r.status if r is not None else 0
        n = 0
        if r is not None and st == 200:
            with contextlib.suppress(ValueError):
                n = max(0, len(json.loads(r.ler().decode("utf-8", errors="replace") or "[]")) - 1)
        linhas.append({"tipo": "dominio", "alvo": d, "status_http": st, "primeira_captura": "", "primeira_captura_utc": "",
                       "linhas_devolvidas": n})
    return {"status": "ok" if not interrompido else "parcial", "plano": plano, "linhas": linhas, "interrompido": interrompido}


# ----------------------------------------------------------------- M4 CVM

def analisar_pagina_cvm(h: str, casador: Casador) -> tuple[list[dict], bool, str]:
    texto_pag = RE_ESPACO.sub(" ", htmllib.unescape(RE_TAG.sub(" ", h)))
    lic = RE_LICENCA_CVM.search(texto_pag)
    lic_sha = sha256_bytes(lic.group(0).encode("utf-8")) if lic else ""
    links = []
    for m in RE_CVM_LINK.finditer(h):
        href = m.group(1)
        if not href.startswith("http"):
            href = "https://www.gov.br" + href
        if href.rstrip("/").endswith("/assuntos/noticias") or "@@" in href or "b_start" in href:
            continue
        titulo = RE_ESPACO.sub(" ", htmllib.unescape(RE_TAG.sub(" ", m.group(2)))).strip()
        links.append((m.start(), m.end(), href, titulo))
    melhores: dict[str, tuple] = {}
    for item in links:
        atual = melhores.get(item[2])
        if atual is None or len(item[3]) > len(atual[3]):
            melhores[item[2]] = item
    itens_ord = sorted((v for v in melhores.values() if len(v[3]) >= 10), key=lambda x: x[0])
    itens = []
    for k, (ini, fim, href, titulo) in enumerate(itens_ord):
        prox = itens_ord[k + 1][0] if k + 1 < len(itens_ord) else min(len(h), fim + 3000)
        fim_art = h.find("</article>", fim)
        if fim_art != -1:
            prox = min(prox, fim_art)
        trecho = RE_ESPACO.sub(" ", htmllib.unescape(RE_TAG.sub(" ", h[fim:prox]))).strip()
        md = RE_DATA_BR.search(trecho[:600])
        if not md:
            antes = RE_ESPACO.sub(" ", htmllib.unescape(RE_TAG.sub(" ", h[max(0, ini - 800):ini])))
            todas = list(RE_DATA_BR.finditer(antes))
            md = todas[-1] if todas else None
        data_iso = f"{md.group(3)}-{md.group(2)}-{md.group(1)}" if md else ""
        resumo = RE_DATA_BR.sub(" ", trecho)[:600].strip(" -–|")
        alvo = titulo + " " + resumo
        tk = casador.tickers(alvo)
        itens.append({"data": data_iso, "titulo": titulo[:300], "resumo": RE_ESPACO.sub(" ", resumo)[:600], "url": href,
                      "fii_termo": int(casador.termo_fii(alvo)), "tickers": ";".join(sorted(tk))})
    return itens, bool(lic), lic_sha


def executar_m4(http: Http, casador: Casador, a: argparse.Namespace, write: bool) -> dict:
    paginas = 1 if not write else a.cvm_max_paginas
    vistos, itens, paginas_info = set(), [], []
    for k in range(paginas):
        url = CVM_LISTA if k == 0 else f"{CVM_LISTA}?b_start:int={30 * k}"
        st, h = http.texto(url)
        if st != 200:
            paginas_info.append({"pagina": k + 1, "url": url, "status_http": st, "itens": 0, "licenca_ok": 0, "licenca_sha256": ""})
            break
        lst, lic_ok, lic_sha = analisar_pagina_cvm(h, casador)
        novos = [x for x in lst if x["url"] not in vistos]
        for x in novos:
            vistos.add(x["url"])
            itens.append(dict(x, pagina=k + 1, licenca_ok_pagina=int(lic_ok)))
        paginas_info.append({"pagina": k + 1, "url": url, "status_http": st, "itens": len(novos), "licenca_ok": int(lic_ok),
                             "licenca_sha256": lic_sha})
        if not novos:
            break
    return {"status": "ok" if write else "previa", "itens": itens, "paginas": paginas_info,
            "plano": {"itens_primeira_pagina": paginas_info[0]["itens"] if paginas_info else 0,
                      "licenca_primeira_pagina": paginas_info[0]["licenca_ok"] if paginas_info else 0,
                      "max_paginas": a.cvm_max_paginas}}


# ----------------------------------------------------------------- M5 datasets

def _tags(js: dict, prefixo: str) -> str:
    return ";".join(sorted(t.split(":", 1)[1] for t in js.get("tags", []) or [] if isinstance(t, str) and t.startswith(prefixo)))


def contar_registros_dataset(registros: Iterable[dict], casador: Casador) -> dict:
    por_ano_fonte: dict[tuple[str, str], Counter] = defaultdict(Counter)
    por_ticker: Counter = Counter()
    for reg in registros:
        titulo = str(reg.get("title") or "")
        desc = " ".join(str(reg.get(k) or "") for k in ("description", "lead"))
        ano = str(reg.get("published_at") or "")[:4]
        fonte = str(reg.get("source") or "")
        c = por_ano_fonte[(ano, fonte)]
        c["n"] += 1
        tt, td = casador.tickers(titulo), casador.tickers(desc)
        c["n_ticker_titulo"] += int(bool(tt))
        c["n_ticker_descricao"] += int(bool(td))
        c["n_fii_termo"] += int(casador.termo_fii(titulo + " " + desc))
        c["n_opiniao_url"] += int(casador.opiniao_url(str(reg.get("url") or "")))
        for t in set(tt) | set(td):
            por_ticker[(t, ano)] += 1
    return {"por_ano_fonte": por_ano_fonte, "por_ticker_ano": por_ticker}


def _registros_de_arquivo(p: Path) -> Iterator[dict]:
    nome = p.name.lower()
    if nome.endswith(".parquet"):
        for reg in pd.read_parquet(p).to_dict("records"):
            yield reg
        return
    abrir = gzip.open if nome.endswith(".gz") else open
    with abrir(p, "rt", encoding="utf-8", errors="replace") as f:
        if ".csv" in nome:
            yield from csv.DictReader(f)
            return
        conteudo = f.read()
    s = conteudo.lstrip()
    if s.startswith("["):
        for reg in json.loads(s):
            if isinstance(reg, dict):
                yield reg
        return
    for ln in conteudo.splitlines():
        ln = ln.strip()
        if ln:
            with contextlib.suppress(ValueError):
                reg = json.loads(ln)
                if isinstance(reg, dict):
                    yield reg


def executar_m5(http: Http, casador: Casador, a: argparse.Namespace, raiz: Path, write: bool) -> dict:
    inventario: dict[str, dict] = {}
    for q in HF_BUSCAS:
        url = f"{HF_API}?{urllib.parse.urlencode({'search': q, 'limit': '100', 'full': 'true'})}"
        st, txt = http.texto(url)
        if st != 200:
            continue
        with contextlib.suppress(ValueError):
            for js in json.loads(txt):
                if not isinstance(js, dict) or "id" not in js:
                    continue
                reg = inventario.setdefault(js["id"], {
                    "id": js["id"], "licenca_declarada": _tags(js, "license:"), "idiomas": _tags(js, "language:"),
                    "gated": str(js.get("gated", "")), "privado": str(js.get("private", "")),
                    "downloads": js.get("downloads", ""), "ultima_modificacao": js.get("lastModified", ""),
                    "buscas": set(), "texto_completo": "a conferir manualmente"})
                reg["buscas"].add(q)
    linhas_inv = []
    for reg in sorted(inventario.values(), key=lambda r: r["id"]):
        linhas_inv.append(dict(reg, buscas=";".join(sorted(reg["buscas"]))))
    st, txt = http.texto(f"{HF_API}/{HF_ALVO}?blobs=true")
    alvo: dict[str, Any] = {"id": HF_ALVO, "status_http": st, "arquivos": []}
    arquivos = []
    if st == 200:
        with contextlib.suppress(ValueError):
            js = json.loads(txt)
            alvo["gated"] = str(js.get("gated", ""))
            alvo["licenca_declarada"] = _tags(js, "license:")
            for s in js.get("siblings", []) or []:
                nome = s.get("rfilename", "")
                if re.search(r"\.(jsonl|json|parquet|csv)(\.gz)?$", nome, re.I) and not nome.lower().startswith("."):
                    arquivos.append({"arquivo": nome, "bytes": s.get("size", "")})
    alvo["arquivos"] = arquivos
    plano = {"datasets_inventariados": len(linhas_inv), "alvo": HF_ALVO, "alvo_status": st,
             "alvo_arquivos": arquivos, "alvo_gated": alvo.get("gated", "")}
    if not write:
        return {"status": "previa", "plano": plano, "inventario": linhas_inv}
    contagem = {"por_ano_fonte": defaultdict(Counter), "por_ticker_ano": Counter()}
    baixados, total = [], 0
    if st == 200 and alvo.get("gated", "False") in ("False", "false", ""):
        pasta = raiz / a.raw_dir / "datasets" / HF_ALVO.replace("/", "__")
        for arq in arquivos:
            destino = pasta / arq["arquivo"]
            if not destino.exists():
                url = HF_RESOLVE.format(id=HF_ALVO, arq=urllib.parse.quote(arq["arquivo"]))
                r = http.pedir(url)
                if r is None or r.status != 200:
                    baixados.append({"arquivo": arq["arquivo"], "ok": 0, "erro": f"HTTP {getattr(r, 'status', 0)}"})
                    continue
                dados = r.ler()
                total += len(dados)
                if total > HF_LIMITE_BYTES:
                    baixados.append({"arquivo": arq["arquivo"], "ok": 0, "erro": "limite de bytes do M5 excedido"})
                    break
                destino.parent.mkdir(parents=True, exist_ok=True)
                tmp = destino.with_name(destino.name + ".parcial")
                tmp.write_bytes(dados)
                os.replace(tmp, destino)
            try:
                c = contar_registros_dataset(_registros_de_arquivo(destino), casador)
            except Exception as e:  # formato inesperado: registra e segue
                baixados.append({"arquivo": arq["arquivo"], "ok": 0, "erro": f"leitura: {type(e).__name__}: {e}"})
                continue
            for k, v in c["por_ano_fonte"].items():
                contagem["por_ano_fonte"][k].update(v)
            contagem["por_ticker_ano"].update(c["por_ticker_ano"])
            baixados.append({"arquivo": arq["arquivo"], "ok": 1, "erro": "", "sha256": sha256_arquivo(destino),
                             "caminho": str(destino.relative_to(raiz))})
    else:
        alvo["nao_baixado"] = "dataset indisponivel ou com acesso restrito"
    return {"status": "ok", "plano": plano, "inventario": linhas_inv, "alvo": alvo, "baixados": baixados,
            "contagem": contagem}


# ----------------------------------------------------------------- estimativas

def bootstrap_total(valores: list[float], n_total: int, rnd: random.Random, b: int = BOOTSTRAP_B) -> tuple:
    n = len(valores)
    if n == 0:
        return None, None, None
    est = n_total * sum(valores) / n
    if n < 2:
        return est, None, None
    medias = []
    for _ in range(b):
        s = [valores[rnd.randrange(n)] for _ in range(n)]
        medias.append(n_total * sum(s) / n)
    return est, quantil(medias, 0.025), quantil(medias, 0.975)


def montar_estimativas(m1: dict | None, m2: dict | None, semente: int) -> tuple[list[dict], list[dict]]:
    """Agregados por ano (com IC) e por ticker-ano (estimativa pontual)."""
    rnd = random.Random(semente + DESLOC["bootstrap"])
    agregados, por_ticker = [], []
    fontes = []
    if m1 and m1.get("status") == "ok":
        ok = [x for x in m1["por_arquivo"] if x.get("ok")]
        fontes.append(("gdelt_url", ok, "por_ticker_url", m1["plano"]["total_arquivos_por_ano"]))
        fontes.append(("gdelt_titulo", ok, "por_ticker_titulo", m1["plano"]["total_arquivos_por_ano"]))
    if m2 and m2.get("status") == "ok":
        ok = [x for x in m2["por_arquivo"] if x.get("completo")]
        tot = m2["plano"]["total_arquivos_por_ano"]
        fontes.append(("ccnews_titulo", ok, "por_ticker_titulo", tot))
        fontes.append(("ccnews_corpo", ok, "por_ticker_corpo", tot))
        fontes.append(("ccnews_nome", ok, "por_ticker_nome", tot))
    for fonte, arquivos, campo, totais in fontes:
        por_ano: dict[int, list[dict]] = defaultdict(list)
        for x in arquivos:
            por_ano[int(x["ano"])].append(x)
        for ano in sorted(por_ano):
            lst = por_ano[ano]
            n_tot = int(totais.get(ano, totais.get(str(ano), 0)) or 0)
            vals = [float(sum((x.get(campo) or {}).values())) for x in lst]
            est, ic_i, ic_s = bootstrap_total(vals, n_tot, rnd)
            agregados.append({"fonte": fonte, "ano": ano, "arquivos_amostra": len(lst), "arquivos_total": n_tot,
                              "mencoes_amostra": int(sum(vals)), "estimativa_total": round(est, 1) if est is not None else "",
                              "ic95_inf": round(ic_i, 1) if ic_i is not None else "",
                              "ic95_sup": round(ic_s, 1) if ic_s is not None else ""})
            soma = Counter()
            for x in lst:
                soma.update(x.get(campo) or {})
            for t, n in sorted(soma.items()):
                por_ticker.append({"fonte": fonte, "ticker": t, "ano": ano, "mencoes_amostra": n,
                                   "arquivos_amostra": len(lst), "arquivos_total": n_tot,
                                   "estimativa_total": round(n_tot * n / len(lst), 1) if lst else ""})
    return agregados, por_ticker


def vn1_preliminar(por_ticker: list[dict], n_fiis: int, ate: date) -> list[dict]:
    """Aproximacao de Poisson: P(semana-FII com >= 1 mencao) = 1 - exp(-lambda), lambda = estimativa anual / semanas."""
    out = []
    fontes = sorted({r["fonte"] for r in por_ticker})
    for fonte in fontes:
        soma_p, semanas_tot = 0.0, 0
        for ano in range(ANOS_VN1[0], ANOS_VN1[1] + 1):
            if date(ano, 1, 1) > ate:
                continue
            fim = min(date(ano, 12, 31), ate)
            semanas = max(1, ((fim - date(ano, 1, 1)).days + 1) // 7)
            est = {r["ticker"]: float(r["estimativa_total"] or 0) for r in por_ticker if r["fonte"] == fonte and r["ano"] == ano}
            soma_p += sum((1 - math.exp(-v / semanas)) * semanas for v in est.values())
            semanas_tot += semanas * n_fiis
        out.append({"fonte": fonte, "fracao_semanas_fii_com_mencao": round(soma_p / semanas_tot, 4) if semanas_tot else "",
                    "anos": f"{ANOS_VN1[0]}-{min(ANOS_VN1[1], ate.year)}", "n_fiis": n_fiis,
                    "nota": "aproximacao de Poisson sobre estimativas da amostra; mencoes sem remover duplicatas nem "
                            "conferir vinculo; denominador = todos os FIIs x todas as semanas"})
    return out


def vn3_previa(ponteiros: list[dict], wayback: list[dict]) -> dict:
    deltas, n_decl = [], 0
    for p in ponteiros:
        if p.get("data_declarada_utc"):
            n_decl += 1
            d = horas_entre(p["warc_date"].replace("Z", "+00:00"), p["data_declarada_utc"])
            if d is not None:
                deltas.append(d)
    wb = {x["alvo"]: x.get("primeira_captura_utc", "") for x in wayback if x.get("tipo") == "url" and x.get("primeira_captura_utc")}
    comp = []
    for p in ponteiros:
        if p["url"] in wb:
            d = horas_entre(wb[p["url"]], p["warc_date"].replace("Z", "+00:00"))
            if d is not None:
                comp.append(d)
    return {"ponteiros": len(ponteiros), "com_data_declarada": n_decl,
            "captura_menos_declarada_horas": {"n": len(deltas), "mediana": quantil(deltas, 0.5), "p10": quantil(deltas, 0.1),
                                              "p90": quantil(deltas, 0.9),
                                              "frac_negativa_data_incoerente": round(sum(d < 0 for d in deltas) / len(deltas), 4) if deltas else None,
                                              "frac_maior_7_dias_captura_tardia": round(sum(d > 168 for d in deltas) / len(deltas), 4) if deltas else None},
            "wayback_menos_warc_horas": {"n": len(comp), "mediana": quantil(comp, 0.5),
                                         "frac_wayback_antes": round(sum(d < 0 for d in comp) / len(comp), 4) if comp else None}}


# ----------------------------------------------------------------- execucao

CAMPOS_AGREG = ["fonte", "ano", "arquivos_amostra", "arquivos_total", "mencoes_amostra", "estimativa_total", "ic95_inf", "ic95_sup"]
CAMPOS_TICKER = ["fonte", "ticker", "ano", "mencoes_amostra", "arquivos_amostra", "arquivos_total", "estimativa_total"]
CAMPOS_DOM = ["fonte", "dominio", "ano", "artigos_amostra", "com_termo_fii", "com_ticker", "com_opiniao_url", "situacao_licenca",
              "fonte_situacao"]
CAMPOS_PONT = ["warc_path", "posicao", "tamanho", "warc_record_id", "warc_date", "url", "dominio", "payload_digest",
               "data_declarada_bruta", "data_declarada_utc", "fuso_assumido", "tickers_titulo", "tickers_corpo",
               "n_mencoes_corpo", "tickers_nome", "fii_termo", "opiniao_url"]
CAMPOS_GDELT = ["data_lote", "data_lote_utc", "ano", "dominio", "url", "titulo_gdelt", "tickers_url", "tickers_titulo",
                "fii_termo_url", "fii_termo_titulo", "opiniao_url", "tom_v15", "arquivo_gdelt"]
CAMPOS_WB = ["tipo", "alvo", "status_http", "primeira_captura", "primeira_captura_utc", "linhas_devolvidas"]
CAMPOS_CVM = ["data", "titulo", "resumo", "url", "fii_termo", "tickers", "pagina", "licenca_ok_pagina"]
CAMPOS_INV = ["id", "licenca_declarada", "idiomas", "gated", "privado", "downloads", "ultima_modificacao", "buscas", "texto_completo"]
CAMPOS_DS = ["dataset", "ano", "fonte", "n", "n_ticker_titulo", "n_ticker_descricao", "n_fii_termo", "n_opiniao_url"]
CAMPOS_ARQ = ["modulo", "arquivo", "ano", "semana_ou_mes", "bytes", "ok", "erro", "n_pt", "n_achados_ou_ponteiros", "segundos"]


def parametros(a: argparse.Namespace, ate: date) -> dict:
    return {"modulos": a.modulos, "ate": ate.isoformat(), "semente": a.semente, "deslocamentos_semente": DESLOC,
            "orcamento_gb_ccnews": a.orcamento_gb, "gdelt_por_semana": a.gdelt_por_semana, "wayback_max": a.wayback_max,
            "cvm_max_paginas": a.cvm_max_paginas, "pausa_s": PAUSA_S, "tentativas": TENTATIVAS, "timeout_s": TIMEOUT_S,
            "user_agent": UA, "gdelt_lista": GDELT_LISTA, "ccnews_base": CCNEWS_BASE, "wayback_cdx": WAYBACK_CDX,
            "cvm_lista": CVM_LISTA, "hf_api": HF_API, "hf_alvo": HF_ALVO, "hf_buscas": list(HF_BUSCAS),
            "regex": {"fii_texto": RE_FII_TEXTO.pattern, "fii_sigla": RE_FII_SIGLA.pattern, "fii_url": RE_FII_URL.pattern,
                      "opiniao_url": RE_OPINIAO_URL.pattern, "ticker_forma": RE_TICKER_FORMA.pattern},
            "lingua": "pt_br = dominio .br ou <html lang=pt-BR>; pt_outro registrado a parte",
            "estimativa": "total do ano = arquivos do ano x media por arquivo da amostra; IC 95% bootstrap de arquivos "
                          f"(B={BOOTSTRAP_B}) nos agregados",
            "decisoes": {"D1": "aprovada 15/11/2026", "D2": "aprovada pelo usuario 15/11/2026 (uso interno; pacote publico sem texto)",
                         "D5": "noticias e opinioes juntas na sondagem, separadas na medida",
                         "E1": "20 GB", "E2": "1 arquivo GDELT por semana", "E3": "346 FIIs", "E4": "guardar zips do GDELT",
                         "E5": "BigQuery fora"}}


def executar(a: argparse.Namespace, http: Http | None = None) -> int:
    raiz = a.root.resolve()
    http = http or Http()
    ate = date.fromisoformat(a.ate) if a.ate else datetime.now(timezone.utc).date()
    mods = [m.strip().upper() for m in a.modulos.split(",") if m.strip()]
    for m in mods:
        if m not in MODULOS:
            raise SystemExit(f"Modulo desconhecido: {m}")
    a.output_dir = a.output_dir or SAIDA_PADRAO
    if a.write and (raiz / a.output_dir).exists():
        raise SystemExit(f"Saida existente, sem sobrescrita: {raiz / a.output_dir}")
    cd01 = ler_cd01(raiz, a.cd01)
    casador = Casador(cd01["tickers"], cd01["nomes"])
    print(f"CD01: {len(cd01['tickers'])} tickers (coluna {cd01['colunas']['cadastro_ticker']}); {len(cd01['nomes'])} nomes "
          f"para busca (menor confianca); {cd01['nomes_ambiguos_excluidos']} nomes ambiguos excluidos", flush=True)
    t_ini = time.monotonic()
    res: dict[str, Any] = {}
    if "M1" in mods:
        print("M1 GDELT ...", flush=True)
        res["M1"] = executar_m1(http, casador, a, raiz, ate, a.write)
    if "M2" in mods:
        print("M2 CC-NEWS ...", flush=True)
        res["M2"] = executar_m2(http, casador, a, raiz, ate, a.write)
    ponteiros = [p for x in (res.get("M2", {}).get("por_arquivo") or []) for p in x.get("ponteiros", [])]
    achados_gdelt = res.get("M1", {}).get("achados") or []
    if "M3" in mods:
        print("M3 Wayback ...", flush=True)
        urls = [p["url"] for p in ponteiros if p.get("tickers_titulo") or p.get("tickers_corpo")] + \
               [g["url"] for g in achados_gdelt if g.get("tickers_url") or g.get("tickers_titulo")]
        dom_cont = Counter([p["dominio"] for p in ponteiros] + [g["dominio"] for g in achados_gdelt])
        dominios = [d for d, _ in dom_cont.most_common()]
        if a.write and not ("M1" in mods or "M2" in mods):
            res["M3"] = {"status": "pulado", "motivo": "M3 depende de M1 ou M2 na mesma execucao"}
        else:
            res["M3"] = executar_m3(http, a, urls, dominios, a.write)
    if "M4" in mods:
        print("M4 CVM ...", flush=True)
        res["M4"] = executar_m4(http, casador, a, a.write)
    if "M5" in mods:
        print("M5 datasets ...", flush=True)
        res["M5"] = executar_m5(http, casador, a, raiz, a.write)
    if not a.write:
        imprimir_previa(res, a)
        return 0
    return publicar_resultados(raiz, a, ate, cd01, res, http, ponteiros, achados_gdelt, time.monotonic() - t_ini)


def imprimir_previa(res: dict, a: argparse.Namespace) -> None:
    print("\n=== PREVIA (nada de conteudo foi baixado; nada gravado) ===")
    total, vazao = 0, None
    if "M1" in res:
        p = res["M1"].get("plano", {})
        if p:
            total += p["bytes_sorteados"]
            vazao = p.get("vazao_estimada_bps")
            print(f"M1 GDELT: lista com {p['arquivos_na_lista']} arquivos ({gb(p['lista_bytes'])}); {p['semanas']} semanas; "
                  f"{p['arquivos_sorteados']} arquivos sorteados = {gb(p['bytes_sorteados'])}")
        else:
            print(f"M1 GDELT: {res['M1']}")
    if "M2" in res:
        p = res["M2"].get("plano", {})
        if p:
            total += p["bytes_sorteados"]
            print(f"M2 CC-NEWS: {p['meses_com_lista']} meses com lista; sorteados {p['arquivos_sorteados']} arquivos = "
                  f"{gb(p['bytes_sorteados'])} (orcamento {gb(p['orcamento_bytes'])}; {p['heads']} pedidos HEAD)")
            print(f"   por ano: {p['sorteados_por_ano']}")
            print(f"   total de arquivos por ano no CC-NEWS: {p['total_arquivos_por_ano']}")
            if p.get("meses_sem_lista"):
                print(f"   meses sem lista: {p['meses_sem_lista']}")
        else:
            print(f"M2 CC-NEWS: {res['M2']}")
    if "M3" in res:
        print(f"M3 Wayback: ate {a.wayback_max} URLs exatas + {DOMINIOS_TESTE_WAYBACK} consultas por dominio (definidas na execucao)")
    if "M4" in res:
        p = res["M4"]["plano"]
        print(f"M4 CVM: primeira pagina com {p['itens_primeira_pagina']} itens; licenca CC BY-ND encontrada: "
              f"{'sim' if p['licenca_primeira_pagina'] else 'NAO'}; ate {p['max_paginas']} paginas")
    if "M5" in res:
        p = res["M5"]["plano"]
        tam = sum(int(x.get("bytes") or 0) for x in p["alvo_arquivos"])
        total += tam
        print(f"M5 datasets: {p['datasets_inventariados']} datasets no inventario; alvo {p['alvo']} (HTTP {p['alvo_status']}, "
              f"gated {p['alvo_gated'] or '?'}): {len(p['alvo_arquivos'])} arquivos = {gb(tam)}")
    print(f"\nDownload estimado com --write: {gb(total)}", end="")
    if vazao and vazao > 0:
        print(f"; tempo de download estimado pela vazao da lista do GDELT: {total / vazao / 3600:.1f} h", end="")
    print("\n(o tempo de leitura dos WARC soma-se ao download)")


def publicar_resultados(raiz: Path, a: argparse.Namespace, ate: date, cd01: dict, res: dict, http: Http,
                        ponteiros: list[dict], achados_gdelt: list[dict], segundos: float) -> int:
    agregados, por_ticker = montar_estimativas(res.get("M1"), res.get("M2"), a.semente)
    dominios = []
    if res.get("M1", {}).get("status") == "ok":
        com_t = Counter((g["dominio"], g["ano"]) for g in achados_gdelt if g.get("tickers_url") or g.get("tickers_titulo"))
        com_f = Counter((g["dominio"], g["ano"]) for g in achados_gdelt if g.get("fii_termo_url") or g.get("fii_termo_titulo"))
        com_o = Counter((g["dominio"], g["ano"]) for g in achados_gdelt if g.get("opiniao_url"))
        for (d, ano), n in sorted(res["M1"]["por_dominio_ano"].items()):
            s, fs = situacao_licenca(d)
            dominios.append({"fonte": "gdelt", "dominio": d, "ano": ano, "artigos_amostra": n, "com_termo_fii": com_f[(d, ano)],
                             "com_ticker": com_t[(d, ano)], "com_opiniao_url": com_o[(d, ano)], "situacao_licenca": s,
                             "fonte_situacao": fs})
    arquivos_lin = []
    if res.get("M2", {}).get("status") == "ok":
        agg: dict[tuple, list[int]] = defaultdict(lambda: [0, 0, 0, 0])
        for x in res["M2"]["por_arquivo"]:
            for d, v in (x.get("por_dominio") or {}).items():
                acc = agg[(d, int(x["ano"]))]
                for i in range(4):
                    acc[i] += v[i]
            arquivos_lin.append({"modulo": "M2", "arquivo": x["path"], "ano": x["ano"], "semana_ou_mes": x["mes"],
                                 "bytes": x["bytes"], "ok": x.get("completo", 0), "erro": x.get("erro", ""),
                                 "n_pt": x.get("n_pt_br", ""), "n_achados_ou_ponteiros": len(x.get("ponteiros", [])),
                                 "segundos": x.get("segundos", "")})
        for (d, ano), v in sorted(agg.items()):
            s, fs = situacao_licenca(d)
            dominios.append({"fonte": "ccnews", "dominio": d, "ano": ano, "artigos_amostra": v[0], "com_termo_fii": v[1],
                             "com_ticker": v[2], "com_opiniao_url": v[3], "situacao_licenca": s, "fonte_situacao": fs})
    if res.get("M1", {}).get("status") == "ok":
        for x in res["M1"]["por_arquivo"]:
            arquivos_lin.append({"modulo": "M1", "arquivo": x["nome"], "ano": x["ano"], "semana_ou_mes": x["semana"],
                                 "bytes": x["tamanho"], "ok": x.get("ok", 0), "erro": x.get("erro", ""), "n_pt": x.get("n_pt", ""),
                                 "n_achados_ou_ponteiros": x.get("n_achados", ""), "segundos": ""})
    wb = res.get("M3", {}).get("linhas", []) or []
    cvm = res.get("M4", {}).get("itens", []) or []
    inv = res.get("M5", {}).get("inventario", []) or []
    ds_lin = []
    if res.get("M5", {}).get("status") == "ok":
        for (ano, fonte), c in sorted(res["M5"]["contagem"]["por_ano_fonte"].items()):
            ds_lin.append({"dataset": HF_ALVO, "ano": ano, "fonte": fonte, **dict(c)})
        for (t, ano), n in sorted(res["M5"]["contagem"]["por_ticker_ano"].items()):
            por_ticker.append({"fonte": "dataset_" + HF_ALVO, "ticker": t, "ano": ano, "mencoes_amostra": n,
                               "arquivos_amostra": "", "arquivos_total": "", "estimativa_total": n})
    if cvm:
        cvm_t = Counter()
        for it in cvm:
            for t in filter(None, it["tickers"].split(";")):
                cvm_t[(t, it["data"][:4])] += 1
        for (t, ano), n in sorted(cvm_t.items()):
            por_ticker.append({"fonte": "cvm", "ticker": t, "ano": ano, "mencoes_amostra": n, "arquivos_amostra": "",
                               "arquivos_total": "", "estimativa_total": n})
    n_fiis = len(cd01["tickers"])
    vn1 = vn1_preliminar([r for r in por_ticker if isinstance(r["ano"], int)], n_fiis, ate)
    vn3 = vn3_previa(ponteiros, wb)
    arquivos = {
        "cd07a_estimativas_ano_fonte.csv": csv_bytes(agregados, CAMPOS_AGREG),
        "cd07a_contagens_ticker_ano_fonte.csv": csv_bytes(por_ticker, CAMPOS_TICKER),
        "cd07a_dominios_pt.csv": csv_bytes(dominios, CAMPOS_DOM),
        "cd07a_ponteiros_ccnews.csv": csv_bytes(ponteiros, CAMPOS_PONT),
        "cd07a_urls_gdelt.csv": csv_bytes(achados_gdelt, CAMPOS_GDELT),
        "cd07a_wayback.csv": csv_bytes(wb, CAMPOS_WB),
        "cd07a_cvm_noticias.csv": csv_bytes(cvm, CAMPOS_CVM),
        "cd07a_datasets_inventario.csv": csv_bytes(inv, CAMPOS_INV),
        "cd07a_datasets_contagens.csv": csv_bytes(ds_lin, CAMPOS_DS),
        "cd07a_arquivos_amostrados.csv": csv_bytes(arquivos_lin, CAMPOS_ARQ),
    }
    resumo = texto_resumo(res, agregados, vn1, vn3, cd01, n_fiis, ate)
    arquivos["cd07a_resumo.txt"] = resumo.encode("utf-8")
    status = {m: {k: v for k, v in r.items() if k in ("status", "motivo", "interrompido", "plano", "lista_guardada",
                                                       "lista_guardada_sha256", "pasta_parcial", "paginas", "alvo", "baixados")}
              for m, r in res.items()}
    manifesto = {"script": "cd07a_sondar_noticias.py", "script_sha256": sha256_arquivo(Path(__file__)),
                 "versao_metodologica": VERSAO, "revisao_script": REVISAO_SCRIPT, "run_utc": agora_utc(),
                 "segundos": round(segundos, 1), "python": platform.python_version(), "pandas": versao_pacote("pandas"),
                 "parametros": parametros(a, ate), "entradas": {"cd01": cd01["sha256"], "cd01_colunas": cd01["colunas"],
                 "n_tickers": n_fiis, "n_nomes_busca": len(cd01["nomes"])}, "modulos": status, "http": http.resumo(),
                 "vn1_preliminar": vn1, "vn3_previa": vn3,
                 "limites": ["estimativas por amostra; FIIs pequenos podem ter zero mencoes na amostra",
                             "mencao nao e noticia sobre o fundo: ticker em menu ou 'mais lidas' infla o corpo",
                             "nomes de FII sao contagem de menor confianca (CD01: nomes observados nao habilitam vinculo)",
                             "nenhum texto de noticia foi guardado; ponteiros permitem a coleta futura"]}
    destino = publicar(raiz, a.output_dir, arquivos, manifesto, "cd07a_manifesto.json")
    print("\n" + resumo)
    print(f"Publicado em {destino}")
    return 0


def texto_resumo(res: dict, agregados: list[dict], vn1: list[dict], vn3: dict, cd01: dict, n_fiis: int, ate: date) -> str:
    L = [f"CD07a {REVISAO_SCRIPT} - sondagem de noticias e opinioes (ate {ate.isoformat()})",
         f"FIIs: {n_fiis} tickers; {len(cd01['nomes'])} nomes para busca (menor confianca)", ""]
    for m in MODULOS:
        if m in res:
            r = res[m]
            L.append(f"{m}: {r.get('status')}" + (f" ({r.get('motivo') or r.get('interrompido')})" if r.get("motivo") or r.get("interrompido") else ""))
    L.append("")
    L.append("Estimativas por ano (mencoes a tickers dos FIIs; total = arquivos do ano x media da amostra; IC 95% bootstrap):")
    for r in agregados:
        L.append(f"  {r['fonte']:14s} {r['ano']}: amostra {r['mencoes_amostra']} em {r['arquivos_amostra']}/{r['arquivos_total']} "
                 f"arquivos -> estimativa {r['estimativa_total']} (IC {r['ic95_inf']}-{r['ic95_sup']})")
    L.append("")
    L.append("V-N1 preliminar (criterio da CD07: >= 25% das semanas-FII com noticia nova -> sinal por fundo):")
    for r in vn1:
        L.append(f"  {r['fonte']:14s}: {r['fracao_semanas_fii_com_mencao']}  ({r['anos']}; {r['nota']})")
    L.append("")
    c = vn3["captura_menos_declarada_horas"]
    L.append(f"Previa da V-N3: {vn3['ponteiros']} ponteiros, {vn3['com_data_declarada']} com data declarada; captura - declarada "
             f"(h): mediana {c['mediana']}, p10 {c['p10']}, p90 {c['p90']}; data incoerente {c['frac_negativa_data_incoerente']}; "
             f"captura tardia (> 7 dias) {c['frac_maior_7_dias_captura_tardia']}")
    w = vn3["wayback_menos_warc_horas"]
    L.append(f"  Wayback - WARC (h): n {w['n']}, mediana {w['mediana']}, fracao com Wayback antes {w['frac_wayback_antes']}")
    if "M4" in res and res["M4"].get("itens") is not None:
        itens = res["M4"]["itens"]
        L.append(f"CVM: {len(itens)} noticias; {sum(x['fii_termo'] for x in itens)} com termo de FII; "
                 f"{sum(1 for x in itens if x['tickers'])} com ticker; paginas sem licenca: "
                 f"{sum(1 for p in res['M4']['paginas'] if not p['licenca_ok'])}")
    if res.get("M5", {}).get("status") == "ok":
        tot = Counter()
        for v in res["M5"]["contagem"]["por_ano_fonte"].values():
            tot.update(v)
        L.append(f"Dataset {HF_ALVO}: {tot['n']} registros; {tot['n_ticker_titulo']} com ticker no titulo; "
                 f"{tot['n_ticker_descricao']} na descricao; {tot['n_fii_termo']} com termo de FII")
        L.append(f"Inventario do Hugging Face: {len(res['M5']['inventario'])} datasets (licenca do texto a conferir manualmente)")
    L.append("")
    L.append("Leitura: numeros preliminares para a decisao da CD07 (sinal por fundo ou setorial); a decisao final usa a coleta,")
    L.append("com duplicatas removidas e vinculo conferido (V-N2).")
    return "\n".join(L) + "\n"


def publicar(raiz: Path, destino_rel: str, arquivos: dict[str, bytes], manifesto: dict, nome_manifesto: str) -> Path:
    destino = (raiz / destino_rel).resolve()
    if not str(destino).startswith(str(raiz.resolve()) + os.sep):
        raise ValueError("Destino fora da raiz do projeto")
    if destino.exists():
        raise FileExistsError(f"Saida existente, sem sobrescrita: {destino}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=".cd07a_tmp_", dir=destino.parent))
    try:
        for nome, dados in arquivos.items():
            (tmp / nome).write_bytes(dados)
        manifesto = dict(manifesto)
        manifesto["outputs_sha256"] = {p.name: sha256_arquivo(p) for p in sorted(tmp.iterdir()) if p.is_file()}
        (tmp / nome_manifesto).write_bytes(json_bytes(manifesto))
        os.rename(tmp, destino)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    return destino


# ----------------------------------------------------------------- self-test

class _FakeHttpAbrir:
    """Servidor falso: rotas -> (status, cabecalhos, corpo) ou funcao(metodo) -> idem, ou excecao."""

    def __init__(self, rotas: dict[str, Any]):
        self.rotas, self.chamadas, self.metodos = rotas, Counter(), []

    def __call__(self, url: str, metodo: str, cab: dict, timeout: float) -> Resposta:
        self.chamadas[url] += 1
        self.metodos.append((metodo, url))
        alvo = self.rotas.get(url)
        if alvo is None:
            return Resposta(404, {}, io.BytesIO(b"nao encontrado"))
        if callable(alvo):
            alvo = alvo(metodo, self.chamadas[url])
        if isinstance(alvo, Exception):
            raise alvo
        st, c, corpo = alvo
        if metodo == "HEAD":
            c = dict(c, **{"Content-Length": str(len(corpo))})
            return Resposta(st, c, io.BytesIO(b""))
        return Resposta(st, c, io.BytesIO(corpo))


def _warc_membro(cab: dict[str, str], bloco: bytes) -> bytes:
    linhas = ["WARC/1.0"] + [f"{k}: {v}" for k, v in cab.items()] + [f"Content-Length: {len(bloco)}"]
    reg = ("\r\n".join(linhas) + "\r\n\r\n").encode() + bloco + b"\r\n\r\n"
    return gzip.compress(reg)


def _resposta_http(html: str, ct: str = "text/html; charset=utf-8", extra: str = "") -> bytes:
    corpo = html.encode("utf-8")
    return (f"HTTP/1.1 200 OK\r\nContent-Type: {ct}\r\n{extra}Content-Length: {len(corpo)}\r\n\r\n").encode() + corpo


def _warc_sintetico() -> tuple[bytes, list[dict]]:
    regs = [({"WARC-Type": "warcinfo", "WARC-Record-ID": "<urn:uuid:0>"}, b"software: teste\r\n")]
    paginas = [
        ("https://www.exemplo.com.br/mercados/fundos-imobiliarios/xpml11-anuncia-aquisicao",
         "<html lang='pt-BR'><head><title>XPML11 anuncia aquisi&ccedil;&atilde;o</title>"
         "<meta property=\"article:published_time\" content=\"2020-03-10T09:00:00-03:00\"></head>"
         "<body><script>var x='HGLG11';</script><p>O fundo imobili&aacute;rio XPML11 comprou... HGLG11 tamb&eacute;m.</p>"
         "<p>Kinea Renda Imobiliaria cita.</p></body></html>", "<urn:uuid:1>", "2020-03-10T15:00:00Z"),
        ("https://www.exemplo.com.br/colunas/joao/klbn11-sobe", "<html><head><title>KLBN11 sobe</title></head>"
         "<body>Unit KLBN11 e XPML110 e AXPML11 nao contam.</body></html>", "<urn:uuid:2>", "2020-03-11T10:00:00Z"),
        ("https://noticias.exemplo.pt/economia/x", "<html lang='pt-PT'><title>Portugal</title><body>HGLG11</body></html>",
         "<urn:uuid:3>", "2020-03-11T11:00:00Z"),
        ("https://site.com.br/colunas/maria/opiniao-sobre-fiis", "<html><head><title>Coluna sobre FIIs</title>"
         "<script type='application/ld+json'>{\"datePublished\": \"2020-02-01T08:00:00\"}</script></head>"
         "<body>Os FIIs de papel e o HGLG11.</body></html>", "<urn:uuid:4>", "2020-03-12T10:00:00Z"),
    ]
    for url, html, rid, wd in paginas:
        regs.append(({"WARC-Type": "request", "WARC-Target-URI": url, "WARC-Record-ID": rid + "r"}, b"GET / HTTP/1.1\r\n\r\n"))
        regs.append(({"WARC-Type": "response", "WARC-Target-URI": url, "WARC-Record-ID": rid, "WARC-Date": wd,
                      "WARC-Payload-Digest": "sha1:" + rid}, _resposta_http(html)))
    regs.append(({"WARC-Type": "response", "WARC-Target-URI": "https://x.com.br/img.png", "WARC-Record-ID": "<urn:uuid:9>",
                  "WARC-Date": "2020-03-12T10:00:00Z"}, b"HTTP/1.1 200 OK\r\nContent-Type: image/png\r\n\r\n\x89PNG"))
    corpo_gz = gzip.compress(b"<html lang='pt-br'><title>HCTR11 cai</title><body>HCTR11</body></html>")
    regs.append(({"WARC-Type": "response", "WARC-Target-URI": "https://g.com.br/n", "WARC-Record-ID": "<urn:uuid:10>",
                  "WARC-Date": "2020-03-13T10:00:00Z"},
                 b"HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nContent-Encoding: gzip\r\n\r\n" + corpo_gz))
    membros = [_warc_membro(c, b) for c, b in regs]
    return b"".join(membros), [{"id": c.get("WARC-Record-ID")} for c, _ in regs]


def _gkg_zip(linhas: list[list[str]]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("x.translation.gkg.csv", "\n".join("\t".join(l) for l in linhas) + "\n")
    return buf.getvalue()


def _linha_gkg(data: str, fonte: str, url: str, lingua: str, titulo: str = "", tom: str = "1.5,2,1") -> list[str]:
    f = [""] * 27
    f[0], f[1], f[2], f[3], f[4], f[15] = "id", data, "1", fonte, url, tom
    f[25] = f"srclc:{lingua};eng:GT-{lingua.upper()} 1.0"
    f[26] = f"<PAGE_TITLE>{titulo}</PAGE_TITLE>" if titulo else ""
    return f


def _projeto_sintetico(raiz: Path) -> None:
    pasta = raiz / CD01_PADRAO
    pasta.mkdir(parents=True)
    cad = pd.DataFrame({"fii_id": [1, 2, 3, 4], "ticker": ["XPML11", "HGLG11", "HCTR11", "KNRI11"], "cnpj": ["a", "b", "c", "d"]})
    den = pd.DataFrame({"ticker": ["XPML11", "HGLG11", "KNRI11", "HCTR11"],
                        "nome_normalizado": ["XP MALLS FUNDO DE INVESTIMENTO IMOBILIARIO", "CSHG LOGISTICA FII",
                                             "KINEA RENDA IMOBILIARIA FUNDO DE INVESTIMENTO IMOBILIARIO", "HECTARE CE FII"]})
    cad.to_parquet(pasta / "cd01_cadastro_fiis.parquet", index=False)
    den.to_parquet(pasta / "cd01_denominacoes_fiis.parquet", index=False)
    man = {"outputs_sha256": {n: sha256_arquivo(pasta / n) for n in ("cd01_cadastro_fiis.parquet", "cd01_denominacoes_fiis.parquet")}}
    (pasta / "cd01_manifesto.json").write_text(json.dumps(man), encoding="utf-8")


def _rotas_sinteticas() -> tuple[dict, dict]:
    zips = {
        "20200302000000": _gkg_zip([
            _linha_gkg("20200302000000", "exemplo.com.br", "https://www.exemplo.com.br/fundos-imobiliarios/hglg11-rende", "por",
                       "HGLG11 paga rendimento"),
            _linha_gkg("20200302000000", "outro.com", "https://outro.com/news/xpml11", "spa", "XPML11"),
            _linha_gkg("20200302000000", "exemplo.com.br", "https://www.exemplo.com.br/politica/x", "por", "Politica"),
            ["curta"]]),
        "20200310120000": _gkg_zip([_linha_gkg("20200310120000", "site.com.br", "https://site.com.br/colunas/fii-de-papel",
                                               "por", "Coluna: FIIs de papel")]),
        "20200311000000": _gkg_zip([_linha_gkg("20200311000000", "site.com.br", "https://site.com.br/a", "por", "")]),
        "20200401000000": _gkg_zip([_linha_gkg("20200401000000", "site.com.br", "https://site.com.br/b", "por", "")]),
    }
    lista = []
    for ts, z in sorted(zips.items()):
        lista.append(f"{len(z)} {hashlib.md5(z).hexdigest()} http://data.gdeltproject.org/gdeltv2/{ts}.translation.gkg.csv.zip")
        lista.append(f"100 abc http://data.gdeltproject.org/gdeltv2/{ts}.translation.export.CSV.zip")
    lista.append("999 0000 http://data.gdeltproject.org/gdeltv2/20201111000000.translation.gkg.csv.zip")  # semana futura
    rotas: dict[str, Any] = {GDELT_LISTA: (200, {}, "\n".join(lista).encode())}
    for ts, z in zips.items():
        rotas[f"http://data.gdeltproject.org/gdeltv2/{ts}.translation.gkg.csv.zip"] = (200, {}, z)
    warc, _ = _warc_sintetico()
    for ano, mes, nomes in ((2020, 3, ["a", "b"]), (2020, 4, ["c"]), (2021, 1, ["d"])):
        paths = [f"crawl-data/CC-NEWS/{ano}/{mes:02d}/CC-NEWS-{ano}{mes:02d}-{n}.warc.gz" for n in nomes]
        rotas[f"{CCNEWS_BASE}crawl-data/CC-NEWS/{ano}/{mes:02d}/warc.paths.gz"] = (200, {}, gzip.compress("\n".join(paths).encode()))
        for p in paths:
            rotas[CCNEWS_BASE + p] = (200, {}, warc)
    estado = {"n429": 0}

    def wb_url(metodo, n):
        return (429, {"Retry-After": "0"}, b"") if n == 1 else (200, {}, json.dumps([["timestamp", "original", "statuscode"],
                                                                                    ["20200310120000", "x", "200"]]).encode())
    for u in ("https://www.exemplo.com.br/mercados/fundos-imobiliarios/xpml11-anuncia-aquisicao",
              "https://www.exemplo.com.br/fundos-imobiliarios/hglg11-rende", "https://site.com.br/colunas/maria/opiniao-sobre-fiis",
              "https://g.com.br/n", "https://site.com.br/colunas/fii-de-papel", "https://www.exemplo.com.br/colunas/joao/klbn11-sobe"):
        q = urllib.parse.urlencode({"url": u, "output": "json", "limit": "1", "fl": "timestamp,original,statuscode"})
        rotas[f"{WAYBACK_CDX}?{q}"] = wb_url
    for d in ("exemplo.com.br", "site.com.br", "g.com.br"):
        q = urllib.parse.urlencode({"url": d, "matchType": "domain", "output": "json", "limit": "1"})
        rotas[f"{WAYBACK_CDX}?{q}"] = (403, {}, b"This type of CDX query requires authorization.")
    rodape = "<footer>Todo o conte&uacute;do deste site est&aacute; publicado sob a licen&ccedil;a Creative Commons " \
             "Atribui&ccedil;&atilde;o-SemDeriva&ccedil;&otilde;es 3.0 N&atilde;o Adaptada</footer>"
    p1 = ("<html><body><a href='/cvm/pt-br/assuntos/noticias'>Noticias</a>"
          "<article class='tileItem'><a href=\"/cvm/pt-br/assuntos/noticias/2026/cvm-alerta-sobre-fundos-imobiliarios\">"
          "<img/></a><h2><a href=\"https://www.gov.br/cvm/pt-br/assuntos/noticias/2026/cvm-alerta-sobre-fundos-imobiliarios\">"
          "CVM alerta sobre fundos imobiliarios irregulares</a></h2><span>13/11/2026 - </span>"
          "<p class='tileBody'>Comunicado cita o HCTR11 e outros FIIs.</p></article>"
          "<article><h2><a href=\"/cvm/pt-br/assuntos/noticias/2026/julgamento-de-processo\">Julgamento de processo "
          "sancionador</a></h2><span>12/11/2026</span><p>Sem relacao.</p></article>" + rodape + "</body></html>")
    p2 = ("<html><body><article><h2><a href=\"/cvm/pt-br/assuntos/noticias/2025/nova-resolucao-175\">Nova resolucao sobre "
          "fundos</a></h2><span>01/02/2025</span><p>Fundos de investimento imobiliario.</p></article></body></html>")
    p3 = "<html><body>" + rodape + "</body></html>"
    rotas[CVM_LISTA] = (200, {}, p1.encode())
    rotas[f"{CVM_LISTA}?b_start:int=30"] = (200, {}, p2.encode())
    rotas[f"{CVM_LISTA}?b_start:int=60"] = (200, {}, p3.encode())
    hf_lista = [{"id": HF_ALVO, "tags": ["license:mit", "language:pt"], "gated": False, "downloads": 10},
                {"id": "outro/dataset", "tags": ["license:cc-by-4.0", "language:en"], "gated": "auto"}]
    for q in HF_BUSCAS:
        rotas[f"{HF_API}?{urllib.parse.urlencode({'search': q, 'limit': '100', 'full': 'true'})}"] = (200, {}, json.dumps(hf_lista).encode())
    dados_ds = "\n".join(json.dumps(r) for r in [
        {"source": "infomoney", "url": "https://infomoney.com.br/x", "title": "HGLG11 e XPML11 sobem", "description": None,
         "published_at": "2021-05-01T10:00:00"},
        {"source": "valor", "url": "https://valor.com.br/opiniao/y", "title": "Selic", "description": "Fundos imobiliarios reagem",
         "published_at": "2022-01-01T10:00:00"}]).encode()
    rotas[f"{HF_API}/{HF_ALVO}?blobs=true"] = (200, {}, json.dumps({"id": HF_ALVO, "gated": False, "tags": ["license:mit"],
                                                                    "siblings": [{"rfilename": "README.md", "size": 10},
                                                                                 {"rfilename": "data/news.jsonl", "size": len(dados_ds)}]}).encode())
    rotas[HF_RESOLVE.format(id=HF_ALVO, arq="data/news.jsonl")] = (200, {}, dados_ds)
    return rotas, estado


def _ns(raiz: Path, write: bool, **kw) -> argparse.Namespace:
    base = dict(root=raiz, cd01=CD01_PADRAO, output_dir=None, raw_dir=RAW_PADRAO, modulos=",".join(MODULOS), orcamento_gb=0.0,
                gdelt_por_semana=1, wayback_max=300, cvm_max_paginas=300, semente=SEMENTE_PADRAO, ate="2021-02-15", write=write)
    base.update(kw)
    return argparse.Namespace(**base)


def _self_test(raiz_projeto: Path) -> None:
    ok = 0

    def checa(cond: bool, msg: str) -> None:
        nonlocal ok
        if not cond:
            raise AssertionError(msg)
        ok += 1

    # casamento
    cas = Casador(["XPML11", "HGLG11", "HCTR11", "KNRI11"], [("KNRI11", "kinea renda imobiliaria")])
    checa(cas.tickers("O XPML11 subiu; XPML110 nao; AXPML11 nao; xpml11 sim") == Counter({"XPML11": 2}), "fronteira do ticker")
    checa(not cas.tickers("KLBN11 e uma unit"), "KLBN11 nao esta na lista")
    checa(cas.termo_fii("Os FIIs de tijolo") and cas.termo_fii("fundo de investimento imobiliário") and not cas.termo_fii("fiis"),
          "termos de FII")
    checa(cas.termo_fii_url("https://x.com.br/fundos-imobiliarios/a") and not cas.termo_fii_url("https://x.com.br/fiinanca"),
          "termo de FII na URL")
    checa(cas.opiniao_url("https://x.com.br/colunas/fulano/t") and not cas.opiniao_url("https://x.com.br/colunasx/t"), "opiniao na URL")
    checa(nome_para_busca("CSHG LOGISTICA FII") == "cshg logistica" and nome_para_busca("ABC FII") == "", "nome para busca")
    checa(para_utc("2020-03-10T09:00:00-03:00") == ("2020-03-10T12:00:00+00:00", False), "data com fuso")
    checa(para_utc("2020-03-10")[1] is True and para_utc("lixo") == ("", False), "data sem fuso e invalida")
    checa(len(meses_ccnews(date(2016, 10, 5))) == 2, "meses do CC-NEWS (ago e set/2016)")
    # leitor de WARC: posicoes permitem reler cada membro
    warc, regs = _warc_sintetico()
    membros = list(membros_gzip(io.BytesIO(warc), bloco=97))
    checa(len(membros) == len(regs), "numero de membros gzip")
    for pos, tam, dados in membros:
        rel = gzip.decompress(warc[pos:pos + tam])
        checa(rel == dados, "releitura pelo ponteiro (posicao, tamanho)")
    with contextlib.suppress(EOFError):
        list(membros_gzip(io.BytesIO(warc[:-5])))
        raise AssertionError("fluxo truncado deveria falhar")
    ok += 1
    r = processar_warc(io.BytesIO(warc), "p", cas)
    checa(r["completo"] == 1 and r["n_pt_br"] == 4 and r["n_pt_outro"] == 1, f"lingua: {r['n_pt_br']} {r['n_pt_outro']}")
    checa(r["por_ticker_titulo"] == {"XPML11": 1, "HCTR11": 1}, f"tickers no titulo {r['por_ticker_titulo']}")
    checa(r["por_ticker_corpo"].get("HGLG11") == 2 and r["por_ticker_corpo"].get("XPML11") == 1, "corpo sem script")
    checa(r["por_ticker_nome"] == {"KNRI11": 1}, "nome de menor confianca")
    p0 = next(p for p in r["ponteiros"] if "xpml11-anuncia" in p["url"])
    checa(p0["data_declarada_utc"] == "2020-03-10T12:00:00+00:00" and p0["fii_termo"] == 1, "data declarada e termo")
    p4 = next(p for p in r["ponteiros"] if "opiniao-sobre-fiis" in p["url"])
    checa(p4["opiniao_url"] == 1 and p4["fuso_assumido"] == 1, "coluna e JSON-LD sem fuso")
    checa(not any("klbn11" in p["url"] for p in r["ponteiros"]), "pagina so com KLBN11 nao gera ponteiro")
    checa(any("g.com.br" in p["url"] for p in r["ponteiros"]), "corpo com Content-Encoding gzip")
    # amostragem do CC-NEWS
    ppm = {(2020, m): [f"p{m}-{i}" for i in range(5)] for m in (1, 2, 3)}
    ppm.update({(2021, 1): [f"q{i}" for i in range(5)]})
    s1, i1 = amostrar_ccnews(ppm, lambda p: 10, 60, 1)
    s2, _ = amostrar_ccnews(ppm, lambda p: 10, 60, 1)
    s3, _ = amostrar_ccnews(ppm, lambda p: 10, 60, 2)
    checa(s1 == s2 and s1 != s3, "amostragem reprodutivel pela semente")
    checa(Counter(x["ano"] for x in s1) == Counter({2020: 3, 2021: 3}), f"orcamento por ano {Counter(x['ano'] for x in s1)}")
    checa(len({x["mes"] for x in s1 if x["ano"] == 2020}) == 3, "espalha pelos meses")
    s4, _ = amostrar_ccnews(ppm, lambda p: 100, 60, 1)
    checa(Counter(x["ano"] for x in s4) == Counter({2020: 1, 2021: 1}), "ao menos 1 arquivo por ano")
    # GDELT
    rotas, _ = _rotas_sinteticas()
    itens = ler_lista_gdelt(rotas[GDELT_LISTA][2].decode())
    checa(len(itens) == 5, "lista do GDELT so com GKG")
    am = amostrar_gdelt(itens, 7, 1, date(2020, 6, 30))
    checa(len(am) == 3 and len({x["semana"] for x in am}) == 3, "1 arquivo por semana, semana futura fora")
    checa(am == amostrar_gdelt(itens, 7, 1, date(2020, 6, 30)), "amostra do GDELT reprodutivel")
    g = processar_gkg_zip(rotas["http://data.gdeltproject.org/gdeltv2/20200302000000.translation.gkg.csv.zip"][2], cas, "z")
    checa(g["n_pt"] == 2 and g["por_dominio"]["exemplo.com.br"] == 2, "GKG: so srclc:por")
    checa(g["por_ticker_url"] == {"HGLG11": 1} and g["por_ticker_titulo"] == {"HGLG11": 1} and len(g["achados"]) == 1, "GKG: achados")
    # CVM
    itens_cvm, lic, _ = analisar_pagina_cvm(rotas[CVM_LISTA][2].decode(), cas)
    checa(len(itens_cvm) == 2 and lic, f"CVM: itens {len(itens_cvm)}")
    checa(itens_cvm[0]["data"] == "2026-11-13" and itens_cvm[0]["tickers"] == "HCTR11" and itens_cvm[0]["fii_termo"] == 1, "CVM item 1")
    checa(itens_cvm[1]["data"] == "2026-11-12" and itens_cvm[1]["fii_termo"] == 0, "CVM item 2")
    _, lic2, _ = analisar_pagina_cvm(rotas[f"{CVM_LISTA}?b_start:int=30"][2].decode(), cas)
    checa(not lic2, "CVM: pagina sem rodape de licenca e detectada")
    # HTTP: 429 com Retry-After, excecao de rede e falha registrada
    esperas = []
    seq = {"n": 0}

    def instavel(metodo, n):
        return TimeoutError("tempo esgotado") if n <= 2 else (200, {}, b"ok")
    fake = _FakeHttpAbrir({"https://a/x": instavel, "https://a/y": TimeoutError("sempre")})
    h = Http(abrir=fake, dormir=esperas.append, pausa=0)
    checa(h.texto("https://a/x") == (200, "ok"), "repete apos falha de rede")
    checa(h.pedir("https://a/y") is None and len(h.falhas) == 1, "falha registrada sem excecao")
    # projeto sintetico completo: previa e publicacao
    with tempfile.TemporaryDirectory() as td:
        raiz = Path(td)
        _projeto_sintetico(raiz)
        cd01 = ler_cd01(raiz, CD01_PADRAO)
        checa(cd01["tickers"] == ["HCTR11", "HGLG11", "KNRI11", "XPML11"], "CD01: tickers")
        checa(("KNRI11", "kinea renda imobiliaria") in cd01["nomes"], f"CD01: nomes {cd01['nomes']}")
        rotas, _ = _rotas_sinteticas()
        fake = _FakeHttpAbrir(rotas)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            executar(_ns(raiz, False, orcamento_gb=1e-9), Http(abrir=fake, dormir=lambda s: None, pausa=0))
        saida = buf.getvalue()
        checa("PREVIA" in saida and not (raiz / SAIDA_PADRAO).exists(), "previa nao grava")
        gets = [u for m, u in fake.metodos if m == "GET"]
        checa(not any(u.endswith(".warc.gz") or u.endswith(".gkg.csv.zip") or "/resolve/" in u for u in gets)
              and any(m == "HEAD" for m, _ in fake.metodos), "previa nao baixa conteudo (so listas e HEAD)")
        fake2 = _FakeHttpAbrir(rotas)
        with contextlib.redirect_stdout(io.StringIO()):
            executar(_ns(raiz, True, orcamento_gb=1e-9), Http(abrir=fake2, dormir=lambda s: None, pausa=0))
        pub = raiz / SAIDA_PADRAO
        checa(pub.exists(), "publicacao criada")
        man = json.loads((pub / "cd07a_manifesto.json").read_text(encoding="utf-8"))
        for nome, sha in man["outputs_sha256"].items():
            checa(sha256_arquivo(pub / nome) == sha, f"sha de {nome}")
        checa(all(man["modulos"][m]["status"] in ("ok", "parcial") for m in MODULOS), f"modulos {man['modulos']}")
        pont = list(csv.DictReader(io.StringIO((pub / "cd07a_ponteiros_ccnews.csv").read_text(encoding="utf-8-sig"))))
        checa(len(pont) == 3 * 2, f"ponteiros: 3 por arquivo x 2 arquivos, um por ano ({len(pont)})")
        checa(not any("anuncia aquisi" in json.dumps(p, ensure_ascii=False).lower() for p in pont), "nenhum texto nos ponteiros")
        wb = list(csv.DictReader(io.StringIO((pub / "cd07a_wayback.csv").read_text(encoding="utf-8-sig"))))
        checa(any(w["tipo"] == "url" and w["primeira_captura"] == "20200310120000" for w in wb), "Wayback por URL (apos 429)")
        checa(any(w["tipo"] == "dominio" and w["status_http"] == "403" for w in wb), "Wayback por dominio recusado registrado")
        cvm = list(csv.DictReader(io.StringIO((pub / "cd07a_cvm_noticias.csv").read_text(encoding="utf-8-sig"))))
        checa(len(cvm) == 3 and {c["licenca_ok_pagina"] for c in cvm} == {"1", "0"}, "CVM: 3 noticias em 2 paginas")
        ds = list(csv.DictReader(io.StringIO((pub / "cd07a_datasets_contagens.csv").read_text(encoding="utf-8-sig"))))
        checa(sum(int(x["n_ticker_titulo"]) for x in ds) == 1 and sum(int(x["n_fii_termo"]) for x in ds) == 1, "dataset: contagens")
        checa((raiz / RAW_PADRAO / "datasets" / HF_ALVO.replace("/", "__") / "data/news.jsonl").exists(), "dataset guardado em raw")
        gz = list((raiz / RAW_PADRAO / "gdelt_gkg_traducao").rglob("*.gkg.csv.zip"))
        checa(len(gz) == 3, f"zips do GDELT guardados ({len(gz)})")
        est = list(csv.DictReader(io.StringIO((pub / "cd07a_estimativas_ano_fonte.csv").read_text(encoding="utf-8-sig"))))
        checa(any(e["fonte"] == "ccnews_titulo" and e["ano"] == "2020" for e in est), "estimativas por ano")
        checa("V-N1 preliminar" in (pub / "cd07a_resumo.txt").read_text(encoding="utf-8"), "resumo")
        checa(man["vn3_previa"]["com_data_declarada"] == 4, f"V-N3 {man['vn3_previa']}")
        checa(man["vn3_previa"]["wayback_menos_warc_horas"]["n"] >= 1, "V-N3: comparacao com o Wayback")
        try:
            executar(_ns(raiz, True, orcamento_gb=1e-9), Http(abrir=_FakeHttpAbrir(rotas), dormir=lambda s: None, pausa=0))
            raise AssertionError("deveria recusar sobrescrita")
        except SystemExit:
            ok += 1
        # zip do GDELT local adulterado nao e sobrescrito
        alvo = gz[0]
        alvo.write_bytes(b"adulterado")
        with contextlib.redirect_stdout(io.StringIO()):
            executar(_ns(raiz, True, orcamento_gb=1e-9, modulos="M1", output_dir=SAIDA_PADRAO + "_b"),
                     Http(abrir=_FakeHttpAbrir(rotas), dormir=lambda s: None, pausa=0))
        checa(alvo.read_bytes() == b"adulterado", "arquivo bruto local nao e sobrescrito")
        man_b = json.loads((raiz / (SAIDA_PADRAO + "_b") / "cd07a_manifesto.json").read_text(encoding="utf-8"))
        checa(man_b["modulos"]["M1"]["status"] == "ok", "M1 segue com arquivo adulterado registrado")
        arqs = list(csv.DictReader(io.StringIO((raiz / (SAIDA_PADRAO + "_b") / "cd07a_arquivos_amostrados.csv").read_text(encoding="utf-8-sig"))))
        checa(any("md5 diferente" in x["erro"] for x in arqs), "md5 divergente registrado")
    # leitura do CD01 real, quando existe
    real = raiz_projeto / CD01_PADRAO
    if (real / "cd01_manifesto.json").exists() and (real / "cd01_cadastro_fiis.parquet").exists():
        c = ler_cd01(raiz_projeto, CD01_PADRAO)
        print(f"CD01 real: {len(c['tickers'])} tickers (coluna {c['colunas']['cadastro_ticker']}); {len(c['nomes'])} nomes "
              f"para busca; colunas de nome: {c['colunas']}")
        checa(len(c["tickers"]) >= 300, "CD01 real com ao menos 300 tickers")
    else:
        print("CD01 real nao encontrado nesta raiz (ok fora do projeto)")
    print(f"SELF-TEST OK: {ok} verificacoes")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--cd01", default=CD01_PADRAO)
    ap.add_argument("--output-dir", default=None, help=f"padrao {SAIDA_PADRAO}")
    ap.add_argument("--raw-dir", default=RAW_PADRAO)
    ap.add_argument("--modulos", default=",".join(MODULOS))
    ap.add_argument("--orcamento-gb", type=float, default=20.0, help="orcamento de download do M2 (CC-NEWS)")
    ap.add_argument("--gdelt-por-semana", type=int, default=1)
    ap.add_argument("--wayback-max", type=int, default=300)
    ap.add_argument("--cvm-max-paginas", type=int, default=300)
    ap.add_argument("--semente", type=int, default=SEMENTE_PADRAO)
    ap.add_argument("--ate", default=None, help="data final AAAA-MM-DD (semanas e meses completos ate ela)")
    ap.add_argument("--write", action="store_true", help="executa e publica em pasta nova (nunca sobrescreve)")
    ap.add_argument("--self-test", action="store_true", help="testes offline")
    a = ap.parse_args()
    if a.self_test:
        _self_test(a.root.resolve())
        return 0
    return executar(a)


if __name__ == "__main__":
    sys.exit(main())
