#!/usr/bin/env python3
"""CD07b, limpeza 1.0.2 (etapa L1 e L2): cd07b_textos_v3 -> cd07b_textos_v4.

Proposta: claude/proposta_cd07b_limpeza_102_v1.md, aprovada com "ok" em 01/12/2026, 8h44 (L1a, L2a e L3a).

L1a - linhas de propaganda e chamadas (todas as fontes). Uma linha da v3 sai quando:
  1. comeca como chamada para outra noticia ("leia tambem", "leia mais", "veja tambem", "noticias relacionadas"...),
     mesmo que seja unica;
  2. e um rotulo de publicidade (a linha inteira e "publicidade", "anuncio", "patrocinado"...; ou "continua depois da
     publicidade");
  3. casa com um dos padroes fixados antes no diagnostico da V-N6b (newsletter, chamada, conta em corretora ou cupom,
     material gratuito, redes sociais, comentarios) e se repete em 2 ou mais paginas do corpus da mesma fonte (chave da
     linha igual a do molde: normalizada, com 20 ou mais caracteres).
  Nunca saem: aviso legal (decisao do usuario, 01/12, 8h20) e cotacoes (conteudo nos resumos de mercado). Uma linha que
  casa com um deles fica, mesmo que case tambem com outro padrao.
  Trava por pagina: se a remocao tiraria mais de 50% dos caracteres ou deixaria menos de 200, a pagina fica como estava
  e ganha l1_trava = 1. V-E2d: se mais de 1/3 das paginas candidatas de uma fonte cair na trava, nada e publicado.
L2a - paginas de video do capitalizo e do daytradebrasil (com_video = 1) ganham escopo = video (subcorpus a parte, sem
  apagar nada); as outras, escopo = principal. O dataset de sentimento usa o escopo principal.

Campos que dependem do texto (como na 1.0.1, com as funcoes do coletor 1.2.0, conferido pelo sha256): n_chars,
n_paragrafos, sha256_extraido, sha256_normalizado, marca_curto e as marcas F4a (trecho repetido, marcada) sao
recalculados no texto v4; os valores da v3 ficam nas colunas *_v3.

A v3 nao muda. O texto das noticias (parquet e lista das linhas removidas) fica so no WSL (D2); as outras tabelas nao
tem texto. Sem --write, so previa.
Uso: python scripts/cd07b_limpar_v4.py [--root .] [--write] [--progresso arquivo.json] | --root . --self-test
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import signal
import sys
import tempfile
import time
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

VERSAO = "CD07b_limpeza_v1"
REVISAO = "1.0.2"
ETAPA = "L1a_L2a"
TEXTOS_V3 = "data/text_corpus/staging/cd07b_textos_v3"
TEXTOS_V4 = "data/text_corpus/staging/cd07b_textos_v4"
MANIFESTO = "cd07b_textos_manifesto.json"
ARQ_LINHAS = "cd07b_l1_linhas_removidas_COM_TEXTO.csv"     # D2: so no WSL
JANELAS_NO_CORPUS = ("dentro", "sem_data")
MOLDE_MIN_CHARS = 20
MIN_PAGINAS_REPETICAO = 2
LIMITE_REMOCAO = 0.5
MIN_CHARS_RESTO = 200
FRACAO_MAX_TRAVA = 1 / 3
FONTES_VIDEO = ("capitalizo", "daytradebrasil")
COLETOR_PADRAO = "scripts/cd07b_coletar_portais.py"
SHA_COLETOR = "b11ae1a58a62dfe9141eb45a18db6bd57fb29fa8830a976c461b25e7488a3522"   # coletor 1.2.0
DERIVADOS = ("n_paragrafos", "marca_curto", "n_trechos_repetidos", "marca_trecho_repetido", "marcada", "sha256_extraido",
             "sha256_normalizado")   # recalculados no texto v4; a v3 fica em <campo>_v3 (n_chars_v3 ja existia)
SHA_PADROES = "1711cbd71347965c856a2f6673c6490343d305cc88594458bd074f0e14bb4708"   # PADROES do diagnostico da V-N6b

# Padroes fixados antes no diagnostico da V-N6b (cd07b_diag_vn6b.py; copia literal, conferida pelo sha256 acima).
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
TIPOS_COND3 = ("NEWSLETTER", "LEIA_TAMBEM", "CONTA_CORRETORA", "MATERIAL_GRATUITO", "REDES_SOCIAIS", "COMENTARIOS")
PROTEGIDOS = ("AVISO_LEGAL", "COTACOES")
CHAMADA = re.compile(r"^(leia (tambem|mais|a seguir)|veja (tambem|mais|a seguir)"
                     r"|(noticias?|materias?|posts?|artigos?|conteudos?) relacionad[oa]s?|mais lid[ao]s"
                     r"|recomendad[oa]s? para voce|voce (tambem )?pode gostar)\b")
ROTULO = re.compile(r"^(publicidade|anuncio|patrocinado|conteudo patrocinado|publieditorial|advertisement)$"
                    r"|\bcontinua (depois|apos) (da|a) publicidade\b")
RX = {k: re.compile(v) for k, v in PADROES.items()}
CAMPOS_NOVOS = ["n_chars_v3", "l1_linhas_cond1", "l1_linhas_cond2", "l1_linhas_cond3", "l1_chars_removidos", "l1_trava",
                "l1_candidata", "escopo"] + [f"{k}_v3" for k in DERIVADOS]
CAMPOS_POR_FONTE = ["fonte", "paginas", "paginas_corpus", "escopo_video", "paginas_candidatas", "paginas_com_remocao",
                    "paginas_trava", "fracao_trava", "linhas_cond1", "linhas_cond2", "linhas_cond3", "chars_v3",
                    "chars_removidos", "pct_chars_removidos"]
CAMPOS_LINHAS = ["fonte", "url", "condicao", "tipos", "chave", "paginas_da_chave", "trava", "linha"]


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


def flag(v) -> bool:
    return str(v).strip() not in ("", "0", "0.0", "False", "false", "nan", "None")


def no_corpus(x: dict) -> bool:
    return x["janela"] in JANELAS_NO_CORPUS and not flag(x["nao_html"]) and not str(x["erro_extracao"]).strip()


def norm_pad(s: str) -> str:
    """Normalizacao dos padroes (a do diagnostico): minusculas, sem acento, pontuacao vira espaco."""
    s = unicodedata.normalize("NFKD", (s or "").lower()).encode("ascii", "ignore").decode("ascii")
    return " ".join(re.sub(r"[\W_]+", " ", s).split())


def norm2(s: str) -> str:
    """Normalizacao das linhas de molde (a da limpeza 1.0.1): minusculas, sem pontuacao, espacos unicos."""
    return " ".join(re.sub(r"[\W_]+", " ", (s or "").lower()).split())


def chave_linha(linha: str) -> str:
    """A chave do molde da limpeza 1.0.1; vazia se a linha normalizada tem menos de 20 caracteres."""
    n = norm2(linha)
    return hashlib.sha1(n.encode("utf-8")).hexdigest()[:16] if len(n) >= MOLDE_MIN_CHARS else ""


def sha_padroes() -> str:
    return sha256_bytes(json.dumps(PADROES, sort_keys=True).encode("utf-8"))


def classificar(linha: str) -> tuple[int, list[str]]:
    """(condicao, tipos): 1 chamada; 2 rotulo de publicidade; 3 candidata (precisa de repeticao); 0 fica."""
    n = norm_pad(linha)
    if not n:
        return 0, []
    tipos = [k for k, r in RX.items() if r.search(n)]
    if any(t in PROTEGIDOS for t in tipos):
        return 0, tipos
    if CHAMADA.search(n):
        return 1, tipos
    if ROTULO.search(n):
        return 2, tipos
    if any(t in TIPOS_COND3 for t in tipos):
        return 3, tipos
    return 0, tipos


def publicar(raiz: Path, destino_rel: str, arquivos: dict[str, bytes], manifesto: dict) -> Path:
    destino = (raiz / destino_rel).resolve()
    if not str(destino).startswith(str(raiz.resolve()) + os.sep):
        raise SystemExit("Destino fora da raiz do projeto")
    if destino.exists():
        raise SystemExit(f"Saida existente, sem sobrescrita: {destino}. Nada foi gravado.")
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=".limpeza_v4_tmp_", dir=destino.parent))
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

    def __call__(self, feitos: int, total: int, etapa: str, terminado: bool = False) -> None:
        if not self.p:
            return
        agora = time.time()
        if not (terminado or feitos >= total) and agora - self.ult < 1.0:
            return
        self.ult = agora
        dec = agora - self.t0
        eta = round(dec / feitos * (total - feitos)) if feitos and feitos < total else None
        d = {"feitos": feitos, "total": total, "etapa": etapa, "decorrido_s": round(dec, 1), "eta_s": eta,
             "atualizado_utc": agora_utc(), "terminado": terminado}
        tmp = self.p.with_suffix(".tmp")
        tmp.write_text(json.dumps(d), encoding="utf-8")
        os.replace(tmp, self.p)


def carregar_coletor(caminho: Path, sha_esperado: str | None):
    """O coletor 1.2.0 instalado, usado como biblioteca (normalizacao do sha256 e marcas F4a), conferido pelo sha256."""
    if not caminho.exists():
        raise SystemExit(f"Coletor nao encontrado: {caminho}. Nada foi gravado.")
    sha = sha256_arquivo(caminho)
    if sha_esperado and sha != sha_esperado:
        raise SystemExit(f"Coletor com sha256 inesperado ({sha[:12]}...); esperado o 1.2.0 ({sha_esperado[:12]}...). "
                         "Nada foi gravado.")
    spec = importlib.util.spec_from_file_location("cd07b_coletor_limpeza_v4", caminho)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, sha


def com_texto(x: dict) -> bool:
    return not flag(x.get("nao_html")) and not str(x.get("erro_extracao") or "").strip()


def recalcular(v4: list[dict], col) -> dict[str, int]:
    """Como a 1.0.1: tamanhos, sha256 e marcas no texto novo (funcoes do coletor), so nas paginas com texto. Os valores
    da v3 ficam em <campo>_v3. Devolve, por fonte, os trechos repetidos achados pela F4a no texto v4."""
    trabalho = []
    for x in v4:
        for k in DERIVADOS:
            x[f"{k}_v3"] = x.get(k, "")
        if not com_texto(x):
            continue
        t = str(x["texto"] or "")
        par = [p for p in t.split("\n") if p.strip()]
        x.update(n_chars=str(len(t)), n_paragrafos=str(len(par)), sha256_extraido=sha256_bytes(t.encode("utf-8")),
                 sha256_normalizado=sha256_bytes(col.texto_normalizado(str(x.get("titulo") or ""), t).encode("utf-8")),
                 marca_curto=str(int(len(t) < col.LIMITE_CURTO)))
        trabalho.append({"url": x["url"], "fonte": x["fonte"], "texto": t, "nao_html": 0, "erro_extracao": "",
                         "marca_curto": int(x["marca_curto"]), "marca_sem_titulo": int(flag(x.get("marca_sem_titulo"))),
                         "marca_sem_data": int(flag(x.get("marca_sem_data")))})
    achados = col.marcar_trechos(trabalho)
    por_url = {t["url"]: t for t in trabalho}
    for x in v4:
        t = por_url.get(x["url"])
        if t:
            x.update(n_trechos_repetidos=str(t["n_trechos_repetidos"]), marca_trecho_repetido=str(t["marca_trecho_repetido"]),
                     marcada=str(t["marcada"]))
    return achados


# ----------------------------------------------------------------- leitura da v3

def ler_v3(pasta: Path) -> tuple[pd.DataFrame, dict, str]:
    man_p = pasta / MANIFESTO
    if not man_p.exists():
        raise SystemExit(f"Manifesto ausente: {man_p}. Nada foi gravado.")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    if (man.get("versao") != VERSAO or str(man.get("revisao_script")) != "1.0.1" or str(man.get("ve2_aprovada")) != "1"
            or not man.get("regras_site")):
        raise SystemExit("A publicacao lida nao e a limpeza 1.0.1 com a V-E2 aprovada (cd07b_textos_v3). Nada foi gravado.")
    for nome in ("cd07b_textos_meta.csv", "cd07b_textos.parquet"):
        p = pasta / nome
        if not p.exists() or sha256_arquivo(p) != man.get("outputs_sha256", {}).get(nome):
            raise SystemExit(f"{nome} ausente ou diferente do manifesto da v3. Nada foi gravado.")
    df = pd.read_parquet(pasta / "cd07b_textos.parquet")
    for c in ("url", "fonte", "janela", "nao_html", "erro_extracao", "com_video", "texto"):
        if c not in df.columns:
            raise SystemExit(f"Coluna {c} ausente na v3. Nada foi gravado.")
    if df["url"].duplicated().any():
        raise SystemExit("URL repetida na v3. Nada foi gravado.")
    return df, man, sha256_arquivo(man_p)


# ----------------------------------------------------------------- L1 e L2

def linhas_de(texto: str) -> list[str]:
    return str(texto or "").split("\n")


def contar_repeticao(registros: list[dict], prog, total: int) -> dict[tuple[str, str], int]:
    """Paginas do corpus, por fonte, em que aparece cada chave de linha candidata da condicao 3."""
    vistas: dict[tuple[str, str], set] = defaultdict(set)
    for i, x in enumerate(registros, 1):
        if no_corpus(x):
            for l in linhas_de(x["texto"]):
                if l.strip() and classificar(l)[0] == 3:
                    ch = chave_linha(l)
                    if ch:
                        vistas[(x["fonte"], ch)].add(x["url"])
        prog(i, total, "contando a repeticao")
    return {k: len(v) for k, v in vistas.items()}


def limpar_pagina(x: dict, rep: dict[tuple[str, str], int]) -> tuple[str, dict, list[dict]]:
    """Texto v4, contagens e linhas removidas (ou que seriam removidas, se a trava agir)."""
    ls = linhas_de(x["texto"])
    total = sum(len(l.strip()) for l in ls)
    sai, info = [], {"l1_linhas_cond1": 0, "l1_linhas_cond2": 0, "l1_linhas_cond3": 0}
    for i, l in enumerate(ls):
        if not l.strip():
            continue
        cond, tipos = classificar(l)
        if cond == 3:
            ch = chave_linha(l)
            npag = rep.get((x["fonte"], ch), 0) if ch else 0
            if npag < MIN_PAGINAS_REPETICAO:
                continue
        elif cond in (1, 2):
            ch, npag = chave_linha(l), ""
        else:
            continue
        sai.append({"i": i, "condicao": cond, "tipos": ";".join(tipos), "chave": ch, "paginas_da_chave": npag,
                    "linha": l, "chars": len(l.strip())})
    removidos = sum(s["chars"] for s in sai)
    trava = int(bool(sai) and (removidos > LIMITE_REMOCAO * total or total - removidos < MIN_CHARS_RESTO))
    novo = x["texto"] if (trava or not sai) else "\n".join(l for i, l in enumerate(ls) if i not in {s["i"] for s in sai})
    for s in sai:
        info[f"l1_linhas_cond{s['condicao']}"] += 0 if trava else 1
    info.update({"n_chars_v3": len(str(x["texto"] or "")), "l1_chars_removidos": 0 if trava else removidos,
                 "l1_trava": trava, "l1_candidata": int(bool(sai)),
                 "escopo": "video" if (x["fonte"] in FONTES_VIDEO and flag(x["com_video"])) else "principal"})
    linhas = [{"fonte": x["fonte"], "url": x["url"], "condicao": s["condicao"], "tipos": s["tipos"], "chave": s["chave"],
               "paginas_da_chave": s["paginas_da_chave"], "trava": trava, "linha": s["linha"]} for s in sai]
    return novo, info, linhas


def conferir_ve2d(v3: list[dict], v4: list[dict], removidas: list[dict], por_fonte: list[dict]) -> list[dict]:
    itens = []

    def item(nome, ok, detalhe=""):
        itens.append({"verificacao": nome, "aprovada": int(bool(ok)), "detalhe": detalhe})

    item("mesmas_paginas", [x["url"] for x in v3] == [x["url"] for x in v4], f"{len(v3)} v3; {len(v4)} v4")
    sai_por_url = defaultdict(list)
    for r in removidas:
        if not r["trava"]:
            sai_por_url[r["url"]].append(r["linha"])
    ruins = 0
    for a, b in zip(v3, v4):
        if b["texto"] == a["texto"]:
            if sai_por_url.get(a["url"]):
                ruins += 1
            continue
        restam = list(linhas_de(a["texto"]))
        for l in sai_por_url.get(a["url"], []):
            if l in restam:
                restam.remove(l)
            else:
                ruins += 1
        if "\n".join(restam) != b["texto"]:
            ruins += 1
    item("texto_v4_e_v3_menos_as_linhas_removidas", ruins == 0, f"{ruins} paginas com diferenca")
    prot = sum(1 for r in removidas if not r["trava"] and any(t in r["tipos"].split(";") for t in PROTEGIDOS))
    item("aviso_legal_e_cotacoes_ficam", prot == 0, f"{prot} linhas protegidas removidas")
    c3 = sum(1 for r in removidas if r["condicao"] == 3 and (not r["chave"] or int(r["paginas_da_chave"] or 0) < MIN_PAGINAS_REPETICAO))
    item("condicao3_so_com_repeticao", c3 == 0, f"{c3} linhas sem repeticao")
    acima = [f"{r['fonte']} ({r['paginas_trava']} de {r['paginas_candidatas']})" for r in por_fonte
             if r["paginas_candidatas"] and r["paginas_trava"] > FRACAO_MAX_TRAVA * r["paginas_candidatas"]]
    item("trava_ate_um_terco_por_fonte", not acima, "; ".join(acima) or "nenhuma fonte acima de 1/3")
    errados = sum(1 for x in v4 if com_texto(x) and (x["sha256_extraido"] != sha256_bytes(str(x["texto"] or "").encode("utf-8"))
                                                     or x["n_chars"] != str(len(str(x["texto"] or "")))))
    iguais_v3 = sum(1 for a, b in zip(v3, v4) if com_texto(b) and b["texto"] == a["texto"]
                    and (b["sha256_extraido"] != str(a.get("sha256_extraido", ""))
                         or b["sha256_normalizado"] != str(a.get("sha256_normalizado", ""))))
    item("sha256_e_tamanho_do_texto_v4", errados == 0 and iguais_v3 == 0,
         f"{errados} paginas com sha256 ou tamanho errado; {iguais_v3} paginas sem remocao com sha256 diferente do da v3")
    return itens


def resumo_por_fonte(v4: list[dict]) -> list[dict]:
    out = []
    for f in sorted({x["fonte"] for x in v4}):
        rs = [x for x in v4 if x["fonte"] == f]
        corp = [x for x in rs if no_corpus(x)]
        cand = sum(x["l1_candidata"] for x in rs)
        trav = sum(x["l1_trava"] for x in rs)
        chv3 = sum(x["n_chars_v3"] for x in rs)
        rem = sum(x["l1_chars_removidos"] for x in rs)
        out.append({"fonte": f, "paginas": len(rs), "paginas_corpus": len(corp),
                    "escopo_video": sum(x["escopo"] == "video" for x in corp), "paginas_candidatas": cand,
                    "paginas_com_remocao": sum(x["l1_chars_removidos"] > 0 for x in rs), "paginas_trava": trav,
                    "fracao_trava": round(trav / cand, 4) if cand else 0.0,
                    "linhas_cond1": sum(x["l1_linhas_cond1"] for x in rs),
                    "linhas_cond2": sum(x["l1_linhas_cond2"] for x in rs),
                    "linhas_cond3": sum(x["l1_linhas_cond3"] for x in rs), "chars_v3": chv3, "chars_removidos": rem,
                    "pct_chars_removidos": round(100 * rem / chv3, 2) if chv3 else 0.0})
    return out


def texto_resumo(por_fonte: list[dict], ve2d: list[dict], segundos: float, n: int, f4a: str = "") -> str:
    ok = all(v["aprovada"] for v in ve2d)
    tot = {k: sum(r[k] for r in por_fonte) for k in ("paginas", "paginas_corpus", "escopo_video", "paginas_candidatas",
                                                      "paginas_com_remocao", "paginas_trava", "linhas_cond1",
                                                      "linhas_cond2", "linhas_cond3", "chars_v3", "chars_removidos")}
    out = [f"{VERSAO} {REVISAO} ({ETAPA}) - {agora_utc()} - {n} paginas em {segundos:.0f} s",
           f"paginas: {tot['paginas']}; no corpus: {tot['paginas_corpus']}; escopo video (L2a): {tot['escopo_video']}",
           f"L1a: paginas com linhas candidatas {tot['paginas_candidatas']}; com remocao {tot['paginas_com_remocao']}; "
           f"na trava {tot['paginas_trava']}",
           f"linhas removidas: chamada {tot['linhas_cond1']}; rotulo de publicidade {tot['linhas_cond2']}; "
           f"padrao e repeticao {tot['linhas_cond3']}; caracteres {tot['chars_removidos']} de {tot['chars_v3']} "
           f"({100 * tot['chars_removidos'] / max(tot['chars_v3'], 1):.2f}%)", f4a, "", "Por fonte:"]
    for r in por_fonte:
        out.append(f"  {r['fonte']}: corpus {r['paginas_corpus']}; video {r['escopo_video']}; com remocao "
                   f"{r['paginas_com_remocao']}; trava {r['paginas_trava']} de {r['paginas_candidatas']}; linhas "
                   f"{r['linhas_cond1']}/{r['linhas_cond2']}/{r['linhas_cond3']}; {r['pct_chars_removidos']}% dos caracteres")
    out += ["", "V-E2d:"] + [f"  {v['verificacao']}: {'ok' if v['aprovada'] else 'FALHOU'} ({v['detalhe']})" for v in ve2d]
    out.append(f"V-E2d: {'APROVADA' if ok else 'REPROVADA'}")
    return "\n".join(out) + "\n"


# ----------------------------------------------------------------- execucao

def executar(a: argparse.Namespace) -> int:
    t0 = time.time()
    raiz = Path(a.root).resolve()
    prog = Progresso(a.progresso)
    if sha_padroes() != SHA_PADROES:
        raise SystemExit("Os padroes nao sao os fixados no diagnostico da V-N6b (sha256 diferente). Nada foi gravado.")
    pasta = raiz / a.textos
    df, man3, sha_man3 = ler_v3(pasta)
    col, sha_col = carregar_coletor(raiz / a.coletor, None if getattr(a, "_sem_sha", False) else SHA_COLETOR)
    registros = df.to_dict("records")
    n = len(registros)
    total = 2 * n
    prog(0, total, "lendo a v3")
    rep = contar_repeticao(registros, prog, total)
    v4, removidas = [], []
    for i, x in enumerate(registros, 1):
        novo, info, ls = limpar_pagina(x, rep)
        y = dict(x)
        y["texto"] = novo
        y.update(info)
        v4.append(y)
        removidas += ls
        prog(n + i, total, "limpando")
    prog(total, total, "recalculando sha256 e marcas F4a")
    achados = recalcular(v4, col)
    m3 = sum(flag(x.get("marca_trecho_repetido_v3")) for x in v4)
    m4 = sum(flag(x.get("marca_trecho_repetido")) for x in v4)
    novos = sum(1 for x in v4 if x["sha256_extraido"] != x["sha256_extraido_v3"])
    f4a = (f"campos do texto recalculados: {novos} paginas com sha256 novo; marca F4a (trecho repetido) em {m3} paginas "
           f"na v3 e {m4} na v4")
    por_fonte = resumo_por_fonte(v4)
    ve2d = conferir_ve2d(registros, v4, removidas, por_fonte)
    aprovada = all(v["aprovada"] for v in ve2d)
    texto = texto_resumo(por_fonte, ve2d, time.time() - t0, n, f4a)
    prog(total, total, "concluido", terminado=True)
    print(("PREVIA (nada foi gravado)\n" if not a.write else "") + texto, flush=True)
    if not aprovada:
        print("A V-E2d nao foi aprovada. Nada foi gravado.", flush=True)
        return 3
    if not a.write:
        print("Para gravar: python scripts/cd07b_limpar_v4.py --write")
        return 0
    cols = list(df.columns) + [c for c in CAMPOS_NOVOS if c not in df.columns]
    out = pd.DataFrame(v4)[cols]
    for c in CAMPOS_NOVOS + ["n_chars"]:          # como na v3: todas as colunas de metadados como texto
        out[c] = out[c].astype(str)
    buf = io.BytesIO()
    out.to_parquet(buf, index=False)
    meta_cols = [c for c in cols if c not in ("titulo", "texto", "titulo_v1")]
    arquivos = {"cd07b_textos.parquet": buf.getvalue(),
                "cd07b_textos_meta.csv": csv_bytes(out[meta_cols].to_dict("records"), meta_cols),
                "cd07b_l1_por_fonte.csv": csv_bytes(por_fonte, CAMPOS_POR_FONTE),
                "cd07b_ve2d.csv": csv_bytes(ve2d, ["verificacao", "aprovada", "detalhe"]),
                ARQ_LINHAS: csv_bytes(removidas, CAMPOS_LINHAS),
                "cd07b_limpeza_resumo.txt": texto.encode("utf-8")}
    manifesto = {"versao": VERSAO, "revisao_script": REVISAO, "etapa": ETAPA, "criado_em_utc": agora_utc(),
                 "script_sha256": sha256_arquivo(Path(__file__).resolve()),
                 "proposta": "claude/proposta_cd07b_limpeza_102_v1.md; ok em 01/12/2026, 8h44 (L1a, L2a, L3a)",
                 "entrada": {"pasta": a.textos, "manifesto_sha256": sha_man3,
                             "parquet_sha256": sha256_arquivo(pasta / "cd07b_textos.parquet"),
                             "meta_sha256": sha256_arquivo(pasta / "cd07b_textos_meta.csv")},
                 "padroes_sha256": SHA_PADROES, "tipos_condicao3": list(TIPOS_COND3), "protegidos": list(PROTEGIDOS),
                 "chamada": CHAMADA.pattern, "rotulo": ROTULO.pattern, "min_paginas_repeticao": MIN_PAGINAS_REPETICAO,
                 "trava": {"limite_remocao": LIMITE_REMOCAO, "min_chars_resto": MIN_CHARS_RESTO,
                           "fracao_max_por_fonte": FRACAO_MAX_TRAVA},
                 "fontes_video": list(FONTES_VIDEO), "janelas_no_corpus": list(JANELAS_NO_CORPUS),
                 "coletor_sha256": sha_col, "campos_recalculados": ["n_chars"] + list(DERIVADOS),
                 "trechos_repetidos_por_fonte_v4": achados,
                 "regras_site": man3.get("regras_site"), "ve2_aprovada": man3.get("ve2_aprovada"),
                 "ve2d": ve2d, "ve2d_aprovada": int(aprovada), "paginas": n,
                 "texto_so_no_wsl": ["cd07b_textos.parquet", ARQ_LINHAS]}
    pub = publicar(raiz, a.saida or TEXTOS_V4, arquivos, manifesto)
    print(f"Publicado em {pub.relative_to(raiz)}", flush=True)
    return 0


def _self_test(raiz_real: Path, coletor_rel: str) -> None:
    import contextlib
    checks = 0
    col, _ = carregar_coletor(raiz_real / coletor_rel, SHA_COLETOR)

    def checa(cond: bool, msg: str) -> None:
        nonlocal checks
        if not cond:
            raise AssertionError(msg)
        checks += 1

    # 1) padroes e classificacao
    checa(sha_padroes() == SHA_PADROES, "padroes diferentes dos do diagnostico")
    casos = {"Leia também: Fundo XPTO11 anuncia dividendos": 1, "VEJA MAIS: o que muda no IFIX": 1,
             "Notícias relacionadas": 1, "Publicidade": 2, "Continua depois da publicidade": 2,
             "Inscreva-se na nossa newsletter e receba as análises": 3, "Saiba mais sobre o fundo no relatório": 3,
             "Abra sua conta na corretora parceira": 3, "Este conteúdo não constitui recomendação de investimento": 0,
             "Este conteúdo não constitui recomendação de investimento. Siga-nos no Instagram": 0,
             "IFIX 3.250,12 +0,5%": 0, "O fundo pagou R$ 0,80 por cota em novembro aos cotistas": 0,
             "A publicidade do fundo foi aprovada pela assembleia": 0, "": 0}
    for t, c in casos.items():
        checa(classificar(t)[0] == c, f"classificar({t!r}) = {classificar(t)} e nao {c}")

    par = lambda f, i, k: (f"Paragrafo {k} da noticia {i} de {f}: o fundo imobiliario informou aos cotistas que a vacancia "
                           f"caiu e que os contratos {i}-{k} foram renegociados com prazo maior e reajuste anual.")
    NEWS = "Inscreva-se na nossa newsletter e receba as análises do dia"
    AVISO = "Este conteúdo não constitui recomendação de investimento"
    MISTA = "Este conteúdo não constitui recomendação de investimento. Siga-nos no Instagram"
    TELE = "Siga o nosso canal no Telegram para receber alertas"
    NEWS_LONGA = ("Inscreva-se na nossa newsletter e receba todas as manhas, de graca, a selecao das noticias mais "
                  "importantes sobre fundos imobiliarios, dividendos, emissoes, vacancia e o desempenho do IFIX, com a "
                  "analise da nossa equipe e os links para os relatorios gerenciais completos.")
    COMUM_LONGA = ("Os fundos imobiliarios sao veiculos de investimento coletivo regulados pela CVM que aplicam recursos em "
                   "imoveis ou titulos ligados ao setor, distribuindo aos cotistas a maior parte do resultado apurado no "
                   "semestre, em geral com pagamentos mensais de rendimentos.")

    def pagina(f, i, extras_ini=(), extras_fim=(), n_par=3, janela="dentro", video="0"):
        ls = list(extras_ini) + [par(f, i, k) for k in range(1, n_par + 1)] + list(extras_fim)
        t = "\n".join(ls)
        f4a = "1" if f in ("gama", "delta") else "0"
        return {"url": f"https://{f}.com.br/n-{i}/", "fonte": f, "janela": janela, "nao_html": "0", "erro_extracao": "",
                "com_video": video, "n_chars": str(len(t)), "n_paragrafos": str(len(ls)), "titulo": f"T{i}", "texto": t,
                "titulo_v1": f"T{i}", "marca_curto": str(int(len(t) < col.LIMITE_CURTO)), "marca_sem_titulo": "0",
                "marca_sem_data": "0", "n_trechos_repetidos": f4a, "marca_trecho_repetido": f4a, "marcada": f4a,
                "sha256_extraido": sha256_bytes(t.encode("utf-8")),
                "sha256_normalizado": sha256_bytes(col.texto_normalizado(f"T{i}", t).encode("utf-8"))}

    def cenario_principal():
        return [pagina("alfa", 0, ["Publicidade"], ["Leia também: Fundo XPTO11 anuncia dividendos", NEWS, AVISO]),
                pagina("alfa", 1, [], [NEWS, "Saiba mais sobre o fundo no relatório"]),
                pagina("alfa", 2, ["IFIX 3.250,12 +0,5%"], [NEWS, AVISO]),
                pagina("alfa", 3, [], ["Abra sua conta na corretora parceira e ganhe um cupom", AVISO]),
                pagina("alfa", 4, [], ["Leia também: outra noticia do mercado"], n_par=1),
                pagina("alfa", 5, [], [MISTA]),
                pagina("alfa", 6, [], [MISTA, TELE]),
                pagina("alfa", 7, [], [NEWS, TELE], janela="depois"),
                pagina("capitalizo", 0, video="1"), pagina("capitalizo", 1, video="1"), pagina("capitalizo", 2),
                pagina("daytradebrasil", 0, video="1"),
                pagina("infomoney", 0, ["Publicidade"], video="1"), pagina("infomoney", 1, ["Publicidade"], video="1")] \
            + [pagina("gama", i, [], [NEWS_LONGA]) for i in range(4)] + [pagina("delta", i, [], [COMUM_LONGA]) for i in range(4)] \
            + [pagina("epsilon", 0, [], [f"Leia também: chamada {k} para outra noticia longa sobre fundos imobiliarios, "
                                         f"dividendos, vacancia, emissoes e o desempenho do indice no mes" for k in range(3)],
                      n_par=2)] \
            + [pagina("epsilon", i, [], ["Leia também: outra noticia do mercado"]) for i in range(1, 4)]

    def monta(raiz: Path, regs: list[dict], **mod_man) -> Path:
        pasta = raiz / TEXTOS_V3
        pasta.mkdir(parents=True)
        (raiz / "scripts").mkdir(parents=True, exist_ok=True)
        shutil.copy2(raiz_real / coletor_rel, raiz / COLETOR_PADRAO)
        df = pd.DataFrame(regs)
        df.to_parquet(pasta / "cd07b_textos.parquet", index=False)
        meta_cols = [c for c in df.columns if c not in ("titulo", "texto", "titulo_v1")]
        (pasta / "cd07b_textos_meta.csv").write_bytes(csv_bytes(df[meta_cols].to_dict("records"), meta_cols))
        man = {"versao": VERSAO, "revisao_script": "1.0.1", "ve2_aprovada": 1, "regras_site": {"capitalizo": {}},
               "outputs_sha256": {p.name: sha256_arquivo(p) for p in pasta.iterdir()}}
        man.update(mod_man)
        (pasta / MANIFESTO).write_bytes(json_bytes(man))
        return pasta

    def roda(raiz: Path, **kw) -> tuple[int, str]:
        base = dict(root=str(raiz), textos=TEXTOS_V3, saida=None, progresso=None, write=False, coletor=COLETOR_PADRAO)
        base.update(kw)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try:
                rc = executar(argparse.Namespace(**base))
            except SystemExit as e:
                print(str(e))
                rc = 99
        return rc, buf.getvalue()

    with tempfile.TemporaryDirectory() as td:
        raiz = Path(td) / "proj"
        regs = cenario_principal()
        pasta3 = monta(raiz, regs)
        antes = {p.name: sha256_arquivo(p) for p in pasta3.iterdir()}
        # 2) previa
        prog = Path(td) / "prog.json"
        rc, out = roda(raiz, progresso=str(prog))
        checa(rc == 0 and "PREVIA" in out and "V-E2d: APROVADA" in out and not (raiz / TEXTOS_V4).exists(),
              "previa: " + out[-600:])
        d = json.loads(prog.read_text(encoding="utf-8"))
        checa(d["terminado"] and d["feitos"] == d["total"] == 2 * len(regs), f"progresso {d}")
        # 3) gravar
        rc, out = roda(raiz, write=True)
        p4 = raiz / TEXTOS_V4
        checa(rc == 0 and (p4 / MANIFESTO).exists(), "gravar: " + out[-600:])
        v4 = {r["url"]: r for r in pd.read_parquet(p4 / "cd07b_textos.parquet").to_dict("records")}
        u = lambda f, i: f"https://{f}.com.br/n-{i}/"
        t0 = v4[u("alfa", 0)]["texto"]
        checa("Publicidade" not in t0 and "Leia também" not in t0 and NEWS not in t0 and AVISO in t0
              and t0.count("Paragrafo") == 3, "alfa 0: chamada, rotulo e newsletter repetida saem; aviso fica")
        checa(v4[u("alfa", 0)]["l1_linhas_cond1"] == "1" and v4[u("alfa", 0)]["l1_linhas_cond2"] == "1"
              and v4[u("alfa", 0)]["l1_linhas_cond3"] == "1", "alfa 0: contagem por condicao")
        checa(NEWS not in v4[u("alfa", 1)]["texto"] and "Saiba mais" in v4[u("alfa", 1)]["texto"],
              "alfa 1: 'saiba mais' unico fica")
        checa("IFIX 3.250,12" in v4[u("alfa", 2)]["texto"] and NEWS not in v4[u("alfa", 2)]["texto"], "alfa 2: cotacao fica")
        checa(v4[u("alfa", 3)]["texto"] == regs[3]["texto"] and v4[u("alfa", 3)]["l1_candidata"] == "0",
              "alfa 3: anuncio unico fica (condicao 3 pede repeticao)")
        checa(v4[u("alfa", 4)]["texto"] == regs[4]["texto"] and v4[u("alfa", 4)]["l1_trava"] == "1"
              and v4[u("alfa", 4)]["l1_chars_removidos"] == "0" and v4[u("alfa", 4)]["l1_linhas_cond1"] == "0",
              "alfa 4: trava (sobraria menos de 200 caracteres)")
        checa(MISTA in v4[u("alfa", 5)]["texto"] and MISTA in v4[u("alfa", 6)]["texto"] and TELE in v4[u("alfa", 6)]["texto"],
              "linha com aviso fica mesmo com redes; Telegram so em 1 pagina do corpus fica")
        checa(NEWS not in v4[u("alfa", 7)]["texto"] and TELE in v4[u("alfa", 7)]["texto"],
              "pagina fora do corpus: limpa com a repeticao contada so no corpus")
        checa([v4[u("capitalizo", i)]["escopo"] for i in range(3)] == ["video", "video", "principal"]
              and v4[u("daytradebrasil", 0)]["escopo"] == "video"
              and {v4[u("infomoney", i)]["escopo"] for i in range(2)} == {"principal"}, "escopo video so nas 2 fontes")
        checa(all("Publicidade" not in v4[u("infomoney", i)]["texto"] for i in range(2)), "rotulo do infomoney sai")
        checa(v4[u("alfa", 0)]["n_chars"] == str(len(t0)) and v4[u("alfa", 0)]["n_chars_v3"] == str(len(regs[0]["texto"])),
              "n_chars atualizado e n_chars_v3 guardado")
        a0 = v4[u("alfa", 0)]
        checa(a0["sha256_extraido"] == sha256_bytes(t0.encode("utf-8")) and a0["sha256_extraido_v3"] == regs[0]["sha256_extraido"]
              and a0["sha256_normalizado"] == sha256_bytes(col.texto_normalizado("T0", t0).encode("utf-8"))
              and a0["sha256_normalizado_v3"] == regs[0]["sha256_normalizado"] and a0["n_paragrafos"] == "4"
              and a0["n_paragrafos_v3"] == regs[0]["n_paragrafos"], "sha256 e paragrafos recalculados; os da v3 guardados")
        a3 = v4[u("alfa", 3)]
        checa(a3["sha256_extraido"] == a3["sha256_extraido_v3"] and a3["sha256_normalizado"] == a3["sha256_normalizado_v3"],
              "pagina sem remocao: sha256 iguais aos da v3")
        checa(all(v4[u("gama", i)]["marca_trecho_repetido"] == "0" and v4[u("gama", i)]["marca_trecho_repetido_v3"] == "1"
                  and v4[u("gama", i)]["marcada"] == "0" and NEWS_LONGA not in v4[u("gama", i)]["texto"] for i in range(4)),
              "marca F4a recalculada: newsletter longa repetida saiu e a marca caiu")
        checa(all(v4[u("delta", i)]["marca_trecho_repetido"] == "1" and v4[u("delta", i)]["marcada"] == "1"
                  and COMUM_LONGA in v4[u("delta", i)]["texto"] for i in range(4)),
              "marca F4a recalculada: trecho comum repetido continua marcado")
        dt = pd.read_parquet(p4 / "cd07b_textos.parquet")
        checa(all(dt[c].map(type).eq(str).all() for c in CAMPOS_NOVOS + ["n_chars"] + list(DERIVADOS)),
              "colunas novas e recalculadas como texto, como na v3")
        pf = {r["fonte"]: r for r in csv.DictReader(io.StringIO((p4 / "cd07b_l1_por_fonte.csv").read_text(encoding="utf-8-sig")))}
        a_ = pf["alfa"]
        checa((a_["paginas"], a_["paginas_corpus"], a_["paginas_candidatas"], a_["paginas_com_remocao"], a_["paginas_trava"],
               a_["linhas_cond1"], a_["linhas_cond2"], a_["linhas_cond3"]) == ("8", "7", "5", "4", "1", "1", "1", "4"),
              f"por fonte alfa {a_}")
        checa(pf["capitalizo"]["escopo_video"] == "2" and pf["infomoney"]["linhas_cond2"] == "2", "por fonte video e rotulo")
        rem = list(csv.DictReader(io.StringIO((p4 / ARQ_LINHAS).read_text(encoding="utf-8-sig"))))
        checa(len(rem) == 1 + 1 + 4 + 1 + 2 + 4 + 3 + 3 and sum(r["trava"] == "1" for r in rem) == 1 + 3,
              f"linhas removidas {len(rem)}")
        e0 = v4[u("epsilon", 0)]
        checa(e0["l1_trava"] == "1" and e0["texto"] == regs[[x["url"] for x in regs].index(u("epsilon", 0))]["texto"]
              and int(e0["n_chars"]) - 3 * 100 >= MIN_CHARS_RESTO and pf["epsilon"]["paginas_trava"] == "1",
              "epsilon 0: trava pelos 50% (sobrariam 200 ou mais caracteres)")
        for nome in ("cd07b_textos_meta.csv", "cd07b_l1_por_fonte.csv", "cd07b_ve2d.csv", "cd07b_limpeza_resumo.txt", MANIFESTO):
            b = (p4 / nome).read_bytes()
            checa(not any(t.encode("utf-8") in b for t in ("Paragrafo", "Inscreva-se", "XPTO11", "Telegram para", "Saiba mais",
                                                           "veiculos de investimento")),
                  f"texto vazou em {nome} (D2)")
        man = json.loads((p4 / MANIFESTO).read_text(encoding="utf-8"))
        checa(all(sha256_arquivo(p4 / k) == v for k, v in man["outputs_sha256"].items()) and man["ve2d_aprovada"] == 1
              and man["revisao_script"] == REVISAO and man["regras_site"] == {"capitalizo": {}} and man["ve2_aprovada"] == 1
              and man["coletor_sha256"] == SHA_COLETOR and "sha256_normalizado" in man["campos_recalculados"]
              and any(v["verificacao"] == "sha256_e_tamanho_do_texto_v4" and v["aprovada"] for v in man["ve2d"]),
              "manifesto da v4")
        checa({p.name: sha256_arquivo(p) for p in pasta3.iterdir()} == antes, "a v3 mudou")
        # 3b) a conferencia dos sha256 pega erro no texto v4 e diferenca da v3 em pagina sem remocao
        v3l = pd.read_parquet(pasta3 / "cd07b_textos.parquet").to_dict("records")
        v4l = pd.read_parquet(p4 / "cd07b_textos.parquet").to_dict("records")
        item_sha = lambda a3, b4: {v["verificacao"]: v["aprovada"] for v in conferir_ve2d(a3, b4, [], [])}[
            "sha256_e_tamanho_do_texto_v4"]
        checa(item_sha(v3l, v4l) == 1, "conferencia dos sha256 deveria passar")
        k0 = next(i for i, x in enumerate(v4l) if x["url"] == u("alfa", 0))
        k3 = next(i for i, x in enumerate(v4l) if x["url"] == u("alfa", 3))
        checa(item_sha(v3l, [dict(x, sha256_extraido="0" * 64) if i == k0 else x for i, x in enumerate(v4l)]) == 0
              and item_sha(v3l, [dict(x, n_chars="1") if i == k0 else x for i, x in enumerate(v4l)]) == 0
              and item_sha([dict(x, sha256_normalizado="0" * 64) if i == k3 else x for i, x in enumerate(v3l)], v4l) == 0,
              "conferencia dos sha256 nao pegou o erro")
        # 4) sem sobrescrita e deterministico
        rc, out = roda(raiz, write=True)
        checa(rc == 99 and "sem sobrescrita" in out, "sobrescreveu a v4")
        rc, out = roda(raiz, write=True, saida=TEXTOS_V4 + "_b")
        t_b = pd.read_parquet(raiz / (TEXTOS_V4 + "_b") / "cd07b_textos.parquet")["texto"].tolist()
        checa(rc == 0 and t_b == pd.read_parquet(p4 / "cd07b_textos.parquet")["texto"].tolist(), "nao deterministico")
        # 5) entrada errada
        pq = pasta3 / "cd07b_textos.parquet"
        orig = pq.read_bytes()
        pq.write_bytes(orig + b"x")
        rc, out = roda(raiz, saida=TEXTOS_V4 + "_c")
        checa(rc == 99 and "diferente do manifesto" in out, "v3 alterada aceita")
        pq.write_bytes(orig)
        mt = json.loads((pasta3 / MANIFESTO).read_text(encoding="utf-8"))
        for k, v in (("ve2_aprovada", 0), ("revisao_script", "1.0.2"), ("versao", "outra")):
            (pasta3 / MANIFESTO).write_bytes(json_bytes(dict(mt, **{k: v})))
            rc, out = roda(raiz, saida=TEXTOS_V4 + "_c")
            checa(rc == 99 and "limpeza 1.0.1" in out, f"entrada sem a 1.0.1 aprovada aceita ({k})")
        (pasta3 / MANIFESTO).write_bytes(json_bytes(mt))
        # 5b) coletor diferente do 1.2.0: recusa
        cp_ = raiz / COLETOR_PADRAO
        orig_col = cp_.read_bytes()
        cp_.write_bytes(orig_col + b"\n# alterado\n")
        rc, out = roda(raiz, saida=TEXTOS_V4 + "_c")
        checa(rc == 99 and "sha256 inesperado" in out and not (raiz / (TEXTOS_V4 + "_c")).exists(), "coletor alterado aceito")
        cp_.write_bytes(orig_col)
        # 6) padroes alterados
        global PADROES
        guarda = PADROES
        PADROES = dict(guarda, NEWSLETTER=guarda["NEWSLETTER"] + "|assine")
        rc, out = roda(raiz, saida=TEXTOS_V4 + "_d")
        PADROES = guarda
        checa(rc == 99 and "padroes" in out, "padroes alterados aceitos")
        # 7) trava em mais de 1/3 das candidatas de uma fonte: nada e publicado
        raiz2 = Path(td) / "proj2"
        regs2 = cenario_principal() + [pagina("beta", i, [], ["Leia mais: outra noticia do dia"], n_par=1) for i in range(3)] \
            + [pagina("beta", 9, ["Publicidade"])]
        monta(raiz2, regs2)
        rc, out = roda(raiz2, write=True)
        checa(rc == 3 and "V-E2d: REPROVADA" in out and "beta (3 de 4)" in out and not (raiz2 / TEXTOS_V4).exists(),
              "trava acima de 1/3 deveria barrar: " + out[-500:])
    print(f"CD07b-LIMPEZA-V4-TESTE: APROVADO ({checks} verificacoes; projeto real nao foi tocado)")


def _interromper(sig, frame):
    raise KeyboardInterrupt


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    ap.add_argument("--textos", default=TEXTOS_V3)
    ap.add_argument("--saida", default=None, help=f"padrao {TEXTOS_V4}")
    ap.add_argument("--progresso", default=None)
    ap.add_argument("--coletor", default=COLETOR_PADRAO)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        _self_test(Path(a.root).resolve(), a.coletor)
        return 0
    signal.signal(signal.SIGTERM, _interromper)   # o Ctrl+C do roteiro chega como TERM: sai sem gravar e sem sobras
    try:
        return executar(a)
    except KeyboardInterrupt:
        print("\nINTERROMPIDO: nada foi gravado.", flush=True)
        return 130


if __name__ == "__main__":
    sys.exit(main())
