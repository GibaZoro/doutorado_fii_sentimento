#!/usr/bin/env python3
"""CD04 v1 - extrator de texto dos originais FNET (etapa 24b do corpus textual).

Proposta aprovada: documentacao/PROPOSTA_CD04_extrator_texto_v1_1.md (12/11/2026).

Entrada (somente leitura): publicacao do CD03 (data/text_corpus/registry/cd03_v1) e
originais da camada bruta (data/text_corpus/raw/fnet/documentos). A extracao e
deterministica; os originais continuam sendo a fonte de verdade.

E1  Texto nativo do PDF com pdfium (pypdfium2), por pagina.
E2  Qualidade por pagina por regras transparentes: VAZIA (sem texto, com imagem),
    EM_BRANCO (sem texto e sem imagem; refinamento da implementacao), CODIFICACAO_SUSPEITA,
    TABELA, IDIOMA_EN, OK. Classe do documento: OK, PARCIAL, PRECISA_OCR, VAZIO,
    ESTRUTURADO (XML), ERRO, SEM_ORIGINAL. Paginas EM_BRANCO nao contam para a classe.
E3  Sem OCR nesta versao: as paginas VAZIA/CODIFICACAO_SUSPEITA vao para a lista de
    OCR; nunca viram texto vazio "neutro".
E4  Entrada do CD02 (local_parquet) sem artifact_path; available_at = published_at =
    dataEntrega do FNET (UTC) com evidencia por linha; vinculo com o FII em tabela
    propria (cd04_documento_fii.parquet).
V1  Concordancia pdfium x pypdf por pagina (F1 de palavras).
V2  Planilha de auditoria manual (60 paginas, com imagem de cada pagina).
V4  Estagio "avaliar": proporcao de paginas COMPLETO (intervalo de Wilson 95%) e
    precisao/revocacao das marcas de qualidade contra os rotulos manuais.

Revisao 1.0.1 (so o estagio "avaliar"; extracao inalterada): aceita a planilha salva
pelo Excel em portugues (separador ';', UTF-8 ou Windows-1252) e confere a planilha
rotulada contra a publicada (ordem, id, pagina, amostra, qualidade_auto); do arquivo
rotulado so sao usados "rotulo" e "observacao".

Uso (na raiz do projeto, .venv_gilberto ativo):
  python scripts/cd04_extrair_texto_fnet.py --self-test
  python scripts/cd04_extrair_texto_fnet.py --limite 300            # previa rapida
  python -u scripts/cd04_extrair_texto_fnet.py --write              # publica cd04_v1
  python scripts/cd04_extrair_texto_fnet.py --estagio avaliar --auditoria <csv rotulado> [--write]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import logging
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

import pandas as pd

VERSAO = "CD04_v1"
REVISAO_SCRIPT = "1.0.1"
CD03_PADRAO = "data/text_corpus/registry/cd03_v1"
SAIDA_PADRAO = "data/text_corpus/registry/cd04_v1"
SAIDA_AVALIACAO = "data/text_corpus/registry/cd04_v1_auditoria"
CD02_SCRIPT = "scripts/24_coletar_corpus_textual_fii_candidato_v1_1.py"
URL_DOWNLOAD = "https://fnet.bmfbovespa.com.br/fnet/publico/downloadDocumento?id={id}"
METODO = "cd04_v1_pdfium_nativo"
SEMENTE = 20261112
SEPARADOR_PAGINA = "\n\f\n"
LIMIARES = {
    "min_chars_pagina": 20,          # abaixo: VAZIA
    "estranhos_max": 0.05,           # acima: CODIFICACAO_SUSPEITA
    "letras_max_codificacao": 0.30,  # letras < 30% e digitos < 30%: CODIFICACAO_SUSPEITA
    "digitos_max_codificacao": 0.30,
    "digitos_min_tabela": 0.30,      # digitos >= 30% e funcionais PT < 10%: TABELA
    "func_pt_max_tabela": 0.10,
    "func_en_min": 0.08,             # funcionais EN > PT e >= 8%: IDIOMA_EN
    "frac_ruins_precisa_ocr": 0.50,  # paginas VAZIA+CODIFICACAO >= 50%: PRECISA_OCR
    "f1_baixa_concordancia": 0.90,   # V1
}
N_AUDIT_SORTEIO, N_AUDIT_BAIXA, MIN_POR_CATEGORIA = 30, 30, 2
ESCALA_IMAGEM = 1.5                  # 108 dpi nas imagens da auditoria
FUNC_PT = set("""de a o que e do da em um para com nao uma os no se na por mais as dos como mas ao
das ou seu sua pelo pela foi ser sao fundo cotas cotistas valor mes""".split())
FUNC_EN = set("the of and to in is for on with as by are be this that from at or an fund units".split())
RE_TOKEN_ASCII = re.compile(r"[a-z]+")
RE_PALAVRA = re.compile(r"\w+", re.UNICODE)
QUALIDADES_RUINS = ("VAZIA", "CODIFICACAO_SUSPEITA")
QUALIDADES_TEXTO = ("OK", "TABELA")
ROTULOS = ("COMPLETO", "FALTA_TEXTO", "ORDEM_TROCADA", "LIXO", "PAGINA_SEM_TEXTO_EXTRAIDO", "PAGINA_SEM_TEXTO")
ROTULOS_PRECISA_OCR = ("LIXO", "PAGINA_SEM_TEXTO_EXTRAIDO")
COLUNAS_CD02 = ["title", "text", "published_at", "updated_at", "available_at", "url", "author",
                "language", "artifact_path", "extraction_method", "availability_evidence", "fnet_id"]
LIMITES = [
    "Sem OCR nesta versao: paginas sem texto ou com codificacao quebrada ficam na lista de OCR.",
    "Pagina sem texto e sem objeto de imagem = EM_BRANCO: nao vai para OCR e nao conta na classe do documento.",
    "Ordem de leitura do pdfium em layouts de apresentacao e notas de rodape nao e corrigida aqui.",
    "V1 (F1 de palavras) nao detecta ordem trocada; a ordem e avaliada na auditoria manual V2.",
    "Limiares de qualidade sao provisorios (calibrados na amostra de 12/11) e validados em V4.",
    "A selecao de categorias para sentimento nao e feita no CD04.",
]

INSTRUCOES_AUDITORIA = """AUDITORIA V2 DO CD04 - como rotular

Para cada linha de cd04_auditoria_v2.csv, abra a imagem indicada na coluna "imagem"
(pasta auditoria_v2/) e compare com a coluna "texto_extraido". Escreva UM rotulo na
coluna "rotulo" (exatamente como abaixo) e, se quiser, um comentario em "observacao".
Considere apenas o texto do corpo da pagina: logotipos, marcas d'agua, carimbos e
texto dentro de imagens decorativas nao contam.

COMPLETO                   todo o texto do corpo aparece, em ordem legivel
FALTA_TEXTO                parte do texto do corpo nao aparece
ORDEM_TROCADA              o texto aparece, mas em ordem que atrapalha a leitura
LIXO                       o texto extraido e ilegivel (simbolos, letras trocadas)
PAGINA_SEM_TEXTO_EXTRAIDO  a pagina tem texto de corpo visivel (ex.: escaneada), mas quase nada foi extraido
PAGINA_SEM_TEXTO           a pagina nao tem texto de corpo (so imagem, grafico sem texto ou em branco)

Nao altere as outras colunas. Ao terminar, salve como CSV UTF-8 e rode:
  python scripts/cd04_extrair_texto_fnet.py --estagio avaliar --auditoria <caminho do csv> [--write]
"""

logging.getLogger("pypdf").setLevel(logging.ERROR)


# ----------------------------------------------------------------- utilitarios

def agora_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def sha256_texto(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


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


def sem_acento(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


# ----------------------------------------------------------------- E2: metricas e qualidade

def metricas(texto: str) -> dict:
    nb = [c for c in texto if not c.isspace()]
    n = len(nb)
    estranhos = sum(1 for c in nb if c == "�" or "" <= c <= "")
    letras = sum(1 for c in nb if c.isalpha())
    digitos = sum(1 for c in nb if c.isdigit())
    tokens = RE_TOKEN_ASCII.findall(sem_acento(texto.lower()))
    nt = len(tokens)
    return {
        "n_chars": len(texto.strip()),
        "prop_letras": round(letras / n, 4) if n else 0.0,
        "prop_digitos": round(digitos / n, 4) if n else 0.0,
        "prop_estranhos": round(estranhos / n, 4) if n else 0.0,
        "prop_func_pt": round(sum(1 for t in tokens if t in FUNC_PT) / nt, 4) if nt else 0.0,
        "prop_func_en": round(sum(1 for t in tokens if t in FUNC_EN) / nt, 4) if nt else 0.0,
    }


def qualidade_pagina(m: dict, L: dict = LIMIARES) -> str:
    if m["n_chars"] < L["min_chars_pagina"]:
        return "VAZIA" if m.get("n_imagens", 1) > 0 else "EM_BRANCO"
    if m["prop_estranhos"] > L["estranhos_max"] or (
            m["prop_letras"] < L["letras_max_codificacao"] and m["prop_digitos"] < L["digitos_max_codificacao"]):
        return "CODIFICACAO_SUSPEITA"
    if m["prop_digitos"] >= L["digitos_min_tabela"] and m["prop_func_pt"] < L["func_pt_max_tabela"]:
        return "TABELA"
    if m["prop_func_en"] > m["prop_func_pt"] and m["prop_func_en"] >= L["func_en_min"]:
        return "IDIOMA_EN"
    return "OK"


def classe_documento(qualidades: list[str], L: dict = LIMIARES) -> tuple[str, str]:
    """(classe_extracao, idioma). Paginas EM_BRANCO (sem texto e sem imagem) nao contam."""
    if not qualidades:
        return "ERRO", ""
    qualidades = [q for q in qualidades if q != "EM_BRANCO"]
    n = len(qualidades)
    if n == 0:
        return "VAZIO", ""
    ruins = sum(1 for q in qualidades if q in QUALIDADES_RUINS)
    bons = [q for q in qualidades if q not in QUALIDADES_RUINS]
    idioma = "en" if bons and sum(1 for q in bons if q == "IDIOMA_EN") / len(bons) > 0.5 else "pt"
    if ruins / n >= L["frac_ruins_precisa_ocr"]:
        return "PRECISA_OCR", idioma
    return ("PARCIAL" if ruins else "OK"), idioma


# ----------------------------------------------------------------- E1 e V1: extratores

def normalizar(t: str) -> str:
    return t.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")


def paginas_pdfium(caminho: Path) -> list[tuple[str, int]]:
    """(texto, numero de objetos de imagem) por pagina."""
    import pypdfium2 as pdfium
    import pypdfium2.raw as pdfium_c
    pdf = pdfium.PdfDocument(str(caminho))
    try:
        out = []
        for i in range(len(pdf)):
            pagina = pdf[i]
            tp = pagina.get_textpage()
            texto = normalizar(tp.get_text_range())
            tp.close()
            n_img = sum(1 for _ in pagina.get_objects(filter=[pdfium_c.FPDF_PAGEOBJ_IMAGE], max_depth=2))
            pagina.close()
            out.append((texto, n_img))
        return out
    finally:
        pdf.close()


def paginas_pypdf(caminho: Path) -> list[str]:
    import pypdf
    leitor = pypdf.PdfReader(str(caminho))
    return [normalizar(p.extract_text() or "") for p in leitor.pages]


def f1_palavras(a: str, b: str) -> float:
    """F1 entre os multiconjuntos de palavras (V1). Indiferente a ordem, por construcao."""
    ta, tb = Counter(RE_PALAVRA.findall(a.lower())), Counter(RE_PALAVRA.findall(b.lower()))
    na, nb = sum(ta.values()), sum(tb.values())
    if na == 0 and nb == 0:
        return 1.0
    if na == 0 or nb == 0:
        return 0.0
    inter = sum((ta & tb).values())
    p, r = inter / nb, inter / na
    return round(2 * p * r / (p + r), 4) if (p + r) else 0.0


def renderizar_png(caminho: Path, pagina: int, escala: float = ESCALA_IMAGEM) -> bytes:
    import io
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument(str(caminho))
    try:
        img = pdf[pagina - 1].render(scale=escala).to_pil()
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
    finally:
        pdf.close()


# ----------------------------------------------------------------- leitura do CD03

def ler_cd03(raiz: Path, cd03_dir: str) -> tuple[list[dict], dict[str, list[str]], dict]:
    base = raiz / cd03_dir
    arquivos = ["cd03_inventario_fnet.parquet", "cd03_downloads.parquet", "cd03_cnpjs_fii.parquet",
                "cd03_manifesto.json"]
    faltam = [a for a in arquivos if not (base / a).is_file()]
    if faltam:
        raise FileNotFoundError(f"Publicacao do CD03 incompleta em {cd03_dir}: faltam {faltam}")
    insumos = {f"{cd03_dir}/{a}": sha256_arquivo(base / a) for a in arquivos}
    inv = pd.read_parquet(base / "cd03_inventario_fnet.parquet")
    dl = pd.read_parquet(base / "cd03_downloads.parquet")
    pares = pd.read_parquet(base / "cd03_cnpjs_fii.parquet")
    if "situacao_atribuicao" in pares.columns:
        pares = pares.loc[pares["situacao_atribuicao"].astype(str).eq("ATRIBUIDO")]
    fiis_por_cnpj: dict[str, list[str]] = defaultdict(list)
    for f, c in zip(pares["FII"].tolist(), pares["cnpj"].tolist()):
        if txt(c) and txt(f) not in fiis_por_cnpj[txt(c)]:
            fiis_por_cnpj[txt(c)].append(txt(f))
    ok = {int(i): (txt(a), txt(s)) for i, st, a, s in zip(dl["id"].tolist(), dl["status_download"].tolist(),
                                                          dl["arquivo"].tolist(), dl["sha256"].tolist())
          if txt(st) == "OK"}
    cols = [c for c in ["id", "categoriaDocumento", "tipoDocumento", "especieDocumento", "status", "versao",
                        "available_at", "data_entrega_local", "dataReferencia", "fiis", "cnpjs_consultados",
                        "categoria_com_download"] if c in inv.columns]
    docs = []
    for rec in inv[cols].to_dict("records"):
        if not bool(rec.get("categoria_com_download")):
            continue
        i = int(rec["id"])
        ts = rec.get("available_at")
        disp = None if txt(ts) in ("", "NaT") else pd.Timestamp(ts).tz_convert("UTC").isoformat()
        arquivo, sha = ok.get(i, ("", ""))
        docs.append({
            "id": i, "categoria": txt(rec.get("categoriaDocumento")), "tipo": txt(rec.get("tipoDocumento")),
            "especie": txt(rec.get("especieDocumento")), "status": txt(rec.get("status")),
            "versao": txt(rec.get("versao")), "available_at": disp,
            "data_entrega_local": txt(rec.get("data_entrega_local")),
            "data_referencia": txt(rec.get("dataReferencia")), "fiis": txt(rec.get("fiis")),
            "cnpjs": txt(rec.get("cnpjs_consultados")), "arquivo_original": arquivo, "sha256_original": sha,
        })
    docs.sort(key=lambda d: d["id"])
    return docs, dict(fiis_por_cnpj), insumos


# ----------------------------------------------------------------- extracao

def extrair_documento(raiz: Path, d: dict, com_v1: bool) -> tuple[dict, list[dict]]:
    t0 = time.time()
    r = dict(d)
    r.update({"formato": "", "bytes": None, "n_paginas": 0, "classe_extracao": "", "idioma": "", "motivo": "",
              "metodo": "", "f1_v1_mediana": None, "v1_status": "", "texto": "", "n_chars_texto": 0,
              "sha256_texto": "", "segundos": None})
    for q in ("OK", "TABELA", "IDIOMA_EN", "VAZIA", "EM_BRANCO", "CODIFICACAO_SUSPEITA"):
        r["n_paginas_" + q.lower()] = 0
    paginas: list[dict] = []
    if not d["arquivo_original"]:
        r.update(classe_extracao="SEM_ORIGINAL", motivo="download nao OK no cd03")
        return r, paginas
    caminho = raiz / d["arquivo_original"]
    if not caminho.is_file():
        r.update(classe_extracao="ERRO", motivo="ORIGINAL_AUSENTE")
        return r, paginas
    r["formato"] = caminho.suffix.lower().lstrip(".")
    r["bytes"] = caminho.stat().st_size
    if sha256_arquivo(caminho) != d["sha256_original"]:
        r.update(classe_extracao="ERRO", motivo="SHA256_DIVERGENTE")
        return r, paginas
    if r["formato"] == "xml":
        r.update(classe_extracao="ESTRUTURADO", motivo="XML estruturado (sem prosa)")
        return r, paginas
    if r["formato"] != "pdf":
        r.update(classe_extracao="ERRO", motivo=f"FORMATO_NAO_SUPORTADO:{r['formato']}")
        return r, paginas
    try:
        extraidas = paginas_pdfium(caminho)
        textos = [t for t, _ in extraidas]
        imagens = [n for _, n in extraidas]
    except Exception as e:
        r.update(classe_extracao="ERRO", motivo=f"PDFIUM:{type(e).__name__}:{str(e)[:100]}")
        return r, paginas
    f1s: list[Optional[float]] = [None] * len(textos)
    if com_v1:
        try:
            alt = paginas_pypdf(caminho)
            if len(alt) == len(textos):
                f1s = [f1_palavras(a, b) for a, b in zip(textos, alt)]
                r["v1_status"] = "OK"
            else:
                r["v1_status"] = f"N_PAGINAS_DIFERENTE:{len(alt)}"
        except Exception as e:
            r["v1_status"] = f"ERRO_PYPDF:{type(e).__name__}"
    else:
        r["v1_status"] = "NAO_EXECUTADO"
    qualidades = []
    for k, (t, n_img, f1) in enumerate(zip(textos, imagens, f1s), 1):
        m = metricas(t)
        m["n_imagens"] = n_img
        q = qualidade_pagina(m)
        qualidades.append(q)
        r["n_paginas_" + q.lower()] += 1
        paginas.append({"id": d["id"], "pagina": k, "qualidade": q, **m, "f1_pypdf": f1, "texto": t})
    classe, idioma = classe_documento(qualidades)
    texto_doc = SEPARADOR_PAGINA.join(p["texto"].strip() for p in paginas if p["qualidade"] in QUALIDADES_TEXTO)
    validos = sorted(f for f in f1s if f is not None)
    r.update({
        "n_paginas": len(textos), "classe_extracao": classe if textos else "ERRO",
        "motivo": "" if textos else "PDF_SEM_PAGINAS", "idioma": idioma,
        "metodo": METODO + ("_parcial" if classe == "PARCIAL" else ""),
        "f1_v1_mediana": validos[len(validos) // 2] if validos else None,
        "texto": texto_doc, "n_chars_texto": len(texto_doc), "sha256_texto": sha256_texto(texto_doc),
        "segundos": round(time.time() - t0, 3),
    })
    return r, paginas


def motivo_fora_cd02(r: dict) -> str:
    if r["classe_extracao"] not in ("OK", "PARCIAL"):
        return r["classe_extracao"]
    if r["idioma"] != "pt":
        return "IDIOMA_" + (r["idioma"] or "?").upper()
    if not r["texto"].strip():
        return "SEM_TEXTO_UTIL"
    if not r["available_at"]:
        return "SEM_AVAILABLE_AT"
    return ""


def entrada_cd02(docs: list[dict]) -> pd.DataFrame:
    linhas = []
    for r in docs:
        if r["motivo_fora_cd02"]:
            continue
        titulo = r["categoria"] + (f" | {r['tipo']}" if r["tipo"] else "")
        linhas.append({
            "title": titulo, "text": r["texto"], "published_at": r["available_at"], "updated_at": "",
            "available_at": r["available_at"], "url": URL_DOWNLOAD.format(id=r["id"]), "author": "",
            "language": "pt", "artifact_path": "", "extraction_method": r["metodo"],
            "availability_evidence": (f"FNET dataEntrega (inventario cd03_v1; id {r['id']}; versao {r['versao']}; "
                                      f"status {r['status']})"),
            "fnet_id": int(r["id"]),
        })
    return pd.DataFrame(linhas, columns=COLUNAS_CD02)


def documento_fii(docs: list[dict], fiis_por_cnpj: dict[str, list[str]]) -> pd.DataFrame:
    linhas = []
    for r in docs:
        vistos = set()
        for c in [x for x in r["cnpjs"].split(";") if x]:
            for f in fiis_por_cnpj.get(c, []):
                if (f, c) not in vistos:
                    vistos.add((f, c))
                    linhas.append({"id": r["id"], "url": URL_DOWNLOAD.format(id=r["id"]), "FII": f, "cnpj": c,
                                   "status": r["status"], "versao": r["versao"], "available_at": r["available_at"],
                                   "entrada_cd02": not r["motivo_fora_cd02"]})
    return pd.DataFrame(linhas, columns=["id", "url", "FII", "cnpj", "status", "versao", "available_at",
                                         "entrada_cd02"])


# ----------------------------------------------------------------- V2: amostra de auditoria

def alocar(tamanhos: dict[str, int], total: int, minimo: int) -> dict[str, int]:
    """Minimo por estrato + restante proporcional (maiores restos); nunca acima do tamanho do estrato."""
    cats = sorted(c for c, n in tamanhos.items() if n > 0)
    aloc = {c: min(minimo, tamanhos[c]) for c in cats}
    resto = max(0, min(total, sum(tamanhos.values())) - sum(aloc.values()))
    while resto > 0:
        livres = {c: tamanhos[c] - aloc[c] for c in cats if tamanhos[c] > aloc[c]}
        if not livres:
            break
        soma = sum(tamanhos[c] for c in livres)
        quotas = {c: resto * tamanhos[c] / soma for c in livres}
        inteiros = {c: min(int(quotas[c]), livres[c]) for c in livres}
        dist = sum(inteiros.values())
        if dist == 0:
            for c in sorted(livres, key=lambda c: (-(quotas[c] - int(quotas[c])), c))[:resto]:
                inteiros[c] = 1
            dist = sum(inteiros.values())
        for c, k in inteiros.items():
            aloc[c] += k
        resto -= dist
    return aloc


def amostra_auditoria(docs: list[dict], paginas: list[dict], n_sorteio: int = N_AUDIT_SORTEIO,
                      n_baixa: int = N_AUDIT_BAIXA) -> list[dict]:
    rnd = random.Random(SEMENTE)
    por_doc = {r["id"]: r for r in docs}
    elegiveis = sorted((p for p in paginas if por_doc[p["id"]]["formato"] == "pdf"),
                       key=lambda p: (p["id"], p["pagina"]))
    por_cat: dict[str, list[dict]] = defaultdict(list)
    for p in elegiveis:
        por_cat[por_doc[p["id"]]["categoria"]].append(p)
    aloc = alocar({c: len(g) for c, g in por_cat.items()}, n_sorteio, MIN_POR_CATEGORIA)
    escolhidas: list[tuple[str, dict]] = []
    chaves = set()
    for c in sorted(aloc):
        for p in rnd.sample(por_cat[c], aloc[c]):
            escolhidas.append(("SORTEIO", p))
            chaves.add((p["id"], p["pagina"]))
    resto = [p for p in elegiveis if (p["id"], p["pagina"]) not in chaves and p["f1_pypdf"] is not None]
    desempate = {(p["id"], p["pagina"]): rnd.random() for p in resto}
    resto.sort(key=lambda p: (p["f1_pypdf"], desempate[(p["id"], p["pagina"])]))
    for p in resto[:n_baixa]:
        escolhidas.append(("BAIXA_CONCORDANCIA", p))
    saida = []
    for ordem, (amostra, p) in enumerate(escolhidas, 1):
        r = por_doc[p["id"]]
        saida.append({
            "ordem": ordem, "amostra": amostra, "id": p["id"], "pagina": p["pagina"], "categoria": r["categoria"],
            "tipo": r["tipo"], "fiis": r["fiis"], "ano": (r["available_at"] or "")[:4],
            "qualidade_auto": p["qualidade"], "f1_pypdf": p["f1_pypdf"], "n_chars": p["n_chars"],
            "imagem": f"auditoria_v2/{p['id']}_p{p['pagina']:04d}.png", "arquivo_original": r["arquivo_original"],
            "texto_extraido": p["texto"], "rotulo": "", "observacao": "",
        })
    return saida


def csv_auditoria(linhas: list[dict]) -> bytes:
    import io
    campos = ["ordem", "amostra", "id", "pagina", "categoria", "tipo", "fiis", "ano", "qualidade_auto",
              "f1_pypdf", "n_chars", "imagem", "arquivo_original", "texto_extraido", "rotulo", "observacao"]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=campos, quoting=csv.QUOTE_ALL)
    w.writeheader()
    w.writerows(linhas)
    return ("﻿" + buf.getvalue()).encode("utf-8")


# ----------------------------------------------------------------- V4: avaliacao

def wilson(k: int, n: int, z: float = 1.959964) -> tuple[Optional[float], Optional[float]]:
    if n == 0:
        return None, None
    p = k / n
    den = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / den
    meia = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return round(centro - meia, 4), round(centro + meia, 4)


def ler_csv_rotulado(caminho: Path) -> list[dict]:
    """CSV de auditoria rotulado: separador ',', ';' ou tabulacao; UTF-8 (com/sem BOM) ou Windows-1252."""
    import io
    dados = caminho.read_bytes()
    try:
        texto = dados.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = dados.decode("cp1252")
    primeira = texto.splitlines()[0] if texto else ""
    sep = max([",", ";", "\t"], key=lambda c: primeira.count(c))
    linhas = list(csv.DictReader(io.StringIO(texto, newline=""), delimiter=sep))
    return [{(k or "").strip(): (v or "") for k, v in l.items()} for l in linhas]


def conferir_rotulada(rotulada: list[dict], publicada: list[dict]) -> list[dict]:
    """Junta os rotulos a planilha publicada por 'ordem', conferindo as colunas de identificacao."""
    chave = ("id", "pagina", "amostra", "qualidade_auto")
    por_ordem = {l.get("ordem", "").strip(): l for l in rotulada}
    if set(por_ordem) != {l["ordem"] for l in publicada}:
        raise ValueError("a planilha rotulada nao tem as mesmas linhas (coluna 'ordem') da publicada")
    divergentes = [l["ordem"] for l in publicada
                   if any(por_ordem[l["ordem"]].get(c, "").strip() != l[c].strip() for c in chave)]
    if divergentes:
        raise ValueError(f"colunas de identificacao alteradas nas linhas (ordem): {divergentes[:20]}")
    return [dict(l, rotulo=por_ordem[l["ordem"]].get("rotulo", ""),
                 observacao=por_ordem[l["ordem"]].get("observacao", "")) for l in publicada]


def avaliar_auditoria(linhas: list[dict]) -> dict:
    faltam = [l["ordem"] for l in linhas if l.get("rotulo", "").strip().upper() not in ROTULOS]
    if faltam:
        raise ValueError(f"rotulos ausentes ou invalidos nas linhas (ordem): {faltam[:20]}; validos: {list(ROTULOS)}")
    rot = [l["rotulo"].strip().upper() for l in linhas]
    sorteio = [r for l, r in zip(linhas, rot) if l["amostra"] == "SORTEIO"]
    k = sum(1 for r in sorteio if r == "COMPLETO")
    ic = wilson(k, len(sorteio))
    tp = fp = fn = tn = 0
    for l, r in zip(linhas, rot):
        pred = l["qualidade_auto"] in QUALIDADES_RUINS
        real = r in ROTULOS_PRECISA_OCR
        tp += pred and real
        fp += pred and not real
        fn += (not pred) and real
        tn += (not pred) and not real
    prec = round(tp / (tp + fp), 4) if tp + fp else None
    rev = round(tp / (tp + fn), 4) if tp + fn else None
    return {
        "v2": {"n_sorteio": len(sorteio), "n_completo": k,
               "prop_completo": round(k / len(sorteio), 4) if sorteio else None,
               "ic95_wilson": ic, "rotulos_sorteio": dict(Counter(sorteio)),
               "rotulos_baixa_concordancia": dict(Counter(r for l, r in zip(linhas, rot)
                                                         if l["amostra"] == "BAIXA_CONCORDANCIA"))},
        "v4": {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "precisao": prec, "revocacao": rev,
               "criterio_revocacao_min": 0.9,
               "ajustar_limiares": (rev is not None and rev < 0.9)},
    }


# ----------------------------------------------------------------- publicacao

def publicar(raiz: Path, destino_rel: str, arquivos: dict[str, Any], manifesto: dict, nome_manifesto: str) -> Path:
    destino = (raiz / destino_rel).resolve()
    if not destino.is_relative_to(raiz.resolve()):
        raise ValueError("Destino fora da raiz do projeto")
    if destino.exists():
        raise FileExistsError(f"Saida existente, sem sobrescrita: {destino}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=".cd04_tmp_", dir=destino.parent))
    try:
        for nome, obj in arquivos.items():
            alvo = tmp / nome
            alvo.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(obj, pd.DataFrame):
                if nome.endswith(".csv"):
                    obj.to_csv(alvo, index=False, encoding="utf-8")
                else:
                    obj.to_parquet(alvo, index=False)
            else:
                alvo.write_bytes(obj)
        manifesto = dict(manifesto)
        manifesto["outputs_sha256"] = {str(p.relative_to(tmp)): sha256_arquivo(p)
                                       for p in sorted(tmp.rglob("*")) if p.is_file()}
        (tmp / nome_manifesto).write_bytes(json_bytes(manifesto))
        os.rename(tmp, destino)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    return destino


def yaml_fonte_cd02() -> bytes:
    return ("# Fonte sugerida para config/fontes_textuais.yaml (CD02). INATIVA: revisar antes de ativar.\n"
            "fontes:\n"
            "  - id: fnet_cd04_v1\n"
            "    ativo: false\n"
            "    tipo: relatorios\n"
            "    adapter: local_parquet\n"
            f"    path: {SAIDA_PADRAO}/cd04_entrada_cd02.parquet\n"
            "    language: pt\n"
            "    available_equals_published: false\n"
            '    availability_evidence: "FNET dataEntrega registrada pelo CD03 (cd03_v1); evidencia por linha"\n'
            '    license_note: "Documentos regulatorios publicos do Fundos.Net (B3/CVM)"\n').encode("utf-8")


# ----------------------------------------------------------------- execucao

def resumo(docs: list[dict], paginas: list[dict]) -> dict:
    v1 = [p["f1_pypdf"] for p in paginas if p["f1_pypdf"] is not None]
    v1.sort()
    return {
        "documentos_d1": len(docs),
        "classe_extracao": dict(Counter(r["classe_extracao"] for r in docs)),
        "idioma": dict(Counter(r["idioma"] for r in docs if r["idioma"])),
        "entrada_cd02": sum(1 for r in docs if not r["motivo_fora_cd02"]),
        "fora_cd02_por_motivo": dict(Counter(r["motivo_fora_cd02"] for r in docs if r["motivo_fora_cd02"])),
        "paginas": len(paginas),
        "paginas_por_qualidade": dict(Counter(p["qualidade"] for p in paginas)),
        "paginas_para_ocr": sum(1 for p in paginas if p["qualidade"] in QUALIDADES_RUINS),
        "v1_paginas_comparadas": len(v1),
        "v1_f1_mediana": v1[len(v1) // 2] if v1 else None,
        "v1_paginas_f1_abaixo_limiar": sum(1 for f in v1 if f < LIMIARES["f1_baixa_concordancia"]),
        "v1_status_documentos": dict(Counter(r["v1_status"].split(":")[0] for r in docs if r["v1_status"])),
        "caracteres_entrada_cd02": sum(r["n_chars_texto"] for r in docs if not r["motivo_fora_cd02"]),
    }


def executar_extracao(a: argparse.Namespace) -> int:
    raiz = a.root.resolve()
    docs_in, fiis_por_cnpj, insumos = ler_cd03(raiz, a.cd03)
    if a.limite is not None:
        if a.write:
            print("ERRO: --limite so e permitido na pre-visualizacao (publicacao exige todos os documentos).")
            return 2
        docs_in = docs_in[: a.limite]
    print(f"=== {VERSAO} | extrair | documentos D1: {len(docs_in)} | V1: {'sim' if not a.sem_v1 else 'nao'} ===",
          flush=True)
    docs, paginas, t0 = [], [], time.time()
    for k, d in enumerate(docs_in, 1):
        r, pgs = extrair_documento(raiz, d, com_v1=not a.sem_v1)
        r["motivo_fora_cd02"] = motivo_fora_cd02(r)
        docs.append(r)
        paginas.extend(pgs)
        if k % 250 == 0 or k == len(docs_in):
            print(f"  [{k}/{len(docs_in)}] {time.time() - t0:.0f}s", flush=True)
    res = resumo(docs, paginas)
    print("\n--- Contagens ---")
    for chave, v in res.items():
        print(f"{chave}: {json.dumps(v, ensure_ascii=False)}")
    tab = pd.DataFrame([{"categoria": r["categoria"], "classe": r["classe_extracao"]} for r in docs])
    if len(tab):
        print("\n--- Classe de extracao por categoria ---")
        print(pd.crosstab(tab["categoria"], tab["classe"], margins=True).to_string())
    auditoria = amostra_auditoria(docs, paginas, a.n_sorteio, a.n_baixa)
    print(f"\nAmostra de auditoria V2: {len(auditoria)} paginas "
          f"({sum(1 for l in auditoria if l['amostra'] == 'SORTEIO')} sorteadas, "
          f"{sum(1 for l in auditoria if l['amostra'] == 'BAIXA_CONCORDANCIA')} de baixa concordancia)")
    if not a.write:
        print("\nPRE-VISUALIZACAO: nada publicado. Use --write para publicar em", a.output_dir)
        return 0
    if a.sem_v1:
        print("ERRO: a publicacao exige V1 (remova --sem-v1).")
        return 2
    por_id = {r["id"]: r for r in docs}
    imagens = {l["imagem"]: renderizar_png(raiz / l["arquivo_original"], l["pagina"]) for l in auditoria}
    cols_doc = [c for c in docs[0].keys()] if docs else []
    df_docs = pd.DataFrame(docs, columns=cols_doc)
    df_pag = pd.DataFrame(paginas, columns=["id", "pagina", "qualidade", "n_chars", "n_imagens", "prop_letras",
                                            "prop_digitos", "prop_estranhos", "prop_func_pt", "prop_func_en",
                                            "f1_pypdf", "texto"])
    df_conc = df_pag[["id", "pagina", "qualidade", "n_chars", "f1_pypdf"]].copy()
    ocr = pd.DataFrame([{"id": p["id"], "pagina": p["pagina"], "qualidade": p["qualidade"], "n_chars": p["n_chars"],
                         "categoria": por_id[p["id"]]["categoria"], "fiis": por_id[p["id"]]["fiis"],
                         "classe_documento": por_id[p["id"]]["classe_extracao"],
                         "arquivo_original": por_id[p["id"]]["arquivo_original"]}
                        for p in paginas if p["qualidade"] in QUALIDADES_RUINS],
                       columns=["id", "pagina", "qualidade", "n_chars", "categoria", "fiis", "classe_documento",
                                "arquivo_original"])
    arquivos: dict[str, Any] = {
        "cd04_documentos.parquet": df_docs,
        "cd04_paginas.parquet": df_pag,
        "cd04_concordancia_paginas.parquet": df_conc,
        "cd04_documento_fii.parquet": documento_fii(docs, fiis_por_cnpj),
        "cd04_entrada_cd02.parquet": entrada_cd02(docs),
        "cd04_paginas_para_ocr.csv": ocr,
        "cd04_fonte_cd02.yaml": yaml_fonte_cd02(),
        "cd04_auditoria_v2.csv": csv_auditoria(auditoria),
        "cd04_auditoria_v2_instrucoes.txt": INSTRUCOES_AUDITORIA.encode("utf-8"),
        **imagens,
    }
    manifesto = {
        "versao_metodologica": VERSAO, "revisao_script": REVISAO_SCRIPT, "gerado_utc": agora_utc(),
        "script": {"caminho": str(Path(__file__).resolve()), "sha256": sha256_arquivo(Path(__file__).resolve())},
        "parametros": {"cd03": a.cd03, "metodo": METODO, "limiares": LIMIARES, "semente_v2": SEMENTE,
                       "n_sorteio_v2": a.n_sorteio, "n_baixa_v2": a.n_baixa, "min_por_categoria_v2": MIN_POR_CATEGORIA,
                       "escala_imagem": ESCALA_IMAGEM, "separador_pagina": repr(SEPARADOR_PAGINA),
                       "funcionais_pt": sorted(FUNC_PT), "funcionais_en": sorted(FUNC_EN)},
        "bibliotecas": {"python": sys.version.split()[0], "pandas": pd.__version__,
                        "pypdfium2": versao_pacote("pypdfium2"), "pdfium": _versao_pdfium(),
                        "pypdf": versao_pacote("pypdf"), "pillow": versao_pacote("pillow")},
        "inputs_sha256": insumos, "contagens": res, "limites": LIMITES,
    }
    try:
        destino = publicar(raiz, a.output_dir, arquivos, manifesto, "cd04_manifesto.json")
    except FileExistsError as e:
        print("ERRO:", e)
        return 2
    print("\nPUBLICADO EM:", destino)
    return 0


def _versao_pdfium() -> str:
    try:
        import pypdfium2.version as v
        return str(getattr(v, "PDFIUM_INFO", "desconhecida"))
    except Exception:
        return "desconhecida"


def executar_avaliacao(a: argparse.Namespace) -> int:
    raiz = a.root.resolve()
    if not a.auditoria:
        print("ERRO: informe --auditoria <csv rotulado>.")
        return 2
    caminho = Path(a.auditoria).resolve()
    publicada_csv = raiz / getattr(a, "cd04", SAIDA_PADRAO) / "cd04_auditoria_v2.csv"
    if not publicada_csv.is_file():
        print(f"ERRO: planilha publicada nao encontrada: {publicada_csv}")
        return 2
    with publicada_csv.open(encoding="utf-8-sig", newline="") as f:
        publicada = list(csv.DictReader(f))
    try:
        linhas = conferir_rotulada(ler_csv_rotulado(caminho), publicada)
        res = avaliar_auditoria(linhas)
    except ValueError as e:
        print("ERRO:", e)
        return 2
    print(f"=== {VERSAO} | avaliar | {len(linhas)} paginas rotuladas ===")
    print(json.dumps(res, ensure_ascii=False, indent=2))
    if res["v4"]["ajustar_limiares"]:
        print("AVISO: revocacao das marcas de qualidade abaixo de 0,9: propor ajuste dos limiares (E2).")
    if not a.write:
        print("\nPRE-VISUALIZACAO: nada publicado. Use --write para publicar em", a.output_avaliacao)
        return 0
    manifesto = {"versao_metodologica": VERSAO, "revisao_script": REVISAO_SCRIPT, "gerado_utc": agora_utc(),
                 "resultado": res,
                 "inputs_sha256": {caminho.name: sha256_arquivo(caminho),
                                   str(publicada_csv.relative_to(raiz)): sha256_arquivo(publicada_csv)},
                 "script": {"sha256": sha256_arquivo(Path(__file__).resolve())}}
    try:
        destino = publicar(raiz, a.output_avaliacao, {"cd04_auditoria_v2_rotulada.csv": caminho.read_bytes(),
                                                      "cd04_avaliacao_v2_v4.json": json_bytes(res)},
                           manifesto, "cd04_avaliacao_manifesto.json")
    except FileExistsError as e:
        print("ERRO:", e)
        return 2
    print("\nPUBLICADO EM:", destino)
    return 0


# ----------------------------------------------------------------- self-test

def pdf_minimo(paginas: list[str]) -> bytes:
    """PDF valido com texto ASCII em Helvetica (uma string por pagina).
    '' = pagina em branco; '[IMAGEM]' = pagina so com uma imagem (sem texto)."""
    n = len(paginas)
    img = 4 + 2 * n
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            ("<< /Type /Pages /Kids [%s] /Count %d >>" % (" ".join(f"{4 + 2 * i} 0 R" for i in range(n)), n)).encode(),
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    for i, t in enumerate(paginas):
        if t == "[IMAGEM]":
            corpo = b"q 200 0 0 200 100 500 cm /Im1 Do Q"
        else:
            linhas = [ln.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") for ln in t.split("\n") if ln]
            corpo = ("BT /F1 10 Tf 40 800 Td 13 TL " + " ".join(f"({ln}) Tj T*" for ln in linhas) + " ET").encode() \
                if linhas else b""
        objs.append(("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> "
                     f"/XObject << /Im1 {img} 0 R >> >> /Contents {5 + 2 * i} 0 R >>").encode())
        objs.append(b"<< /Length %d >>\nstream\n" % len(corpo) + corpo + b"\nendstream")
    objs.append(b"<< /Type /XObject /Subtype /Image /Width 2 /Height 2 /ColorSpace /DeviceGray "
                b"/BitsPerComponent 8 /Length 4 >>\nstream\n\x80\x40\x40\x80\nendstream")
    out, offs = bytearray(b"%PDF-1.4\n"), []
    for k, o in enumerate(objs, 1):
        offs.append(len(out))
        out += b"%d 0 obj\n" % k + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offs)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    return bytes(out)


def _carregar_cd02(raiz_projeto: Path):
    caminho = raiz_projeto / CD02_SCRIPT
    if not caminho.is_file():
        return None
    spec = importlib.util.spec_from_file_location("cd02_v1_1_contrato", caminho)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["cd02_v1_1_contrato"] = mod
    spec.loader.exec_module(mod)
    return mod


def _self_test(raiz_projeto: Path) -> None:
    import types
    pt = ("O fundo distribuiu rendimentos aos cotistas no mes de setembro de 2025.\n"
          "A gestao manteve a estrategia de alocacao em CRI com garantia real e baixa alavancagem.\n") * 3
    pt2 = ("A administradora comunica aos cotistas a convocacao da assembleia geral para deliberar\n"
           "sobre a emissao de novas cotas do fundo e a alteracao do regulamento.\n") * 3
    pt3 = ("O relatorio gerencial apresenta a carteira do fundo, a vacancia dos imoveis e o resultado\n"
           "distribuido por cota no periodo, com comentarios da gestao sobre o mercado.\n") * 3
    lixo = ("!\"#$%&'*+,-./:;<=>?@[]^_`{|}~ " * 12 + "\n") * 3
    tabela = ("mai/13 R$ 35.038.868,13 365.972 R$ 95,74 R$ 202.410,24 R$ 0,55 -1,02% -1,79%\n"
              "jun/13 R$ 34.479.589,77 365.972 R$ 94,21 R$ 176.919,84 R$ 0,48 0,81% -1,00%\n") * 4
    en = ("The fund distributed income to unit holders in the month and the manager is confident that\n"
          "the portfolio of real estate receivables is well positioned for the next year.\n") * 3
    xml = ('<?xml version="1.0" encoding="UTF-8"?><FormularioPerfil><DadosGerais><NomeFundo>FUNDO A</NomeFundo>'
           "</DadosGerais></FormularioPerfil>").encode("utf-8")
    # id: (categoria, conteudo, fiis, cnpjs, status, versao, download)
    casos = {
        201: ("Relatórios", [pt, pt2], "AAAA11", "11.111.111/0001-11", "AC", "1", "OK"),
        202: ("Assembleia", ["[IMAGEM]"] * 3, "AAAA11", "11.111.111/0001-11", "AC", "1", "OK"),
        203: ("Relatórios", [lixo, lixo], "BBBB11", "22.222.222/0001-22", "AC", "1", "OK"),
        204: ("Outras Informações", [tabela, pt3], "BBBB11", "22.222.222/0001-22", "AC", "1", "OK"),
        205: ("Relatórios", [en, en], "AAAA11", "11.111.111/0001-11", "AC", "1", "OK"),
        206: ("Fato Relevante", [pt, pt3, pt2 + " adicional", "[IMAGEM]"], "AAAA11", "11.111.111/0001-11", "AC",
              "1", "OK"),
        207: ("Outras Informações", xml, "AAAA11", "11.111.111/0001-11", "AC", "1", "OK"),
        208: ("Comunicado ao Mercado", b"%PDF-1.4\nisto nao e um pdf valido\n", "AAAA11", "11.111.111/0001-11",
              "AC", "1", "OK"),
        209: ("Comunicado ao Mercado", [pt2 + " conjunto", pt3 + " conjunto"], "AAAA11;BBBB11",
              "11.111.111/0001-11;22.222.222/0001-22", "CC", "2", "OK"),
        210: ("Relatórios", None, "AAAA11", "11.111.111/0001-11", "AC", "1", "FALHA"),
        211: ("Relatórios", [pt], "AAAA11", "11.111.111/0001-11", "AC", "1", "SHA_ERRADO"),
        212: ("Informes Periódicos", [pt], "AAAA11", "11.111.111/0001-11", "AC", "1", "OK"),
        213: ("Aviso aos Cotistas", [pt3 + " aviso", ""], "BBBB11", "22.222.222/0001-22", "AC", "1", "OK"),
        214: ("Aviso aos Cotistas", ["", ""], "BBBB11", "22.222.222/0001-22", "AC", "1", "OK"),
    }
    with tempfile.TemporaryDirectory() as td:
        raiz = Path(td) / "proj"
        cd03 = raiz / CD03_PADRAO
        cd03.mkdir(parents=True)
        inv, dl = [], []
        for i, (cat, cont, fiis, cnpjs, st, ver, down) in casos.items():
            inv.append({"id": i, "categoriaDocumento": cat, "tipoDocumento": "Relatório Gerencial" if i == 201 else "",
                        "especieDocumento": "", "status": st, "versao": ver,
                        "available_at": pd.Timestamp("2025-05-15T19:20:00Z") + pd.Timedelta(days=i - 200),
                        "data_entrega_local": "2025-05-15T16:20:00-03:00", "dataReferencia": "",
                        "fiis": fiis, "cnpjs_consultados": cnpjs,
                        "categoria_com_download": cat != "Informes Periódicos"})
            if down == "FALHA":
                dl.append({"id": i, "status_download": "FALHA", "arquivo": None, "sha256": None})
                continue
            dados = cont if isinstance(cont, bytes) else pdf_minimo(cont)
            ext = "xml" if i == 207 else "pdf"
            sha = hashlib.sha256(dados).hexdigest()
            pasta = raiz / "data/text_corpus/raw/fnet/documentos" / str(i)
            pasta.mkdir(parents=True)
            (pasta / f"{sha}.{ext}").write_bytes(dados)
            dl.append({"id": i, "status_download": "OK", "arquivo": f"data/text_corpus/raw/fnet/documentos/{i}/{sha}.{ext}",
                       "sha256": "0" * 64 if down == "SHA_ERRADO" else sha})
        pd.DataFrame(inv).to_parquet(cd03 / "cd03_inventario_fnet.parquet")
        pd.DataFrame(dl).to_parquet(cd03 / "cd03_downloads.parquet")
        pd.DataFrame({"FII": ["AAAA11", "BBBB11", "CCCC11"],
                      "cnpj": ["11.111.111/0001-11", "22.222.222/0001-22", "99.999.999/0001-99"],
                      "situacao_atribuicao": ["ATRIBUIDO", "ATRIBUIDO", "EXCLUIDO_DECISAO"]}).to_parquet(
            cd03 / "cd03_cnpjs_fii.parquet")
        (cd03 / "cd03_manifesto.json").write_text("{}", encoding="utf-8")

        # --- funcoes isoladas
        assert f1_palavras("a b c", "a b c") == 1.0 and f1_palavras("", "") == 1.0 and f1_palavras("a", "") == 0.0
        assert f1_palavras("o fundo distribuiu rendimentos", "o fundo distribuiu") < 1.0
        assert f1_palavras("o fundo distribuiu", "distribuiu fundo o") == 1.0       # ordem: limite declarado
        assert qualidade_pagina(dict(metricas("curto"), n_imagens=1)) == "VAZIA"
        assert qualidade_pagina(dict(metricas("curto"), n_imagens=0)) == "EM_BRANCO"
        assert classe_documento(["OK", "EM_BRANCO"]) == ("OK", "pt") and classe_documento(["EM_BRANCO"])[0] == "VAZIO"
        assert qualidade_pagina(metricas(lixo)) == "CODIFICACAO_SUSPEITA"
        assert qualidade_pagina(metricas(tabela)) == "TABELA"
        assert qualidade_pagina(metricas(en)) == "IDIOMA_EN"
        assert qualidade_pagina(metricas(pt)) == "OK"
        assert qualidade_pagina(metricas("texto  " * 10)) == "CODIFICACAO_SUSPEITA"
        assert classe_documento(["OK", "VAZIA", "OK", "OK"]) == ("PARCIAL", "pt")
        assert classe_documento(["OK", "VAZIA"]) == ("PRECISA_OCR", "pt")
        assert classe_documento(["IDIOMA_EN", "IDIOMA_EN", "OK"]) == ("OK", "en")
        assert alocar({"a": 100, "b": 10, "c": 1}, 10, 2) == {"a": 7, "b": 2, "c": 1}
        assert sum(alocar({"a": 5, "b": 5}, 30, 2).values()) == 10                # nao passa do estrato
        lo, hi = wilson(27, 30)
        assert abs(lo - 0.7438) < 1e-3 and abs(hi - 0.9654) < 1e-3, (lo, hi)

        a = types.SimpleNamespace(root=raiz, cd03=CD03_PADRAO, write=False, limite=None, sem_v1=False,
                                  n_sorteio=N_AUDIT_SORTEIO, n_baixa=N_AUDIT_BAIXA, output_dir=SAIDA_PADRAO,
                                  auditoria=None, output_avaliacao=SAIDA_AVALIACAO)
        assert executar_extracao(a) == 0 and not (raiz / SAIDA_PADRAO).exists()   # previa nao grava
        a.write, a.limite = True, 3
        assert executar_extracao(a) == 2 and not (raiz / SAIDA_PADRAO).exists()   # --limite nao publica
        a.limite = None
        assert executar_extracao(a) == 0
        assert executar_extracao(a) == 2                                         # sem sobrescrita
        pub = raiz / SAIDA_PADRAO
        man = json.loads((pub / "cd04_manifesto.json").read_text(encoding="utf-8"))
        esperado = {"cd04_documentos.parquet", "cd04_paginas.parquet", "cd04_concordancia_paginas.parquet",
                    "cd04_documento_fii.parquet", "cd04_entrada_cd02.parquet", "cd04_paginas_para_ocr.csv",
                    "cd04_fonte_cd02.yaml", "cd04_auditoria_v2.csv", "cd04_auditoria_v2_instrucoes.txt"}
        assert esperado <= set(man["outputs_sha256"]), set(man["outputs_sha256"])
        assert man["versao_metodologica"] == VERSAO and man["parametros"]["limiares"] == LIMIARES
        docs = {int(r["id"]): r for r in pd.read_parquet(pub / "cd04_documentos.parquet").to_dict("records")}
        classe = {i: txt(r["classe_extracao"]) for i, r in docs.items()}
        assert classe == {201: "OK", 202: "PRECISA_OCR", 203: "PRECISA_OCR", 204: "OK", 205: "OK", 206: "PARCIAL",
                          207: "ESTRUTURADO", 208: "ERRO", 209: "OK", 210: "SEM_ORIGINAL", 211: "ERRO", 213: "OK",
                          214: "VAZIO"}, classe
        assert int(docs[213]["n_paginas_em_branco"]) == 1 and int(docs[202]["n_paginas_vazia"]) == 3
        assert 212 not in docs                                                    # fora de D1
        assert txt(docs[211]["motivo"]) == "SHA256_DIVERGENTE" and txt(docs[205]["idioma"]) == "en"
        assert txt(docs[209]["status"]) == "CC" and txt(docs[209]["versao"]) == "2"
        assert int(docs[204]["n_paginas_tabela"]) == 1 and "R$ 35.038.868,13" in txt(docs[204]["texto"])
        assert int(docs[206]["n_paginas_vazia"]) == 1 and txt(docs[206]["metodo"]) == METODO + "_parcial"
        assert txt(docs[201]["v1_status"]) == "OK" and float(docs[201]["f1_v1_mediana"]) > 0.9
        assert txt(docs[201]["sha256_texto"]) == sha256_texto(txt(docs[201]["texto"]))
        fora = {i: txt(r["motivo_fora_cd02"]) for i, r in docs.items()}
        assert fora == {201: "", 202: "PRECISA_OCR", 203: "PRECISA_OCR", 204: "", 205: "IDIOMA_EN", 206: "",
                        207: "ESTRUTURADO", 208: "ERRO", 209: "", 210: "SEM_ORIGINAL", 211: "ERRO", 213: "",
                        214: "VAZIO"}, fora
        ent = pd.read_parquet(pub / "cd04_entrada_cd02.parquet")
        assert list(ent.columns) == COLUNAS_CD02 and sorted(int(x) for x in ent["fnet_id"]) == [201, 204, 206, 209, 213]
        assert set(ent["artifact_path"].tolist()) == {""} and set(ent["language"].tolist()) == {"pt"}
        assert all(txt(x).endswith("+00:00") for x in ent["available_at"]) and \
            ent["available_at"].tolist() == ent["published_at"].tolist()
        assert ent.loc[ent["fnet_id"].eq(201), "title"].iloc[0] == "Relatórios | Relatório Gerencial"
        assert ent.loc[ent["fnet_id"].eq(201), "url"].iloc[0] == URL_DOWNLOAD.format(id=201)
        assert "id 209; versao 2; status CC" in ent.loc[ent["fnet_id"].eq(209), "availability_evidence"].iloc[0]
        dfii = pd.read_parquet(pub / "cd04_documento_fii.parquet")
        assert sorted(dfii.loc[dfii["id"].eq(209), "FII"].tolist()) == ["AAAA11", "BBBB11"]
        assert "CCCC11" not in set(dfii["FII"])                                   # CNPJ excluido no cd03
        ocr = pd.read_csv(pub / "cd04_paginas_para_ocr.csv")
        assert Counter(ocr["id"].tolist()) == Counter({202: 3, 203: 2, 206: 1}), Counter(ocr["id"].tolist())
        pag = pd.read_parquet(pub / "cd04_paginas.parquet")
        assert len(pag) == sum(int(r["n_paginas"]) for r in docs.values())
        with (pub / "cd04_auditoria_v2.csv").open(encoding="utf-8-sig", newline="") as f:
            aud = list(csv.DictReader(f))
        assert 0 < len(aud) <= N_AUDIT_SORTEIO + N_AUDIT_BAIXA
        assert len({(l["id"], l["pagina"]) for l in aud}) == len(aud)            # sem repeticao
        assert all((pub / l["imagem"]).is_file() for l in aud)
        assert (pub / aud[0]["imagem"]).read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
        assert (pub / "cd04_fonte_cd02.yaml").read_text(encoding="utf-8").count("ativo: false") == 1
        # amostra reproduzivel a partir das tabelas publicadas
        pags_pub = [dict(p, id=int(p["id"]), pagina=int(p["pagina"]),
                         f1_pypdf=None if pd.isna(p["f1_pypdf"]) else float(p["f1_pypdf"]))
                    for p in pag.to_dict("records")]
        docs_pub = [dict(d, id=int(d["id"]), formato=txt(d["formato"]), categoria=txt(d["categoria"]),
                         available_at=txt(d["available_at"]) or None) for d in docs.values()]
        assert [(l["id"], l["pagina"]) for l in aud] == [
            (str(x["id"]), str(x["pagina"])) for x in amostra_auditoria(docs_pub, pags_pub)]

        # --- V4: avaliacao da auditoria rotulada (arquivo fora do projeto)
        rot = Path(td) / "auditoria_rotulada.csv"
        for l in aud:
            l["rotulo"] = "LIXO" if l["qualidade_auto"] == "CODIFICACAO_SUSPEITA" else (
                "PAGINA_SEM_TEXTO_EXTRAIDO" if l["qualidade_auto"] == "VAZIA" else "COMPLETO")
        with rot.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(aud[0].keys()), quoting=csv.QUOTE_ALL)
            w.writeheader()
            w.writerows(aud)
        res = avaliar_auditoria(aud)
        assert res["v4"]["fn"] == 0 and res["v4"]["fp"] == 0 and res["v4"]["ajustar_limiares"] is False
        # revisao 1.0.1: planilha salva pelo Excel em portugues (';' e Windows-1252), com acento na observacao
        excel = Path(td) / "auditoria_excel.csv"
        with excel.open("w", encoding="cp1252", errors="replace", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(aud[0].keys()), delimiter=";")
            w.writeheader()
            w.writerows([dict(l, observacao="revisão ok", rotulo=l["rotulo"].lower() + " ") for l in aud])
        lidas = ler_csv_rotulado(excel)
        assert len(lidas) == len(aud) and lidas[0]["observacao"] == "revisão ok"
        juntas = conferir_rotulada(lidas, aud)
        assert avaliar_auditoria(juntas) == res                                   # mesmo resultado
        adulterada = [dict(l) for l in lidas]
        adulterada[0]["qualidade_auto"] = "OK" if aud[0]["qualidade_auto"] != "OK" else "VAZIA"
        for ruim in (adulterada, lidas[1:]):
            try:
                conferir_rotulada(ruim, aud)
                raise AssertionError("planilha rotulada inconsistente aceita")
            except ValueError:
                pass
        a.auditoria, a.write = str(excel), True
        assert executar_avaliacao(a) == 0 and (raiz / SAIDA_AVALIACAO / "cd04_avaliacao_v2_v4.json").is_file()
        assert json.loads((raiz / SAIDA_AVALIACAO / "cd04_avaliacao_v2_v4.json").read_text(encoding="utf-8")) == json.loads(json.dumps(res))
        aud[0]["rotulo"] = ""
        try:
            avaliar_auditoria(aud)
            raise AssertionError("rotulo vazio aceito")
        except ValueError:
            pass

        # --- contrato com o CD02 v1.1 (lido do projeto, somente leitura)
        cd02 = _carregar_cd02(raiz_projeto)
        if cd02 is None:
            contrato = f"PULADO ({CD02_SCRIPT} nao encontrado em {raiz_projeto})"
        else:
            cfg = {"fontes": [{"id": "fnet_cd04_teste", "ativo": True, "tipo": "relatorios",
                               "adapter": "local_parquet", "path": f"{SAIDA_PADRAO}/cd04_entrada_cd02.parquet",
                               "language": "pt"}]}
            d, meta, arquivar = cd02.ingest(raiz, cfg, clean_fn=lambda s: s)
            assert len(d) == 5 and bool(d["available_known"].all())
            assert set(d["availability_rule"].tolist()) == {"explicit_timestamp_with_evidence"}
            assert d["source_artifact_path"].isna().all() and len(arquivar) == 1   # so a entrada, nenhum original
            assert set(d["extraction_method"].tolist()) == {METODO, METODO + "_parcial"}
            assert cd02.REQUIRED_NEXT.issubset(d.columns) and set(d["source_type"]) == {"relatorios"}
            assert sorted(d["url"].tolist()) == sorted(URL_DOWNLOAD.format(id=i) for i in (201, 204, 206, 209, 213))
            contrato = "OK"
        assert not list(raiz_projeto.glob(".cd04_tmp_*"))
    print(f"CD04-TESTE: APROVADO ({VERSAO}, revisao {REVISAO_SCRIPT}; contrato CD02: {contrato}; "
          "projeto real nao foi tocado)")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--estagio", choices=["extrair", "avaliar"], default="extrair")
    ap.add_argument("--cd03", default=CD03_PADRAO, help="publicacao do CD03 (relativa ao projeto)")
    ap.add_argument("--write", action="store_true", help="publica em pasta nova (nunca sobrescreve)")
    ap.add_argument("--limite", type=int, default=None, help="previa: processa so os N primeiros documentos")
    ap.add_argument("--sem-v1", action="store_true", help="previa: pula a comparacao com pypdf")
    ap.add_argument("--n-sorteio", type=int, default=N_AUDIT_SORTEIO)
    ap.add_argument("--n-baixa", type=int, default=N_AUDIT_BAIXA)
    ap.add_argument("--output-dir", default=SAIDA_PADRAO)
    ap.add_argument("--auditoria", default=None, help="avaliar: CSV de auditoria rotulado")
    ap.add_argument("--cd04", default=SAIDA_PADRAO, help="avaliar: publicacao do CD04 com a planilha original")
    ap.add_argument("--output-avaliacao", default=SAIDA_AVALIACAO)
    ap.add_argument("--self-test", action="store_true", help="testes offline em pasta temporaria")
    a = ap.parse_args()
    if a.self_test:
        _self_test(a.root.resolve())
        return 0
    return executar_avaliacao(a) if a.estagio == "avaliar" else executar_extracao(a)


if __name__ == "__main__":
    sys.exit(main())
