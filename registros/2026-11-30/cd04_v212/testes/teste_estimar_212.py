"""Teste do estimador de memoria do roteiro 2.1.2 (a funcao estimar), com curvas sinteticas.
Extrai o Python do heredoc de estimar() do roteiro e roda com arquivos montados aqui.
Uso: python teste_estimar_212.py <rodar_cd04_346.sh>"""
import json, subprocess, sys, tempfile
from pathlib import Path
import pandas as pd

rot = Path(sys.argv[1]).read_text()
i = rot.index("estimar() {")
i = rot.index("<<'PY'\n", i) + len("<<'PY'\n")
j = rot.index("\nPY\n}", i)
codigo = rot[i:j]
GIB = 1048576
ok = falhas = 0

def checa(cond, nome):
    global ok, falhas
    if cond:
        ok += 1; print("  ok:", nome)
    else:
        falhas += 1; print("  FALHOU:", nome)

def roda(est, amostras, disp_gib, n_tot=67635, n_pil=4582, paginas=37686, n_ocr_pil=1628, n_ocr_tot=24000,
         queda_gib=1.6, limite_gib=1.5):
    d = Path(tempfile.mkdtemp(prefix="est212_"))
    (d / "cd03").mkdir(); (d / "v3").mkdir()
    pd.DataFrame({"categoria_com_download": [True] * n_tot + [False] * 10}).to_parquet(d / "cd03/cd03_inventario_fnet.parquet", index=False)
    pd.DataFrame({"id": range(n_ocr_tot)}).to_csv(d / "v3/cd04_paginas_para_ocr.csv", index=False)
    log = (f"=== CD04 | {est} | paginas para OCR: {n_ocr_pil}\n--- Contagens ---\npaginas: {paginas}\n"
           f"\n--- V-E0 (reprodutibilidade) ---\nreferencia: x | documentos: {n_pil} | iguais: {n_pil}\nV-E0: APROVADA\n")
    (d / "log.txt").write_text(log)
    (d / "prog.json").write_text(json.dumps({"decorrido_s": 360.0}))
    ini = 12.4 * GIB
    (d / "memp.txt").write_text(f"{int(ini)} {int(ini - queda_gib * GIB)}")
    linhas = ["t_s,etapa,feitos,total,principal_kb,filhos_kb,disponivel_kb"]
    for k, (etapa, total, p, f) in enumerate(amostras):
        linhas.append(f"{k * 0.5},{etapa},0,{total},{int(p)},{int(f)},{int(10 * GIB)}")
    (d / "am.csv").write_text("\n".join(linhas) + "\n")
    r = subprocess.run([sys.executable, "-", est, str(d / "log.txt"), str(d / "prog.json"), str(d / "cd03"), str(d / "v3"),
                        str(int(disp_gib * GIB)), "867", str(d / "memp.txt"), str(d / "am.csv"), str(int(limite_gib * GIB))],
                       input=codigo, text=True, capture_output=True)
    return r.returncode, r.stdout + r.stderr

# 1) como o WSL de 30/11 16h00: pico de 1,08 GiB na carga, extracao plana (crescimento escondido), filhos 12 x 90 MB
carga = [("", 0, x * GIB, 0) for x in (0.2, 0.6, 1.0, 1.083, 0.95)]
proc = [("extrair texto nativo", 4582, 0.95 * GIB, 12 * 90 * 1024)] * 20
rc, out = roda("extrair", carga + proc, 12.1)
print(out)
checa(rc == 0 and "MEMORIA_INSUFICIENTE" not in out, "WSL: cabe em 12,1 GiB")
checa("carga antes da extracao 1.08 GiB" in out and "crescimento durante ela 0 MiB" in out, "WSL: carga separada do crescimento")
# modelo: 67635 x (2,0 + 1,15 x 8,22) KiB = ~757 MiB; principal = 0,95 + 1,5 x 0,739 = ~2,06 GiB
checa("pelo tamanho dos metadados (8.2 paginas por documento) 757 MiB" in out, "WSL: modelo dos metadados")
checa("processo principal ~2.0 GiB" in out or "processo principal ~2.1 GiB" in out, "WSL: principal ~2 GiB")
checa("filhos ~1.6 GiB" in out and "total ~3.6 GiB" in out, "WSL: filhos com margem e total")
checa("Trava ao vivo durante o SIM" in out and "abaixo de 1.5 GiB" in out, "trava ao vivo anunciada")

# 2) crescimento medido grande: 200 MB em 4582 docs -> x14,8 = 2,9 GiB, maior que o modelo
proc2 = [("extrair texto nativo", 4582, (0.95 + 0.2 * k / 19) * GIB, 12 * 90 * 1024) for k in range(20)]
rc, out = roda("extrair", carga + proc2, 12.1)
checa("crescimento durante ela 205 MiB" in out, "crescimento medido")
checa("processo principal ~5.3 GiB" in out or "processo principal ~5.4 GiB" in out, "crescimento medido vence o modelo (x1,5)")
checa("MEMORIA_INSUFICIENTE" not in out, "cabe em 12,1 GiB")
rc, out = roda("extrair", carga + proc2, 6.0)
checa("MEMORIA_INSUFICIENTE" in out, "nao cabe em 6 GiB: trava antes do SIM")

rc, out = roda("extrair", carga + proc2, 7.5)
checa("total ~7.0 GiB" in out and "MEMORIA_INSUFICIENTE" in out, "entre 85% e 100% da disponivel: trava antes do SIM")

# 3) sem curva ou curta demais
rc, out = roda("extrair", [], 12.1)
checa("SEM_MEDIDA" in out, "sem amostras: SEM_MEDIDA")
rc, out = roda("extrair", carga + proc[:2], 12.1)
checa("SEM_MEDIDA" in out, "menos de 3 amostras na etapa principal: SEM_MEDIDA")
rc, out = roda("extrair", carga, 12.1)
checa("SEM_MEDIDA" in out, "so a carga: SEM_MEDIDA")

# 4) etapa principal = a de maior total (V3 antes do OCR, no ocr)
v3 = [("V3 (diagnostico)", 40, 1.5 * GIB, 300 * 1024)] * 5
ocr = [("OCR das paginas", 1628, (1.5 + 0.05 * k / 9) * GIB, 12 * 150 * 1024) for k in range(10)]
rc, out = roda("ocr", [("", 0, 1.6 * GIB, 0)] * 3 + v3 + ocr, 12.1)
print(out)
checa("Piloto: 1628 paginas para OCR; todos: 24000 (14.7x)" in out, "ocr: razao pelas paginas para OCR")
checa("inicio da etapa 'OCR das paginas' 1.50 GiB" in out and "crescimento durante ela 51 MiB" in out, "ocr: etapa principal")
checa("carga antes da extracao 1.60 GiB" in out, "ocr: carga inclui a V3")
checa("pelo tamanho dos metadados" not in out, "ocr: sem modelo de metadados")

# 4b) a carga domina: pico de 5 GiB antes da extracao, inicio em 0,5 GiB, quase sem crescimento
carga5 = [("", 0, x * GIB, 0) for x in (1.0, 5.0, 0.5)]
proc5 = [("extrair texto nativo", 4582, 0.5 * GIB, 0)] * 5
rc, out = roda("extrair", carga5 + proc5, 12.1, n_tot=4582 * 2, paginas=4582)
checa("carga antes da extracao 5.00 GiB" in out and "processo principal ~5.0 GiB" in out, "carga domina: principal = pico da carga")

# 5) amostras com principal 0 (antes de achar o processo) sao ignoradas
rc, out = roda("extrair", [("", 0, 0, 0)] * 4 + carga + proc, 12.1)
checa("carga antes da extracao 1.08 GiB" in out, "amostras sem o processo ignoradas")

rc, out = roda("extrair", carga + [("extrair texto nativo", 4582, 0, 0)] + proc, 12.1)
checa("inicio da etapa 'extrair texto nativo' 0.95 GiB" in out and "crescimento durante ela 0 MiB" in out,
      "medida sem o processo no inicio da etapa ignorada")

print(f"TESTE ESTIMAR 2.1.2: {ok} ok, {falhas} falhas")
sys.exit(1 if falhas else 0)
