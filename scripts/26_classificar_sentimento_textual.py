#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""26_classificar_sentimento_textual.py — sentimento financeiro por Transformer congelado.

A escolha do modelo e o mapeamento de classes são DECISÕES CIENTÍFICAS do config. Se
estiverem nulos, o script para. Não tenta adivinhar os IDs de labels do Hugging Face.
"""
from __future__ import annotations

import argparse
import math
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from gilberto import common as C  # noqa: E402

PROC = RAIZ / "data" / "text_corpus" / "processed"
REPORTS = RAIZ / "outputs" / "reports"


def main() -> int:
    ap = argparse.ArgumentParser(description="26 — classifica sentimento textual.")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--device", choices=["cuda", "cpu"], default=None,
                    help="override operacional; não altera o modelo nem o mapeamento de classes")
    args = ap.parse_args(); t0 = time.time()
    cfg = C.carregar_yaml(RAIZ / "config/doutorado.yaml")
    model_id = C.exigir(cfg, "sentimento.model_id")
    classes = {k: int(C.exigir(cfg, f"sentimento.classes.{k}")) for k in ("positivo", "neutro", "negativo")}
    if len(set(classes.values())) != 3:
        raise SystemExit("26: os três índices de classe precisam ser distintos")
    batch = int(C.exigir(cfg, "sentimento.batch_size")); max_len = int(C.exigir(cfg, "sentimento.max_length"))
    device_req = args.device or str(C.exigir(cfg, "sentimento.device"))
    src = C.exigir_arquivo(PROC / "24_corpus_textual_canonico.parquet", "corpus canônico do 24")

    try:
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
    except ImportError as e:
        raise SystemExit("26: instale torch e transformers de env/requirements_doutorado.txt") from e
    if device_req == "cuda" and not torch.cuda.is_available():
        raise SystemExit("26: CUDA foi exigida mas torch.cuda.is_available() == False")
    device = torch.device(device_req)
    tok = AutoTokenizer.from_pretrained(model_id)
    model = AutoModelForSequenceClassification.from_pretrained(model_id).to(device)
    model.eval()
    if max(classes.values()) >= int(model.config.num_labels):
        raise SystemExit(f"26: mapeamento de classe excede num_labels={model.config.num_labels}")

    d = pd.read_parquet(src, columns=["document_id", "text_clean"])
    textos = d.text_clean.fillna("").astype(str).tolist()
    rows = []
    with torch.inference_mode():
        for ini in range(0, len(textos), batch):
            sub = textos[ini:ini+batch]
            enc = tok(sub, padding=True, truncation=True, max_length=max_len, return_tensors="pt")
            enc = {k: v.to(device) for k, v in enc.items()}
            logits = model(**enc).logits
            prob = torch.softmax(logits, dim=-1).detach().cpu().numpy()
            for j, pr in enumerate(prob):
                pp, pn, pneg = (float(pr[classes["positivo"]]), float(pr[classes["neutro"]]),
                                 float(pr[classes["negativo"]]))
                s = pp + pn + pneg
                if abs(s - 1.0) > 1e-5:
                    # Se o modelo tiver outras classes, o mapeamento de 3 classes não representa a distribuição toda.
                    raise SystemExit(f"26: probabilidades das três classes somam {s:.6f}; mapeamento incompleto")
                score = pp - pneg
                entropy = -sum(x * math.log(x) for x in (pp, pn, pneg) if x > 0)
                rows.append({"document_id": d.document_id.iloc[ini+j],
                             "p_positivo": pp, "p_neutro": pn, "p_negativo": pneg,
                             "sentiment_score": score, "sentiment_intensity": abs(score),
                             "sentiment_entropy": entropy,
                             "predicted_class": max(((pp,"positivo"),(pn,"neutro"),(pneg,"negativo")))[1]})
    out = pd.DataFrame(rows)
    pcols = ["p_positivo", "p_neutro", "p_negativo"]
    if len(out) and (np.abs(out[pcols].sum(axis=1) - 1) > 1e-5).any():
        raise SystemExit("26: probabilidades inválidas")
    PROC.mkdir(parents=True, exist_ok=True); REPORTS.mkdir(parents=True, exist_ok=True)
    out.to_parquet(PROC / "26_sentimento_documentos.parquet", index=False)
    pd.DataFrame([{ "model_id": model_id, "device": str(device), "batch_size": batch,
                    "max_length": max_len, **{f"class_{k}":v for k,v in classes.items()},
                    "n_documentos": len(out)}]).to_csv(REPORTS/"26_config_sentimento.csv", index=False)
    C.manifesto(RAIZ, "26", "classificar_sentimento_textual", [src, RAIZ/"config/doutorado.yaml"],
                [PROC/"26_sentimento_documentos.parquet", REPORTS/"26_config_sentimento.csv"], t0,
                {"model_id": model_id, "classes": classes, "device": str(device)})
    print(f"26 · {len(out)} documentos classificados com {model_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
