#!/usr/bin/env python3
"""CD07b, S5: paginas-casca - grupos de paginas iguais dentro de uma mesma fonte, com conferencia humana.

"ok S4b e S5" do usuario em 02/12/2026, 6h51 (claude/proposta_cd07b_dup_s4b_s5_v1.md). Origem: na auditoria S2a das
duplicatas (01/12), o item 16 mostrou 7 relatorios diferentes do acionista com o mesmo texto curto (provavel pagina
bloqueada por cadastro, como o item 020 da V-N6d). Paginas assim nao sao noticia e nao podem receber sentimento.

Regra de deteccao (fixada antes de rodar nos dados reais; so leitura das tabelas sem texto do calculo das duplicatas):
  - escopo principal; pares da MESMA fonte com Jaccard SEM trocar digitos >= 0,95 (texto praticamente identico,
    inclusive os numeros: tabelas diarias com outros numeros ficam de fora);
  - grupos = componentes conexos desses pares; entram os grupos com 2 ou mais paginas;
  - nenhum corte de tamanho: a pessoa decide grupo a grupo (o tamanho mediano do texto aparece no resumo).
Decisao: cada grupo recebe uma resposta - nao_noticia (casca: bloqueio, aviso, erro, menu ou molde sem noticia),
noticia (texto de noticia, mesmo repetido) ou incerto. So os grupos nao_noticia saem do dataset de sentimento;
incerto e noticia ficam (o resumo conta os tres).

Subcomandos (na raiz do projeto, no .venv_gilberto):
  preparar [--write]          resumo dos grupos; com --write grava staging/cd07b_casca_candidatos (tabela sem texto,
                              pagina com texto so no WSL, manifesto)
  avaliar --rotulos CSV [--write]   confere as respostas; com --write grava registry/cd07b_casca_v1
  --self-test
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

VERSAO = "1.0.0"
CALC = "data/text_corpus/staging/cd07b_dup_calculo_v1"
MAN_CALC = "cd07b_dup_calculo_manifesto.json"
CAND = "data/text_corpus/staging/cd07b_casca_candidatos"
SAIDA = "data/text_corpus/registry/cd07b_casca_v1"
MAN_CAND, MAN_SAIDA = "cd07b_casca_candidatos_manifesto.json", "cd07b_casca_manifesto.json"
ESCOPO = "principal"
LIMIAR = 0.95                     # Jaccard sem trocar digitos
MIN_GRUPO = 2
RESPOSTAS = ("nao_noticia", "noticia", "incerto")
ARQUIVO_ROTULOS = "cd07b_casca_rotulos.csv"
MAX_TITULOS = 12


class Parada(Exception):
    def __init__(self, msg: str, codigo: int = 2):
        super().__init__(msg)
        self.codigo = codigo


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def ler_csv(p: Path) -> list[dict]:
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def csv_bytes(campos: list[str], linhas: list[dict]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=campos, lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    for x in linhas:
        w.writerow(x)
    return buf.getvalue().encode("utf-8")


def agora() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")


def inteiro(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def gravar_pasta(pasta: Path, arquivos: dict[str, bytes], man: dict, nome_man: str) -> None:
    if pasta.exists():
        raise Parada(f"a pasta {pasta} ja existe; nada foi gravado")
    tmp = pasta.with_name(pasta.name + ".tmp")
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    for n, b in arquivos.items():
        (tmp / n).write_bytes(b)
    man["outputs_sha256"] = {n: sha_bytes(b) for n, b in arquivos.items()}
    (tmp / nome_man).write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.rename(pasta)


# ----------------------------------------------------------------- deteccao

def ler_calculo(raiz: Path) -> tuple[dict, list[dict], list[dict]]:
    pasta = raiz / CALC
    man_p = pasta / MAN_CALC
    if not man_p.exists():
        raise Parada(f"{CALC} nao existe (o calculo das duplicatas da S2a)")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    for nome, s in man["outputs_sha256"].items():
        if sha_arquivo(pasta / nome) != s:
            raise Parada(f"{CALC}/{nome} nao confere com o manifesto")
    return man, ler_csv(pasta / "cd07b_dup_pares.csv"), ler_csv(pasta / "cd07b_dup_paginas.csv")


def grupos(pares: list[dict], paginas: list[dict]) -> list[dict]:
    """Componentes conexos dos pares da mesma fonte com J sem trocar digitos >= LIMIAR, no escopo ESCOPO."""
    pai: dict[str, str] = {}

    def acha(u: str) -> str:
        pai.setdefault(u, u)
        while pai[u] != u:
            pai[u] = pai[pai[u]]
            u = pai[u]
        return u
    for p in pares:
        if p["escopo"] != ESCOPO or p["fonte_a"] != p["fonte_b"] or float(p["jaccard_com_digitos"]) < LIMIAR:
            continue
        ra, rb = acha(p["url_a"]), acha(p["url_b"])
        if ra != rb:
            pai[max(ra, rb)] = min(ra, rb)
    info = {x["url"]: x for x in paginas}
    membros: dict[str, list[str]] = defaultdict(list)
    for u in list(pai):
        membros[acha(u)].append(u)
    out = []
    for ms in membros.values():
        if len(ms) < MIN_GRUPO:
            continue
        ms = sorted(ms, key=lambda u: (info[u]["data_publicacao_utc"], u))
        fontes = {info[u]["fonte"] for u in ms}
        if len(fontes) != 1:
            raise RuntimeError("grupo com mais de uma fonte")
        out.append({"fonte": fontes.pop(), "urls": ms,
                    "shingles_mediana": statistics.median(int(info[u]["n_shingles"]) for u in ms)})
    out.sort(key=lambda g: (-len(g["urls"]), g["fonte"], g["urls"][0]))
    for k, g in enumerate(out, 1):
        g["grupo"] = f"G{k:03d}"
    return out


def resumo_grupos(gs: list[dict], n_principal: int) -> str:
    L = [f"CD07b paginas-casca {VERSAO} - preparar (S5; so leitura)",
         f"Regra: escopo {ESCOPO}; pares da mesma fonte com Jaccard sem trocar digitos >= {str(LIMIAR).replace('.', ',')}; "
         f"grupos com {MIN_GRUPO} ou mais paginas",
         f"Grupos: {len(gs)}; paginas: {inteiro(sum(len(g['urls']) for g in gs))} de {inteiro(n_principal)} do principal"]
    por: dict[str, list[dict]] = defaultdict(list)
    for g in gs:
        por[g["fonte"]].append(g)
    for f, xs in sorted(por.items(), key=lambda kv: (-sum(len(g["urls"]) for g in kv[1]), kv[0])):
        L.append(f"  {f}: {len(xs)} grupos, {sum(len(g['urls']) for g in xs)} paginas; tamanho do texto (mediana dos "
                 f"grupos, em 5-shingles): {statistics.median(g['shingles_mediana'] for g in xs):g}")
    tam = Counter(len(g["urls"]) for g in gs)
    L.append("Paginas por grupo: " + ", ".join(f"{k}: {v} grupos" for k, v in sorted(tam.items(), reverse=True)))
    return "\n".join(L) + "\n"


# ----------------------------------------------------------------- pagina de conferencia

PAGINA = r"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>CD07b - paginas-casca: conferencia</title>
<style>
 body{font-family:system-ui,Segoe UI,Arial,sans-serif;margin:0;background:#f6f6f6;color:#222}
 header{background:#fff;padding:10px 16px;border-bottom:1px solid #ddd;position:sticky;top:0}
 h1{font-size:18px;margin:4px 0} #instr{font-size:14px;line-height:1.45;margin:6px 0}
 .barra{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:6px}
 main{padding:12px 16px} .caixa{background:#fff;border:1px solid #ddd;border-radius:6px;padding:10px;margin-bottom:10px}
 pre{white-space:pre-wrap;font-family:inherit;margin:0;font-size:15px;line-height:1.45} .pequeno{color:#666;font-size:13px}
 .feito{color:#0a7d2c;font-weight:700} fieldset{border:1px solid #ccc;margin:8px 0} label{margin-right:18px}
 textarea{width:100%;height:50px} li{font-size:14px}
</style></head><body>
<header>
 <h1>CD07b - páginas-casca: conferência (__N__ grupos; amostra __AMOSTRA_CURTA__)</h1>
 <div id="instr">Cada tela mostra um grupo de páginas <b>da mesma fonte com o mesmo texto</b> (lista de títulos e o texto
  da primeira). Responda se esse texto é <b>notícia</b>.<br>
  <b>Não é notícia (casca):</b> aviso de bloqueio ou de cadastro, página de erro, só menu, rodapé ou molde do site, sem
  notícia.<br>
  <b>É notícia:</b> o texto traz uma notícia de verdade, mesmo que repetida em vários endereços.<br>
  <b>Incerto:</b> só na dúvida real. As respostas ficam guardadas neste navegador; no fim, use "Baixar respostas (CSV)".</div>
 <div class="barra">
  <button id="ant">◀ Anterior</button><b id="pos"></b><button id="prox">Próximo ▶</button>
  <span id="cont" class="pequeno"></span><span class="pequeno">(setas ← → também navegam)</span>
  <button id="baixar">Baixar respostas (CSV)</button>
 </div>
</header>
<main>
 <div class="caixa"><b id="cab"></b><ul id="titulos"></ul></div>
 <div class="caixa"><pre id="texto"></pre></div>
 <form id="form" class="caixa">
  <fieldset><legend>Este texto é notícia?</legend>
   <label><input type="radio" name="resposta" value="nao_noticia"> não é notícia (casca)</label>
   <label><input type="radio" name="resposta" value="noticia"> é notícia</label>
   <label><input type="radio" name="resposta" value="incerto"> incerto</label></fieldset>
  <fieldset><legend>Observação (opcional)</legend><textarea name="observacao"></textarea></fieldset>
 </form>
</main>
__DADOS__
<script>
"use strict";
const AMOSTRA = "__AMOSTRA__";
const GRUPOS = JSON.parse(document.getElementById("indice").textContent);
const CHAVE = "cd07b_casca_" + AMOSTRA;
let resp = {};
try { resp = JSON.parse(localStorage.getItem(CHAVE) || "{}"); } catch (e) { resp = {}; }
let atual = 0;
function salvar() { try { localStorage.setItem(CHAVE, JSON.stringify(resp)); } catch (e) {} }
function contar() {
  const n = GRUPOS.filter(g => resp[g.grupo] && resp[g.grupo].resposta).length;
  const c = document.getElementById("cont");
  c.textContent = n + " de " + GRUPOS.length + " respondidos";
  c.className = n === GRUPOS.length ? "feito" : "pequeno";
}
function mostrar(i) {
  atual = Math.max(0, Math.min(GRUPOS.length - 1, i));
  const g = GRUPOS[atual], d = JSON.parse(document.getElementById("d" + g.grupo).textContent);
  document.getElementById("pos").textContent = "Grupo " + (atual + 1) + " de " + GRUPOS.length + " (" + g.grupo + ")";
  document.getElementById("cab").textContent = g.n + " páginas de " + g.fonte + " com o mesmo texto. Títulos:";
  const ul = document.getElementById("titulos"); ul.textContent = "";
  for (const t of d.titulos) { const li = document.createElement("li"); li.textContent = t; ul.appendChild(li); }
  if (g.n > d.titulos.length) { const li = document.createElement("li"); li.textContent = "… e mais " + (g.n - d.titulos.length); ul.appendChild(li); }
  document.getElementById("texto").textContent = d.texto;
  const r = resp[g.grupo] || {}, f = document.getElementById("form");
  for (const el of f.querySelectorAll("input[name=resposta]")) el.checked = (el.value === r.resposta);
  f.observacao.value = r.observacao || "";
  contar(); window.scrollTo(0, 0);
}
document.getElementById("form").addEventListener("change", () => {
  const g = GRUPOS[atual], f = document.getElementById("form");
  const sel = f.querySelector("input[name=resposta]:checked");
  resp[g.grupo] = {resposta: sel ? sel.value : "", observacao: f.observacao.value};
  salvar(); contar();
});
document.getElementById("form").observacao.addEventListener("input", () => {
  const g = GRUPOS[atual], f = document.getElementById("form");
  resp[g.grupo] = Object.assign(resp[g.grupo] || {}, {observacao: f.observacao.value}); salvar();
});
document.getElementById("ant").onclick = () => mostrar(atual - 1);
document.getElementById("prox").onclick = () => mostrar(atual + 1);
document.addEventListener("keydown", e => {
  if (e.target.tagName === "TEXTAREA") return;
  if (e.key === "ArrowLeft") mostrar(atual - 1);
  if (e.key === "ArrowRight") mostrar(atual + 1);
});
function campo(s) { s = String(s == null ? "" : s); return '"' + s.replace(/"/g, '""') + '"'; }
document.getElementById("baixar").onclick = () => {
  const linhas = [["grupo", "n_paginas", "resposta", "observacao", "amostra_sha256"].map(campo).join(",")];
  for (const g of GRUPOS) {
    const r = resp[g.grupo] || {};
    linhas.push([g.grupo, g.n, r.resposta || "", r.observacao || "", AMOSTRA].map(campo).join(","));
  }
  const blob = new Blob(["\ufeff" + linhas.join("\r\n") + "\r\n"], {type: "text/csv;charset=utf-8"});
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "__ARQUIVO__";
  document.body.appendChild(a); a.click(); a.remove();
};
mostrar(0);
</script>
</body></html>
"""


def json_script(x) -> str:
    return (json.dumps(x, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
            .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def montar_pagina(gs: list[dict], textos: dict[str, dict], amostra_sha: str) -> str:
    indice = [{"grupo": g["grupo"], "fonte": g["fonte"], "n": len(g["urls"])} for g in gs]
    blocos = [f'<script type="application/json" id="indice">{json_script(indice)}</script>']
    for g in gs:
        ts = [textos.get(u, {}) for u in g["urls"]]
        d = {"titulos": [t.get("titulo", "") or "(sem titulo)" for t in ts[:MAX_TITULOS]],
             "texto": ts[0].get("texto", "") if ts else ""}
        blocos.append(f'<script type="application/json" id="d{g["grupo"]}">{json_script(d)}</script>')
    return (PAGINA.replace("__DADOS__", "\n".join(blocos)).replace("__AMOSTRA_CURTA__", amostra_sha[:12])
            .replace("__AMOSTRA__", amostra_sha).replace("__N__", str(len(gs))).replace("__ARQUIVO__", ARQUIVO_ROTULOS))


CAMPOS_GRUPOS = ["grupo", "fonte", "n_paginas", "ordem", "url", "data_publicacao_utc", "n_shingles"]


def tabela_grupos(gs: list[dict], paginas: list[dict]) -> list[dict]:
    info = {x["url"]: x for x in paginas}
    return [{"grupo": g["grupo"], "fonte": g["fonte"], "n_paginas": len(g["urls"]), "ordem": k, "url": u,
             "data_publicacao_utc": info[u]["data_publicacao_utc"], "n_shingles": info[u]["n_shingles"]}
            for g in gs for k, u in enumerate(g["urls"], 1)]


def executar_preparar(a: argparse.Namespace) -> int:
    raiz = Path(a.root).resolve()
    man, pares, paginas = ler_calculo(raiz)
    gs = grupos(pares, paginas)
    n_pr = sum(1 for x in paginas if x["escopo"] == ESCOPO)
    texto = resumo_grupos(gs, n_pr)
    print(texto, end="")
    if not gs:
        print("Nenhum grupo: nada a conferir.")
        return 0
    if not a.write:
        print("Para gravar: preparar --write")
        return 0
    parq = raiz / man["entrada"]["pasta"] / "cd07b_textos.parquet"
    if sha_arquivo(parq) != man["entrada"]["sha256"]["parquet"]:
        raise Parada("o parquet da entrada mudou depois do calculo das duplicatas; nada foi gravado")
    import pyarrow.parquet as pq
    alvo = {u for g in gs for u in g["urls"]}
    t = pq.read_table(parq, columns=["url", "titulo", "texto"]).to_pydict()
    textos = {u: {"titulo": ti, "texto": tx} for u, ti, tx in zip(t["url"], t["titulo"], t["texto"]) if u in alvo}
    faltam = alvo - set(textos)
    if faltam:
        raise Parada(f"{len(faltam)} paginas dos grupos nao estao no parquet da entrada; nada foi gravado")
    tabela = csv_bytes(CAMPOS_GRUPOS, tabela_grupos(gs, paginas))
    amostra_sha = sha_bytes(tabela)
    arquivos = {"cd07b_casca_grupos.csv": tabela, "cd07b_casca_resumo.txt": texto.encode("utf-8"),
                "cd07b_casca_pagina.html": montar_pagina(gs, textos, amostra_sha).encode("utf-8")}
    m = {"etapa": "S5 preparar", "versao": VERSAO, "script_sha256": sha_arquivo(Path(__file__)), "criado_em_utc": agora(),
         "proposta": "claude/proposta_cd07b_dup_s4b_s5_v1.md; ok S4b e S5 em 02/12/2026, 6h51",
         "regra": {"escopo": ESCOPO, "mesma_fonte": True, "jaccard_sem_trocar_digitos_min": LIMIAR,
                   "grupo_min_paginas": MIN_GRUPO},
         "calculo": CALC, "calculo_manifesto_sha256": sha_arquivo(raiz / CALC / MAN_CALC),
         "amostra_sha256": amostra_sha, "grupos": len(gs), "paginas": len(alvo),
         "so_no_wsl": ["cd07b_casca_pagina.html"]}
    gravar_pasta(raiz / CAND, arquivos, m, MAN_CAND)
    print(f"Gravado em {CAND} (amostra {amostra_sha[:12]})")
    return 0


# ----------------------------------------------------------------- avaliar

CAMPOS_PAGINAS = ["url", "fonte", "grupo", "n_paginas_grupo", "data_publicacao_utc", "resposta", "nao_e_noticia"]
CAMPOS_RESP = ["grupo", "fonte", "n_paginas", "resposta"]


def juntar(tabela: list[dict], rot: list[dict], amostra_sha: str) -> dict[str, str]:
    precisa = {"grupo", "resposta", "amostra_sha256"}
    if not rot or not precisa <= set(rot[0]):
        raise Parada(f"o CSV de respostas nao tem as colunas {sorted(precisa)}")
    grupos_t = {x["grupo"] for x in tabela}
    resp: dict[str, str] = {}
    for r in rot:
        if r["amostra_sha256"] != amostra_sha:
            raise Parada("o CSV de respostas e de outra preparacao (amostra_sha256 diferente)")
        if r["grupo"] not in grupos_t:
            raise Parada(f"grupo desconhecido nas respostas: {r['grupo']}")
        v = (r["resposta"] or "").strip().lower()
        if v in RESPOSTAS:
            resp[r["grupo"]] = v
    faltam = sorted(grupos_t - set(resp))
    if faltam:
        raise Parada(f"{len(faltam)} grupos sem resposta valida (por exemplo: {', '.join(faltam[:8])}); "
                     "complete a pagina e baixe o CSV de novo")
    return resp


def executar_avaliar(a: argparse.Namespace) -> int:
    raiz = Path(a.root).resolve()
    pasta = raiz / CAND
    man_p = pasta / MAN_CAND
    if not man_p.exists():
        raise Parada(f"{CAND} nao existe; rode antes 'preparar --write'")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    for nome, s in man["outputs_sha256"].items():
        if sha_arquivo(pasta / nome) != s:
            raise Parada(f"{CAND}/{nome} nao confere com o manifesto")
    tabela = ler_csv(pasta / "cd07b_casca_grupos.csv")
    rot_p = Path(a.rotulos)
    resp = juntar(tabela, ler_csv(rot_p), man["amostra_sha256"])
    por_grupo: dict[str, dict] = {}
    for x in tabela:
        por_grupo.setdefault(x["grupo"], {"fonte": x["fonte"], "n": int(x["n_paginas"])})
    paginas = [{"url": x["url"], "fonte": x["fonte"], "grupo": x["grupo"], "n_paginas_grupo": x["n_paginas"],
                "data_publicacao_utc": x["data_publicacao_utc"], "resposta": resp[x["grupo"]],
                "nao_e_noticia": int(resp[x["grupo"]] == "nao_noticia")} for x in tabela]
    L = [f"CD07b paginas-casca {VERSAO} - avaliar (S5; preparacao {man['amostra_sha256'][:12]})"]
    for v in RESPOSTAS:
        gs_ = [g for g in por_grupo if resp[g] == v]
        L.append(f"  {v}: {len(gs_)} grupos, {sum(por_grupo[g]['n'] for g in gs_)} paginas")
    sai = [p for p in paginas if p["nao_e_noticia"]]
    L.append(f"Saem do dataset de sentimento (nao e noticia): {len(sai)} paginas")
    por_f = Counter(p["fonte"] for p in sai)
    if por_f:
        L.append("  por fonte: " + ", ".join(f"{f} {k}" for f, k in sorted(por_f.items(), key=lambda kv: (-kv[1], kv[0]))))
    texto = "\n".join(L) + "\n"
    print(texto, end="")
    if not a.write:
        print("Para gravar: avaliar --write")
        return 0
    respostas = [{"grupo": g, "fonte": d["fonte"], "n_paginas": d["n"], "resposta": resp[g]} for g, d in por_grupo.items()]
    arquivos = {"cd07b_casca_paginas.csv": csv_bytes(CAMPOS_PAGINAS, paginas),
                "cd07b_casca_respostas.csv": csv_bytes(CAMPOS_RESP, respostas),
                "cd07b_casca_resumo.txt": texto.encode("utf-8")}
    m = {"etapa": "S5 avaliar", "versao": VERSAO, "script_sha256": sha_arquivo(Path(__file__)), "criado_em_utc": agora(),
         "regra_decisao": "so os grupos nao_noticia saem do dataset de sentimento; noticia e incerto ficam",
         "rotulos_sha256": sha_arquivo(rot_p), "amostra_sha256": man["amostra_sha256"],
         "candidatos_manifesto_sha256": sha_arquivo(man_p), "paginas_nao_noticia": len(sai),
         "observacoes_so_no_wsl": True}
    gravar_pasta(raiz / SAIDA, arquivos, m, MAN_SAIDA)
    print(f"Gravado em {SAIDA}")
    return 0


# ----------------------------------------------------------------- self-test

def self_test() -> int:
    import pandas as pd
    n_ok, falhas = [0], []

    def checa(c: bool, msg: str) -> None:
        n_ok[0] += 1
        if not c:
            falhas.append(msg)
    segredo = "qzsegredo"
    with tempfile.TemporaryDirectory() as td:
        raiz = Path(td)
        ent = "data/text_corpus/staging/cd07b_textos_v5"
        (raiz / ent).mkdir(parents=True)
        calc = raiz / CALC
        calc.mkdir(parents=True)
        pag, par, parq = [], [], []

        def add(url, fonte, dia, texto, n_sh, escopo="principal"):
            pag.append({"url": url, "fonte": fonte, "escopo": escopo, "data_publicacao_utc": f"2025-01-{dia:02d}T10:00:00+00:00",
                        "n_shingles": n_sh})
            parq.append({"url": url, "titulo": f"Titulo {url} </script>", "texto": texto})

        def liga(u, v, jd, j=None, escopo="principal"):
            fa = next(x["fonte"] for x in pag if x["url"] == u)
            fb = next(x["fonte"] for x in pag if x["url"] == v)
            par.append({"escopo": escopo, "url_a": u, "url_b": v, "fonte_a": fa, "fonte_b": fb,
                        "jaccard": f"{(j if j is not None else jd):.4f}", "jaccard_com_digitos": f"{jd:.4f}"})
        # grupo de 4 cascas do acionista (cadeia, nao estrela: componente conexo)
        for k in range(4):     # datas em ordem inversa a dos enderecos
            add(f"ac/{k}", "acionista", 13 - k, f"Conteudo exclusivo para cadastrados {segredo} <b>&amp;</b>", 27)
        liga("ac/1", "ac/0", 1.0)
        liga("ac/2", "ac/1", 0.97)
        liga("ac/3", "ac/2", 0.951)
        # par de copias da mesma noticia no mesmo site (grupo de 2)
        add("fe/a", "fundsexplorer", 3, "noticia longa " * 50, 370)
        add("fe/a-2", "fundsexplorer", 4, "noticia longa " * 50, 370)
        liga("fe/a-2", "fe/a", 1.0)
        # tabela diaria com outros numeros: J com digitos -> 0 alto, sem trocar digitos baixo -> fora
        add("im/1", "infomoney", 5, "ofertas 1 2 3", 200)
        add("im/2", "infomoney", 6, "ofertas 4 5 6", 200)
        liga("im/2", "im/1", 0.78, j=1.0)
        # abaixo do limiar e entre fontes: fora
        add("x/1", "suno", 7, "a", 100)
        add("x/2", "suno", 8, "b", 100)
        liga("x/2", "x/1", 0.949)
        add("y/1", "fiis", 9, "c", 100)
        liga("y/1", "x/1", 1.0)
        # outro escopo: fora
        add("v/1", "capitalizo", 1, "d", 50, escopo="video")
        add("v/2", "capitalizo", 2, "d", 50, escopo="video")
        liga("v/2", "v/1", 1.0, escopo="video")
        pd.DataFrame(parq).to_parquet(raiz / ent / "cd07b_textos.parquet", index=False)
        campos_par = ["escopo", "url_a", "url_b", "fonte_a", "fonte_b", "jaccard", "jaccard_com_digitos"]
        (calc / "cd07b_dup_pares.csv").write_bytes(csv_bytes(campos_par, par))
        (calc / "cd07b_dup_paginas.csv").write_bytes(csv_bytes(list(pag[0]), pag))
        man_calc = {"entrada": {"pasta": ent, "sha256": {"parquet": sha_arquivo(raiz / ent / "cd07b_textos.parquet")}},
                    "outputs_sha256": {n: sha_arquivo(calc / n) for n in ("cd07b_dup_pares.csv", "cd07b_dup_paginas.csv")}}
        (calc / MAN_CALC).write_text(json.dumps(man_calc), encoding="utf-8")

        gs = grupos(ler_csv(calc / "cd07b_dup_pares.csv"), ler_csv(calc / "cd07b_dup_paginas.csv"))
        checa([(g["grupo"], g["fonte"], len(g["urls"])) for g in gs] == [("G001", "acionista", 4), ("G002", "fundsexplorer", 2)],
              f"grupos: so os da mesma fonte, J sem trocar digitos >= 0,95, principal ({[(g['fonte'], len(g['urls'])) for g in gs]})")
        checa(gs[0]["urls"] == ["ac/3", "ac/2", "ac/1", "ac/0"], "grupo por componente conexo, em ordem de data")
        txt = resumo_grupos(gs, 11)
        checa("Grupos: 2; paginas: 6 de 11" in txt and "acionista: 1 grupos, 4 paginas" in txt, "resumo")
        me = Path(__file__).resolve()

        def roda(*args: str) -> tuple[int, str]:
            p = subprocess.run([sys.executable, str(me), *args, "--root", str(raiz)], capture_output=True, text=True)
            return p.returncode, p.stdout + p.stderr
        rc, out = roda("preparar")
        checa(rc == 0 and "Para gravar" in out and not (raiz / CAND).exists(), "previa do preparar nao grava")
        pq_p = raiz / ent / "cd07b_textos.parquet"
        pq_b = pq_p.read_bytes()
        pd.DataFrame(parq + [{"url": "z", "titulo": "z", "texto": "z"}]).to_parquet(pq_p, index=False)
        rc, out = roda("preparar", "--write")
        checa(rc == 2 and "parquet da entrada mudou" in out and not (raiz / CAND).exists(), "parquet alterado: para sem gravar")
        pq_p.write_bytes(pq_b)
        rc, out = roda("preparar", "--write")
        checa(rc == 0 and (raiz / CAND / "cd07b_casca_pagina.html").exists(), "preparar --write grava: " + out[-200:])
        mc = json.loads((raiz / CAND / MAN_CAND).read_text(encoding="utf-8"))
        tab_b = (raiz / CAND / "cd07b_casca_grupos.csv").read_bytes()
        checa(segredo.encode() not in tab_b and b"Titulo" not in tab_b, "tabela dos grupos sem texto (vai ao espelho)")
        checa(mc["amostra_sha256"] == sha_bytes(tab_b) and mc["regra"]["jaccard_sem_trocar_digitos_min"] == 0.95,
              "manifesto com a regra e a amostra")
        pg = (raiz / CAND / "cd07b_casca_pagina.html").read_text(encoding="utf-8")
        blocos = re.findall(r'<script type="application/json" id="(d?G?\w+)">(.*?)</script>', pg, re.S)
        checa(all("<" not in b and ">" not in b and "&" not in b for _, b in blocos), "dados da pagina escapados")
        dG1 = json.loads(next(b for i, b in blocos if i == "dG001"))
        checa(segredo in dG1["texto"] and "<b>&amp;</b>" in dG1["texto"] and len(dG1["titulos"]) == 4
              and dG1["titulos"][0].endswith("</script>"), "texto e titulos voltam iguais depois do escape")
        checa('a.download = "cd07b_casca_rotulos.csv"' in pg, "nome do arquivo baixado")
        node = shutil.which("node")
        nota = "node ausente: node --check feito nos testes da entrega"
        if node:
            js = re.findall(r"<script>(.*?)</script>", pg, re.S)
            (raiz / "p.js").write_text(js[-1], encoding="utf-8")
            pr = subprocess.run([node, "--check", str(raiz / "p.js")], capture_output=True, text=True)
            checa(pr.returncode == 0, "node --check da pagina: " + pr.stderr[-200:])
            nota = "node --check feito"
        rc, out = roda("preparar", "--write")
        checa(rc == 2 and "ja existe" in out, "preparar nao sobrescreve")

        def rot(respostas: dict, nome: str, sha: str | None = None) -> str:
            ls = [{"grupo": g, "n_paginas": n, "resposta": respostas.get(g, ""), "observacao": f"obs {segredo}",
                   "amostra_sha256": sha or mc["amostra_sha256"]} for g, n in (("G001", 4), ("G002", 2))]
            p = raiz / nome
            p.write_bytes(("\ufeff" + pd.DataFrame(ls).to_csv(index=False)).encode("utf-8"))
            return str(p)
        rc, out = roda("avaliar", "--rotulos", rot({"G001": "nao_noticia"}, "r1.csv"))
        checa(rc == 2 and "sem resposta" in out, "grupo sem resposta: para")
        rc, out = roda("avaliar", "--rotulos", rot({"G001": "nao_noticia", "G002": "noticia"}, "r2.csv", "f" * 64))
        checa(rc == 2 and "outra preparacao" in out, "respostas de outra preparacao: para")
        p_ok = rot({"G001": "nao_noticia", "G002": "incerto"}, "r3.csv")
        rc, out = roda("avaliar", "--rotulos", p_ok)
        checa(rc == 0 and "Saem do dataset de sentimento (nao e noticia): 4 paginas" in out
              and "incerto: 1 grupos, 2 paginas" in out and not (raiz / SAIDA).exists(), "avaliar previa: " + out[-200:])
        rc, out = roda("avaliar", "--rotulos", p_ok, "--write")
        checa(rc == 0 and (raiz / SAIDA / "cd07b_casca_paginas.csv").exists(), "avaliar --write grava")
        pp = {x["url"]: x for x in ler_csv(raiz / SAIDA / "cd07b_casca_paginas.csv")}
        checa(all(pp[f"ac/{k}"]["nao_e_noticia"] == "1" for k in range(4)) and pp["fe/a"]["nao_e_noticia"] == "0"
              and pp["fe/a-2"]["nao_e_noticia"] == "0",
              "so o grupo nao_noticia sai; incerto fica")
        saida = b"".join((raiz / SAIDA / n).read_bytes() for n in os.listdir(raiz / SAIDA))
        checa(segredo.encode() not in saida and b"obs " not in saida, "resultado sem texto e sem observacoes")
        rc, out = roda("avaliar", "--rotulos", p_ok, "--write")
        checa(rc == 2 and "ja existe" in out, "avaliar nao sobrescreve")
        # calculo alterado: para
        (calc / "cd07b_dup_pares.csv").write_bytes((calc / "cd07b_dup_pares.csv").read_bytes() + b"\n")
        rc, out = roda("preparar")
        checa(rc == 2 and "nao confere" in out, "calculo alterado: para")
    print(f"CD07b-CASCA-TESTE: {'APROVADO' if not falhas else 'REPROVADO'} ({n_ok[0] - len(falhas)} de {n_ok[0]} "
          f"verificacoes; {nota}; projeto real nao foi tocado)")
    for f in falhas:
        print("FALHOU:", f)
    return 0 if not falhas else 1


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--self-test" in argv:
        return self_test()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("preparar")
    p.add_argument("--root", default=".")
    p.add_argument("--write", action="store_true")
    v = sub.add_parser("avaliar")
    v.add_argument("--root", default=".")
    v.add_argument("--rotulos", required=True)
    v.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    try:
        return {"preparar": executar_preparar, "avaliar": executar_avaliar}[a.cmd](a)
    except Parada as e:
        print(f"PARE: {e}")
        return e.codigo


if __name__ == "__main__":
    sys.exit(main())
