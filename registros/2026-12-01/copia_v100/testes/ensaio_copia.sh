#!/usr/bin/env bash
# Ensaio do roteiro rodar_copia.sh num projeto sintetico (container do Claude).
set -u
T=$(mktemp -d /tmp/ensaio_copia_XXXX)
ESP="$T/espelho/registros/2026-12-01"; ENT="$ESP/copia_v100"
mkdir -p "$ENT" && cp /home/claude/copia/entrega/{copia_seguranca.py,rodar_copia.sh,SHA256SUMS} "$ENT/"
P="$T/proj"; mkdir -p "$P"/{data/text_corpus/raw/fnet,data/text_corpus/registry/x,config,documentacao,.venv_gilberto/lib}
head -c 30000000 /dev/urandom > "$P/data/text_corpus/raw/fnet/grande.pdf"
for i in $(seq 1 30); do echo "doc $i" > "$P/data/text_corpus/raw/fnet/d$i.pdf"; done
echo "a,b" > "$P/data/text_corpus/registry/x/t.csv"; echo "v: 5" > "$P/config/c.yaml"; echo x > "$P/.venv_gilberto/lib/p.py"
MNT="$T/mnt_d"; mkdir -p "$MNT/Arquivos Gilberto"
export COPIA_PROJ="$P" COPIA_MNT="$MNT" COPIA_SEM_MOUNTPOINT=1 COPIA_EXTRA=--permitir-mesmo-disco COPIA_PY=python3
R="$ENT/rodar_copia.sh"
n=0; f=0
chk() { n=$((n+1)); if eval "$1"; then echo "ok    $2"; else echo "FALHA $2"; f=$((f+1)); fi; }

out=$(bash "$R" instalar 2>&1); chk '[[ "$out" == *"INSTALACAO OK"* ]]' "instalar"
chk '[ -f "$P/scripts/copia_seguranca.py" ]' "script instalado em scripts/"
out=$(COPIA_SIM=NAO bash "$R" copiar 2>&1); chk '[[ "$out" == *"Nada foi copiado"* ]] && [ ! -d "$MNT/Arquivos Gilberto/doutorado_backup" ]' "copiar com NAO: nada gravado"
chk '[[ "$out" == *"Arquivos na origem: 34"* ]] && [[ "$out" == *"D2:"* ]]' "previa mostra 34 arquivos (sem .venv e sem logs/copia) e o aviso D2"
out=$(COPIA_SIM=SIM bash "$R" copiar 2>&1); chk '[[ "$out" == *"STATUS: CONCLUIDA"* ]] && [[ "$out" == *"Me mande esta tela"* ]]' "copiar: concluida"
D="$MNT/Arquivos Gilberto/doutorado_backup"; C1=$(ls "$D" | grep _completa | head -1)
chk '[ -n "$C1" ] && cmp -s "$P/data/text_corpus/raw/fnet/grande.pdf" "$D/$C1/data/text_corpus/raw/fnet/grande.pdf"' "arquivo grande copiado igual"
chk '[ ! -e "$D/$C1/.venv_gilberto" ]' ".venv fora"
chk '[ -f "$P/documentacao/copias/$C1/manifesto_copia.json" ] && [ -f "$P/documentacao/copias/$C1/catalogo.csv" ]' "manifesto e catalogo em documentacao/copias"
chk '[ -f "$ESP/copia_seguranca/$C1/manifesto_copia.json" ] && [ ! -f "$ESP/copia_seguranca/$C1/catalogo.csv" ] && (cd "$ESP/copia_seguranca/$C1" && sha256sum -c --quiet SHA256SUMS_wsl.txt)' "espelho com manifesto e SHA256SUMS, sem catalogo"
chk '[[ "$out" == *"[####################] 100%"* ]]' "barra chega a 100%"
out=$(bash "$R" verificar 2>&1); chk '[[ "$out" == *"VERIFICACAO: OK"* ]]' "verificar"
# parar e retomar
echo "novo" > "$P/config/novo.txt"
( COPIA_SIM=SIM COPIA_TESTE_LENTO=0.5 bash "$R" copiar > "$T/copiar2.txt" 2>&1 & )
sleep 6
out=$(bash "$R" parar 2>&1); chk '[[ "$out" == *"Para retomar"* ]]' "parar"
sleep 2
chk 'grep -q "INTERROMPIDA" "$T/copiar2.txt" || grep -q "INTERROMPIDA" "$P/logs/copia/"copiar_*.txt' "copia interrompida pelo parar"
out=$(COPIA_SIM=SIM bash "$R" copiar 2>&1); chk '[[ "$out" == *"Retomando"* || "$out" == *"interrompida"* ]] && [[ "$out" == *"STATUS: CONCLUIDA"* ]]' "copiar de novo retoma e conclui"
chk '[ $(ls "$D" | grep -c _completa) -eq 2 ]' "duas copias completas (nenhuma sobrescrita)"
# incremental
echo "mudou" >> "$P/config/c.yaml"; echo "n2" > "$P/data/text_corpus/registry/x/n2.csv"
out=$(COPIA_SIM=SIM bash "$R" incremental 2>&1); chk '[[ "$out" == *"STATUS: CONCLUIDA"* ]] && [[ "$out" == *"_incremental"* ]]' "incremental concluido"
I1=$(ls "$D" | grep _incremental | head -1)
chk '[ -f "$D/$I1/config/c.yaml" ] && [ -f "$D/$I1/data/text_corpus/registry/x/n2.csv" ] && [ ! -e "$D/$I1/data/text_corpus/raw/fnet/grande.pdf" ] && [ ! -e "$D/$I1/data/text_corpus/raw/fnet/d1.pdf" ]' "incremental: so o alterado, o novo e os registros novos de documentacao/copias"
echo "$out" | grep -E "novos ou alterados|mantidos" | sed 's/^/      /'
out=$(bash "$R" verificar 2>&1); chk '[[ "$out" == *"VERIFICACAO: OK"* ]] && [[ "$out" == *"ausentes: 0"* ]]' "verificar segue a cadeia completa + incremental"
# erros
out=$(COPIA_SEM_MOUNTPOINT= bash "$R" copiar 2>&1); chk '[[ "$out" == *"sudo mount -t drvfs D:"* ]] && [[ "$out" == *"PARE: HD nao montado"* ]]' "HD nao montado: instrucao de montagem"
out=$(COPIA_PAI="$MNT/Outra" bash "$R" copiar 2>&1); chk '[[ "$out" == *"nao existe no HD"* ]]' "pasta Arquivos Gilberto ausente: PARE"
echo "# x" >> "$ENT/rodar_copia.sh"; out=$(bash "$R" instalar 2>&1); chk '[[ "$out" == *"nao conferem"* ]]' "SHA256SUMS alterado: instalar recusa"
echo "ENSAIO: $((n-f)) de $n"
rm -rf "$T"
