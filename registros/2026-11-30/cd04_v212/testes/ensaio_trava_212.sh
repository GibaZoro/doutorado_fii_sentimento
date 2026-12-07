# Subconjunto do ensaio_cd04_212.sh (projetos E e F e o monitor alterado), para as mutacoes do roteiro.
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
  local E="$BASE/esp_$1/Documents/doutorado_espelho/registros/2026-11-30/cd04_v212"
  mkdir -p "$E" "$BASE/esp_$1/Downloads"
  cp "$SRC/cd04_extrair_texto_fnet.py" "$SRC/rodar_cd04_346.sh" "$SRC/monitor_memoria_cd04.py" "$E/"
  ( cd "$E" && sha256sum cd04_extrair_texto_fnet.py rodar_cd04_346.sh monitor_memoria_cd04.py > SHA256SUMS )
  echo "$E"
}
export CD04_PY="$PYX" CD04_WORKERS=2 CD04_MIN_GIB=1 CD04_OK_CD02="contrato CD02: PULADO"
export CD04_INTERVALO_MONITOR=0.05     # a previa sintetica dura ~1,5 s; no WSL ela dura ~6 min (intervalo padrao de 0,5 s)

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

echo "== projeto F (de novo): monitor alterado no espelho"
echo "# x" >> "$E/monitor_memoria_cd04.py"
out=$(echo NAO | bash "$E/rodar_cd04_346.sh" extrair 2>&1)
checa '[[ "$out" == *"PARE: monitor_memoria_cd04.py ausente ou diferente"* ]]' "monitor alterado: extrair para"
echo "ENSAIO: $ok ok, $falhas falhas"
[ "$falhas" -eq 0 ]
