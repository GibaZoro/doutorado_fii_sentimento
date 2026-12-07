"""Teste da pagina da V-N6c num navegador de verdade (Chrome sem tela, Playwright).
Uso: python testar_pagina_vn6c.py <pagina.html> <csv de saida> <png de saida>
Responde todos os itens pela pagina (cliques nos botoes de opcao), confere o lembrete, a troca de perguntas nas paginas
do subcorpus video, a contagem, a memoria do navegador (recarregar) e baixa o CSV pelo botao."""
import asyncio, csv, io, sys
from pathlib import Path
from playwright.async_api import async_playwright

PAG, SAIDA, PNG = Path(sys.argv[1]).resolve(), Path(sys.argv[2]), Path(sys.argv[3])
ok = 0


def checa(cond, msg):
    global ok
    if not cond:
        raise AssertionError(msg)
    ok += 1


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 1400, "height": 900}, accept_downloads=True)
        pg = await ctx.new_page()
        erros = []
        pg.on("pageerror", lambda e: erros.append(str(e)))
        await pg.goto(PAG.as_uri())
        n = int((await pg.text_content("#pos")).split(" de ")[1].split(" ")[0])
        checa(await pg.is_visible("#lembrete"), "lembrete visivel")
        txt = await pg.text_content("#lembrete")
        checa("aviso legal depois de opinião ou análise" in txt and "Publicidade" in txt, "lembrete com exemplos")
        vistos = {"video": 0, "normal": 0}
        for i in range(n):
            video = await pg.is_visible("#fsvideo")
            checa(video == await pg.is_visible("#avisovideo") and video != await pg.is_visible("input[name=completo]"),
                  f"item {i + 1}: perguntas trocadas de forma coerente")
            if video:
                vistos["video"] += 1
                await pg.check("input[name=noticia_video][value=" + ("sim" if vistos["video"] % 3 == 0 else "nao") + "]")
            else:
                vistos["normal"] += 1
                await pg.check("input[name=completo][value=sim]")
                await pg.check("input[name=lixo][value=" + ("sim" if vistos["normal"] == 2 else "nao") + "]")
                await pg.check("input[name=titulo_ok][value=sim]")
            if i == 0:
                await pg.fill("textarea[name=observacao]", 'obs com "aspas", virgula')
            if i == 0:
                await pg.screenshot(path=str(PNG))
                await pg.click("#prox")          # com o cursor na observacao, a seta move o cursor, nao a pagina
            else:
                await pg.keyboard.press("ArrowRight")
        checa(vistos["video"] > 0 and vistos["normal"] > 0, f"itens dos dois tipos: {vistos}")
        cont = await pg.text_content("#cont")
        checa(cont == f"{n} de {n} respondidas", "contagem: " + cont)
        await pg.reload()
        checa(await pg.text_content("#cont") == f"{n} de {n} respondidas", "respostas guardadas no navegador")
        async with pg.expect_download() as dl:
            await pg.click("#baixar")
        d = await dl.value
        checa(d.suggested_filename == "cd07b_vn6c_rotulos.csv", "nome do arquivo: " + d.suggested_filename)
        dados = Path(await d.path()).read_bytes().decode("utf-8-sig")
        linhas = list(csv.DictReader(io.StringIO(dados)))
        checa(len(linhas) == n and "noticia_video" in linhas[0], "CSV com todos os itens e a coluna noticia_video")
        v = [r for r in linhas if r["estrato"] == "video"]
        checa(all(r["noticia_video"] in ("sim", "nao") and r["completo"] == "" for r in v)
              and all(r["noticia_video"] == "" and r["completo"] == "sim" for r in linhas if r["estrato"] != "video"),
              "colunas certas por tipo de item")
        checa(linhas[0]["observacao"] == 'obs com "aspas", virgula', "observacao com aspas e virgula")
        checa(not erros, f"erros de JavaScript: {erros}")
        SAIDA.write_text(dados, encoding="utf-8-sig")
        await b.close()
    print(f"PAGINA-VN6C-TESTE: APROVADO ({ok} verificacoes; {n} itens, {vistos['video']} de video)")

asyncio.run(main())
