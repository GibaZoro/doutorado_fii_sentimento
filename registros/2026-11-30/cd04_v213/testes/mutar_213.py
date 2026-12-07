"""Mutacoes do roteiro 2.1.3 (estimador): cada erro posto de proposito precisa fazer o teste_estimar_213 falhar.
As 12 primeiras sao as da 2.1.2 (extrair e partes comuns); as demais, da separacao do laco do OCR (2.1.3).
Uso: python mutar_213.py <roteiro 2.1.3> <roteiro 2.1.2>"""
import subprocess, sys, tempfile
from pathlib import Path
rot = Path(sys.argv[1]).read_text()
ref = sys.argv[2]
P_OCR = "    principal_tot = max(pico_carga, max(pico_laco, pico_pos) + 1.5 * acum_tot)"
M = [
    # --- 2.1.2
    ("crescimento sem a razao de volume", "    cresc_tot = cresc * razao", "    cresc_tot = cresc"),
    ("sem o modelo dos metadados", "principal_tot = max(pico_carga, base + 1.5 * max(cresc_tot, modelo))", "principal_tot = max(pico_carga, base + 1.5 * cresc_tot)"),
    ("sem a carga no maximo", "principal_tot = max(pico_carga, base + 1.5 * max(cresc_tot, modelo))", "principal_tot = base + 1.5 * max(cresc_tot, modelo)"),
    ("sem a margem no crescimento", "base + 1.5 * max(cresc_tot, modelo)", "base + max(cresc_tot, modelo)"),
    ("filhos sem margem", "filhos_tot = filhos * 1.5", "filhos_tot = filhos"),
    ("filhos fora do total", "mem = principal_tot + filhos_tot", "mem = principal_tot"),
    ("limite de 85% trocado por 100%", "if mem > disp_kb * 0.85:", "if mem > disp_kb:"),
    ("etapa principal = a primeira", "principal_etapa = max(etapas, key=etapas.get)", "principal_etapa = next(iter(etapas))"),
    ("crescimento contra o pico da carga", "cresc = max(pico_proc - base, 0)", "cresc = max(pico_proc - pico_carga, 0)"),
    ("SEM_MEDIDA com 1 amostra", "if len(depois) < 3:", "if len(depois) < 1:"),
    ("amostras com principal 0 aceitas", 'am = [a for a in am if int(a["principal_kb"] or 0) > 0]', "am = am"),
    ("modelo sem as paginas", "modelo = n_tot * (2.0 + 1.15 * ppd)", "modelo = n_tot * 2.0"),
    # --- 2.1.3 (ocr)
    ("ocr: fase depois do laco multiplicada (o erro da 2.1.2)", P_OCR,
     "    principal_tot = max(pico_carga, base_laco + 1.5 * (max(pico_laco, pico_pos) - base_laco) * razao)"),
    ("ocr: sem o pico depois do laco", P_OCR, "    principal_tot = max(pico_carga, pico_laco + 1.5 * acum_tot)"),
    ("ocr: sem a carga no maximo", P_OCR, "    principal_tot = max(pico_laco, pico_pos) + 1.5 * acum_tot"),
    ("ocr: sem a margem no acumulo", P_OCR, "    principal_tot = max(pico_carga, max(pico_laco, pico_pos) + acum_tot)"),
    ("ocr: acumulo x razao (sem o -1)", "acum_tot = acum * max(razao - 1, 0)", "acum_tot = acum * razao"),
    ("ocr: acumulo sem a razao", "acum_tot = acum * max(razao - 1, 0)", "acum_tot = acum"),
    ("ocr: fim do laco pelo pico", 'fim_laco = statistics.median(int(a["principal_kb"]) for a in laco[-10:])',
     'fim_laco = max(int(a["principal_kb"]) for a in laco)'),
    ("ocr: fim do laco pela ultima medida", "for a in laco[-10:])", "for a in laco[-1:])"),
    ("ocr: laco sem o filtro feitos < total",
     'a["etapa"] == principal_etapa and int(a["feitos"] or 0) < int(a["total"] or 0)]', 'a["etapa"] == principal_etapa]'),
    ("ocr: SEM_MEDIDA do laco com 1 medida", "if len(laco) < 3:", "if len(laco) < 1:"),
    ("ocr: acumulo negativo aceito", "acum = max(fim_laco - base_laco, 0)", "acum = fim_laco - base_laco"),
]
teste = Path(__file__).with_name("teste_estimar_213.py")
pegas = 0
for nome, a, b in M:
    assert rot.count(a) == 1, (nome, rot.count(a))
    with tempfile.NamedTemporaryFile("w", suffix=".sh", delete=False) as f:
        f.write(rot.replace(a, b))
    r = subprocess.run([sys.executable, str(teste), f.name, ref], capture_output=True, text=True)
    pega = r.returncode != 0
    pegas += pega
    print(f"{'PEGA   ' if pega else 'ESCAPOU'} {nome}")
print(f"MUTACOES DO ESTIMADOR: {len(M)}; pegas: {pegas}; escaparam: {len(M) - pegas}")
