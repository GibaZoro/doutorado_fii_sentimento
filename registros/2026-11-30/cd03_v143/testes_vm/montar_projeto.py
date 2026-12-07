"""Monta um projeto sintetico (CD01, informes da CVM e registro de decisoes) para o ensaio do roteiro.

Uso: python montar_projeto.py <pasta do projeto> <cd03 ja instalado (v1.3 ou 1.4.0)>
Os mesmos cenarios do self-test 1.4.1 (KKKK11 e TTTT11 em R2, SSSS11 em R1, sete pares em R3)."""
import csv
import io
import shutil
import sys
import zipfile
from pathlib import Path

import pandas as pd

raiz = Path(sys.argv[1])
for sub in ("scripts", "config", "data/text_corpus/registry/cd01_v1", "data/raw/cvm"):
    (raiz / sub).mkdir(parents=True, exist_ok=True)
shutil.copy2(sys.argv[2], raiz / "scripts" / "cd03_coletar_documentos_fnet.py")


def cnpj(n):
    d = f"{10 + n:02d}000000000{n:03d}"
    return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"


def meses(ini, fim, sem=()):
    a, m = int(ini[:4]), int(ini[5:7])
    fa, fm = int(fim[:4]), int(fim[5:7])
    out = []
    while (a, m) <= (fa, fm):
        x = f"{a:04d}-{m:02d}"
        if x not in sem:
            out.append(x)
        m += 1
        if m == 13:
            a, m = a + 1, 1
    return out


cen = [
    # como o KISU11 real: o incumbente nao tem informe em 2 dos 5 meses do entrante
    ("KKKK11", "BRKKKKCTF001", cnpj(1), meses("2020-10", "2026-09", ("2026-06", "2026-07")), "KILIMA TESTE"),
    ("KKKK11", "BRKKKKCTF001", cnpj(2), meses("2026-05", "2026-09"), "RIVIERA TESTE"),
    ("TTTT11", "BRTTTTCTF002", cnpj(4), meses("2018-01", "2026-09"), "TRX TESTE"),
    ("TTTT11", "BRTTTTCTF002", cnpj(3), meses("2025-11", "2026-09"), "LIQUIDEZ TESTE"),
    ("SSSS11", "BRSSSSCTF003", cnpj(5), meses("2016-10", "2021-01"), "FUNDO S"),
    ("SSSS11", "BRSSSSCTF003", cnpj(6), meses("2021-01", "2026-09"), "FUNDO S CLASSE"),
    ("UUUU11", "BRUUUUCTF004", cnpj(7), meses("2020-01", "2026-09"), "FUNDO U"),
    ("UUUU11", "BRUUUUCTF004", cnpj(8), meses("2020-01", "2022-01"), "FUNDO U2"),
    ("AAAA11", "BRAAAACTF011", cnpj(20), meses("2018-01", "2026-09"), "FUNDO A"),
]
universo = sorted({c[0] for c in cen} | {"SEMC11"})
isins = sorted({(c[0], c[1]) for c in cen})
pd.DataFrame({"FII": [f for f, _ in isins], "ISIN": [i for _, i in isins],
              "n_proventos_validados": [1] * len(isins)}).to_parquet(
    raiz / "data/text_corpus/registry/cd01_v1/cd01_associacoes_isin.parquet")
pd.DataFrame({"FII": universo, "cnpj_fundo": [None] * len(universo), "cnpj_classe": [None] * len(universo),
              "status_identidade": ["PARCIAL_OBSERVADA"] * len(universo)}).to_parquet(
    raiz / "data/text_corpus/registry/cd01_v1/cd01_cadastro_fiis.parquet")
por_ano = {}
for fii, isin, c, ms, nome in cen:
    for mm in ms:
        por_ano.setdefault(int(mm[:4]), []).append([c, f"{mm}-01", nome, isin])
for ano, linhas in por_ano.items():
    cab = (["CNPJ_Fundo", "Data_Referencia", "Nome_Fundo", "Codigo_ISIN"] if ano <= 2020 else
           ["CNPJ_Fundo_Classe", "Data_Referencia", "Nome_Fundo_Classe", "Codigo_ISIN"])
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(cab)
    w.writerows(linhas)
    with zipfile.ZipFile(raiz / "data/raw/cvm" / f"02a_cvm_inf_mensal_{ano}.zip", "w") as z:
        z.writestr(f"inf_mensal_fii_geral_{ano}.csv", buf.getvalue().encode("latin-1"))
(raiz / "config/cd03_decisoes_identidade.csv").write_text(
    "FII,cnpj,decisao,motivo,evidencias,decidido_em,aprovado_por\n"
    f"KKKK11,{cnpj(2)},EXCLUIR,Outro fundo informa o ISIN,CVM 2026,2026-11-11,Teste\n", encoding="utf-8")
print("projeto sintetico em", raiz)
