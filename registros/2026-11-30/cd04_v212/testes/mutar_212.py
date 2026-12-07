"""Mutacoes do roteiro 2.1.2 (estimador): cada erro posto de proposito precisa fazer o teste_estimar_212 falhar.
Uso: python mutar_212.py <roteiro>"""
import subprocess, sys, tempfile
from pathlib import Path
rot = Path(sys.argv[1]).read_text()
M = [
    ("crescimento sem a razao de volume", "cresc_tot = cresc * razao", "cresc_tot = cresc"),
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
]
teste = Path(__file__).with_name("teste_estimar_212.py")
pegas = 0
for nome, a, b in M:
    assert rot.count(a) == 1, nome
    with tempfile.NamedTemporaryFile("w", suffix=".sh", delete=False) as f:
        f.write(rot.replace(a, b))
    r = subprocess.run([sys.executable, str(teste), f.name], capture_output=True, text=True)
    pega = r.returncode != 0
    pegas += pega
    print(f"{'PEGA   ' if pega else 'ESCAPOU'} {nome}")
print(f"MUTACOES DO ESTIMADOR: {len(M)}; pegas: {pegas}; escaparam: {len(M) - pegas}")
