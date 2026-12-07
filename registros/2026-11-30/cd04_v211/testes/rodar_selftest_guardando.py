"""Roda o --self-test de um CD04 (como __main__, para os processos filhos acharem as funcoes) guardando as pastas
temporarias, para comparar as publicacoes de duas revisoes.
Uso: python rodar_selftest_guardando.py <cd04.py> <raiz do projeto> <arquivo com a lista de pastas>"""
import runpy, sys, tempfile
from pathlib import Path
if __name__ == "__main__":
    script, raiz, lista = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    criadas = []

    class Guardada:
        def __init__(self, *a, **k):
            self.name = tempfile.mkdtemp(prefix="st_guardada_")
            criadas.append(self.name)
        def __enter__(self):
            return self.name
        def __exit__(self, *e):
            return False
        def cleanup(self):
            pass
    tempfile.TemporaryDirectory = Guardada
    import warnings; warnings.filterwarnings("ignore")
    sys.argv = [script, "--root", raiz, "--self-test"]
    try:
        runpy.run_path(script, run_name="__main__")
    except SystemExit as e:
        if e.code not in (0, None):
            raise
    finally:
        lista.write_text("\n".join(criadas) + "\n")
