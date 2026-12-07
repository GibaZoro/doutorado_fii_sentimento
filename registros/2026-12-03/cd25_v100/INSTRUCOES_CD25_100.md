# CD25 1.0.0: vínculo aos 346 FIIs e V-N2 (Parte B do script 25)

A Parte B foi aprovada em 03/12/2026, às 10h29, com "ok Z0a a Z8a". Esta revisão faz o vínculo e a V-N2. A contagem por fundo (V-N8, com a V-N4 e as contagens C1, C2 e C3) vem na revisão seguinte, no modo `cobertura`.

## O que faz

**FNET:**
- o documento é ligado ao fundo pelo CNPJ, e o documento conjunto liga a cada fundo;
- cada frase da `cd05_v3` de uso principal ou de sensibilidade é ligada ao fundo emissor;
- **Z4a:** se a frase cita outro dos 346 FIIs, ele fica registrado como "citado", sem sentimento e fora da contagem.

**Notícias:**
- **o que entra:** todas as páginas da `cd07b_textos_v5`. O escopo, a janela, a S5 e a S4b ficam registrados em colunas, e a contagem usa essas colunas;
- **limpeza:** antes da busca, saem só os caracteres invisíveis;
- **nível 1, código:**
  - a mesma expressão do CD06, filtrada pelos 346, no título e no corpo;
  - as variantes (12, 13, 14) e o fracionário (F) não ligam e são contados à parte;
- **frases elegíveis:** a mesma segmentação e a mesma regra de narrativa do CD06, importadas do próprio `scripts/cd06_noticias.py` e conferidas pelo sha256. É frase narrativa com o código de um dos 346;
- **Z5a, janela do fundo:**
  - vai da primeira à última entrega do fundo no FNET;
  - fica aberta para trás para quem estreou no início do FNET;
  - por enquanto usa a data declarada da notícia;
- **Z3a, nível 2, nome:**
  - nome de pregão, nome registrado e denominações do CD01;
  - sem acento, o nome mais longo primeiro;
  - os nomes de mais de um fundo ficam excluídos;
  - só com "FII", "fundo" ou "imobiliário" na mesma frase;
  - fica marcado e fora da contagem;
- **relevância, descritiva:** número de menções, código no título e código no primeiro parágrafo.

**Conferência automática:** o vincular refaz o sorteio do CD06 e exige o mesmo resultado:
- as mesmas entradas;
- as mesmas 37.419 notícias, das quais 30.523 têm frase elegível;
- as mesmas 164.197 frases;
- as 250 frases sorteadas, com o mesmo número de frases por notícia.

Se algo disso não bater, nada é publicado. A retirada dos invisíveis pode mudar umas poucas frases: elas ficam listadas.

## Testes feitos antes da entrega

- **Self-test:** 65 verificações. Cobrem código dentro de palavra, minúsculas, variantes, fracionário, invisível no meio do código, código fora dos 346, janela do fundo para trás e para a frente, nome com e sem contexto, nome ambíguo, nome contido em outro, fundo ligado pelo código que não ganha vínculo por nome, S5, S4b, escopo vídeo, reprodução do CD06 (certa e com falha), FNET pelo CNPJ, divergência entre cd04 e cd05_v3, Z4a e V-N2 (sorteio, página e critério).
- **Critério:** testado na fronteira exata. 190 de 200 aprova; 189 reprova; INCERTO conta como não.
- **Erros plantados:** 23 de 23 pegos.
- **Ensaio do roteiro inteiro:** página da V-N2 rotulada num Chromium automático (0 erros), CSV parcial e completo, progresso guardado ao recarregar.
- **Tempo:**
  - 42 mil notícias sintéticas com 179 milhões de caracteres: cerca de 1,5 min;
  - 10,7 milhões de frases do FNET: 7 s.

## Passo 1: instalar

```bash
cd ~/projetos/Doutorado_Gilberto
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-03/cd25_v100/rodar_cd25.sh" instalar
```

Tem de terminar com `INSTALACAO OK`.

## Passo 2: vincular (prévia, depois SIM)

```bash
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-03/cd25_v100/rodar_cd25.sh" vincular
```

A prévia não grava nada. Ela mostra a reprodução do CD06 e o resumo dos vínculos. **Me mande a tela antes do SIM.**

## Passo 3: V-N2 (cerca de 45 a 60 min seus)

```bash
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-03/cd25_v100/rodar_cd25.sh" sortear
```

São 230 itens:
- 200 vínculos pelo código, sorteados entre os da contagem principal (semente 20261221);
- 30 vínculos pelo nome, só descritivos.

Em cada item aparecem:
- o fundo (código e nome);
- o título e o início da notícia;
- a frase onde o fundo aparece, com o código ou o nome destacado;
- o texto completo, aberto sob demanda.

As perguntas:
- **P1. Este texto fala deste fundo?**
  - CORRETO: fala do fundo, mesmo de passagem (lista, tabela, ranking);
  - ERRADO: o código ou o nome se refere a outra coisa;
  - INCERTO: só em dúvida real, com observação. Conta como não.
  - **Critério:** CORRETO ≥ 0,95 e Wilson inferior ≥ 0,90, nos 200.
- **P2. O fundo é o assunto principal?** SIM, NÃO ou INCERTO. É descritiva: mede o *proxy* de relevância da C3.

Atalhos: 1 a 3 respondem a P1, 4 a 6 respondem a P2 e as setas mudam de item. O progresso fica salvo no navegador. Dá para baixar o CSV a qualquer momento, mas o `avaliar` só aceita o completo.

Para reabrir a página:

```bash
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-03/cd25_v100/rodar_cd25.sh" abrir
```

## Passo 4: avaliar

```bash
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-03/cd25_v100/rodar_cd25.sh" avaliar
```

## Fica só no WSL

A página da V-N2 (tem texto das notícias), a chave da amostra (até o fim da rotulagem) e o CSV rotulado (as observações podem ter trechos).
