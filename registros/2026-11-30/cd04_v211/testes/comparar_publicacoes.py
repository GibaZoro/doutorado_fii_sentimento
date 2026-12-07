"""Compara as publicacoes do self-test de duas revisoes do CD04 (pastas guardadas pelo rodar_selftest_guardando.py).
Parquet: tabela lida pelo pandas igual (valores e tipos), sem a coluna 'segundos' (tempo medido); esquema e metadados
do pandas iguais. CSV com coluna 'segundos' (tempo do OCR): tabela igual sem essa coluna. Manifesto: igual fora data,
script, revisao e tempos; sha256 de saida iguais, fora parquet (blocos mudam os bytes) e CSV com tempo; sha256 de entrada
iguais, fora os de publicacoes CD04 anteriores do mesmo teste (manifesto e parquet, que ja sao comparados acima).
Outros arquivos: bytes."""
import json, sys
from pathlib import Path
import pandas as pd
import pyarrow.parquet as pq
VOLATEIS = {"gerado_utc", "script", "revisao_script", "outputs_sha256", "inputs_sha256", "segundos_ocr", "segundos"}
def csv_com_tempo(caminho: Path) -> bool:
    return caminho.suffix == ".csv" and "segundos" in pd.read_csv(caminho, nrows=0).columns
def entrada_cd04(chave: str) -> bool:      # arquivo publicado por outra execucao do CD04 no mesmo teste
    partes = Path(chave).parts
    return any(p.startswith("cd04_") for p in partes[:-1]) and (chave.endswith(".parquet") or chave.endswith("cd04_manifesto.json"))
def limpa(o):
    if isinstance(o, dict):
        return {k: limpa(v) for k, v in o.items() if k not in VOLATEIS}
    if isinstance(o, list):
        return [limpa(v) for v in o]
    return o
def pubs(raiz: Path):
    return sorted(p.parent for p in raiz.rglob("cd04_manifesto.json"))
a_list = [Path(x) for x in Path(sys.argv[1]).read_text().split() if pubs(Path(x))]    # so as pastas com publicacoes
b_list = [Path(x) for x in Path(sys.argv[2]).read_text().split() if pubs(Path(x))]
assert len(a_list) == len(b_list), (len(a_list), len(b_list))
n_pub = n_arq = n_pq = n_csv_t = n_ent = 0
falhas = []
for ra, rb in zip(a_list, b_list):
    pa_, pb_ = pubs(ra), pubs(rb)
    ra_rel = [p.relative_to(ra) for p in pa_]; rb_rel = [p.relative_to(rb) for p in pb_]
    if ra_rel != rb_rel:
        falhas.append(f"publicacoes diferentes: {ra_rel} x {rb_rel}"); continue
    for rel in ra_rel:
        A, B = ra / rel, rb / rel
        n_pub += 1
        fa = sorted(p.relative_to(A) for p in A.rglob("*") if p.is_file())
        fb = sorted(p.relative_to(B) for p in B.rglob("*") if p.is_file())
        if fa != fb:
            falhas.append(f"{rel}: arquivos diferentes {set(fa) ^ set(fb)}"); continue
        for f in fa:
            n_arq += 1
            x, y = A / f, B / f
            if f.suffix == ".parquet":
                n_pq += 1
                da, db = pd.read_parquet(x), pd.read_parquet(y)
                cols = [c for c in da.columns if c != "segundos"]
                if list(da.columns) != list(db.columns) or da.dtypes.to_dict() != db.dtypes.to_dict():
                    falhas.append(f"{rel}/{f}: colunas ou tipos diferentes")
                elif not da[cols].equals(db[cols]):
                    falhas.append(f"{rel}/{f}: valores diferentes")
                sa, sb = pq.read_schema(x), pq.read_schema(y)
                if not sa.remove_metadata().equals(sb.remove_metadata()):
                    falhas.append(f"{rel}/{f}: esquema arrow diferente")
                ma = json.loads(sa.metadata[b"pandas"]) if sa.metadata and b"pandas" in sa.metadata else None
                mb = json.loads(sb.metadata[b"pandas"]) if sb.metadata and b"pandas" in sb.metadata else None
                if (ma or {}).get("columns") != (mb or {}).get("columns"):
                    falhas.append(f"{rel}/{f}: metadados do pandas diferentes")
            elif csv_com_tempo(x):
                n_csv_t += 1
                da, db = pd.read_csv(x), pd.read_csv(y)
                if list(da.columns) != list(db.columns):
                    falhas.append(f"{rel}/{f}: colunas do CSV diferentes")
                else:
                    cols = [c for c in da.columns if c != "segundos"]
                    if not da[cols].equals(db[cols]):
                        falhas.append(f"{rel}/{f}: valores do CSV diferentes (fora 'segundos')")
            elif f.name.endswith("manifesto.json"):
                ja, jb = json.loads(x.read_text()), json.loads(y.read_text())
                if limpa(ja) != limpa(jb):
                    falhas.append(f"{rel}/{f}: manifesto diferente")
                com_tempo = {g.name for g in A.rglob("*.csv") if csv_com_tempo(g)}
                oa, ob = ja.get("outputs_sha256", {}), jb.get("outputs_sha256", {})
                if set(oa) != set(ob):
                    falhas.append(f"{rel}/{f}: lista de saidas diferente")
                fixos = [k for k in oa if not k.endswith(".parquet") and Path(k).name not in com_tempo]
                if any(oa[k] != ob.get(k) for k in fixos):
                    falhas.append(f"{rel}/{f}: sha256 de saidas diferentes: {[k for k in fixos if oa[k] != ob.get(k)]}")
                ia, ib = ja.get("inputs_sha256", {}), jb.get("inputs_sha256", {})
                if set(ia) != set(ib):
                    falhas.append(f"{rel}/{f}: lista de entradas diferente")
                fixas = [k for k in ia if not entrada_cd04(k)]
                n_ent += len(fixas)
                if any(ia[k] != ib.get(k) for k in fixas):
                    falhas.append(f"{rel}/{f}: sha256 de entradas diferentes: {[k for k in fixas if ia[k] != ib.get(k)]}")
            elif x.read_bytes() != y.read_bytes():
                falhas.append(f"{rel}/{f}: bytes diferentes")
print(f"publicacoes comparadas: {n_pub}; arquivos: {n_arq} (parquet: {n_pq}; CSV com tempo: {n_csv_t}); "
      f"sha256 de entrada conferidos: {n_ent}")
for f in falhas:
    print("DIFERENCA:", f)
print("IGUALDADE 2.1.0 x 2.1.1:", "OK" if not falhas and n_pub else "FALHOU")
