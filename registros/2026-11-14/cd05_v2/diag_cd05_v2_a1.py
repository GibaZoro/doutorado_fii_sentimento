#!/usr/bin/env python3
"""Diagnostico da regra A1 (margem_pagina) do CD05 v2 (somente leitura; grava FORA do projeto).

Motivo: na previa da v2 na amostra piloto (14/11/2026), a A1 aprovada (chave da unidade em 3 ou mais paginas
do mesmo documento) retirou 11% dos caracteres narrativos de G1/G2, quase tudo de um documento de 526
paginas e, na maior parte, do meio da pagina, e nao da margem. O metodo citado para a A1 [lin2003headerfooter]
procura cabecalho e rodape entre as primeiras e as ultimas linhas de cada pagina. Este diagnostico mede, no
corpus inteiro e sem mudar nada:
  1. onde ficam na pagina as unidades retiradas pela A1 (distancia, em unidades, ate a borda da pagina);
  2. os documentos que mais perdem texto pela A1;
  3. a variante "A1 com posicao" (k = 1, 2, 3): a chave so conta como margem quando aparece entre as k
     primeiras ou k ultimas unidades de 3 ou mais paginas, e so a ocorrencia na borda sai da narrativa;
  4. as 50 unidades da rodada 1 da V8 (cd05_v1), com o rotulo dado e as marcas da v2 e das variantes.
     Aviso: o item 4 usa a amostra reprovada; serve para escolher a regra, nao para validar (a validacao e a
     rodada 2, com amostra nova).
Usa as funcoes do script CD05 v2 indicado em --script (mesma leitura e mesma segmentacao). A amostra da
rodada 2 e montada em memoria pelo script, mas nao e gravada nem mostrada.

Uso (raiz do projeto, .venv_gilberto ativo):
  python <este arquivo> --root . --script "<cd05 v2>" --saida "<pasta nova fora do projeto>"
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import time
from pathlib import Path

import pandas as pd

KS = (1, 2, 3)
CHAVE_V1 = "data/text_corpus/registry/cd05_v1/cd05_auditoria_chave.csv"
ROTULADA_V1 = "data/text_corpus/registry/cd05_v1_auditoria/cd05_auditoria_rotulada.csv"
CHARS = 160


def carregar(caminho: Path):
    spec = importlib.util.spec_from_file_location("cd05_v2_diag", caminho)
    m = importlib.util.module_from_spec(spec)
    sys.modules["cd05_v2_diag"] = m
    spec.loader.exec_module(m)
    return m


def posicoes(fr: pd.DataFrame) -> pd.DataFrame:
    """Distancia (em unidades) ate a borda da pagina; pagina 0 = paginacao inconsistente (fica de fora)."""
    f = fr.sort_values(["id", "ordem"], kind="stable").copy()
    g = f.groupby(["id", "pagina"], sort=False)
    pos = g.cumcount()
    n = g["ordem"].transform("size")
    f["dist_borda"] = pd.concat([pos, n - 1 - pos], axis=1).min(axis=1).astype("int64")
    f["pagina_valida"] = f["pagina"] > 0
    pags_chave = f.groupby(["id", "chave"])["pagina"].transform("nunique")
    f["n_paginas_chave"] = pags_chave.astype("int64")
    for k in KS:
        borda = f["pagina_valida"] & (f["dist_borda"] < k)
        pk = f[borda].groupby(["id", "chave"])["pagina"].nunique()
        ok = set(pk[pk >= 3].index)
        f[f"margem_k{k}"] = borda & pd.Series([(i, c) in ok for i, c in zip(f["id"], f["chave"])], index=f.index)
        f[f"narrativa_k{k}"] = ~(f["tabela_numero"] | f["titulo"] | f["fragmento"] | f[f"margem_k{k}"] | f["curta"])
    return f.sort_index()


def faixa_dist(d: pd.Series) -> pd.Series:
    return d.clip(upper=5).map(lambda x: "5+" if x >= 5 else str(x))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--script", type=Path, required=True, help="script CD05 v2 (revisao 2.0.0)")
    ap.add_argument("--saida", type=Path, required=True, help="pasta nova, fora do projeto")
    a = ap.parse_args()
    raiz, saida = a.root.resolve(), a.saida.resolve()
    if saida.exists():
        print("ERRO: a pasta de saida ja existe:", saida)
        return 2
    if raiz in saida.parents or saida == raiz:
        print("ERRO: a saida deve ficar fora do projeto:", saida)
        return 2
    m = carregar(a.script.resolve())
    print(f"diagnostico A1 | script {m.VERSAO} revisao {m.REVISAO_SCRIPT}")
    t0 = time.time()
    res = m.processar(raiz, m.CD03_PADRAO, m.CD04_PADRAO, m.CD04_V5_PADRAO)
    print(f"processar: {time.time() - t0:.0f} s\n")
    m.imprimir_resumo(res)
    fr, sel = posicoes(res["fr"]), res["sel"]
    pr = fr[fr["uso"] == "principal"]
    base = pr[~pr["tabela_numero"] & ~pr["titulo"] & ~pr["fragmento"]]
    a1 = base[base["margem_pagina"]]
    chars_base = int(base["n_chars"].sum())
    saida.mkdir(parents=True)

    # 1. posicao na pagina
    t1 = (a1.assign(faixa=faixa_dist(a1["dist_borda"]))
          .groupby("faixa").agg(unidades=("n_chars", "size"), chars=("n_chars", "sum")).reset_index())
    t1["frac_chars_a1"] = (t1["chars"] / max(int(a1["n_chars"].sum()), 1)).round(4)
    t1.to_csv(saida / "a1_posicao_na_pagina.csv", index=False, encoding="utf-8-sig")

    # 2. documentos que mais perdem
    ch_base_doc = base.groupby("id")["n_chars"].sum()
    t2 = (a1.groupby("id").agg(unidades_a1=("n_chars", "size"), chars_a1=("n_chars", "sum"),
                               chars_a1_meio=("n_chars", lambda s: int(s[a1.loc[s.index, "dist_borda"] >= 3].sum())))
          .join(ch_base_doc.rename("chars_base_v1")).reset_index())
    t2["frac_doc"] = (t2["chars_a1"] / t2["chars_base_v1"]).round(4)
    meta = sel.set_index("id")[["grupo", "categoria", "tipo", "especie", "fiis_doc", "data_referencia"]]
    npag = fr.groupby("id")["pagina"].nunique().rename("n_paginas")
    t2 = t2.join(meta, on="id").join(npag, on="id").sort_values("chars_a1", ascending=False)
    t2.to_csv(saida / "a1_documentos.csv", index=False, encoding="utf-8-sig")
    ex = (a1.sort_values("n_chars", ascending=False).drop_duplicates(["id", "chave"])
          .assign(texto=lambda d: d["texto"].str.slice(0, CHARS))
          [["id", "ordem", "pagina", "dist_borda", "n_paginas_chave", "n_chars", "texto"]].head(300))
    ex.to_csv(saida / "a1_exemplos_maiores.csv", index=False, encoding="utf-8-sig")

    # 3. variantes com posicao
    var = [{"regra": "A1 aprovada (sem posicao)", "unidades_retiradas": len(a1),
            "chars_retirados": int(a1["n_chars"].sum()),
            "narrativa_chars_g1g2": int(pr.loc[pr["narrativa"], "n_chars"].sum()),
            "docs_principais_sem_narrativa": int((pr.groupby("id")["narrativa"].sum() == 0).sum())}]
    for k in KS:
        rk = base[base[f"margem_k{k}"]]
        var.append({"regra": f"A1 com posicao, k={k}", "unidades_retiradas": len(rk),
                    "chars_retirados": int(rk["n_chars"].sum()),
                    "narrativa_chars_g1g2": int(pr.loc[pr[f"narrativa_k{k}"], "n_chars"].sum()),
                    "docs_principais_sem_narrativa": int((pr.groupby("id")[f"narrativa_k{k}"].sum() == 0).sum())})
    for v in var:
        v["frac_chars_base_v1"] = round(v["chars_retirados"] / chars_base, 4) if chars_base else None
    t3 = pd.DataFrame(var)
    t3.to_csv(saida / "a1_variantes.csv", index=False, encoding="utf-8-sig")

    # 4. rodada 1 da V8 reclassificada
    r1, info_r1 = None, {}
    pch, prt = raiz / CHAVE_V1, raiz / ROTULADA_V1
    if pch.is_file() and prt.is_file():
        ch = pd.DataFrame(m.ler_csv_rotulado(pch))
        rt = pd.DataFrame(m.ler_csv_rotulado(prt))[["ordem", "texto", "rotulo", "observacao"]]
        ch = ch[ch["amostra"] == "V8"][["ordem", "id", "ordem_unidade"]]
        r1 = ch.merge(rt, on="ordem", how="left")
        r1["id"], r1["ordem_unidade"] = r1["id"].astype("int64"), r1["ordem_unidade"].astype("int64")
        cols = ["id", "ordem", "texto", "pagina", "dist_borda", "n_paginas_chave", "n_palavras", "titulo",
                "fragmento", "curta", "margem_pagina", "narrativa"] + [f"margem_k{k}" for k in KS] + \
               [f"narrativa_k{k}" for k in KS]
        r1 = r1.merge(fr[cols].rename(columns={"ordem": "ordem_unidade", "texto": "texto_v2"}),
                      on=["id", "ordem_unidade"], how="left")
        r1["texto_confere"] = r1["texto"].str.strip() == r1["texto_v2"].str.strip()
        r1["rotulo"] = r1["rotulo"].str.strip().str.upper()
        r1 = r1.drop(columns=["texto_v2"]).sort_values("ordem", key=lambda s: s.astype(int))
        r1.to_csv(saida / "v8_rodada1_reclassificada.csv", index=False, encoding="utf-8-sig")
        info_r1 = {"n": len(r1), "texto_confere": int(r1["texto_confere"].sum()),
                   "rotulos": r1["rotulo"].value_counts().to_dict()}
        for nome, col in [("v2_aprovada", "narrativa")] + [(f"v2_k{k}", f"narrativa_k{k}") for k in KS]:
            fica = r1[r1[col] == True]  # noqa: E712
            n_fi = int((fica["rotulo"] == "FRASE_INTEIRA").sum())
            info_r1[nome] = {
                "continuam_narrativas": len(fica),
                "frase_inteira_entre_as_que_ficam": n_fi,
                "prop_frase_inteira_entre_as_que_ficam": round(n_fi / len(fica), 4) if len(fica) else None,
                "nao_e_frase_retiradas": int(((r1["rotulo"] == "NAO_E_FRASE") & (r1[col] == False)).sum()),  # noqa
                "frase_inteira_retiradas": int(((r1["rotulo"] == "FRASE_INTEIRA") & (r1[col] == False)).sum()),  # noqa
                "ordens_frase_inteira_retiradas": r1.loc[(r1["rotulo"] == "FRASE_INTEIRA") & (r1[col] == False),
                                                         "ordem"].tolist(),
                "ordens_nao_e_frase_que_ficam": r1.loc[(r1["rotulo"] == "NAO_E_FRASE") & (r1[col] == True),
                                                       "ordem"].tolist()}
    else:
        info_r1 = {"erro": f"arquivos da rodada 1 nao encontrados: {CHAVE_V1} / {ROTULADA_V1}"}

    resumo = {"script": {"versao": m.VERSAO, "revisao": m.REVISAO_SCRIPT, "sha256": m.sha256_arquivo(a.script.resolve())},
              "unidades_pagina_invalida": int((~fr["pagina_valida"]).sum()),
              "a1_posicao_na_pagina": t1.to_dict(orient="records"),
              "a1_documentos_top10": t2.head(10)[["id", "grupo", "categoria", "tipo", "n_paginas", "chars_a1",
                                                  "chars_a1_meio", "frac_doc"]].to_dict(orient="records"),
              "a1_n_documentos_afetados": int(len(t2)),
              "a1_frac_chars_top1_doc": round(float(t2["chars_a1"].iloc[0]) / max(int(a1["n_chars"].sum()), 1), 4)
              if len(t2) else None,
              "variantes": t3.to_dict(orient="records"), "v8_rodada1": info_r1,
              "aviso": "item v8_rodada1 usa a amostra reprovada da rodada 1: escolhe a regra, nao valida."}
    (saida / "diag_a1_resumo.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2, default=str),
                                               encoding="utf-8")
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 20)
    pd.set_option("display.max_colwidth", 70)
    print("\n=== DIAGNOSTICO A1 ===")
    print("unidades com paginacao inconsistente (fora da analise de posicao):", resumo["unidades_pagina_invalida"])
    print("\nA1 aprovada: unidades retiradas por distancia ate a borda da pagina")
    print(t1.to_string(index=False))
    print(f"\ndocumentos afetados: {len(t2)} | fracao dos chars da A1 no maior documento: "
          f"{resumo['a1_frac_chars_top1_doc']}")
    print(t2.head(10)[["id", "grupo", "categoria", "tipo", "n_paginas", "chars_a1", "chars_a1_meio",
                       "frac_doc"]].to_string(index=False))
    print("\nvariantes (G1/G2):")
    print(t3.to_string(index=False))
    print("\nrodada 1 da V8 (amostra reprovada; so para escolher a regra):")
    print(json.dumps(info_r1, ensure_ascii=False, indent=2))
    print("\nGRAVADO EM:", saida)
    return 0


if __name__ == "__main__":
    sys.exit(main())
