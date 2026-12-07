"""Mutacoes no gerador, no modelo e no roteiro da pagina v2: cada uma deve ser pega por algum teste."""
import shutil, subprocess, sys, tempfile
from pathlib import Path
BASE = Path("entrega").resolve()
MUT = [
 ("gerador", "gerar_html_cd06_v2.py", 'if esperado != sha_kit:', 'if False:', "sem conferir o kit com o manifesto"),
 ("gerador", "gerar_html_cd06_v2.py", 'if int(mv.group(1)) != VERSAO_DIRETRIZES:', 'if False:', "aceita diretrizes v1"),
 ("gerador", "gerar_html_cd06_v2.py", 'arquivo = f"cd06_{kit}_v{VERSAO_DIRETRIZES}_rotulado.csv"', 'arquivo = f"cd06_{kit}_rotulado.csv"', "CSV sem v2 no nome"),
 ("gerador", "gerar_html_cd06_v2.py", '    if destino.exists():\n        raise Parada(f"pasta de saida', '    if False:\n        raise Parada(f"pasta de saida', "publicar sobrescreve"),
 ("gerador", "gerar_html_cd06_v2.py", '.replace("</", "<\\\\/")', '.replace("</", "</")', "sem escapar fim de script"),
 ("gerador", "gerar_html_cd06_v2.py", 'if any(r[q].strip() for r in linhas', 'if False and any(r[q].strip() for r in linhas', "aceita kit com rotulos"),
 ("gerador", "gerar_html_cd06_v2.py", 'if rotulos_do_modelo(tpl) != ROTULOS_V2:', 'if False:', "aceita modelo sem rotulos v2"),
 ("modelo", "modelo_cd06_v2.html", 'return qid === "q2" || s.q2 !== "FORA_DO_TEMA";', 'return true;', "FORA_DO_TEMA nao bloqueia Q3-Q5"),
 ("modelo", "modelo_cd06_v2.html", '"cd06_" + KIT + "_" + DIRETRIZES', '"cd06_" + KIT', "chave do navegador sem versao"),
 ("modelo", "modelo_cd06_v2.html", '      ["FORA_DO_TEMA", "não trata', '      ["FORA_TEMA", "não trata', "rotulo FORA_DO_TEMA renomeado"),
 ("roteiro", "rodar_cd06_pagina_v2.sh", 'confirma "Gravar a pagina', 'true || confirma "Gravar a pagina', "grava sem SIM"),
 ("roteiro", "rodar_cd06_pagina_v2.sh", '[ "$(sha "$DIRETRIZES")" = "$(sha_lista DIRETRIZES_ANOTACAO_26A_v2.md)" ] || pare', 'true || pare', "sem conferir as diretrizes"),
 ("roteiro", "rodar_cd06_pagina_v2.sh", 'then pare "ja existe um scripts/$f diferente', 'then echo "ja existe um scripts/$f diferente', "sobrescreve gerador diferente"),
 ("roteiro", "rodar_cd06_pagina_v2.sh", '( cd "$ENT" && sha256sum -c --quiet SHA256SUMS )', '( true )', "instalar sem conferir a pasta"),
]
def testes(d):
    r1 = subprocess.run([sys.executable, str(d / "gerar_html_cd06_v2.py"), "--self-test"], capture_output=True, text=True)
    r2 = subprocess.run(["node", "teste_nucleo_v2.cjs", str(d / "modelo_cd06_v2.html")], capture_output=True, text=True)
    r3 = subprocess.run([sys.executable, "ensaio_pagina_v2.py", str(d)], capture_output=True, text=True)
    return r1.returncode == 0 and r2.returncode == 0 and r3.returncode == 0
pegas = 0
for alvo, arq, a, b, nome in MUT:
    with tempfile.TemporaryDirectory() as td:
        d = Path(td) / "e"; shutil.copytree(BASE, d)
        s = (d / arq).read_text(encoding="utf-8")
        assert s.count(a) == 1, (nome, s.count(a))
        (d / arq).write_text(s.replace(a, b), encoding="utf-8")
        subprocess.run("sha256sum gerar_html_cd06_v2.py modelo_cd06_v2.html rodar_cd06_pagina_v2.sh DIRETRIZES_ANOTACAO_26A_v2.md > SHA256SUMS",
                       shell=True, cwd=d, check=True)
        pega = not testes(d)
        pegas += pega
        print(f"{'pega   ' if pega else 'ESCAPOU'}  {alvo}: {nome}")
print(f"MUTACOES_PAGINA_V2: {pegas} de {len(MUT)} pegas")
sys.exit(0 if pegas == len(MUT) else 1)
