#!/usr/bin/env python3
"""Mutacoes do cd07b_dup.py: cada uma deve ser pega pelo self-test (APROVADO nao pode aparecer)."""
import subprocess, sys, tempfile, pathlib
ORIG = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
MUT = [
    ("shingle de 4 palavras", "SHINGLE = 5", "SHINGLE = 4"),
    ("sem trocar digitos por 0", "        s = RE_DIGITOS.sub(\"0\", s)\n", "        pass\n"),
    ("sem NFKC", "unicodedata.normalize(\"NFKC\", texto or \"\")", "(texto or \"\")"),
    ("posterior e anterior trocados", "post, ant = (i, j) if chave_ordem(docs[i]) > chave_ordem(docs[j]) else (j, i)",
     "post, ant = (i, j) if chave_ordem(docs[i]) < chave_ordem(docs[j]) else (j, i)"),
    ("lote separado compara", "    return lote == \"comparar\" or not p[\"mesmo_lote\"]", "    return True"),
    ("original = parecida (sem seguir a cadeia)", "        while raiz in melhor:\n", "        while False:\n"),
    ("escopos misturados", "        ids = [i for i in com if docs[i][\"escopo\"] == esc]", "        ids = list(com)"),
    ("limite da faixa aberto embaixo", "        if lo <= j < hi:", "        if lo < j < hi:"),
    ("criterio 0,85", "CRITERIO = 0.90", "CRITERIO = 0.85"),
    ("incerto conta como sim", "        sim = sum(x[\"resposta\"] == \"sim\" for x in xs)",
     "        sim = sum(x[\"resposta\"] in (\"sim\", \"incerto\") for x in xs)"),
    ("sem subir para 0,7", "LIMIARES = (0.5, 0.7)", "LIMIARES = (0.5,)"),
    ("texto sem escape na pagina", ".replace(\"<\", \"\\\\u003c\")", ""),
    ("pagina mostra a faixa", "    indice = [{\"item\": x[\"item\"], \"url1\": x[\"url_texto1\"], \"url2\": x[\"url_texto2\"]} for x in itens]",
     "    indice = [{\"item\": x[\"item\"], \"url1\": x[\"url_texto1\"], \"url2\": x[\"url_texto2\"], \"faixa\": x[\"faixa\"]} for x in itens]"),
    ("grava por cima", "    if pasta.exists():\n        raise Parada(f\"a pasta {pasta} ja existe; nada foi gravado\", 2)\n", ""),
    ("sem conferir a entrada", "        raise Parada(\"os sha256 da entrada nao conferem com o manifesto dela; nada foi calculado\")", "        pass"),
    ("pagina sem texto comparada", "    com = [i for i in range(n) if hs[i].size > 0]", "    com = list(range(n))"),
    ("multiplicador curto no MinHash", "    a = rng.integers(1, P61, size=N_PERM, dtype=np.uint64)", "    a = rng.integers(1, 1 << 20, size=N_PERM, dtype=np.uint64)"),
    ("sorteio sem lado", "        u1, u2 = (p[\"url_a\"], p[\"url_b\"]) if lado == 0 else (p[\"url_b\"], p[\"url_a\"])",
     "        u1, u2 = (p[\"url_a\"], p[\"url_b\"])"),
    ("empate no lote sem ordem por fonte", "def chave_ordem(d: dict) -> tuple:\n    return (d[\"data\"], d[\"fonte\"], d[\"url\"])",
     "def chave_ordem(d: dict) -> tuple:\n    return (d[\"data\"], d[\"url\"])"),
    ("auditoria com o par do mesmo instante", "        if lote == \"separado\" and p[\"mesmo_lote\"] == \"1\":\n            continue\n", ""),
]
pegas = 0
linhas = []
for nome, a, b in MUT:
    if ORIG.count(a) != 1:
        linhas.append(f"ERRO  {nome}: trecho encontrado {ORIG.count(a)} vezes")
        continue
    with tempfile.TemporaryDirectory() as td:
        p = pathlib.Path(td) / "cd07b_dup.py"
        p.write_text(ORIG.replace(a, b), encoding="utf-8")
        r = subprocess.run([sys.executable, str(p), "--self-test"], capture_output=True, text=True, timeout=600)
        pega = "CD07b-DUP-TESTE: APROVADO" not in r.stdout
        pegas += pega
        linhas.append(f"{'pega ' if pega else 'ESCAPOU'} {nome}")
print("\n".join(linhas))
print(f"MUTACOES: {pegas} de {len(MUT)} pegas")
sys.exit(0 if pegas == len(MUT) else 1)
