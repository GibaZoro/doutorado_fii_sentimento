import subprocess, sys, pathlib, tempfile, os
src = pathlib.Path("scripts/cd07b_coletar_portais.py").read_text()
M = [
 ("F2a sem sorteio", "    random.Random(semente_dominio(dominio)).shuffle(lst)\n", "    pass\n"),
 ("F1a aceita API depois", 'if r.get("janela") == "depois" and r.get("data_origem") == "sitemap_lastmod":', 'if r.get("janela") == "depois":'),
 ("404 vira falha", '    if st in (404, 410):\n        return "removida", info', '    if st in (404, 410):\n        return "falha", info'),
 ("sem as 12 h", "HORAS_ENTRE_PASSADAS = 12.0", "HORAS_ENTRE_PASSADAS = 0.0"),
 ("4 passadas", "MAX_PASSADAS = 3 ", "MAX_PASSADAS = 4 "),
 ("passada interrompida nao continua", "        alvo = p                                     # passada", "        alvo = p + 1                                 # passada"),
 ("API depois do JSON-LD", '    for origem, campo in (("api_wp", "data_api_utc"), ("jsonld_artigo", "data_jsonld_artigo_utc"),',
                           '    for origem, campo in (("jsonld_artigo", "data_jsonld_artigo_utc"), ("api_wp", "data_api_utc"),'),
 ("JSON-LD da pagina antes do artigo", '    return {"artigo_pub": primeiro(artigos, "datePublished"), "outro_pub": primeiro(outros, "datePublished"),',
                                       '    return {"artigo_pub": primeiro(outros, "datePublished"), "outro_pub": primeiro(artigos, "datePublished"),'),
 ("normalizacao sem NFC", '    s = unicodedata.normalize("NFC", s)\n    return RE_ESPACO', '    return RE_ESPACO'),
 ("trecho repetido com 90%", "FRACAO_TRECHO = 0.20", "FRACAO_TRECHO = 0.90"),
 ("robots ignorado na fase 2", '        r, linha = col.pedir(u, "noticia")\n        if r is None and linha is None:\n            break',
                               '        r, linha = col.pedir(u, "noticia", checar_robots=False)\n        if r is None and linha is None:\n            break'),
 ("plano gravado nao conferido", "            if sha256_arquivo(plano_p) != plano_sha:", "            if False:"),
 ("V-N7 nao confere o sha256", "_sha_ok=int(sha256_bytes(payload) == sha_esp)", "_sha_ok=1"),
 ("texto na tabela sem texto", '    meta = [{k: x.get(k, "") for k in CAMPOS_TEXTOS_META} for x in linhas]\n    arquivos = {"cd07b_textos_meta.csv": csv_bytes(meta, CAMPOS_TEXTOS_META),',
                               '    meta = [{k: x.get(k, "") for k in CAMPOS_TEXTOS_META + ["texto"]} for x in linhas]\n    arquivos = {"cd07b_textos_meta.csv": csv_bytes(meta, CAMPOS_TEXTOS_META + ["texto"]),'),
 ("available_at sem defasagem", "DEFASAGEM_DIAS = 7 ", "DEFASAGEM_DIAS = 0 "),
 ("coletar sem exigir contato", '    contato = str(cfg.get("contato") or "").strip()\n    if not RE_EMAIL.match(contato):\n        raise SystemExit(f"Preencha \'contato\' em {a.config} com o e-mail que vai na identificacao do coletor. "\n                         "Nenhum pedido foi feito.")\n    fontes = _fontes_escolhidas(cfg, a.fontes)\n    plano, plano_b',
                                '    contato = str(cfg.get("contato") or "").strip() or "<e-mail removido>"\n    fontes = _fontes_escolhidas(cfg, a.fontes)\n    plano, plano_b'),
 ("extrair sem esperar a coleta", '    if Trava(raiz / a.logs_dir / "coleta.lock").ocupada():\n        raise SystemExit("A coleta esta rodando', '    if False:\n        raise SystemExit("A coleta esta rodando'),
 ("indice sem conferir sha256", '        if (man.get("outputs_sha256") or {}).get("cd07b_indice.csv") != sha:', '        if False:'),
 ("conflito API x pagina desligado", "DIF_API_PAGINA_DIAS = 1.0", "DIF_API_PAGINA_DIAS = 99.0"),
 ("retomada repete pedidos", '    feitos = {u for u in abertos if any(int(ev["passada"]) == alvo for ev in estado["pedidos"].get(u, []))}', '    feitos = set()'),
 ("host de outra fonte aceito", '        if not d_cfg or host != r["dominio"] or _sem_www(host) != _sem_www(d_cfg):', '        if not d_cfg:'),
 ("hora de Brasilia errada", 'return datetime.fromisoformat(iso_utc).astimezone(FUSO_BR).strftime', 'return datetime.fromisoformat(iso_utc).strftime'),
 ("pedido sem diario", '        eventos(e="pedido", dominio=dom, fonte=fonte, url=u, passada=p, resultado=resultado, **info)\n', ''),
 ("WARC sem a pagina", '            coletores[d] = Coletor(fonte_de[d], d, ua, intervalo, abrir=abrir, dormir=dormir, relogio=relogio,\n                                   warc=escritores[d],', '            coletores[d] = Coletor(fonte_de[d], d, ua, intervalo, abrir=abrir, dormir=dormir, relogio=relogio,\n                                   warc=None,'),
]
falhas = 0
for nome, a, b in M:
    n = src.count(a)
    if n != 1:
        print(f"ERRO NA MUTACAO {nome}: trecho aparece {n} vezes"); falhas += 1; continue
    with tempfile.TemporaryDirectory() as td:
        p = pathlib.Path(td) / "scripts"; p.mkdir()
        (p / "cd07b_coletar_portais.py").write_text(src.replace(a, b))
        r = subprocess.run([sys.executable, "-W", "ignore", str(p / "cd07b_coletar_portais.py"), "--root", td, "--self-test"],
                           capture_output=True, text=True, timeout=160)
        ult = (r.stdout + r.stderr).strip().splitlines()[-1][:110]
        pegou = r.returncode != 0
        falhas += not pegou
        print(f"{'pegou ' if pegou else 'ESCAPOU'} {nome}: {ult}")
print(f"mutacoes: {len(M)}; escaparam: {falhas}")
