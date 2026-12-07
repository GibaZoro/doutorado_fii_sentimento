"""Ensaio do roteiro rodar_cd06_pagina_v2.sh num projeto falso (sem dados reais)."""
import csv, hashlib, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
ENT_SRC = Path(sys.argv[1]).resolve()
n, falhas = 0, []
def checa(c, nome):
    global n
    n += 1
    if not c:
        falhas.append(nome); print("  FALHOU:", nome)
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def novo_projeto():
    td = Path(tempfile.mkdtemp())
    raiz = td / "proj"; (raiz / "scripts").mkdir(parents=True); (raiz / ".venv_gilberto/bin").mkdir(parents=True)
    os.symlink(sys.executable, raiz / ".venv_gilberto/bin/python")
    am = raiz / "data/text_corpus/registry/cd06_v1_amostras"; am.mkdir(parents=True)
    cab = ["item","verificacao","texto","contexto_antes","contexto_depois","q1","q2","q3","q4","q5","observacao"]
    with open(am / "kit_padrao_A.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cab); w.writeheader()
        for k in range(1, 6):
            w.writerow({**{c: "" for c in cab}, "item": str(k), "verificacao": f"cc{k:08d}", "texto": f"Frase {k}."})
    (am / "cd06_amostras_manifesto.json").write_text(json.dumps({"outputs_sha256": {"kit_padrao_A.csv": sha(am / "kit_padrao_A.csv")}}))
    (raiz / "scripts/gerar_html_cd06.py").write_text("# 1.0.0 falso\n")
    ent = td / "esp/registros/2026-12-02/cd06_pagina_v2_v100"; shutil.copytree(ENT_SRC, ent)
    return td, raiz, ent
def roda(raiz, ent, modo, entrada=""):
    r = subprocess.run(["bash", str(ent / "rodar_cd06_pagina_v2.sh"), modo], cwd=raiz, input=entrada,
                       capture_output=True, text=True, env={**os.environ, "PATH": "/usr/bin:/bin"})
    return r.returncode, r.stdout + r.stderr
td, raiz, ent = novo_projeto()
v1 = sha(raiz / "scripts/gerar_html_cd06.py")
rc, out = roda(raiz, ent, "gerar_A")
checa(rc != 0 and "rode antes 'instalar'" in out, "gerar_A antes de instalar para")
rc, out = roda(raiz, ent, "instalar")
checa(rc == 0 and "INSTALACAO OK" in out and "APROVADO" in out, "instalar ok")
checa(sha(raiz / "scripts/gerar_html_cd06.py") == v1, "gerador 1.0.0 nao muda")
rc, out = roda(raiz, ent, "gerar_A", "nao\n")
checa(rc == 0 and "PREVIA OK" in out and "Nada foi gravado" in out, "sem SIM nada e gravado")
checa(not (raiz / "data/text_corpus/registry/cd06_v2_pagina_padrao_A").exists(), "sem SIM sem pasta")
rc, out = roda(raiz, ent, "gerar_A", "SIM\n")
saida = raiz / "data/text_corpus/registry/cd06_v2_pagina_padrao_A"
dest = ent.parent / "cd06_pagina_padrao_A_v2"
checa(rc == 0 and "PAGINA_GRAVADA" in out, "gerar_A grava")
checa((saida / "rotulagem_padrao_A_v2.html").exists() and (saida / "cd06_pagina_manifesto.json").exists(), "pagina e manifesto")
checa((dest / "rotulagem_padrao_A_v2.html").exists() and sha(dest / "rotulagem_padrao_A_v2.html") == sha(saida / "rotulagem_padrao_A_v2.html"), "copia no espelho igual")
r = subprocess.run(["sha256sum", "-c", "--quiet", "SHA256SUMS_wsl.txt"], cwd=dest, capture_output=True)
checa(r.returncode == 0, "SHA256SUMS_wsl do espelho confere")
checa("Abra no navegador:" in out, "sem explorer.exe mostra o caminho")
man = json.loads((saida / "cd06_pagina_manifesto.json").read_text())
checa(man["itens"] == 5 and man["diretrizes_sha256"] == sha(ent / "DIRETRIZES_ANOTACAO_26A_v2.md"), "manifesto com itens e diretrizes")
rc, out = roda(raiz, ent, "gerar_A", "SIM\n")
checa(rc == 0 and "ja foi gravada" in out, "segunda vez nao regrava")
rc, out = roda(raiz, ent, "abrir")
checa(rc == 0 and "rotulagem_padrao_A_v2.html" in out, "abrir")
# diretrizes adulteradas
td2, raiz2, ent2 = novo_projeto()
roda(raiz2, ent2, "instalar")
with open(ent2 / "DIRETRIZES_ANOTACAO_26A_v2.md", "a") as f: f.write("x\n")
rc, out = roda(raiz2, ent2, "gerar_A", "SIM\n")
checa(rc != 0 and "diretrizes v2 da pasta nao conferem" in out, "diretrizes adulteradas param")
rc, out = roda(raiz2, ent2, "instalar")
checa(rc != 0 and "sha256 da pasta do espelho nao conferem" in out, "instalar com pasta adulterada para")
# kit diferente do manifesto
td3, raiz3, ent3 = novo_projeto()
roda(raiz3, ent3, "instalar")
with open(raiz3 / "data/text_corpus/registry/cd06_v1_amostras/kit_padrao_A.csv", "a") as f: f.write("")
k = raiz3 / "data/text_corpus/registry/cd06_v1_amostras/kit_padrao_A.csv"
k.write_text(k.read_text().replace("Frase 3.", "Frase 3 mudada."))
rc, out = roda(raiz3, ent3, "gerar_A", "SIM\n")
checa(rc != 0 and "nao confere com o manifesto" in out and not (raiz3 / "data/text_corpus/registry/cd06_v2_pagina_padrao_A").exists(), "kit adulterado para sem gravar")
# gerador diferente ja instalado
td4, raiz4, ent4 = novo_projeto()
(raiz4 / "scripts/gerar_html_cd06_v2.py").write_text("# outro\n")
rc, out = roda(raiz4, ent4, "instalar")
checa(rc != 0 and "ja existe um scripts/gerar_html_cd06_v2.py diferente" in out, "nao sobrescreve gerador diferente")
for t in (td, td2, td3, td4): shutil.rmtree(t)
print(f"ENSAIO_PAGINA_V2: {'APROVADO' if not falhas else 'REPROVADO'} ({n - len(falhas)} de {n})")
sys.exit(1 if falhas else 0)
