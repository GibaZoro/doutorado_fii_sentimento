#!/usr/bin/env bash
# CD07b, fase 2, passo 1 ("ok" em 29/11/2026, 8h56): instala trafilatura 2.4.0 e htmldate 1.11.0 no .venv_gilberto,
# com versao e sha256 fixos (E3b da CD07b v2; proposta PROPOSTA_CD07b_rev120_fase2_v1.md, passo 1).
#
# Uso (no WSL):
#   bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-29/cd07b_fase2_passo1/rodar_passo1_cd07b_fase2.sh"
#   ... rodar_passo1_cd07b_fase2.sh --desfazer     (so se ele pedir: volta o ambiente ao estado de antes)
#
# O que ele faz, na ordem (para no primeiro problema, sem instalar nada antes do passo 7):
#   1. confere os sha256 desta pasta, o Python 3.12 e o estado do ambiente;
#   2. grava o pip freeze de antes;
#   3. roda os self-tests de todos os scripts de scripts/ que tem --self-test (linha de base);
#   4. baixa os 10 arquivos do lock (e o do charset-normalizer 3.5.2, para poder desfazer), com --require-hashes;
#   5. confere o sha256 de cada arquivo com o que o PyPI publica;
#   6. simula a instalacao sem internet e confere que entra exatamente o que esta no lock;
#   7. instala so esses arquivos (--no-index --no-deps --require-hashes);
#   8. grava o freeze de depois, confere a diferenca e roda o pip check;
#   9. roda o teste de fumaca (sem internet);
#  10. roda de novo os self-tests e compara com a linha de base;
#  11. grava os sha256 e copia os logs para o espelho.
#
# O progresso aparece numa barra unica, atualizada no lugar. Os detalhes de cada etapa ficam nos logs.
set -u

PROJ="${CD07B_PROJ:-$HOME/projetos/Doutorado_Gilberto}"   # CD07B_PROJ e CD07B_ESP: so para o teste do roteiro
ESP="${CD07B_ESP:-/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-29/cd07b_fase2_passo1}"
cd "$PROJ" 2>/dev/null || { echo "PARE: pasta do projeto nao encontrada: $PROJ"; exit 1; }
[ -f .venv_gilberto/bin/activate ] || { echo "PARE: .venv_gilberto nao encontrado em $PROJ"; exit 1; }
set +u; source .venv_gilberto/bin/activate; set -u

PY=python
INST=env/instalacoes/2026-11-29_trafilatura
LOCK_NOME=requirements_cd07b_fase2.lock.txt
LOCK_D_NOME=requirements_cd07b_fase2_desfazer.lock.txt
LOCK=env/$LOCK_NOME
LOCK_D=env/$LOCK_D_NOME
FREEZE_2711="$(dirname "$(dirname "$ESP")")/2026-11-27/cd07b_m1_logs/freeze_depois.txt"
TEMPO_MAX_SELFTEST=1800   # segundos por self-test

# ---------------------------------------------------------------- barra de progresso
FEITOS=0; TOTAL=1; T0=$(date +%s)
desenha() {  # desenha <texto> <giro>
  local largura=20 n pct cheio vazio t resto="" txt
  n=$(( FEITOS * largura / TOTAL )); pct=$(( FEITOS * 100 / TOTAL ))
  printf -v cheio '%*s' "$n" ''; printf -v vazio '%*s' $(( largura - n )) ''
  t=$(( $(date +%s) - T0 ))
  if [ "$FEITOS" -gt 0 ] && [ "$FEITOS" -lt "$TOTAL" ]; then
    resto=$(( (t * (TOTAL - FEITOS) / FEITOS + 59) / 60 ))
    if [ "$resto" -lt 1 ]; then resto="  falta <1 min"; else resto="  faltam ~${resto} min"; fi
  fi
  txt=$1; [ "${#txt}" -gt 28 ] && txt="${txt:0:27}~"
  printf '\r[%s%s] %3d%%  %-28s %s %d:%02d%s\033[K' "${cheio// /#}" "${vazio// /.}" "$pct" "$txt" "$2" \
    $(( t / 60 )) $(( t % 60 )) "$resto"
}
etapa() {  # etapa <texto> <log> <comando...>: roda em segundo plano, mantem a barra e devolve o codigo de saida
  local texto=$1 log=$2; shift 2
  "$@" > "$log" 2>&1 < /dev/null &
  local pid=$! i=0 g='|/-\'
  while kill -0 "$pid" 2>/dev/null; do desenha "$texto" "${g:i++%4:1}"; sleep 0.2; done
  wait "$pid"; local rc=$?
  FEITOS=$(( FEITOS + 1 )); desenha "$texto" " "
  return $rc
}
copiar_logs() {
  mkdir -p "$ESP/logs" 2>/dev/null && cp "$INST"/*.txt "$INST"/*.json "$ESP/logs/" 2>/dev/null
  return 0
}
pare() {  # pare <mensagem> [log]
  printf '\n\nPARE: %s\n' "$1"
  if [ -n "${2:-}" ] && [ -f "$2" ]; then echo "--- ultimas linhas de $2 ---"; tail -n 20 "$2"; fi
  echo "Me mande esta tela."
  copiar_logs; exit 1
}

# ---------------------------------------------------------------- etapas (cada uma escreve no proprio log)
conferir_pasta() {
  ( cd "$ESP" && sha256sum -c SHA256SUMS ) || return 1
  "$PY" -V; "$PY" -m pip --version
  "$PY" - "$ESP/$LOCK_NOME" "$LOCK" <<'PY'
import sys, pathlib
from importlib.metadata import version, PackageNotFoundError
assert sys.version_info[:2] == (3, 12), f"esperado Python 3.12, achei {sys.version}"
def v(n):
    try: return version(n)
    except PackageNotFoundError: return None
for n in ("trafilatura", "htmldate"):
    assert v(n) is None, f"{n} {v(n)} ja esta instalado: rode com --desfazer ou me mande esta tela"
cn = v("charset-normalizer")
assert cn == "3.5.2", f"charset-normalizer esperado 3.5.2 (27/11), achei {cn}: o kit para desfazer nao serve"
lk, dest = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
if dest.exists():
    assert dest.read_bytes() == lk.read_bytes(), f"{dest} ja existe com outro conteudo"
print("ambiente ok: Python", sys.version.split()[0], "| charset-normalizer", cn, "| trafilatura e htmldate ausentes")
PY
}
freeze_antes() {
  "$PY" -m pip freeze --all | LC_ALL=C sort > "$INST/freeze_antes.txt" || return 1
  wc -l < "$INST/freeze_antes.txt"
  if [ -f "$FREEZE_2711" ]; then
    echo "diferenca em relacao ao freeze de 27/11 (DuckDB), so para registro:"
    diff <(LC_ALL=C sort "$FREEZE_2711") "$INST/freeze_antes.txt" && echo "nenhuma"
  else
    echo "freeze de 27/11 nao encontrado no espelho; sem comparacao"
  fi
  return 0
}
selftest() {  # selftest <script>: nunca falha; o codigo de saida vai para a ultima linha do log
  timeout "$TEMPO_MAX_SELFTEST" "$PY" "$1" --self-test
  echo "codigo de saida: $?"
  return 0
}
baixar() {
  "$PY" -m pip download --no-deps --only-binary=:all: --require-hashes --timeout 60 --retries 3 \
    -r "$LOCK" -d "$INST/wheel" || return 1
  "$PY" -m pip download --no-deps --only-binary=:all: --require-hashes --timeout 60 --retries 3 \
    -r "$LOCK_D" -d "$INST/wheel_desfazer" || return 1
  ls -l "$INST/wheel" "$INST/wheel_desfazer"
}
conferir_pypi() {
  "$PY" - "$INST" "$LOCK" "$LOCK_D" <<'PY'
import hashlib, json, pathlib, re, sys, time, urllib.request
inst = pathlib.Path(sys.argv[1])
def lock(p):
    return [m.groups() for m in re.finditer(r"^([A-Za-z0-9_.-]+)==(\S+)", pathlib.Path(p).read_text(), re.M)]
linhas, falhas = [], 0
for pasta, lk in (("wheel", sys.argv[2]), ("wheel_desfazer", sys.argv[3])):
    pub = {}
    for nome, ver in lock(lk):
        for tentativa in range(3):
            try:
                meta = json.load(urllib.request.urlopen(f"https://pypi.org/pypi/{nome}/{ver}/json", timeout=60))
                break
            except Exception as e:
                if tentativa == 2: raise
                time.sleep(5)
        for f in meta["urls"]:
            pub[f["filename"]] = (f["digests"]["sha256"], f["upload_time"], f.get("yanked", False))
    arqs = sorted((inst / pasta).glob("*.whl"))
    esperado = len(lock(lk))
    if len(arqs) != esperado:
        print(f"ERRO: {pasta} tem {len(arqs)} arquivos, esperado {esperado}"); falhas += 1
    for a in arqs:
        local = hashlib.sha256(a.read_bytes()).hexdigest()
        p = pub.get(a.name)
        ok = p is not None and p[0] == local and not p[2]
        falhas += not ok
        linhas.append(f"{'ok   ' if ok else 'ERRO '} {pasta}/{a.name}  local {local}  pypi {p[0] if p else '-'}  "
                      f"enviado {p[1] if p else '-'}  yanked {p[2] if p else '-'}")
print("\n".join(linhas))
(inst / "conferencia_pypi.txt").write_text("\n".join(linhas) + "\n")
assert falhas == 0, f"{falhas} arquivo(s) nao conferem com o PyPI"
print(f"OK: {len(linhas)} arquivos conferem com o PyPI")
PY
}
simular() {
  "$PY" -m pip install --dry-run --quiet --report "$INST/simulacao_instalacao.json" --no-index \
    --find-links "$INST/wheel" trafilatura==2.4.0 htmldate==1.11.0 || return 1
  "$PY" - "$INST" "$LOCK" <<'PY'
import json, pathlib, re, sys
from importlib.metadata import version, PackageNotFoundError
inst = pathlib.Path(sys.argv[1])
norm = lambda n: re.sub(r"[-_.]+", "-", n).lower()
lock = {norm(n): v for n, v in re.findall(r"^([A-Za-z0-9_.-]+)==(\S+)", pathlib.Path(sys.argv[2]).read_text(), re.M)}
def inst_v(n):
    try: return version(n)
    except PackageNotFoundError: return None
esperado = {(n, v) for n, v in lock.items() if inst_v(n) != v}
rep = json.loads((inst / "simulacao_instalacao.json").read_text())
simulado = {(norm(i["metadata"]["name"]), i["metadata"]["version"]) for i in rep["install"]}
print("vai instalar:", sorted(simulado))
print("esperado pelo lock:", sorted(esperado))
assert simulado == esperado, f"diferente do lock: sobra {sorted(simulado - esperado)}, falta {sorted(esperado - simulado)}"
print(f"OK: a simulacao instala exatamente os {len(simulado)} pacotes do lock que ainda nao estao no ambiente")
PY
}
instalar() {
  "$PY" -m pip install --no-deps --require-hashes --no-index --find-links "$INST/wheel" -r "$LOCK"
}
conferir_depois() {
  "$PY" -m pip freeze --all | LC_ALL=C sort > "$INST/freeze_depois.txt" || return 1
  diff "$INST/freeze_antes.txt" "$INST/freeze_depois.txt" > "$INST/freeze_diff.txt"
  cat "$INST/freeze_diff.txt"
  "$PY" - "$INST" "$LOCK" <<'PY' || return 1
import pathlib, re, sys
inst = pathlib.Path(sys.argv[1])
norm = lambda l: re.sub(r"[-_.]+", "-", l.split("==")[0]).lower() + "==" + l.split("==", 1)[1] if "==" in l else l
lock = {norm(f"{n}=={v}") for n, v in re.findall(r"^([A-Za-z0-9_.-]+)==(\S+)", pathlib.Path(sys.argv[2]).read_text(), re.M)}
nomes_lock = {l.split("==")[0] for l in lock}
antes = {norm(l) for l in (inst / "freeze_antes.txt").read_text().splitlines() if l.strip()}
depois = {norm(l) for l in (inst / "freeze_depois.txt").read_text().splitlines() if l.strip()}
esperado = {l for l in antes if l.split("==")[0] not in nomes_lock} | lock
print("saiu:", sorted(antes - depois))
print("entrou:", sorted(depois - antes))
assert depois == esperado, f"o ambiente mudou alem do lock: sobra {sorted(depois - esperado)}, falta {sorted(esperado - depois)}"
print("OK: so mudou o que esta no lock")
PY
  "$PY" -m pip check | tee "$INST/pip_check.txt"
  grep -q '^No broken requirements found' "$INST/pip_check.txt"
}
fumaca() {
  cp "$ESP/teste_fumaca_cd07b_fase2.py" "$INST/"
  "$PY" -I "$INST/teste_fumaca_cd07b_fase2.py" "$LOCK"
}
comparar_selftests() {
  "$PY" - "$INST" "${TESTES[@]}" <<'PY'
import pathlib, re, sys
inst, scripts = pathlib.Path(sys.argv[1]), sys.argv[2:]
def ler(fase, s):
    t = (inst / f"selftest_{fase}_{pathlib.Path(s).stem}.txt").read_text(errors="replace")
    rc = re.findall(r"codigo de saida: (\d+)", t)
    n = re.findall(r"(\d+) verifica", t)
    fim = [l.strip() for l in t.splitlines() if l.strip() and not l.startswith("codigo de saida")]
    return (int(rc[-1]) if rc else -1), (n[-1] if n else "-"), (fim[-1] if fim else "")
linhas, piorou, ja_falhava, conferir = [], 0, 0, 0
for s in scripts:
    (ra, na, fa), (rd, nd, fd) = ler("antes", s), ler("depois", s)
    if ra != 0:
        ja_falhava += 1; sit = "ja falhava antes" if rd != 0 else "falhava antes, passa agora"
    elif rd != 0 or na != nd:
        piorou += 1; sit = "PIOROU"
    elif fa != fd:
        conferir += 1; sit = "passa; ultima linha diferente (conferir no log)"
    else:
        sit = "igual"
    linhas.append(f"{pathlib.Path(s).name:45s} antes: codigo {ra}, {na} verif. | depois: codigo {rd}, {nd} verif. | {sit}")
txt = "\n".join(linhas) + (f"\n\nself-tests: {len(scripts)}; iguais antes e depois {len(scripts) - piorou - ja_falhava - conferir}; "
                            f"passam com ultima linha diferente {conferir}; ja falhavam antes {ja_falhava}; pioraram {piorou}\n")
(inst / "selftests_comparacao.txt").write_text(txt); print(txt)
assert piorou == 0, f"{piorou} self-test(s) pioraram depois da instalacao"
PY
}
fechar() {
  ( cd "$INST" && sha256sum wheel/*.whl wheel_desfazer/*.whl ./*.txt ./*.json ./*.py > ../sha256_tmp_passo1 \
      && mv ../sha256_tmp_passo1 SHA256SUMS ) || return 1
  ( cd "$INST" && sha256sum ./*.txt ./*.json > ../sha256_tmp_passo1 && mv ../sha256_tmp_passo1 SHA256SUMS_logs ) || return 1
  date -Iseconds > "$INST/CONCLUIDO"
  copiar_logs
  cp "$INST/SHA256SUMS_logs" "$INST/SHA256SUMS" "$ESP/logs/" || return 1
  ( cd "$ESP/logs" && sha256sum -c SHA256SUMS_logs )
}

# ---------------------------------------------------------------- desfazer
if [ "${1:-}" = "--desfazer" ]; then
  [ -f "$INST/freeze_antes.txt" ] || { echo "PARE: nao achei $INST/freeze_antes.txt; nada a desfazer"; exit 1; }
  [ -d "$INST/wheel_desfazer" ] || { echo "PARE: nao achei $INST/wheel_desfazer"; exit 1; }
  TOTAL=3
  echo "Desfazendo o passo 1 (volta o .venv_gilberto ao freeze de antes)"
  desfazer() {
    "$PY" -m pip freeze --all | LC_ALL=C sort > "$INST/freeze_antes_de_desfazer.txt"
    local novos
    novos=$("$PY" - "$INST" <<'PY'
import pathlib, sys
inst = pathlib.Path(sys.argv[1])
nome = lambda l: l.split("==")[0].lower()
antes = {nome(l) for l in (inst / "freeze_antes.txt").read_text().split() if l}
agora = {nome(l) for l in (inst / "freeze_antes_de_desfazer.txt").read_text().split() if l}
print(" ".join(sorted(agora - antes)))
PY
)
    echo "remover: $novos"
    [ -n "$novos" ] && { "$PY" -m pip uninstall -y $novos || return 1; }
    "$PY" -m pip install --no-deps --require-hashes --no-index --find-links "$INST/wheel_desfazer" -r "$LOCK_D"
  }
  etapa "remover pacotes novos" "$INST/desfazer.txt" desfazer || pare "o desfazer falhou" "$INST/desfazer.txt"
  conferir_desfeito() {
    "$PY" -m pip freeze --all | LC_ALL=C sort > "$INST/freeze_desfeito.txt"
    diff "$INST/freeze_antes.txt" "$INST/freeze_desfeito.txt" && echo "OK: igual ao freeze de antes"
  }
  etapa "conferir freeze" "$INST/desfazer_conferencia.txt" conferir_desfeito \
    || pare "o ambiente nao voltou exatamente ao freeze de antes" "$INST/desfazer_conferencia.txt"
  etapa "pip check" "$INST/desfazer_pip_check.txt" "$PY" -m pip check || pare "pip check falhou" "$INST/desfazer_pip_check.txt"
  copiar_logs
  GUARDA="${INST}_desfeita_$(date +%Y%m%d_%H%M%S)"
  mv "$INST" "$GUARDA"    # guarda os logs; uma nova instalacao comeca do zero
  printf '\n\nDESFEITO: o .venv_gilberto voltou ao freeze de antes (%s/freeze_antes.txt).\n' "$GUARDA"
  exit 0
fi

# ---------------------------------------------------------------- instalar
if [ -f "$INST/CONCLUIDO" ]; then
  echo "O passo 1 ja foi concluido em $(cat "$INST/CONCLUIDO")."
  echo "Resumo em $INST/selftests_comparacao.txt e no espelho ($ESP/logs)."
  exit 0
fi
if ! "$PY" -c 'import importlib.util as u, sys; sys.exit(any(u.find_spec(m) for m in ("trafilatura", "htmldate")))'; then
  echo "PARE: trafilatura ou htmldate ja estao no .venv_gilberto, mas o passo 1 nao foi concluido."
  [ -f "$INST/freeze_antes.txt" ] && echo "Rode o mesmo comando com --desfazer e depois rode de novo sem ele."
  echo "Me mande esta tela."; exit 1
fi
if [ -d "$INST" ]; then   # tentativa anterior que parou antes de instalar: guarda os logs, nao apaga nada
  mv "$INST" "${INST}_tentativa_$(date +%Y%m%d_%H%M%S)"
fi
mkdir -p "$INST/wheel" "$INST/wheel_desfazer" || { echo "PARE: nao consegui criar $INST"; exit 1; }

mapfile -t TESTES < <(grep -l -- '--self-test' scripts/*.py 2>/dev/null | LC_ALL=C sort)
N=${#TESTES[@]}
TOTAL=$(( 9 + 2 * N ))
echo "CD07b fase 2, passo 1: instalacao de trafilatura 2.4.0 e htmldate 1.11.0 ($N self-tests, rodados antes e depois)"
echo "Logs em $INST"

etapa "conferir pasta e ambiente" "$INST/conferencia_inicial.txt" conferir_pasta \
  || pare "a conferencia inicial falhou (nada foi instalado)" "$INST/conferencia_inicial.txt"
cp "$ESP/$LOCK_NOME" "$LOCK"; cp "$ESP/$LOCK_D_NOME" "$LOCK_D"
etapa "pip freeze de antes" "$INST/freeze_antes_log.txt" freeze_antes \
  || pare "pip freeze falhou" "$INST/freeze_antes_log.txt"
for s in "${TESTES[@]}"; do
  etapa "self-test antes: $(basename "$s" .py)" "$INST/selftest_antes_$(basename "$s" .py).txt" selftest "$s"
done
etapa "baixar os arquivos do lock" "$INST/download.txt" baixar \
  || pare "o download falhou ou um sha256 nao conferiu com o lock (nada foi instalado)" "$INST/download.txt"
etapa "conferir sha256 com o PyPI" "$INST/conferencia_pypi_log.txt" conferir_pypi \
  || pare "um arquivo nao confere com o PyPI (nada foi instalado)" "$INST/conferencia_pypi_log.txt"
etapa "simular a instalacao" "$INST/simulacao.txt" simular \
  || pare "a simulacao nao bate com o lock (nada foi instalado)" "$INST/simulacao.txt"
etapa "instalar" "$INST/instalacao.txt" instalar \
  || pare "a instalacao falhou; rode de novo com --desfazer" "$INST/instalacao.txt"
etapa "freeze de depois e pip check" "$INST/conferencia_depois.txt" conferir_depois \
  || pare "o ambiente mudou alem do lock ou o pip check falhou; rode com --desfazer" "$INST/conferencia_depois.txt"
etapa "teste de fumaca" "$INST/teste_fumaca.txt" fumaca \
  || pare "o teste de fumaca falhou; rode com --desfazer" "$INST/teste_fumaca.txt"
for s in "${TESTES[@]}"; do
  etapa "self-test depois: $(basename "$s" .py)" "$INST/selftest_depois_$(basename "$s" .py).txt" selftest "$s"
done
comparar_selftests > "$INST/selftests_comparacao_log.txt" 2>&1 \
  || pare "algum self-test piorou depois da instalacao; rode com --desfazer" "$INST/selftests_comparacao_log.txt"
etapa "sha256 e copia para o espelho" "$INST/fechamento.log" fechar \
  || pare "a copia para o espelho falhou (a instalacao esta ok)" "$INST/fechamento.log"

printf '\n\nPASSO 1 OK\n'
grep -E '^(saiu|entrou):' "$INST/conferencia_depois.txt"
echo "pip check: $(head -1 "$INST/pip_check.txt")"
tail -1 "$INST/teste_fumaca.txt"
tail -1 "$INST/selftests_comparacao.txt"
echo "Logs: $INST e $ESP/logs"
