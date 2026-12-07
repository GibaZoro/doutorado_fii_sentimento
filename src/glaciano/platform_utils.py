# -*- coding: utf-8 -*-
"""Utilidades portáteis de infraestrutura para Linux/macOS/Windows.

Não contém regra científica. Existe somente para que telemetria e descoberta de
executáveis não condicionem o pipeline ao sistema operacional original.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from typing import Optional


def ram_peak_gb() -> float:
    """Melhor estimativa disponível do pico de RSS, em GB."""
    try:
        import resource  # Unix
        r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        # Linux reporta KiB; macOS reporta bytes.
        if os.name == "posix" and r < 10**10:
            return float(r) / (1024.0 * 1024.0)
        return float(r) / (1024.0 ** 3)
    except Exception:
        pass
    try:
        import psutil
        mi = psutil.Process().memory_info()
        peak = getattr(mi, "peak_wset", None) or getattr(mi, "rss", 0)
        return float(peak) / (1024.0 ** 3)
    except Exception:
        return float("nan")


def executable(name: str) -> Optional[str]:
    return shutil.which(name)


def nvidia_smi_query(fields: str) -> Optional[str]:
    exe = shutil.which("nvidia-smi")
    if not exe:
        return None
    try:
        out = subprocess.check_output(
            [exe, "--query-gpu=" + fields, "--format=csv,noheader"],
            text=True, stderr=subprocess.STDOUT, timeout=20)
        return out.strip()
    except Exception:
        return None


def pid_exists(pid: int) -> bool:
    """Verifica se um PID está ativo sem assumir semântica Unix."""
    if not isinstance(pid, int) or pid <= 0:
        return False
    try:
        import psutil
        return bool(psutil.pid_exists(pid))
    except Exception:
        if os.name == "posix":
            try:
                os.kill(pid, 0)
                return True
            except (OSError, ValueError):
                return False
        # Sem psutil, não há teste portátil confiável no Windows.
        return False
