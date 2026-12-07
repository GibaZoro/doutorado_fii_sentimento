#!/usr/bin/env bash
# CD07b, item S: quase duplicatas entre noticias (5-shingles, MinHash 128, LSH 32 x 4, Jaccard exato, so com o passado)
# (proposta_paralelo_vn3_copia_dup_v1.md, item S; "ok" do usuario em 01/12/2026, 10h18: S1 + S2a; pre-registro N5.3).
# Roteiro 1.0.1 (script 1.0.0 sem mudanca): entrada cd07b_textos_v5 e trava na V-N6d aprovada (proposta 103, item 6;
# "ok P1a, P2a e P3a" em 01/12, 18h42) e lote comparar (S3b; "ok S3b" em 01/12, 19h58).
# Uso (no WSL), na ordem, DEPOIS da V-N6d gravada e aprovada:
#   bash "<esta pasta>/rodar_cd07b_dup.sh" instalar     confere os sha256, self-test e instala scripts/cd07b_dup.py
#   bash "<esta pasta>/rodar_cd07b_dup.sh" calcular     previa com a barra (~2 a 4 min), confirmacao (SIM) e gravacao
#   bash "<esta pasta>/rodar_cd07b_dup.sh" sortear      previa, confirmacao (SIM), amostra da auditoria cega e pagina
#   bash "<esta pasta>/rodar_cd07b_dup.sh" abrir        abre a pagina de novo (as respostas ficam no navegador)
#   bash "<esta pasta>/rodar_cd07b_dup.sh" avaliar [csv] previa, confirmacao (SIM) e resultado gravado
# Sem 'csv', o avaliar usa o cd07b_dup_rotulos*.csv mais recente da pasta Downloads do Windows.
# D2: textos, titulos, a pagina e a chave da auditoria (Jaccard e faixa de cada par) ficam so no WSL; o espelho recebe
# so URL, fonte, datas, contagens e marcas. A chave so vai ao espelho depois do 'avaliar' (respostas com faixa).
set -u

MODO="${1:-}"
ENT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJ="${DUP_PROJ:-$HOME/projetos/Doutorado_Gilberto}"   # DUP_*: so para o ensaio do roteiro
cd "$PROJ" 2>/dev/null || { echo "PARE: pasta do projeto nao encontrada: $PROJ"; exit 1; }
if [ -n "${DUP_PY:-}" ]; then PY="$DUP_PY"; else
  [ -f .venv_gilberto/bin/activate ] || { echo "PARE: .venv_gilberto nao encontrado"; exit 1; }
  set +u; source .venv_gilberto/bin/activate; set -u; PY=python
fi
LOTE=comparar          # S3b ("ok S3b", 01/12, 19h58): as paginas do mesmo instante tambem sao comparadas
SCRIPT=scripts/cd07b_dup.py
SHA_SCRIPT=$(awk '$2=="cd07b_dup.py"{print $1}' "$ENT/SHA256SUMS" 2>/dev/null)
S=data/text_corpus/staging
ENTRADA=$S/cd07b_textos_v5
VN6D=$S/cd07b_vn6d/cd07b_vn6d_resumo.txt
CALC=$S/cd07b_dup_calculo_v1
AUD=$S/cd07b_dup_auditoria
SAIDA=data/text_corpus/registry/cd07b_dup_v1
DEST_CALC="$(dirname "$ENT")/cd07b_dup_calculo"
DEST_AUD="$(dirname "$ENT")/cd07b_dup_auditoria"
DEST_SAIDA="$(dirname "$ENT")/cd07b_dup"
DOWNLOADS="${DUP_DOWNLOADS:-${ENT%%/Documents/*}/Downloads}"
LOGS=logs/cd07b_dup
PROG=$LOGS/progresso.json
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
  if [ -n "${DUP_SIM:-}" ]; then r="$DUP_SIM"; else read -r -p "$1 Digite SIM para continuar: " r; fi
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
linha_barra() {
  "$PY" - "$PROG" "$1" <<'PY' 2>/dev/null
import json, sys, time
gi = "|/-\\"[int(time.time() * 5) % 4]
try:
    d = json.load(open(sys.argv[1], encoding="utf-8"))
except (OSError, ValueError):
    print(f"[{'.' * 20}]   0%  {sys.argv[2]}: lendo a entrada {gi}"); raise SystemExit
p = int(d.get("porcentagem", 0)); n = p * 20 // 100
eta = d.get("eta_s")
resto = "  concluido" if d.get("terminado") else (f"  {gi}" if eta is None else ("  falta <1 min" if eta < 60 else f"  faltam ~{eta / 60:.0f} min"))
dec = d.get("decorrido_s", 0)
print(f"[{'#' * n}{'.' * (20 - n)}] {p:3d}%  {sys.argv[2]}: fase {d.get('fase_n')} de {d.get('fases')} ({d.get('fase')})  "
      f"{int(dec // 60)}:{int(dec % 60):02d}{resto}")
PY
}
etapa_barra() {   # barra unica com a porcentagem, atualizada no lugar
  local titulo="$1" log="$2"; shift 2
  rm -f "$PROG"
  "$@" --progresso "$PROG" > "$log" 2>&1 < /dev/null &
  local pid=$! L
  trap 'kill -TERM $pid 2>/dev/null' INT TERM
  while kill -0 "$pid" 2>/dev/null; do
    L=$(linha_barra "$titulo") && printf '\r%s\033[K' "$L"
    sleep 0.5
  done
  wait "$pid"; local rc=$?
  trap - INT TERM
  L=$(linha_barra "$titulo") && printf '\r%s\033[K\n' "$L"
  [ $rc -eq 0 ] || printf '[ERRO] %s\n' "$titulo"
  return $rc
}
exige_instalado() {
  [ -n "$SHA_SCRIPT" ] && [ "$(sha "$SCRIPT")" = "$SHA_SCRIPT" ] || pare "o $SCRIPT instalado nao e o desta pasta; rode antes 'instalar'."
}
espelho() {  # espelho <origem> <destino> <arquivos...>: tabelas sem texto, com SHA256SUMS_wsl.txt
  local o="$1" d="$2"; shift 2
  mkdir -p "$d"
  for f in "$@"; do cp "$o/$f" "$d/" || pare "nao consegui copiar $o/$f para o espelho"; done
  ( cd "$d" && sha256sum -- $(ls | grep -v '^SHA256SUMS_wsl.txt$') ) > "$LOGS/sums.tmp" && mv "$LOGS/sums.tmp" "$d/SHA256SUMS_wsl.txt"
}
abrir_pagina() {
  local pag="$AUD/cd07b_dup_pagina.html"
  [ -f "$pag" ] || pare "a pagina ainda nao existe; rode antes 'sortear'."
  local win; win=$(wslpath -w "$PROJ/$pag" 2>/dev/null || echo "$PROJ/$pag")
  if [ -z "${DUP_SEM_ABRIR:-}" ] && command -v explorer.exe >/dev/null 2>&1; then explorer.exe "$win" >/dev/null 2>&1 || true; fi
  echo "Pagina: $win"
  echo "Se ela nao abriu sozinha, cole esse endereco na barra do navegador (Edge ou Chrome)."
  echo "No fim, use 'Baixar respostas (CSV)' e rode: bash \"$ENT/rodar_cd07b_dup.sh\" avaliar"
}

case "$MODO" in
  instalar)
    echo "Duplicatas (S): instalacao do cd07b_dup.py (nada e gravado em data/)"
    ( cd "$ENT" && sha256sum -c --quiet SHA256SUMS ) > "$LOGS/instalar_sha_$CARIMBO.txt" 2>&1 \
      || pare "os sha256 da pasta do espelho nao conferem" "$LOGS/instalar_sha_$CARIMBO.txt"
    [ -f "$ENTRADA/cd07b_textos_meta.csv" ] || pare "a $ENTRADA nao foi encontrada"
    "$PY" -c "import sys, numpy, pandas, pyarrow; print('python', sys.version.split()[0], '| numpy', numpy.__version__, '| pandas', pandas.__version__, '| pyarrow', pyarrow.__version__)" \
      || pare "faltam pacotes no .venv_gilberto"
    etapa "self-test (copia do espelho; ~15 s)" "$LOGS/selftest_espelho_$CARIMBO.txt" "$PY" -u "$ENT/cd07b_dup.py" --self-test
    grep -q "CD07b-DUP-TESTE: APROVADO" "$LOGS/selftest_espelho_$CARIMBO.txt" \
      || pare "o self-test falhou; nada foi instalado" "$LOGS/selftest_espelho_$CARIMBO.txt"
    if [ -f "$SCRIPT" ] && [ "$(sha "$SCRIPT")" != "$SHA_SCRIPT" ]; then pare "ja existe um $SCRIPT diferente; nada foi instalado"; fi
    mkdir -p "$(dirname "$SCRIPT")"
    cp "$ENT/cd07b_dup.py" "$SCRIPT" && [ "$(sha "$SCRIPT")" = "$SHA_SCRIPT" ] || pare "a copia do script nao confere"
    etapa "self-test (instalado)" "$LOGS/selftest_$CARIMBO.txt" "$PY" -u "$SCRIPT" --self-test
    grep -q "CD07b-DUP-TESTE: APROVADO" "$LOGS/selftest_$CARIMBO.txt" || pare "o self-test do instalado falhou" "$LOGS/selftest_$CARIMBO.txt"
    grep -h "TESTE: APROVADO" "$LOGS/selftest_$CARIMBO.txt"
    copiar_logs
    echo "INSTALACAO OK. Proximo passo: bash \"$ENT/rodar_cd07b_dup.sh\" calcular"
    ;;
  calcular)
    exige_instalado
    [ -d "$CALC" ] && { echo "O calculo ja foi gravado ($CALC):"; cat "$CALC/cd07b_dup_resumo.txt"; exit 0; }
    [ -f "$VN6D" ] || pare "a V-N6d ainda nao foi gravada; as duplicatas rodam sobre o texto validado (o texto muda os shingles)."
    grep -q "^V-N6d: APROVADA" "$VN6D" || pare "a V-N6d nao foi aprovada; as duplicatas esperam a validacao da limpeza."
    etapa_barra "previa" "$LOGS/calcular_previa_$CARIMBO.txt" "$PY" -u "$SCRIPT" calcular --root . --entrada "$ENTRADA" --lote "$LOTE"
    rc=$?
    grep -v "^Para gravar" "$LOGS/calcular_previa_$CARIMBO.txt"
    [ $rc -eq 0 ] || pare "a previa parou (codigo $rc); nada foi gravado" "$LOGS/calcular_previa_$CARIMBO.txt"
    confirma "Gravar o calculo?" || { echo "Nada foi gravado."; exit 0; }
    etapa_barra "gravacao" "$LOGS/calcular_$CARIMBO.txt" "$PY" -u "$SCRIPT" calcular --root . --entrada "$ENTRADA" --lote "$LOTE" --write \
      || pare "a gravacao falhou" "$LOGS/calcular_$CARIMBO.txt"
    tail -n 1 "$LOGS/calcular_$CARIMBO.txt"
    espelho "$CALC" "$DEST_CALC" cd07b_dup_paginas.csv cd07b_dup_pares.csv cd07b_dup_resumo.txt cd07b_dup_calculo_manifesto.json
    cp "$LOGS/calcular_$CARIMBO.txt" "$DEST_CALC/"
    copiar_logs
    echo "Tabelas sem texto copiadas para o espelho: $DEST_CALC"
    echo "Proximo passo: bash \"$ENT/rodar_cd07b_dup.sh\" sortear"
    echo "Me mande esta tela."
    ;;
  sortear)
    exige_instalado
    [ -d "$AUD" ] && { echo "A amostra da auditoria ja foi sorteada ($AUD)."; abrir_pagina; exit 0; }
    [ -d "$CALC" ] || pare "o calculo ainda nao foi gravado; rode antes 'calcular'."
    etapa "previa do sorteio" "$LOGS/sortear_previa_$CARIMBO.txt" "$PY" -u "$SCRIPT" sortear --root . \
      || pare "a previa do sorteio falhou" "$LOGS/sortear_previa_$CARIMBO.txt"
    grep -v "^Para gravar" "$LOGS/sortear_previa_$CARIMBO.txt"
    confirma "Gravar a amostra e a pagina da auditoria?" || { echo "Nada foi gravado."; exit 0; }
    etapa "sorteio e pagina" "$LOGS/sortear_$CARIMBO.txt" "$PY" -u "$SCRIPT" sortear --root . --write \
      || pare "o sorteio falhou" "$LOGS/sortear_$CARIMBO.txt"
    tail -n 1 "$LOGS/sortear_$CARIMBO.txt"
    espelho "$AUD" "$DEST_AUD" cd07b_dup_auditoria.csv cd07b_dup_auditoria_manifesto.json
    cp "$LOGS/sortear_$CARIMBO.txt" "$DEST_AUD/"
    copiar_logs
    echo "Amostra (so os enderecos de cada par, sem semelhanca nem faixa) copiada para o espelho: $DEST_AUD"
    abrir_pagina
    ;;
  abrir)
    abrir_pagina
    ;;
  avaliar)
    exige_instalado
    [ -d "$SAIDA" ] && { echo "A auditoria ja foi gravada ($SAIDA):"; cat "$SAIDA/cd07b_dup_resumo.txt"; exit 0; }
    ROT="${2:-}"
    if [ -z "$ROT" ]; then ROT=$(ls -t "$DOWNLOADS"/cd07b_dup_rotulos*.csv 2>/dev/null | head -n 1); fi
    [ -n "$ROT" ] && [ -f "$ROT" ] || pare "CSV de respostas nao encontrado em $DOWNLOADS (cd07b_dup_rotulos*.csv)"
    echo "Respostas: $ROT"
    mkdir -p "$LOGS/rotulos"; cp "$ROT" "$LOGS/rotulos/cd07b_dup_rotulos_$CARIMBO.csv"; ROT="$LOGS/rotulos/cd07b_dup_rotulos_$CARIMBO.csv"
    "$PY" -u "$SCRIPT" avaliar --root . --rotulos "$ROT" > "$LOGS/avaliar_previa_$CARIMBO.txt" 2>&1; rc=$?
    grep -v "^Para gravar" "$LOGS/avaliar_previa_$CARIMBO.txt"
    [ $rc -eq 0 ] || pare "as respostas nao puderam ser avaliadas (veja acima); complete a pagina e baixe o CSV de novo"
    confirma "Gravar o resultado da auditoria?" || { echo "Nada foi gravado."; exit 0; }
    "$PY" -u "$SCRIPT" avaliar --root . --rotulos "$ROT" --write > "$LOGS/avaliar_$CARIMBO.txt" 2>&1 \
      || pare "a gravacao falhou" "$LOGS/avaliar_$CARIMBO.txt"
    tail -n 1 "$LOGS/avaliar_$CARIMBO.txt"
    ARQS="cd07b_dup_auditoria_resultado.csv cd07b_dup_auditoria_respostas.csv cd07b_dup_resumo.txt cd07b_dup_manifesto.json"
    [ -f "$SAIDA/cd07b_dup_marcas.csv" ] && ARQS="$ARQS cd07b_dup_marcas.csv"
    espelho "$SAIDA" "$DEST_SAIDA" $ARQS
    cp "$LOGS/avaliar_$CARIMBO.txt" "$DEST_SAIDA/"
    copiar_logs
    echo "Resultado (sem texto e sem as observacoes) copiado para o espelho: $DEST_SAIDA"
    echo "Me mande esta tela."
    ;;
  *)
    sed -n 2,13p "$0"; exit 2
    ;;
esac
