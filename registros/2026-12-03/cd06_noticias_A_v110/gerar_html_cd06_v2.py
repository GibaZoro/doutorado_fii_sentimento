#!/usr/bin/env python3
"""Pagina de rotulagem do CD06 com as diretrizes versao 2 (protocolo 26-A; proposta de revisao do CD06, 02/12/2026).

Script novo, ao lado do gerar_html_cd06.py 1.0.0, que nao muda. Revisao 1.1.0 (03/12/2026): aceita tambem o kit
kit_noticias_A.csv (as 250 frases de noticia de A, da cd06_v2_noticias), com o CSV cd06_noticias_A_v2_rotulado.csv;
nada mais muda, e as paginas dos outros kits saem iguais as da 1.0.0. Usa o modelo modelo_cd06_v2.html:
  - Q2 com FORA_DO_TEMA (D6), que bloqueia Q3 a Q5 (no CSV baixado, Q3 a Q5 ficam em branco);
  - definicoes curtas da v2 na tela; diretrizes v2 completas embutidas (botao "Diretrizes");
  - CSV baixado: cd06_<kit>_v2_rotulado.csv, com a coluna diretrizes = "v2:<8 primeiros hex do sha256>";
  - progresso salvo no navegador com chave propria da v2 (nao se mistura com paginas da v1).

Uso (raiz do projeto):
  python scripts/gerar_html_cd06_v2.py <kit.csv> --manifesto <cd06_amostras_manifesto.json>
      --modelo scripts/modelo_cd06_v2.html --diretrizes <DIRETRIZES_ANOTACAO_26A_v2.md> --saida-dir <pasta nova> [--write]
  python scripts/gerar_html_cd06_v2.py --self-test

Sem --write: so previa (todas as conferencias, nada gravado). Com --write: publica numa pasta nova (sem
sobrescrita) a pagina rotulagem_<kit>_v2.html e o manifesto cd06_pagina_manifesto.json. So o kit e lido: a chave
das amostras (cd06_chave.csv) nunca e lida. A pagina leva so item, codigo de verificacao, frase e frases vizinhas.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import os
import platform
import re
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

VERSAO = "1.1.0"
VERSAO_DIRETRIZES = 2
CAMPOS_KIT = ["item", "verificacao", "texto", "contexto_antes", "contexto_depois",
              "q1", "q2", "q3", "q4", "q5", "observacao"]
CAMPOS_PAGINA = ["item", "verificacao", "texto", "contexto_antes", "contexto_depois"]
NOMES_KIT = {"calibracao_A": "calibração · anotador A", "calibracao_B": "calibração · anotador B",
             "padrao_A": "padrão-ouro · anotador A", "concordancia_B": "concordância · anotador B",
             "noticias_A": "frases de notícia · anotador A"}        # 1.1.0: kit das 250 noticias de A (cd06_v2_noticias)
CITACOES = {"wiebe2005annotating": "Wiebe et al., 2005", "malo2014": "Malo et al., 2014",
            "takala2014goldstandard": "Takala et al., 2014", "li2010fls": "Li, 2010",
            "sinha2022sentfin": "Sinha et al., 2022"}
MARCAS = ("__TITULO_HTML__", "__KIT_JS__", "__ARQUIVO_JS__", "__DIRETRIZES_ID_JS__", "__DIRETRIZES_HTML__",
          "__DADOS__")
ROTULOS_V2 = {
    "q1": ["OK", "CORTADA", "GRUDADAS", "ILEGIVEL", "INCERTO"],
    "q2": ["CORPO", "NOTA_FONTE", "ITEM_LISTA", "DEFINICAO", "AVISO_LEGAL", "OUTRO", "FORA_DO_TEMA", "INCERTO"],
    "q3": ["AVALIATIVA", "FACTUAL", "INCERTO"],
    "q4": ["POSITIVA", "NEGATIVA", "NEUTRA", "MISTA", "INCERTO"],
    "q5": ["PROSPECTIVA", "NAO_PROSPECTIVA", "INCERTO"],
}
MANIFESTO_PAGINA = "cd06_pagina_manifesto.json"
RE_ITEM = re.compile(r"^(\s*)([-*]|\d+\.)\s+(.*)$")
RE_CITACAO = re.compile(r"\[([a-z][a-z0-9_]*(?:;\s*[a-z][a-z0-9_]*)*)\]")


class Parada(Exception):
    pass


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha_arquivo(p: Path) -> str:
    return sha_bytes(Path(p).read_bytes())


# ----------------------------------------------------------------- markdown simples -> HTML

def _inline(s: str) -> str:
    s = html.escape(s, quote=False).replace("\\*", "\x00").replace("\\|", "\x01")
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
    s = RE_CITACAO.sub(lambda m: "(" + "; ".join(CITACOES.get(k.strip(), k.strip())
                                                 for k in m.group(1).split(";")) + ")", s)
    return s.replace("\x00", "*").replace("\x01", "|")


def _celulas(linha: str) -> list[str]:
    s = linha.strip().replace("\\|", "\x02")
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip().replace("\x02", "\\|") for c in s.split("|")]


def _lista(itens: list[tuple[int, str, str]]) -> str:
    def montar(k: int, nivel: int) -> tuple[str, int]:
        tipo = itens[k][1]
        partes = [f"<{tipo}>"]
        while k < len(itens) and itens[k][0] >= nivel:
            if itens[k][0] > nivel and len(partes) > 1:
                sub, k = montar(k, itens[k][0])
                partes[-1] = partes[-1][:-5] + sub + "</li>"
                continue
            partes.append(f"<li>{_inline(itens[k][2])}</li>")
            k += 1
        partes.append(f"</{tipo}>")
        return "".join(partes), k

    saida, k = [], 0
    while k < len(itens):
        bloco, k = montar(k, itens[k][0])
        saida.append(bloco)
    return "".join(saida)


def md_para_html(md: str) -> str:
    linhas = md.splitlines()
    out: list[str] = []
    i, n = 0, len(linhas)
    while i < n:
        l = linhas[i]
        if not l.strip():
            i += 1
            continue
        if l.startswith("#"):
            nivel = min(len(l) - len(l.lstrip("#")), 6)
            out.append(f"<h{nivel}>{_inline(l[nivel:].strip())}</h{nivel}>")
            i += 1
        elif l.strip() == "---":
            out.append("<hr>")
            i += 1
        elif l.startswith(">"):
            bloco = []
            while i < n and linhas[i].startswith(">"):
                bloco.append(linhas[i][1:].strip())
                i += 1
            out.append(f"<blockquote><p>{_inline(' '.join(bloco))}</p></blockquote>")
        elif l.lstrip().startswith("|"):
            bloco = []
            while i < n and linhas[i].lstrip().startswith("|"):
                bloco.append(linhas[i])
                i += 1
            cab = _celulas(bloco[0])
            corpo = [_celulas(b) for b in bloco[1:] if not re.fullmatch(r"[\s|:\-]+", b)]
            t = ["<table><thead><tr>"] + [f"<th>{_inline(c)}</th>" for c in cab] + ["</tr></thead><tbody>"]
            for r in corpo:
                t.append("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>")
            t.append("</tbody></table>")
            out.append("".join(t))
        elif RE_ITEM.match(l):
            itens: list[tuple[int, str, str]] = []
            while i < n and RE_ITEM.match(linhas[i]):
                m = RE_ITEM.match(linhas[i])
                itens.append((len(m.group(1)), "ol" if m.group(2)[0].isdigit() else "ul", m.group(3)))
                i += 1
                while (i < n and linhas[i].strip() and not RE_ITEM.match(linhas[i])
                       and linhas[i].startswith("  ")):
                    itens[-1] = (itens[-1][0], itens[-1][1], itens[-1][2] + " " + linhas[i].strip())
                    i += 1
            out.append(_lista(itens))
        else:
            bloco = []
            while (i < n and linhas[i].strip() and not linhas[i].startswith(("#", ">"))
                   and not linhas[i].lstrip().startswith("|") and not RE_ITEM.match(linhas[i])
                   and linhas[i].strip() != "---"):
                bloco.append(linhas[i].strip())
                i += 1
            out.append(f"<p>{_inline(' '.join(bloco))}</p>")
    return "\n".join(out)



# ----------------------------------------------------------------- pagina

def rotulos_do_modelo(tpl: str) -> dict[str, list[str]]:
    m = re.search(r"const PERGUNTAS = (\[.*?\n\]);", tpl, flags=re.S)
    if not m:
        raise Parada("modelo sem o bloco PERGUNTAS")
    saida: dict[str, list[str]] = {}
    for bloco in re.finditer(r'id:\s*"(q\d)".*?rotulos:\s*\[(.*?)\n\s*\],', m.group(1), flags=re.S):
        saida[bloco.group(1)] = re.findall(r'\[\s*"([A-Z_]+)"\s*,', bloco.group(2))
    return saida


def extrair_dados(pagina: str) -> list[dict]:
    m = re.search(r"const DADOS = (\[.*?\]);\n", pagina, flags=re.S)
    if not m:
        raise Parada("pagina sem DADOS")
    return json.loads(m.group(1).replace("<\\/", "</"))


def ler_kit(kit_csv: Path, manifesto: Path | None) -> tuple[str, list[dict], str]:
    nome = kit_csv.stem
    if not nome.startswith("kit_") or nome[4:] not in NOMES_KIT:
        raise Parada(f"nome de kit invalido: {kit_csv.name} (esperado kit_<{'|'.join(NOMES_KIT)}>.csv)")
    if not kit_csv.exists():
        raise Parada(f"kit nao encontrado: {kit_csv}")
    sha_kit = sha_arquivo(kit_csv)
    if manifesto is not None:
        if not manifesto.exists():
            raise Parada(f"manifesto das amostras nao encontrado: {manifesto}")
        man = json.loads(manifesto.read_text(encoding="utf-8"))
        esperado = (man.get("outputs_sha256") or {}).get(kit_csv.name)
        if esperado != sha_kit:
            raise Parada(f"o sha256 de {kit_csv.name} nao confere com o manifesto das amostras")
    with kit_csv.open(encoding="utf-8-sig", newline="") as f:
        leitor = csv.DictReader(f)
        cab = list(leitor.fieldnames or [])
        linhas = list(leitor)
    if cab != CAMPOS_KIT:
        raise Parada(f"colunas do kit diferentes do esperado: {cab}")
    if not linhas:
        raise Parada("kit vazio")
    dados = [{k: r[k] for k in CAMPOS_PAGINA} for r in linhas]
    if [d["item"] for d in dados] != [str(k) for k in range(1, len(dados) + 1)]:
        raise Parada("itens do kit fora da sequencia 1..n")
    if len({d["verificacao"] for d in dados}) != len(dados):
        raise Parada("codigo de verificacao repetido no kit")
    if any(r[q].strip() for r in linhas for q in ("q1", "q2", "q3", "q4", "q5", "observacao")):
        raise Parada("o kit ja tem rotulos preenchidos")
    if any(not d["texto"].strip() for d in dados):
        raise Parada("ha item sem texto no kit")
    return nome[4:], dados, sha_kit


def id_diretrizes(md_bytes: bytes) -> str:
    md = md_bytes.decode("utf-8")
    primeira = next((l for l in md.splitlines() if l.strip()), "")
    mv = re.search(r"vers[aã]o\s+(\d+)", primeira, flags=re.I)
    if not mv:
        raise Parada("nao achei a versao das diretrizes na primeira linha")
    if int(mv.group(1)) != VERSAO_DIRETRIZES:
        raise Parada(f"as diretrizes sao da versao {mv.group(1)}; esta pagina exige a versao {VERSAO_DIRETRIZES}")
    return f"v{VERSAO_DIRETRIZES}:{sha_bytes(md_bytes)[:8]}"


def montar(kit_csv: Path, manifesto: Path | None, modelo: Path, diretrizes: Path) -> tuple[str, dict]:
    kit, dados, sha_kit = ler_kit(kit_csv, manifesto)
    md_bytes = diretrizes.read_bytes()
    id_dir = id_diretrizes(md_bytes)
    tpl = modelo.read_text(encoding="utf-8")
    for marca in MARCAS:
        if tpl.count(marca) < 1:
            raise Parada(f"modelo sem {marca}")
    if rotulos_do_modelo(tpl) != ROTULOS_V2:
        raise Parada("os rotulos do modelo nao sao os da versao 2")
    arquivo = f"cd06_{kit}_v{VERSAO_DIRETRIZES}_rotulado.csv"
    titulo = f"Rotulagem de frases — {NOMES_KIT[kit]} — diretrizes v{VERSAO_DIRETRIZES}"
    js = json.dumps(dados, ensure_ascii=False).replace("</", "<\\/")
    pagina = (tpl.replace("__TITULO_HTML__", html.escape(titulo))
              .replace("__KIT_JS__", json.dumps(kit))
              .replace("__ARQUIVO_JS__", json.dumps(arquivo))
              .replace("__DIRETRIZES_ID_JS__", json.dumps(id_dir))
              .replace("__DIRETRIZES_HTML__", md_para_html(md_bytes.decode("utf-8")))
              .replace("__DADOS__", js))
    if any(m in pagina for m in MARCAS):
        raise Parada("sobrou marca do modelo na pagina")
    if extrair_dados(pagina) != dados:
        raise Parada("os dados da pagina nao conferem com o kit")
    info = {"kit": kit, "kit_arquivo": kit_csv.name, "kit_sha256": sha_kit, "itens": len(dados),
            "diretrizes_arquivo": diretrizes.name, "diretrizes_sha256": sha_bytes(md_bytes), "diretrizes_id": id_dir,
            "modelo_sha256": sha_bytes(tpl.encode("utf-8")), "csv_baixado": arquivo,
            "pagina": f"rotulagem_{kit}_v{VERSAO_DIRETRIZES}.html"}
    return pagina, info


def publicar(saida_dir: Path, pagina: str, info: dict) -> Path:
    destino = saida_dir.resolve()
    if destino.exists():
        raise Parada(f"pasta de saida ja existe, sem sobrescrita: {destino}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=".cd06pg_tmp_", dir=destino.parent))
    try:
        (tmp / info["pagina"]).write_text(pagina, encoding="utf-8")
        man = dict(info)
        man.update({"script": "gerar_html_cd06_v2.py", "versao_script": VERSAO,
                    "script_sha256": sha_arquivo(Path(__file__)), "criado_em": datetime.now(timezone.utc).isoformat(),
                    "python": platform.python_version(),
                    "outputs_sha256": {info["pagina"]: sha_arquivo(tmp / info["pagina"])}})
        (tmp / MANIFESTO_PAGINA).write_text(json.dumps(man, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                                            encoding="utf-8")
        os.rename(tmp, destino)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    return destino


# ----------------------------------------------------------------- self-test

def self_test() -> int:
    falhas, n = [], 0

    def checa(cond, nome):
        nonlocal n
        n += 1
        if not cond:
            falhas.append(nome)
            print("  FALHOU:", nome)

    aqui = Path(__file__).resolve().parent
    modelo = aqui / "modelo_cd06_v2.html"
    checa(modelo.exists(), "modelo_cd06_v2.html ao lado do script")
    if not modelo.exists():
        print(f"CD06-PAGINA-V2-TESTE: REPROVADO ({len(falhas)} de {n})")
        return 1
    tpl = modelo.read_text(encoding="utf-8")
    checa(rotulos_do_modelo(tpl) == ROTULOS_V2, "rotulos v2 no modelo, com FORA_DO_TEMA na Q2")
    checa(all("INCERTO" in r for r in ROTULOS_V2.values()), "INCERTO em todas as perguntas")
    checa(max(len(r) for r in ROTULOS_V2.values()) <= 9, "atalhos de 1 digito")
    checa('return qid === "q2" || s.q2 !== "FORA_DO_TEMA";' in tpl, "regra FORA_DO_TEMA no aplicavel")
    checa('"cd06_" + KIT + "_" + DIRETRIZES' in tpl, "chave do navegador com a versao das diretrizes")
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        kit = td / "kit_padrao_A.csv"
        linhas = [
            {"item": "1", "verificacao": "aaaa000001", "texto": "A vacância caiu para 3%.", "contexto_antes": "",
             "contexto_depois": "Fim </script><b>x</b>"},
            {"item": "2", "verificacao": "aaaa000002", "texto": 'Ele disse "ok" & <saiu>.', "contexto_antes": "Antes",
             "contexto_depois": ""},
            {"item": "3", "verificacao": "aaaa000003", "texto": "• Item de lista;", "contexto_antes": "x",
             "contexto_depois": "y"},
        ]

        def grava_kit(p, rows, cab=CAMPOS_KIT):
            with p.open("w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=cab, extrasaction="ignore")
                w.writeheader()
                for r in rows:
                    w.writerow({**{c: "" for c in cab}, **r})

        grava_kit(kit, linhas)
        man = td / "cd06_amostras_manifesto.json"
        man.write_text(json.dumps({"outputs_sha256": {"kit_padrao_A.csv": sha_arquivo(kit)}}), encoding="utf-8")
        dire = td / "DIRETRIZES_ANOTACAO_26A_v2.md"
        dire.write_text("# Diretrizes de anotação — versão 2 (teste)\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n"
                        "- item [malo2014; sinha2022sentfin]\n   - sub\n", encoding="utf-8")
        pagina, info = montar(kit, man, modelo, dire)
        checa(info["itens"] == 3 and info["kit"] == "padrao_A", "kit lido")
        checa(info["csv_baixado"] == "cd06_padrao_A_v2_rotulado.csv", "nome do CSV baixado com v2")
        checa(info["diretrizes_id"] == "v2:" + sha_arquivo(dire)[:8], "id das diretrizes")
        checa(extrair_dados(pagina) == [{k: r[k] for k in CAMPOS_PAGINA} for r in linhas], "dados iguais ao kit")
        checa("</script><b>" not in pagina and "<\\/script>" in pagina, "fim de script escapado")
        checa("(Malo et al., 2014; Sinha et al., 2022)" in pagina, "citacoes convertidas")
        checa("<table>" in pagina and "<ul>" in pagina, "diretrizes em HTML")
        for proibido in ("cd06_chave", "estrato", "ticker", "peso"):
            checa(proibido not in pagina.split("const DADOS =")[1].split("];")[0], f"sem {proibido} nos dados")
        dest = publicar(td / "saida", pagina, info)
        m = json.loads((dest / MANIFESTO_PAGINA).read_text(encoding="utf-8"))
        checa(m["outputs_sha256"][info["pagina"]] == sha_arquivo(dest / info["pagina"]), "manifesto confere")
        checa(m["kit_sha256"] == sha_arquivo(kit) and m["versao_script"] == VERSAO, "manifesto com kit e versao")
        try:
            publicar(td / "saida", pagina, info)
            checa(False, "recusa sobrescrita")
        except Parada:
            checa(True, "recusa sobrescrita")

        def recusa(nome, **kw):
            try:
                montar(kw.get("kit", kit), kw.get("man", man), kw.get("modelo", modelo), kw.get("dire", dire))
                checa(False, nome)
            except (Parada, ValueError):
                checa(True, nome)

        man_ruim = td / "man_ruim.json"
        man_ruim.write_text(json.dumps({"outputs_sha256": {"kit_padrao_A.csv": "0" * 64}}), encoding="utf-8")
        recusa("kit diferente do manifesto", man=man_ruim)
        d1 = td / "DIRETRIZES_v1.md"
        d1.write_text("# Diretrizes — versão 1\n", encoding="utf-8")
        recusa("diretrizes v1 recusadas", dire=d1)
        mod_v1 = td / "modelo_v1.html"
        mod_v1.write_text(tpl.replace('      ["FORA_DO_TEMA", ', '      ["XFORA", '), encoding="utf-8")
        recusa("modelo sem os rotulos v2", modelo=mod_v1)
        rot = td / "kit_concordancia_B.csv"
        grava_kit(rot, [dict(linhas[0], q1="OK")] + linhas[1:])
        recusa("kit com rotulos", kit=rot, man=None)
        seq = td / "kit_calibracao_B.csv"
        grava_kit(seq, [dict(linhas[0], item="2"), dict(linhas[1], item="1")])
        recusa("itens fora de ordem", kit=seq, man=None)
        col = td / "kit_calibracao_A.csv"
        grava_kit(col, linhas, cab=CAMPOS_KIT[:-1])
        recusa("colunas erradas", kit=col, man=None)
        nom = td / "kit_outro.csv"
        grava_kit(nom, linhas)
        recusa("nome de kit invalido", kit=nom, man=None)
        sem = td / "x" / "kit_padrao_A.csv"
        recusa("kit inexistente", kit=sem, man=None)
        # 1.1.0: kit das noticias de A (cd06_v2_noticias), com CSV e chave do navegador proprios
        kn = td / "kit_noticias_A.csv"
        grava_kit(kn, linhas)
        mn = td / "cd06_noticias_manifesto.json"
        mn.write_text(json.dumps({"outputs_sha256": {"kit_noticias_A.csv": sha_arquivo(kn)}}), encoding="utf-8")
        pn, inf = montar(kn, mn, modelo, dire)
        checa(inf["kit"] == "noticias_A" and inf["csv_baixado"] == "cd06_noticias_A_v2_rotulado.csv"
              and inf["pagina"] == "rotulagem_noticias_A_v2.html", "kit das noticias de A: CSV e pagina proprios")
        checa('const KIT = "noticias_A";' in pn and "frases de notícia · anotador A" in pn,
              "kit das noticias de A: chave do navegador e titulo proprios")
        checa(pn.replace("noticias_A", "padrao_A").replace("frases de notícia · anotador A", "padrão-ouro · anotador A")
              == pagina, "kit das noticias de A: o resto da pagina igual ao do kit de 500")
        mn.write_text(json.dumps({"outputs_sha256": {"kit_noticias_A.csv": "0" * 64}}), encoding="utf-8")
        recusa("kit das noticias de A diferente do manifesto", kit=kn, man=mn)
    ok = not falhas
    print(f"CD06-PAGINA-V2-TESTE: {'APROVADO' if ok else 'REPROVADO'} ({n - len(falhas)} de {n} verificacoes)")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kit", type=Path, nargs="?")
    ap.add_argument("--manifesto", type=Path)
    ap.add_argument("--modelo", type=Path)
    ap.add_argument("--diretrizes", type=Path)
    ap.add_argument("--saida-dir", type=Path)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not (a.kit and a.manifesto and a.modelo and a.diretrizes and a.saida_dir):
        ap.error("informe kit, --manifesto, --modelo, --diretrizes e --saida-dir")
    try:
        pagina, info = montar(a.kit, a.manifesto, a.modelo, a.diretrizes)
        print(f"Pagina v2 do CD06 ({VERSAO}) - {'GRAVANDO' if a.write else 'previa (nada e gravado)'}")
        print(f"kit: {info['kit_arquivo']} ({info['itens']} itens; sha256 {info['kit_sha256'][:12]}, confere com o manifesto)")
        print(f"diretrizes: {info['diretrizes_arquivo']} ({info['diretrizes_id']})")
        print(f"CSV que a pagina vai baixar: {info['csv_baixado']}")
        if a.saida_dir.exists():
            raise Parada(f"pasta de saida ja existe, sem sobrescrita: {a.saida_dir}")
        if not a.write:
            print("PREVIA OK")
            return 0
        dest = publicar(a.saida_dir, pagina, info)
        print(f"PAGINA_GRAVADA: {dest / info['pagina']}")
        return 0
    except (Parada, OSError, ValueError, UnicodeDecodeError) as e:
        print("PARE:", e)
        return 2


if __name__ == "__main__":
    sys.exit(main())
