"""Teste do estimador de memoria do roteiro 2.1.3 (a funcao estimar), com curvas sinteticas e com as curvas reais
medidas no WSL em 30/11/2026 (previa do extrair das 18h55 e previa do ocr das 21h11).
Extrai o Python do heredoc de estimar() do roteiro e roda com arquivos montados aqui.
Uso: python teste_estimar_213.py <rodar_cd04_346.sh 2.1.3> <rodar_cd04_346.sh 2.1.2>
O roteiro 2.1.2 serve de referencia: no extrair, a 2.1.3 tem de dar exatamente a mesma saida."""
import json, statistics, subprocess, sys, tempfile
from pathlib import Path
import pandas as pd

AQUI = Path(__file__).resolve().parent


def codigo_estimar(caminho):
    rot = Path(caminho).read_text()
    i = rot.index("estimar() {")
    i = rot.index("<<'PY'\n", i) + len("<<'PY'\n")
    j = rot.index("\nPY\n}", i)
    return rot[i:j]


codigo = codigo_estimar(sys.argv[1])
codigo_212 = codigo_estimar(sys.argv[2])
GIB = 1048576
ok = falhas = 0


def checa(cond, nome):
    global ok, falhas
    if cond:
        ok += 1; print("  ok:", nome)
    else:
        falhas += 1; print("  FALHOU:", nome)


def roda(est, amostras, disp_gib, n_tot=67635, n_pil=4582, paginas=37686, n_ocr_pil=1628, n_ocr_tot=24000,
         queda_gib=1.6, limite_gib=1.5, csv_real=None, cod=None):
    """amostras: (etapa, total, principal_kb, filhos_kb) ou (etapa, total, principal_kb, filhos_kb, feitos)."""
    d = Path(tempfile.mkdtemp(prefix="est213_"))
    (d / "cd03").mkdir(); (d / "v3").mkdir()
    pd.DataFrame({"categoria_com_download": [True] * n_tot + [False] * 10}).to_parquet(d / "cd03/cd03_inventario_fnet.parquet", index=False)
    pd.DataFrame({"id": range(n_ocr_tot)}).to_csv(d / "v3/cd04_paginas_para_ocr.csv", index=False)
    log = (f"=== CD04 | {est} | paginas para OCR: {n_ocr_pil}\n--- Contagens ---\npaginas: {paginas}\n"
           f"\n--- V-E0 (reprodutibilidade) ---\nreferencia: x | documentos: {n_pil} | iguais: {n_pil}\nV-E0: APROVADA\n")
    (d / "log.txt").write_text(log)
    (d / "prog.json").write_text(json.dumps({"decorrido_s": 360.0}))
    ini = 12.4 * GIB
    (d / "memp.txt").write_text(f"{int(ini)} {int(ini - queda_gib * GIB)}")
    if csv_real is not None:
        (d / "am.csv").write_text(Path(csv_real).read_text())
    else:
        linhas = ["t_s,etapa,feitos,total,principal_kb,filhos_kb,disponivel_kb"]
        for k, a in enumerate(amostras):
            etapa, total, p, f = a[:4]
            feitos = a[4] if len(a) > 4 else 0
            linhas.append(f"{k * 0.5},{etapa},{feitos},{total},{int(p)},{int(f)},{int(10 * GIB)}")
        (d / "am.csv").write_text("\n".join(linhas) + "\n")
    r = subprocess.run([sys.executable, "-", est, str(d / "log.txt"), str(d / "prog.json"), str(d / "cd03"), str(d / "v3"),
                        str(int(disp_gib * GIB)), "867", str(d / "memp.txt"), str(d / "am.csv"), str(int(limite_gib * GIB))],
                       input=cod or codigo, text=True, capture_output=True)
    return r.returncode, r.stdout + r.stderr


# ======================= extrair (igual a 2.1.2) =======================
# 1) como o WSL de 30/11 16h00: pico de 1,08 GiB na carga, extracao plana (crescimento escondido), filhos 12 x 90 MB
carga = [("", 0, x * GIB, 0) for x in (0.2, 0.6, 1.0, 1.083, 0.95)]
proc = [("extrair texto nativo", 4582, 0.95 * GIB, 12 * 90 * 1024)] * 20
rc, out = roda("extrair", carga + proc, 12.1)
print(out)
checa(rc == 0 and "MEMORIA_INSUFICIENTE" not in out, "WSL: cabe em 12,1 GiB")
checa("carga antes da extracao 1.08 GiB" in out and "crescimento durante ela 0 MiB" in out, "WSL: carga separada do crescimento")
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

# 2b) extrair: a fase depois do laco (feitos = total) continua multiplicada pela razao, como na 2.1.2
proc2b = [("extrair texto nativo", 4582, 0.95 * GIB, 0, k * 300) for k in range(15)] + \
         [("extrair texto nativo", 4582, (0.95 + 0.2 * k / 4) * GIB, 0, 4582) for k in range(5)]
rc, out = roda("extrair", carga + proc2b, 12.1)
cresc2b = int((0.95 + 0.2) * GIB) - int(0.95 * GIB)
checa("crescimento durante ela 205 MiB" in out and f"crescimento medido x 14.8 = {cresc2b * 67635 / 4582 / 1024:.0f} MiB" in out,
      "extrair: fase final ainda multiplicada (sem mudanca na 2.1.3)")

# 3) sem curva ou curta demais
rc, out = roda("extrair", [], 12.1)
checa("SEM_MEDIDA" in out, "sem amostras: SEM_MEDIDA")
rc, out = roda("extrair", carga + proc[:2], 12.1)
checa("SEM_MEDIDA" in out, "menos de 3 amostras na etapa principal: SEM_MEDIDA")
rc, out = roda("extrair", carga, 12.1)
checa("SEM_MEDIDA" in out, "so a carga: SEM_MEDIDA")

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

# 6) curva real do extrair (WSL, 30/11, 18h55): a saida da 2.1.3 e identica a da 2.1.2
cr = AQUI / "curva_extrair_wsl_20261130.csv"
rc13, out13 = roda("extrair", None, 12.0, csv_real=cr)
rc12, out12 = roda("extrair", None, 12.0, csv_real=cr, cod=codigo_212)
print(out13)
checa(rc13 == rc12 == 0 and out13 == out12 and "Estimativa para todos" in out13, "extrair real: 2.1.3 igual a 2.1.2")
for k, (a, b) in enumerate([(carga + proc, 12.1), (carga + proc2, 6.0), (carga5 + proc5, 12.1)]):
    kw = {"n_tot": 4582 * 2, "paginas": 4582} if k == 2 else {}
    checa(roda("extrair", a, b, **kw) == roda("extrair", a, b, cod=codigo_212, **kw), f"extrair sintetico {k}: 2.1.3 igual a 2.1.2")

# ======================= ocr (novo na 2.1.3) =======================
# 7) curva real do ocr (WSL, 30/11, 21h11): laco estavel (1,67 -> 1,78 GiB), fase depois do laco ate 4,07 GiB
co = AQUI / "curva_ocr_wsl_20261130.csv"
rc, out = roda("ocr", None, 11.9, n_ocr_pil=1628, n_ocr_tot=25382, queda_gib=4.33, csv_real=co)
print(out)
checa("Piloto: 1628 paginas para OCR; todos: 25382 (15.6x)" in out, "ocr real: razao pelas paginas para OCR")
checa("carga antes do OCR 1.67 GiB" in out, "ocr real: carga")
checa("laco do OCR (924 medidas): inicio 1.67 GiB, fim 1.78 GiB (acumulo 120 MiB), pico 1.95 GiB" in out, "ocr real: laco")
checa("depois do laco (reclassificacao de todos os documentos, ja no tamanho total; 28 medidas): pico 4.07 GiB" in out,
      "ocr real: fase depois do laco")
# conta independente da regra, direto da curva: laco = etapa do OCR com feitos < total (principal > 0)
_am = [r for r in pd.read_csv(co).to_dict("records") if r["principal_kb"] > 0]
_laco = [r for r in _am if r["etapa"] == "OCR das paginas" and r["feitos"] < r["total"]]
_acum = statistics.median(r["principal_kb"] for r in _laco[-10:]) - _laco[0]["principal_kb"]
_acum_tot = _acum * (25382 / 1628 - 1)
checa(f"maior pico medido 4.07 GiB + acumulo do laco x 14.6 = {_acum_tot / 1024:.0f} MiB" in out,
      f"ocr real: acumulo x (razao - 1) = {_acum_tot / 1024:.0f} MiB (conta independente)")
checa("processo principal ~6.6 GiB" in out and "filhos ~1.3 GiB" in out and "total ~7.9 GiB" in out, "ocr real: ~7,9 GiB")
checa(rc == 0 and "MEMORIA_INSUFICIENTE" not in out and "SEM_MEDIDA" not in out, "ocr real: cabe em 11,9 GiB (limite 10,1)")
rc, out = roda("ocr", None, 9.0, n_ocr_pil=1628, n_ocr_tot=25382, csv_real=co)
checa("MEMORIA_INSUFICIENTE" in out, "ocr real com 9 GiB disponiveis: trava antes do SIM (7,9 > 7,65)")
rc, out = roda("ocr", None, 11.9, n_ocr_pil=1628, n_ocr_tot=25382, csv_real=co, cod=codigo_212)
checa("processo principal ~57.9 GiB" in out and "MEMORIA_INSUFICIENTE" in out, "ocr real na 2.1.2: reproduz os 57,9 GiB da tela")

# 8) laco plano e pico depois do laco: o pico entra uma vez (nao x 14,7)
pre = [("", 0, 1.6 * GIB, 0)] * 3
laco = [("OCR das paginas", 1628, 1.0 * GIB, 12 * 50 * 1024, k * 80) for k in range(20)]
pos = [("OCR das paginas", 1628, x * GIB, 0, 1628) for x in (1.5, 2.5, 3.0, 2.0)]
rc, out = roda("ocr", pre + laco + pos, 12.1)
checa("acumulo 0 MiB" in out and "pico 3.00 GiB" in out and "processo principal ~3.0 GiB" in out,
      "pico depois do laco entra uma vez")
checa("MEMORIA_INSUFICIENTE" not in out, "pico depois do laco: cabe")

# 9) acumulo no laco: 1,0 -> 1,2 GiB em 20 medidas; mediana das 10 ultimas; x (razao - 1) x 1,5
laco9 = [("OCR das paginas", 1628, (1.0 + 0.2 * k / 19) * GIB, 0, k * 80) for k in range(20)]
fim9 = statistics.median(int((1.0 + 0.2 * k / 19) * GIB) for k in range(10, 20))
acum9 = fim9 - int(1.0 * GIB)
razao9 = 24000 / 1628
esper9 = max(1.6 * GIB, 1.2 * GIB + 1.5 * acum9 * (razao9 - 1)) / GIB
rc, out = roda("ocr", pre + laco9, 12.1)
checa(f"acumulo {acum9 / 1024:.0f} MiB" in out and "pico 1.20 GiB" in out, "acumulo pela mediana das 10 ultimas medidas do laco")
checa(f"processo principal ~{esper9:.1f} GiB" in out, f"acumulo x (razao - 1) x 1,5 (~{esper9:.1f} GiB)")
checa("0 medidas): pico 0.00 GiB" in out, "sem medidas depois do laco")

# 10) pico passageiro no laco: nao e multiplicado
laco10 = [("OCR das paginas", 1628, (2.5 if k == 7 else 1.0) * GIB, 0, k * 80) for k in range(20)]
rc, out = roda("ocr", pre + laco10, 12.1)
checa("acumulo 0 MiB" in out and "pico 2.50 GiB" in out and "processo principal ~2.5 GiB" in out,
      "pico passageiro no laco entra uma vez")

# 10b) memoria que cai durante o laco (liberada depois da carga): o acumulo e 0, nunca negativo
laco10b = [("OCR das paginas", 1628, (2.0 - 1.0 * k / 19) * GIB, 0, k * 80) for k in range(20)]
rc, out = roda("ocr", [("", 0, 0.5 * GIB, 0)] + laco10b, 12.1)
checa("acumulo 0 MiB" in out and "processo principal ~2.0 GiB" in out, "memoria caindo no laco: acumulo 0, nao negativo")

# 11) menos de 3 medidas no laco (mesmo com medidas depois dele): SEM_MEDIDA
rc, out = roda("ocr", pre + laco[:2] + pos, 12.1)
checa("SEM_MEDIDA" in out and "laco do OCR" in out, "menos de 3 medidas no laco: SEM_MEDIDA")

# 12) etapa principal = a de maior total (V3 antes do OCR); a carga inclui a V3
v3 = [("V3 (diagnostico)", 40, 1.5 * GIB, 300 * 1024, 5)] * 5
ocr12 = [("OCR das paginas", 1628, (1.5 + 0.05 * k / 9) * GIB, 12 * 150 * 1024, k * 100) for k in range(10)]
rc, out = roda("ocr", [("", 0, 1.6 * GIB, 0)] * 3 + v3 + ocr12, 12.1)
checa("Piloto: 1628 paginas para OCR; todos: 24000 (14.7x)" in out, "ocr: razao pelas paginas para OCR")
checa("laco do OCR (10 medidas): inicio 1.50 GiB" in out, "ocr: laco e a etapa de maior total")
checa("carga antes do OCR 1.60 GiB" in out, "ocr: carga inclui a V3")
checa("pelo tamanho dos metadados" not in out, "ocr: sem modelo de metadados")

# 13) a carga domina no ocr
rc, out = roda("ocr", [("", 0, 5.0 * GIB, 0)] + laco, 12.1)
checa("processo principal ~5.0 GiB" in out, "ocr: carga domina")

print(f"TESTE ESTIMAR 2.1.3: {ok} ok, {falhas} falhas")
sys.exit(1 if falhas else 0)
