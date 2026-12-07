# Registro metodológico para o artigo — Parte 4: ampliação da lista de portais candidatos (CD07b-A, desde 27/11/2026)

- **Atualizado em:** 27/11/2026, 23h05 (N8n: proposta CD07b-A; N8o: resposta do usuário e proposta v1.1; N8p: aprovação; N8q: molduras M2 a M4 e script da M1; N8r: instalação do DuckDB e prévia da M1; N8s: M1 executada, triagem, V-A1 e V-A2; N8t: V-A3; N8u: script do diagnóstico r4; N8v: prévia da 1.0.0; N8w: revisão 1.0.1; N8x: prévia da 1.0.1; N8y: revisão 1.0.2; N8z: prévia da 1.0.2 e revisão 1.0.3). **Continua na Parte 5** (`REGISTRO_METODOLOGICO_ARTIGO_P5_CD07b_A_DIAGNOSTICO.md`), a partir da N8aa.
- **Relação com as outras partes:** a Parte 1 (`REGISTRO_METODOLOGICO_ARTIGO.md`) cobre o FNET (CD01–CD06); a Parte 2 (`REGISTRO_METODOLOGICO_ARTIGO_P2_NOTICIAS.md`), a frente de notícias até 19/11 e as pendências da frente (N9); a Parte 3 (`REGISTRO_METODOLOGICO_ARTIGO_P3_CD07b_PORTAIS.md`), a coleta nos portais (CD07b, N8h a N8m). Esta Parte 4 cobre a descoberta e a seleção de novos portais (CD07b-A) até a revisão 1.0.3 do diagnóstico r4 (N8n a N8z). Foi separada da Parte 3 em 27/11, com a numeração mantida, porque a Parte 3 ficou grande demais para ser lida inteira de uma vez. Pelo mesmo motivo, as seções N8aa em diante (prévia da 1.0.3, `--write` do r4, revisões seguintes e lista final) estão na Parte 5, separada em 27/11, às 23h05. As cinco partes seguem as mesmas regras de governança (seção 1 da Parte 1).
- **Bibliografia:** a mesma das Partes 2 e 3, `referencias_corpus_textual_p2.bib`. Em LaTeX: `\bibliography{referencias_corpus_textual,referencias_corpus_textual_p2}`.
- **Citações:** no formato `[chave]`.

---

## N8n. Proposta CD07b-A: ampliação da lista de portais candidatos (27/11/2026)

**Retomada:** "Retomar CD07b: ampliação dos candidatos" (27/11, 9h58).

**Proposta escrita:** `PROPOSTA_CD07b_A_ampliacao_candidatos_v1.md` (no Projeto, `claude/proposta_cd07b_a_ampliacao_candidatos_v1.md`; espelho `registros/2026-11-27/`). Ela substitui o diagnóstico r3, que nunca rodou. Pontos principais:
- **Fluxo no modelo de revisão sistemática** [page2021prisma, Elsevier]: identificação, triagem, diagnóstico e lista final, com a contagem de cada etapa num diagrama de fluxo.
- **Quatro molduras de identificação** (A1c recomendada), pela lógica de várias molduras contra a subcobertura [lohr2021multipleframe]:
  - M1: índice de URLs do Common Crawl [commoncrawl_urlindex2026], primeira coleta de cada ano de 2013 a 2026, hosts `.br` com termo de FII ou ticker do U0 no caminho, corte de 20 URLs, teto de 40 GB lidos. É reproduzível, mas não representativo, e perde sites que bloqueiam o robô [baack2024commoncrawl]; a Suno bloqueia o CCBot;
  - M2: buscador com 36 consultas fixas (6 genéricas e 30 tickers sorteados com semente 20261127), na linha de [baroni2004bootcat], com a ressalva de reprodutibilidade de [kilgarriff2007googleology];
  - M3: veículos citados em estudos e datasets de PLN financeiro em português e os links do orientador;
  - M4: domínios da CD07a com termo de FII ou ticker.
- **Critérios de inclusão pré-registrados C1 a C8:** veículo brasileiro com notícia ou análise sobre FII; seção aberta; sem ser só republicação do FNET ou agregador; sem fórum ou página só de dados; robots.txt; histórico enumerável com data; volume mínimo; itens na janela.
- **Diagnóstico r4:** extensão do r3 (robots.txt, API do WordPress, sitemaps, seção de FII, 20 títulos e, pela A4a, até 3 páginas de notícia por veículo).
- **Validações:** V-A1 (sensibilidade relativa de cada moldura nas 3 fontes já incluídas, como em [stryker2006searchterms]; termos não validados distorcem a análise [mahl2023noise]); V-A2 (100% dos domínios com decisão e motivo); V-A3 (o usuário confere 20 exclusões sorteadas).
- **Pacote novo:** DuckDB num ambiente separado (`.venv_descoberta`), para não mexer no lock da fase A.
- **Decisões pedidas:** A1 (molduras; recomendada A1c), A2 (volume mínimo; recomendada A2b, 100 itens, escolha de projeto), A3 (republicação do FNET; recomendada A3a, só conferência cruzada) e A4 (páginas de notícia no diagnóstico; recomendada A4a).
- **Literatura:** na Information Sciences, só [gao2022multiplenews] (várias fontes com peso), nada sobre descoberta ou seleção de fontes. Elsevier: [chakrabarti1999focused], [page2021prisma] e [carosia2021investment]. Nenhum preprint.

**Situação:** aguardando "aprovado" ou "ok".

## N8o. Resposta do usuário à CD07b-A e proposta v1.1 (27/11/2026, 14h41)

- **Resposta:** "Concordo com você nas propostas, só acho que não precisa de um novo ambiente; caso seja necessária a instalação de mais bibliotecas, podemos fazer no ambiente que já estamos rodando o trabalho."
- **Leitura registrada:** concordância com as recomendações A1c, A2b, A3a e A4a. Pela regra do projeto, "concordo" **não é aprovação** (mesmo caso de 26/11, seção N8k); falta o "ok" ou o "aprovado".
- **Decisão sobre o ambiente:** bibliotecas novas entram no `.venv_gilberto`, e não em ambiente separado. Isso vale para o DuckDB desta proposta e, pela forma geral da resposta, também para trafilatura e htmldate na revisão 1.1.0 da CD07b (a E3b previa instalação separada).
- **Como a reprodutibilidade fica garantida:** versão fixa; sha256 conferido com o publicado pelo PyPI; instalação com `--require-hashes --no-deps`; lock próprio ao lado do lock da fase A; `pip freeze` antes e depois, com o DuckDB como única diferença; `pip check`; e novo self-test da CD07b 1.0.1.
- **Proposta v1.1:** `PROPOSTA_CD07b_A_ampliacao_candidatos_v1_1.md` (no Projeto, `claude/proposta_cd07b_a_ampliacao_candidatos_v1_1.md`; espelho `registros/2026-11-27/`). Mudam só as seções 8, 10 e 11. A v1 fica guardada.

**Situação:** aguardando "aprovado" ou "ok" para a v1.1.

## N8p. CD07b-A v1.1 aprovada (27/11/2026, 14h43)

**Aprovação:** "ok" (14h43), depois da v1.1. Valem A1c (as quatro molduras), A2b (pelo menos 100 itens de FII), A3a (republicação do FNET só como conferência cruzada) e A4a (até 3 páginas de notícia por veículo no diagnóstico), com os critérios C1 a C8, as validações V-A1 a V-A3 e o DuckDB instalado no `.venv_gilberto` com versão e hash fixos.

**Execução:** em andamento (ordem da seção 11 da proposta). Passos 1 a 3 na seção N8q.

## N8q. CD07b-A: molduras M2, M3 e M4 prontas; script da M1 entregue (27/11/2026)

**Entrega:** espelho `registros/2026-11-27/cd07b_A_molduras/`, com `SHA256SUMS` conferido no espelho (8 arquivos OK). A pasta tem `LEIAME_molduras.md` (o que é cada CSV) e `INSTRUCOES_CD07b_M1.md` (instalação e execução no WSL).

**M4, domínios da CD07a** (`m4_cd07a.csv`, sha256 4ca2e5ae…): 7 hosts com termo de FII ou ticker em URL ou título. São eles: correio.rac.com.br, diariodepernambuco.com.br, diariodonordeste.verdesmares.com.br, einvestidor.estadao.com.br, folha.uol.com.br, infomoney.com.br e valor.globo.com. Os sha256 das entradas conferem com o manifesto da CD07a.

**M3, literatura e datasets** (`m3_literatura.csv`, 66d635b6…): 18 linhas e 12 hosts.
- **Fontes:**
  - [santos2023finbertptbr] e [lucasalmda2025ptnews]: Valor, InfoMoney e Exame;
  - [carosia2022replicacao]: G1, Folha e Estadão, no pacote de replicação da tese ligada a [carosia2021investment, Elsevier]. O texto do artigo não foi conferido;
  - [souza2026sectorlexicons], STIL 2026, achado durante a M3: InfoMoney, Economia UOL, Investing, Valor Investe e Valor Econômico, coletados pela GNews API;
  - os links do orientador (N8h): Suno, InfoMoney, Money Times e Clube FII.
- **Sem veículo nomeado** (`m3_fontes_sem_veiculo.csv`, 8398777a…): [januario2022] diz "jornais brasileiros" e [meier2026finbertimbau] diz "major financial news outlets". Ficam registrados para a busca ser completa.

**M2, buscador** (`m2_buscador.csv`, 46608ac5…):
- **Execução:** as 36 consultas, todas em 27/11/2026, com a busca do Claude (WebSearch, modo padrão, a partir dos EUA). Voltaram 629 resultados de 164 hosts distintos, guardados na ordem em que vieram.
- **Sorteio dos 30 tickers** (`m2_tickers_sorteados.csv`, 54149ed4…): reproduzido duas vezes no dia. O comando `sortear-m2` do script da M1 refaz o sorteio a partir do CD01.
- **Registro:** em 2 linhas da G6 (`bdta.abcd.usp.br`), o nome do arquivo veio cortado na resposta da ferramenta e está marcado como tal. O host está certo.
- **O que se viu, sem triagem ainda:**
  - nas consultas de tickers pouco citados, a maioria dos resultados não tem relação com o fundo: `namidia.fapesp.br` aparece em 20 das 30, além de sites de governo e de esportes. Saem na triagem por C1 e C4;
  - os hosts de FII mais frequentes nas 30 consultas de ticker: fiis.com.br (12), suno.com.br (12), clubefii.com.br (11), maisretorno.com (9), investidor10.com.br (6), fiibrasil.com (6), acionista.com.br (5), bpmoney.com.br (3), fundsexplorer.com.br (3) e statusinvest.com.br (3). Vários são páginas de dados (cotação, ficha), que o C4 trata;
  - **V-A1 parcial (só M2):** a Suno aparece em 18 das 36 consultas (12 de ticker); a InfoMoney e o Money Times, só numa consulta genérica cada, e em nenhuma de ticker. O buscador acha bem um portal especializado e mal os portais gerais de finanças quando se busca um fundo pequeno. É mais um motivo para não usar uma moldura só [lohr2021multipleframe].

**M1, Common Crawl: script entregue.** `cd07b_descobrir_cc.py`, revisão 1.0.0, sha256 e53eb475…, 865 linhas.
- **Implementa a seção 3 da proposta:** coletas, filtro, corte de 20 URLs e regra do orçamento. A saída vai para `data/text_corpus/registry/cd07b_m1_cc_v1/`, com manifesto, sem sobrescrita. Guarda o `collinfo.json` e os 14 `cc-index-table.paths.gz` com sha256.
- **Detalhes de implementação, dentro do que a proposta fixou:**
  - **host:** sem o prefixo `www` nem `www2`, `www3` e semelhantes, como nas molduras M2 a M4, para os hosts das quatro molduras casarem;
  - **GB:** 40 GB = 40 × 10^9 bytes;
  - **medida do volume:** bytes recebidos pela rede do WSL (`/proc/net/dev`). É um limite superior, porque inclui outro tráfego da máquina;
  - **ordem:** a coleta mais recente é lida primeiro e medida; as outras do plano seguem da mais nova para a mais antiga;
  - **parada:** antes de cada coleta, se o total lido mais a medida da primeira passar de 40 GB, a coleta não é lida e fica marcada `nao_lida_teto`;
  - **falha:** uma coleta que falha duas vezes interrompe o `--write` sem publicar nada;
  - **comprovação:** o SQL usado, as colunas de cada coleta, as versões do DuckDB e da extensão httpfs (com sha256) e o sha256 do script entram no manifesto.
- **Testes feitos aqui, no container**, com Python 3.13, DuckDB 1.5.6 e pyarrow; o WSL roda Python 3.12:
  - self-test offline: 55 verificações;
  - com um CD01 sintético montado com os 346 tickers da coluna FII de `cd07b_cobertura_fii.csv`: 57 verificações. Nesse CD01, o `sortear-m2` reproduz a lista do M2 e confirma que é a mesma lista da cobertura;
  - um sha256 alterado no manifesto do CD01 interrompe `sortear-m2` e `consultar` antes de qualquer consulta, sem criar a pasta de saída.
- **O que não foi testado:** a leitura real do Common Crawl, porque a rede do container não alcança `index.commoncrawl.org`. O primeiro teste real é a prévia no WSL. O script confere o formato de cada linha do `paths.gz` e para com mensagem clara se algo vier diferente.
- **Instalação do DuckDB:** blocos 2 a 6 das instruções (decisão de 27/11, seção N8o):
  - 1.5.6 baixado com `pip download --no-deps`, com sha256 conferido com o JSON do PyPI;
  - lock em `env/requirements_cd07b_descoberta.lock.txt`, ao lado de `env/requirements_texto_fase_a.lock.txt`;
  - instalação com `--no-deps --require-hashes --no-index --find-links`, só do arquivo conferido;
  - `pip freeze` antes e depois, com checagem automática de que só `duckdb==1.5.6` entrou, e `pip check`;
  - httpfs com versão e sha256;
  - registros em `env/instalacoes/2026-11-27_duckdb/`.

**Situação:** aguardando o usuário rodar no WSL os blocos 1 a 8: instalação, testes e prévia da M1. O `--write` só depois da prévia. Em seguida, a triagem (passo 4 da seção 11).

## N8r. Prévia da M1 no WSL (27/11/2026, 15h18)

- **Instalação no `.venv_gilberto` (blocos 2 a 7, saída enviada pelo usuário às 15h22):**
  - arquivo `duckdb-1.5.6-cp312-cp312-manylinux_2_26_x86_64.manylinux_2_28_x86_64.whl`, sha256 bc9619ed…. O lock `env/requirements_cd07b_descoberta.lock.txt` (sha256 94a3f115…) só é gravado se o sha256 conferir com o do PyPI, e a instalação com `--require-hashes` só aceita esse arquivo;
  - `pip freeze`: removidos nenhum, novo só `duckdb==1.5.6`; `pip check`: "No broken requirements found.";
  - extensão httpfs 4bc690d, origem `core`, sha256 ff36e7d2…;
  - registros e `SHA256SUMS` em `env/instalacoes/2026-11-27_duckdb/`;
  - self-test da CD07b 1.0.1: 109 verificações, o mesmo número de 26/11 (N8l). O que já rodava não mudou;
  - self-test da M1 com o CD01 real: 57 verificações (Python 3.12.3, pandas 3.0.5);
  - `sortear-m2`: CD01 com 346 tickers (sha256 de `cd01_cadastro_fiis.parquet` 54e42771…), a mesma lista da cobertura da fase 1; o sorteio se repete e é igual ao usado na M2.
- **Ambiente da prévia:** DuckDB 1.5.6 e httpfs 4bc690d.
- **U0:** 346 tickers do CD01 (coluna `FII`), com sha256 conferido contra o manifesto.
- **Coletas candidatas (14):** CC-MAIN-2013-20, 2014-10, 2015-06, 2016-07, 2017-04, 2018-05, 2019-04, 2020-05, 2021-04, 2022-05, 2023-06, 2024-10, 2025-05 e 2026-04. É a primeira coleta de cada ano, como na proposta.
- **Medida na coleta mais recente (CC-MAIN-2026-04):**
  - 300 arquivos do subconjunto `warc`;
  - 1,38 GB recebidos pela rede, em 2,8 min;
  - 8.348 URLs distintas de 1.350 hosts. Delas, 6.345 casam por termo de FII e 3.157 por ticker; uma URL pode casar pelos dois.
- **Orçamento:** com 1,38 GB por coleta, cabem 28 no teto de 40 GB. Entram as 14 coletas. Estimativa do `--write`: 19,38 GB e 0,7 h, um limite superior porque as coletas antigas são menores. Pela regra fixada antes, não há decisão a tomar.
- **Conferência de sanidade:** não é resultado da moldura, porque o corte de 20 URLs vale para a soma das coletas.
  - Os três portais de referência da V-A1 aparecem nesta coleta: Suno 197 URLs, InfoMoney 144 e Money Times 171.
  - Os maiores hosts são fiis.com.br (885), fundsexplorer.com.br (510) e uqbar.com.br (403).
  - Entre os 15 maiores está `colegioequipe.g12.br` (216), site de escola. É provável falso positivo do filtro de caminho, e a triagem trata pelo C1.
- **Achado a conferir:** a Suno tem 197 URLs na coleta de jan/2026, embora o robots.txt dela bloqueasse o CCBot em 20/11/2026 (N8i). Ou o bloqueio é posterior à coleta, ou não cobre esses caminhos. Não foi conferido. A limitação "a Suno bloqueia o CCBot", citada na proposta, vale para a data da consulta e não para todo o arquivo. O `--write` mostra em quais coletas a Suno aparece.
- **Log:** `logs/cd07b_m1/previa_<data>.txt` no WSL; a cópia no espelho virá junto com a do `--write`.

**Situação:** blocos 5 a 7 confirmados; `--write` liberado (15h22).

## N8s. M1 executada; triagem, V-A1 e V-A2 (27/11/2026)

**M1 (`consultar --write`, 27/11, cerca de 15h25 a 16h47):**
- **Leitura:** 14 coletas lidas, nenhuma parada pelo teto; 12,60 GB pela rede (limite superior), em 1,36 h. Log `logs/cd07b_m1/write_20261127_1525.txt`.
- **Publicação:** `data/text_corpus/registry/cd07b_m1_cc_v1/`, com 19 arquivos e manifesto (sha256 678725f3…). Cópia no espelho em `registros/2026-11-27/cd07b_m1_cc_v1/`: os 19 sha256 conferem com o manifesto, no WSL e de novo aqui. Logs da instalação, da prévia e do `--write` em `cd07b_m1_logs/`.
- **Resultado:** 36.755 URLs distintas de 5.572 hosts `.br`; 238 hosts com pelo menos 20 URLs vão à triagem.
- **Por coleta (URLs; hosts):** 2013: 169; 63 · 2014: 88; 63 · 2015: 0; 0 · 2016: 104; 67 · 2017: 703; 215 · 2018: 1.416; 531 · 2019: 2.427; 794 · 2020: 3.848; 935 · 2021: 5.213; 1.287 · 2022: 6.114; 1.219 · 2023: 396; 76 · 2024: 6.451; 1.082 · 2025: 9.140; 1.512 · 2026: 8.348; 1.350.
- **Anomalias registradas, sem causa conferida:**
  - CC-MAIN-2015-06 não deu nenhuma URL: leu 0,09 GB, o que corresponde só aos rodapés dos arquivos;
  - CC-MAIN-2023-06 deu 396 URLs, contra cerca de 6 mil nas coletas vizinhas.
  - As colunas do índice são as mesmas das coletas vizinhas. A causa pode ser menos páginas `.br` nessas coletas ou outro formato num campo do filtro.
  - Efeito: a M1 é mais fraca em 2015 e 2023. A soma das coletas compensa em parte.
- **V-A1 na M1:**
  - Suno: 816 URLs em 5 coletas, embora bloqueie o CCBot hoje (N8r);
  - InfoMoney: 825 URLs em 12 coletas;
  - Money Times: 595 URLs em 8 coletas.

**Ruído do filtro de caminho (achado para o artigo):** dos 238 hosts acima do corte, 142 saíram na triagem. A maior parte vem de termos que casam dentro de outras palavras:
- "ifix" dentro de "crucifixo(s)" (9.847 URLs), de "iFixit" e de marcas como Multifix: 91 hosts (lojas de artigos religiosos, joalherias, comércio);
- "fii-" dentro de "efii" (Ensino Fundamental II): 8 hosts (escolas e uma livraria escolar);
- ticker casando com nome de arquivo ou pasta (`clin11.asp`, `blog11`): 3 hosts.

É o problema descrito em [mahl2023noise]: termos de busca não validados enchem a moldura de ruído. A triagem com motivo pré-registrado (C1) tira o ruído e deixa o registro. Numa revisão futura do script, os termos deveriam casar como palavra inteira, como os tickers. A M1 desta proposta não muda, porque o filtro foi fixado antes de ver os dados.

**Triagem (C1 e C4, pelo host e pelas URLs de exemplo):**
- **Regras de aplicação**, fixadas pelo Claude antes de decidir, para os casos que a proposta não detalha:
  - na dúvida sobre C1 ou C4, o host vai ao diagnóstico, porque excluir não tem volta e diagnosticar custa pouco;
  - C4 "só dados": todas as URLs de evidência são páginas por ticker, de cotação ou de API, sem seção editorial (notícias, artigos, blog);
  - subdomínios técnicos (homologação, desenvolvimento, gráfico) não são veículo à parte;
  - domínios antigos de veículos da lista (`exame.abril.com.br`, `valor.com.br`, `sunoresearch.com.br`) vão ao diagnóstico, para ver se o histórico antigo está no domínio atual. É importante para 2010–2018;
  - sites de gestora sobre os próprios fundos saem por C1: são a voz do gestor, já coberta pelo FNET;
  - um veículo brasileiro sem nenhuma URL sobre FII, que só veio numa busca por ticker sem relação com o fundo, sai por C1;
  - regra automática para um caso: o host está só na M1, 90% ou mais das URLs casam apenas por "ifix" dentro de outra palavra, e nenhuma casa por ticker. Esse host sai por C1. Foram 91 hosts, com a lista conferida à mão.
- **Números:**
  - união de 388 hosts: M1 238, M2 164, M3 12 e M4 7. Estão em uma moldura só 361, em duas 22, em três 4 (Clube FII, Folha, Money Times e Suno) e nas quatro 1 (InfoMoney);
  - excluídos: 236 por C1 e 32 por C4;
  - fontes já incluídas: 3;
  - vão ao diagnóstico r4: 117.
- **V-A2:** 388 de 388 hosts com decisão e motivo (100%). Aprovada.
- **V-A1:** a M1, a M2 e a M3 acham as 3 fontes; a M4 acha 1 (InfoMoney). A união acha as 3: aprovada.
  - Entre os que passam na triagem, os hosts que só uma moldura acha são: M1 75, M2 15, M3 3 e M4 2.
  - A M1 é a que mais acrescenta.
  - Os 15 que só a M2 acha incluem sites fora de `.br`, como analisedeacoes.com, euqueroinvestir.com, fiibrasil.com e maisretorno.com. Incluem também veículos `.br` que o Common Crawl não pegou ou pegou com menos de 20 URLs, como bloomberglinea.com.br, forbes.com.br, istoedinheiro.com.br e neofeed.com.br. A M3 acrescenta estadao.com.br, g1.globo.com e valorinveste.globo.com; a M4, correio.rac.com.br e diariodonordeste.verdesmares.com.br.
  - É o argumento de [lohr2021multipleframe] em números: nenhuma moldura sozinha cobre tudo.
- **Arquivos** no espelho, em `registros/2026-11-27/cd07b_A_triagem/`:
  - `triagem_cd07b_a.csv` (sha256 8286286a…): 388 linhas, com molduras, contagens da M1, consultas da M2, duas URLs de evidência, decisão, critério, motivo e regra (manual ou automática);
  - `triagem_cd07b_a_resumo.txt` (8b0a40d0…);
  - `va3_amostra_exclusoes.csv` (587b6d6c…);
  - `SHA256SUMS`.

**V-A3:** 20 exclusões sorteadas com `random.Random(20261127 + 1).sample(...)`, sobre as 268 exclusões em ordem alfabética, enviadas ao usuário para conferência.

**Situação:** aguardando a V-A3 do usuário. Depois vem o script do diagnóstico r4 (Claude), para os 117 hosts.

## N8t. V-A3: conferência das exclusões pelo usuário (27/11/2026, 17h14)

- **Resposta do usuário:** "Concordo com todas" (17h14), sobre as 20 exclusões sorteadas. Aqui "concordo" é a resposta pedida pela V-A3 (concordância ou discordância com cada exclusão), e não a aprovação de uma proposta, por isso a regra do "ok" não se aplica.
- **Resultado:** 0 discordâncias em 20. O limite pré-registrado era 2, então a V-A3 está aprovada e a triagem fica como está (`triagem_cd07b_a.csv`, sha256 8286286a…).
- **Composição da amostra:**
  - as 20 exclusões sorteadas são todas por C1: 13 de decisão manual e 7 da regra automática do "ifix";
  - nenhuma das 32 exclusões por C4 caiu na amostra. Com 32 de 268, a chance de isso acontecer num sorteio de 20 é de cerca de 7% (hipergeométrica, calculada aqui);
  - **limitação registrada:** as exclusões por C4 (páginas só de dados, fóruns e redes sociais) não passaram pela conferência do usuário. Pela regra pré-registrada, a V-A3 não precisa ser refeita. A lista dos 32 está no arquivo de triagem, e as URLs de evidência de todos são páginas de cotação, ficha por ticker, API, fórum ou rede social.
- **Arquivo com a resposta:** `va3_amostra_exclusoes_respondida.csv`, com as colunas `concorda` e `comentario` preenchidas, em `registros/2026-11-27/cd07b_A_va3/`, com sha256. O arquivo sorteado original não foi alterado.

**Situação:** passo 4 da seção 11 concluído. A seguir, o script do diagnóstico r4 para os 117 hosts (passo 5).

## N8u. Script do diagnóstico r4 entregue (27/11/2026)

**Entrega:** espelho `registros/2026-11-27/cd07b_A_diag_r4/`, com `SHA256SUMS`:
- `diag_candidatos_cd07b_r4.py`, revisão 1.0.0, sha256 34666047…, 1.692 linhas;
- `INSTRUCOES_CD07b_r4.md`: cópia, self-test, conferência do contato e prévia.

Não há pacote novo, como previsto na seção 8 da proposta.

**O que o script faz (seção 5 da proposta).** Roda nos 117 hosts com decisão "diagnóstico" e confere o sha256 da triagem antes de começar. Para cada host:
- robots.txt (C5);
- API do WordPress: busca tags e categorias de FII; pega o total de posts na janela pelo `X-WP-Total`, os 20 mais recentes e o mais antigo na janela (C6 a C8);
- sitemaps declarados, com até 20 arquivos filhos, só quando a API não tem termo de FII (C6, C7);
- seção de FII, com estimativa de itens pela paginação (C2);
- 20 títulos (C3, regra A3);
- até 3 páginas de notícia (A4a): paywall e data na página.

Nos 3 domínios antigos, o script segue também as 2 URLs de evidência da triagem, para ver para onde redirecionam e se o destino responde.

**Detalhes de implementação, dentro do que a proposta fixou.** Foram fixados antes de rodar.
- **Mesmo coletor:** o script importa o coletor da CD07b 1.0.1, com o sha256 conferido (ac9d05b6…). Por isso ficam iguais à fase 1:
  - o user-agent, com o contato do `config/cd07b_fontes.yaml`;
  - as regras do robots.txt (E7a), o Retry-After e as paradas por bloqueio;
  - o WARC, com sha256 de cada resposta.

  O contato aparece só nos pedidos gravados no WARC. As tabelas, o resumo e o manifesto guardam só o sha256 dele.
- **Ritmo:**
  - pelo menos 6 s entre dois pedidos quaisquer ao mesmo grupo de hosts. Grupo é o mesmo domínio registrável: g1.globo.com e valor.globo.com, por exemplo, são um grupo só;
  - grupos diferentes rodam em paralelo, com 6 trabalhadores (no máximo 8). São 108 grupos;
  - um Crawl-delay maior que 6 s passa a valer para o grupo inteiro;
  - cada domínio antigo roda no mesmo trabalhador do provável destino: exame.abril.com.br com exame.com, e valor.com.br com o grupo globo.com.
- **robots.txt pela RFC 9309** [rfc9309_robots], conferida no rfc-editor.org em 27/11:
  - o script segue até 5 redirecionamentos, mesmo para outro host, e as regras achadas valem para o host de origem (seção 2.3.1.2);
  - 5xx ou falha de rede contam como proibição total (2.3.1.4);
  - outro 4xx conta como sem restrição (2.3.1.3);
  - 401 e 403 contam como proibição total. É mais conservador que a norma e é a mesma regra da fase 1;
  - se o https estiver fora do ar, o script tenta http.
- **Limites:** com Crawl-delay acima de 60 s, só o robots.txt é lido. Cada host tem no máximo 60 pedidos.
- **API:**
  - o endereço vem do cabeçalho `Link rel="https://api.w.org/"` da página inicial; se não houver, usa-se `/wp-json/`;
  - se a API da raiz não tiver termo de FII, o script tenta a API indicada na página da seção. Isso cobre o WordPress instalado numa subpasta;
  - a busca para no primeiro pedido que falha. Assim um site que recusa a API com 403 não cai na parada por 5 respostas 403 seguidas;
  - a contagem na janela usa os filtros `after` e `before` da API;
  - quando há tags e categorias de FII, vale o maior dos dois totais, que é um limite inferior da união.
- **Sitemap:**
  - sem sitemap declarado, o script tenta `/sitemap.xml`;
  - os 20 filhos são escolhidos assim: primeiro os que têm termo de FII no nome; depois, uma amostra espaçada dos filhos de posts (ficam de fora imagem, vídeo, tag, categoria e autor);
  - uma URL conta como de FII pela regra da fase 1 (ticker do U0 ou termo de FII no caminho);
  - lastmod não conta como data de publicação.
- **Regras de decisão provisória.** A decisão final é a do passo 6, com "ok" do usuário.
  - C7 "sim": contagem exata de pelo menos 100, ou estimativa de pelo menos 200. Exigir o dobro da estimativa é escolha de projeto, como margem para o erro da estimativa. Vão como "indeterminado" à decisão do usuário (seção 5):
    - estimativa entre 100 e 199;
    - tags e categorias que só somadas passam de 100;
    - nenhuma contagem;
  - C3 "provavel_republicacao": mais da metade dos títulos são documentos do FNET, pela lista da A3, ou links para o FNET;
  - C2 "sim": seção com status 200, em HTML, com pelo menos 5 links de notícia e sem redirecionar para login;
  - host barrado no robots.txt: C2, C3 e C6 a C8 ficam "nao_verificado".
- **Saída:**
  - fica em `diagnosticos/cd07b_r4_v1/`, fora de `data/`, porque o diagnóstico não faz parte do dataset;
  - tem 7 tabelas, o resumo, um WARC por grupo e o manifesto, sem sobrescrita;
  - para o espelho vão só as tabelas, o resumo, o manifesto e os logs.

**Testes no contêiner.** O contêiner roda Python 3.13 e o WSL roda 3.12; a sintaxe foi conferida para 3.12.
- **Self-test com 8 sites simulados:** 83 verificações; com a triagem real, 84. No WSL, com o CD01, devem ser 85.
- **Conferência por mutação:** o self-test rodou 7 vezes, cada uma com um erro posto de propósito no código (intervalo de 2 s, regra da metade com "≥", estimativa mínima de 120 e outros).
  - Na primeira rodada, falhou em 6. O teste do intervalo não pegou o erro, porque comparava com a própria constante.
  - Esse teste foi corrigido para comparar com os 6 s da proposta e passou a pegar o erro. Com a correção, o self-test falha nas 7.

**O que não foi testado:** os sites reais, porque a rede do contêiner não os alcança. O primeiro teste real é a prévia em 3 sites no WSL.

**Teste também na VM do usuário** (Python 3.10.12, pandas 2.3.3), com a triagem real: 84 verificações.

**Situação:** aguardando o usuário rodar no WSL os blocos 1 a 4 (cópia, self-test, contato e prévia). O `--write` vem só depois da prévia.

## N8v. Prévia do diagnóstico r4, revisão 1.0.0 (27/11/2026, 17h50)

**No WSL:** os sha256 conferem; self-test com 85 verificações (triagem e CD01 reais); contato preenchido. A prévia rodou em 3 sites, com 40 pedidos em 0,05 h, e não gravou nada no projeto. Log `logs/cd07b_r4/previa_<data>.txt`.

**Resultados:**
- **einvestidor.estadao.com.br:** o robots.txt respondeu 403. Pela regra E7a (20/11), isso é proibição total, e o script não fez mais nenhum pedido. O site sai por C5.
  - Essa regra é mais conservadora que a RFC 9309, que trata qualquer 4xx como "sem restrição" [rfc9309_robots]. Entra no artigo como limitação: portais que recusam o robots.txt ao coletor ficam de fora.
  - É provável que os outros 3 hosts do Estadão deem o mesmo resultado.
- **exame.abril.com.br:** não responde por https nem por http (falha de rede nos 6 pedidos), e as 2 URLs de evidência também não. O domínio antigo está fora do ar. O histórico antigo da Exame só pode ser conferido pelo exame.com, que tem diagnóstico próprio.
- **investidor10.com.br:** robots.txt 200, sem API do WordPress, seção com 23 links, sitemap lido por amostra (19 de 23 filhos). O C7 deu "sim" com 970 itens estimados pelo sitemap, mas com C6 e C8 indeterminados, porque as URLs não tinham data.

**Problema achado:** os 970 quase certamente incluem as páginas de dados por fundo, como `/fiis/mxrf11/`, que têm o ticker no endereço.
- A proposta define item de FII pelo critério da fase 1 (seção 4), e na fase 1 só contam endereços que seguem o padrão de artigo, com um número mínimo de hífens no nome da página.
- A revisão 1.0.0 aplicava esse filtro na seção, mas não no sitemap.
- O self-test não pegou o erro, porque nenhum site simulado tinha páginas de dados.

**Rótulo impreciso:** na sondagem dos domínios antigos, a falha de rede aparecia como "bloqueado_robots".

## N8w. Diagnóstico r4, revisão 1.0.1 (27/11/2026)

**Proposta:** feita na conversa, logo depois da prévia (N8v), com quatro correções. **Aprovada com "ok" às 17h55.**
- **R1:** no sitemap, só conta como item de FII o endereço com cara de notícia: nome da página com pelo menos 3 hífens, sem tag, categoria, autor ou paginação. É a mesma regra que a 1.0.0 já usava na seção e que segue o padrão de artigo da fase 1. As URLs de FII que não passam são contadas à parte (`sitemap_urls_fii_nao_noticia`), para a exclusão ficar visível.
- **R2:** na escolha da seção de FII pela página inicial, os endereços editoriais (notícias, artigos, blog, tag, categoria, colunas, análises) vêm antes dos outros, como listas de fundos.
- **R3:** falha de rede vira `host_inacessivel`, no C5 e na sondagem dos domínios antigos.
- **R4:** a prévia mostra, para cada host, a seção usada, a origem da contagem do C7, as contagens do sitemap (com as URLs de FII que não são notícia), 3 títulos e o resultado das notícias abertas. Passa a rodar em 4 sites mais variados: investidor10.com.br, fiis.com.br, valor.globo.com e sunoresearch.com.br.

O resto da 1.0.0 não mudou.

**Entrega:** espelho `registros/2026-11-27/cd07b_A_diag_r4_101/`, com `SHA256SUMS`:
- `diag_candidatos_cd07b_r4.py`, revisão 1.0.1, sha256 179d74a1…, 1.772 linhas;
- `INSTRUCOES_CD07b_r4_101.md`.

A instalação roda o self-test a partir do espelho antes de copiar. Ela só copia depois de conferir o sha256 da 1.0.0 instalada, e a 1.0.0 vai para `archive/CD07bA_R4_R100_20261127/`.

**Testes:**
- self-test: 88 verificações no contêiner; 89 com a triagem real, aqui e na VM do usuário (Python 3.10). No WSL, com o CD01, devem ser 90;
- teste novo, com um site simulado que tem no sitemap 3 URLs de FII que não são notícia (ficha `/fiis/mxrf11/`, `/fiis/hglg11/dividendos/` e uma tag) e 1 notícia. Só a notícia conta, e a seção escolhida é a editorial;
- mutação: retirar cada uma das correções R1, R2 e R3, ou baixar o intervalo para 2 s, faz o self-test falhar.

**Situação:** aguardando o usuário instalar a 1.0.1 e rodar a nova prévia (blocos 1 a 3). O `--write` vem só depois dela.

## N8x. Prévia do diagnóstico r4, revisão 1.0.1 (27/11/2026, 18h02)

**No WSL:** os sha256 conferem; self-test com 90 verificações; a 1.0.0 foi para `archive/CD07bA_R4_R100_20261127/`. A prévia rodou em 4 sites, com 62 pedidos em 0,06 h. O log está no espelho: `cd07b_A_diag_r4_101/previa101_20261127_1802.txt`.

**Resultados:**
- **sunoresearch.com.br:** redireciona para www.suno.com.br. As 2 URLs de evidência (artigos de 2018–2019) passam por `suno.com.br/artigos/<nome do artigo>/` e terminam em `suno.com.br/artigos/`, a página geral de artigos.
  - O script concluiu "histórico no domínio atual: sim", mas a conclusão está errada: os artigos antigos não estão mais nesses endereços.
  - **Achado para o artigo:** o histórico da Suno anterior à mudança de nome não pode ser recuperado pelos endereços antigos.
- **valor.globo.com:** não tem API do WordPress, sitemap (`/sitemap.xml` deu 404) nem link de seção de FII na página inicial. C7 "indeterminado", que vai à decisão do usuário, como a proposta prevê (seção 5).
- **fiis.com.br:** a API do WordPress respondeu. O C7 deu "nao" (64), mas a contagem mediu a coisa errada.
  - Os 64 posts da categoria "fundos-imobiliarios" são fichas de fundo (`fiis.com.br/onda11/`), não notícias.
  - As tags de notícia (como "queda-do-ifix", "fiis-em-2025") têm quase nenhum post do tipo comum ("post"). Isso sugere que as notícias ficam em outro tipo de post do WordPress, que o script não consultava.
  - Sem correção, o site sairia por engano.
- **investidor10.com.br:**
  - a seção escolhida foi a lista de fundos (`/fiis/`), e os 23 "links de notícia" eram do menu (rankings, cursos, CRI);
  - no sitemap, 1.177 URLs de FII com cara de notícia e 968 descartadas como dados. Só 5 dos 24 arquivos do sitemap deram resultado, e a prévia não mostrava o motivo;
  - não dava para conferir se as 1.177 URLs são mesmo notícias.

## N8y. Diagnóstico r4, revisão 1.0.2 (27/11/2026)

**Proposta:** feita na conversa, logo depois da prévia (N8x), com quatro correções. **Aprovada com "ok" às 18h11.**
- **R5, domínios antigos:** "histórico no domínio atual: sim" só quando o destino mantém o mesmo artigo, isto é, o mesmo nome no fim do endereço. Um redirecionamento para uma página geral vira `nao_redireciona_para_outra_pagina`.
- **R6, WordPress:**
  - o script lê `/wp/v2/types` e consulta o tipo comum de post ("post") e até 3 tipos personalizados públicos. Ficam de fora páginas, anexos, menus, blocos e modelos;
  - em cada tipo, o total de posts na janela vem do `X-WP-Total`;
  - a amostra são 3 páginas de 100 posts: a primeira, a do meio e a última, que cobrem do mais recente ao mais antigo na janela;
  - conta como item de FII o post com ticker do U0 ou termo de FII no título ou no endereço (regra da fase 1) e com endereço de notícia (R1);
  - estimativa por tipo = total × fração da amostra. A soma dos tipos entra no C7 como estimativa, que precisa de pelo menos 200;
  - a contagem por tag ou categoria é ajustada pela fração de endereços de notícia na amostra de 20. Abaixo de 0,9, ela vira estimativa (total × fração). O limite de 0,9 é escolha de projeto;
  - títulos e páginas de notícia abertas passam a vir só de endereços de notícia.
- **R7, seção:** os links dentro de `nav`, `header`, `footer`, `aside` e `role="navigation"` não contam como notícia da seção.
- **R8, conferência:**
  - tabela nova `diag_r4_amostra_urls.csv`, com até 30 endereços contados e até 10 não contados por método e por host, para a conferência manual no passo 6;
  - a prévia mostra os sitemaps declarados, o resultado de cada arquivo filho do sitemap, os tipos de post e a amostra, e exemplos de endereços contados e não contados.

As regras do C7 continuam as mesmas: pelo menos 100 na contagem exata ou 200 na estimativa.

**Entrega:** espelho `registros/2026-11-27/cd07b_A_diag_r4_102/`, com `SHA256SUMS`:
- `diag_candidatos_cd07b_r4.py`, revisão 1.0.2, sha256 e58504c4…, 1.988 linhas;
- `INSTRUCOES_CD07b_r4_102.md`.

Na instalação, a 1.0.1 vai para `archive/CD07bA_R4_R101_20261127/`.

**Testes:**
- **Self-test:** 101 verificações no contêiner; 102 com a triagem real, aqui e na VM do usuário (Python 3.10). No WSL, com o CD01, devem ser 103.
- **Site simulado parecido com o fiis.com.br:**
  - a categoria tem só fichas, e a fração de notícias é 0;
  - o tipo "noticias" tem 900 posts na janela, e as 3 páginas da amostra têm 60, 40 e 20 notícias de FII;
  - resultado: estimativa de 360 e C7 "sim" pela amostra, com títulos e páginas abertas só de notícias e o mais antigo de 2015.
- **Seção simulada com o mesmo menu em cabeçalho, `nav`, `role="navigation"`, barra lateral e rodapé:** só os 2 links do corpo contam.
- **Domínio antigo que manda o artigo para a página geral:** resultado `nao_redireciona_para_outra_pagina`.
- **Mutação:** retirar R5, R6 (tipos, filtro de notícia, páginas da amostra ou ajuste da taxonomia) ou R7 faz o self-test falhar.
  - Na primeira rodada, a retirada do ajuste da taxonomia não foi pega, porque no site simulado a amostra já levava a "sim".
  - Foi acrescentado um teste em que só o ajuste decide o resultado (150 posts na categoria com fração 0, 0,5 e 1).

**Situação:** aguardando o usuário instalar a 1.0.2 e rodar a nova prévia nos mesmos 4 sites. O `--write` vem só depois dela.

## N8z. Prévia da revisão 1.0.2 (18h21) e revisão 1.0.3 (27/11/2026)

**Prévia da 1.0.2 no WSL:** os sha256 conferem; self-test com 103 verificações; a 1.0.1 foi para `archive/CD07bA_R4_R101_20261127/`. Foram 73 pedidos em 0,06 h.
- **sunoresearch.com.br:** agora dá `nao_redireciona_para_outra_pagina` nas 2 URLs de evidência (R5 funcionou). Os artigos antigos da Suno caem na página geral de artigos.
- **fiis.com.br:** o R6 funcionou.
  - Tipos de post: post, article, gestora, news, web-story, web-story-font e web-story-page.
  - "news": 12.938 posts na janela; 196 notícias de FII em 238 da amostra (82%); estimativa de 10.655.
  - "article": 525 na janela; estimativa de 147.
  - "post": 668 na janela, nenhum de notícia (128 fichas de fundo).
  - Total estimado: 10.802, com C7 "sim" pela amostra; o mais antigo na janela é de 12/09/2018.
  - As 3 páginas abertas não têm paywall e trazem a data (`article:published_time`).
  - As fichas de fundo deixaram de contar.
- **investidor10.com.br:** os links do menu saíram (R7), e 20 dos 24 arquivos do sitemap foram lidos com status 200.
  - Ainda contam como notícia listas como `/fiis/segmento/tit-e-val-mob/` e `/fiis/rankings/mais-buscados/tit-e-val-mob/`, cujo código de segmento tem hífens.
  - As notícias de verdade estão em `/noticias/...` (2 das 3 páginas abertas, com data no JSON-LD).
  - A estimativa de 1.874 está inflada.
- **valor.globo.com:** sem sitemap declarado, `/sitemap.xml` 404, sem API e sem seção de FII na página inicial. Fica "indeterminado", para a decisão do usuário.
- **C2:** sem os links do menu, nenhum dos 4 deu "sim". No fiis.com.br, as notícias de FII vêm pela API e abrem sem paywall, mas a regra só olhava a página de seção, que era a categoria das fichas.
- **Risco notado no código:** a consulta lê no máximo 4 tipos de post, em ordem alfabética. No fiis.com.br, o tipo "news" só entrou porque era o quarto.

**Proposta da revisão 1.0.3:** feita na conversa, com quatro correções. **Aprovada com "ok" às 18h24.**
- **R9, sinal editorial no sitemap:** conta só a URL de FII com cara de notícia que tenha pelo menos um destes sinais:
  - um trecho editorial no caminho: `/noticias/`, `/artigos/`, `/blog/`, `/colunas/`, `/analises/`, `/mercado/`, `/economia/`, `/financas/`, `/investimentos/`, `/negocios/` e semelhantes;
  - uma data (ano e mês) no caminho;
  - o arquivo do sitemap ser de notícias ou posts pelo nome.

  As URLs que passam no R1 mas não no R9 ficam em `sitemap_urls_fii_largo`, para comparação.
- **R10, amostra sorteada:** os 30 endereços contados e os 10 não contados por método são sorteados por reservatório (algoritmo R, descrito em [vitter1985reservoir]), com semente fixa por host (20261127 combinada com o sha256 do host). Todo endereço visto tem a mesma chance de entrar, e o sorteio se repete.
- **R11, C2 pelas notícias abertas:** `sim_por_noticias` quando os itens de FII vêm da API (amostra de tipos ou tag com fração de notícias de pelo menos 0,9) ou do sitemap, e pelo menos 2 das 3 notícias abertas respondem 200, sem login nem paywall. Com 2 ou mais abertas, mas com paywall, o resultado é `nao_paywall_nas_noticias`.
  - É a leitura operacional do C2 aprovado ("conteúdo de FII legível sem login nem assinatura") para os sites cuja listagem é a API ou o sitemap.
- **R12, ordem dos tipos de post:** primeiro o tipo comum "post", depois os tipos com nome de notícia (news, notícia, artigo, article, blog, coluna, análise, matéria, conteúdo), depois os outros. Web stories e AMP ficam de fora.

**Entrega:** espelho `registros/2026-11-27/cd07b_A_diag_r4_103/`, com `SHA256SUMS`:
- `diag_candidatos_cd07b_r4.py`, revisão 1.0.3, sha256 35e5cd3b…, 2.062 linhas;
- `INSTRUCOES_CD07b_r4_103.md`.

Na instalação, a 1.0.2 vai para `archive/CD07bA_R4_R102_20261127/`.

**Testes:**
- **Self-test:** 107 verificações no contêiner; 108 com a triagem real, aqui e na VM do usuário. No WSL, com o CD01, devem ser 109.
- **Testes novos:**
  - `/fiis/segmento/tit-e-val-mob/` não conta e aparece como `sem_sinal_editorial`;
  - casos de sinal editorial reais: Folha com data, G1 com `/noticia/`, sitemap de notícias e ranking do investidor10;
  - C2 `sim_por_noticias` com 3 notícias abertas, `nao_paywall_nas_noticias` com paywall, e nenhum "sim" com uma notícia só;
  - amostra sorteada que se repete entre duas execuções e se espalha pelas 3 páginas;
  - tipo "noticias" consultado antes de "aaa-galeria", "eventos" e "gestora", e web story fora.
- **Mutação:** retirar cada uma das correções R9 a R12, ou a exclusão dos web stories, faz o self-test falhar.

**Situação:** aguardando o usuário instalar a 1.0.3 e rodar a prévia nos mesmos 4 sites. Se a prévia não mostrar problema novo, vem o `--write` dos 117.
