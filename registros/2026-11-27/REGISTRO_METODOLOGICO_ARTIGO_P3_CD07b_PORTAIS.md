# Registro metodológico para o artigo — Parte 3: coleta nos portais de notícias (CD07b, desde 20/11/2026)

- **Atualizado em:** 27/11/2026, 17h20 (N8h: orientação do orientador sobre raspagem, decisão de não pedir autorização e proposta CD07b v1 e v2; N8i: aprovação da v2 e revisão 1.0.0 do script; N8j: instalação no WSL, prévia, diagnósticos e proposta da revisão 1.0.1; N8k: aprovação e implementação da revisão 1.0.1; N8l: instalação, prévia e `--write` da fase 1 e números do portão G1; N8m: decisão de ampliar a lista de portais candidatos).
- **Divisão de 27/11:** as seções N8n em diante (CD07b-A, ampliação da lista de portais candidatos) passaram para a **Parte 4**, `REGISTRO_METODOLOGICO_ARTIGO_P4_CD07b_A_DESCOBERTA.md` (no Projeto, `claude/registro_metodologico_artigo_p4_cd07b_a.md`), com a numeração mantida. Esta Parte 3 ficou grande demais para ser lida inteira de uma vez, como já tinha acontecido com as Partes 1 e 2. A coleta nos portais (fases 2 e 3) volta a ser registrada aqui.
- **Relação com as outras partes:** a Parte 1 (`REGISTRO_METODOLOGICO_ARTIGO.md`) cobre o FNET (CD01–CD06). A Parte 2 (`REGISTRO_METODOLOGICO_ARTIGO_P2_NOTICIAS.md`) cobre a frente de notícias até 19/11 (CD07, sondagem CD07a, índice de mercado, APIs pagas) e as pendências da frente (N9). Esta Parte 3 cobre a coleta nos portais (CD07b). Ela foi separada da Parte 2 em 26/11, com a numeração das seções mantida, porque a Parte 2 ficou grande demais para ser lida inteira de uma vez. As três partes seguem as mesmas regras de governança (seção 1 da Parte 1).
- **Bibliografia:** a mesma da Parte 2, `referencias_corpus_textual_p2.bib`. Em LaTeX: `\bibliography{referencias_corpus_textual,referencias_corpus_textual_p2}`.
- **Citações:** no formato `[chave]`.

---

## N8h. Orientação do orientador sobre raspagem e datasets prontos (20/11/2026)

**Orientação**, relatada pelo usuário em 20/11:
- coletar tudo o que for possível raspar na internet sobre FIIs;
- sobre licenças: se houver acesso às notícias e a raspagem for possível, usar;
- datasets prontos que possam ser incorporados também entram;
- o orientador enviou 15 links (14 distintos).

**Situação:** isso é orientação do orientador, não aprovação de proposta. Nada foi coletado. Pela regra do projeto, a coleta depende de proposta própria (CD07b) aprovada pelo usuário com "aprovado" ou "ok".

**O que os links contêm** (conferido em 20/11):
- **Datasets:**
  - **Corpus do FinBERTimbau** [meier2026finbertimbau] (Zenodo 18463339; UFPR, 2026):
    - CC BY 4.0 nos metadados, mas os arquivos são restritos por causa dos direitos das notícias, com acesso a pedido para pesquisa acadêmica;
    - documentos da CVM e do BCB e notícias, de 2000 a jun/2025;
    - rótulos de sentimento por LLM com validação humana;
    - cobertura de FIIs não informada.
  - **`lucasalmda/pt-br-financial-news-dataset`** [lucasalmda2025ptnewsds]: os mesmos 56.498 títulos e descrições já sondados na CD07a (Valor, InfoMoney e Exame, 2016–2025), sem texto completo; licença MIT declarada; FIIs raros (85 registros com termo de FII, 8 com ticker).
  - **`heitorrosa/financial-sentiment-pt`** [rosa2026finsentpt]: cerca de 63 mil manchetes em inglês traduzidas por máquina, GPL-3.0; a página não diz como os rótulos foram produzidos.
  - **`lucas-leme/Sentiments-FinBERT-PT-BR`** [leme2023finbertdataset; santos2023finbertptbr]: 661 linhas (503 usadas no treino) anotadas por humanos, com alfa de Krippendorff de 0,88, Apache-2.0; é a base do FinBERT-PT-BR.
- **Ferramentas de notícias:**
  - **Media Cloud Search** [mediacloud_search]: coleções de mais de 100 países; devolve URLs, volume ao longo do tempo e palavras-chave. A cobertura do Brasil ainda precisa ser conferida.
  - **GDELT DOC 2.0** [gdelt_doc2]: busca com palavras em inglês sobre textos traduzidos automaticamente, numa janela recente; devolve títulos e URLs, além de séries de volume e tom.
- **Dados de mercado:** cotações históricas da B3 (fonte oficial) [b3_cotahist] e série SGS 432 do BCB (Meta Selic, já no bloco macro) [bcb_sgs432].
- **Portais:**
  - **Suno** [suno_tag_fii2026]: a tag de FIIs tem 451 páginas de 10 notícias, com tickers nos títulos. O rodapé proíbe reproduzir ou distribuir o conteúdo sem autorização expressa.
  - **Money Times** [moneytimes_termos2023]: os termos proíbem reproduzir sem autorização escrita, compilar bancos de dados e usar programas de coleta não autorizada.
  - **InfoMoney:** o rodapé diz "Todos os direitos reservados".
  - **Clube FII:** a página não pôde ser lida. A área de comunicados provavelmente republica documentos do FNET, que já temos da fonte oficial; o fórum tem dados pessoais.
- **SIGAA da UFPB:** a página não pôde ser lida (erro do servidor).

**Lei:** o texto do PL 2338/2023 aprovado no Senado (art. 63) prevê exceção para mineração de textos e dados por instituições de pesquisa, com acesso lícito e sem fins comerciais [senado2024pl2338]. Ainda não está em vigor; o projeto está na Câmara.

**Recomendação do Claude (20/11), a decidir pelo usuário:**
1. **Manchetes primeiro:** montar um índice de metadados (título, data, URL e ticker) a partir das páginas de tag, para medir a cobertura por fundo-semana (V-N1) antes de baixar textos. Os estudos de REITs usaram manchetes [ruscheinsky2018media; hausler2018news].
2. **Texto completo só para processamento interno.** O pacote público leva URLs, hashes, datas e escores (regra D2).
3. **Autorização dos portais:** pedi-la por escrito em paralelo, registrar as respostas e parar a coleta num portal se ele recusar expressamente.
4. **Boas práticas de coleta:**
   - respeitar o robots.txt;
   - manter intervalo entre os pedidos;
   - usar user-agent identificado, com contato;
   - não usar login nem área de assinante;
   - não coletar fórum nem comentários.
5. **`available_at`:** vale a data de captura. A data declarada é conferida com uma amostra no Wayback (V-N3), e as matérias com marca de "atualizado em" ficam sinalizadas.
6. **Datasets:**
   - FinBERTimbau (pedir acesso) e FinBERT-PT-BR como referência externa e candidatos de pré-treino para o 26;
   - o dataset de manchetes como série de sentimento do mercado;
   - o dataset traduzido fica fora da avaliação.
7. **Artigo:** registrar a decisão do orientador e os riscos na seção de dados e ética.

**Decisão do usuário (20/11, 15h59):**
- **Não serão pedidas autorizações aos portais.** Segue a orientação do orientador: coletar o que for possível.
- **Exigência do orientador:** sha256 de todos os documentos coletados, para a rastreabilidade no artigo e no registro do dataset no Zenodo.
- Ainda não há aprovação de proposta: a coleta depende da CD07b, aprovada com "aprovado" ou "ok".

**Desenho de rastreabilidade a levar para a CD07b** (resposta do Claude, 20/11):
1. Cada página é guardada como capturada, em WARC [warc_iso28500], com o horário da captura e o sha256 do conteúdo bruto.
2. Também se calcula o sha256 do texto extraído e normalizado (título e corpo). Como o HTML de uma página muda a cada visita (anúncios, scripts), é esse hash que um revisor consegue reproduzir com o código publicado.
3. Um manifesto lista URL, data declarada, horário de captura, ticker e os dois hashes. O manifesto tem seu próprio sha256.
4. O pacote do Zenodo leva o manifesto, os escores e o código, sem os textos (regra D2). O hash não permite reconstruir o texto.
5. **Prova de data independente:** depositar o manifesto no Zenodo ao fim da coleta, o que dá data e DOI públicos, e enviar uma amostra de URLs ao Wayback no momento da captura. O sha256 prova o conteúdo, não a data.

**Pedido do usuário (20/11, 16h05):**
- o pacote precisa trazer tudo o que o depósito no Zenodo exige: manifestos, sha256 e metadados (será o primeiro depósito dele);
- o dataset segue as regras já decididas;
- **meta: pelo menos 200 notícias ou páginas por FII.** (Na v1 da proposta, essa meta foi tratada por engano como requisito novo; ver a correção abaixo.)

**Proposta escrita:** `PROPOSTA_CD07b_coleta_portais_zenodo_v1.md` (no Projeto, `claude/proposta_cd07b_coleta_portais_v1.md`). Pontos principais:
- coleta em três fases com portões: índice de manchetes, texto em WARC com sha256, consolidação e pacote;
- **E4 altera a regra N5.1** para as notícias raspadas: data declarada validada por evidência independente (V-N3' pré-registrada: proporção ≥ 0,90 com Wilson ≥ 0,85);
- **E5:** meta de 200 como meta de cobertura, não como critério de inclusão. 200 notícias em cerca de 537 semanas dão cerca de 31% das semanas com notícia (Poisson), em linha com o limiar de 25% da V-N1. Estimativa grosseira: a Suno dá cerca de 13 notícias por fundo;
- **E6:** pacote do Zenodo sem textos, com 11 arquivos (README em formato de datasheet [gebru2021datasheets], manifesto, cobertura, fontes, dicionário, escores, código, SHA256SUMS, CITATION.cff, LICENSE e metadados), e embargo até o artigo;
- **novas validações:** V-N6 (extração), V-N7 (integridade) e V-N8 (cobertura);
- **literatura nova:**
  - [bevendorff2023extraction]: Readability, Trafilatura e DOM Distiller são os extratores mais robustos;
  - [barbaresi2021trafilatura; barbaresi2020htmldate];
  - [krotov2020scraping; krotov2023bigwebdata, Elsevier; brown2024scraping, preprint];
  - [wilkinson2016fair];
  - [zenodo_help_upload; zenodo_help_records].
- Nada na Information Sciences sobre extração, documentação de datasets ou coleta na web.

**Correções do usuário (20/11, 16h22) e proposta v2:**
- **A meta de 200 já existia.** É a diretriz 2 de 08/11 (`documentacao/DIARIO_TECNICO_DOUTORADO_GILBERTO_2026-11-08.md`, seção 1): "pelo menos 200 documentos associados por FII (meta agregada de 69.200 associações documento–FII)". É meta de cobertura, não resultado atingido, e não pode ser inflada com o mesmo conteúdo repetido. As fontes da diretriz 3 são documentos CVM/FNET, relatórios gerenciais, notícias especializadas e datasets públicos. A meta vale, portanto, para **todas as fontes juntas**, e não só para as notícias, como dizia a v1.
- **Período:** é a janela do painel: 04/01/2010 a 10/08/2026 no `config`, com 866 sextas-feiras (W-FRI) de 08/01/2010 a 07/08/2026. A v1 usava ago/2016 a nov/2026.
- **Zenodo:** o depósito só acontece com a autorização do orientador. Antes, o dataset fica pronto, organizado e é usado nas implementações do artigo. Depois vêm o depósito e a citação do DOI no artigo.
- **Qualificação:** o usuário precisa do dataset pronto para qualificar.
- **Proposta reescrita:** `PROPOSTA_CD07b_coleta_portais_v2.md` (no Projeto, `claude/proposta_cd07b_coleta_portais_v2.md`). A v1 fica guardada. Mudanças:
  - **contagem conjunta da meta:** FNET (G1, G2, G3 e G5, por família), notícias e datasets, sem duplicação;
  - **medida de sentimento separada por tipo** (diretriz 7);
  - **E5a revista:** análise principal nos fundos que atingem a meta, como o orientador sugeriu em 19/11, com comparação pareada com e sem sentimento no mesmo suporte; amostra completa como robustez;
  - **V-N1** calculada nas semanas elegíveis da janela do painel, com o recorte de 2017–2026 como comparação;
  - **três hashes** (original, extraído e normalizado, como pede a P2);
  - **saída** como nova fonte do CD02 (`portais_cd07b_v1`) para os scripts 25–27;
  - **E4:** a opção de data declarada sem validação foi retirada, porque contraria a diretriz 5;
  - **E6:** o pacote do Zenodo fica pronto, mas sem depósito. Como prova de data, o sha256 do manifesto é enviado ao orientador ao fim de cada fase.
- **Números para a meta:**
  - no piloto do FNET (20 FIIs estratificados), os grupos G1, G2, G3 e G5 somam 3.875 documentos, cerca de 190 por fundo antes de juntar versões;
  - cada um dos 346 fundos é elegível, em média, em 254 semanas (87.851 ÷ 346), e 308 deles só a partir de jun/2016;
  - 200 documentos espalhados ao acaso dariam documento em cerca de 55% das semanas elegíveis (Poisson).
  - Conclusão: a meta depende sobretudo de levar o FNET aos 346 fundos. Fundos listados há pouco não chegam a 200 com nenhuma fonte.

**Situação:** a v2 foi aprovada em 20/11 (seção N8i).

## N8i. CD07b v2 aprovada e revisão 1.0.0 implementada (20/11/2026)

**Aprovação:** "aprovado" (20/11, 16h45), dado depois de o usuário definir as fontes (FNET, portais e datasets prontos) e de esclarecer que as "bases do orientador" eram os links dele.
- **Leitura registrada:** a aprovação vale para a v2 (E1b, E3b, E4a, E5a, E7a e E8) e para a ordem proposta na mensagem anterior: a revisão 1.0.0 faz só a fase 1 (índice de manchetes); as fases 2 e 3 vêm na 1.1.0, depois do portão G1.
- **E-mail de contato:** ainda não escolhido. Fica no campo `contato` da configuração, e o script não faz nenhum pedido enquanto esse campo estiver vazio.

**Estrutura dos portais, conferida em 20/11:**
- **robots.txt:**
  - Suno: libera o acesso geral (`*`), exceto `/wp-admin/` e `/pipefy/`, e bloqueia pelo nome robôs de treinamento e de raspagem para IA (GPTBot, ClaudeBot, anthropic-ai, CCBot, Bytespider, entre outros). O coletor do projeto se identifica com nome próprio (`doutorado-fii-corpus`) e cai na regra geral;
  - InfoMoney: sem restrição;
  - Money Times: bloqueia só `/wp-admin/`, a busca e dois endereços específicos.
  - Nenhum dos três tem Crawl-delay. Os três publicam sitemaps no formato do Yoast (WordPress).
- **Listagens:**
  - Suno: a tag de FIIs tem paginação em `/page/N/` (469 páginas em 20/11) e mostra data e hora em cada item (DD/MM/AAAA HH:MM);
  - InfoMoney: a página "tudo sobre" fundos imobiliários não mostra paginação e traz só datas relativas ("3 dias atrás");
  - Money Times: paginação em `/page/N/`, também com datas relativas.
  - **Consequência:** só a Suno traz data de publicação já na fase 1. Nos outros portais a data vem da fase 2, da própria página. O sitemap do Yoast traz a data de modificação (`lastmod`), que é registrada à parte e não conta como data de publicação.

**Script:** `cd07b_coletar_portais.py`, revisão 1.0.0 (sha256 170f3c28…), com a configuração `cd07b_fontes.yaml` (sha256 3de5a8e2…, com o contato ainda vazio). Entregues em `registros/2026-11-20/cd07b_v1/`. Nenhum pacote novo: usa pandas, BeautifulSoup e lxml, já travados na fase A, e o PyYAML do ambiente.

**Métodos registrados para o artigo (fase 1):**
- **Descoberta de URLs:**
  - páginas de tag ou seção de FIIs, percorridas até a última página detectada, até um 404 ou até 3 páginas seguidas sem itens novos;
  - sitemaps de posts declarados no robots.txt, filtrando os endereços com ticker do CD01 ou termo de FII.
- **Guarda das páginas:**
  - cada pedido e cada resposta vão para um WARC 1.1 (ISO 28500), num arquivo novo por domínio e execução, que nunca é sobrescrito;
  - os digests do WARC seguem o padrão (sha1 em base32), e o sha256 de cada resposta fica no registro de capturas e no índice.
- **Datas:**
  - origem de cada data registrada: listagem com `<time>`, listagem com data e hora, listagem só com o dia, sitemap de notícias, data na URL, `lastmod` (modificação) ou relativa;
  - só as quatro primeiras e a data na URL contam como data de publicação.
- **Vínculo:**
  - ticker exato do CD01 no título ou no endereço;
  - nome do fundo só com contexto de FII no título ("fundo", "FII", "fundos imobiliários" ou ticker), regra da N8d;
  - tickers no formato de FII fora do U0 ficam anotados à parte.
- **Contagem para a meta de 200:**
  - notícia com data de publicação conhecida fora da janela do painel não conta;
  - notícia sem data de publicação conta e fica marcada até a fase 2;
  - o FNET entra por família, nos grupos G1, G2, G3 e G5, na janela.
- **Cobertura semanal (V-N1 preliminar):** semanas W-FRI elegíveis do painel (`week`, `elegivel__U0_26_13`) com ao menos uma notícia com data de publicação.

**Refinamentos de implementação (a comunicar ao usuário):**
- **robots.txt:**
  - 401, 403, erro 5xx ou falha de rede são tratados como proibição total, e o domínio para (escolha conservadora);
  - 404 é tratado como "sem restrição", como prevê o RFC 9309 [rfc9309_robots];
  - um Crawl-delay maior que 5 s, se houver, passa a valer.
- **Redirecionamentos:** seguidos só no mesmo host, até 5. Redirecionamento para outro domínio é registrado e não é seguido.
- **Identificação:** o manifesto guarda só o sha256 do e-mail de contato. O e-mail aparece apenas nos pedidos gravados no WARC, que ficam na camada bruta privada.
- **Prévia:** em vez da contagem completa, faz poucos pedidos por portal (robots.txt, página 1 de cada listagem, índice de sitemaps e dois sitemaps de amostra) e estima o resto.

**Testes:** self-test offline com 72 verificações, aprovado no container (Python 3.13) e na VM (Python 3.10, pandas 2.3). Como os dois ambientes não têm pyarrow, a leitura e a escrita de parquet foram testadas com CSV no lugar; o parquet real é testado no self-test do WSL. Cobre:
- os exemplos reais de endereço da configuração (aceitos e recusados);
- robots.txt com Disallow, Crawl-delay e bloqueio por nome de robô;
- 429 com Retry-After, redirecionamento, parada após 5 respostas 403 e após 10 timeouts;
- releitura do WARC por posição, com o sha256 conferido;
- datas brasileiras, `<time>`, datas relativas e sitemap de notícias;
- nome com e sem contexto;
- contagem da meta com o FNET por família;
- cobertura semanal;
- prévia que não grava nada;
- recusa de sobrescrita antes de qualquer pedido;
- falta do contato sem nenhum pedido.

**Situação:** instalada e com prévia feita em 26/11 (seção N8j).

## N8j. Instalação, prévia e diagnósticos da revisão 1.0.0; proposta da 1.0.1 (26/11/2026)

**Instalação no WSL (26/11, 18h15–18h20):**
- **Caminho do espelho no WSL:** `/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/`. A pasta de usuário do Windows tem espaço no nome, então os caminhos vão sempre entre aspas. O primeiro bloco, que usava `/mnt/c/Users/Gilberto/`, falhou na conferência do sha256 por arquivo não encontrado, sem efeito nenhum.
- **sha256** do script e da configuração conferidos.
- **Self-test no projeto:** 74 verificações (CD01 real com 346 tickers e 549 nomes; parquet disponível). Log em `registros/2026-11-20/cd07b_selftest_20261126.log` (sha256 915d0944…).
- **Contato do coletor:** o usuário escolheu o e-mail institucional de discente da UFG. O user-agent fica `doutorado-fii-corpus/1.0 (+pesquisa academica de doutorado; CD07b; contato: <e-mail institucional>)`. O manifesto guarda só o hash do e-mail.

**Prévia (26/11, 18h20; nada gravado):** log em `registros/2026-11-20/cd07b_previa_20261126.log` (sha256 bfdf6d84…).
- **Suno:** 16 itens na página 1, última página 473, datas com hora; sitemap com 76 arquivos, 65 de posts.
- **InfoMoney:** 7 itens, sem paginação detectada, datas relativas; sitemap com 410 arquivos, só 1 escolhido pelo filtro.
- **Money Times:** 13 itens, última página detectada 5, datas relativas; sitemap ilegível (`XMLSyntaxError`).
- Robots.txt com status 200 nos três, sem Crawl-delay.

**Diagnósticos (26/11, 18h25 e 18h33):** pedidos avulsos com `curl`, com a mesma identificação do coletor e 6 s entre eles. As respostas ficaram guardadas em `registros/2026-11-26/diag_cd07b/` (6 pedidos; SHA256SUMS com sha256 e90e3e0f…) e `.../diag_cd07b_r2/` (10 pedidos; 0102d803…). Os diagnósticos não fazem parte do dataset.
- **Suno:** a lista da tag tem 10 notícias por página (`div.cardsPage__listCard`). Os outros 6 links vinham da barra lateral (`aside.sidebarNoticias`: "mais lidas" e "últimas notícias"). Pela API do WordPress, a tag `fundos-imobiliarios-fiis` (id 315) tem 4.780 posts.
- **InfoMoney:**
  - a página "tudo sobre" é um guia com 7 cartões; o resto carrega por JavaScript, e a página 2 repete os mesmos 7. A listagem HTML não dá acesso ao histórico;
  - o índice de sitemaps tem 316 arquivos mensais `msm-post-sitemap-AAAA-MM.xml`, de 1999-09 a 2026-11. O de 2019-05 tem 839 URLs, todas com `lastmod` a partir de 01/05/2019, e só 3 com termo de FII ou forma de ticker no endereço;
  - API: tag 615 com contagem de 3.666; o endpoint de posts devolve 3.194 (`X-WP-Total`), em 32 páginas de 100, desde 22/02/2006. A diferença são outros tipos de conteúdo com a mesma tag.
- **Money Times:**
  - a lista da tag fica em `main .news-list` (10 por página). Os links a mais vinham do menu do topo, da barra "Tempo real" e do rodapé;
  - a paginação mostra 5 links por vez, mas continua (a página 6 aponta para a 7 e a 8);
  - o sitemap foi desligado pelo site: o endereço do robots.txt redireciona (301, Yoast) para a página inicial, e o sitemap de notícias declarado dá 404;
  - API: tag 129168 com contagem de 4.469; 4.065 posts em 41 páginas de 100.
- **Conferência por outra via:** o resumo do índice de sitemaps do InfoMoney feito pela ferramenta de leitura de páginas do Claude (WebFetch) listava nomes de arquivo que não existem no arquivo real baixado no WSL. Vale o arquivo baixado, que tem sha256.

**Consequência:** o `--write` da 1.0.0 não foi rodado. A Suno e o Money Times gravariam itens da barra lateral e do menu como notícias da tag, e o InfoMoney ficaria sem histórico.

**Proposta da revisão 1.0.1:** `PROPOSTA_CD07b_rev101_ajustes_fase1.md` (no Projeto, `claude/proposta_cd07b_rev101_v1.md`). Pontos principais:
- **F1:** a API do WordPress como lista principal da tag nos três portais [wp_rest_paginacao; wp_rest_posts], com a listagem HTML mantida na Suno e no Money Times como conferência (recomendado). Há precedente acadêmico de uso dessa API para montar corpora [ford_corpress, software];
- **F2:** sitemaps mensais do InfoMoney só na janela do painel (2010-01 a 2026-08); Money Times sem sitemap;
- **correções:** escopo da lista principal nas listagens HTML, com parada se o seletor não achar nada; motivo `nao_xml` para sitemap que devolve HTML; estimativas da prévia pela API;
- **datas:** nova origem `api_wp` (data de publicação do sistema do site), no topo da prioridade, ainda sujeita à V-N3' na fase 2;
- **novas validações:** V-N9a (completude da API contra `X-WP-Total`), V-N9b (HTML × API, pelo menos 99% dos itens e das datas) e V-N9c (mês do sitemap × data da API no InfoMoney);
- **volume:** cerca de 12 mil posts com tag de FII nos três portais, antes de cortar a janela e as duplicatas; cerca de 0,8 h de coleta em paralelo.
- Nada encontrado na Information Sciences nem em outras revistas Elsevier sobre o uso da API de sistemas de publicação para montar corpora.

**Situação:** a proposta da 1.0.1 foi aprovada em 26/11 (seção N8k).

## N8k. Revisão 1.0.1 aprovada e implementada (26/11/2026)

**Aprovação:** o usuário escreveu "Concordo com a F1a e F2" (18h41). Pela regra do projeto, isso não aprova. O Claude pediu a confirmação de que era a F2a e o "aprovado" ou "ok", e o usuário respondeu "ok" (18h41). Valem **F1a** (API do WordPress como lista principal da tag, com a listagem HTML mantida como conferência) e **F2a** (sitemaps mensais do InfoMoney só na janela do painel; Money Times sem sitemap), mais as correções e as validações V-N9a, V-N9b e V-N9c da proposta.

**Script:** `cd07b_coletar_portais.py`, revisão 1.0.1 (sha256 ac9d05b6…), com a configuração `cd07b_fontes.yaml` versão 2 (sha256 fd4e4c97…, com o contato vazio; o bloco de instalação o preenche no WSL). Entregues em `registros/2026-11-26/cd07b_v101/`. Nenhum pacote novo.

**Métodos registrados para o artigo (o que mudou na fase 1):**
- **Lista da tag pela API do WordPress** [wp_rest_paginacao; wp_rest_posts]:
  - antes dos posts, o script confere que o id e o slug da tag (`/wp/v2/tags/<id>`) são os da configuração (Suno 315 `fundos-imobiliarios-fiis`; InfoMoney 615 `fundos-imobiliarios`; Money Times 129168 `fundos-imobiliarios`). Se não forem, a API daquele portal não é lida;
  - os posts vêm de `/wp/v2/posts?tags=<id>`, 100 por pedido, em ordem crescente de id, só com os campos id, data de publicação (no fuso do site e em GMT), data de modificação, link e título;
  - a coleta para quando passa do número de páginas informado (`X-WP-TotalPages`), com erro 400 de página inexistente, com página vazia ou com resposta que não é JSON;
  - cada resposta JSON vai para o WARC com sha256, como as páginas;
  - links fora do domínio do portal ficam fora do índice e são contados; links fora do padrão de artigo entram, marcados;
  - o título da API tem preferência sobre o da listagem, com as entidades HTML decodificadas e sem marcação.
- **Datas:** nova origem `api_wp`, no topo da prioridade, contada como data de publicação. A semana W-FRI usa a data de publicação em GMT convertida para America/Sao_Paulo. O índice guarda também a data no fuso do site (`date`), a de modificação, a data da listagem com hora e minuto e o mês do sitemap mensal.
- **Listagem HTML como conferência:**
  - só contam os links dentro do seletor da lista principal (Suno `div.cardsPage__listCard`; Money Times `main .news-list`). Se o seletor não achar nada, a coleta do portal para (`escopo_nao_encontrado`);
  - os links de paginação continuam sendo procurados na página inteira;
  - a regra de parada "3 páginas seguidas sem itens novos" passou a contar a novidade dentro da própria listagem. Como a API registra os itens antes, a novidade medida no índice inteiro faria a listagem parar logo no começo;
  - o InfoMoney ficou sem listagem HTML (a página "tudo sobre" não dá acesso ao histórico).
- **Sitemaps:**
  - InfoMoney: só os arquivos mensais `msm-post-sitemap-AAAA-MM.xml` de 2010-01 a 2026-08; o mês do arquivo fica registrado (`sitemap_mes`) e não conta como data de publicação;
  - Money Times: sem sitemap (desligado pelo site);
  - um sitemap que devolve HTML é registrado como `nao_xml:<tipo>`.
- **Validações V-N9** (limiares de 0,99 fixados antes do `--write`; escolha de projeto): V-N9a (ids distintos da API ≥ `X-WP-Total` do início), V-N9b (itens da listagem HTML presentes na API; datas da listagem e da API iguais no minuto) e V-N9c (mês da data da API no fuso do site igual ao mês do sitemap). Saem em `cd07b_validacoes.csv` e no manifesto. Os itens que só aparecem numa das fontes, ou com data diferente, saem em `cd07b_conferencia_html_api.csv`.

**Refinamentos de implementação (a comunicar ao usuário):**
- a semana usa a data em GMT convertida para São Paulo, e não o campo `date` do site. Nos 210 posts reais conferidos (InfoMoney e Money Times), as duas dão o mesmo dia;
- a novidade da listagem passou a ser medida dentro dela (ver acima);
- o padrão de artigo do Money Times também exclui `tempo-real-`, `central-de-` e `plantao-de-noticias`, e esses três endereços entraram como exemplos recusados;
- o "emmedia" da prévia não era erro do script: o texto do script tem "em media" e o log salvo também. A junção aconteceu ao colar o log. Nada foi mudado.

**Testes:**
- **Self-test:** 107 verificações, aprovado no container (Python 3.13) e na VM (Python 3.10, pandas 2.3). Além das da 1.0.0, cobre:
  - a API simulada: conferência da tag, paginação, total, erro 400, link fora do domínio, título com entidades, datas em GMT e pedido com `Accept: application/json`;
  - o escopo: barra lateral fora e parada quando o seletor não acha nada;
  - os sitemaps mensais só na janela;
  - o sitemap que redireciona para HTML;
  - as validações V-N9a, V-N9b e V-N9c, com uma reprovação proposital (V-N9b de itens, 2 de 5) para conferir o cálculo.
- **Conferência com as páginas reais dos diagnósticos** (VM, 26/11):
  - Suno, páginas 1 e 2: 10 itens cada, todos com data e hora;
  - Money Times, páginas 1 e 6: 10 itens cada;
  - API: 210 posts (InfoMoney e Money Times), nenhum fora do domínio, fora do padrão ou sem data;
  - as três tags conferem;
  - InfoMoney: 200 sitemaps mensais escolhidos e 116 fora da janela.

**Situação:** instalada, com prévia e `--write` feitos em 26/11 (seção N8l).

## N8l. Fase 1 executada: índice de manchetes e números do portão G1 (26/11/2026)

**Instalação e prévia da 1.0.1:**
- 1.0.0 arquivada em `archive/CD07B_R01_20261126/`;
- self-test no projeto: 109 verificações (log `registros/2026-11-26/cd07b_v101_selftest_20261126.log`, sha256 a5823beb…);
- prévia sem nenhuma parada (log `cd07b_v101_previa_20261126.log`, sha256 525018a2…).

**Execução (`indexar --write`, 26/11, cerca de 19h–19h50):**
- duração de 0,87 h (3.145 s); log `registros/2026-11-26/cd07b_v101_write_20261126.log` (sha256 d5a88089…);
- publicado em `data/text_corpus/registry/cd07b_indice_v1/`, com manifesto (sha256 59b8e0da…). Cópia no espelho, em `registros/2026-11-26/cd07b_indice_v1/`: os sha256 dos 8 arquivos conferem com o manifesto;
- WARC no WSL, um por portal: `data/text_corpus/raw/portais/<domínio>/20261126/cd07b_fase1_20261126T215958Z.warc.gz`, com sha256 no manifesto (InfoMoney f2323beb…, Money Times fd9bafae…, Suno c71d7eba…);
- **pedidos:** Suno 591 (590 com 200 e 1 com 404, a página 475 da tag); InfoMoney 235 (todos 200); Money Times 476 (475 com 200 e 1 com 404, a página 433). Nenhuma parada, nenhum 429 nem 403. Ao todo, 1.302 capturas, 183 MB baixados.

**Índice:**
- 14.198 URLs: Suno 6.673, InfoMoney 3.460, Money Times 4.065;
- 6.295 ligadas a pelo menos um FII do U0 e 7.903 só setoriais;
- **origem da data:** API do WordPress em 11.990; só `lastmod` de sitemap em 2.206 (Suno 1.940, InfoMoney 266), que ficam sem data de publicação até a fase 2; sitemap de notícias em 2;
- **janela do painel:** 13.339 dentro (11.349 com data de publicação e 1.990 sem), 839 depois e 20 antes;
- **início de cada fonte** (data de publicação): InfoMoney 22/02/2006 (na janela, desde 05/03/2010), Money Times 03/02/2017, Suno 26/09/2018;
- tickers no formato de FII fora do U0: 912 linhas; vínculo só por nome com contexto: 93.

**Validações V-N9 (limiares fixados antes do `--write`):**
- V-N9a: 4.731 de 4.731 (Suno), 3.194 de 3.194 (InfoMoney) e 4.065 de 4.065 (Money Times). As três aprovadas, com `X-WP-Total` igual no início e no fim;
- V-N9b, itens do HTML na API: 4.543 de 4.543 (Suno) e 4.062 de 4.062 (Money Times). Aprovadas;
- V-N9b, datas no minuto: 4.516 de 4.543 na Suno (0,9941), aprovada. No Money Times, sem dados (a listagem só tem datas relativas);
- V-N9c (InfoMoney): 2.220 de 2.220, aprovada.

**Achados (não previstos, registrados para o artigo):**
- **A listagem HTML é menos completa que a API.** Na Suno, 188 posts da API (4,0%) não apareceram na listagem, 97 deles de 2025. As 474 páginas lidas tinham 4.740 posições para só 4.543 URLs distintas, ou seja, a ordem da listagem mudou durante a coleta. No sentido contrário, todo item do HTML está na API. Isso confirma a API como lista principal (F1a). No Money Times, os 3 posts só da API são casos isolados (um post na lixeira e dois fora do tema), a conferir na fase 2.
- **Horário de verão nas datas em GMT:** em 291 dos 11.990 posts da API, a data em GMT difere em 1 h da conversão da data do site com as regras atuais de fuso:
  - Suno: 33 posts de out/2019 a fev/2020. O site aplicou um horário de verão que já tinha sido extinto em 2019;
  - InfoMoney: 258 posts dos verões de 2008 a 2019. O site ignorou o horário de verão que de fato vigorava;
  - as 27 datas diferentes da V-N9b na Suno são exatamente esses casos (−1 h);
  - **nenhum dia e nenhuma semana W-FRI mudam** nos 11.990 posts. Por isso não há efeito no painel semanal. A fase 2 compara a data da API com a da página (V-N3').
- **Endereços fora do padrão:** os 135 da Suno e os 86 do InfoMoney são notícias reais com menos de 3 hífens no endereço (por exemplo, `safra-proposta-tbof11`). Entram no índice, marcados. **Limitação:** no sitemap, o mesmo filtro de 3 hífens pode ter deixado de fora notícias curtas sem a tag.

**Números para o portão G1:**
- **Cobertura por FII** (notícias do índice na janela ou sem data, por FII):
  - 260 de 346 FIIs com ao menos 1 notícia;
  - mediana 3; p75 19; p90 65;
  - 116 com 10 ou mais, 44 com 50 ou mais, 19 com 100 ou mais e 4 com 200 ou mais (MXRF11 390, XPML11 273, HGLG11 252, SNEL11 219);
  - associações notícia–FII: 7.116 (Suno 5.494; InfoMoney 943; Money Times 679).
- **Meta de 200 (índice + FNET):** 12 de 346. São 8 dos 20 fundos do piloto do FNET e 4 só com notícias. A meta continua dependendo de levar o FNET aos 346 fundos.
- **V-N1 (pré-registrada):** 4.072 de 87.851 semanas-FII elegíveis com notícia (4,6%), contra o limiar de 25%. Pela regra, o sinal de notícia por fundo não é viável: vale o sinal setorial, mais a contagem por fundo como variável de atenção. Só 10 FIIs passam de 25% individualmente.
- **Cobertura setorial semanal** (notícias com data de publicação, nas 866 semanas do painel): cerca de 79% das semanas com ao menos uma notícia de FII; 92% desde 2017; cerca de 99% desde 2019, com mediana de 26 notícias por semana. Por fonte, desde o próprio início: InfoMoney 75%, Money Times 84% e Suno 88% das semanas.
- **Estimativa da fase 2:**
  - 13.555 páginas a baixar (Suno 6.393; Money Times 3.858; InfoMoney 3.304): as notícias na janela ou ainda sem data de publicação;
  - cerca de 9 h, com 5 s entre pedidos e os portais em paralelo;
  - de 0,5 a 1 GB de WARC (estimativa grosseira: a fase 1 só mediu páginas de listagem, sitemaps e JSON).

**Situação:** portão G1 aberto. Pela E1b aprovada, a lista de fontes é congelada depois de conferir os portais candidatos da seção 3 da proposta v2 (Valor, Exame, E-Investidor, FIIs.com.br, Funds Explorer e Seu Dinheiro). Próximo passo: o diagnóstico r3 desses portais.

## N8m. Decisão de ampliar a lista de portais candidatos (26/11/2026, 21h50)

- **Pergunta do usuário (21h46):** conferir só os portais candidatos da primeira versão ou também outros?
- **O que diz o texto aprovado:** a E1b cita os seis portais como exemplos ("FIIs.com.br, Funds Explorer e Seu Dinheiro, entre outros"). A única regra fixa é congelar a lista antes da fase 2.
- **Ponto fraco da lista atual:** Valor, Exame e E-Investidor vieram da CD07a; FIIs.com.br, Funds Explorer e Seu Dinheiro foram escolha nossa. A CD07a não acha portais especializados: Suno, FIIs.com.br, Clube FII e Funds Explorer não aparecem no GDELT nem no CC-NEWS (seção N8d da Parte 2). A lista seria uma amostra de conveniência.
- **Caminho sugerido, em três passos:**
  1. **descoberta** com consultas fixadas antes (termos de FII e tickers de uma amostra de fundos), registrando domínio, consulta e data. A proposta compara os meios, por exemplo um buscador ou o índice público do Common Crawl, que é reproduzível;
  2. **critérios de inclusão fixados antes de ver os números:** seção de FII aberta, sem login; robots.txt que permite a coleta; data de publicação disponível; gênero notícia, sem fórum e sem republicação do FNET; notícias dentro da janela do painel;
  3. **diagnóstico de todos os candidatos** com o script do r3. Entra todo portal que cumprir os critérios, mude ou não a cobertura. Assim continua valendo a regra da E1b: nenhuma fonte é escolhida pelo resultado.
- **Custos apontados:** atrasa um pouco a fase 2; cada portal novo é mais uma fonte para pesar e para conferir duplicatas; portais especializados podem só republicar o FNET (o diagnóstico mostra isso).
- **Decisão do usuário (21h50):** "Quero expandir do jeito que você falou, mas vamos fazer isso amanhã." Isto define a direção. **Não é aprovação** de proposta: pela regra do projeto, só "aprovado" ou "ok".

**Situação:** o diagnóstico r3 fica suspenso. O script está no espelho (`registros/2026-11-26/diag_candidatos_cd07b.py`, sha256 addf07d6…) e ainda não rodou. Próximo passo, em 27/11: proposta curta da ampliação (consultas de descoberta, critérios de inclusão e referências). Os seis candidatos atuais entram na lista e passam pelos mesmos critérios.

## N8n em diante. Ampliação da lista de portais candidatos (CD07b-A)

As seções N8n (proposta CD07b-A) a N8s (M1 executada, triagem e validações) estão na Parte 4, `REGISTRO_METODOLOGICO_ARTIGO_P4_CD07b_A_DESCOBERTA.md`.
