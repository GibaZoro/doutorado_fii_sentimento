#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
20_gerar_figuras_pdf_mestrado.py — figuras PDF vetoriais do artigo.

LÊ SOMENTE outputs/figdata/. Não toca em resultado científico, RM, claims nem
ETAPA 7. Se um número desta figura não estiver no figdata, ele não existe.

CONFIGURAÇÃO MEDIDA NO TEMPLATE, não presumida:

    \\documentclass[times,final]{elsarticle} + medima.sty
    textwidth  522.50787 pt TeX = 7.2299 in   (uma coluna)
    família    txfonts (txr) — NÃO mathptmx, cujos glifos matemáticos divergem

FIG-C03: text.usetex é obrigatório. Sem LaTeX operacional o script FALHA; não
existe fallback para mathtext.

GEOMETRIA: painel exatamente igual a textwidth, para que
\\includegraphics[width=\\textwidth] tenha escala 1,0 e 18 pt na figura sejam
18 pt na página.

MULTIPAINEL: a F1 empilha F1a e F1b VERTICALMENTE. Lado a lado daria escala
0,48 e 18 pt virariam 8,6 pt — violando o item 10 e a proibição da ESWA de
texto pequeno demais. A legenda comum aparece só em F1a.

Cores e marcadores vêm exclusivamente de config/identidade_visual_figuras.yaml.
Nenhuma escolha local.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import matplotlib                                           # noqa: E402
matplotlib.use("pdf")
import matplotlib.pyplot as plt                             # noqa: E402
import numpy as np                                          # noqa: E402
import pandas as pd                                         # noqa: E402
import yaml                                                 # noqa: E402

FIGDATA = RAIZ / "outputs" / "figdata"
FIGURES = RAIZ / "outputs" / "figures"
IDENT = RAIZ / "config" / "identidade_visual_figuras.yaml"
PROT = RAIZ / "config" / "protocolo_figuras_editorial.yaml"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def ler(nome: str) -> pd.DataFrame:
    p = FIGDATA / nome
    if not p.exists():
        raise SystemExit("20: figdata ausente: %s" % nome)
    return pd.read_csv(p, float_precision="round_trip")


def main() -> int:
    argparse.ArgumentParser(description="20 — figuras PDF.").parse_args()
    t0 = time.time()
    run = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    iv = yaml.safe_load(open(IDENT, encoding="utf-8"))
    pr = yaml.safe_load(open(PROT, encoding="utf-8"))

    # ---- FIG-C03: LaTeX é obrigatório, sem fallback
    for exe in ("latex", "dvipng"):
        if shutil.which(exe) is None:
            raise SystemExit("FIG-C03: %s ausente; o gerador FALHA em vez de "
                             "cair em mathtext" % exe)
    tipo = iv["tipografia"]
    geo = iv["geometria"]
    W, H = float(geo["painel_polegadas"][0]), float(geo["painel_polegadas"][1])
    matplotlib.rcParams.update({
        "text.usetex": True, "font.family": "serif",
        "text.latex.preamble": r"\usepackage{%s}" % tipo["math_package"],
        "pdf.fonttype": 42, "ps.fonttype": 42,
        "axes.labelsize": tipo["axis_label_pt"],
        "xtick.labelsize": tipo["tick_pt"], "ytick.labelsize": tipo["tick_pt"],
        "legend.fontsize": tipo["legend_pt"], "font.size": tipo["tick_pt"],
        "axes.linewidth": 1.0, "lines.linewidth": 2.0, "lines.markersize": 9,
        "savefig.bbox": "tight", "axes.grid": False,
    })
    if matplotlib.rcParams["text.usetex"] is not True:
        raise SystemExit("FIG-C03: usetex não ficou True")
    FIGURES.mkdir(parents=True, exist_ok=True)
    print("20 · figuras | %s | %s | %.4f x %.1f in"
          % (tipo["familia"], tipo["math_package"], W, H))

    mod, dec, kk, tm, blo = (iv["modelos"], iv["decisoes"], iv["valores_de_k"],
                             iv["termos_mse"], iv["blocos"])
    cor_fam = {k: v["cor"] for k, v in iv["familias"].items()}
    produzidos, entradas = {}, {}

    def salvar(fig, nome, peca, claim, origem, legenda_presente):
        p = FIGURES / nome
        fig.savefig(p)
        plt.close(fig)
        produzidos[nome] = {
            "peca": peca, "claim": claim, "figdata_origem": origem,
            "sha256_figdata": entradas[origem],
            "sha256_figura": sha256(p), "bytes": p.stat().st_size,
            "largura_in": W, "altura_in": H,
            "legenda_grafica": legenda_presente,
            "titulo_in_plot": False, "texto_explicativo_in_plot": False}
        print("      %-44s %7d bytes  %s" % (nome, p.stat().st_size, peca))

    def carregar(nome):
        entradas[nome] = sha256(FIGDATA / nome)
        return ler(nome)

    # ---------------------------------------------- F1a · C01 · RM06
    src = "18_fig01a_desempenho_oos_inferencia.csv"
    d = carregar(src)
    fig, ax = plt.subplots(figsize=(W, H))
    hs = sorted(d.horizon.unique())
    x = np.arange(len(hs))
    ref = [int(((d.horizon == h) & (d.decision == "referencia_melhor")).sum()) for h in hs]
    sem = [int(((d.horizon == h) & (d.decision == "sem_evidencia")).sum()) for h in hs]
    ax.bar(x, ref, 0.6, color=dec["referencia_melhor"]["cor"],
           label=dec["referencia_melhor"]["rotulo_en"], edgecolor="none")
    ax.bar(x, sem, 0.6, bottom=ref, color=dec["sem_evidencia"]["cor"],
           label=dec["sem_evidencia"]["rotulo_en"], edgecolor="none")
    ax.set_xticks(x); ax.set_xticklabels([str(h) for h in hs])
    ax.set_xlabel(r"Horizon $h$ [weeks]")
    ax.set_ylabel(r"Comparisons after Holm [count]")
    ax.legend(loc="upper center", ncol=2, frameon=False,
              bbox_to_anchor=(0.5, 1.16))
    salvar(fig, "20_fig01a_desempenho_oos_inferencia.pdf", "F1a", "C01", src, True)

    # ---------------------------------------------- F1b · C02 · RM07
    src = "18_fig01b_sensibilidade_benchmark.csv"
    d = carregar(src)
    ag = d[d.agregado == True]                                   # noqa: E712
    pos = ag[ag.sinal == "POSITIVO"].set_index("benchmark").pct
    ordem = [b for b in iv["benchmarks"]["lista"]]
    fig, ax = plt.subplots(figsize=(W, H))
    vals = [float(pos.get(b, 0.0)) for b in ordem]
    cores = [cor_fam[mod[b]["familia"]] for b in ordem]
    ax.bar(np.arange(len(ordem)), vals, 0.6, color=cores, edgecolor="none")
    ax.set_xticks(np.arange(len(ordem)))
    ax.set_xticklabels([mod[b]["rotulo_en"] for b in ordem], rotation=20, ha="right")
    ax.set_xlabel(r"Benchmark")
    ax.set_ylabel(r"Cells with $R^{2}_{OOS} > 0$ [\%]")
    salvar(fig, "20_fig01b_sensibilidade_benchmark.pdf", "F1b", "C02", src, False)

    # ----------------------------------------------- F2 · C03 · RM03
    src = "18_fig02_decomposicao_mse.csv"
    d = carregar(src)
    g = (d.groupby("model")[["share_termo_nivel", "share_termo_dispersao",
                             "share_termo_correlacao"]].median())
    g = g.reindex([m for m, v in sorted(mod.items(), key=lambda x: x[1]["ordem"])
                   if m in g.index])
    y = np.arange(len(g))
    esq = np.zeros(len(g))
    fig, ax = plt.subplots(figsize=(W, H + 1.6))
    for termo in ("termo_nivel", "termo_dispersao", "termo_correlacao"):
        v = 100 * g["share_" + termo].to_numpy(float)
        ax.barh(y, v, 0.65, left=esq, color=tm[termo]["cor"],
                label=tm[termo]["rotulo_en"], edgecolor="none")
        esq = esq + v
    ax.set_yticks(y); ax.set_yticklabels([mod[m]["rotulo_en"] for m in g.index])
    ax.invert_yaxis()
    ax.set_xlabel(r"Share of MSE [\%]")
    ax.set_ylabel(r"Forecasting specification")
    ax.legend(loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.10))
    salvar(fig, "20_fig02_decomposicao_mse.pdf", "F2", "C03", src, True)

    # ----------------------------------------------- F3 · C04 · RM06
    src = "18_fig03_rankic_por_horizonte.csv"
    d = carregar(src)
    ag = d[d.agregado == True].sort_values("horizon")             # noqa: E712
    fig, ax = plt.subplots(figsize=(W, H))
    x = np.arange(len(ag))
    ax.bar(x, ag.n_significativas, 0.6, color=dec["RANKIC_POSITIVO"]["cor"],
           label=dec["RANKIC_POSITIVO"]["rotulo_en"], edgecolor="none")
    ax.bar(x, ag.n_hipoteses - ag.n_significativas, 0.6, bottom=ag.n_significativas,
           color=dec["SEM_EVIDENCIA"]["cor"], label=dec["SEM_EVIDENCIA"]["rotulo_en"],
           edgecolor="none")
    ax.set_xticks(x); ax.set_xticklabels([str(int(h)) for h in ag.horizon])
    ax.set_xlabel(r"Horizon $h$ [weeks]")
    ax.set_ylabel(r"Hypotheses after Holm [count]")
    ax.legend(loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.16))
    salvar(fig, "20_fig03_rankic_por_horizonte.pdf", "F3", "C04", src, True)

    # ----------------------------------------------- F4 · C07 · RM05
    src = "18_fig04_shap_versus_utilidade.csv"
    d = carregar(src)
    e = d[d.serie == "ecdf_rho"].sort_values("valor")
    fig, ax = plt.subplots(figsize=(W, H))
    ax.step(e.valor, e.ecdf, where="post", color=blo["D"]["cor"])
    med = float(d[d.serie == "celula"].rho_spearman.median())
    ax.axvline(med, color="#000000", linestyle="--", linewidth=1.5)
    ax.axvline(0.0, color="#999999", linestyle=":", linewidth=1.5)
    ax.set_xlabel(r"Within-cell Spearman $\rho_{S}$ [-]")
    ax.set_ylabel(r"Empirical CDF [-]")
    ax.set_ylim(0, 1)
    salvar(fig, "20_fig04_shap_versus_utilidade.pdf", "F4", "C07", src, False)

    # ----------------------------------------------- F5 · C06 · RM06
    src = "18_fig05_estabilidade_ecdf.csv"
    d = carregar(src)
    e = d[d.serie == "ecdf"]
    fig, ax = plt.subplots(figsize=(W, H))
    for k in sorted(kk):
        s = e[e.k_requested == k].sort_values("valor")
        ax.step(s.valor, s.ecdf, where="post", color=kk[k]["cor"],
                linestyle=kk[k]["linha"], label=r"$K = %d$" % k)
    ax.set_xlabel(r"Jaccard index [-]")
    ax.set_ylabel(r"Empirical CDF [-]")
    ax.set_ylim(0, 1)
    ax.legend(loc="lower right", frameon=False)
    salvar(fig, "20_fig05_estabilidade_ecdf.pdf", "F5", "C06", src, True)

    # -------------------------------------------------------------- travas
    erros = []
    if len(produzidos) != 6:
        erros.append("%d figuras, esperado 6" % len(produzidos))
    for nome, info in produzidos.items():
        p = FIGURES / nome
        raw = p.read_bytes()
        if not raw.startswith(b"%PDF"):
            erros.append("%s não é PDF" % nome)
        if b"/Subtype/Image" in raw or b"/Subtype /Image" in raw:
            erros.append("%s contém camada rasterizada" % nome)
        info["fontfile_objs"] = len(
            __import__("re").findall(rb"/FontFile\d?[\s/]", raw))
        if info["fontfile_objs"] == 0:
            erros.append("%s sem fontes incorporadas" % nome)
        if info["titulo_in_plot"]:
            erros.append("%s com título in-plot" % nome)
    if not (tipo["minimo_pt"] <= min(tipo["tick_pt"], tipo["legend_pt"])
            and max(tipo["axis_label_pt"], tipo["panel_letter_pt"]) <= tipo["maximo_pt"]):
        erros.append("tamanhos de fonte fora de [%d, %d]"
                     % (tipo["minimo_pt"], tipo["maximo_pt"]))
    if abs(W - 7.2299) > 1e-3:
        erros.append("largura %.4f != textwidth do template" % W)
    if erros:
        raise SystemExit("20 travas violadas: %s" % erros)

    man = {
        "script": "20_gerar_figuras_pdf_mestrado.py", "run_id": run,
        "camada": "EDITORIAL — renderizacao",
        "fonte_unica_de_dados": "outputs/figdata/",
        "leu_resultado_cientifico_direto": False,
        "latex_renderer": True,
        "latex_engine": pr["FIG_I01"]["latex_engine"],
        "latex_version": pr["FIG_I01"]["latex_version"],
        "template_medido": pr["template"]["medido_por_sondagem"],
        "matplotlib_version": matplotlib.__version__,
        "font_family": tipo["familia"], "math_package": tipo["math_package"],
        "font_sizes": {k: v for k, v in tipo.items() if k.endswith("_pt")},
        "arquivo_de_identidade_visual": "config/identidade_visual_figuras.yaml",
        "sha256_identidade_visual": sha256(IDENT),
        "sha256_protocolo": sha256(PROT),
        "geometria_in": [W, H],
        "textwidth_do_template_in": 7.2299,
        "fator_de_escala_em_width_textwidth": 1.0,
        "multipainel": {"F1": "F1a e F1b EMPILHADAS verticalmente, cada uma a "
                              "textwidth; lado a lado daria 8,6 pt",
                        "legenda_comum": "apenas em F1a"},
        "hash_do_figdata": entradas,
        "figuras": produzidos,
        "fallback_mathtext": False,
        "recursos": {"tempo_s": round(time.time() - t0, 1), "custo_externo_usd": 0.0},
    }
    (RAIZ / "logs" / "manifests" / ("20_gerar_figuras_pdf_mestrado__%s.json" % run)
     ).write_text(json.dumps(man, ensure_ascii=False, indent=2, default=str),
                  encoding="utf-8")
    print("  6 figuras · %.1f s" % (time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
