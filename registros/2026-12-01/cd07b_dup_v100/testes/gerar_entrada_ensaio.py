#!/usr/bin/env python3
"""Entrada sintetica (formato da cd07b_textos_v4) para o ensaio do roteiro: pares nas tres faixas e copias no mesmo instante."""
import hashlib, json, random, sys
from pathlib import Path
import pandas as pd
raiz = Path(sys.argv[1]) / "data/text_corpus/staging/cd07b_textos_v4"
raiz.mkdir(parents=True, exist_ok=True)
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
for i in range(4):
    b = texto()
    add(f"https://c.br/l{i}", "moneytimes", "2025-03-03T10:00:00+00:00", b)
    add(f"https://d.br/l{i}", "clicagoias", "2025-03-03T10:00:00+00:00", b)
for i in range(30):
    add(f"https://e.br/s{i}", "infomoney", f"2025-05-{1 + i % 28:02d}T09:{i:02d}:00+00:00", texto())
add("https://v.br/1", "capitalizo", "2025-06-01T10:00:00+00:00", texto(), esc="video")
add("https://x.br/fora", "suno", "2026-09-01T10:00:00+00:00", texto(), jan="depois")
mp = raiz / "cd07b_textos_meta.csv"
mp.write_bytes(("﻿" + pd.DataFrame(meta).to_csv(index=False)).encode("utf-8"))
pd.DataFrame(parq).to_parquet(raiz / "cd07b_textos.parquet", index=False)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
(raiz / "cd07b_textos_manifesto.json").write_text(json.dumps({"janelas_no_corpus": ["dentro", "sem_data"],
    "outputs_sha256": {"cd07b_textos_meta.csv": sha(mp), "cd07b_textos.parquet": sha(raiz / "cd07b_textos.parquet")}}))
print(len(meta), "paginas")
