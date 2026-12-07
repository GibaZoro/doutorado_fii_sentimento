#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""25_vincular_entidades_textuais.py — vínculo determinístico texto ↔ FII.

Usa somente ticker exato e aliases declarados. NÃO faz fuzzy matching e NÃO força textos
ambíguos a um único fundo. Um documento pode estar associado a vários FIIs.
"""
from __future__ import annotations

import argparse
import re
import sys
import time
from pathlib import Path
from typing import Dict, List

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import pandas as pd  # noqa: E402
from gilberto import common as C  # noqa: E402
from gilberto import texto as T  # noqa: E402

PROC = RAIZ / "data" / "text_corpus" / "processed"
REPORTS = RAIZ / "outputs" / "reports"


def universo_fiis() -> set[str]:
    p = RAIZ / "data/processed/06_painel_macro.parquet"
    if not p.exists():
        raise SystemExit("25: 06_painel_macro.parquet ausente; reproduza o núcleo 00–23 primeiro")
    return set(pd.read_parquet(p, columns=["FII"])["FII"].dropna().astype(str).str.upper().unique())


def aliases(path: Path) -> pd.DataFrame:
    a = pd.read_csv(path)
    req = {"FII", "alias", "tipo_alias", "fonte"}
    if not req.issubset(a.columns):
        raise SystemExit(f"25: aliases_fii.csv precisa das colunas {sorted(req)}")
    a = a.dropna(subset=["FII", "alias"]).copy()
    a["FII"] = a.FII.astype(str).str.upper()
    a["alias_norm"] = a.alias.map(T.normalizar_busca)
    if (a.alias_norm.str.len() < 3).any():
        raise SystemExit("25: alias com menos de 3 caracteres é inseguro; remova ou torne-o específico")
    return a


def alias_presente(text: str, alias: str) -> bool:
    # Fronteira alfanumérica evita que um alias curto seja substring de outra palavra.
    return re.search(r"(?<![A-Z0-9])" + re.escape(alias) + r"(?![A-Z0-9])", text) is not None


def main() -> int:
    ap = argparse.ArgumentParser(description="25 — entity linking determinístico.")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(); t0 = time.time()
    cfg = C.carregar_yaml(RAIZ / "config/doutorado.yaml")
    src = C.exigir_arquivo(PROC / "24_corpus_textual_canonico.parquet", "corpus do 24")
    apath = RAIZ / C.exigir(cfg, "texto.aliases_fii")
    a = aliases(apath); univ = universo_fiis()
    invalid = sorted(set(a.FII) - univ)
    if invalid:
        raise SystemExit(f"25: aliases apontam para FIIs fora do universo do 06: {invalid[:20]}")

    d = pd.read_parquet(src)
    linhas: List[dict] = []
    resumo: List[dict] = []
    for r in d.itertuples(index=False):
        txt = T.normalizar_busca(f"{getattr(r,'title','')} {getattr(r,'text_clean','')}")
        hits: Dict[str, set] = {}
        for tick in T.extrair_tickers(txt):
            if tick in univ:
                hits.setdefault(tick, set()).add("ticker_exato")
        for ar in a.itertuples(index=False):
            if alias_presente(txt, ar.alias_norm):
                hits.setdefault(ar.FII, set()).add(f"alias:{ar.tipo_alias}")
        for fii, metodos in sorted(hits.items()):
            linhas.append({"document_id": r.document_id, "FII": fii,
                           "link_methods": "|".join(sorted(metodos)),
                           "n_link_methods": len(metodos)})
        resumo.append({"document_id": r.document_id, "n_fiis": len(hits),
                       "status_link": "SEM_ENTIDADE" if not hits else
                                      ("MULTI_ENTIDADE" if len(hits) > 1 else "UNIVOCO")})

    links = pd.DataFrame(linhas, columns=["document_id", "FII", "link_methods", "n_link_methods"])
    res = pd.DataFrame(resumo)
    if len(links) and links.duplicated(["document_id", "FII"]).any():
        raise SystemExit("25: vínculo document_id×FII duplicado")
    PROC.mkdir(parents=True, exist_ok=True); REPORTS.mkdir(parents=True, exist_ok=True)
    links.to_parquet(PROC / "25_documento_fii.parquet", index=False)
    res.to_csv(REPORTS / "25_status_entity_linking.csv", index=False)
    cov = res.status_link.value_counts(dropna=False).rename_axis("status").reset_index(name="n_documentos")
    cov.to_csv(REPORTS / "25_cobertura_entity_linking.csv", index=False)
    C.manifesto(RAIZ, "25", "vincular_entidades_textuais", [src, apath, RAIZ/"data/processed/06_painel_macro.parquet"],
                [PROC/"25_documento_fii.parquet", REPORTS/"25_status_entity_linking.csv",
                 REPORTS/"25_cobertura_entity_linking.csv"], t0,
                {"fuzzy_matching": False, "n_links": len(links), "n_documentos": len(res)})
    print(f"25 · {len(links)} vínculos documento×FII · {int((res.status_link=='SEM_ENTIDADE').sum())} sem entidade")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
