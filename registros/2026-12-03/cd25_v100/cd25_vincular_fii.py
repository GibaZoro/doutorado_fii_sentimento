#!/usr/bin/env python3
"""CD25 - vinculo de documentos e frases aos 346 FIIs (FNET e noticias) e V-N2 (precisao do vinculo nas noticias).

Parte B da proposta do script 25 (claude/proposta_cd25_vinculo_fii_v1.md), aprovada em 03/12/2026, 10h29
("ok Z0a a Z8a"). Revisao 1.0.0: modos vincular, sortear-vn2 e avaliar-vn2. A contagem por fundo (V-N8, com a V-N4 e
as contagens C1, C2 e C3) vem no modo 'cobertura', numa revisao seguinte.

Regras (todas fixadas na proposta; nada a ajustar nos dados):
  FNET    documento -> FII pelo CNPJ (cd04_v4/cd04_documento_fii; nivel cnpj, papel emissor); cada unidade da cd05_v3
          de uso principal ou sensibilidade liga ao(s) fundo(s) emissor(es). Z4a: outro FII dos 346 citado numa
          unidade fica registrado com papel 'citado', sem sentimento e fora da contagem.
  Noticias  todas as paginas da cd07b_textos_v5 (o escopo, a janela, a S5 e a S4b ficam registrados como colunas).
          Antes da busca saem so os caracteres invisiveis U+200B a U+200D, U+2060, U+FEFF e U+00AD (pendencia N8aw).
          Nivel 1 (codigo): a expressao do CD06 filtrada pelos 346, no titulo e no corpo. Variantes (12, 13, 14) e o
          fracionario (F) nao ligam e sao contados a parte.
          Frases: a segmentacao e a regra de narrativa do CD06 (importadas de scripts/cd06_noticias.py, conferido pelo
          sha256, que usa o CD05 2.1.0); elegivel = narrativa com codigo dos 346 (N3a); uma linha por frase e fundo.
          Z5a: janela do fundo = da primeira a ultima entrega no FNET (cd03_v2), aberta para tras quando a primeira
          entrega e do inicio do FNET (antes de 01/07/2016); vinculo fora dela recebe fora_janela_fii (data declarada
          da noticia, provisoria ate a datacao).
          Z3a: nivel 2 (nome): pregao e nome registrado da cd03_v2 e denominacoes do CD01, sem acento e sem diferenca
          de maiusculas, nome mais longo primeiro, nomes de mais de um fundo excluidos; so com 'fii', 'fiis',
          'fundo', 'fundos' ou 'imobiliario' na mesma frase; so quando o fundo nao foi ligado pelo codigo na pagina.
          Fica marcado (nivel nome), fora da contagem principal e do sentimento.
          Relevancia (P14, descritiva): numero de mencoes, codigo no titulo, codigo no primeiro paragrafo (primeira
          linha nao vazia do corpo).
  Conferencia automatica: reproducao do sorteio do CD06 (mesma populacao, mesmas 30.523 noticias com frase elegivel,
          mesmas 164.197 frases e as frases sorteadas presentes, com o mesmo k_i). Se falhar, nada e publicado.
  V-N2 (Z7a): 200 vinculos de nivel 1 da contagem principal por amostra simples (semente 20261221), mais 30 de nivel 2
          (descritivos). P1 'o texto fala deste fundo?' CORRETO / ERRADO / INCERTO; criterio: proporcao CORRETO >= 0,95
          e limite inferior de Wilson >= 0,90; INCERTO conta como nao. P2 'o fundo e assunto principal?' SIM / NAO /
          INCERTO, descritiva.

Uso (raiz do projeto, .venv_gilberto):
  python scripts/cd25_vincular_fii.py --self-test --root .
  python scripts/cd25_vincular_fii.py vincular [--write]
  python scripts/cd25_vincular_fii.py sortear-vn2 [--write]
  python scripts/cd25_vincular_fii.py avaliar-vn2 --rotulos <csv> [--write]
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import hashlib
import html
import importlib.util
import io
import json
import math
import os
import random
import re
import shutil
import sys
import tempfile
import time
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

VERSAO = "CD25_v1"
REVISAO_SCRIPT = "1.0.0"
MARCA_TESTE = "CD25-TESTE"

R = "data/text_corpus/registry"
S = "data/text_corpus/staging"
V5 = f"{S}/cd07b_textos_v5"
CASCA_CAND = f"{S}/cd07b_casca_candidatos"
CASCA_V1 = f"{R}/cd07b_casca_v1"
DUP_V2 = f"{R}/cd07b_dup_v2"
CD03 = f"{R}/cd03_v2"
CD01 = f"{R}/cd01_v1"
CD04 = f"{R}/cd04_v4"
CD05V3 = f"{R}/cd05_v3"
CD06N = f"{R}/cd06_v2_noticias"
SAIDA = f"{R}/cd25_v1"
SAIDA_VN2 = f"{R}/cd25_vn2_amostra"
SAIDA_VN2_AVAL = f"{R}/cd25_vn2"
CD06_SCRIPT = "scripts/cd06_noticias.py"
SHA_CD06 = "ab960aac3fee619b31c67b913864b85a244a5cf7417da1f422be5a19d80ab4c7"     # cd06_noticias.py 1.0.0
CD05_SCRIPT = "scripts/cd05_selecionar_segmentar_fnet.py"                           # 2.1.0 (o cd06 confere o sha)
MODELO = "scripts/modelo_cd25_vn2.html"
ARQUIVO_ROTULADO = "cd25_vn2_rotulada.csv"

INVISIVEIS = "\u200b\u200c\u200d\u2060\ufeff\u00ad"
RE_INVIS = re.compile("[" + INVISIVEIS + "]")
RE_FRAC = re.compile(r"(?<![0-9A-Za-z])([A-Z]{4}\d{2})F(?![0-9A-Za-z])")
RE_CONTEXTO = re.compile(r"(?<![a-z0-9])(?:fii|fiis|fundo|fundos|imobiliario)(?![a-z0-9])")
INICIO_FNET = pd.Timestamp("2016-07-01T00:00:00+00:00")
SEMENTE_VN2 = 20261221
N_VN2, N_VN2_NOME = 200, 30
CRIT_P, CRIT_WILSON = 0.95, 0.90
ROTULOS_Q1 = ("CORRETO", "ERRADO", "INCERTO")
ROTULOS_Q2 = ("SIM", "NAO", "INCERTO")
LOTE_FNET = 500_000

COLS_DOC = ["fonte_tipo", "id_fnet", "url", "fonte", "FII", "nivel", "papel", "escopo", "janela", "uso", "grupo",
            "familia_id", "data", "n_mencoes", "no_titulo", "no_primeiro_paragrafo", "n_frases_elegiveis",
            "primeira_unidade", "fora_janela_fii", "nao_e_noticia", "casca_candidata", "quase_duplicata", "situacao"]
SCHEMA_DOC = pa.schema([("fonte_tipo", pa.string()), ("id_fnet", pa.int64()), ("url", pa.string()),
                        ("fonte", pa.string()), ("FII", pa.string()), ("nivel", pa.string()), ("papel", pa.string()),
                        ("escopo", pa.string()), ("janela", pa.string()), ("uso", pa.string()), ("grupo", pa.string()),
                        ("familia_id", pa.int64()), ("data", pa.string()), ("n_mencoes", pa.int64()),
                        ("no_titulo", pa.bool_()), ("no_primeiro_paragrafo", pa.bool_()),
                        ("n_frases_elegiveis", pa.int64()), ("primeira_unidade", pa.int64()),
                        ("fora_janela_fii", pa.bool_()), ("nao_e_noticia", pa.bool_()), ("casca_candidata", pa.bool_()),
                        ("quase_duplicata", pa.bool_()), ("situacao", pa.string())])
SCHEMA_FRASE_NOT = pa.schema([("url", pa.string()), ("indice_unidade", pa.int64()), ("FII", pa.string()),
                              ("nivel", pa.string()), ("papel", pa.string()), ("escopo", pa.string()),
                              ("narrativa", pa.bool_()), ("elegivel", pa.bool_()), ("n_fiis_frase", pa.int64()),
                              ("chave_frase", pa.int64())])
SCHEMA_FRASE_FNET = pa.schema([("id_fnet", pa.int64()), ("ordem", pa.int64()), ("FII", pa.string()),
                               ("papel", pa.string()), ("uso", pa.string()), ("narrativa", pa.bool_())])
CAMPOS_AMOSTRA = ["ordem", "estrato", "url", "FII"]
CAMPOS_ROTULADO = ["ordem", "estrato", "url", "FII", "q1", "q2", "observacao"]
CAMPOS_CHAVE = ["ordem", "estrato", "url", "fonte", "FII", "nivel", "n_mencoes", "no_titulo", "no_primeiro_paragrafo",
                "n_frases_elegiveis", "primeira_unidade", "data"]

LOG: Any = None
CD06: Any = None      # modulo scripts/cd06_noticias.py
CD05: Any = None      # modulo do CD05 2.1.0 (carregado pelo cd06)


# ----------------------------------------------------------------- utilidades

class Parada(Exception):
    def __init__(self, msg: str, codigo: int = 2):
        super().__init__(msg)
        self.codigo = codigo


def say(*partes: Any, end: str = "\n") -> None:
    s = " ".join(str(x) for x in partes)
    sys.stdout.write(s + end)
    sys.stdout.flush()
    if LOG is not None:
        LOG.write(s + end)
        LOG.flush()


class Barra:
    """Barra unica, atualizada no lugar."""

    def __init__(self, total: int, rotulo: str):
        self.total, self.rotulo, self.t0, self.ult = max(total, 1), rotulo, time.time(), 0.0

    def __call__(self, feito: int, forcar: bool = False) -> None:
        agora = time.time()
        if not forcar and agora - self.ult < 0.5 and feito < self.total:
            return
        self.ult = agora
        frac = min(feito / self.total, 1.0)
        n = int(frac * 30)
        dec = agora - self.t0
        falta = (dec / frac - dec) if frac > 0 else 0
        resto = f"faltam ~{int(falta // 60)} min {int(falta % 60):02d} s" if frac < 1 else f"{int(dec)} s"
        sys.stdout.write(f"\r{self.rotulo} [{'#' * n}{'.' * (30 - n)}] {frac:4.0%}  {feito} de {self.total}  {resto}\033[K")
        sys.stdout.flush()
        if forcar:
            sys.stdout.write("\n")
            sys.stdout.flush()
            if LOG is not None:
                LOG.write(f"{self.rotulo}: {feito} de {self.total} em {int(dec)} s\n")
                LOG.flush()


def sha256_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with Path(p).open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def json_bytes(obj: Any) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n").encode("utf-8")


def csv_bytes(linhas: list[dict], campos: list[str]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=campos, quoting=csv.QUOTE_ALL, extrasaction="ignore")
    w.writeheader()
    w.writerows(linhas)
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


def agora_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def txt(v: Any) -> str:
    if v is None:
        return ""
    try:
        if bool(pd.isna(v)):
            return ""
    except (TypeError, ValueError):
        pass
    return str(v)


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[Optional[float], Optional[float]]:
    if n == 0:
        return None, None
    p = k / n
    den = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / den
    meia = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return round(centro - meia, 4), round(centro + meia, 4)


def ts(v: Any) -> Optional[pd.Timestamp]:
    s = txt(v).strip()
    if not s:
        return None
    try:
        t = pd.Timestamp(s.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None
    return t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")


def conferir_manifesto(base: Path, arquivos: list[str], nome: str) -> tuple[dict, str]:
    man_p = base / nome
    if not man_p.is_file():
        raise Parada(f"manifesto ausente: {man_p}")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    for a in arquivos:
        p = base / a
        if not p.is_file():
            raise Parada(f"entrada ausente: {p}")
        if (man.get("outputs_sha256") or {}).get(a) != sha256_arquivo(p):
            raise Parada(f"{p} difere do sha256 registrado no manifesto")
    return man, sha256_arquivo(man_p)


def ler_csv(p: Path) -> list[dict]:
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def publicar(raiz: Path, destino_rel: str, escrever, manifesto: dict, nome_manifesto: str) -> Path:
    destino = (raiz / destino_rel).resolve()
    if not destino.is_relative_to(raiz.resolve()):
        raise Parada("destino fora da raiz do projeto")
    if destino.exists():
        raise Parada(f"saida existente, sem sobrescrita: {destino}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=".cd25_tmp_", dir=destino.parent))
    try:
        escrever(tmp)
        manifesto = dict(manifesto)
        manifesto["outputs_sha256"] = {str(p.relative_to(tmp)): sha256_arquivo(p)
                                       for p in sorted(tmp.rglob("*")) if p.is_file()}
        (tmp / nome_manifesto).write_bytes(json_bytes(manifesto))
        os.rename(tmp, destino)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    return destino


def carregar_regras(raiz: Path) -> None:
    """Importa scripts/cd06_noticias.py (sha256 conferido), que carrega o CD05 2.1.0 (sha256 conferido)."""
    global CD06, CD05
    p = raiz / CD06_SCRIPT
    if not p.is_file():
        raise Parada(f"script do CD06 (frases de noticia) nao encontrado: {p}")
    sha = sha256_arquivo(p)
    if sha != SHA_CD06:
        raise Parada(f"o {CD06_SCRIPT} instalado nao e a revisao 1.0.0 (sha256 {sha[:12]}...)")
    spec = importlib.util.spec_from_file_location("cd06_noticias_regras", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    try:
        CD05 = m.carregar_cd05(str(raiz / CD05_SCRIPT))
    except m.Parada as e:
        raise Parada(str(e))
    CD06 = m


# ----------------------------------------------------------------- normalizacao e nomes

def limpar(t: str) -> str:
    return RE_INVIS.sub("", t or "")


def normalizar_com_mapa(t: str) -> tuple[str, list[int]]:
    """Sem acento, minusculas, nao alfanumerico vira espaco, espacos colapsados; mapa de cada caractere para o original."""
    saida, mapa = [], []
    for i, ch in enumerate(t or ""):
        for c in unicodedata.normalize("NFKD", ch):
            if unicodedata.combining(c):
                continue
            c = c.lower()
            if not c.isalnum():
                c = " "
            if c == " " and (not saida or saida[-1] == " "):
                continue
            saida.append(c)
            mapa.append(i)
    if saida and saida[-1] == " ":
        saida.pop()
        mapa.pop()
    return "".join(saida), mapa


RE_NAO_ALNUM = re.compile(r"[\W_]+")


def normalizar(t: str) -> str:
    """Mesma normalizacao do normalizar_com_mapa, sem o mapa (rapida)."""
    s = "".join(c for c in unicodedata.normalize("NFKD", t or "") if not unicodedata.combining(c))
    return RE_NAO_ALNUM.sub(" ", "".join(c.lower() for c in s)).strip()


def achar_nomes(norm: str, indice: dict) -> list[str]:
    """Nomes (normalizados) presentes em 'norm', da esquerda para a direita, o mais longo primeiro, sem sobreposicao."""
    fichas = norm.split()
    achados, p = [], 0
    while p < len(fichas):
        for nome, nf in indice.get(fichas[p], ()):
            if fichas[p:p + len(nf)] == nf:
                achados.append(nome)
                p += len(nf)
                break
        else:
            p += 1
    return achados


def ler_identidade(raiz: Path) -> dict:
    b3 = raiz / CD03
    _, sha3 = conferir_manifesto(b3, ["cd03_identidade.csv"], "cd03_manifesto.json")
    linhas = ler_csv(b3 / "cd03_identidade.csv")
    fiis: dict[str, dict] = {}
    for r in linhas:
        f = txt(r.get("FII")).strip().upper()
        if not f:
            continue
        d = fiis.setdefault(f, {"nomes": set(), "primeira": None, "ultima": None, "exibir": []})
        for chave in ("pregao_dominante", "fundo_dominante"):
            if txt(r.get(chave)).strip() and txt(r.get(chave)).strip() not in d["exibir"]:
                d["exibir"].append(txt(r.get(chave)).strip())
        for chave, chave_json in (("pregao_dominante", "pregoes_mais_frequentes"),
                                  ("fundo_dominante", "fundos_mais_frequentes")):
            if txt(r.get(chave)).strip():
                d["nomes"].add(txt(r.get(chave)).strip())
            try:
                for nome in (json.loads(txt(r.get(chave_json)) or "{}") or {}):
                    if str(nome).strip():
                        d["nomes"].add(str(nome).strip())
            except ValueError:
                pass
        p, u = ts(r.get("primeira_entrega_utc")), ts(r.get("ultima_entrega_utc"))
        if p is not None and (d["primeira"] is None or p < d["primeira"]):
            d["primeira"] = p
        if u is not None and (d["ultima"] is None or u > d["ultima"]):
            d["ultima"] = u
    if len(fiis) != 346:
        raise Parada(f"a cd03_v2 tem {len(fiis)} FIIs (esperado 346)")
    sha1 = None
    b1 = raiz / CD01
    if (b1 / "cd01_manifesto.json").is_file():
        _, sha1 = conferir_manifesto(b1, ["cd01_denominacoes_fiis.parquet"], "cd01_manifesto.json")
        den = pd.read_parquet(b1 / "cd01_denominacoes_fiis.parquet", columns=["FII", "DNOME"])
        for f, n in zip(den["FII"].astype(str), den["DNOME"].astype(str)):
            f = f.strip().upper()
            if f in fiis and n.strip():
                fiis[f]["nomes"].add(n.strip())
    else:
        raise Parada(f"cd01_v1 nao encontrada ({b1}); as denominacoes do CD01 fazem parte da regra Z3a")
    # nomes normalizados; os de mais de um fundo ficam excluidos
    dono: dict[str, set] = defaultdict(set)
    for f, d in fiis.items():
        for n in d["nomes"]:
            nn = normalizar(n)
            if nn and nn != f.lower():
                dono[nn].add(f)
    nomes = {n: next(iter(fs)) for n, fs in dono.items() if len(fs) == 1}
    excluidos = sorted(n for n, fs in dono.items() if len(fs) > 1)
    indice: dict[str, list] = defaultdict(list)
    for n in sorted(nomes, key=lambda n: (-len(n.split()), -len(n), n)):
        fichas = n.split()
        indice[fichas[0]].append((n, fichas))
    janela = {}
    for f, d in fiis.items():
        ini = None if (d["primeira"] is None or d["primeira"] < INICIO_FNET) else d["primeira"]
        janela[f] = (ini, d["ultima"])
    return {"fiis": set(fiis), "janela": janela, "nome_para_fii": nomes, "nomes_excluidos": excluidos,
            "indice_nomes": dict(indice), "sha_manifesto_cd03": sha3, "sha_manifesto_cd01": sha1,
            "exibir": {f: d["exibir"] for f, d in fiis.items()},
            "janelas_abertas_para_tras": sum(1 for f in janela if janela[f][0] is None)}


def fora_janela(janela: tuple, t: Optional[pd.Timestamp]) -> Optional[bool]:
    if t is None:
        return None
    ini, fim = janela
    return bool((ini is not None and t < ini) or (fim is not None and t > fim))


# ----------------------------------------------------------------- noticias

def ler_noticias(raiz: Path) -> dict:
    b5 = raiz / V5
    man5, sha5 = conferir_manifesto(b5, ["cd07b_textos_meta.csv", "cd07b_textos.parquet"], "cd07b_textos_manifesto.json")
    meta = ler_csv(b5 / "cd07b_textos_meta.csv")
    bc = raiz / CASCA_CAND
    _, sha_cc = conferir_manifesto(bc, ["cd07b_casca_grupos.csv"], "cd07b_casca_candidatos_manifesto.json")
    cand = {r["url"] for r in ler_csv(bc / "cd07b_casca_grupos.csv")}
    bv = raiz / CASCA_V1
    _, sha_cv = conferir_manifesto(bv, ["cd07b_casca_paginas.csv"], "cd07b_casca_manifesto.json")
    nao_not = {r["url"] for r in ler_csv(bv / "cd07b_casca_paginas.csv") if txt(r.get("nao_e_noticia")) == "1"}
    bd = raiz / DUP_V2
    mand, sha_d = conferir_manifesto(bd, ["cd07b_dup_marcas.csv"], "cd07b_dup_manifesto.json")
    if mand.get("s4b_aprovada") is not True or mand.get("regra") != "entre_fontes":
        raise Parada("a cd07b_dup_v2 nao tem a S4b aprovada (regra entre_fontes)")
    dup = {r["url"] for r in ler_csv(bd / "cd07b_dup_marcas.csv") if txt(r.get("quase_duplicata")) == "1"}
    t = pq.read_table(b5 / "cd07b_textos.parquet", columns=["url", "titulo", "texto"])
    tit = dict(zip(t.column("url").to_pylist(), t.column("titulo").to_pylist()))
    tex = dict(zip(t.column("url").to_pylist(), t.column("texto").to_pylist()))
    if len(tex) != len(meta) or any(r["url"] not in tex for r in meta):
        raise Parada("metadados e textos da v5 com URLs diferentes")
    return {"meta": meta, "titulos": tit, "textos": tex, "candidatas": cand, "nao_noticia": nao_not, "duplicatas": dup,
            "sha": {"manifesto_v5": sha5, "manifesto_casca_candidatos": sha_cc, "manifesto_casca_v1": sha_cv,
                    "manifesto_dup_v2": sha_d}}


def analisar_pagina(titulo0: str, texto0: str, fiis: set, ident: dict) -> dict:
    """Vinculos de uma noticia (nivel 1 por codigo e nivel 2 por nome) e as frases elegiveis."""
    tit, tx = limpar(titulo0), limpar(texto0)
    us = CD06.unidades(CD05, tx)
    re_cod = CD06.RE_CODIGO
    cod_tit = [c for c in re_cod.findall(tit)]
    cod_corpo = [c for c in re_cod.findall(tx)]
    mencoes = Counter(c for c in cod_tit + cod_corpo if c in fiis)
    pp = next((l for l in tx.split("\n") if l.strip()), "")
    em_pp = {c for c in re_cod.findall(pp) if c in fiis}
    em_tit = {c for c in cod_tit if c in fiis}
    # o que so aparece depois de tirar os invisiveis
    antes_tit = {c for c in re_cod.findall(titulo0 or "") if c in fiis}
    antes_corpo = {c for c in re_cod.findall(texto0 or "") if c in fiis}
    so_depois_tit = em_tit - antes_tit
    so_depois_corpo = {c for c in cod_corpo if c in fiis} - antes_corpo
    variantes = sum(1 for c in cod_tit + cod_corpo if c not in fiis and (c[:4] + "11") in fiis)
    fora_u0 = sum(1 for c in cod_tit + cod_corpo if c not in fiis and (c[:4] + "11") not in fiis)
    frac = sum(1 for c in RE_FRAC.findall(tit) + RE_FRAC.findall(tx) if c in fiis)
    frases, primeira = [], {}
    eleg_por_fii = Counter()
    for i, u in enumerate(us):
        cs = CD06.codigos(u["texto"], fiis)
        for c in cs:
            primeira.setdefault(c, i)
        if u["narrativa"] and cs:
            for c in cs:
                eleg_por_fii[c] += 1
                frases.append({"indice_unidade": i, "FII": c, "nivel": "codigo", "papel": "mencionado",
                               "narrativa": True, "elegivel": True, "n_fiis_frase": len(cs), "chave_frase": u["chave"]})
    ligados = set(mencoes)
    # nivel 2 (nomes)
    nomes: dict[str, dict] = {}
    indice, n2f = ident["indice_nomes"], ident["nome_para_fii"]
    if indice:
        for i, u in enumerate(us):
            norm = normalizar(u["texto"])
            if not RE_CONTEXTO.search(norm):
                continue
            for nome in achar_nomes(norm, indice):
                f = n2f[nome]
                if f in ligados:
                    continue
                d = nomes.setdefault(f, {"n": 0, "primeira": i, "termo": termo_original(u["texto"], nome),
                                         "unidades": set()})
                d["n"] += 1
                d["unidades"].add(i)
        no_tit = {n2f[n] for n in achar_nomes(normalizar(tit), indice)}
        no_pp = {n2f[n] for n in achar_nomes(normalizar(pp), indice)}
        for f, d in nomes.items():
            d["no_titulo"] = f in no_tit
            d["no_pp"] = f in no_pp
            for i in sorted(d["unidades"]):
                frases.append({"indice_unidade": i, "FII": f, "nivel": "nome", "papel": "mencionado",
                               "narrativa": bool(us[i]["narrativa"]), "elegivel": False, "n_fiis_frase": 0,
                               "chave_frase": us[i]["chave"]})
    return {"unidades": us, "titulo": tit, "mencoes": mencoes, "em_titulo": em_tit, "em_pp": em_pp,
            "primeira": primeira, "eleg_por_fii": eleg_por_fii, "frases": frases, "nomes": nomes,
            "so_depois_tit": so_depois_tit, "so_depois_corpo": so_depois_corpo, "variantes": variantes,
            "fora_u0": fora_u0, "fracionarios": frac, "mudou_limpeza": (tit != (titulo0 or "")) or (tx != (texto0 or ""))}


def termo_original(texto: str, nome: str) -> str:
    """O trecho do texto original que corresponde ao nome normalizado (para destacar na pagina)."""
    norm, mapa = normalizar_com_mapa(texto)
    m = re.search(r"(?<![a-z0-9])" + re.escape(nome) + r"(?![a-z0-9])", norm)
    if not m:
        return nome
    return texto[mapa[m.start()]:mapa[m.end() - 1] + 1]


def elegiveis_brutas(texto0: str, fiis: set) -> list[int]:
    """Frases elegiveis pela regra do CD06 no texto sem a retirada dos invisiveis (reproducao do sorteio)."""
    return [i for i, u in enumerate(CD06.unidades(CD05, texto0 or "")) if u["narrativa"] and CD06.codigos(u["texto"], fiis)]


def vincular_noticias(ent: dict, ident: dict) -> dict:
    fiis = ident["fiis"]
    meta = sorted(ent["meta"], key=lambda r: r["url"])
    docs, frases = [], []
    cont = Counter()
    so_depois = {"titulo": 0, "corpo": 0}
    rep_eleg: dict[str, list[int]] = {}
    limpeza_mudou_eleg = []
    barra = Barra(len(meta), "noticias")
    for k, r in enumerate(meta, 1):
        url = r["url"]
        t0, x0 = ent["titulos"].get(url), ent["textos"].get(url)
        a = analisar_pagina(txt(t0), txt(x0), fiis, ident)
        esc, jan = txt(r.get("escopo")), txt(r.get("janela"))
        data = ts(r.get("data_publicacao_utc"))
        nn = url in ent["nao_noticia"]
        cand = url in ent["candidatas"]
        dup = url in ent["duplicatas"]
        cont["paginas"] += 1
        cont[f"paginas_{esc}"] += 1
        cont["variantes"] += a["variantes"]
        cont["codigos_fora_u0"] += a["fora_u0"]
        cont["fracionarios"] += a["fracionarios"]
        so_depois["titulo"] += len(a["so_depois_tit"])
        so_depois["corpo"] += len(a["so_depois_corpo"])
        cont["paginas_com_invisiveis"] += int(a["mudou_limpeza"])
        base = {"fonte_tipo": "noticia", "id_fnet": None, "url": url, "fonte": txt(r.get("fonte")), "escopo": esc,
                "janela": jan, "uso": None, "grupo": None, "familia_id": None,
                "data": data.isoformat() if data is not None else "", "nao_e_noticia": nn, "casca_candidata": cand,
                "quase_duplicata": dup, "situacao": "detectado"}
        for f in sorted(a["mencoes"]):
            docs.append({**base, "FII": f, "nivel": "codigo", "papel": "mencionado", "n_mencoes": a["mencoes"][f],
                         "no_titulo": f in a["em_titulo"], "no_primeiro_paragrafo": f in a["em_pp"],
                         "n_frases_elegiveis": a["eleg_por_fii"].get(f, 0), "primeira_unidade": a["primeira"].get(f, -1),
                         "fora_janela_fii": fora_janela(ident["janela"][f], data)})
        for f in sorted(a["nomes"]):
            d = a["nomes"][f]
            docs.append({**base, "FII": f, "nivel": "nome", "papel": "mencionado", "n_mencoes": d["n"],
                         "no_titulo": bool(d.get("no_titulo")), "no_primeiro_paragrafo": bool(d.get("no_pp")),
                         "n_frases_elegiveis": 0, "primeira_unidade": d["primeira"],
                         "fora_janela_fii": fora_janela(ident["janela"][f], data)})
        for fr in a["frases"]:
            frases.append({"url": url, "escopo": esc, **fr})
        # reproducao do CD06: populacao do sorteio (principal, dentro da janela, com data, sem as candidatas da S5)
        if esc == "principal" and jan == "dentro" and data is not None and not cand:
            limpo = sorted({fr["indice_unidade"] for fr in a["frases"] if fr["elegivel"]})
            bruto = elegiveis_brutas(txt(x0), fiis) if a["mudou_limpeza"] else limpo
            rep_eleg[url] = bruto
            if bruto != limpo:
                limpeza_mudou_eleg.append({"url": url, "sem_limpeza": len(bruto), "com_limpeza": len(limpo)})
        barra(k)
    barra(len(meta), forcar=True)
    cont["vinculos_codigo"] = sum(1 for d in docs if d["nivel"] == "codigo")
    cont["vinculos_nome"] = sum(1 for d in docs if d["nivel"] == "nome")
    cont["frases_elegiveis"] = sum(1 for f in frases if f["elegivel"])
    return {"docs": docs, "frases": frases, "cont": dict(cont), "so_depois_da_limpeza": so_depois,
            "rep_eleg": rep_eleg, "limpeza_mudou_eleg": limpeza_mudou_eleg}


def conferir_cd06(raiz: Path, res: dict, ent: dict, ident: dict) -> dict:
    """Reproducao do sorteio do CD06 (mesmas entradas, mesma populacao, mesmas contagens e frases sorteadas)."""
    b6 = raiz / CD06N
    man6, sha6 = conferir_manifesto(b6, ["cd06_noticias_chave.csv"], "cd06_noticias_manifesto.json")
    e6 = man6.get("entradas") or {}
    out: dict[str, Any] = {"manifesto_cd06": sha6, "falhas": []}
    if e6.get("manifesto_v5") != ent["sha"]["manifesto_v5"]:
        out["falhas"].append("a v5 lida agora nao e a mesma do sorteio do CD06 (manifesto diferente)")
    if e6.get("manifesto_casca") != ent["sha"]["manifesto_casca_candidatos"]:
        out["falhas"].append("a lista de candidatas da S5 nao e a mesma do CD06")
    if e6.get("manifesto_cd03") != ident["sha_manifesto_cd03"]:
        out["falhas"].append("a cd03_v2 lida agora nao e a mesma do CD06")
    c6 = man6.get("contagens") or {}
    rep = res["rep_eleg"]
    n_not = len(rep)
    n_eleg = sum(1 for v in rep.values() if v)
    n_fr = sum(len(v) for v in rep.values())
    out.update({"noticias_populacao": n_not, "noticias_elegiveis": n_eleg, "frases_elegiveis": n_fr,
                "cd06_noticias_com_texto": c6.get("noticias_com_texto"), "cd06_noticias_elegiveis": c6.get("noticias_elegiveis"),
                "cd06_frases_elegiveis": c6.get("frases_elegiveis")})
    for k_novo, k6 in (("noticias_populacao", "noticias_com_texto"), ("noticias_elegiveis", "noticias_elegiveis"),
                       ("frases_elegiveis", "frases_elegiveis")):
        if out[k_novo] != c6.get(k6):
            out["falhas"].append(f"{k_novo}: {out[k_novo]} agora x {c6.get(k6)} no CD06")
    chave = ler_csv(b6 / "cd06_noticias_chave.csv")
    erradas = []
    for r in chave:
        u, i = r["url"], int(r["indice_unidade"])
        eleg = rep.get(u)
        if eleg is None or i not in eleg or int(r["k_i"]) != len(eleg):
            erradas.append(u)
            continue
        us = CD06.unidades(CD05, txt(ent["textos"].get(u)))
        if str(us[i]["chave"]) != str(r["chave_frase"]).strip():
            erradas.append(u)
    out["frases_sorteadas"] = len(chave)
    out["frases_sorteadas_reproduzidas"] = len(chave) - len(erradas)
    if erradas:
        out["falhas"].append(f"{len(erradas)} frases sorteadas pelo CD06 nao se reproduzem (ex.: {erradas[:3]})")
    out["limpeza_muda_frases_elegiveis"] = {"noticias": len(res["limpeza_mudou_eleg"]),
                                            "exemplos": res["limpeza_mudou_eleg"][:20]}
    out["aprovada"] = not out["falhas"]
    return out


# ----------------------------------------------------------------- FNET

def vincular_fnet(raiz: Path, ident: dict, destino_frases: Optional[Path]) -> dict:
    fiis = ident["fiis"]
    b5, b4 = raiz / CD05V3, raiz / CD04
    man5, sha5 = conferir_manifesto(b5, ["cd05_documentos_selecao.parquet", "cd05_frases.parquet"], "cd05_manifesto.json")
    if man5.get("versao_metodologica") != "CD05_v3" or not (man5.get("ve0") or {}).get("aprovado"):
        raise Parada("a cd05_v3 nao foi publicada com a V-E0 aprovada")
    _, sha4 = conferir_manifesto(b4, ["cd04_documento_fii.parquet"], "cd04_manifesto.json")
    sel = pd.read_parquet(b5 / "cd05_documentos_selecao.parquet",
                          columns=["id", "fiis_doc", "categoria", "tipo", "grupo", "uso", "familia_id", "available_at"])
    dfii = pd.read_parquet(b4 / "cd04_documento_fii.parquet", columns=["id", "FII"])
    por_doc: dict[int, list[str]] = defaultdict(list)
    for i, f in zip(dfii["id"].astype("int64"), dfii["FII"].astype(str)):
        f = f.strip().upper()
        if f and f not in por_doc[int(i)]:
            por_doc[int(i)].append(f)
    divergentes = [int(i) for i, fd in zip(sel["id"], sel["fiis_doc"])
                   if sorted(x for x in txt(fd).split(";") if x) != sorted(por_doc.get(int(i), []))]
    if divergentes:
        raise Parada(f"cd04_documento_fii e cd05_v3 discordam nos FIIs de {len(divergentes)} documentos "
                     f"(ex.: {divergentes[:5]})", codigo=3)
    fora_u0 = sorted({f for fs in por_doc.values() for f in fs} - fiis)
    if fora_u0:
        raise Parada(f"documentos do FNET ligados a FIIs fora dos 346: {fora_u0[:5]}", codigo=3)
    info = {int(r.id): r for r in sel.itertuples(index=False)}
    docs = []
    for i, r in info.items():
        for f in sorted(por_doc.get(i, [])):
            docs.append({"fonte_tipo": "fnet", "id_fnet": i, "url": None, "fonte": "fnet", "FII": f, "nivel": "cnpj",
                         "papel": "emissor", "escopo": None, "janela": None, "uso": txt(r.uso), "grupo": txt(r.grupo),
                         "familia_id": None if pd.isna(r.familia_id) else int(r.familia_id),
                         "data": txt(r.available_at), "n_mencoes": None, "no_titulo": None,
                         "no_primeiro_paragrafo": None, "n_frases_elegiveis": None, "primeira_unidade": None,
                         "fora_janela_fii": None, "nao_e_noticia": None, "casca_candidata": None, "quase_duplicata": None,
                         "situacao": "cnpj"})
    # unidades: emissor (uso principal/sensibilidade) e citado (Z4a)
    ordem_fii = sorted({f for fs in por_doc.values() for f in fs})
    cod_fii = {f: k for k, f in enumerate(ordem_fii)}
    nomes_fii = pa.array(ordem_fii, type=pa.string())
    doc_ids = np.array(sorted(por_doc), dtype=np.int64)
    doc_nf = np.array([len(por_doc[int(i)]) for i in doc_ids], dtype=np.int64)
    doc_ptr = np.concatenate([[0], np.cumsum(doc_nf)[:-1]]).astype(np.int64) if len(doc_ids) else np.zeros(0, np.int64)
    flat = np.array([cod_fii[f] for i in doc_ids for f in por_doc[int(i)]], dtype=np.int64)
    pf = pq.ParquetFile(b5 / "cd05_frases.parquet")
    total = pf.metadata.num_rows
    barra = Barra(total, "FNET")
    w = pq.ParquetWriter(str(destino_frases), SCHEMA_FRASE_FNET, compression="zstd") if destino_frases else None
    cont = Counter()
    citados = Counter()
    feitos = 0
    re_cod = CD06.RE_CODIGO
    try:
        for rb in pf.iter_batches(batch_size=LOTE_FNET, columns=["id", "ordem", "uso", "narrativa", "texto"]):
            ids = rb.column("id").to_numpy().astype(np.int64)
            ordem = rb.column("ordem").to_numpy().astype(np.int64)
            uso_col = rb.column("uso")
            uso = uso_col.to_pylist()
            narr = rb.column("narrativa").to_numpy(zero_copy_only=False).astype(bool)
            # emissor, vetorizado: unidade de uso principal/sensibilidade x FIIs do documento
            ok_uso = np.asarray(pc.is_in(uso_col, value_set=pa.array(["principal", "sensibilidade"]))
                                .fill_null(False).to_numpy(zero_copy_only=False), dtype=bool)
            u_sel = np.flatnonzero(ok_uso)
            pos = np.searchsorted(doc_ids, ids[u_sel])
            pos_c = np.minimum(pos, max(len(doc_ids) - 1, 0))
            existe = (pos < len(doc_ids)) & (doc_ids[pos_c] == ids[u_sel]) if len(doc_ids) else np.zeros(len(u_sel), bool)
            nf = np.where(existe, doc_nf[pos_c], 0) if len(doc_ids) else np.zeros(len(u_sel), np.int64)
            linhas = np.repeat(u_sel, nf)
            ini = np.repeat(doc_ptr[pos_c] if len(doc_ids) else np.zeros(0, np.int64), nf)
            desl = np.arange(linhas.size) - np.repeat(np.cumsum(nf) - nf, nf)
            fcod = flat[ini + desl] if linhas.size else np.zeros(0, np.int64)
            t_emis = pa.table({"id_fnet": pa.array(ids[linhas]), "ordem": pa.array(ordem[linhas]),
                               "FII": nomes_fii.take(pa.array(fcod, type=pa.int64())),
                               "papel": pa.array(["emissor"] * linhas.size, type=pa.string()),
                               "uso": uso_col.take(pa.array(linhas, type=pa.int64())).cast(pa.string()),
                               "narrativa": pa.array(narr[linhas])}, schema=SCHEMA_FRASE_FNET)
            cols = {"id_fnet": [], "ordem": [], "FII": [], "papel": [], "uso": [], "narrativa": []}
            mask = pc.match_substring_regex(rb.column("texto"), r"[A-Z]{4}[0-9]{2}")
            idx = np.flatnonzero(mask.to_numpy(zero_copy_only=False))
            if idx.size:
                textos = rb.column("texto").take(pa.array(idx)).to_pylist()
                for j, t in zip(idx.tolist(), textos):
                    d = int(ids[j])
                    emis = por_doc.get(d, [])
                    cs = Counter(c for c in re_cod.findall(t or "") if c in fiis and c not in emis)
                    for c, n in cs.items():
                        citados[(d, c)] += n
                        if uso[j] in ("principal", "sensibilidade"):
                            cols["id_fnet"].append(d)
                            cols["ordem"].append(int(ordem[j]))
                            cols["FII"].append(c)
                            cols["papel"].append("citado")
                            cols["uso"].append("sem_sentimento")
                            cols["narrativa"].append(bool(narr[j]))
            cont["unidades_emissor"] += t_emis.num_rows
            cont["unidades_citado"] += len(cols["id_fnet"])
            if w is not None:
                w.write_table(pa.concat_tables([t_emis, pa.table(cols, schema=SCHEMA_FRASE_FNET)]))
            feitos += len(ids)
            barra(feitos)
    finally:
        if w is not None:
            w.close()
    barra(total, forcar=True)
    for (d, c), n in sorted(citados.items()):
        r = info.get(d)
        docs.append({"fonte_tipo": "fnet", "id_fnet": d, "url": None, "fonte": "fnet", "FII": c, "nivel": "codigo",
                     "papel": "citado", "escopo": None, "janela": None, "uso": "sem_sentimento",
                     "grupo": txt(r.grupo) if r is not None else None, "familia_id": None, "data": txt(r.available_at) if r is not None else "",
                     "n_mencoes": n, "no_titulo": None, "no_primeiro_paragrafo": None, "n_frases_elegiveis": None,
                     "primeira_unidade": None, "fora_janela_fii": None, "nao_e_noticia": None, "casca_candidata": None,
                     "quase_duplicata": None, "situacao": "detectado"})
    cont["documentos"] = len(info)
    cont["documentos_sem_fii"] = sum(1 for i in info if not por_doc.get(i))
    cont["vinculos_emissor"] = sum(1 for d in docs if d["papel"] == "emissor")
    cont["vinculos_citado"] = sum(1 for d in docs if d["papel"] == "citado")
    cont["unidades_total"] = total
    return {"docs": docs, "cont": dict(cont), "sha": {"manifesto_cd05_v3": sha5, "manifesto_cd04_v4": sha4}}


# ----------------------------------------------------------------- vincular

def por_fii(docs: pd.DataFrame, frases_not: pd.DataFrame, fiis: set) -> pd.DataFrame:
    linhas = []
    fn = docs[docs["fonte_tipo"] == "fnet"]
    nt = docs[docs["fonte_tipo"] == "noticia"]
    principal = nt[(nt["nivel"] == "codigo") & (nt["escopo"] == "principal") & (nt["janela"] == "dentro")
                   & ~nt["nao_e_noticia"].astype(bool)]
    for f in sorted(fiis):
        e = fn[(fn["FII"] == f) & (fn["papel"] == "emissor")]
        p = principal[principal["FII"] == f]
        linhas.append({
            "FII": f,
            "fnet_documentos_principal": int((e["uso"] == "principal").sum()),
            "fnet_documentos_sensibilidade": int((e["uso"] == "sensibilidade").sum()),
            "fnet_familias_principal_sensibilidade": int(e.loc[e["uso"].isin(["principal", "sensibilidade"]), "familia_id"].nunique()),
            "fnet_documentos_que_citam": int(((fn["FII"] == f) & (fn["papel"] == "citado")).sum()),
            "noticias_codigo_principal": len(p),
            "noticias_codigo_principal_dentro_janela_fii": int((~p["fora_janela_fii"].fillna(False).astype(bool)).sum()),
            "noticias_codigo_principal_relevantes": int((p["no_titulo"].astype(bool) | p["no_primeiro_paragrafo"].astype(bool)).sum()),
            "noticias_com_frase_elegivel": int((p["n_frases_elegiveis"] > 0).sum()),
            "noticias_quase_duplicata": int(p["quase_duplicata"].astype(bool).sum()),
            "noticias_nome": int(((nt["FII"] == f) & (nt["nivel"] == "nome") & (nt["escopo"] == "principal")).sum()),
            "frases_elegiveis_noticias": int(((frases_not["FII"] == f) & frases_not["elegivel"]).sum()),
        })
    return pd.DataFrame(linhas)


def resumo_txt(r: dict) -> str:
    n, f, c6 = r["noticias"], r["fnet"], r["cd06"]
    l = [f"CD25 {REVISAO_SCRIPT} - vinculo aos 346 FIIs (FNET pelo CNPJ; noticias pelo codigo e, a parte, pelo nome)",
         f"Reproducao do sorteio do CD06: {'APROVADA' if c6['aprovada'] else 'REPROVADA'} | noticias {c6['noticias_populacao']}"
         f" (CD06 {c6['cd06_noticias_com_texto']}) | com frase elegivel {c6['noticias_elegiveis']} (CD06 {c6['cd06_noticias_elegiveis']})"
         f" | frases {c6['frases_elegiveis']} (CD06 {c6['cd06_frases_elegiveis']}) | sorteadas {c6['frases_sorteadas_reproduzidas']}"
         f" de {c6['frases_sorteadas']}",
         f"  falhas: {c6['falhas'] or 'nenhuma'}",
         f"  a retirada dos invisiveis muda as frases elegiveis de {c6['limpeza_muda_frases_elegiveis']['noticias']} noticias",
         f"FNET: {f['cont'].get('documentos')} documentos; {f['cont'].get('vinculos_emissor')} vinculos de emissor (CNPJ);"
         f" {f['cont'].get('documentos_sem_fii')} documentos sem FII; {f['cont'].get('unidades_emissor')} unidades ligadas ao emissor;"
         f" Z4a: {f['cont'].get('vinculos_citado')} pares documento-FII citado ({f['cont'].get('unidades_citado')} unidades, sem sentimento)",
         f"Noticias: {n['cont'].get('paginas')} paginas (principal {n['cont'].get('paginas_principal', 0)}, video "
         f"{n['cont'].get('paginas_video', 0)}, secundario {n['cont'].get('paginas_secundario', 0)})",
         f"  nivel 1 (codigo): {n['cont'].get('vinculos_codigo')} vinculos pagina-FII; {n['cont'].get('frases_elegiveis')} frases elegiveis",
         f"  nivel 2 (nome, fora da contagem): {n['cont'].get('vinculos_nome')} vinculos; nomes usados {r['nomes']['usados']},"
         f" excluidos por serem de mais de um fundo {r['nomes']['excluidos']}",
         f"  so depois de tirar os invisiveis: {n['so_depois_da_limpeza']['titulo']} codigos no titulo e"
         f" {n['so_depois_da_limpeza']['corpo']} no corpo; paginas com invisiveis {n['cont'].get('paginas_com_invisiveis', 0)}",
         f"  variantes (12, 13, 14) que nao ligam: {n['cont'].get('variantes', 0)}; fracionarios (F): {n['cont'].get('fracionarios', 0)};"
         f" codigos fora dos 346: {n['cont'].get('codigos_fora_u0', 0)}",
         f"  contagem principal (nivel 1, escopo principal, dentro da janela do painel, sem as {r['n_nao_noticia']} 'nao e noticia'):"
         f" {r['principal']['vinculos']} vinculos em {r['principal']['paginas']} paginas;"
         f" fora da janela do fundo (Z5a): {r['principal']['fora_janela_fii']}; quase duplicatas (S4b): {r['principal']['quase_duplicata']}",
         f"  relevancia (descritiva): codigo no titulo {r['principal']['no_titulo']}; no primeiro paragrafo {r['principal']['no_pp']};"
         f" 3 ou mais mencoes {r['principal']['mencoes3']}",
         f"  frases elegiveis com mais de um fundo: {r['principal']['frases_varios_fiis']} de {r['principal']['frases_elegiveis']}",
         f"Janelas dos fundos (Z5a): {r['janelas_abertas']} de 346 abertas para tras (primeira entrega antes de 01/07/2016)"]
    return "\n".join(l) + "\n"


def calcular(raiz: Path, frases_fnet: Optional[Path]) -> dict:
    ident = ler_identidade(raiz)
    say(f"FIIs: {len(ident['fiis'])}; nomes de fundo usados {len(ident['nome_para_fii'])}, excluidos "
        f"{len(ident['nomes_excluidos'])}; janelas abertas para tras {ident['janelas_abertas_para_tras']}")
    ent = ler_noticias(raiz)
    say(f"noticias na v5: {len(ent['meta'])}; 'nao e noticia' (S5) {len(ent['nao_noticia'])}; candidatas da S5 "
        f"{len(ent['candidatas'])}; quase duplicatas (S4b) {len(ent['duplicatas'])}")
    rn = vincular_noticias(ent, ident)
    c6 = conferir_cd06(raiz, rn, ent, ident)
    say(f"reproducao do sorteio do CD06: {'APROVADA' if c6['aprovada'] else 'REPROVADA'}"
        f" ({c6['noticias_elegiveis']} noticias e {c6['frases_elegiveis']} frases; sorteadas "
        f"{c6['frases_sorteadas_reproduzidas']} de {c6['frases_sorteadas']})")
    if not c6["aprovada"]:
        for x in c6["falhas"]:
            say("  -", x)
        raise Parada("a reproducao do sorteio do CD06 falhou; nada publicado", codigo=3)
    rf = vincular_fnet(raiz, ident, frases_fnet)
    docs = pd.DataFrame(rf["docs"] + rn["docs"], columns=COLS_DOC)
    fr_not = pd.DataFrame(rn["frases"], columns=[f.name for f in SCHEMA_FRASE_NOT])
    nt = docs[docs["fonte_tipo"] == "noticia"]
    pr = nt[(nt["nivel"] == "codigo") & (nt["escopo"] == "principal") & (nt["janela"] == "dentro")
            & ~nt["nao_e_noticia"].astype(bool)]
    fe = fr_not[fr_not["elegivel"]]
    fe_pr = fe[fe["url"].isin(set(pr["url"]))]
    res = {"ident": ident, "ent_sha": ent["sha"], "noticias": rn, "fnet": rf, "cd06": c6, "docs": docs,
           "n_nao_noticia": len(ent["nao_noticia"]),
           "frases_noticias": fr_not, "janelas_abertas": ident["janelas_abertas_para_tras"],
           "nomes": {"usados": len(ident["nome_para_fii"]), "excluidos": len(ident["nomes_excluidos"])},
           "principal": {"vinculos": len(pr), "paginas": int(pr["url"].nunique()),
                         "fora_janela_fii": int(pr["fora_janela_fii"].fillna(False).astype(bool).sum()),
                         "quase_duplicata": int(pr["quase_duplicata"].astype(bool).sum()),
                         "no_titulo": int(pr["no_titulo"].astype(bool).sum()),
                         "no_pp": int(pr["no_primeiro_paragrafo"].astype(bool).sum()),
                         "mencoes3": int((pr["n_mencoes"] >= 3).sum()),
                         "frases_elegiveis": int(len(fe_pr)),
                         "frases_varios_fiis": int((fe_pr["n_fiis_frase"] > 1).sum())}}
    res["por_fii"] = por_fii(docs, fr_not, ident["fiis"])
    return res


def tabela(df: pd.DataFrame, schema: pa.Schema) -> pa.Table:
    cols = {}
    for f in schema:
        v = df[f.name].tolist()
        v = [None if (x is None or (isinstance(x, float) and math.isnan(x))) else x for x in v]
        cols[f.name] = pa.array(v, type=f.type)
    return pa.table(cols, schema=schema)


def modo_vincular(a: argparse.Namespace) -> int:
    raiz = a.root.resolve()
    say(f"=== {VERSAO} (revisao {REVISAO_SCRIPT}) | vincular | {'GRAVACAO' if a.write else 'PREVIA (nada gravado)'} ===")
    if a.write and (raiz / SAIDA).exists():
        raise Parada(f"saida existente, sem sobrescrita: {raiz / SAIDA}")
    carregar_regras(raiz)
    tmpdir = Path(tempfile.mkdtemp(prefix=".cd25_fnet_", dir=raiz / R))
    try:
        frases_fnet = tmpdir / "cd25_frase_fii_fnet.parquet"
        res = calcular(raiz, frases_fnet)
        say(resumo_txt(res), end="")
        if not a.write:
            say("PREVIA OK: nada publicado.")
            return 0
        man = {"versao_metodologica": VERSAO, "revisao_script": REVISAO_SCRIPT, "gerado_utc": agora_utc(),
               "proposta": "claude/proposta_cd25_vinculo_fii_v1.md (Parte B; 'ok Z0a a Z8a' em 03/12/2026, 10h29)",
               "script_sha256": sha256_arquivo(Path(__file__).resolve()), "cd06_script_sha256": SHA_CD06,
               "entradas": {**res["ent_sha"], **res["fnet"]["sha"], "manifesto_cd03_v2": res["ident"]["sha_manifesto_cd03"],
                            "manifesto_cd01_v1": res["ident"]["sha_manifesto_cd01"]},
               "parametros": {"invisiveis_retirados": [f"U+{ord(c):04X}" for c in INVISIVEIS],
                              "regex_codigo": CD06.RE_CODIGO.pattern, "contexto_nome": RE_CONTEXTO.pattern,
                              "inicio_fnet_janela_aberta": INICIO_FNET.isoformat(),
                              "primeiro_paragrafo": "primeira linha nao vazia do corpo (sem invisiveis)",
                              "data_noticia": "data_publicacao_utc declarada (provisoria ate a datacao V1a)"},
               "contagens": {"noticias": res["noticias"]["cont"], "fnet": res["fnet"]["cont"],
                             "principal": res["principal"], "so_depois_da_limpeza": res["noticias"]["so_depois_da_limpeza"]},
               "reproducao_cd06": res["cd06"], "nomes_excluidos": res["ident"]["nomes_excluidos"],
               "situacao_vinculos": "detectado ate a V-N2 (P10)"}

        def escrever(tmp: Path) -> None:
            pq.write_table(tabela(res["docs"], SCHEMA_DOC), tmp / "cd25_documento_fii.parquet", compression="zstd")
            pq.write_table(tabela(res["frases_noticias"], SCHEMA_FRASE_NOT), tmp / "cd25_frase_fii_noticias.parquet",
                           compression="zstd")
            shutil.copy2(frases_fnet, tmp / "cd25_frase_fii_fnet.parquet")
            res["por_fii"].to_csv(tmp / "cd25_por_fii.csv", index=False, encoding="utf-8")
            (tmp / "cd25_resumo.txt").write_text(resumo_txt(res), encoding="utf-8")
            (tmp / "cd25_reproducao_cd06.json").write_bytes(json_bytes(res["cd06"]))
        destino = publicar(raiz, SAIDA, escrever, man, "cd25_manifesto.json")
        say("PUBLICADO EM:", destino)
        return 0
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


# ----------------------------------------------------------------- V-N2

def _ler_cd25(raiz: Path) -> tuple[Path, dict]:
    b = raiz / SAIDA
    man, _ = conferir_manifesto(b, ["cd25_documento_fii.parquet"], "cd25_manifesto.json")
    if man.get("versao_metodologica") != VERSAO or not (man.get("reproducao_cd06") or {}).get("aprovada"):
        raise Parada(f"{b} nao e uma publicacao valida do CD25")
    return b, man


def populacao_vn2(docs: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    nt = docs[(docs["fonte_tipo"] == "noticia") & (docs["escopo"] == "principal") & (docs["janela"] == "dentro")
              & ~docs["nao_e_noticia"].fillna(False).astype(bool) & ~docs["fora_janela_fii"].fillna(False).astype(bool)
              & ~docs["quase_duplicata"].fillna(False).astype(bool)]
    cod = nt[nt["nivel"] == "codigo"].sort_values(["url", "FII"]).reset_index(drop=True)
    nom = nt[nt["nivel"] == "nome"].sort_values(["url", "FII"]).reset_index(drop=True)
    return cod, nom


def sortear(raiz: Path, a: Optional[argparse.Namespace] = None) -> tuple[list[dict], list[dict], dict]:
    b, man = _ler_cd25(raiz)
    docs = pd.read_parquet(b / "cd25_documento_fii.parquet")
    cod, nom = populacao_vn2(docs)
    esc_c = sorted(random.Random(SEMENTE_VN2).sample(range(len(cod)), min(N_VN2, len(cod))))
    esc_n = sorted(random.Random(SEMENTE_VN2 * 10 + 1).sample(range(len(nom)), min(N_VN2_NOME, len(nom))))
    itens = [("codigo", cod.iloc[j]) for j in esc_c] + [("nome", nom.iloc[j]) for j in esc_n]
    ordem_pag = list(range(len(itens)))
    random.Random(SEMENTE_VN2 * 10 + 2).shuffle(ordem_pag)       # os dois estratos misturados na pagina
    carregar_regras(raiz)
    ident = ler_identidade(raiz)
    urls = sorted({r["url"] for _, r in itens})
    t = pq.read_table(raiz / V5 / "cd07b_textos.parquet", columns=["url", "titulo", "texto"],
                      filters=[("url", "in", urls)]) if urls else None
    tit = dict(zip(t.column("url").to_pylist(), t.column("titulo").to_pylist())) if t is not None else {}
    tex = dict(zip(t.column("url").to_pylist(), t.column("texto").to_pylist())) if t is not None else {}
    pagina, chave = [], []
    for pos, k in enumerate(ordem_pag, 1):
        estrato, r = itens[k]
        a = analisar_pagina(txt(tit.get(r["url"])), txt(tex.get(r["url"])), ident["fiis"], ident)
        us = a["unidades"]
        f = r["FII"]
        if estrato == "codigo":
            i = a["primeira"].get(f, -1)
            termo = f
        else:
            i = a["nomes"][f]["primeira"] if f in a["nomes"] else -1
            termo = a["nomes"][f]["termo"] if f in a["nomes"] else f
        frase = us[i]["texto"] if 0 <= i < len(us) else ""
        pagina.append({"ordem": pos, "estrato": estrato, "url": r["url"], "FII": f, "termo": termo,
                       "fonte": r["fonte"], "data": txt(r["data"])[:10], "titulo": a["titulo"],
                       "inicio": "\n".join(u["texto"] for u in us[:3]),
                       "antes": us[i - 1]["texto"] if i > 0 else "", "frase": frase,
                       "depois": us[i + 1]["texto"] if 0 <= i < len(us) - 1 else "",
                       "completo": "\n".join(u["texto"] for u in us), "nome_fii": ident["exibir"].get(f, [])[:2]})
        chave.append({"ordem": pos, "estrato": estrato, "url": r["url"], "fonte": r["fonte"], "FII": f,
                      "nivel": r["nivel"], "n_mencoes": int(r["n_mencoes"]), "no_titulo": bool(r["no_titulo"]),
                      "no_primeiro_paragrafo": bool(r["no_primeiro_paragrafo"]),
                      "n_frases_elegiveis": int(r["n_frases_elegiveis"]), "primeira_unidade": int(r["primeira_unidade"]),
                      "data": txt(r["data"])})
    info = {"populacoes": {"codigo": len(cod), "nome": len(nom)}, "sorteados": {"codigo": len(esc_c), "nome": len(esc_n)},
            "sementes": {"codigo": SEMENTE_VN2, "nome": SEMENTE_VN2 * 10 + 1, "ordem_pagina": SEMENTE_VN2 * 10 + 2},
            "manifesto_cd25": sha256_arquivo(b / "cd25_manifesto.json")}
    return pagina, chave, info


def nomes_de(ident: dict, f: str) -> set:
    return {n for n, ff in ident["nome_para_fii"].items() if ff == f}


def gerar_pagina(itens: list[dict], modelo: Path) -> str:
    js = json.dumps(itens, ensure_ascii=False).replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    tpl = modelo.read_text(encoding="utf-8")
    for marca in ("__DADOS__", "__TITULO_HTML__", "__ARQUIVO_JS__"):
        if marca not in tpl:
            raise Parada(f"modelo da pagina sem {marca}")
    return (tpl.replace("__TITULO_HTML__", html.escape("V-N2: o texto fala deste fundo?"))
            .replace("__ARQUIVO_JS__", json.dumps(ARQUIVO_ROTULADO)).replace("__DADOS__", js))


INSTRUCOES = """V-N2 - precisao do vinculo noticia-fundo (CD25 1.0.0)

Cada item mostra uma noticia (titulo, inicio do texto e a frase onde o fundo aparece, com o codigo ou o nome
destacado) e o fundo ligado a ela. Duas perguntas:

P1. Este texto fala deste fundo?  (criterio pre-registrado)
  CORRETO   o texto fala do fundo indicado, mesmo que de passagem (numa lista, numa tabela, num ranking)
  ERRADO    o codigo ou o nome nao se refere a este fundo (outro ativo, outra empresa, codigo de exemplo...)
  INCERTO   so em duvida real, com observacao; conta como nao correto
  Criterio: CORRETO >= 0,95 e limite inferior de Wilson >= 0,90, nos 200 vinculos por codigo.

P2. O fundo e o assunto principal da noticia?  (descritiva, fora do criterio)
  SIM       a noticia e sobre este fundo (ou sobre ele e mais um ou dois)
  NAO       o fundo aparece de passagem (resumo de varios fundos, lista, comparacao)
  INCERTO   so em duvida real

Os itens marcados como "nome" (30) sao vinculos pelo nome do fundo, sem o codigo: so descritivos.
Atalhos: 1 a 3 respondem a P1; 4 a 6 respondem a P2; setas mudam de item. O progresso fica salvo no navegador.
"""


def modo_sortear(a: argparse.Namespace) -> int:
    raiz = a.root.resolve()
    say(f"=== {VERSAO} | sortear-vn2 | {'GRAVACAO' if a.write else 'PREVIA'} ===")
    if a.write and (raiz / SAIDA_VN2).exists():
        raise Parada(f"saida existente, sem sobrescrita: {raiz / SAIDA_VN2}")
    pagina, chave, info = sortear(raiz, a)
    say(f"V-N2: populacao de {info['populacoes']['codigo']} vinculos por codigo; sorteados {info['sorteados']['codigo']}"
        f" (semente {SEMENTE_VN2}); por nome: populacao {info['populacoes']['nome']}, sorteados {info['sorteados']['nome']}")
    if not a.write:
        say("PREVIA OK: nada gravado.")
        return 0
    modelo = raiz / MODELO
    if not modelo.is_file():
        raise Parada(f"modelo da pagina nao encontrado: {modelo}")

    def escrever(tmp: Path) -> None:
        (tmp / "cd25_vn2_amostra.csv").write_bytes(csv_bytes(chave, CAMPOS_AMOSTRA))
        (tmp / "cd25_vn2_chave.csv").write_bytes(csv_bytes(chave, CAMPOS_CHAVE))
        (tmp / "cd25_vn2_instrucoes.txt").write_text(INSTRUCOES, encoding="utf-8")
        (tmp / "pagina_vn2.html").write_text(gerar_pagina(pagina, modelo), encoding="utf-8")
    man = {"etapa": "sortear-vn2", "revisao_script": REVISAO_SCRIPT, "gerado_utc": agora_utc(), "info": info,
           "modelo_sha256": sha256_arquivo(modelo), "criterio": {"p_min": CRIT_P, "wilson_inf_min": CRIT_WILSON,
                                                                "incerto": "conta como nao correto"},
           "so_no_wsl": ["pagina_vn2.html", "cd25_vn2_chave.csv"]}
    destino = publicar(raiz, SAIDA_VN2, escrever, man, "cd25_vn2_amostra_manifesto.json")
    say("GRAVADO EM:", destino)
    return 0


def ler_csv_rotulado(caminho: Path) -> list[dict]:
    dados = caminho.read_bytes()
    try:
        texto = dados.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = dados.decode("cp1252")
    primeira = texto.splitlines()[0] if texto else ""
    sep = max([",", ";", "\t"], key=lambda c: primeira.count(c))
    return [{(k or "").strip(): (v or "") for k, v in l.items()}
            for l in csv.DictReader(io.StringIO(texto, newline=""), delimiter=sep)]


def avaliar(rot: list[dict], chave: list[dict]) -> dict:
    por = {str(c["ordem"]): c for c in chave}
    if len(rot) != len(chave):
        raise Parada(f"o CSV rotulado tem {len(rot)} linhas; a amostra tem {len(chave)}")
    vistos = set()
    for r in rot:
        c = por.get(str(r.get("ordem", "")).strip())
        if c is None or c["url"] != r.get("url", "").strip() or c["FII"] != r.get("FII", "").strip() \
                or c["estrato"] != r.get("estrato", "").strip():
            raise Parada(f"item {r.get('ordem')} nao confere com a amostra (identificacao alterada)")
        if r.get("q1", "").strip() not in ROTULOS_Q1 or r.get("q2", "").strip() not in ROTULOS_Q2:
            raise Parada(f"item {r.get('ordem')} sem rotulo valido em P1 ou P2")
        vistos.add(str(r["ordem"]).strip())
    if len(vistos) != len(chave):
        raise Parada("ordem repetida no CSV rotulado")
    res: dict[str, Any] = {}
    for est in ("codigo", "nome"):
        rs = [r for r in rot if r["estrato"].strip() == est]
        k = sum(1 for r in rs if r["q1"].strip() == "CORRETO")
        lo, hi = wilson(k, len(rs))
        res[est] = {"n": len(rs), "corretos": k, "p": round(k / len(rs), 4) if rs else None, "wilson": [lo, hi],
                    "q1": dict(Counter(r["q1"].strip() for r in rs)), "q2": dict(Counter(r["q2"].strip() for r in rs))}
    c = res["codigo"]
    c["aprovado"] = bool(c["n"] and c["p"] >= CRIT_P and c["wilson"][0] >= CRIT_WILSON)
    # P2 x proxy de relevancia (descritivo, so nos vinculos por codigo com P2 SIM ou NAO)
    tab = Counter()
    for r in rot:
        if r["estrato"].strip() != "codigo" or r["q2"].strip() == "INCERTO":
            continue
        ch = por[str(r["ordem"]).strip()]
        prox = str(ch["no_titulo"]).lower() == "true" or str(ch["no_primeiro_paragrafo"]).lower() == "true"
        m3 = int(ch["n_mencoes"]) >= 3
        tab[("proxy_titulo_pp", prox, r["q2"].strip())] += 1
        tab[("tres_mencoes", m3, r["q2"].strip())] += 1
    rel = {}
    for regra in ("proxy_titulo_pp", "tres_mencoes"):
        vp, fp = tab[(regra, True, "SIM")], tab[(regra, True, "NAO")]
        fn, vn = tab[(regra, False, "SIM")], tab[(regra, False, "NAO")]
        rel[regra] = {"vp": vp, "fp": fp, "fn": fn, "vn": vn,
                      "precisao": round(vp / (vp + fp), 4) if vp + fp else None,
                      "cobertura": round(vp / (vp + fn), 4) if vp + fn else None}
    res["relevancia_p2"] = rel
    return res


def texto_avaliacao(r: dict) -> str:
    c, n = r["codigo"], r["nome"]
    return (f"V-N2 (CD25 {REVISAO_SCRIPT})\n"
            f"Codigo: CORRETO {c['corretos']} de {c['n']} ({c['p']}; Wilson {c['wilson'][0]} a {c['wilson'][1]}) | "
            f"P1 {c['q1']} | criterio p >= {CRIT_P} e Wilson inferior >= {CRIT_WILSON} -> "
            f"{'APROVADA' if c['aprovado'] else 'REPROVADA'}\n"
            f"Nome (descritivo): CORRETO {n['corretos']} de {n['n']} ({n['p']}; Wilson {n['wilson'][0]} a {n['wilson'][1]}) | P1 {n['q1']}\n"
            f"P2 (assunto principal, descritivo): codigo {c['q2']} | nome {n['q2']}\n"
            f"Proxy de relevancia x P2 (codigo; sem INCERTO): {json.dumps(r['relevancia_p2'], ensure_ascii=False)}\n")


def modo_avaliar(a: argparse.Namespace) -> int:
    raiz = a.root.resolve()
    if not a.rotulos:
        raise Parada("informe --rotulos <csv rotulado>")
    am = raiz / SAIDA_VN2
    man, _ = conferir_manifesto(am, ["cd25_vn2_amostra.csv", "cd25_vn2_chave.csv"], "cd25_vn2_amostra_manifesto.json")
    chave = ler_csv(am / "cd25_vn2_chave.csv")
    caminho = Path(a.rotulos)
    if not caminho.is_file():
        raise Parada(f"CSV rotulado nao encontrado: {caminho}")
    res = avaliar(ler_csv_rotulado(caminho), chave)
    t = texto_avaliacao(res)
    say(t, end="")
    if not a.write:
        say("PREVIA: nada gravado.")
        return 0
    if (raiz / SAIDA_VN2_AVAL).exists():
        raise Parada(f"saida existente, sem sobrescrita: {raiz / SAIDA_VN2_AVAL}")

    def escrever(tmp: Path) -> None:
        (tmp / ARQUIVO_ROTULADO).write_bytes(caminho.read_bytes())
        (tmp / "cd25_vn2_avaliacao.json").write_bytes(json_bytes(res))
        (tmp / "cd25_vn2_avaliacao_resumo.txt").write_text(t, encoding="utf-8")
    m = {"etapa": "avaliar-vn2", "revisao_script": REVISAO_SCRIPT, "gerado_utc": agora_utc(),
         "amostra_manifesto": sha256_arquivo(am / "cd25_vn2_amostra_manifesto.json"),
         "rotulos_sha256": sha256_arquivo(caminho), "aprovado": res["codigo"]["aprovado"],
         "observacoes_so_no_wsl": True}
    destino = publicar(raiz, SAIDA_VN2_AVAL, escrever, m, "cd25_vn2_manifesto.json")
    say("GRAVADO EM:", destino)
    return 0


# ----------------------------------------------------------------- self-test

def _codigos_teste() -> list[str]:
    especiais = ["AAAA11", "BBBB11", "CCCC11", "DDDD11", "EEEE11", "GGGG11", "HHHH11"]
    out, k = list(especiais), 0
    while len(out) < 346:
        a, b, c = k // 676 % 26, k // 26 % 26, k % 26
        cod = "Q" + chr(65 + a) + chr(65 + b) + chr(65 + c) + "11"
        k += 1
        if cod not in out:
            out.append(cod)
    return out


def _manif(pasta: Path, nome: str, arquivos: list[str], extra: Optional[dict] = None) -> str:
    m = dict(extra or {})
    m["outputs_sha256"] = {a: sha256_arquivo(pasta / a) for a in arquivos}
    (pasta / nome).write_bytes(json_bytes(m))
    return sha256_arquivo(pasta / nome)


def _escrever_csv(p: Path, linhas: list[dict], campos: list[str]) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(csv_bytes(linhas, campos))


NOTICIAS_TESTE = [
    # (url, fonte, escopo, janela, data, titulo, texto)
    ("https://a.com/1", "fa", "principal", "dentro", "2023-05-02T10:00:00+00:00", "BBBB11 anuncia dividendos",
     "O fundo AAAA11 anunciou o pagamento de rendimentos aos cotistas neste mes de maio.\n"
     "O BBBB11 manteve a ocupacao alta, segundo a gestora do fundo, no periodo de abril.\n"
     "Os fundos AAAA11 e BBBB11 subiram mais de dois por cento na bolsa nesta sessao de hoje.\n"
     "Tabela: AAAA11 1,2 BBBB11 0,9\n"
     "O FII Alfa tambem divulgou o relatorio gerencial completo do mes passado."),
    ("https://a.com/2", "fa", "principal", "dentro", "2023-05-03T10:00:00+00:00", "Mercado imobiliario",
     "Os papeis XAAAA11 e AAAA11X e aaaa11 nao sao codigos validos de fundos imobiliarios aqui.\n"
     "O recibo AAAA12, a subscricao AAAA13 e a fracao AAAA11F tambem nao ligam ao fundo listado.\n"
     "O codigo ZZZZ11 nao pertence aos fundos do universo estudado neste trabalho academico."),
    ("https://a.com/3", "fb", "principal", "dentro", "2023-05-04T10:00:00+00:00", "Noticia com CC​CC11 no titulo",
     "O fundo CC​CC11 divulgou o relatorio gerencial do mes com resultado acima do esperado."),
    ("https://a.com/4", "fb", "principal", "dentro", "2021-01-10T10:00:00+00:00", "DDDD11 antes da estreia",
     "O DDDD11 ainda nao existia quando esta noticia foi publicada, segundo o cadastro do fundo."),
    ("https://a.com/5", "fb", "principal", "dentro", "2023-01-10T10:00:00+00:00", "EEEE11 depois do fim",
     "O EEEE11 foi liquidado antes desta noticia, que fala do fundo depois da ultima entrega."),
    ("https://a.com/6", "fc", "principal", "dentro", "2015-03-10T10:00:00+00:00", "AAAA11 antigo",
     "O AAAA11 ja existia antes do FNET e esta noticia antiga fala do fundo normalmente."),
    ("https://a.com/7", "fc", "principal", "dentro", "2023-06-01T10:00:00+00:00", "Fundo de logistica",
     "O fundo Beta Logistica concluiu a venda de um galpao em Cajamar neste mes de junho.\n"
     "A Beta Logistica tambem comprou outro imovel em Extrema no mesmo periodo do ano.\n"
     "O fundo Gama Renda distribuiu rendimentos acima da media do setor no mes passado.\n"
     "O fundo imobiliário Delta Renda Urbana fechou contrato de locacao com nova inquilina."),
    ("https://a.com/8", "fc", "principal", "dentro", "2023-06-02T10:00:00+00:00", "Casca",
     "Conteudo exclusivo para assinantes do clube do portal sobre o GGGG11 e outros fundos."),
    ("https://a.com/9", "fc", "principal", "dentro", "2023-06-03T10:00:00+00:00", "Copia",
     "O fundo HHHH11 anunciou a aquisicao de um novo edificio corporativo em Sao Paulo."),
    ("https://a.com/10", "fc", "video", "dentro", "2023-06-04T10:00:00+00:00", "Video",
     "Neste video falamos do fundo HHHH11 e da sua carteira de imoveis corporativos atual."),
    ("https://a.com/11", "fa", "principal", "depois", "2026-09-01T10:00:00+00:00", "Depois da janela",
     "O fundo AAAA11 anunciou novos rendimentos depois do fim da janela do painel do estudo."),
    ("https://a.com/12", "fa", "principal", "dentro", "2023-07-01T10:00:00+00:00", "Candidata da S5",
     "O fundo BBBB11 aparece nesta pagina candidata da S5 que foi rotulada como noticia normal."),
]


def _sintetico(raiz: Path, fonte_scripts: Path) -> dict:
    for d in ("scripts", V5, CASCA_CAND, CASCA_V1, DUP_V2, CD03, CD01, CD04, CD05V3, CD06N):
        (raiz / d).mkdir(parents=True, exist_ok=True)
    shutil.copy2(fonte_scripts["cd06"], raiz / CD06_SCRIPT)
    shutil.copy2(fonte_scripts["cd05"], raiz / CD05_SCRIPT)
    cods = _codigos_teste()
    nomes = {"AAAA11": ("FII ALFA", "ALFA FUNDO DE INVESTIMENTO IMOBILIARIO"),
             "BBBB11": ("FII BETA LOG", "BETA LOGISTICA FUNDO DE INVESTIMENTO IMOBILIARIO"),
             "DDDD11": ("FII DELTA", "DELTA RENDA FII"), "EEEE11": ("FII DELTA URB", "DELTA RENDA URBANA FII"),
             "GGGG11": ("FII GAMA", "GAMA FUNDO IMOBILIARIO"), "HHHH11": ("FII GAMA2", "GAMA FUNDO IMOBILIARIO")}
    ident = []
    for c in cods:
        pr, fu = nomes.get(c, (f"FII {c[:4]}", f"{c[:4]} FUNDO DE INVESTIMENTO IMOBILIARIO"))
        ini = {"DDDD11": "2022-03-01T12:00:00+00:00", "AAAA11": "2016-06-14T12:00:00+00:00"}.get(c, "2018-01-10T12:00:00+00:00")
        fim = {"EEEE11": "2020-12-01T12:00:00+00:00"}.get(c, "2026-11-10T12:00:00+00:00")
        ident.append({"FII": c, "cnpj": "x", "pregao_dominante": pr, "pregoes_mais_frequentes": json.dumps({pr: 1}),
                      "fundo_dominante": fu, "fundos_mais_frequentes": json.dumps({fu: 1}),
                      "primeira_entrega_utc": ini, "ultima_entrega_utc": fim})
    campos_id = ["FII", "cnpj", "pregao_dominante", "pregoes_mais_frequentes", "fundo_dominante",
                 "fundos_mais_frequentes", "primeira_entrega_utc", "ultima_entrega_utc"]
    _escrever_csv(raiz / CD03 / "cd03_identidade.csv", ident, campos_id)
    sha3 = _manif(raiz / CD03, "cd03_manifesto.json", ["cd03_identidade.csv"])
    pd.DataFrame({"FII": ["BBBB11", "GGGG11", "HHHH11", "DDDD11", "EEEE11"],
                  "DNOME": ["Beta Logística", "Gama Renda", "Gama Renda", "Delta Renda", "Delta Renda Urbana"]}
                 ).to_parquet(raiz / CD01 / "cd01_denominacoes_fiis.parquet", index=False)
    _manif(raiz / CD01, "cd01_manifesto.json", ["cd01_denominacoes_fiis.parquet"])
    meta = [{"url": u, "fonte": f, "escopo": e, "janela": j, "data_publicacao_utc": d} for u, f, e, j, d, _, _ in NOTICIAS_TESTE]
    _escrever_csv(raiz / V5 / "cd07b_textos_meta.csv", meta, ["url", "fonte", "escopo", "janela", "data_publicacao_utc"])
    pd.DataFrame({"url": [x[0] for x in NOTICIAS_TESTE], "titulo": [x[5] for x in NOTICIAS_TESTE],
                  "texto": [x[6] for x in NOTICIAS_TESTE]}).to_parquet(raiz / V5 / "cd07b_textos.parquet", index=False)
    sha5 = _manif(raiz / V5, "cd07b_textos_manifesto.json", ["cd07b_textos_meta.csv", "cd07b_textos.parquet"])
    _escrever_csv(raiz / CASCA_CAND / "cd07b_casca_grupos.csv",
                  [{"grupo": "G001", "url": "https://a.com/8"}, {"grupo": "G001", "url": "https://a.com/12"}], ["grupo", "url"])
    shacc = _manif(raiz / CASCA_CAND, "cd07b_casca_candidatos_manifesto.json", ["cd07b_casca_grupos.csv"])
    _escrever_csv(raiz / CASCA_V1 / "cd07b_casca_paginas.csv",
                  [{"url": "https://a.com/8", "nao_e_noticia": "1"}, {"url": "https://a.com/12", "nao_e_noticia": "0"}],
                  ["url", "nao_e_noticia"])
    _manif(raiz / CASCA_V1, "cd07b_casca_manifesto.json", ["cd07b_casca_paginas.csv"])
    _escrever_csv(raiz / DUP_V2 / "cd07b_dup_marcas.csv",
                  [{"url": u, "quase_duplicata": "1" if u == "https://a.com/9" else "0"} for u, *_ in NOTICIAS_TESTE],
                  ["url", "quase_duplicata"])
    _manif(raiz / DUP_V2, "cd07b_dup_manifesto.json", ["cd07b_dup_marcas.csv"], {"s4b_aprovada": True, "regra": "entre_fontes"})
    # FNET
    pd.DataFrame({"id": [1, 2, 2, 3], "FII": ["AAAA11", "BBBB11", "CCCC11", "AAAA11"]}
                 ).to_parquet(raiz / CD04 / "cd04_documento_fii.parquet", index=False)
    _manif(raiz / CD04, "cd04_manifesto.json", ["cd04_documento_fii.parquet"])
    sel = pd.DataFrame({"id": [1, 2, 3, 4], "fiis_doc": ["AAAA11", "BBBB11;CCCC11", "AAAA11", ""],
                        "categoria": ["Relatórios", "Fato Relevante", "Aviso aos Cotistas", "Fato Relevante"],
                        "tipo": ["Relatório Gerencial", "", "", ""], "grupo": ["G1", "G2", "G4", "G2"],
                        "uso": ["principal", "principal", "fora_sentimento", "principal"], "familia_id": [1, 2, 3, 4],
                        "available_at": ["2023-01-10T12:00:00+00:00"] * 4})
    sel.to_parquet(raiz / CD05V3 / "cd05_documentos_selecao.parquet", index=False)
    fr = pd.DataFrame({"id": [1, 1, 1, 2, 2, 3, 4], "ordem": [1, 2, 3, 1, 2, 1, 1],
                       "uso": ["principal"] * 5 + ["fora_sentimento", "principal"],
                       "narrativa": [True, True, False, True, True, True, True],
                       "texto": ["O fundo manteve a distribuicao mensal aos cotistas no periodo.",
                                 "A carteira tem cotas do CCCC11 e do QAAA11, alem do proprio AAAA11.",
                                 "Tabela 1", "Os fundos BBBB11 e CCCC11 firmaram contrato conjunto.",
                                 "Sem codigo nenhum nesta frase do documento conjunto.", "Aviso de rendimento do QAAB11.",
                                 "Documento sem FII que cita o QAAC11."]})
    fr.to_parquet(raiz / CD05V3 / "cd05_frases.parquet", index=False)
    _manif(raiz / CD05V3, "cd05_manifesto.json", ["cd05_documentos_selecao.parquet", "cd05_frases.parquet"],
           {"versao_metodologica": "CD05_v3", "ve0": {"aprovado": True}})
    return {"sha5": sha5, "shacc": shacc, "sha3": sha3, "cods": cods}


def _publicar_cd06_teste(raiz: Path, info: dict, mexer: Optional[str] = None) -> None:
    """Publicacao do CD06 de teste, feita com as funcoes do proprio CD06 (populacao N1a, regra N2/N3a)."""
    fiis = set(info["cods"])
    meta = ler_csv(raiz / V5 / "cd07b_textos_meta.csv")
    cand = {r["url"] for r in ler_csv(raiz / CASCA_CAND / "cd07b_casca_grupos.csv")}
    t = pq.read_table(raiz / V5 / "cd07b_textos.parquet", columns=["url", "texto"]).to_pydict()
    tex = dict(zip(t["url"], t["texto"]))
    pop = [r for r in meta if r["escopo"] == "principal" and r["janela"] == "dentro" and r["data_publicacao_utc"]
           and r["url"] not in cand]
    eleg = {}
    for r in pop:
        us = CD06.unidades(CD05, tex[r["url"]])
        eleg[r["url"]] = (us, [i for i, u in enumerate(us) if u["narrativa"] and CD06.codigos(u["texto"], fiis)])
    chave = []
    for u, (us, e) in sorted(eleg.items()):
        if e:
            chave.append({"url": u, "indice_unidade": e[0], "chave_frase": us[e[0]]["chave"], "k_i": len(e)})
    if mexer == "chave":
        chave[0]["chave_frase"] = 12345
    cont = {"noticias_com_texto": len(pop), "noticias_elegiveis": sum(1 for _, e in eleg.values() if e),
            "frases_elegiveis": sum(len(e) for _, e in eleg.values())}
    if mexer == "contagem":
        cont["frases_elegiveis"] += 1
    b6 = raiz / CD06N
    if b6.exists():
        shutil.rmtree(b6)
    b6.mkdir(parents=True)
    _escrever_csv(b6 / "cd06_noticias_chave.csv", chave, ["url", "indice_unidade", "chave_frase", "k_i"])
    _manif(b6, "cd06_noticias_manifesto.json", ["cd06_noticias_chave.csv"],
           {"contagens": cont, "entradas": {"manifesto_v5": info["sha5"], "manifesto_casca": info["shacc"],
                                            "manifesto_cd03": info["sha3"]}})


def _modelo_teste() -> str:
    return ("<!doctype html><html><head><title>__TITULO_HTML__</title></head><body><script>\n"
            "const DADOS = __DADOS__;\nconst ARQUIVO = __ARQUIVO_JS__;\nconsole.log(DADOS.length, ARQUIVO);\n</script></body></html>\n")


def self_test(raiz_projeto: Path) -> int:
    import subprocess
    n = [0]

    def ok(c: bool, nome: str) -> None:
        if not c:
            raise AssertionError(nome)
        n[0] += 1
    aqui = Path(__file__).resolve().parent
    fontes = {}
    for chave_f, nome, sha in (("cd06", "cd06_noticias.py", SHA_CD06),
                               ("cd05", "cd05_selecionar_segmentar_fnet.py", None)):
        cand = [raiz_projeto / "scripts" / nome, aqui / nome]
        achado = next((c for c in cand if c.is_file() and (sha is None or sha256_arquivo(c) == sha)), None)
        if achado is None:
            raise Parada(f"self-test: {nome} nao encontrado em scripts/")
        fontes[chave_f] = achado
    tmp = Path(tempfile.mkdtemp(prefix="cd25_selftest_"))
    try:
        raiz = tmp / "proj"
        info = _sintetico(raiz, fontes)
        carregar_regras(raiz)
        ok(CD05.REVISAO_SCRIPT == "2.1.0", "regras do CD05 2.1.0 carregadas pelo CD06")
        # normalizacao e nomes
        ok(normalizar("O Fundo Imobiliário  Beta-Logística!") == "o fundo imobiliario beta logistica", "normalizacao")
        ok(normalizar_com_mapa("Ação São")[0] == normalizar("Ação São"), "normalizacao com e sem mapa iguais")
        ok(termo_original("O fundo Beta Logística cresceu", "beta logistica") == "Beta Logística", "termo original")
        ok(limpar("CC​CC11­") == "CCCC11", "retirada dos invisiveis")
        ident = ler_identidade(raiz)
        ok(len(ident["fiis"]) == 346 and "gama renda" in ident["nomes_excluidos"]
           and "gama fundo imobiliario" in ident["nomes_excluidos"], "nomes de mais de um fundo excluidos")
        ok(achar_nomes("o fundo delta renda urbana fechou", ident["indice_nomes"]) == ["delta renda urbana"],
           "nome mais longo primeiro")
        ok(ident["janela"]["AAAA11"][0] is None and ident["janela"]["DDDD11"][0] is not None,
           "janela aberta para tras so para quem estreou no inicio do FNET")
        _publicar_cd06_teste(raiz, info)
        # vincular (previa e gravacao)
        def rodar(argv: list[str]) -> tuple[int, str]:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = main(argv)
            return rc, buf.getvalue()
        rc, saida = rodar(["vincular", "--root", str(raiz)])
        ok(rc == 0 and "PREVIA OK" in saida and not (raiz / SAIDA).exists(), "vincular: previa sem gravar")
        ok("Reproducao do sorteio do CD06: APROVADA" in saida, "reproducao do CD06 aprovada")
        rc, saida = rodar(["vincular", "--root", str(raiz), "--write"])
        ok(rc == 0 and (raiz / SAIDA / "cd25_manifesto.json").is_file(), "vincular: gravacao")
        rc, saida = rodar(["vincular", "--root", str(raiz), "--write"])
        ok(rc == 2 and "noticias na v5" not in saida, "vincular sem sobrescrita: para antes de ler as entradas")
        docs = pd.read_parquet(raiz / SAIDA / "cd25_documento_fii.parquet")
        fn = pd.read_parquet(raiz / SAIDA / "cd25_frase_fii_noticias.parquet")
        ff = pd.read_parquet(raiz / SAIDA / "cd25_frase_fii_fnet.parquet")
        nt = docs[docs["fonte_tipo"] == "noticia"]

        def lig(url: str, nivel: str = "codigo") -> dict:
            d = nt[(nt["url"] == url) & (nt["nivel"] == nivel)]
            return {r.FII: r for r in d.itertuples(index=False)}
        l1 = lig("https://a.com/1")
        ok(set(l1) == {"AAAA11", "BBBB11"}, "codigos ligados na noticia 1")
        ok(bool(l1["BBBB11"].no_titulo) and not bool(l1["AAAA11"].no_titulo), "codigo no titulo")
        ok(bool(l1["AAAA11"].no_primeiro_paragrafo) and not bool(l1["BBBB11"].no_primeiro_paragrafo), "primeiro paragrafo")
        ok(int(l1["AAAA11"].n_mencoes) == 3 and int(l1["BBBB11"].n_mencoes) == 4, "numero de mencoes (titulo e corpo)")
        f1 = fn[(fn["url"] == "https://a.com/1") & fn["elegivel"]]
        ok(sorted(f1.loc[f1["FII"] == "AAAA11", "indice_unidade"].tolist()) == [0, 2], "frases elegiveis do AAAA11")
        ok(int(f1.loc[(f1["indice_unidade"] == 2), "n_fiis_frase"].iloc[0]) == 2, "frase com dois fundos")
        ok(int(l1["AAAA11"].n_frases_elegiveis) == 2, "frases elegiveis por vinculo")
        ok(not lig("https://a.com/2"), "dentro de palavra, minusculas, variantes, fracionario e fora dos 346 nao ligam")
        man = json.loads((raiz / SAIDA / "cd25_manifesto.json").read_text(encoding="utf-8"))
        cn = man["contagens"]["noticias"]
        ok(cn["variantes"] == 2 and cn["fracionarios"] == 1 and cn["codigos_fora_u0"] >= 1, "variantes, fracionario e fora do U0 contados")
        l3 = lig("https://a.com/3")
        ok(set(l3) == {"CCCC11"} and bool(l3["CCCC11"].no_titulo), "codigo com invisivel no meio liga depois da limpeza")
        ok(man["contagens"]["so_depois_da_limpeza"] == {"titulo": 1, "corpo": 1}, "so depois da limpeza: titulo e corpo")
        ok(bool(lig("https://a.com/4")["DDDD11"].fora_janela_fii), "antes da estreia do fundo: fora da janela")
        ok(bool(lig("https://a.com/5")["EEEE11"].fora_janela_fii), "depois da ultima entrega: fora da janela")
        ok(not bool(lig("https://a.com/6")["AAAA11"].fora_janela_fii), "janela aberta para tras")
        l7n = lig("https://a.com/7", "nome")
        ok(set(l7n) == {"BBBB11", "EEEE11"}, "nomes: com contexto, sem ambiguos, o mais longo primeiro")
        ok(int(l7n["BBBB11"].n_mencoes) == 1 and int(l7n["BBBB11"].primeira_unidade) == 0, "nome sem contexto nao liga")
        ok(not lig("https://a.com/7"), "pagina so com nomes nao tem vinculo de codigo")
        ok(not lig("https://a.com/1", "nome"), "fundo ligado pelo codigo nao ganha vinculo por nome")
        ok(bool(lig("https://a.com/8")["GGGG11"].nao_e_noticia) and bool(lig("https://a.com/8")["GGGG11"].casca_candidata),
           "S5 registrada")
        ok(bool(lig("https://a.com/9")["HHHH11"].quase_duplicata), "S4b registrada")
        ok(lig("https://a.com/10")["HHHH11"].escopo == "video", "escopo video ligado e registrado")
        ok(lig("https://a.com/11")["AAAA11"].janela == "depois", "janela do painel registrada")
        rep = man["reproducao_cd06"]
        ok(rep["noticias_populacao"] == 8 and rep["aprovada"], "populacao do CD06: principal, dentro, com data, sem candidatas")
        # FNET
        fdocs = docs[docs["fonte_tipo"] == "fnet"]
        em = fdocs[fdocs["papel"] == "emissor"]
        ok(sorted(zip(em["id_fnet"], em["FII"])) == [(1, "AAAA11"), (2, "BBBB11"), (2, "CCCC11"), (3, "AAAA11")],
           "FNET: documento -> FII pelo CNPJ, documento conjunto com dois fundos")
        ci = fdocs[fdocs["papel"] == "citado"]
        ok(sorted(zip(ci["id_fnet"], ci["FII"])) == [(1, "CCCC11"), (1, "QAAA11"), (3, "QAAB11"), (4, "QAAC11")],
           "Z4a: FIIs citados registrados (o emissor nao conta como citado)")
        fe = ff[ff["papel"] == "emissor"]
        ok(sorted(zip(fe["id_fnet"], fe["ordem"], fe["FII"])) ==
           [(1, 1, "AAAA11"), (1, 2, "AAAA11"), (1, 3, "AAAA11"), (2, 1, "BBBB11"), (2, 1, "CCCC11"),
            (2, 2, "BBBB11"), (2, 2, "CCCC11")], "FNET: unidades ligadas ao emissor (G4 fora; documento sem FII fora)")
        fc = ff[ff["papel"] == "citado"]
        ok(set(fc["uso"]) == {"sem_sentimento"} and sorted(zip(fc["id_fnet"], fc["ordem"], fc["FII"])) ==
           [(1, 2, "CCCC11"), (1, 2, "QAAA11"), (4, 1, "QAAC11")], "Z4a nas unidades: sem sentimento")
        porf = pd.read_csv(raiz / SAIDA / "cd25_por_fii.csv")
        ok(len(porf) == 346 and int(porf.loc[porf["FII"] == "AAAA11", "fnet_documentos_principal"].iloc[0]) == 1,
           "tabela por fundo")
        # travas
        def copia(nome: str) -> Path:
            d = tmp / nome
            shutil.copytree(raiz, d)
            shutil.rmtree(d / SAIDA)
            return d
        r1 = copia("cd06_chave")
        _publicar_cd06_teste(r1, info, mexer="chave")
        rc, saida = rodar(["vincular", "--root", str(r1)])
        ok(rc == 3 and "nao se reproduzem" in saida, "reproducao do CD06: frase sorteada diferente para")
        r2 = copia("cd06_contagem")
        _publicar_cd06_teste(r2, info, mexer="contagem")
        ok(rodar(["vincular", "--root", str(r2)])[0] == 3, "reproducao do CD06: contagem diferente para")
        r3 = copia("cd04_diverge")
        pd.DataFrame({"id": [1, 2, 3], "FII": ["AAAA11", "BBBB11", "AAAA11"]}).to_parquet(
            r3 / CD04 / "cd04_documento_fii.parquet", index=False)
        _manif(r3 / CD04, "cd04_manifesto.json", ["cd04_documento_fii.parquet"])
        ok(rodar(["vincular", "--root", str(r3)])[0] == 3, "CNPJ (cd04) e cd05_v3 discordando: para")
        r4 = copia("cd06_alterado")
        with (r4 / CD06_SCRIPT).open("a") as fh:
            fh.write("\n# x\n")
        ok(rodar(["vincular", "--root", str(r4)])[0] == 2, "cd06_noticias.py com outro sha256: para")
        r5 = copia("sem_ve0")
        _manif(r5 / CD05V3, "cd05_manifesto.json", ["cd05_documentos_selecao.parquet", "cd05_frases.parquet"],
               {"versao_metodologica": "CD05_v3", "ve0": {"aprovado": False}})
        ok(rodar(["vincular", "--root", str(r5)])[0] == 2, "cd05_v3 sem V-E0 aprovada: para")
        # V-N2
        rc, saida = rodar(["sortear-vn2", "--root", str(raiz)])
        ok(rc == 0 and not (raiz / SAIDA_VN2).exists(), "sortear-vn2: previa")
        p1, c1, i1 = sortear(raiz)
        p2, c2, i2 = sortear(raiz)
        ok(c1 == c2 and p1 == p2, "sorteio reprodutivel")
        esperado_cod = {("https://a.com/1", "AAAA11"), ("https://a.com/1", "BBBB11"), ("https://a.com/3", "CCCC11"),
                        ("https://a.com/6", "AAAA11"), ("https://a.com/12", "BBBB11")}
        ok({(c["url"], c["FII"]) for c in c1 if c["estrato"] == "codigo"} == esperado_cod,
           "populacao da V-N2: principal, dentro, sem S5, dentro da janela do fundo, sem S4b")
        ok({(c["url"], c["FII"]) for c in c1 if c["estrato"] == "nome"} ==
           {("https://a.com/7", "BBBB11")}, "estrato de nomes (o EEEE11 esta fora da janela do fundo)")
        it = {(p["url"], p["FII"]): p for p in p1}
        ok(it[("https://a.com/1", "AAAA11")]["frase"].startswith("O fundo AAAA11") and
           it[("https://a.com/7", "BBBB11")]["termo"] == "Beta Logistica", "pagina: frase e termo destacado")
        modelo_real = next((m for m in (aqui / "modelo_cd25_vn2.html", raiz_projeto / MODELO) if m.is_file()), None)
        (raiz / MODELO).write_text(modelo_real.read_text(encoding="utf-8") if modelo_real else _modelo_teste(), encoding="utf-8")
        ok(rodar(["sortear-vn2", "--root", str(raiz), "--write"])[0] == 0, "sortear-vn2: gravacao")
        pag = (raiz / SAIDA_VN2 / "pagina_vn2.html").read_text(encoding="utf-8")
        ok("__DADOS__" not in pag and ARQUIVO_ROTULADO in pag, "pagina gerada")
        node = shutil.which("node")
        if node:
            js = pag[pag.index("<script>") + 8: pag.rindex("</script>")]
            pj = tmp / "p.js"
            pj.write_text(js, encoding="utf-8")
            ok(subprocess.run([node, "--check", str(pj)], capture_output=True).returncode == 0, "pagina: node --check")
        amostra = ler_csv(raiz / SAIDA_VN2 / "cd25_vn2_chave.csv")

        def rot(q1: str, mexer: Optional[dict] = None) -> Path:
            ls = [{"ordem": c["ordem"], "estrato": c["estrato"], "url": c["url"], "FII": c["FII"], "q1": q1, "q2": "SIM",
                   "observacao": ""} for c in amostra]
            if mexer:
                ls[0].update(mexer)
            pth = tmp / f"rot_{q1}_{len(mexer or {})}.csv"
            pth.write_bytes(csv_bytes(ls, CAMPOS_ROTULADO))
            return pth
        rc, saida = rodar(["avaliar-vn2", "--root", str(raiz), "--rotulos", str(rot("CORRETO"))])
        ok(rc == 0 and "PREVIA" in saida and not (raiz / SAIDA_VN2_AVAL).exists(), "avaliar-vn2: previa")
        for mexer, nome in (({"q1": "TALVEZ"}, "rotulo invalido"), ({"FII": "ZZZZ11"}, "identificacao alterada")):
            rc, _ = rodar(["avaliar-vn2", "--root", str(raiz), "--rotulos", str(rot("CORRETO", mexer))])
            ok(rc == 2, nome + " recusado")
        ok(rodar(["avaliar-vn2", "--root", str(raiz), "--rotulos", str(rot("CORRETO")), "--write"])[0] == 0, "avaliar: gravacao")
        ok(rodar(["avaliar-vn2", "--root", str(raiz), "--rotulos", str(rot("CORRETO")), "--write"])[0] == 2,
           "avaliar sem sobrescrita")
        # fronteira do criterio, com 200 itens
        ch = [{"ordem": str(k), "estrato": "codigo", "url": f"u{k}", "FII": "AAAA11", "n_mencoes": "1",
               "no_titulo": "True" if k % 2 else "False", "no_primeiro_paragrafo": "False"} for k in range(1, 201)]
        for corretos, outro, esperado in ((190, "ERRADO", True), (189, "ERRADO", False), (190, "INCERTO", True),
                                          (189, "INCERTO", False)):
            rs = [{"ordem": c["ordem"], "estrato": "codigo", "url": c["url"], "FII": c["FII"],
                   "q1": "CORRETO" if int(c["ordem"]) <= corretos else outro, "q2": "SIM" if int(c["ordem"]) % 2 else "NAO"}
                  for c in ch]
            r = avaliar(rs, ch)
            ok(r["codigo"]["aprovado"] is esperado, f"criterio: {corretos} CORRETO de 200 ({outro} no resto)")
        r = avaliar(rs, ch)
        ok(r["relevancia_p2"]["proxy_titulo_pp"]["precisao"] == 1.0, "proxy de relevancia x P2")
        ok((CRIT_P, CRIT_WILSON, N_VN2, N_VN2_NOME, SEMENTE_VN2) == (0.95, 0.90, 200, 30, 20261221), "parametros aprovados")
        ok(not list((raiz / R).glob(".cd25_*")), "nenhuma pasta temporaria sobrando")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    say(f"{MARCA_TESTE}: APROVADO ({n[0]} verificacoes; {VERSAO} {REVISAO_SCRIPT}: codigo, invisiveis, variantes, janela do "
        f"fundo, nomes, S5, S4b, reproducao do CD06, FNET pelo CNPJ e Z4a, V-N2)")
    return 0


# ----------------------------------------------------------------- linha de comando

def argumentos(argv: Optional[list[str]] = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("modo", nargs="?", choices=["vincular", "sortear-vn2", "avaliar-vn2"])
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--rotulos", default=None)
    ap.add_argument("--log", default=None)
    return ap.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    global LOG
    a = argumentos(argv)
    if a.log:
        Path(a.log).parent.mkdir(parents=True, exist_ok=True)
        LOG = open(a.log, "a", encoding="utf-8")
    try:
        if a.self_test:
            return self_test(a.root.resolve())
        if a.modo == "vincular":
            return modo_vincular(a)
        if a.modo == "sortear-vn2":
            return modo_sortear(a)
        if a.modo == "avaliar-vn2":
            return modo_avaliar(a)
        say("informe o modo (vincular, sortear-vn2, avaliar-vn2) ou --self-test")
        return 2
    except Parada as e:
        say(f"\nPARE: {e}")
        return e.codigo
    finally:
        if LOG is not None:
            LOG.close()
            LOG = None


if __name__ == "__main__":
    sys.exit(main())
