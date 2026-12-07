#!/usr/bin/env python3
"""Mutacoes no rodar_cd07b_datas.sh: cada uma deve fazer o ensaio falhar. Uso: python mutar_roteiro_datas.py <pasta> <python>"""
import os, shutil, subprocess, sys, tempfile
ENT, PY = os.path.abspath(sys.argv[1]), sys.argv[2]
src = open(os.path.join(ENT, "rodar_cd07b_datas.sh"), encoding="utf-8").read()
M = [
    ("instalar sem conferir os sha256", '( cd "$ENT" && sha256sum -c --quiet SHA256SUMS )', '( true )'),
    ("coletar sem exigir a instalacao", "  coletar)\n    exige_instalado", "  coletar)\n    true"),
    ("coletar sem pedir SIM", 'confirma "Iniciar a coleta (ate 3 pedidos em andamento, com inicio espacado de 5 s, em segundo plano)?" || { echo "Nada foi gravado."; exit 0; }', 'true'),
    ("instalar sem guardar a 1.0.1", 'mv "$SCRIPT" "$ARQ/" && echo "A 1.0.1 foi guardada em $ARQ/"', 'echo "A 1.0.1 foi guardada em $ARQ/"'),
    ("avaliar sem pedir SIM", 'confirma "Gravar as datas?" || { echo "Nada foi gravado."; exit 0; }', 'true'),
    ("avaliar grava mesmo com erro na previa", '[ $rc -eq 0 ] || pare "as datas nao podem ser gravadas (codigo $rc)"', 'true'),
    ("espelho do resultado em outra pasta", 'DEST_SAIDA="$(dirname "$ENT")/cd07b_datas"', 'DEST_SAIDA="$(dirname "$ENT")/cd07b_datas_x"'),
    ("espelho sem SHA256SUMS", '&& mv "$LOGS/sums.tmp" "$d/SHA256SUMS_wsl.txt"', '&& true'),
]
escapou = []
for nome, a, b in M:
    if src.count(a) != 1:
        print(f"ERRO  '{nome}': trecho achado {src.count(a)} vezes"); escapou.append(nome); continue
    d = tempfile.mkdtemp(prefix="mutrot_datas_")
    for f in ("cd07b_datas.py",):
        shutil.copy(os.path.join(ENT, f), d)
    open(os.path.join(d, "rodar_cd07b_datas.sh"), "w", encoding="utf-8").write(src.replace(a, b))
    r = subprocess.run([PY, os.path.join(ENT, "testes", "ensaio_datas.py"), d, PY], capture_output=True, text=True, timeout=400)
    pego = r.returncode != 0
    print(("pega  " if pego else "ESCAPOU ") + nome)
    if not pego:
        escapou.append(nome)
    shutil.rmtree(d, ignore_errors=True)
print(f"MUTACOES DO ROTEIRO DATAS: {len(M) - len(escapou)} de {len(M)} pegas" + (" (escaparam: " + "; ".join(escapou) + ")" if escapou else ""))
sys.exit(1 if escapou else 0)
