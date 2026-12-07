#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
01_coletar_dados_okanebox.py — Mestrado Glaciano

Coleta a camada BRUTA (raw) de FIIs brasileiros na API da OkaneBox.

Princípio desta camada: gravar exatamente o que a API devolveu, sem transformar,
sem renomear campo e sem descartar registro. Toda normalização é responsabilidade
dos scripts 02 e 03. Isso mantém `data/raw/` imutável e auditável.

Endpoints (3 requisições por fundo):
  cotacoes       GET /api/acoes/hist/{simbolo}/{AAAAMMDD}/{AAAAMMDD}/
  demonstrativos GET /api/fii/demonstrativos/{simbolo}/
  proventos      GET /api/acoes/proventos/{simbolo}/

Autenticação: header `Authorization: Bearer <e-mail da assinatura>`.
A API responde HTTP 200 mesmo sem credencial, porém ignora o intervalo de datas
e devolve apenas ~12 meses recentes. A ausência da credencial, portanto, não
falha — ela silenciosamente mutila o histórico. O script verifica isso na partida.

Saída:
  data/raw/okanebox/<TICKER>/01_{cotacoes,demonstrativos,proventos}.json
  data/raw/okanebox/01_inventario_coleta.csv
  logs/manifests/01_coletar_dados_okanebox__<run_id>.json

Somente stdlib: roda em qualquer Python >= 3.8, sem venv.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import os
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

BASE_URL = "https://www.okanebox.com.br/api"

# R2 sem excecao: todo material de saida leva o numero do script que o criou.
PREFIXO = "01_"

# Um bloco por endpoint. O template recebe `simbolo` e, quando aplicável, as datas.
BLOCOS = {
    "cotacoes": "/acoes/hist/{simbolo}/{data_inicio}/{data_fim}/",
    "demonstrativos": "/fii/demonstrativos/{simbolo}/",
    "proventos": "/acoes/proventos/{simbolo}/",
}

RAIZ = Path(__file__).resolve().parent.parent

PADRAO = {
    "csv_fundos": RAIZ / "data" / "external" / "fundosListados-18-02-26.csv",
    "coluna_codigo": "Código",
    "saida": RAIZ / "data" / "raw" / "okanebox",
    "manifestos": RAIZ / "logs" / "manifests",
    "credenciais": RAIZ / "config" / "credenciais.json",
    # Sentinelas deliberadamente largas: a camada bruta não recorta. 1990 é anterior
    # a qualquer FII negociado na B3, e 2026-12-31 cobre o ano corrente inteiro.
    # Testado: a API aceita o intervalo e devolve desde a estreia real de cada fundo
    # (KNRI11 desde 2010-12-01). Recortar aqui destruiria histórico de forma
    # irreversível sem recoletar — o recorte temporal é decisão do script 03.
    "data_inicio": "19900101",
    "data_fim": "20261231",
    "workers": 4,
    "timeout": 60,
    "tentativas": 4,
    "pausa": 0.4,
}

_lock = threading.Lock()
_progresso = {"feitos": 0, "total": 0}


# ---------------------------------------------------------------- credencial

def resolver_bearer(arg_bearer: Optional[str], caminho_cred: Path) -> str:
    """Ordem de precedência: --bearer > OKANEBOX_BEARER > config/credenciais.json."""
    if arg_bearer:
        return arg_bearer

    do_ambiente = os.environ.get("OKANEBOX_BEARER")
    if do_ambiente:
        return do_ambiente

    if caminho_cred.exists():
        with open(caminho_cred, encoding="utf-8") as f:
            cred = json.load(f)
        valor = cred.get("okanebox", {}).get("bearer")
        if valor:
            return valor

    raise SystemExit(
        "Credencial não encontrada. Informe --bearer, defina OKANEBOX_BEARER "
        f"ou preencha {caminho_cred}"
    )


# ------------------------------------------------------------------ HTTP

def _baixar(url: str, bearer: str, timeout: int) -> Tuple[int, Any]:
    """Uma requisição. Devolve (status, payload). Levanta exceção em falha de rede."""
    req = urllib.request.Request(url)
    req.add_header("Authorization", "Bearer " + bearer)
    req.add_header("Accept-Encoding", "gzip")
    req.add_header("Accept", "application/json")
    req.add_header("User-Agent", "projeto-glaciano-mestrado/1.0")

    contexto = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=timeout, context=contexto) as resp:
        bruto = resp.read()
        if resp.info().get("Content-Encoding") == "gzip":
            with gzip.GzipFile(fileobj=BytesIO(bruto)) as g:
                bruto = g.read()
        return resp.status, json.loads(bruto.decode("utf-8"))


def buscar(url: str, bearer: str, timeout: int, tentativas: int) -> Dict[str, Any]:
    """Requisição com retry e backoff. Nunca levanta: devolve o erro no dicionário."""
    ultimo_erro = ""
    for tentativa in range(1, tentativas + 1):
        try:
            status, payload = _baixar(url, bearer, timeout)
            return {"ok": True, "status": status, "payload": payload,
                    "erro": "", "tentativas": tentativa}

        except urllib.error.HTTPError as e:
            ultimo_erro = "HTTP {}: {}".format(e.code, e.reason)
            # 4xx (exceto 408/429) é definitivo — insistir só gera carga inútil.
            if 400 <= e.code < 500 and e.code not in (408, 429):
                return {"ok": False, "status": e.code, "payload": None,
                        "erro": ultimo_erro, "tentativas": tentativa}
        except Exception as e:  # rede, timeout, JSON malformado
            ultimo_erro = "{}: {}".format(type(e).__name__, e)

        if tentativa < tentativas:
            time.sleep(min(2.0 ** tentativa, 20.0))

    return {"ok": False, "status": 0, "payload": None,
            "erro": ultimo_erro, "tentativas": tentativas}


# ------------------------------------------------------------------ utilidades

def contar(payload: Any) -> int:
    if isinstance(payload, (list, dict)):
        return len(payload)
    return 0


def gravar_json(caminho: Path, payload: Any) -> Dict[str, Any]:
    """Grava o payload verbatim e devolve tamanho + sha256 para o inventário."""
    texto = json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=False)
    dados = texto.encode("utf-8")
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "wb") as f:
        f.write(dados)
    return {"bytes": len(dados), "sha256": hashlib.sha256(dados).hexdigest()}


def ler_codigos(csv_path: Path, coluna: str) -> List[str]:
    """Lê o CSV da B3 (latin-1, separado por ponto e vírgula) e devolve os tickers."""
    codigos: List[str] = []
    with open(csv_path, encoding="latin-1", newline="") as f:
        leitor = csv.DictReader(f, delimiter=";")
        if coluna not in (leitor.fieldnames or []):
            raise SystemExit(
                "Coluna '{}' não existe em {}. Colunas: {}".format(
                    coluna, csv_path, leitor.fieldnames))
        for linha in leitor:
            bruto = (linha.get(coluna) or "").strip().upper()
            if bruto:
                codigos.append(bruto)
    # Preserva a ordem do arquivo e remove duplicatas.
    vistos, unicos = set(), []
    for c in codigos:
        if c not in vistos:
            vistos.add(c)
            unicos.append(c)
    return unicos


def montar_simbolo(codigo: str) -> str:
    """A API só responde ao ticker de negociação. 'ADSH' devolve vazio; 'ADSH11' devolve dados."""
    return codigo if codigo.endswith("11") else codigo + "11"


# ------------------------------------------------------------------ coleta

def _inventariar_do_disco(destino: Path) -> Dict[str, Any]:
    """
    Reconstrói a linha de inventário lendo os arquivos já gravados.

    Usado na retomada. Aplica exatamente o mesmo critério de status da coleta:
    olha o CONTEÚDO, porque a API devolve 200 com coleção vazia para símbolo
    inexistente.
    """
    linha: Dict[str, Any] = {}
    com_dados = 0
    for bloco in BLOCOS:
        caminho = destino / (PREFIXO + bloco + ".json")
        try:
            dados = caminho.read_bytes()
            n = contar(json.loads(dados.decode("utf-8")))
            linha[bloco + "_n"] = n
            linha[bloco + "_bytes"] = len(dados)
            linha[bloco + "_sha256"] = hashlib.sha256(dados).hexdigest()
            linha[bloco + "_erro"] = ""
            if n > 0:
                com_dados += 1
        except Exception as e:
            linha[bloco + "_n"] = 0
            linha[bloco + "_bytes"] = 0
            linha[bloco + "_sha256"] = ""
            linha[bloco + "_erro"] = "leitura: {}".format(e)

    if com_dados == len(BLOCOS):
        linha["status"] = "completo"
    elif com_dados > 0:
        linha["status"] = "parcial_vazio"
    else:
        linha["status"] = "sem_dados"
    return linha


def coletar_fundo(codigo: str, cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Coleta os 3 blocos de um fundo e grava os JSONs brutos."""
    simbolo = montar_simbolo(codigo)
    destino = Path(cfg["saida"]) / simbolo
    inicio = time.time()

    linha: Dict[str, Any] = {"codigo": codigo, "simbolo": simbolo}
    ja_existentes = all((destino / (PREFIXO + b + ".json")).exists() for b in BLOCOS)

    if ja_existentes and not cfg["force"]:
        # O inventário descreve os DADOS EM DISCO, não as ações desta execução.
        # Por isso a retomada relê os arquivos e recalcula contagem e hash, em vez
        # de gravar sentinelas: um inventário que se degrada a cada reexecução não
        # serve de base para o relatório de reprodutibilidade do script 22.
        linha.update(_inventariar_do_disco(destino))
        linha["segundos"] = round(time.time() - inicio, 2)
        _marcar_progresso(codigo, linha["status"])
        return linha

    blocos_com_dados = 0
    blocos_com_erro = 0

    for bloco, rota in BLOCOS.items():
        url = BASE_URL + rota.format(
            simbolo=simbolo,
            data_inicio=cfg["data_inicio"],
            data_fim=cfg["data_fim"],
        )
        r = buscar(url, cfg["bearer"], cfg["timeout"], cfg["tentativas"])

        if r["ok"]:
            n = contar(r["payload"])
            info = gravar_json(destino / (PREFIXO + bloco + ".json"), r["payload"])
            linha[bloco + "_n"] = n
            linha[bloco + "_bytes"] = info["bytes"]
            linha[bloco + "_sha256"] = info["sha256"]
            linha[bloco + "_erro"] = ""
            if n > 0:
                blocos_com_dados += 1
        else:
            linha[bloco + "_n"] = 0
            linha[bloco + "_bytes"] = 0
            linha[bloco + "_sha256"] = ""
            linha[bloco + "_erro"] = r["erro"]
            blocos_com_erro += 1

        time.sleep(cfg["pausa"])

    # A API devolve 200 com coleção vazia para símbolo inexistente. Por isso o
    # status olha o conteúdo, não o código HTTP.
    if blocos_com_erro:
        linha["status"] = "erro_rede" if blocos_com_dados == 0 else "parcial_com_erro"
    elif blocos_com_dados == len(BLOCOS):
        linha["status"] = "completo"
    elif blocos_com_dados > 0:
        linha["status"] = "parcial_vazio"
    else:
        linha["status"] = "sem_dados"

    linha["segundos"] = round(time.time() - inicio, 2)
    _marcar_progresso(codigo, linha["status"])
    return linha


def _marcar_progresso(codigo: str, status: str) -> None:
    with _lock:
        _progresso["feitos"] += 1
        i, total = _progresso["feitos"], _progresso["total"]
        sys.stderr.write("[{:>3}/{}] {:<8} {}\n".format(i, total, codigo, status))
        sys.stderr.flush()


# ------------------------------------------------------------------ verificação inicial

def verificar_credencial(bearer: str, cfg: Dict[str, Any]) -> bool:
    """
    Confirma que a credencial está ativa.

    Teste: pede um mês específico e distante de 2024 para um FII líquido. Com
    credencial válida a API respeita o intervalo; sem credencial ela ignora as
    datas e devolve a janela recente. Se vier registro fora do intervalo pedido,
    a credencial não está sendo aceita.
    """
    url = BASE_URL + "/acoes/hist/HGLG11/20240101/20240131/"
    r = buscar(url, bearer, cfg["timeout"], 2)
    if not r["ok"] or not isinstance(r["payload"], list) or not r["payload"]:
        print("AVISO: não foi possível validar a credencial ({}).".format(
            r["erro"] or "resposta vazia"))
        return False

    datas = [str(x.get("DATPRG", "")) for x in r["payload"]]
    dentro = all(d.startswith("2024-01") for d in datas)
    if dentro:
        print("Credencial OK: intervalo de datas respeitado "
              "({} pregões em jan/2024).".format(len(datas)))
        return True

    print("AVISO: a API ignorou o intervalo de datas — a credencial NÃO está "
          "sendo aceita. A coleta traria apenas ~12 meses recentes. Abortando.")
    return False


# ------------------------------------------------------------------ relatórios

def gravar_inventario(linhas: List[Dict[str, Any]], caminho: Path) -> None:
    campos = ["codigo", "simbolo", "status", "segundos"]
    for bloco in BLOCOS:
        campos += [bloco + "_n", bloco + "_bytes", bloco + "_sha256", bloco + "_erro"]

    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "w", encoding="utf-8-sig", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        escritor.writeheader()
        for linha in sorted(linhas, key=lambda x: x["codigo"]):
            escritor.writerow({c: linha.get(c, "") for c in campos})


def gravar_manifesto(linhas: List[Dict[str, Any]], cfg: Dict[str, Any],
                     run_id: str, segundos: float) -> Path:
    contagem: Dict[str, int] = {}
    for linha in linhas:
        contagem[linha["status"]] = contagem.get(linha["status"], 0) + 1

    manifesto = {
        "script": "01_coletar_dados_okanebox.py",
        "run_id": run_id,
        "executado_em_utc": run_id,
        "python": sys.version.split()[0],
        "parametros": {
            "csv_fundos": str(cfg["csv_fundos"]),
            "data_inicio": cfg["data_inicio"],
            "data_fim": cfg["data_fim"],
            "workers": cfg["workers"],
            "tentativas": cfg["tentativas"],
            "force": cfg["force"],
            "limite": cfg["limite"],
        },
        "endpoints": {b: BASE_URL + r for b, r in BLOCOS.items()},
        "credencial_validada": cfg["credencial_ok"],
        "n_fundos": len(linhas),
        "status": contagem,
        "registros_por_bloco": {
            b: sum(max(0, linha.get(b + "_n", 0)) for linha in linhas) for b in BLOCOS
        },
        "bytes_por_bloco": {
            b: sum(linha.get(b + "_bytes", 0) for linha in linhas) for b in BLOCOS
        },
        "segundos_total": round(segundos, 1),
        "saida": str(cfg["saida"]),
    }

    caminho = Path(cfg["manifestos"]) / "01_coletar_dados_okanebox__{}.json".format(
        run_id.replace(":", "").replace("-", ""))
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(manifesto, f, ensure_ascii=False, indent=2)
    return caminho


# ------------------------------------------------------------------ main

def construir_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Coleta bruta de FIIs na API OkaneBox (camada raw imutável).")
    p.add_argument("--csv-fundos", default=str(PADRAO["csv_fundos"]))
    p.add_argument("--coluna-codigo", default=PADRAO["coluna_codigo"])
    p.add_argument("--saida", default=str(PADRAO["saida"]))
    p.add_argument("--credenciais", default=str(PADRAO["credenciais"]))
    p.add_argument("--bearer", default=None,
                   help="Sobrepõe OKANEBOX_BEARER e config/credenciais.json.")
    p.add_argument("--data-inicio", default=PADRAO["data_inicio"], help="AAAAMMDD")
    p.add_argument("--data-fim", default=PADRAO["data_fim"], help="AAAAMMDD")
    p.add_argument("--workers", type=int, default=PADRAO["workers"])
    p.add_argument("--timeout", type=int, default=PADRAO["timeout"])
    p.add_argument("--tentativas", type=int, default=PADRAO["tentativas"])
    p.add_argument("--pausa", type=float, default=PADRAO["pausa"],
                   help="Pausa entre requisições dentro de cada worker.")
    p.add_argument("--limite", type=int, default=0,
                   help="Coleta apenas os N primeiros fundos (piloto). 0 = todos.")
    p.add_argument("--force", action="store_true",
                   help="Recoleta fundos que já possuem os 3 arquivos.")
    p.add_argument("--pular-verificacao", action="store_true")
    return p


def main() -> None:
    args = construir_parser().parse_args()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    cfg: Dict[str, Any] = {
        "csv_fundos": Path(args.csv_fundos),
        "saida": Path(args.saida),
        "manifestos": PADRAO["manifestos"],
        "data_inicio": args.data_inicio,
        "data_fim": args.data_fim,
        "workers": args.workers,
        "timeout": args.timeout,
        "tentativas": args.tentativas,
        "pausa": args.pausa,
        "force": args.force,
        "limite": args.limite,
        "credencial_ok": False,
    }

    cfg["bearer"] = resolver_bearer(args.bearer, Path(args.credenciais))

    if not args.pular_verificacao:
        cfg["credencial_ok"] = verificar_credencial(cfg["bearer"], cfg)
        if not cfg["credencial_ok"]:
            raise SystemExit(
                "Coleta abortada: sem credencial ativa o histórico viria truncado. "
                "Use --pular-verificacao para forçar mesmo assim.")

    codigos = ler_codigos(cfg["csv_fundos"], args.coluna_codigo)
    if args.limite > 0:
        codigos = codigos[: args.limite]

    _progresso["total"] = len(codigos)
    print("Fundos a coletar: {} | período {}–{} | {} workers".format(
        len(codigos), cfg["data_inicio"], cfg["data_fim"], cfg["workers"]))

    inicio = time.time()
    linhas: List[Dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=cfg["workers"]) as pool:
        futuros = {pool.submit(coletar_fundo, c, cfg): c for c in codigos}
        for fut in as_completed(futuros):
            codigo = futuros[fut]
            try:
                linhas.append(fut.result())
            except Exception as e:
                # Um fundo que estoure não pode derrubar a coleta inteira.
                linhas.append({"codigo": codigo, "simbolo": montar_simbolo(codigo),
                               "status": "excecao", "segundos": 0.0,
                               "cotacoes_erro": "{}: {}".format(type(e).__name__, e)})
    decorrido = time.time() - inicio

    # Execução parcial (--limite) NUNCA escreve no inventário canônico: ele
    # descreve o universo inteiro, e um piloto de 3 fundos o reduziria a 3 linhas.
    if args.limite > 0:
        inventario = Path(cfg["saida"]) / "01_inventario_coleta__parcial.csv"
        print("\nAVISO: execução parcial (--limite {}). O inventário canônico foi "
              "preservado;\n       este piloto vai para {}.".format(
                  args.limite, inventario.name))
    else:
        inventario = Path(cfg["saida"]) / "01_inventario_coleta.csv"
    gravar_inventario(linhas, inventario)
    manifesto = gravar_manifesto(linhas, cfg, run_id, decorrido)

    contagem: Dict[str, int] = {}
    for linha in linhas:
        contagem[linha["status"]] = contagem.get(linha["status"], 0) + 1

    print("\n" + "=" * 58)
    print("Coleta concluída em {:.1f} min".format(decorrido / 60))
    for status in sorted(contagem):
        print("  {:<22} {}".format(status, contagem[status]))
    for bloco in BLOCOS:
        total = sum(max(0, linha.get(bloco + "_n", 0)) for linha in linhas)
        print("  registros {:<12} {:,}".format(bloco, total))
    print("  inventário: {}".format(inventario))
    print("  manifesto:  {}".format(manifesto))


if __name__ == "__main__":
    main()
