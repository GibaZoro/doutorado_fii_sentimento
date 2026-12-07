# CD07b, proposta M1: limpeza dos textos (cd07b_textos_v2) e V-N6b

Aprovada com "ok" em 30/11/2026, 12h39 (M1a, M2a, M3a e M4a).

## O que vem nesta pasta

- `cd07b_limpar_textos.py` 1.0.0: lê a `cd07b_textos_v1` e o WARC e publica a `cd07b_textos_v2`:
  - M1a: regras de recorte nas 5 fontes;
  - M2a: molde nas 26 fontes;
  - M3a: título pelo H1;
  - M4a: marca de vídeo.
- `cd07b_vn6.py` 1.1.0: a V-N6b, com 60 páginas principais, 5 extras por fonte com regra e 10 extras do molde. A 1.0.0 vai para `archive/CD07b_VN6_R100_20261130/`.
- `rodar_cd07b_m1.sh`: o roteiro.
- `diff_vn6_100_110.txt`: o que mudou na V-N6.
- `testes/`:
  - self-tests: 86 e 47 verificações;
  - mutações: 21 de 21 e 11 de 11 pegas;
  - ensaio do roteiro: 21 de 21.

## Comandos (no WSL, um de cada vez)

```bash
R="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-30/cd07b_m1_v100/rodar_cd07b_m1.sh"
bash "$R" instalar
bash "$R" limpar
```

**O `limpar` funciona assim:**
- primeiro faz a prévia, com a barra, sem gravar nada;
- depois mostra a tabela por fonte e a V-E2;
- só grava com SIM;
- a gravação refaz tudo e leva o mesmo tempo da prévia;
- se o CD04 estiver rodando, a limpeza usa 6 processos;
- Ctrl+C interrompe a limpeza sem gravar nada.

**Depois do `limpar`:**

```bash
bash "$R" sortear
bash "$R" avaliar
```

- O `sortear` abre a página da V-N6b.
- Quando terminar a conferência, clique em "Baixar respostas (CSV)" e rode o `avaliar`.

## D2

O texto das notícias fica só no WSL:
- o parquet;
- a lista das linhas de molde (`cd07b_molde_linhas_COM_TEXTO.csv`);
- a página da conferência;
- as observações.

O espelho recebe só tabelas sem texto.
