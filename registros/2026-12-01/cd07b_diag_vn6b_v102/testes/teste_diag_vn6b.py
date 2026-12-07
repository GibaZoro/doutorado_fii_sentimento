"""Testes do diagnostico da V-N6b 1.0.2 num projeto sintetico montado aqui, com resposta conhecida.
Uso: python teste_diag_vn6b.py <diag.py> <pasta_scripts_com_limpeza_e_coletor> <pasta_temporaria>
3 fontes x 12 paginas do corpus (+1 fora do corpus), WARC proprio, textos v1/v3, V-N6b (10 itens, 6 observacoes) e
1a rodada (6 itens, 3 repetidos). Confere cada parte do relatorio com o valor esperado, a trava D2, a falta de
sobrescrita, o sha256 da limpeza, a falta da 1a rodada, a avaliacao de outra v3 e um WARC ilegivel."""
import csv, gzip, importlib.util, io, re, shutil, sys, types, contextlib
from pathlib import Path
import warnings; warnings.filterwarnings("ignore")
DIAG, SCR, TMP = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
spec = importlib.util.spec_from_file_location("D", DIAG); D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
import pandas as pd
ok = falhas = 0
def checa(c, m):
    global ok, falhas
    if c: ok += 1; print("[ok]", m)
    else: falhas += 1; print("[FALHA]", m)

NEWS = "Inscreva-se na nossa newsletter e receba as notícias do dia no seu e-mail"
NEWS2 = "Cadastre-se e receba gratuitamente o resumo semanal dos fundos no seu e-mail"
CONTA = "Abra sua conta na corretora parceira e invista agora com taxa zero no fundo {i}"
LEIA = "Leia também: fundo {i} anuncia dividendos recordes neste mês de novembro"
AVISO = "Este conteúdo não constitui recomendação de compra ou venda de ativos financeiros"
RODAPE = "Todos os direitos reservados ao portal de teste de notícias financeiras 2026"
CONTA_A = "Clique aqui e baixe o app da corretora para investir em fundos imobiliários {i}"
REDES = "Siga o nosso canal no Telegram para receber os alertas de mercado {i}"
GRAT = "Baixe agora gratuitamente a planilha de controle de dividendos dos fundos {i}"
NAV = "Inicio do portal financeiro brasileiro com as cotações de hoje"
TAB = "0,0% 0,0% 0,0% 0,0% 0,0% 0,0% 0,0% 0,0%"
CAT = "Logísticos/Industriais"
def par(f, i, k): return f"Parágrafo {k} da notícia {i} de {f}: o fundo imobiliário informou aos cotistas que a vacância caiu e os contratos {i}-{k} foram renegociados."

def montar(raiz: Path):
    if raiz.exists(): shutil.rmtree(raiz)
    (raiz / "scripts").mkdir(parents=True)
    for n in ("cd07b_limpar_textos.py", "cd07b_coletar_portais.py"): shutil.copy(SCR / n, raiz / "scripts" / n)
    st = raiz / "data/text_corpus/staging"
    for d in ("cd07b_textos_v1", "cd07b_textos_v3", "cd07b_vn6b", "cd07b_vn6b_amostra", "cd07b_vn6_v1"): (st / d).mkdir(parents=True)
    wrel = "data/text_corpus/raw/portais/x/teste.warc.gz"; (raiz / wrel).parent.mkdir(parents=True)
    warc = open(raiz / wrel, "wb")
    paginas = {}
    def pagina(f, i, url, corpo3, corpo1, html_extra, janela="dentro"):
        # corpo3/corpo1: listas de (linha, classe_do_bloco ou "") na ordem do texto; html_extra ja vai no HTML
        blocos = "".join((f'<div class="{c}"><p>{l}</p></div>' if c else f"<p>{l}</p>") for l, c in html_extra)
        if f == "capitalizo":
            meio = f'<article class="post"><div class="elementor-widget-theme-post-content">{blocos}</div></article>'
        elif f == "daytradebrasil":
            meio = f'<article class="post"><div class="entry-content">{blocos}</div></article>'
        else:
            meio = f'<div class="materia"><div class="corpo">{blocos}</div></div>'
        html = (f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>t</title></head><body>'
                f'<nav class="menu"><a href="/">{NAV}</a></nav>{meio}<footer class="rodape"><p>{RODAPE}</p></footer></body></html>')
        bloco = b"HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\n\r\n" + html.encode("utf-8")
        reg = b"WARC/1.0\r\nWARC-Type: response\r\nContent-Length: %d\r\n\r\n" % len(bloco) + bloco + b"\r\n\r\n"
        gz = gzip.compress(reg); pos = warc.tell(); warc.write(gz)
        paginas[url] = {"url": url, "fonte": f, "janela": janela, "nao_html": "0", "erro_extracao": "", "warc_arquivo": wrel,
                        "warc_posicao": str(pos), "warc_tamanho": str(len(gz)), "sha256_original": "",
                        "t3": "\n".join(corpo3), "t1": "\n".join(corpo1)}
    for f in ("capitalizo", "alfa", "daytradebrasil"):
        for i in range(12):
            ps = [par(f, i, k) for k in (1, 2, 3)]
            if f == "capitalizo":
                url = f"https://capitalizo.com.br/noticia-{i}/"
                if i in (0, 1, 2):
                    h = [(ps[0], ""), (ps[1], ""), (ps[2], ""), (NEWS, "newsletter-box")]; t3 = ps + [NEWS]
                    t1 = t3 + ([RODAPE] if i == 0 else [])
                elif i == 3:
                    c = CONTA.format(i=i); h = [(ps[0], ""), (c, "banner-ad"), (ps[1], ""), (ps[2], "")]; t3 = [ps[0], c, ps[1], ps[2]]; t1 = t3
                elif i == 4:
                    c = LEIA.format(i=i); h = [(ps[0], ""), (ps[1], ""), (ps[2], ""), (c, "")]; t3 = ps + [c]; t1 = t3
                elif i == 5:
                    h = [(ps[0], ""), (ps[1], ""), (ps[2], ""), (AVISO, "")]; t3 = ps + [AVISO]; t1 = t3
                elif i == 6:
                    h = [(ps[0], ""), (ps[1], ""), (ps[2], ""), (NEWS2, "newsletter-box")]; t3 = ps; t1 = ps + [NEWS2]
                elif i == 9:
                    h = [(p, "") for p in ps] + [(TAB, "")]; t3 = t1 = ps + [TAB]
                else:
                    h = [(p, "") for p in ps]; t3 = t1 = ps
            elif f == "alfa":
                url = f"https://alfa.com.br/logisticos-industriais/noticia-{i}/"
                if i <= 5:
                    h = [(ps[0], ""), ("Publicidade", "ad-slot"), (ps[1], ""), (ps[2], "")]; t3 = t1 = [ps[0], "Publicidade", ps[1], ps[2]]
                elif i == 6:
                    c = CONTA_A.format(i=i); h = [(ps[0], ""), (c, ""), (ps[1], ""), (ps[2], "")]; t3 = t1 = [ps[0], c, ps[1], ps[2]]
                elif i == 7:
                    c = REDES.format(i=i); h = [(p, "") for p in ps] + [(c, "")]; t3 = t1 = ps + [c]
                elif i == 10:
                    h = [(p, "") for p in ps] + [(CAT, "")]; t3 = t1 = ps + [CAT]
                else:
                    h = [(p, "") for p in ps]; t3 = t1 = ps
            else:
                url = (f"https://daytradebrasil.com.br/aprenda/o-que-e-fundo-imobiliario/" if i == 0 else
                       "https://daytradebrasil.com.br/como-investir-em-fiis-guia-completo/" if i == 1 else
                       f"https://daytradebrasil.com.br/2026/11/noticia-{i}/")
                if i == 2:
                    c = GRAT.format(i=i); h = [(ps[0], ""), (ps[1], ""), (c, "cta-box"), (ps[2], "")]; t3 = t1 = [ps[0], ps[1], c, ps[2]]
                else:
                    h = [(p, "") for p in ps]; t3 = t1 = ps
            pagina(f, i, url, t3, t1, h, janela="sem_data" if (f == "daytradebrasil" and i == 0) else "dentro")
    # fora do corpus: nao entra na parte D
    pagina("alfa", 12, "https://alfa.com.br/logisticos-industriais/noticia-12/", [NEWS], [NEWS], [(NEWS, "newsletter-box")], janela="fora")
    warc.close()
    pq = pd.DataFrame([{"url": u, "titulo": "t", "texto": p["t1"]} for u, p in paginas.items()])
    pq.to_parquet(st / "cd07b_textos_v1/cd07b_textos.parquet", index=False)
    pd.DataFrame([{"url": u, "fonte": p["fonte"], "titulo": "t", "texto": p["t3"]} for u, p in paginas.items()]).to_parquet(
        st / "cd07b_textos_v3/cd07b_textos.parquet", index=False)
    campos = ["url", "fonte", "janela", "nao_html", "erro_extracao", "warc_arquivo", "warc_posicao", "warc_tamanho", "sha256_original"]
    escreve(st / "cd07b_textos_v3/cd07b_textos_meta.csv", campos, [{k: p[k] for k in campos} for p in paginas.values()])
    u = lambda f, i: [k for k, p in paginas.items() if p["fonte"] == f and (f"noticia-{i}/" in k or (f == "daytradebrasil" and i == 0 and "aprenda" in k))][0]
    res = [("001", "principal", "capitalizo", u("capitalizo", 0), "sim", "sim", "sim", "0", "propaganda da newsletter no fim"),
           ("002", "principal", "capitalizo", u("capitalizo", 3), "sim", "sim", "sim", "0", "anúncio de corretora no meio do texto"),
           ("003", "principal", "capitalizo", u("capitalizo", 5), "sim", "nao", "sim", "1", ""),
           ("004", "principal", "capitalizo", u("capitalizo", 7), "sim", "sim", "sim", "0", "menu do site no início"),
           ("005", "principal", "alfa", u("alfa", 0), "sim", "sim", "sim", "0", ""),
           ("006", "principal", "alfa", u("alfa", 6), "sim", "nao", "sim", "1", ""),
           ("007", "principal", "alfa", u("alfa", 8), "sim", "nao", "sim", "1", ""),
           ("008", "principal", "daytradebrasil", u("daytradebrasil", 0), "nao_noticia", "nao", "sim", "0", "vídeo educativo, não é notícia"),
           ("009", "extra_regra_site", "daytradebrasil", u("daytradebrasil", 2), "sim", "sim", "sim", "0", "propaganda de planilha grátis"),
           ("010", "extra_regra_site", "daytradebrasil", u("daytradebrasil", 5), "nao", "nao", "sim", "0", "texto cortado no meio")]
    cr = ["item", "estrato", "fonte", "url", "completo", "lixo", "titulo_ok", "ok"]
    escreve(st / "cd07b_vn6b/cd07b_vn6_resultado.csv", cr, [dict(zip(cr, r[:8])) for r in res])
    escreve(st / "cd07b_vn6b/cd07b_vn6_observacoes.csv", ["item", "fonte", "url", "observacao"],
            [{"item": r[0], "fonte": r[2], "url": r[3], "observacao": r[8]} for r in res if r[8]])
    escreve(st / "cd07b_vn6b_amostra/cd07b_vn6_amostra.csv", ["item", "estrato", "fonte", "url"],
            [dict(zip(["item", "estrato", "fonte", "url"], r[:4])) for r in res])
    r1 = [("101", "principal", "capitalizo", u("capitalizo", 0), "sim", "nao", "sim", "1"),
          ("102", "principal", "capitalizo", u("capitalizo", 3), "sim", "nao", "sim", "1"),
          ("103", "principal", "alfa", u("alfa", 6), "sim", "nao", "sim", "1"),
          ("104", "principal", "alfa", u("alfa", 9), "sim", "nao", "sim", "1"),
          ("105", "principal", "capitalizo", u("capitalizo", 8), "sim", "sim", "sim", "0"),
          ("106", "principal", "daytradebrasil", u("daytradebrasil", 3), "sim", "nao", "sim", "1"),
          ("107", "principal", "capitalizo", u("capitalizo", 6), "sim", "nao", "sim", "1")]
    escreve(st / "cd07b_vn6_v1/cd07b_vn6_resultado.csv", cr, [dict(zip(cr, r)) for r in r1])
    return paginas

def escreve(p, campos, linhas):
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=campos, quoting=csv.QUOTE_ALL); w.writeheader(); w.writerows(linhas)

def rodar(raiz, saida, sem_sha=False):
    a = types.SimpleNamespace(root=str(raiz), saida=str(saida), _sem_sha=sem_sha)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
        try:
            rc = D.executar(a)
        except SystemExit as e:
            rc = e
    return rc, buf.getvalue()

# ---------------------------------------------------------------- 0) padroes (unidade)
cas = {"NEWSLETTER": ["Assine a nossa newsletter gratuita", "Inscreva-se e receba as análises"],
       "LEIA_TAMBEM": ["Leia também: FII anuncia emissão", "Notícias relacionadas", "Posts relacionados: outro fundo"],
       "CONTA_CORRETORA": ["Abra sua conta grátis", "Clique aqui para saber mais", "Use o cupom FII10"],
       "MATERIAL_GRATUITO": ["Baixe gratuitamente o e-book", "Planilha gratuita de dividendos", "Curso grátis de FIIs"],
       "REDES_SOCIAIS": ["Siga a gente no Instagram", "Entre no nosso canal do WhatsApp"],
       "PUBLICIDADE": ["PUBLICIDADE", "Continua depois da publicidade"],
       "AVISO_LEGAL": ["Este texto não é uma recomendação de investimento", "Conteúdo de caráter meramente informativo"],
       "COMENTARIOS": ["3 comentários", "Deixe seu comentário"],
       "COTACOES": ["IFIX 3.250,12 +0,5%", "Dólar R$ 5,12"]}
pos = all(k in D.categorias(D.norm_pad(t)) for k, ts in cas.items() for t in ts)
checa(pos, "0a cada tipo reconhece os seus exemplos (com acento, maiusculas e pontuacao)")
neg = ["O fundo fez uma oferta pública de cotas com desconto sobre o valor patrimonial",
       "O relatório gerencial mostrou aumento da vacância", "A assinatura do contrato de locação foi concluída",
       "O IFIX sobe 0,5% no dia", "A gestora disse que vai rever a carteira do fundo", "Confira a seguir os números do trimestre"]
checa(all(not D.categorias(D.norm_pad(t)) for t in neg), "0b frases de noticia comuns nao casam com nenhum tipo")
checa(D.posicao(0, 10) == "inicio" and D.posicao(9, 10) == "fim" and D.posicao(5, 10) == "meio", "0c posicao inicio/meio/fim")
checa(D.tema_obs("vídeo educativo, não é notícia") == ["VIDEO", "NAO_NOTICIA"] and D.tema_obs("x y") == ["OUTRO"]
      and D.tema_obs("") == [], "0d temas das observacoes")
checa(D.primeiro_trecho("https://a.com/como-investir-em-fiis-guia/") == "(so o titulo)"
      and D.primeiro_trecho("https://a.com/aprenda/x/") == "aprenda"
      and D.primeiro_trecho("https://a.com/um-trecho-muito-longo-com-palavras/x/") == "(trecho longo)", "0e primeiro trecho do endereco sem slug")
lin = "O fundo imobiliário informou aos cotistas que a vacância do portfólio caiu bastante"
checa(D.trava_d2("x " + " ".join(D.norm_pad(lin).split()[2:8]).upper() + "!", [lin])[0] == 1
      and D.trava_d2("x " + " ".join(D.norm_pad(lin).split()[2:7]), [lin])[0] == 0
      and D.trava_d2("relatorio: fundo imobiliario informou aos cotistas", ["Fundo imobiliário informou aos cotistas"])[0] == 1,
      "0f trava: 6 palavras seguidas barram (sem acento/maiusculas), 5 nao; linha curta inteira barra")
relz = "D. CORPUS\n    x 12 0 (0) 0 (0) 0 (0) 0 (0)\n"
a_, c_, d_ = D.trava_d2(relz, ["0,0% 0,0% 0,0% 0,0% 0,0% 0,0%"])
checa(a_ == 0 and c_ == 1 and d_["regra_100"]["so_numeros"] == 1, "0g linha so de numeros: a regra 1.0.0 barraria, a 1.0.1 nao")
lx = "O fundo XPML11 pagou R$ 0,80 por cota aos cotistas em 2026"
checa(D.trava_d2("A. X\nvazou " + D.norm_pad(lx), [lx])[0] == 1, "0h linha com palavras e numeros vazada inteira e barrada")
checa(D.trava_d2("A. X\npublicidade e mais", ["Publicidade 2026 12 01 10:00"])[0] == 0
      and D.trava_d2("A. X\nnoticias relacionadas ao fundo", ["Notícias relacionadas ao fundo 2026"])[0] == 1,
      "0i linha curta: so conta com 20 ou mais caracteres nas palavras")
a_, _, d_ = D.trava_d2("A. X\nnada\nD. CORPUS\nvazou " + D.norm_pad(lin), [lin])
checa(a_ == 1 and d_["por_parte"] == {"D": 1} and d_["por_tipo"] == {"janela": 1}, "0j trava diz a parte do relatorio, sem texto")
a_, _, d_ = D.trava_d2("A. X\nnada\nG. ENDERECO\n    alfa: 1; logisticos-industriais 12", ["Logísticos/Industriais"])
checa(a_ == 1 and d_["por_parte"] == {"G": 1} and d_["por_tipo"] == {"linha inteira": 1}, "0k linha curta inteira: a trava diz a parte (G)")

# ---------------------------------------------------------------- 1) relatorio completo
R = TMP / "P"; pags = montar(R)
rc, out = rodar(R, TMP / "rel1.txt")
rel = (TMP / "rel1.txt").read_text(encoding="utf-8") if (TMP / "rel1.txt").exists() else ""
checa(rc == 0 and rel, "1a roda e grava o relatorio (codigo 0)")
def tem(*pads): return all(re.search(p, rel) for p in pads)
bl = lambda t: re.escape(t)
secA = rel.split("A1b.")[0]; secA1b = rel.split("A1b.")[1].split("A2.")[0] if "A1b." in rel else ""
checa(re.search(r"rotulo lixo sim\s+4\s+1", secA) and re.search(r"rotulo lixo nao\s+1\s+4", secA), "1b A1 2x2 de todos: 4/1 e 1/4")
checa(re.search(r"rotulo lixo sim\s+3\s+1", secA1b) and re.search(r"rotulo lixo nao\s+1\s+3", secA1b), "1c A1b 2x2 da principal: 3/1 e 1/3")
checa(tem(r"NEWS\s+1 \|\s+0\s+linhas: fim 1", r"AVISO\s+0 \|\s+1", r"CONTA\s+1 \|\s+1\s+linhas: meio 2"), "1d A2 por tipo e posicao")
checa(tem(r"item 001 \| capitalizo \| principal \| completo sim \| lixo sim \| titulo sim \| \d+ car\. \| v3: NEWS x1 \(fim 1\) \| \d+% \| v1: NEWS x1; AVISO x1 \| obs: PROPAGANDA")
      and "item 003" not in rel.split("A3.")[1].split("A4.")[0] and "item 006" not in rel.split("A3.")[1].split("A4.")[0],
      "1e A3 so reprovados; item 001 com tipos, posicao, v1 e tema")
checa(tem(r"A4\. Lixo sim sem nenhum padrao: 1 item\(ns\): 004 \(capitalizo; obs: MENU_RODAPE\)",
          r"A5\. Lixo nao com padrao: 1 item\(ns\): 006 \(alfa: CONTA x1\)"), "1f A4 (lixo sem padrao) e A5 (padrao sem lixo)")
checa(tem(r"PROPAGANDA\s+3 \|", r"MENU_RODAPE\s+1 \|", r"VIDEO\s+1 \|", r"NAO_NOTICIA\s+1 \|", r"CORTADO\s+1 \|",
          r"B\. OBSERVACOES: 6 item"), "1g B temas das observacoes contados")
checa(tem(r"capitalizo / NEWS: 1 linha\(s\); achadas 1; article 1; regra 1 de 1; sugestivo 1",
          r"1x article\.post > div\.elementor-widget-theme-post-co > div\.newsletter-box > p",
          r"alfa / PUBL: 1 linha\(s\); achadas 1; article 0; regra sem regra; sugestivo 1",
          r"daytradebrasil / GRAT: 1 linha\(s\); achadas 1; article 1; regra 1 de 1; sugestivo 1"), "1h C caminho, article, regra e classe sugestiva")
checa(tem(r"capitalizo: div\.newsletter-box: 1 pag\.; com padrao 1; boas 0 de 3",
          r"alfa: div\.corpo: 1 pag\.; com padrao 1; boas 3 de 3",
          r"capitalizo: div\.elementor-widget-theme-post-co: 1 pag\.; com padrao 1; boas 3 de 3",
          r"erro de leitura do HTML: 0"), "1i C2 texto bom que sairia junto com o seletor")
linD = lambda f: next((l for l in rel.split("D. CORPUS")[1].split("\n") if l.strip().startswith(f + " ")), "")
cab = next(l for l in rel.split("D. CORPUS")[1].split("\n") if "lixo(def)" in l).split()
ci = lambda k: cab.index(k)
cel = lambda f, k: re.findall(r"\d+ \(\d+\)|\S+", linD(f).strip())[ci(k)]
checa("D. CORPUS INTEIRO (36 paginas" in rel and cel("capitalizo", "pag.") == "12" and cel("capitalizo", "lixo(def)") == "5 (6)"
      and cel("capitalizo", "NEWS") == "3 (4)" and cel("capitalizo", "AVISO") == "1 (2)" and cel("alfa", "PUBL") == "6 (6)"
      and cel("alfa", "lixo(def)") == "8 (8)" and cel("TOTAL", "pag.") == "36" and cel("TOTAL", "lixo(def)") == "14 (15)",
      "1j D corpus por fonte, v3 (v1), sem a pagina fora do corpus")
checa(tem(r"capitalizo / NEWS \(limite 5\): unica 0 \(0\); quase molde 1 \(3\); limite ou acima 0 \(0\); curtas 0",
          r"alfa / PUBL: so linhas curtas: 6", r"capitalizo / CONTA \(limite 5\): unica 1 \(1\)"), "1k E repeticao: quase molde e curtas")
checa(tem(r"F1\.[^\n]*\n[^\n]*\n\s+rotulo lixo sim\s+0\s+1\n\s+rotulo lixo nao\s+4\s+2",
          r"ok rotulado 6 de 7 \(86%; Wilson inf\. 0\.487\); cenario pessimista[^\n]*: 2 de 7 \(29%",
          r"Paginas sorteadas nas duas rodadas: 3", r"lixo \(1a rodada -> V-N6b\): nao -> nao: 1, nao -> sim: 2"),
      "1l F 1a rodada: 2x2, cenario, paginas repetidas e deriva")
checa(tem(r"G1\.[^\n]*outras/sem educ: 9, nao_noticia/educ: 1",
          r"item 008 \| daytradebrasil \| trechos no caminho: 2 \| educativo sim \| ano no endereco nao \| janela sem_data",
          r"daytradebrasil: 2 de 12 \(17%\); 2; 1; 10", r"capitalizo: 0 de 12 \(0%\); 0; 12; 0", r"alfa: 0 de 12 \(0%\); 1; 0; 0")
      and "logisticos" not in rel and "aprenda" not in rel, "1m G sem URL e sem trechos do endereco")
proib = ["http", "logisticos", "inscreva", "corretora parceira", "telegram", "planilha de controle", "propaganda da newsletter",
         "cortado no meio", "portal financeiro", "renegociados", "direitos reservados"]
checa(not any(p in rel.lower() for p in proib), "1n relatorio sem texto de pagina, de observacao, de HTML e sem URL")
checa("Trava D2: nenhuma linha" in out and "A1." in out and "C. HTML" not in out, "1o tela: A e B, trava limpa")
checa(re.search(r"pela regra 1\.0\.0 seriam (\d+) linha\(s\): \1 so com numeros e 0 com letras", out) is not None
      and "pela regra 1.0.0 seriam 0 " not in out, "1q a tabela so de numeros da pagina bateria na regra 1.0.0 e passa na 1.0.1")
checa(D.SHA_PADROES[:12] in rel and len(D.SHA_PADROES) == 64, "1p sha256 dos padroes no relatorio")

# ---------------------------------------------------------------- 2) trava D2 no executar
orig = D.fmt_cats
D.fmt_cats = lambda c, p=None: orig(c, p) + " " + par("capitalizo", 3, 2)
rc, out = rodar(R, TMP / "rel_vaz.txt"); D.fmt_cats = orig
checa(rc == 3 and not (TMP / "rel_vaz.txt").exists() and "TRAVA D2" in out, "2a texto de pagina vazado: codigo 3, nada gravado")
checa(re.search(r"por parte do relatorio: A \d+ \| por tipo: janela \d+", out) is not None, "2d trava barrada mostra a parte (A) e o tipo, sem texto")
orig_t = D.tema_obs
D.tema_obs = lambda t: [t.upper()] if t else []
rc, out = rodar(R, TMP / "rel_vaz2.txt"); D.tema_obs = orig_t
checa(rc == 3 and not (TMP / "rel_vaz2.txt").exists(), "2b observacao vazada: codigo 3, nada gravado")
orig_d = D.desc
D.desc = lambda e: (re.sub(r"\W+", "_", D.norm_pad("".join(e.itertext()))[:200]) if e.tag == "nav" else orig_d(e))
orig_cp = D.caminho_pagina
D.caminho_pagina = lambda e, niveis=3: D.norm_pad("".join(e.getroottree().getroot().find(".//nav").itertext()))
rc, out = rodar(R, TMP / "rel_vaz3.txt"); D.desc = orig_d; D.caminho_pagina = orig_cp
checa(rc == 3 and not (TMP / "rel_vaz3.txt").exists(), "2c texto do HTML (menu, fora da extracao) vazado: codigo 3")

# ---------------------------------------------------------------- 3) sem sobrescrita
(TMP / "existe.txt").write_text("x")
rc, _ = rodar(R, TMP / "existe.txt")
checa(isinstance(rc, SystemExit) and "sem sobrescrita" in str(rc) and (TMP / "existe.txt").read_text() == "x", "3a saida existente para")
orig_tr = D.trava_d2
def tr_cria(rel_, linhas_, k=D.PALAVRAS_TRAVA):
    (TMP / "corrida.txt").write_text("x"); return orig_tr(rel_, linhas_, k)
D.trava_d2 = tr_cria
try:
    rc, _ = rodar(R, TMP / "corrida.txt"); pegou = False
except FileExistsError:
    pegou = True
D.trava_d2 = orig_tr
checa(pegou and (TMP / "corrida.txt").read_text() == "x", "3b arquivo criado durante a execucao nao e sobrescrito")

# ---------------------------------------------------------------- 4) limpeza alterada
Q = TMP / "Q"; montar(Q)
with open(Q / "scripts/cd07b_limpar_textos.py", "a") as f: f.write("\n# alterado\n")
rc, _ = rodar(Q, TMP / "rel4.txt")
checa(isinstance(rc, SystemExit) and "sha256 inesperado" in str(rc) and not (TMP / "rel4.txt").exists(), "4 limpeza com sha256 diferente para")

# ---------------------------------------------------------------- 5) sem a 1a rodada
shutil.rmtree(Q); montar(Q); (Q / D.AVAL_1 / "cd07b_vn6_resultado.csv").unlink()
rc, _ = rodar(Q, TMP / "rel5.txt"); r5 = (TMP / "rel5.txt").read_text() if (TMP / "rel5.txt").exists() else ""
checa(rc == 0 and "resultado da 1a rodada nao encontrado" in r5 and "vn6_v1_resultado (1a rodada): nao encontrada" in r5, "5 sem a 1a rodada: parte F avisa e o resto roda")

# ---------------------------------------------------------------- 6) avaliacao de outra v3
shutil.rmtree(Q); montar(Q)
lin6 = list(csv.DictReader(open(Q / D.AVAL_B / "cd07b_vn6_resultado.csv", encoding="utf-8-sig")))
lin6[1]["url"] = "https://capitalizo.com.br/nao-existe/"
escreve(Q / D.AVAL_B / "cd07b_vn6_resultado.csv", list(lin6[0]), lin6)
rc, _ = rodar(Q, TMP / "rel6.txt")
checa(isinstance(rc, SystemExit) and "sem texto ou meta na v3" in str(rc) and not (TMP / "rel6.txt").exists(), "6 item da V-N6b fora da v3 para")

# ---------------------------------------------------------------- 7) WARC ilegivel numa pagina
shutil.rmtree(Q); montar(Q)
m7 = list(csv.DictReader(open(Q / D.TEXTOS_V3 / "cd07b_textos_meta.csv", encoding="utf-8-sig")))
for x in m7:
    if "noticia-2/" in x["url"] and x["fonte"] == "daytradebrasil": x["warc_posicao"] = "1"
escreve(Q / D.TEXTOS_V3 / "cd07b_textos_meta.csv", list(m7[0]), m7)
rc, _ = rodar(Q, TMP / "rel7.txt"); r7 = (TMP / "rel7.txt").read_text() if (TMP / "rel7.txt").exists() else ""
checa(rc == 0 and re.search(r"erro de leitura do HTML: 1 \(009 \(\w+\)\)", r7) and "daytradebrasil / GRAT" not in r7.split("C2.")[0],
      "7 WARC ilegivel: erro na pagina, o diagnostico segue")
print(f"TESTES DO DIAGNOSTICO DA V-N6b: {'APROVADO' if not falhas else 'FALHOU'} ({ok} ok, {falhas} falha(s))")
sys.exit(1 if falhas else 0)
