#!/usr/bin/env bash
# Ensaio do roteiro rodar_cd07b_m1.sh da limpeza 1.0.1 num projeto sintetico (sem rede), no estado do WSL em 30/11:
# limpeza 1.0.0 e V-N6 1.1.0 instaladas, V-N6 1.0.0 em archive/, cd07b_textos_v2 publicada. O roteiro novo guarda as
# duas versoes em archive/, instala a 1.0.1 e a 1.1.1, publica a cd07b_textos_v3 sem tocar na v2 e sorteia da v3.
# Uso: bash ensaio_m1_101.sh <python com trafilatura 2.4.0>
set -u
PYT="$1"; NOVA=/home/claude/m1_101; M1=/home/claude/m1; COL=/home/claude/c120/cd07b_coletar_portais.py
VN6_100=/home/claude/vn6/cd07b_vn6.py; AQUI="$(cd "$(dirname "$0")" && pwd)"
BASE=$(mktemp -d)
ESP="$BASE/Users/x/Documents/doutorado_espelho/registros/2026-11-30"
ENT="$ESP/cd07b_m1_v101"; DL="$BASE/Users/x/Downloads"; mkdir -p "$ENT" "$DL"
cp "$NOVA/cd07b_limpar_textos.py" "$NOVA/cd07b_vn6.py" "$NOVA/rodar_cd07b_m1.sh" "$ENT/"
( cd "$ENT" && sha256sum cd07b_limpar_textos.py cd07b_vn6.py rodar_cd07b_m1.sh > SHA256SUMS )
R="$ENT/rodar_cd07b_m1.sh"
ok=0; falha=0
check() { if eval "$2"; then ok=$((ok+1)); echo "[ok] $1"; else falha=$((falha+1)); echo "[FALHA] $1"; fi; }
monta() {  # monta <pasta> [escala]: projeto com a v1 e o estado do WSL (1.0.0 e 1.1.0 instaladas, v2 publicada)
  "$PYT" -W ignore "$AQUI/montar_projeto_m1.py" "$M1/cd07b_limpar_textos.py" "$COL" "$VN6_100" "$1" "${2:-3}" | tail -1
  mkdir -p "$1/archive/CD07b_VN6_R100_20261130" && cp "$1/scripts/cd07b_vn6.py" "$1/archive/CD07b_VN6_R100_20261130/"
  cp "$M1/cd07b_limpar_textos.py" "$M1/cd07b_vn6.py" "$1/scripts/"
  ( cd "$1" && "$PYT" -W ignore scripts/cd07b_limpar_textos.py --processos 2 --write > /dev/null 2>&1 )
}
P="$BASE/proj"; monta "$P"
export CD07B_PROJ="$P" CD07B_PY="$PYT" CD07B_PROCESSOS=2 PYTHONWARNINGS=ignore
S=data/text_corpus/staging
check "A0 estado inicial: 1.0.0 e 1.1.0 instaladas, v2 publicada" '[ "$(sha256sum < "$P/scripts/cd07b_limpar_textos.py" | cut -c1-12)" = 7512173a5a8f ] && [ "$(sha256sum < "$P/scripts/cd07b_vn6.py" | cut -c1-12)" = a6b048a234e2 ] && [ -f "$P/$S/cd07b_textos_v2/cd07b_textos_manifesto.json" ]'
SHA_V2=$(cd "$P/$S/cd07b_textos_v2" && sha256sum * | sha256sum)

out=$(bash "$R" limpar 2>&1); check "A1 limpar antes do instalar para" '[[ "$out" == *"rode antes '"'"'instalar'"'"'"* ]] && [ ! -d "$P/$S/cd07b_textos_v3" ]'
cp "$ENT/cd07b_vn6.py" "$BASE/vn6_bak.py"; echo "# x" >> "$ENT/cd07b_vn6.py"
out=$(bash "$R" instalar 2>&1); check "A2 sha256 da pasta diferente: nada instalado" '[[ "$out" == *"nao conferem"* ]] && [ "$(sha256sum < "$P/scripts/cd07b_limpar_textos.py" | cut -c1-12)" = 7512173a5a8f ]'
cp "$BASE/vn6_bak.py" "$ENT/cd07b_vn6.py"
out=$(bash "$R" instalar 2>&1); echo "$out" | tail -5
check "A3 instalar: self-tests e instalacao" '[[ "$out" == *"INSTALACAO OK"* ]] && [[ "$out" == *"CD07b-LIMPEZA-TESTE: APROVADO"* ]] && [[ "$out" == *"CD07b-VN6-TESTE: APROVADO"* ]]'
check "A4 limpeza 1.0.0 e V-N6 1.1.0 guardadas em archive/" '[ "$(sha256sum < "$P/archive/CD07b_LIMPEZA_R100_20261130/cd07b_limpar_textos.py" | cut -c1-12)" = 7512173a5a8f ] && [ "$(sha256sum < "$P/archive/CD07b_VN6_R110_20261130/cd07b_vn6.py" | cut -c1-12)" = a6b048a234e2 ] && [[ "$out" == *"limpeza 1.0.0 guardada"* ]] && [[ "$out" == *"V-N6 1.1.0 guardada"* ]]'
check "A5 scripts instalados iguais aos do espelho" 'cmp -s "$P/scripts/cd07b_vn6.py" "$ENT/cd07b_vn6.py" && cmp -s "$P/scripts/cd07b_limpar_textos.py" "$ENT/cd07b_limpar_textos.py"'
out=$(bash "$R" instalar 2>&1); check "A6 instalar de novo: ok, sem guardar de novo" '[[ "$out" == *"INSTALACAO OK"* ]] && [[ "$out" != *"guardada em"* ]]'
P3="$BASE/proj3"; "$PYT" -W ignore "$AQUI/montar_projeto_m1.py" "$M1/cd07b_limpar_textos.py" "$COL" "$VN6_100" "$P3" 1 > /dev/null
echo "# outra" >> "$P3/scripts/cd07b_vn6.py"; cp "$M1/cd07b_limpar_textos.py" "$P3/scripts/"
out=$(CD07B_PROJ="$P3" bash "$R" instalar 2>&1); check "A7 V-N6 instalada desconhecida: nada instalado" '[[ "$out" == *"nem o 1.1.1"* ]] && [ ! -d "$P3/archive/CD07b_LIMPEZA_R100_20261130" ] && [ "$(sha256sum < "$P3/scripts/cd07b_limpar_textos.py" | cut -c1-12)" = 7512173a5a8f ]'

out=$(CD07B_SIM=nao bash "$R" limpar 2>&1); echo "$out" | grep -E "V-E2c|Total" | head -4
check "B1 previa sem SIM: V-E2 (com a V-E2c) aprovada e nada gravado" '[[ "$out" == *"V-E2: APROVADA"* ]] && [[ "$out" == *"ve2c_linhas_protegidas_so_de_um_fii"* ]] && [[ "$out" == *"ve2c_trava_ate_um_terco_por_fonte"* ]] && [[ "$out" == *"Nada foi gravado."* ]] && [ ! -d "$P/$S/cd07b_textos_v3" ]'
check "B2 barra unica com porcentagem" '[[ "$out" == *"100%"*"paginas  previa"* ]]'
check "B3 resumo com a trava e as protegidas" '[[ "$out" == *"cobertura baixa (mediana)"* ]] && [[ "$out" == *"protegidas (R2a)"* ]]'
out=$(CD07B_SIM=SIM bash "$R" limpar 2>&1); echo "$out" | tail -3
check "B4 limpar com SIM publica a v3" '[ -f "$P/$S/cd07b_textos_v3/cd07b_textos_manifesto.json" ] && [[ "$out" == *"Publicado em data/text_corpus/staging/cd07b_textos_v3"* ]]'
check "B5 a v2 ficou intacta" '[ "$(cd "$P/$S/cd07b_textos_v2" && sha256sum * | sha256sum)" = "$SHA_V2" ]'
check "B6 manifesto da v3: revisao 1.0.1, trava e protecao registradas" '"$PYT" -c "import json,sys; m=json.load(open(sys.argv[1])); assert m[\"revisao_script\"]==\"1.0.1\" and m[\"trava_cobertura\"][\"limiar\"]==0.8 and \"protecao_serie_r2a\" in m[\"molde\"] and \"cd07b_molde_protegidas_COM_TEXTO.csv\" in m[\"texto_so_no_wsl\"]" "$P/$S/cd07b_textos_v3/cd07b_textos_manifesto.json"'
check "B7 espelho sem texto (sem parquet e sem as listas com texto)" '[ -f "$ESP/cd07b_textos_v3/cd07b_textos_meta.csv" ] && [ ! -e "$ESP/cd07b_textos_v3/cd07b_textos.parquet" ] && ! ls "$ESP/cd07b_textos_v3" | grep -q COM_TEXTO && grep -q "cd07b_molde_protegidas_COM_TEXTO.csv" "$ESP/cd07b_textos_v3/SHA256SUMS_wsl.txt" && ! grep -rq "Paragrafo" "$ESP/cd07b_textos_v3"'
check "B8 sha256 do espelho confere com o WSL" '( cd "$ESP/cd07b_textos_v3" && grep -v -e parquet -e COM_TEXTO SHA256SUMS_wsl.txt | sha256sum -c --quiet - )'
check "B9 colunas novas na tabela sem texto" 'head -1 "$ESP/cd07b_textos_v3/cd07b_textos_meta.csv" | grep -q "regra_cobertura_baixa" && head -1 "$ESP/cd07b_textos_v3/cd07b_textos_meta.csv" | grep -q "molde_linhas_protegidas"'
out=$(bash "$R" limpar 2>&1); check "B10 limpar de novo mostra a v3 existente" '[[ "$out" == *"cd07b_textos_v3 ja existe"* ]]'
out=$(CD07B_SIM=SIM bash "$R" sortear 2>&1); echo "$out" | grep -E "amostra:" | head -2
check "C1 sortear grava a amostra a partir da v3" '[ -f "$P/$S/cd07b_vn6b_amostra/cd07b_vn6_pagina.html" ] && grep -q "cd07b_textos_v3" "$P/$S/cd07b_vn6b_amostra/cd07b_vn6_amostra_manifesto.json"'
check "C2 pagina fora do espelho (D2)" '[ -f "$ESP/cd07b_vn6b_amostra/cd07b_vn6_amostra.csv" ] && [ ! -e "$ESP/cd07b_vn6b_amostra/cd07b_vn6_pagina.html" ]'
"$PYT" - "$P/$S/cd07b_vn6b_amostra" "$DL/cd07b_vn6b_rotulos (1).csv" <<'PY'
import csv, json, sys
from pathlib import Path
am = Path(sys.argv[1]); sha = json.loads((am / "cd07b_vn6_amostra_manifesto.json").read_text())["amostra_sha256"]
itens = list(csv.DictReader(open(am / "cd07b_vn6_amostra.csv", encoding="utf-8-sig")))
with open(sys.argv[2], "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, quoting=csv.QUOTE_ALL)
    w.writerow(["item","url","fonte","estrato","completo","lixo","titulo_ok","observacao","amostra_sha256"])
    for x in itens:
        w.writerow([x["item"], x["url"], x["fonte"], x["estrato"], "sim", "nao", "sim", "obs de teste", sha])
PY
out=$(CD07B_DOWNLOADS="$DL" CD07B_SIM=SIM bash "$R" avaliar 2>&1); echo "$out" | grep -E "V-N6b:" | head -2
check "C3 avaliar com SIM grava a V-N6b" '[[ "$out" == *"V-N6b: APROVADA"* ]] && [ -f "$P/$S/cd07b_vn6b/cd07b_vn6.csv" ] && [ -f "$ESP/cd07b_vn6b/cd07b_vn6_resultado.csv" ]'
# D) Ctrl+C (TERM) no roteiro durante a previa: a limpeza para e nada e gravado
P2="$BASE/proj2"; monta "$P2" 12          # maior, para o TERM chegar no meio da previa
( cd "$P2" && CD07B_PROJ="$P2" bash "$R" instalar > /dev/null 2>&1 )
( CD07B_PROJ="$P2" CD07B_SIM=SIM bash "$R" limpar > "$BASE/e1.txt" 2>&1 ) &
rp=$!
for i in $(seq 1 400); do pgrep -f "cd07b_limpar_textos.py --processos" >/dev/null && [ -f "$P2/logs/cd07b_m1/progresso_limpeza.json" ] && break; sleep 0.05; done
pkill -TERM -f "bash $R limpar" ; wait $rp
sleep 1
check "D1 TERM no roteiro: a limpeza para (codigo 130) e nada e gravado" 'grep -q "codigo 130" "$BASE/e1.txt" && [ ! -d "$P2/$S/cd07b_textos_v3" ] && ! pgrep -f "cd07b_limpar_textos.py --processos" >/dev/null'
tr '\r' '\n' < "$BASE/e1.txt" | grep -v "^\[" | tail -6 | sed "s/^/   e1: /"
echo "ENSAIO: $ok de $((ok + falha)) verificacoes ok"
rm -rf "$BASE"
