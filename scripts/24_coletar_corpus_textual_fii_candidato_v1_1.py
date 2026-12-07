#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CD02_v1.1: candidato da etapa 24 para ingestao textual auditavel.

- NAO substitui scripts/24_coletar_corpus_textual_fii.py.
- --self-test: testes sinteticos em diretorio temporario.
- Sem --write: calcula auditoria em memoria; nao grava; RSS requer --allow-network.
- --write: cria diretorio de saida novo, publica atomicamente, sem sobrescrita.
- Dados reais so sao processados se houver fontes explicitamente ativadas.

Contratos de campos mantidos (25-27): 24_corpus_textual_canonico.parquet,
document_id, title, text_clean, available_at, published_at, source_id e source_type.

O script NAO extrai automaticamente PDF/HTML. Permite arquivar um original local
referenciado em `artifact_path` com texto previamente extraido e metodo declarado.
Um RSS arquivado comprova apenas o conteudo do feed, nao do artigo integral.

ATENCAO: script 27 original NAO consome a ponte de ocorrencias. Sua
utilizacao sem revisao continua colapsando fontes e datas. Nao execute
a integracao real antes de atualizar/testar separadamente o 27.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import unicodedata
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import pandas as pd

SCRIPT_ROOT = Path(__file__).resolve().parent.parent
COLUMN_NAMES = (
    "title", "text", "published_at", "updated_at", "available_at", "url",
    "author", "language", "artifact_path", "extraction_method", "availability_evidence"
)
REQUIRED_NEXT = {
    "document_id", "title", "text_clean", "available_at", "published_at",
    "source_id", "source_type"
}
MAX_FEED_BYTES = 20 * 1024 * 1024
# Chave de classificacao/vinculacao: documento canonico.
# Chave de propagacao temporal e por fonte: cada ocorrencia independentemente.
BRIDGE_COLUMNS = [
    "occurrence_id", "occurrence_document_id", "canonical_document_id",
    "version_id", "content_group_id", "source_id", "source_type",
    "url", "published_at", "updated_at", "available_at", "collected_at",
    "availability_evidence", "availability_rule", "available_known",
    "source_input_sha256", "source_input_archive_path",
    "source_artifact_sha256", "source_artifact_path",
    "is_canonical", "duplicate_reason", "exact_content_hash",
]



def digest_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def digest_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def stable_hash(*parts: Any) -> str:
    return digest_bytes(json.dumps(parts, ensure_ascii=False, sort_keys=True, default=str,
                                   separators=(",", ":")).encode("utf-8"))


def as_text(value: Any) -> str:
    if value is None:
        return ""
    try:
        if bool(pd.isna(value)):
            return ""
    except (TypeError, ValueError):
        pass
    return str(value)


def relative_file(root: Path, path: Any) -> Path:
    """Paths only inside project root; reject path traversal and symlink escapes."""
    p = Path(str(path))
    resolved = (p if p.is_absolute() else root / p).resolve()
    if not resolved.is_relative_to(root.resolve()) or not resolved.is_file():
        raise ValueError(f"Arquivo ausente ou fora da raiz do projeto: {path}")
    return resolved


def clean_name(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", name)[:100] or "arquivo"


def archived_rel(path: Path, sha: str, kind: str) -> str:
    return f"raw/{kind}/{sha}_{clean_name(path.name)}"


def parse_timestamp(value: Any, timezone_name: str | None) -> pd.Timestamp | Any:
    """Naive timestamps require explicit source TZ. Date-only is not a time-of-day."""
    s = as_text(value).strip()
    if not s or re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return pd.NaT
    try:
        ts = pd.Timestamp(s)
        if pd.isna(ts):
            return pd.NaT
        if ts.tzinfo is None:
            if not timezone_name:
                return pd.NaT
            ts = ts.tz_localize(timezone_name, ambiguous="raise", nonexistent="raise")
        return ts.tz_convert("UTC")
    except (ValueError, TypeError, OverflowError):
        return pd.NaT


def load_config(path: Path) -> dict:
    try:
        import yaml
    except ImportError as e:
        raise RuntimeError("PyYAML ausente: instale o ambiente doutoral antes de ler YAML") from e
    obj = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(obj, dict) or not isinstance(obj.get("fontes", []), list):
        raise ValueError("Configuracao invalida: esperado objeto com lista 'fontes'")
    return obj


def csv_input(path: Path, src: dict) -> pd.DataFrame:
    # keep_default_na=False: nao transforma a string original 'NA' em ausencia.
    return pd.read_csv(path, encoding=src.get("encoding", "utf-8"),
                       dtype=str, keep_default_na=False)


def read_local(path: Path, src: dict) -> pd.DataFrame:
    adapter = src["adapter"]
    if adapter == "local_csv":
        return csv_input(path, src)
    if adapter == "local_jsonl":
        return pd.read_json(path, lines=True, convert_dates=False)
    if adapter == "local_parquet":
        return pd.read_parquet(path)
    raise ValueError(f"Adapter local nao suportado: {adapter}")


def columns_map(df: pd.DataFrame, src: dict) -> pd.DataFrame:
    mp = src.get("column_map") or {}
    if not isinstance(mp, dict):
        raise ValueError("column_map deve ser um objeto")
    result = pd.DataFrame(index=df.index)
    for col in COLUMN_NAMES:
        selected = mp.get(col, col)
        result[col] = df[selected] if selected in df.columns else None
    if result["title"].isna().all() and result["text"].isna().all():
        raise ValueError(f"Fonte {src['id']} sem mapeamento valido de title/text")
    return result


def rss_entries_to_frame(entries: list, src: dict) -> pd.DataFrame:
    """Converte entradas RSS/Atom sem colapsar published e updated."""
    rows = []
    for entry in entries:
        rows.append({
            "title": entry.get("title", ""),
            "text": entry.get("summary") or entry.get("description") or "",
            "published_at": entry.get("published"),
            "updated_at": entry.get("updated"),  # nunca substitui published
            "available_at": None,
            "url": entry.get("link", ""),
            "author": entry.get("author", ""),
            "language": src.get("language", ""),
            "artifact_path": None,
            "extraction_method": "rss_summary",
            "availability_evidence": src.get("availability_evidence", ""),
        })
    return pd.DataFrame(rows, columns=COLUMN_NAMES)


def retrieve_rss(src: dict, allow_network: bool) -> tuple[pd.DataFrame, bytes, dict]:
    if not allow_network:
        raise ValueError("Fonte RSS requer --allow-network (coleta explicita)")
    url = str(src.get("url", ""))
    if urlsplit(url).scheme not in {"http", "https"}:
        raise ValueError(f"URL RSS invalida: {url}")
    try:
        import feedparser
    except ImportError as e:
        raise RuntimeError("feedparser nao instalado; necessario para adaptador RSS") from e
    req = urllib.request.Request(url, headers={"User-Agent": "DoutoradoGilberto-CD02/1.0"})
    with urllib.request.urlopen(req, timeout=40) as resp:
        data = resp.read(MAX_FEED_BYTES + 1)
        meta = {
            "requested_url": url,
            "final_url": resp.geturl(),
            "content_type": resp.headers.get("Content-Type", ""),
            "etag": resp.headers.get("ETag", ""),
            "last_modified": resp.headers.get("Last-Modified", ""),
        }
    if len(data) > MAX_FEED_BYTES:
        raise ValueError("Feed RSS excede limite de 20 MiB")
    feed = feedparser.parse(data)
    if getattr(feed, "bozo", False) and not getattr(feed, "entries", []):
        raise ValueError(f"Feed RSS invalido: {src['id']}")
    return rss_entries_to_frame(feed.entries, src), data, meta


def cleaner(root: Path):
    # Reusa exatamente a mesma normalizacao empregada no nucleo herdado.
    src_root = root / "src"
    if not src_root.exists():
        raise ValueError(f"Modulo de limpeza ausente: {src_root}")
    sys.path.insert(0, str(src_root))
    from gilberto import texto as T
    return T.limpar_texto


def ingest(root: Path, config: dict, *, allow_network: bool = False,
           clean_fn=None) -> tuple[pd.DataFrame, list[dict], dict[str, Path | bytes]]:
    sources = [s for s in config.get("fontes", []) if s.get("ativo") is True]
    if not sources:
        raise ValueError("Nenhuma fonte textual ativa; coleta real permanece bloqueada")
    ids = [s.get("id") for s in sources]
    if any(not isinstance(x, str) or not x.strip() for x in ids) or len(set(ids)) != len(ids):
        raise ValueError("Fontes ativas exigem IDs unicos e nao vazios")
    if clean_fn is None:
        clean_fn = cleaner(root)
    frames: list[pd.DataFrame] = []
    meta_sources: list[dict] = []
    to_archive: dict[str, Path | bytes] = {}
    collected = pd.Timestamp(datetime.now(timezone.utc))
    for src in sources:
        adapter = src.get("adapter")
        if src.get("available_equals_published") is True and not as_text(
            src.get("availability_evidence")
        ).strip():
            raise ValueError(f"Fonte {src['id']}: igualdade de datas sem evidencia")
        if adapter in {"local_csv", "local_jsonl", "local_parquet"}:
            file = relative_file(root, src.get("path", ""))
            input_hash = digest_file(file)
            input_rel = archived_rel(file, input_hash, "inputs")
            to_archive[input_rel] = file
            d = columns_map(read_local(file, src), src)
            source_meta = {"id": src["id"], "adapter": adapter,
                           "input_path": str(file.relative_to(root)), "input_sha256": input_hash,
                           "n_registros": len(d)}
        elif adapter == "rss":
            d, data, httpmeta = retrieve_rss(src, allow_network)
            input_hash = digest_bytes(data)
            file = Path(f"{clean_name(src['id'])}.xml")
            input_rel = archived_rel(file, input_hash, "inputs")
            to_archive[input_rel] = data
            source_meta = {"id": src["id"], "adapter": adapter,
                           "input_sha256": input_hash,
                           "n_registros": len(d), "http": httpmeta}
        else:
            raise ValueError(f"Adapter nao suportado [{src['id']}]: {adapter}")
        if d.empty:
            raise ValueError(f"Fonte ativa sem registros: {src['id']}")
        source_meta["input_archive"] = input_rel
        meta_sources.append(source_meta)
        timezone_name = src.get("timezone")
        items = []
        for ordinal, r in enumerate(d.to_dict("records")):
            title_raw = as_text(r.get("title"))
            text_raw = as_text(r.get("text"))
            url = as_text(r.get("url")).strip()
            published_raw = as_text(r.get("published_at"))
            updated_raw = as_text(r.get("updated_at"))
            available_raw = as_text(r.get("available_at"))
            published = parse_timestamp(published_raw, timezone_name)
            updated = parse_timestamp(updated_raw, timezone_name)
            source_evidence = as_text(src.get("availability_evidence")).strip()
            evidence = as_text(r.get("availability_evidence")).strip() or source_evidence
            if src.get("available_equals_published") is True:
                available = published if evidence else pd.NaT
                available_rule = "verified_equals_published"
            elif available_raw and evidence:
                available = parse_timestamp(available_raw, timezone_name)
                available_rule = "explicit_timestamp_with_evidence"
            else:
                available = pd.NaT
                available_rule = "unknown_or_unverified"
            title = clean_fn(title_raw)
            text_clean = clean_fn(f"{title}\n{text_raw}")
            raw_hash = digest_bytes(text_raw.encode("utf-8"))
            clean_hash = digest_bytes(text_clean.encode("utf-8"))
            exact_content_hash = stable_hash(title_raw, text_raw)
            occurrence_id = stable_hash(src["id"], input_hash, ordinal, exact_content_hash)
            version_id = stable_hash(src["id"], url, exact_content_hash)
            artifact_original = as_text(r.get("artifact_path")).strip()
            artifact_sha = None
            artifact_rel = None
            extraction_method = as_text(r.get("extraction_method")).strip()
            if artifact_original:
                artifact = relative_file(root, artifact_original)
                artifact_sha = digest_file(artifact)
                artifact_rel = archived_rel(artifact, artifact_sha, "documents")
                to_archive[artifact_rel] = artifact
                if not extraction_method:
                    raise ValueError(f"Fonte {src['id']} linha {ordinal}: artifact_path sem extraction_method")
            items.append({
                "document_id": occurrence_id[:24], "occurrence_id": occurrence_id,
                "version_id": version_id,
                "title_raw": title_raw, "title": title,
                "text_raw": text_raw, "text_clean": text_clean,
                "url": url, "author": as_text(r.get("author")),
                "language": as_text(r.get("language")) or as_text(src.get("language")),
                "published_at_raw": published_raw, "updated_at_raw": updated_raw,
                "available_at_raw": available_raw,
                "published_at": published, "updated_at": updated,
                "available_at": available, "collected_at": collected,
                "availability_evidence": evidence,
                "availability_rule": available_rule,
                "available_known": pd.notna(available),
                "published_known": pd.notna(published),
                "source_id": src["id"], "source_type": as_text(src.get("tipo")),
                "adapter": adapter,
                "source_row": ordinal, "source_input_sha256": input_hash,
                "source_input_archive_path": input_rel,
                "source_artifact_sha256": artifact_sha,
                "source_artifact_path": artifact_rel,
                "extraction_method": extraction_method or ("rss_summary" if adapter == "rss" else "pre_extracted_input"),
                "license_note": as_text(src.get("license_note")),
                "raw_hash": raw_hash, "clean_hash": clean_hash,
                "exact_content_hash": exact_content_hash,
                "text_len": len(text_clean),
            })
        frames.append(pd.DataFrame(items))
    d = pd.concat(frames, ignore_index=True)
    if d["document_id"].duplicated().any() or d["occurrence_id"].duplicated().any():
        raise AssertionError("Colisao de identificadores; interrompida a publicacao")
    d["is_canonical"] = True
    d["duplicate_of"] = ""
    d["duplicate_reason"] = ""
    # Dedup apenas conteudo exato (titulo e texto original), independentemente da URL.
    # Mantem todas as ocorrencias para auditoria. URL repetida com conteudo novo nao colapsa.
    valid = (d["title_raw"].str.len() + d["text_raw"].str.len()) > 0
    for _, group in d[valid].groupby("exact_content_hash", sort=False):
        if len(group) < 2:
            continue
        # Preferir prova de disponibilidade mais antiga, quando houver. Empate por origem.
        ordered = sorted(group.index, key=lambda i: (
            0 if pd.notna(d.at[i, "available_at"]) else 1,
            d.at[i, "available_at"] if pd.notna(d.at[i, "available_at"])
            else pd.Timestamp.max.tz_localize("UTC"),
            as_text(d.at[i, "source_id"]), int(d.at[i, "source_row"])))
        canonical_id = d.at[ordered[0], "document_id"]
        for i in ordered[1:]:
            d.at[i, "is_canonical"] = False
            d.at[i, "duplicate_of"] = canonical_id
            d.at[i, "duplicate_reason"] = "exact_title_and_raw_text"
    # Nao imputar data da primeira fonte nas demais: cada ocorrencia
    # preserva sua propria disponibilidade para uso as-of na etapa 27.
    d["canonical_document_id"] = d["document_id"]
    mask_duplicate = ~d["is_canonical"]
    d.loc[mask_duplicate, "canonical_document_id"] = d.loc[
        mask_duplicate, "duplicate_of"
    ].to_numpy()
    d["content_group_id"] = [
        stable_hash("conteudo_exato", ch)
        if (len(title) + len(text)) > 0
        else stable_hash("ocorrencia_sem_conteudo", occ)
        for ch, title, text, occ in zip(
            d["exact_content_hash"], d["title_raw"],
            d["text_raw"], d["occurrence_id"]
        )
    ]
    d["published_at"] = pd.to_datetime(d["published_at"], utc=True)
    d["updated_at"] = pd.to_datetime(d["updated_at"], utc=True)
    d["available_at"] = pd.to_datetime(d["available_at"], utc=True)
    validar_ponte(d)
    if not REQUIRED_NEXT.issubset(d.columns):
        raise AssertionError("Contrato de colunas com 25-27 nao atendido")
    if d.loc[d["is_canonical"], "document_id"].duplicated().any():
        raise AssertionError("document_id duplicado no corpus canonico")
    return d, meta_sources, to_archive


def construir_ponte(d: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por ocorrencia, mantendo sua origem e data proprias."""
    validar_ponte(d)
    ponte = d.rename(columns={"document_id": "occurrence_document_id"})[
        BRIDGE_COLUMNS
    ].copy()
    if len(ponte) != len(d) or ponte["occurrence_id"].duplicated().any():
        raise AssertionError("Ponte de ocorrencias inconsistente")
    return ponte


def validar_ponte(d: pd.DataFrame) -> None:
    """Valida integridade referencial do documento ao evento de origem."""
    if d["document_id"].duplicated().any() or d["occurrence_id"].duplicated().any():
        raise AssertionError("Chave de ocorrencia duplicada")
    canon = d.loc[d["is_canonical"], [
        "document_id", "exact_content_hash", "content_group_id"
    ]].copy()
    if canon["document_id"].duplicated().any():
        raise AssertionError("Chave canonica duplicada")
    if not d["canonical_document_id"].isin(canon["document_id"]).all():
        raise AssertionError("Ocorrencia sem documento canonico existente")
    check = d.merge(
        canon.rename(columns={
            "document_id": "canonical_document_id",
            "exact_content_hash": "canonical_exact_hash",
            "content_group_id": "canonical_group_id",
        }), on="canonical_document_id", how="left", validate="many_to_one"
    )
    if not (check["exact_content_hash"] == check["canonical_exact_hash"]).all():
        raise AssertionError("Ocorrencia ligada a conteudo diferente")
    if not (check["content_group_id"] == check["canonical_group_id"]).all():
        raise AssertionError("Agrupamento de conteudo inconsistente")
    if not (d.loc[d["is_canonical"], "document_id"] ==
            d.loc[d["is_canonical"], "canonical_document_id"]).all():
        raise AssertionError("Canonico aponta para outra chave")


def publish(root: Path, outdir: Path, d: pd.DataFrame, sources: list[dict],
            archive: dict[str, Path | bytes], *, config_path: Path | None) -> None:
    if outdir.exists():
        raise FileExistsError(f"Destino ja existe; nao sobrescrever: {outdir}")
    outdir.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=f".{outdir.name}.tmp_", dir=outdir.parent))
    try:
        outputs = {}
        fullpath = tmp / "24_corpus_textual.parquet"
        canonicalpath = tmp / "24_corpus_textual_canonico.parquet"
        bridgepath = tmp / "24_documento_ocorrencias.parquet"
        validar_ponte(d)
        d.to_parquet(fullpath, index=False)
        d.loc[d["is_canonical"]].copy().to_parquet(canonicalpath, index=False)
        construir_ponte(d).to_parquet(bridgepath, index=False)
        for p in (fullpath, canonicalpath, bridgepath):
            outputs[p.name] = digest_file(p)
        archive_meta = {}
        for rel, original in sorted(archive.items()):
            dest = tmp / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(original, bytes):
                dest.write_bytes(original)
            else:
                shutil.copyfile(original, dest)
            h = digest_file(dest)
            if h != rel.split("/")[-1].split("_")[0]:
                raise AssertionError(f"Arquivo bruto alterado durante copia: {rel}")
            archive_meta[rel] = h
        script_file = Path(__file__).resolve()
        inputs = {s["input_path"]: s["input_sha256"]
                  for s in sources if "input_path" in s}
        manifest = {
            "schema_version": "CD02_v1.1", "created_at": datetime.now(timezone.utc).isoformat(),
            "script_sha256": digest_file(script_file),
            "config_sha256": digest_file(config_path) if config_path else None,
            "inputs_sha256": inputs,
            "outputs_sha256": outputs,
            "archives_sha256": archive_meta,
            "sources": sources,
            "counts": {
                "occurrences": len(d), "canonical": int(d["is_canonical"].sum()),
                "duplicates": int((~d["is_canonical"]).sum()),
                "with_available_at": int(d["available_known"].sum()),
                "missing_available_at": int((~d["available_known"]).sum()),
                "original_documents_archived": sum("/documents/" in x for x in archive),
                "occurrence_bridge_rows": len(d),
                "content_groups": int(d["content_group_id"].nunique()),
                "cross_source_groups": int((
                    d.groupby("canonical_document_id")["source_id"].nunique() > 1
                ).sum()),
            },
            "contract_fields": sorted(REQUIRED_NEXT),
            "notes": [
                "Datas sem prova historica permanecem ausentes.",
                "Arquivo RSS nao equivale ao artigo completo.",
                "Identidade FII nao e atribuida neste script.",
                "Deduplicacao usa titulo e texto original exatos; ocorrencias preservadas.",
                "24_documento_ocorrencias.parquet preserva fonte e data por ocorrencia.",
                "25 e 26 podem continuar lendo o canonico; 27 original NAO usa esta ponte.",
                "Sem revisao posterior do 27, agregacoes por fonte e as-of nao estao validadas.",
            ],
        }
        (tmp / "24_manifesto_cd02.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n",
            encoding="utf-8")
        if outdir.exists():
            raise FileExistsError(f"Destino criado durante a execucao: {outdir}")
        tmp.rename(outdir)
    except Exception:
        shutil.rmtree(tmp, ignore_errors=True)
        raise


def summary(d: pd.DataFrame) -> None:
    print("=== CD02_v1.1 | AUDITORIA DO CANDIDATO ===")
    print("ocorrencias:", len(d))
    print("documentos_canonicos:", int(d["is_canonical"].sum()))
    print("duplicatas_exatas:", int((~d["is_canonical"]).sum()))
    print("com_available_at_verificado:", int(d["available_known"].sum()))
    print("sem_available_at_verificado:", int((~d["available_known"]).sum()))
    print("source_artifact_registros:", int(d["source_artifact_sha256"].notna().sum()))
    print("document_id_unico:", bool(d["document_id"].is_unique))
    print("campos_25_27:", "OK" if REQUIRED_NEXT.issubset(d.columns) else "FALHA")
    print("vinculos_ocorrencia_canonico:", len(construir_ponte(d)))
    print("grupos_multiplas_fontes:", int((
        d.groupby("canonical_document_id")["source_id"].nunique() > 1
    ).sum()))
    print("AVISO: script 27 original nao utiliza a ponte por fonte/data.")


def run_self_test() -> None:
    # Timestamps intencionalmente em formato ISO-8601 com timezone.
    with tempfile.TemporaryDirectory(prefix="cd02_selftest_") as temporary:
        root = Path(temporary)
        (root / "data").mkdir()
        (root / "docs").mkdir()
        original = root / "docs" / "original.html"
        original.write_bytes(b"<html><body><p>Original sem alterar</p></body></html>")
        records = [
            {"title": "FII noticia", "text": "Texto original", "published_at": "2024-01-05T12:00:00-03:00", "updated_at": "", "available_at": "", "url": "https://exemplo.org/1", "artifact_path": "docs/original.html", "extraction_method": "fixture_html"},
            {"title": "FII noticia", "text": "Texto original", "published_at": "2024-01-05T12:00:00-03:00", "updated_at": "", "available_at": "", "url": "https://exemplo.org/1", "artifact_path": "", "extraction_method": ""},
            {"title": "FII noticia", "text": "Texto ATUALIZADO", "published_at": "2024-01-06T12:00:00-03:00", "updated_at": "2024-01-06T12:30:00-03:00", "available_at": "", "url": "https://exemplo.org/1", "artifact_path": "", "extraction_method": ""},
            {"title": "Outro", "text": "duas  palavras", "published_at": "2024-01-07T12:00:00-03:00", "updated_at": "", "available_at": "", "url": "https://exemplo.org/2", "artifact_path": "", "extraction_method": ""},
            {"title": "Outro", "text": "duas palavras", "published_at": "2024-01-07T12:00:00-03:00", "updated_at": "", "available_at": "", "url": "https://exemplo.org/3", "artifact_path": "", "extraction_method": ""},
            {"title": "FII noticia", "text": "Texto original", "published_at": "2024-01-08T12:00:00-03:00", "updated_at": "", "available_at": "", "url": "https://exemplo.org/4", "artifact_path": "", "extraction_method": ""},
            {"title": "RSS sem publicação", "text": "resumo", "published_at": "", "updated_at": "2024-01-09T12:00:00-03:00", "available_at": "", "url": "https://exemplo.org/5", "artifact_path": "", "extraction_method": ""},
        ]
        csv_path = root / "data" / "fixture.csv"
        pd.DataFrame(records).to_csv(csv_path, index=False)
        # Mesmo texto publicado em duas fontes: relatorio em 05/01,
        # noticia em 10/01. O corpus canonico tera somente 1 conteudo,
        # mas o uso temporal por fonte exigira as duas ocorrencias.
        news_csv = root / "data" / "fixture_noticia.csv"
        pd.DataFrame([{
            "title": "FII noticia", "text": "Texto original",
            "published_at": "2024-01-10T12:00:00-03:00",
            "updated_at": "", "available_at": "",
            "url": "https://outra-fonte.org/noticia",
        }]).to_csv(news_csv, index=False)
        config = {"fontes": [{
            "id": "teste_relatorio", "ativo": True, "tipo": "relatorios",
            "adapter": "local_csv", "path": "data/fixture.csv",
            "available_equals_published": True,
            "availability_evidence": "fixture_sintetica_prova_de_publicacao",
        }, {
            "id": "teste_noticia", "ativo": True, "tipo": "noticias",
            "adapter": "local_csv", "path": "data/fixture_noticia.csv",
            "available_equals_published": True,
            "availability_evidence": "fixture_sintetica_prova_de_publicacao",
        }]}
        def test_clean(s: str) -> str:
            # Self-test valida contratos e diferencia textos; no projeto usa gilberto.texto.
            s = unicodedata.normalize("NFKC", s)
            return re.sub(r"\s+", " ", s).strip()
        before_csv = digest_file(csv_path)
        before_news = digest_file(news_csv)
        before_original = digest_file(original)
        d, sources, to_archive = ingest(root, config, clean_fn=test_clean)
        assert len(d) == 8
        assert d["document_id"].is_unique and d["occurrence_id"].is_unique
        assert int(d["is_canonical"].sum()) == 5  # 3 duplicatas exatas
        assert int(d["canonical_document_id"].nunique()) == 5
        assert d.iloc[0]["text_raw"] == "Texto original"
        assert d.iloc[3]["text_raw"] != d.iloc[4]["text_raw"]
        assert d.iloc[3]["text_clean"] == d.iloc[4]["text_clean"]
        assert d.iloc[2]["version_id"] != d.iloc[0]["version_id"]
        assert d.iloc[2]["is_canonical"]
        assert not d.iloc[1]["is_canonical"]
        assert not d.iloc[5]["is_canonical"]
        assert pd.isna(d.iloc[6]["published_at"]) and pd.notna(d.iloc[6]["updated_at"])
        assert pd.isna(d.iloc[6]["available_at"])
        assert d.iloc[0]["source_artifact_sha256"] == before_original
        ponte = construir_ponte(d)
        assert len(ponte) == 8 and ponte["occurrence_id"].is_unique
        assert len(ponte[ponte["canonical_document_id"] == d.iloc[0]["canonical_document_id"]]) == 4
        noticia = ponte.loc[ponte["source_id"] == "teste_noticia"]
        assert len(noticia) == 1 and not bool(noticia.iloc[0]["is_canonical"])
        assert noticia.iloc[0]["source_type"] == "noticias"
        assert noticia.iloc[0]["canonical_document_id"] == d.iloc[0]["document_id"]
        assert noticia.iloc[0]["available_at"] > d.iloc[0]["available_at"]
        assert noticia.iloc[0]["available_at"].date().isoformat() == "2024-01-10"
        assert d.iloc[0]["available_at"].date().isoformat() == "2024-01-05"
        assert d.iloc[2]["version_id"] != d.iloc[0]["version_id"]
        assert not d["available_at"].dropna().empty
        assert REQUIRED_NEXT.issubset(d.columns)
        # Variante sem prova documental nao disponibiliza timestamp historico.
        no_evidence = {"fontes": [{
            "id": "teste2", "ativo": True, "tipo": "noticias",
            "adapter": "local_csv", "path": "data/fixture.csv",
        }]}
        d2, _, _ = ingest(root, no_evidence, clean_fn=test_clean)
        assert d2["available_at"].isna().all()
        # Data-only or timezone-less without TZ must not count as known.
        assert pd.isna(parse_timestamp("2024-01-05", None))
        assert pd.isna(parse_timestamp("2024-01-05 12:00:00", None))
        assert pd.notna(parse_timestamp("2024-01-05 12:00:00", "America/Sao_Paulo"))
        # RSS atualizado sem campo published: nao cria publicacao ficticia.
        rss_fixture = rss_entries_to_frame([
            {"title": "Feed", "summary": "resumo HTML <b>original</b>",
             "updated": "2024-01-09T12:00:00Z", "link": "https://exemplo.org/rss"}
        ], {"id": "rss_fixture", "language": "pt"})
        assert pd.isna(rss_fixture.iloc[0]["published_at"])
        assert rss_fixture.iloc[0]["updated_at"] == "2024-01-09T12:00:00Z"
        assert rss_fixture.iloc[0]["text"] == "resumo HTML <b>original</b>"
        summary(d)
        try:
            import pyarrow  # noqa: F401
        except ImportError:
            print("PARQUET: NAO TESTADO (pyarrow indisponivel neste ambiente)")
        else:
            dest = root / "staging" / "cd02_v1_1"
            publish(root, dest, d, sources, to_archive, config_path=None)
            assert len(pd.read_parquet(dest / "24_corpus_textual.parquet")) == 8
            assert len(pd.read_parquet(dest / "24_corpus_textual_canonico.parquet")) == 5
            persisted_bridge = pd.read_parquet(dest / "24_documento_ocorrencias.parquet")
            assert len(persisted_bridge) == 8
            assert set(BRIDGE_COLUMNS) == set(persisted_bridge.columns)
            assert persisted_bridge["canonical_document_id"].isin(
                pd.read_parquet(dest / "24_corpus_textual_canonico.parquet")["document_id"]
            ).all()
            assert digest_file(dest / next(x for x in to_archive if x.startswith("raw/documents/"))) == before_original
            try:
                publish(root, dest, d, sources, to_archive, config_path=None)
            except FileExistsError:
                pass
            else:
                raise AssertionError("Sobrescrita nao foi bloqueada")
            print("PARQUET, ARQUIVAMENTO E BLOQUEIO DE SOBRESCRITA: OK")
        assert digest_file(csv_path) == before_csv
        assert digest_file(news_csv) == before_news
        assert digest_file(original) == before_original
        print("CD02-TESTE: APROVADO (fontes e projeto real nao foram alterados)")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", help="testes offline sinteticos")
    parser.add_argument("--write", action="store_true", help="publicar em diretorio novo")
    parser.add_argument("--allow-network", action="store_true", help="autoriza buscar RSS")
    parser.add_argument("--config", default="config/fontes_textuais.yaml")
    parser.add_argument("--output-dir", default="data/text_corpus/staging/cd02_v1_1")
    args = parser.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    root = SCRIPT_ROOT.resolve()
    config_path = relative_file(root, args.config)
    cfg = load_config(config_path)
    d, sources, to_archive = ingest(root, cfg, allow_network=args.allow_network)
    summary(d)
    if not args.write:
        print("PRE-VISUALIZACAO: nenhuma saida gravada")
        return 0
    dest = Path(args.output_dir)
    dest = dest if dest.is_absolute() else root / dest
    if not dest.resolve().is_relative_to(root):
        raise ValueError("Diretorio de saida fora do projeto")
    publish(root, dest, d, sources, to_archive, config_path=config_path)
    print("PUBLICADO EM:", dest)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, FileExistsError, RuntimeError, AssertionError) as exc:
        print(f"CD02: {exc}", file=sys.stderr)
        raise SystemExit(2)
