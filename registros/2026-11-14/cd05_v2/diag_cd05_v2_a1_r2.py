#!/usr/bin/env python3
"""Diagnostico da regra A1 (margem_pagina) do CD05 v2 (somente leitura; grava FORA do projeto).

Motivo: na previa da v2 na amostra piloto (14/11/2026), a A1 aprovada (chave da unidade em 3 ou mais paginas
do mesmo documento) retirou 11% dos caracteres narrativos de G1/G2, quase tudo de um documento de 526
paginas e, na maior parte, do meio da pagina, e nao da margem. O metodo citado para a A1 [lin2003headerfooter]
procura cabecalho e rodape entre as primeiras e as ultimas linhas de cada pagina. Este diagnostico mede, no
corpus inteiro e sem mudar nada:
  1. onde ficam na pagina as unidades retiradas pela A1 (distancia, em unidades, ate a borda da pagina);
  2. os documentos que mais perdem texto pela A1;
  3. variantes da A1 com posicao e com cobertura (revisao 2 do diagnostico). Posicao k: a chave so conta
     quando aparece entre as k primeiras ou k ultimas unidades da pagina, e so a ocorrencia na borda sai da
     narrativa. Cobertura: a chave aparece em mais de 40% das paginas do documento (documentos com 6 ou mais
     paginas) ou em mais de 70% (menos de 6), e em pelo menos 3 paginas. A variante "Lin/dedoc" (k = 4 com
     cobertura) segue a implementacao publica do metodo de Lin (2003) na biblioteca dedoc: 4 primeiras e
     4 ultimas linhas da pagina e padroes presentes em mais de 40%/70% das paginas comparadas;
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

KS = (1, 2, 3, 4)
K_LIN = 4                       # dedoc: 4 primeiras e 4 ultimas linhas de cada pagina
COB_6MAIS, COB_MENOS6 = 0.4, 0.7  # dedoc: frequencia do padrao (passo 2 com 6+ paginas; passo 1 com menos)
CHAVE_V1 = "data/text_corpus/registry/cd05_v1/cd05_auditoria_chave.csv"
PUBLICADA_V1 = "data/text_corpus/registry/cd05_v1/cd05_auditoria.csv"
ROTULADA_V1 = "data/text_corpus/registry/cd05_v1_auditoria/cd05_auditoria_rotulada.csv"
CHARS = 160


def carregar(caminho: Path):
    spec = importlib.util.spec_from_file_location("cd05_v2_diag", caminho)
    m = importlib.util.module_from_spec(spec)
    sys.modules["cd05_v2_diag"] = m
    spec.loader.exec_module(m)
    return m


def posicoes(fr: pd.DataFrame) -> pd.DataFrame:
    """Distancia (em unidades) ate a borda da pagina e marcas das variantes da A1.

    Pagina 0 = paginacao inconsistente: fica fora das variantes com posicao ou cobertura."""
    f = fr.sort_values(["id", "ordem"], kind="stable").copy()
    g = f.groupby(["id", "pagina"], sort=False)
    pos = g.cumcount()
    n = g["ordem"].transform("size")
    f["dist_borda"] = pd.concat([pos, n - 1 - pos], axis=1).min(axis=1).astype("int64")
    f["pagina_valida"] = f["pagina"] > 0
    f["n_paginas_chave"] = f.groupby(["id", "chave"])["pagina"].transform("nunique").astype("int64")
    f["n_paginas_doc"] = f.groupby("id")["pagina"].transform("nunique").astype("int64")
    lim = pd.Series(COB_MENOS6, index=f.index).mask(f["n_paginas_doc"] >= 6, COB_6MAIS)
    for k in KS:
        borda = f["pagina_valida"] & (f["dist_borda"] < k)
        pk = f[borda].groupby(["id", "chave"])["pagina"].nunique().rename(f"pag_borda_k{k}")
        f = f.join(pk, on=["id", "chave"])
        f[f"pag_borda_k{k}"] = f[f"pag_borda_k{k}"].fillna(0).astype("int64")
        cob = (f[f"pag_borda_k{k}"] >= 3) & (f[f"pag_borda_k{k}"] / f["n_paginas_doc"] > lim)
        f[f"m_pos_k{k}"] = borda & (f[f"pag_borda_k{k}"] >= 3)
        f[f"m_pos_k{k}_cob"] = borda & cob
    f["m_cob"] = f["pagina_valida"] & (f["n_paginas_chave"] >= 3) & (f["n_paginas_chave"] / f["n_paginas_doc"] > lim)
    f["m_aprovada"] = f["margem_pagina"]
    return f.sort_index()


VARIANTES = [("A1 aprovada (>= 3 paginas, sem posicao)", "m_aprovada")] + \
    [(f"posicao k={k}, sem cobertura", f"m_pos_k{k}") for k in KS] + \
    [("cobertura, sem posicao", "m_cob")] + \
    [(f"posicao k={k} + cobertura" + (" (Lin/dedoc)" if k == K_LIN else ""), f"m_pos_k{k}_cob") for k in KS]
CANDIDATA = f"m_pos_k{K_LIN}_cob"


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

    # 3. variantes
    nao_marg = ~(pr["tabela_numero"] | pr["titulo"] | pr["fragmento"] | pr["curta"])
    var = []
    for nome, col in VARIANTES:
        rk = base[base[col]]
        narr = nao_marg & ~pr[col]
        var.append({"regra": nome, "coluna": col, "unidades_retiradas": len(rk),
                    "chars_retirados": int(rk["n_chars"].sum()), "docs_afetados": int(rk["id"].nunique()),
                    "narrativa_unidades_g1g2": int(narr.sum()),
                    "narrativa_chars_g1g2": int(pr.loc[narr, "n_chars"].sum()),
                    "docs_principais_sem_narrativa": int((narr.groupby(pr["id"]).sum() == 0).sum())})
    for v in var:
        v["frac_chars_base_v1"] = round(v["chars_retirados"] / chars_base, 4) if chars_base else None
    t3 = pd.DataFrame(var)
    t3.to_csv(saida / "a1_variantes.csv", index=False, encoding="utf-8-sig")
    sem_base_v1 = int(((~pr["tabela_numero"] & ~pr["titulo"] & ~pr["fragmento"]).groupby(pr["id"]).sum() == 0).sum())

    # 3b. tabela por chave retirada (aprovada ou candidata), para inspecao
    cand = base[base["m_aprovada"] | base[CANDIDATA]]
    t3b = (cand.groupby(["id", "chave"])
           .agg(ocorrencias=("n_chars", "size"), n_chars=("n_chars", "first"), texto=("texto", "first"),
                n_paginas_chave=("n_paginas_chave", "first"), n_paginas_doc=("n_paginas_doc", "first"),
                pag_borda_k4=("pag_borda_k4", "first"), dist_mediana=("dist_borda", "median"),
                retirada_aprovada=("m_aprovada", "any"), retirada_candidata=(CANDIDATA, "any"))
           .reset_index())
    t3b["cobertura"] = (t3b["n_paginas_chave"] / t3b["n_paginas_doc"]).round(3)
    t3b["texto"] = t3b["texto"].str.slice(0, 200)
    t3b = t3b.join(meta[["grupo", "tipo", "fiis_doc"]], on="id")
    t3b.to_csv(saida / "a1_chaves_retiradas.csv", index=False, encoding="utf-8-sig")

    # 4. rodada 1 da V8 reclassificada
    r1, info_r1 = None, {}
    pch, prt = raiz / CHAVE_V1, raiz / ROTULADA_V1
    if pch.is_file() and prt.is_file():
        ch = pd.DataFrame(m.ler_csv_rotulado(pch))
        rt = pd.DataFrame(m.ler_csv_rotulado(prt))
        rt = rt[[c for c in ("ordem", "rotulo", "observacao") if c in rt.columns]]
        ppb = raiz / PUBLICADA_V1      # a planilha baixada da pagina nao traz o texto: vem da publicada
        rt = rt.merge(pd.DataFrame(m.ler_csv_rotulado(ppb))[["ordem", "texto"]], on="ordem", how="left")
        ch = ch[ch["amostra"] == "V8"][["ordem", "id", "ordem_unidade"]]
        r1 = ch.merge(rt, on="ordem", how="left")
        r1["id"], r1["ordem_unidade"] = r1["id"].astype("int64"), r1["ordem_unidade"].astype("int64")
        cols = ["id", "ordem", "texto", "pagina", "dist_borda", "n_paginas_chave", "n_paginas_doc", "n_palavras",
                "tabela_numero", "titulo", "fragmento", "curta", "narrativa"] + [c for _, c in VARIANTES]
        r1 = r1.merge(fr[cols].rename(columns={"ordem": "ordem_unidade", "texto": "texto_v2"}),
                      on=["id", "ordem_unidade"], how="left")
        r1["texto_confere"] = r1["texto"].str.strip() == r1["texto_v2"].str.strip()
        r1["rotulo"] = r1["rotulo"].str.strip().str.upper()
        r1 = r1.drop(columns=["texto_v2"]).sort_values("ordem", key=lambda s: s.astype(int))
        r1.to_csv(saida / "v8_rodada1_reclassificada.csv", index=False, encoding="utf-8-sig")
        info_r1 = {"n": len(r1), "texto_confere": int(r1["texto_confere"].sum()),
                   "rotulos": r1["rotulo"].value_counts().to_dict()}
        base_r1 = ~(r1["tabela_numero"] | r1["titulo"] | r1["fragmento"] | r1["curta"])
        for nome, col in VARIANTES:
            fica_m = base_r1 & ~r1[col]
            fica = r1[fica_m]
            n_fi = int((fica["rotulo"] == "FRASE_INTEIRA").sum())
            info_r1[col] = {
                "regra": nome, "continuam_narrativas": len(fica), "frase_inteira_entre_as_que_ficam": n_fi,
                "prop_frase_inteira_entre_as_que_ficam": round(n_fi / len(fica), 4) if len(fica) else None,
                "nao_e_frase_retiradas": int(((r1["rotulo"] == "NAO_E_FRASE") & ~fica_m).sum()),
                "frase_inteira_retiradas": int(((r1["rotulo"] == "FRASE_INTEIRA") & ~fica_m).sum()),
                "ordens_frase_inteira_retiradas": r1.loc[(r1["rotulo"] == "FRASE_INTEIRA") & ~fica_m, "ordem"].tolist(),
                "ordens_nao_e_frase_que_ficam": r1.loc[(r1["rotulo"] == "NAO_E_FRASE") & fica_m, "ordem"].tolist()}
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
              "variantes": t3.to_dict(orient="records"), "candidata": CANDIDATA,
              "parametros": {"k_lin": K_LIN, "cobertura_6mais": COB_6MAIS, "cobertura_menos6": COB_MENOS6,
                             "fonte": "dedoc, HeaderFooterDetector (implementacao de lin2003headerfooter)"},
              "docs_principais_sem_narrativa_base_v1": sem_base_v1, "v8_rodada1": info_r1,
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
    print(t3.drop(columns=["coluna"]).to_string(index=False))
    print("documentos principais sem narrativa ja na base v1 (sem A1 e A2):", sem_base_v1)
    print("\nrodada 1 da V8 (amostra reprovada; so para escolher a regra):")
    print(json.dumps(info_r1, ensure_ascii=False, indent=2))
    print("\nGRAVADO EM:", saida)
    return 0


if __name__ == "__main__":
    sys.exit(main())
