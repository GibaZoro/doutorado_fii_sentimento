# Leitura: como trabalhos parecidos montam a anotação e o padrão-ouro

02/12/2026, 20h10 a 20h40. Pedido do usuário: trabalhos parecidos com o CD06 para ver como fazem a avaliação humana e o padrão-ouro, antes de decidir entre PA1, B40 e IA1. Complementa `claude/revisao_padrao_ouro_humano_ia_v1.md`.

## Resumo

Os conjuntos de sentimento financeiro revisados por pares usam de 3 a 16 anotadores humanos e medem a concordância num subconjunto que todos rotulam. Quando há divergência, eles fecham o rótulo por voto de maioria, por consenso com decisão do curador ou descartando os itens em disputa. Nenhum deles se apoia num único anotador. A IA aparece de dois jeitos: como pré-anotadora revisada por especialistas, com a concordância humana medida antes ou à parte, ou como rotuladora única, sem padrão-ouro humano.

## Tabela comparativa

A ordem segue a prioridade de periódicos: Information Sciences, outros Elsevier e depois os demais.

| Trabalho | Textos e unidade | Anotadores | Concordância relatada | Rótulo final | IA |
|---|---|---|---|---|---|
| [Officioso et al. 2026](https://doi.org/10.1016/j.ins.2026.123711), *Information Sciences* | 8.652 manchetes de 47 ações, 2019 a 2021 | nenhum | nenhuma; só a taxa de saídas em formato inválido, de 0 a 9,6% | inferido pela IA | Llama 3.1 8B, Mistral 7B e Vicuna 7B locais, sem exemplos, temperatura 0,7 |
| [Van de Kauter et al. 2015](https://doi.org/10.1016/j.eswa.2015.02.007) (não lido na íntegra), *Expert Systems with Applications* | notícias financeiras; expressões de sentimento explícito e implícito sobre empresas | não visto | não vista | não visto | não |
| [Malo et al. 2014](https://doi.org/10.1002/asi.23062), *JASIST* | cerca de 5.000 frases de notícias sobre empresas | 16 (3 pesquisadores e 13 mestrandos), 5 a 8 por frase, com fase piloto | 150 frases rotuladas pelos 16: 74,9% de concordância média por pares; medidas para vários avaliadores de 0,649 a 0,818 | voto de maioria, com subconjuntos por nível de acordo (100%: 2.259 frases; mais de 50%: 4.840) | não |
| [Sinha et al. 2022](https://doi.org/10.1002/asi.24634), *JASIST* (SEntFiN) | 10.753 manchetes; sentimento por entidade | 3 mestrandos, todos rotulam tudo, sem saber um do outro; treino com 35 e depois 100 manchetes e 15 casos ambíguos | só percentuais por pares: 80% a 98% conforme o par de classes | consenso; sem consenso, o curador (um dos autores) decide, em menos de 2% | não |
| [Takala et al. 2014](https://doi.org/10.63317/2qrzj4y7oo7e), LREC | 297 notícias da Reuters; documento, frase e conceito | 3 com conhecimento financeiro e de fora do projeto; 42 documentos pelos 3 e o resto por pares | na frase, 3 classes: Fleiss 0,72; Cohen por pares de 0,68 a 0,76 | conceitos em disputa descartados | não |
| [Balahur et al. 2010](https://arxiv.org/abs/1309.6202), LREC | 1.592 citações em notícias | 6, em 3 pares | abaixo de 50% na primeira rodada; cerca de 60% após separar a opinião sobre o alvo da notícia boa ou ruim; 81% no fim | 1.292 com acordo | não |
| [Montariol et al. 2023](https://doi.org/10.1007/978-3-031-23633-4_1), CCIS | 2.651 frases de relatórios anuais; 5 tarefas por frase, entre elas sentimento, objetividade e prospectiva | 13 mestrandos | 48 frases rotuladas por todos; Cohen médio de 0,37 no sentimento, 0,25 na objetividade e 0,33 na prospectiva | voto de maioria | não |
| [Tang et al. 2023](https://doi.org/10.18653/v1/2023.emnlp-main.956), EMNLP (FinEntity) | 979 trechos de notícias da Reuters; sentimento por entidade | 12 graduandos de Finanças ou Negócios, 3 por exemplo | Jaccard dos trechos marcados: 0,754 | só exemplos com marcação idêntica e Fleiss acima de 0,8; maioria | o ChatGPT só como modelo comparado |
| [Abilio et al. 2026](https://doi.org/10.5753/kdmile.2026.27465), KDMiLe | 719 frases de teleconferências de bancos brasileiros; 8 rótulos, um deles "não relevante" | 4 especialistas, todos rotulam tudo, depois de uma sessão de treino conjunta | Fleiss 0,66 nas 500 iniciais e 0,60 no final; alfa nominal 0,60 e ordinal 0,77 | maioria de pelo menos 3 de 4; sem maioria, a frase sai (169 de 500 na fase inicial) | dois modelos escolhem as frases por aprendizado ativo |
| [Lee et al. 2023](https://arxiv.org/abs/2301.09279) (preprint) | 10.000 comentários do StockTwits | 3 especialistas no conjunto semente, cerca de 30% | Cohen de 0,79 no conjunto semente | no resto, o anotador revisa ou aceita o rótulo do modelo | modelo pré-anota |
| [Liu et al. 2025](https://arxiv.org/abs/2504.02429) (preprint; não lido na íntegra) | textos do mercado de títulos | 7 doutorandos; 2 por item, um terceiro se divergem e um controle de qualidade | Fleiss de 0,82 a 0,87 entre especialistas; Cohen de 0,86 entre o GPT e o rótulo final | rótulo probabilístico | GPT pré-anota, com treino contra a ancoragem |
| [Kabalisa 2026](https://arxiv.org/abs/2604.05135) (preprint; não lido na íntegra) | raciocínio de sentimento financeiro | um único especialista revisor | nenhuma; declarado como limitação | não visto | IA gera, humano revisa |

## O que se repete

**Calibrar antes de anotar.** Os trabalhos treinam os anotadores numa rodada piloto e revisam as regras antes da anotação principal. O Financial PhraseBank teve fase piloto, o SEntFiN treinou com manchetes e casos ambíguos, e em Balahur et al. 2010 a concordância subiu de menos de 50% para 81% depois que a diretriz separou a opinião sobre o alvo da notícia boa ou ruim. A calibração A × B e a v2 seguem esse caminho.

**Medir a concordância num subconjunto comum.** Em vez de todos rotularem tudo, um pedaço é rotulado por todos: 150 frases pelos 16 anotadores em Malo et al., 42 documentos pelos 3 em Takala et al., 48 frases pelos 13 em Montariol et al. É o desenho do CD06, com B num subconjunto.

**Fechar o rótulo.** Há três caminhos: voto de maioria (Malo, Montariol, FinEntity), consenso com decisão do curador (SEntFiN, onde um dos autores decide) e descarte dos itens em disputa (Takala, FinEntity). A adjudicação pelo autor, prevista no 26-A, corresponde ao segundo caminho.

**Concordância baixa em relatórios.** Com 13 anotadores, Montariol et al. tiveram Cohen médio de 0,25 a 0,37 em sentimento, objetividade e prospectiva, as mesmas dimensões das Q3 a Q5. Os números da calibração com as diretrizes v1 não fogem do que a literatura relata.

**IA na anotação.** Nos trabalhos com IA e especialistas, a concordância humana é medida sem a IA (o conjunto semente de Lee et al.) ou entre especialistas que revisam a IA (Liu et al.). Liu et al. tratam a ancoragem com treino e um conjunto inicial rotulado sem ver o GPT. Officioso et al. usam a IA como rotuladora única para previsão, sem padrão-ouro humano citado no resumo.

**Anotador único.** O único caso achado é um preprint (Kabalisa 2026), que declara a falta de concordância como limitação e promete um segundo anotador.

## IA como anotadora em finanças

Dois trabalhos já estavam na bibliografia desde a decisão de 14/11 sobre o segundo anotador e respondem à pergunta de hoje. Em [Aguda et al. 2024](https://doi.org/10.63317/4oh42vhxfvci), na extração de relações em 3.598 frases de relatórios da SEC, o GPT-4 e o PaLM 2 superaram trabalhadores do MTurk por até cerca de 29%, mas nenhum modelo alcançou os especialistas: o melhor ficou em F1 de cerca de 0,69 e acurácia de cerca de 65% contra os rótulos deles. O GPT-4 concordou consigo mesmo com kappa de 0,95 entre duas rodadas, o que mostra que consistência da IA não é acerto. A conclusão dos autores é que a IA substitui anotadores não especialistas, mas não especialistas do domínio, e que a revisão por especialistas continua necessária nos itens em que a IA é menos confiável. Em [Romero et al. 2025](https://doi.org/10.5753/kdmile.2025.247742), a polaridade financeira atribuída por IA mudou conforme o perfil de investidor pedido no prompt: o perfil conservador puxou os rótulos para negativo. Isso pesa na Q4, cuja perspectiva é a do cotista. O estudo usou notícias em inglês e não fez anotação humana nova.

## Comparação com as regras do CD06

02/12/2026, 21h16 a 21h45. O usuário enviou os PDFs de Abilio et al. 2026, Aguda et al. 2024 e Officioso et al. 2026, lidos na íntegra.

| Critério | Abilio et al. 2026 | CD06 (26-A, diretrizes v2) |
|---|---|---|
| Anotadores | 4 especialistas | A e B (B1 ou B40), ou só A (PA1) |
| Preparação | uma sessão de treino conjunta; regras não publicadas em detalhe | calibração de 40 itens, reunião e diretrizes v2 escritas, com exemplos |
| Seleção das frases | por diversidade de agrupamentos e aprendizado ativo, não aleatória | sorteio estratificado, com pesos |
| Itens rotulados por mais de um | todos, pelos 4 | 150 + 50 (B1), 40 (B40) ou nenhum (PA1) |
| Concordância | Fleiss 0,60 no final | v1, calibração: Q2 a Q4 de 0,16 a 0,30, Q5 0,65; v2 ainda não medida |
| Critério fixado antes | não | kappa de pelo menos 0,60 em Q2 a Q5 |
| Intervalo de confiança | não | bootstrap |
| Itens sem acordo | saem do padrão-ouro | ficam, e o autor decide |
| Dados públicos | sim, no REDU | Zenodo, sem os textos |

**Onde o CD06 está à frente de Abilio et al.:** critério fixado antes, intervalo de confiança, amostra aleatória com pesos (o padrão-ouro representa o corpus), itens difíceis mantidos e regras escritas. Abilio et al. tiram do padrão-ouro as frases sem maioria, o que deixa de fora justamente as difíceis. O alfa nominal final deles (0,60) fica abaixo do mínimo de 0,67 para análises exploratórias que eles próprios citam de Krippendorff.

**Onde o CD06 fica atrás:** número de anotadores e tamanho da sobreposição. Abilio et al. medem a concordância em todas as frases, com 4 pessoas. Com a PA1, o CD06 ficaria sem nenhuma medida com as diretrizes v2, abaixo de todos os conjuntos revisados por pares desta leitura.

**Officioso et al. 2026:** nenhum rótulo humano. Os três modelos discordam muito em algumas manchetes: em "Why Loopring Is Up Over 620%", o Llama deu +0,94, o Mistral +0,8 e o Vicuna −0,8. O "melhor" extrator de sentimento foi escolhido pelo erro da previsão de preços. Na tabela deles, a base só com indicadores econômicos teve o menor RMSE no LSTM e no Transformer. Sem padrão-ouro, não há como saber se o sentimento foi bem medido. Qualquer opção do CD06, mesmo a PA1, fica à frente nesse ponto. O artigo é de previsão, e não de conjunto de dados.

**Aguda et al. 2024:** apoia a IA como triagem para especialistas, e não como padrão-ouro. A concordância dos especialistas do REFinD, usados como referência, não é relatada no artigo.

**Tempo:** em Abilio et al., os 4 especialistas levaram cerca de 3 meses nas 500 frases iniciais e 6 meses no total, porque não se dedicavam só à anotação.

## Para ler primeiro

1. Abilio et al. 2026: mesmo idioma, mesmo mercado, frases de divulgação.
2. Montariol et al. 2023: as mesmas dimensões das Q3 a Q5, com concordância baixa.
3. Sinha et al. 2022: 3 anotadores com o autor como curador, perto do desenho A + B.
4. Takala et al. 2014: subconjunto comum e pares no resto.
5. Liu et al. 2025: IA com especialistas e cuidado com a ancoragem.
6. Aguda et al. 2024: até onde a IA substitui anotadores em finanças.

Coverage: Abilio et al. 2026, Aguda et al. 2024 e Officioso et al. 2026 foram lidos nos PDFs enviados pelo usuário. Os outros artigos sem marca foram lidos por um resumo automático do texto completo, e não pelo texto em si; confira cada número no artigo antes de citá-lo. Os marcados "não lido na íntegra" foram vistos só pelo resumo, por um trecho do PDF ou pelos metadados.
