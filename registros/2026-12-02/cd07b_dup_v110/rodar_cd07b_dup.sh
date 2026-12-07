#!/usr/bin/env bash
# CD07b, item S: quase duplicatas entre noticias (5-shingles, MinHash 128, LSH 32 x 4, Jaccard exato, so com o passado)
# (proposta_paralelo_vn3_copia_dup_v1.md, item S; "ok" do usuario em 01/12/2026, 10h18: S1 + S2a; pre-registro N5.3).
# Roteiro 1.0.1: entrada cd07b_textos_v5 e trava na V-N6d aprovada (proposta 103, item 6; "ok P1a, P2a e P3a" em 01/12,
# 18h42) e lote comparar (S3b; "ok S3b" em 01/12, 19h58).
# Roteiro 1.1.0 (cd07b_dup.py 1.1.0 e cd07b_casca.py 1.0.0; "ok S4b e S5" em 02/12/2026, 6h51; proposta
# claude/proposta_cd07b_dup_s4b_s5_v1.md): a auditoria S2a de 01/12 nao validou limiar. S4b: so pares entre fontes
# diferentes, com auditoria cega nova (semente 20261205, sem as paginas da S2a), em pastas proprias (_v2). S5: grupos de
# paginas iguais dentro de uma fonte, conferidos grupo a grupo; os "nao e noticia" saem do dataset de sentimento.
# Uso (no WSL), na ordem:
#   bash "<esta pasta>/rodar_cd07b_dup.sh" instalar        confere os sha256, self-tests, guarda a 1.0.0 em archive/ e
#                                                          instala scripts/cd07b_dup.py 1.1.0 e scripts/cd07b_casca.py
#   S4b:
#   bash "<esta pasta>/rodar_cd07b_dup.sh" calcular        previa com a barra (~1 a 2 min), SIM e gravacao (regra S4b)
#   bash "<esta pasta>/rodar_cd07b_dup.sh" sortear         previa, SIM, amostra da auditoria cega S4b e pagina
#   bash "<esta pasta>/rodar_cd07b_dup.sh" abrir           abre a pagina da S4b de novo
#   bash "<esta pasta>/rodar_cd07b_dup.sh" avaliar [csv]   previa, SIM e resultado gravado
#   S5 (independente da S4b; pode vir antes ou depois):
#   bash "<esta pasta>/rodar_cd07b_dup.sh" casca_preparar  resumo dos grupos, SIM, tabela e pagina de conferencia
#   bash "<esta pasta>/rodar_cd07b_dup.sh" casca_abrir     abre a pagina da S5 de novo
#   bash "<esta pasta>/rodar_cd07b_dup.sh" casca_avaliar [csv]  previa, SIM e resultado gravado
# Sem 'csv', o avaliar usa o cd07b_dup_s4b_rotulos*.csv (e o casca_avaliar, o cd07b_casca_rotulos*.csv) mais recente da
# pasta Downloads do Windows.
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
REGRA=entre_fontes     # S4b ("ok S4b e S5", 02/12, 6h51): so pares de fontes diferentes
SCRIPT=scripts/cd07b_dup.py
SHA_SCRIPT=$(awk '$2=="cd07b_dup.py"{print $1}' "$ENT/SHA256SUMS" 2>/dev/null)
SHA_100=35cbdab9c5bbd4fd4ca293fae8c15b6d990077205bc591b5d935e2d4ad0feca4   # cd07b_dup.py 1.0.0 (S2a), vai para archive/
CASCA=scripts/cd07b_casca.py
SHA_CASCA=$(awk '$2=="cd07b_casca.py"{print $1}' "$ENT/SHA256SUMS" 2>/dev/null)
S=data/text_corpus/staging
ENTRADA=$S/cd07b_textos_v5
VN6D=$S/cd07b_vn6d/cd07b_vn6d_resumo.txt
RES_S2A=data/text_corpus/registry/cd07b_dup_v1/cd07b_dup_resumo.txt
CALC=$S/cd07b_dup_calculo_v2
AUD=$S/cd07b_dup_auditoria_v2
SAIDA=data/text_corpus/registry/cd07b_dup_v2
CAND=$S/cd07b_casca_candidatos
SAIDA_CASCA=data/text_corpus/registry/cd07b_casca_v1
DEST_CALC="$(dirname "$ENT")/cd07b_dup_calculo_s4b"
DEST_AUD="$(dirname "$ENT")/cd07b_dup_auditoria_s4b"
DEST_SAIDA="$(dirname "$ENT")/cd07b_dup_s4b"
DEST_CAND="$(dirname "$ENT")/cd07b_casca_candidatos"
DEST_CASCA="$(dirname "$ENT")/cd07b_casca"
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
  [ -n "$SHA_CASCA" ] && [ "$(sha "$CASCA")" = "$SHA_CASCA" ] || pare "o $CASCA instalado nao e o desta pasta; rode antes 'instalar'."
}
espelho() {  # espelho <origem> <destino> <arquivos...>: tabelas sem texto, com SHA256SUMS_wsl.txt
  local o="$1" d="$2"; shift 2
  mkdir -p "$d"
  for f in "$@"; do cp "$o/$f" "$d/" || pare "nao consegui copiar $o/$f para o espelho"; done
  ( cd "$d" && sha256sum -- $(ls | grep -v '^SHA256SUMS_wsl.txt$') ) > "$LOGS/sums.tmp" && mv "$LOGS/sums.tmp" "$d/SHA256SUMS_wsl.txt"
}
abrir_pagina() {
  local pag="${1:-$AUD/cd07b_dup_pagina.html}" depois="${2:-avaliar}"
  [ -f "$pag" ] || pare "a pagina ainda nao existe; rode antes '$( [ "$depois" = avaliar ] && echo sortear || echo casca_preparar )'."
  local win; win=$(wslpath -w "$PROJ/$pag" 2>/dev/null || echo "$PROJ/$pag")
  if [ -z "${DUP_SEM_ABRIR:-}" ] && command -v explorer.exe >/dev/null 2>&1; then explorer.exe "$win" >/dev/null 2>&1 || true; fi
  echo "Pagina: $win"
  echo "Se ela nao abriu sozinha, cole esse endereco na barra do navegador (Edge ou Chrome)."
  echo "No fim, use 'Baixar respostas (CSV)' e rode: bash \"$ENT/rodar_cd07b_dup.sh\" $depois"
}

case "$MODO" in
  instalar)
    echo "Duplicatas (S4b) e paginas-casca (S5): instalacao do cd07b_dup.py 1.1.0 e do cd07b_casca.py (nada e gravado em data/)"
    ( cd "$ENT" && sha256sum -c --quiet SHA256SUMS ) > "$LOGS/instalar_sha_$CARIMBO.txt" 2>&1 \
      || pare "os sha256 da pasta do espelho nao conferem" "$LOGS/instalar_sha_$CARIMBO.txt"
    [ -f "$ENTRADA/cd07b_textos_meta.csv" ] || pare "a $ENTRADA nao foi encontrada"
    "$PY" -c "import sys, numpy, pandas, pyarrow; print('python', sys.version.split()[0], '| numpy', numpy.__version__, '| pandas', pandas.__version__, '| pyarrow', pyarrow.__version__)" \
      || pare "faltam pacotes no .venv_gilberto"
    etapa "self-test das duplicatas (copia do espelho; ~15 s)" "$LOGS/selftest_espelho_$CARIMBO.txt" "$PY" -u "$ENT/cd07b_dup.py" --self-test
    grep -q "CD07b-DUP-TESTE: APROVADO" "$LOGS/selftest_espelho_$CARIMBO.txt" \
      || pare "o self-test falhou; nada foi instalado" "$LOGS/selftest_espelho_$CARIMBO.txt"
    etapa "self-test das paginas-casca (copia do espelho)" "$LOGS/selftest_casca_espelho_$CARIMBO.txt" "$PY" -u "$ENT/cd07b_casca.py" --self-test
    grep -q "CD07b-CASCA-TESTE: APROVADO" "$LOGS/selftest_casca_espelho_$CARIMBO.txt" \
      || pare "o self-test das paginas-casca falhou; nada foi instalado" "$LOGS/selftest_casca_espelho_$CARIMBO.txt"
    if [ -f "$CASCA" ] && [ "$(sha "$CASCA")" != "$SHA_CASCA" ]; then pare "ja existe um $CASCA diferente; nada foi instalado"; fi
    if [ -f "$SCRIPT" ] && [ "$(sha "$SCRIPT")" != "$SHA_SCRIPT" ]; then
      [ "$(sha "$SCRIPT")" = "$SHA_100" ] || pare "ja existe um $SCRIPT diferente (nem a 1.0.0 nem a 1.1.0); nada foi instalado"
      ARQ=archive/CD07b_DUP_R100_$(date +%Y%m%d)
      [ -e "$ARQ/cd07b_dup.py" ] && ARQ="${ARQ}_$CARIMBO"
      mkdir -p "$ARQ" && cp "$SCRIPT" "$ARQ/cd07b_dup.py" && [ "$(sha "$ARQ/cd07b_dup.py")" = "$SHA_100" ] \
        || pare "nao consegui guardar a 1.0.0 em $ARQ; nada foi instalado"
      echo "cd07b_dup.py 1.0.0 guardado em $ARQ"
    fi
    mkdir -p "$(dirname "$SCRIPT")"
    cp "$ENT/cd07b_dup.py" "$SCRIPT" && [ "$(sha "$SCRIPT")" = "$SHA_SCRIPT" ] || pare "a copia do script nao confere"
    cp "$ENT/cd07b_casca.py" "$CASCA" && [ "$(sha "$CASCA")" = "$SHA_CASCA" ] || pare "a copia do cd07b_casca.py nao confere"
    etapa "self-test das duplicatas (instalado)" "$LOGS/selftest_$CARIMBO.txt" "$PY" -u "$SCRIPT" --self-test
    grep -q "CD07b-DUP-TESTE: APROVADO" "$LOGS/selftest_$CARIMBO.txt" || pare "o self-test do instalado falhou" "$LOGS/selftest_$CARIMBO.txt"
    etapa "self-test das paginas-casca (instalado)" "$LOGS/selftest_casca_$CARIMBO.txt" "$PY" -u "$CASCA" --self-test
    grep -q "CD07b-CASCA-TESTE: APROVADO" "$LOGS/selftest_casca_$CARIMBO.txt" || pare "o self-test do cd07b_casca.py instalado falhou" "$LOGS/selftest_casca_$CARIMBO.txt"
    grep -h "TESTE: APROVADO" "$LOGS/selftest_$CARIMBO.txt" "$LOGS/selftest_casca_$CARIMBO.txt"
    copiar_logs
    echo "INSTALACAO OK. Proximos passos: bash \"$ENT/rodar_cd07b_dup.sh\" calcular   (S4b)"
    echo "                                bash \"$ENT/rodar_cd07b_dup.sh\" casca_preparar   (S5)"
    ;;
  calcular)
    exige_instalado
    [ -d "$CALC" ] && { echo "O calculo ja foi gravado ($CALC):"; cat "$CALC/cd07b_dup_resumo.txt"; exit 0; }
    [ -f "$VN6D" ] || pare "a V-N6d ainda nao foi gravada; as duplicatas rodam sobre o texto validado (o texto muda os shingles)."
    grep -q "^V-N6d: APROVADA" "$VN6D" || pare "a V-N6d nao foi aprovada; as duplicatas esperam a validacao da limpeza."
    [ -f "$RES_S2A" ] && grep -q "NENHUM LIMIAR VALIDADO" "$RES_S2A" \
      || pare "o resultado da S2a (sem limiar validado) nao foi encontrado em $RES_S2A; a S4b vem depois dele."
    etapa_barra "previa" "$LOGS/calcular_previa_$CARIMBO.txt" "$PY" -u "$SCRIPT" calcular --root . --entrada "$ENTRADA" --lote "$LOTE" --regra "$REGRA"
    rc=$?
    grep -v "^Para gravar" "$LOGS/calcular_previa_$CARIMBO.txt"
    [ $rc -eq 0 ] || pare "a previa parou (codigo $rc); nada foi gravado" "$LOGS/calcular_previa_$CARIMBO.txt"
    confirma "Gravar o calculo?" || { echo "Nada foi gravado."; exit 0; }
    etapa_barra "gravacao" "$LOGS/calcular_$CARIMBO.txt" "$PY" -u "$SCRIPT" calcular --root . --entrada "$ENTRADA" --lote "$LOTE" --regra "$REGRA" --write \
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
    etapa "previa do sorteio" "$LOGS/sortear_previa_$CARIMBO.txt" "$PY" -u "$SCRIPT" sortear --root . --regra "$REGRA" \
      || pare "a previa do sorteio falhou" "$LOGS/sortear_previa_$CARIMBO.txt"
    grep -v "^Para gravar" "$LOGS/sortear_previa_$CARIMBO.txt"
    confirma "Gravar a amostra e a pagina da auditoria?" || { echo "Nada foi gravado."; exit 0; }
    etapa "sorteio e pagina" "$LOGS/sortear_$CARIMBO.txt" "$PY" -u "$SCRIPT" sortear --root . --regra "$REGRA" --write \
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
    if [ -z "$ROT" ]; then ROT=$(ls -t "$DOWNLOADS"/cd07b_dup_s4b_rotulos*.csv 2>/dev/null | head -n 1); fi
    [ -n "$ROT" ] && [ -f "$ROT" ] || pare "CSV de respostas nao encontrado em $DOWNLOADS (cd07b_dup_s4b_rotulos*.csv)"
    echo "Respostas: $ROT (sha256 $(sha "$ROT" | cut -c1-12))"
    mkdir -p "$LOGS/rotulos"; cp "$ROT" "$LOGS/rotulos/cd07b_dup_s4b_rotulos_$CARIMBO.csv"; ROT="$LOGS/rotulos/cd07b_dup_s4b_rotulos_$CARIMBO.csv"
    "$PY" -u "$SCRIPT" avaliar --root . --regra "$REGRA" --rotulos "$ROT" > "$LOGS/avaliar_previa_$CARIMBO.txt" 2>&1; rc=$?
    grep -v "^Para gravar" "$LOGS/avaliar_previa_$CARIMBO.txt"
    [ $rc -eq 0 ] || pare "as respostas nao puderam ser avaliadas (veja acima); complete a pagina e baixe o CSV de novo"
    confirma "Gravar o resultado da auditoria?" || { echo "Nada foi gravado."; exit 0; }
    "$PY" -u "$SCRIPT" avaliar --root . --regra "$REGRA" --rotulos "$ROT" --write > "$LOGS/avaliar_$CARIMBO.txt" 2>&1 \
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
  casca_preparar)
    exige_instalado
    [ -d "$CAND" ] && { echo "Os grupos ja foram preparados ($CAND):"; cat "$CAND/cd07b_casca_resumo.txt"; abrir_pagina "$CAND/cd07b_casca_pagina.html" casca_avaliar; exit 0; }
    etapa "previa dos grupos" "$LOGS/casca_previa_$CARIMBO.txt" "$PY" -u "$CASCA" preparar --root . \
      || pare "a previa dos grupos falhou" "$LOGS/casca_previa_$CARIMBO.txt"
    grep -v "^Para gravar" "$LOGS/casca_previa_$CARIMBO.txt"
    grep -q "^Nenhum grupo" "$LOGS/casca_previa_$CARIMBO.txt" && { echo "Nada a conferir."; exit 0; }
    confirma "Gravar a tabela dos grupos e a pagina de conferencia?" || { echo "Nada foi gravado."; exit 0; }
    etapa "tabela e pagina" "$LOGS/casca_$CARIMBO.txt" "$PY" -u "$CASCA" preparar --root . --write \
      || pare "a preparacao falhou" "$LOGS/casca_$CARIMBO.txt"
    tail -n 1 "$LOGS/casca_$CARIMBO.txt"
    espelho "$CAND" "$DEST_CAND" cd07b_casca_grupos.csv cd07b_casca_resumo.txt cd07b_casca_candidatos_manifesto.json
    cp "$LOGS/casca_$CARIMBO.txt" "$DEST_CAND/"
    copiar_logs
    echo "Tabela dos grupos (enderecos e tamanhos, sem texto) copiada para o espelho: $DEST_CAND"
    abrir_pagina "$CAND/cd07b_casca_pagina.html" casca_avaliar
    ;;
  casca_abrir)
    abrir_pagina "$CAND/cd07b_casca_pagina.html" casca_avaliar
    ;;
  casca_avaliar)
    exige_instalado
    [ -d "$SAIDA_CASCA" ] && { echo "A conferencia ja foi gravada ($SAIDA_CASCA):"; cat "$SAIDA_CASCA/cd07b_casca_resumo.txt"; exit 0; }
    ROT="${2:-}"
    if [ -z "$ROT" ]; then ROT=$(ls -t "$DOWNLOADS"/cd07b_casca_rotulos*.csv 2>/dev/null | head -n 1); fi
    [ -n "$ROT" ] && [ -f "$ROT" ] || pare "CSV de respostas nao encontrado em $DOWNLOADS (cd07b_casca_rotulos*.csv)"
    echo "Respostas: $ROT (sha256 $(sha "$ROT" | cut -c1-12))"
    mkdir -p "$LOGS/rotulos"; cp "$ROT" "$LOGS/rotulos/cd07b_casca_rotulos_$CARIMBO.csv"; ROT="$LOGS/rotulos/cd07b_casca_rotulos_$CARIMBO.csv"
    "$PY" -u "$CASCA" avaliar --root . --rotulos "$ROT" > "$LOGS/casca_avaliar_previa_$CARIMBO.txt" 2>&1; rc=$?
    grep -v "^Para gravar" "$LOGS/casca_avaliar_previa_$CARIMBO.txt"
    [ $rc -eq 0 ] || pare "as respostas nao puderam ser avaliadas (veja acima); complete a pagina e baixe o CSV de novo"
    confirma "Gravar o resultado da conferencia?" || { echo "Nada foi gravado."; exit 0; }
    "$PY" -u "$CASCA" avaliar --root . --rotulos "$ROT" --write > "$LOGS/casca_avaliar_$CARIMBO.txt" 2>&1 \
      || pare "a gravacao falhou" "$LOGS/casca_avaliar_$CARIMBO.txt"
    tail -n 1 "$LOGS/casca_avaliar_$CARIMBO.txt"
    espelho "$SAIDA_CASCA" "$DEST_CASCA" cd07b_casca_paginas.csv cd07b_casca_respostas.csv cd07b_casca_resumo.txt cd07b_casca_manifesto.json
    cp "$LOGS/casca_avaliar_$CARIMBO.txt" "$DEST_CASCA/"
    copiar_logs
    echo "Resultado (sem texto e sem as observacoes) copiado para o espelho: $DEST_CASCA"
    echo "Me mande esta tela."
    ;;
  *)
    sed -n 2,26p "$0"; exit 2
    ;;
esac
