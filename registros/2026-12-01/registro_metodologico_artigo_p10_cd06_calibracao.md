# Registro metodológico para o artigo — Parte 10: CD06, calibração A × B (desde 30/11/2026)

- **Atualizado em:** 01/12/2026, 16h30. Seção 3.11: reunião A + B, decisões sobre as divergências, regras propostas para a v2 e pontos D1 a D6. Antes: 30/11/2026, 17h15 (seção 3.10).
- **Relação com as outras partes:** continua a frente do CD06 da Parte 1 (`REGISTRO_METODOLOGICO_ARTIGO.md`, seção 3.8 com o protocolo 26-A e seção 3.9 com o CD06 1.0.0), mantendo a numeração. Foi aberta à parte porque a Parte 1 é grande demais para uma leitura inteira. Segue as mesmas regras de governança (seção 1 da Parte 1).
- **Bibliografia:** `referencias_corpus_textual.bib` (Parte 1). Nenhuma entrada nova; as chaves usadas aqui já estão lá.
- **Citações:** no formato `[chave]`.

---

## 3.10 Calibração A × B: análise descritiva (30/11/2026, 17h08 a 17h15)

**Pedido do usuário (17h08):** "As avaliações, estou te enviando. Não fiz uma análise, só depois da sua análise vou marcar com ele para ver as diferenças, caso tenha."

**Entradas:**
- `cd06_calibracao_A_rotulado.csv`: A é o autor. A rotulou às 15h07 de 30/11, sem abrir a página nem o CSV de B. Diretrizes `v1:b98e57c7`. sha256 `510b260e…`.
- `cd06_calibracao_B_rotulado.csv`: B é o colega do projeto. B tinha rotulado antes de 30/11, 12h30. sha256 `4165c4e5…`.
- A e B foram ligados pelo código de verificação (os 10 primeiros caracteres hexadecimais do sha256 do texto), porque os números de item diferem nas duas páginas. Os textos vieram da página `2026-11-14/cd06_calibracao/rotulagem_calibracao_A.html`.

**Medidas (as fixadas na proposta aprovada do CD06):**
- concordância observada;
- κ de Cohen [cohen1960];
- α de Krippendorff nominal [artstein2008agreement];
- matriz A × B;
- IC de 95% por bootstrap de itens, com 2.000 reamostragens. A semente 20261119 foi escolhida pelo Claude, porque a proposta só exigia uma semente fixa.

**Como foram aplicadas:**
- **Q1** foi calculada nos 40 itens.
- **Q2 a Q5** foram calculadas nos 36 itens em que A e B marcaram Q1 = OK. Q2–Q5 só existem quando Q1 = OK.
- INCERTO conta como categoria e também é contado à parte.

**Situação:** o cálculo é preliminar, feito no ambiente de análise do Claude para a reunião. A saída oficial será a do estágio `avaliar-calibracao` da revisão 1.1.0 do CD06, no WSL, que tem de reproduzir estes números.

**Resultado:**

| Pergunta | n | Concordância | κ [IC 95%] | α [IC 95%] | INCERTO A / B |
|---|---|---|---|---|---|
| Q1 segmentação | 40 | 0,925 | 0,375 [−0,031; 1,000] | 0,378 [−0,053; 1,000] | 0 / 0 |
| Q2 tipo de conteúdo | 36 | 0,611 | 0,171 [−0,024; 0,364] | 0,167 [−0,056; 0,357] | 0 / 0 |
| Q3 subjetividade | 36 | 0,694 | 0,303 [0,079; 0,556] | 0,238 [−0,109; 0,548] | 1 / 0 |
| Q4 polaridade para o cotista | 36 | 0,500 | 0,158 [−0,015; 0,348] | 0,068 [−0,204; 0,312] | 1 / 1 |
| Q5 orientação temporal | 36 | 0,889 | 0,647 [0,250; 0,916] | 0,650 [0,252; 0,917] | 0 / 0 |

- Em Q1, 1.969 das 2.000 reamostragens tiveram κ definido.
- Itens: 7 com concordância total; 33 com pelo menos uma divergência. Dos 33: 17 com 1 divergência, 9 com 2, 4 com 3 e 3 com 5. Os 3 itens com 5 divergências são os 3 de Q1 diferente, porque nesses um dos dois deixou Q2–Q5 em branco.

**Padrões das divergências (matrizes A × B):**
- **Q4:** 18 divergências. Em 16 delas, A marcou polaridade (POSITIVA 9 casos, NEGATIVA 4, MISTA 2, contra NEUTRA de B; e POSITIVA × INCERTO 1) e B marcou NEUTRA ou INCERTO. As outras duas: A NEUTRA × B NEGATIVA (1) e A INCERTO × B NEUTRA (1). Não houve nenhum caso de direção oposta (POSITIVA × NEGATIVA). A marcou polaridade em 19 de 36 frases; B em 4 de 36. A discordância é sistemática, de limiar entre neutra e polar, e não aleatória.
- **Q3:** 11 divergências; 10 são A AVALIATIVA × B FACTUAL e 1 é A INCERTO × B FACTUAL. É a mesma direção da Q4.
- **Q2:** 14 divergências, de uso das categorias:
  - só A usou DEFINICAO (4) e OUTRO (1);
  - B marcou AVISO_LEGAL em 2 frases que A marcou CORPO;
  - A marcou ITEM_LISTA em 3 frases que B marcou CORPO.
- **Q5:** 4 divergências; 3 são A PROSPECTIVA × B NAO_PROSPECTIVA.
- **Q1:** 3 divergências: 2 frases que B viu CORTADA e A viu OK; 1 que A viu GRUDADAS e B viu OK. A concordância (0,925) ficou abaixo da expectativa de pelo menos 0,95 registrada para a Q1 (seção 3.8). O κ baixo com concordância alta vem da prevalência: quase todas as frases são OK, e com uma categoria tão dominante poucas diferenças derrubam o κ [sim2005kappa].
- **Fora do tema:** no item A 34 (vacinação na pandemia), A anotou que a frase não fala de FII. As diretrizes v1 não têm opção para frase fora do tema.

**Leitura:**
- O critério pré-registrado (κ ≥ 0,60 em Q2–Q5) vale para a subamostra de concordância do padrão-ouro, com as diretrizes v2, e não para a calibração. Ainda assim, com as diretrizes v1, Q2, Q3 e Q4 ficariam abaixo dele, e só Q5 passaria no ponto, com IC largo (n = 36).
- Concordância baixa antes da calibração também aparece na anotação de relatórios anuais [montariol2022multitask]. A polaridade depende da perspectiva adotada (aqui, a do cotista) [malo2014]. A reunião precisa fixar quando um fato favorável, sem palavra avaliativa, conta como POSITIVA.
- Conforme o protocolo, a reunião discute as divergências e as decisões viram a versão 2 das diretrizes. Os CSVs rotulados não são alterados: o rótulo combinado depois da conversa é consenso e não mede concordância.

**Correção do Claude (17h12):** na primeira mensagem, o Claude disse que seria preciso uma nova rodada de calibração para medir a v2. Corrigiu em seguida: o protocolo aprovado já mede a v2 na subamostra de concordância (150 frases de B no pacote definitivo). Se uma pergunta ficar abaixo do critério ali, o protocolo prevê revisão da diretriz, nova subamostra de 100 com outra semente e registro do desvio. Isso está de acordo com a direção do usuário de mandar a B um único pacote definitivo (estado, 30/11, 12h30).

**Saídas:**
- `registros/2026-11-30/cd06_calibracao_v1/` (conferido com `sha256sum -c`):
  - `cd06_calibracao_concordancia.csv` (`0b393453…`);
  - `cd06_calibracao_matrizes.txt` (`b35d56d9…`);
  - `cd06_calibracao_divergencias.csv` (`35a2647b…`);
  - `cd06_calibracao_divergencias_planilha.csv` (`c941f703…`);
  - `LEIAME_cd06_calibracao_v1.md`;
  - `SHA256SUMS`.
- **Planilha da reunião** (artefato privado do usuário): "CD06 calibração: divergências A × B", com as abas Resumo e Divergências. A aba Divergências tem os 40 itens, dos mais divergentes para os menos, e as colunas "Decisão na reunião" e "Regra para diretrizes v2" para preencher.
- Os textos das frases são de documentos FNET públicos. Não há texto de notícia (D2).

**Próximos passos:**
1. Reunião A + B sobre as divergências, começando pela Q4 e pela Q3.
2. Diretrizes v2, com a regra de limiar da polaridade, a fronteira entre AVALIATIVA e FACTUAL, o uso de DEFINICAO, ITEM_LISTA e AVISO_LEGAL, e a decisão sobre frases fora do tema.
3. Revisão da proposta do CD06: pacote definitivo para B, com frases de notícia (meta da qualificação).
4. CD06 revisão 1.1.0 (`avaliar-calibracao`, `avaliar` e `consolidar`), que reproduz os números desta seção no WSL.

---

## 3.11 Reunião A + B: decisões sobre as divergências (01/12/2026, recebidas às 16h21)

**Mensagem do usuário (16h21):** "Reuni com meu colega e fizemos a analise, coloquei a decisao final na tabela". A reunião aconteceu entre 30/11, 17h15, e 01/12, 16h21; a hora exata não foi informada.

**Entrada:** a planilha da reunião, exportada em xlsx (`cd06_calibracao_decisoes_reuniao_20261201.xlsx`, sha256 `52718683…`).

**Conferência do Claude:**
- os 40 itens batem com `cd06_calibracao_divergencias_planilha.csv` (`c941f703…`) em texto, rótulos de A e B e observações: 0 diferenças;
- o código de verificação confere com o sha256 do texto nas 40 linhas;
- só a coluna "Decisão na reunião" foi preenchida, nos 33 itens com divergência. A coluna "Regra para diretrizes v2" ficou vazia.

**Normalização (sem mudar o sentido):** `NÃO_PROSPECTIVA` → `NAO_PROSPECTIVA` (item A 2) e `MISTO` → `MISTA` (item A 38). Os rótulos de várias perguntas foram ligados às perguntas divergentes na ordem da coluna "Perguntas divergentes". A tabela por item e pergunta é `cd06_calibracao_decisoes_normalizadas.csv` (`52e3f250…`, 50 linhas).

**Origem do rótulo decidido (50 decisões por pergunta):**

| Pergunta | Divergências | Ficou o de A | Ficou o de B | Outro | Pendente |
|---|---|---|---|---|---|
| Q1 | 3 | 1 | 2 | 0 | 0 |
| Q2 | 14 | 6 | 8 | 0 | 0 |
| Q3 | 11 | 3 | 6 | 0 | 2 |
| Q4 | 18 | 7 | 10 | 1 (MISTA) | 0 |
| Q5 | 4 | 0 | 4 | 0 | 0 |
| **Total** | **50** | **17** | **30** | **1** | **2** |

**Pendência da planilha:** nos itens A 8 e A 30 (avisos legais), a decisão "AVISO_LEGAL;NEUTRA" tem dois valores para três perguntas divergentes (Q2, Q3 e Q4). A Q3 ficou sem decisão (ponto D1).

**Leitura:**
- **Q4:** o limiar mais restrito de B ficou em 10 das 18 divergências, mas não em todas. A polaridade de A ficou em 7, sempre que a frase relata um fato concreto favorável ou desfavorável para a renda ou o valor do fundo (expansão de área locável, inquilino líder, câmbio favorável, decisão judicial contrária, decisões contra os cotistas minoritários, garantias). Ficou NEUTRA o que é número isolado, definição, aviso legal, decisão de rotina e otimismo genérico. A perspectiva é a do cotista [malo2014].
- **Q3:** AVALIATIVA ficou só com marca explícita de opinião ou recomendação do autor ("nos parece", "é recomendável"). Afirmações apresentadas como fato ficaram FACTUAL, mesmo as promocionais ou críticas.
- **Q5:** as 4 decisões ficaram com B.
- Os CSVs rotulados de A e B não mudam. Os rótulos decididos são consenso e não medem concordância [artstein2008agreement]; servem para escrever as regras e os exemplos da v2.

**Regras propostas pelo Claude a partir das decisões (01/12, 16h30; aguardam confirmação):**
- **Q1:** trechos de partes diferentes do documento juntados numa frase são GRUDADAS (A 3); frase que começa ou termina no meio de outra, ou que depende de um trecho que falta, é CORTADA (A 19 e A 27).
- **Q2:**
  - ITEM_LISTA só quando a frase é ela mesma um item de lista (começa com marcador como "•" ou é fragmento terminado em ";"; A 17 e A 21). Enumeração dentro de uma frase completa, como "(i)… (ii)…", é CORPO (A 1 e A 35);
  - AVISO_LEGAL: texto-padrão de ausência de garantia, de exclusão de responsabilidade ou de procedimento (A 8, A 30 e A 14);
  - NOTA_FONTE: nota numerada que explica cálculo ou metodologia (A 7);
  - DEFINICAO: linha "rótulo: valor" (A 31) e descrição de uma linha do fundo (A 12). Explicação de indicador no corpo do texto (A 26) e comparação com índice (A 22) são CORPO;
  - OUTRO: instruções de navegação, como onde achar um documento (A 29).
- **Q3:** AVALIATIVA só com marca explícita de opinião, julgamento ou recomendação do autor. O resto é FACTUAL (A 2, A 11, A 13, A 15, A 24 e A 28).
- **Q4 (perspectiva do cotista):**
  - POSITIVA ou NEGATIVA quando a frase relata um fato concreto favorável ou desfavorável para a renda ou o valor do fundo, mesmo sem palavra avaliativa (A 2, A 9, A 15, A 28 e A 32);
  - NEUTRA para número isolado sem referência (A 10 e A 23), definição (A 26), aviso legal (A 8 e A 30), decisão de rotina (A 13), garantia de que nada piora (A 20) e otimismo genérico sobre o mercado (A 6);
  - MISTA quando a frase tem um lado favorável e outro desfavorável (A 11 e A 38);
  - INCERTO quando a direção depende de contexto que não está na frase (A 33).
- **Q5:** PROSPECTIVA só quando a frase trata do que vai acontecer ou do que está planejado (A 13). Estado permanente (A 24), consequência já ocorrida (A 2) e garantia sobre o presente (A 20) são NAO_PROSPECTIVA.

**Pontos levados ao usuário para decisão (01/12, 16h30), com a recomendação do Claude:**
- **D1:** Q3 dos avisos legais A 8 e A 30 → FACTUAL, como no aviso legal com acordo (A 5) e pela regra da Q3.
- **D2:** A 24 ("O investimento do fundo de investimento de que trata este material apresenta riscos para o investidor.") foi marcado CORPO e NEGATIVA por A e B, sem divergência. É frase-padrão obrigatória, como as de A 8 e A 30, decididas AVISO_LEGAL e NEUTRA. Recomendação: AVISO_LEGAL e NEUTRA na v2, para que texto-padrão repetido em todo relatório não conte como polaridade.
- **D3:** garantias. A 18 ficou POSITIVA; A 1 (A e B NEUTRA) não foi discutido. Recomendação: descrição de garantias → NEUTRA; POSITIVA só quando a frase relata reforço ou melhora de garantia. A 18 passa a NEUTRA.
- **D4:** otimismo do gestor. A 6 ficou NEUTRA; A 4 (A e B POSITIVA) não foi discutido. Recomendação: intenção ou otimismo sem fato concreto → NEUTRA (A 4, A 6 e A 20).
- **D5:** A 32 ("ii) Recebeu… o acórdão da DRJ…") ficou NOTA_FONTE. Pela regra das listas, é ITEM_LISTA, a menos que no documento esteja numa nota de rodapé. Recomendação: ITEM_LISTA, salvo se a reunião viu que era nota.
- **D6:** frase fora do tema (A 34, vacinação) ficou INCERTO em Q3 e Q4. Recomendação: categoria FORA_DO_TEMA na Q2 (frase que não trata de FII, imóveis, crédito imobiliário, mercado financeiro nem economia), sem Q3 a Q5, fora do padrão-ouro de sentimento. INCERTO fica para dúvida real (A 33). Câmbio e juros (A 15) continuam no tema. É mudança de protocolo e entra na revisão da proposta do CD06.

**Saídas:** `registros/2026-12-01/cd06_reuniao_ab/` (xlsx recebido, CSV normalizado e `SHA256SUMS`). Os textos são de documentos FNET públicos; não há texto de notícia.

**Próximos passos:**
1. Respostas do usuário aos pontos D1 a D6.
2. Diretrizes v2 (documento), com as regras acima e os itens da calibração como exemplos.
3. Revisão da proposta do CD06: pacote definitivo para B, com frases de notícia. O sorteio das frases de notícia espera o corpus de notícias validado (V-N6c e V-N3').
4. CD06 revisão 1.1.0 (`avaliar-calibracao`, `avaliar` e `consolidar`).
