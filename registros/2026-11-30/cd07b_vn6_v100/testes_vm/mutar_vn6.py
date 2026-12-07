"""Testes de mutacao do cd07b_vn6.py 1.0.0: cada erro posto de proposito tem que fazer o self-test falhar.
Uso: python mutar_vn6.py <python> <cd07b_vn6.py> <raiz com scripts/cd07b_coletar_portais.py>"""
import subprocess, sys, tempfile
from pathlib import Path
MUT = [
    ("alocacao sem 1 por fonte", "    aloc = {f: 1 for f in fontes}", "    aloc = {f: 0 for f in fontes}"),
    ("populacao com paginas fora da janela", 'JANELAS_NO_CORPUS = ("dentro", "sem_data")', 'JANELAS_NO_CORPUS = ("dentro", "sem_data", "depois")'),
    ("populacao com paginas com erro", '    com_texto = ~meta["nao_html"].map(_flag) & (meta["erro_extracao"].str.strip() == "")', '    com_texto = ~meta["nao_html"].map(_flag)'),
    ("ok sem olhar o lixo", '"ok": int(r.get("completo") == "sim" and r.get("lixo") == "nao")', '"ok": int(r.get("completo") == "sim")'),
    ("criterio sem o limite de Wilson", '"aprovada": int(n > 0 and p >= LIMIAR_P and li >= LIMIAR_WILSON)', '"aprovada": int(n > 0 and p >= LIMIAR_P)'),
    ("respostas de outra amostra aceitas", '        if r.get("amostra_sha256") != amostra_sha:', '        if False:'),
    ("item faltando aceito", "    if faltam:\n        erros.append", "    if False:\n        erros.append"),
    ("extras podem repetir a principal", "            restantes = sorted(set(urls) - set(principal))", "            restantes = sorted(set(urls))"),
    ("ordem agrupada por fonte", "    random.Random(SEMENTE).shuffle(itens)", "    pass"),
    ("original com scripts", '    limpo = re.sub(r"(?is)<script\\b.*?</script\\s*>", "", html_txt)', "    limpo = html_txt"),
    ("JSON da pagina sem escape", '.replace("<", "\\\\u003c")', ""),
    ("extracao sem conferencia do manifesto", '        if not p.exists() or sha256_arquivo(p) != man.get("outputs_sha256", {}).get(nome):', "        if not p.exists():"),
    ("coletor sem conferencia do sha256", "    if sha_esperado and sha != sha_esperado:", "    if False:"),
    ("observacoes no resultado (espelho)", 'CAMPOS_RESULTADO = ["item", "estrato", "fonte", "url", "completo", "lixo", "titulo_ok", "ok"]', 'CAMPOS_RESULTADO = ["item", "estrato", "fonte", "url", "completo", "lixo", "titulo_ok", "ok", "observacao"]'),
    ("amostra sem conferencia do manifesto", '        if sha256_arquivo(pasta / nome) != man["outputs_sha256"].get(nome):', "        if False:"),
    ("sorteio com semente variavel", '    return random.Random(int(sha256_bytes(f"{SEMENTE}:{fonte}".encode("utf-8"))[:16], 16))', "    return random.Random()"),
]
py, alvo, raiz = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
orig = alvo.read_text(encoding="utf-8")
pegas = 0
for i, (nome, a, b) in enumerate(MUT, 1):
    if orig.count(a) != 1:
        print(f"{i:2d}. ANCORA NAO ENCONTRADA: {nome}"); continue
    with tempfile.TemporaryDirectory() as td:
        m = Path(td) / "cd07b_vn6.py"; m.write_text(orig.replace(a, b), encoding="utf-8")
        r = subprocess.run([py, str(m), "--root", raiz, "--self-test"], capture_output=True, text=True, timeout=300)
        pegou = "CD07b-VN6-TESTE: APROVADO" not in r.stdout
        pegas += pegou
        print(f"{i:2d}. {'PEGA  ' if pegou else 'ESCAPOU'} {nome}")
print(f"\nMUTACOES: {len(MUT)}; pegas: {pegas}; escaparam: {len(MUT) - pegas}")
