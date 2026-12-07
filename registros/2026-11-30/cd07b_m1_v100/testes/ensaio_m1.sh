#!/usr/bin/env bash
# Ensaio do roteiro rodar_cd07b_m1.sh num projeto sintetico (sem rede), com o Python que tem trafilatura 2.4.0.
set -u
PYT="$1"; M1=/home/claude/m1; COL=/home/claude/c120/cd07b_coletar_portais.py; VN6_100=/home/claude/vn6/cd07b_vn6.py
BASE=$(mktemp -d)
ESP="$BASE/Users/x/Documents/doutorado_espelho/registros/2026-11-30"
ENT="$ESP/cd07b_m1_v100"; DL="$BASE/Users/x/Downloads"; mkdir -p "$ENT" "$DL"
cp "$M1/cd07b_limpar_textos.py" "$M1/cd07b_vn6.py" "$M1/rodar_cd07b_m1.sh" "$ENT/"
( cd "$ENT" && sha256sum cd07b_limpar_textos.py cd07b_vn6.py rodar_cd07b_m1.sh > SHA256SUMS )
R="$ENT/rodar_cd07b_m1.sh"
ok=0; falha=0
check() { if eval "$2"; then ok=$((ok+1)); echo "[ok] $1"; else falha=$((falha+1)); echo "[FALHA] $1"; fi; }
monta() { "$PYT" -W ignore montar_projeto_m1.py "$M1/cd07b_limpar_textos.py" "$COL" "$VN6_100" "$1" "$2" | tail -1; }
P="$BASE/proj"; monta "$P" 3
export CD07B_PROJ="$P" CD07B_PY="$PYT" CD07B_PROCESSOS=2 PYTHONWARNINGS=ignore
S=data/text_corpus/staging

out=$(bash "$R" limpar 2>&1); check "A0 limpar antes do instalar para" '[[ "$out" == *"rode antes '"'"'instalar'"'"'"* ]]'
cp "$ENT/cd07b_vn6.py" /tmp/vn6_bak.py; echo "# x" >> "$ENT/cd07b_vn6.py"
out=$(bash "$R" instalar 2>&1); check "A1 sha256 da pasta diferente para a instalacao" '[[ "$out" == *"nao conferem"* ]] && [ ! -f "$P/scripts/cd07b_limpar_textos.py" ]'
cp /tmp/vn6_bak.py "$ENT/cd07b_vn6.py"
out=$(bash "$R" instalar 2>&1); echo "$out" | tail -4
check "A2 instalar" '[[ "$out" == *"INSTALACAO OK"* ]] && [[ "$out" == *"CD07b-LIMPEZA-TESTE: APROVADO"* ]] && [[ "$out" == *"CD07b-VN6-TESTE: APROVADO"* ]]'
check "A3 V-N6 1.0.0 guardada em archive" '[ "$(sha256sum "$P/archive/CD07b_VN6_R100_20261130/cd07b_vn6.py" | cut -d" " -f1)" = "$(sha256sum "$VN6_100" | cut -d" " -f1)" ]'
check "A4 scripts instalados iguais aos do espelho" 'cmp -s "$P/scripts/cd07b_vn6.py" "$ENT/cd07b_vn6.py" && cmp -s "$P/scripts/cd07b_limpar_textos.py" "$ENT/cd07b_limpar_textos.py"'
out=$(bash "$R" instalar 2>&1); check "A5 instalar de novo" '[[ "$out" == *"INSTALACAO OK"* ]] && [[ "$out" != *"guardada em"* ]]'
out=$(CD07B_SIM=nao bash "$R" limpar 2>&1); echo "$out" | grep -E "V-E2|Total|investnews \|" | head -4
check "B1 previa da limpeza, sem SIM nada gravado" '[[ "$out" == *"V-E2: APROVADA"* ]] && [[ "$out" == *"Nada foi gravado."* ]] && [ ! -d "$P/$S/cd07b_textos_v2" ]'
check "B2 barra unica com porcentagem" '[[ "$out" == *"100%"*"paginas  previa"* ]]'
out=$(CD07B_SIM=SIM bash "$R" limpar 2>&1); echo "$out" | tail -3
check "B3 limpar com SIM publica a v2" '[ -f "$P/$S/cd07b_textos_v2/cd07b_textos_manifesto.json" ] && [[ "$out" == *"Publicado em"* ]]'
check "B4 espelho sem texto (sem parquet e sem a lista do molde)" '[ -f "$ESP/cd07b_textos_v2/cd07b_textos_meta.csv" ] && [ ! -e "$ESP/cd07b_textos_v2/cd07b_textos.parquet" ] && ! ls "$ESP/cd07b_textos_v2" | grep -q COM_TEXTO && grep -q "cd07b_textos.parquet" "$ESP/cd07b_textos_v2/SHA256SUMS_wsl.txt" && ! grep -rq "Paragrafo" "$ESP/cd07b_textos_v2"'
check "B5 sha256 do espelho confere com o WSL" '( cd "$ESP/cd07b_textos_v2" && grep -v -e parquet -e COM_TEXTO SHA256SUMS_wsl.txt | sha256sum -c --quiet - )'
out=$(bash "$R" limpar 2>&1); check "B6 limpar de novo mostra a v2 existente" '[[ "$out" == *"ja existe"* ]] && [[ "$out" == *"V-E2: APROVADA"* ]]'
out=$(CD07B_SIM=SIM bash "$R" sortear 2>&1); echo "$out" | grep -E "amostra:" | head -2
check "C1 sortear grava amostra e pagina" '[ -f "$P/$S/cd07b_vn6b_amostra/cd07b_vn6_pagina.html" ] && [[ "$out" == *"extras do molde"* ]]'
check "C2 pagina fora do espelho (D2)" '[ -f "$ESP/cd07b_vn6b_amostra/cd07b_vn6_amostra.csv" ] && [ ! -e "$ESP/cd07b_vn6b_amostra/cd07b_vn6_pagina.html" ]'
out=$(bash "$R" avaliar 2>&1); check "C3 avaliar sem CSV para" '[[ "$out" == *"nao encontrado"* ]]'
"$PYT" - "$P/$S/cd07b_vn6b_amostra" "$DL/cd07b_vn6b_rotulos (1).csv" <<'PY'
import csv, json, sys
from pathlib import Path
am = Path(sys.argv[1]); sha = json.loads((am / "cd07b_vn6_amostra_manifesto.json").read_text())["amostra_sha256"]
itens = list(csv.DictReader(open(am / "cd07b_vn6_amostra.csv", encoding="utf-8-sig")))
with open(sys.argv[2], "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, quoting=csv.QUOTE_ALL)
    w.writerow(["item","url","fonte","estrato","completo","lixo","titulo_ok","observacao","amostra_sha256"])
    for x in itens:
        w.writerow([x["item"], x["url"], x["fonte"], x["estrato"], "sim", "nao", "sim", "obs de teste com texto", sha])
PY
out=$(CD07B_SIM=SIM bash "$R" avaliar 2>&1); echo "$out" | grep -E "V-N6b:|decisao" | head -3
check "C4 avaliar com SIM grava a V-N6b" '[[ "$out" == *"V-N6b: APROVADA"* ]] && [ -f "$P/$S/cd07b_vn6b/cd07b_vn6.csv" ] && [ -f "$ESP/cd07b_vn6b/cd07b_vn6_resultado.csv" ]'
check "C5 observacoes so no WSL" '[ ! -e "$ESP/cd07b_vn6b/cd07b_vn6_observacoes.csv" ] && [ -f "$P/$S/cd07b_vn6b/cd07b_vn6_observacoes.csv" ]'
check "C6 logs copiados para o espelho, sem texto" '[ -d "$ENT/logs" ] && ! grep -rq "Paragrafo" "$ENT/logs"'

# D) SIGTERM no meio da gravacao: nada publicado, sem pasta temporaria
P2="$BASE/proj2"; monta "$P2" 8
( cd "$P2" && mkdir -p logs && cp "$P/scripts/"cd07b_*.py scripts/ )
( cd "$P2" && exec "$PYT" -u scripts/cd07b_limpar_textos.py --processos 2 --progresso logs/p.json --write > logs/term.txt 2>&1 ) &
pid=$!
for i in $(seq 1 200); do [ -f "$P2/logs/p.json" ] && grep -q '"feitos": [1-9]' "$P2/logs/p.json" && break; sleep 0.05; done
kill -TERM $pid; wait $pid; rc=$?
check "D1 SIGTERM: codigo 130, nada publicado, sem pasta temporaria" '[ $rc -eq 130 ] && [ ! -d "$P2/$S/cd07b_textos_v2" ] && ! ls -a "$P2/$S" | grep -q limpeza_tmp && grep -q INTERROMPIDO "$P2/logs/term.txt"'
# E) Ctrl+C (TERM) no roteiro durante a previa: a limpeza para e nada e gravado
( cd "$P2" && CD07B_PROJ="$P2" bash "$R" instalar > /dev/null 2>&1 )
( CD07B_PROJ="$P2" CD07B_SIM=SIM bash "$R" limpar > "$BASE/e1.txt" 2>&1 ) &
rp=$!
for i in $(seq 1 200); do [ -f "$P2/logs/cd07b_m1/progresso_limpeza.json" ] && grep -q '"feitos": [1-9]' "$P2/logs/cd07b_m1/progresso_limpeza.json" && break; sleep 0.05; done
pkill -TERM -f "bash $R limpar" ; wait $rp
check "E1 TERM no roteiro: a previa para e nada e gravado" 'grep -q "codigo 130" "$BASE/e1.txt" && [ ! -d "$P2/$S/cd07b_textos_v2" ] && ! pgrep -f "cd07b_limpar_textos.py --processos" >/dev/null'
# F) V-E2 reprovada (texto da v1 diferente da re-extracao): o roteiro para sem gravar
"$PYT" - "$P2/$S/cd07b_textos_v1" <<'PY'
import sys, json, hashlib, pandas as pd
from pathlib import Path
v1 = Path(sys.argv[1]); u = "https://investnews.com.br/noticia-3/"
pq = pd.read_parquet(v1 / "cd07b_textos.parquet"); pq.loc[pq["url"] == u, "texto"] += " alterado"
mm = pd.read_csv(v1 / "cd07b_textos_meta.csv", dtype=str, keep_default_na=False, encoding="utf-8-sig")
mm.loc[mm["url"] == u, "sha256_extraido"] = hashlib.sha256(pq.loc[pq["url"] == u, "texto"].iloc[0].encode()).hexdigest()
pq.to_parquet(v1 / "cd07b_textos.parquet", index=False)
import csv, io
b = io.StringIO(); w = csv.DictWriter(b, fieldnames=list(mm.columns), quoting=csv.QUOTE_ALL, lineterminator="\r\n"); w.writeheader(); w.writerows(mm.to_dict("records"))
(v1 / "cd07b_textos_meta.csv").write_bytes(("﻿" + b.getvalue()).encode())
man = json.loads((v1 / "cd07b_textos_manifesto.json").read_text())
for n in ("cd07b_textos.parquet", "cd07b_textos_meta.csv"):
    man["outputs_sha256"][n] = hashlib.sha256((v1 / n).read_bytes()).hexdigest()
(v1 / "cd07b_textos_manifesto.json").write_text(json.dumps(man))
PY
out=$(CD07B_PROJ="$P2" CD07B_SIM=SIM bash "$R" limpar 2>&1)
check "F1 V-E2 reprovada: PARE e nada gravado" '[[ "$out" == *"FALHOU"* ]] && [[ "$out" == *"PARE: a previa parou (codigo 3)"* ]] && [ ! -d "$P2/$S/cd07b_textos_v2" ]'
echo "ENSAIO: $ok de $((ok + falha)) verificacoes ok"
rm -rf "$BASE"
