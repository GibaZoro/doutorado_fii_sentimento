#!/usr/bin/env python3
"""Entrada sintetica (1.1.0: com pares para a S4b e paginas-casca para a S5) (formato da cd07b_textos_v5; a v4 tambem e criada, para conferir que nao e lida) para o ensaio do roteiro: pares nas tres faixas e copias no mesmo instante."""
import hashlib, json, random, sys
from pathlib import Path
import pandas as pd
raiz = Path(sys.argv[1]) / "data/text_corpus/staging/cd07b_textos_v5"
raiz.mkdir(parents=True, exist_ok=True)
v4 = Path(sys.argv[1]) / "data/text_corpus/staging/cd07b_textos_v4"
v4.mkdir(parents=True, exist_ok=True)
rnd = random.Random(11)
sil = [c + v for c in "bcdfgjklmnprstvz" for v in "aeiou"]
vocab = sorted({"qz" + "".join(rnd.choice(sil) for _ in range(3)) for _ in range(5000)})
texto = lambda n=260: " ".join(rnd.choice(vocab) for _ in range(n))
def troca(t, k):
    w = t.split()
    for p in rnd.sample(range(len(w)), k):
        w[p] = rnd.choice(vocab) + "x"
    return " ".join(w)
meta, parq = [], []
def add(u, f, d, t, esc="principal", jan="dentro"):
    meta.append({"url": u, "fonte": f, "janela": jan, "escopo": esc, "data_publicacao_utc": d, "n_chars": len(t)})
    parq.append({"url": u, "titulo": "T " + u, "texto": t})
for i in range(45):
    b = texto()
    add(f"https://a.br/n{i}", "suno", f"2024-{1 + i % 12:02d}-{1 + i % 27:02d}T08:00:00+00:00", b)
    add(f"https://b.br/n{i}", "fiis", f"2024-{1 + i % 12:02d}-{1 + i % 27:02d}T15:30:00+00:00", troca(b, (3, 12, 22)[i % 3]))
for i in range(60):   # 1.1.0: mais pares entre fontes, para sobrar para a S4b depois da S2a
    b = texto()
    add(f"https://j.br/m{i}", "investnews", f"2023-{1 + i % 12:02d}-{1 + i % 27:02d}T08:00:00+00:00", b)
    add(f"https://k.br/m{i}", "exame", f"2023-{1 + i % 12:02d}-{1 + i % 27:02d}T16:00:00+00:00", troca(b, (3, 12, 22)[i % 3]))
for i in range(15):   # 1.1.0: series do mesmo site (entram na S2a, nunca na S4b)
    b = texto()
    add(f"https://l.br/r{i}a", "acionista", f"2022-{1 + i % 12:02d}-03T08:00:00+00:00", b)
    add(f"https://l.br/r{i}b", "acionista", f"2022-{1 + i % 12:02d}-04T08:00:00+00:00", troca(b, (3, 12, 22)[i % 3]))
CASCA = "conteudo exclusivo para assinantes faca seu cadastro gratuito para continuar lendo esta materia qzcasca"
for i in range(4):    # 1.1.0: S5, paginas-casca iguais no acionista
    add(f"https://m.br/casca{i}", "acionista", f"2021-0{1 + i}-10T08:00:00+00:00", CASCA)
L = texto(300)
add("https://n.br/x", "fundsexplorer", "2021-06-01T08:00:00+00:00", L)
add("https://n.br/x-2", "fundsexplorer", "2021-06-02T08:00:00+00:00", L)
for i in range(4):
    b = texto()
    add(f"https://c.br/l{i}", "moneytimes", "2025-03-03T10:00:00+00:00", b)
    add(f"https://d.br/l{i}", "clicagoias", "2025-03-03T10:00:00+00:00", b)
for i in range(30):
    add(f"https://e.br/s{i}", "infomoney", f"2025-05-{1 + i % 28:02d}T09:{i:02d}:00+00:00", texto())
add("https://v.br/1", "capitalizo", "2025-06-01T10:00:00+00:00", texto(), esc="video")
S = texto()   # v5: escopo secundario (P1a); o par fica no secundario e nao cruza com a copia do principal
add("https://g.br/s1", "capitalizo", "2025-07-01T10:00:00+00:00", S, esc="secundario")
add("https://h.br/s1", "daytradebrasil", "2025-07-02T11:00:00+00:00", troca(S, 3), esc="secundario")
add("https://i.br/s1", "suno", "2025-07-03T12:00:00+00:00", S)
add("https://x.br/fora", "suno", "2026-09-01T10:00:00+00:00", texto(), jan="depois")
mp = raiz / "cd07b_textos_meta.csv"
mp.write_bytes(("﻿" + pd.DataFrame(meta).to_csv(index=False)).encode("utf-8"))
pd.DataFrame(parq).to_parquet(raiz / "cd07b_textos.parquet", index=False)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
(raiz / "cd07b_textos_manifesto.json").write_text(json.dumps({"janelas_no_corpus": ["dentro", "sem_data"],
    "outputs_sha256": {"cd07b_textos_meta.csv": sha(mp), "cd07b_textos.parquet": sha(raiz / "cd07b_textos.parquet")}}))
print(len(meta), "paginas")
(v4 / "cd07b_textos_manifesto.json").write_text("{}")   # v4 vazia: se o roteiro ler a v4, o calcular para
