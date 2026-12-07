# PROPOSTA CD07b — Coleta de notícias em portais sobre FIIs e organização do dataset de sentimento (v2)

- **Data:** 20/11/2026, 16h40. **Substitui a v1** (`PROPOSTA_CD07b_coleta_portais_zenodo_v1.md`, mesmo dia), que fica guardada como registro.
- **Situação:** proposta. Nada foi implementado nem coletado. Só vale com "aprovado" ou "ok" do usuário.
- **Antecedentes:**
  - diretrizes de 08/11 (`documentacao/DIARIO_TECNICO_DOUTORADO_GILBERTO_2026-11-08.md`, seção 1, itens 1 a 9, e propostas P1–P18);
  - CD07 (regras N5, validações N6, decisão D2, aprovadas em 15/11) e sondagem CD07a (15/11);
  - decisões de 20/11 (registro P2, seção N8h).
- **Citações:** chaves `[chave]` de `referencias_corpus_textual.bib` (Parte 1) e `referencias_corpus_textual_p2.bib` (Parte 2). Níveis: [IS] Information Sciences, [Elsevier], [outro], [preprint].

---

## 0. O que mudou da v1 para a v2

| Ponto | v1 (errado ou incompleto) | v2 (conforme o combinado) |
|---|---|---|
| Meta de 200 | Dada como requisito novo, só de notícias, sem somar o FNET | Diretriz 2 de 08/11: **pelo menos 200 documentos associados por FII**, de todas as fontes (FNET, relatórios, notícias e datasets), sem inflar a contagem com o mesmo conteúdo repetido. Meta agregada: 69.200 associações. É meta de cobertura, não resultado garantido |
| Período | Ago/2016 a nov/2026 | **Janela do painel:** 04/01/2010 a 10/08/2026 no `config`, ou seja, 866 sextas-feiras (W-FRI) de 08/01/2010 a 07/08/2026 |
| Zenodo | Depósito ao fim da coleta, com embargo | **Depósito só depois da autorização do orientador.** Primeiro o dataset fica pronto e é usado nas implementações do artigo; depois vem o depósito, e o DOI é citado no artigo |
| Saída | Pacote do Zenodo como destino | **Dataset organizado para os scripts 24–27** (vínculo, sentimento e integração ao painel), entrando pelo CD02 como o FNET |
| Hashes | Dois (bruto e normalizado) | **Três** (original, extraído e normalizado), como pede a P2 |
| Fundos da análise | Amostra completa como principal | Como o orientador sugeriu: análise principal nos fundos com informação, com comparação pareada com e sem sentimento (seção 7) |
| "Graciano" | Nome conforme a transcrição do áudio | É **Glaciano**: o núcleo herdado (scripts 00–23 e o artigo dele) |

## 1. Objetivo dentro do projeto

- **Para que serve o dataset:** o artigo do doutorado vai testar a **contribuição incremental do sentimento textual** (decisão editorial de 30/10). Isso exige um dataset de sentimento por FII e semana, integrado ao painel W-FRI pelo mesmo protocolo do núcleo:
  - disponibilidade *as-of*, com defasagem mínima de uma semana;
  - walk-forward expansivo de 260/52/52 semanas, com passo de 52 e embargo;
  - comparação no mesmo suporte, com e sem sentimento.
- **Para a qualificação:** o usuário precisa desse dataset pronto e documentado.
- **Ordem de trabalho:**
  1. dataset completo;
  2. uso nas implementações do artigo;
  3. autorização do orientador;
  4. depósito no Zenodo;
  5. DOI citado no artigo.
- **Onde esta proposta entra:** ela cobre a parte das notícias (portais e datasets prontos) e a contagem conjunta da meta de 200. O FNET já tem CD03 a CD05, e o padrão-ouro está no CD06.

## 2. Regras que esta proposta segue

**Diretrizes de 08/11:**

| Diretriz | Como a CD07b atende |
|---|---|
| 1. Universo: os 346 FIIs do U0_26_13, sem mudar a elegibilidade semanal | O vínculo é feito só com os 346; outros tickers ficam marcados como "fora do U0" (P8) |
| 2. Meta de 200 documentos associados por FII | Seção 7 |
| 3. Fontes: FNET, relatórios, notícias especializadas e datasets públicos; o X não é obrigatório se for pago | Portais (seção 3) e datasets prontos (E8) |
| 4. Preservação integral, com hash, URL, fonte, data de publicação, data comprovada de disponibilidade, versão, data de coleta e permissões | WARC com o original, texto extraído e texto normalizado, cada um com sha256; manifesto com todos esses campos (seção 9) |
| 5. `available_at` auditável; nunca usar a data de coleta atual como disponibilidade histórica; defasagem mínima de uma semana | Seção 5 |
| 6. Fundo com vários nomes históricos e documento ligado a vários FIIs, sem *fuzzy matching* | Ticker exato e nome exato do cadastro histórico (CD01/CD03), válido na data e com contexto de FII por perto; um documento pode ter vários vínculos |
| 7. Notícias e relatórios analisados separadamente | Variável `tipo_fonte` (fnet, noticia, dataset) e gênero notícia × opinião; os indicadores saem por tipo (P17) |
| 8. Comparação A1–A4 de PLN | Fica no script 26; esta proposta só entrega o corpus |
| 9. Controle de mudanças | Esta proposta segue o formato e só é instalada com aprovação |

**Propostas P1–P18 que esta coleta atende:**
- **P1:** identidade do documento separada da ocorrência de coleta;
- **P2:** original e três hashes;
- **P3:** duplicata, republicação e versão sob a mesma URL;
- **P4:** data de publicação e data de atualização em campos separados;
- **P5:** fuso, precisão e evidência da data por fonte;
- **P6:** manifestos com hashes;
- **P7:** nomes com validade histórica;
- **P8:** universo dos 346;
- **P10:** marca que distingue vínculo detectado de vínculo conferido;
- **P14:** critério de relevância fixado antes da inferência;
- **P17:** indicadores por fonte e por tipo.

**Regras da CD07 e dos dados:**
- **D2:** os textos ficam só no arquivo privado do projeto;
- **N5:** duplicatas comparadas só com textos anteriores; peso por fonte;
- **N6:** validações pré-registradas;
- **dados:** sem `--write`, só prévia; publicação em pasta nova, sem sobrescrita; camada bruta só com acréscimos.

## 3. Fontes (decisão E1)

- **Sites enviados pelo orientador:**
  - Suno Notícias (tag de FIIs, 451 páginas de 10 notícias) [suno_tag_fii2026];
  - InfoMoney;
  - Money Times.
- **Clube FII, área de comunicados:** se republicar documentos do FNET, entra só como conferência cruzada com o FNET, para não contar o mesmo documento duas vezes (diretriz 2). O fórum fica fora.
- **Candidatos, a confirmar na fase 1 (seção de FIIs sem login):** Valor, Exame, E-Investidor, FIIs.com.br, Funds Explorer e Seu Dinheiro.
- **Período:** desde 2010, ou desde o início do arquivo de cada portal, se for posterior. A fase 1 mede a data de início de cada fonte. As semanas anteriores ao início de uma fonte ficam como "sem cobertura" daquela fonte, nunca como zero.
- **Fora:** áreas de assinante ou com login, fóruns, comentários e relatórios pagos.
- **Opções:**
  - **E1a:** só os sites do orientador.
  - **E1b (recomendada):** os sites do orientador mais os descobertos na fase 1, com a lista **congelada antes da fase 2**. Combinar fontes com peso por fonte melhora a medida [gao2022multiplenews, IS], e a cobertura de uma única fonte não é aleatória [fang2009media, outro].

## 4. Fases e portões

### Fase 1 — Índice de manchetes (sem baixar o corpo das notícias)
- Descobrir as URLs pelos sitemaps, feeds e páginas de tag ou de arquivo de cada portal.
- Guardar as listagens e os sitemaps em WARC, com sha256.
- Para cada notícia, registrar:
  - URL canônica;
  - título;
  - data declarada;
  - seção;
  - tickers no título e na URL.
- **Relatório de cobertura conjunta por FII:** documentos do FNET (já no CD05) mais as notícias do índice, separados por tipo, contra a meta de 200.
- **Portão G1:** o usuário vê:
  - a cobertura por FII e por semana elegível;
  - a data de início de cada fonte;
  - a estimativa de tempo e de espaço.

  A lista de fontes é congelada, e só então começa a fase 2.

### Fase 2 — Texto completo
- **Entram:** as notícias que citem ticker de um dos 346 FIIs no título ou na URL, ou que estejam numa seção ou tag de FIIs.
- **Cada página:**
  - é guardada em WARC (pedido, resposta e horário UTC) [warc_iso28500];
  - recebe três sha256: original, texto extraído e texto normalizado;
  - passa pela extração do texto e das datas de publicação e de atualização (E3).
- **Vínculo no corpo:** ticker exato, ou nome exato do cadastro histórico com contexto de FII. O vínculo fica marcado como "detectado" até ser conferido (P10).
- **Portão G2:** V-N2, V-N6 e V-N7 aprovadas antes de qualquer publicação interna.

### Fase 3 — Consolidação e entrega ao pipeline
- **Duplicatas e sindicação entre portais:** por hash e shingles, comparando só com textos anteriores (N5.3).
- **Conferência com o FNET:** notícia que só reproduz um documento do FNET recebe a marca de repetição (V-N4).
- **Gênero:** notícia × opinião (N5.4).
- **Publicação interna e cobertura final por FII:** seção 8.
- **Pacote do Zenodo:** montado, mas **não depositado** (seção 9).

## 5. Data de disponibilidade (decisão E4, altera a regra N5.1 só para notícias raspadas)

**O problema:** a diretriz 5 proíbe usar a data de coleta atual como disponibilidade histórica, e uma notícia de 2019 raspada hoje tem captura em 2026. É preciso uma data comprovada.

**Opções:**
- **E4a (recomendada): data declarada, validada por evidência independente.**
  - `available_at` = data de publicação declarada pela página [barbaresi2020htmldate, outro], mais a defasagem de uma semana do painel.
  - **Validação V-N3', pré-registrada agora:**
    - amostra de 200 notícias, estratificada por fonte e ano;
    - para cada uma, a evidência independente mais antiga de que ela existia: primeira captura no Wayback, CC-NEWS ou GDELT, da própria notícia ou de uma listagem que a contenha;
    - critério: entre as que tiverem evidência, pelo menos 90% com evidência até 7 dias depois da data declarada, com limite inferior de Wilson de pelo menos 0,85;
    - se o critério falhar, a análise principal usa só as notícias com evidência, datadas por ela.
  - **Sensibilidade:**
    - só as notícias com evidência;
    - sem as notícias com marca "atualizado em".
  - **Base:** a página pode ter sido editada depois de publicada, e vale o princípio das safras em tempo real [croushore2001realtime, Elsevier]; datar páginas da web é difícil [salaheldeen2013carbon, outro].
- **E4b:** só notícias com evidência independente. É mais rigorosa, mas perde cobertura nos portais pouco arquivados.
- A opção da v1 de usar a data declarada sem validação foi retirada, porque contraria a diretriz 5 (data **comprovada**).

**Coleta daqui para frente (opcional):** uma rodada semanal das listagens a partir de agora dá data de captura real para o período depois da janela atual.

## 6. Extração do texto e da data (decisão E3)

- **E3a: BeautifulSoup e lxml**, já travados na fase A, com regras por site. Não exige pacote novo, mas cada mudança de layout quebra uma regra.
- **E3b (recomendada): trafilatura (texto) e htmldate (datas de publicação e de atualização)**, com versões travadas em `requirements_cd07b.lock.txt` e instalação num passo separado, com aprovação. Regras por site entram só onde a V-N6 falhar.
  - **Base:** numa comparação independente de 14 extratores em 3.985 páginas, Readability, Trafilatura e DOM Distiller foram os mais robustos [bevendorff2023extraction, outro]; ver também [barbaresi2021trafilatura; barbaresi2020htmldate].
- **Information Sciences e Elsevier:** nenhum artigo pertinente encontrado sobre extração de texto da web.

## 7. Meta de 200 documentos associados por FII (decisão E5)

**Como contar** (diretriz 2 de 08/11):
- documentos de **todas as fontes**:
  - FNET, nos grupos usados em alguma medida de sentimento (G1, G2, G3 e G5 do CD05; o G4, numérico, fica fora);
  - notícias dos portais;
  - datasets prontos incorporados;
- **sem duplicação:**
  - versões de um mesmo documento do FNET contam uma vez (família do CD05);
  - a mesma notícia em vários portais conta uma vez;
  - a notícia que republica um documento do FNET não conta de novo;
- um documento ligado a vários FIIs conta uma vez para cada um, como associação documento–FII. A soma das metas é 69.200 associações;
- dentro da janela do painel (04/01/2010 a 10/08/2026);
- **o total é contado junto, mas a medida de sentimento fica separada por tipo** (diretriz 7): a contagem conjunta serve à meta de cobertura, não mistura a voz dos gestores com a da imprensa.

**O que já se sabe:**
- **No piloto do FNET (20 FIIs estratificados por segmento, coorte e liquidez):** os grupos G1, G2, G3 e G5 somam 3.875 documentos, cerca de 190 por fundo em média, antes de juntar versões. A distribuição é desigual: fundos antigos e grandes passam de 200, e fundos listados há pouco não chegam lá com nenhuma fonte.
- **Nos 346:**
  - cada fundo é elegível, em média, em 254 das 866 semanas (87.851 ÷ 346);
  - 308 fundos só ficam elegíveis a partir de jun/2016;
  - 200 documentos espalhados ao acaso pelas semanas elegíveis dariam documento em cerca de 55% delas (Poisson). Como documentos se concentram em eventos, a cobertura real é medida diretamente (V-N8).
- **Notícias sozinhas:** pela Suno, cerca de 13 por fundo. Por isso a meta depende sobretudo do FNET, e o FNET ainda precisa ser levado aos 346 fundos (pendência 9 do estado: cerca de 30 mil páginas de OCR).

**Opções:**
- **E5a (recomendada, alinhada à sugestão do orientador de 19/11):**
  - **análise principal** nos fundos que atingem a meta de 200;
  - **comparação pareada** com e sem sentimento nesse mesmo suporte e no mesmo walk-forward. Assim, o teste do ganho incremental não é afetado por quais fundos entraram;
  - **robustez** na amostra completa dos 346: os fundos abaixo da meta recebem o sinal setorial e a contagem de documentos como variável de atenção, além do indicador "sem cobertura";
  - **descrição** dos dois grupos (fundos que atingem a meta × os demais), porque a cobertura não é aleatória [fang2009media, outro]. Isso limita a generalização, e o artigo declara essa limitação.
- **E5b:** amostra completa como análise principal e o subconjunto com 200 ou mais como robustez.
- **V-N1:** passa a ser calculada nas semanas-FII elegíveis da janela do painel; o recorte original de 2017–2026 fica como comparação. É uma mudança feita antes de qualquer dado e registrada como tal.

## 8. Organização do dataset para o artigo (publicação interna)

- **Entrada no pipeline:** o corpus dos portais entra no CD02 como uma nova fonte, `portais_cd07b_v1`, do mesmo jeito que o `fnet_cd04_v2`. Assim, os scripts 25–27 tratam FNET e notícias pela mesma interface.
  - É preciso mudar o `config/fontes_textuais.yaml`. Essa mudança vai num bloco próprio, com a versão anterior arquivada pelo sha.
- **Publicações em `data/text_corpus/registry/`:**
  - `cd07b_indice_v1`: índice de manchetes, listagens e cobertura preliminar;
  - `cd07b_corpus_v1`: documentos (sem o HTML), com `tipo_fonte`, gênero, datas, versões, grupo de duplicata, três hashes e ponteiro para o WARC;
  - `cd07b_vinculos_v1`: associações documento–FII, com nível (ticker ou nome) e situação (detectado ou conferido);
  - `cd07b_cobertura_v1`: contagem conjunta por FII e por tipo contra a meta de 200, cobertura por semana elegível e comparação dos grupos.
- **Depois desta proposta,** com propostas próprias:
  - 26: modelo de sentimento, com comparação A1–A4 avaliada no padrão-ouro do CD06;
  - 27: integração *as-of* ao painel, com defasagem de uma semana, `NaN` quando não há texto e indicadores por fonte e por tipo.

## 9. Rastreabilidade e pacote do Zenodo (decisão E6)

**Arquivo privado (no projeto):**
- WARC por domínio e dia em `data/text_corpus/raw/portais/<dominio>/<AAAAMMDD>/*.warc.gz`, só com acréscimos;
- texto extraído e texto normalizado em parquet;
- log da coleta com sha256.

**Os três hashes:**
- **sha256 do original:** o conteúdo HTTP guardado no WARC;
- **sha256 do texto extraído:** a saída do extrator, antes de normalizar;
- **sha256 do texto normalizado:** Unicode NFC, espaços colapsados, sem HTML, título e corpo separados por uma linha. A definição é publicada, para que qualquer pessoa reproduza o hash.

**Manifesto:** uma linha por documento, com os campos da diretriz 4:
- id e fonte;
- URL;
- datas de publicação e de atualização;
- `available_at` e a evidência que o comprova;
- horário da coleta;
- versão;
- tickers e vínculos;
- tipo e gênero;
- grupo de duplicata;
- os três hashes;
- situação dos termos de uso do domínio.

O próprio manifesto tem sha256.

**Prova de data enquanto não há depósito:**
- ao fim de cada fase, o sha256 do manifesto é enviado ao orientador por e-mail ou WhatsApp, o que deixa um registro datado por terceiro sem publicar nada;
- opcionalmente, uma amostra de URLs é enviada ao Wayback no momento da captura.

**Pacote do Zenodo,** montado pelo subcomando `pacote-zenodo` e guardado em `data/text_corpus/release/zenodo_cd07b_v1/`. São 11 arquivos, sem textos (D2):
- `README.md`, a ficha do dataset [gebru2021datasheets];
- `manifesto_documentos.csv`;
- `cobertura_por_fii.csv`;
- `fontes.csv`;
- `dicionario_de_dados.csv`;
- `escores.csv`, numa versão posterior;
- `codigo/`;
- `SHA256SUMS.txt`;
- `CITATION.cff`;
- `LICENSE`;
- `metadados_zenodo.json`.

O pacote segue os princípios FAIR [wilkinson2016fair] e os limites do Zenodo [zenodo_help_upload].

**E6 (revista):**
- o pacote fica pronto no projeto, mas o **depósito só acontece com a autorização do orientador**, depois de o dataset ser usado nas implementações do artigo;
- o passo a passo do depósito (ORCID, DOI, visibilidade, 45 dias para trocar arquivos [zenodo_help_upload; zenodo_help_records]) fica para esse momento;
- não há decisão a tomar agora sobre embargo.

## 10. Boas práticas de coleta (decisão E7)

- **Ritmo:** uma conexão por domínio e pelo menos 5 s entre pedidos.
- **Pausas e paradas:**
  - pausa conforme o `Retry-After`;
  - parada após 5 respostas 429 ou 403 seguidas, ou após 10 timeouts seguidos.
- **O que não se faz:**
  - contornar bloqueios;
  - entrar em login ou área de assinante;
  - coletar comentários ou fórum.
- **Identificação:** user-agent com o nome do projeto e um contato escolhido pelo usuário.
- **Termos:** os termos de uso de cada domínio são registrados com a data de consulta (V-N5).
- **robots.txt:** **E7a (recomendada)** respeitar; **E7b** ignorar.
- **Base:** [krotov2020scraping, outro], [krotov2023bigwebdata, Elsevier], [brown2024scraping, preprint].
- A decisão de não pedir autorização é do usuário e do orientador e deve ser declarada no artigo. Isto não é parecer jurídico.

## 11. Validações (pré-registradas antes de qualquer coleta)

- **V-N1:** fração de semanas-FII elegíveis com notícia, na janela do painel, contra o limiar de 25%; o recorte de 2017–2026 vai como comparação.
- **V-N2:** precisão do vínculo de pelo menos 0,95 (Wilson de pelo menos 0,90) em 200 vínculos conferidos à mão.
- **V-N3':** validação das datas (seção 5).
- **V-N4:** fração de notícias que repetem o FNET.
- **V-N5:** tabela de fontes e termos completa.
- **V-N6:** qualidade da extração em 60 notícias por fonte estratificada: pelo menos 90% de textos completos e sem lixo (Wilson de pelo menos 0,80).
- **V-N7:** integridade: 100% dos arquivos batem com o `SHA256SUMS.txt`, e a releitura de 1% dos registros WARC confere os hashes.
- **V-N8:** cobertura conjunta por FII contra a meta de 200, por tipo de fonte e por semana elegível, com a comparação dos grupos.

## 12. Interfaces

- **Script novo:** `scripts/cd07b_coletar_portais.py`, revisão 1.0.0. Subcomandos:
  - `--self-test`;
  - `indexar`;
  - `coletar`;
  - `extrair`;
  - `vincular`;
  - `cobertura` (lê também as tabelas do CD05);
  - `publicar`;
  - `pacote-zenodo --versao 1.0.0`.

  Sem `--write`, cada subcomando só mostra a prévia.
- **Configuração:** `config/cd07b_fontes.yaml`.
- **Mudança no CD02:** entrada `portais_cd07b_v1` em `config/fontes_textuais.yaml`, instalada em bloco próprio.
- **Pacotes:** com E3b, trafilatura e htmldate travados em `requirements_cd07b.lock.txt`; com E3a, nenhum pacote novo.

## 13. Testes (self-test offline)

- **Páginas de exemplo:** listagem, notícia, "atualizado em", paywall, sitemaps e robots.txt.
- **WARC:** escrita e releitura; os três hashes se reproduzem.
- **Ritmo e paradas:** 429, 503 e timeouts.
- **Vínculo:**
  - fronteira do ticker;
  - nome histórico com validade e contexto;
  - documento com vários FIIs;
  - ticker fora do U0.
- **Contagem da meta:** versões do FNET contam uma vez; sindicação entre portais; republicação de documento do FNET; G4 fora.
- **Interface com o CD02:** o corpus dos portais é lido pelo leitor `local_parquet`.
- **Pacote:** manifesto e `SHA256SUMS.txt` conferem; nenhuma coluna de texto entra; nenhuma sobrescrita.

## 14. Riscos

- **Termos de uso:** a Suno e o Money Times proíbem reprodução, e o Money Times também proíbe coleta automatizada [moneytimes_termos2023].
  - **Riscos:** bloqueio ou pedido para parar.
  - **Mitigação:** ritmo baixo, nenhum texto redistribuído e parada ao primeiro pedido expresso.
- **Meta de 200:** depende sobretudo de levar o FNET aos 346 fundos. Fundos listados há pouco não atingem a meta com nenhuma fonte.
- **Início dos arquivos dos portais:** pode ser posterior a 2010, o que é relevante para os 38 fundos elegíveis antes de jun/2016.
- **Layout dos sites:** a V-N6 detecta quebras.
- **Volume:** estimativa grosseira de 30 a 80 mil notícias e 5 a 12 GB, a confirmar na prévia da fase 1.
- **Viés de seleção:** fundos com mais documentos são diferentes dos demais [fang2009media]; tratado na seção 7.

## 15. Decisões pedidas

| Código | Decisão | Recomendação |
|---|---|---|
| E1 | Fontes | E1b: sites do orientador mais os descobertos na fase 1, com a lista congelada antes da fase 2 |
| E3 | Extração | E3b: trafilatura e htmldate, com lock próprio e instalação separada |
| E4 | Data de disponibilidade | E4a: data declarada, validada por evidência independente (V-N3') |
| E5 | Meta de 200 e análise | E5a: contagem conjunta (diretriz 2); análise principal nos fundos que atingem a meta, com comparação pareada; amostra completa como robustez; V-N1 na janela do painel |
| E6 | Zenodo | Pacote pronto no projeto; depósito só com autorização do orientador (nada a decidir agora) |
| E7 | robots.txt | E7a: respeitar |
| E8 | Datasets prontos | Pedir acesso ao FinBERTimbau (pedido feito pelo usuário); FinBERT-PT-BR como teste externo; dataset de manchetes como série de mercado e como fonte da contagem; dataset traduzido fora |

Com a aprovação, o próximo passo é a revisão 1.0.0 com self-test, o bloco de instalação e a prévia da fase 1. Nada é baixado antes do portão G1.

## 16. Referências, por nível

- **Information Sciences:** [gao2022multiplenews]. Nada sobre extração de texto da web, documentação de datasets ou coleta na web.
- **Elsevier:** [krotov2023bigwebdata], [croushore2001realtime].
- **Outros:**
  - documentação e dados: [gebru2021datasheets], [wilkinson2016fair], [warc_iso28500];
  - extração: [bevendorff2023extraction], [barbaresi2021trafilatura], [barbaresi2020htmldate];
  - coleta na web: [krotov2020scraping];
  - datas e cobertura: [fang2009media], [salaheldeen2013carbon];
  - Zenodo: [zenodo_help_upload], [zenodo_help_records].
- **Preprint:** [brown2024scraping].
- **Dados e páginas:** [suno_tag_fii2026], [moneytimes_termos2023], [meier2026finbertimbau].
