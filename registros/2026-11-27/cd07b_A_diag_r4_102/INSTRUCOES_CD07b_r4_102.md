# CD07b-A, diagnóstico r4, revisão 1.0.2: instalação e nova prévia no WSL

Revisão 1.0.2 aprovada em 27/11/2026, 18h11 ("ok"). Corrige o que a prévia da 1.0.1 mostrou:
- **R5:** um domínio antigo só tem o histórico no domínio atual se o destino mantém o mesmo artigo. Redirecionar para uma página geral, como no sunoresearch.com.br, conta como "não";
- **R6:** no WordPress, o script consulta todos os tipos de post públicos. Em cada um, pega o total de posts na janela e lê uma amostra de 3 páginas de 100 posts (início, meio e fim). Com isso estima as notícias de FII. A contagem por tag ou categoria é ajustada pela fração de notícias, como no fiis.com.br, onde a categoria só tem fichas de fundo;
- **R7:** links de menu, cabeçalho, rodapé e barra lateral não contam como notícia da seção;
- **R8:** tabela nova com até 30 endereços contados de cada site. A prévia passa a mostrar os sitemaps declarados, o resultado de cada arquivo do sitemap e exemplos de endereços contados e não contados.

O que você vai fazer, na ordem:
1. conferir e testar a 1.0.2 antes de instalar (bloco 1);
2. instalar, guardando a 1.0.1 em `archive/` (bloco 2);
3. rodar a nova prévia nos mesmos 4 sites (bloco 3).

**Se der erro:** se algum bloco parar com `AssertionError`, `ERRO` ou `FAILED`, pare ali e me mande a saída.

---

## Bloco 1. Conferir e testar antes de instalar

```bash
cd ~/projetos/Doutorado_Gilberto
source .venv_gilberto/bin/activate
ESP="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-27/cd07b_A_diag_r4_102"
( cd "$ESP" && sha256sum -c SHA256SUMS )
python "$ESP/diag_candidatos_cd07b_r4.py" --coletor scripts/cd07b_coletar_portais.py --self-test 2>&1 | tee logs/cd07b_r4/selftest_102.txt | tail -3
```

- **`sha256sum -c`:** as duas linhas terminam em `OK`.
- **Self-test:**
  - `triagem real: 117 hosts ao diagnostico; sha256 confere; 108 grupos`
  - `CD01 real: 346 tickers`
  - `SELF-TEST OK: 103 verificacoes`

## Bloco 2. Instalar (só se o bloco 1 terminou em `SELF-TEST OK`)

O bloco confere que o script instalado é a 1.0.1 e só então copia a 1.0.2. A 1.0.1 vai para `archive/`.

```bash
ESP="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-27/cd07b_A_diag_r4_102"
ARQ=archive/CD07bA_R4_R101_20261127
echo "179d74a1d9600542cc5376b0bea5eda78e232ea0c9c336e394b1bfaad647a3f8  scripts/diag_candidatos_cd07b_r4.py" | sha256sum -c - \
  && mkdir -p "$ARQ" && mv scripts/diag_candidatos_cd07b_r4.py "$ARQ/" \
  && cp "$ESP/diag_candidatos_cd07b_r4.py" scripts/ && cp "$ESP/INSTRUCOES_CD07b_r4_102.md" documentacao/ \
  && sha256sum scripts/diag_candidatos_cd07b_r4.py "$ARQ/diag_candidatos_cd07b_r4.py"
```

- **Primeira linha:** `scripts/diag_candidatos_cd07b_r4.py: OK`.
- **As duas últimas linhas devem começar com:**
  - script novo (1.0.2): `e58504c44c5ccbe20cc522fb1b3d5f60f0671a70e7d1b04c3eab5276311b8328`
  - script guardado em `archive/` (1.0.1): `179d74a1d9600542cc5376b0bea5eda78e232ea0c9c336e394b1bfaad647a3f8`

## Bloco 3. Nova prévia nos mesmos 4 sites

A prévia não grava nada no projeto, só o log, e leva de 5 a 10 minutos. A última linha copia o log para o espelho, para eu ler direto de lá.

```bash
python scripts/diag_candidatos_cd07b_r4.py diagnosticar 2>&1 | tee "logs/cd07b_r4/previa102_$(date +%Y%m%d_%H%M).txt"
cp logs/cd07b_r4/previa102_*.txt logs/cd07b_r4/selftest_102.txt "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-27/cd07b_A_diag_r4_102/"
```

Quando terminar, me avise. Se preferir, cole a saída aqui.

## Depois (não rode ainda)

O `--write` com os 117 sites só depois que eu olhar esta prévia. O comando e a cópia para o espelho são os mesmos das instruções da 1.0.0 (`INSTRUCOES_CD07b_r4.md`, seção "Depois").
