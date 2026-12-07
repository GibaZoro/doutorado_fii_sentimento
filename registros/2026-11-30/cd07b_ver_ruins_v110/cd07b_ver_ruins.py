"""CD07b - conferencia humana, as cegas, do diagnostico da M1a (30 paginas da v1 x v2).

Por que: o diagnostico da M1a (cd07b_diag_m1a 1.0.0) classificou paginas sem ler o texto (D2). Aqui o usuario le a v1 e
a v2 lado a lado e da um rotulo por pagina, sem saber a previsao do Claude, que foi gravada antes (com sha256) num
arquivo separado. Depois, 'comparar' mede a concordancia (proporcao e kappa de Cohen) e confere se a trava de cobertura
de 80% da proposta 1.0.1 separaria as paginas como o usuario separou.

Rotulos:
  A = a v2 tem toda a noticia; o que saiu era lixo
  B = a v2 perdeu parte da noticia
  C = a v2 perdeu quase toda a noticia
  D = nao e noticia (modelo, video sem texto ou so lixo)

Revisao 1.1.0 (30/11/2026): comando 'motivos'. Para algumas paginas, cada linha da v1 que nao esta na v2 aparece com a
cor do motivo: molde (linha repetida na fonte, com o numero de paginas), fora do recorte da regra, removida pelos blocos
da regra, ou perdida pela trafilatura no recorte. O usuario marca em que cor estava o texto da noticia que faltou. Le a
limpeza 1.0.0 instalada (sha256 conferido) e o coletor 1.2.0 como bibliotecas, o WARC, a lista de molde (so no WSL).

D2: as paginas HTML tem texto e ficam so no WSL (logs/cd07b_ver_ruins/); os CSV de rotulos e os resultados nao tem texto.
Nada e gravado em data/.
Uso:
  python cd07b_ver_ruins.py pagina   --root . --itens itens_ver_ruins.csv
  python cd07b_ver_ruins.py comparar --root . --itens itens_ver_ruins.csv --previsoes previsoes_claude.csv
                                     --rotulos <csv baixado> --saida <pasta sem texto>
  python cd07b_ver_ruins.py motivos  --root . --itens itens_ver_ruins.csv --so 1,5,19 --saida <pasta sem texto>
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

REVISAO = "1.1.0"
V1 = "data/text_corpus/staging/cd07b_textos_v1"
V2 = "data/text_corpus/staging/cd07b_textos_v2"
ROTULOS = ("A", "B", "C", "D")
DESCRICAO = {"A": "a v2 tem toda a noticia; o que saiu era lixo", "B": "a v2 perdeu parte da noticia",
             "C": "a v2 perdeu quase toda a noticia", "D": "nao e noticia (modelo, video sem texto ou so lixo)"}
LIMIAR_TRAVA = 80


def sha256_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def norm2(s: str) -> str:
    return " ".join(re.sub(r"[\W_]+", " ", (s or "").lower()).split())


def ler_csv(p: Path) -> list[dict]:
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def textos(raiz: Path, pasta: str, urls: set) -> tuple[dict, str]:
    """(url -> (titulo, texto)) da versao, com o parquet conferido pelo manifesto."""
    import pandas as pd
    p = raiz / pasta
    man = json.loads((p / "cd07b_textos_manifesto.json").read_text(encoding="utf-8"))
    sha = sha256_arquivo(p / "cd07b_textos.parquet")
    esperado = (man.get("outputs_sha256") or man.get("saidas_sha256") or {}).get("cd07b_textos.parquet")
    if esperado != sha:
        raise SystemExit(f"O parquet de {pasta} nao confere com o manifesto. Nada foi feito.")
    df = pd.read_parquet(p / "cd07b_textos.parquet", columns=["url", "titulo", "texto"])
    df = df[df["url"].isin(urls)]
    return {r.url: (r.titulo or "", r.texto or "") for r in df.itertuples()}, sha


# ----------------------------------------------------------------- pagina

def linhas_marcadas(a: str, b: str) -> list[tuple[str, bool]]:
    """Linhas de a, marcando as que nao estao em b (comparacao normalizada)."""
    em_b = {norm2(l) for l in b.split("\n")}
    return [(l, norm2(l) not in em_b and bool(l.strip())) for l in a.split("\n")]


def montar_html(itens: list[dict], tx1: dict, tx2: dict, sha_itens: str) -> str:
    dados = []
    for x in itens:
        t1, v1 = tx1.get(x["url"], ("", ""))
        t2, v2 = tx2.get(x["url"], ("", ""))
        dados.append({"item": x["item"], "url": x["url"], "fonte": x["fonte"], "titulo_v1": t1, "titulo_v2": t2,
                      "v1": linhas_marcadas(v1, v2), "v2": linhas_marcadas(v2, v1),
                      "n1": len(v1), "n2": len(v2), "falta": int(x["url"] not in tx1 or x["url"] not in tx2)})
    js = json.dumps(dados, ensure_ascii=False).replace("</", "<\\/")
    desc = json.dumps(DESCRICAO, ensure_ascii=False)
    return f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<title>CD07b - conferencia v1 x v2 (as cegas)</title>
<style>
body{{font-family:system-ui,sans-serif;margin:0;background:#f6f6f4;color:#222}}
header{{position:sticky;top:0;background:#fff;border-bottom:1px solid #ccc;padding:8px 16px;z-index:2}}
.item{{background:#fff;margin:16px;padding:12px 16px;border:1px solid #ddd;border-radius:6px}}
.cols{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}
.col{{max-height:520px;overflow:auto;border:1px solid #eee;padding:6px;font-size:14px;line-height:1.4}}
.l{{margin:0 0 4px 0;white-space:pre-wrap}} .fora{{background:#fbd5d5}} .novo{{background:#d6f5d6}}
.rot label{{margin-right:14px;display:inline-block}} .feito{{border-color:#5a5}}
small{{color:#666}} button{{padding:6px 12px}}
</style></head><body>
<header><b>CD07b - conferencia v1 x v2</b> | itens: {sha_itens[:12]} |
<span id="cont"></span> | <button onclick="baixar()">Baixar CSV rotulado</button>
<div><small>Vermelho: linha da v1 que nao esta na v2. Verde: linha da v2 que nao estava na v1.
A: a v2 tem toda a noticia, o que saiu era lixo | B: perdeu parte da noticia | C: perdeu quase toda | D: nao e noticia
(modelo, video sem texto ou so lixo). O titulo nao conta.</small></div></header>
<div id="lista"></div>
<script>
const D = {js};
const DESC = {desc};
const ITENS_SHA = "{sha_itens}";
const CHAVE = "cd07b_ver_ruins_" + ITENS_SHA.slice(0, 12);
let R = {{}};
try {{ R = JSON.parse(localStorage.getItem(CHAVE) || "{{}}"); }} catch (e) {{ R = {{}}; }}
function guardar() {{ try {{ localStorage.setItem(CHAVE, JSON.stringify(R)); }} catch (e) {{}} }}
function esc(s) {{ return s.replace(/[&<>"]/g, c => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}})[c]); }}
function col(ls, cls) {{ return ls.map(([t, m]) => '<p class="l' + (m ? " " + cls : "") + '">' + (esc(t) || "&nbsp;") + "</p>").join(""); }}
function desenhar() {{
  document.getElementById("lista").innerHTML = D.map(x => `
  <div class="item ${{R[x.item] ? "feito" : ""}}" id="i${{x.item}}">
    <b>Item ${{x.item}} de ${{D.length}}</b> - ${{esc(x.fonte)}} - <a href="${{esc(x.url)}}" target="_blank" rel="noopener">pagina original</a>
    ${{x.falta ? "<b> (texto nao encontrado numa das versoes)</b>" : ""}}
    <div><small>Titulo v1: ${{esc(x.titulo_v1)}} | Titulo v2: ${{esc(x.titulo_v2)}}</small></div>
    <div class="cols"><div><b>v1</b> <small>(${{x.n1}} caracteres)</small><div class="col">${{col(x.v1, "fora")}}</div></div>
    <div><b>v2</b> <small>(${{x.n2}} caracteres)</small><div class="col">${{col(x.v2, "novo")}}</div></div></div>
    <div class="rot">${{["A","B","C","D"].map(r => `<label><input type="radio" name="r${{x.item}}" value="${{r}}"
      ${{R[x.item] === r ? "checked" : ""}} onchange="marcar('${{x.item}}','${{r}}')"> <b>${{r}}</b> ${{esc(DESC[r])}}</label>`).join("")}}</div>
  </div>`).join("");
  contar();
}}
function marcar(i, r) {{ R[i] = r; guardar(); document.getElementById("i" + i).classList.add("feito"); contar(); }}
function contar() {{ document.getElementById("cont").textContent = Object.keys(R).length + " de " + D.length + " rotulados"; }}
function q(s) {{ return '"' + String(s).replace(/"/g, '""') + '"'; }}
function baixar() {{
  const ls = [["item","url","fonte","rotulo","itens_sha256"].map(q).join(",")];
  D.forEach(x => ls.push([x.item, x.url, x.fonte, R[x.item] || "", ITENS_SHA].map(q).join(",")));
  const b = new Blob(["\\ufeff" + ls.join("\\r\\n") + "\\r\\n"], {{type: "text/csv"}});
  const a = document.createElement("a"); a.href = URL.createObjectURL(b); a.download = "cd07b_ver_ruins_rotulos.csv"; a.click();
}}
desenhar();
</script></body></html>
"""


def cmd_pagina(a) -> int:
    raiz = Path(a.root).resolve()
    itens_p = Path(a.itens)
    itens = ler_csv(itens_p)
    sha_itens = sha256_arquivo(itens_p)
    urls = {x["url"] for x in itens}
    tx1, _ = textos(raiz, V1, urls)
    tx2, _ = textos(raiz, V2, urls)
    faltam = [x["item"] for x in itens if x["url"] not in tx1 or x["url"] not in tx2]
    destino = raiz / "logs" / "cd07b_ver_ruins" / f"pagina_ver_ruins_{datetime.now():%Y%m%d_%H%M%S}.html"
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("x", encoding="utf-8") as f:
        f.write(montar_html(itens, tx1, tx2, sha_itens))
    print(f"CD07b conferencia v1 x v2 {REVISAO}: {len(itens)} paginas (itens sha256 {sha_itens[:12]})")
    if faltam:
        print(f"ATENCAO: texto nao encontrado para os itens {faltam}")
    print(f"Pagina (so no WSL, tem texto): {destino}")
    if shutil.which("explorer.exe") and shutil.which("wslpath"):
        win = subprocess.run(["wslpath", "-w", str(destino)], capture_output=True, text=True).stdout.strip()
        subprocess.run(["explorer.exe", win], capture_output=True)
        print("Aberta no navegador. Rotule e clique em 'Baixar CSV rotulado' (vai para Downloads).")
    return 0


# ----------------------------------------------------------------- comparar

def kappa(pares: list[tuple[str, str]]) -> tuple[float, float]:
    n = len(pares)
    if not n:
        return float("nan"), float("nan")
    po = sum(a == b for a, b in pares) / n
    ca, cb = Counter(a for a, _ in pares), Counter(b for _, b in pares)
    pe = sum(ca[k] * cb[k] for k in ROTULOS) / (n * n)
    return po, (po - pe) / (1 - pe) if pe < 1 else float("nan")


def cmd_comparar(a) -> int:
    itens_p, prev_p, rot_p = Path(a.itens), Path(a.previsoes), Path(a.rotulos)
    sha_itens, sha_prev = sha256_arquivo(itens_p), sha256_arquivo(prev_p)
    if a.sha_previsoes and sha_prev != a.sha_previsoes:
        raise SystemExit("As previsoes nao conferem com o sha256 pre-registrado. Nada foi feito.")
    itens = {x["item"]: x for x in ler_csv(itens_p)}
    prev = {x["item"]: x for x in ler_csv(prev_p)}
    rot = ler_csv(rot_p)
    if any(r.get("itens_sha256") != sha_itens for r in rot):
        raise SystemExit("O CSV de rotulos e de outra lista de itens. Nada foi feito.")
    if {r["item"] for r in rot} != set(itens) or any(prev[i]["url"] != itens[i]["url"] for i in itens):
        raise SystemExit("Itens do CSV de rotulos ou das previsoes diferentes da lista. Nada foi feito.")
    pares, linhas = [], []
    for r in sorted(rot, key=lambda r: int(r["item"])):
        i, u = r["item"], (r["rotulo"] or "").strip().upper()
        p = prev[i]
        cob = p.get("cobertura", "")
        trava = "" if cob in ("", "-") else ("sim" if float(cob) < LIMIAR_TRAVA else "nao")
        linhas.append({"item": i, "url": r["url"], "fonte": r["fonte"], "grupo_diag": p["grupo"],
                       "rotulo_usuario": u, "previsao_claude": p["previsao"], "concorda": int(u == p["previsao"]) if u else "",
                       "cobertura_diag": cob, "trava_80": trava})
        if u in ROTULOS:
            pares.append((u, p["previsao"]))
    po, k = kappa(pares)
    out = [f"CD07b - conferencia v1 x v2 {REVISAO}: concordancia usuario x previsao do Claude",
           f"itens sha256 {sha_itens}; previsoes sha256 {sha_prev} (pre-registradas); rotulos sha256 {sha256_arquivo(rot_p)}",
           f"rotulados: {len(pares)} de {len(rot)}",
           f"concordancia: {po:.2f} ({sum(a == b for a, b in pares)} de {len(pares)}); kappa de Cohen: {k:.2f}", "",
           "Matriz (linhas: usuario; colunas: Claude):", "      " + "  ".join(f"{c:>3}" for c in ROTULOS)]
    for u in ROTULOS:
        out.append(f"  {u}   " + "  ".join(f"{sum(1 for a, b in pares if a == u and b == c):>3}" for c in ROTULOS))
    com_cob = [x for x in linhas if x["trava_80"] and x["rotulo_usuario"] in ROTULOS]
    out += ["", f"Trava de {LIMIAR_TRAVA}% (paginas com cobertura medida: {len(com_cob)}):"]
    for t in ("sim", "nao"):
        c = Counter(x["rotulo_usuario"] for x in com_cob if x["trava_80"] == t)
        out.append(f"  trava {'pega' if t == 'sim' else 'nao pega'}: " + ", ".join(f"{r} {c.get(r, 0)}" for r in ROTULOS))
    out += ["  (a trava quer pegar as paginas que o usuario marcou C e deixar as A)", "", "Itens:"]
    for x in linhas:
        out.append(f"  {x['item']:>2} {x['fonte']:<15} usuario {x['rotulo_usuario'] or '-'} | Claude {x['previsao_claude']} | "
                   f"cobertura {x['cobertura_diag'] or '-'} | trava {x['trava_80'] or '-'} | {x['url']}")
    texto_out = "\n".join(out) + "\n"
    print(texto_out)
    if a.saida:
        s = Path(a.saida)
        s.mkdir(parents=True, exist_ok=True)
        carimbo = f"{datetime.now():%Y%m%d_%H%M%S}"
        with (s / f"ver_ruins_resultado_{carimbo}.txt").open("x", encoding="utf-8") as f:
            f.write(texto_out)
        with (s / f"ver_ruins_resultado_{carimbo}.csv").open("x", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(linhas[0]))
            w.writeheader()
            w.writerows(linhas)
        shutil.copy2(rot_p, s / f"ver_ruins_rotulos_{carimbo}.csv")
        print(f"Resultado (sem texto) gravado em {s}")
    return 0


# ----------------------------------------------------------------- motivos (1.1.0)

SHA_LIMPEZA = "7512173a5a8f47dceb2d6ae4ff63c0bd1b13e430a1450a9b0208b6dd9c6a98c9"
MOTIVOS = {"molde": ("#e2d4f7", "molde (linha repetida na fonte)"), "fora": ("#fde2c4", "fora do recorte da regra"),
           "removida": ("#dddddd", "removida pelos blocos da regra"), "perdida": ("#fbc4c4", "perdida pela trafilatura no recorte"),
           "outro": ("#fff3a8", "outro (nao localizada)")}


def carregar_limpeza(raiz: Path):
    import importlib.util
    p = raiz / "scripts" / "cd07b_limpar_textos.py"
    if sha256_arquivo(p) != SHA_LIMPEZA:
        raise SystemExit("A limpeza instalada nao e a 1.0.0 (sha256). Nada foi feito.")
    spec = importlib.util.spec_from_file_location("cd07b_limpeza_ver", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def motivos_pagina(lim, col, raiz: Path, x: dict, v1: str, v2: str, molde: dict) -> list[tuple[str, str, str]]:
    """(linha da v1, motivo ou '' se esta na v2, detalhe sem texto)."""
    import copy as _copy
    import lxml.html
    n2 = lim.norm2
    em_v2 = {n2(l) for l in v2.split("\n")}
    regra = lim.REGRAS_SITE.get(x["fonte"])
    bruto_antes = bruto_depois = None
    if regra:
        html_txt, _ = lim.ler_html(col, raiz, x)
        doc = lxml.html.document_fromstring(re.sub(r"^\s*<\?xml[^>]*\?>", "", html_txt))
        C, _ = lim.achar_conteudo(doc, regra)
        if C is not None:
            bruto_antes = n2(lim.texto(C))
            Cr = _copy.deepcopy(C)
            lim.remover_blocos(Cr, regra["remover"])
            bruto_depois = n2(lim.texto(Cr))
    out = []
    for l in v1.split("\n"):
        k = n2(l)
        if not l.strip() or k in em_v2:
            out.append((l, "", ""))
            continue
        ch = lim.chave_linha(l)
        if ch and ch in molde:
            out.append((l, "molde", f"em {molde[ch]} paginas"))
        elif bruto_antes is None:
            out.append((l, "outro" if regra else "molde", ""))
        elif k and k in bruto_depois:
            out.append((l, "perdida", ""))
        elif k and k in bruto_antes:
            out.append((l, "removida", ""))
        else:
            out.append((l, "fora", ""))
    return out


def html_motivos(itens: list[dict], marcadas: dict, tx2: dict, sha_itens: str) -> str:
    dados = []
    for x in itens:
        _, v2 = tx2.get(x["url"], ("", ""))
        dados.append({"item": x["item"], "url": x["url"], "fonte": x["fonte"], "v1": marcadas[x["url"]],
                      "v2": linhas_marcadas(v2, "\n".join(l for l, _, _ in marcadas[x["url"]]))})
    js = json.dumps(dados, ensure_ascii=False).replace("</", "<\\/")
    cores = json.dumps(MOTIVOS, ensure_ascii=False)
    return f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<title>CD07b - motivo das linhas que sairam</title>
<style>
body{{font-family:system-ui,sans-serif;margin:0;background:#f6f6f4;color:#222}}
header{{position:sticky;top:0;background:#fff;border-bottom:1px solid #ccc;padding:8px 16px;z-index:2}}
.item{{background:#fff;margin:16px;padding:12px 16px;border:1px solid #ddd;border-radius:6px}}
.cols{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}
.col{{max-height:560px;overflow:auto;border:1px solid #eee;padding:6px;font-size:14px;line-height:1.4}}
.l{{margin:0 0 4px 0;white-space:pre-wrap}} .novo{{background:#d6f5d6}} .tag{{font-size:11px;color:#555}}
.leg span{{padding:1px 6px;margin-right:8px}} small{{color:#666}} button{{padding:6px 12px}}
</style></head><body>
<header><b>CD07b - motivo das linhas que sairam da v1</b> | itens: {sha_itens[:12]} |
<button onclick="baixar()">Baixar CSV</button>
<div class="leg" id="leg"></div>
<div><small>Para cada pagina, marque em que cor estava o texto da noticia que faltou na v2 (pode marcar mais de uma), ou
"nao faltou noticia".</small></div></header>
<div id="lista"></div>
<script>
const D = {js};
const M = {cores};
const ITENS_SHA = "{sha_itens}";
const CHAVE = "cd07b_ver_motivos_" + ITENS_SHA.slice(0, 12);
let R = {{}};
try {{ R = JSON.parse(localStorage.getItem(CHAVE) || "{{}}"); }} catch (e) {{ R = {{}}; }}
function guardar() {{ try {{ localStorage.setItem(CHAVE, JSON.stringify(R)); }} catch (e) {{}} }}
function esc(s) {{ return s.replace(/[&<>"]/g, c => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}})[c]); }}
document.getElementById("leg").innerHTML = Object.entries(M).map(([k, [c, t]]) => `<span style="background:${{c}}">${{esc(t)}}</span>`).join("")
  + '<span class="novo">verde: linha da v2 que nao estava na v1</span>';
const OPC = ["molde", "fora", "removida", "perdida", "outro", "nada"];
const NOME = {{molde: "roxo (molde)", fora: "laranja (fora do recorte)", removida: "cinza (blocos)", perdida: "vermelho (trafilatura)", outro: "amarelo (outro)", nada: "nao faltou noticia"}};
function linha([t, m, d]) {{
  const st = m ? ` style="background:${{M[m][0]}}"` : "";
  return `<p class="l"${{st}}>${{esc(t) || "&nbsp;"}}${{d ? ` <span class="tag">[${{esc(d)}}]</span>` : ""}}</p>`;
}}
function desenhar() {{
  document.getElementById("lista").innerHTML = D.map(x => `
  <div class="item"><b>Item ${{x.item}}</b> - ${{esc(x.fonte)}} - <a href="${{esc(x.url)}}" target="_blank" rel="noopener">pagina original</a>
    <div class="cols"><div><b>v1</b><div class="col">${{x.v1.map(linha).join("")}}</div></div>
    <div><b>v2</b><div class="col">${{x.v2.map(([t, m]) => `<p class="l${{m ? " novo" : ""}}">${{esc(t) || "&nbsp;"}}</p>`).join("")}}</div></div></div>
    <div>Onde estava a noticia que faltou? ${{OPC.map(o => `<label style="margin-right:12px"><input type="checkbox"
      ${{(R[x.item] || []).includes(o) ? "checked" : ""}} onchange="marcar('${{x.item}}','${{o}}',this.checked)"> ${{NOME[o]}}</label>`).join("")}}</div>
  </div>`).join("");
}}
function marcar(i, o, v) {{ const s = new Set(R[i] || []); v ? s.add(o) : s.delete(o); R[i] = [...s]; guardar(); }}
function q(s) {{ return '"' + String(s).replace(/"/g, '""') + '"'; }}
function baixar() {{
  const ls = [["item", "url", "fonte", ...OPC, "itens_sha256"].map(q).join(",")];
  D.forEach(x => ls.push([x.item, x.url, x.fonte, ...OPC.map(o => (R[x.item] || []).includes(o) ? 1 : 0), ITENS_SHA].map(q).join(",")));
  const b = new Blob(["\\ufeff" + ls.join("\\r\\n") + "\\r\\n"], {{type: "text/csv"}});
  const a = document.createElement("a"); a.href = URL.createObjectURL(b); a.download = "cd07b_ver_motivos.csv"; a.click();
}}
desenhar();
</script></body></html>
"""


def cmd_motivos(a) -> int:
    import pandas as pd
    raiz = Path(a.root).resolve()
    itens_p = Path(a.itens)
    sha_itens = sha256_arquivo(itens_p)
    so = {s.strip() for s in a.so.split(",") if s.strip()}
    itens = [x for x in ler_csv(itens_p) if not so or x["item"] in so]
    lim = carregar_limpeza(raiz)
    col, _ = lim.carregar_coletor(raiz / lim.COLETOR_PADRAO, lim.SHA_COLETOR)
    urls = {x["url"] for x in itens}
    tx1, _ = textos(raiz, V1, urls)
    tx2, _ = textos(raiz, V2, urls)
    meta = pd.read_csv(raiz / V2 / "cd07b_textos_meta.csv", dtype=str, keep_default_na=False, encoding="utf-8-sig")
    meta = {r["url"]: r for r in meta[meta["url"].isin(urls)].to_dict("records")}
    molde_csv = ler_csv(raiz / V2 / "cd07b_molde_linhas_COM_TEXTO.csv")
    marcadas, resumo = {}, []
    for x in itens:
        mol = {m["chave"]: m["paginas_corpus"] for m in molde_csv if m["fonte"] == x["fonte"]}
        ls = motivos_pagina(lim, col, raiz, meta[x["url"]], tx1[x["url"]][1], tx2[x["url"]][1], mol)
        marcadas[x["url"]] = ls
        c = Counter()
        for l, m, _ in ls:
            if m:
                c[m] += len(l.strip())
        resumo.append({"item": x["item"], "fonte": x["fonte"], "url": x["url"],
                       **{f"car_{k}": c.get(k, 0) for k in MOTIVOS}})
    destino = raiz / "logs" / "cd07b_ver_ruins" / f"pagina_motivos_{datetime.now():%Y%m%d_%H%M%S}.html"
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("x", encoding="utf-8") as f:
        f.write(html_motivos(itens, marcadas, tx2, sha_itens))
    print(f"CD07b motivos {REVISAO}: {len(itens)} paginas. Caracteres das linhas da v1 que nao estao na v2, por motivo:")
    for r in resumo:
        print(f"  item {r['item']:>2} {r['fonte']:<15} " + " | ".join(f"{k} {r['car_' + k]}" for k in MOTIVOS))
    if a.saida:
        s = Path(a.saida)
        with (s / f"ver_motivos_resumo_{datetime.now():%Y%m%d_%H%M%S}.csv").open("x", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(resumo[0]))
            w.writeheader()
            w.writerows(resumo)
        print(f"Resumo sem texto gravado em {s}")
    print(f"Pagina (so no WSL, tem texto): {destino}")
    if shutil.which("explorer.exe") and shutil.which("wslpath"):
        win = subprocess.run(["wslpath", "-w", str(destino)], capture_output=True, text=True).stdout.strip()
        subprocess.run(["explorer.exe", win], capture_output=True)
        print("Aberta no navegador. Marque e clique em 'Baixar CSV' (vai para Downloads).")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pagina")
    p.add_argument("--root", default=".")
    p.add_argument("--itens", required=True)
    c = sub.add_parser("comparar")
    c.add_argument("--itens", required=True)
    c.add_argument("--previsoes", required=True)
    c.add_argument("--sha-previsoes", default="")
    c.add_argument("--rotulos", required=True)
    c.add_argument("--saida", default="")
    m = sub.add_parser("motivos")
    m.add_argument("--root", default=".")
    m.add_argument("--itens", required=True)
    m.add_argument("--so", default="")
    m.add_argument("--saida", default="")
    a = ap.parse_args()
    sys.dont_write_bytecode = True
    import warnings
    warnings.filterwarnings("ignore")
    return {"pagina": cmd_pagina, "comparar": cmd_comparar, "motivos": cmd_motivos}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
