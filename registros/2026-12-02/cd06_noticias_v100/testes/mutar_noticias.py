"""Mutacoes no cd06_noticias.py (self-test) e no rodar_cd06_noticias.sh (ensaio): cada uma deve ser pega."""
import os, shutil, subprocess, sys, tempfile
ENT, PY, CD05 = os.path.abspath(sys.argv[1]), sys.argv[2], os.path.abspath(sys.argv[3])
TESTES = os.path.dirname(os.path.abspath(__file__))
M = [
 ("script", "sem tirar as paginas da S5", '            if r["url"] in casca:\n', '            if False:\n'),
 ("script", "frase nao narrativa elegivel", 'if u["narrativa"] and codigos(u["texto"], fiis)]', 'if codigos(u["texto"], fiis)]'),
 ("script", "codigo fora da lista aceito", 'return sorted({c for c in RE_CODIGO.findall(texto) if c in fiis})', 'return sorted(set(RE_CODIGO.findall(texto)))'),
 ("script", "sem conferir colisao com o FNET", '    usados = set(fnet)\n', '    usados = set()\n'),
 ("script", "peso sem k_i", '"peso": eleg_h[h] / n_h[h] * len(d["eleg"])', '"peso": eleg_h[h] / n_h[h]'),
 ("script", "B fora de A (sorteio de todas)", '        ids = sorted(a["id"] for a in amostra if a["fonte"] == h)', '        ids = sorted(a["id"] for a in amostra)'),
 ("script", "semente ignorada", '    rng = random.Random(semente + 1)\n', '    rng = random.Random(1)\n'),
 ("script", "v5 sem conferir o manifesto", '    sha_man_v5 = confere_manifesto(pv5, MANIF_V5, [META, PARQ])', '    sha_man_v5 = ""'),
 ("script", "CD05 sem conferir a revisao", '    if sha_arquivo(caminho) != SHA_CD05:', '    if False:'),
 ("script", "estrato pega mais que n_h", '            if pegos == n_h[h]:\n                break\n', '            if False:\n                break\n'),
 ("roteiro", "espelho recebe o kit de B", 'cp "$SAIDA/cd06_noticias_estratos.csv"', 'cp "$SAIDA/kit_concordancia_B.csv" "$SAIDA/cd06_noticias_estratos.csv"'),
 ("roteiro", "sortear sem SIM", 'confirma "Gravar o sorteio?" || { echo "Nada foi gravado."; exit 0; }', 'true'),
 ("roteiro", "pagina sem conferir as diretrizes", '[ "$(sha "$DIRETRIZES")" = "$(sha_lista DIRETRIZES_ANOTACAO_26A_v2.md)" ] || pare', 'true || pare'),
 ("roteiro", "instalar sem conferir a pasta", '( cd "$ENT" && sha256sum -c --quiet SHA256SUMS )', '( true )'),
]
pegas = 0
for alvo, nome, a, b in M:
    d = tempfile.mkdtemp(prefix="mut_cd06n_")
    shutil.copytree(ENT, os.path.join(d, "e"), ignore=shutil.ignore_patterns("testes")); e = os.path.join(d, "e")
    arq = os.path.join(e, "cd06_noticias.py" if alvo == "script" else "rodar_cd06_noticias.sh")
    s = open(arq, encoding="utf-8").read()
    if s.count(a) != 1:
        print(f"ERRO  {nome}: trecho achado {s.count(a)} vezes"); continue
    open(arq, "w", encoding="utf-8").write(s.replace(a, b))
    subprocess.run("sha256sum cd06_noticias.py rodar_cd06_noticias.sh gerar_html_cd06_v2.py modelo_cd06_v2.html DIRETRIZES_ANOTACAO_26A_v2.md > SHA256SUMS", shell=True, cwd=e, check=True)
    r1 = subprocess.run([PY, os.path.join(e, "cd06_noticias.py"), "--self-test", "--cd05", CD05], capture_output=True, text=True, timeout=300)
    pega = r1.returncode != 0
    if not pega:
        r2 = subprocess.run([PY, os.path.join(TESTES, "ensaio_noticias.py"), e, PY, CD05], capture_output=True, text=True, timeout=900)
        pega = r2.returncode != 0
    pegas += pega
    print(("pega   " if pega else "ESCAPOU") + f"  {alvo}: {nome}")
    shutil.rmtree(d, ignore_errors=True)
print(f"MUTACOES CD06 NOTICIAS: {pegas} de {len(M)} pegas")
sys.exit(0 if pegas == len(M) else 1)
