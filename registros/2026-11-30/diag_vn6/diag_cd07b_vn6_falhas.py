#!/usr/bin/env python3
"""Diagnostico da V-N6 reprovada (CD07b, fase 2), so leitura. Nada e gravado no projeto.

Mede, por site, os problemas apontados pelo usuario na conferencia de 30/11/2026, sem imprimir texto de
noticia (D2): so contagens, tamanhos e seletores HTML (tag, classe, id).
  A) todas as fontes: paginas no corpus, tamanho do texto extraido e paginas cujo texto extraido tem a
     mensagem de erro de JavaScript;
  B) fontes com a mensagem (daytradebrasil e outras que aparecerem): o HTML guardado no WARC tem o corpo da
     noticia? (texto no conteiner do artigo, articleBody do JSON-LD, mensagem no HTML visivel);
  C) fontes com propaganda (capitalizo, investidor10, orionresearch, investnews): blocos dentro do conteiner do
     artigo com classe ou id de propaganda e quantos tem o texto dentro do texto extraido; nas paginas da V-N6
     com falha, os blocos do conteiner que entraram no texto extraido;
  D) titulo (descritivo): paginas em que o H1 difere do titulo extraido.
Le: staging/cd07b_textos_v1 (conferida pelo manifesto), staging/cd07b_vn6_v1 (sem texto) e o WARC, com o coletor
1.2.0 instalado (conferido pelo sha256) para ler o WARC e decodificar o HTML.
Uso: python diag_cd07b_vn6_falhas.py [--root .] [--processos 8] [--self-test]
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import importlib.util
import io
import json
import re
import shutil
import statistics
import sys
import tempfile
import time
from collections import Counter, defaultdict
from multiprocessing import get_context
from pathlib import Path

import pandas as pd

VERSAO = "diag_cd07b_vn6_falhas 1.0.0"
SHA_COLETOR = "b11ae1a58a62dfe9141eb45a18db6bd57fb29fa8830a976c461b25e7488a3522"   # coletor 1.2.0
COLETOR = "scripts/cd07b_coletar_portais.py"
TEXTOS = "data/text_corpus/staging/cd07b_textos_v1"
VN6 = "data/text_corpus/staging/cd07b_vn6_v1"
FONTES_PROPAGANDA = ["capitalizo", "investidor10", "orionresearch", "investnews"]
RE_JS = re.compile(r"executar o javascript|ocorreu um erro|habilite o javascript|ative o javascript|"
                   r"enable javascript|javascript is disabled|javascript desativado", re.I)
RE_PROP = re.compile(r"(?:^|[-_\s])(ads?|adv\w*|advert\w*|anunci\w*|publicidade|banner\w*|promo\w*|cta|newsletter\w*|"
                     r"patrocin\w*|sponsor\w*|widget\w*|related|relacionad\w*|leia-?tambem|veja-?tambem|leia_tambem|"
                     r"share\w*|social\w*|compartilh\w*|popup|modal|subscribe\w*|inscri\w*|curso\w*|oferta\w*|"
                     r"cupo\w*|whatsapp|telegram|carteira-recomendada|lead\w*|form\w*|ebook\w*|e-book\w*)"
                     r"(?:$|[-_\s\d])", re.I)
TAGS_SUSPEITAS = ("iframe", "ins", "aside", "form", "figure")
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


def palavras(s: str) -> set:
    return set(re.findall(r"\w{3,}", (s or "").lower()))


def mediana(v):
    return round(statistics.median(v), 1) if v else None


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


def chave_el(el) -> str:
    cls = " ".join(sorted(t for t in (el.get("class") or "").split() if RE_PROP.search(" " + t + " ")))
    if not cls:
        cls = " ".join(sorted((el.get("class") or "").split())[:3])
    i = el.get("id") or ""
    i = re.sub(r"\d+", "N", i)
    return f"{el.tag}" + (f".{cls}" if cls else "") + (f"#{i}" if i else "")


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
    ext_n, ext_p = norm(ext), palavras(ext)
    out["html_chars"] = len(html_txt)
    # JSON-LD articleBody
    corpo_ld = 0
    for s in doc.xpath("//script[@type='application/ld+json']/text()"):
        for m in re.finditer(r'"articleBody"\s*:\s*"((?:[^"\\]|\\.)*)"', s):
            corpo_ld = max(corpo_ld, len(m.group(1)))
    out["articlebody_chars"] = corpo_ld
    out["noscript_com_mensagem"] = int(any(RE_JS.search(t or "") for t in doc.xpath("//noscript//text()")))
    for el in doc.xpath("//script|//style|//template|//svg"):
        el.drop_tree()
    visivel = doc.text_content()
    out["html_visivel_com_mensagem"] = int(bool(RE_JS.search(visivel)))
    out["extraido_com_mensagem"] = int(bool(RE_JS.search(ext)))
    out["extraido_chars"] = len(ext)
    out["extraido_chars_sem_mensagem"] = len("\n".join(l for l in ext.split("\n") if not RE_JS.search(l)))
    # conteiner principal: o que cobre mais palavras do texto extraido (empate: o maior texto)
    melhor, cobre, ctexto = None, -1.0, ""
    for xp in XP_CONTEINERES:
        for el in doc.xpath(xp):
            t = el.text_content()
            pw = palavras(t)
            c = len(ext_p & pw) / len(ext_p) if ext_p else 0.0
            if c > cobre or (c == cobre and len(t) > len(ctexto)):
                melhor, cobre, ctexto = el, c, t
    out["conteiner"] = chave_el(melhor) if melhor is not None else ""
    out["conteiner_chars"] = len(norm(ctexto))
    out["conteiner_paragrafos"] = len(melhor.xpath(".//p")) if melhor is not None else 0
    out["cobertura_extraido_no_conteiner"] = round(cobre, 3) if cobre >= 0 else None
    # blocos de propaganda dentro do conteiner (so os mais externos)
    blocos = []
    if melhor is not None:
        vistos = set()
        for el in melhor.iter():
            if not isinstance(el.tag, str) or el is melhor:
                continue
            if any(a in vistos for a in el.iterancestors()):
                continue
            alvo = el.tag in TAGS_SUSPEITAS or RE_PROP.search(" " + (el.get("class") or "") + " " + (el.get("id") or "") + " ")
            if not alvo:
                continue
            vistos.add(el)
            t = norm(el.text_content())
            dentro = int(len(t) >= 20 and t[:160] in ext_n)
            blocos.append({"seletor": chave_el(el), "chars": len(t), "no_extraido": dentro})
    out["blocos"] = blocos
    # filhos do conteiner que entraram no extraido (so nas paginas da V-N6 com falha)
    if detalhar and melhor is not None:
        filhos = []
        for el in melhor.iterchildren():
            if not isinstance(el.tag, str):
                continue
            t = norm(el.text_content())
            if len(t) < 20:
                continue
            filhos.append({"tag": el.tag, "classe": (el.get("class") or "")[:80], "id": (el.get("id") or "")[:40],
                           "chars": len(t), "no_extraido": int(t[:160] in ext_n)})
        out["filhos"] = filhos
    # titulo (descritivo)
    h1 = [norm(h.text_content()) for h in doc.xpath("//h1") if norm(h.text_content())]
    out["tem_h1"] = int(bool(h1))
    out["h1_igual_titulo"] = int(bool(h1) and norm(x["titulo"]) in h1)
    linhas = [norm(l) for l in ext.split("\n") if norm(l)][:3]
    out["h1_no_inicio_do_texto"] = int(bool(h1) and any(l in h1 for l in linhas))
    return out


# ----------------------------------------------------------------- relatorio

def relatorio(df: pd.DataFrame, res: list[dict], vn6: pd.DataFrame, fontes_js: list[str]) -> str:
    L = []
    p = L.append
    corpus = df[(df["janela"].isin(["dentro", "sem_data"])) & (df["nao_html"] != "1") & (df["erro_extracao"] == "")]
    p(f"=== {VERSAO} | paginas no corpus: {len(corpus)} | paginas analisadas no HTML: {len(res)} ===")
    p("\n--- A) Por fonte: tamanho do texto extraido e mensagem de erro de JavaScript no texto extraido ---")
    p("fonte | paginas | chars mediana | p10 | com mensagem JS | curtas (<300)")
    for f, g in corpus.groupby("fonte"):
        n = g["texto"].str.len()
        js = int(g["texto"].map(lambda t: bool(RE_JS.search(t))).sum())
        p(f"{f} | {len(g)} | {n.median():.0f} | {n.quantile(0.1):.0f} | {js} | {int((n < 300).sum())}")
    por_f = defaultdict(list)
    for r in res:
        por_f[r["fonte"]].append(r)
    p("\n--- B) Fontes com a mensagem de JavaScript: o corpo da noticia esta no HTML guardado? ---")
    for f in fontes_js:
        rs = [r for r in por_f.get(f, []) if not r["erro"]]
        if not rs:
            continue
        com = [r for r in rs if r["extraido_com_mensagem"]]
        p(f"{f}: {len(rs)} paginas analisadas; texto extraido com a mensagem: {len(com)}")
        for nome, grupo in (("com a mensagem", com), ("sem a mensagem", [r for r in rs if not r["extraido_com_mensagem"]])):
            if not grupo:
                continue
            p(f"  [{nome}] {len(grupo)} paginas | extraido chars mediana {mediana([r['extraido_chars'] for r in grupo])}"
              f" (sem a linha da mensagem {mediana([r['extraido_chars_sem_mensagem'] for r in grupo])})"
              f" | conteiner chars mediana {mediana([r['conteiner_chars'] for r in grupo])}"
              f" | paragrafos no conteiner mediana {mediana([r['conteiner_paragrafos'] for r in grupo])}"
              f" | articleBody >= 500: {sum(1 for r in grupo if r['articlebody_chars'] >= 500)}"
              f" | conteiner >= 500 chars: {sum(1 for r in grupo if r['conteiner_chars'] >= 500)}"
              f" | mensagem no HTML visivel: {sum(r['html_visivel_com_mensagem'] for r in grupo)}"
              f" | mensagem em <noscript>: {sum(r['noscript_com_mensagem'] for r in grupo)}")
            p(f"     conteineres: {dict(Counter(r['conteiner'] for r in grupo).most_common(4))}")
    p("\n--- C) Propaganda: blocos dentro do conteiner do artigo (so seletores; o texto nao e impresso) ---")
    for f in sorted(por_f):
        if f not in FONTES_PROPAGANDA and f not in fontes_js:
            continue
        rs = [r for r in por_f[f] if not r["erro"]]
        if not rs:
            continue
        agg = defaultdict(lambda: [0, 0, []])
        for r in rs:
            vistos = set()
            for b in r["blocos"]:
                a = agg[b["seletor"]]
                if b["seletor"] not in vistos:
                    a[0] += 1
                    vistos.add(b["seletor"])
                a[1] += b["no_extraido"]
                a[2].append(b["chars"])
        com_prop = sum(1 for r in rs if any(b["no_extraido"] for b in r["blocos"]))
        p(f"{f}: {len(rs)} paginas; com algum bloco suspeito dentro do texto extraido: {com_prop}"
          f" ({com_prop / len(rs):.1%}); conteineres: {dict(Counter(r['conteiner'] for r in rs).most_common(3))}")
        p("  seletor | paginas com o bloco | blocos no texto extraido | chars mediana")
        for sel, (npag, nin, ch) in sorted(agg.items(), key=lambda kv: (-kv[1][1], -kv[1][0]))[:15]:
            p(f"  {sel} | {npag} | {nin} | {mediana(ch)}")
    p("\n--- C2) Paginas da V-N6 com falha: filhos do conteiner que entraram no texto extraido ---")
    falhas = vn6[(vn6["ok"] == "0")]
    por_url = {r["url"]: r for r in res}
    for _, l in falhas.sort_values(["fonte", "item"]).iterrows():
        r = por_url.get(l["url"])
        if r is None or r.get("erro"):
            p(f"{l['fonte']} item {l['item']}: {'nao analisada' if r is None else r['erro']}")
            continue
        p(f"{l['fonte']} item {l['item']} | conteiner {r['conteiner']} ({r['conteiner_chars']} chars; cobre "
          f"{r['cobertura_extraido_no_conteiner']} do extraido) | extraido {r['extraido_chars']} chars | "
          f"mensagem JS no extraido: {r['extraido_com_mensagem']}")
        for c in r.get("filhos", []):
            if c["no_extraido"]:
                p(f"    {c['tag']} class='{c['classe']}' id='{c['id']}' | {c['chars']} chars")
    p("\n--- D) Titulo (descritivo): H1 da pagina x titulo extraido, nas paginas analisadas ---")
    for f in sorted(por_f):
        rs = [r for r in por_f[f] if not r["erro"]]
        if rs:
            p(f"{f}: {len(rs)} | com H1 {sum(r['tem_h1'] for r in rs)} | titulo extraido = H1 "
              f"{sum(r['h1_igual_titulo'] for r in rs)} | H1 nas 3 primeiras linhas do texto {sum(r['h1_no_inicio_do_texto'] for r in rs)}")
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
    js = corpus.groupby("fonte")["texto"].apply(lambda s: int(s.map(lambda t: bool(RE_JS.search(t))).sum()))
    fontes_js = sorted(js[js > 0].index.tolist())
    fontes = sorted(set(fontes_js) | set(FONTES_PROPAGANDA))
    alvo = corpus[corpus["fonte"].isin(fontes)]
    falhas = set(vn6.loc[vn6["ok"] == "0", "url"])
    extras = df[df["url"].isin(falhas) & ~df["url"].isin(alvo["url"])]
    alvo = pd.concat([alvo, extras]).sort_values("url")
    tarefas = [(str(raiz), {k: x[k] for k in ("url", "fonte", "texto", "titulo", "warc_arquivo", "warc_posicao",
                                              "warc_tamanho")}, x["url"] in falhas)
               for x in alvo.to_dict("records")]
    print(f"Fontes analisadas no HTML: {', '.join(fontes)} ({len(tarefas)} paginas; {processos} processos)", flush=True)
    barra = Barra(len(tarefas), "paginas analisadas")
    res = []
    with get_context("spawn").Pool(processos, initializer=_iniciar, initargs=(str(raiz), sha)) as pool:
        for k, r in enumerate(pool.imap(analisar, tarefas, chunksize=8), 1):
            res.append(r)
            barra(k)
    print(relatorio(df, res, vn6, fontes_js))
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
            for f, n in (("daytradebrasil", 6), ("capitalizo", 5), ("fiis", 3)):
                for i in range(n):
                    url = f"https://{f}.com.br/n{i}/"
                    if f == "daytradebrasil":
                        html = (f"<html><head><title>T{i}</title></head><body><noscript>Ocorreu um erro. Nao e possivel "
                                f"executar o JavaScript.</noscript><h1>Titulo {i}</h1><div class='entry-content'><p>{corpo}</p>"
                                f"</div></body></html>")
                        texto = ("Ocorreu um erro.\nNão é possível executar o JavaScript.\n" + corpo) if i < 4 else corpo
                    elif f == "capitalizo":
                        html = (f"<html><body><h1>Titulo {i}</h1><article><p>{corpo}</p><div class='banner-meio ad-slot'>"
                                f"<p>{prop}</p></div><p>{corpo[:200]}</p></article></body></html>")
                        texto = corpo + "\n" + (prop + "\n" if i < 3 else "") + corpo[:200]
                    else:
                        html = f"<html><body><h1>T{i}</h1><article><p>{corpo}</p></article></body></html>"
                        texto = corpo
                    reg = _registro_warc(url, html.encode("utf-8"))
                    pos = w.tell()
                    w.write(reg)
                    meta.append({"url": url, "fonte": f, "janela": "dentro", "nao_html": "0", "erro_extracao": "",
                                 "warc_arquivo": warc, "warc_posicao": str(pos), "warc_tamanho": str(len(reg))})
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
        buf = io.StringIO()
        import contextlib
        with contextlib.redirect_stdout(buf):
            assert executar(raiz, 2, sha=None) == 0
        out = buf.getvalue()
        assert sorted(str(p.relative_to(raiz)) for p in raiz.rglob("*") if "__pycache__" not in str(p)) == \
            [x for x in antes if "__pycache__" not in x], "o diagnostico gravou no projeto"
        assert "daytradebrasil | 6 |" in out and "| 4 | 0" in out, out          # 4 com a mensagem, 0 curtas
        assert "[com a mensagem] 4 paginas" in out and "mensagem em <noscript>: 4" in out, out
        assert "conteiner >= 500 chars: 4" in out, out                          # o corpo esta no HTML
        assert "capitalizo: 5 paginas; com algum bloco suspeito dentro do texto extraido: 3 (60.0%)" in out, out
        assert "div.ad-slot banner-meio | 5 | 3 |" in out, out
        assert "capitalizo item 007" in out and "daytradebrasil item 001" in out, out
        assert "capitalizo: 5 | com H1 5 | titulo extraido = H1 5" in out and "\nfiis:" not in out, out
        assert corpo[:40].lower() not in out.lower() and prop[:30].lower() not in out.lower(), "texto impresso"
        # publicacao alterada: para sem analisar
        (pasta / "cd07b_textos_meta.csv").write_text("x", encoding="utf-8")
        try:
            executar(raiz, 1, sha=None)
            raise AssertionError("publicacao alterada aceita")
        except SystemExit:
            pass
    print("DIAG-VN6-TESTE: APROVADO (10 verificacoes; nada gravado; nenhum texto impresso)")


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
