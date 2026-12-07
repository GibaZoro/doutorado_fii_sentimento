"""Ensaio do roteiro rodar_cd04_346.sh: monta um projeto sintetico como o real antes da escala 346.
  - cd03_v1 (piloto) com os documentos do self-test do CD04; cd04_v1 e cd04_v2 publicadas (mesmo codigo da 2.0.0,
    que a 2.1.0 reproduz: V-E0);
  - cd03_v2 = piloto + documentos de fundos novos (n_extra a mais, para o 'parar' ter tempo de agir);
  - scripts/cd04_extrair_texto_fnet.py = a 2.0.0 instalada.
Uso: python montar_projeto_cd04.py <pasta nova> <cd04 2.0.0.py> <cd04 2.1.0.py> [n_extra]"""
import ast
import hashlib
import importlib.util
import inspect
import json
import shutil
import sys
import types
from pathlib import Path

import pandas as pd

raiz = Path(sys.argv[1]).resolve()
v200, v210 = Path(sys.argv[2]), Path(sys.argv[3])
n_extra = int(sys.argv[4]) if len(sys.argv) > 4 else 0
assert not raiz.exists(), raiz
spec = importlib.util.spec_from_file_location("cd04_lib", v210)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

# textos e casos do self-test (as atribuicoes antes do 'with tempfile...')
fn = ast.parse(inspect.getsource(m._self_test)).body[0]
ns = dict(m.__dict__)
for st in fn.body:
    if isinstance(st, ast.With):
        break
    if isinstance(st, ast.Assign):
        exec(compile(ast.Module([st], []), "<self_test>", "exec"), ns)
casos, pt, pt2, pt3, lixo = ns["casos"], ns["pt"], ns["pt2"], ns["pt3"], ns["lixo"]

cd03 = raiz / m.CD03_PADRAO
cd03.mkdir(parents=True)
inv, dl = [], []
for i, (cat, cont, fiis, cnpjs, st, ver, down) in casos.items():
    inv.append({"id": i, "categoriaDocumento": cat, "tipoDocumento": "Relatório Gerencial" if i == 201 else "",
                "especieDocumento": "", "status": st, "versao": ver,
                "available_at": pd.Timestamp("2025-05-15T19:20:00Z") + pd.Timedelta(days=i - 200),
                "data_entrega_local": "2025-05-15T16:20:00-03:00", "dataReferencia": "",
                "fiis": fiis, "cnpjs_consultados": cnpjs, "categoria_com_download": cat != "Informes Periódicos"})
    if down == "FALHA":
        dl.append({"id": i, "status_download": "FALHA", "arquivo": None, "sha256": None})
        continue
    dados = cont if isinstance(cont, bytes) else m.pdf_minimo(cont)
    ext = "xml" if i == 207 else "pdf"
    sha = hashlib.sha256(dados).hexdigest()
    pasta = raiz / "data/text_corpus/raw/fnet/documentos" / str(i)
    pasta.mkdir(parents=True)
    (pasta / f"{sha}.{ext}").write_bytes(dados)
    dl.append({"id": i, "status_download": "OK", "arquivo": f"data/text_corpus/raw/fnet/documentos/{i}/{sha}.{ext}",
               "sha256": "0" * 64 if down == "SHA_ERRADO" else sha})
pd.DataFrame(inv).to_parquet(cd03 / "cd03_inventario_fnet.parquet")
pd.DataFrame(dl).to_parquet(cd03 / "cd03_downloads.parquet")
pd.DataFrame({"FII": ["AAAA11", "BBBB11", "CCCC11"],
              "cnpj": ["11.111.111/0001-11", "22.222.222/0001-22", "99.999.999/0001-99"],
              "situacao_atribuicao": ["ATRIBUIDO", "ATRIBUIDO", "EXCLUIDO_DECISAO"]}).to_parquet(cd03 / "cd03_cnpjs_fii.parquet")
(cd03 / "cd03_manifesto.json").write_text("{}", encoding="utf-8")

# referencias do piloto: cd04_v1 (extrair) e cd04_v2 (ocr), pelo caminho da 2.0.0
a = types.SimpleNamespace(root=raiz, cd03=m.CD03_PADRAO, write=True, limite=None, sem_v1=False,
                          n_sorteio=m.N_AUDIT_SORTEIO, n_baixa=m.N_AUDIT_BAIXA, output_dir=None, auditoria=None,
                          output_avaliacao=None)
assert m.executar_extracao(a) == 0
b = types.SimpleNamespace(root=raiz, cd04=m.SAIDA_PADRAO, output_dir=None, write=True, limite=None, workers=4,
                          n_v3=m.V3["n_paginas"], n_v5=m.N_AUDIT_V5, auditoria=None, output_avaliacao=None, planilha="v5")
assert m.executar_ocr(b) == 0

# cd03_v2: piloto + fundos novos
v2 = raiz / "data/text_corpus/registry/cd03_v2"
v2.mkdir(parents=True)
inv2, dl2 = list(inv), list(dl)
novos = {301: ("Relatórios", [pt + " novo um", pt3 + " novo um", pt2 + " novo um"]),
         302: ("Assembleia", m.pdf_imagem([pt2 + " novo", pt + " novo"])),
         303: ("Fato Relevante", [pt2 + " fato novo", pt3 + " fato novo"]),
         304: ("Comunicado ao Mercado", [lixo, pt3 + " comunicado novo"]),
         305: ("Relatórios", [pt3 + " cinco", pt + " cinco", pt2 + " cinco"]),
         306: ("Aviso aos Cotistas", [pt + " aviso novo", pt2 + " aviso novo"])}
for k in range(n_extra):
    novos[400 + k] = ("Relatórios", [pt + f" extra {k}", pt3 + f" extra {k}", pt2 + f" extra {k}"] * 4)
for i, (cat, cont) in novos.items():
    dados = cont if isinstance(cont, bytes) else m.pdf_minimo(cont)
    sha = hashlib.sha256(dados).hexdigest()
    pasta = raiz / "data/text_corpus/raw/fnet/documentos" / str(i)
    pasta.mkdir(parents=True)
    (pasta / f"{sha}.pdf").write_bytes(dados)
    inv2.append({"id": i, "categoriaDocumento": cat, "tipoDocumento": "", "especieDocumento": "", "status": "AC",
                 "versao": "1", "available_at": pd.Timestamp("2025-08-01T15:00:00Z") + pd.Timedelta(days=i % 200),
                 "data_entrega_local": "2025-08-01T12:00:00-03:00", "dataReferencia": "", "fiis": "DDDD11",
                 "cnpjs_consultados": "33.333.333/0001-33", "categoria_com_download": True})
    dl2.append({"id": i, "status_download": "OK", "arquivo": f"data/text_corpus/raw/fnet/documentos/{i}/{sha}.pdf",
                "sha256": sha})
pd.DataFrame(inv2).to_parquet(v2 / "cd03_inventario_fnet.parquet")
pd.DataFrame(dl2).to_parquet(v2 / "cd03_downloads.parquet")
pd.DataFrame({"FII": ["AAAA11", "BBBB11", "CCCC11", "DDDD11"],
              "cnpj": ["11.111.111/0001-11", "22.222.222/0001-22", "99.999.999/0001-99", "33.333.333/0001-33"],
              "situacao_atribuicao": ["ATRIBUIDO", "ATRIBUIDO", "EXCLUIDO_DECISAO", "ATRIBUIDO"]}).to_parquet(
    v2 / "cd03_cnpjs_fii.parquet")
(v2 / "cd03_manifesto.json").write_text(json.dumps({"ensaio": True}), encoding="utf-8")

# CD04 2.0.0 instalada
(raiz / "scripts").mkdir(exist_ok=True)
shutil.copy2(v200, raiz / "scripts/cd04_extrair_texto_fnet.py")
print(f"projeto sintetico em {raiz}: cd04_v1, cd04_v2, cd03_v2 (+{len(novos)} documentos novos); CD04 2.0.0 instalada")
