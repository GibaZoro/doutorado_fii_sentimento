#!/usr/bin/env bash
# CD07b, proposta M1 ("ok" em 30/11/2026, 12h39: M1a, M2a, M3a e M4a): limpeza dos textos das noticias e V-N6b.
#   cd07b_limpar_textos.py 1.0.0: cd07b_textos_v1 -> cd07b_textos_v2 (regras nas 5 fontes, molde, titulo pelo H1, video)
#   cd07b_vn6.py 1.1.0: V-N6b (60 principais + 5 extras por fonte com regra + 10 extras do molde)
# Uso (no WSL), na ordem:
#   bash "<esta pasta>/rodar_cd07b_m1.sh" instalar        confere os sha256, self-tests e instala os dois scripts
#                                                        (a V-N6 1.0.0 vai para archive/)
#   bash "<esta pasta>/rodar_cd07b_m1.sh" limpar          previa (com a barra), confirmacao (SIM) e cd07b_textos_v2
#   bash "<esta pasta>/rodar_cd07b_m1.sh" sortear         previa, confirmacao (SIM), amostra gravada e pagina aberta
#   bash "<esta pasta>/rodar_cd07b_m1.sh" abrir           abre a pagina de novo (as respostas ficam no navegador)
#   bash "<esta pasta>/rodar_cd07b_m1.sh" avaliar [csv]   previa, confirmacao (SIM) e V-N6b gravada
# Sem 'csv', o avaliar usa o cd07b_vn6b_rotulos*.csv mais recente da pasta Downloads do Windows.
# D2: o texto das noticias (parquet, lista das linhas de molde, pagina e observacoes) fica so no WSL.
set -u

MODO="${1:-}"
ENT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJ="${CD07B_PROJ:-$HOME/projetos/Doutorado_Gilberto}"   # CD07B_*: so para o ensaio do roteiro
DOWNLOADS="${CD07B_DOWNLOADS:-${ENT%%/Documents/*}/Downloads}"
PROCESSOS="${CD07B_PROCESSOS:-6}"
SHA_COLETOR=b11ae1a58a62dfe9141eb45a18db6bd57fb29fa8830a976c461b25e7488a3522
SHA_VN6_100="${CD07B_SHA_VN6_100:-7f322ee45a13cd5076071d0e566f730942ea2059f928eabfbb7e0ff7d7405e02}"
cd "$PROJ" 2>/dev/null || { echo "PARE: pasta do projeto nao encontrada: $PROJ"; exit 1; }
if [ -n "${CD07B_PY:-}" ]; then PY="$CD07B_PY"; else
  [ -f .venv_gilberto/bin/activate ] || { echo "PARE: .venv_gilberto nao encontrado"; exit 1; }
  set +u; source .venv_gilberto/bin/activate; set -u; PY=python
fi
LIMPAR=scripts/cd07b_limpar_textos.py
VN6=scripts/cd07b_vn6.py
SHA_LIMPAR=$(awk '$2=="cd07b_limpar_textos.py"{print $1}' "$ENT/SHA256SUMS" 2>/dev/null)
SHA_VN6=$(awk '$2=="cd07b_vn6.py"{print $1}' "$ENT/SHA256SUMS" 2>/dev/null)
ARQ_VN6=archive/CD07b_VN6_R100_20261130
V2=data/text_corpus/staging/cd07b_textos_v2
AMOSTRA=data/text_corpus/staging/cd07b_vn6b_amostra
AVAL=data/text_corpus/staging/cd07b_vn6b
DEST_V2="$(dirname "$ENT")/cd07b_textos_v2"
DEST_AMOSTRA="$(dirname "$ENT")/cd07b_vn6b_amostra"
DEST_AVAL="$(dirname "$ENT")/cd07b_vn6b"
LOGS=logs/cd07b_m1
PROG=$LOGS/progresso_limpeza.json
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
    print(f"[{'.' * 20}]   0%  {rot}: lendo a v1 {g} {int(seg // 60)}:{int(seg % 60):02d}")
    raise SystemExit
f, t = int(d["feitos"]), max(int(d["total"]), 1)
n = f * 20 // t
eta = d.get("eta_s")
if d.get("terminado"):
    resto = "  concluido"
elif f >= t:
    resto = f"  {d.get('etapa', '')} " + "|/-\\"[int(time.time() * 5) % 4]
elif eta is None:
    resto = ""
elif eta < 60:
    resto = "  falta <1 min"
else:
    resto = f"  faltam ~{eta / 60:.0f} min"
print(f"[{'#' * n}{'.' * (20 - n)}] {f * 100 // t:3d}%  {f} de {t} paginas  {rot}  {int(seg // 60)}:{int(seg % 60):02d}{resto}")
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
    echo "CD07b M1: instalacao do cd07b_limpar_textos.py 1.0.0 e do cd07b_vn6.py 1.1.0 (nada e gravado em data/)"
    ( cd "$ENT" && sha256sum -c --quiet SHA256SUMS ) > "$LOGS/instalar_sha_$CARIMBO.txt" 2>&1 \
      || pare "os sha256 da pasta do espelho nao conferem" "$LOGS/instalar_sha_$CARIMBO.txt"
    [ "$(sha scripts/cd07b_coletar_portais.py)" = "$SHA_COLETOR" ] || pare "o coletor instalado nao e o 1.2.0 (b11ae1a5...)"
    "$PY" -c "import trafilatura, lxml, pandas, pyarrow; print('python', __import__('sys').version.split()[0], '| trafilatura', trafilatura.__version__, '| lxml', lxml.__version__, '| pandas', pandas.__version__, '| pyarrow', pyarrow.__version__)" \
      || pare "faltam pacotes no .venv_gilberto"
    etapa "self-test da limpeza (copia do espelho)" "$LOGS/selftest_limpar_espelho_$CARIMBO.txt" \
      "$PY" -u "$ENT/cd07b_limpar_textos.py" --root . --self-test
    grep -q "CD07b-LIMPEZA-TESTE: APROVADO" "$LOGS/selftest_limpar_espelho_$CARIMBO.txt" \
      || pare "o self-test da limpeza falhou; nada foi instalado" "$LOGS/selftest_limpar_espelho_$CARIMBO.txt"
    etapa "self-test da V-N6b (copia do espelho)" "$LOGS/selftest_vn6_espelho_$CARIMBO.txt" \
      "$PY" -u "$ENT/cd07b_vn6.py" --root . --self-test
    grep -q "CD07b-VN6-TESTE: APROVADO" "$LOGS/selftest_vn6_espelho_$CARIMBO.txt" \
      || pare "o self-test da V-N6b falhou; nada foi instalado" "$LOGS/selftest_vn6_espelho_$CARIMBO.txt"
    if [ -f "$LIMPAR" ] && [ "$(sha "$LIMPAR")" != "$SHA_LIMPAR" ]; then pare "ja existe um $LIMPAR diferente; nada foi instalado"; fi
    if [ -f "$VN6" ] && [ "$(sha "$VN6")" != "$SHA_VN6" ]; then
      [ "$(sha "$VN6")" = "$SHA_VN6_100" ] || pare "o $VN6 instalado nao e o 1.0.0 (7f322ee4...) nem o 1.1.0; nada foi instalado"
      [ -e "$ARQ_VN6" ] && pare "$ARQ_VN6 ja existe; nada foi instalado"
      mkdir -p "$ARQ_VN6" && cp -p "$VN6" "$ARQ_VN6/" && [ "$(sha "$ARQ_VN6/cd07b_vn6.py")" = "$SHA_VN6_100" ] \
        || pare "nao foi possivel guardar a V-N6 1.0.0 em $ARQ_VN6"
      echo "V-N6 1.0.0 guardada em $ARQ_VN6/"
    fi
    cp "$ENT/cd07b_limpar_textos.py" "$LIMPAR" && [ "$(sha "$LIMPAR")" = "$SHA_LIMPAR" ] || pare "a copia da limpeza nao confere"
    cp "$ENT/cd07b_vn6.py" "$VN6" && [ "$(sha "$VN6")" = "$SHA_VN6" ] || pare "a copia da V-N6b nao confere"
    etapa "self-test da limpeza (instalada)" "$LOGS/selftest_limpar_$CARIMBO.txt" "$PY" -u "$LIMPAR" --root . --self-test
    grep -q "CD07b-LIMPEZA-TESTE: APROVADO" "$LOGS/selftest_limpar_$CARIMBO.txt" \
      || pare "o self-test da limpeza instalada falhou" "$LOGS/selftest_limpar_$CARIMBO.txt"
    etapa "self-test da V-N6b (instalada)" "$LOGS/selftest_vn6_$CARIMBO.txt" "$PY" -u "$VN6" --root . --self-test
    grep -q "CD07b-VN6-TESTE: APROVADO" "$LOGS/selftest_vn6_$CARIMBO.txt" \
      || pare "o self-test da V-N6b instalada falhou" "$LOGS/selftest_vn6_$CARIMBO.txt"
    grep -h "TESTE: APROVADO" "$LOGS/selftest_limpar_$CARIMBO.txt" "$LOGS/selftest_vn6_$CARIMBO.txt"
    copiar_logs
    echo "INSTALACAO OK. Proximo passo: bash \"$ENT/rodar_cd07b_m1.sh\" limpar"
    ;;
  limpar)
    exige_instalado
    if [ -d "$V2" ]; then echo "A cd07b_textos_v2 ja existe ($V2):"; cat "$V2/cd07b_limpeza_resumo.txt"; exit 0; fi
    echo "Previa da limpeza ($PROCESSOS processos; nada e gravado). Ctrl+C interrompe sem gravar."
    com_barra "previa" "$LOGS/limpar_previa_$CARIMBO.txt" "$PY" -u "$LIMPAR" --processos "$PROCESSOS" --progresso "$PROG"; rc=$?
    echo; grep -v "^Para gravar" "$LOGS/limpar_previa_$CARIMBO.txt"
    [ $rc -eq 0 ] || pare "a previa parou (codigo $rc); nada foi gravado" "$LOGS/limpar_previa_$CARIMBO.txt"
    grep -q "^V-E2: APROVADA" "$LOGS/limpar_previa_$CARIMBO.txt" || pare "a V-E2 nao foi aprovada na previa"
    copiar_logs
    echo
    confirma "Gravar a cd07b_textos_v2 (refaz tudo, com o mesmo tempo da previa)?" || { echo "Nada foi gravado."; exit 0; }
    com_barra "gravacao" "$LOGS/limpar_$CARIMBO.txt" "$PY" -u "$LIMPAR" --processos "$PROCESSOS" --progresso "$PROG" --write; rc=$?
    [ $rc -eq 0 ] || pare "a gravacao parou (codigo $rc); nada foi publicado" "$LOGS/limpar_$CARIMBO.txt"
    tail -n 1 "$LOGS/limpar_$CARIMBO.txt"
    mkdir -p "$DEST_V2"
    for f in cd07b_textos_meta.csv cd07b_limpeza_por_fonte.csv cd07b_ve2.csv cd07b_limpeza_resumo.txt \
             cd07b_marcas_por_fonte.csv cd07b_situacao_urls.csv cd07b_textos_manifesto.json; do cp "$V2/$f" "$DEST_V2/"; done
    cp "$LOGS/limpar_$CARIMBO.txt" "$DEST_V2/"
    ( cd "$V2" && sha256sum * ) > "$DEST_V2/SHA256SUMS_wsl.txt"
    copiar_logs
    echo "Tabelas sem texto copiadas para o espelho: $DEST_V2 (o parquet e a lista do molde ficam so no WSL)"
    echo "Proximo passo: bash \"$ENT/rodar_cd07b_m1.sh\" sortear"
    ;;
  sortear)
    exige_instalado
    [ -d "$V2" ] || pare "a cd07b_textos_v2 ainda nao existe; rode antes 'limpar'."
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
    echo "Quando terminar, clique em 'Baixar respostas (CSV)' e rode: bash \"$ENT/rodar_cd07b_m1.sh\" avaliar"
    ;;
  abrir)
    abrir_pagina
    ;;
  avaliar)
    exige_instalado
    ROT="${2:-}"
    if [ -z "$ROT" ]; then ROT=$(ls -t "$DOWNLOADS"/cd07b_vn6b_rotulos*.csv 2>/dev/null | head -n 1); fi
    [ -n "$ROT" ] && [ -f "$ROT" ] || pare "CSV de respostas nao encontrado em $DOWNLOADS (cd07b_vn6b_rotulos*.csv)"
    echo "Respostas: $ROT"
    mkdir -p "$LOGS/rotulos"; cp "$ROT" "$LOGS/rotulos/cd07b_vn6b_rotulos_$CARIMBO.csv"; ROT="$LOGS/rotulos/cd07b_vn6b_rotulos_$CARIMBO.csv"
    "$PY" -u "$VN6" avaliar --rotulos "$ROT" > "$LOGS/avaliar_previa_$CARIMBO.txt" 2>&1; rc=$?
    grep -v "^Para gravar" "$LOGS/avaliar_previa_$CARIMBO.txt"
    [ $rc -eq 0 ] || pare "as respostas nao puderam ser avaliadas (veja acima); complete a pagina e baixe o CSV de novo"
    confirma "Gravar a V-N6b?" || { echo "Nada foi gravado."; exit 0; }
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
