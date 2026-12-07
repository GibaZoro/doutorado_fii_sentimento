# -*- coding: utf-8 -*-
"""Utilidades comuns dos scripts 24-42 do Doutorado Gilberto."""
from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

import yaml


def raiz_de(script_file: str) -> Path:
    return Path(script_file).resolve().parent.parent


def carregar_yaml(path: Path) -> Dict[str, Any]:
    if not path.exists():
        raise SystemExit(f"config ausente: {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise SystemExit(f"config inválida: {path}")
    return data


def obter(cfg: Dict[str, Any], caminho: str, padrao: Any = None) -> Any:
    no: Any = cfg
    for parte in caminho.split("."):
        if not isinstance(no, dict) or parte not in no:
            return padrao
        no = no[parte]
    return no


def exigir(cfg: Dict[str, Any], caminho: str) -> Any:
    v = obter(cfg, caminho, None)
    if v is None:
        raise SystemExit(
            f"decisão científica pendente: `{caminho}` está null em config/doutorado.yaml. "
            "O script não escolhe esse valor automaticamente."
        )
    return v


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def hash_obj(obj: Any) -> str:
    s = json.dumps(obj, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def seed_deterministica(base: int, *partes: Any) -> int:
    s = "|".join([str(base)] + [str(x) for x in partes])
    return int(hashlib.sha256(s.encode("utf-8")).hexdigest()[:8], 16)


def agora_run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def git_commit(raiz: Path) -> Optional[str]:
    try:
        return subprocess.check_output(
            ["git", "-C", str(raiz), "rev-parse", "HEAD"], text=True,
            stderr=subprocess.DEVNULL, timeout=10
        ).strip()
    except Exception:
        return None


def ambiente() -> Dict[str, Any]:
    out = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "host": platform.node(),
        "git": None,
    }
    try:
        out["nvidia_smi"] = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,memory.total,driver_version,compute_cap",
             "--format=csv,noheader"], text=True, timeout=15
        ).strip()
    except Exception:
        out["nvidia_smi"] = None
    return out


def manifesto(
    raiz: Path,
    numero: str,
    nome: str,
    entradas: Iterable[Path],
    saidas: Iterable[Path],
    inicio: float,
    extras: Optional[Dict[str, Any]] = None,
) -> Path:
    run_id = agora_run_id()
    ents: List[Dict[str, Any]] = []
    for p in entradas:
        p = Path(p)
        ents.append({
            "arquivo": str(p.relative_to(raiz)) if p.is_absolute() and raiz in p.parents else str(p),
            "existe": p.exists(),
            "sha256": sha256(p) if p.exists() and p.is_file() else None,
            "bytes": p.stat().st_size if p.exists() and p.is_file() else None,
        })
    outs: List[Dict[str, Any]] = []
    for p in saidas:
        p = Path(p)
        outs.append({
            "arquivo": str(p.relative_to(raiz)) if p.is_absolute() and raiz in p.parents else str(p),
            "existe": p.exists(),
            "sha256": sha256(p) if p.exists() and p.is_file() else None,
            "bytes": p.stat().st_size if p.exists() and p.is_file() else None,
        })
    d = {
        "script": numero,
        "nome": nome,
        "run_id": run_id,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "duracao_s": round(time.time() - inicio, 3),
        "ambiente": ambiente(),
        "git_commit": git_commit(raiz),
        "entradas": ents,
        "saidas": outs,
        "extras": extras or {},
    }
    pasta = raiz / "logs" / "manifests_doutorado"
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / f"{numero}_{nome}__{run_id}.json"
    destino.write_text(json.dumps(d, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return destino


def exigir_arquivo(path: Path, descricao: str = "entrada") -> Path:
    if not path.exists():
        raise SystemExit(f"{descricao} ausente: {path}")
    return path


def gravar_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)
