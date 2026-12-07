#!/usr/bin/env bash
# CD07b, limpeza 1.0.3 (L-A) e V-N6d em duas etapas (proposta_cd07b_limpeza_103_v1.md; "ok P1a, P2a e P3a" em
# 01/12/2026, 18h42). Pede o diagnostico ja gravado (staging/cd07b_l3_diagnostico, roteiro rodar_cd07b_l3_diag.sh).
#   cd07b_limpar_v5.py 1.0.3: cd07b_textos_v4 -> cd07b_textos_v5 (P1a e as ancoras aceitas pelo diagnostico; a v4 nao muda)
#   cd07b_vn6d.py 1.0.0: V-N6d sobre a v5 (60 paginas novas do principal, em duas etapas de 30)
# Uso (no WSL), na ordem:
#   bash "<esta pasta>/rodar_cd07b_l3.sh" instalar        confere os sha256, self-tests e instala os dois scripts
#   bash "<esta pasta>/rodar_cd07b_l3.sh" limpar          previa (com a barra), confirmacao (SIM) e cd07b_textos_v5
#   bash "<esta pasta>/rodar_cd07b_l3.sh" sortear         previa, confirmacao (SIM), amostra gravada e pagina da etapa 1
#   bash "<esta pasta>/rodar_cd07b_l3.sh" abrir           abre a pagina da etapa atual (as respostas ficam no navegador)
#   bash "<esta pasta>/rodar_cd07b_l3.sh" avaliar [csv]   avalia a etapa atual: previa, confirmacao (SIM) e gravacao
# Sem 'csv', o avaliar usa o cd07b_vn6d_etapaN_rotulos*.csv mais recente da pasta Downloads do Windows.
# D2: o texto das noticias (parquet, linhas removidas, paginas e observacoes) fica so no WSL.
set -u

MODO="${1:-}"
ENT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJ="${L3_PROJ:-$HOME/projetos/Doutorado_Gilberto}"     # L3_*: so para o ensaio do roteiro
DOWNLOADS="${L3_DOWNLOADS:-${ENT%%/Documents/*}/Downloads}"
SHA_COLETOR=b11ae1a58a62dfe9141eb45a18db6bd57fb29fa8830a976c461b25e7488a3522
cd "$PROJ" 2>/dev/null || { echo "PARE: pasta do projeto nao encontrada: $PROJ"; exit 1; }
if [ -n "${L3_PY:-}" ]; then PY="$L3_PY"; else
  [ -f .venv_gilberto/bin/activate ] || { echo "PARE: .venv_gilberto nao encontrado"; exit 1; }
  set +u; source .venv_gilberto/bin/activate; set -u; PY=python
fi
LIMPAR=scripts/cd07b_limpar_v5.py
VN6D=scripts/cd07b_vn6d.py
SHA_LIMPAR=$(awk '$2=="cd07b_limpar_v5.py"{print $1}' "$ENT/SHA256SUMS" 2>/dev/null)
SHA_VN6D=$(awk '$2=="cd07b_vn6d.py"{print $1}' "$ENT/SHA256SUMS" 2>/dev/null)
S=data/text_corpus/staging
V3=$S/cd07b_textos_v3
V4=$S/cd07b_textos_v4
V5=$S/cd07b_textos_v5
DIAG=$S/cd07b_l3_diagnostico
AMOSTRA=$S/cd07b_vn6d_amostra
ETAPA1=$S/cd07b_vn6d_etapa1
PAGINA2=$S/cd07b_vn6d_etapa2_pagina
FINAL=$S/cd07b_vn6d
BASE_ESP="$(dirname "$ENT")"
LOGS=logs/cd07b_l3
PROG=$LOGS/progresso_limpeza_v5.json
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
  if [ -n "${L3_SIM:-}" ]; then r="$L3_SIM"; else read -r -p "$1 Digite SIM para continuar: " r; fi
  [ "$r" = "SIM" ]
}

# uma linha so, atualizada no lugar: indicador girando e tempo passado (a porcentagem nao e conhecida)
etapa() {  # etapa <titulo> <log> <comando...>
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
    print(f"[{'.' * 20}]   0%  {rot}: lendo a v4 {g} {int(seg // 60)}:{int(seg % 60):02d}")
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
  [ -n "$SHA_LIMPAR" ] && [ "$(sha "$LIMPAR")" = "$SHA_LIMPAR" ] && [ "$(sha "$VN6D")" = "$SHA_VN6D" ] \
    || pare "os scripts instalados nao sao os desta pasta; rode antes 'instalar'."
}

copiar_espelho() {  # copiar_espelho <pasta no WSL> <destino no espelho> <arquivos sem texto...>
  local src="$1" dst="$2"; shift 2
  mkdir -p "$dst" || pare "nao consegui criar $dst"
  local f
  for f in "$@"; do cp "$src/$f" "$dst/" || pare "nao consegui copiar $f para o espelho"; done
  ( cd "$src" && sha256sum -- * ) > "$dst/SHA256SUMS_wsl.txt"
}

etapa_atual() {  # final | 2 | 1 | sem_amostra
  if [ -d "$FINAL" ]; then echo final
  elif [ -d "$ETAPA1" ]; then echo 2
  elif [ -d "$AMOSTRA" ]; then echo 1
  else echo sem_amostra; fi
}

abrir_pagina() {
  local e pag
  e=$(etapa_atual)
  case "$e" in
    final) echo "A V-N6d ja terminou:"; grep -E "^V-N6d:" "$FINAL/cd07b_vn6d_resumo.txt"; return 0 ;;
    sem_amostra) pare "a amostra ainda nao existe; rode antes 'sortear'." ;;
    1) pag="$AMOSTRA/cd07b_vn6d_etapa1_pagina.html" ;;
    2) pag="$PAGINA2/cd07b_vn6d_etapa2_pagina.html" ;;
  esac
  [ -f "$pag" ] || pare "a pagina da etapa $e nao foi encontrada ($pag)"
  local win; win=$(wslpath -w "$PROJ/$pag" 2>/dev/null || echo "$PROJ/$pag")
  if command -v explorer.exe >/dev/null 2>&1; then explorer.exe "$win" >/dev/null 2>&1 || true; fi
  echo "Pagina da etapa $e: $win"
  echo "Se ela nao abriu sozinha, cole esse endereco na barra do navegador (Edge ou Chrome)."
  echo "Quando terminar, clique em 'Baixar respostas (CSV)' e rode: bash \"$ENT/rodar_cd07b_l3.sh\" avaliar"
}

case "$MODO" in
  instalar)
    echo "CD07b L3: instalacao do cd07b_limpar_v5.py 1.0.3 e do cd07b_vn6d.py 1.0.0 (nada e gravado em data/)"
    ( cd "$ENT" && sha256sum -c --quiet SHA256SUMS ) > "$LOGS/instalar_sha_$CARIMBO.txt" 2>&1 \
      || pare "os sha256 da pasta do espelho nao conferem" "$LOGS/instalar_sha_$CARIMBO.txt"
    [ "$(sha scripts/cd07b_coletar_portais.py)" = "$SHA_COLETOR" ] || pare "o coletor instalado nao e o 1.2.0 (b11ae1a5...)"
    [ -f "$V4/cd07b_textos_manifesto.json" ] || pare "a cd07b_textos_v4 nao foi encontrada ($V4)"
    [ -f "$V3/cd07b_molde_protegidas_COM_TEXTO.csv" ] || pare "a lista das series de um unico FII (v3) nao foi encontrada"
    [ -f "$DIAG/cd07b_l3_diagnostico_manifesto.json" ] || pare "o diagnostico ainda nao foi gravado; rode rodar_cd07b_l3_diag.sh"
    for a in cd07b_vn6_v1_amostra cd07b_vn6b_amostra cd07b_vn6c_amostra; do
      [ -f "$S/$a/cd07b_vn6_amostra.csv" ] || pare "a amostra anterior $S/$a nao foi encontrada"
    done
    "$PY" -c "import lxml, pandas, pyarrow; print('python', __import__('sys').version.split()[0], '| lxml', lxml.__version__, '| pandas', pandas.__version__, '| pyarrow', pyarrow.__version__)" \
      || pare "faltam pacotes no .venv_gilberto"
    etapa "self-test da limpeza v5 (copia do espelho)" "$LOGS/selftest_limpar_v5_espelho_$CARIMBO.txt" \
      "$PY" -u "$ENT/cd07b_limpar_v5.py" --root . --self-test
    grep -q "CD07b-LIMPEZA-V5-TESTE: APROVADO" "$LOGS/selftest_limpar_v5_espelho_$CARIMBO.txt" \
      || pare "o self-test da limpeza v5 falhou; nada foi instalado" "$LOGS/selftest_limpar_v5_espelho_$CARIMBO.txt"
    etapa "self-test da V-N6d (copia do espelho)" "$LOGS/selftest_vn6d_espelho_$CARIMBO.txt" \
      "$PY" -u "$ENT/cd07b_vn6d.py" --root . --self-test
    grep -q "CD07b-VN6D-TESTE: APROVADO" "$LOGS/selftest_vn6d_espelho_$CARIMBO.txt" \
      || pare "o self-test da V-N6d falhou; nada foi instalado" "$LOGS/selftest_vn6d_espelho_$CARIMBO.txt"
    if [ -f "$LIMPAR" ] && [ "$(sha "$LIMPAR")" != "$SHA_LIMPAR" ]; then pare "ja existe um $LIMPAR diferente; nada foi instalado"; fi
    if [ -f "$VN6D" ] && [ "$(sha "$VN6D")" != "$SHA_VN6D" ]; then pare "ja existe um $VN6D diferente; nada foi instalado"; fi
    cp "$ENT/cd07b_limpar_v5.py" "$LIMPAR" && [ "$(sha "$LIMPAR")" = "$SHA_LIMPAR" ] || pare "a copia da limpeza v5 nao confere"
    cp "$ENT/cd07b_vn6d.py" "$VN6D" && [ "$(sha "$VN6D")" = "$SHA_VN6D" ] || pare "a copia da V-N6d nao confere"
    etapa "self-test da limpeza v5 (instalada)" "$LOGS/selftest_limpar_v5_$CARIMBO.txt" "$PY" -u "$LIMPAR" --root . --self-test
    grep -q "CD07b-LIMPEZA-V5-TESTE: APROVADO" "$LOGS/selftest_limpar_v5_$CARIMBO.txt" \
      || pare "o self-test da limpeza v5 instalada falhou" "$LOGS/selftest_limpar_v5_$CARIMBO.txt"
    etapa "self-test da V-N6d (instalada)" "$LOGS/selftest_vn6d_$CARIMBO.txt" "$PY" -u "$VN6D" --root . --self-test
    grep -q "CD07b-VN6D-TESTE: APROVADO" "$LOGS/selftest_vn6d_$CARIMBO.txt" \
      || pare "o self-test da V-N6d instalada falhou" "$LOGS/selftest_vn6d_$CARIMBO.txt"
    grep -h "TESTE: APROVADO" "$LOGS/selftest_limpar_v5_$CARIMBO.txt" "$LOGS/selftest_vn6d_$CARIMBO.txt"
    copiar_logs
    echo "INSTALACAO OK. Proximo passo: bash \"$ENT/rodar_cd07b_l3.sh\" limpar"
    ;;
  limpar)
    exige_instalado
    if [ -d "$V5" ]; then echo "A cd07b_textos_v5 ja existe ($V5):"; cat "$V5/cd07b_limpeza_resumo.txt"; exit 0; fi
    echo "Previa da limpeza 1.0.3 (nada e gravado). Ctrl+C interrompe sem gravar."
    com_barra "previa" "$LOGS/limpar_previa_$CARIMBO.txt" "$PY" -u "$LIMPAR" --root . --progresso "$PROG"; rc=$?
    echo; grep -v "^Para gravar" "$LOGS/limpar_previa_$CARIMBO.txt"
    [ $rc -eq 0 ] || pare "a previa parou (codigo $rc); nada foi gravado" "$LOGS/limpar_previa_$CARIMBO.txt"
    grep -q "^V-E2e: APROVADA" "$LOGS/limpar_previa_$CARIMBO.txt" || pare "a V-E2e nao foi aprovada na previa"
    copiar_logs
    echo
    confirma "Gravar a cd07b_textos_v5 (refaz tudo, com o mesmo tempo da previa)?" || { echo "Nada foi gravado."; exit 0; }
    com_barra "gravacao" "$LOGS/limpar_$CARIMBO.txt" "$PY" -u "$LIMPAR" --root . --progresso "$PROG" --write; rc=$?
    [ $rc -eq 0 ] || pare "a gravacao parou (codigo $rc); nada foi publicado" "$LOGS/limpar_$CARIMBO.txt"
    tail -n 1 "$LOGS/limpar_$CARIMBO.txt"
    copiar_espelho "$V5" "$BASE_ESP/cd07b_textos_v5" cd07b_textos_meta.csv cd07b_l3_por_fonte.csv cd07b_ve2e.csv \
      cd07b_p1a_cobertura_codigos.csv cd07b_limpeza_resumo.txt cd07b_textos_manifesto.json
    cp "$LOGS/limpar_$CARIMBO.txt" "$BASE_ESP/cd07b_textos_v5/"
    copiar_logs
    echo "Tabelas sem texto copiadas para o espelho: $BASE_ESP/cd07b_textos_v5 (o parquet e a lista das linhas removidas ficam so no WSL)"
    echo "Proximo passo: bash \"$ENT/rodar_cd07b_l3.sh\" sortear"
    ;;
  sortear)
    exige_instalado
    [ -d "$V5" ] || pare "a cd07b_textos_v5 ainda nao existe; rode antes 'limpar'."
    [ -d "$AMOSTRA" ] && { echo "A amostra ja foi sorteada ($AMOSTRA)."; abrir_pagina; exit 0; }
    etapa "previa do sorteio" "$LOGS/sortear_previa_$CARIMBO.txt" "$PY" -u "$VN6D" sortear --root . \
      || pare "a previa do sorteio falhou" "$LOGS/sortear_previa_$CARIMBO.txt"
    grep -v "^Para gravar" "$LOGS/sortear_previa_$CARIMBO.txt"
    echo
    confirma "Gravar a amostra e gerar a pagina da etapa 1?" || { echo "Nada foi gravado."; exit 0; }
    etapa "sorteio e pagina da etapa 1" "$LOGS/sortear_$CARIMBO.txt" "$PY" -u "$VN6D" sortear --root . --write \
      || pare "o sorteio falhou" "$LOGS/sortear_$CARIMBO.txt"
    tail -n 3 "$LOGS/sortear_$CARIMBO.txt"
    copiar_espelho "$AMOSTRA" "$BASE_ESP/cd07b_vn6d_amostra" cd07b_vn6d_amostra.csv cd07b_vn6d_alocacao.csv \
      cd07b_vn6d_amostra_manifesto.json
    cp "$LOGS/sortear_$CARIMBO.txt" "$BASE_ESP/cd07b_vn6d_amostra/"
    copiar_logs
    echo "Tabelas sem texto copiadas para o espelho: $BASE_ESP/cd07b_vn6d_amostra"
    abrir_pagina
    ;;
  abrir)
    abrir_pagina
    ;;
  avaliar)
    exige_instalado
    E=$(etapa_atual)
    case "$E" in
      final) echo "A V-N6d ja terminou:"; cat "$FINAL/cd07b_vn6d_resumo.txt"; exit 0 ;;
      sem_amostra) pare "a amostra ainda nao existe; rode antes 'sortear'." ;;
    esac
    ROT="${2:-}"
    if [ -z "$ROT" ]; then ROT=$(ls -t "$DOWNLOADS"/cd07b_vn6d_etapa"$E"_rotulos*.csv 2>/dev/null | head -n 1); fi
    [ -n "$ROT" ] && [ -f "$ROT" ] || pare "CSV de respostas da etapa $E nao encontrado em $DOWNLOADS (cd07b_vn6d_etapa${E}_rotulos*.csv)"
    echo "Etapa $E. Respostas: $ROT"
    mkdir -p "$LOGS/rotulos"; cp "$ROT" "$LOGS/rotulos/cd07b_vn6d_etapa${E}_rotulos_$CARIMBO.csv"
    ROT="$LOGS/rotulos/cd07b_vn6d_etapa${E}_rotulos_$CARIMBO.csv"
    "$PY" -u "$VN6D" avaliar --root . --etapa "$E" --rotulos "$ROT" > "$LOGS/avaliar${E}_previa_$CARIMBO.txt" 2>&1; rc=$?
    grep -v "^Para gravar" "$LOGS/avaliar${E}_previa_$CARIMBO.txt"
    [ $rc -eq 0 ] || pare "as respostas nao puderam ser avaliadas (veja acima); complete a pagina e baixe o CSV de novo"
    confirma "Gravar a etapa $E da V-N6d?" || { echo "Nada foi gravado."; exit 0; }
    if [ "$E" = 1 ]; then
      etapa "gravacao da etapa 1" "$LOGS/avaliar1_$CARIMBO.txt" "$PY" -u "$VN6D" avaliar --root . --etapa 1 --rotulos "$ROT" --write \
        || pare "a gravacao falhou" "$LOGS/avaliar1_$CARIMBO.txt"
      copiar_espelho "$ETAPA1" "$BASE_ESP/cd07b_vn6d_etapa1" cd07b_vn6d_etapa1_resultado.csv cd07b_vn6d_etapa1_por_fonte.csv \
        cd07b_vn6d_etapa1_resumo.txt cd07b_vn6d_etapa1_manifesto.json
    else
      etapa "gravacao da etapa 2" "$LOGS/avaliar2_$CARIMBO.txt" "$PY" -u "$VN6D" avaliar --root . --etapa 2 --rotulos "$ROT" --write \
        || pare "a gravacao falhou" "$LOGS/avaliar2_$CARIMBO.txt"
    fi
    if [ -d "$FINAL" ]; then
      copiar_espelho "$FINAL" "$BASE_ESP/cd07b_vn6d" cd07b_vn6d_resultado.csv cd07b_vn6d_por_fonte.csv cd07b_vn6d_resumo.txt \
        cd07b_vn6d_manifesto.json
      copiar_logs
      grep -E "^V-N6d:" "$FINAL/cd07b_vn6d_resumo.txt"
      echo "Tabelas sem texto copiadas para o espelho: $BASE_ESP/cd07b_vn6d (as observacoes ficam so no WSL)"
      echo "Me mande esta tela."
    else
      copiar_logs
      echo "Etapa 1: CONTINUAR. A pagina da etapa 2 (itens 031 a 060) foi gerada."
      abrir_pagina
    fi
    ;;
  *)
    sed -n 2,14p "$0"; exit 2
    ;;
esac
