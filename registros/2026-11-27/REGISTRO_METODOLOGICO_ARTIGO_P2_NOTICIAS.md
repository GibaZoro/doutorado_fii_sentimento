# Registro metodológico para o artigo — Parte 2: notícias e opiniões (frente aberta em 15/11/2026)

- **Atualizado em:** 26/11/2026, 19h (CD07 e CD07a aprovadas; sondagem executada e conferida, seções N8c e N8d; perguntas do usuário na N8e; mensagem ao orientador na N8f; resposta do orientador e preços das APIs na N8g).
- **Divisão de 26/11:** as seções N8h, N8i e N8j (coleta nos portais, CD07b) passaram para a **Parte 3**, `REGISTRO_METODOLOGICO_ARTIGO_P3_CD07b_PORTAIS.md` (no Projeto, `claude/registro_metodologico_artigo_p3_cd07b.md`), com a numeração mantida. Esta Parte 2 ficou grande demais para ser lida inteira de uma vez, como já tinha acontecido com a Parte 1. As pendências da frente de notícias continuam aqui, na N9. A bibliografia das Partes 2 e 3 é a mesma (`referencias_corpus_textual_p2.bib`).
- **Relação com a Parte 1:** a Parte 1 (`REGISTRO_METODOLOGICO_ARTIGO.md`) cobre o FNET, de CD01 a CD06. Esta Parte 2 cobre as fontes de imprensa e opinião. As duas seguem as mesmas regras de governança (seção 1 da Parte 1). Desde 15/11 a bibliografia está em dois arquivos, com chaves únicas entre eles: `referencias_corpus_textual.bib` (Parte 1: FNET, CD01–CD06) e `referencias_corpus_textual_p2.bib` (Parte 2: notícias e índice de mercado). Em LaTeX: `\bibliography{referencias_corpus_textual,referencias_corpus_textual_p2}`. O registro foi dividido porque a Parte 1 ficou grande demais para ser lida inteira de uma vez.
- **Citações:** no formato `[chave]`.

---

## N1. Por que incluir notícias

- O corpus da Parte 1 é a voz dos próprios fundos (FNET). As notícias seriam uma segunda voz, a da imprensa.
- **Pergunta científica (H-N1):** a notícia acrescenta informação além do FNET? Notícias que só reescrevem um documento FNET recente devem ter efeito incremental menor.
  - Base: o mercado reage menos a notícia "velha", medida pela semelhança com as notícias anteriores [tetlock2011stale].
  - **Contribuição própria:** medir a novidade também em relação aos documentos FNET do mesmo fundo nos 7 dias anteriores.

## N2. Decisões do usuário (15/11/2026)

- **Direitos:** "Só fontes abertas", isto é, arquivos públicos e conjuntos com licença, sem raspar portais.
- **Opiniões:** foram marcados os três tipos (colunas e análises, relatórios de analistas, comentários de investidores) e também "Só notícias, por ora". A leitura registrada é notícias agora e opiniões numa fase 2, com proposta própria por tipo. A confirmação foi pedida ao usuário (D5 da proposta).
- **Regra de aprovação:** só "aprovado" ou "ok" aprovam. Respostas como "vamos lá" servem para tirar dúvidas.
- **Decisões sobre a proposta CD07** (mensagem "Aprovado", 15/11, depois de esclarecidas as dúvidas):
  - **D1 aprovada:** a direção da proposta (sondagem primeiro; regras de `available_at`, vínculo e novidade; V-N1 a V-N5).
  - **D2 aprovada pelo usuário:** o texto de arquivos públicos e de datasets declarados abertos pode ser processado só internamente. O original fica no arquivo privado do projeto. O pacote público (o orientador sugeriu registrar o dataset no Zenodo, mais adiante) leva link, localização no arquivo, hash, datas e escores, sem o texto. Com isso, qualquer revisor pode buscar o mesmo registro na fonte e conferir o hash.
  - **Datasets abertos:** podem entrar. A ressalva registrada é que a licença aberta muitas vezes é do **conjunto**, dada por quem o montou, e não do **texto**, que continua do jornal. Esses datasets seguem a regra de D2. Só entram sem essa ressalva os textos licenciados pelo próprio dono.
  - **D5:** notícias e opiniões juntas na sondagem e separadas na medida. Cada tipo vira uma variável própria, porque fato e opinião são construtos diferentes [kruger2017newsopinion]. Comentários de pessoas seguem a LGPD.

## N3. Situação das fontes e da lei (verificada em 15/11/2026)

- **PL 2338/2023** [pl2338_2023]: continua na Câmara. Em outubro de 2026 o parecer não tinha sido apresentado. **Não há exceção de mineração de textos e dados em vigor no Brasil.**
- **CC-NEWS** [commoncrawl2016ccnews]: arquivo público desde ago/2016, com data de captura em cada registro WARC. Em 2026 associações de editores dos EUA pediram a remoção de conteúdo do Common Crawl [dcn2026commoncrawl], o que cria um risco de reprodutibilidade. Mitigação: guardar os originais e registrar arquivo WARC, posição e hash.
- **Infini-News** [infininews2026corpus; lazzaroni2026infininews, preprint]:
  - cerca de 27,1 milhões de artigos em PT, de ago/2016 a abr/2026;
  - acesso mediante pedido, para uso acadêmico;
  - texto sob direito dos editores;
  - a data de publicação declarada pode faltar ou estar errada.
- **GDELT** [gdelt_termos]:
  - uso ilimitado com citação e link;
  - GKG desde fev/2015;
  - não traz o texto, e o tom vem de tradução automática;
  - na literatura: emoções do GDELT melhoram previsão macro [tilly2021macro]; medidas do GDELT preveem retorno e volatilidade na China [shen2022gdelt].
- **Agência Brasil** [ebc_agenciabrasil_sobre]: reprodução autorizada a veículos, com fins jornalísticos e citando a fonte. Para uso em pesquisa, é preciso confirmação escrita.
- **gov.br/CVM:** rodapé com CC BY-ND 3.0 observado no portal gov.br; a conferência nas páginas da CVM fica para a sondagem.
- **Conjuntos prontos:** o arXiv 2610.20630 [bandeira2026ptnews, preprint] não traz link nem licença do conjunto. Nenhum conjunto aberto de notícias sobre FIIs foi encontrado.
- **Checagem técnica para a sondagem (15/11/2026):**
  - **Índice de contagem do Infini-News:** restrito à rede da universidade; a liberação externa está em andamento [infininews2026blog].
  - **GDELT:** o fluxo traduzido tem lista de arquivos própria [gdelt2015v2]. O lote GKG de 15 min mais recente tinha 6,66 MB compactado.
  - **Wayback CDX:** a consulta por URL exata é aberta; filtros por expressão regular são documentados [waybackcdx_doc]. As consultas por domínio podem exigir autorização em sites populares (relato de terceiros, maio/2026, a conferir na prática).
  - **Notícias da CVM:** rodapé CC BY-ND 3.0, listagem com data e resumo, 30 itens por página, sem RSS [cvm_noticias].
  - **Dataset do Hugging Face** [lucasalmda2025ptnews]:
    - títulos e descrições de InfoMoney, Valor e Exame, de 2016 a 2025, sem texto completo e sem data de captura;
    - MIT declarado, mas com aviso de que os artigos são protegidos (uso em pesquisa e ensino);
    - totais divergentes na ficha (43.363 e 56.498).
- **Datasets de comentários de investidores sobre FIIs:** nenhum aberto encontrado. O DANTEStocks [difelippo2025dantestocks] tem tweets sobre ações do Ibovespa, não sobre FIIs.

## N4. Classes de fonte

- **N-A, licença aberta:** GDELT, gov.br/CVM e Agência Brasil (esta depois de confirmar com a EBC).
- **N-B, arquivo público com texto de terceiros:** CC-NEWS, Infini-News, Wayback e datasets cuja licença é só do conjunto. **D2 aprovada pelo usuário em 15/11:** o texto é processado só internamente, e o pacote público leva IDs, hashes, datas e escores (seção N2).
- **Fora:** raspagem direta de portais, relatórios pagos, X/Twitter e fóruns.

## N5. Regras metodológicas (CD07, aprovadas em 15/11/2026)

1. **`available_at`** = data de captura independente; a data declarada na página fica só para a análise de sensibilidade.
   - A versão capturada é a que temos, e a página pode ter sido editada depois da publicação. É o princípio das safras em tempo real [croushore2001realtime].
   - Datar páginas web é difícil [salaheldeen2013carbon].
   - Marcas automáticas: `data_incoerente` e `captura_tardia` (mais de 7 dias).
2. **Vínculo:**
   - ticker exato, conferido contra a tabela de identidade do CD03 válida na data;
   - nome de pregão como nível de menor confiança;
   - unidade de sentimento = frase que cita o fundo, porque é preciso sentimento por entidade [sinha2022sentfin];
   - relevância como proxy fixada antes da sondagem [heston2017news].
3. **Duplicatas:** hash exato e shingles [broder1997resemblance], comparando cada notícia só com textos anteriores [rodier2020neardup]. A novidade é medida contra a imprensa [tetlock2011stale] e contra o FNET.
4. **Gênero (notícia × opinião):** primeiro pela seção da URL; depois por classificador, se necessário [kruger2017newsopinion]. A opinião fica fora do sinal principal nesta fase.
5. **Lacuna 2010–2016:** as variáveis de notícia começam em 2016. Antes disso entra um indicador de "sem cobertura", nunca zero.
6. **Múltiplas fontes:** peso por fonte [gao2022multiplenews].

## N6. Validações pré-registradas (fixadas antes de qualquer dado)

- **V-N1:** se ≥ 25% das semanas-FII de 2017–2026 tiverem notícia nova, o sinal é por fundo. Se não, o sinal é setorial, mais a contagem por fundo como variável de atenção [shen2022gdelt]. O limiar de 25% é escolha de projeto, não valor da literatura.
- **V-N2:** precisão do vínculo ≥ 0,95, com limite inferior de Wilson ≥ 0,90, em 200 vínculos conferidos à mão.
- **V-N3:** distribuição de captura − data declarada. Se mais de 20% tiver `captura_tardia`, a análise principal usa só capturas até 24 h depois da data declarada.
- **V-N4:** fração de notícias que repetem o FNET (entra no teste de H-N1).
- **V-N5:** situação de licença registrada para todo domínio usado.

## N7. Fase 2 (planejada): tipos de opinião

- **Relatórios de analistas:** o texto informa além da recomendação [asquith2005analyst]. Os de FII são em geral pagos, então ficam fora; os públicos dependem de D2.
- **Comentários de investidores:**
  - evidência mista [oliveira2017microblogging; kim2014message]; em REITs há relação com o Twitter [paulus2025twitter];
  - LGPD: art. 7º, IV, estudos por órgão de pesquisa com anonimização [lgpd2018; anpd2022pesquisa];
  - só conjuntos licenciados ou plataformas com termo que permita pesquisa.
- **Imóveis/REITs na literatura:** o sentimento de notícias antecede o mercado [ruscheinsky2018media; hausler2018news]. Não foi encontrado nada sobre o tema na Information Sciences nem em outras revistas Elsevier.
- **Medida de sentimento de notícias em geral:** [shapiro2022measuring; kearney2014textual].

## N8. Lacunas de literatura (para a seção de método do artigo)

- **Information Sciences:** só [gao2022multiplenews] se aplica diretamente a esta frente.
- **Nada encontrado na Information Sciences nem em outras revistas Elsevier sobre:**
  - datar notícias da web;
  - vínculo notícia→fundo;
  - quase duplicatas em notícias;
  - notícia × opinião;
  - notícias e REITs.
- Esses pontos se apoiam em outras editoras e em conferências, o que deve ser declarado no artigo.
- **De onde vieram os dados dos estudos de referência** (pergunta do usuário em 15/11; conferido nos resumos e páginas dos artigos):
  - **REITs:**
    - [ruscheinsky2018media]: cerca de 125 mil manchetes de Bloomberg, Financial Times, Forbes e WSJ;
    - [hausler2018news]: manchetes da base S&P Global Market Intelligence (SNL), cedidas pelo provedor;
    - [paulus2025twitter]: Twitter.
    - São todas fontes pagas ou de acesso restrito, nenhuma com dataset publicado e nenhuma sobre o Brasil.
  - **Brasil (ações, não FIIs):**
    - [carosia2021investment, Elsevier]: notícias de três grandes portais brasileiros, coletadas diretamente;
    - [januario2022]: o único conjunto publicado (REDU, CC BY-NC, 828 notícias já pré-processadas).
  - **FIIs:**
    - nenhum estudo de sentimento **textual** de notícias foi encontrado;
    - a dissertação [silva2026sentimentofii] mede sentimento do investidor em FIIs com índice de proxies de mercado (ACP), sem texto. É uma referência possível de comparação para o sinal textual.
  - **Consequência para o artigo:** a literatura usou bases pagas ou coleta direta em portais. O uso só de fontes abertas e auditáveis é uma escolha deste projeto, com custo de cobertura medido na CD07a, e deve ser declarado como tal.

## N8b. Sondagem CD07a: aprovação e implementação (15/11/2026)

**Aprovação:** a proposta `PROPOSTA_CD07a_sondagem_noticias_v1.md` foi aprovada ("Aprovado"), com:
- E1: orçamento de 20 GB no CC-NEWS;
- E2: 1 arquivo GKG traduzido do GDELT por semana;
- E3: os 346 FIIs;
- E4: guardar os zips do GDELT;
- E5: BigQuery fora.

**Script:** `scripts/cd07a_sondar_noticias.py`, revisão 1.0.0 (sha256 665d4402…). Só biblioteca padrão mais pandas; nenhum pacote novo.

**Métodos registrados para o artigo:**
- **Amostra do GDELT:** semanas de segunda a domingo, desde 16/02/2015, só semanas completas até a data `--ate`. Um arquivo GKG traduzido por semana, sorteado com semente própria por semana (semente + 21), para que a amostra não mude se a lista de arquivos crescer. O md5 de cada arquivo é conferido contra a lista oficial. Ficam só as linhas com `srclc:por`.
- **Amostra do CC-NEWS:**
  - estratificada por ano, com o orçamento dividido igualmente entre os anos (de ago/2016 até o último mês completo);
  - dentro do ano, os arquivos são sorteados em rodízio pelos meses (semente + 22), com pelo menos um arquivo por ano;
  - os registros são lidos membro a membro do gzip, e cada ponteiro (posição e tamanho comprimidos) permite reler o registro exato pela fonte;
  - português do Brasil = domínio `.br` ou `<html lang="pt-BR">`; outros registros em português são contados à parte;
  - o texto é extraído sem `script`, `style` e comentários; o título é contado separadamente do corpo;
  - a data declarada vem de metatags (`article:published_time`, `datePublished`, JSON-LD). Quando falta o fuso, assume-se America/Sao_Paulo e o registro fica marcado.
- **Ticker:** só os da lista do CD01, com fronteira de caractere (por exemplo, `XPML110` não conta). Uma unit de ação como `KLBN11` não conta, porque não está na lista.
- **Nome do fundo (menor confiança):** nome normalizado, sem termos genéricos ("fundo de investimento imobiliário", "FII" e outros), com pelo menos 12 caracteres e 2 palavras. Nomes que valem para mais de um fundo são excluídos.
- **Estimativa anual:** total de arquivos do ano × média por arquivo da amostra, com IC 95% por bootstrap de arquivos (B = 2000, semente + 24), só nos agregados.
- **V-N1 preliminar:** aproximação de Poisson, P(semana-FII com ≥ 1 menção) = 1 − exp(−λ), com λ = estimativa anual ÷ semanas do ano. O denominador é todos os FIIs × todas as semanas, então a cobertura dos fundos listados há menos tempo fica subestimada. As menções não têm duplicatas removidas nem vínculo conferido.
- **Wayback:** primeira captura por URL exata, com Retry-After respeitado e parada após 5 respostas 429 seguidas.
- **CVM:** listagem paginada, conferência do rodapé CC BY-ND em cada página e corte na primeira página sem itens novos.

**Testes:** self-test offline com 78 verificações, aprovado no ambiente do Claude (Python 3.13, pandas 3) e na VM (Python 3.10, pandas 2.3). Cobre:
- WARC sintético com releitura pelo ponteiro;
- fronteira de ticker, língua, título × corpo sem script, Content-Encoding gzip e datas declaradas;
- GKG com `srclc:por`;
- amostragem reprodutível, estratificada e dentro do orçamento;
- CVM com e sem rodapé de licença;
- HTTP com 429 e Retry-After, falha de rede e recusa 403;
- dataset do Hugging Face;
- publicação com manifesto e sem sobrescrita;
- zip local adulterado, que é registrado e não sobrescrito.

**Limite do ambiente:** a VM não acessa as fontes. Por isso os formatos reais (lista do GDELT, listagem da CVM, API do Hugging Face) são conferidos na prévia no WSL, antes do `--write`.

**Instalação e prévia no WSL (15/11/2026, manhã):**
- **Self-test no projeto:** 79 verificações. O CD01 real tem 346 tickers (coluna `FII`) e 549 nomes para busca (coluna `nome_normalizado`); 1 nome ambíguo foi excluído.
- **M1 GDELT:** a lista traduzida tem 399.064 arquivos. São 611 semanas e 611 arquivos sorteados, somando **6,18 GB**, acima dos cerca de 4 GB estimados pelo tamanho do lote atual.
- **M2 CC-NEWS:**
  - há 123 meses com lista;
  - total de arquivos por ano: 2016: 207; 2017: 1.583; 2018: 2.613; 2019: 3.536; 2020: 5.395; 2021: 6.605; 2022: 7.956; 2023: 8.318; 2024: 6.224; 2025: 5.988; 2026: 3.909;
  - com 20 GB, foram sorteados 12 arquivos (11,38 GB, cerca de 0,95 GB cada): 2 em 2016 e 1 nos outros anos;
  - o orçamento dividido igualmente por ano (1,82 GB) não comporta dois arquivos de cerca de 0,95 GB, por isso 8,6 GB ficam sem uso;
  - com 1 arquivo por ano, o bootstrap não dá IC anual.
- **M4 CVM:** 30 itens na primeira página, com a licença CC BY-ND encontrada. O leitor da listagem funciona com a página real.
- **M5:** 130 datasets no inventário. O alvo está aberto (sem acesso restrito), com 1 arquivo de 0,04 GB.
- **Download previsto no padrão:** 17,59 GB, cerca de 0,6 h pela vazão medida.
- **Decisão do usuário (E1 revisado, "aprovado", 15/11/2026 10h28):** orçamento do CC-NEWS de **24 GB**, para ter 2 arquivos por ano e um IC anual, ainda que grosseiro (n = 2). A decisão foi tomada depois de ver a prévia e antes de qualquer conteúdo. Comando: `--ate 2026-11-15 --orcamento-gb 24 --write`, com log em `registros/2026-11-15/cd07a_write_20261115.log`.

## N8c. Sondagem CD07a: resultados da execução (15/11/2026, tarde)

**Execução:** `--ate 2026-11-15 --orcamento-gb 24 --write`, iniciada às 10h29. Os cinco módulos terminaram com status ok. Publicado em `data/text_corpus/registry/cd07a_sondagem_v1/`. Log: `registros/2026-11-15/cd07a_write_20261115.log`.

**Números brutos (do resumo):**
- **M1 GDELT:**
  - 611 arquivos, com 68.131 linhas de origem portuguesa e 6 URLs marcadas;
  - menções a ticker na URL ou no título: só 3 na amostra (2 em 2025 e 1 em 2026), nenhuma de 2015 a 2024.
- **M2 CC-NEWS:**
  - 22 arquivos (2 por ano), com cerca de 10,3 mil registros PT-BR no total (de 98 a 2.596 por arquivo);
  - **nenhuma** menção a ticker, nem no título nem no corpo;
  - 43 registros casaram só pelo nome do fundo (nível de menor confiança), e são esses os 43 ponteiros.
- **Estimativas anuais:** com n = 2 arquivos por ano, os intervalos do bootstrap só indicam a ordem de grandeza.
- **V-N1 preliminar** (limiar pré-registrado: 25%):
  - nomes no CC-NEWS: 0,49% das semanas-FII;
  - GDELT, URL ou título: 0,08%.
- **Prévia da V-N3**, sobre os 43 ponteiros por nome, dos quais 26 têm data declarada:
  - captura − data declarada: mediana de 8,7 h, p10 de 0,8 h e p90 de cerca de 3,2 anos (páginas antigas recapturadas);
  - nenhuma data incoerente;
  - captura tardia (mais de 7 dias): 15,4%.
- **Wayback:** por desenho, o M3 consulta só URLs com ticker. Como o CC-NEWS não teve nenhuma, foram consultadas apenas as 3 URLs do GDELT, mais as 20 consultas por domínio. Por isso não houve comparação entre Wayback e WARC (n = 0). Além disso, as 23 consultas feitas esgotaram o tempo (seção N8d).
- **M4 CVM:** 5.294 notícias; 65 citam FII (1,2%); nenhuma cita ticker; licença CC BY-ND presente em todas as páginas.
- **M5 Hugging Face:**
  - o dataset `lucasalmda/pt-br-financial-news-sentiment` tem **56.498** registros, o que resolve a divergência da ficha;
  - 3 têm ticker no título e 5 na descrição; 85 (0,15%) citam termo de FII;
  - o inventário tem 130 datasets.

**Leitura preliminar, antes de conferir os arquivos de saída:**
- **V-N1:** o resultado fica duas ordens de grandeza abaixo do limiar. Pela regra pré-registrada, isso aponta para o sinal **setorial**, mais a contagem por fundo como variável de atenção.
- **Até no noticiário financeiro especializado** (o dataset de InfoMoney, Valor e Exame), ticker de FII em título ou descrição é raro (8 em 56.498).
- **Ressalvas:**
  - a sondagem mede a cobertura **dos arquivos abertos**, não da imprensa. Se os portais especializados em FII não estiverem no CC-NEWS ou no GDELT, o zero reflete a cobertura do arquivo. A tabela de domínios responde isso;
  - os 43 casamentos por nome podem incluir falsos positivos (nome de fundo igual ao de um shopping ou de um edifício, por exemplo). Precisam ser conferidos à mão.
- **Conferências pendentes** nos arquivos de saída:
  - domínios brasileiros presentes e se há portais financeiros entre eles;
  - os 43 ponteiros por nome;
  - as 6 URLs do GDELT;
  - status HTTP do Wayback;
  - contagem de termos de FII por arquivo.

## N8d. Conferência dos arquivos de saída da CD07a (15/11/2026, 16h40)

Os arquivos foram copiados para `registros/2026-11-15/cd07a_sondagem_v1/`. Os sha256 dos 11 arquivos conferem com o manifesto.

- **Os 43 casamentos por nome eram todos falsos positivos** (precisão 0/43). Casaram 3 fundos (PRSV11 21 vezes, NVHO11 19, HCRI11 3), e todas as páginas tratam de outros assuntos, como futebol, polícia, Círio de Nazaré e saúde pública. Pelo conteúdo, os nomes desses fundos coincidem com nomes de lugar, avenida ou hospital.
  - Com isso, a V-N1 do CC-NEWS é **zero**: nenhuma menção real a um fundo nos 10.338 registros PT-BR.
  - **Regra para a coleta:** nome de fundo só conta com contexto de FII por perto (sigla, "fundo" ou ticker). Sem isso, o nome fica fora.
- **Menções reais a fundo nas fontes abertas:** só 3, todas no GDELT e com ticker. Duas são do InfoMoney (HGRE11 em mai/2025 e TRXF11 em set/2025) e uma do E-Investidor/Estadão (KNCR11, mar/2026).
- **Termos genéricos de FII** (sinal setorial):
  - **GDELT** (só URL e título): 6 em 68.131 registros PT; 1 em 2017 e 5 em 2025–2026.
  - **CC-NEWS** (texto completo): 4 em 10.338; 2 no Valor (valor.globo.com) e 2 em jornais regionais do Nordeste.
  - **Extrapolação grosseira** (Poisson sobre a amostra, sem ajuste por ano): GDELT de cerca de 2 a 14 notícias por semana; CC-NEWS de cerca de 5 a 46. A incerteza é de uma ordem de grandeza.
- **Cobertura das fontes:**
  - **CC-NEWS:** 314 domínios brasileiros, dominados por Estadão, Globo/G1 e jornais regionais. O InfoMoney não aparece na amostra; o Valor aparece com 116 registros.
  - **GDELT:** 875 domínios em português, incluindo Portugal. InfoMoney (222), Valor (137) e Exame (36) aparecem.
  - **Portais especializados em FII** (Suno, FIIs.com.br, Clube FII, Funds Explorer): não aparecem em nenhuma das duas fontes. A raspagem direta está fora pela decisão de usar só fontes abertas.
  - **Volume do GDELT:** os registros PT por arquivo caem de cerca de 170 (2015) para cerca de 80 (2026). A cobertura em português do GDELT diminuiu.
- **Dataset do Hugging Face:**
  - termos de FII aparecem em 85 dos 56.498 registros, sendo 76 do Valor;
  - há de 0 a 14 por ano, crescendo a partir de 2020;
  - ticker aparece em 8 registros, de 2022 a 2025.
- **CVM:** as 65 notícias sobre FII são regulatórias (ofícios, consultas públicas, julgamentos). Servem como eventos regulatórios do setor, não como cobertura de imprensa.
- **Wayback:**
  - todas as 23 consultas (3 por URL e 20 por domínio) esgotaram o tempo (status 0, nenhuma resposta 403 nem 429);
  - cada uma levou cerca de 10 min (6 tentativas de 90 s), o que somou cerca de 3,7 h das 5,3 h da execução;
  - a regra de parada só olhava respostas 429. **Regra para próximas versões:** parar também após timeouts seguidos.
- **CC-NEWS:** 21 respostas 503 foram superadas pelas novas tentativas, e os 22 arquivos foram lidos completos (22,9 GB em 38 min).

**Conclusão preliminar para a V-N1:** com cerca de 0,08% das semanas-FII no GDELT e 0% no CC-NEWS (já descontados os falsos positivos de nome), o sinal **por fundo** não é viável com fontes abertas. Pela regra pré-registrada, o caminho é o **sinal setorial**. O volume de notícias setoriais ainda é incerto demais (2 a 46 por semana, conforme a fonte) para desenhar a medida. A decisão sobre o próximo passo é do usuário.

## N8e. Perguntas do usuário em 15/11 (17h): índice de mercado e API do X

**Índice de sentimento de mercado, como na dissertação da UFPB [silva2026sentimentofii]:**
- É o método clássico: primeiro componente principal de proxies de mercado [baker2006sentiment]. A versão por PLS remove o ruído comum e prevê melhor [huang2015aligned].
- **Argumento central para o projeto:** [jiang2019manager, Elsevier] mede o sentimento dos **gestores** no texto das divulgações e acha correlação baixa com o índice de sentimento do **investidor**, ou seja, informação complementar. O valor de 0,13 vem da versão de trabalho; conferir na versão publicada antes de citar o número (por isso ficou fora da mensagem ao orientador).
  - É exatamente o desenho FNET (voz dos gestores) + índice de mercado (voz dos investidores).
  - Permite testar se o texto acrescenta informação além do sentimento de mercado.
- **Proxies possíveis para FIIs, a conferir na proposta:**
  - desconto ou ágio sobre o valor patrimonial (P/VP), análogo direto do desconto de fundo fechado de Baker e Wurgler;
  - número e volume de emissões;
  - giro;
  - número de cotistas (informe mensal da CVM);
  - spread do dividend yield contra a NTN-B.
- **Cuidados:**
  - as proxies vêm de preço, então entram defasadas e com `available_at`;
  - o ACP/PLS é reestimado em janela expansiva, nunca na amostra inteira, para evitar olhar o futuro;
  - o índice não é texto e não substitui a contribuição de PLN; entra como controle e referência de comparação.
- **Situação:** é ideia do usuário e pede proposta própria (CD08). Nada foi decidido.
- **Dados (conferido em 15/11, no `02_DICIONARIO_VARIAVEIS.md` da base OkaneBox, a mesma do painel semanal):**
  - **Já estão na base:**
    - cotações com preço, quantidade e volume (giro e iliquidez);
    - demonstrativos com patrimônio líquido, cotas emitidas (a variação mostra as emissões), valor patrimonial por cota (base do P/VP), número de cotistas e dividend yield mensal;
    - proventos com data-com.
  - **Bloco macro do painel** (script 06, `config/config.yaml`, conferido em 15/11): Meta Selic, CDI, IPCA (pela data de divulgação), PTAX e **IFIX** (B3, só a partir de 03/09/2012, data em que o índice começou a ser divulgado; os valores retroativos ficam fora).
  - **Falta só:** juros reais (NTN-B), de fonte pública como Tesouro, ANBIMA ou Banco Central. Uma alternativa sem coleta nova é o spread do dividend yield contra a Selic ou o CDI, que já estão no bloco macro.
  - **Cuidado:** os demonstrativos são mensais e entregues com atraso. Entram pela data de entrega (`available_at`), não pela data de referência.

**Raspagem de Suno, FIIs.com.br, Clube FII e Funds Explorer** (pergunta do usuário, 15/11, 17h20):
- **Termos de uso conferidos:**
  - Suno: veda a reprodução e a distribuição do conteúdo, no todo ou em parte, sem autorização prévia (termos de 31/10/2025);
  - Funds Explorer: veda copiar, reproduzir, publicar e criar trabalhos derivados a partir das informações do site;
  - FIIs.com.br e Clube FII: termos não lidos até agora. O Clube FII tem fórum, portanto há dados pessoais e a LGPD se aplica.
- **Lei:** não há exceção de mineração de textos em vigor (PL 2338/2023 ainda na Câmara). Baixar o texto para processar já é uma cópia, mesmo que só os links sejam publicados.
- **Auditabilidade:** publicar só links, sem guardar o original, contraria a regra do projeto de preservar todo original com sha256 e a prova de `available_at`. Páginas mudam ou somem, e o revisor não consegue conferir.
- **Leitura registrada (não é parecer jurídico):** não raspar sem autorização escrita. O caminho limpo é pedir autorização de uso em pesquisa a cada portal e levar a questão ao orientador e ao setor jurídico da instituição.

**API do X (Twitter)**, conferida na página oficial em 15/11/2026 [xapi_pricing2026]:
- leitura a US$ 0,005 por post, com teto de 3 milhões de leituras por mês;
- contagem no arquivo completo a US$ 0,010 por pedido;
- a página não diz se a busca de posts antigos está liberada no pagamento por uso. Fontes de terceiros divergem: algumas dizem que sim, outras que só no Enterprise (cerca de US$ 42 mil por mês). **Resolvido em 19/11 (seção N8g):** a página oficial de Enterprise confirma a busca no arquivo completo no pagamento por uso;
- os planos fixos antigos (Basic US$ 200 e Pro US$ 5.000 por mês) estariam fechados a novos assinantes, segundo terceiros;
- **restrições que continuam:** LGPD (dados pessoais), termos de uso do X e risco de reprodutibilidade (posts apagados). A exclusão do X decidida em 11/11 continua valendo até nova decisão.

## N8f. Proposta de ajuste enviada ao orientador (15/11/2026, noite)

**Mensagem enviada pelo usuário**, curta, em quatro pontos:
1. As notícias em fontes abertas não servem como sinal por fundo: cerca de 0,08% das semanas-FII têm notícia, os portais especializados não estão nos arquivos abertos e raspar esbarra em termos de uso e direitos autorais.
2. O FNET continua sendo a fonte textual, como voz dos gestores. A mensagem resume o piloto (cerca de 4,6 mil documentos desde 2016, cerca de 130 mil frases narrativas, padrão-ouro de 500 frases com 150 para concordância) e cita evidência brasileira de que o tom dos gestores importa [vianajunior2020calls].
3. Acrescenta-se um índice de sentimento do investidor com indicadores de mercado [baker2006sentiment], com dados da base do painel. A complementaridade entre as duas medidas está em [jiang2019manager].
4. Perguntas ao orientador: se concorda; se a universidade tem base de notícias licenciada para pesquisa.

Anexos: Baker e Wurgler (2006) e Jiang et al. (2019).

**Literatura recente achada no Portal CAPES** (busca pública, 15/11):
- [chen2023employee, Elsevier]: sentimento de funcionários, complementar ao de investidor e gestor;
- [xu2022managernews, Elsevier]: sentimento dos gestores pelo tom das notícias;
- [chiang2023reit, Elsevier]: proxies de sentimento e REITs;
- [reis2020eursent, Elsevier]: índice de sentimento fora dos EUA;
- [gambarelli2025news, Elsevier]: sentimento de notícias na Europa;
- [vianajunior2020calls]: Brasil, teleconferências.

Nenhum artigo da Information Sciences nem sobre sentimento em FIIs apareceu nessas buscas. Kasirian e Tsafack (2026) aparece com revista incoerente no portal e não foi incluído.

**Correção:** o artigo de Viana Junior et al. é de 2019 (v. 12, n. 3), não de 2020 como lista o Portal CAPES. A chave `vianajunior2020calls` foi mantida, e o campo `year` está correto.

**Situação:** nada decidido. A proposta formal (CD08, índice de sentimento de mercado) só será escrita depois da resposta do orientador.

## N8g. Resposta do orientador e preços das APIs (19/11/2026)

**Resposta do orientador** (áudios de WhatsApp, transcritos pelo próprio app; trechos com erro de transcrição foram lidos pelo contexto):
- Ele tem muitas bases baixadas há tempos, "já pensando no seu trabalho": informações e notícias sobre fundos brasileiros, tiradas de sites sobre fundos. Pode ser que não cubram todos os fundos. Vai enviá-las quando voltar de viagem. **Esclarecimento do usuário (20/11, 16h42):** essas "bases" eram os sites e datasets que o orientador enviou em 20/11 (seção N8h). Não há outra base a receber. As fontes do dataset são: FNET, portais e datasets prontos.
- FNET mais índice de mercado não basta: "não é só esses dados aí".
- **Desenho sugerido:** fazer a parte "igual à do Graciano" e depois filtrar os fundos que têm informação nas bases dele, usando só esses na proposta. **Correção (20/11):** o nome certo é Glaciano. A "parte igual à do Glaciano" é o núcleo herdado (scripts 00–23 e o artigo dele), já reproduzido no projeto.
- Pediu o preço da API do X e de APIs de notícias, incluindo a de um artigo cujo nome ele esqueceu. Acredita que não seja caro e que pode haver verba; o usuário se ofereceu para ajudar a pagar.
- **Objetivo declarado:** um trabalho "o mais robusto e forte possível" para publicar, porque repetir o que já se faz dificulta a publicação.
- **Reunião:** marcada pelo usuário para 19/11.

**Situação:**
- nenhuma proposta nova foi aprovada;
- a frente de notícias continua aberta, com três fontes candidatas: as bases do orientador, a API do X e APIs de notícias pagas;
- o índice de mercado (N8e) não foi descartado, mas também não basta sozinho.

**Preços conferidos nas páginas oficiais em 19/11:**
- **X** [xapi_pricing2026; xapi_enterprise2026]:
  - US$ 0,005 por post lido, com teto de 3 milhões de leituras por mês;
  - contagem no arquivo completo a US$ 0,010 por pedido;
  - a página oficial de Enterprise confirma que o pagamento por uso inclui a busca no arquivo completo (desde 2006), o que corrige a dúvida da N8e;
  - o custo é proporcional ao volume: 100 mil posts saem por US$ 500, e 1 milhão por US$ 5.000. O volume de posts sobre FIIs é desconhecido, e o endpoint de contagem permite medi-lo antes de comprar posts.
- **NewsAPI.ai / Event Registry** [newsapiai_planos2026; leban2014eventregistry]:
  - de US$ 90 a US$ 3.000 por mês;
  - arquivo desde 2014 nos planos pagos, a 5 tokens por ano pesquisado;
  - texto completo incluído;
  - desconto para uso acadêmico, mediante pedido;
  - a página não confirma a cobertura em português, e isso precisa ser testado.
- **NewsAPI.org** [newsapiorg_precos2026]: US$ 449/mês, com artigos de até 5 anos. Não entrega o texto completo; seria preciso raspar as páginas, o que volta ao problema dos termos de uso.
- **Serviços terceirizados de coleta do X:** não avaliados. Em geral não usam a API oficial, o que traz risco de termos de uso e de reprodutibilidade.
- **Em reais, para a reunião** (19/11):
  - câmbio: dólar comercial a R$ 5,77 (fechamento de 17/11), mais 3,5% de IOF no cartão internacional, dá cerca de R$ 5,97 por dólar, ainda sem o spread do banco;
  - X: 100 mil posts saem por cerca de R$ 3,0 mil; 1 milhão por cerca de R$ 29,9 mil; o teto mensal (3 milhões) por cerca de R$ 89,6 mil;
  - NewsAPI.ai: de cerca de R$ 537 a R$ 17,9 mil por mês;
  - NewsAPI.org: cerca de R$ 2,7 mil por mês.
- **Regras de cobrança do X** (página de preços, texto trazido pelo usuário em 19/11):
  - créditos pré-pagos, cobrados por item devolvido;
  - o mesmo post pedido de novo no mesmo dia (UTC) não é cobrado outra vez;
  - é possível fixar um limite de gasto por ciclo de cobrança.

**Cuidados com as bases do orientador** (a conferir quando chegarem):
- origem (quais sites) e forma de coleta;
- data do download, que é a prova de `available_at`;
- termos de uso dos sites;
- se há os arquivos originais ou só tabelas extraídas;
- período e fundos cobertos.

Valem as mesmas regras da CD07 (V-N1 a V-N5).

**Cuidado de desenho:** a subamostra de fundos com notícia não é aleatória. A cobertura de mídia se relaciona com as características e os retornos dos ativos [fang2009media]. A subamostra precisa ser descrita (comparação com os fundos sem cobertura) e tratada nas análises de robustez.


## N8h a N8j. Coleta nos portais (CD07b)

As seções N8h (20/11, orientação do orientador, proposta CD07b v1 e v2), N8i (20/11, aprovação da v2 e revisão 1.0.0) e N8j (26/11, instalação, prévia, diagnósticos e proposta da revisão 1.0.1) estão na Parte 3, `REGISTRO_METODOLOGICO_ARTIGO_P3_CD07b_PORTAIS.md`.

## N9. Pendências desta frente

- [x] D1, D2 e D5 da proposta CD07 (15/11). D3 entrou na proposta CD07a como E3.
- [x] Proposta `CD07a_sondagem_noticias_v1` aprovada em 15/11 (E1–E5 como recomendado). Revisão 1.0.0 implementada e testada.
- [x] Instalação no WSL (self-test com o CD01 real: 79 verificações) e prévia conferida (15/11).
- [x] Execução com `--write` (15/11) e leitura do resumo (seção N8c).
- [x] Conferência dos arquivos de saída (seção N8d, 15/11).
- [x] Mensagem ao orientador com a proposta FNET + índice de mercado (seção N8f, 15/11).
- [x] Resposta do orientador recebida (seção N8g): quer um trabalho mais robusto, com as bases dele e, se viável, APIs pagas (X e notícias).
- [ ] **Reunião com o orientador (19/11):** registrar as decisões. Depois dela, o usuário diz como seguir.
- [x] Orientação do orientador sobre raspagem e datasets prontos (seção N8h, 20/11).
- [x] Proposta CD07b escrita (20/11): v1 e, depois das correções do usuário, v2 (meta de 200 de 08/11, janela de 2010–2026, Zenodo só com autorização).
- [x] Aprovação da CD07b v2 ("aprovado", 20/11, 16h45).
- [x] Revisão 1.0.0 (fase 1) implementada e testada: 72 verificações no container e na VM (seção N8i).
- [x] E-mail de contato escolhido (institucional da UFG) e preenchido na configuração (26/11).
- [x] Instalação da 1.0.0 no WSL (self-test com 74 verificações) e prévia da fase 1 (26/11, seção N8j).
- [x] Diagnósticos da prévia (26/11): barra lateral e menu entrando nas listagens, InfoMoney sem histórico em HTML, Money Times sem sitemap, API do WordPress disponível nos três portais.
- [x] Proposta da revisão 1.0.1 aprovada ("ok", 26/11, F1a e F2a) e revisão implementada e testada: 107 verificações no container e na VM (Parte 3, seção N8k).
- [x] Instalação da 1.0.1 no WSL (109 verificações), prévia e `--write` da fase 1 (26/11): 14.198 manchetes, V-N9 aprovadas (Parte 3, seção N8l).
- [ ] Portão G1: ampliar a lista de portais candidatos por procedimento documentado (decisão de 26/11, Parte 3, seção N8m; proposta CD07b-A v1.1 aprovada em 27/11, seções N8n a N8q; molduras M2 a M4 prontas, M1 aguardando prévia no WSL), diagnóstico de todos os candidatos e congelamento da lista de fontes. Depois: revisão 1.1.0 (fases 2 e 3, com trafilatura e htmldate).
- [ ] Levar o FNET (CD03 a CD05) aos 346 fundos: é a maior parte da meta de 200.
- [ ] Depósito no Zenodo: só depois da autorização do orientador e do uso do dataset no artigo.
- [ ] Pedir acesso ao corpus do FinBERTimbau (Zenodo, uso acadêmico).
- [x] ~~Pedidos de autorização aos portais~~: o usuário decidiu não pedir (20/11).
- [x] ~~Receber e auditar as bases do orientador~~: eram os links de 20/11 (esclarecimento do usuário, 16h42). Não há outra base.
- **Fontes do dataset (20/11, 16h42):** FNET, portais e datasets prontos.
  - Entram no corpus como documentos: o dataset de manchetes (`lucasalmda`) e o corpus do FinBERTimbau, se o acesso for concedido.
  - Entram só na etapa de PLN, como dados rotulados e não como documentos: o FinBERT-PT-BR (teste externo). O dataset traduzido fica fora.
- [ ] Se houver verba: medir o volume no X com o endpoint de contagem antes de comprar posts; testar a cobertura em português da NewsAPI.ai, pedindo o desconto acadêmico.
- Opções ainda em aberto:
  - proposta CD08 (índice de sentimento de mercado), como controle;
  - pedido ao Infini-News (D4);
  - base licenciada da universidade.
  - (A "sondagem setorial" que antes levava o nome CD07b deixou de existir: desde 20/11 esse código é a coleta nos portais.)
- Módulos executados na CD07a:
  - **M1:** GDELT traduzido, 1 arquivo por semana, 6,18 GB;
  - **M2:** CC-NEWS em fluxo, orçamento de 24 GB (revisto em 15/11), guarda ponteiros e não texto;
  - **M3:** Wayback, datas de captura;
  - **M4:** notícias da CVM;
  - **M5:** inventário e contagem em datasets.
- [ ] Opcional (D4): pedido de acesso acadêmico ao Infini-News, feito pelo usuário.
- [ ] Confirmar com a EBC o uso de textos da Agência Brasil em pesquisa.
