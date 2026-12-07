#!/usr/bin/env bash
# Ensaio do rodar_cd07b_l3.sh num projeto falso. Uso: bash ensaio_l3_v103.sh <pasta da entrega> <python> <coletor 1.2.0> <cd07b_diag_l3.py>
set -u
ENTREGA="$(cd "$1" && pwd)"; PYE="$2"; COL="$3"; DIAGPY="$4"; B=$(mktemp -d); OK=0; FA=0
ESP="$B/esp/registros/2026-12-01"; ENT="$ESP/cd07b_l3_v103"; PR="$B/proj"; DL="$B/Downloads"
mkdir -p "$ENT" "$PR/scripts" "$DL"; cp -r "$ENTREGA"/. "$ENT/"; cp "$COL" "$PR/scripts/cd07b_coletar_portais.py"
"$PYE" - "$PR" "$COL" <<'PY'
import csv, gzip, hashlib, importlib.util, io, json, sys
from pathlib import Path
import pandas as pd
raiz = Path(sys.argv[1]); S = raiz / "data/text_corpus/staging"
spec = importlib.util.spec_from_file_location("col", sys.argv[2]); col = importlib.util.module_from_spec(spec); spec.loader.exec_module(col)
sha = lambda b: hashlib.sha256(b).hexdigest()
def csvb(rows, campos):
    buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=campos, quoting=csv.QUOTE_ALL, lineterminator="\r\n"); w.writeheader(); w.writerows(rows)
    return ("﻿" + buf.getvalue()).encode("utf-8")
def warc(url, corpo):
    http = b"HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\n\r\n" + corpo
    cab = (f"WARC/1.1\r\nWARC-Type: response\r\nWARC-Target-URI: {url}\r\nContent-Length: {len(http)}\r\n\r\n").encode()
    return gzip.compress(cab + http + b"\r\n\r\n")
corpo = lambda f, i: "\n".join(f"Paragrafo {k} da noticia {i} de {f}: o fundo informou aos cotistas que a vacancia caiu "
                               f"e que os contratos foram renegociados." for k in range(6))
fontes = {"acionista": (20, "Quer saber se ele entra na sua estratégia?\nAssine o clube da casa."),
          "orionresearch": (10, "A carteira recomendada da Orion Research tem o fundo. Confira aqui!"),
          "suno": (70, ""), "capitalizo": (5, ""), "daytradebrasil": (5, "")}
v4 = S / "cd07b_textos_v4"; v4.mkdir(parents=True)
wrel = "data/text_corpus/raw/portais/x/t.warc.gz"; (raiz / wrel).parent.mkdir(parents=True)
regs = []
with (raiz / wrel).open("wb") as w:
    for f, (n, cauda) in fontes.items():
        for i in range(n):
            url = f"https://{f}.com.br/n-{i}/"; t = corpo(f, i) + ("\n" + cauda if cauda else "")
            pos = w.tell(); r = warc(url, f"<html><body><p>{t}</p></body></html>".encode()); w.write(r)
            esc = "video" if f == "daytradebrasil" else "principal"
            regs.append({"url": url, "url_final": url, "fonte": f, "janela": "dentro", "nao_html": "0", "erro_extracao": "",
                         "escopo": esc, "com_video": "1" if esc == "video" else "0", "titulo": f"T{i}", "titulo_v1": f"T{i}",
                         "texto": t, "data_publicacao_utc": "2024-01-02T10:00:00+00:00", "n_chars": str(len(t)),
                         "n_paragrafos": "6", "marca_curto": "0", "marca_sem_titulo": "0", "marca_sem_data": "0",
                         "n_trechos_repetidos": "0", "marca_trecho_repetido": "0", "marcada": "0", "l1_chars_removidos": "0",
                         "sha256_extraido": sha(t.encode()), "sha256_normalizado": sha(col.texto_normalizado(f"T{i}", t).encode()),
                         "warc_arquivo": wrel, "warc_posicao": str(pos), "warc_tamanho": str(len(r))})
d = pd.DataFrame(regs); d.to_parquet(v4 / "cd07b_textos.parquet", index=False)
mc = [c for c in d.columns if c not in ("titulo", "texto", "titulo_v1")]
(v4 / "cd07b_textos_meta.csv").write_bytes(csvb(d[mc].to_dict("records"), mc))
(v4 / "cd07b_textos_manifesto.json").write_text(json.dumps({"versao": "CD07b_limpeza_v1", "revisao_script": "1.0.2", "ve2_aprovada": 1,
    "ve2d_aprovada": 1, "regras_site": {"x": {}}, "outputs_sha256": {p.name: sha(p.read_bytes()) for p in v4.iterdir()}}))
v3 = S / "cd07b_textos_v3"; v3.mkdir(parents=True)
(v3 / "cd07b_molde_protegidas_COM_TEXTO.csv").write_bytes(csvb([], ["fonte", "chave", "fii", "paginas_corpus", "limite",
                                                                    "paginas_com_a_linha", "caracteres", "linha"]))
(v3 / "cd07b_textos_manifesto.json").write_text(json.dumps({"versao": "CD07b_limpeza_v1", "revisao_script": "1.0.1",
    "outputs_sha256": {"cd07b_molde_protegidas_COM_TEXTO.csv": sha((v3 / "cd07b_molde_protegidas_COM_TEXTO.csv").read_bytes())}}))
for k, a in enumerate(("cd07b_vn6_v1_amostra", "cd07b_vn6b_amostra", "cd07b_vn6c_amostra")):
    (S / a).mkdir(parents=True)
    (S / a / "cd07b_vn6_amostra.csv").write_bytes(csvb([{"item": "001", "url": f"https://suno.com.br/n-{60 + k}/"}], ["item", "url"]))
PY
"$PYE" "$DIAGPY" --root "$PR" --write > /dev/null 2>&1 || echo "ERRO: diagnostico do projeto falso"
export L3_PROJ="$PR" L3_PY="$PYE" L3_DOWNLOADS="$DL"; R="$ENT/rodar_cd07b_l3.sh"
ver() { if eval "$2"; then OK=$((OK+1)); echo "ok    $1"; else FA=$((FA+1)); echo "FALHA $1"; fi; }
rotulos() {  # rotulos <etapa> <n_ok> <arquivo>
  "$PYE" - "$PR" "$1" "$2" "$3" <<'PY'
import csv, io, json, sys
from pathlib import Path
raiz, etapa, n_ok, saida = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4]
pa = raiz / "data/text_corpus/staging/cd07b_vn6d_amostra"
man = json.loads((pa / "cd07b_vn6d_amostra_manifesto.json").read_text(encoding="utf-8"))
its = [r for r in csv.DictReader(open(pa / "cd07b_vn6d_amostra.csv", encoding="utf-8-sig")) if r["etapa"] == etapa]
buf = io.StringIO(); w = csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator="\r\n")
w.writerow(["item", "url", "fonte", "etapa", "completo", "lixo", "titulo_ok", "observacao", "amostra_sha256"])
for j, x in enumerate(its):
    w.writerow([x["item"], x["url"], x["fonte"], etapa, "sim", "nao" if j < n_ok else "sim", "sim", "" if j < n_ok else "propaganda Clube Teste", man["amostra_sha256"]])
Path(saida).write_bytes(("﻿" + buf.getvalue()).encode("utf-8"))
PY
}
S=data/text_corpus/staging
out=$(bash "$R" 2>&1); rc=$?; ver "sem modo: uso" '[ $rc -eq 2 ] && grep -q avaliar <<<"$out"'
out=$(bash "$R" limpar 2>&1); ver "limpar antes de instalar para" 'grep -q "rode antes" <<<"$out"'
out=$(bash "$R" instalar 2>&1); ver "instalar" 'grep -q "INSTALACAO OK" <<<"$out" && [ $(grep -c "TESTE: APROVADO" <<<"$out") -eq 2 ]'
out=$(L3_SIM=NAO bash "$R" limpar 2>&1); ver "limpar sem SIM nao grava" 'grep -q "Nada foi gravado" <<<"$out" && grep -q "^V-E2e: APROVADA" <<<"$out" && [ ! -d "$PR/$S/cd07b_textos_v5" ]'
ver "previa com a barra e as ancoras aceitas" 'grep -q "100%" <<<"$out" && grep -q "acionista_estrategia" <<<"$out" && grep -q "P1a: 5 paginas" <<<"$out"'
out=$(L3_SIM=SIM bash "$R" limpar 2>&1); ver "limpar grava a v5" '[ -f "$PR/$S/cd07b_textos_v5/cd07b_textos_manifesto.json" ] && grep -q "Publicado em" <<<"$out"'
ver "v5 no espelho, conferida e sem texto" '( cd "$ESP/cd07b_textos_v5" && sha256sum -c --quiet --ignore-missing SHA256SUMS_wsl.txt ) && ! grep -rq "Paragrafo\|Orion Research tem" "$ESP/cd07b_textos_v5" && [ ! -f "$ESP/cd07b_textos_v5/cd07b_textos.parquet" ]'
out=$(L3_SIM=SIM bash "$R" limpar 2>&1); ver "limpar de novo nao refaz" 'grep -q "ja existe" <<<"$out"'
out=$(L3_SIM=SIM bash "$R" avaliar 2>&1); ver "avaliar antes do sorteio para" 'grep -q "rode antes .sortear" <<<"$out"'
out=$(L3_SIM=SIM bash "$R" sortear 2>&1); ver "sortear grava a amostra e a pagina 1" '[ -f "$PR/$S/cd07b_vn6d_amostra/cd07b_vn6d_etapa1_pagina.html" ] && grep -q "Pagina da etapa 1" <<<"$out"'
ver "amostra no espelho, sem a pagina" '( cd "$ESP/cd07b_vn6d_amostra" && sha256sum -c --quiet --ignore-missing SHA256SUMS_wsl.txt ) && [ ! -f "$ESP/cd07b_vn6d_amostra/cd07b_vn6d_etapa1_pagina.html" ] && ! grep -rq "Paragrafo" "$ESP/cd07b_vn6d_amostra"'
ver "capitalizo e video fora da amostra" '! grep -q "capitalizo\|daytradebrasil" "$PR/$S/cd07b_vn6d_amostra/cd07b_vn6d_amostra.csv"'
out=$(L3_SIM=SIM bash "$R" avaliar 2>&1); ver "avaliar sem CSV para" 'grep -q "etapa 1 nao encontrado" <<<"$out"'
rotulos 1 27 "$DL/cd07b_vn6d_etapa1_rotulos.csv"
out=$(L3_SIM=NAO bash "$R" avaliar 2>&1); ver "avaliar sem SIM nao grava" 'grep -q "Nada foi gravado" <<<"$out" && [ ! -d "$PR/$S/cd07b_vn6d_etapa1" ]'
out=$(L3_SIM=SIM bash "$R" avaliar 2>&1); ver "etapa 1: CONTINUAR e pagina 2" 'grep -q "Etapa 1: CONTINUAR" <<<"$out" && grep -q "Pagina da etapa 2" <<<"$out" && [ -f "$PR/$S/cd07b_vn6d_etapa2_pagina/cd07b_vn6d_etapa2_pagina.html" ]'
ver "etapa 1 no espelho, sem observacoes" '( cd "$ESP/cd07b_vn6d_etapa1" && sha256sum -c --quiet --ignore-missing SHA256SUMS_wsl.txt ) && ! grep -rq "Clube Teste" "$ESP/cd07b_vn6d_etapa1"'
out=$(bash "$R" abrir 2>&1); ver "abrir mostra a etapa 2" 'grep -q "Pagina da etapa 2" <<<"$out"'
rotulos 2 28 "$DL/cd07b_vn6d_etapa2_rotulos.csv"
out=$(L3_SIM=SIM bash "$R" avaliar 2>&1); ver "etapa 2: 55 de 60, APROVADA" 'grep -q "^V-N6d: APROVADA" <<<"$out" && grep -q "completas e sem lixo: 55" <<<"$out"'
ver "final no espelho, sem observacoes" '( cd "$ESP/cd07b_vn6d" && sha256sum -c --quiet --ignore-missing SHA256SUMS_wsl.txt ) && ! grep -rq "Clube Teste" "$ESP/cd07b_vn6d" && grep -q "^V-N6d: APROVADA" "$ESP/cd07b_vn6d/cd07b_vn6d_resumo.txt"'
out=$(L3_SIM=SIM bash "$R" avaliar 2>&1); ver "avaliar depois do final so mostra" 'grep -q "ja terminou" <<<"$out"'
echo "# x" >> "$PR/scripts/cd07b_vn6d.py"
out=$(bash "$R" instalar 2>&1); ver "nao instala por cima de script diferente" 'grep -q "diferente; nada foi instalado" <<<"$out"'
rm -rf "$B"; echo "ENSAIO: $OK de $((OK+FA)) verificacoes"; [ $FA -eq 0 ]
