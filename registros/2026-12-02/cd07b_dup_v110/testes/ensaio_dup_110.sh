#!/usr/bin/env bash
# Ensaio do rodar_cd07b_dup.sh 1.1.0 num projeto falso (sem rede, sem o projeto real), partindo do estado de 01/12:
# cd07b_dup.py 1.0.0 instalado e a S2a gravada sem limiar validado.
# Uso: bash ensaio_dup_110.sh <pasta da entrega> <python>
set -u
ENTREGA="$(cd "$1" && pwd)"; PYE="$2"
B=$(mktemp -d); OK=0; FA=0
ENT="$B/win/Users/X/Documents/doutorado_espelho/registros/2026-12-02/cd07b_dup_v110"
DL="$B/win/Users/X/Downloads"; PR="$B/proj"; DATA="$(dirname "$ENT")"
S=data/text_corpus/staging; RG=data/text_corpus/registry
mkdir -p "$ENT" "$DL" "$PR/scripts" "$PR/$S/cd07b_vn6d"
cp -r "$ENTREGA"/. "$ENT/"
"$PYE" "$ENTREGA/testes/gerar_entrada_ensaio.py" "$PR" > /dev/null
printf "x\n\nV-N6d: APROVADA\n" > "$PR/$S/cd07b_vn6d/cd07b_vn6d_resumo.txt"
ver() { if eval "$2"; then OK=$((OK+1)); echo "ok    $1"; else FA=$((FA+1)); echo "FALHA $1"; fi; }

# estado de 01/12: 1.0.0 instalada; calculo, auditoria S2a e resultado sem limiar
V100="$ENTREGA/testes/cd07b_dup_100.py"
cp "$V100" "$PR/scripts/cd07b_dup.py"
( cd "$PR" && "$PYE" scripts/cd07b_dup.py calcular --root . --entrada $S/cd07b_textos_v5 --lote comparar --write > /dev/null \
  && "$PYE" scripts/cd07b_dup.py sortear --root . --write > /dev/null )
"$PYE" - "$PR/$S/cd07b_dup_auditoria" "$DL/cd07b_dup_rotulos.csv" <<'PY'
import csv, json, sys
a = sys.argv[1]
am = list(csv.DictReader(open(f"{a}/cd07b_dup_auditoria.csv", encoding="utf-8")))
sha = json.load(open(f"{a}/cd07b_dup_auditoria_manifesto.json"))["amostra_sha256"]
with open(sys.argv[2], "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(["item", "url_texto1", "url_texto2", "mesma_noticia", "observacao", "amostra_sha256"])
    for r in am:
        w.writerow([r["item"], r["url_texto1"], r["url_texto2"], "nao", "", sha])
PY
( cd "$PR" && "$PYE" scripts/cd07b_dup.py avaliar --root . --rotulos "$DL/cd07b_dup_rotulos.csv" --write > /dev/null )
ver "estado de partida: S2a sem limiar validado" 'grep -q "NENHUM LIMIAR VALIDADO" "$PR/$RG/cd07b_dup_v1/cd07b_dup_resumo.txt"'
SHA_V1=$(cd "$PR" && find $S/cd07b_dup_calculo_v1 $S/cd07b_dup_auditoria $RG/cd07b_dup_v1 -type f -exec sha256sum {} + | sort)

export DUP_PROJ="$PR" DUP_PY="$PYE" DUP_SEM_ABRIR=1
R="$ENT/rodar_cd07b_dup.sh"
out=$(bash "$R" 2>&1); rc=$?
ver "sem modo: mostra o uso com S4b e S5" '[ $rc -eq 2 ] && grep -q "casca_preparar" <<<"$out" && grep -q "S4b" <<<"$out"'
out=$(DUP_SIM=SIM bash "$R" calcular 2>&1)
ver "antes de instalar, a 1.0.0 nao serve" 'grep -q "nao e o desta pasta" <<<"$out"'
out=$(bash "$R" instalar 2>&1)
ARQ=$(ls -d "$PR"/archive/CD07b_DUP_R100_* 2>/dev/null | head -n 1)
ver "instalar guarda a 1.0.0 em archive/ e instala as duas" 'grep -q "INSTALACAO OK" <<<"$out" && [ -n "$ARQ" ] && cmp -s "$ARQ/cd07b_dup.py" "$V100" && cmp -s "$PR/scripts/cd07b_dup.py" "$ENT/cd07b_dup.py" && cmp -s "$PR/scripts/cd07b_casca.py" "$ENT/cd07b_casca.py"'
ver "instalar mostra os dois self-tests aprovados" 'grep -q "CD07b-DUP-TESTE: APROVADO" <<<"$out" && grep -q "CD07b-CASCA-TESTE: APROVADO" <<<"$out"'
mv "$PR/$RG/cd07b_dup_v1/cd07b_dup_resumo.txt" "$B/resumo_s2a"
out=$(DUP_SIM=SIM bash "$R" calcular 2>&1)
ver "calcular sem o resultado da S2a para" 'grep -q "resultado da S2a" <<<"$out" && [ ! -d "$PR/$S/cd07b_dup_calculo_v2" ]'
mv "$B/resumo_s2a" "$PR/$RG/cd07b_dup_v1/cd07b_dup_resumo.txt"
out=$(DUP_SIM=NAO bash "$R" calcular 2>&1)
ver "calcular sem SIM nao grava" 'grep -q "Nada foi gravado" <<<"$out" && grep -q "regra S4b" <<<"$out" && [ ! -d "$PR/$S/cd07b_dup_calculo_v2" ]'
ver "previa reproduz a tabela de pares da S2a" 'grep -q "Reproducao da tabela de pares do calculo da S2a.*: igual" <<<"$out"'
out=$(DUP_SIM=SIM bash "$R" calcular 2>&1)
ver "calcular grava a v2" '[ -f "$PR/$S/cd07b_dup_calculo_v2/cd07b_dup_paginas.csv" ] && grep -q "\"regra\": \"entre_fontes\"" "$PR/$S/cd07b_dup_calculo_v2/cd07b_dup_calculo_manifesto.json" && grep -q "reproducao_pares_s2a" "$PR/$S/cd07b_dup_calculo_v2/cd07b_dup_calculo_manifesto.json"'
ver "barra chega a 100%" 'grep -q "100%" <<<"$out"'
ver "espelho do calculo S4b conferido e sem texto" '( cd "$DATA/cd07b_dup_calculo_s4b" && sha256sum -c --quiet SHA256SUMS_wsl.txt ) && ! grep -rq "qz" "$DATA/cd07b_dup_calculo_s4b"'
ver "marcas da v2 so entre fontes" '"$PYE" -c "import csv,sys; p=list(csv.DictReader(open(sys.argv[1],encoding=\"utf-8-sig\"))); f={r[\"url\"]:r[\"fonte\"] for r in p}; m=[r for r in p if r[\"quase_dup_050\"]==\"1\"]; sys.exit(0 if m and all(f[r[\"url_parecida_050\"]]!=r[\"fonte\"] for r in m) else 1)" "$PR/$S/cd07b_dup_calculo_v2/cd07b_dup_paginas.csv"'
out=$(DUP_SIM=SIM bash "$R" sortear 2>&1)
ver "sortear grava a amostra e a pagina da S4b" '[ -f "$PR/$S/cd07b_dup_auditoria_v2/cd07b_dup_pagina.html" ] && grep -q "Pagina:" <<<"$out" && grep -q "semente 20261205" <<<"$out"'
ver "amostra S4b: so entre fontes e sem paginas da S2a" '"$PYE" -c "
import csv,sys
ch=list(csv.DictReader(open(sys.argv[1],encoding=\"utf-8-sig\")))
s2a={u for r in csv.DictReader(open(sys.argv[2],encoding=\"utf-8-sig\")) for u in (r[\"url_texto1\"],r[\"url_texto2\"])}
sys.exit(0 if ch and all(r[\"fonte_a\"]!=r[\"fonte_b\"] and r[\"url_a\"] not in s2a and r[\"url_b\"] not in s2a for r in ch) else 1)" "$PR/$S/cd07b_dup_auditoria_v2/cd07b_dup_auditoria_chave.csv" "$PR/$S/cd07b_dup_auditoria/cd07b_dup_auditoria.csv"'
ver "pagina S4b baixa outro arquivo" 'grep -q "a.download = \"cd07b_dup_s4b_rotulos.csv\"" "$PR/$S/cd07b_dup_auditoria_v2/cd07b_dup_pagina.html"'
ver "espelho da S4b sem chave nem pagina" '[ -f "$DATA/cd07b_dup_auditoria_s4b/cd07b_dup_auditoria.csv" ] && [ ! -e "$DATA/cd07b_dup_auditoria_s4b/cd07b_dup_auditoria_chave.csv" ] && [ ! -e "$DATA/cd07b_dup_auditoria_s4b/cd07b_dup_pagina.html" ]'
out=$(DUP_SIM=SIM bash "$R" avaliar 2>&1)
ver "avaliar nao pega o CSV da S2a" 'grep -q "cd07b_dup_s4b_rotulos\*.csv" <<<"$out" && grep -q "nao encontrado" <<<"$out"'
"$PYE" - "$PR/$S/cd07b_dup_auditoria_v2" "$DL/cd07b_dup_s4b_rotulos.csv" <<'PY'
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
ver "avaliar S4b grava com limiar 0,5" 'grep -q "S4b: LIMIAR 0,5 VALIDADO" <<<"$out" && [ -f "$PR/$RG/cd07b_dup_v2/cd07b_dup_marcas.csv" ] && grep -q "Respostas: .*cd07b_dup_s4b_rotulos.csv (sha256" <<<"$out"'
ver "espelho S4b conferido e sem observacoes" '( cd "$DATA/cd07b_dup_s4b" && sha256sum -c --quiet SHA256SUMS_wsl.txt ) && [ -f "$DATA/cd07b_dup_s4b/cd07b_dup_marcas.csv" ] && ! grep -rq "OBS_SECRETA\|qz" "$DATA/cd07b_dup_s4b"'
out=$(DUP_SIM=SIM bash "$R" avaliar 2>&1)
ver "avaliar de novo nao refaz" 'grep -q "ja foi gravada" <<<"$out"'
ver "nada da S2a mudou" '[ "$SHA_V1" = "$(cd "$PR" && find $S/cd07b_dup_calculo_v1 $S/cd07b_dup_auditoria $RG/cd07b_dup_v1 -type f -exec sha256sum {} + | sort)" ]'

# S5
out=$(DUP_SIM=NAO bash "$R" casca_preparar 2>&1)
ver "casca: previa sem SIM nao grava" 'grep -q "Nada foi gravado" <<<"$out" && grep -q "Grupos: 2; paginas: 6" <<<"$out" && [ ! -d "$PR/$S/cd07b_casca_candidatos" ]'
out=$(DUP_SIM=SIM bash "$R" casca_preparar 2>&1)
ver "casca: grava a tabela e a pagina" '[ -f "$PR/$S/cd07b_casca_candidatos/cd07b_casca_pagina.html" ] && grep -q "Pagina:" <<<"$out" && grep -q "casca_avaliar" <<<"$out"'
ver "casca: espelho sem pagina e sem texto" '( cd "$DATA/cd07b_casca_candidatos" && sha256sum -c --quiet SHA256SUMS_wsl.txt ) && [ ! -e "$DATA/cd07b_casca_candidatos/cd07b_casca_pagina.html" ] && ! grep -rq "qzcasca\|qz" "$DATA/cd07b_casca_candidatos"'
out=$(DUP_SIM=SIM bash "$R" casca_avaliar 2>&1)
ver "casca: avaliar sem CSV para" 'grep -q "cd07b_casca_rotulos\*.csv" <<<"$out"'
"$PYE" - "$PR/$S/cd07b_casca_candidatos" "$DL/cd07b_casca_rotulos.csv" <<'PY'
import csv, json, sys
a = sys.argv[1]
g = {}
for r in csv.DictReader(open(f"{a}/cd07b_casca_grupos.csv", encoding="utf-8")):
    g[r["grupo"]] = (r["fonte"], r["n_paginas"])
sha = json.load(open(f"{a}/cd07b_casca_candidatos_manifesto.json"))["amostra_sha256"]
with open(sys.argv[2], "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(["grupo", "n_paginas", "resposta", "observacao", "amostra_sha256"])
    for k, (fo, n) in g.items():
        w.writerow([k, n, "nao_noticia" if fo == "acionista" else "noticia", "OBS_SECRETA", sha])
PY
out=$(DUP_SIM=SIM bash "$R" casca_avaliar 2>&1)
ver "casca: avaliar grava; 4 paginas saem" 'grep -q "Saem do dataset de sentimento (nao e noticia): 4 paginas" <<<"$out" && [ -f "$PR/$RG/cd07b_casca_v1/cd07b_casca_paginas.csv" ]'
ver "casca: espelho conferido e sem observacoes" '( cd "$DATA/cd07b_casca" && sha256sum -c --quiet SHA256SUMS_wsl.txt ) && ! grep -rq "OBS_SECRETA\|qz" "$DATA/cd07b_casca"'
out=$(DUP_SIM=SIM bash "$R" casca_avaliar 2>&1)
ver "casca: avaliar de novo nao refaz" 'grep -q "ja foi gravada" <<<"$out"'

echo "# alterado" >> "$PR/scripts/cd07b_casca.py"
out=$(bash "$R" casca_abrir 2>&1; bash "$R" casca_preparar 2>&1)
ver "casca alterado: os modos param" 'grep -q "cd07b_casca.py instalado nao e o desta pasta" <<<"$out"'
out=$(bash "$R" instalar 2>&1)
ver "instalar nao sobrescreve cd07b_casca.py diferente" 'grep -q "ja existe um scripts/cd07b_casca.py diferente" <<<"$out"'
cp "$ENT/cd07b_casca.py" "$PR/scripts/cd07b_casca.py"
echo "# outro" >> "$PR/scripts/cd07b_dup.py"
out=$(bash "$R" instalar 2>&1)
ver "instalar nao troca cd07b_dup.py desconhecido" 'grep -q "nem a 1.0.0 nem a 1.1.0" <<<"$out"'
rm -rf "$B"
echo "ENSAIO 1.1.0: $OK de $((OK+FA)) verificacoes"
[ $FA -eq 0 ]
