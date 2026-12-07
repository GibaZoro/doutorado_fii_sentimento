#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RM07 — publicador transacional experimental.

Este candidato aceita somente a raiz exata do projeto.
A publicacao exige preflight e lock exclusivo.

Prepara R01 com o Consolidador real, valida os sete CSVs,
troca os diretorios por RENAME_EXCHANGE e publica o
manifesto por ultimo.

Nao garante transacao unica entre CSVs e manifesto,
durabilidade apos falha do sistema ou isolamento
de consumidores concorrentes.
"""

from pathlib import Path
import argparse
import csv
import ctypes
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

REAL = Path(__file__).resolve().parent.parent

CANDIDATO = REAL / "src/glaciano/rm07_core_r01.py"

MOTOR = REAL / "src/glaciano/consolidacao.py"
R00 = REAL / "logs/audits/rm07_R00_original.py.backup"

H00 = "1f6b0094839aade32a98251bc1b17c4f4d338a3e1d965512600ae07d48b146a8"
H01 = "1dfea33e208fad46d71c7b8e3f3ec423d1b5bd0469c9f26acee37dc1450670dc"
HM = "960ed7a18274373804fc7858e198a34bdeb35d0e630a32e476fe0747a7860f2a"

FONTES = {
    "S01_sensibilidade_benchmark.parquet": "8b3e8421e8e3316ef0c6ed91758f3247cc6dfc5b51ee76d1a0cc57c72ef613ff",
    "S01_sign_transition.csv": "4c2c02697a31878a46ff4c68ce88c9f21af73ee6acfd14b2d4eb438ef60ef73e",
    "S01_ranking_sensitivity.csv": "d2fd0f200eea44cef459c7428147e91772d10cb89fb96d0e69981abe2485031e",
    "S01_suporte_pareado_diagnostico.parquet": "0e8a72defe1a85009057851c2d67d1adbfaf2d0b55483320cb65df02c98e16e8",
    "S06_sensibilidade_protocolo.parquet": "d49506fb9bd62af7f287650ff516cd103f58a6249384484dc01b35759548b87e",
    "S06_inventario_componentes.csv": "141987bb6db0bf0704d132b6b9e9eb3d3dffc0ed3c62d7d07602c1ed4247cc32",
    "S06_consolidacao_claims.csv": "65bf4ac9ed4e1aa1c032f45c1eda4906f6e24aae6a134dba957070b216210811",
    "S06_arquitetura_narrativa.csv": "ef4712f20a8b342fbc10bef5cbc397495c1accb169e7e389a91e43f05b6478a4",
    "fase5_matriz_literatura_protocolos.csv": "f33d07011c57b62d736960ea945f36b38f0acc1c409f4bf1362c33cc2282a8b1",
    "05_config_universo.csv": "3a2abdcecb2de02b808efbe82584230b8be1181b545c3fcead636075154880ad",
    "12_config_execucao.csv": "cc798ace5d591e47a964e38d0b7428ade71731462172b8bd28907c8640813c1c",
}

REFERENCIAS = {
    "rm07_sensibilidades.csv": (
        520, "9cb1edfc086f677e77ffc89e6b53b145775fbae9ef02d3428b516b6a464d0bda"
    ),
    "rm07_robustez_modelos.csv": (
        130, "f519db8cbf73ba82d61107355df1ff4b8dd0401b0d7c02d8bd2699fc61dcc45b"
    ),
    "rm07_robustez_blocos.csv": (
        30, "7b4176b94eaf3cc0bd7521ddbfda1ef71a3e37fff53b5f78f1f8a0ffb9ffee6e"
    ),
    "rm07_convencoes_publicadas.csv": (
        140, "43c4421cb69666e91e1840b18977a05a414c32b47c259c43f3d04f9dc97cf456"
    ),
    "rm07_inventario_literatura.csv": (
        30, "998df8c4a6ef96ca225aec7344cf2eebaab0f6295b876d21efa6fd9b50927e21"
    ),
    "rm07_sintese_evidencias.csv": (
        12, "92b6ce5dbe8e976ef8dfc69f03766070d13a7cd6edcb20c001a7d82d558f3fd4"
    ),
    "rm07_resposta_pergunta_central.csv": (
        10, "0d3f1a71eaee65a1a72009373f75c5f71f4087eda3fb1e4ceec3a2feadf00b86"
    ),
}

NOME = "rm07_resultados_sensibilidades_sintese.py"
PASTA = "RM07_sensibilidades_sintese"
PREFIXO = "rm07_resultados_sensibilidades_sintese__"

def sha(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloco in iter(lambda: f.read(1048576), b""):
            h.update(bloco)
    return h.hexdigest()

def conferir(p, digest):
    if not p.is_file() or p.is_symlink():
        raise RuntimeError(f"ARQUIVO_INVALIDO: {p}")
    if sha(p) != digest:
        raise RuntimeError(f"SHA_DIVERGENTE: {p}")

def proteger_destino(dest):
    if dest.is_symlink() or not dest.is_dir():
        raise RuntimeError("DESTINO_INVALIDO")

    dest = dest.resolve()

    if dest != REAL:
        raise RuntimeError("DESTINO_FORA_DA_RAIZ_AUTORIZADA")

    saida = dest / "outputs/results/mestrado" / PASTA
    mdir = dest / "logs/manifests"
    adir = dest / "logs/audits"

    for d in (saida, mdir, adir):
        if d.is_symlink() or not d.is_dir():
            raise RuntimeError(f"CAMINHO_INVALIDO: {d}")

    if saida.resolve() != REAL / "outputs/results/mestrado" / PASTA:
        raise RuntimeError("DIRETORIO_PUBLICACAO_INVALIDO")

    if sorted(x.name for x in saida.iterdir()) != [".gitkeep"]:
        raise RuntimeError("PRODUTOS_PREEXISTENTES")

    if list(mdir.glob(PREFIXO + "*.json")):
        raise RuntimeError("MANIFESTO_PREEXISTENTE")

    if list(adir.glob("rm07_*congelamento*.json")):
        raise RuntimeError("SELO_PREEXISTENTE")

    return dest, saida, mdir

def trocar(a, b):
    if (
        not a.is_dir() or not b.is_dir()
        or a.is_symlink() or b.is_symlink()
    ):
        raise RuntimeError("DIRETORIOS_INVALIDOS")

    if a.stat().st_dev != b.stat().st_dev:
        raise RuntimeError("FILESYSTEM_DIFERENTE")

    libc = ctypes.CDLL(None, use_errno=True)
    func = getattr(libc, "renameat2", None)

    if func is None:
        raise RuntimeError("RENAMEAT2_INDISPONIVEL")

    func.argtypes = (
        ctypes.c_int, ctypes.c_char_p,
        ctypes.c_int, ctypes.c_char_p,
        ctypes.c_uint
    )
    func.restype = ctypes.c_int

    ctypes.set_errno(0)

    ret = func(
        -100, os.fsencode(str(a)),
        -100, os.fsencode(str(b)),
        2
    )

    if ret != 0:
        erro = ctypes.get_errno()
        raise OSError(erro, os.strerror(erro))

def preparar(stage):
    for nome in (
        "scripts", "src/glaciano",
        "outputs/reports",
        "outputs/results/mestrado",
        "logs/manifests", "logs/audits"
    ):
        (stage / nome).mkdir(parents=True, exist_ok=True)

    shutil.copyfile(
        CANDIDATO, stage / "scripts" / NOME
    )
    shutil.copyfile(
        MOTOR, stage / "src/glaciano/consolidacao.py"
    )

    init = REAL / "src/glaciano/__init__.py"
    if init.is_file():
        shutil.copyfile(
            init, stage / "src/glaciano/__init__.py"
        )

    conferir(stage / "scripts" / NOME, H01)
    conferir(
        stage / "src/glaciano/consolidacao.py", HM
    )

    for nome, digest in FONTES.items():
        origem = REAL / "outputs/reports" / nome
        destino = stage / "outputs/reports" / nome
        conferir(origem, digest)
        shutil.copyfile(origem, destino)
        conferir(destino, digest)
        conferir(origem, digest)

def executar(stage):
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONNOUSERSITE"] = "1"

    resultado = subprocess.run(
        [
            sys.executable, "-B", "-u",
            str(stage / "scripts" / NOME)
        ],
        cwd=stage,
        env=env,
        text=True,
        capture_output=True,
        timeout=120,
        check=False
    )

    print("R01_EXIT_CODE:", resultado.returncode)
    print("R01_STDOUT:")
    print(resultado.stdout or "(vazio)")

    if resultado.stderr:
        print("R01_STDERR:")
        print(resultado.stderr)

    if resultado.returncode != 0:
        raise RuntimeError("R01_STAGE_FALHOU")

def validar(stage):
    pasta = stage / "outputs/results/mestrado" / PASTA
    mdir = stage / "logs/manifests"

    arquivos = sorted(x.name for x in pasta.iterdir())
    assert arquivos == sorted(REFERENCIAS)

    manifestos = list(mdir.glob(PREFIXO + "*.json"))
    assert len(manifestos) == 1

    mp = manifestos[0]
    manifesto = json.loads(mp.read_text(encoding="utf-8"))

    assert manifesto["numero"] == "RM07"
    assert manifesto["secao"] == "4.7"
    assert manifesto["natureza"] == "ESTRITAMENTE_CONSOLIDACAO"
    assert manifesto["claims_atendidos"] == ["C02", "C08"]
    assert manifesto["n_entradas"] == 11
    assert manifesto["n_saidas"] == 7
    assert set(manifesto["saidas"]) == set(REFERENCIAS)

    entradas = {
        "outputs/reports/" + n: h
        for n, h in FONTES.items()
    }

    assert manifesto["entradas_sha256"] == entradas

    for nome, (n, digest) in REFERENCIAS.items():
        info = manifesto["saidas"][nome]
        arquivo = pasta / nome

        conferir(arquivo, info["sha256_arquivo"])

        assert info["sha256_conteudo"] == digest
        assert int(info["linhas"]) == n
        assert info["colunas"][:2] == ["run_id", "section_id"]
        assert info["fonte_cientifica"]

        with arquivo.open(
            encoding="utf-8", newline=""
        ) as f:
            linhas = list(csv.reader(f))

        assert len(linhas) == n + 1
        assert linhas[0] == info["colunas"]
        assert all(
            linha[0] == manifesto["run_id"]
            and linha[1] == "4.7"
            for linha in linhas[1:]
        )

        print(
            f"VALIDADO: {nome:<38}",
            f"{n:>5} linhas",
            digest[:12]
        )

    return pasta, mp, manifesto

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest-root", required=True)
    ap.add_argument(
        "--inject",
        choices=[
            "none", "before_exchange", "after_exchange"
        ],
        default="none"
    )
    args = ap.parse_args()
    if args.inject != "none":
        raise RuntimeError("INJECAO_DE_TESTE_DESABILITADA")

    destino, saida, mdir = proteger_destino(
        Path(args.dest_root)
    )

    for arquivo, digest in (
        (R00, H00), (CANDIDATO, H01), (MOTOR, HM)
    ):
        conferir(arquivo, digest)

    for nome, digest in FONTES.items():
        conferir(
            REAL / "outputs/reports" / nome, digest
        )

    print("RM07-A7 — PUBLICADOR EXPERIMENTAL")
    print("DESTINO_TEMPORARIO:", destino)
    print("INJECAO:", args.inject)
    print("DESTINO_OFICIAL: BLOQUEADO")

    stage_base = REAL / "logs/staging/rm07"
    if stage_base.is_symlink() or not stage_base.is_dir():
        raise RuntimeError("STAGING_PERSISTENTE_AUSENTE")
    stage = Path(tempfile.mkdtemp(
        prefix="rm07_a7_stage_", dir=str(stage_base)
    )).resolve()

    limpar_stage = True
    trocado = False
    confirmado = False

    try:
        preparar(stage)
        executar(stage)

        pasta, mp, manifesto = validar(stage)

        if pasta.stat().st_dev != saida.stat().st_dev:
            raise RuntimeError("STAGING_FORA_DO_FILESYSTEM")

        for nome, digest in FONTES.items():
            conferir(
                REAL / "outputs/reports" / nome, digest
            )

        # Revalidacao de estado imediatamente antes do commit.
        proteger_destino(destino)

        if args.inject == "before_exchange":
            raise RuntimeError(
                "FALHA_CONTROLADA_ANTES_DA_TROCA"
            )

        manifesto_final = mdir / mp.name

        if manifesto_final.exists():
            raise RuntimeError("MANIFESTO_JA_EXISTE")

        manifesto_hash = sha(mp)

        try:
            trocar(pasta, saida)
            trocado = True

            if args.inject == "after_exchange":
                raise RuntimeError(
                    "FALHA_CONTROLADA_APOS_A_TROCA"
                )

            # Manifesto gravado por ultimo.
            os.replace(mp, manifesto_final)
            confirmado = True

        except BaseException:
            if trocado and not confirmado:
                try:
                    trocar(pasta, saida)
                    trocado = False
                except BaseException:
                    limpar_stage = False
                    print(
                        "ROLLBACK_FALHOU_STAGING_PRESERVADO:",
                        stage,
                        file=sys.stderr
                    )
                    raise
            raise

        # Sem alteracoes adicionais apos a confirmacao.
        print("PUBLICACAO_CONJUNTA: 7/7")
        print("MANIFESTO:", manifesto_final)
        print("MANIFESTO_SHA256:", manifesto_hash)
        print("RUN_ID:", manifesto["run_id"])
        print("COMMIT_CONFIRMADO: True")

    finally:
        if limpar_stage:
            shutil.rmtree(stage)
        else:
            print(
                "RECUPERACAO_MANUAL_NECESSARIA:",
                stage,
                file=sys.stderr
            )


# RM07 T9: lock exclusivo inclui revalidacao, staging, commit e manifesto.
import fcntl as _rm07_fcntl
import os as _rm07_os

_rm07_original_main = main

def main():
    _p = argparse.ArgumentParser(add_help=False)
    _p.add_argument("--dest-root", required=True)
    _opts, _unknown = _p.parse_known_args()
    _root, _out, _man = proteger_destino(Path(_opts.dest_root))

    _logs = _root / "logs"
    if not _logs.is_dir() or _logs.is_symlink():
        raise RuntimeError("RM07_LOCK_LOGS_INVALIDO")

    _folder = _logs / "locks"
    if _folder.is_symlink():
        raise RuntimeError("RM07_LOCK_DIR_SYMLINK")
    _folder.mkdir(exist_ok=True)

    _fd = _rm07_os.open(
        _folder / "rm07_publicacao.lock",
        _rm07_os.O_RDWR | _rm07_os.O_CREAT | _rm07_os.O_NOFOLLOW,
        0o600
    )

    with _rm07_os.fdopen(_fd, "a+b") as _handle:
        _rm07_fcntl.flock(_handle.fileno(), _rm07_fcntl.LOCK_EX)
        try:
            return _rm07_original_main()
        finally:
            _rm07_fcntl.flock(_handle.fileno(), _rm07_fcntl.LOCK_UN)

if __name__ == "__main__":
    main()
