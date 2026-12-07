#!/usr/bin/env bash
# CD07b, limpeza 1.0.3 (L-A), etapa 1: diagnostico das ancoras (so leitura, so contagens)
# (proposta_cd07b_limpeza_103_v1.md; "ok P1a, P2a e P3a" do usuario em 01/12/2026, 18h42).
# Uso (no WSL), na ordem:
#   bash "<esta pasta>/rodar_cd07b_l3_diag.sh" instalar       confere os sha256, self-test e instala scripts/cd07b_diag_l3.py
#   bash "<esta pasta>/rodar_cd07b_l3_diag.sh" diagnosticar   previa, confirmacao (SIM) e gravacao (~1 min)
# Nada de texto sai do WSL: o espelho recebe so as contagens de cada ancora.
set -u

MODO="${1:-}"
ENT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJ="${L3_PROJ:-$HOME/projetos/Doutorado_Gilberto}"     # L3_*: so para o ensaio do roteiro
cd "$PROJ" 2>/dev/null || { echo "PARE: pasta do projeto nao encontrada: $PROJ"; exit 1; }
if [ -n "${L3_PY:-}" ]; then PY="$L3_PY"; else
  [ -f .venv_gilberto/bin/activate ] || { echo "PARE: .venv_gilberto nao encontrado"; exit 1; }
  set +u; source .venv_gilberto/bin/activate; set -u; PY=python
fi
SCRIPT=scripts/cd07b_diag_l3.py
SHA_SCRIPT=$(awk '$2=="cd07b_diag_l3.py"{print $1}' "$ENT/SHA256SUMS" 2>/dev/null)
S=data/text_corpus/staging
SAIDA=$S/cd07b_l3_diagnostico
DEST="$(dirname "$ENT")/cd07b_l3_diagnostico"
LOGS=logs/cd07b_l3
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
  if [ -n "${L3_SIM:-}" ]; then r="$L3_SIM"; else read -r -p "$1 Digite SIM para continuar: " r; fi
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

case "$MODO" in
  instalar)
    echo "L3: instalacao do diagnostico cd07b_diag_l3.py (nada e gravado em data/)"
    ( cd "$ENT" && sha256sum -c --quiet SHA256SUMS ) > "$LOGS/instalar_sha_$CARIMBO.txt" 2>&1 \
      || pare "os sha256 da pasta do espelho nao conferem" "$LOGS/instalar_sha_$CARIMBO.txt"
    [ -f "$S/cd07b_textos_v4/cd07b_textos_manifesto.json" ] || pare "a cd07b_textos_v4 nao foi encontrada"
    etapa "self-test (copia do espelho; ~10 s)" "$LOGS/selftest_espelho_$CARIMBO.txt" "$PY" -u "$ENT/cd07b_diag_l3.py" --self-test
    grep -q "CD07b-DIAG-L3-TESTE: APROVADO" "$LOGS/selftest_espelho_$CARIMBO.txt" \
      || pare "o self-test falhou; nada foi instalado" "$LOGS/selftest_espelho_$CARIMBO.txt"
    if [ -f "$SCRIPT" ] && [ "$(sha "$SCRIPT")" != "$SHA_SCRIPT" ]; then pare "ja existe um $SCRIPT diferente; nada foi instalado"; fi
    mkdir -p "$(dirname "$SCRIPT")"
    cp "$ENT/cd07b_diag_l3.py" "$SCRIPT" && [ "$(sha "$SCRIPT")" = "$SHA_SCRIPT" ] || pare "a copia do script nao confere"
    etapa "self-test (instalado)" "$LOGS/selftest_$CARIMBO.txt" "$PY" -u "$SCRIPT" --self-test
    grep -q "CD07b-DIAG-L3-TESTE: APROVADO" "$LOGS/selftest_$CARIMBO.txt" || pare "o self-test do instalado falhou" "$LOGS/selftest_$CARIMBO.txt"
    grep -h "TESTE: APROVADO" "$LOGS/selftest_$CARIMBO.txt"
    copiar_logs
    echo "INSTALACAO OK. Proximo passo: bash \"$ENT/rodar_cd07b_l3_diag.sh\" diagnosticar"
    ;;
  diagnosticar)
    [ -n "$SHA_SCRIPT" ] && [ "$(sha "$SCRIPT")" = "$SHA_SCRIPT" ] || pare "o $SCRIPT instalado nao e o desta pasta; rode antes 'instalar'."
    [ -d "$SAIDA" ] && { echo "O diagnostico ja foi gravado ($SAIDA):"; cat "$SAIDA/cd07b_l3_diagnostico_resumo.txt"; exit 0; }
    etapa "previa do diagnostico (~1 min)" "$LOGS/diagnosticar_previa_$CARIMBO.txt" "$PY" -u "$SCRIPT" --root . \
      || pare "a previa falhou; nada foi gravado" "$LOGS/diagnosticar_previa_$CARIMBO.txt"
    grep -v "^Para gravar" "$LOGS/diagnosticar_previa_$CARIMBO.txt"
    confirma "Gravar o diagnostico?" || { echo "Nada foi gravado."; exit 0; }
    etapa "gravacao do diagnostico" "$LOGS/diagnosticar_$CARIMBO.txt" "$PY" -u "$SCRIPT" --root . --write \
      || pare "a gravacao falhou" "$LOGS/diagnosticar_$CARIMBO.txt"
    tail -n 1 "$LOGS/diagnosticar_$CARIMBO.txt"
    mkdir -p "$DEST"
    for f in cd07b_l3_ancoras.csv cd07b_l3_ancoras_por_fonte.csv cd07b_l3_diagnostico_resumo.txt cd07b_l3_diagnostico_manifesto.json; do
      cp "$SAIDA/$f" "$DEST/" || pare "nao consegui copiar $f para o espelho"
    done
    ( cd "$SAIDA" && sha256sum -- * ) > "$DEST/SHA256SUMS_wsl.txt"
    cp "$LOGS/diagnosticar_$CARIMBO.txt" "$DEST/"
    copiar_logs
    echo "Contagens (sem texto) copiadas para o espelho: $DEST"
    echo "Me mande esta tela."
    ;;
  *)
    sed -n 2,7p "$0"; exit 2
    ;;
esac
