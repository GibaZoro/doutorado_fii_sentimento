#!/usr/bin/env bash
# Ensaio do rodar_cd07b_dup.sh num projeto falso (sem rede, sem o projeto real). Uso: bash ensaio_dup.sh <pasta da entrega> <python>
set -u
ENTREGA="$(cd "$1" && pwd)"; PYE="$2"
B=$(mktemp -d); OK=0; FA=0
ENT="$B/win/Users/X/Documents/doutorado_espelho/registros/2026-12-01/cd07b_dup_v101"
DL="$B/win/Users/X/Downloads"; PR="$B/proj"; DATA="$(dirname "$ENT")"
mkdir -p "$ENT" "$DL" "$PR"
cp -r "$ENTREGA"/. "$ENT/"
"$PYE" "$ENTREGA/testes/gerar_entrada_ensaio.py" "$PR" > /dev/null
export DUP_PROJ="$PR" DUP_PY="$PYE" DUP_SEM_ABRIR=1
R="$ENT/rodar_cd07b_dup.sh"
ver() { if eval "$2"; then OK=$((OK+1)); echo "ok    $1"; else FA=$((FA+1)); echo "FALHA $1"; fi; }
out=$(bash "$R" 2>&1); rc=$?
ver "sem modo: mostra o uso" '[ $rc -eq 2 ] && grep -q "instalar" <<<"$out"'
out=$(bash "$R" instalar 2>&1)
ver "instalar" 'grep -q "INSTALACAO OK" <<<"$out" && [ "$(sha256sum "$PR/scripts/cd07b_dup.py" | cut -c1-64)" = "$(awk "\$2==\"cd07b_dup.py\"{print \$1}" "$ENT/SHA256SUMS")" ]'
out=$(DUP_SIM=SIM bash "$R" calcular 2>&1)
ver "calcular sem V-N6d para" 'grep -q "V-N6d ainda nao foi gravada" <<<"$out" && [ ! -d "$PR/data/text_corpus/staging/cd07b_dup_calculo_v1" ]'
mkdir -p "$PR/data/text_corpus/staging/cd07b_vn6c" "$PR/data/text_corpus/staging/cd07b_vn6d"
echo "V-N6c: APROVADA (56 de 60)" > "$PR/data/text_corpus/staging/cd07b_vn6c/cd07b_vn6_resumo.txt"
out=$(DUP_SIM=SIM bash "$R" calcular 2>&1)
ver "V-N6c aprovada nao basta" 'grep -q "V-N6d ainda nao foi gravada" <<<"$out"'
echo "V-N6d: REPROVADA" > "$PR/data/text_corpus/staging/cd07b_vn6d/cd07b_vn6d_resumo.txt"
out=$(DUP_SIM=SIM bash "$R" calcular 2>&1)
ver "calcular com V-N6d reprovada para" 'grep -q "V-N6d nao foi aprovada" <<<"$out"'
printf "x\n\nV-N6d: APROVADA\n" > "$PR/data/text_corpus/staging/cd07b_vn6d/cd07b_vn6d_resumo.txt"
out=$(DUP_SIM=NAO bash "$R" calcular 2>&1)
ver "calcular sem SIM nao grava" 'grep -q "Nada foi gravado" <<<"$out" && grep -q "limiar 0,5" <<<"$out" && [ ! -d "$PR/data/text_corpus/staging/cd07b_dup_calculo_v1" ]'
out=$(DUP_SIM=SIM bash "$R" calcular 2>&1)
ver "calcular grava" '[ -f "$PR/data/text_corpus/staging/cd07b_dup_calculo_v1/cd07b_dup_paginas.csv" ] && grep -q "Proximo passo" <<<"$out"'
ver "barra chega a 100%" 'grep -q "100%" <<<"$out" && grep -q "\"terminado\": true" "$PR/logs/cd07b_dup/progresso.json"'
ver "espelho do calculo conferido" '( cd "$DATA/cd07b_dup_calculo" && sha256sum -c --quiet SHA256SUMS_wsl.txt ) && [ $(ls "$DATA/cd07b_dup_calculo" | wc -l) -eq 6 ]'
ver "espelho do calculo sem texto" '! grep -rq "qz" "$DATA/cd07b_dup_calculo"'
ver "pares do mesmo instante comparados (S3b)" 'grep -q "pares no mesmo instante com J >= 0,5: 4 (4 paginas) - comparados" <<<"$out"'
ver "entrada e a v5 e lote comparar no manifesto" 'grep -q "cd07b_textos_v5" "$PR/data/text_corpus/staging/cd07b_dup_calculo_v1/cd07b_dup_calculo_manifesto.json" && grep -q "\"lote\": \"comparar\"" "$PR/data/text_corpus/staging/cd07b_dup_calculo_v1/cd07b_dup_calculo_manifesto.json"'
ver "a v4 nao foi lida" '! grep -q "cd07b_textos_v4" "$PR/data/text_corpus/staging/cd07b_dup_calculo_v1/cd07b_dup_calculo_manifesto.json"'
ver "escopo secundario comparado so dentro dele" '"$PYE" -c "import csv,sys; p=list(csv.DictReader(open(sys.argv[1],encoding=\"utf-8-sig\"))); s=[r for r in p if r[\"escopo\"]==\"secundario\"]; x=[r for r in p if \"i.br/s1\" in r[\"url_a\"]+r[\"url_b\"]]; sys.exit(0 if len(s)==1 and not x else 1)" "$PR/data/text_corpus/staging/cd07b_dup_calculo_v1/cd07b_dup_pares.csv"'
out=$(DUP_SIM=SIM bash "$R" calcular 2>&1)
ver "calcular de novo nao refaz" 'grep -q "ja foi gravado" <<<"$out"'
out=$(DUP_SIM=SIM bash "$R" sortear 2>&1)
ver "sortear grava amostra e pagina" '[ -f "$PR/data/text_corpus/staging/cd07b_dup_auditoria/cd07b_dup_pagina.html" ] && grep -q "Pagina:" <<<"$out"'
ver "espelho da auditoria sem chave nem pagina" '[ -f "$DATA/cd07b_dup_auditoria/cd07b_dup_auditoria.csv" ] && [ ! -e "$DATA/cd07b_dup_auditoria/cd07b_dup_auditoria_chave.csv" ] && [ ! -e "$DATA/cd07b_dup_auditoria/cd07b_dup_pagina.html" ] && ! grep -rqi "jaccard\|faixa" "$DATA/cd07b_dup_auditoria/cd07b_dup_auditoria.csv"'
out=$(DUP_SIM=SIM bash "$R" avaliar 2>&1)
ver "avaliar sem CSV para" 'grep -q "nao encontrado" <<<"$out"'
"$PYE" - "$PR/data/text_corpus/staging/cd07b_dup_auditoria" "$DL/cd07b_dup_rotulos.csv" <<'PY'
import csv, json, sys
a = sys.argv[1]
ch = {r["item"]: r for r in csv.DictReader(open(f"{a}/cd07b_dup_auditoria_chave.csv", encoding="utf-8"))}
am = list(csv.DictReader(open(f"{a}/cd07b_dup_auditoria.csv", encoding="utf-8")))
sha = json.load(open(f"{a}/cd07b_dup_auditoria_manifesto.json"))["amostra_sha256"]
with open(sys.argv[2], "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(["item", "url_texto1", "url_texto2", "mesma_noticia", "observacao", "amostra_sha256"])
    for r in am:
        w.writerow([r["item"], r["url_texto1"], r["url_texto2"], "sim" if float(ch[r["item"]]["jaccard"]) >= 0.5 else "nao", "OBS_SECRETA", sha])
PY
out=$(DUP_SIM=SIM bash "$R" avaliar 2>&1)
ver "avaliar grava com limiar 0,5" 'grep -q "LIMIAR 0,5 VALIDADO" <<<"$out" && [ -f "$PR/data/text_corpus/registry/cd07b_dup_v1/cd07b_dup_marcas.csv" ]'
ver "espelho final conferido e sem observacoes" '( cd "$DATA/cd07b_dup" && sha256sum -c --quiet SHA256SUMS_wsl.txt ) && [ -f "$DATA/cd07b_dup/cd07b_dup_marcas.csv" ] && ! grep -rq "OBS_SECRETA\|qz" "$DATA/cd07b_dup"'
out=$(DUP_SIM=SIM bash "$R" avaliar 2>&1)
ver "avaliar de novo nao refaz" 'grep -q "ja foi gravada" <<<"$out"'
echo "# alterado" >> "$PR/scripts/cd07b_dup.py"
out=$(bash "$R" instalar 2>&1)
ver "instalar nao sobrescreve script diferente" 'grep -q "ja existe um scripts/cd07b_dup.py diferente" <<<"$out"'
out=$(bash "$R" sortear 2>&1)
ver "script alterado: os modos param" 'grep -q "nao e o desta pasta" <<<"$out"'
rm -rf "$B"
echo "ENSAIO: $OK de $((OK+FA)) verificacoes"
[ $FA -eq 0 ]
