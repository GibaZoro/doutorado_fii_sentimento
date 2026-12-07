#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
21_gerar_tabelas_tex_mestrado.py — tabelas LaTeX do artigo.

LÊ SOMENTE outputs/tabdata/. Nenhum número novo: se não está no tabdata, não
entra na tabela.

EXIGÊNCIAS DA ESWA APLICADAS (Guide, p. 9-10):

    tabela como TEXTO EDITÁVEL, nunca imagem
    SEM réguas verticais e SEM sombreamento nas células
    caption junto da tabela
    notas ABAIXO do corpo
    usar com parcimônia, sem duplicar resultados já descritos no texto

O booktabs não está no preâmbulo do template, então as réguas horizontais usam
\\hline — que já satisfaz a exigência, porque o que a ESWA proíbe é a régua
VERTICAL.

ARREDONDAMENTO ACONTECE AQUI, e só aqui. A camada RM e o tabdata guardam
precisão integral; a apresentação é o único lugar onde reduzir dígitos não
destrói auditoria.

T2 EM ORDEM CANÔNICA C, P, D, A, I, M — nunca por percentagem. Ela existe para
impedir que percentuais de suportes diferentes virem ranking.

Não gera PDF. Não escreve o manuscrito.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import numpy as np                                          # noqa: E402
import pandas as pd                                         # noqa: E402
import yaml                                                 # noqa: E402

TABDATA = RAIZ / "outputs" / "tabdata"
TABLES = RAIZ / "outputs" / "tables"
IDENT = RAIZ / "config" / "identidade_visual_figuras.yaml"
ORDEM_CANONICA = ["C", "P", "D", "A", "I", "M"]


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def esc(s) -> str:
    s = str(s)
    for a, b in (("\\", r"\textbackslash{}"), ("_", r"\_"), ("%", r"\%"),
                 ("&", r"\&"), ("#", r"\#"), ("$", r"\$")):
        s = s.replace(a, b)
    return s


def tabela_tex(d: pd.DataFrame, colunas, cabecalhos, alinhamento,
               caption: str, rotulo: str, notas: str) -> str:
    """Corpo LaTeX sem régua vertical e sem sombreamento, com notas abaixo."""
    linhas = [r"\begin{table}[!ht]", r"\centering",
              r"\caption{%s}" % caption, r"\label{%s}" % rotulo,
              r"\begin{tabular}{%s}" % alinhamento, r"\hline",
              " & ".join(cabecalhos) + r" \\", r"\hline"]
    for _, r in d.iterrows():
        linhas.append(" & ".join(str(r[c]) for c in colunas) + r" \\")
    linhas += [r"\hline", r"\end{tabular}"]
    if notas:
        linhas += [r"\begin{flushleft}", r"\footnotesize %s" % notas,
                   r"\end{flushleft}"]
    linhas.append(r"\end{table}")
    return "\n".join(linhas) + "\n"


def main() -> int:
    argparse.ArgumentParser(description="21 — tabelas TeX.").parse_args()
    t0 = time.time()
    run = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    iv = yaml.safe_load(open(IDENT, encoding="utf-8"))
    mod = iv["modelos"]
    TABLES.mkdir(parents=True, exist_ok=True)
    print("21 · tabelas TeX | fonte única: outputs/tabdata/")

    entradas, produzidos = {}, {}

    def carregar(nome):
        p = TABDATA / nome
        if not p.exists():
            raise SystemExit("21: tabdata ausente: %s" % nome)
        entradas[nome] = sha256(p)
        return pd.read_csv(p, float_precision="round_trip")

    def salvar(txt, nome, peca, claim, origem):
        p = TABLES / nome
        p.write_text(txt, encoding="utf-8")
        produzidos[nome] = {
            "peca": peca, "claim": claim, "tabdata_origem": origem,
            "sha256_tabdata": entradas[origem], "sha256_tabela": sha256(p),
            "bytes": p.stat().st_size,
            "regua_vertical": False, "sombreamento": False,
            "texto_editavel": True, "imagem": False}
        print("      %-52s %6d bytes  %s" % (nome, p.stat().st_size, peca))

    # ------------------------------------------------- T1 · desenho
    src = "19_tab01_desenho_experimental.csv"
    d = carregar(src)
    fun = d[d.painel == "funil_da_amostra"].sort_values("ordem")
    t = fun.assign(
        Stage=fun.estagio.map(lambda s: esc(s.replace("_", " ").capitalize())),
        Producer=fun.produtor.map(esc),
        Funds=fun.n_fundos.map(lambda v: "--" if pd.isna(v) else "%d" % v),
        Obs=fun.n_observacoes.map(lambda v: "--" if pd.isna(v) else "%,d".replace(",", "") % v))
    txt = tabela_tex(
        t, ["Stage", "Producer", "Funds", "Obs"],
        ["Stage", "Producer", "Funds", "Observations"], "llrr",
        "Sample construction funnel, from raw collection to the sample "
        "effectively used in modeling.",
        "tab:design",
        "Each stage has a single named producer script. "
        "Observation counts are unavailable at the collection stage.")
    salvar(txt, "21_tab01_desenho_experimental.tex", "T1", "-", src)

    # -------------------------- T2 · blocos, disponível E comum
    src = "19_tab02_blocos_suporte_disponivel_e_comum.csv"
    d = carregar(src).sort_values("ordem_canonica")
    t = d.assign(
        Block=d.bloco.map(lambda b: "%s (%s)" % (b, esc(iv["blocos"][b]["rotulo_en"]))),
        NA=d.n_celulas_suporte_disponivel.map(lambda v: "%d" % v),
        PA=d.pct_suporte_disponivel.map(lambda v: "%.1f" % (100 * v)),
        NC=d.n_celulas_suporte_comum.map(lambda v: "%d" % v),
        PC=d.pct_suporte_comum.map(lambda v: "%.1f" % (100 * v)))
    txt = tabela_tex(
        t, ["Block", "NA", "PA", "NC", "PC"],
        ["Information block", r"$n$ available", r"Share [\%]",
         r"$n$ common", r"Share [\%]"], "lrrrr",
        "Removal contrasts from the FULL model: share of windows in which "
        "removing the block reduced the MSE, under each block's available "
        "support and under the common support.",
        "tab:blocks",
        "Blocks appear in canonical order, not ordered by share. "
        "Supports are unequal across blocks, so the available-support shares "
        "are valid per block and do not form a ranking; the common-support "
        "columns restrict all blocks to the same cells and are the appropriate "
        "basis for comparison. The common-support analysis does not replace "
        "the available-support one: they answer different questions.")
    salvar(txt, "21_tab02_blocos_suporte_disponivel_e_comum.tex", "T2",
           "C05a+C05c", src)

    # ------------------------------------- S1 · adição por âncora
    src = "19_tab03_suplemento_adicao_por_ancora.csv"
    d = carregar(src).sort_values(["grupo", "ordem_canonica"])
    t = d.assign(
        Block=d.bloco.map(lambda b: "%s (%s)" % (b, esc(iv["blocos"][b]["rotulo_en"]))),
        Group=d.grupo.map(lambda g: esc(g.replace("_", " "))),
        Anchor=d.ancora.fillna("CORE").map(esc),
        # Os dois grupos guardam a mesma grandeza em colunas diferentes: o g1
        # tem suporte disponivel e comum, o g2 so estimaveis. Coalescer POR
        # LINHA, nao por coluna — `get` com padrao devolveria a coluna inteira
        # e deixaria metade da tabela em NaN.
        N=d.n_celulas_suporte_disponivel.fillna(
            d.n_celulas_estimaveis).map(lambda v: "%d" % v),
        P=d.pct_suporte_disponivel.fillna(
            d.pct_efeito_negativo).map(lambda v: "%.1f" % (100 * v)))
    txt = tabela_tex(
        t, ["Block", "Group", "Anchor", "N", "P"],
        ["Information block", "Anchor group", "Anchor", r"$n$", r"Share [\%]"],
        "lllrr",
        "Addition contrasts: share of windows in which adding the block "
        "reduced the MSE, separated by anchor group.",
        "tab:addition",
        "Addition contrasts do not share a single anchor. Blocks A, D, I and M "
        "start from CORE; C starts from P\\_ONLY and P from C\\_ONLY. The six "
        "blocks therefore do not form a joint ranking under addition.")
    salvar(txt, "21_tab03_suplemento_adicao_por_ancora.tex", "S1", "C05b", src)

    # ------------------------------- S2 · convenções publicadas
    src = "19_tab04_suplemento_convencoes_publicadas.csv"
    d = carregar(src).sort_values(["artigo", "target", "horizon"])
    t = d.assign(
        Study=d.artigo.map(lambda a: esc(a.replace("_", " "))),
        Component=d.componente_avaliativo.map(lambda c: esc(c.replace("_", " "))),
        Bench=d.benchmark_aplicado.map(lambda b: esc(mod.get(b, {}).get("rotulo_en", b))),
        Target=d.target.map(lambda x: esc(x.replace("retorno_", "").capitalize())),
        H=d.horizon.map(lambda v: "%d" % v),
        NP=[("%d/%d" % (int(a), int(b))) for a, b in zip(d.n_positivas, d.n_celulas)],
        Med=d.mediana_r2.map(lambda v: "%.4f" % v))
    txt = tabela_tex(
        t, ["Study", "Component", "Bench", "Target", "H", "NP", "Med"],
        ["Study", "Harmonized component", "Benchmark", "Target", r"$h$",
         r"Cells $R^{2}>0$", r"Median $R^{2}$"], "lllcrrr",
        "Sensitivity to published evaluation conventions: exactly harmonizable "
        "components applied to the frozen forecasts.",
        "tab:conventions",
        "This is not a replication. Data, period, target, features, model, "
        "hyperparameters, training and refit remain ours; only the evaluation "
        "component is harmonized. For Jenett et al., $h=1$ is the closest "
        "temporal comparator; the other horizons extend the benchmark "
        "convention to our remaining horizons.")
    salvar(txt, "21_tab04_suplemento_convencoes_publicadas.tex", "S2", "C08", src)

    # ------------------------------- S3 · matriz de literatura
    src = "19_tab05_suplemento_matriz_literatura.csv"
    d = carregar(src).sort_values(["artigo", "elemento"])
    t = d.assign(
        Study=d.artigo.map(lambda a: esc(a.replace("_", " "))),
        Element=d.elemento.map(lambda e: esc(e.replace("_", " "))),
        State=d.estado_harmonizacao.map(lambda s: esc(s.replace("_", " ").title())),
        Num=d.gera_numero.map(lambda b: "Yes" if bool(b) else "No"))
    txt = tabela_tex(
        t, ["Study", "Element", "State", "Num"],
        ["Study", "Evaluation component", "Harmonization state",
         "Yields a number"], "lllc",
        "Literature matrix: evaluation components by study and harmonization "
        "state.",
        "tab:literature",
        "Only components classified as exactly reproducible and mathematically "
        "applicable to our artifacts yield a numeric result. A study with no "
        "such component is a legitimate protocol outcome.")
    salvar(txt, "21_tab05_suplemento_matriz_literatura.tex", "S3", "-", src)

    # -------------------------------------------------------------- travas
    erros = []
    if len(produzidos) != 5:
        erros.append("%d tabelas, esperado 5" % len(produzidos))
    for nome in produzidos:
        txt = (TABLES / nome).read_text(encoding="utf-8")
        if "|" in txt.split(r"\begin{tabular}")[1].split("}")[0]:
            erros.append("%s com régua vertical" % nome)
        for proibido in (r"\rowcolor", r"\cellcolor", r"\includegraphics"):
            if proibido in txt:
                erros.append("%s contém %s" % (nome, proibido))
        if r"\caption" not in txt:
            erros.append("%s sem caption" % nome)
        ic, it = txt.index(r"\caption"), txt.index(r"\begin{tabular}")
        if ic > it:
            erros.append("%s com caption depois da tabela" % nome)
        if r"\footnotesize" in txt and txt.index(r"\footnotesize") < txt.index(r"\end{tabular}"):
            erros.append("%s com notas acima do corpo" % nome)
    t2 = pd.read_csv(TABDATA / "19_tab02_blocos_suporte_disponivel_e_comum.csv")
    if list(t2.sort_values("ordem_canonica").bloco) != ORDEM_CANONICA:
        erros.append("T2 fora da ordem canônica")
    if erros:
        raise SystemExit("21 travas violadas: %s" % erros)

    man = {
        "script": "21_gerar_tabelas_tex_mestrado.py", "run_id": run,
        "camada": "EDITORIAL — renderizacao",
        "fonte_unica_de_dados": "outputs/tabdata/",
        "leu_resultado_cientifico_direto": False,
        "calculo_cientifico_novo": False,
        "eswa": {"texto_editavel_nao_imagem": True, "regua_vertical": False,
                 "sombreamento": False, "caption_junto": True,
                 "notas_abaixo_do_corpo": True},
        "arredondamento": "acontece AQUI e so aqui; RM e tabdata guardam precisao integral",
        "t2_ordem": "CANONICA C,P,D,A,I,M; nunca por percentagem",
        "hash_do_tabdata": entradas, "tabelas": produzidos,
        "recursos": {"tempo_s": round(time.time() - t0, 1), "custo_externo_usd": 0.0},
    }
    (RAIZ / "logs" / "manifests" / ("21_gerar_tabelas_tex_mestrado__%s.json" % run)
     ).write_text(json.dumps(man, ensure_ascii=False, indent=2, default=str),
                  encoding="utf-8")
    print("  5 tabelas · %.1f s" % (time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
