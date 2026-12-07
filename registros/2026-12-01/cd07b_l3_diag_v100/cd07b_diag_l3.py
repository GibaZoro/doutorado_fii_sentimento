#!/usr/bin/env python3
"""CD07b, limpeza 1.0.3 (L-A), etapa 1: diagnostico das ancoras, so leitura e so contagens.

Proposta: claude/proposta_cd07b_limpeza_103_v1.md, aprovada com "ok P1a, P2a e P3a" em 01/12/2026, 18h42.

Le a cd07b_textos_v4 e mede, para cada ancora fixada antes na proposta (P2), nas paginas do escopo principal depois
da P1a (capitalizo e daytradebrasil saem do principal):
  - paginas com acerto, por fonte;
  - posicao do primeiro acerto (fracao do texto antes da linha);
  - caracteres que sairiam se so essa ancora fosse aplicada (mediana e p90, em % da pagina);
  - paginas que cairiam na trava (corte acima de 35% ou sobra abaixo de 200 caracteres).
Criterios de aceitacao fixados na proposta: (i) pelo menos 90% dos acertos nos ultimos 40% do texto; (ii) mediana do
que sairia de no maximo 20% da pagina. Ancora sem acerto nao entra. O diagnostico so aplica os criterios.

Nada de texto nas saidas (D2): so contagens, fracoes e o identificador de cada ancora.
Uso: python scripts/cd07b_diag_l3.py [--root .] [--write] | --self-test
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
import sys
import tempfile
import time
import unicodedata
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

VERSAO = "CD07b_diag_l3"
REVISAO = "1.0.0"
TEXTOS_V4 = "data/text_corpus/staging/cd07b_textos_v4"
SAIDA = "data/text_corpus/staging/cd07b_l3_diagnostico"
MAN_V4 = "cd07b_textos_manifesto.json"
MAN = "cd07b_l3_diagnostico_manifesto.json"
FONTES_SECUNDARIO = ("capitalizo", "daytradebrasil")          # P1a
JANELAS_NO_CORPUS = ("dentro", "sem_data")
LIMITE_CORTE = 0.35                                           # trava por pagina
MIN_CHARS_RESTO = 200
CAUDA = 0.60                                                  # "ultimos 40% do texto": primeiro acerto em >= 60%
MIN_FRAC_CAUDA = 0.90                                         # criterio (i)
MAX_MEDIANA = 0.20                                            # criterio (ii)
TITULO_MAX = 80                                               # linha curta sem ponto final antes da ancora

# Protecoes da L1a (copia literal dos padroes AVISO_LEGAL e COTACOES do diagnostico da V-N6b, usados na limpeza 1.0.2)
PROTEGIDOS = {
    "AVISO_LEGAL": r"\bnao (constitui|e|representa|configura) (uma )?(recomendacao|oferta|sugestao|indicacao) de"
                   r" (compra|investimento|venda)\b|\bcarater (meramente )?(informativo|educativo|educacional)\b"
                   r"|\brentabilidade passada nao\b|\bdisclaimer\b|\btodos os direitos reservados\b",
    "COTACOES": r"^(ifix|ibovespa|ibov|dolar|euro|bitcoin)( [a-z]+){0,2}( \d+)+$",
}
RX_PROT = {k: re.compile(v) for k, v in PROTEGIDOS.items()}

# Ancoras fixadas na proposta (P2). tipo "cauda": corta do paragrafo da ancora ate o fim (com o titulo curto antes);
# tipo "linha": tira so a linha. "fontes": vazio = todas as fontes do principal. "max_chars": so linhas curtas.
# "fim_interrogacao": a linha original termina em "?".
ANCORAS = [
    {"id": "acionista_mais_materias", "fontes": ["acionista"], "tipo": "cauda", "rx": r"^mais materias$"},
    {"id": "acionista_clube", "fontes": ["acionista"], "tipo": "cauda", "rx": r"\bclube acionista\b"},
    {"id": "acionista_filtro", "fontes": ["acionista"], "tipo": "cauda", "rx": r"\bfiltro avancado dos fiis\b"},
    {"id": "acionista_estrategia", "fontes": ["acionista"], "tipo": "cauda",
     "rx": r"\bquer saber se ele entra na sua estrategia\b"},
    {"id": "orion_carteira", "fontes": ["orionresearch"], "tipo": "cauda",
     "rx": r"^(?=.*\borion research\b)(?=.*\b(carteira recomendada|portfolios|confira aqui|clique aqui)\b)"},
    {"id": "clubefii_ferramenta", "fontes": ["clubefiinews"], "tipo": "cauda",
     "rx": r"\bo clube fii oferece\b|\bbasta acessar o menu\b"},
    {"id": "infomoney_mba", "fontes": ["infomoney"], "tipo": "cauda", "rx": r"\bmba em acoes\b|\bdo infomoney em parceria\b"},
    {"id": "infomoney_programa", "fontes": ["infomoney"], "tipo": "cauda",
     "rx": r"\b(confere|confira|assista)\b.{0,120}\b(liga de fiis|canal do infomoney)\b"},
    {"id": "nord_clique", "fontes": ["nordinvestimentos"], "tipo": "cauda", "rx": r"\bclique (aqui|abaixo) para (acessar|ler)\b"},
    {"id": "chamada_mais_materias", "fontes": [], "tipo": "linha", "rx": r"^mais materias$", "max_chars": 80},
    {"id": "chamada_mais_sobre", "fontes": [], "tipo": "linha", "rx": r"^mais sobre \w", "max_chars": 80,
     "fim_interrogacao": True},
    {"id": "chamada_confira_aqui", "fontes": [], "tipo": "linha", "rx": r"^confira aqui$", "max_chars": 80},
    {"id": "chamada_confira_link", "fontes": [], "tipo": "linha", "rx": r"^confira acessando o link abaixo$", "max_chars": 80},
    {"id": "chamada_clique_acesse", "fontes": [], "tipo": "linha", "rx": r"\bclique aqui e acesse\b", "max_chars": 80},
]
RX_ANC = {a["id"]: re.compile(a["rx"]) for a in ANCORAS}
CAMPOS_ANC = ["ancora", "tipo", "fontes", "paginas", "frac_cauda", "mediana_pct", "p90_pct", "paginas_trava",
              "criterio_i", "criterio_ii", "aceita", "motivo"]
CAMPOS_FONTE = ["ancora", "fonte", "paginas"]


def sha_ancoras() -> str:
    """sha256 da definicao das ancoras, das protecoes e dos limites: a limpeza 1.0.3 confere este valor."""
    d = {"ancoras": ANCORAS, "protegidos": PROTEGIDOS, "limite_corte": LIMITE_CORTE, "min_chars_resto": MIN_CHARS_RESTO,
         "cauda": CAUDA, "titulo_max": TITULO_MAX, "fontes_secundario": list(FONTES_SECUNDARIO)}
    return hashlib.sha256(json.dumps(d, sort_keys=True, ensure_ascii=True).encode("utf-8")).hexdigest()


# ----------------------------------------------------------------- utilitarios

def agora_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def csv_bytes(linhas: list[dict], campos: list[str]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=campos, quoting=csv.QUOTE_ALL, lineterminator="\r\n", extrasaction="ignore")
    w.writeheader()
    w.writerows(linhas)
    return ("﻿" + buf.getvalue()).encode("utf-8")


def flag(v) -> bool:
    return str(v).strip() not in ("", "0", "0.0", "False", "false", "nan", "None")


def norm_pad(s: str) -> str:
    """Normalizacao dos padroes (a do diagnostico da V-N6b e da limpeza 1.0.2)."""
    s = unicodedata.normalize("NFKD", (s or "").lower()).encode("ascii", "ignore").decode("ascii")
    return " ".join(re.sub(r"[\W_]+", " ", s).split())


def protegida(linha: str) -> bool:
    n = norm_pad(linha)
    return bool(n) and any(r.search(n) for r in RX_PROT.values())


def casa(anc: dict, linha: str) -> bool:
    bruta = linha.strip()
    if not bruta or protegida(linha):
        return False
    if anc.get("max_chars") and len(bruta) > anc["max_chars"]:
        return False
    if anc.get("fim_interrogacao") and not bruta.endswith("?"):
        return False
    return bool(RX_ANC[anc["id"]].search(norm_pad(bruta)))


def vale_para(anc: dict, fonte: str) -> bool:
    return not anc["fontes"] or fonte in anc["fontes"]


def no_principal_p1a(x: dict) -> bool:
    return (x["janela"] in JANELAS_NO_CORPUS and not flag(x["nao_html"]) and not str(x["erro_extracao"]).strip()
            and str(x.get("escopo") or "principal") == "principal" and x["fonte"] not in FONTES_SECUNDARIO)


def titulo_curto(linha: str) -> bool:
    b = linha.strip()
    return bool(b) and len(b) <= TITULO_MAX and not b.endswith(".") and not protegida(linha)


def efeito(linhas: list[str], i: int, tipo: str) -> tuple[set[int], float, int]:
    """Indices que sairiam, fracao da pagina e caracteres que sobrariam, para um acerto na linha i."""
    total = sum(len(l.strip()) for l in linhas)
    if tipo == "linha":
        sai = {i}
    else:
        ini = i
        j = i - 1
        while j >= 0 and not linhas[j].strip():
            j -= 1
        if j >= 0 and titulo_curto(linhas[j]):
            ini = j
        sai = {k for k in range(ini, len(linhas)) if linhas[k].strip() and not protegida(linhas[k])}
    rem = sum(len(linhas[k].strip()) for k in sai)
    return sai, (rem / total if total else 0.0), total - rem


def posicao(texto: str, linhas: list[str], i: int) -> float:
    antes = sum(len(l) + 1 for l in linhas[:i])
    return antes / max(len(texto), 1)


def diagnosticar(registros: list[dict], prog=None) -> tuple[list[dict], list[dict], dict]:
    acertos: dict[str, list[dict]] = defaultdict(list)
    por_fonte: dict[tuple[str, str], int] = defaultdict(int)
    paginas = [x for x in registros if no_principal_p1a(x)]
    for k, x in enumerate(paginas, 1):
        t = str(x["texto"] or "")
        ls = t.split("\n")
        for anc in ANCORAS:
            if not vale_para(anc, x["fonte"]):
                continue
            i = next((j for j, l in enumerate(ls) if casa(anc, l)), None)
            if i is None:
                continue
            _, frac, sobra = efeito(ls, i, anc["tipo"])
            acertos[anc["id"]].append({"pos": posicao(t, ls, i), "frac": frac,
                                       "trava": frac > LIMITE_CORTE or sobra < MIN_CHARS_RESTO})
            por_fonte[(anc["id"], x["fonte"])] += 1
        if prog and k % 500 == 0:
            prog(k, len(paginas))
    linhas_anc = []
    for anc in ANCORAS:
        h = acertos.get(anc["id"], [])
        n = len(h)
        if n:
            fc = sum(a["pos"] >= CAUDA for a in h) / n
            fr = sorted(a["frac"] for a in h)
            med = statistics.median(fr)
            p90 = fr[min(n - 1, int(0.9 * n))]
            c1, c2 = fc >= MIN_FRAC_CAUDA, med <= MAX_MEDIANA
            motivo = "" if (c1 and c2) else "; ".join(m for m, ok in
                                                      (("menos de 90% dos acertos nos ultimos 40% do texto", c1),
                                                       ("mediana do corte acima de 20%", c2)) if not ok)
        else:
            fc = med = p90 = 0.0
            c1 = c2 = False
            motivo = "sem acertos"
        linhas_anc.append({"ancora": anc["id"], "tipo": anc["tipo"], "fontes": ";".join(anc["fontes"]) or "todas",
                           "paginas": n, "frac_cauda": round(fc, 4), "mediana_pct": round(100 * med, 2),
                           "p90_pct": round(100 * p90, 2), "paginas_trava": sum(a["trava"] for a in h),
                           "criterio_i": int(c1), "criterio_ii": int(c2), "aceita": int(bool(n) and c1 and c2),
                           "motivo": motivo})
    linhas_fonte = [{"ancora": a, "fonte": f, "paginas": v} for (a, f), v in sorted(por_fonte.items())]
    p1a = defaultdict(int)
    for x in registros:
        if (x["janela"] in JANELAS_NO_CORPUS and not flag(x["nao_html"]) and not str(x["erro_extracao"]).strip()
                and str(x.get("escopo") or "principal") == "principal" and x["fonte"] in FONTES_SECUNDARIO):
            p1a[x["fonte"]] += 1
    info = {"paginas_principal_p1a": len(paginas), "p1a_para_secundario": dict(p1a)}
    return linhas_anc, linhas_fonte, info


def texto_resumo(linhas_anc: list[dict], info: dict, man4_sha: str, segundos: float) -> str:
    out = [f"{VERSAO} {REVISAO} - {agora_utc()} - {segundos:.0f} s",
           f"entrada: {TEXTOS_V4} (manifesto {man4_sha[:12]}); ancoras {sha_ancoras()[:12]}",
           f"P1a: saem do principal para o escopo secundario: " +
           ", ".join(f"{f} {n}" for f, n in sorted(info["p1a_para_secundario"].items())) +
           f" (total {sum(info['p1a_para_secundario'].values())}); paginas do principal depois da P1a: "
           f"{info['paginas_principal_p1a']}",
           f"criterios: (i) >= {MIN_FRAC_CAUDA:.0%} dos acertos com o primeiro acerto em >= {CAUDA:.0%} do texto; "
           f"(ii) mediana do corte <= {MAX_MEDIANA:.0%} da pagina; trava por pagina: corte > {LIMITE_CORTE:.0%} "
           f"ou sobra < {MIN_CHARS_RESTO} caracteres", ""]
    for r in linhas_anc:
        out.append(f"  {r['ancora']} ({r['tipo']}; {r['fontes']}): {r['paginas']} paginas; nos ultimos 40%: "
                   f"{100 * r['frac_cauda']:.1f}%; corte mediana {r['mediana_pct']}% e p90 {r['p90_pct']}%; trava "
                   f"{r['paginas_trava']} -> {'ACEITA' if r['aceita'] else 'FICA DE FORA (' + r['motivo'] + ')'}")
    ac = [r["ancora"] for r in linhas_anc if r["aceita"]]
    out += ["", f"ancoras aceitas: {len(ac)} de {len(linhas_anc)}: {', '.join(ac) or 'nenhuma'}"]
    return "\n".join(out) + "\n"


def ler_v4(pasta: Path):
    import pandas as pd
    man_p = pasta / MAN_V4
    if not man_p.exists():
        raise SystemExit(f"Manifesto ausente: {man_p}. Nada foi gravado.")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    if str(man.get("revisao_script")) != "1.0.2" or str(man.get("ve2d_aprovada")) != "1":
        raise SystemExit("A publicacao lida nao e a limpeza 1.0.2 com a V-E2d aprovada (cd07b_textos_v4). Nada foi gravado.")
    for nome in ("cd07b_textos_meta.csv", "cd07b_textos.parquet"):
        p = pasta / nome
        if not p.exists() or sha256_arquivo(p) != man.get("outputs_sha256", {}).get(nome):
            raise SystemExit(f"{nome} ausente ou diferente do manifesto da v4. Nada foi gravado.")
    df = pd.read_parquet(pasta / "cd07b_textos.parquet",
                         columns=["url", "fonte", "janela", "nao_html", "erro_extracao", "escopo", "texto"])
    return df.to_dict("records"), sha256_arquivo(man_p), sha256_arquivo(pasta / "cd07b_textos.parquet")


def publicar(raiz: Path, rel: str, arquivos: dict[str, bytes], manifesto: dict) -> Path:
    destino = (raiz / rel).resolve()
    if destino.exists():
        raise SystemExit(f"Saida existente, sem sobrescrita: {destino}. Nada foi gravado.")
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=".diag_l3_tmp_", dir=destino.parent))
    try:
        for nome, dados in arquivos.items():
            (tmp / nome).write_bytes(dados)
        manifesto = dict(manifesto)
        manifesto["outputs_sha256"] = {p.name: sha256_arquivo(p) for p in sorted(tmp.iterdir()) if p.is_file()}
        (tmp / MAN).write_text(json.dumps(manifesto, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        os.rename(tmp, destino)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    return destino


class Progresso:
    def __init__(self, caminho):
        self.p = Path(caminho) if caminho else None
        self.t0 = time.time()

    def __call__(self, feitos, total, terminado=False):
        if not self.p:
            return
        dec = time.time() - self.t0
        d = {"feitos": feitos, "total": total, "decorrido_s": round(dec, 1),
             "eta_s": round(dec / feitos * (total - feitos)) if feitos and feitos < total else None, "terminado": terminado}
        tmp = self.p.with_suffix(".tmp")
        tmp.write_text(json.dumps(d), encoding="utf-8")
        os.replace(tmp, self.p)


def executar(a) -> int:
    t0 = time.time()
    raiz = Path(a.root).resolve()
    prog = Progresso(a.progresso)
    registros, man4_sha, parq_sha = ler_v4(raiz / a.textos)
    linhas_anc, linhas_fonte, info = diagnosticar(registros, prog)
    prog(1, 1, terminado=True)
    texto = texto_resumo(linhas_anc, info, man4_sha, time.time() - t0)
    print(("PREVIA (nada foi gravado)\n" if not a.write else "") + texto, flush=True)
    if not a.write:
        print("Para gravar: python scripts/cd07b_diag_l3.py --write")
        return 0
    arquivos = {"cd07b_l3_ancoras.csv": csv_bytes(linhas_anc, CAMPOS_ANC),
                "cd07b_l3_ancoras_por_fonte.csv": csv_bytes(linhas_fonte, CAMPOS_FONTE),
                "cd07b_l3_diagnostico_resumo.txt": texto.encode("utf-8")}
    man = {"versao": VERSAO, "revisao_script": REVISAO, "criado_em_utc": agora_utc(),
           "script_sha256": sha256_arquivo(Path(__file__).resolve()),
           "proposta": "claude/proposta_cd07b_limpeza_103_v1.md; ok em 01/12/2026, 18h42 (P1a, P2a, P3a)",
           "entrada": {"pasta": a.textos, "manifesto_sha256": man4_sha, "parquet_sha256": parq_sha},
           "ancoras_sha256": sha_ancoras(), "ancoras": ANCORAS, "protegidos": PROTEGIDOS,
           "criterios": {"cauda": CAUDA, "min_frac_cauda": MIN_FRAC_CAUDA, "max_mediana": MAX_MEDIANA},
           "trava": {"limite_corte": LIMITE_CORTE, "min_chars_resto": MIN_CHARS_RESTO},
           "fontes_secundario": list(FONTES_SECUNDARIO), "aceitas": [r["ancora"] for r in linhas_anc if r["aceita"]],
           "info": info, "sem_texto": True}
    pub = publicar(raiz, a.saida, arquivos, man)
    print(f"Publicado em {pub.relative_to(raiz)}", flush=True)
    return 0


# ----------------------------------------------------------------- self-test

def self_test() -> int:
    import pandas as pd
    checks = [0]
    falhas = []

    def checa(c, m):
        checks[0] += 1
        if not c:
            falhas.append(m)

    # 1) ancoras e protecoes
    A = {a["id"]: a for a in ANCORAS}
    checa(casa(A["acionista_mais_materias"], "Mais matérias") and not casa(A["acionista_mais_materias"], "Mais matérias sobre o fundo"),
          "mais materias so como linha inteira")
    checa(casa(A["acionista_filtro"], "Use o Filtro Avançado dos FIIs para achar fundos."), "filtro avancado")
    checa(casa(A["orion_carteira"], "conheça os portfólios da Orion Research. Clique aqui e acesse!")
          and not casa(A["orion_carteira"], "Segundo a Orion Research, o fundo deve pagar R$ 1,10."), "orion: precisa dos dois termos")
    checa(casa(A["infomoney_programa"], "A entrevista completa você confere na edição desta terça-feira do Liga de FIIs."),
          "infomoney programa")
    checa(casa(A["chamada_mais_sobre"], "Mais sobre FII?") and not casa(A["chamada_mais_sobre"], "Mais sobre FII"),
          "mais sobre ... ? exige interrogacao")
    checa(not casa(A["chamada_clique_acesse"], "x" * 90 + " clique aqui e acesse"), "chamada so em linha curta")
    checa(not casa(A["nord_clique"], "Este conteúdo não constitui recomendação de investimento; clique aqui para acessar"),
          "linha protegida nao casa")
    checa(protegida("IFIX 3.250,12") and protegida("Disclaimer: o portal não constitui recomendação de investimento")
          and not protegida("O fundo pagou R$ 0,80 por cota"), "protecoes")
    # 2) efeito do corte
    ls = ["Paragrafo um da noticia, com texto longo o bastante para contar." * 3, "", "Avalie Suas Oportunidades",
          "Use o Filtro Avançado dos FIIs.", "Este conteúdo não constitui recomendação de investimento."]
    sai, frac, sobra = efeito(ls, 3, "cauda")
    checa(sai == {2, 3}, f"cauda: titulo curto antes entra e aviso legal fica ({sai})")
    sai, _, _ = efeito(["Texto longo da noticia." * 5, "Mais matérias", "Outro paragrafo."], 1, "linha")
    checa(sai == {1}, "linha: so a linha")
    sai, _, _ = efeito(["Texto da noticia termina aqui.", "Use o Filtro Avançado dos FIIs."], 1, "cauda")
    checa(sai == {1}, "linha com ponto final antes nao e titulo")
    checa(abs(posicao("ab\ncd\nef", ["ab", "cd", "ef"], 2) - 6 / 8) < 1e-9, "posicao")
    # 3) diagnostico em corpus sintetico
    corpo = lambda i: "\n".join(f"Paragrafo {k} da noticia {i}: o fundo informou aos cotistas que a vacancia caiu e que "
                                f"os contratos foram renegociados com prazo maior." for k in range(6))
    regs = []

    def add(url, fonte, texto, janela="dentro", escopo="principal"):
        regs.append({"url": url, "fonte": fonte, "janela": janela, "nao_html": "0", "erro_extracao": "",
                     "escopo": escopo, "texto": texto})
    for i in range(20):                                     # acionista: promo no fim -> aceita
        add(f"a{i}", "acionista", corpo(i) + "\nMais matérias\nQuer saber se ele entra na sua estratégia?\n"
            "Acesse o Clube Acionista, a plataforma com análises.")
    for i in range(10):                                     # orion: ancora no meio -> criterio (i) falha
        add(f"o{i}", "orionresearch", "A carteira recomendada da Orion Research inclui o fundo.\n" + corpo(i))
    for i in range(6):
        add(f"c{i}", "capitalizo", corpo(i) + "\nMais matérias")     # P1a: fora do principal
    add("v1", "acionista", corpo(99) + "\nMais matérias", escopo="video")
    add("f1", "acionista", corpo(98) + "\nMais matérias", janela="depois")
    for i in range(5):                                       # infomoney: corte grande -> criterio (ii) falha e trava
        add(f"i{i}", "infomoney", "Curta.\nConheça o MBA em Ações e Stock Picking do InfoMoney em parceria com o Ibmec\n" + corpo(i))
    for i in range(10):                                     # nord: ancora no meio (~45%) -> criterio (i) falha
        add(f"n{i}", "nordinvestimentos", corpo(i) + "\nClique aqui para acessar o documento.\n" + corpo(i + 50))
    for i in range(10):                                     # clubefii: 7 no fim e 3 no meio -> 70% < 90%
        fim = corpo(i) + "\nO Clube FII oferece uma ferramenta de rendimentos."
        add(f"cf{i}", "clubefiinews", fim if i < 7 else "O Clube FII oferece uma ferramenta.\n" + corpo(i))
    longo = ("A entrevista completa com o especialista voce confere na edicao desta terca-feira do Liga de FIIs, programa "
             "que vai ao ar todas as tercas, as 19h, no canal do InfoMoney no Youtube, com todas as edicoes passadas "
             "disponiveis para rever, alem de convidados e analises sobre fundos imobiliarios e o IFIX da semana.")
    for i in range(5):                                       # infomoney programa: no fim, corte ~30% -> criterio (ii) falha
        add(f"ip{i}", "infomoney", corpo(i) + "\n" + longo)
    add("is", "infomoney", "Texto curto da noticia sobre o fundo, com cento e poucos caracteres para ficar abaixo do "
        "minimo depois do corte final.\nConheça o MBA em Ações do InfoMoney")       # trava pela sobra minima
    add("fx", "fiis", corpo(77) + "\nUse o Filtro Avançado dos FIIs.")           # ancora de outra fonte nao conta
    la, lf, info = diagnosticar(regs)
    r = {x["ancora"]: x for x in la}
    checa(r["acionista_mais_materias"]["paginas"] == 20 and r["acionista_mais_materias"]["aceita"] == 1,
          f"acionista aceita ({r['acionista_mais_materias']})")
    checa(r["acionista_clube"]["aceita"] == 1 and r["acionista_estrategia"]["aceita"] == 1, "acionista: clube e estrategia")
    checa(r["orion_carteira"]["paginas"] == 10 and r["orion_carteira"]["criterio_i"] == 0 and r["orion_carteira"]["aceita"] == 0,
          "orion no comeco do texto fica de fora")
    checa(r["infomoney_mba"]["paginas"] == 6 and r["infomoney_mba"]["paginas_trava"] == 6 and r["infomoney_mba"]["aceita"] == 0,
          f"trava pelo corte grande e pela sobra minima ({r['infomoney_mba']})")
    checa(r["nord_clique"]["paginas"] == 10 and r["nord_clique"]["frac_cauda"] == 0 and r["nord_clique"]["aceita"] == 0,
          f"ancora no meio do texto fica de fora ({r['nord_clique']})")
    checa(r["clubefii_ferramenta"]["frac_cauda"] == 0.7 and r["clubefii_ferramenta"]["criterio_i"] == 0,
          f"70% no fim nao basta ({r['clubefii_ferramenta']})")
    rp = r["infomoney_programa"]
    checa(rp["paginas"] == 5 and rp["criterio_i"] == 1 and 20 < rp["mediana_pct"] < 35 and rp["criterio_ii"] == 0
          and rp["paginas_trava"] == 0 and rp["aceita"] == 0, f"corte de ~30% no fim: criterio (ii) falha ({rp})")
    checa(r["acionista_filtro"]["paginas"] == 0, "ancora de fonte so conta a propria fonte")
    checa(r["chamada_confira_link"]["paginas"] == 0 and r["chamada_confira_link"]["aceita"] == 0
          and r["chamada_confira_link"]["motivo"] == "sem acertos", "sem acertos nao entra")
    checa(r["chamada_mais_materias"]["paginas"] == 20, "chamada geral conta so no principal depois da P1a")
    checa(info["p1a_para_secundario"] == {"capitalizo": 6} and info["paginas_principal_p1a"] == 62, f"P1a ({info})")
    checa(not any(x["fonte"] == "capitalizo" for x in lf), "fonte da P1a fora das contagens")
    checa(len(sha_ancoras()) == 64, "sha das ancoras")
    # 4) ponta a ponta: previa, gravacao, entrada errada, sem sobrescrita, sem texto
    with tempfile.TemporaryDirectory() as td:
        raiz = Path(td)
        p4 = raiz / TEXTOS_V4
        p4.mkdir(parents=True)
        pd.DataFrame(regs).assign(titulo="T").to_parquet(p4 / "cd07b_textos.parquet", index=False)
        (p4 / "cd07b_textos_meta.csv").write_text("url\n", encoding="utf-8")
        man4 = {"revisao_script": "1.0.2", "ve2d_aprovada": 1,
                "outputs_sha256": {"cd07b_textos.parquet": sha256_arquivo(p4 / "cd07b_textos.parquet"),
                                   "cd07b_textos_meta.csv": sha256_arquivo(p4 / "cd07b_textos_meta.csv")}}
        (p4 / MAN_V4).write_text(json.dumps(man4), encoding="utf-8")
        import subprocess
        me = str(Path(__file__).resolve())
        roda = lambda *x: subprocess.run([sys.executable, me, "--root", td, *x], capture_output=True, text=True)
        out = roda()
        checa(out.returncode == 0 and "PREVIA" in out.stdout and not (raiz / SAIDA).exists(), "previa nao grava")
        out = roda("--write")
        checa(out.returncode == 0 and (raiz / SAIDA / MAN).exists(), "grava: " + out.stdout[-200:] + out.stderr[-200:])
        man = json.loads((raiz / SAIDA / MAN).read_text(encoding="utf-8"))
        checa(man["ancoras_sha256"] == sha_ancoras() and "acionista_mais_materias" in man["aceitas"]
              and "orion_carteira" not in man["aceitas"], "manifesto com ancoras e aceitas")
        conteudo = b"".join((raiz / SAIDA / n).read_bytes() for n in os.listdir(raiz / SAIDA))
        checa(b"Paragrafo" not in conteudo and b"Clube Acionista" not in conteudo, "saida sem texto")
        checa(all(sha256_arquivo(raiz / SAIDA / n) == s for n, s in man["outputs_sha256"].items()), "sha256 das saidas")
        out = roda("--write")
        checa(out.returncode != 0 and "sem sobrescrita" in (out.stdout + out.stderr), "nao sobrescreve")
        (p4 / "cd07b_textos_meta.csv").write_text("url\nx\n", encoding="utf-8")
        out = roda()
        checa(out.returncode != 0 and "diferente do manifesto" in (out.stdout + out.stderr), "entrada alterada para")
    if falhas:
        for f in falhas:
            print("FALHOU:", f)
        print(f"CD07b-DIAG-L3-TESTE: REPROVADO ({len(falhas)} de {checks[0]})")
        return 1
    print(f"CD07b-DIAG-L3-TESTE: APROVADO ({checks[0]} verificacoes; ancoras {sha_ancoras()[:12]}; projeto real nao foi tocado)")
    return 0


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--self-test" in argv:
        return self_test()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    ap.add_argument("--textos", default=TEXTOS_V4)
    ap.add_argument("--saida", default=SAIDA)
    ap.add_argument("--progresso")
    ap.add_argument("--write", action="store_true")
    return executar(ap.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
