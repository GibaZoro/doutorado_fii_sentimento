#!/usr/bin/env bash
# Ensaio do roteiro 1.4.3 sem rede, num projeto sintetico com a 1.4.2 instalada (como no WSL em 30/11).
# Uso: bash ensaio_143.sh <python> <cd03 1.4.2>
set -u
PY=$1; V142=$2; AQUI="$(cd "$(dirname "$0")" && pwd)"; RAIZ="$(dirname "$AQUI")"; T=$(mktemp -d)
mkdir -p "$T/ENT"
cp "$RAIZ/cd03_coletar_documentos_fnet.py" "$RAIZ/rodar_fnet_346.sh" "$T/ENT/"
( cd "$T/ENT" && sha256sum cd03_coletar_documentos_fnet.py rodar_fnet_346.sh > SHA256SUMS )
"$PY" "$AQUI/montar_projeto.py" "$T/PROJ" "$V142" > /dev/null
limpa() { tr '\r' '\n' | grep -v '^\[' | grep -v '^$'; }
A="$T/ENT/rodar_fnet_346.sh"; export CD03_PY="$PY" CD03_PROJ="$T/PROJ"
cd "$T/PROJ"
"$PY" -u scripts/cd03_coletar_documentos_fnet.py --estagio identidades --universo cd01 --write > "$T/i0.txt" 2>&1
echo "##### E0 1.4.2, registro so com a decisao pre-registrada: rc=$?"; grep -E "^REPRODUCAO" "$T/i0.txt"
P=$(ls -d data/text_corpus/registry/cd03_v2_identidades/*/ | head -1)
"$PY" - "$P" <<'PY'
import sys, pandas as pd
p = pd.read_csv(sys.argv[1] + "cd03_pares_conflito.csv", dtype=str, keep_default_na=False)
r = p.loc[p["regra"].eq("R3")].iloc[0]
with open("config/cd03_decisoes_identidade.csv", "a", encoding="utf-8") as f:
    f.write(f"{r['FII']},{r['cnpj_entrante']},EXCLUIR,R3 revisado (ensaio),CVM e FNET,2026-11-30,Ensaio\n")
print("decisao manual R3 acrescentada:", r["FII"], r["cnpj_entrante"])
PY
"$PY" -u scripts/cd03_coletar_documentos_fnet.py --estagio identidades --universo cd01 --write > "$T/i1.txt" 2>&1
echo "##### E1 1.4.2 com uma decisao manual de par R3 (o caso do WSL): rc=$?"; grep -E "^ERRO" "$T/i1.txt"
echo "##### E2 instalar a 1.4.3 sobre a 1.4.2"; bash "$A" instalar | limpa | grep -E "INSTALACAO|guardada|CD03 instalado|CD03-TESTE|Proximo"
ls archive
echo "##### E3 instalar de novo"; bash "$A" instalar | limpa | grep "ja instalada"
echo "##### E4 identidades com a 1.4.3"; bash "$A" identidades | limpa | grep -E "^decisoes_|^REPRODUCAO|^Me mande|PARE"
echo "##### E5 tabela de reproducao gravada"; Q=$(ls -dt data/text_corpus/registry/cd03_v2_identidades/*/ | head -1)
cut -d, -f1,3,4,6,7,8 "${Q}cd03_reproducao_registro.csv"
rm -rf "$T"
