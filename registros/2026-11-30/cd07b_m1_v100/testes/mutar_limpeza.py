"""Mutacoes do cd07b_limpar_textos.py 1.0.0: cada uma muda uma regra; o self-test precisa falhar em todas."""
import subprocess, sys, tempfile, shutil
from pathlib import Path
ORIG = Path(sys.argv[1]).read_text()
PY, RAIZ, COL = sys.argv[2], sys.argv[3], sys.argv[4]
M = [
 ("remocao grande aplicada mesmo assim", "    if total and rem / total > LIMITE_REMOCAO:\n        return total, rem, 0", "    if False:\n        return total, rem, 0"),
 ("limite do molde sem o minimo de 5", "    return max(MOLDE_MIN_PAGINAS, math.ceil(MOLDE_FRACAO * n_paginas))", "    return max(1, math.ceil(MOLDE_FRACAO * n_paginas))"),
 ("molde contado em todas as paginas, nao so no corpus", "        if no_corpus(x):\n            por_fonte[x[\"fonte\"]].append(x)", "        if True:\n            por_fonte[x[\"fonte\"]].append(x)"),
 ("molde sem o minimo de caracteres", "if len(n) >= MOLDE_MIN_CHARS else \"\"", "if len(n) >= 1 else \"\""),
 ("H1 com dois H1 vale o primeiro", "out[\"n_h1\"], out[\"h1\"] = len(hs), (hs[0] if len(hs) == 1 else \"\")", "out[\"n_h1\"], out[\"h1\"] = len(hs), (hs[0] if hs else \"\")"),
 ("sem a trava do H1 repetido", "            if conta_h1[x[\"fonte\"]][norm2(r[\"h1\"])] >= lim_h1:", "            if False:"),
 ("video na pagina inteira nas 5 fontes", "    out[\"com_video\"] = tem_video(conteudo)", "    out[\"com_video\"] = tem_video(doc)"),
 ("primeiro conteudo em vez do maior", "    melhor = max(enumerate(cands), key=lambda ie: (tam_texto(ie[1]), -ie[0]))[1]", "    melhor = cands[0]"),
 ("conteudos aninhados contados", "    return [e for e in unicos if not any(a in vistos for a in e.iterancestors())]", "    return unicos"),
 ("sem conteudo: texto vazio em vez da v1", "        base[x[\"url\"]] = r[\"texto_regra\"] if (r and r[\"regra_aplicada\"]) else x[\"texto\"]", "        base[x[\"url\"]] = r[\"texto_regra\"] if (r and r[\"regra_site\"]) else x[\"texto\"]"),
 ("V-E2b sempre aprovada", "    out[\"ve2b_texto\"] = int(sha256_bytes(t0.encode(\"utf-8\")) == x[\"sha256_extraido\"])", "    out[\"ve2b_texto\"] = 1"),
 ("V-E2a sempre aprovada", "        ok_a += int(x[\"texto\"] == esperado)", "        ok_a += 1"),
 ("publica com V-E2 reprovada", "    if not aprovada:\n        prog(len(tarefas), len(tarefas), \"V-E2 reprovada\", terminado=True)", "    if False:\n        prog(len(tarefas), len(tarefas), \"V-E2 reprovada\", terminado=True)"),
 (".classe casa em qualquer parte", "        return f\"{pre}{tag}[contains(concat(' ', normalize-space(@class), ' '), ' {m.group(2)} ')]\"", "        return f\"{pre}{tag}[contains(@class, '{m.group(2)}')]\""),
 ("remocao fora do conteudo", "    pre = \".//\" if relativo else \"//\"", "    pre = \"//\""),
 ("molde aplicado so na v1 das 5 fontes", "        novo, n_rem, c_rem = remover_molde(base[x[\"url\"]], molde.get(x[\"fonte\"], set()))", "        novo, n_rem, c_rem = remover_molde(base[x[\"url\"]], molde.get(x[\"fonte\"], set()) if x[\"fonte\"] not in REGRAS_SITE else set())"),
 ("texto na tabela sem texto (D2)", "    campos_meta = list(col.CAMPOS_TEXTOS_META) + CAMPOS_NOVOS", "    campos_meta = list(col.CAMPOS_TEXTOS_META) + CAMPOS_NOVOS + [\"texto\"]"),
 ("v1 sem conferencia do manifesto", "        if not p.exists() or sha256_arquivo(p) != man.get(\"outputs_sha256\", {}).get(nome):", "        if not p.exists():"),
 ("original do WARC sem conferencia", "        out[\"sha_ok\"] = int(sha_payload == x[\"sha256_original\"])", "        out[\"sha_ok\"] = 1"),
 ("titulo do H1 ignorado", "                titulo, origem = r[\"h1\"], \"h1\"", "                pass"),
 ("marcas F4a da v1 mantidas", "            x.update(n_trechos_repetidos=str(t[\"n_trechos_repetidos\"]), marca_trecho_repetido=str(t[\"marca_trecho_repetido\"]),", "            x.update(n_trechos_repetidos=x[\"n_trechos_repetidos\"], marca_trecho_repetido=x[\"marca_trecho_repetido\"],"),
]
falhas = 0
for nome, a, b in M:
    if ORIG.count(a) != 1:
        print(f"[ERRO] trecho nao achado ou repetido ({ORIG.count(a)}): {nome}"); falhas += 1; continue
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "cd07b_limpar_textos.py"
        p.write_text(ORIG.replace(a, b))
        r = subprocess.run([PY, "-W", "ignore", str(p), "--root", RAIZ, "--coletor", COL, "--self-test"], capture_output=True, text=True, timeout=600)
        pega = r.returncode != 0 and "APROVADO" not in r.stdout
        print(f"[{'pega' if pega else 'NAO PEGA'}] {nome}")
        falhas += 0 if pega else 1
print(f"MUTACOES: {len(M) - falhas} de {len(M)} pegas")
