#!/usr/bin/env python3
"""Monitor de memoria do CD04 (roteiro 2.1.2; "ok" em 30/11/2026, 16h12, decisao Q1a).

So le /proc e o arquivo de progresso do CD04; nao le nem grava dados do projeto.
- A cada --intervalo segundos, grava uma linha no CSV de --saida:
  t_s, etapa, feitos, total, principal_kb, filhos_kb, disponivel_kb
  principal_kb: memoria em uso (VmRSS) do processo principal do CD04;
  filhos_kb: soma do VmRSS dos processos criados por ele (os que extraem);
  disponivel_kb: MemAvailable + SwapFree.
- Trava ao vivo: se disponivel_kb cair abaixo de --limite-kb (> 0), grava o motivo em --marca e manda SIGTERM ao
  grupo de processos --grupo (o CD04 para com o codigo 130, sem publicar). Manda de novo a cada 60 s se nada parar.
- Termina quando o processo --ate-pid deixa de existir.
"""
from __future__ import annotations

import argparse
import os
import signal
import sys
import time
from collections import defaultdict

VERSAO = "2.1.2"


def ler_status(pid: int) -> dict:
    d = {}
    try:
        with open(f"/proc/{pid}/status", encoding="utf-8", errors="replace") as f:
            for linha in f:
                k, _, v = linha.partition(":")
                d[k] = v.strip()
    except OSError:
        pass
    return d


def rss_kb(pid: int) -> int:
    v = ler_status(pid).get("VmRSS", "0 kB").split()
    return int(v[0]) if v and v[0].isdigit() else 0


def cmdline(pid: int) -> str:
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            return f.read().replace(b"\0", b" ").decode("utf-8", "replace")
    except OSError:
        return ""


def filhos_por_pai() -> dict[int, list[int]]:
    filhos: dict[int, list[int]] = defaultdict(list)
    for nome in os.listdir("/proc"):
        if not nome.isdigit():
            continue
        try:
            with open(f"/proc/{nome}/stat", encoding="utf-8", errors="replace") as f:
                resto = f.read().rsplit(")", 1)[1].split()
            filhos[int(resto[1])].append(int(nome))
        except (OSError, IndexError, ValueError):
            continue
    return filhos


def descendentes(raiz: int, filhos: dict[int, list[int]]) -> list[int]:
    saida, pilha = [], list(filhos.get(raiz, []))
    while pilha:
        p = pilha.pop()
        saida.append(p)
        pilha.extend(filhos.get(p, []))
    return saida


def disponivel_kb() -> int:
    m = s = 0
    try:
        with open("/proc/meminfo", encoding="utf-8") as f:
            for linha in f:
                if linha.startswith("MemAvailable:"):
                    m = int(linha.split()[1])
                elif linha.startswith("SwapFree:"):
                    s = int(linha.split()[1])
    except OSError:
        pass
    return m + s


def ler_progresso(caminho: str) -> tuple[str, int, int]:
    import json
    try:
        with open(caminho, encoding="utf-8") as f:
            d = json.load(f)
        return str(d.get("etapa") or ""), int(d.get("feitos") or 0), int(d.get("total") or 0)
    except (OSError, ValueError, TypeError):
        return "", 0, 0


def vivo(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def principal(raiz: int, script: str, filhos: dict[int, list[int]], eu: int) -> int:
    """O processo do CD04: o descendente mais alto de raiz (ou a propria raiz) com o script na linha de comando.
    O 'mais alto' evita os filhos do multiprocessing, cujas linhas de comando nao trazem o nome do script."""
    candidatos = [raiz] + descendentes(raiz, filhos)
    for p in candidatos:
        if p == eu:
            continue
        c = cmdline(p)
        if script in c and " -c " not in f" {c} ":
            return p
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raiz", type=int, required=True, help="processo de onde partir para achar o CD04")
    ap.add_argument("--grupo", type=int, default=0, help="grupo de processos que recebe o SIGTERM da trava (0: nenhum)")
    ap.add_argument("--ate-pid", type=int, required=True, help="o monitor termina quando este processo acaba")
    ap.add_argument("--saida", required=True)
    ap.add_argument("--progresso", required=True)
    ap.add_argument("--limite-kb", type=int, default=0)
    ap.add_argument("--intervalo", type=float, default=0.5)
    ap.add_argument("--marca", default="")
    ap.add_argument("--script", default="cd04_extrair_texto_fnet.py")
    a = ap.parse_args(argv)
    signal.signal(signal.SIGTERM, signal.SIG_IGN)      # a parada do grupo nao derruba o monitor antes do fim
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    eu = os.getpid()
    t0 = time.time()
    parada_em = None
    pid_cd04 = 0
    with open(a.saida, "w", encoding="utf-8") as out:
        out.write("t_s,etapa,feitos,total,principal_kb,filhos_kb,disponivel_kb\n")
        while vivo(a.ate_pid):
            filhos = filhos_por_pai()
            if not pid_cd04 or not vivo(pid_cd04):
                pid_cd04 = principal(a.raiz, a.script, filhos, eu)
            p_kb = rss_kb(pid_cd04) if pid_cd04 else 0
            f_kb = sum(rss_kb(p) for p in descendentes(pid_cd04, filhos) if p != eu) if pid_cd04 else 0
            disp = disponivel_kb()
            etapa, feitos, total = ler_progresso(a.progresso)
            etapa = etapa.replace(",", ";")
            out.write(f"{time.time() - t0:.1f},{etapa},{feitos},{total},{p_kb},{f_kb},{disp}\n")
            out.flush()
            if a.limite_kb > 0 and disp < a.limite_kb and a.grupo:
                agora = time.time()
                if parada_em is None or agora - parada_em >= 60:
                    if parada_em is None and a.marca:
                        with open(a.marca, "w", encoding="utf-8") as m:
                            m.write(f"memoria livre (RAM + swap) {disp / 1048576:.2f} GiB, abaixo do limite de "
                                    f"{a.limite_kb / 1048576:.2f} GiB, aos {agora - t0:.0f} s; "
                                    f"processo principal {p_kb / 1048576:.2f} GiB, filhos {f_kb / 1048576:.2f} GiB\n")
                    try:
                        os.killpg(a.grupo, signal.SIGTERM)
                    except (ProcessLookupError, PermissionError):
                        pass
                    parada_em = agora
            time.sleep(a.intervalo)
    return 0


if __name__ == "__main__":
    sys.exit(main())
