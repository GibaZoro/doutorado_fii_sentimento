#!/usr/bin/env python3
"""CD05 v3 - selecao, versoes e segmentacao em frases do FNET na escala dos 346 FIIs (cd04_v4 -> cd05_v3).

Parte A da proposta do script 25 (claude/proposta_cd25_vinculo_fii_v1.md), aprovada em 03/12/2026, 10h29
("ok Z0a a Z8a"). Este script NAO reescreve as regras do CD05: importa o script instalado da revisao 2.1.0
(scripts/cd05_selecionar_segmentar_fnet.py, conferido pelo sha256) e usa as mesmas funcoes de grupos (S1),
familias de versoes (S2), segmentacao e marcas (S3, A1 a A3). A 2.1.0 continua instalada (o CD06 usa).

O que muda em relacao a 2.1.0, e so isto:
  1. Escala (implementacao, sem mudar o metodo):
     - documentos lidos do parquet em blocos e segmentados em paralelo (processos), com gravacao em disco;
     - repetida_fii e padrao_entre_fiis calculadas numa passada numerica (chave da frase, FII e data), com a
       mesma definicao da 2.1.0: so documentos anteriores; documentos com o mesmo available_at sao um lote e
       nao se enxergam; padrao = chave vista antes em >= 3 outros FIIs;
     - ligacao de versoes (S2) da 2.1.0 com os shingles guardados como hash de 64 bits (blake2b), calculados
       so para os documentos das chaves de familia com reapresentacao; mesmo resultado, salvo colisao de hash
       (probabilidade desprezivel);
     - trava de memoria: para sem publicar se a memoria disponivel cair abaixo de 1,5 GiB.
  2. A4 (Z2a) - letras espacadas: unidade com 4 ou mais letras isoladas em sequencia, separadas por espaco
     ("P E R G U N T A S", "* C o n s i d e r a ..."), recebe a marca letras_espacadas e sai da narrativa.
     Coluna nova no fim da tabela de frases; as colunas da 2.1.0 nao mudam.

Conferencias:
  V-E0 do CD05 (automatica, na previa e antes de publicar; criterio da proposta): os documentos do piloto
  (cd05_v2), processados sozinhos por este script, tem de sair com as mesmas unidades (texto, ordem, pagina)
  e as mesmas marcas locais (tabela, titulo, fragmento, margem, curta) da cd05_v2; a unica excecao sao as
  unidades com a marca A4, listadas. O resto (fonte do texto, marcas do passado, narrativa e nova fora da A4,
  grupos, usos e familias) e comparado e relatado como descritivo, sem parar: pode mudar se o inventario do
  CD03 v2 trouxer status novos. Na escala, as marcas do passado e as familias dos documentos do piloto podem
  mudar (agora ha 346 fundos antes de cada data): a diferenca e contada.
  Equivalencia com a 2.1.0: o self-test roda a 2.1.0 inteira na escala sintetica e confere tudo, coluna a coluna.
  V8' e V9' (Z1a, rotulagem humana nos 326 fundos novos = documentos fora do piloto, como na V5 do CD04):
    V8' 30 unidades narrativas de G1/G2 dos fundos novos (semente 20261222); pergunta igual a Q1 do 26-A
        (OK, CORTADA, GRUDADAS, ILEGIVEL, INCERTO); criterio: OK >= 0,90 (INCERTO conta como nao);
    V9' 30 pares de versoes ligados nos fundos novos (semente 20261223); rotulos da V9 1.0.1; criterio:
        (MESMO_DOCUMENTO + ARQUIVO_TROCADO) / 30 >= 0,90 (INCERTO conta como nao).
  Reprovacao volta como decisao, sem ajuste automatico.

Uso (raiz do projeto, .venv_gilberto ativo):
  python scripts/cd05v3_fnet_346.py --self-test --root .
  python scripts/cd05v3_fnet_346.py segmentar [--processos 12]            # previa: checagens, V-E0, estimativa
  python scripts/cd05v3_fnet_346.py segmentar --write [--processos 12]    # V-E0 de novo + escala + publica cd05_v3
  python scripts/cd05v3_fnet_346.py sortear-auditoria [--write]           # V8' e V9' (planilha, chave, pagina)
  python scripts/cd05v3_fnet_346.py avaliar --rotulos <csv> [--write]     # resultado de V8' e V9'
"""
from __future__ import annotations

import argparse
import csv
import gc
import hashlib
import html
import importlib.util
import io
import json
import math
import multiprocessing as mp
import os
import platform
import random
import re
import shutil
import signal
import sys
import tempfile
import threading
import time
import traceback
import unicodedata
from collections import Counter, deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

VERSAO = "CD05_v3"
REVISAO_SCRIPT = "1.0.1"
SHA_CD05_210 = "695096c00ccf816140fc5fd1b5b3eb89ad7929a6202e01fa22a0dd3e02b7689d"
CD05_210_PADRAO = "scripts/cd05_selecionar_segmentar_fnet.py"
CD03_PADRAO = "data/text_corpus/registry/cd03_v2"
CD04_PADRAO = "data/text_corpus/registry/cd04_v4"
AUD_V2V4_PADRAO = "data/text_corpus/registry/cd04_v3_auditoria/cd04_avaliacao_v2_v4.json"
AUD_V5_PADRAO = "data/text_corpus/registry/cd04_v4_auditoria_v5/cd04_avaliacao_v5.json"
PILOTO_PADRAO = "data/text_corpus/registry/cd05_v2"
SAIDA_PADRAO = "data/text_corpus/registry/cd05_v3"
SAIDA_AMOSTRA = "data/text_corpus/registry/cd05_v3_auditoria_amostra"
SAIDA_AVALIACAO = "data/text_corpus/registry/cd05_v3_auditoria"
MODELO_PADRAO = "scripts/modelo_cd05v3.html"
ARQUIVO_ROTULADO = "cd05_v3_auditoria_rotulada.csv"

LOTE_DOCS = 48                    # documentos por tarefa de segmentacao
LIMIAR_MEMORIA_GIB = 1.5          # trava ao vivo: para abaixo disto (memoria disponivel do sistema)
BYTES_POR_UNIDADE = 250           # teto da memoria por unidade no processo principal: 190 B medidos numa base sintetica do
                                  # tamanho real (15,4 milhoes de unidades), com margem; a medida do piloto inclui custos
                                  # fixos (leitura, alocador) e so e usada quando fica abaixo deste teto
FATOR_ESTIMATIVA = 1.25           # margem sobre a memoria por unidade medida no piloto
MIN_UNIDADES_MEDIDA = 100_000     # piloto menor que isto: usa BYTES_POR_UNIDADE (os custos fixos dominariam a medida)
INTERVALO_VIGIA_S = 0.25          # o supervisor confere a memoria disponivel a cada 0,25 s, em todas as fases
SUPERVISIONAR = True              # segmentar roda num processo filho vigiado (trava de memoria em todas as fases)
ES_TTY: Optional[bool] = None     # no filho: a tela do pai e um terminal? (o filho escreve num cano)
_TESTE_MATAR_EM: Optional[str] = None   # so no self-test: o filho se mata (SIGKILL) ao entrar nesta fase
_TESTE_PAUSAR_EM: Optional[str] = None  # so no self-test: o filho espera 5 s ao entrar nesta fase
FRACAO_ESTIMATIVA = 0.85          # a previa para se a estimativa passar de 85% da memoria disponivel

SEMENTE_V8L, SEMENTE_V9L = 20261222, 20261223
N_V8L, N_V9L = 30, 30
CRITERIO_V8L, CRITERIO_V9L = 0.90, 0.90
ROTULOS_S = ("OK", "CORTADA", "GRUDADAS", "ILEGIVEL", "INCERTO")
ROTULOS_C = ("MESMO_DOCUMENTO", "ARQUIVO_TROCADO", "DOCUMENTO_DIFERENTE", "INCERTO")
LIGACAO_CERTA = ("MESMO_DOCUMENTO", "ARQUIVO_TROCADO")

# A4 (Z2a): 4 ou mais letras isoladas em sequencia, separadas por espaco simples (a segmentacao colapsa espacos).
RE_LETRAS_ESPACADAS = re.compile(r"(?<!\S)(?:[^\W\d_] ){3,}[^\W\d_](?!\S)")

COLS_210 = ["id", "grupo", "uso", "ordem", "pagina", "fonte_texto", "tipo_unidade", "texto", "n_chars", "n_palavras",
            "chave", "repetida_doc", "repetida_fii", "padrao_entre_fiis", "tabela_numero", "titulo", "fragmento",
            "margem_pagina", "curta", "narrativa", "nova"]
COLS_FRASES = COLS_210 + ["letras_espacadas"]
COLS_PARTE = ["id", "ordem", "pagina", "fonte_texto", "tipo_unidade", "texto", "n_chars", "n_palavras", "chave",
              "repetida_doc", "tabela_numero", "titulo", "fragmento", "margem_pagina", "curta", "letras_espacadas"]
SCHEMA_PARTE = pa.schema([("id", pa.int64()), ("ordem", pa.int64()), ("pagina", pa.int64()),
                          ("fonte_texto", pa.string()), ("tipo_unidade", pa.string()), ("texto", pa.large_string()),
                          ("n_chars", pa.int64()), ("n_palavras", pa.int64()), ("chave", pa.int64()),
                          ("repetida_doc", pa.bool_()), ("tabela_numero", pa.bool_()), ("titulo", pa.bool_()),
                          ("fragmento", pa.bool_()), ("margem_pagina", pa.bool_()), ("curta", pa.bool_()),
                          ("letras_espacadas", pa.bool_())])
SEL_DEPENDE_A4 = ("n_narrativas", "n_novas", "chars_narrativas", "chars_novas")
# V-E0 (proposta, Parte A): o piloto sozinho tem de sair com as mesmas unidades (texto, ordem e pagina) e as mesmas
# marcas locais da cd05_v2; as colunas abaixo sao funcoes do texto do documento. O resto e comparado e relatado
# (descritivo): fonte do texto, grupo e uso, marcas do passado, narrativa e nova fora da A4 e a tabela de selecao.
COLS_VE0_CRITERIO = ("id", "ordem", "pagina", "texto", "tipo_unidade", "n_chars", "n_palavras", "chave", "repetida_doc",
                     "tabela_numero", "titulo", "fragmento", "margem_pagina", "curta")

CAMPOS_AUDITORIA = ["ordem", "pergunta", "id", "ordem_unidade", "id_anterior", "fiis", "categoria", "tipo",
                    "data_entrega", "metadados", "texto", "contexto_antes", "contexto_depois", "texto_anterior",
                    "rotulos_validos", "rotulo", "observacao"]
CAMPOS_CHAVE = ["ordem", "amostra", "pergunta", "id", "ordem_unidade", "id_anterior", "grupo", "ligacao",
                "similaridade"]
CHARS_EXCERTO_V9 = 2500

M5: Any = None                    # modulo do CD05 2.1.0 (carregado e conferido pelo sha256)
_SH: dict[int, np.ndarray] = {}   # shingles (hash) dos documentos das chaves de familia com reapresentacao


LOG: Any = None                   # arquivo de log (--log): as mensagens vao para a tela e para o log


def say(*partes: Any, end: str = "\n", flush: bool = True) -> None:
    s = " ".join(str(x) for x in partes)
    sys.stdout.write(s + end)
    sys.stdout.flush()
    if LOG is not None:
        LOG.write(s + end)
        LOG.flush()


class Parada(Exception):
    def __init__(self, msg: str, codigo: int = 2):
        super().__init__(msg)
        self.codigo = codigo


# ----------------------------------------------------------------- utilitarios

def agora_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with Path(p).open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def json_bytes(obj: Any) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n").encode("utf-8")


def txt(v: Any) -> str:
    if v is None:
        return ""
    try:
        if bool(pd.isna(v)):
            return ""
    except (TypeError, ValueError):
        pass
    return str(v)


def memoria_disponivel_gib() -> Optional[float]:
    try:
        with open("/proc/meminfo", encoding="ascii") as f:
            for linha in f:
                if linha.startswith("MemAvailable:"):
                    return int(linha.split()[1]) / (1024 ** 2)
    except OSError:
        return None
    return None


def _status_kib(chave: str) -> Optional[int]:
    try:
        with open("/proc/self/status", encoding="ascii") as f:
            for linha in f:
                if linha.startswith(chave + ":"):
                    return int(linha.split()[1])
    except OSError:
        return None
    return None


def zerar_pico_rss() -> bool:
    """Zera o pico de memoria residente do processo (VmHWM), se o kernel permitir (clear_refs 5)."""
    try:
        with open("/proc/self/clear_refs", "w", encoding="ascii") as f:
            f.write("5")
        return True
    except OSError:
        return False


def pico_memoria_gib() -> float:
    """Pico de memoria residente (GiB) do processo principal e dos filhos ja terminados."""
    import resource
    a = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    b = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return (a + b) / (1024 ** 2)


class Giro:
    """Indicador girando com o tempo decorrido, para as fases sem porcentagem conhecida (so na tela do terminal)."""

    def __init__(self, titulo: str):
        self.titulo, self.th = titulo, None

    def __enter__(self) -> "Giro":
        self.t0, self.parar = time.time(), threading.Event()
        if _TESTE_MATAR_EM and _TESTE_MATAR_EM in self.titulo:
            os.kill(os.getpid(), signal.SIGKILL)
        if _TESTE_PAUSAR_EM and _TESTE_PAUSAR_EM in self.titulo:
            time.sleep(5)
        if (ES_TTY if ES_TTY is not None else sys.stdout.isatty()):
            self.th = threading.Thread(target=self._girar, daemon=True)
            self.th.start()
        return self

    def _girar(self) -> None:
        i = 0
        while not self.parar.wait(0.2):
            sys.stdout.write("\r[" + "|/-\\"[i % 4] + f"] {self.titulo}  {int(time.time() - self.t0)} s\033[K")
            sys.stdout.flush()
            i += 1

    def __exit__(self, tipo, valor, tb) -> bool:
        self.parar.set()
        if self.th is not None:
            self.th.join()
            sys.stdout.write("\r\033[K")
        say(f"[{'ok' if tipo is None else 'ERRO'}] {self.titulo}  {int(time.time() - self.t0)} s")
        return False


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
        if feito >= self.total and forcar:
            sys.stdout.write("\n")
            sys.stdout.flush()
            if LOG is not None:
                LOG.write(f"{self.rotulo}: {feito} de {self.total} em {int(dec)} s\n")
                LOG.flush()


def carregar_cd05(caminho: Path) -> Any:
    if not caminho.is_file():
        raise Parada(f"script do CD05 2.1.0 nao encontrado: {caminho}")
    sha = sha256_arquivo(caminho)
    if sha != SHA_CD05_210:
        raise Parada(f"o script do CD05 instalado nao e a revisao 2.1.0 (sha256 {sha[:12]}..., esperado {SHA_CD05_210[:12]}...)")
    spec = importlib.util.spec_from_file_location("cd05_210", caminho)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    if m.REVISAO_SCRIPT != "2.1.0":
        raise Parada("o CD05 carregado nao declara a revisao 2.1.0")
    return m


def letras_espacadas(texto: str) -> bool:
    return RE_LETRAS_ESPACADAS.search(texto) is not None


# ----------------------------------------------------------------- shingles em hash (S2 da 2.1.0)

def shingles_hash(texto: str) -> np.ndarray:
    """Os mesmos shingles da 2.1.0 (m5.shingles), guardados como hash blake2b de 8 bytes (uint64 ordenado)."""
    palavras = M5.RE_PALAVRA.findall(M5.RE_DIGITOS.sub("0", unicodedata.normalize("NFKC", texto).lower()))
    w = M5.SHINGLE_PALAVRAS
    if not palavras:
        return np.zeros(0, dtype=np.uint64)
    if len(palavras) < w:
        sh = [" ".join(palavras)]
    else:
        sh = {" ".join(palavras[i:i + w]) for i in range(len(palavras) - w + 1)}
    return np.unique(np.fromiter((int.from_bytes(hashlib.blake2b(s.encode("utf-8"), digest_size=8).digest(), "big")
                                  for s in sh), dtype=np.uint64))


class _Texto:
    """Substituto do texto do documento nas funcoes da 2.1.0 que so usam o tamanho (len) ou os shingles."""
    __slots__ = ("id", "n")

    def __init__(self, i: int, n: int):
        self.id, self.n = i, n

    def __len__(self) -> int:
        return self.n


class _Sh:
    __slots__ = ("a",)

    def __init__(self, a: np.ndarray):
        self.a = a


def _shingles_cache(texto: Any) -> _Sh:
    if not isinstance(texto, _Texto):
        raise RuntimeError("shingles pedidos para um texto inesperado")
    if texto.id not in _SH:
        raise RuntimeError(f"shingles do documento {texto.id} nao foram calculados (chave de familia sem reapresentacao?)")
    return _Sh(_SH[texto.id])


def _semelhanca_hash(a: _Sh, b: _Sh) -> Optional[float]:
    if a.a.size == 0 or b.a.size == 0:
        return None
    inter = np.intersect1d(a.a, b.a, assume_unique=True).size
    return round(inter / (a.a.size + b.a.size - inter), 4)


def ligar_versoes_hash(docs: list[dict]) -> dict[int, dict]:
    """S2 da 2.1.0 (m5.ligar_versoes, sem mudanca), com os shingles lidos do cache de hashes."""
    orig = (M5.shingles, M5.semelhanca)
    M5.shingles, M5.semelhanca = _shingles_cache, _semelhanca_hash
    try:
        return M5.ligar_versoes(docs)
    finally:
        M5.shingles, M5.semelhanca = orig


# ----------------------------------------------------------------- entradas

def conferir_manifesto(base: Path, arquivos: list[str], nome: str = "cd04_manifesto.json") -> tuple[dict, dict]:
    man_p = base / nome
    if not man_p.is_file():
        raise Parada(f"manifesto ausente: {man_p}")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    insumos = {str(man_p): sha256_arquivo(man_p)}
    for a in arquivos:
        p = base / a
        if not p.is_file():
            raise Parada(f"entrada ausente: {p}")
        sha = sha256_arquivo(p)
        if (man.get("outputs_sha256") or {}).get(a) != sha:
            raise Parada(f"{p} difere do sha256 registrado no manifesto")
        insumos[str(p)] = sha
    return man, insumos


def ler_entradas(raiz: Path, a: argparse.Namespace) -> dict:
    b4, b3, bp = raiz / a.cd04, raiz / a.cd03, raiz / a.piloto
    man4, ins = conferir_manifesto(b4, ["cd04_documentos.parquet", "cd04_paginas.parquet", "cd04_documento_fii.parquet"])
    if man4.get("versao_metodologica") != "CD04_v4":
        raise Parada(f"{a.cd04} nao e a publicacao CD04_v4 (versao {man4.get('versao_metodologica')})")
    if (man4.get("ve0") or {}).get("aprovado") is not True or "escala346" not in man4:
        raise Parada("a cd04_v4 nao tem a V-E0 aprovada no manifesto (escala dos 346)")
    for rel, chaves in ((a.aud_v2v4, ("v2", "v4")), (a.aud_v5, ("v5",))):
        p = raiz / rel
        if not p.is_file():
            raise Parada(f"avaliacao do CD04 ausente: {p}")
        av = json.loads(p.read_text(encoding="utf-8"))
        for k in chaves:
            if (av.get(k) or {}).get("aprovado") is not True:
                raise Parada(f"{k.upper()}' do CD04 nao aprovada ({p})")
        ins[str(p)] = sha256_arquivo(p)
    man3, ins3 = conferir_manifesto(b3, ["cd03_inventario_fnet.parquet"], nome="cd03_manifesto.json")
    ins.update(ins3)
    _, insp = conferir_manifesto(bp, ["cd05_documentos_selecao.parquet", "cd05_frases.parquet"], nome="cd05_manifesto.json")
    ins.update(insp)

    cols_doc = ["id", "categoria", "tipo", "especie", "status", "versao", "available_at", "data_entrega_local",
                "data_referencia", "fiis", "cnpjs", "motivo_fora_cd02", "classe_extracao", "com_ocr"]
    nomes = pq.read_schema(str(b4 / "cd04_documentos.parquet")).names
    faltam = [c for c in cols_doc + ["texto"] if c not in nomes]
    if faltam:
        raise Parada(f"cd04_documentos sem colunas {faltam}")
    d = pd.read_parquet(b4 / "cd04_documentos.parquet", columns=cols_doc)
    docs = []
    for r in d.to_dict("records"):
        disp = txt(r["available_at"])
        docs.append({"id": int(r["id"]), "categoria": txt(r["categoria"]), "tipo": txt(r["tipo"]),
                     "especie": txt(r["especie"]), "status": txt(r["status"]), "versao": txt(r["versao"]),
                     "available_at": disp, "ts": pd.Timestamp(disp).tz_convert("UTC") if disp else None,
                     "data_entrega_local": txt(r["data_entrega_local"]), "data_referencia": txt(r["data_referencia"]),
                     "fiis": txt(r["fiis"]), "cnpjs": txt(r["cnpjs"]), "motivo_fora_cd02": txt(r["motivo_fora_cd02"]),
                     "classe_extracao": txt(r["classe_extracao"]),
                     "com_ocr": txt(r["com_ocr"]).strip().lower() in ("true", "1")})
    if len({x["id"] for x in docs}) != len(docs):
        raise Parada("cd04_documentos com id duplicado")

    p = pd.read_parquet(b4 / "cd04_paginas.parquet", columns=["id", "pagina", "qualidade_final", "fonte_texto"])
    ok = p["qualidade_final"].astype("string").isin(list(M5.QUALIDADES_TEXTO)).fillna(False).to_numpy(bool)
    p = p.loc[ok].sort_values(["id", "pagina"])
    paginas: dict[int, list[tuple[int, str]]] = {}
    for i, g in p.groupby("id", sort=False):
        paginas[int(i)] = list(zip(g["pagina"].astype(int).tolist(), [txt(x) for x in g["fonte_texto"].tolist()]))

    f = pd.read_parquet(b4 / "cd04_documento_fii.parquet", columns=["id", "FII"])
    fiis_doc: dict[int, list[str]] = {}
    for i, fii in zip(f["id"].tolist(), f["FII"].tolist()):
        if txt(fii):
            lst = fiis_doc.setdefault(int(i), [])
            if txt(fii) not in lst:
                lst.append(txt(fii))

    inv = pd.read_parquet(b3 / "cd03_inventario_fnet.parquet")
    precisa = ["id", "modalidade", "descricaoModalidade", "descricaoStatus"]
    faltam = [c for c in precisa if c not in inv.columns]
    if faltam:
        raise Parada(f"inventario do CD03 sem colunas {faltam}")
    ids = {x["id"] for x in docs}
    inv = inv.loc[inv["id"].astype("int64").isin(ids), precisa]
    meta: dict[int, dict] = {}
    for r in inv.to_dict("records"):
        i = int(r["id"])
        m = {"modalidade": txt(r["modalidade"]).strip().upper(), "descricao_modalidade": txt(r["descricaoModalidade"]),
             "descricao_status": txt(r["descricaoStatus"])}
        if i in meta and meta[i] != m:
            raise Parada(f"inventario do CD03 com metadados divergentes para o id {i}")
        meta[i] = m
    sem = [x["id"] for x in docs if x["id"] not in meta]
    if sem:
        raise Parada(f"{len(sem)} documentos da cd04_v4 sem linha no inventario do CD03: {sem[:10]}")
    for x in docs:
        x.update(meta[x["id"]])

    sel_p = pd.read_parquet(bp / "cd05_documentos_selecao.parquet")
    piloto = set(int(i) for i in sel_p["id"].tolist())
    faltam_p = sorted(piloto - ids)
    if faltam_p:
        raise Parada(f"{len(faltam_p)} documentos do piloto (cd05_v2) nao estao na cd04_v4: {faltam_p[:10]}")
    return {"docs": docs, "paginas": paginas, "fiis_doc": fiis_doc, "insumos": ins, "piloto": piloto,
            "caminho_docs": b4 / "cd04_documentos.parquet", "caminho_piloto": bp}


def checar_grupos_e_datas(docs: list[dict]) -> dict:
    sem_grupo = sorted({(d["categoria"], d["tipo"]) for d in docs if M5.grupo_de(d["categoria"], d["tipo"]) is None})
    if sem_grupo:
        lista = "\n".join(f"  - categoria '{c}', tipo '{t}' ({sum(1 for d in docs if (d['categoria'], d['tipo']) == (c, t))} documentos)"
                          for c, t in sem_grupo)
        raise Parada("categoria/tipo sem grupo definido na escala (regra da 2.1.0: decisao registrada antes de seguir; "
                     f"nada publicado):\n{lista}", codigo=3)
    sem_data = [d["id"] for d in docs if d["ts"] is None and not d["motivo_fora_cd02"]]
    if sem_data:
        raise Parada(f"documentos do CD02 sem available_at: {sem_data[:10]}")
    return dict(Counter((d["categoria"], d["tipo"]) for d in docs).most_common())


def ids_com_shingles(docs: list[dict]) -> set[int]:
    """Documentos cujas chaves de familia tem alguma reapresentacao: so neles a S2 pode pedir shingles."""
    reap_chaves = set()
    for d in docs:
        if d["modalidade"] in M5.MODALIDADES_REAPRESENTACAO or M5.versao_int(d["versao"]) > 1:
            reap_chaves.add(M5.chave_familia(d))
    return {d["id"] for d in docs if M5.chave_familia(d) in reap_chaves}


# ----------------------------------------------------------------- passo 1: segmentacao em paralelo

COLS_NUM = ("id", "chave", "n_chars", "tabela_numero", "titulo", "fragmento", "margem_pagina", "curta", "letras_espacadas")


def _tarefa(args: tuple) -> dict:
    """Segmenta um lote de documentos com a funcao da 2.1.0 (m5.segmentar_documentos) e marca a A4.
    O texto das unidades vai direto para um parquet do lote (pasta temporaria); ao processo principal voltam so numeros."""
    k, ids, textos, mapas, segmentar, precisa_sh, pasta_partes = args
    docs = [{"id": i, "texto": t, "motivo_fora_cd02": "" if s else "fora"} for i, t, s in zip(ids, textos, segmentar)]
    col, faixa, ctrl = M5.segmentar_documentos(docs, {i: m for i, m in zip(ids, mapas) if m is not None})
    col["letras_espacadas"] = [letras_espacadas(t) for t in col["texto"]]
    local = [not (a or b or c or d or e or f) for a, b, c, d, e, f in zip(
        col["tabela_numero"], col["titulo"], col["fragmento"], col["margem_pagina"], col["curta"], col["letras_espacadas"])]
    fontes = Counter(f"{fo or 'sem_pagina'}|{'narrativa' if n else 'outra'}" for fo, n in zip(col["fonte_texto"], local))
    sh = {i: shingles_hash(t) for i, t in zip(ids, textos) if i in precisa_sh}
    n = len(col["id"])
    if n:
        pq.write_table(pa.table({c: col[c] for c in COLS_PARTE}, schema=SCHEMA_PARTE),
                       str(Path(pasta_partes) / f"{k:07d}.parquet"), compression="zstd")
    num = {c: np.asarray(col[c], dtype=(np.int64 if c in ("id", "chave", "n_chars") else bool)) for c in COLS_NUM}
    return {"k": k, "n": n, "num": num, "faixa": faixa, "ctrl": ctrl,
            "n_chars_texto": {i: len(t) for i, t in zip(ids, textos)}, "sh": sh, "fontes": dict(fontes)}


def arquivos_partes(pasta: Path) -> list[Path]:
    return sorted(Path(pasta).glob("*.parquet"))


def ler_partes(pasta: Path, colunas: Optional[list[str]] = None) -> pa.Table:
    """As unidades gravadas pelos lotes, na ordem dos lotes (= ordem dos arrays numericos)."""
    fs = arquivos_partes(pasta)
    sch = SCHEMA_PARTE if colunas is None else pa.schema([SCHEMA_PARTE.field(c) for c in colunas])
    if not fs:
        return sch.empty_table()
    return pa.concat_tables([pq.read_table(str(f), columns=colunas, schema=SCHEMA_PARTE).select(sch.names) for f in fs])


def iterar_blocos(pasta: Path, alvo: int = 200_000):
    """Blocos de cerca de 'alvo' unidades, na ordem dos lotes."""
    buf, n = [], 0
    for f in arquivos_partes(pasta):
        t = pq.read_table(str(f), schema=SCHEMA_PARTE)
        buf.append(t)
        n += t.num_rows
        if n >= alvo:
            yield pa.concat_tables(buf).combine_chunks()
            buf, n = [], 0
    if buf:
        yield pa.concat_tables(buf).combine_chunks()


def iterar_lotes(caminho: Path, docs_por_id: dict[int, dict], paginas: dict, manter: Optional[set], precisa_sh: set,
                 pasta_partes: Path):
    anterior = None
    k = 0
    pf = pq.ParquetFile(str(caminho))
    buf_i, buf_t = [], []

    def lote():
        nonlocal k
        mapas = [paginas.get(i) for i in buf_i]
        seg = [not docs_por_id[i]["motivo_fora_cd02"] for i in buf_i]
        k += 1
        return (k, list(buf_i), list(buf_t), mapas, seg, {i for i in buf_i if i in precisa_sh}, str(pasta_partes))

    for rb in pf.iter_batches(batch_size=LOTE_DOCS, columns=["id", "texto"]):
        for i, t in zip(rb.column("id").to_pylist(), rb.column("texto").to_pylist()):
            i = int(i)
            if anterior is not None and i <= anterior:
                raise Parada(f"cd04_documentos fora da ordem de id ({i} depois de {anterior})")
            anterior = i
            if manter is not None and i not in manter:
                continue
            if i not in docs_por_id:
                raise Parada(f"documento {i} do parquet sem metadados")
            buf_i.append(i)
            buf_t.append(txt(t))
            if len(buf_i) >= LOTE_DOCS:
                yield lote()
                buf_i, buf_t = [], []
    if buf_i:
        yield lote()


def segmentar_em_paralelo(ent: dict, manter: Optional[set], pasta_tmp: Path, processos: int,
                          precisa_sh: set, rotulo: str) -> dict:
    """Passo 1. Os lotes gravam as unidades (com texto) em parquets temporarios; aqui ficam so arrays numericos."""
    docs_por_id = {d["id"]: d for d in ent["docs"]}
    alvo = len(docs_por_id) if manter is None else len(manter)
    parte = pasta_tmp / f"unidades_{rotulo}"
    parte.mkdir()
    num = {c: [] for c in COLS_NUM}
    faixa: dict[int, tuple[int, int]] = {}
    ordem_docs: list[int] = []
    n_chars_texto: dict[int, int] = {}
    ctrl = Counter()
    fontes = Counter()
    total_u = 0
    barra = Barra(alvo, rotulo)
    feitos = 0
    mem_min = memoria_disponivel_gib()
    ctx = mp.get_context("fork")
    if processos > 1:
        gc.collect()
        gc.freeze()          # os filhos nao copiam (copy-on-write) os objetos do pai so por causa da coleta de lixo
    pool = ctx.Pool(processes=max(1, processos)) if processos > 1 else None
    fila: deque = deque()
    k_esperado = 0
    try:
        gerador = iterar_lotes(ent["caminho_docs"], docs_por_id, ent["paginas"], manter, precisa_sh, parte)
        acabou = False

        def consumir(res: dict) -> None:
            nonlocal total_u, feitos, mem_min, k_esperado
            k_esperado += 1
            if res["k"] != k_esperado:
                raise Parada(f"lotes fora de ordem ({res['k']} em vez de {k_esperado})", codigo=3)
            n = res["n"]
            if n:
                for c in COLS_NUM:
                    num[c].append(res["num"][c])
            for i, (a0, b0) in sorted(res["faixa"].items(), key=lambda kv: kv[1][0]):
                faixa[i] = (total_u + a0, total_u + b0)
            total_u += n
            n_chars_texto.update(res["n_chars_texto"])
            _SH.update(res["sh"])
            ordem_docs.extend(res["n_chars_texto"].keys())
            ctrl.update(res["ctrl"])
            fontes.update(res["fontes"])
            feitos += len(res["n_chars_texto"])
            barra(feitos)
            mem = memoria_disponivel_gib()
            if mem is not None:
                mem_min = mem if mem_min is None else min(mem_min, mem)
                if mem < LIMIAR_MEMORIA_GIB:
                    raise Parada(f"trava de memoria: {mem:.2f} GiB disponiveis (< {LIMIAR_MEMORIA_GIB} GiB); nada publicado",
                                 codigo=4)

        while True:
            while not acabou and (pool is None or len(fila) < 2 * processos):
                try:
                    args = next(gerador)
                except StopIteration:
                    acabou = True
                    break
                if pool is None:
                    consumir(_tarefa(args))
                else:
                    fila.append(pool.apply_async(_tarefa, (args,)))
            if not fila:
                break
            consumir(fila.popleft().get())
    finally:
        if pool is not None:
            pool.terminate()
            pool.join()
            gc.unfreeze()
    barra(feitos, forcar=True)
    if manter is not None and feitos != len(manter):
        raise Parada(f"esperados {len(manter)} documentos, lidos {feitos}")
    arr = {c: (np.concatenate(v) if v else np.zeros(0, dtype=(np.int64 if c in ("id", "chave", "n_chars") else bool)))
           for c, v in num.items()}
    return {"arr": arr, "faixa": faixa, "ordem_docs": ordem_docs, "n_chars_texto": n_chars_texto, "ctrl": dict(ctrl),
            "parte": parte, "n_unidades": total_u, "mem_min_gib": mem_min, "fontes": dict(fontes)}


# ----------------------------------------------------------------- passo 2: marcas do passado (numerico)

def marcas_passado(arr: dict, faixa: dict[int, tuple[int, int]], docs_por_id: dict[int, dict],
                   fiis_doc: dict[int, list[str]]) -> tuple[np.ndarray, np.ndarray]:
    """repetida_fii e padrao_entre_fiis com a definicao da 2.1.0 (m5.marcar_repeticoes), em numpy.

    Para a unidade u (documento d, chave k, data t_d, FIIs proprios F_d):
      repetida_fii[u] = existe f em F_d com a chave k num documento de f com data < t_d;
      padrao[u]       = numero de FIIs fora de F_d com a chave k em documentos com data < t_d >= 3.
    Documentos com a mesma data formam um lote e nao se enxergam (desigualdade estrita).
    Revisao 1.0.1: mesmas contas, com inteiros de 32 bits onde cabem e temporarios apagados logo (memoria)."""
    n = arr["id"].size
    if n == 0:
        return np.zeros(0, bool), np.zeros(0, bool)
    ids_seg = sorted(faixa, key=lambda i: faixa[i][0])
    nd = len(ids_seg)
    ini = np.fromiter((faixa[i][0] for i in ids_seg), dtype=np.int64, count=nd)
    tam = np.fromiter((faixa[i][1] - faixa[i][0] for i in ids_seg), dtype=np.int64, count=nd)
    if int(tam.sum()) != n or (nd and (ini[0] != 0 or not np.array_equal(ini[1:], np.cumsum(tam)[:-1]))):
        raise Parada("faixas das unidades nao contiguas", codigo=3)
    pos_doc = np.repeat(np.arange(nd, dtype=np.int32), tam)
    del ini, tam
    ts = np.fromiter((docs_por_id[i]["ts"].value for i in ids_seg), dtype=np.int64, count=nd)
    _, t_rank = np.unique(ts, return_inverse=True)
    t_rank = t_rank.astype(np.int32)                       # posto da data de cada documento
    del ts
    cod: dict[str, int] = {}
    fl, ptr = [], [0]
    for i in ids_seg:
        for f in fiis_doc.get(i, []):
            fl.append(cod.setdefault(f, len(cod)))
        ptr.append(len(fl))
    fl = np.asarray(fl, dtype=np.int32)
    ptr = np.asarray(ptr, dtype=np.int64)
    nf = max(len(cod), 1)
    _, kid = np.unique(arr["chave"], return_inverse=True)
    kid = kid.astype(np.int32)                             # chave da frase, renumerada
    # linhas (unidade, FII proprio)
    nf_u = np.diff(ptr)[pos_doc]
    u_rows = np.repeat(np.arange(n, dtype=np.int32), nf_u)
    inicio = np.repeat(np.cumsum(nf_u) - nf_u, nf_u)
    del nf_u
    desloc = np.arange(u_rows.size, dtype=np.int64) - inicio
    del inicio
    f_rows = fl[ptr[pos_doc[u_rows]] + desloc] if u_rows.size else np.zeros(0, np.int32)
    del desloc
    kf = kid[u_rows].astype(np.int64) * nf + f_rows
    del f_rows
    t_rows = t_rank[pos_doc[u_rows]]
    # primeira data de cada (chave, FII)
    if kf.size:
        ordem = np.lexsort((t_rows, kf))
        kf_s = kf[ordem]
        t_s = t_rows[ordem]
        del ordem
        primeiro = np.ones(kf_s.size, dtype=bool)
        primeiro[1:] = kf_s[1:] != kf_s[:-1]
        kf_u, tmin = kf_s[primeiro], t_s[primeiro]
        del kf_s, t_s, primeiro
    else:
        kf_u, tmin = np.zeros(0, np.int64), np.zeros(0, np.int32)
    # repetida_fii e FIIs proprios ja vistos antes
    if kf.size:
        tmin_rows = tmin[np.searchsorted(kf_u, kf)]
        del kf
        antes = tmin_rows < t_rows
        del tmin_rows, t_rows
        n_proprios_antes = np.bincount(u_rows[antes], minlength=n).astype(np.int32)
        del antes
    else:
        n_proprios_antes = np.zeros(n, dtype=np.int32)
    del u_rows
    rep = n_proprios_antes > 0
    # FIIs com a chave antes de t_u (de qualquer FII)
    nt = int(t_rank.max()) + 2
    k_de_par = kf_u // nf
    del kf_u
    q = np.sort(k_de_par * nt + tmin.astype(np.int64))
    del k_de_par, tmin
    base = kid.astype(np.int64) * nt
    del kid
    t_u = t_rank[pos_doc]
    del pos_doc
    n_antes = np.searchsorted(q, base + t_u, side="left")
    del t_u
    n_antes -= np.searchsorted(q, base, side="left")
    del base, q
    pad = (n_antes - n_proprios_antes) >= M5.MIN_OUTROS_FIIS
    return rep, pad


# ----------------------------------------------------------------- tabelas

def montar(ent: dict, manter: Optional[set], pasta_tmp: Path, processos: int, rotulo: str) -> dict:
    """Passos 1 e 2, familias (S2), tabela de selecao e resumos. As frases ficam no parquet temporario."""
    t0 = time.time()
    docs = [d for d in ent["docs"] if manter is None or d["id"] in manter]
    docs_por_id = {d["id"]: d for d in docs}
    precisa_sh = ids_com_shingles(docs)
    _SH.clear()
    seg = segmentar_em_paralelo(ent, manter, pasta_tmp, processos, precisa_sh, rotulo)
    t1 = time.time()
    arr, faixa = seg["arr"], seg["faixa"]
    with Giro(f"{rotulo}: marcas do passado"):
        rep, pad = marcas_passado(arr, faixa, docs_por_id, ent["fiis_doc"])
    narr_v2 = ~(arr["tabela_numero"] | arr["titulo"] | arr["fragmento"] | arr["margem_pagina"] | arr["curta"])
    narr = narr_v2 & ~arr["letras_espacadas"]
    nova = narr & ~rep & ~pad
    t2 = time.time()
    for d in docs:
        d["texto"] = _Texto(d["id"], seg["n_chars_texto"].get(d["id"], 0))
    sem_ts = []
    for d in docs:
        if d["ts"] is None:
            d["ts"] = pd.Timestamp.max.tz_localize("UTC")
            sem_ts.append(d)
    docs.sort(key=lambda d: d["id"])
    with Giro(f"{rotulo}: familias de versoes e tabela de selecao"):
        fam = ligar_versoes_hash(docs)
        for d in sem_ts:
            d["ts"] = None
        col = {"narrativa": narr, "nova": nova, "n_chars": arr["n_chars"]}
        sel = M5.tabela_selecao(docs, fam, col, faixa, ent["fiis_doc"])
    for d in docs:
        d.pop("texto", None)
    t3 = time.time()
    sel_ids = sel["id"].to_numpy(np.int64)
    o_sel = np.argsort(sel_ids, kind="stable")
    pos = o_sel[np.searchsorted(sel_ids[o_sel], arr["id"])]
    if arr["id"].size and not np.array_equal(sel_ids[pos], arr["id"]):
        raise Parada("unidade de um documento que nao esta na tabela de selecao")
    cats, cod = np.unique(sel["uso"].astype(str).to_numpy(), return_inverse=True)
    uso_u = pd.Categorical.from_codes(cod[pos], categories=list(cats))
    del pos
    locais = {c: arr[c] for c in ("tabela_numero", "titulo", "fragmento", "margem_pagina", "curta")}
    # tabelas estreitas, so com as colunas que cada resumo da 2.1.0 le (memoria)
    fr_rg = pd.DataFrame({"id": arr["id"], **locais, "repetida_fii": rep, "padrao_entre_fiis": pad,
                          "narrativa": narr, "nova": nova})
    rg = M5.resumo_grupos(sel, fr_rg)
    del fr_rg
    fr_cf = pd.DataFrame({"uso": uso_u, "n_chars": arr["n_chars"], **locais, "narrativa": narr})
    custo = M5.custo_filtro(fr_cf, sel)
    del fr_cf
    princ = np.asarray(uso_u == "principal", dtype=bool)
    del uso_u
    so_a4 = princ & narr_v2 & arr["letras_espacadas"]
    custo["retiradas_a4_letras_espacadas"] = {"unidades": int(so_a4.sum()), "chars": int(arr["n_chars"][so_a4].sum())}
    por_fonte: dict[str, dict] = {}
    for k, v in seg["fontes"].items():
        fo, tipo = k.split("|")
        por_fonte.setdefault(fo, {"unidades": 0, "narrativas_locais": 0})
        por_fonte[fo]["unidades"] += v
        if tipo == "narrativa":
            por_fonte[fo]["narrativas_locais"] += v
    for v in por_fonte.values():
        v["prop_narrativa"] = round(v["narrativas_locais"] / v["unidades"], 4) if v["unidades"] else None
    resumo = {
        "documentos": len(sel), "uso": dict(Counter(sel["uso"].tolist())), "grupo": dict(Counter(sel["grupo"].tolist())),
        "fora_cd02_por_motivo": dict(Counter(sel.loc[sel["uso"] == "fora_cd02", "motivo"].tolist())),
        "unidades": int(arr["id"].size), "narrativas": int(narr.sum()), "novas": int(nova.sum()),
        "letras_espacadas": {"unidades": int(arr["letras_espacadas"].sum()),
                             "saem_da_narrativa": int((narr_v2 & arr["letras_espacadas"]).sum())},
        "controle_segmentacao": seg["ctrl"], "versoes": M5.resumo_versoes(sel), "custo_filtro": custo,
        "fiis_sem_vinculo": int((sel["fiis_doc"] == "").sum()), "documentos_com_shingles": len(precisa_sh),
        "narrativa_por_fonte_texto": por_fonte,
        "tempo_s": {"segmentacao": round(t1 - t0, 1), "marcas": round(t2 - t1, 1), "familias_e_selecao": round(t3 - t2, 1)},
        "memoria_disponivel_minima_gib": None if seg["mem_min_gib"] is None else round(seg["mem_min_gib"], 2),
        "pico_memoria_gib": round(pico_memoria_gib(), 2),
    }
    return {"sel": sel, "rg": rg, "resumo": resumo, "arr": arr, "rep": rep, "pad": pad, "narr": narr, "nova": nova,
            "parte": seg["parte"], "faixa": faixa, "n_chars_texto": seg["n_chars_texto"]}


def escrever_frases(res: dict, destino: Path) -> None:
    """Tabela de frases final (colunas da 2.1.0 + letras_espacadas), lida do parquet temporario em blocos."""
    grupo = dict(zip(res["sel"]["id"].tolist(), res["sel"]["grupo"].tolist()))
    uso = dict(zip(res["sel"]["id"].tolist(), res["sel"]["uso"].tolist()))
    w = None
    pos = 0
    for rb in iterar_blocos(res["parte"], alvo=100_000):
        n = rb.num_rows
        ids = rb.column("id").to_pylist()
        sl = slice(pos, pos + n)
        cols = {c: rb.column(c) for c in COLS_PARTE}
        cols["grupo"] = pa.array([grupo[i] for i in ids], type=pa.string())
        cols["uso"] = pa.array([uso[i] for i in ids], type=pa.string())
        cols["repetida_fii"] = pa.array(res["rep"][sl], type=pa.bool_())
        cols["padrao_entre_fiis"] = pa.array(res["pad"][sl], type=pa.bool_())
        cols["narrativa"] = pa.array(res["narr"][sl], type=pa.bool_())
        cols["nova"] = pa.array(res["nova"][sl], type=pa.bool_())
        if not np.array_equal(np.asarray(ids, dtype=np.int64), res["arr"]["id"][sl]):
            raise Parada("ordem das unidades diferente entre o parquet temporario e os arrays", codigo=3)
        tab = pa.table({c: cols[c] for c in COLS_FRASES})
        if w is None:
            w = pq.ParquetWriter(str(destino), tab.schema, compression="zstd")
        w.write_table(tab)
        pos += n
        del tab, cols, rb
        _liberar_memoria_arrow()
    if w is None:
        sch = pa.schema([(c, SCHEMA_PARTE.field(c).type if c in COLS_PARTE else
                          (pa.string() if c in ("grupo", "uso") else pa.bool_())) for c in COLS_FRASES])
        w = pq.ParquetWriter(str(destino), sch, compression="zstd")
    w.close()
    if pos != res["arr"]["id"].size:
        raise Parada("numero de unidades diferente ao gravar a tabela de frases", codigo=3)


# ----------------------------------------------------------------- V-E0 do CD05 (piloto sozinho = cd05_v2)

def _norm(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, (float, np.floating)):
        return "" if math.isnan(float(v)) else repr(float(v))
    try:
        if pd.isna(v):
            return ""
    except (TypeError, ValueError):
        pass
    if isinstance(v, (bool, np.bool_)):
        return "True" if bool(v) else "False"
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    return str(v)


def _coluna(df: pd.DataFrame, c: str) -> list[str]:
    return [_norm(v) for v in df[c].tolist()]


def ve0(res: dict, pasta_piloto: Path) -> dict:
    ref_f = pd.read_parquet(pasta_piloto / "cd05_frases.parquet").sort_values(["id", "ordem"]).reset_index(drop=True)
    ref_s = pd.read_parquet(pasta_piloto / "cd05_documentos_selecao.parquet").sort_values("id").reset_index(drop=True)
    nov_f = ler_partes(res["parte"]).to_pandas()
    nov_f["repetida_fii"], nov_f["padrao_entre_fiis"] = res["rep"], res["pad"]
    nov_f["narrativa"], nov_f["nova"] = res["narr"], res["nova"]
    nov_f = nov_f.sort_values(["id", "ordem"]).reset_index(drop=True)
    nov_s = res["sel"].sort_values("id").reset_index(drop=True)
    out: dict[str, Any] = {"n_unidades_ref": len(ref_f), "n_unidades": len(nov_f), "n_docs_ref": len(ref_s),
                           "n_docs": len(nov_s), "divergencias_frases": {}, "divergencias_selecao": {}}
    ok = len(ref_f) == len(nov_f) and len(ref_s) == len(nov_s)
    if not ok:
        cr, cn = ref_f["id"].value_counts(), nov_f["id"].value_counts()
        ids_d = sorted(set(ref_s["id"].tolist()) | set(nov_s["id"].tolist()))
        dif_ids = [i for i in ids_d if int(cr.get(i, 0)) != int(cn.get(i, 0)) or
                   (i in set(ref_s["id"].tolist())) != (i in set(nov_s["id"].tolist()))]
        out["docs_contagem_diferente"] = {str(int(i)): [int(cn.get(i, 0)), int(cr.get(i, 0))] for i in dif_ids[:10]}
        out["n_docs_contagem_diferente"] = len(dif_ids)
    if ok:
        a4 = nov_f["letras_espacadas"].to_numpy(bool)
        out["diferencas_descritivas_frases"], out["diferencas_descritivas_selecao"] = {}, {}
        for c in COLS_210:
            if c in ("grupo", "uso"):
                continue
            x, y = _coluna(ref_f, c), _coluna(nov_f, c)
            dif = [k for k, (p, q) in enumerate(zip(x, y)) if p != q]
            if c in ("narrativa", "nova"):
                fora = [k for k in dif if not a4[k]]
                out[f"mudancas_a4_{c}"] = len(dif) - len(fora)
                dif = fora
            if dif:
                alvo = "divergencias_frases" if c in COLS_VE0_CRITERIO else "diferencas_descritivas_frases"
                out[alvo][c] = len(dif)
                out.setdefault("exemplos_" + alvo, {})[c] = [[int(nov_f.at[k, "id"]), int(nov_f.at[k, "ordem"])]
                                                            for k in dif[:10]]
        gr = dict(zip(nov_s["id"].tolist(), nov_s["grupo"].tolist()))
        if _coluna(ref_f, "grupo") != [gr[i] for i in nov_f["id"].tolist()]:
            out["diferencas_descritivas_frases"]["grupo"] = "diferente"
        docs_a4 = set(nov_f.loc[a4, "id"].astype(int).tolist())
        for c in ref_s.columns:
            if c not in nov_s.columns:
                out["divergencias_selecao"][c] = "coluna ausente"
                continue
            x, y = _coluna(ref_s, c), _coluna(nov_s, c)
            dif = [k for k, (p, q) in enumerate(zip(x, y)) if p != q]
            if c in SEL_DEPENDE_A4:
                dif = [k for k in dif if int(nov_s.at[k, "id"]) not in docs_a4]
            if dif:
                out["diferencas_descritivas_selecao"][c] = len(dif)
                out.setdefault("exemplos_diferencas_descritivas_selecao", {})[c] = [int(nov_s.at[k, "id"]) for k in dif[:10]]
        out["unidades_com_a4"] = int(a4.sum())
        out["docs_com_a4"] = len(docs_a4)
        out["unidades_com_a4_lista"] = [[int(i), int(o)] for i, o in zip(nov_f.loc[a4, "id"], nov_f.loc[a4, "ordem"])][:200]
    out["criterio"] = ("piloto sozinho = cd05_v2 nas unidades (texto, ordem, pagina) e nas marcas locais; "
                       "excecao: unidades com a marca A4")
    out["aprovado"] = bool(ok and not out["divergencias_frases"] and not out["divergencias_selecao"])
    return out


def comparar_piloto_na_escala(res: dict, pasta_piloto: Path, piloto: set) -> dict:
    """Descritivo: marcas do passado e familias dos documentos do piloto, na escala, contra a cd05_v2."""
    ref_f = pd.read_parquet(pasta_piloto / "cd05_frases.parquet",
                            columns=["id", "ordem", "repetida_fii", "padrao_entre_fiis", "nova"]).sort_values(["id", "ordem"])
    m = np.isin(res["arr"]["id"], np.fromiter(piloto, dtype=np.int64))
    out = {"unidades_piloto": int(m.sum()), "unidades_ref": len(ref_f)}
    if int(m.sum()) == len(ref_f):
        ordem_np = ler_partes(res["parte"], ["ordem"]).column(0).to_numpy()
        sub = pd.DataFrame({"id": res["arr"]["id"][m], "ordem": ordem_np[m],
                            "rep": res["rep"][m], "pad": res["pad"][m], "nova": res["nova"][m]}).sort_values(["id", "ordem"])
        for c, r in (("rep", "repetida_fii"), ("pad", "padrao_entre_fiis"), ("nova", "nova")):
            a, b = sub[c].to_numpy(bool), ref_f[r].to_numpy(bool)
            out[r] = {"na_cd05_v2": int(b.sum()), "na_escala": int(a.sum()), "mudaram": int((a != b).sum())}
    ref_s = pd.read_parquet(pasta_piloto / "cd05_documentos_selecao.parquet").set_index("id")
    nov_s = res["sel"].set_index("id").loc[ref_s.index]
    for c in ("familia_id", "ordem_familia", "substitui_id", "substituido_por_id", "ligacao", "similaridade"):
        out[f"familia_{c}_mudou"] = sum(1 for p, q in zip(_coluna(ref_s.reset_index(), c), _coluna(nov_s.reset_index(), c))
                                        if p != q)
    return out


# ----------------------------------------------------------------- publicacao

def publicar(raiz: Path, destino_rel: str, escrever, manifesto: dict, nome_manifesto: str,
             dir_tmp: Optional[Path] = None) -> Path:
    destino = (raiz / destino_rel).resolve()
    if not destino.is_relative_to(raiz.resolve()):
        raise Parada("destino fora da raiz do projeto")
    if destino.exists():
        raise Parada(f"saida existente, sem sobrescrita: {destino}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=".cd05v3_tmp_", dir=dir_tmp or destino.parent))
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


def resumo_txt(res: dict, v: dict, extra: Optional[dict] = None) -> str:
    r = res["resumo"]
    linhas = [f"CD05 v3 {REVISAO_SCRIPT} - selecao e segmentacao do FNET na escala (cd04_v4 -> cd05_v3)",
              f"V-E0 do CD05 (piloto sozinho = cd05_v2): {'APROVADA' if v['aprovado'] else 'REPROVADA'}"
              f" | unidades com A4 no piloto: {v.get('unidades_com_a4', '-')}",
              f"V-E0 descritivo (fora do criterio): frases {json.dumps(v.get('diferencas_descritivas_frases', {}))}"
              f" | selecao {json.dumps(v.get('diferencas_descritivas_selecao', {}))}",
              f"Documentos: {r['documentos']} | uso: {r['uso']}",
              f"Unidades: {r['unidades']} | narrativas: {r['narrativas']} | novas: {r['novas']}",
              f"A4 letras espacadas: {r['letras_espacadas']}",
              f"Versoes: {r['versoes']['ligacao']}",
              f"Custo do filtro (G1/G2): {json.dumps(r['custo_filtro'], ensure_ascii=False)}",
              f"Documentos sem FII vinculado: {r['fiis_sem_vinculo']}"]
    if extra:
        linhas.append(f"Piloto na escala (descritivo): {json.dumps(extra, ensure_ascii=False)}")
    linhas.append("")
    linhas.append(res["rg"].to_string(index=False))
    return "\n".join(linhas) + "\n"


def parametros() -> dict:
    p = M5.parametros()
    p["cd05_v3"] = {"a4_letras_espacadas": RE_LETRAS_ESPACADAS.pattern,
                    "narrativa": "nao tabela_numero, titulo, fragmento, margem_pagina, curta nem letras_espacadas",
                    "shingles_s2": "hash blake2b de 8 bytes dos shingles da 2.1.0 (so chaves de familia com reapresentacao)",
                    "lote_docs": LOTE_DOCS, "limiar_memoria_gib": LIMIAR_MEMORIA_GIB,
                    "memoria": {"vigia_intervalo_s": INTERVALO_VIGIA_S, "processo_filho_vigiado": SUPERVISIONAR,
                                "fator_estimativa": FATOR_ESTIMATIVA, "fracao_estimativa": FRACAO_ESTIMATIVA},
                    "auditoria": {"v8l": {"n": N_V8L, "semente": SEMENTE_V8L, "criterio_ok_min": CRITERIO_V8L,
                                          "rotulos": list(ROTULOS_S)},
                                  "v9l": {"n": N_V9L, "semente": SEMENTE_V9L, "criterio_ligacao_certa_min": CRITERIO_V9L,
                                          "rotulos": list(ROTULOS_C)}}}
    return p


# ----------------------------------------------------------------- modo segmentar

def _liberar_memoria_arrow() -> None:
    try:
        pa.default_memory_pool().release_unused()
    except Exception:
        pass


def _repassar(fd: int) -> None:
    """No supervisor: repassa para a tela (ou para o stdout do self-test) o que o filho escreve no cano."""
    import codecs
    dec = codecs.getincrementaldecoder("utf-8")("replace")
    while True:
        try:
            b = os.read(fd, 65536)
        except OSError:
            break
        if not b:
            break
        sys.stdout.write(dec.decode(b))
        sys.stdout.flush()
    os.close(fd)


def _matar(pid: int) -> None:
    try:
        os.killpg(pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def modo_segmentar(a: argparse.Namespace) -> int:
    """Supervisor: roda o segmentar num processo filho (grupo proprio) e confere a memoria disponivel a cada
    INTERVALO_VIGIA_S, em todas as fases. Abaixo de LIMIAR_MEMORIA_GIB, ou se o filho for encerrado pelo sistema,
    para sem publicar e apaga a pasta temporaria."""
    global ES_TTY
    raiz = a.root.resolve()
    destino = raiz / (a.output_dir or SAIDA_PADRAO)
    if a.write and destino.exists():
        raise Parada(f"saida existente, sem sobrescrita: {destino}")
    reg = raiz / "data/text_corpus/registry"
    if not reg.is_dir():
        raise Parada(f"pasta nao encontrada: {reg}")
    pasta_tmp = Path(tempfile.mkdtemp(prefix=".cd05v3_unidades_", dir=str(reg)))
    try:
        if not SUPERVISIONAR:
            return _segmentar(a, raiz, pasta_tmp)
        tty = sys.stdout.isatty()
        sys.stdout.flush()
        sys.stderr.flush()
        if LOG is not None:
            LOG.flush()
        r, w = os.pipe()
        import warnings
        with warnings.catch_warnings():
            # no uso normal o supervisor nao tem threads; no self-test, o pyarrow ja abriu as dele (o Arrow refaz os
            # seus grupos de threads depois do fork)
            warnings.simplefilter("ignore", DeprecationWarning)
            pid = os.fork()
        if pid == 0:                                   # filho
            rc = 1
            try:
                os.close(r)
                os.setpgid(0, 0)
                ES_TTY = tty
                sys.stdout = io.TextIOWrapper(io.FileIO(w, "wb"), encoding="utf-8", write_through=True)
                rc = _segmentar(a, raiz, pasta_tmp)
            except Parada as e:
                say(f"\nPARE: {e}")
                rc = e.codigo
            except BaseException:
                try:
                    say(traceback.format_exc())
                except Exception:
                    pass
                rc = 1
            finally:
                try:
                    sys.stdout.flush()
                    if LOG is not None:
                        LOG.flush()
                except Exception:
                    pass
                os._exit(rc)
        os.close(w)                                    # supervisor
        leitor = threading.Thread(target=_repassar, args=(r,), daemon=True)
        leitor.start()
        motivo, mem_min, status = None, None, None
        try:
            while True:
                fim, st = os.waitpid(pid, os.WNOHANG)
                if fim:
                    status = st
                    break
                mem = memoria_disponivel_gib()
                if mem is not None:
                    mem_min = mem if mem_min is None else min(mem_min, mem)
                    if mem < LIMIAR_MEMORIA_GIB and motivo is None:
                        motivo = (f"trava de memoria: {mem:.2f} GiB disponiveis (< {LIMIAR_MEMORIA_GIB} GiB); "
                                  "o processo de trabalho foi encerrado")
                        _matar(pid)
                time.sleep(INTERVALO_VIGIA_S)
        except KeyboardInterrupt:
            motivo = "interrompido pelo usuario (Ctrl+C)"
            _matar(pid)
            _, status = os.waitpid(pid, 0)
        leitor.join(timeout=30)
        ec = os.waitstatus_to_exitcode(status)
        if mem_min is not None:
            say(f"memoria disponivel minima durante a execucao: {mem_min:.1f} GiB")
        if motivo is None and ec < 0:
            motivo = (f"o processo de trabalho foi encerrado pelo sistema (sinal {-ec}; com o sinal 9, em geral por "
                      "falta de memoria)")
        if motivo is not None:
            extra = (" A cd05_v3 ja estava completa (a publicacao e atomica) antes da parada; confira o manifesto."
                     if a.write and destino.exists() else " Nada foi publicado.")
            say(f"\nPARE: {motivo}.{extra}")
            return 130 if "Ctrl+C" in motivo else 4
        return ec
    finally:
        shutil.rmtree(pasta_tmp, ignore_errors=True)


def _segmentar(a: argparse.Namespace, raiz: Path, pasta_tmp: Path) -> int:
    global M5
    M5 = carregar_cd05(raiz / a.cd05)
    say(f"=== {VERSAO} (revisao {REVISAO_SCRIPT}) | segmentar | {'GRAVACAO' if a.write else 'PREVIA (nada gravado)'} ===", flush=True)
    with Giro("lendo as entradas (cd03_v2, cd04_v4, piloto cd05_v2)"):
        ent = ler_entradas(raiz, a)
    tipos = checar_grupos_e_datas(ent["docs"])
    say(f"documentos da cd04_v4: {len(ent['docs'])}; categoria/tipo: {len(tipos)} combinacoes, todas com grupo", flush=True)
    mem0 = memoria_disponivel_gib()
    say(f"memoria disponivel: {mem0:.1f} GiB" if mem0 is not None else "memoria disponivel: desconhecida", flush=True)
    try:
        medida = zerar_pico_rss()
        rss0 = _status_kib("VmRSS")
        t0 = time.time()
        res_p = montar(ent, ent["piloto"], pasta_tmp, a.processos, "piloto")
        tp = time.time() - t0
        hwm = _status_kib("VmHWM")
        u_p = res_p["resumo"]["unidades"]
        medida_piloto = (max(hwm - rss0, 0) * 1024 / u_p) if (medida and rss0 and hwm and u_p >= MIN_UNIDADES_MEDIDA) else None
        if medida_piloto is not None and medida_piloto < BYTES_POR_UNIDADE:
            por_unidade, origem_por_unidade = medida_piloto, "medida no piloto"
        else:
            por_unidade = float(BYTES_POR_UNIDADE)
            origem_por_unidade = (f"teto; a medida do piloto ({medida_piloto:.0f} B) inclui custos fixos" if medida_piloto
                                  else "teto; piloto pequeno ou medida indisponivel")
        with Giro("V-E0: piloto refeito contra a cd05_v2"):
            v = ve0(res_p, ent["caminho_piloto"])
        say(f"V-E0 do CD05: {'APROVADA' if v['aprovado'] else 'REPROVADA'} | unidades {v['n_unidades']} (ref {v['n_unidades_ref']})"
              f" | docs {v['n_docs']} (ref {v['n_docs_ref']}) | unidades com A4: {v.get('unidades_com_a4')}"
              f" | narrativas que saem pela A4: {v.get('mudancas_a4_narrativa')}", flush=True)
        if v["aprovado"] and (v.get("diferencas_descritivas_frases") or v.get("diferencas_descritivas_selecao")):
            say("AVISO (descritivo, nao para): o piloto refeito difere da cd05_v2 fora do criterio da V-E0:")
            say("  frases:", json.dumps(v["diferencas_descritivas_frases"], ensure_ascii=False),
                "| exemplos (id, ordem):", json.dumps(v.get("exemplos_diferencas_descritivas_frases", {}), ensure_ascii=False))
            say("  selecao:", json.dumps(v["diferencas_descritivas_selecao"], ensure_ascii=False),
                "| exemplos (id):", json.dumps(v.get("exemplos_diferencas_descritivas_selecao", {}), ensure_ascii=False))
        if not v["aprovado"]:
            say("divergencias no criterio (unidades e marcas locais):", v["divergencias_frases"], v["divergencias_selecao"])
            say("  exemplos (id, ordem):", json.dumps(v.get("exemplos_divergencias_frases", {}), ensure_ascii=False))
            if "docs_contagem_diferente" in v:
                say(f"  numero de unidades ou documentos diferente; documentos (id: agora x cd05_v2): "
                    f"{json.dumps(v['docs_contagem_diferente'], ensure_ascii=False)}")
            say("PARE: V-E0 reprovada; nada publicado.")
            return 3
        chars_p = sum(res_p["n_chars_texto"].values())
        chars_t = int(pd.read_parquet(ent["caminho_docs"], columns=["n_chars_texto"])["n_chars_texto"].fillna(0).sum())
        razao = chars_t / chars_p if chars_p else float("nan")
        u_est = int(res_p["resumo"]["unidades"] * razao)
        mem_agora = memoria_disponivel_gib()
        mem_est = u_est * por_unidade * FATOR_ESTIMATIVA / (1024 ** 3)   # acrescimo no processo principal
        say(f"memoria do processo principal no piloto: {por_unidade:.0f} B por unidade ({origem_por_unidade}); "
            f"margem de {FATOR_ESTIMATIVA:.2f}", flush=True)
        say(f"piloto: {len(ent['piloto'])} documentos, {res_p['resumo']['unidades']} unidades em {tp:.0f} s"
              f" (pico de memoria {res_p['resumo']['pico_memoria_gib']:.2f} GiB)", flush=True)
        u_txt = f"{u_est:,}".replace(",", ".")
        say(f"ESTIMATIVA da escala (pelos caracteres, {razao:.1f} vezes o piloto): cerca de {u_txt} unidades, "
            f"{tp * razao / 60:.0f} min e mais {mem_est:.1f} GiB de memoria"
            + (f" (disponivel agora: {mem_agora:.1f} GiB)" if mem_agora is not None else ""), flush=True)
        if mem_agora is not None and mem_est > FRACAO_ESTIMATIVA * mem_agora:
            say(f"PARE: a estimativa passa de {FRACAO_ESTIMATIVA:.0%} da memoria disponivel; nada publicado. Me mande esta tela.")
            return 4
        if not a.write:
            say("PREVIA OK: nada publicado.")
            return 0
        shutil.rmtree(res_p["parte"], ignore_errors=True)
        del res_p
        t1 = time.time()
        res = montar(ent, None, pasta_tmp, a.processos, "escala")
        with Giro("piloto dentro da escala (descritivo)"):
            extra = comparar_piloto_na_escala(res, ent["caminho_piloto"], ent["piloto"])
        say(f"escala: {res['resumo']['documentos']} documentos, {res['resumo']['unidades']} unidades, "
              f"{res['resumo']['narrativas']} narrativas em {(time.time() - t1) / 60:.1f} min", flush=True)
        manifesto = {"versao_metodologica": VERSAO, "revisao_script": REVISAO_SCRIPT, "gerado_utc": agora_utc(),
                     "proposta": "claude/proposta_cd25_vinculo_fii_v1.md (Parte A; 'ok Z0a a Z8a' em 03/12/2026, 10h29)",
                     "parametros": parametros(), "resumo": res["resumo"], "ve0": v, "piloto_na_escala": extra,
                     "inputs_sha256": ent["insumos"],
                     "entradas": {"cd03": a.cd03, "cd04": a.cd04, "aud_v2v4": a.aud_v2v4, "aud_v5": a.aud_v5,
                                  "piloto": a.piloto},
                     "script": {"sha256": sha256_arquivo(Path(__file__).resolve()), "cd05_210_sha256": SHA_CD05_210},
                     "bibliotecas": {"python": platform.python_version(), "pandas": pd.__version__,
                                     "pyarrow": pa.__version__, "numpy": np.__version__},
                     "processos": a.processos,
                     "memoria_previa": {"bytes_por_unidade": round(por_unidade, 1), "origem": origem_por_unidade,
                                        "medida_piloto_bytes_por_unidade": None if medida_piloto is None else round(medida_piloto, 1),
                                        "unidades_estimadas": u_est, "acrescimo_estimado_gib": round(mem_est, 2),
                                        "disponivel_gib": None if mem_agora is None else round(mem_agora, 2)}}

        def escrever(tmp: Path) -> None:
            res["sel"].to_parquet(tmp / "cd05_documentos_selecao.parquet", index=False)
            escrever_frases(res, tmp / "cd05_frases.parquet")
            res["rg"].to_csv(tmp / "cd05_resumo_grupos.csv", index=False, encoding="utf-8")
            (tmp / "cd05_resumo.txt").write_text(resumo_txt(res, v, extra), encoding="utf-8")
            (tmp / "cd05_ve0.json").write_bytes(json_bytes(v))
        with Giro("gravando a cd05_v3"):
            destino = publicar(raiz, a.output_dir or SAIDA_PADRAO, escrever, manifesto, "cd05_manifesto.json",
                               dir_tmp=pasta_tmp)
        say(resumo_txt(res, v, extra))
        say("PUBLICADO EM:", destino)
        return 0
    finally:
        _liberar_memoria_arrow()


# ----------------------------------------------------------------- V8' e V9' (Z1a)

def _ler_publicacao_v3(raiz: Path, pasta: str) -> tuple[Path, dict]:
    b = raiz / pasta
    man_p = b / "cd05_manifesto.json"
    if not man_p.is_file():
        raise Parada(f"publicacao do CD05 v3 nao encontrada: {b}")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    if man.get("versao_metodologica") != VERSAO or not (man.get("ve0") or {}).get("aprovado"):
        raise Parada(f"{b} nao e uma cd05_v3 com a V-E0 aprovada")
    for nome in ("cd05_documentos_selecao.parquet", "cd05_frases.parquet"):
        if sha256_arquivo(b / nome) != man["outputs_sha256"].get(nome):
            raise Parada(f"{b / nome} difere do manifesto")
    return b, man


def sortear(raiz: Path, a: argparse.Namespace) -> tuple[list[dict], list[dict], dict]:
    b, man = _ler_publicacao_v3(raiz, a.output_dir or SAIDA_PADRAO)
    sel_p = pd.read_parquet(raiz / a.piloto / "cd05_documentos_selecao.parquet", columns=["id", "fiis_doc"])
    piloto = set(int(i) for i in sel_p["id"])
    fundos_piloto = {f for x in sel_p["fiis_doc"].astype(str) for f in x.split(";") if f}
    sel = pd.read_parquet(b / "cd05_documentos_selecao.parquet")
    meta = sel.set_index("id")
    # fundos novos (proposta, Z1a): documentos fora do piloto, com FII vinculado e nenhum FII do piloto
    def de_fundo_novo(i: int, fiis: str) -> bool:
        fs = [f for f in str(fiis).split(";") if f]
        return i not in piloto and bool(fs) and not any(f in fundos_piloto for f in fs)
    ids_novos = np.fromiter((i for i, f in zip(sel["id"].astype(int), sel["fiis_doc"]) if de_fundo_novo(i, f)), dtype=np.int64)
    fr = pd.read_parquet(b / "cd05_frases.parquet", columns=["id", "ordem", "uso", "narrativa"])
    ids_np = fr["id"].to_numpy(np.int64)
    novos = np.isin(ids_np, ids_novos)
    pop = np.flatnonzero(novos & (fr["uso"] == "principal").to_numpy(bool) & fr["narrativa"].to_numpy(bool))
    escolha8 = sorted(random.Random(SEMENTE_V8L).sample(range(pop.size), min(N_V8L, pop.size)))
    uni = [(int(ids_np[pop[j]]), int(fr["ordem"].iat[pop[j]])) for j in escolha8]
    pares = sel.loc[sel["substitui_id"].notna() & sel["id"].isin(ids_novos)
                    & sel["substitui_id"].astype("Int64").isin(ids_novos)].sort_values("id")
    escolha9 = sorted(random.Random(SEMENTE_V9L).sample(range(len(pares)), min(N_V9L, len(pares))))
    par = [(int(pares.iloc[j]["id"]), int(pares.iloc[j]["substitui_id"])) for j in escolha9]
    ids_u = sorted({i for i, _ in uni})
    ctx = pd.read_parquet(b / "cd05_frases.parquet", columns=["id", "ordem", "texto"], filters=[("id", "in", ids_u)]) \
        if ids_u else pd.DataFrame(columns=["id", "ordem", "texto"])
    tx = {(int(i), int(o)): t for i, o, t in zip(ctx["id"], ctx["ordem"], ctx["texto"])}
    ids_d = sorted({x for p in par for x in p})
    docs_t = {}
    if ids_d:
        caminho = raiz / a.cd04 / "cd04_documentos.parquet"
        dd = pd.read_parquet(caminho, columns=["id", "texto"], filters=[("id", "in", ids_d)])
        docs_t = {int(i): txt(t) for i, t in zip(dd["id"], dd["texto"])}

    def base(i: int) -> dict:
        m = meta.loc[i]
        return {"id": i, "fiis": txt(m["fiis"]), "categoria": txt(m["categoria"]), "tipo": txt(m["tipo"]),
                "data_entrega": txt(m["data_entrega_local"]) or txt(m["available_at"])}

    def metadados(ant: int, i: int) -> str:
        m = meta.loc[i]
        ref = (f"Categoria: {txt(m['categoria'])} | Tipo: {txt(m['tipo']) or '-'} | "
               f"Especie: {txt(m['especie']) or '-'} | Data de referencia: {txt(m['data_referencia']) or '-'}")

        def versao(j: int, papel: str) -> str:
            x = meta.loc[j]
            return (f"{papel}: documento {j}, versao {txt(x['versao'])} "
                    f"({txt(x['descricao_modalidade']) or txt(x['modalidade'])}), entregue em "
                    f"{(txt(x['data_entrega_local']) or txt(x['available_at']))[:16]}")
        return "\n".join([ref, versao(ant, "Versao anterior"), versao(i, "Reapresentacao")])

    linhas, chave = [], []
    for i, o in uni:
        lin = dict(base(i), pergunta="S", ordem_unidade=o, id_anterior="", metadados="", texto=tx[(i, o)],
                   contexto_antes=tx.get((i, o - 1), ""), contexto_depois=tx.get((i, o + 1), ""), texto_anterior="",
                   rotulos_validos=" | ".join(ROTULOS_S), rotulo="", observacao="")
        linhas.append(lin)
        chave.append({"amostra": "V8L", "pergunta": "S", "id": i, "ordem_unidade": o, "id_anterior": "",
                      "grupo": txt(meta.loc[i]["grupo"]), "ligacao": "", "similaridade": ""})
    for i, ant in par:
        m = meta.loc[i]
        lin = dict(base(i), pergunta="C", ordem_unidade="", id_anterior=ant, metadados=metadados(ant, i),
                   texto=docs_t.get(i, "")[:CHARS_EXCERTO_V9], contexto_antes="", contexto_depois="",
                   texto_anterior=docs_t.get(ant, "")[:CHARS_EXCERTO_V9], rotulos_validos=" | ".join(ROTULOS_C),
                   rotulo="", observacao="")
        linhas.append(lin)
        chave.append({"amostra": "V9L", "pergunta": "C", "id": i, "ordem_unidade": "", "id_anterior": ant,
                      "grupo": txt(m["grupo"]), "ligacao": txt(m["ligacao"]),
                      "similaridade": "" if pd.isna(m["similaridade"]) else float(m["similaridade"])})
    for k, (lin, ch) in enumerate(zip(linhas, chave), 1):
        lin["ordem"], ch["ordem"] = k, k
    linhas = [{c: l.get(c, "") for c in CAMPOS_AUDITORIA} for l in linhas]
    chave = [{c: ch.get(c, "") for c in CAMPOS_CHAVE} for ch in chave]
    info = {"fundos_piloto": len(fundos_piloto), "documentos_fundos_novos": int(ids_novos.size),
            "populacoes": {"V8L": int(pop.size), "V9L": len(pares)}, "sorteados": {"V8L": len(uni), "V9L": len(par)},
            "sementes": {"V8L": SEMENTE_V8L, "V9L": SEMENTE_V9L}, "cd05_v3_manifesto": sha256_arquivo(b / "cd05_manifesto.json")}
    return linhas, chave, info


def csv_bytes(linhas: list[dict], campos: list[str]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=campos, quoting=csv.QUOTE_ALL)
    w.writeheader()
    w.writerows(linhas)
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


def gerar_pagina(linhas: list[dict], modelo: Path) -> str:
    campos = ["ordem", "pergunta", "id", "ordem_unidade", "id_anterior", "categoria", "tipo", "data_entrega", "metadados",
              "texto", "contexto_antes", "contexto_depois", "texto_anterior"]
    dados = [{k: str(r[k]) for k in campos} for r in linhas]
    js = json.dumps(dados, ensure_ascii=False).replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    tpl = modelo.read_text(encoding="utf-8")
    for marca in ("__DADOS__", "__TITULO_HTML__", "__ARQUIVO_JS__"):
        if marca not in tpl:
            raise Parada(f"modelo da pagina sem {marca}")
    return (tpl.replace("__TITULO_HTML__", html.escape("Auditoria V8' e V9' do CD05 v3 (fundos novos)"))
            .replace("__ARQUIVO_JS__", json.dumps(ARQUIVO_ROTULADO)).replace("__DADOS__", js))


INSTRUCOES = """AUDITORIA V8' E V9' DO CD05 v3 (fundos novos) - como rotular

Abra auditoria_cd05_v3.html no navegador. Cada item tem uma pergunta; escolha o rotulo (teclas 1 a 5) e, se
quiser, escreva uma observacao. O progresso fica salvo no navegador. No fim, clique em "Baixar CSV rotulado"
(arquivo cd05_v3_auditoria_rotulada.csv, na pasta Downloads).

S (itens 1 a 30, V8') - A unidade em destaque e uma frase integra? (igual a Q1 das diretrizes v2)
  OK        comeca e termina onde a frase, ou o item, comeca e termina (vale para item, nota e aviso completos)
  CORTADA   comeca ou termina no meio de outra frase, ou depende de um trecho que falta
  GRUDADAS  trechos de partes diferentes juntados: duas frases, titulo colado na frase, colunas ou tabela misturadas
  ILEGIVEL  nao da para ler: letras espacadas, codificacao quebrada, lixo de OCR
  INCERTO   so em duvida real, com observacao
  So importa a fronteira da unidade; o conteudo nao importa. Criterio: OK >= 0,90 (INCERTO conta como nao).

C (itens 31 a 60, V9') - A reapresentacao (direita) substitui corretamente a versao anterior (esquerda)?
  MESMO_DOCUMENTO, ARQUIVO_TROCADO (contam como ligacao certa), DOCUMENTO_DIFERENTE, INCERTO.
  Criterio: (MESMO_DOCUMENTO + ARQUIVO_TROCADO) >= 0,90 (INCERTO conta como nao).
"""


def modo_sortear(a: argparse.Namespace) -> int:
    global M5
    raiz = a.root.resolve()
    M5 = carregar_cd05(raiz / a.cd05)
    linhas, chave, info = sortear(raiz, a)
    say(f"=== {VERSAO} | sortear-auditoria | {'GRAVACAO' if a.write else 'PREVIA'} ===")
    say(f"V8': populacao {info['populacoes']['V8L']} unidades narrativas G1/G2 dos fundos novos; sorteadas "
          f"{info['sorteados']['V8L']} (semente {SEMENTE_V8L})")
    say(f"V9': populacao {info['populacoes']['V9L']} pares ligados dos fundos novos; sorteados {info['sorteados']['V9L']}"
          f" (semente {SEMENTE_V9L})")
    if not a.write:
        say("PREVIA OK: nada gravado.")
        return 0
    pagina = gerar_pagina(linhas, raiz / a.modelo)
    manifesto = {"versao_metodologica": VERSAO, "revisao_script": REVISAO_SCRIPT, "gerado_utc": agora_utc(),
                 "etapa": "sortear-auditoria (V8' e V9')", "info": info, "parametros": parametros()["cd05_v3"]["auditoria"],
                 "script": {"sha256": sha256_arquivo(Path(__file__).resolve())},
                 "modelo_sha256": sha256_arquivo(raiz / a.modelo)}

    def escrever(tmp: Path) -> None:
        (tmp / "cd05_v3_auditoria.csv").write_bytes(csv_bytes(linhas, CAMPOS_AUDITORIA))
        (tmp / "cd05_v3_auditoria_chave.csv").write_bytes(csv_bytes(chave, CAMPOS_CHAVE))
        (tmp / "cd05_v3_auditoria_instrucoes.txt").write_text(INSTRUCOES, encoding="utf-8")
        (tmp / "auditoria_cd05_v3.html").write_text(pagina, encoding="utf-8")
    destino = publicar(raiz, a.saida_amostra or SAIDA_AMOSTRA, escrever, manifesto, "cd05_v3_auditoria_manifesto.json")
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


def avaliar(linhas_rot: list[dict], publicada: list[dict], chave: list[dict]) -> dict:
    ident = ("pergunta", "id", "ordem_unidade", "id_anterior")
    por = {l.get("ordem", "").strip(): l for l in linhas_rot}
    if set(por) != {l["ordem"] for l in publicada}:
        raise Parada("o CSV rotulado nao tem as mesmas linhas (coluna 'ordem') da planilha publicada")
    div = [l["ordem"] for l in publicada if any(por[l["ordem"]].get(c, "").strip() != l[c].strip() for c in ident)]
    if div:
        raise Parada(f"identificacao alterada nas linhas (ordem): {div[:20]}")
    ch = {l["ordem"]: l for l in chave}
    if set(ch) != set(por) or any(ch[l["ordem"]][c].strip() != l[c].strip() for l in publicada for c in ident):
        raise Parada("chave das amostras inconsistente com a planilha publicada")
    s, c, lig = [], [], {}
    for l in publicada:
        r = por[l["ordem"]].get("rotulo", "").strip().upper()
        am = ch[l["ordem"]]["amostra"]
        validos = ROTULOS_S if am == "V8L" else ROTULOS_C
        if r not in validos:
            raise Parada(f"rotulo ausente ou invalido na linha {l['ordem']}: '{r}' (validos: {', '.join(validos)})")
        (s if am == "V8L" else c).append(r)
        if am == "V9L":
            lig.setdefault(ch[l["ordem"]]["ligacao"], Counter())[r] += 1

    def prop(rot: list[str], certos: tuple, crit: float) -> dict:
        k, n = sum(1 for x in rot if x in certos), len(rot)
        p = round(k / n, 4) if n else None
        return {"n": n, "k": k, "prop": p, "ic95_wilson": M5.wilson(k, n), "rotulos": dict(Counter(rot)),
                "criterio_prop_min": crit, "aprovado": p is not None and p >= crit}
    v8 = prop(s, ("OK",), CRITERIO_V8L)
    v9 = prop(c, LIGACAO_CERTA, CRITERIO_V9L)
    v9["rotulos_por_ligacao"] = {k: dict(v) for k, v in sorted(lig.items())}
    return {"v8l": v8, "v9l": v9}


def modo_avaliar(a: argparse.Namespace) -> int:
    global M5
    raiz = a.root.resolve()
    M5 = carregar_cd05(raiz / a.cd05)
    if not a.rotulos:
        raise Parada("informe --rotulos <csv rotulado>")
    am = raiz / (a.saida_amostra or SAIDA_AMOSTRA)
    man_p = am / "cd05_v3_auditoria_manifesto.json"
    if not man_p.is_file():
        raise Parada(f"amostra da auditoria nao encontrada: {am}")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    for nome in ("cd05_v3_auditoria.csv", "cd05_v3_auditoria_chave.csv"):
        if sha256_arquivo(am / nome) != man["outputs_sha256"].get(nome):
            raise Parada(f"{am / nome} difere do manifesto da amostra")
    with (am / "cd05_v3_auditoria.csv").open(encoding="utf-8-sig", newline="") as f:
        publicada = list(csv.DictReader(f))
    with (am / "cd05_v3_auditoria_chave.csv").open(encoding="utf-8-sig", newline="") as f:
        chave = list(csv.DictReader(f))
    caminho = Path(a.rotulos).resolve()
    res = avaliar(ler_csv_rotulado(caminho), publicada, chave)
    v8, v9 = res["v8l"], res["v9l"]
    txt_res = (f"CD05 v3 {REVISAO_SCRIPT} - avaliar V8' e V9' (fundos novos)\n"
               f"V8' segmentacao: OK {v8['k']} de {v8['n']} ({v8['prop']}; Wilson {v8['ic95_wilson'][0]} a {v8['ic95_wilson'][1]})"
               f" | rotulos {v8['rotulos']} | criterio >= {CRITERIO_V8L} -> {'APROVADA' if v8['aprovado'] else 'REPROVADA'}\n"
               f"V9' versoes: certas {v9['k']} de {v9['n']} ({v9['prop']}; Wilson {v9['ic95_wilson'][0]} a {v9['ic95_wilson'][1]})"
               f" | rotulos {v9['rotulos']} | criterio >= {CRITERIO_V9L} -> {'APROVADA' if v9['aprovado'] else 'REPROVADA'}\n"
               f"V9' por tipo de ligacao: {v9['rotulos_por_ligacao']}\n")
    say(txt_res, end="")
    if not (v8["aprovado"] and v9["aprovado"]):
        say("AVISO: reprovacao volta como decisao (sem ajuste automatico).")
    if not a.write:
        say("PREVIA: nada gravado.")
        return 0
    manifesto = {"versao_metodologica": VERSAO, "revisao_script": REVISAO_SCRIPT, "gerado_utc": agora_utc(),
                 "resultado": res, "inputs_sha256": {caminho.name: sha256_arquivo(caminho),
                                                     "amostra_manifesto": sha256_arquivo(man_p)},
                 "script": {"sha256": sha256_arquivo(Path(__file__).resolve())}}

    def escrever(tmp: Path) -> None:
        (tmp / ARQUIVO_ROTULADO).write_bytes(caminho.read_bytes())
        (tmp / "cd05_v3_avaliacao.json").write_bytes(json_bytes(res))
        (tmp / "cd05_v3_avaliacao_resumo.txt").write_text(txt_res, encoding="utf-8")
    destino = publicar(raiz, a.output_avaliacao or SAIDA_AVALIACAO, escrever, manifesto, "cd05_v3_avaliacao_manifesto.json")
    say("GRAVADO EM:", destino)
    return 0


# ----------------------------------------------------------------- self-test

def _casos_a4() -> None:
    sim = ["P E R G U N T A S F R E Q U E N T E S", "* C o n s i d e r a o valor patrimonial da cota no mes.",
           "Resultado: C o n s i d e r a n d o tudo.", "a b c d", "Á É Í Ó Ú"]
    nao = ["O fundo A e B distribuiu.", "A B C", "classes A, B, C e D", "R $ 1 , 5 0", "Fundo XPTO11 e o FII A B.",
           "a e i", "Item a) b) c) d)", "AB C D E", "1 2 3 4 5", "Seguimos otimistas."]
    for t in sim:
        assert letras_espacadas(t), ("A4 deveria marcar", t)
    for t in nao:
        assert not letras_espacadas(t), ("A4 nao deveria marcar", t)


def _parquet(df: pd.DataFrame, p: Path) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(p, index=False)


def _manifesto(base: Path, arquivos: list[str], nome: str, extra: dict) -> None:
    m = dict(extra)
    m["outputs_sha256"] = {a: sha256_arquivo(base / a) for a in arquivos}
    (base / nome).write_bytes(json_bytes(m))


def _sintetico(raiz: Path) -> dict:
    """Piloto sintetico da 2.1.0 (+ 1 documento com A4), cd05_v2 publicada pela 2.1.0, e escala com fundos novos."""
    import contextlib
    txts = M5._projeto_sintetico(raiz)
    reg = raiz / "data/text_corpus/registry"
    (raiz / "scripts").mkdir(parents=True, exist_ok=True)
    shutil.copy2(M5.__file__, raiz / CD05_210_PADRAO)
    sep = M5.SEPARADOR_PAGINA
    a4 = "* C o n s i d e r a o valor patrimonial da cota no fechamento do mes de janeiro."
    cn = {"AAAA11": "00.000.000/0001-00", "FFFF11": "10.000.000/0001-00", "GGGG11": "11.000.000/0001-00",
          "HHHH11": "12.000.000/0001-00", "IIII11": "13.000.000/0001-00"}
    R, RG, F, C = "Relatórios", "Relatório Gerencial", "Fato Relevante", "Comunicado ao Mercado"
    est = {"AC": "Ativo com visualização", "IC": "Inativo com visualização", "CC": "Cancelado com visualização"}
    mod = {"AP": "Apresentação", "RE": "Reapresentação espontânea", "RC": "Reapresentação por exigência"}

    def novo(i, fiis, cat, tipo, t, texto, ref="", status="AC", versao="1", modal="AP", motivo="", paginas=None,
             especie=""):
        return {"id": i, "fiis": fiis, "categoria": cat, "tipo": tipo, "t": t, "texto": texto, "ref": ref,
                "status": status, "versao": versao, "modalidade": modal, "motivo": motivo, "paginas": paginas,
                "especie": especie}

    def acrescentar(base4: Path, inv_p: Path, docs: list[dict]) -> None:
        d = pd.read_parquet(base4 / "cd04_documentos.parquet")
        pg = pd.read_parquet(base4 / "cd04_paginas.parquet")
        df = pd.read_parquet(base4 / "cd04_documento_fii.parquet")
        inv = pd.read_parquet(inv_p)
        nd, npg, ndf, ninv = [], [], [], []
        for x in docs:
            fiis = [f for f in x["fiis"].split(";") if f]
            nd.append({"id": x["id"], "categoria": x["categoria"], "tipo": x["tipo"], "especie": x["especie"],
                       "status": x["status"], "versao": x["versao"], "available_at": x["t"], "data_entrega_local": "",
                       "data_referencia": x["ref"], "fiis": ";".join(fiis), "cnpjs": ";".join(cn[f] for f in fiis),
                       "texto": x["texto"], "n_chars_texto": len(x["texto"]), "motivo_fora_cd02": x["motivo"],
                       "classe_extracao": "PRECISA_OCR" if x["motivo"] else "OK", "com_ocr": False})
            lista = x["paginas"] or [(n + 1, "OK", "nativo") for n in range(len(x["texto"].split(sep)))]
            for pgn, q, fo in lista:
                npg.append({"id": x["id"], "pagina": pgn, "qualidade_final": q, "fonte_texto": fo, "texto": "x"})
            for f in fiis:
                ndf.append({"id": x["id"], "FII": f, "cnpj": cn[f]})
            ninv.append({"id": x["id"], "categoriaDocumento": x["categoria"], "status": x["status"],
                         "descricaoStatus": est[x["status"]], "versao": x["versao"], "modalidade": x["modalidade"],
                         "descricaoModalidade": mod[x["modalidade"]]})
        pd.concat([d, pd.DataFrame(nd)], ignore_index=True).sort_values("id").to_parquet(base4 / "cd04_documentos.parquet", index=False)
        pd.concat([pg, pd.DataFrame(npg)], ignore_index=True).sort_values(["id", "pagina"]).to_parquet(base4 / "cd04_paginas.parquet", index=False)
        pd.concat([df, pd.DataFrame(ndf)], ignore_index=True).to_parquet(base4 / "cd04_documento_fii.parquet", index=False)
        pd.concat([inv, pd.DataFrame(ninv)], ignore_index=True).to_parquet(inv_p, index=False)

    piloto_extra = [novo(150, "AAAA11", R, RG, "2021-02-06T12:00:00+00:00",
                         f"P E R G U N T A S F R E Q U E N T E S\nO fundo manteve a distribuicao mensal de rendimentos "
                         f"aos seus cotistas neste mes.\n{a4}", ref="01/2021")]
    acrescentar(reg / "cd04_v2", reg / "cd03_v1/cd03_inventario_fnet.parquet", piloto_extra)
    ns = argparse.Namespace(root=raiz, cd03=M5.CD03_PADRAO, cd04=M5.CD04_PADRAO, cd04_auditoria=M5.CD04_V5_PADRAO,
                            write=True, limite=None, output_dir=None, aceitar_perda_a2=True)
    with contextlib.redirect_stdout(io.StringIO()):
        assert M5.executar_selecao(ns) == 0, "a 2.1.0 nao publicou a cd05_v2 sintetica"
    # escala: cd03_v2 e cd04_v4 = piloto + fundos novos
    (reg / "cd04_v4").mkdir(parents=True)
    (reg / "cd03_v2").mkdir(parents=True)
    for a in ("cd04_documentos.parquet", "cd04_paginas.parquet", "cd04_documento_fii.parquet"):
        shutil.copy2(reg / "cd04_v2" / a, reg / "cd04_v4" / a)
    shutil.copy2(reg / "cd03_v1/cd03_inventario_fnet.parquet", reg / "cd03_v2/cd03_inventario_fnet.parquet")
    frase = "A gestora do fundo concluiu a locacao integral do galpao de Extrema neste mes."
    info_num = "Numero de cotistas 912 e patrimonial liquido de R$ 300 milhoes na competencia de julho."
    fato2 = "O Fundo comunica a assinatura de contrato de locacao de nova area no edificio corporativo de Barueri."
    fato3 = "Comunicamos aos cotistas e ao mercado em geral a conclusao da venda do galpao localizado em Itupeva."
    com_x = ("A administradora informa a alteracao do endereco de atendimento aos cotistas, que passa a ser a Rua "
             "Funchal, numero 418, a partir do proximo mes.")
    com_y = ("O Fundo esclarece a noticia veiculada na imprensa sobre a renegociacao do contrato com o inquilino "
             "principal, que segue em andamento.")
    fato1 = ("O Fundo comunica a aquisicao do imovel logistico localizado em Jundiai pelo valor de R$ 90 milhoes, com "
             "contrato atipico de dez anos.")
    novos = [
        novo(2001, "FFFF11", R, RG, "2022-01-10T12:00:00+00:00", f"{txts['comum']}\n{frase}", ref="12/2021"),
        novo(2002, "GGGG11", R, RG, "2022-01-10T12:00:00+00:00", f"{txts['comum']}\n{frase}", ref="12/2021"),
        novo(2003, "HHHH11", R, RG, "2022-02-10T12:00:00+00:00", f"{frase}\n{txts['comum']}", ref="01/2022"),
        novo(2004, "IIII11", R, RG, "2022-03-10T12:00:00+00:00", f"{frase}", ref="02/2022"),
        novo(2005, "FFFF11", R, RG, "2022-03-10T12:00:00+00:00", f"{frase}", ref="02/2022"),
        novo(2006, "FFFF11;GGGG11", C, "Outros Comunicados", "2022-04-01T12:00:00+00:00",
             "Os fundos FFFF11 e GGGG11 comunicam a celebracao de contrato conjunto de locacao de longo prazo com a "
             "mesma inquilina.", ref="01/04/2022"),
        novo(2007, "FFFF11", R, RG, "2022-05-10T12:00:00+00:00",
             "P E R G U N T A S\n* C o n s i d e r a o valor patrimonial da cota no fechamento do mes de abril.\n"
             "A vacancia do portfolio permaneceu estavel em quatro por cento no periodo de abril." + sep +
             "A distribuicao do mes foi mantida em oitenta centavos por cota para todos os cotistas.",
             ref="04/2022", paginas=[(1, "OK", "ocr"), (2, "OK", "nativo")]),
        novo(2008, "GGGG11", R, RG, "2022-05-11T12:00:00+00:00", "", ref="04/2022", motivo="PRECISA_OCR"),
        novo(2009, "HHHH11", R, RG, "2022-05-12T12:00:00+00:00",
             "O fundo encerrou o mes com caixa suficiente para as obrigacoes do semestre." + sep +
             "A gestao segue negociando a venda de dois ativos nao estrategicos do portfolio.", ref="04/2022",
             paginas=[(1, "OK", "nativo"), (2, "OK", "nativo"), (3, "OK", "nativo")]),
        novo(2010, "", F, "", "2022-06-01T12:00:00+00:00",
             "O administrador informa a substituicao do custodiante do fundo a partir do proximo mes.", ref="01/06/2022"),
        novo(2101, "FFFF11", F, "", "2022-08-01T12:00:00+00:00", info_num, ref="01/08/2022", status="IC"),
        novo(2102, "FFFF11", F, "", "2022-08-01T13:00:00+00:00", fato2, ref="01/08/2022"),
        novo(2103, "FFFF11", F, "", "2022-08-02T12:00:00+00:00", fato3, ref="01/08/2022", versao="2", modal="RE"),
        novo(2104, "GGGG11", C, "Outros Comunicados", "2022-09-01T12:00:00+00:00", com_y, ref="01/09/2022"),
        novo(2105, "GGGG11", C, "Outros Comunicados", "2022-09-01T13:00:00+00:00", com_x, ref="01/09/2022"),
        novo(2106, "GGGG11", C, "Outros Comunicados", "2022-09-02T12:00:00+00:00", com_y + " Atualizado.",
             ref="01/09/2022", versao="2", modal="RE"),
        novo(2107, "HHHH11", F, "", "2022-10-01T12:00:00+00:00", fato1, ref="01/10/2022", status="IC"),
        novo(2108, "HHHH11", F, "", "2022-10-02T12:00:00+00:00", fato1 + " Retifica-se o prazo do contrato.",
             ref="01/10/2022", versao="2", modal="RE"),
        novo(2109, "IIII11", F, "", "2022-11-01T12:00:00+00:00", fato3 + " Sem anterior.", ref="01/11/2022",
             versao="2", modal="RE"),
        novo(2110, "GGGG11", "Outras Informações", "Outros Documentos", "2022-11-02T12:00:00+00:00", com_x),
        novo(2111, "GGGG11", "Aviso aos Cotistas", "", "2022-11-03T12:00:00+00:00", "Rendimento de R$ 0,90 por cota."),
        novo(2112, "AAAA11", R, RG, "2022-12-01T12:00:00+00:00",
             "O fundo concluiu a renovacao do contrato com o inquilino do edificio Alfa neste mes de novembro.",
             ref="11/2022"),
        novo(2113, "AAAA11;FFFF11", C, "Outros Comunicados", "2022-12-02T12:00:00+00:00",
             "Os fundos comunicam a celebracao de acordo conjunto para a gestao do condominio logistico de Cajamar.",
             ref="02/12/2022"),
    ]
    acrescentar(reg / "cd04_v4", reg / "cd03_v2/cd03_inventario_fnet.parquet", novos)
    _manifesto(reg / "cd04_v4", ["cd04_documentos.parquet", "cd04_paginas.parquet", "cd04_documento_fii.parquet"],
               "cd04_manifesto.json", {"versao_metodologica": "CD04_v4", "ve0": {"aprovado": True}, "escala346": {}})
    _manifesto(reg / "cd03_v2", ["cd03_inventario_fnet.parquet"], "cd03_manifesto.json", {"versao_metodologica": "CD03_v1_4"})
    for rel, conteudo in ((AUD_V2V4_PADRAO, {"v2": {"aprovado": True}, "v4": {"aprovado": True}}),
                          (AUD_V5_PADRAO, {"v5": {"aprovado": True}})):
        (raiz / rel).parent.mkdir(parents=True, exist_ok=True)
        (raiz / rel).write_bytes(json_bytes(conteudo))
    return {"txts": txts, "frase": frase, "a4": a4}


def _oraculo(raiz: Path, destino: Path) -> dict:
    """2.1.0 inteira (m5.processar) sobre a escala sintetica, como se fosse uma cd04_v2."""
    import contextlib
    reg, reg2 = raiz / "data/text_corpus/registry", destino / "data/text_corpus/registry"
    (reg2 / "cd04_v2").mkdir(parents=True)
    (reg2 / "cd03_v1").mkdir(parents=True)
    (reg2 / "cd04_v2_auditoria_v5").mkdir(parents=True)
    for a in ("cd04_documentos.parquet", "cd04_paginas.parquet", "cd04_documento_fii.parquet"):
        shutil.copy2(reg / "cd04_v4" / a, reg2 / "cd04_v2" / a)
    shutil.copy2(reg / "cd03_v2/cd03_inventario_fnet.parquet", reg2 / "cd03_v1/cd03_inventario_fnet.parquet")
    (reg2 / "cd04_v2/cd04_manifesto.json").write_bytes(json_bytes({"versao_metodologica": "CD04_v2", "v3": {"status": "APROVADO"}}))
    (reg2 / "cd04_v2_auditoria_v5/cd04_avaliacao_v5.json").write_bytes(json_bytes({"v5": {"aprovado": True}}))
    with contextlib.redirect_stdout(io.StringIO()):
        return M5.processar(destino, M5.CD03_PADRAO, M5.CD04_PADRAO, M5.CD04_V5_PADRAO)


def _marcas_aleatorias(semente: int) -> None:
    """marcas_passado (numpy) contra m5.marcar_repeticoes (2.1.0) em dados aleatorios com empates de data."""
    rng = random.Random(semente)
    datas = [pd.Timestamp("2020-01-01", tz="UTC") + pd.Timedelta(days=rng.randrange(25)) for _ in range(200)]
    docs, fiis_doc, faixa = [], {}, {}
    col = {k: [] for k in ("id", "chave", "tabela_numero", "titulo", "fragmento", "margem_pagina", "curta")}
    for i in range(1, 201):
        docs.append({"id": i, "ts": datas[i - 1]})
        k = rng.choice([0, 1, 1, 1, 2, 3])
        fiis_doc[i] = rng.sample([f"F{n:02d}" for n in range(9)], k)
        a = len(col["id"])
        for _ in range(rng.randrange(0, 7)):
            col["id"].append(i)
            col["chave"].append(rng.randrange(18))
            for c in ("tabela_numero", "titulo", "fragmento", "margem_pagina", "curta"):
                col[c].append(False)
        faixa[i] = (a, len(col["id"]))
    M5.marcar_repeticoes(col, faixa, docs, fiis_doc)
    arr = {"id": np.asarray(col["id"], np.int64), "chave": np.asarray(col["chave"], np.int64)}
    rep, pad = marcas_passado(arr, faixa, {d["id"]: d for d in docs}, fiis_doc)
    assert rep.tolist() == col["repetida_fii"], f"repetida_fii diferente da 2.1.0 (semente {semente})"
    assert pad.tolist() == col["padrao_entre_fiis"], f"padrao_entre_fiis diferente da 2.1.0 (semente {semente})"
    assert any(col["repetida_fii"]) and any(col["padrao_entre_fiis"]) and not all(col["padrao_entre_fiis"])


def _rodar(argv: list[str]) -> int:
    import contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        return main(argv)


def _ler_v3(raiz: Path, pasta: str = SAIDA_PADRAO) -> tuple[pd.DataFrame, pd.DataFrame]:
    b = raiz / pasta
    return (pd.read_parquet(b / "cd05_frases.parquet").sort_values(["id", "ordem"]).reset_index(drop=True),
            pd.read_parquet(b / "cd05_documentos_selecao.parquet").sort_values("id").reset_index(drop=True))


def _atualizar_cd04(raiz: Path, muda) -> None:
    base = raiz / CD04_PADRAO
    d = pd.read_parquet(base / "cd04_documentos.parquet")
    muda(d)
    d.to_parquet(base / "cd04_documentos.parquet", index=False)
    _manifesto(base, ["cd04_documentos.parquet", "cd04_paginas.parquet", "cd04_documento_fii.parquet"],
               "cd04_manifesto.json", {"versao_metodologica": "CD04_v4", "ve0": {"aprovado": True}, "escala346": {}})


def self_test(raiz_projeto: Path) -> int:
    global M5, LOTE_DOCS, LIMIAR_MEMORIA_GIB, BYTES_POR_UNIDADE, FATOR_ESTIMATIVA, _TESTE_MATAR_EM, _TESTE_PAUSAR_EM
    cand = [raiz_projeto / CD05_210_PADRAO, Path(__file__).resolve().parent / "cd05_selecionar_segmentar_fnet.py"]
    caminho = next((c for c in cand if c.is_file() and sha256_arquivo(c) == SHA_CD05_210), None)
    if caminho is None:
        raise Parada("self-test: o CD05 2.1.0 (sha256 conferido) nao foi encontrado em scripts/")
    M5 = carregar_cd05(caminho)
    n = 0

    def ok(cond: bool, nome: str) -> None:
        nonlocal n
        if not cond:
            raise AssertionError(nome)
        n += 1

    _casos_a4(); ok(True, "A4: casos")
    for sem in (1, 2, 3, 4, 5):
        _marcas_aleatorias(sem)
    ok(True, "marcas do passado = 2.1.0 em dados aleatorios (5 sementes)")
    rng = random.Random(5)
    vocab = ("o Fundo a GESTORA cota renda imóvel galpão Locação venda mês ano de do da 2021 2022 R$ 1,5 3,7 ﬁnal "
             "ocupação Cotistas").split()
    vistos_parcial = 0
    for _ in range(120):
        a_l = [rng.choice(vocab) for _ in range(rng.randrange(0, 40))]
        b_l = list(a_l)
        for _ in range(rng.randrange(0, 6)):
            if b_l:
                b_l[rng.randrange(len(b_l))] = rng.choice(vocab)
        if rng.random() < 0.3:
            b_l = [w.upper() if rng.random() < 0.5 else w for w in b_l]
        if rng.random() < 0.3:
            b_l = [{"2021": "2022", "1,5": "3,7"}.get(w, w) for w in b_l]
        a, b = " ".join(a_l), " ".join(b_l)
        exato = M5.semelhanca(M5.shingles(a), M5.shingles(b))
        vistos_parcial += exato is not None and 0 < exato < 1
        ok(exato == _semelhanca_hash(_Sh(shingles_hash(a)), _Sh(shingles_hash(b))), "shingles em hash = 2.1.0")
        ok(len(shingles_hash(a)) == len(set(M5.shingles(a))), "mesmo numero de shingles")
    ok(vistos_parcial >= 30, "comparacoes com semelhanca parcial")
    tmp = Path(tempfile.mkdtemp(prefix="cd05v3_selftest_"))
    lote_orig, mem_orig, bytes_orig, fator_orig = LOTE_DOCS, LIMIAR_MEMORIA_GIB, BYTES_POR_UNIDADE, FATOR_ESTIMATIVA
    try:
        raiz = tmp / "proj"
        info = _sintetico(raiz)
        M5 = carregar_cd05(raiz / CD05_210_PADRAO)
        reg = raiz / "data/text_corpus/registry"
        antes = {str(p): sha256_arquivo(p) for p in sorted(reg.rglob("*")) if p.is_file()}
        ok(_rodar(["segmentar", "--root", str(raiz), "--processos", "1"]) == 0, "previa: V-E0 aprovada e rc 0")
        ok(not (raiz / SAIDA_PADRAO).exists(), "previa nao grava")
        ok(_rodar(["segmentar", "--root", str(raiz), "--processos", "2", "--write"]) == 0, "gravacao com 2 processos")
        import contextlib
        buf_s = io.StringIO()
        with contextlib.redirect_stdout(buf_s):
            rc_s = main(["segmentar", "--root", str(raiz), "--processos", "2", "--write"])
        ok(rc_s == 2 and "lendo as entradas" not in buf_s.getvalue(), "sem sobrescrita: para antes de ler as entradas")
        fr, sel = _ler_v3(raiz)
        man = json.loads((raiz / SAIDA_PADRAO / "cd05_manifesto.json").read_text(encoding="utf-8"))
        ok(man["ve0"]["aprovado"] and man["ve0"]["unidades_com_a4"] >= 1 and man["ve0"].get("mudancas_a4_narrativa", 0) >= 1
           and not man["ve0"]["diferencas_descritivas_frases"] and not man["ve0"]["diferencas_descritivas_selecao"],
           "V-E0: piloto reproduzido, com a unidade A4 como unica diferenca (tambem nas colunas descritivas)")
        ok(list(fr.columns) == COLS_FRASES, "colunas da tabela de frases = 2.1.0 + letras_espacadas")
        # oraculo: a 2.1.0 inteira na mesma escala
        o = _oraculo(raiz, tmp / "oraculo")
        fo = o["fr"].sort_values(["id", "ordem"]).reset_index(drop=True)
        so = o["sel"].sort_values("id").reset_index(drop=True)
        ok(len(fo) == len(fr) and len(so) == len(sel), "mesmo numero de unidades e documentos que a 2.1.0")
        a4 = fr["letras_espacadas"].to_numpy(bool)
        for c in COLS_210:
            x, y = _coluna(fo, c), _coluna(fr, c)
            dif = [k for k, (p, q) in enumerate(zip(x, y)) if p != q]
            if c in ("narrativa", "nova"):
                ok(all(a4[k] for k in dif), f"{c}: so difere da 2.1.0 nas unidades A4")
                if c == "narrativa":
                    ok(len(dif) >= 2 and all(_coluna(fo, c)[k] == "True" and _coluna(fr, c)[k] == "False" for k in dif),
                       "A4 tira da narrativa unidades que a 2.1.0 contava (piloto e fundos novos)")
            else:
                ok(not dif, f"frases: coluna {c} igual a 2.1.0")
        docs_a4 = set(fr.loc[a4, "id"].astype(int).tolist())
        for c in so.columns:
            x, y = _coluna(so, c), _coluna(sel, c)
            dif = [k for k, (p, q) in enumerate(zip(x, y)) if p != q]
            if c in SEL_DEPENDE_A4:
                dif = [k for k in dif if int(sel.at[k, "id"]) not in docs_a4]
            ok(not dif, f"selecao: coluna {c} igual a 2.1.0")
        cols_ind = ["grupo", "uso", "n_documentos", "n_familias", "n_cancelados_hoje", "n_unidades", "prop_tabela_numero",
                    "prop_titulo", "prop_fragmento", "prop_margem_pagina", "prop_curta", "prop_repetida_fii",
                    "prop_padrao_entre_fiis", "chars_texto"]
        rg3 = pd.read_csv(raiz / SAIDA_PADRAO / "cd05_resumo_grupos.csv")[cols_ind]
        rgo = pd.read_csv(io.StringIO(o["rg"][cols_ind].to_csv(index=False)))
        ok(rg3.equals(rgo), "resumo por grupo: colunas que nao dependem da A4 iguais a 2.1.0")
        c3, co = man["resumo"]["custo_filtro"], o["resumo"]["custo_filtro_v2"]
        ok(all(c3[k] == co[k] for k in ("base_v1", "retiradas_a1_margem_pagina", "retiradas_a2_curta", "docs_principais")) and
           c3["narrativas_v2"]["unidades"] == co["narrativas_v2"]["unidades"] - c3["retiradas_a4_letras_espacadas"]["unidades"],
           "custo do filtro = 2.1.0, menos as unidades da A4")
        s_ = sel.set_index("id")
        ok(s_.loc[2103, "ligacao"] == "REAPRESENTACAO_VERSAO_INATIVA" and s_.loc[2103, "substitui_id"] == 2101,
           "S2 com shingles em hash: unica inativa")
        ok(s_.loc[2106, "ligacao"] == "REAPRESENTACAO_SIMILARIDADE" and s_.loc[2106, "substitui_id"] == 2104,
           "S2 com shingles em hash: semelhanca decide")
        ok(s_.loc[2108, "ligacao"] == "REAPRESENTACAO_CHAVE_UNICA" and s_.loc[2108, "similaridade"] > 0.5,
           "S2: chave unica com semelhanca registrada")
        ok(s_.loc[2109, "ligacao"] == "REAPRESENTACAO_SEM_ANTERIOR", "S2: sem anterior")
        class _U:
            def __init__(self, df):
                self.df = df
            def __getitem__(self, chave):
                (i, t), c = chave
                lin = self.df[(self.df["id"] == i) & (self.df["texto"] == t)]
                assert len(lin) == 1, f"unidade ({i}, {t[:30]}) aparece {len(lin)} vezes"
                return bool(lin.iloc[0][c])

        class _L:
            def __init__(self, df):
                self.loc = _U(df)
        u = _L(fr)
        f = info["frase"]
        ok(not u.loc[(2001, f), "padrao_entre_fiis"] and not u.loc[(2002, f), "padrao_entre_fiis"]
           and not u.loc[(2001, f), "repetida_fii"], "mesmo lote nao se enxerga")
        ok(not u.loc[(2003, f), "padrao_entre_fiis"] and not u.loc[(2003, f), "repetida_fii"], "2 outros FIIs antes: nao e padrao")
        ok(bool(u.loc[(2004, f), "padrao_entre_fiis"]), "3 outros FIIs antes: padrao")
        ok(bool(u.loc[(2005, f), "repetida_fii"]) and not u.loc[(2005, f), "padrao_entre_fiis"],
           "repetida no proprio FII; o proprio FII nao conta como outro")
        ok(bool(u.loc[(2001, info["txts"]["comum"]), "padrao_entre_fiis"]), "frase do piloto vira padrao para fundo novo")
        ok(s_.loc[2006, "fiis_doc"] == "FFFF11;GGGG11" and s_.loc[2010, "fiis_doc"] == "", "documento conjunto e sem FII")
        ok(s_.loc[2008, "uso"] == "fora_cd02" and s_.loc[2110, "grupo"] == "G5" and s_.loc[2111, "uso"] == "fora_sentimento",
           "grupos e usos")
        ok(int(fr.loc[(fr["id"] == 2009), "pagina"].max()) == 0, "paginas inconsistentes: pagina 0, como na 2.1.0")
        ok(man["resumo"]["controle_segmentacao"].get("docs_paginas_inconsistentes", 0) == 1, "controle de paginas")
        ok(set(fr.loc[fr["id"] == 2007, "fonte_texto"]) == {"ocr", "nativo"} and
           "ocr" in man["resumo"]["narrativa_por_fonte_texto"], "fonte do texto (OCR) por unidade e no resumo")
        ok(man["resumo"]["letras_espacadas"]["saem_da_narrativa"] >= 2, "resumo da A4")
        ok(str(fr["chave"].dtype) == "int64" and str(sel["substitui_id"].dtype) == "Int64", "tipos das colunas")
        # determinismo: 1 processo e lotes de outro tamanho
        LOTE_DOCS = 3
        ok(_rodar(["segmentar", "--root", str(raiz), "--processos", "1", "--write", "--output-dir",
                   "data/text_corpus/registry/cd05_v3_b"]) == 0, "gravacao com 1 processo e lotes de 3")
        fr_b, sel_b = _ler_v3(raiz, "data/text_corpus/registry/cd05_v3_b")
        ok(fr_b.equals(fr) and sel_b.equals(sel), "mesmo resultado com 1 ou 2 processos e lotes diferentes")
        LOTE_DOCS = lote_orig
        depois = {str(p): sha256_arquivo(p) for p in sorted(reg.rglob("*")) if p.is_file() and str(p) in antes}
        ok(depois == antes, "entradas intactas")
        # auditoria V8' e V9'
        ok(_rodar(["sortear-auditoria", "--root", str(raiz)]) == 0 and not (raiz / SAIDA_AMOSTRA).exists(), "sortear: previa")
        l1, c1, i1 = sortear(raiz, argumentos(["sortear-auditoria", "--root", str(raiz)]))
        l2, c2, i2 = sortear(raiz, argumentos(["sortear-auditoria", "--root", str(raiz)]))
        ok(l1 == l2 and c1 == c2, "sorteio reprodutivel")
        ok(i1["populacoes"]["V9L"] == 3 and i1["sorteados"]["V9L"] == 3, "V9': pares dos fundos novos")
        piloto = set(pd.read_parquet(raiz / PILOTO_PADRAO / "cd05_documentos_selecao.parquet")["id"].tolist())
        sel_pil = pd.read_parquet(raiz / PILOTO_PADRAO / "cd05_documentos_selecao.parquet")
        f_pil = {f for x in sel_pil["fiis_doc"] for f in str(x).split(";") if f}
        ok(f_pil == {"AAAA11", "BBBB11", "CCCC11"} or "AAAA11" in f_pil, "fundos do piloto lidos da cd05_v2")
        doc_novo = {int(i) for i, x in zip(sel["id"], sel["fiis_doc"])
                    if int(i) not in piloto and str(x) and not (set(str(x).split(";")) & f_pil)}
        ok(2112 not in doc_novo and 2113 not in doc_novo and 2010 not in doc_novo and 2001 in doc_novo,
           "fundo novo: fora do piloto, com FII e sem FII do piloto")
        ok(all(int(l["id"]) in doc_novo for l in l1) and
           all(int(l["id_anterior"]) in doc_novo for l in l1 if l["pergunta"] == "C"), "auditoria so com fundos novos")
        ok(i1["documentos_fundos_novos"] == len(doc_novo), "contagem dos documentos de fundos novos")
        fr_i = fr.set_index(["id", "ordem"])
        ok(all(bool(fr_i.at[(int(l["id"]), int(l["ordem_unidade"])), "narrativa"]) and
               fr_i.at[(int(l["id"]), int(l["ordem_unidade"])), "uso"] == "principal" and
               not fr_i.at[(int(l["id"]), int(l["ordem_unidade"])), "letras_espacadas"]
               for l in l1 if l["pergunta"] == "S"), "V8': so unidades narrativas, principais e sem A4")
        pop_esp = fr[fr["id"].isin(doc_novo) & (fr["uso"] == "principal") & fr["narrativa"]]
        ok(i1["populacoes"]["V8L"] == len(pop_esp) and i1["sorteados"]["V8L"] == min(N_V8L, len(pop_esp)),
           "V8': populacao e tamanho da amostra")
        ok(all(l["pergunta"] == "S" and l["texto"] for l in l1 if l["pergunta"] == "S") and
           all(l["texto"] and l["texto_anterior"] and "Versao anterior" in l["metadados"] for l in l1 if l["pergunta"] == "C"),
           "planilha com texto, vizinhas e metadados")
        ok(not any(w in l["metadados"] for l in l1 for w in ("Inativo", "Cancelado", "IC", "CC")), "V9' sem o status de hoje")
        modelo_real = next((m for m in (Path(__file__).resolve().parent / "modelo_cd05v3.html", raiz_projeto / MODELO_PADRAO)
                            if m.is_file()), None)
        (raiz / MODELO_PADRAO).write_text(modelo_real.read_text(encoding="utf-8") if modelo_real else _modelo_teste(),
                                          encoding="utf-8")
        ok(_rodar(["sortear-auditoria", "--root", str(raiz), "--write"]) == 0, "sortear: gravacao")
        pag = (raiz / SAIDA_AMOSTRA / "auditoria_cd05_v3.html").read_text(encoding="utf-8")
        ok("__DADOS__" not in pag and ARQUIVO_ROTULADO in pag, "pagina gerada")
        ok(not modelo_real or ("cd05v3_" in pag and '"S"' in pag), "pagina feita do modelo real")
        js = pag[pag.index("<script>") + 8: pag.rindex("</script>")]
        node = shutil.which("node")
        if node:
            pjs = tmp / "pagina.js"
            pjs.write_text(js, encoding="utf-8")
            import subprocess
            ok(subprocess.run([node, "--check", str(pjs)], capture_output=True).returncode == 0, "pagina: node --check")
        am = raiz / SAIDA_AMOSTRA
        with (am / "cd05_v3_auditoria.csv").open(encoding="utf-8-sig", newline="") as fh:
            publ = list(csv.DictReader(fh))

        def rotular(bom: bool, mudar: Optional[dict] = None) -> Path:
            rot = []
            for l in publ:
                r = ("OK" if bom else "CORTADA") if l["pergunta"] == "S" else ("MESMO_DOCUMENTO" if bom else "DOCUMENTO_DIFERENTE")
                rot.append(dict(l, rotulo=r))
            if mudar:
                rot[0].update(mudar)
            p = tmp / f"rot_{bom}_{len(mudar or {})}.csv"
            p.write_bytes(csv_bytes(rot, CAMPOS_AUDITORIA))
            return p
        ok(_rodar(["avaliar", "--root", str(raiz), "--rotulos", str(rotular(True))]) == 0 and
           not (raiz / SAIDA_AVALIACAO).exists(), "avaliar: previa")
        with (am / "cd05_v3_auditoria_chave.csv").open(encoding="utf-8-sig", newline="") as fh:
            chv = list(csv.DictReader(fh))
        r_ok = avaliar(ler_csv_rotulado(rotular(True)), publ, chv)
        ok(r_ok["v8l"]["aprovado"] and r_ok["v9l"]["aprovado"], "avaliar: aprovadas")
        r_mal = avaliar(ler_csv_rotulado(rotular(False)), publ, chv)
        ok(r_mal["v8l"]["aprovado"] is False and r_mal["v9l"]["aprovado"] is False, "avaliar: reprovadas")
        ok((CRITERIO_V8L, CRITERIO_V9L, N_V8L, N_V9L, SEMENTE_V8L, SEMENTE_V9L) == (0.90, 0.90, 30, 30, 20261222, 20261223),
           "parametros aprovados (Z1a)")
        ns_ = sum(1 for l in publ if l["pergunta"] == "S")
        k0 = -(-9 * ns_ // 10)
        ok(ns_ >= 10, "amostra sintetica com 10 ou mais unidades S")
        for k_ok, esperado in ((k0, True), (k0 - 1, False)):
            rot_k, vistos = [], 0
            for l in publ:
                if l["pergunta"] == "S":
                    vistos += 1
                    rot_k.append(dict(l, rotulo="OK" if vistos <= k_ok else "INCERTO"))
                else:
                    rot_k.append(dict(l, rotulo="MESMO_DOCUMENTO"))
            ok(avaliar(rot_k, publ, chv)["v8l"]["aprovado"] is esperado, f"fronteira do criterio: {k_ok}/{ns_} OK")
        inc = [dict(l, rotulo="INCERTO") for l in publ]
        r_inc = avaliar(inc, publ, chv)
        ok(r_inc["v8l"]["k"] == 0 and r_inc["v9l"]["k"] == 0, "INCERTO conta como nao")
        for mudar, nome in (({"rotulo": "TALVEZ"}, "rotulo invalido"), ({"id": "999999"}, "identificacao alterada")):
            try:
                avaliar(ler_csv_rotulado(rotular(True, mudar)), publ, chv)
                ok(False, nome + " aceito")
            except Parada:
                ok(True, nome + " recusado")
        ok(_rodar(["avaliar", "--root", str(raiz), "--rotulos", str(rotular(True)), "--write"]) == 0 and
           (raiz / SAIDA_AVALIACAO / "cd05_v3_avaliacao.json").is_file(), "avaliar: gravacao")
        ok(_rodar(["avaliar", "--root", str(raiz), "--rotulos", str(rotular(True)), "--write"]) == 2, "avaliar sem sobrescrita")
        # travas de entrada (copias do projeto)
        def copia(nome: str) -> Path:
            d = tmp / nome
            shutil.copytree(raiz, d)
            shutil.rmtree(d / SAIDA_PADRAO)
            return d
        r1 = copia("ve0_falha")
        _atualizar_cd04(r1, lambda d: d.__setitem__("texto", [t + ("\nFrase nova acrescentada ao relatorio do piloto aqui." if i == 141 else "")
                                                               for i, t in zip(d["id"], d["texto"])]))
        buf_v = io.StringIO()
        import contextlib
        with contextlib.redirect_stdout(buf_v):
            rc_v = main(["segmentar", "--root", str(r1), "--processos", "1"])
        ok(rc_v == 3 and '"141": [' in buf_v.getvalue(), "V-E0 reprovada para (rc 3) e mostra o documento")
        ok(_rodar(["segmentar", "--root", str(r1), "--processos", "1", "--write"]) == 3 and not (r1 / SAIDA_PADRAO).exists(),
           "V-E0 reprovada: nada publicado")
        r1b = copia("ve0_texto")
        _atualizar_cd04(r1b, lambda d: d.__setitem__("texto", [t.replace("fundo", "Fundo", 1) if i == 141 else t
                                                                for i, t in zip(d["id"], d["texto"])]))
        buf_v = io.StringIO()
        with contextlib.redirect_stdout(buf_v):
            rc_v = main(["segmentar", "--root", str(r1b), "--processos", "1"])
        ok(rc_v == 3 and '"texto": [[141,' in buf_v.getvalue(), "V-E0: texto diferente com mesmo numero de unidades (com exemplo)")
        r1c = copia("ve0_selecao")
        _atualizar_cd04(r1c, lambda d: d.__setitem__("data_referencia", ["02/2099" if i == 141 else t
                                                                         for i, t in zip(d["id"], d["data_referencia"])]))
        buf_v = io.StringIO()
        with contextlib.redirect_stdout(buf_v):
            rc_v = main(["segmentar", "--root", str(r1c), "--processos", "1"])
        ok(rc_v == 0 and "AVISO (descritivo" in buf_v.getvalue() and '"data_referencia": 1' in buf_v.getvalue(),
           "V-E0: selecao diferente fica no aviso descritivo, sem parar")
        r2 = copia("tipo_novo")
        _atualizar_cd04(r2, lambda d: d.__setitem__("tipo", ["Tipo Novo" if i == 2110 else t for i, t in zip(d["id"], d["tipo"])]))
        import contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(["segmentar", "--root", str(r2), "--processos", "1"])
        ok(rc == 3 and "Tipo Novo" in buf.getvalue(), "tipo sem grupo para e lista o tipo")
        r3 = copia("v5_reprovada")
        (r3 / AUD_V5_PADRAO).write_bytes(json_bytes({"v5": {"aprovado": False}}))
        ok(_rodar(["segmentar", "--root", str(r3), "--processos", "1"]) == 2, "V5' nao aprovada para")
        r4 = copia("cd05_alterado")
        with (r4 / CD05_210_PADRAO).open("a", encoding="utf-8") as fh:
            fh.write("\n# alterado\n")
        ok(_rodar(["segmentar", "--root", str(r4), "--processos", "1"]) == 2, "CD05 2.1.0 com outro sha256 para")
        r5 = copia("sha_errado")
        d5 = pd.read_parquet(r5 / CD04_PADRAO / "cd04_paginas.parquet")
        d5.to_parquet(r5 / CD04_PADRAO / "cd04_paginas.parquet", index=False, compression="gzip")
        ok(_rodar(["segmentar", "--root", str(r5), "--processos", "1"]) == 2, "parquet diferente do manifesto para")
        if memoria_disponivel_gib() is not None:
            r6 = copia("memoria")
            LIMIAR_MEMORIA_GIB = 1e9
            ok(_rodar(["segmentar", "--root", str(r6), "--processos", "1", "--write"]) == 4 and not (r6 / SAIDA_PADRAO).exists(),
               "trava de memoria para sem publicar (rc 4)")
            LIMIAR_MEMORIA_GIB = mem_orig
            FATOR_ESTIMATIVA = 1e12
            ok(_rodar(["segmentar", "--root", str(r6), "--processos", "1", "--write"]) == 4 and not (r6 / SAIDA_PADRAO).exists(),
               "estimativa acima da memoria disponivel para na previa (rc 4)")
            FATOR_ESTIMATIVA = fator_orig
        # supervisor: o filho encerrado pelo sistema numa fase tardia (como pelo OOM do Linux) e o Ctrl+C
        r7 = copia("morte_tardia")
        _TESTE_MATAR_EM = "escala: familias"
        buf_m = io.StringIO()
        with contextlib.redirect_stdout(buf_m):
            rc_m = main(["segmentar", "--root", str(r7), "--processos", "2", "--write"])
        _TESTE_MATAR_EM = None
        reg7 = r7 / "data/text_corpus/registry"
        ok(rc_m == 4 and "encerrado pelo sistema (sinal 9" in buf_m.getvalue() and "Nada foi publicado" in buf_m.getvalue()
           and not (r7 / SAIDA_PADRAO).exists() and not list(reg7.glob(".cd05v3_*")),
           "filho morto numa fase tardia: para (rc 4), nada publicado, sem pasta temporaria")
        ok("escala [" in buf_m.getvalue() and "V-E0 do CD05: APROVADA" in buf_m.getvalue(),
           "a saida do filho chega a tela pelo supervisor (barra e mensagens)")
        _TESTE_PAUSAR_EM = "escala: marcas"
        # o roteiro roda o self-test em segundo plano, onde o bash ignora o SIGINT: o teste poe o tratador do Python
        sig_ant = signal.signal(signal.SIGINT, signal.default_int_handler)
        tempo = threading.Timer(1.5, lambda: os.kill(os.getpid(), signal.SIGINT))
        buf_c = io.StringIO()
        tempo.start()
        try:
            with contextlib.redirect_stdout(buf_c):
                rc_c = main(["segmentar", "--root", str(r7), "--processos", "1", "--write"])
        finally:
            tempo.join()
            signal.signal(signal.SIGINT, sig_ant)
        _TESTE_PAUSAR_EM = None
        ok(rc_c == 130 and "Ctrl+C" in buf_c.getvalue() and not (r7 / SAIDA_PADRAO).exists()
           and not list(reg7.glob(".cd05v3_*")), "Ctrl+C: para o filho e limpa, sem publicar")
        if memoria_disponivel_gib() is not None:
            r8 = copia("trava_mensagem")
            LIMIAR_MEMORIA_GIB = 1e9
            buf_t = io.StringIO()
            with contextlib.redirect_stdout(buf_t):
                rc_t = main(["segmentar", "--root", str(r8), "--processos", "1", "--write"])
            LIMIAR_MEMORIA_GIB = mem_orig
            ok(rc_t == 4 and "trava de memoria" in buf_t.getvalue() and "processo de trabalho foi encerrado" in buf_t.getvalue() and
               not list((r8 / "data/text_corpus/registry").glob(".cd05v3_*")), "trava ao vivo do supervisor, com limpeza")
        man_m = man.get("memoria_previa") or {}
        ok(man_m.get("unidades_estimadas", 0) > 0 and man_m.get("bytes_por_unidade", 0) > 0, "estimativa de memoria no manifesto")
        ok(len(arquivos_partes(raiz)) == 0, "sem partes soltas na raiz")
        sobras = [p for p in reg.glob(".cd05v3_*")]
        ok(not sobras, "nenhuma pasta temporaria sobrando")
    finally:
        LOTE_DOCS, LIMIAR_MEMORIA_GIB, BYTES_POR_UNIDADE, FATOR_ESTIMATIVA = lote_orig, mem_orig, bytes_orig, fator_orig
        _TESTE_MATAR_EM = _TESTE_PAUSAR_EM = None
        shutil.rmtree(tmp, ignore_errors=True)
    say(f"CD05v3-TESTE: APROVADO ({n} verificacoes; {VERSAO} {REVISAO_SCRIPT}: igual a 2.1.0 na escala sintetica, "
        f"marcas do passado em numpy, shingles em hash, A4, V-E0, determinismo, travas, V8'/V9')")
    return 0


def _modelo_teste() -> str:
    return ("<!doctype html><html><head><title>__TITULO_HTML__</title></head><body><script>\n"
            "const DADOS = __DADOS__;\nconst ARQUIVO = __ARQUIVO_JS__;\nconsole.log(DADOS.length, ARQUIVO);\n</script></body></html>\n")


# ----------------------------------------------------------------- linha de comando

def argumentos(argv: Optional[list[str]] = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("modo", nargs="?", choices=["segmentar", "sortear-auditoria", "avaliar"])
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--processos", type=int, default=12)
    ap.add_argument("--cd05", default=CD05_210_PADRAO)
    ap.add_argument("--cd03", default=CD03_PADRAO)
    ap.add_argument("--cd04", default=CD04_PADRAO)
    ap.add_argument("--aud-v2v4", dest="aud_v2v4", default=AUD_V2V4_PADRAO)
    ap.add_argument("--aud-v5", dest="aud_v5", default=AUD_V5_PADRAO)
    ap.add_argument("--piloto", default=PILOTO_PADRAO)
    ap.add_argument("--output-dir", default=None)
    ap.add_argument("--saida-amostra", default=None)
    ap.add_argument("--output-avaliacao", default=None)
    ap.add_argument("--modelo", default=MODELO_PADRAO)
    ap.add_argument("--rotulos", default=None)
    ap.add_argument("--log", default=None, help="arquivo de log (acrescenta)")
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
        if a.modo == "segmentar":
            return modo_segmentar(a)
        if a.modo == "sortear-auditoria":
            return modo_sortear(a)
        if a.modo == "avaliar":
            return modo_avaliar(a)
        say("informe o modo (segmentar, sortear-auditoria, avaliar) ou --self-test")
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
