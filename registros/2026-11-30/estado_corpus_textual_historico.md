# Estado do corpus textual — histórico (movido do estado em 30/11/2026)

Partes antigas do `claude/estado_corpus_textual.md`, sem mudança de texto, movidas para que o estado caiba numa leitura só:
- a frente de notícias de 15/11 a 20/11 (CD07, CD07a, orientador e proposta CD07b v2);
- o CD05 de 14/11 (rodada 2 da V8, protocolo 26-A e CD06 1.0.0);
- as seções do piloto do FNET: CD03, CD04 e CD05.

O estado atual continua em `claude/estado_corpus_textual.md`. Os registros para o artigo seguem nas Partes 1 a 8.

---

**FRENTE DE NOTÍCIAS (CD07), aberta em 15/11:**
- **Respostas do usuário:**
  - Direitos: "Só fontes abertas" (arquivos públicos e conjuntos licenciados, sem raspar portais).
  - Opiniões: marcou os três tipos e também "Só notícias, por ora". Leitura adotada: notícias agora, opiniões numa fase 2. Confirmação pedida (D5).
- **Situação em 15/11, fim da manhã:**
  - a proposta CD07 foi **aprovada** pelo usuário ("Aprovado"), com D1, D2 e D5;
  - **D2:** processamento só interno do texto de arquivos públicos e de datasets cuja licença é só do conjunto. O pacote público, futuramente no Zenodo como o orientador sugeriu, leva link, localização, hash, datas e escores;
  - **D5:** notícias e opiniões juntas na sondagem e separadas na medida;
  - **CD07a aprovada ("Aprovado", 15/11, E1–E5 como recomendado):**
    - revisão 1.0.0 implementada em `registros/2026-11-15/cd07a_v1/cd07a_sondar_noticias.py` (sha256 665d4402…);
    - self-test com 78 verificações, aprovado no Claude e na VM;
    - a VM não acessa as fontes, então os formatos reais são conferidos na prévia no WSL;
    - **instalado no WSL em 15/11:** self-test com o CD01 real (346 tickers, coluna `FII`; 549 nomes), 79 verificações;
    - **prévia:**
      - GDELT: 611 arquivos, 6,18 GB;
      - CC-NEWS: com 20 GB, só 1 arquivo por ano (cerca de 0,95 GB cada);
      - CVM: 30 itens na primeira página e licença encontrada;
      - Hugging Face: 130 datasets; o alvo tem 40 MB;
    - **E1 revisto pelo usuário ("aprovado", 10h28):** 24 GB, para ter 2 arquivos por ano;
    - **executado em 15/11** (`--orcamento-gb 24 --write`), com os 5 módulos ok. Publicado em `data/text_corpus/registry/cd07a_sondagem_v1/` (no WSL). Resultados brutos na seção N8c do registro P2:
      - CC-NEWS: 0 tickers em cerca de 10,3 mil registros PT-BR; 43 casamentos só por nome;
      - GDELT: 3 tickers na amostra (2025–2026);
      - V-N1 preliminar: 0,49% e 0,08%, contra o limiar de 25%;
      - CVM: 65 de 5.294 notícias citam FII;
      - Hugging Face: 56.498 registros, 8 com ticker;
    - **conferido em 15/11** (seção N8d do registro P2; cópia com sha conferido em `registros/2026-11-15/cd07a_sondagem_v1/`):
      - os 43 casamentos por nome são todos falsos positivos;
      - menções reais a fundo: só 3 (GDELT, InfoMoney e E-Investidor, 2025–2026);
      - termos genéricos de FII: 6 no GDELT e 4 no CC-NEWS;
      - os portais especializados em FII não aparecem nas fontes;
      - todas as consultas ao Wayback esgotaram o tempo (cerca de 3,7 h perdidas);
    - **conclusão preliminar:** o sinal por fundo não é viável com fontes abertas, então o caminho é o setorial (V-N1). O volume setorial segue incerto;
    - **15/11, noite: mensagem enviada ao orientador** (seção N8f do registro P2). Proposta: manter o FNET como voz dos gestores e acrescentar um índice de sentimento do investidor feito com indicadores de mercado da base do painel [baker2006sentiment; jiang2019manager]. Também pergunta se a universidade tem base de notícias licenciada;
    - **resposta do orientador (recebida até 19/11; seção N8g do registro P2):**
      - FNET + índice de mercado não basta: "não é só esses dados aí";
      - ele tem muitas bases baixadas de sites sobre fundos, com informações e notícias, que talvez não cubram todos os fundos; vai enviá-las quando voltar de viagem. **Esclarecido pelo usuário (20/11, 16h42):** eram os links que ele enviou em 20/11; não há outra base;
      - desenho sugerido: fazer a parte "igual à do Graciano" e depois filtrar os fundos com informação nas bases dele;
      - pediu os preços da API do X e de APIs de notícias; pode haver verba; o usuário se ofereceu para ajudar a pagar;
      - objetivo: trabalho robusto para publicar;
    - **preços conferidos em 19/11:**
      - X: US$ 0,005 por post, com teto de 3 milhões de leituras por mês; a busca no arquivo completo está incluída no pagamento por uso, segundo a página oficial; contagem a US$ 0,010 por pedido;
      - NewsAPI.ai: de US$ 90 a US$ 3.000 por mês, arquivo desde 2014, texto completo e desconto acadêmico; o português não está confirmado;
      - NewsAPI.org: US$ 449/mês, sem texto completo;
    - **20/11: orientação do orientador** (seção N8h do registro P3): coletar tudo o que for possível raspar sobre FIIs ("se tiver acesso e a raspagem for possível, usar") e incorporar datasets prontos. Ele enviou 14 links. Recomendação do Claude: começar por um índice de manchetes (título, data, URL e ticker), usar o texto completo só internamente, pedir autorização aos portais em paralelo e seguir boas práticas de coleta. **Decisão do usuário (20/11, 15h59): não pedir autorização aos portais; coletar o que for possível.** O orientador exige sha256 de todos os documentos, para a rastreabilidade e para o Zenodo. Nada coletado ainda. O usuário lembrou a **meta de pelo menos 200 documentos associados por FII** e pediu os documentos do Zenodo. **Proposta CD07b:** a v1 foi escrita em 20/11; depois das correções do usuário (16h22), saiu a **v2** (`claude/proposta_cd07b_coleta_portais_v2.md`; espelho `registros/2026-11-20/`). Resumo da v2:
      - **meta de 200:** é a diretriz 2 de 08/11 (diário de 08/11, seção 1). Conta todas as fontes juntas (FNET G1, G2, G3 e G5 por família, notícias e datasets), sem duplicação. O sentimento é medido separado por tipo. Meta agregada: 69.200 associações;
      - **janela do painel:** 04/01/2010 a 10/08/2026, com 866 sextas-feiras (W-FRI) de 08/01/2010 a 07/08/2026;
      - **Zenodo:** o pacote fica pronto, mas o depósito só acontece com a autorização do orientador, depois de o dataset ser usado no artigo. O usuário precisa do dataset pronto para a **qualificação**;
      - **fases:** três, com portões (índice de manchetes → texto em WARC com três sha256 → consolidação). A saída entra no CD02 como a fonte `portais_cd07b_v1`, para os scripts 25–27;
      - **decisões pedidas:**
        - E1: fontes;
        - E3: trafilatura e htmldate;
        - E4: data declarada validada por evidência independente;
        - E5: análise principal nos fundos que atingem a meta, com comparação pareada, e amostra completa como robustez;
        - E7: respeitar o robots.txt;
        - E8: datasets prontos;
      - **aguardando "aprovado" ou "ok"**;
      - **ponto crítico:** a meta depende sobretudo de levar o FNET aos 346 fundos. No piloto, são cerca de 190 documentos por fundo; as notícias sozinhas dão cerca de 13 por fundo;
      - **correção:** o "Graciano" do áudio do orientador é Glaciano (núcleo 00–23);
    - **reunião com o orientador marcada para 19/11.** Nada decidido. A pauta sugerida inclui: origem, datas e termos das bases dele; verba; qual era a API do artigo; piloto com contagem no X e teste da NewsAPI.ai; viés da subamostra de fundos com notícia [fang2009media];
    - **dados para um eventual CD08** (conferidos em 15/11): a base OkaneBox já tem preço, volume, PL, cotas emitidas, VP/cota, cotistas e DY mensal; o bloco macro (script 06) tem Selic, CDI, IPCA, PTAX e IFIX (desde 03/09/2012). Falta só a NTN-B;
    - **lição técnica:** numa futura versão do coletor, parar também após timeouts seguidos (o Wayback consumiu cerca de 3,7 h);
    - **refinamentos de implementação, comunicados:** três saídas a mais (`cd07a_estimativas_ano_fonte.csv`, `cd07a_datasets_contagens.csv`, `cd07a_arquivos_amostrados.csv`). O recorte do piloto de 20 FIIs sai da tabela por ticker, sem nova coleta.
  - a proposta do script **`claude/proposta_cd07a_sondagem_noticias_v1.md`** tem as escolhas E1–E5:
    - E1: orçamento do CC-NEWS, 20 GB;
    - E2: GDELT com 1 arquivo por semana, cerca de 4 GB;
    - E3: os 346 FIIs;
    - E4: guardar os zips do GDELT;
    - E5: BigQuery opcional.
  - **Checagem técnica:**
    - o índice de contagem do Infini-News está restrito à rede da universidade (fora por ora);
    - Wayback por domínio pode ser recusado;
    - CVM: listagem de 30 por página, com CC BY-ND 3.0 confirmado no rodapé;
    - dataset `lucasalmda/pt-br-financial-news-sentiment`: só títulos e descrições.
- **Proposta CD07:** `claude/proposta_cd07_noticias_fontes_abertas_v1.md`, também em `registros/2026-11-15/`. Conteúdo:
  - classes de fonte: N-A com licença aberta (GDELT, gov.br/CVM, Agência Brasil depois de confirmar com a EBC); N-B arquivo público com texto de terceiros (CC-NEWS, Infini-News, Wayback), que depende de D2; fora: portais, relatórios pagos, X e fóruns;
  - `available_at` = data de captura independente, com a data declarada só para sensibilidade;
  - vínculo por ticker válido na data, mais nome de pregão; unidade = frase que cita o fundo;
  - duplicatas causais; novidade contra a imprensa e **contra o FNET** (H-N1);
  - marca de gênero notícia × opinião;
  - V-N1 a V-N5 pré-registradas (V-N1: ≥ 25% das semanas-FII com notícia nova → sinal por fundo; abaixo disso, setorial);
  - primeiro passo: sondagem `CD07a`, só de contagem, sem baixar texto, rodando no WSL.
- **Decisões pedidas:**
  - D1: aprovar a direção;
  - D2: orientador decide sobre o texto de arquivos públicos;
  - D3: os 346 FIIs na sondagem;
  - D4: pedido de acesso ao Infini-News, feito pelo usuário (opcional);
  - D5: confirmar a leitura das respostas.
- **Fatos verificados em 15/11:**
  - PL 2338 continua na Câmara, sem parecer em out/2026, então não há exceção de mineração em vigor;
  - em 2026 editores dos EUA pediram ao Common Crawl a remoção de conteúdo (risco de reprodutibilidade);
  - Infini-News: cerca de 27,1 milhões de artigos em PT, de ago/2016 a abr/2026, acesso acadêmico mediante pedido, preprint;
  - GDELT: uso livre com citação;
  - Agência Brasil: reprodução para fins jornalísticos;
  - gov.br: CC BY-ND 3.0;
  - arXiv 2610.20630: sem link nem licença do conjunto.
**Antes (14/11):** a CD05 v2, **revisão 2.1.0** (sha 695096c0…), é a **versão de trabalho**. A 1.0.1 está em `archive/CD05_R02_20261114/`.
- **Publicações:** `cd05_v2` (6 arquivos, manifesto conferido) e `cd05_v2_auditoria`.
- **Rodada 2 da V8: 41/50 = 0,82** (IC de 0,69 a 0,90). O critério pré-registrado continua **reprovado**.
- **Análise posterior, não pré-registrada**, a partir de uma observação do usuário: a pergunta B misturou integridade da segmentação e tipo de conteúdo. Com os rótulos existentes:
  - segmentação íntegra: 1,00 (rodada 1) e 0,98 (rodada 2);
  - frase do corpo do texto: 0,62 e 0,82;
  - cerca de 18% das narrativas da v2 são notas, itens, definições ou avisos.
- **Decisão de 14/11 (opção 2):** sem v3. O tipo de conteúdo e a subjetividade vão para o protocolo de anotação do 26, com três perguntas separadas: segmentação, tipo de conteúdo e se a unidade é avaliativa. A regra de nota de rodapé não será implementada agora.
- **Protocolo de anotação 26-A aprovado em 14/11** ("ok"):
  - perguntas Q1–Q5: segmentação, tipo de conteúdo, subjetividade, polaridade para o cotista e orientação temporal;
  - calibração com 40 frases; padrão-ouro de 500, estratificado com pesos; segundo anotador em 150; kappa ≥ 0,60 por pergunta;
  - cegamento: sem ticker, data e categoria na página.
- **Documentos** em `registros/2026-11-14/`:
  - `PROPOSTA_26A_protocolo_anotacao_frases.md`;
  - `DIRETRIZES_ANOTACAO_26A_v1.md` (diretrizes com exemplos inventados);
  - `PROPOSTA_CD06_anotacao_frases.md`.
- **CD06 (14/11, fim da tarde):** a proposta foi aprovada e o **segundo anotador (B) é um colega do projeto**. A IA como segundo anotador foi discutida e não adotada; como terceiro anotador, fora do padrão-ouro, ainda não foi decidido.
  - **Revisão 1.0.0:** `cd06_anotacao_frases.py` (sha f0bce8f3…), `gerar_html_cd06.py` (eae9ea90…) e `modelo_cd06.html` (faa74ed5…), em `registros/2026-11-14/cd06_v1/`. Self-test aprovado no Claude e na VM. A página foi testada em Node e no Chrome sem interface.
  - **Conteúdo da 1.0.0:** só o `sortear` e a página. `avaliar-calibracao`, `avaliar` e `consolidar` vêm na 1.1.0.
  - **Exclusão:** saem as unidades com texto já rotulado na V6, V7 ou V8: 180 unidades, 148 textos e 7.337 unidades retiradas. A proposta previa só as 100 da V8; o refinamento foi comunicado.
  - **Blocos 1 e 2 rodados em 14/11:** self-test aprovado no projeto, prévia e publicação conferidas (500 / 150 / 40), páginas geradas.
  - **Mensagens de WhatsApp:** instruções e resumo enviados ao colega. O resumo para o orientador está pronto, com o pedido de orientação sobre o uso de notícias; não foi confirmado se já foi enviado.
  - A `cd06_chave.csv` fica só no WSL até o fim da rotulagem.
  - **Reunião de calibração:** o usuário perguntou se poderia ser dispensada com kappa ≥ 0,60. A recomendação foi mantê-la (com 40 frases, IC de cerca de ±0,23). Nenhuma regra de dispensa foi registrada.
- **Kit e chave:** em `registros/2026-11-14/auditoria_cd05_v2/`. A chave foi copiada depois da rotulagem. O CSV rotulado tem sha a880128…
- **Publicação da v2:** V8 com população de 132.654 unidades; A1 retira 2,4% e A2 retira 3,35%; mediana de narrativas por documento: G1 63 e G2 6; 80 documentos principais sem narrativa.
- **Auditoria da v1** (publicada em `cd05_v1_auditoria`):
  - V6 1/40 = 0,025, aprovada;
  - V7 12/40 = 0,30, descritiva;
  - V8 31/50 = 0,62 (IC 0,48–0,74), **reprovada**; os 19 erros são NAO_E_FRASE;
  - V9 27/30 = 0,90, aprovada (26 MESMO, 1 TROCADO, 3 DIFERENTE).
- **Proposta CD05 v2 aprovada em 14/11 (opção A):** A1 `margem_pagina`, A2 `curta` (< 7 palavras), A3 (S.A., Ltda., Cia. e Sec. não são pontuação final), instrução revisada da pergunta B e amostra nova de 50 (semente 20261114 + 8). V6, V7 e V9 são herdadas da v1. Trava: se a A2 retirar mais de 5% dos caracteres narrativos de G1/G2, volta ao usuário.
- **A1, revisão 2.1.0 (aprovada depois do diagnóstico):** chave em ≥ 3 páginas **e** em mais de 40% das páginas com texto (mais de 70% se o documento tem menos de 6 páginas), sem posição. Os limiares vêm da dedoc, que implementa Lin (2003).
- **Diagnóstico** (`registros/2026-11-14/diag_cd05_v2_a1_r2/`):
  - narrativa de G1/G2: 130.049 unidades com a A1 aprovada e 132.654 com a A1 por cobertura;
  - documentos afetados: de 500 para 154;
  - A2: 2,5%;
  - documentos principais sem narrativa: 51 → 80, por causa da A2;
  - na rodada 1 da V8, as variantes deram resultado idêntico.
- **Arquivos:**
  - `registros/2026-11-14/cd05_v2_r210/cd05_selecionar_segmentar_fnet.py`: revisão 2.1.0, sha 695096c0…; self-test aprovado no Claude e na VM;
  - a 2.0.0 (sha ea570667…) fica em `cd05_v2/`, como registro;
  - página de rotulagem: `cd05_v2/modelo_cd05.html` (846803…) e `gerar_html_cd05.py` (251628f3…), com `--titulo` e `--arquivo`. Na VM: `gerador/modelo_cd05_v2.html` e `gerar_html_cd05_v2.py`.
- **A chave das amostras** (`cd05_auditoria_chave.csv`) fica só no projeto WSL até o fim da rotulagem. Não copiar para o espelho.
## CD03 — coletor FNET (11/11, concluído)
- Script vigente: v1.3 (sha 937a9fdb…).
- Publicação `cd03_v1`: 21 CNPJs; 9.973 documentos, dos quais 4.582 em D1.
- Camada bruta: 4.604 originais, 3,39 GB. O FNET não tem documentos antes de jun/2016.
- Exclusões de identidade em `config/cd03_decisoes_identidade.csv`: KISU11 × 65.923.811/0001-00 e TRXF11 × 63.134.454/0001-75.
- O inventário traz `descricaoStatus` e `modalidade`:
  - AC = Ativo com visualização (4.170);
  - IC = Inativo com visualização (241);
  - CC = Cancelado com visualização (171);
  - modalidades AP (apresentação), RE (reapresentação espontânea) e RC (reapresentação por exigência).

## CD04 — extrator de texto (12–13/11, concluído)
Script vigente: `scripts/cd04_extrair_texto_fnet.py` v2, revisão 2.0.0 (sha 207e25d2…). As versões anteriores estão em `archive/CD04_R01_20261112/` e `archive/CD04_R02_20261112/`.

**`cd04_v1`:**
- 4.582 documentos: OK 4.181, PARCIAL 241, PRECISA_OCR 154, ESTRUTURADO 6.
- 1.628 páginas para OCR.
- V2, rodada 2: 26/30 COMPLETO, com Wilson de 0,703 a 0,947. A rodada 1 foi invalidada.
- V4: revocação de 0,917.

**`cd04_v2`, com OCR Tesseract 5.3.4 `por`:**
- **V3:** CER mediana limpa de 1,36% e limiar de confiança 87, pelo J de Youden com "aceitável" = CER ≤ 10%, corte escolhido depois de um piloto.
- **OCR:** 836 páginas aceitas e 792 rejeitadas.
- **Documentos:** PRECISA_OCR caiu de 154 para 37. A entrada no CD02 subiu para 4.535, das quais 164 com OCR.
- **V5 (`cd04_v2_auditoria_v5`):** 29/30 COMPLETO (0,967), com Wilson de 0,833 a 0,994. APROVADO.
- **Para o script 25:** os títulos com letras separadas no texto nativo ("P E R G U N T A S") precisam ser tratados na limpeza.
- **Para os scripts 25–27:** usar `cd04_documento_fii` para o vínculo com o FII.

## CD05 — seleção, versões e segmentação (proposta aprovada e implementada em 13/11)

Arquivos: `registros/2026-11-13/PROPOSTA_CD05_selecao_corpus_sentimento_v1.md` e `referencias_cd05.bib`. Diagnóstico em `diag_selecao_d1/`.

**Decisões:**
- **S1 — grupos.**
  - Principal: G1 (Relatórios) e G2 (Fato Relevante e Comunicado ao Mercado).
  - Sensibilidade: G3 (Assembleia e Atos do Administrador) e G5 (Outras Informações / Outros Documentos).
  - Fora da análise de sentimento: G4 (Aviso aos Cotistas, Rentabilidade e Perfil do Fundo), por ser numérico.
- **S2 — versões.** Cada documento vale como safra (*vintage*) a partir da sua `dataEntrega`, sem filtrar pelo status atual. As versões formam uma família (CNPJ + categoria + tipo + espécie + data de referência) que conta uma vez em cada data *t*. Sensibilidade: sem os cancelados.
- **S3 — frases.** Cada documento é segmentado em frases, com marcas calculadas só com documentos anteriores:
  - repetida no mesmo FII;
  - padrão entre pelo menos 3 outros FIIs;
  - tabela ou número;
  - título.

  Isso dá duas variantes por documento: nível e novidade.
- **S4 — CD02.** Ativar `fnet_cd04_v2` em `config/fontes_textuais.yaml` e fazer o CD02 receber os 4.535 documentos. A seleção fica em tabelas do CD05. A integração ao painel depende da revisão do 27.

**Validações:**
- V6: no máximo 10% de frases avaliativas entre 40 frases marcadas como "padrão entre FIIs".
- V7: composição de 40 frases repetidas no FII, só descritiva.
- V8: pelo menos 90% de frases inteiras em 50 unidades segmentadas.
- V9: pelo menos 90% de ligações corretas em 30 pares de versões.

**Implementação** (`scripts/cd05_selecionar_segmentar_fnet.py`: revisão 1.0.0 instalada em 13/11; revisão 1.0.1, sha 74153000…, instalada e publicada em 14/11):
- **Saídas em `cd05_v1`:**
  - `cd05_documentos_selecao.parquet`: grupo, uso, família, validade e contagens;
  - `cd05_frases.parquet`: unidades e marcas;
  - resumo por grupo;
  - auditoria cega: planilha, chave e instruções.
- **Estágio `avaliar`:** V6–V9, publicado em `cd05_v1_auditoria` (14/11).
- **Refinamentos de implementação, comunicados ao usuário:**
  - marca `fragmento`;
  - título também para unidades em caixa alta e para itens curtos;
  - junção de linha longa de prosa;
  - marca descritiva `repetida_doc`;
  - limiar de semelhança de 0,5 em 5-shingles [broder1997resemblance];
  - V7 sem sobreposição com a V6.
- **Config do CD02:** nova `config/fontes_textuais.yaml`, com `fnet_cd04_v2` e `ativo: true` (sha 8e6f638b…). A anterior (sha cb44eafe…) vai para `archive/CD02_CFG_R01_20261113/`.
- **Página de auditoria:** `modelo_cd05.html` e `gerar_html_cd05.py`, em `$P3` e em `gerador/` na VM.

**Prévia de 13/11 (nada publicado):**
- **Documentos:** principal 2.720, sensibilidade 1.155, fora do sentimento 660, fora do CD02 47.
- **Unidades:** 1.019.784; 239.457 narrativas e 78.747 novas.
- **Por documento, na mediana:** G1 com 73 narrativas e 17 novas; G2 com 8 e 5.
- **Versões:** 257 reapresentações, das quais 254 ligadas.
- **Populações da auditoria:** V6 2.922, V7 120.235, V8 171.296, V9 254.
- **CD02:** 4.535 ocorrências, 4.398 canônicos.

**Diagnóstico das versões** (`diag_cd05_versoes.py`, saída em `$P3/diag_cd05_versoes/`):
- os 25 pares com semelhança abaixo de 0,5 estão certos: são o mesmo documento ou um arquivo trocado, com a anterior IC/CC e versão n+1;
- 3 erros nos 9 casos com várias candidatas;
- 1 caso sem ligação possível: TRXF11 199944, porque a data de referência mudou.
