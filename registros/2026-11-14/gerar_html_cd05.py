"""Gera a pagina de rotulagem cega das auditorias V6-V9 do CD05 a partir de cd05_auditoria.csv.

Uso: python gerar_html_cd05.py <pasta com cd05_auditoria.csv> <modelo_cd05.html>
Grava <pasta>/auditoria_cd05.html. A chave das amostras (cd05_auditoria_chave.csv) NAO e lida.
"""
import csv
import json
import sys
from pathlib import Path

d = Path(sys.argv[1])
rows = list(csv.DictReader(open(d / "cd05_auditoria.csv", encoding="utf-8-sig", newline="")))
campos = ["ordem", "pergunta", "id", "ordem_unidade", "id_anterior", "categoria", "tipo", "data_entrega", "metadados",
          "texto", "contexto_antes", "contexto_depois", "texto_anterior"]
dados = [{k: r[k] for k in campos} for r in rows]
assert all(x["pergunta"] in ("A", "B", "C") for x in dados)
js = json.dumps(dados, ensure_ascii=False).replace("</", "<\\/")
tpl = open(sys.argv[2], encoding="utf-8").read()
(d / "auditoria_cd05.html").write_text(tpl.replace("__DADOS__", js), encoding="utf-8")
cont = {p: sum(1 for x in dados if x["pergunta"] == p) for p in "ABC"}
print("itens:", len(dados), "| por pergunta:", cont)
