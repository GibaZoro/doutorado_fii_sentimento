# Registro metodológico para o artigo — Parte 10: CD06, calibração A × B (desde 30/11/2026)

- **Atualizado em:** 04/12/2026, 09h05. Seção 3.20: rotulagem de A nos dois kits ao mesmo tempo e documento para a reunião com o orientador. Antes: 03/12/2026, 16h18. Seção 3.19: página das 250 frases de notícia de A (gerador da página v2 1.1.0). Antes: 03/12/2026, 08h35. Seção 3.18: mensagem ao orientador, justificativa do tamanho do padrão-ouro e envio. Antes: 02/12/2026, 23h10 (seção 3.17: sorteio das frases de notícia conferido, página de B sem CSV parcial (PG1) e avaliação pausada). Antes: 02/12/2026, 21h40 (seção 3.16: papel de B, opções PA1, B40 e IA1, literatura sobre IA no padrão-ouro e trabalhos parecidos, plano até sábado), 02/12/2026, 19h05 (seções 3.13 a 3.15: diretrizes v2 e proposta de revisão do CD06, pacote definitivo para B), 02/12/2026, 07h32 (seção 3.12: pontos D1 a D6 decididos), 01/12/2026, 16h30 (seção 3.11: reunião A + B, regras propostas para a v2 e pontos D1 a D6) e 30/11/2026, 17h15 (seção 3.10).
- **Relação com as outras partes:** continua a frente do CD06 da Parte 1 (`REGISTRO_METODOLOGICO_ARTIGO.md`, seção 3.8 com o protocolo 26-A e seção 3.9 com o CD06 1.0.0), mantendo a numeração. Foi aberta à parte porque a Parte 1 é grande demais para uma leitura inteira. Segue as mesmas regras de governança (seção 1 da Parte 1).
- **Bibliografia:** `referencias_corpus_textual.bib` (Parte 1). Em 02/12 entraram 5 entradas (seção 3.13): Feinstein e Cicchetti 1990, Lohr 2022, Balahur et al. 2010, Tang et al. 2023 (FinEntity) e Womack 1996. Willroth e Atherton 2024 e Lakens 2024 estão em `referencias_corpus_textual_p2.bib`. Em 02/12, às 21h40 (seção 3.16), entraram 9: Calderon et al. 2025, Schroeder et al. 2025, Megahed et al. 2025, Barbosa et al. 2026, Van de Kauter et al. 2015, Officioso et al. 2026, Lee et al. 2023, Liu et al. 2025 e Kabalisa 2026; e Abilio et al. 2026 ganhou DOI e nota.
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

---

## 3.12 Pontos D1 a D6: decisão do usuário (02/12/2026, 06h58)

**Contexto:** às 06h51 o usuário pediu: "Me envie novamente D1-D6 do CD06 para avaliar". O Claude reenviou os seis pontos com a recomendação de cada um (seção 3.11).

**Decisão do usuário (06h58):** "D1 a D6 como recomendado".

**O que fica decidido para as diretrizes v2:**
- **D1:** Q3 dos avisos legais A 8 e A 30 = FACTUAL. Com isso, a pendência da planilha (seção 3.11) fica resolvida: os 50 rótulos por pergunta passam a ter decisão.
- **D2:** A 24 = AVISO_LEGAL e NEUTRA. Frase-padrão obrigatória não conta como polaridade.
- **D3:** descrição de garantia = NEUTRA; POSITIVA só quando a frase relata reforço ou melhora de garantia. A 18 passa a NEUTRA.
- **D4:** intenção ou otimismo sem fato concreto = NEUTRA (A 4, A 6 e A 20).
- **D5:** A 32 = ITEM_LISTA (a reunião não indicou que fosse nota de rodapé).
- **D6:** nova categoria FORA_DO_TEMA na Q2, para frase que não trata de FII, imóveis, crédito imobiliário, mercado financeiro nem economia. Frase FORA_DO_TEMA não recebe Q3 a Q5 e fica fora do padrão-ouro de sentimento. INCERTO fica para dúvida real (A 33). Câmbio e juros (A 15) continuam no tema.

**Situação do que depende disso:**
- As regras da seção 3.11 com D1 a D6 viram as diretrizes v2. O documento das diretrizes v2 ainda será escrito e precisa de "ok".
- D2 e D3 mudam rótulos decididos na reunião (A 24 não tinha divergência; A 18 tinha ficado POSITIVA). Os CSVs rotulados de A e B não mudam: os itens servem de exemplo na v2, e o consenso não mede concordância [artstein2008agreement].
- D6 é mudança de protocolo. Entra na revisão da proposta do CD06, que também precisa de "ok": a Q2 ganha uma categoria, e as medidas de concordância de Q3 a Q5 excluem as frases que A ou B marcarem FORA_DO_TEMA. A regra exata de exclusão (só quando os dois marcam, ou quando um marca) será fixada na proposta, antes de qualquer rotulagem com a v2.

**Próximos passos:**
1. Diretrizes v2 (documento), para "ok".
2. Revisão da proposta do CD06: pacote definitivo para B, com frases de notícia e com a mudança D6, para "ok". O sorteio das frases de notícia espera o corpus de notícias validado. A V-N3' foi reprovada em 02/12 (Parte 12, N8cc). A base do sorteio depende da decisão V2 da proposta da datação (`claude/proposta_cd07b_vn3_datacao_v1.md`; recomendada a V2a, que não espera a coleta das evidências).
3. CD06 revisão 1.1.0 (`avaliar-calibracao`, `avaliar` e `consolidar`).

---

## 3.13 Diretrizes v2 e proposta de revisão do CD06: pacote definitivo para B (02/12/2026, 17h35 a 17h55; para "ok")

**Contexto:** às 17h20 o usuário pediu para seguir, em paralelo à coleta das datas, com as etapas que não dependem dela. Prazo do usuário: dataset pronto até o fim de semana (5 e 6/12).

**Documentos (para "ok"):**
- `DIRETRIZES_ANOTACAO_26A_v2.md` (Project: `claude/diretrizes_anotacao_26a_v2.md`). Escritas entre 17h35 e 17h43 e revistas até 17h50;
- `claude/proposta_cd06_revisao_pacote_b_v1.md`, concluída às 17h52.

**Como a v2 foi montada:**
- base na v1. As regras da v1 que a calibração não contrariou foram mantidas e marcadas "regra da v1, mantida": sinais de futuro, frase com passado e futuro, aviso legal sobre o futuro, evento sem direção, mesma direção com intensidades diferentes, projeção numérica da gestão, opinião de terceiro citada;
- regras da reunião (seção 3.11) e D1 a D6 (seção 3.12);
- **exemplos:** os itens da calibração, que ficam fora do padrão-ouro, com o rótulo final de cada um:
  - decisão da reunião onde houve divergência;
  - D1 a D6 onde mudaram o rótulo (A 8 e A 30 Q3 FACTUAL; A 24 AVISO_LEGAL e NEUTRA; A 18 NEUTRA; A 4 NEUTRA; A 32 ITEM_LISTA; A 34 FORA_DO_TEMA);
  - o rótulo comum de A e B nos demais casos.
- **Conferência:** antes de fechar o documento, o Claude conferiu cada exemplo citado contra `cd06_calibracao_decisoes_normalizadas.csv` e a planilha das divergências (17h40);
- exemplos de notícia **inventados** (D2: texto de notícia não sai do WSL);
- tabela de versões com a origem de cada mudança.

**Pontos novos levados ao usuário (a calibração não os cobriu):**
- **E1:** avaliação genérica do mercado sem fato concreto vira NEUTRA nas duas direções (recomendada E1a). Na v1, regra 5 da Q4, o pessimismo genérico era NEGATIVA. Com a D4 (otimismo NEUTRA), manter a v1 criaria assimetria em direção ao negativo.
- **E2:** regras das notícias por frase, com MISTA quando há fundos com direções opostas (recomendada E2a). A anotação por entidade [sinha2022sentfin; tang2023finentity] fica como alternativa não cabível no prazo e como limitação.
- **E3:** recomendação ou avaliação com direção feita por terceiro (analista, casa de análise, agência de rating) sobre o próprio fundo citado → POSITIVA ou NEGATIVA (recomendada E3a), com base em [malo2014; womack1996]. A alternativa E3b é a Q4 só com fatos.

**Desenho proposto para as notícias:**
- **N1:** população igual à das datas (37.601), menos todas as páginas dos grupos candidatos da S5 (N1a, recomendada). Não espera a conferência da S5 nem as datas (V2a).
- **N2:** segmentação e regra de narrativa do CD05 2.1.0 (`segmentar_pagina`, sha `695096c0…`, conferida no espelho às 17h44), sem a A1.
- **N3:** só frases que citam um dos 346 códigos (N3a, recomendada), com a consequência de que o 26 deve usar, nas notícias, as frases que citam o fundo. A alternativa é N3b, com todas as frases.
- **N4:** uma frase por notícia e troca em texto repetido ou colisão com o FNET (`chave_frase` do CD05).
- **N5:** dois estágios, estratos por fonte, peso `(N_h/n_h) × k_i` [lohr2022sampling] e sementes `20261202 + 1` a `+ 4`.
- **N6 (primeira versão, 17h52):** tamanho T1 (250 notícias para A e 100 também para B; recomendada), T2 (300/150) ou T3 (200/100). Revista às 18h00 (ver abaixo). Semiamplitude aproximada do IC do kappa: cerca de ±0,14 com 100 itens e ±0,11 com 150, no cenário kappa 0,70 e acaso 0,5 [sim2005kappa].
- **N7:** kappa ≥ 0,60 em Q2 a Q5 também nas notícias, em separado (N7a, recomendada), como emenda declarada antes de qualquer rotulagem de notícia [willroth2024bestlaid; lakens2024deviate]. Relatar também a concordância observada e a prevalência [feinstein1990paradoxes].
- **N8:** Q3 a Q5 só nos itens sem FORA_DO_TEMA nos dois anotadores (única regra calculável: quem marca FORA_DO_TEMA não responde Q3 a Q5), com contagem por anotador.

**Pacote para B:** um kit misturado, com 150 frases do FNET (as do sorteio de 14/11, sem mudança) e 100 de notícias. A página v2 é gerada no WSL e enviada direto a B. A chave fica só no WSL. **Seu kit (A):** 500 + 250. O sorteio do FNET de 14/11 não muda.

**Revisão 1.1.0 proposta:** `sortear-noticias` e `montar-kits` primeiro; depois `avaliar` (por fonte) e `consolidar`; `avaliar-calibracao` é opcional.

**Literatura:**
- *Information Sciences*: nada específico (buscas de 02/12);
- outras da Elsevier: [feinstein1990paradoxes];
- outras: [malo2014; sinha2022sentfin; tang2023finentity; balahur2010news; womack1996; lohr2022sampling; sim2005kappa].

O FinEntity é preprint no arXiv, com versão no EMNLP 2023; páginas e DOI marcados "conferir".

**Pressuposto, conferido às 18h00:** o kit de 500 do FNET ainda não foi rotulado. O usuário respondeu (17h59) que mandou todos os CSVs que rotulou, e os registros só têm, de A, a calibração (40 itens, 30/11) e as auditorias do CD05 e das notícias.

**Pedido do usuário (17h59):** "É necessário ser 100 para ele? Não pode ser menos, pra ele levar menos tempo. Mesmo que eu tenha que fazer mais talvez." O motivo é o prazo e a incerteza sobre quando B termina. A N6 e a N7 foram revistas às 18h00. As notícias de A continuam 250. Opções para a parte de B:
- **B1 (recomendada):** 150 do FNET (pré-registrado) + 50 notícias = 200 itens. Notícias só descritivas (N7b);
- **B2:** 100 do FNET (desvio do pré-registro) + 50 notícias = 150 itens;
- **B3:** 150 + 100 = 250 itens, com critério também nas notícias (N7a).

Precisão aproximada do kappa (cenário 0,70, acaso 0,5): ±0,20 com 50 itens, ±0,14 com 100, ±0,11 com 150 e ±0,10 com 200. Nas três opções, a ordem sorteada faz do que B tiver rotulado uma subamostra aleatória, se ele não terminar.

**Próximos passos:**
1. "ok" nas diretrizes v2 (E1 a E3) e na proposta (N1, N3 e N6 com B1, B2 ou B3).
2. Implementação da 1.1.0 (`sortear-noticias` e `montar-kits`).
3. `casca_preparar` da S5 rodado pelo usuário, se N1a.
4. Envio do pacote a B.

---

## 3.14 "ok B1", "ok diretrizes v2" e página v2 do kit de 500 do FNET (02/12/2026, 18h04 a 18h12)

**Mensagens do usuário:**
- **18h04:** "Me envie o kit de 500 novamente para eu iniciar a avaliação. Caso tenha algum outro codigo que eu possa rodar no WSL enquanto roda a coleta das datas, envie para mim tambem. ok B1."
- **18h08:** "ok diretrizes v2".

**O que fica aprovado:**
- **B1:** a parte de B é 150 frases do FNET (pré-registrado) + 50 notícias. Nas notícias, a concordância é só descritiva (N7b);
- **diretrizes v2:** o documento enviado, com sha256 `a1e400b6daa2…`, que traz as regras E1a, E2a e E3a.

Continuam esperando o "ok": N1a e N3a (base e elegibilidade das frases de notícia) e o restante da revisão 1.1.0 do CD06.

**Kit de 500:** a página nunca tinha sido gerada. Em 14/11 o sorteio publicou o kit, mas só as páginas da calibração foram feitas. O Claude explicou (18h05) que a página precisa das definições v2 e do FORA_DO_TEMA, porque rotular com a página da v1 deixaria as 500 respostas fora das regras combinadas com B.

**Mudança de desenho (Claude, 18h05; registrada):** o kit de A fica dividido. Primeiro vêm os 500 do FNET; as 250 notícias vêm depois, com a revisão 1.1.0. A proposta previa um kit único, misturado, para equilibrar a fadiga e a deriva entre as fontes. O motivo é o prazo: A começa já. O kit de B continua único e misturado (150 + 50). **Para o artigo:** as frases de notícia de A são rotuladas depois das do FNET. A comparação entre fontes nos rótulos de A pode refletir também a ordem; a concordância com B nas notícias mede a regra, não a ordem.

**Entrega (18h10; `registros/2026-12-02/cd06_pagina_v2_v100/`):**
- `gerar_html_cd06_v2.py` 1.0.0 (`760e603094af…`), script novo. O `gerar_html_cd06.py` 1.0.0 não muda;
- `modelo_cd06_v2.html` (`d228037ce99b…`):
  - Q2 com FORA_DO_TEMA, que desativa Q3 a Q5 e as deixa em branco no CSV;
  - definições curtas da v2 na tela;
  - chave do navegador com a versão das diretrizes;
  - CSV `cd06_padrao_A_v2_rotulado.csv`, com a coluna `diretrizes` = `v2:a1e400b6`;
- roteiro `rodar_cd06_pagina_v2.sh` (`b0a7b0a7788f…`), com `instalar`, `gerar_A` e `abrir`:
  - o `gerar_A` confere o kit contra o manifesto das amostras e as diretrizes contra o `SHA256SUMS`;
  - grava em `registry/cd06_v2_pagina_padrao_A` e copia a página para o espelho, o que é permitido porque o texto é do FNET e público;
- cópia das diretrizes v2 aprovadas (`a1e400b6daa2…`).

**Testes:**

| Teste | Resultado |
|---|---|
| self-test | 28 de 28 |
| núcleo da página em node | 22 de 22 |
| página no Chromium (teclado, FORA_DO_TEMA, INCERTO com observação, CSV, recarregar) | 17 de 17, sem erro de JavaScript |
| ensaio do roteiro num projeto falso | 17 de 17 |
| mutações | 14 de 14 pegas |

**Próximo passo do usuário:** `instalar`, `gerar_A` e rotular as 500 frases. A S5 (`casca_preparar`) foi indicada para rodar em paralelo.

---

## 3.15 "ok N1a e N3a" e script das frases de notícia e da página de B (02/12/2026, 18h28 a 18h50)

**Pedido do usuário (18h28):** "Preciso do que vai para o meu colega avaliar para poder enviar para ele ainda hoje." **Aprovação (18h30):** "ok N1a e N3a".

**Entrega (18h44; `registros/2026-12-02/cd06_noticias_v100/`, conferida com `sha256sum -c` no espelho):**
- `cd06_noticias.py` 1.0.0 (`ab960aac3fee…`), modo `sortear` (prévia e `--write`);
- roteiro `rodar_cd06_noticias.sh` (`76493a5ee2a9…`), com `instalar`, `sortear` e `pagina_B`;
- o gerador e o modelo da página v2, iguais aos da página do kit de 500 (`760e603094af…` e `d228037ce99b…`), e as diretrizes v2 (`a1e400b6daa2…`).

**Como o script implementa a proposta:**
- **N1a:** a população das datas (escopo principal, janela, com data), menos as 182 páginas candidatas da S5, conferidas pelo manifesto do `casca_preparar`;
- **N2:**
  - `segmentar_pagina` e as funções de narrativa do CD05 2.1.0, importadas do script instalado e conferidas pelo sha256 (`695096c00ccf…`), aplicadas ao corpo da notícia (coluna `texto` do parquet da v5);
  - narrativa = nem tabela de números, nem título, nem fragmento, nem curta (menos de 7 palavras); sem a A1;
  - o contexto é a unidade anterior e a seguinte do mesmo texto, como no CD06 1.0.0;
- **N3a:** código no formato de 4 letras e 2 dígitos, maiúsculo e como palavra inteira, presente na coluna `FII` da `cd03_identidade.csv` (346 códigos), conferida pelo manifesto da `cd03_v2`;
- **N4:**
  - uma frase uniforme entre as elegíveis de cada notícia;
  - troca da notícia quando a `chave_frase` (CD05) já está na amostra ou nos kits do FNET (`kit_padrao_A`, `kit_concordancia_B` e `kit_calibracao_A`, conferidos pelo manifesto das amostras de 14/11);
  - a chave troca dígitos por 0, então frases-modelo iguais com outros números contam como repetidas;
- **N5:**
  - estratos por fonte e alocação proporcional pelos maiores restos;
  - peso `(N_h/n_h) × k_i`;
  - subamostra de B proporcional dentro de A;
  - sementes 20261202 + 1 (A), + 2 (B), + 3 (ordem do kit de B) e + 4 (ordem do kit de A);
- **B1:** A com 250 notícias e B com 50 delas. O kit de B tem as 150 frases do FNET do `kit_concordancia_B` de 14/11 e as 50 notícias, em ordem sorteada.

**Detalhe de implementação, comunicado ao usuário:** o kit de B se chama `kit_concordancia_B.csv` (pasta `registry/cd06_v2_noticias`), nome que a página v2 1.0.0 já aceita. Assim, o gerador não muda nem é reinstalado. O CSV que B devolve é `cd06_concordancia_B_v2_rotulado.csv`, diferente dos nomes já usados.

**Saídas:**
- **só no WSL:**
  - com texto: `kit_noticias_A.csv` e `kit_concordancia_B.csv`;
  - sem texto, mas mantidas no WSL pelo cegamento: `cd06_noticias_chave.csv` e `cd06_concordancia_B_chave.csv`;
- **no espelho, sem texto:** `cd06_noticias_estratos.csv`, `cd06_noticias_resumo.txt`, o manifesto e a prévia;
- **página de B:** gravada só no WSL (`registry/cd06_v2_pagina_concordancia_B/`) e enviada direto a B (D2). O espelho recebe só o manifesto da página.

**Testes:**

| Teste | Resultado |
|---|---|
| self-test | 29 de 29 |
| ensaio do roteiro num projeto falso | 17 de 17 |
| mutações no script e no roteiro | 14 de 14 pegas |
| página de B no Chromium (dados sintéticos) | sem erro de JavaScript |

Na primeira rodada de mutações, 10 de 14 foram pegas. Para pegar as que escaparam, o self-test passou a verificar:
- que só entram frases narrativas;
- a colisão forçada com uma frase do FNET;
- a distribuição de B por estrato.

A mutação "duas frases por notícia" era equivalente e foi trocada por "estrato pega mais que n_h".

**Aprovação (19h01):** "ok N2, N4 e N5". Com isso, todos os pontos usados pelo `sortear` estão aprovados: B1, diretrizes v2, N1a, N2, N3a, N4 e N5. Falta o "ok" para N8 e para o `avaliar` e o `consolidar` da revisão 1.1.0, que só são necessários depois da rotulagem.


## 3.16 Papel de B, opções sem depender dele, literatura e plano até sábado (02/12/2026, 19h11 a 21h40)

**Perguntas do usuário e respostas (19h11 a 19h48):**
- 19h11: as 200 de B são a última avaliação dele? Sim, a menos que alguma de Q2 a Q5 fique abaixo de 0,60 nas 150 do FNET (o 26-A pede, nesse caso, revisão da diretriz e nova subamostra de 100 com outra semente). As 50 notícias são só descritivas (B1).
- 19h14: o dataset trava se B demorar? Não: só o kappa, a adjudicação das 200 e o `consolidar` dependem dele. Proposta PB1 (data de corte fixada antes de ver qualquer rótulo dele), substituída depois pelo plano das 21h32.
- 19h27: seguir só com o padrão-ouro de A? Proposta PA1 (padrão-ouro só de A na versão da qualificação, com desvio declarado do 26-A; B segue sem prazo e o kappa entra no artigo e numa versão 1.1 no Zenodo), com PA2 (B fora) e PA3 (esperar B) como alternativas, e R1 opcional (reteste de A em 50 frases).
- 19h48: reduzir B para 40, como na calibração. Precisão calculada pelo Claude (aproximação normal com acaso 0,5, como em [sim2005kappa], conferida por 20.000 simulações com semente 20261202): margem do IC de 95% de ±0,22 com 40 itens e ±0,11 com 150; com kappa real de 0,70, a estimativa fica abaixo de 0,60 em cerca de 1 em 5 casos com 40 itens e 1 em 20 com 150; com kappa real de 0,50, passa de 0,60 em cerca de 1 em 4 com 40 e 1 em 13 com 150. Proposta B40: usar a página de 200 já pronta, com B rotulando na ordem e no mínimo as 40 primeiras.

**IA no padrão-ouro (19h55 a 20h15).** O usuário perguntou se o padrão-ouro poderia ser ele e uma IA, ou ele, o Claude e outra IA. Revisão em `claude/revisao_padrao_ouro_humano_ia_v1.md`: a literatura valida a IA contra rótulos humanos [gilardi2023chatgpt; pangakis2023validation], o teste para trocar um humano por IA exige pelo menos três humanos [calderon2025alttest], e rótulos humanos que viram sugestões de IA inflam a nota da IA [schroeder2025hitl]. O Claude não serve de anotador: os textos das notícias não saem do WSL (D2), a anotação no chat não tem versão fixa e ele ajudou a escrever a v2. Desenho defensável, opcional (IA1): IA local, de pesos abertos e versão fixa, como conferência dos rótulos de A, revisão sem mostrar o rótulo da IA e modelo do 26 diferente dela.

**Trabalhos parecidos (20h10 a 21h45).** Lista e tabela em `claude/leitura_anotacao_padrao_ouro_financas_v1.md`. O usuário mandou os PDFs de [abilio2026], [aguda2024financial] e [officioso2026financial], lidos na íntegra:
- Abilio et al.: 4 especialistas, Fleiss 0,66 nas 500 iniciais e 0,60 nas 719 finais; maioria de 3 de 4, e frases sem maioria saem; seleção por aprendizado ativo; sem critério prévio nem IC; 3 meses nas 500 iniciais;
- Aguda et al.: IA supera trabalhadores do MTurk, mas não especialistas (cerca de 65% de acerto); kappa de 0,95 entre rodadas do GPT-4 mostra consistência, não acerto;
- Officioso et al. (Information Sciences, revista-alvo): nenhum rótulo humano; três IAs locais discordam em manchetes ambíguas; a base só econômica teve o menor RMSE no LSTM e no Transformer.
- Leitura (21h25, pergunta do usuário sobre o Officioso estar na revista-alvo): a revista aceitou sentimento só por IA num artigo de previsão; num artigo de conjunto de dados, a régua é a da literatura de datasets. O Officioso serve de lacuna para o nosso artigo (sentimento por IA sem validação, com IAs que discordam), e o modelo do 26 pode ser uma IA medida contra o padrão-ouro humano.

**Plano decidido pelo usuário (21h32):**
- a página vai para B; B entrega no sábado, 05/12, o que tiver feito, mesmo sem terminar. A data de corte foi fixada antes de qualquer rótulo dele ser visto;
- A rotula os 500 do FNET até sábado;
- no sábado, os dois CSVs vêm para o Claude analisar, e a decisão entre PA1, B40 e IA1 é tomada depois da análise;
- a coleta das datas pelo Wayback roda durante a noite;
- seguem os scripts que não dependem dessas duas frentes.

**O que já vale e não muda no sábado:** o kappa é calculado em todos os itens que B rotulou (ordem sorteada; desvio registrado se forem menos de 200); o critério de 0,60 em Q2 a Q5 nas frases do FNET é aplicado como no pré-registro, com IC por bootstrap e o n declarado. Para manter a independência, A não abre o CSV de B antes de terminar os seus 500, que contêm as 150 do FNET de B.

## 3.17 Sorteio das frases de notícia conferido, página de B sem CSV parcial (PG1) e avaliação pausada (02/12/2026, 21h36 a 23h10)

**Sorteio e página de B (rodados pelo usuário por volta das 19h08 a 19h10, pelo carimbo dos logs; tela enviada às 21h37):**
- `instalar`: self-test 29 de 29;
- `sortear`: população de 37.419 notícias com texto (4.714 fora do principal ou da janela, 0 sem data, 182 da S5); 30.523 com frase elegível e 164.197 frases elegíveis; A com 250 notícias, B com 50 delas; 0 trocas por texto repetido; kit de B com 200 itens (150 do FNET + 50 notícias); sementes 20261203 (A), 20261204 (B), 20261205 (ordem do kit de B) e 20261206 (ordem do kit de A). Alocação por fonte de 0 (borainvestir, capitalist, forbes, neofeed) a 86 (fiis);
- conferência do Claude (23h08): as tabelas sem texto em `registros/2026-12-02/cd06_noticias/` conferem com o `SHA256SUMS_wsl.txt` e com a tela. Kits: `kit_noticias_A.csv` 73321811…, `kit_concordancia_B.csv` 9460f4c5…;
- `pagina_B`: página 1.0.0 gravada só no WSL (`rotulagem_concordancia_B_v2.html`, f841229d…; modelo d228037c…; diretrizes v2:a1e400b6).

**Erro do Claude (21h36).** O usuário perguntou se B consegue baixar o CSV sem terminar. Pelo código do modelo v2 1.0.0, o botão só baixa com todas as frases completas; com frase faltando, mostra "Faltam N frases incompletas" e não baixa. As respostas anteriores (19h11 a 21h32) diziam que o trabalho parcial de B valeria, sem essa conferência. Proposta **PG1**: script que copia a página gerada para uma pasta nova e muda só o botão (com frase faltando, baixa `cd06_concordancia_B_v2_rotulado_parcial.csv`; completa, baixa o arquivo normal), sem mudar frases, ordem, formato do CSV, gerador nem modelo aprovados. Não aprovada.

**Decisão do usuário (23h05):** a avaliação de B fica pausada; o usuário vai conversar com o orientador em 03/12. A página 1.0.0 de B não deve ser enviada antes dessa decisão. PA1, B40, IA1 e PG1 continuam pendentes.

## 3.18 Mensagem ao orientador, justificativa do tamanho do padrão-ouro e envio (02/12/2026, 23h48, a 03/12/2026, 08h19)

**Pedido do usuário (23h48):** mensagem o mais sucinta possível ao orientador, com:
- os dados que já temos;
- a cobertura por fundo (CSV da N8cm, Parte 12);
- as opções do padrão-ouro com prós e contras, incluindo "eu + IA", que os artigos lidos já usam (seção 3.16).

Às 23h55 o usuário pediu para incluir por que os datasets prontos não entraram.

**Conteúdo da versão final (escrita pelo Claude e enviada pelo usuário):**
- **dados:** FNET dos 346 FIIs, com 67.635 documentos, dos quais 66.894 com texto validado; notícias de 26 portais, 37.521 no escopo principal;
- **cobertura:** 165 de 346 FIIs atingem 200 documentos, com mediana de 190 documentos por fundo; a falta se concentra nos fundos mais novos;
- **datasets prontos:** não existe dataset aberto de notícias de FIIs. O de manchetes do Hugging Face tem só 8 de 56.498 itens com código de FII. O corpus do FinBERTimbau exige pedido de acesso, que não foi feito. Os rotulados (Januário, Abilio e FinBERT-PT-BR) servem para o modelo, não para o corpus;
- **opções da cobertura;**
- **opções do padrão-ouro (1 a 3), com prós e contras,** entre elas a de A mais IA (seção 3.16);
- **proposta, nas palavras da mensagem:** "opção 3 agora + concordância com o Glaciano depois". Pela sugestão do Claude, o usuário rotula as 500 frases do FNET até sábado, e as 250 de notícias vêm depois.

**Perguntas respondidas (00h00 a 00h33):**
- a mediana de 190 é de documentos por fundo, somando FNET e notícias;
- as 500 frases do padrão-ouro são só do FNET; as notícias são um conjunto separado de 250 (seção 3.15);
- as notícias coletadas estão guardadas em WARC (`.warc.gz`, ISO 28500) na camada bruta, e o texto extraído está nas publicações `cd07b_textos_v1` a `v5`. A tabela de metadados liga cada notícia ao registro WARC (arquivo, posição, tamanho e id) e aos três sha256.

**Justificativa do tamanho (00h04):** 500 frases vêm do pré-registro de 14/11, que fixou a meta de precisão: acurácia de 0,80 com IC de cerca de ±0,035 (seção 3.8 da Parte 1).
- Com os pesos do sorteio estratificado, o efeito de desenho é de cerca de 1,20, e o n efetivo, de cerca de 418.
- Precisão por tamanho de amostra, para uma classe minoritária de 10% e acurácia de 0,80 (cálculo do Claude, aproximação normal):

| n | Margem da acurácia (com pesos) | Itens da classe minoritária | Margem da revocação dessa classe |
|---|---|---|---|
| 500 | ±0,038 | 46 | ±0,13 |
| 400 | ±0,043 | 37 | ±0,15 |
| 300 | ±0,050 | 28 | ±0,17 |
| 250 | ±0,054 | 23 | ±0,19 |
| 200 | ±0,061 | 18 | ±0,21 |

- **Leitura:** com menos frases, a acurácia geral ainda fica razoável, mas a medida por classe (por exemplo, a revocação de NEGATIVA, que é rara) perde precisão depressa. Reduzir o tamanho depois de começar seria desvio do pré-registro e teria de ser relatado [willroth2024bestlaid; lakens2024deviate].

**Envio (03/12, 08h19):** o usuário informou que enviou a mensagem. A decisão sobre PA1, B40, IA1, PG1 e as opções da cobertura aguarda a resposta do orientador. Enquanto isso, segue o que não depende dela (Parte 12, N8cn).

## 3.19 Página das 250 frases de notícia de A: gerador da página v2 1.1.0 (03/12/2026, 16h10 a 16h16)

**Pedido do usuário (16h10):** "Se voce tiver alguma codigo para ir pensando e rodando pode trabalhar." O Claude escolheu a página das notícias de A, que faltava no desenho aprovado: o kit de A tem 500 do FNET e 250 notícias (proposta de revisão do CD06; B1, diretrizes v2, N1a, N3a, N2, N4 e N5 aprovados em 02/12). Pela mudança registrada na seção 3.14, as notícias de A vêm depois dos 500 do FNET. O kit `kit_noticias_A.csv` foi publicado no sorteio de 02/12 (seção 3.17; 73321811…), mas o gerador 1.0.0 só aceitava os kits `calibracao_A`, `calibracao_B`, `padrao_A` e `concordancia_B`.

**Entrega:** `registros/2026-12-03/cd06_noticias_A_v110/`, conferida no espelho com `sha256sum -c` às 16h14:
- `gerar_html_cd06_v2.py` 1.1.0 (f42db071cfaf…);
- `modelo_cd06_v2.html`, igual (d228037ce99b…);
- diretrizes v2, iguais (a1e400b6daa2…);
- roteiro `rodar_cd06_noticias_A.sh` (c676c9d27b1e…), com `instalar`, `pagina_A` e `abrir`. O `instalar` guarda o gerador 1.0.0 (760e603094af…) em `archive/CD06_GERADOR_V2_R100_<data>/`;
- `INSTRUCOES_CD06_NOTICIAS_A.md` (1136bdbb2894…).

**O que muda:** só o kit `noticias_A` é acrescentado.
- Título "frases de notícia · anotador A" e CSV `cd06_noticias_A_v2_rotulado.csv`, com a coluna `kit` = `noticias_A`.
- A chave do navegador é própria, porque já incluía o nome do kit.
- Página em `registry/cd06_v2_pagina_noticias_A/`, só no WSL (D2). O espelho recebe só o manifesto da página.
- As perguntas, os rótulos, o FORA_DO_TEMA e as diretrizes não mudam.
- O CSV continua só completo; a PG1 segue pendente.

**Verificação:**
- self-test do gerador: 32 de 32 (eram 28);
- igualdade 1.0.0 × 1.1.0: página e informações idênticas nos 4 kits antigos;
- página no Chromium sem tela: CSV com o nome e o kit certos, chave do navegador própria, a página do kit de 500 sem efeito, progresso mantido ao recarregar e nenhum erro de JavaScript;
- ensaio do roteiro num projeto falso: 18 de 18. Cobre a instalação sobre o 1.0.0, a recusa sem SIM, a página só no WSL, o espelho sem texto, o kit diferente do manifesto, a pasta alterada e um gerador diferente instalado;
- mutações: 16 de 16 pegas. Na primeira rodada, "grava sem SIM" escapou, e o ensaio ganhou a resposta NAO.

**Efeito nos roteiros antigos:** o `abrir` da página do kit de 500 (`cd06_pagina_v2_v100`) continua funcionando. O `pagina_B` do `cd06_noticias_v100` passa a recusar, porque o gerador instalado é outro. A página de B já existe em `registry/cd06_v2_pagina_concordancia_B/` e não muda.

**Próximo passo do usuário:** `instalar` e `pagina_A`. Rotular as 250 notícias depois de terminar os 500 do FNET.

## 3.20 Rotulagem de A nos dois kits e documento para a reunião com o orientador (04/12/2026, 08h57 a 09h02)

**Mensagem do usuário (08h57):** "Estou fazendo as duas avaliacoes, vai demorar um pouco a de 500 e a de 250. Hoje terei uma reuniao com o meu orientador. Preciso da explicacao do que fizemos ate aqui a respeito da construcao do dataset. Coloque de uma forma explicativa e me forneca em um documento word."

**Ordem da rotulagem de A (para o artigo):** pela seção 3.14, as 250 frases de notícia viriam depois dos 500 do FNET. Pela mensagem, A está rotulando os dois kits no mesmo período. Os kits continuam separados (páginas e CSVs próprios); a ordem efetiva vai ser registrada quando os CSVs chegarem (horários dos arquivos). A ressalva da seção 3.14, de que a comparação entre fontes nos rótulos de A pode refletir a ordem, fica menor com a rotulagem intercalada.

**Documento entregue (cerca de 09h02):** `Construcao_dataset_sentimento_FIIs_2026-12-04.docx` (Word, 11 páginas; sha256 bf93eb6a0605…), enviado ao usuário e copiado para `registros/2026-12-04/`. Conteúdo:
- resumo em uma página, com a situação de cada etapa;
- objetivo, regras de 08/11 e fluxo (CD01/CD03, CD04, CD05, CD07b, 25, CD06, 26, 27);
- FNET: universo, identidade, coleta, extração e OCR, grupos, versões e frases, e as validações V-E0, V2', V4', V5', V8' e V9';
- notícias: por que não há dataset pronto, escolha dos portais pelo procedimento de revisão sistemática, coleta, limpeza (série V-N6 a V-N6d), páginas-casca (S5), cópias entre portais (S4b) e datas (V-N3', DT1);
- ligação ao fundo (25): V-N2 com a correção do "59", páginas com vários fundos, V-N8 por ano de início, V-N4 e V-N1;
- padrão-ouro: protocolo 26-A, calibração e diretrizes v2, amostras, justificativa dos 500 e as opções PA1, B40, B completo e IA1 (e PG1);
- confiabilidade, desvios e limitações, o que falta até o Zenodo e os pontos para decidir com o orientador;
- glossário e referências por nível (Information Sciences: [officioso2026financial]; Elsevier: [ball1988eventdate], [page2021prisma]; demais; nenhum preprint).

Todos os números vêm dos registros e das publicações conferidas; nenhum cálculo novo.
