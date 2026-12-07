# Registro metodológico para o artigo — Parte 2: notícias e opiniões (frente aberta em 15/11/2026)

- **Atualizado em:** 15/11/2026, fim da manhã (CD07 aprovada na direção; D2 aprovada pelo usuário; proposta do script CD07a escrita, aguardando aprovação).
- **Relação com a Parte 1:** a Parte 1 (`REGISTRO_METODOLOGICO_ARTIGO.md`) cobre o FNET, de CD01 a CD06. Esta Parte 2 cobre as fontes de imprensa e opinião. As duas usam a mesma bibliografia (`referencias_corpus_textual.bib`) e as mesmas regras de governança (seção 1 da Parte 1). O registro foi dividido porque a Parte 1 ficou grande demais para ser lida inteira de uma vez.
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

## N9. Pendências desta frente

- [x] D1, D2 e D5 da proposta CD07 (15/11). D3 entrou na proposta CD07a como E3.
- [x] Proposta `CD07a_sondagem_noticias_v1` aprovada em 15/11 (E1–E5 como recomendado). Revisão 1.0.0 implementada e testada.
- [ ] Instalação no WSL (self-test com o CD01 real), prévia e, depois de conferida, execução com `--write`. Módulos:
  - **M1:** GDELT traduzido, 1 arquivo por semana, cerca de 4 GB;
  - **M2:** CC-NEWS em fluxo, orçamento de 20 GB, guarda ponteiros e não texto;
  - **M3:** Wayback, datas de captura;
  - **M4:** notícias da CVM;
  - **M5:** inventário e contagem em datasets.
- [ ] Opcional (D4): pedido de acesso acadêmico ao Infini-News, feito pelo usuário.
- [ ] Confirmar com a EBC o uso de textos da Agência Brasil em pesquisa.
