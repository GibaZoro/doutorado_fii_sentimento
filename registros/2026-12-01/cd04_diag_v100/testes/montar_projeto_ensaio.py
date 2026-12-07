#!/usr/bin/env python3
"""Projeto falso para o ensaio do roteiro: usa o montar_projeto do proprio script. Uso: <script> <pasta do projeto>"""
import importlib.util, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location("diag", sys.argv[1])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
esperado = m.montar_projeto(Path(sys.argv[2]), "qzsegredo")
print(len(esperado), "documentos ERRO/VAZIO")
