#!/usr/bin/env python3
"""Diagnostico das ligacoes de versoes do CD05 (somente leitura; grava FORA do projeto).

Motivo: na previa do CD05 (13/11/2026), 25 dos 254 pares ligados tem semelhanca < 0,5, todos ligados por
"chave unica" (uma so familia com a mesma chave). Este diagnostico mostra cada reapresentacao com o
documento ligado, os metadados do FNET (versao, modalidade, status atual) e o inicio dos dois textos, e
lista os documentos com status IC (inativo) que nao ficaram com sucessor.
Usa as funcoes do CD05 instalado (mesma leitura e mesma regra de ligacao). Nao altera nada no projeto.

Uso (raiz do projeto, .venv_gilberto ativo):
  python <este arquivo> --root . --saida "<pasta fora do projeto>"
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

CHARS = 600


def carregar_cd05(raiz: Path):
    caminho = raiz / "scripts/cd05_selecionar_segmentar_fnet.py"
    spec = importlib.util.spec_from_file_location("cd05_diag", caminho)
    m = importlib.util.module_from_spec(spec)
    sys.modules["cd05_diag"] = m
    spec.loader.exec_module(m)
    return m


def inicio(t: str) -> str:
    return " ".join(t.split())[:CHARS]


def faixa(s) -> str:
    if s is None:
        return "sem_texto"
    return "<0,1" if s < 0.1 else "0,1-0,5" if s < 0.5 else "0,5-0,9" if s < 0.9 else ">=0,9"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--saida", type=Path, required=True)
    a = ap.parse_args()
    raiz, saida = a.root.resolve(), a.saida.resolve()
    if saida.is_relative_to(raiz):
        print("ERRO: --saida precisa ficar fora do projeto")
        return 2
    saida.mkdir(parents=True, exist_ok=True)
    m = carregar_cd05(raiz)
    ent = m.ler_entradas(raiz, m.CD03_PADRAO, m.CD04_PADRAO, m.CD04_V5_PADRAO)
    docs = ent["docs"]
    fim = pd.Timestamp.max.tz_localize("UTC")
    for d in docs:
        if d["ts"] is None:
            d["ts"] = fim
    fam = m.ligar_versoes(docs)
    por_id = {d["id"]: d for d in docs}

    linhas = []
    for d in sorted(docs, key=lambda x: (x["ts"], x["id"])):
        f = fam[d["id"]]
        if f["ligacao"] == "APRESENTACAO":
            continue
        ant = por_id.get(f["substitui_id"]) if f["substitui_id"] is not None else None
        linhas.append({
            "id": d["id"], "ligacao": f["ligacao"], "similaridade": f["similaridade"],
            "faixa_similaridade": faixa(f["similaridade"]), "n_candidatos": f["n_candidatos"],
            "fiis": d["fiis"], "categoria": d["categoria"], "tipo": d["tipo"], "especie": d["especie"],
            "data_referencia": d["data_referencia"], "available_at": d["available_at"], "versao": d["versao"],
            "modalidade": d["modalidade"], "status": d["status"], "n_chars": len(d["texto"]),
            "com_ocr": d["com_ocr"], "motivo_fora_cd02": d["motivo_fora_cd02"],
            "ant_id": ant["id"] if ant else "", "ant_available_at": ant["available_at"] if ant else "",
            "ant_versao": ant["versao"] if ant else "", "ant_modalidade": ant["modalidade"] if ant else "",
            "ant_status": ant["status"] if ant else "", "ant_n_chars": len(ant["texto"]) if ant else "",
            "ant_com_ocr": ant["com_ocr"] if ant else "",
            "ant_motivo_fora_cd02": ant["motivo_fora_cd02"] if ant else "",
            "inicio": inicio(d["texto"]), "ant_inicio": inicio(ant["texto"]) if ant else "",
        })
    campos = list(linhas[0].keys()) if linhas else ["id"]
    with (saida / "reapresentacoes.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(linhas)

    # IC sem sucessor: inativos que nenhuma reapresentacao substituiu
    sucedidos = {l["ant_id"] for l in linhas if l["ant_id"] != ""}
    ic_sem = []
    for d in docs:
        if d["status"] != "IC" or d["id"] in sucedidos:
            continue
        cnpjs = d["cnpjs"]
        perto = [x for x in docs if x["cnpjs"] == cnpjs and x["categoria"] == d["categoria"]
                 and x["tipo"] == d["tipo"] and x["id"] != d["id"] and x["ts"] > d["ts"]
                 and (x["modalidade"] in ("RE", "RC") or m.versao_int(x["versao"]) > 1)
                 and (x["ts"] - d["ts"]).days <= 60]
        ic_sem.append({"id": d["id"], "fiis": d["fiis"], "categoria": d["categoria"], "tipo": d["tipo"],
                       "data_referencia": d["data_referencia"], "available_at": d["available_at"],
                       "versao": d["versao"], "modalidade": d["modalidade"],
                       "reapresentacoes_60d_mesmo_tipo": ";".join(f"{x['id']}({x['data_referencia']})" for x in perto),
                       "inicio": inicio(d["texto"])})
    with (saida / "ic_sem_sucessor.csv").open("w", encoding="utf-8-sig", newline="") as f:
        campos_ic = list(ic_sem[0].keys()) if ic_sem else ["id"]
        w = csv.DictWriter(f, fieldnames=campos_ic)
        w.writeheader()
        w.writerows(ic_sem)

    lig = [l for l in linhas if l["ant_id"] != ""]
    print("reapresentacoes:", len(linhas), "| ligadas:", len(lig))
    print("ligacao x faixa de similaridade:",
          dict(Counter((l["ligacao"], l["faixa_similaridade"]) for l in linhas)))
    print("status atual do documento substituido, por faixa:",
          dict(Counter((l["faixa_similaridade"], l["ant_status"]) for l in lig)))
    print("versao anterior -> versao, por faixa:",
          dict(Counter((l["faixa_similaridade"], f"{l['ant_versao']}->{l['versao']}") for l in lig)))
    print("OCR em algum dos dois, por faixa:",
          dict(Counter((l["faixa_similaridade"], bool(l["com_ocr"] or l["ant_com_ocr"])) for l in lig)))
    print("categoria das ligacoes com similaridade < 0,5:",
          dict(Counter((l["categoria"], l["tipo"]) for l in lig if l["faixa_similaridade"] in ("<0,1", "0,1-0,5"))))
    print("IC sem sucessor:", len(ic_sem), "| com reapresentacao do mesmo tipo em ate 60 dias:",
          sum(1 for x in ic_sem if x["reapresentacoes_60d_mesmo_tipo"]))
    print("\n--- pares com similaridade < 0,5 (inicio dos textos) ---")
    for l in lig:
        if l["faixa_similaridade"] in ("<0,1", "0,1-0,5"):
            print(f"\n[{l['ant_id']} -> {l['id']}] sim={l['similaridade']} {l['fiis']} | {l['categoria']} | "
                  f"{l['tipo']} | ref={l['data_referencia']} | v{l['ant_versao']}({l['ant_status']},"
                  f"{l['ant_modalidade']}) -> v{l['versao']}({l['status']},{l['modalidade']}) | "
                  f"{l['ant_available_at'][:10]} -> {l['available_at'][:10]} | chars {l['ant_n_chars']} -> "
                  f"{l['n_chars']} | ocr {l['ant_com_ocr']}/{l['com_ocr']}")
            print("   ANTERIOR:", l["ant_inicio"][:300])
            print("   NOVA    :", l["inicio"][:300])
    print("\nGRAVADO EM:", saida)
    return 0


if __name__ == "__main__":
    sys.exit(main())
