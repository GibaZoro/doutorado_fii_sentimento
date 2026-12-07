"""Testes do diagnostico da M1a num projeto sintetico ja com a v2 publicada (pasta dada).
1) contabilidade: uma trafilatura falsa que, so no recorte simples, perde os Paragrafos 2 e 3 -> 'perdidas' com esses
   caracteres, caminho 'p', cobertura 'mesma' < 100% e 'article'/'poda' 100%.
2) trava D2: um desc() que vaza texto da pagina faz o relatorio ser barrado (codigo 3, nada gravado).
3) sem sobrescrita: saida existente para.
4) limpeza com sha256 diferente para."""
import importlib.util, sys, types, re, shutil, subprocess
from pathlib import Path
import warnings; warnings.filterwarnings("ignore")
P = Path(sys.argv[1]); DIAG = Path(sys.argv[2]); TMP = Path(sys.argv[3])
spec = importlib.util.spec_from_file_location("D", DIAG); D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
import trafilatura as T
ok = falhas = 0
def checa(c, m):
    global ok, falhas
    if c: ok += 1; print("[ok]", m)
    else: falhas += 1; print("[FALHA]", m)
CAB = '<!DOCTYPE html><html><head><meta charset="utf-8"></head><body>'
falsa = types.ModuleType("trafilatura")
def be(html, url=None, **k):
    d = T.bare_extraction(html, url=url, **k)
    if html.startswith(CAB) and "<article>" not in html and d is not None:
        d.text = "\n".join(l for l in (d.text or "").split("\n") if not re.match(r"Paragrafo [23] ", l))
    return d
falsa.bare_extraction = be
lim, _ = D.carregar_limpeza(P, None)
col, _ = lim.carregar_coletor(P / lim.COLETOR_PADRAO, None)
import pandas as pd
meta = pd.read_csv(P / D.META_V2, dtype=str, keep_default_na=False, encoding="utf-8-sig")
x = meta[(meta.fonte == "investidor10") & (meta.url.str.endswith("noticia-3/"))].iloc[0].to_dict(); x["grupo"] = "ruim"
r, lidas = D.analisar(lim, col, falsa, P, x)
pp = r["perdidas_por_caminho"]
print("  lugar:", dict(r["lugar"]), "| perdidas:", dict(pp), "| cobertura:", r["cobertura"])
checa(set(pp) == {"p"} and r["perdidas_linhas"]["p"] == 2, "1a perdidas: 2 linhas no caminho 'p'")
checa(r["cobertura"]["mesma"] < 0.7 and r["cobertura"]["article"] == 1.0 and r["cobertura"]["poda"] == 1.0
      and r["cobertura"]["bruto"] == 1.0, "1b cobertura: mesma < 70%; article, poda e bruto 100%")
checa(r["lugar"]["removidas"] > 0 and r["lugar"]["fora"] > 0, "1c linhas removidas pelos blocos e fora do recorte contadas")
checa(r["local80"][2] in ("= recorte", "contem o recorte"), "1d menor elemento com 80% da v1 localizado")
rel = "\n".join(D.linhas_pagina(1, r, x))
checa(not D.trava_d2(rel, lidas) and "Paragrafo" not in rel, "1e relatorio da pagina sem texto (trava D2 limpa)")
lin = max(lidas, key=len)
checa(D.trava_d2(rel + "\nvazou: " + lin, lidas) != [], "1f trava D2 pega uma linha vazada inteira")
meio = " ".join(lin.split()[3:9])
checa(D.trava_d2(rel + "\nvazou: " + meio.upper() + "!", lidas) != [], "1g trava D2 pega 6 palavras seguidas do meio de uma linha")
checa(D.trava_d2(rel + "\n" + " ".join(lin.split()[3:8]), lidas) == [], "1h 5 palavras seguidas nao barram")
# 2) trava D2 no executar: desc vazando o texto do primeiro paragrafo
orig = D.desc
D.desc = lambda e: (lim.texto(e)[:200] if e.tag == "p" else orig(e))
sys.modules["trafilatura"] = falsa
a = types.SimpleNamespace(root=str(P), fontes="investidor10", n=3, semente=D.SEMENTE, saida=str(TMP / "rel_vazado.txt"), _sem_sha=True)
rc = D.executar(a)
checa(rc == 3 and not (TMP / "rel_vazado.txt").exists(), "2 trava D2 barra o relatorio (codigo 3, nada gravado)")
D.desc = orig; sys.modules["trafilatura"] = T
# 3) sem sobrescrita
(TMP / "existe.txt").write_text("x")
a.saida = str(TMP / "existe.txt")
try:
    D.executar(a); checa(False, "3 saida existente aceita")
except SystemExit as e:
    checa("sem sobrescrita" in str(e) and (TMP / "existe.txt").read_text() == "x", "3 saida existente para")
# 4) limpeza com sha256 diferente
Q = TMP / "Q"; shutil.copytree(P / "scripts", Q / "scripts")
with open(Q / "scripts" / "cd07b_limpar_textos.py", "a") as f: f.write("\n# alterado\n")
try:
    D.carregar_limpeza(Q, D.SHA_LIMPEZA); checa(False, "4 limpeza alterada aceita")
except SystemExit as e:
    checa("sha256 inesperado" in str(e), "4 limpeza alterada para")
# 5) erros numa pagina ficam nela
y = dict(x); y["warc_posicao"] = "1"
r5, _ = D.analisar(lim, col, T, P, y)
checa(r5["erro"] != "", "5a WARC ilegivel: erro registrado na pagina")
orig_ac = lim.achar_conteudo
lim.achar_conteudo = lambda doc, regra: (_ for _ in ()).throw(ValueError("falha de teste"))
r6, _ = D.analisar(lim, col, T, P, x)
lim.achar_conteudo = orig_ac
checa("na analise" in r6["erro"] and "\n".join(D.linhas_pagina(1, r6, x)).count("ERRO") == 1, "5b erro na analise registrado e o diagnostico segue")
print(f"TESTES DO DIAGNOSTICO: {'APROVADO' if not falhas else 'FALHOU'} ({ok} ok, {falhas} falha(s))")
sys.exit(1 if falhas else 0)
