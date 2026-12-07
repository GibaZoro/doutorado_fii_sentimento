#!/usr/bin/env bash
# CD07b - H1a ("ok" em 29/11/2026, 0h53): repeticao unica dos 23 arquivos de sitemap do acionista que ficaram
# sem resposta no indice v3 (12, 67, 69, 79, 80 e 83 a 100). Mesmo coletor (1.1.0); configuracao v5, que so muda
# o filtro 'filhos' do acionista. Saida em registry/cd07b_indice_v3_rep; o indice v3 fica como esta.
#
# Uso (no WSL):  bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-29/cd07b_cfg_v5/rodar_h1a_cd07b.sh"
#
# Pode rodar de novo a qualquer momento: se a coleta ja estiver rodando, ele so acompanha; se ja tiver
# terminado, ele so copia o resultado para o espelho. A coleta roda separada deste terminal: Ctrl+C ou fechar
# o terminal para so o acompanhamento, nunca a coleta.
set -u
cd ~/projetos/Doutorado_Gilberto || { echo "PARE: pasta do projeto nao encontrada"; exit 1; }
set +u; source .venv_gilberto/bin/activate; set -u

ESP="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-29"
PASTA="$ESP/cd07b_cfg_v5"
OUT=data/text_corpus/registry/cd07b_indice_v3_rep
DEST="$ESP/cd07b_indice_v3_rep"
SHA_COLETOR=062a3fb4db6e9e891f139290f86d5503f37ff30d9c650501eadca626abc5eab8
SHA_CFG5=63905cb9384b7c4f61753e389b139c75295d94ddfa30cbc5b28997ac1696ab0b
ESTADO=logs/cd07b/h1a_estado.txt                # guarda o inicio e o nome do log da coleta
TOTAL=23                                          # arquivos de sitemap a ler
mkdir -p logs/cd07b "$PASTA/logs"

pare() { echo; echo "PARE: $1"; echo "Nada foi coletado depois deste ponto. Me mande a saida desta tela."; exit 1; }
agora() { date +%H:%M:%S; }

# roda um comando em segundo plano e mostra uma linha a cada 15 s enquanto ele nao termina
com_progresso() {  # com_progresso <log> <tempo esperado> <comando...>
  local log=$1 esperado=$2; shift 2
  "$@" > "$log" 2>&1 &
  local pid=$! t0; t0=$(date +%s)
  while kill -0 "$pid" 2>/dev/null; do
    sleep 15
    kill -0 "$pid" 2>/dev/null && echo "   $(agora) rodando ha $(( ($(date +%s) - t0) / 60 )) min $(( ($(date +%s) - t0) % 60 )) s (esperado: $esperado)"
  done
  wait "$pid"
}

coleta_rodando() { pgrep -f "cd07b_coletar_portais.py indexar --fontes acionista --output-dir $OUT" > /dev/null; }

acompanhar() {
  # le o inicio e o log gravados quando a coleta comecou
  # shellcheck disable=SC1090
  source "$ESTADO"
  local warc=""
  echo "== 4/5 acompanhamento da coleta dos $TOTAL arquivos (uma linha a cada minuto) =="
  echo "   O site leva mais de 1 min por arquivo; cerca de 1 h no total. Ctrl+C para so este acompanhamento."
  while coleta_rodando; do
    if [ -z "$warc" ]; then
      warc=$(find data/text_corpus/raw/portais/acionista.com.br -name 'cd07b_fase1_*.warc.gz' -newer "$ESTADO" 2>/dev/null | head -1)
    fi
    local passou=$(( ($(date +%s) - INICIO) / 60 )) n=0 falta="?" ultima="-"
    if [ -n "$warc" ]; then
      n=$(( $(zcat "$warc" 2>/dev/null | grep -a -c '^HTTP/1.1 200') - 2 ))   # tira robots.txt e indice
      [ "$n" -lt 0 ] && n=0
      [ "$n" -gt 0 ] && falta=$(( (TOTAL - n) * ($(date +%s) - INICIO) / n / 60 ))
      ultima="$(( $(date +%s) - $(stat -c %Y "$warc") )) s"
    fi
    echo "   $(agora) arquivos lidos: $n de $TOTAL | $passou min passados | faltam ~$falta min | ultima resposta ha $ultima"
    sleep 60
  done
  echo "   $(agora) a coleta terminou. Resumo:"
  sed -n '/^CD07b_v1/,$p' "$LOG_COLETA" | head -40
}

copiar() {
  echo "== 5/5 copia para o espelho (sem o WARC) =="
  [ -f "$OUT/cd07b_manifesto.json" ] || pare "a coleta nao publicou $OUT (veja o fim do log)"
  # shellcheck disable=SC1090
  [ -f "$ESTADO" ] && source "$ESTADO"
  mkdir -p "$DEST"
  cp "$OUT"/*.csv "$OUT"/*.txt "$OUT"/*.json "$DEST/"
  [ -n "${LOG_COLETA:-}" ] && cp "$LOG_COLETA" "$DEST/"
  (cd "$OUT" && sha256sum *.csv *.txt *.json) > "$DEST/SHA256SUMS_wsl.txt"
  (cd "$DEST" && sha256sum -c SHA256SUMS_wsl.txt) || pare "a copia no espelho nao confere"
  echo; echo "PRONTO: indice da repeticao publicado em $OUT e copiado para o espelho. Pode me avisar."
}

# ---------- ja terminou: so copia ----------
if [ -f "$OUT/cd07b_manifesto.json" ]; then
  echo "A coleta da H1a ja foi publicada em $OUT; so faltava a copia."
  copiar; exit 0
fi
# ---------- ja esta rodando: so acompanha ----------
if coleta_rodando && [ -f "$ESTADO" ]; then
  echo "A coleta da H1a ja esta rodando; so vou acompanhar."
  acompanhar; copiar; exit 0
fi
[ -e "$OUT" ] && pare "$OUT existe, mas sem manifesto (coleta interrompida?). Nao apago nada; me mande esta saida."

echo "== 1/5 conferir os arquivos e instalar a configuracao v5 =="
(cd "$PASTA" && sha256sum -c SHA256SUMS) || pare "os arquivos da pasta cd07b_cfg_v5 nao conferem"
sha256sum scripts/cd07b_coletar_portais.py | grep -q "^$SHA_COLETOR " || pare "o coletor instalado nao e o 1.1.0"
mkdir -p archive/CD07b_CFG4_20261129
if grep -q '^versao_config: 4$' config/cd07b_fontes.yaml; then
  cp -n config/cd07b_fontes.yaml archive/CD07b_CFG4_20261129/
fi
grep -q '^versao_config: 4$' archive/CD07b_CFG4_20261129/cd07b_fontes.yaml 2>/dev/null || pare "a configuracao v4 nao foi guardada em archive/CD07b_CFG4_20261129"
python3 - "$PASTA/cd07b_fontes.yaml" "$SHA_CFG5" <<'PY' || pare "instalacao da configuracao v5"
import hashlib, re, sys, yaml
from pathlib import Path
v4 = yaml.safe_load(Path("archive/CD07b_CFG4_20261129/cd07b_fontes.yaml").read_text(encoding="utf-8"))
contato = str(v4.get("contato") or "").strip()
novo = Path(sys.argv[1]).read_text(encoding="utf-8")
if not contato or novo.count('contato: ""\n') != 1:
    raise SystemExit("contato nao encontrado na configuracao v4")
destino = Path("config/cd07b_fontes.yaml")
destino.write_text(novo.replace('contato: ""\n', f'contato: "{contato}"\n'), encoding="utf-8")
instalado = destino.read_text(encoding="utf-8")
sem_contato = re.sub(r'^contato: ".*"$', 'contato: ""', instalado, count=1, flags=re.M)
if hashlib.sha256(sem_contato.encode("utf-8")).hexdigest() != sys.argv[2]:
    raise SystemExit("a configuracao instalada difere da v5 do espelho")
cfg = yaml.safe_load(instalado)
print("   configuracao v5 instalada:", cfg["versao_config"], "-", len(cfg["fontes"]), "fontes; contato copiado da v4")
PY

echo "== 2/5 self-test =="
python scripts/cd07b_coletar_portais.py --self-test > logs/cd07b/selftest_cfg5.txt 2>&1
cat logs/cd07b/selftest_cfg5.txt
cp logs/cd07b/selftest_cfg5.txt "$PASTA/logs/"
grep -q '^SELF-TEST OK: 137 verificacoes' logs/cd07b/selftest_cfg5.txt || pare "o self-test nao deu 137 verificacoes"
grep -q '(26 fontes)' logs/cd07b/selftest_cfg5.txt || pare "o self-test nao conferiu as 26 fontes"

echo "== 3/5 previa do acionista (nada e gravado; le o 1o e o ultimo dos 23 arquivos) =="
PREVIA=logs/cd07b/previa_cfg5_$(date +%Y%m%d_%H%M).txt
com_progresso "$PREVIA" "2 a 7 min" python -u scripts/cd07b_coletar_portais.py indexar --fontes acionista
cp "$PREVIA" "$PASTA/logs/"
sed -n '/^\[acionista\]/,/^TOTAL/p' "$PREVIA"
grep -q 'filhos 23 de ' "$PREVIA" || pare "a previa nao escolheu os 23 arquivos (veja a linha 'sitemap posts' acima)"
grep -q 'PARADA' "$PREVIA" && pare "a previa parou (veja acima)"
echo "   previa ok: 23 arquivos escolhidos, sem parada"

echo "== 4/5 iniciar a coleta =="
LOG_COLETA=logs/cd07b/write_cfg5_$(date +%Y%m%d_%H%M).txt
printf 'INICIO=%s\nLOG_COLETA=%s\n' "$(date +%s)" "$LOG_COLETA" > "$ESTADO"
sleep 1
setsid nohup python -u scripts/cd07b_coletar_portais.py indexar --fontes acionista --output-dir "$OUT" --write \
  > "$LOG_COLETA" 2>&1 < /dev/null &
sleep 5
coleta_rodando || { cat "$LOG_COLETA"; pare "a coleta nao comecou"; }
echo "   coleta iniciada as $(agora); log em $LOG_COLETA"
acompanhar
copiar
