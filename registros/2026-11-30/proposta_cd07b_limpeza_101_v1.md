# PROPOSTA CD07b — limpeza revisão 1.0.1 (trava de cobertura da M1a; `cd07b_textos_v3`)

- **Data:** 30/11/2026, 14h00.
- **Situação:** proposta. Nada foi implementado. Só vale com "aprovado" ou "ok".
- **Base:**
  - `cd07b_textos_v2` publicada por volta das 13h20 (limpeza 1.0.0, prévia às 13h13, V-E2 aprovada);
  - leitura da tabela de metadados (sem texto) às 13h40: páginas com texto v2 < 20% do v1 nas fontes com regra;
  - diagnóstico só de leitura `cd07b_diag_m1a.py` 1.0.0 ("ok" às 13h46; rodado às 13h55). Relatório sem texto em `registros/2026-11-30/cd07b_diag_m1a_v100/diag_m1a_20261130_135528.txt`: 8 páginas "ruins" e 8 "boas" por fonte, semente 20261142.
- **Citações:** chaves de `referencias_corpus_textual.bib` e `referencias_corpus_textual_p2.bib`. Níveis: [IS] Information Sciences, [Elsevier], [outro], [preprint].

---

## 1. O que o diagnóstico mostrou

"Ruim" = texto v2 com menos de 20% do texto v1. "Cobertura" = parte dos caracteres das linhas da v1 que estão dentro do recorte e que a trafilatura manteve ao rodar só no recorte.

| Fonte | Ruins / páginas do corpus | O que é |
|---|---|---|
| investidor10 | 166 / 977 | **Defeito em parte das páginas.** Em 4 das 8 ruins, a trafilatura no recorte perde o corpo da notícia (`div.news-body--content`, feito de `div` aninhados, sem `p`): cobertura de 0%, 0%, 34% e 48%. Na página inteira (v1) esse texto saiu. Nas outras 4, a cobertura é de 80% a 96%, e a queda vem do lixo fora do recorte (pop-ups) e do molde. São notas curtas, e a v2 está certa. Nas 8 boas, a cobertura vai de 84% a 100%; o que se perde é o subtítulo, a linha de autor e data e a legenda da imagem. |
| daytradebrasil | 219 / 2.882 | **Sem defeito** (cobertura de 100% nas 16 páginas). 102 são páginas-modelo "analise-de-acoes-opcoes-fundamentos-fundos-imob-NN", com o mesmo texto e removidas como molde. Não são notícia. As outras 117 (74 com vídeo) têm de 17 a 134 caracteres em `div.entry-content`. O resto do texto da v1 era a área de título, autor e data, que a M1a tira de propósito. |
| orionresearch | 17 / 967 | **Sem defeito.** A v1 tinha cerca de 4.300 caracteres de formulário e chamada fora do artigo. O recorte tem 100% de cobertura. |
| investnews | 2 / 252 | **Sem defeito.** Numa página, 80% do texto da v1 era rodapé. Na outra, a remoção grande não foi aplicada, como manda a trava. |
| capitalizo | 0 / 815 | — |

**Correção do que eu disse às 13h40:** o daytradebrasil não tem defeito de extração. A razão v2/v1 confundiu limpeza correta com perda.

## 2. Decisão pedida (R1)

- **R1a (recomendada): trava de cobertura nas 5 fontes com regra, com volta para a extração da página inteira.**
  - Para cada página com regra:
    - as linhas da v1 (20 ou mais caracteres, normalizadas) que estão dentro do recorte, já sem os blocos removidos, são procuradas na saída da trafilatura no recorte;
    - se ela mantiver **menos de 80% dos caracteres** dessas linhas, a regra não é aplicada na página. Fica o texto da v1 (página inteira), depois o molde, como nas travas que já existem (sem conteúdo, extração vazia);
    - a página recebe a marca `regra_cobertura_baixa`, e a cobertura fica numa coluna.
  - Sem linhas da v1 dentro do recorte (como nas páginas de vídeo do daytradebrasil), a regra fica.
  - O limiar de 80% separa as falhas medidas (0% a 48%) das páginas boas (84% a 100%). A V-N6b sorteia depois, com outra semente, então a amostra que avalia não é a que escolheu o limiar.
  - A ferramenta e as opções continuam as mesmas. A volta para a página inteira usa a trafilatura, um dos extratores mais robustos na comparação de [bevendorff2023extraction]. A própria trafilatura usa uma extração de reserva quando a principal sai curta demais [barbaresi2021trafilatura]. Uma regra por site que falha numa variação do leiaute (aqui, as notícias com `div` aninhados) é o problema conhecido de manutenção dos extratores por site [ferrara2014webextraction].
- **R1b:** só no investidor10, a trafilatura no recorte com `favor_recall`. Nas 4 páginas com falha, recupera de 79% a 100%. Mas nas 8 boas acrescenta de 900 a 1.800 caracteres que não estavam na v1 e que eu não posso ver (D2). Também troca a opção da trafilatura num site, o que a M1 tinha evitado.
- **R1c:** só no investidor10, o texto bruto de `div.news-body--content`, sem trafilatura (como a M1b recusada). A cobertura é de 100%, mas o método fica diferente do das outras fontes.

## 3. Conferência automática nova (V-E2c)

- Em toda página em que a regra ficou, a cobertura é de 80% ou mais. Isso confere que a trava foi implementada como descrito.
- Em nenhuma fonte a trava pode passar de 1/3 das páginas com regra. Se passar, nada é publicado e a regra daquela fonte volta para decisão.
- A prévia mostra, por fonte, as páginas na trava e a cobertura mediana.

## 4. O que não muda

- M1a (seletores e blocos), M2a, M3a e M4a, e as travas atuais;
- V-E2a e V-E2b;
- D2;
- o critério e o tamanho da V-N6b.

A `cd07b_textos_v2` fica guardada. A 1.0.1 lê a `cd07b_textos_v1` e publica a `cd07b_textos_v3`, e a V-N6b sorteia da v3.

## 5. Implementação, depois do "ok"

- `cd07b_limpar_textos.py` 1.0.1: a trava, as colunas `regra_cobertura` e `regra_cobertura_baixa`, a V-E2c e a saída `cd07b_textos_v3`;
- `cd07b_vn6.py` e roteiro apontando para a v3;
- testes:
  - self-test com uma página sintética em que a trafilatura no recorte perde o corpo;
  - mutações da trava;
  - ensaio do roteiro.
- **Tempo:**
  - cerca de 1 h aqui;
  - no WSL, cerca de 7 minutos, entre prévia e gravação.

## 6. Referências, por nível

- **Information Sciences:** nenhuma específica para a trava.
- **Elsevier:** [ferrara2014webextraction].
- **Outros:** [bevendorff2023extraction], [barbaresi2021trafilatura].
- **Preprints:** nenhum.
