#!/usr/bin/env bash
# Mutacoes do roteiro 2.1.3 e do monitor: cada erro posto de proposito precisa fazer o ensaio_trava_213.sh falhar.
# Uso: bash mutar_roteiro_213.sh <python> <cd04 2.0.0.py> <cd04 2.1.0.py> <pasta da entrega 2.1.3>
set -u
PYX=$1; V200=$2; V210=$3; SRC=$4
T=$(mktemp -d /tmp/mut213_XXXX)
pegas=0; total=0
muta() {  # muta <nome> <arquivo> <velho> <novo>
  local nome=$1 arq=$2 velho=$3 novo=$4 M="$T/src"
  rm -rf "$M"; mkdir -p "$M/testes"
  cp "$SRC"/cd04_extrair_texto_fnet.py "$SRC"/rodar_cd04_346.sh "$SRC"/monitor_memoria_cd04.py "$M/"
  cp "$SRC"/testes/montar_projeto_cd04.py "$M/testes/"
  "$PYX" - "$M/$arq" "$velho" "$novo" <<'PY' || { echo "ERRO  $nome (texto nao achado)"; return; }
import sys
p, a, b = sys.argv[1:4]
s = open(p).read()
assert s.count(a) == 1, s.count(a)
open(p, "w").write(s.replace(a, b))
PY
  total=$((total+1))
  rm -rf /tmp/ens_cd04_roteiro
  if timeout 900 bash "$SRC/testes/ensaio_trava_213.sh" "$PYX" "$V200" "$V210" "$M" > "$T/saida_$total.txt" 2>&1; then
    echo "ESCAPOU $nome"
  else
    pegas=$((pegas+1)); echo "PEGA    $nome"
  fi
  pkill -f "time.sleep(600)" 2>/dev/null
}
muta "monitor nunca para o trabalho" monitor_memoria_cd04.py "os.killpg(a.grupo, signal.SIGTERM)" "pass"
muta "SIM sem o limite da trava" rodar_cd04_346.sh '--progresso "$PROG" --limite-kb "$LIMITE_KB" --intervalo 2' '--progresso "$PROG" --limite-kb 0 --intervalo 2'
muta "SIM sem registrar a parada" rodar_cd04_346.sh '    echo "parada_memoria $(cat "$PARADA")" >> "$ESTADO"' '    :'
muta "SIM com um unico wait (codigo errado)" rodar_cd04_346.sh '    kill -0 "$PYPID" 2>/dev/null || break' '    break'
muta "previa ignora a trava" rodar_cd04_346.sh '  [ -s "$PARADA" ] && pare' '  false && pare'
muta "extrair sem conferir o monitor" rodar_cd04_346.sh '    || { echo "PARE: monitor_memoria_cd04.py ausente ou diferente do SHA256SUMS da entrega."; exit 1; }' '    || true'
muta "monitor acha o processo errado (o primeiro com o nome)" monitor_memoria_cd04.py 'if script in c and " -c " not in f" {c} ":' 'if script in c:'
echo "MUTACOES DO ROTEIRO: $total; pegas: $pegas; escaparam: $((total-pegas))"
