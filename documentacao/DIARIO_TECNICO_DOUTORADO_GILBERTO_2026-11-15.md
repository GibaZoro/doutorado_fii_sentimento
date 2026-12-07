# DIÁRIO TÉCNICO — DOUTORADO_GILBERTO

**Data:** 15/11/2026 (domingo). Registro de encerramento do dia.

**Frente:** notícias e opiniões, etapas CD07 (notícias de fontes abertas) e CD07a (sondagem de cobertura). O CD06 ficou pausado na calibração. O dia cobriu:
- a abertura da frente de notícias, com as respostas do usuário sobre direitos e opiniões e a verificação da lei e das fontes;
- a proposta CD07, aprovada (D1, D2 e D5);
- a proposta CD07a, aprovada (E1–E5), com a revisão 1.0.0 do script implementada e testada;
- a instalação e a prévia no WSL, com o orçamento do CC-NEWS revisto para 24 GB;
- a execução com `--write` (cerca de 5,3 h) e a conferência dos arquivos de saída;
- a conclusão preliminar da V-N1: o sinal por fundo não é viável com fontes abertas;
- as perguntas do usuário sobre as fontes de dados da literatura, o índice de sentimento de mercado, a API do X e a raspagem de portais;
- a mensagem ao orientador com a proposta FNET + índice de mercado, enviada pelo usuário.

**Estado ao fim do dia:**
- **Script novo:** `scripts/cd07a_sondar_noticias.py`, revisão 1.0.0 (sha 665d440271291a7ca490e5830ce7bdd8e87ba6588e5e04d685ee974eaf10f012). Cópia em `registros/2026-11-15/cd07a_v1/`.
- **Publicação nova:** `data/text_corpus/registry/cd07a_sondagem_v1/` (11 arquivos de saída e o manifesto). Cópia com sha conferido em `registros/2026-11-15/cd07a_sondagem_v1/`.
- **Camada bruta (só acréscimos):**
  - os 611 zips GKG do GDELT (6,18 GB), guardados pela escolha E4, em `data/text_corpus/raw/gdelt_gkg_traducao/`;
  - o dataset do Hugging Face em `data/text_corpus/raw/datasets/lucasalmda__pt-br-financial-news-sentiment/`;
  - o CC-NEWS foi lido em fluxo: nenhum WARC foi guardado, só ponteiros (arquivo, posição e tamanho).
- **Nenhum script 00–27 foi alterado.** O `.venv_gilberto` não recebeu pacote novo.
- **CD06:** sem mudança desde 14/11. A calibração do autor (`rotulagem_calibracao_A.html`) continua pendente.

## 1. Decisões do usuário nesta data

1. **Direitos:** "Só fontes abertas" (arquivos públicos e conjuntos com licença, sem raspar portais).
2. **Opiniões:** marcou os três tipos (colunas, relatórios de analistas, comentários de investidores) e também "Só notícias, por ora". Leitura registrada: notícias agora, opiniões numa fase 2.
3. **Regra de aprovação:** "O 'vamos la' nao foi aprovação. Só quando eu colocar 'aprovado' ou 'ok' que estara aprovado."
4. **"Aprovado"** para a proposta CD07, com:
   - D1, a direção da proposta;
   - D2: texto de arquivos públicos processado só internamente. O pacote público leva link, localização, hash, datas e escores; o orientador sugeriu o Zenodo, mais adiante;
   - D5: notícias e opiniões juntas na sondagem e separadas na medida.
5. **"Aprovado"** para a proposta CD07a, com E1–E5 como recomendado.
6. **"aprovado"** (10h28) para o E1 revisto: 24 GB no CC-NEWS, depois de ver a prévia e antes de baixar qualquer conteúdo.
7. **Perguntas, sem decisão:**
   - se ampliar a busca com termos genéricos ("fundos imobiliários", "FII") traria mais notícias;
   - de onde vieram os dados dos artigos de referência;
   - se valeria seguir como a dissertação da UFPB (FNET mais indicadores de mercado);
   - quanto custa a API do X;
   - se os indicadores sairiam da base do painel;
   - se seria problema raspar Suno, FIIs.com.br, Clube FII e Funds Explorer, guardando só os links.
8. **Correção do usuário:** "O IFIX temos da base macroeconomica que acrescentamos depois, verifique." Conferido e corrigido (seção 7).
9. **Mensagem ao orientador:** pedida "a mais sucinta possível"; o usuário pediu para incluir o que temos no FNET e a linha de Viana Junior et al. Enviada pelo usuário: "quando responder eu te digo como vamos fazer."
10. **Nada decidido** sobre o próximo passo da frente de notícias nem sobre uma proposta CD08.

## 2. Proposta CD07 — notícias de fontes abertas (aprovada)

Arquivo: `registros/2026-11-15/PROPOSTA_CD07_noticias_fontes_abertas_v1.md`.

- **Classes de fonte:**
  - N-A, licença aberta: GDELT, gov.br/CVM e Agência Brasil (esta depois de confirmar com a EBC);
  - N-B, arquivo público com texto de terceiros: CC-NEWS, Infini-News, Wayback e datasets cuja licença é só do conjunto;
  - fora: raspagem de portais, relatórios pagos, X e fóruns.
- **Regras:**
  - `available_at` = data de captura independente;
  - vínculo por ticker válido na data, com o nome de pregão como nível de menor confiança;
  - duplicatas comparadas só com textos anteriores;
  - novidade medida contra a imprensa e contra o FNET (H-N1);
  - marca de gênero notícia × opinião.
- **Validações pré-registradas V-N1 a V-N5.** V-N1: se ≥ 25% das semanas-FII tiverem notícia nova, o sinal é por fundo; abaixo disso, setorial.
- **Fatos verificados em 15/11:**
  - o PL 2338/2023 está na Câmara, sem parecer: não há exceção de mineração de textos em vigor;
  - editores dos EUA pediram ao Common Crawl a remoção de conteúdo (risco de reprodutibilidade);
  - o Infini-News tem acesso acadêmico mediante pedido (preprint);
  - o GDELT é de uso livre com citação;
  - a Agência Brasil permite reprodução para fins jornalísticos;
  - o gov.br usa CC BY-ND 3.0.

## 3. Proposta CD07a — sondagem de cobertura (aprovada) e revisão 1.0.0

Arquivo: `registros/2026-11-15/PROPOSTA_CD07a_sondagem_noticias_v1.md`.

- **Módulos:**
  - M1: GDELT traduzido, 1 arquivo GKG por semana, sorteado;
  - M2: CC-NEWS estratificado por ano, lido em fluxo, guardando só ponteiros;
  - M3: Wayback, datas de captura;
  - M4: notícias da CVM;
  - M5: inventário e contagem em datasets do Hugging Face.
- **Implementação:** só biblioteca padrão mais pandas. Três saídas a mais que a proposta (`cd07a_estimativas_ano_fonte.csv`, `cd07a_datasets_contagens.csv`, `cd07a_arquivos_amostrados.csv`), comunicadas.
- **Self-test:** 78 verificações no ambiente do Claude e na VM; 79 no projeto, com o CD01 real.
- **Limite:** a VM não acessa as fontes, então os formatos reais foram conferidos na prévia no WSL.

## 4. Instalação, prévia e E1 revisto

- **CD01 real:** 346 tickers (coluna `FII`) e 549 nomes para busca; 1 nome ambíguo excluído.
- **M1 GDELT:** a lista tem 399.064 arquivos; 611 semanas e 611 arquivos sorteados, somando 6,18 GB (a proposta estimava cerca de 4 GB).
- **M2 CC-NEWS:** com 20 GB, só 12 arquivos (1 por ano, 2 em 2016), e 8,6 GB ficavam sem uso. Com 1 arquivo por ano não há IC anual.
- **M4 CVM:** 30 itens na primeira página, com a licença encontrada.
- **M5:** 130 datasets; o alvo tem 1 arquivo de 0,04 GB.
- **E1 revisto para 24 GB** (decisão 6): 2 arquivos por ano.
- **Logs:** `cd07a_selftest_20261115.log` e `cd07a_previa_20261115.log`.

## 5. Execução com `--write`

- **Comando:** `--ate 2026-11-15 --orcamento-gb 24 --write`, iniciado às 10h29 com `nohup`. Os 5 módulos terminaram com status ok, em cerca de 5,3 h. Log: `cd07a_write_20261115.log`.
- **M1 GDELT:** 68.131 linhas de origem portuguesa; 3 menções a ticker, todas de 2025–2026.
- **M2 CC-NEWS:**
  - 22 arquivos (22,9 GB em 38 min), com cerca de 10,3 mil registros PT-BR;
  - nenhum ticker;
  - 43 casamentos só pelo nome do fundo.
- **V-N1 preliminar:** 0,49% (nomes no CC-NEWS) e 0,08% (GDELT), contra o limiar de 25%.
- **M4 CVM:** 5.294 notícias, das quais 65 citam FII e nenhuma cita ticker.
- **M5 Hugging Face:** 56.498 registros (resolve a divergência da ficha); 8 com ticker; 85 com termo de FII.
- **Detalhes:** seção N8c do registro P2.

## 6. Conferência dos arquivos de saída

Os 11 arquivos foram copiados para o espelho, e os sha256 conferem com o manifesto. Detalhes na seção N8d do registro P2.

- **Os 43 casamentos por nome eram falsos positivos** (0/43): os nomes de PRSV11, NVHO11 e HCRI11 coincidem com nomes de lugar, avenida ou hospital. A V-N1 do CC-NEWS passa a zero.
  - **Regra para uma coleta futura:** nome de fundo só conta com contexto de FII por perto.
- **Menções reais a fundo:** só 3, no GDELT (InfoMoney: HGRE11 e TRXF11; E-Investidor: KNCR11).
- **Termos genéricos de FII:** 6 no GDELT e 4 no CC-NEWS. A extrapolação vai de cerca de 2 a 46 notícias setoriais por semana, conforme a fonte; a incerteza é de uma ordem de grandeza.
- **Cobertura das fontes:**
  - os portais especializados em FII (Suno, FIIs.com.br, Clube FII, Funds Explorer) não aparecem em nenhuma fonte aberta;
  - o InfoMoney aparece no GDELT, mas não na amostra do CC-NEWS;
  - a cobertura em português do GDELT caiu ao longo do tempo.
- **CVM:** as notícias sobre FII são regulatórias e servem como eventos do setor, não como imprensa.

**Resposta à pergunta da decisão 7:** os termos genéricos já foram contados (sinal setorial), e o volume é baixo e incerto. Ampliar os termos não resolve a falta dos portais especializados nos arquivos abertos.

## 7. Conclusão preliminar e perguntas do dia

- **V-N1:** o sinal por fundo não é viável com fontes abertas. Pela regra pré-registrada, o caminho seria o setorial, mas o volume setorial é incerto demais para desenhar a medida.
- **Fontes de dados da literatura:**
  - REITs: bases pagas (Bloomberg, FT, Forbes e WSJ; S&P Global/SNL) e Twitter;
  - Brasil: coleta direta em portais [carosia2021investment] e o conjunto da REDU [januario2022];
  - nenhum estudo de sentimento textual de notícias sobre FIIs foi encontrado.
- **Índice de sentimento de mercado** (ideia do usuário, como na dissertação da UFPB [silva2026sentimentofii]):
  - método: ACP [baker2006sentiment] ou PLS [huang2015aligned];
  - argumento: o sentimento dos gestores, medido em texto, é complementar ao do investidor [jiang2019manager];
  - cuidados: proxies defasadas com `available_at` e reestimação em janela expansiva.
- **Dados para o índice** (conferidos na base):
  - a base OkaneBox já tem preço, volume, PL, cotas emitidas, VP/cota, cotistas e DY mensal;
  - o bloco macro (script 06) tem Selic, CDI, IPCA, PTAX e IFIX (desde 03/09/2012);
  - falta só a NTN-B. A alternativa é o spread do DY contra a Selic ou o CDI.
- **Raspagem de portais:**
  - os termos da Suno e do Funds Explorer vedam reprodução e obras derivadas;
  - não há exceção de mineração de textos em vigor, e baixar para processar já é cópia;
  - publicar só links fere a regra de preservar originais.
  - Recomendação registrada (não é parecer jurídico): não raspar sem autorização escrita.
- **API do X** (página oficial):
  - US$ 0,005 por post lido, com teto de 3 milhões de leituras por mês;
  - contagem a US$ 0,010 por pedido;
  - a busca no arquivo completo no pagamento por uso não está clara.
  - A exclusão do X (11/11) continua valendo.

## 8. Mensagem ao orientador (enviada)

Detalhes na seção N8f do registro P2.

- **Conteúdo:**
  - limitações das notícias abertas;
  - o FNET mantido como voz dos gestores, com o que já temos (cerca de 4,6 mil documentos, cerca de 130 mil frases narrativas, padrão-ouro de 500 frases);
  - evidência brasileira [vianajunior2020calls];
  - um índice de sentimento do investidor com dados da base do painel [baker2006sentiment; jiang2019manager];
  - pergunta sobre base de notícias licenciada na universidade.
- **Anexos:** Baker e Wurgler (2006) e Jiang et al. (2019). O usuário pediu o título do artigo de Viana Junior et al. para baixá-lo e anexá-lo também.
- **Literatura recente do Portal CAPES**, incluída na bibliografia: chen2023employee, xu2022managernews, chiang2023reit, reis2020eursent, gambarelli2025news e vianajunior2020calls. Nenhum artigo da Information Sciences apareceu nessas buscas.

## 9. CD06

Nada mudou. O ponto de retomada continua o de 14/11 (estado do Projeto): o autor rotula a calibração A, e depois vem a revisão 1.1.0 (`avaliar-calibracao`). A `cd06_chave.csv` continua só no WSL.

## 10. Registro para o artigo e bibliografia

- **`REGISTRO_METODOLOGICO_ARTIGO_P2_NOTICIAS.md`** (novo hoje): seções N1 a N9, com N8b a N8f cobrindo implementação, execução, conferência, perguntas e mensagem ao orientador.
  - O valor de 0,13 de Jiang et al. vem da versão de trabalho e está marcado para conferir.
- **Bibliografia dividida em dois arquivos**, com 123 entradas e chaves únicas entre eles. Em LaTeX: `\bibliography{referencias_corpus_textual,referencias_corpus_textual_p2}`.
  - **`referencias_corpus_textual.bib`** (Parte 1, FNET): 81 entradas, sem mudança de conteúdo, só o cabeçalho. sha 4662f7150d5705ce350e5f91a88334c86c3d3975ef270b3663b3845316b9a3bc.
  - **`referencias_corpus_textual_p2.bib`** (Parte 2, notícias e índice de mercado): 42 entradas, todas de hoje. sha 5a83186574bdeb1c2a8048c6d9cbd60d6e4addad6af3591dd387b12da5b78452.
- **Entradas novas, por tema:**
  - **CD07:** tetlock2011stale, heston2017news, sinha2022sentfin, kruger2017newsopinion, rodier2020neardup, salaheldeen2013carbon, tilly2021macro, shen2022gdelt, asquith2005analyst, oliveira2017microblogging, kim2014message, shapiro2022measuring, ruscheinsky2018media, hausler2018news, paulus2025twitter, lazzaroni2026infininews (preprint), infininews2026corpus, bandeira2026ptnews (preprint);
  - **fontes e lei:** gdelt_termos, commoncrawl2016ccnews, dcn2026commoncrawl, ebc_agenciabrasil_sobre, lgpd2018, anpd2022pesquisa, pl2338_2023;
  - **checagem técnica da CD07a:** infininews2026blog, gdelt2015v2, waybackcdx_doc, cvm_noticias, lucasalmda2025ptnews;
  - **índice de mercado:** silva2026sentimentofii, baker2006sentiment, huang2015aligned, jiang2019manager, lin2009reit, xapi_pricing2026;
  - **Portal CAPES:** xu2022managernews, chen2023employee, gambarelli2025news, chiang2023reit, reis2020eursent, vianajunior2020calls (ano 2019, DOI 10.14392/asaa.2019120308).
- **Onde ficam:** no Projeto do claude.ai, em `registros/2026-11-15/` e em `documentacao/`, depois da cópia do bloco de encerramento.
- **A versão única anterior da bibliografia** foi guardada no espelho como `referencias_corpus_textual_antes_divisao_20261115.bib`.

## 11. Incidentes

- **Wayback:** as 23 consultas esgotaram o tempo (cerca de 10 min cada, cerca de 3,7 h no total), porque a regra de parada só olhava respostas 429. Lição para uma versão futura: parar também após timeouts seguidos.
- **CC-NEWS:** 21 respostas 503 foram superadas pelas novas tentativas; nenhum arquivo ficou incompleto.
- **Monitoramento:** um comando de acompanhamento do log foi interrompido pelo usuário, sem efeito na execução.
- **Erros do Claude corrigidos depois de observação do usuário:**
  - o IFIX foi dado como faltante, mas está no bloco macro (script 06);
  - o ano de Viana Junior et al. é 2019, não 2020 como lista o Portal CAPES;
  - a correlação de 0,13 saiu da mensagem por vir da versão de trabalho.
- **Bibliografia:** ficou grande demais para ser gravada inteira no Projeto, por isso foi dividida em duas partes.
- **Portal CAPES pelo proxy** pedia login no navegador; foi usada a busca pública. Nenhuma credencial foi digitada pelo Claude.
- Nenhum dado foi alterado sem previsão. Nenhuma publicação foi sobrescrita.

## 12. Próximos passos

1. **Aguardar a resposta do orientador.** Frase de retomada: **"O orientador respondeu"**. Opções em aberto:
   - encerrar o ramo por fundo;
   - proposta CD08 (índice de sentimento de mercado);
   - sondagem setorial CD07b;
   - pedido ao Infini-News;
   - base licenciada ou autorização de portais.
2. **Se o orientador concordar com o índice:** proposta CD08, com:
   - proxies dos dados da base;
   - ACP ou PLS em janela expansiva, com `available_at`;
   - NTN-B ou spread contra Selic/CDI;
   - opções embasadas por prioridade de periódico.

   Só é implementada com "aprovado" ou "ok".
3. **Retomar o CD06** ("Retomar CD06: calibração do padrão-ouro"):
   - o autor rotula a calibração A;
   - o Claude implementa a revisão 1.1.0;
   - decidir sobre os 7.337 textos;
   - receber o CSV de B; reunião; diretrizes v2.
4. **Pendências da frente de notícias:**
   - confirmar com a EBC;
   - pedido opcional ao Infini-News;
   - conferir DOIs e números marcados "conferir" (Jiang et al. 2019 e os 6 artigos do Portal CAPES);
   - nas próximas versões do coletor: parada por timeouts e nome do fundo só com contexto de FII.
5. **Registro, Parte 1:** acrescentar a linha que aponta para a Parte 2, na próxima atualização.
6. **Depois:** script 25 (letras espaçadas); escolha do modelo do 26 e revisão do 27; P19; P1–P18; cópia de segurança de `data/text_corpus/raw/`; escala para os 346 FIIs.
