#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RM07: entrada unica para o publicador controlado."""
from pathlib import Path
import runpy
import sys

RAIZ = Path(__file__).resolve().parent.parent
PUBLICADOR = (
    RAIZ / "scripts/rm07_publicador_com_lock_t9.py"
)

if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit("RM07: argumentos extras nao permitidos")
    if not PUBLICADOR.is_file() or PUBLICADOR.is_symlink():
        raise SystemExit("RM07: publicador ausente ou invalido")

    sys.argv = [
        str(PUBLICADOR),
        "--dest-root", str(RAIZ),
        "--inject", "none"
    ]

    runpy.run_path(
        str(PUBLICADOR),
        run_name="__main__"
    )
