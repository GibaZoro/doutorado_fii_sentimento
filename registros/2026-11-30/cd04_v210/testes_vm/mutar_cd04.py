"""Testes de mutacao do CD04 2.1.0 (regras novas da escala 346): cada erro posto de proposito precisa fazer o
self-test falhar. Uso: python mutar_cd04.py <python> <cd04.py>"""
import subprocess
import sys
import tempfile
from pathlib import Path

PY = sys.argv[1]
fonte = Path(sys.argv[2]).read_text(encoding="utf-8")
OK = "CD04-TESTE: APROVADO"
MUTACOES = [
    ("V2' inclui o piloto", 'if por_doc[p["id"]]["formato"] == "pdf" and p["id"] not in excluir),',
     'if por_doc[p["id"]]["formato"] == "pdf"),'),
    ("V3 inclui o piloto", 'if p["id"] not in excluir\n                        and p["qualidade"] == "OK"',
     'if p["qualidade"] == "OK"'),
    ("V5' inclui o piloto", 'if p["ocr_status"] == "ACEITO" and p["id"] not in excluir),', 'if p["ocr_status"] == "ACEITO"),'),
    ("V-E0 sempre aprovada", '"aprovado": bool(ref) and iguais == len(ref)}', '"aprovado": True}'),
    ("V-E0 ignora ausentes", 'ausentes = sorted(i for i in ref if i not in novos)', 'ausentes = []'),
    ("extrair publica com V-E0 reprovada", '    if esc and not ve0["aprovado"]:\n', '    if False:\n'),
    ("ocr publica com V-E0 reprovada", 'if esc and ve0 is not None and ve0.get("aprovado") is False:', 'if False:'),
    ("limiar fixo ignorado (usa o da V3)", '        limiar = float(limiar_fixo)\n',
     '        limiar = float(v3.get("limiar_confianca") or 0)\n'),
    ("ordem dos processos invertida",
     'for k, (r, pgs) in enumerate(ex.map(_extrair_tarefa, tarefas, chunksize=4), 1):',
     'for k, (r, pgs) in enumerate(sorted(ex.map(_extrair_tarefa, tarefas, chunksize=4), key=lambda t: -t[0]["id"]), 1):'),
    ("criterio da V2' alterado", '"criterio_v2_prop_min": 0.80,', '"criterio_v2_prop_min": 0.90,'),
    ("--so-piloto publica no extrair", '    if so_piloto and (not esc or a.write):\n        print("ERRO: --so-piloto e so para a previa da escala (--escala346 sem --write).")\n        return 2\n    docs_in',
     '    if so_piloto and not esc:\n        print("ERRO: --so-piloto e so para a previa da escala (--escala346 sem --write).")\n        return 2\n    docs_in'),
    ("pagina HTML sem escape", '.replace("<", "\\\\u003c")', ''),
    ("semente da V2' antiga", 'semente_v2 = ESCALA346["semente"] if esc else SEMENTE', 'semente_v2 = SEMENTE'),
    ("limiar padrao da escala nao e 87", '"semente": 20261130, "limiar_fixo": 87.0,', '"semente": 20261130, "limiar_fixo": 80.0,'),
    ("referencia da V-E0 sem conferir o manifesto",
     '    if man.get("outputs_sha256", {}).get("cd04_documentos.parquet") != sha:\n        raise RuntimeError',
     '    if False:\n        raise RuntimeError'),
    ("evidencia do CD02 com cd03_v1 fixo", '"availability_evidence": (f"FNET dataEntrega (inventario {cd03_nome};',
     '"availability_evidence": (f"FNET dataEntrega (inventario cd03_v1;'),
]
pegas = 0
for k, (nome, a, b) in enumerate(MUTACOES, 1):
    if fonte.count(a) != 1:
        print(f"{k:2d}. ERRO   {nome}: trecho encontrado {fonte.count(a)} vezes")
        continue
    with tempfile.TemporaryDirectory() as td:
        alvo = Path(td) / "scripts" / "cd04.py"
        alvo.parent.mkdir()
        alvo.write_text(fonte.replace(a, b), encoding="utf-8")
        r = subprocess.run([PY, "-u", str(alvo), "--self-test"], capture_output=True, text=True, timeout=900)
        pegou = OK not in r.stdout
    pegas += pegou
    print(f"{k:2d}. {'PEGA  ' if pegou else 'ESCAPOU'} {nome}", flush=True)
print(f"\nMUTACOES: {len(MUTACOES)}; pegas: {pegas}; escaparam: {len(MUTACOES) - pegas}")
