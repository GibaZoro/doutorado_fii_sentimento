# CD07b-A, diagnóstico r4, revisão 1.0.1: instalação e nova prévia no WSL

Revisão 1.0.1 aprovada em 27/11/2026, 17h55 ("ok"). Corrige o que a prévia da 1.0.0 mostrou:
- **R1:** no sitemap, só contam como item de FII os endereços com cara de notícia, pela regra da fase 1. Páginas de dados por ticker, como `/fiis/mxrf11/`, deixam de contar;
- **R2:** na escolha da seção de FII, endereços editoriais vêm antes de listas de fundos;
- **R3:** falha de rede passa a se chamar `host_inacessivel`;
- **R4:** a prévia mostra os detalhes de cada site e roda em 4 sites: investidor10.com.br, fiis.com.br, valor.globo.com e sunoresearch.com.br.

O que você vai fazer, na ordem:
1. conferir e testar a 1.0.1 antes de instalar (bloco 1);
2. instalar, guardando a 1.0.0 em `archive/` (bloco 2);
3. rodar a nova prévia e me mandar a saída (bloco 3).

**Se der erro:** se algum bloco parar com `AssertionError`, `ERRO` ou `FAILED`, pare ali e me mande a saída.

---

## Bloco 1. Conferir e testar antes de instalar

O self-test roda a partir da pasta do espelho, usando o coletor que já está em `scripts/`. Nada é copiado ainda.

```bash
cd ~/projetos/Doutorado_Gilberto
source .venv_gilberto/bin/activate
ESP="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-27/cd07b_A_diag_r4_101"
( cd "$ESP" && sha256sum -c SHA256SUMS )
python "$ESP/diag_candidatos_cd07b_r4.py" --coletor scripts/cd07b_coletar_portais.py --self-test 2>&1 | tee logs/cd07b_r4/selftest_101.txt | tail -3
```

- **`sha256sum -c`:** as duas linhas terminam em `OK`.
- **Self-test:**
  - `triagem real: 117 hosts ao diagnostico; sha256 confere; 108 grupos`
  - `CD01 real: 346 tickers`
  - `SELF-TEST OK: 90 verificacoes`

## Bloco 2. Instalar (só se o bloco 1 terminou em `SELF-TEST OK`)

Antes de copiar, o bloco confere que o script instalado é a 1.0.0. A 1.0.0 vai para `archive/` e não é apagada.

```bash
ESP="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-27/cd07b_A_diag_r4_101"
ARQ=archive/CD07bA_R4_R100_20261127
echo "34666047d71976b0958f80c95633016dcf35db46839f6fe76075f4935fb28e64  scripts/diag_candidatos_cd07b_r4.py" | sha256sum -c - \
  && mkdir -p "$ARQ" && mv scripts/diag_candidatos_cd07b_r4.py "$ARQ/" \
  && cp "$ESP/diag_candidatos_cd07b_r4.py" scripts/ && cp "$ESP/INSTRUCOES_CD07b_r4_101.md" documentacao/ \
  && sha256sum scripts/diag_candidatos_cd07b_r4.py "$ARQ/diag_candidatos_cd07b_r4.py"
```

- **Primeira linha:** `scripts/diag_candidatos_cd07b_r4.py: OK`.
- **As duas últimas linhas devem começar com:**
  - script novo (1.0.1): `179d74a1d9600542cc5376b0bea5eda78e232ea0c9c336e394b1bfaad647a3f8`
  - script guardado em `archive/` (1.0.0): `34666047d71976b0958f80c95633016dcf35db46839f6fe76075f4935fb28e64`

## Bloco 3. Nova prévia em 4 sites

A prévia não grava nada no projeto, só o log.

- **Duração:** cerca de 5 a 10 minutos. Os 4 sites rodam em paralelo, com pelo menos 6 s entre pedidos ao mesmo site.
- **Saída:** mais longa que a da 1.0.0, porque agora tem a parte `DETALHES POR HOST`.

A última linha copia o log para o espelho, para eu ler direto de lá.

```bash
python scripts/diag_candidatos_cd07b_r4.py diagnosticar 2>&1 | tee "logs/cd07b_r4/previa101_$(date +%Y%m%d_%H%M).txt"
cp logs/cd07b_r4/previa101_*.txt logs/cd07b_r4/selftest_101.txt "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-27/cd07b_A_diag_r4_101/"
```

Quando terminar, me avise. Se preferir, cole a saída aqui.

## Depois (não rode ainda)

O `--write` com os 117 sites só depois que eu olhar a nova prévia. O comando e a cópia para o espelho são os mesmos das instruções da 1.0.0 (`INSTRUCOES_CD07b_r4.md`, seção "Depois").
