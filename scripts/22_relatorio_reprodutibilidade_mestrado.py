#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""22_relatorio_reprodutibilidade_mestrado.py — relatório de reprodutibilidade do núcleo 00–21.

RECONSTRUÇÃO PARA PORTABILIDADE.
O arquivo original 22 não estava entre os materiais recebidos. Esta implementação segue o
contrato declarado em ``src/glaciano/manifesto.py``: não recalcula resultado científico;
apenas inventaria artefatos, versões, hashes, manifests e proveniência.

Por padrão, a ausência de um commit Git é bloqueante, como exigia o contrato original.
Para uma reprodução metodológica local ainda não versionada, ``--allow-no-git`` registra
explicitamente a ausência em vez de fingir um commit.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.metadata
import json
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Optional

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from glaciano import manifesto as man  # noqa: E402

REPORTS = RAIZ / "outputs" / "reports"
LOGS = RAIZ / "logs" / "manifests"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def rel(p: Path) -> str:
    try:
        return p.relative_to(RAIZ).as_posix()
    except ValueError:
        return str(p)


def git_commit() -> Optional[str]:
    try:
        return subprocess.check_output(
            ["git", "-C", str(RAIZ), "rev-parse", "HEAD"],
            text=True, stderr=subprocess.DEVNULL, timeout=10,
        ).strip()
    except Exception:
        return None


def nvidia() -> Optional[str]:
    try:
        return subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,driver_version,memory.total,compute_cap",
             "--format=csv,noheader"], text=True, stderr=subprocess.DEVNULL, timeout=10
        ).strip()
    except Exception:
        return None


def versoes() -> Dict[str, Optional[str]]:
    nomes = [
        "numpy", "pandas", "pyarrow", "scipy", "scikit-learn", "statsmodels",
        "optuna", "xgboost", "lightgbm", "catboost", "matplotlib", "PyYAML",
    ]
    out: Dict[str, Optional[str]] = {}
    for nome in nomes:
        try:
            out[nome] = importlib.metadata.version(nome)
        except importlib.metadata.PackageNotFoundError:
            out[nome] = None
    return out


def arquivos_contrato() -> List[Path]:
    pats = [
        "logs/manifests/*.json",
        "outputs/results/mestrado/*/rm0*_*.csv",
        "outputs/reports/02c_*.csv",
        "outputs/reports/06_ipca_disponibilidade.csv",
        "data/processed/10_mascara_imputacao__h*__j*.parquet",
        "data/processed/10_parametros_ajuste.json",
        "outputs/reports/12_inputs_remotos_manifest.json",
        "outputs/reports/12_preflight_vast.json",
        "outputs/reports/12_incidentes.json",
        "outputs/reports/13_incidentes.json",
        "outputs/reports/14_incidentes.json",
        "outputs/reports/15_incidentes.json",
        "outputs/reports/16_incidentes.json",
        "outputs/reports/15_linhagem_features_completa.csv",
        "outputs/reports/15_shap_valores_manifest.csv",
        "config/config.yaml",
    ]
    achados: List[Path] = []
    for pat in pats:
        achados.extend(sorted(RAIZ.glob(pat)))
    # Código e configuração são parte da proveniência mesmo quando algum artefato científico
    # ainda não existe no computador local.
    achados.extend(sorted((RAIZ / "scripts").glob("*.py")))
    achados.extend(sorted((RAIZ / "src" / "glaciano").glob("*.py")))
    achados.extend(sorted((RAIZ / "config").glob("*.yaml")))
    return sorted(set(p for p in achados if p.is_file()), key=lambda p: rel(p))


def arvore_proveniencia(paths: Iterable[Path]) -> List[dict]:
    linhas = []
    for p in paths:
        st = p.stat()
        r = rel(p)
        # produtor pelo prefixo do basename quando possível; é apenas metadado, não decisão.
        stem = p.name.split("_")[0]
        produtor = stem if stem.replace("c", "").isdigit() or stem.startswith("rm") else ""
        linhas.append({
            "arquivo": r,
            "produtor_inferido_do_nome": produtor,
            "sha256": sha256(p),
            "bytes": st.st_size,
            "mtime_utc": datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat(),
            "extensao": p.suffix.lower(),
        })
    return linhas


def main() -> int:
    ap = argparse.ArgumentParser(description="22 — relatório de reprodutibilidade do mestrado.")
    ap.add_argument("--allow-no-git", action="store_true",
                    help="registra git_commit=null em vez de falhar; útil na portabilidade local")
    args = ap.parse_args()
    t0 = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    commit = git_commit()
    if commit is None and not args.allow_no_git:
        raise SystemExit(
            "22: o contrato original exige commit Git. Inicialize/versione o projeto ou "
            "execute com --allow-no-git para uma reprodução metodológica local explicitamente não versionada."
        )

    REPORTS.mkdir(parents=True, exist_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    paths = arquivos_contrato()
    arv = arvore_proveniencia(paths)

    out_csv = REPORTS / "22_arvore_proveniencia.csv"
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        cols = ["arquivo", "produtor_inferido_do_nome", "sha256", "bytes", "mtime_utc", "extensao"]
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader(); w.writerows(arv)

    registro = man.por_numero()
    status_manifesto = {
        k: {"nome": v.titulo, "status_declarado": v.status, "ambiente": v.ambiente}
        for k, v in registro.items()
    }
    repro = {
        "schema": "doutorado_gilberto.reproducibilidade_mestrado.v1",
        "reconstruido_por_portabilidade": True,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "git_commit": commit,
        "git_ausente_permitido": commit is None and args.allow_no_git,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "gpu": nvidia(),
        "pacotes": versoes(),
        "n_arquivos_inventariados": len(arv),
        "sha256_arvore_proveniencia": sha256(out_csv),
        "manifesto_scripts": status_manifesto,
        "nota": (
            "Este relatório documenta a reprodução metodológica local. A identidade numérica "
            "com a execução original não é presumida; diferenças de dados, hardware e versões "
            "devem permanecer registradas nos manifests."
        ),
    }
    out_json = REPORTS / "22_reprodutibilidade.json"
    out_json.write_text(json.dumps(repro, ensure_ascii=False, indent=2), encoding="utf-8")

    log = {
        "script": "22", "nome": "relatorio_reprodutibilidade_mestrado",
        "run_id": run_id, "duracao_s": round(time.time() - t0, 3),
        "entradas_inventariadas": len(arv),
        "saidas": [rel(out_json), rel(out_csv)],
        "sha256": {rel(out_json): sha256(out_json), rel(out_csv): sha256(out_csv)},
        "git_commit": commit,
    }
    lp = LOGS / f"22_relatorio_reprodutibilidade_mestrado__{run_id}.json"
    lp.write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"22 · {len(arv)} arquivos inventariados · {out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
