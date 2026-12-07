# PROPOSTA CD07 — Notícias de fontes abertas para o corpus textual dos FIIs (direção e sondagem de viabilidade)

- **Data:** 15/11/2026. **Situação: aprovada pelo usuário em 15/11/2026** ("Aprovado"), com:
  - **D1** aprovada;
  - **D2** aprovada pelo usuário: processamento só interno, com o original no arquivo privado e o pacote público, futuramente no Zenodo, levando só link, localização, hash, datas e escores;
  - **D5:** opiniões juntas na sondagem e separadas na medida.

  O D3 passou para a proposta CD07a, como E3. O D4 fica para depois, porque o índice de contagem do Infini-News está restrito à rede da universidade. A implementação segue em `PROPOSTA_CD07a_sondagem_noticias_v1.md`.
- **Frente:** nova, em paralelo ao CD06. O CD06 está pausado e volta com a frase "Retomar CD06: calibração do padrão-ouro".
- **Decisões do usuário em 15/11:**
  - **Direitos:** "Só fontes abertas", ou seja, arquivos públicos e conjuntos de dados com licença, sem raspar portais.
  - **Opiniões:** foram marcadas as três opções (colunas e análises, relatórios de analistas, comentários de investidores) e também "Só notícias, por ora". **Leitura adotada:** as notícias entram primeiro. Cada tipo de opinião entra depois, com proposta própria, porque cada um tem problemas próprios de direitos, privacidade e viés. Se a leitura estiver errada, basta dizer.
- **Base:** inventário de fontes de 11/11/2026 (doc do Projeto `claude/inventario_fontes_textuais.md`), conferido de novo hoje (seção 2).
- **Não é parecer jurídico.** Os pontos de direito autoral e LGPD vão para o orientador e, se ele achar necessário, para o setor jurídico da instituição.

---

## 0. Resumo em linguagem simples

1. Hoje o corpus tem só documentos do FNET, que é o que os próprios fundos publicam. Notícias dariam uma segunda voz, a da imprensa.
2. **A pergunta científica é se a notícia traz algo novo.** Muita notícia sobre FII só reescreve um fato relevante ou um comunicado que já está no FNET. Se ela só repete, não acrescenta informação ao modelo, e na literatura o mercado reage menos a notícias "velhas" (`tetlock2011stale`). Por isso a proposta mede a **novidade em relação ao FNET** antes de qualquer uso.
3. **"Fonte aberta" tem dois sentidos, e eles não são a mesma coisa:**
   - **Licença aberta de verdade:** alguém autoriza o uso, como o GDELT ou o portal gov.br.
   - **Arquivo público:** qualquer um consegue baixar, como o CC-NEWS do Common Crawl, mas o texto de cada notícia continua sendo do jornal.

   O segundo tipo exige uma decisão do orientador (D2).
4. **Primeiro passo proposto:** uma **sondagem só de contagem**, sem baixar texto de notícia. Ela responde quantas notícias citam cada um dos 346 FIIs, por ano e por fonte. Sem esse número não dá para decidir nada com responsabilidade.
5. Depois da sondagem, uma regra **fixada desde já** decide se a notícia entra **por fundo** ou só **agregada** (setor ou mercado).

## 1. Problema

O painel semanal precisa de sinais textuais **auditáveis**, que atendam a três condições:
- cada texto tem uma prova independente de quando ficou disponível (`available_at`);
- o vínculo texto→FII é determinístico;
- os originais ficam guardados.

O FNET resolve isso para a voz dos fundos (CD03–CD05). Para a imprensa há quatro dificuldades:
- **Direitos:** o portal de notícias é dono do texto, e a raspagem direta está fora (decisão de 15/11).
- **Tempo:** a data que aparece na página pode faltar ou estar errada, e a página pode ter sido editada depois.
- **Vínculo:** uma notícia pode citar vários fundos, ou citar o gestor e não o fundo.
- **Redundância:** a mesma notícia aparece republicada em vários sites, e muitas só repetem o FNET.

## 2. O que foi conferido hoje (15/11/2026)

| Item | Situação verificada | Consequência |
|---|---|---|
| PL 2338/2023 (exceção de mineração de textos e dados, art. 63 do texto do Senado) | Continua na Câmara. Em outubro de 2026 o parecer ainda não tinha sido apresentado. Em 01/11/2026 o governo dizia querer votar ainda em 2026. | **Não há exceção de mineração em vigor no Brasil.** A situação de 11/11 continua igual. |
| CC-NEWS (Common Crawl) | Arquivo público de notícias desde ago/2016, em WARC com data de captura. Em 2026 associações de editores dos EUA pediram a remoção de conteúdo (carta da News/Media Alliance em 29/04; notificação da Digital Content Next em 03/06). | O conteúdo pode sumir do arquivo no futuro, o que é um risco para a reprodutibilidade. Reforça a regra do projeto de guardar os originais e registrar arquivo WARC, posição e hash. |
| Infini-News (corpus derivado do CC-NEWS; artigo em **preprint**, arXiv 2605.18337) | Cerca de 27,1 milhões de artigos em português, de ago/2016 a abr/2026. Acesso mediante pedido e compromisso de uso só acadêmico. O texto continua sob direito dos editores, e os metadados derivados estão em CC BY 4.0. A própria ficha avisa que a data de publicação "pode faltar ou estar errada". A ficha diz ter um índice que aceita consultas sem baixar o corpus. | É a forma mais barata de **contar** menções a tickers. Usar o **texto** depende de D2. |
| GDELT 2.0 (GKG) | Desde fev/2015. Traz URL, horário em que o artigo foi visto (lotes de 15 min), temas e tom, mas **não traz o texto**. Os artigos em outras línguas são traduzidos por máquina para o inglês antes da análise. Os termos permitem uso ilimitado, com citação e link obrigatórios. | Fonte aberta de verdade. Serve para descobrir URLs, dar prova temporal independente e como medida externa de comparação. O tom do GDELT não substitui o nosso classificador. |
| Agência Brasil (EBC) | A página "Sobre" autoriza a reprodução por veículos de comunicação com fins jornalísticos, citando a fonte. Uso comercial passa pelo licenciamento da EBC. Conteúdo de agências parceiras tem regra própria. A licença CC BY 3.0 antiga não vale para conteúdo produzido depois de 23/02/2017 (nota do Wikimedia Commons). | Acesso livre, mas a autorização escrita é para fins jornalísticos. O uso em pesquisa precisa de confirmação escrita da EBC. |
| Portais gov.br (inclui a CVM) | O rodapé observado no portal gov.br declara CC BY-ND 3.0 para todo o conteúdo. | Licença aberta. A sondagem confere o rodapé nas páginas de notícias da CVM. Por ser "sem derivações", o texto pode ser guardado e redistribuído sem alteração, e a análise interna é permitida. |
| arXiv 2610.20630 (cerca de 160 mil notícias financeiras em PT; aceito no SMC 2026) | A página não traz link nem licença do conjunto de dados, nem diz quais sites foram usados. | Fora, por ora. Pode-se escrever aos autores. |
| Conjunto aberto de notícias sobre FIIs | Nenhum encontrado, de novo. | Confirma o achado de 11/11. |

## 3. As fontes, classificadas pela decisão "Só fontes abertas"

| Classe | Fontes | Texto pode ser usado? | Prova temporal | Cobertura esperada por FII |
|---|---|---|---|---|
| **N-A: licença aberta** | GDELT (metadados e tom); notícias gov.br/CVM (CC BY-ND); Agência Brasil (depois de confirmar com a EBC) | Sim (GDELT não tem texto) | GDELT: horário do lote. gov.br e Agência Brasil: data da página mais captura independente (Wayback ou CC-NEWS) | **Baixa.** CVM e Agência Brasil quase não falam de fundo específico. Servem mais para o nível setor/mercado (Selic, IFIX, regulação). |
| **N-B: arquivo público, texto de terceiros** | CC-NEWS (WARC), Infini-News, Wayback Machine | **Depende de D2** | Data de captura (warc_date, timestamp do Wayback) | **A medir.** É onde provavelmente estão os portais que citam tickers. |
| **Fora** | Raspagem direta de portais; relatórios pagos; X/Twitter; fóruns de investidores | Não | — | — |

**Uso não consumptivo proposto para N-B, se D2 permitir:**
- o texto é processado só internamente;
- o original fica no arquivo privado do projeto;
- o pacote público leva só URL, identificador do WARC, posição, hash, data de captura e os escores derivados, nunca o texto.

É o mesmo desenho já adotado para o FNET (IDs mais hashes). Ainda assim, **não há exceção legal brasileira que cubra isso explicitamente**. Por isso a decisão é do orientador, não do script.

## 4. Desenho proposto (opções com literatura)

Os níveis indicam onde a literatura foi encontrada:
- **[IS]** Information Sciences;
- **[Elsevier]** outra revista Elsevier;
- **[outro]** outra editora;
- **[preprint]** sem revisão por pares.

Quando um nível não tem nada sobre o tema, isso é dito.

### 4.1 Opções de fonte do sinal por fundo

| Opção | Como funciona | A favor | Contra |
|---|---|---|---|
| **A — Só GDELT** | Tom do GKG para artigos em PT vinculados ao fundo | Totalmente aberto. Usado em finanças: emoções do GDELT melhoram previsão macro (`tilly2021macro` [Elsevier]); tom, otimismo, atenção e dispersão do GDELT preveem retorno e volatilidade na China (`shen2022gdelt` [Elsevier]) | Sem texto, o vínculo com o fundo é fraco (os campos do GKG são extraídos da tradução em inglês). O tom vem de tradução automática e de léxico geral, não financeiro. Mede outra coisa, diferente do sentimento do FNET, e por isso não é comparável. |
| **B — Arquivo público + nosso classificador** | GDELT ou CC-NEWS para achar URLs e provar a data; texto do WARC processado internamente com o **mesmo** pipeline do FNET (CD04/CD05 e o classificador 26) | Mesma medida nas duas vozes (fundo e imprensa), o que permite testar a novidade. Prova temporal independente. | Depende de D2. Custo de processamento alto. |
| **C — Só licença aberta (gov.br/CVM, Agência Brasil)** | Coleta das páginas com licença, com captura independente | Direitos mais limpos | Quase nenhuma notícia por fundo. Funciona só como sinal setorial ou de mercado. |

**Recomendação:**
1. **Sondagem primeiro**, comparando A, B e C só com contagens.
2. Se D2 permitir, o provável é um **híbrido**:
   - **B** para o sinal por fundo;
   - **C** para o sinal setorial;
   - **A** como medida externa de robustez. O próprio tom do GDELT serve de comparação, como o Financial PhraseBank serviu para os classificadores.
3. Se D2 não permitir, fica **C + A**, só em nível setorial, e isso vira uma limitação declarada no artigo.

Fontes múltiplas pedem peso por fonte: integrar o sentimento de vários provedores com pesos diferentes melhora a previsão (`gao2022multiplenews` [IS], já na bibliografia). **Este é o único artigo da Information Sciences encontrado que se aplica diretamente a esta frente.**

### 4.2 Data de disponibilidade (`available_at`)

**Regra proposta:**
- `available_at` = **data de captura independente** (warc_date do CC-NEWS, lote do GDELT ou timestamp do Wayback). Se houver mais de uma, vale a mais antiga entre as capturas **do mesmo conteúdo**, conferido por hash.
- A data declarada na página (`publish_date`) é guardada como `publicado_declarado` e usada só na análise de sensibilidade.

**Por quê:**
- O texto que temos é a versão **do momento da captura**. A notícia pode ter sido editada depois da publicação, e a versão capturada pode conter informação acrescentada mais tarde. É o mesmo princípio de safras de dados em tempo real (`croushore2001realtime` [Elsevier], já na bibliografia).
- A data declarada não é confiável:
  - a ficha do Infini-News avisa que ela pode faltar ou estar errada;
  - estimar a data de criação de páginas web é difícil: no padrão-ouro de `salaheldeen2013carbon` [outro], a ferramenta estimou uma data para 75,9% das URLs e acertou o valor em 32,78%.

**Marcas automáticas:**
- `data_incoerente`, se a data declarada for posterior à captura;
- `captura_tardia`, se a captura vier mais de 7 dias depois da data declarada.

O corte da semana segue a regra do FNET: a semana *t* só usa textos com `available_at` ≤ corte de *t*.

Na Information Sciences e nas outras revistas Elsevier, **nada encontrado** especificamente sobre datar notícias da web.

### 4.3 Vínculo notícia→FII (determinístico)

**Nível 1:** ticker exato (`\b[A-Z]{4}11\b`, e variantes de recibo e direito, como 12, 13 e 14, só se já estiverem na tabela de identidade). O ticker é conferido contra a tabela de identidade do CD03, **válida na data**, porque tickers mudam.

**Nível 2:** nome de pregão ou nome registrado do fundo, por correspondência exata. Tem confiança menor e fica marcado como tal.

**Regras:**
- nomes ambíguos ficam numa lista de exclusão versionada;
- uma notícia que cita vários fundos é dividida em frases. A unidade de sentimento é a **frase que cita o fundo**, como já é no CD05/26-A;
- a justificativa é o sentimento por entidade: em manchetes financeiras com várias entidades os sentimentos muitas vezes conflitam, o que pede rótulo por entidade e não por documento (`sinha2022sentfin` [outro]);
- relevância: a literatura de notícias usa um escore de relevância por empresa (`heston2017news` [outro]). Aqui a relevância é proxy simples e fixada antes: o número de menções ao fundo e se ele aparece no título ou no primeiro parágrafo.

Na Information Sciences e nas outras revistas Elsevier, **nada encontrado** sobre vínculo notícia→entidade aplicável aqui.

### 4.4 Duplicatas e novidade

1. **Duplicata exata:** hash do texto normalizado.
2. **Quase duplicata:** shingles e semelhança de Jaccard (`broder1997resemblance`, já na bibliografia). Republicações de agência, como as da Agência Brasil, são agrupadas, e fica a **captura mais antiga**.
3. **Detecção causal:** cada notícia só é comparada com textos **anteriores** a ela, nunca com textos futuros, o que evita olhar para a frente (detecção online de quase duplicatas: `rodier2020neardup` [outro]).
4. **Novidade em relação à imprensa:** a notícia é comparada com as 10 notícias anteriores sobre o mesmo fundo, como na medida de "staleness" de `tetlock2011stale` [outro].
5. **Novidade em relação ao FNET (contribuição própria):** a notícia é comparada com os documentos FNET do mesmo fundo nos *k* dias anteriores. A proposta é *k* = 7, fixado antes da sondagem.

**H-N1:** notícias que repetem o FNET devem ter efeito incremental menor que as notícias novas.

Na Information Sciences e nas outras revistas Elsevier, **nada encontrado** especificamente sobre quase duplicatas em notícias.

### 4.5 Notícia × opinião (dentro dos portais)

Mesmo os portais de notícias publicam colunas e análises. Por isso cada documento recebe uma marca de **gênero**:
1. **Determinística primeiro:** pela seção da URL (`/colunas/`, `/opiniao/`, `/analise/`), com lista versionada por domínio.
2. **Classificador depois, se necessário:** notícia e opinião se separam com atributos linguísticos que resistem à troca de jornal e de assunto (`kruger2017newsopinion` [outro]).

Nesta fase a opinião **fica marcada e de fora** do sinal principal. Ela é a base da fase 2.

### 4.6 Lacuna 2010–2016

- O GDELT começa em fev/2015 e o CC-NEWS em ago/2016. O painel começa em 2010.
- O FNET também é esparso antes de jun/2016 (Ofício-Circular CVM/SIN 4/2016, `cvm2016oficio`). As duas vozes ficam densas na mesma época.

**Regra:** as variáveis de notícia existem a partir de 2016. No walk-forward, as janelas anteriores usam um indicador de "sem cobertura", nunca zero, porque zero seria confundido com "sem notícia".

## 5. Validações pré-registradas (fixadas antes da sondagem)

| Código | O que mede | Critério |
|---|---|---|
| V-N1 cobertura | Fração de semanas-FII (2017–2026) com pelo menos 1 notícia **nova** | ≥ 25%: sinal **por fundo**. Abaixo: sinal **setorial**, mais a contagem de notícias por fundo como variável de atenção (como a "atenção" de `shen2022gdelt`). |
| V-N2 vínculo | Precisão do vínculo numa amostra aleatória de 200 vínculos, conferida à mão | Precisão ≥ 0,95 com limite inferior de Wilson ≥ 0,90. Se falhar, revisar as regras e repetir com amostra nova. |
| V-N3 tempo | Distribuição de (captura − data declarada) | Relatar. Se mais de 20% tiver `captura_tardia`, a análise principal usa só textos com captura até 24 h depois da data declarada. |
| V-N4 novidade | Fração de notícias que repetem o FNET | Relatar. Entra no teste de H-N1. |
| V-N5 direitos | Situação de licença registrada por domínio | Nenhum domínio entra sem situação registrada. |

O limiar de 25% da V-N1 é uma escolha de projeto, não um valor da literatura. Ele fica fixado antes de ver os dados. Abaixo dele, a maioria das semanas teria a variável vazia.

## 6. Primeiro passo: sondagem `CD07a` (somente leitura, só contagens)

**O que faz:** para os 346 tickers e para os nomes de pregão, por ano e por fonte, ela conta:
1. **Infini-News (índice):** menções exatas a cada ticker. Só contagem, sem baixar texto.
2. **GDELT GKG:** numa amostra sistemática de arquivos de 15 minutos (por exemplo, um por semana, de fev/2015 a hoje), conta artigos com língua de origem português por domínio, e URLs que contêm um ticker.
3. **Wayback (CDX):** para os domínios em PT achados no passo 2, conta as URLs capturadas que contêm um ticker. Só metadados.
4. **gov.br/CVM e Agência Brasil:** quantas páginas de notícia citam FIIs, e a conferência do rodapé de licença.

**O que não faz:** não baixa o texto de nenhuma notícia, não acessa portal com termo que proíba automação e não guarda nada além de contagens, URLs e datas.

**Saída:**
- `registry/cd07a_sondagem/`, com manifesto, tabela por ticker × ano × fonte e lista de domínios com a situação de licença;
- números para aplicar a V-N1 numa versão preliminar: o limite superior da cobertura, antes da remoção de duplicatas.

**Onde roda:** no WSL, na `.venv_gilberto`, com urllib. O container não tem acesso a esses sites. Antes de escrever o script vem uma proposta curta própria, a `CD07a`, com prévia, `--write` e self-test, no padrão de sempre.

**Ponto a conferir na implementação:** se a consulta de contagem do índice do Infini-News é pública ou exige aceitar termos. Se exigir, **quem aceita é você**: eu não crio contas nem aceito termos em seu nome. Nesse caso a sondagem roda sem essa fonte e com as outras três.

## 7. Fase 2 (depois): tipos de opinião

Cada tipo terá proposta própria. O que a literatura já indica:

**Colunas e análises:** saem das mesmas fontes N-B, pela marca de gênero (4.5), com a mesma decisão de direitos.

**Relatórios de analistas:** o texto dos relatórios traz informação além da recomendação e do preço-alvo (`asquith2005analyst` [Elsevier]). Os relatórios de FII são em grande parte pagos e por isso continuam fora. Relatórios públicos de bancos, como carteiras mensais em PDF, têm acesso livre, mas o direito continua sendo do banco: é a mesma questão de D2.

**Comentários de investidores:**
- **Evidência mista:**
  - sentimento de microblog ajudou a prever retornos de alguns índices e carteiras (`oliveira2017microblogging` [Elsevier]);
  - 32 milhões de mensagens do Yahoo! Finance não previram retornos (`kim2014message` [Elsevier]);
  - em REITs, o sentimento do Twitter se relacionou com os retornos (`paulus2025twitter` [outro]).
- **Restrições:**
  - dados pessoais, pela LGPD. A base para pesquisa é o art. 7º, IV, "estudos por órgão de pesquisa, garantida, sempre que possível, a anonimização" (`lgpd2018`; estudo técnico da ANPD, `anpd2022pesquisa`);
  - termos de uso das plataformas.
- **Consequência:** só conjuntos já publicados com licença, ou plataformas com termo que permita pesquisa, sempre anonimizados.

Literatura de imóveis, para o artigo:
- sentimento de notícias antecede movimentos de REITs (`ruscheinsky2018media` [outro]; `hausler2018news` [outro]);
- na Information Sciences e nas outras revistas Elsevier, **nada encontrado** sobre notícias e REITs.

Medida de sentimento de notícias em geral:
- validação de índices de sentimento de notícias (`shapiro2022measuring` [Elsevier]);
- revisão de fontes e métodos (`kearney2014textual` [Elsevier], já na bibliografia).

## 8. Decisões pedidas

| Código | Pergunta | Recomendação |
|---|---|---|
| **D1** | Aprovar a direção: sondagem só de contagem primeiro, regras de `available_at`, vínculo e novidade, e validações V-N1 a V-N5 fixadas agora? | Sim |
| **D2** | Para o orientador: o **texto** de arquivos públicos (CC-NEWS, Infini-News, Wayback) pode ser processado só internamente, publicando apenas IDs, hashes e escores? | Levar ao orientador. A sondagem não depende disso. |
| **D3** | A sondagem conta os 346 FIIs ou só os do piloto? | Os 346, porque contar é barato. O piloto é relatado à parte. |
| **D4** | Você quer pedir acesso acadêmico ao Infini-News? O pedido é feito por você. | Opcional. Ajuda a sondagem e é provável que seja necessário se D2 permitir. |
| **D5** | Confirmar a leitura das respostas: notícias agora, opiniões na fase 2. | — |

## 9. Referências usadas nesta proposta (chaves no `referencias_corpus_textual.bib`)

**Já estavam na bibliografia:** `gao2022multiplenews` [IS], `croushore2001realtime` [Elsevier], `kearney2014textual` [Elsevier], `broder1997resemblance` [outro], `cvm2016oficio`.

**Novas:**
- **[Elsevier]:** `tilly2021macro`, `shen2022gdelt`, `asquith2005analyst`, `oliveira2017microblogging`, `kim2014message`, `shapiro2022measuring`.
- **[outro]:** `tetlock2011stale`, `heston2017news`, `sinha2022sentfin`, `kruger2017newsopinion`, `rodier2020neardup`, `salaheldeen2013carbon`, `ruscheinsky2018media`, `hausler2018news`, `paulus2025twitter`.
- **[preprint]:** `lazzaroni2026infininews`, `bandeira2026ptnews`.
- **Fontes de dados, normas e documentos:** `infininews2026corpus`, `gdelt_termos`, `commoncrawl2016ccnews`, `ebc_agenciabrasil_sobre`, `lgpd2018`, `anpd2022pesquisa`, `pl2338_2023`, `dcn2026commoncrawl`.
