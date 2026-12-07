import importlib.util, json, os, signal, subprocess, sys, tempfile, time, threading, argparse
from pathlib import Path
spec = importlib.util.spec_from_file_location("c", os.path.expanduser("~/t120/scripts/cd07b_coletar_portais.py"))
c = importlib.util.module_from_spec(spec); sys.modules["c"] = c; spec.loader.exec_module(c)
import yaml
raiz = Path(sys.argv[1])
if sys.argv[2] == "montar":
    doms = ["www.s1.com.br", "s2.com.br", "www.s3.com.br"]
    cfg = {"contato": "<e-mail removido>", "intervalo_min_s": 5, "fontes": [{"id": d.split(".")[-3], "dominio": d,
           "listagens": [{"nome": "l", "url": f"https://{d}/f/", "padrao_artigo": "^https://.+$"}]} for d in doms]}
    (raiz / "config").mkdir(parents=True); (raiz / c.CONFIG_PADRAO).write_text(yaml.safe_dump(cfg))
    for k, nome in enumerate(["v1", "v2", "v3", "v3_rep"]):
        ls = [{"url": f"https://{d}/noticia-{i}-fundo-imobiliario/", "fonte": d.split(".")[-3], "dominio": d, "janela": "dentro",
               "data_origem": "api_wp", "data_api_utc": "2024-03-0%dT12:00:00+00:00" % (1 + i % 9), "data_iso_utc": "x"}
              for d in doms for i in range(300) if i % 4 == k]
        p = raiz / f"data/text_corpus/registry/cd07b_indice_{nome}"; p.mkdir(parents=True)
        (p / "cd07b_indice.csv").write_bytes(c.csv_bytes(ls, c.CAMPOS_INDICE))
        (p / "cd07b_manifesto.json").write_bytes(c.json_bytes({"outputs_sha256": {"cd07b_indice.csv": c.sha256_arquivo(p / "cd07b_indice.csv")}}))
    sys.exit(0)
def abrir(url, cab, timeout):
    time.sleep(0.004)
    if url.endswith("robots.txt"):
        return c.Resp(200, "OK", [], b"User-agent: *\nDisallow:\n")
    i = url.rstrip("/").split("-")[-3]
    corpo = c._html_noticia(f"FII S{i} noticia", c._paragrafos(f"p{i}{url[8:12]}"),
                            [{"@type": "NewsArticle", "datePublished": "2024-03-01T09:00:00-03:00"}])
    return c.Resp(200, "OK", [("Content-Type", "text/html; charset=utf-8")], corpo)
ns = argparse.Namespace(root=raiz, config=c.CONFIG_PADRAO, fontes=None, indices=None, fase2_dir=c.FASE2_DIR, logs_dir=c.FASE2_LOGS,
                        raw_dir=c.RAW_PADRAO, output_dir=None, processos=4, write=True)
if sys.argv[2] == "coletar":
    sys.exit(c.executar_coletar(ns, abrir=abrir, dormir=lambda s: time.sleep(0.002)))
if sys.argv[2] == "extrair":
    t0 = time.time(); c.executar_extrair(ns); print(f"extracao: {time.time() - t0:.1f} s")
