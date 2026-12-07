"""Mutacoes do cd07b_vn3.py: cada uma tem de reprovar o self-test."""
import subprocess, sys, os, tempfile, shutil
SRC = sys.argv[1]
s0 = open(SRC, encoding="utf-8").read()
M = [
 ("sem ritmo", "if falta > 0:\n            time.sleep(falta)", "if False:\n            time.sleep(falta)"),
 ("429 repetido nao para", "if self.n429 >= 2:", "if False:"),
 ("falhas seguidas nao param", "                if self.falhas_seguidas >= FALHAS_SEGUIDAS_MAX:\n                    raise Parada(f", "                if False:\n                    raise Parada(f"),
 ("sem cache na leitura", "c = self._ler_cache(url) if usar_cache else None", "c = None"),
 ("robots /cdx/ ignorado", "if not cdx_ok:", "if False:"),
 ("robots /web/ ignorado", "if precisa_e2 and web_ok:", "if precisa_e2:"),
 ("janela de 35 dias", "elif T - D <= JANELA:", "elif T <= D + 5 * JANELA:"),
 ("sem E2 quando E1 e tardia", 'precisa_e2 = not r["t_e1"] or parse_iso(r["t_e1"]) - D > JANELA', 'precisa_e2 = not r["t_e1"]'),
 ("titulo sempre confere", 'r["titulo_confere"] = "sim" if norm_texto(titulo) in texto_da_pagina(cap[1]) else "nao"', 'r["titulo_confere"] = "sim"'),
 ("sonda nao para", "if falhas >= 3:", "if False:"),
 ("criterio sem Wilson", "return k / n >= CRIT_P and wilson(k, n)[0] >= CRIT_WILSON", "return k / n >= CRIT_P"),
 ("titulo vaza para a tabela", 'r["e1_url"] = prim["original"]', 'r["e1_url"] = titulos.get(x["url"], "")'),
 ("avaliar sobrescreve", '    if os.path.exists(dest):\n        raise Parada(f"{SAIDA} ja existe', '    if False:\n        raise Parada(f"{SAIDA} ja existe'),
 ("sem minimo por fonte", "minimo = {f: min(MIN_FONTE, n) for f, n in nf.items()}", "minimo = {f: 0 for f in nf}"),
 ("incompletas sem limite", 'if cont["incompleto"] > MAX_INCOMPLETOS:', "if False:"),
 ("SIGTERM ignorado", "signal.signal(signal.SIGTERM, _interromper)", "signal.signal(signal.SIGTERM, signal.SIG_IGN)"),
 ("robots no cache", 'r = cli.get(f"{cli.base}/robots.txt", "robots", usar_cache=False)', 'r = cli.get(f"{cli.base}/robots.txt", "robots")'),
 ("video entra na populacao", 'if r.get("escopo") != "principal" or r.get("janela") != "dentro":', 'if r.get("janela") != "dentro":'),
]
ok = 0
for nome, a, b in M:
    if s0.count(a) != 1:
        print(f"ERRO mutacao nao aplicavel: {nome} ({s0.count(a)})"); continue
    d = tempfile.mkdtemp()
    p = os.path.join(d, "cd07b_vn3.py")
    open(p, "w", encoding="utf-8").write(s0.replace(a, b))
    try:
        r = subprocess.run([sys.executable, p, "--self-test"], capture_output=True, text=True, timeout=400)
        pega = "APROVADO" not in r.stdout
    except subprocess.TimeoutExpired:
        pega = True
    ok += pega
    print(("PEGA     " if pega else "ESCAPOU  ") + nome, flush=True)
    shutil.rmtree(d, ignore_errors=True)
print(f"MUTACOES: {ok} de {len(M)} pegas")
