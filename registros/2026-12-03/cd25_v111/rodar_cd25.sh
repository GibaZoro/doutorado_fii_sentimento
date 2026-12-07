#!/usr/bin/env bash
# CD25 (Parte B do script 25): vinculo de documentos e frases aos 346 FIIs e V-N2
# (proposta_cd25_vinculo_fii_v1.md, Parte B; "ok Z0a a Z8a" do usuario em 03/12/2026, 10h29).
# Uso (no WSL), na ordem, DEPOIS da cd05_v3 publicada:
#   bash "<esta pasta>/rodar_cd25.sh" instalar        confere os sha256, self-test e instala o script e o modelo da pagina
#   bash "<esta pasta>/rodar_cd25.sh" vincular        previa (com a reproducao do sorteio do CD06), confirmacao (SIM) e gravacao
#   bash "<esta pasta>/rodar_cd25.sh" sortear         previa, confirmacao (SIM), amostra da V-N2 e pagina
#   bash "<esta pasta>/rodar_cd25.sh" abrir           abre a pagina de novo (as respostas ficam no navegador)
#   bash "<esta pasta>/rodar_cd25.sh" avaliar [csv]   previa, confirmacao (SIM) e resultado gravado
#   bash "<esta pasta>/rodar_cd25.sh" cobertura       previa, confirmacao (SIM) e gravacao da V-N8, V-N4 e V-N1 (1.1.0)
# Sem 'csv', o avaliar usa o cd25_vn2_rotulada*.csv mais recente da pasta Downloads do Windows.
# Revisao 1.1.0 (03/12/2026): acrescenta o modo 'cobertura'; o instalar guarda a 1.0.0 em archive/. Os outros modos
# nao mudam, e a pagina e o sorteio da V-N2 feitos com a 1.0.0 continuam valendo.
# Revisao 1.1.1 (03/12/2026, "ok NM1a"): nome so entra com letra e 4 caracteres ou mais. O vincular grava em cd25_v2 e a
# cobertura em cd25_cobertura_v2; cada um confere que tudo fora do nivel 2 (nome) sai igual a cd25_v1 e a
# cd25_cobertura_v1 e, se nao sair, nada e publicado. O instalar guarda a 1.1.0 em archive/. A V-N2 ja gravada vale.
# O espelho recebe so tabelas sem texto (ids, URLs, FIIs e contagens). A pagina e a chave da V-N2 ficam no WSL; a chave
# so vai ao espelho depois do 'avaliar'.
set -u

MODO="${1:-}"
ENT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJ="${CD25_PROJ:-$HOME/projetos/Doutorado_Gilberto}"   # CD25_*: so para o ensaio do roteiro
cd "$PROJ" 2>/dev/null || { echo "PARE: pasta do projeto nao encontrada: $PROJ"; exit 1; }
if [ -n "${CD25_PY:-}" ]; then PY="$CD25_PY"; else
  [ -f .venv_gilberto/bin/activate ] || { echo "PARE: .venv_gilberto nao encontrado"; exit 1; }
  set +u; source .venv_gilberto/bin/activate; set -u; PY=python
fi
SCRIPT=scripts/cd25_vincular_fii.py
MODELO=scripts/modelo_cd25_vn2.html
SHA_SCRIPT=$(awk '$2=="cd25_vincular_fii.py"{print $1}' "$ENT/SHA256SUMS" 2>/dev/null)
SHA_MODELO=$(awk '$2=="modelo_cd25_vn2.html"{print $1}' "$ENT/SHA256SUMS" 2>/dev/null)
SHA_R100=875963298d1c5c63956249590ebd82690d50f051a82e07f7e4973fe1170c0f96   # cd25_vincular_fii.py 1.0.0
SHA_R110=423e2cdd94a2ac955e4872272d5e99bdfe58f87ddc905001b6fbc6d2ff14db07   # cd25_vincular_fii.py 1.1.0
R=data/text_corpus/registry
SAIDA=$R/cd25_v2
SAIDA_V1=$R/cd25_v1
AMOSTRA=$R/cd25_vn2_amostra
AVAL=$R/cd25_vn2
COB=$R/cd25_cobertura_v2
COB_V1=$R/cd25_cobertura_v1
DEST_COB="$(dirname "$ENT")/cd25_cobertura_v2"
DEST_SAIDA="$(dirname "$ENT")/cd25_v2"
DEST_AMOSTRA="$(dirname "$ENT")/cd25_vn2_amostra"
DEST_AVAL="$(dirname "$ENT")/cd25_vn2"
DOWNLOADS="${CD25_DOWNLOADS:-${ENT%%/Documents/*}/Downloads}"
LOGS=logs/cd25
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
  if [ -n "${CD25_SIM:-}" ]; then r="$CD25_SIM"; else read -r -p "$1 Digite SIM para continuar: " r; fi
  [ "$r" = "SIM" ]
}
etapa() {   # indicador girando com o tempo (quando a porcentagem nao e conhecida)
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
  [ -n "$SHA_SCRIPT" ] && [ "$(sha "$SCRIPT")" = "$SHA_SCRIPT" ] && [ "$(sha "$MODELO")" = "$SHA_MODELO" ] \
    || pare "o $SCRIPT (ou o $MODELO) instalado nao e o desta pasta; rode antes 'instalar'."
}
espelho() {  # espelho <origem> <destino> <arquivos...>: so tabelas sem texto, com SHA256SUMS_wsl.txt
  local o="$1" d="$2"; shift 2
  mkdir -p "$d"
  for f in "$@"; do cp "$o/$f" "$d/" || pare "nao consegui copiar $o/$f para o espelho"; done
  ( cd "$d" && sha256sum -- $(ls | grep -v '^SHA256SUMS_wsl.txt$') ) > "$LOGS/sums.tmp" && mv "$LOGS/sums.tmp" "$d/SHA256SUMS_wsl.txt"
}
abrir_pagina() {
  local pag="$AMOSTRA/pagina_vn2.html"
  [ -f "$pag" ] || pare "a pagina ainda nao existe; rode antes 'sortear'."
  local win; win=$(wslpath -w "$PROJ/$pag" 2>/dev/null || echo "$PROJ/$pag")
  if [ -z "${CD25_SEM_ABRIR:-}" ] && command -v explorer.exe >/dev/null 2>&1; then explorer.exe "$win" >/dev/null 2>&1 || true; fi
  echo "Pagina: $win"
  echo "Se ela nao abriu sozinha, cole esse endereco na barra do navegador (Edge ou Chrome)."
  echo "No fim, use 'Baixar CSV' (com todos os itens completos) e rode: bash \"$ENT/rodar_cd25.sh\" avaliar"
}
rodar() {  # rodar <log> <argumentos do script...>: na tela (barra unica e indicador girando) e no log
  local log="$1"; shift
  "$PY" -u "$SCRIPT" "$@" --root . --log "$log" < /dev/null
}

case "$MODO" in
  instalar)
    echo "CD25: instalacao do cd25_vincular_fii.py e do modelo da pagina da V-N2 (nada e gravado em data/)"
    ( cd "$ENT" && sha256sum -c --quiet SHA256SUMS ) > "$LOGS/instalar_sha_$CARIMBO.txt" 2>&1 \
      || pare "os sha256 da pasta do espelho nao conferem" "$LOGS/instalar_sha_$CARIMBO.txt"
    [ -f scripts/cd06_noticias.py ] || pare "o scripts/cd06_noticias.py (CD06, frases de noticia) nao foi encontrado"
    [ -f scripts/cd05_selecionar_segmentar_fnet.py ] || pare "o CD05 2.1.0 (scripts/cd05_selecionar_segmentar_fnet.py) nao foi encontrado"
    "$PY" -c "import sys, numpy, pandas, pyarrow; print('python', sys.version.split()[0], '| numpy', numpy.__version__, '| pandas', pandas.__version__, '| pyarrow', pyarrow.__version__)" \
      || pare "faltam pacotes no .venv_gilberto"
    etapa "self-test (copia do espelho; ~15 s)" "$LOGS/selftest_espelho_$CARIMBO.txt" "$PY" -u "$ENT/cd25_vincular_fii.py" --self-test --root .
    grep -q "CD25-TESTE: APROVADO" "$LOGS/selftest_espelho_$CARIMBO.txt" \
      || pare "o self-test falhou; nada foi instalado" "$LOGS/selftest_espelho_$CARIMBO.txt"
    if [ -f "$SCRIPT" ] && [ "$(sha "$SCRIPT")" != "$SHA_SCRIPT" ] && [ "$(sha "$SCRIPT")" != "$SHA_R110" ] \
       && [ "$(sha "$SCRIPT")" != "$SHA_R100" ]; then
      pare "ja existe um $SCRIPT diferente (nem a 1.0.0, nem a 1.1.0, nem esta); nada foi instalado"
    fi
    if [ -f "$MODELO" ] && [ "$(sha "$MODELO")" != "$SHA_MODELO" ]; then pare "ja existe um $MODELO diferente; nada foi instalado"; fi
    for par in "$SHA_R110:R110:1.1.0" "$SHA_R100:R100:1.0.0"; do
      S_ANT="${par%%:*}"; RESTO="${par#*:}"; ROT_ANT="${RESTO%%:*}"; VER_ANT="${RESTO#*:}"
      if [ -f "$SCRIPT" ] && [ "$(sha "$SCRIPT")" = "$S_ANT" ]; then
        ARQ="archive/CD25_${ROT_ANT}_$(date +%Y%m%d)"
        mkdir -p "$ARQ" && cp "$SCRIPT" "$ARQ/" && [ "$(sha "$ARQ/cd25_vincular_fii.py")" = "$S_ANT" ] \
          || pare "nao consegui guardar a $VER_ANT em $ARQ; nada foi instalado"
        echo "$VER_ANT guardada em $ARQ"
      fi
    done
    mkdir -p scripts
    cp "$ENT/cd25_vincular_fii.py" "$SCRIPT" && [ "$(sha "$SCRIPT")" = "$SHA_SCRIPT" ] || pare "a copia do script nao confere"
    cp "$ENT/modelo_cd25_vn2.html" "$MODELO" && [ "$(sha "$MODELO")" = "$SHA_MODELO" ] || pare "a copia do modelo nao confere"
    etapa "self-test (instalado)" "$LOGS/selftest_$CARIMBO.txt" "$PY" -u "$SCRIPT" --self-test --root .
    grep -q "CD25-TESTE: APROVADO" "$LOGS/selftest_$CARIMBO.txt" || pare "o self-test do instalado falhou" "$LOGS/selftest_$CARIMBO.txt"
    grep -h "TESTE: APROVADO" "$LOGS/selftest_$CARIMBO.txt"
    copiar_logs
    if [ -d "$SAIDA" ]; then echo "INSTALACAO OK. Proximo passo: bash \"$ENT/rodar_cd25.sh\" cobertura"
    elif [ -d "$SAIDA_V1" ]; then echo "INSTALACAO OK. Proximo passo: bash \"$ENT/rodar_cd25.sh\" vincular (grava a cd25_v2)"
    else echo "INSTALACAO OK. Depois da cd05_v3 publicada: bash \"$ENT/rodar_cd25.sh\" vincular"; fi
    ;;
  vincular)
    exige_instalado
    [ -d "$SAIDA" ] && { echo "O vinculo ja foi gravado ($SAIDA):"; cat "$SAIDA/cd25_resumo.txt"; exit 0; }
    [ -f $R/cd05_v3/cd05_manifesto.json ] || pare "a cd05_v3 ainda nao foi publicada; rode antes o 'segmentar' do CD05 v3."
    [ -f "$SAIDA_V1/cd25_manifesto.json" ] || pare "a $SAIDA_V1 nao existe; a 1.1.1 confere a igualdade com ela antes de gravar"
    echo "--- PREVIA (nada e gravado): vinculo do FNET e das noticias, reproducao do sorteio do CD06 e igualdade com a cd25_v1 ---"
    rodar "$LOGS/vincular_previa_$CARIMBO.txt" vincular
    rc=$?
    [ $rc -eq 0 ] || pare "a previa parou (codigo $rc); nada foi gravado" "$LOGS/vincular_previa_$CARIMBO.txt"
    confirma "Gravar o vinculo (cd25_v2)?" || { echo "Nada foi gravado."; exit 0; }
    echo "--- GRAVACAO ---"
    rodar "$LOGS/vincular_$CARIMBO.txt" vincular --write || pare "a gravacao parou; nada foi publicado" "$LOGS/vincular_$CARIMBO.txt"
    espelho "$SAIDA" "$DEST_SAIDA" cd25_manifesto.json cd25_resumo.txt cd25_por_fii.csv cd25_reproducao_cd06.json \
      cd25_documento_fii.parquet cd25_igualdade_v1.txt
    cp "$LOGS/vincular_previa_$CARIMBO.txt" "$LOGS/vincular_$CARIMBO.txt" "$DEST_SAIDA/"
    copiar_logs
    echo "Tabelas sem texto copiadas para o espelho: $DEST_SAIDA"
    if [ -d "$AVAL" ]; then echo "Proximo passo: bash \"$ENT/rodar_cd25.sh\" cobertura"
    else echo "Proximo passo: bash \"$ENT/rodar_cd25.sh\" sortear"; fi
    echo "Me mande esta tela."
    ;;
  sortear)
    exige_instalado
    [ -d "$AMOSTRA" ] && { echo "A amostra da V-N2 ja foi sorteada ($AMOSTRA)."; abrir_pagina; exit 0; }
    [ -d "$SAIDA" ] || pare "o vinculo ainda nao foi gravado; rode antes 'vincular'."
    rodar "$LOGS/sortear_previa_$CARIMBO.txt" sortear-vn2 || pare "a previa do sorteio falhou" "$LOGS/sortear_previa_$CARIMBO.txt"
    confirma "Gravar a amostra e a pagina da V-N2?" || { echo "Nada foi gravado."; exit 0; }
    rodar "$LOGS/sortear_$CARIMBO.txt" sortear-vn2 --write || pare "o sorteio falhou" "$LOGS/sortear_$CARIMBO.txt"
    espelho "$AMOSTRA" "$DEST_AMOSTRA" cd25_vn2_amostra_manifesto.json cd25_vn2_instrucoes.txt cd25_vn2_amostra.csv
    cp "$LOGS/sortear_$CARIMBO.txt" "$DEST_AMOSTRA/"
    copiar_logs
    echo "Amostra (so URL e fundo de cada item) copiada para o espelho: $DEST_AMOSTRA (pagina e chave ficam no WSL)"
    abrir_pagina
    ;;
  abrir)
    abrir_pagina
    ;;
  avaliar)
    exige_instalado
    [ -d "$AVAL" ] && { echo "A V-N2 ja foi gravada ($AVAL):"; cat "$AVAL/cd25_vn2_avaliacao_resumo.txt"; exit 0; }
    ROT="${2:-}"
    if [ -z "$ROT" ]; then ROT=$(ls -t "$DOWNLOADS"/cd25_vn2_rotulada*.csv 2>/dev/null | head -n 1); fi
    [ -n "$ROT" ] && [ -f "$ROT" ] || pare "CSV rotulado nao encontrado em $DOWNLOADS (cd25_vn2_rotulada*.csv)"
    echo "Respostas: $ROT"
    mkdir -p "$LOGS/rotulos"; cp "$ROT" "$LOGS/rotulos/cd25_vn2_rotulada_$CARIMBO.csv"
    ROT="$LOGS/rotulos/cd25_vn2_rotulada_$CARIMBO.csv"
    rodar "$LOGS/avaliar_previa_$CARIMBO.txt" avaliar-vn2 --rotulos "$ROT" \
      || pare "as respostas nao puderam ser avaliadas (veja acima); complete a pagina e baixe o CSV de novo"
    confirma "Gravar o resultado da V-N2?" || { echo "Nada foi gravado."; exit 0; }
    rodar "$LOGS/avaliar_$CARIMBO.txt" avaliar-vn2 --rotulos "$ROT" --write || pare "a gravacao falhou" "$LOGS/avaliar_$CARIMBO.txt"
    espelho "$AVAL" "$DEST_AVAL" cd25_vn2_avaliacao.json cd25_vn2_avaliacao_resumo.txt cd25_vn2_manifesto.json
    cp "$AMOSTRA/cd25_vn2_chave.csv" "$DEST_AVAL/" || pare "nao consegui copiar a chave para o espelho"
    ( cd "$DEST_AVAL" && sha256sum -- $(ls | grep -v '^SHA256SUMS_wsl.txt$') ) > "$LOGS/sums.tmp" && mv "$LOGS/sums.tmp" "$DEST_AVAL/SHA256SUMS_wsl.txt"
    cp "$LOGS/avaliar_$CARIMBO.txt" "$DEST_AVAL/"
    copiar_logs
    echo "Resultado e chave (sem texto e sem as observacoes) copiados para o espelho: $DEST_AVAL"
    echo "Me mande esta tela."
    ;;
  cobertura)
    exige_instalado
    [ -d "$COB" ] && { echo "A cobertura ja foi gravada ($COB):"; cat "$COB/cd25_cobertura_resumo.txt"; exit 0; }
    [ -d "$SAIDA" ] || pare "o vinculo ainda nao foi gravado; rode antes 'vincular'."
    [ -f $R/cd07b_datas_v1/cd07b_datas_manifesto.json ] || pare "as datas (cd07b_datas_v1) ainda nao foram gravadas"
    [ -f "$COB_V1/cd25_cobertura_manifesto.json" ] || pare "a $COB_V1 nao existe; a 1.1.1 confere a igualdade com ela antes de gravar"
    echo "--- PREVIA (nada e gravado): V-N8, V-N4, V-N1 e igualdade com a cd25_cobertura_v1; ~2 a 5 min ---"
    rodar "$LOGS/cobertura_previa_$CARIMBO.txt" cobertura
    rc=$?
    [ $rc -eq 0 ] || pare "a previa parou (codigo $rc); nada foi gravado" "$LOGS/cobertura_previa_$CARIMBO.txt"
    confirma "Gravar a cobertura (cd25_cobertura_v2)?" || { echo "Nada foi gravado."; exit 0; }
    echo "--- GRAVACAO ---"
    rodar "$LOGS/cobertura_$CARIMBO.txt" cobertura --write || pare "a gravacao parou; nada foi publicado" "$LOGS/cobertura_$CARIMBO.txt"
    espelho "$COB" "$DEST_COB" cd25_cobertura_manifesto.json cd25_cobertura_resumo.txt cd25_cobertura_por_fii.csv \
      cd25_vn4_contencao.parquet cd25_vn4_por_fonte.csv cd25_cobertura_grupos.csv cd25_comparacao_indice.csv
    cp "$LOGS/cobertura_previa_$CARIMBO.txt" "$LOGS/cobertura_$CARIMBO.txt" "$DEST_COB/"
    copiar_logs
    echo "Tabelas sem texto copiadas para o espelho: $DEST_COB"
    echo "Me mande esta tela."
    ;;
  *)
    sed -n 2,15p "$0"; exit 2
    ;;
esac
