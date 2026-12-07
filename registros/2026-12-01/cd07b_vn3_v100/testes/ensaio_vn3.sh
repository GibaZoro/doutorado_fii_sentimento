#!/usr/bin/env bash
set -u
PYX=$(cat /tmp/PYX)
T=$(mktemp -d /tmp/ensaio_vn3_XXXX)
ESP="$T/espelho/registros/2026-12-01"; ENT="$ESP/cd07b_vn3_v100"
mkdir -p "$ENT" && cp /home/claude/vn3/entrega/{cd07b_vn3.py,rodar_cd07b_vn3.sh,SHA256SUMS} "$ENT/"
P="$T/proj"; mkdir -p "$P/data/text_corpus/staging/cd07b_textos_v4" "$P/config" "$P/scripts"
$PYX - "$P" <<'PY'
import csv, sys, datetime as dt, pyarrow as pa, pyarrow.parquet as pq
P = sys.argv[1]; rows = []; tit = {}
for f, k in {"fa": 400, "fb": 100, "fc": 30, "fd": 2}.items():
    for i in range(k):
        d = dt.datetime(2019 + i % 7, 1 + i % 12, 1 + i % 27, 12, tzinfo=dt.timezone.utc)
        dd = (d + dt.timedelta(days=1 if i % 4 else 30)).strftime("%Y%m%d")
        u = f"https://www.{f}.com.br/noticia-{i}-{dd}/"
        rows.append({"url": u, "url_final": u, "fonte": f, "dominio": f"www.{f}.com.br", "escopo": "principal",
                     "janela": "dentro", "data_publicacao_utc": d.isoformat(), "data_atualizacao_utc": ""})
        tit[u] = f"Titulo {f} {i} da noticia"
with open(f"{P}/data/text_corpus/staging/cd07b_textos_v4/cd07b_textos_meta.csv", "w", encoding="utf-8-sig", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
pq.write_table(pa.table({"url": list(tit), "titulo": list(tit.values()), "texto": ["t"] * len(tit)}),
               f"{P}/data/text_corpus/staging/cd07b_textos_v4/cd07b_textos.parquet")
open(f"{P}/config/cd07b_fontes.yaml", "w").write('contato: "<e-mail removido>"\nfontes:\n  - id: fa\n    listagens:\n      - url: "https://www.fa.com.br/fiis/"\n')
PY
PORTA=$((20000 + RANDOM % 20000)); $PYX /home/claude/vn3/testes/servidor_falso.py $PORTA & SRV=$!; sleep 1
export VN3_PROJ="$P" VN3_PY="$PYX" VN3_EXTRA="--wayback-base http://127.0.0.1:$PORTA --intervalo 0.02 --timeout 3 --pausa-falha 0.02"
R="$ENT/rodar_cd07b_vn3.sh"; n=0; f=0
chk() { n=$((n+1)); if eval "$1"; then echo "ok    $2"; else echo "FALHA $2"; f=$((f+1)); fi; }
out=$(bash "$R" instalar 2>&1); chk '[[ "$out" == *"INSTALACAO OK"* ]]' "instalar"
out=$(VN3_SIM=NAO bash "$R" sortear 2>&1); chk '[[ "$out" == *"Total: 200;"* ]] && [[ "$out" == *"Nada foi gravado"* ]] && [ ! -d "$P/data/text_corpus/staging/cd07b_vn3_amostra" ]' "sortear com NAO: previa de 200, nada gravado"
out=$(VN3_SIM=SIM bash "$R" sortear 2>&1); chk '[ -f "$P/data/text_corpus/staging/cd07b_vn3_amostra/cd07b_vn3_amostra.csv" ] && (cd "$ESP/cd07b_vn3_amostra" && sha256sum -c --quiet SHA256SUMS_wsl.txt)' "sortear com SIM: amostra e espelho conferido"
chk '! grep -q "Titulo" "$ESP/cd07b_vn3_amostra/"*.csv' "espelho da amostra sem titulo"
out=$(VN3_SIM=NAO bash "$R" coletar 2>&1); chk '[[ "$out" == *"Sonda: 5 consultas"* ]] && [[ "$out" == *"Nada foi gravado"* ]] && [ ! -d "$P/data/text_corpus/staging/cd07b_vn3_cache" ]' "coletar com NAO: so a sonda"
# parar e continuar
( VN3_SIM=SIM VN3_EXTRA="$VN3_EXTRA --intervalo 0.2" bash "$R" coletar > "$T/c1.txt" 2>&1 & )
sleep 12
out=$(bash "$R" parar 2>&1); chk '[[ "$out" == *"Para continuar"* ]]' "parar"
sleep 2; chk 'grep -q "INTERROMPIDA" "$P/logs/cd07b_vn3/"coletar_*.txt' "coleta interrompida"
out=$(VN3_SIM=SIM bash "$R" coletar 2>&1 | tr "\r" "\n"); chk '[[ "$out" == *"COLETA: CONCLUIDA"* ]] && [[ "$out" == *"100%"* ]] && [[ "$out" == *"avaliar"* ]]' "coletar de novo: conclui, barra a 100%"
chk '(cd "$ESP/cd07b_vn3_coleta" && sha256sum -c --quiet SHA256SUMS_wsl.txt) && [ -f "$ESP/cd07b_vn3_coleta/coleta_resultado.csv" ]' "resultado da coleta no espelho"
chk '! grep -rq "Titulo" "$ESP/cd07b_vn3_coleta/"' "espelho da coleta sem titulo"
out=$(bash "$R" coletar 2>&1); chk '[[ "$out" == *"ja terminou"* ]]' "coletar depois de concluida nao refaz"
out=$(VN3_SIM=SIM bash "$R" avaliar 2>&1); chk '[[ "$out" == *"V-N3'"'"': "* ]] && [ -f "$P/data/text_corpus/registry/cd07b_vn3_v1/cd07b_vn3_manifesto.json" ] && (cd "$ESP/cd07b_vn3" && sha256sum -c --quiet SHA256SUMS_wsl.txt)' "avaliar: gravado e espelho conferido"
echo "$out" | grep -E "Classes|Criterio|V-N3'" | sed 's/^/      /'
out=$(bash "$R" avaliar 2>&1); chk '[[ "$out" == *"ja foi gravada"* ]]' "avaliar de novo nao regrava"
echo "# x" >> "$ENT/rodar_cd07b_vn3.sh"; out=$(bash "$R" instalar 2>&1); chk '[[ "$out" == *"nao conferem"* ]]' "SHA256SUMS alterado: instalar recusa"
kill $SRV 2>/dev/null
echo "ENSAIO: $((n-f)) de $n"
rm -rf "$T"
