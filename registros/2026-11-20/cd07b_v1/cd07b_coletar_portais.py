#!/usr/bin/env python3
"""CD07b - coleta de noticias em portais sobre FIIs. Revisao 1.0.0: so a FASE 1 (indice de manchetes).

Proposta aprovada em 20/11/2026 ("aprovado", 16h45): documentacao/PROPOSTA_CD07b_coleta_portais_v2.md, com
E1b (fontes do orientador + descobertas, lista congelada antes da fase 2), E3b, E4a, E5a, E7a (respeitar o
robots.txt) e E8. A revisao 1.0.0 entrega so a fase 1; as fases 2 e 3 vem na 1.1.0, depois do portao G1.

O que a fase 1 faz:
  - le o robots.txt de cada portal e respeita Disallow e Crawl-delay (E7a);
  - percorre as paginas de tag/secao de FIIs e os sitemaps de posts declarados;
  - guarda cada pagina de listagem e cada sitemap como capturado, em WARC (ISO 28500), com sha256 do conteudo;
  - monta o indice: URL, titulo, data declarada (com a origem da data), secao, tickers no titulo e na URL;
  - mede a cobertura por FII contra a meta de 200 documentos (diretriz 2 de 08/11/2026), somando, quando
    disponiveis, as familias de documentos do FNET (CD05: grupos G1, G2, G3 e G5).
O que NAO faz: nao baixa o corpo das noticias (fase 2), nao entra em login ou area de assinante, nao coleta
comentarios nem forum, nao contorna bloqueio.

Ritmo e paradas (E7): uma conexao por dominio, pelo menos 5 s entre pedidos (ou o Crawl-delay, se maior);
pausa pelo Retry-After em 429/503; o dominio para apos 5 respostas 429/403 seguidas ou 10 timeouts seguidos.

Uso (raiz do projeto, .venv_gilberto ativo):
  python scripts/cd07b_coletar_portais.py --self-test                 # testes offline
  python scripts/cd07b_coletar_portais.py indexar                     # previa: poucos pedidos, nada gravado
  python scripts/cd07b_coletar_portais.py indexar --write             # fase 1 completa: WARC + indice publicado
Opcoes de indexar: --fontes suno,infomoney  --config config/cd07b_fontes.yaml  --output-dir  --raw-dir
                   --cd05  --cd04  --painel  --meta 200
"""
from __future__ import annotations

import argparse
import base64
import contextlib
import csv
import gzip
import hashlib
import io
import json
import math
import os
import platform
import re
import shutil
import socket
import sys
import tempfile
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
import uuid
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable

import pandas as pd

VERSAO = "CD07b_v1"
REVISAO_SCRIPT = "1.0.0"
CONFIG_PADRAO = "config/cd07b_fontes.yaml"
CD01_PADRAO = "data/text_corpus/registry/cd01_v1"
CD05_PADRAO = "data/text_corpus/registry/cd05_v2"
CD04_PADRAO = "data/text_corpus/registry/cd04_v2"
PAINEL_PADRAO = "data/processed/06_painel_macro.parquet"
SAIDA_PADRAO = "data/text_corpus/registry/cd07b_indice_v1"
RAW_PADRAO = "data/text_corpus/raw/portais"

UA_TOKEN = "doutorado-fii-corpus"
INTERVALO_MIN_S = 5.0
TIMEOUT_S = 60.0
TENTATIVAS = 3
MAX_BLOQUEIOS_SEGUIDOS = 5          # respostas 429 ou 403 seguidas
MAX_TIMEOUTS_SEGUIDOS = 10
MAX_REDIRECIONAMENTOS = 5
MAX_CORPO = 40 * 1024 ** 2
RETRY_AFTER_MAX_S = 600.0
PAGINAS_SEM_NOVIDADE = 3
JANELA = (date(2010, 1, 4), date(2026, 8, 10))   # janela do config do painel (W-FRI de 08/01/2010 a 07/08/2026)
META_PADRAO = 200
GRUPOS_FNET_META = ("G1", "G2", "G3", "G5")
USOS_FNET_META = ("principal", "sensibilidade")

RE_TICKER_FORMA = re.compile(r"^[A-Z]{4}1[1-4]B?$")
RE_TICKER_SOLTO = re.compile(r"(?<![A-Za-z0-9])([A-Za-z]{4}1[1-4])(?![A-Za-z0-9])")
RE_FII_TEXTO = re.compile(r"\bfundos?\s+(?:de\s+investimento\s+)?imobili[aá]rios?\b", re.I)
RE_FII_SIGLA = re.compile(r"(?<![A-Za-z0-9])(?:FIIs?|IFIX)(?![A-Za-z0-9])")
RE_FUNDO = re.compile(r"\bfundos?\b", re.I)
RE_FII_URL = re.compile(r"(?<![a-z0-9])(?:fiis?|ifix|fundos?-(?:de-)?(?:investimento-)?imobiliarios?)(?![a-z0-9])")
RE_OPINIAO_URL = re.compile(r"/(?:colunas?|colunistas?|opiniao|opinioes|analises?|blogs?)(?:/|$)")
RE_ESPACO = re.compile(r"\s+")
RE_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
RE_DATA_HORA_BR = re.compile(r"(?<!\d)(\d{2})/(\d{2})/(\d{4})(?:\s*(?:às|as|-|,|\|)?\s*(\d{1,2})[:h](\d{2}))?")
RE_RELATIVA = re.compile(r"(?:\bh[aá]\s+\d+\s+[a-zç()]+|\b\d+\s+(?:minutos?|minuto\(s\)|horas?|hora\(s\)|dias?|dia\(s\)|"
                         r"semanas?|semana\(s\)|meses|m[eê]s)\s+atr[aá]s)", re.I)
RE_DATA_URL = re.compile(r"/(20[0-3]\d)/(0[1-9]|1[0-2])/([0-2]\d|3[01])/")
RE_LINK_GENERICO = re.compile(r"^(?:leia mais|saiba mais|continue lendo|ver mais|mais|veja mais|confira)$", re.I)
PARAMS_RASTREIO = re.compile(r"^(?:utm_|fbclid$|gclid$|mc_cid$|mc_eid$|amp$|outputtype$)", re.I)

PRIORIDADE_DATA = {"listagem_time": 0, "listagem_texto": 1, "sitemap_news": 2, "url": 3, "listagem_texto_dia": 4,
                   "sitemap_lastmod": 5, "relativa": 8, "ausente": 9}
DATAS_PUBLICACAO = ("listagem_time", "listagem_texto", "sitemap_news", "url", "listagem_texto_dia")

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


def sha1_b32(b: bytes) -> str:
    return "sha1:" + base64.b32encode(hashlib.sha1(b).digest()).decode("ascii")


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


def parquet_disponivel() -> bool:
    for m in ("pyarrow", "fastparquet"):
        try:
            __import__(m)
            return True
        except ImportError:
            continue
    return False


def normalizar(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return RE_ESPACO.sub(" ", s).strip()


def espaco(s: str) -> str:
    return RE_ESPACO.sub(" ", s or "").strip()


def para_utc(bruto: str) -> tuple[str, bool]:
    """Data ISO -> ISO UTC. Devolve (iso, fuso_assumido). '' se nao der para interpretar."""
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


def data_local_de(iso_utc: str) -> str:
    if not iso_utc:
        return ""
    try:
        return datetime.fromisoformat(iso_utc).astimezone(FUSO_BR).date().isoformat()
    except ValueError:
        return ""


def semana_wfri(d: date) -> date:
    """Sexta-feira que fecha a semana (mesma convencao W-FRI do painel, script 03)."""
    return d + timedelta(days=(4 - d.weekday()) % 7)


def na_janela(data_local: str) -> str:
    if not data_local:
        return "sem_data"
    d = date.fromisoformat(data_local)
    if d < JANELA[0]:
        return "antes"
    if d > JANELA[1]:
        return "depois"
    return "dentro"


def canonizar(url: str) -> str:
    try:
        p = urllib.parse.urlsplit((url or "").strip())
    except ValueError:
        return ""
    if p.scheme not in ("http", "https") or not p.hostname:
        return ""
    host = p.hostname.lower()
    try:
        porta = f":{p.port}" if p.port and p.port not in (80, 443) else ""
    except ValueError:
        return ""
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query, keep_blank_values=True) if not PARAMS_RASTREIO.match(k)]
    return urllib.parse.urlunsplit((p.scheme, host + porta, p.path or "/", urllib.parse.urlencode(q), ""))


def slug_de(url: str) -> str:
    caminho = urllib.parse.urlsplit(url).path.strip("/")
    return caminho.rsplit("/", 1)[-1] if caminho else ""


def secao_de(url: str) -> str:
    partes = [p for p in urllib.parse.urlsplit(url).path.split("/") if p]
    return partes[0] if len(partes) > 1 else ""


def slug_ok(url: str, min_hifens: int) -> bool:
    return slug_de(url).count("-") >= max(0, int(min_hifens or 0))


# ----------------------------------------------------------------- configuracao

def ler_config(caminho: Path) -> dict:
    try:
        import yaml
    except ImportError as e:  # pragma: no cover
        raise SystemExit("PyYAML nao instalado no ambiente; necessario para ler a configuracao") from e
    if not caminho.exists():
        raise SystemExit(f"Configuracao ausente: {caminho}")
    cfg = yaml.safe_load(caminho.read_text(encoding="utf-8")) or {}
    return validar_config(cfg)


def validar_config(cfg: dict) -> dict:
    if not isinstance(cfg.get("fontes"), list) or not cfg["fontes"]:
        raise SystemExit("Configuracao sem fontes")
    cfg.setdefault("intervalo_min_s", INTERVALO_MIN_S)
    if float(cfg["intervalo_min_s"]) < INTERVALO_MIN_S:
        raise SystemExit(f"intervalo_min_s nao pode ser menor que {INTERVALO_MIN_S} s (E7 aprovada)")
    ids = set()
    for f in cfg["fontes"]:
        for campo in ("id", "dominio"):
            if not f.get(campo):
                raise SystemExit(f"Fonte sem '{campo}': {f}")
        if f["id"] in ids:
            raise SystemExit(f"Fonte repetida: {f['id']}")
        ids.add(f["id"])
        f.setdefault("ativo", True)
        f["listagens"] = f.get("listagens") or []
        f["sitemaps"] = f.get("sitemaps") or []
        for item in f["listagens"] + f["sitemaps"]:
            for campo in ("nome", "url", "padrao_artigo"):
                if not item.get(campo):
                    raise SystemExit(f"{f['id']}: item sem '{campo}'")
            if urllib.parse.urlsplit(item["url"]).hostname != f["dominio"]:
                raise SystemExit(f"{f['id']}: {item['url']} fora do dominio {f['dominio']}")
            try:
                item["_re_artigo"] = re.compile(item["padrao_artigo"])
                if item.get("padrao_paginas"):
                    item["_re_paginas"] = re.compile(item["padrao_paginas"])
                if item.get("filhos"):
                    item["_re_filhos"] = re.compile(item["filhos"])
            except re.error as e:
                raise SystemExit(f"{f['id']}/{item['nome']}: expressao regular invalida ({e})") from e
            item.setdefault("min_hifens", 0)
        for lst in f["listagens"]:
            lst.setdefault("pagina", "{url}page/{n}/")
            lst.setdefault("max_paginas", 2000)
            lst.setdefault("tema_fii", False)
        for sm in f["sitemaps"]:
            sm.setdefault("relevancia", "fii")
            if sm["relevancia"] not in ("fii", "todos"):
                raise SystemExit(f"{f['id']}/{sm['nome']}: relevancia deve ser 'fii' ou 'todos'")
    return cfg


def conferir_exemplos(cfg: dict) -> list[str]:
    """Confere exemplos_sim / exemplos_nao de cada padrao de artigo. Devolve a lista de falhas."""
    falhas = []
    for f in cfg["fontes"]:
        for item in f["listagens"] + f["sitemaps"]:
            for u in item.get("exemplos_sim") or []:
                c = canonizar(u)
                if not (item["_re_artigo"].match(c) and slug_ok(c, item["min_hifens"])):
                    falhas.append(f"{f['id']}/{item['nome']}: deveria aceitar {u}")
            for u in item.get("exemplos_nao") or []:
                c = canonizar(u)
                if item["_re_artigo"].match(c) and slug_ok(c, item["min_hifens"]):
                    falhas.append(f"{f['id']}/{item['nome']}: deveria recusar {u}")
    return falhas


def montar_ua(contato: str) -> str:
    return f"{UA_TOKEN}/1.0 (+pesquisa academica de doutorado; CD07b; contato: {contato})"


# ----------------------------------------------------------------- HTTP com WARC

class Resp:
    def __init__(self, status: int, motivo: str, cabecalhos: list[tuple[str, str]], corpo: bytes, truncado: bool = False):
        self.status, self.motivo, self.cabecalhos, self.corpo, self.truncado = status, motivo or "", cabecalhos, corpo, truncado

    def cab(self, nome: str) -> str:
        n = nome.lower()
        for k, v in self.cabecalhos:
            if k.lower() == n:
                return v
        return ""


class _SemRedirecionar(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401
        return None


def _ler_limitado(fluxo: Any) -> tuple[bytes, bool]:
    if fluxo is None:
        return b"", False
    dados = fluxo.read(MAX_CORPO + 1)
    return (dados[:MAX_CORPO], True) if len(dados) > MAX_CORPO else (dados, False)


def _abrir_padrao(url: str, cabecalhos: dict[str, str], timeout: float) -> Resp:
    opener = urllib.request.build_opener(_SemRedirecionar())
    req = urllib.request.Request(url, headers=cabecalhos, method="GET")
    try:
        r = opener.open(req, timeout=timeout)
        corpo, trunc = _ler_limitado(r)
        res = Resp(r.status, r.reason, list(r.headers.items()), corpo, trunc)
        r.close()
        return res
    except urllib.error.HTTPError as e:
        corpo, trunc = _ler_limitado(e)
        return Resp(e.code, str(e.reason), list(e.headers.items()) if e.headers else [], corpo, trunc)


class EscritorWarc:
    """Um arquivo .warc.gz novo por dominio e execucao (aberto com 'xb': nunca sobrescreve)."""

    def __init__(self, caminho: Path, info: dict[str, str]):
        caminho.parent.mkdir(parents=True, exist_ok=True)
        self.caminho = caminho
        self.f = caminho.open("xb")
        self.lock = threading.Lock()
        self.warcinfo_id = f"<urn:uuid:{uuid.uuid4()}>"
        corpo = "".join(f"{k}: {v}\r\n" for k, v in info.items()).encode("utf-8")
        self._escrever({"WARC-Type": "warcinfo", "WARC-Record-ID": self.warcinfo_id, "WARC-Date": _warc_data(),
                        "WARC-Filename": caminho.name, "Content-Type": "application/warc-fields"}, corpo)

    def _escrever(self, cab: dict[str, str], bloco: bytes) -> tuple[int, int]:
        linhas = ["WARC/1.1"] + [f"{k}: {v}" for k, v in cab.items()] + [f"Content-Length: {len(bloco)}"]
        reg = ("\r\n".join(linhas) + "\r\n\r\n").encode("utf-8") + bloco + b"\r\n\r\n"
        pos = self.f.tell()
        self.f.write(gzip.compress(reg))
        self.f.flush()
        return pos, self.f.tell() - pos

    def gravar_troca(self, url: str, req_bloco: bytes, resp_bloco: bytes, payload: bytes, quando: str) -> tuple[int, int, str]:
        with self.lock:
            rid_req, rid_resp = f"<urn:uuid:{uuid.uuid4()}>", f"<urn:uuid:{uuid.uuid4()}>"
            self._escrever({"WARC-Type": "request", "WARC-Record-ID": rid_req, "WARC-Date": quando, "WARC-Target-URI": url,
                            "WARC-Warcinfo-ID": self.warcinfo_id, "WARC-Concurrent-To": rid_resp,
                            "Content-Type": "application/http;msgtype=request", "WARC-Block-Digest": sha1_b32(req_bloco)},
                           req_bloco)
            pos, tam = self._escrever({"WARC-Type": "response", "WARC-Record-ID": rid_resp, "WARC-Date": quando,
                                       "WARC-Target-URI": url, "WARC-Warcinfo-ID": self.warcinfo_id,
                                       "WARC-Concurrent-To": rid_req, "Content-Type": "application/http;msgtype=response",
                                       "WARC-Block-Digest": sha1_b32(resp_bloco), "WARC-Payload-Digest": sha1_b32(payload)},
                                      resp_bloco)
            return pos, tam, rid_resp

    def fechar(self) -> None:
        with contextlib.suppress(Exception):
            self.f.close()


def _warc_data(ts: float | None = None) -> str:
    d = datetime.fromtimestamp(ts, timezone.utc) if ts is not None else datetime.now(timezone.utc)
    return d.strftime("%Y-%m-%dT%H:%M:%SZ")


def ler_registro_warc(caminho: Path, pos: int, tam: int) -> tuple[dict[str, str], bytes]:
    with caminho.open("rb") as f:
        f.seek(pos)
        reg = gzip.decompress(f.read(tam))
    cab_b, _, resto = reg.partition(b"\r\n\r\n")
    cab = {}
    for linha in cab_b.decode("utf-8").split("\r\n")[1:]:
        k, _, v = linha.partition(":")
        cab[k.strip()] = v.strip()
    n = int(cab.get("Content-Length", "0"))
    return cab, resto[:n]


def payload_http(bloco: bytes) -> bytes:
    return bloco.partition(b"\r\n\r\n")[2]


def _bloco_requisicao(url: str, cab: dict[str, str]) -> bytes:
    p = urllib.parse.urlsplit(url)
    alvo = (p.path or "/") + (f"?{p.query}" if p.query else "")
    linhas = [f"GET {alvo} HTTP/1.1", f"Host: {p.netloc}"] + [f"{k}: {v}" for k, v in cab.items()]
    return ("\r\n".join(linhas) + "\r\n\r\n").encode("utf-8")


def _bloco_resposta(r: Resp) -> bytes:
    linhas = [f"HTTP/1.1 {r.status} {r.motivo}".rstrip()]
    for k, v in r.cabecalhos:
        if k.lower() in ("transfer-encoding", "content-length"):
            continue
        linhas.append(f"{k}: {v}")
    linhas.append(f"Content-Length: {len(r.corpo)}")
    return ("\r\n".join(linhas) + "\r\n\r\n").encode("utf-8", errors="replace") + r.corpo


class Coletor:
    """Um dominio, uma conexao por vez. Respeita robots.txt, intervalo minimo, Retry-After e regras de parada."""

    def __init__(self, fonte_id: str, dominio: str, ua: str, intervalo: float, abrir: Callable[..., Resp] = _abrir_padrao,
                 dormir: Callable[[float], None] = time.sleep, relogio: Callable[[], float] = time.monotonic,
                 warc: EscritorWarc | None = None, raiz: Path | None = None, imprimir: bool = False):
        self.fonte_id, self.dominio, self.ua = fonte_id, dominio, ua
        self.intervalo_base = float(intervalo)
        self.intervalo = float(intervalo)
        self.abrir, self.dormir, self.relogio, self.warc, self.raiz, self.imprimir = abrir, dormir, relogio, warc, raiz, imprimir
        self.ultimo: float | None = None
        self.robots: urllib.robotparser.RobotFileParser | None = None
        self.robots_status = "nao_lido"
        self.crawl_delay: float | None = None
        self.sitemaps_robots: list[str] = []
        self.bloqueios_seguidos = 0
        self.timeouts_seguidos = 0
        self.parado = ""
        self.capturas: list[dict] = []
        self.status = Counter()
        self.bytes_total = 0
        self.n_pedidos = 0

    def _esperar(self) -> None:
        if self.ultimo is not None:
            falta = self.intervalo - (self.relogio() - self.ultimo)
            if falta > 0:
                self.dormir(falta)
        self.ultimo = self.relogio()

    def _registrar(self, url: str, tipo: str, status: Any, motivo: str, r: Resp | None, ponteiro: tuple | None,
                   tentativa: int, segundos: float) -> dict:
        linha = {"quando_utc": agora_utc(), "fonte": self.fonte_id, "tipo": tipo, "url": url, "status": status,
                 "motivo": motivo, "bytes": len(r.corpo) if r else 0, "truncado": int(bool(r and r.truncado)),
                 "sha256_payload": sha256_bytes(r.corpo) if r else "", "tentativa": tentativa,
                 "segundos": round(segundos, 3), "warc_arquivo": "", "warc_posicao": "", "warc_tamanho": "", "warc_record_id": ""}
        if ponteiro:
            arq, pos, tam, rid = ponteiro
            linha.update(warc_arquivo=arq, warc_posicao=pos, warc_tamanho=tam, warc_record_id=rid)
        self.capturas.append(linha)
        return linha

    def _parar(self, motivo: str) -> None:
        if not self.parado:
            self.parado = motivo
            if self.imprimir:
                print(f"[{self.fonte_id}] PARADA: {motivo}", flush=True)

    def permitido(self, url: str) -> bool:
        if self.robots is None:
            return False
        return self.robots.can_fetch(self.ua, url)

    def carregar_robots(self, url_robots: str) -> None:
        r, _ = self.pedir(url_robots, "robots", checar_robots=False)
        rp = urllib.robotparser.RobotFileParser()
        if r is None:
            self.robots_status = "falha_rede"
            rp.parse(["User-agent: *", "Disallow: /"])
            self._parar("robots.txt inacessivel (sem rede ou erro): tratado como proibicao total")
        elif r.status == 200:
            self.robots_status = "200"
            rp.parse(r.corpo.decode("utf-8", errors="replace").splitlines())
        elif r.status in (401, 403):
            self.robots_status = str(r.status)
            rp.parse(["User-agent: *", "Disallow: /"])
            self._parar(f"robots.txt respondeu {r.status}: tratado como proibicao total")
        elif 400 <= r.status < 500:
            self.robots_status = f"{r.status}_sem_restricao"
            rp.parse(["User-agent: *", "Disallow:"])
        else:
            self.robots_status = str(r.status)
            rp.parse(["User-agent: *", "Disallow: /"])
            self._parar(f"robots.txt respondeu {r.status}: tratado como proibicao total")
        self.robots = rp
        cd = rp.crawl_delay(self.ua)
        self.crawl_delay = float(cd) if cd is not None else None
        if self.crawl_delay and self.crawl_delay > self.intervalo:
            self.intervalo = float(self.crawl_delay)
        self.sitemaps_robots = list(rp.site_maps() or [])

    def pedir(self, url: str, tipo: str, checar_robots: bool = True) -> tuple[Resp | None, dict | None]:
        """Devolve (resposta final, linha de captura da resposta final). Segue ate 5 redirecionamentos no mesmo host."""
        atual = url
        for _salto in range(MAX_REDIRECIONAMENTOS + 1):
            if self.parado:
                return None, None
            if checar_robots and not self.permitido(atual):
                return None, self._registrar(atual, tipo, "", "bloqueado_robots", None, None, 0, 0.0)
            r, linha = self._pedir_um(atual, tipo)
            if r is None or not (300 <= r.status < 400) or not r.cab("Location"):
                return r, linha
            prox = canonizar(urllib.parse.urljoin(atual, r.cab("Location")))
            if urllib.parse.urlsplit(prox).hostname != self.dominio:
                linha["motivo"] = f"redirecionamento_externo:{prox}"
                return r, linha
            atual = prox
        return None, self._registrar(atual, tipo, "", "redirecionamentos_demais", None, None, 0, 0.0)

    def _pedir_um(self, url: str, tipo: str) -> tuple[Resp | None, dict | None]:
        cab = {"User-Agent": self.ua, "Accept": "text/html,application/xml;q=0.9,*/*;q=0.5",
               "Accept-Encoding": "identity", "Accept-Language": "pt-BR,pt;q=0.9"}
        linha = None
        for k in range(1, TENTATIVAS + 1):
            if self.parado:
                return None, linha
            self._esperar()
            self.n_pedidos += 1
            t0 = time.monotonic()
            try:
                r = self.abrir(url, cab, TIMEOUT_S)
            except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError, OSError) as e:
                self.timeouts_seguidos += 1
                linha = self._registrar(url, tipo, "", f"erro_rede:{type(e).__name__}", None, None, k, time.monotonic() - t0)
                if self.timeouts_seguidos >= MAX_TIMEOUTS_SEGUIDOS:
                    self._parar(f"{MAX_TIMEOUTS_SEGUIDOS} timeouts ou falhas de rede seguidos")
                    return None, linha
                if k < TENTATIVAS:
                    self.dormir(min(60.0, 5.0 * 2 ** (k - 1)))
                continue
            self.timeouts_seguidos = 0
            self.status[r.status] += 1
            self.bytes_total += len(r.corpo)
            ponteiro = None
            if self.warc is not None:
                quando = _warc_data()
                pos, tam, rid = self.warc.gravar_troca(url, _bloco_requisicao(url, cab), _bloco_resposta(r), r.corpo, quando)
                arq = str(self.warc.caminho.relative_to(self.raiz)) if self.raiz else str(self.warc.caminho)
                ponteiro = (arq, pos, tam, rid)
            motivo = "ok" if 200 <= r.status < 300 else f"http_{r.status}"
            linha = self._registrar(url, tipo, r.status, motivo, r, ponteiro, k, time.monotonic() - t0)
            if self.imprimir and self.n_pedidos % 25 == 0:
                print(f"[{self.fonte_id}] {self.n_pedidos} pedidos; ultimo {r.status} {url}", flush=True)
            if r.status in (429, 403):
                self.bloqueios_seguidos += 1
                if self.bloqueios_seguidos >= MAX_BLOQUEIOS_SEGUIDOS:
                    self._parar(f"{MAX_BLOQUEIOS_SEGUIDOS} respostas 429/403 seguidas")
                    return r, linha
                if r.status == 403:
                    return r, linha
            else:
                self.bloqueios_seguidos = 0
            if r.status in (429, 500, 502, 503, 504) and k < TENTATIVAS:
                ra = r.cab("Retry-After").strip()
                espera = min(RETRY_AFTER_MAX_S, float(ra)) if ra.isdigit() else min(60.0, 5.0 * 2 ** (k - 1))
                self.dormir(espera)
                continue
            return r, linha
        return None, linha


# ----------------------------------------------------------------- analise de sitemaps e listagens

def _nome_local(tag: Any) -> str:
    return tag.split("}", 1)[-1] if isinstance(tag, str) else ""


def analisar_sitemap(dados: bytes) -> tuple[str, list[dict]]:
    if dados[:2] == b"\x1f\x8b":
        dados = gzip.decompress(dados)[:MAX_CORPO]
    try:
        from lxml import etree
        raiz = etree.fromstring(dados, parser=etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=False))
    except ImportError:  # pragma: no cover
        import xml.etree.ElementTree as etree
        raiz = etree.fromstring(dados)
    tipo = _nome_local(raiz.tag)
    itens = []
    for el in raiz:
        if not isinstance(el.tag, str):
            continue
        reg = {"loc": "", "lastmod": "", "news_title": "", "news_date": ""}
        for filho in el.iter():
            if not isinstance(filho.tag, str):
                continue
            nome = _nome_local(filho.tag)
            ns = filho.tag[1:].split("}", 1)[0] if filho.tag.startswith("{") else ""
            texto = (filho.text or "").strip()
            if "sitemap-news" in ns:
                if nome == "publication_date":
                    reg["news_date"] = texto
                elif nome == "title":
                    reg["news_title"] = texto
            elif "image" in ns or "video" in ns:
                continue
            elif nome == "loc" and not reg["loc"]:
                reg["loc"] = texto
            elif nome == "lastmod" and not reg["lastmod"]:
                reg["lastmod"] = texto
        if reg["loc"]:
            itens.append(reg)
    return tipo, itens


def _data_no_texto(texto: str) -> tuple[str, str, str]:
    """(bruta, iso_utc, origem) a partir de texto de listagem."""
    m = RE_DATA_HORA_BR.search(texto)
    if m:
        dd, mm, aa, hh, mi = m.groups()
        try:
            if hh is not None:
                d = datetime(int(aa), int(mm), int(dd), int(hh), int(mi), tzinfo=FUSO_BR)
                return m.group(0), d.astimezone(timezone.utc).isoformat(timespec="seconds"), "listagem_texto"
            d = datetime(int(aa), int(mm), int(dd), 12, 0, tzinfo=FUSO_BR)
            return m.group(0), d.astimezone(timezone.utc).isoformat(timespec="seconds"), "listagem_texto_dia"
        except ValueError:
            pass
    m = RE_RELATIVA.search(texto)
    if m:
        return m.group(0), "", "relativa"
    return "", "", "ausente"


def analisar_listagem(html: str, base: str, re_artigo: re.Pattern, re_paginas: re.Pattern | None,
                      min_hifens: int) -> tuple[list[dict], int | None]:
    from bs4 import BeautifulSoup
    try:
        sopa = BeautifulSoup(html, "lxml")
    except Exception:  # pragma: no cover
        sopa = BeautifulSoup(html, "html.parser")
    for t in sopa(["script", "style", "noscript", "template"]):
        t.decompose()

    def artigo(href: str) -> str:
        u = canonizar(urllib.parse.urljoin(base, href))
        return u if u and re_artigo.match(u) and slug_ok(u, min_hifens) else ""

    max_pag = None
    por_url: dict[str, dict] = {}
    for a in sopa.find_all("a", href=True):
        u_bruta = canonizar(urllib.parse.urljoin(base, a["href"]))
        if re_paginas is not None and u_bruta:
            m = re_paginas.search(u_bruta)
            if m:
                max_pag = max(max_pag or 0, int(m.group(1)))
        u = artigo(a["href"])
        if not u:
            continue
        texto = espaco(a.get_text(" ")) or espaco(a.get("title", "")) or espaco(a.get("aria-label", ""))
        reg = por_url.setdefault(u, {"url": u, "titulo": "", "data_bruta": "", "data_iso_utc": "", "data_origem": "ausente"})
        if texto and not RE_LINK_GENERICO.match(texto) and len(texto) > len(reg["titulo"]):
            reg["titulo"] = texto
        if PRIORIDADE_DATA[reg["data_origem"]] <= PRIORIDADE_DATA["listagem_texto"]:
            continue
        no = a
        for _ in range(6):
            links = {artigo(x["href"]) for x in no.find_all("a", href=True)} - {""} if hasattr(no, "find_all") else set()
            if len(links) > 1:
                break
            achado = None
            tempo = no.find("time") if hasattr(no, "find") else None
            if no.name == "time":
                tempo = no
            if tempo is not None and tempo.get("datetime"):
                iso, _ = para_utc(tempo["datetime"])
                if iso:
                    achado = (tempo["datetime"], iso, "listagem_time")
            if achado is None:
                bruta, iso, origem = _data_no_texto(espaco(no.get_text(" "))[:600])
                if origem != "ausente":
                    achado = (bruta, iso, origem)
            if achado is not None:
                if PRIORIDADE_DATA[achado[2]] < PRIORIDADE_DATA[reg["data_origem"]]:
                    reg["data_bruta"], reg["data_iso_utc"], reg["data_origem"] = achado
                break
            if no.parent is None:
                break
            no = no.parent
    return list(por_url.values()), max_pag


# ----------------------------------------------------------------- CD01 e casamento (regras da CD07a/N8d)

def detectar_coluna_ticker(df: pd.DataFrame) -> str:
    melhores = []
    for c in df.columns:
        vals = [str(v).strip().upper() for v in df[c].dropna().tolist() if str(v).strip()]
        if not vals:
            continue
        frac = sum(1 for v in vals if RE_TICKER_FORMA.match(v)) / len(vals)
        if frac >= 0.9:
            prefer = 1 if re.search(r"ticker|codigo|cod_neg|negociacao|^fii$", str(c), re.I) else 0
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
    ambiguos = 0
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
                ambiguos += 1
    return {"tickers": tickers, "nomes": nomes, "sha256": shas, "nomes_ambiguos_excluidos": ambiguos,
            "colunas": {"cadastro_ticker": col_t, "denominacoes_ticker": col_dt, "denominacoes_nome": col_dn}}


class Casador:
    def __init__(self, tickers: Iterable[str], nomes: Iterable[tuple[str, str]] = ()):
        ts = sorted({t.upper() for t in tickers}, key=lambda x: (-len(x), x))
        if not ts:
            raise ValueError("Lista de tickers vazia")
        self.conj = set(ts)
        self.re_ticker = re.compile(r"(?<![A-Za-z0-9])(" + "|".join(re.escape(t) for t in ts) + r")(?![A-Za-z0-9])", re.I)
        self.nomes = [(t, " " + n + " ") for t, n in nomes]

    def tickers(self, texto: str) -> list[str]:
        return sorted({m.group(1).upper() for m in self.re_ticker.finditer(texto or "")})

    def tickers_fora(self, texto: str) -> list[str]:
        return sorted({m.group(1).upper() for m in RE_TICKER_SOLTO.finditer(texto or "")} - self.conj)

    def nomes_com_contexto(self, titulo: str) -> list[str]:
        """Nome do fundo so conta com contexto de FII no proprio titulo (regra da N8d)."""
        if not (termo_fii(titulo) or RE_FUNDO.search(titulo or "") or self.tickers(titulo)):
            return []
        alvo = " " + normalizar(titulo) + " "
        return sorted({t for t, n in self.nomes if n in alvo})


def termo_fii(texto: str) -> bool:
    return bool(RE_FII_TEXTO.search(texto or "") or RE_FII_SIGLA.search(texto or ""))


def termo_fii_url(url: str) -> bool:
    return bool(RE_FII_URL.search(urllib.parse.urlsplit(url or "").path.lower()))


def opiniao_url(url: str) -> bool:
    return bool(RE_OPINIAO_URL.search(urllib.parse.urlsplit(url or "").path.lower()))


# ----------------------------------------------------------------- fase 1 por fonte

class Indice:
    """Itens descobertos por URL canonica; guarda a melhor data e o titulo mais completo."""

    def __init__(self):
        self.itens: dict[str, dict] = {}
        self.lock = threading.Lock()

    def registrar(self, fonte: str, origem: str, item: dict, captura: dict | None, tema_fii: bool) -> bool:
        with self.lock:
            u = item["url"]
            reg = self.itens.get(u)
            novo = reg is None
            if novo:
                reg = {"url": u, "fonte": fonte, "dominio": urllib.parse.urlsplit(u).hostname or "", "titulo": "",
                       "data_bruta": "", "data_iso_utc": "", "data_origem": "ausente", "origens": set(),
                       "tema_fii_listagem": 0, "n_descobertas": 0, "primeira_captura": captura or {}}
                self.itens[u] = reg
            reg["n_descobertas"] += 1
            reg["origens"].add(origem)
            if tema_fii:
                reg["tema_fii_listagem"] = 1
            if item.get("titulo") and len(item["titulo"]) > len(reg["titulo"]):
                reg["titulo"] = item["titulo"]
            if PRIORIDADE_DATA.get(item.get("data_origem", "ausente"), 9) < PRIORIDADE_DATA[reg["data_origem"]]:
                reg["data_bruta"], reg["data_iso_utc"], reg["data_origem"] = (item.get("data_bruta", ""),
                                                                              item.get("data_iso_utc", ""), item["data_origem"])
            return novo


def _item_sitemap(reg: dict) -> dict:
    u = canonizar(reg["loc"])
    out = {"url": u, "titulo": reg.get("news_title", ""), "data_bruta": "", "data_iso_utc": "", "data_origem": "ausente"}
    m = RE_DATA_URL.search(urllib.parse.urlsplit(u).path)
    if reg.get("news_date"):
        iso, _ = para_utc(reg["news_date"])
        if iso:
            out.update(data_bruta=reg["news_date"], data_iso_utc=iso, data_origem="sitemap_news")
    if out["data_origem"] == "ausente" and m:
        d = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), 12, 0, tzinfo=FUSO_BR)
        out.update(data_bruta=m.group(0), data_iso_utc=d.astimezone(timezone.utc).isoformat(timespec="seconds"), data_origem="url")
    if out["data_origem"] == "ausente" and reg.get("lastmod"):
        iso, _ = para_utc(reg["lastmod"])
        if iso:
            out.update(data_bruta=reg["lastmod"], data_iso_utc=iso, data_origem="sitemap_lastmod")
    return out


def relevante_url(url: str, casador: Casador) -> bool:
    caminho = urllib.parse.urlsplit(url).path
    return bool(casador.tickers(caminho) or termo_fii_url(url))


def executar_fonte(fonte: dict, coletor: Coletor, indice: Indice, casador: Casador, write: bool) -> dict:
    res = {"fonte": fonte["id"], "listagens": [], "sitemaps": [], "bytes_listagens": [], "gzip_razao": []}
    coletor.carregar_robots(f"https://{fonte['dominio']}/robots.txt")
    if coletor.parado:
        return res
    for lst in fonte["listagens"]:
        info = {"nome": lst["nome"], "paginas_lidas": 0, "paginas_detectadas": None, "itens_pagina1": 0, "itens_novos": 0,
                "parou_por": "", "amostra": []}
        n, sem_novidade = 1, 0
        while True:
            url = lst["url"] if n == 1 else lst["pagina"].format(url=lst["url"], n=n)
            r, cap = coletor.pedir(url, "listagem")
            if r is None:
                info["parou_por"] = (cap or {}).get("motivo", "") or coletor.parado or "sem_resposta"
                break
            if r.status != 200:
                info["parou_por"] = f"http_{r.status}"
                break
            info["paginas_lidas"] += 1
            res["bytes_listagens"].append(len(r.corpo))
            if len(res["gzip_razao"]) < 5 and r.corpo:
                res["gzip_razao"].append(len(gzip.compress(r.corpo)) / len(r.corpo))
            itens, maxp = analisar_listagem(r.corpo.decode("utf-8", errors="replace"), url, lst["_re_artigo"],
                                            lst.get("_re_paginas"), lst["min_hifens"])
            if maxp:
                info["paginas_detectadas"] = max(info["paginas_detectadas"] or 0, maxp)
            if n == 1:
                info["itens_pagina1"] = len(itens)
                info["amostra"] = itens[:5]
            novos = sum(indice.registrar(fonte["id"], f"listagem:{lst['nome']}", it, cap, bool(lst["tema_fii"])) for it in itens)
            info["itens_novos"] += novos
            sem_novidade = sem_novidade + 1 if novos == 0 else 0
            if not itens:
                info["parou_por"] = "pagina_sem_itens"
                break
            if sem_novidade >= PAGINAS_SEM_NOVIDADE:
                info["parou_por"] = f"{PAGINAS_SEM_NOVIDADE}_paginas_sem_itens_novos"
                break
            if not write:
                info["parou_por"] = "previa_so_pagina_1"
                break
            n += 1
            if n > int(lst["max_paginas"]):
                info["parou_por"] = "max_paginas"
                break
            if info["paginas_detectadas"] and n > info["paginas_detectadas"] + 1:
                info["parou_por"] = "ultima_pagina_detectada"
                break
        res["listagens"].append(info)
    for sm in fonte["sitemaps"]:
        info = {"nome": sm["nome"], "tipo": "", "filhos_total": 0, "filhos_escolhidos": 0, "filhos_lidos": 0,
                "urls_lidas": 0, "urls_artigo": 0, "urls_relevantes": 0, "outros_prefixos": [], "parou_por": "",
                "relevantes_por_filho_lido": []}
        r, cap = coletor.pedir(sm["url"], "sitemap")
        if r is None or r.status != 200:
            info["parou_por"] = (cap or {}).get("motivo", "") if r is None else f"http_{r.status}"
            res["sitemaps"].append(info)
            continue
        try:
            tipo, regs = analisar_sitemap(r.corpo)
        except Exception as e:
            info["parou_por"] = f"xml_invalido:{type(e).__name__}"
            res["sitemaps"].append(info)
            continue
        info["tipo"] = tipo
        alvos = [(cap, regs)] if tipo == "urlset" else []
        if tipo == "sitemapindex":
            filhos = [x["loc"] for x in regs]
            escolhidos = [u for u in filhos if sm.get("_re_filhos") is None or sm["_re_filhos"].search(u)]
            outros = Counter(re.sub(r"\d+", "#", slug_de(u) or u.rsplit("/", 1)[-1]) for u in filhos if u not in escolhidos)
            info.update(filhos_total=len(filhos), filhos_escolhidos=len(escolhidos), outros_prefixos=outros.most_common(10))
            if not write:
                escolhidos = list(dict.fromkeys([escolhidos[0], escolhidos[-1]])) if escolhidos else []
            for u in escolhidos:
                r2, cap2 = coletor.pedir(canonizar(u), "sitemap")
                if r2 is None or r2.status != 200:
                    info["parou_por"] = coletor.parado or f"filho_{'sem_resposta' if r2 is None else r2.status}"
                    if coletor.parado:
                        break
                    continue
                try:
                    t2, regs2 = analisar_sitemap(r2.corpo)
                except Exception:
                    continue
                info["filhos_lidos"] += 1
                alvos.append((cap2, regs2 if t2 == "urlset" else []))
        for cap_x, regs_x in alvos:
            relevantes = 0
            for reg in regs_x:
                info["urls_lidas"] += 1
                it = _item_sitemap(reg)
                if not it["url"] or not sm["_re_artigo"].match(it["url"]) or not slug_ok(it["url"], sm["min_hifens"]):
                    continue
                info["urls_artigo"] += 1
                if sm["relevancia"] == "fii" and not relevante_url(it["url"], casador):
                    continue
                relevantes += 1
                indice.registrar(fonte["id"], f"sitemap:{sm['nome']}", it, cap_x, False)
            info["urls_relevantes"] += relevantes
            info["relevantes_por_filho_lido"].append(relevantes)
        res["sitemaps"].append(info)
    return res


# ----------------------------------------------------------------- tabelas de saida

CAMPOS_INDICE = ["url", "fonte", "dominio", "secao", "slug", "titulo", "data_bruta", "data_origem", "data_iso_utc",
                 "data_local", "data_e_publicacao", "janela", "fiis", "tickers_titulo", "tickers_url", "fiis_por_nome",
                 "tickers_fora_u0", "termo_fii_titulo", "termo_fii_url", "tema_fii_listagem", "relevante", "opiniao_url",
                 "origens", "n_descobertas", "warc_arquivo", "warc_posicao", "warc_tamanho", "sha256_pagina_descoberta",
                 "capturado_em_utc"]
CAMPOS_CAPTURAS = ["quando_utc", "fonte", "tipo", "url", "status", "motivo", "bytes", "truncado", "sha256_payload",
                   "tentativa", "segundos", "warc_arquivo", "warc_posicao", "warc_tamanho", "warc_record_id"]
CAMPOS_FONTES = ["fonte", "dominio", "robots_status", "crawl_delay_s", "intervalo_usado_s", "pedidos", "status_http",
                 "parada", "itens_indice", "itens_relevantes", "itens_com_fii", "itens_setoriais", "data_publicacao_min",
                 "data_publicacao_max", "datas_por_origem", "bytes_baixados"]
CAMPOS_COBERTURA = ["FII", "n_noticias_indice", "n_sem_data_publicacao", "n_noticias_por_fonte", "n_fnet_familias",
                    "total_conjunto", "meta",
                    "atinge_meta", "falta_para_meta", "semanas_elegiveis", "semanas_com_noticia_indice",
                    "frac_semanas_com_noticia", "primeira_noticia", "ultima_noticia"]


def montar_indice(indice: Indice, casador: Casador) -> list[dict]:
    linhas = []
    for u, reg in indice.itens.items():
        titulo = reg["titulo"]
        caminho = urllib.parse.urlsplit(u).path
        t_tit, t_url = casador.tickers(titulo), casador.tickers(caminho)
        por_nome = [t for t in casador.nomes_com_contexto(titulo) if t not in t_tit and t not in t_url]
        fiis = sorted(set(t_tit) | set(t_url) | set(por_nome))
        dl = data_local_de(reg["data_iso_utc"])
        tf_t, tf_u = termo_fii(titulo), termo_fii_url(u)
        cap = reg["primeira_captura"] or {}
        linhas.append({
            "url": u, "fonte": reg["fonte"], "dominio": reg["dominio"], "secao": secao_de(u), "slug": slug_de(u),
            "titulo": titulo, "data_bruta": reg["data_bruta"], "data_origem": reg["data_origem"],
            "data_iso_utc": reg["data_iso_utc"], "data_local": dl,
            "data_e_publicacao": int(reg["data_origem"] in DATAS_PUBLICACAO), "janela": na_janela(dl),
            "fiis": ";".join(fiis), "tickers_titulo": ";".join(t_tit), "tickers_url": ";".join(t_url),
            "fiis_por_nome": ";".join(por_nome), "tickers_fora_u0": ";".join(casador.tickers_fora(titulo + " " + caminho)),
            "termo_fii_titulo": int(tf_t), "termo_fii_url": int(tf_u), "tema_fii_listagem": reg["tema_fii_listagem"],
            "relevante": int(bool(reg["tema_fii_listagem"] or fiis or tf_t or tf_u)), "opiniao_url": int(opiniao_url(u)),
            "origens": ";".join(sorted(reg["origens"])), "n_descobertas": reg["n_descobertas"],
            "warc_arquivo": cap.get("warc_arquivo", ""), "warc_posicao": cap.get("warc_posicao", ""),
            "warc_tamanho": cap.get("warc_tamanho", ""), "sha256_pagina_descoberta": cap.get("sha256_payload", ""),
            "capturado_em_utc": cap.get("quando_utc", "")})
    linhas.sort(key=lambda x: (x["fonte"], x["data_local"] or "0000", x["url"]), reverse=False)
    return linhas


def contar_fnet(raiz: Path, cd05_rel: str, cd04_rel: str) -> tuple[dict[str, int] | None, dict]:
    p_sel = raiz / cd05_rel / "cd05_documentos_selecao.parquet"
    p_lig = raiz / cd04_rel / "cd04_documento_fii.parquet"
    info = {"cd05": str(p_sel.relative_to(raiz)), "cd04": str(p_lig.relative_to(raiz)), "situacao": ""}
    if not p_sel.exists() or not p_lig.exists():
        info["situacao"] = "ausente: FNET nao contado"
        return None, info
    try:
        sel = pd.read_parquet(p_sel, columns=["id", "grupo", "uso", "familia_id", "available_at"])
        lig = pd.read_parquet(p_lig, columns=["id", "FII"])
    except Exception as e:
        info["situacao"] = f"erro de leitura ({type(e).__name__}: {e}): FNET nao contado"
        return None, info
    info["sha256"] = {p_sel.name: sha256_arquivo(p_sel), p_lig.name: sha256_arquivo(p_lig)}
    m = sel.merge(lig, on="id", how="inner")
    m = m[m["grupo"].isin(GRUPOS_FNET_META) & m["uso"].isin(USOS_FNET_META)].copy()
    datas = pd.to_datetime(m["available_at"], utc=True, errors="coerce").dt.tz_convert(FUSO_BR).dt.date
    m = m[[(d is not None and not pd.isna(d) and JANELA[0] <= d <= JANELA[1]) for d in datas]]
    n = m.groupby("FII")["familia_id"].nunique()
    info["situacao"] = "ok"
    info["fiis_com_fnet"] = int(len(n))
    return {str(k): int(v) for k, v in n.items()}, info


def semanas_elegiveis(raiz: Path, painel_rel: str) -> tuple[dict[str, set] | None, dict]:
    p = raiz / painel_rel
    info = {"painel": painel_rel, "situacao": ""}
    if not p.exists():
        info["situacao"] = "ausente: cobertura semanal nao calculada"
        return None, info
    try:
        df = pd.read_parquet(p, columns=["FII", "week", "elegivel__U0_26_13"])
    except Exception as e:
        info["situacao"] = f"erro de leitura ({type(e).__name__}: {e}): cobertura semanal nao calculada"
        return None, info
    info["sha256"] = sha256_arquivo(p)
    df = df[df["elegivel__U0_26_13"].astype("boolean").fillna(False)]
    semanas = pd.to_datetime(df["week"], errors="coerce").dt.date
    out: dict[str, set] = defaultdict(set)
    for f, s in zip(df["FII"].astype(str).str.upper(), semanas):
        if s is not None and not pd.isna(s):
            out[f].add(s)
    info["situacao"] = "ok"
    return dict(out), info


def montar_cobertura(linhas: list[dict], tickers: list[str], fnet: dict | None, semanas: dict | None, meta: int) -> list[dict]:
    """Conta noticias por FII dentro da janela do painel. Noticia com data de publicacao conhecida fora da janela
    nao conta; sem data de publicacao (so data de modificacao ou relativa) conta e fica marcada em n_sem_data_publicacao,
    ate a fase 2 trazer a data da propria pagina."""
    por_fii: dict[str, list[dict]] = defaultdict(list)
    for x in linhas:
        if x["data_e_publicacao"] and x["janela"] in ("antes", "depois"):
            continue
        for f in filter(None, x["fiis"].split(";")):
            por_fii[f].append(x)
    out = []
    for f in tickers:
        itens = por_fii.get(f, [])
        n = len(itens)
        nf = (fnet or {}).get(f, 0) if fnet is not None else None
        total = n + (nf or 0)
        dpub = sorted(x["data_local"] for x in itens if x["data_e_publicacao"] and x["data_local"])
        elig = (semanas or {}).get(f, set()) if semanas is not None else None
        com = {semana_wfri(date.fromisoformat(d)) for d in dpub} & elig if elig is not None else None
        out.append({"FII": f, "n_noticias_indice": n,
                    "n_sem_data_publicacao": sum(1 for x in itens if not x["data_e_publicacao"]),
                    "n_noticias_por_fonte": json.dumps(dict(Counter(x["fonte"] for x in itens)), sort_keys=True),
                    "n_fnet_familias": "" if nf is None else nf, "total_conjunto": total, "meta": meta,
                    "atinge_meta": int(total >= meta), "falta_para_meta": max(0, meta - total),
                    "semanas_elegiveis": "" if elig is None else len(elig),
                    "semanas_com_noticia_indice": "" if com is None else len(com),
                    "frac_semanas_com_noticia": "" if not elig else round(len(com) / len(elig), 4),
                    "primeira_noticia": dpub[0] if dpub else "", "ultima_noticia": dpub[-1] if dpub else ""})
    return out


def resumo_fonte(fonte: dict, col: Coletor, linhas: list[dict]) -> dict:
    meus = [x for x in linhas if x["fonte"] == fonte["id"]]
    pub = sorted(x["data_local"] for x in meus if x["data_e_publicacao"] and x["data_local"])
    return {"fonte": fonte["id"], "dominio": fonte["dominio"], "robots_status": col.robots_status,
            "crawl_delay_s": "" if col.crawl_delay is None else col.crawl_delay, "intervalo_usado_s": col.intervalo,
            "pedidos": col.n_pedidos, "status_http": json.dumps({str(k): v for k, v in sorted(col.status.items())}),
            "parada": col.parado, "itens_indice": len(meus), "itens_relevantes": sum(x["relevante"] for x in meus),
            "itens_com_fii": sum(1 for x in meus if x["fiis"]),
            "itens_setoriais": sum(1 for x in meus if x["relevante"] and not x["fiis"]),
            "data_publicacao_min": pub[0] if pub else "", "data_publicacao_max": pub[-1] if pub else "",
            "datas_por_origem": json.dumps(dict(Counter(x["data_origem"] for x in meus)), sort_keys=True),
            "bytes_baixados": col.bytes_total}


# ----------------------------------------------------------------- execucao

def _fontes_escolhidas(cfg: dict, filtro: str | None) -> list[dict]:
    ativos = [f for f in cfg["fontes"] if f.get("ativo", True)]
    if not filtro:
        return ativos
    pedidos = [x.strip() for x in filtro.split(",") if x.strip()]
    desconhecidas = set(pedidos) - {f["id"] for f in cfg["fontes"]}
    if desconhecidas:
        raise SystemExit(f"Fontes desconhecidas: {sorted(desconhecidas)}")
    return [f for f in cfg["fontes"] if f["id"] in pedidos]


def executar_indexar(a: argparse.Namespace, abrir: Callable[..., Resp] = _abrir_padrao,
                     dormir: Callable[[float], None] = time.sleep, relogio: Callable[[], float] = time.monotonic) -> int:
    raiz = Path(a.root).resolve()
    cfg_p = raiz / a.config
    cfg = ler_config(cfg_p)
    falhas = conferir_exemplos(cfg)
    if falhas:
        raise SystemExit("Padroes da configuracao nao conferem com os exemplos:\n  " + "\n  ".join(falhas))
    contato = str(cfg.get("contato") or "").strip()
    if not RE_EMAIL.match(contato):
        raise SystemExit(f"Preencha 'contato' em {a.config} com o e-mail que vai na identificacao do coletor. "
                         "Nenhum pedido foi feito.")
    fontes = _fontes_escolhidas(cfg, a.fontes)
    destino = raiz / (a.output_dir or SAIDA_PADRAO)
    if a.write and destino.exists():
        raise SystemExit(f"Saida existente, sem sobrescrita: {destino}. Use --output-dir com um nome novo. Nenhum pedido foi feito.")
    cd01 = ler_cd01(raiz, a.cd01)
    casador = Casador(cd01["tickers"], cd01["nomes"])
    ua = montar_ua(contato)
    intervalo = float(cfg["intervalo_min_s"])
    carimbo = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    indice = Indice()
    coletores, escritores = {}, []
    info_warc = {"software": f"{VERSAO} {REVISAO_SCRIPT}", "format": "WARC File Format 1.1", "conformsTo": "ISO 28500",
                 "description": "CD07b fase 1: listagens e sitemaps (indice de manchetes)", "robots": "respeitado (E7a)",
                 "python": platform.python_version()}
    for f in fontes:
        w = None
        if a.write:
            caminho = raiz / a.raw_dir / f["dominio"] / carimbo[:8] / f"cd07b_fase1_{carimbo}.warc.gz"
            w = EscritorWarc(caminho, dict(info_warc, operator=f"contato_sha256={sha256_bytes(contato.encode())}"))
            escritores.append(w)
        coletores[f["id"]] = Coletor(f["id"], f["dominio"], ua, intervalo, abrir=abrir, dormir=dormir, relogio=relogio,
                                     warc=w, raiz=raiz, imprimir=bool(a.write))
    t0 = time.monotonic()
    resultados: dict[str, dict] = {}
    try:
        with ThreadPoolExecutor(max_workers=max(1, len(fontes))) as ex:
            futuros = {f["id"]: ex.submit(executar_fonte, f, coletores[f["id"]], indice, casador, bool(a.write)) for f in fontes}
            for fid, fu in futuros.items():
                resultados[fid] = fu.result()
    finally:
        for w in escritores:
            w.fechar()
    segundos = time.monotonic() - t0
    linhas = montar_indice(indice, casador)
    if not a.write:
        imprimir_previa(fontes, coletores, resultados, linhas, intervalo)
        return 0
    fnet, info_fnet = contar_fnet(raiz, a.cd05, a.cd04)
    semanas, info_painel = semanas_elegiveis(raiz, a.painel)
    cobertura = montar_cobertura(linhas, cd01["tickers"], fnet, semanas, int(a.meta))
    capturas = [c for f in fontes for c in coletores[f["id"]].capturas]
    resumo_f = [resumo_fonte(f, coletores[f["id"]], linhas) for f in fontes]
    arquivos = {"cd07b_indice.csv": csv_bytes(linhas, CAMPOS_INDICE),
                "cd07b_capturas.csv": csv_bytes(capturas, CAMPOS_CAPTURAS),
                "cd07b_fontes_resumo.csv": csv_bytes(resumo_f, CAMPOS_FONTES),
                "cd07b_cobertura_fii.csv": csv_bytes(cobertura, CAMPOS_COBERTURA)}
    parquet_ok = parquet_disponivel()
    if parquet_ok:
        buf = io.BytesIO()
        pd.DataFrame(linhas, columns=CAMPOS_INDICE).astype(str).to_parquet(buf, index=False)
        arquivos["cd07b_indice.parquet"] = buf.getvalue()
    texto = texto_resumo(fontes, coletores, resultados, linhas, cobertura, info_fnet, info_painel, int(a.meta), segundos)
    arquivos["cd07b_resumo.txt"] = texto.encode("utf-8")
    warcs = {}
    for w in escritores:
        warcs[str(w.caminho.relative_to(raiz))] = sha256_arquivo(w.caminho)
    manifesto = {"versao": VERSAO, "revisao_script": REVISAO_SCRIPT, "fase": 1, "criado_em_utc": agora_utc(),
                 "script_sha256": sha256_arquivo(Path(__file__).resolve()), "config": a.config,
                 "config_sha256": sha256_arquivo(cfg_p), "contato_sha256": sha256_bytes(contato.encode()),
                 "user_agent_token": UA_TOKEN, "fontes": [f["id"] for f in fontes], "intervalo_min_s": intervalo,
                 "janela": [JANELA[0].isoformat(), JANELA[1].isoformat()], "meta_documentos_por_fii": int(a.meta),
                 "cd01": {"pasta": a.cd01, "sha256": cd01["sha256"], "n_tickers": len(cd01["tickers"]),
                          "n_nomes": len(cd01["nomes"]), "nomes_ambiguos_excluidos": cd01["nomes_ambiguos_excluidos"]},
                 "fnet": info_fnet, "painel": info_painel, "warc_sha256": warcs, "parquet_indice": parquet_ok,
                 "ambiente": {"python": platform.python_version(), "pandas": versao_pacote("pandas"),
                              "beautifulsoup4": versao_pacote("beautifulsoup4"), "lxml": versao_pacote("lxml"),
                              "pyarrow": versao_pacote("pyarrow"), "PyYAML": versao_pacote("PyYAML")},
                 "segundos": round(segundos, 1),
                 "paradas": {f["id"]: coletores[f["id"]].parado for f in fontes if coletores[f["id"]].parado}}
    pub = publicar(raiz, a.output_dir or SAIDA_PADRAO, arquivos, manifesto, "cd07b_manifesto.json")
    print(texto)
    print(f"Publicado em {pub.relative_to(raiz)}")
    return 0


def imprimir_previa(fontes: list[dict], coletores: dict, resultados: dict, linhas: list[dict], intervalo: float) -> None:
    print("=" * 78)
    print(f"PREVIA {VERSAO} {REVISAO_SCRIPT} (fase 1): nada foi gravado; poucos pedidos por portal")
    print("=" * 78)
    tempo_total = 0.0
    n_fase2 = 0
    tam_pag, razoes = [], []
    for f in fontes:
        col, res = coletores[f["id"]], resultados.get(f["id"], {})
        print(f"\n[{f['id']}] {f['dominio']}")
        print(f"  robots.txt: {col.robots_status}; Crawl-delay: {col.crawl_delay}; intervalo usado: {col.intervalo:.0f} s; "
              f"sitemaps declarados: {len(col.sitemaps_robots)}")
        if col.parado:
            print(f"  PARADA: {col.parado}")
        pedidos_write = 1
        est_itens = 0
        for info in res.get("listagens", []):
            pd_ = info["paginas_detectadas"] or 1
            pedidos_write += pd_
            est = pd_ * info["itens_pagina1"]
            est_itens += est
            print(f"  listagem {info['nome']}: {info['itens_pagina1']} noticias na pagina 1; ultima pagina detectada: "
                  f"{info['paginas_detectadas']}; estimativa: ~{est} noticias em {pd_} paginas ({info['parou_por']})")
            for it in info["amostra"][:3]:
                print(f"    - {it['titulo'][:70]!r} | {it['data_origem']}: {it['data_bruta']} | {it['url']}")
        for info in res.get("sitemaps", []):
            lidos = info["relevantes_por_filho_lido"]
            media = sum(lidos) / len(lidos) if lidos else 0
            filhos = info["filhos_escolhidos"] if info["tipo"] == "sitemapindex" else 1
            pedidos_write += 1 + (filhos if info["tipo"] == "sitemapindex" else 0)
            est = round(media * filhos)
            est_itens += est
            print(f"  sitemap {info['nome']}: tipo {info['tipo'] or '?'}; filhos {info['filhos_escolhidos']} de "
                  f"{info['filhos_total']}; relevantes por filho lido: {lidos}; estimativa: ~{est} URLs de FII "
                  f"{('(' + info['parou_por'] + ')') if info['parou_por'] else ''}")
            if info["outros_prefixos"]:
                print(f"    filhos fora do filtro (modelo: n): {info['outros_prefixos'][:6]}")
        horas = pedidos_write * col.intervalo / 3600
        tempo_total = max(tempo_total, horas)
        n_fase2 += est_itens
        tam_pag += res.get("bytes_listagens", [])
        razoes += res.get("gzip_razao", [])
        print(f"  fase 1 com --write: ~{pedidos_write} pedidos, ~{horas:.1f} h neste dominio")
    media_pag = sum(tam_pag) / len(tam_pag) if tam_pag else 150_000
    razao = sum(razoes) / len(razoes) if razoes else 0.25
    print("\nTOTAL")
    print(f"  fase 1 (--write): ~{tempo_total:.1f} h (dominios em paralelo, uma conexao por dominio)")
    print(f"  fase 2 (textos, proxima revisao): ate ~{n_fase2} noticias (limite superior: listagens e sitemaps se sobrepoem); "
          f"~{n_fase2 * intervalo / 3600 / max(1, len(fontes)):.0f} h por dominio em media; "
          f"~{n_fase2 * media_pag * razao / 1024 ** 3:.1f} GB de WARC (pagina media {media_pag / 1024:.0f} KB, "
          f"compressao {razao:.2f})")
    rel = [x for x in linhas if x["relevante"]]
    print(f"  amostra desta previa: {len(linhas)} URLs, {len(rel)} relevantes, {sum(1 for x in rel if x['fiis'])} com FII")
    print("\nPara gravar a fase 1: python scripts/cd07b_coletar_portais.py indexar --write")


def texto_resumo(fontes, coletores, resultados, linhas, cobertura, info_fnet, info_painel, meta, segundos) -> str:
    out = [f"{VERSAO} {REVISAO_SCRIPT} - fase 1 (indice de manchetes) - {agora_utc()}", f"duracao: {segundos / 3600:.2f} h", ""]
    for f in fontes:
        col, res = coletores[f["id"]], resultados.get(f["id"], {})
        meus = [x for x in linhas if x["fonte"] == f["id"]]
        out.append(f"[{f['id']}] pedidos {col.n_pedidos}; status {dict(col.status)}; robots {col.robots_status}; "
                   f"intervalo {col.intervalo:.0f} s; parada: {col.parado or 'nao'}")
        for info in res.get("listagens", []):
            out.append(f"  listagem {info['nome']}: {info['paginas_lidas']} paginas; {info['itens_novos']} URLs novas; "
                       f"parou por {info['parou_por']}")
        for info in res.get("sitemaps", []):
            out.append(f"  sitemap {info['nome']}: {info['filhos_lidos']} filhos lidos; {info['urls_lidas']} URLs; "
                       f"{info['urls_artigo']} de artigo; {info['urls_relevantes']} relevantes; {info['parou_por']}")
        anos = Counter(x["data_local"][:4] for x in meus if x["data_e_publicacao"] and x["data_local"])
        out.append(f"  indice: {len(meus)} URLs; relevantes {sum(x['relevante'] for x in meus)}; com FII "
                   f"{sum(1 for x in meus if x['fiis'])}; datas de publicacao por ano: {dict(sorted(anos.items()))}")
        out.append(f"  origem das datas: {dict(Counter(x['data_origem'] for x in meus))}")
    com = [c for c in cobertura if c["n_noticias_indice"]]
    atinge = [c for c in cobertura if c["atinge_meta"]]
    out += ["", f"FNET: {info_fnet.get('situacao')}; painel: {info_painel.get('situacao')}",
            f"FIIs com ao menos 1 noticia no indice: {len(com)} de {len(cobertura)}",
            f"FIIs que atingem a meta de {meta} documentos (indice + FNET): {len(atinge)} de {len(cobertura)}"]
    ns = sorted((c["n_noticias_indice"] for c in cobertura), reverse=True)
    if ns:
        out.append(f"noticias por FII no indice: mediana {ns[len(ns) // 2]}; maximo {ns[0]}")
    fr = [c["frac_semanas_com_noticia"] for c in cobertura if c["frac_semanas_com_noticia"] != ""]
    if fr:
        acima = sum(1 for v in fr if v >= 0.25)
        out.append(f"V-N1 preliminar (so manchetes, data de publicacao declarada): {acima} de {len(fr)} FIIs com noticia em "
                   f">= 25% das semanas elegiveis")
    out += ["", "Portao G1: ver cd07b_cobertura_fii.csv e cd07b_fontes_resumo.csv antes da fase 2."]
    return "\n".join(out) + "\n"


def publicar(raiz: Path, destino_rel: str, arquivos: dict[str, bytes], manifesto: dict, nome_manifesto: str) -> Path:
    destino = (raiz / destino_rel).resolve()
    if not str(destino).startswith(str(raiz.resolve()) + os.sep):
        raise ValueError("Destino fora da raiz do projeto")
    if destino.exists():
        raise FileExistsError(f"Saida existente, sem sobrescrita: {destino}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=".cd07b_tmp_", dir=destino.parent))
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

class _Falso:
    """Servidor falso: url -> (status, cabecalhos, corpo) | funcao(n) -> idem | excecao."""

    def __init__(self, rotas: dict[str, Any]):
        self.rotas, self.chamadas = rotas, Counter()
        self.cabecalhos_vistos: list[dict] = []

    def __call__(self, url: str, cab: dict, timeout: float) -> Resp:
        self.chamadas[url] += 1
        self.cabecalhos_vistos.append(dict(cab))
        alvo = self.rotas.get(url)
        if alvo is None:
            return Resp(404, "Not Found", [("Content-Type", "text/html")], b"nao encontrado")
        if callable(alvo):
            alvo = alvo(self.chamadas[url])
        if isinstance(alvo, Exception):
            raise alvo
        st, c, corpo = alvo
        return Resp(st, "OK" if st == 200 else "X", list(c.items()), corpo)


def _sitemap_xml(urls: list[tuple[str, str]], indice: bool = False, news: dict | None = None) -> bytes:
    if indice:
        corpo = "".join(f"<sitemap><loc>{u}</loc><lastmod>{m}</lastmod></sitemap>" for u, m in urls)
        return f'<?xml version="1.0"?><sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{corpo}</sitemapindex>'.encode()
    itens = []
    for u, m in urls:
        extra = ""
        if news and u in news:
            t, d = news[u]
            extra = f"<news:news><news:publication><news:name>X</news:name></news:publication><news:publication_date>{d}" \
                    f"</news:publication_date><news:title>{t}</news:title></news:news>"
        itens.append(f"<url><loc>{u}</loc><lastmod>{m}</lastmod>{extra}</url>")
    return ('<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">' + "".join(itens) + "</urlset>").encode()


B = "https://www.exemplo.com.br"
CFG_TESTE = {
    "contato": "<e-mail removido>", "intervalo_min_s": 5,
    "fontes": [{"id": "exemplo", "dominio": "www.exemplo.com.br", "ativo": True,
                "listagens": [{"nome": "tag_fiis", "url": f"{B}/noticias/tags/fiis/", "pagina": "{url}page/{n}/",
                               "padrao_paginas": r"/noticias/tags/fiis/page/(\d+)/",
                               "padrao_artigo": r"^https://www\.exemplo\.com\.br/noticias/(?!tags/|page/)[a-z0-9-]+/$",
                               "min_hifens": 3, "tema_fii": True, "max_paginas": 50,
                               "exemplos_sim": [f"{B}/noticias/hglg11-compra-galpao-em-sp/"],
                               "exemplos_nao": [f"{B}/noticias/tags/fiis/", f"{B}/noticias/curta/"]},
                              {"nome": "repetida", "url": f"{B}/noticias/tags/repetida/", "pagina": "{url}page/{n}/",
                               "padrao_artigo": r"^https://www\.exemplo\.com\.br/noticias/(?!tags/|page/)[a-z0-9-]+/$",
                               "min_hifens": 3, "tema_fii": True, "max_paginas": 50}],
                "sitemaps": [{"nome": "noticias", "url": f"{B}/sitemap_index.xml", "filhos": r"post-sitemap\d*\.xml",
                              "padrao_artigo": r"^https://www\.exemplo\.com\.br/noticias/(?!tags/|page/)[a-z0-9-]+/$",
                              "min_hifens": 3, "relevancia": "fii"}]},
               {"id": "fechado", "dominio": "www.fechado.com.br", "ativo": True,
                "listagens": [{"nome": "tag", "url": "https://www.fechado.com.br/tag/fiis/",
                               "padrao_artigo": r"^https://www\.fechado\.com\.br/[a-z0-9-]+/$"}], "sitemaps": []}]}


def _rotas_teste() -> dict:
    p1 = f"""<html><body><header><a href="/noticias/tags/fiis/">FIIs</a></header><main>
      <article><a href="/noticias/hglg11-compra-galpao-em-sp/?utm_source=x&utm_medium=y"><h2>HGLG11 compra galpão em SP</h2></a>
        <span class="data">20/11/2026 12:00</span><a href="/noticias/hglg11-compra-galpao-em-sp/">Leia mais</a></article>
      <article><a href="{B}/noticias/xpml11-reduz-dividendo-em-maio/">XPML11 reduz dividendo em maio</a>
        <time datetime="2019-05-03T10:00:00-03:00">3 mai 2019</time></article>
      <article><a href="/noticias/fundos-imobiliarios-o-que-esperar-de-2027/">Fundos imobiliários: o que esperar de 2027</a>
        <span>3 dias atrás</span></article>
      <article><a href="/noticias/tags/outra-tag/">Outra tag</a><a href="/noticias/curta/">Curta</a></article>
      <script>var x = '<a href="/noticias/knri11-falso-no-script-aqui/">x</a>';</script>
      </main><nav><a href="/noticias/tags/fiis/page/2/?utm_campaign=z">2</a> <a href="/noticias/tags/fiis/page/3/">3</a></nav>
      </body></html>"""
    p2 = """<html><body>
      <div class="item"><a href="/noticias/fundo-kinea-renda-imobiliaria-anuncia-emissao/">Fundo Kinea Renda Imobiliária anuncia emissão</a>
        <p>05/01/2019</p></div>
      <div class="item"><a href="/noticias/kinea-renda-imobiliaria-patrocina-evento-esportivo/">Kinea Renda Imobiliária patrocina evento esportivo</a>
        <p>06/01/2026</p></div>
      </body></html>"""
    rep = f"""<html><body><a href="{B}/noticias/hglg11-compra-galpao-em-sp/">HGLG11 compra galpão em SP</a></body></html>"""
    robots = ("User-agent: ClaudeBot\nDisallow: /\n\nUser-agent: *\nDisallow: /privado/\nCrawl-delay: 7\n"
              f"Sitemap: {B}/sitemap_index.xml\n")
    idx = _sitemap_xml([(f"{B}/post-sitemap.xml", "2026-11-19"), (f"{B}/post-sitemap2.xml", "2026-11-20"),
                        (f"{B}/category-sitemap.xml", "2026-11-20")], indice=True)
    sm1 = gzip.compress(_sitemap_xml([(f"{B}/noticias/xpml11-anuncia-aquisicao-de-shopping/", "2021-03-02T10:00:00+00:00"),
                                      (f"{B}/noticias/selic-sobe-para-quinze-por-cento/", "2021-03-03T10:00:00+00:00"),
                                      (f"{B}/noticias/fiis-de-papel-rendem-mais-em-2021/", "2021-03-04T10:00:00+00:00")]))
    news_u = f"{B}/noticias/hctr11-tem-novo-gestor-confirmado/"
    sm2 = _sitemap_xml([(news_u, "2026-11-20T10:00:00+00:00")],
                       news={news_u: ("HCTR11 tem novo gestor confirmado", "2026-11-18T09:30:00-03:00")})

    def p2_com_429(n):
        return (429, {"Retry-After": "3"}, b"") if n == 1 else (200, {"Content-Type": "text/html"}, p2.encode())
    return {f"{B}/robots.txt": (200, {"Content-Type": "text/plain"}, robots.encode()),
            f"{B}/noticias/tags/fiis/": (200, {"Content-Type": "text/html; charset=utf-8"}, p1.encode()),
            f"{B}/noticias/tags/fiis/page/2/": p2_com_429,
            f"{B}/noticias/tags/repetida/": (301, {"Location": "/noticias/tags/repetida-nova/"}, b""),
            f"{B}/noticias/tags/repetida-nova/": (200, {"Content-Type": "text/html"}, rep.encode()),
            f"{B}/noticias/tags/repetida/page/2/": (200, {"Content-Type": "text/html"}, rep.encode()),
            f"{B}/noticias/tags/repetida/page/3/": (200, {"Content-Type": "text/html"}, rep.encode()),
            f"{B}/noticias/tags/repetida/page/4/": (200, {"Content-Type": "text/html"}, rep.encode()),
            f"{B}/sitemap_index.xml": (200, {"Content-Type": "application/xml"}, idx),
            f"{B}/post-sitemap.xml": (200, {"Content-Type": "application/x-gzip"}, sm1),
            f"{B}/post-sitemap2.xml": (200, {"Content-Type": "application/xml"}, sm2),
            "https://www.fechado.com.br/robots.txt": (403, {}, b"proibido")}


def _instalar_parquet_csv():
    """Sem pyarrow/fastparquet (ambiente de teste), troca parquet por CSV so durante o self-test."""
    orig = (pd.DataFrame.to_parquet, pd.read_parquet)

    def to_parquet(self, path, index=False, **kw):
        return self.to_csv(path, index=False)

    def read_parquet(path, columns=None, **kw):
        return pd.read_csv(path, usecols=columns)
    pd.DataFrame.to_parquet, pd.read_parquet = to_parquet, read_parquet
    return orig


def _projeto_teste(raiz: Path) -> None:
    import yaml
    pasta = raiz / CD01_PADRAO
    pasta.mkdir(parents=True)
    cad = pd.DataFrame({"FII": ["XPML11", "HGLG11", "HCTR11", "KNRI11"], "cnpj": ["a", "b", "c", "d"]})
    den = pd.DataFrame({"FII": ["XPML11", "HGLG11", "KNRI11", "HCTR11"],
                        "nome_normalizado": ["XP MALLS FUNDO DE INVESTIMENTO IMOBILIARIO", "CSHG LOGISTICA FII",
                                             "KINEA RENDA IMOBILIARIA FUNDO DE INVESTIMENTO IMOBILIARIO", "HECTARE CE FII"]})
    cad.to_parquet(pasta / "cd01_cadastro_fiis.parquet", index=False)
    den.to_parquet(pasta / "cd01_denominacoes_fiis.parquet", index=False)
    man = {"outputs_sha256": {n: sha256_arquivo(pasta / n) for n in ("cd01_cadastro_fiis.parquet", "cd01_denominacoes_fiis.parquet")}}
    (pasta / "cd01_manifesto.json").write_text(json.dumps(man), encoding="utf-8")
    p5 = raiz / CD05_PADRAO
    p5.mkdir(parents=True)
    pd.DataFrame({"id": [1, 2, 3, 4, 5], "grupo": ["G1", "G1", "G2", "G4", "G1"],
                  "uso": ["principal", "principal", "principal", "fora_sentimento", "principal"],
                  "familia_id": [10, 10, 11, 12, 13],
                  "available_at": ["2020-01-10T12:00:00+00:00", "2020-02-10T12:00:00+00:00", "2021-01-10T12:00:00+00:00",
                                   "2021-01-11T12:00:00+00:00", "2026-10-01T12:00:00+00:00"]}).to_parquet(
        p5 / "cd05_documentos_selecao.parquet", index=False)
    p4 = raiz / CD04_PADRAO
    p4.mkdir(parents=True)
    pd.DataFrame({"id": [1, 2, 3, 4, 5], "FII": ["HGLG11"] * 5}).to_parquet(p4 / "cd04_documento_fii.parquet", index=False)
    pp = raiz / PAINEL_PADRAO
    pp.parent.mkdir(parents=True)
    pd.DataFrame({"FII": ["HGLG11", "HGLG11", "HGLG11", "XPML11"],
                  "week": ["2026-11-20", "2026-11-13", "2019-05-03", "2019-05-03"],
                  "elegivel__U0_26_13": [True, True, False, True]}).to_parquet(pp, index=False)
    cfg = json.loads(json.dumps(CFG_TESTE))
    (raiz / "config").mkdir()
    (raiz / CONFIG_PADRAO).write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")


def _ns(raiz: Path, write: bool, **kw) -> argparse.Namespace:
    base = dict(root=raiz, config=CONFIG_PADRAO, cd01=CD01_PADRAO, cd05=CD05_PADRAO, cd04=CD04_PADRAO, painel=PAINEL_PADRAO,
                output_dir=None, raw_dir=RAW_PADRAO, fontes=None, meta=META_PADRAO, write=write)
    base.update(kw)
    return argparse.Namespace(**base)


def _self_test(raiz_projeto: Path, config_real: str) -> None:
    ok = 0

    def checa(cond: bool, msg: str) -> None:
        nonlocal ok
        if not cond:
            raise AssertionError(msg)
        ok += 1

    # utilitarios
    checa(canonizar("https://WWW.Ex.com.br/a/b/?utm_source=x&id=3#frag") == "https://www.ex.com.br/a/b/?id=3", "canonizar")
    checa(semana_wfri(date(2026, 11, 20)) == date(2026, 11, 20) and semana_wfri(date(2026, 11, 21)) == date(2026, 11, 27)
          and semana_wfri(date(2026, 11, 16)) == date(2026, 11, 20), "semana W-FRI")
    checa(na_janela("2009-12-31") == "antes" and na_janela("2026-08-11") == "depois" and na_janela("2015-01-01") == "dentro"
          and na_janela("") == "sem_data", "janela do painel")
    checa(_data_no_texto("Publicado 20/11/2026 12:00")[1:] == ("2026-11-20T15:00:00+00:00", "listagem_texto"), "data BR com hora")
    checa(_data_no_texto("05/01/2009")[2] == "listagem_texto_dia" and _data_no_texto("há 3 horas")[2] == "relativa"
          and _data_no_texto("22 hora(s) atrás")[2] == "relativa" and _data_no_texto("sem data")[2] == "ausente", "datas de listagem")
    # configuracao e exemplos
    cfg = validar_config(json.loads(json.dumps(CFG_TESTE)))
    checa(not conferir_exemplos(cfg), f"exemplos do teste {conferir_exemplos(cfg)}")
    ruim = json.loads(json.dumps(CFG_TESTE))
    ruim["intervalo_min_s"] = 1
    try:
        validar_config(ruim)
        raise AssertionError("intervalo menor que 5 s deveria ser recusado")
    except SystemExit:
        ok += 1
    p_real = raiz_projeto / config_real
    if p_real.exists():
        cr = ler_config(p_real)
        falhas = conferir_exemplos(cr)
        checa(not falhas, f"exemplos da configuracao real: {falhas}")
        print(f"Configuracao real conferida: {config_real} ({len(cr['fontes'])} fontes)")
    else:
        print(f"Configuracao real nao encontrada em {p_real} (ok fora do projeto)")
    # casamento
    cas = Casador(["XPML11", "HGLG11", "HCTR11", "KNRI11"], [("KNRI11", "kinea renda imobiliaria")])
    checa(cas.tickers("XPML11 sobe; XPML110 e AXPML11 nao") == ["XPML11"] and cas.tickers("/noticias/hglg11-compra/") == ["HGLG11"],
          "ticker com fronteira, inclusive no endereco")
    checa(cas.nomes_com_contexto("Fundo Kinea Renda Imobiliária anuncia") == ["KNRI11"]
          and cas.nomes_com_contexto("Kinea Renda Imobiliária patrocina evento") == [], "nome so com contexto de FII")
    checa(cas.tickers_fora("BCFF11 e HGLG11") == ["BCFF11"], "ticker fora do U0")
    # sitemaps
    rotas = _rotas_teste()
    t, regs = analisar_sitemap(rotas[f"{B}/sitemap_index.xml"][2])
    checa(t == "sitemapindex" and len(regs) == 3, "indice de sitemaps")
    t, regs = analisar_sitemap(rotas[f"{B}/post-sitemap.xml"][2])
    checa(t == "urlset" and len(regs) == 3 and regs[0]["lastmod"].startswith("2021-03-02"), "sitemap gzip")
    t, regs = analisar_sitemap(rotas[f"{B}/post-sitemap2.xml"][2])
    checa(regs[0]["news_title"] == "HCTR11 tem novo gestor confirmado" and regs[0]["news_date"].startswith("2026-11-18"), "sitemap news")
    try:
        _, r_ent = analisar_sitemap(b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><urlset><url><loc>&a;</loc></url></urlset>')
        checa(not any("aaaa" in x["loc"] for x in r_ent), "sitemap: entidades XML nao sao expandidas")
    except Exception:
        ok += 1   # recusado pelo parser: tambem aceitavel
    # listagem
    lst = cfg["fontes"][0]["listagens"][0]
    itens, maxp = analisar_listagem(rotas[f"{B}/noticias/tags/fiis/"][2].decode(), lst["url"], lst["_re_artigo"],
                                    lst["_re_paginas"], 3)
    por = {x["url"]: x for x in itens}
    checa(maxp == 3, f"ultima pagina detectada {maxp}")
    checa(set(por) == {f"{B}/noticias/hglg11-compra-galpao-em-sp/", f"{B}/noticias/xpml11-reduz-dividendo-em-maio/",
                       f"{B}/noticias/fundos-imobiliarios-o-que-esperar-de-2027/"}, f"links de noticia {sorted(por)}")
    h = por[f"{B}/noticias/hglg11-compra-galpao-em-sp/"]
    checa(h["titulo"] == "HGLG11 compra galpão em SP" and h["data_origem"] == "listagem_texto"
          and h["data_iso_utc"] == "2026-11-20T15:00:00+00:00", f"item com data BR {h}")
    x = por[f"{B}/noticias/xpml11-reduz-dividendo-em-maio/"]
    checa(x["data_origem"] == "listagem_time" and x["data_iso_utc"] == "2019-05-03T13:00:00+00:00", f"item com <time> {x}")
    checa(por[f"{B}/noticias/fundos-imobiliarios-o-que-esperar-de-2027/"]["data_origem"] == "relativa", "data relativa")
    # coletor: robots, Crawl-delay, 429 com Retry-After, redirecionamento, paradas
    esperas = []
    fake = _Falso(rotas)
    col = Coletor("exemplo", "www.exemplo.com.br", montar_ua("<e-mail removido>"), 5, abrir=fake, dormir=esperas.append, relogio=lambda: 0.0)
    col.carregar_robots(f"{B}/robots.txt")
    checa(col.intervalo == 7.0 and col.sitemaps_robots == [f"{B}/sitemap_index.xml"], "Crawl-delay maior que o minimo e sitemaps")
    r, cap = col.pedir(f"{B}/privado/segredo-do-site-aqui/", "listagem")
    checa(r is None and cap["motivo"] == "bloqueado_robots" and fake.chamadas[f"{B}/privado/segredo-do-site-aqui/"] == 0,
          "robots.txt respeitado")
    r, cap = col.pedir(f"{B}/noticias/tags/fiis/page/2/", "listagem")
    checa(r.status == 200 and 3 in esperas and fake.chamadas[f"{B}/noticias/tags/fiis/page/2/"] == 2, "429 com Retry-After")
    r, cap = col.pedir(f"{B}/noticias/tags/repetida/", "listagem")
    checa(r.status == 200 and fake.chamadas[f"{B}/noticias/tags/repetida-nova/"] == 1, "redirecionamento no mesmo host")
    checa(all(c["User-Agent"].startswith(UA_TOKEN + "/1.0") and "<e-mail removido>" in c["User-Agent"] for c in fake.cabecalhos_vistos),
          "user-agent identificado com contato")
    col2 = Coletor("f", "www.f.com.br", "x", 5, abrir=_Falso({f"https://www.f.com.br/{i}": (403, {}, b"") for i in range(9)}),
                   dormir=lambda s: None, relogio=lambda: 0.0)
    col2.robots = urllib.robotparser.RobotFileParser()
    col2.robots.parse(["User-agent: *", "Disallow:"])
    for i in range(9):
        col2.pedir(f"https://www.f.com.br/{i}", "listagem")
    checa(col2.parado.startswith("5 respostas") and col2.n_pedidos == 5, f"parada apos 5 respostas 403 ({col2.n_pedidos})")
    col3 = Coletor("t", "www.t.com.br", "x", 5, abrir=_Falso({f"https://www.t.com.br/{i}": TimeoutError("t") for i in range(9)}),
                   dormir=lambda s: None, relogio=lambda: 0.0)
    col3.robots = col2.robots
    for i in range(9):
        col3.pedir(f"https://www.t.com.br/{i}", "listagem")
    checa(col3.parado.startswith("10 timeouts") and col3.n_pedidos == 10, f"parada apos 10 timeouts ({col3.n_pedidos})")
    # projeto sintetico: previa e publicacao
    orig = None if parquet_disponivel() else _instalar_parquet_csv()
    try:
        with tempfile.TemporaryDirectory() as td:
            raiz = Path(td)
            _projeto_teste(raiz)
            sem_contato = raiz / "config" / "sem_contato.yaml"
            import yaml
            c0 = json.loads(json.dumps(CFG_TESTE))
            c0["contato"] = ""
            sem_contato.write_text(yaml.safe_dump(c0), encoding="utf-8")
            f0 = _Falso(_rotas_teste())
            try:
                executar_indexar(_ns(raiz, False, config="config/sem_contato.yaml"), abrir=f0, dormir=lambda s: None,
                                 relogio=lambda: 0.0)
                raise AssertionError("sem contato deveria parar")
            except SystemExit as e:
                checa("contato" in str(e) and sum(f0.chamadas.values()) == 0, "sem contato: nenhum pedido")
            f1 = _Falso(_rotas_teste())
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                executar_indexar(_ns(raiz, False), abrir=f1, dormir=lambda s: None, relogio=lambda: 0.0)
            saida = buf.getvalue()
            checa("PREVIA" in saida and not (raiz / SAIDA_PADRAO).exists() and not (raiz / RAW_PADRAO).exists(), "previa nao grava")
            checa(f1.chamadas[f"{B}/noticias/tags/fiis/page/2/"] == 0 and f1.chamadas[f"{B}/category-sitemap.xml"] == 0
                  and sum(f1.chamadas.values()) <= 10, f"previa com poucos pedidos {dict(f1.chamadas)}")
            checa("robots.txt respondeu 403" in saida, "dominio com robots 403 para")
            f2 = _Falso(_rotas_teste())
            with contextlib.redirect_stdout(io.StringIO()):
                executar_indexar(_ns(raiz, True, meta=2), abrir=f2, dormir=lambda s: None, relogio=lambda: 0.0)
            pub = raiz / SAIDA_PADRAO
            man = json.loads((pub / "cd07b_manifesto.json").read_text(encoding="utf-8"))
            for nome, sha in man["outputs_sha256"].items():
                checa(sha256_arquivo(pub / nome) == sha, f"sha de {nome}")
            checa("<e-mail removido>" not in json.dumps(man) and man["contato_sha256"], "contato fora do manifesto (so hash)")
            for arq, sha in man["warc_sha256"].items():
                checa(sha256_arquivo(raiz / arq) == sha, "sha do WARC no manifesto")
            idx = {r["url"]: r for r in csv.DictReader(io.StringIO((pub / "cd07b_indice.csv").read_text(encoding="utf-8-sig")))}
            esperadas = {f"{B}/noticias/hglg11-compra-galpao-em-sp/", f"{B}/noticias/xpml11-reduz-dividendo-em-maio/",
                         f"{B}/noticias/fundos-imobiliarios-o-que-esperar-de-2027/",
                         f"{B}/noticias/fundo-kinea-renda-imobiliaria-anuncia-emissao/",
                         f"{B}/noticias/kinea-renda-imobiliaria-patrocina-evento-esportivo/",
                         f"{B}/noticias/xpml11-anuncia-aquisicao-de-shopping/", f"{B}/noticias/fiis-de-papel-rendem-mais-em-2021/",
                         f"{B}/noticias/hctr11-tem-novo-gestor-confirmado/"}
            checa(set(idx) == esperadas, f"indice {sorted(set(idx) ^ esperadas)}")
            checa(f2.chamadas[f"{B}/noticias/tags/fiis/page/3/"] == 1 and f2.chamadas[f"{B}/noticias/tags/fiis/page/4/"] == 0,
                  "para na pagina 404")
            checa(f2.chamadas[f"{B}/noticias/tags/repetida/page/4/"] == 0, "para apos 3 paginas sem itens novos")
            checa(f2.chamadas[f"{B}/category-sitemap.xml"] == 0, "sitemap fora do filtro nao e lido")
            hg = idx[f"{B}/noticias/hglg11-compra-galpao-em-sp/"]
            checa(hg["fiis"] == "HGLG11" and hg["data_local"] == "2026-11-20" and hg["janela"] == "depois"
                  and hg["tema_fii_listagem"] == "1" and int(hg["n_descobertas"]) >= 2, f"HGLG11 {hg}")
            kn = idx[f"{B}/noticias/fundo-kinea-renda-imobiliaria-anuncia-emissao/"]
            checa(kn["fiis"] == "KNRI11" and kn["fiis_por_nome"] == "KNRI11" and kn["janela"] == "dentro"
                  and kn["data_origem"] == "listagem_texto_dia", f"nome com contexto {kn}")
            checa(idx[f"{B}/noticias/kinea-renda-imobiliaria-patrocina-evento-esportivo/"]["fiis"] == "", "nome sem contexto")
            se = idx[f"{B}/noticias/fiis-de-papel-rendem-mais-em-2021/"]
            checa(se["relevante"] == "1" and se["fiis"] == "" and se["data_origem"] == "sitemap_lastmod"
                  and se["data_e_publicacao"] == "0", f"setorial do sitemap {se}")
            hc = idx[f"{B}/noticias/hctr11-tem-novo-gestor-confirmado/"]
            checa(hc["titulo"] == "HCTR11 tem novo gestor confirmado" and hc["data_origem"] == "sitemap_news"
                  and hc["fiis"] == "HCTR11", f"sitemap news {hc}")
            checa(not any("selic" in u for u in idx), "sitemap: URL sem FII fica fora")
            cap = list(csv.DictReader(io.StringIO((pub / "cd07b_capturas.csv").read_text(encoding="utf-8-sig"))))
            com_warc = [c for c in cap if c["warc_arquivo"]]
            checa(len(com_warc) >= 8 and any(c["status"] == "429" for c in cap) and any(c["status"] == "301" for c in cap),
                  "capturas registradas, inclusive 429 e 301")
            for c in com_warc:
                cabw, bloco = ler_registro_warc(raiz / c["warc_arquivo"], int(c["warc_posicao"]), int(c["warc_tamanho"]))
                checa(cabw["WARC-Type"] == "response" and cabw["WARC-Target-URI"] == c["url"]
                      and sha256_bytes(payload_http(bloco)) == c["sha256_payload"], "releitura do WARC confere o sha256")
            warc1 = raiz / com_warc[0]["warc_arquivo"]
            cab0, _ = ler_registro_warc(warc1, 0, _tamanho_primeiro_membro(warc1))
            checa(cab0["WARC-Type"] == "warcinfo", "primeiro registro e warcinfo")
            cob = {r["FII"]: r for r in csv.DictReader(io.StringIO((pub / "cd07b_cobertura_fii.csv").read_text(encoding="utf-8-sig")))}
            checa(cob["HGLG11"]["n_noticias_indice"] == "0" and cob["HGLG11"]["n_fnet_familias"] == "2"
                  and cob["HGLG11"]["total_conjunto"] == "2" and cob["HGLG11"]["atinge_meta"] == "1",
                  f"cobertura HGLG11 (noticia depois da janela nao conta; FNET por familia, G4 e fora da janela fora) {cob['HGLG11']}")
            checa(cob["XPML11"]["n_noticias_indice"] == "2" and cob["XPML11"]["semanas_elegiveis"] == "1"
                  and cob["XPML11"]["semanas_com_noticia_indice"] == "1", f"cobertura XPML11 {cob['XPML11']}")
            checa(cob["KNRI11"]["n_noticias_indice"] == "1", "KNRI11 pelo nome com contexto")
            checa(cob["XPML11"]["n_sem_data_publicacao"] == "1", "noticia so com data de modificacao fica marcada")
            fontes = {r["fonte"]: r for r in csv.DictReader(io.StringIO((pub / "cd07b_fontes_resumo.csv").read_text(encoding="utf-8-sig")))}
            checa(fontes["fechado"]["parada"].startswith("robots.txt respondeu 403") and fontes["exemplo"]["parada"] == "",
                  "resumo por fonte")
            checa("Portao G1" in (pub / "cd07b_resumo.txt").read_text(encoding="utf-8"), "resumo")
            f3 = _Falso(_rotas_teste())
            try:
                executar_indexar(_ns(raiz, True), abrir=f3, dormir=lambda s: None, relogio=lambda: 0.0)
                raise AssertionError("deveria recusar sobrescrita")
            except SystemExit:
                checa(sum(f3.chamadas.values()) == 0, "sobrescrita recusada antes de qualquer pedido")
            w = list((raiz / RAW_PADRAO).rglob("*.warc.gz"))
            try:
                w[0].open("xb")
                raise AssertionError("WARC existente nao pode ser reaberto para escrita")
            except FileExistsError:
                ok += 1
    finally:
        if orig is not None:
            pd.DataFrame.to_parquet, pd.read_parquet = orig
    real = raiz_projeto / CD01_PADRAO
    if (real / "cd01_manifesto.json").exists() and (real / "cd01_cadastro_fiis.parquet").exists():
        c = ler_cd01(raiz_projeto, CD01_PADRAO)
        print(f"CD01 real: {len(c['tickers'])} tickers (coluna {c['colunas']['cadastro_ticker']}); {len(c['nomes'])} nomes")
        checa(len(c["tickers"]) >= 300, "CD01 real com ao menos 300 tickers")
    else:
        print("CD01 real nao encontrado nesta raiz (ok fora do projeto)")
    print(f"parquet: {'disponivel' if parquet_disponivel() else 'indisponivel (teste com CSV no lugar)'}")
    print(f"SELF-TEST OK: {ok} verificacoes")


def _tamanho_primeiro_membro(caminho: Path) -> int:
    dados = caminho.read_bytes()
    d = zlib_decompressobj()
    d.decompress(dados)
    return len(dados) - len(d.unused_data)


def zlib_decompressobj():
    import zlib
    return zlib.decompressobj(16 + zlib.MAX_WBITS)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1], help="raiz do projeto")
    ap.add_argument("--self-test", action="store_true", help="testes offline")
    ap.add_argument("--config", default=CONFIG_PADRAO)
    sub = ap.add_subparsers(dest="comando")
    ix = sub.add_parser("indexar", help="fase 1: indice de manchetes (previa sem --write)")
    ix.add_argument("--fontes", default=None, help="ids separados por virgula (padrao: todas as ativas)")
    ix.add_argument("--cd01", default=CD01_PADRAO)
    ix.add_argument("--cd05", default=CD05_PADRAO)
    ix.add_argument("--cd04", default=CD04_PADRAO)
    ix.add_argument("--painel", default=PAINEL_PADRAO)
    ix.add_argument("--output-dir", default=None, help=f"padrao {SAIDA_PADRAO}")
    ix.add_argument("--raw-dir", default=RAW_PADRAO)
    ix.add_argument("--meta", type=int, default=META_PADRAO)
    ix.add_argument("--write", action="store_true", help="executa a fase 1 completa e publica em pasta nova")
    a = ap.parse_args()
    if a.self_test:
        _self_test(a.root.resolve(), a.config)
        return 0
    if a.comando == "indexar":
        return executar_indexar(a)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
