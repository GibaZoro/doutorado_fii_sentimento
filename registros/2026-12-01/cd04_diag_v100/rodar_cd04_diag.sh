#!/usr/bin/env bash
# CD04 - diagnostico so de leitura dos documentos ERRO (44) e VAZIO (7) da cd04_v3/cd04_v4
# (pendencia das secoes 7.19 e 7.22 do registro P9). Nada muda no CD04 nem em data/.
# O resultado vai para logs/cd04_diag_erro_vazio/diag_<carimbo>/ e, sem texto de documento, para o espelho.
#
# Uso (no WSL), na ordem:
#   bash "<esta pasta>/rodar_cd04_diag.sh" instalar       confere o sha256, self-test e copia para scripts/
#   bash "<esta pasta>/rodar_cd04_diag.sh" diagnosticar   previa (so mostra o resumo); com SIM, grava e copia ao espelho
set -u

MODO="${1:-}"
ENT="$(cd "$(dirname "$0")" && pwd)"                         # pasta da entrega, no espelho
PROJ="${DIAG_PROJ:-$HOME/projetos/Doutorado_Gilberto}"       # DIAG_*: so para o ensaio do roteiro
cd "$PROJ" 2>/dev/null || { echo "PARE: pasta do projeto nao encontrada: $PROJ"; exit 1; }
if [ -n "${DIAG_PY:-}" ]; then
  PY="$DIAG_PY"
else
  [ -f .venv_gilberto/bin/activate ] || { echo "PARE: .venv_gilberto nao encontrado"; exit 1; }
  set +u; source .venv_gilberto/bin/activate; set -u
  PY=python
fi
NOME=cd04_diag_erro_vazio.py
SCRIPT=scripts/$NOME
DIA_ESPELHO="$(dirname "$ENT")"                              # registros/<data> no espelho
LOGS=logs/cd04_diag_erro_vazio
CARIMBO=$(date +%Y%m%d_%H%M%S)
mkdir -p "$LOGS"

pare() { echo "PARE: $*"; exit 1; }
sha() { sha256sum "$1" | cut -c1-64; }
esperado() { awk -v n="$1" '$2==n{print $1}' "$ENT/SHA256SUMS"; }

girar() {   # girar "rotulo" comando...  (indicador girando com o tempo passado; o comando grava o proprio log)
  local rot="$1"; shift
  "$@" & local pid=$! s='|/-\' i=0 t0=$SECONDS
  while kill -0 "$pid" 2>/dev/null; do
    printf "\r%s %s  %ds " "${s:i++%4:1}" "$rot" $((SECONDS - t0)); sleep 0.2
  done
  wait "$pid"; local rc=$?
  printf "\r[%s] %s  %ds   \n" "$([ $rc -eq 0 ] && echo ok || echo FALHOU)" "$rot" $((SECONDS - t0))
  return $rc
}
selftest() { "$PY" "$1" --self-test > "$2" 2>&1; }

case "$MODO" in
  instalar)
    echo "CD04 diagnostico ERRO/VAZIO: instalacao (nada e gravado em data/)"
    [ "$(sha "$ENT/$NOME")" = "$(esperado $NOME)" ] || pare "o $NOME do espelho nao confere com o SHA256SUMS"
    "$PY" -c "import sys, pypdfium2, pypdf, pandas, pyarrow, PIL, numpy; print('python', sys.version.split()[0])" \
      || pare "faltam bibliotecas no ambiente (pypdfium2, pypdf, pandas, pyarrow, pillow, numpy)"
    command -v tesseract > /dev/null || echo "Aviso: tesseract nao encontrado; o OCR de teste nao sera feito."
    LOG1="$LOGS/selftest_espelho_$CARIMBO.txt"
    girar "self-test (copia do espelho; ~15 s)" selftest "$ENT/$NOME" "$LOG1" || pare "self-test reprovado (log: $LOG1)"
    if [ -f "$SCRIPT" ] && [ "$(sha "$SCRIPT")" != "$(esperado $NOME)" ]; then
      pare "ja existe um $SCRIPT diferente; nada foi trocado"
    fi
    mkdir -p scripts
    cp "$ENT/$NOME" "$SCRIPT"
    LOG2="$LOGS/selftest_instalado_$CARIMBO.txt"
    girar "self-test (instalado)" selftest "$SCRIPT" "$LOG2" || pare "self-test do instalado reprovado (log: $LOG2)"
    tail -1 "$LOG2"
    echo "INSTALACAO OK. Proximo passo: bash \"$ENT/rodar_cd04_diag.sh\" diagnosticar"
    ;;
  diagnosticar)
    [ -f "$SCRIPT" ] || pare "rode antes: bash \"$ENT/rodar_cd04_diag.sh\" instalar"
    [ "$(sha "$SCRIPT")" = "$(esperado $NOME)" ] || pare "o $SCRIPT instalado nao e o desta pasta"
    echo "Previa (so leitura; nada e gravado):"
    "$PY" -u "$SCRIPT" --root . | tee "$LOGS/previa_$CARIMBO.txt"
    rc=${PIPESTATUS[0]}
    [ "$rc" -eq 0 ] || pare "a previa parou (codigo $rc)"
    if [ -n "${DIAG_SIM+x}" ]; then resp="$DIAG_SIM"; else read -r -p "Gravar o diagnostico? Digite SIM para continuar: " resp; fi
    [ "$resp" = "SIM" ] || { echo "Nada foi gravado."; exit 0; }
    SAIDA="$LOGS/diag_$CARIMBO"
    "$PY" -u "$SCRIPT" --root . --write --saida "$SAIDA" | tee "$LOGS/gravacao_$CARIMBO.txt"
    rc=${PIPESTATUS[0]}
    [ "$rc" -eq 0 ] || pare "a gravacao parou (codigo $rc)"
    DEST="$DIA_ESPELHO/cd04_diag_erro_vazio"
    [ -e "$DEST" ] && DEST="${DEST}_$CARIMBO"
    mkdir -p "$DEST"
    cp "$SAIDA"/* "$DEST/"
    ( cd "$SAIDA" && sha256sum -- * ) > "$DEST/SHA256SUMS_wsl.txt"
    ( cd "$DEST" && sha256sum -c --quiet SHA256SUMS_wsl.txt ) || pare "a copia no espelho nao confere"
    echo "Copia no espelho (sem texto de documento), conferida: $DEST"
    echo "Me mande esta tela."
    ;;
  *)
    echo "Uso: bash \"$ENT/rodar_cd04_diag.sh\" instalar | diagnosticar"
    exit 2
    ;;
esac
