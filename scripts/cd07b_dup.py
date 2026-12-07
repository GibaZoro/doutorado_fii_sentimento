#!/usr/bin/env python3
"""CD07b, item S: quase duplicatas entre noticias por 5-shingles, MinHash e LSH, so com o passado.

proposta_paralelo_vn3_copia_dup_v1.md, item S; "ok" do usuario em 01/12/2026, 10h18 (S1 + S2a); pre-registro N5.3.

Subcomandos (na raiz do projeto, no .venv_gilberto):
  calcular [--write] [--lote separado|comparar]
        5-shingles de palavras (NFKC, minusculas, digitos -> 0), MinHash com 128 funcoes, LSH com 32 faixas de 4 e
        Jaccard exato nos candidatos, separado por escopo (principal e video). Cada pagina so e comparada com as
        publicadas antes dela. Sem --write so mostra o resumo; com --write grava staging/cd07b_dup_calculo_v1 (sem texto).
  sortear [--write]
        auditoria cega S2a: ate 20 pares por faixa de semelhanca (0,3-0,5; 0,5-0,7; >= 0,7), do escopo principal;
        grava a amostra, a chave (so no WSL) e a pagina (com texto: so no WSL).
  avaliar --rotulos CSV [--write]
        precisao por faixa, limiar pela regra S2a (0,5; se falhar, 0,7) e marca de cada pagina com esse limiar.
  --self-test
        testes com corpus sintetico; o projeto real nao e tocado.

Revisao 1.1.0 (S4b; "ok S4b e S5" do usuario em 02/12/2026, 6h51; auditoria S2a de 01/12 sem limiar validado):
  --regra entre_fontes (nos tres subcomandos): uma pagina so e marcada como quase duplicata de uma pagina anterior de
  OUTRA fonte; edicoes de uma serie do mesmo site nunca sao marcadas. A tabela de pares continua com todos os pares.
  Como a regra saiu da auditoria S2a, ela tem auditoria cega nova e independente (S4b): semente 20261205, so pares
  entre fontes diferentes, sem nenhuma pagina que apareceu na auditoria S2a, 20 pares por faixa, o mesmo criterio.
  Pastas proprias: staging/cd07b_dup_calculo_v2, staging/cd07b_dup_auditoria_v2 e registry/cd07b_dup_v2.
  --regra todas (padrao) e a regra da 1.0.0, com as mesmas pastas e as mesmas saidas.

Regra do lote (S1): paginas publicadas no mesmo instante formam um lote. Com --lote separado (o texto aprovado), elas nao
sao comparadas entre si; os pares assim ficam registrados (mesmo_lote = 1), sem marca. Com --lote comparar, entram na
comparacao e a ordem dentro do lote e (fonte, url). Nao ha olhar para o futuro em nenhuma das duas: as paginas de um lote
ficam disponiveis no mesmo instante.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import itertools
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

VERSAO = "1.1.0"
ENTRADA_PADRAO = "data/text_corpus/staging/cd07b_textos_v4"
CALC = "data/text_corpus/staging/cd07b_dup_calculo_v1"
AUD = "data/text_corpus/staging/cd07b_dup_auditoria"
SAIDA = "data/text_corpus/registry/cd07b_dup_v1"
SHINGLE = 5
N_PERM = 128
BANDAS, LINHAS = 32, 4
PISO = 0.3                      # pares com Jaccard >= 0,3 ficam na tabela (base da faixa mais baixa da auditoria)
LIMIARES = (0.5, 0.7)
FAIXAS = (("0,3-0,5", 0.3, 0.5), ("0,5-0,7", 0.5, 0.7), (">=0,7", 0.7, 1.000001))
N_FAIXA = 20
CRITERIO = 0.90
SEMENTE_MINHASH = 20261201
SEMENTE_AUDITORIA = 20261203
P61 = (1 << 61) - 1
LOTES = ("separado", "comparar")
LOTE_PADRAO = "separado"
ESCOPO_AUDITORIA = "principal"
RESPOSTAS = ("sim", "nao", "incerto")
REGRAS = ("todas", "entre_fontes")
REGRA_PADRAO = "todas"
SEMENTE_S4B = 20261205
CONF = {
    "todas": {"calc": CALC, "aud": AUD, "saida": SAIDA, "semente": SEMENTE_AUDITORIA,
              "arquivo_rotulos": "cd07b_dup_rotulos.csv", "etapa": "S2a"},
    "entre_fontes": {"calc": "data/text_corpus/staging/cd07b_dup_calculo_v2",
                     "aud": "data/text_corpus/staging/cd07b_dup_auditoria_v2",
                     "saida": "data/text_corpus/registry/cd07b_dup_v2", "semente": SEMENTE_S4B,
                     "arquivo_rotulos": "cd07b_dup_s4b_rotulos.csv", "etapa": "S4b"},
}
RE_PALAVRA = re.compile(r"\w+", re.UNICODE)
RE_DIGITOS = re.compile(r"\d")


class Parada(Exception):
    """Para a execucao com codigo proprio (2 = entrada ou respostas invalidas)."""

    def __init__(self, msg: str, codigo: int = 2):
        super().__init__(msg)
        self.codigo = codigo


# ----------------------------------------------------------------- utilidades

def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def num(x: float, casas: int = 3) -> str:
    return f"{x:.{casas}f}".replace(".", ",")


def inteiro(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - m), min(1.0, c + m))


def csv_bytes(campos: list[str], linhas: list[dict]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=campos, lineterminator="\n")
    w.writeheader()
    for r in linhas:
        w.writerow({k: r.get(k, "") for k in campos})
    return buf.getvalue().encode("utf-8")


def gravar_pasta(pasta: Path, arquivos: dict[str, bytes], manifesto: dict, nome_manifesto: str) -> None:
    """Grava em pasta nova (nunca sobrescreve), com manifesto e sha256 de cada arquivo."""
    if pasta.exists():
        raise Parada(f"a pasta {pasta} ja existe; nada foi gravado", 2)
    tmp = pasta.with_name(pasta.name + ".tmp_gravando")
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    manifesto = dict(manifesto)
    manifesto["outputs_sha256"] = {nome: sha256_bytes(b) for nome, b in sorted(arquivos.items())}
    for nome, b in arquivos.items():
        (tmp / nome).write_bytes(b)
    (tmp / nome_manifesto).write_text(json.dumps(manifesto, ensure_ascii=False, indent=1, sort_keys=True),
                                              encoding="utf-8")
    tmp.rename(pasta)


MAN_CALC, MAN_AUD, MAN_SAIDA = "cd07b_dup_calculo_manifesto.json", "cd07b_dup_auditoria_manifesto.json", "cd07b_dup_manifesto.json"


class Progresso:
    """Arquivo JSON lido pelo roteiro para desenhar a barra (fase, feitos, total, tempo)."""

    PESOS = {"leitura": 0.05, "shingles": 0.40, "assinaturas": 0.25, "candidatos": 0.10, "jaccard": 0.15,
             "marcas": 0.05}

    def __init__(self, caminho: str | None):
        self.caminho = caminho
        self.t0 = time.time()
        self.ultimo = 0.0
        self.feito_fases = 0.0

    def __call__(self, fase: str, feitos: int, total: int, fim: bool = False) -> None:
        if not self.caminho:
            return
        agora = time.time()
        if not fim and feitos < total and agora - self.ultimo < 0.5:
            return
        self.ultimo = agora
        ordem = list(self.PESOS)
        antes = sum(self.PESOS[f] for f in ordem[:ordem.index(fase)])
        frac = antes + self.PESOS[fase] * (feitos / total if total else 1.0)
        dec = agora - self.t0
        eta = dec * (1 - frac) / frac if frac > 0.02 else None
        d = {"fase": fase, "fase_n": ordem.index(fase) + 1, "fases": len(ordem), "feitos": feitos, "total": total,
             "porcentagem": min(100, int(frac * 100)), "decorrido_s": round(dec, 1),
             "eta_s": None if (eta is None or fim) else round(eta, 1), "terminado": fim}
        tmp = self.caminho + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f)
        os.replace(tmp, self.caminho)


# ----------------------------------------------------------------- shingles, MinHash e LSH

def palavras(texto: str, digitos_para_zero: bool = True) -> list[str]:
    s = unicodedata.normalize("NFKC", texto or "").lower()
    if digitos_para_zero:
        s = RE_DIGITOS.sub("0", s)
    return RE_PALAVRA.findall(s)


def shingles(texto: str, digitos_para_zero: bool = True) -> list[str]:
    p = palavras(texto, digitos_para_zero)
    if not p:
        return []
    if len(p) < SHINGLE:
        return [" ".join(p)]
    return [" ".join(p[i:i + SHINGLE]) for i in range(len(p) - SHINGLE + 1)]


def hashes(texto: str, digitos_para_zero: bool = True) -> np.ndarray:
    """Conjunto de shingles como inteiros de 64 bits (blake2b), ordenados e sem repeticao."""
    sh = shingles(texto, digitos_para_zero)
    if not sh:
        return np.empty(0, dtype=np.uint64)
    h = np.fromiter((int.from_bytes(hashlib.blake2b(x.encode("utf-8"), digest_size=8).digest(), "little") for x in sh),
                    dtype=np.uint64, count=len(sh))
    return np.unique(h)


def parametros_minhash() -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(SEMENTE_MINHASH)
    a = rng.integers(1, P61, size=N_PERM, dtype=np.uint64)
    b = rng.integers(0, P61, size=N_PERM, dtype=np.uint64)
    return a, b


_P = np.uint64(P61)
_M32, _M29 = np.uint64(0xFFFFFFFF), np.uint64((1 << 29) - 1)


def _mod61(v: np.ndarray) -> np.ndarray:
    """v mod (2^61 - 1) para v < 2^64, sem estouro (2^61 = 1 no modulo)."""
    v = (v & _P) + (v >> np.uint64(61))
    return np.where(v >= _P, v - _P, v)


def assinatura(h: np.ndarray, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """MinHash: min de (a*x + b) mod (2^61 - 1), com a e b em toda a faixa e x = 32 bits baixos de cada shingle.
    O produto a*x e feito em duas partes (32 bits baixos e altos de a) para nao estourar 64 bits."""
    x = (h & _M32)[None, :]
    a_hi, a_lo = (a >> np.uint64(32))[:, None], (a & _M32)[:, None]
    baixo = _mod61(a_lo * x)                       # a_lo * x < 2^64
    y = a_hi * x                                   # < 2^61
    alto = _mod61((y >> np.uint64(29)) + ((y & _M29) << np.uint64(32)))   # y * 2^32 mod p
    v = _mod61(_mod61(baixo + alto) + b[:, None])
    return v.min(axis=1)


def jaccard(x: np.ndarray, y: np.ndarray) -> float:
    if x.size == 0 or y.size == 0:
        return 0.0
    inter = np.intersect1d(x, y, assume_unique=True).size
    return inter / (x.size + y.size - inter)


def prob_candidato(j: float) -> float:
    return 1 - (1 - j ** LINHAS) ** BANDAS


def candidatos(sig: np.ndarray, prog=None) -> tuple[set[tuple[int, int]], int]:
    """Pares (i, j), i < j, que caem no mesmo balde em pelo menos uma das 32 faixas."""
    pares: set[tuple[int, int]] = set()
    maior = 0
    for f in range(BANDAS):
        baldes: dict[bytes, list[int]] = {}
        bloco = np.ascontiguousarray(sig[:, f * LINHAS:(f + 1) * LINHAS])
        for i in range(bloco.shape[0]):
            baldes.setdefault(bloco[i].tobytes(), []).append(i)
        for ids in baldes.values():
            if len(ids) > 1:
                maior = max(maior, len(ids))
                pares.update(itertools.combinations(ids, 2))
        if prog:
            prog("candidatos", f + 1, BANDAS)
    return pares, maior


# ----------------------------------------------------------------- entrada

CAMPOS_META = ("url", "fonte", "janela", "escopo", "data_publicacao_utc")


def ler_data(s: str) -> datetime | None:
    s = (s or "").strip()
    if not s:
        return None
    d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(timezone.utc)


def carregar_entrada(entrada: Path, prog=None) -> tuple[list[dict], dict]:
    man_p = entrada / "cd07b_textos_manifesto.json"
    meta_p, parq_p = entrada / "cd07b_textos_meta.csv", entrada / "cd07b_textos.parquet"
    for p in (man_p, meta_p, parq_p):
        if not p.exists():
            raise Parada(f"arquivo de entrada nao encontrado: {p}")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    esperado = man.get("outputs_sha256", {})
    shas = {"meta": sha_arquivo(meta_p), "parquet": sha_arquivo(parq_p), "manifesto": sha_arquivo(man_p)}
    if esperado.get("cd07b_textos_meta.csv") != shas["meta"] or esperado.get("cd07b_textos.parquet") != shas["parquet"]:
        raise Parada("os sha256 da entrada nao conferem com o manifesto dela; nada foi calculado")
    janelas = set(man.get("janelas_no_corpus") or ["dentro"])
    import pyarrow.parquet as pq
    t = pq.read_table(parq_p, columns=["url", "texto"]).to_pydict()
    textos = dict(zip(t["url"], t["texto"]))
    docs: list[dict] = []
    fora = {"fora_da_janela": 0, "sem_data": 0}
    with open(meta_p, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        faltam = [c for c in CAMPOS_META if c not in (r.fieldnames or [])]
        if faltam:
            raise Parada(f"faltam colunas na tabela da entrada: {faltam}")
        for x in r:
            if x["janela"] not in janelas:
                fora["fora_da_janela"] += 1
                continue
            d = ler_data(x["data_publicacao_utc"])
            if d is None:
                fora["sem_data"] += 1
                continue
            docs.append({"url": x["url"], "fonte": x["fonte"], "escopo": x["escopo"] or "principal",
                         "data": d, "data_txt": d.strftime("%Y-%m-%dT%H:%M:%S+00:00"),
                         "texto": str(textos.get(x["url"]) or "")})
    if prog:
        prog("leitura", 1, 1)
    sem_texto_parquet = sum(1 for d in docs if d["url"] not in textos)
    info = {"pasta": str(entrada), "sha256": shas, "janelas": sorted(janelas), "paginas": len(docs),
            "urls_sem_texto_no_parquet": sem_texto_parquet, **fora}
    return docs, info


# ----------------------------------------------------------------- calcular

def chave_ordem(d: dict) -> tuple:
    return (d["data"], d["fonte"], d["url"])


def calcular(docs: list[dict], lote: str, prog=None, regra: str = REGRA_PADRAO) -> dict:
    """Pares com Jaccard >= PISO e marcas para cada limiar, por escopo. Nao le nem grava arquivos."""
    if lote not in LOTES:
        raise Parada(f"--lote invalido: {lote}")
    if regra not in REGRAS:
        raise Parada(f"--regra invalida: {regra}")
    a, b = parametros_minhash()
    n = len(docs)
    hs: list[np.ndarray] = [np.empty(0, dtype=np.uint64)] * n
    for i, d in enumerate(docs):
        hs[i] = hashes(d["texto"])
        if prog and i % 200 == 0:
            prog("shingles", i, n)
    if prog:
        prog("shingles", n, n)
    com = [i for i in range(n) if hs[i].size > 0]
    sig = np.zeros((n, N_PERM), dtype=np.uint64)
    for k, i in enumerate(com):
        sig[i] = assinatura(hs[i], a, b)
        if prog and k % 200 == 0:
            prog("assinaturas", k, len(com))
    if prog:
        prog("assinaturas", len(com), len(com))
    pares_brutos: list[tuple[int, int]] = []
    maior_balde = 0
    escopos = sorted({d["escopo"] for d in docs})
    for esc in escopos:
        ids = [i for i in com if docs[i]["escopo"] == esc]
        if len(ids) < 2:
            continue
        cand, maior = candidatos(sig[ids], prog)
        maior_balde = max(maior_balde, maior)
        pares_brutos.extend((ids[p], ids[q]) for p, q in cand)
    pares: list[dict] = []
    cache_dig: dict[int, np.ndarray] = {}
    total = len(pares_brutos)
    for k, (i, j) in enumerate(sorted(pares_brutos)):
        jac = jaccard(hs[i], hs[j])
        if prog and k % 2000 == 0:
            prog("jaccard", k, total)
        if jac < PISO:
            continue
        post, ant = (i, j) if chave_ordem(docs[i]) > chave_ordem(docs[j]) else (j, i)
        for x in (post, ant):
            if x not in cache_dig:
                cache_dig[x] = hashes(docs[x]["texto"], digitos_para_zero=False)
        pares.append({"a": post, "b": ant, "jaccard": jac, "jaccard_com_digitos": jaccard(cache_dig[post], cache_dig[ant]),
                      "mesmo_lote": docs[post]["data"] == docs[ant]["data"]})
    if prog:
        prog("jaccard", total, total)
    marcas = {}
    for lim in LIMIARES:
        marcas[lim] = marcar(docs, hs, pares, lim, lote, regra)
    if prog:
        prog("marcas", 1, 1, fim=True)
    return {"hs": hs, "pares": pares, "marcas": marcas, "n_candidatos": total, "maior_balde": maior_balde,
            "sem_texto": [i for i in range(n) if hs[i].size == 0], "lote": lote, "regra": regra}


def usavel(p: dict, lote: str) -> bool:
    return lote == "comparar" or not p["mesmo_lote"]


def marcar(docs: list[dict], hs: list[np.ndarray], pares: list[dict], lim: float, lote: str,
           regra: str = REGRA_PADRAO) -> list[dict]:
    """Cada pagina aponta para o par anterior mais parecido com Jaccard >= lim; a original e a raiz dessa cadeia.
    Com a regra entre_fontes (S4b), so contam os pares de fontes diferentes."""
    melhor: dict[int, tuple[float, tuple, int]] = {}
    for p in pares:
        if p["jaccard"] < lim or not usavel(p, lote):
            continue
        if regra == "entre_fontes" and docs[p["a"]]["fonte"] == docs[p["b"]]["fonte"]:
            continue
        atual = melhor.get(p["a"])
        # maior Jaccard; empate: a anterior mais antiga (ordem de publicacao, fonte, url)
        if atual is None or p["jaccard"] > atual[0] or (p["jaccard"] == atual[0]
                                                        and chave_ordem(docs[p["b"]]) < chave_ordem(docs[atual[2]])):
            melhor[p["a"]] = (p["jaccard"], (), p["b"])
    out = []
    for i, d in enumerate(docs):
        if i not in melhor:
            out.append({"quase_dup": 0})
            continue
        sem, _, j = melhor[i]
        raiz, passos = j, 0
        while raiz in melhor:
            raiz = melhor[raiz][2]
            passos += 1
            if passos > len(docs):
                raise RuntimeError("cadeia de originais com ciclo")
        dias = (d["data"] - docs[raiz]["data"]).total_seconds() / 86400
        out.append({"quase_dup": 1, "parecida": j, "sem_parecida": sem, "original": raiz,
                    "sem_original": sem if raiz == j else jaccard(hs[i], hs[raiz]), "dias_original": dias})
    return out


SUF = {0.5: "050", 0.7: "070"}
CAMPOS_PAGINAS = (["url", "fonte", "escopo", "data_publicacao_utc", "n_shingles", "sem_texto"]
                  + [f"{c}_{s}" for s in SUF.values() for c in ("quase_dup", "url_parecida", "sem_parecida",
                                                                "url_original", "fonte_original", "sem_original",
                                                                "mesma_fonte_original", "dias_original")])
CAMPOS_PARES = ["escopo", "url_a", "url_b", "fonte_a", "fonte_b", "data_a", "data_b", "dias", "mesmo_lote",
                "mesma_fonte", "jaccard", "jaccard_com_digitos", "n_shingles_a", "n_shingles_b"]


def tabela_paginas(docs: list[dict], r: dict) -> list[dict]:
    linhas = []
    for i, d in enumerate(docs):
        x = {"url": d["url"], "fonte": d["fonte"], "escopo": d["escopo"], "data_publicacao_utc": d["data_txt"],
             "n_shingles": int(r["hs"][i].size), "sem_texto": int(r["hs"][i].size == 0)}
        for lim, s in SUF.items():
            m = r["marcas"][lim][i]
            x[f"quase_dup_{s}"] = m["quase_dup"]
            if m["quase_dup"]:
                o = docs[m["original"]]
                x.update({f"url_parecida_{s}": docs[m["parecida"]]["url"], f"sem_parecida_{s}": f"{m['sem_parecida']:.4f}",
                          f"url_original_{s}": o["url"], f"fonte_original_{s}": o["fonte"],
                          f"sem_original_{s}": f"{m['sem_original']:.4f}",
                          f"mesma_fonte_original_{s}": int(o["fonte"] == d["fonte"]),
                          f"dias_original_{s}": f"{m['dias_original']:.3f}"})
        linhas.append(x)
    return linhas


def tabela_pares(docs: list[dict], r: dict) -> list[dict]:
    out = []
    for p in sorted(r["pares"], key=lambda p: (docs[p["a"]]["escopo"], -p["jaccard"], docs[p["a"]]["url"], docs[p["b"]]["url"])):
        a, b = docs[p["a"]], docs[p["b"]]
        out.append({"escopo": a["escopo"], "url_a": a["url"], "url_b": b["url"], "fonte_a": a["fonte"],
                    "fonte_b": b["fonte"], "data_a": a["data_txt"], "data_b": b["data_txt"],
                    "dias": f"{(a['data'] - b['data']).total_seconds() / 86400:.3f}", "mesmo_lote": int(p["mesmo_lote"]),
                    "mesma_fonte": int(a["fonte"] == b["fonte"]), "jaccard": f"{p['jaccard']:.4f}",
                    "jaccard_com_digitos": f"{p['jaccard_com_digitos']:.4f}",
                    "n_shingles_a": int(r["hs"][p["a"]].size), "n_shingles_b": int(r["hs"][p["b"]].size)})
    return out


def resumo_calculo(docs: list[dict], r: dict, info: dict) -> tuple[str, dict]:
    lote, regra = r["lote"], r.get("regra", REGRA_PADRAO)
    L = []
    L.append(f"CD07b duplicatas {VERSAO} - calcular (lote: {lote}"
             + (")" if regra == "todas" else "; regra S4b: so entre fontes diferentes)"))
    L.append(f"Entrada: {info['pasta']} (meta {info['sha256']['meta'][:12]}, parquet {info['sha256']['parquet'][:12]})")
    L.append(f"Paginas no corpus: {inteiro(len(docs))}; sem texto (fora da comparacao): {len(r['sem_texto'])}; "
             f"fora da janela: {inteiro(info['fora_da_janela'])}; sem data: {info['sem_data']}")
    L.append(f"Candidatos do LSH: {inteiro(r['n_candidatos'])}; maior balde: {r['maior_balde']}; "
             f"pares com Jaccard >= {num(PISO, 1)}: {inteiro(len(r['pares']))}")
    L.append("Chance de um par virar candidato (LSH 32 x 4): " +
             "; ".join(f"J {num(j, 1)}: {num(prob_candidato(j), 3)}" for j in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8)))
    por_par = {(p["a"], p["b"]): p["jaccard_com_digitos"] for p in r["pares"]}
    estat: dict = {"lote": lote, "regra": regra, "paginas": len(docs), "sem_texto": len(r["sem_texto"]),
                   "candidatos": r["n_candidatos"], "pares_piso": len(r["pares"]), "por_limiar": {}}
    for esc in sorted({d["escopo"] for d in docs}):
        ids = [i for i, d in enumerate(docs) if d["escopo"] == esc]
        L.append(f"Escopo {esc}: {inteiro(len(ids))} paginas")
        for lim, s in SUF.items():
            m = r["marcas"][lim]
            dup = [i for i in ids if m[i]["quase_dup"]]
            entre = [i for i in dup if docs[m[i]["original"]]["fonte"] != docs[i]["fonte"]]
            lote_pares = [p for p in r["pares"] if p["mesmo_lote"] and p["jaccard"] >= lim and docs[p["a"]]["escopo"] == esc]
            lote_pag = {p["a"] for p in lote_pares}
            sem_dig = [i for i in dup if por_par[(i, m[i]["parecida"])] < lim]
            dias = sorted(m[i]["dias_original"] for i in dup)
            med = dias[len(dias) // 2] if dias else float("nan")
            p90 = dias[int(len(dias) * 0.9)] if dias else float("nan")
            L.append(f"  limiar {num(lim, 1)}: {inteiro(len(dup))} quase duplicatas ({num(100 * len(dup) / max(len(ids), 1), 2)}%); "
                     f"mesma fonte da original {len(dup) - len(entre)}, outra fonte {len(entre)}; dias ate a original: "
                     f"mediana {num(med, 2)}, p90 {num(p90, 2)}, maximo {num(dias[-1] if dias else float('nan'), 1)}")
            L.append(f"    pares no mesmo instante com J >= {num(lim, 1)}: {len(lote_pares)} "
                     f"({len(lote_pag)} paginas){' - sem marca pela regra do lote' if lote == 'separado' else ' - comparados'}")
            L.append(f"    marcadas cuja semelhanca com os numeros originais (sem trocar digitos) fica abaixo de "
                     f"{num(lim, 1)}: {len(sem_dig)}")
            por_fonte: dict[str, int] = {}
            for i in dup:
                por_fonte[docs[i]["fonte"]] = por_fonte.get(docs[i]["fonte"], 0) + 1
            if por_fonte:
                L.append("    por fonte: " + ", ".join(f"{f} {k}" for f, k in sorted(por_fonte.items(), key=lambda x: (-x[1], x[0]))))
            estat["por_limiar"].setdefault(esc, {})[s] = {"quase_dup": len(dup), "outra_fonte": len(entre),
                                                         "pares_mesmo_lote": len(lote_pares),
                                                         "paginas_mesmo_lote": len(lote_pag),
                                                         "abaixo_com_digitos": len(sem_dig)}
    return "\n".join(L) + "\n", estat


def conferir_reproducao(raiz: Path, info: dict, pares_b: bytes) -> dict:
    """S4b: a tabela de pares calculada agora tem de ser identica, byte a byte, a do calculo da S2a (mesma entrada)."""
    pasta = raiz / CONF["todas"]["calc"]
    man_p = pasta / MAN_CALC
    if not man_p.exists():
        return {"resultado": "sem o calculo da S2a"}
    man = json.loads(man_p.read_text(encoding="utf-8"))
    if man["entrada"]["sha256"] != info["sha256"]:
        return {"resultado": "entrada diferente da do calculo da S2a"}
    novo, antigo = sha256_bytes(pares_b), man["outputs_sha256"].get("cd07b_dup_pares.csv")
    return {"resultado": "igual" if novo == antigo else "diferente", "sha256_pares": novo,
            "sha256_pares_s2a": antigo, "manifesto_s2a_sha256": sha_arquivo(man_p)}


def executar_calcular(a: argparse.Namespace) -> int:
    raiz = Path(a.root).resolve()
    entrada = raiz / a.entrada
    prog = Progresso(a.progresso)
    docs, info = carregar_entrada(entrada, prog)
    info["pasta"] = a.entrada
    t0 = time.time()
    r = calcular(docs, a.lote, prog, a.regra)
    calc = CONF[a.regra]["calc"]
    texto, estat = resumo_calculo(docs, r, info)
    print(texto, end="")
    print(f"Tempo de calculo: {time.time() - t0:.0f} s")
    paginas, pares = tabela_paginas(docs, r), tabela_pares(docs, r)
    pares_b = csv_bytes(CAMPOS_PARES, pares)
    reproducao = None
    if a.regra != "todas":       # S4b: a tabela de pares nao depende da regra; tem de reproduzir a do calculo da S2a
        reproducao = conferir_reproducao(raiz, info, pares_b)
        print(f"Reproducao da tabela de pares do calculo da S2a ({CONF['todas']['calc']}): {reproducao['resultado']}")
        if reproducao["resultado"] != "igual":
            raise Parada("a tabela de pares nao reproduz a do calculo da S2a; nada foi gravado", 3)
    if not a.write:
        print("Para gravar: calcular --write" + ("" if a.regra == "todas" else " --regra " + a.regra))
        return 0
    arquivos = {"cd07b_dup_paginas.csv": csv_bytes(CAMPOS_PAGINAS, paginas),
                "cd07b_dup_pares.csv": pares_b,
                "cd07b_dup_resumo.txt": texto.encode("utf-8")}
    man = {"etapa": "S calcular", "versao": VERSAO, "script_sha256": sha_arquivo(Path(__file__)),
           "criado_em_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00"),
           "proposta": "claude/proposta_paralelo_vn3_copia_dup_v1.md, item S; ok em 01/12/2026, 10h18 (S1 + S2a)"
                       + ("" if a.regra == "todas" else "; S4b: ok em 02/12/2026, 6h51 (claude/proposta_cd07b_dup_s4b_s5_v1.md)"),
           "entrada": info, "parametros": {"shingle_palavras": SHINGLE, "normalizacao": "NFKC, minusculas, digitos -> 0",
                                          "texto": "corpo (sem titulo)", "minhash_funcoes": N_PERM, "lsh_faixas": BANDAS,
                                          "lsh_linhas": LINHAS, "semente_minhash": SEMENTE_MINHASH, "piso_pares": PISO,
                                          "limiares": list(LIMIARES), "lote": a.lote, "por_escopo": True,
                                          "regra": a.regra},
           "estatisticas": estat}
    if reproducao:
        man["reproducao_pares_s2a"] = reproducao
    gravar_pasta(raiz / calc, arquivos, man, MAN_CALC)
    print(f"Gravado em {calc}")
    return 0


# ----------------------------------------------------------------- sortear (auditoria cega S2a)

PAGINA = r"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>CD07b - duplicatas: auditoria cega</title>
<style>
body{font-family:system-ui,Segoe UI,Arial,sans-serif;margin:0;background:#f6f6f4;color:#222}
header{background:#fff;border-bottom:1px solid #ccc;padding:8px 14px;position:sticky;top:0;z-index:2}
h1{font-size:17px;margin:0 0 4px}
#instr{display:none;font-size:13px;background:#fffbe6;border:1px solid #e5d58a;padding:8px;margin:6px 0}
#lembrete{font-size:13px;background:#eef6ff;border:1px solid #b9d4f2;padding:6px 8px;margin:6px 0}
.barra{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.pequeno{font-size:12px;color:#555}.feito{font-size:12px;color:#0a7a2f;font-weight:700}
main{display:flex;gap:10px;padding:10px 14px}
.col{flex:1;background:#fff;border:1px solid #ccc;border-radius:4px;padding:8px;min-width:0}
.col h2{font-size:14px;margin:0 0 6px}
.rolar{height:58vh;overflow:auto}
pre{white-space:pre-wrap;word-wrap:break-word;font-family:inherit;font-size:14px;margin:0}
form{padding:0 14px 18px}fieldset{display:inline-block;margin:4px 10px 4px 0;border:1px solid #bbb}
label{margin-right:12px}textarea{width:420px;height:44px}
</style></head><body>
<header>
 <h1>CD07b - duplicatas entre notícias: auditoria cega (__N__ pares; amostra __AMOSTRA_CURTA__) <a href="#" id="verinstr" style="font-size:13px">instruções</a></h1>
 <div id="instr">
  Cada tela mostra dois textos de notícias. Responda só se os dois são <b>a mesma notícia</b>.<br>
  <b>Sim:</b> os dois relatam o mesmo fato ou anúncio, da mesma ocasião, ainda que um seja republicação, versão editada,
  resumida, ampliada ou com outro título, em outro site ou no mesmo.<br>
  <b>Não:</b> tratam de fatos diferentes, ou são edições diferentes de uma coluna ou boletim recorrente (por exemplo, o
  fechamento do IFIX de dias diferentes, com números diferentes), mesmo que o texto seja muito parecido.<br>
  <b>Incerto:</b> só na dúvida real, depois de ler os dois.<br>
  A ordem dos pares e o lado de cada texto foram sorteados. A tela não mostra site, data nem semelhança, de propósito.
  As respostas ficam guardadas neste navegador; no fim, use "Baixar respostas (CSV)".
 </div>
 <div id="lembrete"><b>Lembrete.</b> Mesmo fato, mesma ocasião = <b>sim</b>, mesmo com outro título ou outra formatação.
  Boletim ou coluna recorrente de outro dia, com outros números = <b>não</b>.</div>
 <div class="barra">
  <button id="ant">◀ Anterior</button><b id="pos"></b><button id="prox">Próximo ▶</button>
  <span id="cont" class="pequeno"></span><span class="pequeno">(setas ← → do teclado também navegam)</span>
  <button id="baixar">Baixar respostas (CSV)</button>
 </div>
</header>
<main>
 <div class="col"><h2>Texto 1</h2><div class="rolar"><pre id="t1" style="font-weight:700;margin-bottom:10px"></pre><pre id="x1"></pre></div></div>
 <div class="col"><h2>Texto 2</h2><div class="rolar"><pre id="t2" style="font-weight:700;margin-bottom:10px"></pre><pre id="x2"></pre></div></div>
</main>
<form id="form">
 <fieldset><legend>Os dois textos são a mesma notícia?</legend>
  <label><input type="radio" name="mesma_noticia" value="sim"> sim</label>
  <label><input type="radio" name="mesma_noticia" value="nao"> não</label>
  <label><input type="radio" name="mesma_noticia" value="incerto"> incerto</label></fieldset>
 <fieldset><legend>Observação (opcional)</legend><textarea name="observacao"></textarea></fieldset>
</form>
__DADOS__
<script>
"use strict";
const AMOSTRA = "__AMOSTRA__";
const ITENS = JSON.parse(document.getElementById("indice").textContent);
const CHAVE = "cd07b_dup_" + AMOSTRA;
let resp = {};
try { resp = JSON.parse(localStorage.getItem(CHAVE) || "{}"); } catch (e) { resp = {}; }
let atual = 0;
function salvar() { try { localStorage.setItem(CHAVE, JSON.stringify(resp)); } catch (e) {} }
function dado(id) { return JSON.parse(document.getElementById(id).textContent); }
function respondida(x) { const r = resp[x.item]; return !!r && !!r.mesma_noticia; }
function contar() {
  const n = ITENS.filter(respondida).length;
  const c = document.getElementById("cont");
  c.textContent = n + " de " + ITENS.length + " respondidos";
  c.className = n === ITENS.length ? "feito" : "pequeno";
}
function mostrar(i) {
  atual = Math.max(0, Math.min(ITENS.length - 1, i));
  const x = ITENS[atual], d = dado("d" + x.item);
  document.getElementById("pos").textContent = "Par " + (atual + 1) + " de " + ITENS.length + " (item " + x.item + ")";
  document.getElementById("t1").textContent = d.titulo1 || "[sem título]";
  document.getElementById("x1").textContent = d.texto1 || "[sem texto]";
  document.getElementById("t2").textContent = d.titulo2 || "[sem título]";
  document.getElementById("x2").textContent = d.texto2 || "[sem texto]";
  const f = document.getElementById("form"), r = resp[x.item] || {};
  for (const el of f.querySelectorAll("input[name=mesma_noticia]")) el.checked = (r.mesma_noticia === el.value);
  f.observacao.value = r.observacao || "";
  contar();
}
document.getElementById("form").addEventListener("change", () => {
  const x = ITENS[atual], f = document.getElementById("form"), r = resp[x.item] || {};
  const el = f.querySelector("input[name=mesma_noticia]:checked"); if (el) r.mesma_noticia = el.value;
  r.observacao = f.observacao.value; resp[x.item] = r; salvar(); contar();
});
document.getElementById("form").observacao.addEventListener("input", () => {
  const x = ITENS[atual], r = resp[x.item] || {};
  r.observacao = document.getElementById("form").observacao.value; resp[x.item] = r; salvar();
});
document.getElementById("ant").onclick = () => mostrar(atual - 1);
document.getElementById("prox").onclick = () => mostrar(atual + 1);
document.getElementById("verinstr").onclick = ev => { ev.preventDefault(); const s = document.getElementById("instr"); s.style.display = s.style.display === "block" ? "none" : "block"; };
function q(s) { return '"' + String(s == null ? "" : s).replace(/"/g, '""') + '"'; }
document.getElementById("baixar").onclick = () => {
  const linhas = [["item","url_texto1","url_texto2","mesma_noticia","observacao","amostra_sha256"].map(q).join(",")];
  for (const x of ITENS) {
    const r = resp[x.item] || {};
    linhas.push([x.item, x.url1, x.url2, r.mesma_noticia || "", r.observacao || "", AMOSTRA].map(q).join(","));
  }
  const blob = new Blob(["\ufeff" + linhas.join("\r\n") + "\r\n"], {type: "text/csv;charset=utf-8"});
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "__ARQUIVO__";
  document.body.appendChild(a); a.click(); a.remove();
};
document.addEventListener("keydown", ev => {
  if (ev.target && ev.target.tagName === "TEXTAREA") return;
  if (ev.key !== "ArrowRight" && ev.key !== "ArrowLeft") return;
  ev.preventDefault();
  if (document.activeElement) document.activeElement.blur();
  mostrar(atual + (ev.key === "ArrowRight" ? 1 : -1));
});
mostrar(0);
</script></body></html>
"""


def json_script(x) -> str:
    return (json.dumps(x, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
            .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def ler_csv(p: Path) -> list[dict]:
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def faixa_de(j: float) -> str | None:
    for nome, lo, hi in FAIXAS:
        if lo <= j < hi:
            return nome
    return None


def populacao_auditoria(pares: list[dict], lote: str, regra: str = REGRA_PADRAO,
                        excluir: frozenset = frozenset()) -> list[dict]:
    """Para cada pagina do escopo auditado, o par anterior mais parecido (o que decide a marca). Com a regra
    entre_fontes, so pares de fontes diferentes; pares com uma pagina de 'excluir' ficam de fora."""
    melhor: dict[str, dict] = {}
    for p in pares:
        if p["escopo"] != ESCOPO_AUDITORIA:
            continue
        if regra == "entre_fontes" and p["fonte_a"] == p["fonte_b"]:
            continue
        if p["url_a"] in excluir or p["url_b"] in excluir:
            continue
        if lote == "separado" and p["mesmo_lote"] == "1":
            continue
        j = float(p["jaccard"])
        atual = melhor.get(p["url_a"])
        if atual is None or j > float(atual["jaccard"]) or (j == float(atual["jaccard"])
                                                            and (p["data_b"], p["fonte_b"], p["url_b"])
                                                            < (atual["data_b"], atual["fonte_b"], atual["url_b"])):
            melhor[p["url_a"]] = p
    return [melhor[u] for u in sorted(melhor)]


def sortear_auditoria(pop: list[dict], semente: int = SEMENTE_AUDITORIA) -> tuple[list[dict], dict]:
    rng = np.random.default_rng(semente)
    escolhidos, disponiveis = [], {}
    for nome, lo, hi in FAIXAS:
        cand = [p for p in pop if lo <= float(p["jaccard"]) < hi]
        disponiveis[nome] = len(cand)
        k = min(N_FAIXA, len(cand))
        if k:
            idx = sorted(rng.choice(len(cand), size=k, replace=False).tolist())
            escolhidos.extend({**cand[i], "faixa": nome} for i in idx)
    ordem = rng.permutation(len(escolhidos)).tolist()
    lados = rng.integers(0, 2, size=len(escolhidos)).tolist()
    itens = []
    for item, (pos, lado) in enumerate(zip(ordem, lados), start=1):
        p = escolhidos[pos]
        u1, u2 = (p["url_a"], p["url_b"]) if lado == 0 else (p["url_b"], p["url_a"])
        itens.append({"item": item, "url_texto1": u1, "url_texto2": u2, "url_a": p["url_a"], "url_b": p["url_b"],
                      "fonte_a": p["fonte_a"], "fonte_b": p["fonte_b"], "jaccard": p["jaccard"], "faixa": p["faixa"],
                      "lado_a": 1 if lado == 0 else 2})
    return itens, disponiveis


def montar_pagina(itens: list[dict], textos: dict[str, dict], amostra_sha: str,
                  arquivo: str = "cd07b_dup_rotulos.csv") -> str:
    indice = [{"item": x["item"], "url1": x["url_texto1"], "url2": x["url_texto2"]} for x in itens]
    blocos = [f'<script type="application/json" id="indice">{json_script(indice)}</script>']
    for x in itens:
        t1, t2 = textos.get(x["url_texto1"], {}), textos.get(x["url_texto2"], {})
        d = {"titulo1": t1.get("titulo", ""), "texto1": t1.get("texto", ""),
             "titulo2": t2.get("titulo", ""), "texto2": t2.get("texto", "")}
        blocos.append(f'<script type="application/json" id="d{x["item"]}">{json_script(d)}</script>')
    return (PAGINA.replace("__DADOS__", "\n".join(blocos)).replace("__AMOSTRA_CURTA__", amostra_sha[:12])
            .replace("__AMOSTRA__", amostra_sha).replace("__N__", str(len(itens))).replace("__ARQUIVO__", arquivo))


CAMPOS_AMOSTRA = ["item", "url_texto1", "url_texto2"]
CAMPOS_CHAVE = ["item", "url_a", "url_b", "fonte_a", "fonte_b", "jaccard", "faixa", "lado_a"]


def ler_calculo(raiz: Path, regra: str = REGRA_PADRAO) -> tuple[dict, list[dict]]:
    calc = CONF[regra]["calc"]
    pasta = raiz / calc
    man_p = pasta / MAN_CALC
    if not man_p.exists():
        raise Parada(f"{calc} nao existe; rode antes 'calcular --write" + ("" if regra == "todas" else " --regra " + regra) + "'")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    for nome, s in man["outputs_sha256"].items():
        if sha_arquivo(pasta / nome) != s:
            raise Parada(f"{calc}/{nome} nao confere com o manifesto")
    if man["parametros"].get("regra", "todas") != regra:
        raise Parada(f"{calc} foi calculado com outra regra ({man['parametros'].get('regra', 'todas')})")
    return man, ler_csv(pasta / "cd07b_dup_pares.csv")


def paginas_da_s2a(raiz: Path) -> tuple[frozenset, dict]:
    """Enderecos das paginas que apareceram na auditoria S2a (1.0.0), conferidos pelo manifesto dela."""
    pasta = raiz / CONF["todas"]["aud"]
    man_p = pasta / MAN_AUD
    if not man_p.exists():
        raise Parada(f"a auditoria S2a ({CONF['todas']['aud']}) nao foi encontrada; ela define as paginas a excluir da S4b")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    p = pasta / "cd07b_dup_auditoria.csv"
    if sha_arquivo(p) != man["outputs_sha256"].get("cd07b_dup_auditoria.csv") or sha_arquivo(p) != man["amostra_sha256"]:
        raise Parada("a amostra da auditoria S2a nao confere com o manifesto dela")
    urls = frozenset(u for x in ler_csv(p) for u in (x["url_texto1"], x["url_texto2"]))
    return urls, {"amostra_s2a_sha256": man["amostra_sha256"], "paginas_excluidas": len(urls)}


def executar_sortear(a: argparse.Namespace) -> int:
    raiz = Path(a.root).resolve()
    cf = CONF[a.regra]
    man, pares = ler_calculo(raiz, a.regra)
    lote = man["parametros"]["lote"]
    excluir, info_exc = (frozenset(), {}) if a.regra == "todas" else paginas_da_s2a(raiz)
    pop = populacao_auditoria(pares, lote, a.regra, excluir)
    itens, disp = sortear_auditoria(pop, cf["semente"])
    extra = "" if a.regra == "todas" else (f"; so pares entre fontes diferentes; sem as {info_exc['paginas_excluidas']} "
                                           f"paginas da auditoria S2a")
    print(f"CD07b duplicatas {VERSAO} - sortear (auditoria cega {cf['etapa']}; semente {cf['semente']}; escopo "
          f"{ESCOPO_AUDITORIA}; lote {lote}{extra})")
    print("Pares disponiveis por faixa (o par anterior mais parecido de cada pagina): " +
          "; ".join(f"{k}: {inteiro(v)}" for k, v in disp.items()))
    print("Sorteados: " + "; ".join(f"{nome}: {sum(1 for x in itens if x['faixa'] == nome)}" for nome, _, _ in FAIXAS)
          + f"; total {len(itens)}")
    if not itens:
        raise Parada("nenhum par para auditar")
    if not a.write:
        print("Para gravar: sortear --write")
        return 0
    entrada = raiz / man["entrada"]["pasta"]
    parq = entrada / "cd07b_textos.parquet"
    if sha_arquivo(parq) != man["entrada"]["sha256"]["parquet"]:
        raise Parada("o parquet da entrada mudou depois do 'calcular'; nada foi gravado")
    import pyarrow.parquet as pq
    alvo = {x["url_texto1"] for x in itens} | {x["url_texto2"] for x in itens}
    t = pq.read_table(parq, columns=["url", "titulo", "texto"]).to_pydict()
    textos = {u: {"titulo": ti, "texto": tx} for u, ti, tx in zip(t["url"], t["titulo"], t["texto"]) if u in alvo}
    amostra = csv_bytes(CAMPOS_AMOSTRA, itens)
    amostra_sha = sha256_bytes(amostra)
    arquivos = {"cd07b_dup_auditoria.csv": amostra, "cd07b_dup_auditoria_chave.csv": csv_bytes(CAMPOS_CHAVE, itens),
                "cd07b_dup_pagina.html": montar_pagina(itens, textos, amostra_sha, cf["arquivo_rotulos"]).encode("utf-8")}
    m = {"etapa": f"{cf['etapa']} sortear", "versao": VERSAO, "script_sha256": sha_arquivo(Path(__file__)),
         "criado_em_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00"),
         "semente": cf["semente"], "faixas": [list(f) for f in FAIXAS], "n_por_faixa": N_FAIXA,
         "escopo": ESCOPO_AUDITORIA, "lote": lote, "regra": a.regra, "disponiveis": disp, "amostra_sha256": amostra_sha,
         "calculo_manifesto_sha256": sha_arquivo(raiz / cf["calc"] / MAN_CALC), **info_exc,
         "so_no_wsl": ["cd07b_dup_auditoria_chave.csv", "cd07b_dup_pagina.html"]}
    gravar_pasta(raiz / cf["aud"], arquivos, m, MAN_AUD)
    print(f"Gravado em {cf['aud']} (amostra {amostra_sha[:12]})")
    return 0


# ----------------------------------------------------------------- avaliar

def avaliar_respostas(chave: list[dict], rot: list[dict], amostra_sha: str) -> list[dict]:
    precisa = {"item", "url_texto1", "url_texto2", "mesma_noticia", "amostra_sha256"}
    if not rot or not precisa <= set(rot[0]):
        raise Parada(f"o CSV de respostas nao tem as colunas {sorted(precisa)}")
    por_item = {}
    for r in rot:
        if r["amostra_sha256"] != amostra_sha:
            raise Parada("o CSV de respostas e de outra amostra (amostra_sha256 diferente)")
        por_item[r["item"]] = r
    juntos, faltam = [], []
    for c in chave:
        r = por_item.get(str(c["item"]))
        if r is None:
            faltam.append(str(c["item"]))
            continue
        u = {r["url_texto1"], r["url_texto2"]}
        if u != {c["url_a"], c["url_b"]}:
            raise Parada(f"o item {c['item']} das respostas nao corresponde a amostra")
        v = (r["mesma_noticia"] or "").strip().lower()
        if v not in RESPOSTAS:
            faltam.append(str(c["item"]))
            continue
        juntos.append({**c, "resposta": v, "observacao": r.get("observacao", "")})
    if faltam:
        raise Parada(f"{len(faltam)} itens sem resposta valida (por exemplo: {', '.join(faltam[:8])}); "
                     "complete a pagina e baixe o CSV de novo")
    return juntos


def decidir(juntos: list[dict]) -> tuple[list[dict], float | None]:
    res = []
    for nome, lo, _ in FAIXAS:
        xs = [x for x in juntos if x["faixa"] == nome]
        sim = sum(x["resposta"] == "sim" for x in xs)
        nao = sum(x["resposta"] == "nao" for x in xs)
        inc = sum(x["resposta"] == "incerto" for x in xs)
        n = len(xs)
        lo_w, hi_w = wilson(sim, n)
        res.append({"faixa": nome, "inicio": lo, "n": n, "sim": sim, "nao": nao, "incerto": inc,
                    "precisao": sim / n if n else float("nan"),
                    "precisao_sem_incerto": sim / (sim + nao) if (sim + nao) else float("nan"),
                    "wilson_inf": lo_w, "wilson_sup": hi_w,
                    "passa": bool(n) and sim / n >= CRITERIO})
    limiar = None
    for lim in LIMIARES:
        acima = [r for r in res if r["inicio"] >= lim and r["n"] > 0]
        if acima and all(r["passa"] for r in acima):
            limiar = lim
            break
    return res, limiar


CAMPOS_RESULTADO = ["faixa", "n", "sim", "nao", "incerto", "precisao", "precisao_sem_incerto", "wilson_inf",
                    "wilson_sup", "passa"]
CAMPOS_RESPOSTAS = ["item", "faixa", "jaccard", "fonte_a", "fonte_b", "url_a", "url_b", "resposta"]
CAMPOS_MARCAS = ["url", "fonte", "escopo", "data_publicacao_utc", "sem_texto", "quase_duplicata", "url_parecida",
                 "semelhanca_parecida", "url_original", "fonte_original", "semelhanca_original",
                 "mesma_fonte_original", "dias_ate_original", "limiar"]


def executar_avaliar(a: argparse.Namespace) -> int:
    raiz = Path(a.root).resolve()
    cf = CONF[a.regra]
    AUD, SAIDA, CALC = cf["aud"], cf["saida"], cf["calc"]   # noqa: N806 (pastas desta regra)
    man_calc, _ = ler_calculo(raiz, a.regra)
    pasta = raiz / AUD
    man_p = pasta / MAN_AUD
    if not man_p.exists():
        raise Parada(f"{AUD} nao existe; rode antes 'sortear --write" + ("" if a.regra == "todas" else " --regra " + a.regra) + "'")
    man_aud = json.loads(man_p.read_text(encoding="utf-8"))
    for nome, s in man_aud["outputs_sha256"].items():
        if sha_arquivo(pasta / nome) != s:
            raise Parada(f"{AUD}/{nome} nao confere com o manifesto")
    chave = ler_csv(pasta / "cd07b_dup_auditoria_chave.csv")
    juntos = avaliar_respostas(chave, ler_csv(Path(a.rotulos)), man_aud["amostra_sha256"])
    res, limiar = decidir(juntos)
    et = cf["etapa"]
    L = [f"CD07b duplicatas {VERSAO} - avaliar (auditoria cega {et}; amostra {man_aud['amostra_sha256'][:12]})"
         + ("" if a.regra == "todas" else "; regra: so entre fontes diferentes"),
         f"Criterio pre-registrado: precisao >= {num(CRITERIO, 2)} em cada faixa a partir do limiar; incerto conta "
         "como nao (conservador); se 0,5 falhar, o limiar sobe para 0,7."]
    for r in res:
        if r["n"] == 0:
            L.append(f"  {r['faixa']}: sem pares")
            continue
        L.append(f"  {r['faixa']}: {r['sim']} de {r['n']} sim ({num(r['precisao'], 3)}; Wilson {num(r['wilson_inf'], 3)} a "
                 f"{num(r['wilson_sup'], 3)}); nao {r['nao']}; incerto {r['incerto']}; sem os incertos "
                 f"{num(r['precisao_sem_incerto'], 3)}{'' if r['inicio'] < LIMIARES[0] else (' - passa' if r['passa'] else ' - NAO passa')}")
    if limiar is None:
        L.append(f"{et}: NENHUM LIMIAR VALIDADO. As marcas nao sao publicadas; e preciso decidir o que fazer.")
    else:
        L.append(f"{et}: LIMIAR {num(limiar, 1)} VALIDADO.")
    marcas = []
    if limiar is not None:
        s = SUF[limiar]
        for x in ler_csv(raiz / CALC / "cd07b_dup_paginas.csv"):
            marcas.append({"url": x["url"], "fonte": x["fonte"], "escopo": x["escopo"],
                           "data_publicacao_utc": x["data_publicacao_utc"], "sem_texto": x["sem_texto"],
                           "quase_duplicata": x[f"quase_dup_{s}"], "url_parecida": x[f"url_parecida_{s}"],
                           "semelhanca_parecida": x[f"sem_parecida_{s}"], "url_original": x[f"url_original_{s}"],
                           "fonte_original": x[f"fonte_original_{s}"], "semelhanca_original": x[f"sem_original_{s}"],
                           "mesma_fonte_original": x[f"mesma_fonte_original_{s}"],
                           "dias_ate_original": x[f"dias_original_{s}"], "limiar": num(limiar, 1)})
        for esc in sorted({m["escopo"] for m in marcas}):
            ms = [m for m in marcas if m["escopo"] == esc]
            k = sum(m["quase_duplicata"] == "1" for m in ms)
            L.append(f"  escopo {esc}: {inteiro(k)} de {inteiro(len(ms))} paginas marcadas como quase duplicata "
                     f"({num(100 * k / max(len(ms), 1), 2)}%); o sinal conta so as originais")
    texto = "\n".join(L) + "\n"
    print(texto, end="")
    if not a.write:
        print("Para gravar: avaliar --write")
        return 0
    def fmt(r: dict) -> dict:
        out = {}
        for k, val in r.items():
            if isinstance(val, bool):
                out[k] = int(val)
            elif isinstance(val, float):
                out[k] = "" if math.isnan(val) else f"{val:.4f}"
            else:
                out[k] = val
        return out
    arquivos = {"cd07b_dup_auditoria_resultado.csv": csv_bytes(CAMPOS_RESULTADO, [fmt(r) for r in res]),
                "cd07b_dup_auditoria_respostas.csv": csv_bytes(CAMPOS_RESPOSTAS, juntos),
                "cd07b_dup_resumo.txt": texto.encode("utf-8")}
    if marcas:
        arquivos["cd07b_dup_marcas.csv"] = csv_bytes(CAMPOS_MARCAS, marcas)
    rot_p = Path(a.rotulos)
    m = {"etapa": f"{et} avaliar", "versao": VERSAO, "regra": a.regra, "script_sha256": sha_arquivo(Path(__file__)),
         "criado_em_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00"),
         "limiar": limiar, f"{et.lower()}_aprovada": limiar is not None, "criterio": CRITERIO, "incerto": "conta como nao",
         "rotulos_sha256": sha_arquivo(rot_p), "amostra_sha256": man_aud["amostra_sha256"],
         "calculo_manifesto_sha256": sha_arquivo(raiz / CALC / MAN_CALC),
         "auditoria_manifesto_sha256": sha_arquivo(man_p), "lote": man_calc["parametros"]["lote"],
         "observacoes_so_no_wsl": True}
    gravar_pasta(raiz / SAIDA, arquivos, m, MAN_SAIDA)
    print(f"Gravado em {SAIDA}")
    return 0


# ----------------------------------------------------------------- self-test

def self_test() -> int:
    import random
    import pandas as pd
    checks = [0]
    falhas: list[str] = []

    def checa(cond: bool, msg: str) -> None:
        checks[0] += 1
        if not cond:
            falhas.append(msg)

    rnd = random.Random(7)
    sil = [c + v for c in "bcdfgjklmnprstvz" for v in "aeiou"]
    vocab = sorted({"qz" + "".join(rnd.choice(sil) for _ in range(3)) for _ in range(5000)})   # sem digitos

    def texto(n: int = 260) -> str:
        return " ".join(rnd.choice(vocab) for _ in range(n))

    def troca(t: str, k: int) -> str:
        w = t.split()
        for pos in rnd.sample(range(len(w)), k):
            w[pos] = rnd.choice(vocab) + "x"
        return " ".join(w)

    # 1. funcoes basicas
    checa(shingles("A  B c 1,5 d e f") == ["a b c 0 0", "b c 0 0 d", "c 0 0 d e", "0 0 d e f"], "shingles com digitos -> 0")
    checa(shingles("Um dois") == ["um dois"], "texto curto vira um shingle")
    checa(shingles("") == [] and hashes("").size == 0, "texto vazio sem shingles")
    checa(shingles("ﬁ Ação") == ["fi ação"], "NFKC e minusculas")
    a_, b_ = parametros_minhash()
    checa(int(a_.max()) < P61 and int(b_.max()) < P61 and int(a_.min()) >= 1, "parametros do MinHash")
    rx = random.Random(3)
    exato = True
    for k in range(300):
        xx = rx.getrandbits(64)
        got = int(assinatura(np.array([xx], dtype=np.uint64), a_[k % N_PERM:k % N_PERM + 1], b_[k % N_PERM:k % N_PERM + 1])[0])
        exato &= got == (int(a_[k % N_PERM]) * (xx & 0xFFFFFFFF) + int(b_[k % N_PERM])) % P61
    checa(exato, "(a*x + b) mod (2^61 - 1) exato, sem estouro")
    x = hashes(texto())
    checa(abs(jaccard(x, x) - 1.0) < 1e-12 and jaccard(x, np.empty(0, dtype=np.uint64)) == 0.0, "jaccard 1 e vazio")
    # o MinHash estima o Jaccard sem vies e com a variancia teorica J(1 - J)/128
    difs, teo = [], []
    for k in range(90):
        base = texto(300)
        h1, h2 = hashes(base), hashes(troca(base, (8, 25, 50)[k % 3]))
        jx = jaccard(h1, h2)
        difs.append(float((assinatura(h1, a_, b_) == assinatura(h2, a_, b_)).mean()) - jx)
        teo.append(jx * (1 - jx) / N_PERM)
    vies, dp, dp_teo = float(np.mean(difs)), float(np.std(difs)), math.sqrt(float(np.mean(teo)))
    checa(abs(vies) < 0.02 and dp < 1.35 * dp_teo, f"MinHash: vies {vies:.4f}, desvio {dp:.4f} (teorico {dp_teo:.4f})")
    checa(abs(prob_candidato(0.5) - (1 - (1 - 0.5 ** 4) ** 32)) < 1e-12 and prob_candidato(0.7) > 0.99, "curva do LSH")
    checa(wilson(18, 20)[0] < 0.9 < wilson(18, 20)[1] and abs(wilson(0, 10)[0]) < 1e-12, "Wilson")
    checa([faixa_de(x) for x in (0.2999, 0.3, 0.4999, 0.5, 0.6999, 0.7, 1.0)]
          == [None, "0,3-0,5", "0,3-0,5", "0,5-0,7", "0,5-0,7", ">=0,7", ">=0,7"], "limites das faixas (fechadas embaixo)")

    def juntos_de(cont: dict) -> list[dict]:
        out = []
        for faixa, (sim, nao, inc) in cont.items():
            out += [{"faixa": faixa, "resposta": "sim"}] * sim + [{"faixa": faixa, "resposta": "nao"}] * nao
            out += [{"faixa": faixa, "resposta": "incerto"}] * inc
        return out
    checa(decidir(juntos_de({"0,3-0,5": (5, 15, 0), "0,5-0,7": (18, 2, 0), ">=0,7": (20, 0, 0)}))[1] == 0.5,
          "18 de 20 (0,90) passa")
    checa(decidir(juntos_de({"0,3-0,5": (5, 15, 0), "0,5-0,7": (17, 3, 0), ">=0,7": (20, 0, 0)}))[1] == 0.7,
          "17 de 20 (0,85) nao passa: limiar sobe para 0,7")
    checa(decidir(juntos_de({"0,3-0,5": (20, 0, 0), "0,5-0,7": (20, 0, 0), ">=0,7": (17, 2, 1)}))[1] is None,
          "faixa de cima reprovada: nenhum limiar")

    # 2. corpus sintetico
    def ts(s: str) -> datetime:
        return ler_data(s)

    docs = []

    def add(url, fonte, data, txt, escopo="principal"):
        docs.append({"url": url, "fonte": fonte, "escopo": escopo, "data": ts(data), "data_txt": ts(data).strftime("%Y-%m-%dT%H:%M:%S+00:00"),
                     "texto": txt})

    A = texto()
    add("u/A", "suno", "2024-01-01T10:00:00+00:00", A)
    add("u/A_copia", "fiis", "2024-01-02T10:00:00+00:00", A)                       # copia exata, outra fonte, depois
    add("u/A_perto", "statusinvest", "2024-01-03T10:00:00+00:00", troca(A, 4))     # quase copia
    B = texto()
    add("u/B", "moneytimes", "2024-02-01T10:00:00+00:00", B)
    add("u/B_lote", "clicagoias", "2024-02-01T10:00:00+00:00", B)                  # copia no mesmo instante
    C = texto()
    add("u/C_dep", "exame", "2024-03-02T10:00:00+00:00", C)                        # posterior aparece antes na lista
    add("u/C", "infomoney", "2024-03-01T10:00:00+00:00", C)
    D0 = texto()
    D1 = troca(D0, 10)
    D2 = troca(D1, 10)
    add("u/D0", "suno", "2024-04-01T10:00:00+00:00", D0)
    add("u/D1", "suno", "2024-04-02T10:00:00+00:00", D1)
    add("u/D2", "suno", "2024-04-03T10:00:00+00:00", D2)
    T = " ".join(["o ifix fechou o dia em alta de 0,{} por cento a {} pontos com volume de {} milhoes".format(i, 3100 + i, 900 + i)
                  for i in range(1, 4)]) + " " + texto(20)
    T2 = re.sub(r"\d", lambda m_: str((int(m_.group()) + 3) % 10), T)
    add("u/T1", "daytradebrasil", "2024-05-01T21:00:00+00:00", T)
    add("u/T2", "daytradebrasil", "2024-05-02T21:00:00+00:00", T2)                  # boletim com outros numeros
    V = texto()
    add("u/V_texto", "capitalizo", "2024-06-01T10:00:00+00:00", V)
    add("u/V_video", "capitalizo", "2024-06-02T10:00:00+00:00", V, escopo="video")  # outro escopo: nao compara
    add("u/vazio", "capitalizo", "2024-06-03T10:00:00+00:00", "   ")
    M = texto()
    add("u/M", "suno", "2024-07-01T10:00:00+00:00", M)
    add("u/M_medio", "fiis", "2024-07-05T10:00:00+00:00", troca(M, 14))           # Jaccard intermediario
    for i in range(40):
        add(f"u/R{i}", "suno" if i % 2 else "fiis", f"2024-08-{1 + i % 28:02d}T{i % 24:02d}:00:00+00:00", texto())
    idx = {d["url"]: i for i, d in enumerate(docs)}
    hs_bf = [hashes(d["texto"]) for d in docs]
    bruto = {}
    for i, j in itertools.combinations(range(len(docs)), 2):
        if docs[i]["escopo"] == docs[j]["escopo"] and hs_bf[i].size and hs_bf[j].size:
            jj = jaccard(hs_bf[i], hs_bf[j])
            if jj >= PISO:
                bruto[frozenset((i, j))] = jj
    r = calcular(docs, "separado")
    achados = {frozenset((p["a"], p["b"])): p["jaccard"] for p in r["pares"]}
    altos = {k for k, v in bruto.items() if v >= 0.7}
    checa(altos <= set(achados), "todos os pares com J >= 0,7 viram candidatos")
    checa(all(abs(achados[k] - bruto[k]) < 1e-12 for k in achados if k in bruto) and set(achados) <= set(bruto),
          "Jaccard dos pares igual a forca bruta")
    j_m = bruto.get(frozenset((idx["u/M"], idx["u/M_medio"])), 0)
    checa(0.3 <= j_m < 0.7, f"par intermediario no meio das faixas (J {j_m:.3f})")
    m5, m7 = r["marcas"][0.5], r["marcas"][0.7]
    g = lambda u, m=m5: m[idx[u]]
    checa(g("u/A")["quase_dup"] == 0 and g("u/A_copia")["quase_dup"] == 1 and docs[g("u/A_copia")["original"]]["url"] == "u/A",
          "copia exata posterior marcada, original a mais antiga")
    checa(g("u/A_perto")["quase_dup"] == 1 and docs[g("u/A_perto")["original"]]["url"] == "u/A", "quase copia marcada")
    checa(g("u/B")["quase_dup"] == 0 and g("u/B_lote")["quase_dup"] == 0, "mesmo instante: sem marca com lote separado")
    checa(any(p["mesmo_lote"] and {p["a"], p["b"]} == {idx["u/B"], idx["u/B_lote"]} for p in r["pares"]),
          "par do mesmo instante fica registrado")
    checa(g("u/C")["quase_dup"] == 0 and g("u/C_dep")["quase_dup"] == 1 and docs[g("u/C_dep")["original"]]["url"] == "u/C",
          f"so com o passado: a mais antiga e a original, nao a primeira da lista ({g('u/C')} {g('u/C_dep')})")
    jd01 = jaccard(hs_bf[idx["u/D0"]], hs_bf[idx["u/D1"]])
    jd12 = jaccard(hs_bf[idx["u/D1"]], hs_bf[idx["u/D2"]])
    jd02 = jaccard(hs_bf[idx["u/D0"]], hs_bf[idx["u/D2"]])
    if jd01 >= 0.5 and jd12 >= 0.5 and jd02 < jd12:
        md2 = g("u/D2")
        checa(md2["quase_dup"] == 1 and docs[md2["parecida"]]["url"] == "u/D1" and docs[md2["original"]]["url"] == "u/D0"
              and abs(md2["sem_original"] - jd02) < 1e-12, "cadeia: original e a raiz; semelhanca com a original calculada")
    else:
        checa(False, f"caso da cadeia mal construido ({jd01:.2f} {jd12:.2f} {jd02:.2f})")
    pt = [p for p in r["pares"] if {p["a"], p["b"]} == {idx["u/T1"], idx["u/T2"]}]
    checa(len(pt) == 1 and pt[0]["jaccard"] > 0.99 and pt[0]["jaccard_com_digitos"] < 0.9,
          "boletim com outros numeros: J com digitos -> 0 alto e J com os numeros mais baixo")
    checa(g("u/V_texto")["quase_dup"] == 0 and g("u/V_video")["quase_dup"] == 0
          and not any({p["a"], p["b"]} == {idx["u/V_texto"], idx["u/V_video"]} for p in r["pares"]),
          f"escopos nao se misturam ({g('u/V_texto')} {g('u/V_video')})")
    checa(idx["u/vazio"] in r["sem_texto"] and g("u/vazio")["quase_dup"] == 0, "pagina sem texto fica fora")
    checa(m7[idx["u/A_copia"]]["quase_dup"] == 1 and (m7[idx["u/M_medio"]]["quase_dup"] == 0) and
          (m5[idx["u/M_medio"]]["quase_dup"] == int(j_m >= 0.5)), "limiares 0,5 e 0,7")
    rc = calcular(docs, "comparar")
    mc = rc["marcas"][0.5]
    o = sorted(["u/B", "u/B_lote"], key=lambda u: (docs[idx[u]]["fonte"], u))
    checa(mc[idx[o[0]]]["quase_dup"] == 0 and mc[idx[o[1]]]["quase_dup"] == 1, "lote comparar: ordem por (fonte, url)")
    checa(all(mc[i] == m5[i] for i in range(len(docs)) if docs[i]["url"] not in ("u/B", "u/B_lote")),
          "lote comparar so muda as paginas do mesmo instante")
    pags = tabela_paginas(docs, r)
    checa(all(set(CAMPOS_PAGINAS) >= set(x) for x in pags) and not any(k in ("texto", "titulo") for x in pags for k in x),
          "tabela de paginas sem texto")
    tx, est = resumo_calculo(docs, r, {"pasta": "x", "sha256": {"meta": "0" * 64, "parquet": "1" * 64},
                                       "fora_da_janela": 0, "sem_data": 0})
    checa("sem marca pela regra do lote" in tx and est["por_limiar"]["principal"]["050"]["pares_mesmo_lote"] >= 1,
          "resumo conta os pares do mesmo instante")
    checa(est["por_limiar"]["principal"]["050"]["abaixo_com_digitos"] >= 1, "resumo conta os boletins com outros numeros")
    # S4b: regra entre_fontes
    r2 = calcular(docs, "separado", regra="entre_fontes")
    m2 = r2["marcas"][0.5]
    checa([(p["a"], p["b"], p["jaccard"]) for p in r2["pares"]] == [(p["a"], p["b"], p["jaccard"]) for p in r["pares"]],
          "S4b: a tabela de pares nao muda com a regra")
    checa(all(docs[m2[i]["parecida"]]["fonte"] != docs[i]["fonte"] for i in range(len(docs)) if m2[i]["quase_dup"]),
          "S4b: toda marca aponta para outra fonte")
    checa(m5[idx["u/D1"]]["quase_dup"] == 1 and m2[idx["u/D1"]]["quase_dup"] == 0 and m2[idx["u/D2"]]["quase_dup"] == 0,
          "S4b: serie do mesmo site (D0, D1, D2 do suno) nao e marcada")
    checa(m2[idx["u/A_copia"]]["quase_dup"] == 1 and m2[idx["u/A_perto"]]["quase_dup"] == 1
          and docs[m2[idx["u/A_copia"]]["original"]]["url"] == "u/A", "S4b: copia entre sites continua marcada")
    checa(r2["regra"] == "entre_fontes" and "regra S4b" in resumo_calculo(docs, r2, {"pasta": "x", "sha256": {"meta": "0" * 64,
          "parquet": "1" * 64}, "fora_da_janela": 0, "sem_data": 0})[0] and "regra" not in tx.splitlines()[0],
          "S4b: o resumo diz a regra; o da regra todas fica como na 1.0.0")
    try:
        calcular(docs, "separado", regra="outra")
        checa(False, "regra invalida para")
    except Parada:
        checa(True, "regra invalida para")
    tp = [{k: str(v) for k, v in x.items()} for x in tabela_pares(docs, r)]
    pop2 = populacao_auditoria(tp, "separado", "entre_fontes")
    checa(pop2 and all(x["fonte_a"] != x["fonte_b"] for x in pop2), "S4b: populacao so com pares entre fontes")
    checa(any(x["fonte_a"] == x["fonte_b"] for x in populacao_auditoria(tp, "separado")), "S2a: populacao com os dois tipos")
    checa(any(x["mesmo_lote"] == "1" for x in tp) and not any(x["mesmo_lote"] == "1" for x in populacao_auditoria(tp, "separado"))
          and any(x["mesmo_lote"] == "1" for x in populacao_auditoria(tp, "comparar")),
          "populacao: par do mesmo instante fora com lote separado, dentro com lote comparar")
    pop3 = populacao_auditoria(tp, "separado", "entre_fontes", frozenset({"u/A"}))
    checa(not any("u/A" in (x["url_a"], x["url_b"]) for x in pop3) and len(pop3) < len(pop2),
          "S4b: paginas excluidas saem dos pares nas duas pontas")

    # 3. ponta a ponta no disco: calcular, sortear, avaliar
    with tempfile.TemporaryDirectory() as td:
        raiz = Path(td)
        ent = raiz / ENTRADA_PADRAO
        ent.mkdir(parents=True)
        # mais pares nas faixas para a auditoria
        extra = []
        for i in range(30):
            base_t = texto()
            extra.append((f"u/F{i}", "suno", f"2025-01-{1 + i % 28:02d}T08:00:00+00:00", base_t))
            k = (3, 12, 22)[i % 3]
            extra.append((f"u/F{i}b", "fiis", f"2025-02-{1 + i % 28:02d}T09:00:00+00:00", troca(base_t, k)))
        for i in range(60):                   # S4b: mais pares entre fontes, para sobrar depois da S2a
            base_t = texto()
            extra.append((f"u/G{i}", "infomoney", f"2025-03-{1 + i % 28:02d}T08:00:00+00:00", base_t))
            k = (3, 12, 22)[i % 3]
            extra.append((f"u/G{i}b", "exame", f"2025-04-{1 + i % 28:02d}T09:00:00+00:00", troca(base_t, k)))
        for i in range(30):                   # series do mesmo site: entram na S2a, nunca na S4b
            base_t = texto()
            extra.append((f"u/H{i}", "acionista", f"2025-05-{1 + i % 28:02d}T08:00:00+00:00", base_t))
            k = (3, 12, 22)[i % 3]
            extra.append((f"u/H{i}b", "acionista", f"2025-06-{1 + i % 28:02d}T09:00:00+00:00", troca(base_t, k)))
        linhas_meta, linhas_parq = [], []
        for d in docs:
            linhas_meta.append({"url": d["url"], "fonte": d["fonte"], "janela": "dentro", "escopo": d["escopo"],
                                "data_publicacao_utc": d["data_txt"], "n_chars": len(d["texto"])})
            linhas_parq.append({"url": d["url"], "titulo": "T " + d["url"], "texto": d["texto"]})
        inj = " </script><script>alert(1)</script> & <!-- fim"     # em todos os textos extras: qualquer par sorteado testa o escape
        extra = [(u, f, dt, t + inj) for u, f, dt, t in extra]
        for u, f, dt, t in extra:
            linhas_meta.append({"url": u, "fonte": f, "janela": "dentro", "escopo": "principal", "data_publicacao_utc": dt,
                                "n_chars": len(t)})
            linhas_parq.append({"url": u, "titulo": "T " + u, "texto": t})
        linhas_meta.append({"url": "u/fora", "fonte": "suno", "janela": "depois", "escopo": "principal",
                            "data_publicacao_utc": "2026-09-01T00:00:00+00:00", "n_chars": 5})
        linhas_parq.append({"url": "u/fora", "titulo": "x", "texto": A})
        linhas_parq[0]["texto"] = linhas_parq[0]["texto"] + " </script><script>alert(1)</script> & <!-- fim"
        meta_b = ("\ufeff" + pd.DataFrame(linhas_meta).to_csv(index=False)).encode("utf-8")
        (ent / "cd07b_textos_meta.csv").write_bytes(meta_b)
        pd.DataFrame(linhas_parq).to_parquet(ent / "cd07b_textos.parquet", index=False)
        man = {"janelas_no_corpus": ["dentro", "sem_data"],
               "outputs_sha256": {"cd07b_textos_meta.csv": sha_arquivo(ent / "cd07b_textos_meta.csv"),
                                  "cd07b_textos.parquet": sha_arquivo(ent / "cd07b_textos.parquet")}}
        (ent / "cd07b_textos_manifesto.json").write_text(json.dumps(man), encoding="utf-8")
        me = Path(__file__).resolve()

        def roda(*args: str) -> tuple[int, str]:
            p = subprocess.run([sys.executable, str(me), *args, "--root", str(raiz)], capture_output=True, text=True)
            return p.returncode, p.stdout + p.stderr

        rc_, out = roda("calcular")
        checa(rc_ == 0 and "Para gravar" in out and not (raiz / CALC).exists(), "previa do calcular nao grava")
        checa("fora da janela: 1" in out, "pagina fora da janela nao entra")
        prog = raiz / "prog.json"
        rc_, out = roda("calcular", "--write", "--progresso", str(prog))
        checa(rc_ == 0 and (raiz / CALC / "cd07b_dup_paginas.csv").exists(), "calcular --write grava: " + out[-300:])
        pj = json.loads(prog.read_text(encoding="utf-8")) if prog.exists() else {}
        checa(pj.get("terminado") is True and pj.get("porcentagem") == 100, "progresso chega a 100%")
        conteudo = b"".join((raiz / CALC / n).read_bytes() for n in ("cd07b_dup_paginas.csv", "cd07b_dup_pares.csv"))
        checa(b"qz" not in conteudo, "tabelas do calculo sem texto")
        rc_, out = roda("calcular", "--write")
        checa(rc_ == 2 and "ja existe" in out, "calcular nao sobrescreve")
        # entrada alterada para
        (ent / "cd07b_textos_meta.csv").write_bytes(meta_b + b"\n")
        rc_, out = roda("calcular")
        checa(rc_ == 2 and "nao conferem" in out, "entrada alterada: para")
        (ent / "cd07b_textos_meta.csv").write_bytes(meta_b)
        rc_, out = roda("sortear")
        checa(rc_ == 0 and not (raiz / AUD).exists() and "Sorteados:" in out, "previa do sortear nao grava")
        rc_, out = roda("sortear", "--write")
        checa(rc_ == 0 and (raiz / AUD / "cd07b_dup_pagina.html").exists(), "sortear --write grava: " + out[-300:])
        chave = ler_csv(raiz / AUD / "cd07b_dup_auditoria_chave.csv")
        amostra = ler_csv(raiz / AUD / "cd07b_dup_auditoria.csv")
        man_aud = json.loads((raiz / AUD / MAN_AUD).read_text(encoding="utf-8"))
        cont = {nome: sum(1 for c in chave if c["faixa"] == nome) for nome, _, _ in FAIXAS}
        checa(all(0 < v <= N_FAIXA for v in cont.values()), f"tres faixas na amostra ({cont})")
        checa(all(faixa_de(float(c["jaccard"])) == c["faixa"] for c in chave), "faixa de cada par confere com o Jaccard")
        checa(set(amostra[0]) == set(CAMPOS_AMOSTRA), "amostra (vai ao espelho) sem Jaccard nem faixa")
        checa(not any(c["url_a"] == "u/B_lote" or c["url_b"] == "u/B_lote" for c in chave), "par do mesmo instante fora da auditoria")
        pag = (raiz / AUD / "cd07b_dup_pagina.html").read_text(encoding="utf-8")
        checa("</script><script>alert" not in pag, "texto escapado na pagina")
        checa(not re.search(r"jaccard|faixa|0,[357]-|>=0,7", pag, re.I), "pagina cega: sem Jaccard nem faixa")
        blocos = re.findall(r'<script type="application/json" id="(d\d+)">(.*?)</script>', pag, re.S)
        checa(all("<" not in b_ and ">" not in b_ and "&" not in b_ for _, b_ in blocos), "nenhum < > & cru nos dados da pagina")
        dados = [json.loads(b_) for _, b_ in blocos]
        checa(all("</script><script>alert(1)</script> & <!-- fim" in x["texto1"] and "</script><script>alert(1)</script> & <!-- fim"
                  in x["texto2"] for x, c in zip(dados, chave) if c["url_a"].startswith("u/F") and c["url_b"].startswith("u/F"))
              and any(c["url_a"].startswith("u/F") or c["url_a"].startswith("u/G") for c in chave),
              "texto volta igual depois do escape")
        checa(len(blocos) == len(chave) and all(json.loads(b)["texto1"] and json.loads(b)["texto2"] for _, b in blocos),
              "um bloco com os dois textos por par")
        lados = {c["lado_a"] for c in chave}
        am = {x["item"]: x for x in amostra}
        checa(lados == {"1", "2"} and all((am[c["item"]]["url_texto1"] == (c["url_a"] if c["lado_a"] == "1" else c["url_b"]))
                                          for c in chave), "lado sorteado e respeitado na pagina")
        nota_node = "node ausente: node --check feito nos testes da entrega"
        node = shutil.which("node")
        if node:
            js = re.findall(r"<script>(.*?)</script>", pag, re.S)
            pjs = raiz / "pagina.js"
            pjs.write_text(js[-1], encoding="utf-8")
            pr = subprocess.run([node, "--check", str(pjs)], capture_output=True, text=True)
            checa(pr.returncode == 0, "node --check reprovou o script da pagina: " + pr.stderr[-300:])
            nota_node = "node --check feito"
        # sorteio reproduz
        pop = populacao_auditoria(ler_csv(raiz / CALC / "cd07b_dup_pares.csv"), "separado")
        it2, _ = sortear_auditoria(pop)
        checa([(x["url_a"], x["url_b"], x["lado_a"]) for x in it2] == [(c["url_a"], c["url_b"], int(c["lado_a"])) for c in chave],
              "sorteio reproduz com a mesma semente")

        def rotulos(f_resp, nome="r.csv", sha=None, pular=None):
            ls_ = []
            for c in amostra:
                ch = next(x for x in chave if x["item"] == c["item"])
                if pular and c["item"] == pular:
                    continue
                ls_.append({"item": c["item"], "url_texto1": c["url_texto1"], "url_texto2": c["url_texto2"],
                            "mesma_noticia": f_resp(ch), "observacao": "", "amostra_sha256": sha or man_aud["amostra_sha256"]})
            p = raiz / nome
            p.write_bytes(("\ufeff" + pd.DataFrame(ls_).to_csv(index=False)).encode("utf-8"))
            return str(p)

        p_ok = rotulos(lambda c: "sim" if float(c["jaccard"]) >= 0.5 else "nao")
        rc_, out = roda("avaliar", "--rotulos", p_ok)
        checa(rc_ == 0 and "LIMIAR 0,5 VALIDADO" in out and not (raiz / SAIDA).exists(), "avaliar previa: limiar 0,5")
        # 0,5-0,7 falha (metade nao), >= 0,7 passa -> 0,7
        cont_n = {"n": 0}

        def meio(c):
            if c["faixa"] == "0,5-0,7":
                cont_n["n"] += 1
                return "nao" if cont_n["n"] % 2 else "sim"
            return "sim" if c["faixa"] == ">=0,7" else "nao"
        rc_, out = roda("avaliar", "--rotulos", rotulos(meio, "r2.csv"))
        checa(rc_ == 0 and "LIMIAR 0,7 VALIDADO" in out, "faixa 0,5-0,7 reprovada: limiar sobe para 0,7")
        rc_, out = roda("avaliar", "--rotulos", rotulos(lambda c: "incerto" if c["faixa"] == ">=0,7" else "sim", "r3.csv"))
        checa(rc_ == 0 and "NENHUM LIMIAR VALIDADO" in out, "incerto conta como nao: nenhum limiar")
        rc_, out = roda("avaliar", "--rotulos", rotulos(lambda c: "sim", "r4.csv", pular=amostra[0]["item"]))
        checa(rc_ == 2 and "sem resposta" in out, "resposta faltando: para")
        rc_, out = roda("avaliar", "--rotulos", rotulos(lambda c: "sim", "r5.csv", sha="f" * 64))
        checa(rc_ == 2 and "outra amostra" in out, "respostas de outra amostra: para")
        rc_, out = roda("avaliar", "--rotulos", p_ok, "--write")
        checa(rc_ == 0 and (raiz / SAIDA / "cd07b_dup_marcas.csv").exists(), "avaliar --write grava as marcas: " + out[-300:])
        mk = {x["url"]: x for x in ler_csv(raiz / SAIDA / "cd07b_dup_marcas.csv")}
        checa(mk["u/A_copia"]["quase_duplicata"] == "1" and mk["u/A_copia"]["url_original"] == "u/A"
              and mk["u/A"]["quase_duplicata"] == "0" and mk["u/A_copia"]["limiar"] == "0,5", "marcas finais com o limiar 0,5")
        saida_txt = b"".join((raiz / SAIDA / n).read_bytes() for n in os.listdir(raiz / SAIDA))
        checa(b"qz" not in saida_txt, "saida final sem texto")
        rc_, out = roda("avaliar", "--rotulos", p_ok, "--write")
        checa(rc_ == 2 and "ja existe" in out, "avaliar nao sobrescreve")

        # S4b de ponta a ponta (regra entre_fontes), depois da S2a
        c2, a2, s2 = (CONF["entre_fontes"][k] for k in ("calc", "aud", "saida"))
        checa(len({c2, CALC}) == 2 and len({a2, AUD}) == 2 and len({s2, SAIDA}) == 2 and SEMENTE_S4B != SEMENTE_AUDITORIA,
              "S4b: pastas e semente proprias")
        rc_, out = roda("sortear", "--regra", "entre_fontes")
        checa(rc_ == 2 and "calcular --write --regra entre_fontes" in out, "S4b: sortear antes do calculo v2 para")
        sha_v1 = {n: sha_arquivo(raiz / CALC / n) for n in os.listdir(raiz / CALC)}
        man_v1_p = raiz / CALC / MAN_CALC
        man_v1_b = man_v1_p.read_bytes()
        mv1 = json.loads(man_v1_b)
        mv1["outputs_sha256"]["cd07b_dup_pares.csv"] = "0" * 64
        man_v1_p.write_text(json.dumps(mv1), encoding="utf-8")
        rc_, out = roda("calcular", "--regra", "entre_fontes", "--write")
        checa(rc_ == 3 and "nao reproduz" in out and not (raiz / c2).exists(), "S4b: pares que nao reproduzem: para sem gravar")
        man_v1_p.write_bytes(man_v1_b)
        rc_, out = roda("calcular", "--regra", "entre_fontes", "--write")
        checa(rc_ == 0 and (raiz / c2 / MAN_CALC).exists() and "regra S4b" in out, "S4b: calcular --write grava: " + out[-300:])
        checa("Reproducao da tabela de pares do calculo da S2a" in out and ": igual" in out,
              "S4b: a tabela de pares reproduz a do calculo da S2a")
        checa(sha_v1 == {n: sha_arquivo(raiz / CALC / n) for n in os.listdir(raiz / CALC)}, "S4b: calculo da S2a intacto")
        mc2 = json.loads((raiz / c2 / MAN_CALC).read_text(encoding="utf-8"))
        checa(mc2["parametros"]["regra"] == "entre_fontes" and "S4b" in mc2["proposta"], "S4b: manifesto do calculo com a regra")
        pg2 = {x["url"]: x for x in ler_csv(raiz / c2 / "cd07b_dup_paginas.csv")}
        checa(all(pg2[x["url_parecida_050"]]["fonte"] != x["fonte"] for x in pg2.values() if x["quase_dup_050"] == "1"),
              "S4b: no disco, toda marca aponta para outra fonte")
        checa(pg2["u/D1"]["quase_dup_050"] == "0" and pg2["u/A_copia"]["quase_dup_050"] == "1", "S4b: serie fora, copia dentro")
        checa(ler_csv(raiz / c2 / "cd07b_dup_pares.csv") == ler_csv(raiz / CALC / "cd07b_dup_pares.csv"),
              "S4b: tabela de pares igual a da S2a")
        aud1 = raiz / AUD
        aud1.rename(raiz / "aud_s2a_fora")
        rc_, out = roda("sortear", "--regra", "entre_fontes")
        checa(rc_ == 2 and "auditoria S2a" in out and "nao foi encontrada" in out, "S4b: sem a auditoria S2a, para")
        (raiz / "aud_s2a_fora").rename(aud1)
        am_p = aud1 / "cd07b_dup_auditoria.csv"
        am_b = am_p.read_bytes()
        am_p.write_bytes(am_b + b"\n")
        rc_, out = roda("sortear", "--regra", "entre_fontes")
        checa(rc_ == 2 and "amostra da auditoria S2a nao confere" in out, "S4b: amostra da S2a alterada: para")
        am_p.write_bytes(am_b)
        rc_, out = roda("sortear", "--regra", "entre_fontes", "--write")
        checa(rc_ == 0 and (raiz / a2 / "cd07b_dup_pagina.html").exists(), "S4b: sortear --write grava: " + out[-300:])
        checa("semente 20261205" in out and "so pares entre fontes diferentes" in out, "S4b: tela com a semente e a regra")
        ch2 = ler_csv(raiz / a2 / "cd07b_dup_auditoria_chave.csv")
        vistas = {u for x in amostra for u in (x["url_texto1"], x["url_texto2"])}
        checa(ch2 and all(c["fonte_a"] != c["fonte_b"] for c in ch2), "S4b: so pares entre fontes na amostra")
        checa(not any(c["url_a"] in vistas or c["url_b"] in vistas for c in ch2), "S4b: nenhuma pagina da S2a na amostra")
        cont2 = {nome: sum(1 for c in ch2 if c["faixa"] == nome) for nome, _, _ in FAIXAS}
        checa(all(v > 0 for v in cont2.values()), f"S4b: tres faixas na amostra ({cont2})")
        ma2 = json.loads((raiz / a2 / MAN_AUD).read_text(encoding="utf-8"))
        checa(ma2["semente"] == SEMENTE_S4B and ma2["regra"] == "entre_fontes" and ma2["paginas_excluidas"] == len(vistas)
              and ma2["amostra_s2a_sha256"] == man_aud["amostra_sha256"], "S4b: manifesto do sorteio")
        pag2 = (raiz / a2 / "cd07b_dup_pagina.html").read_text(encoding="utf-8")
        checa('a.download = "cd07b_dup_s4b_rotulos.csv"' in pag2 and 'a.download = "cd07b_dup_rotulos.csv"' in pag,
              "S4b: a pagina baixa outro arquivo; a da S2a nao mudou")
        checa(not re.search(r"jaccard|faixa|0,[357]-|>=0,7", pag2, re.I), "S4b: pagina cega")
        bl2 = re.findall(r'<script type="application/json" id="d\d+">(.*?)</script>', pag2, re.S)
        checa(bl2 and all("<" not in b_ and ">" not in b_ and "&" not in b_ for b_ in bl2)
              and "</script><script>alert" not in pag2, "S4b: texto escapado na pagina")
        pop_s4b = populacao_auditoria(ler_csv(raiz / c2 / "cd07b_dup_pares.csv"), "separado", "entre_fontes", frozenset(vistas))
        it3, _ = sortear_auditoria(pop_s4b, SEMENTE_S4B)
        checa([(x["url_a"], x["url_b"], x["lado_a"]) for x in it3] == [(c["url_a"], c["url_b"], int(c["lado_a"])) for c in ch2],
              "S4b: sorteio reproduz com a semente 20261205")
        am2 = ler_csv(raiz / a2 / "cd07b_dup_auditoria.csv")

        def rot2(f_resp, nome):
            ls_ = [{"item": c["item"], "url_texto1": c["url_texto1"], "url_texto2": c["url_texto2"],
                    "mesma_noticia": f_resp(next(x for x in ch2 if x["item"] == c["item"])), "observacao": "",
                    "amostra_sha256": ma2["amostra_sha256"]} for c in am2]
            q = raiz / nome
            q.write_bytes(("\ufeff" + pd.DataFrame(ls_).to_csv(index=False)).encode("utf-8"))
            return str(q)
        rc_, out = roda("avaliar", "--regra", "entre_fontes", "--rotulos", p_ok)
        checa(rc_ == 2 and "outra amostra" in out, "S4b: respostas da S2a nao servem")
        p2 = rot2(lambda c: "sim" if float(c["jaccard"]) >= 0.5 else "nao", "s4b.csv")
        rc_, out = roda("avaliar", "--regra", "entre_fontes", "--rotulos", p2)
        checa(rc_ == 0 and "S4b: LIMIAR 0,5 VALIDADO" in out and "auditoria cega S4b" in out and not (raiz / s2).exists(),
              "S4b: avaliar previa: " + out[-200:])
        rc_, out = roda("avaliar", "--regra", "entre_fontes", "--rotulos", p2, "--write")
        checa(rc_ == 0 and (raiz / s2 / "cd07b_dup_marcas.csv").exists(), "S4b: avaliar --write grava as marcas")
        mk2 = ler_csv(raiz / s2 / "cd07b_dup_marcas.csv")
        fonte_de = {x["url"]: x["fonte"] for x in mk2}
        checa(all(fonte_de[x["url_parecida"]] != x["fonte"] for x in mk2 if x["quase_duplicata"] == "1")
              and any(x["quase_duplicata"] == "1" for x in mk2), "S4b: marcas finais so entre fontes")
        ms2 = json.loads((raiz / s2 / MAN_SAIDA).read_text(encoding="utf-8"))
        checa(ms2.get("s4b_aprovada") is True and ms2["regra"] == "entre_fontes" and "s2a_aprovada" not in ms2,
              "S4b: manifesto do resultado")
        checa(json.loads((raiz / SAIDA / MAN_SAIDA).read_text(encoding="utf-8")).get("s2a_aprovada") is True,
              "S2a: resultado anterior intacto")
        rc_, out = roda("avaliar", "--regra", "entre_fontes", "--rotulos", p2, "--write")
        checa(rc_ == 2 and "ja existe" in out, "S4b: avaliar nao sobrescreve")
        # calculo com a regra errada na pasta da S4b: para
        shutil.move(str(raiz / c2), str(raiz / "c2_fora"))
        shutil.copytree(raiz / CALC, raiz / c2)
        try:
            ler_calculo(raiz, "entre_fontes")
            checa(False, "S4b: calculo de outra regra para")
        except Parada as e_:
            checa("outra regra" in str(e_), "S4b: calculo de outra regra para")

    if falhas:
        for f_ in falhas:
            print("FALHOU:", f_)
        print(f"CD07b-DUP-TESTE: REPROVADO ({len(falhas)} de {checks[0]} verificacoes falharam)")
        return 1
    print(f"CD07b-DUP-TESTE: APROVADO ({checks[0]} verificacoes; {nota_node}; projeto real nao foi tocado)")
    return 0


# ----------------------------------------------------------------- linha de comando

def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if "--self-test" in argv:
        return self_test()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("calcular")
    c.add_argument("--root", default=".")
    c.add_argument("--entrada", default=ENTRADA_PADRAO)
    c.add_argument("--lote", default=LOTE_PADRAO, choices=LOTES)
    c.add_argument("--progresso")
    c.add_argument("--regra", default=REGRA_PADRAO, choices=REGRAS)
    c.add_argument("--write", action="store_true")
    s = sub.add_parser("sortear")
    s.add_argument("--root", default=".")
    s.add_argument("--regra", default=REGRA_PADRAO, choices=REGRAS)
    s.add_argument("--write", action="store_true")
    v = sub.add_parser("avaliar")
    v.add_argument("--root", default=".")
    v.add_argument("--rotulos", required=True)
    v.add_argument("--regra", default=REGRA_PADRAO, choices=REGRAS)
    v.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    try:
        return {"calcular": executar_calcular, "sortear": executar_sortear, "avaliar": executar_avaliar}[a.cmd](a)
    except Parada as e:
        print(f"PARE: {e}")
        return e.codigo


if __name__ == "__main__":
    sys.exit(main())
