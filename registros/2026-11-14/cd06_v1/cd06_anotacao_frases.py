#!/usr/bin/env python3
"""CD06 - amostragem e kits de rotulagem do padrao-ouro de frases (protocolo 26-A).

Proposta aprovada em 14/11/2026: documentacao/PROPOSTA_CD06_anotacao_frases.md, que implementa a proposta
26-A (PROPOSTA_26A_protocolo_anotacao_frases.md, aprovada em 14/11/2026). Diretrizes de rotulagem:
documentacao/DIRETRIZES_ANOTACAO_26A_v1.md. Segundo anotador (B): colega do projeto (decisao de 14/11/2026).

Revisao 1.0.0: estagio "sortear". Os estagios "avaliar-calibracao", "avaliar" e "consolidar" entram na
revisao 1.1.0, antes de serem usados; as medidas e os criterios ja estao fixados na proposta.

Entrada (somente leitura):
  - cd05_v2: manifesto com revisao_script 2.1.0; sha256 de cd05_frases.parquet e
    cd05_documentos_selecao.parquet conferido contra o manifesto;
  - cd05_v1/cd05_auditoria_chave.csv e cd05_v2/cd05_auditoria_chave.csv: unidades ja rotuladas pelo autor
    nas auditorias V6, V7 e V8 do CD05;
  - cd05_v2_auditoria: confere que a avaliacao da rodada 2 da V8 foi publicada.

Populacao: unidades narrativas de G1/G2 (uso = principal) da cd05_v2, menos as unidades cujo texto (chave do
CD05) ja foi rotulado pelo autor nas auditorias V6-V8. A proposta exclui as 100 unidades da V8; a exclusao
tambem das 80 da V6/V7 e de textos iguais a elas e um refinamento de implementacao (a Q3 repete a pergunta A
da V6/V7), comunicado ao usuario.
Estratos: grupo x novidade (G1-nova, G1-repetida, G2-nova, G2-repetida).
Sorteio (sementes 20261115 + k, registradas no manifesto):
  1. padrao-ouro: 500 (G1 350, G2 150; nova/repetida proporcional a populacao dentro do grupo, pelo maior
     resto), semente +1;
  2. concordancia: 150 dentro dos 500, proporcional aos estratos (maior resto), semente +2;
  3. calibracao: 40 por amostragem simples fora dos 500 e sem texto igual a um deles, semente +3.
  Texto repetido (mesma chave) num conjunto: fica a primeira unidade da permutacao; a unidade seguinte da
  permutacao, no mesmo estrato, entra no lugar (reposicao, contada no resumo).
  Peso de cada unidade do padrao-ouro: N_estrato / n_estrato (a soma dos pesos e o tamanho da populacao).
Kits (sem id, fundo, data, categoria, tipo nem estrato): kit_calibracao_A e kit_calibracao_B (os mesmos 40
itens, em ordens diferentes), kit_padrao_A (500) e kit_concordancia_B (150); ordem embaralhada por kit
(sementes +11 a +14). Contexto: a unidade anterior e a seguinte do mesmo documento.
A chave (cd06_chave.csv) liga kit e item a unidade, estrato e peso. Fica so no projeto WSL ate o fim da
rotulagem. A pagina de rotulagem e gerada por gerar_html_cd06.py a partir de um kit e das diretrizes.

Uso (raiz do projeto, .venv_gilberto ativo):
  python scripts/cd06_anotacao_frases.py                    # previa do sorteio, nada gravado
  python scripts/cd06_anotacao_frases.py --write            # publica data/text_corpus/registry/cd06_v1_amostras
  python scripts/cd06_anotacao_frases.py --self-test        # testes offline (e leitura da cd05_v2 real)
"""
from __future__ import annotations

import argparse
import contextlib
import csv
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
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

VERSAO = "CD06_v1"
REVISAO_SCRIPT = "1.0.0"
CD05_PADRAO = "data/text_corpus/registry/cd05_v2"
CD05_V1_PADRAO = "data/text_corpus/registry/cd05_v1"
CD05_AUDITORIA_PADRAO = "data/text_corpus/registry/cd05_v2_auditoria"
SAIDA_AMOSTRAS = "data/text_corpus/registry/cd06_v1_amostras"
REVISAO_CD05_EXIGIDA = "2.1.0"
ARQUIVOS_CD05 = ("cd05_frases.parquet", "cd05_documentos_selecao.parquet")
MANIFESTO_CD05 = "cd05_manifesto.json"
MANIFESTO_AVALIACAO_CD05 = "cd05_avaliacao_manifesto.json"
CHAVE_AUDITORIA_CD05 = "cd05_auditoria_chave.csv"
MANIFESTO_SAIDA = "cd06_amostras_manifesto.json"
COLS_LIDAS = ["id", "grupo", "uso", "ordem", "texto", "chave", "narrativa", "nova"]

SEMENTE_BASE = 20261115
DESLOC = {"padrao_ouro": 1, "concordancia": 2, "calibracao": 3,
          "calibracao_A": 11, "calibracao_B": 12, "padrao_A": 13, "concordancia_B": 14}
N_PADRAO_GRUPO = {"G1": 350, "G2": 150}
N_CONCORDANCIA = 150
N_CALIBRACAO = 40
ESTRATOS = ("G1-nova", "G1-repetida", "G2-nova", "G2-repetida")
KITS = {"calibracao_A": "calibracao", "calibracao_B": "calibracao",
        "padrao_A": "padrao_ouro", "concordancia_B": "concordancia"}
CAMPOS_KIT = ["item", "verificacao", "texto", "contexto_antes", "contexto_depois",
              "q1", "q2", "q3", "q4", "q5", "observacao"]
CAMPOS_CHAVE = ["kit", "item", "verificacao", "conjunto", "concordancia", "id", "ordem", "grupo", "estrato",
                "N_estrato", "n_estrato", "peso", "chave_texto"]
PERGUNTAS = {
    "q1": ("OK", "CORTADA", "GRUDADAS", "ILEGIVEL", "INCERTO"),
    "q2": ("CORPO", "NOTA_FONTE", "ITEM_LISTA", "DEFINICAO", "AVISO_LEGAL", "OUTRO", "INCERTO"),
    "q3": ("AVALIATIVA", "FACTUAL", "INCERTO"),
    "q4": ("POSITIVA", "NEGATIVA", "NEUTRA", "MISTA", "INCERTO"),
    "q5": ("PROSPECTIVA", "NAO_PROSPECTIVA", "INCERTO"),
}
CHARS_VERIFICACAO = 10
INSTRUCOES = """CD06 v1 - kits de rotulagem do padrao-ouro de frases (protocolo 26-A)

Arquivos desta publicacao:
  kit_calibracao_A.csv    40 frases da calibracao, para o autor (A)
  kit_calibracao_B.csv    as mesmas 40, em outra ordem, para o segundo anotador (B)
  kit_padrao_A.csv        500 frases do padrao-ouro, para o autor (A)
  kit_concordancia_B.csv  150 das 500, para o segundo anotador (B)
  cd06_chave.csv          liga cada item a unidade, ao estrato e ao peso. NAO ABRIR e NAO COPIAR para o
                          espelho antes do fim da rotulagem (cegamento).

Ordem do trabalho (proposta 26-A):
  1. A e B rotulam a calibracao, cada um sozinho, sem conversar antes de terminar.
  2. Reuniao de calibracao sobre as divergencias; as mudancas de regra viram a versao 2 das diretrizes.
  3. So depois: A rotula o kit_padrao_A e B rotula o kit_concordancia_B, com a versao 2 das diretrizes.

A pagina de rotulagem de cada kit e gerada assim (nao altere os kits):
  python scripts/gerar_html_cd06.py <kit.csv> --modelo scripts/modelo_cd06.html \\
      --diretrizes documentacao/DIRETRIZES_ANOTACAO_26A_v1.md --saida <pagina.html>
A pagina mostra a frase e as vizinhas, as cinco perguntas e as diretrizes; nao mostra fundo, data nem tipo de
documento, e nao envia nada pela rede. Ao terminar, ela baixa cd06_<kit>_rotulado.csv.
"""


# ----------------------------------------------------------------- utilitarios

def agora_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def json_bytes(obj: Any) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n").encode("utf-8")


def txt(v: Any) -> str:
    """Valor como str do Python; '' para ausente (independe do dtype do pandas)."""
    if v is None:
        return ""
    try:
        if bool(pd.isna(v)):
            return ""
    except (TypeError, ValueError):
        pass
    return str(v)


def versao_pacote(nome: str) -> str:
    try:
        from importlib.metadata import version
        return version(nome)
    except Exception:
        return "ausente"


def verificacao(texto: str) -> str:
    """Codigo curto do texto exibido, para conferir a planilha rotulada sem expor a unidade."""
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:CHARS_VERIFICACAO]


def csv_bytes(linhas: list[dict], campos: list[str]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=campos, quoting=csv.QUOTE_ALL, lineterminator="\r\n")
    w.writeheader()
    w.writerows(linhas)
    return ("﻿" + buf.getvalue()).encode("utf-8")


# ----------------------------------------------------------------- entradas

def ler_entradas(raiz: Path, cd05: str, cd05_v1: str, cd05_auditoria: str) -> dict:
    pub = raiz / cd05
    man_p = pub / MANIFESTO_CD05
    if not man_p.is_file():
        raise FileNotFoundError(f"manifesto da cd05_v2 nao encontrado: {man_p}")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    if txt(man.get("revisao_script")) != REVISAO_CD05_EXIGIDA:
        raise ValueError(f"a cd05_v2 precisa ter revisao_script {REVISAO_CD05_EXIGIDA} no manifesto "
                         f"(encontrado: {man.get('revisao_script')!r})")
    shas = man.get("outputs_sha256") or {}
    insumos = {str(man_p.relative_to(raiz)): sha256_arquivo(man_p)}
    for nome in ARQUIVOS_CD05:
        p = pub / nome
        if not p.is_file():
            raise FileNotFoundError(f"arquivo da cd05_v2 nao encontrado: {p}")
        s = sha256_arquivo(p)
        if shas.get(nome) != s:
            raise ValueError(f"sha256 de {nome} nao confere com o manifesto da cd05_v2")
        insumos[str(p.relative_to(raiz))] = s
    auditadas: list[tuple[str, str, int, int]] = []
    for pasta in (cd05_v1, cd05):
        p = raiz / pasta / CHAVE_AUDITORIA_CD05
        if not p.is_file():
            raise FileNotFoundError(f"chave de auditoria do CD05 nao encontrada: {p}")
        insumos[str(p.relative_to(raiz))] = sha256_arquivo(p)
        with p.open(encoding="utf-8-sig", newline="") as f:
            for l in csv.DictReader(f):
                if txt(l.get("pergunta")).strip() in ("A", "B") and txt(l.get("ordem_unidade")).strip():
                    auditadas.append((pasta, txt(l.get("amostra")).strip(), int(float(l["id"])),
                                      int(float(l["ordem_unidade"]))))
    if not any(a == "V8" and pasta == cd05 for pasta, a, _, _ in auditadas):
        raise ValueError("a chave de auditoria da cd05_v2 nao tem as unidades da rodada 2 da V8")
    av = raiz / cd05_auditoria / MANIFESTO_AVALIACAO_CD05
    if not av.is_file():
        raise FileNotFoundError(f"avaliacao da V8 da cd05_v2 nao publicada: {av}")
    insumos[str(av.relative_to(raiz))] = sha256_arquivo(av)
    fr = pd.read_parquet(pub / "cd05_frases.parquet", columns=COLS_LIDAS)
    faltam = [c for c in COLS_LIDAS if c not in fr.columns]
    if faltam:
        raise ValueError(f"colunas ausentes em cd05_frases.parquet: {faltam}")
    fr = fr[COLS_LIDAS].copy()
    for c in ("id", "ordem", "chave"):
        fr[c] = fr[c].astype("int64")
    for c in ("narrativa", "nova"):
        fr[c] = fr[c].astype(bool)
    fr["texto"] = fr["texto"].map(txt)
    return {"fr": fr, "auditadas": auditadas, "insumos": insumos}


def montar_populacao(fr: pd.DataFrame, auditadas: list[tuple[str, str, int, int]]) -> tuple[pd.DataFrame, dict]:
    chave_de = dict(zip(zip(fr["id"].tolist(), fr["ordem"].tolist()), fr["chave"].tolist()))
    unid = {(i, o) for _, _, i, o in auditadas}
    faltam = sorted(u for u in unid if u not in chave_de)
    if faltam:
        raise ValueError(f"unidades auditadas no CD05 nao encontradas na cd05_v2 (id, ordem): {faltam[:10]}")
    vistos = {chave_de[u] for u in unid}
    princ = fr[(fr["uso"] == "principal") & fr["narrativa"]]
    excl = princ["chave"].isin(vistos)
    pop = princ[~excl].copy()
    pop["estrato"] = pop["grupo"].astype(str) + "-" + pop["nova"].map({True: "nova", False: "repetida"})
    fora = sorted(set(pop["estrato"]) - set(ESTRATOS))
    if fora:
        raise ValueError(f"estratos inesperados na populacao: {fora}")
    pop = pop.sort_values(["id", "ordem"]).reset_index(drop=True)
    info = {
        "narrativas_g1_g2": int(len(princ)),
        "unidades_auditadas_cd05": len(unid),
        "unidades_auditadas_por_amostra": dict(Counter(f"{Path(p).name}:{a}" for p, a, _, _ in
                                                       {(p, a, i, o) for p, a, i, o in auditadas})),
        "textos_auditados": len(vistos),
        "excluidas_por_texto_ja_rotulado": int(excl.sum()),
        "populacao": int(len(pop)),
        "populacao_por_estrato": {e: int((pop["estrato"] == e).sum()) for e in ESTRATOS},
    }
    return pop, info


# ----------------------------------------------------------------- sorteio

def maior_resto(tamanhos: dict[str, int], total: int) -> dict[str, int]:
    """Alocacao proporcional com arredondamento pelo maior resto (empate: ordem do nome)."""
    soma = sum(tamanhos.values())
    if soma <= 0:
        raise ValueError("alocacao com tamanhos nulos")
    cotas = {k: total * v / soma for k, v in tamanhos.items()}
    base = {k: int(math.floor(c)) for k, c in cotas.items()}
    resto = total - sum(base.values())
    for k in sorted(tamanhos, key=lambda k: (-(cotas[k] - base[k]), k))[:resto]:
        base[k] += 1
    return base


def sortear_sem_repetir(cands: list[tuple], n: int, rnd: random.Random, usadas: set) -> tuple[list[tuple], int]:
    """Percorre uma permutacao de cands (tuplas com a chave do texto na posicao 2) e fica com as n primeiras
    de texto ainda nao usado. Devolve as escolhidas e o numero de reposicoes (textos repetidos pulados)."""
    perm = list(range(len(cands)))
    rnd.shuffle(perm)
    escolhidas: list[tuple] = []
    reposicoes = 0
    for j in perm:
        if len(escolhidas) == n:
            break
        c = cands[j]
        if c[2] in usadas:
            reposicoes += 1
            continue
        usadas.add(c[2])
        escolhidas.append(c)
    if len(escolhidas) < n:
        raise ValueError(f"populacao insuficiente: {len(escolhidas)} textos distintos para {n} unidades")
    return escolhidas, reposicoes


def sortear(pop: pd.DataFrame, base: int = SEMENTE_BASE) -> dict:
    cand = {e: [] for e in ESTRATOS}
    for i, o, k, e in zip(pop["id"].tolist(), pop["ordem"].tolist(), pop["chave"].tolist(), pop["estrato"].tolist()):
        cand[e].append((int(i), int(o), int(k), e))
    n_pop = {e: len(cand[e]) for e in ESTRATOS}
    aloc: dict[str, int] = {}
    for g, total in N_PADRAO_GRUPO.items():
        aloc.update(maior_resto({e: n_pop[e] for e in ESTRATOS if e.startswith(g + "-")}, total))
    rnd = random.Random(base + DESLOC["padrao_ouro"])
    usadas: set = set()
    ouro: dict[str, list[tuple]] = {}
    repos: dict[str, int] = {}
    for e in ESTRATOS:
        ouro[e], repos[e] = sortear_sem_repetir(cand[e], aloc[e], rnd, usadas)
    aloc_c = maior_resto({e: aloc[e] for e in ESTRATOS}, N_CONCORDANCIA)
    rnd_c = random.Random(base + DESLOC["concordancia"])
    conc = set()
    for e in ESTRATOS:
        conc.update((i, o) for i, o, _, _ in rnd_c.sample(sorted(ouro[e]), aloc_c[e]))
    no_ouro = {(i, o) for e in ESTRATOS for i, o, _, _ in ouro[e]}
    pool = [c for e in ESTRATOS for c in cand[e] if (c[0], c[1]) not in no_ouro]
    texto_do_ouro = sum(1 for c in pool if c[2] in usadas)
    pool = sorted((c for c in pool if c[2] not in usadas), key=lambda c: (c[0], c[1]))
    cal, repos_cal = sortear_sem_repetir(pool, N_CALIBRACAO, random.Random(base + DESLOC["calibracao"]), set())
    peso = {e: n_pop[e] / aloc[e] for e in ESTRATOS}
    unidades_ouro = [{"id": i, "ordem": o, "chave": k, "estrato": e, "grupo": e.split("-")[0],
                      "concordancia": (i, o) in conc, "N_estrato": n_pop[e], "n_estrato": aloc[e], "peso": peso[e]}
                     for e in ESTRATOS for i, o, k, _ in ouro[e]]
    unidades_cal = [{"id": i, "ordem": o, "chave": k, "estrato": e, "grupo": e.split("-")[0],
                     "concordancia": "", "N_estrato": "", "n_estrato": "", "peso": ""} for i, o, k, e in cal]
    resumo = {
        "estratos": {e: {"N": n_pop[e], "n_padrao": aloc[e], "peso": round(peso[e], 6),
                         "reposicoes_texto_repetido": repos[e], "n_concordancia": aloc_c[e]} for e in ESTRATOS},
        "padrao_ouro": len(unidades_ouro), "concordancia": len(conc),
        "soma_pesos_padrao": round(sum(u["peso"] for u in unidades_ouro), 6),
        "calibracao": {"n": len(unidades_cal), "por_estrato": dict(Counter(u["estrato"] for u in unidades_cal)),
                       "excluidas_por_texto_igual_ao_padrao": texto_do_ouro, "reposicoes_texto_repetido": repos_cal},
        "sementes": {k: base + v for k, v in DESLOC.items()},
    }
    return {"padrao_ouro": unidades_ouro, "calibracao": unidades_cal, "resumo": resumo}


# ----------------------------------------------------------------- kits e chave

def montar_kits(fr: pd.DataFrame, sorteio: dict, base: int = SEMENTE_BASE) -> tuple[dict[str, list[dict]], list[dict]]:
    conjuntos = {"calibracao": sorteio["calibracao"], "padrao_ouro": sorteio["padrao_ouro"],
                 "concordancia": [u for u in sorteio["padrao_ouro"] if u["concordancia"]]}
    ids = {u["id"] for us in conjuntos.values() for u in us}
    sub = fr[fr["id"].isin(ids)]
    textos = dict(zip(zip(sub["id"].tolist(), sub["ordem"].tolist()), sub["texto"].tolist()))
    kits: dict[str, list[dict]] = {}
    chave: list[dict] = []
    for kit, conj in KITS.items():
        us = list(conjuntos[conj])
        random.Random(base + DESLOC[kit]).shuffle(us)
        linhas = []
        for n, u in enumerate(us, 1):
            i, o = u["id"], u["ordem"]
            t = textos[(i, o)]
            v = verificacao(t)
            linhas.append({"item": n, "verificacao": v, "texto": t, "contexto_antes": textos.get((i, o - 1), ""),
                           "contexto_depois": textos.get((i, o + 1), ""), "q1": "", "q2": "", "q3": "", "q4": "",
                           "q5": "", "observacao": ""})
            chave.append({"kit": kit, "item": n, "verificacao": v, "conjunto": conj,
                          "concordancia": u["concordancia"], "id": i, "ordem": o, "grupo": u["grupo"],
                          "estrato": u["estrato"], "N_estrato": u["N_estrato"], "n_estrato": u["n_estrato"],
                          "peso": u["peso"], "chave_texto": u["chave"]})
        if len({l["verificacao"] for l in linhas}) != len(linhas):
            raise ValueError(f"codigo de verificacao repetido no kit {kit}")
        kits[kit] = linhas
    return kits, chave


# ----------------------------------------------------------------- publicacao

def publicar(raiz: Path, destino_rel: str, arquivos: dict[str, bytes], manifesto: dict, nome_manifesto: str) -> Path:
    destino = (raiz / destino_rel).resolve()
    if not str(destino).startswith(str(raiz.resolve()) + os.sep):
        raise ValueError("Destino fora da raiz do projeto")
    if destino.exists():
        raise FileExistsError(f"Saida existente, sem sobrescrita: {destino}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=".cd06_tmp_", dir=destino.parent))
    try:
        for nome, dados in arquivos.items():
            (tmp / nome).write_bytes(dados)
        manifesto = dict(manifesto)
        manifesto["outputs_sha256"] = {p.name: sha256_arquivo(p) for p in sorted(tmp.iterdir()) if p.is_file()}
        (tmp / nome_manifesto).write_bytes(json_bytes(manifesto))
        os.rename(tmp, destino)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    return destino


def parametros() -> dict:
    return {"estratos": list(ESTRATOS), "n_padrao_por_grupo": N_PADRAO_GRUPO, "n_concordancia": N_CONCORDANCIA,
            "n_calibracao": N_CALIBRACAO, "semente_base": SEMENTE_BASE, "deslocamentos_semente": DESLOC,
            "alocacao_dentro_do_grupo": "proporcional a populacao, maior resto",
            "alocacao_concordancia": "proporcional aos estratos do padrao-ouro, maior resto",
            "peso": "N_estrato / n_estrato",
            "texto_repetido": "mesma chave do CD05 num conjunto: fica a primeira da permutacao; reposicao no estrato",
            "exclusao": "unidades narrativas G1/G2 com texto (chave) ja rotulado nas auditorias V6-V8 do CD05",
            "calibracao": "amostragem simples fora do padrao-ouro e sem texto igual a uma unidade dele",
            "kits": KITS, "campos_kit": CAMPOS_KIT, "campos_chave": CAMPOS_CHAVE, "perguntas": PERGUNTAS,
            "revisao_cd05_exigida": REVISAO_CD05_EXIGIDA}


def processar(raiz: Path, cd05: str, cd05_v1: str, cd05_auditoria: str) -> dict:
    ent = ler_entradas(raiz, cd05, cd05_v1, cd05_auditoria)
    pop, info = montar_populacao(ent["fr"], ent["auditadas"])
    s = sortear(pop)
    kits, chave = montar_kits(ent["fr"], s)
    resumo = {"populacao": info, "sorteio": s["resumo"], "kits": {k: len(v) for k, v in kits.items()}}
    return {"kits": kits, "chave": chave, "resumo": resumo, "insumos": ent["insumos"]}


def imprimir_resumo(r: dict) -> None:
    p, s = r["populacao"], r["sorteio"]
    print(f"narrativas G1/G2 na cd05_v2: {p['narrativas_g1_g2']} | unidades ja rotuladas no CD05: "
          f"{p['unidades_auditadas_cd05']} ({p['unidades_auditadas_por_amostra']})")
    print(f"textos ja rotulados: {p['textos_auditados']} | unidades excluidas por texto ja rotulado: "
          f"{p['excluidas_por_texto_ja_rotulado']} | populacao: {p['populacao']}")
    print("\nestrato        N_pop   n_padrao   peso      reposicoes   n_concordancia")
    for e, x in s["estratos"].items():
        print(f"{e:<13} {x['N']:>6}   {x['n_padrao']:>8}   {x['peso']:<9.3f} {x['reposicoes_texto_repetido']:>10}"
              f"   {x['n_concordancia']:>14}")
    print(f"\npadrao-ouro: {s['padrao_ouro']} | concordancia (dentro do padrao): {s['concordancia']} | soma dos pesos: "
          f"{s['soma_pesos_padrao']}")
    c = s["calibracao"]
    print(f"calibracao: {c['n']} | por estrato: {c['por_estrato']} | excluidas por texto igual ao padrao: "
          f"{c['excluidas_por_texto_igual_ao_padrao']} | reposicoes: {c['reposicoes_texto_repetido']}")
    print("kits:", r["kits"])
    print("sementes:", s["sementes"])


def executar_sortear(a: argparse.Namespace) -> int:
    raiz = a.root.resolve()
    try:
        res = processar(raiz, a.cd05, a.cd05_v1, a.cd05_auditoria)
    except (FileNotFoundError, ValueError) as e:
        print("ERRO:", e)
        return 2
    print(f"=== {VERSAO} (revisao {REVISAO_SCRIPT}) | sortear ===")
    imprimir_resumo(res["resumo"])
    saida = a.output_dir or SAIDA_AMOSTRAS
    if not a.write:
        print("\nPRE-VISUALIZACAO: nada publicado. Use --write para publicar em", saida)
        return 0
    manifesto = {"versao_metodologica": VERSAO, "revisao_script": REVISAO_SCRIPT, "estagio": "sortear",
                 "gerado_utc": agora_utc(), "parametros": parametros(), "resumo": res["resumo"],
                 "inputs_sha256": res["insumos"],
                 "entradas": {"cd05": a.cd05, "cd05_v1": a.cd05_v1, "cd05_auditoria": a.cd05_auditoria},
                 "cegamento": "cd06_chave.csv fica so no projeto WSL ate o fim da rotulagem",
                 "script": {"sha256": sha256_arquivo(Path(__file__).resolve())},
                 "bibliotecas": {"python": platform.python_version(), "pandas": versao_pacote("pandas"),
                                 "pyarrow": versao_pacote("pyarrow")}}
    arquivos = {f"kit_{k}.csv": csv_bytes(v, CAMPOS_KIT) for k, v in res["kits"].items()}
    arquivos["cd06_chave.csv"] = csv_bytes(res["chave"], CAMPOS_CHAVE)
    arquivos["cd06_instrucoes.txt"] = INSTRUCOES.encode("utf-8")
    try:
        destino = publicar(raiz, saida, arquivos, manifesto, MANIFESTO_SAIDA)
    except (FileExistsError, ValueError) as e:
        print("ERRO:", e)
        return 2
    print("\nPUBLICADO EM:", destino)
    return 0


# ----------------------------------------------------------------- self-test

def _escrever_parquet(df: pd.DataFrame, p: Path) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(p, index=False)


def _projeto_sintetico(raiz: Path, revisao: str = REVISAO_CD05_EXIGIDA) -> dict:
    """cd05_v2 sintetica: 4 estratos narrativos, textos repetidos, unidades nao narrativas e de sensibilidade,
    e chaves de auditoria V6-V8 (algumas com texto repetido na populacao)."""
    rnd = random.Random(7)
    linhas: list[dict] = []
    repetidos = [f"O fundo manteve a estrategia de alocacao numero {k} no periodo." for k in range(500)]
    especiais = {"Texto auditado repetido em varias unidades do corpus.": 6}

    def chave_de(t: str) -> int:
        return int(hashlib.blake2b(t.encode("utf-8"), digest_size=7).hexdigest(), 16)

    def doc(i: int, grupo: str, uso: str, n: int, prop_nova: float) -> None:
        for o in range(n):
            if o % 5 == 0:
                t, narr, nova = f"TITULO {i}-{o}", False, False
            else:
                nova = rnd.random() < prop_nova
                narr = True
                t = (f"Unidade nova {i}-{o}: a gestao comentou o resultado do mes." if nova
                     else rnd.choice(repetidos))
            linhas.append({"id": i, "grupo": grupo, "uso": uso, "ordem": o, "texto": t, "chave": chave_de(t),
                           "narrativa": narr, "nova": nova if narr else False})

    for i in range(1, 81):
        doc(i, "G1", "principal", 40, 0.30)
    for i in range(101, 151):
        doc(i, "G2", "principal", 18, 0.55)
    for i in range(201, 211):
        doc(i, "G3", "sensibilidade", 20, 0.5)
    # unidade auditada cujo texto se repete em outras 5 unidades de G1
    alvo = [l for l in linhas if l["uso"] == "principal" and l["narrativa"] and l["nova"]][:6]
    for t, _ in especiais.items():
        for l in alvo:
            l["texto"], l["chave"] = t, chave_de(t)
    fr = pd.DataFrame(linhas)
    reg = raiz / "data/text_corpus/registry"
    pub = reg / "cd05_v2"
    _escrever_parquet(fr, pub / "cd05_frases.parquet")
    _escrever_parquet(pd.DataFrame({"id": sorted(fr["id"].unique()), "grupo": "G1", "uso": "principal"}),
                      pub / "cd05_documentos_selecao.parquet")
    narr = fr[(fr["uso"] == "principal") & fr["narrativa"]].sort_values(["id", "ordem"])
    escolha = narr.sample(n=40, random_state=3)
    aud_v2 = [{"ordem": n + 1, "amostra": "V8", "pergunta": "B", "id": int(r.id), "ordem_unidade": int(r.ordem),
               "id_anterior": "", "grupo": r.grupo, "ligacao": "", "similaridade": ""}
              for n, r in enumerate(escolha.iloc[:15].itertuples())]
    l0 = alvo[0]
    aud_v2.append({"ordem": 16, "amostra": "V8", "pergunta": "B", "id": l0["id"], "ordem_unidade": l0["ordem"],
                   "id_anterior": "", "grupo": "G1", "ligacao": "", "similaridade": ""})
    aud_v1 = []
    for n, r in enumerate(escolha.iloc[15:].itertuples()):
        a = ("V6", "V7", "V8")[n % 3]
        aud_v1.append({"ordem": n + 1, "amostra": a, "pergunta": "A" if a in ("V6", "V7") else "B", "id": int(r.id),
                       "ordem_unidade": int(r.ordem), "id_anterior": "", "grupo": r.grupo, "ligacao": "",
                       "similaridade": ""})
    aud_v1.append({"ordem": 99, "amostra": "V9", "pergunta": "C", "id": 12, "ordem_unidade": "", "id_anterior": 11,
                   "grupo": "G1", "ligacao": "REAPRESENTACAO", "similaridade": "0.9"})
    campos = ["ordem", "amostra", "pergunta", "id", "ordem_unidade", "id_anterior", "grupo", "ligacao", "similaridade"]
    (reg / "cd05_v1").mkdir(parents=True, exist_ok=True)
    (reg / "cd05_v1" / CHAVE_AUDITORIA_CD05).write_bytes(csv_bytes(aud_v1, campos))
    (pub / CHAVE_AUDITORIA_CD05).write_bytes(csv_bytes(aud_v2, campos))
    man = {"revisao_script": revisao, "outputs_sha256": {n: sha256_arquivo(pub / n) for n in ARQUIVOS_CD05}}
    (pub / MANIFESTO_CD05).write_bytes(json_bytes(man))
    (reg / "cd05_v2_auditoria").mkdir(parents=True, exist_ok=True)
    (reg / "cd05_v2_auditoria" / MANIFESTO_AVALIACAO_CD05).write_bytes(json_bytes({"resultado": {}}))
    return {"fr": fr, "auditadas": [(r["id"], r["ordem_unidade"]) for r in aud_v1 + aud_v2 if r["pergunta"] != "C"],
            "texto_especial": next(iter(especiais))}


def _carregar_gerador() -> Any:
    p = Path(__file__).resolve().parent / "gerar_html_cd06.py"
    if not p.is_file():
        raise AssertionError(f"gerar_html_cd06.py nao encontrado ao lado do script: {p}")
    spec = importlib.util.spec_from_file_location("gerar_html_cd06", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _ns(raiz: Path, write: bool) -> argparse.Namespace:
    return argparse.Namespace(root=raiz, cd05=CD05_PADRAO, cd05_v1=CD05_V1_PADRAO, cd05_auditoria=CD05_AUDITORIA_PADRAO,
                              write=write, output_dir=None)


def _self_test(raiz_projeto: Path) -> None:
    # alocacao e sorteio sem texto repetido
    assert maior_resto({"a": 1, "b": 1}, 3) == {"a": 2, "b": 1}
    assert maior_resto({"x": 600, "y": 1400}, 350) == {"x": 105, "y": 245}
    assert maior_resto({"a": 1, "b": 1, "c": 1}, 10) == {"a": 4, "b": 3, "c": 3}
    cands = [(1, 0, 10, "e"), (1, 1, 10, "e"), (1, 2, 11, "e"), (1, 3, 12, "e")]
    esc, rep = sortear_sem_repetir(cands, 3, random.Random(1), set())
    assert len({c[2] for c in esc}) == 3 and rep in (0, 1)
    try:
        sortear_sem_repetir(cands, 4, random.Random(1), set())
        raise AssertionError("aceitou populacao insuficiente")
    except ValueError:
        pass
    assert verificacao("abc") == hashlib.sha256(b"abc").hexdigest()[:CHARS_VERIFICACAO]

    tmp = Path(tempfile.mkdtemp(prefix="cd06_selftest_"))
    try:
        raiz = tmp / "proj"
        sint = _projeto_sintetico(raiz)
        ent = ler_entradas(raiz, CD05_PADRAO, CD05_V1_PADRAO, CD05_AUDITORIA_PADRAO)
        fr = ent["fr"]
        assert len(ent["auditadas"]) == len(sint["auditadas"])          # a linha da V9 (pergunta C) fica de fora
        pop, info = montar_populacao(fr, ent["auditadas"])
        chave_de = dict(zip(zip(fr["id"].tolist(), fr["ordem"].tolist()), fr["chave"].tolist()))
        vistos = {chave_de[u] for u in sint["auditadas"]}
        assert not pop["chave"].isin(vistos).any()
        assert not (pop["texto"] == sint["texto_especial"]).any()
        assert info["excluidas_por_texto_ja_rotulado"] > info["unidades_auditadas_cd05"]   # textos repetidos
        assert set(pop["uso"]) == {"principal"} and pop["narrativa"].all()
        assert set(pop["estrato"]) == set(ESTRATOS)

        s = sortear(pop)
        ouro, cal = s["padrao_ouro"], s["calibracao"]
        n_pop = Counter(pop["estrato"].tolist())
        aloc = {}
        for g, total in N_PADRAO_GRUPO.items():
            aloc.update(maior_resto({e: n_pop[e] for e in ESTRATOS if e.startswith(g)}, total))
        assert len(ouro) == 500 and Counter(u["estrato"] for u in ouro) == Counter(aloc)
        assert sum(1 for u in ouro if u["grupo"] == "G1") == 350 and sum(1 for u in ouro if u["grupo"] == "G2") == 150
        assert len({u["chave"] for u in ouro}) == 500 and len({(u["id"], u["ordem"]) for u in ouro}) == 500
        assert sum(x["reposicoes_texto_repetido"] for x in s["resumo"]["estratos"].values()) > 0
        assert abs(sum(u["peso"] for u in ouro) - len(pop)) < 1e-6
        assert all(abs(u["peso"] - n_pop[u["estrato"]] / aloc[u["estrato"]]) < 1e-12 for u in ouro)
        conc = [u for u in ouro if u["concordancia"]]
        assert len(conc) == 150 and Counter(u["estrato"] for u in conc) == Counter(maior_resto(aloc, 150))
        assert len(cal) == 40 and len({u["chave"] for u in cal}) == 40
        assert not ({(u["id"], u["ordem"]) for u in cal} & {(u["id"], u["ordem"]) for u in ouro})
        assert not ({u["chave"] for u in cal} & {u["chave"] for u in ouro})
        assert not ({u["chave"] for u in ouro + cal} & vistos)
        s2, s3 = sortear(pop), sortear(pop, base=SEMENTE_BASE + 1000)
        assert [(u["id"], u["ordem"], u["concordancia"]) for u in s2["padrao_ouro"]] == \
               [(u["id"], u["ordem"], u["concordancia"]) for u in ouro]
        assert [(u["id"], u["ordem"]) for u in s2["calibracao"]] == [(u["id"], u["ordem"]) for u in cal]
        assert {(u["id"], u["ordem"]) for u in s3["padrao_ouro"]} != {(u["id"], u["ordem"]) for u in ouro}

        kits, chave = montar_kits(fr, s)
        assert {k: len(v) for k, v in kits.items()} == {"calibracao_A": 40, "calibracao_B": 40, "padrao_A": 500,
                                                       "concordancia_B": 150}
        assert all(list(l) == CAMPOS_KIT for v in kits.values() for l in v)
        ka, kb = kits["calibracao_A"], kits["calibracao_B"]
        assert sorted(l["verificacao"] for l in ka) == sorted(l["verificacao"] for l in kb)
        assert [l["verificacao"] for l in ka] != [l["verificacao"] for l in kb]
        assert {l["verificacao"] for l in kits["concordancia_B"]} <= {l["verificacao"] for l in kits["padrao_A"]}
        assert not ({l["verificacao"] for l in ka} & {l["verificacao"] for l in kits["padrao_A"]})
        textos = dict(zip(zip(fr["id"].tolist(), fr["ordem"].tolist()), fr["texto"].tolist()))
        por_kit = {(c["kit"], c["item"]): c for c in chave}
        assert len(por_kit) == len(chave) == 730
        for k, v in kits.items():
            for l in v:
                c = por_kit[(k, l["item"])]
                assert l["texto"] == textos[(c["id"], c["ordem"])] and l["verificacao"] == verificacao(l["texto"])
                assert l["contexto_antes"] == textos.get((c["id"], c["ordem"] - 1), "")
                assert l["contexto_depois"] == textos.get((c["id"], c["ordem"] + 1), "")
                assert c["conjunto"] == KITS[k]
        assert all(c["concordancia"] is True for c in chave if c["kit"] == "concordancia_B")
        assert {c["kit"] for c in chave if c["conjunto"] == "calibracao"} == {"calibracao_A", "calibracao_B"}
        cab = csv_bytes(kits["calibracao_B"], CAMPOS_KIT).decode("utf-8-sig").splitlines()[0]
        assert cab == ",".join(f'"{c}"' for c in CAMPOS_KIT) and "id" not in cab.replace('"', "").split(",")

        # previa: nada gravado e nenhum texto na saida
        saida_pub = raiz / SAIDA_AMOSTRAS
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            assert executar_sortear(_ns(raiz, False)) == 0
        assert not saida_pub.exists() and "PRE-VISUALIZACAO" in buf.getvalue()
        assert not any(u_txt in buf.getvalue() for u_txt in (ka[0]["texto"], kits["padrao_A"][0]["texto"]))
        # publicacao e nao sobrescrita
        with contextlib.redirect_stdout(io.StringIO()):
            assert executar_sortear(_ns(raiz, True)) == 0
            assert executar_sortear(_ns(raiz, True)) == 2
        man = json.loads((saida_pub / MANIFESTO_SAIDA).read_text(encoding="utf-8"))
        assert man["revisao_script"] == REVISAO_SCRIPT and man["resumo"]["kits"]["padrao_A"] == 500
        assert set(man["outputs_sha256"]) == {"kit_calibracao_A.csv", "kit_calibracao_B.csv", "kit_padrao_A.csv",
                                              "kit_concordancia_B.csv", "cd06_chave.csv", "cd06_instrucoes.txt"}
        assert all(sha256_arquivo(saida_pub / n) == h for n, h in man["outputs_sha256"].items())
        with (saida_pub / "kit_calibracao_A.csv").open(encoding="utf-8-sig", newline="") as f:
            pub_a = list(csv.DictReader(f))
        assert [l["verificacao"] for l in pub_a] == [l["verificacao"] for l in ka]
        assert [l["texto"] for l in pub_a] == [l["texto"] for l in ka]

        # travas de entrada
        def falha(prep, erro) -> None:
            r2 = tmp / f"proj_{prep.__name__}"
            _projeto_sintetico(r2)
            prep(r2)
            try:
                ler_entradas(r2, CD05_PADRAO, CD05_V1_PADRAO, CD05_AUDITORIA_PADRAO)
                raise AssertionError(f"entrada invalida aceita: {prep.__name__}")
            except erro:
                pass

        def revisao_errada(r: Path) -> None:
            p = r / CD05_PADRAO / MANIFESTO_CD05
            m = json.loads(p.read_text(encoding="utf-8"))
            m["revisao_script"] = "2.0.0"
            p.write_bytes(json_bytes(m))

        def parquet_alterado(r: Path) -> None:
            p = r / CD05_PADRAO / "cd05_frases.parquet"
            p.write_bytes(p.read_bytes() + b"x")

        def sem_avaliacao_v8(r: Path) -> None:
            (r / CD05_AUDITORIA_PADRAO / MANIFESTO_AVALIACAO_CD05).unlink()

        def sem_chave_v1(r: Path) -> None:
            (r / CD05_V1_PADRAO / CHAVE_AUDITORIA_CD05).unlink()

        def chave_v2_sem_v8(r: Path) -> None:
            p = r / CD05_PADRAO / CHAVE_AUDITORIA_CD05
            p.write_bytes(p.read_bytes().replace(b'"V8"', b'"V6"'))

        falha(revisao_errada, ValueError)
        falha(parquet_alterado, ValueError)
        falha(sem_avaliacao_v8, FileNotFoundError)
        falha(sem_chave_v1, FileNotFoundError)
        falha(chave_v2_sem_v8, ValueError)
        try:
            montar_populacao(fr, ent["auditadas"] + [("x", "V8", 99999, 0)])
            raise AssertionError("aceitou unidade auditada inexistente")
        except ValueError:
            pass

        # pagina de rotulagem
        g = _carregar_gerador()
        modelo = Path(__file__).resolve().parent / "modelo_cd06.html"
        assert modelo.is_file(), f"modelo_cd06.html nao encontrado ao lado do script: {modelo}"
        assert g.CAMPOS_KIT == CAMPOS_KIT
        assert g.rotulos_do_modelo(modelo) == {k: list(v) for k, v in PERGUNTAS.items()}
        dire = tmp / "DIRETRIZES_ANOTACAO_26A_v1.md"
        dire.write_text("# Diretrizes de anotacao - versão 1 (teste)\n\n| a | b |\n|---|---|\n| **x** | y |\n\n"
                        "- item [wiebe2005annotating]\n  1. sub\n\n> nota *inventada*\n", encoding="utf-8")
        pag = tmp / "pagina_B.html"
        info_p = g.gerar(saida_pub / "kit_calibracao_B.csv", modelo, dire, pag)
        assert info_p["kit"] == "calibracao_B" and info_p["itens"] == 40
        assert info_p["arquivo"] == "cd06_calibracao_B_rotulado.csv" and info_p["diretrizes"].startswith("v1:")
        h = pag.read_text(encoding="utf-8")
        dados = g.extrair_dados(h)
        assert len(dados) == 40 and all(set(d) == set(g.CAMPOS_PAGINA) for d in dados)
        assert [d["verificacao"] for d in dados] == [l["verificacao"] for l in kb]
        assert "cd06_calibracao_B_rotulado.csv" in h and "Wiebe et al., 2005" in h and "<table>" in h
        assert "__" not in re.sub(r"<script.*?</script>", "", h, flags=re.S).replace("__proto__", "")
        try:
            g.gerar(saida_pub / "kit_calibracao_B.csv", modelo, dire, pag)
            raise AssertionError("pagina sobrescrita")
        except FileExistsError:
            pass
        ruim = tmp / "kit_calibracao_B.csv"
        rows = list(csv.DictReader((saida_pub / "kit_calibracao_B.csv").open(encoding="utf-8-sig", newline="")))
        ruim.write_bytes(csv_bytes([dict(r, id="7") for r in rows], CAMPOS_KIT + ["id"]))
        try:
            g.gerar(ruim, modelo, dire, tmp / "pagina_ruim.html")
            raise AssertionError("kit com coluna de identificacao aceito")
        except ValueError:
            pass
        for nome_ruim in ("kit_outro_B.csv", "chave.csv"):
            p_ruim = tmp / nome_ruim
            shutil.copy(saida_pub / "kit_calibracao_B.csv", p_ruim)
            try:
                g.gerar(p_ruim, modelo, dire, tmp / f"pagina_{nome_ruim}.html")
                raise AssertionError(f"nome de kit invalido aceito: {nome_ruim}")
            except ValueError:
                pass
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    real = ""
    if (raiz_projeto / CD05_PADRAO / MANIFESTO_CD05).is_file():
        res = processar(raiz_projeto, CD05_PADRAO, CD05_V1_PADRAO, CD05_AUDITORIA_PADRAO)
        r = res["resumo"]
        assert r["kits"] == {"calibracao_A": 40, "calibracao_B": 40, "padrao_A": 500, "concordancia_B": 150}
        real = (f"; leu a cd05_v2 real: populacao {r['populacao']['populacao']}, "
                f"{r['populacao']['excluidas_por_texto_ja_rotulado']} excluidas por texto ja rotulado, nada gravado")
    print(f"CD06-TESTE: APROVADO ({VERSAO}, revisao {REVISAO_SCRIPT}; alocacao, sorteio sem texto repetido, pesos, "
          f"concordancia dentro do padrao, calibracao fora, exclusao do ja rotulado, kits cegos, contexto, travas de "
          f"entrada, previa sem texto, publicacao sem sobrescrita, pagina de rotulagem{real})")


# ----------------------------------------------------------------- CLI

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--estagio", choices=["sortear"], default="sortear",
                    help="revisao 1.0.0: so sortear (avaliar-calibracao, avaliar e consolidar vem na 1.1.0)")
    ap.add_argument("--cd05", default=CD05_PADRAO, help="publicacao cd05_v2")
    ap.add_argument("--cd05-v1", default=CD05_V1_PADRAO, help="publicacao cd05_v1 (chave da auditoria V6-V9)")
    ap.add_argument("--cd05-auditoria", default=CD05_AUDITORIA_PADRAO, help="avaliacao da V8 da cd05_v2")
    ap.add_argument("--write", action="store_true", help="publica em pasta nova (nunca sobrescreve)")
    ap.add_argument("--output-dir", default=None, help=f"padrao {SAIDA_AMOSTRAS}")
    ap.add_argument("--self-test", action="store_true", help="testes offline em pasta temporaria")
    a = ap.parse_args()
    if a.self_test:
        _self_test(a.root.resolve())
        return 0
    return executar_sortear(a)


if __name__ == "__main__":
    sys.exit(main())
