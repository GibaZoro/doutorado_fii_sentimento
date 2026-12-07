"""Gera a pagina de rotulagem cega das auditorias do CD05 a partir de cd05_auditoria.csv.

Uso: python gerar_html_cd05.py <pasta com cd05_auditoria.csv> <modelo_cd05.html> [--titulo T] [--arquivo A]
  --titulo   titulo da pagina (padrao da v1: "Auditoria V6–V9 do CD05")
  --arquivo  nome do CSV baixado pela pagina (padrao da v1: cd05_auditoria_rotulada.csv)
Grava <pasta>/auditoria_cd05.html. A chave das amostras (cd05_auditoria_chave.csv) NAO e lida.
"""
import argparse
import csv
import html
import json
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("pasta", type=Path)
ap.add_argument("modelo", type=Path)
ap.add_argument("--titulo", default="Auditoria V6–V9 do CD05")
ap.add_argument("--arquivo", default="cd05_auditoria_rotulada.csv")
a = ap.parse_args()
assert a.arquivo.endswith(".csv") and "/" not in a.arquivo and "\\" not in a.arquivo
d = a.pasta
rows = list(csv.DictReader(open(d / "cd05_auditoria.csv", encoding="utf-8-sig", newline="")))
campos = ["ordem", "pergunta", "id", "ordem_unidade", "id_anterior", "categoria", "tipo", "data_entrega", "metadados",
          "texto", "contexto_antes", "contexto_depois", "texto_anterior"]
dados = [{k: r[k] for k in campos} for r in rows]
assert all(x["pergunta"] in ("A", "B", "C") for x in dados)
js = json.dumps(dados, ensure_ascii=False).replace("</", "<\\/")
tpl = open(a.modelo, encoding="utf-8").read()
for marca in ("__DADOS__", "__TITULO_HTML__", "__ARQUIVO_JS__"):
    assert marca in tpl, f"modelo sem {marca}"
pagina = (tpl.replace("__TITULO_HTML__", html.escape(a.titulo))
          .replace("__ARQUIVO_JS__", json.dumps(a.arquivo))
          .replace("__DADOS__", js))
(d / "auditoria_cd05.html").write_text(pagina, encoding="utf-8")
cont = {p: sum(1 for x in dados if x["pergunta"] == p) for p in "ABC"}
print("itens:", len(dados), "| por pergunta:", cont, "| titulo:", a.titulo, "| arquivo baixado:", a.arquivo)
