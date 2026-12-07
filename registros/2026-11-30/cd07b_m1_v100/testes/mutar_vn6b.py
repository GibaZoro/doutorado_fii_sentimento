"""Mutacoes do cd07b_vn6.py 1.1.0 nas partes novas (M4a): o self-test precisa falhar em todas."""
import subprocess, sys, tempfile
from pathlib import Path
ORIG = Path(sys.argv[1]).read_text()
PY, RAIZ, COL = sys.argv[2], sys.argv[3], sys.argv[4]
M = [
 ("extras da regra podem repetir a principal", "            restantes = sorted(set(urls) - set(principal))\n            itens += [{\"estrato\": \"extra_regra_site\"", "            restantes = sorted(set(urls))\n            itens += [{\"estrato\": \"extra_regra_site\""),
 ("extra do molde com menos remocao", "        g = livres[livres[\"fonte\"] == fonte].sort_values([\"_rem\", \"url\"], ascending=[False, True])", "        g = livres[livres[\"fonte\"] == fonte].sort_values([\"_rem\", \"url\"], ascending=[True, True])"),
 ("extra do molde em fonte sem remocao", "    livres = livres[livres[\"_rem\"] > 0]", "    livres = livres[livres[\"_rem\"] >= 0]"),
 ("extra do molde pode repetir pagina ja sorteada", "    livres = pop[~pop[\"url\"].isin(ja)].copy()", "    livres = pop.copy()"),
 ("regra de site: 4 de 5 volta como decisao", "                decisao = int(len(rs) - ok > MAX_FALHAS_REGRA)", "                decisao = int(len(rs) - ok >= MAX_FALHAS_REGRA)"),
 ("molde nunca volta como decisao", "                decisao = int(ok < len(rs))", "                decisao = 0"),
 ("sem exigir a V-E2 aprovada", "    if man.get(\"versao\") != VERSAO_TEXTOS or str(man.get(\"ve2_aprovada\")) != \"1\" or not man.get(\"regras_site\"):", "    if False:"),
 ("10 extras por fonte da regra", "N_EXTRA_REGRA = 5", "N_EXTRA_REGRA = 10"),
 ("instrucao antiga sobre video", "  <b>Não é notícia:</b> a página original é uma lista, uma página de dados ou um erro.<br>", "  <b>Não é notícia:</b> a página original é uma lista, um vídeo sem texto, uma página de dados ou um erro.<br>"),
 ("criterio com os extras juntos", "    princ = [r for r in linhas if r[\"estrato\"] == \"principal\"]\n    n, k = len(princ), sum(r[\"ok\"] for r in princ)", "    princ = [r for r in linhas]\n    n, k = len(princ), sum(r[\"ok\"] for r in princ)"),
 ("fontes da regra fixas, sem o manifesto", "    fontes_regra = sorted(man_textos[\"regras_site\"])", "    fontes_regra = []"),
]
falhas = 0
for nome, a, b in M:
    if ORIG.count(a) != 1:
        print(f"[ERRO] trecho nao achado ou repetido ({ORIG.count(a)}): {nome}"); falhas += 1; continue
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "cd07b_vn6.py"
        p.write_text(ORIG.replace(a, b))
        r = subprocess.run([PY, "-W", "ignore", str(p), "--root", RAIZ, "--coletor", COL, "--self-test"], capture_output=True, text=True, timeout=600)
        pega = r.returncode != 0 and "APROVADO" not in r.stdout
        print(f"[{'pega' if pega else 'NAO PEGA'}] {nome}")
        falhas += 0 if pega else 1
print(f"MUTACOES: {len(M) - falhas} de {len(M)} pegas")
