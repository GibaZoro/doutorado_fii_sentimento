"""CD07b - diagnostico da V-N6b (so leitura), revisao 1.0.0.

Por que: a V-N6b (limpeza 1.0.1, textos v3) foi reprovada (47 de 60 ok). Quase todas as reprovacoes foram por lixo
dentro do texto (anuncios, convite para newsletter, chamadas de outras noticias) e por paginas que nao sao noticia.
Antes de propor a limpeza 1.0.2, este diagnostico mede, sem mudar nada:
  A. nas paginas da V-N6b: que tipo de lixo os padroes acham, onde no texto (inicio, meio, fim) e quanto bate com o
     seu rotulo de lixo (tabela 2x2), item por item nas paginas reprovadas;
  B. as suas observacoes, so contadas por tema (o texto delas nunca sai);
  C. em que parte do HTML ficam as linhas com padrao (tags, classes, dentro ou fora do artigo e do seletor da regra),
     e quanto texto bom sairia junto se o bloco fosse removido por seletor;
  D. a frequencia de cada tipo de lixo no corpus inteiro, por fonte, na v3 e na v1;
  E. se essas linhas se repetem entre paginas da mesma fonte (abaixo do limite do molde = 'quase molde');
  F. a primeira rodada da V-N6 (textos v1): a mesma tabela 2x2, as paginas sorteadas nas duas rodadas e um cenario
     pessimista (deriva do avaliador: na 1a rodada anuncios no corpo nao foram marcados como lixo);
  G. o endereco (URL) das paginas que nao sao noticia: primeiro trecho do caminho e palavras de conteudo educativo.
Os padroes (PADROES abaixo) foram fixados antes de rodar e nao sao ajustados ao resultado; o sha256 deles vai no
relatorio. Eles servem para medir, nao para limpar: a regra de limpeza vem depois, em proposta propria.
D2: o relatorio nao tem texto de noticia, nem das suas observacoes, nem URL: so contagens, numeros de item, nomes de
fonte, tags e classes. Antes de gravar, uma trava confere que nenhuma linha de 20 ou mais caracteres dos textos v1 e
v3, das observacoes e dos blocos de HTML lidos aparece no relatorio, inteira ou em parte (6 palavras seguidas). Se
aparecer, nada e gravado (codigo 3).
Nada e gravado em data/. Le: a limpeza 1.0.1 (sha256 conferido) e o coletor 1.2.0 (conferido pela limpeza), o WARC,
staging/cd07b_textos_v1, staging/cd07b_textos_v3, staging/cd07b_vn6b, staging/cd07b_vn6b_amostra e, se existirem,
staging/cd07b_vn6_v1 e staging/cd07b_vn6_v1_amostra.
Uso: python cd07b_diag_vn6b.py [--root .] --saida relatorio.txt

Revisao 1.0.1 (01/12/2026): so a trava D2 muda. Na 1.0.0, rodada no WSL, a trava barrou o relatorio por 275 linhas,
e linhas de noticia so com numeros (tabelas como "0,0% 0,0% ...") batem por acaso com as tabelas de contagem do
relatorio ("0 (0) 0 (0) ..."). Agora a trava conta so palavras (trechos com ao menos uma letra): numeros soltos nao
sao texto, e a conta e a mesma dos dois lados. A linha curta (menos de 6 palavras) precisa ter 20 ou mais caracteres
so nas palavras. A tela mostra tambem quantas linhas a regra 1.0.0 barraria e por que (so numeros ou com letras), e,
se a trava barrar, em que parte do relatorio, sem texto.

Revisao 1.0.2 (01/12/2026): a 1.0.1 tambem foi barrada (275 linhas), e a tela mostrou que nao eram numeros: eram
linhas curtas inteiras, com letras. A causa provavel e a parte G, que imprimia os primeiros trechos do endereco
(ex.: "logisticos-industriais", 269 paginas do clubefiinews), que tambem aparecem como linha de categoria dentro do
texto das paginas. A parte G passa a mostrar so contagens (sem nenhum trecho de endereco); a analise dos trechos do
endereco e feita pelo Claude direto nos metadados do espelho, que ja tem as URLs. A trava nao muda; ela passa a
dizer tambem a parte do relatorio das linhas curtas inteiras.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import math
import re
import sys
import time
import unicodedata
import warnings
from collections import Counter, defaultdict
from pathlib import Path

REVISAO = "1.0.2"
SHA_LIMPEZA = "99516bcf3c79bf33116fc80b38a8577c7d09248b6169ff638f6821607f9b2e5a"     # limpeza 1.0.1
LIMPEZA = "scripts/cd07b_limpar_textos.py"
ST = "data/text_corpus/staging/"
TEXTOS_V1 = ST + "cd07b_textos_v1"
TEXTOS_V3 = ST + "cd07b_textos_v3"
AVAL_B = ST + "cd07b_vn6b"
AMOSTRA_B = ST + "cd07b_vn6b_amostra"
AVAL_1 = ST + "cd07b_vn6_v1"
PALAVRAS_TRAVA = 6
Z95 = 1.959963984540054

# Padroes fixados antes de rodar, sobre a linha normalizada (minusculas, sem acento, pontuacao vira espaco).
PADROES = {
    "NEWSLETTER": r"\bnewsletter\b|\binscreva se\b|\bcadastre se\b|\bcadastre (o )?seu e ?mail\b"
                  r"|\breceba (as |os |nossas |nossos |gratuitamente|gratis|no seu )|\bassine (a |nossa |o nosso |gratis)",
    "LEIA_TAMBEM": r"^(leia (tambem|mais|a seguir)|veja (tambem|mais|a seguir)|saiba mais|confira (tambem|mais)"
                   r"|(posts?|artigos?|noticias?|materias?|conteudos?) relacionad[oa]s?|mais lid[ao]s|recomendad[oa]s? para voce"
                   r"|voce (tambem )?pode gostar)\b",
    "CONTA_CORRETORA": r"\babra (sua|uma|a sua) conta\b|\bclique aqui\b|\bbaixe (o|nosso|o nosso) (app|aplicativo)\b"
                       r"|\bcupom\b|\bcodigo promocional\b|\bteste gratis\b|\binvista agora\b|\bcorretora parceira\b",
    "MATERIAL_GRATUITO": r"\b(e ?book|planilha|relatorio|carteira recomendada|guia|material|curso|aula|webinar"
                         r"|minicurso|masterclass)s? (gratuit[oa]s?|gratis|exclusiv[oa]s?)\b"
                         r"|\b(baixe|acesse|garanta) (ja |agora |aqui )?(gratuitamente|gratis|o seu|a sua)\b"
                         r"|\binscricoes abertas\b|\bvagas limitadas\b",
    "REDES_SOCIAIS": r"\bsiga (o|a|nos|nosso|nossa|a gente)\b|\b(no|nosso|do) (instagram|twitter|telegram|whatsapp|youtube"
                     r"|linkedin|facebook|tiktok)\b|\bcompartilh(e|ar)\b|\bentre (no|para o) (nosso )?(canal|grupo)\b",
    "PUBLICIDADE": r"^(publicidade|anuncio|patrocinado|advertisement|conteudo patrocinado|publieditorial)$"
                   r"|\bcontinua (depois|apos) (da|a) publicidade\b|\bconteudo patrocinado\b|\bpublieditorial\b",
    "AVISO_LEGAL": r"\bnao (constitui|e|representa|configura) (uma )?(recomendacao|oferta|sugestao|indicacao) de"
                   r" (compra|investimento|venda)\b|\bcarater (meramente )?(informativo|educativo|educacional)\b"
                   r"|\brentabilidade passada nao\b|\bdisclaimer\b|\btodos os direitos reservados\b",
    "COMENTARIOS": r"^\d+ comentarios?$|^comentarios?$|\bdeixe (seu|um|o seu) comentario\b"
                   r"|\bcomentarios? (estao )?(fechados|encerrados)\b|\bfaca login para comentar\b",
    "COTACOES": r"^(ifix|ibovespa|ibov|dolar|euro|bitcoin)( [a-z]+){0,2}( \d+)+$",
}
CURTO = {"NEWSLETTER": "NEWS", "LEIA_TAMBEM": "LEIA", "CONTA_CORRETORA": "CONTA", "MATERIAL_GRATUITO": "GRAT",
         "REDES_SOCIAIS": "REDES", "PUBLICIDADE": "PUBL", "AVISO_LEGAL": "AVISO", "COMENTARIOS": "COMENT",
         "COTACOES": "COTAC"}
# Os tipos que a definicao de lixo da pagina de rotulagem cobre (aviso legal nao esta nela: vai a parte).
DEFINICAO_LIXO = ("NEWSLETTER", "LEIA_TAMBEM", "CONTA_CORRETORA", "MATERIAL_GRATUITO", "REDES_SOCIAIS", "PUBLICIDADE",
                  "COMENTARIOS", "COTACOES")
# Temas das observacoes (palavras-chave; o texto das observacoes nao sai no relatorio).
TEMAS_OBS = {
    "PROPAGANDA": r"propaganda|anuncio|publicidade|patrocin|newsletter|corretora|banner|cupom|abra sua conta|curso"
                  r"|e ?book|promoc",
    "VIDEO": r"video|youtube|assista|podcast|audio",
    "NAO_NOTICIA": r"nao (e|eh) (uma )?noticia|nao noticia|educativ|tutorial|glossario|o que e|como funciona"
                   r"|institucional|opiniao|pagina de",
    "CORTADO": r"cortad|incomplet|falt|parcial|truncad|so o (inicio|comeco)|pela metade",
    "OUTRA_NOTICIA": r"outra noticia|outras noticias|leia tambem|relacionad|mais lidas",
    "MENU_RODAPE": r"menu|rodape|cabecalho|navegacao|footer",
    "REDES": r"instagram|telegram|whatsapp|redes sociais|siga",
    "AVISO": r"aviso|disclaimer|isencao",
}
# Classes e ids que sugerem bloco de anuncio, chamada ou rodape (para a parte C).
SUGESTIVO = re.compile(r"newsletter|banner|publi|anunc|\bads?\b|advert|promo|\bcta\b|related|relacionad|leia|share"
                       r"|social|compart|comment|coment|sidebar|widget|footer|rodape|patroc|sponsor", re.I)
# Palavras de conteudo educativo no ultimo trecho do endereco (parte G).
SLUG_EDUC = re.compile(r"(^|-)(o-que-e|o-que-sao|como-|guia|aprenda|tutorial|curso|glossario|entenda|passo-a-passo"
                       r"|vale-a-pena|melhores|dicas|significado|diferenca|aula)")
RX = {k: re.compile(v) for k, v in PADROES.items()}
RX_OBS = {k: re.compile(v) for k, v in TEMAS_OBS.items()}
SHA_PADROES = hashlib.sha256(json.dumps([PADROES, DEFINICAO_LIXO, TEMAS_OBS, SUGESTIVO.pattern, SLUG_EDUC.pattern],
                                        sort_keys=True).encode("utf-8")).hexdigest()


# ----------------------------------------------------------------- utilitarios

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
        raise SystemExit(f"Limpeza com sha256 inesperado ({sha[:12]}...); esperada a 1.0.1 ({sha_esperado[:12]}...).")
    spec = importlib.util.spec_from_file_location("cd07b_limpeza_diag_vn6b", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, sha


class Barra:
    """Uma linha, no lugar: % quando o total e conhecido."""

    def __init__(self, total: int, rotulo: str):
        self.total, self.rotulo, self.t0, self.ultimo = max(1, total), rotulo, time.monotonic(), -1.0

    def __call__(self, feitos: int, forcar: bool = False) -> None:
        agora = time.monotonic()
        if not forcar and agora - self.ultimo < 0.3 and feitos < self.total:
            return
        self.ultimo = agora
        p = min(1.0, feitos / self.total)
        s = int(agora - self.t0)
        sys.stderr.write(f"\r{self.rotulo}: [{'#' * int(p * 20):<20}] {int(p * 100):3d}%  {feitos} de {self.total}  "
                         f"{s // 60}:{s % 60:02d}  ")
        if feitos >= self.total:
            sys.stderr.write("concluido\n")
        sys.stderr.flush()


def norm_pad(s: str) -> str:
    """Minusculas, sem acento, pontuacao vira espaco, espacos unicos."""
    s = unicodedata.normalize("NFKD", (s or "").lower()).encode("ascii", "ignore").decode("ascii")
    return " ".join(re.sub(r"[\W_]+", " ", s).split())


def categorias(linha_norm: str) -> list[str]:
    return [k for k, r in RX.items() if r.search(linha_norm)]


def posicao(i: int, n: int) -> str:
    r = (i + 0.5) / max(1, n)
    return "inicio" if r < 0.2 else ("fim" if r > 0.8 else "meio")


def analisar_texto(t: str) -> dict:
    """Linhas do texto com padrao: indice, categorias, caracteres e posicao."""
    linhas = [l.strip() for l in str(t or "").split("\n") if l.strip()]
    achados = []
    for i, l in enumerate(linhas):
        cs = categorias(norm_pad(l))
        if cs:
            achados.append({"i": i, "cats": cs, "chars": len(l), "pos": posicao(i, len(linhas)), "linha": l})
    cats = Counter(c for a in achados for c in a["cats"])
    return {"linhas": linhas, "achados": achados, "cats": cats, "chars": sum(len(l) for l in linhas),
            "chars_pad": sum(a["chars"] for a in achados),
            "def": any(c in DEFINICAO_LIXO for c in cats), "qualquer": bool(cats)}


def fmt_cats(cats: Counter, pos: dict | None = None) -> str:
    if not cats:
        return "-"
    out = []
    for k in PADROES:
        if cats.get(k):
            p = ""
            if pos and pos.get(k):
                p = " (" + ", ".join(f"{q} {v}" for q, v in sorted(pos[k].items())) + ")"
            out.append(f"{CURTO[k]} x{cats[k]}{p}")
    return "; ".join(out)


def pct(a: int, b: int) -> str:
    return f"{100 * a / b:.0f}%" if b else "-"


def wilson(k: int, n: int, z: float = Z95) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    p, c = k / n, z * z
    meio = (p + c / (2 * n)) / (1 + c / n)
    larg = z * math.sqrt(p * (1 - p) / n + c / (4 * n * n)) / (1 + c / n)
    return meio - larg, meio + larg


def ler_csv(p: Path) -> list[dict]:
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def tabela_2x2(rot: list[str], pad: list[bool], nome_pad: str) -> list[str]:
    n = Counter(zip(rot, pad))
    ss, sn, ns, nn = n[("sim", True)], n[("sim", False)], n[("nao", True)], n[("nao", False)]
    return [f"    {'':22} {nome_pad + ' sim':>16} {nome_pad + ' nao':>16}",
            f"    {'rotulo lixo sim':22} {ss:>16} {sn:>16}",
            f"    {'rotulo lixo nao':22} {ns:>16} {nn:>16}",
            f"    lixo sim com padrao: {ss} de {ss + sn} ({pct(ss, ss + sn)}); lixo nao com padrao: {ns} de {ns + nn} "
            f"({pct(ns, ns + nn)})"]


def tema_obs(texto: str) -> list[str]:
    n = norm_pad(texto)
    ts = [k for k, r in RX_OBS.items() if r.search(n)]
    return ts or (["OUTRO"] if n else [])


def segmentos(url: str) -> list[str]:
    caminho = re.sub(r"^https?://[^/]+", "", url or "").split("?")[0].split("#")[0]
    return [s for s in caminho.split("/") if s]


def primeiro_trecho(url: str) -> str:
    seg = segmentos(url)
    if len(seg) < 2:
        return "(so o titulo)" if seg else "(raiz)"
    s = seg[0]
    return s if len(s) <= 25 and s.count("-") <= 2 else "(trecho longo)"


def flags_slug(url: str) -> tuple[bool, bool]:
    seg = segmentos(url)
    educ = bool(seg) and bool(SLUG_EDUC.search(seg[-1].lower()))
    data = bool(re.search(r"/20\d\d/", url or ""))
    return educ, data


def palavras(n: str) -> list[str]:
    """Palavras da trava: os trechos da linha normalizada com ao menos uma letra (numeros soltos nao sao texto)."""
    return [w for w in n.split() if re.search(r"[a-z]", w)]


def secoes_relatorio(relatorio: str) -> list[str]:
    """A parte (cabecalho, A a G) de cada linha do relatorio."""
    atual, out = "cabecalho", []
    for l in relatorio.split("\n"):
        m = re.match(r"([A-G])\. [A-Z]", l)
        if m:
            atual = m.group(1)
        out.append(atual)
    return out


def trava_d2(relatorio: str, linhas, k: int = PALAVRAS_TRAVA) -> tuple:
    """Linhas lidas que aparecem no relatorio, inteiras ou em parte (k ou mais palavras seguidas), fora as URLs.
    Devolve (achadas, conferidas, detalhe). achadas: pela regra 1.0.1 (so palavras com letra; linha curta com 20 ou
    mais caracteres nas palavras). detalhe: as achadas por parte do relatorio e por tipo (janela ou linha inteira),
    e as que a regra 1.0.0 (todos os trechos, inclusive numeros) acharia, separadas em 'so_numeros' e 'com_letras'."""
    rel_lin = re.sub(r"https?://\S+", " ", relatorio).split("\n")
    sec = secoes_relatorio("\n".join(rel_lin))
    tok, tok_sec = [], []
    for i, l in enumerate(rel_lin):
        for w in norm_pad(l).split():
            tok.append(w)
            tok_sec.append(sec[i])
    pal = [(w, s_) for w, s_ in zip(tok, tok_sec) if re.search(r"[a-z]", w)]
    pw = [w for w, _ in pal]
    jan = {}
    for i in range(max(0, len(pw) - k + 1)):
        jan.setdefault(" ".join(pw[i:i + k]), pal[i][1])
    inteiro = " " + " ".join(pw) + " "
    por_linha = [(" " + " ".join(w for w in norm_pad(l).split() if re.search(r"[a-z]", w)) + " ", sec[i])
                 for i, l in enumerate(rel_lin)]
    jan0 = {" ".join(tok[i:i + k]) for i in range(max(0, len(tok) - k + 1))}
    inteiro0 = " " + " ".join(tok) + " "
    det = {"por_parte": Counter(), "por_tipo": Counter(), "regra_100": Counter()}
    achadas = conferidas = 0
    for linha in linhas:
        n = norm_pad(linha)
        if len(n) < 20:
            continue
        conferidas += 1
        # regra 1.0.0, so para a tela (todos os trechos)
        w0 = n.split()
        if len(w0) < k:
            hit0 = [n] if f" {n} " in inteiro0 else []
        else:
            hit0 = [j for j in (" ".join(w0[i:i + k]) for i in range(len(w0) - k + 1)) if j in jan0]
        if hit0:
            det["regra_100"]["com_letras" if any(re.search(r"[a-z]", h) for h in hit0) else "so_numeros"] += 1
        # regra 1.0.1
        w = palavras(n)
        if len(w) < k:
            c = " ".join(w)
            if len(c) >= 20 and f" {c} " in inteiro:
                achadas += 1
                det["por_tipo"]["linha inteira"] += 1
                det["por_parte"][next((sc for t, sc in por_linha if f" {c} " in t), "?")] += 1
        else:
            js = [" ".join(w[i:i + k]) for i in range(len(w) - k + 1)]
            hit = next((j for j in js if j in jan), None)
            if hit is not None:
                achadas += 1
                det["por_tipo"]["janela"] += 1
                det["por_parte"][jan[hit]] += 1
    return achadas, conferidas, det


# ----------------------------------------------------------------- parte C: HTML de uma pagina

def desc(e) -> str:
    """tag.classe1.classe2#id, sem texto do elemento."""
    if not isinstance(e.tag, str):
        return "?"
    cls = [c[:30] for c in (e.get("class") or "").split()][:2]
    i = (e.get("id") or "")[:30]
    return e.tag + "".join("." + c for c in cls) + (f"#{i}" if i else "")


def nomeado(e) -> bool:
    return bool((e.get("class") or "").strip() or (e.get("id") or "").strip())


def caminho_pagina(e, niveis: int = 3) -> str:
    """Os ultimos ancestrais com classe ou id (de cima para baixo) e a tag do elemento."""
    nomes = [a for a in e.iterancestors() if nomeado(a)][:niveis]
    nomes.reverse()
    return (" > ".join([desc(a) for a in nomes] + [desc(e) if nomeado(e) else e.tag]) or e.tag)[:160]


def ancestral_nomeado(e):
    for a in [e] + list(e.iterancestors()):
        if isinstance(a.tag, str) and nomeado(a) and a.tag not in ("html", "body"):
            return a
    return None


BLOCOS = ("p", "li", "tr", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "pre", "dd", "dt",
          "figcaption", "caption", "a", "span", "strong", "em", "b")


def html_pagina(lim, col, raiz: Path, x: dict, a: dict, html_lidas: list) -> dict:
    """Localiza no HTML cada linha com padrao do texto v3 e o bloco de cada uma."""
    import lxml.html
    out = {"erro": "", "linhas": [], "por_desc": {}}
    try:
        html_txt, _ = lim.ler_html(col, raiz, x)
        doc = lxml.html.document_fromstring(re.sub(r"^\s*<\?xml[^>]*\?>", "", html_txt))
        for bad in doc.xpath("//script|//style|//noscript|//template"):
            bad.drop_tree()
        elems = [e for e in doc.iter() if isinstance(e.tag, str) and e.tag not in ("html", "head")]
        txt = {e: norm_pad(lim.texto(e)) for e in elems}
        for e in elems:
            if e.tag in BLOCOS and len(txt[e]) >= 20:
                html_lidas.append(txt[e])
        regra = lim.REGRAS_SITE.get(x["fonte"])
        C = lim.achar_conteudo(doc, regra)[0] if regra else None
        todas_v3 = [norm_pad(l) for l in a["linhas"]]
        pad_idx = {ac["i"] for ac in a["achados"]}
        for ac in a["achados"]:
            n = norm_pad(ac["linha"])
            cands = [e for e in elems if n and n in txt[e]]
            if not cands:
                out["linhas"].append({"cats": ac["cats"], "achada": False})
                continue
            e = min(cands, key=lambda el: (len(txt[el]), -sum(1 for _ in el.iterancestors())))   # empate: o mais fundo
            anc = list(e.iterancestors())
            na = ancestral_nomeado(e)
            cadeia = [e] + anc
            if C is not None:
                parar = cadeia.index(C) if C in cadeia else len(cadeia)
                cadeia = cadeia[:parar]
            sug = any(SUGESTIVO.search((q.get("class") or "") + " " + (q.get("id") or ""))
                      for q in cadeia if isinstance(q.tag, str))
            out["linhas"].append({"cats": ac["cats"], "achada": True, "caminho": caminho_pagina(e),
                                  "nomeado": desc(na) if na is not None else "(nenhum)",
                                  "article": any(q.tag == "article" for q in [e] + anc),
                                  "regra": None if C is None else (e is C or C in anc), "sugestivo": sug})
        # quanto texto bom sairia junto se o ancestral nomeado das linhas com padrao fosse removido por seletor
        for d in {l["nomeado"] for l in out["linhas"] if l.get("achada") and l["nomeado"] != "(nenhum)"}:
            blocos = [txt[e] for e in elems if desc(e) == d]
            dentro_pad = dentro_bom = 0
            for i, n in enumerate(todas_v3):
                if n and any(n in b for b in blocos):
                    if i in pad_idx:
                        dentro_pad += 1
                    else:
                        dentro_bom += 1
            out["por_desc"][d] = (dentro_pad, dentro_bom, len(todas_v3) - len(pad_idx))
    except Exception as e:  # um erro numa pagina fica nela
        out["erro"] = f"{type(e).__name__}"
    return out


# ----------------------------------------------------------------- principal

def executar(a) -> int:
    import pandas as pd
    raiz = Path(a.root).resolve()
    lim, sha_lim = carregar_limpeza(raiz, None if a._sem_sha else SHA_LIMPEZA)
    col, sha_col = lim.carregar_coletor(raiz / lim.COLETOR_PADRAO, None if a._sem_sha else lim.SHA_COLETOR)
    saida = Path(a.saida)
    if saida.exists():
        raise SystemExit(f"Saida existente, sem sobrescrita: {saida}")
    arqs = {"v1_textos": raiz / TEXTOS_V1 / "cd07b_textos.parquet",
            "v3_textos": raiz / TEXTOS_V3 / "cd07b_textos.parquet",
            "v3_meta": raiz / TEXTOS_V3 / "cd07b_textos_meta.csv",
            "vn6b_resultado": raiz / AVAL_B / "cd07b_vn6_resultado.csv",
            "vn6b_amostra": raiz / AMOSTRA_B / "cd07b_vn6_amostra.csv"}
    for k, p in arqs.items():
        if not p.exists():
            raise SystemExit(f"Arquivo nao encontrado ({k}): {p}")
    p_obs = raiz / AVAL_B / "cd07b_vn6_observacoes.csv"
    p_r1 = raiz / AVAL_1 / "cd07b_vn6_resultado.csv"
    print(f"CD07b diagnostico da V-N6b {REVISAO} (so leitura; nada e gravado em data/)", flush=True)
    print(f"limpeza {lim.REVISAO} ({sha_lim[:12]}); coletor ({sha_col[:12]}); padroes sha256 {SHA_PADROES[:12]}",
          flush=True)
    sys.stderr.write("Lendo os textos v1 e v3...\n")
    v1 = pd.read_parquet(arqs["v1_textos"], columns=["url", "texto"])
    v3 = pd.read_parquet(arqs["v3_textos"], columns=["url", "texto"])
    t1 = dict(zip(v1["url"], v1["texto"].fillna("")))
    t3 = dict(zip(v3["url"], v3["texto"].fillna("")))
    meta = {r["url"]: r for r in ler_csv(arqs["v3_meta"])}
    res = ler_csv(arqs["vn6b_resultado"])
    amostra = {r["url"]: r for r in ler_csv(arqs["vn6b_amostra"])}
    obs = {r["item"]: r for r in ler_csv(p_obs)} if p_obs.exists() else {}
    faltam = [r["item"] for r in res if r["url"] not in t3 or r["url"] not in meta]
    if faltam:
        raise SystemExit(f"{len(faltam)} item(ns) da V-N6b sem texto ou meta na v3 (ex.: {faltam[:5]}). "
                         "A avaliacao nao e desta v3. Nada foi gravado.")
    sem_amostra = [r["item"] for r in res if r["url"] not in amostra]
    if sem_amostra:
        raise SystemExit(f"{len(sem_amostra)} item(ns) do resultado fora da amostra da V-N6b. Nada foi gravado.")

    rel = [f"CD07b - diagnostico da V-N6b {REVISAO} - so leitura",
           f"limpeza {lim.REVISAO} sha256 {sha_lim}; coletor sha256 {sha_col}; lxml {lim.versao_pacote('lxml')}",
           f"padroes sha256 {SHA_PADROES} (fixados antes de rodar; ver PADROES no script)"]
    for k, p in arqs.items():
        rel.append(f"  {k}: sha256 {sha256_arquivo(p)[:16]}")
    rel.append(f"  vn6b_observacoes: {'sha256 ' + sha256_arquivo(p_obs)[:16] if p_obs.exists() else 'nao encontrada'}")
    rel.append(f"  vn6_v1_resultado (1a rodada): {'sha256 ' + sha256_arquivo(p_r1)[:16] if p_r1.exists() else 'nao encontrada'}")
    rel.append("Siglas: " + "; ".join(f"{v} = {k}" for k, v in CURTO.items()))
    rel.append("Lixo pela definicao da pagina de rotulagem = todos menos AVISO (aviso legal nao esta na definicao).")
    rel.append("Posicao no texto: inicio = primeiros 20% das linhas; fim = ultimos 20%; meio = o resto.")

    # ---------------- A
    for r in res:
        r["a3"] = analisar_texto(t3[r["url"]])
        r["a1"] = analisar_texto(t1.get(r["url"], ""))
        r["pos3"] = defaultdict(Counter)
        for ac in r["a3"]["achados"]:
            for c in ac["cats"]:
                r["pos3"][c][ac["pos"]] += 1
        r["temas"] = tema_obs(obs[r["item"]]["observacao"]) if r["item"] in obs else []
    princ = [r for r in res if r["estrato"] == "principal"]
    rel += ["", f"A. PAGINAS DA V-N6b (texto v3): {len(res)} itens ({len(princ)} da amostra principal)",
            "  A1. Rotulo de lixo x padrao (lixo pela definicao), todos os itens:"]
    rel += tabela_2x2([r["lixo"] for r in res], [r["a3"]["def"] for r in res], "padrao")
    rel.append("  A1b. O mesmo so na amostra principal:")
    rel += tabela_2x2([r["lixo"] for r in princ], [r["a3"]["def"] for r in princ], "padrao")
    rel.append("  A2. Por tipo: itens com o padrao (rotulo lixo sim | rotulo lixo nao); posicao das linhas")
    for k in PADROES:
        s = sum(1 for r in res if r["lixo"] == "sim" and r["a3"]["cats"].get(k))
        nn = sum(1 for r in res if r["lixo"] == "nao" and r["a3"]["cats"].get(k))
        pos = Counter()
        for r in res:
            pos.update(r["pos3"].get(k, Counter()))
        if s or nn:
            rel.append(f"    {CURTO[k]:7} {s:3d} | {nn:3d}   linhas: " + ", ".join(f"{q} {v}" for q, v in sorted(pos.items())))
    rel.append("  A3. Itens reprovados (ok = 0): rotulos; caracteres v3; padroes v3 (posicao); % dos caracteres com "
               "padrao; padroes v1; temas da observacao")
    for r in res:
        if r["ok"] == "1":
            continue
        a3, a1 = r["a3"], r["a1"]
        rel.append(f"    item {r['item']} | {r['fonte']} | {r['estrato']} | completo {r['completo']} | lixo {r['lixo']} "
                   f"| titulo {r['titulo_ok']} | {a3['chars']} car. | v3: {fmt_cats(a3['cats'], r['pos3'])} | "
                   f"{pct(a3['chars_pad'], a3['chars'])} | v1: {fmt_cats(a1['cats'])} | obs: {', '.join(r['temas']) or '-'}")
    miss = [r for r in res if r["lixo"] == "sim" and not r["a3"]["def"]]
    rel.append(f"  A4. Lixo sim sem nenhum padrao: {len(miss)} item(ns): "
               + (", ".join(f"{r['item']} ({r['fonte']}; obs: {', '.join(r['temas']) or '-'})" for r in miss) or "-"))
    fp = [r for r in res if r["lixo"] == "nao" and r["a3"]["def"]]
    rel.append(f"  A5. Lixo nao com padrao: {len(fp)} item(ns): "
               + (", ".join(f"{r['item']} ({r['fonte']}: {fmt_cats(Counter({c: v for c, v in r['a3']['cats'].items() if c in DEFINICAO_LIXO}))})"
                            for r in fp) or "-"))

    # ---------------- B
    com_obs = [r for r in res if r["item"] in obs]
    rel += ["", f"B. OBSERVACOES: {len(com_obs)} item(ns) com observacao (so temas contados; o texto nao sai)"]
    temas = Counter(t for r in com_obs for t in r["temas"])
    for t in list(TEMAS_OBS) + ["OUTRO"]:
        rs = [r for r in com_obs if t in r["temas"]]
        if rs:
            rel.append(f"    {t:13} {len(rs):3d} | completo: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(r['completo'] for r in rs).items()))
                       + " | lixo: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(r['lixo'] for r in rs).items()))
                       + " | fontes: " + ", ".join(f"{k} {v}" for k, v in Counter(r['fonte'] for r in rs).most_common()))
    if not temas:
        rel.append("    -")

    # ---------------- C
    alvo = [r for r in res if r["a3"]["achados"]]
    rel += ["", f"C. HTML DAS LINHAS COM PADRAO (paginas da V-N6b com padrao no texto v3: {len(alvo)})",
            "  por fonte e tipo: linhas; achadas no HTML; dentro de <article>; dentro do seletor da regra; com classe "
            "ou id sugestivo; caminhos mais comuns (ancestrais com classe ou id > elemento)"]
    html_lidas: list[str] = []
    barra = Barra(len(alvo), "HTML da amostra")
    barra(0, forcar=True)
    erros = []
    agreg = defaultdict(list)
    por_desc = defaultdict(lambda: [0, 0, 0, 0])
    for i, r in enumerate(alvo, 1):
        x = dict(meta[r["url"]])
        h = html_pagina(lim, col, raiz, x, r["a3"], html_lidas)
        if h["erro"]:
            erros.append(f"{r['item']} ({h['erro']})")
        for l in h["linhas"]:
            for c in l["cats"]:
                agreg[(r["fonte"], c)].append(l)
        for d, (dp, db, nb) in h["por_desc"].items():
            v = por_desc[(r["fonte"], d)]
            v[0] += 1; v[1] += dp; v[2] += db; v[3] += nb
        barra(i, forcar=(i == len(alvo)))
    for (f, c), ls in sorted(agreg.items()):
        ach = [l for l in ls if l["achada"]]
        reg = [l for l in ach if l["regra"] is not None]
        cam = Counter(l["caminho"] for l in ach).most_common(3)
        rel.append(f"    {f} / {CURTO[c]}: {len(ls)} linha(s); achadas {len(ach)}; article {sum(l['article'] for l in ach)}; "
                   f"regra {sum(l['regra'] for l in reg) if reg else 'sem regra'}"
                   f"{'' if not reg else ' de ' + str(len(reg))}; sugestivo {sum(l['sugestivo'] for l in ach)}")
        for p, v in cam:
            rel.append(f"        {v}x {p}")
    rel.append("  C2. Se o ancestral com classe ou id mais proximo fosse removido por seletor: paginas; linhas com padrao "
               "que sairiam; linhas boas (sem padrao) que sairiam junto, de quantas")
    for (f, d), (np_, dp, db, nb) in sorted(por_desc.items(), key=lambda kv: (kv[0][0], -kv[1][1])):
        rel.append(f"    {f}: {d}: {np_} pag.; com padrao {dp}; boas {db} de {nb} ({pct(db, nb)})")
    rel.append(f"  paginas com erro de leitura do HTML: {len(erros)}" + (f" ({', '.join(erros)})" if erros else ""))

    # ---------------- D e E
    corpus = [m for m in meta.values() if lim.no_corpus(m) and m["url"] in t3]
    fontes = sorted({m["fonte"] for m in corpus})
    rel += ["", f"D. CORPUS INTEIRO ({len(corpus)} paginas do corpus): paginas com cada tipo, v3 (v1)"]
    cont3, cont1 = defaultdict(Counter), defaultdict(Counter)
    npag, def3, def1 = Counter(), Counter(), Counter()
    chars, chars_pad = Counter(), Counter()
    pos_tot = defaultdict(Counter)
    vistas = defaultdict(lambda: defaultdict(set))     # (fonte) -> chave -> paginas (todas as linhas da v3)
    pad_chaves = defaultdict(lambda: defaultdict(set))  # (fonte, cat) -> chaves das linhas com padrao
    curtas = Counter()
    barra = Barra(len(corpus), "Corpus")
    barra(0, forcar=True)
    for i, m in enumerate(corpus, 1):
        f, u = m["fonte"], m["url"]
        a3, a1 = analisar_texto(t3[u]), analisar_texto(t1.get(u, ""))
        npag[f] += 1
        def3[f] += a3["def"]
        def1[f] += a1["def"]
        chars[f] += a3["chars"]
        chars_pad[f] += sum(ac["chars"] for ac in a3["achados"] if any(c in DEFINICAO_LIXO for c in ac["cats"]))
        for c in a3["cats"]:
            cont3[f][c] += 1
        for c in a1["cats"]:
            cont1[f][c] += 1
        for ac in a3["achados"]:
            for c in ac["cats"]:
                pos_tot[c][ac["pos"]] += 1
        for l in a3["linhas"]:
            ch = lim.chave_linha(l)
            if ch:
                vistas[f][ch].add(u)
        for ac in a3["achados"]:
            ch = lim.chave_linha(ac["linha"])
            for c in ac["cats"]:
                if ch:
                    pad_chaves[(f, c)][ch].add(u)
                else:
                    curtas[(f, c)] += 1
        barra(i, forcar=(i == len(corpus)))
    cats_vistas = [k for k in PADROES if any(cont3[f].get(k) or cont1[f].get(k) for f in fontes)]
    rel.append("    " + f"{'fonte':16} {'pag.':>5} {'lixo(def)':>10} {'%car.':>6} " + " ".join(f"{CURTO[k]:>10}" for k in cats_vistas))
    for f in fontes + ["TOTAL"]:
        fs = fontes if f == "TOTAL" else [f]
        n_ = sum(npag[q] for q in fs)
        d3, d1 = sum(def3[q] for q in fs), sum(def1[q] for q in fs)
        cp = pct(sum(chars_pad[q] for q in fs), sum(chars[q] for q in fs))
        celulas = [f"{sum(cont3[q][k] for q in fs)} ({sum(cont1[q][k] for q in fs)})" for k in cats_vistas]
        rel.append("    " + f"{f:16} {n_:>5} {f'{d3} ({d1})':>10} {cp:>6} " + " ".join(f"{c:>10}" for c in celulas))
    rel.append("    %car. = parte dos caracteres da v3 em linhas com lixo pela definicao.")
    rel.append("  posicao das linhas no texto v3 (corpus): " + "; ".join(
        f"{CURTO[k]} " + ", ".join(f"{q} {v}" for q, v in sorted(pos_tot[k].items())) for k in PADROES if pos_tot[k]))
    rel += ["", "E. REPETICAO DAS LINHAS COM PADRAO ENTRE PAGINAS DA MESMA FONTE (texto v3 do corpus)",
            "  por fonte e tipo: linhas distintas (paginas); unica = 1 pagina; quase molde = 2 ate o limite - 1; "
            "no limite ou acima; curtas (< 20 car., fora do molde)"]
    for (f, c), chaves in sorted(pad_chaves.items()):
        lm = lim.limite_molde(npag[f])
        b = {"unica": [0, set()], "quase": [0, set()], "limite": [0, set()]}
        for ch in chaves:
            rep = len(vistas[f][ch])
            g = "unica" if rep <= 1 else ("quase" if rep < lm else "limite")
            b[g][0] += 1
            b[g][1] |= chaves[ch]
        rel.append(f"    {f} / {CURTO[c]} (limite {lm}): unica {b['unica'][0]} ({len(b['unica'][1])}); quase molde "
                   f"{b['quase'][0]} ({len(b['quase'][1])}); limite ou acima {b['limite'][0]} ({len(b['limite'][1])}); "
                   f"curtas {curtas[(f, c)]}")
    for (f, c), v in sorted(curtas.items()):
        if (f, c) not in pad_chaves:
            rel.append(f"    {f} / {CURTO[c]}: so linhas curtas: {v}")

    # ---------------- F
    rel += ["", "F. PRIMEIRA RODADA DA V-N6 (textos v1) E DERIVA DO AVALIADOR"]
    if not p_r1.exists():
        rel.append(f"    resultado da 1a rodada nao encontrado ({AVAL_1}); parte F nao feita.")
    else:
        r1 = ler_csv(p_r1)
        for r in r1:
            r["a1"] = analisar_texto(t1.get(r["url"], ""))
            r["sem_texto"] = r["url"] not in t1
        p1 = [r for r in r1 if r["estrato"] == "principal"]
        rel.append(f"  {len(r1)} itens ({len(p1)} da principal); sem texto v1: {sum(r['sem_texto'] for r in r1)}")
        rel.append("  F1. Rotulo de lixo x padrao no texto v1 (1a rodada), todos os itens:")
        rel += tabela_2x2([r["lixo"] for r in r1], [r["a1"]["def"] for r in r1], "padrao")
        rel.append("  F1b. Por tipo, 1a rodada: itens com o padrao (lixo sim | lixo nao)")
        for k in PADROES:
            s = sum(1 for r in r1 if r["lixo"] == "sim" and r["a1"]["cats"].get(k))
            nn = sum(1 for r in r1 if r["lixo"] == "nao" and r["a1"]["cats"].get(k))
            if s or nn:
                rel.append(f"    {CURTO[k]:7} {s:3d} | {nn:3d}")
        k_ok = sum(r["ok"] == "1" for r in p1)
        k_cen = sum(r["ok"] == "1" and not r["a1"]["def"] for r in p1)
        lo1, lo2 = wilson(k_ok, len(p1)), wilson(k_cen, len(p1))
        rel.append(f"  F2. Principal, sem pesos (o avaliar usa pesos por fonte): ok rotulado {k_ok} de {len(p1)} "
                   f"({pct(k_ok, len(p1))}; Wilson inf. {lo1[0]:.3f}); cenario pessimista, se toda pagina ok com padrao "
                   f"de lixo fosse lixo: {k_cen} de {len(p1)} ({pct(k_cen, len(p1))}; Wilson inf. {lo2[0]:.3f}). "
                   "O cenario e um limite, nao uma nova rotulagem.")
        por_url = {r["url"]: r for r in r1}
        dupl = [(por_url[r["url"]], r) for r in res if r["url"] in por_url]
        rel.append(f"  F3. Paginas sorteadas nas duas rodadas: {len(dupl)}")
        if dupl:
            rel.append("    lixo (1a rodada -> V-N6b): " + ", ".join(
                f"{a_} -> {b_}: {v}" for (a_, b_), v in sorted(Counter((x["lixo"], y["lixo"]) for x, y in dupl).items())))
            rel.append("    completo (1a rodada -> V-N6b): " + ", ".join(
                f"{a_} -> {b_}: {v}" for (a_, b_), v in sorted(Counter((x["completo"], y["completo"]) for x, y in dupl).items())))
            rel.append("    itens: " + ", ".join(
                f"{x['item']}->{y['item']} (padrao v1 {'sim' if x['a1']['def'] else 'nao'}, v3 {'sim' if y['a3']['def'] else 'nao'})"
                for x, y in dupl))

    # ---------------- G
    rel += ["", "G. ENDERECO DAS PAGINAS (sem URL no relatorio)"]
    nn_ = [r for r in res if r["completo"] == "nao_noticia"]
    rel.append(f"  G1. V-N6b: 'nao e noticia' x palavra educativa no fim do endereco: " + ", ".join(
        f"{'nao_noticia' if a_ else 'outras'}/{'educ' if b_ else 'sem educ'}: {v}" for (a_, b_), v in sorted(
            Counter((r["completo"] == "nao_noticia", flags_slug(r["url"])[0]) for r in res).items())))
    for r in nn_:
        e_, d_ = flags_slug(r["url"])
        rel.append(f"    item {r['item']} | {r['fonte']} | trechos no caminho: {len(segmentos(r['url']))} | educativo "
                   f"{'sim' if e_ else 'nao'} | ano no endereco {'sim' if d_ else 'nao'} | janela {meta[r['url']]['janela']}")
    rel.append("  G2. Corpus: por fonte, paginas com palavra educativa no fim do endereco; primeiros trechos diferentes; "
               "paginas com o titulo logo depois do dominio; paginas com ano no endereco (sem trechos do endereco)")
    for f in fontes:
        us = [m["url"] for m in corpus if m["fonte"] == f]
        ed = sum(flags_slug(u)[0] for u in us)
        dif = len({segmentos(u)[0] for u in us if len(segmentos(u)) >= 2})
        so_t = sum(len(segmentos(u)) == 1 for u in us)
        ano = sum(flags_slug(u)[1] for u in us)
        rel.append(f"    {f}: {ed} de {len(us)} ({pct(ed, len(us))}); {dif}; {so_t}; {ano}")

    # ---------------- trava D2 e gravacao
    texto_rel = "\n".join(rel) + "\n"

    textos = list(t1.values()) + list(t3.values())
    barra = Barra(len(textos), "Trava D2")

    def linhas_lidas():
        barra(0, forcar=True)
        for i, t in enumerate(textos, 1):
            yield from str(t).split("\n")
            barra(i, forcar=(i == len(textos)))
        for o in obs.values():
            yield from str(o.get("observacao", "")).split("\n")
        yield from html_lidas
    achadas, conferidas, det = trava_d2(texto_rel, linhas_lidas())
    r100 = det["regra_100"]
    info_100 = (f"pela regra 1.0.0 seriam {sum(r100.values())} linha(s): {r100.get('so_numeros', 0)} so com numeros "
                f"e {r100.get('com_letras', 0)} com letras")
    if achadas:
        print(f"TRAVA D2: {achadas} linha(s) de texto apareceriam no relatorio. Nada foi gravado.", flush=True)
        print("  por parte do relatorio: " + ", ".join(f"{k} {v}" for k, v in sorted(det["por_parte"].items()))
              + " | por tipo: " + ", ".join(f"{k} {v}" for k, v in sorted(det["por_tipo"].items())), flush=True)
        print(f"  ({info_100})", flush=True)
        return 3
    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open("x", encoding="utf-8") as fh:
        fh.write(texto_rel)
    print(texto_rel.split("\nC. HTML")[0], flush=True)
    print("(as partes C a G estao no relatorio)")
    print(f"Trava D2: nenhuma linha de texto no relatorio ({conferidas} linhas conferidas; {info_100}).")
    print(f"Relatorio gravado em: {saida}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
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
