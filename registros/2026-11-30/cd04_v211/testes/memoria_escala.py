"""Pico de memoria do processo principal no 'extrair' (previa com todos os documentos, --escala346, 2 processos), com
N e 4N documentos novos de texto longo, na 2.1.0 e na 2.1.1. Mostra que, na 2.1.1, o processo principal nao cresce
com o texto dos documentos.
Uso: python memoria_escala.py <cd04 2.0.0.py> <cd04 2.1.0.py> <cd04 2.1.1.py> <pasta de trabalho> [N]"""
import hashlib, json, os, runpy, shutil, subprocess, sys
from pathlib import Path
import pandas as pd

def montar(base: Path, v200: str, lib: str, n: int) -> None:
    subprocess.run([sys.executable, str(Path(__file__).with_name("montar_projeto_cd04.py")), str(base), v200, v200, "0"],
                   check=True, capture_output=True)
    import importlib.util
    spec = importlib.util.spec_from_file_location("lib", lib); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    v2 = base / "data/text_corpus/registry/cd03_v2"
    inv = pd.read_parquet(v2 / "cd03_inventario_fnet.parquet").to_dict("records")
    dl = pd.read_parquet(v2 / "cd03_downloads.parquet").to_dict("records")
    for k in range(n):
        i = 5000 + k
        pags = ["\n".join(f"Linha {j} da pagina {pg} do documento {i}: o fundo informou aos cotistas o resultado do mes "
                          f"e a vacancia dos imoveis do portfolio." for j in range(50)) for pg in range(10)]
        dados = m.pdf_minimo(pags, tamanho=6)
        sha = hashlib.sha256(dados).hexdigest()
        pasta = base / "data/text_corpus/raw/fnet/documentos" / str(i); pasta.mkdir(parents=True)
        (pasta / f"{sha}.pdf").write_bytes(dados)
        inv.append(dict(inv[-1], id=i)); dl.append({"id": i, "status_download": "OK",
                                                   "arquivo": f"data/text_corpus/raw/fnet/documentos/{i}/{sha}.pdf", "sha256": sha})
    pd.DataFrame(inv).to_parquet(v2 / "cd03_inventario_fnet.parquet")
    pd.DataFrame(dl).to_parquet(v2 / "cd03_downloads.parquet")

def medir(script: str, base: Path, gravar: bool = False) -> dict:
    extra = ", '--write'" if gravar else ""
    out = subprocess.run([sys.executable, "-c", (
        "import runpy, sys, resource\n"
        f"sys.argv = [{script!r}, '--root', {str(base)!r}, '--escala346', '--workers', '2'{extra}]\n"
        "try:\n    runpy.run_path(sys.argv[0], run_name='__main__')\nexcept SystemExit:\n    pass\n"
        "print('PICO_PRINCIPAL_KB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)\n")],
        capture_output=True, text=True, cwd=str(base))
    pico = [l for l in out.stdout.splitlines() if l.startswith("PICO_PRINCIPAL_KB")]
    ve0 = [l for l in out.stdout.splitlines() if l.startswith("V-E0:")]
    docs = [l for l in out.stdout.splitlines() if l.startswith("documentos_d1")]
    pub = [l for l in out.stdout.splitlines() if l.startswith("PUBLICADO EM")]
    return {"pico_mb": int(pico[0].split()[1]) / 1024 if pico else None, "ve0": ve0, "docs": docs, "pub": pub,
            "erro": out.stderr[-500:] if not pico else ""}

if __name__ == "__main__":
    v200, v210, v211, trab = sys.argv[1:5]
    n = int(sys.argv[5]) if len(sys.argv) > 5 else 100
    trab = Path(trab); shutil.rmtree(trab, ignore_errors=True); trab.mkdir(parents=True)
    res = {}
    for k in (n, 4 * n):
        base = trab / f"p{k}"
        montar(base, v200, v211, k)
        for nome, sc in (("2.1.0", v210), ("2.1.1", v211)):
            for modo in ("previa", "write"):
                alvo = base
                if modo == "write":
                    alvo = trab / f"p{k}_{nome}_write"
                    shutil.copytree(base, alvo)
                r = medir(sc, alvo, modo == "write")
                res[(nome, modo, k)] = r
                print(f"{nome} {modo} com {k} documentos novos (~{k * 10 * 50 * 110 / 1e6:.1f} milhoes de caracteres): "
                      f"pico do processo principal {r['pico_mb']:.0f} MB; {r['ve0']} {r['pub'] if modo == 'write' else ''} "
                      f"{r['erro']}", flush=True)
    for nome in ("2.1.0", "2.1.1"):
        for modo in ("previa", "write"):
            a, b = res[(nome, modo, n)]["pico_mb"], res[(nome, modo, 4 * n)]["pico_mb"]
            print(f"{nome} {modo}: de {n} para {4 * n} documentos, o pico do processo principal cresce {b - a:+.0f} MB")
