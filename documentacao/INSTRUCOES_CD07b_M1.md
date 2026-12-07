# CD07b-A, moldura M1 (Common Crawl): instalação e execução no WSL

Proposta aprovada em 27/11/2026, 14h43 ("ok"): `PROPOSTA_CD07b_A_ampliacao_candidatos_v1_1.md`, seções 3 (M1), 8 e 9.

O que você vai fazer, na ordem:
1. copiar o script e conferir o sha256;
2. instalar o DuckDB 1.5.6 no `.venv_gilberto` (blocos 2 a 6);
3. rodar os testes (bloco 7);
4. rodar a prévia (bloco 8) e me mandar a saída.

O `--write` fica para depois da prévia, porque ela mostra quanto tempo e quantos GB ele vai levar.

Copie cada bloco inteiro no terminal do WSL. Se algum bloco parar com `AssertionError` ou com a palavra `ERRO`, pare ali e me mande a saída.

---

## Bloco 1. Preparar e copiar o script

```bash
cd ~/projetos/Doutorado_Gilberto
source .venv_gilberto/bin/activate
ESP="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-27/cd07b_A_molduras"
INST=env/instalacoes/2026-11-27_duckdb
mkdir -p "$INST/wheel" logs/cd07b_m1 documentacao
( cd "$ESP" && sha256sum -c SHA256SUMS )
cp "$ESP/cd07b_descobrir_cc.py" scripts/
cp "$ESP/INSTRUCOES_CD07b_M1.md" documentacao/
sha256sum scripts/cd07b_descobrir_cc.py
```

- **Resultado esperado:** todas as linhas do `sha256sum -c` terminam em `OK`.
- **Conferência do script copiado:** a última linha deve começar com `e53eb475b774260686bfc8388fb101d7a92eea1f97a2c73f5ffcdfbfd5119224`.

## Bloco 2. Estado do ambiente antes

```bash
python -V | tee "$INST/python_versao.txt"
python -m pip freeze --all | sort > "$INST/freeze_antes.txt"
wc -l "$INST/freeze_antes.txt"
```

- **Esperado:** Python 3.12.

## Bloco 3. Baixar o DuckDB e conferir com o PyPI

Este bloco só baixa o arquivo, sem instalar nada. Depois confere o sha256 com o que o PyPI publica e grava o lock.

```bash
python -m pip download --no-deps --only-binary=:all: duckdb==1.5.6 -d "$INST/wheel"
python - "$INST" <<'PY'
import hashlib, json, pathlib, sys, urllib.request
inst = pathlib.Path(sys.argv[1])
whl = sorted((inst / "wheel").glob("duckdb-1.5.6-*.whl"))
assert len(whl) == 1, f"esperado 1 arquivo, achei {whl}"
whl = whl[0]
local = hashlib.sha256(whl.read_bytes()).hexdigest()
meta = json.load(urllib.request.urlopen("https://pypi.org/pypi/duckdb/1.5.6/json", timeout=60))
pub = {f["filename"]: f["digests"]["sha256"] for f in meta["urls"]}
print(whl.name)
print("sha256 local:", local)
print("sha256 PyPI: ", pub.get(whl.name))
assert pub.get(whl.name) == local, "sha256 NAO confere com o PyPI: pare aqui"
pathlib.Path("env/requirements_cd07b_descoberta.lock.txt").write_text(
    "# CD07b-A (moldura M1): DuckDB para ler o indice de URLs do Common Crawl. Instalado em 27/11/2026.\n"
    f"duckdb==1.5.6 \\\n    --hash=sha256:{local}\n", encoding="utf-8")
print("lock gravado: env/requirements_cd07b_descoberta.lock.txt")
PY
```

- **Esperado:** os dois sha256 iguais, seguidos de `lock gravado`.

## Bloco 4. Instalar exatamente o arquivo conferido

```bash
python -m pip install --no-deps --require-hashes --no-index --find-links "$INST/wheel" \
  -r env/requirements_cd07b_descoberta.lock.txt
```

`--no-index` impede o pip de buscar outra cópia na internet. Ele usa só o arquivo do bloco 3.

## Bloco 5. Conferir que só o DuckDB mudou

```bash
python -m pip freeze --all | sort > "$INST/freeze_depois.txt"
diff "$INST/freeze_antes.txt" "$INST/freeze_depois.txt" | tee "$INST/freeze_diff.txt"
python - "$INST" <<'PY'
import pathlib, sys
inst = pathlib.Path(sys.argv[1])
a = set(inst.joinpath("freeze_antes.txt").read_text().splitlines())
d = set(inst.joinpath("freeze_depois.txt").read_text().splitlines())
print("removidos:", sorted(a - d))
print("novos:", sorted(d - a))
assert a - d == set() and d - a == {"duckdb==1.5.6"}, "o ambiente mudou alem do DuckDB: pare aqui"
print("OK: so o DuckDB entrou")
PY
python -m pip check | tee "$INST/pip_check.txt"
```

- **Esperado:** `OK: so o DuckDB entrou`.
- **`pip check`:** deve responder `No broken requirements found.`

## Bloco 6. Extensão httpfs do DuckDB, com versão e sha256

O DuckDB lê arquivos por HTTPS com uma extensão chamada httpfs, baixada uma vez do site do DuckDB. Este bloco instala a extensão e registra a versão e o sha256 dela.

```bash
python - "$INST" <<'PY'
import duckdb, hashlib, pathlib, sys
inst = pathlib.Path(sys.argv[1])
c = duckdb.connect(); c.execute("INSTALL httpfs"); c.execute("LOAD httpfs")
v, p, o = c.execute("SELECT extension_version, install_path, installed_from FROM duckdb_extensions() "
                    "WHERE extension_name = 'httpfs'").fetchone()
arq = pathlib.Path(p) if p else None
h = hashlib.sha256(arq.read_bytes()).hexdigest() if arq and arq.exists() else "embutida (sem arquivo)"
txt = f"duckdb {duckdb.__version__}\nhttpfs {v}\norigem {o}\narquivo {arq.name if arq else p}\nsha256 {h}\n"
inst.joinpath("httpfs.txt").write_text(txt)
print(txt)
PY
sha256sum "$INST"/wheel/*.whl env/requirements_cd07b_descoberta.lock.txt "$INST"/*.txt > "$INST/SHA256SUMS"
cat "$INST/SHA256SUMS"
```

## Bloco 7. Testes

O self-test da CD07b 1.0.1 mostra que o que já rodava continua igual. O do M1 usa dados sintéticos e não acessa a internet. O `sortear-m2` refaz o sorteio dos 30 tickers do M2 a partir do CD01.

```bash
python scripts/cd07b_coletar_portais.py --self-test 2>&1 | tee "$INST/selftest_cd07b_101.txt" | tail -3
python scripts/cd07b_descobrir_cc.py --self-test 2>&1 | tee "$INST/selftest_m1.txt" | tail -4
python scripts/cd07b_descobrir_cc.py sortear-m2 2>&1 | tee logs/cd07b_m1/sortear_m2.txt
```

- **CD07b 1.0.1:** `SELF-TEST OK`, com o mesmo número de verificações de antes.
- **M1:** `CD01 real: 346 tickers` e depois `SELF-TEST OK: 57 verificacoes`.
- **`sortear-m2`:** a última linha deve ser `sorteio reproduzido: sim; igual a lista usada no M2 em 27/11: sim`.

## Bloco 8. Prévia do M1

A prévia lê só a coleta mais recente do Common Crawl (algumas centenas de arquivos, lidos em parte) e mede quantos bytes chegaram pela rede. Com essa medida, aplica a regra do teto de 40 GB e mostra o que o `--write` faria. Nada é gravado no projeto.

- **Duração:** de alguns minutos a cerca de 1 hora, conforme a internet.
- **Durante a prévia:** feche downloads e streaming. A medida soma todo o tráfego do WSL, então outro download inflaria o número.

```bash
python scripts/cd07b_descobrir_cc.py consultar 2>&1 | tee "logs/cd07b_m1/previa_$(date +%Y%m%d_%H%M).txt"
```

Mande-me a saída inteira. As linhas que importam começam com `coletas candidatas`, `orcamento`, `o --write leria` e `estimativa do --write`.

## Depois (não rode ainda)

```bash
python scripts/cd07b_descobrir_cc.py consultar --write 2>&1 | tee "logs/cd07b_m1/write_$(date +%Y%m%d_%H%M).txt"
```

O `--write` publica em `data/text_corpus/registry/cd07b_m1_cc_v1/`, com manifesto e sha256, e se recusa a sobrescrever uma pasta que já existe.
