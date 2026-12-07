# Diretrizes de anotação das frases do FNET — versão 1 (proposta 26-A)

- **Data:** 14/11/2026.
- **Situação:** versão 1, para a rodada de calibração. Depois da calibração, as mudanças viram a versão 2, com cada alteração registrada.
- **Para quem:** os dois anotadores (A = autor; B = segundo anotador).
- **Como usar:** leia tudo antes da primeira sessão e deixe aberto durante a rotulagem. Na dúvida, siga a regra escrita. Se a regra não resolver, use INCERTO e escreva o motivo na observação.

> Os exemplos deste documento foram **inventados** para ilustrar as regras. Eles imitam o estilo dos relatórios de FIIs, mas não vêm da amostra que será rotulada.

---

## 1. O que você vai ver

Cada item mostra:
- **a frase em destaque**, que é a unidade a rotular;
- a frase anterior e a seguinte do mesmo documento, em cinza, só como contexto.

A página **não mostra** o nome do fundo, a data nem o tipo de documento. Isso é proposital: o rótulo deve depender só do que está escrito, e não do que você sabe sobre o que aconteceu depois com o fundo ou com o mercado.

Você responde **cinco perguntas**, nesta ordem:

| # | Pergunta | Quando responder |
|---|---|---|
| Q1 | A unidade é uma frase íntegra? | sempre |
| Q2 | Que tipo de conteúdo é? | só se Q1 = OK |
| Q3 | A frase é avaliativa ou factual? | só se Q1 = OK |
| Q4 | Para o cotista, é boa, ruim ou neutra? | só se Q1 = OK |
| Q5 | Fala do futuro? | só se Q1 = OK |

**Cada pergunta é independente das outras.** Não deixe a resposta de uma puxar a da outra. Por exemplo:
- um fato pode ser boa notícia (FACTUAL + POSITIVA);
- um aviso legal é AVISO_LEGAL em Q2, mas continua sendo uma frase inteira em Q1.

Em todas as perguntas existe **INCERTO**. Use-o com moderação e sempre com uma observação curta dizendo o que deixou você em dúvida.

---

## 2. Q1 — Segmentação: a unidade é uma frase íntegra?

Aqui só importa a fronteira da unidade: onde ela começa e onde termina. Não importa o conteúdo.

| Rótulo | Quando usar | Exemplo |
|---|---|---|
| **OK** | Começa e termina onde a frase, ou o item, começa e termina. Vale também para item de lista, nota de rodapé e aviso, desde que estejam completos | "A vacância física do portfólio encerrou o mês em 4,2%." |
| **CORTADA** | Falta um pedaço no início ou no fim, e ele está na unidade vizinha | "…encerrou o mês em 4,2%, enquanto a" (o resto está na seguinte) |
| **GRUDADAS** | Duas ou mais frases que deveriam estar separadas, ou texto de colunas e tabelas misturado | "A receita cresceu 3%. Fundo Garantidor de Créditos (FGC) Taxa de administração 1,0% a.a." |
| **ILEGIVEL** | Não dá para ler: letras espaçadas, codificação quebrada, lixo de OCR | "C o n s i d e r a o s a t i v o s…" |

**Regras:**
- **Lição da V8:** nota de rodapé, item de lista e aviso legal completos são **OK** em Q1. O tipo desse conteúdo é respondido em Q2.
- Se Q1 ≠ OK, as perguntas Q2 a Q5 ficam bloqueadas. A unidade sai das análises de conteúdo.

---

## 3. Q2 — Tipo de conteúdo

| Rótulo | Definição | Sinais típicos | Exemplo |
|---|---|---|---|
| **CORPO** | Texto corrido do documento: o relato, a explicação ou o comentário da gestão sobre o fundo, os ativos, o mercado ou os eventos | parágrafos, frases com sujeito e verbo | "Em outubro, o fundo concluiu a renovação do contrato com o locatário do galpão de Cajamar." |
| **NOTA_FONTE** | Nota de rodapé, fonte, legenda de gráfico ou observação sob tabela | começa com "\*", "¹", "(1)", "Fonte:", "Obs.:", "Nota:"; explica um número de outro lugar | "\*Considera a distribuição anunciada em 30/10, paga em 14/11." |
| **ITEM_LISTA** | Item de lista que **não** é uma frase completa: nome, termo ou enumeração sem verbo principal | marcador (•, –, (i), a)) seguido de nome ou expressão | "(ii) Alienação fiduciária das cotas da SPE;" |
| **DEFINICAO** | Glossário ou definição de termo | "Termo: o que significa"; "X refere-se a…"; "Entende-se por…" | "ABL – Área Bruta Locável: área disponível para locação." |
| **AVISO_LEGAL** | Texto padrão de advertência ou responsabilidade, igual em muitos documentos | "Rentabilidade passada…"; "Leia o regulamento…"; "Não há garantia…" | "A rentabilidade obtida no passado não representa garantia de rentabilidade futura." |
| **OUTRO** | Nenhum dos anteriores: endereço, contato, assinatura, instrução de procedimento sem conteúdo | — | "Dúvidas podem ser enviadas para o e-mail de relações com investidores." |

**Regras de decisão:**
1. **Item de lista que é uma frase completa → CORPO.** Lição dos itens 40 e 42 da rodada 2. Exemplo: "• O ativo encerrou o mês com 92% de ocupação e diária média de R$ 280." O marcador não muda o tipo.
2. **"Termo: frase completa" sobre um ativo ou um evento → CORPO.** Exemplo: "Edifício Paulista: o locatário comunicou a desocupação parcial de dois andares." O que vem depois dos dois-pontos relata um fato.
3. **"Termo: definição" → DEFINICAO.** Exemplo: "Cap rate: razão entre a receita anual e o valor do imóvel."
4. **"Rótulo: valor", sem frase → ITEM_LISTA.** Exemplos: "Garantias: alienação fiduciária do imóvel."; "Taxa: IPCA + 7,0% a.a."
5. **Nota que explica um número → NOTA_FONTE**, mesmo que seja uma frase completa e longa.
6. **Aviso legal → AVISO_LEGAL**, mesmo dentro de um parágrafo do corpo.

---

## 4. Q3 — Subjetividade: avaliativa ou factual?

A pergunta é se o autor do texto, normalmente a gestora, **expressa uma avaliação, opinião, expectativa, intenção ou juízo**: um "estado privado", que não é diretamente verificável [wiebe2005annotating].

| Rótulo | Quando usar | Exemplos |
|---|---|---|
| **AVALIATIVA** | Há palavra ou construção que avalia ("sólido", "positivo", "desafiador", "satisfatório", "abaixo do esperado"), opinião ("acreditamos", "entendemos", "avaliamos que"), expectativa ou intenção ("esperamos", "pretendemos", "estamos confiantes"), ou juízo comparativo de valor ("resultado expressivo") | "A gestão avalia de forma positiva a renegociação, que reforça a previsibilidade das receitas." · "Seguimos confiantes na recuperação da ocupação ao longo do próximo semestre." |
| **FACTUAL** | Relata fatos, números, eventos ou procedimentos, sem linguagem de avaliação | "A vacância física passou de 6,1% para 4,2% no mês." · "A assembleia foi convocada para 10 de dezembro." |

**Regras de decisão:**
1. **Basta uma expressão avaliativa da gestão para a frase ser AVALIATIVA.** Exemplo: "O fundo apresentou um **robusto** resultado de R$ 0,85 por cota."
2. **Números bons ou ruins não tornam a frase avaliativa.** "A inadimplência caiu para zero." é FACTUAL. A polaridade vai para a Q4.
3. **Opinião de terceiros relatada é avaliativa.** Exemplo: "A agência de rating considera a operação de baixo risco." Isso vale quando o relato expressa a avaliação de alguém.
4. **Projeção numérica da gestão** ("estimamos distribuir entre R$ 0,80 e R$ 0,85") é AVALIATIVA, porque é expectativa, e PROSPECTIVA em Q5.
5. **Avisos legais e definições são, em geral, FACTUAL**, mesmo que falem de risco.
6. **Lição da V7:** frase de fato ou de texto legal não vira AVALIATIVA só porque o assunto é importante.

---

## 5. Q4 — Polaridade para o cotista

**Perspectiva:** o cotista que tem cotas do fundo [malo2014; takala2014goldstandard]. A pergunta é se o que a frase diz tende a **melhorar** (POSITIVA) ou **piorar** (NEGATIVA) o retorno ou o risco do cotista. **Use só a informação da frase** e do contexto imediato. Não especule com conhecimento prévio sobre o fundo, o mercado ou o que aconteceu depois.

| Rótulo | Quando usar | Exemplos |
|---|---|---|
| **POSITIVA** | Indica efeito favorável: receita, ocupação ou distribuição maiores; vacância, inadimplência ou despesas menores; contrato novo ou renovado; reajuste acima da inflação; venda com lucro; melhora de rating | "O fundo assinou novo contrato de locação de 10 anos para o galpão vago." |
| **NEGATIVA** | Indica efeito desfavorável: desocupação, inadimplência, rescisão, queda de receita ou distribuição, despesa extraordinária, litígio relevante, rebaixamento | "O locatário do Edifício Faria Lima comunicou a rescisão antecipada do contrato." |
| **NEUTRA** | Sem implicação favorável nem desfavorável na própria frase: descrição, definição, procedimento, aviso legal, evento sem direção indicada | "A assembleia geral extraordinária será realizada de forma virtual." |
| **MISTA** | Traz os dois lados em proporções parecidas | "A receita de locação caiu 2%, mas a vacância recuou para 3%." |

**Regras de decisão:**
1. **Fato também tem polaridade.** "A vacância caiu para 3%." é FACTUAL e POSITIVA.
2. **Evento sem direção indicada → NEUTRA.** Exemplos: "O fundo adquiriu um imóvel em Campinas." Ou: "Haverá nova emissão de cotas." Se a frase disser o efeito ("aquisição com cap rate de 9%, acima da média da carteira"; "a emissão diluirá…"), siga o que está escrito.
3. **O que é bom para outra parte só conta se a frase ligar ao cotista.** Um inquilino que expande a sede é neutro, a menos que a frase diga que ele alugará mais área do fundo.
4. **Mesma direção com intensidades diferentes:** escolha a direção. Use MISTA só quando houver dois lados de verdade.
5. **Frase avaliativa negativa sobre o mercado sem efeito no fundo:** "O cenário macroeconômico segue desafiador." é NEGATIVA, porque é ruim para o cotista em geral. Se a frase disser que o fundo está protegido ("…mas a carteira segue sem inadimplência"), use MISTA ou a direção que prevalecer.
6. **Avisos legais, definições e notas técnicas → NEUTRA**, salvo se informarem um fato com direção.

---

## 6. Q5 — Orientação temporal: fala do futuro?

| Rótulo | Quando usar | Exemplos |
|---|---|---|
| **PROSPECTIVA** | Fala do que vai ou pode acontecer: expectativa, plano, estimativa, guidance, intenção, cronograma futuro [li2010fls] | "Esperamos concluir a venda no primeiro trimestre." · "A distribuição dos próximos meses deverá ficar entre R$ 0,80 e R$ 0,85." · "O pagamento ocorrerá em 15/12." |
| **NAO_PROSPECTIVA** | Relata o passado ou o presente, ou descreve algo atemporal | "No mês, o fundo distribuiu R$ 0,82 por cota." · "ABL é a área bruta locável." |

**Regras de decisão:**
1. **Sinais típicos de futuro:** futuro do presente ("ocorrerá", "será"), "deverá", "esperamos", "estimamos", "pretendemos", "prevê", "nos próximos", datas futuras em relação ao texto e "guidance".
2. **Aviso legal sobre o futuro** ("rentabilidade passada não garante rentabilidade futura") é NAO_PROSPECTIVA. É uma advertência padrão, não uma previsão.
3. **Frase com passado e futuro:** é PROSPECTIVA se a parte sobre o futuro for uma expectativa ou um plano do fundo.

---

## 7. Casos difíceis já vistos nas auditorias

| Situação | Q1 | Q2 | Q3 | Q4 | Q5 |
|---|---|---|---|---|---|
| "\*\*Yield anualizado considera a distribuição por cota no mês multiplicada por 12…" | OK | NOTA_FONTE | FACTUAL | NEUTRA | NAO_PROSPECTIVA |
| "• Análise do segmento de mercado e da região geográfica;" | OK | ITEM_LISTA | FACTUAL | NEUTRA | NAO_PROSPECTIVA |
| "• Atmosfera: o ativo encerrou o mês com 87% de ocupação e diária média de R$ 261." | OK | CORPO | FACTUAL | POSITIVA ou NEUTRA, conforme o contexto indique melhora | NAO_PROSPECTIVA |
| "Absorção Bruta: demonstra toda a ocupação que ocorreu dentro do período." | OK | DEFINICAO | FACTUAL | NEUTRA | NAO_PROSPECTIVA |
| "A rentabilidade divulgada não é líquida de impostos." | OK | AVISO_LEGAL | FACTUAL | NEUTRA | NAO_PROSPECTIVA |
| "C o n s i d e r a a a l i e n a ç ã o…" | ILEGIVEL | — | — | — | — |

Na linha "Atmosfera", se a frase não disser se 87% é melhor ou pior que antes, use NEUTRA. Se o contexto imediato disser ("acima do mês anterior"), use POSITIVA.

---

## 8. Como trabalhar

- **Sessões de no máximo 1 hora**, com pausa. A fadiga aumenta a inconsistência.
- **Não volte para mudar rótulos** de sessões anteriores, exceto para corrigir um clique errado. Nesse caso, escreva "correção de clique" na observação.
- **Não consulte o outro anotador** durante a rotulagem. A conversa só acontece na reunião de calibração e na adjudicação.
- **Não use ferramentas automáticas** (busca, LLM, tradutor) para decidir rótulos.
- **Calibração (40 frases):**
  1. cada um rotula sozinho;
  2. depois, os dois comparam as divergências numa reunião;
  3. cada mudança de regra é registrada e entra na versão 2 destas diretrizes, antes da rotulagem principal.

---

## 9. Registro de versões

| Versão | Data | Mudança |
|---|---|---|
| v1 | 14/11/2026 | Primeira versão, a partir da proposta 26-A e das lições da V7 e da V8 |
