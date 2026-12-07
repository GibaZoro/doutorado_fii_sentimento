#!/usr/bin/env python3
"""DIAG-CD04 - perfil dos originais FNET para a proposta do extrator de texto (CD04).

Somente leitura no projeto: le os .meta.json e os originais da camada bruta e o
inventario publicado (cd03_v1); grava APENAS na pasta --saida, que precisa ficar
FORA do projeto. Nao e script do pipeline; serve para dimensionar o CD04.

Por original: formato, bytes, paginas, caracteres por pagina (pdfium), paginas sem
texto, imagens por pagina, proporcao de palavras funcionais do portugues (sinal de
codificacao quebrada), caracteres de substituicao/uso privado, produtor do PDF.
Classificacao provisoria (so diagnostico): TEXTO, MISTO, SEM_TEXTO, TEXTO_SUSPEITO.

Uso (na raiz do projeto, com .venv_gilberto ativo):
  python diag_cd04_perfil_originais.py --saida "<pasta fora do projeto>"
  python diag_cd04_perfil_originais.py --self-test
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import re
import shutil
import statistics
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path

RAW_DOCS = Path("data/text_corpus/raw/fnet/documentos")
INVENTARIO = Path("data/text_corpus/registry/cd03_v1/cd03_inventario_fnet.parquet")
SEMENTE = 20261112
MIN_CHARS_PAGINA = 20          # pagina com menos que isso conta como "sem texto"
MAX_BYTES_AMOSTRA = 5_000_000  # sorteio da amostra evita arquivos maiores
FUNCIONAIS = set("""de a o que e do da em um para com nao uma os no se na por mais as dos como
mas ao das ou seu sua pelo pela foi ser sao fundo cotas cotistas valor mes""".split())
RE_TOKEN = re.compile(r"[a-zà-ÿ]+")
ERAS = [("2016-2019", 2016, 2019), ("2020-2022", 2020, 2022), ("2023-2026", 2023, 2026)]


def sem_acento(s: str) -> str:
    tabela = str.maketrans("áàâãäéèêëíìîïóòôõöúùûüç", "aaaaaeeeeiiiiooooouuuuc")
    return s.translate(tabela)


def metricas_texto(texto: str) -> dict:
    tokens = RE_TOKEN.findall(sem_acento(texto.lower()))
    estranhos = sum(1 for ch in texto if ch == "�" or "" <= ch <= "")
    return {"n_tokens": len(tokens), "n_funcionais": sum(1 for t in tokens if t in FUNCIONAIS),
            "n_estranhos": estranhos, "n_letras": sum(ch.isalpha() for ch in texto)}


def perfil_pdf(caminho: Path) -> dict:
    import pypdfium2 as pdfium
    import pypdfium2.raw as pdfium_c
    r = {"n_paginas": None, "erro": "", "produtor": "", "criador": ""}
    try:
        pdf = pdfium.PdfDocument(str(caminho))
    except Exception as e:  # criptografado, corrompido...
        r["erro"] = f"{type(e).__name__}: {str(e)[:120]}"
        return r
    try:
        meta = pdf.get_metadata_dict()
        r["produtor"] = (meta.get("Producer") or "")[:80]
        r["criador"] = (meta.get("Creator") or "")[:80]
        chars, imagens = [], []
        tot = {"n_tokens": 0, "n_funcionais": 0, "n_estranhos": 0, "n_letras": 0}
        for i in range(len(pdf)):
            pagina = pdf[i]
            tp = pagina.get_textpage()
            texto = tp.get_text_range()
            tp.close()
            imagens.append(sum(1 for _ in pagina.get_objects(filter=[pdfium_c.FPDF_PAGEOBJ_IMAGE], max_depth=2)))
            pagina.close()
            n = len(texto.strip())
            chars.append(n)
            for k, v in metricas_texto(texto).items():
                tot[k] += v
        r["n_paginas"] = len(chars)
        r["chars_total"] = sum(chars)
        r["chars_mediana_pagina"] = statistics.median(chars) if chars else 0
        r["paginas_sem_texto"] = sum(1 for c in chars if c < MIN_CHARS_PAGINA)
        r["paginas_sem_texto_com_imagem"] = sum(1 for c, im in zip(chars, imagens) if c < MIN_CHARS_PAGINA and im > 0)
        r["imagens_total"] = sum(imagens)
        r["prop_funcionais"] = round(tot["n_funcionais"] / tot["n_tokens"], 4) if tot["n_tokens"] else 0.0
        r["prop_estranhos"] = round(tot["n_estranhos"] / max(1, tot["n_letras"] + tot["n_estranhos"]), 4)
    except Exception as e:
        r["erro"] = f"{type(e).__name__}: {str(e)[:120]}"
    finally:
        pdf.close()
    return r


def classificar(r: dict) -> str:
    if r.get("erro"):
        return "ERRO_ABERTURA"
    if r.get("formato") != "pdf":
        return "XML" if r.get("formato") == "xml" else "OUTRO"
    n = r.get("n_paginas") or 0
    if n == 0:
        return "SEM_PAGINAS"
    frac = r["paginas_sem_texto"] / n
    if frac >= 0.8:
        return "SEM_TEXTO"
    if r["prop_funcionais"] < 0.10 or r["prop_estranhos"] > 0.05:
        return "TEXTO_SUSPEITO"
    return "TEXTO" if frac < 0.2 else "MISTO"


def perfil_xml(caminho: Path) -> dict:
    dados = caminho.read_bytes()
    inicio = dados[:4000].decode("utf-8", errors="replace")
    raiz = re.search(r"<([A-Za-z_][\w:.-]*)[\s>]", re.sub(r"<\?.*?\?>|<!--.*?-->", "", inicio, flags=re.S))
    texto = re.sub(r"<[^>]+>", " ", dados.decode("utf-8", errors="replace"))
    m = metricas_texto(texto)
    return {"n_paginas": None, "erro": "", "xml_raiz": raiz.group(1) if raiz else "",
            "chars_total": len(" ".join(texto.split())), "prop_funcionais":
            round(m["n_funcionais"] / m["n_tokens"], 4) if m["n_tokens"] else 0.0}


def ler_inventario(raiz: Path) -> dict[int, dict]:
    import pandas as pd
    inv = pd.read_parquet(raiz / INVENTARIO)
    cols = [c for c in ["id", "categoriaDocumento", "tipoDocumento", "status", "versao", "available_at", "fiis"]
            if c in inv.columns]
    out = {}
    for rec in inv[cols].to_dict("records"):
        ts = rec.get("available_at")
        rec["ano"] = int(ts.year) if ts is not None and str(ts) not in ("NaT", "nan") else None
        rec["available_at"] = None if rec["ano"] is None else str(ts)
        out[int(rec["id"])] = rec
    return out


def perfilar(raiz: Path, saida: Path, inventario: dict[int, dict], progresso: int = 250) -> list[dict]:
    metas = sorted((raiz / RAW_DOCS).glob("*/*.meta.json"), key=lambda p: int(p.parent.name))
    linhas, t0 = [], time.time()
    for k, pm in enumerate(metas, 1):
        m = json.loads(pm.read_text(encoding="utf-8"))
        arq = pm.parent / m["arquivo"]
        inv = inventario.get(int(m["id"]), {})
        r = {"id": int(m["id"]), "atribuido": bool(inv), "fiis": inv.get("fiis", ""),
             "categoria": inv.get("categoriaDocumento", "NAO_ATRIBUIDO"), "tipo": inv.get("tipoDocumento", ""),
             "status": inv.get("status", ""), "versao": inv.get("versao", ""), "ano": inv.get("ano"),
             "formato": m["arquivo"].rsplit(".", 1)[-1].lower(), "bytes": m["bytes"],
             "arquivo": str(arq.relative_to(raiz))}
        t = time.time()
        r.update(perfil_pdf(arq) if r["formato"] == "pdf" else perfil_xml(arq))
        r["segundos"] = round(time.time() - t, 3)
        r["classe_diag"] = classificar(r)
        linhas.append(r)
        if k % progresso == 0 or k == len(metas):
            print(f"  [{k}/{len(metas)}] {time.time() - t0:.0f}s", flush=True)
    return linhas


def escolher_amostra(linhas: list[dict]) -> list[tuple[dict, str]]:
    rnd = random.Random(SEMENTE)
    esc: dict[int, tuple[dict, str]] = {}
    pdfs = [r for r in linhas if r["atribuido"] and r["formato"] == "pdf" and not r.get("erro")]
    grupos = defaultdict(list)
    for r in pdfs:
        for nome, a, b in ERAS:
            if r["ano"] is not None and a <= r["ano"] <= b and r["bytes"] <= MAX_BYTES_AMOSTRA:
                grupos[(r["categoria"], nome)].append(r)
    for (cat, era), g in sorted(grupos.items()):
        r = rnd.choice(sorted(g, key=lambda x: x["id"]))
        esc[r["id"]] = (r, f"sorteio {cat} {era}")
    for classe, n in [("SEM_TEXTO", 6), ("TEXTO_SUSPEITO", 4), ("MISTO", 3)]:
        g = sorted((r for r in pdfs if r["classe_diag"] == classe), key=lambda x: x["id"])
        for r in rnd.sample(g, min(n, len(g))):
            esc.setdefault(r["id"], (r, f"classe {classe}"))
    for r in linhas:
        if r["formato"] != "pdf" and r["atribuido"]:
            esc.setdefault(r["id"], (r, "formato " + r["formato"]))
    return sorted(esc.values(), key=lambda x: x[0]["id"])


def resumo(linhas: list[dict]) -> str:
    out = []
    p = out.append
    at = [r for r in linhas if r["atribuido"]]
    p(f"originais: {len(linhas)} | atribuidos: {len(at)} | nao atribuidos: {len(linhas) - len(at)}")
    p("formatos (atribuidos): " + json.dumps(Counter(r["formato"] for r in at)))
    p("classe_diag (atribuidos): " + json.dumps(Counter(r["classe_diag"] for r in at)))
    pdfs = [r for r in at if r["formato"] == "pdf" and r.get("n_paginas")]
    pags = sorted(r["n_paginas"] for r in pdfs)
    if pags:
        p(f"paginas por PDF: mediana {statistics.median(pags)} | p95 {pags[int(0.95 * (len(pags) - 1))]} "
          f"| max {pags[-1]} | total {sum(pags)}")
        p(f"tempo de perfil por PDF (pdfium): mediana {statistics.median(r['segundos'] for r in pdfs):.3f}s")
    p("\npor categoria: n | paginas mediana | chars/pag mediana | TEXTO | MISTO | SEM_TEXTO | SUSPEITO | ERRO")
    por = defaultdict(list)
    for r in at:
        por[r["categoria"]].append(r)
    for cat, g in sorted(por.items()):
        c = Counter(r["classe_diag"] for r in g)
        gp = [r for r in g if r.get("n_paginas")]
        med_p = statistics.median(r["n_paginas"] for r in gp) if gp else "-"
        med_c = statistics.median(r["chars_mediana_pagina"] for r in gp) if gp else "-"
        p(f"  {cat}: {len(g)} | {med_p} | {med_c} | {c['TEXTO']} | {c['MISTO']} | {c['SEM_TEXTO']} | "
          f"{c['TEXTO_SUSPEITO']} | {c['ERRO_ABERTURA']}")
    p("\nSEM_TEXTO por ano: " + json.dumps(dict(sorted(Counter(r["ano"] for r in at
                                                              if r["classe_diag"] == "SEM_TEXTO").items()))))
    p("produtores mais frequentes: " + json.dumps(Counter(r.get("produtor", "") for r in pdfs).most_common(12),
                                                  ensure_ascii=False))
    erros = [(r["id"], r["erro"]) for r in at if r.get("erro")]
    p(f"erros de abertura: {len(erros)} {erros[:10]}")
    xs = [r for r in at if r["formato"] == "xml"]
    p("XML: " + json.dumps([(r["id"], r["categoria"], r.get("xml_raiz", ""), r["bytes"]) for r in xs],
                           ensure_ascii=False))
    return "\n".join(out)


def executar(raiz: Path, saida: Path) -> int:
    raiz, saida = raiz.resolve(), saida.resolve()
    if saida == raiz or saida.is_relative_to(raiz):
        print("ERRO: --saida precisa ficar FORA do projeto (o diagnostico nao grava no projeto).")
        return 2
    if saida.exists() and any(saida.iterdir()):
        print(f"ERRO: {saida} ja existe e nao esta vazia; escolha outra pasta.")
        return 2
    saida.mkdir(parents=True, exist_ok=True)
    print("Lendo inventario publicado ...", flush=True)
    inventario = ler_inventario(raiz)
    print("Perfilando originais ...", flush=True)
    linhas = perfilar(raiz, saida, inventario)
    campos = sorted({k for r in linhas for k in r})
    with (saida / "perfil_originais.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(linhas)
    txt = resumo(linhas)
    (saida / "resumo.txt").write_text(txt + "\n", encoding="utf-8")
    amostra = escolher_amostra(linhas)
    (saida / "amostra").mkdir()
    with (saida / "amostra_manifesto.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "categoria", "tipo", "ano", "classe_diag", "n_paginas", "bytes", "motivo", "arquivo_amostra",
                    "sha256", "arquivo_origem"])
        for r, motivo in amostra:
            orig = raiz / r["arquivo"]
            slug = re.sub(r"[^A-Za-z0-9]+", "_", sem_acento(r["categoria"].lower()))[:30]
            nome = f"{r['id']}_{slug}.{r['formato']}"
            shutil.copy2(orig, saida / "amostra" / nome)
            w.writerow([r["id"], r["categoria"], r["tipo"], r["ano"], r["classe_diag"], r.get("n_paginas"),
                        r["bytes"], motivo, nome, hashlib.sha256(orig.read_bytes()).hexdigest(), r["arquivo"]])
    print("\n" + txt)
    print(f"\namostra: {len(amostra)} arquivos em {saida / 'amostra'}")
    print(f"PERFIL GRAVADO EM: {saida}")
    return 0


def pdf_minimo(paginas: list[str]) -> bytes:
    """PDF valido com texto ASCII em Helvetica (uma string por pagina; '' = pagina vazia)."""
    n = len(paginas)
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            ("<< /Type /Pages /Kids [%s] /Count %d >>" % (" ".join(f"{4 + 2 * i} 0 R" for i in range(n)), n)).encode(),
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    for i, t in enumerate(paginas):
        linhas = [ln.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") for ln in t.split("\n") if ln]
        corpo = ("BT /F1 10 Tf 40 800 Td 13 TL " + " ".join(f"({ln}) Tj T*" for ln in linhas) + " ET").encode() \
            if linhas else b""
        objs.append(("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> "
                     f"/Contents {5 + 2 * i} 0 R >>").encode())
        objs.append(b"<< /Length %d >>\nstream\n" % len(corpo) + corpo + b"\nendstream")
    out, offs = bytearray(b"%PDF-1.4\n"), []
    for k, o in enumerate(objs, 1):
        offs.append(len(out))
        out += b"%d 0 obj\n" % k + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offs)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    return bytes(out)


def _self_test() -> None:
    import pandas as pd
    with tempfile.TemporaryDirectory() as td:
        raiz = Path(td) / "proj"
        docs = raiz / RAW_DOCS
        (raiz / INVENTARIO).parent.mkdir(parents=True)

        def pdf(caminho: Path, paginas: list[str]) -> None:
            caminho.write_bytes(pdf_minimo(paginas))

        texto_pt = ("O fundo distribuiu rendimentos aos cotistas no mes de setembro.\n"
                    "A gestao manteve a estrategia de alocacao em CRI com garantia real.\n") * 3
        casos = {101: ("pdf", [texto_pt, texto_pt]), 102: ("pdf", ["", "", ""]),
                 103: ("pdf", ["xq zvb kkr " * 20]), 104: ("pdf", [texto_pt, "", "", ""]),
                 105: ("xml", None), 106: ("pdf", [texto_pt])}
        inv = []
        for i, (fmt, pags) in casos.items():
            d = docs / str(i)
            d.mkdir(parents=True)
            arq = d / f"h{i}.{fmt}"
            if fmt == "pdf":
                pdf(arq, pags)
            else:
                arq.write_text('<?xml version="1.0"?><DadosEconomicoFinanceiros><Nome>Fundo de cotas</Nome>'
                               "</DadosEconomicoFinanceiros>", encoding="utf-8")
            (d / f"{i}.meta.json").write_text(json.dumps({"id": i, "arquivo": arq.name,
                                                          "bytes": arq.stat().st_size}), encoding="utf-8")
            if i != 106:   # 106 = nao atribuido (CNPJ excluido)
                inv.append({"id": i, "categoriaDocumento": "Relatórios" if i % 2 else "Fato Relevante",
                            "tipoDocumento": "Relatório Gerencial", "status": "AC", "versao": "1",
                            "available_at": pd.Timestamp(f"{2017 + i - 101}-05-10T12:00:00Z"), "fiis": "AAAA11"})
        pd.DataFrame(inv).to_parquet(raiz / INVENTARIO)
        assert executar(raiz, raiz / "dentro") == 2                     # nao grava no projeto
        saida = Path(td) / "fora"
        assert executar(raiz, saida) == 0
        assert executar(raiz, saida) == 2                               # nao reaproveita pasta cheia
        perfil = {int(r["id"]): r for r in csv.DictReader((saida / "perfil_originais.csv").open(encoding="utf-8"))}
        assert perfil[101]["classe_diag"] == "TEXTO", perfil[101]
        assert perfil[102]["classe_diag"] == "SEM_TEXTO" and perfil[102]["paginas_sem_texto"] == "3"
        assert perfil[103]["classe_diag"] == "TEXTO_SUSPEITO"
        assert perfil[104]["classe_diag"] == "MISTO"                     # 3 de 4 paginas vazias (75%)
        assert perfil[105]["classe_diag"] == "XML" and perfil[105]["xml_raiz"] == "DadosEconomicoFinanceiros"
        assert perfil[106]["atribuido"] == "False" and perfil[106]["categoria"] == "NAO_ATRIBUIDO"
        man = list(csv.DictReader((saida / "amostra_manifesto.csv").open(encoding="utf-8")))
        assert {m["id"] for m in man} >= {"105"} and "106" not in {m["id"] for m in man}
        assert all((saida / "amostra" / m["arquivo_amostra"]).is_file() for m in man)
        assert not list(raiz.rglob("perfil_originais.csv"))
    print("DIAG-CD04-TESTE: APROVADO")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--saida", type=Path)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        _self_test()
        return 0
    if not a.saida:
        ap.error("informe --saida (pasta fora do projeto) ou --self-test")
    return executar(a.root, a.saida)


if __name__ == "__main__":
    sys.exit(main())
