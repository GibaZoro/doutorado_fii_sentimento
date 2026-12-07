#!/usr/bin/env bash
# Ensaio do roteiro rodar_fnet_346.sh sem rede: parte A com o CD03 1.4.1 real (passos sem rede) num projeto
# sintetico com a 1.4.0 instalada (como no WSL); A0 com a v1.3 instalada; parte B com o CD03 simulado
# (cd03_simulado.py) para o 'coletar'. Uso: bash ensaio_roteiro.sh <python>
set -u
PY=$1; AQUI="$(cd "$(dirname "$0")" && pwd)"; RAIZ="$(dirname "$AQUI")"; T=$(mktemp -d)
mkdir -p "$T/a/ENT" "$T/b/ENT" "$T/b/PROJ/scripts" "$T/a0"
cp "$RAIZ/cd03_coletar_documentos_fnet.py" "$RAIZ/rodar_fnet_346.sh" "$T/a/ENT/"
( cd "$T/a/ENT" && sha256sum cd03_coletar_documentos_fnet.py rodar_fnet_346.sh > SHA256SUMS )
"$PY" "$AQUI/montar_projeto.py" "$T/a/PROJ" "$RAIZ/orig/cd03_coletar_documentos_fnet_v1_4_0.py"
"$PY" "$AQUI/montar_projeto.py" "$T/a0/PROJ" "$RAIZ/orig/cd03_coletar_documentos_fnet_v1_3.py" > /dev/null
limpa() { tr '\r' '\n' | grep -v '^\[' | grep -v '^$'; }
A="$T/a/ENT/rodar_fnet_346.sh"; export CD03_PY="$PY"
echo "##### A0 a 1.4.0 instalada nao reproduz o registro no caso parecido com o KISU11 (codigo 3)"
( cd "$T/a/PROJ" && "$PY" -u scripts/cd03_coletar_documentos_fnet.py --estagio identidades --universo cd01 --write \
    > "$T/a0_140.txt" 2>&1; echo "rc=$?" ); grep -E "^REPRODUCAO|^KKKK11" "$T/a0_140.txt" | head -3
echo "##### A0b instalar sobre a v1.3";  CD03_PROJ="$T/a0/PROJ" bash "$A" instalar | limpa | grep -E "guardada|APROVADO|OK"
ls "$T/a0/PROJ/archive"
echo "##### A1 instalar";            CD03_PROJ="$T/a/PROJ" bash "$A" instalar | limpa; echo "rc=$?"
echo "##### A2 instalar de novo";    CD03_PROJ="$T/a/PROJ" bash "$A" instalar | limpa | grep "ja instalada"
echo "##### A3 identidades";         CD03_PROJ="$T/a/PROJ" bash "$A" identidades | limpa
P=$(ls -d "$T/a/PROJ/data/text_corpus/registry/cd03_v2_identidades"/*/ | head -1)
S0=$(sha256sum "$T/a/PROJ/config/cd03_decisoes_identidade.csv" | cut -c1-64)
echo "##### A4 aprovar, resposta 'nao'"; echo nao | CD03_PROJ="$T/a/PROJ" bash "$A" aprovar "${P}cd03_decisoes_propostas.csv" | tail -1
[ "$(sha256sum "$T/a/PROJ/config/cd03_decisoes_identidade.csv" | cut -c1-64)" = "$S0" ] && echo "registro inalterado: OK"
echo "##### A5 aprovar, resposta 'SIM'"; echo SIM | CD03_PROJ="$T/a/PROJ" bash "$A" aprovar "${P}cd03_decisoes_propostas.csv" | tail -4
echo "##### A6 aprovar de novo (par repetido)"; echo SIM | CD03_PROJ="$T/a/PROJ" bash "$A" aprovar "${P}cd03_decisoes_propostas.csv" | grep -E "ERRO|PARE"
echo "##### A7 publicar com par R3 pendente"; CD03_PROJ="$T/a/PROJ" bash "$A" publicar | limpa | grep -E "ERRO|PARE"
cp "$AQUI/cd03_simulado.py" "$T/b/ENT/cd03_coletar_documentos_fnet.py"; cp "$RAIZ/rodar_fnet_346.sh" "$T/b/ENT/"
( cd "$T/b/ENT" && sha256sum cd03_coletar_documentos_fnet.py rodar_fnet_346.sh > SHA256SUMS )
cp "$T/b/ENT/cd03_coletar_documentos_fnet.py" "$T/b/PROJ/scripts/"
B="$T/b/ENT/rodar_fnet_346.sh"; export CD03_PROJ="$T/b/PROJ" CD03_DISCO_EXTRA=/tmp
echo "##### B1 coletar antes de identidades"; CD03_MIN_GIB=1 bash "$B" coletar
bash "$B" identidades > /dev/null
echo "##### B2 espaco insuficiente";  CD03_MIN_GIB=999999 bash "$B" coletar | tail -1
export CD03_MIN_GIB=1
echo "##### B3 coletar num terminal e Ctrl+C depois de 4 s"; SIM_PAUSA=0.4 "$PY" "$AQUI/pty_ctrl_c.py" 4 bash "$B" coletar | grep -v '^$' | tail -4
sleep 0.5; echo "coleta viva depois do Ctrl+C: $(kill -0 "$(cat "$T/b/PROJ/logs/cd03_346/coleta.lock" 2>/dev/null)" 2>/dev/null && echo sim || echo nao)"
echo "##### B4 coletar de novo: barra ate o fim"; bash "$B" coletar | limpa | grep -E "^  (metadados|identidades|documentos):|^Concluido"
echo "##### B5 parar no meio"; SIM_PAUSA=0.5 SIM_N_DOCS=40 bash "$B" coletar > "$T/mon.txt" 2>&1 & sleep 6; bash "$B" parar; wait
limpa < "$T/mon.txt" | grep -E "INTERROMPIDO|documentos:"
echo "##### B6 documentos param por falhas (codigo 4)"; SIM_PAUSA=0.05 SIM_RC_DOC=4 bash "$B" coletar | limpa | grep -E "^  documentos:"
echo "##### B7 metadados param (codigo 4): documentos nao roda"; SIM_PAUSA=0.05 SIM_RC_META=4 bash "$B" coletar > /dev/null
cat "$T/b/PROJ/logs/cd03_346/coleta_estado.txt"
rm -rf "$T"
