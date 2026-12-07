#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Importa para o projeto os artefatos aprovados em 11/11/2026.

Sem --write: apenas mostra o plano (origem -> destino, tamanho, sha256).
Com --write: copia, confere o sha256 de cada copia e grava um manifesto.
Nunca sobrescreve: se QUALQUER destino ja existir, nada e copiado.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ORIGEM = Path(__file__).resolve().parent
AMB = "logs/ambiente/texto_fase_a_20261111"
REG = "data/text_corpus/registry/pf00_v2"
V1 = "logs/audits/pf00_v1_20261111_substituida"
MAPA = [
    ("requirements_texto_fase_a.txt", "env/requirements_texto_fase_a.txt"),
    ("requirements_texto_fase_a.lock.txt", "env/requirements_texto_fase_a.lock.txt"),
    ("ambiente_antes_freeze.txt", f"{AMB}/ambiente_antes_freeze.txt"),
    ("ambiente_antes_constraints.txt", f"{AMB}/ambiente_antes_constraints.txt"),
    ("dryrun_fase_a.json", f"{AMB}/dryrun_fase_a.json"),
    ("dryrun_fase_a.log", f"{AMB}/dryrun_fase_a.log"),
    ("instalacao_fase_a.log", f"{AMB}/instalacao_fase_a.log"),
    ("ambiente_depois_freeze.txt", f"{AMB}/ambiente_depois_freeze.txt"),
    ("piloto_fnet_selecao_amostra_v2.py", "scripts/pf00_selecionar_amostra_piloto_fnet.py"),
    ("pf00v2_saida.txt", f"{REG}/pf00v2_saida.txt"),
    ("pf00v2_caracterizacao_fiis.csv", f"{REG}/pf00v2_caracterizacao_fiis.csv"),
    ("piloto_fnet_amostra_v2_proposta.csv", f"{REG}/pf00v2_amostra_piloto_aprovada.csv"),
    ("piloto_fnet_selecao_amostra.py", f"{V1}/piloto_fnet_selecao_amostra_v1.py"),
    ("pf00_saida.txt", f"{V1}/pf00_v1_saida.txt"),
    ("DIARIO_TECNICO_DOUTORADO_GILBERTO_2026-11-11.md",
     "documentacao/DIARIO_TECNICO_DOUTORADO_GILBERTO_2026-11-11.md"),
]
MANIFESTO = "logs/audits/importacao_propostas_20261111/manifesto_importacao.json"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, required=True, help="raiz do projeto Doutorado_Gilberto")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    raiz = a.root.resolve()
    if not (raiz / "scripts").is_dir() or not (raiz / "config").is_dir():
        print(f"Raiz nao parece o projeto: {raiz}")
        return 2
    plano, problemas = [], []
    for o, d in MAPA + [(None, MANIFESTO)]:
        destino = (raiz / d).resolve()
        if not destino.is_relative_to(raiz):
            problemas.append(f"destino fora do projeto: {d}")
        if destino.exists():
            problemas.append(f"destino ja existe (nao sobrescrevo): {d}")
        if o is not None:
            origem = ORIGEM / o
            if not origem.is_file():
                problemas.append(f"origem ausente: {o}")
            else:
                plano.append((origem, destino, d, origem.stat().st_size, sha256(origem)))
    for origem, _, d, tam, h in plano:
        print(f"{origem.name:52s} -> {d}  ({tam} B, sha256 {h[:12]}...)")
    if problemas:
        print("\nBLOQUEADO:")
        for p in problemas:
            print(" -", p)
        return 1
    if not a.write:
        print("\nPLANO OK. Nada foi copiado. Rode novamente com --write para importar.")
        return 0
    registros = []
    for origem, destino, d, tam, h in plano:
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origem, destino)
        if sha256(destino) != h:
            print(f"ERRO: hash divergente apos copia: {d}")
            return 3
        registros.append({"origem": origem.name, "destino": d, "bytes": tam, "sha256": h})
    man = raiz / MANIFESTO
    man.parent.mkdir(parents=True, exist_ok=True)
    man.write_text(json.dumps({
        "script": Path(__file__).name,
        "script_sha256": sha256(Path(__file__).resolve()),
        "run_utc": datetime.now(timezone.utc).isoformat(),
        "origem": str(ORIGEM),
        "arquivos": registros,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nIMPORTADOS {len(registros)} arquivos. Manifesto: {MANIFESTO}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
