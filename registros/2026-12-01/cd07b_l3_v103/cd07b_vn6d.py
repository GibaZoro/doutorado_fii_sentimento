#!/usr/bin/env python3
"""CD07b, V-N6d: conferencia manual do texto das noticias depois da limpeza 1.0.3 (cd07b_textos_v5), em duas etapas.

Proposta: claude/proposta_cd07b_limpeza_103_v1.md, aprovada com "ok P1a, P2a e P3a" em 01/12/2026, 18h42 (P3a).
  - le a staging/cd07b_textos_v5 (limpeza 1.0.3, conferida pelo manifesto, com a V-E2e aprovada);
  - populacao: paginas do corpus (HTML, sem erro, janela dentro ou sem data) com escopo 'principal' na v5 (sem capitalizo
    e daytradebrasil, que a P1a passou para 'secundario'), SEM as paginas sorteadas na V-N6, na V-N6b e na V-N6c;
  - 60 paginas, com o algoritmo de alocacao da V-N6c (1 por fonte e o resto proporcional ao volume, pelos maiores
    restos) e semente nova, 20261204, fixada antes do sorteio; sem extras e sem video; depois, a ordem das 60 e sorteada;
  - plano de amostragem dupla (P3a; Dodge e Romig 1959; ISO 28592:2017; NIST/SEMATECH 6.2.4), com o criterio de sempre
    (ok = completo sim e lixo nao; proporcao >= 0,90 e Wilson inferior >= 0,80):
      etapa 1, itens 001 a 030: APROVADA se o criterio vale com 30 (29 ou 30 ok); REPROVADA se nem com as 30 da etapa 2
        todas ok o criterio valeria com 60 (6 ou mais falhas); nos outros casos, CONTINUAR;
      etapa 2, itens 031 a 060 (so depois de CONTINUAR): o criterio com as 60;
  - mesma pagina da V-N6c (lembrete e instrucoes), sem as partes de video; a pagina da etapa 2 so e gerada quando a
    etapa 1 manda continuar.

Subcomandos (sem --write, so previa; nada e gravado):
  sortear             le a v5, sorteia as 60, grava a amostra (sem texto) e a pagina da etapa 1 (com texto, so no WSL)
  avaliar --etapa 1   le cd07b_vn6d_etapa1_rotulos.csv; grava staging/cd07b_vn6d_etapa1; com decisao final, grava tambem
                      staging/cd07b_vn6d; com CONTINUAR, gera a pagina da etapa 2 (staging/cd07b_vn6d_etapa2_pagina)
  avaliar --etapa 2   le cd07b_vn6d_etapa2_rotulos.csv; junta com a etapa 1 e grava staging/cd07b_vn6d
O resultado final fica em staging/cd07b_vn6d/cd07b_vn6d_resumo.txt, na linha "V-N6d: APROVADA" ou "V-N6d: REPROVADA".
D2: o texto das noticias fica so no WSL. As paginas HTML e os arquivos de observacoes nao vao para o espelho.
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import gzip
import hashlib
import html as htmllib
import importlib.util
import io
import json
import math
import os
import random
import re
import shutil
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

VERSAO = "CD07b_VN6d"
REVISAO = "1.0.0"
SHA_COLETOR = "b11ae1a58a62dfe9141eb45a18db6bd57fb29fa8830a976c461b25e7488a3522"   # coletor 1.2.0
COLETOR_PADRAO = "scripts/cd07b_coletar_portais.py"
TEXTOS_PADRAO = "data/text_corpus/staging/cd07b_textos_v5"
VERSAO_TEXTOS = "CD07b_limpeza_v1"
AMOSTRA_PADRAO = "data/text_corpus/staging/cd07b_vn6d_amostra"
ETAPA1_PADRAO = "data/text_corpus/staging/cd07b_vn6d_etapa1"
PAGINA2_PADRAO = "data/text_corpus/staging/cd07b_vn6d_etapa2_pagina"
FINAL_PADRAO = "data/text_corpus/staging/cd07b_vn6d"
MAN_AMOSTRA = "cd07b_vn6d_amostra_manifesto.json"
MAN_ETAPA1 = "cd07b_vn6d_etapa1_manifesto.json"
MAN_PAGINA2 = "cd07b_vn6d_etapa2_pagina_manifesto.json"
MAN_FINAL = "cd07b_vn6d_manifesto.json"
SEMENTE = 20261204
N_TOTAL = 60
N_ETAPA = 30
AMOSTRAS_ANTERIORES = ("data/text_corpus/staging/cd07b_vn6_v1_amostra/cd07b_vn6_amostra.csv",
                       "data/text_corpus/staging/cd07b_vn6b_amostra/cd07b_vn6_amostra.csv",
                       "data/text_corpus/staging/cd07b_vn6c_amostra/cd07b_vn6_amostra.csv")
LIMIAR_P = 0.90
LIMIAR_WILSON = 0.80
Z95 = 1.959963984540054
JANELAS_NO_CORPUS = ("dentro", "sem_data")
CAMPOS_AMOSTRA = ["item", "etapa", "fonte", "url", "url_final", "janela", "data_publicacao_utc", "n_chars", "n_chars_v4",
                  "l3_ancora_cauda", "l3_chars_removidos", "l3_trava", "l1_chars_removidos", "escopo",
                  "sha256_normalizado", "warc_arquivo", "warc_posicao", "warc_tamanho"]
CAMPOS_ALOCACAO = ["fonte", "paginas_extraidas", "populacao", "fora_janela", "sem_texto_ou_erro", "fora_do_principal",
                   "excluidas_anteriores", "n_amostra", "n_etapa1", "peso"]
RESPOSTAS = {"completo": ("sim", "nao", "nao_noticia"), "lixo": ("nao", "sim"), "titulo_ok": ("sim", "nao")}
CAMPOS_RESULTADO = ["item", "etapa", "fonte", "url", "completo", "lixo", "titulo_ok", "ok"]
CAMPOS_POR_FONTE = ["fonte", "n", "ok", "incompleto", "com_lixo", "nao_noticia", "titulo_errado", "proporcao_ok"]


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


def json_bytes(obj) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n").encode("utf-8")


def csv_bytes(linhas: list[dict], campos: list[str]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=campos, quoting=csv.QUOTE_ALL, lineterminator="\r\n", extrasaction="ignore")
    w.writeheader()
    w.writerows(linhas)
    return ("﻿" + buf.getvalue()).encode("utf-8")


def ler_csv(p: Path) -> list[dict]:
    with p.open(encoding="utf-8-sig", newline="") as f:
        return [dict(r) for r in csv.DictReader(f)]


def wilson(k: int, n: int, z: float = Z95) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    p = k / n
    c = z * z
    meio = (p + c / (2 * n)) / (1 + c / n)
    larg = z * math.sqrt(p * (1 - p) / n + c / (4 * n * n)) / (1 + c / n)
    return meio - larg, meio + larg


def criterio(k: int, n: int) -> bool:
    return n > 0 and k / n >= LIMIAR_P and wilson(k, n)[0] >= LIMIAR_WILSON


def minimo_ok(n: int) -> int:
    """Menor numero de paginas ok com que o criterio vale em n paginas."""
    return next(k for k in range(n + 1) if criterio(k, n))


def decisao_etapa1(k1: int) -> str:
    if criterio(k1, N_ETAPA):
        return "APROVADA"
    if k1 + (N_TOTAL - N_ETAPA) < minimo_ok(N_TOTAL):
        return "REPROVADA"
    return "CONTINUAR"


def publicar(raiz: Path, destino_rel: str, arquivos: dict[str, bytes], manifesto: dict, nome_manifesto: str) -> Path:
    destino = (raiz / destino_rel).resolve()
    if not str(destino).startswith(str(raiz.resolve()) + os.sep):
        raise SystemExit("Destino fora da raiz do projeto")
    if destino.exists():
        raise SystemExit(f"Saida existente, sem sobrescrita: {destino}. Nada foi gravado.")
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=".vn6d_tmp_", dir=destino.parent))
    try:
        for nome, dados in arquivos.items():
            (tmp / nome).write_bytes(dados)
        manifesto = dict(manifesto)
        manifesto["outputs_sha256"] = {p.name: sha256_arquivo(p) for p in sorted(tmp.iterdir()) if p.is_file()}
        (tmp / nome_manifesto).write_bytes(json_bytes(manifesto))
        os.rename(tmp, destino)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    return destino


def conferir_pasta(pasta: Path, nome_manifesto: str, arquivos: tuple[str, ...]) -> dict:
    man_p = pasta / nome_manifesto
    if not man_p.exists():
        raise SystemExit(f"Manifesto ausente: {man_p}. Nada foi gravado.")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    for nome in arquivos:
        p = pasta / nome
        if not p.exists() or sha256_arquivo(p) != man.get("outputs_sha256", {}).get(nome):
            raise SystemExit(f"{nome} ausente ou diferente do manifesto de {pasta.name}. Nada foi gravado.")
    man["_sha256_manifesto"] = sha256_arquivo(man_p)
    return man


def carregar_coletor(caminho: Path, sha_esperado: str | None):
    """Usa o coletor 1.2.0 instalado como biblioteca (leitura do WARC e decodificacao do HTML), conferido pelo sha256."""
    if not caminho.exists():
        raise SystemExit(f"Coletor nao encontrado: {caminho}")
    sha = sha256_arquivo(caminho)
    if sha_esperado and sha != sha_esperado:
        raise SystemExit(f"Coletor com sha256 inesperado ({sha[:12]}...); esperado o 1.2.0 ({sha_esperado[:12]}...).")
    spec = importlib.util.spec_from_file_location("cd07b_coletor_vn6d", caminho)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, sha


def ler_textos(pasta: Path) -> tuple[pd.DataFrame, dict, str]:
    man = conferir_pasta(pasta, "cd07b_textos_manifesto.json", ("cd07b_textos_meta.csv", "cd07b_textos.parquet"))
    if (man.get("versao") != VERSAO_TEXTOS or str(man.get("revisao_script")) != "1.0.3"
            or str(man.get("ve2e_aprovada")) != "1"):
        raise SystemExit("A publicacao lida nao e a limpeza 1.0.3 com a V-E2e aprovada (cd07b_textos_v5). Nada foi gravado.")
    meta = pd.read_csv(pasta / "cd07b_textos_meta.csv", dtype=str, keep_default_na=False, encoding="utf-8-sig")
    if "escopo" not in meta.columns or not set(meta["escopo"]) <= {"principal", "video", "secundario"}:
        raise SystemExit("A tabela da limpeza nao tem os escopos da 1.0.3 (principal, video, secundario). Nada foi gravado.")
    return meta, man, man["_sha256_manifesto"]


# ----------------------------------------------------------------- populacao, alocacao e sorteio

def _flag(v) -> bool:
    return str(v).strip() not in ("", "0", "0.0", "False", "false", "nan")


def corpus(meta: pd.DataFrame) -> pd.DataFrame:
    com_texto = ~meta["nao_html"].map(_flag) & (meta["erro_extracao"].str.strip() == "")
    return meta[com_texto & meta["janela"].isin(JANELAS_NO_CORPUS)].copy()


def ler_anteriores(raiz: Path) -> tuple[set[str], dict[str, str]]:
    """URLs das amostras da V-N6, V-N6b e V-N6c (todos os estratos): ficam fora da V-N6d."""
    urls, shas = set(), {}
    for rel in AMOSTRAS_ANTERIORES:
        p = raiz / rel
        if not p.exists():
            raise SystemExit(f"Amostra anterior nao encontrada: {rel}. Sem ela, a V-N6d nao fica independente. "
                             "Nada foi gravado.")
        lidas = {r["url"] for r in ler_csv(p)}
        if not lidas:
            raise SystemExit(f"Amostra anterior vazia: {rel}. Nada foi gravado.")
        urls |= lidas
        shas[rel] = sha256_arquivo(p)
    return urls, shas


def alocar(contagens: dict[str, int], n_total: int = N_TOTAL) -> dict[str, int]:
    """Como na V-N6c: 1 por fonte com pagina; o resto pelos maiores restos (Hamilton), proporcional ao tamanho."""
    fontes = sorted(f for f, n in contagens.items() if n > 0)
    if not fontes:
        return {}
    if len(fontes) > n_total:
        raise SystemExit(f"{len(fontes)} fontes para {n_total} paginas: nao cabe 1 por fonte.")
    aloc = {f: 1 for f in fontes}
    resto = min(n_total, sum(contagens[f] for f in fontes)) - len(fontes)
    while resto > 0:
        livres = [f for f in fontes if aloc[f] < contagens[f]]
        tot = sum(contagens[f] for f in livres)
        quotas = {f: resto * contagens[f] / tot for f in livres}
        cheios = {f: min(int(math.floor(q)), contagens[f] - aloc[f]) for f, q in quotas.items()}
        dados = sum(cheios.values())
        for f, k in cheios.items():
            aloc[f] += k
        faltam = resto - dados
        ordem = sorted(livres, key=lambda f: (-(quotas[f] - math.floor(quotas[f])), f))
        for f in ordem:
            if faltam == 0:
                break
            if aloc[f] < contagens[f]:
                aloc[f] += 1
                faltam -= 1
        resto = faltam
        if resto > 0 and all(aloc[f] >= contagens[f] for f in fontes):
            break
    return aloc


def _rng_fonte(fonte: str) -> random.Random:
    return random.Random(int(sha256_bytes(f"{SEMENTE}:{fonte}".encode("utf-8"))[:16], 16))


def sortear(pop: pd.DataFrame, aloc: dict[str, int]) -> list[dict]:
    itens = []
    for fonte in sorted(aloc):
        urls = sorted(pop.loc[pop["fonte"] == fonte, "url"])
        itens += [{"fonte": fonte, "url": u} for u in _rng_fonte(fonte).sample(urls, aloc[fonte])]
    random.Random(SEMENTE).shuffle(itens)
    for i, x in enumerate(itens, 1):
        x["item"] = f"{i:03d}"
        x["etapa"] = "1" if i <= N_ETAPA else "2"
    return itens


def montar_amostra(meta: pd.DataFrame, anteriores: set[str]) -> tuple[list[dict], list[dict]]:
    corp = corpus(meta)
    livres = corp[~corp["url"].isin(anteriores)]
    pop = livres[livres["escopo"] == "principal"].copy()
    cont = Counter(pop["fonte"])
    aloc = alocar(dict(cont))
    itens = sortear(pop, aloc)
    por_url = {r["url"]: r for r in pop.to_dict("records")}
    for x in itens:
        r = por_url[x["url"]]
        for k in CAMPOS_AMOSTRA:
            if k not in x:
                x[k] = r.get(k, "")
    tot = sum(cont.values())
    por_fonte_meta = Counter(meta["fonte"])
    fora = Counter(meta.loc[~meta["janela"].isin(JANELAS_NO_CORPUS), "fonte"])
    sem = Counter(meta.loc[meta["nao_html"].map(_flag) | (meta["erro_extracao"].str.strip() != ""), "fonte"])
    fora_p = Counter(corp.loc[corp["escopo"] != "principal", "fonte"])
    exc = Counter(corp.loc[corp["url"].isin(anteriores) & (corp["escopo"] == "principal"), "fonte"])
    alocacao = []
    for f in sorted(set(por_fonte_meta) | set(cont)):
        alocacao.append({"fonte": f, "paginas_extraidas": por_fonte_meta.get(f, 0), "populacao": cont.get(f, 0),
                         "fora_janela": fora.get(f, 0), "sem_texto_ou_erro": sem.get(f, 0),
                         "fora_do_principal": fora_p.get(f, 0), "excluidas_anteriores": exc.get(f, 0),
                         "n_amostra": aloc.get(f, 0), "n_etapa1": sum(1 for x in itens if x["fonte"] == f and x["etapa"] == "1"),
                         "peso": round(cont.get(f, 0) / tot, 6) if tot else ""})
    return itens, alocacao


# ----------------------------------------------------------------- pagina HTML

def _json_script(obj) -> str:
    return json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def original_html(col, raiz: Path, x: dict) -> tuple[str, str]:
    """HTML original do WARC, pronto para o quadro (sem scripts e com <base>), e o texto visivel dele (como na V-N6c)."""
    try:
        cab, bloco = col.ler_registro_warc(raiz / x["warc_arquivo"], int(x["warc_posicao"]), int(x["warc_tamanho"]))
    except Exception as e:
        return "", f"[nao foi possivel ler o WARC: {type(e).__name__}]"
    cabs, _, payload = bloco.partition(b"\r\n\r\n")
    cabs_t = cabs.decode("utf-8", errors="replace")
    enc = col._cabecalho(cabs_t, "Content-Encoding").strip().lower()
    if enc in ("gzip", "x-gzip"):
        payload = gzip.decompress(payload)
    html_txt, _ = col.decodificar_html(payload, col._cabecalho(cabs_t, "Content-Type"))
    limpo = re.sub(r"(?is)<script\b.*?</script\s*>", "", html_txt)
    limpo = re.sub(r"(?is)<meta[^>]+http-equiv\s*=\s*[\"']?refresh[^>]*>", "", limpo)
    base = f'<base href="{htmllib.escape(x.get("url_final") or x["url"], quote=True)}" target="_blank">'
    if re.search(r"(?is)<head[^>]*>", limpo):
        limpo = re.sub(r"(?is)(<head[^>]*>)", lambda m: m.group(1) + base, limpo, count=1)
    else:
        limpo = base + limpo
    visivel = ""
    try:
        import lxml.html
        raiz_html = lxml.html.document_fromstring(re.sub(r"^\s*<\?xml[^>]*\?>", "", html_txt))
        for el in raiz_html.xpath("//script|//style|//noscript|//template|//svg"):
            el.drop_tree()
        linhas = [re.sub(r"[ \t\r\f\v]+", " ", s).strip() for s in raiz_html.text_content().split("\n")]
        visivel = "\n".join(s for s in linhas if s)
    except Exception as e:
        visivel = f"[texto visivel indisponivel: {type(e).__name__}]"
    return limpo, visivel


PAGINA = r"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<title>V-N6d, etapa __ETAPA__: conferencia do texto das noticias (v5)</title>
<style>
 body{font-family:system-ui,Segoe UI,Arial,sans-serif;margin:0;background:#f4f4f4;color:#222}
 header{background:#fff;padding:10px 16px;border-bottom:1px solid #ccc;position:sticky;top:0;z-index:2}
 h1{font-size:17px;margin:0 0 4px} .pequeno{font-size:13px;color:#555}
 .barra{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:6px}
 button{font-size:14px;padding:5px 12px;cursor:pointer} .feito{color:#1a7f37;font-weight:600}
 main{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:10px;height:calc(100vh - 300px)}
 .col{background:#fff;border:1px solid #ccc;display:flex;flex-direction:column;min-height:0}
 .col h2{font-size:14px;margin:0;padding:6px 10px;background:#eee;border-bottom:1px solid #ccc}
 .rolar{overflow:auto;padding:10px;flex:1} pre{white-space:pre-wrap;font-family:Georgia,serif;font-size:15px;line-height:1.45;margin:0}
 iframe{border:0;width:100%;height:100%;flex:1;background:#fff}
 form{background:#fff;border-top:1px solid #ccc;padding:8px 16px;font-size:14px}
 fieldset{border:0;margin:0 28px 4px 0;padding:0;display:inline-block;vertical-align:top} legend{font-weight:600;padding:0}
 .obs{display:block;margin-right:0}
 label{margin-right:14px} textarea{width:100%;height:34px}
 #instr{display:none;background:#fffbe6;border:1px solid #e0c96b;padding:8px 12px;margin-top:6px;font-size:13px}
 #lembrete{background:#eef6ff;border:1px solid #9cc3e6;padding:5px 10px;margin-top:6px;font-size:13px;line-height:1.4}
 #etapa{background:#eaf6ec;border:1px solid #8fc79a;padding:4px 10px;margin-top:6px;font-size:13px}
</style></head><body>
<header>
 <h1>V-N6d: o texto extraído está completo e sem lixo?</h1>
 <div class="pequeno">Amostra __AMOSTRA_CURTA__ · __N__ páginas nesta etapa · respostas guardadas neste navegador · <a href="#" id="verinstr">instruções</a></div>
 <div id="etapa"><b>Etapa __ETAPA__: itens __PRIMEIRO__ a __ULTIMO__.</b> __TEXTO_ETAPA__</div>
 <div id="instr">
  <b>Completo:</b> o texto extraído (à esquerda) traz todo o texto da notícia que está na página, do primeiro ao último parágrafo, sem cortes. Título, subtítulo, autor, data e legendas de foto podem faltar.<br>
  <b>Notícia com vídeo:</b> o vídeo não é texto. Se a página traz um vídeo e texto, marque "completo" quando todo o texto escrito da notícia estiver no extraído.<br>
  <b>Lixo:</b> há no texto extraído algo que não é o corpo da notícia: menu, rodapé, "leia também" e chamada para outra notícia, rótulo "Publicidade", anúncio de corretora ou de curso, convite para newsletter, canal ou redes sociais, comentários de leitores, trecho de outra notícia, tabela de cotações solta. Título, subtítulo, autor, data e legendas de foto não contam como lixo. Aviso legal depois de opinião ou análise ("este conteúdo não constitui recomendação de investimento") e cotações num resumo de mercado <b>não</b> são lixo.<br>
  <b>Não é notícia:</b> a página original é uma lista, uma página de dados, um vídeo sem notícia em texto ou um erro.<br>
  <b>Título:</b> o título mostrado é o título da notícia.<br>
  À direita está a página original guardada na coleta, sem os scripts (algumas páginas aparecem sem estilo). Se o quadro estiver ruim, use "Ver o texto da página original" ou abra o endereço no site.
 </div>
 <div id="lembrete"><b>Lembrete.</b> <b>É lixo:</b> "leia também" e chamada para outra notícia; rótulo "Publicidade"; convite para newsletter, canal ou redes sociais; anúncio de corretora ou de curso. <b>Não é lixo:</b> aviso legal depois de opinião ou análise; cotações num resumo de mercado.</div>
 <div class="barra">
  <button id="ant">◀ Anterior</button><b id="pos"></b><button id="prox">Próxima ▶</button>
  <span id="cont" class="pequeno"></span><span class="pequeno">(setas ← → do teclado também navegam)</span>
  <button id="baixar">Baixar respostas (CSV)</button>
  <span class="pequeno">Fonte: <b id="fonte"></b> · <a id="link" href="#" target="_blank" rel="noopener noreferrer">abrir no site</a> · publicação: <span id="data"></span></span>
 </div>
</header>
<main>
 <div class="col"><h2>Texto extraído</h2><div class="rolar"><pre id="titulo" style="font-weight:700;margin-bottom:10px"></pre><pre id="texto"></pre></div></div>
 <div class="col"><h2>Página original <button id="alternar" style="font-size:12px;padding:1px 8px">Ver o texto da página original</button></h2>
  <iframe id="quadro" sandbox="" referrerpolicy="no-referrer"></iframe>
  <div class="rolar" id="visivel" style="display:none"><pre id="visiveltxt"></pre></div></div>
</main>
<form id="form">
 <fieldset><legend>1. O texto extraído está completo?</legend>
  <label><input type="radio" name="completo" value="sim"> sim</label><label><input type="radio" name="completo" value="nao"> não</label><label><input type="radio" name="completo" value="nao_noticia"> a página não é uma notícia</label></fieldset>
 <fieldset><legend>2. O texto extraído tem lixo?</legend>
  <label><input type="radio" name="lixo" value="nao"> não</label><label><input type="radio" name="lixo" value="sim"> sim</label></fieldset>
 <fieldset><legend>3. O título está certo?</legend>
  <label><input type="radio" name="titulo_ok" value="sim"> sim</label><label><input type="radio" name="titulo_ok" value="nao"> não</label></fieldset>
 <fieldset class="obs"><legend>Observação (opcional)</legend><textarea name="observacao"></textarea></fieldset>
</form>
__DADOS__
<script>
"use strict";
const AMOSTRA = "__AMOSTRA__", ETAPA = "__ETAPA__";
const ITENS = JSON.parse(document.getElementById("indice").textContent);
const CHAVE = "cd07b_vn6d_" + AMOSTRA + "_etapa" + ETAPA;
let resp = {};
try { resp = JSON.parse(localStorage.getItem(CHAVE) || "{}"); } catch (e) { resp = {}; }
let atual = 0;
function salvar() { try { localStorage.setItem(CHAVE, JSON.stringify(resp)); } catch (e) {} }
function dado(id) { return JSON.parse(document.getElementById(id).textContent); }
const CAMPOS = ["completo", "lixo", "titulo_ok"];
function respondida(x) { const r = resp[x.item]; return !!r && CAMPOS.every(c => !!r[c]); }
function contar() {
  const n = ITENS.filter(respondida).length;
  const c = document.getElementById("cont");
  c.textContent = n + " de " + ITENS.length + " respondidas";
  c.className = n === ITENS.length ? "feito" : "pequeno";
}
function mostrar(i) {
  atual = Math.max(0, Math.min(ITENS.length - 1, i));
  const x = ITENS[atual], d = dado("d" + x.item);
  document.getElementById("pos").textContent = "Página " + (atual + 1) + " de " + ITENS.length + " (item " + x.item + ")";
  document.getElementById("fonte").textContent = x.fonte;
  const a = document.getElementById("link"); a.href = x.url; a.textContent = "abrir no site";
  document.getElementById("data").textContent = d.data || "sem data";
  document.getElementById("titulo").textContent = d.titulo || "[sem título]";
  document.getElementById("texto").textContent = d.texto || "[sem texto]";
  document.getElementById("quadro").srcdoc = d.original || "<p>Página original indisponível.</p>";
  document.getElementById("visiveltxt").textContent = d.visivel || "";
  const f = document.getElementById("form"), r = resp[x.item] || {};
  for (const nome of CAMPOS) {
    for (const el of f.querySelectorAll("input[name=" + nome + "]")) el.checked = (r[nome] === el.value);
  }
  f.observacao.value = r.observacao || "";
  contar();
}
document.getElementById("form").addEventListener("change", ev => {
  const x = ITENS[atual], f = document.getElementById("form");
  const r = resp[x.item] || {};
  for (const nome of CAMPOS) {
    const el = f.querySelector("input[name=" + nome + "]:checked"); if (el) r[nome] = el.value;
  }
  r.observacao = f.observacao.value;
  resp[x.item] = r; salvar(); contar();
});
document.getElementById("form").observacao.addEventListener("input", () => {
  const x = ITENS[atual]; const r = resp[x.item] || {};
  r.observacao = document.getElementById("form").observacao.value; resp[x.item] = r; salvar();
});
document.getElementById("ant").onclick = () => mostrar(atual - 1);
document.getElementById("prox").onclick = () => mostrar(atual + 1);
document.getElementById("verinstr").onclick = ev => { ev.preventDefault(); const s = document.getElementById("instr"); s.style.display = s.style.display === "block" ? "none" : "block"; };
document.getElementById("alternar").onclick = () => {
  const q = document.getElementById("quadro"), v = document.getElementById("visivel"), b = document.getElementById("alternar");
  const ver = v.style.display === "none";
  v.style.display = ver ? "block" : "none"; q.style.display = ver ? "none" : "block";
  b.textContent = ver ? "Ver a página original" : "Ver o texto da página original";
};
function q(s) { return '"' + String(s == null ? "" : s).replace(/"/g, '""') + '"'; }
document.getElementById("baixar").onclick = () => {
  const linhas = [["item","url","fonte","etapa","completo","lixo","titulo_ok","observacao","amostra_sha256"].map(q).join(",")];
  for (const x of ITENS) {
    const r = resp[x.item] || {};
    linhas.push([x.item, x.url, x.fonte, ETAPA, r.completo || "", r.lixo || "", r.titulo_ok || "", r.observacao || "", AMOSTRA].map(q).join(","));
  }
  const blob = new Blob(["﻿" + linhas.join("\r\n") + "\r\n"], {type: "text/csv;charset=utf-8"});
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "cd07b_vn6d_etapa" + ETAPA + "_rotulos.csv";
  document.body.appendChild(a); a.click(); a.remove();
};
document.addEventListener("keydown", ev => {
  if (ev.target && ev.target.tagName === "TEXTAREA") return;
  if (ev.key !== "ArrowRight" && ev.key !== "ArrowLeft") return;
  ev.preventDefault();   // sem isso, a seta tambem trocaria a opcao marcada no grupo em foco
  if (document.activeElement) document.activeElement.blur();
  mostrar(atual + (ev.key === "ArrowRight" ? 1 : -1));
});
mostrar(0);
</script></body></html>
"""

TEXTO_ETAPA = {
    "1": "Se 29 ou 30 estiverem ok, a conferência termina aqui. Se 6 ou mais não estiverem ok, também. Nos outros casos, "
         "o avaliar gera a página da etapa 2 (itens 031 a 060).",
    "2": "A etapa 1 mandou continuar. O resultado final usa as 60 páginas (pelo menos 55 ok).",
}


def montar_pagina(itens: list[dict], textos: dict[str, dict], originais: dict[str, tuple[str, str]], amostra_sha: str,
                  etapa: str) -> str:
    indice = [{"item": x["item"], "url": x["url"], "fonte": x["fonte"]} for x in itens]
    blocos = [f'<script type="application/json" id="indice">{_json_script(indice)}</script>']
    for x in itens:
        t = textos.get(x["url"], {})
        orig, vis = originais.get(x["url"], ("", ""))
        d = {"titulo": t.get("titulo", ""), "texto": t.get("texto", ""), "original": orig, "visivel": vis,
             "data": (x.get("data_publicacao_utc") or "")[:16].replace("T", " ")}
        blocos.append(f'<script type="application/json" id="d{x["item"]}">{_json_script(d)}</script>')
    return (PAGINA.replace("__DADOS__", "\n".join(blocos)).replace("__AMOSTRA_CURTA__", amostra_sha[:12])
            .replace("__AMOSTRA__", amostra_sha).replace("__N__", str(len(itens))).replace("__ETAPA__", etapa)
            .replace("__PRIMEIRO__", itens[0]["item"]).replace("__ULTIMO__", itens[-1]["item"])
            .replace("__TEXTO_ETAPA__", TEXTO_ETAPA[etapa]))


def gerar_pagina(raiz: Path, col, pasta_textos: Path, itens: list[dict], amostra_sha: str, etapa: str) -> bytes:
    sel = [x for x in itens if x["etapa"] == etapa]
    urls = {x["url"] for x in sel}
    df = pd.read_parquet(pasta_textos / "cd07b_textos.parquet", columns=["url", "titulo", "texto"])
    textos = {r["url"]: r for r in df[df["url"].isin(urls)].to_dict("records")}
    if set(textos) != urls:
        raise SystemExit("Paginas da amostra sem texto no parquet. Nada foi gravado.")
    originais = {x["url"]: original_html(col, raiz, x) for x in sel}
    return montar_pagina(sel, textos, originais, amostra_sha, etapa).encode("utf-8")


# ----------------------------------------------------------------- sortear

def executar_sortear(a: argparse.Namespace) -> int:
    raiz = Path(a.root).resolve()
    col, sha_col = carregar_coletor(raiz / a.coletor, SHA_COLETOR)
    pasta = raiz / a.textos
    meta, man_textos, sha_man_textos = ler_textos(pasta)
    anteriores, shas_anteriores = ler_anteriores(raiz)
    itens, alocacao = montar_amostra(meta, anteriores)
    pop_n = sum(int(r["populacao"]) for r in alocacao)
    exc_n = sum(int(r["excluidas_anteriores"]) for r in alocacao)
    print(f"{'PREVIA ' if not a.write else ''}{VERSAO} {REVISAO} (sortear){': nada foi gravado' if not a.write else ''}")
    print(f"textos v5: {len(meta)} paginas; populacao da V-N6d (corpus, escopo principal, fora das amostras da V-N6, V-N6b "
          f"e V-N6c): {pop_n}; paginas do principal excluidas por estarem numa amostra anterior: {exc_n}")
    print(f"amostra: {len(itens)} paginas em {sum(1 for r in alocacao if r['n_amostra'])} fontes; etapa 1: itens 001 a "
          f"{N_ETAPA:03d}; etapa 2: itens {N_ETAPA + 1:03d} a {len(itens):03d} (so se a etapa 1 mandar continuar)")
    for r in alocacao:
        if r["populacao"] or r["n_amostra"]:
            print(f"  {r['fonte']}: populacao {r['populacao']}; amostra {r['n_amostra']} (etapa 1: {r['n_etapa1']}); "
                  f"fora por estar em amostra anterior {r['excluidas_anteriores']}")
    if not a.write:
        print("\nPara gravar a amostra e a pagina da etapa 1: python scripts/cd07b_vn6d.py sortear --write")
        return 0
    amostra_b = csv_bytes(itens, CAMPOS_AMOSTRA)
    amostra_sha = sha256_bytes(amostra_b)
    pagina = gerar_pagina(raiz, col, pasta, itens, amostra_sha, "1")
    arquivos = {"cd07b_vn6d_amostra.csv": amostra_b, "cd07b_vn6d_alocacao.csv": csv_bytes(alocacao, CAMPOS_ALOCACAO),
                "cd07b_vn6d_etapa1_pagina.html": pagina}
    manifesto = {"versao": VERSAO, "revisao_script": REVISAO, "etapa": "sortear", "criado_em_utc": agora_utc(),
                 "script_sha256": sha256_arquivo(Path(__file__).resolve()), "coletor_sha256": sha_col,
                 "textos_manifesto_sha256": sha_man_textos, "textos_pasta": a.textos, "amostra_sha256": amostra_sha,
                 "semente": SEMENTE, "n_total": len(itens), "n_etapa": N_ETAPA, "populacao": pop_n,
                 "excluidas_anteriores": exc_n, "amostras_anteriores_sha256": shas_anteriores,
                 "janelas_no_corpus": list(JANELAS_NO_CORPUS),
                 "criterio": {"ok": "completo == sim e lixo == nao", "proporcao_minima": LIMIAR_P,
                              "wilson_inferior_minimo": LIMIAR_WILSON,
                              "plano": f"duas etapas de {N_ETAPA}: etapa 1 aprova com {minimo_ok(N_ETAPA)} ou mais ok, "
                                       f"reprova com {N_ETAPA - (minimo_ok(N_TOTAL) - (N_TOTAL - N_ETAPA)) + 1} ou mais "
                                       f"falhas; senao, etapa 2 e o criterio com {N_TOTAL} ({minimo_ok(N_TOTAL)} ou mais ok)"},
                 "proposta": "claude/proposta_cd07b_limpeza_103_v1.md; ok em 01/12/2026, 18h42 (P3a)",
                 "texto_so_no_wsl": "cd07b_vn6d_etapa1_pagina.html (D2); os outros arquivos nao tem texto"}
    pub = publicar(raiz, a.saida or AMOSTRA_PADRAO, arquivos, manifesto, MAN_AMOSTRA)
    print(f"\namostra sha256: {amostra_sha}")
    print(f"Publicado em {pub.relative_to(raiz)}")
    print(f"Pagina da etapa 1: {(pub / 'cd07b_vn6d_etapa1_pagina.html').relative_to(raiz)}")
    return 0


# ----------------------------------------------------------------- avaliar

def conferir_rotulos(itens: list[dict], rotulos: list[dict], amostra_sha: str, etapa: str) -> tuple[list[dict], list[str]]:
    alvo = {x["item"]: x for x in itens if x["etapa"] == etapa}
    erros, vistos, linhas = [], set(), []
    for r in rotulos:
        it = r.get("item", "")
        if it not in alvo:
            erros.append(f"item {it!r} nao pertence a etapa {etapa} da amostra")
            continue
        if it in vistos:
            erros.append(f"item {it} repetido")
            continue
        vistos.add(it)
        x = alvo[it]
        if r.get("url") != x["url"]:
            erros.append(f"item {it}: url diferente da amostra")
        if r.get("amostra_sha256") != amostra_sha:
            erros.append(f"item {it}: respostas de outra amostra")
        if str(r.get("etapa", "")) != etapa:
            erros.append(f"item {it}: respostas de outra etapa")
        for campo, validos in RESPOSTAS.items():
            if r.get(campo, "") not in validos:
                erros.append(f"item {it}: {campo} sem resposta valida ({r.get(campo, '')!r})")
        linhas.append({"item": it, "etapa": etapa, "fonte": x["fonte"], "url": x["url"], "completo": r.get("completo", ""),
                       "lixo": r.get("lixo", ""), "titulo_ok": r.get("titulo_ok", ""),
                       "observacao": r.get("observacao", ""), "ok": int(r.get("completo") == "sim" and r.get("lixo") == "nao")})
    faltam = sorted(set(alvo) - vistos)
    if faltam:
        erros.append(f"{len(faltam)} itens sem resposta: {', '.join(faltam[:10])}{'...' if len(faltam) > 10 else ''}")
    linhas.sort(key=lambda r: r["item"])
    return linhas, erros


def por_fonte(linhas: list[dict]) -> list[dict]:
    out = []
    for f in sorted({r["fonte"] for r in linhas}):
        rs = [r for r in linhas if r["fonte"] == f]
        ok = sum(int(r["ok"]) for r in rs)
        out.append({"fonte": f, "n": len(rs), "ok": ok, "incompleto": sum(r["completo"] == "nao" for r in rs),
                    "com_lixo": sum(r["lixo"] == "sim" for r in rs),
                    "nao_noticia": sum(r["completo"] == "nao_noticia" for r in rs),
                    "titulo_errado": sum(r["titulo_ok"] == "nao" for r in rs), "proporcao_ok": round(ok / len(rs), 4)})
    return out


def estimativa_ponderada(linhas: list[dict], alocacao: list[dict]) -> float | None:
    pesos = {r["fonte"]: float(r["peso"] or 0) for r in alocacao}
    fontes = {r["fonte"] for r in linhas}
    if not fontes:
        return None
    soma_p = sum(pesos.get(f, 0.0) for f in fontes)
    tot = sum(pesos.get(f, 0.0) * sum(int(r["ok"]) for r in linhas if r["fonte"] == f)
              / sum(1 for r in linhas if r["fonte"] == f) for f in fontes)
    return round(tot / soma_p, 4) if soma_p else None


def texto_resumo(linhas: list[dict], etapa: str, decisao: str, alocacao: list[dict]) -> str:
    n, k = len(linhas), sum(int(r["ok"]) for r in linhas)
    li, ls = wilson(k, n)
    falhas = n - k
    out = [f"{VERSAO} {REVISAO} - etapa {etapa} - {agora_utc()}", "",
           f"paginas avaliadas: {n} (itens {linhas[0]['item']} a {linhas[-1]['item']}); completas e sem lixo: {k} "
           f"({k / n:.4f}); Wilson 95%: {li:.4f} a {ls:.4f}",
           f"criterio (fixado antes): proporcao >= {LIMIAR_P} e Wilson inferior >= {LIMIAR_WILSON}; plano em duas etapas: "
           f"etapa 1 aprova com {minimo_ok(N_ETAPA)} ou mais ok em {N_ETAPA} e reprova com "
           f"{N_ETAPA - (minimo_ok(N_TOTAL) - (N_TOTAL - N_ETAPA)) + 1} ou mais falhas; etapa 2: {minimo_ok(N_TOTAL)} ou "
           f"mais ok em {N_TOTAL}",
           f"motivos: incompleto {sum(r['completo'] == 'nao' for r in linhas)}; lixo {sum(r['lixo'] == 'sim' for r in linhas)}; "
           f"nao e noticia {sum(r['completo'] == 'nao_noticia' for r in linhas)}; titulo errado "
           f"{sum(r['titulo_ok'] == 'nao' for r in linhas)}; nao ok {falhas}",
           f"estimativa ponderada pelo volume das fontes (descritiva): {estimativa_ponderada(linhas, alocacao)}", ""]
    if decisao == "CONTINUAR":
        out.append(f"Etapa 1: CONTINUAR ({k} ok em {N_ETAPA}). Rotule os itens {N_ETAPA + 1:03d} a {N_TOTAL:03d} (etapa 2).")
    else:
        out.append(f"V-N6d: {decisao}")
    out += ["", "Por fonte:"] + [f"  {r['fonte']}: {r['ok']} de {r['n']} ok; incompleto {r['incompleto']}; lixo "
                                 f"{r['com_lixo']}; nao e noticia {r['nao_noticia']}; titulo errado {r['titulo_errado']}"
                                 for r in por_fonte(linhas)]
    return "\n".join(out) + "\n"


def arquivos_resultado(linhas: list[dict], texto: str, nome: str) -> dict[str, bytes]:
    obs = [{"item": r["item"], "fonte": r["fonte"], "url": r["url"], "observacao": r["observacao"]}
           for r in linhas if str(r["observacao"]).strip()]
    return {f"{nome}_resultado.csv": csv_bytes(linhas, CAMPOS_RESULTADO),
            f"{nome}_por_fonte.csv": csv_bytes(por_fonte(linhas), CAMPOS_POR_FONTE),
            f"{nome}_resumo.txt": texto.encode("utf-8"),
            f"{nome}_observacoes_COM_TEXTO.csv": csv_bytes(obs, ["item", "fonte", "url", "observacao"])}


def executar_avaliar(a: argparse.Namespace) -> int:
    raiz = Path(a.root).resolve()
    pasta_a = raiz / a.amostra
    man_a = conferir_pasta(pasta_a, MAN_AMOSTRA, ("cd07b_vn6d_amostra.csv", "cd07b_vn6d_alocacao.csv"))
    if sha256_arquivo(pasta_a / "cd07b_vn6d_amostra.csv") != man_a["amostra_sha256"]:
        raise SystemExit("A amostra nao confere com o sha256 registrado. Nada foi gravado.")
    itens = ler_csv(pasta_a / "cd07b_vn6d_amostra.csv")
    alocacao = ler_csv(pasta_a / "cd07b_vn6d_alocacao.csv")
    if (raiz / a.final).exists():
        raise SystemExit(f"A V-N6d ja tem resultado final ({a.final}). Nada foi gravado.")
    rot_p = Path(a.rotulos)
    if not rot_p.exists():
        raise SystemExit(f"CSV de respostas nao encontrado: {rot_p}")
    etapa = str(a.etapa)
    linhas, erros = conferir_rotulos(itens, ler_csv(rot_p), man_a["amostra_sha256"], etapa)
    if erros:
        print("As respostas nao podem ser avaliadas. Nada foi gravado.")
        for e in erros[:30]:
            print("  - " + e)
        return 2
    base = {"versao": VERSAO, "revisao_script": REVISAO, "criado_em_utc": agora_utc(),
            "script_sha256": sha256_arquivo(Path(__file__).resolve()), "amostra_manifesto_sha256": man_a["_sha256_manifesto"],
            "amostra_sha256": man_a["amostra_sha256"],
            "observacoes_so_no_wsl": "*_observacoes_COM_TEXTO.csv (pode citar trechos das noticias)"}
    if etapa == "1":
        if (raiz / a.etapa1).exists():
            raise SystemExit(f"A etapa 1 ja foi gravada ({a.etapa1}). Nada foi gravado.")
        k1 = sum(r["ok"] for r in linhas)
        dec = decisao_etapa1(k1)
        texto = texto_resumo(linhas, "1", dec, alocacao)
        print(("PREVIA (nada foi gravado)\n" if not a.write else "") + texto)
        if not a.write:
            print(f"Para gravar: python scripts/cd07b_vn6d.py avaliar --etapa 1 --rotulos <csv> --write")
            return 0
        man1 = dict(base, etapa="avaliar_etapa1", rotulos_sha256=sha256_arquivo(rot_p), rotulos_arquivo=rot_p.name,
                    n=len(linhas), n_ok=k1, decisao_etapa1=dec)
        pub = publicar(raiz, a.etapa1, arquivos_resultado(linhas, texto, "cd07b_vn6d_etapa1"), man1, MAN_ETAPA1)
        print(f"Publicado em {pub.relative_to(raiz)}")
        if dec == "CONTINUAR":
            col, sha_col = carregar_coletor(raiz / a.coletor, SHA_COLETOR)
            pasta_t = raiz / man_a["textos_pasta"]
            meta, _, sha_man_t = ler_textos(pasta_t)
            if sha_man_t != man_a["textos_manifesto_sha256"]:
                raise SystemExit("A v5 mudou depois do sorteio. A pagina da etapa 2 nao foi gerada.")
            pag = gerar_pagina(raiz, col, pasta_t, itens, man_a["amostra_sha256"], "2")
            man2 = dict(base, etapa="pagina_etapa2", etapa1_manifesto_sha256=sha256_arquivo(pub / MAN_ETAPA1),
                        coletor_sha256=sha_col, texto_so_no_wsl="cd07b_vn6d_etapa2_pagina.html (D2)")
            pub2 = publicar(raiz, a.pagina2, {"cd07b_vn6d_etapa2_pagina.html": pag}, man2, MAN_PAGINA2)
            print(f"Pagina da etapa 2: {(pub2 / 'cd07b_vn6d_etapa2_pagina.html').relative_to(raiz)}")
            return 0
        manf = dict(base, etapa="final_na_etapa1", etapa1_manifesto_sha256=sha256_arquivo(pub / MAN_ETAPA1), n=len(linhas),
                    n_ok=k1, wilson=wilson(k1, len(linhas)), aprovada=int(dec == "APROVADA"), decisao=dec)
        pubf = publicar(raiz, a.final, arquivos_resultado(linhas, texto, "cd07b_vn6d"), manf, MAN_FINAL)
        print(f"Resultado final publicado em {pubf.relative_to(raiz)}")
        return 0
    # etapa 2
    pasta1 = raiz / a.etapa1
    man1 = conferir_pasta(pasta1, MAN_ETAPA1, ("cd07b_vn6d_etapa1_resultado.csv",))
    if man1.get("decisao_etapa1") != "CONTINUAR" or man1.get("amostra_sha256") != man_a["amostra_sha256"]:
        raise SystemExit("A etapa 1 desta amostra nao mandou continuar. Nada foi gravado.")
    l1 = ler_csv(pasta1 / "cd07b_vn6d_etapa1_resultado.csv")
    obs1 = {r["item"]: r["observacao"] for r in ler_csv(pasta1 / "cd07b_vn6d_etapa1_observacoes_COM_TEXTO.csv")} \
        if (pasta1 / "cd07b_vn6d_etapa1_observacoes_COM_TEXTO.csv").exists() else {}
    for r in l1:
        r["ok"] = int(r["ok"])
        r["observacao"] = obs1.get(r["item"], "")
    if len(l1) != N_ETAPA or sum(r["ok"] for r in l1) != int(man1["n_ok"]):
        raise SystemExit("O resultado da etapa 1 nao confere com o manifesto dela. Nada foi gravado.")
    todas = sorted(l1 + linhas, key=lambda r: r["item"])
    k = sum(int(r["ok"]) for r in todas)
    dec = "APROVADA" if criterio(k, len(todas)) else "REPROVADA"
    texto = texto_resumo(todas, "2 (etapas 1 e 2 juntas)", dec, alocacao)
    print(("PREVIA (nada foi gravado)\n" if not a.write else "") + texto)
    if not a.write:
        print("Para gravar: python scripts/cd07b_vn6d.py avaliar --etapa 2 --rotulos <csv> --write")
        return 0
    manf = dict(base, etapa="final_na_etapa2", etapa1_manifesto_sha256=man1["_sha256_manifesto"],
                rotulos_etapa2_sha256=sha256_arquivo(rot_p), rotulos_etapa2_arquivo=rot_p.name, n=len(todas), n_ok=k,
                n_ok_etapa1=int(man1["n_ok"]), wilson=wilson(k, len(todas)), aprovada=int(dec == "APROVADA"), decisao=dec)
    pubf = publicar(raiz, a.final, arquivos_resultado(todas, texto, "cd07b_vn6d"), manf, MAN_FINAL)
    print(f"Resultado final publicado em {pubf.relative_to(raiz)}")
    return 0


# ----------------------------------------------------------------- self-test

def _registro_warc(url: str, corpo: bytes, ctype: str = "text/html; charset=utf-8", gz: bool = False) -> bytes:
    payload = gzip.compress(corpo) if gz else corpo
    http = (f"HTTP/1.1 200 OK\r\nContent-Type: {ctype}\r\n" + ("Content-Encoding: gzip\r\n" if gz else "")
            + "\r\n").encode("utf-8") + payload
    cab = (f"WARC/1.1\r\nWARC-Type: response\r\nWARC-Target-URI: {url}\r\nContent-Type: application/http; msgtype=response\r\n"
           f"Content-Length: {len(http)}\r\n\r\n").encode("utf-8")
    return gzip.compress(cab + http + b"\r\n\r\n")


def _oc(p: float) -> tuple[float, float]:
    """Chance de aprovar e numero medio de paginas do plano, pela binomial exata (para conferir a tabela da proposta)."""
    pmf = lambda k, n: math.comb(n, k) * p ** k * (1 - p) ** (n - k)
    apr, pag = 0.0, 0.0
    for k1 in range(N_ETAPA + 1):
        d = decisao_etapa1(k1)
        if d == "APROVADA":
            apr += pmf(k1, N_ETAPA)
            pag += pmf(k1, N_ETAPA) * N_ETAPA
        elif d == "REPROVADA":
            pag += pmf(k1, N_ETAPA) * N_ETAPA
        else:
            pag += pmf(k1, N_ETAPA) * N_TOTAL
            apr += pmf(k1, N_ETAPA) * sum(pmf(k2, N_TOTAL - N_ETAPA) for k2 in range(N_TOTAL - N_ETAPA + 1)
                                           if criterio(k1 + k2, N_TOTAL))
    return apr, pag


def _self_test(raiz_real: Path, coletor_rel: str) -> int:
    checks = [0]
    falhas = []

    def checa(c, m):
        checks[0] += 1
        if not c:
            falhas.append(m)

    # 1) criterio e plano
    checa(minimo_ok(30) == 29 and minimo_ok(60) == 55, f"minimos {minimo_ok(30)} e {minimo_ok(60)}")
    checa(LIMIAR_P == 0.90 and LIMIAR_WILSON == 0.80 and not criterio(890, 1000) and criterio(900, 1000),
          "criterio fixado antes: proporcao 0,90 (vale sozinha com n grande) e Wilson 0,80")
    checa(SEMENTE == 20261204 and N_TOTAL == 60 and N_ETAPA == 30, "semente nova (20261204) e etapas de 30, fixadas antes")
    checa(abs(wilson(55, 60)[0] - 0.8189) < 0.001 and abs(wilson(29, 30)[0] - 0.8333) < 0.001, "Wilson 55/60 e 29/30")
    checa([decisao_etapa1(k) for k in (30, 29, 28, 25, 24, 0)] ==
          ["APROVADA", "APROVADA", "CONTINUAR", "CONTINUAR", "REPROVADA", "REPROVADA"], "decisao da etapa 1")
    tabela = {0.80: (0.020, 42.5), 0.85: (0.118, 49.9), 0.90: (0.465, 52.3), 0.95: (0.927, 43.3), 0.97: (0.992, 36.8),
              0.99: (1.000, 31.1)}
    for p, (ap, pg) in tabela.items():
        a_, g_ = _oc(p)
        checa(abs(a_ - ap) < 0.0006 and abs(g_ - pg) < 0.06, f"tabela da proposta em p={p}: {a_:.4f}, {g_:.2f}")
    al = alocar({"a": 1000, "b": 10, "c": 1, "d": 0})
    checa(sum(al.values()) == 60 and al["c"] == 1 and "d" not in al, f"alocacao {al}")
    checa(alocar({"a": 2, "b": 2}) == {"a": 2, "b": 2}, "alocacao limitada ao tamanho")

    col, _ = carregar_coletor(raiz_real / coletor_rel, SHA_COLETOR)

    def monta(raiz: Path, revisao: str = "1.0.3", sem_anterior: bool = False) -> None:
        (raiz / "scripts").mkdir(parents=True)
        shutil.copy2(raiz_real / coletor_rel, raiz / COLETOR_PADRAO)
        textos = raiz / TEXTOS_PADRAO
        textos.mkdir(parents=True)
        warc_rel = "data/text_corpus/raw/portais/x/20261129/cd07b_fase2_t.warc.gz"
        (raiz / warc_rel).parent.mkdir(parents=True)
        meta, txt = [], []
        fontes = {"alfa": (70, "principal"), "beta": (20, "principal"), "gama": (3, "principal"),
                  "capitalizo": (15, "secundario"), "daytradebrasil": (8, "video")}
        with (raiz / warc_rel).open("wb") as w:
            for f, (n, esc) in fontes.items():
                for i in range(n):
                    url = f"https://{f}.com.br/noticia-{i}/"
                    corpo_texto = f"Paragrafo da noticia {i} de {f}. " * 5
                    if f == "alfa" and i == 0:
                        corpo_texto += "</script><script>alert(1)</script> & <!-- fim"
                    html = (f"<html><head><title>T{i}</title><script>var x=1;</script>"
                            f"<meta http-equiv='refresh' content='0;url=https://x'></head><body><nav>menu</nav>"
                            f"<p>{htmllib.escape(corpo_texto)}</p><footer>rodape</footer></body></html>").encode("utf-8")
                    pos = w.tell()
                    reg = _registro_warc(url, html, gz=(i % 2 == 0))
                    w.write(reg)
                    janela = "depois" if (f == "alfa" and i in (1, 2)) else ("sem_data" if (f == "beta" and i == 3) else "dentro")
                    meta.append({"url": url, "url_final": url, "fonte": f, "janela": janela,
                                 "nao_html": "1" if (f == "alfa" and i == 5) else "0",
                                 "erro_extracao": "lxml:XMLSyntaxError" if (f == "alfa" and i == 6) else "",
                                 "data_publicacao_utc": "2024-01-02T10:00:00+00:00", "n_chars": str(len(corpo_texto)),
                                 "n_chars_v4": str(len(corpo_texto)), "l3_ancora_cauda": "", "l3_chars_removidos": "0",
                                 "l3_trava": "0", "l1_chars_removidos": "0", "escopo": esc,
                                 "sha256_normalizado": sha256_bytes(url.encode()),
                                 "warc_arquivo": warc_rel, "warc_posicao": str(pos), "warc_tamanho": str(len(reg))})
                    txt.append({"url": url, "titulo": f"T{i}", "texto": corpo_texto})
        (textos / "cd07b_textos_meta.csv").write_bytes(csv_bytes(meta, list(meta[0])))
        pd.DataFrame(txt).to_parquet(textos / "cd07b_textos.parquet", index=False)
        man_t = {"versao": VERSAO_TEXTOS, "revisao_script": revisao, "ve2e_aprovada": 1,
                 "outputs_sha256": {p.name: sha256_arquivo(p) for p in textos.iterdir()}}
        (textos / "cd07b_textos_manifesto.json").write_bytes(json_bytes(man_t))
        ants = ([f"https://alfa.com.br/noticia-{i}/" for i in range(10, 15)], [f"https://beta.com.br/noticia-{i}/" for i in range(5)],
                [f"https://alfa.com.br/noticia-{i}/" for i in range(20, 25)] + ["https://gama.com.br/noticia-0/"])
        for k, (rel, urls) in enumerate(zip(AMOSTRAS_ANTERIORES, ants)):
            if sem_anterior and k == 2:
                continue
            (raiz / rel).parent.mkdir(parents=True, exist_ok=True)
            (raiz / rel).write_bytes(csv_bytes([{"item": f"{j:03d}", "url": u} for j, u in enumerate(urls, 1)], ["item", "url"]))

    def ns(raiz, **kw):
        base = dict(root=str(raiz), coletor=COLETOR_PADRAO, textos=TEXTOS_PADRAO, saida=None, write=False,
                    amostra=AMOSTRA_PADRAO, etapa1=ETAPA1_PADRAO, pagina2=PAGINA2_PADRAO, final=FINAL_PADRAO, rotulos="",
                    etapa="1")
        base.update(kw)
        return argparse.Namespace(**base)

    def roda(fn, raiz, **kw) -> tuple[int, str]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try:
                rc = fn(ns(raiz, **kw))
            except SystemExit as e:
                print(str(e))
                rc = 99
        return rc, buf.getvalue()

    def rotulos(raiz: Path, etapa: str, n_ok: int, nome: str, mexe=None) -> str:
        man = json.loads((raiz / AMOSTRA_PADRAO / MAN_AMOSTRA).read_text(encoding="utf-8"))
        its = [x for x in ler_csv(raiz / AMOSTRA_PADRAO / "cd07b_vn6d_amostra.csv") if x["etapa"] == etapa]
        rs = []
        for j, x in enumerate(its):
            ok = j < n_ok
            rs.append({"item": x["item"], "url": x["url"], "fonte": x["fonte"], "etapa": etapa,
                       "completo": "sim", "lixo": "nao" if ok else "sim", "titulo_ok": "sim",
                       "observacao": "" if ok else "Trecho de propaganda: Clube Teste", "amostra_sha256": man["amostra_sha256"]})
        if mexe:
            rs = mexe(rs)
        p = raiz.parent / nome
        p.write_bytes(csv_bytes(rs, ["item", "url", "fonte", "etapa", "completo", "lixo", "titulo_ok", "observacao",
                                     "amostra_sha256"]))
        return str(p)

    def sem_texto(pasta: Path, nomes) -> bool:
        return all(b"Paragrafo" not in (pasta / n).read_bytes() and b"Clube Teste" not in (pasta / n).read_bytes() for n in nomes)

    with tempfile.TemporaryDirectory() as td:
        raiz = Path(td) / "proj"
        monta(raiz)
        rc, out = roda(executar_sortear, raiz)
        checa(rc == 0 and "PREVIA" in out and not (raiz / AMOSTRA_PADRAO).exists(), "previa do sorteio: " + out[-300:])
        rc, out = roda(executar_sortear, raiz, write=True)
        checa(rc == 0 and (raiz / AMOSTRA_PADRAO / MAN_AMOSTRA).exists(), "sorteio gravado: " + out[-300:])
        pa = raiz / AMOSTRA_PADRAO
        its = ler_csv(pa / "cd07b_vn6d_amostra.csv")
        ants = set()
        for rel in AMOSTRAS_ANTERIORES:
            ants |= {r["url"] for r in ler_csv(raiz / rel)}
        checa(len(its) == 60 and [x["item"] for x in its] == [f"{i:03d}" for i in range(1, 61)]
              and [x["etapa"] for x in its] == ["1"] * 30 + ["2"] * 30, "60 itens, etapas 1 e 2")
        checa(not ({x["url"] for x in its} & ants) and {x["escopo"] for x in its} == {"principal"}
              and {x["fonte"] for x in its} == {"alfa", "beta", "gama"}, "so principal, sem as amostras anteriores")
        checa("https://alfa.com.br/noticia-5/" not in {x["url"] for x in its} and "https://alfa.com.br/noticia-1/" not in
              {x["url"] for x in its}, "fora do corpus nao entra")
        aloc = {r["fonte"]: r for r in ler_csv(pa / "cd07b_vn6d_alocacao.csv")}
        checa(aloc["gama"]["n_amostra"] == "2" and aloc["gama"]["excluidas_anteriores"] == "1"
              and aloc["capitalizo"]["n_amostra"] == "0" and aloc["capitalizo"]["fora_do_principal"] == "15",
              f"alocacao gravada ({aloc['gama']}, {aloc['capitalizo']})")
        fontes_ord = [x["fonte"] for x in its]
        checa(fontes_ord != sorted(fontes_ord), "ordem sorteada, sem agrupar por fonte")
        pag = (pa / "cd07b_vn6d_etapa1_pagina.html").read_text(encoding="utf-8")
        checa(pag.count('<script type="application/json" id="d') == 30 and 'id="d031"' not in pag and 'id="d030"' in pag,
              "pagina da etapa 1 so com os itens 001 a 030")
        blocos = re.findall(r'(?s)<script type="application/json" id="(d\d{3}|indice)">(.*?)</script>', pag)
        ok_json = True
        for _, conteudo in blocos:
            try:
                json.loads(conteudo)
            except ValueError:
                ok_json = False
        checa(len(blocos) == 31 and ok_json and "<script>alert(1)" not in pag and all("<" not in c for _, c in blocos),
              "dados da pagina escapados (cada bloco e JSON valido, sem '<')")
        checa("cd07b_vn6d_etapa\" + ETAPA + \"_rotulos.csv" in pag and 'const AMOSTRA = "' in pag and "__" not in
              re.sub(r"(?s)<script type=\"application/json\".*?</script>", "", pag), "pagina sem marcadores sobrando")
        checa(sem_texto(pa, ("cd07b_vn6d_amostra.csv", "cd07b_vn6d_alocacao.csv", MAN_AMOSTRA)), "amostra sem texto")
        man_a = json.loads((pa / MAN_AMOSTRA).read_text(encoding="utf-8"))
        rc, out = roda(executar_sortear, raiz, write=True)
        checa(rc == 99 and "sem sobrescrita" in out, "sorteio nao sobrescreve")
        # determinismo: mesmo projeto em outra pasta, mesma amostra
        raiz_b = Path(td) / "proj_b"
        monta(raiz_b)
        roda(executar_sortear, raiz_b, write=True)
        man_b = json.loads((raiz_b / AMOSTRA_PADRAO / MAN_AMOSTRA).read_text(encoding="utf-8"))
        checa(man_a["amostra_sha256"] == man_b["amostra_sha256"], "sorteio deterministico")

        # erros nas respostas
        r = rotulos(raiz, "1", 30, "r_falta.csv", lambda rs: rs[:-1])
        rc, out = roda(executar_avaliar, raiz, rotulos=r)
        checa(rc == 2 and "1 itens sem resposta" in out, "item sem resposta")
        r = rotulos(raiz, "1", 30, "r_sha.csv", lambda rs: [dict(x, amostra_sha256="0" * 64) for x in rs])
        rc, out = roda(executar_avaliar, raiz, rotulos=r)
        checa(rc == 2 and "outra amostra" in out, "respostas de outra amostra")
        r = rotulos(raiz, "1", 30, "r_vazio.csv", lambda rs: [dict(rs[0], lixo="")] + rs[1:])
        rc, out = roda(executar_avaliar, raiz, rotulos=r)
        checa(rc == 2 and "lixo sem resposta valida" in out, "resposta vazia")
        r = rotulos(raiz, "1", 30, "r_e1.csv")
        rc, out = roda(executar_avaliar, raiz, rotulos=r, etapa="2")
        checa(rc == 2 and "nao pertence a etapa 2" in out, "respostas da etapa 1 dadas como etapa 2")
        rc, out = roda(executar_avaliar, raiz, rotulos=rotulos(raiz, "2", 30, "r_e2x.csv"), etapa="2", write=True)
        checa(rc == 99 and "Manifesto ausente" in out, "etapa 2 sem etapa 1: para")

        # etapa 1 -> CONTINUAR -> etapa 2
        rc, out = roda(executar_avaliar, raiz, rotulos=rotulos(raiz, "1", 27, "r1_27.csv"))
        checa(rc == 0 and "PREVIA" in out and "Etapa 1: CONTINUAR (27 ok em 30)" in out and not (raiz / ETAPA1_PADRAO).exists(),
              "previa da etapa 1, continuar")
        rc, out = roda(executar_avaliar, raiz, rotulos=rotulos(raiz, "1", 27, "r1_27.csv"), write=True)
        checa(rc == 0 and (raiz / ETAPA1_PADRAO / MAN_ETAPA1).exists() and (raiz / PAGINA2_PADRAO / MAN_PAGINA2).exists()
              and not (raiz / FINAL_PADRAO).exists(), "etapa 1 gravada e pagina 2 gerada: " + out[-300:])
        pag2 = (raiz / PAGINA2_PADRAO / "cd07b_vn6d_etapa2_pagina.html").read_text(encoding="utf-8")
        checa(pag2.count('<script type="application/json" id="d') == 30 and 'id="d031"' in pag2 and 'id="d030"' not in pag2
              and "Etapa 2: itens 031 a 060" in pag2, "pagina da etapa 2 so com os itens 031 a 060")
        p1 = raiz / ETAPA1_PADRAO
        checa(sem_texto(p1, ("cd07b_vn6d_etapa1_resultado.csv", "cd07b_vn6d_etapa1_por_fonte.csv",
                             "cd07b_vn6d_etapa1_resumo.txt", MAN_ETAPA1))
              and b"Clube Teste" in (p1 / "cd07b_vn6d_etapa1_observacoes_COM_TEXTO.csv").read_bytes(),
              "etapa 1: tabelas sem texto; observacoes so no arquivo COM_TEXTO")
        rc, out = roda(executar_avaliar, raiz, rotulos=rotulos(raiz, "1", 30, "r1_30.csv"), write=True)
        checa(rc == 99 and "ja foi gravada" in out, "etapa 1 nao e gravada duas vezes")
        rc, out = roda(executar_avaliar, raiz, rotulos=rotulos(raiz, "2", 27, "r2_27.csv"), etapa="2")
        checa(rc == 0 and "V-N6d: REPROVADA" in out and "completas e sem lixo: 54" in out, "27 + 27 = 54: reprova")
        rc, out = roda(executar_avaliar, raiz, rotulos=rotulos(raiz, "2", 28, "r2_28.csv"), etapa="2", write=True)
        pf = raiz / FINAL_PADRAO
        checa(rc == 0 and "V-N6d: APROVADA" in out and (pf / MAN_FINAL).exists(), "27 + 28 = 55: aprova: " + out[-300:])
        mf = json.loads((pf / MAN_FINAL).read_text(encoding="utf-8"))
        res = ler_csv(pf / "cd07b_vn6d_resultado.csv")
        checa(mf["n"] == 60 and mf["n_ok"] == 55 and mf["n_ok_etapa1"] == 27 and mf["aprovada"] == 1 and len(res) == 60
              and re.search(r"(?m)^V-N6d: APROVADA$", (pf / "cd07b_vn6d_resumo.txt").read_text(encoding="utf-8")),
              "resultado final com as 60")
        obs = ler_csv(pf / "cd07b_vn6d_observacoes_COM_TEXTO.csv")
        checa(len(obs) == 5 and sem_texto(pf, ("cd07b_vn6d_resultado.csv", "cd07b_vn6d_por_fonte.csv", "cd07b_vn6d_resumo.txt",
                                                MAN_FINAL)), "observacoes das duas etapas so no arquivo COM_TEXTO")
        rc, out = roda(executar_avaliar, raiz, rotulos=rotulos(raiz, "2", 30, "r2_30.csv"), etapa="2", write=True)
        checa(rc == 99 and "ja tem resultado final" in out, "depois do final, nada mais e gravado")

    for n_ok, esperado in ((29, "APROVADA"), (24, "REPROVADA")):
        with tempfile.TemporaryDirectory() as td:
            raiz = Path(td) / "proj"
            monta(raiz)
            roda(executar_sortear, raiz, write=True)
            rc, out = roda(executar_avaliar, raiz, rotulos=rotulos(raiz, "1", n_ok, f"r1_{n_ok}.csv"), write=True)
            pf = raiz / FINAL_PADRAO
            checa(rc == 0 and (pf / MAN_FINAL).exists() and not (raiz / PAGINA2_PADRAO).exists()
                  and re.search(rf"(?m)^V-N6d: {esperado}$", (pf / "cd07b_vn6d_resumo.txt").read_text(encoding="utf-8")),
                  f"etapa 1 com {n_ok} ok: {esperado} e fim")
            rc, out = roda(executar_avaliar, raiz, rotulos=rotulos(raiz, "2", 30, "r2.csv"), etapa="2", write=True)
            checa(rc == 99 and "ja tem resultado final" in out, f"etapa 2 depois de {esperado} na etapa 1: para")
            shutil.rmtree(pf)
            rc, out = roda(executar_avaliar, raiz, rotulos=rotulos(raiz, "2", 30, "r2.csv"), etapa="2", write=True)
            checa(rc == 99 and "nao mandou continuar" in out and not pf.exists(),
                  f"etapa 2 sem CONTINUAR na etapa 1 ({esperado}): para")
    for nome, kw, esperado in (("v5 de outra limpeza", {"revisao": "1.0.2"}, "limpeza 1.0.3"),
                               ("sem a amostra da V-N6c", {"sem_anterior": True}, "Amostra anterior nao encontrada")):
        with tempfile.TemporaryDirectory() as td:
            raiz = Path(td) / "proj"
            monta(raiz, **kw)
            rc, out = roda(executar_sortear, raiz)
            checa(rc == 99 and esperado in out, f"{nome}: para ({out[-200:]})")
    if falhas:
        for f in falhas:
            print("FALHOU:", f)
        print(f"CD07b-VN6D-TESTE: REPROVADO ({len(falhas)} de {checks[0]})")
        return 1
    print(f"CD07b-VN6D-TESTE: APROVADO ({checks[0]} verificacoes; projeto real nao foi tocado)")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("comando", nargs="?", choices=("sortear", "avaliar"))
    ap.add_argument("--root", default=".")
    ap.add_argument("--coletor", default=COLETOR_PADRAO)
    ap.add_argument("--textos", default=TEXTOS_PADRAO)
    ap.add_argument("--amostra", default=AMOSTRA_PADRAO)
    ap.add_argument("--etapa1", default=ETAPA1_PADRAO)
    ap.add_argument("--pagina2", default=PAGINA2_PADRAO)
    ap.add_argument("--final", default=FINAL_PADRAO)
    ap.add_argument("--saida")
    ap.add_argument("--etapa", choices=("1", "2"), default="1")
    ap.add_argument("--rotulos", default="")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return _self_test(Path(a.root).resolve(), a.coletor)
    if a.comando == "sortear":
        return executar_sortear(a)
    if a.comando == "avaliar":
        return executar_avaliar(a)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
