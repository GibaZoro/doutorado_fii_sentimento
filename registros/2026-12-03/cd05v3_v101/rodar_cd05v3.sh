#!/usr/bin/env bash
# CD05 v3 (Parte A do script 25): selecao e segmentacao do FNET na escala dos 346 FIIs (cd04_v4 -> cd05_v3),
# com a marca A4 (letras espacadas) e as auditorias V8' e V9' dos fundos novos
# (proposta_cd25_vinculo_fii_v1.md, Parte A; "ok Z0a a Z8a" do usuario em 03/12/2026, 10h29).
# Revisao 1.0.1 ("ok M1", 03/12/2026, 11h20): so implementacao (memoria); o instalar guarda a 1.0.0 em archive/.
# Uso (no WSL), na ordem:
#   bash "<esta pasta>/rodar_cd05v3.sh" instalar        confere os sha256, self-test e instala o script e o modelo da pagina
#   bash "<esta pasta>/rodar_cd05v3.sh" segmentar       previa (piloto + V-E0 + estimativa), confirmacao (SIM) e gravacao
#   bash "<esta pasta>/rodar_cd05v3.sh" sortear         previa, confirmacao (SIM), amostra V8'/V9' e pagina da auditoria
#   bash "<esta pasta>/rodar_cd05v3.sh" abrir           abre a pagina de novo (as respostas ficam no navegador)
#   bash "<esta pasta>/rodar_cd05v3.sh" avaliar [csv]   previa, confirmacao (SIM) e resultado gravado
# Sem 'csv', o avaliar usa o cd05_v3_auditoria_rotulada*.csv mais recente da pasta Downloads do Windows.
# O espelho recebe so tabelas sem texto (manifesto, resumos, tabela de selecao, V-E0). As frases, a planilha da
# auditoria e a pagina ficam so no WSL; a chave da auditoria so vai ao espelho depois do 'avaliar'.
set -u

MODO="${1:-}"
ENT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJ="${CD05V3_PROJ:-$HOME/projetos/Doutorado_Gilberto}"   # CD05V3_*: so para o ensaio do roteiro
cd "$PROJ" 2>/dev/null || { echo "PARE: pasta do projeto nao encontrada: $PROJ"; exit 1; }
if [ -n "${CD05V3_PY:-}" ]; then PY="$CD05V3_PY"; else
  [ -f .venv_gilberto/bin/activate ] || { echo "PARE: .venv_gilberto nao encontrado"; exit 1; }
  set +u; source .venv_gilberto/bin/activate; set -u; PY=python
fi
PROC="${CD05V3_PROCESSOS:-12}"
SCRIPT=scripts/cd05v3_fnet_346.py
MODELO=scripts/modelo_cd05v3.html
SHA_SCRIPT=$(awk '$2=="cd05v3_fnet_346.py"{print $1}' "$ENT/SHA256SUMS" 2>/dev/null)
SHA_MODELO=$(awk '$2=="modelo_cd05v3.html"{print $1}' "$ENT/SHA256SUMS" 2>/dev/null)
SHA_R100=0201b97aba37ac04e2ac5255897026884c9e7277a0f4891eca9141832539f326   # cd05v3_fnet_346.py 1.0.0 (so previa, nada publicado)
R=data/text_corpus/registry
SAIDA=$R/cd05_v3
AMOSTRA=$R/cd05_v3_auditoria_amostra
AVAL=$R/cd05_v3_auditoria
DEST_SAIDA="$(dirname "$ENT")/cd05_v3"
DEST_AMOSTRA="$(dirname "$ENT")/cd05_v3_auditoria_amostra"
DEST_AVAL="$(dirname "$ENT")/cd05_v3_auditoria"
DOWNLOADS="${CD05V3_DOWNLOADS:-${ENT%%/Documents/*}/Downloads}"
LOGS=logs/cd05_v3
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
  if [ -n "${CD05V3_SIM:-}" ]; then r="$CD05V3_SIM"; else read -r -p "$1 Digite SIM para continuar: " r; fi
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
  local pag="$AMOSTRA/auditoria_cd05_v3.html"
  [ -f "$pag" ] || pare "a pagina ainda nao existe; rode antes 'sortear'."
  local win; win=$(wslpath -w "$PROJ/$pag" 2>/dev/null || echo "$PROJ/$pag")
  if [ -z "${CD05V3_SEM_ABRIR:-}" ] && command -v explorer.exe >/dev/null 2>&1; then explorer.exe "$win" >/dev/null 2>&1 || true; fi
  echo "Pagina: $win"
  echo "Se ela nao abriu sozinha, cole esse endereco na barra do navegador (Edge ou Chrome)."
  echo "No fim, use 'Baixar CSV rotulado' e rode: bash \"$ENT/rodar_cd05v3.sh\" avaliar"
}
rodar() {  # rodar <log> <argumentos do script...>: na tela (barra unica e indicador girando) e no log
  local log="$1"; shift
  "$PY" -u "$SCRIPT" "$@" --root . --log "$log" < /dev/null
}

case "$MODO" in
  instalar)
    echo "CD05 v3: instalacao do cd05v3_fnet_346.py e do modelo da pagina (nada e gravado em data/)"
    ( cd "$ENT" && sha256sum -c --quiet SHA256SUMS ) > "$LOGS/instalar_sha_$CARIMBO.txt" 2>&1 \
      || pare "os sha256 da pasta do espelho nao conferem" "$LOGS/instalar_sha_$CARIMBO.txt"
    [ -f scripts/cd05_selecionar_segmentar_fnet.py ] || pare "o CD05 2.1.0 (scripts/cd05_selecionar_segmentar_fnet.py) nao foi encontrado"
    [ -f $R/cd04_v4/cd04_manifesto.json ] || pare "a $R/cd04_v4 nao foi encontrada"
    [ -f $R/cd05_v2/cd05_manifesto.json ] || pare "o piloto $R/cd05_v2 nao foi encontrado"
    "$PY" -c "import sys, numpy, pandas, pyarrow; print('python', sys.version.split()[0], '| numpy', numpy.__version__, '| pandas', pandas.__version__, '| pyarrow', pyarrow.__version__)" \
      || pare "faltam pacotes no .venv_gilberto"
    etapa "self-test (copia do espelho; ~10 s)" "$LOGS/selftest_espelho_$CARIMBO.txt" "$PY" -u "$ENT/cd05v3_fnet_346.py" --self-test --root .
    grep -q "CD05v3-TESTE: APROVADO" "$LOGS/selftest_espelho_$CARIMBO.txt" \
      || pare "o self-test falhou; nada foi instalado" "$LOGS/selftest_espelho_$CARIMBO.txt"
    if [ -f "$SCRIPT" ] && [ "$(sha "$SCRIPT")" != "$SHA_SCRIPT" ] && [ "$(sha "$SCRIPT")" != "$SHA_R100" ]; then
      pare "ja existe um $SCRIPT diferente (nem a 1.0.0 nem esta); nada foi instalado"
    fi
    if [ -f "$MODELO" ] && [ "$(sha "$MODELO")" != "$SHA_MODELO" ]; then pare "ja existe um $MODELO diferente; nada foi instalado"; fi
    if [ -f "$SCRIPT" ] && [ "$(sha "$SCRIPT")" = "$SHA_R100" ]; then
      ARQ="archive/CD05V3_R100_$(date +%Y%m%d)"
      mkdir -p "$ARQ" && cp "$SCRIPT" "$ARQ/" && [ "$(sha "$ARQ/cd05v3_fnet_346.py")" = "$SHA_R100" ] \
        || pare "nao consegui guardar a 1.0.0 em $ARQ; nada foi instalado"
      echo "1.0.0 guardada em $ARQ"
    fi
    mkdir -p scripts
    cp "$ENT/cd05v3_fnet_346.py" "$SCRIPT" && [ "$(sha "$SCRIPT")" = "$SHA_SCRIPT" ] || pare "a copia do script nao confere"
    cp "$ENT/modelo_cd05v3.html" "$MODELO" && [ "$(sha "$MODELO")" = "$SHA_MODELO" ] || pare "a copia do modelo nao confere"
    etapa "self-test (instalado)" "$LOGS/selftest_$CARIMBO.txt" "$PY" -u "$SCRIPT" --self-test --root .
    grep -q "CD05v3-TESTE: APROVADO" "$LOGS/selftest_$CARIMBO.txt" || pare "o self-test do instalado falhou" "$LOGS/selftest_$CARIMBO.txt"
    grep -h "TESTE: APROVADO" "$LOGS/selftest_$CARIMBO.txt"
    copiar_logs
    echo "INSTALACAO OK. Proximo passo: bash \"$ENT/rodar_cd05v3.sh\" segmentar"
    ;;
  segmentar)
    exige_instalado
    [ -d "$SAIDA" ] && { echo "A cd05_v3 ja foi gravada ($SAIDA):"; cat "$SAIDA/cd05_resumo.txt"; exit 0; }
    echo "--- PREVIA (nada e gravado): piloto refeito, V-E0 contra a cd05_v2 e estimativa da escala ---"
    rodar "$LOGS/segmentar_previa_$CARIMBO.txt" segmentar --processos "$PROC"
    rc=$?
    [ $rc -eq 0 ] || pare "a previa parou (codigo $rc); nada foi gravado" "$LOGS/segmentar_previa_$CARIMBO.txt"
    confirma "Rodar a escala inteira e gravar a cd05_v3 (refaz o piloto e a V-E0 antes)?" || { echo "Nada foi gravado."; exit 0; }
    echo "--- GRAVACAO ---"
    rodar "$LOGS/segmentar_$CARIMBO.txt" segmentar --processos "$PROC" --write \
      || pare "a gravacao parou; nada foi publicado" "$LOGS/segmentar_$CARIMBO.txt"
    espelho "$SAIDA" "$DEST_SAIDA" cd05_manifesto.json cd05_resumo.txt cd05_resumo_grupos.csv cd05_ve0.json \
      cd05_documentos_selecao.parquet
    cp "$LOGS/segmentar_previa_$CARIMBO.txt" "$LOGS/segmentar_$CARIMBO.txt" "$DEST_SAIDA/"
    copiar_logs
    echo "Tabelas sem texto copiadas para o espelho: $DEST_SAIDA (as frases ficam so no WSL)"
    echo "Proximo passo: bash \"$ENT/rodar_cd05v3.sh\" sortear"
    echo "Me mande esta tela."
    ;;
  sortear)
    exige_instalado
    [ -d "$AMOSTRA" ] && { echo "A amostra da auditoria ja foi sorteada ($AMOSTRA)."; abrir_pagina; exit 0; }
    [ -d "$SAIDA" ] || pare "a cd05_v3 ainda nao foi gravada; rode antes 'segmentar'."
    rodar "$LOGS/sortear_previa_$CARIMBO.txt" sortear-auditoria || pare "a previa do sorteio falhou" "$LOGS/sortear_previa_$CARIMBO.txt"
    confirma "Gravar a amostra e a pagina da auditoria?" || { echo "Nada foi gravado."; exit 0; }
    rodar "$LOGS/sortear_$CARIMBO.txt" sortear-auditoria --write || pare "o sorteio falhou" "$LOGS/sortear_$CARIMBO.txt"
    espelho "$AMOSTRA" "$DEST_AMOSTRA" cd05_v3_auditoria_manifesto.json cd05_v3_auditoria_instrucoes.txt
    cp "$LOGS/sortear_$CARIMBO.txt" "$DEST_AMOSTRA/"
    copiar_logs
    echo "Manifesto e instrucoes copiados para o espelho: $DEST_AMOSTRA (planilha, pagina e chave ficam no WSL)"
    abrir_pagina
    ;;
  abrir)
    abrir_pagina
    ;;
  avaliar)
    exige_instalado
    [ -d "$AVAL" ] && { echo "A auditoria ja foi gravada ($AVAL):"; cat "$AVAL/cd05_v3_avaliacao_resumo.txt"; exit 0; }
    ROT="${2:-}"
    if [ -z "$ROT" ]; then ROT=$(ls -t "$DOWNLOADS"/cd05_v3_auditoria_rotulada*.csv 2>/dev/null | head -n 1); fi
    [ -n "$ROT" ] && [ -f "$ROT" ] || pare "CSV rotulado nao encontrado em $DOWNLOADS (cd05_v3_auditoria_rotulada*.csv)"
    echo "Respostas: $ROT"
    mkdir -p "$LOGS/rotulos"; cp "$ROT" "$LOGS/rotulos/cd05_v3_auditoria_rotulada_$CARIMBO.csv"
    ROT="$LOGS/rotulos/cd05_v3_auditoria_rotulada_$CARIMBO.csv"
    rodar "$LOGS/avaliar_previa_$CARIMBO.txt" avaliar --rotulos "$ROT" \
      || pare "as respostas nao puderam ser avaliadas (veja acima); complete a pagina e baixe o CSV de novo"
    confirma "Gravar o resultado da auditoria?" || { echo "Nada foi gravado."; exit 0; }
    rodar "$LOGS/avaliar_$CARIMBO.txt" avaliar --rotulos "$ROT" --write || pare "a gravacao falhou" "$LOGS/avaliar_$CARIMBO.txt"
    espelho "$AVAL" "$DEST_AVAL" cd05_v3_avaliacao.json cd05_v3_avaliacao_resumo.txt cd05_v3_avaliacao_manifesto.json
    cp "$AMOSTRA/cd05_v3_auditoria_chave.csv" "$DEST_AVAL/" || pare "nao consegui copiar a chave para o espelho"
    ( cd "$DEST_AVAL" && sha256sum -- $(ls | grep -v '^SHA256SUMS_wsl.txt$') ) > "$LOGS/sums.tmp" && mv "$LOGS/sums.tmp" "$DEST_AVAL/SHA256SUMS_wsl.txt"
    cp "$LOGS/avaliar_$CARIMBO.txt" "$DEST_AVAL/"
    copiar_logs
    echo "Resultado e chave (sem texto e sem as observacoes) copiados para o espelho: $DEST_AVAL"
    echo "Me mande esta tela."
    ;;
  *)
    sed -n 2,13p "$0"; exit 2
    ;;
esac
