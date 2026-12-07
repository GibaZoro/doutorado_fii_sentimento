#!/usr/bin/env python3
"""CD07b, limpeza 1.0.3 (L-A): cd07b_textos_v4 -> cd07b_textos_v5.

Proposta: claude/proposta_cd07b_limpeza_103_v1.md, aprovada com "ok P1a, P2a e P3a" em 01/12/2026, 18h42.

P1a - as paginas de capitalizo e daytradebrasil com escopo 'principal' passam para o escopo 'secundario' (ficam no
  corpus, fora do dataset de sentimento, como o subcorpus video). O escopo anterior fica em escopo_v4.
P2a - so nas paginas do corpus com escopo 'principal' (depois da P1a), aplica as ancoras ACEITAS pelo diagnostico
  (staging/cd07b_l3_diagnostico; definicao conferida pelo sha256 das ancoras):
  - ancora de 'cauda': corta do paragrafo da primeira ancora aceita da fonte ate o fim (e o titulo curto logo antes:
    ate 80 caracteres, sem ponto final), mantendo as linhas protegidas (aviso legal, cotacoes e series de um FII);
  - ancora de 'linha' (chamadas): tira so a linha.
  Trava por pagina: se o corte passaria de 35% dos caracteres ou deixaria menos de 200, a pagina fica como estava e
  ganha l3_trava = 1.
V-E2e (nada e publicado se falhar): mesmas paginas; texto v5 = v4 menos as linhas removidas; linhas protegidas ficam;
  so ancoras aceitas; nada fora do principal (depois da P1a); trava em ate 1/3 das paginas candidatas de cada fonte;
  sha256 e tamanho do texto v5 certos e iguais aos da v4 nas paginas sem remocao; o escopo so muda pela P1a;
  as linhas das series de um unico FII (R2a da 1.0.1, lista da cd07b_textos_v3) nunca saem; nenhuma pagina alterada passa
  de 35% de corte ou fica com menos de 200 caracteres; nenhuma ancora aceita sobra no texto v5 fora das paginas na trava.
Protecoes (proposta: "aviso legal, cotacoes e as series de um unico FII nunca sao cortados"): aviso legal e cotacoes
  pelas expressoes da 1.0.2 (as mesmas do diagnostico); series de um unico FII pela lista de linhas protegidas da 1.0.1
  (cd07b_molde_protegidas_COM_TEXTO.csv, conferida pelo sha256 do manifesto da v3), com a mesma chave de linha.

Campos que dependem do texto sao recalculados como na 1.0.2 (funcoes do coletor 1.2.0); os valores da v4 ficam nas
colunas *_v4. A v4 nao muda. O texto (parquet e lista das linhas removidas) fica so no WSL (D2).
Medida da P1a (a proposta pede a cobertura por FII): paginas do principal por codigo no formato de FII (4 letras e 11 a
14, no endereco, no titulo e no texto da v4), antes e depois da P1a (cd07b_p1a_cobertura_codigos.csv, sem texto). O
formato tambem pega units de acoes; e uma medida descritiva, sem efeito na limpeza.
Uso: python scripts/cd07b_limpar_v5.py [--root .] [--write] [--progresso arquivo.json] | --root . --self-test
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import sys
import tempfile
import time
import unicodedata
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

VERSAO = "CD07b_limpeza_v1"
REVISAO = "1.0.3"
ETAPA = "L3_P1a_P2a"
TEXTOS_V4 = "data/text_corpus/staging/cd07b_textos_v4"
TEXTOS_V5 = "data/text_corpus/staging/cd07b_textos_v5"
TEXTOS_V3 = "data/text_corpus/staging/cd07b_textos_v3"
ARQ_SERIES_V3 = "cd07b_molde_protegidas_COM_TEXTO.csv"      # 1.0.1 (R2a), D2: so no WSL
MOLDE_MIN_CHARS = 20                                          # chave de linha da 1.0.1
DIAG = "data/text_corpus/staging/cd07b_l3_diagnostico"
MANIFESTO = "cd07b_textos_manifesto.json"
MAN_DIAG = "cd07b_l3_diagnostico_manifesto.json"
ARQ_LINHAS = "cd07b_l3_linhas_removidas_COM_TEXTO.csv"     # D2: so no WSL
COLETOR_PADRAO = "scripts/cd07b_coletar_portais.py"
SHA_COLETOR = "b11ae1a58a62dfe9141eb45a18db6bd57fb29fa8830a976c461b25e7488a3522"   # coletor 1.2.0
FRACAO_MAX_TRAVA = 1 / 3
DERIVADOS = ("n_paragrafos", "marca_curto", "n_trechos_repetidos", "marca_trecho_repetido", "marcada", "sha256_extraido",
             "sha256_normalizado")

# ---- copia literal do diagnostico (cd07b_diag_l3.py 1.0.0); conferida pelo sha256 das ancoras registrado nele ----
FONTES_SECUNDARIO = ("capitalizo", "daytradebrasil")
JANELAS_NO_CORPUS = ("dentro", "sem_data")
LIMITE_CORTE = 0.35
MIN_CHARS_RESTO = 200
CAUDA = 0.60
TITULO_MAX = 80
PROTEGIDOS = {
    "AVISO_LEGAL": r"\bnao (constitui|e|representa|configura) (uma )?(recomendacao|oferta|sugestao|indicacao) de"
                   r" (compra|investimento|venda)\b|\bcarater (meramente )?(informativo|educativo|educacional)\b"
                   r"|\brentabilidade passada nao\b|\bdisclaimer\b|\btodos os direitos reservados\b",
    "COTACOES": r"^(ifix|ibovespa|ibov|dolar|euro|bitcoin)( [a-z]+){0,2}( \d+)+$",
}
RX_PROT = {k: re.compile(v) for k, v in PROTEGIDOS.items()}
ANCORAS = [
    {"id": "acionista_mais_materias", "fontes": ["acionista"], "tipo": "cauda", "rx": r"^mais materias$"},
    {"id": "acionista_clube", "fontes": ["acionista"], "tipo": "cauda", "rx": r"\bclube acionista\b"},
    {"id": "acionista_filtro", "fontes": ["acionista"], "tipo": "cauda", "rx": r"\bfiltro avancado dos fiis\b"},
    {"id": "acionista_estrategia", "fontes": ["acionista"], "tipo": "cauda",
     "rx": r"\bquer saber se ele entra na sua estrategia\b"},
    {"id": "orion_carteira", "fontes": ["orionresearch"], "tipo": "cauda",
     "rx": r"^(?=.*\borion research\b)(?=.*\b(carteira recomendada|portfolios|confira aqui|clique aqui)\b)"},
    {"id": "clubefii_ferramenta", "fontes": ["clubefiinews"], "tipo": "cauda",
     "rx": r"\bo clube fii oferece\b|\bbasta acessar o menu\b"},
    {"id": "infomoney_mba", "fontes": ["infomoney"], "tipo": "cauda", "rx": r"\bmba em acoes\b|\bdo infomoney em parceria\b"},
    {"id": "infomoney_programa", "fontes": ["infomoney"], "tipo": "cauda",
     "rx": r"\b(confere|confira|assista)\b.{0,120}\b(liga de fiis|canal do infomoney)\b"},
    {"id": "nord_clique", "fontes": ["nordinvestimentos"], "tipo": "cauda", "rx": r"\bclique (aqui|abaixo) para (acessar|ler)\b"},
    {"id": "chamada_mais_materias", "fontes": [], "tipo": "linha", "rx": r"^mais materias$", "max_chars": 80},
    {"id": "chamada_mais_sobre", "fontes": [], "tipo": "linha", "rx": r"^mais sobre \w", "max_chars": 80,
     "fim_interrogacao": True},
    {"id": "chamada_confira_aqui", "fontes": [], "tipo": "linha", "rx": r"^confira aqui$", "max_chars": 80},
    {"id": "chamada_confira_link", "fontes": [], "tipo": "linha", "rx": r"^confira acessando o link abaixo$", "max_chars": 80},
    {"id": "chamada_clique_acesse", "fontes": [], "tipo": "linha", "rx": r"\bclique aqui e acesse\b", "max_chars": 80},
]
RX_ANC = {a["id"]: re.compile(a["rx"]) for a in ANCORAS}


def sha_ancoras() -> str:
    d = {"ancoras": ANCORAS, "protegidos": PROTEGIDOS, "limite_corte": LIMITE_CORTE, "min_chars_resto": MIN_CHARS_RESTO,
         "cauda": CAUDA, "titulo_max": TITULO_MAX, "fontes_secundario": list(FONTES_SECUNDARIO)}
    return hashlib.sha256(json.dumps(d, sort_keys=True, ensure_ascii=True).encode("utf-8")).hexdigest()


def norm_pad(s: str) -> str:
    s = unicodedata.normalize("NFKD", (s or "").lower()).encode("ascii", "ignore").decode("ascii")
    return " ".join(re.sub(r"[\W_]+", " ", s).split())


def protegida(linha: str) -> bool:
    n = norm_pad(linha)
    return bool(n) and any(r.search(n) for r in RX_PROT.values())


def casa(anc: dict, linha: str) -> bool:
    bruta = linha.strip()
    if not bruta or protegida(linha):
        return False
    if anc.get("max_chars") and len(bruta) > anc["max_chars"]:
        return False
    if anc.get("fim_interrogacao") and not bruta.endswith("?"):
        return False
    return bool(RX_ANC[anc["id"]].search(norm_pad(bruta)))


def vale_para(anc: dict, fonte: str) -> bool:
    return not anc["fontes"] or fonte in anc["fontes"]


def titulo_curto(linha: str) -> bool:
    b = linha.strip()
    return bool(b) and len(b) <= TITULO_MAX and not b.endswith(".") and not protegida(linha)
# ---- fim da copia do diagnostico ----


def norm2(s: str) -> str:
    """Normalizacao das linhas de molde (a da limpeza 1.0.1): minusculas, sem pontuacao, espacos unicos."""
    return " ".join(re.sub(r"[\W_]+", " ", (s or "").lower()).split())


def chave_linha(linha: str) -> str:
    """A chave de linha da limpeza 1.0.1; vazia se a linha normalizada tem menos de 20 caracteres."""
    n = norm2(linha)
    return hashlib.sha1(n.encode("utf-8")).hexdigest()[:16] if len(n) >= MOLDE_MIN_CHARS else ""


def de_serie(fonte: str, linha: str, series: dict[str, set[str]]) -> bool:
    k = chave_linha(linha)
    return bool(k) and k in series.get(fonte, set())


def fica(fonte: str, linha: str, series: dict[str, set[str]]) -> bool:
    """Linha que nunca sai: aviso legal, cotacoes ou serie de um unico FII."""
    return protegida(linha) or de_serie(fonte, linha, series)


CAMPOS_NOVOS = ["escopo_v4", "n_chars_v4", "l3_ancora_cauda", "l3_linhas_cauda", "l3_linhas_chamada", "l3_chars_removidos",
                "l3_trava", "l3_candidata", "l3_linhas_protegidas_no_corte"] + [f"{k}_v4" for k in DERIVADOS]
CAMPOS_POR_FONTE = ["fonte", "paginas", "principal_v4", "para_secundario", "principal_v5", "paginas_candidatas",
                    "paginas_com_remocao", "paginas_trava", "fracao_trava", "linhas_cauda", "linhas_chamada",
                    "linhas_protegidas_no_corte", "chars_v4", "chars_removidos", "pct_chars_removidos"]
CAMPOS_COBERTURA = ["codigo", "paginas_principal_v4", "paginas_para_secundario", "paginas_principal_depois_da_p1a",
                    "fica_sem_pagina_no_principal"]
RE_CODIGO = re.compile(r"(?<![a-z0-9])([a-z]{4}1[1-4])(?![a-z0-9])")   # como a 1.0.1 (R2a): formato de codigo de FII
CAMPOS_LINHAS = ["fonte", "url", "ancora", "tipo", "indice", "trava", "linha"]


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


def com_texto(x: dict) -> bool:
    return not flag(x.get("nao_html")) and not str(x.get("erro_extracao") or "").strip()


def no_corpus(x: dict) -> bool:
    return x["janela"] in JANELAS_NO_CORPUS and com_texto(x)


def publicar(raiz: Path, destino_rel: str, arquivos: dict[str, bytes], manifesto: dict) -> Path:
    destino = (raiz / destino_rel).resolve()
    if not str(destino).startswith(str(raiz.resolve()) + os.sep):
        raise SystemExit("Destino fora da raiz do projeto")
    if destino.exists():
        raise SystemExit(f"Saida existente, sem sobrescrita: {destino}. Nada foi gravado.")
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=".limpeza_v5_tmp_", dir=destino.parent))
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
             "terminado": terminado}
        tmp = self.p.with_suffix(".tmp")
        tmp.write_text(json.dumps(d), encoding="utf-8")
        os.replace(tmp, self.p)


def carregar_coletor(caminho: Path, sha_esperado: str | None):
    if not caminho.exists():
        raise SystemExit(f"Coletor nao encontrado: {caminho}. Nada foi gravado.")
    sha = sha256_arquivo(caminho)
    if sha_esperado and sha != sha_esperado:
        raise SystemExit(f"Coletor com sha256 inesperado ({sha[:12]}...); esperado o 1.2.0. Nada foi gravado.")
    spec = importlib.util.spec_from_file_location("cd07b_coletor_limpeza_v5", caminho)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, sha


# ----------------------------------------------------------------- entradas

def ler_v4(pasta: Path) -> tuple[pd.DataFrame, dict, str]:
    man_p = pasta / MANIFESTO
    if not man_p.exists():
        raise SystemExit(f"Manifesto ausente: {man_p}. Nada foi gravado.")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    if man.get("versao") != VERSAO or str(man.get("revisao_script")) != "1.0.2" or str(man.get("ve2d_aprovada")) != "1":
        raise SystemExit("A publicacao lida nao e a limpeza 1.0.2 com a V-E2d aprovada (cd07b_textos_v4). Nada foi gravado.")
    for nome in ("cd07b_textos_meta.csv", "cd07b_textos.parquet"):
        p = pasta / nome
        if not p.exists() or sha256_arquivo(p) != man.get("outputs_sha256", {}).get(nome):
            raise SystemExit(f"{nome} ausente ou diferente do manifesto da v4. Nada foi gravado.")
    df = pd.read_parquet(pasta / "cd07b_textos.parquet")
    for c in ("url", "fonte", "janela", "nao_html", "erro_extracao", "escopo", "texto"):
        if c not in df.columns:
            raise SystemExit(f"Coluna {c} ausente na v4. Nada foi gravado.")
    if df["url"].duplicated().any():
        raise SystemExit("URL repetida na v4. Nada foi gravado.")
    return df, man, sha256_arquivo(man_p)


def ler_diag(pasta: Path, parquet_v4_sha: str) -> tuple[list[str], str]:
    man_p = pasta / MAN_DIAG
    if not man_p.exists():
        raise SystemExit(f"Diagnostico ausente: {pasta}. Rode antes o diagnostico (cd07b_diag_l3.py --write). "
                         "Nada foi gravado.")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    for nome, s in man.get("outputs_sha256", {}).items():
        if not (pasta / nome).exists() or sha256_arquivo(pasta / nome) != s:
            raise SystemExit(f"{nome} do diagnostico diferente do manifesto dele. Nada foi gravado.")
    if man.get("ancoras_sha256") != sha_ancoras():
        raise SystemExit("As ancoras do diagnostico nao sao as desta limpeza (sha256 diferente). Nada foi gravado.")
    if man.get("entrada", {}).get("parquet_sha256") != parquet_v4_sha:
        raise SystemExit("O diagnostico foi feito sobre outra v4 (parquet com sha256 diferente). Nada foi gravado.")
    validas = {a["id"] for a in ANCORAS}
    aceitas = list(man.get("aceitas") or [])
    if not set(aceitas) <= validas:
        raise SystemExit("O diagnostico aceitou ancoras desconhecidas. Nada foi gravado.")
    return aceitas, sha256_arquivo(man_p)


def ler_series_v3(pasta: Path) -> tuple[dict[str, set[str]], str, int]:
    """Lista das linhas das series de um unico FII (R2a, limpeza 1.0.1), conferida pelo manifesto da v3."""
    man_p = pasta / MANIFESTO
    p = pasta / ARQ_SERIES_V3
    if not man_p.exists() or not p.exists():
        raise SystemExit(f"Lista das series de um unico FII ausente ({pasta}). Nada foi gravado.")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    if man.get("versao") != VERSAO or str(man.get("revisao_script")) != "1.0.1":
        raise SystemExit("A pasta das series nao e a limpeza 1.0.1 (cd07b_textos_v3). Nada foi gravado.")
    sha = sha256_arquivo(p)
    if sha != man.get("outputs_sha256", {}).get(ARQ_SERIES_V3):
        raise SystemExit(f"{ARQ_SERIES_V3} diferente do manifesto da v3. Nada foi gravado.")
    series: dict[str, set[str]] = defaultdict(set)
    n = 0
    with p.open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if chave_linha(r["linha"]) != r["chave"]:
                raise SystemExit("Chave de linha da lista das series diferente da recalculada. Nada foi gravado.")
            series[r["fonte"]].add(r["chave"])
            n += 1
    return dict(series), sha, n


# ----------------------------------------------------------------- P1a e P2a

def escopo_novo(x: dict) -> str:
    esc = str(x.get("escopo") or "principal")
    return "secundario" if (esc == "principal" and x["fonte"] in FONTES_SECUNDARIO) else esc


def limpar_pagina(x: dict, aceitas: set[str], series: dict[str, set[str]]) -> tuple[str, dict, list[dict]]:
    """Texto v5, contagens e linhas removidas (ou que seriam removidas, se a trava agir)."""
    esc = escopo_novo(x)
    info = {"escopo_v4": str(x.get("escopo") or ""), "escopo": esc, "n_chars_v4": len(str(x["texto"] or "")),
            "l3_ancora_cauda": "", "l3_linhas_cauda": 0, "l3_linhas_chamada": 0, "l3_chars_removidos": 0,
            "l3_trava": 0, "l3_candidata": 0, "l3_linhas_protegidas_no_corte": 0}
    if esc != "principal" or not no_corpus(x):
        return x["texto"], info, []
    f = x["fonte"]
    ls = str(x["texto"] or "").split("\n")
    sai: dict[int, tuple[str, str]] = {}
    cauda = [a for a in ANCORAS if a["tipo"] == "cauda" and a["id"] in aceitas and vale_para(a, f)]
    primeiro = None
    for i, l in enumerate(ls):
        hit = None if de_serie(f, l, series) else next((a for a in cauda if casa(a, l)), None)
        if hit:
            primeiro = (i, hit["id"])
            break
    if primeiro:
        i, aid = primeiro
        ini = i
        j = i - 1
        while j >= 0 and not ls[j].strip():
            j -= 1
        if j >= 0 and titulo_curto(ls[j]) and not de_serie(f, ls[j], series):
            ini = j
        for k in range(ini, len(ls)):
            if not ls[k].strip():
                continue
            if fica(f, ls[k], series):
                info["l3_linhas_protegidas_no_corte"] += 1
            else:
                sai[k] = (aid, "cauda")
        info["l3_ancora_cauda"] = aid
    linha_anc = [a for a in ANCORAS if a["tipo"] == "linha" and a["id"] in aceitas and vale_para(a, f)]
    for k, l in enumerate(ls):
        if k in sai or de_serie(f, l, series):
            continue
        hit = next((a for a in linha_anc if casa(a, l)), None)
        if hit:
            sai[k] = (hit["id"], "linha")
    if not sai:
        return x["texto"], info, []
    total = sum(len(l.strip()) for l in ls)
    removidos = sum(len(ls[k].strip()) for k in sai)
    trava = int(removidos > LIMITE_CORTE * total or total - removidos < MIN_CHARS_RESTO)
    novo = x["texto"] if trava else "\n".join(l for k, l in enumerate(ls) if k not in sai)
    info.update({"l3_candidata": 1, "l3_trava": trava,
                 "l3_linhas_cauda": 0 if trava else sum(1 for v in sai.values() if v[1] == "cauda"),
                 "l3_linhas_chamada": 0 if trava else sum(1 for v in sai.values() if v[1] == "linha"),
                 "l3_chars_removidos": 0 if trava else removidos,
                 "l3_linhas_protegidas_no_corte": 0 if trava else info["l3_linhas_protegidas_no_corte"]})
    linhas = [{"fonte": x["fonte"], "url": x["url"], "ancora": v[0], "tipo": v[1], "indice": k, "trava": trava,
               "linha": ls[k]} for k, v in sorted(sai.items())]
    return novo, info, linhas


def recalcular(v5: list[dict], col) -> dict[str, int]:
    """Como a 1.0.2: tamanhos, sha256 e marcas F4a no texto novo; os valores da v4 ficam em <campo>_v4."""
    trabalho = []
    for x in v5:
        for k in DERIVADOS:
            x[f"{k}_v4"] = x.get(k, "")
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
    for x in v5:
        t = por_url.get(x["url"])
        if t:
            x.update(n_trechos_repetidos=str(t["n_trechos_repetidos"]), marca_trecho_repetido=str(t["marca_trecho_repetido"]),
                     marcada=str(t["marcada"]))
    return achados


def conferir_ve2e(v4: list[dict], v5: list[dict], removidas: list[dict], por_fonte: list[dict], aceitas: set[str],
                  series: dict[str, set[str]]) -> list[dict]:
    itens = []

    def item(nome, ok, detalhe=""):
        itens.append({"verificacao": nome, "aprovada": int(bool(ok)), "detalhe": detalhe})

    item("mesmas_paginas", [x["url"] for x in v4] == [x["url"] for x in v5], f"{len(v4)} v4; {len(v5)} v5")
    sai = defaultdict(set)
    for r in removidas:
        if not r["trava"]:
            sai[r["url"]].add(int(r["indice"]))
    ruins = 0
    for a, b in zip(v4, v5):
        ls = str(a["texto"] or "").split("\n")
        esperado = "\n".join(l for k, l in enumerate(ls) if k not in sai.get(a["url"], set())) if sai.get(a["url"]) else a["texto"]
        if b["texto"] != esperado:
            ruins += 1
    item("texto_v5_e_v4_menos_as_linhas_removidas", ruins == 0, f"{ruins} paginas com diferenca")
    prot = sum(1 for r in removidas if not r["trava"] and protegida(r["linha"]))
    item("aviso_legal_e_cotacoes_ficam", prot == 0, f"{prot} linhas protegidas removidas")
    fora = sum(1 for r in removidas if r["ancora"] not in aceitas)
    item("so_ancoras_aceitas", fora == 0, f"{fora} linhas por ancora nao aceita; aceitas: {', '.join(sorted(aceitas)) or 'nenhuma'}")
    por_url5 = {x["url"]: x for x in v5}
    fora_p = sum(1 for r in removidas if por_url5[r["url"]]["escopo"] != "principal" or not no_corpus(por_url5[r["url"]]))
    item("so_no_principal_depois_da_p1a", fora_p == 0, f"{fora_p} linhas fora do principal")
    acima = [f"{r['fonte']} ({r['paginas_trava']} de {r['paginas_candidatas']})" for r in por_fonte
             if r["paginas_candidatas"] and r["paginas_trava"] > FRACAO_MAX_TRAVA * r["paginas_candidatas"]]
    item("trava_ate_um_terco_por_fonte", not acima, "; ".join(acima) or "nenhuma fonte acima de 1/3")
    errados = sum(1 for x in v5 if com_texto(x) and (x["sha256_extraido"] != sha256_bytes(str(x["texto"] or "").encode("utf-8"))
                                                     or x["n_chars"] != str(len(str(x["texto"] or "")))))
    iguais = sum(1 for a, b in zip(v4, v5) if com_texto(b) and b["texto"] == a["texto"]
                 and (b["sha256_extraido"] != str(a.get("sha256_extraido", ""))
                      or b["sha256_normalizado"] != str(a.get("sha256_normalizado", ""))))
    item("sha256_e_tamanho_do_texto_v5", errados == 0 and iguais == 0,
         f"{errados} paginas com sha256 ou tamanho errado; {iguais} paginas sem remocao com sha256 diferente do da v4")
    mud = [(a["fonte"], str(a.get("escopo")), b["escopo"]) for a, b in zip(v4, v5) if str(a.get("escopo")) != b["escopo"]]
    ruins_esc = [m for m in mud if not (m[0] in FONTES_SECUNDARIO and m[1] == "principal" and m[2] == "secundario")]
    faltam = sum(1 for a, b in zip(v4, v5) if a["fonte"] in FONTES_SECUNDARIO and str(a.get("escopo")) == "principal"
                 and b["escopo"] != "secundario")
    item("escopo_so_muda_pela_p1a", not ruins_esc and faltam == 0,
         f"{len(mud)} paginas para secundario; {len(ruins_esc)} mudancas fora da P1a; {faltam} que deveriam mudar")
    ser = sum(1 for r in removidas if not r["trava"] and de_serie(r["fonte"], r["linha"], series))
    item("series_de_um_fii_ficam", ser == 0, f"{ser} linhas de serie de um unico FII removidas; lista da v3 com "
         f"{sum(len(v) for v in series.values())} linhas")
    soma = lambda t: sum(len(l.strip()) for l in str(t or "").split("\n"))
    trav_mud = sum(1 for a, b in zip(v4, v5) if b.get("l3_trava") and b["texto"] != a["texto"])
    acima_corte = 0
    for a, b in zip(v4, v5):
        if b["texto"] != a["texto"]:
            tot, resto = soma(a["texto"]), soma(b["texto"])
            if tot - resto > LIMITE_CORTE * tot or resto < MIN_CHARS_RESTO:
                acima_corte += 1
    item("travas_respeitadas", trav_mud == 0 and acima_corte == 0,
         f"{trav_mud} paginas na trava com texto alterado; {acima_corte} paginas alteradas com corte acima de 35% ou "
         f"menos de 200 caracteres")
    sobra = 0
    for b in v5:
        if b["escopo"] != "principal" or not no_corpus(b) or b.get("l3_trava"):
            continue
        ancs = [an for an in ANCORAS if an["id"] in aceitas and vale_para(an, b["fonte"])]
        if any(not de_serie(b["fonte"], l, series) and any(casa(an, l) for an in ancs) for l in str(b["texto"] or "").split("\n")):
            sobra += 1
    item("cobertura_nenhuma_ancora_aceita_sobra", sobra == 0, f"{sobra} paginas do principal, fora da trava, ainda com ancora aceita")
    return itens


def resumo_por_fonte(v4: list[dict], v5: list[dict]) -> list[dict]:
    out = []
    for f in sorted({x["fonte"] for x in v5}):
        a4 = [x for x in v4 if x["fonte"] == f]
        rs = [x for x in v5 if x["fonte"] == f]
        p4 = sum(1 for x in a4 if no_corpus(x) and str(x.get("escopo")) == "principal")
        p5 = sum(1 for x in rs if no_corpus(x) and x["escopo"] == "principal")
        cand = sum(x["l3_candidata"] for x in rs)
        trav = sum(x["l3_trava"] for x in rs)
        ch4 = sum(x["n_chars_v4"] for x in rs if no_corpus(x) and x["escopo"] == "principal")
        rem = sum(x["l3_chars_removidos"] for x in rs)
        out.append({"fonte": f, "paginas": len(rs), "principal_v4": p4,
                    "para_secundario": sum(1 for x in rs if x["escopo"] == "secundario" and x["escopo_v4"] == "principal"),
                    "principal_v5": p5, "paginas_candidatas": cand,
                    "paginas_com_remocao": sum(x["l3_chars_removidos"] > 0 for x in rs), "paginas_trava": trav,
                    "fracao_trava": round(trav / cand, 4) if cand else 0.0,
                    "linhas_cauda": sum(x["l3_linhas_cauda"] for x in rs),
                    "linhas_chamada": sum(x["l3_linhas_chamada"] for x in rs),
                    "linhas_protegidas_no_corte": sum(x["l3_linhas_protegidas_no_corte"] for x in rs),
                    "chars_v4": ch4, "chars_removidos": rem,
                    "pct_chars_removidos": round(100 * rem / ch4, 2) if ch4 else 0.0})
    return out


def cobertura_codigos(v4: list[dict], v5: list[dict]) -> tuple[list[dict], str]:
    """P1a: paginas do principal por codigo no formato de FII (endereco, titulo e texto da v4). Medida, nao decisao:
    o formato tambem pega units de acoes (xxxx11), por isso o nome 'codigo'."""
    antes, sai = defaultdict(int), defaultdict(int)
    for a, b in zip(v4, v5):
        if not (no_corpus(a) and str(a.get("escopo")) == "principal"):
            continue
        cods = set(RE_CODIGO.findall(" ".join(str(a.get(c) or "") for c in ("url", "titulo", "texto")).lower()))
        for c in cods:
            antes[c] += 1
            if b["escopo"] != "principal":
                sai[c] += 1
    linhas = [{"codigo": c.upper(), "paginas_principal_v4": antes[c], "paginas_para_secundario": sai[c],
               "paginas_principal_depois_da_p1a": antes[c] - sai[c], "fica_sem_pagina_no_principal": int(antes[c] == sai[c])}
              for c in sorted(antes) if sai[c]]
    perdem = sum(r["fica_sem_pagina_no_principal"] for r in linhas)
    txt = (f"P1a, cobertura por codigo no formato de FII: {len(antes)} codigos no principal da v4; {len(linhas)} perdem "
           f"paginas; {perdem} ficam sem pagina no principal (lista em cd07b_p1a_cobertura_codigos.csv)")
    return linhas, txt


def texto_resumo(por_fonte: list[dict], ve2e: list[dict], aceitas: list[str], segundos: float, n: int, f4a: str,
                 extra: list[str]) -> str:
    ok = all(v["aprovada"] for v in ve2e)
    tot = {k: sum(r[k] for r in por_fonte) for k in ("principal_v4", "para_secundario", "principal_v5", "paginas_candidatas",
                                                      "paginas_com_remocao", "paginas_trava", "linhas_cauda",
                                                      "linhas_chamada", "linhas_protegidas_no_corte", "chars_v4",
                                                      "chars_removidos")}
    out = [f"{VERSAO} {REVISAO} ({ETAPA}) - {agora_utc()} - {n} paginas em {segundos:.0f} s",
           f"ancoras aceitas pelo diagnostico ({len(aceitas)}): {', '.join(aceitas) or 'nenhuma'}",
           f"P1a: {tot['para_secundario']} paginas do principal passam para o escopo secundario; principal: "
           f"{tot['principal_v4']} na v4 -> {tot['principal_v5']} na v5",
           f"P2a: paginas com ancora {tot['paginas_candidatas']}; com remocao {tot['paginas_com_remocao']}; na trava "
           f"{tot['paginas_trava']}; linhas removidas: cauda {tot['linhas_cauda']}, chamada {tot['linhas_chamada']}; "
           f"caracteres {tot['chars_removidos']} de {tot['chars_v4']} do principal "
           f"({100 * tot['chars_removidos'] / max(tot['chars_v4'], 1):.2f}%); linhas protegidas mantidas dentro do corte "
           f"{tot['linhas_protegidas_no_corte']}", f4a] + extra + ["", "Por fonte (so as que mudam):"]
    for r in por_fonte:
        if r["para_secundario"] or r["paginas_candidatas"]:
            out.append(f"  {r['fonte']}: para secundario {r['para_secundario']}; com remocao {r['paginas_com_remocao']}; "
                       f"trava {r['paginas_trava']} de {r['paginas_candidatas']}; linhas {r['linhas_cauda']}/"
                       f"{r['linhas_chamada']}; {r['pct_chars_removidos']}% dos caracteres")
    out += ["", "V-E2e:"] + [f"  {v['verificacao']}: {'ok' if v['aprovada'] else 'FALHOU'} ({v['detalhe']})" for v in ve2e]
    out.append(f"V-E2e: {'APROVADA' if ok else 'REPROVADA'}")
    return "\n".join(out) + "\n"


def executar(a: argparse.Namespace) -> int:
    t0 = time.time()
    raiz = Path(a.root).resolve()
    prog = Progresso(a.progresso)
    pasta = raiz / a.textos
    df, man4, sha_man4 = ler_v4(pasta)
    parq4 = sha256_arquivo(pasta / "cd07b_textos.parquet")
    aceitas, sha_diag = ler_diag(raiz / a.diag, parq4)
    series, sha_series, n_series = ler_series_v3(raiz / a.series)
    col, sha_col = carregar_coletor(raiz / a.coletor, None if getattr(a, "_sem_sha", False) else SHA_COLETOR)
    registros = df.to_dict("records")
    n = len(registros)
    v5, removidas = [], []
    for i, x in enumerate(registros, 1):
        novo, info, ls = limpar_pagina(x, set(aceitas), series)
        y = dict(x)
        y["texto"] = novo
        y.update(info)
        v5.append(y)
        removidas += ls
        prog(i, n, "limpando")
    prog(n, n, "recalculando sha256 e marcas F4a")
    achados = recalcular(v5, col)
    novos = sum(1 for x in v5 if x["sha256_extraido"] != x["sha256_extraido_v4"])
    f4a = (f"campos do texto recalculados: {novos} paginas com sha256 novo; marca F4a em "
           f"{sum(flag(x.get('marca_trecho_repetido_v4')) for x in v5)} paginas na v4 e "
           f"{sum(flag(x.get('marca_trecho_repetido')) for x in v5)} na v5")
    por_fonte = resumo_por_fonte(registros, v5)
    ve2e = conferir_ve2e(registros, v5, removidas, por_fonte, set(aceitas), series)
    aprovada = all(v["aprovada"] for v in ve2e)
    cob, txt_cob = cobertura_codigos(registros, v5)
    extra = [txt_cob, f"series de um unico FII (lista da v3): {n_series} linhas protegidas"]
    texto = texto_resumo(por_fonte, ve2e, aceitas, time.time() - t0, n, f4a, extra)
    prog(n, n, "concluido", terminado=True)
    print(("PREVIA (nada foi gravado)\n" if not a.write else "") + texto, flush=True)
    if not aprovada:
        print("A V-E2e nao foi aprovada. Nada foi gravado.", flush=True)
        return 3
    if not a.write:
        print("Para gravar: python scripts/cd07b_limpar_v5.py --write")
        return 0
    cols = list(df.columns) + [c for c in CAMPOS_NOVOS if c not in df.columns]
    out = pd.DataFrame(v5)[cols]
    for c in CAMPOS_NOVOS + ["n_chars", "escopo"]:
        out[c] = out[c].astype(str)
    buf = io.BytesIO()
    out.to_parquet(buf, index=False)
    meta_cols = [c for c in cols if c not in ("titulo", "texto", "titulo_v1")]
    arquivos = {"cd07b_textos.parquet": buf.getvalue(),
                "cd07b_textos_meta.csv": csv_bytes(out[meta_cols].to_dict("records"), meta_cols),
                "cd07b_l3_por_fonte.csv": csv_bytes(por_fonte, CAMPOS_POR_FONTE),
                "cd07b_ve2e.csv": csv_bytes(ve2e, ["verificacao", "aprovada", "detalhe"]),
                "cd07b_p1a_cobertura_codigos.csv": csv_bytes(cob, CAMPOS_COBERTURA),
                ARQ_LINHAS: csv_bytes(removidas, CAMPOS_LINHAS),
                "cd07b_limpeza_resumo.txt": texto.encode("utf-8")}
    manifesto = {"versao": VERSAO, "revisao_script": REVISAO, "etapa": ETAPA, "criado_em_utc": agora_utc(),
                 "script_sha256": sha256_arquivo(Path(__file__).resolve()),
                 "proposta": "claude/proposta_cd07b_limpeza_103_v1.md; ok em 01/12/2026, 18h42 (P1a, P2a, P3a)",
                 "entrada": {"pasta": a.textos, "manifesto_sha256": sha_man4, "parquet_sha256": parq4,
                             "meta_sha256": sha256_arquivo(pasta / "cd07b_textos_meta.csv")},
                 "diagnostico": {"pasta": a.diag, "manifesto_sha256": sha_diag}, "ancoras_sha256": sha_ancoras(),
                 "series_de_um_fii": {"pasta": a.series, "arquivo": ARQ_SERIES_V3, "sha256": sha_series, "linhas": n_series},
                 "ancoras_aceitas": aceitas, "fontes_secundario": list(FONTES_SECUNDARIO),
                 "trava": {"limite_corte": LIMITE_CORTE, "min_chars_resto": MIN_CHARS_RESTO,
                           "fracao_max_por_fonte": FRACAO_MAX_TRAVA},
                 "janelas_no_corpus": list(JANELAS_NO_CORPUS), "coletor_sha256": sha_col,
                 "campos_recalculados": ["n_chars"] + list(DERIVADOS), "trechos_repetidos_por_fonte_v5": achados,
                 "regras_site": man4.get("regras_site"), "ve2_aprovada": man4.get("ve2_aprovada"),
                 "ve2d_aprovada": man4.get("ve2d_aprovada"), "ve2e": ve2e, "ve2e_aprovada": int(aprovada), "paginas": n,
                 "escopos": sorted({x["escopo"] for x in v5}), "texto_so_no_wsl": ["cd07b_textos.parquet", ARQ_LINHAS]}
    pub = publicar(raiz, a.saida or TEXTOS_V5, arquivos, manifesto)
    print(f"Publicado em {pub.relative_to(raiz)}", flush=True)
    return 0


# ----------------------------------------------------------------- self-test

def _self_test(raiz_real: Path, coletor_rel: str) -> int:
    col, _ = carregar_coletor(raiz_real / coletor_rel, SHA_COLETOR)
    checks = [0]
    falhas = []

    def checa(c, m):
        checks[0] += 1
        if not c:
            falhas.append(m)

    corpo = lambda f, i: "\n".join(f"Paragrafo {k} da noticia {i} de {f}: o fundo imobiliario informou aos cotistas que a "
                                   f"vacancia caiu e que os contratos {i}-{k} foram renegociados." for k in range(5))
    AVISO = "Este conteúdo não constitui recomendação de investimento."
    SERIE_A = "Orion Research e o QRST11: carteira recomendada desde 2021"
    SERIE_B = "Série do QRST11: rendimento mensal distribuído aos cotistas do fundo."
    ORION_ANC = "A carteira recomendada da Orion Research tem o fundo. Confira aqui!"
    SERIES = {"orionresearch": {chave_linha(SERIE_A), chave_linha(SERIE_B)}}

    def pag(f, i, extra_fim="", escopo="principal", janela="dentro", extra_ini="", texto=None):
        t = texto if texto is not None else (extra_ini + "\n" if extra_ini else "") + corpo(f, i) + ("\n" + extra_fim if extra_fim else "")
        return {"url": f"https://{f}.com.br/n-{i}/", "fonte": f, "janela": janela, "nao_html": "0", "erro_extracao": "",
                "escopo": escopo, "com_video": "0", "titulo": f"T{i}", "titulo_v1": f"T{i}", "texto": t,
                "n_chars": str(len(t)), "n_paragrafos": "5", "marca_curto": "0", "marca_sem_titulo": "0", "marca_sem_data": "0",
                "n_trechos_repetidos": "0", "marca_trecho_repetido": "0", "marcada": "0",
                "sha256_extraido": sha256_bytes(t.encode("utf-8")),
                "sha256_normalizado": sha256_bytes(col.texto_normalizado(f"T{i}", t).encode("utf-8"))}

    orion_serie = corpo("orionresearch", 1) + "\n" + SERIE_A + "\n" + ORION_ANC + "\nOutra linha de propaganda da casa.\n" + SERIE_B
    regs = [pag("acionista", 0, "Mais matérias\nQuer saber se ele entra na sua estratégia?\nAcesse o Clube Acionista.\n" + AVISO),
            pag("acionista", 1, "Avalie Suas Oportunidades\nUse o Filtro Avançado dos FIIs para achar fundos."),
            pag("acionista", 2),
            pag("acionista", 3, "Mais matérias", janela="depois"),
            pag("orionresearch", 0, ORION_ANC),
            pag("suno", 0, "Mais sobre FII?"),
            pag("suno", 1, "Mais sobre FII"),
            pag("capitalizo", 0, "Mais matérias\nO ZZZW11 subiu."),
            pag("capitalizo", 1, escopo="video"),
            pag("daytradebrasil", 0, "O QRST11 caiu."),
            pag("infomoney", 0, extra_ini="Conheça o MBA em Ações do InfoMoney em parceria com o Ibmec"),
            pag("orionresearch", 1, texto=orion_serie)]
    aceitas = {"acionista_mais_materias", "acionista_clube", "acionista_filtro", "acionista_estrategia",
               "chamada_mais_sobre", "chamada_mais_materias", "infomoney_mba", "orion_carteira"}
    sem_orion = aceitas - {"orion_carteira"}

    # 1) por pagina
    t, info, ls = limpar_pagina(regs[0], aceitas, SERIES)
    checa(t == corpo("acionista", 0) + "\n" + AVISO and info["l3_ancora_cauda"] == "acionista_mais_materias"
          and info["l3_linhas_cauda"] == 3 and info["l3_trava"] == 0 and info["l3_linhas_protegidas_no_corte"] == 1,
          f"cauda do acionista, aviso legal fica ({info})")
    t, info, _ = limpar_pagina(regs[1], aceitas, SERIES)
    checa(t == corpo("acionista", 1) and info["l3_linhas_cauda"] == 2, "titulo curto antes da ancora sai junto")
    t, info, _ = limpar_pagina(regs[1], aceitas - {"acionista_filtro"}, SERIES)
    checa(t == regs[1]["texto"] and info["l3_candidata"] == 0, "ancora nao aceita nao corta")
    t, info, _ = limpar_pagina(regs[3], aceitas, SERIES)
    checa(t == regs[3]["texto"] and info["l3_candidata"] == 0, "fora da janela nao muda")
    t, info, _ = limpar_pagina(regs[4], sem_orion, SERIES)
    checa(t == regs[4]["texto"], "orion nao aceita nao corta")
    t, info, _ = limpar_pagina(regs[4], aceitas, SERIES)
    checa(t == corpo("orionresearch", 0) and info["l3_linhas_cauda"] == 1, "orion aceita corta")
    t, info, _ = limpar_pagina(regs[5], aceitas, SERIES)
    checa(t == corpo("suno", 0) and info["l3_linhas_chamada"] == 1, "chamada 'mais sobre ...?' sai")
    t, _, _ = limpar_pagina(regs[6], aceitas, SERIES)
    checa(t == regs[6]["texto"], "'mais sobre' sem interrogacao fica")
    t, info, _ = limpar_pagina(regs[7], aceitas, SERIES)
    checa(t == regs[7]["texto"] and info["escopo"] == "secundario" and info["l3_candidata"] == 0,
          "P1a: capitalizo vai para secundario e nao e limpo")
    _, info, _ = limpar_pagina(regs[8], aceitas, SERIES)
    checa(info["escopo"] == "video", "pagina de video continua video")
    _, info, _ = limpar_pagina(regs[9], aceitas, SERIES)
    checa(info["escopo"] == "secundario", "P1a: daytradebrasil")
    t, info, ls = limpar_pagina(regs[10], aceitas, SERIES)
    checa(t == regs[10]["texto"] and info["l3_trava"] == 1 and info["l3_candidata"] == 1 and ls and ls[0]["trava"] == 1,
          f"ancora no comeco: o corte passaria de 35% e a trava age ({info})")
    curto = pag("acionista", 9, texto="Noticia curta sobre o fundo, com menos de duzentos caracteres.\nMais matérias\nVeja")
    t, info, _ = limpar_pagina(curto, aceitas, SERIES)
    checa(info["l3_trava"] == 1 and t == curto["texto"], "trava pela sobra minima")
    longo = pag("acionista", 8, texto=corpo("acionista", 8).split("\n", 3)[0] + "\n" + corpo("acionista", 8).split("\n")[1] + "\n"
                + "Quer saber se ele entra na sua estratégia?\n" + "\n".join(f"Linha {k} da propaganda da casa, com a "
                                                                          f"oferta de assinatura e os bonus." for k in range(3)))
    tot_l = sum(len(l.strip()) for l in longo["texto"].split("\n"))
    t, info, _ = limpar_pagina(longo, aceitas, SERIES)
    checa(info["l3_trava"] == 1 and t == longo["texto"] and tot_l - sum(len(l.strip()) for l in corpo("acionista", 8).split("\n")[:2]) > 0.35 * tot_l
          and sum(len(l.strip()) for l in corpo("acionista", 8).split("\n")[:2]) >= MIN_CHARS_RESTO,
          f"trava pelos 35% (sobrariam 200 ou mais caracteres) ({info})")
    t, info, _ = limpar_pagina(regs[11], aceitas, SERIES)
    checa(t == corpo("orionresearch", 1) + "\n" + SERIE_A + "\n" + SERIE_B and info["l3_linhas_cauda"] == 2
          and info["l3_linhas_protegidas_no_corte"] == 1, f"series de um unico FII ficam, antes e dentro do corte ({info})")
    t, info, _ = limpar_pagina(regs[11], aceitas, {})
    checa(t == corpo("orionresearch", 1) and info["l3_linhas_cauda"] == 4, "sem a lista, a linha de serie seria o inicio do corte")
    chama_serie = pag("orionresearch", 7, "Mais sobre o QRST11 e a sua série de rendimentos?")
    ser2 = {"orionresearch": {chave_linha("Mais sobre o QRST11 e a sua série de rendimentos?")}}
    t, info, _ = limpar_pagina(chama_serie, aceitas, ser2)
    checa(t == chama_serie["texto"] and info["l3_candidata"] == 0, "chamada que e linha de serie fica")
    t, _, _ = limpar_pagina(chama_serie, aceitas, {})
    checa(t == corpo("orionresearch", 7), "a mesma chamada sai sem a lista")
    checa(chave_linha("Série do QRST11: rendimento!") == chave_linha("série do qrst11   rendimento") and chave_linha("curta") == "",
          "chave de linha como a 1.0.1")

    # 2) V-E2e com casos que devem reprovar
    def processa(rs, ac, se):
        v5, rem = [], []
        for x in rs:
            novo, info, ls_ = limpar_pagina(x, ac, se)
            y = dict(x)
            y["texto"] = novo
            y.update(info)
            v5.append(y)
            rem += ls_
        recalcular(v5, col)
        return v5, rem

    def ve(rs, v5, rem, ac, se):
        return {v["verificacao"]: v["aprovada"] for v in conferir_ve2e(rs, v5, rem, resumo_por_fonte(rs, v5), ac, se)}

    base = regs + [pag("infomoney", k, "Conheça o MBA em Ações do InfoMoney em parceria com o Ibmec") for k in (11, 12, 13)]
    v5, rem = processa(base, aceitas, SERIES)
    r = ve(base, v5, rem, aceitas, SERIES)
    checa(all(r.values()) and len(r) == 11, f"V-E2e aprovada no caso base ({r})")
    i11 = [x["url"] for x in base].index("https://orionresearch.com.br/n-1/")
    rem2 = rem + [{"fonte": "orionresearch", "url": base[i11]["url"], "ancora": "orion_carteira", "tipo": "cauda",
                   "indice": 5, "trava": 0, "linha": SERIE_A}]
    v5b = [dict(x) for x in v5]
    v5b[i11]["texto"] = "\n".join(l for k, l in enumerate(base[i11]["texto"].split("\n")) if k not in (5, 6, 7))
    r = ve(base, v5b, rem2, aceitas, SERIES)
    checa(r["series_de_um_fii_ficam"] == 0, "V-E2e: linha de serie removida reprova")
    i10 = [x["url"] for x in base].index("https://infomoney.com.br/n-0/")
    v5c = [dict(x) for x in v5]
    v5c[i10]["texto"] = corpo("infomoney", 0)
    r = ve(base, v5c, rem, aceitas, SERIES)
    checa(r["travas_respeitadas"] == 0 and r["texto_v5_e_v4_menos_as_linhas_removidas"] == 0,
          "V-E2e: pagina na trava alterada reprova")
    i0 = 0
    v5d = [dict(x) for x in v5]
    v5d[i0]["texto"] = v5[i0]["texto"] + "\nMais matérias"
    v5d[i0]["sha256_extraido"] = sha256_bytes(v5d[i0]["texto"].encode())
    v5d[i0]["n_chars"] = str(len(v5d[i0]["texto"]))
    r = ve(base, v5d, rem, aceitas, SERIES)
    checa(r["cobertura_nenhuma_ancora_aceita_sobra"] == 0, "V-E2e: ancora aceita que sobra reprova")
    rem3 = rem + [{"fonte": "acionista", "url": base[0]["url"], "ancora": "acionista_mais_materias", "tipo": "cauda",
                   "indice": 9, "trava": 0, "linha": AVISO}]
    r = ve(base, v5, rem3, aceitas, SERIES)
    checa(r["aviso_legal_e_cotacoes_ficam"] == 0, "V-E2e: aviso legal removido reprova")
    r = ve(base, v5, rem, aceitas - {"acionista_mais_materias"}, SERIES)
    checa(r["so_ancoras_aceitas"] == 0, "V-E2e: ancora fora das aceitas reprova")
    v5e = [dict(x) for x in v5]
    v5e[2]["escopo"] = "secundario"
    r = ve(base, v5e, rem, aceitas, SERIES)
    checa(r["escopo_so_muda_pela_p1a"] == 0, "V-E2e: escopo mudado fora da P1a reprova")
    v5f = [dict(x) for x in v5]
    v5f[2]["sha256_extraido"] = "0" * 64
    r = ve(base, v5f, rem, aceitas, SERIES)
    checa(r["sha256_e_tamanho_do_texto_v5"] == 0, "V-E2e: sha256 errado reprova")
    v5g = [dict(x) for x in v5]
    i9 = [x["url"] for x in base].index("https://daytradebrasil.com.br/n-0/")
    v5g[i9]["escopo"] = "principal"
    r = ve(base, v5g, rem, aceitas, SERIES)
    checa(r["escopo_so_muda_pela_p1a"] == 0, "V-E2e: pagina da P1a que ficou no principal reprova")
    rem4 = rem + [{"fonte": "capitalizo", "url": base[7]["url"], "ancora": "chamada_mais_materias", "tipo": "linha",
                   "indice": 5, "trava": 0, "linha": "Mais matérias"}]
    r = ve(base, v5, rem4, aceitas, SERIES)
    checa(r["so_no_principal_depois_da_p1a"] == 0, "V-E2e: remocao fora do principal reprova")
    cob, txt = cobertura_codigos(base, v5)
    cd = {c["codigo"]: c for c in cob}
    checa(set(cd) == {"ZZZW11", "QRST11"} and cd["ZZZW11"]["fica_sem_pagina_no_principal"] == 1
          and cd["QRST11"]["fica_sem_pagina_no_principal"] == 0 and cd["QRST11"]["paginas_principal_depois_da_p1a"] == 1,
          f"cobertura por codigo da P1a ({cob})")

    # 3) ponta a ponta
    def monta(raiz: Path, regs_: list[dict], aceitas_: list[str], sha_anc: str | None = None, parq_sha: str | None = None,
              man4_mod: dict | None = None, series_mod: str | None = None) -> None:
        p4 = raiz / TEXTOS_V4
        p4.mkdir(parents=True)
        (raiz / "scripts").mkdir(exist_ok=True)
        shutil.copy2(raiz_real / coletor_rel, raiz / COLETOR_PADRAO)
        d = pd.DataFrame(regs_)
        d.to_parquet(p4 / "cd07b_textos.parquet", index=False)
        mc = [c for c in d.columns if c not in ("titulo", "texto", "titulo_v1")]
        (p4 / "cd07b_textos_meta.csv").write_bytes(csv_bytes(d[mc].to_dict("records"), mc))
        m4 = {"versao": VERSAO, "revisao_script": "1.0.2", "ve2_aprovada": 1, "ve2d_aprovada": 1, "regras_site": {"x": {}},
              "outputs_sha256": {p.name: sha256_arquivo(p) for p in p4.iterdir()}}
        m4.update(man4_mod or {})
        (p4 / MANIFESTO).write_bytes(json_bytes(m4))
        pd_ = raiz / DIAG
        pd_.mkdir(parents=True)
        (pd_ / "cd07b_l3_ancoras.csv").write_text("x\n", encoding="utf-8")
        md = {"ancoras_sha256": sha_anc or sha_ancoras(), "aceitas": aceitas_,
              "entrada": {"parquet_sha256": parq_sha or sha256_arquivo(p4 / "cd07b_textos.parquet")},
              "outputs_sha256": {"cd07b_l3_ancoras.csv": sha256_arquivo(pd_ / "cd07b_l3_ancoras.csv")}}
        (pd_ / MAN_DIAG).write_bytes(json_bytes(md))
        p3 = raiz / TEXTOS_V3
        p3.mkdir(parents=True)
        ls_ = [{"fonte": "orionresearch", "chave": chave_linha(l), "fii": "QRST11", "paginas_corpus": 9, "limite": 5,
                "paginas_com_a_linha": 9, "caracteres": len(l), "linha": l} for l in (SERIE_A, SERIE_B)]
        if series_mod == "chave":
            ls_[0]["chave"] = "0" * 16
        (p3 / ARQ_SERIES_V3).write_bytes(csv_bytes(ls_, ["fonte", "chave", "fii", "paginas_corpus", "limite",
                                                          "paginas_com_a_linha", "caracteres", "linha"]))
        m3 = {"versao": VERSAO, "revisao_script": "1.0.1" if series_mod != "revisao" else "1.0.0",
              "outputs_sha256": {ARQ_SERIES_V3: sha256_arquivo(p3 / ARQ_SERIES_V3) if series_mod != "sha" else "1" * 64}}
        (p3 / MANIFESTO).write_bytes(json_bytes(m3))

    def roda(raiz: Path, **kw) -> tuple[int, str]:
        base_ = dict(root=str(raiz), textos=TEXTOS_V4, diag=DIAG, series=TEXTOS_V3, saida=None, progresso=None, write=False,
                     coletor=COLETOR_PADRAO)
        base_.update(kw)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try:
                rc = executar(argparse.Namespace(**base_))
            except SystemExit as e:
                print(str(e))
                rc = 99
        return rc, buf.getvalue()

    regs2 = base + [pag("suno", k) for k in range(2, 8)] + [pag("acionista", k, "Mais matérias\nAcesse o Clube Acionista.")
                                                         for k in range(10, 14)]
    with tempfile.TemporaryDirectory() as td:
        raiz = Path(td) / "proj"
        monta(raiz, regs2, sorted(aceitas))
        antes = {p.name: sha256_arquivo(p) for p in (raiz / TEXTOS_V4).iterdir()}
        prog = Path(td) / "prog.json"
        rc, out = roda(raiz, progresso=str(prog))
        checa(rc == 0 and "PREVIA" in out and "V-E2e: APROVADA" in out and not (raiz / TEXTOS_V5).exists(), "previa: " + out[-600:])
        checa("2 linhas protegidas" in out and "ficam sem pagina no principal" in out, "resumo com series e cobertura")
        checa(json.loads(prog.read_text(encoding="utf-8"))["terminado"], "progresso terminado")
        rc, out = roda(raiz, write=True)
        checa(rc == 0 and (raiz / TEXTOS_V5 / MANIFESTO).exists(), "grava: " + out[-600:])
        checa({p.name: sha256_arquivo(p) for p in (raiz / TEXTOS_V4).iterdir()} == antes, "a v4 nao muda")
        m5 = json.loads((raiz / TEXTOS_V5 / MANIFESTO).read_text(encoding="utf-8"))
        checa(m5["revisao_script"] == "1.0.3" and m5["ve2e_aprovada"] == 1 and m5["ancoras_sha256"] == sha_ancoras()
              and set(m5["escopos"]) == {"principal", "secundario", "video"} and m5["series_de_um_fii"]["linhas"] == 2,
              f"manifesto da v5 ({m5.get('escopos')})")
        d5 = pd.read_parquet(raiz / TEXTOS_V5 / "cd07b_textos.parquet")
        r5 = {r["url"]: r for r in d5.to_dict("records")}
        a0 = r5["https://acionista.com.br/n-0/"]
        checa(a0["texto"] == corpo("acionista", 0) + "\n" + AVISO and a0["sha256_extraido"] == sha256_bytes(a0["texto"].encode())
              and a0["sha256_extraido_v4"] == regs[0]["sha256_extraido"] and a0["escopo_v4"] == "principal",
              "texto, sha256 novo e o da v4 guardado")
        o1 = r5["https://orionresearch.com.br/n-1/"]
        checa(SERIE_A in o1["texto"] and SERIE_B in o1["texto"] and ORION_ANC not in o1["texto"], "series ficam no parquet")
        s2 = r5["https://suno.com.br/n-2/"]
        checa(s2["sha256_extraido"] == s2["sha256_extraido_v4"] and s2["sha256_normalizado"] == s2["sha256_normalizado_v4"],
              "pagina sem remocao fica com o sha256 da v4")
        for nome in ("cd07b_textos_meta.csv", "cd07b_l3_por_fonte.csv", "cd07b_ve2e.csv", "cd07b_p1a_cobertura_codigos.csv",
                     "cd07b_limpeza_resumo.txt", MANIFESTO):
            b = (raiz / TEXTOS_V5 / nome).read_bytes()
            checa(b"Paragrafo" not in b and b"Clube Acionista" not in b and b"QRST11: rendimento" not in b,
                  f"{nome} sem texto")
        checa(b"Clube Acionista" in (raiz / TEXTOS_V5 / ARQ_LINHAS).read_bytes(), "lista das linhas removidas (so no WSL)")
        checa(all(sha256_arquivo(raiz / TEXTOS_V5 / n) == s for n, s in m5["outputs_sha256"].items()), "sha256 das saidas")
        rc, out = roda(raiz, write=True)
        checa(rc == 99 and "sem sobrescrita" in out, "nao sobrescreve")
    with tempfile.TemporaryDirectory() as td:          # trava em mais de 1/3 de uma fonte: V-E2e reprova
        raiz = Path(td) / "proj"
        ruins = ([pag("infomoney", k, extra_ini="Conheça o MBA em Ações do InfoMoney") for k in range(3)]
                 + [pag("infomoney", 9, "Conheça o MBA em Ações do InfoMoney")])
        monta(raiz, ruins, ["infomoney_mba"])
        rc, out = roda(raiz, write=True)
        checa(rc == 3 and "trava_ate_um_terco_por_fonte: FALHOU" in out and not (raiz / TEXTOS_V5).exists(),
              "trava acima de 1/3 reprova a V-E2e: " + out[-300:])
    for nome, kw, esperado in (("ancoras diferentes", {"sha_anc": "0" * 64}, "nao sao as desta limpeza"),
                               ("diagnostico de outra v4", {"parq_sha": "1" * 64}, "outra v4"),
                               ("ancora desconhecida", {"aceitas_": ["xyz"]}, "desconhecidas"),
                               ("v4 sem V-E2d", {"man4_mod": {"ve2d_aprovada": 0}}, "V-E2d aprovada"),
                               ("lista das series alterada", {"series_mod": "sha"}, "diferente do manifesto da v3"),
                               ("chave das series errada", {"series_mod": "chave"}, "Chave de linha"),
                               ("series de outra limpeza", {"series_mod": "revisao"}, "nao e a limpeza 1.0.1")):
        with tempfile.TemporaryDirectory() as td:
            raiz = Path(td) / "proj"
            args = {"aceitas_": sorted(aceitas)}
            args.update(kw)
            monta(raiz, regs2, **args)
            rc, out = roda(raiz)
            checa(rc == 99 and esperado in out, f"{nome}: para ({out[-200:]})")
    with tempfile.TemporaryDirectory() as td:
        raiz = Path(td) / "proj"
        monta(raiz, regs2, sorted(aceitas))
        shutil.rmtree(raiz / DIAG)
        rc, out = roda(raiz)
        checa(rc == 99 and "Diagnostico ausente" in out, "sem diagnostico: para")
    if falhas:
        for f in falhas:
            print("FALHOU:", f)
        print(f"CD07b-LIMPEZA-V5-TESTE: REPROVADO ({len(falhas)} de {checks[0]})")
        return 1
    print(f"CD07b-LIMPEZA-V5-TESTE: APROVADO ({checks[0]} verificacoes; ancoras {sha_ancoras()[:12]}; projeto real nao foi tocado)")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    ap.add_argument("--textos", default=TEXTOS_V4)
    ap.add_argument("--diag", default=DIAG)
    ap.add_argument("--series", default=TEXTOS_V3)
    ap.add_argument("--saida")
    ap.add_argument("--coletor", default=COLETOR_PADRAO)
    ap.add_argument("--progresso")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return _self_test(Path(a.root).resolve(), a.coletor)
    return executar(a)


if __name__ == "__main__":
    sys.exit(main())
