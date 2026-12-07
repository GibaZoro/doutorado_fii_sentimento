#!/usr/bin/env bash
# Ensaio do rodar_cd04_346.sh num projeto sintetico (montar_projeto_cd04.py), na ordem real de uso.
# 2.1.2 (roteiro): curva de memoria na previa, estimativa nova e trava ao vivo (projetos E e F).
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
  local E="$BASE/esp_$1/Documents/doutorado_espelho/registros/2026-11-30/cd04_v213"
  mkdir -p "$E" "$BASE/esp_$1/Downloads"
  cp "$SRC/cd04_extrair_texto_fnet.py" "$SRC/rodar_cd04_346.sh" "$SRC/monitor_memoria_cd04.py" "$E/"
  ( cd "$E" && sha256sum cd04_extrair_texto_fnet.py rodar_cd04_346.sh monitor_memoria_cd04.py > SHA256SUMS )
  echo "$E"
}
export CD04_PY="$PYX" CD04_WORKERS=2 CD04_MIN_GIB=1 CD04_OK_CD02="contrato CD02: PULADO"
export CD04_INTERVALO_MONITOR=0.05     # a previa sintetica dura ~1,5 s; no WSL ela dura ~6 min (intervalo padrao de 0,5 s)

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
checa '[[ "$out" == *"Memoria medida na previa ("*" medidas): carga antes da extracao"* && "$out" == *"crescimento durante ela"* && "$out" == *"pelo tamanho dos metadados"* && "$out" == *"Estimativa para todos: processo principal"* && "$out" == *"Tempo estimado"* && "$out" == *"Piloto: 17 documentos; todos: 63"* ]]' "extrair: estimativa pela curva de memoria (2.1.2)"
checa '[[ "$out" == *"Trava ao vivo durante o SIM"* ]]' "extrair: trava ao vivo anunciada"
AM=$(ls "$BASE/A/logs/cd04_346/"memoria_previa_extrair_*.csv 2>/dev/null | head -1)
checa '[ -n "$AM" ] && [ "$(awk -F, '"'"'NR>1 && $2=="extrair texto nativo" && $5>0'"'"' "$AM" | wc -l)" -ge 3 ] && [ "$(awk -F, '"'"'NR>1 && $6>0'"'"' "$AM" | wc -l)" -ge 1 ]' "extrair: curva da previa com o processo principal e os filhos"
checa 'ls "$E"/logs/memoria_previa_extrair_*.csv >/dev/null 2>&1' "extrair: curva copiada para o espelho"
checa 'grep -q "^MEMORIA: principal_kb=[0-9]* filhos_kb=[0-9]*" "$BASE/A/logs/cd04_346/"previa_extrair_*.txt && [ -f "$BASE/A/logs/cd04_346/memoria_previa.txt" ]' "extrair: picos de memoria medidos na previa"
checa '[[ "$out" == *"% "*"de"*"previa"* ]]' "extrair: barra da previa"

out=$(echo SIM | R extrair 2>&1); echo "$out" > "$BASE/A_extrair_sim.txt"
checa '[[ "$out" == *"RESULTADO (extrair)"* && "$out" == *"extrair: publicado"* && "$out" == *"PUBLICADO EM"* ]]' "extrair SIM: publicado em segundo plano"
checa 'f=$(ls "$BASE/A/logs/cd04_346/"memoria_fundo_extrair_*.csv | head -1); [ -n "$f" ] && [ "$(awk -F, '"'"'NR>1 && $5>0'"'"' "$f" | wc -l)" -ge 1 ] && [ ! -s "$BASE/A/logs/cd04_346/parada_memoria.txt" ]' "extrair SIM: curva do trabalho registrada, sem parada"
checa '! pgrep -f monitor_memoria_cd04.py >/dev/null' "extrair SIM: monitor terminou junto"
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
checa '[[ "$out" == *"laco do OCR ("*"depois do laco (reclassificacao de todos os documentos"*"acumulo do laco x"* ]]' "ocr: estimativa 2.1.3 (laco separado da fase depois dele)"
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

cp "$E/monitor_memoria_cd04.py" "$BASE/monitor_bak.py"; echo "# x" >> "$E/monitor_memoria_cd04.py"
out=$(R ocr 2>&1); checa '[[ "$out" == *"PARE: monitor_memoria_cd04.py ausente ou diferente"* ]]' "monitor alterado no espelho: para"
cp "$BASE/monitor_bak.py" "$E/monitor_memoria_cd04.py"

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
checa '[[ "$out" == *"extrair: parado a pedido"* ]] && grep -q "^extrair 130" "$BASE/B/logs/cd04_346/fundo_estado.txt" && ! grep -q "^parada_memoria" "$BASE/B/logs/cd04_346/fundo_estado.txt"' "parar: codigo 130 registrado (sem trava de memoria)"
checa '! pgrep -f monitor_memoria_cd04.py >/dev/null' "parar: monitor terminou junto"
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

disp_gib() { awk '/^MemAvailable:/{m=$2} /^SwapFree:/{s=$2} END{printf "%.2f", (m+s)/1048576}' /proc/meminfo; }
lastro() { "$PYX" -c "import time,sys; b=b'\x01'*int(float(sys.argv[1])*1073741824); time.sleep(600)" "$1" > /dev/null 2>&1 < /dev/null & echo $!; }

echo "== projeto E: trava ao vivo durante o SIM (memoria livre cai abaixo do limite)"
monta E 900
E=$(entrega E); export CD04_PROJ="$BASE/E"
cp "$SRC/cd04_extrair_texto_fnet.py" "$BASE/E/scripts/cd04_extrair_texto_fnet.py"
LIM=$(awk -v d="$(disp_gib)" 'BEGIN{printf "%.2f", d-1.3}')
echo "  (memoria livre $(disp_gib) GiB; limite do ensaio $LIM GiB)"
( printf 'SIM\n' | CD04_MIN_LIVRE_GIB=$LIM bash "$E/rodar_cd04_346.sh" extrair > "$BASE/E_extrair.txt" 2>&1 ) &
RPID=$!
for _ in $(seq 1 360); do
  "$PYX" -c "import json,sys;d=json.load(open('$BASE/E/logs/cd04_346/progresso.json'));sys.exit(0 if d['estagio']=='extrair' and not d['terminado'] and d['feitos']>0 and d['total']>100 else 1)" 2>/dev/null && break
  sleep 0.5
done
LP=$(lastro 2.2)
wait "$RPID"
kill "$LP" 2>/dev/null; wait "$LP" 2>/dev/null
out=$(cat "$BASE/E_extrair.txt")
checa '[[ "$out" == *"PARADO PELA TRAVA DE MEMORIA"* ]] && grep -q "^extrair 130" "$BASE/E/logs/cd04_346/fundo_estado.txt" && grep -q "^parada_memoria memoria livre" "$BASE/E/logs/cd04_346/fundo_estado.txt"' "trava ao vivo: SIM parado com o codigo 130 e o motivo registrado"
checa '[ ! -e "$BASE/E/data/text_corpus/registry/cd04_v3" ] && ! ls -d "$BASE/E/data/text_corpus/registry/".cd04_tmp_* >/dev/null 2>&1' "trava ao vivo: nada publicado, sem pasta temporaria"
checa '! pgrep -f "cd04_extrair_texto_fnet.py --estagio extrair" >/dev/null && ! pgrep -f monitor_memoria_cd04.py >/dev/null && ! pgrep -f multiprocessing-fork >/dev/null' "trava ao vivo: CD04, filhos e monitor terminados"
checa '[[ "$out" == *"PARADO PELA TRAVA DE MEMORIA"*"memoria livre (RAM + swap)"* ]]' "trava ao vivo: tela mostra o motivo"
AM=$(ls "$BASE/E/logs/cd04_346/"memoria_previa_extrair_*.csv 2>/dev/null | head -1)
checa '[ -n "$AM" ] && [ "$(awk -F, '"'"'NR>1 && $2=="extrair texto nativo" && $5>m{m=$5} END{print m+0}'"'"' "$AM")" -ge 80000 ]' "monitor: o processo principal e o CD04 (mais de 80 MB, com o pandas), nao o lancador"
grep -h "PARADO PELA TRAVA\|^  memoria livre" "$BASE/E_extrair.txt" | head -3

echo "== projeto F: trava ao vivo durante a previa"
monta F 0
E=$(entrega F); export CD04_PROJ="$BASE/F"
cp "$SRC/cd04_extrair_texto_fnet.py" "$BASE/F/scripts/cd04_extrair_texto_fnet.py"
LIM=$(awk -v d="$(disp_gib)" 'BEGIN{printf "%.2f", d-0.8}')
LP=$(lastro 1.6); sleep 3
out=$(echo SIM | CD04_MIN_LIVRE_GIB=$LIM bash "$E/rodar_cd04_346.sh" extrair 2>&1); echo "$out" > "$BASE/F_extrair.txt"
kill "$LP" 2>/dev/null; wait "$LP" 2>/dev/null
checa '[[ "$out" == *"PARE: a memoria livre caiu abaixo de"*"durante a previa"* ]] && [ ! -e "$BASE/F/data/text_corpus/registry/cd04_v3" ] && [[ "$out" != *"Digite SIM"* ]]' "trava na previa: para antes do SIM, nada publicado"
checa '! pgrep -f "cd04_extrair_texto_fnet.py --estagio extrair" >/dev/null && ! pgrep -f monitor_memoria_cd04.py >/dev/null' "trava na previa: processos terminados"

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
