#!/usr/bin/env python3
"""Mutacoes do cd04_diag_erro_vazio.py: cada uma tem de fazer o self-test reprovar. Uso: mutar_diag.py <script> <python>"""
import pathlib, subprocess, sys, tempfile
ORIG = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
PY = sys.argv[2]
M = [
 ("limiar de texto 20 -> 21", "MIN_CHARS = 20 ", "MIN_CHARS = 21 "),
 ("tinta: limiar 0,001 -> 0,5", "LIMIAR_TINTA = 0.001 ", "LIMIAR_TINTA = 0.5 "),
 ("tinta: escuro 128 -> 0", "ESCURO = 128\n", "ESCURO = 0\n"),
 ("OCR: minimo de palavras 20 -> 200", "MIN_PALAVRAS_OCR = 20 ", "MIN_PALAVRAS_OCR = 200 "),
 ("so ERRO", 'CLASSES = ("ERRO", "VAZIO")', 'CLASSES = ("ERRO",)'),
 ("sem conferir o manifesto", '!= sha:\n        raise RuntimeError(f"{pasta}/cd04_documentos.parquet difere',
  '!= sha and False:\n        raise RuntimeError(f"{pasta}/cd04_documentos.parquet difere'),
 ("sem conferir v3 x v4", "    if set(sel3) != sel4:", "    if False:"),
 ("sha nao conferido", 'r["sha256_confere"] = sha256_arquivo(caminho) == txt(d["sha256_original"])', 'r["sha256_confere"] = True'),
 ("tipo pela extensao", 'r["tipo_real"] = tipo_real(caminho)', 'r["tipo_real"] = r["extensao"]'),
 ("ole vira texto", 'return "ole"', 'return "texto"'),
 ("html sem tirar script", 're.sub(r"(?is)<(script|style)[^>]*>.*?</\\1>", " ", s)', 's'),
 ("extensao errada depois de abre agora", '    if r["extensao"] != "pdf" and (pdfium_txt', '    if False and (pdfium_txt'),
 ("abre agora tambem para VAZIO", 'if r["classe_v3"] == "ERRO" and pdfium_txt:', 'if pdfium_txt:'),
 ("protegido ignorado", 'if r["pypdf_cifrado"] and not r["pypdf_decifra_sem_senha"]:', 'if False:'),
 ("formulario ignorado", 'if int(r["campos_com_valor"] or 0) > 0 or int(r["anotacoes_com_texto"] or 0) > 0:', 'if False:'),
 ("campo sem valor conta", 'sum(1 for v in campos.values() if txt((v or {}).get("/V")).strip())', 'len(campos)'),
 ("OCR sempre", '    if r["pdfium_abre"] and sem_texto and r["paginas_com_tinta"] > 0:', '    if r["pdfium_abre"]:'),
 ("OCR guarda erro como feito", 'r["ocr"] = "FEITO"', 'r["ocr"] = "FEITO_X"'),
 ("conf negativa conta", 'if cf >= 0 and txt(row.get("text")).strip():', 'if txt(row.get("text")).strip():'),
 ("palavra vazia conta", 'if cf >= 0 and txt(row.get("text")).strip():', 'if cf >= 0:'),
 ("tempo limite ignorado", "    p.terminate()\n    p.join(5)\n    return (\"tempo\", None)", "    p.join()\n    return fila.get()"),
 ("falha vira corrompido", '"diagnostico": "TEMPO_ESGOTADO" if st == "tempo" else "ERRO_DO_DIAGNOSTICO"',
  '"diagnostico": "TEMPO_ESGOTADO" if st == "tempo" else "PDF_CORROMPIDO"'),
 ("grava sobre pasta existente", '    if saida.exists():\n        raise FileExistsError', '    if False:\n        raise FileExistsError'),
 ("previa grava", '    if not a.write:\n        print("PREVIA: nada foi gravado.")\n        return 0',
  '    if not a.write:\n        gravar(Path(a.root).parent / "saida", linhas, texto, insumos, contagem, usar_ocr, ocr_ok)\n        return 0'),
 ("texto no CSV", '    w = csv.DictWriter(buf, fieldnames=CAMPOS, lineterminator="\\n", extrasaction="ignore")',
  '    w = csv.DictWriter(buf, fieldnames=CAMPOS + ["texto"], lineterminator="\\n", extrasaction="ignore")'),
 ("manifesto sem hash das saidas", '"outputs_sha256": {n: hashlib.sha256(b).hexdigest() for n, b in arquivos.items()}',
  '"outputs_sha256": {n: "0" for n, b in arquivos.items()}'),
 ("/Encrypt entre blocos perdido", "            resto = bloco[-16:]", "            resto = b\"\""),
 ("FIIs pelo texto inteiro", 'fiis = Counter(f for r in linhas for f in set(RE_FII.findall(r["fiis"])))',
  'fiis = Counter(r["fiis"] for r in linhas)'),
]
pegas = 0
for nome, a, b in M:
    if ORIG.count(a) != 1:
        print(f"MUTACAO INVALIDA ({ORIG.count(a)} ocorrencias): {nome}"); sys.exit(2)
    with tempfile.TemporaryDirectory() as td:
        f = pathlib.Path(td) / "m.py"
        f.write_text(ORIG.replace(a, b), encoding="utf-8")
        r = subprocess.run([PY, str(f), "--self-test"], capture_output=True, text=True, timeout=600)
        peg = r.returncode != 0
        pegas += peg
        print(("pega  " if peg else "ESCAPOU ") + nome)
print(f"MUTACOES: {pegas} de {len(M)} pegas")
sys.exit(0 if pegas == len(M) else 1)
