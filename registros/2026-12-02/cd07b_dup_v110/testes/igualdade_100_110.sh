#!/usr/bin/env bash
# A regra 'todas' da 1.1.0 tem de dar as mesmas saidas da 1.0.0 (so a linha de versao e a data do manifesto mudam).
# Uso: bash igualdade_100_110.sh <cd07b_dup.py 1.0.0> <cd07b_dup.py 1.1.0> <gerar_entrada_ensaio.py> <python>
set -u
V0="$(realpath "$1")"; V1="$(realpath "$2")"; GER="$(realpath "$3")"; PYE="$4"; B=$(mktemp -d); OK=0; FA=0
ver() { if eval "$2"; then OK=$((OK+1)); echo "ok    $1"; else FA=$((FA+1)); echo "FALHA $1"; fi; }
for v in 0 1; do mkdir -p "$B/p$v"; "$PYE" "$GER" "$B/p$v" > /dev/null; done
S=data/text_corpus/staging; R=data/text_corpus/registry
( cd "$B/p0" && "$PYE" "$V0" calcular --root . --entrada $S/cd07b_textos_v5 --lote comparar --write > ../c0.txt 2>&1 )
( cd "$B/p1" && "$PYE" "$V1" calcular --root . --entrada $S/cd07b_textos_v5 --lote comparar --write > ../c1.txt 2>&1 )
for f in cd07b_dup_paginas.csv cd07b_dup_pares.csv; do ver "calcular: $f igual" "cmp -s $B/p0/$S/cd07b_dup_calculo_v1/$f $B/p1/$S/cd07b_dup_calculo_v1/$f"; done
ver "calcular: resumo igual fora a versao" "diff <(sed 's/1\.[01]\.0/X/' $B/p0/$S/cd07b_dup_calculo_v1/cd07b_dup_resumo.txt) <(sed 's/1\.[01]\.0/X/' $B/p1/$S/cd07b_dup_calculo_v1/cd07b_dup_resumo.txt) >/dev/null"
( cd "$B/p0" && "$PYE" "$V0" sortear --root . --write > ../s0.txt 2>&1 )
( cd "$B/p1" && "$PYE" "$V1" sortear --root . --write > ../s1.txt 2>&1 )
for f in cd07b_dup_auditoria.csv cd07b_dup_auditoria_chave.csv cd07b_dup_pagina.html; do ver "sortear: $f igual" "cmp -s $B/p0/$S/cd07b_dup_auditoria/$f $B/p1/$S/cd07b_dup_auditoria/$f"; done
ver "sortear: tela igual fora a versao" "diff <(sed 's/1\.[01]\.0/X/' $B/s0.txt) <(sed 's/1\.[01]\.0/X/' $B/s1.txt) >/dev/null"
"$PYE" - "$B/p0/$S/cd07b_dup_auditoria" "$B/rot.csv" <<'PY'
import csv, json, sys
d = sys.argv[1]; man = json.load(open(d + "/cd07b_dup_auditoria_manifesto.json"))
ch = {r["item"]: r for r in csv.DictReader(open(d + "/cd07b_dup_auditoria_chave.csv", encoding="utf-8-sig"))}
with open(sys.argv[2], "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["item", "url_texto1", "url_texto2", "mesma_noticia", "observacao", "amostra_sha256"])
    for r in csv.DictReader(open(d + "/cd07b_dup_auditoria.csv", encoding="utf-8-sig")):
        w.writerow([r["item"], r["url_texto1"], r["url_texto2"], "sim" if float(ch[r["item"]]["jaccard"]) >= 0.5 else "nao", "", man["amostra_sha256"]])
PY
( cd "$B/p0" && "$PYE" "$V0" avaliar --root . --rotulos "$B/rot.csv" --write > ../a0.txt 2>&1 )
( cd "$B/p1" && "$PYE" "$V1" avaliar --root . --rotulos "$B/rot.csv" --write > ../a1.txt 2>&1 )
for f in cd07b_dup_auditoria_resultado.csv cd07b_dup_auditoria_respostas.csv cd07b_dup_marcas.csv; do ver "avaliar: $f igual" "cmp -s $B/p0/$R/cd07b_dup_v1/$f $B/p1/$R/cd07b_dup_v1/$f"; done
ver "avaliar: resumo igual fora a versao" "diff <(sed 's/1\.[01]\.0/X/' $B/p0/$R/cd07b_dup_v1/cd07b_dup_resumo.txt) <(sed 's/1\.[01]\.0/X/' $B/p1/$R/cd07b_dup_v1/cd07b_dup_resumo.txt) >/dev/null"
ver "avaliar: s2a_aprovada no manifesto das duas" "grep -q s2a_aprovada $B/p0/$R/cd07b_dup_v1/cd07b_dup_manifesto.json && grep -q s2a_aprovada $B/p1/$R/cd07b_dup_v1/cd07b_dup_manifesto.json"
rm -rf "$B"
echo "IGUALDADE 1.0.0 x 1.1.0 (regra todas): $OK de $((OK+FA))"
[ $FA -eq 0 ]
