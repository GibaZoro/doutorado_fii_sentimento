# Proposta — script 25: vínculo de documentos e frases aos FIIs, com o CD05 na escala dos 346 (versão 1)

- **Data:** 03/12/2026, 08h32.
- **Situação:** **APROVADA em 03/12/2026, às 10h29, com "ok Z0a a Z8a".** A Z8 foi acrescentada às 10h24, em resposta à pergunta do usuário sobre páginas com vários fundos (seção 4).
- **Regra de aprovação:** só "ok" ou "aprovado" aprovam, e cada "ok" aprova só os itens que nomeia.
- **Antecedentes:**
  - regras de vínculo da CD07 (N5.2, 15/11) e da CD07b v2 (diretriz 6, fase 2 e seção 7, 20/11);
  - validações pré-registradas V-N1, V-N2, V-N4 e V-N8 (CD07b v2, seção 11);
  - unidade e elegibilidade das frases de notícia do CD06 (N2 e N3a, 02/12);
  - cuidados para o 25 na Parte 9 (seção 7.25) e pendência 3 do estado (letras espaçadas e caracteres invisíveis).
- **Citações:** chaves `[chave]` dos dois `.bib`. Níveis: [IS] Information Sciences, [Elsevier], [outro], [preprint].

---

## 0. Resumo para decidir

**O que o 25 faz.** Liga cada documento e cada frase a um ou mais dos 346 FIIs, de forma determinística e auditável:
- no FNET, pelo CNPJ de quem entregou o documento;
- nas notícias, pelo código do fundo no texto.

Dele saem:
- as frases que o script 26 vai classificar;
- a contagem oficial de documentos por fundo (V-N8), contra a meta de 200.

**O que descobri ao preparar a proposta.** A divisão em frases do FNET (CD05) só rodou no piloto (20 FIIs, `cd05_v2`). Para os 346 ainda não existe. O 25 depende disso:
- as frases do FNET dos 346 vêm do CD05;
- as famílias de versões, que contam uma vez na meta, também vêm do CD05.

Por isso a proposta tem duas partes:
- **Parte A:** CD05 na escala, com um script novo que reaproveita as regras aprovadas sem mudar nenhuma;
- **Parte B:** o vínculo.

**Não depende** da decisão do orientador sobre o padrão-ouro, nem da coleta das datas, nem dos rótulos da S4b. A S4b entra depois, só na contagem final.

**Seu trabalho de rotulagem** (estimativa minha):
- V8' e V9', 60 itens do FNET, cerca de 25 min;
- V-N2, 200 vínculos de notícias (mais 30 descritivos), cerca de 45 a 60 min.

**Decisões pedidas** (detalhes na seção 9):

| Código | Decisão | Recomendada |
|---|---|---|
| Z0 | Ordem com o CD02 | Z0a: o 25 lê direto as publicações validadas; o CD02 entra com o 27 |
| Z1 | Auditoria do CD05 nos fundos novos | Z1a: V8' (30 frases, só segmentação) e V9' (30 pares de versões) |
| Z2 | Texto com letras espaçadas no FNET | Z2a: marcar e tirar da narrativa |
| Z3 | Nomes dos fundos (nível 2) | Z3a: detectar e marcar, fora da contagem principal e do sentimento |
| Z4 | Outros FIIs citados em documentos do FNET | Z4a: registrar, sem vínculo de sentimento |
| Z5 | Validade do código na data | Z5a: janela de atividade do fundo no FNET (`cd03_v2`) |
| Z6 | Notícia que repete o FNET e duplicatas na contagem | Z6a: contagem com limites (sem e com a remoção), V-N4 descritiva |
| Z7 | Desenho da V-N2 | Z7a: 200 vínculos por amostra simples, mais uma pergunta descritiva de relevância |
| Z8 | Páginas com vários fundos na contagem | Z8a: contagem pré-registrada mais uma de sensibilidade só com fundos relevantes (código no título ou no primeiro parágrafo) |

## 1. O que já está decidido e não muda

- **Universo:** os 346 FIIs da `cd03_v2`. Códigos fora da lista ficam marcados como "fora do U0".
- **FNET:**
  - o documento pertence ao fundo pelo CNPJ (`cd04_documento_fii.parquet` da publicação do CD04 na escala, construído com a identidade da `cd03_v2`);
  - grupos do CD05: G1 e G2 na análise principal; G3 e G5 em sensibilidade; G4 fora.
- **Notícias:**
  - nível 1: código exato, conferido contra a identidade válida na data;
  - nível 2: nome exato do cadastro, só com contexto de FII por perto, com confiança menor;
  - sem *fuzzy matching*; um documento pode ter vários fundos;
  - a unidade de sentimento é a frase que cita o fundo [sinha2022sentfin];
  - relevância por *proxy* fixada antes: número de menções e presença no título ou no primeiro parágrafo [heston2017news].
- **Frases de notícia:**
  - mesma segmentação do CD05 2.1.0 (`segmentar_pagina`, sha `695096c0…`) e mesma regra de narrativa, sem a A1;
  - elegíveis: as frases narrativas com código de um dos 346, em maiúsculas e como palavra inteira (N3a). É a população do padrão-ouro das notícias, então o 26 tem de usar exatamente a mesma.
- **Meta de 200** (CD07b v2, seção 7):
  - todas as fontes;
  - versões do FNET contam uma vez;
  - a mesma notícia em vários portais conta uma vez;
  - a notícia que republica um documento do FNET não conta de novo;
  - dentro da janela do painel;
  - documento com vários fundos conta uma vez para cada um.
- **Marca de situação (P10):** o vínculo fica "detectado" até ser conferido na V-N2.

## 2. Parte A — CD05 na escala dos 346

**Script novo:** `scripts/cd05v3_fnet_346.py` 1.0.0.
- Ele **importa** as regras do CD05 instalado (2.1.0, conferido pelo sha `695096c0…`), sem copiar nada. Isso inclui segmentação, marcas, A1 a A3, grupos e ligação de versões.
- **Motivo:** as regras não mudam, e o CD06 (frases de notícia) continua usando a 2.1.0, que fica instalada. É o mesmo arranjo da limpeza v4 das notícias (script novo em vez de revisão).

**Entradas:**
- `cd04_v4`, com V2', V4' e V5' aprovadas conferidas nos manifestos das auditorias;
- inventário e identidade da `cd03_v2`.

**Saída:** `cd05_v3`. Tem as mesmas tabelas da `cd05_v2`, com `fonte_texto` (nativo ou OCR) por unidade.

**O que muda, e só isto:**
1. **Escala (implementação, sem mudar o método):**
   - documentos processados em blocos, em paralelo, com gravação em disco;
   - as marcas que dependem do passado (`repetida_fii` e `padrao_entre_fiis`) são calculadas numa passada só com números (chave da frase, FII e data), em ordem de `available_at`;
   - monitor de memória e trava ao vivo, como no CD04 2.1.2;
   - barra de progresso única.
2. **A4 — letras espaçadas (Z2).** O texto nativo de alguns PDFs vem com letras separadas ("P E R G U N T A S", "\* C o n s i d e r a…").
   - Hoje uma frase assim passa na regra das 7 palavras, porque cada letra conta como palavra. Foi um dos erros da rodada 2 da V8 (item 46).
   - Regra proposta: unidade com uma sequência de 4 ou mais letras isoladas separadas por espaço recebe a marca `letras_espacadas` e sai da narrativa.
3. **Tipo de documento novo:** a regra atual continua valendo. Categoria ou tipo sem grupo para a execução, e a prévia mostra a lista para decisão.

**Conferências automáticas (sem trabalho seu):**
- **V-E0 do CD05:** os 4.582 documentos do piloto têm de sair com as mesmas unidades (texto, ordem e página) e as mesmas marcas locais (tabela, título, fragmento, margem e curta) da `cd05_v2`. As únicas exceções são as unidades com a marca A4, listadas.
  - As marcas que dependem do passado e as famílias podem mudar no piloto, porque agora há 346 fundos antes de cada data. A diferença é contada e relatada.
- **Narrativa no OCR:** proporção de unidades narrativas no texto de OCR contra o nativo, para medir os dois cuidados da Parte 9 (itens de lista fora de ordem e texto de gráfico).

**Z1 — auditoria nos fundos novos.** O precedente é a J3a do CD04, com validação no que não serviu para desenvolver as regras [collins2015tripod].
- **Z1a (recomendada):**
  - **V8':** 30 unidades narrativas de G1/G2, sorteadas só entre os 326 fundos novos (semente 20261222). A pergunta é a mesma Q1 do protocolo 26-A: OK, CORTADA, GRUDADAS ou ILEGIVEL. Critério: OK ≥ 0,90, com Wilson relatado [wilson1927; brown2001interval]; INCERTO conta como não.
    - A V8 original misturava segmentação e tipo de conteúdo. Em 14/11 o tipo de conteúdo foi para a Q2 do 26-A. Por isso a V8' mede só a segmentação, que no piloto deu 1,00 e 0,98.
  - **V9':** 30 pares de versões ligados nos fundos novos (semente 20261223), com os rótulos da V9 1.0.1. Critério: (MESMO_DOCUMENTO + ARQUIVO_TROCADO) / 30 ≥ 0,90, como no piloto.
  - Reprovação volta como decisão, sem ajuste automático.
- **Z1b:** sem auditoria nova. Os modelos de documento dos 326 fundos novos ficam sem conferência humana da segmentação e das versões.

**Padrão-ouro:** o sorteio do FNET de 14/11 (piloto) não muda. A avaliação do 26 no FNET continua valendo para os 20 fundos do piloto. Uma amostra complementar dos fundos novos, já listada como pendência do CD06, fica para a decisão do orientador.

## 3. Parte B — o vínculo

**Script novo:** `scripts/cd25_vincular_fii.py` 1.0.0, candidato da etapa 25.
- O `25_vincular_entidades_textuais.py` antigo (23/10) não é usado nem alterado. Ele lia o corpus do 24 antigo e um `aliases_fii.csv` que nunca foi preenchido.
- Sem pacote novo.

### 3.1 FNET

- **Documento → FII:** pelo CNPJ (`cd04_documento_fii`). Nível `cnpj`. O documento conjunto, com vários CNPJs, liga a cada fundo.
- **Frase → FII:** toda unidade da `cd05_v3` liga ao fundo emissor, com papel `emissor` e o uso do grupo (principal ou sensibilidade).
- **Z4 — outros FIIs citados no documento** (por exemplo, o relatório de um fundo de fundos que comenta as cotas que tem em carteira):
  - **Z4a (recomendada):** registrar o código citado, com papel `citado`, mas sem vínculo de sentimento ao fundo citado e fora da contagem.
    - **Motivo:** no padrão-ouro do FNET, a polaridade foi julgada "para o cotista" do fundo do documento. Usar a frase para o fundo citado seria aplicar o rótulo a outro alvo, sem validação.
    - O sentimento por alvo é uma tarefa própria [sinha2022sentfin; tang2023finentity; xiang2022targetfin, Elsevier; consoli2022figas, Elsevier].
  - **Z4b:** vincular também ao fundo citado, como "opinião de terceiro", numa sensibilidade. Fica sem validação.

### 3.2 Notícias

**População:**
- escopo principal da `cd07b_textos_v5`, dentro da janela;
- menos as 80 páginas "não é notícia" da S5;
- total de 37.521.

Os escopos vídeo e secundário também são ligados, com o escopo registrado, mas ficam fora da contagem principal.

**Normalização antes da busca (pendência N8aw):**
- retirar só os caracteres que não aparecem na tela: U+200B a U+200D, U+2060, U+FEFF e U+00AD;
- o resumo mostra quantos códigos só aparecem depois dessa retirada, separando título e corpo.

**Nível 1 — código:**
- mesma expressão do CD06 (`(?<![0-9A-Za-z])[A-Z]{4}\d{2}(?![0-9A-Za-z])`), filtrada pelos 346, no título e no corpo;
- variantes do mesmo fundo (12, 13, 14 e o fracionário "F") não ligam, porque não estão na tabela de identidade (regra aprovada). São contadas à parte.

**Z5 — validade do código na data:** um código pode mudar de dono com o tempo, e por isso precisa de uma tabela datada [gawronsky2026ccfinance, preprint].
- **Z5a (recomendada):** janela de atividade do fundo na `cd03_v2`, da primeira à última entrega no FNET.
  - Para os fundos cuja primeira entrega é do início do FNET (jun/2016), a janela fica aberta para trás.
  - Vínculo fora da janela recebe a marca `fora_janela_fii`, sai da contagem principal e vai listado no resumo (só endereços).
  - Não tem parâmetro a ajustar.
- **Z5b:** sem janela. Mais simples, mas não cumpre o "válido na data" da regra aprovada.

**Z3 — nível 2, nomes:** nome de pregão e nome registrado da `cd03_v2`, e denominações do CD01, por correspondência exata.
- Tratamento:
  - sem acento e sem diferença de maiúsculas;
  - nome mais longo primeiro;
  - nomes iguais em mais de um fundo ficam numa lista de exclusão.
- "Contexto de FII por perto" = na mesma frase, "FII", "FIIs", "fundo", "fundos" ou "imobiliário".
- Na literatura:
  - a correspondência exata de nome tem precisão alta e cobertura baixa (17% numa sondagem de 54 menções [passonneau2014cmd]);
  - uma regra de nome único datado deu precisão de 0,99 e cobertura de 0,42 [gawronsky2026ccfinance, preprint];
  - o próprio CD01 avisa que nome observado não habilita associação automática sem validação.
- **Z3a (recomendada):** detectar e marcar `nivel = nome`, fora da contagem principal e do sentimento.
  - As frases com nome sem código estão fora da população do padrão-ouro (N3a).
  - 30 vínculos de nível 2 entram na V-N2 como estrato descritivo, fora do critério.
  - A contagem com nomes aparece como sensibilidade.
- **Z3b:** nomes na contagem principal, se a precisão deles nos 30 for ≥ 0,95. Pode aumentar a cobertura, mas não dá frase validada para o 26.
- **Z3c:** não detectar nomes. Fica fora da regra aprovada.

**Frases:**
- mesma função e mesma regra do CD06, uma linha por frase e fundo, com o número de fundos na frase;
- a frase com vários fundos segue a regra E2a do padrão-ouro (direção comum ou MISTA).

**Relevância (P14), só descritiva:**
- número de menções;
- código no título;
- código no primeiro parágrafo.

Numa base em inglês, a regra de 3 menções para "assunto principal" teve precisão de 0,66 [gawronsky2026ccfinance, preprint]. A V-N2 mede isso aqui (Z7).

**Conferências automáticas:**
- **reprodução do CD06:** na população do sorteio do CD06 (37.419 notícias), o 25 tem de achar as mesmas 30.523 notícias e as mesmas 164.197 frases elegíveis, e as mesmas chaves das 250 frases sorteadas. Se a retirada dos invisíveis mudar alguma frase, a diferença é listada;
- **comparação com o índice da fase 1:** notícias ligadas pelo índice e não pelo texto, e o contrário, por fonte.

### 3.3 Saídas (`data/text_corpus/registry/cd25_v1/`, com manifesto)

**Tabelas:**
- `cd25_documento_fii.parquet`: tipo de fonte, documento (id do FNET ou URL), FII, nível, papel, escopo/uso, família do FNET, relevância, `fora_janela_fii` e situação;
- `cd25_frase_fii.parquet`: documento, ordem da unidade, FII, papel e uso. **Sem texto.** O 26 lê o texto da `cd05_v3` (FNET) ou refaz a segmentação da notícia (só no WSL);
- `cd25_por_fii.csv` e `cd25_resumo.txt`.

**No espelho:** só tabelas sem texto (ids, URLs e contagens), como até agora.

## 4. Parte C — validações

### V-N2 (pré-registrada): precisão do vínculo nas notícias

- **Critério (de 20/11):** proporção correta ≥ 0,95, com limite inferior de Wilson ≥ 0,90, em 200 vínculos.
- **Fixado agora, antes de qualquer dado:** INCERTO conta como não correto. É a mesma regra conservadora da S2a.
- **Z7a (recomendada):**
  - **amostra:** 200 vínculos documento–FII de nível 1, por amostragem simples entre os vínculos da contagem principal (semente 20261221). A precisão estimada é a da população de vínculos;
  - **página (só no WSL):** título, frase com o código destacado e as frases vizinhas;
  - **pergunta 1:** "este texto fala deste fundo?" (CORRETO, ERRADO ou INCERTO);
  - **pergunta 2, descritiva:** "o fundo é assunto principal da notícia?" (SIM, NAO ou INCERTO). Mede o *proxy* de relevância sem entrar no critério;
  - com Z3a, mais 30 vínculos por nome, num bloco separado e descritivo;
  - reprovação volta como decisão.
  - Avaliação humana de uma amostra de vínculos é o procedimento usual [passonneau2014cmd; gawronsky2026ccfinance, preprint]: a âncora de código explícito deu 294 de 300 corretos.
- **Z7b:** sem a pergunta de relevância. É um pouco mais rápido.
- **Vínculos do FNET:** não entram na V-N2, porque são pelo CNPJ. O arquivo trocado (raro; 1 em 30 pares na V9) fica como limitação.

### V-N4 e duplicatas na contagem (Z6)

- **V-N4 (pré-registrada):** fração de notícias que repetem o FNET.
- **Medida:** fração dos trechos de 5 palavras da notícia (dígitos trocados por 0, como no CD05) que aparecem num documento do FNET do mesmo fundo entregue nos 7 dias anteriores (k = 7, fixado em 15/11). É a "contenção" de Broder [broder1997resemblance], que serve para texto curto copiado de um documento maior.
- **Datas:** por ora vale a data declarada da notícia, marcada como provisória. O cálculo é refeito quando a datação (V1a) estiver pronta.
- **Z6a (recomendada):** sem limiar validado, a contagem é feita entre limites:
  - **contagem alta:** só sai quem tem contenção ≥ 0,8, e nenhuma quase duplicata entre portais;
  - **contagem baixa:** sai quem tem contenção ≥ 0,5, e todos os pares candidatos entre portais da S4b com semelhança ≥ 0,5;
  - quando a S4b for avaliada, a contagem entre portais passa a usar a regra validada;
  - se nenhum fundo mudar de lado da meta entre as duas contagens, o limiar não importa para a meta. Os que mudarem são listados para decisão.
- **Z6b:** validar um limiar da contenção com uma auditoria de 40 pares (mais rótulos seus).

### V-N8 (pré-registrada): cobertura por FII

**Contagem C1, a da meta (seção 7 da CD07b v2):**
- FNET G1, G2, G3 e G5, por família de versões da `cd05_v3`;
- notícias do principal com vínculo de nível 1, dentro da janela do fundo, sem as duplicatas acima;
- dentro da janela do painel;
- por fundo e por tipo de fonte; FIIs que atingem 200; comparação dos dois grupos.

**Contagem C2, descritiva:** só documentos com pelo menos uma frase na população validada, isto é, que dão sentimento ao fundo. Fica fora, por exemplo, a notícia em que o código só aparece numa tabela.

**Páginas com vários fundos e Z8 (acrescentada em 03/12, 10h24):**
- Na C1, a página conta 1 para cada fundo citado, sem fundo "principal" (regra pré-registrada de 20/11).
- Páginas de resumo ("Semana dos FIIs", fechamento do IFIX) inflam a contagem dos fundos citados de passagem. Numa base em inglês, só cerca de 1 em 3 emissores ligados a uma notícia era o assunto dela [gawronsky2026ccfinance, preprint].
- **Z8a (recomendada):** além da C1, uma **contagem C3 de sensibilidade**, só com os vínculos de notícia em que o fundo é relevante: código no título ou no primeiro parágrafo. O critério foi fixado antes dos dados. O FNET entra igual à C1, porque o fundo emissor é o assunto do documento. A pergunta 2 da V-N2 mede quanto esse critério acerta o "assunto principal" (descritivo).
- **Z8b:** só a C1.
- **No sentimento:** cada frase vai para o fundo que ela cita. A frase sem código não vai para ninguém (N3a). A frase com dois ou mais fundos recebe um rótulo só, pela E2a das diretrizes v2 (mesma direção, ou MISTA), e o 25 mede a proporção dessas frases.
- **Na V-N2:** a unidade é o par página–fundo. O fundo citado de passagem é CORRETO na pergunta 1 e NÃO na pergunta 2.

**Por semana elegível:** também a V-N1. Usa as datas declaradas, provisórias, e a elegibilidade semanal do painel.

## 5. Interfaces

**Parte A — `cd05v3_fnet_346.py`:**
- `--self-test`;
- `segmentar`: prévia com o piloto (V-E0 e estimativa de tempo e memória) e, com SIM, a escala;
- `sortear-auditoria`;
- `avaliar`.

**Parte B — `cd25_vincular_fii.py`:**
- `--self-test`;
- `vincular` (prévia; com SIM, grava);
- `sortear-vn2`;
- `pagina-vn2`;
- `avaliar-vn2`;
- `cobertura`.

**Roteiros:** `rodar_cd05v3.sh` e `rodar_cd25.sh`.
- Modos `instalar` (com self-test e arquivo do que já existe) e os passos acima.
- Barra única de progresso.
- Prévia antes do SIM.
- Publicação em pasta nova, com manifesto.
- Cópia sem texto para o espelho.

## 6. Testes (antes da entrega)

- **Igualdade de regras:**
  - o `cd05v3` importa a 2.1.0 e confere o sha;
  - projeto sintético com os casos do self-test do CD05;
  - A4 só pega letras isoladas em sequência de 4 ou mais.
- **Escala:**
  - mesmo resultado com 1 e com vários processos, e em blocos de tamanhos diferentes;
  - as marcas do passado são idênticas às da 2.1.0 num corpus pequeno;
  - documentos com o mesmo `available_at` não se enxergam.
- **Vínculo:**
  - fronteira do código;
  - código dentro de palavra;
  - minúsculas;
  - 12, 13, 14 e F;
  - caractere invisível no meio do código;
  - código fora dos 346;
  - fora da janela do fundo;
  - documento e frase com vários fundos;
  - nome com e sem contexto;
  - nome ambíguo;
  - nome contido em outro mais longo.
- **Reprodução do CD06** num corpus sintético e, na prévia, no real.
- **V-N2:** sorteio reprodutível; o CSV rotulado é conferido contra a amostra; INCERTO conta como não; página com `node --check` e testada no Chromium.
- **Contagem:** versões contam uma vez; G4 fora; duplicata entre portais; contenção (contida, parcial, sem relação); limites alto e baixo.
- **Mutações** no script e no roteiro (devem ser pegas pelos testes) e ensaio completo do roteiro.

## 7. Riscos e limitações

- **Memória e tempo da Parte A:** são cerca de 15 vezes o piloto, ou cerca de 15 milhões de unidades. A prévia mede antes do SIM, e a trava ao vivo para sem publicar.
- **Notícias sem código:** a notícia que cita o fundo só pelo nome comercial (por exemplo, "o fundo da Kinea") não liga. A cobertura das notícias fica subestimada. É limitação declarada, e a Z3a mede uma parte.
- **Frases sem código numa notícia sobre um fundo** ("O fundo informou…") ficam fora do sentimento (N3a). A resolução de correferência aumentaria a cobertura, mas a literatura mostra que mais menções não garantem previsão melhor [passonneau2014cmd].
- **Datas provisórias** na V-N4 e na V-N1, até a datação.
- **Padrão-ouro do FNET só no piloto:** a generalização para os fundos novos depende da decisão do CD06.

## 8. Ordem e tempo (estimativa minha)

Com o "ok":
1. **Parte A** entregue até cerca de 12h30. Você instala, roda a prévia e me manda a tela. Com SIM, a escala leva cerca de 30 a 60 min. Depois `sortear-auditoria` e as páginas da V8' e da V9' (cerca de 25 min seus).
2. **Parte B** entregue no meio da tarde. `vincular` leva cerca de 20 min. Depois `sortear-vn2` e a página (cerca de 45 a 60 min seus, hoje à noite ou amanhã).
3. **`cobertura`** depois da V-N2, com a S4b se ela já tiver sido avaliada.

Tudo isso corre em paralelo com a coleta das datas pelo celular e com a sua rotulagem dos 500 do FNET. Enquanto isso, escrevo a proposta do 26 e a página das suas 250 frases de notícia.

## 9. Decisões pedidas (recomendadas marcadas)

- **Z0, ordem com o CD02:**
  - **Z0a (recomendada):** o 25 lê direto as publicações validadas (`cd04_v4`, `cd05_v3`, `cd07b_textos_v5`, `cd07b_casca_v1` e `cd03_v2`), conferidas pelos manifestos. As entradas do CD02 (`fnet_cd04_v4`, já sugerida pelo CD04, e `portais_cd07b_v5`) entram junto com a revisão do 27, depois da datação das notícias, que o CD02 exige. Os ids (id do FNET e URL) são os mesmos que o CD02 guarda. É uma mudança de ordem do fluxo de 20/11, sem mudança de método, registrada como tal.
  - **Z0b:** o CD02 primeiro. Atrasa o 25, e as notícias entram sem `available_at`.
- **Z1:** Z1a (V8' e V9' nos fundos novos) ou Z1b (sem auditoria).
- **Z2:** Z2a (letras espaçadas marcadas e fora da narrativa) ou Z2b (juntar as letras e manter a frase). A Z2b arrisca grudar palavras, porque o PDF não marca onde termina cada palavra.
- **Z3:** Z3a, Z3b ou Z3c (seção 3.2).
- **Z4:** Z4a ou Z4b (seção 3.1).
- **Z5:** Z5a ou Z5b (seção 3.2).
- **Z6:** Z6a ou Z6b (seção 4).
- **Z7:** Z7a ou Z7b (seção 4).
- **Z8:** Z8a ou Z8b (seção 4).

**Aprovado (10h29):** "ok Z0a a Z8a".

## 10. Literatura, por nível

- **Information Sciences:** nada específico sobre vínculo de notícias a empresas ou fundos, nem sobre segmentação de PDF (buscas de 03/12, como as de 15/11). O único artigo da revista que se aplica a esta frente continua sendo o de fontes múltiplas [gao2022multiplenews].
- **Elsevier:**
  - sentimento dirigido a um alvo (empresa ou código) [xiang2022targetfin, *Information Processing & Management*];
  - sentimento por aspecto em textos econômicos [consoli2022figas, *Knowledge-Based Systems*];
  - validação externa [collins2015tripod].
- **Outras:**
  - sentimento por entidade [sinha2022sentfin; tang2023finentity];
  - detecção de menções a empresas [passonneau2014cmd];
  - relevância [heston2017news];
  - notícia que repete informação [tetlock2011stale];
  - contenção e semelhança [broder1997resemblance];
  - extração de PDF [bast2017benchmark];
  - intervalo de Wilson [wilson1927; brown2001interval].
- **Preprint:** CCFinance, vínculo datado de emissores em notícias arquivadas, com avaliação humana [gawronsky2026ccfinance, arXiv 2611.30737].
