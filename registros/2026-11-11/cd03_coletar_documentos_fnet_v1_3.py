#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CD03 v1.3 - coletor de documentos FNET (etapa 24a do corpus textual).

Proposta aprovada em 11/11/2026 (PROPOSTA_CD03_coletor_fnet_v1.md, decisoes D1-D4)
e patch v1.1 aprovado na mesma data (PROPOSTA_CD03_v1_1_patch.md):
  - estagio 0: reserva pelo ISIN do demonstrativo MAIS RECENTE, so para FII sem
    CNPJ pelo caminho principal (status RESERVA_ISIN_DEMONSTRATIVO);
  - verificacao de identidade por nomePregao/informacoesAdicionais (diagnostico,
    sem exclusao), na publicacao e na sua pre-visualizacao (cd03_identidade.csv).
Patch v1.2 (PROPOSTA_CD03_v1_2_patch.md):
  - correcao: contagens da tabela de identidade independentes do dtype de texto
    (CNPJ sem documentos + pandas com strings pyarrow fazia int('') falhar);
  - diagnostico de identidade passa a alertar mudanca de nome de pregao entre os
    CNPJs de um mesmo FII, CNPJ sem pregao e CNPJ sem documentos (o codigo do FII
    no pregao fica so informativo: o pregao da B3 e abreviado e raramente o contem).
Patch v1.3 (PROPOSTA_CD03_v1_3_patch.md):
  - estagio 0 detecta CNPJs que informam o MESMO ISIN na CVM no MESMO mes
    (sobreposicao): outro fundo declarando o ISIN do FII (casos KISU11 e TRXF11);
  - registro versionado de decisoes de identidade (config/cd03_decisoes_identidade.csv,
    EXCLUIR/MANTER com motivo e evidencias); par FII x CNPJ em conflito sem decisao
    fica PENDENTE_CONFLITO: metadados coletados, documentos nao atribuidos nem
    baixados, publicacao bloqueada;
  - CNPJ excluido por decisao nao entra no inventario, nos downloads nem na cobertura.
Nao altera nenhum script existente nem o cache do 02c (data/raw/fnet/).

Estagios (--estagio):
  cnpjs       sem rede. ISINs validados do cd01 + informes mensais da CVM em cache
              -> TODOS os pares FII-ISIN-CNPJ (fundo e classe). Somente leitura.
  metadados   rede. Para cada CNPJ, inventario completo do FNET (todas as
              categorias e situacoes), resposta bruta gravada como veio.
  documentos  rede. Originais das categorias textuais aprovadas (D1), todas as
              versoes e situacoes, bytes exatamente como recebidos.
  publicar    sem rede. Monta inventario, downloads, cobertura e manifesto a partir
              da camada bruta e publica pasta NOVA em data/text_corpus/registry/.

Regras gerais:
  - sem --write: apenas pre-visualiza (nenhum arquivo gravado, nenhuma rede);
  - rede somente com --allow-network (metadados e documentos);
  - camada bruta (data/text_corpus/raw/fnet/) e somente acrescida: nada e regravado;
  - publicacao em pasta nova; nunca sobrescreve;
  - available_at = dataEntrega do FNET, lida em America/Sao_Paulo e convertida
    para UTC (D2); dataReferencia e competencia, nunca disponibilidade.

--self-test roda testes offline com servidor simulado em diretorio temporario.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import os
import re
import shutil
import ssl
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional
from zoneinfo import ZoneInfo

import pandas as pd

VERSAO = "CD03_v1_3"
FUSO_FNET = ZoneInfo("America/Sao_Paulo")
BASE_FNET = "https://fnet.bmfbovespa.com.br/fnet/publico/"
URL_BUSCA = BASE_FNET + "pesquisarGerenciadorDocumentosDados"
URL_DOWNLOAD = BASE_FNET + "downloadDocumento?id={id}"
REFERER = BASE_FNET + "abrirGerenciadorDocumentosCVM"
PAGINA = 200            # teto pratico do FNET (02c: l=400 derruba o servidor)
PAUSA_S = 0.5           # D4
TIMEOUT_S = 15          # D4 (experiencia do 02c)
TENTATIVAS = 6          # D4
USER_AGENT = "Mozilla/5.0 (compatible; DoutoradoGilberto-CD03/1.0; pesquisa academica)"
# D1 - categorias com download do original (nomes exatos devolvidos pelo FNET).
CATEGORIAS_DOWNLOAD = frozenset({
    "Relatórios",
    "Fato Relevante",
    "Comunicado ao Mercado",
    "Aviso aos Cotistas",            # nao inclui "Aviso aos Cotistas - Estruturado"
    "Assembleia",
    "Atos de Deliberação do Administrador",
    "Outras Informações",
})
AMOSTRA_PADRAO = "data/text_corpus/registry/pf00_v2/pf00v2_amostra_piloto_aprovada.csv"
CD01_DIR = "data/text_corpus/registry/cd01_v1"
CVM_DIR = "data/raw/cvm"
OKANEBOX_DIR = "data/raw/okanebox"
RE_ISIN = re.compile(r"^BR[A-Z0-9]{9,10}$")
RAW_DIR = "data/text_corpus/raw/fnet"
SAIDA_PADRAO = "data/text_corpus/registry/cd03_v1"
DECISOES_PADRAO = "config/cd03_decisoes_identidade.csv"
COLUNAS_DECISAO = ["FII", "cnpj", "decisao", "motivo", "evidencias", "decidido_em", "aprovado_por"]
ATRIBUIDO, PENDENTE, EXCLUIDO = "ATRIBUIDO", "PENDENTE_CONFLITO", "EXCLUIDO_DECISAO"
LIMITES = [
    "Busca no FNET somente por CNPJ; FII sem CNPJ resolvido fica SEM_CNPJ (sem busca por nome).",
    "CNPJs vem de ISINs validados em proventos (cd01) cruzados com informes mensais da CVM 2016-2026.",
    "Fuso de dataEntrega nao documentado pela B3: premissa America/Sao_Paulo; horario ambiguo/inexistente -> UTC mais tardio.",
    "CNPJ no nome do arquivo e evidencia auxiliar de identidade; divergencia gera alerta, nao descarte.",
    "Reserva (v1.1): FII sem CNPJ pelo caminho principal usa o ISIN do demonstrativo mais recente (regra do 02c).",
    "Identidade (v1.2): alertas de nomePregao (difere entre CNPJs do FII, ausente, varios) sao diagnostico; nao excluem documentos.",
    "nomePregao do FNET parece ser o nome de pregao ATUAL do CNPJ, repetido em todos os documentos; nao e historico.",
    "Categorias fora de D1 ficam apenas no inventario de metadados.",
    "Conflito (v1.3): dois CNPJs informando o mesmo ISIN na CVM no mesmo mes; resolvido so por decisao registrada.",
    "CNPJ excluido por decisao: metadados ja coletados ficam na camada bruta, mas nao sao atribuidos ao FII.",
]


# ----------------------------------------------------------------- utilidades

def agora_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def novo_run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "_" + uuid.uuid4().hex[:6]


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def digitos(s: Any) -> str:
    return re.sub(r"\D", "", "" if s is None else str(s))


def pontuar_cnpj(d: str) -> str:
    return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"


def cnpj_valido(d: str) -> bool:
    return len(d) == 14 and d != "0" * 14


def rel(raiz: Path, p: Path) -> str:
    return str(p.resolve().relative_to(raiz.resolve()))


def escrever_atomico(destino: Path, dados: bytes) -> None:
    """Grava em arquivo temporario no mesmo diretorio e renomeia; nunca sobrescreve."""
    if destino.exists():
        raise FileExistsError(f"Arquivo ja existe (camada bruta nao e regravada): {destino}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.parent / f".{destino.name}.{uuid.uuid4().hex[:8]}.part"
    tmp.write_bytes(dados)
    os.replace(tmp, destino)


def json_bytes(obj: Any) -> bytes:
    return json.dumps(obj, ensure_ascii=False, indent=1, default=str).encode("utf-8")


# ----------------------------------------------------------------- transporte

@dataclass
class Resposta:
    status: int
    headers: dict = field(default_factory=dict)
    corpo: bytes = b""
    url: str = ""


class RedeBloqueada(RuntimeError):
    pass


def transporte_bloqueado(url: str, extra: Optional[dict] = None) -> Resposta:
    raise RedeBloqueada("Acesso a rede bloqueado: use --allow-network")


def transporte_urllib(url: str, extra: Optional[dict] = None) -> Resposta:
    cab = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json, text/javascript, text/html, */*; q=0.01",
        "Accept-Encoding": "gzip",
        # Sem Referer o FNET nao responde (experiencia do 02c).
        "Referer": REFERER,
    }
    if extra:
        cab.update(extra)
    req = urllib.request.Request(url, headers=cab)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S,
                                    context=ssl.create_default_context()) as r:
            corpo = r.read()
            hdr = {k: v for k, v in r.headers.items()}
            if hdr.get("Content-Encoding", "").lower() == "gzip":
                corpo = gzip.decompress(corpo)
            return Resposta(r.status, hdr, corpo, r.geturl())
    except urllib.error.HTTPError as e:
        corpo = e.read() if e.fp else b""
        return Resposta(e.code, dict(e.headers.items()) if e.headers else {}, corpo, url)


def obter(transporte: Callable, url: str, extra: Optional[dict] = None,
          dormir: Callable[[float], None] = time.sleep,
          tentativas: int = TENTATIVAS) -> tuple[Optional[Resposta], list[dict]]:
    """GET com retentativas. Devolve (resposta 200, log) ou (None, log)."""
    log: list[dict] = []
    for t in range(1, tentativas + 1):
        inicio = agora_utc()
        try:
            r = transporte(url, extra)
            log.append({"tentativa": t, "inicio_utc": inicio, "status": r.status})
            if r.status == 200:
                return r, log
            if 400 <= r.status < 500 and r.status not in (408, 429):
                return None, log
        except RedeBloqueada:
            raise
        except Exception as e:  # timeout, conexao interrompida etc.
            log.append({"tentativa": t, "inicio_utc": inicio,
                        "erro": f"{type(e).__name__}: {e}"[:300]})
        if t < tentativas:
            dormir(min(2.0 ** t, 8.0))
    return None, log


# ----------------------------------------------------------------- datas

def converter_entrega(texto: Any) -> tuple[Optional[str], Any, str]:
    """dataEntrega 'dd/mm/aaaa hh:mm[:ss]' em America/Sao_Paulo -> (local ISO, UTC, motivo).

    Horario ambiguo (fim de horario de verao) ou inexistente (inicio) -> UTC mais
    tardio entre as duas leituras possiveis, por conservadorismo.
    """
    s = "" if texto is None else str(texto).strip()
    if not s:
        return None, pd.NaT, "AUSENTE"
    m = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4}) (\d{2}):(\d{2})(?::(\d{2}))?", s)
    if not m:
        return None, pd.NaT, "FORMATO_INVALIDO"
    d, mo, a, h, mi, se = m.groups()
    try:
        base = datetime(int(a), int(mo), int(d), int(h), int(mi), int(se or 0))
    except ValueError:
        return None, pd.NaT, "DATA_INEXISTENTE"
    leituras = [base.replace(tzinfo=FUSO_FNET, fold=f).astimezone(timezone.utc) for f in (0, 1)]
    utc = max(leituras)
    motivo = "OK" if leituras[0] == leituras[1] else "OK_HORARIO_AMBIGUO_UTC_MAIS_TARDIO"
    return base.replace(tzinfo=FUSO_FNET).isoformat(), pd.Timestamp(utc), motivo


def mes_referencia(texto: str) -> str:
    s = (texto or "").strip()
    if re.match(r"^\d{4}-\d{2}", s):
        return s[:7]
    m = re.match(r"^(\d{2})/(\d{2})/(\d{4})", s)
    return f"{m.group(3)}-{m.group(2)}" if m else ""


# ----------------------------------------------------------------- estagio 0

def ler_amostra(raiz: Path, caminho: str) -> list[str]:
    p = raiz / caminho
    if not p.is_file():
        raise FileNotFoundError(f"Amostra ausente: {p}")
    df = pd.read_csv(p, dtype=str)
    fiis = [x.strip().upper() for x in df["FII"].dropna().tolist()]
    if not fiis or len(fiis) != len(set(fiis)):
        raise ValueError("Amostra vazia ou com FII repetido")
    return fiis


def _colunas_cvm(cols: list[str]) -> tuple[list[str], list[str], list[str], list[str]]:
    def n(c: str) -> str:
        c = c.replace("﻿", "").replace("ï»¿", "")   # BOM lido como UTF-8 ou latin-1
        return unicodedata.normalize("NFKD", c).encode("ascii", "ignore").decode().strip().lower()
    isin = [c for c in cols if n(c) == "codigo_isin"]
    cnpjs = [c for c in cols if n(c).startswith("cnpj_fundo")]
    data = [c for c in cols if n(c) == "data_referencia"]
    nome = [c for c in cols if n(c).startswith("nome_fundo")]
    return isin, cnpjs, data, nome


def isin_reserva_demonstrativos(raiz: Path, fiis: list[str]) -> tuple[dict, dict, dict]:
    """ISIN do demonstrativo MAIS RECENTE de cada FII (regra do 02c).

    Fundos que mudaram de nome carregam ISIN antigo nos informes velhos (caso
    ALZC11 no 02c): por isso so o mais recente, e so como reserva.
    """
    reserva: dict[str, tuple[str, str]] = {}
    insumos: dict[str, str] = {}
    avisos: dict[str, str] = {}
    for fii in fiis:
        p = raiz / OKANEBOX_DIR / fii / "01_demonstrativos.json"
        if not p.is_file():
            avisos[fii] = f"{fii}: sem demonstrativos para a reserva ({rel(raiz, p.parent)})"
            continue
        insumos[rel(raiz, p)] = sha256_arquivo(p)
        try:
            dem = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            avisos[fii] = f"{fii}: demonstrativos ilegiveis para a reserva"
            continue
        if not isinstance(dem, dict):
            continue
        for data_ref in sorted(dem, reverse=True):
            info = dem[data_ref]
            isin = (info.get("Codigo_ISIN") or "").strip().upper() if isinstance(info, dict) else ""
            if RE_ISIN.match(isin):
                reserva[fii] = (isin, str(data_ref))
                break
        else:
            avisos[fii] = f"{fii}: nenhum ISIN valido nos demonstrativos"
    return reserva, insumos, avisos


def estagio_cnpjs(raiz: Path, fiis: list[str]) -> tuple[pd.DataFrame, dict, list[str]]:
    """Todos os pares FII-ISIN-CNPJ observados. Sem rede, sem gravacao."""
    assoc_p = raiz / CD01_DIR / "cd01_associacoes_isin.parquet"
    cad_p = raiz / CD01_DIR / "cd01_cadastro_fiis.parquet"
    for p in (assoc_p, cad_p):
        if not p.is_file():
            raise FileNotFoundError(f"Insumo ausente: {p}")
    insumos = {rel(raiz, assoc_p): sha256_arquivo(assoc_p), rel(raiz, cad_p): sha256_arquivo(cad_p)}
    avisos: list[str] = []

    assoc = pd.read_parquet(assoc_p)
    assoc["FII"] = assoc["FII"].astype("string").str.strip().str.upper()
    assoc["ISIN"] = assoc["ISIN"].astype("string").str.strip().str.upper()
    validos = assoc.loc[assoc["FII"].isin(fiis)
                        & pd.to_numeric(assoc["n_proventos_validados"], errors="coerce").fillna(0).gt(0)]
    isin_fiis: dict[str, list[str]] = (validos.groupby("ISIN")["FII"]
                                       .apply(lambda s: sorted(set(s.tolist()))).to_dict())
    reserva, insumos_reserva, avisos_reserva = isin_reserva_demonstrativos(raiz, fiis)
    isins_busca = set(isin_fiis) | {isin for isin, _ in reserva.values()}

    zips = sorted((raiz / CVM_DIR).glob("02a_cvm_inf_mensal_*.zip"))
    if not zips:
        raise FileNotFoundError(f"Informes mensais da CVM ausentes em {raiz / CVM_DIR}")
    acum: dict[tuple[str, str, str], dict] = {}
    for z in zips:
        insumos[rel(raiz, z)] = sha256_arquivo(z)
        with zipfile.ZipFile(z) as zf:
            nome = next((n for n in zf.namelist() if "geral" in n.lower()), None)
            if nome is None:
                avisos.append(f"{z.name}: arquivo 'geral' nao encontrado")
                continue
            with zf.open(nome) as f:
                leitor = csv.DictReader(io.TextIOWrapper(f, encoding="latin-1"), delimiter=";")
                c_isin, c_cnpjs, c_data, c_nome = _colunas_cvm(list(leitor.fieldnames or []))
                if not c_isin or not c_cnpjs:
                    avisos.append(f"{z.name}: colunas ISIN/CNPJ nao encontradas")
                    continue
                for linha in leitor:
                    isin = (linha.get(c_isin[0]) or "").strip().upper()
                    if isin not in isins_busca:
                        continue
                    mes = mes_referencia(linha.get(c_data[0]) or "") if c_data else ""
                    nm = (linha.get(c_nome[0]) or "").strip() if c_nome else ""
                    for col in c_cnpjs:
                        d = digitos(linha.get(col))
                        if not cnpj_valido(d):
                            continue
                        reg = acum.setdefault((isin, d, col), {"meses": set(), "nomes": set(), "arquivos": set()})
                        if mes:
                            reg["meses"].add(mes)
                        if nm:
                            reg["nomes"].add(nm)
                        reg["arquivos"].add(z.name)

    def linha_cvm(fii: str, isin: str, d: str, col: str, reg: dict, origem: str,
                  status: str, isin_fonte: str) -> dict:
        meses = sorted(reg["meses"])
        return {
            "FII": fii, "ISIN": isin, "cnpj": pontuar_cnpj(d), "cnpj_digitos": d,
            "origem": f"{origem}:{col}", "isin_fonte": isin_fonte,
            "primeiro_mes": meses[0] if meses else None, "ultimo_mes": meses[-1] if meses else None,
            "n_meses": len(meses), "nomes_cvm": json.dumps(sorted(reg["nomes"]), ensure_ascii=False),
            "arquivos_cvm": ";".join(sorted(reg["arquivos"])), "status": status,
            "cnpjs_sobrepostos": "", "sobreposicao_isin": "",
        }

    linhas = []
    for (isin, d, col), reg in sorted(acum.items()):
        for fii in isin_fiis.get(isin, []):
            linhas.append(linha_cvm(fii, isin, d, col, reg, "cvm_inf_mensal",
                                    "CVM_ISIN_VALIDADO", "proventos_validados_cd01"))
    cad = pd.read_parquet(cad_p)
    cad["FII"] = cad["FII"].astype("string").str.strip().str.upper()
    for _, r in cad.loc[cad["FII"].isin(fiis)].iterrows():
        for col in ("cnpj_fundo", "cnpj_classe"):
            d = digitos(r.get(col)) if col in cad.columns and pd.notna(r.get(col)) else ""
            if cnpj_valido(d):
                linhas.append({
                    "FII": r["FII"], "ISIN": None, "cnpj": pontuar_cnpj(d), "cnpj_digitos": d,
                    "origem": f"cd01:{col}", "isin_fonte": None,
                    "primeiro_mes": None, "ultimo_mes": None, "n_meses": 0,
                    "nomes_cvm": "[]", "arquivos_cvm": "",
                    "status": str(r.get("status_identidade") or "INFORMADO"),
                    "cnpjs_sobrepostos": "", "sobreposicao_isin": "",
                })
    # v1.1 - reserva: so para FII ainda sem CNPJ pelo caminho principal.
    resolvidos = {x["FII"] for x in linhas}
    for fii in sorted(set(fiis) - resolvidos):
        if fii not in reserva:
            continue
        isin_r, data_ref = reserva[fii]
        usados = [(k, reg) for k, reg in sorted(acum.items()) if k[0] == isin_r]
        for (isin, d, col), reg in usados:
            linhas.append(linha_cvm(fii, isin, d, col, reg, "cvm_inf_mensal_via_demonstrativo",
                                    "RESERVA_ISIN_DEMONSTRATIVO", f"demonstrativo_mais_recente:{data_ref}"))
        if usados:
            insumos.update({k: v for k, v in insumos_reserva.items() if f"/{fii}/" in k})
            avisos.append(f"{fii}: CNPJ obtido pela reserva (ISIN {isin_r} do demonstrativo de {data_ref})")
        else:
            avisos.append(f"{fii}: ISIN de reserva {isin_r} nao encontrado na CVM")
    # v1.3 - sobreposicao: outro CNPJ informa o mesmo ISIN do FII na CVM no mesmo mes.
    meses_par: dict[tuple[str, str], set[str]] = {}
    for (isin, d, _col), reg in acum.items():
        meses_par.setdefault((isin, d), set()).update(reg["meses"])
    for ln in linhas:
        if not ln["origem"].startswith("cvm_inf_mensal"):
            continue
        outros = sorted({o["cnpj_digitos"] for o in linhas
                         if o["FII"] == ln["FII"] and o["ISIN"] == ln["ISIN"]
                         and o["origem"].startswith("cvm_inf_mensal") and o["cnpj_digitos"] != ln["cnpj_digitos"]})
        sobre, descr = [], []
        for d2 in outros:
            comum = sorted(meses_par.get((ln["ISIN"], ln["cnpj_digitos"]), set())
                           & meses_par.get((ln["ISIN"], d2), set()))
            if comum:
                sobre.append(pontuar_cnpj(d2))
                descr.append(f"{pontuar_cnpj(d2)}: {len(comum)} meses ({comum[0]} a {comum[-1]})")
        ln["cnpjs_sobrepostos"] = ";".join(sobre)
        ln["sobreposicao_isin"] = "; ".join(descr)
    df = pd.DataFrame(linhas, columns=[
        "FII", "ISIN", "cnpj", "cnpj_digitos", "origem", "isin_fonte", "primeiro_mes", "ultimo_mes",
        "n_meses", "nomes_cvm", "arquivos_cvm", "status", "cnpjs_sobrepostos", "sobreposicao_isin"])
    sem = sorted(set(fiis) - set(df["FII"]))
    for f in sem:
        if f in avisos_reserva:
            avisos.append(avisos_reserva[f])
    if sem:
        df = pd.concat([df, pd.DataFrame([{"FII": f, "status": "SEM_CNPJ"} for f in sem])],
                       ignore_index=True)
    sem_isin = sorted(set(fiis) - set(validos["FII"]))
    if sem_isin:
        avisos.append("FIIs sem ISIN validado no cd01: " + ", ".join(sem_isin))
    return df.sort_values(["FII", "cnpj", "origem"], na_position="last").reset_index(drop=True), insumos, avisos


def cnpj_para_fiis(df0: pd.DataFrame, situacoes: Optional[tuple[str, ...]] = None) -> dict[str, list[str]]:
    ok = df0.dropna(subset=["cnpj"])
    if situacoes is not None and "situacao_atribuicao" in ok.columns:
        ok = ok.loc[ok["situacao_atribuicao"].isin(list(situacoes))]
    return {str(c): sorted({str(f) for f in g["FII"].tolist()}) for c, g in ok.groupby("cnpj")}


def ler_decisoes(raiz: Path, caminho: str) -> tuple[list[dict], dict, list[str]]:
    """v1.3 - registro de decisoes de identidade (CSV UTF-8, uma linha por par FII x CNPJ)."""
    p = raiz / caminho
    if not p.is_file():
        return [], {}, [f"sem registro de decisoes de identidade ({caminho})"]
    with p.open(encoding="utf-8-sig", newline="") as f:
        leitor = csv.DictReader(f)
        faltam = [c for c in COLUNAS_DECISAO if c not in (leitor.fieldnames or [])]
        if faltam:
            raise ValueError(f"{caminho}: colunas ausentes {faltam}")
        brutas = list(leitor)
    decisoes, vistos = [], set()
    for n, r in enumerate(brutas, 2):
        r = {c: (r.get(c) or "").strip() for c in COLUNAS_DECISAO}
        r["FII"] = r["FII"].upper()
        r["decisao"] = r["decisao"].upper()
        d = digitos(r["cnpj"])
        if not cnpj_valido(d):
            raise ValueError(f"{caminho}, linha {n}: CNPJ invalido '{r['cnpj']}'")
        r["cnpj"] = pontuar_cnpj(d)
        if r["decisao"] not in ("EXCLUIR", "MANTER"):
            raise ValueError(f"{caminho}, linha {n}: decisao deve ser EXCLUIR ou MANTER")
        for c in ("FII", "motivo", "evidencias", "aprovado_por"):
            if not r[c]:
                raise ValueError(f"{caminho}, linha {n}: campo '{c}' vazio")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["decidido_em"]):
            raise ValueError(f"{caminho}, linha {n}: decidido_em deve ser AAAA-MM-DD")
        if (r["FII"], r["cnpj"]) in vistos:
            raise ValueError(f"{caminho}, linha {n}: par repetido {r['FII']} {r['cnpj']}")
        vistos.add((r["FII"], r["cnpj"]))
        decisoes.append(r)
    return decisoes, {rel(raiz, p): sha256_arquivo(p)}, []


def aplicar_decisoes(df0: pd.DataFrame, decisoes: list[dict]) -> tuple[pd.DataFrame, list[str]]:
    """v1.3 - situacao de atribuicao por par FII x CNPJ.

    EXCLUIR -> EXCLUIDO_DECISAO; MANTER -> ATRIBUIDO; sem decisao: PENDENTE_CONFLITO se
    algum CNPJ sobreposto (mesmo ISIN, mesmo mes) do FII nao foi excluido, senao ATRIBUIDO.
    """
    dec = {(r["FII"], r["cnpj"]): r["decisao"] for r in decisoes}
    excluidos = {k for k, v in dec.items() if v == "EXCLUIR"}
    df0 = df0.copy()
    fiis = [str(x) for x in df0["FII"].tolist()]
    cnpjs = ["" if pd.isna(c) else str(c) for c in df0["cnpj"].tolist()]
    sobre = ["" if pd.isna(x) else str(x) for x in df0["cnpjs_sobrepostos"].tolist()]
    sobre_par: dict[tuple[str, str], set[str]] = {}
    for f, c, so in zip(fiis, cnpjs, sobre):
        if c:
            sobre_par.setdefault((f, c), set()).update(x for x in so.split(";") if x)
    situacao, decisao = [], []
    for f, c in zip(fiis, cnpjs):
        d = dec.get((f, c), "") if c else ""
        decisao.append(d)
        if not c:
            situacao.append("SEM_CNPJ")
        elif d == "EXCLUIR":
            situacao.append(EXCLUIDO)
        elif d == "MANTER":
            situacao.append(ATRIBUIDO)
        elif any((f, c2) not in excluidos for c2 in sobre_par.get((f, c), set())):
            situacao.append(PENDENTE)
        else:
            situacao.append(ATRIBUIDO)
    df0["decisao_identidade"] = decisao
    df0["situacao_atribuicao"] = situacao
    pares = {(f, c) for f, c in zip(fiis, cnpjs) if c}
    avisos = [f"decisao sem par correspondente no estagio 0: {f} {c}" for f, c in sorted(set(dec) - pares)]
    return df0, avisos


# ----------------------------------------------------------------- estagio 1

def pasta_metadados(raiz: Path, cnpj: str) -> Path:
    return raiz / RAW_DIR / "metadados" / digitos(cnpj)


def ultima_coleta_completa(raiz: Path, cnpj: str) -> Optional[Path]:
    base = pasta_metadados(raiz, cnpj)
    if not base.is_dir():
        return None
    runs = sorted(p for p in base.iterdir()
                  if p.is_dir() and not p.name.startswith(".")
                  and not p.name.endswith("_INCOMPLETO") and (p / "requisicoes.json").is_file())
    return runs[-1] if runs else None


def coletar_metadados(raiz: Path, cnpj: str, transporte: Callable, run_id: str,
                      dormir: Callable[[float], None] = time.sleep) -> tuple[Path, dict]:
    base = pasta_metadados(raiz, cnpj)
    base.mkdir(parents=True, exist_ok=True)
    tmp = base / f".tmp_{run_id}"
    tmp.mkdir()
    requisicoes: list[dict] = []
    offset, total, pagina, ok = 0, None, 0, True
    while True:
        params = {"d": str(pagina), "s": str(offset), "l": str(PAGINA),
                  "tipoFundo": "1", "cnpjFundo": cnpj}
        url = URL_BUSCA + "?" + urllib.parse.urlencode(params)
        r, log = obter(transporte, url, {"X-Requested-With": "XMLHttpRequest"}, dormir=dormir)
        reg: dict[str, Any] = {"pagina": pagina, "url": url, "params": params, "tentativas": log}
        requisicoes.append(reg)
        if r is None:
            ok = False
            reg["resultado"] = "FALHA"
            break
        arq = tmp / f"pagina_{pagina:05d}.json"
        arq.write_bytes(r.corpo)
        reg.update({"resultado": "OK", "status": r.status, "headers": r.headers,
                    "bytes": len(r.corpo), "sha256": sha256_bytes(r.corpo),
                    "arquivo": arq.name, "coletado_utc": agora_utc()})
        try:
            j = json.loads(r.corpo.decode("utf-8"))
        except Exception:
            ok = False
            reg["resultado"] = "JSON_INVALIDO"
            break
        if total is None:
            total = int(j.get("recordsTotal") or 0)
        lote = j.get("data") or []
        offset += len(lote)
        pagina += 1
        if not lote or offset >= total:
            break
        dormir(PAUSA_S)
    completo = bool(ok and total is not None and offset >= total)
    resumo = {"versao": VERSAO, "cnpj": cnpj, "run_id": run_id, "recordsTotal": total,
              "registros_recebidos": offset, "completo": completo, "requisicoes": requisicoes}
    (tmp / "requisicoes.json").write_bytes(json_bytes(resumo))
    destino = base / (run_id if completo else f"{run_id}_INCOMPLETO")
    os.rename(tmp, destino)
    return destino, resumo


# ----------------------------------------------------------------- inventario

CAMPOS_FNET = [
    "categoriaDocumento", "tipoDocumento", "especieDocumento", "status", "descricaoStatus",
    "situacaoDocumento", "versao", "modalidade", "descricaoModalidade", "fundoOuClasse",
    "nomePregao", "descricaoFundo", "informacoesAdicionais", "dataEntrega", "dataReferencia",
    "formatoDataReferencia",
]


def montar_inventario(raiz: Path, cnpj_fiis: dict[str, list[str]]) -> tuple[pd.DataFrame, dict]:
    ocorr: dict[int, list[dict]] = {}
    fontes: dict[str, Any] = {}
    for cnpj, fiis in sorted(cnpj_fiis.items()):
        run = ultima_coleta_completa(raiz, cnpj)
        if run is None:
            fontes[cnpj] = None
            continue
        req_p = run / "requisicoes.json"
        fontes[cnpj] = {"coleta": rel(raiz, run), "requisicoes_sha256": sha256_arquivo(req_p),
                        "paginas": {}}
        for arq in sorted(run.glob("pagina_*.json")):
            fontes[cnpj]["paginas"][arq.name] = sha256_arquivo(arq)
            j = json.loads(arq.read_bytes().decode("utf-8"))
            for reg in j.get("data") or []:
                ocorr.setdefault(int(reg["id"]), []).append(
                    {"cnpj": cnpj, "fiis": fiis, "pagina": rel(raiz, arq), "registro": reg})
    linhas = []
    for doc_id, grupo in sorted(ocorr.items()):
        regs = [g["registro"] for g in grupo]
        canon = json.dumps(regs[0], sort_keys=True, ensure_ascii=False)
        divergente = any(json.dumps(r, sort_keys=True, ensure_ascii=False) != canon for r in regs[1:])
        r = regs[0]
        local, utc, motivo = converter_entrega(r.get("dataEntrega"))
        linha = {"id": doc_id}
        for c in CAMPOS_FNET:
            v = r.get(c)
            linha[c] = None if v is None else str(v).strip()
        linha.update({
            "data_entrega_local": local, "available_at": utc, "motivo_data_entrega": motivo,
            "cnpjs_consultados": ";".join(sorted({g["cnpj"] for g in grupo})),
            "fiis": ";".join(sorted({f for g in grupo for f in g["fiis"]})),
            "n_ocorrencias": len(grupo), "divergencia_metadados": divergente,
            "categoria_com_download": (linha["categoriaDocumento"] or "") in CATEGORIAS_DOWNLOAD,
            "paginas_origem": ";".join(sorted({g["pagina"] for g in grupo})),
            "registro_bruto_json": canon,
        })
        linhas.append(linha)
    cols = ["id"] + CAMPOS_FNET + ["data_entrega_local", "available_at", "motivo_data_entrega",
                                   "cnpjs_consultados", "fiis", "n_ocorrencias",
                                   "divergencia_metadados", "categoria_com_download",
                                   "paginas_origem", "registro_bruto_json"]
    df = pd.DataFrame(linhas, columns=cols)
    df["available_at"] = pd.to_datetime(df["available_at"], utc=True)
    return df, fontes


# ----------------------------------------------------------------- estagio 2

def pasta_documento(raiz: Path, doc_id: int) -> Path:
    return raiz / RAW_DIR / "documentos" / str(int(doc_id))


def meta_documento(raiz: Path, doc_id: int) -> Optional[dict]:
    """Metadados de um download concluido; confere o hash do arquivo gravado."""
    p = pasta_documento(raiz, doc_id) / f"{int(doc_id)}.meta.json"
    if not p.is_file():
        return None
    m = json.loads(p.read_text(encoding="utf-8"))
    arq = pasta_documento(raiz, doc_id) / m["arquivo"]
    if not arq.is_file() or sha256_arquivo(arq) != m["sha256"]:
        raise RuntimeError(f"Original do documento {doc_id} ausente ou alterado: {arq}")
    return m


def nome_do_anexo(content_disposition: str) -> str:
    m = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";]+)"?', content_disposition or "", re.I)
    return Path(urllib.parse.unquote(m.group(1))).name.strip() if m else ""


def extensao(nome: str, content_type: str) -> str:
    suf = Path(nome).suffix.lower().lstrip(".")
    if re.fullmatch(r"[a-z0-9]{1,5}", suf or ""):
        return suf
    ct = (content_type or "").split(";")[0].strip().lower()
    return {"application/pdf": "pdf", "text/html": "html", "application/xml": "xml",
            "text/xml": "xml", "application/zip": "zip", "application/msword": "doc",
            "text/plain": "txt"}.get(ct, "bin")


def cnpj_do_nome(nome: str) -> Optional[str]:
    m = re.match(r"^(\d{14})(?!\d)", nome or "")
    return m.group(1) if m else None


def baixar_documento(raiz: Path, doc_id: int, cnpjs_esperados: list[str], transporte: Callable,
                     run_id: str, dormir: Callable[[float], None] = time.sleep) -> dict:
    url = URL_DOWNLOAD.format(id=int(doc_id))
    pasta = pasta_documento(raiz, doc_id)
    r, log = obter(transporte, url, None, dormir=dormir)
    if r is None:
        escrever_atomico(pasta / "tentativas" / f"{run_id}.json",
                         json_bytes({"id": int(doc_id), "url": url, "tentativas": log,
                                     "resultado": "FALHA", "registrado_utc": agora_utc()}))
        return {"id": int(doc_id), "status_download": "FALHA"}
    nome = nome_do_anexo(r.headers.get("Content-Disposition", ""))
    ext = extensao(nome, r.headers.get("Content-Type", ""))
    h = sha256_bytes(r.corpo)
    arquivo = f"{h}.{ext}"
    if not (pasta / arquivo).exists():
        escrever_atomico(pasta / arquivo, r.corpo)
    cnpj_arq = cnpj_do_nome(nome)
    esperados = {digitos(c) for c in cnpjs_esperados}
    confere = None if cnpj_arq is None else (cnpj_arq in esperados)
    meta = {
        "versao": VERSAO, "id": int(doc_id), "url": url, "status_http": r.status,
        "content_type": r.headers.get("Content-Type", ""), "nome_arquivo_informado": nome,
        "arquivo": arquivo, "bytes": len(r.corpo), "sha256": h, "coletado_utc": agora_utc(),
        "run_id": run_id, "tentativas": log, "cnpj_nome_arquivo": cnpj_arq,
        "cnpjs_consultados": sorted(esperados), "cnpj_confere": confere,
        "alerta_identidade": confere is False,
        "headers": r.headers,
    }
    # O .meta.json e gravado por ultimo: sua existencia marca o download como concluido.
    escrever_atomico(pasta / f"{int(doc_id)}.meta.json", json_bytes(meta))
    return {"id": int(doc_id), "status_download": "OK", "alerta_identidade": confere is False}


def tabela_downloads(raiz: Path, inv: pd.DataFrame) -> pd.DataFrame:
    linhas = []
    for _, r in inv.loc[inv["categoria_com_download"]].iterrows():
        m = meta_documento(raiz, r["id"])
        if m is not None:
            caminho = pasta_documento(raiz, r["id"]) / m["arquivo"]
            linhas.append({
                "id": int(r["id"]), "status_download": "OK", "arquivo": rel(raiz, caminho),
                "sha256": m["sha256"], "bytes": m["bytes"], "content_type": m["content_type"],
                "nome_arquivo_informado": m["nome_arquivo_informado"],
                "coletado_utc": m["coletado_utc"], "cnpj_nome_arquivo": m["cnpj_nome_arquivo"],
                "cnpj_confere": m["cnpj_confere"], "alerta_identidade": m["alerta_identidade"],
            })
        else:
            tent = pasta_documento(raiz, r["id"]) / "tentativas"
            n_falhas = len(list(tent.glob("*.json"))) if tent.is_dir() else 0
            linhas.append({"id": int(r["id"]),
                           "status_download": "FALHA" if n_falhas else "PENDENTE",
                           "n_falhas": n_falhas})
    cols = ["id", "status_download", "arquivo", "sha256", "bytes", "content_type",
            "nome_arquivo_informado", "coletado_utc", "cnpj_nome_arquivo", "cnpj_confere",
            "alerta_identidade", "n_falhas"]
    df = pd.DataFrame(linhas)
    for c in cols:
        if c not in df.columns:
            df[c] = None
    return df[cols]


def tabela_cobertura(inv: pd.DataFrame, dl: pd.DataFrame) -> pd.DataFrame:
    if inv.empty:
        return pd.DataFrame(columns=["FII", "ano", "categoriaDocumento", "status",
                                     "n_documentos", "n_com_download", "n_baixados"])
    x = inv.assign(FII=inv["fiis"].str.split(";")).explode("FII")
    x["ano"] = x["available_at"].dt.tz_convert(FUSO_FNET).dt.year.astype("Int64")
    ok = set(dl.loc[dl["status_download"].eq("OK"), "id"]) if not dl.empty else set()
    x["baixado"] = x["id"].isin(ok)
    g = (x.groupby(["FII", "ano", "categoriaDocumento", "status"], dropna=False)
         .agg(n_documentos=("id", "nunique"),
              n_com_download=("categoria_com_download", "sum"),
              n_baixados=("baixado", "sum"))
         .reset_index())
    return g.sort_values(["FII", "ano", "categoriaDocumento", "status"]).reset_index(drop=True)


def _textos(serie: pd.Series) -> list[str]:
    """Valores como str do Python, '' para ausente: independe do dtype (object, str, pyarrow)."""
    return ["" if pd.isna(v) else str(v).strip() for v in serie.tolist()]


def _mais_frequentes(valores: list[str], n: int = 3) -> str:
    c: dict[str, int] = {}
    for v in valores:
        if v:
            c[v] = c.get(v, 0) + 1
    top = sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[:n]
    return json.dumps(dict(top), ensure_ascii=False)


def _dominante(valores: list[str]) -> str:
    top = json.loads(_mais_frequentes(valores, 1))
    return next(iter(top), "")


def _iso(ts: Any) -> Optional[str]:
    return None if ts is None or pd.isna(ts) else pd.Timestamp(ts).isoformat()


def tabela_identidade(inv: pd.DataFrame, df0: pd.DataFrame) -> pd.DataFrame:
    """v1.2 - por FII x CNPJ: nome de pregao e denominacao informados pelo FNET.

    Alertas (diagnostico; nenhum documento e excluido):
      SEM_DOCUMENTOS             CNPJ sem nenhum documento no inventario;
      SEM_PREGAO                 nenhum documento do CNPJ traz nomePregao;
      VARIOS_PREGOES             mais de um nomePregao no mesmo CNPJ;
      PREGAO_DIFERE_ENTRE_CNPJS  o pregao dominante deste CNPJ nao aparece como
                                 dominante em outro CNPJ do mesmo FII.
    O codigo do FII no pregao/informacoesAdicionais (n_com_codigo) fica informativo.
    """
    cols = ["FII", "cnpj", "codigo", "n_documentos", "n_com_pregao", "n_pregoes_distintos",
            "pregao_dominante", "pregoes_mais_frequentes", "fundo_dominante", "fundos_mais_frequentes",
            "n_com_codigo", "prop_com_codigo", "primeira_entrega_utc", "ultima_entrega_utc",
            "alerta_pregao"]
    pares = df0.dropna(subset=["cnpj"])[["FII", "cnpj"]].drop_duplicates()
    if inv.empty or pares.empty:
        return pd.DataFrame(columns=cols)
    x = inv.assign(cnpj=inv["cnpjs_consultados"].str.split(";")).explode("cnpj")
    linhas = []
    for fii, cnpj in sorted((str(f), str(c)) for f, c in pares.itertuples(index=False)):
        g = x.loc[x["cnpj"].eq(cnpj)]
        codigo = re.sub(r"\d+$", "", fii)
        padrao = re.compile(rf"(?<![A-Z0-9]){re.escape(codigo)}(?:\d{{1,2}})?(?![A-Z0-9])")
        pregoes = _textos(g["nomePregao"])
        infos = _textos(g["informacoesAdicionais"])
        fundos = _textos(g["descricaoFundo"]) if "descricaoFundo" in g.columns else [""] * len(g)
        textos = [f"{p} {i}".strip().upper() for p, i in zip(pregoes, infos)]
        n_texto = sum(1 for t in textos if t)
        n_codigo = sum(1 for t in textos if padrao.search(t))
        datas = g["available_at"].dropna()
        linhas.append({
            "FII": fii, "cnpj": cnpj, "codigo": codigo, "n_documentos": len(g),
            "n_com_pregao": sum(1 for p in pregoes if p),
            "n_pregoes_distintos": len({p for p in pregoes if p}),
            "pregao_dominante": _dominante(pregoes),
            "pregoes_mais_frequentes": _mais_frequentes(pregoes),
            "fundo_dominante": _dominante(fundos),
            "fundos_mais_frequentes": _mais_frequentes(fundos),
            "n_com_codigo": n_codigo,
            "prop_com_codigo": (n_codigo / n_texto) if n_texto else None,
            "primeira_entrega_utc": _iso(datas.min()) if len(datas) else None,
            "ultima_entrega_utc": _iso(datas.max()) if len(datas) else None,
        })
    for ln in linhas:
        alertas = []
        if ln["n_documentos"] == 0:
            alertas.append("SEM_DOCUMENTOS")
        elif not ln["pregao_dominante"]:
            alertas.append("SEM_PREGAO")
        if ln["n_pregoes_distintos"] > 1:
            alertas.append("VARIOS_PREGOES")
        outros = {o["pregao_dominante"] for o in linhas
                  if o["FII"] == ln["FII"] and o["cnpj"] != ln["cnpj"] and o["pregao_dominante"]}
        if ln["pregao_dominante"] and outros and ln["pregao_dominante"] not in outros:
            alertas.append("PREGAO_DIFERE_ENTRE_CNPJS")
        ln["alerta_pregao"] = ";".join(alertas)
    return pd.DataFrame(linhas, columns=cols)


# ----------------------------------------------------------------- publicacao

def publicar(raiz: Path, destino_rel: str, tabelas: dict[str, pd.DataFrame], manifesto: dict) -> Path:
    destino = (raiz / destino_rel).resolve()
    if not destino.is_relative_to(raiz.resolve()):
        raise ValueError("Destino fora da raiz do projeto")
    if destino.exists():
        raise FileExistsError(f"Saida existente, sem sobrescrita: {destino}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=".cd03_tmp_", dir=destino.parent))
    try:
        for nome, df in tabelas.items():
            if nome.endswith(".csv"):
                df.to_csv(tmp / nome, index=False, encoding="utf-8")
            else:
                df.to_parquet(tmp / nome, index=False)
        manifesto = dict(manifesto)
        manifesto["outputs_sha256"] = {p.name: sha256_arquivo(p) for p in sorted(tmp.iterdir())}
        (tmp / "cd03_manifesto.json").write_bytes(json_bytes(manifesto))
        os.rename(tmp, destino)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    return destino


# ----------------------------------------------------------------- execucao

def resumo_cnpjs(df0: pd.DataFrame) -> None:
    print("--- Pares FII-ISIN-CNPJ ---")
    cols = ["FII", "ISIN", "cnpj", "origem", "primeiro_mes", "ultimo_mes", "n_meses", "status",
            "situacao_atribuicao"]
    print(df0[cols].to_string(index=False))
    conf = df0.loc[df0["sobreposicao_isin"].fillna("").ne(""),
                   ["FII", "cnpj", "situacao_atribuicao", "sobreposicao_isin"]].drop_duplicates()
    if len(conf):
        print("\n--- Sobreposicao de ISIN na CVM (mesmo ISIN, mesmo mes, CNPJs distintos) ---")
        print(conf.to_string(index=False))
    por = df0.dropna(subset=["cnpj"]).groupby("FII")["cnpj"].nunique()
    print("\nCNPJs distintos por FII:", por.to_dict())
    print("FIIs SEM_CNPJ:", sorted(df0.loc[df0["status"].eq("SEM_CNPJ"), "FII"]))


def executar(a: argparse.Namespace, transporte: Optional[Callable] = None,
             dormir: Callable[[float], None] = time.sleep) -> int:
    raiz = a.root.resolve()
    fiis = ler_amostra(raiz, a.amostra)
    df0, insumos, avisos = estagio_cnpjs(raiz, fiis)
    insumos[a.amostra] = sha256_arquivo(raiz / a.amostra)
    caminho_dec = getattr(a, "decisoes", DECISOES_PADRAO)
    decisoes, ins_dec, av_dec = ler_decisoes(raiz, caminho_dec)
    insumos.update(ins_dec)
    df0, av_ap = aplicar_decisoes(df0, decisoes)
    avisos = avisos + av_dec + av_ap
    mapa = cnpj_para_fiis(df0, (ATRIBUIDO,))                    # inventario, downloads, publicacao
    mapa_coleta = cnpj_para_fiis(df0, (ATRIBUIDO, PENDENTE))    # metadados e diagnostico
    sit = df0.dropna(subset=["cnpj"]).drop_duplicates(["FII", "cnpj"])["situacao_atribuicao"].tolist()
    n_pend, n_excl = sit.count(PENDENTE), sit.count(EXCLUIDO)
    if transporte is None:
        transporte = transporte_urllib if a.allow_network else transporte_bloqueado
    print(f"=== {VERSAO} | estagio {a.estagio} | FIIs: {len(fiis)} | CNPJs atribuidos: {len(mapa)} "
          f"| pares em conflito pendente: {n_pend} | pares excluidos por decisao: {n_excl} ===")
    for av in avisos:
        print("AVISO:", av)
    if n_pend:
        print("AVISO: pares em conflito sem decisao (documentos nao atribuidos nem baixados):",
              sorted(f"{f} {c}" for f, c, s_ in zip(df0["FII"].tolist(), df0["cnpj"].tolist(),
                                                     df0["situacao_atribuicao"].tolist()) if s_ == PENDENTE))

    if a.estagio == "cnpjs":
        resumo_cnpjs(df0)
        print("\nEstagio sem gravacao. Nenhum arquivo foi gravado.")
        return 0

    if a.estagio == "metadados":
        pendentes = [c for c in sorted(mapa_coleta) if a.recoletar or ultima_coleta_completa(raiz, c) is None]
        print(f"CNPJs a consultar: {len(pendentes)} de {len(mapa_coleta)} "
              f"({len(mapa_coleta) - len(pendentes)} ja com coleta completa)")
        if not a.write:
            print("PRE-VISUALIZACAO: nenhuma requisicao feita. Use --write --allow-network.")
            return 0
        if not a.allow_network and transporte is transporte_bloqueado:
            print("ERRO: --write neste estagio exige --allow-network.")
            return 2
        run_id = novo_run_id()
        for i, cnpj in enumerate(pendentes, 1):
            destino, res = coletar_metadados(raiz, cnpj, transporte, run_id, dormir)
            print(f"[{i}/{len(pendentes)}] {cnpj} ({','.join(mapa_coleta[cnpj])}): "
                  f"{res['registros_recebidos']}/{res['recordsTotal']} "
                  f"{'COMPLETO' if res['completo'] else 'INCOMPLETO'} -> {rel(raiz, destino)}")
            dormir(PAUSA_S)
        inv, _ = montar_inventario(raiz, mapa)
        print(f"\nInventario atual: {len(inv)} documentos distintos; "
              f"{int(inv['categoria_com_download'].sum())} em categorias com download (D1).")
        print(inv.groupby(["categoriaDocumento", "status"]).size().to_string())
        return 0

    inv, fontes = montar_inventario(raiz, mapa)
    sem_coleta = sorted(c for c, f in fontes.items() if f is None)

    if a.estagio == "documentos":
        if n_pend:
            print("AVISO: documentos de pares em conflito pendente nao entram nesta lista.")
        alvo = inv.loc[inv["categoria_com_download"]]
        faltam = [int(i) for i in alvo["id"] if meta_documento(raiz, i) is None]
        pend = faltam if a.limite_docs is None else faltam[: a.limite_docs]
        print(f"Documentos em categorias D1: {len(alvo)} | ja baixados: {len(alvo) - len(faltam)} "
              f"| faltam: {len(faltam)} | a baixar nesta execucao: {len(pend)}")
        if sem_coleta:
            print("AVISO: CNPJs sem coleta de metadados completa:", sem_coleta)
        if not a.write:
            print("PRE-VISUALIZACAO: nenhum download feito. Use --write --allow-network.")
            return 0
        if not a.allow_network and transporte is transporte_bloqueado:
            print("ERRO: --write neste estagio exige --allow-network.")
            return 2
        run_id = novo_run_id()
        cnpjs_por_id = inv.set_index("id")["cnpjs_consultados"].to_dict()
        n_ok = n_falha = n_alerta = 0
        for k, doc_id in enumerate(pend, 1):
            res = baixar_documento(raiz, doc_id, cnpjs_por_id[doc_id].split(";"), transporte, run_id, dormir)
            if res["status_download"] == "OK":
                n_ok += 1
                n_alerta += int(res.get("alerta_identidade", False))
            else:
                n_falha += 1
            if k % 25 == 0 or k == len(pend):
                print(f"  [{k}/{len(pend)}] ok={n_ok} falha={n_falha} alerta_identidade={n_alerta}")
            dormir(PAUSA_S)
        print(f"Concluido: ok={n_ok} falha={n_falha} alerta_identidade={n_alerta}")
        return 0

    # publicar
    dl = tabela_downloads(raiz, inv)
    cob = tabela_cobertura(inv, dl)
    inv_diag, _ = montar_inventario(raiz, mapa_coleta)
    df0_diag = df0.loc[df0["situacao_atribuicao"].isin([ATRIBUIDO, PENDENTE])]
    situ = df0_diag[["FII", "cnpj", "situacao_atribuicao"]].drop_duplicates(["FII", "cnpj"])
    ident = tabela_identidade(inv_diag, df0_diag)
    ident = ident.merge(situ, on=["FII", "cnpj"], how="left") if len(ident) else \
        ident.assign(situacao_atribuicao=pd.Series(dtype=object))
    tab_dec = pd.DataFrame(decisoes, columns=COLUNAS_DECISAO)
    contagens = {
        "fiis_amostra": len(fiis),
        "fiis_sem_cnpj": int(df0["status"].eq("SEM_CNPJ").sum()),
        "cnpjs": len(mapa), "cnpjs_sem_coleta_completa": len(sem_coleta),
        "pares_conflito_pendente": n_pend, "pares_excluidos_decisao": n_excl,
        "decisoes_identidade": len(decisoes),
        "documentos_inventario": int(len(inv)),
        "documentos_categorias_d1": int(inv["categoria_com_download"].sum()) if len(inv) else 0,
        "downloads_ok": int(dl["status_download"].eq("OK").sum()) if len(dl) else 0,
        "downloads_falha": int(dl["status_download"].eq("FALHA").sum()) if len(dl) else 0,
        "downloads_pendentes": int(dl["status_download"].eq("PENDENTE").sum()) if len(dl) else 0,
        "alertas_identidade": int(dl["alerta_identidade"].fillna(False).astype(bool).sum()) if len(dl) else 0,
        "datas_entrega_invalidas": int((~inv["motivo_data_entrega"].str.startswith("OK")).sum()) if len(inv) else 0,
        "divergencias_metadados": int(inv["divergencia_metadados"].sum()) if len(inv) else 0,
        "pares_fii_cnpj_com_alerta_pregao": int(ident["alerta_pregao"].ne("").sum()) if len(ident) else 0,
    }
    print("--- Contagens ---")
    for k, v in contagens.items():
        print(f"{k}: {v}")
    if len(inv):
        print("\n--- Documentos por categoria e status ---")
        print(inv.groupby(["categoriaDocumento", "status"]).size().to_string())
    if len(ident):
        print("\n--- Identidade: nome de pregao e denominacao por FII x CNPJ atribuido/pendente (diagnostico) ---")
        corta = lambda col, n: [(v if isinstance(v, str) else "")[:n] for v in ident[col].tolist()]  # noqa: E731
        vis = ident.assign(fundo_dominante=corta("fundo_dominante", 45),
                           primeira=corta("primeira_entrega_utc", 10), ultima=corta("ultima_entrega_utc", 10))
        with pd.option_context("display.width", 250, "display.max_colwidth", 60):
            print(vis[["FII", "cnpj", "n_documentos", "pregao_dominante", "n_pregoes_distintos",
                       "fundo_dominante", "primeira", "ultima", "alerta_pregao",
                       "situacao_atribuicao"]].to_string(index=False))
    if len(tab_dec):
        print("\n--- Decisoes de identidade aplicadas ---")
        print(tab_dec[["FII", "cnpj", "decisao", "decidido_em", "aprovado_por"]].to_string(index=False))
    if not a.write:
        print("\nPRE-VISUALIZACAO: nada publicado. Use --write para publicar em", a.output_dir)
        return 0
    if n_pend:
        print("ERRO: publicacao bloqueada: ha pares FII x CNPJ em conflito sem decisao registrada em", caminho_dec)
        return 2
    manifesto = {
        "script": Path(__file__).name, "script_sha256": sha256_arquivo(Path(__file__).resolve()),
        "versao_metodologica": VERSAO, "run_utc": agora_utc(),
        "parametros": {"categorias_download": sorted(CATEGORIAS_DOWNLOAD), "fuso_data_entrega": str(FUSO_FNET),
                       "pagina": PAGINA, "pausa_s": PAUSA_S, "timeout_s": TIMEOUT_S,
                       "tentativas": TENTATIVAS, "user_agent": USER_AGENT, "amostra": a.amostra,
                       "decisoes_identidade": caminho_dec},
        "inputs_sha256": insumos, "metadados_utilizados": fontes, "contagens": contagens,
        "avisos": avisos, "limites": LIMITES,
    }
    tabelas = {"cd03_cnpjs_fii.parquet": df0, "cd03_inventario_fnet.parquet": inv,
               "cd03_downloads.parquet": dl, "cd03_cobertura.csv": cob,
               "cd03_identidade.csv": ident, "cd03_decisoes_identidade.csv": tab_dec}
    destino = publicar(raiz, a.output_dir, tabelas, manifesto)
    print(f"\nPUBLICADO EM: {destino}")
    return 0


# ----------------------------------------------------------------- self-test

def _self_test() -> None:
    import types

    with tempfile.TemporaryDirectory() as d:
        raiz = Path(d) / "proj"
        for sub in ("scripts", "config", CD01_DIR, CVM_DIR, "data/text_corpus/registry/pf00_v2"):
            (raiz / sub).mkdir(parents=True, exist_ok=True)
        pd.DataFrame({"FII": ["AAAA11", "BBBB11", "MAGM11", "ZZZZ11", "DDDD11", "EEEE11"]}).to_csv(
            raiz / AMOSTRA_PADRAO, index=False)
        pd.DataFrame({
            "FII": ["AAAA11", "BBBB11", "BBBB11", "CCCC11", "DDDD11", "EEEE11"],
            "ISIN": ["BRAAAACTF001", "BRBBBBCTF002", "BRBBBBR01M00", "BRCCCCCTF003", "BRDDDDCTF009",
                     "BREEEECTF005"],
            "n_proventos_validados": [10, 5, 0, 3, 4, 2],
        }).to_parquet(raiz / CD01_DIR / "cd01_associacoes_isin.parquet")
        pd.DataFrame({
            "FII": ["AAAA11", "BBBB11", "MAGM11", "ZZZZ11", "DDDD11", "EEEE11"],
            "cnpj_fundo": [None, None, "60.395.755/0001-64", None, None, None],
            "cnpj_classe": [None, None, "60.355.424/0001-09", None, None, None],
            "status_identidade": ["PARCIAL_OBSERVADA"] * 2 + ["INFORMADO_PENDENTE"] + ["PARCIAL_OBSERVADA"] * 3,
        }).to_parquet(raiz / CD01_DIR / "cd01_cadastro_fiis.parquet")
        # v1.1: demonstrativos para a reserva. DDDD11: ISIN validado ausente da CVM; o mais
        # recente valido e BR0NEWCTF002 ('-' ignorado). AAAA11: ja resolvido, reserva nao usada.
        for fii, dem in {
            "DDDD11": {"2024-01-01": {"Codigo_ISIN": "BROLDDCTF001"},
                       "2026-01-01": {"Codigo_ISIN": "BR0NEWCTF002"},
                       "2026-02-01": {"Codigo_ISIN": "-"}},
            "AAAA11": {"2026-01-01": {"Codigo_ISIN": "BR0AAACTF007"}},
        }.items():
            (raiz / OKANEBOX_DIR / fii).mkdir(parents=True, exist_ok=True)
            (raiz / OKANEBOX_DIR / fii / "01_demonstrativos.json").write_text(json.dumps(dem), encoding="utf-8")

        def zip_cvm(ano: int, cab: list[str], linhas: list[list[str]]) -> None:
            buf = io.StringIO()
            w = csv.writer(buf, delimiter=";")
            w.writerow(cab)
            w.writerows(linhas)
            with zipfile.ZipFile(raiz / CVM_DIR / f"02a_cvm_inf_mensal_{ano}.zip", "w") as z:
                z.writestr(f"inf_mensal_fii_geral_{ano}.csv", buf.getvalue().encode("latin-1"))

        zip_cvm(2018, ["CNPJ_Fundo", "Data_Referencia", "Nome_Fundo", "Codigo_ISIN"],
                [["11.111.111/0001-11", "2018-01-01", "FUNDO A", "BRAAAACTF001"],
                 ["11.111.111/0001-11", "2018-02-01", "FUNDO A", "BRAAAACTF001"],
                 ["22.222.222/0001-22", "2018-01-01", "FUNDO B", "BRBBBBCTF002"],
                 ["44.444.444/0001-44", "2018-01-01", "FUNDO C", "BRCCCCCTF003"]])
        zip_cvm(2025, ["CNPJ_Fundo_Classe", "Data_Referencia", "Nome_Fundo_Classe", "Codigo_ISIN"],
                [["33.333.333/0001-33", "2025-03-01", "FUNDO A CLASSE", "BRAAAACTF001"],
                 ["00.000.000/0000-00", "2025-03-01", "LIXO", "BRBBBBCTF002"],
                 ["55.555.555/0001-55", "2025-06-01", "FUNDO D NOVO", "BR0NEWCTF002"],
                 ["66.666.666/0001-66", "2025-06-01", "OUTRO FUNDO", "BROLDDCTF001"],
                 ["77.777.777/0001-77", "2025-06-01", "A ALTERNATIVO", "BR0AAACTF007"],
                 # v1.3: EEEE11 - 92 informa o ISIN do FII em 2025-04 junto com 91 (sobreposicao);
                 # 93 sucede 91 sem sobreposicao (2025-06).
                 ["91.111.111/0001-91", "2025-03-01", "FUNDO E", "BREEEECTF005"],
                 ["91.111.111/0001-91", "2025-04-01", "FUNDO E", "BREEEECTF005"],
                 ["92.222.222/0001-92", "2025-04-01", "OUTRO FUNDO RESIDENCIAL", "BREEEECTF005"],
                 ["93.333.333/0001-93", "2025-06-01", "FUNDO E CLASSE", "BREEEECTF005"]])

        # --- estagio 0
        fiis = ler_amostra(raiz, AMOSTRA_PADRAO)
        df0, insumos, avisos = estagio_cnpjs(raiz, fiis)
        # v1.3: sobreposicao de ISIN e decisoes de identidade
        ee = df0.loc[df0["FII"].eq("EEEE11")].set_index("cnpj")
        assert ee.loc["91.111.111/0001-91", "cnpjs_sobrepostos"] == "92.222.222/0001-92"
        assert ee.loc["91.111.111/0001-91", "sobreposicao_isin"] == "92.222.222/0001-92: 1 meses (2025-04 a 2025-04)"
        assert ee.loc["92.222.222/0001-92", "cnpjs_sobrepostos"] == "91.111.111/0001-91"
        assert ee.loc["93.333.333/0001-93", "cnpjs_sobrepostos"] == ""              # sucessao sem sobreposicao
        assert set(df0.loc[df0["FII"].eq("AAAA11"), "cnpjs_sobrepostos"]) == {""}   # 2018 x 2025: sem sobreposicao
        dec0, ins0, av0 = ler_decisoes(raiz, DECISOES_PADRAO)
        assert dec0 == [] and ins0 == {} and av0 and "sem registro" in av0[0]
        sem_dec, _ = aplicar_decisoes(df0, [])
        st = {(f, c): x for f, c, x in zip(sem_dec["FII"], sem_dec["cnpj"], sem_dec["situacao_atribuicao"])}
        assert st[("EEEE11", "91.111.111/0001-91")] == PENDENTE and st[("EEEE11", "92.222.222/0001-92")] == PENDENTE
        assert st[("EEEE11", "93.333.333/0001-93")] == ATRIBUIDO and st[("AAAA11", "33.333.333/0001-33")] == ATRIBUIDO
        assert sem_dec.loc[sem_dec["FII"].eq("ZZZZ11"), "situacao_atribuicao"].tolist() == ["SEM_CNPJ"]
        assert "92.222.222/0001-92" in cnpj_para_fiis(sem_dec, (ATRIBUIDO, PENDENTE))
        assert "91.111.111/0001-91" not in cnpj_para_fiis(sem_dec, (ATRIBUIDO,))
        cab = ",".join(COLUNAS_DECISAO) + "\n"
        for ruim in ("EEEE11,92222222000192,TALVEZ,m,e,2026-11-11,G\n",
                     "EEEE11,92222222000192,EXCLUIR,,e,2026-11-11,G\n",
                     "EEEE11,92222222000192,EXCLUIR,m,e,11/11/2026,G\n",
                     "EEEE11,1234,EXCLUIR,m,e,2026-11-11,G\n",
                     "EEEE11,92222222000192,EXCLUIR,m,e,2026-11-11,G\neeee11,92.222.222/0001-92,MANTER,m,e,2026-11-11,G\n"):
            (raiz / "config" / "ruim.csv").write_text(cab + ruim, encoding="utf-8")
            try:
                ler_decisoes(raiz, "config/ruim.csv")
                raise AssertionError("registro de decisoes invalido aceito: " + ruim)
            except ValueError:
                pass
        (raiz / DECISOES_PADRAO).write_text(
            "\ufeff" + cab + "eeee11,92222222000192,excluir,Outro fundo informa o ISIN,CVM 2025-04,2026-11-11,Teste\n"
            "ZZZZ11,12.345.678/0001-95,MANTER,Par inexistente,nenhuma,2026-11-11,Teste\n", encoding="utf-8")
        decisoes, ins_d, av_d = ler_decisoes(raiz, DECISOES_PADRAO)
        assert [(d["FII"], d["cnpj"], d["decisao"]) for d in decisoes][0] == ("EEEE11", "92.222.222/0001-92", "EXCLUIR")
        assert list(ins_d) == [DECISOES_PADRAO] and av_d == []
        df0, av_ap = aplicar_decisoes(df0, decisoes)
        assert av_ap == ["decisao sem par correspondente no estagio 0: ZZZZ11 12.345.678/0001-95"]
        st = {(f, c): x for f, c, x in zip(df0["FII"], df0["cnpj"], df0["situacao_atribuicao"])}
        assert st[("EEEE11", "92.222.222/0001-92")] == EXCLUIDO and st[("EEEE11", "91.111.111/0001-91")] == ATRIBUIDO
        mapa = cnpj_para_fiis(df0, (ATRIBUIDO,))
        assert mapa == cnpj_para_fiis(df0, (ATRIBUIDO, PENDENTE)) and "92.222.222/0001-92" not in mapa
        df0_diag = df0.loc[df0["situacao_atribuicao"].isin([ATRIBUIDO, PENDENTE])]
        assert sorted(df0.loc[df0["FII"].eq("AAAA11"), "cnpj"]) == ["11.111.111/0001-11", "33.333.333/0001-33"]
        assert df0.loc[df0["cnpj"].eq("11.111.111/0001-11"), "n_meses"].iloc[0] == 2
        assert set(df0.loc[df0["FII"].eq("AAAA11"), "origem"]) == {"cvm_inf_mensal:CNPJ_Fundo", "cvm_inf_mensal:CNPJ_Fundo_Classe"}
        assert list(df0.loc[df0["FII"].eq("BBBB11"), "cnpj"]) == ["22.222.222/0001-22"]
        assert sorted(df0.loc[df0["FII"].eq("MAGM11"), "cnpj"]) == ["60.355.424/0001-09", "60.395.755/0001-64"]
        assert df0.loc[df0["FII"].eq("ZZZZ11"), "status"].tolist() == ["SEM_CNPJ"]
        dd = df0.loc[df0["FII"].eq("DDDD11")]
        assert dd["cnpj"].tolist() == ["55.555.555/0001-55"], dd
        assert dd["status"].tolist() == ["RESERVA_ISIN_DEMONSTRATIVO"]
        assert dd["isin_fonte"].tolist() == ["demonstrativo_mais_recente:2026-01-01"]
        assert dd["origem"].tolist() == ["cvm_inf_mensal_via_demonstrativo:CNPJ_Fundo_Classe"]
        assert "77.777.777/0001-77" not in set(df0["cnpj"])                         # reserva nao usada p/ AAAA11
        assert "66.666.666/0001-66" not in set(df0["cnpj"])                         # ISIN antigo nao usado
        assert "CCCC11" not in set(df0["FII"]) and len(mapa) == 8
        assert any("ZZZZ11" in av for av in avisos)
        assert any(av.startswith("DDDD11: CNPJ obtido pela reserva") for av in avisos)
        assert "data/raw/okanebox/DDDD11/01_demonstrativos.json" in insumos

        # --- servidor simulado
        def reg(i: int, cat: str, status: str = "AC", versao: int = 1, entrega: str = "15/05/2025 16:20",
                pregao: str = "FII AAAA") -> dict:
            return {"id": i, "categoriaDocumento": cat, "tipoDocumento": "T", "especieDocumento": "",
                    "status": status, "descricaoStatus": status, "situacaoDocumento": status[0],
                    "versao": versao, "modalidade": "AP", "descricaoModalidade": "Apresentação",
                    "fundoOuClasse": "Fundo", "nomePregao": pregao, "descricaoFundo": "FUNDO",
                    "informacoesAdicionais": "", "dataEntrega": entrega, "dataReferencia": "30/04/2025",
                    "formatoDataReferencia": "3", "cnpjFundo": None}
        cats = ["Relatórios", "Informes Periódicos", "Fato Relevante"]
        base_a = [reg(i, cats[i % 3]) for i in range(1, 451)]                         # 450 -> 3 paginas
        dados = {
            "11.111.111/0001-11": base_a,
            "33.333.333/0001-33": [reg(450, cats[450 % 3]), reg(1000, "Aviso aos Cotistas - Estruturado")],
            "22.222.222/0001-22": [reg(2001, "Relatórios", "AC", 2, "15/01/2018 10:00", "FII BBBB"),
                                   reg(2002, "Relatórios", "IC", 1, "31/02/2020 10:00", "FII BBBB11"),
                                   reg(2003, "Fato Relevante", "CC", 3, "xx", "FII BBBBX")],
            "60.395.755/0001-64": [],
            "60.355.424/0001-09": [reg(3001, "Comunicado ao Mercado", entrega="19/02/2017 23:30", pregao="")],
            "55.555.555/0001-55": [reg(4001, "Relatórios", pregao="FII DDDD")],
            "91.111.111/0001-91": [reg(5001, "Fato Relevante", pregao="FII EEEE")],
            "93.333.333/0001-93": [reg(5002, "Relatórios", pregao="FII EEEE")],
        }                                                   # 92 (excluido) nao existe: consulta falharia
        dono = {r["id"]: c for c, regs in dados.items() for r in regs}
        chamadas = {"busca": 0, "download": 0}

        def servidor(url: str, extra: Optional[dict] = None) -> Resposta:
            q = urllib.parse.urlsplit(url)
            p = dict(urllib.parse.parse_qsl(q.query))
            if q.path.endswith("pesquisarGerenciadorDocumentosDados"):
                chamadas["busca"] += 1
                assert (extra or {}).get("X-Requested-With") == "XMLHttpRequest"
                todos = dados[p["cnpjFundo"]]
                s, l = int(p["s"]), int(p["l"])
                corpo = json.dumps({"draw": p["d"], "recordsTotal": len(todos),
                                    "recordsFiltered": len(todos), "data": todos[s:s + l]}).encode()
                return Resposta(200, {"Content-Type": "application/json"}, corpo, url)
            if q.path.endswith("downloadDocumento"):
                chamadas["download"] += 1
                i = int(p["id"])
                if i == 3001:
                    return Resposta(500, {}, b"erro", url)
                cnpj = digitos(dono[i]) if i != 2001 else "99999999000199"   # 2001: CNPJ divergente
                return Resposta(200, {"Content-Type": "application/pdf; charset=UTF-8",
                                      "Content-Disposition": f'attachment; filename="{cnpj}-REL-{i:09d}.pdf"'},
                                f"%PDF-1.4 doc {i}".encode(), url)
            raise AssertionError(url)

        sem_sono = lambda s: None  # noqa: E731

        # --- rede bloqueada sem --allow-network
        try:
            coletar_metadados(raiz, "11.111.111/0001-11", transporte_bloqueado, "t0", sem_sono)
            raise AssertionError("rede nao foi bloqueada")
        except RedeBloqueada:
            pass
        shutil.rmtree(pasta_metadados(raiz, "11.111.111/0001-11"))

        # --- estagio 1
        for cnpj in sorted(mapa):
            destino, res = coletar_metadados(raiz, cnpj, servidor, "20261111T000000Z_t1", sem_sono)
            assert res["completo"], res
        res_a = json.loads((ultima_coleta_completa(raiz, "11.111.111/0001-11") / "requisicoes.json").read_text())
        assert len(res_a["requisicoes"]) == 3 and res_a["registros_recebidos"] == 450
        inv, fontes = montar_inventario(raiz, mapa)
        assert len(inv) == 450 + 1 + 3 + 1 + 1 + 2, len(inv)                         # 450 em dois CNPJs
        r450 = inv.loc[inv["id"].eq(450)].iloc[0]
        assert r450["cnpjs_consultados"] == "11.111.111/0001-11;33.333.333/0001-33" and r450["n_ocorrencias"] == 2
        b = inv.set_index("id")
        assert b.loc[2001, "status"] == "AC" and b.loc[2002, "status"] == "IC" and b.loc[2003, "status"] == "CC"
        assert [b.loc[i, "versao"] for i in (2001, 2002, 2003)] == ["2", "1", "3"]
        assert b.loc[1, "available_at"] == pd.Timestamp("2025-05-15T19:20:00Z")       # UTC-3
        assert b.loc[2001, "available_at"] == pd.Timestamp("2018-01-15T12:00:00Z")    # horario de verao (UTC-2)
        assert pd.isna(b.loc[2002, "available_at"]) and b.loc[2002, "motivo_data_entrega"] == "DATA_INEXISTENTE"
        assert pd.isna(b.loc[2003, "available_at"]) and b.loc[2003, "motivo_data_entrega"] == "FORMATO_INVALIDO"
        # 18/02/2017 23:30 ocorreu duas vezes (fim do verao): fica o UTC mais tardio (02:30Z do dia 19)
        assert b.loc[3001, "motivo_data_entrega"] == "OK"
        loc, utc, mot = converter_entrega("18/02/2017 23:30")
        assert mot == "OK_HORARIO_AMBIGUO_UTC_MAIS_TARDIO" and utc == pd.Timestamp("2017-02-19T02:30:00Z")
        assert not bool(b.loc[1000, "categoria_com_download"])                       # Aviso Estruturado fora de D1
        assert not bool(b.loc[1, "categoria_com_download"])                          # Informes Periodicos fora de D1
        n_d1 = int(inv["categoria_com_download"].sum())
        assert n_d1 == 300 + 3 + 1 + 1 + 2, n_d1

        # --- v1.2: identidade pelo nome de pregao
        ident_df = tabela_identidade(inv, df0_diag)
        ident = ident_df.set_index(["FII", "cnpj"])
        bb = ident.loc[("BBBB11", "22.222.222/0001-22")]
        assert (bb["n_documentos"], bb["n_com_pregao"], bb["n_com_codigo"]) == (3, 3, 2)   # 'BBBBX' nao conta
        assert abs(bb["prop_com_codigo"] - 2 / 3) < 1e-12
        assert bb["n_pregoes_distintos"] == 3 and bb["alerta_pregao"] == "VARIOS_PREGOES"
        assert ident.loc[("DDDD11", "55.555.555/0001-55"), "prop_com_codigo"] == 1.0
        aa = ident.loc[("AAAA11", "11.111.111/0001-11")]
        assert aa["n_com_codigo"] == 450 and aa["pregao_dominante"] == "FII AAAA" and aa["alerta_pregao"] == ""
        assert aa["fundo_dominante"] == "FUNDO" and aa["primeira_entrega_utc"] == "2025-05-15T19:20:00+00:00"
        assert ident.loc[("AAAA11", "33.333.333/0001-33"), "alerta_pregao"] == ""      # mesmo pregao nos 2 CNPJs
        mg = ident.loc[("MAGM11", "60.355.424/0001-09")]
        assert mg["n_com_pregao"] == 0 and pd.isna(mg["prop_com_codigo"]) and mg["alerta_pregao"] == "SEM_PREGAO"
        m2 = ident.loc[("MAGM11", "60.395.755/0001-64")]
        assert m2["n_documentos"] == 0 and m2["alerta_pregao"] == "SEM_DOCUMENTOS"
        assert ident.loc[("EEEE11", "91.111.111/0001-91"), "alerta_pregao"] == ""         # 93 tem o mesmo pregao
        assert ("EEEE11", "92.222.222/0001-92") not in ident.index                        # excluido
        assert pd.isna(m2["primeira_entrega_utc"])
        # pregao diferente entre CNPJs do mesmo FII: os dois CNPJs recebem o alerta
        x2 = inv.copy()
        x2.loc[x2["id"].eq(1000), "nomePregao"] = "FII OUTRO"
        i2 = tabela_identidade(x2, df0_diag).set_index(["FII", "cnpj"])
        assert i2.loc[("AAAA11", "33.333.333/0001-33"), "alerta_pregao"] == "VARIOS_PREGOES"
        x2.loc[x2["id"].eq(450), "cnpjs_consultados"] = "11.111.111/0001-11"
        i2 = tabela_identidade(x2, df0_diag).set_index(["FII", "cnpj"])
        assert i2.loc[("AAAA11", "33.333.333/0001-33"), "alerta_pregao"] == "PREGAO_DIFERE_ENTRE_CNPJS"
        assert i2.loc[("AAAA11", "11.111.111/0001-11"), "alerta_pregao"] == "PREGAO_DIFERE_ENTRE_CNPJS"
        # regressao v1.2: mesmo resultado com colunas de texto em StringDtype (python e, se houver, pyarrow);
        # na v1.1, CNPJ sem documentos + strings pyarrow fazia int('') falhar.
        armazenamentos = ["python"]
        try:
            import pyarrow  # noqa: F401
            armazenamentos.append("pyarrow")
        except ImportError:
            pass
        textuais = CAMPOS_FNET + ["cnpjs_consultados", "fiis"]
        for arm in armazenamentos:
            inv_s = inv.astype({c: pd.StringDtype(arm) for c in textuais})
            pd.testing.assert_frame_equal(tabela_identidade(inv_s, df0_diag), ident_df, check_dtype=False)
        vazio = pd.Series([], dtype=pd.StringDtype("python"))
        assert _textos(vazio) == [] and _mais_frequentes(_textos(vazio)) == "{}"

        # --- estagio 2 + retomada
        cnpjs_por_id = inv.set_index("id")["cnpjs_consultados"].to_dict()
        alvo = [int(i) for i in inv.loc[inv["categoria_com_download"], "id"]]
        for i in alvo:
            baixar_documento(raiz, i, cnpjs_por_id[i].split(";"), servidor, "20261111T000001Z_t2", sem_sono)
        dl = tabela_downloads(raiz, inv)
        assert dl["status_download"].value_counts().to_dict() == {"OK": 306, "FALHA": 1}
        assert bool(dl.set_index("id").loc[2001, "alerta_identidade"]) is True
        assert int(dl["alerta_identidade"].fillna(False).astype(bool).sum()) == 1
        m3 = meta_documento(raiz, 3)
        original = pasta_documento(raiz, 3) / m3["arquivo"]
        assert original.read_bytes() == b"%PDF-1.4 doc 3" and m3["cnpj_confere"] is True
        antes = sha256_arquivo(original)
        n_dl = chamadas["download"]
        pend = [i for i in alvo if meta_documento(raiz, i) is None]
        assert pend == [3001], pend                                                   # so a falha fica pendente
        for i in pend:
            baixar_documento(raiz, i, cnpjs_por_id[i].split(";"), servidor, "20261111T000002Z_t3", sem_sono)
        assert chamadas["download"] - n_dl == TENTATIVAS                             # 1 doc x 6 tentativas
        assert sha256_arquivo(original) == antes
        try:
            escrever_atomico(original, b"novo")
            raise AssertionError("sobrescrita nao bloqueada")
        except FileExistsError:
            pass

        # --- publicacao, bloqueio de sobrescrita e destino fora do projeto
        cob = tabela_cobertura(inv, dl)
        assert cob["n_documentos"].sum() == len(inv)                                 # id 450: 2 CNPJs, 1 FII, contado 1 vez
        assert int(cob["n_baixados"].sum()) == 306
        # sem registro de decisoes, EEEE11 91 x 92 fica pendente: publicacao bloqueada
        a = types.SimpleNamespace(root=raiz, amostra=AMOSTRA_PADRAO, estagio="publicar", write=True,
                                  allow_network=False, output_dir=SAIDA_PADRAO, recoletar=False, limite_docs=None,
                                  decisoes="config/inexistente.csv")
        assert executar(a, transporte=transporte_bloqueado, dormir=sem_sono) == 2
        assert not (raiz / SAIDA_PADRAO).exists()
        a.decisoes = DECISOES_PADRAO
        assert executar(a, transporte=transporte_bloqueado, dormir=sem_sono) == 0
        pub = raiz / SAIDA_PADRAO
        man = json.loads((pub / "cd03_manifesto.json").read_text(encoding="utf-8"))
        assert set(man["outputs_sha256"]) == {"cd03_cnpjs_fii.parquet", "cd03_inventario_fnet.parquet",
                                              "cd03_downloads.parquet", "cd03_cobertura.csv",
                                              "cd03_identidade.csv", "cd03_decisoes_identidade.csv"}
        assert man["contagens"]["downloads_ok"] == 306 and man["contagens"]["alertas_identidade"] == 1
        assert man["versao_metodologica"] == "CD03_v1_3"
        assert (man["contagens"]["pares_excluidos_decisao"], man["contagens"]["pares_conflito_pendente"],
                man["contagens"]["decisoes_identidade"]) == (1, 0, 2)
        assert DECISOES_PADRAO in man["inputs_sha256"]
        inv_pub = pd.read_parquet(pub / "cd03_inventario_fnet.parquet")
        assert "92.222.222/0001-92" not in ";".join(inv_pub["cnpjs_consultados"].tolist())
        assert man["contagens"]["pares_fii_cnpj_com_alerta_pregao"] == 3          # BBBB11 + 2 MAGM11
        ident_pub = pd.read_csv(pub / "cd03_identidade.csv", dtype=str, keep_default_na=False)
        assert set(ident_pub["alerta_pregao"]) == {"", "VARIOS_PREGOES", "SEM_PREGAO", "SEM_DOCUMENTOS"}
        assert len(pd.read_parquet(pub / "cd03_inventario_fnet.parquet")) == len(inv)
        try:
            executar(a, transporte=transporte_bloqueado, dormir=sem_sono)
            raise AssertionError("publicacao sobrescreveu")
        except FileExistsError:
            pass
        try:
            publicar(raiz, "../fora", {}, {})
            raise AssertionError("destino fora do projeto aceito")
        except ValueError:
            pass
    print("CD03-TESTE: APROVADO (v1.3: 14 grupos de teste; projeto real nao foi tocado)")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--estagio", choices=["cnpjs", "metadados", "documentos", "publicar"])
    ap.add_argument("--amostra", default=AMOSTRA_PADRAO, help="CSV com coluna FII (relativo ao projeto)")
    ap.add_argument("--write", action="store_true", help="grava (camada bruta ou publicacao)")
    ap.add_argument("--allow-network", action="store_true", help="autoriza acesso ao FNET")
    ap.add_argument("--recoletar", action="store_true", help="metadados: nova coleta mesmo se ja houver uma completa")
    ap.add_argument("--limite-docs", type=int, default=None, help="documentos: maximo de downloads nesta execucao")
    ap.add_argument("--output-dir", default=SAIDA_PADRAO, help="publicar: pasta nova relativa ao projeto")
    ap.add_argument("--decisoes", default=DECISOES_PADRAO,
                    help="registro de decisoes de identidade (CSV relativo ao projeto)")
    ap.add_argument("--self-test", action="store_true", help="testes offline com servidor simulado")
    a = ap.parse_args()
    if a.self_test:
        _self_test()
        return 0
    if not a.estagio:
        ap.error("informe --estagio ou --self-test")
    return executar(a)


if __name__ == "__main__":
    sys.exit(main())
