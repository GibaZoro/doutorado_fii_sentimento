#!/usr/bin/env bash
# Ensaio do roteiro rodar_cd07b_l1.sh (limpeza 1.0.2) num projeto sintetico, no estado do WSL em 01/12: limpeza 1.0.1 e
# V-N6 1.1.1 instaladas, cd07b_textos_v3 publicada, amostras da V-N6 e da V-N6b gravadas. O projeto foi montado pelo
# pipeline real (coletor 1.2.0 -> extracao -> limpeza 1.0.0 -> 1.0.1), sem rede.
# Uso: bash ensaio_l1_102.sh <python com trafilatura e playwright> <projeto base> <pasta com os 3 arquivos novos>
set -u
PYT="$1"; BASEP="$2"; NOVA="$3"; AQUI="$(cd "$(dirname "$0")" && pwd)"
BASE=$(mktemp -d)
ESP="$BASE/Users/x/Documents/doutorado_espelho/registros/2026-12-01"
ENT="$ESP/cd07b_l1_v102"; DL="$BASE/Users/x/Downloads"; mkdir -p "$ENT" "$DL"
cp "$NOVA/cd07b_limpar_v4.py" "$NOVA/cd07b_vn6.py" "$NOVA/rodar_cd07b_l1.sh" "$ENT/"
( cd "$ENT" && sha256sum cd07b_limpar_v4.py cd07b_vn6.py rodar_cd07b_l1.sh > SHA256SUMS )
R="$ENT/rodar_cd07b_l1.sh"
ok=0; falha=0
check() { if eval "$2"; then ok=$((ok+1)); echo "[ok] $1"; else falha=$((falha+1)); echo "[FALHA] $1"; fi; }
S=data/text_corpus/staging
monta() {  # monta <pasta>: copia do projeto base + amostra da V-N6 (1a rodada) com 30 paginas da v3
  cp -a "$BASEP" "$1"
  mkdir -p "$1/$S/cd07b_vn6_v1_amostra"
  "$PYT" - "$1" <<'PY'
import csv, random, sys
from pathlib import Path
p = Path(sys.argv[1]) / "data/text_corpus/staging"
rows = list(csv.DictReader(open(p / "cd07b_textos_v3/cd07b_textos_meta.csv", encoding="utf-8-sig")))
random.seed(1)
with open(p / "cd07b_vn6_v1_amostra/cd07b_vn6_amostra.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(["item", "url"])
    for i, r in enumerate(random.sample(rows, 30), 1):
        w.writerow([f"{i:03d}", r["url"]])
PY
}
P="$BASE/proj"; monta "$P"
export CD07B_PROJ="$P" CD07B_PY="$PYT" PYTHONWARNINGS=ignore
dirsha() { ( cd "$1" && sha256sum * | sha256sum ); }
check "A0 estado inicial: V-N6 1.1.1 e limpeza 1.0.1 instaladas, v3 publicada, sem limpeza v4" '[ "$(sha256sum < "$P/scripts/cd07b_vn6.py" | cut -c1-12)" = 21b8c75d248a ] && [ "$(sha256sum < "$P/scripts/cd07b_limpar_textos.py" | cut -c1-12)" = 99516bcf3c79 ] && [ -f "$P/$S/cd07b_textos_v3/cd07b_textos_manifesto.json" ] && [ ! -e "$P/scripts/cd07b_limpar_v4.py" ]'
SHA_V3=$(dirsha "$P/$S/cd07b_textos_v3"); SHA_VN6B=$(dirsha "$P/$S/cd07b_vn6b_amostra")

out=$(bash "$R" limpar 2>&1); check "A1 limpar antes do instalar para" '[[ "$out" == *"rode antes '"'"'instalar'"'"'"* ]] && [ ! -d "$P/$S/cd07b_textos_v4" ]'
cp "$ENT/cd07b_vn6.py" "$BASE/vn6_bak.py"; echo "# x" >> "$ENT/cd07b_vn6.py"
out=$(bash "$R" instalar 2>&1); check "A2 sha256 da pasta diferente: nada instalado" '[[ "$out" == *"nao conferem"* ]] && [ "$(sha256sum < "$P/scripts/cd07b_vn6.py" | cut -c1-12)" = 21b8c75d248a ] && [ ! -e "$P/scripts/cd07b_limpar_v4.py" ]'
cp "$BASE/vn6_bak.py" "$ENT/cd07b_vn6.py"
out=$(bash "$R" instalar 2>&1); echo "$out" | tail -4
check "A3 instalar: self-tests e instalacao" '[[ "$out" == *"INSTALACAO OK"* ]] && [[ "$out" == *"CD07b-LIMPEZA-V4-TESTE: APROVADO"* ]] && [[ "$out" == *"CD07b-VN6C-TESTE: APROVADO"* ]]'
check "A4 V-N6 1.1.1 guardada em archive/" '[ "$(sha256sum < "$P/archive/CD07b_VN6_R111_20261201/cd07b_vn6.py" | cut -c1-12)" = 21b8c75d248a ] && [[ "$out" == *"V-N6 1.1.1 guardada"* ]]'
check "A5 scripts instalados iguais aos do espelho; limpeza 1.0.1 intacta" 'cmp -s "$P/scripts/cd07b_vn6.py" "$ENT/cd07b_vn6.py" && cmp -s "$P/scripts/cd07b_limpar_v4.py" "$ENT/cd07b_limpar_v4.py" && [ "$(sha256sum < "$P/scripts/cd07b_limpar_textos.py" | cut -c1-12)" = 99516bcf3c79 ]'
out=$(bash "$R" instalar 2>&1); check "A6 instalar de novo: ok, sem guardar de novo" '[[ "$out" == *"INSTALACAO OK"* ]] && [[ "$out" != *"guardada em"* ]]'
P3="$BASE/proj3"; monta "$P3"; echo "# outra" >> "$P3/scripts/cd07b_vn6.py"
out=$(CD07B_PROJ="$P3" bash "$R" instalar 2>&1); check "A7 V-N6 instalada desconhecida: nada instalado" '[[ "$out" == *"nem o 1.2.0"* ]] && [ ! -d "$P3/archive/CD07b_VN6_R111_20261201" ] && [ ! -e "$P3/scripts/cd07b_limpar_v4.py" ]'
P4="$BASE/proj4"; monta "$P4"; echo "# outra" > "$P4/scripts/cd07b_limpar_v4.py"
out=$(CD07B_PROJ="$P4" bash "$R" instalar 2>&1); check "A8 limpeza v4 diferente ja instalada: nada instalado" '[[ "$out" == *"diferente do desta pasta"* ]] && [ "$(sha256sum < "$P4/scripts/cd07b_vn6.py" | cut -c1-12)" = 21b8c75d248a ]'
P5="$BASE/proj5"; monta "$P5"; mv "$P5/$S/cd07b_vn6_v1_amostra" "$P5/$S/outra"
out=$(CD07B_PROJ="$P5" bash "$R" instalar 2>&1); check "A9 sem a amostra da V-N6: nada instalado" '[[ "$out" == *"amostras da V-N6 e da V-N6b nao foram encontradas"* ]] && [ ! -e "$P5/scripts/cd07b_limpar_v4.py" ]'

out=$(CD07B_SIM=nao bash "$R" limpar 2>&1); echo "$out" | grep -E "campos do texto|sha256_e_tamanho" | head -2
check "B1 previa sem SIM: V-E2d aprovada e nada gravado" '[[ "$out" == *"V-E2d: APROVADA"* ]] && [[ "$out" == *"sha256_e_tamanho_do_texto_v4: ok"* ]] && [[ "$out" == *"Nada foi gravado."* ]] && [ ! -d "$P/$S/cd07b_textos_v4" ]'
check "B2 barra unica com porcentagem" '[[ "$out" == *"100%  previa"* ]]'
out=$(CD07B_SIM=SIM bash "$R" limpar 2>&1); echo "$out" | tail -3
check "B3 limpar com SIM publica a v4" '[ -f "$P/$S/cd07b_textos_v4/cd07b_textos_manifesto.json" ] && [[ "$out" == *"Publicado em data/text_corpus/staging/cd07b_textos_v4"* ]]'
check "B4 a v3 e a amostra da V-N6b ficaram intactas" '[ "$(dirsha "$P/$S/cd07b_textos_v3")" = "$SHA_V3" ] && [ "$(dirsha "$P/$S/cd07b_vn6b_amostra")" = "$SHA_VN6B" ]'
check "B5 manifesto da v4: revisao 1.0.2, V-E2d aprovada, coletor e entrada registrados" '"$PYT" -c "import json,sys; m=json.load(open(sys.argv[1])); assert m[\"revisao_script\"]==\"1.0.2\" and m[\"ve2d_aprovada\"]==1 and m[\"coletor_sha256\"].startswith(\"b11ae1a5\") and m[\"entrada\"][\"pasta\"].endswith(\"cd07b_textos_v3\") and \"cd07b_l1_linhas_removidas_COM_TEXTO.csv\" in m[\"texto_so_no_wsl\"]" "$P/$S/cd07b_textos_v4/cd07b_textos_manifesto.json"'
check "B6 espelho sem texto (sem parquet e sem a lista das linhas removidas)" '[ -f "$ESP/cd07b_textos_v4/cd07b_textos_meta.csv" ] && [ -f "$ESP/cd07b_textos_v4/cd07b_ve2d.csv" ] && [ ! -e "$ESP/cd07b_textos_v4/cd07b_textos.parquet" ] && ! ls "$ESP/cd07b_textos_v4" | grep -q COM_TEXTO && grep -q "cd07b_l1_linhas_removidas_COM_TEXTO.csv" "$ESP/cd07b_textos_v4/SHA256SUMS_wsl.txt" && ! grep -rq "Paragrafo" "$ESP/cd07b_textos_v4"'
check "B7 sha256 do espelho confere com o WSL" '( cd "$ESP/cd07b_textos_v4" && grep -v -e parquet -e COM_TEXTO SHA256SUMS_wsl.txt | sha256sum -c --quiet - )'
check "B8 colunas novas na tabela sem texto" 'head -1 "$ESP/cd07b_textos_v4/cd07b_textos_meta.csv" | grep -q "l1_trava" && head -1 "$ESP/cd07b_textos_v4/cd07b_textos_meta.csv" | grep -q "escopo" && head -1 "$ESP/cd07b_textos_v4/cd07b_textos_meta.csv" | grep -q "sha256_extraido_v3"'
out=$(bash "$R" limpar 2>&1); check "B9 limpar de novo mostra a v4 existente" '[[ "$out" == *"cd07b_textos_v4 ja existe"* ]]'

out=$(CD07B_SIM=SIM bash "$R" sortear 2>&1); echo "$out" | grep -E "^amostra:" | head -1
check "C1 sortear grava a amostra a partir da v4, sem as amostras anteriores" '[ -f "$P/$S/cd07b_vn6c_amostra/cd07b_vn6_pagina.html" ] && grep -q "cd07b_textos_v4" "$P/$S/cd07b_vn6c_amostra/cd07b_vn6_amostra_manifesto.json" && grep -q "cd07b_vn6b_amostra" "$P/$S/cd07b_vn6c_amostra/cd07b_vn6_amostra_manifesto.json"'
check "C2 nenhuma pagina da V-N6 ou da V-N6b sorteada de novo" '"$PYT" -c "
import csv,sys
p=sys.argv[1]+\"/data/text_corpus/staging/\"
ant={r[\"url\"] for d in (\"cd07b_vn6_v1_amostra\",\"cd07b_vn6b_amostra\") for r in csv.DictReader(open(p+d+\"/cd07b_vn6_amostra.csv\",encoding=\"utf-8-sig\"))}
nova={r[\"url\"] for r in csv.DictReader(open(p+\"cd07b_vn6c_amostra/cd07b_vn6_amostra.csv\",encoding=\"utf-8-sig\"))}
assert ant and nova and not (ant & nova)" "$P"'
check "C3 pagina fora do espelho (D2)" '[ -f "$ESP/cd07b_vn6c_amostra/cd07b_vn6_amostra.csv" ] && [ ! -e "$ESP/cd07b_vn6c_amostra/cd07b_vn6_pagina.html" ]'
out=$("$PYT" "$AQUI/testar_pagina_vn6c.py" "$P/$S/cd07b_vn6c_amostra/cd07b_vn6_pagina.html" "$DL/cd07b_vn6c_rotulos (1).csv" "$BASE/pag.png" 2>&1 | grep -v "agent-proxy\|^- \|^Allowed\|^Use the")
echo "$out" | tail -1
check "C4 pagina respondida no Chrome (cliques) e CSV baixado pelo botao" '[[ "$out" == *"PAGINA-VN6C-TESTE: APROVADO"* ]] && [ -f "$DL/cd07b_vn6c_rotulos (1).csv" ]'
out=$(CD07B_DOWNLOADS="$DL" CD07B_SIM=SIM bash "$R" avaliar 2>&1); echo "$out" | grep -E "V-N6c:|subcorpus video" | head -2
check "C5 avaliar com SIM grava a V-N6c (CSV da pasta Downloads)" '[[ "$out" == *"V-N6c: APROVADA"* ]] && [[ "$out" == *"subcorpus video (descritivo)"* ]] && [ -f "$P/$S/cd07b_vn6c/cd07b_vn6.csv" ] && [ -f "$ESP/cd07b_vn6c/cd07b_vn6_resultado.csv" ] && [ ! -e "$ESP/cd07b_vn6c/cd07b_vn6_observacoes.csv" ]'

# D) Ctrl+C (TERM) no roteiro durante a previa: a limpeza para e nada e gravado (v3 grande: 100 copias)
P2="$BASE/proj2"; monta "$P2"
"$PYT" - "$P2" <<'PY'
import hashlib, json, sys
from pathlib import Path
import pandas as pd
p = Path(sys.argv[1]) / "data/text_corpus/staging/cd07b_textos_v3"
d = pd.read_parquet(p / "cd07b_textos.parquet")
g = pd.concat([d.assign(url=d["url"] + f"?c={k}") for k in range(100)], ignore_index=True)
g.to_parquet(p / "cd07b_textos.parquet", index=False)
m = pd.read_csv(p / "cd07b_textos_meta.csv", dtype=str, keep_default_na=False, encoding="utf-8-sig")
pd.concat([m.assign(url=m["url"] + f"?c={k}") for k in range(100)], ignore_index=True).to_csv(
    p / "cd07b_textos_meta.csv", index=False, encoding="utf-8-sig")
man = json.loads((p / "cd07b_textos_manifesto.json").read_text())
for n in ("cd07b_textos.parquet", "cd07b_textos_meta.csv"):
    man["outputs_sha256"][n] = hashlib.sha256((p / n).read_bytes()).hexdigest()
(p / "cd07b_textos_manifesto.json").write_text(json.dumps(man))
PY
( cd "$P2" && CD07B_PROJ="$P2" bash "$R" instalar > /dev/null 2>&1 )
( CD07B_PROJ="$P2" CD07B_SIM=SIM bash "$R" limpar > "$BASE/e1.txt" 2>&1 ) &
rp=$!
for i in $(seq 1 600); do grep -q '"limpando"' "$P2/logs/cd07b_l1/progresso_limpeza_v4.json" 2>/dev/null && break; sleep 0.05; done
pkill -TERM -f "bash $R limpar" ; wait $rp
sleep 1
check "D1 TERM no roteiro: a limpeza para (codigo 130), nada e gravado e nao sobra pasta temporaria" 'grep -q "codigo 130" "$BASE/e1.txt" && [ ! -d "$P2/$S/cd07b_textos_v4" ] && ! ls -a "$P2/$S" | grep -q limpeza_v4_tmp && ! pgrep -f "cd07b_limpar_v4.py --progresso" >/dev/null'
tr '\r' '\n' < "$BASE/e1.txt" | grep -v "^\[" | tail -5 | sed "s/^/   e1: /"
echo "ENSAIO: $ok de $((ok + falha)) verificacoes ok"
rm -rf "$BASE"
