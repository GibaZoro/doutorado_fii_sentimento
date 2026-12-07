#!/usr/bin/env python3
"""CD07b - coleta de noticias em portais sobre FIIs. Revisao 1.1.0: so a FASE 1 (indice de manchetes).

Proposta aprovada em 20/11/2026 ("aprovado", 16h45): documentacao/PROPOSTA_CD07b_coleta_portais_v2.md, com
E1b (fontes do orientador + descobertas, lista congelada antes da fase 2), E3b, E4a, E5a, E7a (respeitar o
robots.txt) e E8. A revisao 1.0.0 entrega so a fase 1; as fases 2 e 3 vem na 1.1.0, depois do portao G1.
Revisao 1.0.1 aprovada em 26/11/2026 ("ok", 18h41): PROPOSTA_CD07b_rev101_ajustes_fase1.md, com F1a (API do
WordPress como lista principal da tag; listagem HTML mantida como conferencia) e F2a (sitemaps mensais so na
janela do painel; portal sem sitemap fica sem sitemap), mais as correcoes da secao 4 e as validacoes V-N9a/b/c.
Revisao 1.1.0 aprovada em 28/11/2026 ("ok", 10h15): PROPOSTA_CD07b_rev110_fontes_lista_v1.md, para as 19 fontes
novas da lista de fontes v1 (CD07b-A). Acrescenta dois tipos de leitura pela API do WordPress, sem mudar os da 1.0.1:
  - wp_posts_termos (N1a): posts das tags e categorias de FII com ids congelados na configuracao, conferidos antes
    (mesmo slug), em pedidos separados por taxonomia e so na janela do painel (after/before);
  - wp_posts_tipo (N2a): todos os itens de um tipo de post na janela; entram no indice so os que tem termo de FII ou
    ticker no titulo ou no endereco (o mesmo predicado da C7 e da F6).
E a conferencia V-A4 (V-A4a, so relatada): itens de FII coletados na janela x contagem C7 da lista v1, por fonte
(cd07b_va4_conferencia.csv).

O que a fase 1 faz:
  - le o robots.txt de cada portal e respeita Disallow e Crawl-delay (E7a);
  - le a lista de posts da tag de FIIs pela API publica do WordPress (/wp-json/wp/v2/posts?tags=...), com
    data de publicacao do sistema do site (origem 'api_wp'), em ordem crescente de id;
  - percorre as paginas de tag/secao de FIIs (so os links dentro do 'escopo' da lista principal) e os
    sitemaps de posts (filhos mensais limitados a janela do painel, quando configurado);
  - guarda cada resposta (JSON, HTML ou XML) como capturada, em WARC (ISO 28500), com sha256 do conteudo;
  - monta o indice: URL, titulo, data declarada (com a origem da data), secao, tickers no titulo e na URL;
  - mede a cobertura por FII contra a meta de 200 documentos (diretriz 2 de 08/11/2026), somando, quando
    disponiveis, as familias de documentos do FNET (CD05: grupos G1, G2, G3 e G5);
  - calcula as validacoes V-N9a (completude da API), V-N9b (HTML x API) e V-N9c (mes do sitemap x API).
O que NAO faz: nao baixa o corpo das noticias (fase 2), nao entra em login ou area de assinante, nao coleta
comentarios nem forum, nao contorna bloqueio.

Ritmo e paradas (E7): uma conexao por dominio, pelo menos 5 s entre pedidos (ou o Crawl-delay, se maior);
pausa pelo Retry-After em 429/503; o dominio para apos 5 respostas 429/403 seguidas ou 10 timeouts seguidos.

Uso (raiz do projeto, .venv_gilberto ativo):
  python scripts/cd07b_coletar_portais.py --self-test                 # testes offline
  python scripts/cd07b_coletar_portais.py indexar                     # previa: poucos pedidos, nada gravado
  python scripts/cd07b_coletar_portais.py indexar --write             # fase 1 completa: WARC + indice publicado
  python scripts/cd07b_coletar_portais.py indexar --fontes fiis,exame --output-dir data/text_corpus/registry/cd07b_indice_v2 --write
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
import html as htmllib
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
REVISAO_SCRIPT = "1.1.0"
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
MAX_PAGINAS_API = 1000
ACEITAR_PADRAO = "text/html,application/xml;q=0.9,*/*;q=0.5"
ACEITAR_JSON = "application/json"
CAMPOS_API = "id,date,date_gmt,modified,modified_gmt,link,title"
LIMIAR_N9 = 0.99                    # V-N9b e V-N9c: escolha de projeto, fixada antes do --write
JANELA = (date(2010, 1, 4), date(2026, 8, 10))   # janela do config do painel (W-FRI de 08/01/2010 a 07/08/2026)
API_DEPOIS = "2010-01-03T23:59:59"   # 1.1.0: 'after' da API e exclusivo (horario do site): >= 04/01/2010, como no r4
API_ANTES = "2026-08-11T00:00:00"    # 1.1.0: 'before' da API e exclusivo: <= 10/08/2026
TIPOS_API = ("wp_posts_tag", "wp_posts_termos", "wp_posts_tipo")
TAXONOMIAS = ("tags", "categories")
LIMITE_VA4_EXATA = 0.05              # V-A4: diferenca relativa aceita numa contagem exata (sites apagam ou mudam posts)
MIN_C7 = 100                         # C7: minimo de itens de FII na janela (contagem exata)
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

PRIORIDADE_DATA = {"api_wp": 0, "listagem_time": 1, "listagem_texto": 2, "sitemap_news": 3, "url": 4,
                   "listagem_texto_dia": 5, "sitemap_lastmod": 6, "relativa": 8, "ausente": 9}
DATAS_PUBLICACAO = ("api_wp", "listagem_time", "listagem_texto", "sitemap_news", "url", "listagem_texto_dia")
DATAS_MINUTO_LISTAGEM = ("listagem_time", "listagem_texto")   # datas de listagem com hora e minuto (V-N9b)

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
        f["apis"] = f.get("apis") or []
        for api in f["apis"]:
            api.setdefault("tipo", "wp_posts_tag")
            if api["tipo"] not in TIPOS_API:
                raise SystemExit(f"{f['id']}/{api.get('nome')}: tipo de api desconhecido ({api['tipo']})")
            obrigatorios = {"wp_posts_tag": ("nome", "base", "tag_id", "tag_slug", "padrao_artigo"),
                            "wp_posts_termos": ("nome", "base", "termos", "padrao_artigo"),
                            "wp_posts_tipo": ("nome", "base", "rota", "padrao_artigo")}[api["tipo"]]
            for campo in obrigatorios:
                if api.get(campo) in (None, ""):
                    raise SystemExit(f"{f['id']}: api sem '{campo}'")
            if api["tipo"] == "wp_posts_termos":
                _validar_termos(f["id"], api)
            if api["tipo"] == "wp_posts_tipo":
                if not re.fullmatch(r"[a-z0-9_-]+", str(api["rota"])):
                    raise SystemExit(f"{f['id']}/{api['nome']}: rota invalida ({api['rota']})")
                api["tema_fii"] = False      # N2a: o tipo nao e tema de FII; entram so itens com termo ou ticker
            api["url"] = api["base"]
            api.setdefault("por_pagina", 100)
            if not 1 <= int(api["por_pagina"]) <= 100:
                raise SystemExit(f"{f['id']}/{api['nome']}: por_pagina deve ficar entre 1 e 100 (limite da API do WordPress)")
            api.setdefault("tema_fii", True)
        for item in f["listagens"] + f["sitemaps"] + f["apis"]:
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
                if item.get("filhos_mensais"):
                    item["_re_mensais"] = re.compile(item["filhos_mensais"])
                    if item["_re_mensais"].groups < 2:
                        raise SystemExit(f"{f['id']}/{item['nome']}: filhos_mensais precisa de dois grupos (ano e mes)")
            except re.error as e:
                raise SystemExit(f"{f['id']}/{item['nome']}: expressao regular invalida ({e})") from e
            item.setdefault("min_hifens", 0)
        for lst in f["listagens"]:
            lst.setdefault("pagina", "{url}page/{n}/")
            lst.setdefault("max_paginas", 2000)
            lst.setdefault("tema_fii", False)
            if lst.get("escopo"):
                try:
                    import soupsieve
                    soupsieve.compile(lst["escopo"])
                except ImportError:  # pragma: no cover
                    pass
                except Exception as e:
                    raise SystemExit(f"{f['id']}/{lst['nome']}: seletor de escopo invalido ({e})") from e
        for sm in f["sitemaps"]:
            sm.setdefault("relevancia", "fii")
            sm.setdefault("so_janela", True)
            if sm["relevancia"] not in ("fii", "todos"):
                raise SystemExit(f"{f['id']}/{sm['nome']}: relevancia deve ser 'fii' ou 'todos'")
        _validar_lista_v1(f)
    return cfg


def _validar_termos(fid: str, api: dict) -> None:
    """N1a: 'termos' = {tags: [{id, slug}], categories: [{id, slug}]}; ids inteiros, sem repeticao, ao menos um."""
    termos = api["termos"]
    if not isinstance(termos, dict) or set(termos) - set(TAXONOMIAS):
        raise SystemExit(f"{fid}/{api['nome']}: 'termos' deve ter so as chaves {TAXONOMIAS}")
    n = 0
    for tax in TAXONOMIAS:
        lista = termos.get(tax) or []
        if not isinstance(lista, list):
            raise SystemExit(f"{fid}/{api['nome']}: termos.{tax} deve ser uma lista")
        ids = []
        for t in lista:
            if not isinstance(t, dict) or not str(t.get("id", "")).isdigit() or not t.get("slug"):
                raise SystemExit(f"{fid}/{api['nome']}: termo invalido em {tax}: {t}")
            ids.append(int(t["id"]))
        if len(set(ids)) != len(ids):
            raise SystemExit(f"{fid}/{api['nome']}: id repetido em termos.{tax}")
        termos[tax] = [{"id": int(t["id"]), "slug": str(t["slug"])} for t in lista]
        n += len(lista)
    if n == 0:
        raise SystemExit(f"{fid}/{api['nome']}: 'termos' sem nenhum id")


def _validar_lista_v1(f: dict) -> None:
    """V-A4: 'lista_v1' = {n_c7: int, contagem: exata|estimativa, ic95: [inferior, superior] opcional}."""
    lv = f.get("lista_v1")
    if lv is None:
        return
    if not isinstance(lv, dict) or not isinstance(lv.get("n_c7"), int) or lv["n_c7"] < 0 \
            or lv.get("contagem") not in ("exata", "estimativa"):
        raise SystemExit(f"{f['id']}: lista_v1 invalida ({lv})")
    ic = lv.get("ic95")
    if ic is not None and not (isinstance(ic, list) and len(ic) == 2 and all(isinstance(x, int) for x in ic) and ic[0] <= ic[1]):
        raise SystemExit(f"{f['id']}: lista_v1.ic95 invalido ({ic})")


def conferir_exemplos(cfg: dict) -> list[str]:
    """Confere exemplos_sim / exemplos_nao de cada padrao de artigo. Devolve a lista de falhas."""
    falhas = []
    for f in cfg["fontes"]:
        for item in f["listagens"] + f["sitemaps"] + f["apis"]:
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

    def pedir(self, url: str, tipo: str, checar_robots: bool = True,
              aceitar: str = ACEITAR_PADRAO) -> tuple[Resp | None, dict | None]:
        """Devolve (resposta final, linha de captura da resposta final). Segue ate 5 redirecionamentos no mesmo host."""
        atual = url
        for _salto in range(MAX_REDIRECIONAMENTOS + 1):
            if self.parado:
                return None, None
            if checar_robots and not self.permitido(atual):
                return None, self._registrar(atual, tipo, "", "bloqueado_robots", None, None, 0, 0.0)
            r, linha = self._pedir_um(atual, tipo, aceitar)
            if r is None or not (300 <= r.status < 400) or not r.cab("Location"):
                return r, linha
            prox = canonizar(urllib.parse.urljoin(atual, r.cab("Location")))
            if urllib.parse.urlsplit(prox).hostname != self.dominio:
                linha["motivo"] = f"redirecionamento_externo:{prox}"
                return r, linha
            atual = prox
        return None, self._registrar(atual, tipo, "", "redirecionamentos_demais", None, None, 0, 0.0)

    def _pedir_um(self, url: str, tipo: str, aceitar: str = ACEITAR_PADRAO) -> tuple[Resp | None, dict | None]:
        cab = {"User-Agent": self.ua, "Accept": aceitar, "Accept-Encoding": "identity", "Accept-Language": "pt-BR,pt;q=0.9"}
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
                      min_hifens: int, escopo: str | None = None) -> tuple[list[dict], int | None, bool]:
    """Devolve (itens, ultima pagina vista nos links, escopo encontrado). Com 'escopo' (seletor CSS da lista
    principal), so contam os links de noticia dentro dele; menu, barra lateral e rodape ficam de fora. Os links de
    paginacao sao procurados na pagina inteira."""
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
    if re_paginas is not None:
        for a in sopa.find_all("a", href=True):
            u_bruta = canonizar(urllib.parse.urljoin(base, a["href"]))
            m = re_paginas.search(u_bruta) if u_bruta else None
            if m:
                max_pag = max(max_pag or 0, int(m.group(1)))
    if escopo:
        raizes = sopa.select(escopo)
        if not raizes:
            return [], max_pag, False
        ancoras = [a for r in raizes for a in r.find_all("a", href=True)]
    else:
        ancoras = sopa.find_all("a", href=True)
    por_url: dict[str, dict] = {}
    for a in ancoras:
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
    return list(por_url.values()), max_pag, True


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

CAMPOS_EXTRA_ITEM = ("wp_id", "data_api_utc", "data_site_api", "modificado_api_utc", "sitemap_mes", "fora_padrao_artigo")


class Indice:
    """Itens descobertos por URL canonica; guarda a melhor data, o titulo (o da API tem preferencia, senao o mais
    completo), a data da listagem com hora e minuto (V-N9b) e os campos da API e do sitemap mensal."""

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
                       "tema_fii_listagem": 0, "n_descobertas": 0, "primeira_captura": captura or {},
                       "data_listagem_utc": ""}
                reg.update({k: "" for k in CAMPOS_EXTRA_ITEM})
                self.itens[u] = reg
            reg["n_descobertas"] += 1
            reg["origens"].add(origem)
            if tema_fii:
                reg["tema_fii_listagem"] = 1
            for k in CAMPOS_EXTRA_ITEM:
                if item.get(k) not in (None, "") and reg[k] == "":
                    reg[k] = str(item[k])
            if item.get("data_origem") in DATAS_MINUTO_LISTAGEM and item.get("data_iso_utc") and not reg["data_listagem_utc"]:
                reg["data_listagem_utc"] = item["data_iso_utc"]
            if item.get("titulo") and (not reg["titulo"] or (origem.startswith("api:") and not reg.get("_titulo_api"))
                                       or (len(item["titulo"]) > len(reg["titulo"]) and not reg.get("_titulo_api"))):
                reg["titulo"] = item["titulo"]
                if origem.startswith("api:"):
                    reg["_titulo_api"] = True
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


# ----------------------------------------------------------------- API do WordPress (F1a, revisao 1.0.1)

def url_api(base: str, caminho: str, params: dict | None = None) -> str:
    u = base.rstrip("/") + "/" + caminho.lstrip("/")
    return u + ("?" + urllib.parse.urlencode(params) if params else "")


def url_tag_api(api: dict) -> str:
    return url_api(api["base"], f"tags/{api['tag_id']}", {"_fields": "id,count,slug,link"})


def url_posts_api(api: dict, pagina: int) -> str:
    return url_api(api["base"], "posts", {"tags": api["tag_id"], "per_page": int(api["por_pagina"]), "orderby": "id",
                                          "order": "asc", "_fields": CAMPOS_API, "page": int(pagina)})


def _json_resp(r: Resp) -> Any:
    return json.loads(r.corpo.decode("utf-8-sig"))


def _int_cab(r: Resp, nome: str) -> int | None:
    v = r.cab(nome).strip()
    return int(v) if v.isdigit() else None


def titulo_api(t: Any) -> str:
    s = t.get("rendered", "") if isinstance(t, dict) else str(t or "")
    return espaco(htmllib.unescape(re.sub(r"<[^>]+>", " ", s)))


def _gmt_para_utc(s: str) -> str:
    s = (s or "").strip()
    if not s or s.startswith("0000"):
        return ""
    if not re.search(r"(?:Z|[+-]\d{2}:?\d{2})$", s):
        s += "+00:00"
    return para_utc(s)[0]


def item_api(p: dict, api: dict, dominio: str) -> dict | None:
    """Post da API -> item do indice. None se o link estiver fora do dominio da fonte."""
    link = canonizar(str(p.get("link") or ""))
    if not link or urllib.parse.urlsplit(link).hostname != dominio:
        return None
    iso = _gmt_para_utc(str(p.get("date_gmt") or ""))
    bruta = str(p.get("date_gmt") or "")
    if not iso and p.get("date"):
        iso, _ = para_utc(str(p["date"]))           # sem date_gmt: fuso assumido America/Sao_Paulo
        bruta = str(p["date"])
    return {"url": link, "titulo": titulo_api(p.get("title")), "data_bruta": bruta, "data_iso_utc": iso,
            "data_origem": "api_wp" if iso else "ausente", "wp_id": str(p.get("id", "")), "data_api_utc": iso,
            "data_site_api": str(p.get("date") or ""), "modificado_api_utc": _gmt_para_utc(str(p.get("modified_gmt") or "")),
            "fora_padrao_artigo": "0" if (api["_re_artigo"].match(link) and slug_ok(link, api["min_hifens"])) else "1"}


def executar_api(fonte: dict, api: dict, coletor: Coletor, indice: Indice, write: bool) -> dict:
    """Le /wp/v2/posts?tags=<id> em ordem crescente de id (posts novos entram no fim e nao deslocam as paginas).
    Para quando passa de X-WP-TotalPages, com erro 400 (pagina inexistente), pagina vazia ou resposta que nao e JSON."""
    info = {"nome": api["nome"], "tag_id": api["tag_id"], "tag_slug": api["tag_slug"], "contagem_tag": None,
            "total_inicio": None, "paginas_inicio": None, "total_fim": None, "paginas_lidas": 0, "itens": 0,
            "ids_distintos": 0, "fora_dominio": 0, "fora_padrao_artigo": 0, "parou_por": "", "amostra": []}
    r, _cap = coletor.pedir(url_tag_api(api), "api_tag", aceitar=ACEITAR_JSON)
    if r is None or r.status != 200:
        info["parou_por"] = (coletor.parado or "tag_sem_resposta") if r is None else f"tag_http_{r.status}"
        return info
    try:
        tag = _json_resp(r)
    except ValueError:
        info["parou_por"] = "tag_nao_json"
        return info
    if isinstance(tag, list):
        tag = tag[0] if tag else {}
    if not isinstance(tag, dict) or str(tag.get("slug")) != str(api["tag_slug"]) or str(tag.get("id")) != str(api["tag_id"]):
        info["parou_por"] = f"tag_diferente:{tag.get('id') if isinstance(tag, dict) else '?'}/" \
                            f"{tag.get('slug') if isinstance(tag, dict) else '?'}"
        return info
    info["contagem_tag"] = tag.get("count")
    ids: set[str] = set()
    n, total_paginas = 1, None
    while True:
        r, cap = coletor.pedir(url_posts_api(api, n), "api", aceitar=ACEITAR_JSON)
        if r is None:
            info["parou_por"] = coletor.parado or "sem_resposta"
            break
        if r.status == 400:
            try:
                codigo = str(_json_resp(r).get("code", ""))
            except Exception:
                codigo = ""
            info["parou_por"] = f"http_400:{codigo}" if codigo else "http_400"
            break
        if r.status != 200:
            info["parou_por"] = f"http_{r.status}"
            break
        try:
            dados = _json_resp(r)
        except ValueError:
            info["parou_por"] = "nao_json"
            break
        if not isinstance(dados, list):
            info["parou_por"] = "resposta_inesperada"
            break
        tot, tp = _int_cab(r, "X-WP-Total"), _int_cab(r, "X-WP-TotalPages")
        if n == 1:
            info["total_inicio"], info["paginas_inicio"] = tot, tp
        if tot is not None:
            info["total_fim"] = tot
        if tp is not None:
            total_paginas = max(total_paginas or 0, tp)
        info["paginas_lidas"] += 1
        if not dados:
            info["parou_por"] = "pagina_vazia"
            break
        for p in dados:
            if not isinstance(p, dict):
                continue
            ids.add(str(p.get("id")))
            it = item_api(p, api, fonte["dominio"])
            if it is None:
                info["fora_dominio"] += 1
                continue
            info["itens"] += 1
            info["fora_padrao_artigo"] += int(it["fora_padrao_artigo"] == "1")
            if len(info["amostra"]) < 5:
                info["amostra"].append(it)
            indice.registrar(fonte["id"], f"api:{api['nome']}", it, cap, bool(api["tema_fii"]))
        if not write:
            info["parou_por"] = "previa_so_pagina_1"
            break
        n += 1
        if total_paginas is not None and n > total_paginas:
            info["parou_por"] = "ultima_pagina"
            break
        if n > MAX_PAGINAS_API:
            info["parou_por"] = "max_paginas"
            break
    info["ids_distintos"] = len(ids)
    return info


# ----------------------------------------------------------------- tipos novos da API (revisao 1.1.0)

def _params_janela() -> dict:
    return {"after": API_DEPOIS, "before": API_ANTES}


def url_termos_conferir(api: dict, tax: str, ids: list[int]) -> str:
    return url_api(api["base"], tax, {"include": ",".join(str(i) for i in ids), "per_page": 100,
                                       "_fields": "id,slug,count"})


def url_posts_termos(api: dict, tax: str, ids: list[int], pagina: int) -> str:
    return url_api(api["base"], "posts", {tax: ",".join(str(i) for i in ids), **_params_janela(),
                                          "per_page": int(api["por_pagina"]), "orderby": "id", "order": "asc",
                                          "_fields": CAMPOS_API, "page": int(pagina)})


def url_posts_tipo(api: dict, pagina: int) -> str:
    return url_api(api["base"], api["rota"], {**_params_janela(), "per_page": int(api["por_pagina"]), "orderby": "id",
                                              "order": "asc", "_fields": CAMPOS_API, "page": int(pagina)})


def _info_api(nome: str, tipo: str, rotulo: str, descricao: str) -> dict:
    return {"nome": nome, "tipo": tipo, "tag_id": rotulo, "tag_slug": descricao, "contagem_tag": None,
            "total_inicio": None, "paginas_inicio": None, "total_fim": None, "paginas_lidas": 0, "itens": 0,
            "ids_distintos": 0, "fora_dominio": 0, "fora_padrao_artigo": 0, "parou_por": "", "amostra": []}


def _paginar_api(fonte: dict, api: dict, coletor: Coletor, url_pagina: Callable[[int], str], write: bool, info: dict,
                 aceitar: Callable[[dict, dict], bool]) -> None:
    """Paginacao dos tipos novos, com as regras de parada da F1a: passa de X-WP-TotalPages, erro 400 (pagina
    inexistente), pagina vazia, resposta que nao e JSON. 'aceitar(item, captura)' registra o item e diz se entrou."""
    ids: set[str] = set()
    n, total_paginas = 1, None
    while True:
        r, cap = coletor.pedir(url_pagina(n), "api", aceitar=ACEITAR_JSON)
        if r is None:
            info["parou_por"] = coletor.parado or "sem_resposta"
            break
        if r.status == 400:
            try:
                codigo = str(_json_resp(r).get("code", ""))
            except Exception:
                codigo = ""
            info["parou_por"] = f"http_400:{codigo}" if codigo else "http_400"
            break
        if r.status != 200:
            info["parou_por"] = f"http_{r.status}"
            break
        try:
            dados = _json_resp(r)
        except ValueError:
            info["parou_por"] = "nao_json"
            break
        if not isinstance(dados, list):
            info["parou_por"] = "resposta_inesperada"
            break
        tot, tp = _int_cab(r, "X-WP-Total"), _int_cab(r, "X-WP-TotalPages")
        if n == 1:
            info["total_inicio"], info["paginas_inicio"] = tot, tp
        if tot is not None:
            info["total_fim"] = tot
        if tp is not None:
            total_paginas = max(total_paginas or 0, tp)
        info["paginas_lidas"] += 1
        if not dados:
            info["parou_por"] = "pagina_vazia"
            break
        for p in dados:
            if not isinstance(p, dict):
                continue
            ids.add(str(p.get("id")))
            it = item_api(p, api, fonte["dominio"])
            if it is None:
                info["fora_dominio"] += 1
                continue
            if not aceitar(it, cap):
                continue
            info["itens"] += 1
            info["fora_padrao_artigo"] += int(it["fora_padrao_artigo"] == "1")
            if len(info["amostra"]) < 5:
                info["amostra"].append(it)
        if not write:
            info["parou_por"] = "previa_so_pagina_1"
            break
        n += 1
        if total_paginas is not None and n > total_paginas:
            info["parou_por"] = "ultima_pagina"
            break
        if n > MAX_PAGINAS_API:
            info["parou_por"] = "max_paginas"
            break
    info["ids_distintos"] = len(ids)


def executar_api_termos(fonte: dict, api: dict, coletor: Coletor, indice: Indice, write: bool) -> list[dict]:
    """N1a: para cada taxonomia, confere os ids (mesmo slug) e le os posts dos ids conferidos, so na janela.
    Devolve uma linha de resultado por taxonomia (a V-N9a vale para cada uma)."""
    infos = []
    for tax in TAXONOMIAS:
        termos = api["termos"].get(tax) or []
        if not termos:
            continue
        info = _info_api(f"{api['nome']}:{tax}", api["tipo"], f"{tax}:{len(termos)}", "ids da configuracao (N1a)")
        info.update(termos_config=len(termos), termos_conferidos=0, termos_diferentes=[])
        esperados = {int(t["id"]): str(t["slug"]) for t in termos}
        ids_lista = sorted(esperados)
        vistos: dict[int, tuple[str, Any]] = {}
        for i in range(0, len(ids_lista), 100):
            r, _cap = coletor.pedir(url_termos_conferir(api, tax, ids_lista[i:i + 100]), "api_termos", aceitar=ACEITAR_JSON)
            if r is None or r.status != 200:
                info["parou_por"] = (coletor.parado or "termos_sem_resposta") if r is None else f"termos_http_{r.status}"
                break
            try:
                dados = _json_resp(r)
            except ValueError:
                info["parou_por"] = "termos_nao_json"
                break
            if not isinstance(dados, list):
                info["parou_por"] = "termos_resposta_inesperada"
                break
            for t in dados:
                if isinstance(t, dict) and str(t.get("id", "")).isdigit():
                    vistos[int(t["id"])] = (str(t.get("slug", "")), t.get("count"))
        if info["parou_por"]:
            infos.append(info)
            if coletor.parado:
                break
            continue
        ok_ids = [i for i in ids_lista if i in vistos and vistos[i][0] == esperados[i]]
        info["termos_conferidos"] = len(ok_ids)
        info["termos_diferentes"] = [f"{i}:{esperados[i]}->{vistos[i][0] if i in vistos else 'ausente'}"
                                     for i in ids_lista if i not in ok_ids]
        info["contagem_tag"] = sum(int(vistos[i][1]) for i in ok_ids if str(vistos[i][1]).isdigit())
        if not ok_ids:
            info["parou_por"] = "termos_diferentes"
            infos.append(info)
            continue

        def aceitar(it: dict, cap: dict, _tax: str = tax) -> bool:
            indice.registrar(fonte["id"], f"api:{api['nome']}:{_tax}", it, cap, bool(api["tema_fii"]))
            return True
        _paginar_api(fonte, api, coletor, lambda n, _t=tax, _ids=ok_ids: url_posts_termos(api, _t, _ids, n), write, info,
                     aceitar)
        infos.append(info)
        if coletor.parado:
            break
    return infos


def relevante_titulo_url(it: dict, casador: Casador) -> bool:
    """N2a: termo de FII ou ticker no titulo, ou ticker ou termo de FII no endereco (predicado da C7 e da F6)."""
    return bool(termo_fii(it.get("titulo", "")) or casador.tickers(it.get("titulo", "")) or relevante_url(it["url"], casador))


def executar_api_tipo(fonte: dict, api: dict, coletor: Coletor, indice: Indice, casador: Casador, write: bool) -> dict:
    """N2a: le todos os itens do tipo de post na janela e registra so os relevantes."""
    info = _info_api(api["nome"], api["tipo"], f"tipo:{api['rota']}", "filtro: termo de FII ou ticker (N2a)")
    info["itens_lidos"] = 0

    def aceitar(it: dict, cap: dict) -> bool:
        info["itens_lidos"] += 1
        if not relevante_titulo_url(it, casador):
            return False
        indice.registrar(fonte["id"], f"api:{api['nome']}", it, cap, False)
        return True
    _paginar_api(fonte, api, coletor, lambda n: url_posts_tipo(api, n), write, info, aceitar)
    return info


def executar_apis(fonte: dict, api: dict, coletor: Coletor, indice: Indice, casador: Casador, write: bool) -> list[dict]:
    if api["tipo"] == "wp_posts_termos":
        return executar_api_termos(fonte, api, coletor, indice, write)
    if api["tipo"] == "wp_posts_tipo":
        return [executar_api_tipo(fonte, api, coletor, indice, casador, write)]
    return [executar_api(fonte, api, coletor, indice, write)]


def escolher_filhos(filhos: list[str], sm: dict) -> tuple[list[tuple[str, str]], int]:
    """Filhos do indice de sitemaps a ler: os que casam com 'filhos' e os mensais ('filhos_mensais', com grupos de ano e
    mes) dentro da janela do painel, quando so_janela. Devolve ([(url, 'AAAA-MM' ou '')], mensais fora da janela)."""
    re_f, re_m = sm.get("_re_filhos"), sm.get("_re_mensais")
    if re_f is None and re_m is None:
        return [(u, "") for u in filhos], 0
    esc, fora = [], 0
    ini, fim = (JANELA[0].year, JANELA[0].month), (JANELA[1].year, JANELA[1].month)
    for u in filhos:
        if re_f is not None and re_f.search(u):
            esc.append((u, ""))
            continue
        m = re_m.search(u) if re_m is not None else None
        if m:
            a, mes = int(m.group(1)), int(m.group(2))
            if not sm.get("so_janela", True) or ini <= (a, mes) <= fim:
                esc.append((u, f"{a:04d}-{mes:02d}"))
            else:
                fora += 1
    return esc, fora


def _parece_html(r: Resp) -> bool:
    ini = r.corpo[:300].lstrip().lower()
    return "html" in r.cab("Content-Type").lower() or ini.startswith(b"<!doctype html") or ini.startswith(b"<html")


def executar_fonte(fonte: dict, coletor: Coletor, indice: Indice, casador: Casador, write: bool) -> dict:
    res = {"fonte": fonte["id"], "apis": [], "listagens": [], "sitemaps": [], "bytes_listagens": [], "gzip_razao": []}
    coletor.carregar_robots(f"https://{fonte['dominio']}/robots.txt")
    if coletor.parado:
        return res
    for api in fonte["apis"]:
        res["apis"].extend(executar_apis(fonte, api, coletor, indice, casador, write))
        if coletor.parado:
            return res
    for lst in fonte["listagens"]:
        info = {"nome": lst["nome"], "paginas_lidas": 0, "paginas_detectadas": None, "itens_pagina1": 0, "itens_novos": 0,
                "parou_por": "", "amostra": [], "escopo": lst.get("escopo", "")}
        n, sem_novidade = 1, 0
        vistos: set[str] = set()       # novidade medida dentro da propria listagem (a API ja registrou os itens)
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
            itens, maxp, escopo_ok = analisar_listagem(r.corpo.decode("utf-8", errors="replace"), url, lst["_re_artigo"],
                                                       lst.get("_re_paginas"), lst["min_hifens"], lst.get("escopo"))
            if not escopo_ok:
                info["parou_por"] = "escopo_nao_encontrado"
                coletor._parar(f"escopo_nao_encontrado na listagem {lst['nome']} ({url}): o layout pode ter mudado")
                break
            if maxp:
                info["paginas_detectadas"] = max(info["paginas_detectadas"] or 0, maxp)
            if n == 1:
                info["itens_pagina1"] = len(itens)
                info["amostra"] = itens[:5]
            novos = 0
            for it in itens:
                indice.registrar(fonte["id"], f"listagem:{lst['nome']}", it, cap, bool(lst["tema_fii"]))
                if it["url"] not in vistos:
                    vistos.add(it["url"])
                    novos += 1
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
        if coletor.parado:
            return res
    for sm in fonte["sitemaps"]:
        info = {"nome": sm["nome"], "tipo": "", "filhos_total": 0, "filhos_escolhidos": 0, "filhos_mensais": 0,
                "filhos_mensais_fora_janela": 0, "filhos_lidos": 0, "urls_lidas": 0, "urls_artigo": 0, "urls_relevantes": 0,
                "outros_prefixos": [], "parou_por": "", "relevantes_por_filho_lido": []}
        r, cap = coletor.pedir(sm["url"], "sitemap")
        if r is None or r.status != 200:
            info["parou_por"] = (cap or {}).get("motivo", "") if r is None else f"http_{r.status}"
            res["sitemaps"].append(info)
            continue
        if _parece_html(r):
            info["parou_por"] = f"nao_xml:{r.cab('Content-Type').split(';')[0].strip() or 'desconhecido'}" + \
                                (f" (final {cap.get('url')})" if cap and cap.get("url") != sm["url"] else "")
            res["sitemaps"].append(info)
            continue
        try:
            tipo, regs = analisar_sitemap(r.corpo)
        except Exception as e:
            info["parou_por"] = f"xml_invalido:{type(e).__name__}"
            res["sitemaps"].append(info)
            continue
        info["tipo"] = tipo
        alvos = [(cap, regs, "")] if tipo == "urlset" else []
        if tipo == "sitemapindex":
            filhos = [x["loc"] for x in regs]
            escolhidos, fora = escolher_filhos(filhos, sm)
            urls_esc = {u for u, _ in escolhidos}
            outros = Counter(re.sub(r"\d+", "#", slug_de(u) or u.rsplit("/", 1)[-1]) for u in filhos if u not in urls_esc)
            info.update(filhos_total=len(filhos), filhos_escolhidos=len(escolhidos),
                        filhos_mensais=sum(1 for _, m in escolhidos if m), filhos_mensais_fora_janela=fora,
                        outros_prefixos=outros.most_common(10))
            if not write:
                escolhidos = list(dict.fromkeys([escolhidos[0], escolhidos[-1]])) if escolhidos else []
            for u, mes in escolhidos:
                r2, cap2 = coletor.pedir(canonizar(u), "sitemap")
                if r2 is None or r2.status != 200:
                    info["parou_por"] = coletor.parado or f"filho_{'sem_resposta' if r2 is None else r2.status}"
                    if coletor.parado:
                        break
                    continue
                if _parece_html(r2):
                    continue
                try:
                    t2, regs2 = analisar_sitemap(r2.corpo)
                except Exception:
                    continue
                info["filhos_lidos"] += 1
                alvos.append((cap2, regs2 if t2 == "urlset" else [], mes))
        for cap_x, regs_x, mes in alvos:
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
                if mes:
                    it["sitemap_mes"] = mes
                indice.registrar(fonte["id"], f"sitemap:{sm['nome']}", it, cap_x, False)
            info["urls_relevantes"] += relevantes
            info["relevantes_por_filho_lido"].append(relevantes)
        res["sitemaps"].append(info)
    return res


def validar_n9(indice: Indice, resultados: dict, fontes: list[dict]) -> tuple[list[dict], list[dict]]:
    """V-N9a (completude da API), V-N9b (HTML x API: itens e datas no minuto) e V-N9c (mes do sitemap x data da API).
    Devolve (linhas de validacao, linhas de conferencia item a item)."""
    vals, conf = [], []

    def linha(v: str, fonte: str, item: str, n: Any, n_ok: Any, limiar: str, aprovada: Any, detalhe: dict) -> dict:
        prop = round(n_ok / n, 4) if isinstance(n, int) and n else ""
        return {"validacao": v, "fonte": fonte, "item": item, "n": n, "n_ok": n_ok, "proporcao": prop, "limiar": limiar,
                "aprovada": aprovada, "detalhe": json.dumps(detalhe, ensure_ascii=False, sort_keys=True)}
    for f in fontes:
        res = resultados.get(f["id"], {})
        for api in res.get("apis", []):
            alvo = api["total_inicio"]
            vals.append(linha("V-N9a", f["id"], api["nome"], alvo if alvo is not None else "", api["ids_distintos"],
                              "ids distintos >= X-WP-Total do inicio", "" if alvo is None else int(api["ids_distintos"] >= alvo),
                              {k: api[k] for k in ("contagem_tag", "total_inicio", "total_fim", "paginas_inicio",
                                                   "paginas_lidas", "fora_dominio", "fora_padrao_artigo", "parou_por")}))
        itens = [r for r in indice.itens.values() if r["fonte"] == f["id"]]
        e_api = {r["url"] for r in itens if any(o.startswith("api:") for o in r["origens"])}
        e_html = {r["url"] for r in itens if any(o.startswith("listagem:") for o in r["origens"])}
        if e_api and e_html:
            ok = e_html & e_api
            vals.append(linha("V-N9b", f["id"], "itens_html_na_api", len(e_html), len(ok), f">= {LIMIAR_N9}",
                              int(len(ok) / len(e_html) >= LIMIAR_N9), {"so_html": len(e_html - e_api), "so_api": len(e_api - e_html)}))
            pares = [r for r in itens if r["url"] in ok and r["data_listagem_utc"] and r["data_api_utc"]]
            iguais = [r for r in pares if r["data_listagem_utc"][:16] == r["data_api_utc"][:16]]
            vals.append(linha("V-N9b", f["id"], "datas_no_minuto", len(pares), len(iguais), f">= {LIMIAR_N9}",
                              int(len(iguais) / len(pares) >= LIMIAR_N9) if pares else "", {}))
            for r in itens:
                tipo = ""
                if r["url"] in e_html and r["url"] not in e_api:
                    tipo = "so_html"
                elif r["url"] in e_api and r["url"] not in e_html:
                    tipo = "so_api"
                elif r["data_listagem_utc"] and r["data_api_utc"] and r["data_listagem_utc"][:16] != r["data_api_utc"][:16]:
                    tipo = "data_diferente"
                if tipo:
                    conf.append({"fonte": f["id"], "tipo": tipo, "url": r["url"], "titulo": r["titulo"],
                                 "data_listagem_utc": r["data_listagem_utc"], "data_api_utc": r["data_api_utc"],
                                 "sitemap_mes": r["sitemap_mes"]})
        msm = [r for r in itens if r["sitemap_mes"] and r["data_site_api"]]
        if msm:
            ok_m = [r for r in msm if r["data_site_api"][:7] == r["sitemap_mes"]]
            vals.append(linha("V-N9c", f["id"], "mes_sitemap_x_api", len(msm), len(ok_m), f">= {LIMIAR_N9}",
                              int(len(ok_m) / len(msm) >= LIMIAR_N9), {}))
            for r in msm:
                if r["data_site_api"][:7] != r["sitemap_mes"]:
                    conf.append({"fonte": f["id"], "tipo": "mes_diferente", "url": r["url"], "titulo": r["titulo"],
                                 "data_listagem_utc": r["data_listagem_utc"], "data_api_utc": r["data_api_utc"],
                                 "sitemap_mes": r["sitemap_mes"]})
    return vals, conf


def conferir_va4(fontes: list[dict], linhas: list[dict]) -> list[dict]:
    """V-A4 (V-A4a, so relatada): itens relevantes coletados na janela (mais os sem data, como no r4) x n_c7 da
    lista v1. Contagem exata: diferenca de ate 5%. Estimativa: dentro do IC95% de Wilson, quando houver."""
    out = []
    for f in fontes:
        lv = f.get("lista_v1")
        if not lv:
            continue
        meus = [x for x in linhas if x["fonte"] == f["id"] and x["relevante"]]
        dentro = sum(1 for x in meus if x["janela"] == "dentro")
        sem = sum(1 for x in meus if x["janela"] == "sem_data")
        n, alvo, ic = dentro + sem, int(lv["n_c7"]), lv.get("ic95")
        if lv["contagem"] == "exata":
            situacao = "dentro_de_5%" if alvo and abs(n - alvo) / alvo <= LIMITE_VA4_EXATA else "fora_de_5%"
        elif ic:
            situacao = "dentro_do_ic95" if ic[0] <= n <= ic[1] else "fora_do_ic95"
        else:
            situacao = "estimativa_sem_ic95"
        out.append({"fonte": f["id"], "dominio": f["dominio"], "n_c7_lista": alvo, "contagem_lista": lv["contagem"],
                    "ic95_inferior": ic[0] if ic else "", "ic95_superior": ic[1] if ic else "",
                    "coletados": n, "coletados_dentro": dentro, "coletados_sem_data": sem,
                    "razao": round(n / alvo, 3) if alvo else "", "situacao": situacao, "abaixo_de_100": int(n < MIN_C7)})
    return out


# ----------------------------------------------------------------- tabelas de saida

CAMPOS_INDICE = ["url", "fonte", "dominio", "secao", "slug", "titulo", "data_bruta", "data_origem", "data_iso_utc",
                 "data_local", "data_e_publicacao", "janela", "fiis", "tickers_titulo", "tickers_url", "fiis_por_nome",
                 "tickers_fora_u0", "termo_fii_titulo", "termo_fii_url", "tema_fii_listagem", "relevante", "opiniao_url",
                 "origens", "n_descobertas", "wp_id", "data_api_utc", "data_site_api", "modificado_api_utc",
                 "data_listagem_utc", "sitemap_mes", "fora_padrao_artigo", "warc_arquivo", "warc_posicao", "warc_tamanho",
                 "sha256_pagina_descoberta", "capturado_em_utc"]
CAMPOS_CAPTURAS = ["quando_utc", "fonte", "tipo", "url", "status", "motivo", "bytes", "truncado", "sha256_payload",
                   "tentativa", "segundos", "warc_arquivo", "warc_posicao", "warc_tamanho", "warc_record_id"]
CAMPOS_FONTES = ["fonte", "dominio", "robots_status", "crawl_delay_s", "intervalo_usado_s", "pedidos", "status_http",
                 "parada", "itens_indice", "itens_relevantes", "itens_com_fii", "itens_setoriais", "data_publicacao_min",
                 "data_publicacao_max", "datas_por_origem", "bytes_baixados", "apis"]
CAMPOS_VALIDACOES = ["validacao", "fonte", "item", "n", "n_ok", "proporcao", "limiar", "aprovada", "detalhe"]
CAMPOS_VA4 = ["fonte", "dominio", "n_c7_lista", "contagem_lista", "ic95_inferior", "ic95_superior", "coletados",
              "coletados_dentro", "coletados_sem_data", "razao", "situacao", "abaixo_de_100"]
CAMPOS_CONFERENCIA = ["fonte", "tipo", "url", "titulo", "data_listagem_utc", "data_api_utc", "sitemap_mes"]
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
            **{k: reg.get(k, "") for k in CAMPOS_EXTRA_ITEM}, "data_listagem_utc": reg.get("data_listagem_utc", ""),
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


def resumo_fonte(fonte: dict, col: Coletor, linhas: list[dict], res: dict | None = None) -> dict:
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
            "bytes_baixados": col.bytes_total,
            "apis": json.dumps([{k: v for k, v in a.items() if k != "amostra"} for a in (res or {}).get("apis", [])],
                               ensure_ascii=False, sort_keys=True)}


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
    resumo_f = [resumo_fonte(f, coletores[f["id"]], linhas, resultados.get(f["id"])) for f in fontes]
    validacoes, conferencia = validar_n9(indice, resultados, fontes)
    va4 = conferir_va4(fontes, linhas)
    arquivos = {"cd07b_indice.csv": csv_bytes(linhas, CAMPOS_INDICE),
                "cd07b_capturas.csv": csv_bytes(capturas, CAMPOS_CAPTURAS),
                "cd07b_fontes_resumo.csv": csv_bytes(resumo_f, CAMPOS_FONTES),
                "cd07b_cobertura_fii.csv": csv_bytes(cobertura, CAMPOS_COBERTURA),
                "cd07b_validacoes.csv": csv_bytes(validacoes, CAMPOS_VALIDACOES),
                "cd07b_conferencia_html_api.csv": csv_bytes(conferencia, CAMPOS_CONFERENCIA)}
    if va4:
        arquivos["cd07b_va4_conferencia.csv"] = csv_bytes(va4, CAMPOS_VA4)
    parquet_ok = parquet_disponivel()
    if parquet_ok:
        buf = io.BytesIO()
        pd.DataFrame(linhas, columns=CAMPOS_INDICE).astype(str).to_parquet(buf, index=False)
        arquivos["cd07b_indice.parquet"] = buf.getvalue()
    texto = texto_resumo(fontes, coletores, resultados, linhas, cobertura, info_fnet, info_painel, int(a.meta), segundos,
                         validacoes, va4)
    arquivos["cd07b_resumo.txt"] = texto.encode("utf-8")
    warcs = {}
    for w in escritores:
        warcs[str(w.caminho.relative_to(raiz))] = sha256_arquivo(w.caminho)
    manifesto = {"versao": VERSAO, "revisao_script": REVISAO_SCRIPT, "fase": 1, "criado_em_utc": agora_utc(),
                 "script_sha256": sha256_arquivo(Path(__file__).resolve()), "config": a.config,
                 "config_sha256": sha256_arquivo(cfg_p), "versao_config": cfg.get("versao_config"),
                 "contato_sha256": sha256_bytes(contato.encode()),
                 "user_agent_token": UA_TOKEN, "fontes": [f["id"] for f in fontes], "intervalo_min_s": intervalo,
                 "janela": [JANELA[0].isoformat(), JANELA[1].isoformat()], "meta_documentos_por_fii": int(a.meta),
                 "cd01": {"pasta": a.cd01, "sha256": cd01["sha256"], "n_tickers": len(cd01["tickers"]),
                          "n_nomes": len(cd01["nomes"]), "nomes_ambiguos_excluidos": cd01["nomes_ambiguos_excluidos"]},
                 "fnet": info_fnet, "painel": info_painel, "warc_sha256": warcs, "parquet_indice": parquet_ok,
                 "ambiente": {"python": platform.python_version(), "pandas": versao_pacote("pandas"),
                              "beautifulsoup4": versao_pacote("beautifulsoup4"), "lxml": versao_pacote("lxml"),
                              "pyarrow": versao_pacote("pyarrow"), "PyYAML": versao_pacote("PyYAML")},
                 "validacoes_n9": [{k: v[k] for k in ("validacao", "fonte", "item", "n", "n_ok", "proporcao", "aprovada")}
                                   for v in validacoes],
                 "va4": [{k: v[k] for k in ("fonte", "n_c7_lista", "coletados", "situacao", "abaixo_de_100")} for v in va4],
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
        total_api = 0
        for info in res.get("apis", []):
            tp = info["paginas_inicio"] or 1
            pedidos_write += 1 + tp
            total_api += info["total_inicio"] or 0
            print(f"  api {info['nome']}: tag {info['tag_id']} ({info['tag_slug']}), contagem da tag {info['contagem_tag']}; "
                  f"X-WP-Total {info['total_inicio']} em {info['paginas_inicio']} paginas; pagina 1 com {info['itens']} itens "
                  f"({info['fora_dominio']} fora do dominio, {info['fora_padrao_artigo']} fora do padrao de artigo) "
                  f"({info['parou_por']})")
            if "termos_config" in info:
                print(f"    termos conferidos: {info['termos_conferidos']} de {info['termos_config']}; diferentes: "
                      f"{info['termos_diferentes'][:5]}")
            if "itens_lidos" in info:
                print(f"    itens lidos na pagina 1: {info['itens_lidos']}; com termo de FII ou ticker: {info['itens']}")
            for it in info["amostra"][:3]:
                print(f"    - {it['titulo'][:70]!r} | api_wp: {it['data_iso_utc']} | {it['url']}")
        est_itens += total_api
        for info in res.get("listagens", []):
            pd_ = info["paginas_detectadas"] or 1
            pela_api = math.ceil(total_api / info["itens_pagina1"]) if total_api and info["itens_pagina1"] else None
            pd_ = max(pd_, pela_api or 0)
            pedidos_write += pd_
            est = pd_ * info["itens_pagina1"]
            if not total_api:
                est_itens += est
            print(f"  listagem {info['nome']} (escopo {info['escopo'] or 'pagina inteira'}): {info['itens_pagina1']} noticias "
                  f"na pagina 1; ultima pagina nos links: {info['paginas_detectadas']}; paginas pela API: {pela_api}; "
                  f"estimativa: ~{est} noticias em {pd_} paginas ({info['parou_por']})")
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
                  f"{info['filhos_total']} (mensais na janela: {info['filhos_mensais']}; mensais fora da janela: "
                  f"{info['filhos_mensais_fora_janela']}); relevantes por filho lido: {lidos}; estimativa: ~{est} URLs de FII "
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
    print(f"  fase 2 (textos, proxima revisao): ate ~{n_fase2} noticias (limite superior: API e sitemaps se sobrepoem); "
          f"~{n_fase2 * intervalo / 3600 / max(1, len(fontes)):.0f} h por dominio em media; "
          f"~{n_fase2 * media_pag * razao / 1024 ** 3:.1f} GB de WARC (pagina media {media_pag / 1024:.0f} KB, "
          f"compressao {razao:.2f})")
    rel = [x for x in linhas if x["relevante"]]
    print(f"  amostra desta previa: {len(linhas)} URLs, {len(rel)} relevantes, {sum(1 for x in rel if x['fiis'])} com FII")
    print("\nPara gravar a fase 1: python scripts/cd07b_coletar_portais.py indexar --write")


def texto_resumo(fontes, coletores, resultados, linhas, cobertura, info_fnet, info_painel, meta, segundos,
                 validacoes=(), va4=()) -> str:
    out = [f"{VERSAO} {REVISAO_SCRIPT} - fase 1 (indice de manchetes) - {agora_utc()}", f"duracao: {segundos / 3600:.2f} h", ""]
    for f in fontes:
        col, res = coletores[f["id"]], resultados.get(f["id"], {})
        meus = [x for x in linhas if x["fonte"] == f["id"]]
        out.append(f"[{f['id']}] pedidos {col.n_pedidos}; status {dict(col.status)}; robots {col.robots_status}; "
                   f"intervalo {col.intervalo:.0f} s; parada: {col.parado or 'nao'}")
        for info in res.get("apis", []):
            out.append(f"  api {info['nome']}: tag {info['tag_id']} (contagem {info['contagem_tag']}); X-WP-Total inicio "
                       f"{info['total_inicio']}, fim {info['total_fim']}; {info['paginas_lidas']} paginas; {info['ids_distintos']} "
                       f"ids distintos; {info['fora_dominio']} fora do dominio; {info['fora_padrao_artigo']} fora do padrao "
                       f"de artigo; parou por {info['parou_por']}")
            if "termos_config" in info:
                out.append(f"    termos conferidos {info['termos_conferidos']} de {info['termos_config']}; diferentes: "
                           f"{info['termos_diferentes']}")
            if "itens_lidos" in info:
                out.append(f"    itens lidos {info['itens_lidos']}; com termo de FII ou ticker {info['itens']}")
        for info in res.get("listagens", []):
            out.append(f"  listagem {info['nome']}: {info['paginas_lidas']} paginas; {info['itens_novos']} URLs distintas; "
                       f"parou por {info['parou_por']}")
        for info in res.get("sitemaps", []):
            out.append(f"  sitemap {info['nome']}: {info['filhos_lidos']} filhos lidos ({info['filhos_mensais']} mensais na "
                       f"janela; {info['filhos_mensais_fora_janela']} fora); {info['urls_lidas']} URLs; "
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
    if validacoes:
        out += ["", "Validacoes V-N9 (limiares fixados antes do --write):"]
        for v in validacoes:
            out.append(f"  {v['validacao']} {v['fonte']}/{v['item']}: {v['n_ok']} de {v['n']} ({v['proporcao']}); "
                       f"aprovada: {v['aprovada'] if v['aprovada'] != '' else 'sem dados'}")
    if va4:
        out += ["", "V-A4 (so relatada, V-A4a): itens de FII coletados na janela x contagem C7 da lista v1:"]
        for v in va4:
            ic = f"; IC95% {v['ic95_inferior']} a {v['ic95_superior']}" if v["ic95_inferior"] != "" else ""
            out.append(f"  {v['fonte']}: coletados {v['coletados']} (sem data {v['coletados_sem_data']}); lista "
                       f"{v['n_c7_lista']} ({v['contagem_lista']}{ic}); razao {v['razao']}; {v['situacao']}"
                       f"{'; ABAIXO DE 100' if v['abaixo_de_100'] else ''}")
    out += ["", "Portao G1: ver cd07b_cobertura_fii.csv, cd07b_fontes_resumo.csv e cd07b_validacoes.csv antes da fase 2."]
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
                "apis": [{"nome": "tag_fiis_api", "tipo": "wp_posts_tag", "base": f"{B}/wp-json/wp/v2/", "tag_id": 7,
                          "tag_slug": "fiis", "por_pagina": 2, "tema_fii": True, "min_hifens": 3,
                          "padrao_artigo": r"^https://www\.exemplo\.com\.br/noticias/(?!tags/|page/)[a-z0-9-]+/$"}],
                "listagens": [{"nome": "tag_fiis", "url": f"{B}/noticias/tags/fiis/", "pagina": "{url}page/{n}/",
                               "padrao_paginas": r"/noticias/tags/fiis/page/(\d+)/", "escopo": "main",
                               "padrao_artigo": r"^https://www\.exemplo\.com\.br/noticias/(?!tags/|page/)[a-z0-9-]+/$",
                               "min_hifens": 3, "tema_fii": True, "max_paginas": 50,
                               "exemplos_sim": [f"{B}/noticias/hglg11-compra-galpao-em-sp/"],
                               "exemplos_nao": [f"{B}/noticias/tags/fiis/", f"{B}/noticias/curta/"]},
                              {"nome": "repetida", "url": f"{B}/noticias/tags/repetida/", "pagina": "{url}page/{n}/",
                               "padrao_artigo": r"^https://www\.exemplo\.com\.br/noticias/(?!tags/|page/)[a-z0-9-]+/$",
                               "min_hifens": 3, "tema_fii": True, "max_paginas": 50}],
                "sitemaps": [{"nome": "noticias", "url": f"{B}/sitemap_index.xml", "filhos": r"post-sitemap\d*\.xml",
                              "filhos_mensais": r"msm-post-sitemap-(\d{4})-(\d{2})\.xml",
                              "padrao_artigo": r"^https://www\.exemplo\.com\.br/noticias/(?!tags/|page/)[a-z0-9-]+/$",
                              "min_hifens": 3, "relevancia": "fii"},
                             {"nome": "quebrado", "url": f"{B}/sitemap_quebrado.xml",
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
      </main><aside><a href="/noticias/selic-sobe-amanha-de-novo/">Mais lidas: Selic sobe amanhã de novo</a></aside><nav><a href="/noticias/tags/fiis/page/2/?utm_campaign=z">2</a> <a href="/noticias/tags/fiis/page/3/">3</a></nav>
      </body></html>"""
    p2 = """<html><body><main>
      <div class="item"><a href="/noticias/fundo-kinea-renda-imobiliaria-anuncia-emissao/">Fundo Kinea Renda Imobiliária anuncia emissão</a>
        <p>05/01/2019</p></div>
      <div class="item"><a href="/noticias/kinea-renda-imobiliaria-patrocina-evento-esportivo/">Kinea Renda Imobiliária patrocina evento esportivo</a>
        <p>06/01/2026</p></div>
      </main></body></html>"""
    rep = f"""<html><body><a href="{B}/noticias/hglg11-compra-galpao-em-sp/">HGLG11 compra galpão em SP</a></body></html>"""
    robots = ("User-agent: ClaudeBot\nDisallow: /\n\nUser-agent: *\nDisallow: /privado/\nCrawl-delay: 7\n"
              f"Sitemap: {B}/sitemap_index.xml\n")
    idx = _sitemap_xml([(f"{B}/post-sitemap.xml", "2026-11-19"), (f"{B}/post-sitemap2.xml", "2026-11-20"),
                        (f"{B}/category-sitemap.xml", "2026-11-20"), (f"{B}/msm-post-sitemap-2009-12.xml", "2020-01-01"),
                        (f"{B}/msm-post-sitemap-2019-05.xml", "2023-05-22"), (f"{B}/msm-post-sitemap-2026-09.xml", "2026-09-30")],
                       indice=True)
    msm = _sitemap_xml([(f"{B}/noticias/xpml11-reduz-dividendo-em-maio/", "2019-05-04T10:00:00-03:00"),
                        (f"{B}/noticias/knri11-vende-imovel-em-campinas/", "2019-05-20T10:00:00-03:00"),
                        (f"{B}/noticias/dolar-fecha-em-alta-na-sexta/", "2019-05-21T10:00:00-03:00")])
    api = validar_config(json.loads(json.dumps(CFG_TESTE)))["fontes"][0]["apis"][0]

    def post(i, link, date_local, date_gmt, titulo):
        return {"id": i, "date": date_local, "date_gmt": date_gmt, "modified": date_local, "modified_gmt": date_gmt,
                "link": link, "title": {"rendered": titulo}}
    pag1 = [post(101, f"{B}/noticias/xpml11-reduz-dividendo-em-maio/", "2019-05-03T10:00:00", "2019-05-03T13:00:00",
                 "XPML11 reduz dividendo em maio"),
            post(102, f"{B}/noticias/hglg11-compra-galpao-em-sp/", "2026-11-20T12:00:00", "2026-11-20T15:00:00",
                 "HGLG11 compra galpão em SP")]
    pag2 = [post(103, f"{B}/noticias/knri11-renova-contrato-de-locacao/", "2018-03-10T09:00:00", "2018-03-10T12:00:00",
                 "Fundos imobili&aacute;rios &#8211; <em>KNRI11</em> renova contrato"),
            post(104, "https://www.outro.com.br/noticias/link-fora-do-dominio-aqui/", "2018-03-11T09:00:00",
                 "2018-03-11T12:00:00", "Fora do dominio")]
    cab_api = {"Content-Type": "application/json; charset=UTF-8", "X-WP-Total": "4", "X-WP-TotalPages": "3"}
    rotas_api = {url_tag_api(api): (200, {"Content-Type": "application/json"},
                                    json.dumps({"id": 7, "count": 5, "slug": "fiis", "link": f"{B}/noticias/tags/fiis/"}).encode()),
                 url_posts_api(api, 1): (200, cab_api, json.dumps(pag1).encode()),
                 url_posts_api(api, 2): (200, cab_api, json.dumps(pag2).encode()),
                 url_posts_api(api, 3): (400, {"Content-Type": "application/json"},
                                         json.dumps({"code": "rest_post_invalid_page_number"}).encode())}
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
            f"{B}/msm-post-sitemap-2019-05.xml": (200, {"Content-Type": "text/xml"}, msm),
            f"{B}/sitemap_quebrado.xml": (301, {"Location": "/"}, b""),
            f"{B}/": (200, {"Content-Type": "text/html; charset=UTF-8"}, b"<!doctype html><html><body>inicio</body></html>"),
            **rotas_api,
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


def _testes_110(checa: Callable[[bool, str], None]) -> None:
    """Revisao 1.1.0: wp_posts_termos (N1a), wp_posts_tipo (N2a), V-A4 e validacao da configuracao v3."""
    B2 = "https://www.novo.com.br"
    base = f"{B2}/wp-json/wp/v2/"
    pad = r"^https://www\.novo\.com\.br/(?!tag/|page/)[^?#]*[a-z0-9-]+/?$"
    fonte_cfg = {"id": "novo", "dominio": "www.novo.com.br", "lista_v1": {"n_c7": 4, "contagem": "exata"},
                 "apis": [{"nome": "termos", "tipo": "wp_posts_termos", "base": base, "por_pagina": 2, "padrao_artigo": pad,
                           "min_hifens": 1,
                           "termos": {"tags": [{"id": 1, "slug": "fii"}, {"id": 2, "slug": "fiis"}, {"id": 3, "slug": "ifix"}],
                                      "categories": [{"id": 10, "slug": "fundos-imobiliarios"}]}},
                          {"nome": "tipo_news", "tipo": "wp_posts_tipo", "base": base, "rota": "news", "padrao_artigo": pad,
                           "min_hifens": 1, "tema_fii": True}]}
    cfg_t = {"intervalo_min_s": 5, "fontes": [json.loads(json.dumps(fonte_cfg))]}
    cfg_ok = validar_config(cfg_t)
    f0 = cfg_ok["fontes"][0]
    checa(f0["apis"][0]["tipo"] == "wp_posts_termos" and f0["apis"][1]["tema_fii"] is False,
          "1.1.0: tipos novos aceitos; tipo de post nunca e tema de FII (N2a)")
    for desc, mexe in [("tipo desconhecido", lambda c: c["fontes"][0]["apis"][0].update(tipo="wp_outra")),
                       ("termos sem ids", lambda c: c["fontes"][0]["apis"][0].update(termos={"tags": [], "categories": []})),
                       ("id repetido", lambda c: c["fontes"][0]["apis"][0]["termos"]["tags"].append({"id": 1, "slug": "x"})),
                       ("taxonomia desconhecida", lambda c: c["fontes"][0]["apis"][0]["termos"].update(autores=[])),
                       ("rota invalida", lambda c: c["fontes"][0]["apis"][1].update(rota="../posts")),
                       ("tipo sem rota", lambda c: c["fontes"][0]["apis"][1].pop("rota")),
                       ("lista_v1 invalida", lambda c: c["fontes"][0].update(lista_v1={"n_c7": "4", "contagem": "exata"})),
                       ("ic95 invertido", lambda c: c["fontes"][0].update(lista_v1={"n_c7": 4, "contagem": "estimativa",
                                                                                  "ic95": [9, 1]}))]:
        ruim = {"intervalo_min_s": 5, "fontes": [json.loads(json.dumps(fonte_cfg))]}
        mexe(ruim)
        try:
            validar_config(ruim)
            recusou = False
        except SystemExit:
            recusou = True
        checa(recusou, f"1.1.0: configuracao com {desc} e recusada")

    def post(i, link, titulo, data="2020-05-01T10:00:00"):
        return {"id": i, "date": data, "date_gmt": data, "modified": data, "modified_gmt": data, "link": link,
                "title": {"rendered": titulo}}
    J = lambda obj, tot=None, tp=None: (200, {"Content-Type": "application/json",
                                             **({"X-WP-Total": str(tot), "X-WP-TotalPages": str(tp)} if tot is not None else {})},
                                        json.dumps(obj).encode())
    api_t, api_n = f0["apis"]
    rotas = {f"{B2}/robots.txt": (200, {"Content-Type": "text/plain"}, b"User-agent: *\nDisallow:\n"),
             url_termos_conferir(api_t, "tags", [1, 2, 3]): J([{"id": 1, "slug": "fii", "count": 5},
                                                              {"id": 2, "slug": "fiis", "count": 3},
                                                              {"id": 3, "slug": "outro-nome", "count": 9}]),
             url_termos_conferir(api_t, "categories", [10]): J([{"id": 10, "slug": "fundos-imobiliarios", "count": 4}]),
             url_posts_termos(api_t, "tags", [1, 2], 1): J([post(11, f"{B2}/mercado/fii-um-sobe/", "FII um sobe"),
                                                           post(12, f"{B2}/mercado/fii-dois-cai/", "FII dois cai")], 3, 2),
             url_posts_termos(api_t, "tags", [1, 2], 2): J([post(13, f"{B2}/mercado/ifix-fecha-alta/", "IFIX fecha em alta")], 3, 2),
             url_posts_termos(api_t, "categories", [10], 1): J([post(12, f"{B2}/mercado/fii-dois-cai/", "FII dois cai"),
                                                               post(14, f"{B2}/mercado/aluguel-de-galpoes/", "Aluguel de galpoes")], 2, 1),
             url_posts_tipo(api_n, 1): J([post(21, f"{B2}/news/fundo-imobiliario-anuncia-dividendo/", "Fundo imobiliario anuncia dividendo"),
                                          post(22, f"{B2}/news/hglg11-compra-galpao-novo/", "Compra de galpao"),
                                          post(23, f"{B2}/news/ibovespa-sobe-hoje-forte/", "Ibovespa sobe hoje"),
                                          post(24, "https://outro.com.br/news/fii-fora/", "FII fora do dominio")], 4, 1)}
    cas = Casador(["HGLG11", "XPML11"])

    def rodar(write: bool, rot: dict | None = None):
        fake = _Falso(rot or rotas)
        col = Coletor("novo", "www.novo.com.br", montar_ua("<e-mail removido>"), 5, abrir=fake, dormir=lambda s: None,
                      relogio=lambda: 0.0)
        ind = Indice()
        res = executar_fonte(f0, col, ind, cas, write)
        return fake, col, ind, res
    fake, col, ind, res = rodar(True)
    nomes = [a["nome"] for a in res["apis"]]
    checa(nomes == ["termos:tags", "termos:categories", "tipo_news"], f"1.1.0: uma linha por taxonomia e uma do tipo {nomes}")
    it_t, it_c, it_n = res["apis"]
    checa(it_t["termos_conferidos"] == 2 and it_t["termos_diferentes"] == ["3:ifix->outro-nome"] and it_t["contagem_tag"] == 8,
          "N1a: id com slug diferente fica de fora e e relatado")
    checa(fake.chamadas[url_posts_termos(api_t, "tags", [1, 2], 1)] == 1
          and fake.chamadas[url_posts_termos(api_t, "tags", [1, 2, 3], 1)] == 0, "N1a: so os ids conferidos vao no pedido")
    u1 = url_posts_termos(api_t, "tags", [1, 2], 1)
    checa("after=2010-01-03T23%3A59%3A59" in u1 and "before=2026-08-11T00%3A00%3A00" in u1 and "orderby=id" in u1
          and "order=asc" in u1 and "after=" in url_posts_tipo(api_n, 1) and "before=" in url_posts_tipo(api_n, 1),
          "1.1.0: pedidos so na janela, em ordem crescente de id")
    checa(it_t["paginas_lidas"] == 2 and it_t["ids_distintos"] == 3 == it_t["total_inicio"] and it_t["parou_por"] == "ultima_pagina"
          and it_c["ids_distintos"] == 2 and it_c["itens"] == 2, "N1a: paginacao por taxonomia")
    urls_termos = {u for u, r in ind.itens.items() if any(o.startswith("api:termos") for o in r["origens"])}
    checa(len(urls_termos) == 4 and ind.itens[f"{B2}/mercado/fii-dois-cai/"]["origens"] == {"api:termos:tags", "api:termos:categories"},
          "N1a: tags e categorias se juntam pela URL")
    checa(all(ind.itens[u]["tema_fii_listagem"] == 1 for u in urls_termos), "N1a: itens das tags e categorias de FII sao tema de FII")
    checa(it_n["itens_lidos"] == 3 and it_n["itens"] == 2 and it_n["fora_dominio"] == 1 and it_n["ids_distintos"] == 4
          and f"{B2}/news/ibovespa-sobe-hoje-forte/" not in ind.itens, "N2a: so entram itens com termo de FII ou ticker")
    checa(ind.itens[f"{B2}/news/hglg11-compra-galpao-novo/"]["tema_fii_listagem"] == 0
          and ind.itens[f"{B2}/news/fundo-imobiliario-anuncia-dividendo/"]["data_origem"] == "api_wp",
          "N2a: item do tipo nao e tema de FII e tem a data da API")
    linhas = montar_indice(ind, cas)
    checa(all(x["relevante"] for x in linhas) and len(linhas) == 6, "1.1.0: tudo o que entra no indice e relevante")
    vals, _conf = validar_n9(ind, {"novo": res}, [f0])
    a9 = [v for v in vals if v["validacao"] == "V-N9a"]
    checa(len(a9) == 3 and all(v["aprovada"] == 1 for v in a9), "V-N9a vale para cada taxonomia e para o tipo")
    fake2, col2, ind2, res2 = rodar(False)
    checa(fake2.chamadas[url_posts_termos(api_t, "tags", [1, 2], 2)] == 0 and res2["apis"][0]["parou_por"] == "previa_so_pagina_1",
          "previa: so a pagina 1 dos tipos novos")
    rot3 = dict(rotas)
    rot3[url_termos_conferir(api_t, "tags", [1, 2, 3])] = J([{"id": 1, "slug": "x"}, {"id": 2, "slug": "y"}])
    fake3, _c3, _i3, res3 = rodar(True, rot3)
    checa(res3["apis"][0]["parou_por"] == "termos_diferentes" and res3["apis"][0]["termos_diferentes"][2] == "3:ifix->ausente"
          and not any(k.startswith(f"{base}posts?tags=") for k in fake3.chamadas), "N1a: sem id conferido, nada e lido")
    rot4 = dict(rotas)
    rot4[url_termos_conferir(api_t, "tags", [1, 2, 3])] = (500, {}, b"erro")
    _f4, _c4, _i4, res4 = rodar(True, rot4)
    checa(res4["apis"][0]["parou_por"] == "termos_http_500" and res4["apis"][1]["itens"] == 2 and res4["apis"][2]["itens"] == 2,
          "N1a: falha na conferencia de uma taxonomia nao impede as outras leituras")
    # V-A4
    va = conferir_va4([f0], linhas)
    checa(len(va) == 1 and va[0]["coletados"] == 6 and va[0]["situacao"] == "fora_de_5%" and va[0]["abaixo_de_100"] == 1,
          f"V-A4: contagem exata fora de 5% e marca abaixo de 100 {va}")
    f_ex = dict(f0, lista_v1={"n_c7": 6, "contagem": "exata"})
    f_ic = dict(f0, lista_v1={"n_c7": 9, "contagem": "estimativa", "ic95": [5, 12]})
    f_ic2 = dict(f0, lista_v1={"n_c7": 9, "contagem": "estimativa", "ic95": [7, 12]})
    f_sem = dict(f0, lista_v1={"n_c7": 9, "contagem": "estimativa"})
    sits = [conferir_va4([f], linhas)[0]["situacao"] for f in (f_ex, f_ic, f_ic2, f_sem)]
    checa(sits == ["dentro_de_5%", "dentro_do_ic95", "fora_do_ic95", "estimativa_sem_ic95"], f"V-A4: situacoes {sits}")
    sem_data = [dict(x, janela="sem_data") if i == 0 else dict(x) for i, x in enumerate(linhas)]
    sem_data.append(dict(linhas[1], url="u-antes", janela="antes"))
    v2 = conferir_va4([f_ex], sem_data)[0]
    checa(v2["coletados"] == 6 and v2["coletados_sem_data"] == 1 and v2["coletados_dentro"] == 5,
          "V-A4: conta os sem data e deixa de fora os de fora da janela")
    checa(conferir_va4([dict(f0, lista_v1=None)], linhas) == [], "V-A4: fonte sem lista_v1 fica de fora")
    txt = texto_resumo([f0], {"novo": col}, {"novo": res}, linhas, [], {}, {}, 200, 1.0, vals, va)
    checa("V-A4 (so relatada" in txt and "termos conferidos 2 de 3" in txt and "itens lidos 3" in txt,
          "1.1.0: resumo mostra V-A4, termos conferidos e itens lidos")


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
    checa(t == "sitemapindex" and len(regs) == 6, "indice de sitemaps")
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
    itens, maxp, esc_ok = analisar_listagem(rotas[f"{B}/noticias/tags/fiis/"][2].decode(), lst["url"], lst["_re_artigo"],
                                            lst["_re_paginas"], 3, lst["escopo"])
    por = {x["url"]: x for x in itens}
    checa(maxp == 3 and esc_ok, f"ultima pagina detectada {maxp} (paginacao fora do escopo continua valendo)")
    todos, _, _ = analisar_listagem(rotas[f"{B}/noticias/tags/fiis/"][2].decode(), lst["url"], lst["_re_artigo"],
                                    lst["_re_paginas"], 3)
    checa(f"{B}/noticias/selic-sobe-amanha-de-novo/" in {x["url"] for x in todos}
          and f"{B}/noticias/selic-sobe-amanha-de-novo/" not in por, "escopo: barra lateral fica fora")
    vazio, mp2, ok2 = analisar_listagem("<html><body><div><a href='/noticias/a-b-c-d/'>x</a>"
                                        "<a href='/noticias/tags/fiis/page/9/'>9</a></div></body></html>", lst["url"],
                                        lst["_re_artigo"], lst["_re_paginas"], 3, "main .news-list")
    checa(vazio == [] and not ok2 and mp2 == 9, "escopo nao encontrado e sinalizado")
    checa(set(por) == {f"{B}/noticias/hglg11-compra-galpao-em-sp/", f"{B}/noticias/xpml11-reduz-dividendo-em-maio/",
                       f"{B}/noticias/fundos-imobiliarios-o-que-esperar-de-2027/"}, f"links de noticia {sorted(por)}")
    h = por[f"{B}/noticias/hglg11-compra-galpao-em-sp/"]
    checa(h["titulo"] == "HGLG11 compra galpão em SP" and h["data_origem"] == "listagem_texto"
          and h["data_iso_utc"] == "2026-11-20T15:00:00+00:00", f"item com data BR {h}")
    x = por[f"{B}/noticias/xpml11-reduz-dividendo-em-maio/"]
    checa(x["data_origem"] == "listagem_time" and x["data_iso_utc"] == "2019-05-03T13:00:00+00:00", f"item com <time> {x}")
    checa(por[f"{B}/noticias/fundos-imobiliarios-o-que-esperar-de-2027/"]["data_origem"] == "relativa", "data relativa")
    # API do WordPress (F1a)
    api = cfg["fontes"][0]["apis"][0]
    checa(titulo_api({"rendered": "Fundos imobili&aacute;rios &#8211; <em>KNRI11</em> renova"}) ==
          "Fundos imobiliários – KNRI11 renova", "titulo da API sem tags e com entidades decodificadas")
    it = item_api({"id": 9, "date": "2019-05-03T10:00:00", "date_gmt": "2019-05-03T13:00:00", "modified_gmt": "0000-00-00T00:00:00",
                   "link": f"{B}/noticias/xpml11-reduz-dividendo-em-maio/?utm_source=x", "title": {"rendered": "XPML11"}},
                  api, "www.exemplo.com.br")
    checa(it["data_iso_utc"] == "2019-05-03T13:00:00+00:00" and it["data_origem"] == "api_wp" and it["modificado_api_utc"] == ""
          and it["url"] == f"{B}/noticias/xpml11-reduz-dividendo-em-maio/" and it["fora_padrao_artigo"] == "0"
          and it["data_site_api"] == "2019-05-03T10:00:00", f"item da API {it}")
    checa(item_api({"id": 1, "link": "https://www.outro.com.br/x-y-z-w/"}, api, "www.exemplo.com.br") is None,
          "link da API fora do dominio fica fora")
    checa(item_api({"id": 2, "date": "2020-01-02T09:00:00", "link": f"{B}/noticias/sem-data-gmt-aqui/"}, api,
                   "www.exemplo.com.br")["data_iso_utc"] == "2020-01-02T12:00:00+00:00", "sem date_gmt: fuso de Sao Paulo")
    checa(PRIORIDADE_DATA["api_wp"] < PRIORIDADE_DATA["listagem_time"] and "api_wp" in DATAS_PUBLICACAO,
          "data da API no topo da prioridade e conta como publicacao")
    sm_cfg = cfg["fontes"][0]["sitemaps"][0]
    esc, fora = escolher_filhos([f"{B}/post-sitemap.xml", f"{B}/msm-post-sitemap-2009-12.xml", f"{B}/msm-post-sitemap-2010-01.xml",
                                 f"{B}/msm-post-sitemap-2026-08.xml", f"{B}/msm-post-sitemap-2026-09.xml",
                                 f"{B}/category-sitemap.xml"], sm_cfg)
    checa(esc == [(f"{B}/post-sitemap.xml", ""), (f"{B}/msm-post-sitemap-2010-01.xml", "2010-01"),
                  (f"{B}/msm-post-sitemap-2026-08.xml", "2026-08")] and fora == 2, f"filhos mensais so na janela {esc}")
    colx = Coletor("exemplo", "www.exemplo.com.br", montar_ua("<e-mail removido>"), 5,
                   abrir=_Falso({url_tag_api(api): (200, {}, b'{"id": 7, "slug": "outra", "count": 3}')}),
                   dormir=lambda s: None, relogio=lambda: 0.0)
    colx.robots = urllib.robotparser.RobotFileParser()
    colx.robots.parse(["User-agent: *", "Disallow:"])
    ix = executar_api(cfg["fontes"][0], api, colx, Indice(), True)
    checa(ix["parou_por"].startswith("tag_diferente") and colx.n_pedidos == 1, "tag com slug diferente: API nao e lida")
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
            api_t = validar_config(json.loads(json.dumps(CFG_TESTE)))["fontes"][0]["apis"][0]
            checa(f1.chamadas[f"{B}/noticias/tags/fiis/page/2/"] == 0 and f1.chamadas[f"{B}/category-sitemap.xml"] == 0
                  and f1.chamadas[url_posts_api(api_t, 2)] == 0 and f1.chamadas[url_posts_api(api_t, 1)] == 1
                  and sum(f1.chamadas.values()) <= 12, f"previa com poucos pedidos {dict(f1.chamadas)}")
            checa("robots.txt respondeu 403" in saida, "dominio com robots 403 para")
            checa("X-WP-Total 4 em 3 paginas" in saida and "paginas pela API: 2" in saida, "previa usa o total da API")
            checa("nao_xml:text/html" in saida, "sitemap que devolve HTML vira nao_xml")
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
                         f"{B}/noticias/hctr11-tem-novo-gestor-confirmado/", f"{B}/noticias/knri11-renova-contrato-de-locacao/",
                         f"{B}/noticias/knri11-vende-imovel-em-campinas/"}
            checa(set(idx) == esperadas, f"indice {sorted(set(idx) ^ esperadas)}")
            checa(f2.chamadas[f"{B}/noticias/tags/fiis/page/3/"] == 1 and f2.chamadas[f"{B}/noticias/tags/fiis/page/4/"] == 0,
                  "para na pagina 404")
            checa(f2.chamadas[f"{B}/noticias/tags/repetida/page/4/"] == 1 and f2.chamadas[f"{B}/noticias/tags/repetida/page/5/"] == 0,
                  "para apos 3 paginas sem itens novos na propria listagem (a API ja tinha registrado os itens)")
            checa(f2.chamadas[f"{B}/category-sitemap.xml"] == 0, "sitemap fora do filtro nao e lido")
            checa(f2.chamadas[f"{B}/msm-post-sitemap-2019-05.xml"] == 1 and f2.chamadas[f"{B}/msm-post-sitemap-2009-12.xml"] == 0
                  and f2.chamadas[f"{B}/msm-post-sitemap-2026-09.xml"] == 0, "sitemaps mensais so na janela do painel")
            checa(f2.chamadas[url_posts_api(api_t, 3)] == 1 and f2.chamadas[url_posts_api(api_t, 4)] == 0,
                  "API para no erro 400 de pagina inexistente")
            checa(any(c.get("Accept") == ACEITAR_JSON for c in f2.cabecalhos_vistos), "pedidos da API pedem JSON")
            checa(f"{B}/noticias/selic-sobe-amanha-de-novo/" not in idx, "barra lateral fora do indice")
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
            checa(cob["KNRI11"]["n_noticias_indice"] == "3", f"KNRI11: nome com contexto, API e sitemap mensal {cob['KNRI11']}")
            xr = idx[f"{B}/noticias/xpml11-reduz-dividendo-em-maio/"]
            checa(xr["data_origem"] == "api_wp" and xr["wp_id"] == "101" and xr["sitemap_mes"] == "2019-05"
                  and xr["data_listagem_utc"] == "2019-05-03T13:00:00+00:00" and xr["data_site_api"] == "2019-05-03T10:00:00"
                  and "api:tag_fiis_api" in xr["origens"] and "listagem:tag_fiis" in xr["origens"]
                  and "sitemap:noticias" in xr["origens"], f"item com API, listagem e sitemap mensal {xr}")
            kr = idx[f"{B}/noticias/knri11-renova-contrato-de-locacao/"]
            checa(kr["titulo"] == "Fundos imobiliários – KNRI11 renova contrato" and kr["fiis"] == "KNRI11"
                  and kr["janela"] == "dentro" and kr["tema_fii_listagem"] == "1", f"item so da API {kr}")
            checa(idx[f"{B}/noticias/knri11-vende-imovel-em-campinas/"]["sitemap_mes"] == "2019-05", "sitemap_mes registrado")
            val = {(r["validacao"], r["item"]): r for r in
                   csv.DictReader(io.StringIO((pub / "cd07b_validacoes.csv").read_text(encoding="utf-8-sig")))}
            checa(val[("V-N9a", "tag_fiis_api")]["n_ok"] == "4" and val[("V-N9a", "tag_fiis_api")]["aprovada"] == "1",
                  f"V-N9a {val.get(('V-N9a', 'tag_fiis_api'))}")
            checa(val[("V-N9b", "itens_html_na_api")]["n"] == "5" and val[("V-N9b", "itens_html_na_api")]["n_ok"] == "2"
                  and val[("V-N9b", "itens_html_na_api")]["aprovada"] == "0", f"V-N9b itens {val.get(('V-N9b', 'itens_html_na_api'))}")
            checa(val[("V-N9b", "datas_no_minuto")]["n_ok"] == "2" and val[("V-N9b", "datas_no_minuto")]["aprovada"] == "1",
                  f"V-N9b datas {val.get(('V-N9b', 'datas_no_minuto'))}")
            checa(val[("V-N9c", "mes_sitemap_x_api")]["n"] == "1" and val[("V-N9c", "mes_sitemap_x_api")]["aprovada"] == "1",
                  f"V-N9c {val.get(('V-N9c', 'mes_sitemap_x_api'))}")
            conf = Counter(r["tipo"] for r in csv.DictReader(io.StringIO(
                (pub / "cd07b_conferencia_html_api.csv").read_text(encoding="utf-8-sig"))))
            checa(conf == Counter({"so_html": 3, "so_api": 1}), f"conferencia HTML x API {conf}")
            checa(len(man["validacoes_n9"]) == 4, "validacoes no manifesto")
            checa(cob["XPML11"]["n_sem_data_publicacao"] == "1", "noticia so com data de modificacao fica marcada")
            fontes = {r["fonte"]: r for r in csv.DictReader(io.StringIO((pub / "cd07b_fontes_resumo.csv").read_text(encoding="utf-8-sig")))}
            checa(fontes["fechado"]["parada"].startswith("robots.txt respondeu 403") and fontes["exemplo"]["parada"] == "",
                  "resumo por fonte")
            apis_r = json.loads(fontes["exemplo"]["apis"])
            checa(apis_r[0]["total_inicio"] == 4 and apis_r[0]["fora_dominio"] == 1 and apis_r[0]["paginas_lidas"] == 2
                  and apis_r[0]["parou_por"] == "http_400:rest_post_invalid_page_number", f"resumo da API {apis_r}")
            txt = (pub / "cd07b_resumo.txt").read_text(encoding="utf-8")
            checa("Portao G1" in txt and "V-N9a" in txt and "V-N9c" in txt, "resumo")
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
    _testes_110(checa)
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
