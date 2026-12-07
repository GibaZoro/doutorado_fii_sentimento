"""Mutacoes no diagnostico da V-N6b: cada uma deve ser pega pelos testes (codigo != 0)."""
import subprocess, sys, shutil
from pathlib import Path
DIAG, SCR, TMP, PY = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), sys.argv[4]
src = DIAG.read_text(encoding="utf-8")
M = [("trava desligada", "    return achadas, conferidas, det\n", "    return 0, conferidas, det\n"),
     ("numeros contam como palavras", 'return [w for w in n.split() if re.search(r"[a-z]", w)]', "return n.split()"),
     ("linha curta sem minimo nas palavras", "if len(c) >= 20 and", "if len(c) >= 0 and"),
     ("G volta a mostrar o trecho do endereco", "{dif}; {so_t}; {ano}\")", "{dif}; {so_t}; {ano}; \" + \", \".join(sorted({segmentos(u)[0] for u in us if len(segmentos(u)) >= 2})))"),
     ("linha curta sem parte", 'det["por_parte"][next((sc for t, sc in por_linha if f" {c} " in t), "?")] += 1', 'det["por_parte"]["?"] += 1'),
     ("parte do relatorio errada", 'jan.setdefault(" ".join(pw[i:i + k]), pal[i][1])', 'jan.setdefault(" ".join(pw[i:i + k]), "A")'),
     ("acento nao removido", '.encode("ascii", "ignore").decode("ascii")', ""),
     ("2x2 com colunas trocadas", 'ss, sn, ns, nn = n[("sim", True)], n[("sim", False)], n[("nao", True)], n[("nao", False)]',
      'sn, ss, nn, ns = n[("sim", True)], n[("sim", False)], n[("nao", True)], n[("nao", False)]'),
     ("sem filtro do corpus", 'if lim.no_corpus(m) and m["url"] in t3]', 'if m["url"] in t3]'),
     ("posicao invertida", '"inicio" if r < 0.2 else ("fim" if r > 0.8 else "meio")', '"fim" if r < 0.2 else ("inicio" if r > 0.8 else "meio")'),
     ("sem conferir itens fora da v3", "    if faltam:\n", "    if False:\n"),
     ("aviso legal contado como lixo", '"COMENTARIOS", "COTACOES")\n# Temas', '"COMENTARIOS", "COTACOES", "AVISO_LEGAL")\n# Temas'),
     ("sobrescreve", 'with saida.open("x", encoding="utf-8")', 'with saida.open("w", encoding="utf-8")'),
     ("HTML do menu fora da trava", "                html_lidas.append(txt[e])", "                pass"),
     ("observacoes fora da trava", '            yield from str(o.get("observacao", "")).split("\\n")', "            pass"),
     ("quase molde contado no limite", 'g = "unica" if rep <= 1 else ("quase" if rep < lm else "limite")',
      'g = "unica" if rep <= 1 else ("quase" if rep <= lm - 3 else "limite")'),
     ("1a rodada lida no texto v3", 'r["a1"] = analisar_texto(t1.get(r["url"], ""))\n            r["sem_texto"]',
      'r["a1"] = analisar_texto(t3.get(r["url"], ""))\n            r["sem_texto"]')]
pegas = 0
for nome, a, b in M:
    if src.count(a) != 1:
        print(f"[ERRO] mutacao '{nome}': trecho achado {src.count(a)} vezes"); continue
    mut = TMP / "mut" / DIAG.name; mut.parent.mkdir(parents=True, exist_ok=True); mut.write_text(src.replace(a, b), encoding="utf-8")
    w = TMP / "mut_w"; shutil.rmtree(w, ignore_errors=True); w.mkdir()
    r = subprocess.run([PY, "-W", "ignore", str(Path(__file__).parent / "teste_diag_vn6b.py"), str(mut), SCR, str(w)], capture_output=True, text=True)
    pega = r.returncode != 0
    pegas += pega
    falhou = [l for l in r.stdout.splitlines() if l.startswith("[FALHA]")]
    print(f"[{'pega' if pega else 'ESCAPOU'}] {nome}" + (f" -> {falhou[0][8:]}" if falhou else ""))
print(f"MUTACOES: {pegas} de {len(M)} pegas")
sys.exit(0 if pegas == len(M) else 1)
