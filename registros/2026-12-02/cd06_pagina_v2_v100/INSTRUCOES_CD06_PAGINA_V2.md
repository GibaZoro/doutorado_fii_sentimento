# CD06: página de rotulagem com as diretrizes v2 (kit de 500 do FNET, anotador A)

- **Data:** 02/12/2026.
- **Base:** "ok diretrizes v2" (18h08), com a versão `DIRETRIZES_ANOTACAO_26A_v2.md` de sha256 `a1e400b6daa2…`. A página foi pedida pelo usuário às 18h04.
- **O que é:** um script novo, `gerar_html_cd06_v2.py` 1.0.0, com o modelo `modelo_cd06_v2.html`. O `gerar_html_cd06.py` 1.0.0 e o modelo da v1 não mudam.
- **Mudança de desenho, registrada:** o kit de A fica dividido. Agora vêm os 500 do FNET; as 250 notícias vêm depois, com a revisão 1.1.0 do CD06. O kit de B continua num pacote único (150 do FNET e 50 notícias, opção B1).

## O que muda na página em relação à v1

- Q2 ganhou FORA_DO_TEMA (D6). Com ele, Q3 a Q5 ficam desativadas e saem em branco no CSV.
- As definições curtas na tela são as da v2. As diretrizes v2 completas abrem pelo botão "Diretrizes".
- O CSV baixado se chama `cd06_padrao_A_v2_rotulado.csv`, com a coluna `diretrizes` = `v2:a1e400b6`.
- O progresso fica salvo no navegador, com uma chave própria da v2.
- Atalhos: teclas 1 a 8.

## Comandos (raiz do projeto, no WSL)

```bash
cd ~/projetos/Doutorado_Gilberto
P="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-02/cd06_pagina_v2_v100"
bash "$P/rodar_cd06_pagina_v2.sh" instalar
bash "$P/rodar_cd06_pagina_v2.sh" gerar_A
```

**`instalar`:**
- confere os sha256 da pasta;
- roda o self-test da cópia do espelho e o do instalado;
- copia o gerador e o modelo para `scripts/`.

**`gerar_A`:**
- faz a prévia: confere o kit contra o manifesto das amostras e as diretrizes contra o `SHA256SUMS`;
- depois do SIM, grava em `data/text_corpus/registry/cd06_v2_pagina_padrao_A/`;
- copia a página para `registros/2026-12-02/cd06_pagina_padrao_A_v2/`, o que é permitido porque o texto é do FNET e público;
- abre a página no navegador do Windows.

**`abrir`:** abre a página de novo.

## Testes (`testes/`)

| Teste | Resultado |
|---|---|
| self-test do gerador | 28 de 28 |
| núcleo da página em node (`teste_nucleo_v2.cjs`) | 22 de 22 |
| página no Chromium (teclado, FORA_DO_TEMA, INCERTO com observação, CSV baixado, recarregar) | 17 de 17, sem erro de JavaScript |
| ensaio do roteiro num projeto falso | 17 de 17 |
| mutações no gerador, no modelo e no roteiro | 14 de 14 pegas |
