#!/usr/bin/env bash
# Copia de seguranca do projeto para o HD externo
# (proposta_paralelo_vn3_copia_dup_v1.md, item C; "ok" do usuario em 01/12/2026, 10h18: C1a e C2).
# Uso (no WSL), na ordem:
#   bash "<esta pasta>/rodar_copia.sh" instalar      confere os sha256, roda o self-test e instala scripts/copia_seguranca.py
#   bash "<esta pasta>/rodar_copia.sh" copiar        previa, confirmacao (SIM) e copia completa em segundo plano, com a barra
#   bash "<esta pasta>/rodar_copia.sh" acompanhar    volta a mostrar a barra (Ctrl+C fecha so a barra; a copia continua)
#   bash "<esta pasta>/rodar_copia.sh" parar         interrompe; rodar 'copiar' de novo retoma a mesma pasta
#   bash "<esta pasta>/rodar_copia.sh" verificar     rele do HD a ultima copia e confere o sha256 (depois de reconectar o HD)
#   bash "<esta pasta>/rodar_copia.sh" incremental   mais tarde: so o que mudou desde a ultima copia, numa pasta nova
# Destino: D:\Arquivos Gilberto\doutorado_backup (no WSL: /mnt/d/Arquivos Gilberto/doutorado_backup).
# D2: a copia leva WARC e textos de noticias para o HD; o HD fica fora de nuvem e nada dele vai para o espelho.
set -u

MODO="${1:-}"
ENT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJ="${COPIA_PROJ:-$HOME/projetos/Doutorado_Gilberto}"            # COPIA_*: so para o ensaio do roteiro
MNT="${COPIA_MNT:-/mnt/d}"
PAI="${COPIA_PAI:-$MNT/Arquivos Gilberto}"
DESTINO="$PAI/doutorado_backup"
EXTRA="${COPIA_EXTRA:-}"                                            # ensaio: --permitir-mesmo-disco
cd "$PROJ" 2>/dev/null || { echo "PARE: pasta do projeto nao encontrada: $PROJ"; exit 1; }
if [ -n "${COPIA_PY:-}" ]; then PY="$COPIA_PY"; else
  [ -f .venv_gilberto/bin/activate ] || { echo "PARE: .venv_gilberto nao encontrado"; exit 1; }
  set +u; source .venv_gilberto/bin/activate; set -u; PY=python
fi
SCRIPT=scripts/copia_seguranca.py
SHA_SCRIPT=$(awk '$2=="copia_seguranca.py"{print $1}' "$ENT/SHA256SUMS" 2>/dev/null)
LOGS=logs/copia
EXEC=$LOGS/execucao_atual.txt
PROG=$LOGS/progresso.json
DEST_ESPELHO="$(dirname "$ENT")/copia_seguranca"
CARIMBO=$(date +%Y%m%d_%H%M%S)
mkdir -p "$LOGS"

sha() { sha256sum "$1" 2>/dev/null | awk '{print $1}'; }
copiar_logs() { mkdir -p "$ENT/logs" 2>/dev/null && cp "$LOGS"/*.txt "$ENT/logs/" 2>/dev/null; return 0; }
pare() {  # pare <mensagem> [log]
  printf '\n\nPARE: %s\n' "$1"
  [ -n "${2:-}" ] && [ -f "$2" ] && { echo "--- ultimas linhas de $2 ---"; tail -n 20 "$2"; }
  copiar_logs; echo "Me mande esta tela."; exit 1
}
confirma() {
  local r
  if [ -n "${COPIA_SIM:-}" ]; then r="$COPIA_SIM"; else read -r -p "$1 Digite SIM para continuar: " r; fi
  [ "$r" = "SIM" ]
}
etapa() {  # etapa <titulo> <log> <comando...>: indicador girando e tempo (sem porcentagem conhecida)
  local titulo="$1" log="$2"; shift 2
  "$@" > "$log" 2>&1 < /dev/null &
  local pid=$! t0 i=0 giro='|/-\'
  t0=$(date +%s)
  trap 'kill -TERM $pid 2>/dev/null' INT TERM
  while kill -0 "$pid" 2>/dev/null; do
    printf '\r[%s] %s  %ds\033[K' "${giro:i++%4:1}" "$titulo" "$(( $(date +%s) - t0 ))"
    sleep 0.2
  done
  wait "$pid"; local rc=$?
  trap - INT TERM
  printf '\r[%s] %s  %ds\033[K\n' "$( [ $rc -eq 0 ] && echo ok || echo ERRO )" "$titulo" "$(( $(date +%s) - t0 ))"
  return $rc
}
exige_instalado() {
  [ -n "$SHA_SCRIPT" ] && [ "$(sha "$SCRIPT")" = "$SHA_SCRIPT" ] || pare "o $SCRIPT instalado nao e o desta pasta; rode antes 'instalar'."
}
exige_hd() {
  if ! mountpoint -q "$MNT" 2>/dev/null && [ -z "${COPIA_SEM_MOUNTPOINT:-}" ]; then
    echo "O HD (D:) nao esta visivel no WSL em $MNT."
    echo "Confira se ele esta conectado e aparece como D: no Windows. Depois rode (pede a sua senha do Linux):"
    echo "   sudo mkdir -p $MNT && sudo mount -t drvfs D: $MNT"
    pare "HD nao montado em $MNT"
  fi
  [ -d "$PAI" ] || pare "a pasta '$PAI' nao existe no HD (esperado: D:\\Arquivos Gilberto)"
}
le_execucao() { PID=""; LOG=""; QUAL=""; [ -f "$EXEC" ] && . "$EXEC"; }
rodando() { le_execucao; [ -n "$PID" ] && kill -0 "$PID" 2>/dev/null; }

linha_barra() {  # <t0>
  "$PY" - "$PROG" "$1" <<'PY' 2>/dev/null
import json, sys, time
t0 = float(sys.argv[2]); seg = time.time() - t0
def g(n): return f"{n / 1024 ** 3:.1f}".replace(".", ",")
try:
    d = json.load(open(sys.argv[1], encoding="utf-8"))
except (OSError, ValueError):
    d = None
gi = "|/-\\"[int(time.time() * 5) % 4]
if not d:
    print(f"[{'.' * 20}]   0%  preparando {gi}"); raise SystemExit
f, t = int(d["feitos"]), max(int(d["total"]), 1)
n = f * 20 // t
eta = d.get("eta_s")
if d.get("terminado"):
    resto = "  concluido"
elif eta is None:
    resto = f"  {gi}"
elif eta < 60:
    resto = "  falta <1 min"
else:
    resto = f"  faltam ~{eta / 60:.0f} min"
dec = d.get("decorrido_s", 0)
print(f"[{'#' * n}{'.' * (20 - n)}] {f * 100 // t:3d}%  {d.get('etapa', '')}  {d.get('arquivos', 0)} de "
      f"{d.get('arquivos_total', 0)} arquivos  {g(f)} de {g(t)} GB lidos+gravados  "
      f"{int(dec // 3600)}:{int(dec % 3600 // 60):02d}:{int(dec % 60):02d}{resto}")
PY
}

acompanhar() {
  le_execucao
  [ -n "$LOG" ] || pare "nenhuma execucao registrada"
  local t0 L; t0=$(date +%s)
  trap 'printf "\n\nBarra fechada; a execucao continua em segundo plano. Para ver de novo: bash \"%s/rodar_copia.sh\" acompanhar\n" "$ENT"; exit 0' INT
  while kill -0 "$PID" 2>/dev/null; do
    L=$(linha_barra "$t0") && printf '\r%s\033[K' "$L"
    sleep 1
  done
  trap - INT
  L=$(linha_barra "$t0") && printf '\r%s\033[K\n' "$L"
  echo
  grep -vE "^(PASTA_COPIA=|Para gravar)" "$LOG" | tail -n 14
  finalizar
}

finalizar() {
  le_execucao
  local pasta; pasta=$(grep -m1 '^PASTA_COPIA=' "$LOG" 2>/dev/null | cut -d= -f2)
  if grep -q '^VERIFICACAO:' "$LOG" 2>/dev/null; then
    mkdir -p "$DEST_ESPELHO" && cp "$LOG" "$DEST_ESPELHO/" 2>/dev/null
    grep -q '^VERIFICACAO: OK' "$LOG" && echo "Verificacao sem problemas." || echo "A verificacao achou problemas (acima)."
    copiar_logs; echo "Me mande esta tela."; return
  fi
  if grep -q '^INTERROMPIDA' "$LOG" 2>/dev/null; then
    echo "A copia foi interrompida. Para retomar a mesma pasta: bash \"$ENT/rodar_copia.sh\" $QUAL"
    copiar_logs; return
  fi
  grep -q '^STATUS: ' "$LOG" 2>/dev/null || { copiar_logs; pare "a execucao terminou sem STATUS" "$LOG"; }
  [ -n "$pasta" ] && [ -d "$DESTINO/$pasta/_copia" ] || pare "pasta da copia nao encontrada ($pasta)" "$LOG"
  local doc="documentacao/copias/$pasta" esp="$DEST_ESPELHO/$pasta"
  mkdir -p "$doc" "$esp"
  for f in manifesto_copia.json catalogo.csv falhas.csv registros_divergentes.csv removidos.csv links.csv; do
    cp "$DESTINO/$pasta/_copia/$f" "$doc/" 2>/dev/null
  done
  cp "$LOG" "$doc/"
  for f in manifesto_copia.json falhas.csv registros_divergentes.csv removidos.csv; do
    cp "$DESTINO/$pasta/_copia/$f" "$esp/" 2>/dev/null
  done
  cp "$LOG" "$esp/"
  ( cd "$esp" && sha256sum -- $(ls | grep -v '^SHA256SUMS_wsl.txt$') ) > "$LOGS/sums_espelho.tmp" && mv "$LOGS/sums_espelho.tmp" "$esp/SHA256SUMS_wsl.txt"
  copiar_logs
  echo "Manifesto e listas copiados para $doc (WSL) e para o espelho (sem texto; o catalogo completo fica no HD e no WSL)."
  echo "Me mande esta tela."
}

iniciar() {  # iniciar <modo do script> <rotulo>
  local modo="$1" rot="$2"
  LOG="$LOGS/${rot}_$CARIMBO.txt"
  rm -f "$PROG"
  setsid nohup "$PY" -u "$SCRIPT" "$modo" --root . --destino "$DESTINO" --escopo projeto $EXTRA --write \
    --progresso "$PROG" > "$LOG" 2>&1 < /dev/null &
  printf 'PID=%s\nLOG=%s\nQUAL=%s\n' "$!" "$LOG" "$rot" > "$EXEC"
  sleep 2
  echo "Execucao iniciada as $(date +%H:%M) em segundo plano; log em $LOG"
  echo "Ctrl+C fecha so a barra. Pode fechar o terminal: a copia continua."
  acompanhar
}

case "$MODO" in
  instalar)
    echo "Copia de seguranca: instalacao do copia_seguranca.py (nada e copiado ainda)"
    ( cd "$ENT" && sha256sum -c --quiet SHA256SUMS ) > "$LOGS/instalar_sha_$CARIMBO.txt" 2>&1 \
      || pare "os sha256 da pasta do espelho nao conferem" "$LOGS/instalar_sha_$CARIMBO.txt"
    etapa "self-test (copia do espelho)" "$LOGS/selftest_espelho_$CARIMBO.txt" "$PY" -u "$ENT/copia_seguranca.py" --self-test
    grep -q "COPIA-SEGURANCA-TESTE: APROVADO" "$LOGS/selftest_espelho_$CARIMBO.txt" \
      || pare "o self-test falhou; nada foi instalado" "$LOGS/selftest_espelho_$CARIMBO.txt"
    if [ -f "$SCRIPT" ] && [ "$(sha "$SCRIPT")" != "$SHA_SCRIPT" ]; then pare "ja existe um $SCRIPT diferente; nada foi instalado"; fi
    mkdir -p scripts && cp "$ENT/copia_seguranca.py" "$SCRIPT" && [ "$(sha "$SCRIPT")" = "$SHA_SCRIPT" ] || pare "a copia do script nao confere"
    etapa "self-test (instalado)" "$LOGS/selftest_$CARIMBO.txt" "$PY" -u "$SCRIPT" --self-test
    grep -q "COPIA-SEGURANCA-TESTE: APROVADO" "$LOGS/selftest_$CARIMBO.txt" || pare "o self-test do instalado falhou" "$LOGS/selftest_$CARIMBO.txt"
    grep -h "TESTE: APROVADO" "$LOGS/selftest_$CARIMBO.txt"
    copiar_logs
    echo "INSTALACAO OK. Proximo passo: conecte o HD e rode: bash \"$ENT/rodar_copia.sh\" copiar"
    ;;
  copiar|incremental)
    exige_instalado
    rodando && { echo "Ja ha uma execucao em andamento ($QUAL)."; acompanhar; exit 0; }
    exige_hd
    SMODO=$([ "$MODO" = copiar ] && echo previa || echo incremental)
    etapa "previa: medindo o projeto e conferindo o HD" "$LOGS/previa_${MODO}_$CARIMBO.txt" \
      "$PY" -u "$SCRIPT" "$SMODO" --root . --destino "$DESTINO" --escopo projeto $EXTRA
    rc=$?
    grep -v "^Para gravar" "$LOGS/previa_${MODO}_$CARIMBO.txt"
    [ $rc -eq 0 ] || pare "a previa parou (codigo $rc); nada foi copiado"
    grep -q "^PREVIA OK" "$LOGS/previa_${MODO}_$CARIMBO.txt" || pare "a previa nao terminou"
    copiar_logs
    echo
    echo "A copia vai para: $DESTINO (no Windows: D:\\Arquivos Gilberto\\doutorado_backup), numa pasta nova."
    confirma "Copiar (o HD tem de ficar conectado ate o fim; os textos D2 vao para o HD)?" || { echo "Nada foi copiado."; exit 0; }
    iniciar "$MODO" "$MODO"
    ;;
  acompanhar)
    le_execucao; [ -n "$LOG" ] || pare "nenhuma execucao registrada"
    if kill -0 "$PID" 2>/dev/null; then acompanhar; else
      echo "A execucao ($QUAL) ja terminou:"; grep -vE "^(PASTA_COPIA=|Para gravar)" "$LOG" | tail -n 14; finalizar
    fi
    ;;
  parar)
    rodando || { echo "Nada em execucao."; exit 0; }
    kill -TERM "$PID"; echo "Pedido de parada enviado; aguarde..."
    for _ in $(seq 1 60); do kill -0 "$PID" 2>/dev/null || break; sleep 1; done
    tail -n 3 "$LOG"
    echo "Para retomar: bash \"$ENT/rodar_copia.sh\" $QUAL"
    ;;
  verificar)
    exige_instalado
    rodando && { echo "Ja ha uma execucao em andamento ($QUAL)."; acompanhar; exit 0; }
    exige_hd
    LOG="$LOGS/verificar_$CARIMBO.txt"
    rm -f "$PROG"
    setsid nohup "$PY" -u "$SCRIPT" verificar --destino "$DESTINO" --progresso "$PROG" > "$LOG" 2>&1 < /dev/null &
    printf 'PID=%s\nLOG=%s\nQUAL=%s\n' "$!" "$LOG" "verificar" > "$EXEC"
    sleep 2
    echo "Verificacao iniciada em segundo plano (le tudo do HD); log em $LOG. Ctrl+C fecha so a barra."
    acompanhar
    ;;
  *)
    sed -n 2,13p "$0"; exit 2
    ;;
esac
