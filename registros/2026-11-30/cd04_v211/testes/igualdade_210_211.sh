#!/usr/bin/env bash
# Igualdade 2.1.0 x 2.1.1 no MESMO projeto sintetico (montar_projeto_cd04.py): as duas revisoes rodam o extrair e o ocr
# da escala 346 e o caminho do piloto (sem --escala346), cada uma na sua copia, e as publicacoes sao comparadas.
# Uso: bash igualdade_210_211.sh <python> <cd04 2.0.0.py> <cd04 2.1.0.py> <cd04 2.1.1.py> [n_extra]
set -u
PYX=$1; V200=$2; V210=$3; V211=$4; N=${5:-30}
AQUI="$(cd "$(dirname "$0")" && pwd)"
B=/tmp/igualdade_cd04; rm -rf "$B"; mkdir -p "$B"
"$PYX" "$AQUI/montar_projeto_cd04.py" "$B/P" "$V200" "$V200" "$N" > "$B/montar.txt" 2>&1 || { tail "$B/montar.txt"; exit 1; }
for v in A B; do cp -a "$B/P" "$B/$v"; done
cp "$V210" "$B/A/scripts/cd04_extrair_texto_fnet.py"; cp "$V211" "$B/B/scripts/cd04_extrair_texto_fnet.py"
for v in A B; do
  ( cd "$B/$v" && export PYTHONWARNINGS=ignore
    S=scripts/cd04_extrair_texto_fnet.py
    "$PYX" -u $S --root . --escala346 --workers 2 --write > ../${v}_extrair.txt 2>&1 &&
    "$PYX" -u $S --root . --estagio ocr --escala346 --workers 2 --write > ../${v}_ocr.txt 2>&1 &&
    "$PYX" -u $S --root . --write --output-dir data/text_corpus/registry/cd04_v1_teste > ../${v}_extrair_piloto.txt 2>&1 &&
    "$PYX" -u $S --root . --estagio ocr --workers 2 --cd04 data/text_corpus/registry/cd04_v1_teste \
        --output-dir data/text_corpus/registry/cd04_v2_teste --write > ../${v}_ocr_piloto.txt 2>&1
    echo "$v: codigo $?" )
done
for v in A B; do grep -h "^MEMORIA\|^V-E0\|PUBLICADO EM" "$B/${v}_"*.txt | sed "s/^/$v: /"; done
echo "$B/A" > "$B/lista_A.txt"; echo "$B/B" > "$B/lista_B.txt"
"$PYX" "$AQUI/comparar_publicacoes.py" "$B/lista_A.txt" "$B/lista_B.txt"
