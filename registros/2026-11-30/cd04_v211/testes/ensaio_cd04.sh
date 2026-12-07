#!/usr/bin/env bash
# Ensaio do rodar_cd04_346.sh num projeto sintetico (montar_projeto_cd04.py), na ordem real de uso.
# 2.1.1: o projeto A tem a 2.1.0 instalada (como no WSL em 30/11) e o D, a 2.0.0. As referencias do piloto
# (cd04_v1 e cd04_v2) sao feitas pelo codigo da 2.0.0, como no projeto real.
# Uso: bash ensaio_cd04.sh <python> <cd04 2.0.0.py> <cd04 2.1.0.py> <pasta com cd04 2.1.1 e roteiro>
set -u
PYX=$1; V200=$2; V210=$3; SRC=$4
BASE=/tmp/ens_cd04_roteiro
rm -rf "$BASE"; mkdir -p "$BASE"
ok=0; falhas=0
checa() { if eval "$1"; then ok=$((ok+1)); echo "  ok: $2"; else falhas=$((falhas+1)); echo "  FALHOU: $2"; fi; }

monta() {  # monta <nome> <n_extra> [instalada.py]
  "$PYX" "$SRC/testes/montar_projeto_cd04.py" "$BASE/$1" "${3:-$V210}" "$V200" "$2" > "$BASE/montar_$1.txt" 2>&1 \
    || { echo "montar $1 falhou"; tail -20 "$BASE/montar_$1.txt"; exit 1; }
}
entrega() {  # entrega <nome>: pasta da entrega no "espelho"
  local E="$BASE/esp_$1/Documents/doutorado_espelho/registros/2026-11-30/cd04_v211"
  mkdir -p "$E" "$BASE/esp_$1/Downloads"
  cp "$SRC/cd04_extrair_texto_fnet.py" "$SRC/rodar_cd04_346.sh" "$E/"
  ( cd "$E" && sha256sum cd04_extrair_texto_fnet.py rodar_cd04_346.sh > SHA256SUMS )
  echo "$E"
}
export CD04_PY="$PYX" CD04_WORKERS=2 CD04_MIN_GIB=1 CD04_OK_CD02="contrato CD02: PULADO"

echo "== projeto A: fluxo completo"
monta A 40
E=$(entrega A); export CD04_PROJ="$BASE/A"
R() { bash "$E/rodar_cd04_346.sh" "$@"; }
DL="$BASE/esp_A/Downloads"

out=$(R extrair 2>&1); checa '[[ "$out" == *"nao e a 2.1.1"* ]]' "extrair antes de instalar: para"
out=$(R instalar 2>&1); echo "$out" | tail -8 > "$BASE/A_instalar.txt"
checa '[[ "$out" == *"INSTALACAO OK"* && "$out" == *"escala 346: OK"* ]]' "instalar: self-tests e instalacao"
checa '[ "$(sha256sum < "$BASE/A/archive/CD04_R210_20261130/cd04_extrair_texto_fnet.py")" = "$(sha256sum < "$V210")" ] && [ ! -e "$BASE/A/archive/CD04_R200_20261130" ]' "instalar: 2.1.0 guardada em archive/CD04_R210_20261130"
checa '[ "$(sha256sum < "$BASE/A/scripts/cd04_extrair_texto_fnet.py")" = "$(sha256sum < "$E/cd04_extrair_texto_fnet.py")" ]' "instalar: 2.1.1 instalada"
checa '[[ "$out" == *"Proximo passo"*"extrair"* ]]' "instalar: proximo passo (cd03_v2 publicada)"
out=$(R instalar 2>&1); checa '[[ "$out" == *"INSTALACAO OK"* ]] && grep -q "2.1.1 ja instalada" "$BASE/A/logs/cd04_346/"instalar_copia_*.txt' "instalar de novo: ja instalada"
out=$(R ocr 2>&1); checa '[[ "$out" == *"cd04_v3 ainda nao foi publicada"* ]]' "ocr antes de extrair: para"

out=$(echo NAO | R extrair 2>&1); echo "$out" > "$BASE/A_extrair_nao.txt"
checa '[[ "$out" == *"V-E0: APROVADA"* && "$out" == *"Nada publicado."* ]] && [ ! -e "$BASE/A/data/text_corpus/registry/cd04_v3" ]' "extrair: previa com V-E0 e NAO nao publica"
checa '[[ "$out" == *"Memoria na previa: processo principal"* && "$out" == *"uso total"* && "$out" == *"Tempo estimado"* && "$out" == *"Piloto: 17 documentos; todos: 63"* ]]' "extrair: estimativas de memoria e tempo (2.1.1)"
checa 'grep -q "^MEMORIA: principal_kb=[0-9]* filhos_kb=[0-9]*" "$BASE/A/logs/cd04_346/"previa_extrair_*.txt && [ -f "$BASE/A/logs/cd04_346/memoria_previa.txt" ]' "extrair: picos de memoria medidos na previa"
checa '[[ "$out" == *"% "*"de"*"previa"* ]]' "extrair: barra da previa"

out=$(echo SIM | R extrair 2>&1); echo "$out" > "$BASE/A_extrair_sim.txt"
checa '[[ "$out" == *"RESULTADO (extrair)"* && "$out" == *"extrair: publicado"* && "$out" == *"PUBLICADO EM"* ]]' "extrair SIM: publicado em segundo plano"
checa '[ -f "$BASE/A/data/text_corpus/registry/cd04_v3/cd04_manifesto.json" ]' "extrair: cd04_v3 existe"
checa '[ -f "$E/cd04_v3/auditoria_v2.html" ] && ls "$E"/cd04_v3/auditoria_v2/*.png >/dev/null 2>&1 && ( cd "$E/cd04_v3" && sha256sum -c --quiet SHA256SUMS_wsl.txt )' "extrair: pagina de auditoria e imagens no espelho"
checa '[ ! -f "$E/cd04_v3/cd04_paginas.parquet" ] && [ -f "$E/cd04_v3/cd04_paginas_para_ocr.csv" ]' "extrair: no espelho so manifesto e tabelas sem texto"
checa '! ls -d "$BASE/A/data/text_corpus/registry/".cd04_tmp_* >/dev/null 2>&1' "extrair: sem pasta temporaria"
out=$(R extrair 2>&1); checa '[[ "$out" == *"ja esta publicada"* ]]' "extrair de novo: nada refeito"
out=$(R auditar v2 2>&1); checa '[[ "$out" == *"auditoria_v2.html"* && "$out" == *"avaliar v2"* ]]' "auditar v2: caminho da pagina"

"$PYX" - "$BASE/A/data/text_corpus/registry/cd04_v3/cd04_auditoria_v2.csv" "$DL/cd04_auditoria_v2_346_rotulada.csv" <<'PY'
import csv, sys
l = list(csv.DictReader(open(sys.argv[1], encoding="utf-8-sig")))
for x in l:
    x["rotulo"] = "COMPLETO"
w = csv.DictWriter(open(sys.argv[2], "w", encoding="utf-8", newline=""), fieldnames=list(l[0].keys()))
w.writeheader(); w.writerows(l)
PY
out=$(echo NAO | CD04_DOWNLOADS="$DL" R avaliar v2 2>&1)
checa '[[ "$out" == *"V2'"'"': APROVADA"* && "$out" == *"Nada publicado."* ]]' "avaliar v2: CSV de Downloads, previa"
out=$(echo SIM | CD04_DOWNLOADS="$DL" R avaliar v2 2>&1)
checa '[[ "$out" == *"PUBLICADO EM"* ]] && [ -f "$E/avaliacao_v2/cd04_avaliacao_v2_v4.json" ]' "avaliar v2 SIM: publicado e copiado"

out=$(echo SIM | R ocr 2>&1); echo "$out" > "$BASE/A_ocr_sim.txt"
checa '[[ "$out" == *"V-E0: APROVADA"* && "$out" == *"J2a: limiar de confianca fixo 87.0"* ]]' "ocr: previa com V-E0 e limiar fixo"
checa '[[ "$out" == *"ocr: publicado"* ]] && [ -f "$BASE/A/data/text_corpus/registry/cd04_v4/cd04_manifesto.json" ] && [ -f "$E/cd04_v4/auditoria_v5.html" ]' "ocr SIM: cd04_v4 publicada e pagina V5 no espelho"
checa '[ -f "$E/cd04_v4/cd04_v3_resultado.json" ] && [ ! -f "$E/cd04_v4/cd04_paginas_ocr.parquet" ]' "ocr: V3 diagnostico no espelho, sem texto"
"$PYX" - "$BASE/A/data/text_corpus/registry/cd04_v4/cd04_auditoria_v5.csv" "$DL/cd04_auditoria_v5_346_rotulada (1).csv" <<'PY'
import csv, sys
l = list(csv.DictReader(open(sys.argv[1], encoding="utf-8-sig")))
for x in l:
    x["rotulo"] = "COMPLETO"
w = csv.DictWriter(open(sys.argv[2], "w", encoding="utf-8", newline=""), fieldnames=list(l[0].keys()))
w.writeheader(); w.writerows(l)
PY
out=$(echo SIM | CD04_DOWNLOADS="$DL" R avaliar v5 2>&1)
checa '[[ "$out" == *"rotulada (1).csv"* && "$out" == *"V5'"'"'"* && "$out" == *"PUBLICADO EM"* ]]' "avaliar v5: o CSV mais novo (nome com (1))"
out=$(R estado 2>&1); echo "$out" > "$BASE/A_estado.txt"
checa '[[ "$out" == *"CD04 instalado: 2.1.1"* && "$out" == *"publicada: data/text_corpus/registry/cd04_v4"* && "$out" == *"nada rodando"* ]]' "estado"
checa '! ls -d /tmp/cd04_textos_* >/dev/null 2>&1' "sem pastas de textos temporarias deixadas"
out=$(R parar 2>&1); checa '[[ "$out" == *"Nenhum trabalho rodando"* ]]' "parar sem trabalho"
checa '[ -f "$BASE/A/data/text_corpus/registry/cd04_v1/cd04_manifesto.json" ] && [ "$(cd "$BASE/A/data/text_corpus/registry/cd04_v1" && "$PYX" -c "import json,hashlib,pathlib;m=json.load(open(\"cd04_manifesto.json\"));print(all(hashlib.sha256(pathlib.Path(k).read_bytes()).hexdigest()==v for k,v in m[\"outputs_sha256\"].items()))")" = True ]' "referencia cd04_v1 intacta"

echo "== projeto B: parar no meio da extracao"
monta B 900
E=$(entrega B); export CD04_PROJ="$BASE/B"
cp "$SRC/cd04_extrair_texto_fnet.py" "$BASE/B/scripts/cd04_extrair_texto_fnet.py"      # instalar ja ensaiado em A
( printf 'SIM\n' | bash "$E/rodar_cd04_346.sh" extrair > "$BASE/B_extrair.txt" 2>&1 ) &
for _ in $(seq 1 240); do
  "$PYX" -c "import json,sys;d=json.load(open('$BASE/B/logs/cd04_346/progresso.json'));sys.exit(0 if d['estagio']=='extrair' and not d['terminado'] and d['feitos']>0 and d['total']>100 else 1)" 2>/dev/null && break
  sleep 0.5
done
out=$(bash "$E/rodar_cd04_346.sh" estado 2>&1); checa '[[ "$out" == *"rodando em segundo plano: extrair"* ]]' "estado durante o trabalho"
out=$(bash "$E/rodar_cd04_346.sh" parar 2>&1); echo "$out" > "$BASE/B_parar.txt"
checa '[[ "$out" == *"Parado. Nada foi publicado."* ]]' "parar: trabalho parado"
wait
out=$(cat "$BASE/B_extrair.txt")
checa '[[ "$out" == *"extrair: parado a pedido"* ]] && grep -q "^extrair 130" "$BASE/B/logs/cd04_346/fundo_estado.txt"' "parar: codigo 130 registrado"
checa '[ ! -e "$BASE/B/data/text_corpus/registry/cd04_v3" ] && ! ls -d "$BASE/B/data/text_corpus/registry/".cd04_tmp_* >/dev/null 2>&1' "parar: nada publicado, sem pasta temporaria"

echo "== projeto C: V-E0 reprovada na previa"
monta C 0
E=$(entrega C); export CD04_PROJ="$BASE/C"
R() { bash "$E/rodar_cd04_346.sh" "$@"; }
cp "$SRC/cd04_extrair_texto_fnet.py" "$BASE/C/scripts/cd04_extrair_texto_fnet.py"
"$PYX" - "$BASE/C/data/text_corpus/registry/cd04_v1" <<'PY'
import hashlib, json, sys
from pathlib import Path
import pandas as pd
p = Path(sys.argv[1]); d = pd.read_parquet(p / "cd04_documentos.parquet")
d.loc[d.index[0], "sha256_texto"] = "0" * 64
d.to_parquet(p / "cd04_documentos.parquet", index=False)
m = json.loads((p / "cd04_manifesto.json").read_text()); m["outputs_sha256"]["cd04_documentos.parquet"] = hashlib.sha256((p / "cd04_documentos.parquet").read_bytes()).hexdigest()
(p / "cd04_manifesto.json").write_text(json.dumps(m))
PY
out=$(echo SIM | R extrair 2>&1); echo "$out" > "$BASE/C_extrair.txt"
checa '[[ "$out" == *"V-E0: REPROVADA"* && "$out" == *"PARE: V-E0 REPROVADA"* ]] && [ ! -e "$BASE/C/data/text_corpus/registry/cd04_v3" ]' "V-E0 reprovada: para antes do SIM, nada publicado"

echo "== projeto D: 2.0.0 instalada"
monta D 0 "$V200"
E=$(entrega D); export CD04_PROJ="$BASE/D"
out=$(bash "$E/rodar_cd04_346.sh" instalar 2>&1)
checa '[[ "$out" == *"INSTALACAO OK"* && "$out" == *"2.0.0 guardada em archive/CD04_R200_20261130; 2.1.1 instalada"* ]] && [ "$(sha256sum < "$BASE/D/archive/CD04_R200_20261130/cd04_extrair_texto_fnet.py")" = "$(sha256sum < "$V200")" ]' "instalar sobre a 2.0.0: guardada em CD04_R200"
echo "# x" >> "$BASE/D/scripts/cd04_extrair_texto_fnet.py"
out=$(bash "$E/rodar_cd04_346.sh" instalar 2>&1)
checa '[[ "$out" == *"PARE"* && "$out" == *"sha256 inesperado"* ]]' "instalar sobre um CD04 desconhecido: para"

echo "ENSAIO: $ok ok, $falhas falhas"
[ "$falhas" -eq 0 ]
