#!/usr/bin/env python3
"""Mutacoes do cd07b_limpar_v5.py e do cd07b_vn6d.py: cada uma deve ser pega pelo self-test.
Uso: python mutar_l3_v103.py <pasta dos scripts> <raiz com scripts/cd07b_coletar_portais.py>"""
import pathlib, subprocess, sys, tempfile
PASTA, RAIZ = pathlib.Path(sys.argv[1]), sys.argv[2]
MUT = {
 "cd07b_limpar_v5.py": [
  ("corte acima de 35% passa", "    trava = int(removidos > LIMITE_CORTE * total or total - removidos < MIN_CHARS_RESTO)",
   "    trava = int(total - removidos < MIN_CHARS_RESTO)"),
  ("sem a sobra minima", "    trava = int(removidos > LIMITE_CORTE * total or total - removidos < MIN_CHARS_RESTO)",
   "    trava = int(removidos > LIMITE_CORTE * total)"),
  ("trava ainda corta", "    novo = x[\"texto\"] if trava else \"\\n\".join(", "    novo = \"\\n\".join("),
  ("cauda leva o aviso legal", "            if fica(f, ls[k], series):", "            if de_serie(f, ls[k], series):"),
  ("cauda leva a serie de um FII", "            if fica(f, ls[k], series):", "            if protegida(ls[k]):"),
  ("serie vira inicio do corte", "        hit = None if de_serie(f, l, series) else next(", "        hit = next("),
  ("titulo de serie entra no corte", "        if j >= 0 and titulo_curto(ls[j]) and not de_serie(f, ls[j], series):",
   "        if j >= 0 and titulo_curto(ls[j]):"),
  ("chamada de serie sai", "        if k in sai or de_serie(f, l, series):", "        if k in sai:"),
  ("sem titulo curto", "            ini = j\n        for k in range(ini, len(ls)):", "            pass\n        for k in range(ini, len(ls)):"),
  ("ancora nao aceita corta", "    cauda = [a for a in ANCORAS if a[\"tipo\"] == \"cauda\" and a[\"id\"] in aceitas and vale_para(a, f)]",
   "    cauda = [a for a in ANCORAS if a[\"tipo\"] == \"cauda\" and vale_para(a, f)]"),
  ("chamada sem interrogacao", "    if anc.get(\"fim_interrogacao\") and not bruta.endswith(\"?\"):\n        return False\n", ""),
  ("P1a ignorada", "    return \"secundario\" if (esc == \"principal\" and x[\"fonte\"] in FONTES_SECUNDARIO) else esc", "    return esc"),
  ("P1a pega o video", "    return \"secundario\" if (esc == \"principal\" and x[\"fonte\"] in FONTES_SECUNDARIO) else esc",
   "    return \"secundario\" if x[\"fonte\"] in FONTES_SECUNDARIO else esc"),
  ("limpa fora da janela", "    if esc != \"principal\" or not no_corpus(x):\n        return x[\"texto\"], info, []",
   "    if esc != \"principal\":\n        return x[\"texto\"], info, []"),
  ("sha256 da v4 nao guardado", "            x[f\"{k}_v4\"] = x.get(k, \"\")", "            x[f\"{k}_v4\"] = \"\""),
  ("sha256 nao recalculado", "sha256_extraido=sha256_bytes(t.encode(\"utf-8\")),", ""),
  ("V-E2e: trava sem limite", "             if r[\"paginas_candidatas\"] and r[\"paginas_trava\"] > FRACAO_MAX_TRAVA * r[\"paginas_candidatas\"]]",
   "             if False]"),
  ("V-E2e: series sempre ok", "    item(\"series_de_um_fii_ficam\", ser == 0,", "    item(\"series_de_um_fii_ficam\", True,"),
  ("V-E2e: travas sempre ok", "    item(\"travas_respeitadas\", trav_mud == 0 and acima_corte == 0,", "    item(\"travas_respeitadas\", True,"),
  ("V-E2e: cobertura sempre ok", "    item(\"cobertura_nenhuma_ancora_aceita_sobra\", sobra == 0,", "    item(\"cobertura_nenhuma_ancora_aceita_sobra\", True,"),
  ("V-E2e: aviso sempre ok", "    item(\"aviso_legal_e_cotacoes_ficam\", prot == 0,", "    item(\"aviso_legal_e_cotacoes_ficam\", True,"),
  ("V-E2e: escopo sempre ok", "    item(\"escopo_so_muda_pela_p1a\", not ruins_esc and faltam == 0,", "    item(\"escopo_so_muda_pela_p1a\", True,"),
  ("V-E2e: principal sempre ok", "    item(\"so_no_principal_depois_da_p1a\", fora_p == 0,", "    item(\"so_no_principal_depois_da_p1a\", True,"),
  ("V-E2e: sha sempre ok", "    item(\"sha256_e_tamanho_do_texto_v5\", errados == 0 and iguais == 0,", "    item(\"sha256_e_tamanho_do_texto_v5\", True,"),
  ("V-E2e: aceitas sempre ok", "    item(\"so_ancoras_aceitas\", fora == 0,", "    item(\"so_ancoras_aceitas\", True,"),
  ("publica com V-E2e reprovada", "    if not aprovada:\n        print(\"A V-E2e nao foi aprovada. Nada foi gravado.\", flush=True)\n        return 3\n", ""),
  ("sem conferir o sha das ancoras", "    if man.get(\"ancoras_sha256\") != sha_ancoras():", "    if False:"),
  ("sem conferir a v4 do diagnostico", "    if man.get(\"entrada\", {}).get(\"parquet_sha256\") != parquet_v4_sha:", "    if False:"),
  ("sem conferir a lista das series", "    if sha != man.get(\"outputs_sha256\", {}).get(ARQ_SERIES_V3):", "    if False:"),
  ("sem conferir a chave das series", "            if chave_linha(r[\"linha\"]) != r[\"chave\"]:", "            if False:"),
  ("grava por cima", "    if destino.exists():\n        raise SystemExit(f\"Saida existente, sem sobrescrita: {destino}. Nada foi gravado.\")\n", ""),
  ("texto na tabela de metadados", "    meta_cols = [c for c in cols if c not in (\"titulo\", \"texto\", \"titulo_v1\")]", "    meta_cols = cols"),
  ("cobertura sem a P1a", "            if b[\"escopo\"] != \"principal\":\n                sai[c] += 1", "            if False:\n                sai[c] += 1"),
 ],
 "cd07b_vn6d.py": [
  ("etapa 1 aprova com 28", "    if criterio(k1, N_ETAPA):\n        return \"APROVADA\"", "    if k1 >= 28:\n        return \"APROVADA\""),
  ("etapa 1 reprova cedo", "    if k1 + (N_TOTAL - N_ETAPA) < minimo_ok(N_TOTAL):", "    if k1 + (N_TOTAL - N_ETAPA) < minimo_ok(N_TOTAL) + 2:"),
  ("etapa 1 nunca reprova", "    if k1 + (N_TOTAL - N_ETAPA) < minimo_ok(N_TOTAL):", "    if False:"),
  ("criterio sem Wilson", "    return n > 0 and k / n >= LIMIAR_P and wilson(k, n)[0] >= LIMIAR_WILSON", "    return n > 0 and k / n >= LIMIAR_P"),
  ("limiar 0,85", "LIMIAR_P = 0.90", "LIMIAR_P = 0.85"),
  ("etapas de 20", "N_ETAPA = 30", "N_ETAPA = 20"),
  ("sem excluir a V-N6c", "                       \"data/text_corpus/staging/cd07b_vn6c_amostra/cd07b_vn6_amostra.csv\")", ")"),
  ("escopo secundario entra", "    pop = livres[livres[\"escopo\"] == \"principal\"].copy()", "    pop = livres[livres[\"escopo\"] != \"video\"].copy()"),
  ("sem embaralhar", "    random.Random(SEMENTE).shuffle(itens)\n", ""),
  ("semente da V-N6c", "SEMENTE = 20261204", "SEMENTE = 20261201"),
  ("pagina com as 60", "    sel = [x for x in itens if x[\"etapa\"] == etapa]", "    sel = list(itens)"),
  ("sem escapar o texto", ".replace(\"<\", \"\\\\u003c\")", ""),
  ("aceita item de outra etapa", "    alvo = {x[\"item\"]: x for x in itens if x[\"etapa\"] == etapa}", "    alvo = {x[\"item\"]: x for x in itens}"),
  ("aceita outra amostra", "        if r.get(\"amostra_sha256\") != amostra_sha:", "        if False:"),
  ("aceita resposta vazia", "            if r.get(campo, \"\") not in validos:", "            if False:"),
  ("ok sem o lixo", "\"ok\": int(r.get(\"completo\") == \"sim\" and r.get(\"lixo\") == \"nao\")", "\"ok\": int(r.get(\"completo\") == \"sim\")"),
  ("etapa 2 sem a etapa 1", "    todas = sorted(l1 + linhas, key=lambda r: r[\"item\"])", "    todas = sorted(linhas, key=lambda r: r[\"item\"])"),
  ("etapa 2 sem exigir continuar", "    if man1.get(\"decisao_etapa1\") != \"CONTINUAR\" or", "    if False and"),
  ("grava depois do final", "    if (raiz / a.final).exists():\n        raise SystemExit", "    if False:\n        raise SystemExit"),
  ("observacao na tabela sem texto", "CAMPOS_RESULTADO = [\"item\", \"etapa\", \"fonte\", \"url\", \"completo\", \"lixo\", \"titulo_ok\", \"ok\"]",
   "CAMPOS_RESULTADO = [\"item\", \"etapa\", \"fonte\", \"url\", \"completo\", \"lixo\", \"titulo_ok\", \"ok\", \"observacao\"]"),
  ("grava por cima", "    if destino.exists():\n        raise SystemExit(f\"Saida existente, sem sobrescrita: {destino}. Nada foi gravado.\")\n", ""),
  ("le a v4", "or str(man.get(\"revisao_script\")) != \"1.0.3\"", "or str(man.get(\"revisao_script\")) not in (\"1.0.2\", \"1.0.3\")"),
 ],
}
total, pegas, linhas = 0, 0, []
for arq, muts in MUT.items():
    orig = (PASTA / arq).read_text(encoding="utf-8")
    for nome, a, b in muts:
        total += 1
        if orig.count(a) != 1:
            linhas.append(f"ERRO    {arq}: {nome}: trecho {orig.count(a)} vezes"); continue
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / arq
            p.write_text(orig.replace(a, b), encoding="utf-8")
            r = subprocess.run([sys.executable, str(p), "--root", RAIZ, "--self-test"], capture_output=True, text=True, timeout=600)
            ok = "TESTE: APROVADO" not in r.stdout
            pegas += ok
            linhas.append(f"{'pega   ' if ok else 'ESCAPOU'} {arq}: {nome}")
print("\n".join(linhas)); print(f"MUTACOES: {pegas} de {total} pegas"); sys.exit(0 if pegas == total else 1)
