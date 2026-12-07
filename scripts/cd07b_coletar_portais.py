#!/usr/bin/env python3
"""CD07b - coleta de noticias em portais sobre FIIs. Revisao 1.2.0: FASE 1 (indice de manchetes) e FASE 2 (texto).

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
Revisao 1.2.0 aprovada em 29/11/2026 ("ok", 8h56): PROPOSTA_CD07b_rev120_fase2_v1.md, com F1a, F2a, F3a e F4a.
Acrescenta a fase 2, em dois subcomandos separados, sem mudar a fase 1:
  - coletar: baixa para o WARC as paginas do plano (F1a: as 41.473 com data na janela e as 1.011 com data so pelo
    'lastmod' marcada depois; total 42.484), na ordem sorteada com semente fixa por dominio (F2a), com o robots.txt,
    o ritmo e as paradas da E7a; retomavel; as falhas ganham ate 2 passadas a mais, cada uma pelo menos 12 h depois
    do fim da anterior (F3a); 404 e 410 ficam como 'removida';
  - extrair: sem rede, a partir do WARC: texto e titulo (trafilatura), data de publicacao (API do site > JSON-LD
    datePublished > article:published_time > htmldate original extensivo), data de atualizacao em campo separado,
    tres sha256 (original, extraido, normalizado), marcas automaticas da F4a e V-N7. Saida em staging, fora do CD02
    ate o portao G2 (V-N2, V-N6 e V-N7). O texto fica so no arquivo de textos, no WSL (D2).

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
O que NAO faz: nao entra em login ou area de assinante, nao coleta comentarios nem forum, nao contorna bloqueio,
nao segue redirecionamento para outro dominio (fica registrado como 'externo').

Ritmo e paradas (E7): uma conexao por dominio, pelo menos 5 s entre pedidos (ou o Crawl-delay, se maior);
pausa pelo Retry-After em 429/503; o dominio para apos 5 respostas 429/403 seguidas ou 10 timeouts seguidos.

Uso (raiz do projeto, .venv_gilberto ativo):
  python scripts/cd07b_coletar_portais.py --self-test                 # testes offline
  python scripts/cd07b_coletar_portais.py indexar                     # previa: poucos pedidos, nada gravado
  python scripts/cd07b_coletar_portais.py indexar --write             # fase 1 completa: WARC + indice publicado
  python scripts/cd07b_coletar_portais.py indexar --fontes fiis,exame --output-dir data/text_corpus/registry/cd07b_indice_v2 --write
  python scripts/cd07b_coletar_portais.py coletar                     # fase 2, previa: 2 paginas por fonte, nada gravado
  python scripts/cd07b_coletar_portais.py coletar --write             # fase 2: baixa (ou retoma) para o WARC
  python scripts/cd07b_coletar_portais.py extrair                     # previa da extracao (3 paginas por fonte)
  python scripts/cd07b_coletar_portais.py extrair --write             # extracao completa, sem rede, em staging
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
import random
import re
import shutil
import signal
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
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from concurrent.futures import wait as futures_wait
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable

import pandas as pd

VERSAO = "CD07b_v1"
REVISAO_SCRIPT = "1.2.0"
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


# ----------------------------------------------------------------- FASE 2: texto das noticias (revisao 1.2.0)
#
# Proposta aprovada em 29/11/2026, 8h56 ("ok"): PROPOSTA_CD07b_rev120_fase2_v1.md, com F1a, F2a, F3a e F4a.
#   coletar: so baixa as paginas para o WARC (E7a: robots.txt, 1 conexao por dominio, >= 5 s, paradas);
#            F1a: janela + 'lastmod' depois; F2a: ordem sorteada com semente fixa por dominio;
#            F3a: retomavel; ate 2 passadas a mais, cada uma >= 12 h depois do fim da anterior; 404/410 = removida.
#   extrair: sem rede, a partir do WARC: texto (trafilatura), datas (ordem fixada na secao 5 da proposta),
#            tres sha256, marcas automaticas (F4a) e V-N7. Saida em staging, fora do CD02 ate o portao G2.

INDICES_FASE2 = ("data/text_corpus/registry/cd07b_indice_v1", "data/text_corpus/registry/cd07b_indice_v2",
                 "data/text_corpus/registry/cd07b_indice_v3", "data/text_corpus/registry/cd07b_indice_v3_rep")
FASE2_DIR = "data/text_corpus/raw/portais/_cd07b_fase2"     # plano, eventos e resumos das sessoes (so acrescimos)
FASE2_LOGS = "logs/cd07b_fase2"                             # progresso e trava (arquivos de trabalho)
TEXTOS_PADRAO = "data/text_corpus/staging/cd07b_textos_v1"
SEMENTE_F2A = 20261129
MAX_PASSADAS = 3                     # F3a: a primeira e ate 2 a mais
HORAS_ENTRE_PASSADAS = 12.0
N_PREVIA_FASE2 = 2
LIMITE_CURTO = 300                   # F4a: escolhas de projeto fixadas na proposta
LIMITE_TRECHO = 200
FRACAO_TRECHO = 0.20
FRACAO_REGRA_FONTE = 0.10
DEFASAGEM_DIAS = 7                   # E4a: available_at = publicacao declarada + 1 semana
DIF_API_PAGINA_DIAS = 1.0
N_DETERMINISMO = 50
RESULTADOS_TERMINAIS = ("ok", "removida", "bloqueado_robots", "externo", "http_outro", "redirecionamentos_demais")
TIPOS_ARTIGO_JSONLD = ("article", "newsarticle", "blogposting", "reportagenewsarticle", "analysisnewsarticle",
                       "opinionnewsarticle", "backgroundnewsarticle", "reviewnewsarticle", "liveblogposting",
                       "techarticle", "report", "scholarlyarticle")
TRAFILATURA_OPCOES = {"include_comments": False, "include_tables": True, "include_images": False,
                      "include_links": False, "include_formatting": False, "favor_precision": False,
                      "favor_recall": False, "deduplicate": False, "with_metadata": True}
CAMPOS_PLANO = ["url", "fonte", "dominio", "criterio", "ordem", "data_origem_indice", "data_iso_utc_indice",
                "janela_indice", "data_api_utc", "wp_id", "indice"]
CAMPOS_TEXTOS_META = [
    "url", "url_final", "fonte", "dominio", "criterio", "sessao", "passada", "quando_captura", "status", "content_type",
    "content_encoding", "bytes", "codificacao", "titulo_origem", "n_chars", "n_paragrafos", "data_api_utc",
    "data_jsonld_artigo_utc", "data_jsonld_outro_utc", "n_datas_jsonld_artigo", "data_meta_utc", "data_htmldate_utc",
    "data_trafilatura", "data_publicacao_utc", "data_publicacao_origem", "data_publicacao_local", "janela",
    "available_at_utc", "data_atualizacao_utc", "data_atualizacao_origem", "data_htmldate_ultima_utc",
    "paywall_jsonld", "conflito_api_pagina", "nao_html", "erro_extracao", "marca_curto", "marca_sem_titulo",
    "marca_sem_data", "marca_trecho_repetido", "n_trechos_repetidos", "marcada", "sha256_original", "sha256_extraido",
    "sha256_normalizado", "warc_arquivo", "warc_posicao", "warc_tamanho", "warc_record_id"]
CAMPOS_SITUACAO = ["url", "fonte", "dominio", "criterio", "situacao", "resultado_ultimo", "status_ultimo",
                   "motivo_ultimo", "passadas_com_pedido", "n_pedidos", "url_final"]
CAMPOS_MARCAS_FONTE = ["fonte", "dominio", "paginas_plano", "ok", "removida", "outras_terminais", "pendente",
                       "nao_recuperado", "extraidas", "curto", "sem_titulo", "sem_data", "trecho_repetido", "marcadas",
                       "fracao_marcadas", "precisa_regra_propria", "paywall_jsonld", "fora_janela", "conflito_api_pagina",
                       "nao_html", "erro_extracao", "origens_data"]


# ----- plano (F1a e F2a)

def ler_indices_fase2(raiz: Path, pastas: Iterable[str]) -> tuple[list[dict], list[dict]]:
    """Junta os indices da fase 1 pela URL, conferindo o sha256 de cada indice com o proprio manifesto.
    URL repetida: fica o registro com a data de maior prioridade; empate, o do indice mais antigo."""
    vistos: dict[str, dict] = {}
    info = []
    for rel in pastas:
        pasta = raiz / rel
        man_p, csv_p = pasta / "cd07b_manifesto.json", pasta / "cd07b_indice.csv"
        if not man_p.exists() or not csv_p.exists():
            raise SystemExit(f"Indice da fase 1 ausente: {rel}. Nada foi pedido.")
        man = json.loads(man_p.read_text(encoding="utf-8"))
        sha = sha256_arquivo(csv_p)
        if (man.get("outputs_sha256") or {}).get("cd07b_indice.csv") != sha:
            raise SystemExit(f"{rel}/cd07b_indice.csv nao confere com o sha256 do manifesto. Nada foi pedido.")
        n = rep = 0
        with csv_p.open(encoding="utf-8-sig", newline="") as fh:
            for r in csv.DictReader(fh):
                n += 1
                r["indice"] = Path(rel).name
                ant = vistos.get(r["url"])
                if ant is None:
                    vistos[r["url"]] = r
                    continue
                rep += 1
                if ant["dominio"] != r["dominio"] or ant["fonte"] != r["fonte"]:
                    raise SystemExit(f"URL em duas fontes diferentes: {r['url']}. Nada foi pedido.")
                if PRIORIDADE_DATA.get(r["data_origem"], 9) < PRIORIDADE_DATA.get(ant["data_origem"], 9):
                    vistos[r["url"]] = r
        info.append({"pasta": rel, "manifesto_sha256": sha256_arquivo(man_p), "indice_sha256": sha, "linhas": n,
                     "repetidas": rep, "revisao_script": man.get("revisao_script"), "versao_config": man.get("versao_config")})
    return list(vistos.values()), info


def criterio_f1a(r: dict) -> str:
    """F1a: data na janela, ou data so pelo 'lastmod' do sitemap e marcada 'depois' (o lastmod e a ultima modificacao)."""
    if r.get("janela") == "dentro":
        return "janela"
    if r.get("janela") == "depois" and r.get("data_origem") == "sitemap_lastmod":
        return "lastmod_depois"
    return ""


def semente_dominio(dominio: str) -> int:
    return int(hashlib.sha256(f"{SEMENTE_F2A}:{dominio}".encode("utf-8")).hexdigest()[:16], 16)


def ordenar_f2a(urls: Iterable[str], dominio: str) -> list[str]:
    """F2a: ordem sorteada com semente fixa por dominio (a mesma semente da sempre a mesma ordem)."""
    lst = sorted(set(urls))
    random.Random(semente_dominio(dominio)).shuffle(lst)
    return lst


def _sem_www(host: str) -> str:
    return host[4:] if host.startswith("www.") else host


def montar_plano(linhas: list[dict], fontes_cfg: list[dict]) -> tuple[list[dict], Counter]:
    """O 'dominio' do plano e o host da URL (o que recebe os pedidos e cujo robots.txt vale); ele tem que ser o dominio
    da fonte na configuracao, com ou sem 'www.' (ex.: clubefiinews.com.br na configuracao, www.clubefiinews.com.br nas URLs)."""
    cfg_dom = {f["id"]: f["dominio"] for f in fontes_cfg}
    sel: dict[str, dict[str, tuple[dict, str]]] = defaultdict(dict)
    excl: Counter = Counter()
    for r in linhas:
        c = criterio_f1a(r)
        if not c:
            excl[f"{r.get('janela') or 'sem_janela'}:{r.get('data_origem') or 'sem_origem'}"] += 1
            continue
        host = urllib.parse.urlsplit(r["url"]).hostname or ""
        d_cfg = cfg_dom.get(r["fonte"], "")
        if not d_cfg or host != r["dominio"] or _sem_www(host) != _sem_www(d_cfg):
            raise SystemExit(f"URL fora das fontes da configuracao: {r['url']} ({r['fonte']}/{r['dominio']}). Nada foi pedido.")
        sel[host][r["url"]] = (r, c)
    plano = []
    for dom in sorted(sel):
        for i, u in enumerate(ordenar_f2a(sel[dom], dom), 1):
            r, c = sel[dom][u]
            plano.append({"url": u, "fonte": r["fonte"], "dominio": dom, "criterio": c, "ordem": i,
                          "data_origem_indice": r.get("data_origem", ""), "data_iso_utc_indice": r.get("data_iso_utc", ""),
                          "janela_indice": r.get("janela", ""), "data_api_utc": r.get("data_api_utc", ""),
                          "wp_id": r.get("wp_id", ""), "indice": r["indice"]})
    return plano, excl


def ler_plano_gravado(caminho: Path) -> list[dict]:
    with caminho.open(encoding="utf-8-sig", newline="") as fh:
        return [dict(r, ordem=int(r["ordem"])) for r in csv.DictReader(fh)]


# ----- eventos e estado (F3a)

class Eventos:
    """Diario da sessao: uma linha JSON por evento, gravada e sincronizada na hora (arquivo novo, nunca sobrescrito)."""

    def __init__(self, caminho: Path, relogio_utc: Callable[[], datetime]):
        caminho.parent.mkdir(parents=True, exist_ok=True)
        self.caminho, self.relogio_utc = caminho, relogio_utc
        self.f = caminho.open("x", encoding="utf-8")
        self.lock = threading.Lock()

    def __call__(self, **ev: Any) -> dict:
        ev.setdefault("quando", self.relogio_utc().isoformat(timespec="seconds"))
        linha = json.dumps(ev, ensure_ascii=False, sort_keys=True)
        with self.lock:
            self.f.write(linha + "\n")
            self.f.flush()
            with contextlib.suppress(OSError):
                os.fsync(self.f.fileno())
        return ev

    def fechar(self) -> None:
        with contextlib.suppress(Exception):
            self.f.close()


def ler_estado_fase2(dir2: Path) -> dict:
    pedidos: dict[str, list[dict]] = defaultdict(list)
    passadas: dict[str, dict[int, dict]] = defaultdict(dict)
    sessoes, invalidas = [], 0
    for p in sorted((dir2 / "sessoes").glob("*/eventos.jsonl")):
        sessoes.append(p)
        with p.open(encoding="utf-8") as fh:
            for linha in fh:
                linha = linha.strip()
                if not linha:
                    continue
                try:
                    ev = json.loads(linha)
                except json.JSONDecodeError:
                    invalidas += 1          # ultima linha cortada por um desligamento: o pedido sera refeito
                    continue
                e = ev.get("e")
                if e == "pedido":
                    ev["_sessao"] = p.parent.name
                    pedidos[ev["url"]].append(ev)
                elif e == "passada_inicio":
                    passadas[ev["dominio"]].setdefault(int(ev["passada"]), {}).setdefault("inicio", ev)
                elif e == "passada_fim":
                    passadas[ev["dominio"]].setdefault(int(ev["passada"]), {})["fim"] = ev
    return {"pedidos": pedidos, "passadas": passadas, "sessoes": sessoes, "linhas_invalidas": invalidas}


def _ultimo(estado: dict, u: str) -> dict | None:
    lst = estado["pedidos"].get(u)
    return lst[-1] if lst else None


def agenda_dominio(dom: str, urls: list[str], estado: dict, agora: datetime) -> dict:
    """Decide o que a sessao faz no dominio: rodar uma passada (com as candidatas, na ordem do plano), aguardar as 12 h
    da F3a, ou nada (concluido ou passadas esgotadas)."""
    abertos = [u for u in urls if not ((_ultimo(estado, u) or {}).get("resultado") in RESULTADOS_TERMINAIS)]
    pas = estado["passadas"].get(dom, {})
    base = {"dominio": dom, "total": len(urls), "abertos": len(abertos)}
    if not abertos:
        return dict(base, acao="concluido")
    p = max(pas) if pas else 0
    if p == 0:
        alvo = 1
    elif "fim" not in pas[p]:
        alvo = p                                     # passada interrompida (computador desligado, Ctrl+C): continua
    else:
        if p >= MAX_PASSADAS:
            return dict(base, acao="esgotado", passada=p)
        libera = datetime.fromisoformat(pas[p]["fim"]["quando"]) + timedelta(hours=HORAS_ENTRE_PASSADAS)
        if agora < libera:
            return dict(base, acao="aguardando", passada=p + 1, libera_em=libera.isoformat(timespec="seconds"))
        alvo = p + 1
    feitos = {u for u in abertos if any(int(ev["passada"]) == alvo for ev in estado["pedidos"].get(u, []))}
    cand = [u for u in abertos if u not in feitos]
    return dict(base, acao="rodar", passada=alvo, candidatas=cand)


def classificar_fase2(r: Resp | None, linha: dict | None) -> tuple[str, dict]:
    info = {"status": "", "motivo": "", "url_final": "", "warc_arquivo": "", "warc_posicao": "", "warc_tamanho": "",
            "warc_record_id": "", "sha256_payload": "", "bytes": 0, "truncado": 0, "tentativa": "", "content_type": "",
            "content_encoding": ""}
    if linha:
        for k in ("status", "motivo", "warc_arquivo", "warc_posicao", "warc_tamanho", "warc_record_id", "sha256_payload",
                  "bytes", "truncado", "tentativa"):
            info[k] = linha.get(k, info[k])
        info["url_final"] = linha.get("url", "")
    m = str(info["motivo"] or "")
    if r is None:
        if m == "bloqueado_robots":
            return "bloqueado_robots", info
        if m == "redirecionamentos_demais":
            return "redirecionamentos_demais", info
        return "falha", info
    info["content_type"], info["content_encoding"] = r.cab("Content-Type"), r.cab("Content-Encoding")
    st = int(r.status)
    if 200 <= st < 300:
        return "ok", info
    if 300 <= st < 400:
        if m.startswith("redirecionamento_externo:"):
            info["url_final"] = m.split(":", 1)[1]
            return "externo", info
        return "http_outro", info
    if st in (404, 410):
        return "removida", info
    if st in (403, 429) or st >= 500:
        return "falha", info
    return "http_outro", info


# ----- barra de progresso (convencao de 29/11: uma linha, atualizada no lugar)

def linha_barra(feitos: int, total: int, segundos: float, faltam_s: float | None, extra: str = "", largura: int = 20) -> str:
    total = max(total, 1)
    feitos = min(feitos, total)
    n = feitos * largura // total
    resto = ""
    if faltam_s is not None and feitos < total:
        resto = "  falta <1 min" if faltam_s < 60 else (f"  faltam ~{faltam_s / 60:.0f} min" if faltam_s < 5400
                                                        else f"  faltam ~{faltam_s / 3600:.1f} h")
    return (f"[{'#' * n}{'.' * (largura - n)}] {feitos * 100 // total:3d}%  {feitos:,} de {total:,}".replace(",", ".")
            + f"  {int(segundos // 60)}:{int(segundos % 60):02d}{resto}{('  ' + extra) if extra else ''}")


def _gravar_json_atomico(caminho: Path, obj: Any) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    tmp = caminho.with_suffix(caminho.suffix + ".tmp")
    tmp.write_bytes(json_bytes(obj))
    os.replace(tmp, caminho)


class Trava:
    """Impede duas coletas ao mesmo tempo (arquivo com o pid em logs/; trava de processo morto e retomada)."""

    def __init__(self, caminho: Path):
        self.caminho = caminho
        self.minha = False

    @staticmethod
    def _vivo(pid: int) -> bool:
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False

    def ocupada(self) -> int:
        try:
            pid = int(self.caminho.read_text().strip() or "0")
        except (OSError, ValueError):
            return 0
        return pid if pid and pid != os.getpid() and self._vivo(pid) else 0

    def pegar(self) -> None:
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        dono = self.ocupada()
        if dono:
            raise SystemExit(f"Ja ha uma coleta rodando (pid {dono}). Nada foi pedido.")
        tmp = self.caminho.with_suffix(".tmp")
        tmp.write_text(str(os.getpid()))
        os.replace(tmp, self.caminho)
        self.minha = True

    def soltar(self) -> None:
        if self.minha:
            with contextlib.suppress(OSError):
                self.caminho.unlink()
            self.minha = False


# ----- coletar

def _carregar_plano_fase2(a: argparse.Namespace, raiz: Path, cfg: dict) -> tuple[list[dict], bytes, list[dict], Counter]:
    linhas, info_idx = ler_indices_fase2(raiz, a.indices.split(",") if a.indices else INDICES_FASE2)
    plano, excl = montar_plano(linhas, cfg["fontes"])
    return plano, csv_bytes(plano, CAMPOS_PLANO), info_idx, excl


def _coletar_dominio(fonte: str, dom: str, ag: dict, col: Coletor, eventos: Eventos, parar: threading.Event,
                     prog: dict, lock: threading.Lock) -> dict:
    p, cand = ag["passada"], ag["candidatas"]
    eventos(e="passada_inicio", dominio=dom, fonte=fonte, passada=p, n=len(cand))
    res: Counter = Counter()
    if cand:
        col.carregar_robots(f"https://{dom}/robots.txt")
    for u in cand:
        if parar.is_set():
            return {"dominio": dom, "passada": p, "interrompida": True, "resultados": dict(res)}
        if col.parado:
            break
        r, linha = col.pedir(u, "noticia")
        if r is None and linha is None:
            break                                    # o dominio parou antes deste pedido: ele fica para a passada seguinte
        resultado, info = classificar_fase2(r, linha)
        eventos(e="pedido", dominio=dom, fonte=fonte, url=u, passada=p, resultado=resultado, **info)
        res[resultado] += 1
        with lock:
            prog[dom]["feitos"] += 1
        col.capturas.clear()                         # o diario de eventos ja guarda tudo
    motivo = f"parada:{col.parado}" if col.parado else "concluida"
    with lock:
        prog[dom]["parado"] = col.parado
        prog[dom]["fim"] = True
    eventos(e="passada_fim", dominio=dom, fonte=fonte, passada=p, motivo=motivo,
            sem_pedido=len(cand) - sum(res.values()), resultados=dict(res))
    return {"dominio": dom, "passada": p, "interrompida": False, "motivo": motivo, "resultados": dict(res)}


def _faltam_s(prog: dict, intervalos: dict, agora_mono: float) -> float | None:
    piores = []
    for d, x in prog.items():
        resta = x["total"] - x["feitos"]
        if resta <= 0 or x.get("fim"):
            continue
        ritmo = (agora_mono - x["t0"]) / x["feitos"] if x["feitos"] else intervalos.get(d, INTERVALO_MIN_S)
        piores.append(resta * ritmo)
    return max(piores) if piores else 0.0


def executar_coletar(a: argparse.Namespace, abrir: Callable[..., Resp] = _abrir_padrao,
                     dormir: Callable[[float], None] = time.sleep, relogio: Callable[[], float] = time.monotonic,
                     relogio_utc: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
                     parar: threading.Event | None = None, sinais: bool = True) -> int:
    raiz = Path(a.root).resolve()
    cfg_p = raiz / a.config
    cfg = ler_config(cfg_p)
    contato = str(cfg.get("contato") or "").strip()
    if not RE_EMAIL.match(contato):
        raise SystemExit(f"Preencha 'contato' em {a.config} com o e-mail que vai na identificacao do coletor. "
                         "Nenhum pedido foi feito.")
    fontes = _fontes_escolhidas(cfg, a.fontes)
    plano, plano_b, info_idx, excl = _carregar_plano_fase2(a, raiz, cfg)
    plano_sha = sha256_bytes(plano_b)
    por_dom: dict[str, list[str]] = defaultdict(list)
    for x in plano:
        por_dom[x["dominio"]].append(x["url"])
    fonte_de = {x["dominio"]: x["fonte"] for x in plano}
    escolhidas = {f["id"] for f in fontes}
    doms = sorted(d for d in por_dom if fonte_de[d] in escolhidas)
    dir2 = raiz / a.fase2_dir
    ua, intervalo = montar_ua(contato), float(cfg["intervalo_min_s"])
    if not a.write:
        return previa_coletar(a, raiz, cfg, doms, fonte_de, plano, plano_sha, info_idx, excl, dir2, ua, intervalo, abrir,
                              dormir, relogio, relogio_utc)
    trava = Trava(raiz / a.logs_dir / "coleta.lock")
    trava.pegar()
    try:
        plano_p = dir2 / "plano_fase2.csv"
        if plano_p.exists():
            if sha256_arquivo(plano_p) != plano_sha:
                raise SystemExit("O plano gravado na primeira sessao nao confere com o plano refeito a partir dos indices "
                                 f"({plano_p}). Nada foi pedido.")
        else:
            dir2.mkdir(parents=True, exist_ok=True)
            with plano_p.open("xb") as fh:
                fh.write(plano_b)
            info_plano = {"versao": VERSAO, "revisao_script": REVISAO_SCRIPT, "criado_em_utc": agora_utc(),
                          "plano_sha256": plano_sha, "n": len(plano), "semente_f2a": SEMENTE_F2A,
                          "criterios": dict(Counter(x["criterio"] for x in plano)), "excluidas": dict(excl),
                          "por_dominio": {d: len(v) for d, v in sorted(por_dom.items())}, "indices": info_idx,
                          "regras": {"F1": "F1a", "F2": "F2a", "F3": "F3a", "max_passadas": MAX_PASSADAS,
                                     "horas_entre_passadas": HORAS_ENTRE_PASSADAS}}
            with (dir2 / "plano_fase2.json").open("xb") as fh:
                fh.write(json_bytes(info_plano))
        estado = ler_estado_fase2(dir2)
        agora = relogio_utc()
        agendas = {d: agenda_dominio(d, por_dom[d], estado, agora) for d in doms}
        rodar = {d: ag for d, ag in agendas.items() if ag["acao"] == "rodar"}
        if not rodar:
            print(texto_situacao_fase2(agendas))
            return 0
        carimbo = relogio_utc().strftime("%Y%m%dT%H%M%SZ")
        sess = dir2 / "sessoes" / carimbo
        eventos = Eventos(sess / "eventos.jsonl", relogio_utc)
        eventos(e="inicio", sessao=carimbo, revisao_script=REVISAO_SCRIPT, script_sha256=sha256_arquivo(Path(__file__).resolve()),
                plano_sha256=plano_sha, config_sha256=sha256_arquivo(cfg_p), versao_config=cfg.get("versao_config"),
                contato_sha256=sha256_bytes(contato.encode()), dominios={d: ag["passada"] for d, ag in rodar.items()})
        info_warc = {"software": f"{VERSAO} {REVISAO_SCRIPT}", "format": "WARC File Format 1.1", "conformsTo": "ISO 28500",
                     "description": "CD07b fase 2: paginas das noticias", "robots": "respeitado (E7a)",
                     "python": platform.python_version(), "operator": f"contato_sha256={sha256_bytes(contato.encode())}"}
        coletores, escritores = {}, {}
        for d in rodar:
            escritores[d] = EscritorWarc(raiz / a.raw_dir / d / carimbo[:8] / f"cd07b_fase2_{carimbo}.warc.gz", info_warc)
            coletores[d] = Coletor(fonte_de[d], d, ua, intervalo, abrir=abrir, dormir=dormir, relogio=relogio,
                                   warc=escritores[d], raiz=raiz, imprimir=False)
        parar = parar or threading.Event()
        antigos = {}
        if sinais:
            for s in (signal.SIGINT, signal.SIGTERM):
                antigos[s] = signal.signal(s, lambda *_: parar.set())
        lock = threading.Lock()
        t0 = relogio()
        prog = {d: {"total": len(ag["candidatas"]), "feitos": 0, "t0": t0, "parado": "", "fim": False,
                    "passada": ag["passada"]} for d, ag in rodar.items()}
        prog_p = raiz / a.logs_dir / "progresso.json"
        total = sum(x["total"] for x in prog.values())
        tty = sys.stderr.isatty()
        resultados = {}
        try:
            with ThreadPoolExecutor(max_workers=len(rodar)) as ex:
                fut = {d: ex.submit(_coletar_dominio, fonte_de[d], d, rodar[d], coletores[d], eventos, parar, prog, lock)
                       for d in rodar}
                while True:
                    feitos_todos = all(f.done() for f in fut.values())
                    with lock:
                        feitos = sum(x["feitos"] for x in prog.values())
                        parados = sum(1 for x in prog.values() if x["parado"])
                        falta = _faltam_s(prog, {d: c.intervalo for d, c in coletores.items()}, relogio())
                        snap = {d: {k: v for k, v in x.items() if k != "t0"} for d, x in prog.items()}
                    seg = relogio() - t0
                    _gravar_json_atomico(prog_p, {"sessao": carimbo, "pid": os.getpid(), "feitos": feitos, "total": total,
                                                  "segundos": round(seg, 1), "faltam_s": None if falta is None else round(falta),
                                                  "dominios_parados": parados, "terminou": feitos_todos,
                                                  "atualizado_utc": agora_utc(), "por_dominio": snap})
                    if tty:
                        extra = f"{parados} site(s) parado(s)" if parados else ""
                        print("\r" + linha_barra(feitos, total, seg, falta, extra) + "\033[K", end="", file=sys.stderr, flush=True)
                    if feitos_todos:
                        break
                    futures_wait(list(fut.values()), timeout=1.0)
                for d, f in fut.items():
                    resultados[d] = f.result()
        finally:
            for w in escritores.values():
                w.fechar()
            for s, h in antigos.items():
                signal.signal(s, h)
            if tty:
                print(file=sys.stderr)
        interrompida = parar.is_set() or any(r.get("interrompida") for r in resultados.values())
        warcs = {str(w.caminho.relative_to(raiz)): sha256_arquivo(w.caminho) for w in escritores.values()}
        resumo = {"versao": VERSAO, "revisao_script": REVISAO_SCRIPT, "sessao": carimbo, "plano_sha256": plano_sha,
                  "interrompida": bool(interrompida), "segundos": round(relogio() - t0, 1), "warc_sha256": warcs,
                  "dominios": {d: {"passada": rodar[d]["passada"], "candidatas": len(rodar[d]["candidatas"]),
                                   "pedidos": coletores[d].n_pedidos, "status_http": {str(k): v for k, v in sorted(coletores[d].status.items())},
                                   "parada": coletores[d].parado, "robots": coletores[d].robots_status,
                                   "intervalo_s": coletores[d].intervalo, "bytes": coletores[d].bytes_total,
                                   **{k: v for k, v in resultados.get(d, {}).items() if k in ("motivo", "resultados", "interrompida")}}
                               for d in rodar}}
        eventos(e="fim", sessao=carimbo, interrompida=bool(interrompida), warc_sha256=warcs)
        eventos.fechar()
        with (sess / "resumo_sessao.json").open("xb") as fh:
            fh.write(json_bytes(resumo))
        estado = ler_estado_fase2(dir2)
        agendas2 = {d: agenda_dominio(d, por_dom[d], estado, relogio_utc()) for d in doms}
        txt = texto_sessao_fase2(resumo, agendas2, estado, por_dom)
        with (sess / "resumo_sessao.txt").open("x", encoding="utf-8") as fh:
            fh.write(txt)
        print(txt)
        return 0
    finally:
        trava.soltar()


def hora_brasilia(iso_utc: str) -> str:
    try:
        return datetime.fromisoformat(iso_utc).astimezone(FUSO_BR).strftime("%d/%m %H:%M") + " (horario de Brasilia)"
    except ValueError:
        return iso_utc


def texto_situacao_fase2(agendas: dict) -> str:
    out = ["Nenhum site para coletar agora:"]
    for d, ag in sorted(agendas.items()):
        if ag["acao"] == "concluido":
            out.append(f"  {d}: concluido ({ag['total']} paginas com resultado final)")
        elif ag["acao"] == "esgotado":
            out.append(f"  {d}: {ag['abertos']} paginas sem resposta depois de {MAX_PASSADAS} passadas (nao recuperado)")
        elif ag["acao"] == "aguardando":
            out.append(f"  {d}: passada {ag['passada']} liberada em {hora_brasilia(ag['libera_em'])} para {ag['abertos']} paginas")
    return "\n".join(out)


def texto_sessao_fase2(resumo: dict, agendas: dict, estado: dict, por_dom: dict) -> str:
    out = [f"{VERSAO} {REVISAO_SCRIPT} - fase 2, coletar - sessao {resumo['sessao']}",
           f"duracao: {resumo['segundos'] / 3600:.2f} h; interrompida: {'sim' if resumo['interrompida'] else 'nao'}", ""]
    tot: Counter = Counter()
    for d, x in sorted(resumo["dominios"].items()):
        r = x.get("resultados", {})
        tot.update(r)
        out.append(f"[{d}] passada {x['passada']}: {sum(r.values())} de {x['candidatas']} paginas; {dict(sorted(r.items()))}; "
                   f"parada: {x['parada'] or 'nao'}")
    out += ["", f"nesta sessao: {dict(sorted(tot.items()))}"]
    sit: Counter = Counter()
    for d, urls in por_dom.items():
        for u in urls:
            ult = _ultimo(estado, u)
            sit[ult["resultado"] if ult else "sem_pedido"] += 1
    out.append(f"situacao acumulada das {sum(len(v) for v in por_dom.values())} paginas do plano: {dict(sorted(sit.items()))}")
    pend = [ag for ag in agendas.values() if ag["acao"] in ("rodar", "aguardando")]
    for ag in sorted(pend, key=lambda g: g["dominio"]):
        quando = f"liberada em {hora_brasilia(ag['libera_em'])}" if ag["acao"] == "aguardando" else "pode continuar agora"
        out.append(f"  {ag['dominio']}: {ag['abertos']} paginas abertas; passada {ag['passada']} {quando}")
    return "\n".join(out) + "\n"


def previa_coletar(a, raiz, cfg, doms, fonte_de, plano, plano_sha, info_idx, excl, dir2, ua, intervalo, abrir, dormir,
                   relogio, relogio_utc) -> int:
    por_dom: dict[str, list[dict]] = defaultdict(list)
    for x in plano:
        por_dom[x["dominio"]].append(x)
    print("=" * 78)
    print(f"PREVIA {VERSAO} {REVISAO_SCRIPT} (fase 2, coletar): nada foi gravado; {N_PREVIA_FASE2} paginas por fonte")
    print("=" * 78)
    for i in info_idx:
        print(f"indice {i['pasta']}: {i['linhas']} linhas; sha256 {i['indice_sha256'][:12]}... confere com o manifesto")
    crit = Counter(x["criterio"] for x in plano)
    print(f"plano (F1a): {len(plano)} paginas = {crit.get('janela', 0)} na janela + {crit.get('lastmod_depois', 0)} com "
          f"'lastmod' depois; fora: {sum(excl.values())} {dict(sorted(excl.items()))}")
    print("plano sha256 " + plano_sha)
    if (dir2 / "plano_fase2.csv").exists():
        igual = sha256_arquivo(dir2 / "plano_fase2.csv") == plano_sha
        estado = ler_estado_fase2(dir2)
        print(f"plano gravado: {'igual' if igual else 'DIFERENTE'}; sessoes anteriores: {len(estado['sessoes'])}")
        ags = {d: agenda_dominio(d, [x["url"] for x in por_dom[d]], estado, relogio_utc()) for d in doms}
        acoes = Counter(ag["acao"] for ag in ags.values())
        print(f"o --write agora faria: {dict(acoes)}")
    else:
        print("sessoes anteriores: nenhuma (o --write grava o plano e comeca a passada 1)")
    res_por: dict[str, list] = {}
    cols: dict[str, Coletor] = {}

    def uma(d: str) -> None:
        col = Coletor(fonte_de[d], d, ua, intervalo, abrir=abrir, dormir=dormir, relogio=relogio, imprimir=False)
        cols[d] = col
        col.carregar_robots(f"https://{d}/robots.txt")
        out = []
        for x in por_dom[d][:N_PREVIA_FASE2]:
            if col.parado:
                break
            r, linha = col.pedir(x["url"], "noticia")
            resultado, info = classificar_fase2(r, linha)
            ext = None
            if resultado == "ok":
                try:
                    ext = extrair_pagina(r.corpo, info["url_final"] or x["url"], info["content_type"],
                                         info["content_encoding"], x["data_api_utc"], relogio_utc().date())
                except Exception as e:  # pragma: no cover - mostrado na previa
                    ext = {"erro_extracao": f"{type(e).__name__}: {e}"}
            out.append((x, resultado, info, ext, len(r.corpo) if r is not None else 0,
                        len(gzip.compress(r.corpo)) if r is not None and r.corpo else 0))
        res_por[d] = out
    with ThreadPoolExecutor(max_workers=max(1, len(doms))) as ex:
        list(ex.map(uma, doms))
    horas, tam, comp = {}, [], []
    for d in doms:
        col = cols[d]
        n = len(por_dom[d])
        horas[d] = n * col.intervalo / 3600
        print(f"\n[{fonte_de[d]}] {d}: {n} paginas no plano; robots.txt {col.robots_status}; intervalo {col.intervalo:.0f} s; "
              f"~{horas[d]:.1f} h{('; PARADA: ' + col.parado) if col.parado else ''}")
        for x, resultado, info, ext, nb, nc in res_por.get(d, []):
            print(f"  - {resultado} {info['status']} {nb // 1024} KB | {x['url']}")
            if info.get("url_final") and info["url_final"] != x["url"]:
                print(f"    url final: {info['url_final']}")
            if ext:
                if nb:
                    tam.append(nb)
                    comp.append(nc / nb)
                if ext.get("erro_extracao") or ext.get("nao_html"):
                    print(f"    extracao: {'nao e HTML' if ext.get('nao_html') else ext.get('erro_extracao')}")
                    continue
                marcas = [m for m in ("marca_curto", "marca_sem_titulo", "marca_sem_data", "paywall_jsonld",
                                      "conflito_api_pagina") if ext.get(m)]
                print(f"    titulo: {ext['titulo'][:90]!r}")
                print(f"    texto: {ext['n_chars']} caracteres em {ext['n_paragrafos']} paragrafos; marcas: {marcas or 'nenhuma'}")
                print(f"    publicacao: {ext['data_publicacao_utc'] or '-'} ({ext['data_publicacao_origem'] or 'sem data'}); "
                      f"janela {ext['janela']}; indice: {x['data_iso_utc_indice'] or '-'} ({x['data_origem_indice']}); "
                      f"atualizacao: {ext['data_atualizacao_utc'] or '-'}")
    lento = max(horas, key=horas.get) if horas else ""
    media = sum(tam) / len(tam) if tam else 0
    razao = sum(comp) / len(comp) if comp else 0.25
    print("\nTOTAL")
    print(f"  coleta (--write): ~{horas.get(lento, 0):.1f} h (sites em paralelo; o mais lento e {lento}), mais as falhas")
    print(f"  WARC: ~{len(plano) * media * razao / 1024 ** 3:.1f} GB (pagina media {media / 1024:.0f} KB; compressao {razao:.2f})")
    print("\nPara coletar: python scripts/cd07b_coletar_portais.py coletar --write")
    return 0


# ----- extracao (E3b) e datas (secao 5 da proposta)

def _cabecalho(cabs: str, nome: str) -> str:
    m = re.search(rf"(?im)^{re.escape(nome)}:\s*(.*?)\s*$", cabs or "")
    return m.group(1) if m else ""


def decodificar_html(payload: bytes, content_type: str) -> tuple[str, str]:
    cands = []
    m = re.search(r"charset=[\"']?([\w.:-]+)", content_type or "", re.I)
    if m:
        cands.append(m.group(1))
    m2 = re.search(rb"<meta[^>]+charset=[\"']?([\w.:-]+)", payload[:8192], re.I)
    if m2:
        cands.append(m2.group(1).decode("ascii", "ignore"))
    for enc in cands + ["utf-8"]:
        try:
            return payload.decode(enc), enc.lower()
        except (LookupError, UnicodeDecodeError):
            continue
    return payload.decode("cp1252", errors="replace"), "cp1252_substituicao"


def _texto_norm(s: str) -> str:
    s = htmllib.unescape(s or "")
    s = re.sub(r"<[^>]+>", " ", s)
    s = unicodedata.normalize("NFC", s)
    return RE_ESPACO.sub(" ", s).strip()


def texto_normalizado(titulo: str, corpo: str) -> str:
    """Normalizacao da v2 para o terceiro sha256: NFC, espacos colapsados, sem HTML, titulo e corpo em linhas separadas."""
    return _texto_norm(titulo) + "\n" + _texto_norm(corpo)


def _objetos_jsonld(raiz_html: Any) -> list[dict]:
    objs: list[dict] = []

    def andar(x: Any) -> None:
        if isinstance(x, list):
            for y in x:
                andar(y)
        elif isinstance(x, dict):
            objs.append(x)
            if "@graph" in x:
                andar(x["@graph"])
    for s in raiz_html.xpath('//script[contains(translate(@type, "LDJSON", "ldjson"), "ld+json")]'):
        bruto = (s.text or "").strip()
        if not bruto:
            continue
        for tentativa in (bruto, re.sub(r"[\x00-\x1f]", " ", bruto)):
            try:
                andar(json.loads(tentativa))
                break
            except (json.JSONDecodeError, RecursionError):
                continue
    return objs


def _tipos(o: dict) -> set[str]:
    t = o.get("@type")
    return {str(x).lower() for x in (t if isinstance(t, list) else [t]) if x}


def datas_jsonld(raiz_html: Any) -> dict:
    objs = _objetos_jsonld(raiz_html)
    artigos = [o for o in objs if _tipos(o) & set(TIPOS_ARTIGO_JSONLD)]
    outros = [o for o in objs if o not in artigos]
    def primeiro(lst: list[dict], campo: str) -> str:
        for o in lst:
            v = o.get(campo)
            if isinstance(v, list):
                v = v[0] if v else ""
            if isinstance(v, str) and v.strip():
                u, _ = para_utc(v.strip())
                if u:
                    return u
        return ""
    pub_art = [para_utc(o["datePublished"])[0] for o in artigos if isinstance(o.get("datePublished"), str)]
    gratis = [o.get("isAccessibleForFree") for o in artigos + outros if "isAccessibleForFree" in o]
    return {"artigo_pub": primeiro(artigos, "datePublished"), "outro_pub": primeiro(outros, "datePublished"),
            "artigo_mod": primeiro(artigos, "dateModified"), "outro_mod": primeiro(outros, "dateModified"),
            "n_artigo_pub": len({p[:10] for p in pub_art if p}),
            "paywall": int(any(str(g).strip().lower() in ("false", "0", "no") for g in gratis))}


def _meta(raiz_html: Any, nome: str) -> str:
    for v in raiz_html.xpath(f'//meta[@property="{nome}" or @name="{nome}"]/@content'):
        u, _ = para_utc(str(v).strip())
        if u:
            return u
    return ""


def _dias(a_iso: str, b_iso: str) -> float:
    return abs((datetime.fromisoformat(a_iso) - datetime.fromisoformat(b_iso)).total_seconds()) / 86400


def extrair_pagina(payload: bytes, url: str, content_type: str, content_encoding: str, data_api_utc: str,
                   dia_captura: date) -> dict:
    """Extracao de uma pagina, sem rede e deterministica: texto e titulo (trafilatura), datas (API > JSON-LD
    datePublished > article:published_time > htmldate original extensivo), data de atualizacao separada e tres sha256."""
    import lxml.html
    import htmldate
    import trafilatura
    out = {k: "" for k in CAMPOS_TEXTOS_META}
    out.update(titulo="", texto="", n_chars=0, n_paragrafos=0, n_datas_jsonld_artigo=0, paywall_jsonld=0,
               conflito_api_pagina=0, nao_html=0, sha256_original=sha256_bytes(payload), content_type=content_type,
               content_encoding=content_encoding, data_api_utc=data_api_utc or "")
    corpo_http = payload
    enc = (content_encoding or "").strip().lower()
    if enc in ("gzip", "x-gzip"):
        corpo_http = gzip.decompress(payload)
    elif enc and enc != "identity":
        out["erro_extracao"] = f"content_encoding_nao_suportado:{enc}"
        return out
    ct = (content_type or "").lower()
    if ct and "html" not in ct and "xml" not in ct and not corpo_http.lstrip()[:200].lower().startswith((b"<!doctype html", b"<html")):
        out["nao_html"] = 1
        return out
    html_txt, codif = decodificar_html(corpo_http, content_type)
    out["codificacao"] = codif
    html_sem_decl = re.sub(r"^\s*<\?xml[^>]*\?>", "", html_txt)
    try:
        raiz_html = lxml.html.document_fromstring(html_sem_decl)
    except Exception as e:
        out["erro_extracao"] = f"lxml:{type(e).__name__}"
        return out
    doc = trafilatura.bare_extraction(html_txt, url=url, **TRAFILATURA_OPCOES)
    corpo = (getattr(doc, "text", "") or "") if doc is not None else ""
    titulo = (getattr(doc, "title", "") or "").strip() if doc is not None else ""
    out["titulo_origem"] = "trafilatura" if titulo else ""
    if not titulo:
        og = raiz_html.xpath('//meta[@property="og:title"]/@content')
        tt = raiz_html.xpath("//title/text()")
        titulo = espaco(htmllib.unescape(str(og[0]))) if og else (espaco(str(tt[0])) if tt else "")
        out["titulo_origem"] = ("og_title" if og else "title") if titulo else ""
    out["data_trafilatura"] = (getattr(doc, "date", "") or "") if doc is not None else ""
    jl = datas_jsonld(raiz_html)
    out["data_jsonld_artigo_utc"], out["data_jsonld_outro_utc"] = jl["artigo_pub"], jl["outro_pub"]
    out["n_datas_jsonld_artigo"], out["paywall_jsonld"] = jl["n_artigo_pub"], jl["paywall"]
    out["data_meta_utc"] = _meta(raiz_html, "article:published_time")
    hd = htmldate.find_date(html_txt, url=url, original_date=True, extensive_search=True, outputformat="%Y-%m-%d",
                            max_date=dia_captura.isoformat())
    out["data_htmldate_utc"] = para_utc(hd)[0] if hd else ""
    ult = htmldate.find_date(html_txt, url=url, original_date=False, extensive_search=True, outputformat="%Y-%m-%d",
                             max_date=dia_captura.isoformat())
    out["data_htmldate_ultima_utc"] = para_utc(ult)[0] if ult else ""
    for origem, campo in (("api_wp", "data_api_utc"), ("jsonld_artigo", "data_jsonld_artigo_utc"),
                          ("jsonld_outro", "data_jsonld_outro_utc"), ("meta_article", "data_meta_utc"),
                          ("htmldate_original", "data_htmldate_utc")):
        if out[campo]:
            out["data_publicacao_utc"], out["data_publicacao_origem"] = out[campo], origem
            break
    pagina = next((out[c] for c in ("data_jsonld_artigo_utc", "data_jsonld_outro_utc", "data_meta_utc", "data_htmldate_utc")
                   if out[c]), "")
    if out["data_api_utc"] and pagina and _dias(out["data_api_utc"], pagina) > DIF_API_PAGINA_DIAS:
        out["conflito_api_pagina"] = 1
    for origem, valor in (("jsonld_artigo", jl["artigo_mod"]), ("jsonld_outro", jl["outro_mod"]),
                          ("meta_article", _meta(raiz_html, "article:modified_time"))):
        if valor:
            out["data_atualizacao_utc"], out["data_atualizacao_origem"] = valor, origem
            break
    if out["data_publicacao_utc"]:
        out["data_publicacao_local"] = data_local_de(out["data_publicacao_utc"])
        out["janela"] = na_janela(out["data_publicacao_local"])
        out["available_at_utc"] = (datetime.fromisoformat(out["data_publicacao_utc"])
                                   + timedelta(days=DEFASAGEM_DIAS)).isoformat(timespec="seconds")
    else:
        out["janela"] = "sem_data"
    paragrafos = [p for p in corpo.split("\n") if p.strip()]
    out.update(titulo=titulo, texto=corpo, n_chars=len(corpo), n_paragrafos=len(paragrafos),
               sha256_extraido=sha256_bytes(corpo.encode("utf-8")),
               sha256_normalizado=sha256_bytes(texto_normalizado(titulo, corpo).encode("utf-8")),
               marca_curto=int(len(corpo) < LIMITE_CURTO), marca_sem_titulo=int(not titulo),
               marca_sem_data=int(not out["data_publicacao_utc"]))
    return out


def trechos_longos(corpo: str) -> list[str]:
    """Paragrafos com LIMITE_TRECHO caracteres ou mais (normalizados), como chave das marcas de trecho repetido."""
    return sorted({hashlib.sha1(n.encode("utf-8")).hexdigest() for n in (_texto_norm(p) for p in (corpo or "").split("\n"))
                   if len(n) >= LIMITE_TRECHO})


def marcar_trechos(linhas: list[dict]) -> dict[str, int]:
    """F4a: um mesmo paragrafo de 200+ caracteres em 20% ou mais das paginas da fonte (e em pelo menos 2) marca as
    paginas que o tem. Devolve, por fonte, quantos trechos repetidos foram achados."""
    por_fonte: dict[str, list[dict]] = defaultdict(list)
    for x in linhas:
        if not x.get("nao_html") and not x.get("erro_extracao"):
            por_fonte[x["fonte"]].append(x)
    achados = {}
    for f, lst in por_fonte.items():
        conta: Counter = Counter()
        chaves = {id(x): trechos_longos(x["texto"]) for x in lst}
        for x in lst:
            conta.update(chaves[id(x)])
        minimo = max(2, math.ceil(FRACAO_TRECHO * len(lst)))
        rep = {k for k, n in conta.items() if n >= minimo}
        achados[f] = len(rep)
        for x in lst:
            n = sum(1 for k in chaves[id(x)] if k in rep)
            x["n_trechos_repetidos"], x["marca_trecho_repetido"] = n, int(n > 0)
    for x in linhas:
        x.setdefault("n_trechos_repetidos", 0)
        x.setdefault("marca_trecho_repetido", 0)
        x["n_trechos_repetidos"] = x["n_trechos_repetidos"] or 0
        x["marca_trecho_repetido"] = x["marca_trecho_repetido"] or 0
        x["marcada"] = int(bool(x.get("marca_curto") or x.get("marca_sem_titulo") or x.get("marca_sem_data")
                                or x.get("marca_trecho_repetido")))
    return achados


def _tarefa_extrair(t: tuple) -> dict:
    raiz, rel, pos, tam, url, url_final, sha_esp, data_api, dia = t
    base = {"url": url, "_warc_tipo_ok": 0, "_warc_uri_ok": 0, "_sha_ok": 0}
    try:
        cab, bloco = ler_registro_warc(Path(raiz) / rel, int(pos), int(tam))
    except Exception as e:
        return dict(base, erro_extracao=f"warc:{type(e).__name__}")
    cabs, _, payload = bloco.partition(b"\r\n\r\n")
    cabs_t = cabs.decode("utf-8", errors="replace")
    base.update(_warc_tipo_ok=int(cab.get("WARC-Type") == "response"), _warc_uri_ok=int(cab.get("WARC-Target-URI") == url_final),
                _sha_ok=int(sha256_bytes(payload) == sha_esp), _warc_data=cab.get("WARC-Date", ""))
    try:
        res = extrair_pagina(payload, url_final, _cabecalho(cabs_t, "Content-Type"), _cabecalho(cabs_t, "Content-Encoding"),
                             data_api, date.fromisoformat(dia))
    except Exception as e:
        res = {"erro_extracao": f"{type(e).__name__}: {str(e)[:120]}", "sha256_original": sha256_bytes(payload)}
    res.update(base)
    return res


def situacao_final(plano: list[dict], estado: dict) -> list[dict]:
    """Situacao de cada pagina do plano: ok, removida, outras terminais, pendente (ainda tem passada) ou nao_recuperado."""
    out = []
    for x in plano:
        evs = estado["pedidos"].get(x["url"], [])
        ult = evs[-1] if evs else None
        pas = estado["passadas"].get(x["dominio"], {})
        esgotado = bool(pas) and max(pas) >= MAX_PASSADAS and "fim" in pas[max(pas)]
        if ult and ult["resultado"] in RESULTADOS_TERMINAIS:
            sit = ult["resultado"]
        else:
            sit = "nao_recuperado" if esgotado else "pendente"
        out.append({"url": x["url"], "fonte": x["fonte"], "dominio": x["dominio"], "criterio": x["criterio"], "situacao": sit,
                    "resultado_ultimo": ult["resultado"] if ult else "", "status_ultimo": ult["status"] if ult else "",
                    "motivo_ultimo": ult["motivo"] if ult else "",
                    "passadas_com_pedido": ";".join(sorted({str(e["passada"]) for e in evs})), "n_pedidos": len(evs),
                    "url_final": ult.get("url_final", "") if ult else ""})
    return out


def executar_extrair(a: argparse.Namespace) -> int:
    raiz = Path(a.root).resolve()
    dir2 = raiz / a.fase2_dir
    if Trava(raiz / a.logs_dir / "coleta.lock").ocupada():
        raise SystemExit("A coleta esta rodando: espere ela terminar para extrair. Nada foi gravado.")
    plano_p = dir2 / "plano_fase2.csv"
    if not plano_p.exists():
        raise SystemExit(f"Plano da fase 2 ausente ({plano_p}): rode antes o coletar --write. Nada foi gravado.")
    plano = ler_plano_gravado(plano_p)
    estado = ler_estado_fase2(dir2)
    sit = situacao_final(plano, estado)
    info_plano = {x["url"]: x for x in plano}
    oks = []
    for s in sit:
        if s["situacao"] == "ok":
            ev = estado["pedidos"][s["url"]][-1]
            oks.append((s, ev))
    if not a.write:
        amostra, por_f = [], Counter()
        for s, ev in oks:
            if por_f[s["fonte"]] < 3:
                por_f[s["fonte"]] += 1
                amostra.append((s, ev))
        print(f"PREVIA {VERSAO} {REVISAO_SCRIPT} (fase 2, extrair): nada foi gravado")
        print(f"plano: {len(plano)} paginas; situacao: {dict(sorted(Counter(x['situacao'] for x in sit).items()))}")
        for s, ev in amostra:
            r = _tarefa_extrair((str(raiz), ev["warc_arquivo"], ev["warc_posicao"], ev["warc_tamanho"], s["url"],
                                 ev.get("url_final") or s["url"], ev["sha256_payload"], info_plano[s["url"]]["data_api_utc"],
                                 ev["quando"][:10]))
            print(f"  [{s['fonte']}] {r.get('n_chars', 0)} caracteres; publicacao {r.get('data_publicacao_utc') or '-'} "
                  f"({r.get('data_publicacao_origem') or 'sem data'}); integridade {r['_sha_ok'] and r['_warc_uri_ok']}; "
                  f"{r.get('erro_extracao') or ''}")
        print("\nPara extrair tudo: python scripts/cd07b_coletar_portais.py extrair --write")
        return 0
    destino = raiz / (a.output_dir or TEXTOS_PADRAO)
    if destino.exists():
        raise SystemExit(f"Saida existente, sem sobrescrita: {destino}. Use --output-dir com um nome novo.")
    t0 = time.monotonic()
    tarefas = [(str(raiz), ev["warc_arquivo"], ev["warc_posicao"], ev["warc_tamanho"], s["url"], ev.get("url_final") or s["url"],
                ev["sha256_payload"], info_plano[s["url"]]["data_api_utc"], ev["quando"][:10]) for s, ev in oks]
    resultados: list[dict] = []
    tty = sys.stderr.isatty()
    prog_p = raiz / a.logs_dir / "progresso_extrair.json"
    n_proc = max(1, int(a.processos or min(8, os.cpu_count() or 1)))
    ctx = None
    with contextlib.suppress(ValueError):
        import multiprocessing
        ctx = multiprocessing.get_context("fork")
    with ProcessPoolExecutor(max_workers=n_proc, mp_context=ctx) as ex:
        for i, r in enumerate(ex.map(_tarefa_extrair, tarefas, chunksize=16), 1):
            resultados.append(r)
            if i % 50 == 0 or i == len(tarefas):
                seg = time.monotonic() - t0
                falta = seg / i * (len(tarefas) - i)
                _gravar_json_atomico(prog_p, {"feitos": i, "total": len(tarefas), "segundos": round(seg, 1),
                                              "faltam_s": round(falta), "atualizado_utc": agora_utc()})
                if tty:
                    print("\r" + linha_barra(i, len(tarefas), seg, falta) + "\033[K", end="", file=sys.stderr, flush=True)
    if tty:
        print(file=sys.stderr)
    por_url = {r["url"]: r for r in resultados}
    linhas = []
    for s, ev in oks:
        r = dict(por_url[s["url"]])
        for k in CAMPOS_TEXTOS_META:
            r.setdefault(k, "")
        r.setdefault("titulo", "")
        r.setdefault("texto", "")
        r.update(url=s["url"], url_final=ev.get("url_final") or s["url"], fonte=s["fonte"], dominio=s["dominio"],
                 criterio=s["criterio"], sessao=ev.get("_sessao", ""), passada=ev["passada"], quando_captura=ev["quando"],
                 status=ev["status"], bytes=ev["bytes"], warc_arquivo=ev["warc_arquivo"], warc_posicao=ev["warc_posicao"],
                 warc_tamanho=ev["warc_tamanho"], warc_record_id=ev["warc_record_id"])
        linhas.append(r)
    achados = marcar_trechos(linhas)
    linhas.sort(key=lambda x: (x["fonte"], x["url"]))
    vn7 = validar_vn7(raiz, linhas, sit, plano, estado, tarefas)
    marcas = marcas_por_fonte(plano, sit, linhas)
    segundos = time.monotonic() - t0
    arquivos = montar_saida_extrair(linhas, sit, marcas, vn7)
    warcs = sorted({x["warc_arquivo"] for x in linhas})
    manifesto = {"versao": VERSAO, "revisao_script": REVISAO_SCRIPT, "fase": 2, "etapa": "extrair", "criado_em_utc": agora_utc(),
                 "script_sha256": sha256_arquivo(Path(__file__).resolve()), "plano_sha256": sha256_arquivo(plano_p),
                 "eventos_sha256": {str(p.relative_to(raiz)): sha256_arquivo(p) for p in estado["sessoes"]},
                 "warc_sha256": {w: sha256_arquivo(raiz / w) for w in warcs},
                 "ambiente": {"python": platform.python_version(), **{p: versao_pacote(p) for p in
                              ("trafilatura", "htmldate", "lxml", "charset-normalizer", "dateparser", "courlan", "pandas", "pyarrow")}},
                 "trafilatura_opcoes": TRAFILATURA_OPCOES, "htmldate": {"original_date": True, "extensive_search": True,
                                                                         "max_date": "dia da captura"},
                 "ordem_datas": ["api_wp", "jsonld_artigo", "jsonld_outro", "meta_article", "htmldate_original"],
                 "marcas_f4a": {"curto_menos_de": LIMITE_CURTO, "trecho_min_caracteres": LIMITE_TRECHO,
                                "trecho_fracao_paginas": FRACAO_TRECHO, "fonte_regra_propria_acima_de": FRACAO_REGRA_FONTE},
                 "defasagem_available_at_dias": DEFASAGEM_DIAS, "trechos_repetidos_por_fonte": achados,
                 "situacao": dict(Counter(x["situacao"] for x in sit)), "paginas_extraidas": len(linhas),
                 "vn7": [{k: v[k] for k in ("item", "n", "n_ok", "aprovada")} for v in vn7],
                 "vn7_aprovada": int(all(v["aprovada"] for v in vn7)), "segundos": round(segundos, 1),
                 "texto_so_no_wsl": "cd07b_textos.parquet (D2); os outros arquivos nao tem texto"}
    texto = texto_resumo_extrair(linhas, sit, marcas, vn7, segundos)
    arquivos["cd07b_textos_resumo.txt"] = texto.encode("utf-8")
    pub = publicar(raiz, a.output_dir or TEXTOS_PADRAO, arquivos, manifesto, "cd07b_textos_manifesto.json")
    print(texto)
    print(f"Publicado em {pub.relative_to(raiz)}")
    return 0


def validar_vn7(raiz: Path, linhas: list[dict], sit: list[dict], plano: list[dict], estado: dict, tarefas: list) -> list[dict]:
    """V-N7 (integridade), automatica: registro do WARC certo, sha256 do original igual ao do diario, hashes do texto
    reproduzidos, extracao deterministica numa amostra sorteada, e todas as paginas do plano com situacao."""
    def item(nome: str, n: int, n_ok: int, detalhe: str = "") -> dict:
        return {"validacao": "V-N7", "item": nome, "n": n, "n_ok": n_ok, "proporcao": round(n_ok / n, 4) if n else "",
                "limiar": 1.0, "aprovada": int(n_ok == n), "detalhe": detalhe}
    out = [item("registro_warc_response", len(linhas), sum(int(x.get("_warc_tipo_ok", 0)) for x in linhas)),
           item("uri_do_warc_igual_url_final", len(linhas), sum(int(x.get("_warc_uri_ok", 0)) for x in linhas)),
           item("sha256_original_igual_diario", len(linhas), sum(int(x.get("_sha_ok", 0)) for x in linhas))]
    boas = [x for x in linhas if not x.get("erro_extracao") and not x.get("nao_html")]
    rep = sum(1 for x in boas if sha256_bytes((x["texto"] or "").encode("utf-8")) == x["sha256_extraido"]
              and sha256_bytes(texto_normalizado(x["titulo"], x["texto"]).encode("utf-8")) == x["sha256_normalizado"])
    out.append(item("sha256_texto_reproduzido", len(boas), rep))
    rng = random.Random(SEMENTE_F2A)
    amostra = rng.sample(range(len(tarefas)), min(N_DETERMINISMO, len(tarefas))) if tarefas else []
    por_url = {x["url"]: x for x in linhas}
    iguais = 0
    for i in amostra:
        r = _tarefa_extrair(tarefas[i])
        x = por_url.get(r["url"], {})
        iguais += int(r.get("sha256_normalizado") == x.get("sha256_normalizado")
                      and r.get("data_publicacao_utc") == x.get("data_publicacao_utc"))
    out.append(item("extracao_deterministica_amostra", len(amostra), iguais, f"semente {SEMENTE_F2A}"))
    contadas = {s["url"] for s in sit}
    invalidas = estado.get("linhas_invalidas", 0)
    out.append(item("paginas_do_plano_com_situacao", len(plano), sum(1 for x in plano if x["url"] in contadas),
                    f"linhas do diario cortadas por desligamento (pedido refeito na retomada): {invalidas}"))
    return out


def marcas_por_fonte(plano: list[dict], sit: list[dict], linhas: list[dict]) -> list[dict]:
    out = []
    for f in sorted({x["fonte"] for x in plano}):
        s = [x for x in sit if x["fonte"] == f]
        ls = [x for x in linhas if x["fonte"] == f]
        boas = [x for x in ls if not x.get("nao_html") and not x.get("erro_extracao")]
        marc = sum(int(x["marcada"]) for x in boas)
        c = Counter(x["situacao"] for x in s)
        out.append({"fonte": f, "dominio": s[0]["dominio"] if s else "", "paginas_plano": len(s), "ok": c.get("ok", 0),
                    "removida": c.get("removida", 0), "outras_terminais": sum(c.get(k, 0) for k in RESULTADOS_TERMINAIS
                                                                           if k not in ("ok", "removida")),
                    "pendente": c.get("pendente", 0), "nao_recuperado": c.get("nao_recuperado", 0), "extraidas": len(boas),
                    "curto": sum(int(x["marca_curto"]) for x in boas), "sem_titulo": sum(int(x["marca_sem_titulo"]) for x in boas),
                    "sem_data": sum(int(x["marca_sem_data"]) for x in boas),
                    "trecho_repetido": sum(int(x["marca_trecho_repetido"]) for x in boas), "marcadas": marc,
                    "fracao_marcadas": round(marc / len(boas), 4) if boas else "",
                    "precisa_regra_propria": int(bool(boas) and marc / len(boas) > FRACAO_REGRA_FONTE),
                    "paywall_jsonld": sum(int(x["paywall_jsonld"]) for x in boas),
                    "fora_janela": sum(1 for x in boas if x["janela"] in ("antes", "depois")),
                    "conflito_api_pagina": sum(int(x["conflito_api_pagina"]) for x in boas),
                    "nao_html": sum(int(x.get("nao_html") or 0) for x in ls),
                    "erro_extracao": sum(1 for x in ls if x.get("erro_extracao")),
                    "origens_data": json.dumps(dict(Counter(x["data_publicacao_origem"] or "sem_data" for x in boas)),
                                               sort_keys=True)})
    return out


def montar_saida_extrair(linhas: list[dict], sit: list[dict], marcas: list[dict], vn7: list[dict]) -> dict[str, bytes]:
    meta = [{k: x.get(k, "") for k in CAMPOS_TEXTOS_META} for x in linhas]
    arquivos = {"cd07b_textos_meta.csv": csv_bytes(meta, CAMPOS_TEXTOS_META),
                "cd07b_situacao_urls.csv": csv_bytes(sit, CAMPOS_SITUACAO),
                "cd07b_marcas_por_fonte.csv": csv_bytes(marcas, CAMPOS_MARCAS_FONTE),
                "cd07b_vn7.csv": csv_bytes(vn7, CAMPOS_VALIDACOES)}
    df = pd.DataFrame([{**{k: str(x.get(k, "")) for k in CAMPOS_TEXTOS_META}, "titulo": x.get("titulo", ""),
                        "texto": x.get("texto", "")} for x in linhas], columns=CAMPOS_TEXTOS_META + ["titulo", "texto"])
    if parquet_disponivel():
        buf = io.BytesIO()
        df.to_parquet(buf, index=False)
        arquivos["cd07b_textos.parquet"] = buf.getvalue()
    else:
        arquivos["cd07b_textos.jsonl.gz"] = gzip.compress(df.to_json(orient="records", lines=True, force_ascii=False).encode("utf-8"))
    return arquivos


def texto_resumo_extrair(linhas: list[dict], sit: list[dict], marcas: list[dict], vn7: list[dict], segundos: float) -> str:
    out = [f"{VERSAO} {REVISAO_SCRIPT} - fase 2, extrair - {agora_utc()}", f"duracao: {segundos / 60:.1f} min", "",
           f"situacao das {len(sit)} paginas do plano: {dict(sorted(Counter(x['situacao'] for x in sit).items()))}",
           f"paginas extraidas: {len(linhas)}"]
    boas = [x for x in linhas if not x.get("nao_html") and not x.get("erro_extracao")]
    if boas:
        ns = sorted(int(x["n_chars"]) for x in boas)
        out.append(f"caracteres por pagina: mediana {ns[len(ns) // 2]}; p10 {ns[len(ns) // 10]}; p90 {ns[9 * len(ns) // 10]}")
        out.append(f"origem da data de publicacao: {dict(Counter(x['data_publicacao_origem'] or 'sem_data' for x in boas))}")
        out.append(f"janela pela data da pagina: {dict(Counter(x['janela'] for x in boas))}")
    out += ["", "Marcas F4a por fonte (precisa de regra propria se marcadas > 10%):"]
    for m in marcas:
        out.append(f"  {m['fonte']}: extraidas {m['extraidas']} de {m['paginas_plano']}; curto {m['curto']}; sem titulo "
                   f"{m['sem_titulo']}; sem data {m['sem_data']}; trecho repetido {m['trecho_repetido']}; marcadas "
                   f"{m['fracao_marcadas']}{' -> REGRA PROPRIA' if m['precisa_regra_propria'] else ''}; paywall {m['paywall_jsonld']}; "
                   f"fora da janela {m['fora_janela']}; conflito API x pagina {m['conflito_api_pagina']}")
    out += ["", "V-N7 (integridade; limiar 100%):"]
    for v in vn7:
        out.append(f"  {v['item']}: {v['n_ok']} de {v['n']}; aprovada: {v['aprovada']}")
    out += ["", "Portao G2: V-N6 (conferencia do usuario), V-N2 e V-N7 antes de qualquer uso no CD02."]
    return "\n".join(out) + "\n"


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


def _html_noticia(titulo: str, paragrafos: list[str], jsonld: list | None = None, meta_pub: str = "", meta_mod: str = "",
                  extra: str = "") -> bytes:
    ld = "".join(f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>' for j in (jsonld or []))
    metas = (f'<meta property="article:published_time" content="{meta_pub}">' if meta_pub else "") + \
            (f'<meta property="article:modified_time" content="{meta_mod}">' if meta_mod else "")
    corpo = "".join(f"<p>{p}</p>" for p in paragrafos)
    return (f'<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>{titulo} | Portal</title>{metas}{ld}'
            f'</head><body><header><nav><a href="/">Inicio</a> MENU-DO-SITE</nav></header><main><article><h1>{titulo}</h1>'
            f'{extra}{corpo}</article></main><aside>BARRA-LATERAL mais lidas</aside><footer>RODAPE-DO-SITE</footer></body></html>'
            ).encode("utf-8")


def _paragrafos(chave: str, n: int = 4) -> list[str]:
    return [f"Paragrafo {i} da noticia {chave}: o fundo imobiliario {chave.upper()} informou aos cotistas que a vacancia "
            f"do portfolio caiu e que os contratos de locacao {chave}-{i} foram renegociados com prazo maior e reajuste "
            f"pelo IPCA, segundo o comunicado divulgado ao mercado." for i in range(1, n + 1)]


AVISO_TESTE = ("Aviso legal: este conteudo tem carater meramente informativo e nao constitui recomendacao de compra ou venda "
               "de cotas de fundos imobiliarios; rentabilidade passada nao e garantia de rentabilidade futura e o investidor "
               "deve ler o regulamento antes de investir.")


def _cenario_fase2(raiz: Path) -> tuple[dict, dict]:
    """Projeto sintetico da fase 2: configuracao com 2 fontes, 4 indices da fase 1 e as rotas do servidor falso."""
    import yaml
    A, Bt = "https://www.alfa.com.br", "https://beta.com.br"
    cfg = {"contato": "<e-mail removido>", "intervalo_min_s": 5, "versao_config": 99,
           "fontes": [{"id": "alfa", "dominio": "www.alfa.com.br",
                       "listagens": [{"nome": "l", "url": f"{A}/fiis/", "padrao_artigo": r"^https://www\.alfa\.com\.br/.+$"}]},
                      {"id": "beta", "dominio": "beta.com.br",
                       "listagens": [{"nome": "l", "url": f"{Bt}/fiis/", "padrao_artigo": r"^https://beta\.com\.br/.+$"}]}]}
    (raiz / "config").mkdir(parents=True)
    (raiz / CONFIG_PADRAO).write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")
    u = {k: f"{A}/noticias/{k}-fundo-imobiliario/" for k in ("a1", "a2", "a3", "a4", "a5", "a6", "a7", "a9", "a10")}
    u["a8"] = f"{A}/privado/a8-fundo-imobiliario/"
    u.update({k: f"{Bt}/{k}-fundo-imobiliario-noticia/" for k in ("b1", "b2", "b3", "b4", "b5", "b6", "b7", "b8")})
    def lin(k, fonte, dom, janela, origem, api="", dt=""):
        return {"url": u[k], "fonte": fonte, "dominio": dom, "titulo": k, "data_origem": origem, "data_iso_utc": dt or api,
                "data_local": (dt or api)[:10], "janela": janela, "data_api_utc": api, "wp_id": "1" if api else "", "relevante": "1"}
    linhas = {
        "v1": [lin("a1", "alfa", "www.alfa.com.br", "dentro", "api_wp", "2023-05-10T12:30:00+00:00"),
               lin("a2", "alfa", "www.alfa.com.br", "dentro", "api_wp", "2023-06-01T12:00:00+00:00"),
               lin("a3", "alfa", "www.alfa.com.br", "dentro", "api_wp", "2023-07-01T12:00:00+00:00"),
               lin("b1", "beta", "beta.com.br", "dentro", "sitemap_lastmod", dt="2022-01-05T10:00:00+00:00")],
        "v2": [lin(k, "alfa", "www.alfa.com.br", "dentro", "api_wp", "2024-02-01T12:00:00+00:00")
               for k in ("a4", "a5", "a6", "a7", "a8", "a9", "a10")]
              + [lin("b1", "beta", "beta.com.br", "dentro", "api_wp", "2022-01-04T10:00:00+00:00")],
        "v3": [lin(k, "beta", "beta.com.br", "dentro", "sitemap_lastmod", dt="2022-03-01T10:00:00+00:00")
               for k in ("b2", "b3", "b4", "b5")]
              + [lin("b6", "beta", "beta.com.br", "depois", "sitemap_lastmod", dt="2026-09-20T10:00:00+00:00"),
                 lin("b7", "beta", "beta.com.br", "depois", "api_wp", "2026-09-21T10:00:00+00:00"),
                 lin("b8", "beta", "beta.com.br", "antes", "api_wp", "2009-12-01T10:00:00+00:00")],
        "v3_rep": []}
    for nome, ls in linhas.items():
        pasta = raiz / f"data/text_corpus/registry/cd07b_indice_{nome}"
        pasta.mkdir(parents=True)
        (pasta / "cd07b_indice.csv").write_bytes(csv_bytes(ls, CAMPOS_INDICE))
        (pasta / "cd07b_manifesto.json").write_bytes(json_bytes({"revisao_script": "1.1.0", "outputs_sha256": {
            "cd07b_indice.csv": sha256_arquivo(pasta / "cd07b_indice.csv")}}))
    ld_a1 = [{"@context": "https://schema.org", "@type": "WebPage", "datePublished": "2020-01-01T00:00:00-03:00"},
             {"@context": "https://schema.org", "@type": "NewsArticle", "headline": "FII A1 anuncia rendimento",
              "datePublished": "2023-05-10T09:30:00-03:00",
              "dateModified": "2024-01-02T11:00:00-03:00"}]
    pag = {
        "a1": _html_noticia("FII A1 anuncia rendimento", _paragrafos("a1"), ld_a1),
        "a2": _html_noticia("FII A2 compra galpao", _paragrafos("a2"),
                            [{"@type": "NewsArticle", "datePublished": "2023-06-05T10:00:00-03:00"}]),
        "a3": _html_noticia("FII A3 exclusivo para assinantes", ["Conteudo exclusivo para assinantes do portal."],
                            [{"@type": "NewsArticle", "datePublished": "2023-07-01T09:00:00-03:00", "isAccessibleForFree": "False"}]),
        "a6": _html_noticia("FII A6 muda de endereco", _paragrafos("a6"),
                            [{"@type": "NewsArticle", "datePublished": "2024-02-01T09:00:00-03:00"}]),
        "a9": _html_noticia("FII A9 volta na segunda passada", _paragrafos("a9"),
                            [{"@type": "NewsArticle", "datePublished": "2024-02-01T09:00:00-03:00"}]),
        "b1": _html_noticia("FII B1 relatorio mensal", _paragrafos("b1") + [AVISO_TESTE],
                            [{"@context": "https://schema.org", "@graph": [
                                {"@type": "WebSite", "name": "Beta"},
                                {"@type": "NewsArticle", "datePublished": "2022-01-04T07:00:00-03:00"}]}]),
        "b2": _html_noticia("FII B2 emissao de cotas", _paragrafos("b2") + [AVISO_TESTE], meta_pub="2022-03-01T08:00:00-03:00"),
        "b3": _html_noticia("FII B3 assembleia", _paragrafos("b3") + [AVISO_TESTE],
                            [{"@type": "WebPage", "datePublished": "2022-03-02T08:00:00-03:00"}]),
        "b4": _html_noticia("FII B4 dividendos", _paragrafos("b4") + [AVISO_TESTE],
                            extra='<time datetime="2022-03-12T10:00:00-03:00" class="entry-date published">12 mar</time>'),
        "b5": _html_noticia("FII B5 sem nenhuma referencia temporal", _paragrafos("b5")),
        "b6": _html_noticia("FII B6 corrigida depois", _paragrafos("b6"),
                            [{"@type": "NewsArticle", "datePublished": "2025-05-01T09:00:00-03:00",
                              "dateModified": "2026-09-20T07:00:00-03:00"}]),
    }
    html = {"Content-Type": "text/html; charset=utf-8"}
    estado = {"a9": 0}

    def a9(n):
        estado["a9"] += 1
        return TimeoutError("lento") if estado["a9"] <= 3 else (200, html, pag["a9"])
    rotas = {f"{A}/robots.txt": (200, {}, b"User-agent: *\nDisallow: /privado/\n"),
             f"{Bt}/robots.txt": (200, {}, b"User-agent: *\nDisallow:\n"),
             u["a4"]: (404, html, b"nao achei"), u["a5"]: (410, html, b"removida"),
             u["a6"]: (301, {"Location": "/noticias/a6-novo-endereco-fundo/"}, b""),
             f"{A}/noticias/a6-novo-endereco-fundo/": (200, html, pag["a6"]),
             u["a7"]: (301, {"Location": "https://www.outro.com.br/a7/"}, b""),
             u["a9"]: a9, u["a10"]: (429, {"Retry-After": "2"}, b"")}
    for k in ("a1", "a2", "a3", "b1", "b2", "b3", "b4", "b5", "b6"):
        rotas[u[k]] = (200, html, pag[k])
    return {"urls": u, "rotas": rotas, "estado": estado}, cfg


class _Relogio:
    def __init__(self, inicio: datetime):
        self.t = inicio

    def __call__(self) -> datetime:
        self.t += timedelta(seconds=1)
        return self.t

    def avancar(self, horas: float) -> None:
        self.t += timedelta(hours=horas)


def _ns2(raiz: Path, write: bool, **kw) -> argparse.Namespace:
    base = dict(root=raiz, config=CONFIG_PADRAO, fontes=None, indices=None, fase2_dir=FASE2_DIR, logs_dir=FASE2_LOGS,
                raw_dir=RAW_PADRAO, output_dir=None, processos=2, write=write)
    base.update(kw)
    return argparse.Namespace(**base)


def _eventos(raiz: Path) -> list[dict]:
    evs = []
    for p in sorted((raiz / FASE2_DIR / "sessoes").glob("*/eventos.jsonl")):
        evs += [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    return evs


def _testes_120(checa: Callable[[bool, str], None]) -> None:
    """Revisao 1.2.0: plano (F1a, F2a), coleta retomavel com passadas (F3a), extracao, datas, marcas (F4a) e V-N7."""
    # utilitarios
    checa(hora_brasilia("2026-11-29T15:30:00+00:00") == "29/11 12:30 (horario de Brasilia)", "hora de Brasilia")
    checa(linha_barra(43, 100, 125, 1800).startswith("[########............]  43%  43 de 100  2:05  faltam ~30 min"),
          f"barra de progresso {linha_barra(43, 100, 125, 1800)!r}")
    checa("falta <1 min" in linha_barra(1, 2, 3, 20) and "faltam ~2.0 h" in linha_barra(1, 2, 3, 7200)
          and "12.345 de 42.484" in linha_barra(12345, 42484, 1, None), "barra: tempo restante e milhar")
    us = [f"https://x.com.br/n{i}-a-b/" for i in range(40)]
    o1, o2 = ordenar_f2a(us, "x.com.br"), ordenar_f2a(list(reversed(us)), "x.com.br")
    checa(o1 == o2 and sorted(o1) == sorted(us) and o1 != sorted(us) and ordenar_f2a(us, "y.com.br") != o1,
          "F2a: mesma semente, mesma ordem; e um sorteio; depende do dominio")
    checa(criterio_f1a({"janela": "dentro", "data_origem": "api_wp"}) == "janela"
          and criterio_f1a({"janela": "depois", "data_origem": "sitemap_lastmod"}) == "lastmod_depois"
          and criterio_f1a({"janela": "depois", "data_origem": "api_wp"}) == ""
          and criterio_f1a({"janela": "antes", "data_origem": "sitemap_lastmod"}) == "", "F1a: criterios")
    checa(texto_normalizado("Titulo&nbsp; <b>A</b>", "Café   com\n\n leite") == "Titulo A\nCafé com leite",
          f"normalizacao NFC e espacos {texto_normalizado('Titulo&nbsp; <b>A</b>', 'Cafe' + chr(0x301) + '   com  leite')!r}")
    utc = timezone.utc
    est = {"pedidos": {"u1": [{"resultado": "falha", "passada": 1}], "u2": [{"resultado": "ok", "passada": 1}]},
           "passadas": {"d": {1: {"inicio": {}}}}}
    ag = agenda_dominio("d", ["u1", "u2", "u3", "u4"], est, datetime(2026, 1, 1, tzinfo=utc))
    checa(ag["acao"] == "rodar" and ag["passada"] == 1 and ag["candidatas"] == ["u3", "u4"],
          f"F3a: passada interrompida continua so com o que nao foi pedido nela {ag}")
    est["passadas"]["d"][1]["fim"] = {"quando": "2026-01-01T00:00:00+00:00"}
    ag = agenda_dominio("d", ["u1", "u2", "u3", "u4"], est, datetime(2026, 1, 1, 11, 59, tzinfo=utc))
    checa(ag["acao"] == "aguardando" and ag["passada"] == 2 and ag["libera_em"] == "2026-01-01T12:00:00+00:00",
          f"F3a: passada 2 so 12 h depois do fim da 1 {ag}")
    ag = agenda_dominio("d", ["u1", "u2", "u3", "u4"], est, datetime(2026, 1, 1, 12, 0, 1, tzinfo=utc))
    checa(ag["acao"] == "rodar" and ag["passada"] == 2 and ag["candidatas"] == ["u1", "u3", "u4"],
          f"F3a: passada 2 com as falhas e as que ficaram sem pedido, na ordem do plano {ag}")
    est["pedidos"]["u1"].append({"resultado": "falha", "passada": 2})
    ag = agenda_dominio("d", ["u1", "u2", "u3", "u4"], est, datetime(2026, 1, 1, 12, 0, 1, tzinfo=utc))
    checa(ag["candidatas"] == ["u3", "u4"], "F3a: dentro da passada, a mesma pagina nao e pedida duas vezes")
    r404, _ = classificar_fase2(Resp(404, "x", [], b""), {"url": "u", "status": 404, "motivo": "http_404"})
    r403, _ = classificar_fase2(Resp(403, "x", [], b""), {"url": "u", "status": 403, "motivo": "http_403"})
    rext, iext = classificar_fase2(Resp(301, "x", [("Location", "https://o.com/")], b""),
                                   {"url": "u", "status": 301, "motivo": "redirecionamento_externo:https://o.com/"})
    rrob, _ = classificar_fase2(None, {"url": "u", "status": "", "motivo": "bloqueado_robots"})
    rnet, _ = classificar_fase2(None, {"url": "u", "status": "", "motivo": "erro_rede:TimeoutError"})
    checa(r404 == "removida" and r403 == "falha" and rext == "externo" and iext["url_final"] == "https://o.com/"
          and rrob == "bloqueado_robots" and rnet == "falha" and "falha" not in RESULTADOS_TERMINAIS
          and classificar_fase2(Resp(410, "x", [], b""), {"url": "u"})[0] == "removida"
          and classificar_fase2(Resp(503, "x", [], b""), {"url": "u"})[0] == "falha"
          and classificar_fase2(Resp(451, "x", [], b""), {"url": "u"})[0] == "http_outro", "classificacao dos resultados")
    orig = None if parquet_disponivel() else _instalar_parquet_csv()
    try:
        with tempfile.TemporaryDirectory() as td:
            raiz = Path(td)
            cen, cfg = _cenario_fase2(raiz)
            u, rotas = cen["urls"], cen["rotas"]
            relog = _Relogio(datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc))
            linhas, info = ler_indices_fase2(raiz, INDICES_FASE2)
            b1 = next(x for x in linhas if x["url"] == u["b1"])
            checa(len(linhas) == 18 and b1["data_origem"] == "api_wp" and info[1]["repetidas"] == 1,
                  "indices: uniao pela URL; repetida fica com a data de maior prioridade")
            plano, excl = montar_plano(linhas, cfg["fontes"])
            checa(len(plano) == 16 and excl == Counter({"depois:api_wp": 1, "antes:api_wp": 1})
                  and Counter(x["criterio"] for x in plano) == Counter({"janela": 15, "lastmod_depois": 1}),
                  f"F1a: plano com janela e lastmod depois {Counter(x['criterio'] for x in plano)} {excl}")
            lw = [{"url": "https://www.beta.com.br/x-y-z/", "fonte": "beta", "dominio": "www.beta.com.br", "janela": "dentro",
                   "data_origem": "api_wp", "indice": "v1"}]
            pw, _ = montar_plano(lw, cfg["fontes"])
            checa(pw[0]["dominio"] == "www.beta.com.br", "plano: host com www da fonte sem www na configuracao")
            try:
                montar_plano([dict(lw[0], url="https://outro.com.br/x-y-z/", dominio="outro.com.br")], cfg["fontes"])
                raise AssertionError("host de outra fonte deveria parar")
            except SystemExit:
                checa(True, "plano: host fora da fonte recusado")
            p_alfa = [x["url"] for x in plano if x["dominio"] == "www.alfa.com.br"]
            checa(p_alfa == ordenar_f2a(p_alfa, "www.alfa.com.br") and [x["ordem"] for x in plano[:3]] == [1, 2, 3],
                  "F2a: o plano segue a ordem sorteada")
            # contato vazio: nada e pedido
            import yaml
            c0 = json.loads(json.dumps(cfg))
            c0["contato"] = ""
            (raiz / "config" / "sem.yaml").write_text(yaml.safe_dump(c0), encoding="utf-8")
            f0 = _Falso(rotas)
            try:
                executar_coletar(_ns2(raiz, True, config="config/sem.yaml"), abrir=f0, dormir=lambda s: None,
                                 relogio=lambda: 0.0, relogio_utc=relog, sinais=False)
                raise AssertionError("sem contato deveria parar")
            except SystemExit:
                checa(sum(f0.chamadas.values()) == 0, "coletar sem contato: nenhum pedido")
            # previa
            fp = _Falso(rotas)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                executar_coletar(_ns2(raiz, False), abrir=fp, dormir=lambda s: None, relogio=lambda: 0.0,
                                 relogio_utc=relog, sinais=False)
            sp = buf.getvalue()
            checa("PREVIA" in sp and "16 paginas = 15 na janela + 1" in sp and not (raiz / FASE2_DIR).exists()
                  and not (raiz / RAW_PADRAO).exists() and not (raiz / FASE2_LOGS).exists(), "previa da coleta nao grava nada")
            pedidas = [k for k in fp.chamadas if "robots" not in k]
            checa(len({x for x in pedidas if "alfa" in x} - {"https://www.alfa.com.br/noticias/a6-novo-endereco-fundo/"}) <= 2
                  and len([x for x in pedidas if "beta" in x]) == 2, f"previa: 2 paginas por fonte {pedidas}")
            checa("caracteres em" in sp and "publicacao:" in sp, "previa mostra a extracao")
            # trava ocupada
            (raiz / FASE2_LOGS).mkdir(parents=True)
            (raiz / FASE2_LOGS / "coleta.lock").write_text(str(os.getppid()))
            ft = _Falso(rotas)
            try:
                executar_coletar(_ns2(raiz, True), abrir=ft, dormir=lambda s: None, relogio=lambda: 0.0, relogio_utc=relog,
                                 sinais=False)
                raise AssertionError("trava ocupada deveria parar")
            except SystemExit as e:
                checa("rodando" in str(e) and sum(ft.chamadas.values()) == 0, "trava: duas coletas ao mesmo tempo, nao")
            try:
                executar_extrair(_ns2(raiz, True))
                raise AssertionError("extrair com coleta rodando deveria parar")
            except SystemExit as e:
                checa("rodando" in str(e), "extrair espera a coleta terminar")
            (raiz / FASE2_LOGS / "coleta.lock").unlink()
            # sessao 1, interrompida depois de 4 paginas
            parar = threading.Event()
            fs1 = _Falso(rotas)
            n_art = [0]

            def abrir_1(url, cab, timeout):
                if "robots" not in url:
                    n_art[0] += 1
                    if n_art[0] >= 4:
                        parar.set()
                return fs1(url, cab, timeout)
            with contextlib.redirect_stdout(io.StringIO()):
                executar_coletar(_ns2(raiz, True), abrir=abrir_1, dormir=lambda s: None, relogio=lambda: 0.0,
                                 relogio_utc=relog, parar=parar, sinais=False)
            ev1 = _eventos(raiz)
            ped1 = [e["url"] for e in ev1 if e["e"] == "pedido"]
            checa(ped1 and not any(e["e"] == "passada_fim" for e in ev1) and any(e["e"] == "fim" and e["interrompida"] for e in ev1),
                  f"sessao interrompida: sem fim de passada ({len(ped1)} pedidos)")
            checa((raiz / FASE2_DIR / "plano_fase2.csv").exists() and json.loads((raiz / FASE2_DIR / "plano_fase2.json")
                  .read_text(encoding="utf-8"))["n"] == 16, "plano gravado na primeira sessao")
            # sessao 2: retoma sem repetir pedido
            fs2 = _Falso(rotas)
            with contextlib.redirect_stdout(io.StringIO()):
                executar_coletar(_ns2(raiz, True), abrir=fs2, dormir=lambda s: None, relogio=lambda: 0.0,
                                 relogio_utc=relog, sinais=False)
            checa(not (set(ped1) & {k for k in fs2.chamadas if "robots" not in k}),
                  "retomada: nenhuma pagina ja pedida e pedida de novo")
            ev2 = _eventos(raiz)
            ped = defaultdict(list)
            for e in ev2:
                if e["e"] == "pedido":
                    ped[e["url"]].append(e)
            checa(all(len(v) == 1 for v in ped.values()) and len(ped) == 16, f"passada 1 completa, 1 pedido por pagina {len(ped)}")
            res = {k: ped[v][-1]["resultado"] for k, v in u.items() if v in ped}
            checa(res["a4"] == "removida" and res["a5"] == "removida" and res["a7"] == "externo"
                  and res["a8"] == "bloqueado_robots" and res["a9"] == "falha" and res["a10"] == "falha" and res["a6"] == "ok"
                  and ped[u["a6"]][0]["url_final"].endswith("/a6-novo-endereco-fundo/")
                  and ped[u["a7"]][0]["url_final"] == "https://www.outro.com.br/a7/", f"resultados da passada 1 {res}")
            checa(fs2.chamadas[u["a8"]] == 0 and (fs1.chamadas[u["a8"]] + fs2.chamadas[u["a8"]]) == 0,
                  "robots.txt respeitado na fase 2")
            fins = [e for e in ev2 if e["e"] == "passada_fim"]
            checa(len(fins) == 2 and all(e["motivo"] == "concluida" for e in fins), "fim da passada 1 nos dois sites")
            ok_ev = ped[u["a1"]][0]
            cabw, bloco = ler_registro_warc(raiz / ok_ev["warc_arquivo"], int(ok_ev["warc_posicao"]), int(ok_ev["warc_tamanho"]))
            checa(cabw["WARC-Type"] == "response" and sha256_bytes(payload_http(bloco)) == ok_ev["sha256_payload"]
                  and "cd07b_fase2_" in ok_ev["warc_arquivo"], "pagina guardada no WARC da fase 2, com sha256")
            resumo = json.loads(next((raiz / FASE2_DIR / "sessoes").glob("*/resumo_sessao.json")).read_text(encoding="utf-8"))
            checa(all(sha256_arquivo(raiz / w) == s for w, s in resumo["warc_sha256"].items()) and resumo["warc_sha256"],
                  "resumo da sessao com o sha256 dos WARC")
            checa("<e-mail removido>" not in "".join(p.read_text(encoding="utf-8") for p in
                                                              (raiz / FASE2_DIR).rglob("*.json*")), "contato fora dos diarios")
            # antes das 12 h: nada
            relog.avancar(1)
            f3 = _Falso(rotas)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                executar_coletar(_ns2(raiz, True), abrir=f3, dormir=lambda s: None, relogio=lambda: 0.0, relogio_utc=relog,
                                 sinais=False)
            checa(sum(f3.chamadas.values()) == 0 and "liberada em" in buf.getvalue(), "F3a: antes de 12 h, nenhuma passada nova")
            # passada 2, depois de 12 h: so as falhas
            relog.avancar(12)
            f4 = _Falso(rotas)
            with contextlib.redirect_stdout(io.StringIO()):
                executar_coletar(_ns2(raiz, True), abrir=f4, dormir=lambda s: None, relogio=lambda: 0.0, relogio_utc=relog,
                                 sinais=False)
            pedidas4 = {k for k in f4.chamadas if "robots" not in k}
            checa(pedidas4 == {u["a9"], u["a10"]}, f"passada 2 so com as falhas {pedidas4}")
            # passadas 3 e 4
            relog.avancar(13)
            f5 = _Falso(rotas)
            with contextlib.redirect_stdout(io.StringIO()):
                executar_coletar(_ns2(raiz, True), abrir=f5, dormir=lambda s: None, relogio=lambda: 0.0, relogio_utc=relog,
                                 sinais=False)
            checa({k for k in f5.chamadas if "robots" not in k} == {u["a10"]}, "passada 3: so a que continua falhando")
            relog.avancar(13)
            f6 = _Falso(rotas)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                executar_coletar(_ns2(raiz, True), abrir=f6, dormir=lambda s: None, relogio=lambda: 0.0, relogio_utc=relog,
                                 sinais=False)
            checa(sum(f6.chamadas.values()) == 0 and "nao recuperado" in buf.getvalue(), "F3a: no maximo 3 passadas")
            evs = _eventos(raiz)
            checa(all(int(e["passada"]) <= MAX_PASSADAS for e in evs if e["e"] == "pedido")
                  and sum(1 for e in evs if e["e"] == "pedido" and e["url"] in (u["a4"], u["a5"])) == 2,
                  "removida nunca e pedida de novo")
            # plano mudou: recusa
            pv1 = raiz / "data/text_corpus/registry/cd07b_indice_v1"
            guardado = (pv1 / "cd07b_indice.csv").read_bytes(), (pv1 / "cd07b_manifesto.json").read_bytes()
            ls = list(csv.DictReader(io.StringIO(guardado[0].decode("utf-8-sig"))))
            ls[0]["janela"] = "antes"
            (pv1 / "cd07b_indice.csv").write_bytes(csv_bytes(ls, CAMPOS_INDICE))
            (pv1 / "cd07b_manifesto.json").write_bytes(json_bytes({"outputs_sha256": {"cd07b_indice.csv":
                                                                                      sha256_arquivo(pv1 / "cd07b_indice.csv")}}))
            f7 = _Falso(rotas)
            try:
                executar_coletar(_ns2(raiz, True), abrir=f7, dormir=lambda s: None, relogio=lambda: 0.0, relogio_utc=relog,
                                 sinais=False)
                raise AssertionError("plano diferente deveria parar")
            except SystemExit as e:
                checa("plano gravado" in str(e) and sum(f7.chamadas.values()) == 0, "plano diferente do gravado: recusa")
            (pv1 / "cd07b_indice.csv").write_bytes(b"x")
            try:
                ler_indices_fase2(raiz, INDICES_FASE2)
                raise AssertionError("indice adulterado deveria parar")
            except SystemExit as e:
                checa("nao confere" in str(e), "indice com sha256 diferente do manifesto: recusa")
            (pv1 / "cd07b_indice.csv").write_bytes(guardado[0])
            (pv1 / "cd07b_manifesto.json").write_bytes(guardado[1])
            # extrair: previa e publicacao
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                executar_extrair(_ns2(raiz, False))
            checa("PREVIA" in buf.getvalue() and not (raiz / TEXTOS_PADRAO).exists(), "previa da extracao nao grava")
            with contextlib.redirect_stdout(io.StringIO()):
                executar_extrair(_ns2(raiz, True, processos=1))
            pub = raiz / TEXTOS_PADRAO
            man = json.loads((pub / "cd07b_textos_manifesto.json").read_text(encoding="utf-8"))
            for nome, sha in man["outputs_sha256"].items():
                checa(sha256_arquivo(pub / nome) == sha, f"sha de {nome}")
            meta = {r["url"]: r for r in csv.DictReader(io.StringIO((pub / "cd07b_textos_meta.csv").read_text(encoding="utf-8-sig")))}
            sit = {r["url"]: r for r in csv.DictReader(io.StringIO((pub / "cd07b_situacao_urls.csv").read_text(encoding="utf-8-sig")))}
            checa(sit[u["a10"]]["situacao"] == "nao_recuperado" and sit[u["a9"]]["situacao"] == "ok"
                  and sit[u["a4"]]["situacao"] == "removida" and sit[u["a7"]]["situacao"] == "externo"
                  and sit[u["a8"]]["situacao"] == "bloqueado_robots" and len(sit) == 16, "situacao final das paginas")
            m1 = meta[u["a1"]]
            checa(m1["data_publicacao_origem"] == "api_wp" and m1["data_publicacao_utc"] == "2023-05-10T12:30:00+00:00"
                  and m1["data_jsonld_artigo_utc"] == "2023-05-10T12:30:00+00:00"
                  and m1["data_jsonld_outro_utc"] == "2020-01-01T03:00:00+00:00" and m1["conflito_api_pagina"] == "0"
                  and m1["data_atualizacao_utc"] == "2024-01-02T14:00:00+00:00" and m1["data_atualizacao_origem"] == "jsonld_artigo"
                  and m1["available_at_utc"] == "2023-05-17T12:30:00+00:00" and m1["janela"] == "dentro",
                  f"datas: API primeiro; JSON-LD do artigo, nao da pagina; atualizacao separada {m1}")
            checa(meta[u["a2"]]["conflito_api_pagina"] == "1", "API x pagina com mais de 1 dia: marcada")
            m3 = meta[u["a3"]]
            checa(m3["paywall_jsonld"] == "1" and m3["marca_curto"] == "1" and m3["marcada"] == "1", f"paywall e curto {m3}")
            checa(meta[u["a6"]]["url_final"].endswith("/a6-novo-endereco-fundo/"), "redirecionamento: URL final guardada")
            mb = {k: meta[u[k]] for k in ("b1", "b2", "b3", "b4", "b5", "b6")}
            checa(mb["b1"]["data_publicacao_origem"] == "api_wp" and mb["b1"]["conflito_api_pagina"] == "0"
                  and mb["b6"]["data_publicacao_origem"] == "jsonld_artigo" and mb["b2"]["data_publicacao_origem"] == "meta_article"
                  and mb["b3"]["data_publicacao_origem"] == "jsonld_outro"
                  and mb["b4"]["data_publicacao_origem"] == "htmldate_original"
                  and mb["b4"]["data_publicacao_local"] == "2022-03-12",
                  f"ordem das datas sem API: JSON-LD, meta, htmldate {[(k, v['data_publicacao_origem'], v['data_publicacao_local']) for k, v in mb.items()]}")
            checa(mb["b5"]["marca_sem_data"] == "1" and mb["b5"]["janela"] == "sem_data", f"sem data {mb['b5']['data_htmldate_utc']}")
            checa(mb["b6"]["criterio"] == "lastmod_depois" and mb["b6"]["janela"] == "dentro"
                  and mb["b6"]["data_publicacao_local"] == "2025-05-01", "lastmod depois: a data da pagina decide a janela")
            checa(all(mb[k]["marca_trecho_repetido"] == "1" for k in ("b1", "b2", "b3", "b4"))
                  and mb["b5"]["marca_trecho_repetido"] == "0" and meta[u["a1"]]["marca_trecho_repetido"] == "0",
                  "F4a: trecho repetido em 20% ou mais das paginas da fonte")
            checa(all(r["marca_sem_titulo"] == "0" for r in meta.values()), "titulo lido em todas")
            vn7 = list(csv.DictReader(io.StringIO((pub / "cd07b_vn7.csv").read_text(encoding="utf-8-sig"))))
            checa(len(vn7) == 6 and all(v["aprovada"] == "1" for v in vn7) and man["vn7_aprovada"] == 1, f"V-N7 {vn7}")
            marcas = {r["fonte"]: r for r in csv.DictReader(io.StringIO((pub / "cd07b_marcas_por_fonte.csv").read_text(encoding="utf-8-sig")))}
            checa(marcas["beta"]["precisa_regra_propria"] == "1" and marcas["alfa"]["extraidas"] == "5"
                  and marcas["alfa"]["removida"] == "2" and marcas["alfa"]["nao_recuperado"] == "1", f"marcas por fonte {marcas}")
            frase = "renegociados com prazo maior e reajuste"
            sem_texto = [p for p in pub.iterdir() if p.suffix in (".csv", ".json", ".txt")]
            checa(not any(frase in p.read_text(encoding="utf-8-sig") for p in sem_texto), "tabelas sem texto (D2)")
            if (pub / "cd07b_textos.parquet").exists():
                txt = pd.read_parquet(pub / "cd07b_textos.parquet")
            else:
                txt = pd.read_json(io.BytesIO(gzip.decompress((pub / "cd07b_textos.jsonl.gz").read_bytes())), lines=True, dtype=str)
            t1 = txt[txt["url"] == u["a1"]].iloc[0]
            checa(frase in t1["texto"] and "MENU-DO-SITE" not in t1["texto"] and "RODAPE-DO-SITE" not in t1["texto"]
                  and "BARRA-LATERAL" not in t1["texto"] and t1["titulo"] == "FII A1 anuncia rendimento",
                  "texto completo so no arquivo de textos, sem menu, barra lateral e rodape")
            ok_ev = next(e for e in _eventos(raiz) if e["e"] == "pedido" and e["url"] == u["a1"])
            cabw, bloco = ler_registro_warc(raiz / ok_ev["warc_arquivo"], int(ok_ev["warc_posicao"]), int(ok_ev["warc_tamanho"]))
            cabs, _, payload = bloco.partition(b"\r\n\r\n")
            r = extrair_pagina(payload, u["a1"], "text/html; charset=utf-8", "", "2023-05-10T12:30:00+00:00", date(2026, 11, 29))
            checa(r["sha256_original"] == m1["sha256_original"] == ok_ev["sha256_payload"]
                  and r["sha256_extraido"] == m1["sha256_extraido"] and r["sha256_normalizado"] == m1["sha256_normalizado"]
                  and sha256_bytes(texto_normalizado(t1["titulo"], t1["texto"]).encode("utf-8")) == m1["sha256_normalizado"],
                  "os tres sha256 se reproduzem a partir do WARC")
            ruim = _tarefa_extrair((str(raiz), ok_ev["warc_arquivo"], ok_ev["warc_posicao"], ok_ev["warc_tamanho"], u["a1"], u["a1"],
                                    "0" * 64, "", "2026-11-29"))
            x_ruim = dict(m1)
            x_ruim.update(ruim)
            x_ruim.update(texto=t1["texto"], titulo=t1["titulo"])
            v_ruim = validar_vn7(raiz, [x_ruim], [], [], {"pedidos": {}}, [])
            checa(v_ruim[2]["aprovada"] == 0, "V-N7 pega sha256 do original diferente do diario")
            try:
                executar_extrair(_ns2(raiz, True))
                raise AssertionError("deveria recusar sobrescrita")
            except SystemExit:
                checa(True, "extrair: sobrescrita recusada")
            pn = extrair_pagina(b"%PDF-1.4 x", "https://x.com.br/a.pdf", "application/pdf", "", "", date(2026, 11, 29))
            checa(pn["nao_html"] == 1 and not pn["texto"], "pagina que nao e HTML fica marcada")
            pl = extrair_pagina(("<html><head><meta charset='iso-8859-1'><title>Not\xedcia</title></head><body><article><p>"
                                 + "A\xe7\xe3o do fundo imobili\xe1rio com not\xedcia relevante para o cotista. " * 8
                                 + "</p></article></body></html>").encode("latin-1"), "https://x.com.br/a/", "text/html", "", "",
                                date(2026, 11, 29))
            checa(pl["codificacao"] == "iso-8859-1" and "Ação" in pl["texto"], f"codificacao declarada na pagina {pl['codificacao']}")
    finally:
        if orig is not None:
            pd.DataFrame.to_parquet, pd.read_parquet = orig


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
    _testes_120(checa)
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
    co = sub.add_parser("coletar", help="fase 2: baixa as paginas para o WARC (previa sem --write)")
    co.add_argument("--fontes", default=None, help="ids separados por virgula (padrao: todas as ativas)")
    co.add_argument("--indices", default=None, help="pastas dos indices da fase 1, separadas por virgula")
    co.add_argument("--fase2-dir", default=FASE2_DIR)
    co.add_argument("--logs-dir", default=FASE2_LOGS)
    co.add_argument("--raw-dir", default=RAW_PADRAO)
    co.add_argument("--write", action="store_true", help="coleta (ou retoma) e grava no WARC")
    ex = sub.add_parser("extrair", help="fase 2: texto, datas e hashes a partir do WARC, sem rede (previa sem --write)")
    ex.add_argument("--fase2-dir", default=FASE2_DIR)
    ex.add_argument("--logs-dir", default=FASE2_LOGS)
    ex.add_argument("--output-dir", default=None, help=f"padrao {TEXTOS_PADRAO}")
    ex.add_argument("--processos", type=int, default=None, help="processos em paralelo (padrao: ate 8)")
    ex.add_argument("--write", action="store_true", help="extrai tudo e publica em pasta nova")
    a = ap.parse_args()
    if a.self_test:
        _self_test(a.root.resolve(), a.config)
        return 0
    if a.comando == "indexar":
        return executar_indexar(a)
    if a.comando == "coletar":
        return executar_coletar(a)
    if a.comando == "extrair":
        return executar_extrair(a)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
