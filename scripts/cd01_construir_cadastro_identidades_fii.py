#!/usr/bin/env python3
"""CD01: cadastro exploratorio e auditavel de identidade de FIIs.

Por padrao: apenas leitura e pre-visualizacao. Use --write para publicar
uma pasta de saida NOVA. Nunca sobrescreve uma saida existente.

Nao valida juridicamente nomes, CNPJs nem a negociacao de cada ISIN.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import tempfile
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

BASELINE = {
    "fiis": 346,
    "pares_nome": 840,
    "nomes_normalizados": 793,
    "nomes_compartilhados": 1,
    "conflitos_nome_semana": 0,
    "fiis_isin_provento_validado": 329,
    "fiis_um_isin_validado": 212,
    "fiis_multiplos_isins_validados": 117,
}
MAGM_INFORMADO = {
    "cnpj_fundo": "60.395.755/0001-64",
    "cnpj_classe": "60.355.424/0001-09",
    "nome_classe": (
        "MAG MULTIESTRATÉGIA CLASSE DE INVESTIMENTO IMOBILIÁRIO "
        "RESPONSABILIDADE LIMITADA"
    ),
    "fonte": (
        "informado_pelo_usuario; "
        "https://sistemas.cvm.gov.br/asp/cvmwww/fundos/"
        "fidcadingl.asp?cdcvm=325054"
    ),
    "estado": "INFORMADO_PENDENTE_CONFERENCIA_DOCUMENTAL_LOCAL",
}


def normalizar_nome(texto: str) -> str:
    s = unicodedata.normalize("NFKD", str(texto).upper())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", re.sub(r"[^A-Z0-9]+", " ", s)).strip()


def sha256_arquivo(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for parte in iter(lambda: f.read(1024 * 1024), b""):
            h.update(parte)
    return h.hexdigest()


def texto_limpo(s: pd.Series) -> pd.Series:
    x = s.astype("string").str.strip()
    return x.mask(x.eq("").fillna(False))


def executar(raiz: Path, gravar: bool, destino_relativo: str) -> None:
    painel_p = raiz / "data/processed/06_painel_macro.parquet"
    prov_p = raiz / "data/interim/02c_proventos_reconciliados.csv"
    b3_p = raiz / "data/external/fundosListados-18-02-26.csv"
    entradas = [painel_p, prov_p, b3_p]
    faltantes = [str(p) for p in entradas if not p.is_file()]
    if faltantes:
        raise FileNotFoundError("Entradas ausentes: " + "; ".join(faltantes))

    painel = pd.read_parquet(
        painel_p, columns=["FII", "week", "DNOME", "elegivel__U0_26_13"]
    )
    painel["FII"] = texto_limpo(painel["FII"]).str.upper()
    painel["DNOME"] = texto_limpo(painel["DNOME"])
    painel["week"] = pd.to_datetime(painel["week"], errors="coerce")
    if painel["week"].isna().any():
        raise ValueError("Datas week invalidas no painel")
    universo = sorted(set(painel.loc[
        painel["elegivel__U0_26_13"].eq(True).fillna(False), "FII"
    ].dropna().tolist()))
    if len(universo) != BASELINE["fiis"]:
        raise ValueError(f"Universo U0: {len(universo)} (esperado 346)")
    painel = painel.loc[painel["FII"].isin(universo)].copy()
    nomes_brutos = painel.dropna(subset=["DNOME"])
    conflitos = (
        nomes_brutos.groupby(["FII", "week"])["DNOME"]
        .nunique().gt(1).sum()
    )
    nomes = (
        nomes_brutos.groupby(["FII", "DNOME"], as_index=False)
        .agg(
            primeira_observacao=("week", "min"),
            ultima_observacao=("week", "max"),
            n_semanas=("week", "nunique"),
        )
        .sort_values(["FII", "DNOME"]).reset_index(drop=True)
    )
    nomes["nome_normalizado"] = nomes["DNOME"].map(normalizar_nome)
    contagem_fiis_nome = nomes.groupby("nome_normalizado")["FII"].nunique()
    nomes["n_fiis_nome_normalizado"] = (
        nomes["nome_normalizado"].map(contagem_fiis_nome).astype("int64")
    )
    nomes["status_nome"] = nomes["n_fiis_nome_normalizado"].map(
        lambda n: "AMBIGUO_COMPARTILHADO" if n > 1 else "OBSERVADO_PAINEL"
    )
    # Nomes presentes no painel ainda nao receberam validacao documental.
    nomes["apto_vinculacao_automatica"] = False
    nomes["fonte"] = "data/processed/06_painel_macro.parquet:DNOME"

    prov = pd.read_csv(
        prov_p,
        usecols=["FII", "ISIN", "status", "fonte", "evidencia", "DATA_COM"],
        dtype="string",
    )
    for campo in ("FII", "ISIN", "status", "fonte", "evidencia"):
        prov[campo] = texto_limpo(prov[campo])
    prov["FII"] = prov["FII"].str.upper()
    prov["ISIN"] = prov["ISIN"].str.upper()
    prov["status"] = prov["status"].str.upper()
    prov["DATA_COM"] = pd.to_datetime(prov["DATA_COM"], errors="coerce")
    prov = prov.loc[prov["FII"].isin(universo)].copy()
    prov_isin = prov.dropna(subset=["ISIN"])
    validado = prov_isin["status"].eq("VALIDADO").fillna(False)
    validados = prov_isin.loc[validado]
    isins_por_fii = validados.groupby("FII")["ISIN"].nunique()

    linhas_instrumentos = []
    for (fii, isin), g in prov_isin.groupby(["FII", "ISIN"], sort=True):
        g_validado = g.loc[g["status"].eq("VALIDADO").fillna(False)]
        fontes = sorted({
            pedaço.strip()
            for valor in g["fonte"].dropna()
            for pedaço in str(valor).split("|")
            if pedaço.strip()
        })
        evidencias = sorted(set(str(v) for v in g["evidencia"].dropna()))
        linhas_instrumentos.append({
            "FII": fii,
            "ISIN": isin,
            "n_proventos_com_isin": len(g),
            "n_proventos_validados": len(g_validado),
            "fontes_eventos": "|".join(fontes) if fontes else None,
            "evidencia_exemplo": evidencias[0] if evidencias else None,
            "primeira_data_com_observada": g["DATA_COM"].min(),
            "ultima_data_com_observada": g["DATA_COM"].max(),
            "status_associacao_evento": (
                "VALIDADO_EM_PROVENTO" if len(g_validado)
                else "SEM_PROVENTO_VALIDADO"
            ),
            "instrumento_negociado_confirmado": False,
            "fonte": "data/interim/02c_proventos_reconciliados.csv",
        })
    instrumentos = pd.DataFrame(linhas_instrumentos)

    # Catalogo B3: codigo-base serve somente como candidato, nao como
    # comprovacao juridica ou relacao automatica fundo-classe-instrumento.
    b3 = pd.read_csv(b3_p, sep=";", encoding="cp1252", dtype="string")
    if not {"Código", "Razão Social"}.issubset(b3.columns):
        raise ValueError("Colunas esperadas ausentes no cadastro B3")
    b3["codigo_base"] = texto_limpo(b3["Código"]).str.upper()
    b3["razao_social"] = texto_limpo(b3["Razão Social"])
    b3 = b3.dropna(subset=["codigo_base", "razao_social"])
    b3_nomes = (
        b3.groupby("codigo_base")["razao_social"]
        .apply(lambda s: sorted(set(s.tolist()))).to_dict()
    )

    nomes_mais_recentes = (
        nomes.sort_values(["FII", "ultima_observacao", "DNOME"])
        .drop_duplicates("FII", keep="last")
        .set_index("FII")["DNOME"].to_dict()
    )
    n_nomes = nomes.groupby("FII").size().to_dict()
    cadastro_linhas = []
    for fii in universo:
        candidatos = b3_nomes.get(re.sub(r"\d+$", "", fii), [])
        magm = fii == "MAGM11"
        referencia = nomes_mais_recentes.get(fii)
        fonte_referencia = "PAINEL_DNOME_ULTIMA_OBSERVACAO" if referencia else "SEM_NOME"
        if magm and not referencia:
            referencia = MAGM_INFORMADO["nome_classe"]
            fonte_referencia = "INFORMADO_USUARIO_CLASSE_MAGM"
        cadastro_linhas.append({
            "FII": fii,
            "nome_referencia": referencia,
            "origem_nome_referencia": fonte_referencia,
            "cnpj_fundo": MAGM_INFORMADO["cnpj_fundo"] if magm else None,
            "cnpj_classe": MAGM_INFORMADO["cnpj_classe"] if magm else None,
            "n_nomes_observados": int(n_nomes.get(fii, 0)),
            "n_isins_validados_proventos": int(isins_por_fii.get(fii, 0)),
            "n_candidatos_b3_codigo_base": len(candidatos),
            "nomes_candidatos_b3_json": json.dumps(candidatos, ensure_ascii=False),
            "status_identidade": (
                MAGM_INFORMADO["estado"] if magm else "PARCIAL_OBSERVADA"
            ),
            "fonte_identidade": (
                MAGM_INFORMADO["fonte"] if magm
                else "painel_DNOME; B3_codigo_base_apenas_candidato"
            ),
        })
    cadastro = pd.DataFrame(cadastro_linhas)

    metricas = {
        "fiis": len(cadastro),
        "pares_nome": len(nomes),
        "nomes_normalizados": nomes["nome_normalizado"].nunique(),
        "nomes_compartilhados": int(contagem_fiis_nome.gt(1).sum()),
        "conflitos_nome_semana": int(conflitos),
        "fiis_isin_provento_validado": len(isins_por_fii),
        "fiis_um_isin_validado": int(isins_por_fii.eq(1).sum()),
        "fiis_multiplos_isins_validados": int(isins_por_fii.gt(1).sum()),
        "pares_fii_isin_documentados": len(instrumentos),
        "fiis_sem_isin_em_provento_validado": len(universo) - len(isins_por_fii),
        "fiis_sem_nome_no_painel": len(universo) - nomes["FII"].nunique(),
    }
    falhas = {k: (metricas[k], esperado) for k, esperado in BASELINE.items()
              if metricas[k] != esperado}
    if falhas:
        raise ValueError(f"Auditoria CD01 divergiu da linha de base: {falhas}")
    if not cadastro["FII"].is_unique or set(cadastro["FII"]) != set(universo):
        raise ValueError("Cadastro principal nao e univoco ou diverge do U0")
    if nomes.duplicated(["FII", "DNOME"]).any():
        raise ValueError("Pares FII-DNOME duplicados")
    if not instrumentos.empty and instrumentos.duplicated(["FII", "ISIN"]).any():
        raise ValueError("Pares FII-ISIN duplicados")
    for t in (nomes, instrumentos):
        if not set(t["FII"]).issubset(universo):
            raise ValueError("FII fora do universo U0")

    print("=== CD01 | PRE-VISUALIZACAO AUDITADA ===")
    for k, v in metricas.items():
        print(f"{k}: {v}")
    compartilhados = contagem_fiis_nome[contagem_fiis_nome.gt(1)]
    print("Nomes ambiguos:")
    for nm in compartilhados.index:
        fiis = sorted(nomes.loc[nomes["nome_normalizado"].eq(nm), "FII"].unique())
        print(" ", nm, "=>", ", ".join(fiis))
    print("MAGM11:")
    print(cadastro.loc[cadastro["FII"].eq("MAGM11"), [
        "FII", "cnpj_fundo", "cnpj_classe", "status_identidade"
    ]].to_string(index=False))

    hashes = {str(p.relative_to(raiz)): sha256_arquivo(p) for p in entradas}
    dados_manifesto = {
        "script": "cd01_construir_cadastro_identidades_fii.py",
        "script_sha256": sha256_arquivo(Path(__file__).resolve()),
        "run_utc": datetime.now(timezone.utc).isoformat(),
        "versao_metodologica": "CD01_v1",
        "universo": "FII elegivel__U0_26_13 em ao menos uma semana",
        "inputs_sha256": hashes,
        "informacao_manual_magm": MAGM_INFORMADO,
        "metricas": metricas,
        "baseline_verificada": BASELINE,
        "limites": [
            "Nomes DNOME sao observacoes no painel, nao validade juridica",
            "Codigo-base B3 e apenas candidato, nao prova de identidade",
            "ISIN em provento VALIDADO nao comprova natureza de instrumento negociado",
            "CNPJs MAGM informados pelo usuario; conferir documento regulatorio local",
            "Nomes observados nao habilitam associacao automatica ate validacao",
        ],
    }
    print("Hashes SHA-256 dos insumos:")
    for p, h in hashes.items():
        print(" ", p, h)

    if not gravar:
        print("MODO PRE-VISUALIZACAO: nenhuma saida gravada.")
        return

    destino = (raiz / destino_relativo).resolve()
    if not destino.is_relative_to(raiz.resolve()):
        raise ValueError("Destino fora da raiz do projeto")
    if destino.exists():
        raise FileExistsError(f"Saida existente, sem sobrescrita: {destino}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    pasta_tmp = Path(tempfile.mkdtemp(prefix=".cd01_tmp_", dir=destino.parent))
    try:
        cadastro.to_parquet(pasta_tmp / "cd01_cadastro_fiis.parquet", index=False)
        nomes.to_parquet(pasta_tmp / "cd01_denominacoes_fiis.parquet", index=False)
        instrumentos.to_parquet(pasta_tmp / "cd01_associacoes_isin.parquet", index=False)
        dados_manifesto["outputs_sha256"] = {
            p.name: sha256_arquivo(p)
            for p in sorted(pasta_tmp.glob("*.parquet"))
        }
        with (pasta_tmp / "cd01_manifesto.json").open("w", encoding="utf-8") as f:
            json.dump(dados_manifesto, f, ensure_ascii=False, indent=2)
        os.rename(pasta_tmp, destino)
    finally:
        if pasta_tmp.exists():
            shutil.rmtree(pasta_tmp)
    print(f"PUBLICADO EM: {destino}")
    print("Nenhum arquivo quantitativo original foi modificado.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--write", action="store_true", help="Publica pasta nova apos auditoria")
    parser.add_argument(
        "--output-dir", default="data/text_corpus/registry/cd01_v1",
        help="Destino relativo ao projeto (nao pode existir)",
    )
    args = parser.parse_args()
    executar(args.root.resolve(), args.write, args.output_dir)


if __name__ == "__main__":
    main()
