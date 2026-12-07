#!/usr/bin/env bash
# CD07b: evidencia de data (E1, primeira captura no Wayback) para todo o escopo principal da v5
# (proposta_cd07b_vn3_datacao_v1.md, "ok V1a, V2a e V3a" em 02/12/2026, 07h46; proposta_cd07b_datas_impl_v1.md,
# "U1 e B ok" em 02/12/2026, 09h13: so a E1). Revisao 1.0.1 ("ok O1", 02/12/2026, 17h20): previa de ~1 min com
# 3 pedidos de teste; a sonda dos 48 prefixos vai para dentro da coleta, com a barra; prefixo se paginas <= noticias.
# Revisao 1.0.2 (proposta R1, 02/12/2026): ate 3 pedidos em andamento, com o inicio de cada um espacado de 5 s; sonda
# repetida ate 3 vezes e parada se continuar falhando; previsao pelo ritmo recente. O instalar guarda a 1.0.1 em archive/.
# Uso (no WSL, com o notebook no roteador do celular), na ordem:
#   bash "<esta pasta>/rodar_cd07b_datas.sh" instalar     confere os sha256, self-test e instala scripts/cd07b_datas.py
#   bash "<esta pasta>/rodar_cd07b_datas.sh" coletar      previa (~1 min: robots.txt, uma sonda e uma pagina de teste),
#                                                         confirmacao (SIM) e coleta em segundo plano, com a barra
#   bash "<esta pasta>/rodar_cd07b_datas.sh" acompanhar   volta a mostrar a barra (Ctrl+C fecha so a barra)
#   bash "<esta pasta>/rodar_cd07b_datas.sh" parar        interrompe; rodar 'coletar' de novo continua pelo cache
#   bash "<esta pasta>/rodar_cd07b_datas.sh" avaliar      previa com a conferencia da V-N3', confirmacao (SIM) e gravacao
# D2: o script nao le titulos nem textos; o espelho recebe so URL, datas, contagens e marcas.
set -u

MODO="${1:-}"
ENT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJ="${DATAS_PROJ:-$HOME/projetos/Doutorado_Gilberto}"   # DATAS_*: so para o ensaio do roteiro
EXTRA="${DATAS_EXTRA:-}"
cd "$PROJ" 2>/dev/null || { echo "PARE: pasta do projeto nao encontrada: $PROJ"; exit 1; }
if [ -n "${DATAS_PY:-}" ]; then PY="$DATAS_PY"; else
  [ -f .venv_gilberto/bin/activate ] || { echo "PARE: .venv_gilberto nao encontrado"; exit 1; }
  set +u; source .venv_gilberto/bin/activate; set -u; PY=python
fi
SCRIPT=scripts/cd07b_datas.py
SHA_SCRIPT=$(awk '$2=="cd07b_datas.py"{print $1}' "$ENT/SHA256SUMS" 2>/dev/null)
SHA_100=c26a051469b6d36bee3e572dc1a7394db0cc6b32f33757be8334df91ed7238be   # 1.0.0, entregue em 02/12/2026 e nunca usado para gravar
SHA_101=cceef81c32bae6905761eb2c21ae5375178fb86a1b00b19411811daaa1ff4273   # 1.0.1, coleta de 17h53 (interrompida; o cache vale)
S=data/text_corpus/staging
CACHE=$S/cd07b_datas_cache
SAIDA=data/text_corpus/registry/cd07b_datas_v1
VN3=data/text_corpus/registry/cd07b_vn3_v1
DEST_COLETA="$(dirname "$ENT")/cd07b_datas_coleta"
DEST_SAIDA="$(dirname "$ENT")/cd07b_datas"
LOGS=logs/cd07b_datas
EXEC=$LOGS/execucao_atual.txt
PROG=$LOGS/progresso.json
CARIMBO=$(date +%Y%m%d_%H%M%S)
mkdir -p "$LOGS"

sha() { sha256sum "$1" 2>/dev/null | awk '{print $1}'; }
copiar_logs() { mkdir -p "$ENT/logs" 2>/dev/null && cp "$LOGS"/*.txt "$ENT/logs/" 2>/dev/null; return 0; }
pare() {
  printf '\n\nPARE: %s\n' "$1"
  [ -n "${2:-}" ] && [ -f "$2" ] && { echo "--- ultimas linhas de $2 ---"; tail -n 25 "$2"; }
  copiar_logs; echo "Me mande esta tela."; exit 1
}
confirma() {
  local r
  if [ -n "${DATAS_SIM:-}" ]; then r="$DATAS_SIM"; else read -r -p "$1 Digite SIM para continuar: " r; fi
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
    print(f"[{'.' * 20}]   0%  preparando (robots.txt e primeiros pedidos) {gi}"); raise SystemExit
f, t = int(d["feitos"]), max(int(d["total"]), 1)
fase = d.get("fase", "coleta")
ur = d.get("ultima_resposta_s")
ur = "" if ur is None else f"  ultima resposta {ur:.1f} s"
n = min(f * 20 // t, 20)
eta = d.get("eta_s")
resto = "  concluido" if d.get("terminado") else (f"  {gi}" if eta is None else ("  falta <1 min" if eta < 60 else f"  faltam ~{eta / 60:.0f} min"))
dec = d.get("decorrido_s", 0)
unid = "prefixos (sonda)" if fase == "sonda" else "passos"
print(f"[{'#' * n}{'.' * (20 - n)}] {min(f * 100 // t, 100):3d}%  {f} de {t} {unid}  {d.get('pedidos', 0)} pedidos{ur}  "
      f"{int(dec // 3600)}:{int(dec % 3600 // 60):02d}:{int(dec % 60):02d}{resto}")
PY
}

acompanhar() {
  le_execucao
  [ -n "$LOG" ] || pare "nenhuma coleta registrada"
  local L
  trap 'printf "\n\nBarra fechada; a coleta continua em segundo plano. Para ver de novo: bash \"%s/rodar_cd07b_datas.sh\" acompanhar\n" "$ENT"; exit 0' INT
  while kill -0 "$PID" 2>/dev/null; do
    L=$(linha_barra) && printf '\r%s\033[K' "$L"
    sleep 1
  done
  trap - INT
  L=$(linha_barra) && printf '\r%s\033[K\n' "$L"
  echo
  grep -E "^Plano:|^  [^ ].* noticias  paginas" "$LOG"
  grep -vE "^Para gravar|^sonda [0-9]|^  [^ ].* noticias  paginas|^Plano:" "$LOG" | tail -n 6
  if grep -q "^COLETA: CONCLUIDA" "$LOG"; then
    espelho "$CACHE" "$DEST_COLETA" coleta_resultado.csv coleta_estado.json
    cp "$LOG" "$DEST_COLETA/"
    copiar_logs
    echo "Resultado da coleta (sem texto) copiado para o espelho: $DEST_COLETA"
    echo "Proximo passo: bash \"$ENT/rodar_cd07b_datas.sh\" avaliar"
  else
    copiar_logs
    echo "A coleta nao terminou (veja acima). Rodar 'coletar' de novo continua pelo cache, sem repetir pedidos."
  fi
  echo "Me mande esta tela."
}

case "$MODO" in
  instalar)
    echo "Datas: instalacao do cd07b_datas.py (nada e gravado em data/)"
    ( cd "$ENT" && sha256sum -c --quiet SHA256SUMS ) > "$LOGS/instalar_sha_$CARIMBO.txt" 2>&1 \
      || pare "os sha256 da pasta do espelho nao conferem" "$LOGS/instalar_sha_$CARIMBO.txt"
    [ -f "$S/cd07b_textos_v5/cd07b_textos_meta.csv" ] || pare "a cd07b_textos_v5 nao foi encontrada"
    [ -f "$VN3/cd07b_vn3.csv" ] || pare "a V-N3' gravada nao foi encontrada ($VN3)"
    [ -f config/cd07b_fontes.yaml ] || pare "config/cd07b_fontes.yaml nao encontrado"
    "$PY" -c "import yaml; print('python', __import__('sys').version.split()[0], '| pyyaml', yaml.__version__)" \
      || pare "faltam pacotes no .venv_gilberto"
    etapa "self-test (copia do espelho; ~20 s)" "$LOGS/selftest_espelho_$CARIMBO.txt" "$PY" -u "$ENT/cd07b_datas.py" --self-test
    grep -q "CD07b-DATAS-TESTE: APROVADO" "$LOGS/selftest_espelho_$CARIMBO.txt" \
      || pare "o self-test falhou; nada foi instalado" "$LOGS/selftest_espelho_$CARIMBO.txt"
    if [ -f "$SCRIPT" ] && [ "$(sha "$SCRIPT")" = "$SHA_100" ]; then
      ARQ="archive/CD07b_DATAS_R100_$(date +%Y%m%d)"; mkdir -p "$ARQ" && mv "$SCRIPT" "$ARQ/" && echo "A 1.0.0 foi guardada em $ARQ/"
    fi
    if [ -f "$SCRIPT" ] && [ "$(sha "$SCRIPT")" = "$SHA_101" ]; then
      rodando && pare "a coleta da 1.0.1 ainda esta rodando; rode antes 'parar' (o cache e aproveitado)"
      ARQ="archive/CD07b_DATAS_R101_$(date +%Y%m%d)"; mkdir -p "$ARQ" && mv "$SCRIPT" "$ARQ/" && echo "A 1.0.1 foi guardada em $ARQ/"
    fi
    if [ -f "$SCRIPT" ] && [ "$(sha "$SCRIPT")" != "$SHA_SCRIPT" ]; then pare "ja existe um $SCRIPT diferente; nada foi instalado"; fi
    cp "$ENT/cd07b_datas.py" "$SCRIPT" && [ "$(sha "$SCRIPT")" = "$SHA_SCRIPT" ] || pare "a copia do script nao confere"
    etapa "self-test (instalado)" "$LOGS/selftest_$CARIMBO.txt" "$PY" -u "$SCRIPT" --self-test
    grep -q "CD07b-DATAS-TESTE: APROVADO" "$LOGS/selftest_$CARIMBO.txt" || pare "o self-test do instalado falhou" "$LOGS/selftest_$CARIMBO.txt"
    grep -h "TESTE: APROVADO" "$LOGS/selftest_$CARIMBO.txt"
    copiar_logs
    echo "INSTALACAO OK. Proximo passo (com o notebook no roteador do celular): bash \"$ENT/rodar_cd07b_datas.sh\" coletar"
    ;;
  coletar)
    exige_instalado
    rodando && { echo "A coleta ja esta em andamento."; acompanhar; exit 0; }
    if [ -f "$CACHE/coleta_estado.json" ] && grep -q '"incompletas": 0' "$CACHE/coleta_estado.json"; then
      echo "A coleta ja terminou, sem noticias incompletas. Proximo passo: bash \"$ENT/rodar_cd07b_datas.sh\" avaliar"; exit 0
    fi
    LOGP="$LOGS/coletar_previa_$CARIMBO.txt"
    rm -f "$PROG"
    echo "Previa: robots.txt, uma sonda e uma pagina de teste (~1 min; mais se o Wayback estiver lento)."
    "$PY" -u "$SCRIPT" coletar --root . --progresso "$PROG" $EXTRA > "$LOGP" 2>&1 < /dev/null &
    pidp=$!
    trap 'kill -TERM $pidp 2>/dev/null' INT TERM
    while kill -0 "$pidp" 2>/dev/null; do
      L=$(linha_barra) && printf '\r%s\033[K' "$L"
      sleep 1
    done
    wait "$pidp"; rc=$?
    trap - INT TERM
    L=$(linha_barra) && printf '\r%s\033[K\n' "$L"
    grep -v -e "^Para gravar" -e "^sonda [0-9]" "$LOGP"
    [ $rc -eq 0 ] || pare "a previa parou (codigo $rc); nada foi gravado" "$LOGP"
    copiar_logs
    confirma "Iniciar a coleta (ate 3 pedidos em andamento, com inicio espacado de 5 s, em segundo plano)?" || { echo "Nada foi gravado."; exit 0; }
    LOG="$LOGS/coletar_$CARIMBO.txt"
    rm -f "$PROG"
    setsid nohup "$PY" -u "$SCRIPT" coletar --root . --write --progresso "$PROG" $EXTRA > "$LOG" 2>&1 < /dev/null &
    printf 'PID=%s\nLOG=%s\n' "$!" "$LOG" > "$EXEC"
    sleep 2
    echo "Coleta iniciada as $(date +%H:%M) em segundo plano; log em $LOG"
    echo "Ctrl+C fecha so a barra. Pode fechar o terminal: a coleta continua (mantenha o notebook ligado e no celular)."
    acompanhar
    ;;
  acompanhar)
    le_execucao; [ -n "$LOG" ] || pare "nenhuma coleta registrada"
    acompanhar
    ;;
  parar)
    rodando || { echo "Nada em execucao."; exit 0; }
    kill -TERM "$PID"; echo "Pedido de parada enviado; aguarde..."
    for _ in $(seq 1 150); do kill -0 "$PID" 2>/dev/null || break; sleep 1; done
    tail -n 2 "$LOG"
    echo "Para continuar: bash \"$ENT/rodar_cd07b_datas.sh\" coletar"
    ;;
  avaliar)
    exige_instalado
    rodando && pare "a coleta ainda esta em andamento"
    [ -d "$SAIDA" ] && { echo "As datas ja foram gravadas ($SAIDA):"; cat "$SAIDA/cd07b_datas_resumo.txt"; exit 0; }
    "$PY" -u "$SCRIPT" avaliar --root . > "$LOGS/avaliar_previa_$CARIMBO.txt" 2>&1; rc=$?
    grep -v "^Para gravar" "$LOGS/avaliar_previa_$CARIMBO.txt"
    [ $rc -eq 0 ] || pare "as datas nao podem ser gravadas (codigo $rc)"
    confirma "Gravar as datas?" || { echo "Nada foi gravado."; exit 0; }
    "$PY" -u "$SCRIPT" avaliar --root . --write > "$LOGS/avaliar_$CARIMBO.txt" 2>&1 || pare "a gravacao falhou" "$LOGS/avaliar_$CARIMBO.txt"
    tail -n 1 "$LOGS/avaliar_$CARIMBO.txt"
    espelho "$SAIDA" "$DEST_SAIDA" cd07b_datas.csv cd07b_datas_por_fonte.csv cd07b_datas_por_ano.csv cd07b_datas_resumo.txt cd07b_datas_manifesto.json
    cp "$LOGS/avaliar_$CARIMBO.txt" "$DEST_SAIDA/"
    copiar_logs
    echo "Resultado (sem texto) copiado para o espelho: $DEST_SAIDA"
    echo "Me mande esta tela."
    ;;
  *)
    sed -n 2,13p "$0"; exit 2
    ;;
esac
