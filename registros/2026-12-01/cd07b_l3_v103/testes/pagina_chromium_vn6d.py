#!/usr/bin/env python3
"""Confere a pagina da V-N6d no Chromium sem tela: navegacao, respostas, CSV baixado e guarda no navegador.
Uso: python pagina_chromium_vn6d.py <cd07b_vn6d.py> <pasta de trabalho>"""
import csv, importlib.util, io, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
spec = importlib.util.spec_from_file_location("vn6d", sys.argv[1]); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
td = Path(sys.argv[2]); td.mkdir(parents=True, exist_ok=True)
ok, fa = 0, 0
def ver(c, msg):
    global ok, fa
    ok += bool(c); fa += (not c); print(("ok    " if c else "FALHA ") + msg)
for etapa, ini in (("1", 1), ("2", 31)):
    itens = [{"item": f"{i:03d}", "url": f"https://f{i % 3}.com.br/n-{i}/", "fonte": f"f{i % 3}", "etapa": etapa,
              "data_publicacao_utc": "2024-01-02T10:00:00+00:00"} for i in range(ini, ini + 30)]
    textos = {x["url"]: {"titulo": f"Titulo {x['item']}", "texto": f"Texto da noticia {x['item']} </script><script>window.X=1</script>"} for x in itens}
    orig = {x["url"]: (f"<html><body><p>Original {x['item']}</p><script>parent.Y=1</script></body></html>", f"Original {x['item']}") for x in itens}
    sha = "a" * 64
    pag = td / f"etapa{etapa}.html"
    pag.write_text(m.montar_pagina(itens, textos, orig, sha, etapa), encoding="utf-8")
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(accept_downloads=True)
        pg = ctx.new_page()
        erros = []
        pg.on("pageerror", lambda e: erros.append(str(e)))
        pg.goto(pag.as_uri())
        ver(f"Etapa {etapa}: itens {ini:03d} a {ini + 29:03d}" in pg.inner_text("#etapa"), f"etapa {etapa}: cabecalho da etapa")
        ver(pg.inner_text("#pos").startswith(f"Página 1 de 30 (item {ini:03d})"), f"etapa {etapa}: primeira pagina")
        ver("</script><script>window.X=1</script>" in pg.inner_text("#texto") and pg.evaluate("window.X") is None,
            f"etapa {etapa}: texto mostrado como texto, sem rodar script")
        ver(pg.evaluate("window.Y") is None, f"etapa {etapa}: quadro sem scripts")
        for j in range(30):
            pg.check("input[name=completo][value=sim]")
            pg.check(f"input[name=lixo][value={'nao' if j % 5 else 'sim'}]")
            pg.check("input[name=titulo_ok][value=sim]")
            if j == 0:
                pg.fill("textarea[name=observacao]", 'obs com "aspas", virgula')
            if j % 2:
                pg.click("#pos")          # tira o foco da observacao; a seta do teclado navega
                pg.keyboard.press("ArrowRight")
            else:
                pg.click("#prox")
        ver(pg.inner_text("#cont") == "30 de 30 respondidas", f"etapa {etapa}: contagem 30 de 30")
        pg.reload()
        ver(pg.inner_text("#cont") == "30 de 30 respondidas", f"etapa {etapa}: respostas guardadas depois de recarregar")
        with pg.expect_download() as dl:
            pg.click("#baixar")
        d = dl.value
        ver(d.suggested_filename == f"cd07b_vn6d_etapa{etapa}_rotulos.csv", f"etapa {etapa}: nome do CSV ({d.suggested_filename})")
        rows = list(csv.DictReader(io.StringIO(Path(d.path()).read_text(encoding="utf-8-sig"))))
        ver(len(rows) == 30 and all(r["etapa"] == etapa and r["amostra_sha256"] == sha for r in rows)
            and sum(r["lixo"] == "sim" for r in rows) == 6 and rows[0]["observacao"] == 'obs com "aspas", virgula',
            f"etapa {etapa}: conteudo do CSV")
        linhas, erros_r = m.conferir_rotulos(itens, rows, sha, etapa)
        ver(not erros_r and sum(r["ok"] for r in linhas) == 24, f"etapa {etapa}: o CSV baixado passa no avaliar ({erros_r[:2]})")
        ver(not erros, f"etapa {etapa}: sem erro de JavaScript ({erros[:2]})")
        b.close()
print(f"PAGINA: {ok} de {ok + fa} verificacoes"); sys.exit(0 if fa == 0 else 1)
