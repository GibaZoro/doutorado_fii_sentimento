#!/usr/bin/env python3
"""CD07b, V-N6: conferencia manual da qualidade da extracao do texto das noticias.

Proposta aprovada em 29/11/2026, 8h56 ("ok"): PROPOSTA_CD07b_rev120_fase2_v1.md, F4a.
  - 60 paginas no total, estratificadas por fonte: 1 de cada fonte e as outras proporcionais ao volume;
  - a fonte com mais de 10% das paginas marcadas (F4a) ganha mais 10 paginas na conferencia (estrato a parte);
  - criterio, sem mudanca: pelo menos 90% de textos completos e sem lixo, com limite inferior de Wilson >= 0,80
    (na pratica, 55 de 60), so nas 60 paginas da amostra principal.

Revisao 1.0.0 (30/11/2026). Escolhas de implementacao (comunicadas na entrega):
  - populacao: paginas extraidas que ficam no corpus: HTML, sem erro de extracao, e janela 'dentro' ou 'sem_data'
    pela data da propria pagina (as de fora da janela saem do corpus);
  - alocacao: 1 por fonte com pagina na populacao; as restantes por maiores restos (Hamilton), proporcionais ao numero
    de paginas da fonte na populacao, com empate desfeito pelo nome da fonte;
  - sorteio: random.Random com semente derivada do sha256 de "20261130:<fonte>", sobre as URLs ordenadas;
  - a ordem das paginas na conferencia e sorteada (semente 20261130), sem agrupar por fonte e sem mostrar as marcas;
  - pagina "ok" = texto completo E sem lixo. "Nao e noticia" conta como nao ok (conservador);
  - o titulo e perguntado, mas so entra como descritivo.

Subcomandos (sem --write, so previa; nada e gravado):
  sortear   le staging/cd07b_textos_v1, sorteia e grava a amostra (sem texto) e a pagina HTML (com texto, so no WSL)
  avaliar   le o CSV baixado da pagina, confere com a amostra e calcula a V-N6

D2: o texto das noticias fica so no WSL. A pagina HTML e o arquivo de observacoes nao vao para o espelho.
"""
from __future__ import annotations

import argparse
import csv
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

VERSAO = "CD07b_VN6_v1"
REVISAO = "1.0.0"
SHA_COLETOR = "b11ae1a58a62dfe9141eb45a18db6bd57fb29fa8830a976c461b25e7488a3522"   # coletor 1.2.0
COLETOR_PADRAO = "scripts/cd07b_coletar_portais.py"
TEXTOS_PADRAO = "data/text_corpus/staging/cd07b_textos_v1"
AMOSTRA_PADRAO = "data/text_corpus/staging/cd07b_vn6_v1_amostra"
AVALIACAO_PADRAO = "data/text_corpus/staging/cd07b_vn6_v1"
SEMENTE = 20261130
N_PRINCIPAL = 60
N_EXTRA = 10
LIMIAR_P = 0.90
LIMIAR_WILSON = 0.80
Z95 = 1.959963984540054
JANELAS_NO_CORPUS = ("dentro", "sem_data")
CAMPOS_AMOSTRA = ["item", "estrato", "fonte", "url", "url_final", "janela", "data_publicacao_utc", "data_publicacao_origem",
                  "n_chars", "marcada", "sha256_normalizado", "warc_arquivo", "warc_posicao", "warc_tamanho"]
CAMPOS_ALOCACAO = ["fonte", "paginas_extraidas", "populacao", "fora_janela", "sem_texto_ou_erro", "fracao_marcadas",
                   "precisa_regra_propria", "n_principal", "n_extra", "peso_principal"]
CAMPOS_ROTULOS = ["item", "url", "fonte", "estrato", "completo", "lixo", "titulo_ok", "observacao", "amostra_sha256"]
CAMPOS_RESULTADO = ["item", "estrato", "fonte", "url", "completo", "lixo", "titulo_ok", "ok"]
CAMPOS_POR_FONTE = ["fonte", "estrato", "n", "ok", "incompleto", "com_lixo", "nao_noticia", "titulo_errado", "proporcao_ok"]
RESPOSTAS = {"completo": ("sim", "nao", "nao_noticia"), "lixo": ("nao", "sim"), "titulo_ok": ("sim", "nao")}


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
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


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


def publicar(raiz: Path, destino_rel: str, arquivos: dict[str, bytes], manifesto: dict, nome_manifesto: str) -> Path:
    destino = (raiz / destino_rel).resolve()
    if not str(destino).startswith(str(raiz.resolve()) + os.sep):
        raise SystemExit("Destino fora da raiz do projeto")
    if destino.exists():
        raise SystemExit(f"Saida existente, sem sobrescrita: {destino}. Nada foi gravado.")
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=".vn6_tmp_", dir=destino.parent))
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


def carregar_coletor(caminho: Path, sha_esperado: str | None):
    """Usa o coletor 1.2.0 instalado como biblioteca (leitura do WARC e decodificacao do HTML), conferido pelo sha256."""
    if not caminho.exists():
        raise SystemExit(f"Coletor nao encontrado: {caminho}")
    sha = sha256_arquivo(caminho)
    if sha_esperado and sha != sha_esperado:
        raise SystemExit(f"Coletor com sha256 inesperado ({sha[:12]}...); esperado o 1.2.0 ({sha_esperado[:12]}...).")
    spec = importlib.util.spec_from_file_location("cd07b_coletor_vn6", caminho)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, sha


def ler_textos(pasta: Path) -> tuple[pd.DataFrame, dict, str]:
    """Le a publicacao do extrair e confere cada arquivo usado contra o manifesto dela."""
    man_p = pasta / "cd07b_textos_manifesto.json"
    if not man_p.exists():
        raise SystemExit(f"Manifesto ausente: {man_p}. Rode antes o extrair --write. Nada foi gravado.")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    for nome in ("cd07b_textos_meta.csv", "cd07b_marcas_por_fonte.csv", "cd07b_textos.parquet"):
        p = pasta / nome
        if not p.exists() or sha256_arquivo(p) != man.get("outputs_sha256", {}).get(nome):
            raise SystemExit(f"{nome} ausente ou diferente do manifesto da extracao. Nada foi gravado.")
    meta = pd.read_csv(pasta / "cd07b_textos_meta.csv", dtype=str, keep_default_na=False, encoding="utf-8-sig")
    return meta, man, sha256_arquivo(man_p)


# ----------------------------------------------------------------- populacao, alocacao e sorteio

def _flag(v) -> bool:
    return str(v).strip() not in ("", "0", "0.0", "False", "false", "nan")


def populacao(meta: pd.DataFrame) -> pd.DataFrame:
    com_texto = ~meta["nao_html"].map(_flag) & (meta["erro_extracao"].str.strip() == "")
    return meta[com_texto & meta["janela"].isin(JANELAS_NO_CORPUS)].copy()


def alocar(contagens: dict[str, int], n_total: int = N_PRINCIPAL) -> dict[str, int]:
    """1 por fonte com pagina; o resto por maiores restos (Hamilton), proporcional ao tamanho, sem passar do tamanho."""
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


def sortear(pop: pd.DataFrame, aloc: dict[str, int], extras: list[str]) -> list[dict]:
    itens = []
    for fonte in sorted(aloc):
        urls = sorted(pop.loc[pop["fonte"] == fonte, "url"])
        rng = _rng_fonte(fonte)
        principal = rng.sample(urls, aloc[fonte])
        itens += [{"estrato": "principal", "fonte": fonte, "url": u} for u in principal]
        if fonte in extras:
            restantes = sorted(set(urls) - set(principal))
            itens += [{"estrato": "extra_regra_propria", "fonte": fonte, "url": u}
                      for u in rng.sample(restantes, min(N_EXTRA, len(restantes)))]
    random.Random(SEMENTE).shuffle(itens)
    for i, x in enumerate(itens, 1):
        x["item"] = f"{i:03d}"
    return itens


def montar_amostra(meta: pd.DataFrame, marcas: list[dict]) -> tuple[list[dict], list[dict]]:
    pop = populacao(meta)
    cont = Counter(pop["fonte"])
    regra = {m["fonte"] for m in marcas if _flag(m.get("precisa_regra_propria"))}
    aloc = alocar(dict(cont))
    itens = sortear(pop, aloc, sorted(regra & set(aloc)))
    por_url = {r["url"]: r for r in pop.to_dict("records")}
    for x in itens:
        r = por_url[x["url"]]
        for k in CAMPOS_AMOSTRA:
            if k not in x:
                x[k] = r.get(k, "")
    tot = sum(cont.values())
    alocacao = []
    por_fonte_meta = Counter(meta["fonte"])
    fora = Counter(meta.loc[~meta["janela"].isin(JANELAS_NO_CORPUS), "fonte"])
    sem = Counter(meta.loc[meta["nao_html"].map(_flag) | (meta["erro_extracao"].str.strip() != ""), "fonte"])
    marc = {m["fonte"]: m for m in marcas}
    for f in sorted(set(por_fonte_meta) | set(cont)):
        alocacao.append({"fonte": f, "paginas_extraidas": por_fonte_meta.get(f, 0), "populacao": cont.get(f, 0),
                         "fora_janela": fora.get(f, 0), "sem_texto_ou_erro": sem.get(f, 0),
                         "fracao_marcadas": marc.get(f, {}).get("fracao_marcadas", ""),
                         "precisa_regra_propria": int(f in regra), "n_principal": aloc.get(f, 0),
                         "n_extra": sum(1 for x in itens if x["fonte"] == f and x["estrato"] != "principal"),
                         "peso_principal": round(cont.get(f, 0) / tot, 6) if tot else ""})
    return itens, alocacao


# ----------------------------------------------------------------- pagina HTML

def _json_script(obj) -> str:
    return json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def original_html(col, raiz: Path, x: dict) -> tuple[str, str]:
    """HTML original do WARC, pronto para o quadro (sem scripts e com <base>), e o texto visivel dele."""
    try:
        cab, bloco = col.ler_registro_warc(raiz / x["warc_arquivo"], int(x["warc_posicao"]), int(x["warc_tamanho"]))
    except Exception as e:
        return "", f"[nao foi possivel ler o WARC: {type(e).__name__}]"
    cabs, _, payload = bloco.partition(b"\r\n\r\n")
    cabs_t = cabs.decode("utf-8", errors="replace")
    enc = col._cabecalho(cabs_t, "Content-Encoding").strip().lower()
    if enc in ("gzip", "x-gzip"):
        import gzip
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
<title>V-N6: conferencia da extracao das noticias</title>
<style>
 body{font-family:system-ui,Segoe UI,Arial,sans-serif;margin:0;background:#f4f4f4;color:#222}
 header{background:#fff;padding:10px 16px;border-bottom:1px solid #ccc;position:sticky;top:0;z-index:2}
 h1{font-size:17px;margin:0 0 4px} .pequeno{font-size:13px;color:#555}
 .barra{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:6px}
 button{font-size:14px;padding:5px 12px;cursor:pointer} .feito{color:#1a7f37;font-weight:600}
 main{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:10px;height:calc(100vh - 240px)}
 .col{background:#fff;border:1px solid #ccc;display:flex;flex-direction:column;min-height:0}
 .col h2{font-size:14px;margin:0;padding:6px 10px;background:#eee;border-bottom:1px solid #ccc}
 .rolar{overflow:auto;padding:10px;flex:1} pre{white-space:pre-wrap;font-family:Georgia,serif;font-size:15px;line-height:1.45;margin:0}
 iframe{border:0;width:100%;height:100%;flex:1;background:#fff}
 form{background:#fff;border-top:1px solid #ccc;padding:8px 16px;font-size:14px}
 fieldset{border:0;margin:0 28px 4px 0;padding:0;display:inline-block;vertical-align:top} legend{font-weight:600;padding:0}
 .obs{display:block;margin-right:0}
 label{margin-right:14px} textarea{width:100%;height:34px}
 #instr{display:none;background:#fffbe6;border:1px solid #e0c96b;padding:8px 12px;margin-top:6px;font-size:13px}
</style></head><body>
<header>
 <h1>V-N6: o texto extraído está completo e sem lixo?</h1>
 <div class="pequeno">Amostra __AMOSTRA_CURTA__ · __N__ páginas · respostas guardadas neste navegador · <a href="#" id="verinstr">instruções</a></div>
 <div id="instr">
  <b>Completo:</b> o texto extraído (à esquerda) traz o corpo inteiro da notícia, do primeiro ao último parágrafo, sem cortes. Título, subtítulo, autor, data e legendas de foto podem faltar.<br>
  <b>Lixo:</b> há no texto extraído algo que não é o corpo da notícia: menu, rodapé, "leia também", anúncio, convite para newsletter, comentários, trecho de outra notícia, tabela de cotações solta. Título, subtítulo, autor, data e legendas de foto não contam como lixo.<br>
  <b>Não é notícia:</b> a página original é uma lista, um vídeo sem texto, uma página de dados ou um erro.<br>
  <b>Título:</b> o título mostrado é o título da notícia.<br>
  À direita está a página original guardada na coleta, sem os scripts (algumas páginas aparecem sem estilo). Se o quadro estiver ruim, use "Ver o texto da página original" ou abra o endereço no site.
 </div>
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
const AMOSTRA = "__AMOSTRA__";
const ITENS = JSON.parse(document.getElementById("indice").textContent);
const CHAVE = "cd07b_vn6_" + AMOSTRA;
let resp = {};
try { resp = JSON.parse(localStorage.getItem(CHAVE) || "{}"); } catch (e) { resp = {}; }
let atual = 0;
function salvar() { try { localStorage.setItem(CHAVE, JSON.stringify(resp)); } catch (e) {} }
function dado(id) { return JSON.parse(document.getElementById(id).textContent); }
function completo(r) { return r && r.completo && r.lixo && r.titulo_ok; }
function contar() {
  const n = ITENS.filter(x => completo(resp[x.item])).length;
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
  for (const nome of ["completo", "lixo", "titulo_ok"]) {
    for (const el of f.querySelectorAll("input[name=" + nome + "]")) el.checked = (r[nome] === el.value);
  }
  f.observacao.value = r.observacao || "";
  contar();
}
document.getElementById("form").addEventListener("change", ev => {
  const x = ITENS[atual], f = document.getElementById("form");
  const r = resp[x.item] || {};
  for (const nome of ["completo", "lixo", "titulo_ok"]) {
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
  const linhas = [["item","url","fonte","estrato","completo","lixo","titulo_ok","observacao","amostra_sha256"].map(q).join(",")];
  for (const x of ITENS) {
    const r = resp[x.item] || {};
    linhas.push([x.item, x.url, x.fonte, x.estrato, r.completo || "", r.lixo || "", r.titulo_ok || "", r.observacao || "", AMOSTRA].map(q).join(","));
  }
  const blob = new Blob(["\ufeff" + linhas.join("\r\n") + "\r\n"], {type: "text/csv;charset=utf-8"});
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "cd07b_vn6_rotulos.csv";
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


def montar_pagina(itens: list[dict], textos: dict[str, dict], originais: dict[str, tuple[str, str]], amostra_sha: str) -> str:
    indice = [{"item": x["item"], "url": x["url"], "fonte": x["fonte"], "estrato": x["estrato"]} for x in itens]
    blocos = [f'<script type="application/json" id="indice">{_json_script(indice)}</script>']
    for x in itens:
        t = textos.get(x["url"], {})
        orig, vis = originais.get(x["url"], ("", ""))
        d = {"titulo": t.get("titulo", ""), "texto": t.get("texto", ""), "original": orig, "visivel": vis,
             "data": (x.get("data_publicacao_utc") or "")[:16].replace("T", " ")}
        blocos.append(f'<script type="application/json" id="d{x["item"]}">{_json_script(d)}</script>')
    return (PAGINA.replace("__DADOS__", "\n".join(blocos)).replace("__AMOSTRA_CURTA__", amostra_sha[:12])
            .replace("__AMOSTRA__", amostra_sha).replace("__N__", str(len(itens))))


# ----------------------------------------------------------------- sortear

def executar_sortear(a: argparse.Namespace) -> int:
    raiz = Path(a.root).resolve()
    col, sha_col = carregar_coletor(raiz / a.coletor, None if a._sem_sha else SHA_COLETOR)
    pasta = raiz / a.textos
    meta, man_textos, sha_man_textos = ler_textos(pasta)
    marcas = ler_csv(pasta / "cd07b_marcas_por_fonte.csv")
    itens, alocacao = montar_amostra(meta, marcas)
    principal = [x for x in itens if x["estrato"] == "principal"]
    extras = [x for x in itens if x["estrato"] != "principal"]
    pop_n = sum(int(r["populacao"]) for r in alocacao)
    print(f"{'PREVIA ' if not a.write else ''}{VERSAO} {REVISAO} (sortear){': nada foi gravado' if not a.write else ''}")
    print(f"extracao: {len(meta)} paginas; populacao da V-N6 (HTML, sem erro, janela dentro ou sem data): {pop_n}")
    print(f"amostra: {len(principal)} na principal, {len(extras)} extras (fontes com regra propria: "
          f"{', '.join(sorted({x['fonte'] for x in extras})) or 'nenhuma'})")
    for r in alocacao:
        print(f"  {r['fonte']}: populacao {r['populacao']}; principal {r['n_principal']}; extra {r['n_extra']}; "
              f"marcadas {r['fracao_marcadas']}; fora da janela {r['fora_janela']}; sem texto/erro {r['sem_texto_ou_erro']}")
    if not a.write:
        print("\nPara gravar a amostra e a pagina: python scripts/cd07b_vn6.py sortear --write")
        return 0
    amostra_b = csv_bytes(itens, CAMPOS_AMOSTRA)
    amostra_sha = sha256_bytes(amostra_b)
    urls = {x["url"] for x in itens}
    df = pd.read_parquet(pasta / "cd07b_textos.parquet", columns=["url", "titulo", "texto"])
    textos = {r["url"]: r for r in df[df["url"].isin(urls)].to_dict("records")}
    if set(textos) != urls:
        raise SystemExit("Paginas da amostra sem texto no parquet. Nada foi gravado.")
    originais = {x["url"]: original_html(col, raiz, x) for x in itens}
    pagina = montar_pagina(itens, textos, originais, amostra_sha)
    arquivos = {"cd07b_vn6_amostra.csv": amostra_b, "cd07b_vn6_alocacao.csv": csv_bytes(alocacao, CAMPOS_ALOCACAO),
                "cd07b_vn6_pagina.html": pagina.encode("utf-8")}
    manifesto = {"versao": VERSAO, "revisao_script": REVISAO, "etapa": "sortear", "criado_em_utc": agora_utc(),
                 "script_sha256": sha256_arquivo(Path(__file__).resolve()), "coletor_sha256": sha_col,
                 "textos_manifesto_sha256": sha_man_textos, "textos_pasta": a.textos,
                 "amostra_sha256": amostra_sha, "semente": SEMENTE, "n_principal": len(principal), "n_extra": len(extras),
                 "populacao": pop_n, "janelas_no_corpus": list(JANELAS_NO_CORPUS),
                 "criterio": {"ok": "completo == sim e lixo == nao", "proporcao_minima": LIMIAR_P,
                              "wilson_inferior_minimo": LIMIAR_WILSON, "so_estrato": "principal"},
                 "texto_so_no_wsl": "cd07b_vn6_pagina.html (D2); os outros arquivos nao tem texto"}
    pub = publicar(raiz, a.saida or AMOSTRA_PADRAO, arquivos, manifesto, "cd07b_vn6_amostra_manifesto.json")
    print(f"\namostra sha256: {amostra_sha}")
    print(f"Publicado em {pub.relative_to(raiz)}")
    print(f"Pagina: {(pub / 'cd07b_vn6_pagina.html').relative_to(raiz)}")
    return 0


# ----------------------------------------------------------------- avaliar

def avaliar(itens: list[dict], rotulos: list[dict], amostra_sha: str) -> dict:
    por_item = {x["item"]: x for x in itens}
    erros = []
    vistos = set()
    linhas = []
    for r in rotulos:
        it = r.get("item", "")
        if it not in por_item:
            erros.append(f"item {it!r} nao pertence a amostra")
            continue
        if it in vistos:
            erros.append(f"item {it} repetido")
            continue
        vistos.add(it)
        x = por_item[it]
        if r.get("url") != x["url"]:
            erros.append(f"item {it}: url diferente da amostra")
        if r.get("amostra_sha256") != amostra_sha:
            erros.append(f"item {it}: respostas de outra amostra")
        for campo, validos in RESPOSTAS.items():
            if r.get(campo, "") not in validos:
                erros.append(f"item {it}: {campo} sem resposta valida ({r.get(campo, '')!r})")
        linhas.append({**x, "completo": r.get("completo", ""), "lixo": r.get("lixo", ""), "titulo_ok": r.get("titulo_ok", ""),
                       "observacao": r.get("observacao", ""),
                       "ok": int(r.get("completo") == "sim" and r.get("lixo") == "nao")})
    faltam = sorted(set(por_item) - vistos)
    if faltam:
        erros.append(f"{len(faltam)} itens sem resposta: {', '.join(faltam[:10])}{'...' if len(faltam) > 10 else ''}")
    if erros:
        return {"erros": erros}
    linhas.sort(key=lambda r: r["item"])
    princ = [r for r in linhas if r["estrato"] == "principal"]
    n, k = len(princ), sum(r["ok"] for r in princ)
    li, ls = wilson(k, n)
    p = k / n if n else 0.0
    por_fonte = []
    for estrato in ("principal", "extra_regra_propria"):
        for f in sorted({r["fonte"] for r in linhas if r["estrato"] == estrato}):
            rs = [r for r in linhas if r["estrato"] == estrato and r["fonte"] == f]
            por_fonte.append({"fonte": f, "estrato": estrato, "n": len(rs), "ok": sum(r["ok"] for r in rs),
                              "incompleto": sum(r["completo"] == "nao" for r in rs),
                              "com_lixo": sum(r["lixo"] == "sim" for r in rs),
                              "nao_noticia": sum(r["completo"] == "nao_noticia" for r in rs),
                              "titulo_errado": sum(r["titulo_ok"] == "nao" for r in rs),
                              "proporcao_ok": round(sum(r["ok"] for r in rs) / len(rs), 4)})
    return {"erros": [], "linhas": linhas, "n": n, "k": k, "p": p, "wilson": (li, ls),
            "aprovada": int(n > 0 and p >= LIMIAR_P and li >= LIMIAR_WILSON), "por_fonte": por_fonte,
            "motivos": {"incompleto": sum(r["completo"] == "nao" for r in princ),
                        "com_lixo": sum(r["lixo"] == "sim" for r in princ),
                        "nao_noticia": sum(r["completo"] == "nao_noticia" for r in princ),
                        "titulo_errado": sum(r["titulo_ok"] == "nao" for r in princ)}}


def estimativa_ponderada(linhas: list[dict], alocacao: list[dict]) -> float | None:
    pesos = {r["fonte"]: float(r["peso_principal"] or 0) for r in alocacao}
    princ = [r for r in linhas if r["estrato"] == "principal"]
    tot = 0.0
    for f in {r["fonte"] for r in princ}:
        rs = [r for r in princ if r["fonte"] == f]
        tot += pesos.get(f, 0.0) * sum(r["ok"] for r in rs) / len(rs)
    return round(tot, 4) if princ else None


def texto_resumo(res: dict, pond: float | None) -> str:
    li, ls = res["wilson"]
    out = [f"{VERSAO} {REVISAO} - V-N6 - {agora_utc()}", "",
           f"amostra principal: {res['k']} de {res['n']} paginas completas e sem lixo ({res['p']:.4f}); "
           f"Wilson 95%: {li:.4f} a {ls:.4f}",
           f"criterio (fixado antes): proporcao >= {LIMIAR_P} e Wilson inferior >= {LIMIAR_WILSON}",
           f"V-N6: {'APROVADA' if res['aprovada'] else 'REPROVADA'}",
           f"estimativa ponderada pelo volume das fontes (descritiva): {pond}",
           f"motivos na principal: {res['motivos']}", "", "Por fonte:"]
    for r in res["por_fonte"]:
        out.append(f"  [{r['estrato']}] {r['fonte']}: {r['ok']} de {r['n']} ok; incompleto {r['incompleto']}; "
                   f"lixo {r['com_lixo']}; nao e noticia {r['nao_noticia']}; titulo errado {r['titulo_errado']}")
    return "\n".join(out) + "\n"


def executar_avaliar(a: argparse.Namespace) -> int:
    raiz = Path(a.root).resolve()
    pasta = raiz / a.amostra
    man_p = pasta / "cd07b_vn6_amostra_manifesto.json"
    if not man_p.exists():
        raise SystemExit(f"Amostra ausente: {pasta}. Rode antes o sortear --write.")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    for nome in ("cd07b_vn6_amostra.csv", "cd07b_vn6_alocacao.csv"):
        if sha256_arquivo(pasta / nome) != man["outputs_sha256"].get(nome):
            raise SystemExit(f"{nome} diferente do manifesto da amostra. Nada foi gravado.")
    if sha256_arquivo(pasta / "cd07b_vn6_amostra.csv") != man["amostra_sha256"]:
        raise SystemExit("A amostra nao confere com o sha256 registrado. Nada foi gravado.")
    itens = ler_csv(pasta / "cd07b_vn6_amostra.csv")
    alocacao = ler_csv(pasta / "cd07b_vn6_alocacao.csv")
    rot_p = Path(a.rotulos)
    if not rot_p.exists():
        raise SystemExit(f"CSV de respostas nao encontrado: {rot_p}")
    rotulos = ler_csv(rot_p)
    res = avaliar(itens, rotulos, man["amostra_sha256"])
    if res["erros"]:
        print("As respostas nao podem ser avaliadas. Nada foi gravado.")
        for e in res["erros"][:30]:
            print("  - " + e)
        return 2
    pond = estimativa_ponderada(res["linhas"], alocacao)
    texto = texto_resumo(res, pond)
    print(("PREVIA (nada foi gravado)\n" if not a.write else "") + texto)
    if not a.write:
        print("Para gravar: python scripts/cd07b_vn6.py avaliar --rotulos <csv> --write")
        return 0
    li, ls = res["wilson"]
    vn6 = [{"validacao": "V-N6", "estrato": "principal", "n": res["n"], "n_ok": res["k"], "proporcao": round(res["p"], 4),
            "wilson_inferior": round(li, 4), "wilson_superior": round(ls, 4), "limiar_proporcao": LIMIAR_P,
            "limiar_wilson": LIMIAR_WILSON, "aprovada": res["aprovada"], "estimativa_ponderada": pond}]
    obs = [{"item": r["item"], "fonte": r["fonte"], "url": r["url"], "observacao": r["observacao"]}
           for r in res["linhas"] if r["observacao"].strip()]
    arquivos = {"cd07b_vn6_resultado.csv": csv_bytes(res["linhas"], CAMPOS_RESULTADO),
                "cd07b_vn6_por_fonte.csv": csv_bytes(res["por_fonte"], CAMPOS_POR_FONTE),
                "cd07b_vn6.csv": csv_bytes(vn6, list(vn6[0])),
                "cd07b_vn6_observacoes.csv": csv_bytes(obs, ["item", "fonte", "url", "observacao"]),
                "cd07b_vn6_resumo.txt": texto.encode("utf-8")}
    manifesto = {"versao": VERSAO, "revisao_script": REVISAO, "etapa": "avaliar", "criado_em_utc": agora_utc(),
                 "script_sha256": sha256_arquivo(Path(__file__).resolve()), "amostra_manifesto_sha256": sha256_arquivo(man_p),
                 "amostra_sha256": man["amostra_sha256"], "rotulos_sha256": sha256_arquivo(rot_p),
                 "rotulos_arquivo": rot_p.name, "aprovada": res["aprovada"],
                 "observacoes_so_no_wsl": "cd07b_vn6_observacoes.csv (pode citar trechos das noticias)"}
    pub = publicar(raiz, a.saida or AVALIACAO_PADRAO, arquivos, manifesto, "cd07b_vn6_manifesto.json")
    print(f"Publicado em {pub.relative_to(raiz)}")
    return 0


# ----------------------------------------------------------------- self-test

def _registro_warc(url: str, corpo: bytes, ctype: str = "text/html; charset=utf-8", gz: bool = False) -> bytes:
    import gzip
    payload = gzip.compress(corpo) if gz else corpo
    http = (f"HTTP/1.1 200 OK\r\nContent-Type: {ctype}\r\n" + ("Content-Encoding: gzip\r\n" if gz else "")
            + "\r\n").encode("utf-8") + payload
    cab = (f"WARC/1.1\r\nWARC-Type: response\r\nWARC-Target-URI: {url}\r\nContent-Type: application/http; msgtype=response\r\n"
           f"Content-Length: {len(http)}\r\n\r\n").encode("utf-8")
    return gzip.compress(cab + http + b"\r\n\r\n")


def _self_test(raiz_real: Path, coletor_rel: str) -> None:
    import contextlib
    checks = 0

    def checa(cond: bool, msg: str) -> None:
        nonlocal checks
        if not cond:
            raise AssertionError(msg)
        checks += 1

    # 1) Wilson e criterio: 55 de 60 aprova, 54 de 60 reprova
    li55, _ = wilson(55, 60)
    li54, _ = wilson(54, 60)
    checa(li55 >= 0.80 > li54 and abs(li55 - 0.8189) < 0.001, f"Wilson 55/60 {li55}, 54/60 {li54}")
    # 2) alocacao
    al = alocar({"a": 1000, "b": 10, "c": 1, "d": 0})
    checa(sum(al.values()) == 60 and al["c"] == 1 and "d" not in al and al["b"] >= 1, f"alocacao {al}")
    al2 = alocar({f"f{i:02d}": n for i, n in enumerate([11148, 6393, 3858, 3304, 2882, 2731, 1896, 1484, 1476, 1098, 967,
                                                        815, 648, 559, 453, 431, 411, 305, 252, 236, 202, 191, 184, 166,
                                                        125, 100])})
    checa(sum(al2.values()) == 60 and min(al2.values()) == 1 and al2["f00"] == max(al2.values()), f"alocacao real {al2}")
    checa(al2 == alocar({f"f{i:02d}": n for i, n in enumerate([11148, 6393, 3858, 3304, 2882, 2731, 1896, 1484, 1476, 1098,
                                                              967, 815, 648, 559, 453, 431, 411, 305, 252, 236, 202, 191,
                                                              184, 166, 125, 100])}), "alocacao deterministica")
    al3 = alocar({"a": 2, "b": 2})
    checa(al3 == {"a": 2, "b": 2}, f"alocacao limitada ao tamanho {al3}")

    with tempfile.TemporaryDirectory() as td:
        raiz = Path(td) / "proj"
        (raiz / "scripts").mkdir(parents=True)
        shutil.copy2(raiz_real / coletor_rel, raiz / "scripts" / "cd07b_coletar_portais.py")
        textos = raiz / TEXTOS_PADRAO
        textos.mkdir(parents=True)
        warc_rel = "data/text_corpus/raw/portais/x/20261129/cd07b_fase2_t.warc.gz"
        (raiz / warc_rel).parent.mkdir(parents=True)
        meta, txt = [], []
        fontes = {"alfa": 70, "beta": 20, "gama": 3, "delta": 30}
        with (raiz / warc_rel).open("wb") as w:
            for f, n in fontes.items():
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
                    janela = "dentro"
                    if f == "alfa" and i in (1, 2):
                        janela = "depois"
                    if f == "beta" and i == 3:
                        janela = "sem_data"
                    nao_html = "1" if (f == "delta" and i == 5) else "0"
                    erro = "lxml:XMLSyntaxError" if (f == "delta" and i == 6) else ""
                    meta.append({"url": url, "url_final": url, "fonte": f, "janela": janela, "nao_html": nao_html,
                                 "erro_extracao": erro, "data_publicacao_utc": "2024-01-02T10:00:00+00:00",
                                 "data_publicacao_origem": "api_wp", "n_chars": str(len(corpo_texto)),
                                 "marcada": "1" if f == "delta" else "0", "sha256_normalizado": sha256_bytes(url.encode()),
                                 "warc_arquivo": warc_rel, "warc_posicao": str(pos), "warc_tamanho": str(len(reg))})
                    txt.append({"url": url, "titulo": f"T{i}", "texto": corpo_texto})
        campos_meta = list(meta[0])
        (textos / "cd07b_textos_meta.csv").write_bytes(csv_bytes(meta, campos_meta))
        marcas = [{"fonte": f, "fracao_marcadas": "0.9" if f == "delta" else "0.0",
                   "precisa_regra_propria": "1" if f == "delta" else "0"} for f in fontes]
        (textos / "cd07b_marcas_por_fonte.csv").write_bytes(csv_bytes(marcas, list(marcas[0])))
        pd.DataFrame(txt).to_parquet(textos / "cd07b_textos.parquet", index=False)
        man_t = {"outputs_sha256": {p.name: sha256_arquivo(p) for p in textos.iterdir()}}
        (textos / "cd07b_textos_manifesto.json").write_bytes(json_bytes(man_t))

        def ns(**kw):
            base = dict(root=str(raiz), coletor=COLETOR_PADRAO, textos=TEXTOS_PADRAO, saida=None, write=False,
                        amostra=AMOSTRA_PADRAO, rotulos="", _sem_sha=True)
            base.update(kw)
            return argparse.Namespace(**base)

        def roda(f, **kw) -> tuple[int, str]:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                try:
                    rc = f(ns(**kw))
                except SystemExit as e:
                    print(str(e))
                    rc = 99
            return rc, buf.getvalue()

        # 3) previa nao grava
        rc, out = roda(executar_sortear)
        checa(rc == 0 and "PREVIA" in out and not (raiz / AMOSTRA_PADRAO).exists(), "previa do sortear gravou ou falhou")
        checa("populacao da V-N6 (HTML, sem erro, janela dentro ou sem data): 119" in out, "populacao: " + out[:400])
        rc, out = roda(executar_sortear, _sem_sha=False)
        checa(rc == 0, "o coletor 1.2.0 (sha256 conferido) foi recusado: " + out[:200])
        # 4) gravar
        rc, out = roda(executar_sortear, write=True)
        am = raiz / AMOSTRA_PADRAO
        checa(rc == 0 and (am / "cd07b_vn6_pagina.html").exists(), "sortear --write falhou: " + out[-400:])
        itens = ler_csv(am / "cd07b_vn6_amostra.csv")
        princ = [x for x in itens if x["estrato"] == "principal"]
        ext = [x for x in itens if x["estrato"] != "principal"]
        checa(len(princ) == 60 and Counter(x["fonte"] for x in princ)["gama"] >= 1, "60 na principal, 1+ por fonte")
        checa(len(ext) == 10 and {x["fonte"] for x in ext} == {"delta"}, "10 extras da fonte com regra propria")
        checa(not ({x["url"] for x in ext} & {x["url"] for x in princ}), "extras fora da principal")
        excl = {"https://alfa.com.br/noticia-1/", "https://alfa.com.br/noticia-2/", "https://delta.com.br/noticia-5/",
                "https://delta.com.br/noticia-6/"}
        checa(not (excl & {x["url"] for x in itens}), "paginas fora da janela, nao HTML ou com erro foram sorteadas")
        checa(len({x["item"] for x in itens}) == 70 and [x["item"] for x in itens] == [f"{i:03d}" for i in range(1, 71)],
              "itens numerados")
        fontes_ordem = [x["fonte"] for x in itens]
        checa(fontes_ordem != sorted(fontes_ordem), "ordem sorteada, nao agrupada")
        b_am = (am / "cd07b_vn6_amostra.csv").read_bytes()
        checa(b"Paragrafo da noticia" not in b_am and b"Paragrafo" not in (am / "cd07b_vn6_alocacao.csv").read_bytes(),
              "texto vazou para a amostra (D2)")
        man = json.loads((am / "cd07b_vn6_amostra_manifesto.json").read_text(encoding="utf-8"))
        checa(man["amostra_sha256"] == sha256_bytes(b_am) and man["n_principal"] == 60, "manifesto da amostra")
        pag = (am / "cd07b_vn6_pagina.html").read_text(encoding="utf-8")
        checa(pag.count('type="application/json" id="d') == 70 and man["amostra_sha256"] in pag, "pagina com 70 itens")
        esc = _json_script({"t": "</script><!-- & >"})
        checa("<" not in esc and ">" not in esc and json.loads(esc)["t"] == "</script><!-- & >", "escape do JSON")
        checa("</script><script>alert" not in pag, "texto sem escape na pagina")
        blocos = re.findall(r'<script type="application/json" id="(d\d+)">(.*?)</script>', pag, re.S)
        dados = {k: json.loads(v) for k, v in blocos}
        um = dados["d001"]
        checa("<script" not in um["original"].lower() and "<base href=" in um["original"]
              and "refresh" not in um["original"].lower(), "original sem scripts, sem refresh e com base")
        checa("menu" in um["visivel"] and "Paragrafo da noticia" in um["visivel"] and "var x" not in um["visivel"],
              "texto visivel do original")
        checa(all(d["texto"].startswith("Paragrafo") for d in dados.values()), "texto extraido na pagina")
        # 5) deterministico
        rc, out2 = roda(executar_sortear, write=True, saida=AMOSTRA_PADRAO + "_b")
        checa(rc == 0 and (raiz / (AMOSTRA_PADRAO + "_b") / "cd07b_vn6_amostra.csv").read_bytes() == b_am,
              "sorteio nao deterministico")
        # 6) sem sobrescrita
        rc, out = roda(executar_sortear, write=True)
        checa(rc == 99 and "sem sobrescrita" in out, "sobrescreveu a amostra")
        # 7) avaliar: 55/60 aprova, 54/60 reprova, faltando e de outra amostra recusam
        sha = man["amostra_sha256"]

        def rotulos(n_ruins: int, **mod) -> Path:
            linhas = []
            ruins = 0
            for x in itens:
                r = {"item": x["item"], "url": x["url"], "fonte": x["fonte"], "estrato": x["estrato"], "completo": "sim",
                     "lixo": "nao", "titulo_ok": "sim", "observacao": "", "amostra_sha256": sha}
                if x["estrato"] == "principal" and ruins < n_ruins:
                    campo, valor = [("completo", "nao"), ("lixo", "sim"), ("completo", "nao_noticia")][ruins % 3]
                    r[campo] = valor
                    r["observacao"] = "corta no meio"
                    ruins += 1
                if x["estrato"] != "principal":
                    r["lixo"] = "sim"
                linhas.append(r)
            for k, v in mod.items():
                if k == "sem_ultimo":
                    linhas = linhas[:-1]
                elif k == "sha_errado":
                    linhas[0]["amostra_sha256"] = "0" * 64
                elif k == "vazio":
                    linhas[2]["lixo"] = ""
                elif k == "repetido":
                    linhas.append(dict(linhas[0]))
            p = Path(td) / f"rot_{n_ruins}_{'_'.join(mod) or 'ok'}.csv"
            p.write_bytes(csv_bytes(linhas, CAMPOS_ROTULOS))
            return p

        rc, out = roda(executar_avaliar, rotulos=str(rotulos(5)))
        checa(rc == 0 and "V-N6: APROVADA" in out and "55 de 60" in out and not (raiz / AVALIACAO_PADRAO).exists(),
              "55/60 deveria aprovar, sem gravar: " + out[:300])
        checa("[extra_regra_propria] delta: 0 de 10 ok" in out, "extras avaliados a parte")
        rc, out = roda(executar_avaliar, rotulos=str(rotulos(6)))
        checa(rc == 0 and "V-N6: REPROVADA" in out and "54 de 60" in out, "54/60 deveria reprovar")
        for mod in ("sem_ultimo", "sha_errado", "vazio", "repetido"):
            rc, out = roda(executar_avaliar, rotulos=str(rotulos(0, **{mod: 1})))
            checa(rc == 2 and "Nada foi gravado" in out, f"respostas invalidas aceitas: {mod}")
        rc, out = roda(executar_avaliar, rotulos=str(rotulos(5)), write=True)
        av = raiz / AVALIACAO_PADRAO
        checa(rc == 0 and (av / "cd07b_vn6.csv").exists(), "avaliar --write falhou")
        vn6 = ler_csv(av / "cd07b_vn6.csv")[0]
        checa(vn6["aprovada"] == "1" and vn6["n_ok"] == "55", "tabela da V-N6")
        checa(b"corta no meio" not in (av / "cd07b_vn6_resultado.csv").read_bytes()
              and b"corta no meio" in (av / "cd07b_vn6_observacoes.csv").read_bytes(), "observacoes separadas")
        rc, out = roda(executar_avaliar, rotulos=str(rotulos(5)), write=True)
        checa(rc == 99 and "sem sobrescrita" in out, "sobrescreveu a avaliacao")
        # 8) amostra alterada depois de gravada
        (am / "cd07b_vn6_amostra.csv").write_bytes(b_am.replace(b"alfa", b"alfo", 1))
        rc, out = roda(executar_avaliar, rotulos=str(rotulos(5)), saida=AVALIACAO_PADRAO + "_c")
        checa(rc == 99 and "diferente do manifesto" in out, "amostra alterada aceita")
        # 9) extracao alterada depois de publicada
        mp = textos / "cd07b_textos_meta.csv"
        mp.write_bytes(mp.read_bytes() + b"\r\n")
        rc, out = roda(executar_sortear, saida=AMOSTRA_PADRAO + "_d")
        checa(rc == 99 and "diferente do manifesto" in out, "extracao alterada aceita")
        # 10) coletor com outro sha256
        alt = raiz / "scripts" / "coletor_alterado.py"
        alt.write_bytes((raiz / "scripts" / "cd07b_coletar_portais.py").read_bytes() + b"\n# alterado\n")
        rc, out = roda(executar_sortear, _sem_sha=False, coletor="scripts/coletor_alterado.py")
        checa(rc == 99 and "sha256 inesperado" in out, "coletor diferente aceito")
    print(f"CD07b-VN6-TESTE: APROVADO ({checks} verificacoes; projeto real nao foi tocado)")


# ----------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    ap.add_argument("--coletor", default=COLETOR_PADRAO)
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="comando")
    so = sub.add_parser("sortear", help="sorteia a amostra e gera a pagina (previa sem --write)")
    so.add_argument("--textos", default=TEXTOS_PADRAO)
    so.add_argument("--saida", default=None, help=f"padrao {AMOSTRA_PADRAO}")
    so.add_argument("--write", action="store_true")
    av = sub.add_parser("avaliar", help="calcula a V-N6 a partir do CSV baixado da pagina (previa sem --write)")
    av.add_argument("--amostra", default=AMOSTRA_PADRAO)
    av.add_argument("--rotulos", required=True)
    av.add_argument("--saida", default=None, help=f"padrao {AVALIACAO_PADRAO}")
    av.add_argument("--write", action="store_true")
    a = ap.parse_args()
    a._sem_sha = False
    if a.self_test:
        _self_test(Path(a.root).resolve(), a.coletor)
        return 0
    if a.comando == "sortear":
        return executar_sortear(a)
    if a.comando == "avaliar":
        return executar_avaliar(a)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
