#!/usr/bin/env bash
# CD07b, limpeza 1.0.2 (proposta_cd07b_limpeza_102_v1.md, "ok" em 01/12/2026, 8h44: L1a, L2a e L3a).
#   cd07b_limpar_v4.py 1.0.2 (novo): cd07b_textos_v3 -> cd07b_textos_v4 (linhas de propaganda e chamadas, L1a; paginas de
#                                    video do capitalizo e do daytradebrasil no escopo 'video', L2a); a v3 nao muda
#   cd07b_vn6.py 1.2.0: V-N6c sobre a v4 (60 principais novas + 5 extras por fonte de decisao + 30 do subcorpus video)
# Uso (no WSL), na ordem:
#   bash "<esta pasta>/rodar_cd07b_l1.sh" instalar        confere os sha256, self-tests e instala os dois scripts
#                                                        (a V-N6 1.1.1 vai para archive/)
#   bash "<esta pasta>/rodar_cd07b_l1.sh" limpar          previa (com a barra), confirmacao (SIM) e cd07b_textos_v4
#   bash "<esta pasta>/rodar_cd07b_l1.sh" sortear         previa, confirmacao (SIM), amostra gravada e pagina aberta
#   bash "<esta pasta>/rodar_cd07b_l1.sh" abrir           abre a pagina de novo (as respostas ficam no navegador)
#   bash "<esta pasta>/rodar_cd07b_l1.sh" avaliar [csv]   previa, confirmacao (SIM) e V-N6c gravada
# Sem 'csv', o avaliar usa o cd07b_vn6c_rotulos*.csv mais recente da pasta Downloads do Windows.
# D2: o texto das noticias (parquet, lista das linhas removidas, pagina e observacoes) fica so no WSL.
set -u

MODO="${1:-}"
ENT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJ="${CD07B_PROJ:-$HOME/projetos/Doutorado_Gilberto}"   # CD07B_*: so para o ensaio do roteiro
DOWNLOADS="${CD07B_DOWNLOADS:-${ENT%%/Documents/*}/Downloads}"
SHA_COLETOR=b11ae1a58a62dfe9141eb45a18db6bd57fb29fa8830a976c461b25e7488a3522
SHA_VN6_111="${CD07B_SHA_VN6_111:-21b8c75d248a14c95f42b6407c77e65aa9ccd40299b634a4a864c4e4c0581ecb}"
cd "$PROJ" 2>/dev/null || { echo "PARE: pasta do projeto nao encontrada: $PROJ"; exit 1; }
if [ -n "${CD07B_PY:-}" ]; then PY="$CD07B_PY"; else
  [ -f .venv_gilberto/bin/activate ] || { echo "PARE: .venv_gilberto nao encontrado"; exit 1; }
  set +u; source .venv_gilberto/bin/activate; set -u; PY=python
fi
LIMPAR=scripts/cd07b_limpar_v4.py
VN6=scripts/cd07b_vn6.py
SHA_LIMPAR=$(awk '$2=="cd07b_limpar_v4.py"{print $1}' "$ENT/SHA256SUMS" 2>/dev/null)
SHA_VN6=$(awk '$2=="cd07b_vn6.py"{print $1}' "$ENT/SHA256SUMS" 2>/dev/null)
ARQ_VN6=archive/CD07b_VN6_R111_20261201
S=data/text_corpus/staging
V3=$S/cd07b_textos_v3
V4=$S/cd07b_textos_v4
ANT1=$S/cd07b_vn6_v1_amostra/cd07b_vn6_amostra.csv
ANT2=$S/cd07b_vn6b_amostra/cd07b_vn6_amostra.csv
AMOSTRA=$S/cd07b_vn6c_amostra
AVAL=$S/cd07b_vn6c
DEST_V4="$(dirname "$ENT")/cd07b_textos_v4"
DEST_AMOSTRA="$(dirname "$ENT")/cd07b_vn6c_amostra"
DEST_AVAL="$(dirname "$ENT")/cd07b_vn6c"
LOGS=logs/cd07b_l1
PROG=$LOGS/progresso_limpeza_v4.json
CARIMBO=$(date +%Y%m%d_%H%M%S)
mkdir -p "$LOGS"

sha() { sha256sum "$1" 2>/dev/null | awk '{print $1}'; }
copiar_logs() { mkdir -p "$ENT/logs" 2>/dev/null && cp "$LOGS"/*.txt "$ENT/logs/" 2>/dev/null; return 0; }

pare() {  # pare <mensagem> [log]
  printf '\n\nPARE: %s\n' "$1"
  [ -n "${2:-}" ] && [ -f "$2" ] && { echo "--- ultimas linhas de $2 ---"; tail -n 20 "$2"; }
  copiar_logs; echo "Me mande esta tela."; exit 1
}

confirma() {  # confirma <pergunta>
  local r
  if [ -n "${CD07B_SIM:-}" ]; then r="$CD07B_SIM"; else read -r -p "$1 Digite SIM para continuar: " r; fi
  [ "$r" = "SIM" ]
}

# uma linha so, atualizada no lugar: indicador girando e tempo passado (a porcentagem nao e conhecida)
etapa() {  # etapa <titulo> <log> <comando...>
  local titulo="$1" log="$2"; shift 2
  "$@" > "$log" 2>&1 < /dev/null &
  local pid=$! t0 i=0 giro='|/-\'
  t0=$(date +%s)
  while kill -0 "$pid" 2>/dev/null; do
    printf '\r[%s] %s  %ds\033[K' "${giro:i++%4:1}" "$titulo" "$(( $(date +%s) - t0 ))"
    sleep 0.2
  done
  wait "$pid"; local rc=$?
  printf '\r[%s] %s  %ds\033[K\n' "$( [ $rc -eq 0 ] && echo ok || echo ERRO )" "$titulo" "$(( $(date +%s) - t0 ))"
  return $rc
}

linha_progresso() {  # linha_progresso <rotulo> <t0>: a barra a partir do JSON gravado pela limpeza
  "$PY" - "$PROG" "$1" "$2" <<'PY' 2>/dev/null
import json, sys, time
rot, t0 = sys.argv[2], float(sys.argv[3])
seg = time.time() - t0
try:
    d = json.load(open(sys.argv[1], encoding="utf-8"))
except (OSError, ValueError):
    d = None
if not d or not d.get("total") or d.get("decorrido_s", 0) > seg + 5:
    g = "|/-\\"[int(time.time() * 5) % 4]
    print(f"[{'.' * 20}]   0%  {rot}: lendo a v3 {g} {int(seg // 60)}:{int(seg % 60):02d}")
    raise SystemExit
f, t = int(d["feitos"]), max(int(d["total"]), 1)
n = f * 20 // t
eta = d.get("eta_s")
if d.get("terminado"):
    resto = "  concluido"
elif f >= t:
    resto = "  " + "|/-\\"[int(time.time() * 5) % 4]
elif eta is None:
    resto = ""
elif eta < 60:
    resto = "  falta <1 min"
else:
    resto = f"  faltam ~{eta / 60:.0f} min"
etapa = "" if d.get("terminado") else f"  {d.get('etapa', '')}"
print(f"[{'#' * n}{'.' * (20 - n)}] {f * 100 // t:3d}%  {rot}{etapa}  {int(seg // 60)}:{int(seg % 60):02d}{resto}")
PY
}

com_barra() {  # com_barra <rotulo> <log> <comando...>: barra unica com a porcentagem, atualizada no lugar
  local rot="$1" log="$2"; shift 2
  rm -f "$PROG"
  local t0; t0=$(date +%s)
  "$@" > "$log" 2>&1 < /dev/null &
  local pid=$! L
  trap 'kill -TERM $pid 2>/dev/null' INT TERM
  while kill -0 "$pid" 2>/dev/null; do
    L=$(linha_progresso "$rot" "$t0") && printf '\r%s\033[K' "$L"
    sleep 0.5
  done
  wait "$pid"; local rc=$?
  trap - INT TERM
  L=$(linha_progresso "$rot" "$t0") && printf '\r%s\033[K\n' "$L"
  return $rc
}

exige_instalado() {
  [ -n "$SHA_LIMPAR" ] && [ "$(sha "$LIMPAR")" = "$SHA_LIMPAR" ] && [ "$(sha "$VN6")" = "$SHA_VN6" ] \
    || pare "os scripts instalados nao sao os desta pasta; rode antes 'instalar'."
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
    echo "CD07b L1: instalacao do cd07b_limpar_v4.py 1.0.2 e do cd07b_vn6.py 1.2.0 (nada e gravado em data/)"
    ( cd "$ENT" && sha256sum -c --quiet SHA256SUMS ) > "$LOGS/instalar_sha_$CARIMBO.txt" 2>&1 \
      || pare "os sha256 da pasta do espelho nao conferem" "$LOGS/instalar_sha_$CARIMBO.txt"
    [ "$(sha scripts/cd07b_coletar_portais.py)" = "$SHA_COLETOR" ] || pare "o coletor instalado nao e o 1.2.0 (b11ae1a5...)"
    [ -f "$V3/cd07b_textos_manifesto.json" ] || pare "a cd07b_textos_v3 nao foi encontrada ($V3)"
    [ -f "$ANT1" ] && [ -f "$ANT2" ] || pare "as amostras da V-N6 e da V-N6b nao foram encontradas ($ANT1, $ANT2)"
    "$PY" -c "import trafilatura, lxml, pandas, pyarrow; print('python', __import__('sys').version.split()[0], '| trafilatura', trafilatura.__version__, '| lxml', lxml.__version__, '| pandas', pandas.__version__, '| pyarrow', pyarrow.__version__)" \
      || pare "faltam pacotes no .venv_gilberto"
    etapa "self-test da limpeza v4 (copia do espelho)" "$LOGS/selftest_limpar_v4_espelho_$CARIMBO.txt" \
      "$PY" -u "$ENT/cd07b_limpar_v4.py" --root . --self-test
    grep -q "CD07b-LIMPEZA-V4-TESTE: APROVADO" "$LOGS/selftest_limpar_v4_espelho_$CARIMBO.txt" \
      || pare "o self-test da limpeza v4 falhou; nada foi instalado" "$LOGS/selftest_limpar_v4_espelho_$CARIMBO.txt"
    etapa "self-test da V-N6c (copia do espelho)" "$LOGS/selftest_vn6_espelho_$CARIMBO.txt" \
      "$PY" -u "$ENT/cd07b_vn6.py" --root . --self-test
    grep -q "CD07b-VN6C-TESTE: APROVADO" "$LOGS/selftest_vn6_espelho_$CARIMBO.txt" \
      || pare "o self-test da V-N6c falhou; nada foi instalado" "$LOGS/selftest_vn6_espelho_$CARIMBO.txt"
    if [ -f "$LIMPAR" ] && [ "$(sha "$LIMPAR")" != "$SHA_LIMPAR" ]; then
      pare "ja existe um $LIMPAR diferente do desta pasta; nada foi instalado"
    fi
    if [ -f "$VN6" ] && [ "$(sha "$VN6")" != "$SHA_VN6" ]; then
      [ "$(sha "$VN6")" = "$SHA_VN6_111" ] || pare "o $VN6 instalado nao e o 1.1.1 (21b8c75d...) nem o 1.2.0; nada foi instalado"
      [ -e "$ARQ_VN6" ] && pare "$ARQ_VN6 ja existe; nada foi instalado"
      mkdir -p "$ARQ_VN6" && cp -p "$VN6" "$ARQ_VN6/" && [ "$(sha "$ARQ_VN6/cd07b_vn6.py")" = "$SHA_VN6_111" ] \
        || pare "nao foi possivel guardar a V-N6 1.1.1 em $ARQ_VN6"
      echo "V-N6 1.1.1 guardada em $ARQ_VN6/"
    fi
    cp "$ENT/cd07b_limpar_v4.py" "$LIMPAR" && [ "$(sha "$LIMPAR")" = "$SHA_LIMPAR" ] || pare "a copia da limpeza v4 nao confere"
    cp "$ENT/cd07b_vn6.py" "$VN6" && [ "$(sha "$VN6")" = "$SHA_VN6" ] || pare "a copia da V-N6c nao confere"
    etapa "self-test da limpeza v4 (instalada)" "$LOGS/selftest_limpar_v4_$CARIMBO.txt" "$PY" -u "$LIMPAR" --root . --self-test
    grep -q "CD07b-LIMPEZA-V4-TESTE: APROVADO" "$LOGS/selftest_limpar_v4_$CARIMBO.txt" \
      || pare "o self-test da limpeza v4 instalada falhou" "$LOGS/selftest_limpar_v4_$CARIMBO.txt"
    etapa "self-test da V-N6c (instalada)" "$LOGS/selftest_vn6_$CARIMBO.txt" "$PY" -u "$VN6" --root . --self-test
    grep -q "CD07b-VN6C-TESTE: APROVADO" "$LOGS/selftest_vn6_$CARIMBO.txt" \
      || pare "o self-test da V-N6c instalada falhou" "$LOGS/selftest_vn6_$CARIMBO.txt"
    grep -h "TESTE: APROVADO" "$LOGS/selftest_limpar_v4_$CARIMBO.txt" "$LOGS/selftest_vn6_$CARIMBO.txt"
    copiar_logs
    echo "INSTALACAO OK. Proximo passo: bash \"$ENT/rodar_cd07b_l1.sh\" limpar"
    ;;
  limpar)
    exige_instalado
    if [ -d "$V4" ]; then echo "A cd07b_textos_v4 ja existe ($V4):"; cat "$V4/cd07b_limpeza_resumo.txt"; exit 0; fi
    echo "Previa da limpeza 1.0.2 (nada e gravado). Ctrl+C interrompe sem gravar."
    com_barra "previa" "$LOGS/limpar_previa_$CARIMBO.txt" "$PY" -u "$LIMPAR" --progresso "$PROG"; rc=$?
    echo; grep -v "^Para gravar" "$LOGS/limpar_previa_$CARIMBO.txt"
    [ $rc -eq 0 ] || pare "a previa parou (codigo $rc); nada foi gravado" "$LOGS/limpar_previa_$CARIMBO.txt"
    grep -q "^V-E2d: APROVADA" "$LOGS/limpar_previa_$CARIMBO.txt" || pare "a V-E2d nao foi aprovada na previa"
    copiar_logs
    echo
    confirma "Gravar a cd07b_textos_v4 (refaz tudo, com o mesmo tempo da previa)?" || { echo "Nada foi gravado."; exit 0; }
    com_barra "gravacao" "$LOGS/limpar_$CARIMBO.txt" "$PY" -u "$LIMPAR" --progresso "$PROG" --write; rc=$?
    [ $rc -eq 0 ] || pare "a gravacao parou (codigo $rc); nada foi publicado" "$LOGS/limpar_$CARIMBO.txt"
    tail -n 1 "$LOGS/limpar_$CARIMBO.txt"
    mkdir -p "$DEST_V4"
    for f in cd07b_textos_meta.csv cd07b_l1_por_fonte.csv cd07b_ve2d.csv cd07b_limpeza_resumo.txt \
             cd07b_textos_manifesto.json; do cp "$V4/$f" "$DEST_V4/"; done
    cp "$LOGS/limpar_$CARIMBO.txt" "$DEST_V4/"
    ( cd "$V4" && sha256sum * ) > "$DEST_V4/SHA256SUMS_wsl.txt"
    copiar_logs
    echo "Tabelas sem texto copiadas para o espelho: $DEST_V4 (o parquet e a lista das linhas removidas ficam so no WSL)"
    echo "Proximo passo: bash \"$ENT/rodar_cd07b_l1.sh\" sortear"
    ;;
  sortear)
    exige_instalado
    [ -d "$V4" ] || pare "a cd07b_textos_v4 ainda nao existe; rode antes 'limpar'."
    [ -d "$AMOSTRA" ] && { echo "A amostra ja foi sorteada ($AMOSTRA)."; abrir_pagina; exit 0; }
    etapa "previa do sorteio" "$LOGS/sortear_previa_$CARIMBO.txt" "$PY" -u "$VN6" sortear \
      || pare "a previa do sorteio falhou" "$LOGS/sortear_previa_$CARIMBO.txt"
    grep -v "^Para gravar" "$LOGS/sortear_previa_$CARIMBO.txt"
    echo
    confirma "Gravar a amostra e gerar a pagina?" || { echo "Nada foi gravado."; exit 0; }
    etapa "sorteio e pagina" "$LOGS/sortear_$CARIMBO.txt" "$PY" -u "$VN6" sortear --write \
      || pare "o sorteio falhou" "$LOGS/sortear_$CARIMBO.txt"
    tail -n 4 "$LOGS/sortear_$CARIMBO.txt"
    mkdir -p "$DEST_AMOSTRA"
    for f in cd07b_vn6_amostra.csv cd07b_vn6_alocacao.csv cd07b_vn6_amostra_manifesto.json; do cp "$AMOSTRA/$f" "$DEST_AMOSTRA/"; done
    cp "$LOGS/sortear_$CARIMBO.txt" "$DEST_AMOSTRA/"
    ( cd "$AMOSTRA" && sha256sum * ) > "$DEST_AMOSTRA/SHA256SUMS_wsl.txt"
    copiar_logs
    echo "Tabelas sem texto copiadas para o espelho: $DEST_AMOSTRA"
    abrir_pagina
    echo "Quando terminar, clique em 'Baixar respostas (CSV)' e rode: bash \"$ENT/rodar_cd07b_l1.sh\" avaliar"
    ;;
  abrir)
    abrir_pagina
    ;;
  avaliar)
    exige_instalado
    ROT="${2:-}"
    if [ -z "$ROT" ]; then ROT=$(ls -t "$DOWNLOADS"/cd07b_vn6c_rotulos*.csv 2>/dev/null | head -n 1); fi
    [ -n "$ROT" ] && [ -f "$ROT" ] || pare "CSV de respostas nao encontrado em $DOWNLOADS (cd07b_vn6c_rotulos*.csv)"
    echo "Respostas: $ROT"
    mkdir -p "$LOGS/rotulos"; cp "$ROT" "$LOGS/rotulos/cd07b_vn6c_rotulos_$CARIMBO.csv"; ROT="$LOGS/rotulos/cd07b_vn6c_rotulos_$CARIMBO.csv"
    "$PY" -u "$VN6" avaliar --rotulos "$ROT" > "$LOGS/avaliar_previa_$CARIMBO.txt" 2>&1; rc=$?
    grep -v "^Para gravar" "$LOGS/avaliar_previa_$CARIMBO.txt"
    [ $rc -eq 0 ] || pare "as respostas nao puderam ser avaliadas (veja acima); complete a pagina e baixe o CSV de novo"
    confirma "Gravar a V-N6c?" || { echo "Nada foi gravado."; exit 0; }
    "$PY" -u "$VN6" avaliar --rotulos "$ROT" --write > "$LOGS/avaliar_$CARIMBO.txt" 2>&1 || pare "a gravacao falhou" "$LOGS/avaliar_$CARIMBO.txt"
    tail -n 1 "$LOGS/avaliar_$CARIMBO.txt"
    mkdir -p "$DEST_AVAL"
    for f in cd07b_vn6.csv cd07b_vn6_por_fonte.csv cd07b_vn6_resultado.csv cd07b_vn6_resumo.txt cd07b_vn6_manifesto.json; do cp "$AVAL/$f" "$DEST_AVAL/"; done
    ( cd "$AVAL" && sha256sum * ) > "$DEST_AVAL/SHA256SUMS_wsl.txt"
    copiar_logs
    echo "Tabelas sem texto copiadas para o espelho: $DEST_AVAL (as observacoes ficam so no WSL)"
    echo "Me mande esta tela."
    ;;
  *)
    sed -n 2,13p "$0"; exit 2
    ;;
esac
