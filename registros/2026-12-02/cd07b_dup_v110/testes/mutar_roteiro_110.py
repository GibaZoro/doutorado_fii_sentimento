#!/usr/bin/env python3
"""Mutacoes do rodar_cd07b_dup.sh 1.1.0: cada uma deve fazer o ensaio reprovar. Uso: mutar_roteiro_110.py <pasta da entrega> <python>"""
import hashlib, pathlib, shutil, subprocess, sys, tempfile
ENT = pathlib.Path(sys.argv[1]).resolve(); PY = sys.argv[2]
ORIG = (ENT / "rodar_cd07b_dup.sh").read_text(encoding="utf-8")
MUT = [
    ("regra volta a todas", "REGRA=entre_fontes ", "REGRA=todas "),
    ("avaliar pega o CSV da S2a", 'ROT=$(ls -t "$DOWNLOADS"/cd07b_dup_s4b_rotulos*.csv', 'ROT=$(ls -t "$DOWNLOADS"/cd07b_dup_rotulos*.csv'),
    ("sem a trava do resultado da S2a", '[ -f "$RES_S2A" ] && grep -q "NENHUM LIMIAR VALIDADO" "$RES_S2A" \\', 'true \\'),
    ("1.0.0 nao vai para archive", 'mkdir -p "$ARQ" && cp "$SCRIPT" "$ARQ/cd07b_dup.py" && [ "$(sha "$ARQ/cd07b_dup.py")" = "$SHA_100" ] \\', 'true \\'),
    ("instala por cima de script desconhecido", '[ "$(sha "$SCRIPT")" = "$SHA_100" ] || pare "ja existe um $SCRIPT diferente (nem a 1.0.0 nem a 1.1.0); nada foi instalado"', 'true'),
    ("cd07b_casca.py instalado sem conferir", '  [ -n "$SHA_CASCA" ] && [ "$(sha "$CASCA")" = "$SHA_CASCA" ] || pare "o $CASCA instalado nao e o desta pasta; rode antes \'instalar\'."\n', ''),
    ("espelho da S4b na pasta da S2a", 'DEST_SAIDA="$(dirname "$ENT")/cd07b_dup_s4b"', 'DEST_SAIDA="$(dirname "$ENT")/cd07b_dup"'),
    ("gravacao do calcular sem a regra", '--lote "$LOTE" --regra "$REGRA" --write \\', '--lote "$LOTE" --write \\'),
    ("casca_avaliar pega qualquer CSV", 'ROT=$(ls -t "$DOWNLOADS"/cd07b_casca_rotulos*.csv', 'ROT=$(ls -t "$DOWNLOADS"/*.csv'),
    ("espelho da casca com a pagina", 'espelho "$CAND" "$DEST_CAND" cd07b_casca_grupos.csv', 'espelho "$CAND" "$DEST_CAND" cd07b_casca_pagina.html cd07b_casca_grupos.csv'),
]
pegas, linhas = 0, []
for nome, a, b in MUT:
    if ORIG.count(a) != 1:
        linhas.append(f"ERRO  {nome}: trecho encontrado {ORIG.count(a)} vezes"); continue
    with tempfile.TemporaryDirectory() as td:
        d = pathlib.Path(td) / "entrega"
        shutil.copytree(ENT, d)
        (d / "rodar_cd07b_dup.sh").write_text(ORIG.replace(a, b), encoding="utf-8")
        nomes = ["cd07b_dup.py", "cd07b_casca.py", "rodar_cd07b_dup.sh"]
        (d / "SHA256SUMS").write_text("".join(f"{hashlib.sha256((d / n).read_bytes()).hexdigest()}  {n}\n" for n in nomes))
        r = subprocess.run(["bash", str(d / "testes/ensaio_dup_110.sh"), str(d), PY], capture_output=True, text=True, timeout=1200)
        peg = r.returncode != 0
        pegas += peg
        falhas = [l[6:] for l in r.stdout.splitlines() if l.startswith("FALHA")]
        linhas.append(("pega    " if peg else "ESCAPOU ") + f"{nome}: {falhas[:2]}")
print("\n".join(linhas))
print(f"MUTACOES DO ROTEIRO 1.1.0: {pegas} de {len(MUT)} pegas")
sys.exit(0 if pegas == len(MUT) else 1)
