# PROPOSTA 26-A — Protocolo de anotação das frases do FNET (antes do script 26)

- **Data:** 14/11/2026. **Situação:** para aprovação do usuário.
- **Entrada:** frases narrativas de G1/G2 da `cd05_v2` (revisão 2.1.0): 132.654 unidades.
- **Saída esperada:** conjunto de frases rotuladas por pessoas (padrão-ouro), com concordância medida. Ele serve para avaliar, e se for o caso treinar, o classificador do script 26, qualquer que seja o modelo escolhido.
- **Bibliografia:** chaves entre colchetes, em `referencias_corpus_textual.bib`.

---

## 0. Resumo em linguagem simples

O script 26 vai dizer, para cada frase dos relatórios e comunicados dos FIIs, se ela é boa, ruim ou neutra para o cotista. Para saber se o 26 acerta, precisamos de um gabarito: frases que uma pessoa leu e rotulou com regras escritas. Esse gabarito é o **padrão-ouro**. Esta proposta define as regras do gabarito:
- que perguntas fazer sobre cada frase;
- quem rotula;
- quantas frases rotular;
- como medir se dois rotuladores concordam;
- como evitar vieses.

**A lição de hoje (V8) entra no centro da proposta:** cada pergunta mede uma coisa só. Integridade da frase, tipo de conteúdo, subjetividade e polaridade viram perguntas separadas.

## 1. Problema

- **V7 da v1:** frases de fato ou de texto legal foram rotuladas como AVALIATIVA. Sem definições e exemplos calibrados, "avaliativo" é interpretado de forma ampla.
- **V8 (rodadas 1 e 2):** uma pergunta só ("é frase inteira?") misturou integridade da segmentação e tipo de conteúdo. A separação, feita depois, mostrou que a segmentação está boa (0,98) e que cerca de 18% das frases narrativas são notas, itens, definições ou avisos.
- **Rotulador único em todas as auditorias até agora.** Sem segundo rotulador, não dá para saber quanto do rótulo é regra e quanto é julgamento pessoal [artstein2008agreement].
- **O 26 ainda não tem modelo escolhido** (léxico, BERTimbau ajustado ou LLM). O padrão-ouro precisa servir a qualquer um deles e precisa ficar **separado** do que for usado para treinar ou ajustar o modelo.

## 2. Literatura, por nível de prioridade

**Nível 1 — *Information Sciences***
- [chenlo2014subjectivity]: trata, no nível da frase, a classificação de subjetividade e a de polaridade como **duas tarefas distintas**, e compara atributos para cada uma. Apoia separar "é avaliativa?" de "é positiva ou negativa?".
- Não foi encontrado artigo da *Information Sciences* sobre **protocolo de anotação** de documentos financeiros ou sobre concordância entre anotadores nesse domínio.

**Nível 2 — outros periódicos da Elsevier**
- [chaturvedi2018facts] (*Information Fusion*): levantamento sobre separar fatos de opiniões antes da análise de sentimento.
- [carosia2021investment] (*Expert Systems with Applications*): sentimento de notícias financeiras em português do Brasil aplicado a estratégias de investimento. É a referência mais próxima em língua e mercado, mas o texto é de notícia, não de relatório de fundo.
- [kearney2014textual] (*International Review of Financial Analysis*): levantamento de sentimento textual em finanças.
- Também não foi encontrado protocolo de anotação para relatórios de fundos imobiliários.

**Nível 3 — outros periódicos e anais**
- [wiebe2005annotating] (*Language Resources and Evaluation*): esquema de anotação de subjetividade, os "estados privados" (opinião, avaliação, especulação), com estudo de concordância.
- [malo2014] (JASIST): Financial PhraseBank, com cerca de 5 mil frases rotuladas por 16 pessoas com formação em finanças.
  - Polaridade sob a **perspectiva do investidor**.
  - Regras: usar só a informação explícita na frase e evitar especulação com conhecimento prévio.
  - Mesmo assim, a concordância unânime cobriu menos da metade das frases.
- [takala2014goldstandard] (LREC): padrão-ouro de sentimento em notícias econômicas, também na perspectiva do investidor. O kappa por pares, no nível da frase, ficou entre 0,68 e 0,76.
- [montariol2022multitask] (oficina MIDAS, ECML-PKDD): frases de relatórios anuais rotuladas por 13 mestrandos em finanças para sentimento, objetividade, orientação para o futuro e ESG. A concordância foi baixa (kappa médio de 0,37 para sentimento e 0,25 para objetividade). Mostra o risco de rotular sem calibração.
- [li2010fls] (*Journal of Accounting Research*): o tom das frases sobre o futuro (*forward-looking*) nos relatórios se associa a lucros futuros. Apoia uma pergunta sobre orientação temporal.
- [artstein2008agreement] (*Computational Linguistics*): coeficientes de concordância (kappa, alfa de Krippendorff), suas premissas e as cautelas na interpretação.
- [cohen1960; landis1977measurement]: o kappa e as faixas usuais de interpretação. Artstein e Poesio alertam que essas faixas são convenções.
- [sim2005kappa]: tamanho de amostra para estimar o kappa com precisão.
- [pustejovsky2012annotation]: ciclo de anotação MATTER e o sub-ciclo MAMA. O esquema e as diretrizes são testados em rodadas-piloto antes da anotação completa.
- **LLM como anotador:**
  - [gilardi2023chatgpt] (PNAS): LLM superou trabalhadores de plataforma em tarefas de anotação de textos;
  - [pangakis2023validation] (preprint) e [pangakis2025humans] (ICWSM): o desempenho varia muito entre tarefas, e **toda anotação por LLM precisa ser validada contra rótulos humanos**.

## 3. Decisões, com opções e recomendação

### D1. Unidade e população
- **Unidade:** a frase narrativa da `cd05_v2`, a mesma que o 26 vai classificar.
- **População:** narrativas de G1/G2. G3/G5, de sensibilidade, ficam para depois.
- **Exclusões:** as 100 unidades já usadas nas rodadas 1 e 2 da V8 e as frases da calibração (D5).

### D2. Perguntas: separadas, uma por construto
**Recomendação:** quatro perguntas obrigatórias e uma recomendada.

| Pergunta | Rótulos | O que mede | Base |
|---|---|---|---|
| **Q1 Segmentação** | OK · CORTADA · GRUDADAS · ILEGIVEL | se a unidade é uma frase íntegra | lição da V8 |
| **Q2 Tipo de conteúdo** | CORPO · NOTA_FONTE · ITEM_LISTA · DEFINICAO · AVISO_LEGAL · OUTRO | corpo do texto ou material de apoio | lição da V8; [elhaj2020glossy] |
| **Q3 Subjetividade** | AVALIATIVA · FACTUAL | se a frase expressa avaliação, opinião, expectativa ou juízo | [wiebe2005annotating; chenlo2014subjectivity] |
| **Q4 Polaridade para o cotista** | POSITIVA · NEGATIVA · NEUTRA · MISTA | se a frase é boa ou ruim notícia para quem tem cotas do fundo | [malo2014; takala2014goldstandard] |
| **Q5 Orientação temporal** (recomendada) | PROSPECTIVA · NAO_PROSPECTIVA | se fala do futuro: expectativa, plano, estimativa | [li2010fls; montariol2022multitask] |

- **Regras de preenchimento:** Q2 a Q5 só são respondidas quando Q1 = OK. Todas as perguntas valem para qualquer tipo de conteúdo, porque o 26 vai receber todas as frases narrativas.
- **Q3 e Q4 são independentes.** Um fato pode ser boa notícia ("A vacância caiu para 3%." é FACTUAL e POSITIVA). Uma avaliação pode ser neutra para o cotista.
- **Opção mais simples, não recomendada:** só Q4 (polaridade), como no Financial PhraseBank. Seria mais barata, mas repetiria o problema da V8: impediria separar o tom da gestão das notícias factuais e o material de apoio do corpo do texto.

### D3. Perspectiva e regras de julgamento (Q3–Q5)
- **Perspectiva:** o cotista do FII [malo2014; takala2014goldstandard].
- **Usar só o que está escrito na frase e no contexto imediato.** Não usar conhecimento sobre o que aconteceu depois com o fundo ou com o mercado.
- **Neutra:** a frase não tem implicação favorável nem desfavorável para o cotista (definições, avisos, descrições).
- **Mista:** tem os dois lados ("a receita caiu, mas a vacância melhorou"). Pode ser juntada a NEUTRA na análise, se for rara.
- **INCERTO:** existe em todas as perguntas, sempre com uma observação. O item vai para a adjudicação.
- **Exemplos:** as diretrizes trazem de 3 a 5 exemplos ilustrativos por rótulo, escritos para o protocolo e não tirados da amostra.

### D4. Quem rotula e como medir a concordância
| Opção | Descrição | Avaliação |
|---|---|---|
| A | Só o autor, com reteste depois de 2 semanas | Mede estabilidade, não reprodutibilidade [artstein2008agreement]. Fraca |
| **B (recomendada)** | Autor + **um segundo anotador humano** com formação em finanças, numa subamostra | Padrão da área [malo2014; takala2014goldstandard; wiebe2005annotating] |
| C | Autor + LLM como segundo codificador | Serve como **apoio**, por exemplo para achar casos difíceis. Não substitui B e só vale se validado contra os humanos [pangakis2023validation; pangakis2025humans]. Se o 26 usar LLM, o mesmo LLM não pode ser também o gabarito |

- **Recomendação:** opção B. O segundo anotador precisa ser definido pelo usuário: orientador, colega ou outra pessoa com formação em finanças.
- **Se não houver segundo humano:** opção A, com a limitação registrada.
- **Medidas:** kappa de Cohen por pergunta, alfa de Krippendorff como conferência, matriz de confusão e IC de 95% por bootstrap.

### D5. Calibração antes de anotar (sub-ciclo MAMA)
- **Rodada de calibração:** 40 frases sorteadas, rotuladas pelos dois anotadores de forma independente e cega [pustejovsky2012annotation].
- **Depois:**
  1. reunião para discutir as divergências;
  2. revisão das diretrizes;
  3. registro de cada mudança.
- **Essas 40 frases saem do padrão-ouro**, para não medir a concordância com frases que já foram discutidas.
- **Por quê:** a baixa concordância em [montariol2022multitask] e a deriva de rótulos na V7 e na V8 indicam que diretriz sem piloto não basta.

### D6. Tamanho e desenho da amostra
- **Padrão-ouro de avaliação:** 500 frases, por amostragem aleatória estratificada.
  - Estratos: G1/G2 × nova/repetida no FII.
  - G2 é sobreamostrado para cerca de 30% da amostra, porque é cerca de 9% da população (12.279 de 132.654 narrativas). Os pesos ficam registrados para as estimativas.
- **Precisão:**
  - uma acurácia de 0,80 em 500 frases tem IC de 95% de ±0,035 (Wilson), contra ±0,045 com 300;
  - se 10% das frases forem negativas, 500 dão cerca de 50 negativas, o mínimo razoável para medir essa classe. Em relatórios anuais, a classe negativa foi rara: 165 de 2.651 frases em [montariol2022multitask].
- **Subamostra de concordância:** **150** das 500, sorteadas dentro delas e rotuladas também pelo segundo anotador.
  - Pela simulação feita aqui, com kappa perto de 0,60–0,65 e 3 classes desbalanceadas, 150 itens dão IC de cerca de ±0,12. Com 100 itens, cerca de ±0,14; com 200, cerca de ±0,10 [sim2005kappa].
- **Conjunto de treino:** fica para a proposta do modelo do 26. Ele só é necessário se o modelo for ajustado (BERTimbau) e é sorteado separado do padrão-ouro.

### D7. Cegamento e vieses
- **Na página de rotulagem não aparecem** ticker, nome do fundo nos metadados, data e categoria. Assim se evita o viés de retrospectiva: o anotador sabe o que aconteceu depois com o fundo. Os nomes que estão dentro do texto continuam.
- **Ordem** aleatória, com semente fixa.
- **Nenhuma predição** de modelo ou de LLM é mostrada aos anotadores, para evitar ancoragem.
- **Os dois anotadores trabalham de forma independente.** A discussão só acontece na calibração e na adjudicação.
- **O padrão-ouro fica isolado:** não é usado para treinar nem para ajustar prompts. Isso entra no manifesto.

### D8. Adjudicação e critérios pré-registrados
- **Adjudicação** das 150 duplas:
  1. as divergências são discutidas;
  2. sem consenso, decide o autor, com marca `adjudicado_autor`;
  3. o rótulo original de cada anotador fica guardado.
- **Critério por pergunta**, com o kappa da subamostra:
  - Q2, Q3, Q4 e Q5: **kappa ≥ 0,60** para a pergunta ser usada como rótulo do 26. O IC é relatado junto.
  - Q1: descritivo. Espera-se segmentação íntegra ≥ 0,95, como na V8.
- **Se uma pergunta ficar abaixo de 0,60:**
  1. revisar a diretriz;
  2. fazer uma nova subamostra de 100, com outra semente;
  3. registrar o desvio.

  A rodada reprovada continua relatada.
- **Por que 0,60:** é a faixa "substancial" de [landis1977measurement] e o nível em que ficaram os estudos com calibração. Takala et al. obtiveram de 0,68 a 0,76 [takala2014goldstandard]. A convenção é arbitrária [artstein2008agreement], por isso o IC também é relatado.

## 4. Fluxo de trabalho proposto

1. **Pré-registro:** este documento aprovado, mais as diretrizes com exemplos, as sementes, os tamanhos e os critérios. Tudo vai para o registro metodológico antes de qualquer rotulagem.
2. **Script de amostragem e avaliação.** Nome provisório: `cd06_anotacao_frases.py`, com proposta própria de implementação, self-test e prévia.
   - **Ele sorteia:**
     - a calibração (40);
     - o padrão-ouro (500, com os pesos);
     - a subamostra de concordância (150).
   - **Ele gera** a página de rotulagem com Q1–Q5 e calcula os kappas.
   - A chave das amostras fica fora da página, como no CD05.
3. **Calibração:** 40 frases, dois anotadores, discussão e diretriz revisada.
4. **Rotulagem principal:** o autor rotula as 500 e o segundo anotador rotula as 150.
5. **Avaliação e adjudicação,** com publicação em pasta nova e manifesto.
6. **Uso:** o padrão-ouro avalia os candidatos a modelo do 26, em proposta separada.

**Esforço estimado:** de 30 a 45 segundos por frase com as cinco perguntas.

| Anotador | Frases | Horas |
|---|---|---|
| Autor | 540 | 4,5 a 7, divididas em sessões |
| Segundo anotador | 190 | 1,5 a 2,5 |

## 5. Riscos e limitações

- **Concordância baixa em subjetividade** é comum em textos corporativos [montariol2022multitask]. A calibração reduz o risco, mas não o elimina, e o critério pode não ser atingido na primeira vez.
- **Classe negativa rara:** a precisão para ela será limitada, mesmo com 500 frases.
- **Dependência de um segundo anotador disponível:** sem ele, a reprodutibilidade fica sem medida.
- **Nomes de fundos e datas no próprio texto** continuam visíveis, então o cegamento é parcial.
- **O texto com letras espaçadas** aparece como ILEGIVEL em Q1 e deve ser tratado no script 25.

## 6. O que precisa da aprovação do usuário

1. As perguntas Q1–Q4, com Q5 recomendada (D2), e as regras de julgamento na perspectiva do cotista (D3).
2. A opção B de anotadores (D4), e **quem será o segundo anotador**.
3. A calibração de 40 frases (D5).
4. Os tamanhos de amostra: 500 no padrão-ouro e 150 na subamostra de concordância (D6).
5. O cegamento (D7) e os critérios pré-registrados (D8: kappa ≥ 0,60 por pergunta).

**Depois da aprovação:**
- escrevo as diretrizes completas, com os exemplos;
- faço a proposta de implementação do `cd06_anotacao_frases.py`, com self-test e prévia.

A escolha do modelo do 26 e do conjunto de treino fica para a proposta seguinte.
