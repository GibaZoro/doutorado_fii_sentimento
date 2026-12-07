#!/usr/bin/env python3
"""CD04 - diagnostico so de leitura dos documentos ERRO e VAZIO (pendencia das secoes 7.19 e 7.22 do registro P9).

Os 51 documentos do D1 que ficaram fora do CD02 por ERRO (44) ou VAZIO (7) na cd04_v3 e na cd04_v4 sao abertos de novo,
sem mudar nada no CD04 nem em data/, para dizer por que falharam e se ha caminho de recuperacao.

Le (so leitura):
  data/text_corpus/registry/cd04_v3/cd04_documentos.parquet  (metadados e motivo do ERRO; conferido pelo manifesto)
  data/text_corpus/registry/cd04_v4/cd04_documentos.parquet  (classe final; conferido pelo manifesto)
  os originais da camada bruta (caminho arquivo_original, conferido pelo sha256 do CD03)

Para cada documento:
  - integridade: o original existe e o sha256 confere;
  - tipo real pelo conteudo (cabecalho), nao pela extensao: pdf, docx, xlsx, pptx, ole (doc/xls antigos), html, xml,
    rtf, texto ou desconhecido; nos formatos de texto, conta os caracteres legiveis (o texto nao e guardado);
  - PDF: abre com pdfium (o extrator do CD04) e com pypdf (o da V1); paginas, caracteres, objetos por tipo
    (texto, caminho, imagem, sombreamento, forma), cifragem, campos de formulario e anotacoes com conteudo;
  - "tinta": cada pagina e renderizada a 72 dpi; fracao de pixels escuros (< 128); pagina com tinta se >= 0,001;
  - OCR de teste (tesseract, por, psm 3, 300 dpi, como no CD04) nas ate 3 paginas com mais tinta de documentos sem
    texto: conta palavras e a confianca mediana. O texto do OCR e descartado.

Saidas (so com --write, numa pasta nova; nunca em data/; nenhuma traz texto de documento):
  cd04_diag_erro_vazio.csv, cd04_diag_erro_vazio_resumo.txt, cd04_diag_erro_vazio_manifesto.json

Uso:
  python cd04_diag_erro_vazio.py --root . [--sem-ocr]                       (previa: so mostra o resumo)
  python cd04_diag_erro_vazio.py --root . --write --saida <pasta nova>
  python cd04_diag_erro_vazio.py --self-test
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import hashlib
import html
import io
import json
import multiprocessing as mp
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

VERSAO = "1.0.0"
PUB_EXTRAIR = "data/text_corpus/registry/cd04_v3"
PUB_FINAL = "data/text_corpus/registry/cd04_v4"
CLASSES = ("ERRO", "VAZIO")
MIN_CHARS = 20                  # o mesmo min_chars_pagina do CD04
DPI_TINTA = 72
LIMIAR_TINTA = 0.001            # fracao de pixels escuros (< 128) para a pagina contar como "com tinta"
ESCURO = 128
MAX_PAGINAS_TINTA = 60          # paginas renderizadas por documento, no maximo
OCR = {"idioma": "por", "psm": 3, "dpi": 300, "max_pixels": 40_000_000, "paginas": 3}
MIN_PALAVRAS_OCR = 20           # OCR "le" o documento se achar pelo menos isto nas paginas testadas
TEMPO_LIMITE = 300              # segundos por documento
COLUNAS_META = ["id", "classe_extracao", "motivo", "formato", "bytes", "n_paginas", "arquivo_original",
                "sha256_original", "categoria", "tipo", "especie", "data_entrega_local", "data_referencia", "fiis"]
RE_FII = re.compile(r"\b[A-Z]{4}1[1-4]\b")

CAMPOS = ["id", "classe_v3", "motivo_v3", "classe_v4", "categoria", "tipo", "especie", "data_entrega_local",
          "data_referencia", "fiis", "extensao", "bytes", "existe", "sha256_confere", "tipo_real",
          "outro_formato_chars", "pdf_cabecalho", "pdf_tem_eof", "pdf_tem_encrypt",
          "pdfium_abre", "pdfium_erro", "pdfium_paginas", "pdfium_chars", "pdfium_paginas_com_texto",
          "obj_texto", "obj_caminho", "obj_imagem", "obj_sombreamento", "obj_forma",
          "pypdf_abre", "pypdf_erro", "pypdf_cifrado", "pypdf_decifra_sem_senha", "pypdf_paginas",
          "pypdf_chars", "pypdf_paginas_com_texto", "campos_formulario", "campos_com_valor", "anotacoes_com_texto",
          "paginas_renderizadas", "paginas_com_tinta", "tinta_max", "ocr", "ocr_paginas", "ocr_palavras",
          "ocr_conf_mediana", "tempo_s", "erro_diagnostico", "diagnostico", "caminho_de_recuperacao"]

RECUPERACAO = {
    "ORIGINAL_AUSENTE": "refazer o download do original no CD03",
    "SHA256_DIVERGENTE": "conferir o original contra o CD03 (o arquivo mudou depois do download)",
    "OUTRO_FORMATO_COM_TEXTO": "extrator proprio do formato numa revisao do CD04",
    "OUTRO_FORMATO_SEM_TEXTO_LIDO": "sem leitor neste diagnostico; relatar como limitacao",
    "PDF_COM_EXTENSAO_ERRADA": "extrair como PDF numa revisao do CD04 (a extensao engana)",
    "ABRE_AGORA_COM_TEXTO": "o pdfium abre hoje e acha texto: refazer a extracao deste documento",
    "PDF_PROTEGIDO": "sem recuperacao: cifrado com senha",
    "PDF_LIDO_PELO_PYPDF": "extrair com o pypdf numa revisao do CD04",
    "PDF_CORROMPIDO": "sem recuperacao: nenhum leitor abre",
    "PDF_SEM_PAGINAS": "sem recuperacao: PDF sem paginas",
    "TEXTO_EM_FORMULARIO_OU_ANOTACAO": "ler os campos de formulario ou as anotacoes numa revisao do CD04",
    "TINTA_SEM_TEXTO_OCR_LE": "OCR das paginas numa revisao do CD04 (o desenho tem letras)",
    "TINTA_SEM_TEXTO_OCR_NAO_LE": "sem recuperacao provavel: o OCR nao acha palavras",
    "TINTA_SEM_TEXTO_SEM_OCR": "rodar de novo com o tesseract para decidir",
    "EM_BRANCO_REAL": "sem recuperacao: documento em branco",
    "TEMPO_ESGOTADO": "rodar de novo so este documento, com mais tempo",
    "ERRO_DO_DIAGNOSTICO": "o proprio diagnostico falhou neste documento: ver erro_diagnostico",
}
EXT_COERENTE = {("doc", "ole"), ("xls", "ole"), ("ppt", "ole"), ("htm", "html"), ("txt", "texto")}


# ----------------------------------------------------------------- utilidades

def txt(v: Any) -> str:
    if v is None:
        return ""
    try:
        import math
        if isinstance(v, float) and math.isnan(v):
            return ""
    except Exception:
        pass
    s = str(v)
    return "" if s in ("nan", "NaT", "None", "<NA>") else s


def sha256_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def agora_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def num(x: float, casas: int = 1) -> str:
    return f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def inteiro(x: int) -> str:
    return f"{x:,}".replace(",", ".")


def curto(e: BaseException) -> str:
    return f"{type(e).__name__}:{str(e)[:90]}".replace("\n", " ").replace(";", ",")


BARRA_ATIVA = [True]


class Barra:
    """Uma barra unica, atualizada no lugar (stderr)."""

    def __init__(self, total: int, rotulo: str):
        self.total, self.rotulo, self.t0 = max(total, 1), rotulo, time.time()

    def mostra(self, feitos: int, extra: str = "") -> None:
        if not BARRA_ATIVA[0]:
            return
        p = feitos / self.total
        n = int(p * 20)
        seg = int(time.time() - self.t0)
        sys.stderr.write(f"\r[{'#' * n}{'.' * (20 - n)}] {int(p * 100):3d}%  {self.rotulo}: {feitos} de {self.total}"
                         f"  {seg // 60}:{seg % 60:02d}  {extra[:30]:<30}")
        sys.stderr.flush()

    def fim(self) -> None:
        if not BARRA_ATIVA[0]:
            return
        self.mostra(self.total, "concluido")
        sys.stderr.write("\n")
        sys.stderr.flush()


# ----------------------------------------------------------------- leitura das publicacoes

def ler_publicacao(raiz: Path, pasta: str, colunas: list[str]) -> tuple[list[dict], dict]:
    """Documentos (sem a coluna texto) de uma publicacao do CD04, conferida pelo sha256 do manifesto."""
    import pyarrow.parquet as pq
    base = raiz / pasta
    man_p, doc_p = base / "cd04_manifesto.json", base / "cd04_documentos.parquet"
    if not man_p.is_file() or not doc_p.is_file():
        raise FileNotFoundError(f"publicacao incompleta: {pasta}")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    sha = sha256_arquivo(doc_p)
    if man.get("outputs_sha256", {}).get("cd04_documentos.parquet") != sha:
        raise RuntimeError(f"{pasta}/cd04_documentos.parquet difere do sha256 do manifesto")
    existentes = pq.read_schema(str(doc_p)).names
    faltam = [c for c in colunas if c not in existentes]
    if faltam:
        raise RuntimeError(f"{pasta}/cd04_documentos.parquet sem as colunas {faltam}")
    tab = pq.read_table(str(doc_p), columns=colunas)
    return tab.to_pylist(), {f"{pasta}/cd04_manifesto.json": sha256_arquivo(man_p),
                             f"{pasta}/cd04_documentos.parquet": sha}


def selecionar(raiz: Path) -> tuple[list[dict], dict, dict]:
    """Documentos ERRO e VAZIO da cd04_v3, com a classe final da cd04_v4. Para se os conjuntos nao baterem."""
    v3, ins3 = ler_publicacao(raiz, PUB_EXTRAIR, COLUNAS_META)
    v4, ins4 = ler_publicacao(raiz, PUB_FINAL, ["id", "classe_extracao"])
    sel3 = {int(r["id"]): r for r in v3 if txt(r["classe_extracao"]) in CLASSES}
    cl4 = {int(r["id"]): txt(r["classe_extracao"]) for r in v4}
    sel4 = {i for i, c in cl4.items() if c in CLASSES}
    if set(sel3) != sel4:
        raise RuntimeError(f"ERRO/VAZIO diferem entre cd04_v3 ({len(sel3)}) e cd04_v4 ({len(sel4)}): "
                           f"so na v3 {sorted(set(sel3) - sel4)[:10]}, so na v4 {sorted(sel4 - set(sel3))[:10]}")
    docs = []
    for i in sorted(sel3):
        r = dict(sel3[i])
        r["classe_v4"] = cl4[i]
        docs.append(r)
    contagem = {"documentos_v3": len(v3), "documentos_v4": len(v4),
                "por_classe": dict(sorted(Counter(txt(r["classe_extracao"]) for r in docs).items()))}
    return docs, {**ins3, **ins4}, contagem


# ----------------------------------------------------------------- tipo real e outros formatos

def tipo_real(caminho: Path) -> str:
    with caminho.open("rb") as f:
        cab = f.read(2048)
    if not cab:
        return "vazio_0_bytes"
    if b"%PDF-" in cab[:1024]:
        return "pdf"
    if cab.startswith(b"PK\x03\x04"):
        try:
            with zipfile.ZipFile(caminho) as z:
                nomes = set(z.namelist())
        except Exception:
            return "zip_corrompido"
        if "word/document.xml" in nomes:
            return "docx"
        if "xl/workbook.xml" in nomes:
            return "xlsx"
        if "ppt/presentation.xml" in nomes:
            return "pptx"
        if "content.xml" in nomes and "mimetype" in nomes:
            return "odf"
        return "zip"
    if cab.startswith(b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1"):
        return "ole"
    if cab.startswith(b"{\\rtf"):
        return "rtf"
    ini = cab.lstrip(b"\xef\xbb\xbf \t\r\n").lower()
    if ini.startswith(b"<!doctype html") or ini.startswith(b"<html"):
        return "html"
    if ini.startswith(b"<?xml"):
        return "xml"
    try:
        s = cab.decode("utf-8")
    except UnicodeDecodeError:
        s = cab.decode("latin-1")
    imprimiveis = sum(1 for c in s if c.isprintable() or c in "\r\n\t")
    return "texto" if imprimiveis / len(s) >= 0.95 else "desconhecido"


def _sem_tags(x: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", " ", x))


def chars_outro_formato(caminho: Path, tipo: str) -> int:
    """Caracteres nao brancos legiveis num formato que nao e PDF. O texto nao sai daqui."""
    def conta(s: str) -> int:
        return sum(1 for c in s if not c.isspace())
    try:
        if tipo in ("docx", "xlsx", "pptx", "odf"):
            alvo = {"docx": r"^word/document\.xml$", "xlsx": r"^xl/sharedStrings\.xml$",
                    "pptx": r"^ppt/slides/slide\d+\.xml$", "odf": r"^content\.xml$"}[tipo]
            total = 0
            with zipfile.ZipFile(caminho) as z:
                for n in z.namelist():
                    if re.match(alvo, n):
                        total += conta(_sem_tags(z.read(n).decode("utf-8", "replace")))
            return total
        bruto = caminho.read_bytes()
        try:
            s = bruto.decode("utf-8")
        except UnicodeDecodeError:
            s = bruto.decode("latin-1")
        if tipo in ("html", "xml"):
            s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", s)
            return conta(_sem_tags(s))
        if tipo == "rtf":
            return conta(re.sub(r"\\[a-z]+-?\d* ?|[{}]", "", s))
        if tipo == "texto":
            return conta(s)
    except Exception:
        return -1
    return 0


def varredura_pdf(caminho: Path) -> dict:
    """Cabecalho, %%EOF no fim e /Encrypt no corpo, lendo os bytes."""
    tam = caminho.stat().st_size
    with caminho.open("rb") as f:
        cab = f.read(1024)
        f.seek(max(0, tam - 2048))
        fim = f.read()
    m = re.search(rb"%PDF-(\d\.\d)", cab)
    tem_encrypt = False
    with caminho.open("rb") as f:
        resto = b""
        for bloco in iter(lambda: f.read(1 << 20), b""):
            if b"/Encrypt" in resto + bloco:
                tem_encrypt = True
                break
            resto = bloco[-16:]
    return {"pdf_cabecalho": m.group(1).decode() if m else "", "pdf_tem_eof": b"%%EOF" in fim,
            "pdf_tem_encrypt": tem_encrypt}


# ----------------------------------------------------------------- PDF: pdfium, pypdf, tinta e OCR

def sondar_pdfium(caminho: Path, tinta: bool = True) -> dict:
    import numpy as np
    import pypdfium2 as pdfium
    import pypdfium2.raw as c
    tipos = {c.FPDF_PAGEOBJ_TEXT: "obj_texto", c.FPDF_PAGEOBJ_PATH: "obj_caminho", c.FPDF_PAGEOBJ_IMAGE: "obj_imagem",
             c.FPDF_PAGEOBJ_SHADING: "obj_sombreamento", c.FPDF_PAGEOBJ_FORM: "obj_forma"}
    r = {"pdfium_abre": False, "pdfium_erro": "", "pdfium_paginas": 0, "pdfium_chars": 0,
         "pdfium_paginas_com_texto": 0, **{v: 0 for v in tipos.values()},
         "paginas_renderizadas": 0, "paginas_com_tinta": 0, "tinta_max": 0.0, "_tinta_por_pagina": []}
    try:
        pdf = pdfium.PdfDocument(str(caminho))
    except Exception as e:
        r["pdfium_erro"] = curto(e)
        return r
    try:
        r["pdfium_abre"] = True
        r["pdfium_paginas"] = len(pdf)
        for i in range(len(pdf)):
            pg = pdf[i]
            try:
                tp = pg.get_textpage()
                n = sum(1 for ch in tp.get_text_range() if not ch.isspace())
                tp.close()
                r["pdfium_chars"] += n
                r["pdfium_paginas_com_texto"] += int(n >= MIN_CHARS)
                for ob in pg.get_objects(max_depth=2):
                    if ob.type in tipos:
                        r[tipos[ob.type]] += 1
                if tinta and i < MAX_PAGINAS_TINTA:
                    img = pg.render(scale=DPI_TINTA / 72).to_pil().convert("L")
                    a = np.asarray(img)
                    f = float((a < ESCURO).mean()) if a.size else 0.0
                    r["paginas_renderizadas"] += 1
                    r["paginas_com_tinta"] += int(f >= LIMIAR_TINTA)
                    r["tinta_max"] = max(r["tinta_max"], round(f, 6))
                    r["_tinta_por_pagina"].append((f, i))
            finally:
                pg.close()
    except Exception as e:
        r["pdfium_erro"] = "durante a leitura: " + curto(e)
    finally:
        pdf.close()
    return r


def sondar_pypdf(caminho: Path) -> dict:
    import pypdf
    import logging
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    r = {"pypdf_abre": False, "pypdf_erro": "", "pypdf_cifrado": False, "pypdf_decifra_sem_senha": False,
         "pypdf_paginas": 0, "pypdf_chars": 0, "pypdf_paginas_com_texto": 0, "campos_formulario": 0,
         "campos_com_valor": 0, "anotacoes_com_texto": 0}
    try:
        leitor = pypdf.PdfReader(str(caminho), strict=False)
        if leitor.is_encrypted:
            r["pypdf_cifrado"] = True
            try:
                r["pypdf_decifra_sem_senha"] = bool(leitor.decrypt(""))
            except Exception:
                r["pypdf_decifra_sem_senha"] = False
            if not r["pypdf_decifra_sem_senha"]:
                r["pypdf_erro"] = "cifrado com senha"
                return r
        paginas = leitor.pages
        r["pypdf_paginas"] = len(paginas)
        r["pypdf_abre"] = True
    except Exception as e:
        r["pypdf_erro"] = curto(e)
        return r
    for pg in paginas:
        try:
            n = sum(1 for ch in (pg.extract_text() or "") if not ch.isspace())
        except Exception:
            n = 0
        r["pypdf_chars"] += n
        r["pypdf_paginas_com_texto"] += int(n >= MIN_CHARS)
        try:
            for a in pg.get("/Annots") or []:
                o = a.get_object()
                if txt(o.get("/Contents")).strip():
                    r["anotacoes_com_texto"] += 1
        except Exception:
            pass
    try:
        campos = leitor.get_fields() or {}
        r["campos_formulario"] = len(campos)
        r["campos_com_valor"] = sum(1 for v in campos.values() if txt((v or {}).get("/V")).strip())
    except Exception:
        pass
    return r


def tesseract_disponivel() -> bool:
    exe = shutil.which("tesseract")
    if not exe:
        return False
    try:
        out = subprocess.run([exe, "--list-langs"], capture_output=True, text=True, timeout=30)
        return OCR["idioma"] in (out.stdout + out.stderr).split()
    except Exception:
        return False


def confiancas_tsv(tsv: Path) -> list[float]:
    """Confianca de cada palavra do TSV do tesseract (linhas com conf >= 0 e texto). O texto nao e guardado."""
    out = []
    with tsv.open(encoding="utf-8", errors="replace") as f:
        for row in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            try:
                cf = float(row.get("conf") or -1)
            except ValueError:
                continue
            if cf >= 0 and txt(row.get("text")).strip():
                out.append(cf)
    return out


def ocr_teste(caminho: Path, paginas: list[int]) -> dict:
    """Palavras e confianca mediana do tesseract nas paginas dadas. O texto e descartado."""
    import pypdfium2 as pdfium
    palavras, confs = 0, []
    pdf = pdfium.PdfDocument(str(caminho))
    try:
        with tempfile.TemporaryDirectory() as td:
            for i in paginas:
                pg = pdf[i]
                try:
                    w, h = pg.get_size()
                    escala = OCR["dpi"] / 72
                    px = w * h * escala * escala
                    if px > OCR["max_pixels"]:
                        escala *= (OCR["max_pixels"] / px) ** 0.5
                    png = Path(td) / f"p{i}.png"
                    pg.render(scale=escala).to_pil().convert("L").save(png)
                finally:
                    pg.close()
                base = Path(td) / f"p{i}"
                subprocess.run(["tesseract", str(png), str(base), "--dpi", str(OCR["dpi"]), "-l", OCR["idioma"],
                                "--psm", str(OCR["psm"]), "tsv"], capture_output=True, timeout=240, check=True)
                tsv = base.with_suffix(".tsv")
                cs = confiancas_tsv(tsv)
                palavras += len(cs)
                confs += cs
                tsv.unlink()
                png.unlink()
    finally:
        pdf.close()
    return {"ocr_paginas": len(paginas), "ocr_palavras": palavras,
            "ocr_conf_mediana": round(statistics.median(confs), 1) if confs else None}


# ----------------------------------------------------------------- diagnostico de um documento

def sondar_documento(raiz: Path, d: dict, usar_ocr: bool) -> dict:
    """Tudo o que se mede de um documento. So numeros e mensagens curtas; nenhum texto do documento."""
    r: dict[str, Any] = {k: "" for k in CAMPOS}
    r.update({"id": int(d["id"]), "classe_v3": txt(d["classe_extracao"]), "motivo_v3": txt(d["motivo"]),
              "classe_v4": txt(d.get("classe_v4")), "categoria": txt(d["categoria"]), "tipo": txt(d["tipo"]),
              "especie": txt(d["especie"]), "data_entrega_local": txt(d["data_entrega_local"]),
              "data_referencia": txt(d["data_referencia"]), "fiis": txt(d["fiis"])})
    arq = txt(d["arquivo_original"])
    caminho = raiz / arq if arq else None
    r["extensao"] = caminho.suffix.lower().lstrip(".") if caminho else ""
    r["existe"] = bool(caminho and caminho.is_file())
    if not r["existe"]:
        r["sha256_confere"] = False
        return r
    r["bytes"] = caminho.stat().st_size
    r["sha256_confere"] = sha256_arquivo(caminho) == txt(d["sha256_original"])
    if not r["sha256_confere"]:
        return r
    r["tipo_real"] = tipo_real(caminho)
    if r["tipo_real"] != "pdf":
        r["outro_formato_chars"] = chars_outro_formato(caminho, r["tipo_real"])
        return r
    r.update(varredura_pdf(caminho))
    r.update(sondar_pypdf(caminho))
    pf = sondar_pdfium(caminho)
    tinta = sorted(pf.pop("_tinta_por_pagina"), reverse=True)
    r.update(pf)
    r["ocr"] = "NAO_PRECISA"
    sem_texto = r["pdfium_chars"] < MIN_CHARS and r["pypdf_chars"] < MIN_CHARS
    if r["pdfium_abre"] and sem_texto and r["paginas_com_tinta"] > 0:
        if usar_ocr:
            alvo = sorted(i for f, i in tinta[:OCR["paginas"]] if f >= LIMIAR_TINTA)
            try:
                r.update(ocr_teste(caminho, alvo))
                r["ocr"] = "FEITO"
            except Exception as e:
                r["ocr"] = "ERRO:" + curto(e)
        else:
            r["ocr"] = "SEM_OCR"
    return r


def diagnosticar(r: dict) -> str:
    """Rotulo descritivo, por regras fixas e nesta ordem."""
    if not r["existe"]:
        return "ORIGINAL_AUSENTE"
    if not r["sha256_confere"]:
        return "SHA256_DIVERGENTE"
    if r["tipo_real"] != "pdf":
        return "OUTRO_FORMATO_COM_TEXTO" if int(r["outro_formato_chars"] or 0) >= MIN_CHARS \
            else "OUTRO_FORMATO_SEM_TEXTO_LIDO"
    pdfium_txt = r["pdfium_abre"] and int(r["pdfium_chars"]) >= MIN_CHARS
    if r["extensao"] != "pdf" and (pdfium_txt or int(r["pypdf_paginas_com_texto"] or 0) > 0):
        return "PDF_COM_EXTENSAO_ERRADA"
    if r["classe_v3"] == "ERRO" and pdfium_txt:
        return "ABRE_AGORA_COM_TEXTO"
    if not r["pdfium_abre"]:
        if r["pypdf_cifrado"] and not r["pypdf_decifra_sem_senha"]:
            return "PDF_PROTEGIDO"
        if int(r["pypdf_paginas_com_texto"] or 0) > 0:
            return "PDF_LIDO_PELO_PYPDF"
        return "PDF_CORROMPIDO"
    if int(r["pdfium_paginas"]) == 0:
        return "PDF_SEM_PAGINAS"
    if int(r["campos_com_valor"] or 0) > 0 or int(r["anotacoes_com_texto"] or 0) > 0:
        return "TEXTO_EM_FORMULARIO_OU_ANOTACAO"
    if int(r["pypdf_paginas_com_texto"] or 0) > 0:
        return "PDF_LIDO_PELO_PYPDF"
    if int(r["paginas_com_tinta"] or 0) > 0:
        if r["ocr"] == "FEITO":
            return "TINTA_SEM_TEXTO_OCR_LE" if int(r["ocr_palavras"] or 0) >= MIN_PALAVRAS_OCR \
                else "TINTA_SEM_TEXTO_OCR_NAO_LE"
        return "TINTA_SEM_TEXTO_SEM_OCR"
    return "EM_BRANCO_REAL"


def _filho(fila, func, args):
    try:
        fila.put(("ok", func(*args)))
    except BaseException as e:  # noqa: BLE001
        fila.put(("erro", curto(e)))


def com_tempo_limite(func: Callable, args: tuple, limite: float) -> tuple[str, Any]:
    """Roda func num processo filho; ("ok", resultado), ("erro", msg) ou ("tempo", None)."""
    ctx = mp.get_context("fork")
    fila = ctx.Queue()
    p = ctx.Process(target=_filho, args=(fila, func, args), daemon=True)
    p.start()
    t0 = time.time()
    while time.time() - t0 < limite:
        try:
            res = fila.get(timeout=0.2)
            p.join(5)
            return res
        except Exception:
            if not p.is_alive() and fila.empty():
                return ("erro", f"processo filho terminou sem resposta (codigo {p.exitcode})")
    p.terminate()
    p.join(5)
    return ("tempo", None)


def rodar(raiz: Path, docs: list[dict], usar_ocr: bool, limite: float = TEMPO_LIMITE,
          sondar: Callable = sondar_documento) -> list[dict]:
    barra = Barra(len(docs), "documentos")
    linhas = []
    for k, d in enumerate(docs):
        barra.mostra(k, f"id {d['id']}")
        t0 = time.time()
        st, res = com_tempo_limite(sondar, (raiz, d, usar_ocr), limite)
        if st == "ok":
            r = res
            r["diagnostico"] = diagnosticar(r)
        else:                                                    # nada e inventado: so a falha fica registrada
            r = {k2: "" for k2 in CAMPOS}
            r.update({"id": int(d["id"]), "classe_v3": txt(d["classe_extracao"]), "motivo_v3": txt(d["motivo"]),
                      "classe_v4": txt(d.get("classe_v4")), "categoria": txt(d["categoria"]), "tipo": txt(d["tipo"]),
                      "especie": txt(d["especie"]), "data_entrega_local": txt(d["data_entrega_local"]),
                      "data_referencia": txt(d["data_referencia"]), "fiis": txt(d["fiis"]),
                      "erro_diagnostico": res if st == "erro" else f"mais de {limite:g} s",
                      "diagnostico": "TEMPO_ESGOTADO" if st == "tempo" else "ERRO_DO_DIAGNOSTICO"})
        r["tempo_s"] = round(time.time() - t0, 2)
        r["caminho_de_recuperacao"] = RECUPERACAO[r["diagnostico"]]
        linhas.append(r)
    barra.fim()
    return linhas


# ----------------------------------------------------------------- resumo e gravacao

def resumo(linhas: list[dict], contagem: dict, usar_ocr: bool, ocr_ok: bool) -> str:
    L = [f"CD04 - diagnostico dos documentos ERRO e VAZIO {VERSAO} (so leitura; nenhum texto de documento sai daqui)",
         f"Publicacoes: {PUB_EXTRAIR} ({inteiro(contagem['documentos_v3'])} documentos) e {PUB_FINAL} "
         f"({inteiro(contagem['documentos_v4'])}), conferidas pelos manifestos",
         "Documentos diagnosticados: " + ", ".join(f"{k} {v}" for k, v in contagem["por_classe"].items())
         + f" (total {len(linhas)}); os mesmos nas duas publicacoes",
         f"OCR de teste: {'tesseract ' + OCR['idioma'] if usar_ocr and ocr_ok else 'nao feito'}"
         f" | tinta: pixel < {ESCURO} a {DPI_TINTA} dpi, pagina com tinta se >= {num(LIMIAR_TINTA, 3)}", ""]
    L.append("Motivo do ERRO na cd04_v3:")
    for m, n in Counter(re.sub(r":.*", "", r["motivo_v3"]) or "(VAZIO)" for r in linhas).most_common():
        L.append(f"  {m}: {n}")
    L += ["", "Diagnostico (classe da cd04_v3 entre parenteses) e caminho de recuperacao:"]
    por = Counter(r["diagnostico"] for r in linhas)
    for dg, n in por.most_common():
        cls = Counter(r["classe_v3"] for r in linhas if r["diagnostico"] == dg)
        L.append(f"  {dg}: {n} ({', '.join(f'{k} {v}' for k, v in sorted(cls.items()))}) -> {RECUPERACAO[dg]}")
    tr = Counter(r["tipo_real"] or "nao lido" for r in linhas)
    L += ["", "Tipo real pelo conteudo: " + ", ".join(f"{k} {v}" for k, v in tr.most_common())]
    ext = Counter((r["extensao"] or "-", r["tipo_real"]) for r in linhas if r["tipo_real"]
                  and r["extensao"] != r["tipo_real"] and (r["extensao"], r["tipo_real"]) not in EXT_COERENTE)
    if ext:
        L.append("  extensao diferente do conteudo: " + ", ".join(f".{a} com {b} {n}" for (a, b), n in ext.items()))
    L += ["", "Categoria do documento no FNET:"]
    for (cat, tp), n in Counter((r["categoria"] or "-", r["tipo"] or "-") for r in linhas).most_common():
        L.append(f"  {cat} / {tp}: {n}")
    fiis = Counter(f for r in linhas for f in set(RE_FII.findall(r["fiis"])))
    anos = sorted(r["data_entrega_local"][:4] for r in linhas if r["data_entrega_local"][:4].isdigit())
    L += ["", f"FIIs afetados: {len(fiis)}" + (f"; mais documentos num FII: {fiis.most_common(1)[0][1]}" if fiis else "")
          + (f" | anos de entrega: {anos[0]} a {anos[-1]}" if anos else "")]
    recuperaveis = sum(n for dg, n in por.items() if dg in ("OUTRO_FORMATO_COM_TEXTO", "PDF_COM_EXTENSAO_ERRADA",
                       "ABRE_AGORA_COM_TEXTO", "PDF_LIDO_PELO_PYPDF", "TEXTO_EM_FORMULARIO_OU_ANOTACAO",
                       "TINTA_SEM_TEXTO_OCR_LE"))
    L += [f"Com caminho de recuperacao (estimativa deste diagnostico): {recuperaveis} de {len(linhas)}",
          "Nada foi alterado no CD04 nem em data/."]
    return "\n".join(L) + "\n"


def csv_bytes(linhas: list[dict]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=CAMPOS, lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    for r in sorted(linhas, key=lambda x: x["id"]):
        w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in CAMPOS})
    return buf.getvalue().encode("utf-8")


def gravar(saida: Path, linhas: list[dict], texto_resumo: str, insumos: dict, contagem: dict,
           usar_ocr: bool, ocr_ok: bool) -> dict:
    if saida.exists():
        raise FileExistsError(f"a pasta de saida ja existe: {saida}")
    tmp = saida.with_name(saida.name + ".tmp")
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    arquivos = {"cd04_diag_erro_vazio.csv": csv_bytes(linhas),
                "cd04_diag_erro_vazio_resumo.txt": texto_resumo.encode("utf-8")}
    for n, b in arquivos.items():
        (tmp / n).write_bytes(b)
    man = {"etapa": "CD04 - diagnostico ERRO e VAZIO (so leitura)", "versao": VERSAO, "gerado_utc": agora_utc(),
           "script": {"caminho": str(Path(__file__).resolve()), "sha256": sha256_arquivo(Path(__file__))},
           "inputs_sha256": insumos,
           "parametros": {"classes": list(CLASSES), "min_chars": MIN_CHARS, "dpi_tinta": DPI_TINTA,
                          "limiar_tinta": LIMIAR_TINTA, "escuro": ESCURO, "max_paginas_tinta": MAX_PAGINAS_TINTA,
                          "ocr": OCR, "min_palavras_ocr": MIN_PALAVRAS_OCR, "tempo_limite_s": TEMPO_LIMITE,
                          "ocr_usado": bool(usar_ocr and ocr_ok)},
           "contagens": {**contagem, "por_diagnostico": dict(Counter(r["diagnostico"] for r in linhas))},
           "outputs_sha256": {n: hashlib.sha256(b).hexdigest() for n, b in arquivos.items()},
           "texto_de_documento": "nenhum"}
    (tmp / "cd04_diag_erro_vazio_manifesto.json").write_text(json.dumps(man, ensure_ascii=False, indent=1),
                                                             encoding="utf-8")
    tmp.rename(saida)
    return man


def executar(a: argparse.Namespace) -> int:
    raiz = Path(a.root).resolve()
    try:
        docs, insumos, contagem = selecionar(raiz)
    except Exception as e:
        print("PARE:", e)
        return 2
    ocr_ok = tesseract_disponivel()
    usar_ocr = not a.sem_ocr
    if usar_ocr and not ocr_ok:
        print(f"Aviso: tesseract com '{OCR['idioma']}' nao encontrado; o OCR de teste nao sera feito.")
    saida = None
    if a.write:
        if not a.saida:
            print("PARE: --write pede --saida <pasta nova>.")
            return 2
        saida = Path(a.saida)
        if saida.exists():
            print(f"PARE: a pasta de saida ja existe: {saida}")
            return 2
    linhas = rodar(raiz, docs, usar_ocr and ocr_ok)
    texto = resumo(linhas, contagem, usar_ocr, ocr_ok)
    print(texto, end="")
    if not a.write:
        print("PREVIA: nada foi gravado.")
        return 0
    man = gravar(saida, linhas, texto, insumos, contagem, usar_ocr, ocr_ok)
    print(f"Gravado em {saida} (manifesto: {len(man['outputs_sha256'])} arquivos + manifesto).")
    return 0


# ----------------------------------------------------------------- self-test

def montar_pdf(objetos: list[bytes]) -> bytes:
    """PDF minimo com xref correta. objetos[0] e o catalogo (objeto 1)."""
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offs = []
    for k, ob in enumerate(objetos, 1):
        offs.append(len(out))
        out += f"{k} 0 obj\n".encode() + ob + b"\nendobj\n"
    x = len(out)
    out += f"xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n".encode()
    for o in offs:
        out += f"{o:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{x}\n%%EOF\n".encode()
    return bytes(out)


def stream(conteudo: bytes, extra: bytes = b"") -> bytes:
    return b"<< /Length " + str(len(conteudo)).encode() + extra + b" >>\nstream\n" + conteudo + b"\nendstream"


def pdf_pagina(conteudo: bytes, recursos: bytes = b"<< >>", extra_pagina: bytes = b"",
               extra_catalogo: bytes = b"", objetos_extra: list[bytes] | None = None) -> bytes:
    obs = [b"<< /Type /Catalog /Pages 2 0 R" + extra_catalogo + b" >>",
           b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
           b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources " + recursos +
           b" /Contents 4 0 R" + extra_pagina + b" >>",
           stream(conteudo)]
    return montar_pdf(obs + (objetos_extra or []))


def pdf_texto(frase: str) -> bytes:
    linhas = b"".join(f"BT /F1 12 Tf 60 {780 - 16 * k} Td ({frase}) Tj ET\n".encode("latin-1") for k in range(8))
    return pdf_pagina(linhas, b"<< /Font << /F1 5 0 R >> >>",
                      objetos_extra=[b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"])


def pdf_desenho_de_letras(linhas: list[str]) -> bytes:
    """Letras desenhadas com retangulos (caminhos), sem objeto de texto nem de imagem."""
    from PIL import Image, ImageDraw, ImageFont
    try:
        fonte = ImageFont.load_default(size=44)
    except Exception:
        fonte = ImageFont.load_default()
    img = Image.new("L", (1100, 70 * len(linhas)), 255)
    desenho = ImageDraw.Draw(img)
    for k, frase in enumerate(linhas):
        desenho.text((10, 5 + 70 * k), frase, fill=0, font=fonte)
    px = img.load()
    partes = []
    for y in range(img.height):
        x = 0
        while x < img.width:
            if px[x, y] < 128:
                x0 = x
                while x < img.width and px[x, y] < 128:
                    x += 1
                partes.append(f"{40 + x0 * 0.5:.2f} {700 - y * 0.5:.2f} {(x - x0) * 0.5:.2f} 0.5 re\n")
            x += 1
    return pdf_pagina(("0 g\n" + "".join(partes) + "f\n").encode())


def pdf_formulario(valor: str) -> bytes:
    campo = (b"<< /FT /Tx /T (nome) /V (" + valor.encode("latin-1") + b") /Type /Annot /Subtype /Widget "
             b"/Rect [50 700 300 720] /P 3 0 R >>")
    vazio = b"<< /FT /Tx /T (outro) /V () /Type /Annot /Subtype /Widget /Rect [50 600 300 620] /P 3 0 R >>"
    return pdf_pagina(b"", extra_pagina=b" /Annots [5 0 R 6 0 R]",
                      extra_catalogo=b" /AcroForm << /Fields [5 0 R 6 0 R] >>", objetos_extra=[campo, vazio])


def pdf_cifrado() -> bytes:
    import pypdf
    w = pypdf.PdfWriter()
    w.add_blank_page(200, 200)
    w.encrypt("senha-de-teste", algorithm="RC4-128")
    b = io.BytesIO()
    w.write(b)
    return b.getvalue()


def docx_bytes(frase: str) -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("word/document.xml", f"<w:document><w:body><w:p><w:r><w:t>{frase}</w:t></w:r></w:p>"
                                        f"</w:body></w:document>")
    return b.getvalue()


def montar_projeto(raiz: Path, segredo: str, mexer_manifesto: bool = False, divergir_v4: bool = False) -> dict:
    """Projeto falso com cd04_v3, cd04_v4 e originais. Devolve {id: diagnostico esperado}."""
    import pandas as pd
    bruto = raiz / "data/text_corpus/raw/fnet/documentos"
    bruto.mkdir(parents=True)
    casos = []   # (id, classe, motivo, extensao, bytes ou None, esperado, sha_certo)

    def caso(i, classe, motivo, ext, conteudo, esperado, sha_certo=True):
        casos.append((i, classe, motivo, ext, conteudo, esperado, sha_certo))
    caso(1, "OK", "", "pdf", pdf_texto(f"texto bom {segredo}"), None)
    caso(2, "ERRO", "ORIGINAL_AUSENTE", "pdf", None, "ORIGINAL_AUSENTE")
    caso(3, "ERRO", "SHA256_DIVERGENTE", "pdf", pdf_texto("outro"), "SHA256_DIVERGENTE", sha_certo=False)
    caso(4, "ERRO", "FORMATO_NAO_SUPORTADO:docx", "docx", docx_bytes(f"Fato relevante do fundo {segredo} " * 3),
         "OUTRO_FORMATO_COM_TEXTO")
    caso(5, "ERRO", "FORMATO_NAO_SUPORTADO:doc", "doc", b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1" + bytes(600),
         "OUTRO_FORMATO_SEM_TEXTO_LIDO")
    caso(6, "ERRO", "PDFIUM:PdfiumError:Failed to load document", "pdf", b"%PDF-1.4\n1 0 obj\n<< /Ty",
         "PDF_CORROMPIDO")
    caso(7, "ERRO", "PDFIUM:PdfiumError:Incorrect password", "pdf", pdf_cifrado(), "PDF_PROTEGIDO")
    caso(8, "ERRO", "FORMATO_NAO_SUPORTADO:htm", "pdf",
         f"<!DOCTYPE html><html><body><p>Comunicado ao mercado {segredo} sobre rendimentos</p>"
         f"<script>var x = 1;</script></body></html>".encode(), "OUTRO_FORMATO_COM_TEXTO")
    caso(9, "ERRO", "PDFIUM:PdfiumError:Failed to load page", "pdf", pdf_texto(f"agora abre {segredo}"),
         "ABRE_AGORA_COM_TEXTO")
    caso(10, "VAZIO", "", "pdf", pdf_pagina(b""), "EM_BRANCO_REAL")
    caso(11, "VAZIO", "", "pdf", pdf_desenho_de_letras(["FUNDO IMOBILIARIO PAGA RENDIMENTO MENSAL",
                                                        "AOS COTISTAS NO DIA QUINZE DESTE MES",
                                                        "CONFORME O REGULAMENTO DO FUNDO E A",
                                                        "DECISAO DO ADMINISTRADOR NESTA DATA"]),
         "TINTA_SEM_TEXTO_OCR_LE")
    caso(12, "VAZIO", "", "pdf", pdf_pagina(b"0 g 100 100 300 400 re f\n"), "TINTA_SEM_TEXTO_OCR_NAO_LE")
    caso(13, "VAZIO", "", "pdf", pdf_formulario(f"valor {segredo}"), "TEXTO_EM_FORMULARIO_OU_ANOTACAO")
    caso(14, "ERRO", "FORMATO_NAO_SUPORTADO:doc", "doc", pdf_texto(f"pdf disfarcado {segredo}"),
         "PDF_COM_EXTENSAO_ERRADA")
    linhas = []
    for i, classe, motivo, ext, conteudo, _, sha_certo in casos:
        arq = f"data/text_corpus/raw/fnet/documentos/{i}.{ext}"
        sha = ""
        if conteudo is not None:
            (raiz / arq).write_bytes(conteudo)
            sha = hashlib.sha256(conteudo).hexdigest() if sha_certo else "0" * 64
        linhas.append({"id": i, "classe_extracao": classe, "motivo": motivo, "formato": ext,
                       "bytes": len(conteudo) if conteudo else None, "n_paginas": 0, "arquivo_original": arq,
                       "sha256_original": sha, "categoria": "Comunicado ao Mercado" if i % 2 else "Fato Relevante",
                       "tipo": "Outros", "especie": "", "data_entrega_local": f"20{10 + i % 10}-05-01",
                       "data_referencia": "", "fiis": "['ABCD11']" if i % 3 else "['EFGH11', 'ABCD11']",
                       "texto": f"texto guardado {segredo}"})
    for pasta, mod in ((PUB_EXTRAIR, None), (PUB_FINAL, divergir_v4)):
        base = raiz / pasta
        base.mkdir(parents=True)
        df = pd.DataFrame(linhas)
        if mod:
            df.loc[df["id"] == 1, "classe_extracao"] = "ERRO"
        df.to_parquet(base / "cd04_documentos.parquet", index=False)
        sha = sha256_arquivo(base / "cd04_documentos.parquet")
        (base / "cd04_manifesto.json").write_text(json.dumps(
            {"outputs_sha256": {"cd04_documentos.parquet": ("f" * 64) if mexer_manifesto else sha}}))
    return {i: e for i, _, _, _, _, e, _ in casos if e}


def self_test() -> int:
    ok, falhas = [0], []

    def checa(cond: bool, nome: str) -> None:
        if cond:
            ok[0] += 1
        else:
            falhas.append(nome)
            print("FALHOU:", nome)
    segredo = "qzsegredo"

    def calado(ns: argparse.Namespace) -> int:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return executar(ns)
    ocr_ok = tesseract_disponivel()

    # 1. regras do diagnostico, ramo a ramo, com registros feitos a mao
    base = {k: "" for k in CAMPOS}
    base.update(existe=True, sha256_confere=True, tipo_real="pdf", extensao="pdf", classe_v3="ERRO",
                pdfium_abre=True, pdfium_chars=0, pdfium_paginas=1, pypdf_cifrado=False,
                pypdf_decifra_sem_senha=False, pypdf_paginas_com_texto=0, campos_com_valor=0, anotacoes_com_texto=0,
                paginas_com_tinta=0, ocr="NAO_PRECISA", ocr_palavras=0, outro_formato_chars=0)

    def d(**kw):
        r = dict(base)
        r.update(kw)
        return diagnosticar(r)
    checa(d(existe=False) == "ORIGINAL_AUSENTE", "regra: original ausente")
    checa(d(sha256_confere=False) == "SHA256_DIVERGENTE", "regra: sha divergente")
    checa(d(tipo_real="docx", outro_formato_chars=20) == "OUTRO_FORMATO_COM_TEXTO", "regra: outro formato, 20 chars")
    checa(d(tipo_real="docx", outro_formato_chars=19) == "OUTRO_FORMATO_SEM_TEXTO_LIDO", "regra: 19 chars")
    checa(d(tipo_real="ole", outro_formato_chars=-1) == "OUTRO_FORMATO_SEM_TEXTO_LIDO", "regra: leitura falhou")
    checa(d(extensao="doc", pdfium_chars=20) == "PDF_COM_EXTENSAO_ERRADA", "regra: extensao errada")
    checa(d(pdfium_chars=20) == "ABRE_AGORA_COM_TEXTO", "regra: abre agora")
    checa(d(classe_v3="VAZIO", pdfium_chars=20) == "EM_BRANCO_REAL", "regra: VAZIO com texto nao e 'abre agora'")
    checa(d(pdfium_abre=False, pypdf_cifrado=True) == "PDF_PROTEGIDO", "regra: protegido")
    checa(d(pdfium_abre=False, pypdf_cifrado=True, pypdf_decifra_sem_senha=True, pypdf_paginas_com_texto=1)
          == "PDF_LIDO_PELO_PYPDF", "regra: cifrado sem senha e lido pelo pypdf")
    checa(d(pdfium_abre=False, pypdf_paginas_com_texto=1) == "PDF_LIDO_PELO_PYPDF", "regra: pypdf le")
    checa(d(pdfium_abre=False) == "PDF_CORROMPIDO", "regra: corrompido")
    checa(d(pdfium_paginas=0) == "PDF_SEM_PAGINAS", "regra: sem paginas")
    checa(d(campos_com_valor=1) == "TEXTO_EM_FORMULARIO_OU_ANOTACAO", "regra: formulario")
    checa(d(anotacoes_com_texto=1) == "TEXTO_EM_FORMULARIO_OU_ANOTACAO", "regra: anotacao")
    checa(d(paginas_com_tinta=1, ocr="FEITO", ocr_palavras=20) == "TINTA_SEM_TEXTO_OCR_LE", "regra: OCR le (20)")
    checa(d(paginas_com_tinta=1, ocr="FEITO", ocr_palavras=19) == "TINTA_SEM_TEXTO_OCR_NAO_LE", "regra: OCR 19")
    checa(d(paginas_com_tinta=1, ocr="SEM_OCR") == "TINTA_SEM_TEXTO_SEM_OCR", "regra: sem OCR")
    checa(d() == "EM_BRANCO_REAL", "regra: em branco")
    checa(set(RECUPERACAO) >= {d(existe=False), d(), d(pdfium_abre=False)}, "todo diagnostico tem recuperacao")

    # 2. tipo real e contagem de outros formatos
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        amostras = {"a.pdf": b"%PDF-1.7\n...", "b.docx": docx_bytes("ola mundo"), "c.doc": b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1" + bytes(10),
                    "d.htm": b"\xef\xbb\xbf  <HTML><body>x</body></html>", "e.xml": b"<?xml version='1.0'?><a/>",
                    "f.rtf": b"{\\rtf1 ola}", "g.txt": "texto simples com acentuacao".encode(), "h.bin": bytes(range(256)) * 4,
                    "i.pdf": b"", "j.zip": b"PK\x03\x04quebrado"}
        esperado = {"a.pdf": "pdf", "b.docx": "docx", "c.doc": "ole", "d.htm": "html", "e.xml": "xml", "f.rtf": "rtf",
                    "g.txt": "texto", "h.bin": "desconhecido", "i.pdf": "vazio_0_bytes", "j.zip": "zip_corrompido"}
        for n, b in amostras.items():
            (t / n).write_bytes(b)
        tipos = {n: tipo_real(t / n) for n in amostras}
        checa(tipos == esperado, f"tipo real pelo conteudo: {tipos}")
        checa(chars_outro_formato(t / "b.docx", "docx") == 8, "docx: conta so o texto de w:t")
        (t / "s.html").write_bytes(b"<html><script>var abc=1;</script><p>ab &amp; cd</p></html>")
        checa(chars_outro_formato(t / "s.html", "html") == 5, "html: tira script e tags, desfaz entidades")
        v = t / "v.pdf"
        v.write_bytes(pdf_cifrado())
        vp = varredura_pdf(v)
        checa(vp["pdf_tem_encrypt"] and vp["pdf_tem_eof"] and vp["pdf_cabecalho"] != "", "varredura: cifrado e EOF")
        v.write_bytes(b"%PDF-1.4\nsem fim")
        vp = varredura_pdf(v)
        checa(vp["pdf_cabecalho"] == "1.4" and not vp["pdf_tem_eof"] and not vp["pdf_tem_encrypt"], "varredura: truncado")
        # /Encrypt partido entre dois blocos de 1 MiB
        v.write_bytes(b"%PDF-1.4\n" + b"x" * ((1 << 20) - 12) + b"/Encrypt 5 0 R\n%%EOF\n")
        checa(varredura_pdf(v)["pdf_tem_encrypt"], "varredura: /Encrypt entre blocos")

    with tempfile.TemporaryDirectory() as td:
        t = Path(td) / "t.tsv"
        t.write_text("level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
                     "1\t1\t0\t0\t0\t0\t0\t0\t9\t9\t-1\t\n5\t1\t1\t1\t1\t1\t0\t0\t9\t9\t91.5\tfundo\n"
                     "5\t1\t1\t1\t1\t2\t0\t0\t9\t9\t-1\tx\n5\t1\t1\t1\t1\t3\t0\t0\t9\t9\t40\t \n"
                     "5\t1\t1\t1\t1\t4\t0\t0\t9\t9\t0\tde\n", encoding="utf-8")
        checa(confiancas_tsv(t) == [91.5, 0.0], "TSV: so palavras com texto e conf >= 0")

    # 3. tempo limite e erro no processo filho
    st, _ = com_tempo_limite(time.sleep, (5,), 1.0)
    checa(st == "tempo", "tempo limite interrompe o filho")
    st, msg = com_tempo_limite(int, ("abc",), 10)
    checa(st == "erro" and "ValueError" in msg, "erro no filho volta como mensagem")
    st, res = com_tempo_limite(sum, ([1, 2],), 10)
    checa(st == "ok" and res == 3, "resultado do filho volta")

    # 4. projeto falso de ponta a ponta
    with tempfile.TemporaryDirectory() as td:
        raiz = Path(td) / "proj"
        esperado = montar_projeto(raiz, segredo)
        docs, insumos, contagem = selecionar(raiz)
        checa([x["id"] for x in docs] == sorted(esperado), "selecao: so ERRO e VAZIO, em ordem")
        checa(contagem["por_classe"] == {"ERRO": 9, "VAZIO": 4}, f"contagem por classe: {contagem['por_classe']}")
        checa(len(insumos) == 4, "insumos: manifestos e parquets das duas publicacoes")
        linhas = rodar(raiz, docs, ocr_ok)
        got = {r["id"]: r["diagnostico"] for r in linhas}
        for i, e in esperado.items():
            if e.startswith("TINTA_") and not ocr_ok:
                e = "TINTA_SEM_TEXTO_SEM_OCR"
            checa(got.get(i) == e, f"documento {i}: esperado {e}, obtido {got.get(i)}")
        por_id = {r["id"]: r for r in linhas}
        checa(por_id[11]["obj_texto"] == 0 and por_id[11]["obj_imagem"] == 0 and por_id[11]["obj_caminho"] > 0,
              "desenho de letras: so caminhos, sem texto nem imagem")
        checa(por_id[12]["paginas_com_tinta"] == 1 and por_id[10]["paginas_com_tinta"] == 0, "tinta: retangulo x branco")
        if ocr_ok:
            checa(por_id[11]["ocr"] == "FEITO" and por_id[11]["ocr_palavras"] >= MIN_PALAVRAS_OCR,
                  f"OCR le as letras desenhadas: {por_id[11]['ocr_palavras']} palavras")
            checa(por_id[12]["ocr"] == "FEITO" and por_id[12]["ocr_palavras"] < MIN_PALAVRAS_OCR, "OCR no retangulo")
        else:
            print("Aviso: tesseract com 'por' ausente; verificacoes do OCR puladas (2).")
        checa(por_id[10]["ocr"] == "NAO_PRECISA" and por_id[9]["ocr"] == "NAO_PRECISA", "OCR so quando ha tinta sem texto")
        checa(por_id[7]["pypdf_cifrado"] is True and por_id[7]["pdfium_abre"] is False, "cifrado: pdfium nao abre")
        checa(por_id[13]["campos_formulario"] == 2 and por_id[13]["campos_com_valor"] == 1,
              "formulario: 2 campos, 1 com valor")
        checa(por_id[14]["extensao"] == "doc" and por_id[14]["tipo_real"] == "pdf", "extensao x conteudo")
        texto = resumo(linhas, contagem, True, ocr_ok)
        checa("FIIs afetados: 2; mais documentos num FII: 13 | anos de entrega: 2010 a 2019" in texto,
              "resumo: FIIs (pelo codigo) e anos")
        checa("extensao diferente do conteudo" in texto and ".doc com pdf 1" in texto, "resumo: extensoes")
        checa("Motivo do ERRO na cd04_v3:" in texto and "PDFIUM: 3" in texto, "resumo: motivos agrupados")
        # previa nao grava; gravacao numa pasta nova; nenhum texto
        rc = calado(argparse.Namespace(root=str(raiz), write=False, saida=None, sem_ocr=True))
        checa(rc == 0 and not (Path(td) / "saida").exists(), "previa nao grava")
        saida = Path(td) / "saida"
        rc = calado(argparse.Namespace(root=str(raiz), write=True, saida=str(saida), sem_ocr=not ocr_ok))
        arqs = sorted(p.name for p in saida.iterdir()) if saida.exists() else []
        checa(rc == 0 and arqs == ["cd04_diag_erro_vazio.csv", "cd04_diag_erro_vazio_manifesto.json",
                                   "cd04_diag_erro_vazio_resumo.txt"], f"gravacao: {arqs}")
        if arqs:
            man = json.loads((saida / "cd04_diag_erro_vazio_manifesto.json").read_text())
            checa(all(hashlib.sha256((saida / n).read_bytes()).hexdigest() == s
                      for n, s in man["outputs_sha256"].items()), "manifesto confere as saidas")
            tudo = b"".join((saida / n).read_bytes() for n in arqs).lower()
            proibidos = [segredo, "rendimento", "cotistas", "fato relevante do fundo", "comunicado ao mercado qz",
                         "texto guardado", "valor qz"]
            checa(not any(p.encode() in tudo for p in proibidos), "nenhum texto de documento nas saidas")
            rows = list(csv.DictReader(io.StringIO((saida / "cd04_diag_erro_vazio.csv").read_text(encoding="utf-8"))))
            checa(len(rows) == 13 and list(rows[0].keys()) == CAMPOS, "CSV: 13 linhas e as colunas fixas")
            checa(not (saida.with_name("saida.tmp")).exists(), "sem pasta temporaria sobrando")
        rc = calado(argparse.Namespace(root=str(raiz), write=True, saida=str(saida), sem_ocr=True))
        checa(rc == 2, "pasta de saida existente: para")
        try:
            gravar(saida, linhas, texto, insumos, contagem, False, False)
            checa(False, "gravar nunca escreve sobre pasta existente")
        except FileExistsError:
            checa(True, "gravar nunca escreve sobre pasta existente")
        rc = calado(argparse.Namespace(root=str(raiz), write=True, saida=None, sem_ocr=True))
        checa(rc == 2, "--write sem --saida: para")
        # determinismo do CSV
        l2 = rodar(raiz, docs, False)
        l3 = rodar(raiz, docs, False)
        for x in l2 + l3:
            x["tempo_s"] = 0
        checa(csv_bytes(l2) == csv_bytes(l3), "CSV deterministico")
        # o CD04 e os originais nao mudam
        antes = {p: sha256_arquivo(p) for p in raiz.rglob("*") if p.is_file()}
        calado(argparse.Namespace(root=str(raiz), write=False, saida=None, sem_ocr=True))
        depois = {p: sha256_arquivo(p) for p in raiz.rglob("*") if p.is_file()}
        checa(antes == depois, "nada muda no projeto")
    with tempfile.TemporaryDirectory() as td:
        raiz = Path(td) / "proj"
        montar_projeto(raiz, segredo, mexer_manifesto=True)
        checa(calado(argparse.Namespace(root=str(raiz), write=False, saida=None, sem_ocr=True)) == 2,
              "manifesto que nao confere: para")
    with tempfile.TemporaryDirectory() as td:
        raiz = Path(td) / "proj"
        montar_projeto(raiz, segredo, divergir_v4=True)
        try:
            selecionar(raiz)
            checa(False, "v3 e v4 diferentes: para")
        except RuntimeError as e:
            checa("diferem entre cd04_v3" in str(e), "v3 e v4 diferentes: para")
    with tempfile.TemporaryDirectory() as td:
        checa(calado(argparse.Namespace(root=td, write=False, saida=None, sem_ocr=True)) == 2,
              "sem publicacao: para")
    # 5. documento que estoura o tempo vira TEMPO_ESGOTADO e o resto segue
    with tempfile.TemporaryDirectory() as td:
        raiz = Path(td) / "proj"
        montar_projeto(raiz, segredo)
        docs, _, _ = selecionar(raiz)

        def lento(rz, dd, uo):
            if int(dd["id"]) == 2:
                time.sleep(10)
            return sondar_documento(rz, dd, uo)
        ls = rodar(raiz, docs[:3], False, limite=2.0, sondar=lento)
        checa([x["diagnostico"] for x in ls] == ["TEMPO_ESGOTADO", "SHA256_DIVERGENTE", "OUTRO_FORMATO_COM_TEXTO"],
              f"tempo esgotado so no documento lento: {[x['diagnostico'] for x in ls]}")
        checa(ls[0]["existe"] == "" and ls[0]["erro_diagnostico"] == "mais de 2 s",
              "tempo esgotado: nada inventado sobre o documento")

        def quebra(rz, dd, uo):
            raise MemoryError("simulado")
        ls = rodar(raiz, docs[:1], False, limite=5.0, sondar=quebra)
        checa(ls[0]["diagnostico"] == "ERRO_DO_DIAGNOSTICO" and "MemoryError" in ls[0]["erro_diagnostico"],
              "falha do proprio diagnostico fica registrada")

    n = ok[0] + len(falhas)
    print(f"CD04-DIAG-ERRO-VAZIO-TESTE: {'APROVADO' if not falhas else 'REPROVADO'} ({ok[0]} de {n} verificacoes"
          f"{'' if ocr_ok else '; OCR ausente'}; projeto real nao foi tocado)")
    return 0 if not falhas else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--saida")
    ap.add_argument("--sem-ocr", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        BARRA_ATIVA[0] = False
        try:
            return self_test()
        finally:
            BARRA_ATIVA[0] = True
    return executar(a)


if __name__ == "__main__":
    sys.exit(main())
