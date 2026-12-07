#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RM07: inspeção e recuperação explícita de publicação interrompida.

Não executa análises científicas. Não recria resultados.
Não recupera automaticamente: --apply exige confirmação.
"""

from __future__ import annotations

import argparse
import ast
import csv
import ctypes
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat

RAIZ = Path(__file__).resolve().parent.parent
PASTA = "RM07_sensibilidades_sintese"
PREFIXO = "rm07_resultados_sensibilidades_sintese__"
STAGE_PREFIXO = "rm07_a7_stage_"
GATE_SHA = "e8202d23d64b0099b97dd2b09eb3d22da0f21261e7b7785b58b3d355235ccff0"


def exigir(ok, mensagem):
    if not ok:
        raise RuntimeError(mensagem)


def sha(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloco in iter(lambda: f.read(1048576), b""):
            h.update(bloco)
    return h.hexdigest()


def diretorio(p):
    exigir(
        p.is_dir() and not p.is_symlink(),
        "DIRETORIO_INVALIDO: " + str(p)
    )


def arquivo(p):
    exigir(
        p.is_file() and not p.is_symlink(),
        "ARQUIVO_INVALIDO: " + str(p)
    )


def ler_referencias():
    gate = RAIZ / "src/glaciano/rm07_gate.py"
    arquivo(gate)
    exigir(sha(gate) == GATE_SHA, "GATE_SHA_DIVERGENTE")

    arvore = ast.parse(gate.read_text(encoding="utf-8"))
    valores = {}

    for n in arvore.body:
        if isinstance(n, ast.Assign):
            for alvo in n.targets:
                if (
                    isinstance(alvo, ast.Name)
                    and alvo.id in ("FONTES", "PRODUTOS")
                ):
                    exigir(alvo.id not in valores, "GATE_AMBIGUO")
                    valores[alvo.id] = ast.literal_eval(n.value)

    exigir(set(valores) == {"FONTES", "PRODUTOS"},
           "REFERENCIAS_GATE_AUSENTES")
    exigir(len(valores["FONTES"]) == 11,
           "FONTES_NAO_SAO_11")
    exigir(len(valores["PRODUTOS"]) == 7,
           "PRODUTOS_NAO_SAO_7")

    return valores["FONTES"], valores["PRODUTOS"]


def validar_publicacao(out, mp, fontes, produtos):
    diretorio(out)
    arquivo(mp)

    man = json.loads(mp.read_text(encoding="utf-8"))
    run_id = man["run_id"]

    exigir(
        isinstance(run_id, str)
        and run_id.isascii()
        and len(run_id) == 16
        and run_id.endswith("Z")
        and run_id[:8].isdigit()
        and run_id[9:15].isdigit()
        and run_id[8] == "T",
        "RUN_ID_INVALIDO"
    )

    exigir(
        mp.name == PREFIXO + run_id + ".json",
        "NOME_MANIFESTO_DIVERGENTE"
    )
    exigir(man["numero"] == "RM07", "NUMERO_DIVERGENTE")
    exigir(man["secao"] == "4.7", "SECAO_DIVERGENTE")
    exigir(
        man["natureza"] == "ESTRITAMENTE_CONSOLIDACAO",
        "NATUREZA_DIVERGENTE"
    )
    exigir(
        man["claims_atendidos"] == ["C02", "C08"],
        "CLAIMS_DIVERGENTES"
    )
    exigir(
        man["n_entradas"] == 11 and man["n_saidas"] == 7,
        "QUANTIDADES_DIVERGENTES"
    )

    referencias = {
        "outputs/reports/" + nome: digest
        for nome, digest in fontes.items()
    }

    exigir(
        man["entradas_sha256"] == referencias,
        "FONTES_MANIFESTO_DIVERGENTES"
    )

    for nome, digest in fontes.items():
        p = RAIZ / "outputs/reports" / nome
        arquivo(p)
        exigir(sha(p) == digest, "FONTE_ALTERADA: " + nome)

    exigir(
        set(man["saidas"]) == set(produtos),
        "PRODUTOS_MANIFESTO_DIVERGENTES"
    )
    exigir(
        sorted(p.name for p in out.iterdir())
        == sorted(produtos),
        "DIRETORIO_DE_PRODUTOS_INCOMPLETO"
    )

    for nome, (linhas, digest) in produtos.items():
        p = out / nome
        arquivo(p)
        info = man["saidas"][nome]

        exigir(
            sha(p) == info["sha256_arquivo"],
            "HASH_ARQUIVO_DIVERGENTE: " + nome
        )
        exigir(
            info["sha256_conteudo"] == digest,
            "HASH_CIENTIFICO_DIVERGENTE: " + nome
        )
        exigir(
            int(info["linhas"]) == linhas,
            "CONTAGEM_MANIFESTO_DIVERGENTE: " + nome
        )

        with p.open(encoding="utf-8", newline="") as f:
            leitor = csv.reader(f)
            cabecalho = next(leitor)

            exigir(
                cabecalho == info["colunas"],
                "CABECALHO_DIVERGENTE: " + nome
            )

            total = 0
            for linha in leitor:
                total += 1
                exigir(
                    len(linha) == len(cabecalho)
                    and linha[0] == run_id
                    and linha[1] == "4.7",
                    "LINHA_INVALIDA: " + nome
                )

        exigir(
            total == linhas,
            "CONTAGEM_CSV_DIVERGENTE: " + nome
        )

    return man


def trocar(a, b):
    diretorio(a)
    diretorio(b)
    exigir(
        a.stat().st_dev == b.stat().st_dev,
        "FILESYSTEM_DIFERENTE"
    )

    libc = ctypes.CDLL(None, use_errno=True)
    func = libc.renameat2

    func.argtypes = (
        ctypes.c_int, ctypes.c_char_p,
        ctypes.c_int, ctypes.c_char_p,
        ctypes.c_uint
    )
    func.restype = ctypes.c_int

    ctypes.set_errno(0)
    resultado = func(
        -100, os.fsencode(str(a)),
        -100, os.fsencode(str(b)), 2
    )

    if resultado != 0:
        erro = ctypes.get_errno()
        raise OSError(erro, os.strerror(erro))


def inspecionar(fontes, produtos):
    out = RAIZ / "outputs/results/mestrado" / PASTA
    mdir = RAIZ / "logs/manifests"
    stage_base = RAIZ / "logs/staging/rm07"
    audits = RAIZ / "logs/audits"

    for p in (out, mdir, stage_base, audits):
        diretorio(p)

    stages = sorted(stage_base.iterdir())
    finais = sorted(mdir.glob(PREFIXO + "*.json"))

    exigir(len(stages) <= 1, "MULTIPLOS_STAGES")
    exigir(len(finais) <= 1, "MULTIPLOS_MANIFESTOS")

    if not stages:
        if finais:
            man = validar_publicacao(
                out, finais[0], fontes, produtos
            )
            return {
                "estado": "PUBLICACAO_JA_CONFIRMADA",
                "run_id": man["run_id"]
            }

        exigir(
            sorted(p.name for p in out.iterdir())
            == [".gitkeep"],
            "SEM_STAGE_COM_RESULTADOS_INESPERADOS"
        )
        return {"estado": "SEM_TRANSACAO_PENDENTE"}

    stage = stages[0]
    diretorio(stage)
    exigir(
        stage.name.startswith(STAGE_PREFIXO),
        "STAGE_NAO_RECONHECIDO"
    )

    stage_out = (
        stage / "outputs/results/mestrado" / PASTA
    )
    stage_mdir = stage / "logs/manifests"

    diretorio(stage_out)
    diretorio(stage_mdir)

    exigir(
        sorted(p.name for p in stage_out.iterdir())
        == [".gitkeep"],
        "BACKUP_STAGE_INVALIDO"
    )
    arquivo(stage_out / ".gitkeep")

    exigir(
        stage_out.stat().st_dev == out.stat().st_dev,
        "STAGE_FORA_DO_FILESYSTEM"
    )

    temporarios = sorted(
        stage_mdir.glob(PREFIXO + "*.json")
    )

    if not finais:
        exigir(
            len(temporarios) == 1,
            "MANIFESTO_STAGE_AUSENTE_OU_AMBIGUO"
        )
        man = validar_publicacao(
            out, temporarios[0], fontes, produtos
        )
        estado = "PENDENTE_ROLLBACK"
        mp = temporarios[0]
    else:
        exigir(
            not temporarios,
            "MANIFESTO_DUPLICADO_STAGE_FINAL"
        )
        man = validar_publicacao(
            out, finais[0], fontes, produtos
        )
        estado = "PENDENTE_LIMPEZA_POS_COMMIT"
        mp = finais[0]

    run_id = man["run_id"]
    quarentena = (
        audits / ("rm07_recuperacao_stage__" + run_id)
    )
    registro = (
        audits / ("rm07_recuperacao__" + run_id + ".json")
    )

    exigir(
        not quarentena.exists()
        and not quarentena.is_symlink()
        and not registro.exists()
        and not registro.is_symlink(),
        "RECUPERACAO_JA_REGISTRADA_OU_AMBIGUA"
    )

    return {
        "estado": estado,
        "run_id": run_id,
        "stage": stage,
        "stage_out": stage_out,
        "out": out,
        "mp": mp,
        "manifesto_sha256": sha(mp),
        "quarentena": quarentena,
        "registro": registro
    }


def registrar(info, acao):
    registro = info["registro"]

    dados = {
        "componente": "RM07",
        "operacao": "RECUPERACAO_MANUAL",
        "acao": acao,
        "run_id": info["run_id"],
        "manifesto_sha256_previo": info["manifesto_sha256"],
        "quarentena": str(info["quarentena"]),
        "executado_em_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "lock_exclusivo": True,
        "durabilidade_pos_queda_energia": "NAO_GARANTIDA"
    }

    flags = (
        os.O_WRONLY | os.O_CREAT | os.O_EXCL
        | os.O_NOFOLLOW
    )

    fd = os.open(registro, flags, 0o600)

    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())


def main():
    ap = argparse.ArgumentParser(
        description="RM07 — inspecao e recuperacao controlada"
    )
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--confirm", default="")
    args = ap.parse_args()

    if args.apply:
        exigir(
            args.confirm == "RECUPERAR_RM07",
            "CONFIRMACAO_EXPLICITA_OBRIGATORIA"
        )
    else:
        exigir(
            args.confirm == "",
            "CONFIRMACAO_SEM_APPLY_INVALIDA"
        )

    fontes, produtos = ler_referencias()

    lock = RAIZ / "logs/locks/rm07_publicacao.lock"
    arquivo(lock)

    fd = os.open(
        lock, os.O_RDONLY | os.O_NOFOLLOW
    )

    with os.fdopen(fd, "rb") as f:
        exigir(
            stat.S_ISREG(os.fstat(f.fileno()).st_mode),
            "LOCK_NAO_REGULAR"
        )

        try:
            fcntl.flock(
                f.fileno(),
                fcntl.LOCK_EX | fcntl.LOCK_NB
            )
        except BlockingIOError as exc:
            raise RuntimeError(
                "LOCK_OCUPADO_RECUPERACAO_RECUSADA"
            ) from exc

        try:
            info = inspecionar(fontes, produtos)
            estado = info["estado"]

            print("RM07_RECUPERACAO")
            print("RAIZ:", RAIZ)
            print("ESTADO:", estado)
            print("MODO:", "APLICAR" if args.apply else "INSPECAO")

            if "run_id" in info:
                print("RUN_ID:", info["run_id"])

            if estado in (
                "SEM_TRANSACAO_PENDENTE",
                "PUBLICACAO_JA_CONFIRMADA"
            ):
                print("ACAO_NECESSARIA: NENHUMA")
                return 0

            if not args.apply:
                print(
                    "ACAO_PROPOSTA:",
                    "ROLLBACK" if estado == "PENDENTE_ROLLBACK"
                    else "PRESERVAR_PUBLICACAO_E_QUARENTENAR_STAGE"
                )
                print("ALTERACOES_REALIZADAS: 0")
                return 0

            # Inspeção novamente enquanto o lock EX
            # continua ativo, imediatamente antes de agir.
            novo = inspecionar(fontes, produtos)
            exigir(
                novo["estado"] == estado
                and novo["run_id"] == info["run_id"]
                and novo["manifesto_sha256"]
                    == info["manifesto_sha256"],
                "ESTADO_MUDOU_ANTES_DA_RECUPERACAO"
            )

            if estado == "PENDENTE_ROLLBACK":
                trocar(
                    info["stage_out"], info["out"]
                )
                exigir(
                    sorted(
                        p.name for p in info["out"].iterdir()
                    ) == [".gitkeep"],
                    "ROLLBACK_SEM_RESTAURACAO"
                )
                acao = "ROLLBACK"
            else:
                acao = "PRESERVAR_PUBLICACAO"

            info["stage"].rename(info["quarentena"])
            registrar(info, acao)

            exigir(
                not list(
                    (RAIZ / "logs/staging/rm07").iterdir()
                ),
                "STAGING_RESIDUAL_APOS_RECUPERACAO"
            )

            print("ACAO_EXECUTADA:", acao)
            print("QUARENTENA:", info["quarentena"])
            print("REGISTRO:", info["registro"])
            print("RECUPERACAO_CONCLUIDA: True")
            return 0

        finally:
            fcntl.flock(
                f.fileno(), fcntl.LOCK_UN
            )


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (RuntimeError, OSError, ValueError,
            KeyError, TypeError, AssertionError,
            StopIteration, csv.Error) as exc:
        raise SystemExit(
            "RM07_RECUPERACAO_BLOQUEADA: " + str(exc)
        ) from exc
