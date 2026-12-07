import asyncio, csv, io, sys
from pathlib import Path
from playwright.async_api import async_playwright
PAG = Path("demo/proj/data/text_corpus/staging/cd07b_vn6_v1_amostra/cd07b_vn6_pagina.html").resolve()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 1400, "height": 900}, accept_downloads=True)
        pg = await ctx.new_page()
        erros = []
        pg.on("pageerror", lambda e: erros.append(str(e)))
        await pg.goto(PAG.as_uri())
        await pg.screenshot(path="pagina1.png")
        print("pos:", await pg.text_content("#pos"), "| cont:", await pg.text_content("#cont"))
        # responder 3 itens
        for i in range(3):
            await pg.check("input[name=completo][value=sim]")
            await pg.check("input[name=lixo][value=nao]" if i != 1 else "input[name=lixo][value=sim]")
            await pg.check("input[name=titulo_ok][value=sim]")
            if i == 2:
                await pg.fill("textarea[name=observacao]", 'falta o "ultimo" paragrafo, aspas')
            await pg.click("#prox")
        print("cont depois:", await pg.text_content("#cont"))
        await pg.click("#ant")
        print("item 3 restaurado:", await pg.is_checked("input[name=completo][value=sim]"), await pg.input_value("textarea[name=observacao]"))
        await pg.click("#alternar"); await pg.screenshot(path="pagina2.png"); await pg.click("#alternar")
        # recarregar: localStorage
        await pg.reload()
        print("apos recarregar:", await pg.text_content("#cont"))
        async with pg.expect_download() as dl:
            await pg.click("#baixar")
        d = await dl.value
        caminho = await d.path()
        dados = Path(caminho).read_bytes().decode("utf-8-sig")
        linhas = list(csv.DictReader(io.StringIO(dados)))
        print("csv:", len(linhas), "linhas;", linhas[0]["item"], linhas[0]["completo"], linhas[1]["lixo"], repr(linhas[2]["observacao"]), linhas[0]["amostra_sha256"][:12])
        Path("rotulos_baixados.csv").write_text(dados, encoding="utf-8-sig")
        print("erros JS:", erros)
        await b.close()
asyncio.run(main())
