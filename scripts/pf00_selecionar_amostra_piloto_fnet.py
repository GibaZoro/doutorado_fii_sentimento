#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PF00 v2 - proposta de amostra para o piloto FNET (SOMENTE LEITURA no projeto).

Mudancas em relacao a v1 (motivo: a v1 escolheu 11 de 20 FIIs com primeira semana
elegivel em 2024-2026, o que impede medir a cobertura documental de 2016-2023):
  - coorte em 3 niveis: ate_mai2016 | jun2016_dez2020 | desde_2021;
  - macrossegmento (PAPEL, TIJOLO, MISTO) no lugar do segmento fino, para manter
    9 estratos; o segmento fino passa a ser diversificado DENTRO do estrato;
  - parte estratificada exige >= 104 semanas elegiveis (2 anos de historico);
  - casos de borda ficam isentos do minimo e ganham o FII com mais ISINs validados;
  - opcional --exportar-caracterizacao: grava a tabela por FII FORA do projeto
    (recusa caminho dentro da raiz), para ajustes sem nova execucao.

Criterios mantidos: deterministico, sem sorteio; 1 vaga por estrato + restante
proporcional (maiores restos); liquidez = mediana de CVTOT nas semanas elegiveis;
estratos de 1 vaga alternam quantil de liquidez 1/6, 5/6, 1/2.
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

UNIVERSO_ESPERADO = 346
CORTE_1 = pd.Timestamp("2016-06-01")   # envio exclusivo via Fundos.Net (OC CVM/SIN 4/2016)
CORTE_2 = pd.Timestamp("2021-01-01")
N_ALVO = 15
MIN_SEMANAS = 104
CICLO_QUANTIL_UNICO = (1 / 6, 5 / 6, 1 / 2)
MACRO = {
    "Títulos e Val. Mob.": "PAPEL",
    "Lajes Corporativas": "TIJOLO", "Logística": "TIJOLO", "Shoppings": "TIJOLO",
    "Residencial": "TIJOLO", "Hospital": "TIJOLO", "Escritórios": "TIJOLO",
    "Hotel": "TIJOLO", "Varejo": "TIJOLO",
    "Híbrido": "MISTO", "Multicategoria": "MISTO", "Outros": "MISTO",
}


def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def moda_estavel(s: pd.Series):
    s = s.dropna()
    if s.empty:
        return pd.NA
    vc = s.value_counts()
    return sorted(vc[vc.eq(vc.max())].index.tolist())[0]


def alocar(tamanhos: pd.Series, n_alvo: int) -> pd.Series:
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
        for estrato in sorted(frac, key=lambda e: (-frac[e], e))[: int(resto - base.sum())]:
            aloc[estrato] += 1
    return aloc.clip(upper=tamanhos)


def escolher(grupo: pd.DataFrame, k: int, quantil_unico: float) -> list[str]:
    """Quantis de liquidez; com k>1, prefere segmentos finos ainda nao usados."""
    g = grupo.sort_values(["liquidez_mediana_cvtot", "FII"], na_position="last",
                          kind="mergesort").reset_index(drop=True)
    m = len(g)
    quantis = [quantil_unico] if k == 1 else [(i + 0.5) / k for i in range(k)]
    usados_fii: set[str] = set()
    usados_seg: set[str] = set()
    escolhidos = []
    for q in quantis:
        alvo = min(m - 1, int(np.floor(q * m)))
        ordem = sorted(range(m), key=lambda j: (abs(j - alvo), j))
        livres = [j for j in ordem if g.at[j, "FII"] not in usados_fii]
        novos_seg = [j for j in livres if g.at[j, "segmento"] not in usados_seg]
        j = (novos_seg or livres)[0]
        usados_fii.add(g.at[j, "FII"])
        usados_seg.add(g.at[j, "segmento"])
        escolhidos.append(g.at[j, "FII"])
    return escolhidos


def main() -> None:
    ap = argparse.ArgumentParser(description="Proposta de amostra do piloto FNET v2")
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--n-alvo", type=int, default=N_ALVO)
    ap.add_argument("--exportar-caracterizacao", type=Path, default=None,
                    help="CSV de caracterizacao por FII, FORA da raiz do projeto")
    a = ap.parse_args()
    raiz = a.root.resolve()

    painel_p = raiz / "data/processed/06_painel_macro.parquet"
    cad_p = raiz / "data/text_corpus/registry/cd01_v1/cd01_cadastro_fiis.parquet"
    den_p = raiz / "data/text_corpus/registry/cd01_v1/cd01_denominacoes_fiis.parquet"
    for p in (painel_p, cad_p, den_p):
        if not p.is_file():
            raise SystemExit(f"Insumo ausente: {p}")
    if a.exportar_caracterizacao is not None:
        destino = a.exportar_caracterizacao.resolve()
        if destino.is_relative_to(raiz):
            raise SystemExit("Exportacao recusada: o destino fica dentro do projeto")
        if destino.exists():
            raise SystemExit(f"Exportacao recusada: arquivo ja existe: {destino}")

    p = pd.read_parquet(painel_p, columns=["FII", "week", "DSEGM", "CVTOT", "elegivel__U0_26_13"])
    p["FII"] = p["FII"].astype("string").str.strip().str.upper()
    p["week"] = pd.to_datetime(p["week"], errors="raise")
    primeira_semana_painel = p.groupby("FII")["week"].min()
    el = p.loc[p["elegivel__U0_26_13"].eq(True).fillna(False)].copy()
    if el["FII"].nunique() != UNIVERSO_ESPERADO:
        raise SystemExit(f"Universo U0 com {el['FII'].nunique()} FIIs (esperado {UNIVERSO_ESPERADO})")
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
    f["primeira_semana_painel"] = primeira_semana_painel.reindex(f.index)
    f["segmento"] = f["segmento"].astype("string").fillna("SEM_SEGMENTO")
    f["macrossegmento"] = f["segmento"].map(MACRO).fillna("SEM_MACRO").astype(str)
    f["coorte"] = np.select(
        [f["primeira_semana_elegivel"] < CORTE_1, f["primeira_semana_elegivel"] < CORTE_2],
        ["ate_mai2016", "jun2016_dez2020"], default="desde_2021")
    f["estrato"] = f["macrossegmento"] + " | " + f["coorte"]
    f["tercil_liquidez"] = pd.qcut(f["liquidez_mediana_cvtot"].rank(method="first"),
                                   3, labels=["baixa", "media", "alta"]).astype(str)
    cad = pd.read_parquet(cad_p, columns=["FII", "n_nomes_observados",
                                          "n_isins_validados_proventos", "status_identidade"])
    cad["FII"] = cad["FII"].astype("string").str.upper()
    f = f.join(cad.set_index("FII"), how="left")
    f["apto_estratificada"] = f["semanas_elegiveis"].ge(MIN_SEMANAS) & f["macrossegmento"].ne("SEM_MACRO")

    aptos = f.loc[f["apto_estratificada"]]
    tam = aptos["estrato"].value_counts()
    aloc = alocar(tam, a.n_alvo)
    motivos: dict[str, list[str]] = {}
    n_unicos = 0
    for estrato, k in aloc.items():
        q_unico = CICLO_QUANTIL_UNICO[n_unicos % len(CICLO_QUANTIL_UNICO)]
        if int(k) == 1:
            n_unicos += 1
        grupo = aptos.loc[aptos["estrato"].eq(estrato)].reset_index()
        for fii in escolher(grupo, int(k), q_unico):
            motivos.setdefault(fii, []).append("ESTRATIFICADA")

    den = pd.read_parquet(den_p, columns=["FII", "n_fiis_nome_normalizado"])
    den["FII"] = den["FII"].astype("string").str.upper()
    borda: list[tuple[str, str]] = []
    if "MAGM11" in f.index:
        borda.append(("MAGM11", "BORDA_SEM_DNOME"))
    for fii in sorted(den.loc[den["n_fiis_nome_normalizado"].gt(1), "FII"].unique()):
        borda.append((fii, "BORDA_NOME_COMPARTILHADO"))
    for col, rotulo in (("n_nomes_observados", "BORDA_MAIS_DENOMINACOES"),
                        ("n_isins_validados_proventos", "BORDA_MAIS_ISINS")):
        borda.append((sorted(f.index[f[col].eq(f[col].max())])[0], rotulo))
    for fii, m in borda:
        motivos.setdefault(fii, []).append(m)

    amostra = f.loc[sorted(motivos)].copy()
    amostra["motivo"] = [";".join(motivos[x]) for x in amostra.index]

    pd.set_option("display.width", 260)
    pd.set_option("display.max_columns", 30)
    pd.set_option("display.max_rows", 200)
    print("=== PF00 v2 | PROPOSTA DE AMOSTRA DO PILOTO FNET ===")
    print(f"Universo U0_26_13: {len(f)} FIIs | aptos a parte estratificada (>= {MIN_SEMANAS} semanas): "
          f"{int(f['apto_estratificada'].sum())}")
    print("\n--- Macrossegmento x coorte (todos os 346) ---")
    print(pd.crosstab(f["macrossegmento"], f["coorte"], margins=True).to_string())
    print("\n--- Macrossegmento x coorte (aptos) ---")
    print(pd.crosstab(aptos["macrossegmento"], aptos["coorte"], margins=True).to_string())
    print("\n--- Estratos aptos: tamanho e alocacao ---")
    print(pd.DataFrame({"fundos": tam.sort_index(), "alocados": aloc}).to_string())
    print(f"\n--- Amostra proposta: {len(amostra)} FIIs "
          f"({int(amostra['motivo'].str.contains('ESTRATIFICADA').sum())} estratificados + casos de borda) ---")
    saida = amostra.reset_index()[[
        "FII", "macrossegmento", "segmento", "coorte", "primeira_semana_painel",
        "primeira_semana_elegivel", "semanas_elegiveis", "liquidez_mediana_cvtot",
        "tercil_liquidez", "n_nomes_observados", "n_isins_validados_proventos", "motivo"]].copy()
    for c in ("primeira_semana_painel", "primeira_semana_elegivel"):
        saida[c] = saida[c].dt.date
    saida["liquidez_mediana_cvtot"] = (saida["liquidez_mediana_cvtot"] / 1e3).round(1)
    saida = saida.rename(columns={"liquidez_mediana_cvtot": "liq_R$mil",
                                  "n_nomes_observados": "nomes",
                                  "n_isins_validados_proventos": "isins"})
    print(saida.to_string(index=False))
    print("\n--- Cobertura da amostra ---")
    print("Segmentos finos:", amostra["segmento"].nunique(), "de", f["segmento"].nunique())
    print("Macrossegmentos:", amostra["macrossegmento"].value_counts().to_dict())
    print("Coortes:", amostra["coorte"].value_counts().to_dict())
    print("Tercis de liquidez:", amostra["tercil_liquidez"].value_counts().to_dict())
    print("\n--- SHA-256 dos insumos ---")
    for q in (painel_p, cad_p, den_p):
        print(f"{q.relative_to(raiz)}  {sha256(q)}")
    if a.exportar_caracterizacao is not None:
        f.reset_index().to_csv(destino, index=False, encoding="utf-8")
        print(f"\nCaracterizacao exportada (fora do projeto): {destino}  sha256={sha256(destino)}")
    print("\nNENHUM ARQUIVO FOI GRAVADO NO PROJETO.")


if __name__ == "__main__":
    main()
