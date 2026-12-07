import asyncio, sys
from pathlib import Path
from playwright.async_api import async_playwright
PAG = Path("ens/proj/data/text_corpus/staging/cd07b_vn6_v1_amostra/cd07b_vn6_pagina.html").resolve()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 1400, "height": 900}, accept_downloads=True)
        pg = await ctx.new_page(); erros = []
        pg.on("pageerror", lambda e: erros.append(str(e)))
        await pg.goto(PAG.as_uri())
        n = 70; ruins = 0
        for i in range(n):
            estrato = await pg.evaluate(f"ITENS[{i}].estrato")
            ruim = estrato == "principal" and ruins < 3
            await pg.check("input[name=completo][value=nao]" if ruim else "input[name=completo][value=sim]")
            await pg.check("input[name=lixo][value=nao]")
            await pg.check("input[name=titulo_ok][value=sim]")
            if ruim:
                await pg.fill("textarea[name=observacao]", "trecho da noticia: Paragrafo da noticia")
                ruins += 1
            if i < n - 1:
                if i % 2 == 0 and not ruim:
                    await pg.keyboard.press("ArrowRight")   # foco no ultimo radio clicado
                else:
                    await pg.click("#prox")
        print(await pg.text_content("#cont"))
        # a seta com foco num radio nao pode mudar a resposta do item seguinte nem do atual
        resp = await pg.evaluate("JSON.stringify(resp)")
        import json; r = json.loads(resp)
        print("titulo_ok todos sim:", all(v.get("titulo_ok") == "sim" for v in r.values()), "lixo todos nao:", all(v.get("lixo") == "nao" for v in r.values()))
        async with pg.expect_download() as dl:
            await pg.click("#baixar")
        d = await dl.value
        await d.save_as("ens/downloads/cd07b_vn6_rotulos.csv")
        print("erros JS:", erros); await b.close()
asyncio.run(main())
