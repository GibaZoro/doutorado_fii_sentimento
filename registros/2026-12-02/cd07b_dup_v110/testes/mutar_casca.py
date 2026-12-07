#!/usr/bin/env python3
"""Mutacoes do cd07b_casca.py: cada uma deve ser pega pelo self-test. Uso: mutar_casca.py <script> <python>"""
import pathlib, subprocess, sys, tempfile
ORIG = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"); PY = sys.argv[2]
MUT = [
    ("limiar 0,95 -> 0,5", "LIMIAR = 0.95 ", "LIMIAR = 0.5 "),
    ("J com digitos trocados no lugar do J sem trocar", 'float(p["jaccard_com_digitos"]) < LIMIAR', 'float(p["jaccard"]) < LIMIAR'),
    ("sem exigir a mesma fonte", 'p["fonte_a"] != p["fonte_b"] or ', ''),
    ("sem filtrar o escopo", 'if p["escopo"] != ESCOPO or ', 'if '),
    ("grupo minimo 3", "MIN_GRUPO = 2", "MIN_GRUPO = 3"),
    ("incerto sai do dataset", '"nao_e_noticia": int(resp[x["grupo"]] == "nao_noticia")', '"nao_e_noticia": int(resp[x["grupo"]] != "noticia")'),
    ("texto sem escape na pagina", '.replace("<", "\\\\u003c")', ''),
    ("respostas de outra preparacao aceitas", 'if r["amostra_sha256"] != amostra_sha:', 'if False:'),
    ("grupo sem resposta aceito", '    if faltam:\n        raise Parada(f"{len(faltam)} grupos', '    if False:\n        raise Parada(f"{len(faltam)} grupos'),
    ("grava por cima", '    if pasta.exists():\n        raise Parada(f"a pasta {pasta} ja existe; nada foi gravado")\n', ''),
    ("parquet nao conferido", 'if sha_arquivo(parq) != man["entrada"]["sha256"]["parquet"]:', 'if False:'),
    ("calculo nao conferido", '        if sha_arquivo(pasta / nome) != s:\n            raise Parada(f"{CALC}', '        if False:\n            raise Parada(f"{CALC}'),
    ("ordem do grupo pelo endereco", 'ms = sorted(ms, key=lambda u: (info[u]["data_publicacao_utc"], u))', 'ms = sorted(ms)'),
    ("pagina baixa outro arquivo", 'ARQUIVO_ROTULOS = "cd07b_casca_rotulos.csv"', 'ARQUIVO_ROTULOS = "rotulos.csv"'),
]
pegas, linhas = 0, []
for nome, a, b in MUT:
    if ORIG.count(a) != 1:
        linhas.append(f"ERRO  {nome}: trecho encontrado {ORIG.count(a)} vezes"); continue
    with tempfile.TemporaryDirectory() as td:
        p = pathlib.Path(td) / "cd07b_casca.py"
        p.write_text(ORIG.replace(a, b), encoding="utf-8")
        r = subprocess.run([PY, str(p), "--self-test"], capture_output=True, text=True, timeout=600)
        peg = "CD07b-CASCA-TESTE: APROVADO" not in r.stdout
        pegas += peg
        linhas.append(("pega    " if peg else "ESCAPOU ") + nome)
print("\n".join(linhas))
print(f"MUTACOES CASCA: {pegas} de {len(MUT)} pegas")
sys.exit(0 if pegas == len(MUT) else 1)
