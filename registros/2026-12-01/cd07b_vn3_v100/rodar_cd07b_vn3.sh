#!/usr/bin/env bash
# CD07b, V-N3': validacao das datas declaradas com o Wayback Machine
# (proposta_paralelo_vn3_copia_dup_v1.md, item D; "ok" do usuario em 01/12/2026, 10h18; pre-registro CD07b v2, secao 5).
# Uso (no WSL), na ordem:
#   bash "<esta pasta>/rodar_cd07b_vn3.sh" instalar     confere os sha256, self-test e instala scripts/cd07b_vn3.py
#   bash "<esta pasta>/rodar_cd07b_vn3.sh" sortear      previa, confirmacao (SIM) e amostra de 200 noticias
#   bash "<esta pasta>/rodar_cd07b_vn3.sh" coletar      robots.txt e sonda (5 consultas), confirmacao (SIM) e coleta em
#                                                       segundo plano, com a barra (~1 a 1,5 h)
#   bash "<esta pasta>/rodar_cd07b_vn3.sh" acompanhar   volta a mostrar a barra (Ctrl+C fecha so a barra)
#   bash "<esta pasta>/rodar_cd07b_vn3.sh" parar        interrompe; rodar 'coletar' de novo continua pelo cache
#   bash "<esta pasta>/rodar_cd07b_vn3.sh" avaliar      previa, confirmacao (SIM) e resultado gravado
# D2: titulos e paginas baixadas do Wayback ficam so no WSL; o espelho recebe so URL, datas, contagens e marcas.
set -u

MODO="${1:-}"
ENT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJ="${VN3_PROJ:-$HOME/projetos/Doutorado_Gilberto}"   # VN3_*: so para o ensaio do roteiro
EXTRA="${VN3_EXTRA:-}"
cd "$PROJ" 2>/dev/null || { echo "PARE: pasta do projeto nao encontrada: $PROJ"; exit 1; }
if [ -n "${VN3_PY:-}" ]; then PY="$VN3_PY"; else
  [ -f .venv_gilberto/bin/activate ] || { echo "PARE: .venv_gilberto nao encontrado"; exit 1; }
  set +u; source .venv_gilberto/bin/activate; set -u; PY=python
fi
SCRIPT=scripts/cd07b_vn3.py
SHA_SCRIPT=$(awk '$2=="cd07b_vn3.py"{print $1}' "$ENT/SHA256SUMS" 2>/dev/null)
S=data/text_corpus/staging
AMOSTRA=$S/cd07b_vn3_amostra
CACHE=$S/cd07b_vn3_cache
SAIDA=data/text_corpus/registry/cd07b_vn3_v1
DEST_AMOSTRA="$(dirname "$ENT")/cd07b_vn3_amostra"
DEST_COLETA="$(dirname "$ENT")/cd07b_vn3_coleta"
DEST_SAIDA="$(dirname "$ENT")/cd07b_vn3"
LOGS=logs/cd07b_vn3
EXEC=$LOGS/execucao_atual.txt
PROG=$LOGS/progresso.json
CARIMBO=$(date +%Y%m%d_%H%M%S)
mkdir -p "$LOGS"

sha() { sha256sum "$1" 2>/dev/null | awk '{print $1}'; }
copiar_logs() { mkdir -p "$ENT/logs" 2>/dev/null && cp "$LOGS"/*.txt "$ENT/logs/" 2>/dev/null; return 0; }
pare() {
  printf '\n\nPARE: %s\n' "$1"
  [ -n "${2:-}" ] && [ -f "$2" ] && { echo "--- ultimas linhas de $2 ---"; tail -n 20 "$2"; }
  copiar_logs; echo "Me mande esta tela."; exit 1
}
confirma() {
  local r
  if [ -n "${VN3_SIM:-}" ]; then r="$VN3_SIM"; else read -r -p "$1 Digite SIM para continuar: " r; fi
  [ "$r" = "SIM" ]
}
etapa() {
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
le_execucao() { PID=""; LOG=""; [ -f "$EXEC" ] && . "$EXEC"; }
rodando() { le_execucao; [ -n "$PID" ] && kill -0 "$PID" 2>/dev/null; }
espelho() {  # espelho <origem> <destino> <arquivos...>: tabelas sem texto, com SHA256SUMS_wsl.txt
  local o="$1" d="$2"; shift 2
  mkdir -p "$d"
  for f in "$@"; do cp "$o/$f" "$d/"; done
  ( cd "$d" && sha256sum -- $(ls | grep -v '^SHA256SUMS_wsl.txt$') ) > "$LOGS/sums.tmp" && mv "$LOGS/sums.tmp" "$d/SHA256SUMS_wsl.txt"
}

linha_barra() {
  "$PY" - "$PROG" <<'PY' 2>/dev/null
import json, sys, time
gi = "|/-\\"[int(time.time() * 5) % 4]
try:
    d = json.load(open(sys.argv[1], encoding="utf-8"))
except (OSError, ValueError):
    print(f"[{'.' * 20}]   0%  robots.txt e sonda {gi}"); raise SystemExit
f, t = int(d["feitos"]), max(int(d["total"]), 1)
n = f * 20 // t
eta = d.get("eta_s")
resto = "  concluido" if d.get("terminado") else (f"  {gi}" if eta is None else ("  falta <1 min" if eta < 60 else f"  faltam ~{eta / 60:.0f} min"))
dec = d.get("decorrido_s", 0)
print(f"[{'#' * n}{'.' * (20 - n)}] {f * 100 // t:3d}%  {f} de {t} noticias  {d.get('pedidos', 0)} pedidos  "
      f"{int(dec // 3600)}:{int(dec % 3600 // 60):02d}:{int(dec % 60):02d}{resto}")
PY
}

acompanhar() {
  le_execucao
  [ -n "$LOG" ] || pare "nenhuma coleta registrada"
  local L
  trap 'printf "\n\nBarra fechada; a coleta continua em segundo plano. Para ver de novo: bash \"%s/rodar_cd07b_vn3.sh\" acompanhar\n" "$ENT"; exit 0' INT
  while kill -0 "$PID" 2>/dev/null; do
    L=$(linha_barra) && printf '\r%s\033[K' "$L"
    sleep 1
  done
  trap - INT
  L=$(linha_barra) && printf '\r%s\033[K\n' "$L"
  echo
  grep -vE "^Para gravar" "$LOG" | tail -n 8
  if grep -q "^COLETA: CONCLUIDA" "$LOG"; then
    espelho "$CACHE" "$DEST_COLETA" coleta_resultado.csv coleta_estado.json
    cp "$LOG" "$DEST_COLETA/"
    copiar_logs
    echo "Resultado da coleta (sem texto) copiado para o espelho: $DEST_COLETA"
    echo "Proximo passo: bash \"$ENT/rodar_cd07b_vn3.sh\" avaliar"
  else
    copiar_logs
    echo "A coleta nao terminou (veja acima). Rodar 'coletar' de novo continua pelo cache, sem repetir pedidos."
  fi
  echo "Me mande esta tela."
}

case "$MODO" in
  instalar)
    echo "V-N3': instalacao do cd07b_vn3.py (nada e gravado em data/)"
    ( cd "$ENT" && sha256sum -c --quiet SHA256SUMS ) > "$LOGS/instalar_sha_$CARIMBO.txt" 2>&1 \
      || pare "os sha256 da pasta do espelho nao conferem" "$LOGS/instalar_sha_$CARIMBO.txt"
    [ -f "$S/cd07b_textos_v4/cd07b_textos_meta.csv" ] || pare "a cd07b_textos_v4 nao foi encontrada"
    [ -f config/cd07b_fontes.yaml ] || pare "config/cd07b_fontes.yaml nao encontrado"
    "$PY" -c "import yaml, pyarrow; print('python', __import__('sys').version.split()[0], '| pyyaml', yaml.__version__, '| pyarrow', pyarrow.__version__)" \
      || pare "faltam pacotes no .venv_gilberto"
    etapa "self-test (copia do espelho; ~40 s)" "$LOGS/selftest_espelho_$CARIMBO.txt" "$PY" -u "$ENT/cd07b_vn3.py" --self-test
    grep -q "CD07b-VN3-TESTE: APROVADO" "$LOGS/selftest_espelho_$CARIMBO.txt" \
      || pare "o self-test falhou; nada foi instalado" "$LOGS/selftest_espelho_$CARIMBO.txt"
    if [ -f "$SCRIPT" ] && [ "$(sha "$SCRIPT")" != "$SHA_SCRIPT" ]; then pare "ja existe um $SCRIPT diferente; nada foi instalado"; fi
    cp "$ENT/cd07b_vn3.py" "$SCRIPT" && [ "$(sha "$SCRIPT")" = "$SHA_SCRIPT" ] || pare "a copia do script nao confere"
    etapa "self-test (instalado)" "$LOGS/selftest_$CARIMBO.txt" "$PY" -u "$SCRIPT" --self-test
    grep -q "CD07b-VN3-TESTE: APROVADO" "$LOGS/selftest_$CARIMBO.txt" || pare "o self-test do instalado falhou" "$LOGS/selftest_$CARIMBO.txt"
    grep -h "TESTE: APROVADO" "$LOGS/selftest_$CARIMBO.txt"
    copiar_logs
    echo "INSTALACAO OK. Proximo passo: bash \"$ENT/rodar_cd07b_vn3.sh\" sortear"
    ;;
  sortear)
    exige_instalado
    [ -d "$AMOSTRA" ] && { echo "A amostra ja foi sorteada ($AMOSTRA)."; exit 0; }
    "$PY" -u "$SCRIPT" sortear --root . > "$LOGS/sortear_previa_$CARIMBO.txt" 2>&1 || pare "a previa do sorteio falhou" "$LOGS/sortear_previa_$CARIMBO.txt"
    grep -v "^Para gravar" "$LOGS/sortear_previa_$CARIMBO.txt"
    grep -q "^Total: 200;" "$LOGS/sortear_previa_$CARIMBO.txt" || pare "a amostra nao tem 200 noticias"
    confirma "Gravar a amostra?" || { echo "Nada foi gravado."; exit 0; }
    "$PY" -u "$SCRIPT" sortear --root . --write > "$LOGS/sortear_$CARIMBO.txt" 2>&1 || pare "o sorteio falhou" "$LOGS/sortear_$CARIMBO.txt"
    tail -n 1 "$LOGS/sortear_$CARIMBO.txt"
    espelho "$AMOSTRA" "$DEST_AMOSTRA" cd07b_vn3_amostra.csv cd07b_vn3_alocacao.csv cd07b_vn3_amostra_manifesto.json
    cp "$LOGS/sortear_$CARIMBO.txt" "$DEST_AMOSTRA/"
    copiar_logs
    echo "Amostra (so URL, fonte, ano e data) copiada para o espelho: $DEST_AMOSTRA"
    echo "Proximo passo: bash \"$ENT/rodar_cd07b_vn3.sh\" coletar"
    ;;
  coletar)
    exige_instalado
    rodando && { echo "A coleta ja esta em andamento."; acompanhar; exit 0; }
    [ -d "$AMOSTRA" ] || pare "a amostra ainda nao existe; rode antes 'sortear'."
    if [ -f "$CACHE/coleta_estado.json" ] && grep -q '"incompletos": 0' "$CACHE/coleta_estado.json"; then
      echo "A coleta ja terminou, sem noticias incompletas. Proximo passo: bash \"$ENT/rodar_cd07b_vn3.sh\" avaliar"; exit 0
    fi
    etapa "previa: robots.txt e sonda de 5 consultas (~30 s)" "$LOGS/coletar_previa_$CARIMBO.txt" \
      "$PY" -u "$SCRIPT" coletar --root . $EXTRA
    rc=$?
    grep -v "^Para gravar" "$LOGS/coletar_previa_$CARIMBO.txt"
    [ $rc -eq 0 ] || pare "a previa parou (codigo $rc); nada foi gravado" "$LOGS/coletar_previa_$CARIMBO.txt"
    copiar_logs
    confirma "Iniciar a coleta (1 pedido a cada 5 s ao Wayback, em segundo plano)?" || { echo "Nada foi gravado."; exit 0; }
    LOG="$LOGS/coletar_$CARIMBO.txt"
    rm -f "$PROG"
    setsid nohup "$PY" -u "$SCRIPT" coletar --root . --write --progresso "$PROG" $EXTRA > "$LOG" 2>&1 < /dev/null &
    printf 'PID=%s\nLOG=%s\n' "$!" "$LOG" > "$EXEC"
    sleep 2
    echo "Coleta iniciada as $(date +%H:%M) em segundo plano; log em $LOG"
    echo "Ctrl+C fecha so a barra. Pode fechar o terminal: a coleta continua."
    acompanhar
    ;;
  acompanhar)
    le_execucao; [ -n "$LOG" ] || pare "nenhuma coleta registrada"
    acompanhar
    ;;
  parar)
    rodando || { echo "Nada em execucao."; exit 0; }
    kill -TERM "$PID"; echo "Pedido de parada enviado; aguarde..."
    for _ in $(seq 1 60); do kill -0 "$PID" 2>/dev/null || break; sleep 1; done
    tail -n 2 "$LOG"
    echo "Para continuar: bash \"$ENT/rodar_cd07b_vn3.sh\" coletar"
    ;;
  avaliar)
    exige_instalado
    rodando && pare "a coleta ainda esta em andamento"
    [ -d "$SAIDA" ] && { echo "A V-N3' ja foi gravada ($SAIDA):"; cat "$SAIDA/cd07b_vn3_resumo.txt"; exit 0; }
    "$PY" -u "$SCRIPT" avaliar --root . > "$LOGS/avaliar_previa_$CARIMBO.txt" 2>&1; rc=$?
    grep -v "^Para gravar" "$LOGS/avaliar_previa_$CARIMBO.txt"
    [ $rc -eq 0 ] || pare "a avaliacao nao pode ser gravada (codigo $rc)"
    confirma "Gravar a V-N3'?" || { echo "Nada foi gravado."; exit 0; }
    "$PY" -u "$SCRIPT" avaliar --root . --write > "$LOGS/avaliar_$CARIMBO.txt" 2>&1 || pare "a gravacao falhou" "$LOGS/avaliar_$CARIMBO.txt"
    tail -n 1 "$LOGS/avaliar_$CARIMBO.txt"
    espelho "$SAIDA" "$DEST_SAIDA" cd07b_vn3.csv cd07b_vn3_por_fonte.csv cd07b_vn3_resumo.txt cd07b_vn3_manifesto.json
    cp "$LOGS/avaliar_$CARIMBO.txt" "$DEST_SAIDA/"
    copiar_logs
    echo "Resultado (sem texto) copiado para o espelho: $DEST_SAIDA"
    echo "Me mande esta tela."
    ;;
  *)
    sed -n 2,13p "$0"; exit 2
    ;;
esac
