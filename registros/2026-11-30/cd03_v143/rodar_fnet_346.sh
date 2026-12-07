#!/usr/bin/env bash
# FNET, escala para os 346 FIIs: CD03 revisao 1.4.3 ("ok" em 29/11/2026, 10h47: J1a, J2a e J3a;
# proposta_fnet_escala_346_v1.md; "ok" em 29/11/2026, 18h23: K1a, R2 como no texto aprovado).
# 1.4.2: so corrige o nome da pasta do arquivo no 'aprovar' (duas aprovacoes no mesmo segundo).
# 1.4.3: a conferencia do registro no 'identidades' aceita as decisoes manuais de pares R3 (K2a, 30/11/2026);
#        as decisoes anteriores a regra (KISU11 e TRXF11) e as de pares R1/R2 continuam precisando coincidir.
# Roda num terminal separado do das noticias.
#
# Uso (no WSL), na ordem:
#   bash "<esta pasta>/rodar_fnet_346.sh" instalar      confere os sha256, self-test, guarda a versao instalada
#                                                       (1.4.2, 1.4.0 ou v1.3) em archive/ e instala a 1.4.3
#   bash "<esta pasta>/rodar_fnet_346.sh" identidades   sem rede, minutos: CNPJs dos 346 e regra J1a (so redige)
#   bash "<esta pasta>/rodar_fnet_346.sh" coletar       em segundo plano: metadados, identidades com a evidencia
#                                                       do FNET e documentos (~20 h), com a barra de progresso
#   bash "<esta pasta>/rodar_fnet_346.sh" aprovar <CSV> registra as decisoes de identidade que voce aprovou
#   bash "<esta pasta>/rodar_fnet_346.sh" publicar      publica data/text_corpus/registry/cd03_v2
#   bash "<esta pasta>/rodar_fnet_346.sh" parar         pede a coleta que pare depois do documento em curso
#
# coletar: Ctrl+C ou fechar o terminal fecha so a barra; a coleta continua. Rodar de novo volta a mostrar a barra
# ou, se a coleta ja terminou ou parou, retoma o que falta.
set -u

MODO="${1:-}"
ENT="$(cd "$(dirname "$0")" && pwd)"                         # pasta da entrega, no espelho
PROJ="${CD03_PROJ:-$HOME/projetos/Doutorado_Gilberto}"       # CD03_*: so para o teste do roteiro
cd "$PROJ" 2>/dev/null || { echo "PARE: pasta do projeto nao encontrada: $PROJ"; exit 1; }
if [ -n "${CD03_PY:-}" ]; then
  PY="$CD03_PY"
else
  [ -f .venv_gilberto/bin/activate ] || { echo "PARE: .venv_gilberto nao encontrado"; exit 1; }
  set +u; source .venv_gilberto/bin/activate; set -u
  PY=python
fi

SCRIPT=scripts/cd03_coletar_documentos_fnet.py
SHA_V13="${CD03_SHA_V13:-937a9fdba50be82b50b1270679b3a36a94ba6103804579d8f8e1ea99e7a029f9}"
SHA_140="${CD03_SHA_140:-90893986ea55117654d019186051323d14d4779dff2c7d98c7d9b554882ac98f}"
SHA_142="${CD03_SHA_142:-39bdb0d973d403043ed31778353ce912408051f0dab67a6e89aeec60f6909338}"
SHA_NOVA=$(awk '$2=="cd03_coletar_documentos_fnet.py"{print $1}' "$ENT/SHA256SUMS" 2>/dev/null)
OK_SELFTEST="${CD03_OK:-CD03-TESTE: APROVADO (v1.4: 14 grupos da v1.3 + 13 grupos novos}"
ARQ_V13=archive/CD03_V13_20261129
ARQ_140=archive/CD03_V140_20261129
ARQ_142=archive/CD03_V142_20261130
LOGS=logs/cd03_346
PROG=$LOGS/progresso.json
LOCK=$LOGS/coleta.lock
ESTADO=$LOGS/coleta_estado.txt
IDENT=data/text_corpus/registry/cd03_v2_identidades
DISCO_EXTRA="${CD03_DISCO_EXTRA:-/mnt/c}"
MIN_GIB="${CD03_MIN_GIB:-80}"
APROVADOR="${CD03_APROVADOR:-Gilberto de Melo Júnior}"
COMUM=(--universo cd01)
mkdir -p "$LOGS"
CARIMBO=$(date +%Y%m%d_%H%M%S)

# ---------------------------------------------------------------- barra de progresso (uma linha, no lugar)
FEITOS=0; TOTAL=1; T0=$(date +%s)
desenha() {  # desenha <texto> <giro>
  local largura=20 n pct cheio vazio t txt
  n=$(( FEITOS * largura / TOTAL )); pct=$(( FEITOS * 100 / TOTAL ))
  printf -v cheio '%*s' "$n" ''; printf -v vazio '%*s' $(( largura - n )) ''
  t=$(( $(date +%s) - T0 ))
  txt=$1; [ "${#txt}" -gt 38 ] && txt="${txt:0:37}~"
  printf '\r[%s%s] %3d%%  %-38s %s %d:%02d\033[K' "${cheio// /#}" "${vazio// /.}" "$pct" "$txt" "$2" $(( t / 60 )) $(( t % 60 ))
}
etapa() {  # etapa <texto> <log> <comando...>
  local texto=$1 log=$2; shift 2
  "$@" > "$log" 2>&1 < /dev/null &
  local pid=$! i=0 g='|/-\'
  while kill -0 "$pid" 2>/dev/null; do desenha "$texto" "${g:i++%4:1}"; sleep 0.2; done
  wait "$pid"; local rc=$?
  FEITOS=$(( FEITOS + 1 )); desenha "$texto" " "
  return $rc
}
copiar_logs() { mkdir -p "$ENT/logs" 2>/dev/null && cp "$LOGS"/*.txt "$ENT/logs/" 2>/dev/null; return 0; }
pare() {
  printf '\n\nPARE: %s\n' "$1"
  if [ -n "${2:-}" ] && [ -f "$2" ]; then echo "--- ultimas linhas de $2 ---"; tail -n 25 "$2"; fi
  echo "Me mande esta tela."; copiar_logs; exit 1
}
sha() { sha256sum "$1" 2>/dev/null | cut -d' ' -f1; }
exige_nova() { [ "$(sha "$SCRIPT")" = "$SHA_NOVA" ] || { echo "PARE: o CD03 instalado nao e a 1.4.3; rode antes com 'instalar'."; exit 1; }; }
copiar_pasta() {  # copiar_pasta <pasta no projeto> <destino no espelho>: so CSV e JSON, com conferencia
  local orig=$1 dest=$2 f
  mkdir -p "$dest" || return 1
  for f in "$orig"/*.csv "$orig"/*.json; do [ -f "$f" ] && cp "$f" "$dest/"; done
  ( cd "$orig" && sha256sum *.csv *.json ) > "$dest/SHA256SUMS_wsl.txt" 2>/dev/null
  ( cd "$dest" && sha256sum -c --quiet SHA256SUMS_wsl.txt )
}
ultima_identidade() { ls -d "$IDENT"/*/ 2>/dev/null | sort | tail -1 | sed 's:/$::'; }

# ---------------------------------------------------------------- instalar
conferir() {
  ( cd "$ENT" && sha256sum -c SHA256SUMS ) || return 1
  "$PY" -V
  "$PY" - <<'PY' || return 1
import sys
import pandas, pyarrow
print("python", sys.version.split()[0], "| pandas", pandas.__version__, "| pyarrow", pyarrow.__version__)
if not ("CD03_PY" in __import__("os").environ):
    assert sys.version_info[:2] == (3, 12), sys.version
PY
  local s; s=$(sha "$SCRIPT")
  case "$s" in
    "$SHA_V13")  echo "CD03 instalado: v1.3" ;;
    "$SHA_140")  echo "CD03 instalado: 1.4.0" ;;
    "$SHA_142")  echo "CD03 instalado: 1.4.2" ;;
    "$SHA_NOVA") echo "CD03 instalado: 1.4.3" ;;
    *) echo "CD03 instalado com sha256 inesperado: $s"; return 1 ;;
  esac
  [ -f config/cd03_decisoes_identidade.csv ] && echo "registro de decisoes: $(sha config/cd03_decisoes_identidade.csv)"
  return 0
}
selftest() { "$PY" -u "$1" --self-test; }
exige_ok() { grep -qF "$OK_SELFTEST" "$1"; }
instalar_copia() {
  local s arq nome; s=$(sha "$SCRIPT")
  if [ "$s" = "$SHA_NOVA" ]; then echo "1.4.3 ja instalada"; return 0; fi
  case "$s" in
    "$SHA_142") arq=$ARQ_142; nome=1.4.2 ;;
    "$SHA_140") arq=$ARQ_140; nome=1.4.0 ;;
    "$SHA_V13") arq=$ARQ_V13; nome=v1.3 ;;
    *) echo "CD03 instalado com sha256 inesperado: $s"; return 1 ;;
  esac
  mkdir -p "$arq"
  if [ -f "$arq/cd03_coletar_documentos_fnet.py" ]; then
    [ "$(sha "$arq/cd03_coletar_documentos_fnet.py")" = "$s" ] || { echo "$arq ja tem outro arquivo"; return 1; }
  else
    cp -p "$SCRIPT" "$arq/cd03_coletar_documentos_fnet.py" || return 1
  fi
  cp "$ENT/cd03_coletar_documentos_fnet.py" "$SCRIPT" || return 1
  [ "$(sha "$SCRIPT")" = "$SHA_NOVA" ] || { echo "sha256 do instalado nao confere"; return 1; }
  echo "$nome guardada em $arq; 1.4.3 instalada em $SCRIPT"
}

if [ "$MODO" = "instalar" ]; then
  TOTAL=4
  echo "FNET 346: instalacao do CD03 1.4.3 (nada e baixado)"
  etapa "conferir pasta e ambiente" "$LOGS/instalar_conferencia_$CARIMBO.txt" conferir \
    || pare "a conferencia falhou (nada foi instalado)" "$LOGS/instalar_conferencia_$CARIMBO.txt"
  etapa "self-test da 1.4.3 (espelho)" "$LOGS/selftest_143_espelho_$CARIMBO.txt" selftest "$ENT/cd03_coletar_documentos_fnet.py" \
    && exige_ok "$LOGS/selftest_143_espelho_$CARIMBO.txt" \
    || pare "o self-test da 1.4.3 falhou (nada foi instalado)" "$LOGS/selftest_143_espelho_$CARIMBO.txt"
  etapa "guardar a anterior e instalar" "$LOGS/instalar_copia_$CARIMBO.txt" instalar_copia \
    || pare "a copia falhou" "$LOGS/instalar_copia_$CARIMBO.txt"
  etapa "self-test da 1.4.3 instalada" "$LOGS/selftest_143_$CARIMBO.txt" selftest "$SCRIPT" \
    && exige_ok "$LOGS/selftest_143_$CARIMBO.txt" \
    || pare "o self-test da copia instalada falhou" "$LOGS/selftest_143_$CARIMBO.txt"
  copiar_logs
  printf '\n\nINSTALACAO OK\n'
  grep -h "^CD03 instalado\|^python" "$LOGS/instalar_conferencia_$CARIMBO.txt"
  cat "$LOGS/instalar_copia_$CARIMBO.txt"
  grep -hF "CD03-TESTE" "$LOGS/selftest_143_$CARIMBO.txt"
  echo "Proximo passo: bash \"$ENT/rodar_fnet_346.sh\" coletar"
  exit 0
fi

# ---------------------------------------------------------------- identidades
mostra_identidades() {  # mostra_identidades <log>
  sed -n '/^--- Identidades (regra J1a) ---/,/^FIIs SEM_CNPJ/p' "$1"
  grep -E "^REPRODUCAO:" "$1"
  sed -n '/^--- Reproducao das decisoes ja registradas ---/,/^$/p' "$1"
  sed -n '/^--- Decisoes redigidas (aguardam a sua aprovacao) ---/,/^$/p' "$1"
}

if [ "$MODO" = "identidades" ]; then
  exige_nova
  TOTAL=1
  LOG="$LOGS/identidades_$CARIMBO.txt"
  echo "FNET 346: CNPJs dos 346 FIIs e regra J1a (sem rede; so redige, nada vai para config/)"
  etapa "CNPJs, conflitos e regra J1a" "$LOG" "$PY" -u "$SCRIPT" --estagio identidades "${COMUM[@]}" --write
  RC=$?
  printf '\n\n'
  if [ "$RC" -eq 3 ]; then
    mostra_identidades "$LOG"
    pare "a regra J1a NAO reproduz as decisoes ja registradas; nada foi gravado" "$LOG"
  fi
  [ "$RC" -eq 0 ] || pare "o estagio identidades falhou (codigo $RC)" "$LOG"
  mostra_identidades "$LOG"
  U=$(ultima_identidade)
  [ -n "$U" ] || pare "pasta das identidades nao encontrada" "$LOG"
  if copiar_pasta "$U" "$ENT/identidades/$(basename "$U")"; then
    echo "Tabelas (sem texto) copiadas para o espelho: identidades/$(basename "$U")/"
  else
    echo "AVISO: a copia para o espelho falhou"
  fi
  copiar_logs
  echo "Log completo: $LOG"
  echo "Me mande esta tela. A coleta pode comecar ja: bash \"$ENT/rodar_fnet_346.sh\" coletar"
  exit 0
fi

# ---------------------------------------------------------------- coletar (em segundo plano)
coleta_viva() {
  local pid
  pid=$(cat "$LOCK" 2>/dev/null) || return 1
  [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null
}

if [ "$MODO" = "_fundo" ]; then              # interno: roda as tres etapas, separado do terminal
  trap '' INT TERM HUP                       # o Python trata SIGINT/SIGTERM sozinho (termina o pedido em curso)
  echo $$ > "$LOCK"
  trap 'rm -f "$LOCK"' EXIT
  : > "$ESTADO"
  echo "inicio $(date -Iseconds)" >> "$ESTADO"
  for e in metadados identidades documentos; do
    echo "=== etapa $e: $(date -Iseconds) ==="
    case $e in
      metadados)   "$PY" -u "$SCRIPT" --estagio metadados "${COMUM[@]}" --write --allow-network --progresso "$PROG" ;;
      identidades) "$PY" -u "$SCRIPT" --estagio identidades "${COMUM[@]}" --write ;;
      documentos)  "$PY" -u "$SCRIPT" --estagio documentos "${COMUM[@]}" --write --allow-network --progresso "$PROG" \
                     --disco-extra "$DISCO_EXTRA" ;;
    esac
    rc=$?
    echo "$e $rc" >> "$ESTADO"
    [ "$rc" -eq 0 ] || break
  done
  echo "FIM $(date -Iseconds)" >> "$ESTADO"
  exit 0
fi

if [ "$MODO" = "parar" ]; then
  if coleta_viva; then
    kill -TERM -- "-$(cat "$LOCK")" 2>/dev/null || kill -TERM "$(cat "$LOCK")"
    echo "Pedido de parada enviado. A coleta termina o documento em curso e para; rodar 'coletar' depois retoma."
  else
    echo "Nenhuma coleta rodando."
  fi
  exit 0
fi

linha_progresso() {
  "$PY" - "$PROG" "$ESTADO" <<'PY' 2>/dev/null
import json, sys
from datetime import datetime, timezone
d = json.load(open(sys.argv[1], encoding="utf-8"))
feitas = [l.split()[0] for l in open(sys.argv[2], encoding="utf-8") if l.split() and l.split()[0] in
          ("metadados", "identidades", "documentos")]
passo = min(len(feitas) + 1, 3)
f, t = int(d["feitos"]), max(int(d["total"]), 1)
n = f * 20 // t
seg, fs = float(d["decorrido_s"]), d.get("eta_s")
if fs is None or f >= t:
    resto = ""
elif fs < 60:
    resto = "  falta <1 min"
elif fs < 5400:
    resto = f"  faltam ~{fs / 60:.0f} min"
else:
    resto = f"  faltam ~{fs / 3600:.1f} h"
falha = f"  falhas {d['falha']}" if d.get("falha") else ""
atraso = (datetime.now(timezone.utc) - datetime.fromisoformat(d["atualizado_utc"])).total_seconds()
aviso = f"  (sem atualizacao ha {atraso / 60:.0f} min)" if atraso > 180 else ""
etapa = d.get("etapa", "")[:26]
print(f"[{'#' * n}{'.' * (20 - n)}] {f * 100 // t:3d}%  {f} de {t}  passo {passo}/3 {etapa}  "
      f"{int(seg // 3600)}:{int(seg % 3600 // 60):02d} h{resto}{falha}{aviso}")
PY
}
explica() {  # explica <etapa> <codigo>
  case "$2" in
    0)   echo "  $1: concluido" ;;
    3)   echo "  $1: a regra J1a nao reproduz o registro (nada gravado); me mande a tela" ;;
    4)   echo "  $1: PARADA por 10 pedidos seguidos com falha; rode 'coletar' de novo mais tarde (por exemplo, em 1 h) para retomar" ;;
    5)   echo "  $1: PARADA por espaco em disco; libere espaco no C: antes de retomar" ;;
    130) echo "  $1: interrompido a pedido; rode 'coletar' de novo para retomar" ;;
    *)   echo "  $1: erro (codigo $2); me mande a tela" ;;
  esac
}
fim_da_coleta() {
  local ultimo U
  ultimo=$(ls "$LOGS"/coletar_*.txt 2>/dev/null | sort | tail -1)
  printf '\n\nRESULTADO DA COLETA\n'
  while read -r e c _; do
    case $e in metadados|identidades|documentos) explica "$e" "$c" ;; esac
  done < "$ESTADO"
  if [ -n "$ultimo" ]; then
    grep -E "^CNPJs a consultar|^Inventario atual|^Documentos em categorias D1|^Estimativa|^  livre em|^Concluido:|^PARADA|^INTERROMPIDO|^REPRODUCAO|^metadados concluidos|^ERRO" "$ultimo"
    sed -n '/^--- Identidades (regra J1a) ---/,/^FIIs SEM_CNPJ/p' "$ultimo"
  fi
  U=$(ultima_identidade)
  if [ -n "$U" ] && copiar_pasta "$U" "$ENT/identidades/$(basename "$U")"; then
    echo "Identidades com a evidencia do FNET copiadas para o espelho: identidades/$(basename "$U")/"
  fi
  copiar_logs
  echo "Log completo: $ultimo"
  echo "Me mande esta tela."
}

if [ "$MODO" = "coletar" ]; then
  exige_nova
  if coleta_viva; then
    echo "A coleta ja esta rodando (pid $(cat "$LOCK")). Mostrando o progresso."
  else
    [ -n "$(ultima_identidade)" ] || { echo "PARE: rode antes 'identidades'."; exit 1; }
    for d in "$PROJ" $DISCO_EXTRA; do
      livre=$(df -B1 --output=avail "$d" 2>/dev/null | tail -1 | tr -d ' ')
      [ -n "$livre" ] || { echo "PARE: nao consegui medir o espaco livre em $d"; exit 1; }
      gib=$(( livre / 1073741824 ))
      echo "Espaco livre em $d: $gib GiB (minimo $MIN_GIB GiB)"
      [ "$gib" -ge "$MIN_GIB" ] || { echo "PARE: menos de $MIN_GIB GiB livres em $d; nada foi baixado."; exit 1; }
    done
    LOG="$LOGS/coletar_$CARIMBO.txt"
    rm -f "$PROG"
    : > "$ESTADO"
    setsid nohup bash "$0" _fundo > "$LOG" 2>&1 < /dev/null &
    LANCADO=$!
    for _ in $(seq 1 120); do
      coleta_viva && break
      kill -0 "$LANCADO" 2>/dev/null || break
      sleep 0.5
    done
    coleta_viva || grep -q "^FIM" "$ESTADO" 2>/dev/null || pare "a coleta nao comecou" "$LOG"
    echo "Coleta iniciada, separada deste terminal. Log: $LOG"
  fi
  echo "Ctrl+C ou fechar o terminal fecha so esta barra; a coleta continua. Rode 'coletar' de novo para voltar a ver."
  echo "Deixe o computador ligado e sem suspensao ate o fim (cerca de 20 h)."
  trap 'printf "\n\nBarra fechada. A coleta continua em segundo plano.\n"; exit 0' INT
  while coleta_viva; do
    L=$(linha_progresso) && printf '\r%s\033[K' "$L"
    sleep 2
  done
  fim_da_coleta
  exit 0
fi

# ---------------------------------------------------------------- aprovar
if [ "$MODO" = "aprovar" ]; then
  exige_nova
  ARQV="${2:-}"
  [ -n "$ARQV" ] || { echo "Uso: bash rodar_fnet_346.sh aprovar <CSV de decisoes aprovadas>"; exit 2; }
  case "$ARQV" in /*) ;; *) ARQV="$PROJ/$ARQV" ;; esac
  [ -f "$ARQV" ] || { echo "PARE: arquivo nao encontrado: $ARQV"; exit 1; }
  if coleta_viva; then
    echo "Aviso: a coleta esta rodando. O registro vale a partir da proxima vez que 'coletar' for rodado."
  fi
  LOG="$LOGS/aprovar_$CARIMBO.txt"
  "$PY" -u "$SCRIPT" --estagio aprovar "${COMUM[@]}" --propostas "$ARQV" --aprovado-por "$APROVADOR" > "$LOG" 2>&1
  RC=$?
  sed -n '/^--- Decisoes a acrescentar/,$p' "$LOG"
  [ "$RC" -eq 0 ] || pare "a previa da aprovacao falhou (codigo $RC); o registro nao foi alterado" "$LOG"
  grep -q "^PRE-VISUALIZACAO" "$LOG" || pare "previa inesperada" "$LOG"
  printf '\nEstas decisoes serao registradas em config/cd03_decisoes_identidade.csv, aprovadas por %s.\n' "$APROVADOR"
  printf 'Digite SIM para registrar: '
  read -r RESP
  [ "$RESP" = "SIM" ] || { echo "Nada registrado."; exit 0; }
  "$PY" -u "$SCRIPT" --estagio aprovar "${COMUM[@]}" --propostas "$ARQV" --aprovado-por "$APROVADOR" --write >> "$LOG" 2>&1 \
    || pare "o registro falhou" "$LOG"
  grep -E "^Registro anterior|^REGISTRADO" "$LOG"
  mkdir -p "$ENT/config_aprovado"
  cp config/cd03_decisoes_identidade.csv "$ENT/config_aprovado/cd03_decisoes_identidade_$CARIMBO.csv"
  echo "$(sha config/cd03_decisoes_identidade.csv)  cd03_decisoes_identidade_$CARIMBO.csv" > "$ENT/config_aprovado/SHA256SUMS_$CARIMBO.txt"
  copiar_logs
  echo "Copia do registro no espelho: config_aprovado/cd03_decisoes_identidade_$CARIMBO.csv"
  echo "Os pares aprovados baixam na proxima vez que 'coletar' for rodado. Me mande esta tela."
  exit 0
fi

# ---------------------------------------------------------------- publicar
if [ "$MODO" = "publicar" ]; then
  exige_nova
  coleta_viva && { echo "PARE: a coleta ainda esta rodando."; exit 1; }
  TOTAL=1
  PUB="$LOGS/publicar_$CARIMBO.txt"
  echo "FNET 346: publicacao em data/text_corpus/registry/cd03_v2 (confere o sha256 de todos os originais; minutos)"
  etapa "publicar cd03_v2" "$PUB" "$PY" -u "$SCRIPT" --estagio publicar "${COMUM[@]}" --write
  RC=$?
  printf '\n\n'
  if [ "$RC" -ne 0 ]; then
    grep -E "^pares_conflito_pendente|^downloads_pendentes|^ERRO" "$PUB"
    if grep -q "publicacao bloqueada" "$PUB"; then
      pare "ha pares em conflito sem decisao registrada; nada foi publicado" ""
    fi
    pare "a publicacao falhou (codigo $RC)" "$PUB"
  fi
  sed -n '/^--- Contagens ---/,/^$/p' "$PUB"
  grep -E "^PUBLICADO EM" "$PUB"
  if copiar_pasta data/text_corpus/registry/cd03_v2 "$ENT/cd03_v2"; then
    echo "Manifesto e tabelas CSV (sem os originais) copiados para o espelho: cd03_v2/"
  fi
  copiar_logs
  echo "Me mande esta tela."
  exit 0
fi

echo "Uso: bash rodar_fnet_346.sh instalar | identidades | coletar | aprovar <CSV> | publicar | parar"
exit 2
