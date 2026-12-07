#!/usr/bin/env bash
# Ensaio do rodar_cd07b_l3_diag.sh num projeto falso. Uso: bash ensaio_diag_l3.sh <pasta da entrega> <python>
set -u
ENTREGA="$(cd "$1" && pwd)"; PYE="$2"; B=$(mktemp -d); OK=0; FA=0
ENT="$B/esp/registros/2026-12-01/cd07b_l3_diag_v100"; PR="$B/proj"; DEST="$B/esp/registros/2026-12-01/cd07b_l3_diagnostico"
mkdir -p "$ENT" "$PR"; cp -r "$ENTREGA"/. "$ENT/"
"$PYE" - "$PR" <<'PY'
import json, hashlib, sys
from pathlib import Path
import pandas as pd
p4 = Path(sys.argv[1]) / "data/text_corpus/staging/cd07b_textos_v4"; p4.mkdir(parents=True)
corpo = "\n".join(f"Paragrafo {k}: o fundo informou aos cotistas que a vacancia caiu com contratos renegociados." for k in range(6))
regs = [{"url": f"a{i}", "fonte": "acionista", "janela": "dentro", "nao_html": "0", "erro_extracao": "", "escopo": "principal",
         "titulo": "T", "texto": corpo + "\nMais matérias\nAcesse o Clube Acionista."} for i in range(12)]
regs += [{"url": f"c{i}", "fonte": "capitalizo", "janela": "dentro", "nao_html": "0", "erro_extracao": "", "escopo": "principal",
          "titulo": "T", "texto": corpo} for i in range(3)]
pd.DataFrame(regs).to_parquet(p4 / "cd07b_textos.parquet", index=False)
(p4 / "cd07b_textos_meta.csv").write_text("url\n", encoding="utf-8")
sha = lambda f: hashlib.sha256((p4 / f).read_bytes()).hexdigest()
(p4 / "cd07b_textos_manifesto.json").write_text(json.dumps({"revisao_script": "1.0.2", "ve2d_aprovada": 1,
    "outputs_sha256": {"cd07b_textos.parquet": sha("cd07b_textos.parquet"), "cd07b_textos_meta.csv": sha("cd07b_textos_meta.csv")}}))
PY
export L3_PROJ="$PR" L3_PY="$PYE"; R="$ENT/rodar_cd07b_l3_diag.sh"
ver() { if eval "$2"; then OK=$((OK+1)); echo "ok    $1"; else FA=$((FA+1)); echo "FALHA $1"; fi; }
out=$(bash "$R" 2>&1); rc=$?; ver "sem modo: uso" '[ $rc -eq 2 ] && grep -q diagnosticar <<<"$out"'
out=$(bash "$R" diagnosticar 2>&1); ver "diagnosticar antes de instalar para" 'grep -q "rode antes" <<<"$out"'
out=$(bash "$R" instalar 2>&1); ver "instalar" 'grep -q "INSTALACAO OK" <<<"$out"'
out=$(L3_SIM=NAO bash "$R" diagnosticar 2>&1); ver "sem SIM nao grava" 'grep -q "Nada foi gravado" <<<"$out" && grep -q "acionista_mais_materias" <<<"$out" && [ ! -d "$PR/data/text_corpus/staging/cd07b_l3_diagnostico" ]'
out=$(L3_SIM=SIM bash "$R" diagnosticar 2>&1); ver "grava" '[ -f "$PR/data/text_corpus/staging/cd07b_l3_diagnostico/cd07b_l3_diagnostico_manifesto.json" ] && grep -q "capitalizo 3" <<<"$out"'
ver "espelho conferido e sem texto" '( cd "$DEST" && sha256sum -c --quiet SHA256SUMS_wsl.txt ) && ! grep -rq "Paragrafo\|Clube Acionista" "$DEST"'
out=$(L3_SIM=SIM bash "$R" diagnosticar 2>&1); ver "de novo nao refaz" 'grep -q "ja foi gravado" <<<"$out"'
echo "# x" >> "$PR/scripts/cd07b_diag_l3.py"
out=$(bash "$R" instalar 2>&1); ver "nao instala por cima de script diferente" 'grep -q "diferente; nada foi instalado" <<<"$out"'
rm -rf "$B"; echo "ENSAIO: $OK de $((OK+FA)) verificacoes"; [ $FA -eq 0 ]
