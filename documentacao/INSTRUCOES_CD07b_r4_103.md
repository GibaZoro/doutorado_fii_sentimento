# CD07b-A, diagnóstico r4, revisão 1.0.3: instalação e nova prévia no WSL

Revisão 1.0.3 aprovada em 27/11/2026, 18h24 ("ok"). Corrige o que a prévia da 1.0.2 mostrou:
- **R9:** no sitemap, só conta o endereço de notícia com sinal editorial: um trecho como `/noticias/` ou `/artigos/`, uma data no endereço, ou o arquivo do sitemap ser de notícias ou posts. A contagem mais larga continua na tabela;
- **R10:** os endereços de exemplo de cada site são sorteados, com semente fixa, e não são os primeiros;
- **R11:** o C2 também dá "sim" quando as notícias de FII vêm da API ou do sitemap e pelo menos 2 das 3 páginas abertas abrem sem login nem paywall;
- **R12:** no WordPress, os tipos de post com nome de notícia são consultados primeiro, e os web stories ficam de fora.

O que você vai fazer, na ordem:
1. conferir e testar a 1.0.3 antes de instalar (bloco 1);
2. instalar, guardando a 1.0.2 em `archive/` (bloco 2);
3. rodar a nova prévia nos mesmos 4 sites (bloco 3).

**Se der erro:** se algum bloco parar com `AssertionError`, `ERRO` ou `FAILED`, pare ali e me mande a saída.

---

## Bloco 1. Conferir e testar antes de instalar

```bash
cd ~/projetos/Doutorado_Gilberto
source .venv_gilberto/bin/activate
ESP="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-27/cd07b_A_diag_r4_103"
( cd "$ESP" && sha256sum -c SHA256SUMS )
python "$ESP/diag_candidatos_cd07b_r4.py" --coletor scripts/cd07b_coletar_portais.py --self-test 2>&1 | tee logs/cd07b_r4/selftest_103.txt | tail -3
```

- **`sha256sum -c`:** as duas linhas terminam em `OK`.
- **Self-test:**
  - `triagem real: 117 hosts ao diagnostico; sha256 confere; 108 grupos`
  - `CD01 real: 346 tickers`
  - `SELF-TEST OK: 109 verificacoes`

## Bloco 2. Instalar (só se o bloco 1 terminou em `SELF-TEST OK`)

O bloco confere que o script instalado é a 1.0.2 antes de copiar a 1.0.3. A 1.0.2 vai para `archive/`.

```bash
ESP="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-27/cd07b_A_diag_r4_103"
ARQ=archive/CD07bA_R4_R102_20261127
echo "e58504c44c5ccbe20cc522fb1b3d5f60f0671a70e7d1b04c3eab5276311b8328  scripts/diag_candidatos_cd07b_r4.py" | sha256sum -c - \
  && mkdir -p "$ARQ" && mv scripts/diag_candidatos_cd07b_r4.py "$ARQ/" \
  && cp "$ESP/diag_candidatos_cd07b_r4.py" scripts/ && cp "$ESP/INSTRUCOES_CD07b_r4_103.md" documentacao/ \
  && sha256sum scripts/diag_candidatos_cd07b_r4.py "$ARQ/diag_candidatos_cd07b_r4.py"
```

- **Primeira linha:** `scripts/diag_candidatos_cd07b_r4.py: OK`.
- **As duas últimas linhas devem começar com:**
  - script novo (1.0.3): `35e5cd3b020007734ab8946ceacc3a98f06b87b1713280973177dbdca5758e46`
  - script guardado em `archive/` (1.0.2): `e58504c44c5ccbe20cc522fb1b3d5f60f0671a70e7d1b04c3eab5276311b8328`

## Bloco 3. Nova prévia nos mesmos 4 sites

A prévia não grava nada no projeto, só o log, e leva de 5 a 10 minutos. A última linha copia o log para o espelho, para eu ler direto de lá.

```bash
python scripts/diag_candidatos_cd07b_r4.py diagnosticar 2>&1 | tee "logs/cd07b_r4/previa103_$(date +%Y%m%d_%H%M).txt"
cp logs/cd07b_r4/previa103_*.txt logs/cd07b_r4/selftest_103.txt "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-27/cd07b_A_diag_r4_103/"
```

Quando terminar, me avise. Se preferir, cole a saída aqui.

## Depois (não rode ainda)

O `--write` com os 117 sites só depois que eu olhar esta prévia. O comando e a cópia para o espelho são os mesmos das instruções da 1.0.0 (`INSTRUCOES_CD07b_r4.md`, seção "Depois").
