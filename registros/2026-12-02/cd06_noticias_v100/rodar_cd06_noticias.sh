#!/usr/bin/env bash
# CD06 - frases de noticia (A: 250; B: 50) e pagina do segundo anotador (B: 150 do FNET + 50 noticias). Roteiro 1.0.0.
# Proposta claude/proposta_cd06_revisao_pacote_b_v1.md: B1, diretrizes v2, N1a e N3a aprovados em 02/12/2026.
# Uso, na raiz do projeto (~/projetos/Doutorado_Gilberto):
#   bash "<esta pasta>/rodar_cd06_noticias.sh" instalar   confere os sha256, self-test e instala scripts/cd06_noticias.py
#   bash "<esta pasta>/rodar_cd06_noticias.sh" sortear    previa, SIM e gravacao; o espelho recebe so tabelas sem texto
#   bash "<esta pasta>/rodar_cd06_noticias.sh" pagina_B   gera a pagina de B (so no WSL) e abre a pasta no Windows
# D2: os textos das noticias ficam no WSL; a pagina de B vai direto do WSL para o colega.
set -u
MODO="${1:-}"
ENT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${CD06N_PY:-.venv_gilberto/bin/python}"
EXTRA="${CD06N_EXTRA:-}"          # so para o ensaio
LOGS=logs/cd06
CARIMBO="$(date +%Y%m%d_%H%M%S)"
SCR=scripts/cd06_noticias.py
GER=scripts/gerar_html_cd06_v2.py
MOD=scripts/modelo_cd06_v2.html
CD05=scripts/cd05_selecionar_segmentar_fnet.py
SAIDA=data/text_corpus/registry/cd06_v2_noticias
PAG=data/text_corpus/registry/cd06_v2_pagina_concordancia_B
DIRETRIZES="$ENT/DIRETRIZES_ANOTACAO_26A_v2.md"
DEST="$(dirname "$ENT")/cd06_noticias"
PAG_NOME=rotulagem_concordancia_B_v2.html

pare() { echo; echo "PARE: $1"; [ -n "${2:-}" ] && [ -f "$2" ] && { echo "--- ultimas linhas de $2 ---"; tail -n 15 "$2"; }; echo "Me mande esta tela."; exit 1; }
sha() { sha256sum "$1" | cut -d' ' -f1; }
sha_lista() { awk -v n="$1" '$2==n{print $1}' "$ENT/SHA256SUMS" 2>/dev/null; }
confirma() { local r; read -r -p "$1 Digite SIM para continuar: " r; [ "$r" = "SIM" ]; }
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
abrir_pasta() {
  if command -v explorer.exe >/dev/null 2>&1 && command -v wslpath >/dev/null 2>&1; then
    explorer.exe "$(wslpath -w "$1")" >/dev/null 2>&1 || true
    echo "Pasta aberta no Windows: $(wslpath -w "$1")"
  else
    echo "Pasta: $1"
  fi
}
instalado() { [ -f "$1" ] && [ "$(sha "$1")" = "$(sha_lista "$(basename "$1")")" ]; }

[ -d scripts ] && [ -d data ] || pare "rode na raiz do projeto (cd ~/projetos/Doutorado_Gilberto)"
mkdir -p "$LOGS"

case "$MODO" in
  instalar)
    echo "CD06 noticias: instalacao (nada e gravado em data/)"
    ( cd "$ENT" && sha256sum -c --quiet SHA256SUMS ) > "$LOGS/noticias_instalar_sha_$CARIMBO.txt" 2>&1 \
      || pare "os sha256 da pasta do espelho nao conferem" "$LOGS/noticias_instalar_sha_$CARIMBO.txt"
    [ -x "$PY" ] || pare "nao achei $PY"
    "$PY" -c "import sys, pyarrow, pandas; print('python', sys.version.split()[0], '| pyarrow', pyarrow.__version__, '| pandas', pandas.__version__)" \
      || pare "faltam pacotes no .venv_gilberto"
    [ -f "$CD05" ] || pare "nao achei $CD05 (CD05 2.1.0)"
    etapa "self-test (copia do espelho)" "$LOGS/noticias_selftest_espelho_$CARIMBO.txt" "$PY" -u "$ENT/cd06_noticias.py" --self-test --cd05 "$CD05"
    grep -q "CD06-NOTICIAS-TESTE: APROVADO" "$LOGS/noticias_selftest_espelho_$CARIMBO.txt" \
      || pare "o self-test falhou; nada foi instalado" "$LOGS/noticias_selftest_espelho_$CARIMBO.txt"
    for f in cd06_noticias.py gerar_html_cd06_v2.py modelo_cd06_v2.html; do
      if [ -f "scripts/$f" ] && ! instalado "scripts/$f"; then pare "ja existe um scripts/$f diferente; nada foi instalado"; fi
    done
    for f in cd06_noticias.py gerar_html_cd06_v2.py modelo_cd06_v2.html; do
      instalado "scripts/$f" || cp "$ENT/$f" "scripts/$f" || pare "a copia de $f falhou"
      instalado "scripts/$f" || pare "a copia instalada de $f nao confere"
    done
    etapa "self-test (instalado)" "$LOGS/noticias_selftest_$CARIMBO.txt" "$PY" -u "$SCR" --self-test --cd05 "$CD05"
    grep -q "CD06-NOTICIAS-TESTE: APROVADO" "$LOGS/noticias_selftest_$CARIMBO.txt" || pare "o self-test do instalado falhou" "$LOGS/noticias_selftest_$CARIMBO.txt"
    grep -h "TESTE: APROVADO" "$LOGS/noticias_selftest_$CARIMBO.txt"
    echo "INSTALACAO OK. Proximo passo: bash \"$ENT/rodar_cd06_noticias.sh\" sortear"
    ;;
  sortear)
    instalado "$SCR" || pare "o $SCR instalado nao e o desta pasta; rode antes 'instalar'."
    if [ -d "$SAIDA" ]; then echo "O sorteio ja foi gravado ($SAIDA):"; cat "$SAIDA/cd06_noticias_resumo.txt"; exit 0; fi
    etapa "previa do sorteio (le os textos da v5 e segmenta)" "$LOGS/noticias_previa_$CARIMBO.txt" "$PY" -u "$SCR" sortear $EXTRA
    grep -v "^Para gravar" "$LOGS/noticias_previa_$CARIMBO.txt"
    grep -q "^PREVIA OK" "$LOGS/noticias_previa_$CARIMBO.txt" || pare "a previa parou; nada foi gravado"
    confirma "Gravar o sorteio?" || { echo "Nada foi gravado."; exit 0; }
    etapa "gravacao do sorteio" "$LOGS/noticias_gravar_$CARIMBO.txt" "$PY" -u "$SCR" sortear --write $EXTRA \
      || pare "a gravacao falhou" "$LOGS/noticias_gravar_$CARIMBO.txt"
    grep -q "^PUBLICADO" "$LOGS/noticias_gravar_$CARIMBO.txt" || pare "a gravacao nao terminou" "$LOGS/noticias_gravar_$CARIMBO.txt"
    mkdir -p "$DEST" && cp "$SAIDA/cd06_noticias_estratos.csv" "$SAIDA/cd06_noticias_resumo.txt" "$SAIDA/cd06_noticias_manifesto.json" "$DEST/" \
      && cp "$LOGS/noticias_previa_$CARIMBO.txt" "$DEST/" \
      && ( cd "$DEST" && sha256sum -- $(ls | grep -v '^SHA256SUMS_wsl.txt$') > SHA256SUMS_wsl.txt ) || pare "a copia para o espelho falhou"
    echo "Sorteio gravado em $SAIDA. Tabelas sem texto copiadas para o espelho: $DEST"
    echo "Proximo passo: bash \"$ENT/rodar_cd06_noticias.sh\" pagina_B"
    echo "Me mande esta tela."
    ;;
  pagina_B)
    instalado "$GER" && instalado "$MOD" || pare "o gerador ou o modelo da pagina v2 nao sao os desta pasta; rode antes 'instalar'."
    [ "$(sha "$DIRETRIZES")" = "$(sha_lista DIRETRIZES_ANOTACAO_26A_v2.md)" ] || pare "as diretrizes v2 da pasta nao conferem com o SHA256SUMS"
    [ -d "$SAIDA" ] || pare "o sorteio ainda nao foi gravado; rode antes 'sortear'."
    if [ -d "$PAG" ]; then echo "A pagina de B ja foi gravada ($PAG)."; abrir_pasta "$PAG"; exit 0; fi
    "$PY" -u "$GER" "$SAIDA/kit_concordancia_B.csv" --manifesto "$SAIDA/cd06_noticias_manifesto.json" --modelo "$MOD" \
      --diretrizes "$DIRETRIZES" --saida-dir "$PAG" > "$LOGS/pagina_B_previa_$CARIMBO.txt" 2>&1; rc=$?
    cat "$LOGS/pagina_B_previa_$CARIMBO.txt"
    [ $rc -eq 0 ] && grep -q "^PREVIA OK" "$LOGS/pagina_B_previa_$CARIMBO.txt" || pare "a previa da pagina parou; nada foi gravado"
    confirma "Gravar a pagina de B?" || { echo "Nada foi gravado."; exit 0; }
    "$PY" -u "$GER" "$SAIDA/kit_concordancia_B.csv" --manifesto "$SAIDA/cd06_noticias_manifesto.json" --modelo "$MOD" \
      --diretrizes "$DIRETRIZES" --saida-dir "$PAG" --write > "$LOGS/pagina_B_gravar_$CARIMBO.txt" 2>&1 \
      || pare "a gravacao da pagina falhou" "$LOGS/pagina_B_gravar_$CARIMBO.txt"
    grep -h "^PAGINA_GRAVADA" "$LOGS/pagina_B_gravar_$CARIMBO.txt"
    mkdir -p "$DEST" && cp "$PAG/cd06_pagina_manifesto.json" "$DEST/cd06_pagina_B_manifesto.json" \
      && ( cd "$DEST" && sha256sum -- $(ls | grep -v '^SHA256SUMS_wsl.txt$') > SHA256SUMS_wsl.txt ) || pare "a copia do manifesto falhou"
    echo "A pagina tem texto de noticia: fica so no WSL e vai direto para o colega (nao vai para o espelho)."
    abrir_pasta "$PAG"
    echo "Envie ao colega o arquivo $PAG_NOME. Ele abre no navegador, rotula e clica em 'Baixar CSV rotulado'"
    echo "(arquivo cd06_concordancia_B_v2_rotulado.csv), que ele devolve para voce."
    echo "Me mande esta tela."
    ;;
  *)
    sed -n 2,9p "$0"; exit 2 ;;
esac
