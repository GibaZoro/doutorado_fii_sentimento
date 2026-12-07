# Diretrizes de anotação das frases (FNET e notícias) — versão 2 (proposta 26-A)

- **Data:** 02/12/2026.
- **Situação:** para "ok". Substitui a versão 1 (14/11/2026) na rotulagem do padrão-ouro e da subamostra de concordância.
- **Para quem:** os dois anotadores (A = autor; B = segundo anotador).
- **Como usar:** leia tudo antes da primeira sessão e deixe aberto durante a rotulagem. Na dúvida, siga a regra escrita. Se a regra não resolver, use INCERTO e escreva o motivo na observação.

**De onde vêm as mudanças:**
- calibração A × B com 40 frases do FNET (registro, Parte 10, seção 3.10);
- reunião A + B de 01/12 (seção 3.11);
- pontos D1 a D6, decididos em 02/12 (seção 3.12);
- itens E1 a E3 da proposta de revisão do CD06 (`proposta_cd06_revisao_pacote_b_v1.md`, 02/12), com as regras próprias das notícias.

A tabela da seção 10 lista cada mudança.

**Sobre os exemplos:**
- os marcados **[calibração A n]** são frases reais de documentos públicos do FNET, do item n da calibração. Essas 40 frases ficam fora do padrão-ouro, então podem servir de exemplo;
- os exemplos de notícia foram **inventados**, porque os textos das notícias não saem do arquivo privado;
- os demais exemplos também são inventados.

---

## 1. O que você vai ver

Cada item mostra:
- **a frase em destaque**, que é a unidade a rotular;
- a frase anterior e a seguinte do mesmo texto, em cinza, só como contexto.

**Há dois tipos de texto:**
- **frases do FNET:** relatórios, fatos relevantes e comunicados dos fundos;
- **frases de notícias:** textos de portais. Toda frase de notícia cita pelo menos um fundo pelo código (por exemplo, "XPTO11"). O código fica visível na frase.

A página **não mostra** a fonte, a data nem o tipo de documento. Isso é proposital: o rótulo deve depender só do que está escrito, e não do que você sabe sobre o que aconteceu depois com o fundo ou com o mercado.

Você responde **cinco perguntas**, nesta ordem:

| # | Pergunta | Quando responder |
|---|---|---|
| Q1 | A unidade é uma frase íntegra? | sempre |
| Q2 | Que tipo de conteúdo é? | só se Q1 = OK |
| Q3 | A frase é avaliativa ou factual? | só se Q1 = OK e Q2 ≠ FORA_DO_TEMA |
| Q4 | Para o cotista, é boa, ruim ou neutra? | só se Q1 = OK e Q2 ≠ FORA_DO_TEMA |
| Q5 | Fala do futuro? | só se Q1 = OK e Q2 ≠ FORA_DO_TEMA |

**Cada pergunta é independente das outras.** Não deixe a resposta de uma puxar a da outra:
- um fato pode ser boa notícia (FACTUAL + POSITIVA);
- um aviso legal é AVISO_LEGAL em Q2, mas continua sendo uma frase inteira em Q1.

Em todas as perguntas existe **INCERTO**. Use-o só em dúvida real, sempre com uma observação curta dizendo o que faltou para decidir.

---

## 2. Q1 — Segmentação: a unidade é uma frase íntegra?

Só importa a fronteira da unidade: onde ela começa e onde termina. O conteúdo não importa.

| Rótulo | Quando usar |
|---|---|
| **OK** | Começa e termina onde a frase, ou o item, começa e termina. Vale também para item de lista, nota e aviso completos |
| **CORTADA** | Começa ou termina no meio de outra frase, ou depende de um trecho que falta |
| **GRUDADAS** | Trechos de partes diferentes do texto juntados numa unidade: duas frases que deveriam estar separadas, título colado na frase seguinte, texto de colunas ou de tabela misturado |
| **ILEGIVEL** | Não dá para ler: letras espaçadas, codificação quebrada, lixo de OCR |

**Regras:**
1. **Título ou chamada colada numa frase → GRUDADAS.** Exemplo [calibração A 3]: "Gerar renda recorrente de aluguel através da locação de um portfólio diversificado de ativos imobiliários No mês de junho, houve 3 (três) movimentações comerciais no portfólio do Fundo." O primeiro trecho é o objetivo do fundo, de outra parte do documento.
2. **Frase que começa no meio → CORTADA.** Exemplo [calibração A 19]: "17.329.029/0001-14 ("Fundo"), comunica aos cotistas do Fundo…". O início, com o nome do fundo, ficou na unidade anterior.
3. **Frase que depende de um trecho que falta → CORTADA.** Exemplo [calibração A 27]: "20% sobre o excedente de 110% da média do CDI." Não se sabe do que são os 20%; a primeira parte ficou em outra unidade.
4. Nota, item de lista e aviso legal completos são **OK** em Q1. O tipo de conteúdo é respondido em Q2.
5. Se Q1 ≠ OK, Q2 a Q5 ficam bloqueadas, e a unidade sai das análises de conteúdo.

---

## 3. Q2 — Tipo de conteúdo

| Rótulo | Definição |
|---|---|
| **CORPO** | Texto corrido: o relato, a explicação ou o comentário sobre o fundo, os ativos, o mercado ou os eventos |
| **NOTA_FONTE** | Nota que explica um cálculo, uma metodologia ou de onde vem um número: nota numerada ou com asterisco, "Fonte:", legenda |
| **ITEM_LISTA** | A unidade é ela mesma um item de lista: começa com marcador ("•", "–", "i)", "ii)", "a)") ou é um fragmento terminado em ";" |
| **DEFINICAO** | Linha "rótulo: valor"; glossário ("X é…", "Entende-se por…"); descrição de uma linha do próprio fundo |
| **AVISO_LEGAL** | Texto-padrão de advertência: ausência de garantia, exclusão de responsabilidade, risco do investimento, imposto, procedimento padrão de assembleia |
| **OUTRO** | Instrução de navegação ou de acesso a documento, contato, endereço, assinatura, chamada para outra matéria |
| **FORA_DO_TEMA** | A frase não trata de FII, imóveis, crédito imobiliário, mercado financeiro nem economia |

**Regras de decisão:**
1. **ITEM_LISTA é só o item em si.** Ele começa com marcador ou é um fragmento terminado em ";", mesmo que seja uma frase completa.
   - Exemplos [calibração A 17]: "• Para avaliação do desempenho de fundo(s) de investimento(s), é recomendável uma análise de, no mínimo, 12 (doze) meses."; [calibração A 21]: "Posições estratégicas - foco maior no longo prazo;"; [calibração A 32]: "ii) Recebeu, em 26 de abril de 2021, o acórdão da DRJ…".
   - **Mudança da v1:** antes, item de lista que era frase completa ia para CORPO.
2. **Enumeração dentro de uma frase completa → CORPO.** Exemplos [calibração A 1]: "A operação possui como garantia (i) alienação fiduciária do terreno e benfeitorias; (ii) alienação fiduciária de cotas da SPE; (iii) cessão fiduciária dos recebíveis."; [calibração A 35]: "Foi realizada, ainda, uma nova assembleia… para deliberar quanto à seguinte ordem do dia: (i)…".
3. **Linha "rótulo: valor", sem frase depois dos dois-pontos → DEFINICAO.**
   - Exemplo [calibração A 31]: "Garantias : Alienação fiduciária dos imóveis objeto do financiamento, cessão fiduciária dos recebíveis da carteira, 20% de subordinação…".
   - Vale também para linha de tabela numa notícia (inventado): "XPTO11: dividendo de R$ 0,95 por cota."
   - **Mudança da v1:** antes, ia para ITEM_LISTA.
4. **"Termo: frase completa" que relata um fato, sem marcador no início → CORPO** (regra da v1, mantida). Exemplo (inventado): "Edifício Paulista: o locatário comunicou a desocupação parcial de dois andares." Com marcador no início, vale a regra 1: "• Atmosfera: o ativo encerrou o mês com 87% de ocupação." é ITEM_LISTA.
5. **Descrição de uma linha do próprio fundo → DEFINICAO.** Exemplo [calibração A 12]: "Fundo Multiestratégia imobiliária focado em geração de renda de longo prazo."
6. **Explicação de um indicador ou comparação com índice, dentro do texto corrido → CORPO.** Exemplos [calibração A 26]: "O índice LTV (loan-to-value) compreende o saldo devedor do CRI em relação ao valor do imóvel em garantia."; [calibração A 22]: "Este retorno é comparado ao Índice de Fundos Imobiliários… (IFIX), que possui metodologia comparável."
7. **Nota numerada que explica um cálculo → NOTA_FONTE.** Exemplo [calibração A 7]: "10. Rentabilidade total da cota patrimonial calculada pela variação do Valor patrimonial da cota…".
8. **Texto-padrão de advertência → AVISO_LEGAL**, mesmo dentro de um parágrafo. Inclui:
   - **ausência de garantia** [calibração A 8]: "A CSHG não garante a veracidade e integridade das informações e dos dados…"; [calibração A 30]: "Os dados acima consistem em uma estimativa e não asseguram ou sugerem a existência de garantia de resultados…";
   - **risco do investimento** [calibração A 24]: "O investimento do fundo de investimento de que trata este material apresenta riscos para o investidor.";
   - **procedimento padrão** [calibração A 14]: "A participação dos investidores na AGO pode ocorrer de forma presencial ou não presencial…";
   - **em notícia** (inventado): "Este conteúdo não constitui recomendação de investimento."
9. **Instrução de navegação ou de acesso → OUTRO.**
   - Exemplo [calibração A 29]: "Para acesso ao Prospecto Preliminar, acessar https://… (neste website, clicar em "Fundos"…".
   - Em notícia, a chamada para outra matéria ou para newsletter também é OUTRO (inventado): "Leia também: os FIIs mais recomendados de dezembro."
10. **FORA_DO_TEMA: assunto alheio a FII, imóveis, crédito imobiliário, mercado financeiro e economia.**
   - Exemplo [calibração A 34]: "Já no Brasil, a campanha de vacinação ganhou corpo ao longo do mês, com a média móvel semanal de novas doses aplicadas superando a marca de 1 milhão por dia na última semana de abril."
   - **Câmbio, juros, inflação e atividade econômica estão no tema** [calibração A 15].
   - Com FORA_DO_TEMA, não responda Q3 a Q5. A frase fica fora do padrão-ouro de sentimento.
   - Não use INCERTO para isso. INCERTO fica para dúvida real sobre o rótulo.

---

## 4. Q3 — Subjetividade: avaliativa ou factual?

A pergunta é se o autor da frase, ou alguém citado nela, **expressa uma opinião, um julgamento, uma recomendação, uma expectativa ou uma interpretação própria** [wiebe2005annotating]. O autor é a gestora, no FNET, ou o jornalista, na notícia.

| Rótulo | Quando usar |
|---|---|
| **AVALIATIVA** | Há marca explícita de que é opinião ou juízo: verbo de opinião ("acreditamos", "entendemos", "avaliamos", "nos parece"), recomendação ("é recomendável", "recomendamos", "vale a pena"), expectativa ou intenção ("esperamos", "pretendemos", "estamos confiantes"), interpretação com ressalva ("podem ajudar a explicar", "tende a", "parece") |
| **FACTUAL** | Afirmação apresentada como fato, número, evento ou procedimento, **mesmo que favorável, crítica ou promocional** |

**Regras de decisão:**
1. **Sem marca explícita de opinião, é FACTUAL.** Isso vale também para afirmações fortes apresentadas como fato.
   - Crítica apresentada como fato [calibração A 2]: "As decisões, portanto, não só deixaram de atender os reais interesses do Fundo e dos demais cotistas minoritários…".
   - Descrição promocional [calibração A 28]: "A Petlove é a principal plataforma dedicada ao mercado pet no Brasil, combinando liderança…".
   - Explicação apresentada como fato [calibração A 11]: "São as primeiras a receber amortizações e juros, e, por isso, possuem menor risco e menor remuneração.".
   - Relato de mercado [calibração A 15]: "…a tendência de depreciação do dólar no mercado internacional… que tem favorecido as moedas emergentes…".
   - Decisão relatada [calibração A 13]: "…a gestão optou por manter o guidance com uma faixa de distribuição, considerando um piso e um teto.".
   - **Mudança da v1:** antes, bastava uma palavra avaliativa ("robusto", "sólido"). Agora a palavra avaliativa sozinha não basta; é preciso a marca de opinião, recomendação, expectativa ou interpretação.
2. **Recomendação → AVALIATIVA.** Exemplo [calibração A 17]: "…é recomendável uma análise de, no mínimo, 12 (doze) meses."
3. **Interpretação com ressalva → AVALIATIVA.** Exemplo [calibração A 25]: "Algumas questões específicas dos FIIs e seus ativos podem ajudar a explicar essa performance pior do IFIX…"
4. **Opinião em primeira pessoa → AVALIATIVA.** Exemplos [calibração A 20]: "…entendemos que não estaríamos prejudicando os índices atuais de alavancagem do TRXF11."; [calibração A 6]: "…para o investidor de FIIs entendemos que há excelentes oportunidades…".
5. **Opinião de terceiro citado → AVALIATIVA.** Vale para gestor, analista ou agência de rating citados na notícia. Exemplo (inventado): "Para o analista da corretora, o XPTO11 está barato em relação aos pares." Já o relato de um fato atribuído a alguém é FACTUAL (inventado): "Segundo a gestora, a vacância do XPTO11 caiu para 3%."
6. **Aviso legal e definição → FACTUAL** [calibração A 8, A 24 e A 30; decisão D1].
7. **Projeção numérica da gestão** ("estimamos distribuir entre R$ 0,80 e R$ 0,85") é AVALIATIVA, porque é expectativa, e PROSPECTIVA em Q5.

---

## 5. Q4 — Polaridade para o cotista

**Perspectiva:** quem tem cotas do fundo de que a frase trata [malo2014; takala2014goldstandard]. A pergunta é se o que a frase diz tende a **melhorar** (POSITIVA) ou **piorar** (NEGATIVA) o retorno ou o risco desse cotista: a renda distribuída, o valor da cota ou do patrimônio, o risco do investimento. Use só a informação da frase e do contexto imediato. Não use o que você sabe sobre o fundo, o mercado ou o que aconteceu depois.

| Rótulo | Quando usar |
|---|---|
| **POSITIVA** | A frase relata um **fato concreto favorável** ao cotista, mesmo sem palavra avaliativa |
| **NEGATIVA** | A frase relata um **fato concreto desfavorável** ao cotista |
| **NEUTRA** | Sem fato concreto com direção |
| **MISTA** | A frase tem um lado favorável e outro desfavorável |

**Regras de decisão:**
1. **Fato concreto com direção → POSITIVA ou NEGATIVA.** Exemplos:
   - expansão da área locável [calibração A 9]: "Esta expansão é formada por um galpão único com ~205 mil m² de área total do terreno e ~79 mil m² de área bruta locável." → POSITIVA;
   - inquilino líder de mercado [calibração A 28] → POSITIVA;
   - câmbio favorável [calibração A 15] → POSITIVA;
   - decisões contra os cotistas minoritários [calibração A 2] → NEGATIVA;
   - decisão de órgão julgador contra o fundo [calibração A 32]: "…o acórdão da DRJ, que, por unanimidade de votos, julgou improcedente todas as impugnações apresentadas pelo Fundo…" → NEGATIVA.
2. **NEUTRA quando não há fato concreto com direção:**
   - **número isolado, sem referência para comparar** [calibração A 10]: "O LTV inicial médio da operação é de 31%."; [calibração A 23]: "O dividendo será pago em 14/02 e representa um dividend yield (DY) de 9,74% a.a. sobre a cota de fechamento do mês.";
   - **definição** [calibração A 26];
   - **aviso legal** [calibração A 8, A 30 e A 24; decisão D2]. Texto-padrão repetido em todo relatório não conta como polaridade;
   - **decisão de rotina** [calibração A 13];
   - **garantia de que nada piora** [calibração A 20];
   - **descrição de garantias** [calibração A 1 e A 18; decisão D3]: "A operação possui como garantia carteira de recebíveis imobiliários…". POSITIVA só quando a frase relata **reforço ou melhora** de garantia;
   - **intenção, esforço ou otimismo sem fato concreto** [calibração A 4, A 6 e A 20; decisão D4]: "A proposta procura… buscar solução que gere o maior valor para os investidores.";
   - **avaliação genérica do mercado, otimista ou pessimista, sem fato concreto** (inventado): "O cenário para os FIIs segue desafiador.";
   - **evento sem direção indicada** (regra da v1, mantida). Exemplos (inventados): "O fundo adquiriu um imóvel em Campinas."; "Haverá nova emissão de cotas." Se a frase disser o efeito ("aquisição com cap rate acima da média da carteira"; "a emissão diluirá…"), siga o que está escrito.
3. **MISTA quando há dois lados.** Exemplos:
   - [calibração A 11]: "…possuem menor risco e menor remuneração.";
   - [calibração A 38]: "Com relação à comercialização do ativo desocupado, informamos que a Rio Bravo e a Colliers seguem envidando os melhores esforços…" (ativo desocupado, com busca de solução).
4. **INCERTO quando a direção depende de contexto que não está na frase.** Exemplo [calibração A 33]: "O volume emitido no mercado de CRI em abril foi de R$2,5bi (-10% MoM / -39% YoY), totalizando 43 operações." Não dá para saber se a queda das emissões é boa ou ruim para o cotista.
5. **Mesma direção com intensidades diferentes:** escolha a direção. Use MISTA só quando houver dois lados de verdade (regra da v1, mantida).
6. **Recomendação ou avaliação de terceiro sobre o próprio fundo citado, com direção → POSITIVA ou NEGATIVA.** Vale para analista, casa de análise ou agência de rating. Exemplos (inventados): "A corretora recomendou a compra do XPTO11." → POSITIVA; "A agência rebaixou a nota do CRI da carteira." → NEGATIVA. Otimismo genérico e intenção da gestão continuam NEUTRA (regra 2).
7. **Frase de notícia que cita mais de um fundo:** a polaridade é para os cotistas dos fundos citados [sinha2022sentfin].
   - Mesma direção para todos: use essa direção.
   - Direções opostas: use MISTA. Exemplo (inventado): "O XPTO11 subiu 3% e o ABCD11 caiu 4% na semana."
   - Fundo citado só como referência ("…como o XPTO11 já havia feito em 2023"): a polaridade é para o fundo principal da frase.
8. **Movimento de preço da cota na notícia é fato com direção.** Exemplo (inventado): "As cotas do XPTO11 caíram 5% após o anúncio." → NEGATIVA.
9. **O que é bom para outra parte só conta se a frase ligar ao fundo.** Um inquilino que expande a sede é NEUTRA, a menos que a frase diga que ele alugará mais área do fundo.

---

## 6. Q5 — Orientação temporal: fala do futuro?

| Rótulo | Quando usar |
|---|---|
| **PROSPECTIVA** | A frase trata do que vai acontecer ou do que está planejado: expectativa, plano, estimativa, guidance, cronograma futuro [li2010fls] |
| **NAO_PROSPECTIVA** | Relata o passado ou o presente, descreve um estado permanente ou algo atemporal |

**Regras de decisão:**
1. **Sinais típicos de futuro** (regra da v1, mantida): futuro do presente ("ocorrerá", "será"), "deverá", "esperamos", "estimamos", "pretendemos", "prevê", "nos próximos", datas futuras em relação ao texto e "guidance".
2. **Plano ou faixa futura → PROSPECTIVA.** Exemplos [calibração A 13]: "…optou por manter o guidance com uma faixa de distribuição…"; [calibração A 23]: "O dividendo será pago em 14/02…"; [calibração A 39]: "As Novas condições das locações somente passarão a vigorar após o termino do prazo originalmente previsto…".
3. **Estado permanente → NAO_PROSPECTIVA.** Exemplo [calibração A 24]: "O investimento… apresenta riscos para o investidor."
4. **Consequência já ocorrida → NAO_PROSPECTIVA.** Exemplo [calibração A 2]: "As decisões… deixaram de atender os reais interesses do Fundo…".
5. **Garantia sobre o presente → NAO_PROSPECTIVA,** mesmo com verbo no condicional. Exemplo [calibração A 20]: "…entendemos que não estaríamos prejudicando os índices atuais de alavancagem…".
6. **Aviso legal sobre o futuro** ("rentabilidade passada não garante rentabilidade futura") → NAO_PROSPECTIVA. É advertência padrão, não previsão (regra da v1, mantida).
7. **Frase com passado e futuro:** é PROSPECTIVA se a parte sobre o futuro for uma expectativa ou um plano (regra da v1, mantida).

---

## 7. Notícias: cuidados próprios

1. **Quem é o autor:** o jornalista. Gestores, analistas e entrevistados são terceiros citados. Opinião citada é AVALIATIVA (Q3, regra 5). Recomendação de terceiro sobre o fundo citado tem direção (Q4, regra 6).
2. **Título e intertítulo grudados na frase → GRUDADAS** (Q1, regra 1).
3. **Propaganda do portal, "Leia também" e chamadas → OUTRO** (Q2, regra 9). A limpeza tirou a maior parte, mas pode sobrar alguma.
4. **Lista de fundos com números** ("XPTO11: R$ 0,95") → DEFINICAO (Q2, regra 3). A polaridade segue a Q4: número isolado é NEUTRA.
5. **Não pesquise o fundo nem a notícia.** Rotule só pelo que está na página.

---

## 8. Casos de referência

| Situação | Q1 | Q2 | Q3 | Q4 | Q5 |
|---|---|---|---|---|---|
| [A 3] objetivo do fundo colado na frase seguinte | GRUDADAS | — | — | — | — |
| [A 27] "20% sobre o excedente de 110% da média do CDI." | CORTADA | — | — | — | — |
| [A 8] "A CSHG não garante a veracidade…" | OK | AVISO_LEGAL | FACTUAL | NEUTRA | NAO_PROSPECTIVA |
| [A 24] "O investimento… apresenta riscos para o investidor." | OK | AVISO_LEGAL | FACTUAL | NEUTRA | NAO_PROSPECTIVA |
| [A 17] "• … é recomendável uma análise de, no mínimo, 12 (doze) meses." | OK | ITEM_LISTA | AVALIATIVA | NEUTRA | NAO_PROSPECTIVA |
| [A 32] "ii) Recebeu… o acórdão da DRJ… julgou improcedente…" | OK | ITEM_LISTA | FACTUAL | NEGATIVA | NAO_PROSPECTIVA |
| [A 31] "Garantias : Alienação fiduciária…" | OK | DEFINICAO | FACTUAL | NEUTRA | NAO_PROSPECTIVA |
| [A 1] "A operação possui como garantia (i)… (ii)… (iii)…" | OK | CORPO | FACTUAL | NEUTRA | NAO_PROSPECTIVA |
| (v1) "• Atmosfera: o ativo encerrou o mês com 87% de ocupação e diária média de R$ 261." | OK | ITEM_LISTA | FACTUAL | NEUTRA | NAO_PROSPECTIVA |
| [A 9] expansão com ~79 mil m² de ABL | OK | CORPO | FACTUAL | POSITIVA | NAO_PROSPECTIVA |
| [A 2] decisões contra os cotistas minoritários | OK | CORPO | FACTUAL | NEGATIVA | NAO_PROSPECTIVA |
| [A 11] "…menor risco e menor remuneração." | OK | CORPO | FACTUAL | MISTA | NAO_PROSPECTIVA |
| [A 13] manter o guidance com piso e teto | OK | CORPO | FACTUAL | NEUTRA | PROSPECTIVA |
| [A 4] "A proposta procura… buscar solução que gere o maior valor…" | OK | CORPO | AVALIATIVA | NEUTRA | PROSPECTIVA |
| [A 33] volume de CRI −10% no mês | OK | CORPO | FACTUAL | INCERTO | NAO_PROSPECTIVA |
| [A 34] campanha de vacinação | OK | FORA_DO_TEMA | — | — | — |
| (inventado) "As cotas do XPTO11 caíram 5% após o anúncio." | OK | CORPO | FACTUAL | NEGATIVA | NAO_PROSPECTIVA |
| (inventado) "Para o analista, o XPTO11 está barato." | OK | CORPO | AVALIATIVA | POSITIVA | NAO_PROSPECTIVA |
| (inventado) "O cenário para os FIIs segue desafiador." | OK | CORPO | AVALIATIVA | NEUTRA | NAO_PROSPECTIVA |

- **Linha "Atmosfera":** na v1 era CORPO; na v2 o marcador no início faz dela ITEM_LISTA. Se a frase não disser se 87% é melhor ou pior que antes, use NEUTRA; se o contexto imediato disser ("acima do mês anterior"), use POSITIVA.
- **Linha do analista:** "está barato" é a avaliação de terceiro, com direção, sobre o próprio fundo citado (Q4, regra 6). Se a frase só disser que o analista "acompanha" o fundo, a linha é NEUTRA.

---

## 9. Como trabalhar

- **Sessões de no máximo 1 hora,** com pausa. A fadiga aumenta a inconsistência.
- **Não volte para mudar rótulos** de sessões anteriores, exceto para corrigir um clique errado. Nesse caso, escreva "correção de clique" na observação.
- **Não consulte o outro anotador** durante a rotulagem. A conversa só acontece na adjudicação.
- **Não use ferramentas automáticas** (busca, LLM, tradutor) para decidir rótulos.

---

## 10. Registro de versões

| Versão | Data | Mudança | Origem |
|---|---|---|---|
| v1 | 14/11/2026 | Primeira versão, a partir da proposta 26-A e das lições da V7 e da V8 | — |
| v2 | 02/12/2026 | Q1: título colado = GRUDADAS; frase que depende de trecho que falta = CORTADA | reunião, A 3, A 19 e A 27 |
| v2 | 02/12/2026 | Q2: ITEM_LISTA só para o item em si (marcador ou fragmento com ";"), mesmo se for frase completa; enumeração dentro de frase = CORPO | reunião, A 1, A 17, A 21 e A 35 |
| v2 | 02/12/2026 | Q2: "rótulo: valor" e descrição de uma linha do fundo = DEFINICAO (antes, "rótulo: valor" era ITEM_LISTA) | reunião, A 12 e A 31 |
| v2 | 02/12/2026 | Q2: explicação de indicador e comparação com índice no texto = CORPO; nota numerada de cálculo = NOTA_FONTE; navegação = OUTRO | reunião, A 7, A 22, A 26 e A 29 |
| v2 | 02/12/2026 | Q2: AVISO_LEGAL inclui ausência de garantia, risco do investimento e procedimento padrão | reunião e D2, A 8, A 14, A 24 e A 30 |
| v2 | 02/12/2026 | Q2: A 32 ("ii) Recebeu…") = ITEM_LISTA | D5 |
| v2 | 02/12/2026 | Q2: nova categoria FORA_DO_TEMA, sem Q3 a Q5 | D6, A 34 |
| v2 | 02/12/2026 | Q3: AVALIATIVA só com marca explícita de opinião, recomendação, expectativa ou interpretação; palavra avaliativa sozinha não basta | reunião, A 2, A 11, A 13, A 15, A 17, A 25 e A 28 |
| v2 | 02/12/2026 | Q3: aviso legal = FACTUAL | D1 |
| v2 | 02/12/2026 | Q4: fato concreto favorável ou desfavorável tem direção, mesmo sem palavra avaliativa | reunião, A 2, A 9, A 15, A 28 e A 32 |
| v2 | 02/12/2026 | Q4: NEUTRA para número isolado, definição, aviso legal, decisão de rotina, garantia de que nada piora, descrição de garantia, intenção ou otimismo sem fato | reunião, D2, D3 e D4 |
| v2 | 02/12/2026 | Q2: "termo: frase completa" sem marcador continua CORPO; com marcador, ITEM_LISTA | v1 mantida + reunião |
| v2 | 02/12/2026 | Q4: avaliação genérica do mercado sem fato concreto = NEUTRA nas duas direções (na v1, regra 5, o pessimismo genérico era NEGATIVA) | decorre da D4; item E1 da proposta |
| v2 | 02/12/2026 | Q4: recomendação ou avaliação de terceiro, com direção, sobre o próprio fundo citado = POSITIVA ou NEGATIVA | item E3 da proposta |
| v2 | 02/12/2026 | Q4: MISTA com dois lados; INCERTO quando falta contexto | reunião, A 11, A 33 e A 38 |
| v2 | 02/12/2026 | Q5: plano ou faixa futura = PROSPECTIVA; estado permanente, consequência ocorrida e garantia sobre o presente = NAO_PROSPECTIVA | reunião, A 2, A 13, A 20 e A 24 |
| v2 | 02/12/2026 | Notícias: autor = jornalista; opinião citada = AVALIATIVA (como na v1); vários fundos (mesma direção ou MISTA); preço da cota é fato com direção; "Leia também" = OUTRO | item E2 da proposta |
| v2 | 02/12/2026 | Mantidas da v1: sinais de futuro, frase com passado e futuro, aviso legal sobre o futuro, evento sem direção, mesma direção com intensidades diferentes, projeção numérica da gestão | v1 |
