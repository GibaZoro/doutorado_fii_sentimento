#!/usr/bin/env python3
"""CD07b-A - diagnostico r4 dos portais candidatos (passo 5 da secao 11 da proposta). Revisao 1.0.4.

Revisao 1.0.4 aprovada em 27/11/2026 ("ok", 22h40), depois do --write da 1.0.3: F1 endereco com acento ou cedilha e
codificado (IRI para URI, RFC 3987) antes de cada pedido, inclusive em redirecionamento (o fiifacil.com.br parou com
UnicodeEncodeError; no WARC e nas tabelas o endereco fica na forma IRI, em UTF-8); F2 antes do robots.txt, consulta ao DNS do host (e do www.host), para separar site extinto
("host_inexistente") de falha temporaria ("host_inacessivel"); F3 --write com --hosts para uma repeticao documentada,
publicada em pasta propria (nunca na pasta padrao), com a lista dos hosts no manifesto.

Revisao 1.0.3 aprovada em 27/11/2026 ("ok", 18h24), depois da previa da 1.0.2: R9 no sitemap so conta o endereco de
noticia com sinal editorial (trecho como /noticias/ ou /artigos/, data no endereco, ou arquivo do sitemap de noticias
ou posts); a contagem larga fica na tabela; R10 os enderecos de exemplo sao sorteados (semente fixa por host), nao os
primeiros; R11 C2 "sim_por_noticias" quando os itens de FII vem da API ou do sitemap e pelo menos 2 das 3 noticias
abertas abrem sem login nem paywall; R12 no WordPress, tipos de post com nome de noticia primeiro, sem web stories.

Revisao 1.0.2 aprovada em 27/11/2026 ("ok", 18h11), depois da previa da 1.0.1: R5 dominio antigo so tem o historico
no dominio atual se o destino mantem o mesmo artigo (mesmo nome no fim do endereco); R6 no WordPress, todos os tipos
de post publicos (/wp/v2/types), com total na janela e amostra de 3 paginas de 100 (inicio, meio e fim) para estimar
os itens de FII com cara de noticia; a contagem por tag ou categoria e ajustada pela fracao de noticias na amostra de
20; titulos e noticias abertas so de enderecos de noticia; R7 links de menu, cabecalho, rodape e barra lateral nao
contam na secao; R8 tabela com ate 30 enderecos contados por metodo e previa com sitemaps declarados, resultado dos
arquivos do sitemap e exemplos.

Revisao 1.0.1 aprovada em 27/11/2026 ("ok", 17h55), depois da previa da 1.0.0 (que contou paginas de dados por
ticker como itens de FII no investidor10.com.br): R1 no sitemap so contam enderecos com cara de noticia (nome da
pagina com pelo menos 3 hifens, sem tag, categoria, autor ou paginacao), a regra da fase 1 que a proposta manda usar
(secao 4: "item de FII: o mesmo criterio da fase 1"); R2 secao de FII da pagina inicial: enderecos editoriais
(noticias, artigos, blog, tag, categoria) antes de listas de fundos; R3 falha de rede vira "host_inacessivel";
R4 previa com detalhes por host, em 4 sites mais variados.

Proposta aprovada em 27/11/2026 ("ok", 14h43): documentacao/PROPOSTA_CD07b_A_ampliacao_candidatos_v1_1.md,
secoes 4 (criterios C1 a C8), 5 (diagnostico r4) e 9 (testes), com A2b (C7: pelo menos 100 itens de FII na janela
ou sem data), A3a (republicacao do FNET so como conferencia cruzada) e A4a (ate 3 paginas de noticia por veiculo).

Entrada: os 117 hosts com decisao "diagnostico" em triagem_cd07b_a.csv (sha256 conferido). Para cada host:
  1. robots.txt para o user-agent do coletor (C5), seguindo ate 5 redirecionamentos, como manda a RFC 9309;
  2. pagina inicial: endereco da API do WordPress (cabecalho Link rel="https://api.w.org/") e links de secao de FII;
  3. API do WordPress: busca de tags e categorias de FII; para as que acha, total de posts na janela (X-WP-Total),
     os 20 mais recentes e o mais antigo na janela (C6, C7, C8);
  4. sitemaps declarados no robots.txt (ou /sitemap.xml, se nenhum for declarado): o indice e, so quando nao ha
     termo de FII na API, ate 20 arquivos filhos, para contar enderecos de FII (C6, C7);
  5. pagina de secao ou tag de FII (C2), com estimativa de itens pela paginacao;
  6. 20 titulos de FII, da API, da secao ou do sitemap, com a contagem dos que sao documentos do FNET (C3, A3);
  7. A4a: ate 3 paginas de noticia (a mais recente, uma do meio e a mais antiga conhecida): paywall e data na pagina.
Depois, para os dominios antigos (exame.abril.com.br, sunoresearch.com.br, valor.com.br), as 2 URLs de evidencia
da triagem: para onde redirecionam e se o destino responde (o historico antigo esta no dominio atual?).

Identificacao e ritmo: os do coletor da CD07b 1.0.1, importado de scripts/cd07b_coletar_portais.py com o sha256
conferido (mesmo user-agent com o contato do config/cd07b_fontes.yaml, Disallow e Crawl-delay respeitados, pausa
pelo Retry-After, parada apos 5 respostas 403/429 ou 10 falhas seguidas). Pelo menos 6 s entre dois pedidos
quaisquer ao mesmo grupo de hosts (mesmo dominio registravel: g1.globo.com e valor.globo.com sao um grupo).
Grupos diferentes rodam em paralelo (--trabalhadores, padrao 6, maximo 8).

Regras de decisao provisoria, fixadas antes de rodar (a decisao final e do Claude no passo 6, com "ok" do usuario):
  - C7 "sim": contagem exata >= 100 (API na janela; sitemap lido inteiro) ou estimativa >= 200 (amostra de
    sitemap; itens da 1a pagina x numero de paginas). "nao": todas as contagens < 100. "indeterminado": estimativa
    entre 100 e 199, tags e categorias que so somadas passam de 100, termo com contagem >= 100 mas posts na janela
    < 100 (outro tipo de post), ou nenhuma contagem;
  - C3 "provavel_republicacao": mais da metade dos titulos (base 20) sao documentos do FNET (fato relevante,
    comunicado ao mercado, informe, relatorio gerencial, aviso aos cotistas) ou links para o FNET;
  - C2 "sim": secao com status 200, HTML, pelo menos 5 links de noticia e sem redirecionar para login.
O que NAO faz: nao entra em login nem area de assinante, nao coleta comentarios, nao contorna bloqueio. As
respostas ficam no WARC do diagnostico, fora do dataset.

Uso (raiz do projeto, .venv_gilberto ativo):
  python scripts/diag_candidatos_cd07b_r4.py --self-test            # testes offline (sites simulados)
  python scripts/diag_candidatos_cd07b_r4.py diagnosticar           # previa: 3 hosts, nada gravado
  python scripts/diag_candidatos_cd07b_r4.py diagnosticar --write   # os 117 hosts, publicado em pasta nova
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import platform
import random
import re
import shutil
import socket
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.robotparser
import uuid
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from types import ModuleType
from typing import Any, Callable

VERSAO = "CD07b_A_diag_r4"
REVISAO_SCRIPT = "1.0.4"
COLETOR_NOME = "cd07b_coletar_portais.py"
SHA_COLETOR = "ac9d05b6f85bd0d8cfe9b7a79c49b57668ef2ce80c5260844337512c585e6115"      # CD07b 1.0.1
SHA_TRIAGEM = "8286286adbf4516aed0d25c684f67b83788cd0a029addff5707949a426a9deda"      # triagem de 27/11/2026
N_DIAGNOSTICO = 117
N_TICKERS_U0 = 346
TRIAGEM_PADRAO = "documentacao/cd07b_A_triagem/triagem_cd07b_a.csv"
CONFIG_PADRAO = "config/cd07b_fontes.yaml"
CD01_PADRAO = "data/text_corpus/registry/cd01_v1"
SAIDA_PADRAO = "diagnosticos/cd07b_r4_v1"
NOME_MANIFESTO = "cd07b_r4_manifesto.json"

INTERVALO_S = 6.0                 # proposta, secao 5
TRABALHADORES_PADRAO = 6
TRABALHADORES_MAX = 8
MAX_CRAWL_DELAY_S = 60.0          # acima disso o host so tem o robots.txt lido (fica "indeterminado")
MAX_PEDIDOS_HOST = 60
MAX_SITEMAPS_DECLARADOS = 3
MAX_FILHOS_SITEMAP = 20           # proposta, secao 5
N_TITULOS = 20                    # proposta, decisao A3
N_NOTICIAS = 3                    # proposta, decisao A4a
MIN_ITENS_C7 = 100                # proposta, decisao A2b
MIN_ESTIMATIVA_C7 = 200           # estimativa precisa do dobro (margem do erro da estimativa): escolha de projeto
MIN_LINKS_SECAO = 5
MIN_HIFENS_ARTIGO = 3
MAX_ADOCOES = 3                   # saltos de host dentro do mesmo grupo (exemplo.com.br -> www.exemplo.com.br)
JANELA_ISO = ("2010-01-04", "2026-08-10")
API_DEPOIS = "2010-01-03T23:59:59"   # 'after' da API e exclusivo: >= 04/01/2010
API_ANTES = "2026-08-11T00:00:00"    # 'before' da API e exclusivo: <= 10/08/2026
CAMPOS_POSTS = "id,date,date_gmt,link,title"
POR_PAGINA_AMOSTRA = 100          # R6
MAX_TIPOS_POST = 4                # R6: post e ate 3 tipos personalizados
FRAC_NOTICIA_EXATA = 0.9          # R6: abaixo disso a contagem por tag ou categoria vira estimativa (total x fracao)
MAX_AMOSTRA_URLS = 30             # R8 (R10: sorteio por reservatorio, semente fixa por host)
SEMENTE_AMOSTRA = 20261127
RE_EDITORIAL_ITEM = re.compile(r"/(?:noticias?|news|artigos?|articles?|blog|blogs|colunas?|colunistas?|opiniao|analises?|"
                               r"mercados?|economia|financas|investimentos?|invest|negocios|seu-dinheiro|onde-investir|"
                               r"conteudos?|materias?|reportagens?|editorias?)(?:/|$)")          # R9
RE_DATA_CAMINHO = re.compile(r"/(?:19|20)\d{2}/(?:0[1-9]|1[0-2])(?:/|$)")                        # R9
RE_SITEMAP_NOTICIA = re.compile(r"(?:news|noticia|post|artigo|article|blog)", re.I)               # R9
RE_TIPO_NOTICIA = re.compile(r"(?:news|noticia|artig|article|post|blog|coluna|analise|materia|conteudo)", re.I)   # R12
TIPOS_EXCLUIDOS = {"page", "attachment", "nav_menu_item", "wp_block", "wp_template", "wp_template_part", "wp_navigation",
                   "wp_font_family", "wp_font_face", "wp_global_styles", "product", "elementor_library", "post"}
PREVIA_HOSTS = ("investidor10.com.br", "fiis.com.br", "valor.globo.com", "sunoresearch.com.br")   # R4
DOMINIOS_ANTIGOS = ("exame.abril.com.br", "sunoresearch.com.br", "valor.com.br")
GRUPO_EXECUCAO = {"exame.abril.com.br": "exame.com", "valor.com.br": "globo.com",   # dominio antigo roda no mesmo
                  "sunoresearch.com.br": "suno.com.br"}                          # trabalhador do provavel destino
SUFIXOS_DOIS_NIVEIS = ("com.br", "org.br", "gov.br", "net.br", "edu.br", "art.br", "blog.br", "eco.br", "com.vc")
BUSCAS_TERMOS = (("tags", "fii"), ("tags", "imobili"), ("tags", "ifix"), ("categories", "fii"), ("categories", "imobili"))

RE_LINK_API = re.compile(r'<([^>]+)>\s*;\s*rel="?https://api\.w\.org/"?', re.I)
RE_FNET_TITULO = re.compile(r"\b(?:fato relevante|comunicado ao mercado|informes?|relatorios? gerencia(?:l|is)|"
                            r"aviso aos cotistas|fnet)\b")
RE_PAGINACAO = re.compile(r"(?:/(?:page|pagina|p)/(\d{1,5})/?$)|(?:[?&](?:page|pagina|pg|paged|p)=(\d{1,5})(?:&|$))", re.I)
RE_NAO_ARTIGO = re.compile(r"/(?:tags?|categorias?|category|categories|autor(?:es)?|authors?|page|pagina|wp-content|"
                           r"wp-json|feed|login|entrar|cadastro|assine)(?:/|$)")
RE_EDITORIAL = re.compile(r"/(?:noticias?|news|artigos?|blog|blogs|tags?|categorias?|category|editorias?|colunas?|"
                          r"conteudos?|analises?|mercados?)(?:/|$)")      # R2
RE_LOGIN = re.compile(r"/(?:login|entrar|signin|sign-in|minha-conta|my-account|assine|assinatura|paywall)(?:/|$|\?)", re.I)
RE_LD_GRATIS = re.compile(r'"isAccessibleForFree"\s*:\s*"?(false|true)"?', re.I)
RE_LD_DATA = re.compile(r'"datePublished"\s*:\s*"([^"]{8,40})"')
RE_FILHO_NAO_POST = re.compile(r"(?:image|video|tag|categor|author|autor|page-sitemap|pages?-sitemap|attachment|"
                               r"product|produto|web-?stor|local|taxonom)", re.I)
SINAIS_PAYWALL = ("exclusivo para assinantes", "exclusiva para assinantes", "conteudo exclusivo para assinantes",
                  "ja e assinante", "conteudo restrito", "faca login para", "faca seu login", "assine para ler",
                  "assine para continuar", "para continuar lendo", "acesso exclusivo para", "materia exclusiva")
METAS_DATA = ("article:published_time", "og:published_time", "datepublished", "date", "pubdate", "publishdate",
              "publish-date", "dc.date.issued", "sailthru.date", "parsely-pub-date", "cxenseparse:recs:publishtime")

M: ModuleType | None = None       # modulo do coletor da CD07b, carregado por carregar_coletor()
RESOLVER: Callable = socket.getaddrinfo     # F2 (o self-test troca por um resolvedor simulado)


# ----------------------------------------------------------------- coletor da CD07b (sha256 conferido)

def sha256_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def carregar_coletor(caminho: Path | None = None) -> ModuleType:
    global M
    caminho = caminho or Path(__file__).resolve().parent / COLETOR_NOME
    if not caminho.exists():
        raise SystemExit(f"ERRO: coletor da CD07b ausente: {caminho}")
    sha = sha256_arquivo(caminho)
    if sha != SHA_COLETOR:
        raise SystemExit(f"ERRO: sha256 de {caminho.name} e {sha}; esperado {SHA_COLETOR} (CD07b 1.0.1). Nada foi pedido.")
    spec = importlib.util.spec_from_file_location("cd07b_coletar_portais", caminho)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["cd07b_coletar_portais"] = mod
    spec.loader.exec_module(mod)
    if getattr(mod, "REVISAO_SCRIPT", "") != "1.0.1":
        raise SystemExit("ERRO: o coletor importado nao e a revisao 1.0.1")
    M = mod
    return mod


# ----------------------------------------------------------------- utilitarios

def agora_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def uri_ascii(url: str) -> str:
    """F1: IRI para URI (RFC 3987, secao 3.1): nome do host em IDNA e caminho e consulta em UTF-8 com %XX. Um
    endereco ja em ASCII sai igual (os %XX existentes sao mantidos)."""
    try:
        url.encode("ascii")
        return url
    except UnicodeEncodeError:
        pass
    p = urllib.parse.urlsplit(url)
    host = p.hostname or ""
    try:
        host = host.encode("idna").decode("ascii")
    except UnicodeError:
        host = urllib.parse.quote(host)
    netloc = host + (f":{p.port}" if p.port else "")
    if p.username is not None:
        netloc = urllib.parse.quote(p.username, safe="%") + (":" + urllib.parse.quote(p.password, safe="%")
                                                              if p.password is not None else "") + "@" + netloc
    caminho = urllib.parse.quote(p.path, safe="/%:@!$&'()*+,;=-._~")
    consulta = urllib.parse.quote(p.query, safe="=&%:@!$'()*+,;/?-._~")
    fragmento = urllib.parse.quote(p.fragment, safe="=&%:@!$'()*+,;/?-._~")
    return urllib.parse.urlunsplit((p.scheme, netloc, caminho, consulta, fragmento))


def abrir_ascii(abrir: Callable) -> Callable:
    """F1: todo pedido (robots.txt, paginas, API, sitemaps e redirecionamentos seguidos pelo coletor) sai em ASCII."""
    def f(url: str, cabecalhos: dict, timeout: float):
        return abrir(uri_ascii(url), cabecalhos, timeout)
    return f


def checar_dns(host: str) -> str:
    """F2: "ok", "ok_www" (so o www.host resolve) ou "falha:<erro>"."""
    erros = []
    for h in (host, "www." + host) if not host.startswith("www.") else (host,):
        try:
            RESOLVER(h, 443)
            return "ok" if h == host else "ok_www"
        except (socket.gaierror, socket.herror, UnicodeError, OSError) as e:
            erros.append(f"{h}: {type(e).__name__} {getattr(e, 'errno', '')}".strip())
    return "falha:" + "; ".join(erros)


def grupo_de(host: str) -> str:
    """Dominio registravel aproximado: as 3 ultimas partes para sufixos como com.br, senao as 2 ultimas."""
    partes = (host or "").lower().strip(".").split(".")
    if len(partes) >= 3 and ".".join(partes[-2:]) in SUFIXOS_DOIS_NIVEIS:
        return ".".join(partes[-3:])
    return ".".join(partes[-2:])


def mesmo_grupo(host_a: str, host_b: str) -> bool:
    return bool(host_a and host_b) and grupo_de(host_a) == grupo_de(host_b)


def agrupar(hosts: list[str]) -> dict[str, list[str]]:
    """Grupos de execucao: um trabalhador por grupo, pedidos do grupo em sequencia (GRUPO_EXECUCAO poe os dominios
    antigos junto do provavel destino, para o destino nao receber pedidos de dois trabalhadores ao mesmo tempo)."""
    g: dict[str, list[str]] = defaultdict(list)
    for h in sorted(hosts):
        g[GRUPO_EXECUCAO.get(h, grupo_de(h))].append(h)
    return dict(sorted(g.items()))


def titulo_fnet(titulo: str, url: str = "") -> bool:
    return bool(RE_FNET_TITULO.search(M.normalizar(titulo or ""))) or "fnet" in (urllib.parse.urlsplit(url or "").hostname or "")


def termo_fii_taxonomia(nome: str, slug: str) -> bool:
    return bool(M.RE_FII_URL.search((slug or "").lower()) or M.RE_FII_URL.search(M.normalizar(nome or "").replace(" ", "-")))


def montar_url_api(raiz: str, rota: str, params: dict | None = None) -> str:
    """Raiz no formato /wp-json/ ou ?rest_route=/ (sites sem permalinks)."""
    q = urllib.parse.urlencode(params or {})
    if "rest_route=" in raiz:
        base = raiz.split("?", 1)[0]
        return f"{base}?rest_route=/{rota.lstrip('/')}" + (f"&{q}" if q else "")
    return raiz.rstrip("/") + "/" + rota.lstrip("/") + (f"?{q}" if q else "")


def na_janela_iso(iso_utc: str) -> str:
    return M.na_janela(M.data_local_de(iso_utc)) if iso_utc else "sem_data"


def sopa_de(corpo: bytes):
    from bs4 import BeautifulSoup
    try:
        return BeautifulSoup(corpo, "lxml")
    except Exception:  # pragma: no cover
        return BeautifulSoup(corpo.decode("utf-8", errors="replace"), "html.parser")


def api_no_html(r) -> str:
    m = RE_LINK_API.search(r.cab("Link") or "")
    if m:
        return m.group(1)
    if r.corpo:
        for link in sopa_de(r.corpo).find_all("link", href=True):
            rel = link.get("rel") or []
            rel = rel if isinstance(rel, list) else [rel]
            if "https://api.w.org/" in rel:
                return link["href"]
    return ""


def links_da_pagina(sopa, base: str) -> list[tuple[str, str]]:
    out = []
    for a in sopa.find_all("a", href=True):
        u = M.canonizar(urllib.parse.urljoin(base, a["href"]))
        if u:
            texto = M.espaco(a.get_text(" ")) or M.espaco(a.get("title", "")) or M.espaco(a.get("aria-label", ""))
            out.append((u, texto))
    return out


def parece_artigo(u: str, grupo: str, caminho_secao: str = "") -> bool:
    p = urllib.parse.urlsplit(u)
    if grupo_de(p.hostname or "") != grupo:
        return False
    caminho = p.path or "/"
    if RE_NAO_ARTIGO.search(caminho.lower()) or RE_PAGINACAO.search(caminho + ("?" + p.query if p.query else "")):
        return False
    if caminho_secao and caminho.rstrip("/") == caminho_secao.rstrip("/"):
        return False
    return M.slug_de(u).count("-") >= MIN_HIFENS_ARTIGO


def numero_pagina(u: str, caminho_secao: str) -> int | None:
    p = urllib.parse.urlsplit(u)
    alvo = (p.path or "/") + ("?" + p.query if p.query else "")
    m = RE_PAGINACAO.search(alvo)
    if not m:
        return None
    sec = caminho_secao.rstrip("/")
    if not ((p.path or "/").rstrip("/").startswith(sec) or (p.path or "/").rstrip("/") == sec):
        return None
    return int(m.group(1) or m.group(2))


def analisar_secao(corpo: bytes, url: str, grupo: str) -> dict:
    sopa = sopa_de(corpo)
    for t in sopa(["script", "style", "noscript", "template", "nav", "header", "footer", "aside"]):   # R7
        t.decompose()
    for t in sopa.find_all(attrs={"role": "navigation"}):
        t.decompose()
    caminho = urllib.parse.urlsplit(url).path or "/"
    itens: dict[str, str] = {}
    externos: set[str] = set()
    max_pag = None
    for u, texto in links_da_pagina(sopa, url):
        h = urllib.parse.urlsplit(u).hostname or ""
        n = numero_pagina(u, caminho) if grupo_de(h) == grupo else None
        if n:
            max_pag = max(max_pag or 0, n)
            continue
        if grupo_de(h) != grupo:
            if M.slug_de(u).count("-") >= MIN_HIFENS_ARTIGO:
                externos.add(u)
            continue
        if parece_artigo(u, grupo, caminho):
            if len(texto) > len(itens.get(u, "")):
                itens[u] = texto
            else:
                itens.setdefault(u, "")
    n_itens = len(itens)
    frac_ext = round(len(externos) / (len(externos) + n_itens), 3) if (externos or n_itens) else 0.0
    return {"itens": [{"url": u, "titulo": t} for u, t in itens.items()], "n_itens": n_itens, "max_pagina": max_pag,
            "estimativa": n_itens * max_pag if (max_pag and n_itens) else (n_itens or None), "frac_externos": frac_ext}


def analisar_noticia(corpo: bytes) -> dict:
    html = corpo.decode("utf-8", errors="replace")
    gratis = sorted({v.lower() for v in RE_LD_GRATIS.findall(html)})
    data_ld = RE_LD_DATA.search(html)
    sopa = sopa_de(corpo)
    data_bruta, origem = "", ""
    for meta in sopa.find_all("meta"):
        chave = (meta.get("property") or meta.get("name") or meta.get("itemprop") or "").strip().lower()
        if chave in METAS_DATA and meta.get("content"):
            data_bruta, origem = meta["content"].strip(), f"meta:{chave}"
            break
    if not data_bruta and data_ld:
        data_bruta, origem = data_ld.group(1), "jsonld:datePublished"
    if not data_bruta:
        t = sopa.find("time", attrs={"datetime": True})
        if t is not None:
            data_bruta, origem = t["datetime"].strip(), "time"
    iso = M.para_utc(data_bruta)[0] if data_bruta else ""
    titulo = ""
    og = sopa.find("meta", attrs={"property": "og:title"})
    if og is not None and og.get("content"):
        titulo = M.espaco(og["content"])
    elif sopa.title is not None:
        titulo = M.espaco(sopa.title.get_text(" "))
    for t in sopa(["script", "style", "noscript", "template"]):
        t.decompose()
    raiz = sopa.find("article") or sopa
    chars = sum(len(M.espaco(p.get_text(" "))) for p in raiz.find_all("p"))
    texto = M.normalizar(sopa.get_text(" ")[:300_000])
    sinais = [s for s in SINAIS_PAYWALL if s in texto]
    return {"titulo_pagina": titulo[:300], "data_bruta": data_bruta[:60], "origem_data": origem, "data_iso_utc": iso,
            "ld_isAccessibleForFree": "|".join(gratis), "sinais_paywall": "|".join(sinais), "chars_paragrafos": chars,
            "paywall_provavel": int("false" in gratis or bool(sinais))}


def escolher_filhos_r4(filhos: list[str]) -> tuple[list[str], list[str], list[str]]:
    """(filhos com termo de FII, ate 20; amostra espacada dos filhos de posts; todos os filhos de posts sem FII)."""
    fii = [u for u in filhos if M.RE_FII_URL.search(u.lower())][:MAX_FILHOS_SITEMAP]
    resto = [u for u in filhos if u not in fii and not RE_FILHO_NAO_POST.search(u.rsplit("/", 1)[-1])]
    vagas = MAX_FILHOS_SITEMAP - len(fii)
    if vagas <= 0 or not resto:
        return fii, [], resto
    if len(resto) <= vagas:
        return fii, list(resto), resto
    idx = sorted({round(i * (len(resto) - 1) / (vagas - 1)) for i in range(vagas)}) if vagas > 1 else [0]
    return fii, [resto[i] for i in idx], resto


# ----------------------------------------------------------------- ritmo por grupo e sessao por host

class Ritmo:
    """Pelo menos 'intervalo' segundos entre o inicio de dois pedidos quaisquer do mesmo grupo de hosts."""

    def __init__(self, intervalo: float, dormir: Callable[[float], None], relogio: Callable[[], float]):
        self.intervalo, self.dormir, self.relogio = float(intervalo), dormir, relogio
        self.ultimo: float | None = None
        self.lock = threading.Lock()

    def envolver(self, abrir: Callable[..., Any]) -> Callable[..., Any]:
        def ritmado(url: str, cabecalhos: dict, timeout: float):
            with self.lock:
                if self.ultimo is not None:
                    falta = self.intervalo - (self.relogio() - self.ultimo)
                    if falta > 0:
                        self.dormir(falta)
                self.ultimo = self.relogio()
            return abrir(url, cabecalhos, timeout)
        return ritmado


class SessaoHost:
    """Um host da triagem: um Coletor da CD07b por nome de host visitado, todos com o mesmo ritmo do grupo."""

    def __init__(self, host: str, ua: str, abrir: Callable, dormir: Callable, relogio: Callable, warc=None,
                 raiz: Path | None = None, ritmo: Ritmo | None = None):
        self.host, self.grupo, self.ua, self.ritmo = host, grupo_de(host), ua, ritmo
        self.abrir, self.dormir, self.relogio, self.warc, self.raiz = abrir, dormir, relogio, warc, raiz
        self.coletores: dict[str, Any] = {}
        self.robots_info: dict[str, dict] = {}

    def coletor(self, hostname: str):
        if hostname not in self.coletores:
            self.coletores[hostname] = M.Coletor(self.host, hostname, self.ua, INTERVALO_S, abrir=self.abrir,
                                                 dormir=self.dormir, relogio=self.relogio, warc=self.warc, raiz=self.raiz)
        return self.coletores[hostname]

    @property
    def n_pedidos(self) -> int:
        return sum(c.n_pedidos for c in self.coletores.values())

    def capturas(self) -> list[dict]:
        return [cap for c in self.coletores.values() for cap in c.capturas]

    def parado(self) -> str:
        return "; ".join(f"{h}: {c.parado}" for h, c in self.coletores.items() if c.parado)

    def robots(self, hostname: str, esquemas: tuple[str, ...] = ("https", "http")) -> dict:
        """robots.txt pela RFC 9309: segue ate 5 redirecionamentos, mesmo para outro host, e as regras achadas valem
        para o host de origem. Status: 200 le as regras; 401/403, 5xx, falha de rede ou redirecionamentos demais =
        proibicao total; outro 4xx = sem restricao (as mesmas regras do coletor da CD07b, regra E7a)."""
        if hostname in self.robots_info:
            return self.robots_info[hostname]
        col = self.coletor(hostname)
        info = {"status": "", "cadeia": [], "final": "", "esquema": "", "conteudo_html": 0}
        r = None
        for esquema in esquemas:
            url = f"{esquema}://{hostname}/robots.txt"
            cadeia = []
            for _salto in range(M.MAX_REDIRECIONAMENTOS + 1):
                r, _linha = col._pedir_um(url, "robots", aceitar="text/plain,*/*;q=0.5")
                cadeia.append(f"{url} -> {r.status if r is not None else 'falha_rede'}")
                if r is None or not (300 <= r.status < 400) or not r.cab("Location"):
                    break
                url = M.canonizar(urllib.parse.urljoin(url, r.cab("Location")))
                if not url:
                    r = None
                    break
            else:
                r, cadeia = "redirecionamentos_demais", cadeia + ["redirecionamentos_demais"]
            info["cadeia"] += cadeia
            if r is not None:
                info["esquema"], info["final"] = esquema, url
                break
        rp = urllib.robotparser.RobotFileParser()
        if r is None or r == "redirecionamentos_demais":
            info["status"] = "falha_rede" if r is None else "redirecionamentos_demais"
            rp.parse(["User-agent: *", "Disallow: /"])
        elif r.status == 200:
            info["status"] = "200"
            info["conteudo_html"] = int(M._parece_html(r))
            rp.parse(r.corpo.decode("utf-8", errors="replace").splitlines())
        elif r.status in (401, 403):
            info["status"] = str(r.status)
            rp.parse(["User-agent: *", "Disallow: /"])
        elif 400 <= r.status < 500:
            info["status"] = f"{r.status}_sem_restricao"
            rp.parse(["User-agent: *", "Disallow:"])
        else:
            info["status"] = str(r.status)
            rp.parse(["User-agent: *", "Disallow: /"])
        col.robots = rp
        col.robots_status = info["status"]
        cd = rp.crawl_delay(self.ua)
        col.crawl_delay = float(cd) if cd is not None else None
        if col.crawl_delay and col.crawl_delay > col.intervalo:
            col.intervalo = float(col.crawl_delay)
        if self.ritmo is not None and col.crawl_delay and self.ritmo.intervalo < col.crawl_delay <= MAX_CRAWL_DELAY_S:
            self.ritmo.intervalo = float(col.crawl_delay)     # o Crawl-delay passa a valer para o grupo inteiro
        col.sitemaps_robots = list(rp.site_maps() or [])
        if col.timeouts_seguidos and info["status"] == "falha_rede":
            col._parar("robots.txt inacessivel (sem rede ou erro): tratado como proibicao total")
        info["crawl_delay"] = col.crawl_delay
        info["sitemaps"] = col.sitemaps_robots
        info["proibicao_total"] = int(not rp.can_fetch(self.ua, f"{info['esquema'] or 'https'}://{hostname}/"))
        self.robots_info[hostname] = info
        fim = urllib.parse.urlsplit(info["final"]) if info["final"] else None
        if fim is not None and info["status"] == "200" and fim.hostname and fim.hostname != hostname and \
                fim.path == "/robots.txt" and fim.hostname not in self.robots_info:
            c2 = self.coletor(fim.hostname)          # o mesmo arquivo e o robots.txt do host final: nao pede de novo
            c2.robots, c2.robots_status, c2.crawl_delay = rp, "200", col.crawl_delay
            c2.intervalo = max(c2.intervalo, col.crawl_delay or 0.0)
            c2.sitemaps_robots = list(col.sitemaps_robots)
            self.robots_info[fim.hostname] = dict(info, cadeia=[f"reaproveitado da cadeia de {hostname}"], final=info["final"],
                                                  esquema=fim.scheme,
                                                  proibicao_total=int(not rp.can_fetch(self.ua, f"{fim.scheme}://{fim.hostname}/")))
        return info

    def pedir(self, url: str, tipo: str, aceitar: str | None = None):
        """Pedido com robots.txt do host do URL (carregado antes, se preciso). Devolve (resposta, captura)."""
        h = urllib.parse.urlsplit(url).hostname or ""
        if not mesmo_grupo(h, self.host):
            return None, {"motivo": f"fora_do_grupo:{h}", "url": url}
        if self.n_pedidos >= MAX_PEDIDOS_HOST:
            return None, {"motivo": "max_pedidos_host", "url": url}
        info = self.robots(h, (urllib.parse.urlsplit(url).scheme,) if h != self.host else ("https", "http"))
        col = self.coletor(h)
        if col.crawl_delay and col.crawl_delay > MAX_CRAWL_DELAY_S:
            return None, {"motivo": "crawl_delay_alto", "url": url}
        if info["status"] in ("falha_rede", "redirecionamentos_demais"):
            return None, {"motivo": f"robots_{info['status']}", "url": url}
        return col.pedir(url, tipo, aceitar=aceitar or M.ACEITAR_PADRAO)

    def permitido(self, url: str) -> bool:
        h = urllib.parse.urlsplit(url).hostname or ""
        c = self.coletores.get(h)
        return bool(c and c.robots and c.robots.can_fetch(self.ua, url))


# ----------------------------------------------------------------- diagnostico de um host

def _json(r) -> Any:
    try:
        return json.loads(r.corpo.decode("utf-8-sig"))
    except Exception:
        return None


def _int_cab(r, nome: str) -> int | None:
    v = (r.cab(nome) or "").strip()
    return int(v) if v.isdigit() else None


def _novo_resultado(host: str) -> dict:
    return {"host": host, "grupo": grupo_de(host), "etapa": "completo", "dns": "", "host_usado": host, "base": "", "redireciona_para": "",
            "robots_status": "", "robots_cadeia": "", "crawl_delay": "", "sitemaps_declarados": 0, "home_status": "",
            "api_raiz": "", "api_status": "", "api_tags_fii": "", "api_categorias_fii": "", "api_contagem_termo_max": None,
            "api_tags_janela": None, "api_categorias_janela": None, "api_mais_antigo_janela": "",
            "api_mais_recente_janela": "", "sitemap_status": "", "sitemap_filhos_total": 0, "sitemap_filhos_posts": 0,
            "sitemap_filhos_lidos": 0, "sitemap_urls_lidas": 0, "sitemap_urls_fii": 0, "sitemap_urls_fii_nao_noticia": 0, "sitemap_urls_fii_largo": 0,
            "sitemap_fii_janela_ou_sem_data": 0,
            "sitemap_fii_com_data_pub": 0, "sitemap_fii_fora_janela": 0, "sitemap_exato": None, "sitemap_estimado": None,
            "sitemap_metodo": "", "sitemap_mais_antigo": "", "secao_url": "", "secao_origem": "", "secao_status": "",
            "secao_login": 0, "secao_itens": 0, "secao_paginas": None, "secao_estimativa": None, "secao_frac_externos": None,
            "n_titulos": 0, "n_titulos_fnet": 0, "titulos_origem": "", "noticias_lidas": 0, "noticias_paywall": 0,
            "noticias_com_data": 0, "permite_api": "", "permite_secao": "", "permite_noticias": "", "pedidos": 0,
            "parado": "", "observacao": "", "_termos": [], "_titulos": [], "_noticias": [], "_sitemaps": [],
            "_itens_api": [], "_itens_secao": [], "_itens_sitemap": [],
            "api_tipos": "", "api_amostra_resumo": "", "api_amostra_estimado": None, "api_amostra_mais_antigo": "",
            "api_tax_frac_noticia": None, "_itens_api_amostra": [], "_amostra_urls": [], "_sitemap_nao_noticia": [],
            "_sitemaps_declarados_urls": []}


def _adotar(s: SessaoHost, res: dict, prox: str) -> bool:
    """Redirecionamento para outro host: dentro do grupo, o host passa a ser o usado; fora, o host para."""
    h = urllib.parse.urlsplit(prox).hostname or ""
    if mesmo_grupo(h, s.host):
        res["host_usado"] = h
        res["base"] = f"{urllib.parse.urlsplit(prox).scheme}://{h}"
        return True
    res["redireciona_para"] = h
    res["observacao"] = (res["observacao"] + "; " if res["observacao"] else "") + f"redireciona para outro dominio ({h})"
    return False


def _pagina_inicial(s: SessaoHost, res: dict):
    url = res["base"] + "/"
    for _ in range(MAX_ADOCOES + 1):
        r, cap = s.pedir(url, "home")
        if r is None:
            res["home_status"] = (cap or {}).get("motivo", "") or "sem_resposta"
            return None, url
        motivo = (cap or {}).get("motivo", "")
        if 300 <= r.status < 400 and motivo.startswith("redirecionamento_externo:"):
            prox = motivo.split(":", 1)[1]
            if not _adotar(s, res, prox):
                res["home_status"] = f"{r.status}_outro_dominio"
                return None, url
            url = prox
            continue
        res["home_status"] = str(r.status)
        return r, url
    res["home_status"] = "redirecionamentos_demais"
    return None, url


def _buscar_termos(s: SessaoHost, res: dict, raiz: str) -> bool:
    """Busca tags e categorias de FII. Para no primeiro pedido que falha (evita a parada por 403 seguidos)."""
    res["api_raiz"] = raiz
    termos = []
    for tipo, busca in BUSCAS_TERMOS:
        url = montar_url_api(raiz, f"wp/v2/{tipo}", {"search": busca, "per_page": 100, "_fields": "id,count,slug,name,link"})
        r, cap = s.pedir(url, "api_termos", aceitar=M.ACEITAR_JSON)
        if r is None:
            res["api_status"] = (cap or {}).get("motivo", "") or "sem_resposta"
            break
        dados = _json(r)
        if r.status != 200:
            res["api_status"] = f"http_{r.status}"
            break
        if not isinstance(dados, list):
            res["api_status"] = "nao_json" if dados is None else "resposta_inesperada"
            break
        res["api_status"] = "ok"
        for d in dados:
            if not isinstance(d, dict):
                continue
            fii = termo_fii_taxonomia(str(d.get("name", "")), str(d.get("slug", "")))
            termos.append({"tipo": tipo, "busca": busca, "id": d.get("id"), "slug": d.get("slug", ""),
                           "nome": M.titulo_api(d.get("name", "")), "contagem": d.get("count"), "link": d.get("link", ""),
                           "fii": int(fii)})
    vistos = set()
    res["_termos"] = []
    for t in termos:
        k = (t["tipo"], t["id"])
        if k not in vistos:
            vistos.add(k)
            res["_termos"].append(t)
    return res["api_status"] == "ok"


def _ler_posts(s: SessaoHost, res: dict, raiz: str) -> None:
    fii = [t for t in res["_termos"] if t["fii"] and isinstance(t["contagem"], int) and t["contagem"] > 0]
    res["api_tags_fii"] = "|".join(f"{t['id']}:{t['slug']}:{t['contagem']}" for t in fii if t["tipo"] == "tags")
    res["api_categorias_fii"] = "|".join(f"{t['id']}:{t['slug']}:{t['contagem']}" for t in fii if t["tipo"] == "categories")
    res["api_contagem_termo_max"] = max((t["contagem"] for t in fii), default=None)
    melhor_lista, melhor_total = [], -1
    for tipo, chave in (("tags", "api_tags_janela"), ("categories", "api_categorias_janela")):
        ids = ",".join(str(t["id"]) for t in fii if t["tipo"] == tipo)
        if not ids:
            continue
        base = {tipo: ids, "after": API_DEPOIS, "before": API_ANTES, "orderby": "date", "_fields": CAMPOS_POSTS}
        r, cap = s.pedir(montar_url_api(raiz, "wp/v2/posts", dict(base, order="desc", per_page=N_TITULOS)), "api_posts",
                         aceitar=M.ACEITAR_JSON)
        dados = _json(r) if r is not None and r.status == 200 else None
        if not isinstance(dados, list):
            res["observacao"] += f"; posts por {tipo}: " + ((cap or {}).get("motivo", "") if r is None else f"http_{r.status}")
            continue
        total = _int_cab(r, "X-WP-Total")
        res[chave] = total if total is not None else len(dados)
        itens = []
        for p in dados:
            if not isinstance(p, dict):
                continue
            iso = M._gmt_para_utc(str(p.get("date_gmt") or "")) or M.para_utc(str(p.get("date") or ""))[0]
            itens.append({"url": M.canonizar(str(p.get("link") or "")), "titulo": M.titulo_api(p.get("title")),
                          "data_iso_utc": iso, "origem": f"api:{tipo}"})
        if itens:
            res["api_mais_recente_janela"] = max(res["api_mais_recente_janela"], max(i["data_iso_utc"] for i in itens))
        if (res[chave] or 0) > melhor_total:
            melhor_total, melhor_lista = res[chave] or 0, itens
            if itens:                                                                   # R6
                res["api_tax_frac_noticia"] = round(sum(parece_artigo(i["url"], res["grupo"]) for i in itens) / len(itens), 3)
        if res[chave]:
            r2, _ = s.pedir(montar_url_api(raiz, "wp/v2/posts", dict(base, order="asc", per_page=1)), "api_posts",
                            aceitar=M.ACEITAR_JSON)
            d2 = _json(r2) if r2 is not None and r2.status == 200 else None
            if isinstance(d2, list) and d2 and isinstance(d2[0], dict):
                p = d2[0]
                iso = M._gmt_para_utc(str(p.get("date_gmt") or "")) or M.para_utc(str(p.get("date") or ""))[0]
                if iso and (not res["api_mais_antigo_janela"] or iso < res["api_mais_antigo_janela"]):
                    res["api_mais_antigo_janela"] = iso
                melhor_lista_antigo = {"url": M.canonizar(str(p.get("link") or "")), "titulo": M.titulo_api(p.get("title")),
                                       "data_iso_utc": iso, "origem": f"api:{tipo}:mais_antigo"}
                res.setdefault("_api_antigos", []).append(melhor_lista_antigo)
    for i in melhor_lista:                                                              # R8
        _amostra(res, "api_tax", i, int(parece_artigo(i["url"], res["grupo"])))
    res["_itens_api"] = [i for i in melhor_lista if parece_artigo(i["url"], res["grupo"])]      # R6
    res["_api_antigos"] = [i for i in res.get("_api_antigos", []) if parece_artigo(i["url"], res["grupo"])]


def _amostra(res: dict, metodo: str, item: dict, conta: int, motivo: str = "") -> None:
    """R8 e R10: ate MAX_AMOSTRA_URLS enderecos contados e 10 nao contados por metodo, sorteados por reservatorio
    (algoritmo R de Vitter) com semente fixa por host: todo endereco visto tem a mesma chance de entrar."""
    if "_rng" not in res:
        res["_rng"] = random.Random(SEMENTE_AMOSTRA ^ int(hashlib.sha256(res["host"].encode()).hexdigest()[:8], 16))
        res["_reserva"], res["_vistos"] = {}, Counter()
    chave = (metodo, conta)
    cap = MAX_AMOSTRA_URLS if conta else 10
    res["_vistos"][chave] += 1
    linha = {"host": res["host"], "metodo": metodo, "conta": conta, "motivo": motivo or ("conta" if conta else "nao_conta"),
             "url": item.get("url", ""), "titulo": (item.get("titulo") or "")[:300], "data_iso_utc": item.get("data_iso_utc", "")}
    lista = res["_reserva"].setdefault(chave, [])
    if len(lista) < cap:
        lista.append(linha)
    else:
        j = res["_rng"].randrange(res["_vistos"][chave])
        if j < cap:
            lista[j] = linha
    res["_amostra_urls"] = [x for k in sorted(res["_reserva"], key=lambda k: (k[0], -k[1])) for x in res["_reserva"][k]]


def _item_post(p: dict, origem: str) -> dict:
    iso = M._gmt_para_utc(str(p.get("date_gmt") or "")) or M.para_utc(str(p.get("date") or ""))[0]
    return {"url": M.canonizar(str(p.get("link") or "")), "titulo": M.titulo_api(p.get("title")), "data_iso_utc": iso,
            "origem": origem}


def url_amostra(raiz: str, rota: str, pagina: int) -> str:
    return montar_url_api(raiz, rota, {"after": API_DEPOIS, "before": API_ANTES, "orderby": "date", "order": "desc",
                                       "per_page": POR_PAGINA_AMOSTRA, "_fields": CAMPOS_POSTS, "page": int(pagina)})


def _amostra_tipos(s: SessaoHost, res: dict, raiz: str, casador) -> None:
    """R6: para cada tipo de post publico (post e ate 3 personalizados), total na janela (X-WP-Total) e amostra de 3
    paginas de 100 (primeira, do meio e ultima, ou seja, mais recentes, do meio da janela e mais antigos). Item de FII
    = ticker do U0 ou termo de FII no titulo ou no endereco (regra da fase 1), com endereco de noticia (R1).
    Estimativa = total x fracao da amostra; a soma dos tipos vai ao C7 como estimativa (precisa de 200)."""
    tipos = [("post", "wp/v2", "posts")]
    r, cap = s.pedir(montar_url_api(raiz, "wp/v2/types"), "api_tipos", aceitar=M.ACEITAR_JSON)
    d = _json(r) if r is not None and r.status == 200 else None
    if isinstance(d, dict):
        outros = []
        for slug, t in sorted(d.items()):
            if slug in TIPOS_EXCLUIDOS or slug.startswith(("web-story", "web_story", "amp_")) or not isinstance(t, dict) \
                    or not t.get("rest_base"):
                continue
            item = (slug, str(t.get("rest_namespace") or "wp/v2"), str(t["rest_base"]))
            (tipos if RE_TIPO_NOTICIA.search(slug + " " + item[2]) else outros).append(item)   # R12: noticia primeiro
        tipos += outros
        res["api_tipos"] = "|".join(x[0] for x in tipos)
    else:
        res["api_tipos"] = "post (types: " + ((cap or {}).get("motivo", "") if r is None else f"http_{r.status}") + ")"
    resumo, soma, algum = [], 0, False
    for slug, ns, base in tipos[:MAX_TIPOS_POST]:
        rota = f"{ns.strip('/')}/{base.strip('/')}"
        r, cap = s.pedir(url_amostra(raiz, rota, 1), "api_amostra", aceitar=M.ACEITAR_JSON)
        d = _json(r) if r is not None and r.status == 200 else None
        if not isinstance(d, list):
            resumo.append(f"{slug}: " + ((cap or {}).get("motivo", "") if r is None else f"http_{r.status}"))
            continue
        total, paginas = _int_cab(r, "X-WP-Total"), _int_cab(r, "X-WP-TotalPages")
        itens = [_item_post(p, f"api_amostra:{slug}") for p in d if isinstance(p, dict)]
        if total is None:
            total, paginas = len(itens), 1
        e_fii = lambda i: bool(M.termo_fii(i["titulo"]) or casador.tickers(i["titulo"]) or M.relevante_url(i["url"], casador))
        if (paginas or 1) > 1 and any(e_fii(i) for i in itens):
            for pg in sorted({max(2, (paginas + 1) // 2), paginas}):
                r2, _ = s.pedir(url_amostra(raiz, rota, pg), "api_amostra", aceitar=M.ACEITAR_JSON)
                d2 = _json(r2) if r2 is not None and r2.status == 200 else None
                if isinstance(d2, list):
                    itens += [_item_post(p, f"api_amostra:{slug}") for p in d2 if isinstance(p, dict)]
        conta = [i for i in itens if e_fii(i) and parece_artigo(i["url"], res["grupo"])]
        nao = [i for i in itens if e_fii(i) and not parece_artigo(i["url"], res["grupo"])]
        est = round(total * len(conta) / len(itens)) if itens else 0
        soma, algum = soma + est, True
        resumo.append(f"{slug}: {total} na janela; amostra {len(itens)}; FII com cara de noticia {len(conta)}; "
                      f"FII que nao e noticia {len(nao)}; estimativa {est}")
        res["_itens_api_amostra"] += conta
        for i in conta:
            _amostra(res, f"api_amostra:{slug}", i, 1)
        for i in nao:
            _amostra(res, f"api_amostra:{slug}", i, 0)
        datas = [i["data_iso_utc"] for i in conta if i["data_iso_utc"]]
        if datas and (not res["api_amostra_mais_antigo"] or min(datas) < res["api_amostra_mais_antigo"]):
            res["api_amostra_mais_antigo"] = min(datas)
    res["api_amostra_resumo"] = "; ".join(resumo)
    if algum:
        res["api_amostra_estimado"] = soma


def _ler_sitemaps(s: SessaoHost, res: dict, casador, contar: bool) -> None:
    col = s.coletor(res["host_usado"])
    declarados = list(dict.fromkeys(col.sitemaps_robots))[:MAX_SITEMAPS_DECLARADOS]
    origem = "robots"
    if not declarados:
        declarados, origem = [res["base"] + "/sitemap.xml"], "padrao"
    res["sitemaps_declarados"] = len(col.sitemaps_robots)
    res["_sitemaps_declarados_urls"] = list(declarados) if origem == "robots" else []
    filhos: list[str] = []
    estados = []
    for u in declarados:
        r, cap = s.pedir(u, "sitemap")
        linha = {"host": res["host"], "url": u, "origem": origem, "nivel": "indice", "status": "", "tipo": "", "n_entradas": 0,
                 "n_fii": 0}
        if r is None or r.status != 200:
            linha["status"] = (cap or {}).get("motivo", "") if r is None else f"http_{r.status}"
        elif M._parece_html(r):
            linha["status"] = "nao_xml"
        else:
            try:
                tipo, regs = M.analisar_sitemap(r.corpo)
            except Exception as e:
                linha["status"] = f"xml_invalido:{type(e).__name__}"
            else:
                linha.update(status="200", tipo=tipo, n_entradas=len(regs))
                if tipo == "sitemapindex":
                    filhos += [x["loc"] for x in regs if x["loc"] not in filhos]
                elif tipo == "urlset" and contar:
                    linha["n_fii"] = _contar_urlset(res, regs, casador, u)
        estados.append(linha["status"])
        res["_sitemaps"].append(linha)
    res["sitemap_status"] = "|".join(estados)
    res["sitemap_filhos_total"] = len(filhos)
    direto = res["sitemap_fii_janela_ou_sem_data"]          # urlsets declarados direto (sem indice)
    if not contar or not filhos:
        if contar and any(x["tipo"] == "urlset" and x["status"] == "200" for x in res["_sitemaps"]):
            res["sitemap_exato"] = res["sitemap_fii_janela_ou_sem_data"]
            res["sitemap_metodo"] = "exato_urlset"
        return
    fii, amostra, posts = escolher_filhos_r4(filhos)
    res["sitemap_filhos_posts"] = len(posts)
    soma_fii_nomeados, soma_amostra, lidos_amostra = 0, 0, 0
    for u, papel in [(x, "filho_fii") for x in fii] + [(x, "filho_amostra") for x in amostra]:
        r, cap = s.pedir(M.canonizar(u), "sitemap")
        linha = {"host": res["host"], "url": u, "origem": papel, "nivel": "filho", "status": "", "tipo": "", "n_entradas": 0,
                 "n_fii": 0}
        if r is None or r.status != 200:
            linha["status"] = (cap or {}).get("motivo", "") if r is None else f"http_{r.status}"
            res["_sitemaps"].append(linha)
            if s.parado():
                break
            continue
        try:
            tipo, regs = M.analisar_sitemap(r.corpo) if not M._parece_html(r) else ("html", [])
        except Exception as e:
            linha["status"] = f"xml_invalido:{type(e).__name__}"
            res["_sitemaps"].append(linha)
            continue
        linha.update(status="200", tipo=tipo, n_entradas=len(regs))
        res["sitemap_filhos_lidos"] += 1
        if tipo == "urlset":
            n = _contar_urlset(res, regs, casador, u)
            linha["n_fii"] = n
            if papel == "filho_fii":
                soma_fii_nomeados += n
            else:
                soma_amostra += n
                lidos_amostra += 1
        res["_sitemaps"].append(linha)
    if amostra and lidos_amostra == len(posts):
        res["sitemap_exato"], res["sitemap_metodo"] = direto + soma_fii_nomeados + soma_amostra, "exato_filhos"
    elif lidos_amostra:
        res["sitemap_exato"] = (direto + soma_fii_nomeados) if (fii or direto) else None
        res["sitemap_estimado"] = round(direto + soma_fii_nomeados + soma_amostra / lidos_amostra * len(posts))
        res["sitemap_metodo"] = f"amostra_{lidos_amostra}_de_{len(posts)}"
    elif fii or direto:
        res["sitemap_exato"], res["sitemap_metodo"] = direto + soma_fii_nomeados, "so_filhos_fii"
    elif amostra:
        res["sitemap_metodo"] = "filhos_sem_urlset"


def sinal_editorial(url: str, nome_sitemap: str = "") -> bool:
    """R9: trecho editorial no caminho, data (ano/mes) no caminho, ou arquivo do sitemap de noticias ou posts."""
    caminho = (urllib.parse.urlsplit(url).path or "/").lower()
    arquivo = (nome_sitemap or "").rsplit("/", 1)[-1]
    return bool(RE_EDITORIAL_ITEM.search(caminho) or RE_DATA_CAMINHO.search(caminho) or RE_SITEMAP_NOTICIA.search(arquivo))


def _contar_urlset(res: dict, regs: list[dict], casador, nome_sitemap: str = "") -> int:
    """Conta URLs de FII (ticker do U0 ou termo de FII no caminho) com cara de noticia (R1: nome da pagina com pelo
    menos 3 hifens, sem tag, categoria, autor ou paginacao, como o padrao de artigo da fase 1) e com sinal editorial
    (R9), na janela ou sem data de publicacao. lastmod nao e data de publicacao."""
    n = 0
    for reg in regs:
        res["sitemap_urls_lidas"] += 1
        it = M._item_sitemap(reg)
        if not it["url"] or not M.relevante_url(it["url"], casador):
            continue
        if not parece_artigo(it["url"], res["grupo"]):     # R1: pagina de dados por ticker, tag ou categoria
            res["sitemap_urls_fii_nao_noticia"] += 1
            _amostra(res, "sitemap", it, 0, "nao_noticia")
            continue
        res["sitemap_urls_fii_largo"] += 1
        if not sinal_editorial(it["url"], nome_sitemap):  # R9: sem trecho editorial, data ou sitemap de noticias
            _amostra(res, "sitemap", it, 0, "sem_sinal_editorial")
            continue
        res["sitemap_urls_fii"] += 1
        pub = it["data_origem"] in ("sitemap_news", "url")
        pos = na_janela_iso(it["data_iso_utc"]) if pub else "sem_data"
        if pub:
            res["sitemap_fii_com_data_pub"] += 1
        if pos == "dentro" and (not res["sitemap_mais_antigo"] or it["data_iso_utc"] < res["sitemap_mais_antigo"]):
            res["sitemap_mais_antigo"] = it["data_iso_utc"]
        if pos in ("dentro", "sem_data"):
            n += 1
            _amostra(res, "sitemap", {"url": it["url"], "titulo": it.get("titulo", ""),
                                      "data_iso_utc": it["data_iso_utc"] if pub else ""}, 1)
            if len(res["_itens_sitemap"]) < 200:
                res["_itens_sitemap"].append({"url": it["url"], "titulo": it.get("titulo", ""),
                                              "data_iso_utc": it["data_iso_utc"] if pub else "", "origem": "sitemap"})
        else:
            res["sitemap_fii_fora_janela"] += 1
    res["sitemap_fii_janela_ou_sem_data"] += n
    return n


def _candidatos_secao(res: dict, home_sopa, home_url: str) -> list[tuple[str, str]]:
    cands = []
    for t in sorted([t for t in res["_termos"] if t["fii"] and t["link"]], key=lambda t: -(t["contagem"] or 0)):
        u = M.canonizar(t["link"])
        if u and mesmo_grupo(urllib.parse.urlsplit(u).hostname or "", res["host"]):
            cands.append((u, f"api:{t['tipo']}:{t['slug']}"))
    if home_sopa is not None:
        da_home = []
        for u, _txt in links_da_pagina(home_sopa, home_url):
            p = urllib.parse.urlsplit(u)
            if mesmo_grupo(p.hostname or "", res["host"]) and M.RE_FII_URL.search(p.path.lower()) and \
                    M.slug_de(u).count("-") < MIN_HIFENS_ARTIGO:
                editorial = 0 if RE_EDITORIAL.search(p.path.lower()) else 1          # R2
                da_home.append((editorial, len([x for x in p.path.split("/") if x]), len(p.path), u))
        for ed, _n, _l, u in sorted(set(da_home)):
            cands.append((u, "home_editorial" if ed == 0 else "home"))
    return list(dict.fromkeys(cands))


def _ler_secao(s: SessaoHost, res: dict, cands: list[tuple[str, str]]):
    for u, origem in cands[:2]:
        r, cap = s.pedir(u, "secao")
        res["secao_url"], res["secao_origem"] = u, origem
        if r is None:
            res["secao_status"] = (cap or {}).get("motivo", "") or "sem_resposta"
            continue
        motivo = (cap or {}).get("motivo", "")
        destino = motivo.split(":", 1)[1] if motivo.startswith("redirecionamento_externo:") else r.cab("Location")
        if 300 <= r.status < 400:
            res["secao_status"] = f"{r.status}"
            res["secao_login"] = int(bool(RE_LOGIN.search(destino or "")))
            continue
        res["secao_status"] = str(r.status)
        if r.status == 200 and M._parece_html(r):
            a = analisar_secao(r.corpo, u, res["grupo"])
            res.update(secao_itens=a["n_itens"], secao_paginas=a["max_pagina"], secao_estimativa=a["estimativa"],
                       secao_frac_externos=a["frac_externos"])
            res["_itens_secao"] = [dict(i, data_iso_utc="", origem="secao") for i in a["itens"]]
            return r
    return None


def _titulos(res: dict) -> None:
    fonte, origem = [], ""
    if res["_itens_api"]:
        fonte, origem = res["_itens_api"], "api"
    elif res["_itens_api_amostra"]:                                                    # R6
        fonte, origem = res["_itens_api_amostra"], "api_amostra"
    elif res["_itens_secao"]:
        fonte = [i for i in res["_itens_secao"] if len(i["titulo"].split()) >= 3]
        origem = "secao"
    elif res["_itens_sitemap"]:
        fonte = [i for i in res["_itens_sitemap"] if i["titulo"]] or res["_itens_sitemap"]
        origem = "sitemap"
    tit = []
    for i in fonte[:N_TITULOS]:
        tit.append({"host": res["host"], "origem": origem, "url": i["url"], "titulo": i["titulo"],
                    "data_iso_utc": i.get("data_iso_utc", ""), "fnet": int(titulo_fnet(i["titulo"], i["url"]))})
    res["_titulos"], res["titulos_origem"] = tit, origem
    res["n_titulos"] = len(tit)
    res["n_titulos_fnet"] = sum(t["fnet"] for t in tit)


def _escolher_noticias(res: dict) -> list[dict]:
    base = res["_itens_api"] or res["_itens_api_amostra"] or res["_itens_secao"] or \
        sorted([i for i in res["_itens_sitemap"]], key=lambda i: i["data_iso_utc"] or "9999", reverse=True)
    base = [i for i in base if i["url"] and parece_artigo(i["url"], res["grupo"])]          # R6
    if not base:
        return []
    esc = [base[0], base[len(base) // 2]]
    antigos = [i for i in res.get("_api_antigos", []) if i["url"]]
    if not antigos and res["_itens_api_amostra"]:
        antigos = [min(res["_itens_api_amostra"], key=lambda i: i["data_iso_utc"] or "9999")]
    esc.append(min(antigos, key=lambda i: i["data_iso_utc"] or "9999") if antigos else base[-1])
    return list({i["url"]: i for i in esc}.values())[:N_NOTICIAS]


def _ler_noticias(s: SessaoHost, res: dict) -> None:
    for it in _escolher_noticias(res):
        r, cap = s.pedir(it["url"], "noticia")
        linha = {"host": res["host"], "url": it["url"], "origem_item": it.get("origem", ""), "status": "", "url_final": "",
                 "bytes": 0, "titulo_pagina": "", "data_bruta": "", "origem_data": "", "data_iso_utc": "",
                 "na_janela": "", "ld_isAccessibleForFree": "", "sinais_paywall": "", "chars_paragrafos": 0,
                 "paywall_provavel": 0, "login": 0}
        if r is None:
            linha["status"] = (cap or {}).get("motivo", "") or "sem_resposta"
        else:
            linha.update(status=str(r.status), url_final=(cap or {}).get("url", ""), bytes=len(r.corpo))
            motivo = (cap or {}).get("motivo", "")
            if 300 <= r.status < 400:
                destino = motivo.split(":", 1)[1] if motivo.startswith("redirecionamento_externo:") else r.cab("Location")
                linha["login"] = int(bool(RE_LOGIN.search(destino or "")))
                linha["url_final"] = destino or ""
            elif r.status == 200 and M._parece_html(r):
                linha.update(analisar_noticia(r.corpo))
                linha["na_janela"] = na_janela_iso(linha["data_iso_utc"])
                res["noticias_lidas"] += 1
                res["noticias_com_data"] += int(bool(linha["data_iso_utc"]))
                res["noticias_paywall"] += int(linha["paywall_provavel"])
        res["_noticias"].append(linha)


def diagnosticar_host(s: SessaoHost, casador) -> dict:
    res = _novo_resultado(s.host)
    t0 = time.monotonic()
    try:
        res["dns"] = checar_dns(s.host)                                                  # F2
        info = s.robots(s.host)
        res.update(robots_status=info["status"], robots_cadeia=" | ".join(info["cadeia"]), crawl_delay=info["crawl_delay"] or "")
        res["base"] = f"{info['esquema'] or 'https'}://{s.host}"
        if info["conteudo_html"]:
            res["observacao"] += "; robots.txt devolveu HTML (lido como arquivo sem regras)"
        if info["status"] in ("falha_rede", "redirecionamentos_demais") or info["proibicao_total"]:
            res["etapa"] = "robots"
            res["observacao"] = "robots.txt: proibicao total para o coletor" if info["proibicao_total"] and \
                info["status"] not in ("falha_rede", "redirecionamentos_demais") else \
                ("host inacessivel (robots.txt: falha de rede em https e http)" if info["status"] == "falha_rede"
                 else f"robots.txt: {info['status']}")
            return res
        if info["crawl_delay"] and info["crawl_delay"] > MAX_CRAWL_DELAY_S:
            res["etapa"] = "robots"
            res["observacao"] = f"Crawl-delay de {info['crawl_delay']:.0f} s, acima de {MAX_CRAWL_DELAY_S:.0f} s: so o robots.txt"
            return res
        home, home_url = _pagina_inicial(s, res)
        if res["redireciona_para"]:
            res["etapa"] = "redireciona"
            return res
        if res["host_usado"] != s.host:
            i2 = s.robots(res["host_usado"])
            res["robots_status"] += f" | {res['host_usado']}: {i2['status']}"
            if i2["proibicao_total"]:
                res["etapa"] = "robots"
                res["observacao"] = f"robots.txt de {res['host_usado']}: proibicao total para o coletor"
                return res
        res["sitemaps_declarados"] = len(s.coletor(res["host_usado"]).sitemaps_robots)
        home_sopa = sopa_de(home.corpo) if home is not None and home.status == 200 and M._parece_html(home) else None
        raiz = api_no_html(home) if home is not None and home.status == 200 else ""
        raiz = M.canonizar(urllib.parse.urljoin(home_url, raiz)) if raiz else res["base"] + "/wp-json/"
        if not mesmo_grupo(urllib.parse.urlsplit(raiz).hostname or "", s.host):
            raiz = res["base"] + "/wp-json/"
        api_ok = _buscar_termos(s, res, raiz)
        cands = _candidatos_secao(res, home_sopa, home_url)
        secao = None
        if not any(t["fii"] for t in res["_termos"]) and cands:
            secao = _ler_secao(s, res, cands)
            raiz2 = api_no_html(secao) if secao is not None else ""
            raiz2 = M.canonizar(urllib.parse.urljoin(res["secao_url"], raiz2)) if raiz2 else ""
            if raiz2 and raiz2 != raiz and mesmo_grupo(urllib.parse.urlsplit(raiz2).hostname or "", s.host):
                antes = (res["_termos"], res["api_raiz"], res["api_status"])
                if _buscar_termos(s, res, raiz2):
                    api_ok = True
                    res["observacao"] += f"; API da secao ({raiz2})"
                else:
                    res["observacao"] += f"; API da secao ({raiz2}): {res['api_status']}"
                    res["_termos"], res["api_raiz"], res["api_status"] = antes
        if any(t["fii"] for t in res["_termos"]):
            _ler_posts(s, res, res["api_raiz"])
        if res["api_status"] == "ok":
            _amostra_tipos(s, res, res["api_raiz"], casador)                            # R6
        tem_api_fii = res["api_tags_janela"] is not None or res["api_categorias_janela"] is not None or \
            res["api_amostra_estimado"] is not None
        _ler_sitemaps(s, res, casador, contar=not tem_api_fii)
        if secao is None and not res["secao_status"]:
            cands = _candidatos_secao(res, home_sopa, home_url)
            if cands:
                _ler_secao(s, res, cands)
            else:
                res["secao_status"] = "sem_secao_encontrada"
        _titulos(res)
        _ler_noticias(s, res)
        for i in res["_itens_secao"]:
            _amostra(res, "secao", i, 1)
        if not api_ok and res["api_status"] == "":
            res["api_status"] = "nao_consultada"
    except Exception as e:  # um host com erro inesperado nao derruba o diagnostico inteiro
        res["etapa"] = "erro_interno"
        res["observacao"] += f"; ERRO_INTERNO {type(e).__name__}: {str(e)[:200]}"
    finally:
        res["pedidos"] = s.n_pedidos
        res["parado"] = s.parado()
        res["segundos"] = round(time.monotonic() - t0, 1)
        res["observacao"] = res["observacao"].strip("; ")
        _permissoes(s, res)
    return res


def _permissoes(s: SessaoHost, res: dict) -> None:
    def ok(urls: list[str]) -> str:
        urls = [u for u in urls if u]
        if not urls:
            return ""
        return "sim" if all(s.permitido(u) for u in urls) else ("nao" if not any(s.permitido(u) for u in urls) else "parcial")
    if res["api_raiz"]:
        res["permite_api"] = ok([montar_url_api(res["api_raiz"], "wp/v2/posts", {"per_page": 1})])
    res["permite_secao"] = ok([res["secao_url"]])
    res["permite_noticias"] = ok([n["url"] for n in res["_noticias"]])


# ----------------------------------------------------------------- decisao provisoria (regras fixadas antes de rodar)

def avaliar(res: dict) -> dict:
    out = {}
    # C5
    if res["robots_status"].split(" |")[0] == "falha_rede":
        out["C5"] = "host_inexistente" if res.get("dns", "").startswith("falha") else "host_inacessivel"   # R3 e F2
    elif res["robots_status"].split(" |")[0] == "redirecionamentos_demais":
        out["C5"] = "indeterminado"
    elif "proibicao total" in res["observacao"] or res["robots_status"].split(" |")[0] in ("401", "403"):
        out["C5"] = "nao"
    elif "crawl_delay_alto" in res["observacao"] or "Crawl-delay de" in res["observacao"]:
        out["C5"] = "indeterminado"
    else:
        precisos = [x for x in (res["permite_secao"], res["permite_noticias"]) if x]
        if res["permite_api"] and not res["secao_url"]:
            precisos.append(res["permite_api"])
        out["C5"] = "sim" if precisos and all(x == "sim" for x in precisos) else \
            ("nao" if precisos and all(x == "nao" for x in precisos) else ("parcial" if precisos else "indeterminado"))
    if res["etapa"] in ("robots", "erro_interno"):
        out.update({c: "nao_verificado" for c in ("C2", "C3", "C6", "C7", "C8")}, n_c7="", origem_c7=f"parou_em_{res['etapa']}")
        return out
    if res["redireciona_para"]:
        out.update(C2="indeterminado", C3="indeterminado", C5=out["C5"], C6="indeterminado", C7="indeterminado",
                   C8="indeterminado", n_c7="", origem_c7="redireciona_para_outro_dominio")
        return out
    # C2
    if res["secao_login"] or res["secao_status"] in ("401", "403"):
        out["C2"] = "nao"
    elif res["home_status"] in ("401", "403") and not res["secao_itens"] and not res["_itens_api"]:
        out["C2"] = "nao_acesso_recusado"
    elif res["secao_status"] == "200" and res["secao_itens"] >= MIN_LINKS_SECAO:
        out["C2"] = "sim"
    elif res["secao_status"] in ("200", "404", "410") or res["secao_status"].startswith("3"):
        out["C2"] = "nao" if (res["secao_status"] != "200" and not res["_itens_api"]) else "indeterminado"
    else:
        out["C2"] = "indeterminado"
    if out["C2"] == "sim" and res["noticias_lidas"] and res["noticias_paywall"] == res["noticias_lidas"]:
        out["C2"] = "sim_paywall_nas_noticias"
    abertas = [n for n in res["_noticias"] if n["status"] == "200" and int(n.get("bytes") or 0) > 0 and not n["login"]]
    livres = [n for n in abertas if not n["paywall_provavel"]]
    itens_fii = (res["api_amostra_estimado"] or 0) > 0 or res["sitemap_urls_fii"] > 0 or \
        (bool(res["_itens_api"]) and (res["api_tax_frac_noticia"] or 0) >= FRAC_NOTICIA_EXATA)
    if out["C2"] not in ("sim", "sim_paywall_nas_noticias", "nao", "nao_acesso_recusado") and itens_fii:   # R11
        if len(livres) >= 2:
            out["C2"] = "sim_por_noticias"
        elif len(abertas) >= 2:
            out["C2"] = "nao_paywall_nas_noticias"
    # C3 (A3: mais da metade de 20 titulos)
    if res["n_titulos"] == 0:
        out["C3"] = "indeterminado"
    elif res["n_titulos_fnet"] * 2 > max(res["n_titulos"], 1):
        out["C3"] = "provavel_republicacao"
    elif (res["secao_frac_externos"] or 0) > 0.5:
        out["C3"] = "provavel_agregador"
    else:
        out["C3"] = "nao_republicacao" + ("" if res["n_titulos"] >= N_TITULOS else "_menos_de_20_titulos")
    # C6
    meio = "api_wp" if (res["api_tags_janela"] is not None or res["api_categorias_janela"] is not None or
                        res["api_amostra_estimado"] is not None) else \
        ("sitemap" if res["sitemap_urls_fii"] else ("listagem" if (res["secao_paginas"] or res["secao_itens"]) else ""))
    data = "api_wp" if meio == "api_wp" else \
        ("sitemap" if res["sitemap_urls_fii"] and res["sitemap_fii_com_data_pub"] * 2 >= res["sitemap_urls_fii"] else
         ("pagina" if res["noticias_com_data"] >= 2 else ""))
    out["C6"] = "sim" if (meio and data) else ("nao" if not (meio or data) else "indeterminado")
    out["C6_meio"], out["C6_data"] = meio, data
    # C7 (A2b)
    api_vals = [v for v in (res["api_tags_janela"], res["api_categorias_janela"]) if v is not None]
    frac = res["api_tax_frac_noticia"]
    tax_exata = frac is None or frac >= FRAC_NOTICIA_EXATA                               # R6
    exatos, estimados = [], []
    if api_vals and tax_exata:
        exatos.append(("api_wp", max(api_vals)))
    elif api_vals:
        estimados.append(("api_wp_tax_ajustado", round(max(api_vals) * frac)))
        api_vals = [round(v * frac) for v in api_vals]
    if res["api_amostra_estimado"] is not None:
        estimados.append(("api_amostra", res["api_amostra_estimado"]))
    if res["sitemap_exato"] is not None:
        exatos.append(("sitemap_" + res["sitemap_metodo"], res["sitemap_exato"]))
    if res["sitemap_estimado"] is not None:
        estimados.append(("sitemap_" + res["sitemap_metodo"], res["sitemap_estimado"]))
    if res["secao_estimativa"] and res["secao_paginas"]:
        estimados.append(("listagem_paginas", res["secao_estimativa"]))
    sim_ex = [x for x in exatos if x[1] >= MIN_ITENS_C7]
    sim_es = [x for x in estimados if x[1] >= MIN_ESTIMATIVA_C7]
    duvida = (len(api_vals) == 2 and max(api_vals) < MIN_ITENS_C7 <= sum(api_vals)) or \
        ((res["api_contagem_termo_max"] or 0) >= MIN_ITENS_C7 and (max(api_vals) if api_vals else 0) < MIN_ITENS_C7) or \
        any(MIN_ITENS_C7 <= x[1] < MIN_ESTIMATIVA_C7 for x in estimados)
    if sim_ex:
        out["C7"], (out["origem_c7"], out["n_c7"]) = "sim", max(sim_ex, key=lambda x: x[1])
    elif sim_es:
        out["C7"], (out["origem_c7"], out["n_c7"]) = "sim", max(sim_es, key=lambda x: x[1])
        out["origem_c7"] = "estimativa_" + out["origem_c7"]
    elif duvida:
        todos = exatos + estimados
        out["C7"], (out["origem_c7"], out["n_c7"]) = "indeterminado", max(todos, key=lambda x: x[1]) if todos else ("termo", "")
    elif exatos or estimados:
        out["C7"], (out["origem_c7"], out["n_c7"]) = "nao", max(exatos + estimados, key=lambda x: x[1])
    else:
        out["C7"], out["origem_c7"], out["n_c7"] = "indeterminado", "sem_contagem", ""
    # C8
    antigo_tax = res["api_mais_antigo_janela"] if (res["_api_antigos"] if "_api_antigos" in res else []) else ""
    datas_dentro = [d for d in (antigo_tax, res["api_amostra_mais_antigo"], res["sitemap_mais_antigo"]) if d] + \
        [n["data_iso_utc"] for n in res["_noticias"] if n.get("na_janela") == "dentro"]
    if datas_dentro or (tax_exata and (max(api_vals) if api_vals else 0) > 0):
        out["C8"] = "sim"
    elif res["sitemap_urls_fii"] and res["sitemap_fii_fora_janela"] == res["sitemap_urls_fii"]:
        out["C8"] = "nao"
    else:
        out["C8"] = "indeterminado"
    out["mais_antigo_janela"] = min(datas_dentro) if datas_dentro else ""
    return out


# ----------------------------------------------------------------- dominios antigos

def sondar_antigos(antigos: list[dict], ua: str, abrir: Callable, dormir: Callable, relogio: Callable, warc=None,
                   raiz: Path | None = None) -> tuple[list[dict], list[dict]]:
    """Para cada URL de evidencia da triagem: status, Location e, se o destino for outro host, o destino (com o
    robots.txt do destino), ate 5 saltos."""
    linhas, capturas = [], []
    for a in antigos:
        ritmo = Ritmo(INTERVALO_S, dormir, relogio)
        sess = SessaoHost(a["host"], ua, ritmo.envolver(abrir_ascii(abrir)), dormir, relogio, warc, raiz, ritmo)   # F1
        for k in ("evidencia_1", "evidencia_2"):
            url = M.canonizar(a.get(k, ""))
            if not url:
                continue
            linha = {"host": a["host"], "evidencia": k, "url": url, "cadeia": "", "status_final": "", "url_final": "",
                     "host_final": "", "historico_no_dominio_atual": ""}
            cadeia = []
            atual = url
            for _ in range(M.MAX_REDIRECIONAMENTOS + 1):
                h = urllib.parse.urlsplit(atual).hostname or ""
                info = sess.robots(h, (urllib.parse.urlsplit(atual).scheme, ))
                if info["status"] == "falha_rede":                                   # R3
                    cadeia.append(f"{atual} -> host_inacessivel (robots.txt: falha de rede)")
                    linha["status_final"] = "host_inacessivel"
                    break
                if info["status"] == "redirecionamentos_demais" or not sess.permitido(atual):
                    cadeia.append(f"{atual} -> bloqueado_robots ({info['status']})")
                    linha["status_final"] = "bloqueado_robots"
                    break
                r, _ = sess.coletor(h)._pedir_um(atual, "antigo")
                if r is None:
                    cadeia.append(f"{atual} -> falha_rede")
                    linha["status_final"] = "falha_rede"
                    break
                cadeia.append(f"{atual} -> {r.status}")
                if 300 <= r.status < 400 and r.cab("Location"):
                    atual = M.canonizar(urllib.parse.urljoin(atual, r.cab("Location")))
                    if not atual:
                        break
                    continue
                linha["status_final"] = str(r.status)
                break
            linha["cadeia"] = " | ".join(cadeia)
            linha["url_final"] = atual
            linha["host_final"] = urllib.parse.urlsplit(atual).hostname or ""
            outro = linha["host_final"] and not mesmo_grupo(linha["host_final"], a["host"])
            mesmo_artigo = bool(M.slug_de(url)) and M.slug_de(atual) == M.slug_de(url)                    # R5
            if outro and linha["status_final"] == "200":
                linha["historico_no_dominio_atual"] = "sim" if mesmo_artigo else "nao_redireciona_para_outra_pagina"
            elif linha["status_final"] in ("404", "410") or (not outro and linha["status_final"] == "200"):
                linha["historico_no_dominio_atual"] = "nao"
            else:
                linha["historico_no_dominio_atual"] = "indeterminado"
            linhas.append(linha)
        capturas += sess.capturas()
    return linhas, capturas


# ----------------------------------------------------------------- execucao

CAMPOS_HOSTS = ["host", "grupo", "etapa", "dns", "host_usado", "redireciona_para", "robots_status", "crawl_delay", "sitemaps_declarados",
                "home_status", "api_raiz", "api_status", "api_tags_fii", "api_categorias_fii", "api_contagem_termo_max",
                "api_tags_janela", "api_categorias_janela", "api_mais_antigo_janela", "api_mais_recente_janela",
                "sitemap_status", "sitemap_filhos_total", "sitemap_filhos_posts", "sitemap_filhos_lidos", "sitemap_urls_lidas",
                "sitemap_urls_fii", "sitemap_urls_fii_largo", "sitemap_urls_fii_nao_noticia", "sitemap_fii_janela_ou_sem_data", "sitemap_fii_com_data_pub",
                "sitemap_fii_fora_janela",
                "sitemap_exato", "sitemap_estimado", "sitemap_metodo", "sitemap_mais_antigo", "secao_url", "secao_origem",
                "secao_status", "secao_login", "secao_itens", "secao_paginas", "secao_estimativa", "secao_frac_externos",
                "api_tipos", "api_amostra_resumo", "api_amostra_estimado", "api_amostra_mais_antigo", "api_tax_frac_noticia",
                "n_titulos", "n_titulos_fnet", "titulos_origem", "noticias_lidas", "noticias_paywall", "noticias_com_data",
                "permite_api", "permite_secao", "permite_noticias", "C2", "C3", "C5", "C6", "C6_meio", "C6_data", "C7",
                "n_c7", "origem_c7", "C8", "mais_antigo_janela", "pedidos", "segundos", "parado", "observacao", "robots_cadeia"]
CAMPOS_TERMOS = ["host", "tipo", "busca", "id", "slug", "nome", "contagem", "link", "fii"]
CAMPOS_TITULOS = ["host", "origem", "url", "titulo", "data_iso_utc", "fnet"]
CAMPOS_NOTICIAS = ["host", "url", "origem_item", "status", "url_final", "bytes", "titulo_pagina", "data_bruta", "origem_data",
                   "data_iso_utc", "na_janela", "ld_isAccessibleForFree", "sinais_paywall", "chars_paragrafos",
                   "paywall_provavel", "login"]
CAMPOS_SITEMAPS = ["host", "url", "origem", "nivel", "status", "tipo", "n_entradas", "n_fii"]
CAMPOS_AMOSTRA = ["host", "metodo", "conta", "motivo", "url", "titulo", "data_iso_utc"]
CAMPOS_ANTIGOS = ["host", "evidencia", "url", "cadeia", "status_final", "url_final", "host_final", "historico_no_dominio_atual"]


def executar(hosts: list[dict], casador, ua: str, abrir: Callable, dormir: Callable = time.sleep,
             relogio: Callable[[], float] = time.monotonic, pasta: Path | None = None, trabalhadores: int = 1,
             antigos: tuple[str, ...] = DOMINIOS_ANTIGOS, imprimir: bool = True) -> dict:
    """Roda o diagnostico. Com 'pasta', grava o WARC de cada grupo em pasta/warc/. Devolve tabelas e contagens."""
    por_host = {h["host"]: h for h in hosts}
    grupos = agrupar(list(por_host))
    resultados: dict[str, dict] = {}
    capturas: list[dict] = []
    lock = threading.Lock()
    feitos = [0]

    def rodar_grupo(grupo: str, membros: list[str]):
        ritmo = Ritmo(INTERVALO_S, dormir, relogio)
        ab = ritmo.envolver(abrir_ascii(abrir))                                       # F1
        warc = None
        if pasta is not None:
            warc = M.EscritorWarc(pasta / "warc" / f"{grupo}.warc.gz",
                                  {"software": f"{VERSAO} {REVISAO_SCRIPT} (coletor CD07b 1.0.1)", "format": "WARC File Format 1.1",
                                   "description": "CD07b-A diagnostico r4 (fora do dataset)", "robots": "respeitado (E7a)"})
        try:
            for h in membros:
                s = SessaoHost(h, ua, ab, dormir, relogio, warc, pasta, ritmo)
                res = diagnosticar_host(s, casador)
                res.update(avaliar(res))
                with lock:
                    resultados[h] = res
                    capturas.extend(s.capturas())
                    feitos[0] += 1
                    if imprimir:
                        print(f"[{feitos[0]}/{len(por_host)}] {h}: dns {res.get('dns') or '-'}; robots {res['robots_status']}; api {res['api_status'] or '-'}"
                              f" (tags {res['api_tags_janela']}, cat {res['api_categorias_janela']}); secao {res['secao_status'] or '-'}"
                              f" ({res['secao_itens']} itens); sitemap {res['sitemap_metodo'] or '-'}; C2 {res['C2']} C3 {res['C3']}"
                              f" C5 {res['C5']} C6 {res['C6']} C7 {res['C7']} ({res['n_c7']}) C8 {res['C8']}; {res['pedidos']} pedidos;"
                              f" {res['segundos'] / 60:.1f} min" + (f"; {res['observacao']}" if res["observacao"] else ""), flush=True)
        finally:
            if warc is not None:
                warc.fechar()

    n = max(1, min(int(trabalhadores), TRABALHADORES_MAX))
    if n == 1:
        for g, ms in grupos.items():
            rodar_grupo(g, ms)
    else:
        with ThreadPoolExecutor(max_workers=n) as ex:
            futs = [ex.submit(rodar_grupo, g, ms) for g, ms in grupos.items()]
            for f in as_completed(futs):
                f.result()
    lista_antigos = [por_host[h] for h in antigos if h in por_host]
    sond, cap_ant = [], []
    if lista_antigos:
        warc = None
        if pasta is not None:
            warc = M.EscritorWarc(pasta / "warc" / "_dominios_antigos.warc.gz",
                                  {"software": f"{VERSAO} {REVISAO_SCRIPT}", "format": "WARC File Format 1.1",
                                   "description": "CD07b-A diagnostico r4: URLs de evidencia dos dominios antigos"})
        try:
            sond, cap_ant = sondar_antigos(lista_antigos, ua, abrir, dormir, relogio, warc, pasta)
        finally:
            if warc is not None:
                warc.fechar()
        if imprimir:
            for l in sond:
                print(f"[antigo] {l['host']} {l['evidencia']}: {l['status_final']} em {l['host_final']}; historico no dominio "
                      f"atual: {l['historico_no_dominio_atual']}", flush=True)
    ordem = sorted(resultados)
    return {"hosts": [resultados[h] for h in ordem],
            "termos": [dict(t, host=h) for h in ordem for t in resultados[h]["_termos"]],
            "titulos": [t for h in ordem for t in resultados[h]["_titulos"]],
            "noticias": [x for h in ordem for x in resultados[h]["_noticias"]],
            "sitemaps": [x for h in ordem for x in resultados[h]["_sitemaps"]],
            "amostra_urls": [x for h in ordem for x in resultados[h]["_amostra_urls"]],
            "antigos": sond, "capturas": capturas + cap_ant, "grupos": grupos}


def texto_resumo(tab: dict, segundos: float, ua_token: str, trabalhadores: int) -> str:
    hs = tab["hosts"]
    out = [f"{VERSAO} {REVISAO_SCRIPT} - diagnostico r4 dos portais candidatos ({agora_utc()})",
           f"hosts: {len(hs)} em {len(tab['grupos'])} grupos; trabalhadores {trabalhadores}; intervalo {INTERVALO_S:.0f} s por grupo",
           f"pedidos: {len(tab['capturas'])}; bytes: {sum(int(c.get('bytes') or 0) for c in tab['capturas'])}; "
           f"duracao: {segundos / 3600:.2f} h; user-agent: {ua_token}/1.0 (contato so no WARC; no manifesto, o sha256)", ""]
    for c in ("C2", "C3", "C5", "C6", "C7", "C8"):
        out.append(f"{c}: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(h[c] for h in hs).items())))
    ok = [h for h in hs if h["C5"] == "sim" and h["C7"] == "sim" and h["C2"].startswith("sim")]
    out += ["", f"passam provisoriamente em C2, C5 e C7 ({len(ok)}): " + ", ".join(h["host"] for h in ok),
            f"C7 indeterminado ({sum(h['C7'] == 'indeterminado' for h in hs)}): " +
            ", ".join(h["host"] for h in hs if h["C7"] == "indeterminado"),
            f"C3 provavel republicacao ou agregador: " + ", ".join(h["host"] for h in hs if h["C3"].startswith("provavel")),
            f"redirecionam para outro dominio: " + ", ".join(f"{h['host']} -> {h['redireciona_para']}" for h in hs if h["redireciona_para"]),
            f"paradas: " + "; ".join(f"{h['host']}: {h['parado']}" for h in hs if h["parado"]), ""]
    for l in tab["antigos"]:
        out.append(f"antigo {l['host']} {l['evidencia']}: {l['cadeia']} => historico no dominio atual: {l['historico_no_dominio_atual']}")
    return "\n".join(out) + "\n"


def texto_detalhes(tab: dict) -> str:
    """R4: o que a previa precisa mostrar para conferir cada host antes do --write."""
    out = []
    por_host = defaultdict(list)
    for n in tab["noticias"]:
        por_host[n["host"]].append(n)
    for h in tab["hosts"]:
        out.append(f"--- {h['host']} (etapa {h['etapa']}; host usado {h['host_usado']}; DNS {h.get('dns') or '-'})")   # F2
        out.append(f"  secao: {h['secao_url'] or '-'} [{h['secao_origem'] or '-'}] status {h['secao_status'] or '-'}; "
                   f"{h['secao_itens']} links de noticia; paginas {h['secao_paginas']}; estimativa {h['secao_estimativa']}")
        out.append(f"  API: {h['api_status'] or '-'}; tags FII {h['api_tags_fii'] or '-'}; categorias FII "
                   f"{h['api_categorias_fii'] or '-'}; na janela: tags {h['api_tags_janela']}, categorias {h['api_categorias_janela']}")
        out.append(f"  API, todos os tipos de post (R6): tipos {h['api_tipos'] or '-'}; {h['api_amostra_resumo'] or '-'}; "
                   f"fracao de noticias na amostra da tag ou categoria {h['api_tax_frac_noticia']}")
        decl = h["_sitemaps_declarados_urls"]
        filhos = Counter(x["status"] for x in h["_sitemaps"] if x["nivel"] == "filho")
        out.append(f"  sitemaps declarados no robots.txt: {h['sitemaps_declarados']}" + (f" ({', '.join(decl[:2])})" if decl else "")
                   + (f"; arquivos filhos por resultado: {dict(filhos)}" if filhos else ""))
        out.append(f"  sitemap: {h['sitemap_status'] or '-'}; filhos {h['sitemap_filhos_lidos']}/{h['sitemap_filhos_total']} lidos; "
                   f"URLs lidas {h['sitemap_urls_lidas']}; de FII com cara de noticia e sinal editorial {h['sitemap_urls_fii']} "
                   f"(sem sinal editorial: {h['sitemap_urls_fii_largo'] - h['sitemap_urls_fii']}); de FII que nao "
                   f"sao noticia (dados, tag) {h['sitemap_urls_fii_nao_noticia']}; metodo {h['sitemap_metodo'] or '-'}")
        out.append(f"  C7: {h['C7']} ({h['n_c7']}) origem {h['origem_c7']}; C6 meio {h.get('C6_meio', '') or '-'}, data "
                   f"{h.get('C6_data', '') or '-'}; mais antigo na janela {h.get('mais_antigo_janela', '') or '-'}")
        por_metodo: dict[str, int] = defaultdict(int)
        for a in h["_amostra_urls"]:
            if a["conta"] and por_metodo[a["metodo"]] < 2:
                por_metodo[a["metodo"]] += 1
                out.append(f"  contado [{a['metodo']}]: {a['url'][:120]}")
        for a in [a for a in h["_amostra_urls"] if not a["conta"]][:3]:
            out.append(f"  nao contado [{a['metodo']}; {a['motivo']}]: {a['url'][:120]}")
        for t in h["_titulos"][:3]:
            out.append(f"  titulo [{t['origem']}{', FNET' if t['fnet'] else ''}]: {t['titulo'][:110]} | {t['url'][:110]}")
        for n in por_host.get(h["host"], []):
            out.append(f"  noticia {n['status']}: paywall {n['paywall_provavel']} ({n['sinais_paywall'] or n['ld_isAccessibleForFree'] or '-'});"
                       f" data {n['data_iso_utc'] or '-'} [{n['origem_data'] or '-'}]; {n['chars_paragrafos']} caracteres | {n['url'][:100]}")
        if h["observacao"]:
            out.append(f"  observacao: {h['observacao']}")
    return "\n".join(out) + "\n"


def ler_triagem(caminho: Path, sha_esperado: str = SHA_TRIAGEM, n_esperado: int = N_DIAGNOSTICO) -> tuple[list[dict], str]:
    import csv
    if not caminho.exists():
        raise SystemExit(f"ERRO: triagem ausente: {caminho}")
    sha = sha256_arquivo(caminho)
    if sha != sha_esperado:
        raise SystemExit(f"ERRO: sha256 da triagem e {sha}; esperado {sha_esperado}. Nada foi pedido.")
    linhas = list(csv.DictReader(io.StringIO(caminho.read_text(encoding="utf-8-sig"))))
    diag = [l for l in linhas if l.get("decisao") == "diagnostico"]
    if len(diag) != n_esperado:
        raise SystemExit(f"ERRO: a triagem tem {len(diag)} hosts com decisao 'diagnostico'; esperado {n_esperado}")
    return diag, sha


def ler_contato(caminho: Path) -> str:
    try:
        import yaml
    except ImportError as e:  # pragma: no cover
        raise SystemExit("ERRO: PyYAML ausente") from e
    if not caminho.exists():
        raise SystemExit(f"ERRO: configuracao ausente: {caminho}")
    contato = str((yaml.safe_load(caminho.read_text(encoding="utf-8")) or {}).get("contato") or "").strip()
    if not M.RE_EMAIL.match(contato):
        raise SystemExit(f"ERRO: preencha 'contato' em {caminho} (o mesmo e-mail do coletor da CD07b). Nada foi pedido.")
    return contato


def _tabelas_bytes(tab: dict) -> dict[str, bytes]:
    return {"diag_r4_hosts.csv": M.csv_bytes(tab["hosts"], CAMPOS_HOSTS),
            "diag_r4_termos_api.csv": M.csv_bytes(tab["termos"], CAMPOS_TERMOS),
            "diag_r4_titulos.csv": M.csv_bytes(tab["titulos"], CAMPOS_TITULOS),
            "diag_r4_noticias.csv": M.csv_bytes(tab["noticias"], CAMPOS_NOTICIAS),
            "diag_r4_sitemaps.csv": M.csv_bytes(tab["sitemaps"], CAMPOS_SITEMAPS),
            "diag_r4_dominios_antigos.csv": M.csv_bytes(tab["antigos"], CAMPOS_ANTIGOS),
            "diag_r4_amostra_urls.csv": M.csv_bytes(tab["amostra_urls"], CAMPOS_AMOSTRA),
            "diag_r4_capturas.csv": M.csv_bytes(tab["capturas"], M.CAMPOS_CAPTURAS)}


def executar_diagnosticar(a: argparse.Namespace, abrir: Callable | None = None, dormir: Callable = time.sleep,
                          relogio: Callable[[], float] = time.monotonic, sha_triagem: str = SHA_TRIAGEM,
                          n_triagem: int = N_DIAGNOSTICO, casador=None) -> int:
    raiz = Path(a.raiz).resolve()
    abrir = abrir or M._abrir_padrao
    destino = (raiz / a.output_dir).resolve()
    if a.write and destino.exists():
        raise SystemExit(f"ERRO: saida existente, sem sobrescrita: {destino}. Nada foi pedido.")
    if a.write and a.hosts and destino == (raiz / SAIDA_PADRAO).resolve():
        raise SystemExit(f"ERRO: um --write com --hosts (repeticao) precisa de --output-dir proprio, diferente de {SAIDA_PADRAO}."
                         " Nada foi pedido.")
    diag, sha_tri = ler_triagem(raiz / a.triagem, sha_triagem, n_triagem)
    contato = ler_contato(raiz / a.config)
    ua = M.montar_ua(contato)
    if casador is None:
        cd01 = M.ler_cd01(raiz, a.cd01)
        if len(cd01["tickers"]) != N_TICKERS_U0:
            raise SystemExit(f"ERRO: CD01 com {len(cd01['tickers'])} tickers; esperado {N_TICKERS_U0}")
        casador, sha_cd01 = M.Casador(cd01["tickers"]), cd01["sha256"]
    else:
        sha_cd01 = {"teste": "casador fornecido"}
    escolhidos = diag
    if not a.write or a.hosts:                                                          # F3
        alvo = [h.strip() for h in (a.hosts or ",".join(PREVIA_HOSTS)).split(",") if h.strip()]
        fora = [h for h in alvo if h not in {d["host"] for d in diag}]
        if fora:
            raise SystemExit(f"ERRO: hosts fora da lista do diagnostico: {fora}")
        escolhidos = [d for d in diag if d["host"] in alvo]
    trab = max(1, min(int(a.trabalhadores), TRABALHADORES_MAX))
    grupos = agrupar([d["host"] for d in escolhidos])
    print(f"{VERSAO} {REVISAO_SCRIPT}: {'WRITE' if a.write else 'PREVIA'}; {len(escolhidos)} hosts em {len(grupos)} grupos; "
          f"{trab} trabalhadores; pelo menos {INTERVALO_S:.0f} s entre pedidos do mesmo grupo; ate {MAX_PEDIDOS_HOST} pedidos "
          f"por host", flush=True)
    print(f"triagem sha256 {sha_tri[:12]}...; coletor CD07b 1.0.1 sha256 {SHA_COLETOR[:12]}...; user-agent {M.UA_TOKEN}/1.0 "
          f"(contato sha256 {hashlib.sha256(contato.encode()).hexdigest()[:12]}...)", flush=True)
    t0 = time.monotonic()
    inicio = agora_utc()
    if not a.write:
        tab = executar(escolhidos, casador, ua, abrir, dormir, relogio, None, trab,
                       tuple(h for h in DOMINIOS_ANTIGOS if h in {d["host"] for d in escolhidos}))
        seg = time.monotonic() - t0
        print("\nDETALHES POR HOST\n" + texto_detalhes(tab), flush=True)
        print("PREVIA (nada gravado)\n" + texto_resumo(tab, seg, M.UA_TOKEN, trab), flush=True)
        por_host = len(tab["capturas"]) / max(1, len(escolhidos))
        est_h = N_DIAGNOSTICO * por_host * INTERVALO_S / min(trab, len(agrupar([d["host"] for d in diag]))) / 3600
        print(f"estimativa do --write: cerca de {por_host:.0f} pedidos por host; {N_DIAGNOSTICO} hosts; "
              f"{est_h:.1f} h com {trab} trabalhadores (mais se houver Crawl-delay ou sites lentos)", flush=True)
        return 0
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.parent / f".cd07b_r4_tmp_{uuid.uuid4().hex[:8]}"
    tmp.mkdir()
    try:
        tab = executar(escolhidos, casador, ua, abrir, dormir, relogio, tmp, trab)
        seg = time.monotonic() - t0
        arquivos = _tabelas_bytes(tab)
        arquivos["diag_r4_resumo.txt"] = texto_resumo(tab, seg, M.UA_TOKEN, trab).encode("utf-8")
        for nome, dados in arquivos.items():
            (tmp / nome).write_bytes(dados)
        outputs = {str(p.relative_to(tmp)).replace(os.sep, "/"): sha256_arquivo(p) for p in sorted(tmp.rglob("*")) if p.is_file()}
        manifesto = {"versao": VERSAO, "revisao_script": REVISAO_SCRIPT, "inicio_utc": inicio, "fim_utc": agora_utc(),
                     "script_sha256": sha256_arquivo(Path(__file__).resolve()), "coletor_cd07b_sha256": SHA_COLETOR,
                     "triagem_sha256": sha_tri, "cd01_sha256": sha_cd01, "user_agent_token": M.UA_TOKEN,
                     "contato_sha256": hashlib.sha256(contato.encode()).hexdigest(), "intervalo_min_s_por_grupo": INTERVALO_S,
                     "trabalhadores": trab, "n_hosts": len(escolhidos), "n_grupos": len(tab["grupos"]),
                     "modo": "repeticao_parcial" if a.hosts else "completo",                   # F3
                     "hosts_escolhidos": sorted(d["host"] for d in escolhidos) if a.hosts else "todos os 117 da triagem",
                     "n_pedidos": len(tab["capturas"]), "janela": JANELA_ISO, "api_after_before": [API_DEPOIS, API_ANTES],
                     "regras_fixadas": {"MIN_ITENS_C7": MIN_ITENS_C7, "MIN_ESTIMATIVA_C7": MIN_ESTIMATIVA_C7,
                                        "N_TITULOS": N_TITULOS, "N_NOTICIAS": N_NOTICIAS, "MAX_FILHOS_SITEMAP": MAX_FILHOS_SITEMAP,
                                        "MIN_LINKS_SECAO": MIN_LINKS_SECAO, "MAX_CRAWL_DELAY_S": MAX_CRAWL_DELAY_S,
                                        "MAX_PEDIDOS_HOST": MAX_PEDIDOS_HOST, "RE_FNET_TITULO": RE_FNET_TITULO.pattern},
                     "dominios_antigos": list(DOMINIOS_ANTIGOS),
                     "ambiente": {"python": platform.python_version(), "pandas": M.versao_pacote("pandas"),
                                  "beautifulsoup4": M.versao_pacote("beautifulsoup4"), "lxml": M.versao_pacote("lxml"),
                                  "pyyaml": M.versao_pacote("PyYAML"), "plataforma": platform.platform()},
                     "outputs_sha256": outputs}
        (tmp / NOME_MANIFESTO).write_bytes(M.json_bytes(manifesto))
        if destino.exists():
            raise SystemExit(f"ERRO: saida criada durante a execucao: {destino}")
        os.rename(tmp, destino)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    print(texto_resumo(tab, seg, M.UA_TOKEN, trab), flush=True)
    print(f"Publicado em {destino.relative_to(raiz)} ({len(outputs) + 1} arquivos; manifesto {NOME_MANIFESTO}, sha256 "
          f"{sha256_arquivo(destino / NOME_MANIFESTO)})", flush=True)
    conf = json.loads((destino / NOME_MANIFESTO).read_text(encoding="utf-8"))["outputs_sha256"]
    ruins = [k for k, v in conf.items() if sha256_arquivo(destino / k) != v]
    print("conferencia dos sha256 publicados: " + ("todos conferem" if not ruins else f"DIVERGEM: {ruins}"), flush=True)
    return 0 if not ruins else 1


# ----------------------------------------------------------------- self-test (offline, sites simulados)

class _Web:
    """Sites simulados: url -> (status, cabecalhos, corpo) ou excecao. Registra cada chamada com o relogio falso."""

    def __init__(self, rotas: dict, relogio: Callable[[], float]):
        self.rotas, self.relogio = rotas, relogio
        self.chamadas: list[tuple[float, str, dict]] = []

    def __call__(self, url: str, cab: dict, timeout: float):
        url.encode("ascii")              # como o http.client: endereco fora do ASCII levanta UnicodeEncodeError
        self.chamadas.append((self.relogio(), url, dict(cab)))
        alvo = self.rotas.get(url)
        if alvo is None:
            return M.Resp(404, "Not Found", [("Content-Type", "text/html")], b"<html>404</html>")
        if isinstance(alvo, Exception):
            raise alvo
        st, cab_r, corpo = alvo
        return M.Resp(st, "OK" if st == 200 else "X", list(cab_r.items()), corpo)

    def urls(self) -> list[str]:
        return [u for _, u, _ in self.chamadas]


class _Relogio:
    def __init__(self):
        self.t = 1000.0

    def __call__(self) -> float:
        return self.t

    def dormir(self, s: float) -> None:
        self.t += max(0.0, s)


def _html(corpo: str) -> tuple[int, dict, bytes]:
    return 200, {"Content-Type": "text/html; charset=utf-8"}, f"<html><body>{corpo}</body></html>".encode()


def _json_r(obj: Any, extra: dict | None = None) -> tuple[int, dict, bytes]:
    return 200, dict({"Content-Type": "application/json"}, **(extra or {})), json.dumps(obj).encode()


def _xml(corpo: str) -> tuple[int, dict, bytes]:
    return 200, {"Content-Type": "application/xml"}, corpo.encode()


def _rotas_teste() -> dict:
    A = "https://wpsite.com.br"
    API = f"{A}/wp-json/"
    termos_f = {"search": "fii", "per_page": 100, "_fields": "id,count,slug,name,link"}
    rotas: dict[str, Any] = {}
    rotas[f"{A}/robots.txt"] = (200, {"Content-Type": "text/plain"},
                                b"User-agent: *\nDisallow: /wp-admin/\nSitemap: https://wpsite.com.br/sitemap_index.xml\n")
    rotas[f"{A}/"] = (200, {"Content-Type": "text/html", "Link": f'<{API}>; rel="https://api.w.org/"'},
                      b'<html><body><a href="/tag/fiis/">FIIs</a><a href="/wp-admin/x-y-z-w/">admin</a></body></html>')

    def q(tipo, busca):
        return montar_url_api(API, f"wp/v2/{tipo}", dict(termos_f, search=busca))
    rotas[q("tags", "fii")] = _json_r([{"id": 5, "count": 350, "slug": "fiis", "name": "FIIs", "link": f"{A}/tag/fiis/"},
                                      {"id": 9, "count": 3, "slug": "fiibr", "name": "Fiibr", "link": f"{A}/tag/fiibr/"}])
    rotas[q("tags", "imobili")] = _json_r([{"id": 7, "count": 40, "slug": "fundos-imobiliarios", "name": "Fundos Imobiliários",
                                           "link": f"{A}/tag/fundos-imobiliarios/"},
                                          {"id": 8, "count": 80, "slug": "mercado-imobiliario", "name": "Mercado imobiliário",
                                           "link": f"{A}/tag/mercado-imobiliario/"}])
    rotas[q("tags", "ifix")] = _json_r([])
    rotas[q("categories", "fii")] = _json_r([])
    rotas[q("categories", "imobili")] = _json_r([{"id": 3, "count": 120, "slug": "fundos-imobiliarios",
                                                 "name": "Fundos imobiliários", "link": f"{A}/categoria/fundos-imobiliarios/"}])
    base_t = {"tags": "5,7", "after": API_DEPOIS, "before": API_ANTES, "orderby": "date", "_fields": CAMPOS_POSTS}
    posts = [{"id": 900 - i, "date": "2026-07-01T10:00:00", "date_gmt": f"2026-07-{1 + i % 28:02d}T13:00:00",
              "link": f"{A}/mxrf11-noticia-numero-{i}-sobre-fundos/",
              "title": {"rendered": ("Fato relevante: MXRF11 informa algo" if i < 4 else f"MXRF11 anuncia dividendo {i} de novo")}}
             for i in range(20)]
    rotas[montar_url_api(API, "wp/v2/posts", dict(base_t, order="desc", per_page=20))] = _json_r(posts, {"X-WP-Total": "300"})
    rotas[montar_url_api(API, "wp/v2/posts", dict(base_t, order="asc", per_page=1))] = _json_r(
        [{"id": 1, "date": "2012-03-05T09:00:00", "date_gmt": "2012-03-05T12:00:00", "link": f"{A}/fii-antigo-de-dois-mil-doze/",
          "title": {"rendered": "FII antigo"}}], {"X-WP-Total": "300"})
    base_c = dict(base_t, categories="3")
    del base_c["tags"]
    base_c = {"categories": "3", "after": API_DEPOIS, "before": API_ANTES, "orderby": "date", "_fields": CAMPOS_POSTS}
    rotas[montar_url_api(API, "wp/v2/posts", dict(base_c, order="desc", per_page=20))] = _json_r(posts[:5], {"X-WP-Total": "110"})
    rotas[montar_url_api(API, "wp/v2/posts", dict(base_c, order="asc", per_page=1))] = _json_r(
        [{"id": 2, "date_gmt": "2015-01-02T12:00:00", "link": f"{A}/fii-de-2015-antigo-aqui/", "title": {"rendered": "x"}}])
    rotas[f"{A}/sitemap_index.xml"] = _xml('<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                           f'<sitemap><loc>{A}/post-sitemap1.xml</loc></sitemap></sitemapindex>')
    links = "".join(f'<a href="/mxrf11-noticia-numero-{i}-sobre-fundos/">Notícia {i} sobre FII</a>' for i in range(12))
    rotas[f"{A}/tag/fiis/"] = _html(links + '<a href="/tag/fiis/page/2/">2</a><a href="/tag/fiis/page/25/">25</a>'
                                   '<a href="https://outro.com.br/noticia-de-outro-site-aqui/">fora</a>')
    rotas[f"{A}/mxrf11-noticia-numero-0-sobre-fundos/"] = _html(
        '<script type="application/ld+json">{"isAccessibleForFree": "False", "datePublished": "2026-07-01T10:00:00-03:00"}'
        '</script><article><p>Este conteudo e exclusivo para assinantes.</p></article>')
    rotas[f"{A}/mxrf11-noticia-numero-10-sobre-fundos/"] = (200, {"Content-Type": "text/html"},
                                                            b'<html><head><meta property="article:published_time" '
                                                            b'content="2026-07-11T10:00:00-03:00"></head><body><article>'
                                                            b'<p>Texto aberto da noticia com varios paragrafos.</p></article>'
                                                            b'</body></html>')
    rotas[f"{A}/fii-antigo-de-dois-mil-doze/"] = _html("<p>Sem data na pagina.</p>")
    # mesmo grupo: blog.wpsite.com.br (robots 404 = sem restricao; sem API, sem sitemap, sem secao)
    rotas["https://blog.wpsite.com.br/"] = _html("<p>blog</p>")
    # semwp.com.br -> www.semwp.com.br (robots redireciona; Crawl-delay 10)
    W = "https://www.semwp.com.br"
    rotas["https://semwp.com.br/robots.txt"] = (301, {"Location": f"{W}/robots.txt"}, b"")
    rotas[f"{W}/robots.txt"] = (200, {}, f"User-agent: *\nCrawl-delay: 10\nSitemap: {W}/sitemap.xml\n".encode())
    rotas["https://semwp.com.br/"] = (301, {"Location": f"{W}/"}, b"")
    rotas[f"{W}/"] = _html('<a href="/fundos-imobiliarios/">Fundos imobiliários</a><a href="/sobre/">Sobre</a>')
    filhos = [f"{W}/sitemap-fundos-imobiliarios-{k}.xml" for k in (1, 2)] + \
             [f"{W}/sitemap-posts-{2001 + k}.xml" for k in range(25)] + \
             [f"{W}/sitemap-tags.xml", f"{W}/sitemap-image.xml", f"{W}/sitemap-categorias.xml"]
    rotas[f"{W}/sitemap.xml"] = _xml('<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' +
                                     "".join(f"<sitemap><loc>{u}</loc></sitemap>" for u in filhos) + "</sitemapindex>")
    for k in (1, 2):
        rotas[f"{W}/sitemap-fundos-imobiliarios-{k}.xml"] = _xml(
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' +
            "".join(f"<url><loc>{W}/2018/05/1{j % 9 + 1}/fundos-imobiliarios-materia-{k}-{j}/</loc></url>" for j in range(40)) +
            "</urlset>")
    for k in range(25):
        rotas[f"{W}/sitemap-posts-{2001 + k}.xml"] = _xml(
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' +
            "".join(f"<url><loc>{W}/2019/02/0{j % 9 + 1}/" + (f"hglg11-materia-{k}-{j}" if j < 2 else f"outra-materia-{k}-{j}")
                    + "/</loc><lastmod>2020-01-01</lastmod></url>" for j in range(10)) + "</urlset>")
    sec_links = "".join(f'<a href="/fundos-imobiliarios/materia-de-fii-numero-{i}/">Matéria {i} sobre fundos</a>' for i in range(8))
    rotas[f"{W}/fundos-imobiliarios/"] = _html(sec_links + '<a href="/fundos-imobiliarios/?pagina=12">12</a>')
    for i in range(8):
        rotas[f"{W}/fundos-imobiliarios/materia-de-fii-numero-{i}/"] = _html(
            f'<time datetime="2019-02-0{i + 1}T10:00:00-03:00">x</time><p>Texto {i}.</p>')
    # robots com bloqueio para o user-agent do coletor
    rotas["https://bloqueado.com.br/robots.txt"] = (200, {}, b"User-agent: doutorado-fii-corpus\nDisallow: /\n\nUser-agent: *\nDisallow:\n")
    rotas["https://proibido.com.br/robots.txt"] = (403, {}, b"")
    # republicacao do FNET: 12 de 20 titulos
    R = "https://republica.com.br"
    rotas[f"{R}/robots.txt"] = (200, {}, b"User-agent: *\nDisallow:\n")
    rotas[f"{R}/"] = (200, {"Content-Type": "text/html", "Link": f'<{R}/wp-json/>; rel="https://api.w.org/"'}, b"<html></html>")
    rotas[montar_url_api(f"{R}/wp-json/", "wp/v2/tags", dict(termos_f, search="fii"))] = _json_r(
        [{"id": 1, "count": 150, "slug": "fii", "name": "FII", "link": f"{R}/tag/fii/"}])
    for b in ("imobili", "ifix"):
        rotas[montar_url_api(f"{R}/wp-json/", "wp/v2/tags", dict(termos_f, search=b))] = _json_r([])
    for b in ("fii", "imobili"):
        rotas[montar_url_api(f"{R}/wp-json/", "wp/v2/categories", dict(termos_f, search=b))] = _json_r([])
    bt = {"tags": "1", "after": API_DEPOIS, "before": API_ANTES, "orderby": "date", "_fields": CAMPOS_POSTS}
    tits = ["Fato relevante", "Comunicado ao Mercado", "Informe mensal", "Relatório gerencial", "Aviso aos cotistas",
            "Fato Relevante (2)"] * 2 + [f"Análise do fundo {i}" for i in range(8)]
    rotas[montar_url_api(f"{R}/wp-json/", "wp/v2/posts", dict(bt, order="desc", per_page=20))] = _json_r(
        [{"id": i, "date_gmt": "2025-01-01T00:00:00", "link": f"{R}/item-numero-{i}-de-fii/", "title": {"rendered": t}}
         for i, t in enumerate(tits)], {"X-WP-Total": "150"})
    # dominio antigo: redireciona tudo para novo.com.br (outro grupo)
    V = "https://antigo.velho.com.br"
    rotas[f"{V}/robots.txt"] = (301, {"Location": "https://novo.com.br/robots.txt"}, b"")
    rotas["https://novo.com.br/robots.txt"] = (200, {}, b"User-agent: *\nDisallow: /privado/\n")
    rotas[f"{V}/"] = (301, {"Location": "https://novo.com.br/"}, b"")
    rotas[f"{V}/seu-dinheiro/fii-materia-antiga-um/"] = (301, {"Location": "https://novo.com.br/fii-materia-antiga-um/"}, b"")
    rotas["https://novo.com.br/fii-materia-antiga-um/"] = _html("<p>ok</p>")
    rotas[f"{V}/seu-dinheiro/fii-materia-antiga-dois/"] = (301, {"Location": "https://novo.com.br/privado/x/"}, b"")
    # R1 e R2: site com paginas de dados por ticker no sitemap e lista de fundos na pagina inicial
    D = "https://dados.com.br"
    rotas[f"{D}/robots.txt"] = (200, {}, f"User-agent: *\nDisallow:\nSitemap: {D}/sitemap.xml\n".encode())
    rotas[f"{D}/"] = _html('<a href="/fiis/">Lista de FIIs</a><a href="/noticias/fundos-imobiliarios/">Notícias de FIIs</a>')
    rotas[f"{D}/sitemap.xml"] = _xml('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(
        f"<url><loc>{D}{c}</loc></url>" for c in ("/fiis/mxrf11/", "/fiis/hglg11/dividendos/", "/tag/mxrf11-e-hglg11-aqui/",
                                                   "/noticias/mxrf11-anuncia-dividendo-de-maio/",
                                                   "/noticias/outra-noticia-sem-fundo-aqui/",
                                                   "/fiis/segmento/tit-e-val-mob/")) + "</urlset>")
    rotas[f"{D}/noticias/fundos-imobiliarios/"] = _html("".join(
        f'<a href="/noticias/fii-noticia-numero-{i}-aqui/">Notícia {i} sobre fundos imobiliários</a>' for i in range(6)))
    # R6 e R7: WordPress parecido com o fiis.com.br (categoria so com fichas; noticias num tipo de post proprio)
    C = "https://cpt.com.br"
    CA = f"{C}/wp-json/"
    rotas[f"{C}/robots.txt"] = (200, {}, b"User-agent: *\nDisallow:\n")
    rotas[f"{C}/"] = (200, {"Content-Type": "text/html", "Link": f'<{CA}>; rel="https://api.w.org/"'}, b"<html></html>")
    for tipo, busca in BUSCAS_TERMOS:
        u = montar_url_api(CA, f"wp/v2/{tipo}", dict(termos_f, search=busca))
        rotas[u] = _json_r([{"id": 3, "count": 64, "slug": "fundos-imobiliarios", "name": "Fundos imobiliários",
                            "link": f"{C}/categoria/fundos-imobiliarios/"}] if (tipo, busca) == ("categories", "imobili") else [])
    bc = {"categories": "3", "after": API_DEPOIS, "before": API_ANTES, "orderby": "date", "_fields": CAMPOS_POSTS}
    fichas = [{"id": i, "date_gmt": "2024-01-01T00:00:00", "link": f"{C}/{t.lower()}/", "title": {"rendered": t}}
              for i, t in enumerate(["MXRF11", "HGLG11", "KNRI11"] * 7)][:20]
    rotas[montar_url_api(CA, "wp/v2/posts", dict(bc, order="desc", per_page=20))] = _json_r(fichas, {"X-WP-Total": "64"})
    rotas[montar_url_api(CA, "wp/v2/posts", dict(bc, order="asc", per_page=1))] = _json_r(fichas[:1], {"X-WP-Total": "64"})
    rotas[montar_url_api(CA, "wp/v2/types")] = _json_r({"post": {"slug": "post", "rest_base": "posts", "rest_namespace": "wp/v2"},
                                                        "page": {"slug": "page", "rest_base": "pages"},
                                                        "aaa-galeria": {"slug": "aaa-galeria", "rest_base": "galerias"},
                                                        "eventos": {"slug": "eventos", "rest_base": "eventos"},
                                                        "gestora": {"slug": "gestora", "rest_base": "gestoras"},
                                                        "web-story": {"slug": "web-story", "rest_base": "web-story"},
                                                        "noticias": {"slug": "noticias", "rest_base": "noticias",
                                                                     "rest_namespace": "wp/v2"}})
    rotas[url_amostra(CA, "wp/v2/posts", 1)] = _json_r(fichas, {"X-WP-Total": "64", "X-WP-TotalPages": "1"})

    def pagina_noticias(pg: int, n_fii: int) -> list:
        out = []
        for j in range(100):
            k = (pg - 1) * 100 + j
            if j < n_fii:
                out.append({"id": k, "date_gmt": f"20{24 - pg:02d}-05-0{1 + j % 9}T12:00:00",
                            "link": f"{C}/noticias/mxrf11-anuncia-dividendo-numero-{k}/", "title": {"rendered": f"MXRF11 anuncia dividendo {k}"}})
            else:
                out.append({"id": k, "date_gmt": f"20{24 - pg:02d}-05-0{1 + j % 9}T12:00:00",
                            "link": f"{C}/noticias/bolsa-sobe-hoje-numero-{k}/", "title": {"rendered": f"Bolsa sobe hoje {k}"}})
        return out
    for pg, nf in ((1, 60), (5, 40), (9, 20)):
        rotas[url_amostra(CA, "wp/v2/noticias", pg)] = _json_r(pagina_noticias(pg, nf), {"X-WP-Total": "900", "X-WP-TotalPages": "9"})
    menu = "".join(f'<a href="/acoes/rankings/maiores-valor-de-mercado-{i}/">Ranking {i}</a>' for i in range(6))
    rotas[f"{C}/categoria/fundos-imobiliarios/"] = _html(
        f"<header>{menu}</header><nav>{menu}</nav><div role='navigation'>{menu}</div>"
        '<main><a href="/noticias/mxrf11-anuncia-dividendo-numero-1/">MXRF11 anuncia dividendo 1</a>'
        '<a href="/noticias/hglg11-compra-galpao-em-sao-paulo/">HGLG11 compra galpão</a></main>'
        f"<aside>{menu}</aside><footer>{menu}</footer>")
    for k in (0, 400, 800):
        rotas[f"{C}/noticias/mxrf11-anuncia-dividendo-numero-{k}/"] = _html("<p>texto</p>")
    # R5: dominio antigo que manda o artigo para uma pagina geral
    rotas[f"{V}/artigos/fii-artigo-que-sumiu-de-vez/"] = (301, {"Location": "https://novo.com.br/artigos/"}, b"")
    rotas["https://novo.com.br/artigos/"] = _html("<p>lista de artigos</p>")
    # sem rede
    for esq in ("https", "http"):
        rotas[f"{esq}://morto.com.br/robots.txt"] = urllib.error.URLError("sem rede")
        rotas[f"{esq}://lento.com.br/robots.txt"] = TimeoutError("timed out")                       # F2
    # F1: link de secao e noticias com acento e cedilha (como no fiifacil.com.br)
    E = "https://acento.com.br"
    rotas[f"{E}/robots.txt"] = (200, {}, f"User-agent: *\nDisallow:\nSitemap: {E}/sitemap.xml\n".encode())
    rotas[f"{E}/"] = _html('<main><a href="/noticias/fundos-imobiliarios/">Notícias de FIIs</a></main>')
    rotas[f"{E}/noticias/fundos-imobiliarios/"] = _html("".join(
        f'<a href="/post/mxrf11-relatório-gerencial-de-março-{i}/">MXRF11 relatório {i}</a>' for i in range(6)))
    rotas[f"{E}/sitemap.xml"] = _xml('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(
        f"<url><loc>{E}/post/mxrf11-relatório-gerencial-de-março-{i}/</loc></url>" for i in range(6)) + "</urlset>")
    for i in range(6):
        rotas[f"{E}/post/mxrf11-relat%C3%B3rio-gerencial-de-mar%C3%A7o-{i}/"] = _html("<p>texto</p>")
    return rotas


def _resolvedor_teste(nome: str, porta: int):
    """F2: DNS simulado (o self-test nao consulta a rede)."""
    if nome in ("morto.com.br", "www.morto.com.br", "sowww.com.br"):
        raise socket.gaierror(-2, "Name or service not known")
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.0.2.1", porta))]


def _hosts_teste() -> list[dict]:
    hs = ["wpsite.com.br", "blog.wpsite.com.br", "semwp.com.br", "bloqueado.com.br", "proibido.com.br", "republica.com.br",
          "antigo.velho.com.br", "morto.com.br"]
    out = [{"host": h, "decisao": "diagnostico", "evidencia_1": "", "evidencia_2": ""} for h in hs]
    out[6]["evidencia_1"] = "https://antigo.velho.com.br/seu-dinheiro/fii-materia-antiga-um/"
    out[6]["evidencia_2"] = "https://antigo.velho.com.br/seu-dinheiro/fii-materia-antiga-dois/"
    return out


def _self_test(raiz_projeto: Path) -> int:
    global RESOLVER
    real, RESOLVER = RESOLVER, _resolvedor_teste
    try:
        return _self_test_corpo(raiz_projeto)
    finally:
        RESOLVER = real


def _self_test_corpo(raiz_projeto: Path) -> int:
    n = [0]

    def checa(cond: bool, msg: str) -> None:
        n[0] += 1
        if not cond:
            raise AssertionError(msg)

    # regras puras
    checa(grupo_de("g1.globo.com") == "globo.com" and grupo_de("economia.uol.com.br") == "uol.com.br", "grupo globo/uol")
    checa(grupo_de("riconnect.rico.com.vc") == "rico.com.vc" and grupo_de("br.investing.com") == "investing.com", "grupo com.vc")
    checa(grupo_de("fiibrasil.com") != grupo_de("fiibrasil.com.br"), "fiibrasil .com e .com.br sao grupos diferentes")
    g = agrupar(["einvestidor.estadao.com.br", "estadao.com.br", "economia.estadao.com.br", "imoveis.estadao.com.br", "exame.com"])
    checa(g["estadao.com.br"] == ["economia.estadao.com.br", "einvestidor.estadao.com.br", "estadao.com.br",
                                  "imoveis.estadao.com.br"] and len(g) == 2, f"agrupar {g}")
    g2 = agrupar(["exame.abril.com.br", "exame.com", "valor.com.br", "valor.globo.com", "g1.globo.com"])
    checa(g2 == {"exame.com": ["exame.abril.com.br", "exame.com"], "globo.com": ["g1.globo.com", "valor.com.br", "valor.globo.com"]},
          f"dominios antigos no grupo do destino {g2}")
    checa(titulo_fnet("Fato relevante: XPML11 compra shopping") and titulo_fnet("Comunicado ao Mercado - HGLG11"), "FNET 1")
    checa(titulo_fnet("Relatório Gerencial de outubro") and titulo_fnet("Informe mensal do KNRI11"), "FNET 2")
    checa(titulo_fnet("Aviso aos Cotistas") and titulo_fnet("x", "https://fnet.bmfbovespa.com.br/fnet/doc"), "FNET 3")
    checa(not titulo_fnet("MXRF11 paga R$ 0,10 por cota") and not titulo_fnet("Informações sobre FIIs"), "nao FNET")
    checa(termo_fii_taxonomia("FIIs", "fiis") and termo_fii_taxonomia("Fundos Imobiliários", "fundos-imobiliarios"), "termo FII")
    checa(not termo_fii_taxonomia("Mercado imobiliário", "mercado-imobiliario") and not termo_fii_taxonomia("Fiibr", "fiibr"),
          "termo nao FII")
    checa(montar_url_api("https://a.com.br/?rest_route=/", "wp/v2/tags", {"search": "fii"}) ==
          "https://a.com.br/?rest_route=/wp/v2/tags&search=fii", "API com rest_route")
    checa(montar_url_api("https://a.com.br/wp-json/", "wp/v2/tags", {"search": "fii"}) ==
          "https://a.com.br/wp-json/wp/v2/tags?search=fii", "API com wp-json")
    fii, am, posts = escolher_filhos_r4([f"https://x.com.br/fii-{k}.xml" for k in range(2)] +
                                        [f"https://x.com.br/post-{k}.xml" for k in range(25)] + ["https://x.com.br/tag-sitemap.xml"])
    checa(len(fii) == 2 and len(am) == 18 and len(posts) == 25 and am[0].endswith("post-0.xml") and am[-1].endswith("post-24.xml"),
          f"escolha dos filhos do sitemap {len(fii)} {len(am)} {len(posts)}")
    # C7 (A2b) e C3 (A3)
    base = _novo_resultado("x.com.br")
    base.update(robots_status="200", permite_secao="sim", secao_url="https://x.com.br/fii/")

    def c7(**kw):
        r = dict(base)
        r.update(kw)
        return avaliar(r)["C7"]
    checa(c7(api_tags_janela=100) == "sim" and c7(api_tags_janela=99) == "nao", "C7 exato 100 sim, 99 nao")
    checa(c7(api_tags_janela=60, api_categorias_janela=50) == "indeterminado", "C7 tags+categorias so somadas >= 100")
    checa(c7(api_tags_janela=50, api_contagem_termo_max=400) == "indeterminado", "C7 termo grande, posts na janela poucos")
    checa(c7(secao_estimativa=200, secao_paginas=20) == "sim" and c7(secao_estimativa=150, secao_paginas=15) == "indeterminado",
          "C7 estimativa precisa de 200")
    checa(c7() == "indeterminado" and c7(sitemap_exato=40, sitemap_metodo="exato_filhos") == "nao", "C7 sem contagem e exato baixo")
    checa(c7(api_categorias_janela=150, api_tax_frac_noticia=0.0) == "nao" and
          c7(api_categorias_janela=150, api_tax_frac_noticia=1.0) == "sim" and
          c7(api_categorias_janela=150, api_tax_frac_noticia=0.5) == "nao" and
          c7(api_categorias_janela=500, api_tax_frac_noticia=0.5) == "sim",
          "R6: contagem por categoria ajustada pela fracao de noticias da amostra de 20")

    def c3(nt, nf):
        r = dict(base)
        r.update(n_titulos=nt, n_titulos_fnet=nf)
        return avaliar(r)["C3"]
    checa(c3(20, 11) == "provavel_republicacao" and c3(20, 10) == "nao_republicacao", "C3: mais da metade de 20")
    checa(c3(8, 2) == "nao_republicacao_menos_de_20_titulos" and c3(0, 0) == "indeterminado", "C3 com poucos titulos")
    # execucao com sites simulados
    rel = _Relogio()
    web = _Web(_rotas_teste(), rel)
    ua = M.montar_ua("<e-mail removido>")
    casador = M.Casador(["MXRF11", "HGLG11", "KNRI11"])
    with contextlib.redirect_stdout(io.StringIO()):
        tab = executar(_hosts_teste(), casador, ua, web, rel.dormir, rel, None, 1, ("antigo.velho.com.br",), imprimir=True)
    R = {h["host"]: h for h in tab["hosts"]}
    urls = web.urls()
    checa(all(c["User-Agent"] == ua for _, _, c in web.chamadas), "user-agent do coletor em todos os pedidos")
    checa(not any("/wp-admin/" in u for u in urls), "Disallow respeitado (wp-admin)")
    w = R["wpsite.com.br"]
    checa(w["api_status"] == "ok" and w["api_tags_fii"] == "5:fiis:350|7:fundos-imobiliarios:40", f"tags FII {w['api_tags_fii']}")
    checa(w["api_categorias_fii"] == "3:fundos-imobiliarios:120" and w["api_tags_janela"] == 300 and
          w["api_categorias_janela"] == 110, "categorias e X-WP-Total")
    checa(w["api_mais_antigo_janela"].startswith("2012-03-05") and w["C8"] == "sim", "post mais antigo na janela (C8)")
    checa(w["C7"] == "sim" and w["n_c7"] == 300 and w["origem_c7"] == "api_wp", "C7 pela API")
    checa(w["sitemap_status"] == "200" and w["sitemap_filhos_lidos"] == 0 and
          "https://wpsite.com.br/post-sitemap1.xml" not in urls, "com API de FII: so o indice do sitemap")
    checa(w["secao_url"] == "https://wpsite.com.br/tag/fiis/" and w["secao_itens"] == 12 and w["secao_paginas"] == 25 and
          w["secao_estimativa"] == 300 and w["C2"] == "sim", f"secao pela tag da API {w['secao_itens']} {w['secao_paginas']}")
    checa(w["n_titulos"] == 20 and w["n_titulos_fnet"] == 4 and w["C3"] == "nao_republicacao", "20 titulos, 4 do FNET")
    checa(w["noticias_lidas"] == 3 and w["noticias_paywall"] == 1 and w["noticias_com_data"] == 2, "A4a: 3 noticias")
    nts = {x["url"]: x for x in tab["noticias"] if x["host"] == "wpsite.com.br"}
    n0 = nts["https://wpsite.com.br/mxrf11-noticia-numero-0-sobre-fundos/"]
    checa(n0["ld_isAccessibleForFree"] == "false" and "exclusivo para assinantes" in n0["sinais_paywall"] and
          n0["origem_data"] == "jsonld:datePublished", "paywall e data no JSON-LD")
    checa(nts["https://wpsite.com.br/mxrf11-noticia-numero-10-sobre-fundos/"]["origem_data"] == "meta:article:published_time",
          "data na meta article:published_time")
    checa("https://wpsite.com.br/fii-antigo-de-dois-mil-doze/" in nts, "noticia mais antiga escolhida")
    checa(w["C5"] == "sim" and w["C6"] == "sim" and w["permite_api"] == "sim", "C5 e C6")
    b = R["blog.wpsite.com.br"]
    checa(b["robots_status"] == "404_sem_restricao" and b["C7"] == "indeterminado" and b["secao_status"] == "sem_secao_encontrada",
          "robots 404 sem restricao; sem contagem = indeterminado")
    sw = R["semwp.com.br"]
    checa(sw["host_usado"] == "www.semwp.com.br" and sw["api_status"] == "http_404", "redirecionamento para www e sem API")
    checa(sw["sitemap_filhos_total"] == 30 and sw["sitemap_filhos_posts"] == 25 and sw["sitemap_filhos_lidos"] == 20,
          f"sitemap: 20 filhos lidos ({sw['sitemap_filhos_lidos']})")
    checa(sw["sitemap_exato"] == 80 and sw["sitemap_estimado"] == 130 and sw["sitemap_metodo"] == "amostra_18_de_25",
          f"estimativa do sitemap {sw['sitemap_exato']} {sw['sitemap_estimado']} {sw['sitemap_metodo']}")
    checa(sw["C7"] == "indeterminado" and sw["secao_itens"] == 8 and sw["secao_paginas"] == 12, "C7 indeterminado e secao")
    checa(sw["sitemap_fii_com_data_pub"] == sw["sitemap_urls_fii"] and sw["C6"] == "sim", "datas pela URL do sitemap (C6)")
    checa(not any("sitemap-tags.xml" in u or "sitemap-image.xml" in u for u in urls), "filhos que nao sao posts ficam de fora")
    tw = [t for t, u, _ in web.chamadas if "semwp.com.br" in u]
    checa(len(tw) > 20 and all(b2 - a2 >= 10 - 1e-9 for a2, b2 in zip(tw[1:], tw[2:])), "Crawl-delay de 10 s respeitado")
    por_grupo: dict[str, list[float]] = defaultdict(list)
    for t, u, _ in web.chamadas:
        por_grupo[grupo_de(urllib.parse.urlsplit(u).hostname or "")].append(t)
    checa(INTERVALO_S == 6.0 and all(b2 - a2 >= 6.0 - 1e-9 for ts in por_grupo.values() for a2, b2 in zip(ts, ts[1:])),
          "pelo menos 6 s entre pedidos do mesmo grupo (proposta, secao 5)")
    checa(R["bloqueado.com.br"]["C7"] == "nao_verificado" and R["bloqueado.com.br"]["C6"] == "nao_verificado",
          "host barrado no robots.txt: criterios nao verificados")
    checa(sum(u == "https://www.semwp.com.br/robots.txt" for u in urls) == 1, "robots.txt do host final reaproveitado")
    checa(sum(u == "https://novo.com.br/robots.txt" for u in urls) == 2, "dominio antigo: robots.txt do destino uma vez por fase")
    checa(R["bloqueado.com.br"]["C5"] == "nao" and [u for u in urls if "bloqueado.com.br" in u] ==
          ["https://bloqueado.com.br/robots.txt"], "robots com Disallow para o coletor: so o robots.txt")
    checa(R["proibido.com.br"]["C5"] == "nao" and sum("proibido.com.br" in u for u in urls) == 1, "robots 403 = proibicao total")
    rp = R["republica.com.br"]
    checa(rp["n_titulos"] == 20 and rp["n_titulos_fnet"] == 12 and rp["C3"] == "provavel_republicacao", "12 de 20 do FNET")
    av = R["antigo.velho.com.br"]
    checa(av["redireciona_para"] == "novo.com.br" and av["C7"] == "indeterminado", "dominio antigo redireciona")
    ant = {x["evidencia"]: x for x in tab["antigos"]}
    checa(ant["evidencia_1"]["historico_no_dominio_atual"] == "sim" and ant["evidencia_1"]["status_final"] == "200",
          "dominio antigo: historico no dominio atual")
    checa(ant["evidencia_2"]["status_final"] == "bloqueado_robots" and "https://novo.com.br/privado/x/" not in urls,
          "dominio antigo: destino bloqueado pelo robots nao e pedido")
    m = R["morto.com.br"]
    checa(m["robots_status"] == "falha_rede" and m["C5"] == "host_inexistente" and m["dns"].startswith("falha:") and
          sum("morto.com.br" in u for u in urls) == 2 * M.TENTATIVAS, "F2: sem DNS = host_inexistente; robots tentado em https e http, nada mais")
    checa(all(R[h]["dns"] == "ok" for h in R if h != "morto.com.br"), "F2: DNS registrado nos demais hosts")
    # F2 (revisao 1.0.4): DNS
    checa(checar_dns("wpsite.com.br") == "ok" and checar_dns("sowww.com.br") == "ok_www" and
          checar_dns("morto.com.br").startswith("falha:") and "www.morto.com.br" in checar_dns("morto.com.br"),
          "F2: DNS do host e do www.host")
    with contextlib.redirect_stdout(io.StringIO()):
        tlento = executar([{"host": "lento.com.br", "decisao": "diagnostico", "evidencia_1": "", "evidencia_2": ""}], casador, ua,
                          web, rel.dormir, rel, None, 1, ())
    le = tlento["hosts"][0]
    checa(le["dns"] == "ok" and le["robots_status"] == "falha_rede" and le["C5"] == "host_inacessivel",
          f"F2: DNS ok e tempo esgotado = host_inacessivel ({le['dns']} {le['robots_status']} {le['C5']})")
    # F1 (revisao 1.0.4): enderecos com acento ou cedilha
    checa(uri_ascii("https://fiifacil.com.br/notícias/ação/?q=fundo imobiliário&x=1#topo") ==
          "https://fiifacil.com.br/not%C3%ADcias/a%C3%A7%C3%A3o/?q=fundo%20imobili%C3%A1rio&x=1#topo" and
          uri_ascii("https://x.com.br/a%20b/?q=1") == "https://x.com.br/a%20b/?q=1" and
          uri_ascii("https://x.com.br/a%20b/ção") == "https://x.com.br/a%20b/%C3%A7%C3%A3o" and
          uri_ascii("https://açaí.com.br:8080/x") == "https://xn--aa-4iaz.com.br:8080/x", "F1: IRI para URI")
    try:
        web("https://acento.com.br/notícias/", {}, 1)
        raise AssertionError("o site simulado deveria recusar endereco fora do ASCII")
    except UnicodeEncodeError:
        checa(True, "F1: site simulado recusa endereco fora do ASCII, como o http.client")
    with contextlib.redirect_stdout(io.StringIO()):
        tac = executar([{"host": "acento.com.br", "decisao": "diagnostico", "evidencia_1": "", "evidencia_2": ""}], casador, ua,
                       web, rel.dormir, rel, None, 1, ())
    ac = tac["hosts"][0]
    checa(ac["etapa"] != "erro_interno" and "ERRO_INTERNO" not in ac["observacao"] and
          any(u.startswith("https://acento.com.br/post/mxrf11-relat%C3%B3rio-gerencial-de-mar%C3%A7o-") for u in web.urls()) and
          ac["noticias_lidas"] >= 1,
          f"F1: secao e noticias com acento pedidas em ASCII ({ac['etapa']}; {ac['observacao'][:120]})")
    with tempfile.TemporaryDirectory() as tdw, contextlib.redirect_stdout(io.StringIO()):
        tacw = executar([{"host": "acento.com.br", "decisao": "diagnostico", "evidencia_1": "", "evidencia_2": ""}], casador, ua,
                        web, rel.dormir, rel, Path(tdw), 1, ())
        capw = [c for c in tacw["capturas"] if "relat" in c["url"] and c.get("warc_arquivo")]
        cabw, _ = M.ler_registro_warc(Path(tdw) / capw[0]["warc_arquivo"], int(capw[0]["warc_posicao"]),
                                      int(capw[0]["warc_tamanho"])) if capw else ({}, b"")
    checa(tacw["hosts"][0]["etapa"] != "erro_interno" and capw and "relatório" in cabw.get("WARC-Target-URI", ""),
          "F1: --write com acento grava o WARC (endereco na forma IRI, em UTF-8; pedido enviado na forma URI)")
    sac, _ = sondar_antigos([{"host": "acento.com.br", "evidencia_1": "https://acento.com.br/post/mxrf11-relatório-gerencial-de-março-0/",
                              "evidencia_2": ""}], ua, web, rel.dormir, rel)
    checa(sac[0]["status_final"] == "200", f"F1: dominio antigo com acento pedido em ASCII ({sac[0]['status_final']})")
    checa(all(h["pedidos"] <= MAX_PEDIDOS_HOST for h in tab["hosts"]), "limite de pedidos por host")
    # R1 e R2 (revisao 1.0.1)
    with contextlib.redirect_stdout(io.StringIO()):
        tdados = executar([{"host": "dados.com.br", "decisao": "diagnostico", "evidencia_1": "", "evidencia_2": ""}], casador, ua,
                          web, rel.dormir, rel, None, 1, ())
    d = tdados["hosts"][0]
    checa(d["sitemap_urls_fii_largo"] == 2 and any(a["motivo"] == "sem_sinal_editorial" and a["url"].endswith("/tit-e-val-mob/")
                                                   for a in tdados["amostra_urls"]), "R9: lista de segmento sem sinal editorial nao conta")
    checa(sinal_editorial("https://x.com.br/mxrf11-anuncia-algo-novo-aqui/", "https://x.com.br/sitemap-noticias-1.xml") and
          not sinal_editorial("https://x.com.br/mxrf11-anuncia-algo-novo-aqui/", "https://x.com.br/sitemap-fiis.xml") and
          sinal_editorial("http://www1.folha.uol.com.br/mercado/2014/12/1560628-fundo-imobiliario-e-alternativa/") and
          sinal_editorial("https://g1.globo.com/economia/noticia/2023/05/02/fii-tal-e-tal.ghtml") and
          not sinal_editorial("https://investidor10.com.br/fiis/rankings/mais-buscados/tit-e-val-mob/"), "R9: sinal editorial")
    checa(d["sitemap_urls_fii"] == 1 and d["sitemap_urls_fii_nao_noticia"] == 3 and d["sitemap_exato"] == 1,
          f"R1: paginas de dados, tag e ficha nao contam como item ({d['sitemap_urls_fii']}, {d['sitemap_urls_fii_nao_noticia']})")
    checa(d["C7"] == "nao" and d["n_c7"] == 1, f"R1: C7 sem as paginas de dados ({d['C7']} {d['n_c7']})")
    checa(d["secao_url"] == "https://dados.com.br/noticias/fundos-imobiliarios/" and d["secao_origem"] == "home_editorial" and
          d["C2"] == "sim" and "https://dados.com.br/fiis/" not in web.urls(), "R2: secao editorial antes da lista de fundos")
    # R3: dominio antigo fora do ar
    sond, _ = sondar_antigos([{"host": "morto.com.br", "evidencia_1": "https://morto.com.br/fii-materia-velha-aqui/",
                               "evidencia_2": ""}], ua, web, rel.dormir, rel)
    checa(sond[0]["status_final"] == "host_inacessivel" and sond[0]["historico_no_dominio_atual"] == "indeterminado" and
          "https://morto.com.br/fii-materia-velha-aqui/" not in web.urls(), "R3: dominio fora do ar = host_inacessivel")
    # R6, R7 e R8 (revisao 1.0.2)
    with contextlib.redirect_stdout(io.StringIO()):
        tcpt = executar([{"host": "cpt.com.br", "decisao": "diagnostico", "evidencia_1": "", "evidencia_2": ""}], casador, ua,
                        web, rel.dormir, rel, None, 1, ())
    c = tcpt["hosts"][0]
    checa(c["api_categorias_janela"] == 64 and c["api_tax_frac_noticia"] == 0.0, f"R6: categoria so com fichas ({c['api_tax_frac_noticia']})")
    checa(c["api_tipos"] == "post|noticias|aaa-galeria|eventos|gestora" and c["api_amostra_estimado"] == 360,
          f"R6: tipo de post proprio e estimativa pela amostra ({c['api_tipos']}; {c['api_amostra_estimado']}; {c['api_amostra_resumo']})")
    checa(c["C7"] == "sim" and c["origem_c7"] == "estimativa_api_amostra" and c["n_c7"] == 360, f"R6: C7 pela amostra ({c['C7']} {c['origem_c7']})")
    checa(c["titulos_origem"] == "api_amostra" and c["n_titulos"] == 20 and
          all("/noticias/mxrf11-" in t["url"] for t in c["_titulos"]), "R6: titulos so de noticias de FII")
    checa(all("/noticias/" in n["url"] for n in c["_noticias"]) and len(c["_noticias"]) == 3, "R6: noticias abertas so de noticias")
    checa(c["api_amostra_mais_antigo"].startswith("2015-05") and c["C8"] == "sim", f"R6: mais antigo pela amostra ({c['api_amostra_mais_antigo']})")
    checa(c["secao_itens"] == 2, f"R7: menu, cabecalho, rodape e barra lateral nao contam ({c['secao_itens']})")
    checa(c["C2"] == "sim_por_noticias", f"R11: C2 pelas 3 noticias abertas sem paywall ({c['C2']})")
    rx = dict(c)
    rx["_noticias"] = [dict(n, paywall_provavel=1) for n in c["_noticias"]]
    checa(avaliar(rx)["C2"] == "nao_paywall_nas_noticias", "R11: noticias abertas com paywall")
    rx["_noticias"] = c["_noticias"][:1]
    checa(avaliar(rx)["C2"] not in ("sim_por_noticias", "sim"), "R11: uma noticia so nao basta")
    with contextlib.redirect_stdout(io.StringIO()):
        tcpt2 = executar([{"host": "cpt.com.br", "decisao": "diagnostico", "evidencia_1": "", "evidencia_2": ""}], casador, ua,
                         web, rel.dormir, rel, None, 1, ())
    u1 = [a["url"] for a in tcpt["amostra_urls"] if a["metodo"] == "api_amostra:noticias" and a["conta"]]
    u2 = [a["url"] for a in tcpt2["amostra_urls"] if a["metodo"] == "api_amostra:noticias" and a["conta"]]
    ids = [int(u.rstrip("/").rsplit("-", 1)[-1]) for u in u1]
    checa(u1 == u2 and len(u1) == MAX_AMOSTRA_URLS and any(i >= 400 for i in ids) and any(i < 60 for i in ids),
          "R10: amostra sorteada, reproduzivel e espalhada pelas paginas")
    am = tcpt["amostra_urls"]
    checa(sum(1 for a in am if a["metodo"] == "api_tax" and a["conta"] == 0) == 10 and
          sum(1 for a in am if a["metodo"] == "api_amostra:noticias" and a["conta"] == 1) == MAX_AMOSTRA_URLS,
          "R8: amostra de enderecos contados e nao contados")
    s5, _ = sondar_antigos([{"host": "antigo.velho.com.br", "evidencia_1": "https://antigo.velho.com.br/artigos/fii-artigo-que-sumiu-de-vez/",
                             "evidencia_2": ""}], ua, web, rel.dormir, rel)
    checa(s5[0]["historico_no_dominio_atual"] == "nao_redireciona_para_outra_pagina", f"R5: {s5[0]['historico_no_dominio_atual']}")
    checa(ant["evidencia_1"]["historico_no_dominio_atual"] == "sim", "R5: mesmo artigo no dominio novo continua sim")
    # R4: detalhes da previa
    det = texto_detalhes(tdados)
    checa("--- dados.com.br" in det and "home_editorial" in det and "nao sao noticia (dados, tag) 3" in det and
          "DNS ok)" in det, "R4: detalhes por host (com o DNS, F2)")
    # entradas, previa e publicacao num projeto sintetico
    with tempfile.TemporaryDirectory() as td:
        raiz = Path(td)
        (raiz / "config").mkdir()
        (raiz / "documentacao/cd07b_A_triagem").mkdir(parents=True)
        tri = raiz / TRIAGEM_PADRAO
        import csv
        with tri.open("w", encoding="utf-8-sig", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=["host", "decisao", "evidencia_1", "evidencia_2"])
            wr.writeheader()
            wr.writerows(_hosts_teste() + [{"host": "fora.com.br", "decisao": "exclui", "evidencia_1": "", "evidencia_2": ""}])
        sha_t = sha256_arquivo(tri)
        (raiz / CONFIG_PADRAO).write_text('contato: ""\n', encoding="utf-8")

        def ns(write: bool, hosts: str = "", saida: str = SAIDA_PADRAO) -> argparse.Namespace:
            return argparse.Namespace(raiz=str(raiz), triagem=TRIAGEM_PADRAO, config=CONFIG_PADRAO, cd01=CD01_PADRAO,
                                      output_dir=saida, write=write, hosts=hosts, trabalhadores=1)
        for desc, kw, cfg in (("sem contato", {}, 'contato: ""\n'),
                              ("sha da triagem errado", {"sha_triagem": "0" * 64}, "contato: <e-mail removido>\n"),
                              ("contagem da triagem errada", {"n_triagem": 117}, "contato: <e-mail removido>\n")):
            (raiz / CONFIG_PADRAO).write_text(cfg, encoding="utf-8")
            r2 = _Relogio()
            w2 = _Web(_rotas_teste(), r2)
            kw = dict({"sha_triagem": sha_t, "n_triagem": 8}, **kw)
            try:
                executar_diagnosticar(ns(True), abrir=w2, dormir=r2.dormir, relogio=r2, casador=casador, **kw)
                raise AssertionError(f"{desc}: deveria parar")
            except SystemExit as e:
                checa(not w2.chamadas and not (raiz / SAIDA_PADRAO).exists(), f"{desc}: para sem nenhum pedido ({e})")
        r3 = _Relogio()
        w3 = _Web(_rotas_teste(), r3)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            executar_diagnosticar(ns(False, "wpsite.com.br,republica.com.br"), abrir=w3, dormir=r3.dormir, relogio=r3,
                                  sha_triagem=sha_t, n_triagem=8, casador=casador)
        checa("PREVIA (nada gravado)" in buf.getvalue(), "previa anunciada")
        checa(not (raiz / "diagnosticos").exists(), "previa nao grava nada no projeto")
        checa({urllib.parse.urlsplit(u).hostname for u in w3.urls()} <= {"wpsite.com.br", "republica.com.br"}, "previa so nos hosts pedidos")
        try:
            executar_diagnosticar(ns(False, "naoesta.com.br"), abrir=w3, dormir=r3.dormir, relogio=r3, sha_triagem=sha_t,
                                  n_triagem=8, casador=casador)
            raise AssertionError("host fora da lista deveria parar")
        except SystemExit:
            checa(True, "previa recusa host fora da lista")
        # F3 (revisao 1.0.4): repeticao documentada de alguns hosts
        r5 = _Relogio()
        w5 = _Web(_rotas_teste(), r5)
        try:
            executar_diagnosticar(ns(True, "wpsite.com.br,morto.com.br"), abrir=w5, dormir=r5.dormir, relogio=r5,
                                  sha_triagem=sha_t, n_triagem=8, casador=casador)
            raise AssertionError("--write --hosts na pasta padrao deveria parar")
        except SystemExit as e:
            checa("--output-dir proprio" in str(e) and not w5.chamadas and not (raiz / "diagnosticos").exists(),
                  "F3: repeticao recusada na pasta padrao, sem nenhum pedido")
        rep_dir = "diagnosticos/cd07b_r4_v1_repeticao"
        with contextlib.redirect_stdout(io.StringIO()):
            rc5 = executar_diagnosticar(ns(True, "wpsite.com.br,morto.com.br", rep_dir), abrir=w5, dormir=r5.dormir, relogio=r5,
                                        sha_triagem=sha_t, n_triagem=8, casador=casador)
        man5 = json.loads((raiz / rep_dir / NOME_MANIFESTO).read_text(encoding="utf-8"))
        hs5 = list(csv.DictReader(io.StringIO((raiz / rep_dir / "diag_r4_hosts.csv").read_text(encoding="utf-8-sig"))))
        checa(rc5 == 0 and man5["modo"] == "repeticao_parcial" and man5["hosts_escolhidos"] == ["morto.com.br", "wpsite.com.br"]
              and man5["n_hosts"] == 2 and man5["revisao_script"] == "1.0.4" and len(hs5) == 2 and not (raiz / SAIDA_PADRAO).exists()
              and {urllib.parse.urlsplit(u).hostname for u in w5.urls()} <= {"wpsite.com.br", "morto.com.br"},
              "F3: repeticao publicada em pasta propria, com modo e hosts no manifesto")
        checa({h["host"]: h["C5"] for h in hs5}["morto.com.br"] == "host_inexistente" and "dns" in hs5[0],
              "F3: tabela da repeticao com a coluna dns")
        r4 = _Relogio()
        w4 = _Web(_rotas_teste(), r4)
        with contextlib.redirect_stdout(io.StringIO()):
            rc = executar_diagnosticar(ns(True), abrir=w4, dormir=r4.dormir, relogio=r4, sha_triagem=sha_t, n_triagem=8,
                                       casador=casador)
        pub = raiz / SAIDA_PADRAO
        man = json.loads((pub / NOME_MANIFESTO).read_text(encoding="utf-8"))
        checa(rc == 0 and man["n_hosts"] == 8 and len(man["outputs_sha256"]) >= 10 and man["modo"] == "completo",
              "publicacao com manifesto")
        for nome, sha in man["outputs_sha256"].items():
            checa(sha256_arquivo(pub / nome) == sha, f"sha256 de {nome}")
        checa(any(k.startswith("warc/") and k.endswith(".warc.gz") for k in man["outputs_sha256"]), "WARC no manifesto")
        sem_warc = [p for p in pub.rglob("*") if p.is_file() and "warc" not in p.parts]
        checa(all(b"<e-mail removido>" not in p.read_bytes() for p in sem_warc) and man["contato_sha256"],
              "contato so no WARC (pedidos); fora das tabelas, do resumo e do manifesto")
        checa(not list(pub.parent.glob(".cd07b_r4_tmp_*")), "pasta temporaria removida")
        try:
            executar_diagnosticar(ns(True), abrir=w4, dormir=r4.dormir, relogio=r4, sha_triagem=sha_t, n_triagem=8, casador=casador)
            raise AssertionError("sobrescrita deveria parar")
        except SystemExit as e:
            checa("sem sobrescrita" in str(e), "recusa sobrescrever")
        checa((pub / "diag_r4_amostra_urls.csv").exists(), "R8: tabela de amostra de enderecos publicada")
        hs = list(csv.DictReader(io.StringIO((pub / "diag_r4_hosts.csv").read_text(encoding="utf-8-sig"))))
        checa(len(hs) == 8 and {"C2", "C3", "C5", "C6", "C7", "C8"} <= set(hs[0]), "tabela de hosts com os criterios")
    # entradas reais, se estiverem no projeto
    tri_real = raiz_projeto / TRIAGEM_PADRAO
    if tri_real.exists():
        diag, _ = ler_triagem(tri_real)
        nomes = {d["host"] for d in diag}
        checa(set(PREVIA_HOSTS) <= nomes and set(DOMINIOS_ANTIGOS) <= nomes, "hosts da previa e dominios antigos na triagem")
        print(f"triagem real: {len(diag)} hosts ao diagnostico; sha256 confere; {len(agrupar(list(nomes)))} grupos")
    if (raiz_projeto / CD01_PADRAO / "cd01_manifesto.json").exists():
        cd01 = M.ler_cd01(raiz_projeto, CD01_PADRAO)
        checa(len(cd01["tickers"]) == N_TICKERS_U0, "CD01 real com 346 tickers")
        print(f"CD01 real: {len(cd01['tickers'])} tickers")
    print(f"SELF-TEST OK: {n[0]} verificacoes")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--coletor", default="", help=f"caminho do {COLETOR_NOME} (padrao: mesma pasta deste script)")
    sub = ap.add_subparsers(dest="cmd")
    d = sub.add_parser("diagnosticar")
    d.add_argument("--write", action="store_true")
    d.add_argument("--hosts", default="", help="hosts separados por virgula; na previa (padrao: " + ",".join(PREVIA_HOSTS) + ") ou, com --write e "
                   "--output-dir proprio, numa repeticao documentada (F3)")
    d.add_argument("--trabalhadores", type=int, default=TRABALHADORES_PADRAO)
    d.add_argument("--raiz", default=".")
    d.add_argument("--triagem", default=TRIAGEM_PADRAO)
    d.add_argument("--config", default=CONFIG_PADRAO)
    d.add_argument("--cd01", default=CD01_PADRAO)
    d.add_argument("--output-dir", default=SAIDA_PADRAO)
    a = ap.parse_args()
    carregar_coletor(Path(a.coletor) if a.coletor else None)
    if a.self_test:
        return _self_test(Path(".").resolve())
    if a.cmd == "diagnosticar":
        return executar_diagnosticar(a)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
