"""CD03 simulado, sem rede, para o ensaio do 'coletar' do roteiro (mesma linha de comando e mesmo progresso).

Variaveis: SIM_N_DOCS (20), SIM_PAUSA (0.2 s), SIM_RC_DOC (0), SIM_RC_META (0)."""
import argparse
import json
import os
import signal
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--estagio")
ap.add_argument("--universo")
ap.add_argument("--write", action="store_true")
ap.add_argument("--allow-network", action="store_true")
ap.add_argument("--progresso")
ap.add_argument("--disco-extra", action="append", default=[])
ap.add_argument("--propostas")
ap.add_argument("--aprovado-por")
ap.add_argument("--self-test", action="store_true")
a = ap.parse_args()
if a.self_test:
    print("CD03-TESTE: APROVADO (v1.4: 14 grupos da v1.3 + 12 grupos novos; simulado)")
    sys.exit(0)
parar = {"s": None}
signal.signal(signal.SIGTERM, lambda s, f: parar.__setitem__("s", "SIGTERM"))
signal.signal(signal.SIGINT, lambda s, f: parar.__setitem__("s", "SIGINT"))


def prog(etapa, feitos, total, t0, fim=False, rc=None):
    if not a.progresso:
        return
    d = {"etapa": etapa, "feitos": feitos, "total": total, "ok": feitos, "falha": 0,
         "decorrido_s": time.time() - t0, "eta_s": None if not feitos else (time.time() - t0) / feitos * (total - feitos),
         "atualizado_utc": datetime.now(timezone.utc).isoformat(), "terminado": fim, "codigo_saida": rc}
    p = Path(a.progresso)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(d))
    os.replace(tmp, p)


def laco(etapa, n, rc_final):
    t0 = time.time()
    prog(etapa, 0, n, t0)
    for i in range(1, n + 1):
        time.sleep(float(os.environ.get("SIM_PAUSA", "0.2")))
        prog(etapa, i, n, t0)
        if parar["s"]:
            print(f"INTERROMPIDO ({parar['s']}) depois de {i} documentos (ok={i} falha=0); rode de novo para retomar.")
            prog(etapa, i, n, t0, True, 130)
            sys.exit(130)
    msg = "Concluido: ok=%d falha=0 alerta_identidade=0" % n if rc_final == 0 else \
        "PARADA: 10 documentos seguidos com falha nas 6 tentativas"
    print(msg, flush=True)
    prog(etapa, n, n, t0, True, rc_final)
    sys.exit(rc_final)


if a.estagio == "metadados":
    print("CNPJs a consultar: 5 de 5 (0 ja com coleta completa)", flush=True)
    laco("metadados dos CNPJs", 5, int(os.environ.get("SIM_RC_META", "0")))
if a.estagio == "identidades":
    run = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    d = Path("data/text_corpus/registry/cd03_v2_identidades") / run
    d.mkdir(parents=True)
    (d / "cd03_pares_conflito.csv").write_text("FII,regra\nKKKK11,R2\n")
    (d / "cd03_manifesto.json").write_text("{}")
    print("--- Identidades (regra J1a) ---\nfiis_universo: 346\nFIIs SEM_CNPJ (ficam sem FNET): nenhum")
    print("REPRODUCAO: OK (2 de 2)")
    print(f"GRAVADO EM: {d}")
    sys.exit(0)
if a.estagio == "documentos":
    print("Documentos em categorias D1: 20 | ja baixados: 0 | faltam: 20 | a baixar nesta execucao: 20", flush=True)
    laco("documentos", int(os.environ.get("SIM_N_DOCS", "20")), int(os.environ.get("SIM_RC_DOC", "0")))
sys.exit(2)
