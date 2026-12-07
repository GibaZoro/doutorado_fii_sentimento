"""CD07b - diagnostico da regra M1a da limpeza 1.0.0 (so leitura).

Por que: na cd07b_textos_v2, parte das paginas de investidor10 e de daytradebrasil ficou com menos de 20% do texto da
v1. Este diagnostico mostra onde o texto se perde, para basear a revisao 1.0.1 da limpeza.

O que faz, em cada fonte com regra de site (M1a): sorteia, com semente fixa, ate N paginas 'ruins' (texto v2 com menos
de 20% do texto v1) e N 'boas' (60% ou mais), so do corpus (HTML, sem erro, janela dentro ou sem data). Para cada uma,
le o HTML do WARC e:
  - conta os elementos do seletor de conteudo e o tamanho de cada um;
  - re-extrai a pagina inteira (como na v1) e o recorte (como na v2), com a trafilatura 2.4.0 e as mesmas opcoes;
  - localiza no HTML cada linha da extracao da v1 (o menor elemento que a contem) e diz se ela ficou fora do recorte,
    saiu com os blocos removidos, foi mantida ou foi perdida pela trafilatura no recorte;
  - soma os caracteres por caminho de tags e classes (dentro do recorte e fora dele);
  - acha o menor elemento da pagina que contem 80% dos caracteres das linhas da v1;
  - mede a cobertura das linhas da v1 que estao dentro do recorte em 5 extracoes, so para o diagnostico: a mesma da v2,
    favor_recall, o recorte dentro de <article>, a poda (a pagina com os ancestrais do recorte, sem os irmaos) e o
    texto bruto do recorte (limite superior).
D2: o relatorio nao tem nenhuma linha de texto das paginas: so URLs (que ja estao no espelho), tags, classes e numeros.
Antes de gravar, uma trava confere que nenhuma linha de 20 ou mais caracteres das paginas lidas aparece no relatorio,
inteira ou em parte (6 palavras seguidas); as URLs nao entram na conferencia.
Nada e gravado em data/. Le: scripts/cd07b_limpar_textos.py 1.0.0 (conferido pelo sha256), o coletor 1.2.0 (conferido
pela propria limpeza), o WARC e staging/cd07b_textos_v2/cd07b_textos_meta.csv.
Uso: python cd07b_diag_m1a.py [--root .] [--fontes a,b] [--n 8] [--semente 20261142] --saida relatorio.txt
"""
from __future__ import annotations

import argparse
import bisect
import copy
import hashlib
import importlib.util
import random
import re
import statistics
import sys
import time
import warnings
from collections import Counter, defaultdict
from pathlib import Path

REVISAO = "1.0.0"
SHA_LIMPEZA = "7512173a5a8f47dceb2d6ae4ff63c0bd1b13e430a1450a9b0208b6dd9c6a98c9"     # limpeza 1.0.0
LIMPEZA = "scripts/cd07b_limpar_textos.py"
META_V2 = "data/text_corpus/staging/cd07b_textos_v2/cd07b_textos_meta.csv"
SEMENTE = 20261142
LIM_RUIM, LIM_BOA = 0.2, 0.6
FRACAO_LOCAL = 0.8
PALAVRAS_TRAVA = 6               # trava D2: 6 palavras seguidas de uma linha da pagina barram o relatorio
BLOCOS_DIAG = ("p", "li", "tr", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "pre", "dd", "dt",
               "figcaption", "caption", "address")
CONTEINERES = ("div", "section", "article", "main", "aside", "header", "footer", "nav", "ul", "ol", "dl", "table",
               "tbody", "thead", "form", "span", "figure", "body", "a", "strong", "em", "b", "i", "label", "small")
VARIANTES = ("mesma", "recall", "article", "poda", "bruto")


def sha256_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def carregar_limpeza(raiz: Path, sha_esperado: str | None):
    p = raiz / LIMPEZA
    if not p.exists():
        raise SystemExit(f"Limpeza nao encontrada: {p}")
    sha = sha256_arquivo(p)
    if sha_esperado and sha != sha_esperado:
        raise SystemExit(f"Limpeza com sha256 inesperado ({sha[:12]}...); esperada a 1.0.0 ({sha_esperado[:12]}...).")
    spec = importlib.util.spec_from_file_location("cd07b_limpeza_diag", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, sha


# ----------------------------------------------------------------- barra de progresso (uma linha, no lugar)

class Barra:
    def __init__(self, total: int):
        self.total, self.t0, self.ultimo = max(1, total), time.monotonic(), -1.0

    def __call__(self, feitos: int, forcar: bool = False) -> None:
        agora = time.monotonic()
        if not forcar and agora - self.ultimo < 0.3 and feitos < self.total:
            return
        self.ultimo = agora
        p = feitos / self.total
        s = int(agora - self.t0)
        sys.stderr.write(f"\r[{'#' * int(p * 20):<20}] {int(p * 100):3d}%  {feitos} de {self.total} paginas  "
                         f"{s // 60}:{s % 60:02d}  ")
        if feitos >= self.total:
            sys.stderr.write("concluido\n")
        sys.stderr.flush()


# ----------------------------------------------------------------- descricao de elementos (sem texto)

def desc(e) -> str:
    """tag.classe1.classe2#id, sem texto do elemento."""
    if not isinstance(e.tag, str):
        return "?"
    cls = [c[:30] for c in (e.get("class") or "").split()][:2]
    i = (e.get("id") or "")[:30]
    return e.tag + "".join("." + c for c in cls) + (f"#{i}" if i else "")


def nomeado(e) -> bool:
    return bool((e.get("class") or "").strip() or (e.get("id") or "").strip())


def ancestrais(e) -> list:
    """Do proprio elemento ate a raiz."""
    return [e] + list(e.iterancestors())


def caminho_dentro(e, C, niveis: int = 3) -> str:
    """Caminho do filho do recorte ate o elemento: os primeiros niveis e a tag do elemento."""
    cadeia = []
    for a in ancestrais(e):
        if a is C:
            break
        cadeia.append(a)
    cadeia.reverse()
    if not cadeia:
        return "(o proprio recorte)"
    partes = [desc(a) for a in cadeia[:niveis]]
    if len(cadeia) > niveis:
        partes += ["...", cadeia[-1].tag]
    return " > ".join(partes)


def caminho_pagina(e, niveis: int = 3) -> str:
    """Os ultimos ancestrais com classe ou id (de cima para baixo) e a tag do elemento."""
    nomes = [a for a in ancestrais(e)[1:] if nomeado(a)][:niveis]
    nomes.reverse()
    return " > ".join([desc(a) for a in nomes] + [desc(e) if nomeado(e) else e.tag]) or e.tag


def caminho_cheio(e, niveis: int = 5) -> str:
    cad = [a for a in ancestrais(e) if isinstance(a.tag, str) and a.tag != "html"][:niveis]
    cad.reverse()
    return " > ".join(desc(a) for a in cad)


def relacao(e, C) -> str:
    if e is C:
        return "= recorte"
    if C in set(e.iterancestors()):
        return "dentro do recorte"
    if e in set(C.iterancestors()):
        return "contem o recorte"
    return "fora do recorte"


# ----------------------------------------------------------------- uma pagina

def extrair(traf, html: str, url: str, opcoes: dict) -> str:
    d = traf.bare_extraction(html, url=url, **opcoes)
    return (getattr(d, "text", "") or "") if d is not None else ""


def podar(doc, C, lim, regra):
    """Copia da pagina com a cadeia de ancestrais do recorte e sem os irmaos; blocos removidos como na regra."""
    import lxml.html
    cp = copy.deepcopy(doc)
    Cc = cp.getroottree().xpath(doc.getroottree().getpath(C))[0]
    lim.remover_blocos(Cc, regra["remover"])
    filho = Cc
    for pai in Cc.iterancestors():
        for irmao in list(pai):
            if irmao is filho or not isinstance(irmao.tag, str):
                continue
            if pai.tag == "html" and irmao.tag == "head":
                continue
            irmao.drop_tree()
        filho = pai
    return lxml.html.tostring(cp, encoding="unicode", method="html")


def analisar(lim, col, traf, raiz: Path, x: dict) -> tuple[dict, set]:
    """Devolve (resultado sem texto, conjunto das linhas normalizadas lidas, para a trava D2). Um erro numa pagina fica
    registrado nela e o diagnostico segue."""
    lidas: set = set()
    try:
        return _analisar(lim, col, traf, raiz, x, lidas)
    except Exception as e:
        return ({"url": x["url"], "fonte": x["fonte"], "grupo": x["grupo"],
                 "erro": f"{type(e).__name__} na analise: {str(e)[:80]}"}, lidas)


def _analisar(lim, col, traf, raiz: Path, x: dict, lidas: set) -> tuple[dict, set]:
    import lxml.html
    n2 = lim.norm2
    minc = lim.MOLDE_MIN_CHARS
    r = {"url": x["url"], "fonte": x["fonte"], "grupo": x["grupo"], "erro": ""}
    try:
        html_txt, sha_payload = lim.ler_html(col, raiz, x)
        doc = lxml.html.document_fromstring(re.sub(r"^\s*<\?xml[^>]*\?>", "", html_txt))
    except Exception as e:
        r["erro"] = f"{type(e).__name__}: {str(e)[:80]}"
        return r, lidas
    r["sha_ok"] = int(sha_payload == x["sha256_original"])
    regra = lim.REGRAS_SITE[x["fonte"]]
    url = x["url_final"] or x["url"]
    opc = dict(col.TRAFILATURA_OPCOES)
    t0 = extrair(traf, html_txt, url, opc)
    r["v1_igual"] = int(hashlib.sha256(t0.encode("utf-8")).hexdigest() == x["sha256_extraido_v1"])
    cands = lim.externos(doc.xpath(lim.css_para_xpath(regra["conteudo"], False)))
    r["seletor"] = regra["conteudo"]
    r["candidatos"] = sorted((lim.tam_texto(c) for c in cands), reverse=True)
    C, _ = lim.achar_conteudo(doc, regra)
    # textos normalizados dos elementos (para localizar as linhas e para a trava D2)
    tex = {}
    for e in doc.iter():
        if isinstance(e.tag, str) and (e.tag in BLOCOS_DIAG or e.tag in CONTEINERES):
            tex[e] = n2(lim.texto(e))
            if e.tag in BLOCOS_DIAG and len(tex[e]) >= minc:
                lidas.add(tex[e])
    linhas = [(n2(l), len(l.strip())) for l in t0.split("\n")]
    linhas = [(k, c) for k, c in linhas if len(k) >= minc]
    lidas |= {k for k, _ in linhas}
    r["v1_linhas"], r["v1_chars"] = len(linhas), sum(c for _, c in linhas)
    # onde fica cada linha da v1 (o menor elemento que a contem)
    elementos = sorted(tex, key=lambda e: len(tex[e]))
    tamanhos = [len(tex[e]) for e in elementos]
    local = []
    for k, c in linhas:
        i0 = bisect.bisect_left(tamanhos, len(k))
        el = next((e for e in elementos[i0:] if k in tex[e]), None)
        local.append((k, c, el))
    # menor elemento com FRACAO_LOCAL dos caracteres das linhas localizadas
    acum: Counter = Counter()
    total_loc = 0
    for k, c, el in local:
        if el is None:
            continue
        total_loc += c
        for a in ancestrais(el):
            acum[a] += c
    alvo = [e for e in acum if acum[e] >= FRACAO_LOCAL * total_loc and e in tex]
    if alvo:
        m = min(alvo, key=lambda e: len(tex[e]))
        r["local80"] = (caminho_cheio(m), len(tex[m]), relacao(m, C) if C is not None else "sem recorte",
                        round(acum[m] / max(1, r["v1_chars"]), 2))
    if C is None:
        r["sem_conteudo"] = 1
        r["lugar"] = Counter({"fora": sum(c for _, c, el in local if el is not None),
                              "nao_localizada": sum(c for _, c, el in local if el is None)})
        r["fora_por_caminho"] = Counter()
        for k, c, el in local:
            if el is not None:
                r["fora_por_caminho"][caminho_pagina(el)] += c
        return r, lidas
    r["recorte_chars"] = lim.tam_texto(C)
    # alvos da remocao (no documento original, sem remover)
    alvos = []
    for s in regra["remover"]:
        alvos += C.xpath(lim.css_para_xpath(s, True))
    alvos = lim.externos(alvos)
    rem = sum(lim.tam_texto(e) for e in alvos)
    aplicada = not (r["recorte_chars"] and rem / r["recorte_chars"] > lim.LIMITE_REMOCAO)
    r["remocao"] = (len(alvos), rem, int(aplicada))
    alvos_set = set(alvos) if aplicada else set()
    # extracoes do recorte
    Cr = copy.deepcopy(C)
    lim.remover_blocos(Cr, regra["remover"])
    frag = lxml.html.tostring(Cr, encoding="unicode", method="html")
    cab = '<!DOCTYPE html><html><head><meta charset="utf-8"></head><body>'
    saidas = {
        "mesma": extrair(traf, f"{cab}{frag}</body></html>", url, opc),
        "recall": extrair(traf, f"{cab}{frag}</body></html>", url, {**opc, "favor_recall": True}),
        "article": extrair(traf, f"{cab}<article>{frag}</article></body></html>", url, opc),
        "poda": extrair(traf, podar(doc, C, lim, regra), url, opc),
    }
    for t in saidas.values():
        lidas |= {n2(l) for l in t.split("\n") if len(n2(l)) >= minc}
    norm_saida = {k: n2(v) for k, v in saidas.items()}
    norm_saida["bruto"] = n2(lim.texto(Cr))
    r["saida_chars"] = {k: len(v.strip()) for k, v in saidas.items()}
    r["saida_chars"]["bruto"] = lim.tam_texto(Cr)
    # lugar de cada linha da v1
    lugar: Counter = Counter()
    perdidas, fora = Counter(), Counter()
    perdidas_lin = Counter()
    dentro = []
    for k, c, el in local:
        if el is None:
            lugar["nao_localizada"] += c
            continue
        anc = ancestrais(el)
        if C not in anc:
            lugar["fora"] += c
            fora["(contem o recorte)" if el in set(C.iterancestors()) else caminho_pagina(el)] += c
            continue
        if any(a in alvos_set for a in anc):
            lugar["removidas"] += c
            continue
        dentro.append((k, c))
        if k in norm_saida["mesma"]:
            lugar["mantidas"] += c
        else:
            lugar["perdidas"] += c
            p = caminho_dentro(el, C)
            perdidas[p] += c
            perdidas_lin[p] += 1
    r["lugar"] = lugar
    r["perdidas_por_caminho"] = perdidas
    r["perdidas_linhas"] = perdidas_lin
    r["fora_por_caminho"] = fora
    tot_d = sum(c for _, c in dentro)
    r["cobertura"] = {v: (round(sum(c for k, c in dentro if k in norm_saida[v]) / tot_d, 2) if tot_d else None)
                      for v in VARIANTES}
    # composicao do recorte (sem texto)
    tags = Counter(e.tag for e in Cr.iter() if isinstance(e.tag, str))
    r["composicao"] = {t: tags.get(t, 0) for t in ("p", "table", "tr", "li", "h2", "h3", "div", "br", "iframe")}
    return r, lidas


# ----------------------------------------------------------------- relatorio

def fmt_counter(cn: Counter, linhas: Counter | None = None, n: int = 4) -> str:
    if not cn:
        return "-"
    return "; ".join(f"{k} ({v} car" + (f", {linhas[k]} lin" if linhas else "") + ")" for k, v in cn.most_common(n))


def pct(v) -> str:
    return "-" if v is None else f"{round(100 * v)}%"


def linhas_pagina(i: int, r: dict, x: dict) -> list[str]:
    out = [f"[{i}] {r['fonte']} | {r['grupo']} | {r['url']}"]
    if r.get("erro"):
        return out + [f"    ERRO: {r['erro']}"]
    out.append(f"    meta: v1 {x['n_chars_v1']} car, v2 {x['n_chars']} car (molde {x['molde_chars_removidos']}); "
               f"original igual ao WARC: {'sim' if r['sha_ok'] else 'NAO'}; re-extracao = v1: "
               f"{'sim' if r['v1_igual'] else 'NAO'}")
    cands = r["candidatos"]
    out.append(f"    seletor {r['seletor']}: {len(cands)} elemento(s), car {cands[:5]}"
               + (f" | remocao: {r['remocao'][0]} alvo(s), {r['remocao'][1]} car, "
                  f"{'aplicada' if r['remocao'][2] else 'NAO aplicada'}" if "remocao" in r else " | SEM o seletor"))
    lg = r["lugar"]
    out.append(f"    linhas da v1: {r['v1_linhas']} ({r['v1_chars']} car): fora do recorte {lg.get('fora', 0)} | "
               f"removidas pelos blocos {lg.get('removidas', 0)} | mantidas {lg.get('mantidas', 0)} | "
               f"perdidas {lg.get('perdidas', 0)} | nao localizadas {lg.get('nao_localizada', 0)}")
    if "cobertura" in r:
        out.append("    extracao do recorte (car; cobertura das linhas da v1 de dentro do recorte): "
                   + " | ".join(f"{v} {r['saida_chars'][v]} ({pct(r['cobertura'][v])})" for v in VARIANTES))
        out.append("    composicao do recorte (tags): " + ", ".join(f"{t} {n}" for t, n in r["composicao"].items()))
        out.append("    perdidas, por caminho dentro do recorte: "
                   + fmt_counter(r["perdidas_por_caminho"], r["perdidas_linhas"]))
    out.append("    fora do recorte, por caminho: " + fmt_counter(r["fora_por_caminho"]))
    if "local80" in r:
        c, n, rel, f = r["local80"]
        out.append(f"    menor elemento com {int(FRACAO_LOCAL * 100)}% das linhas da v1: {c} ({n} car; {rel}; "
                   f"{round(100 * f)}% da v1)")
    return out


def resumo_grupo(fonte: str, grupo: str, rs: list[dict]) -> list[str]:
    ok = [r for r in rs if not r.get("erro")]
    out = [f"{fonte} | {grupo}: {len(rs)} pagina(s), {len(rs) - len(ok)} com erro"]
    if not ok:
        return out
    cob = {v: [r["cobertura"][v] for r in ok if r.get("cobertura") and r["cobertura"][v] is not None]
           for v in VARIANTES}
    out.append("    cobertura mediana das linhas da v1 de dentro do recorte: "
               + " | ".join(f"{v} {pct(statistics.median(cob[v])) if cob[v] else '-'}" for v in VARIANTES))
    lugar = Counter()
    for r in ok:
        lugar.update(r["lugar"])
    tot = sum(lugar.values()) or 1
    out.append("    linhas da v1 (soma): " + " | ".join(f"{k} {round(100 * v / tot)}%" for k, v in
                                                       sorted(lugar.items(), key=lambda kv: -kv[1])))
    paginas = Counter()
    chars = Counter()
    for r in ok:
        for p, c in r.get("perdidas_por_caminho", {}).items():
            paginas[p] += 1
            chars[p] += c
    if paginas:
        out.append("    perdidas, caminhos mais comuns: " + "; ".join(
            f"{p} (em {paginas[p]} de {len(ok)} paginas, {chars[p]} car)" for p, _ in
            sorted(paginas.items(), key=lambda kv: (-kv[1], -chars[kv[0]]))[:4]))
    loc = Counter(r["local80"][0] + " [" + r["local80"][2] + "]" for r in ok if "local80" in r)
    if loc:
        out.append("    menor elemento com 80% da v1, mais comuns: "
                   + "; ".join(f"{k} (em {v})" for k, v in loc.most_common(3)))
    sel = Counter(len(r["candidatos"]) for r in ok if "candidatos" in r)
    out.append("    elementos do seletor por pagina: " + ", ".join(f"{k}: {v}" for k, v in sorted(sel.items())))
    return out


def trava_d2(relatorio: str, lidas: set, k: int = PALAVRAS_TRAVA) -> list[str]:
    """Linhas lidas das paginas (normalizadas, 20+ caracteres) que aparecem no relatorio, inteiras ou em parte (k ou
    mais palavras seguidas), fora as URLs."""
    sem_url = re.sub(r"https?://\S+", " ", relatorio)
    palavras = re.sub(r"[\W_]+", " ", sem_url.lower()).split()
    n = " ".join(palavras)
    janelas = {" ".join(palavras[i:i + k]) for i in range(max(0, len(palavras) - k + 1))}
    achadas = []
    for linha in lidas:
        if not linha:
            continue
        w = linha.split()
        if len(w) < k:
            if linha in n:
                achadas.append(linha)
        elif any(" ".join(w[i:i + k]) in janelas for i in range(len(w) - k + 1)):
            achadas.append(linha)
    return achadas


# ----------------------------------------------------------------- principal

def selecionar(meta, fontes: list[str], n: int, semente: int) -> list[dict]:
    import pandas as pd
    for c in ("n_chars", "n_chars_v1"):
        meta[c] = pd.to_numeric(meta[c], errors="coerce")
    ok = meta["nao_html"].isin(["", "0", "False", "false", "0.0"]) & (meta["erro_extracao"].str.strip() == "")
    pop = meta[ok & meta["janela"].isin(["dentro", "sem_data"]) & (meta["regra_site"].isin(["1", "1.0", "True"]))]
    pop = pop.assign(razao=pop["n_chars"] / pop["n_chars_v1"].where(pop["n_chars_v1"] > 0))
    itens = []
    for f in fontes:
        pf = pop[pop["fonte"] == f]
        for grupo, sel in (("ruim", pf["razao"] < LIM_RUIM), ("boa", pf["razao"] >= LIM_BOA)):
            urls = sorted(pf.loc[sel, "url"])
            rng = random.Random(f"{semente}-{f}-{grupo}")
            esc = rng.sample(urls, min(n, len(urls)))
            linhas = pf[pf["url"].isin(esc)].to_dict("records")
            linhas.sort(key=lambda x: esc.index(x["url"]))
            for x in linhas:
                x["grupo"] = grupo
                x["_pop"] = (len(pf), int(sel.sum()))
                itens.append(x)
    return itens


def executar(a) -> int:
    import pandas as pd
    import trafilatura
    raiz = Path(a.root).resolve()
    lim, sha_lim = carregar_limpeza(raiz, None if a._sem_sha else SHA_LIMPEZA)
    col, sha_col = lim.carregar_coletor(raiz / lim.COLETOR_PADRAO, None if a._sem_sha else lim.SHA_COLETOR)
    saida = Path(a.saida)
    if saida.exists():
        raise SystemExit(f"Saida existente, sem sobrescrita: {saida}")
    meta_p = raiz / META_V2
    meta = pd.read_csv(meta_p, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    fontes = [f for f in (a.fontes.split(",") if a.fontes else sorted(lim.REGRAS_SITE)) if f]
    for f in fontes:
        if f not in lim.REGRAS_SITE:
            raise SystemExit(f"Fonte sem regra de site: {f}")
    itens = selecionar(meta, fontes, a.n, a.semente)
    print(f"CD07b diagnostico da M1a {REVISAO} (so leitura; nada e gravado em data/)", flush=True)
    print(f"limpeza {lim.REVISAO} ({sha_lim[:12]}); coletor ({sha_col[:12]}); trafilatura "
          f"{lim.versao_pacote('trafilatura')}; meta v2 sha256 {sha256_arquivo(meta_p)[:12]}", flush=True)
    barra = Barra(len(itens))
    if itens:
        barra(0, forcar=True)
    res, todas = [], set()
    for i, x in enumerate(itens, 1):
        r, lidas = analisar(lim, col, trafilatura, raiz, x)
        res.append(r)
        todas |= lidas
        barra(i, forcar=(i == len(itens)))
    if not itens:
        barra(0, forcar=True)
    rel = [f"CD07b - diagnostico da regra M1a {REVISAO} - so leitura",
           f"limpeza {lim.REVISAO} sha256 {sha_lim}; coletor sha256 {sha_col}; trafilatura "
           f"{lim.versao_pacote('trafilatura')}; lxml {lim.versao_pacote('lxml')}",
           f"meta: {META_V2} (sha256 {sha256_arquivo(meta_p)})",
           f"semente {a.semente}; ate {a.n} paginas por grupo; ruim = texto v2 < {int(LIM_RUIM * 100)}% da v1; "
           f"boa = >= {int(LIM_BOA * 100)}%; so paginas do corpus com regra de site", ""]
    rel.append("POPULACAO (paginas do corpus com regra; ruins; boas):")
    for f in fontes:
        xs = [x for x in itens if x["fonte"] == f]
        pf = meta[(meta["fonte"] == f)]
        n_r = next((x["_pop"][1] for x in xs if x["grupo"] == "ruim"), 0)
        n_b = next((x["_pop"][1] for x in xs if x["grupo"] == "boa"), 0)
        n_p = next((x["_pop"][0] for x in xs), 0)
        rel.append(f"  {f}: {n_p}; {n_r}; {n_b}")
    rel += ["", "RESUMO POR FONTE E GRUPO"]
    for f in fontes:
        for g in ("ruim", "boa"):
            rs = [r for r in res if r["fonte"] == f and r["grupo"] == g]
            if rs:
                rel += resumo_grupo(f, g, rs)
    rel += ["", "PAGINAS"]
    for i, (r, x) in enumerate(zip(res, itens), 1):
        rel += linhas_pagina(i, r, x)
    texto_rel = "\n".join(rel) + "\n"
    achadas = trava_d2(texto_rel, todas)
    if achadas:
        print(f"TRAVA D2: {len(achadas)} linha(s) de texto das paginas apareceriam no relatorio. Nada foi gravado.",
              flush=True)
        return 3
    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open("x", encoding="utf-8") as fh:
        fh.write(texto_rel)
    print(texto_rel.split("\nPAGINAS\n")[0], flush=True)
    print(f"(o detalhe das {len(res)} paginas esta no relatorio; paginas com erro: {sum(1 for r in res if r.get('erro'))})")
    print(f"Trava D2: nenhuma linha de texto das {len(res)} paginas no relatorio ({len(todas)} linhas conferidas).")
    print(f"Relatorio gravado em: {saida}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    ap.add_argument("--fontes", default="", help="padrao: as 5 fontes com regra de site")
    ap.add_argument("--n", type=int, default=8)
    ap.add_argument("--semente", type=int, default=SEMENTE)
    ap.add_argument("--saida", required=True, help="arquivo do relatorio (sem texto); nao sobrescreve")
    a = ap.parse_args()
    a._sem_sha = False
    warnings.filterwarnings("ignore")
    sys.dont_write_bytecode = True
    try:
        return executar(a)
    except KeyboardInterrupt:
        print("\nINTERROMPIDO: nada foi gravado.", flush=True)
        return 130


if __name__ == "__main__":
    sys.exit(main())
