#!/usr/bin/env python3
"""Confere a pagina das paginas-casca no Chromium sem tela: navegacao, respostas guardadas, CSV baixado que passa no
'avaliar' e texto mostrado sem rodar script. Uso: python pagina_chromium_casca.py <cd07b_casca.py> <pasta de trabalho>"""
import csv, importlib.util, io, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
spec = importlib.util.spec_from_file_location("casca", sys.argv[1]); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
td = Path(sys.argv[2]); td.mkdir(parents=True, exist_ok=True)
ok, fa = 0, 0
def ver(c, msg):
    global ok, fa
    ok += bool(c); fa += (not c); print(("ok    " if c else "FALHA ") + msg)
gs = [{"grupo": f"G{k:03d}", "fonte": "acionista" if k < 4 else "fundsexplorer",
       "urls": [f"https://a.com.br/{k}-{j}/" for j in range(15 if k == 1 else 2)], "shingles_mediana": 30} for k in range(1, 6)]
textos = {u: {"titulo": f"Relatorio {u} </script>", "texto": f"Conteudo bloqueado {u} </script><script>window.X=1</script>"}
          for g in gs for u in g["urls"]}
sha = "b" * 64
pag = td / "casca.html"
pag.write_text(m.montar_pagina(gs, textos, sha), encoding="utf-8")
respostas = ["nao_noticia", "noticia", "incerto", "nao_noticia", "noticia"]
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(accept_downloads=True)
    pg = ctx.new_page()
    erros = []
    pg.on("pageerror", lambda e: erros.append(str(e)))
    pg.goto(pag.as_uri())
    ver(pg.inner_text("#pos").startswith("Grupo 1 de 5 (G001)"), "primeiro grupo")
    ver("15 páginas de acionista" in pg.inner_text("#cab"), "cabecalho com o tamanho e a fonte")
    ver(pg.locator("#titulos li").count() == 13 and "… e mais 3" in pg.inner_text("#titulos"), "ate 12 titulos e o resto contado")
    ver("</script><script>window.X=1</script>" in pg.inner_text("#texto") and pg.evaluate("window.X") is None,
        "texto mostrado como texto, sem rodar script")
    for j, r in enumerate(respostas):
        pg.check(f"input[name=resposta][value={r}]")
        if j == 0:
            pg.fill("textarea[name=observacao]", 'pagina de "cadastro", virgula')
            pg.click("#pos")
        if j % 2:
            pg.keyboard.press("ArrowRight")
        else:
            pg.click("#prox")
    ver(pg.inner_text("#cont") == "5 de 5 respondidos", "contador chega a 5 de 5")
    pg.reload()
    ver(pg.inner_text("#cont") == "5 de 5 respondidos", "respostas guardadas depois de recarregar")
    pg.click("#ant")
    with pg.expect_download() as d:
        pg.click("#baixar")
    dl = d.value
    ver(dl.suggested_filename == "cd07b_casca_rotulos.csv", "nome do arquivo baixado")
    corpo = Path(dl.path()).read_bytes().decode("utf-8-sig")
    linhas = list(csv.DictReader(io.StringIO(corpo)))
    ver([x["resposta"] for x in linhas] == respostas and linhas[0]["observacao"] == 'pagina de "cadastro", virgula'
        and all(x["amostra_sha256"] == sha for x in linhas), "CSV com as respostas, a observacao e a amostra")
    tabela = [{"grupo": g["grupo"]} for g in gs]
    ver(m.juntar(tabela, linhas, sha) == dict(zip([g["grupo"] for g in gs], respostas)), "o CSV baixado passa no 'avaliar'")
    ver(not erros, f"sem erro de JavaScript: {erros}")
    b.close()
print(f"PAGINA CASCA (Chromium): {ok} de {ok + fa}")
sys.exit(0 if not fa else 1)
