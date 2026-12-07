#!/usr/bin/env bash
# CD06 - pagina de rotulagem com as diretrizes v2 (kit de 500 do FNET, anotador A). Roteiro 1.0.0.
# Uso, na raiz do projeto (~/projetos/Doutorado_Gilberto):
#   bash "<esta pasta>/rodar_cd06_pagina_v2.sh" instalar   confere os sha256, self-test e instala o gerador e o modelo v2
#   bash "<esta pasta>/rodar_cd06_pagina_v2.sh" gerar_A    previa, SIM, grava a pagina do kit de 500 e copia para o espelho
#   bash "<esta pasta>/rodar_cd06_pagina_v2.sh" abrir      abre a pagina no navegador do Windows
# Nada muda em data/ alem da pasta nova registry/cd06_v2_pagina_padrao_A. O gerar_html_cd06.py 1.0.0 nao muda.
set -u
MODO="${1:-}"
ENT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY=".venv_gilberto/bin/python"
LOGS="logs/cd06"
CARIMBO="$(date +%Y%m%d_%H%M%S)"
GER=scripts/gerar_html_cd06_v2.py
MOD=scripts/modelo_cd06_v2.html
AMOSTRAS=data/text_corpus/registry/cd06_v1_amostras
KIT="$AMOSTRAS/kit_padrao_A.csv"
MAN="$AMOSTRAS/cd06_amostras_manifesto.json"
SAIDA=data/text_corpus/registry/cd06_v2_pagina_padrao_A
DIRETRIZES="$ENT/DIRETRIZES_ANOTACAO_26A_v2.md"
DEST="$(dirname "$ENT")/cd06_pagina_padrao_A_v2"
PAG_NOME=rotulagem_padrao_A_v2.html

pare() { echo; echo "PARE: $1"; [ -n "${2:-}" ] && [ -f "$2" ] && { echo "--- ultimas linhas de $2 ---"; tail -n 15 "$2"; }; exit 1; }
sha() { sha256sum "$1" | cut -d' ' -f1; }
sha_lista() { awk -v n="$1" '$2==n{print $1}' "$ENT/SHA256SUMS" 2>/dev/null; }
confirma() { local r; read -r -p "$1 Digite SIM para continuar: " r; [ "$r" = "SIM" ]; }
etapa() {  # etapa <titulo> <log> <comando...>: uma linha com indicador girando e o tempo passado
  local titulo="$1" log="$2"; shift 2
  local t0; t0=$(date +%s)
  "$@" > "$log" 2>&1 &
  local pid=$! k=0 g='|/-\'
  trap 'kill -TERM $pid 2>/dev/null' INT TERM
  while kill -0 "$pid" 2>/dev/null; do
    printf '\r[%s] %s  %ds' "${g:k++%4:1}" "$titulo" "$(( $(date +%s) - t0 ))"
    sleep 0.2
  done
  wait "$pid"; local rc=$?
  trap - INT TERM
  printf '\r[%s] %s  %ds\033[K\n' "$( [ $rc -eq 0 ] && echo ok || echo ERRO )" "$titulo" "$(( $(date +%s) - t0 ))"
  return $rc
}
abrir_windows() {
  local f="$1"
  if command -v explorer.exe >/dev/null 2>&1 && command -v wslpath >/dev/null 2>&1; then
    explorer.exe "$(wslpath -w "$f")" >/dev/null 2>&1 || true
    echo "Pagina aberta no navegador do Windows."
  else
    echo "Abra no navegador: $f"
  fi
}

[ -d scripts ] && [ -d data ] || pare "rode na raiz do projeto (cd ~/projetos/Doutorado_Gilberto)"
mkdir -p "$LOGS"

case "$MODO" in
  instalar)
    echo "CD06: instalacao do gerador da pagina v2 (nada e gravado em data/)"
    ( cd "$ENT" && sha256sum -c --quiet SHA256SUMS ) > "$LOGS/pagina_v2_instalar_sha_$CARIMBO.txt" 2>&1 \
      || pare "os sha256 da pasta do espelho nao conferem" "$LOGS/pagina_v2_instalar_sha_$CARIMBO.txt"
    [ -x "$PY" ] || pare "nao achei $PY"
    "$PY" -c "import sys; print('python', sys.version.split()[0])" || pare "python do .venv_gilberto nao roda"
    etapa "self-test (copia do espelho)" "$LOGS/pagina_v2_selftest_espelho_$CARIMBO.txt" "$PY" -u "$ENT/gerar_html_cd06_v2.py" --self-test
    grep -q "CD06-PAGINA-V2-TESTE: APROVADO" "$LOGS/pagina_v2_selftest_espelho_$CARIMBO.txt" \
      || pare "o self-test falhou; nada foi instalado" "$LOGS/pagina_v2_selftest_espelho_$CARIMBO.txt"
    for f in gerar_html_cd06_v2.py modelo_cd06_v2.html; do
      if [ -f "scripts/$f" ] && [ "$(sha "scripts/$f")" != "$(sha_lista "$f")" ]; then pare "ja existe um scripts/$f diferente; nada foi instalado"; fi
    done
    cp "$ENT/gerar_html_cd06_v2.py" "$GER" && cp "$ENT/modelo_cd06_v2.html" "$MOD" || pare "a copia falhou"
    [ "$(sha "$GER")" = "$(sha_lista gerar_html_cd06_v2.py)" ] && [ "$(sha "$MOD")" = "$(sha_lista modelo_cd06_v2.html)" ] \
      || pare "a copia instalada nao confere"
    etapa "self-test (instalado)" "$LOGS/pagina_v2_selftest_$CARIMBO.txt" "$PY" -u "$GER" --self-test
    grep -q "CD06-PAGINA-V2-TESTE: APROVADO" "$LOGS/pagina_v2_selftest_$CARIMBO.txt" || pare "o self-test do instalado falhou" "$LOGS/pagina_v2_selftest_$CARIMBO.txt"
    grep -h "TESTE: APROVADO" "$LOGS/pagina_v2_selftest_$CARIMBO.txt"
    echo "INSTALACAO OK. Proximo passo: bash \"$ENT/rodar_cd06_pagina_v2.sh\" gerar_A"
    ;;
  gerar_A)
    [ -f "$GER" ] && [ "$(sha "$GER")" = "$(sha_lista gerar_html_cd06_v2.py)" ] || pare "o gerador instalado nao e o desta pasta; rode antes 'instalar'."
    [ -f "$MOD" ] && [ "$(sha "$MOD")" = "$(sha_lista modelo_cd06_v2.html)" ] || pare "o modelo instalado nao e o desta pasta; rode antes 'instalar'."
    [ "$(sha "$DIRETRIZES")" = "$(sha_lista DIRETRIZES_ANOTACAO_26A_v2.md)" ] || pare "as diretrizes v2 da pasta nao conferem com o SHA256SUMS"
    if [ -d "$SAIDA" ]; then
      echo "A pagina ja foi gravada ($SAIDA)."
      [ -f "$DEST/$PAG_NOME" ] && abrir_windows "$DEST/$PAG_NOME"
      exit 0
    fi
    "$PY" -u "$GER" "$KIT" --manifesto "$MAN" --modelo "$MOD" --diretrizes "$DIRETRIZES" --saida-dir "$SAIDA" \
      > "$LOGS/pagina_v2_previa_$CARIMBO.txt" 2>&1; rc=$?
    cat "$LOGS/pagina_v2_previa_$CARIMBO.txt"
    [ $rc -eq 0 ] && grep -q "^PREVIA OK" "$LOGS/pagina_v2_previa_$CARIMBO.txt" || pare "a previa parou; nada foi gravado"
    confirma "Gravar a pagina do kit de 500 (FNET) com as diretrizes v2?" || { echo "Nada foi gravado."; exit 0; }
    "$PY" -u "$GER" "$KIT" --manifesto "$MAN" --modelo "$MOD" --diretrizes "$DIRETRIZES" --saida-dir "$SAIDA" --write \
      > "$LOGS/pagina_v2_gravar_$CARIMBO.txt" 2>&1 || pare "a gravacao falhou" "$LOGS/pagina_v2_gravar_$CARIMBO.txt"
    grep -h "^PAGINA_GRAVADA" "$LOGS/pagina_v2_gravar_$CARIMBO.txt"
    mkdir -p "$DEST" && cp "$SAIDA/$PAG_NOME" "$SAIDA/cd06_pagina_manifesto.json" "$DEST/" \
      && cp "$LOGS/pagina_v2_previa_$CARIMBO.txt" "$LOGS/pagina_v2_gravar_$CARIMBO.txt" "$DEST/" \
      && ( cd "$DEST" && sha256sum -- $(ls | grep -v '^SHA256SUMS_wsl.txt$') > SHA256SUMS_wsl.txt ) \
      || pare "a copia para o espelho falhou"
    cmp -s "$SAIDA/$PAG_NOME" "$DEST/$PAG_NOME" || pare "a copia da pagina no espelho nao confere"
    echo "Pagina copiada para o espelho (FNET, texto publico): $DEST/$PAG_NOME"
    abrir_windows "$DEST/$PAG_NOME"
    echo "Ao terminar, clique em 'Baixar CSV rotulado' (arquivo cd06_padrao_A_v2_rotulado.csv) e me envie."
    echo "Me mande esta tela."
    ;;
  abrir)
    [ -f "$DEST/$PAG_NOME" ] || pare "a pagina ainda nao existe; rode antes 'gerar_A'."
    abrir_windows "$DEST/$PAG_NOME"
    ;;
  *)
    echo "Uso: bash \"$ENT/rodar_cd06_pagina_v2.sh\" instalar | gerar_A | abrir"; exit 1 ;;
esac
