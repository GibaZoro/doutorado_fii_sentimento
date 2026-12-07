"""Testes de mutacao do CD04 2.1.1 (regras da escala 346 e, desde a 2.1.1, a gravacao em blocos): cada erro posto de proposito precisa fazer o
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
    # 2.1.1: textos fora da memoria e gravacao em blocos
    ("2.1.1: ordem dos textos sem conferencia", '            if k != chave(x):\n                raise RuntimeError',
     '            if False:\n                raise RuntimeError'),
    ("2.1.1: esquema do primeiro bloco, nao da tabela inteira",
     '    inteira = montar([dict(x, **{campo: ""}) for x in linhas])',
     '    inteira = montar([dict(x, **{campo: ""}) for x in linhas[:BLOCO_LINHAS]])'),
    ("2.1.1: ultimo bloco de textos perdido", '    def fechar(self) -> None:\n        self._descarregar()\n        if self._w',
     '    def fechar(self) -> None:\n        self.buf = []\n        if self._w'),
    ("2.1.1: texto do documento da v1 nao lido", '                d["texto"] = textos.get(d["id"], "")', '                d["texto"] = ""'),
    ("2.1.1: paginas sem conferencia de ordem", '            if anterior is not None and k <= anterior:', '            if False:'),
    ("2.1.1: pagina sem documento aceita", '    if pend is not None:\n        raise RuntimeError', '    if False:\n        raise RuntimeError'),
    ("2.1.1: V3 sem o texto de referencia", '        por_chave = {k: dict(p, texto=achados.get(k, "")) for k, p in por_chave.items()}',
     '        por_chave = {k: dict(p, texto="") for k, p in por_chave.items()}'),
    ("2.1.1: auditoria V2 sem o texto da pagina",
     '        l["texto_extraido"] = textos_aud.get((int(l["id"]), int(l["pagina"])), l["texto_extraido"])',
     '        pass'),
    ("2.1.1: entrada do CD02 com o texto vazio",
     '        gravar_parquet_em_blocos(pub_tmp / "cd04_entrada_cd02.parquet", docs, td.ler(), chave_doc,\n                                 lambda ls: entrada_cd02(ls, Path(a.cd03).name))',
     '        entrada_cd02(docs, Path(a.cd03).name).to_parquet(pub_tmp / "cd04_entrada_cd02.parquet", index=False)'),
    ("2.1.1: paginas da cd04_v4 sem o texto nativo", '            q["texto"] = txts.get(p["pagina"], "")', '            q["texto"] = ""'),
    ("2.1.1: textos em disco sem o limite de caracteres",
     '        if len(self.buf) >= BLOCO_LINHAS or self._chars >= BLOCO_CHARS:\n            self._descarregar()\n\n    def _descarregar(self) -> None:\n        import pyarrow as pa\n        import pyarrow.parquet as pq',
     '        if len(self.buf) >= BLOCO_LINHAS:\n            self._descarregar()\n\n    def _descarregar(self) -> None:\n        import pyarrow as pa\n        import pyarrow.parquet as pq'),
    ("2.1.1: gravacao em blocos sem o limite de caracteres", '            if len(bloco) >= BLOCO_LINHAS or chars >= BLOCO_CHARS:',
     '            if len(bloco) >= BLOCO_LINHAS:'),
    ("2.1.1: gravador de paginas sem o limite de caracteres",
     '            if len(self.buf) >= BLOCO_LINHAS or self._chars >= BLOCO_CHARS:\n                self._descarregar()',
     '            if len(self.buf) >= BLOCO_LINHAS:\n                self._descarregar()'),
    ("2.1.1: ultimo bloco da gravacao perdido", '        if bloco:\n            n += escrever(bloco)', '        if False:\n            n += escrever(bloco)'),
]
FILTRO = sys.argv[3] if len(sys.argv) > 3 else ""        # ex.: "2.1.1:" para so as mutacoes da 2.1.1
MUTACOES = [m for m in MUTACOES if m[0].startswith(FILTRO)]
import os as _os
SO = {int(x) for x in _os.environ.get("MUTAR_SO", "").split(",") if x.strip()}   # so estes numeros (retomada)
import os
from concurrent.futures import ThreadPoolExecutor

def rodar(item):
    k, (nome, a, b) = item
    if fonte.count(a) != 1:
        return k, nome, None, f"trecho encontrado {fonte.count(a)} vezes"
    with tempfile.TemporaryDirectory() as td:
        alvo = Path(td) / "scripts" / "cd04.py"
        alvo.parent.mkdir()
        alvo.write_text(fonte.replace(a, b), encoding="utf-8")
        r = subprocess.run([PY, "-u", str(alvo), "--self-test"], capture_output=True, text=True, timeout=1800, cwd=td)
        return k, nome, OK not in r.stdout, ""

from concurrent.futures import as_completed
pegas = erros = 0
with ThreadPoolExecutor(int(os.environ.get("MUTAR_PARALELO", "4"))) as ex:   # mutacoes em paralelo, cada uma isolada
    futuros = [ex.submit(rodar, it) for it in enumerate(MUTACOES, 1) if not SO or it[0] in SO]
    for f in as_completed(futuros):                                         # cada resultado sai assim que termina
        k, nome, pegou, erro = f.result()
        if pegou is None:
            erros += 1
            print(f"{k:2d}. ERRO   {nome}: {erro}", flush=True)
            continue
        pegas += pegou
        print(f"{k:2d}. {'PEGA  ' if pegou else 'ESCAPOU'} {nome}", flush=True)
n_rodadas = len([1 for k in range(1, len(MUTACOES) + 1) if not SO or k in SO])
print(f"\nMUTACOES rodadas: {n_rodadas} de {len(MUTACOES)}; pegas: {pegas}; escaparam: {n_rodadas - pegas - erros}; erros: {erros}")
