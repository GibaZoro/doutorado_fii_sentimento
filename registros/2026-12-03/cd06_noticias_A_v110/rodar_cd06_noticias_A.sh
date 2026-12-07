#!/usr/bin/env bash
# CD06 - pagina das 250 frases de noticia do anotador A (kit_noticias_A.csv da cd06_v2_noticias), diretrizes v2.
# Gerador gerar_html_cd06_v2.py 1.1.0: so acrescenta o kit 'noticias_A'; as paginas dos outros kits saem iguais.
# Uso, na raiz do projeto (~/projetos/Doutorado_Gilberto):
#   bash "<esta pasta>/rodar_cd06_noticias_A.sh" instalar    confere os sha256, self-test, guarda o gerador 1.0.0 em
#                                                             archive/ e instala o 1.1.0 (o modelo v2 nao muda)
#   bash "<esta pasta>/rodar_cd06_noticias_A.sh" pagina_A    previa, SIM e gravacao da pagina (so no WSL) e abre no navegador
#   bash "<esta pasta>/rodar_cd06_noticias_A.sh" abrir       abre a pagina de novo (o progresso fica no navegador)
# D2: a pagina tem texto de noticia e fica so no WSL; o espelho recebe so o manifesto da pagina.
set -u
MODO="${1:-}"
ENT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${CD06NA_PY:-.venv_gilberto/bin/python}"
LOGS=logs/cd06
CARIMBO="$(date +%Y%m%d_%H%M%S)"
GER=scripts/gerar_html_cd06_v2.py
MOD=scripts/modelo_cd06_v2.html
SHA_GER_R100=760e603094af597905e1a431938137e76afa503af3597ccb44b0e4e3c001689c   # gerar_html_cd06_v2.py 1.0.0
SAIDA_SORTEIO=data/text_corpus/registry/cd06_v2_noticias
KIT="$SAIDA_SORTEIO/kit_noticias_A.csv"
MAN="$SAIDA_SORTEIO/cd06_noticias_manifesto.json"
PAG=data/text_corpus/registry/cd06_v2_pagina_noticias_A
PAG_NOME=rotulagem_noticias_A_v2.html
DIRETRIZES="$ENT/DIRETRIZES_ANOTACAO_26A_v2.md"
DEST="$(dirname "$ENT")/cd06_noticias_A"

pare() { echo; echo "PARE: $1"; [ -n "${2:-}" ] && [ -f "$2" ] && { echo "--- ultimas linhas de $2 ---"; tail -n 15 "$2"; }; echo "Me mande esta tela."; exit 1; }
sha() { sha256sum "$1" | cut -d' ' -f1; }
sha_lista() { awk -v n="$1" '$2==n{print $1}' "$ENT/SHA256SUMS" 2>/dev/null; }
confirma() {
  local r
  if [ -n "${CD06NA_SIM:-}" ]; then r="$CD06NA_SIM"; else read -r -p "$1 Digite SIM para continuar: " r; fi
  [ "$r" = "SIM" ]
}
etapa() {  # etapa <titulo> <log> <comando...>: uma linha com indicador girando e o tempo passado
  local titulo="$1" log="$2"; shift 2
  local t0; t0=$(date +%s)
  "$@" > "$log" 2>&1 < /dev/null &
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
instalado() { [ -f "$1" ] && [ "$(sha "$1")" = "$(sha_lista "$(basename "$1")")" ]; }
abrir_pagina() {
  [ -f "$PAG/$PAG_NOME" ] || pare "a pagina ainda nao existe; rode antes 'pagina_A'."
  local win; win=$(wslpath -w "$PWD/$PAG/$PAG_NOME" 2>/dev/null || echo "$PWD/$PAG/$PAG_NOME")
  if [ -z "${CD06NA_SEM_ABRIR:-}" ] && command -v explorer.exe >/dev/null 2>&1; then explorer.exe "$win" >/dev/null 2>&1 || true; fi
  echo "Pagina: $win"
  echo "Se ela nao abriu sozinha, cole esse endereco na barra do navegador (Edge ou Chrome)."
  echo "No fim, clique em 'Baixar CSV rotulado' (arquivo cd06_noticias_A_v2_rotulado.csv, na pasta Downloads)."
}

[ -d scripts ] && [ -d data ] || pare "rode na raiz do projeto (cd ~/projetos/Doutorado_Gilberto)"
mkdir -p "$LOGS"

case "$MODO" in
  instalar)
    echo "CD06 noticias de A: instalacao do gerador da pagina v2 1.1.0 (nada e gravado em data/)"
    ( cd "$ENT" && sha256sum -c --quiet SHA256SUMS ) > "$LOGS/noticias_A_instalar_sha_$CARIMBO.txt" 2>&1 \
      || pare "os sha256 da pasta do espelho nao conferem" "$LOGS/noticias_A_instalar_sha_$CARIMBO.txt"
    [ -x "$PY" ] || pare "nao achei $PY"
    "$PY" -c "import sys; print('python', sys.version.split()[0])" || pare "o python do .venv_gilberto nao rodou"
    etapa "self-test (copia do espelho)" "$LOGS/noticias_A_selftest_espelho_$CARIMBO.txt" "$PY" -u "$ENT/gerar_html_cd06_v2.py" --self-test
    grep -q "CD06-PAGINA-V2-TESTE: APROVADO" "$LOGS/noticias_A_selftest_espelho_$CARIMBO.txt" \
      || pare "o self-test falhou; nada foi instalado" "$LOGS/noticias_A_selftest_espelho_$CARIMBO.txt"
    if [ -f "$GER" ] && ! instalado "$GER" && [ "$(sha "$GER")" != "$SHA_GER_R100" ]; then
      pare "ja existe um $GER diferente (nem o 1.0.0 nem o desta pasta); nada foi instalado"
    fi
    if [ -f "$MOD" ] && ! instalado "$MOD"; then pare "ja existe um $MOD diferente do modelo v2 aprovado; nada foi instalado"; fi
    if [ -f "$GER" ] && [ "$(sha "$GER")" = "$SHA_GER_R100" ]; then
      ARQ="archive/CD06_GERADOR_V2_R100_$(date +%Y%m%d)"
      mkdir -p "$ARQ" && cp "$GER" "$ARQ/" && [ "$(sha "$ARQ/gerar_html_cd06_v2.py")" = "$SHA_GER_R100" ] \
        || pare "nao consegui guardar o gerador 1.0.0 em $ARQ; nada foi instalado"
      echo "gerador 1.0.0 guardado em $ARQ"
    fi
    for f in gerar_html_cd06_v2.py modelo_cd06_v2.html; do
      instalado "scripts/$f" || cp "$ENT/$f" "scripts/$f" || pare "a copia de $f falhou"
      instalado "scripts/$f" || pare "a copia instalada de $f nao confere"
    done
    etapa "self-test (instalado)" "$LOGS/noticias_A_selftest_$CARIMBO.txt" "$PY" -u "$GER" --self-test
    grep -q "CD06-PAGINA-V2-TESTE: APROVADO" "$LOGS/noticias_A_selftest_$CARIMBO.txt" \
      || pare "o self-test do instalado falhou" "$LOGS/noticias_A_selftest_$CARIMBO.txt"
    grep -h "TESTE: APROVADO" "$LOGS/noticias_A_selftest_$CARIMBO.txt"
    echo "INSTALACAO OK. Proximo passo: bash \"$ENT/rodar_cd06_noticias_A.sh\" pagina_A"
    ;;
  pagina_A)
    instalado "$GER" && instalado "$MOD" || pare "o gerador ou o modelo instalados nao sao os desta pasta; rode antes 'instalar'."
    [ "$(sha "$DIRETRIZES")" = "$(sha_lista DIRETRIZES_ANOTACAO_26A_v2.md)" ] || pare "as diretrizes v2 da pasta nao conferem com o SHA256SUMS"
    [ -f "$MAN" ] || pare "o sorteio das frases de noticia ($SAIDA_SORTEIO) nao foi encontrado"
    if [ -d "$PAG" ]; then echo "A pagina das noticias de A ja foi gravada ($PAG)."; abrir_pagina; exit 0; fi
    "$PY" -u "$GER" "$KIT" --manifesto "$MAN" --modelo "$MOD" --diretrizes "$DIRETRIZES" --saida-dir "$PAG" \
      > "$LOGS/pagina_noticias_A_previa_$CARIMBO.txt" 2>&1; rc=$?
    cat "$LOGS/pagina_noticias_A_previa_$CARIMBO.txt"
    [ $rc -eq 0 ] && grep -q "^PREVIA OK" "$LOGS/pagina_noticias_A_previa_$CARIMBO.txt" || pare "a previa da pagina parou; nada foi gravado"
    confirma "Gravar a pagina das 250 frases de noticia (anotador A)?" || { echo "Nada foi gravado."; exit 0; }
    "$PY" -u "$GER" "$KIT" --manifesto "$MAN" --modelo "$MOD" --diretrizes "$DIRETRIZES" --saida-dir "$PAG" --write \
      > "$LOGS/pagina_noticias_A_gravar_$CARIMBO.txt" 2>&1 || pare "a gravacao da pagina falhou" "$LOGS/pagina_noticias_A_gravar_$CARIMBO.txt"
    grep -h "^PAGINA_GRAVADA" "$LOGS/pagina_noticias_A_gravar_$CARIMBO.txt"
    mkdir -p "$DEST" && cp "$PAG/cd06_pagina_manifesto.json" "$DEST/cd06_pagina_noticias_A_manifesto.json" \
      && cp "$LOGS/pagina_noticias_A_previa_$CARIMBO.txt" "$DEST/" \
      && ( cd "$DEST" && sha256sum -- $(ls | grep -v '^SHA256SUMS_wsl.txt$') > SHA256SUMS_wsl.txt ) || pare "a copia do manifesto falhou"
    echo "A pagina tem texto de noticia: fica so no WSL. O espelho recebeu so o manifesto: $DEST"
    abrir_pagina
    echo "Me mande esta tela."
    ;;
  abrir)
    abrir_pagina
    ;;
  *)
    sed -n 2,9p "$0"; exit 2 ;;
esac
