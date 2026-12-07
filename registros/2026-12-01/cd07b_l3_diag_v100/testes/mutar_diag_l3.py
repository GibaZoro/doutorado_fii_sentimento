#!/usr/bin/env python3
"""Mutacoes do cd07b_diag_l3.py: cada uma deve ser pega pelo self-test."""
import pathlib, subprocess, sys, tempfile
ORIG = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
MUT = [
    ("cauda nos ultimos 50%", "CAUDA = 0.60 ", "CAUDA = 0.20 "),
    ("criterio (i) 0,5", "MIN_FRAC_CAUDA = 0.90 ", "MIN_FRAC_CAUDA = 0.50 "),
    ("criterio (ii) 60%", "MAX_MEDIANA = 0.20 ", "MAX_MEDIANA = 0.60 "),
    ("sem protecao", "    if not bruta or protegida(linha):\n        return False\n", "    if not bruta:\n        return False\n"),
    ("cauda sem titulo curto", "        if j >= 0 and titulo_curto(linhas[j]):\n            ini = j\n", ""),
    ("cauda leva o aviso legal", "        sai = {k for k in range(ini, len(linhas)) if linhas[k].strip() and not protegida(linhas[k])}",
     "        sai = {k for k in range(ini, len(linhas)) if linhas[k].strip()}"),
    ("P1a ignorada", "and x[\"fonte\"] not in FONTES_SECUNDARIO)", ")"),
    ("chamada sem limite de tamanho", "    if anc.get(\"max_chars\") and len(bruta) > anc[\"max_chars\"]:\n        return False\n", ""),
    ("mais sobre sem interrogacao", "    if anc.get(\"fim_interrogacao\") and not bruta.endswith(\"?\"):\n        return False\n", ""),
    ("ancora de outra fonte", "    return not anc[\"fontes\"] or fonte in anc[\"fontes\"]", "    return True"),
    ("sem acerto aceita", "\"aceita\": int(bool(n) and c1 and c2)", "\"aceita\": int(c1 and c2) if n else 1"),
    ("grava por cima", "    if destino.exists():\n        raise SystemExit(f\"Saida existente, sem sobrescrita: {destino}. Nada foi gravado.\")\n", ""),
    ("sem conferir a v4", "        if not p.exists() or sha256_arquivo(p) != man.get(\"outputs_sha256\", {}).get(nome):", "        if not p.exists():"),
    ("trava sem a sobra minima", "\"trava\": frac > LIMITE_CORTE or sobra < MIN_CHARS_RESTO}", "\"trava\": frac > LIMITE_CORTE}"),
]
pegas, linhas = 0, []
for nome, a, b in MUT:
    if ORIG.count(a) != 1:
        linhas.append(f"ERRO  {nome}: trecho {ORIG.count(a)} vezes"); continue
    with tempfile.TemporaryDirectory() as td:
        p = pathlib.Path(td) / "cd07b_diag_l3.py"; p.write_text(ORIG.replace(a, b), encoding="utf-8")
        r = subprocess.run([sys.executable, str(p), "--self-test"], capture_output=True, text=True, timeout=300)
        ok = "TESTE: APROVADO" not in r.stdout; pegas += ok
        linhas.append(f"{'pega ' if ok else 'ESCAPOU'} {nome}")
print("\n".join(linhas)); print(f"MUTACOES: {pegas} de {len(MUT)} pegas"); sys.exit(0 if pegas == len(MUT) else 1)
