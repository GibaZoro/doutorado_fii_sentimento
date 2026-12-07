"""Projeto sintetico para o ensaio do roteiro da M1: coletor 1.2.0, V-N6 1.0.0 instalada e uma cd07b_textos_v1
feita com o proprio extrair do coletor (paginas do self-test da limpeza, em maior numero)."""
import gzip, shutil, sys, json
from datetime import date
from pathlib import Path
if __name__ == "__main__":
    limpar_py, coletor, vn6_100, destino, escala = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4]), int(sys.argv[5])
    import importlib.util, warnings
    warnings.filterwarnings("ignore")
    spec = importlib.util.spec_from_file_location("L", limpar_py); L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)
    import pandas as pd
    (destino / "scripts").mkdir(parents=True)
    shutil.copy2(coletor, destino / "scripts" / "cd07b_coletar_portais.py")
    shutil.copy2(vn6_100, destino / "scripts" / "cd07b_vn6.py")
    col, _ = L.carregar_coletor(destino / "scripts" / "cd07b_coletar_portais.py", None)
    v1 = destino / L.TEXTOS_V1; v1.mkdir(parents=True)
    warc_rel = "data/text_corpus/raw/portais/x/20261129/cd07b_fase2_t.warc.gz"
    (destino / warc_rel).parent.mkdir(parents=True)
    fontes = {"alfa": 40 * escala, "beta": 12 * escala, "capitalizo": 8 * escala, "daytradebrasil": 9 * escala,
              "investidor10": 6 * escala, "investnews": 6 * escala, "orionresearch": 6 * escala, "gama": 3, "delta": 20}
    meta, txt = [], []
    with (destino / warc_rel).open("wb") as w:
        for f, n in fontes.items():
            for i in range(n):
                url = f"https://{f}.com.br/noticia-{i}/"
                cen = "molde" if i % 7 else "normal"
                if f == "daytradebrasil" and i % 9 == 1: cen = "sem_conteudo"
                if f == "alfa" and i % 11 == 1: cen = "video_fora"
                html_b = L._pagina(f, i, cen).encode("utf-8")
                pos = w.tell(); reg = L._registro_warc(url, html_b, gz=(i % 2 == 0)); w.write(reg)
                r = col.extrair_pagina(gzip.compress(html_b, mtime=0) if i % 2 == 0 else html_b, url, "text/html; charset=utf-8",
                                       "gzip" if i % 2 == 0 else "", "", date(2024, 1, 5))
                linha = {k: str(r.get(k, "")) for k in col.CAMPOS_TEXTOS_META}
                linha.update(url=url, url_final=url, fonte=f, dominio=f"{f}.com.br", janela="dentro" if i % 13 else "depois",
                             warc_arquivo=warc_rel, warc_posicao=str(pos), warc_tamanho=str(len(reg)),
                             marca_trecho_repetido="0", marcada="0", n_trechos_repetidos="0")
                meta.append(linha); txt.append({"url": url, "titulo": r["titulo"], "texto": r["texto"]})
    (v1 / "cd07b_textos_meta.csv").write_bytes(L.csv_bytes(meta, col.CAMPOS_TEXTOS_META))
    pd.DataFrame(txt).to_parquet(v1 / "cd07b_textos.parquet", index=False)
    sit = [{"url": m["url"], "fonte": m["fonte"], "dominio": m["dominio"], "criterio": "fii", "situacao": "ok"} for m in meta]
    (v1 / "cd07b_situacao_urls.csv").write_bytes(L.csv_bytes(sit, col.CAMPOS_SITUACAO))
    man = {"versao": "CD07b_v1", "revisao_script": "1.2.0",
           "outputs_sha256": {p.name: L.sha256_arquivo(p) for p in v1.iterdir()}}
    (v1 / L.MANIFESTO).write_bytes(L.json_bytes(man))
    print(f"projeto: {destino} ({len(meta)} paginas)")
