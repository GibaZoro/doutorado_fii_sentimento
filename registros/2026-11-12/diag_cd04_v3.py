#!/usr/bin/env python3
"""Diagnostico do V3 do CD04 v2 (somente leitura; grava apenas FORA do projeto).

Refaz as 250 execucoes de OCR do V3 com as funcoes do script instalado (mesma amostra, mesmas
degradacoes) e grava o detalhe por execucao, para investigar as paginas da condicao limpa com
CER alta. Nao altera nada no projeto e nao publica nada.

Uso (na raiz do projeto, .venv_gilberto ativo):
  python <este arquivo> --root . --saida "<pasta fora do projeto>" [--workers 12]
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

SHA_ESPERADO = "207e25d2d7272ea3c936dd5563ad95ee9e2e6e858b3bede79170e11a234183ed"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--saida", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--cer-limpa-min", type=float, default=0.10, help="paginas detalhadas: CER limpa acima disto")
    a = ap.parse_args()
    raiz, saida = a.root.resolve(), a.saida.resolve()
    if saida.is_relative_to(raiz):
        print("ERRO: --saida precisa ficar fora do projeto")
        return 2
    script = raiz / "scripts" / "cd04_extrair_texto_fnet.py"
    spec = importlib.util.spec_from_file_location("cd04_instalado", script)
    m = importlib.util.module_from_spec(spec)
    sys.modules["cd04_instalado"] = m
    spec.loader.exec_module(m)
    sha = m.sha256_arquivo(script)
    if sha != SHA_ESPERADO:
        print(f"ERRO: script instalado com sha {sha[:12]}..., esperado {SHA_ESPERADO[:12]}...")
        return 2
    saida.mkdir(parents=True, exist_ok=True)
    docs, paginas, _, _ = m.ler_cd04_v1(raiz, m.SAIDA_PADRAO)
    por_id = {d["id"]: d for d in docs}
    info = m.tesseract_info()
    execucoes, v3 = m.executar_v3(raiz, por_id, paginas, m.V3["n_paginas"], info, a.workers)
    print("limiar:", v3["limiar_confianca"], "| CER mediana limpa:", v3["cer_mediana_limpa"])

    campos = ["id", "pagina", "categoria", "condicao", "conf_media", "n_palavras", "cer", "erros", "n_chars_ref",
              "aproximado", "f1_palavras", "erro_ocr", "dpi", "sha256_imagem"]
    with (saida / "v3_execucoes.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos + ["n_chars_ocr"], extrasaction="ignore")
        w.writeheader()
        for e in execucoes:
            w.writerow(dict(e, n_chars_ocr=len(e["texto_ocr"])))

    limpas = {(e["id"], e["pagina"]): e for e in execucoes if e["condicao"] == "limpa"}
    altas = sorted((k for k, e in limpas.items() if e["cer"] is not None and e["cer"] > a.cer_limpa_min),
                   key=lambda k: -limpas[k]["cer"])
    (saida / "imagens").mkdir(exist_ok=True)
    (saida / "originais").mkdir(exist_ok=True)
    with (saida / "v3_limpas_cer_alta.jsonl").open("w", encoding="utf-8") as f:
        for doc_id, pag in altas:
            e = limpas[(doc_id, pag)]
            ref, hip = m.palavras_cer(e["texto_referencia"]), m.palavras_cer(e["texto_ocr"])
            cr, ch = Counter(ref), Counter(hip)
            d = por_id[doc_id]
            f.write(json.dumps({
                "id": doc_id, "pagina": pag, "categoria": e["categoria"], "tipo": d["tipo"], "fiis": d["fiis"],
                "cer": e["cer"], "conf_media": e["conf_media"], "n_palavras_ref": len(ref), "n_palavras_ocr": len(hip),
                "so_na_referencia": (cr - ch).most_common(40), "so_no_ocr": (ch - cr).most_common(40),
                "texto_referencia": e["texto_referencia"], "texto_ocr": e["texto_ocr"],
                "arquivo_original": d["arquivo_original"]}, ensure_ascii=False) + "\n")
            png = m.renderizar_png(raiz / d["arquivo_original"], pag, 1.5)
            (saida / "imagens" / f"{doc_id}_p{pag:04d}.png").write_bytes(png)
            destino = saida / "originais" / f"{doc_id}.pdf"
            if not destino.exists():
                shutil.copy2(raiz / d["arquivo_original"], destino)
    with (saida / "v3_resultado.json").open("w", encoding="utf-8") as f:
        json.dump(v3, f, ensure_ascii=False, indent=2)
    print(f"paginas limpas com CER > {a.cer_limpa_min}: {len(altas)}")
    for doc_id, pag in altas:
        e = limpas[(doc_id, pag)]
        print(f"  {doc_id} p{pag} {e['categoria']}: CER {e['cer']} | conf {e['conf_media']} | "
              f"caracteres ref/ocr {e['n_chars_ref']}/{len(e['texto_ocr'])}")
    print("GRAVADO EM:", saida)
    return 0


if __name__ == "__main__":
    sys.exit(main())
