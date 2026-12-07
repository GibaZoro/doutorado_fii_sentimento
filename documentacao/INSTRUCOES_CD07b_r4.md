# CD07b-A, diagnóstico r4 dos 117 portais candidatos: execução no WSL

Proposta aprovada em 27/11/2026, 14h43 ("ok"): `PROPOSTA_CD07b_A_ampliacao_candidatos_v1_1.md`, seções 4, 5 e 9 (passo 5 da seção 11).

O que você vai fazer, na ordem:
1. copiar o script e a triagem e conferir os sha256 (bloco 1);
2. rodar o self-test (bloco 2);
3. conferir que o contato do coletor está preenchido (bloco 3);
4. rodar a prévia em 3 sites (bloco 4) e me mandar a saída.

O `--write` (os 117 sites) só depois que eu olhar a prévia.

- **Pacote novo:** nenhum. O script usa o que já está no `.venv_gilberto` e importa o coletor da CD07b 1.0.1 (`scripts/cd07b_coletar_portais.py`), com o sha256 conferido. Por isso a identificação, o respeito ao robots.txt e o ritmo são os mesmos da coleta da fase 1.
- **Se der erro:** se algum bloco parar com `AssertionError` ou com a palavra `ERRO`, pare ali e me mande a saída.

---

## Bloco 1. Copiar e conferir

```bash
cd ~/projetos/Doutorado_Gilberto
source .venv_gilberto/bin/activate
ESP="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-27"
mkdir -p documentacao/cd07b_A_triagem logs/cd07b_r4
( cd "$ESP/cd07b_A_diag_r4" && sha256sum -c SHA256SUMS )
( cd "$ESP/cd07b_A_triagem" && sha256sum -c SHA256SUMS )
cp "$ESP/cd07b_A_diag_r4/diag_candidatos_cd07b_r4.py" scripts/
cp "$ESP/cd07b_A_diag_r4/INSTRUCOES_CD07b_r4.md" documentacao/
cp "$ESP/cd07b_A_triagem/"* documentacao/cd07b_A_triagem/
sha256sum scripts/diag_candidatos_cd07b_r4.py scripts/cd07b_coletar_portais.py documentacao/cd07b_A_triagem/triagem_cd07b_a.csv
```

- **`sha256sum -c`:** todas as linhas terminam em `OK`.
- **As três últimas linhas devem começar com:**
  - script r4: `34666047d71976b0958f80c95633016dcf35db46839f6fe76075f4935fb28e64`
  - coletor da CD07b 1.0.1: `ac9d05b6f85bd0d8cfe9b7a79c49b57668ef2ce80c5260844337512c585e6115`
  - triagem: `8286286adbf4516aed0d25c684f67b83788cd0a029addff5707949a426a9deda`

## Bloco 2. Self-test (não acessa a internet)

Simula oito sites: um WordPress com API, um sem API com sitemap grande e Crawl-delay, um que bloqueia o coletor no robots.txt, um com robots.txt 403, um que republica o FNET, um domínio antigo que redireciona, um fora do ar e um subdomínio sem nada. Depois confere a triagem e o CD01 reais.

```bash
python scripts/diag_candidatos_cd07b_r4.py --self-test 2>&1 | tee logs/cd07b_r4/selftest.txt | tail -3
```

- **Esperado:**
  - `triagem real: 117 hosts ao diagnostico; sha256 confere; 108 grupos`
  - `CD01 real: 346 tickers`
  - `SELF-TEST OK: 85 verificacoes`

## Bloco 3. Contato do coletor

O script lê o e-mail do `config/cd07b_fontes.yaml`, o mesmo da coleta de 26/11. Este bloco só diz se ele está preenchido, sem mostrar o e-mail.

```bash
python - <<'PY'
import re, yaml
c = str((yaml.safe_load(open("config/cd07b_fontes.yaml", encoding="utf-8")) or {}).get("contato") or "")
print("contato:", "preenchido" if re.match(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$", c) else "VAZIO - preencha como em 26/11")
PY
```

- **Esperado:** `contato: preenchido`.

## Bloco 4. Prévia em 3 sites

A prévia roda o diagnóstico completo em 3 sites e não grava nada no projeto. Os sites são einvestidor.estadao.com.br (WordPress), investidor10.com.br (provavelmente sem WordPress) e exame.abril.com.br (domínio antigo).

- **Duração:** cerca de 5 minutos. Os 3 sites rodam em paralelo, com pelo menos 6 s entre dois pedidos ao mesmo site.

```bash
python scripts/diag_candidatos_cd07b_r4.py diagnosticar 2>&1 | tee "logs/cd07b_r4/previa_$(date +%Y%m%d_%H%M).txt"
```

Mande-me a saída inteira. As linhas que importam:
- as que começam com `[1/3]`, `[2/3]`, `[3/3]` e `[antigo]`;
- a de `estimativa do --write`.

## Depois (não rode ainda)

O `--write` roda os 117 sites. A estimativa é de cerca de 1 hora; a prévia mostra o número certo. Ele publica em `diagnosticos/cd07b_r4_v1/`, com manifesto e sha256, e se recusa a sobrescrever. Essa pasta fica fora de `data/`, porque o diagnóstico não faz parte do dataset.

```bash
python scripts/diag_candidatos_cd07b_r4.py diagnosticar --write 2>&1 | tee "logs/cd07b_r4/write_$(date +%Y%m%d_%H%M).txt"
```

Em seguida, a cópia para o espelho. Vão só as tabelas, o resumo, o manifesto e o log. O WARC fica no WSL, porque os pedidos gravados nele levam o e-mail do contato.

```bash
DEST="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/$(date +%F)/cd07b_r4_v1"
mkdir -p "$DEST"
cp diagnosticos/cd07b_r4_v1/*.csv diagnosticos/cd07b_r4_v1/*.txt diagnosticos/cd07b_r4_v1/*.json "$DEST"/
cp logs/cd07b_r4/write_*.txt logs/cd07b_r4/previa_*.txt logs/cd07b_r4/selftest.txt "$DEST"/
python - "$DEST" <<'PY'
import hashlib, json, pathlib, sys
d = pathlib.Path(sys.argv[1])
man = json.loads((d / "cd07b_r4_manifesto.json").read_text(encoding="utf-8"))["outputs_sha256"]
copiados = [k for k in man if "/" not in k]
ruins = [k for k in copiados if hashlib.sha256((d / k).read_bytes()).hexdigest() != man[k]]
print(f"{len(copiados)} arquivos copiados;", "todos conferem" if not ruins else f"DIVERGEM: {ruins}")
PY
```
