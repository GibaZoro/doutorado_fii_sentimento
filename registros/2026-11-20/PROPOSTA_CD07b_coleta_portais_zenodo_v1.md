# PROPOSTA CD07b — Coleta de notícias em portais sobre FIIs, com rastreabilidade e pacote para o Zenodo (v1)

- **Data:** 20/11/2026
- **Situação:** proposta. Nada foi implementado nem coletado. Só vale com "aprovado" ou "ok" do usuário.
- **Antecede:** CD07 (regras N5, validações N6 e decisão D2, aprovadas em 15/11) e sondagem CD07a (15/11). Decisões de 20/11 na seção N8h do registro P2.
- **Citações:** chaves `[chave]` dos arquivos `referencias_corpus_textual.bib` (Parte 1) e `referencias_corpus_textual_p2.bib` (Parte 2). Nível de cada referência: [IS] Information Sciences, [Elsevier], [outro], [preprint].

---

## 0. Resumo em cinco linhas

1. A coleta passa a incluir portais sobre FIIs (Suno, InfoMoney, Money Times e outros), sem pedido de autorização, conforme a orientação do orientador e a decisão do usuário de 20/11.
2. Ela é feita em três fases, com um portão de decisão entre elas: **(1)** índice de manchetes; **(2)** texto completo guardado em WARC, com sha256; **(3)** vínculo, duplicatas e pacote do Zenodo.
3. A meta de **200 notícias por FII** é medida na fase 1, antes de qualquer texto ser baixado.
4. O pacote do Zenodo traz manifesto, hashes, metadados e documentação, **sem os textos** (regra D2).
5. Há uma alteração de regra a decidir: a data de disponibilidade (`available_at`) das notícias antigas (seção 5).

## 1. Problema

- **A CD07a mostrou que as fontes abertas não bastam.** Só cerca de 0,08% das semanas-FII têm notícia, e os portais especializados não estão nos arquivos abertos (registro P2, seção N8d).
- **O que foi decidido em 20/11** (registro P2, seção N8h):
  - o orientador quer coletar tudo o que for possível;
  - o usuário decidiu não pedir autorização aos portais;
  - o orientador exige sha256 de todos os documentos e quer registrar o dataset no Zenodo;
  - o usuário fixou a meta de pelo menos 200 notícias ou páginas por FII.
- **Duas questões que as regras atuais não cobrem:**
  - **Data de disponibilidade.** Uma notícia de 2019 raspada hoje tem data de captura de 2026. Pela regra N5.1 (`available_at` = captura), ela não poderia entrar no painel histórico. É preciso uma regra nova (seção 5).
  - **Publicação.** É preciso definir o que vai para o Zenodo sem publicar os textos dos veículos (seção 8).

## 2. Regras já aprovadas que esta proposta segue

- **D2:** os textos ficam só no arquivo privado do projeto. O pacote público leva links, localização, hashes, datas e escores.
- **N5:**
  - vínculo por ticker válido na data, e nome do fundo só com contexto de FII por perto (regra da N8d);
  - duplicatas comparadas só com textos anteriores;
  - gênero notícia × opinião;
  - lacuna antes de 2016 marcada como "sem cobertura", nunca como zero;
  - peso por fonte.
- **N6:** as validações V-N1 a V-N5. A V-N3 é ajustada na seção 5 e há validações novas na seção 10.
- **Dados:**
  - sem `--write`, só prévia;
  - publicação em pasta nova, sem sobrescrita;
  - camada bruta só recebe acréscimos;
  - manifestos com sha256;
  - defasagem mínima de uma semana no painel (`lag_min_semanas = 1`, regra de 08/11).

## 3. Fontes (decisão E1)

**Ponto de partida, os sites enviados pelo orientador:**
- **Suno Notícias:** a tag de FIIs tem 451 páginas de 10 notícias, com tickers nos títulos [suno_tag_fii2026];
- **InfoMoney:** página "tudo sobre" fundos imobiliários. A paginação ou o sitemap serão descobertos na fase 1;
- **Money Times:** tag de fundos imobiliários;
- **Clube FII, área de comunicados:** a página não pôde ser lida, e provavelmente republica documentos do FNET. Se for isso, entra só como conferência cruzada com o FNET, não como notícia, para não contar o mesmo documento duas vezes. O fórum fica fora.

**Candidatos a acrescentar,** a confirmar na fase 1 (seção de FIIs acessível sem login):
- domínios financeiros que já apareceram na CD07a: Valor, Exame e E-Investidor;
- outros portais com seção de FIIs: FIIs.com.br, Funds Explorer (notícias) e Seu Dinheiro, entre outros.

**Fica fora:** áreas de assinante ou com login, fóruns, comentários e relatórios pagos.

**Opções:**
- **E1a:** só os sites enviados pelo orientador.
- **E1b (recomendada):** os sites do orientador mais os descobertos na fase 1. A lista é **congelada antes da fase 2**, para que nenhuma fonte seja escolhida depois de ver o resultado.
  - **Base:** combinar várias fontes de notícia com peso por fonte melhora a medida [gao2022multiplenews, IS]. A cobertura de uma única fonte não é aleatória [fang2009media, outro].

## 4. Fases e portões

### Fase 1 — Índice de manchetes (sem baixar o corpo das notícias)
- Descobrir as URLs pelos sitemaps declarados no robots.txt, por feeds e pelas páginas de tag ou de arquivo de cada portal.
- Guardar as páginas de listagem e os sitemaps em WARC, cada um com sha256. Eles também são documentos da coleta.
- Para cada notícia, registrar:
  - URL canônica;
  - título;
  - data declarada (da listagem ou do sitemap);
  - seção;
  - tickers no título e na URL.
- **Saída:** o índice e um relatório de cobertura por FII e por FII-semana, contando só título e URL.
- **Portão G1:** o usuário vê a cobertura por FII e a estimativa de tempo e de espaço. A lista de fontes é congelada. Só então começa a fase 2.

### Fase 2 — Texto completo
- **Entram:** as notícias do índice que citem ticker de FII no título ou na URL, ou que estejam numa seção ou tag de FIIs (essas podem citar o fundo só no corpo).
- **Cada página:**
  - é guardada em WARC, com o pedido, a resposta completa e o horário UTC [warc_iso28500];
  - recebe o sha256 do conteúdo bruto;
  - passa pela extração do texto e da data (decisão E3);
  - recebe o sha256 do texto normalizado, definido na seção 8.1.
- **Vínculo no corpo:** pelo ticker; o nome do fundo só conta com contexto de FII por perto.
- **Portão G2:** as auditorias V-N2, V-N6 e V-N7 (seção 10) passam antes de qualquer publicação.

### Fase 3 — Consolidação e pacote
- **Duplicatas e sindicação:** a mesma notícia em vários portais, encontrada por hash e shingles (N5.3).
- **Gênero:** notícia × opinião (N5.4).
- **Cobertura final por FII:** relatório da meta de 200 (seção 7).
- **Pacote do Zenodo:** seção 8.

## 5. Data de disponibilidade das notícias raspadas (decisão E4, altera a regra N5.1)

**O problema.** A regra N5.1 usa a data de captura porque a página pode ter sido editada depois de publicada [croushore2001realtime, outro], e datar páginas da web é difícil [salaheldeen2013carbon, outro]. Numa coleta feita hoje, porém, a data de captura de toda notícia antiga é 2026, e nenhuma serviria ao painel histórico.

**Opções:**
- **E4a (recomendada): data declarada, validada por evidência independente.**
  - `available_at` = data de publicação declarada pela página (metatags ou extração de data [barbaresi2020htmldate, outro]), mais a defasagem de uma semana que o painel já aplica.
  - **Validação (V-N3', pré-registrada agora):**
    - amostra estratificada de 200 notícias, por fonte e ano;
    - para cada uma, procura-se a evidência independente mais antiga de que ela existia: a primeira captura no Wayback, no CC-NEWS ou no GDELT, da própria notícia ou de uma página de listagem que a contenha;
    - entre as que tiverem evidência, mede-se a proporção com evidência até 7 dias depois da data declarada;
    - se essa proporção for ≥ 0,90, com limite inferior de Wilson ≥ 0,85, a data declarada vale na análise principal;
    - se não for, a análise principal usa só as notícias com evidência independente, datadas pela evidência.
  - **Sensibilidade:**
    - só notícias com evidência independente;
    - sem as notícias com marca "atualizado em", porque o texto guardado pode ser uma versão posterior.
- **E4b:** usar só notícias com evidência independente. É mais rigorosa, mas perde cobertura, sobretudo nos portais pouco arquivados.
- **E4c:** só a data declarada, sem validação. Não recomendada: o revisor não teria como conferir a data.

**Coleta daqui para frente (opcional):** uma rodada semanal das listagens a partir de agora dá data de captura real, sem depender da data declarada. Isso serve para um teste fora da amostra no período futuro.

## 6. Extração do texto e da data (decisão E3)

- **E3a: BeautifulSoup e lxml**, que já estão na trava da fase A, com regras por site e metatags.
  - Não exige pacote novo.
  - Exige mais manutenção, porque cada mudança de layout quebra a regra do site.
- **E3b (recomendada): trafilatura para o texto e htmldate para a data,** com versões travadas num lock próprio (`requirements_cd07b.lock.txt`). Regras por site entram só onde a auditoria V-N6 falhar.
  - **Base:**
    - uma comparação independente de 14 extratores em 3.985 páginas aponta Readability, Trafilatura e DOM Distiller como os mais robustos, e mostra que os modelos neurais foram mal [bevendorff2023extraction, outro];
    - o autor da trafilatura relata desempenho superior ao de outras ferramentas abertas [barbaresi2021trafilatura, outro];
    - a htmldate extrai a data original e a de atualização [barbaresi2020htmldate, outro].
  - **Pacote novo:** a instalação fica num passo separado, com aprovação. Nenhum outro script muda.
- **Information Sciences e Elsevier:** nenhum artigo pertinente encontrado sobre extração de texto da web. As referências da Parte 1 [kohlschutter2010boilerplate; leonhardt2020boilernet] são de conferência.

## 7. Meta de 200 notícias por FII (decisão E5)

**Como contar:**
- notícias distintas, já sem duplicatas, que citam o FII pelo ticker ou pelo nome com contexto;
- em todas as fontes, de 2016 a 2026;
- os documentos do FNET são contados à parte e **nunca somados**.

**Relação com a V-N1:**
- de ago/2016 a nov/2026 são cerca de 537 semanas. Com 200 notícias espalhadas ao acaso, a média é 0,37 por semana, e cerca de 31% das semanas teriam notícia (aproximação de Poisson). A meta de 200 está, portanto, em linha com o limiar de 25% da V-N1;
- para um fundo listado há cerca de 280 semanas, as mesmas 200 notícias dariam cerca de 51% das semanas;
- notícias se concentram em eventos, então a fração real de semanas tende a ser menor. A V-N1 é medida diretamente.

**Viabilidade, estimativa grosseira:** a Suno tem cerca de 4.500 notícias de FIIs. Dividido pelos 346 fundos, isso dá cerca de 13 por fundo. A meta deve ser alcançada pelos fundos grandes e dificilmente pelos pequenos. A fase 1 mede isso antes de baixar textos.

**Opções:**
- **E5a (recomendada): meta de cobertura, não critério de inclusão.**
  - Fundos com 200 ou mais notícias recebem sinal por fundo.
  - Fundos abaixo disso recebem o sinal setorial e a contagem de notícias como variável de atenção, como já prevê a V-N1.
  - O relatório por fundo compara as características dos dois grupos, porque a cobertura de mídia não é aleatória [fang2009media, outro].
- **E5b:** critério de inclusão, em que só fundos com 200 ou mais entram na parte de notícias. É mais simples, mas cria viés de seleção para os fundos grandes e líquidos.
- **E5c:** completar com FNET ou com os comunicados do Clube FII para chegar a 200. **Não recomendada:** mistura a voz dos gestores com a da imprensa, que são construtos diferentes, e conta o mesmo documento duas vezes.

## 8. Rastreabilidade e pacote do Zenodo (decisão E6)

### 8.1 O que fica no projeto (privado)
- **Páginas brutas:** WARC por domínio e por dia, em `data/text_corpus/raw/portais/<dominio>/<AAAAMMDD>/*.warc.gz`, só com acréscimos. Cada registro guarda URL, horário UTC, cabeçalhos e conteúdo [warc_iso28500].
- **Texto extraído:** em parquet, com o sha256 do texto normalizado.
  - **Normalização:** Unicode NFC, espaços colapsados, sem HTML, título e corpo separados por uma linha.
  - A definição vai publicada para que qualquer pessoa reproduza o hash.
- **Log da coleta:** pedidos, status HTTP, pausas e erros, também com sha256.

### 8.2 O que vai para o Zenodo (público)

| Arquivo | O que é | Para quê |
|---|---|---|
| `README.md` | Datasheet do dataset: motivação, composição, coleta, pré-processamento, usos, distribuição e manutenção [gebru2021datasheets] | Entender o dataset, seus limites e como citar |
| `manifesto_documentos.csv` | Uma linha por notícia: id, fonte, URL, data declarada, horário da captura, tickers, nível do vínculo, gênero, grupo de duplicata, sha256 bruto, sha256 do texto | Conferir cada documento na fonte |
| `cobertura_por_fii.csv` | Notícias por FII e por ano, com a marca de 200 ou mais | Meta de cobertura e viés |
| `fontes.csv` | Domínio, seções coletadas, período, número de páginas, data de consulta dos termos de uso e situação do robots.txt | Transparência sobre as fontes (V-N5) |
| `dicionario_de_dados.csv` | Nome, tipo, unidade e descrição de cada coluna | Uso correto dos arquivos |
| `escores.csv` | Sentimento por notícia ou frase, sem texto. Entra numa versão posterior, depois do modelo do script 26 | Reproduzir as análises |
| `codigo/` | Scripts e locks com sha256, ou o DOI da versão do código | Reproduzir a coleta e a extração |
| `SHA256SUMS.txt` | sha256 de cada arquivo do pacote | Provar que nada mudou depois do depósito |
| `CITATION.cff` | Como citar o dataset | Citação padronizada |
| `LICENSE` | CC BY 4.0 para os nossos arquivos, com o aviso de que os textos das notícias não estão incluídos e pertencem aos veículos | Regras de reúso |
| `metadados_zenodo.json` | Campos do formulário do Zenodo prontos para copiar | Facilitar o depósito |

- **Títulos das notícias:** não entram no pacote. Pela D2, nenhum texto dos veículos é publicado. A URL e o hash bastam para conferir.
- **Limites do Zenodo:** 100 arquivos e 50 GB por registro [zenodo_help_upload]. O pacote, sem textos, é pequeno.
- **Princípios:** dados localizáveis, acessíveis, interoperáveis e reutilizáveis (FAIR) [wilkinson2016fair].

### 8.3 Primeiro depósito no Zenodo, passo a passo
1. Entrar no Zenodo com a conta do ORCID (criar o ORCID antes, se ainda não tiver).
2. Criar um novo upload e arrastar os arquivos do pacote.
3. Reservar o DOI ("Get a DOI now"), para citá-lo no artigo antes da publicação do registro.
4. Preencher:
   - tipo (Dataset) e título;
   - data;
   - criadores, com nome, ORCID e afiliação (o orientador entra como coautor, se ele concordar);
   - descrição (o resumo do README);
   - licença, palavras-chave, idioma (português) e versão (1.0.0);
   - trabalhos relacionados (o artigo e o código).
5. Escolher a visibilidade dos arquivos: públicos, ou restritos com embargo até uma data. Os metadados são sempre públicos [zenodo_help_upload].
6. Publicar. O DOI é registrado nesse momento.
   - Os arquivos ainda podem ser trocados nos primeiros 45 dias [zenodo_help_upload].
   - Depois disso, só criando uma nova versão, que recebe DOI próprio [zenodo_help_records].

### 8.4 Opções
- **E6a (recomendada):** pacote sem textos. A versão 1.0.0 é depositada ao fim da fase 3, com os arquivos em embargo até a submissão ou a publicação do artigo. Os escores entram numa versão seguinte.
  - A data pública do depósito serve de prova independente de quando a coleta existia, já que o sha256 prova o conteúdo, mas não a data.
- **E6b:** depósito público imediato ao fim da coleta. A prova de data sai mais cedo, mas o dataset fica visível antes do artigo.
- **E6c:** incluir os textos como arquivos restritos, liberados sob pedido, como faz o corpus do FinBERTimbau [meier2026finbertimbau]. **Não recomendada:** liberar sob pedido continua sendo distribuir o texto dos veículos.

## 9. Boas práticas de coleta (decisão E7)

**Ritmo e paradas:**
- uma conexão por domínio e pelo menos 5 s entre pedidos, o que dá até cerca de 17 mil páginas por dia por domínio;
- pausa conforme o `Retry-After` quando vier resposta 429 ou 503;
- parada após 5 respostas 429 ou 403 seguidas, ou 10 timeouts seguidos (lição da CD07a, em que o Wayback consumiu 3,7 h).

**O que não se faz:**
- não contornar bloqueios técnicos (nada de rodízio de IPs ou de disfarce de navegador);
- não entrar em login nem em área de assinante;
- não coletar comentários nem fórum, que têm dados pessoais e caem na LGPD.

**Identificação:** user-agent com o nome do projeto e um e-mail de contato, de preferência institucional, a escolher pelo usuário.

**Registro:** os termos de uso de cada domínio são registrados com a data de consulta (V-N5).

**Opções sobre o robots.txt:**
- **E7a (recomendada):** respeitar.
- **E7b:** ignorar.

**Base:** os pontos legais e éticos a checar antes de raspar estão em [krotov2020scraping, outro], [krotov2023bigwebdata, Elsevier] e [brown2024scraping, preprint].

A decisão de não pedir autorização é do usuário e do orientador, e deve ser declarada na seção de dados do artigo. Não é parecer jurídico.

## 10. Validações (pré-registradas antes de qualquer coleta)

- **V-N1:** fração de semanas com notícia, por FII, comparada com o limiar de 25%.
- **V-N2:** precisão do vínculo de pelo menos 0,95, com limite inferior de Wilson de pelo menos 0,90, em 200 vínculos conferidos à mão.
- **V-N3':** validação das datas (seção 5, E4a). Substitui a V-N3 para os portais.
- **V-N4:** fração de notícias que repetem o FNET.
- **V-N5:** tabela de fontes e termos completa.
- **V-N6 (nova): qualidade da extração.**
  - 60 notícias sorteadas, estratificadas por fonte, conferidas à mão;
  - critério: texto completo e sem lixo de navegação em pelo menos 90%, com limite inferior de Wilson de pelo menos 0,80;
  - se uma fonte falhar, ela ganha regra própria e passa por nova rodada.
- **V-N7 (nova): integridade.**
  - 100% dos arquivos do pacote batem com o `SHA256SUMS.txt`;
  - a releitura de 1% dos registros WARC confere o sha256 bruto.
- **V-N8 (nova): cobertura por FII.** Relatório da meta de 200, conforme a decisão E5.

## 11. Interfaces

**Script novo:** `scripts/cd07b_coletar_portais.py`, revisão 1.0.0. Subcomandos:
- `--self-test`;
- `indexar` (fase 1);
- `coletar` (fase 2, só o download);
- `extrair`;
- `vincular`;
- `cobertura`;
- `pacote-zenodo --versao 1.0.0`.

Sem `--write`, cada subcomando só mostra a prévia: contagens, tempo e espaço estimados.

**Arquivos:**
- **Configuração:** `config/cd07b_fontes.yaml`, por domínio: URLs de listagem e de sitemap, seções, intervalo entre pedidos e padrões de URL.
- **Publicações:**
  - `data/text_corpus/registry/cd07b_indice_v1`;
  - `cd07b_corpus_v1` e `cd07b_cobertura_v1`, também em `registry/`;
  - `data/text_corpus/release/zenodo_cd07b_v1/`.
- **Pacotes:**
  - com E3b, trafilatura e htmldate, com versões travadas em `requirements_cd07b.lock.txt`;
  - com E3a, nenhum pacote novo.

## 12. Testes (self-test offline)

- **Páginas de exemplo** por site: listagem, notícia, notícia com "atualizado em" e página com paywall. Também sitemaps XML, índice de sitemaps e robots.txt.
- **WARC:** escrita e releitura; os dois sha256 se reproduzem.
- **Ritmo e paradas:** 429, 503, timeouts e as regras de parada.
- **Vínculo:** fronteira do ticker e nome só com contexto; duplicatas entre portais.
- **Pacote:**
  - validação do manifesto e do `SHA256SUMS.txt`;
  - nenhuma sobrescrita;
  - o teste falha se qualquer coluna de texto entrar no pacote público.

## 13. Riscos

- **Termos de uso:** a Suno e o Money Times proíbem reprodução, e o Money Times também proíbe programas de coleta não autorizada [moneytimes_termos2023].
  - **Riscos:** bloqueio ou pedido formal para parar.
  - **Mitigação:** ritmo baixo, nenhuma redistribuição de texto e parada ao primeiro pedido expresso.
- **Bloqueio técnico:** 403 ou proteção anti-robô. A coleta para naquele domínio, sem contornar o bloqueio.
- **Cobertura:** a maioria dos fundos pode ficar abaixo de 200 (seção 7).
- **Layout:** mudanças de layout quebram regras por site. A V-N6 detecta isso.
- **Edições posteriores das notícias:** cobertas pela sensibilidade da seção 5.
- **Volume e tempo:**
  - a estimativa grosseira é de 30 a 80 mil notícias e 5 a 12 GB de WARC, a confirmar na prévia da fase 1;
  - a 5 s por pedido, cada domínio leva de horas a poucos dias.
- **Viés de seleção:** fundos com mais notícia são diferentes dos demais [fang2009media].

## 14. Decisões pedidas

| Código | Decisão | Recomendação |
|---|---|---|
| E1 | Fontes | E1b: sites do orientador mais os descobertos na fase 1, com a lista congelada antes da fase 2 |
| E3 | Extração | E3b: trafilatura e htmldate, com lock próprio e instalação separada |
| E4 | Data de disponibilidade | E4a: data declarada, validada por evidência independente (V-N3') |
| E5 | Meta de 200 por FII | E5a: meta de cobertura, não critério de inclusão |
| E6 | Zenodo | E6a: pacote sem textos, com embargo até o artigo |
| E7 | robots.txt | E7a: respeitar |
| E8 | Datasets prontos | Pedir acesso ao corpus do FinBERTimbau (pedido feito pelo usuário no Zenodo); FinBERT-PT-BR como teste externo; dataset de manchetes como série de mercado; dataset traduzido fora |

Com a aprovação, o próximo passo é implementar a revisão 1.0.0 com self-test e entregar o bloco de instalação e a prévia da fase 1. Nada é baixado antes do portão G1.

## 15. Referências desta proposta, por nível

- **Information Sciences:** [gao2022multiplenews]. Nada encontrado sobre extração de texto da web, documentação de datasets ou coleta na web.
- **Elsevier:** [krotov2023bigwebdata].
- **Outros:**
  - documentação e dados: [gebru2021datasheets], [wilkinson2016fair], [warc_iso28500];
  - extração: [bevendorff2023extraction], [barbaresi2021trafilatura], [barbaresi2020htmldate];
  - coleta na web: [krotov2020scraping];
  - datas e cobertura: [fang2009media], [croushore2001realtime], [salaheldeen2013carbon];
  - Zenodo: [zenodo_help_upload], [zenodo_help_records].
- **Preprint:** [brown2024scraping].
- **Dados e páginas:** [suno_tag_fii2026], [moneytimes_termos2023], [meier2026finbertimbau].
