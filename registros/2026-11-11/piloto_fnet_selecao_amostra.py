#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PF00 - proposta de amostra para o piloto FNET (SOMENTE LEITURA).

Nao grava nenhum arquivo e nao altera o projeto. Imprime:
  1) caracterizacao dos 346 FIIs do U0_26_13 (segmento, coorte, liquidez);
  2) alocacao por estrato e amostra proposta (deterministica, sem sorteio);
  3) casos de borda para testar a vinculacao de entidades (script 25);
  4) SHA-256 dos insumos, para registro no diario.

Criterios propostos (sujeitos a aprovacao):
  - estrato = segmento predominante (moda de DSEGM nas semanas elegiveis;
    segmentos com menos de 10 fundos sao agrupados) x coorte (primeira semana
    elegivel antes/depois de 01/06/2016, marco do envio exclusivo via Fundos.Net,
    Oficio-Circular CVM/SIN 4/2016);
  - alocacao: 1 fundo por estrato + restante proporcional (maiores restos);
  - dentro do estrato: fundos em quantis igualmente espacados da liquidez
    (mediana de CVTOT nas semanas elegiveis); em estratos com 1 vaga, o quantil
    alvo alterna entre baixa (1/6), alta (5/6) e media (1/2) liquidez, na ordem
    alfabetica dos estratos, para a amostra cobrir os tres niveis;
  - casos de borda fora da cota: MAGM11 (sem DNOME), FIIs com nome normalizado
    compartilhado e o FII com mais denominacoes observadas.

Uso:
  python piloto_fnet_selecao_amostra.py --root /caminho/Doutorado_Gilberto
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

UNIVERSO_ESPERADO = 346
MARCO_FNET = pd.Timestamp("2016-06-01")
N_ALVO = 16
MIN_FUNDOS_SEGMENTO = 10
CICLO_QUANTIL_UNICO = (1 / 6, 5 / 6, 1 / 2)


def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def moda_estavel(s: pd.Series):
    """Moda; empate resolvido pela ordem alfabetica (reprodutivel)."""
    s = s.dropna()
    if s.empty:
        return pd.NA
    vc = s.value_counts()
    return sorted(vc[vc.eq(vc.max())].index.tolist())[0]


def alocar(tamanhos: pd.Series, n_alvo: int) -> pd.Series:
    """1 por estrato + restante proporcional ao tamanho (maiores restos)."""
    tamanhos = tamanhos.sort_index()
    k = len(tamanhos)
    n = max(n_alvo, k)
    aloc = pd.Series(1, index=tamanhos.index, dtype="int64")
    resto = n - k
    if resto > 0:
        cota = tamanhos / tamanhos.sum() * resto
        base = np.floor(cota).astype("int64")
        aloc = aloc + base
        frac = (cota - base).to_dict()
        faltam = int(resto - base.sum())
        for estrato in sorted(frac, key=lambda e: (-frac[e], e))[:faltam]:
            aloc[estrato] += 1
    return aloc.clip(upper=tamanhos)


def escolher(grupo: pd.DataFrame, k: int, quantil_unico: float = 0.5) -> list[str]:
    """Fundos nos quantis (i+0,5)/k da liquidez; com k=1, usa quantil_unico."""
    g = grupo.sort_values(["liquidez_mediana_cvtot", "FII"],
                          na_position="last", kind="mergesort")
    m = len(g)
    quantis = [quantil_unico] if k == 1 else [(i + 0.5) / k for i in range(k)]
    pos = sorted({min(m - 1, int(np.floor(q * m))) for q in quantis})
    return g.iloc[pos]["FII"].tolist()


def main() -> None:
    ap = argparse.ArgumentParser(description="Proposta de amostra do piloto FNET (somente leitura)")
    ap.add_argument("--root", type=Path, required=True, help="raiz do projeto Doutorado_Gilberto")
    ap.add_argument("--n-alvo", type=int, default=N_ALVO, help="tamanho da parte estratificada")
    a = ap.parse_args()
    raiz = a.root.resolve()

    painel_p = raiz / "data/processed/06_painel_macro.parquet"
    cad_p = raiz / "data/text_corpus/registry/cd01_v1/cd01_cadastro_fiis.parquet"
    den_p = raiz / "data/text_corpus/registry/cd01_v1/cd01_denominacoes_fiis.parquet"
    for p in (painel_p, cad_p, den_p):
        if not p.is_file():
            raise SystemExit(f"Insumo ausente: {p}")

    p = pd.read_parquet(painel_p, columns=["FII", "week", "DSEGM", "CVTOT", "elegivel__U0_26_13"])
    p["FII"] = p["FII"].astype("string").str.strip().str.upper()
    p["week"] = pd.to_datetime(p["week"], errors="raise")
    el = p.loc[p["elegivel__U0_26_13"].eq(True).fillna(False)].copy()
    universo = sorted(el["FII"].dropna().unique().tolist())
    if len(universo) != UNIVERSO_ESPERADO:
        raise SystemExit(f"Universo U0 com {len(universo)} FIIs (esperado {UNIVERSO_ESPERADO})")

    el["DSEGM"] = el["DSEGM"].astype("string").str.strip()
    el["CVTOT"] = pd.to_numeric(el["CVTOT"], errors="coerce")
    g = el.groupby("FII", sort=True)
    f = pd.DataFrame({
        "segmento": g["DSEGM"].agg(moda_estavel),
        "n_segmentos_distintos": g["DSEGM"].nunique(),
        "primeira_semana_elegivel": g["week"].min(),
        "ultima_semana_elegivel": g["week"].max(),
        "semanas_elegiveis": g["week"].nunique(),
        "liquidez_mediana_cvtot": g["CVTOT"].median(),
    })
    f["segmento"] = f["segmento"].astype("string").fillna("SEM_SEGMENTO")
    f["coorte"] = np.where(f["primeira_semana_elegivel"] < MARCO_FNET, "ate_mai2016", "desde_jun2016")
    cont = f["segmento"].value_counts()
    raros = set(cont[cont < MIN_FUNDOS_SEGMENTO].index)
    f["segmento_estrato"] = f["segmento"].where(~f["segmento"].isin(raros), "OUTROS_AGRUPADO")
    f["estrato"] = f["segmento_estrato"].astype(str) + " | " + f["coorte"].astype(str)
    f["tercil_liquidez"] = pd.qcut(f["liquidez_mediana_cvtot"].rank(method="first"),
                                   3, labels=["baixa", "media", "alta"]).astype(str)

    cad = pd.read_parquet(cad_p, columns=["FII", "n_nomes_observados",
                                          "n_isins_validados_proventos", "status_identidade"])
    cad["FII"] = cad["FII"].astype("string").str.upper()
    f = f.join(cad.set_index("FII"), how="left")

    tam = f["estrato"].value_counts()
    aloc = alocar(tam, a.n_alvo)
    motivos: dict[str, list[str]] = {}
    n_unicos = 0
    for estrato, k in aloc.items():
        grupo = f.loc[f["estrato"].eq(estrato)].reset_index()
        q_unico = CICLO_QUANTIL_UNICO[n_unicos % len(CICLO_QUANTIL_UNICO)]
        if int(k) == 1:
            n_unicos += 1
        for fii in escolher(grupo, int(k), q_unico):
            motivos.setdefault(fii, []).append("ESTRATIFICADA")

    den = pd.read_parquet(den_p, columns=["FII", "n_fiis_nome_normalizado"])
    den["FII"] = den["FII"].astype("string").str.upper()
    borda: list[tuple[str, str]] = []
    if "MAGM11" in f.index:
        borda.append(("MAGM11", "BORDA_SEM_DNOME"))
    for fii in sorted(den.loc[den["n_fiis_nome_normalizado"].gt(1), "FII"].unique()):
        borda.append((fii, "BORDA_NOME_COMPARTILHADO"))
    maxn = f["n_nomes_observados"].max()
    borda.append((sorted(f.index[f["n_nomes_observados"].eq(maxn)])[0], "BORDA_MAIS_DENOMINACOES"))
    for fii, m in borda:
        motivos.setdefault(fii, []).append(m)

    amostra = f.loc[sorted(motivos)].copy()
    amostra["motivo"] = [";".join(motivos[x]) for x in amostra.index]

    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    pd.set_option("display.max_rows", 200)
    print("=== PF00 | PROPOSTA DE AMOSTRA DO PILOTO FNET (somente leitura) ===")
    print(f"Universo U0_26_13: {len(f)} FIIs | semanas elegiveis: {len(el)}")
    print("\n--- Segmento predominante (DSEGM, semanas elegiveis) ---")
    print(cont.to_string())
    print(f"FIIs com mais de um segmento ao longo das semanas elegiveis: "
          f"{int(f['n_segmentos_distintos'].gt(1).sum())}")
    print("\n--- Coorte (primeira semana elegivel vs 01/06/2016) ---")
    print(f["coorte"].value_counts().to_string())
    print("\n--- Estratos: tamanho e alocacao ---")
    print(pd.DataFrame({"fundos": tam.sort_index(), "alocados": aloc}).to_string())
    print(f"\n--- Amostra proposta: {len(amostra)} FIIs "
          f"({int(amostra['motivo'].str.contains('ESTRATIFICADA').sum())} estratificados + casos de borda) ---")
    saida = amostra.reset_index()[[
        "FII", "segmento", "coorte", "primeira_semana_elegivel", "semanas_elegiveis",
        "liquidez_mediana_cvtot", "tercil_liquidez", "n_nomes_observados",
        "n_isins_validados_proventos", "status_identidade", "motivo"]].copy()
    saida["primeira_semana_elegivel"] = saida["primeira_semana_elegivel"].dt.date
    saida["liquidez_mediana_cvtot"] = (saida["liquidez_mediana_cvtot"] / 1e3).round(1)
    saida = saida.rename(columns={"liquidez_mediana_cvtot": "liq_mediana_R$mil"})
    print(saida.to_string(index=False))
    print("\n--- Cobertura da amostra ---")
    print("Segmentos:", amostra["segmento"].nunique(), "de", f["segmento"].nunique())
    print("Coortes:", amostra["coorte"].value_counts().to_dict())
    print("Tercis de liquidez:", amostra["tercil_liquidez"].value_counts().to_dict())
    print("\n--- SHA-256 dos insumos ---")
    for q in (painel_p, cad_p, den_p):
        print(f"{q.relative_to(raiz)}  {sha256(q)}")
    print("\nNENHUM ARQUIVO FOI GRAVADO.")


if __name__ == "__main__":
    main()
