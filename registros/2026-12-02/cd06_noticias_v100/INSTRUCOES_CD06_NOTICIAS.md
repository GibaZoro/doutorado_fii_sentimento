# CD06: frases de notícia e pacote do colega (B)

- **Data:** 02/12/2026.
- **Base:** proposta `claude/proposta_cd06_revisao_pacote_b_v1.md`, com os seguintes "ok":
  - B1 (18h04);
  - diretrizes v2 (18h08);
  - N1a e N3a (18h30).
- **Script novo:** `cd06_noticias.py` 1.0.0. A página usa o `gerar_html_cd06_v2.py` 1.0.0 e o `modelo_cd06_v2.html`, os mesmos da página do kit de 500 (mesmo sha256).

## O que o script faz

- **População (N1a):** o escopo principal da v5, dentro da janela, com data, sem as 182 páginas dos grupos candidatos da S5.
- **Frase (N2):** a segmentação e a regra de narrativa do CD05 2.1.0. O script do CD05 instalado é conferido pelo sha256.
- **Elegível (N3a):** frase narrativa que cita o código de um dos 346 FIIs da `cd03_v2`.
- **Sorteio (N4 e N5):**
  - 250 notícias para você (A), uma frase por notícia, com estratos por fonte;
  - 50 delas também para B;
  - frase repetida ou igual a uma do FNET leva à troca da notícia;
  - os pesos ficam na chave.
- **Kit de B:** as 150 frases do FNET do sorteio de 14/11 e as 50 notícias, misturadas em ordem sorteada.

## Comandos (raiz do projeto, no WSL; não usa a rede)

```bash
cd ~/projetos/Doutorado_Gilberto
N="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-02/cd06_noticias_v100"
bash "$N/rodar_cd06_noticias.sh" instalar
bash "$N/rodar_cd06_noticias.sh" sortear
bash "$N/rodar_cd06_noticias.sh" pagina_B
```

- **`instalar`:**
  - confere os sha256 da pasta;
  - roda o self-test com o CD05 instalado;
  - instala `scripts/cd06_noticias.py`. O gerador e o modelo da página v2 só são instalados se faltarem; se já estiverem, são conferidos.
- **`sortear`:**
  - faz a prévia, com o resumo por fonte e sem texto, e pede SIM;
  - grava em `data/text_corpus/registry/cd06_v2_noticias/`;
  - copia para o espelho (`registros/2026-12-02/cd06_noticias/`) **só** as tabelas sem texto.
- **`pagina_B`:**
  - faz a prévia, pede SIM e grava `rotulagem_concordancia_B_v2.html` em `data/text_corpus/registry/cd06_v2_pagina_concordancia_B/`;
  - abre essa pasta no Windows.
  - **A página tem texto de notícia: não vai para o espelho.** Envie o arquivo direto ao colega, como na calibração.

## Para o colega (B)

1. Abrir `rotulagem_concordancia_B_v2.html` no navegador (Chrome ou Edge). As diretrizes v2 abrem na primeira vez e depois pelo botão "Diretrizes".
2. Rotular as 200 frases. O progresso fica salvo no navegador daquele computador.
3. No fim, clicar em "Baixar CSV rotulado" e devolver o `cd06_concordancia_B_v2_rotulado.csv`.

## Ficam só no WSL

- `kit_noticias_A.csv` e `kit_concordancia_B.csv` (têm texto);
- `cd06_noticias_chave.csv` e `cd06_concordancia_B_chave.csv` (ligam cada item à notícia; mantêm o cegamento até o fim da rotulagem).

## Testes (`testes/`)

| Teste | Resultado |
|---|---|
| self-test | 29 de 29 |
| ensaio do roteiro num projeto falso | 17 de 17 |
| mutações no script e no roteiro | ver `mutacoes_noticias.txt` |
| página de B no Chromium (10 itens sintéticos, FORA_DO_TEMA pelo teclado) | sem erro de JavaScript |
