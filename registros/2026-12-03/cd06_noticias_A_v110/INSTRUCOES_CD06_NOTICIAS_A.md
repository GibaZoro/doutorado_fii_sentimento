# CD06: página das 250 frases de notícia do anotador A (diretrizes v2)

**O que é:** a página para você (A) rotular as 250 frases de notícia sorteadas em 02/12 (`kit_noticias_A.csv`, da `cd06_v2_noticias`). É a sua parte de notícias do padrão-ouro, pela proposta de revisão do CD06: B1, diretrizes v2, N1a, N3a, N2, N4 e N5 aprovados em 02/12.

**Ordem combinada (02/12, 18h05):** primeiro os 500 do FNET, depois as notícias. Pode gerar a página agora, mas rotule as notícias **depois** de terminar os 500 do FNET. Isso fica registrado para o artigo.

## O que muda

- **`gerar_html_cd06_v2.py` 1.1.0:** só acrescenta o kit `noticias_A`.
  - O título da página fica "frases de notícia · anotador A", e o CSV baixado é `cd06_noticias_A_v2_rotulado.csv`.
  - O progresso no navegador fica numa chave própria e não se mistura com a página dos 500 do FNET.
  - As páginas dos outros kits saem iguais às do 1.0.0, byte a byte (conferido em 4 kits).
- **Não mudam:** o modelo `modelo_cd06_v2.html` (d228037ce99b…), as diretrizes v2 (a1e400b6daa2…), as perguntas Q1 a Q5 e o FORA_DO_TEMA.
- **A página só baixa o CSV com as 250 completas,** como a do FNET. O CSV parcial (PG1) continua pendente.

## Testes feitos antes da entrega

- **self-test do gerador:** 32 de 32 (eram 28);
- **igualdade 1.0.0 × 1.1.0:** 4 de 4 kits antigos com página idêntica;
- **página no Chromium:**
  - o CSV baixado tem o nome certo e a coluna `kit` = `noticias_A`;
  - a chave do navegador é própria, e a página do FNET não foi afetada;
  - o progresso continua depois de recarregar;
  - sem erro de JavaScript;
- **ensaio do roteiro num projeto falso:** 18 de 18;
- **erros plantados:** 16 de 16 pegos.

## Passo 1: instalar

```bash
cd ~/projetos/Doutorado_Gilberto
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-03/cd06_noticias_A_v110/rodar_cd06_noticias_A.sh" instalar
```

Tem de aparecer `gerador 1.0.0 guardado em archive/CD06_GERADOR_V2_R100_...` e `INSTALACAO OK`.

## Passo 2: gerar a página

```bash
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-03/cd06_noticias_A_v110/rodar_cd06_noticias_A.sh" pagina_A
```

A prévia confere o kit com o manifesto do sorteio e as diretrizes com o `SHA256SUMS`. Com SIM, a página é gravada em `data/text_corpus/registry/cd06_v2_pagina_noticias_A/` e abre no navegador.

Para reabrir:

```bash
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-03/cd06_noticias_A_v110/rodar_cd06_noticias_A.sh" abrir
```

No fim, clique em **Baixar CSV rotulado**: o arquivo `cd06_noticias_A_v2_rotulado.csv` vai para a pasta Downloads.

## Depois de instalar

- A página dos 500 do FNET continua abrindo pelo `abrir` da pasta `cd06_pagina_v2_v100`.
- O `pagina_B` do roteiro `cd06_noticias_v100` passa a recusar, porque o gerador instalado é outro. A página de B já foi gerada e está em `data/text_corpus/registry/cd06_v2_pagina_concordancia_B/`.

## Fica só no WSL

A página (tem texto de notícia) e o CSV rotulado (as observações podem ter trechos). O espelho recebe só o manifesto da página.
