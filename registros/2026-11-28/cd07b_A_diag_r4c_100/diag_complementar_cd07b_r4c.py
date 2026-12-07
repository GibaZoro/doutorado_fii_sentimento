#!/usr/bin/env python3
"""CD07b-A - diagnostico complementar (D1a) dos 22 sites aguardando classificacao. Revisao 1.0.0. Rodada unica.

Aprovacoes: D1a como recomendada na lista provisoria (regras fixadas antes) e E1 ("ok", 28/11/2026 10h04): os 22 sites
passam por UMA rodada, sem correcoes depois; quem continuar sem contagem sai como "nao recuperado" (C6); o que passar
vira a lista v1.1. Este script so coleta as evidencias; a decisao e aplicada depois, com as regras C7, F4 e F6.

Usa como bibliotecas, com sha256 conferido:
  - o coletor da CD07b 1.1.0 (scripts/cd07b_coletar_portais.py): pedidos com robots.txt, Retry-After, paradas e WARC;
  - o diagnostico r4 1.0.4 (scripts/diag_candidatos_cd07b_r4.py): sessao por host, ritmo de 6 s por grupo, DNS (F2),
    conversao de IRI (F1), regras de contagem R1, R6, R9 e R10, leitura de noticias e de secoes.
Regras da D1a (fixadas antes da rodada):
  - ate 200 pedidos por host e 6 s entre pedidos do mesmo grupo de hosts; robots.txt respeitado;
  - sitemaps: os declarados no robots.txt (ate 10) e uma lista fixa de nomes; indice aninhado ate 2 niveis; ate 50 filhos
    (os com termo de FII e uma amostra espacada dos de posts); cada filho e pedido como esta no indice (o r4 tirava o
    parametro outputType ao normalizar o endereco, e os sitemaps Arc XP davam 404); a contagem segue a regra do r4
    (R1, R9, janela ou sem data), sem repetir URL entre arquivos;
  - filho de sitemap com data no endereco (ano-mes ou ano-mes-dia) fora da janela do painel fica de fora, como os sitemaps
    mensais na F2a do coletor;
  - contagem exata pela API quando couber (clicagoias; fiibrasil.com pela categoria); fiibrasil.com.br pela listagem;
  - amostra de ate 30 itens de FII (trademarketbrasil, investidorinstitucional; neste, so contam as noticias abertas);
  - 3 noticias abertas no acionista e no statusinvest (C2 e C6);
  - diagnostico padrao do r4 no traders.com.br (destino do tc.com.br); valor.com.br segue o valor.globo.com (F5).

Uso (raiz do projeto, .venv_gilberto ativo):
  python scripts/diag_complementar_cd07b_r4c.py --self-test
  python scripts/diag_complementar_cd07b_r4c.py diagnosticar                  # previa: ate 12 pedidos por host, nada gravado
  python scripts/diag_complementar_cd07b_r4c.py diagnosticar --write          # rodada unica, publicada em pasta nova
Opcoes: --hosts h1,h2 (so na previa)  --lista  --r4  --config  --cd01  --output-dir  --trabalhadores 6
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import io
import json
import math
import os
import platform
import random
import re
import sys
import tempfile
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from types import ModuleType
from typing import Any, Callable

VERSAO = "CD07b_A_diag_r4c"
REVISAO_SCRIPT = "1.0.0"
SHA_COLETOR = "062a3fb4db6e9e891f139290f86d5503f37ff30d9c650501eadca626abc5eab8"     # CD07b 1.1.0
SHA_R4 = "afec14ea7f743d4b54d2efccfe624e5b4bb0d28401a8c80caf9463321fddfc93"          # r4 1.0.4
SHA_LISTA = "129812d5720c9af82f2428c508a410312ae55193beb08975aba1fe39f1570f03"       # lista de fontes v1
SHA_MANIFESTO_R4 = "4bba66b926bc1644a70f3bcf69085891072cfe9e47868f5a485eeb846541817d"  # diagnosticos/cd07b_r4_v1
TABELAS_R4 = ("diag_r4_hosts.csv", "diag_r4_capturas.csv", "diag_r4_amostra_urls.csv")
LISTA_PADRAO = "registry/cd07b_descoberta_v1/cd07b_lista_fontes_v1.yaml"
R4_PADRAO = "diagnosticos/cd07b_r4_v1"
CONFIG_PADRAO = "config/cd07b_fontes.yaml"
CD01_PADRAO = "data/text_corpus/registry/cd01_v1"
SAIDA_PADRAO = "diagnosticos/cd07b_r4c_v1"
NOME_MANIFESTO = "cd07b_r4c_manifesto.json"

MAX_PEDIDOS_D1A = 200
MAX_PEDIDOS_PREVIA = 12
MAX_FILHOS_D1A = 50
MAX_DECLARADOS_D1A = 10
LISTA_FIXA = ("/sitemap.xml", "/sitemap_index.xml", "/sitemap-index.xml", "/wp-sitemap.xml", "/news-sitemap.xml",
              "/sitemap-news.xml", "/post-sitemap.xml")
NETOS_POR_INDICE = 3              # indice aninhado (nivel 2): ate 3 arquivos espacados
MAX_PAGINAS_EXATA = 120           # API ou listagem lida inteira ate 120 paginas
ALVO_AMOSTRA = 30                 # itens de FII na amostra
MAX_PAGINAS_AMOSTRA = 60
N_NOTICIAS_D1A = 3
SEMENTE = 20261128
TRABALHADORES_PADRAO = 6
Z95 = 1.959963984540054
RE_DATA_FILHO = re.compile(r"(?<!\d)((?:19|20)\d{2})[-/](0[1-9]|1[0-2])(?:[-/](0[1-9]|[12]\d|3[01]))?(?!\d)")
JANELA_MES = ((2010, 1), (2026, 8))

PLANOS = {
    **{h: ("sitemaps", {}) for h in ("bloomberglinea.com.br", "caminhoparariqueza.com.br", "capitalaberto.com.br",
                                     "correio.rac.com.br", "economia.estadao.com.br", "folha.uol.com.br",
                                     "inteligenciafinanceira.com.br", "investidor10.com.br", "uqbar.com.br", "valor.globo.com",
                                     "valorinveste.globo.com", "istoedinheiro.com.br", "cnnbrasil.com.br")},
    "clicagoias.com.br": ("api_tipo_exata", {"rota": "wp/v2/posts"}),
    "fiibrasil.com": ("api_categoria_exata", {}),
    "fiibrasil.com.br": ("listagem_exata", {}),
    "trademarketbrasil.com.br": ("api_amostra30", {"rota": "wp/v2/posts", "abrir": False}),
    "investidorinstitucional.com.br": ("api_amostra30", {"rota": "wp/v2/posts", "abrir": True}),
    "acionista.com.br": ("noticias3", {}),
    "statusinvest.com.br": ("noticias3", {}),
    "tc.com.br": ("r4", {"host": "traders.com.br"}),
    "valor.com.br": ("segue", {"host": "valor.globo.com"}),
}

M: ModuleType | None = None       # coletor 1.1.0
R4: ModuleType | None = None      # diagnostico r4 1.0.4


# ----------------------------------------------------------------- utilitarios

def sha256_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def agora_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _importar(caminho: Path, nome: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(nome, caminho)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[nome] = mod
    spec.loader.exec_module(mod)
    return mod


def carregar(pasta_scripts: Path, sha_coletor: str = SHA_COLETOR, sha_r4: str = SHA_R4) -> tuple[ModuleType, ModuleType]:
    """Importa o coletor 1.1.0 e o r4 1.0.4, com sha256 conferido; o r4 passa a usar o coletor 1.1.0."""
    global M, R4
    pc, pr = pasta_scripts / "cd07b_coletar_portais.py", pasta_scripts / "diag_candidatos_cd07b_r4.py"
    for p, sha, nome in ((pc, sha_coletor, "coletor CD07b 1.1.0"), (pr, sha_r4, "diagnostico r4 1.0.4")):
        if not p.exists():
            raise SystemExit(f"ERRO: {nome} ausente: {p}. Nada foi pedido.")
        h = sha256_arquivo(p)
        if h != sha:
            raise SystemExit(f"ERRO: sha256 de {p.name} e {h}; esperado {sha} ({nome}). Nada foi pedido.")
    M = _importar(pc, "cd07b_coletar_portais")
    if getattr(M, "REVISAO_SCRIPT", "") != "1.1.0":
        raise SystemExit("ERRO: o coletor importado nao e a revisao 1.1.0")
    R4 = _importar(pr, "diag_candidatos_cd07b_r4")
    if getattr(R4, "REVISAO_SCRIPT", "") != "1.0.4":
        raise SystemExit("ERRO: o diagnostico importado nao e a revisao 1.0.4")
    R4.M = M
    R4.MAX_FILHOS_SITEMAP = MAX_FILHOS_D1A          # D1a: ate 50 filhos
    R4.MAX_PEDIDOS_HOST = MAX_PEDIDOS_D1A           # D1a: ate 200 pedidos por host
    return M, R4


def wilson(k: int, n: int) -> tuple[float, float]:
    if n <= 0:
        return 0.0, 0.0
    p, z2 = k / n, Z95 * Z95
    d = 1 + z2 / n
    c = (p + z2 / (2 * n)) / d
    m = Z95 * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / d
    return max(0.0, c - m), min(1.0, c + m)


def espacados(n_total: int, k: int) -> list[int]:
    """k indices de 0 a n_total-1, espacados por igual (inclui o primeiro e o ultimo)."""
    if n_total <= 0 or k <= 0:
        return []
    if k >= n_total:
        return list(range(n_total))
    if k == 1:
        return [0]
    return sorted({round(i * (n_total - 1) / (k - 1)) for i in range(k)})


def ordem_bissecao(n_paginas: int) -> list[int]:
    """Paginas 1..n numa ordem que cobre a janela por igual a cada passo: 1, n, meio, quartos, ..."""
    if n_paginas <= 0:
        return []
    ordem, vistos = [], set()

    def add(p: int) -> None:
        if 1 <= p <= n_paginas and p not in vistos:
            vistos.add(p)
            ordem.append(p)
    add(1)
    add(n_paginas)
    passo = 2
    while len(ordem) < n_paginas:
        for i in range(1, passo, 2):
            add(round(1 + i * (n_paginas - 1) / passo))
        passo *= 2
        if passo > 4 * n_paginas:
            for p in range(1, n_paginas + 1):
                add(p)
    return ordem


# ----------------------------------------------------------------- entradas

def ler_entradas(raiz: Path, lista_rel: str, r4_rel: str, sha_lista: str = SHA_LISTA,
                 sha_manifesto: str = SHA_MANIFESTO_R4) -> dict:
    import yaml
    p_lista = raiz / lista_rel
    if not p_lista.exists():
        raise SystemExit(f"ERRO: lista de fontes v1 ausente: {p_lista}. Nada foi pedido.")
    if sha256_arquivo(p_lista) != sha_lista:
        raise SystemExit(f"ERRO: sha256 da lista de fontes v1 nao confere ({p_lista}). Nada foi pedido.")
    lista = yaml.safe_load(p_lista.read_text(encoding="utf-8"))
    aguardando = {x["host"]: x for x in lista.get("aguardando_classificacao") or []}
    if set(aguardando) != set(PLANOS):
        raise SystemExit(f"ERRO: os sites aguardando na lista nao sao os 22 do plano: {sorted(set(aguardando) ^ set(PLANOS))}")
    pasta = raiz / r4_rel
    p_man = pasta / "cd07b_r4_manifesto.json"
    if not p_man.exists() or sha256_arquivo(p_man) != sha_manifesto:
        raise SystemExit(f"ERRO: manifesto do r4 ausente ou com sha256 diferente: {p_man}. Nada foi pedido.")
    saidas = json.loads(p_man.read_text(encoding="utf-8")).get("outputs_sha256") or {}
    shas = {"lista_v1": sha_lista, "manifesto_r4": sha_manifesto}
    tabelas = {}
    for nome in TABELAS_R4:
        p = pasta / nome
        chave = next((k for k in saidas if k == nome or k.endswith("/" + nome)), None)
        if not p.exists() or chave is None or sha256_arquivo(p) != saidas[chave]:
            raise SystemExit(f"ERRO: {nome} ausente ou diferente do manifesto do r4. Nada foi pedido.")
        shas[nome] = saidas[chave]
        with open(p, encoding="utf-8-sig", newline="") as f:
            tabelas[nome] = list(csv.DictReader(f))
    hosts = {r["host"]: r for r in tabelas["diag_r4_hosts.csv"] if r["host"] in PLANOS}
    cats: dict[str, list[str]] = {}
    for c in tabelas["diag_r4_capturas.csv"]:
        u = urllib.parse.urlsplit(c.get("url", ""))
        if c.get("tipo") == "api_posts" and "categories" in urllib.parse.parse_qs(u.query):
            h = next((x for x in PLANOS if u.hostname in (x, "www." + x)), None)
            if h:
                for i in urllib.parse.parse_qs(u.query)["categories"][0].split(","):
                    if i.isdigit() and i not in cats.setdefault(h, []):
                        cats[h].append(i)
    amostra: dict[str, list[str]] = {}
    for a in tabelas["diag_r4_amostra_urls.csv"]:
        if a["host"] in PLANOS and a.get("conta") == "1" and a.get("url"):
            amostra.setdefault(a["host"], []).append(a["url"])
    return {"aguardando": aguardando, "hosts": hosts, "categorias": cats, "amostra": amostra, "shas": shas}


# ----------------------------------------------------------------- planos

def _ler_sm(s, res: dict, url: str, nivel: str, origem: str) -> tuple[str, list[dict]]:
    r, cap = s.pedir(url, "sitemap")            # sem canonizar: mantem parametros como outputType=xml (D1a)
    linha = {"host": res["host"], "url": url, "origem": origem, "nivel": nivel, "status": "", "tipo": "", "n_entradas": 0,
             "n_fii": 0}
    tipo, regs = "", []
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
    res["_sitemaps"].append(linha)
    return tipo, regs


def filho_na_janela(url: str) -> bool:
    """Filho com data no endereco (ano-mes ou ano-mes-dia, com '-' ou '/') so entra se o mes estiver na janela."""
    m = RE_DATA_FILHO.search(urllib.parse.unquote(url))
    if not m:
        return True
    return JANELA_MES[0] <= (int(m.group(1)), int(m.group(2))) <= JANELA_MES[1]


def _contar(res: dict, regs: list[dict], casador, nome: str, vistos: set) -> int:
    """Regra do r4 (_contar_urlset: R1, R9, janela ou sem data), sem repetir URL entre arquivos."""
    novos = []
    for g in regs:
        u = M.canonizar(g.get("loc", ""))
        if u and u not in vistos:
            vistos.add(u)
            novos.append(g)
    n = R4._contar_urlset(res, novos, casador, nome)
    if res["_sitemaps"] and res["_sitemaps"][-1]["url"] == nome:
        res["_sitemaps"][-1]["n_fii"] = n
    return n


def plano_sitemaps(s, res: dict, casador, opc: dict) -> None:
    base = res["base"]
    col = s.coletor(res["host_usado"])
    declarados = list(dict.fromkeys(col.sitemaps_robots))[:MAX_DECLARADOS_D1A]
    res["sitemaps_declarados"] = len(col.sitemaps_robots)
    candidatos = [(u, "robots") for u in declarados] + [(base + n, "lista_fixa") for n in LISTA_FIXA if base + n not in declarados]
    vistos_url: set[str] = set()
    vistos_sm: set[str] = set()
    filhos: list[str] = []
    direto, achou_urlset = 0, False
    for u, origem in candidatos:
        if u in vistos_sm:
            continue
        vistos_sm.add(u)
        tipo, regs = _ler_sm(s, res, u, "indice", origem)
        if tipo == "sitemapindex":
            filhos += [x["loc"] for x in regs if x["loc"] not in vistos_sm and x["loc"] not in filhos]
        elif tipo == "urlset":
            achou_urlset = True
            direto += _contar(res, regs, casador, u, vistos_url)
        if s.parado():
            break
    res["sitemap_status"] = "|".join(x["status"] or "?" for x in res["_sitemaps"] if x["nivel"] == "indice")
    filhos = [u for u in filhos if u not in vistos_sm]
    res["sitemap_filhos_total"] = len(filhos)
    fora = [u for u in filhos if not filho_na_janela(u)]
    res["sitemap_filhos_fora_janela"] = len(fora)
    filhos = [u for u in filhos if filho_na_janela(u)]
    fii, amostra, posts = R4.escolher_filhos_r4(filhos)
    res["sitemap_filhos_posts"] = len(posts)
    soma_fii = soma_am = lidos_am = 0
    aninhado_amostrado = False
    for u, papel in [(x, "filho_fii") for x in fii] + [(x, "filho_amostra") for x in amostra]:
        if s.n_pedidos >= R4.MAX_PEDIDOS_HOST or s.parado():
            break
        tipo, regs = _ler_sm(s, res, u, "filho", papel)
        if tipo == "urlset":
            n = _contar(res, regs, casador, u, vistos_url)
        elif tipo == "sitemapindex":                                       # nivel 2
            netos = [x["loc"] for x in regs]
            f2, _a2, p2 = R4.escolher_filhos_r4(netos)
            alvo = f2[:NETOS_POR_INDICE] + [p2[i] for i in espacados(len(p2), NETOS_POR_INDICE)]
            soma_n, lidos_n = 0, 0
            for w in alvo:
                if s.n_pedidos >= R4.MAX_PEDIDOS_HOST or s.parado():
                    break
                t2, regs2 = _ler_sm(s, res, w, "neto", "neto_" + papel)
                if t2 == "urlset":
                    soma_n += _contar(res, regs2, casador, w, vistos_url)
                    lidos_n += 1
            universo = len(f2) + len(p2)
            if lidos_n < universo:
                aninhado_amostrado = True
            n = round(soma_n / lidos_n * universo) if lidos_n else 0
            if not lidos_n:
                continue
        else:
            continue
        res["sitemap_filhos_lidos"] += 1
        if papel == "filho_fii":
            soma_fii += n
        else:
            soma_am += n
            lidos_am += 1
    if amostra and lidos_am == len(posts) and not aninhado_amostrado:
        res["sitemap_exato"], res["sitemap_metodo"] = direto + soma_fii + soma_am, "exato_filhos"
    elif lidos_am:
        res["sitemap_exato"] = (direto + soma_fii) if (fii or direto) else None
        res["sitemap_estimado"] = round(direto + soma_fii + soma_am / lidos_am * len(posts))
        res["sitemap_metodo"] = f"amostra_{lidos_am}_de_{len(posts)}" + ("_aninhado" if aninhado_amostrado else "")
    elif fii or (achou_urlset and not filhos):
        res["sitemap_exato"] = direto + soma_fii
        res["sitemap_metodo"] = "exato_urlset" if not fii else "so_filhos_fii"
    res["mais_antigo_janela"] = res.get("sitemap_mais_antigo", "")
    if res.get("sitemap_exato") is not None and not res.get("sitemap_estimado"):
        res["contagem"], res["n_c7_d1a"] = "exata", res["sitemap_exato"]
    elif res.get("sitemap_estimado") is not None:
        res["contagem"], res["n_c7_d1a"] = "estimativa", res["sitemap_estimado"]
    res["metodo"] = "sitemap_" + (res["sitemap_metodo"] or "sem_contagem")


def _url_api(res: dict, rota: str, pagina: int, extra: dict | None = None) -> str:
    return R4.montar_url_api(res["api_raiz"], rota, {**(extra or {}), "after": R4.API_DEPOIS, "before": R4.API_ANTES,
                                                    "orderby": "date", "order": "desc", "per_page": 100,
                                                    "_fields": R4.CAMPOS_POSTS, "page": int(pagina)})


def _pagina_api(s, res: dict, rota: str, pagina: int, extra: dict | None, origem: str):
    r, cap = s.pedir(_url_api(res, rota, pagina, extra), "api_d1a", aceitar=M.ACEITAR_JSON)
    d = R4._json(r) if r is not None and r.status == 200 else None
    if not isinstance(d, list):
        return None, None, None, ((cap or {}).get("motivo", "") if r is None else f"http_{r.status}")
    itens = [R4._item_post(p, origem) for p in d if isinstance(p, dict)]
    return itens, R4._int_cab(r, "X-WP-Total"), R4._int_cab(r, "X-WP-TotalPages"), ""


def _e_fii(i: dict, casador) -> bool:
    return bool(M.termo_fii(i["titulo"]) or casador.tickers(i["titulo"]) or M.relevante_url(i["url"], casador))


def _ler_tudo(s, res: dict, rota: str, extra: dict | None, origem: str, conta: Callable[[dict], bool]) -> None:
    itens, total, paginas, erro = _pagina_api(s, res, rota, 1, extra, origem)
    if itens is None:
        res["observacao"] += f"; API: {erro}"
        res["metodo"] = f"{origem}_sem_resposta"
        return
    total = total if total is not None else len(itens)
    paginas = paginas or 1
    res["total_base"] = total
    if paginas > MAX_PAGINAS_EXATA:
        res["observacao"] += f"; {paginas} paginas, acima de {MAX_PAGINAS_EXATA}: sem contagem exata"
        res["metodo"] = f"{origem}_paginas_demais"
        return
    lidas, todos = 1, list(itens)
    for p in range(2, paginas + 1):
        if s.n_pedidos >= R4.MAX_PEDIDOS_HOST or s.parado():
            break
        it2, _t, _p, erro = _pagina_api(s, res, rota, p, extra, origem)
        if it2 is None:
            res["observacao"] += f"; pagina {p}: {erro}"
            break
        todos += it2
        lidas += 1
    vistos, k = set(), 0
    for i in todos:
        if i["url"] in vistos:
            continue
        vistos.add(i["url"])
        c = conta(i)
        k += int(c)
        R4._amostra(res, origem, i, int(c))
        if c and i["data_iso_utc"] and R4.na_janela_iso(i["data_iso_utc"]) == "dentro" and \
                (not res["mais_antigo_janela"] or i["data_iso_utc"] < res["mais_antigo_janela"]):
            res["mais_antigo_janela"] = i["data_iso_utc"]
    res.update(k_fii=k, n_lidos=len(vistos), paginas_lidas=lidas, paginas_total=paginas)
    if lidas == paginas:
        res["contagem"], res["n_c7_d1a"], res["metodo"] = "exata", k, f"{origem}_exata"
    else:
        res["contagem"], res["n_c7_d1a"] = "estimativa", round(total * k / len(vistos)) if vistos else 0
        res["metodo"] = f"{origem}_parcial_{lidas}_de_{paginas}"


def plano_api_tipo_exata(s, res: dict, casador, opc: dict) -> None:
    _ler_tudo(s, res, opc["rota"], None, "api_exata",
              lambda i: _e_fii(i, casador) and R4.parece_artigo(i["url"], res["grupo"]))


def plano_api_categoria_exata(s, res: dict, casador, opc: dict) -> None:
    ids = opc.get("categorias") or []
    if not ids:
        res["observacao"] += "; sem ids de categoria nos pedidos do r4"
        res["metodo"] = "api_categoria_sem_ids"
        return
    res["observacao"] += f"; categorias {','.join(ids)}"
    _ler_tudo(s, res, "wp/v2/posts", {"categories": ",".join(ids)}, "api_categoria",
              lambda i: R4.parece_artigo(i["url"], res["grupo"]))


def _url_pagina(secao: str, n: int, modelo: str) -> str:
    if modelo == "page":
        return secao.rstrip("/") + f"/page/{n}/"
    sep = "&" if "?" in secao else "?"
    return f"{secao}{sep}{modelo}={n}"


def plano_listagem_exata(s, res: dict, casador, opc: dict) -> None:
    secao = opc.get("secao") or ""
    if not secao:
        res["metodo"] = "listagem_sem_secao"
        return
    r, cap = s.pedir(secao, "secao")
    if r is None or r.status != 200:
        res["metodo"] = "listagem_sem_resposta"
        res["observacao"] += "; secao: " + ((cap or {}).get("motivo", "") if r is None else f"http_{r.status}")
        return
    a = R4.analisar_secao(r.corpo, secao, res["grupo"])
    itens = {i["url"]: i["titulo"] for i in a["itens"]}
    maxp = a["max_pagina"] or 1
    res["secao_url"], res["secao_paginas"] = secao, maxp
    if maxp > MAX_PAGINAS_EXATA:
        res["metodo"] = "listagem_paginas_demais"
        return
    modelo, lidas = "page", 1
    for n in range(2, maxp + 1):
        if s.n_pedidos >= R4.MAX_PEDIDOS_HOST or s.parado():
            break
        u = _url_pagina(secao, n, modelo)
        r2, _c = s.pedir(u, "secao")
        if (r2 is None or r2.status != 200) and n == 2:
            for alt in ("page", "paged", "pagina"):
                u = _url_pagina(secao, n, alt) if alt != "page" else u
                if alt == "page":
                    continue
                r2, _c = s.pedir(u, "secao")
                if r2 is not None and r2.status == 200:
                    modelo = alt
                    break
        if r2 is None or r2.status != 200:
            res["observacao"] += f"; pagina {n}: " + ("sem_resposta" if r2 is None else f"http_{r2.status}")
            break
        for i in R4.analisar_secao(r2.corpo, u, res["grupo"])["itens"]:
            itens.setdefault(i["url"], i["titulo"])
        lidas += 1
    for u, t in itens.items():
        R4._amostra(res, "listagem", {"url": u, "titulo": t}, 1)
    res.update(k_fii=len(itens), paginas_lidas=lidas, paginas_total=maxp)
    if lidas == maxp:
        res["contagem"], res["n_c7_d1a"], res["metodo"] = "exata", len(itens), "listagem_exata"
    else:
        res["contagem"], res["n_c7_d1a"] = "estimativa", round(len(itens) / lidas * maxp)
        res["metodo"] = f"listagem_parcial_{lidas}_de_{maxp}"


def _abrir(s, res: dict, url: str, origem: str) -> dict | None:
    r, cap = s.pedir(url, "noticia")
    linha = {"host": res["host"], "url": url, "origem_item": origem, "status": "", "url_final": (cap or {}).get("url", url),
             "bytes": 0, "titulo_pagina": "", "data_bruta": "", "origem_data": "", "data_iso_utc": "",
             "ld_isAccessibleForFree": "", "sinais_paywall": "", "chars_paragrafos": 0, "paywall_provavel": ""}
    if r is None:
        linha["status"] = (cap or {}).get("motivo", "") or "sem_resposta"
    else:
        linha["status"], linha["bytes"] = str(r.status), len(r.corpo)
        if r.status == 200 and M._parece_html(r):
            linha.update(R4.analisar_noticia(r.corpo))
    res["_noticias"].append(linha)
    if linha["status"] == "200" and linha["paywall_provavel"] != "":
        res["noticias_lidas"] += 1
        res["noticias_paywall"] += int(linha["paywall_provavel"])
        if linha["data_iso_utc"]:
            res["noticias_com_data"] += 1
            if R4.na_janela_iso(linha["data_iso_utc"]) == "dentro" and \
                    (not res["mais_antigo_janela"] or linha["data_iso_utc"] < res["mais_antigo_janela"]):
                res["mais_antigo_janela"] = linha["data_iso_utc"]
        return linha
    return None


def plano_api_amostra30(s, res: dict, casador, opc: dict) -> None:
    rota = opc["rota"]
    itens, total, paginas, erro = _pagina_api(s, res, rota, 1, None, "api_amostra30")
    if itens is None:
        res["metodo"], res["observacao"] = "api_amostra30_sem_resposta", res["observacao"] + f"; API: {erro}"
        return
    total = total if total is not None else len(itens)
    paginas = paginas or 1
    lidos: dict[str, dict] = {i["url"]: i for i in itens}
    lidas = [1]
    conta = lambda i: _e_fii(i, casador) and R4.parece_artigo(i["url"], res["grupo"])
    for p in ordem_bissecao(paginas)[1:]:
        if sum(conta(i) for i in lidos.values()) >= ALVO_AMOSTRA or len(lidas) >= MAX_PAGINAS_AMOSTRA:
            break
        if s.n_pedidos >= R4.MAX_PEDIDOS_HOST or s.parado():
            break
        it2, _t, _p, erro = _pagina_api(s, res, rota, p, None, "api_amostra30")
        if it2 is None:
            res["observacao"] += f"; pagina {p}: {erro}"
            continue
        lidas.append(p)
        for i in it2:
            lidos.setdefault(i["url"], i)
    fii = [i for i in lidos.values() if conta(i)]
    for i in lidos.values():
        if _e_fii(i, casador):
            R4._amostra(res, "api_amostra30", i, int(conta(i)))
    k, n = len(fii), len(lidos)
    lo, hi = wilson(k, n)
    res.update(k_fii=k, n_lidos=n, total_base=total, paginas_lidas=len(lidas), paginas_total=paginas,
               ic95_inf=round(lo * total), ic95_sup=round(hi * total))
    est = total * k / n if n else 0
    if opc.get("abrir"):
        abertas = sem_pw = 0
        for i in fii[:ALVO_AMOSTRA]:
            if s.n_pedidos >= R4.MAX_PEDIDOS_HOST or s.parado():
                break
            linha = _abrir(s, res, i["url"], "api_amostra30")
            if linha is not None:
                abertas += 1
                sem_pw += int(linha["paywall_provavel"] == 0)
        res.update(abertas=abertas, abertas_sem_paywall=sem_pw)
        est = est * (sem_pw / abertas) if abertas else 0
        res["observacao"] += f"; {sem_pw} de {abertas} itens de FII abertos sem paywall"
    for i in fii:
        if i["data_iso_utc"] and R4.na_janela_iso(i["data_iso_utc"]) == "dentro" and \
                (not res["mais_antigo_janela"] or i["data_iso_utc"] < res["mais_antigo_janela"]):
            res["mais_antigo_janela"] = i["data_iso_utc"]
    res["contagem"], res["n_c7_d1a"] = "estimativa", round(est)
    res["metodo"] = f"api_amostra30_{len(lidas)}_de_{paginas}_paginas"


def plano_noticias3(s, res: dict, casador, opc: dict) -> None:
    cands = list(dict.fromkeys(opc.get("candidatas") or []))
    rng = random.Random(SEMENTE ^ int(hashlib.sha256(res["host"].encode()).hexdigest()[:8], 16))
    escolha = rng.sample(cands, min(N_NOTICIAS_D1A, len(cands))) if cands else []
    for u in escolha:
        if s.n_pedidos >= R4.MAX_PEDIDOS_HOST or s.parado():
            break
        _abrir(s, res, u, "amostra_r4")
    res["metodo"] = f"noticias3_{res['noticias_lidas']}_de_{len(escolha)}"
    res["observacao"] += f"; candidatas da amostra contada do r4: {len(cands)}"


FUNCOES = {"sitemaps": plano_sitemaps, "api_tipo_exata": plano_api_tipo_exata, "api_categoria_exata": plano_api_categoria_exata,
           "listagem_exata": plano_listagem_exata, "api_amostra30": plano_api_amostra30, "noticias3": plano_noticias3}


def _base_res(host: str, plano: str) -> dict:
    res = R4._novo_resultado(host)
    res.update(plano=plano, metodo="", contagem="nenhuma", n_c7_d1a="", k_fii="", n_lidos="", total_base="", ic95_inf="",
               ic95_sup="", abertas="", abertas_sem_paywall="", paginas_lidas="", paginas_total="", mais_antigo_janela="",
               r4_C2="", r4_C3="", r4_C5="", r4_C6="", r4_C7="", r4_n_c7="", r4_origem_c7="", segundos=0.0)
    return res


def diagnosticar(host: str, entradas: dict, casador, ua: str, abrir: Callable, dormir: Callable, relogio: Callable, warc,
                 pasta, ritmo) -> tuple[dict, list[dict]]:
    plano, opc = PLANOS[host]
    t0 = time.monotonic()
    if plano == "segue":
        res = _base_res(host, plano)
        res.update(etapa="segue", metodo="segue_" + opc["host"],
                   observacao=f"redireciona para o mesmo artigo em {opc['host']} (F5): segue a decisao dele")
        return res, []
    if plano == "r4":
        alvo = opc["host"]
        s = R4.SessaoHost(alvo, ua, abrir, dormir, relogio, warc, pasta, ritmo)
        r4res = R4.diagnosticar_host(s, casador)
        r4res.update(R4.avaliar(r4res))
        res = _base_res(host, plano)
        for k in ("dns", "host_usado", "robots_status", "etapa", "api_status", "sitemap_metodo", "secao_status",
                  "noticias_lidas", "noticias_paywall", "noticias_com_data", "observacao"):
            res[k] = r4res.get(k, res.get(k))
        res.update(r4_C2=r4res["C2"], r4_C3=r4res["C3"], r4_C5=r4res["C5"], r4_C6=r4res["C6"], r4_C7=r4res["C7"],
                   r4_n_c7=r4res["n_c7"], r4_origem_c7=r4res["origem_c7"], metodo=f"r4_{alvo}",
                   mais_antigo_janela=r4res.get("mais_antigo_janela", ""))
        if r4res["C7"] == "sim" and r4res["n_c7"] is not None:
            res["contagem"] = "exata" if not str(r4res["origem_c7"]).startswith("estimativa") else "estimativa"
            res["n_c7_d1a"] = r4res["n_c7"]
        elif r4res["n_c7"] not in (None, ""):
            res["contagem"], res["n_c7_d1a"] = ("estimativa" if str(r4res["origem_c7"]).startswith("estimativa") else "exata"), r4res["n_c7"]
        for k in ("_sitemaps", "_noticias", "_amostra_urls"):
            res[k] = r4res.get(k, [])
        res["pedidos"], res["segundos"] = s.n_pedidos, round(time.monotonic() - t0, 1)
        res["parado"] = s.parado()
        return res, s.capturas()
    hu = (entradas["hosts"].get(host) or {}).get("host_usado") or host
    s = R4.SessaoHost(hu, ua, abrir, dormir, relogio, warc, pasta, ritmo)
    res = _base_res(host, plano)
    res["host_usado"] = hu
    try:
        res["dns"] = R4.checar_dns(hu)
        info = s.robots(hu)
        res.update(robots_status=info["status"], crawl_delay=info["crawl_delay"] or "")
        res["base"] = f"{info['esquema'] or 'https'}://{hu}"
        if info["status"] in ("falha_rede", "redirecionamentos_demais") or info["proibicao_total"]:
            res["etapa"], res["metodo"] = "robots", "parado_no_robots"
            res["observacao"] = "robots.txt: " + ("proibicao total" if info["proibicao_total"] else info["status"])
        elif info["crawl_delay"] and info["crawl_delay"] > R4.MAX_CRAWL_DELAY_S:
            res["etapa"], res["metodo"] = "robots", "crawl_delay_alto"
        else:
            r4h = entradas["hosts"].get(host) or {}
            res["api_raiz"] = r4h.get("api_raiz") or (res["base"] + "/wp-json/")
            opc2 = dict(opc, categorias=entradas["categorias"].get(host, []), secao=r4h.get("secao_url", ""),
                        candidatas=entradas["amostra"].get(host, []))
            FUNCOES[plano](s, res, casador, opc2)
    except Exception as e:                                   # erro de um host nao para a rodada; fica registrado
        res["etapa"] = "erro_interno"
        res["observacao"] += f"; erro interno: {type(e).__name__}: {e}"
    res["observacao"] = res["observacao"].lstrip("; ")
    res["pedidos"], res["segundos"], res["parado"] = s.n_pedidos, round(time.monotonic() - t0, 1), s.parado()
    return res, s.capturas()


# ----------------------------------------------------------------- execucao

CAMPOS_HOSTS = ["host", "plano", "host_usado", "dns", "robots_status", "etapa", "api_raiz", "metodo", "contagem", "n_c7_d1a",
                "k_fii", "n_lidos", "total_base", "ic95_inf", "ic95_sup", "abertas", "abertas_sem_paywall", "paginas_lidas",
                "paginas_total", "noticias_lidas", "noticias_com_data", "noticias_paywall", "mais_antigo_janela",
                "sitemaps_declarados", "sitemap_filhos_total", "sitemap_filhos_fora_janela", "sitemap_filhos_posts", "sitemap_filhos_lidos",
                "sitemap_urls_lidas", "sitemap_urls_fii_largo", "sitemap_urls_fii", "sitemap_exato", "sitemap_estimado",
                "r4_C2", "r4_C3", "r4_C5", "r4_C6", "r4_C7", "r4_n_c7", "r4_origem_c7", "pedidos", "segundos", "parado",
                "observacao"]
CAMPOS_SITEMAPS = ["host", "url", "origem", "nivel", "status", "tipo", "n_entradas", "n_fii"]
CAMPOS_AMOSTRA = ["host", "metodo", "conta", "motivo", "url", "titulo", "data_iso_utc"]
CAMPOS_NOTICIAS = ["host", "url", "origem_item", "status", "url_final", "bytes", "titulo_pagina", "data_bruta", "origem_data",
                   "data_iso_utc", "ld_isAccessibleForFree", "sinais_paywall", "chars_paragrafos", "paywall_provavel"]


def _csv(linhas: list[dict], campos: list[str]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=campos, extrasaction="ignore", quoting=csv.QUOTE_ALL, lineterminator="\n")
    w.writeheader()
    for l in linhas:
        w.writerow({k: ("" if l.get(k) is None else l.get(k)) for k in campos})
    return ("﻿" + buf.getvalue()).encode("utf-8")


def executar(entradas: dict, hosts: list[str], casador, ua: str, abrir: Callable, dormir: Callable = time.sleep,
             relogio: Callable[[], float] = time.monotonic, pasta: Path | None = None, trabalhadores: int = 1,
             imprimir: bool = True) -> dict:
    alvo = {h: (PLANOS[h][1].get("host") if PLANOS[h][0] == "r4" else (entradas["hosts"].get(h) or {}).get("host_usado") or h)
            for h in hosts}
    grupos: dict[str, list[str]] = {}
    for h in hosts:
        grupos.setdefault(R4.grupo_de(alvo[h]), []).append(h)
    resultados, capturas, lock, feitos = {}, [], threading.Lock(), [0]

    def rodar(grupo: str, membros: list[str]) -> None:
        ritmo = R4.Ritmo(R4.INTERVALO_S, dormir, relogio)
        ab = ritmo.envolver(R4.abrir_ascii(abrir))
        warc = None
        if pasta is not None:
            warc = M.EscritorWarc(pasta / "warc" / f"{grupo}.warc.gz",
                                  {"software": f"{VERSAO} {REVISAO_SCRIPT} (coletor CD07b 1.1.0, r4 1.0.4)",
                                   "format": "WARC File Format 1.1", "description": "CD07b-A diagnostico complementar D1a",
                                   "robots": "respeitado (E7a)"})
        try:
            for h in membros:
                res, caps = diagnosticar(h, entradas, casador, ua, ab, dormir, relogio, warc, pasta, ritmo)
                with lock:
                    resultados[h] = res
                    capturas.extend(caps)
                    feitos[0] += 1
                    if imprimir:
                        print(f"[{feitos[0]}/{len(hosts)}] {h} ({res['plano']}): robots {res['robots_status'] or '-'}; "
                              f"{res['metodo'] or '-'}; contagem {res['contagem']} {res['n_c7_d1a']}; noticias "
                              f"{res['noticias_lidas']} (paywall {res['noticias_paywall']}, com data {res['noticias_com_data']}); "
                              f"{res['pedidos']} pedidos" + (f"; {res['observacao'][:160]}" if res["observacao"] else ""), flush=True)
        finally:
            if warc is not None:
                warc.fechar()
    n = max(1, min(int(trabalhadores), 8))
    if n == 1:
        for g, ms in grupos.items():
            rodar(g, ms)
    else:
        with ThreadPoolExecutor(max_workers=n) as ex:
            for f in as_completed([ex.submit(rodar, g, ms) for g, ms in grupos.items()]):
                f.result()
    ordem = sorted(resultados)
    return {"hosts": [resultados[h] for h in ordem],
            "sitemaps": [x for h in ordem for x in resultados[h].get("_sitemaps", [])],
            "amostra_urls": [x for h in ordem for x in resultados[h].get("_amostra_urls", [])],
            "noticias": [x for h in ordem for x in resultados[h].get("_noticias", [])],
            "capturas": capturas, "grupos": grupos}


def texto_resumo(tab: dict, segundos: float) -> str:
    out = [f"{VERSAO} {REVISAO_SCRIPT} - diagnostico complementar D1a (rodada unica) - {agora_utc()}",
           f"duracao: {segundos / 3600:.2f} h; pedidos: {sum(int(h['pedidos'] or 0) for h in tab['hosts'])}", ""]
    for h in tab["hosts"]:
        ic = f"; IC95% {h['ic95_inf']} a {h['ic95_sup']}" if h.get("ic95_inf") not in ("", None) else ""
        out.append(f"{h['host']} [{h['plano']}]: {h['metodo'] or '-'}; contagem {h['contagem']} {h['n_c7_d1a']}{ic}; "
                   f"noticias {h['noticias_lidas']} (paywall {h['noticias_paywall']}, com data {h['noticias_com_data']}); "
                   f"mais antigo {h['mais_antigo_janela'] or '-'}; {h['pedidos']} pedidos"
                   + (f"; {h['observacao']}" if h["observacao"] else ""))
    out += ["", "A decisao (lista v1.1) sai depois, com as regras C7 (>= 100 exata, >= 200 estimativa), F4, F6 e a regra",
            "da rodada unica: sem contagem, o site sai como nao recuperado (C6)."]
    return "\n".join(out) + "\n"


def executar_diagnosticar(a: argparse.Namespace, abrir: Callable | None = None, dormir: Callable = time.sleep,
                          relogio: Callable[[], float] = time.monotonic, shas: dict | None = None) -> int:
    raiz = Path(a.root).resolve()
    shas = shas or {}
    carregar(raiz / "scripts", shas.get("coletor", SHA_COLETOR), shas.get("r4", SHA_R4))
    entradas = ler_entradas(raiz, a.lista, a.r4, shas.get("lista", SHA_LISTA), shas.get("manifesto", SHA_MANIFESTO_R4))
    hosts = sorted(PLANOS)
    if a.hosts:
        pedidos = [x.strip() for x in a.hosts.split(",") if x.strip()]
        if a.write:
            raise SystemExit("ERRO: o --write e a rodada unica dos 22 sites; --hosts so vale na previa. Nada foi pedido.")
        fora = set(pedidos) - set(PLANOS)
        if fora:
            raise SystemExit(f"ERRO: hosts fora do plano: {sorted(fora)}")
        hosts = pedidos
    destino = (raiz / (a.output_dir or SAIDA_PADRAO)).resolve()
    if a.write and destino.exists():
        raise SystemExit(f"ERRO: {destino} ja existe; a rodada unica nao sobrescreve. Nada foi pedido.")
    contato = R4.ler_contato(raiz / a.config)
    cd01 = M.ler_cd01(raiz, a.cd01)
    casador = M.Casador(cd01["tickers"], cd01["nomes"])
    ua = M.montar_ua(contato)
    if not a.write:
        R4.MAX_PEDIDOS_HOST = MAX_PEDIDOS_PREVIA
    abrir = abrir or M._abrir_padrao
    inicio = agora_utc()
    t0 = time.monotonic()
    tmp = None
    if a.write:
        destino.parent.mkdir(parents=True, exist_ok=True)
        tmp = Path(tempfile.mkdtemp(prefix=destino.name + ".tmp-", dir=destino.parent))
    try:
        tab = executar(entradas, hosts, casador, ua, abrir, dormir, relogio, tmp, int(a.trabalhadores), imprimir=True)
    except BaseException:
        if tmp is not None:
            print(f"Rodada interrompida; arquivos parciais em {tmp}", file=sys.stderr)
        raise
    seg = time.monotonic() - t0
    texto = texto_resumo(tab, seg)
    if not a.write:
        print("\n" + texto)
        print(f"PREVIA: nada foi gravado; ate {MAX_PEDIDOS_PREVIA} pedidos por host. Para a rodada unica: diagnosticar --write")
        return 0
    arquivos = {"r4c_hosts.csv": _csv(tab["hosts"], CAMPOS_HOSTS), "r4c_sitemaps.csv": _csv(tab["sitemaps"], CAMPOS_SITEMAPS),
                "r4c_amostra_urls.csv": _csv(tab["amostra_urls"], CAMPOS_AMOSTRA),
                "r4c_noticias.csv": _csv(tab["noticias"], CAMPOS_NOTICIAS),
                "r4c_capturas.csv": _csv(tab["capturas"], M.CAMPOS_CAPTURAS), "r4c_resumo.txt": texto.encode("utf-8")}
    for nome, dados in arquivos.items():
        (tmp / nome).write_bytes(dados)
    saidas = {str(p.relative_to(tmp)).replace(os.sep, "/"): sha256_arquivo(p) for p in sorted(tmp.rglob("*")) if p.is_file()}
    manifesto = {"versao": VERSAO, "revisao_script": REVISAO_SCRIPT, "modo": "rodada_unica_d1a", "inicio_utc": inicio,
                 "fim_utc": agora_utc(), "script_sha256": sha256_arquivo(Path(__file__).resolve()),
                 "coletor_cd07b_sha256": SHA_COLETOR, "r4_sha256": SHA_R4, "entradas_sha256": entradas["shas"],
                 "contato_sha256": hashlib.sha256(contato.encode()).hexdigest(), "user_agent_token": M.UA_TOKEN,
                 "cd01_sha256": cd01["sha256"], "n_hosts": len(hosts), "n_pedidos": sum(int(h["pedidos"] or 0) for h in tab["hosts"]),
                 "regras_fixadas": {"max_pedidos_host": MAX_PEDIDOS_D1A, "intervalo_s_por_grupo": R4.INTERVALO_S,
                                    "max_filhos_sitemap": MAX_FILHOS_D1A, "niveis_sitemap": 2, "netos_por_indice": NETOS_POR_INDICE,
                                    "lista_fixa_sitemaps": list(LISTA_FIXA), "max_paginas_exata": MAX_PAGINAS_EXATA,
                                    "filho_com_data_fora_da_janela": "fica de fora", "janela_mes": [list(x) for x in JANELA_MES],
                                    "alvo_amostra_fii": ALVO_AMOSTRA, "max_paginas_amostra": MAX_PAGINAS_AMOSTRA,
                                    "noticias_abertas": N_NOTICIAS_D1A, "semente": SEMENTE,
                                    "janela_api": [R4.API_DEPOIS, R4.API_ANTES]},
                 "planos": {h: PLANOS[h][0] for h in hosts}, "grupos": tab["grupos"],
                 "ambiente": {"python": platform.python_version(), "plataforma": platform.platform()},
                 "outputs_sha256": saidas}
    (tmp / NOME_MANIFESTO).write_text(json.dumps(manifesto, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    os.replace(tmp, destino)
    print(texto)
    print(f"Publicado em {destino.relative_to(raiz)} ({len(saidas) + 1} arquivos)")
    return 0


# ----------------------------------------------------------------- self-test

def _self_test(raiz_projeto: Path) -> int:
    ok = [0]

    def checa(cond: bool, msg: str) -> None:
        if not cond:
            raise AssertionError(msg)
        ok[0] += 1

    carregar(Path(__file__).resolve().parent)
    checa(R4.M is M and R4.MAX_PEDIDOS_HOST == 200 and R4.MAX_FILHOS_SITEMAP == 50, "r4 usa o coletor 1.1.0 e os limites da D1a")
    checa(len(PLANOS) == 22 and sum(1 for p in PLANOS.values() if p[0] == "sitemaps") == 13, "22 hosts no plano, 13 por sitemaps")
    checa(espacados(10, 3) == [0, 4, 9] and espacados(2, 5) == [0, 1] and espacados(0, 3) == [], "indices espacados")
    o = ordem_bissecao(9)
    checa(o[:3] == [1, 9, 5] and sorted(o) == list(range(1, 10)), f"ordem por bissecao {o}")
    lo, hi = wilson(5, 204)
    checa(round(lo * 34404) == 362 and round(hi * 34404) == 1929, f"Wilson igual ao da lista provisoria ({lo * 34404:.0f}, {hi * 34404:.0f})")
    R4.RESOLVER = lambda nome, porta: [("ok",)]
    rel = R4._Relogio()
    rot: dict[str, Any] = {}
    B = "https://www.portal.com.br"
    rot[f"{B}/robots.txt"] = (200, {"Content-Type": "text/plain"}, f"User-agent: *\nDisallow: /privado/\nSitemap: {B}/arc/idx/?outputType=xml\n".encode())
    idx = "".join(f"<sitemap><loc>{B}/arc/dia/{d}/?outputType=xml</loc></sitemap>" for d in ("2005-03-01", "2020-01-01", "2021-06-01", "2023-03-01", "2026-09-02"))
    idx += f"<sitemap><loc>{B}/arc/aninhado/?outputType=xml</loc></sitemap><sitemap><loc>{B}/tag-sitemap.xml</loc></sitemap>"
    rot[f"{B}/arc/idx/?outputType=xml"] = R4._xml(f'<?xml version="1.0"?><sitemapindex>{idx}</sitemapindex>')

    def urlset(urls: list[str]) -> tuple:
        return R4._xml('<?xml version="1.0"?><urlset>' + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>")
    rot[f"{B}/arc/dia/2020-01-01/?outputType=xml"] = urlset([f"{B}/noticias/fii-xpml11-anuncia-dividendo-alto/",
                                                             f"{B}/noticias/ibovespa-fecha-em-alta-hoje/"])
    rot[f"{B}/arc/dia/2021-06-01/?outputType=xml"] = urlset([f"{B}/noticias/fundos-imobiliarios-batem-recorde-em-junho/",
                                                             f"{B}/noticias/fii-xpml11-anuncia-dividendo-alto/"])
    rot[f"{B}/arc/dia/2023-03-01/?outputType=xml"] = urlset([f"{B}/noticias/hglg11-compra-galpao-em-cajamar/"])
    rot[f"{B}/arc/aninhado/?outputType=xml"] = R4._xml('<?xml version="1.0"?><sitemapindex>' + "".join(
        f"<sitemap><loc>{B}/arc/n/{i}.xml</loc></sitemap>" for i in range(5)) + "</sitemapindex>")
    for i in range(5):
        rot[f"{B}/arc/n/{i}.xml"] = urlset([f"{B}/noticias/ifix-sobe-pela-quarta-vez-{i}/"])
    rot[f"{B}/post-sitemap.xml"] = urlset([f"{B}/noticias/hglg11-compra-galpao-em-cajamar/", f"{B}/noticias/fii-novo-faz-estreia-na-bolsa/"])
    web = R4._Web(rot, rel)
    cas = M.Casador(["XPML11", "HGLG11"])

    def sessao(host: str):
        ritmo = R4.Ritmo(R4.INTERVALO_S, rel.dormir, rel)
        return R4.SessaoHost(host, "ua (contato: <e-mail removido>)", ritmo.envolver(R4.abrir_ascii(web)), rel.dormir, rel, None, None, ritmo)

    s = sessao("www.portal.com.br")
    res = _base_res("portal.com.br", "sitemaps")
    res["host_usado"] = "www.portal.com.br"
    s.robots("www.portal.com.br")
    res["base"] = B
    plano_sitemaps(s, res, cas, {})
    pedidos = web.urls()
    checa(f"{B}/arc/dia/2020-01-01/?outputType=xml" in pedidos and f"{B}/arc/dia/2020-01-01/" not in pedidos,
          "sitemap filho pedido com o parametro outputType (sem canonizar)")
    checa(f"{B}/sitemap_index.xml" in pedidos and f"{B}/post-sitemap.xml" in pedidos, "lista fixa de nomes de sitemap e tentada")
    checa(f"{B}/tag-sitemap.xml" not in pedidos, "filho de tags fica de fora (regra do r4)")
    checa(res["sitemap_filhos_fora_janela"] == 2 and not any(("2005-03-01" in u or "2026-09-02" in u) for u in pedidos),
          "filho com data fora da janela nao e pedido")
    checa(filho_na_janela(f"{B}/s/2010/01/x.xml") and not filho_na_janela(f"{B}/s/2009/12/x.xml") and filho_na_janela(f"{B}/s/123456.xml")
          and filho_na_janela(f"{B}/post-sitemap2.xml"), "data no endereco do filho: so ano-mes com separador")
    netos = [u for u in pedidos if "/arc/n/" in u]
    checa(len(netos) == 3 and f"{B}/arc/n/0.xml" in netos and f"{B}/arc/n/4.xml" in netos, f"indice aninhado: 3 netos espacados {netos}")
    checa(res["sitemap_metodo"].endswith("_aninhado") and res["contagem"] == "estimativa", f"aninhado amostrado vira estimativa {res['sitemap_metodo']}")
    # direto 2 (post-sitemap) + 3 dias (1 + 1 sem repetir + 1, mas o hglg11 ja veio do post-sitemap -> 0) + aninhado 3 de 5 -> 5
    checa(res["n_c7_d1a"] == 2 + 2 + 5, f"contagem sem repetir URL entre arquivos e aninhado estimado ({res['n_c7_d1a']})")
    ruim = [x for x in res["_sitemaps"] if x["status"] not in ("200", "http_404")]
    checa(not ruim, f"status dos sitemaps {ruim}")
    # API exata
    A = "https://www.api.com.br"
    res2 = _base_res("api.com.br", "api_tipo_exata")
    res2.update(host_usado="www.api.com.br", base=A, api_raiz=f"{A}/wp-json/")

    def post(i: int, slug: str, titulo: str, data: str = "2021-05-01T10:00:00") -> dict:
        return {"id": i, "date": data, "date_gmt": data, "link": f"{A}/noticias/{slug}/", "title": {"rendered": titulo}}
    pags = {1: [post(1, "fii-alfa-paga-dividendo-recorde", "FII Alfa paga dividendo"), post(2, "dolar-sobe-forte-hoje", "Dolar sobe")],
            2: [post(3, "xpml11-compra-shopping-novo-sp", "XPML11 compra shopping"), post(4, "fii", "FII")],
            3: [post(5, "ifix-cai-pela-terceira-vez", "IFIX cai", "2012-02-02T10:00:00")]}
    for p, itens in pags.items():
        rot[_url_api(res2, "wp/v2/posts", p)] = R4._json_r(itens, {"X-WP-Total": "5", "X-WP-TotalPages": "3"})
    rot[f"{A}/robots.txt"] = (200, {"Content-Type": "text/plain"}, b"User-agent: *\nDisallow:\n")
    s2 = sessao("www.api.com.br")
    s2.robots("www.api.com.br")
    plano_api_tipo_exata(s2, res2, cas, {"rota": "wp/v2/posts"})
    checa(res2["contagem"] == "exata" and res2["n_c7_d1a"] == 3 and res2["paginas_lidas"] == 3, f"API lida inteira: contagem exata {res2['n_c7_d1a']}")
    checa(res2["mais_antigo_janela"].startswith("2012-02-02"), "data mais antiga na janela")
    checa("after=2010-01-03T23%3A59%3A59" in _url_api(res2, "wp/v2/posts", 1), "API so na janela")
    # categoria exata
    res3 = _base_res("api.com.br", "api_categoria_exata")
    res3.update(host_usado="www.api.com.br", base=A, api_raiz=f"{A}/wp-json/")
    rot[_url_api(res3, "wp/v2/posts", 1, {"categories": "15"})] = R4._json_r(
        [post(6, "fundo-abcd11-ficha", "Ficha"), post(7, "abcd11-anuncia-venda-de-imovel", "Venda")], {"X-WP-Total": "2", "X-WP-TotalPages": "1"})
    s3 = sessao("www.api.com.br")
    s3.robots("www.api.com.br")
    plano_api_categoria_exata(s3, res3, cas, {"categorias": ["15"]})
    checa(res3["contagem"] == "exata" and res3["n_c7_d1a"] == 1, f"categoria: conta so endereco com cara de noticia ({res3['n_c7_d1a']})")
    # amostra de 30, com abertura
    res4 = _base_res("api.com.br", "api_amostra30")
    res4.update(host_usado="www.api.com.br", base=A, api_raiz=f"{A}/wp-json/")
    n_pag = 40
    for p in range(1, n_pag + 1):
        itens = [post(100 * p + j, f"noticia-geral-numero-{p}-{j}", "Geral") for j in range(9)]
        itens.append(post(100 * p + 9, f"fii-pagina-{p}-anuncia-dividendo", f"FII da pagina {p}"))
        rot[_url_api(res4, "wp/v2/posts", p)] = R4._json_r(itens, {"X-WP-Total": str(10 * n_pag), "X-WP-TotalPages": str(n_pag)})
        aberto = "Assine ja. Conteudo exclusivo para assinantes" if p % 2 else "Texto aberto"
        rot[f"{A}/noticias/fii-pagina-{p}-anuncia-dividendo/"] = R4._html(
            f'<meta property="article:published_time" content="2021-05-01T10:00:00-03:00"><article><p>{aberto}</p></article>')
    s4 = sessao("www.api.com.br")
    n0 = len(web.chamadas)
    s4.robots("www.api.com.br")
    plano_api_amostra30(s4, res4, cas, {"rota": "wp/v2/posts", "abrir": True})
    tempos = [t for t, u, _ in web.chamadas[n0:]]
    checa(len(tempos) > 30 and all(b - a >= R4.INTERVALO_S - 1e-9 for a, b in zip(tempos, tempos[1:])),
          "pelo menos 6 s entre pedidos do mesmo grupo")
    checa(res4["k_fii"] == 30 and res4["paginas_lidas"] == 30 and res4["n_lidos"] == 300, f"amostra para em 30 itens de FII ({res4['k_fii']}, {res4['paginas_lidas']})")
    pares = sum(1 for p in ordem_bissecao(n_pag)[:30] if p % 2 == 0)
    checa(res4["abertas"] == 30 and res4["abertas_sem_paywall"] == pares and res4["n_c7_d1a"] == round(40 * pares / 30),
          f"so contam as noticias abertas sem paywall ({res4['abertas_sem_paywall']} de 30, {res4['n_c7_d1a']})")
    checa(res4["ic95_inf"] < 40 < res4["ic95_sup"], "IC95% de Wilson em torno da estimativa sem abertura")
    # limite de pedidos
    lim = R4.MAX_PEDIDOS_HOST
    R4.MAX_PEDIDOS_HOST = 5
    res5 = _base_res("api.com.br", "api_amostra30")
    res5.update(host_usado="www.api.com.br", base=A, api_raiz=f"{A}/wp-json/")
    s5 = sessao("www.api.com.br")
    s5.robots("www.api.com.br")
    plano_api_amostra30(s5, res5, cas, {"rota": "wp/v2/posts", "abrir": True})
    R4.MAX_PEDIDOS_HOST = lim
    checa(s5.n_pedidos <= 5, f"limite de pedidos por host respeitado ({s5.n_pedidos})")
    # noticias3
    res6 = _base_res("api.com.br", "noticias3")
    res6.update(host_usado="www.api.com.br", base=A)
    s6 = sessao("www.api.com.br")
    s6.robots("www.api.com.br")
    cands = [f"{A}/noticias/fii-pagina-{p}-anuncia-dividendo/" for p in range(1, 11)]
    plano_noticias3(s6, res6, cas, {"candidatas": cands})
    checa(res6["noticias_lidas"] == 3 and res6["noticias_com_data"] == 3 and len(res6["_noticias"]) == 3,
          "3 noticias abertas, com data")
    res6b = _base_res("api.com.br", "noticias3")
    res6b.update(host_usado="www.api.com.br", base=A)
    s6b = sessao("www.api.com.br")
    s6b.robots("www.api.com.br")
    plano_noticias3(s6b, res6b, cas, {"candidatas": cands})
    checa([x["url"] for x in res6b["_noticias"]] == [x["url"] for x in res6["_noticias"]], "sorteio das noticias reproduzivel")
    # listagem exata
    L = "https://www.lista.com.br"
    rot[f"{L}/robots.txt"] = (200, {"Content-Type": "text/plain"}, b"User-agent: *\nDisallow:\n")
    for p in range(1, 4):
        links = "".join(f'<a href="{L}/fii/noticia-de-fii-numero-{p}-{j}/">Noticia {p}-{j}</a>' for j in range(2))
        links += "".join(f'<a href="{L}/fii/page/{q}/">{q}</a>' for q in range(1, 4))
        u = f"{L}/fii/" if p == 1 else f"{L}/fii/page/{p}/"
        rot[u] = R4._html(f"<main>{links}</main>")
    res7 = _base_res("lista.com.br", "listagem_exata")
    res7.update(host_usado="www.lista.com.br", base=L)
    s7 = sessao("www.lista.com.br")
    s7.robots("www.lista.com.br")
    plano_listagem_exata(s7, res7, cas, {"secao": f"{L}/fii/"})
    checa(res7["contagem"] == "exata" and res7["n_c7_d1a"] == 6 and res7["paginas_lidas"] == 3, f"listagem lida inteira ({res7['n_c7_d1a']})")
    # robots com proibicao total
    P = "https://www.fechado.com.br"
    rot[f"{P}/robots.txt"] = (403, {"Content-Type": "text/plain"}, b"")
    ent = {"hosts": {"fechado.com.br": {"host_usado": "www.fechado.com.br"}}, "categorias": {}, "amostra": {}}
    PLANOS["fechado.com.br"] = ("sitemaps", {})
    try:
        ritmo = R4.Ritmo(R4.INTERVALO_S, rel.dormir, rel)
        r8, _c8 = diagnosticar("fechado.com.br", ent, cas, "ua", ritmo.envolver(R4.abrir_ascii(web)), rel.dormir, rel, None, None, ritmo)
    finally:
        PLANOS.pop("fechado.com.br")
    checa(r8["etapa"] == "robots" and r8["contagem"] == "nenhuma", "robots.txt recusado: host para sem contagem")
    r9, c9 = diagnosticar("valor.com.br", ent, cas, "ua", web, rel.dormir, rel, None, None, None)
    checa(r9["plano"] == "segue" and r9["pedidos"] == 0 and not c9, "valor.com.br segue o valor.globo.com sem pedidos")
    checa(rel.t > 1000, "ritmo de pedidos aplicado (relogio falso avancou)")
    checa(all("ua (contato" in c.get("User-Agent", "") for _, u, c in web.chamadas if u.startswith(A)), "user-agent do coletor")
    # entradas: sha256 conferido
    with tempfile.TemporaryDirectory() as td:
        raiz = Path(td)
        (raiz / "registry/cd07b_descoberta_v1").mkdir(parents=True)
        (raiz / "diagnosticos/cd07b_r4_v1").mkdir(parents=True)
        import yaml
        lista = {"aguardando_classificacao": [{"host": h} for h in PLANOS]}
        pl = raiz / "registry/cd07b_descoberta_v1/cd07b_lista_fontes_v1.yaml"
        pl.write_text(yaml.safe_dump(lista), encoding="utf-8")
        pasta = raiz / "diagnosticos/cd07b_r4_v1"
        (pasta / "diag_r4_hosts.csv").write_text('"host","host_usado","api_raiz","secao_url"\n"fiibrasil.com","fiibrasil.com","",""\n', encoding="utf-8")
        (pasta / "diag_r4_capturas.csv").write_text(
            '"tipo","url"\n"api_posts","https://fiibrasil.com/wp-json/wp/v2/posts?categories=15&after=x"\n'
            '"api_posts","https://fiibrasil.com/wp-json/wp/v2/posts?tags=7"\n', encoding="utf-8")
        (pasta / "diag_r4_amostra_urls.csv").write_text('"host","conta","url"\n"acionista.com.br","1","https://acionista.com.br/a-b-c-d/"\n'
                                                       '"acionista.com.br","0","https://acionista.com.br/x/"\n', encoding="utf-8")
        man = {"outputs_sha256": {n: sha256_arquivo(pasta / n) for n in TABELAS_R4}}
        (pasta / "cd07b_r4_manifesto.json").write_text(json.dumps(man), encoding="utf-8")
        e = ler_entradas(raiz, "registry/cd07b_descoberta_v1/cd07b_lista_fontes_v1.yaml", "diagnosticos/cd07b_r4_v1",
                         sha256_arquivo(pl), sha256_arquivo(pasta / "cd07b_r4_manifesto.json"))
        checa(e["categorias"] == {"fiibrasil.com": ["15"]} and e["amostra"] == {"acionista.com.br": ["https://acionista.com.br/a-b-c-d/"]},
              "entradas: ids de categoria e candidatas tirados das tabelas do r4")
        for desc, kw in (("lista", {"sha_lista": "0" * 64}), ("manifesto", {"sha_manifesto": "0" * 64})):
            try:
                ler_entradas(raiz, "registry/cd07b_descoberta_v1/cd07b_lista_fontes_v1.yaml", "diagnosticos/cd07b_r4_v1",
                             **({"sha_lista": sha256_arquivo(pl), "sha_manifesto": sha256_arquivo(pasta / "cd07b_r4_manifesto.json")} | kw))
                recusou = False
            except SystemExit:
                recusou = True
            checa(recusou, f"entrada com sha256 diferente e recusada ({desc})")
        (pasta / "diag_r4_hosts.csv").write_text('"host"\n"x"\n', encoding="utf-8")
        try:
            ler_entradas(raiz, "registry/cd07b_descoberta_v1/cd07b_lista_fontes_v1.yaml", "diagnosticos/cd07b_r4_v1",
                         sha256_arquivo(pl), sha256_arquivo(pasta / "cd07b_r4_manifesto.json"))
            recusou = False
        except SystemExit:
            recusou = True
        checa(recusou, "tabela do r4 diferente do manifesto e recusada")
        try:
            carregar(Path(__file__).resolve().parent, sha_coletor="0" * 64)
            recusou = False
        except SystemExit:
            recusou = True
        carregar(Path(__file__).resolve().parent)
        checa(recusou, "coletor com sha256 diferente e recusado")
    print(f"SELF-TEST OK: {ok[0]} verificacoes")
    return ok[0]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1], help="raiz do projeto")
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="comando")
    d = sub.add_parser("diagnosticar", help="previa sem --write; rodada unica com --write")
    d.add_argument("--write", action="store_true")
    d.add_argument("--hosts", default=None, help="so na previa: hosts separados por virgula")
    d.add_argument("--lista", default=LISTA_PADRAO)
    d.add_argument("--r4", default=R4_PADRAO)
    d.add_argument("--config", default=CONFIG_PADRAO)
    d.add_argument("--cd01", default=CD01_PADRAO)
    d.add_argument("--output-dir", default=None, help=f"padrao {SAIDA_PADRAO}")
    d.add_argument("--trabalhadores", type=int, default=TRABALHADORES_PADRAO)
    a = ap.parse_args()
    if a.self_test:
        _self_test(a.root.resolve())
        return 0
    if a.comando == "diagnosticar":
        return executar_diagnosticar(a)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
