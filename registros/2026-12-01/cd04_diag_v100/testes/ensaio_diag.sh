#!/usr/bin/env bash
# Ensaio do rodar_cd04_diag.sh num projeto falso (sem o projeto real). Uso: bash ensaio_diag.sh <pasta da entrega> <python>
set -u
ENTREGA="$(cd "$1" && pwd)"; PYE="$2"
B=$(mktemp -d); OK=0; FA=0
ENT="$B/win/Users/X/Documents/doutorado_espelho/registros/2026-12-01/cd04_diag_v100"
PR="$B/proj"; DIA="$(dirname "$ENT")"
mkdir -p "$ENT" "$PR"
cp -r "$ENTREGA"/. "$ENT/"
"$PYE" "$ENTREGA/testes/montar_projeto_ensaio.py" "$ENTREGA/cd04_diag_erro_vazio.py" "$PR" > /dev/null
export DIAG_PROJ="$PR" DIAG_PY="$PYE"
R="$ENT/rodar_cd04_diag.sh"
ver() { if eval "$2"; then OK=$((OK+1)); echo "ok    $1"; else FA=$((FA+1)); echo "FALHA $1"; fi; }
estado() { find "$PR/data" -type f -exec sha256sum {} + | sort; }
ANTES=$(estado)
out=$(bash "$R" 2>&1); rc=$?
ver "sem modo: mostra o uso" '[ $rc -eq 2 ] && grep -q "instalar | diagnosticar" <<<"$out"'
out=$(bash "$R" diagnosticar 2>&1)
ver "diagnosticar antes de instalar para" 'grep -q "rode antes" <<<"$out"'
out=$(bash "$R" instalar 2>&1)
ver "instalar" 'grep -q "INSTALACAO OK" <<<"$out" && grep -q "APROVADO" <<<"$out" && [ "$(sha256sum "$PR/scripts/cd04_diag_erro_vazio.py" | cut -c1-64)" = "$(awk "\$2==\"cd04_diag_erro_vazio.py\"{print \$1}" "$ENT/SHA256SUMS")" ]'
ver "instalar mostra o indicador e o tempo" 'grep -q "\[ok\] self-test (copia do espelho" <<<"$out"'
out=$(DIAG_SIM=NAO bash "$R" diagnosticar 2>&1)
ver "previa sem SIM nao grava" 'grep -q "Nada foi gravado" <<<"$out" && grep -q "PREVIA: nada foi gravado" <<<"$out" && [ -z "$(ls -d "$PR"/logs/cd04_diag_erro_vazio/diag_* 2>/dev/null)" ] && [ ! -e "$DIA/cd04_diag_erro_vazio" ]'
ver "previa mostra o resumo" 'grep -q "Documentos diagnosticados: ERRO 9, VAZIO 4 (total 13)" <<<"$out"'
ver "barra chega a 100%" 'grep -q "100%" <<<"$out"'
sleep 1
out=$(DIAG_SIM=SIM bash "$R" diagnosticar 2>&1)
ver "com SIM grava em logs/ e copia ao espelho" 'grep -q "Copia no espelho (sem texto de documento), conferida" <<<"$out" && [ $(ls "$DIA/cd04_diag_erro_vazio" | wc -l) -eq 4 ]'
ver "espelho conferido" '( cd "$DIA/cd04_diag_erro_vazio" && sha256sum -c --quiet SHA256SUMS_wsl.txt )'
ver "espelho sem texto de documento" '! grep -rqi "qzsegredo\|texto guardado\|rendimento" "$DIA/cd04_diag_erro_vazio"'
ver "nada mudou em data/" '[ "$ANTES" = "$(estado)" ]'
sleep 1
out=$(DIAG_SIM=SIM bash "$R" diagnosticar 2>&1)
ver "segunda gravacao vai para pasta nova no espelho" '[ $(ls -d "$DIA"/cd04_diag_erro_vazio_* | wc -l) -eq 1 ] && [ $(ls -d "$PR"/logs/cd04_diag_erro_vazio/diag_* | wc -l) -eq 2 ]'
echo "# alterado" >> "$PR/scripts/cd04_diag_erro_vazio.py"
out=$(DIAG_SIM=SIM bash "$R" diagnosticar 2>&1)
ver "script instalado alterado: para" 'grep -q "nao e o desta pasta" <<<"$out"'
out=$(bash "$R" instalar 2>&1)
ver "instalar nao sobrescreve script diferente" 'grep -q "ja existe um scripts/cd04_diag_erro_vazio.py diferente" <<<"$out"'
echo "# mexido" >> "$ENT/cd04_diag_erro_vazio.py"
out=$(bash "$R" instalar 2>&1)
ver "entrega mexida: instalar para" 'grep -q "nao confere com o SHA256SUMS" <<<"$out"'
rm -rf "$B"
echo "ENSAIO: $OK de $((OK+FA)) verificacoes"
[ $FA -eq 0 ]
