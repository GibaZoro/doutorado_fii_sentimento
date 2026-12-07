#!/usr/bin/env bash
# CD04 revisao 2.1.1, escala para os 346 FIIs ("ok" em 29/11/2026: J2a, J3a e V-E0; proposta_fnet_escala_346_v1.md).
#   2.1.1 ("ok" em 30/11/2026, 13h13): so implementacao; os textos vao para o disco em blocos e a memoria nao cresce
#   com o numero de documentos. Metodo e tabelas iguais aos da 2.1.0.
#   Roteiro 2.1.2 ("ok" em 30/11/2026, 16h12, Q1a; o CD04 continua na 2.1.1): a estimativa de memoria usa a curva
#   medida na previa (carga do CD03 separada do crescimento durante a extracao) e o tamanho dos metadados; durante o
#   SIM, uma trava ao vivo para o trabalho (codigo 130, nada publicado) se a memoria livre cair abaixo de 1,5 GiB.
#   Roteiro 2.1.3 ("ok" em 30/11/2026, 21h24, Q2a): so a estimativa do ocr muda. O laco do OCR (feitos < total) fica
#   separado da fase depois dele (reclassificacao de todos os documentos, que na previa ja tem o tamanho total): so o
#   acumulo do laco e multiplicado pela razao de volume; a fase depois do laco entra uma vez, pelo pico medido.
#   extrair: cd03_v2 -> cd04_v3 (texto nativo, em paralelo); ocr: cd04_v3 -> cd04_v4 (limiar fixo 87, J2a).
#   V-E0: os documentos do piloto precisam sair identicos (sha256 do texto) a cd04_v1 e cd04_v2; senao nada e publicado.
#   Auditorias V2', V4' e V5' (J3a): so com documentos dos fundos novos.
# Roda num terminal separado do das noticias.
#
# Uso (no WSL), na ordem:
#   bash "<esta pasta>/rodar_cd04_346.sh" instalar        confere os sha256, self-test, guarda a instalada (2.1.0 ou
#                                                         2.0.0) em archive/ e instala a 2.1.1
#   bash "<esta pasta>/rodar_cd04_346.sh" extrair         previa so com o piloto (V-E0) e estimativas; com SIM, extrai
#                                                         todos e publica cd04_v3 em segundo plano, com a barra
#   bash "<esta pasta>/rodar_cd04_346.sh" auditar v2      abre a pagina de auditoria V2' (fundos novos)
#   bash "<esta pasta>/rodar_cd04_346.sh" avaliar v2 [CSV]  V2' e V4' (CSV padrao: o mais novo em Downloads); com SIM,
#                                                         publica cd04_v3_auditoria
#   bash "<esta pasta>/rodar_cd04_346.sh" ocr             previa so com o piloto (V-E0); com SIM, OCR e publica cd04_v4
#   bash "<esta pasta>/rodar_cd04_346.sh" auditar v5 ; avaliar v5 [CSV]
#   bash "<esta pasta>/rodar_cd04_346.sh" estado          o que ja foi publicado e se ha trabalho rodando
#   bash "<esta pasta>/rodar_cd04_346.sh" parar           para o trabalho em segundo plano (nada e publicado)
#
# extrair/ocr: Ctrl+C ou fechar o terminal fecha so a barra; o trabalho continua. Rodar de novo volta a mostrar a barra.
set -u

MODO="${1:-}"
ENT="$(cd "$(dirname "$0")" && pwd)"                         # pasta da entrega, no espelho
PROJ="${CD04_PROJ:-$HOME/projetos/Doutorado_Gilberto}"       # CD04_*: so para o ensaio do roteiro
cd "$PROJ" 2>/dev/null || { echo "PARE: pasta do projeto nao encontrada: $PROJ"; exit 1; }
if [ -n "${CD04_PY:-}" ]; then
  PY="$CD04_PY"
else
  [ -f .venv_gilberto/bin/activate ] || { echo "PARE: .venv_gilberto nao encontrado"; exit 1; }
  set +u; source .venv_gilberto/bin/activate; set -u
  PY=python
fi

SCRIPT=scripts/cd04_extrair_texto_fnet.py
SHA_200="${CD04_SHA_200:-207e25d2d7272ea3c936dd5563ad95ee9e2e6e858b3bede79170e11a234183ed}"
SHA_210="${CD04_SHA_210:-b69dbc13dc3f328c60cbd133a24895d713399dee30e731c6db9b784174638b20}"
SHA_NOVA=$(awk '$2=="cd04_extrair_texto_fnet.py"{print $1}' "$ENT/SHA256SUMS" 2>/dev/null)
OK_SELFTEST="${CD04_OK:-CD04-TESTE: APROVADO (CD04_v1 e CD04_v2, revisao 2.1.1; OCR: OK}"
OK_346="escala 346: OK ("
OK_CD02="${CD04_OK_CD02:-contrato CD02: OK (v1 e v2)}"
OK_211="textos em disco: OK (blocos de 2000 linhas ou 4000000 caracteres"
ARQ_200=archive/CD04_R200_20261130
ARQ_210=archive/CD04_R210_20261130
REG=data/text_corpus/registry
CD03_V2=$REG/cd03_v2
V3=$REG/cd04_v3
V4=$REG/cd04_v4
LOGS=logs/cd04_346
PROG=$LOGS/progresso.json
MEMP=$LOGS/memoria_previa.txt
LOCK=$LOGS/fundo.lock
ESTADO=$LOGS/fundo_estado.txt
PICO=$LOGS/pico_memoria_kb.txt
AMOSTRAS=$LOGS/memoria_previa_amostras.csv                    # 2.1.2: curva de memoria da previa
PARADA=$LOGS/parada_memoria.txt                               # 2.1.2: motivo da parada pela trava ao vivo
MONITOR="$ENT/monitor_memoria_cd04.py"
LIMITE_KB=$(awk -v g="${CD04_MIN_LIVRE_GIB:-1.5}" 'BEGIN{printf "%d", g*1048576}')
NPROC=$(nproc 2>/dev/null || echo 4)
WORKERS="${CD04_WORKERS:-12}"
[ "$WORKERS" -gt "$NPROC" ] && WORKERS=$NPROC
MIN_GIB="${CD04_MIN_GIB:-30}"
DOWNLOADS="${CD04_DOWNLOADS:-${ENT%%/Documents/*}/Downloads}"
mkdir -p "$LOGS"
CARIMBO=$(date +%Y%m%d_%H%M%S)

# ---------------------------------------------------------------- barra de progresso (uma linha, no lugar)
FEITOS=0; TOTAL=1; T0=$(date +%s)
desenha() {  # desenha <texto> <giro>
  local largura=20 n pct cheio vazio t txt
  n=$(( FEITOS * largura / TOTAL )); pct=$(( FEITOS * 100 / TOTAL ))
  printf -v cheio '%*s' "$n" ''; printf -v vazio '%*s' $(( largura - n )) ''
  t=$(( $(date +%s) - T0 ))
  txt=$1; [ "${#txt}" -gt 38 ] && txt="${txt:0:37}~"
  printf '\r[%s%s] %3d%%  %-38s %s %d:%02d\033[K' "${cheio// /#}" "${vazio// /.}" "$pct" "$txt" "$2" $(( t / 60 )) $(( t % 60 ))
}
etapa() {  # etapa <texto> <log> <comando...>: passo de duracao desconhecida (giro com tempo decorrido)
  local texto=$1 log=$2; shift 2
  "$@" > "$log" 2>&1 < /dev/null &
  local pid=$! i=0 g='|/-\'
  while kill -0 "$pid" 2>/dev/null; do desenha "$texto" "${g:i++%4:1}"; sleep 0.2; done
  wait "$pid"; local rc=$?
  FEITOS=$(( FEITOS + 1 )); desenha "$texto" " "
  return $rc
}
linha_progresso() {  # linha_progresso <rotulo>: a barra a partir do progresso.json gravado pelo CD04
  "$PY" - "$PROG" "$1" "$T0" <<'PY' 2>/dev/null
import json, sys, time
rot, t0 = sys.argv[2], float(sys.argv[3])
try:
    d = json.load(open(sys.argv[1], encoding="utf-8"))
except (OSError, ValueError):
    d = None
if not d or not d.get("total"):
    g = "|/-\\"[int(time.time() * 5) % 4]
    seg = time.time() - t0
    print(f"[{'.' * 20}]   0%  {rot}: iniciando {g} {int(seg // 60)}:{int(seg % 60):02d}")
    raise SystemExit
from datetime import datetime, timezone
f, t = int(d["feitos"]), max(int(d["total"]), 1)
n = f * 20 // t
seg = float(d.get("decorrido_s") or 0)
if not d.get("terminado"):                      # o JSON e regravado so quando ha avanco: soma o tempo desde entao
    try:
        seg += max(0.0, (datetime.now(timezone.utc) - datetime.fromisoformat(d["atualizado_utc"])).total_seconds())
    except (KeyError, ValueError, TypeError):
        pass
eta = d.get("eta_s")
if d.get("terminado"):
    resto = "  concluido"
elif f >= t:
    g = "|/-\\"[int(time.time() * 5) % 4]
    resto = f"  gravando a publicacao {g}"
elif eta is None:
    resto = ""
elif eta < 60:
    resto = "  falta <1 min"
elif eta < 5400:
    resto = f"  faltam ~{eta / 60:.0f} min"
else:
    resto = f"  faltam ~{eta / 3600:.1f} h"
etapa = (d.get("etapa") or "")[:24]
print(f"[{'#' * n}{'.' * (20 - n)}] {f * 100 // t:3d}%  {f} de {t}  {rot}: {etapa}  "
      f"{int(seg // 3600)}:{int(seg % 3600 // 60):02d} h{resto}")
PY
}
pare() {
  printf '\n\nPARE: %s\n' "$1"
  if [ -n "${2:-}" ] && [ -f "$2" ]; then echo "--- ultimas linhas de $2 ---"; tail -n 25 "$2"; fi
  echo "Me mande esta tela."; copiar_logs; exit 1
}
copiar_logs() { mkdir -p "$ENT/logs" 2>/dev/null && cp "$LOGS"/*.txt "$LOGS"/memoria_*.csv "$ENT/logs/" 2>/dev/null; return 0; }
sha() { sha256sum "$1" 2>/dev/null | cut -d' ' -f1; }
exige_nova() {
  [ "$(sha "$SCRIPT")" = "$SHA_NOVA" ] || { echo "PARE: o CD04 instalado nao e a 2.1.1; rode antes com 'instalar'."; exit 1; }
  [ "$(sha "$MONITOR")" = "$(awk '$2=="monitor_memoria_cd04.py"{print $1}' "$ENT/SHA256SUMS" 2>/dev/null)" ] \
    || { echo "PARE: monitor_memoria_cd04.py ausente ou diferente do SHA256SUMS da entrega."; exit 1; }
}
mem_disp_kb() { awk '/^MemAvailable:/{m=$2} /^SwapFree:/{s=$2} END{print m+s}' /proc/meminfo; }
gib() { awk -v k="$1" 'BEGIN{printf "%.1f", k/1048576}'; }
livre_gib() { echo $(( $(df -B1 --output=avail "$1" 2>/dev/null | tail -1 | tr -d ' ') / 1073741824 )); }

# ---------------------------------------------------------------- instalar
conferir() {
  ( cd "$ENT" && sha256sum -c SHA256SUMS ) || return 1
  "$PY" -V
  "$PY" - <<'PY' || return 1
import os, sys
import pandas, pyarrow, pypdfium2, pypdf, PIL
print("python", sys.version.split()[0], "| pandas", pandas.__version__, "| pyarrow", pyarrow.__version__,
      "| pypdfium2", pypdfium2.version.PYPDFIUM_INFO if hasattr(pypdfium2, "version") else "?", "| pypdf", pypdf.__version__)
if "CD04_PY" not in os.environ:
    assert sys.version_info[:2] == (3, 12), sys.version
PY
  tesseract --version 2>&1 | head -1 || return 1
  tesseract --list-langs 2>&1 | grep -qx por || { echo "tesseract sem o modelo 'por'"; return 1; }
  local s; s=$(sha "$SCRIPT")
  case "$s" in
    "$SHA_200")  echo "CD04 instalado: 2.0.0" ;;
    "$SHA_210")  echo "CD04 instalado: 2.1.0" ;;
    "$SHA_NOVA") echo "CD04 instalado: 2.1.1" ;;
    *) echo "CD04 instalado com sha256 inesperado: $s"; return 1 ;;
  esac
  echo "processos: $WORKERS (nucleos: $NPROC) | memoria disponivel (RAM + swap livre): $(gib "$(mem_disp_kb)") GiB"
  return 0
}
selftest() { "$PY" -u "$1" --self-test --root "$PROJ"; }
exige_ok() { grep -qF "$OK_SELFTEST" "$1" && grep -qF "$OK_346" "$1" && grep -qF "$OK_CD02" "$1" && grep -qF "$OK_211" "$1"; }
instalar_copia() {
  local s; s=$(sha "$SCRIPT")
  local arq ver
  if [ "$s" = "$SHA_NOVA" ]; then echo "2.1.1 ja instalada"; return 0; fi
  case "$s" in
    "$SHA_210") arq=$ARQ_210; ver=2.1.0 ;;
    "$SHA_200") arq=$ARQ_200; ver=2.0.0 ;;
    *) echo "CD04 instalado com sha256 inesperado: $s"; return 1 ;;
  esac
  mkdir -p "$arq"
  if [ -f "$arq/cd04_extrair_texto_fnet.py" ]; then
    [ "$(sha "$arq/cd04_extrair_texto_fnet.py")" = "$s" ] || { echo "$arq ja tem outro arquivo"; return 1; }
  else
    cp -p "$SCRIPT" "$arq/cd04_extrair_texto_fnet.py" || return 1
  fi
  cp "$ENT/cd04_extrair_texto_fnet.py" "$SCRIPT" || return 1
  [ "$(sha "$SCRIPT")" = "$SHA_NOVA" ] || { echo "sha256 do instalado nao confere"; return 1; }
  echo "$ver guardada em $arq; 2.1.1 instalada em $SCRIPT"
}

if [ "$MODO" = "instalar" ]; then
  TOTAL=4
  echo "CD04 escala 346: instalacao da revisao 2.1.1 (nada e extraido; os self-tests levam alguns minutos)"
  etapa "conferir pasta e ambiente" "$LOGS/instalar_conferencia_$CARIMBO.txt" conferir \
    || pare "a conferencia falhou (nada foi instalado)" "$LOGS/instalar_conferencia_$CARIMBO.txt"
  etapa "self-test da 2.1.1 (espelho)" "$LOGS/selftest_211_espelho_$CARIMBO.txt" selftest "$ENT/cd04_extrair_texto_fnet.py" \
    && exige_ok "$LOGS/selftest_211_espelho_$CARIMBO.txt" \
    || pare "o self-test da 2.1.1 falhou (nada foi instalado)" "$LOGS/selftest_211_espelho_$CARIMBO.txt"
  etapa "guardar a instalada e instalar" "$LOGS/instalar_copia_$CARIMBO.txt" instalar_copia \
    || pare "a copia falhou" "$LOGS/instalar_copia_$CARIMBO.txt"
  etapa "self-test da 2.1.1 instalada" "$LOGS/selftest_211_$CARIMBO.txt" selftest "$SCRIPT" \
    && exige_ok "$LOGS/selftest_211_$CARIMBO.txt" \
    || pare "o self-test da copia instalada falhou" "$LOGS/selftest_211_$CARIMBO.txt"
  copiar_logs
  printf '\n\nINSTALACAO OK\n'
  grep -h "^CD04 instalado\|^python\|^tesseract\|^processos" "$LOGS/instalar_conferencia_$CARIMBO.txt"
  cat "$LOGS/instalar_copia_$CARIMBO.txt"
  grep -hF "CD04-TESTE" "$LOGS/selftest_211_$CARIMBO.txt"
  if [ -f "$CD03_V2/cd03_manifesto.json" ]; then
    echo "Proximo passo: bash \"$ENT/rodar_cd04_346.sh\" extrair"
  else
    echo "Proximo passo: publicar a cd03_v2 (bash \"<pasta do CD03 1.4.3>/rodar_fnet_346.sh\" publicar); depois 'extrair'."
  fi
  exit 0
fi

# ---------------------------------------------------------------- trabalho em segundo plano (extrair ou ocr com --write)
fundo_vivo() {
  local pid
  pid=$(cat "$LOCK" 2>/dev/null) || return 1
  [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null
}
fundo_estagio() { awk 'NR==1{print $2}' "$ESTADO" 2>/dev/null; }

if [ "$MODO" = "_fundo" ]; then               # interno: separado do terminal (setsid); 'parar' manda SIGTERM ao grupo
  EST="${2:-}"
  echo $$ > "$LOCK"
  trap 'rm -f "$LOCK"' EXIT
  trap 'echo "pedido de parada recebido (SIGTERM)"' TERM   # o bash espera o Python terminar e registra o codigo
  echo "inicio $EST $(date -Iseconds)" > "$ESTADO"
  echo "=== $EST --write: $(date -Iseconds) | processos $WORKERS | trava ao vivo abaixo de $(gib "$LIMITE_KB") GiB livres ==="
  rm -f "$PARADA"
  "$PY" -u "$SCRIPT" --estagio "$EST" --escala346 --workers "$WORKERS" --write --progresso "$PROG" < /dev/null &
  PYPID=$!
  "$PY" "$MONITOR" --raiz $$ --grupo $$ --ate-pid "$PYPID" --saida "$LOGS/memoria_fundo_${EST}_$CARIMBO.csv" \
    --progresso "$PROG" --limite-kb "$LIMITE_KB" --intervalo 2 --marca "$PARADA" > /dev/null 2>&1 < /dev/null &
  MONPID=$!
  while :; do                                   # o wait volta cedo quando chega um sinal; espera o Python terminar
    wait "$PYPID"; rc=$?
    kill -0 "$PYPID" 2>/dev/null || break
  done
  wait "$MONPID" 2>/dev/null
  echo "$EST $rc" >> "$ESTADO"
  if [ -s "$PARADA" ]; then
    echo "PARADO PELA TRAVA DE MEMORIA: $(cat "$PARADA")"
    echo "parada_memoria $(cat "$PARADA")" >> "$ESTADO"
  fi
  echo "FIM $(date -Iseconds)" >> "$ESTADO"
  exit 0
fi

if [ "$MODO" = "parar" ]; then
  if fundo_vivo; then
    P=$(cat "$LOCK")
    kill -TERM -- "-$P" 2>/dev/null || kill -TERM "$P"
    printf 'Pedido de parada enviado (%s). Esperando terminar' "$(fundo_estagio)"
    for _ in $(seq 1 60); do fundo_vivo || break; printf '.'; sleep 1; done
    echo
    if fundo_vivo; then echo "Ainda rodando; rode 'parar' de novo em 1 minuto."; else echo "Parado. Nada foi publicado."; fi
  else
    echo "Nenhum trabalho rodando."
  fi
  exit 0
fi

# ---------------------------------------------------------------- estado
resumo_publicacao() {  # resumo_publicacao <pasta>
  "$PY" - "$1" <<'PY' 2>/dev/null
import json, sys
m = json.load(open(sys.argv[1] + "/cd04_manifesto.json", encoding="utf-8"))
c, ve0 = m.get("contagens", {}), m.get("ve0") or {}
print(f"  {m.get('versao_metodologica')} (revisao {m.get('revisao_script')}), gerado {m.get('gerado_utc')}; "
      f"V-E0: {'APROVADA' if ve0.get('aprovado') else ve0.get('aprovado')} ({ve0.get('n_iguais')} de {ve0.get('n_referencia')})")
for k in ("n_documentos", "documentos", "n_documentos_d1", "classe_documento", "paginas_ocr", "status_ocr"):
    if k in c:
        print(f"  {k}: {json.dumps(c[k], ensure_ascii=False)[:160]}")
PY
}
if [ "$MODO" = "estado" ]; then
  case "$(sha "$SCRIPT")" in "$SHA_NOVA") v=2.1.1 ;; "$SHA_210") v=2.1.0 ;; "$SHA_200") v=2.0.0 ;; *) v=outro ;; esac
  echo "CD04 instalado: $v"
  for d in "$CD03_V2" "$V3" "$REG/cd04_v3_auditoria" "$V4" "$REG/cd04_v4_auditoria_v5"; do
    if [ -d "$d" ]; then echo "publicada: $d"; [ -f "$d/cd04_manifesto.json" ] && resumo_publicacao "$d"; else echo "ainda nao: $d"; fi
  done
  if fundo_vivo; then echo "rodando em segundo plano: $(fundo_estagio) (pid $(cat "$LOCK"))"; else echo "nada rodando em segundo plano"; fi
  exit 0
fi

# ---------------------------------------------------------------- extrair e ocr
copiar_kit() {  # copiar_kit <pasta publicada> <v2|v5> <destino>: manifesto, tabelas sem texto e a pagina de auditoria
  local pub=$1 pl=$2 dest=$3 f
  mkdir -p "$dest/auditoria_$pl" || return 1
  for f in cd04_manifesto.json "auditoria_$pl.html" "cd04_auditoria_$pl.csv" "cd04_auditoria_${pl}_instrucoes.txt" \
           cd04_paginas_para_ocr.csv cd04_paginas_ocr_resumo.csv cd04_v3_resultado.json cd04_fonte_cd02.yaml; do
    [ -f "$pub/$f" ] && cp "$pub/$f" "$dest/"
  done
  cp "$pub/auditoria_$pl"/*.png "$dest/auditoria_$pl/" 2>/dev/null
  ( cd "$pub" && sha256sum cd04_manifesto.json "auditoria_$pl.html" "cd04_auditoria_$pl.csv" auditoria_"$pl"/*.png ) \
    > "$dest/SHA256SUMS_wsl.txt" 2>/dev/null
  ( cd "$dest" && sha256sum -c --quiet SHA256SUMS_wsl.txt )
}
previa() {  # previa <estagio> <log>: --so-piloto em primeiro plano, com a barra e a curva de memoria (2.1.2)
  local est=$1 log=$2 pid mon inicio minimo m
  rm -f "$PROG" "$PICO" "$MEMP" "$AMOSTRAS" "$PARADA"
  inicio=$(mem_disp_kb); minimo=$inicio
  T0=$(date +%s)
  setsid "$PY" -c 'import resource, subprocess, sys
r = subprocess.call(sys.argv[2:])
open(sys.argv[1], "w").write(str(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss))
sys.exit(r)' "$PICO" "$PY" -u "$SCRIPT" --estagio "$est" --escala346 --so-piloto --workers "$WORKERS" --progresso "$PROG" \
    > "$log" 2>&1 < /dev/null &
  pid=$!
  "$PY" "$MONITOR" --raiz "$pid" --grupo "$pid" --ate-pid "$pid" --saida "$AMOSTRAS" --progresso "$PROG" \
    --limite-kb "$LIMITE_KB" --intervalo "${CD04_INTERVALO_MONITOR:-0.5}" --marca "$PARADA" > /dev/null 2>&1 < /dev/null &
  mon=$!
  trap "kill -TERM -- -$pid 2>/dev/null; printf '\n\nPrevia interrompida. Nada foi publicado.\n'; exit 130" INT
  while kill -0 "$pid" 2>/dev/null; do
    L=$(linha_progresso "previa") && printf '\r%s\033[K' "$L"
    m=$(mem_disp_kb); [ "$m" -lt "$minimo" ] && minimo=$m    # 2.1.1: maior uso de memoria durante a previa
    sleep 0.5
  done
  wait "$pid"; local rc=$?
  wait "$mon" 2>/dev/null
  echo "$inicio $minimo" > "$MEMP"
  trap - INT
  L=$(linha_progresso "previa") && printf '\r%s\033[K' "$L"
  printf '\n'
  return $rc
}
base_kb() {  # memoria de um Python so com as bibliotecas do CD04 carregadas (parte fixa do pico)
  "$PY" -c 'import resource, pandas, pyarrow, pypdfium2, pypdf, PIL; print(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)'
}
estimar() {  # estimar <estagio> <log da previa>: memoria (curva medida, 2.1.2; laco do ocr separado, 2.1.3), tempo e disco
  "$PY" - "$1" "$2" "$PROG" "$CD03_V2" "$V3" "$(mem_disp_kb)" "$(livre_gib "$PROJ")" "$MEMP" "$AMOSTRAS" "$LIMITE_KB" <<'PY'
import csv, json, os, re, statistics, sys
import pandas as pd
import pyarrow.parquet as pq
est, log, prog_f, cd03, v3, disp_kb, livre, memp, amostras_f, limite_kb = sys.argv[1:11]
disp_kb, limite_kb = int(disp_kb), int(limite_kb)
GIB, MIB = 1048576, 1024
txt = open(log, encoding="utf-8", errors="replace").read()
try:
    inicio, minimo = (int(x) for x in open(memp).read().split())
except (OSError, ValueError):
    inicio, minimo = disp_kb, disp_kb
queda = max(inicio - minimo, 0)                   # o que a previa usou de fato no sistema (principal + filhos)
seg = float(json.load(open(prog_f, encoding="utf-8")).get("decorrido_s") or 0)
m = re.search(r"V-E0.*?\nreferencia: .*?\| documentos: (\d+)", txt, re.S)
n_pil = int(m.group(1)) if m else 0
# curva de memoria da previa: a etapa principal e a de maior total no arquivo de progresso
try:
    am = list(csv.DictReader(open(amostras_f, encoding="utf-8")))
except OSError:
    am = []
am = [a for a in am if int(a["principal_kb"] or 0) > 0]
etapas = {}
for a in am:
    if a["etapa"] and int(a["total"] or 0) > 0:
        etapas[a["etapa"]] = max(etapas.get(a["etapa"], 0), int(a["total"]))
if not am or not etapas:
    print("SEM_MEDIDA: a curva de memoria da previa nao foi registrada", flush=True)
    os._exit(0)
principal_etapa = max(etapas, key=etapas.get)
i0 = next(k for k, a in enumerate(am) if a["etapa"] == principal_etapa)
depois = am[i0:]
if len(depois) < 3:
    print("SEM_MEDIDA: poucas medidas durante a etapa principal da previa", flush=True)
    os._exit(0)
pico_carga = max([int(a["principal_kb"]) for a in am[:i0]] or [0])
base = int(am[i0]["principal_kb"])
pico_proc = max(int(a["principal_kb"]) for a in depois)
cresc = max(pico_proc - base, 0)
filhos = max(int(a["filhos_kb"]) for a in am)
if est == "extrair":
    # leitura direta pelo pyarrow (caminho, sem objeto de arquivo do Python): evita a parada no fim do processo
    # vista no ambiente de teste (Python 3.13 com pyarrow 26)
    col = pq.read_table(f"{cd03}/cd03_inventario_fnet.parquet", columns=["categoria_com_download"]).column(0)
    n_tot = sum(1 for x in col.to_pylist() if x)
    razao = n_tot / max(n_pil, 1)
    mp = re.search(r"^paginas: (\d+)", txt, re.M)
    ppd = int(mp.group(1)) / max(n_pil, 1) if mp else 8.0
    # tamanho dos metadados sem texto no processo principal, medido em Python (dicionarios e tabelas do pandas):
    # cerca de 2,0 KiB por documento e 1,15 KiB por pagina
    modelo = n_tot * (2.0 + 1.15 * ppd)
    unid = "documentos"
else:
    ocr = pd.read_csv(f"{v3}/cd04_paginas_para_ocr.csv", usecols=["id"])
    m2 = re.search(r"paginas para OCR: (\d+)", txt)
    n_pil = int(m2.group(1)) if m2 else 0
    n_tot = len(ocr)
    razao = n_tot / max(n_pil, 1)
    ppd = None
    modelo = 0.0                                   # a previa do OCR ja carrega as tabelas (sem texto) da cd04_v3 inteira
    unid = "paginas para OCR"
filhos_tot = filhos * 1.5
if est == "extrair":
    cresc_tot = cresc * razao
    principal_tot = max(pico_carga, base + 1.5 * max(cresc_tot, modelo))
else:
    # 2.1.3: o laco do OCR (feitos < total) e separado da fase depois dele. Depois do laco, a previa reclassifica TODOS os
    # documentos da cd04_v3 (ja no tamanho total; na previa, ate com o texto na memoria): esse pico entra uma vez. So o
    # acumulo do laco (resultados guardados ate o fim) cresce com as paginas: entra x (razao - 1), com margem de 1,5.
    laco = [a for a in depois if a["etapa"] == principal_etapa and int(a["feitos"] or 0) < int(a["total"] or 0)]
    pos = [a for a in depois if int(a["total"] or 0) > 0 and int(a["feitos"] or 0) >= int(a["total"] or 0)]
    if len(laco) < 3:
        print("SEM_MEDIDA: poucas medidas durante o laco do OCR na previa", flush=True)
        os._exit(0)
    base_laco = int(laco[0]["principal_kb"])
    fim_laco = statistics.median(int(a["principal_kb"]) for a in laco[-10:])
    acum = max(fim_laco - base_laco, 0)
    pico_laco = max(int(a["principal_kb"]) for a in laco)
    pico_pos = max([int(a["principal_kb"]) for a in pos] or [0])
    acum_tot = acum * max(razao - 1, 0)
    principal_tot = max(pico_carga, max(pico_laco, pico_pos) + 1.5 * acum_tot)
mem = principal_tot + filhos_tot
t_est = seg * razao + (900 if est == "ocr" else 0)   # ocr: + V3 diagnostico (~15 min)
print(f"Piloto: {n_pil} {unid}; todos: {n_tot} ({razao:.1f}x).")
if est == "extrair":
    print(f"Memoria medida na previa ({len(am)} medidas): carga antes da extracao {pico_carga / GIB:.2f} GiB; inicio da etapa "
          f"'{principal_etapa}' {base / GIB:.2f} GiB; crescimento durante ela {cresc / MIB:.0f} MiB; filhos (soma, pico) "
          f"{filhos / GIB:.2f} GiB; uso total (queda da memoria livre) {queda / GIB:.2f} GiB.")
    print(f"Estimativa para todos: processo principal ~{principal_tot / GIB:.1f} GiB (crescimento medido x {razao:.1f} = "
          f"{cresc_tot / MIB:.0f} MiB; pelo tamanho dos metadados ({ppd:.1f} paginas por documento) {modelo / MIB:.0f} MiB; "
          f"vale o maior, com margem de 1,5); filhos ~{filhos_tot / GIB:.1f} GiB "
          f"(com margem de 1,5); total ~{mem / GIB:.1f} GiB; disponivel (RAM + swap livre): {disp_kb / GIB:.1f} GiB.")
else:
    print(f"Memoria medida na previa ({len(am)} medidas): carga antes do OCR {pico_carga / GIB:.2f} GiB; laco do OCR "
          f"({len(laco)} medidas): inicio {base_laco / GIB:.2f} GiB, fim {fim_laco / GIB:.2f} GiB (acumulo {acum / MIB:.0f} MiB), "
          f"pico {pico_laco / GIB:.2f} GiB; depois do laco (reclassificacao de todos os documentos, ja no tamanho total; "
          f"{len(pos)} medidas): pico {pico_pos / GIB:.2f} GiB; filhos (soma, pico) {filhos / GIB:.2f} GiB; "
          f"uso total (queda da memoria livre) {queda / GIB:.2f} GiB.")
    print(f"Estimativa para todos: processo principal ~{principal_tot / GIB:.1f} GiB (maior pico medido "
          f"{max(pico_laco, pico_pos) / GIB:.2f} GiB + acumulo do laco x {max(razao - 1, 0):.1f} = {acum_tot / MIB:.0f} MiB, "
          f"com margem de 1,5); filhos ~{filhos_tot / GIB:.1f} GiB "
          f"(com margem de 1,5); total ~{mem / GIB:.1f} GiB; disponivel (RAM + swap livre): {disp_kb / GIB:.1f} GiB.")
print(f"Trava ao vivo durante o SIM: o trabalho para (nada publicado) se a memoria livre cair abaixo de {limite_kb / GIB:.1f} GiB.")
print(f"Tempo estimado: ~{t_est / 60:.0f} min. Espaco livre no disco do projeto: {livre} GiB.")
if mem > disp_kb * 0.85:
    print("MEMORIA_INSUFICIENTE")
sys.stdout.flush()
os._exit(0)
PY
}
mostra_previa() {  # mostra_previa <log>
  grep -E "^=== |^J2a:|^referencia: |^primeiros (divergentes|ausentes)|^V-E0:|^PRE-VISUALIZACAO" "$1"
}
explica() {  # explica <estagio> <codigo>
  case "$2" in
    0)   echo "  $1: publicado" ;;
    2)   echo "  $1: erro de uso ou saida ja existente (nada sobrescrito); me mande a tela" ;;
    3)   echo "  $1: V-E0 REPROVADA no trabalho completo; nada publicado; me mande a tela" ;;
    130) echo "  $1: parado a pedido; nada publicado; rode '$1' de novo para recomecar" ;;
    *)   echo "  $1: erro (codigo $2); me mande a tela" ;;
  esac
}
fim_do_fundo() {
  local est ultimo pub pl dest rc
  est=$(fundo_estagio); rc=$(awk -v e="$est" '$1==e{print $2}' "$ESTADO")
  ultimo=$(ls "$LOGS"/fundo_"$est"_*.txt 2>/dev/null | sort | tail -1)
  printf '\n\nRESULTADO (%s)\n' "$est"
  if grep -q "^parada_memoria" "$ESTADO" 2>/dev/null; then
    echo "  $est: PARADO PELA TRAVA DE MEMORIA (codigo ${rc:-?}); nada publicado; me mande a tela"
    grep "^parada_memoria" "$ESTADO" | sed 's/^parada_memoria /  /'
  else
    explica "$est" "${rc:-?}"
  fi
  if [ -n "$ultimo" ]; then
    grep -E "^=== |^J2a|^referencia: |^V-E0:|^Amostra de auditoria|^Auditoria V5|^PUBLICADO EM|^INTERROMPIDO|^ERRO|^AVISO|^PARADO PELA TRAVA|^MEMORIA:" "$ultimo"
    sed -n '/^--- Contagens/,/^$/p' "$ultimo" | head -20
  fi
  if [ "${rc:-}" = "0" ]; then
    if [ "$est" = "extrair" ]; then pub=$V3; pl=v2; dest="$ENT/cd04_v3"; else pub=$V4; pl=v5; dest="$ENT/cd04_v4"; fi
    if copiar_kit "$pub" "$pl" "$dest"; then
      echo "Manifesto e pagina de auditoria $pl copiados para o espelho: $(basename "$dest")/"
    else
      echo "AVISO: a copia para o espelho falhou"
    fi
    if [ "$est" = "extrair" ]; then
      echo "Proximos passos (podem ser em paralelo): bash \"$ENT/rodar_cd04_346.sh\" auditar v2   e   bash \"$ENT/rodar_cd04_346.sh\" ocr"
    else
      echo "Proximo passo: bash \"$ENT/rodar_cd04_346.sh\" auditar v5"
    fi
  fi
  copiar_logs
  echo "Log completo: $ultimo"
  echo "Me mande esta tela."
}
acompanhar() {
  echo "Ctrl+C ou fechar o terminal fecha so esta barra; o trabalho continua. Rode '$(fundo_estagio)' de novo para voltar a ver."
  trap 'printf "\n\nBarra fechada. O trabalho continua em segundo plano.\n"; exit 0' INT
  T0=$(date +%s)
  while fundo_vivo; do
    L=$(linha_progresso "$(fundo_estagio)") && printf '\r%s\033[K' "$L"
    sleep 1
  done
  L=$(linha_progresso "$(fundo_estagio)") && printf '\r%s\033[K' "$L"
  trap - INT
  fim_do_fundo
}

if [ "$MODO" = "extrair" ] || [ "$MODO" = "ocr" ]; then
  exige_nova
  if fundo_vivo; then
    echo "Ja ha trabalho rodando em segundo plano: $(fundo_estagio) (pid $(cat "$LOCK")). Mostrando o progresso."
    acompanhar; exit 0
  fi
  if [ "$MODO" = "extrair" ]; then
    ENTRADA=$CD03_V2/cd03_manifesto.json; SAIDA=$V3
    [ -f "$ENTRADA" ] || { echo "PARE: a cd03_v2 ainda nao foi publicada (rode 'publicar' do CD03 1.4.3)."; exit 1; }
  else
    ENTRADA=$V3/cd04_manifesto.json; SAIDA=$V4
    [ -f "$ENTRADA" ] || { echo "PARE: a cd04_v3 ainda nao foi publicada (rode antes 'extrair')."; exit 1; }
  fi
  if [ -e "$SAIDA" ]; then
    echo "$SAIDA ja esta publicada (nada e refeito nem sobrescrito):"
    resumo_publicacao "$SAIDA"
    [ "$(fundo_estagio)" = "$MODO" ] && grep -q "^FIM" "$ESTADO" 2>/dev/null && fim_do_fundo
    exit 0
  fi
  L_GIB=$(livre_gib "$PROJ")
  [ "$L_GIB" -ge "$MIN_GIB" ] || { echo "PARE: menos de $MIN_GIB GiB livres no disco do projeto ($L_GIB GiB)."; exit 1; }
  LOGP="$LOGS/previa_${MODO}_$CARIMBO.txt"
  echo "CD04 escala 346, $MODO: previa so com os documentos do piloto (V-E0), $WORKERS processos; nada e publicado"
  previa "$MODO" "$LOGP"
  RC=$?
  mostra_previa "$LOGP"
  cp "$AMOSTRAS" "$LOGS/memoria_previa_${MODO}_$CARIMBO.csv" 2>/dev/null
  [ -s "$PARADA" ] && pare "a memoria livre caiu abaixo de $(gib "$LIMITE_KB") GiB durante a previa ($(cat "$PARADA")). Nada foi publicado." "$LOGP"
  [ "$RC" -eq 3 ] && pare "V-E0 REPROVADA: o piloto nao reproduz a referencia. Nada foi publicado; a decisao volta para aprovacao." "$LOGP"
  [ "$RC" -eq 0 ] || pare "a previa falhou (codigo $RC)" "$LOGP"
  grep -q "^V-E0: APROVADA" "$LOGP" || pare "a previa nao mostrou a V-E0 aprovada" "$LOGP"
  EST_TXT=$(estimar "$MODO" "$LOGP") || pare "nao consegui estimar memoria e tempo" "$LOGP"
  echo "$EST_TXT" | grep -v "^MEMORIA_INSUFICIENTE"
  echo "$EST_TXT" >> "$LOGP"
  echo "$EST_TXT" | grep -q "^SEM_MEDIDA" && pare "a curva de memoria da previa nao foi medida; nada foi publicado" "$LOGP"
  if echo "$EST_TXT" | grep -q "^MEMORIA_INSUFICIENTE"; then
    pare "a estimativa de memoria passa de 85% da disponivel. Nada foi publicado. Feche outros programas (e espere outros trabalhos do WSL terminarem) e rode de novo." ""
  fi
  copiar_logs
  if [ "$MODO" = "extrair" ]; then
    printf '\nDigite SIM para extrair todos os documentos e publicar cd04_v3 (em segundo plano): '
  else
    printf '\nDigite SIM para rodar o OCR (V3 diagnostico + todas as paginas, limiar fixo 87) e publicar cd04_v4 (em segundo plano): '
  fi
  read -r RESP
  [ "$RESP" = "SIM" ] || { echo "Nada publicado."; exit 0; }
  LOG="$LOGS/fundo_${MODO}_$CARIMBO.txt"
  rm -f "$PROG"
  : > "$ESTADO"
  setsid nohup bash "$0" _fundo "$MODO" > "$LOG" 2>&1 < /dev/null &
  LANCADO=$!
  for _ in $(seq 1 120); do
    fundo_vivo && break
    kill -0 "$LANCADO" 2>/dev/null || break
    sleep 0.5
  done
  fundo_vivo || grep -q "^FIM" "$ESTADO" 2>/dev/null || pare "o trabalho nao comecou" "$LOG"
  echo "Iniciado, separado deste terminal. Log: $LOG"
  echo "Deixe o computador ligado e sem suspensao ate o fim."
  acompanhar
  exit 0
fi

# ---------------------------------------------------------------- auditar
if [ "$MODO" = "auditar" ]; then
  PL="${2:-}"
  case "$PL" in v2) DEST="$ENT/cd04_v3"; PUB=$V3 ;; v5) DEST="$ENT/cd04_v4"; PUB=$V4 ;;
    *) echo "Uso: bash rodar_cd04_346.sh auditar v2|v5"; exit 2 ;; esac
  if [ ! -f "$DEST/auditoria_$PL.html" ]; then
    [ -f "$PUB/auditoria_$PL.html" ] || { echo "PARE: a publicacao $PUB ainda nao existe."; exit 1; }
    copiar_kit "$PUB" "$PL" "$DEST" || { echo "PARE: a copia da pagina para o espelho falhou."; exit 1; }
  fi
  HTML="$DEST/auditoria_$PL.html"
  WIN=$(wslpath -w "$HTML" 2>/dev/null || echo "$HTML")
  echo "Pagina de auditoria $PL: $WIN"
  if command -v explorer.exe >/dev/null 2>&1; then
    explorer.exe "$WIN" >/dev/null 2>&1
    echo "Aberta no navegador padrao do Windows."
  else
    echo "Abra este arquivo no navegador."
  fi
  echo "Rotule todas as paginas e clique em 'Baixar CSV rotulado' (vai para Downloads). O rotulo fica salvo no navegador"
  echo "se voce fechar e abrir de novo. Depois: bash \"$ENT/rodar_cd04_346.sh\" avaliar $PL"
  exit 0
fi

# ---------------------------------------------------------------- avaliar
if [ "$MODO" = "avaliar" ]; then
  exige_nova
  PL="${2:-}"
  case "$PL" in v2|v5) ;; *) echo "Uso: bash rodar_cd04_346.sh avaliar v2|v5 [CSV]"; exit 2 ;; esac
  CSV="${3:-}"
  if [ -z "$CSV" ]; then
    CSV=$(ls -t "$DOWNLOADS"/cd04_auditoria_"$PL"_346_rotulada*.csv 2>/dev/null | head -1)
    [ -n "$CSV" ] || { echo "PARE: nenhum cd04_auditoria_${PL}_346_rotulada*.csv em $DOWNLOADS (informe o caminho do CSV)."; exit 1; }
  fi
  [ -f "$CSV" ] || { echo "PARE: arquivo nao encontrado: $CSV"; exit 1; }
  echo "CSV rotulado: $CSV ($(date -r "$CSV" '+%d/%m %H:%M'))"
  LOG="$LOGS/avaliar_${PL}_$CARIMBO.txt"
  "$PY" -u "$SCRIPT" --estagio avaliar --escala346 --planilha "$PL" --auditoria "$CSV" > "$LOG" 2>&1
  RC=$?
  grep -E "^=== |^V2'|^V4'|^V5'|^AVISO|^ERRO" "$LOG"
  [ "$RC" -eq 0 ] || pare "a avaliacao falhou (codigo $RC); nada publicado" "$LOG"
  if [ "$PL" = v2 ]; then SA=$REG/cd04_v3_auditoria; else SA=$REG/cd04_v4_auditoria_v5; fi
  printf '\nDigite SIM para publicar o resultado em %s: ' "$SA"
  read -r RESP
  [ "$RESP" = "SIM" ] || { echo "Nada publicado."; exit 0; }
  "$PY" -u "$SCRIPT" --estagio avaliar --escala346 --planilha "$PL" --auditoria "$CSV" --write >> "$LOG" 2>&1 \
    || pare "a publicacao falhou" "$LOG"
  grep -E "^PUBLICADO EM" "$LOG"
  mkdir -p "$ENT/avaliacao_$PL"
  cp "$SA"/*.json "$SA"/*.csv "$ENT/avaliacao_$PL/" 2>/dev/null
  ( cd "$SA" && sha256sum ./*.json ./*.csv ) > "$ENT/avaliacao_$PL/SHA256SUMS_wsl.txt" 2>/dev/null
  copiar_logs
  echo "Resultado copiado para o espelho: avaliacao_$PL/"
  echo "Me mande esta tela."
  exit 0
fi

echo "Uso: bash rodar_cd04_346.sh instalar | extrair | auditar v2|v5 | avaliar v2|v5 [CSV] | ocr | estado | parar"
exit 2
