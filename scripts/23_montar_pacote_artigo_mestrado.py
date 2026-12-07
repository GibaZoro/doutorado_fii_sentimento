#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""23_montar_pacote_artigo_mestrado.py — pacote imutável do marco R0-D.

RECONSTRUÇÃO PARA PORTABILIDADE baseada no contrato de ``src/glaciano/manifesto.py``.
Não recalcula números. Copia somente artefatos de apresentação/reprodutibilidade e código;
dados brutos, matrizes e modelos ficam fora do pacote do artigo.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, List

RAIZ = Path(__file__).resolve().parent.parent
PACKAGE = RAIZ / "outputs" / "package" / "23_pacote_artigo_mestrado"
LOGS = RAIZ / "logs" / "manifests"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def rel(p: Path) -> str:
    return p.relative_to(RAIZ).as_posix()


def entradas() -> List[Path]:
    pats = [
        "outputs/results/mestrado/*/rm0*_*.csv",
        "outputs/figdata/18_fig*.csv",
        "outputs/tabdata/19_tab*.csv",
        "outputs/figures/20_fig*.pdf",
        "outputs/tables/21_tab*.tex",
        "outputs/reports/22_reprodutibilidade.json",
        "outputs/reports/22_arvore_proveniencia.csv",
        "config/config.yaml",
        "logs/manifests/*.json",
        "scripts/*.py",
        "src/glaciano/*.py",
    ]
    xs: List[Path] = []
    for pat in pats:
        xs.extend(sorted(RAIZ.glob(pat)))
    return sorted(set(p for p in xs if p.is_file() and (p.parent.name != "scripts" or (p.name[:2].isdigit() and int(p.name[:2]) <= 23) or p.name.startswith(("S", "rm")))), key=rel)


def main() -> int:
    ap = argparse.ArgumentParser(description="23 — monta pacote do artigo do mestrado.")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    t0 = time.time(); run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    obrig = [RAIZ / "outputs/reports/22_reprodutibilidade.json",
             RAIZ / "outputs/reports/22_arvore_proveniencia.csv"]
    faltam = [str(p) for p in obrig if not p.exists()]
    if faltam:
        raise SystemExit("23: execute o 22 antes. Ausentes: " + ", ".join(faltam))
    if PACKAGE.exists():
        if not args.force:
            raise SystemExit(f"23: {PACKAGE} já existe; use --force para reconstruir")
        shutil.rmtree(PACKAGE)
    PACKAGE.mkdir(parents=True, exist_ok=True)

    inventario = []
    for src in entradas():
        r = src.relative_to(RAIZ)
        dst = PACKAGE / r
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        inventario.append({"arquivo": r.as_posix(), "sha256": sha256(dst), "bytes": dst.stat().st_size})

    inv = PACKAGE / "PACOTE_MANIFEST.json"
    inv.write_text(json.dumps({
        "schema": "doutorado_gilberto.pacote_mestrado.v1",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "reconstrucao_portavel": True,
        "n_arquivos": len(inventario), "arquivos": inventario,
        "excluidos_por_desenho": ["data/raw", "data/interim", "data/processed", "models"],
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    LOGS.mkdir(parents=True, exist_ok=True)
    lp = LOGS / f"23_montar_pacote_artigo_mestrado__{run_id}.json"
    lp.write_text(json.dumps({
        "script": "23", "run_id": run_id, "duracao_s": round(time.time()-t0, 3),
        "n_arquivos": len(inventario), "package_manifest_sha256": sha256(inv),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"23 · pacote montado: {PACKAGE} · {len(inventario)} arquivos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
