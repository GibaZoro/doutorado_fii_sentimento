#!/usr/bin/env python3
"""Mutacoes no cd07b_datas.py: cada uma deve fazer o self-test reprovar. Uso: python mutar_datas.py <script> <python>"""
import os, subprocess, sys, tempfile
SCRIPT, PY = sys.argv[1], sys.argv[2]
src = open(SCRIPT, encoding="utf-8").read()
M = [
    ("janela de 8 dias", "JANELA = dt.timedelta(days=7)", "JANELA = dt.timedelta(days=8)"),
    ("U1 com 1 h", "ATUALIZADA_H = 24 ", "ATUALIZADA_H = 1 "),
    ("regra do prefixo estrita", "return paginas is not None and paginas * NOTICIAS_POR_PAGINA <= n_noticias",
     "return paginas is not None and paginas * NOTICIAS_POR_PAGINA < n_noticias"),
    ("chave sem tirar a barra", 'return (host_de(u) + urllib.parse.unquote(p.path)).lower().rstrip("/")',
     'return (host_de(u) + urllib.parse.unquote(p.path)).lower()'),
    ("urlkey com parametros aceito", 'if "?" in k or ")" not in k:', 'if ")" not in k:'),
    ("pagina aceita qualquer status", 'if len(p) >= 3 and p[2] == "200" and', 'if len(p) >= 3 and'),
    ("prefixo guarda a captura mais nova", "if u not in menor or ts < menor[u]:", "if u not in menor or ts > menor[u]:"),
    ("endereco final fora do prefixo ignorado", "    return kf != chave(x[\"url\"]) and not kf.startswith", "    return False and not kf.startswith"),
    ("modo exato sem o endereco final", 'else [x["url"]] + ([x["url_final"]] if chave(x["url_final"]) != chave(x["url"]) else [])',
     'else [x["url"]]'),
    ("anterior sem a folga de 1 dia", '"anterior": int(T is not None and T < D - ANTES)', '"anterior": int(T is not None and T < D)'),
    ("conferencia aceita diferenca", "        if a == b:\n            iguais += 1", "        if True:\n            iguais += 1"),
    ("sem limite de incompletas", 'if cont["incompleta"] > MAX_INCOMPLETAS:', 'if False:'),
    ("populacao com o escopo video", 'if r.get("escopo") != "principal" or r.get("janela") != "dentro":', 'if r.get("janela") != "dentro":'),
    ("available_at_evidencia = T", '"available_at_evidencia_utc": "" if T is None else (T + JANELA).isoformat()}',
     '"available_at_evidencia_utc": "" if T is None else T.isoformat()}'),
    ("sem ritmo", "                if agora >= alvo:\n", "                if True:\n"),
    ("sem descompactar gzip", 'if enc == "gzip" and corpo:', 'if False:'),
    ("sem conferir os metadados", 'if (man.get("outputs_sha256") or {}).get("cd07b_textos_meta.csv") != sha_meta:', 'if False:'),
    ("avaliar sobrescreve", "    if os.path.exists(dest):\n        raise Parada(f\"{SAIDA} ja existe; nada foi gravado\")", "    if False:\n        pass"),
    ("429 so na terceira", "segunda = self.n429 >= 2", "segunda = self.n429 >= 3"),
    ("horizonte nao atualizado", "                    if ts > horizonte:\n                        horizonte = ts", "                    if False:\n                        horizonte = ts"),
    ("modo sempre prefixo", 'modo = "prefixo" if usa_prefixo(pg, len(c["noticias"])) else "exato"', 'modo = "prefixo" if pg is not None else "exato"'),
    ("pagina com falha nao marca incompleto", "                if linhas is None:\n                    completo = 0\n                    continue",
     "                if linhas is None:\n                    continue"),
    ("grupo pequeno vira prefixo", "        if s and len(xs) >= MIN_GRUPO:", "        if s:"),
    ("regra antiga do prefixo (x20)", "NOTICIAS_POR_PAGINA = 1 ", "NOTICIAS_POR_PAGINA = 20 "),
    ("previa sem a pagina de teste", "        lin = cli.pagina(g[\"prefixo\"], 0)\n        t_pag", "        lin = []\n        t_pag"),
    ("cache grava pagina com erro", "if usar_cache and (status == 200 or not cache_so_200):", "if usar_cache:"),
    # R1 (1.0.2)
    ("sonda sem repetir", "for k in range(1, SONDA_TENTATIVAS + 1):", "for k in range(1, 2):"),
    ("sonda que falha vira modo individual", '    if falhas:\n        raise Parada(f"a sonda falhou', '    if False:\n        raise Parada(f"a sonda falhou'),
    ("cache devolve resposta nao-200", "if c is not None and (c[0] == 200 or not cache_so_200):", "if c is not None:"),
    ("paralelo ignorado (sempre serial)", "    if paralelo <= 1:\n", "    if True:\n"),
    ("previsao sem janela", "        while len(self.hist) > 2 and t - self.hist[1][0] >= ETA_JANELA_S:", "        while False:"),
    ("4xx da sonda tratado como falha", '("sem_paginacao" if 400 <= r[0] < 500 else "falha")', '"falha"'),
    ("429 sem pausa para todos", "                        self.pausa_ate = max(self.pausa_ate, time.monotonic() + self.espera_429)", "                        pass"),
    ("parada sem o codigo do erro", 'f"{FALHAS_SEGUIDAS_MAX} pedidos seguidos falharam (ultimo: {self.ultimo_erro}); "', 'f"{FALHAS_SEGUIDAS_MAX} pedidos seguidos falharam; "'),
]
escapou = []
for nome, a, b in M:
    if src.count(a) != 1:
        print(f"ERRO  mutacao '{nome}': trecho achado {src.count(a)} vezes")
        escapou.append(nome)
        continue
    d = tempfile.mkdtemp(prefix="mut_datas_")
    p = os.path.join(d, "cd07b_datas.py")
    open(p, "w", encoding="utf-8").write(src.replace(a, b))
    try:
        r = subprocess.run([PY, p, "--self-test"], capture_output=True, text=True, timeout=240)
        pego = r.returncode != 0 or "APROVADO" not in r.stdout
    except subprocess.TimeoutExpired:
        pego = True
    print(("pega  " if pego else "ESCAPOU ") + nome)
    if not pego:
        escapou.append(nome)
print(f"MUTACOES DATAS: {len(M) - len(escapou)} de {len(M)} pegas" + (" (escaparam: " + "; ".join(escapou) + ")" if escapou else ""))
sys.exit(1 if escapou else 0)
