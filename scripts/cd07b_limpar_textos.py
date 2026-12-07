#!/usr/bin/env python3
"""CD07b, limpeza dos textos das noticias: cd07b_textos_v1 -> cd07b_textos_v3 (revisao 1.0.1; a 1.0.0 fez a v2).

Proposta M1 aprovada em 30/11/2026, 12h39 ("ok"): PROPOSTA_CD07b_M1_regras_extracao_v1.md, com as escolhas
recomendadas M1a, M2a, M3a e M4a.
  - M1a: nas 5 fontes com falha na V-N6 (capitalizo, daytradebrasil, investidor10, investnews, orionresearch), o HTML
    do WARC e recortado no conteudo do artigo por seletor, os blocos listados sao removidos e a mesma trafilatura
    (2.4.0, mesmas opcoes da v1) roda sobre o que sobra. Travas: sem o seletor na pagina, fica o texto da v1
    (marca regra_sem_conteudo); se a remocao tirar mais da metade do texto do recorte, ela nao e aplicada
    (marca regra_remocao_grande);
  - M2a: em todas as 26 fontes, sai a linha do texto com 20 ou mais caracteres (depois de normalizada) que aparece
    igual em 1% ou mais das paginas do corpus da fonte, e em pelo menos 5 (molde do site);
  - M3a: titulo = o H1 da pagina, quando ha exatamente um H1 com texto; senao, o titulo da v1 (trafilatura);
  - M4a: as paginas com video ficam, com a marca com_video (no conteudo do artigo nas 5 fontes; na pagina nas outras).
Conferencias automaticas (V-E2), sem as quais nada e publicado:
  - V-E2a: onde nao ha regra de site aplicada, o texto v2 e o texto v1 menos as linhas de molde, em 100% das paginas;
  - V-E2b: nas 5 fontes, a re-extracao da pagina inteira, sem regra, reproduz o texto e o titulo da v1 em 100%;
  - mais: pagina lida sem erro, original do WARC igual ao da v1 (sha256) e extracao deterministica numa amostra.

Revisao 1.0.0 (30/11/2026). Escolhas de implementacao (comunicadas na entrega):
  - seletores CSS traduzidos para XPath aqui mesmo (tag, .classe, tag.classe e [class*="x"]), sem o pacote cssselect;
  - com mais de um conteudo na pagina (fora um dentro do outro), vale o de mais texto; a contagem fica registrada;
  - se a trafilatura nao devolver texto do recorte, fica o texto da v1 (marca regra_extracao_vazia);
  - o molde e contado nas paginas do corpus (janela 'dentro' ou 'sem_data', HTML, sem erro) e removido de todas as
    paginas da fonte; nas 5 fontes, e contado no texto ja recortado;
  - o H1 que se repete como o molde (o mesmo texto em 1% ou mais das paginas da fonte, e em 5 ou mais) nao vira
    titulo: e o nome do site, nao a manchete (marca titulo_h1_repetido);
  - as marcas da F4a (curto, trecho repetido) sao recalculadas no texto v2 com as funcoes do coletor 1.2.0; as da v1
    ficam em colunas proprias.
Revisao 1.0.1 (30/11/2026; proposta_cd07b_limpeza_101_v2.md, "ok" do usuario as 14h44: R1a', R2a e R3a):
  - R1a' (trava de cobertura): nas 5 fontes, as linhas da v1 (pagina inteira, 20+ caracteres normalizados) que estao
    no recorte, ja sem os blocos, sao procuradas no texto da trafilatura no recorte. A cobertura e a parte dos
    caracteres mantidos, sem contar as linhas de molde (provisorio, contado como na 1.0.0). Abaixo de 80%, a regra nao
    vale na pagina: fica a v1, depois o molde (marca regra_cobertura_baixa). No investidor10, a trafilatura no recorte
    perdia o corpo de parte das noticias (div aninhados);
  - R2a (molde de serie): uma linha repetida no limite do molde nao e molde quando todas as paginas do corpus em que
    ela aparece tem um unico codigo de FII (abcd11 a abcd14, no endereco ou no titulo da v1), o mesmo em todas. E
    texto da serie daquele fundo (ex.: as notas mensais do IRDM11), nao molde do site. Lista so no WSL (D2);
  - R3a: a descricao de video do daytradebrasil fora de div.entry-content fica como limitacao (sem mudanca aqui);
  - V-E2c: cobertura >= 80% onde a regra ficou; trava em no maximo 1/3 das paginas com regra de cada fonte; cada linha
    protegida so em paginas de um mesmo FII (conferencia independente). Saida padrao: staging/cd07b_textos_v3.
Le: staging/cd07b_textos_v1 (conferida pelo manifesto) e o WARC, com o coletor 1.2.0 instalado (conferido pelo
sha256) como biblioteca. D2: o texto fica so no WSL (parquet e listas das linhas de molde e das protegidas); o resto
nao tem texto.
Uso: python cd07b_limpar_textos.py [--root .] [--write] [--processos N] [--progresso arquivo.json] [--self-test]
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import importlib.util
import io
import json
import math
import os
import platform
import random
import re
import shutil
import signal
import statistics
import sys
import tempfile
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from multiprocessing import get_context
from pathlib import Path

import pandas as pd

VERSAO = "CD07b_limpeza_v1"
REVISAO = "1.0.1"
SHA_COLETOR = "b11ae1a58a62dfe9141eb45a18db6bd57fb29fa8830a976c461b25e7488a3522"   # coletor 1.2.0
COLETOR_PADRAO = "scripts/cd07b_coletar_portais.py"
TEXTOS_V1 = "data/text_corpus/staging/cd07b_textos_v1"
TEXTOS_V2 = "data/text_corpus/staging/cd07b_textos_v2"
TEXTOS_V3 = "data/text_corpus/staging/cd07b_textos_v3"      # 1.0.1: saida padrao
MANIFESTO = "cd07b_textos_manifesto.json"
ARQ_MOLDE = "cd07b_molde_linhas_COM_TEXTO.csv"      # D2: so no WSL
ARQ_PROTEGIDAS = "cd07b_molde_protegidas_COM_TEXTO.csv"   # 1.0.1 (R2a), D2: so no WSL

# M1a: seletores fixados na proposta, antes da nova amostra
REGRAS_SITE = {
    "capitalizo": {"conteudo": ".elementor-widget-theme-post-content", "remover": ['[class*="col-lg"]']},
    "daytradebrasil": {"conteudo": "div.entry-content", "remover": []},
    "investidor10": {"conteudo": "div.news-container", "remover": ["aside", ".modal-default", ".modal-signup"]},
    "investnews": {"conteudo": "article.default-post-template",
                   "remover": [".floating-ad-container", ".author-description", "section.related-posts",
                               ".newsletter-component", ".share", ".exclusiva-banner", ".related-tags"]},
    "orionresearch": {"conteudo": ".elementor-widget-theme-post-content", "remover": [".orion-hub-link"]},
}
LIMITE_REMOCAO = 0.5            # remocao que tira mais que isso do texto do recorte nao e aplicada
LIMIAR_COBERTURA = 0.80         # 1.0.1 (R1a): regra so fica se a trafilatura no recorte mantem 80% da v1 de dentro
FRACAO_MAX_TRAVA = 1 / 3        # 1.0.1 (V-E2c): a trava de cobertura em no maximo 1/3 das paginas com regra da fonte
MOLDE_MIN_CHARS = 20            # M2a: linha de 20+ caracteres (normalizada)
MOLDE_FRACAO = 0.01             # em 1% ou mais das paginas do corpus da fonte
MOLDE_MIN_PAGINAS = 5           # e em pelo menos 5
JANELAS_NO_CORPUS = ("dentro", "sem_data")
SEMENTE_DET = 20261139
N_DET = 50
RE_VIDEO = re.compile(r"youtube|youtu\.be|vimeo", re.I)
RE_TICKER = re.compile(r"(?<![a-z0-9])([a-z]{4}1[1-4])(?![a-z0-9])")   # 1.0.1 (R2a): codigo de FII (abcd11 a abcd14)
BLOCOS = ("p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "figcaption", "td", "th", "pre", "dt", "dd",
          "caption", "address")
QUEBRA = set(BLOCOS) | {"div", "section", "article", "main", "aside", "header", "footer", "nav", "ul", "ol", "dl", "table",
                        "tr", "tbody", "thead", "figure", "br", "hr", "form"}

CAMPOS_NOVOS = ["regra_site", "regra_aplicada", "regra_sem_conteudo", "regra_n_conteudo", "regra_remocao_grande",
                "regra_extracao_vazia", "regra_chars_conteudo", "regra_chars_removidos", "molde_linhas_removidas",
                "molde_chars_removidos", "n_h1", "titulo_h1_repetido", "titulo_mudou", "com_video", "n_chars_v1",
                "n_paragrafos_v1", "marca_curto_v1", "marca_trecho_repetido_v1", "marcada_v1", "sha256_extraido_v1",
                "sha256_normalizado_v1", "regra_cobertura", "regra_cobertura_baixa", "molde_linhas_protegidas"]
CAMPOS_POR_FONTE = ["fonte", "paginas", "paginas_corpus", "regra_site", "regra_aplicada", "regra_sem_conteudo",
                    "regra_varios_conteudos", "regra_remocao_grande", "regra_extracao_vazia", "regra_cobertura_baixa",
                    "regra_cobertura_mediana", "chars_removidos_blocos",
                    "molde_limite", "molde_linhas_distintas", "molde_protegidas_distintas", "paginas_com_protegidas",
                    "molde_chars_protegidos", "paginas_com_molde", "molde_linhas_removidas",
                    "molde_chars_removidos", "molde_chars_mediana", "titulos_trocados", "titulo_por_h1",
                    "titulo_h1_repetido", "com_video", "chars_mediana_v1", "chars_mediana_v2", "curtas_v1", "curtas_v2",
                    "vazias_v2", "f4a_marcadas_v1", "f4a_marcadas_v2"]
CAMPOS_VE2 = ["validacao", "item", "n", "n_ok", "proporcao", "limiar", "aprovada", "detalhe"]
CAMPOS_MOLDE = ["fonte", "chave", "paginas_corpus", "limite", "paginas_com_remocao", "caracteres", "linha"]
CAMPOS_PROTEGIDAS = ["fonte", "chave", "fii", "paginas_corpus", "limite", "paginas_com_a_linha", "caracteres", "linha"]


# ----------------------------------------------------------------- utilitarios

def agora_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def json_bytes(obj) -> bytes:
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
        return ""


def flag(v) -> bool:
    return str(v).strip() not in ("", "0", "0.0", "False", "false", "nan", "None")


def espaco(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "")).strip().lower()


def norm2(s: str) -> str:
    """Normalizacao das linhas de molde (a mesma do diagnostico 1.1.0): minusculas, sem pontuacao, espacos unicos."""
    return " ".join(re.sub(r"[\W_]+", " ", (s or "").lower()).split())


def chave_linha(linha: str) -> str:
    """Chave da linha para o molde; vazia se a linha normalizada tem menos de MOLDE_MIN_CHARS caracteres."""
    n = norm2(linha)
    return hashlib.sha1(n.encode("utf-8")).hexdigest()[:16] if len(n) >= MOLDE_MIN_CHARS else ""


def limite_molde(n_paginas: int) -> int:
    return max(MOLDE_MIN_PAGINAS, math.ceil(MOLDE_FRACAO * n_paginas))


def no_corpus(x: dict) -> bool:
    return x["janela"] in JANELAS_NO_CORPUS and not flag(x["nao_html"]) and not str(x["erro_extracao"]).strip()


def mediana(v) -> float | str:
    return round(statistics.median(v), 1) if v else ""


def publicar(raiz: Path, destino_rel: str, arquivos: dict[str, bytes], manifesto: dict) -> Path:
    destino = (raiz / destino_rel).resolve()
    if not str(destino).startswith(str(raiz.resolve()) + os.sep):
        raise SystemExit("Destino fora da raiz do projeto")
    if destino.exists():
        raise SystemExit(f"Saida existente, sem sobrescrita: {destino}. Nada foi gravado.")
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=".limpeza_tmp_", dir=destino.parent))
    try:
        for nome, dados in arquivos.items():
            (tmp / nome).write_bytes(dados)
        manifesto = dict(manifesto)
        manifesto["outputs_sha256"] = {p.name: sha256_arquivo(p) for p in sorted(tmp.iterdir()) if p.is_file()}
        (tmp / MANIFESTO).write_bytes(json_bytes(manifesto))
        os.rename(tmp, destino)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    return destino


class Progresso:
    """Arquivo JSON regravado no lugar (no maximo 1 vez por segundo), lido pelo roteiro para a barra unica."""

    def __init__(self, caminho: str | None):
        self.p = Path(caminho) if caminho else None
        self.t0 = time.time()
        self.ult = 0.0

    def __call__(self, feitos: int, total: int, etapa: str, terminado: bool = False, forcar: bool = False) -> None:
        if not self.p:
            return
        agora = time.time()
        if not (forcar or terminado or feitos >= total) and agora - self.ult < 1.0:
            return
        self.ult = agora
        dec = agora - self.t0
        eta = round(dec / feitos * (total - feitos)) if feitos and feitos < total else None
        d = {"feitos": feitos, "total": total, "etapa": etapa, "decorrido_s": round(dec, 1), "eta_s": eta,
             "atualizado_utc": agora_utc(), "terminado": terminado}
        tmp = self.p.with_suffix(".tmp")
        tmp.write_text(json.dumps(d), encoding="utf-8")
        os.replace(tmp, self.p)


# ----------------------------------------------------------------- coletor 1.2.0 como biblioteca

def carregar_coletor(caminho: Path, sha_esperado: str | None):
    if not caminho.exists():
        raise SystemExit(f"Coletor nao encontrado: {caminho}")
    sha = sha256_arquivo(caminho)
    if sha_esperado and sha != sha_esperado:
        raise SystemExit(f"Coletor com sha256 inesperado ({sha[:12]}...); esperado o 1.2.0 ({sha_esperado[:12]}...).")
    spec = importlib.util.spec_from_file_location("cd07b_coletor_limpeza", caminho)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, sha


_COL = None
_RAIZ: Path | None = None


def _iniciar(raiz_s: str, coletor_s: str) -> None:
    global _COL, _RAIZ
    import warnings
    warnings.filterwarnings("ignore")
    _COL, _ = carregar_coletor(Path(coletor_s), None)
    _RAIZ = Path(raiz_s)


def ler_v1(pasta: Path) -> tuple[list[dict], dict, str]:
    """Le a cd07b_textos_v1 inteira (meta + titulo + texto), conferida arquivo a arquivo pelo manifesto dela."""
    man_p = pasta / MANIFESTO
    if not man_p.exists():
        raise SystemExit(f"Manifesto ausente: {man_p}. Nada foi gravado.")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    for nome in ("cd07b_textos_meta.csv", "cd07b_textos.parquet", "cd07b_situacao_urls.csv"):
        p = pasta / nome
        if not p.exists() or sha256_arquivo(p) != man.get("outputs_sha256", {}).get(nome):
            raise SystemExit(f"{nome} ausente ou diferente do manifesto da v1. Nada foi gravado.")
    meta = pd.read_csv(pasta / "cd07b_textos_meta.csv", dtype=str, keep_default_na=False, encoding="utf-8-sig")
    tx = pd.read_parquet(pasta / "cd07b_textos.parquet", columns=["url", "titulo", "texto"])
    if meta["url"].duplicated().any() or tx["url"].duplicated().any():
        raise SystemExit("URL repetida na v1. Nada foi gravado.")
    if set(meta["url"]) != set(tx["url"]):
        raise SystemExit("A tabela da v1 e o parquet nao tem as mesmas URLs. Nada foi gravado.")
    df = meta.merge(tx, on="url", how="left")
    df["titulo"] = df["titulo"].fillna("").astype(str)
    df["texto"] = df["texto"].fillna("").astype(str)
    return df.to_dict("records"), man, sha256_arquivo(man_p)


# ----------------------------------------------------------------- HTML: seletores, texto, video, H1

def css_para_xpath(sel: str, relativo: bool) -> str:
    """Traduz os seletores CSS usados nas regras (tag, .classe, tag.classe, [class*="x"]) para XPath. A classe casa
    como palavra do atributo class (como no CSS); [class*="x"] casa em qualquer parte do atributo."""
    pre = ".//" if relativo else "//"
    sel = sel.strip()
    m = re.fullmatch(r'\[class\*="([A-Za-z0-9_-]+)"\]', sel)
    if m:
        return f"{pre}*[contains(@class, '{m.group(1)}')]"
    m = re.fullmatch(r"([a-z][a-z0-9]*)?(?:\.([A-Za-z0-9_-]+))?", sel)
    if not m or not (m.group(1) or m.group(2)):
        raise ValueError(f"seletor nao suportado: {sel!r}")
    tag = m.group(1) or "*"
    if m.group(2):
        return f"{pre}{tag}[contains(concat(' ', normalize-space(@class), ' '), ' {m.group(2)} ')]"
    return f"{pre}{tag}"


def texto(el) -> str:
    """Texto do elemento com espaco nas fronteiras de bloco (o text_content() cola paragrafos vizinhos)."""
    partes = []
    pilha = [(el, 0)]
    while pilha:
        e, fase = pilha.pop()
        if fase == 1:
            if e.tag in QUEBRA:
                partes.append(" ")
            if e is not el and e.tail:
                partes.append(e.tail)
            continue
        if not isinstance(e.tag, str):
            if e is not el and e.tail:
                partes.append(e.tail)
            continue
        if e.tag in ("script", "style", "template", "noscript"):
            pilha.append((e, 1))
            continue
        if e.tag in QUEBRA:
            partes.append(" ")
        if e.text:
            partes.append(e.text)
        pilha.append((e, 1))
        for c in reversed(list(e)):
            pilha.append((c, 0))
    return "".join(partes)


def tam_texto(el) -> int:
    return len(norm(texto(el)))


def externos(elementos: list) -> list:
    """Os elementos que nao estao dentro de outro da mesma lista, na ordem do documento, sem repeticao."""
    vistos, unicos = set(), []
    for e in elementos:
        if e not in vistos:
            vistos.add(e)
            unicos.append(e)
    return [e for e in unicos if not any(a in vistos for a in e.iterancestors())]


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


def tem_video(raiz_el) -> int:
    return int(any(eh_video(e) for e in raiz_el.iter()))


def h1s(doc) -> list[str]:
    return [t for t in (espaco(texto(e)) for e in doc.iter("h1")) if t]


def achar_conteudo(doc, regra: dict):
    """Conteudo do artigo: o elemento do seletor; com mais de um (fora os aninhados), o de mais texto."""
    cands = externos(doc.xpath(css_para_xpath(regra["conteudo"], False)))
    if not cands:
        return None, 0
    melhor = max(enumerate(cands), key=lambda ie: (tam_texto(ie[1]), -ie[0]))[1]
    return melhor, len(cands)


def remover_blocos(conteudo, seletores: list[str]) -> tuple[int, int, int]:
    """Remove os blocos listados dentro do conteudo. Devolve (chars do recorte, chars removidos, aplicada). Se a
    remocao tiraria mais que LIMITE_REMOCAO do texto do recorte, nada e removido (aplicada = 0)."""
    total = tam_texto(conteudo)
    alvos = []
    for s in seletores:
        alvos += conteudo.xpath(css_para_xpath(s, True))
    alvos = externos(alvos)
    rem = sum(tam_texto(e) for e in alvos)
    if total and rem / total > LIMITE_REMOCAO:
        return total, rem, 0
    for e in alvos:
        e.drop_tree()
    return total, rem, 1


# ----------------------------------------------------------------- uma pagina (processo filho)

def ler_html(col, raiz: Path, x: dict) -> tuple[str, str]:
    """HTML decodificado do WARC, como no extrair da v1, e o sha256 do original (o corpo HTTP antes do gzip)."""
    cab, bloco = col.ler_registro_warc(raiz / x["warc_arquivo"], int(x["warc_posicao"]), int(x["warc_tamanho"]))
    cabs, _, payload = bloco.partition(b"\r\n\r\n")
    cabs_t = cabs.decode("utf-8", errors="replace")
    corpo = payload
    if col._cabecalho(cabs_t, "Content-Encoding").strip().lower() in ("gzip", "x-gzip"):
        corpo = gzip.decompress(payload)
    html_txt, _ = col.decodificar_html(corpo, col._cabecalho(cabs_t, "Content-Type"))
    return html_txt, sha256_bytes(payload)


def processar_pagina(x: dict) -> dict:
    """H1, video, e, nas 5 fontes da M1, a re-extracao sem regra (V-E2b) e a extracao com regra (M1a)."""
    import lxml.html
    import trafilatura
    col, raiz = _COL, _RAIZ
    out = {"url": x["url"], "erro": "", "sha_ok": 0, "n_h1": 0, "h1": "", "com_video": 0, "regra_site": 0,
           "regra_aplicada": 0, "regra_sem_conteudo": 0, "regra_n_conteudo": 0, "regra_remocao_grande": 0,
           "regra_extracao_vazia": 0, "regra_chars_conteudo": 0, "regra_chars_removidos": 0, "texto_regra": "",
           "regra_cobertura_linhas": [],
           "ve2b_texto": 0, "ve2b_titulo": 0}
    try:
        html_txt, sha_payload = ler_html(col, raiz, x)
        out["sha_ok"] = int(sha_payload == x["sha256_original"])
        doc = lxml.html.document_fromstring(re.sub(r"^\s*<\?xml[^>]*\?>", "", html_txt))
    except Exception as e:
        out["erro"] = f"{type(e).__name__}: {str(e)[:100]}"
        return out
    hs = h1s(doc)
    out["n_h1"], out["h1"] = len(hs), (hs[0] if len(hs) == 1 else "")
    regra = REGRAS_SITE.get(x["fonte"])
    if not regra:
        out["com_video"] = tem_video(doc)
        return out
    out["regra_site"] = 1
    url = x["url_final"] or x["url"]
    d0 = trafilatura.bare_extraction(html_txt, url=url, **col.TRAFILATURA_OPCOES)
    t0 = (getattr(d0, "text", "") or "") if d0 is not None else ""
    tit0 = (getattr(d0, "title", "") or "").strip() if d0 is not None else ""
    out["ve2b_texto"] = int(sha256_bytes(t0.encode("utf-8")) == x["sha256_extraido"])
    out["ve2b_titulo"] = int(tit0 == x["titulo"]) if x["titulo_origem"] == "trafilatura" else int(tit0 == "")
    conteudo, n = achar_conteudo(doc, regra)
    out["regra_n_conteudo"] = n
    if conteudo is None:
        out["regra_sem_conteudo"] = 1
        out["com_video"] = tem_video(doc)
        return out
    out["com_video"] = tem_video(conteudo)
    total, rem, aplicada = remover_blocos(conteudo, regra["remover"])
    out["regra_chars_conteudo"] = total
    out["regra_chars_removidos"] = rem if aplicada else 0
    out["regra_remocao_grande"] = int(not aplicada)
    frag = lxml.html.tostring(conteudo, encoding="unicode", method="html")
    html_rec = f'<!DOCTYPE html><html><head><meta charset="utf-8"></head><body>{frag}</body></html>'
    d1 = trafilatura.bare_extraction(html_rec, url=url, **col.TRAFILATURA_OPCOES)
    t1 = (getattr(d1, "text", "") or "") if d1 is not None else ""
    if not t1.strip():
        out["regra_extracao_vazia"] = 1
        return out
    # 1.0.1 (R1a): linhas da v1 (pagina inteira) que estao no recorte, ja sem os blocos, e se a trafilatura as manteve
    bruto, t1n = norm2(texto(conteudo)), norm2(t1)
    for linha in t0.split("\n"):
        k = chave_linha(linha)
        if k and norm2(linha) in bruto:
            out["regra_cobertura_linhas"].append([k, len(linha.strip()), int(norm2(linha) in t1n)])
    out["regra_aplicada"], out["texto_regra"] = 1, t1
    return out


def tarefa(x: dict) -> dict:
    return {k: x.get(k, "") for k in ("url", "url_final", "fonte", "warc_arquivo", "warc_posicao", "warc_tamanho",
                                      "sha256_original", "sha256_extraido", "titulo", "titulo_origem")}


# ----------------------------------------------------------------- molde, titulo e montagem da v2

def remover_molde(texto_base: str, molde: set) -> tuple[str, int, int]:
    """Tira as linhas cuja chave e de molde. Devolve (texto, linhas removidas, caracteres removidos)."""
    ficam, n, c = [], 0, 0
    for linha in texto_base.split("\n"):
        k = chave_linha(linha)
        if k and k in molde:
            n += 1
            c += len(linha)
        else:
            ficam.append(linha)
    return "\n".join(ficam), n, c


def fiis_da_pagina(x: dict) -> frozenset:
    """1.0.1 (R2a): codigos de FII (abcd11 a abcd14) no endereco e no titulo da v1."""
    return frozenset(RE_TICKER.findall(f"{x.get('url', '')} {x.get('titulo', '')}".lower()))


def contar_molde(linhas: list[dict], base: dict[str, str]) -> tuple[dict[str, set], dict[str, int], dict[str, Counter],
                                                                     dict[str, dict[str, str]]]:
    """Por fonte: chaves de molde, limite, contagem de paginas do corpus com cada chave e, desde a 1.0.1 (R2a), as
    linhas protegidas: repetidas no limite do molde, mas so em paginas de um mesmo FII (o mesmo codigo unico em todas).
    Essas sao texto da serie daquele fundo, nao molde do site, e ficam fora do molde."""
    por_fonte: dict[str, list[dict]] = defaultdict(list)
    for x in linhas:
        if no_corpus(x):
            por_fonte[x["fonte"]].append(x)
    molde, limites, contagens, protegidas = {}, {}, {}, {}
    for f, lst in por_fonte.items():
        conta: Counter = Counter()
        fiis: dict[str, set] = defaultdict(set)
        so_um: dict[str, bool] = {}
        for x in lst:
            chaves = {k for k in (chave_linha(l) for l in base[x["url"]].split("\n")) if k}
            conta.update(chaves)
            t = fiis_da_pagina(x)
            for k in chaves:
                fiis[k] |= t
                so_um[k] = so_um.get(k, True) and len(t) == 1
        lim = limite_molde(len(lst))
        repetidas = {k for k, c in conta.items() if c >= lim}
        protegidas[f] = {k: next(iter(fiis[k])) for k in repetidas if so_um[k] and len(fiis[k]) == 1}
        molde[f] = repetidas - set(protegidas[f])
        limites[f], contagens[f] = lim, conta
    return molde, limites, contagens, protegidas


def cobertura(linhas_cob: list, molde: set) -> float | None:
    """1.0.1 (R1a): parte dos caracteres das linhas da v1 de dentro do recorte que a trafilatura manteve, sem as linhas
    de molde da fonte (que contavam como mantidas e escondiam a perda). None se nao ha linha para medir."""
    den = sum(c for k, c, _ in linhas_cob if k not in molde)
    num = sum(c for k, c, ok in linhas_cob if ok and k not in molde)
    return num / den if den else None


def aplicar_trava_cobertura(linhas_v1: list[dict], res: dict[str, dict]) -> dict[str, dict]:
    """1.0.1 (R1a): copia dos resultados com a trava de cobertura. O molde provisorio vem dos textos como na 1.0.0 (o
    recorte onde a regra foi aplicada); com cobertura abaixo de LIMIAR_COBERTURA a regra deixa de valer na pagina
    (fica a v1, como nas outras travas). Os resultados originais ficam intactos (conferencia de determinismo)."""
    base0 = {}
    for x in linhas_v1:
        r = res.get(x["url"])
        base0[x["url"]] = r["texto_regra"] if (r and r["regra_aplicada"]) else x["texto"]
    molde0, _, _, _ = contar_molde(linhas_v1, base0)
    fonte = {x["url"]: x["fonte"] for x in linhas_v1}
    ef = {}
    for u, r in res.items():
        e = dict(r, regra_cobertura="", regra_cobertura_baixa=0)
        if r["regra_aplicada"]:
            cob = cobertura(r["regra_cobertura_linhas"], molde0.get(fonte.get(u, ""), set()))
            if cob is not None:
                e["regra_cobertura"] = round(cob, 4)
                if cob < LIMIAR_COBERTURA:
                    e.update(regra_aplicada=0, regra_cobertura_baixa=1, texto_regra="")
        ef[u] = e
    return ef


def montar_v2(linhas_v1: list[dict], res: dict[str, dict], col) -> tuple[list[dict], dict]:
    """Aplica M1a (texto do recorte), M2a (molde), M3a (H1) e M4a (video) e recalcula hashes e marcas."""
    linhas = [dict(x) for x in linhas_v1]
    base = {}
    for x in linhas:
        r = res.get(x["url"])
        base[x["url"]] = r["texto_regra"] if (r and r["regra_aplicada"]) else x["texto"]
    molde, limites, contagens, protegidas = contar_molde(linhas, base)
    # H1 repetido como molde: nao vira titulo
    conta_h1: dict[str, Counter] = defaultdict(Counter)
    n_corpus = Counter(x["fonte"] for x in linhas if no_corpus(x))
    for x in linhas:
        r = res.get(x["url"])
        if r and r["h1"] and no_corpus(x):
            conta_h1[x["fonte"]][norm2(r["h1"])] += 1
    removidas: dict[str, Counter] = defaultdict(Counter)
    exemplo: dict[tuple[str, str], str] = {}
    prot_pag: Counter = Counter()
    prot_chars: Counter = Counter()
    exemplo_prot: dict[tuple[str, str], str] = {}
    for x in sorted(linhas, key=lambda z: (z["fonte"], z["url"])):
        r = res.get(x["url"])
        for k in ("n_chars", "n_paragrafos", "marca_curto", "marca_trecho_repetido", "marcada", "sha256_extraido",
                  "sha256_normalizado"):
            x[f"{k}_v1"] = x.get(k, "")
        x["titulo_v1"] = x["titulo"]
        for c in CAMPOS_NOVOS:
            x.setdefault(c, "0" if c not in ("sha256_extraido_v1", "sha256_normalizado_v1") else x.get(c, ""))
        if r is None:                       # sem texto na v1 (nao HTML ou erro): fica como estava
            for c in ("regra_site", "regra_aplicada", "regra_sem_conteudo", "regra_n_conteudo", "regra_remocao_grande",
                      "regra_extracao_vazia", "regra_chars_conteudo", "regra_chars_removidos", "molde_linhas_removidas",
                      "molde_chars_removidos", "n_h1", "titulo_h1_repetido", "titulo_mudou", "com_video",
                      "regra_cobertura_baixa", "molde_linhas_protegidas"):
                x[c] = "0"
            x["regra_cobertura"] = ""
            continue
        novo, n_rem, c_rem = remover_molde(base[x["url"]], molde.get(x["fonte"], set()))
        achadas = set()
        n_prot = 0
        for linha in base[x["url"]].split("\n"):
            k = chave_linha(linha)
            if k and k in molde.get(x["fonte"], set()):
                achadas.add(k)
                exemplo.setdefault((x["fonte"], k), linha.strip())
            elif k and k in protegidas.get(x["fonte"], {}):
                n_prot += 1
                prot_pag[(x["fonte"], k)] += 1
                prot_chars[x["fonte"]] += len(linha)
                exemplo_prot.setdefault((x["fonte"], k), linha.strip())
        for k in achadas:
            removidas[x["fonte"]][k] += 1
        h1_rep = 0
        titulo = x["titulo_v1"]
        origem = x.get("titulo_origem", "")
        if r["h1"]:
            lim_h1 = limite_molde(n_corpus.get(x["fonte"], 0))
            if conta_h1[x["fonte"]][norm2(r["h1"])] >= lim_h1:
                h1_rep = 1
            else:
                titulo, origem = r["h1"], "h1"
        x.update(texto=novo, titulo=titulo, titulo_origem=origem)
        x.update({c: str(r[c]) for c in ("regra_site", "regra_aplicada", "regra_sem_conteudo", "regra_n_conteudo",
                                         "regra_remocao_grande", "regra_extracao_vazia", "regra_chars_conteudo",
                                         "regra_chars_removidos", "n_h1", "com_video", "regra_cobertura",
                                         "regra_cobertura_baixa")})
        x.update(molde_linhas_removidas=str(n_rem), molde_chars_removidos=str(c_rem), titulo_h1_repetido=str(h1_rep),
                 molde_linhas_protegidas=str(n_prot),
                 titulo_mudou=str(int(titulo.strip() != x["titulo_v1"].strip())))
    # hashes, tamanhos e marcas no texto v2 (funcoes do coletor 1.2.0, com inteiros como na v1)
    trabalho = []
    for x in linhas:
        if x["url"] not in res:
            continue
        par = [p for p in x["texto"].split("\n") if p.strip()]
        x.update(n_chars=str(len(x["texto"])), n_paragrafos=str(len(par)),
                 sha256_extraido=sha256_bytes(x["texto"].encode("utf-8")),
                 sha256_normalizado=sha256_bytes(col.texto_normalizado(x["titulo"], x["texto"]).encode("utf-8")),
                 marca_curto=str(int(len(x["texto"]) < col.LIMITE_CURTO)), marca_sem_titulo=str(int(not x["titulo"])))
        trabalho.append({"url": x["url"], "fonte": x["fonte"], "texto": x["texto"], "nao_html": 0, "erro_extracao": "",
                         "marca_curto": int(x["marca_curto"]), "marca_sem_titulo": int(x["marca_sem_titulo"]),
                         "marca_sem_data": int(flag(x["marca_sem_data"]))})
    achados = col.marcar_trechos(trabalho)
    por_url = {t["url"]: t for t in trabalho}
    for x in linhas:
        t = por_url.get(x["url"])
        if t:
            x.update(n_trechos_repetidos=str(t["n_trechos_repetidos"]), marca_trecho_repetido=str(t["marca_trecho_repetido"]),
                     marcada=str(t["marcada"]))
    lista_molde = []
    for (f, k), linha in sorted(exemplo.items()):
        lista_molde.append({"fonte": f, "chave": k, "paginas_corpus": contagens[f][k], "limite": limites[f],
                            "paginas_com_remocao": removidas[f][k], "caracteres": len(linha), "linha": linha})
    lista_molde.sort(key=lambda d: (d["fonte"], -d["paginas_corpus"], d["chave"]))
    lista_prot = [{"fonte": f, "chave": k, "fii": protegidas[f][k].upper(), "paginas_corpus": contagens[f][k],
                   "limite": limites[f], "paginas_com_a_linha": prot_pag[(f, k)], "caracteres": len(linha), "linha": linha}
                  for (f, k), linha in sorted(exemplo_prot.items())]
    lista_prot.sort(key=lambda d: (d["fonte"], d["fii"], -d["paginas_corpus"], d["chave"]))
    info = {"molde": molde, "limites": limites, "lista_molde": lista_molde, "trechos_repetidos_por_fonte_v2": achados,
            "protegidas": protegidas, "lista_protegidas": lista_prot, "chars_protegidos": dict(prot_chars)}
    return linhas, info


# ----------------------------------------------------------------- conferencias V-E2

def item_ve2(nome: str, n: int, n_ok: int, detalhe: str = "") -> dict:
    return {"validacao": "V-E2", "item": nome, "n": n, "n_ok": n_ok, "proporcao": round(n_ok / n, 4) if n else "",
            "limiar": 1.0, "aprovada": int(n_ok == n), "detalhe": detalhe}


def conferir_ve2(linhas_v1: list[dict], linhas_v2: list[dict], res: dict[str, dict], molde: dict[str, set],
                 det: tuple[int, int]) -> list[dict]:
    v1 = {x["url"]: x for x in linhas_v1}
    lidas = [r for r in res.values()]
    out = [item_ve2("paginas_lidas_sem_erro", len(lidas), sum(1 for r in lidas if not r["erro"])),
           item_ve2("original_do_warc_igual_v1", len(lidas), sum(int(r["sha_ok"]) for r in lidas))]
    sem_regra = [x for x in linhas_v2 if x["url"] in res and not res[x["url"]]["regra_aplicada"]]
    ok_a = 0
    for x in sem_regra:
        esperado = "\n".join(l for l in v1[x["url"]]["texto"].split("\n")
                             if not (chave_linha(l) and chave_linha(l) in molde.get(x["fonte"], set())))
        ok_a += int(x["texto"] == esperado)
    out.append(item_ve2("ve2a_sem_regra_texto_v2_igual_v1_menos_molde", len(sem_regra), ok_a,
                        "fontes sem regra de site e paginas das 5 fontes sem regra aplicada"))
    com_regra = [r for r in lidas if r["regra_site"] and not r["erro"]]
    out.append(item_ve2("ve2b_reextracao_sem_regra_igual_v1_texto", len(com_regra), sum(r["ve2b_texto"] for r in com_regra),
                        ", ".join(sorted(REGRAS_SITE))))
    out.append(item_ve2("ve2b_reextracao_sem_regra_igual_v1_titulo", len(com_regra), sum(r["ve2b_titulo"] for r in com_regra)))
    out.append(item_ve2("extracao_deterministica_amostra", det[0], det[1], f"semente {SEMENTE_DET}"))
    # 1.0.1 (V-E2c): onde a regra ficou, a cobertura e de 80% ou mais; a trava em no maximo 1/3 das paginas por fonte
    medidas = [r for r in lidas if r["regra_aplicada"] and r.get("regra_cobertura", "") != ""]
    out.append(item_ve2("ve2c_cobertura_onde_a_regra_ficou", len(medidas),
                        sum(1 for r in medidas if r["regra_cobertura"] >= LIMIAR_COBERTURA),
                        f"limiar {LIMIAR_COBERTURA}, sem as linhas de molde"))
    fonte = {x["url"]: x["fonte"] for x in linhas_v1}
    ok_f, det_f = 0, []
    for f in sorted(REGRAS_SITE):
        rs = [r for u, r in res.items() if fonte.get(u) == f and r["regra_site"] and not r["erro"]]
        n_t = sum(int(r.get("regra_cobertura_baixa", 0)) for r in rs)
        ok_f += int(not rs or n_t <= FRACAO_MAX_TRAVA * len(rs))
        det_f.append(f"{f} {n_t}/{len(rs)}")
    out.append(item_ve2("ve2c_trava_ate_um_terco_por_fonte", len(REGRAS_SITE), ok_f, "; ".join(det_f)))
    return out


def conferir_protegidas(linhas_v1: list[dict], res: dict[str, dict], protegidas: dict[str, dict[str, str]]) -> dict:
    """1.0.1 (V-E2c, R2a): conferencia independente: cada linha protegida aparece so em paginas do corpus com um unico
    codigo de FII, o mesmo em todas, em pelo menos o limite do molde."""
    paginas: dict[tuple[str, str], list] = defaultdict(list)
    alvo = {(f, k) for f, d in protegidas.items() for k in d}
    n_corpus = Counter(x["fonte"] for x in linhas_v1 if no_corpus(x))
    for x in linhas_v1:
        if not no_corpus(x):
            continue
        r = res.get(x["url"])
        texto_base = r["texto_regra"] if (r and r["regra_aplicada"]) else x["texto"]
        for k in {chave_linha(l) for l in texto_base.split("\n")}:
            if k and (x["fonte"], k) in alvo:
                paginas[(x["fonte"], k)].append(fiis_da_pagina(x))
    ok = sum(1 for (f, k) in alvo
             if len(paginas[(f, k)]) >= limite_molde(n_corpus[f])
             and all(t == frozenset([protegidas[f][k]]) for t in paginas[(f, k)]))
    return item_ve2("ve2c_linhas_protegidas_so_de_um_fii", len(alvo), ok, "R2a: mesmo codigo de FII em todas as paginas")


def deterministica(res: dict[str, dict], linhas_v1: list[dict], col, raiz: Path) -> tuple[int, int]:
    """Refaz no processo principal uma amostra sorteada (metade das 5 fontes) e compara com o resultado do processo filho."""
    global _COL, _RAIZ
    _COL, _RAIZ = col, raiz
    com = sorted(x["url"] for x in linhas_v1 if x["url"] in res)
    regra = [u for u in com if res[u]["regra_site"]]
    outras = [u for u in com if not res[u]["regra_site"]]
    rng = random.Random(SEMENTE_DET)
    amostra = rng.sample(regra, min(N_DET // 2, len(regra))) + rng.sample(outras, min(N_DET - min(N_DET // 2, len(regra)),
                                                                                       len(outras)))
    por_url = {x["url"]: x for x in linhas_v1}
    iguais = sum(int(processar_pagina(tarefa(por_url[u])) == res[u]) for u in amostra)
    return len(amostra), iguais


# ----------------------------------------------------------------- resumo por fonte

def resumo_por_fonte(linhas_v1: list[dict], linhas_v2: list[dict], info: dict) -> list[dict]:
    v1 = {x["url"]: x for x in linhas_v1}
    out = []
    for f in sorted({x["fonte"] for x in linhas_v2}):
        ls = [x for x in linhas_v2 if x["fonte"] == f and not flag(x["nao_html"]) and not str(x["erro_extracao"]).strip()]
        corp = [x for x in ls if no_corpus(x)]
        com_m = [int(x["molde_chars_removidos"]) for x in ls if int(x["molde_chars_removidos"]) > 0]

        def soma(c: str) -> int:
            return sum(int(x[c]) for x in ls)
        out.append({"fonte": f, "paginas": len(ls), "paginas_corpus": len(corp), "regra_site": int(f in REGRAS_SITE),
                    "regra_aplicada": soma("regra_aplicada"), "regra_sem_conteudo": soma("regra_sem_conteudo"),
                    "regra_varios_conteudos": sum(1 for x in ls if int(x["regra_n_conteudo"]) > 1),
                    "regra_remocao_grande": soma("regra_remocao_grande"), "regra_extracao_vazia": soma("regra_extracao_vazia"),
                    "regra_cobertura_baixa": soma("regra_cobertura_baixa"),
                    "regra_cobertura_mediana": (lambda v: round(statistics.median(v), 3) if v else "")(
                        [float(x["regra_cobertura"]) for x in ls if x["regra_cobertura"] != ""]),
                    "chars_removidos_blocos": soma("regra_chars_removidos"), "molde_limite": info["limites"].get(f, ""),
                    "molde_linhas_distintas": len(info["molde"].get(f, set())),
                    "molde_protegidas_distintas": len(info["protegidas"].get(f, {})),
                    "paginas_com_protegidas": sum(1 for x in ls if int(x["molde_linhas_protegidas"]) > 0),
                    "molde_chars_protegidos": info["chars_protegidos"].get(f, 0), "paginas_com_molde": len(com_m),
                    "molde_linhas_removidas": soma("molde_linhas_removidas"), "molde_chars_removidos": sum(com_m),
                    "molde_chars_mediana": mediana(com_m), "titulos_trocados": soma("titulo_mudou"),
                    "titulo_por_h1": sum(1 for x in ls if x["titulo_origem"] == "h1"),
                    "titulo_h1_repetido": soma("titulo_h1_repetido"), "com_video": soma("com_video"),
                    "chars_mediana_v1": mediana([len(v1[x["url"]]["texto"]) for x in ls]),
                    "chars_mediana_v2": mediana([len(x["texto"]) for x in ls]),
                    "curtas_v1": sum(int(flag(x["marca_curto_v1"])) for x in ls), "curtas_v2": soma("marca_curto"),
                    "vazias_v2": sum(1 for x in ls if not x["texto"].strip()),
                    "f4a_marcadas_v1": sum(int(flag(x["marca_trecho_repetido_v1"])) for x in ls),
                    "f4a_marcadas_v2": soma("marca_trecho_repetido")})
    return out


def texto_resumo(por_fonte: list[dict], ve2: list[dict], segundos: float, n_paginas: int) -> str:
    ok = all(v["aprovada"] for v in ve2)
    L = [f"{VERSAO} {REVISAO} - limpeza M1 - {agora_utc()} - {n_paginas} paginas com texto - {segundos / 60:.1f} min", "",
         "Por fonte (regra = M1a nas 5 fontes; molde = M2a; titulo = M3a; video = M4a):",
         "  fonte | paginas | regra aplicada | sem conteudo | varios conteudos | remocao grande | extracao vazia"
         " | cobertura baixa (mediana)"
         " | molde: limite, linhas distintas, paginas, chars (mediana) | protegidas (R2a): linhas, paginas, chars"
         " | titulos trocados (H1; H1 repetido)"
         " | com video | chars mediana v1 -> v2 | curtas v1 -> v2 | vazias | F4a v1 -> v2"]
    for r in por_fonte:
        regra = (f"{r['regra_aplicada']} | {r['regra_sem_conteudo']} | {r['regra_varios_conteudos']} | "
                 f"{r['regra_remocao_grande']} | {r['regra_extracao_vazia']} | {r['regra_cobertura_baixa']} "
                 f"({r['regra_cobertura_mediana'] if r['regra_cobertura_mediana'] != '' else '-'})"
                 ) if r["regra_site"] else "- | - | - | - | - | -"
        L.append(f"  {r['fonte']} | {r['paginas']} | {regra} | {r['molde_limite']}, {r['molde_linhas_distintas']}, "
                 f"{r['paginas_com_molde']}, {r['molde_chars_removidos']} ({r['molde_chars_mediana'] or 0}) | "
                 f"{r['molde_protegidas_distintas']}, {r['paginas_com_protegidas']}, {r['molde_chars_protegidos']} | "
                 f"{r['titulos_trocados']} ({r['titulo_por_h1']}; {r['titulo_h1_repetido']}) | {r['com_video']} | "
                 f"{r['chars_mediana_v1']} -> {r['chars_mediana_v2']} | {r['curtas_v1']} -> {r['curtas_v2']} | "
                 f"{r['vazias_v2']} | {r['f4a_marcadas_v1']} -> {r['f4a_marcadas_v2']}")
    tot = {k: sum(int(r[k]) for r in por_fonte) for k in ("paginas", "regra_aplicada", "regra_sem_conteudo",
                                                           "regra_remocao_grande", "regra_extracao_vazia",
                                                           "regra_cobertura_baixa", "paginas_com_molde",
                                                           "molde_protegidas_distintas", "molde_chars_protegidos",
                                                           "molde_chars_removidos", "titulos_trocados", "com_video",
                                                           "curtas_v1", "curtas_v2", "vazias_v2", "f4a_marcadas_v1",
                                                           "f4a_marcadas_v2")}
    L += ["", f"Total: {tot}", "", "V-E2 (conferencias automaticas; limiar 100%):"]
    for v in ve2:
        L.append(f"  {v['item']}: {v['n_ok']} de {v['n']} {'ok' if v['aprovada'] else 'FALHOU'}"
                 + (f" ({v['detalhe']})" if v["detalhe"] else ""))
    L.append(f"V-E2: {'APROVADA' if ok else 'REPROVADA (nada pode ser publicado)'}")
    return "\n".join(L) + "\n"


# ----------------------------------------------------------------- execucao

def executar(a: argparse.Namespace) -> int:
    raiz = Path(a.root).resolve()
    col, sha_col = carregar_coletor(raiz / a.coletor, None if a._sem_sha else SHA_COLETOR)
    pasta = raiz / a.textos
    destino_rel = a.saida or TEXTOS_V3
    if a.write and (raiz / destino_rel).exists():
        raise SystemExit(f"Saida existente, sem sobrescrita: {raiz / destino_rel}. Nada foi gravado.")
    prog = Progresso(a.progresso)
    t0 = time.monotonic()
    linhas_v1, man1, sha_man1 = ler_v1(pasta)
    com_texto = [x for x in linhas_v1 if not flag(x["nao_html"]) and not str(x["erro_extracao"]).strip()]
    tarefas = [tarefa(x) for x in sorted(com_texto, key=lambda z: (z["fonte"] not in REGRAS_SITE, z["fonte"], z["url"]))]
    n_proc = max(1, int(a.processos or max(1, min(8, (os.cpu_count() or 2) // 2))))
    print(f"{'' if a.write else 'PREVIA '}{VERSAO} {REVISAO}{'' if a.write else ': nada sera gravado'}", flush=True)
    print(f"v1: {len(linhas_v1)} paginas; com texto: {len(com_texto)}; das 5 fontes da M1: "
          f"{sum(1 for t in tarefas if t['fonte'] in REGRAS_SITE)}; processos: {n_proc}", flush=True)
    res: dict[str, dict] = {}
    prog(0, len(tarefas), "paginas", forcar=True)
    with get_context("spawn").Pool(n_proc, initializer=_iniciar, initargs=(str(raiz), str(raiz / a.coletor))) as pool:
        for i, r in enumerate(pool.imap(processar_pagina, tarefas, chunksize=8), 1):
            res[r["url"]] = r
            prog(i, len(tarefas), "paginas")
    prog(len(tarefas), len(tarefas), "molde, titulos e conferencias", forcar=True)
    res_ef = aplicar_trava_cobertura(linhas_v1, res)           # 1.0.1: trava de cobertura (R1a)
    linhas_v2, info = montar_v2(linhas_v1, res_ef, col)
    det = deterministica(res, linhas_v1, col, raiz)
    ve2 = conferir_ve2(linhas_v1, linhas_v2, res_ef, info["molde"], det)
    ve2.append(conferir_protegidas(linhas_v1, res_ef, info["protegidas"]))
    por_fonte = resumo_por_fonte(linhas_v1, linhas_v2, info)
    segundos = time.monotonic() - t0
    resumo = texto_resumo(por_fonte, ve2, segundos, len(com_texto))
    aprovada = all(v["aprovada"] for v in ve2)
    print(resumo, flush=True)
    if not a.write:
        prog(len(tarefas), len(tarefas), "previa concluida", terminado=True)
        if not aprovada:
            print("PARE: a V-E2 falhou; nada pode ser publicado.")
            return 3
        print("Para gravar: python scripts/cd07b_limpar_textos.py --write")
        return 0
    if not aprovada:
        prog(len(tarefas), len(tarefas), "V-E2 reprovada", terminado=True)
        print("PARE: a V-E2 falhou; nada foi publicado.")
        return 3
    prog(len(tarefas), len(tarefas), "gravando a publicacao", forcar=True)
    campos_meta = list(col.CAMPOS_TEXTOS_META) + CAMPOS_NOVOS
    linhas_v2.sort(key=lambda x: (x["fonte"], x["url"]))
    df = pd.DataFrame([{**{k: str(x.get(k, "")) for k in campos_meta}, "titulo": x["titulo"], "texto": x["texto"],
                        "titulo_v1": x["titulo_v1"]} for x in linhas_v2], columns=campos_meta + ["titulo", "texto", "titulo_v1"])
    buf = io.BytesIO()
    df.to_parquet(buf, index=False)
    sit = (pasta / "cd07b_situacao_urls.csv").read_bytes()
    marcas = col.marcas_por_fonte([{"fonte": x["fonte"]} for x in linhas_v2],
                                  list(csv.DictReader(io.StringIO(sit.decode("utf-8-sig")))),
                                  [{**x, **{k: int(flag(x[k])) for k in ("nao_html", "marca_curto", "marca_sem_titulo",
                                                                          "marca_sem_data", "marca_trecho_repetido",
                                                                          "marcada", "paywall_jsonld", "conflito_api_pagina")}}
                                   for x in linhas_v2])
    arquivos = {"cd07b_textos.parquet": buf.getvalue(),
                "cd07b_textos_meta.csv": csv_bytes([{k: x.get(k, "") for k in campos_meta} for x in linhas_v2], campos_meta),
                "cd07b_situacao_urls.csv": sit,
                "cd07b_marcas_por_fonte.csv": csv_bytes(marcas, col.CAMPOS_MARCAS_FONTE),
                "cd07b_limpeza_por_fonte.csv": csv_bytes(por_fonte, CAMPOS_POR_FONTE),
                "cd07b_ve2.csv": csv_bytes(ve2, CAMPOS_VE2),
                "cd07b_limpeza_resumo.txt": resumo.encode("utf-8"),
                ARQ_MOLDE: csv_bytes(info["lista_molde"], CAMPOS_MOLDE),
                ARQ_PROTEGIDAS: csv_bytes(info["lista_protegidas"], CAMPOS_PROTEGIDAS)}
    manifesto = {"versao": VERSAO, "revisao_script": REVISAO, "etapa": "limpar", "criado_em_utc": agora_utc(),
                 "script_sha256": sha256_arquivo(Path(__file__).resolve()), "coletor_sha256": sha_col,
                 "entrada": {"pasta": a.textos, "manifesto_sha256": sha_man1, "versao": man1.get("versao"),
                             "revisao_script": man1.get("revisao_script")},
                 "proposta": ("PROPOSTA_CD07b_M1_regras_extracao_v1.md; ok em 30/11/2026, 12h39 (M1a, M2a, M3a, M4a); "
                              "proposta_cd07b_limpeza_101_v2.md; ok em 30/11/2026, 14h44 (R1a', R2a, R3a; V-E2c)"),
                 "trava_cobertura": {"limiar": LIMIAR_COBERTURA, "fracao_max_por_fonte": FRACAO_MAX_TRAVA,
                                     "medida": "caracteres das linhas da v1 (20+ normalizados) de dentro do recorte, sem os "
                                               "blocos removidos e sem as linhas de molde provisorio, mantidos pela trafilatura"},
                 "regras_site": REGRAS_SITE, "limite_remocao": LIMITE_REMOCAO,
                 "molde": {"min_caracteres_normalizados": MOLDE_MIN_CHARS, "fracao_paginas": MOLDE_FRACAO,
                           "min_paginas": MOLDE_MIN_PAGINAS, "contagem": "paginas do corpus da fonte",
                           "linhas_distintas_por_fonte": {f: len(s) for f, s in sorted(info["molde"].items())},
                           "protecao_serie_r2a": "linha repetida so em paginas do corpus com um unico codigo de FII "
                                                 "(abcd11 a abcd14, no endereco ou no titulo da v1), o mesmo em todas",
                           "protegidas_distintas_por_fonte": {f: len(d) for f, d in sorted(info["protegidas"].items()) if d},
                           "limite_por_fonte": dict(sorted(info["limites"].items()))},
                 "titulo": "H1 unico com texto; senao o da v1; H1 repetido como molde nao vale",
                 "video": "iframe/embed/object/video do YouTube ou Vimeo; no conteudo do artigo nas 5 fontes, na pagina nas outras",
                 "trafilatura_opcoes": col.TRAFILATURA_OPCOES, "janelas_no_corpus": list(JANELAS_NO_CORPUS),
                 "ambiente": {"python": platform.python_version(),
                              **{p: versao_pacote(p) for p in ("trafilatura", "htmldate", "lxml", "pandas", "pyarrow")}},
                 "paginas": len(linhas_v2), "paginas_com_texto": len(com_texto),
                 "ve2": [{k: v[k] for k in ("item", "n", "n_ok", "aprovada")} for v in ve2], "ve2_aprovada": int(aprovada),
                 "trechos_repetidos_por_fonte_v2": info["trechos_repetidos_por_fonte_v2"],
                 "segundos": round(segundos, 1),
                 "texto_so_no_wsl": ["cd07b_textos.parquet", ARQ_MOLDE, ARQ_PROTEGIDAS]}
    pub = publicar(raiz, destino_rel, arquivos, manifesto)
    prog(len(tarefas), len(tarefas), "publicado", terminado=True)
    print(f"Publicado em {pub.relative_to(raiz)}")
    return 0


# ----------------------------------------------------------------- self-test

def _registro_warc(url: str, corpo: bytes, gz: bool = False) -> bytes:
    payload = gzip.compress(corpo, mtime=0) if gz else corpo
    http = (b"HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\n" + (b"Content-Encoding: gzip\r\n" if gz else b"")
            + b"\r\n" + payload)
    cab = (f"WARC/1.1\r\nWARC-Type: response\r\nWARC-Target-URI: {url}\r\nContent-Type: application/http; msgtype=response\r\n"
           f"Content-Length: {len(http)}\r\n\r\n").encode("utf-8")
    return gzip.compress(cab + http + b"\r\n\r\n", mtime=0)


def _par(f: str, i: int, j: int) -> str:
    return (f"Paragrafo {j} da noticia {i} de {f}: o fundo imobiliario {f.upper()}{i}11 informou aos cotistas que a "
            f"vacancia do portfolio caiu e que os contratos de locacao {i}-{j} foram renegociados com prazo maior.")


MOLDE_T = "Aviso legal: este conteudo e meramente informativo e nao constitui recomendacao de investimento em fundos."
QUASE_T = "Linha repetida em poucas paginas do site, que nao chega ao limite do molde e deve ficar no texto."
FORA_T = "Linha que se repete em 3 paginas do corpus e em 6 de fora da janela: nao e molde e deve ficar no texto."
LONGO_T = ("Bloco institucional longo repetido no fim das noticias do portal, com a descricao da empresa, a lista de "
           "produtos, os enderecos das redes sociais e o aviso de que o conteudo nao e recomendacao de investimento.")
SERIE_T = "Texto da serie do fundo ABCD11 repetido nas notas mensais do mesmo fundo, que e conteudo e deve ficar."
SERIE2_T = "Linha repetida em notas do ABCD11 e numa pagina que fala de dois fundos, que por isso e molde e sai do texto."
SERIE3_T = "Linha repetida em notas do ABCD11 e numa pagina sem codigo de fundo, que por isso e molde e sai do texto."
SERIE4_T = "Linha repetida em notas do ABCD11 e numa nota so do EFGH11, de fundos diferentes, que e molde e sai do texto."
JUNK = {"capitalizo": "Inscreva-se no nosso canal do YouTube e siga a Capitalizo nas redes sociais para mais conteudo.",
        "investidor10": "Cadastre-se gratis e receba as melhores recomendacoes de fundos imobiliarios no seu e-mail.",
        "investnews": "Anuncio publicitario patrocinado por uma corretora parceira com taxa zero para fundos.",
        "orionresearch": "Conheca o Orion Hub, a plataforma completa de analises de fundos imobiliarios da Orion.",
        "daytradebrasil": "Posts relacionados: outro fundo imobiliario anuncia dividendos recordes neste mes."}


def _pagina(f: str, i: int, cen: str, extras: str = "") -> str:
    """HTML sintetico. cen: normal, sem_conteudo, remocao_grande, dois_conteudos, dois_h1, sem_h1, video_fora,
    logo_h1 (o H1 e o nome do site), molde (linha de molde no corpo). extras: paragrafos a mais (fontes sem regra)."""
    pars = "".join(f"<p>{_par(f, i, j)}</p>" for j in range(1, 4))
    titulo = f"Manchete {i} de {f} sobre o fundo {f.upper()}{i}11"
    h1 = "" if cen == "sem_h1" else (f"<h1>Portal {f}</h1>" if cen == "logo_h1" else f"<h1>{titulo}</h1>")
    h1b = "<h1>Segundo H1 da pagina</h1>" if cen == "dois_h1" else ""
    extra_molde = f"<p>{MOLDE_T}</p>" if cen in ("molde", "normal", "molde_fora", "longo") else ""
    extra_molde += f"<p>{FORA_T}</p>" if cen == "molde_fora" else ""
    extra_molde += f"<p>{LONGO_T}</p>" if cen == "longo" else ""
    quase = f"<p>{QUASE_T}</p>" if cen == "quase" else ""
    cab = (f'<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>SEO {i} | {f}</title>'
           f'<meta property="og:title" content="Titulo SEO {i} de {f}"></head><body><header><nav><a href="/">Inicio</a> '
           f'<a href="/fiis">Fundos imobiliarios</a></nav></header>')
    rod = '<footer>Rodape do site com todos os direitos reservados e links institucionais diversos.</footer></body></html>'
    video = '<iframe src="https://www.youtube.com/embed/abc123" title="video"></iframe>'
    jk = f"{JUNK.get(f, '')} Codigo {i}."
    if f == "daytradebrasil":
        corpo = (f'<div class="post-meta">Por Fulano de Tal, em 02/01/2024, na categoria Fundos Imobiliarios</div>{h1}{h1b}'
                 f'<div class="entry-content">{pars}{extra_molde}{quase}{video if cen != "video_fora" else ""}</div>'
                 f'<h3>Posts relacionados</h3><ul><li>{jk}</li></ul>' + (video if cen == "video_fora" else ""))
        if cen == "sem_conteudo":
            corpo = f'{h1}<div class="post-body">{pars}{extra_molde}</div>'
        if cen == "dois_conteudos":
            corpo = (f'{h1}<div class="entry-content"><p>Resumo curto em outro bloco.</p></div>'
                     f'<div class="entry-content">{pars}<div class="entry-content"><p>Bloco aninhado dentro do conteudo '
                     f'principal com texto suficiente.</p></div></div>')
    elif f == "investidor10":
        corpo = (f'<div class="modal-default"><p>{jk}</p></div><div class="news-container">{h1}{h1b}{pars}{extra_molde}'
                 f'{quase}<div class="modal-signup"><p>Assine o plano premium e tenha acesso a carteira recomendada {i}.</p></div>'
                 f'<aside><h3>Outras noticias</h3><ul><li>Outro fundo anuncia dividendos recordes em dezembro {i}.</li></ul></aside>'
                 f'<p>Paragrafo final da noticia {i}: a gestora reforcou a estrategia de longo prazo.</p></div>')
    elif f == "investnews":
        corpo = (f'<article class="default-post-template">{h1}{h1b}{pars}{extra_molde}{quase}'
                 f'<div class="floating-ad-container"><p>{jk}</p></div>'
                 f'<div class="shareholder-info"><p>Os cotistas do fundo {i} aprovaram a emissao de novas cotas em assembleia.</p></div>'
                 f'<div class="author-description"><p>Fulano e jornalista ha vinte anos e cobre o mercado de fundos {i}.</p></div>'
                 f'<div class="share">Compartilhe</div></article>')
    elif f == "orionresearch":
        corpo = (f'{h1}{h1b}<div class="elementor-widget-theme-post-content"><div class="elementor-widget-container">{pars}'
                 f'{extra_molde}{quase}<div class="orion-hub-link"><p>{jk}</p></div></div></div>'
                 f'<div class="popup"><p>Baixe nosso relatorio gratuito de fundos imobiliarios agora mesmo.</p></div>')
    elif f == "capitalizo":
        bloco = (f'<div class="col-lg-12"><p>{jk}</p></div>' if cen != "remocao_grande" else
                 f'<div class="col-lg-12">{pars}</div>')
        corpo = (f'{h1}{h1b}<div class="elementor-widget-theme-post-content">'
                 + ("" if cen == "remocao_grande" else pars) + f'{extra_molde}{quase}{bloco}</div>')
    else:
        corpo = (f'<main><article>{h1}{h1b}{pars}{extras}{extra_molde}{quase}'
                 + (video if cen == "video_fora" else "") + '</article></main><aside>Mais lidas da semana no portal</aside>')
    return cab + corpo + rod


def _self_test(raiz_real: Path, coletor_rel: str) -> None:
    import contextlib
    import lxml.html
    from datetime import date
    checks = 0

    def checa(cond: bool, msg: str) -> None:
        nonlocal checks
        if not cond:
            raise AssertionError(msg)
        checks += 1

    # 1) seletores
    checa(css_para_xpath(".share", True) == ".//*[contains(concat(' ', normalize-space(@class), ' '), ' share ')]",
          "xpath de .classe")
    checa(css_para_xpath("div.entry-content", False).startswith("//div[contains(concat("), "xpath de tag.classe")
    checa(css_para_xpath('[class*="col-lg"]', True) == ".//*[contains(@class, 'col-lg')]", "xpath de [class*=]")
    checa(css_para_xpath("aside", True) == ".//aside", "xpath de tag")
    for ruim in ("div > p", "#id", "a:hover", ""):
        try:
            css_para_xpath(ruim, True)
            checa(False, f"seletor {ruim!r} aceito")
        except ValueError:
            checks += 1
    d = lxml.html.document_fromstring('<html><body><div class="share-count shareholder"><p>x</p></div>'
                                      '<div class="a share b"><p>y</p></div></body></html>')
    checa(len(d.xpath(css_para_xpath(".share", False))) == 1, ".share casa so a classe inteira")
    for f, r in REGRAS_SITE.items():
        for s in [r["conteudo"]] + r["remover"]:
            css_para_xpath(s, True)
            checks += 1
    # 2) molde: limite e chave
    checa(limite_molde(100) == 5 and limite_molde(500) == 5 and limite_molde(501) == 6 and limite_molde(11148) == 112,
          "limite do molde")
    checa(chave_linha("Curta, de 19 letras") == "" and chave_linha("  Aviso: LEGAL de vinte!! ") == chave_linha("aviso legal de vinte"),
          "chave da linha normalizada")
    t, n, c = remover_molde("a\n" + MOLDE_T + "\nb", {chave_linha(MOLDE_T)})
    checa(t == "a\nb" and n == 1 and c == len(MOLDE_T), "remocao da linha de molde")
    # 1.0.1 (R1a'): cobertura sem as linhas de molde e trava
    km = chave_linha(MOLDE_T)
    checa(cobertura([["a", 100, 1], ["b", 100, 0]], set()) == 0.5 and cobertura([["a", 100, 1], ["b", 100, 0]], {"b"}) == 1.0
          and cobertura([["a", 100, 1]], {"a"}) is None and cobertura([], set()) is None, "cobertura")
    corpo_v1 = [{"url": f"u{i}", "fonte": "f", "texto": "v1", "titulo": "", "janela": "dentro", "nao_html": "0",
                 "erro_extracao": ""} for i in range(6)]
    res_t = {f"u{i}": {"regra_aplicada": 1, "texto_regra": MOLDE_T + "\nresto", "regra_site": 1, "erro": "",
                       "regra_cobertura_linhas": [[km, 1500, 1], ["perdida", 300, 0]] if i == 0 else
                       ([["k", 100, 1], ["j", 100, 0]] if i == 1 else ([["k", 900, 1], ["j", 100, 0]] if i == 2 else []))}
             for i in range(6)}
    ef = aplicar_trava_cobertura(corpo_v1, res_t)
    checa(ef["u0"]["regra_aplicada"] == 0 and ef["u0"]["regra_cobertura_baixa"] == 1 and ef["u0"]["regra_cobertura"] == 0.0
          and ef["u0"]["texto_regra"] == "", "trava: a linha de molde mantida nao esconde a perda (R1a')")
    checa(ef["u1"]["regra_cobertura_baixa"] == 1 and ef["u2"]["regra_cobertura_baixa"] == 0 and ef["u2"]["regra_aplicada"] == 1
          and ef["u2"]["regra_cobertura"] == 0.9 and ef["u3"]["regra_cobertura"] == "" and ef["u3"]["regra_aplicada"] == 1,
          "trava: 50% cai, 90% fica, sem linha para medir fica")
    checa(res_t["u0"]["regra_aplicada"] == 1 and "regra_cobertura_baixa" not in res_t["u0"], "trava nao altera o original")
    lid = {**{u: dict(r, sha_ok=1, ve2b_texto=1, ve2b_titulo=1) for u, r in ef.items()}}
    linhas_t = [dict(x, fonte="investidor10") for x in corpo_v1]
    vt = {v["item"]: v for v in conferir_ve2(linhas_t, [], lid, {}, (1, 1))}
    checa(vt["ve2c_trava_ate_um_terco_por_fonte"]["aprovada"] == 1 and vt["ve2c_cobertura_onde_a_regra_ficou"]["aprovada"] == 1,
          "V-E2c: 2 de 6 na trava (1/3) passa")
    lid["u2"] = dict(lid["u2"], regra_cobertura_baixa=1, regra_aplicada=0)
    vt = {v["item"]: v for v in conferir_ve2(linhas_t, [], lid, {}, (1, 1))}
    checa(vt["ve2c_trava_ate_um_terco_por_fonte"]["aprovada"] == 0, "V-E2c: 3 de 6 na trava reprova")
    lid["u2"] = dict(lid["u2"], regra_cobertura_baixa=0, regra_aplicada=1, regra_cobertura=0.5)
    vt = {v["item"]: v for v in conferir_ve2(linhas_t, [], lid, {}, (1, 1))}
    checa(vt["ve2c_cobertura_onde_a_regra_ficou"]["aprovada"] == 0, "V-E2c: regra com cobertura < 80% reprova")
    # 1.0.1 (V-E2c, R2a): conferencia independente das linhas protegidas
    ser = [{"url": f"https://x.com/{'abcd11' if i < 5 else 'efgh11'}-n{i}/", "fonte": "f", "titulo": "", "janela": "dentro",
            "nao_html": "0", "erro_extracao": "", "texto": f"inicio {i}\n{SERIE_T}" if i < 5 or i == 5 else "x"} for i in range(6)]
    prot = {"f": {chave_linha(SERIE_T): "abcd11"}}
    checa(conferir_protegidas(ser, {}, prot)["aprovada"] == 0, "V-E2c: linha protegida que aparece em outro FII reprova")
    ser[5]["texto"] = "inicio 5"
    checa(conferir_protegidas(ser, {}, prot)["aprovada"] == 1, "V-E2c: linha protegida so do ABCD11 passa")
    ser[4]["texto"] = "inicio 4"
    checa(conferir_protegidas(ser, {}, prot)["aprovada"] == 0, "V-E2c: linha protegida abaixo do limite do molde reprova")

    with tempfile.TemporaryDirectory() as td:
        raiz = Path(td) / "proj"
        (raiz / "scripts").mkdir(parents=True)
        shutil.copy2(raiz_real / coletor_rel, raiz / "scripts" / "cd07b_coletar_portais.py")
        col, _ = carregar_coletor(raiz / "scripts" / "cd07b_coletar_portais.py", None)
        v1 = raiz / TEXTOS_V1
        v1.mkdir(parents=True)
        warc_rel = "data/text_corpus/raw/portais/x/20261129/cd07b_fase2_t.warc.gz"
        (raiz / warc_rel).parent.mkdir(parents=True)
        fontes = {"alfa": 40, "beta": 12, "capitalizo": 8, "daytradebrasil": 9, "investidor10": 6, "investnews": 6,
                  "orionresearch": 6, "gama": 15}
        # 1.0.1 (R2a) 'gama': SERIE_T so em notas do ABCD11 (0 a 7): protegida; SERIE2_T em 0 a 4 e na 12 (ABCD11 e
        # EFGH11): molde; SERIE3_T em 0 a 3 e na 14 (sem codigo): molde
        url_gama = {**{i: f"https://gama.com.br/abcd11-nota-{i}/" for i in range(8)},
                    **{8 + k: f"https://gama.com.br/{t}-nota-{8 + k}/" for k, t in enumerate(("efgh11", "ijkl12", "mnop13", "qrst14"))},
                    12: "https://gama.com.br/abcd11-e-efgh11-nota-12/", 13: "https://gama.com.br/abcd11-nota-13/",
                    14: "https://gama.com.br/noticia-14/"}

        def extras_gama(i: int) -> str:
            return ((f"<p>{SERIE_T}</p>" if i < 8 else "") + (f"<p>{SERIE2_T}</p>" if i < 5 or i == 12 else "")
                    + (f"<p>{SERIE3_T}</p>" if i < 4 or i == 14 else "") + (f"<p>{SERIE4_T}</p>" if i < 4 or i == 8 else ""))
        cenarios = {("capitalizo", 1): "remocao_grande", ("daytradebrasil", 1): "sem_conteudo",
                    ("daytradebrasil", 2): "dois_conteudos", ("daytradebrasil", 3): "video_fora",
                    ("investnews", 1): "dois_h1", ("orionresearch", 1): "sem_h1", ("alfa", 1): "video_fora",
                    ("alfa", 2): "dois_h1", ("alfa", 3): "quase", ("alfa", 4): "quase", ("alfa", 5): "quase",
                    ("alfa", 6): "quase"}
        for i in range(10, 16):
            cenarios[("beta", i - 9)] = "logo_h1"
        meta, txt = [], []
        with (raiz / warc_rel).open("wb") as w:
            for f, n in fontes.items():
                for i in range(n):
                    url = url_gama[i] if f == "gama" else f"https://{f}.com.br/noticia-{i}/"
                    cen = cenarios.get((f, i), "molde" if i >= 2 else "normal")
                    if f == "alfa" and (i >= 34 or i in (8, 9, 10)):
                        cen = "molde_fora"
                    if f == "beta" and i >= 7:
                        cen = "longo"
                    html_b = _pagina(f, i, cen, extras=extras_gama(i) if f == "gama" else "").encode("utf-8")
                    pos = w.tell()
                    reg = _registro_warc(url, html_b, gz=(i % 2 == 0))
                    w.write(reg)
                    r = col.extrair_pagina(gzip.compress(html_b, mtime=0) if i % 2 == 0 else html_b, url,
                                           "text/html; charset=utf-8", "gzip" if i % 2 == 0 else "", "", date(2024, 1, 5))
                    janela = "dentro"
                    if f == "alfa" and i >= 34:
                        janela = "depois"        # 6 paginas fora da janela com a linha de molde
                    linha = {k: str(r.get(k, "")) for k in col.CAMPOS_TEXTOS_META}
                    linha.update(url=url, url_final=url, fonte=f, dominio=f"{f}.com.br", janela=janela,
                                 warc_arquivo=warc_rel, warc_posicao=str(pos), warc_tamanho=str(len(reg)),
                                 marca_trecho_repetido="0", marcada="0", n_trechos_repetidos="0")
                    meta.append(linha)
                    txt.append({"url": url, "titulo": r["titulo"], "texto": r["texto"]})
            meta.append({k: "" for k in col.CAMPOS_TEXTOS_META} | {"url": "https://alfa.com.br/arquivo.pdf", "fonte": "alfa",
                                                                    "janela": "sem_data", "nao_html": "1",
                                                                    "marca_curto": "1"})
            txt.append({"url": "https://alfa.com.br/arquivo.pdf", "titulo": "", "texto": ""})
        # marcas F4a da v1, como no extrair (funcao do coletor)
        trab = [{"url": m["url"], "fonte": m["fonte"], "texto": t["texto"], "nao_html": int(m["nao_html"] == "1"),
                 "erro_extracao": "", "marca_curto": int(m["marca_curto"] == "1"), "marca_sem_titulo": 0, "marca_sem_data": 0}
                for m, t in zip(meta, txt)]
        col.marcar_trechos(trab)
        for m, t in zip(meta, trab):
            m.update(n_trechos_repetidos=str(t["n_trechos_repetidos"]), marca_trecho_repetido=str(t["marca_trecho_repetido"]),
                     marcada=str(t["marcada"]))
        # 'alfa': a linha de molde esta em 28 paginas do corpus (0 e 7 a 33) e em 6 de fora; 'quase' em 4: limite 5;
        # FORA_T em 3 do corpus (8 a 10) e 6 de fora: fica. 'beta': LONGO_T (200+ caracteres) em 5 de 12: molde e F4a
        (v1 / "cd07b_textos_meta.csv").write_bytes(csv_bytes(meta, col.CAMPOS_TEXTOS_META))
        pd.DataFrame(txt).to_parquet(v1 / "cd07b_textos.parquet", index=False)
        sit = [{"url": m["url"], "fonte": m["fonte"], "dominio": m["dominio"], "criterio": "fii", "situacao": "ok"} for m in meta]
        (v1 / "cd07b_situacao_urls.csv").write_bytes(csv_bytes(sit, col.CAMPOS_SITUACAO))

        def fecha_manifesto() -> None:
            man = {"versao": "CD07b_v1", "revisao_script": "1.2.0",
                   "outputs_sha256": {p.name: sha256_arquivo(p) for p in v1.iterdir() if p.name != MANIFESTO}}
            (v1 / MANIFESTO).write_bytes(json_bytes(man))
        fecha_manifesto()

        def ns(**kw):
            base = dict(root=str(raiz), coletor=COLETOR_PADRAO, textos=TEXTOS_V1, saida=None, write=False, processos=2,
                        progresso=str(Path(td) / "prog.json"), _sem_sha=True)
            base.update(kw)
            return argparse.Namespace(**base)

        def roda(**kw) -> tuple[int, str]:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                try:
                    rc = executar(ns(**kw))
                except SystemExit as e:
                    print(str(e))
                    rc = 99
            return rc, buf.getvalue()

        # 3) previa nao grava
        rc, out = roda()
        checa(rc == 0 and "PREVIA" in out and "V-E2: APROVADA" in out and not (raiz / TEXTOS_V3).exists(),
              "previa: " + out[-1500:])
        prog = json.loads((Path(td) / "prog.json").read_text(encoding="utf-8"))
        n_txt = sum(fontes.values())
        n_regra = sum(n for f, n in fontes.items() if f in REGRAS_SITE)
        checa(prog["terminado"] and prog["feitos"] == prog["total"] == n_txt, f"progresso {prog}")
        rc, out = roda(_sem_sha=False)
        checa(rc == 0, "o coletor 1.2.0 (sha256 conferido) foi recusado: " + out[:300])
        # 4) gravar
        rc, out = roda(write=True)
        v2 = raiz / TEXTOS_V3
        checa(rc == 0 and (v2 / MANIFESTO).exists(), "--write falhou: " + out[-1500:])
        man = json.loads((v2 / MANIFESTO).read_text(encoding="utf-8"))
        checa(man["ve2_aprovada"] == 1 and all(man["outputs_sha256"][p.name] == sha256_arquivo(p)
                                               for p in v2.iterdir() if p.name != MANIFESTO), "manifesto da v2")
        df2 = pd.read_parquet(v2 / "cd07b_textos.parquet")
        checa(len(df2) == n_txt + 1 and set(df2["url"]) == {m["url"] for m in meta}, "todas as linhas da v1 na v2")
        x = {r["url"]: r for r in df2.to_dict("records")}

        def u(f: str, i: int) -> dict:
            return x[f"https://{f}.com.br/noticia-{i}/"]
        # M1a: recorte e remocao
        for f in ("investidor10", "investnews", "orionresearch", "capitalizo", "daytradebrasil"):
            r = u(f, 0)
            checa(r["regra_aplicada"] == "1" and _par(f, 0, 1) in r["texto"] and _par(f, 0, 3) in r["texto"],
                  f"{f}: texto do artigo com a regra: {r['texto'][:300]!r}")
            checa(JUNK[f] not in r["texto"], f"{f}: lixo ficou no texto: {r['texto']!r}")
        checa("Assine o plano premium" not in u("investidor10", 0)["texto"] and "Outro fundo anuncia" not in
              u("investidor10", 0)["texto"] and "Paragrafo final da noticia 0" in u("investidor10", 0)["texto"],
              "investidor10: modal e aside removidos, paragrafo final mantido")
        r = u("investnews", 0)
        checa("jornalista ha vinte anos" not in r["texto"] and int(r["regra_chars_removidos"]) > 0, "biografia removida")
        dn = lxml.html.document_fromstring(_pagina("investnews", 0, "normal"))
        cn, _ = achar_conteudo(dn, REGRAS_SITE["investnews"])
        remover_blocos(cn, REGRAS_SITE["investnews"]["remover"])
        tn = texto(cn)
        checa("aprovaram a emissao" in tn and "jornalista" not in tn and "Compartilhe" not in tn and "Anuncio" not in tn,
              "investnews: .share nao remove .shareholder-info; os blocos listados saem")
        checa("Rodape do site" not in u("orionresearch", 0)["texto"] and "relatorio gratuito" not in
              u("orionresearch", 0)["texto"], "orionresearch: popup e rodape fora do recorte")
        r = u("capitalizo", 1)
        checa(r["regra_remocao_grande"] == "1" and r["regra_aplicada"] == "1" and _par("capitalizo", 1, 1) in r["texto"],
              "capitalizo: remocao grande nao aplicada e texto mantido")
        r = u("daytradebrasil", 1)
        checa(r["regra_sem_conteudo"] == "1" and r["regra_aplicada"] == "0" and _par("daytradebrasil", 1, 2) in r["texto"],
              "daytradebrasil: sem conteudo fica a v1")
        r = u("daytradebrasil", 2)
        checa(r["regra_n_conteudo"] == "2" and _par("daytradebrasil", 2, 1) in r["texto"] and "Resumo curto" not in r["texto"]
              and "Bloco aninhado" in r["texto"], "dois conteudos: o de mais texto, com o aninhado dentro")
        checa("Por Fulano de Tal" not in u("daytradebrasil", 0)["texto"] and JUNK["daytradebrasil"] not in
              u("daytradebrasil", 0)["texto"], "daytradebrasil: autor e relacionados fora do recorte")
        # M4a: video
        checa(u("daytradebrasil", 0)["com_video"] == "1" and u("daytradebrasil", 3)["com_video"] == "0",
              "video: no conteudo conta; fora do conteudo nas 5 fontes nao conta")
        checa(u("alfa", 1)["com_video"] == "1" and u("alfa", 0)["com_video"] == "0", "video na pagina nas outras fontes")
        # M3a: titulo
        checa(u("alfa", 0)["titulo"] == "Manchete 0 de alfa sobre o fundo ALFA011" and u("alfa", 0)["titulo_origem"] == "h1",
              "titulo pelo H1 unico: " + u("alfa", 0)["titulo"])
        checa(u("alfa", 2)["titulo"] == u("alfa", 2)["titulo_v1"] and u("alfa", 2)["n_h1"] == "2", "dois H1: fica a v1")
        checa(u("orionresearch", 1)["titulo"] == u("orionresearch", 1)["titulo_v1"] and u("orionresearch", 1)["n_h1"] == "0",
              "sem H1: fica a v1")
        reps = [u("beta", k) for k in range(1, 7)]
        checa(all(r["titulo_h1_repetido"] == "1" and r["titulo"] == r["titulo_v1"] for r in reps),
              "H1 repetido (nome do site) nao vira titulo")
        checa(u("beta", 0)["titulo_origem"] == "h1", "H1 que nao se repete vira titulo")
        r = u("orionresearch", 0)
        checa(r["titulo"] == "Manchete 0 de orionresearch sobre o fundo ORIONRESEARCH011" and r["titulo_origem"] == "h1"
              and r["titulo_mudou"] == str(int(r["titulo_v1"] != r["titulo"])), "titulo do SEO trocado pelo H1: " + r["titulo_v1"])
        # M2a: molde
        checa(MOLDE_T not in u("alfa", 10)["texto"] and int(u("alfa", 10)["molde_linhas_removidas"]) == 1
              and MOLDE_T in pd.read_parquet(v1 / "cd07b_textos.parquet").set_index("url").loc[
                  "https://alfa.com.br/noticia-10/", "texto"], "linha de molde removida")
        checa(MOLDE_T not in u("alfa", 35)["texto"], "molde removido tambem fora da janela")
        checa(QUASE_T in u("alfa", 3)["texto"], "linha em 4 paginas (abaixo do limite) ficou")
        checa(FORA_T in u("alfa", 8)["texto"] and FORA_T in u("alfa", 35)["texto"],
              "linha em 3 paginas do corpus e 6 de fora ficou (o molde conta so o corpus)")
        r = u("beta", 8)
        checa(r["marca_trecho_repetido_v1"] == "1" and r["marca_trecho_repetido"] == "0" and LONGO_T not in r["texto"],
              f"marca F4a recalculada no texto v2 ({r['marca_trecho_repetido_v1']} -> {r['marca_trecho_repetido']})")
        checa(MOLDE_T not in u("investnews", 3)["texto"], "molde contado e removido nas 5 fontes")
        # 1.0.1 (R2a): linha de serie de um FII so fica; com dois FIIs ou sem codigo, e molde
        g = {i: x[url_gama[i]] for i in url_gama}
        checa(all(SERIE_T in g[i]["texto"] and g[i]["molde_linhas_protegidas"] == "1" for i in range(8)),
              "R2a: linha da serie do ABCD11 protegida: " + str([g[i]["molde_linhas_protegidas"] for i in range(8)]))
        checa(all(SERIE2_T not in g[i]["texto"] for i in (0, 1, 2, 3, 4, 12)), "R2a: linha com dois FIIs nao e protegida")
        checa(all(SERIE3_T not in g[i]["texto"] for i in (0, 1, 2, 3, 14)), "R2a: linha com pagina sem codigo nao e protegida")
        checa(all(SERIE4_T not in g[i]["texto"] for i in (0, 1, 2, 3, 8)), "R2a: linha em notas de dois FIIs nao e protegida")
        checa(all(MOLDE_T not in g[i]["texto"] for i in g) and all(g[i]["molde_linhas_protegidas"] == "0" for i in range(8, 15)),
              "R2a: molde do site (varios FIIs) sai")
        checa(fiis_da_pagina({"url": "https://x.com/abcd11-e-efgh12/", "titulo": "Nota do IJKL13"})
              == frozenset({"abcd11", "efgh12", "ijkl13"}) and fiis_da_pagina({"url": "https://x.com/alfa111/", "titulo":
                                                                               "fundo ALFA011 e covid19"}) == frozenset(),
              "R2a: codigos de FII no endereco e no titulo")
        pdf = x["https://alfa.com.br/arquivo.pdf"]
        checa(pdf["texto"] == "" and pdf["regra_site"] == "0" and pdf["nao_html"] == "1", "linha sem texto fica igual")
        # hashes e marcas
        r = u("alfa", 10)
        checa(r["sha256_extraido"] == sha256_bytes(r["texto"].encode("utf-8")) and r["sha256_extraido"] != r["sha256_extraido_v1"]
              and r["n_chars"] == str(len(r["texto"])), "hashes e tamanho do texto v2")
        checa(r["data_publicacao_utc"] == next(m for m in meta if m["url"] == r["url"])["data_publicacao_utc"], "datas da v1")
        # D2
        for nome in ("cd07b_textos_meta.csv", "cd07b_limpeza_por_fonte.csv", "cd07b_ve2.csv", "cd07b_limpeza_resumo.txt",
                     "cd07b_marcas_por_fonte.csv", MANIFESTO):
            b = (v2 / nome).read_bytes()
            checa(b"Paragrafo" not in b and b"Aviso legal" not in b and b"Manchete" not in b and b"Texto da serie" not in b,
                  f"texto vazou em {nome} (D2)")
        lm = (v2 / ARQ_MOLDE).read_text(encoding="utf-8-sig")
        checa("Aviso legal" in lm and "Linha repetida em poucas" not in lm, "lista das linhas de molde (so no WSL)")
        lp = list(csv.DictReader(io.StringIO((v2 / ARQ_PROTEGIDAS).read_text(encoding="utf-8-sig"))))
        checa(len(lp) == 1 and lp[0]["linha"] == SERIE_T and lp[0]["fii"] == "ABCD11" and lp[0]["paginas_com_a_linha"] == "8"
              and ARQ_PROTEGIDAS in man["texto_so_no_wsl"], f"lista das linhas protegidas (so no WSL): {lp}")
        checa("ve2c_linhas_protegidas_so_de_um_fii: 1 de 1 ok" in out and "ve2c_cobertura_onde_a_regra_ficou" in out
              and "ve2c_trava_ate_um_terco_por_fonte: 5 de 5 ok" in out, "V-E2c no resumo: " + out[-1200:])
        pf = {r["fonte"]: r for r in csv.DictReader(io.StringIO((v2 / "cd07b_limpeza_por_fonte.csv").read_text(encoding="utf-8-sig")))}
        checa(pf["gama"]["molde_protegidas_distintas"] == "1" and pf["gama"]["paginas_com_protegidas"] == "8"
              and pf["gama"]["molde_linhas_distintas"] == "4", f"resumo por fonte, protegidas: {pf['gama']}")
        checa(pf["alfa"]["molde_limite"] == "5" and pf["alfa"]["molde_linhas_distintas"] == "1"
              and pf["daytradebrasil"]["regra_sem_conteudo"] == "1" and pf["capitalizo"]["regra_remocao_grande"] == "1",
              f"resumo por fonte {pf['alfa']}")
        # 5) deterministico e sem sobrescrita
        rc, out = roda(write=True, saida=TEXTOS_V3 + "_b")
        df3 = pd.read_parquet(raiz / (TEXTOS_V3 + "_b") / "cd07b_textos.parquet")
        checa(rc == 0 and df3.equals(df2) and (raiz / (TEXTOS_V3 + "_b") / "cd07b_textos_meta.csv").read_bytes()
              == (v2 / "cd07b_textos_meta.csv").read_bytes(), "limpeza nao deterministica")
        rc, out = roda(write=True)
        checa(rc == 99 and "sem sobrescrita" in out, "sobrescreveu a v2")
        # 6) V-E2b: texto da v1 diferente da re-extracao -> nada publicado
        pq = pd.read_parquet(v1 / "cd07b_textos.parquet")
        orig_pq = (v1 / "cd07b_textos.parquet").read_bytes()
        orig_meta = (v1 / "cd07b_textos_meta.csv").read_bytes()
        pq.loc[pq["url"] == "https://investnews.com.br/noticia-2/", "texto"] += " alterado"
        mm = pd.read_csv(v1 / "cd07b_textos_meta.csv", dtype=str, keep_default_na=False, encoding="utf-8-sig")
        mm.loc[mm["url"] == "https://investnews.com.br/noticia-2/", "sha256_extraido"] = sha256_bytes(
            pq.loc[pq["url"] == "https://investnews.com.br/noticia-2/", "texto"].iloc[0].encode("utf-8"))
        pq.to_parquet(v1 / "cd07b_textos.parquet", index=False)
        (v1 / "cd07b_textos_meta.csv").write_bytes(csv_bytes(mm.to_dict("records"), list(mm.columns)))
        fecha_manifesto()
        rc, out = roda(write=True, saida=TEXTOS_V3 + "_c")
        checa(rc == 3 and f"ve2b_reextracao_sem_regra_igual_v1_texto: {n_regra - 1} de {n_regra} FALHOU" in out
              and not (raiz / (TEXTOS_V3 + "_c")).exists(), "V-E2b reprovada deveria impedir: " + out[-900:])
        rc, out = roda(saida=TEXTOS_V3 + "_c")
        checa(rc == 3 and "PARE" in out, "previa com V-E2 reprovada deveria parar")
        (v1 / "cd07b_textos.parquet").write_bytes(orig_pq)
        (v1 / "cd07b_textos_meta.csv").write_bytes(orig_meta)
        # 6b) V-E2a: texto v2 diferente de v1 menos molde (defeito simulado na remocao) -> nada publicado
        fecha_manifesto()
        orig_rm = globals()["remover_molde"]

        def rm_defeito(t: str, m: set) -> tuple[str, int, int]:
            novo, n_, c_ = orig_rm(t, m)
            return (novo + " defeito" if "noticia 11 de alfa" in t else novo), n_, c_
        globals()["remover_molde"] = rm_defeito
        try:
            rc, out = roda(write=True, saida=TEXTOS_V3 + "_f")
        finally:
            globals()["remover_molde"] = orig_rm
        checa(rc == 3 and "ve2a_sem_regra_texto_v2_igual_v1_menos_molde" in out and "FALHOU" in out
              and not (raiz / (TEXTOS_V3 + "_f")).exists(), "V-E2a reprovada deveria impedir: " + out[-700:])
        # 7) V-E2: original do WARC diferente (sha256 da v1 adulterado)
        mm = pd.read_csv(v1 / "cd07b_textos_meta.csv", dtype=str, keep_default_na=False, encoding="utf-8-sig")
        mm.loc[mm["url"] == "https://alfa.com.br/noticia-7/", "sha256_original"] = "0" * 64
        (v1 / "cd07b_textos_meta.csv").write_bytes(csv_bytes(mm.to_dict("records"), list(mm.columns)))
        fecha_manifesto()
        rc, out = roda(write=True, saida=TEXTOS_V3 + "_d")
        checa(rc == 3 and f"original_do_warc_igual_v1: {n_txt - 1} de {n_txt} FALHOU" in out, "original diferente aceito: " + out[-600:])
        (v1 / "cd07b_textos_meta.csv").write_bytes(orig_meta)
        fecha_manifesto()
        # 8) v1 alterada depois de publicada
        (v1 / "cd07b_textos_meta.csv").write_bytes(orig_meta + b"\r\n")
        rc, out = roda(saida=TEXTOS_V3 + "_e")
        checa(rc == 99 and "diferente do manifesto" in out, "v1 alterada aceita")
        (v1 / "cd07b_textos_meta.csv").write_bytes(orig_meta)
        # 9) coletor com outro sha256
        alt = raiz / "scripts" / "coletor_alterado.py"
        alt.write_bytes((raiz / "scripts" / "cd07b_coletar_portais.py").read_bytes() + b"\n# alterado\n")
        rc, out = roda(_sem_sha=False, coletor="scripts/coletor_alterado.py")
        checa(rc == 99 and "sha256 inesperado" in out, "coletor diferente aceito")
    print(f"CD07b-LIMPEZA-TESTE: APROVADO ({checks} verificacoes; projeto real nao foi tocado)")


# ----------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    ap.add_argument("--coletor", default=COLETOR_PADRAO)
    ap.add_argument("--textos", default=TEXTOS_V1)
    ap.add_argument("--saida", default=None, help=f"padrao {TEXTOS_V3}")
    ap.add_argument("--processos", type=int, default=0)
    ap.add_argument("--progresso", default=None, help="arquivo JSON de progresso (para a barra do roteiro)")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    a._sem_sha = False
    import warnings
    warnings.filterwarnings("ignore")
    if a.self_test:
        _self_test(Path(a.root).resolve(), a.coletor)
        return 0
    signal.signal(signal.SIGTERM, _sinal_para_interrupcao)     # Ctrl+C no roteiro: SIGTERM, sem publicar pela metade
    try:
        return executar(a)
    except KeyboardInterrupt:
        print("\nINTERROMPIDO a pedido: nada foi publicado (a publicacao so existe depois da renomeacao final).", flush=True)
        return 130


def _sinal_para_interrupcao(signum, frame) -> None:
    raise KeyboardInterrupt


if __name__ == "__main__":
    sys.exit(main())
