#!/usr/bin/env bash
# CD07b, V-N6 (F4a, "ok" em 29/11/2026, 8h56): sorteio das 60 noticias, pagina de conferencia e avaliacao.
# Script cd07b_vn6.py, revisao 1.0.0 (30/11/2026). Uso (no WSL), na ordem:
#   bash "<esta pasta>/rodar_cd07b_vn6.sh" instalar        confere os sha256, self-test e instala scripts/cd07b_vn6.py
#   bash "<esta pasta>/rodar_cd07b_vn6.sh" sortear         previa, confirmacao (SIM), sorteio gravado e pagina aberta
#   bash "<esta pasta>/rodar_cd07b_vn6.sh" abrir           abre a pagina de novo (as respostas ficam no navegador)
#   bash "<esta pasta>/rodar_cd07b_vn6.sh" avaliar [csv]   previa, confirmacao (SIM) e V-N6 gravada
# Sem 'csv', o avaliar usa o cd07b_vn6_rotulos*.csv mais recente da pasta Downloads do Windows.
# D2: a pagina (com o texto das noticias) e as observacoes ficam so no WSL; o espelho recebe so tabelas sem texto.
set -u

MODO="${1:-}"
ENT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJ="${CD07B_PROJ:-$HOME/projetos/Doutorado_Gilberto}"   # CD07B_PROJ, CD07B_PY, CD07B_DOWNLOADS e CD07B_SIM: so para o teste
DOWNLOADS="${CD07B_DOWNLOADS:-/mnt/c/Users/Gilberto Junior/Downloads}"
SHA_COLETOR=b11ae1a58a62dfe9141eb45a18db6bd57fb29fa8830a976c461b25e7488a3522
cd "$PROJ" 2>/dev/null || { echo "PARE: pasta do projeto nao encontrada: $PROJ"; exit 1; }
if [ -n "${CD07B_PY:-}" ]; then PY="$CD07B_PY"; else
  [ -f .venv_gilberto/bin/activate ] || { echo "PARE: .venv_gilberto nao encontrado"; exit 1; }
  set +u; source .venv_gilberto/bin/activate; set -u; PY=python
fi
SCRIPT=scripts/cd07b_vn6.py
SHA_NOVO=$(awk '$2=="cd07b_vn6.py"{print $1}' "$ENT/SHA256SUMS" 2>/dev/null)
LOGS=logs/cd07b_vn6
AMOSTRA=data/text_corpus/staging/cd07b_vn6_v1_amostra
AVAL=data/text_corpus/staging/cd07b_vn6_v1
DEST_AMOSTRA="$(dirname "$ENT")/cd07b_vn6_v1_amostra"
DEST_AVAL="$(dirname "$ENT")/cd07b_vn6_v1"
CARIMBO=$(date +%Y%m%d_%H%M%S)
mkdir -p "$LOGS"

sha() { sha256sum "$1" 2>/dev/null | awk '{print $1}'; }

# uma linha so, atualizada no lugar: indicador girando e tempo passado (a porcentagem nao e conhecida)
etapa() {  # etapa <titulo> <log> <comando...>
  local titulo="$1" log="$2"; shift 2
  "$@" > "$log" 2>&1 &
  local pid=$! t0 i=0 giro='|/-\'
  t0=$(date +%s)
  while kill -0 "$pid" 2>/dev/null; do
    printf '\r[%s] %s  %ds' "${giro:i++%4:1}" "$titulo" "$(( $(date +%s) - t0 ))"
    sleep 0.2
  done
  wait "$pid"; local rc=$?
  printf '\r[%s] %s  %ds\033[K\n' "$( [ $rc -eq 0 ] && echo ok || echo ERRO )" "$titulo" "$(( $(date +%s) - t0 ))"
  return $rc
}

pare() {  # pare <mensagem> [log]
  echo; echo "PARE: $1"
  [ -n "${2:-}" ] && [ -f "$2" ] && { echo "--- ultimas linhas de $2 ---"; tail -n 15 "$2"; }
  echo "Me mande esta tela."; exit 1
}

confirma() {  # confirma <pergunta>
  local r
  if [ -n "${CD07B_SIM:-}" ]; then r="$CD07B_SIM"; else read -r -p "$1 Digite SIM para continuar: " r; fi
  [ "$r" = "SIM" ]
}

exige_instalado() {
  [ -n "$SHA_NOVO" ] && [ "$(sha "$SCRIPT")" = "$SHA_NOVO" ] || pare "o cd07b_vn6.py instalado nao e o desta pasta; rode antes 'instalar'."
}

abrir_pagina() {
  local pag="$AMOSTRA/cd07b_vn6_pagina.html"
  [ -f "$pag" ] || pare "a pagina ainda nao existe; rode antes 'sortear'."
  local win; win=$(wslpath -w "$PROJ/$pag" 2>/dev/null || echo "$PROJ/$pag")
  if command -v explorer.exe >/dev/null 2>&1; then explorer.exe "$win" >/dev/null 2>&1 || true; fi
  echo "Pagina: $win"
  echo "Se ela nao abriu sozinha, cole esse endereco na barra do navegador (Edge ou Chrome)."
}

case "$MODO" in
  instalar)
    echo "CD07b V-N6: instalacao do cd07b_vn6.py 1.0.0 (nada e gravado em data/)"
    ( cd "$ENT" && sha256sum -c --quiet SHA256SUMS ) > "$LOGS/instalar_sha_$CARIMBO.txt" 2>&1 \
      || pare "os sha256 da pasta do espelho nao conferem" "$LOGS/instalar_sha_$CARIMBO.txt"
    [ "$(sha scripts/cd07b_coletar_portais.py)" = "$SHA_COLETOR" ] || pare "o coletor instalado nao e o 1.2.0 (b11ae1a5...)"
    etapa "self-test (copia do espelho)" "$LOGS/selftest_espelho_$CARIMBO.txt" "$PY" -u "$ENT/cd07b_vn6.py" --root . --self-test
    grep -q "CD07b-VN6-TESTE: APROVADO" "$LOGS/selftest_espelho_$CARIMBO.txt" || pare "o self-test falhou; nada foi instalado" "$LOGS/selftest_espelho_$CARIMBO.txt"
    if [ -f "$SCRIPT" ] && [ "$(sha "$SCRIPT")" != "$SHA_NOVO" ]; then pare "ja existe um $SCRIPT diferente; nada foi instalado"; fi
    cp "$ENT/cd07b_vn6.py" "$SCRIPT" && [ "$(sha "$SCRIPT")" = "$SHA_NOVO" ] || pare "a copia nao confere com o sha256"
    etapa "self-test (instalado)" "$LOGS/selftest_$CARIMBO.txt" "$PY" -u "$SCRIPT" --root . --self-test
    grep -q "CD07b-VN6-TESTE: APROVADO" "$LOGS/selftest_$CARIMBO.txt" || pare "o self-test da copia instalada falhou" "$LOGS/selftest_$CARIMBO.txt"
    grep -h "CD07b-VN6-TESTE" "$LOGS/selftest_$CARIMBO.txt"
    echo "INSTALACAO OK. Proximo passo: bash \"$ENT/rodar_cd07b_vn6.sh\" sortear"
    ;;
  sortear)
    exige_instalado
    [ -d "$AMOSTRA" ] && { echo "A amostra ja foi sorteada ($AMOSTRA)."; abrir_pagina; exit 0; }
    etapa "previa do sorteio" "$LOGS/sortear_previa_$CARIMBO.txt" "$PY" -u "$SCRIPT" sortear \
      || pare "a previa do sorteio falhou" "$LOGS/sortear_previa_$CARIMBO.txt"
    grep -v "^Para gravar" "$LOGS/sortear_previa_$CARIMBO.txt"
    echo
    confirma "Gravar a amostra e gerar a pagina?" || { echo "Nada foi gravado."; exit 0; }
    etapa "sorteio e pagina" "$LOGS/sortear_$CARIMBO.txt" "$PY" -u "$SCRIPT" sortear --write \
      || pare "o sorteio falhou" "$LOGS/sortear_$CARIMBO.txt"
    tail -n 4 "$LOGS/sortear_$CARIMBO.txt"
    mkdir -p "$DEST_AMOSTRA"
    for f in cd07b_vn6_amostra.csv cd07b_vn6_alocacao.csv cd07b_vn6_amostra_manifesto.json; do cp "$AMOSTRA/$f" "$DEST_AMOSTRA/"; done
    cp "$LOGS/sortear_$CARIMBO.txt" "$DEST_AMOSTRA/"
    ( cd "$AMOSTRA" && sha256sum * ) > "$DEST_AMOSTRA/SHA256SUMS_wsl.txt"
    echo "Tabelas sem texto copiadas para o espelho: $DEST_AMOSTRA"
    abrir_pagina
    echo "Quando terminar, clique em 'Baixar respostas (CSV)' e rode: bash \"$ENT/rodar_cd07b_vn6.sh\" avaliar"
    ;;
  abrir)
    abrir_pagina
    ;;
  avaliar)
    exige_instalado
    ROT="${2:-}"
    if [ -z "$ROT" ]; then ROT=$(ls -t "$DOWNLOADS"/cd07b_vn6_rotulos*.csv 2>/dev/null | head -n 1); fi
    [ -n "$ROT" ] && [ -f "$ROT" ] || pare "CSV de respostas nao encontrado em $DOWNLOADS (cd07b_vn6_rotulos*.csv)"
    echo "Respostas: $ROT"
    mkdir -p "$LOGS/rotulos"; cp "$ROT" "$LOGS/rotulos/cd07b_vn6_rotulos_$CARIMBO.csv"; ROT="$LOGS/rotulos/cd07b_vn6_rotulos_$CARIMBO.csv"
    "$PY" -u "$SCRIPT" avaliar --rotulos "$ROT" > "$LOGS/avaliar_previa_$CARIMBO.txt" 2>&1; rc=$?
    grep -v "^Para gravar" "$LOGS/avaliar_previa_$CARIMBO.txt"
    [ $rc -eq 0 ] || pare "as respostas nao puderam ser avaliadas (veja acima); complete a pagina e baixe o CSV de novo"
    confirma "Gravar a V-N6?" || { echo "Nada foi gravado."; exit 0; }
    "$PY" -u "$SCRIPT" avaliar --rotulos "$ROT" --write > "$LOGS/avaliar_$CARIMBO.txt" 2>&1 || pare "a gravacao falhou" "$LOGS/avaliar_$CARIMBO.txt"
    tail -n 1 "$LOGS/avaliar_$CARIMBO.txt"
    mkdir -p "$DEST_AVAL"
    for f in cd07b_vn6.csv cd07b_vn6_por_fonte.csv cd07b_vn6_resultado.csv cd07b_vn6_resumo.txt cd07b_vn6_manifesto.json; do cp "$AVAL/$f" "$DEST_AVAL/"; done
    ( cd "$AVAL" && sha256sum * ) > "$DEST_AVAL/SHA256SUMS_wsl.txt"
    echo "Tabelas sem texto copiadas para o espelho: $DEST_AVAL (as observacoes ficam so no WSL)"
    echo "Me mande esta tela."
    ;;
  *)
    sed -n 2,9p "$0"; exit 2
    ;;
esac
