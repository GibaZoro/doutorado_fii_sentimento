#!/usr/bin/env bash
# CD07b, fase 2: coletor 1.2.0 ("ok" em 29/11/2026, 8h56: F1a, F2a, F3a e F4a; PROPOSTA_CD07b_rev120_fase2_v1.md).
#
# Uso (no WSL):
#   bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-29/cd07b_v120/rodar_cd07b_fase2.sh" instalar
#   bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-29/cd07b_v120/rodar_cd07b_fase2.sh" coletar
#
# instalar: confere os sha256, roda o self-test, guarda a 1.1.0 em archive/, instala a 1.2.0 e faz a previa
#           (2 paginas por fonte, nada gravado). Para no fim: me mande a tela antes de coletar.
# coletar:  comeca a coleta em segundo plano, separada deste terminal, e mostra a barra de progresso.
#           Fechar o terminal ou apertar Ctrl+C fecha so a barra; a coleta continua. Rodar de novo volta a mostrar
#           a barra. Depois que a coleta termina, rodar de novo continua o que faltou (passada interrompida) ou
#           comeca a passada seguinte, quando ja tiverem passado 12 h (F3a).
set -u

MODO="${1:-}"
PROJ="${CD07B_PROJ:-$HOME/projetos/Doutorado_Gilberto}"    # CD07B_PROJ, CD07B_ESP e CD07B_VERIF: so para o teste do roteiro
ESP="${CD07B_ESP:-/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-29/cd07b_v120}"
VERIF_ESPERADAS="${CD07B_VERIF:-202}"     # self-test da 1.2.0 no projeto real (config real e CD01 real conferidos)
cd "$PROJ" 2>/dev/null || { echo "PARE: pasta do projeto nao encontrada: $PROJ"; exit 1; }
[ -f .venv_gilberto/bin/activate ] || { echo "PARE: .venv_gilberto nao encontrado"; exit 1; }
set +u; source .venv_gilberto/bin/activate; set -u

PY=python
SCRIPT=scripts/cd07b_coletar_portais.py
SHA_110=062a3fb4db6e9e891f139290f86d5503f37ff30d9c650501eadca626abc5eab8
SHA_120=$(awk '$2=="cd07b_coletar_portais.py"{print $1}' "$ESP/SHA256SUMS" 2>/dev/null)
ARQ=archive/CD07b_R110_20261129
LOGS=logs/cd07b_fase2
FASE2=data/text_corpus/raw/portais/_cd07b_fase2
DEST_LOGS="$ESP/logs"
DEST_COLETA="$(dirname "$ESP")/cd07b_fase2_coleta"
mkdir -p "$LOGS"

# ---------------------------------------------------------------- barra de progresso (uma linha, no lugar)
FEITOS=0; TOTAL=1; T0=$(date +%s)
desenha() {  # desenha <texto> <giro>
  local largura=20 n pct cheio vazio t txt
  n=$(( FEITOS * largura / TOTAL )); pct=$(( FEITOS * 100 / TOTAL ))
  printf -v cheio '%*s' "$n" ''; printf -v vazio '%*s' $(( largura - n )) ''
  t=$(( $(date +%s) - T0 ))
  txt=$1; [ "${#txt}" -gt 34 ] && txt="${txt:0:33}~"
  printf '\r[%s%s] %3d%%  %-34s %s %d:%02d\033[K' "${cheio// /#}" "${vazio// /.}" "$pct" "$txt" "$2" $(( t / 60 )) $(( t % 60 ))
}
etapa() {  # etapa <texto> <log> <comando...>
  local texto=$1 log=$2; shift 2
  "$@" > "$log" 2>&1 < /dev/null &
  local pid=$! i=0 g='|/-\'
  while kill -0 "$pid" 2>/dev/null; do desenha "$texto" "${g:i++%4:1}"; sleep 0.2; done
  wait "$pid"; local rc=$?
  FEITOS=$(( FEITOS + 1 )); desenha "$texto" " "
  return $rc
}
copiar_logs() { mkdir -p "$DEST_LOGS" 2>/dev/null && cp "$LOGS"/*.txt "$DEST_LOGS/" 2>/dev/null; return 0; }
pare() {
  printf '\n\nPARE: %s\n' "$1"
  if [ -n "${2:-}" ] && [ -f "$2" ]; then echo "--- ultimas linhas de $2 ---"; tail -n 20 "$2"; fi
  echo "Me mande esta tela."; copiar_logs; exit 1
}
sha() { sha256sum "$1" 2>/dev/null | cut -d' ' -f1; }
CARIMBO=$(date +%Y%m%d_%H%M)

# ---------------------------------------------------------------- instalar
conferir() {
  ( cd "$ESP" && sha256sum -c SHA256SUMS ) || return 1
  "$PY" -V
  "$PY" - <<'PY' || return 1
import sys
from importlib.metadata import version
assert sys.version_info[:2] == (3, 12), sys.version
assert version("trafilatura") == "2.4.0" and version("htmldate") == "1.11.0", "rode antes o passo 1 (instalacao de trafilatura e htmldate)"
print("trafilatura", version("trafilatura"), "| htmldate", version("htmldate"))
PY
  local s; s=$(sha "$SCRIPT")
  [ "$s" = "$SHA_110" ] || [ "$s" = "$SHA_120" ] || { echo "coletor instalado com sha256 inesperado: $s"; return 1; }
  grep -q '^versao_config: 5' config/cd07b_fontes.yaml || { echo "configuracao instalada nao e a v5"; return 1; }
  echo "coletor instalado: $( [ "$s" = "$SHA_110" ] && echo 1.1.0 || echo 1.2.0 ); configuracao v5"
}
selftest_conta() {  # selftest_conta <script>: exige SELF-TEST OK com o numero esperado de verificacoes
  "$PY" -W ignore "$1" --root . --self-test || return 1
}
instalar_copia() {
  local s; s=$(sha "$SCRIPT")
  if [ "$s" = "$SHA_120" ]; then echo "1.2.0 ja instalada"; return 0; fi
  mkdir -p "$ARQ"
  if [ -f "$ARQ/cd07b_coletar_portais.py" ]; then
    [ "$(sha "$ARQ/cd07b_coletar_portais.py")" = "$SHA_110" ] || { echo "$ARQ ja tem outro arquivo"; return 1; }
  else
    cp -p "$SCRIPT" "$ARQ/cd07b_coletar_portais.py" || return 1
  fi
  cp "$ESP/cd07b_coletar_portais.py" "$SCRIPT" || return 1
  [ "$(sha "$SCRIPT")" = "$SHA_120" ] || { echo "sha256 do instalado nao confere"; return 1; }
  echo "1.1.0 guardada em $ARQ; 1.2.0 instalada em $SCRIPT"
}
previa() { "$PY" -W ignore "$SCRIPT" coletar; }
exige_selftest() {  # exige_selftest <log>
  grep -q "^SELF-TEST OK: $VERIF_ESPERADAS verificacoes" "$1"
}

if [ "$MODO" = "instalar" ]; then
  TOTAL=5
  echo "CD07b fase 2: instalacao do coletor 1.2.0 e previa (2 paginas por fonte, nada gravado)"
  etapa "conferir pasta e ambiente" "$LOGS/instalar_conferencia_$CARIMBO.txt" conferir \
    || pare "a conferencia falhou (nada foi instalado)" "$LOGS/instalar_conferencia_$CARIMBO.txt"
  etapa "self-test da 1.2.0 (espelho)" "$LOGS/selftest_120_espelho_$CARIMBO.txt" selftest_conta "$ESP/cd07b_coletar_portais.py" \
    && exige_selftest "$LOGS/selftest_120_espelho_$CARIMBO.txt" \
    || pare "o self-test nao deu $VERIF_ESPERADAS verificacoes (nada foi instalado)" "$LOGS/selftest_120_espelho_$CARIMBO.txt"
  etapa "guardar a 1.1.0 e instalar" "$LOGS/instalar_copia_$CARIMBO.txt" instalar_copia \
    || pare "a copia falhou" "$LOGS/instalar_copia_$CARIMBO.txt"
  etapa "self-test da 1.2.0 instalada" "$LOGS/selftest_120_$CARIMBO.txt" selftest_conta "$SCRIPT" \
    && exige_selftest "$LOGS/selftest_120_$CARIMBO.txt" \
    || pare "o self-test da copia instalada falhou" "$LOGS/selftest_120_$CARIMBO.txt"
  PREV="$LOGS/previa_fase2_$CARIMBO.txt"
  etapa "previa: 2 paginas por fonte" "$PREV" previa || pare "a previa falhou" "$PREV"
  grep -q "42484 paginas" "$PREV" || pare "a previa nao mostrou o plano de 42484 paginas" "$PREV"
  copiar_logs
  printf '\n\nINSTALACAO E PREVIA OK\n'
  grep -E "^plano \(F1a\)|^  coleta \(--write\)|^  WARC:" "$PREV"
  echo "paginas da previa: $(grep -c '^  - ok ' "$PREV") ok de $(grep -c '^  - ' "$PREV") pedidas; sites parados: $(grep -c 'PARADA' "$PREV")"
  echo "Previa completa: $PREV (e no espelho, em logs/). Me mande esta tela; a coleta so comeca depois."
  exit 0
fi

# ---------------------------------------------------------------- coletar
coleta_viva() {
  local pid
  pid=$(cat "$LOGS/coleta.lock" 2>/dev/null) || return 1
  [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null
}
linha_progresso() {
  "$PY" - "$LOGS/progresso.json" <<'PY' 2>/dev/null
import json, sys
from datetime import datetime, timezone
d = json.load(open(sys.argv[1], encoding="utf-8"))
f, t = int(d["feitos"]), max(int(d["total"]), 1)
n = f * 20 // t
seg, fs = float(d["segundos"]), d.get("faltam_s")
if fs is None or f >= t:
    resto = ""
elif fs < 60:
    resto = "  falta <1 min"
elif fs < 5400:
    resto = f"  faltam ~{fs / 60:.0f} min"
else:
    resto = f"  faltam ~{fs / 3600:.1f} h"
par = f"  {d['dominios_parados']} site(s) parado(s)" if d.get("dominios_parados") else ""
atraso = (datetime.now(timezone.utc) - datetime.fromisoformat(d["atualizado_utc"])).total_seconds()
aviso = f"  (sem atualizacao ha {atraso / 60:.0f} min)" if atraso > 120 else ""
print(f"[{'#' * n}{'.' * (20 - n)}] {f * 100 // t:3d}%  {f} de {t}  {int(seg // 3600)}:{int(seg % 3600 // 60):02d} h"
      f"{resto}{par}{aviso}")
PY
}
copiar_coleta() {
  local s d
  mkdir -p "$DEST_COLETA" || return 1
  for s in "$FASE2"/sessoes/*/; do
    [ -f "$s/resumo_sessao.json" ] || continue          # sessao em andamento ou cortada: copiada quando terminar
    d="$DEST_COLETA/$(basename "$s")"
    mkdir -p "$d"
    cp "$s"/eventos.jsonl "$s"/resumo_sessao.json "$s"/resumo_sessao.txt "$d/" || return 1
    ( cd "$s" && sha256sum eventos.jsonl resumo_sessao.json resumo_sessao.txt ) > "$d/SHA256SUMS_wsl.txt"
    ( cd "$d" && sha256sum -c --quiet SHA256SUMS_wsl.txt ) || return 1
  done
  cp "$FASE2/plano_fase2.json" "$FASE2/plano_fase2.csv" "$DEST_COLETA/" 2>/dev/null
  ( cd "$FASE2" && sha256sum plano_fase2.json plano_fase2.csv ) > "$DEST_COLETA/SHA256SUMS_plano_wsl.txt" 2>/dev/null
  ( cd "$DEST_COLETA" && sha256sum -c --quiet SHA256SUMS_plano_wsl.txt )
}
fim_da_coleta() {
  local ultimo
  ultimo=$(ls "$LOGS"/coletar_*.txt 2>/dev/null | sort | tail -1)
  printf '\n\n'
  [ -n "$ultimo" ] && cat "$ultimo"
  if copiar_coleta; then echo "Resumos e diarios (sem texto) copiados para $DEST_COLETA"; else echo "AVISO: a copia para o espelho falhou"; fi
  copiar_logs
  echo "Me mande esta tela."
}

if [ "$MODO" = "coletar" ]; then
  [ "$(sha "$SCRIPT")" = "$SHA_120" ] || { echo "PARE: o coletor instalado nao e a 1.2.0; rode antes com 'instalar'."; exit 1; }
  if coleta_viva; then
    echo "A coleta ja esta rodando (pid $(cat "$LOGS/coleta.lock")). Mostrando o progresso."
  else
    LOG="$LOGS/coletar_$(date +%Y%m%d_%H%M%S).txt"
    setsid nohup "$PY" -W ignore "$SCRIPT" coletar --write > "$LOG" 2>&1 < /dev/null &
    LANCADO=$!
    for _ in $(seq 1 240); do
      coleta_viva && break
      kill -0 "$LANCADO" 2>/dev/null || break
      sleep 0.5
    done
    if ! coleta_viva; then
      wait "$LANCADO" 2>/dev/null
      printf '\n'; cat "$LOG"; copiar_coleta > /dev/null 2>&1; copiar_logs
      exit 0
    fi
    echo "Coleta iniciada (pid $(cat "$LOGS/coleta.lock")), separada deste terminal. Log: $LOG"
  fi
  echo "Ctrl+C ou fechar o terminal fecha so esta barra; a coleta continua. Rode de novo para voltar a ver."
  echo "Deixe o computador ligado e sem suspensao ate o fim."
  trap 'printf "\n\nBarra fechada. A coleta continua em segundo plano.\n"; exit 0' INT
  while coleta_viva; do
    L=$(linha_progresso) && printf '\r%s\033[K' "$L"
    sleep 2
  done
  fim_da_coleta
  exit 0
fi

echo "Uso: bash rodar_cd07b_fase2.sh instalar   |   bash rodar_cd07b_fase2.sh coletar"
exit 2
