#!/usr/bin/env python3
"""CD07b-A, moldura M1 - candidatos a portal pelo indice de URLs do Common Crawl. Revisao 1.0.0.

Proposta aprovada em 27/11/2026 ("ok", 14h43): documentacao/PROPOSTA_CD07b_A_ampliacao_candidatos_v1_1.md,
com A1c (quatro molduras de descoberta). Este script faz so a moldura M1, a unica reproduzivel por terceiros.

O que faz (secao 3, M1, da proposta):
  - le os 346 tickers do U0 no CD01, com sha256 conferido contra o manifesto do CD01;
  - le a lista de coletas do Common Crawl (collinfo.json) e escolhe a primeira coleta de cada ano, 2013 a 2026;
  - para cada coleta, le a lista de arquivos do indice de URLs (cc-index-table.paths.gz, subset=warc) e consulta
    os arquivos Parquet por HTTPS com o DuckDB, sem baixar o indice inteiro;
  - filtro: host .br, status 200, resposta HTML, e caminho da URL com termo de FII ou com um ticker do U0 como
    palavra inteira (mxrf11 entra; mxrf110 e abcmxrf11 nao);
  - por host (sem www.): URLs distintas somando as coletas, coletas em que aparece e 3 URLs de exemplo;
  - corte: entram na triagem os hosts com pelo menos 20 URLs distintas (escolha de projeto);
  - orcamento: teto de 40 GB (40 x 10^9 bytes) lidos da rede no --write. A coleta mais recente e lida primeiro
    e o volume dela e medido. Se as 14 coletas nao cabem, usa-se o maior numero que cabe, espacadas igualmente
    no tempo e sempre com a mais recente. Antes de cada coleta seguinte, se o total lido mais a medida da
    primeira passar do teto, a coleta nao e lida e fica marcada "nao_lida_teto".
O que NAO faz: nao baixa paginas (WARC) nem visita os portais; nao decide inclusao (isso e a triagem).

Medida do volume: soma dos bytes recebidos pelas interfaces de rede (/proc/net/dev, exceto lo) durante a consulta.
E um limite superior: inclui qualquer outro trafego da maquina. Feche outros downloads enquanto roda.

Uso (raiz do projeto, .venv_gilberto ativo, DuckDB instalado pelo bloco de instalacao):
  python scripts/cd07b_descobrir_cc.py --self-test          # testes offline (Parquet sintetico)
  python scripts/cd07b_descobrir_cc.py sortear-m2           # reproduz o sorteio dos 30 tickers do M2 a partir do CD01
  python scripts/cd07b_descobrir_cc.py consultar            # previa: le so a coleta mais recente, mede, nada gravado
  python scripts/cd07b_descobrir_cc.py consultar --write    # M1 completa, publicada em pasta nova com manifesto
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import itertools
import json
import os
import platform
import random
import re
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import pandas as pd

VERSAO = "CD07b_M1_v1"
REVISAO_SCRIPT = "1.0.0"
CD01_PADRAO = "data/text_corpus/registry/cd01_v1"
COBERTURA_PADRAO = "data/text_corpus/registry/cd07b_indice_v1/cd07b_cobertura_fii.csv"
SAIDA_PADRAO = "data/text_corpus/registry/cd07b_m1_cc_v1"
NOME_MANIFESTO = "cd07b_m1_manifesto.json"

URL_COLLINFO = "https://index.commoncrawl.org/collinfo.json"
URL_DADOS = "https://data.commoncrawl.org/"
ANO_INI, ANO_FIM = 2013, 2026
TETO_BYTES = 40 * 10 ** 9                 # 40 GB, fixado na proposta antes de ver qualquer dominio
CORTE_URLS = 20                           # escolha de projeto, fixada na proposta
MEDIDA_MINIMA_BYTES = 10 ** 6             # abaixo disso a medida da rede e tratada como falha
TERMOS_FII = ("fundos-imobiliarios", "fundo-imobiliario", "/fii/", "/fiis/", "fii-", "-fii-", "ifix")
MIMES_HTML = ("text/html", "application/xhtml+xml")
N_TICKERS_U0 = 346
SEMENTE_M2 = 20261127
N_SORTEIO_M2 = 30
TICKERS_M2 = ("BBFI11", "TRXY11", "HGPO11", "INLG11", "SHPP11", "DEVA11", "ERPA11", "HSML11", "NCRI11", "HBCR11",
              "HOFC11", "BTHI11", "EIRA11", "RBOP11", "AZPL11", "EMET11", "FYTO11", "BBIG11", "TRPL11", "WPLZ11",
              "RCRB11", "DVFF11", "ARXD11", "BLCA11", "PULV11", "ROOF11", "TOPP11", "VXXV11", "SMRE11", "HPDP11")
REFERENCIA_VA1 = ("suno.com.br", "infomoney.com.br", "moneytimes.com.br")
TENTATIVAS_HTTP = 3
TENTATIVAS_COLETA = 2
UA = "doutorado-fii-corpus/cd07b-m1 (pesquisa academica; leitura do indice publico do Common Crawl)"

RE_TICKER_FORMA = re.compile(r"^[A-Z]{4}1[1-4]B?$")
RE_ID_COLETA = re.compile(r"^CC-MAIN-(\d{4})-(\d{2})$")
RE_CAMINHO_PARQUET = re.compile(r"^cc-index/table/cc-main/warc/crawl=(CC-MAIN-\d{4}-\d{2})/subset=([a-z]+)/"
                                r"part-\d{5}-[0-9A-Za-z-]+\.c000\.gz\.parquet$")
RE_TERMO_SEGURO = re.compile(r"^[a-z/-]+$")


# ----------------------------------------------------------------- utilitarios

def agora_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def json_bytes(obj: Any) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n").encode("utf-8")


def csv_bytes(linhas: list[dict], campos: list[str]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=campos, quoting=csv.QUOTE_ALL, lineterminator="\r\n", extrasaction="ignore")
    w.writeheader()
    w.writerows(linhas)
    return ("﻿" + buf.getvalue()).encode("utf-8")


def versao_pacote(nome: str) -> str:
    try:
        from importlib.metadata import version
        return version(nome)
    except Exception:
        return "ausente"


def lit(s: str) -> str:
    """Literal de texto SQL. As entradas ja passaram por validacao; o escape de aspas e uma segunda barreira."""
    return "'" + str(s).replace("'", "''") + "'"


def gb(n: float) -> str:
    return f"{n / 1e9:.2f} GB"


def publicar(raiz: Path, destino_rel: str, arquivos: dict[str, bytes], manifesto: dict, nome_manifesto: str) -> Path:
    destino = (raiz / destino_rel).resolve()
    if not str(destino).startswith(str(raiz.resolve()) + os.sep):
        raise ValueError("Destino fora da raiz do projeto")
    if destino.exists():
        raise FileExistsError(f"Saida existente, sem sobrescrita: {destino}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=".cd07b_m1_tmp_", dir=destino.parent))
    try:
        for nome, dados in arquivos.items():
            if "/" in nome or "\\" in nome or nome.startswith("."):
                raise ValueError(f"Nome de arquivo invalido: {nome}")
            (tmp / nome).write_bytes(dados)
        manifesto = dict(manifesto)
        manifesto["outputs_sha256"] = {p.name: sha256_arquivo(p) for p in sorted(tmp.iterdir()) if p.is_file()}
        (tmp / nome_manifesto).write_bytes(json_bytes(manifesto))
        os.rename(tmp, destino)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    return destino


# ----------------------------------------------------------------- CD01 (U0)

def detectar_coluna_ticker(df: pd.DataFrame) -> str:
    melhores = []
    for c in df.columns:
        vals = [str(v).strip().upper() for v in df[c].dropna().tolist() if str(v).strip()]
        if not vals:
            continue
        frac = sum(1 for v in vals if RE_TICKER_FORMA.match(v)) / len(vals)
        if frac >= 0.9:
            prefer = 1 if re.search(r"ticker|codigo|cod_neg|negociacao|^fii$", str(c), re.I) else 0
            melhores.append((prefer, len(set(vals)), str(c)))
    if not melhores:
        raise ValueError(f"Nenhuma coluna com tickers (formato AAAA11) em {list(df.columns)}")
    melhores.sort(reverse=True)
    return melhores[0][2]


def ler_tickers_cd01(raiz: Path, cd01_rel: str = CD01_PADRAO) -> dict:
    """Mesma leitura do cd07b_coletar_portais.py 1.0.1 (ler_cd01), so a parte dos tickers."""
    pasta = raiz / cd01_rel
    man_p = pasta / "cd01_manifesto.json"
    if not man_p.exists():
        raise FileNotFoundError(f"Manifesto do CD01 ausente: {man_p}")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    esperados = man.get("outputs_sha256", {})
    p = pasta / "cd01_cadastro_fiis.parquet"
    if not p.exists():
        raise FileNotFoundError(f"Arquivo do CD01 ausente: {p}")
    sha = sha256_arquivo(p)
    if "cd01_cadastro_fiis.parquet" in esperados and esperados["cd01_cadastro_fiis.parquet"] != sha:
        raise ValueError("sha256 de cd01_cadastro_fiis.parquet nao confere com o manifesto do CD01")
    cad = pd.read_parquet(p)
    col = detectar_coluna_ticker(cad)
    tickers = sorted({str(v).strip().upper() for v in cad[col].dropna() if RE_TICKER_FORMA.match(str(v).strip().upper())})
    return {"tickers": tickers, "coluna": col, "sha256": {"cd01_cadastro_fiis.parquet": sha,
                                                         "cd01_manifesto.json": sha256_arquivo(man_p)},
            "manifesto_confere": "cd01_cadastro_fiis.parquet" in esperados}


def sortear_m2(tickers: list[str]) -> list[str]:
    return random.Random(SEMENTE_M2).sample(sorted(tickers), N_SORTEIO_M2)


# ----------------------------------------------------------------- filtro

def regex_termos(termos: tuple[str, ...] = TERMOS_FII) -> str:
    for t in termos:
        if not RE_TERMO_SEGURO.match(t):
            raise ValueError(f"Termo com caractere inesperado: {t!r}")
    return "|".join(termos)


def regex_tickers(tickers: list[str]) -> str:
    """Ticker como palavra inteira no caminho em minusculas. RE2 (DuckDB) nao tem lookaround: usa grupos."""
    ts = sorted({t.lower() for t in tickers})
    for t in ts:
        if not re.fullmatch(r"[a-z]{4}1[1-4]b?", t):
            raise ValueError(f"Ticker com forma inesperada: {t!r}")
    if not ts:
        raise ValueError("Lista de tickers vazia")
    return "(^|[^a-z0-9])(" + "|".join(ts) + ")([^a-z0-9]|$)"


def regex_tickers_py(tickers: list[str]) -> re.Pattern:
    ts = sorted({t.lower() for t in tickers}, key=lambda x: (-len(x), x))
    return re.compile(r"(?<![a-z0-9])(" + "|".join(ts) + r")(?![a-z0-9])")


def sql_coleta(arquivos: list[str], colunas: set[str], rx_termos: str, rx_tickers: str) -> str:
    falta = {"url", "url_host_name", "url_host_tld", "url_path", "fetch_status"} - colunas
    if falta:
        raise ValueError(f"Colunas ausentes no indice: {sorted(falta)}")
    if "content_mime_detected" in colunas and "content_mime_type" in colunas:
        mime = "coalesce(content_mime_detected, content_mime_type)"
    elif "content_mime_type" in colunas:
        mime = "content_mime_type"
    elif "content_mime_detected" in colunas:
        mime = "content_mime_detected"
    else:
        raise ValueError("Indice sem coluna de tipo MIME")
    lista = "[" + ", ".join(lit(a) for a in arquivos) + "]"
    mimes = ", ".join(lit(m) for m in MIMES_HTML)
    return (
        "SELECT DISTINCT host, url, caminho, por_termo, por_ticker FROM (\n"
        "  SELECT regexp_replace(lower(url_host_name), '^www[0-9]*\\.', '') AS host,\n"
        "         url,\n"
        "         lower(url_path) AS caminho,\n"
        f"         regexp_matches(lower(url_path), {lit(rx_termos)}) AS por_termo,\n"
        f"         regexp_matches(lower(url_path), {lit(rx_tickers)}) AS por_ticker\n"
        f"  FROM read_parquet({lista})\n"
        "  WHERE url_host_tld = 'br'\n"
        "    AND fetch_status = 200\n"
        f"    AND trim(split_part(lower({mime}), ';', 1)) IN ({mimes})\n"
        ") WHERE por_termo OR por_ticker"
    )


def sql_para_registro(colunas: set[str], rx_termos: str) -> str:
    """O mesmo SQL, com a lista de arquivos e a de tickers abreviadas, para o manifesto."""
    s = sql_coleta(["<arquivos subset=warc da coleta>"], colunas, rx_termos, "(^|[^a-z0-9])(aaaa11)([^a-z0-9]|$)")
    return s.replace("aaaa11", "<346 tickers do U0, em minusculas, separados por |>")


# ----------------------------------------------------------------- Common Crawl

def baixar(url: str, timeout: float = 120.0, abrir: Callable | None = None) -> bytes:
    if not url.startswith("https://"):
        raise ValueError(f"So HTTPS: {url}")
    abrir = abrir or (lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}),
                                                       timeout=timeout).read())
    ultimo: Exception | None = None
    for i in range(TENTATIVAS_HTTP):
        try:
            return abrir(url)
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            ultimo = e
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"Falha ao baixar {url}: {ultimo}")


def coletas_candidatas(collinfo: list[dict], ano_ini: int = ANO_INI, ano_fim: int = ANO_FIM) -> list[str]:
    """Primeira coleta (menor semana) de cada ano; ids fora do formato CC-MAIN-AAAA-SS sao ignorados."""
    por_ano: dict[int, tuple[int, str]] = {}
    for c in collinfo:
        m = RE_ID_COLETA.match(str(c.get("id", "")))
        if not m:
            continue
        ano, sem = int(m.group(1)), int(m.group(2))
        if ano_ini <= ano <= ano_fim and (ano not in por_ano or sem < por_ano[ano][0]):
            por_ano[ano] = (sem, m.group(0))
    return [por_ano[a][1] for a in sorted(por_ano)]


def ler_paths(gz: bytes, coleta: str) -> tuple[list[str], int]:
    linhas = [l.strip() for l in gzip.decompress(gz).decode("utf-8").splitlines() if l.strip()]
    warc, outros = [], 0
    for l in linhas:
        m = RE_CAMINHO_PARQUET.match(l)
        if not m:
            raise ValueError(f"Linha inesperada em cc-index-table.paths.gz de {coleta}: {l[:120]!r}")
        if m.group(1) != coleta:
            raise ValueError(f"Arquivo de outra coleta em {coleta}: {l[:120]!r}")
        if m.group(2) == "warc":
            warc.append(l)
        else:
            outros += 1
    if not warc:
        raise ValueError(f"Nenhum arquivo subset=warc em {coleta}")
    return sorted(warc), outros


def url_paths(coleta: str) -> str:
    return f"{URL_DADOS}crawl-data/{coleta}/cc-index-table.paths.gz"


# ----------------------------------------------------------------- orcamento

def escolher_indices(n_total: int, n_cabem: int) -> list[int]:
    """n_cabem coletas espacadas igualmente no tempo, sempre com a mais recente (indice n_total - 1)."""
    if n_total < 1 or n_cabem < 1:
        raise ValueError("Nada cabe no orcamento")
    if n_cabem >= n_total:
        return list(range(n_total))
    if n_cabem == 1:
        return [n_total - 1]
    passo = (n_total - 1) / (n_cabem - 1)
    return sorted({round((n_total - 1) - k * passo) for k in range(n_cabem)})


def planejar(candidatas: list[str], bytes_primeira: int, teto: int = TETO_BYTES) -> dict:
    if bytes_primeira < MEDIDA_MINIMA_BYTES:
        raise ValueError(f"Medida da rede suspeita ({bytes_primeira} bytes): a regra do orcamento nao pode ser aplicada")
    n = int(teto // bytes_primeira)
    if n < 1:
        raise ValueError(f"Uma coleta ({gb(bytes_primeira)}) ja passa do teto de {gb(teto)}: decisao do usuario")
    idx = escolher_indices(len(candidatas), n)
    escolhidas = [candidatas[i] for i in idx]
    ordem = [candidatas[-1]] + [c for c in reversed(escolhidas) if c != candidatas[-1]]
    return {"n_cabem": n, "escolhidas": escolhidas, "ordem_leitura": ordem,
            "estimativa_total_bytes": bytes_primeira * len(escolhidas)}


def executar_plano(ordem: list[str], estimativa: int, teto: int, rodar: Callable[[str], tuple],
                   primeira: tuple | None = None) -> tuple[list[dict], dict]:
    """rodar(coleta) -> (DataFrame, bytes, segundos). primeira = resultado ja lido de ordem[0]."""
    registros, resultados, total = [], {}, 0
    for i, c in enumerate(ordem):
        if i == 0 and primeira is not None:
            df, b, s = primeira
        else:
            if total + estimativa > teto:
                registros.append({"coleta": c, "situacao": "nao_lida_teto", "bytes_rede": 0, "segundos": 0.0})
                continue
            df, b, s = rodar(c)
        total += b
        resultados[c] = df
        registros.append({"coleta": c, "situacao": "lida", "bytes_rede": int(b), "segundos": round(float(s), 1),
                          "n_linhas": int(len(df)), "n_hosts": int(df["host"].nunique()) if len(df) else 0})
    return registros, resultados


# ----------------------------------------------------------------- medida e DuckDB

class MedidorRede:
    """Bytes recebidos por todas as interfaces, exceto lo (Linux/WSL). Limite superior do volume lido."""

    def __init__(self, caminho: str = "/proc/net/dev"):
        self.caminho = caminho

    def ler(self) -> int:
        p = Path(self.caminho)
        if not p.exists():
            raise RuntimeError(f"{self.caminho} ausente: a medida do orcamento exige Linux/WSL")
        total = 0
        for linha in p.read_text().splitlines()[2:]:
            if ":" not in linha:
                continue
            nome, dados = linha.split(":", 1)
            if nome.strip() == "lo":
                continue
            total += int(dados.split()[0])
        return total


def conectar_duckdb(remoto: bool) -> tuple[Any, dict]:
    try:
        import duckdb
    except ImportError as e:
        raise SystemExit("DuckDB ausente no ambiente. Rode antes o bloco de instalacao "
                         "(documentacao/INSTRUCOES_CD07b_M1.md).") from e
    con = duckdb.connect()
    info: dict[str, Any] = {"duckdb": duckdb.__version__, "ajustes": {}}
    for nome, valor in (("preserve_insertion_order", "false"),):
        try:
            con.execute(f"SET {nome} = {valor}")
            info["ajustes"][nome] = valor
        except Exception as e:  # pragma: no cover
            info["ajustes"][nome] = f"nao aplicado: {type(e).__name__}"
    if remoto:
        con.execute("INSTALL httpfs")
        con.execute("LOAD httpfs")
        for nome, valor in (("http_retries", "10"), ("http_retry_wait_ms", "2000"), ("http_retry_backoff", "2")):
            try:
                con.execute(f"SET {nome} = {valor}")
                info["ajustes"][nome] = valor
            except Exception as e:  # pragma: no cover
                info["ajustes"][nome] = f"nao aplicado: {type(e).__name__}"
        linha = con.execute("SELECT extension_version, install_path, installed_from FROM duckdb_extensions() "
                            "WHERE extension_name = 'httpfs'").fetchone()
        info["httpfs"] = {"versao": linha[0] if linha else None, "origem": linha[2] if linha else None}
        if linha and linha[1] and Path(linha[1]).exists():
            info["httpfs"]["sha256"] = sha256_arquivo(Path(linha[1]))
            info["httpfs"]["arquivo"] = Path(linha[1]).name
    return con, info


def colunas_parquet(con: Any, arquivo: str) -> set[str]:
    return {r[0] for r in con.execute(f"SELECT name FROM parquet_schema({lit(arquivo)})").fetchall()}


def consultar_coleta(con: Any, arquivos: list[str], rx_termos: str, rx_tickers: str,
                     rx_py: re.Pattern) -> tuple[pd.DataFrame, set[str]]:
    colunas = colunas_parquet(con, arquivos[0])
    df = con.execute(sql_coleta(arquivos, colunas, rx_termos, rx_tickers)).df()
    if len(df):
        df["tickers"] = [";".join(sorted({t.upper() for t in rx_py.findall(c or "")})) for c in df["caminho"]]
    else:
        df["tickers"] = pd.Series(dtype=str)
    return df.sort_values("url").reset_index(drop=True), colunas


# ----------------------------------------------------------------- agregacao

def agregar(resultados: dict[str, pd.DataFrame], corte: int = CORTE_URLS) -> tuple[pd.DataFrame, pd.DataFrame]:
    partes = [df.assign(coleta=c) for c, df in resultados.items() if len(df)]
    cols = ["coleta", "host", "url", "caminho", "por_termo", "por_ticker", "tickers"]
    urls = (pd.concat(partes, ignore_index=True)[cols] if partes else pd.DataFrame(columns=cols))
    urls = urls.sort_values(["host", "url", "coleta"]).reset_index(drop=True)
    linhas = []
    for host, g in urls.groupby("host", sort=True):
        tick = sorted({t for s in g["tickers"] if s for t in s.split(";")})
        exemplos = sorted(g["url"].unique())[:3]
        n = int(g["url"].nunique())
        linhas.append({"host": host, "n_urls": n,
                       "n_urls_termo": int(g.loc[g["por_termo"].astype(bool), "url"].nunique()),
                       "n_urls_ticker": int(g.loc[g["por_ticker"].astype(bool), "url"].nunique()),
                       "n_tickers_distintos": len(tick), "n_coletas": int(g["coleta"].nunique()),
                       "coletas": ";".join(sorted(g["coleta"].unique())),
                       "exemplo_1": exemplos[0] if len(exemplos) > 0 else "",
                       "exemplo_2": exemplos[1] if len(exemplos) > 1 else "",
                       "exemplo_3": exemplos[2] if len(exemplos) > 2 else "",
                       "passa_corte": "sim" if n >= corte else "nao"})
    hosts = pd.DataFrame(linhas, columns=["host", "n_urls", "n_urls_termo", "n_urls_ticker", "n_tickers_distintos",
                                          "n_coletas", "coletas", "exemplo_1", "exemplo_2", "exemplo_3", "passa_corte"])
    if len(hosts):
        hosts = hosts.sort_values(["n_urls", "host"], ascending=[False, True]).reset_index(drop=True)
    return urls, hosts


def texto_resumo(registros: list[dict], hosts: pd.DataFrame, urls: pd.DataFrame, plano: dict,
                 candidatas: list[str], segundos: float) -> str:
    out = [f"{VERSAO} {REVISAO_SCRIPT} - moldura M1 (indice de URLs do Common Crawl) - {agora_utc()}",
           f"duracao: {segundos / 3600:.2f} h", "",
           f"coletas candidatas (primeira de cada ano, {ANO_INI}-{ANO_FIM}): {len(candidatas)}",
           f"orcamento: teto {gb(TETO_BYTES)}; medida da mais recente {gb(plano['bytes_primeira'])}; "
           f"cabem {plano['n_cabem']}; escolhidas {len(plano['escolhidas'])}", ""]
    total = sum(r["bytes_rede"] for r in registros)
    for r in registros:
        extra = f"{gb(r['bytes_rede'])}, {r['segundos'] / 60:.1f} min, {r.get('n_linhas', 0)} URLs, {r.get('n_hosts', 0)} hosts" \
            if r["situacao"] == "lida" else ""
        out.append(f"  {r['coleta']}: {r['situacao']} {extra}")
    out += ["", f"total lido (rede): {gb(total)}", f"URLs distintas: {urls['url'].nunique() if len(urls) else 0}",
            f"hosts: {len(hosts)}; com >= {CORTE_URLS} URLs (vao a triagem): "
            f"{int((hosts['passa_corte'] == 'sim').sum()) if len(hosts) else 0}", "",
            "V-A1 (so M1): portais de referencia"]
    for h in REFERENCIA_VA1:
        linha = hosts[hosts["host"] == h] if len(hosts) else hosts
        out.append(f"  {h}: " + (f"{int(linha['n_urls'].iloc[0])} URLs, {int(linha['n_coletas'].iloc[0])} coletas"
                                   if len(linha) else "nao encontrado"))
    out += ["", f"hosts com >= {CORTE_URLS} URLs:"]
    if len(hosts):
        for _, r in hosts[hosts["passa_corte"] == "sim"].iterrows():
            out.append(f"  {r['host']}: {r['n_urls']} URLs ({r['n_urls_termo']} por termo, {r['n_urls_ticker']} por "
                       f"ticker), {r['n_coletas']} coletas")
    return "\n".join(out) + "\n"


# ----------------------------------------------------------------- comando consultar

def executar_consultar(a: argparse.Namespace) -> int:
    inicio = time.time()
    raiz = Path(a.root).resolve()
    destino_rel = a.output_dir or SAIDA_PADRAO
    if a.write and (raiz / destino_rel).exists():
        print(f"ERRO: saida existente, sem sobrescrita: {destino_rel}")
        return 2
    cd01 = ler_tickers_cd01(raiz, a.cd01)
    tickers = cd01["tickers"]
    if len(tickers) != N_TICKERS_U0:
        print(f"ERRO: o CD01 tem {len(tickers)} tickers; a proposta fixa {N_TICKERS_U0} (U0). Nada foi consultado.")
        return 2
    rx_t, rx_k, rx_py = regex_termos(), regex_tickers(tickers), regex_tickers_py(tickers)
    print(f"U0: {len(tickers)} tickers do CD01 (coluna {cd01['coluna']}); sha256 conferido com o manifesto: "
          f"{'sim' if cd01['manifesto_confere'] else 'manifesto sem o arquivo'}")

    brutos: dict[str, bytes] = {}
    collinfo_b = baixar(URL_COLLINFO)
    brutos["cc_collinfo.json"] = collinfo_b
    candidatas = coletas_candidatas(json.loads(collinfo_b.decode("utf-8")))
    print(f"coletas candidatas ({len(candidatas)}): {', '.join(candidatas)}")
    if len(candidatas) != ANO_FIM - ANO_INI + 1:
        print(f"AVISO: esperadas {ANO_FIM - ANO_INI + 1} coletas (uma por ano); vieram {len(candidatas)}")

    arquivos: dict[str, list[str]] = {}
    outros: dict[str, int] = {}

    def preparar(c: str) -> None:
        gz = baixar(url_paths(c))
        brutos[f"cc_paths_{c}.paths.gz"] = gz
        lista, n_out = ler_paths(gz, c)
        arquivos[c], outros[c] = [URL_DADOS + p for p in lista], n_out

    con, info_db = conectar_duckdb(remoto=True)
    medidor = MedidorRede()
    colunas_por_coleta: dict[str, list[str]] = {}

    def rodar(c: str) -> tuple[pd.DataFrame, int, float]:
        if c not in arquivos:
            preparar(c)
        ultimo: Exception | None = None
        for tentativa in range(1, TENTATIVAS_COLETA + 1):
            rx0, t0 = medidor.ler(), time.time()
            try:
                df, cols = consultar_coleta(con, arquivos[c], rx_t, rx_k, rx_py)
                colunas_por_coleta[c] = sorted(cols)
                b, s = medidor.ler() - rx0, time.time() - t0
                print(f"  {c}: {len(arquivos[c])} arquivos, {gb(b)}, {s / 60:.1f} min, {len(df)} URLs, "
                      f"{df['host'].nunique() if len(df) else 0} hosts", flush=True)
                return df, b, s
            except Exception as e:
                ultimo = e
                print(f"  {c}: falha na tentativa {tentativa}: {type(e).__name__}: {str(e)[:200]}", flush=True)
        raise RuntimeError(f"Coleta {c} falhou {TENTATIVAS_COLETA} vezes: {ultimo}")

    mais_recente = candidatas[-1]
    print(f"lendo a coleta mais recente ({mais_recente}) para medir o volume...", flush=True)
    primeira = rodar(mais_recente)
    try:
        plano = planejar(candidatas, primeira[1])
    except ValueError as e:
        print(f"ERRO: {e}. Nada foi gravado.")
        return 2
    plano["bytes_primeira"] = int(primeira[1])
    print(f"orcamento: teto {gb(TETO_BYTES)}; {mais_recente} leu {gb(primeira[1])} em {primeira[2] / 60:.1f} min; "
          f"cabem {plano['n_cabem']} coletas")
    print(f"o --write leria {len(plano['escolhidas'])} coletas: {', '.join(plano['escolhidas'])}")
    print(f"estimativa do --write: {gb(plano['estimativa_total_bytes'])} e "
          f"{primeira[2] * len(plano['escolhidas']) / 3600:.1f} h (limite superior: coletas antigas sao menores)")

    if not a.write:
        df = primeira[0]
        print(f"\nPREVIA {VERSAO} {REVISAO_SCRIPT}: nada foi gravado.")
        print(f"{mais_recente}: {len(df)} URLs distintas, {df['host'].nunique() if len(df) else 0} hosts; "
              f"{int(df['por_termo'].sum()) if len(df) else 0} por termo, {int(df['por_ticker'].sum()) if len(df) else 0} por ticker")
        if len(df):
            top = df.groupby("host")["url"].nunique().sort_values(ascending=False).head(15)
            print("15 hosts com mais URLs nesta coleta (conferencia de sanidade; o corte vale para a soma das coletas):")
            for h, n in top.items():
                print(f"  {h}: {n}")
            for h in REFERENCIA_VA1:
                print(f"  referencia {h}: {int((df['host'] == h).sum())} URLs nesta coleta")
        print(f"DuckDB {info_db['duckdb']}, httpfs {info_db.get('httpfs', {}).get('versao')}")
        return 0

    for c in candidatas:
        if c not in arquivos:
            preparar(c)
    registros, resultados = executar_plano(plano["ordem_leitura"], plano["bytes_primeira"], TETO_BYTES, rodar,
                                           primeira=primeira)
    lidas = {r["coleta"] for r in registros}
    for c in candidatas:
        if c not in lidas:
            registros.append({"coleta": c, "situacao": "fora_do_plano", "bytes_rede": 0, "segundos": 0.0})
    urls, hosts = agregar(resultados)
    tab_coletas = []
    for c in candidatas:
        r = next(x for x in registros if x["coleta"] == c)
        tab_coletas.append({"coleta": c, "ano": c[8:12], "planejada": "sim" if c in plano["escolhidas"] else "nao",
                            "situacao": r["situacao"], "n_arquivos_warc": len(arquivos[c]),
                            "n_arquivos_outros_subsets": outros[c], "bytes_rede": r["bytes_rede"],
                            "segundos": r["segundos"], "n_urls": r.get("n_linhas", 0), "n_hosts": r.get("n_hosts", 0),
                            "sha256_paths_gz": sha256_bytes(brutos[f"cc_paths_{c}.paths.gz"])})
    segundos = time.time() - inicio
    arq: dict[str, bytes] = dict(brutos)
    arq["m1_coletas.csv"] = csv_bytes(tab_coletas, list(tab_coletas[0].keys()))
    arq["m1_hosts.csv"] = csv_bytes(hosts.to_dict("records"), list(hosts.columns))
    arq["m1_urls.csv"] = csv_bytes(urls.assign(por_termo=urls["por_termo"].map({True: "sim", False: "nao"}),
                                               por_ticker=urls["por_ticker"].map({True: "sim", False: "nao"}))
                                   .to_dict("records"), list(urls.columns))
    arq["m1_resumo.txt"] = texto_resumo(registros, hosts, urls, plano, candidatas, segundos).encode("utf-8")
    colunas_ref = set(colunas_por_coleta.get(mais_recente, []))
    manifesto = {
        "versao": VERSAO, "revisao_script": REVISAO_SCRIPT, "moldura": "M1", "criado_em_utc": agora_utc(),
        "proposta": "PROPOSTA_CD07b_A_ampliacao_candidatos_v1_1.md (ok de 27/11/2026, 14h43)",
        "comando": " ".join(sys.argv), "python": platform.python_version(), "plataforma": platform.platform(),
        "pandas": versao_pacote("pandas"), "duckdb": info_db, "script_sha256": sha256_arquivo(Path(__file__)),
        "entradas": {"cd01": cd01["sha256"], "cd01_coluna_ticker": cd01["coluna"], "n_tickers_u0": len(tickers),
                     "tickers_u0_sha256": sha256_bytes("\n".join(tickers).encode("utf-8")),
                     "collinfo_url": URL_COLLINFO, "collinfo_sha256": sha256_bytes(collinfo_b)},
        "filtro": {"tld": "br", "fetch_status": 200, "mimes": list(MIMES_HTML), "termos_fii": list(TERMOS_FII),
                   "regex_termos": rx_t, "regex_tickers_forma": "(^|[^a-z0-9])(<tickers>)([^a-z0-9]|$)",
                   "host_normalizado": "lower(url_host_name) sem prefixo www[0-9]*.",
                   "sql": sql_para_registro(colunas_ref, rx_t) if colunas_ref else "",
                   "colunas_por_coleta": colunas_por_coleta},
        "corte_urls": CORTE_URLS,
        "orcamento": {"teto_bytes": TETO_BYTES, "medida": "soma de rx_bytes em /proc/net/dev, exceto lo (limite superior)",
                      "bytes_primeira": plano["bytes_primeira"], "n_cabem": plano["n_cabem"],
                      "escolhidas": plano["escolhidas"], "ordem_leitura": plano["ordem_leitura"],
                      "total_lido_bytes": sum(r["bytes_rede"] for r in registros)},
        "coletas_candidatas": candidatas,
        "totais": {"urls_distintas": int(urls["url"].nunique()) if len(urls) else 0, "hosts": int(len(hosts)),
                   "hosts_passam_corte": int((hosts["passa_corte"] == "sim").sum()) if len(hosts) else 0},
        "duracao_s": round(segundos, 1),
    }
    pub = publicar(raiz, destino_rel, arq, manifesto, NOME_MANIFESTO)
    print(arq["m1_resumo.txt"].decode("utf-8"))
    print(f"Publicado em {pub.relative_to(raiz)}")
    return 0


# ----------------------------------------------------------------- comando sortear-m2

def executar_sortear(a: argparse.Namespace) -> int:
    raiz = Path(a.root).resolve()
    cd01 = ler_tickers_cd01(raiz, a.cd01)
    t = cd01["tickers"]
    print(f"CD01: {len(t)} tickers (coluna {cd01['coluna']}); sha256 cd01_cadastro_fiis.parquet "
          f"{cd01['sha256']['cd01_cadastro_fiis.parquet']}")
    ok = len(t) == N_TICKERS_U0
    print(f"  {N_TICKERS_U0} tickers, como na proposta: {'sim' if ok else 'NAO'}")
    cob = raiz / a.cobertura
    if cob.exists():
        fii = sorted(pd.read_csv(cob, encoding="utf-8-sig", dtype=str)["FII"].str.strip().str.upper())
        igual = fii == t
        ok = ok and igual
        print(f"  mesma lista de {a.cobertura} (coluna FII, {len(fii)} linhas): {'sim' if igual else 'NAO'}")
    else:
        print(f"  {a.cobertura} nao encontrado: comparacao pulada")
    s1, s2 = sortear_m2(t), sortear_m2(t)
    print(f"sorteio 1 (random.Random({SEMENTE_M2}).sample(lista em ordem alfabetica, {N_SORTEIO_M2})):")
    print("  " + " ".join(s1))
    print("sorteio 2:")
    print("  " + " ".join(s2))
    rep, conf = s1 == s2, s1 == list(TICKERS_M2)
    print(f"sorteio reproduzido: {'sim' if rep else 'NAO'}; igual a lista usada no M2 em 27/11: {'sim' if conf else 'NAO'}")
    return 0 if (ok and rep and conf) else 1


# ----------------------------------------------------------------- self-test

def _self_test(raiz_projeto: Path) -> int:
    try:
        import duckdb
    except ImportError:
        print("DuckDB ausente no ambiente. Rode antes o bloco de instalacao (documentacao/INSTRUCOES_CD07b_M1.md).")
        return 1
    n_ok = 0

    def checa(cond: bool, msg: str) -> None:
        nonlocal n_ok
        if not cond:
            raise AssertionError(msg)
        n_ok += 1

    # 1. coletas candidatas
    info = [{"id": i} for i in ("CC-MAIN-2014-15", "CC-MAIN-2013-48", "CC-MAIN-2013-20", "CC-MAIN-2014-10",
                                "CC-MAIN-2012", "CC-MAIN-2027-05", "CC-NEWS-2020")]
    checa(coletas_candidatas(info) == ["CC-MAIN-2013-20", "CC-MAIN-2014-10"], "primeira coleta de cada ano")

    # 2. lista de arquivos do indice
    base = "cc-index/table/cc-main/warc/crawl=CC-MAIN-2014-10/subset="
    linhas = [base + "warc/part-00001-0a1b2c3d-0000-4000-8000-123456789abc.c000.gz.parquet",
              base + "warc/part-00000-0a1b2c3d-0000-4000-8000-123456789abc.c000.gz.parquet",
              base + "crawldiagnostics/part-00000-0a1b2c3d-0000-4000-8000-123456789abc.c000.gz.parquet"]
    w, o = ler_paths(gzip.compress("\n".join(linhas).encode()), "CC-MAIN-2014-10")
    checa(len(w) == 2 and o == 1 and w[0].endswith("part-00000-0a1b2c3d-0000-4000-8000-123456789abc.c000.gz.parquet"),
          "subset=warc separado e ordenado")
    for ruim in (linhas[0] + "'", linhas[0].replace("2014-10", "2015-14")):
        try:
            ler_paths(gzip.compress(ruim.encode()), "CC-MAIN-2014-10")
            raise AssertionError("linha invalida aceita")
        except ValueError:
            n_ok += 1

    # 3. regex
    tick = ["MXRF11", "HGLG11", "KNRI11"]
    try:
        regex_tickers(["MXRF11", "x'; DROP"])
        raise AssertionError("ticker invalido aceito")
    except ValueError:
        n_ok += 1
    rx_py = regex_tickers_py(tick)
    checa(rx_py.findall("/noticias/mxrf11-e-hglg11/") == ["mxrf11", "hglg11"], "extracao de tickers em Python")
    checa(rx_py.findall("/mxrf110/abcmxrf11/mxrf11b") == [], "ticker so como palavra inteira (Python)")

    # 4. Parquet sintetico: coleta A (esquema novo) e coleta B (sem content_mime_detected)
    def url_reg(u: str, status: int = 200, mime: str | None = "text/html", detect: str | None = None) -> tuple:
        sem = u.split("://", 1)[1]
        host = sem.split("/", 1)[0]
        caminho = "/" + sem.split("/", 1)[1] if "/" in sem else "/"
        return (u, host, host.rsplit(".", 1)[-1], caminho.split("?", 1)[0], status, mime, detect)

    a_rows = [
        url_reg("https://www.fiiexemplo.com.br/noticias/mxrf11-paga-dividendos"),           # ticker: entra
        url_reg("https://www.fiiexemplo.com.br/noticias/mxrf110-codigo"),                   # ticker + digito: nao
        url_reg("https://outro.com.br/abcmxrf11"),                                          # colado a letras: nao
        url_reg("https://outro.com.br/fundos-imobiliarios/x"),                              # termo: entra
        url_reg("https://outro.com/fundos-imobiliarios/x"),                                 # .com: nao
        url_reg("https://outro.com.br/fundos-imobiliarios/404", status=404),                # status: nao
        url_reg("https://outro.com.br/fundos-imobiliarios/a.pdf", mime="application/pdf"),  # mime: nao
        url_reg("https://outro.com.br/fiis/charset", mime="text/html; charset=utf-8"),      # mime com parametro: entra
        url_reg("https://outro.com.br/fiis/detectado", mime="application/octet-stream", detect="text/html"),  # entra
        url_reg("https://www2.portal.com.br/IFIX-fecha-em-alta"),                           # maiusculas, www2: entra
        url_reg("https://portal.com.br/mercado/hglg11?utm=x"),                              # entra (sem query)
        url_reg("https://portal.com.br/esportes/time-x"),                                   # sem termo: nao
    ]
    a_rows += [url_reg(f"https://grande.com.br/fii/n{i}") for i in range(12)]
    a_rows += [url_reg(f"https://pequeno.com.br/fii/n{i}") for i in range(10)]
    b_rows = [r[:6] for r in [url_reg(f"https://grande.com.br/fii/n{i}") for i in range(10, 20)]]   # 2 repetidas
    b_rows += [r[:6] for r in [url_reg(f"https://pequeno.com.br/fii/n{i}") for i in range(10, 19)]]
    b_rows += [r[:6] for r in [url_reg("https://www.fiiexemplo.com.br/noticias/mxrf11-paga-dividendos")]]
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        con = duckdb.connect()
        cols_a = "url VARCHAR, url_host_name VARCHAR, url_host_tld VARCHAR, url_path VARCHAR, fetch_status SMALLINT, " \
                 "content_mime_type VARCHAR, content_mime_detected VARCHAR"
        con.execute(f"CREATE TABLE a ({cols_a})")
        con.executemany("INSERT INTO a VALUES (?, ?, ?, ?, ?, ?, ?)", a_rows)
        con.execute(f"COPY a TO {lit(str(td_p / 'a.parquet'))} (FORMAT PARQUET)")
        con.execute(f"CREATE TABLE b ({cols_a.rsplit(',', 1)[0]})")
        con.executemany("INSERT INTO b VALUES (?, ?, ?, ?, ?, ?)", b_rows)
        con.execute(f"COPY b TO {lit(str(td_p / 'b.parquet'))} (FORMAT PARQUET)")
        con.close()
        con, _ = conectar_duckdb(remoto=False)
        rx_t, rx_k = regex_termos(), regex_tickers(tick)
        df_a, cols_a_lidas = consultar_coleta(con, [str(td_p / "a.parquet")], rx_t, rx_k, rx_py)
        df_b, cols_b_lidas = consultar_coleta(con, [str(td_p / "b.parquet")], rx_t, rx_k, rx_py)
        checa("content_mime_detected" in cols_a_lidas and "content_mime_detected" not in cols_b_lidas,
              "esquemas das duas coletas")
        ua = set(df_a["url"])
        checa("https://www.fiiexemplo.com.br/noticias/mxrf11-paga-dividendos" in ua, "ticker como palavra inteira")
        checa("https://www.fiiexemplo.com.br/noticias/mxrf110-codigo" not in ua, "mxrf110 nao entra")
        checa("https://outro.com.br/abcmxrf11" not in ua, "abcmxrf11 nao entra")
        checa("https://outro.com.br/fundos-imobiliarios/x" in ua, "termo de FII no caminho")
        checa("https://outro.com/fundos-imobiliarios/x" not in ua, "so .br")
        checa("https://outro.com.br/fundos-imobiliarios/404" not in ua, "so status 200")
        checa("https://outro.com.br/fundos-imobiliarios/a.pdf" not in ua, "so HTML")
        checa("https://outro.com.br/fiis/charset" in ua, "mime com charset")
        checa("https://outro.com.br/fiis/detectado" in ua, "mime detectado tem prioridade")
        checa("https://www2.portal.com.br/IFIX-fecha-em-alta" in ua, "IFIX em maiusculas")
        checa("https://portal.com.br/esportes/time-x" not in ua, "sem termo nem ticker")
        checa(set(df_a.loc[df_a["url"].str.contains("IFIX"), "host"]) == {"portal.com.br"}, "www2. removido do host")
        checa(df_a.loc[df_a["url"] == "https://portal.com.br/mercado/hglg11?utm=x", "tickers"].iloc[0] == "HGLG11",
              "tickers extraidos")
        checa(len(df_a) == 6 + 12 + 10, f"linhas da coleta A: {len(df_a)}")

        urls, hosts = agregar({"CC-MAIN-2025-05": df_a, "CC-MAIN-2026-04": df_b})
        hx = hosts.set_index("host")
        checa(hx.loc["grande.com.br", "n_urls"] == 20 and hx.loc["grande.com.br", "passa_corte"] == "sim",
              "corte: 20 URLs entram (repetidas entre coletas contam uma vez)")
        checa(hx.loc["pequeno.com.br", "n_urls"] == 19 and hx.loc["pequeno.com.br", "passa_corte"] == "nao",
              "corte: 19 URLs ficam fora")
        checa(hx.loc["fiiexemplo.com.br", "n_coletas"] == 2 and hx.loc["fiiexemplo.com.br", "n_urls"] == 1,
              "host em duas coletas")
        checa(hx.loc["grande.com.br", "exemplo_1"] == "https://grande.com.br/fii/n0", "exemplos em ordem")
        checa(hosts.iloc[0]["host"] == "grande.com.br", "hosts ordenados por URLs")
        s = sql_para_registro(cols_a_lidas, rx_t)
        checa("coalesce(content_mime_detected, content_mime_type)" in s and "<346 tickers" in s, "SQL do registro")
        con.close()

        # 5. orcamento
        checa(escolher_indices(14, 20) == list(range(14)), "tudo cabe")
        checa(escolher_indices(14, 1) == [13], "so a mais recente")
        checa(escolher_indices(14, 2) == [0, 13], "duas: extremos")
        checa(escolher_indices(14, 3) == [0, 6, 13], "tres: espacadas")
        for n in range(1, 15):
            ix = escolher_indices(14, n)
            checa(len(ix) == n and ix[-1] == 13 and ix == sorted(set(ix)), f"{n} indices distintos com a mais recente")
        cand = [f"CC-MAIN-{2013 + i}-10" for i in range(14)]
        p = planejar(cand, 12 * 10 ** 9)
        checa(p["n_cabem"] == 3 and p["escolhidas"] == [cand[0], cand[6], cand[13]] and
              p["ordem_leitura"] == [cand[13], cand[6], cand[0]], "plano com 12 GB por coleta")
        for ruim in (0, 41 * 10 ** 9):
            try:
                planejar(cand, ruim)
                raise AssertionError("plano invalido aceito")
            except ValueError:
                n_ok += 1
        vazio = pd.DataFrame({"host": [], "url": []})
        gastos = {"c2": 15, "c3": 10}
        regs, res = executar_plano(["c1", "c2", "c3"], 10, 30, lambda c: (vazio, gastos[c], 1.0),
                                   primeira=(vazio, 10, 1.0))
        checa([r["situacao"] for r in regs] == ["lida", "lida", "nao_lida_teto"] and set(res) == {"c1", "c2"},
              "parada pelo teto antes de passar dos 40 GB")

        # 6. sorteio do M2
        lista = ["".join(p) + "11" for p in itertools.product("ABCDEFGH", repeat=4)][:N_TICKERS_U0]
        checa(sortear_m2(lista) == sortear_m2(list(reversed(lista))) and len(sortear_m2(lista)) == 30,
              "sorteio reproduzivel e independente da ordem de entrada")

        # 7. recusa de sobrescrita
        (td_p / "proj").mkdir()
        pub = publicar(td_p / "proj", "saida_m1", {"x.csv": b"a"}, {"v": 1}, NOME_MANIFESTO)
        man = json.loads((pub / NOME_MANIFESTO).read_text(encoding="utf-8"))
        checa(man["outputs_sha256"]["x.csv"] == sha256_bytes(b"a"), "manifesto com sha256")
        try:
            publicar(td_p / "proj", "saida_m1", {"x.csv": b"b"}, {"v": 2}, NOME_MANIFESTO)
            raise AssertionError("sobrescrita aceita")
        except FileExistsError:
            n_ok += 1
        checa((pub / "x.csv").read_bytes() == b"a", "conteudo original intacto")

        # 8. medidor
        pnd = td_p / "net_dev"
        pnd.write_text("Inter-|   Receive\n face |bytes    packets\n    lo: 999 1 0 0 0 0 0 0 999 1 0 0 0 0 0 0\n"
                       "  eth0: 1000 10 0 0 0 0 0 0 50 1 0 0 0 0 0 0\n  eth1: 234 2 0 0 0 0 0 0 5 1 0 0 0 0 0 0\n")
        checa(MedidorRede(str(pnd)).ler() == 1234, "medidor ignora lo")

    real = raiz_projeto / CD01_PADRAO
    if (real / "cd01_manifesto.json").exists() and (real / "cd01_cadastro_fiis.parquet").exists():
        c = ler_tickers_cd01(raiz_projeto, CD01_PADRAO)
        print(f"CD01 real: {len(c['tickers'])} tickers (coluna {c['coluna']})")
        checa(len(c["tickers"]) == N_TICKERS_U0, f"CD01 real com {N_TICKERS_U0} tickers")
        checa(sortear_m2(c["tickers"]) == list(TICKERS_M2), "sorteio do M2 reproduzido com o CD01 real")
    else:
        print("CD01 real nao encontrado nesta raiz (ok fora do projeto)")
    print(f"DuckDB {versao_pacote('duckdb')}; pandas {versao_pacote('pandas')}; Python {platform.python_version()}")
    print(f"SELF-TEST OK: {n_ok} verificacoes")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1], help="raiz do projeto")
    ap.add_argument("--self-test", action="store_true", help="testes offline")
    sub = ap.add_subparsers(dest="comando")
    cs = sub.add_parser("consultar", help="moldura M1 (previa sem --write)")
    cs.add_argument("--cd01", default=CD01_PADRAO)
    cs.add_argument("--output-dir", default=None, help=f"padrao {SAIDA_PADRAO}")
    cs.add_argument("--write", action="store_true", help="le as coletas do plano e publica em pasta nova")
    so = sub.add_parser("sortear-m2", help="reproduz o sorteio dos 30 tickers do M2")
    so.add_argument("--cd01", default=CD01_PADRAO)
    so.add_argument("--cobertura", default=COBERTURA_PADRAO)
    a = ap.parse_args()
    if a.self_test:
        return _self_test(a.root.resolve())
    if a.comando == "consultar":
        return executar_consultar(a)
    if a.comando == "sortear-m2":
        return executar_sortear(a)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
