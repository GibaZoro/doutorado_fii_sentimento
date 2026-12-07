#!/usr/bin/env python3
"""Gera a pagina de rotulagem cega de um kit do CD06 (protocolo 26-A).

Uso (raiz do projeto):
  python scripts/gerar_html_cd06.py <pasta>/kit_calibracao_B.csv --modelo scripts/modelo_cd06.html \\
      --diretrizes documentacao/DIRETRIZES_ANOTACAO_26A_v1.md --saida <pagina.html>

O kit vem do nome do arquivo (kit_calibracao_A, kit_calibracao_B, kit_padrao_A, kit_concordancia_B). So o kit e
lido: a chave das amostras (cd06_chave.csv) nunca e lida. A pagina leva so item, codigo de verificacao, frase e
frases vizinhas (sem id, fundo, data, categoria, tipo ou estrato), embute as diretrizes e nao envia nada pela
rede. O CSV baixado pela pagina se chama cd06_<kit>_rotulado.csv. Nao sobrescreve uma pagina existente.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import re
import sys
from pathlib import Path

CAMPOS_KIT = ["item", "verificacao", "texto", "contexto_antes", "contexto_depois",
              "q1", "q2", "q3", "q4", "q5", "observacao"]
CAMPOS_PAGINA = ["item", "verificacao", "texto", "contexto_antes", "contexto_depois"]
NOMES_KIT = {"calibracao_A": "calibração · anotador A", "calibracao_B": "calibração · anotador B",
             "padrao_A": "padrão-ouro · anotador A", "concordancia_B": "concordância · anotador B"}
CITACOES = {"wiebe2005annotating": "Wiebe et al., 2005", "malo2014": "Malo et al., 2014",
            "takala2014goldstandard": "Takala et al., 2014", "li2010fls": "Li, 2010"}
MARCAS = ("__TITULO_HTML__", "__KIT_JS__", "__ARQUIVO_JS__", "__DIRETRIZES_ID_JS__", "__DIRETRIZES_HTML__",
          "__DADOS__")
RE_ITEM = re.compile(r"^(\s*)([-*]|\d+\.)\s+(.*)$")
RE_CITACAO = re.compile(r"\[([a-z][a-z0-9_]*(?:;\s*[a-z][a-z0-9_]*)*)\]")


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

def rotulos_do_modelo(modelo: Path) -> dict[str, list[str]]:
    """Codigos dos rotulos por pergunta, lidos do bloco PERGUNTAS do modelo (para conferir com o CD06)."""
    t = modelo.read_text(encoding="utf-8")
    m = re.search(r"const PERGUNTAS = (\[.*?\n\]);", t, flags=re.S)
    if not m:
        raise ValueError("modelo sem o bloco PERGUNTAS")
    saida: dict[str, list[str]] = {}
    for bloco in re.finditer(r'id:\s*"(q\d)".*?rotulos:\s*\[(.*?)\n\s*\],', m.group(1), flags=re.S):
        saida[bloco.group(1)] = re.findall(r'\[\s*"([A-Z_]+)"\s*,', bloco.group(2))
    return saida


def extrair_dados(pagina: str) -> list[dict]:
    m = re.search(r"const DADOS = (\[.*?\]);\n", pagina, flags=re.S)
    if not m:
        raise ValueError("pagina sem DADOS")
    return json.loads(m.group(1).replace("<\\/", "</"))


def gerar(kit_csv: Path, modelo: Path, diretrizes: Path, saida: Path) -> dict:
    nome = kit_csv.stem
    if not nome.startswith("kit_") or nome[4:] not in NOMES_KIT:
        raise ValueError(f"nome de kit invalido: {kit_csv.name} (esperado kit_<{'|'.join(NOMES_KIT)}>.csv)")
    kit = nome[4:]
    if saida.exists():
        raise FileExistsError(f"pagina existente, sem sobrescrita: {saida}")
    with kit_csv.open(encoding="utf-8-sig", newline="") as f:
        leitor = csv.DictReader(f)
        cab = list(leitor.fieldnames or [])
        linhas = list(leitor)
    if cab != CAMPOS_KIT:
        raise ValueError(f"colunas do kit diferentes do esperado: {cab}")
    if not linhas:
        raise ValueError("kit vazio")
    dados = [{k: r[k] for k in CAMPOS_PAGINA} for r in linhas]
    if [d["item"] for d in dados] != [str(k) for k in range(1, len(dados) + 1)]:
        raise ValueError("itens do kit fora da sequencia 1..n")
    if len({d["verificacao"] for d in dados}) != len(dados):
        raise ValueError("codigo de verificacao repetido no kit")
    if any(r[q].strip() for r in linhas for q in ("q1", "q2", "q3", "q4", "q5", "observacao")):
        raise ValueError("o kit ja tem rotulos preenchidos")
    md_bytes = diretrizes.read_bytes()
    md = md_bytes.decode("utf-8")
    primeira = next((l for l in md.splitlines() if l.strip()), "")
    mv = re.search(r"vers[aã]o\s+(\d+)", primeira, flags=re.I)
    if not mv:
        raise ValueError("nao achei a versao das diretrizes na primeira linha")
    id_dir = f"v{mv.group(1)}:{hashlib.sha256(md_bytes).hexdigest()[:8]}"
    tpl = modelo.read_text(encoding="utf-8")
    for marca in MARCAS:
        if marca not in tpl:
            raise ValueError(f"modelo sem {marca}")
    arquivo = f"cd06_{kit}_rotulado.csv"
    titulo = f"Rotulagem de frases — {NOMES_KIT[kit]}"
    js = json.dumps(dados, ensure_ascii=False).replace("</", "<\\/")
    pagina = (tpl.replace("__TITULO_HTML__", html.escape(titulo))
              .replace("__KIT_JS__", json.dumps(kit))
              .replace("__ARQUIVO_JS__", json.dumps(arquivo))
              .replace("__DIRETRIZES_ID_JS__", json.dumps(id_dir))
              .replace("__DIRETRIZES_HTML__", md_para_html(md))
              .replace("__DADOS__", js))
    saida.parent.mkdir(parents=True, exist_ok=True)
    with open(saida, "x", encoding="utf-8") as f:
        f.write(pagina)
    return {"kit": kit, "itens": len(dados), "arquivo": arquivo, "diretrizes": id_dir, "pagina": str(saida)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kit", type=Path)
    ap.add_argument("--modelo", type=Path, required=True)
    ap.add_argument("--diretrizes", type=Path, required=True)
    ap.add_argument("--saida", type=Path, required=True)
    a = ap.parse_args()
    try:
        info = gerar(a.kit, a.modelo, a.diretrizes, a.saida)
    except (FileNotFoundError, FileExistsError, ValueError) as e:
        print("ERRO:", e)
        return 2
    print(f"PAGINA_OK kit={info['kit']} itens={info['itens']} diretrizes={info['diretrizes']} "
          f"csv_baixado={info['arquivo']}")
    print("   ", info["pagina"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
