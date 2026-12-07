"""Testes de mutacao: cada mutacao troca um trecho do script (exatamente 1 ocorrencia) e roda o self-test da copia.
A mutacao deve ser pega (self-test reprova). Uso: python mutar.py <script> <mutacoes.json> <raiz com o coletor> <marca>
<marca> e o texto que o self-test imprime quando aprova (ex.: CD07b-VN6C-TESTE: APROVADO)."""
import json, subprocess, sys, tempfile
from pathlib import Path

script, lista, raiz, marca = Path(sys.argv[1]), json.load(open(sys.argv[2], encoding="utf-8")), sys.argv[3], sys.argv[4]
orig = script.read_text(encoding="utf-8")
pegas, escapou = 0, []
for m in lista:
    if orig.count(m["de"]) != 1:
        raise SystemExit(f"mutacao invalida (o trecho aparece {orig.count(m['de'])} vezes): {m['nome']}")
    with tempfile.TemporaryDirectory() as td:
        alvo = Path(td) / script.name
        alvo.write_text(orig.replace(m["de"], m["para"]), encoding="utf-8")
        r = subprocess.run([sys.executable, "-W", "ignore", str(alvo), "--root", raiz, "--self-test"],
                           capture_output=True, text=True, timeout=600, cwd=raiz)
        saida = r.stdout + r.stderr
        pega = r.returncode != 0 or marca not in saida
        motivo = (saida.strip().splitlines() or ["(sem saida)"])[-1][:150]
    pegas += pega
    if not pega:
        escapou.append(m["nome"])
    print(f"[{'pega' if pega else 'ESCAPOU'}] {m['nome']}: {motivo}")
print(f"MUTACOES: {pegas} de {len(lista)} pegas" + (f"; escaparam: {', '.join(escapou)}" if escapou else ""))
