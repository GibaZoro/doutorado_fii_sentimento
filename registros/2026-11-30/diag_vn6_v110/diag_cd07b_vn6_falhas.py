#!/usr/bin/env python3
"""Diagnostico da V-N6 reprovada (CD07b, fase 2), revisao 1.1.0, so leitura. Nada e gravado no projeto.

Mede, por site, os problemas apontados pelo usuario na conferencia de 30/11/2026, sem imprimir texto de
noticia (D2): so contagens, tamanhos, seletores HTML (tag, classe, id) e nomes de dominio de links.
A 1.1.0 fecha o que a 1.0.0 deixou aberto:
  A) todas as fontes: tamanho do texto extraido e linhas do texto extraido repetidas em muitas paginas da
     mesma fonte (molde do site: menu, anuncio, chamada), comparadas com a marca F4a da extracao;
  B) video: paginas com video embutido (YouTube, Vimeo) no artigo; o que ficou no artigo e nao entrou no texto;
  C) propaganda: blocos com classe ou id de propaganda dentro do artigo, sem contar o invólucro do proprio
     conteudo (na 1.0.0 o padrao 'widget' marcou o conteudo inteiro do Elementor);
  E) origem do texto extraido: quanto veio de dentro do artigo e quanto de fora, e de quais regioes da pagina;
  F) blocos repetidos (molde) que entraram no texto extraido, por regiao da pagina;
  G) mapa de cada pagina da V-N6 com falha: blocos que entraram no texto fora do corpo do artigo;
  D) titulo (descritivo): titulo extraido x H1, og:title e <title>.
Le: staging/cd07b_textos_v1 (conferida pelo manifesto), staging/cd07b_vn6_v1 (sem texto) e o WARC, com o coletor
1.2.0 instalado (conferido pelo sha256) para ler o WARC e decodificar o HTML.
Uso: python diag_cd07b_vn6_falhas.py [--root .] [--processos 8] [--self-test]
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import importlib.util
import io
import json
import math
import re
import shutil
import statistics
import sys
import tempfile
import time
from collections import Counter, defaultdict
from multiprocessing import get_context
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import pandas as pd

VERSAO = "diag_cd07b_vn6_falhas 1.1.0"
SHA_COLETOR = "b11ae1a58a62dfe9141eb45a18db6bd57fb29fa8830a976c461b25e7488a3522"   # coletor 1.2.0
COLETOR = "scripts/cd07b_coletar_portais.py"
TEXTOS = "data/text_corpus/staging/cd07b_textos_v1"
VN6 = "data/text_corpus/staging/cd07b_vn6_v1"
FONTES_HTML = ["capitalizo", "daytradebrasil", "investidor10", "investnews", "orionresearch"]
RE_JS = re.compile(r"executar o javascript|ocorreu um erro|habilite o javascript|ative o javascript|"
                   r"enable javascript|javascript is disabled|javascript desativado", re.I)
RE_PROP = re.compile(r"(?:^|[-_\s])(ads?|adv\w*|advert\w*|anunci\w*|publicidade|banner\w*|promo\w*|cta|newsletter\w*|"
                     r"patrocin\w*|sponsor\w*|widget\w*|related|relacionad\w*|leia-?tambem|veja-?tambem|leia_tambem|"
                     r"share\w*|social\w*|compartilh\w*|popup|modal|subscribe\w*|inscri\w*|curso\w*|oferta\w*|"
                     r"cupo\w*|whatsapp|telegram|carteira-recomendada|lead\w*|form\w*|ebook\w*|e-book\w*)"
                     r"(?:$|[-_\s\d])", re.I)
RE_VIDEO = re.compile(r"youtube|youtu\.be|vimeo", re.I)
TAGS_SUSPEITAS = ("iframe", "ins", "aside", "form", "figure")
BLOCOS = ("p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "figcaption", "td", "th", "pre", "dt", "dd",
          "caption", "address")
SOLTOS = ("div", "section", "article", "main", "aside", "header", "footer", "nav", "span", "center", "font")
MIN_BLOCO = 20          # caracteres para um bloco contar
INVOLUCRO = 0.8         # elemento com 80% ou mais do texto do artigo e invólucro, nao regiao
MIN_REPETE, FRACAO_REPETE = 5, 0.01   # bloco ou linha em 1% das paginas da fonte (e em 5 ou mais) e molde
XP_CONTEINERES = [
    "//article", "//*[@itemprop='articleBody']",
    "//*[contains(concat(' ',normalize-space(@class),' '),' entry-content ')]",
    "//*[contains(concat(' ',normalize-space(@class),' '),' post-content ')]",
    "//*[contains(concat(' ',normalize-space(@class),' '),' td-post-content ')]",
    "//*[contains(concat(' ',normalize-space(@class),' '),' single-content ')]",
    "//*[contains(concat(' ',normalize-space(@class),' '),' article-content ')]",
    "//*[contains(concat(' ',normalize-space(@class),' '),' content-text ')]",
    "//*[contains(concat(' ',normalize-space(@class),' '),' elementor-widget-theme-post-content ')]",
    "//main"]


def sha256_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "")).strip().lower()


def norm2(s: str) -> str:
    """Sem pontuacao e com espacos unicos: tolera diferencas de espaco e pontuacao entre o HTML e o extraido."""
    return " ".join(re.sub(r"[\W_]+", " ", (s or "").lower()).split())


def palavras(s: str) -> set:
    return set(re.findall(r"\w{3,}", (s or "").lower()))


def mediana(v):
    return round(statistics.median(v), 1) if v else None


def dominio_base(host: str) -> str:
    h = (host or "").lower().split(":")[0]
    h = h[4:] if h.startswith("www.") else h
    p = h.split(".")
    if len(p) >= 3 and p[-1] == "br" and p[-2] in ("com", "net", "org", "gov", "edu", "art", "blog", "inf"):
        return ".".join(p[-3:])
    return ".".join(p[-2:])


class Barra:
    """Barra unica de progresso, atualizada no lugar (stderr)."""

    def __init__(self, total: int, rotulo: str):
        self.total, self.rotulo, self.t0, self.ult = max(total, 1), rotulo, time.time(), 0.0

    def __call__(self, feitos: int) -> None:
        agora = time.time()
        if feitos < self.total and agora - self.ult < 0.5:
            return
        self.ult = agora
        n = feitos * 20 // self.total
        dec = agora - self.t0
        resto = "" if not feitos or feitos >= self.total else f"  faltam ~{dec / feitos * (self.total - feitos) / 60:.0f} min"
        sys.stderr.write(f"\r[{'#' * n}{'.' * (20 - n)}] {feitos * 100 // self.total:3d}%  {feitos} de {self.total}  "
                         f"{self.rotulo}{resto}\033[K")
        if feitos >= self.total:
            sys.stderr.write("\n")
        sys.stderr.flush()


def carregar_coletor(raiz: Path, sha: str | None):
    p = raiz / COLETOR
    if not p.is_file():
        raise SystemExit(f"Coletor nao encontrado: {p}")
    if sha and sha256_arquivo(p) != sha:
        raise SystemExit("Coletor instalado com sha256 diferente do 1.2.0.")
    spec = importlib.util.spec_from_file_location("cd07b_coletor_diag", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def ler_publicacao(raiz: Path) -> pd.DataFrame:
    pasta = raiz / TEXTOS
    man = json.loads((pasta / "cd07b_textos_manifesto.json").read_text(encoding="utf-8"))
    for nome in ("cd07b_textos_meta.csv", "cd07b_textos.parquet"):
        if man.get("outputs_sha256", {}).get(nome) != sha256_arquivo(pasta / nome):
            raise SystemExit(f"{nome} difere do manifesto da extracao. Nada foi feito.")
    meta = pd.read_csv(pasta / "cd07b_textos_meta.csv", dtype=str, keep_default_na=False)
    tx = pd.read_parquet(pasta / "cd07b_textos.parquet", columns=["url", "titulo", "texto"])
    df = meta.merge(tx, on="url", how="left", suffixes=("", "_t"))
    df["titulo"] = df["titulo"].fillna("")
    df["texto"] = df["texto"].fillna("")
    return df


# ----------------------------------------------------------------- analise de uma pagina (processo filho)

_COL = None


def _iniciar(raiz_s: str, sha: str | None) -> None:
    global _COL
    _COL = carregar_coletor(Path(raiz_s), sha)


def html_da_pagina(col, raiz: Path, x: dict) -> str:
    cab, bloco = col.ler_registro_warc(raiz / x["warc_arquivo"], int(x["warc_posicao"]), int(x["warc_tamanho"]))
    cabs, _, payload = bloco.partition(b"\r\n\r\n")
    cabs_t = cabs.decode("utf-8", errors="replace")
    if col._cabecalho(cabs_t, "Content-Encoding").strip().lower() in ("gzip", "x-gzip"):
        payload = gzip.decompress(payload)
    html_txt, _ = col.decodificar_html(payload, col._cabecalho(cabs_t, "Content-Type"))
    return html_txt


def _classes(el) -> str:
    toks = [re.sub(r"\d+", "N", re.sub(r"-[0-9a-f]{5,8}$", "-H", t)) for t in (el.get("class") or "").split()]
    prop = sorted({t for t in toks if RE_PROP.search(" " + t + " ")})
    resto = sorted(set(toks) - set(prop))
    return " ".join((prop + resto)[:3])


def chave_el(el) -> str:
    cls = _classes(el)
    i = re.sub(r"\d+", "N", el.get("id") or "")
    return f"{el.tag}" + (f".{cls}" if cls else "") + (f"#{i}" if i else "")


QUEBRA = set(BLOCOS) | {"div", "section", "article", "main", "aside", "header", "footer", "nav", "ul", "ol", "dl", "table",
                        "tr", "tbody", "thead", "figure", "br", "hr", "form"}


def texto(el) -> str:
    """Texto do elemento com espaco nas fronteiras de bloco (text_content() cola o fim de um paragrafo no inicio
    do seguinte, e a palavra colada nao casa com o texto extraido)."""
    partes = []
    pilha = [(el, 0)]
    while pilha:
        e, fase = pilha.pop()
        if fase == 1:                       # fechamento do elemento; o tail fica fora dele
            if e.tag in QUEBRA:
                partes.append(" ")
            if e is not el and e.tail:
                partes.append(e.tail)
            continue
        if not isinstance(e.tag, str):      # comentario: so o tail
            if e is not el and e.tail:
                partes.append(e.tail)
            continue
        if e.tag in QUEBRA:
            partes.append(" ")
        if e.text:
            partes.append(e.text)
        pilha.append((e, 1))
        for c in reversed(list(e)):
            pilha.append((c, 0))
    return "".join(partes)


def comprimentos(raiz_el) -> dict:
    """Caracteres de texto de cada elemento (com os descendentes), numa passada so."""
    L = {}
    for el in reversed(list(raiz_el.iter())):
        n = len(el.text or "") if isinstance(el.tag, str) else 0
        for c in el:
            n += L.get(c, 0) + len(c.tail or "")
        L[el] = n
    return L


def eh_video(el) -> bool:
    if not isinstance(el.tag, str):
        return False
    if el.tag == "video":
        return True
    if el.tag in ("iframe", "embed", "object", "lite-youtube", "lite-vimeo"):
        return any(RE_VIDEO.search(v or "") for v in el.attrib.values()) or el.tag.startswith("lite-")
    if el.tag in ("div", "figure", "span"):
        cls = el.get("class") or ""
        return bool(RE_VIDEO.search(cls) or "elementor-widget-video" in cls
                    or RE_VIDEO.search(el.get("data-src") or "") or RE_VIDEO.search(el.get("data-settings") or ""))
    return False


def contar_videos(raiz_el) -> int:
    n, achados = 0, set()
    for el in raiz_el.iter():
        if eh_video(el) and not any(a in achados for a in el.iterancestors()):
            achados.add(el)
            n += 1
    return n


def dominios_externos(el, url: str, host_pag: str) -> list[str]:
    """Dominios (base) dos links do bloco que nao sao o do proprio site."""
    hs = set()
    for a in el.iter("a"):
        href = (a.get("href") or "").strip()
        if href.lower().startswith(("http://", "https://", "//")):
            try:
                hs.add(dominio_base(urlsplit(urljoin(url, href)).hostname or ""))
            except ValueError:
                pass
    return sorted(hs - {host_pag, ""})


def blocos_de_texto(corpo) -> list:
    """Blocos de texto na ordem do documento: os elementos de bloco mais externos (p, li, h1-h6...) e o texto
    solto direto em div/section/span... (sem elemento de bloco em volta)."""
    out = []
    for el in corpo.iter():
        if not isinstance(el.tag, str):
            continue
        if el.tag in BLOCOS:
            if not any(a.tag in BLOCOS for a in el.iterancestors()):
                out.append((el, texto(el), el.tag))
        elif el.tag in SOLTOS:
            proprio = (el.text or "") + " ".join((c.tail or "") for c in el)
            if len(norm(proprio)) >= MIN_BLOCO and not any(a.tag in BLOCOS for a in el.iterancestors()):
                out.append((el, proprio, el.tag + "(texto solto)"))
    return out


def analisar(args: tuple) -> dict:
    raiz_s, x, detalhar = args
    import lxml.html
    raiz = Path(raiz_s)
    out = {"url": x["url"], "fonte": x["fonte"], "erro": ""}
    try:
        html_txt = html_da_pagina(_COL, raiz, x)
        doc = lxml.html.document_fromstring(re.sub(r"^\s*<\?xml[^>]*\?>", "", html_txt))
    except Exception as e:
        out["erro"] = f"{type(e).__name__}"
        return out
    ext = x["texto"]
    ext_p, ext_2 = palavras(ext), " " + norm2(ext) + " "
    out["extraido_chars"] = len(ext)
    # titulo: og:title e <title> antes de limpar
    og = doc.xpath("//meta[@property='og:title']/@content")
    tt = doc.xpath("//title")
    out["og_title"] = norm(og[0]) if og else ""
    out["title_tag"] = norm(tt[0].text_content()) if tt else ""
    out["noscript_com_mensagem"] = int(any(RE_JS.search(t or "") for t in doc.xpath("//noscript//text()")))
    for el in doc.xpath("//script|//style|//template|//svg|//noscript"):
        el.drop_tree()
    out["video_pagina"] = contar_videos(doc)
    # conteiner principal: o que cobre mais palavras do texto extraido (empate: o maior texto)
    melhor, cobre, ctexto = None, -1.0, ""
    for xp in XP_CONTEINERES:
        for el in doc.xpath(xp):
            t = texto(el)
            c = len(ext_p & palavras(t)) / len(ext_p) if ext_p else 0.0
            if c > cobre or (c == cobre and len(t) > len(ctexto)):
                melhor, cobre, ctexto = el, c, t
    out["conteiner"] = chave_el(melhor) if melhor is not None else ""
    out["conteiner_chars"] = len(norm(ctexto))
    out["cobertura_extraido_no_conteiner"] = round(cobre, 3) if cobre >= 0 else None
    out["video_conteiner"] = contar_videos(melhor) if melhor is not None else 0
    L = comprimentos(doc)
    anc_c = set(melhor.iterancestors()) | {melhor} if melhor is not None else set()
    lim_inv = INVOLUCRO * L.get(melhor, 0)
    # blocos de propaganda dentro do conteiner (os mais externos que nao sao o invólucro do conteudo)
    blocos_prop = []
    if melhor is not None:
        vistos = set()
        for el in melhor.iter():
            if not isinstance(el.tag, str) or el is melhor or L.get(el, 0) >= lim_inv:
                continue
            if any(a in vistos for a in el.iterancestors()):
                continue
            alvo = el.tag in TAGS_SUSPEITAS or RE_PROP.search(" " + (el.get("class") or "") + " " + (el.get("id") or "") + " ")
            if not alvo:
                continue
            vistos.add(el)
            t = norm2(texto(el))
            chave = " ".join(t.split()[:15])
            dentro = int(len(t) >= MIN_BLOCO and f" {chave} " in ext_2)
            blocos_prop.append({"seletor": chave_el(el), "chars": len(t), "no_extraido": dentro})
    out["blocos_prop"] = blocos_prop
    # blocos de texto: de onde veio o texto extraido
    host_pag = dominio_base(urlsplit(x["url"]).hostname or "")
    corpo = doc.find("body")
    blocos = []
    for pos, (el, txt, tag) in enumerate(blocos_de_texto(corpo if corpo is not None else doc)):
        t2 = norm2(txt)
        if len(t2) < MIN_BLOCO or el in anc_c:
            continue
        chave = " ".join(t2.split()[:15])
        no_ext = f" {chave} " in ext_2
        caminho = list(el.iterancestors())[::-1] + [el]
        dentro = melhor is not None and melhor in caminho
        regiao = el
        if dentro:
            for e in caminho[caminho.index(melhor) + 1:]:
                if L.get(e, 0) < lim_inv:
                    regiao = e
                    break
        else:
            for e in caminho:
                if e not in anc_c:
                    regiao = e
                    break
        corpo_simples = dentro and regiao is el and not (el.get("class") or "").strip()
        links = sum(len(norm2(a.text_content())) for a in el.iter("a"))
        hosts = dominios_externos(el, x["url"], host_pag)
        b = {"h": hashlib.sha1(t2.encode("utf-8")).hexdigest()[:12], "dentro": int(dentro), "regiao": chave_el(regiao),
             "tag": tag, "chars": len(t2), "no_ext": int(no_ext), "links": round(min(1.0, links / max(1, len(t2))), 2),
             "externo": int(bool(hosts)), "corpo": int(corpo_simples), "pos": pos}
        if detalhar:
            b["hosts"] = hosts[:4]
            b["seletor"] = chave_el(el)
        blocos.append(b)
    out["blocos"] = blocos
    # titulo (descritivo)
    h1 = [norm(texto(h)) for h in doc.xpath("//h1") if norm(texto(h))]
    tit = norm(x["titulo"])
    out["n_h1"] = len(h1)
    out["h1_igual_titulo"] = int(bool(h1) and tit in h1)
    out["og_igual_titulo"] = int(bool(out["og_title"]) and tit == out["og_title"])
    out["title_igual_titulo"] = int(bool(out["title_tag"]) and tit == out["title_tag"])
    out["titulo_no_title"] = int(bool(tit) and tit in out["title_tag"])
    out["h1_igual_og"] = int(bool(h1) and out["og_title"] in h1)
    return out


# ----------------------------------------------------------------- relatorio

def limite_repeticao(n_paginas: int) -> int:
    return max(MIN_REPETE, math.ceil(FRACAO_REPETE * n_paginas))


def linhas_repetidas(corpus: pd.DataFrame) -> list[str]:
    """A) Linhas do texto extraido (20+ caracteres) que se repetem em muitas paginas da mesma fonte."""
    L = ["fonte | paginas | chars mediana | p10 | curtas (<300) | linhas de molde (distintas) | paginas com molde"
         " | chars de molde por pagina (mediana, so nas paginas com molde) | marca F4a (200+ chars em 20%)"]
    for f, g in corpus.groupby("fonte"):
        n = g["texto"].str.len()
        conta: Counter = Counter()
        chaves = []
        for t in g["texto"]:
            ks = {}
            for l in t.split("\n"):
                l2 = norm2(l)
                if len(l2) >= MIN_BLOCO:
                    ks[hashlib.sha1(l2.encode("utf-8")).hexdigest()[:12]] = len(l2)
            chaves.append(ks)
            conta.update(ks.keys())
        lim = limite_repeticao(len(g))
        rep = {k for k, c in conta.items() if c >= lim}
        por_pag = [sum(v for k, v in ks.items() if k in rep) for ks in chaves]
        com = [c for c in por_pag if c > 0]
        f4a = 0
        if "marca_trecho_repetido" in g.columns:
            f4a = int((g["marca_trecho_repetido"] == "1").sum())
        L.append(f"{f} | {len(g)} | {n.median():.0f} | {n.quantile(0.1):.0f} | {int((n < 300).sum())} | {len(rep)} | "
                 f"{len(com)} | {mediana(com) or 0} | {f4a}")
    return L


def relatorio(df: pd.DataFrame, res: list[dict], vn6: pd.DataFrame) -> str:
    L = []
    p = L.append
    corpus = df[(df["janela"].isin(["dentro", "sem_data"])) & (df["nao_html"] != "1") & (df["erro_extracao"] == "")]
    p(f"=== {VERSAO} | paginas no corpus: {len(corpus)} | paginas analisadas no HTML: {len(res)} ===")
    p(f"(molde = bloco ou linha de {MIN_BLOCO}+ caracteres em {FRACAO_REPETE:.0%} ou mais das paginas da fonte, e em "
      f"{MIN_REPETE} ou mais)")
    p("\n--- A) Por fonte: tamanho do texto extraido e linhas de molde no texto extraido ---")
    L += linhas_repetidas(corpus)
    por_f = defaultdict(list)
    for r in res:
        if not r["erro"]:
            por_f[r["fonte"]].append(r)
    # repeticao de blocos do HTML, por fonte
    rep_f = {}
    for f, rs in por_f.items():
        conta = Counter()
        for r in rs:
            conta.update({b["h"] for b in r["blocos"]})
        lim = limite_repeticao(len(rs))
        rep_f[f] = ({k: c for k, c in conta.items() if c >= lim}, lim)

    p("\n--- B) Video embutido (YouTube, Vimeo) e texto do artigo que nao entrou no texto extraido ---")
    p("fonte | paginas | com video no artigo | extraido chars mediana (com video / sem video) | curtas <300 (com / sem)"
      " | texto do artigo fora do extraido, chars mediana (com / sem)")
    for f in sorted(por_f):
        rs = por_f[f]
        cv = [r for r in rs if r["video_conteiner"]]
        sv = [r for r in rs if not r["video_conteiner"]]
        fora = lambda g: mediana([sum(b["chars"] for b in r["blocos"] if b["dentro"] and not b["no_ext"]) for r in g])
        p(f"{f} | {len(rs)} | {len(cv)} | {mediana([r['extraido_chars'] for r in cv])} / "
          f"{mediana([r['extraido_chars'] for r in sv])} | {sum(r['extraido_chars'] < 300 for r in cv)} / "
          f"{sum(r['extraido_chars'] < 300 for r in sv)} | {fora(cv)} / {fora(sv)}")
    for f in sorted(por_f):
        agg = defaultdict(lambda: [set(), []])
        for r in por_f[f]:
            for b in r["blocos"]:
                if b["dentro"] and not b["no_ext"]:
                    a = agg[(b["regiao"], b["tag"])]
                    a[0].add(r["url"])
                    a[1].append(b["chars"])
        top = sorted(agg.items(), key=lambda kv: -sum(kv[1][1]))[:6]
        if top:
            p(f"  {f}: regioes do artigo cujo texto NAO entrou no extraido (regiao | bloco | paginas | chars total | mediana)")
            for (reg, tag), (us, ch) in top:
                p(f"    {reg} | {tag} | {len(us)} | {sum(ch)} | {mediana(ch)}")

    p("\n--- C) Propaganda: blocos com classe/id de propaganda dentro do artigo (sem o invólucro do conteudo) ---")
    for f in sorted(por_f):
        rs = por_f[f]
        agg = defaultdict(lambda: [0, 0, []])
        for r in rs:
            vistos = set()
            for b in r["blocos_prop"]:
                a = agg[b["seletor"]]
                if b["seletor"] not in vistos:
                    a[0] += 1
                    vistos.add(b["seletor"])
                a[1] += b["no_extraido"]
                a[2].append(b["chars"])
        com = sum(1 for r in rs if any(b["no_extraido"] for b in r["blocos_prop"]))
        p(f"{f}: {len(rs)} paginas; com bloco suspeito no texto extraido: {com} ({com / len(rs):.1%}); "
          f"conteineres: {dict(Counter(r['conteiner'] for r in rs).most_common(2))}")
        for sel, (npag, nin, ch) in sorted(agg.items(), key=lambda kv: (-kv[1][1], -kv[1][0]))[:6]:
            p(f"  {sel} | paginas {npag} | no extraido {nin} | chars mediana {mediana(ch)}")

    p("\n--- E) Origem do texto extraido: dentro x fora do artigo, e regioes de fora que entraram ---")
    for f in sorted(por_f):
        rs = por_f[f]
        frac = []
        for r in rs:
            d = sum(b["chars"] for b in r["blocos"] if b["no_ext"] and b["dentro"])
            o = sum(b["chars"] for b in r["blocos"] if b["no_ext"] and not b["dentro"])
            frac.append(o / (d + o) if d + o else 0.0)
        p(f"{f}: fracao do extraido vinda de fora do artigo: mediana {mediana(frac)}; paginas com mais de 10%: "
          f"{sum(x > 0.10 for x in frac)} de {len(rs)}; cobertura das palavras pelo artigo, mediana "
          f"{mediana([r['cobertura_extraido_no_conteiner'] or 0 for r in rs])}")
        for dentro, rot in ((0, "fora do artigo"), (1, "dentro do artigo, fora do corpo simples")):
            agg = defaultdict(lambda: [set(), []])
            for r in rs:
                for b in r["blocos"]:
                    if b["no_ext"] and b["dentro"] == dentro and not b["corpo"]:
                        a = agg[(b["regiao"], b["tag"])]
                        a[0].add(r["url"])
                        a[1].append(b["chars"])
            top = sorted(agg.items(), key=lambda kv: -len(kv[1][0]))[:6]
            if top:
                p(f"  entrou no extraido, {rot} (regiao | bloco | paginas | chars mediana):")
                for (reg, tag), (us, ch) in top:
                    p(f"    {reg} | {tag} | {len(us)} | {mediana(ch)}")

    p("\n--- F) Blocos de molde (repetidos entre paginas da fonte) que entraram no texto extraido ---")
    for f in sorted(por_f):
        rs = por_f[f]
        rep, lim = rep_f[f]
        info = defaultdict(lambda: {"pags": set(), "ext": set(), "ch": [], "reg": Counter(), "tag": Counter(),
                                    "dentro": Counter(), "links": [], "externo": 0})
        for r in rs:
            for b in r["blocos"]:
                if b["h"] in rep:
                    i = info[b["h"]]
                    i["pags"].add(r["url"])
                    if b["no_ext"]:
                        i["ext"].add(r["url"])
                    i["ch"].append(b["chars"])
                    i["reg"][b["regiao"]] += 1
                    i["tag"][b["tag"]] += 1
                    i["dentro"][b["dentro"]] += 1
                    i["links"].append(b["links"])
                    i["externo"] += b["externo"]
        no_ext = {h: i for h, i in info.items() if i["ext"]}
        pags = set().union(*[i["ext"] for i in no_ext.values()]) if no_ext else set()
        p(f"{f}: limite {lim} paginas; blocos de molde distintos: {len(info)}; que entraram no extraido: {len(no_ext)}; "
          f"paginas afetadas: {len(pags)} de {len(rs)}")
        if no_ext:
            p("  molde | paginas com o bloco | no extraido | chars mediana | regiao | bloco | dentro do artigo | "
              "links (fracao) | link externo")
            for k, (h, i) in enumerate(sorted(no_ext.items(), key=lambda kv: -len(kv[1]["ext"]))[:8], 1):
                p(f"  M{k} | {len(i['pags'])} | {len(i['ext'])} | {mediana(i['ch'])} | {i['reg'].most_common(1)[0][0]} | "
                  f"{i['tag'].most_common(1)[0][0]} | {'sim' if i['dentro'].most_common(1)[0][0] else 'nao'} | "
                  f"{mediana(i['links'])} | {'sim' if i['externo'] else 'nao'}")

    p("\n--- G) Paginas da V-N6 com falha: o que entrou no texto alem do corpo do artigo ---")
    falhas = vn6[(vn6["ok"] == "0")]
    por_url = {r["url"]: r for r in res}
    for _, l in falhas.sort_values(["fonte", "item"]).iterrows():
        r = por_url.get(l["url"])
        if r is None or r.get("erro"):
            p(f"{l['fonte']} item {l['item']}: {'nao analisada' if r is None else r['erro']}")
            continue
        rep, lim = rep_f.get(r["fonte"], ({}, 0))
        bs = r["blocos"]
        corpo_b = [b for b in bs if b["no_ext"] and b["corpo"] and b["h"] not in rep and b["links"] < 0.5 and not b["externo"]]
        outros = [b for b in bs if b["no_ext"] and b not in corpo_b]
        nao = [b for b in bs if b["dentro"] and not b["no_ext"]]
        p(f"{l['fonte']} item {l['item']} | artigo {r['conteiner']} ({r['conteiner_chars']} chars; cobre "
          f"{r['cobertura_extraido_no_conteiner']}) | extraido {r['extraido_chars']} chars | videos no artigo "
          f"{r['video_conteiner']}, na pagina {r['video_pagina']}")
        p(f"    corpo simples no extraido: {len(corpo_b)} blocos, {sum(b['chars'] for b in corpo_b)} chars | "
          f"outros blocos no extraido: {len(outros)}, {sum(b['chars'] for b in outros)} chars | "
          f"texto do artigo fora do extraido: {len(nao)} blocos, {sum(b['chars'] for b in nao)} chars")
        for b in outros[:20]:
            p(f"    #{b['pos']} {'dentro' if b['dentro'] else 'FORA'} | regiao {b['regiao']} | {b.get('seletor', b['tag'])} | "
              f"{b['chars']} chars | links {b['links']} | molde {'sim' if b['h'] in rep else 'nao'} | "
              f"dominios externos: {', '.join(b.get('hosts', [])) or '-'}")
        if len(outros) > 20:
            p(f"    ... mais {len(outros) - 20} blocos")
        if nao:
            agg = Counter()
            for b in nao:
                agg[(b["regiao"], b["tag"])] += b["chars"]
            p("    no artigo e fora do extraido (regiao | bloco | chars): " +
              "; ".join(f"{reg} | {tag} | {c}" for (reg, tag), c in agg.most_common(4)))

    p("\n--- D) Titulo (descritivo): titulo extraido x H1, og:title e <title> ---")
    p("fonte | paginas | H1 (mediana por pagina) | titulo = algum H1 | titulo = og:title | titulo = <title> | "
      "titulo dentro do <title> | H1 = og:title")
    for f in sorted(por_f):
        rs = por_f[f]
        p(f"{f} | {len(rs)} | {mediana([r['n_h1'] for r in rs])} | {sum(r['h1_igual_titulo'] for r in rs)} | "
          f"{sum(r['og_igual_titulo'] for r in rs)} | {sum(r['title_igual_titulo'] for r in rs)} | "
          f"{sum(r['titulo_no_title'] for r in rs)} | {sum(r['h1_igual_og'] for r in rs)}")
    erros = Counter(r["erro"] for r in res if r["erro"])
    if erros:
        p(f"\npaginas nao analisadas: {dict(erros)}")
    p("\nNada foi gravado no projeto. Nenhum texto de noticia foi impresso.")
    return "\n".join(L)


def executar(raiz: Path, processos: int, sha: str | None = SHA_COLETOR) -> int:
    carregar_coletor(raiz, sha)
    df = ler_publicacao(raiz)
    vn6 = pd.read_csv(raiz / VN6 / "cd07b_vn6_resultado.csv", dtype=str, keep_default_na=False)
    corpus = df[(df["janela"].isin(["dentro", "sem_data"])) & (df["nao_html"] != "1") & (df["erro_extracao"] == "")]
    alvo = corpus[corpus["fonte"].isin(FONTES_HTML)]
    falhas = set(vn6.loc[vn6["ok"] == "0", "url"])
    extras = df[df["url"].isin(falhas) & ~df["url"].isin(alvo["url"])]
    alvo = pd.concat([alvo, extras]).sort_values("url")
    tarefas = [(str(raiz), {k: x[k] for k in ("url", "fonte", "texto", "titulo", "warc_arquivo", "warc_posicao",
                                              "warc_tamanho")}, x["url"] in falhas)
               for x in alvo.to_dict("records")]
    print(f"Fontes analisadas no HTML: {', '.join(FONTES_HTML)} ({len(tarefas)} paginas; {processos} processos)", flush=True)
    barra = Barra(len(tarefas), "paginas analisadas")
    res = []
    with get_context("spawn").Pool(processos, initializer=_iniciar, initargs=(str(raiz), sha)) as pool:
        for k, r in enumerate(pool.imap(analisar, tarefas, chunksize=8), 1):
            res.append(r)
            barra(k)
    print(relatorio(df, res, vn6))
    return 0


# ----------------------------------------------------------------- self-test

def _registro_warc(url: str, corpo: bytes) -> bytes:
    http = b"HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\n\r\n" + corpo
    cab = (f"WARC/1.1\r\nWARC-Type: response\r\nWARC-Target-URI: {url}\r\nContent-Type: application/http; "
           f"msgtype=response\r\nContent-Length: {len(http)}\r\n\r\n").encode("utf-8")
    return gzip.compress(cab + http + b"\r\n\r\n")


def _self_test(raiz_real: Path) -> None:
    corpo = "O fundo imobiliario anunciou dividendos de um real por cota aos cotistas neste mes. " * 8
    prop = "Aproveite a oferta do curso de investimentos com cupom de desconto exclusivo hoje mesmo"
    lateral = "Receba as melhores analises de fundos imobiliarios no seu email toda semana gratuitamente"
    coment = "Comentario do leitor sobre o assunto do video publicado acima pelo canal do site"
    with tempfile.TemporaryDirectory() as td:
        raiz = Path(td) / "proj"
        (raiz / "scripts").mkdir(parents=True)
        shutil.copy2(raiz_real / COLETOR, raiz / COLETOR)
        pasta = raiz / TEXTOS
        pasta.mkdir(parents=True)
        (raiz / VN6).mkdir(parents=True)
        warc = "data/text_corpus/raw/portais/x/cd07b_fase2_t.warc.gz"
        (raiz / warc).parent.mkdir(parents=True)
        meta, txt, vn6 = [], [], []
        with (raiz / warc).open("wb") as w:
            for f, n in (("daytradebrasil", 6), ("capitalizo", 6), ("orionresearch", 6), ("fiis", 3)):
                for i in range(n):
                    url = f"https://{f}.com.br/n{i}/"
                    curto = f"Video da semana numero {i} sobre fundos imobiliarios e dividendos mensais"
                    ci = corpo + f" numero {i}"
                    if f == "daytradebrasil":
                        video = "<iframe src='https://www.youtube.com/embed/abc'></iframe>" if i < 4 else ""
                        html = (f"<html><head><title>T{i} | Site</title></head><body><h1>Titulo {i}</h1>"
                                f"<main class='clr site-main' id='main'><div class='entry-content'><p>{curto}</p>{video}"
                                f"</div><div class='comments-area'><p>{coment} {i}</p></div></main></body></html>")
                        texto = curto if i < 4 else curto + "\n" + corpo
                    elif f == "capitalizo":
                        html = (f"<html><head><meta property='og:title' content='Titulo {i}'></head><body><h1>Titulo {i}</h1>"
                                f"<div class='elementor-widget elementor-widget-theme-post-content'><div class='elementor-widget-container'>"
                                f"<p>{ci}</p><p>{corpo[:300]} {i}</p><div class='elementor-element e-con cta-box'><p>"
                                f"<a href='https://lp.cursos.com/x'>{prop}</a></p></div><p>{corpo[:200]} {i}</p></div></div></body></html>")
                        texto = ci + "\n" + corpo[:300] + f" {i}\n" + (prop + "\n" if i < 4 else "") + corpo[:200] + f" {i}"
                    elif f == "orionresearch":
                        html = (f"<html><head><title>Orion</title><meta property='og:title' content='Titulo {i}'></head><body>"
                                f"<h1>Orion Research</h1><h1>Titulo {i}</h1><div class='elementor-widget elementor-widget-theme-post-content'>"
                                f"<div class='elementor-widget-container'><p>{ci}</p></div></div>"
                                f"<aside class='sidebar'><p>{lateral}</p></aside></body></html>")
                        texto = ci + ("\n" + lateral if i < 3 else "")
                    else:
                        html = f"<html><body><h1>T{i}</h1><article><p>{corpo}</p></article></body></html>"
                        texto = corpo
                    reg = _registro_warc(url, html.encode("utf-8"))
                    pos = w.tell()
                    w.write(reg)
                    meta.append({"url": url, "fonte": f, "janela": "dentro", "nao_html": "0", "erro_extracao": "",
                                 "warc_arquivo": warc, "warc_posicao": str(pos), "warc_tamanho": str(len(reg)),
                                 "marca_trecho_repetido": "0"})
                    txt.append({"url": url, "titulo": f"Titulo {i}" if f != "fiis" else "Outro", "texto": texto})
                    vn6.append({"item": f"{len(vn6) + 1:03d}", "estrato": "principal", "fonte": f, "url": url,
                                "completo": "sim", "lixo": "sim" if (f != "fiis" and i == 0) else "nao", "titulo_ok": "sim",
                                "ok": "0" if (f != "fiis" and i == 0) else "1"})
        pd.DataFrame(meta).to_csv(pasta / "cd07b_textos_meta.csv", index=False)
        pd.DataFrame(txt).to_parquet(pasta / "cd07b_textos.parquet", index=False)
        (pasta / "cd07b_textos_manifesto.json").write_text(json.dumps({"outputs_sha256": {
            n: sha256_arquivo(pasta / n) for n in ("cd07b_textos_meta.csv", "cd07b_textos.parquet")}}), encoding="utf-8")
        pd.DataFrame(vn6).to_csv(raiz / VN6 / "cd07b_vn6_resultado.csv", index=False)
        antes = sorted(str(p.relative_to(raiz)) for p in raiz.rglob("*"))
        global MIN_REPETE
        min_rep, MIN_REPETE = MIN_REPETE, 3
        buf = io.StringIO()
        import contextlib
        try:
            with contextlib.redirect_stdout(buf):
                assert executar(raiz, 2, sha=None) == 0
        finally:
            MIN_REPETE = min_rep
        out = buf.getvalue()
        ok = 0

        def checa(cond, msg):
            nonlocal ok
            assert cond, f"{msg}\n{out}"
            ok += 1
        checa(sorted(str(p.relative_to(raiz)) for p in raiz.rglob("*") if "__pycache__" not in str(p)) ==
              [x for x in antes if "__pycache__" not in x], "o diagnostico gravou no projeto")
        # A) linhas de molde: capitalizo tem a chamada em 4 paginas (>= 3) e o trecho do corpo em 6
        checa("capitalizo | 6 |" in out and "orionresearch | 6 |" in out, "A: fontes")
        # B) video: 4 paginas do daytradebrasil com video, comentario fora do extraido
        checa("daytradebrasil | 6 | 4 |" in out, "B: 4 paginas com video no artigo")
        checa("div.comments-area | p |" in out, "B: comentarios no artigo e fora do extraido")
        # C) o invólucro do Elementor nao conta mais como propaganda
        checa("div.elementor-widget-container" not in out.split("--- C)")[1].split("--- E)")[0], "C: invólucro excluido")
        checa("div.cta-box e-con elementor-element | paginas 6 | no extraido 4" in out, "C: bloco interno com a chamada")
        checa("div.cta-box e-con elementor-element | p | 4 |" in out.split("--- E)")[1], "E: chamada dentro do artigo")
        # E) orionresearch: barra lateral de fora do artigo entrou em 3 paginas
        checa("aside.sidebar | p | 3 |" in out, "E: regiao de fora que entrou")
        checa("orionresearch: fracao do extraido vinda de fora do artigo" in out and "paginas com mais de 10%: 3 de 6" in out,
              "E: fracao de fora")
        # F) molde: a chamada do capitalizo (link externo) e a lateral do orion
        fsec = out.split("--- F)")[1].split("--- G)")[0]
        checa("capitalizo: limite 3 paginas" in fsec and "| 6 | 4 |" in fsec and "| sim" in fsec, "F: molde do capitalizo")
        # G) mapa das falhas, com dominio externo e regiao de fora
        gsec = out.split("--- G)")[1].split("--- D)")[0]
        checa("capitalizo item" in gsec and "dominios externos: cursos.com" in gsec, "G: chamada com dominio externo")
        checa("orionresearch item" in gsec and "FORA | regiao aside.sidebar" in gsec, "G: bloco de fora")
        checa("daytradebrasil item" in gsec and "videos no artigo 1" in gsec, "G: video na falha")
        # D) titulo: orion tem 2 H1 e og:title igual ao titulo
        checa("orionresearch | 6 | 2.0 | 6 | 6 | 0 | 0 | 6" in out, "D: titulo x og:title x <title>")
        checa(all(s[:40].lower() not in out.lower() for s in (corpo, prop, lateral, coment)), "texto impresso")
        # publicacao alterada: para sem analisar
        (pasta / "cd07b_textos_meta.csv").write_text("x", encoding="utf-8")
        try:
            executar(raiz, 1, sha=None)
            raise AssertionError("publicacao alterada aceita")
        except SystemExit:
            ok += 1
    print(f"DIAG-VN6-TESTE: APROVADO (revisao 1.1.0; {ok} verificacoes; nada gravado; nenhum texto impresso)")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--processos", type=int, default=8)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        _self_test(a.root.resolve())
        return 0
    return executar(a.root.resolve(), max(1, a.processos))


if __name__ == "__main__":
    sys.exit(main())
