import json, sys, asyncio
from playwright.sync_api import sync_playwright
pag = sys.argv[1]
R = {}
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(accept_downloads=True)
    erros = []
    pg.on("pageerror", lambda e: erros.append(str(e)))
    pg.goto("file://" + pag)
    R["diretrizes_abertas"] = pg.is_visible("#sobre")
    R["tem_tabela_diretrizes"] = pg.locator(".diretrizes table").count()
    R["titulo_v2"] = "versão 2" in pg.inner_text(".diretrizes h1")
    pg.click("#fecharDiretrizes")
    # item 1: OK CORPO FACTUAL POSITIVA NAO_PROSPECTIVA por teclado
    for k in ["1", "1", "2", "1", "2"]:
        pg.keyboard.press(k)
    R["item1_estado"] = pg.inner_text("#estadoItem")
    pg.keyboard.press("ArrowRight")
    # item 2: OK e FORA_DO_TEMA (tecla 7)
    pg.keyboard.press("1"); pg.keyboard.press("7")
    R["item2_estado"] = pg.inner_text("#estadoItem")
    qs = pg.locator(".q")
    R["item2_q3_desativados"] = qs.nth(2).locator("button:disabled").count()
    R["item2_q3_nota"] = qs.nth(2).locator(".nota").inner_text()
    R["item2_q2_ativos"] = qs.nth(1).locator("button:not([disabled])").count()
    # muda Q2 para CORPO: Q3-Q5 voltam
    qs.nth(1).locator("button").nth(0).click()
    R["item2_volta_pend"] = pg.inner_text("#estadoItem")
    qs.nth(1).locator("button").nth(6).click()   # FORA_DO_TEMA de novo
    R["item2_estado_final"] = pg.inner_text("#estadoItem")
    pg.keyboard.press("ArrowRight")
    pg.keyboard.press("2")  # CORTADA
    pg.keyboard.press("ArrowRight")
    # item 4: OK OUTRO? -> Q2 INCERTO exige observacao
    pg.keyboard.press("1"); pg.keyboard.press("8")
    R["item4_foco_obs"] = pg.evaluate("document.activeElement.id")
    pg.fill("#obs", "duvida")
    for k in ["2", "3", "2"]:
        pg.evaluate("document.activeElement.blur()")
        pg.keyboard.press(k)
    R["item4_estado"] = pg.inner_text("#estadoItem")
    R["progresso"] = pg.inner_text("#progresso")
    chave = pg.evaluate("CHAVE")
    R["chave_localstorage"] = chave
    with pg.expect_download() as dl:
        pg.click("#baixar")
    d = dl.value
    R["arquivo"] = d.suggested_filename
    R["csv"] = open(d.path(), encoding="utf-8-sig").read().splitlines()
    pg.reload()
    R["apos_recarregar"] = pg.inner_text("#progresso")
    R["erros_js"] = erros
    b.close()
print(json.dumps(R, ensure_ascii=False, indent=1))
