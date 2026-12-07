# Proposta CD07b-A — Ampliação da lista de portais candidatos (v1.1, 27/11/2026)

- **Situação:** proposta. Nada é executado antes de "aprovado" ou "ok".
- **O que mudou da v1 para a v1.1** (pedido do usuário, 27/11, 14h41): o DuckDB é instalado no próprio `.venv_gilberto`, e não num ambiente separado. Mudam as seções 8, 10 e 11. O resto da v1 fica igual, com as recomendações A1c, A2b, A3a e A4a, com as quais o usuário concordou.
- **Origem:** decisão do usuário de 26/11, 21h50: ampliar a lista por procedimento documentado (registro P3, seção N8m).
- **Substitui:** o diagnóstico r3 (`registros/2026-11-26/diag_candidatos_cd07b.py`), que nunca rodou. O r3 fica guardado como registro.
- **Não muda:** o índice `cd07b_indice_v1` (Suno, InfoMoney e Money Times), as regras da CD07b v2 e a regra da E1b: a lista de fontes é congelada antes da fase 2.

---

## 1. Problema

A E1b aprovada cita seis candidatos como exemplos: Valor, Exame e E-Investidor (vindos da CD07a) e FIIs.com.br, Funds Explorer e Seu Dinheiro ("entre outros"). Os três últimos foram escolha nossa. Isso é uma amostra de conveniência, e um revisor pode perguntar por que esses portais e não outros.

A CD07a não serve sozinha como lista de partida: os portais especializados (Suno, FIIs.com.br, Clube FII e Funds Explorer) não aparecem no GDELT nem no CC-NEWS (seção N8d da Parte 2). A cobertura de cada fonte de notícias não é aleatória [fang2009media], e combinar várias fontes com peso por fonte melhora a medida [gao2022multiplenews, IS]. Por isso a escolha das fontes precisa ser ampla e reproduzível.

## 2. Desenho geral

O procedimento segue a lógica de uma revisão sistemática: critérios de elegibilidade definidos antes, e um fluxo registrado de identificação, triagem e inclusão, com a contagem de cada etapa [page2021prisma, Elsevier].

1. **Identificação:** quatro molduras de busca (seção 3), cada uma com regras fixadas nesta proposta.
2. **Triagem:** cada domínio identificado recebe decisão e motivo, pelos critérios da seção 4.
3. **Diagnóstico r4:** os que passam na triagem são conferidos nos próprios portais (seção 5).
4. **Lista final:** vai ao usuário com cada critério marcado. Com "ok", a lista é congelada.

O resultado é um diagrama de fluxo para o artigo: quantos domínios cada moldura achou, quantos saíram em cada etapa e por quê, e quantos entraram.

## 3. Identificação: as molduras (decisão A1)

Uma moldura é uma lista de onde se tiram os candidatos. Nenhuma lista sozinha cobre todos os portais. Usar várias molduras e registrar a sobreposição entre elas é o recurso clássico contra a subcobertura [lohr2021multipleframe].

### M1. Índice de URLs do Common Crawl (reproduzível)

O Common Crawl publica, para cada coleta mensal, um índice de URLs em Parquet, gratuito, com host, domínio, caminho e idioma [commoncrawl_urlindex2026]. Qualquer revisor pode repetir a consulta na mesma coleta.

- **Coletas:** a primeira coleta de cada ano, de 2013 (CC-MAIN-2013-20, a primeira do índice) a 2026.
- **Filtro:**
  - host com domínio de topo `.br`;
  - resposta HTML com status 200;
  - caminho da URL com termo de FII (`fundos-imobiliarios`, `fundo-imobiliario`, `/fii/`, `/fiis/`, `fii-`, `-fii-`, `ifix`) ou com um dos 346 tickers do U0 como palavra inteira (por exemplo, `mxrf11`, mas não `mxrf110`).
- **Saída:** por host (sem `www.`), o número de URLs distintas, as coletas em que aparece e 3 URLs de exemplo.
- **Corte:** entram na triagem os hosts com pelo menos 20 URLs distintas somando as coletas. É escolha de projeto, para cortar páginas soltas.
- **Orçamento:** cada coleta tem cerca de 300 GB de índice, mas a consulta lê só algumas colunas [commoncrawl_urlindex2026]. A prévia mede o volume lido numa coleta. O teto é de 40 GB lidos ao todo. Se não couber, usa-se o maior número de coletas que cabe, espaçadas igualmente no tempo e sempre com a mais recente. A regra fica fixada aqui, antes de ver qualquer domínio.
- **Limitações:**
  - o Common Crawl não é uma amostra representativa da web, e há sites que bloqueiam o seu robô [baack2024commoncrawl]. A própria Suno bloqueia o CCBot no robots.txt (seção N8i da Parte 3);
  - o filtro `.br` deixa de fora portais em `.com` (Exame, Valor). Eles chegam pelas molduras M2 a M4;
  - portais cujos endereços não têm termo de FII nem ticker também escapam.

### M2. Buscador com consultas fixas

Usar consultas a um buscador para achar fontes de um tema é um método conhecido de montagem de corpora [baroni2004bootcat]. O ponto fraco é a reprodutibilidade: resultados de buscador comercial mudam sem aviso e o funcionamento não é documentado [kilgarriff2007googleology]. Por isso as consultas ficam fixadas aqui, e tudo o que voltar fica registrado.

- **Consultas genéricas (6):** "fundos imobiliários notícias"; "FII notícias"; "IFIX notícias"; "fundo imobiliário anuncia dividendos"; "fundo imobiliário fato relevante"; "fundos imobiliários mercado análise".
- **Consultas por fundo (30):** "<TICKER> notícias", para 30 tickers sorteados entre os 346 do U0. O sorteio é feito sobre a lista em ordem alfabética, com semente 20261127 (Python, `random.Random(20261127).sample(lista, 30)`). Não usa a cobertura da fase 1, para não favorecer os fundos que já têm notícia.
- **Quem faz:** o Claude, com a ferramenta de busca dele, todas as consultas no mesmo dia.
- **Registro:** consulta, data, posição, URL e host de cada resultado, num CSV com sha256.
- **Corte:** nenhum. Todo host que aparecer vai para a triagem.
- **Limitação:** a região do buscador do Claude não é configurável. A alternativa seria o usuário rodar as 36 consultas no navegador, sem login, o que é mais trabalhoso e mais sujeito a erro.

### M3. Literatura e datasets

Os veículos citados como fonte em estudos e datasets de PLN financeiro em português: [santos2023finbertptbr], [lucasalmda2025ptnews], [carosia2021investment, Elsevier], [januario2022] e [meier2026finbertimbau], mais os links do orientador (seção N8h da Parte 3). Corte: nenhum.

### M4. Tabela de domínios da CD07a

Os domínios de `cd07a_dominios_pt.csv` (GDELT e CC-NEWS, já com sha256 no manifesto da CD07a) com pelo menos uma URL ou um título com termo de FII ou ticker. Corte: nenhum.

### Opções

- **A1a:** só M2 (buscador). É rápido, mas não é reproduzível.
- **A1b:** só M1 (Common Crawl). É reproduzível, mas perde portais que bloqueiam o robô, como a Suno.
- **A1c (recomendada):** as quatro molduras. Cada domínio guarda quais molduras o acharam, e a sobreposição entra no relatório.

## 4. Triagem: critérios de inclusão (pré-registrados)

A unidade é o **veículo**, identificado pelo host (por exemplo, `einvestidor.estadao.com.br`).

| Código | Critério | Como se confere |
|---|---|---|
| C1 | Veículo em português, voltado ao Brasil, que publica notícias ou análises editoriais sobre FIIs | Triagem, pelo host e pelas URLs de exemplo |
| C2 | Seção ou tag de FII legível sem login nem assinatura | Diagnóstico r4 |
| C3 | Não é só republicação do FNET nem agregador de links de outros portais | Diagnóstico r4, em 20 títulos (decisão A3) |
| C4 | Não é fórum, rede social, área de comentários nem página só de dados (cotação ou ficha de fundo sem texto editorial) | Triagem |
| C5 | O robots.txt permite os caminhos necessários ao coletor do projeto (regra E7a) | Diagnóstico r4 |
| C6 | Há meio auditável de listar o histórico (API do WordPress, sitemap ou listagem paginada) e de obter a data de publicação de cada item | Diagnóstico r4 |
| C7 | Volume mínimo de itens de FII na janela do painel (decisão A2) | Diagnóstico r4 |
| C8 | Itens dentro da janela de 04/01/2010 a 10/08/2026 | Diagnóstico r4 |

- **Item de FII:** o mesmo critério da fase 1: tag ou categoria de FII, ou termo de FII ou ticker no título ou no endereço.
- **Opinião:** colunas e análises não excluem o veículo. O gênero é marcado depois, pela regra N5.4.
- **Paywall parcial:** o veículo entra se a seção de FII for aberta; os itens fechados ficam marcados e saem na fase 2.
- **Todo domínio** identificado recebe decisão e motivo no arquivo de triagem, inclusive os excluídos.

### Decisão A2: volume mínimo (C7)

- **A2a:** sem mínimo.
- **A2b (recomendada):** pelo menos 100 itens de FII na janela (ou sem data). Uma fonte com menos de 100 itens em 16 anos dá menos de 0,12 item por semana e não sustenta um peso por fonte estimado [gao2022multiplenews, IS]. O valor de 100 é escolha de projeto.
- **A2c:** pelo menos 1.000 itens. Deixaria de fora fontes menores, mas ainda úteis.

### Decisão A3: portais que republicam o FNET (C3)

Um portal é tratado como republicação se mais da metade de 20 títulos de FII forem documentos do FNET (fato relevante, comunicado ao mercado, informe, relatório gerencial, aviso aos cotistas) ou links para o FNET.

- **A3a (recomendada):** entra só como conferência cruzada com o FNET, não como notícia, para não contar o mesmo documento duas vezes. É a regra já adotada para o Clube FII na CD07b.
- **A3b:** entra como notícia, e a sobreposição é medida depois pela V-N4.

## 5. Diagnóstico r4

É uma extensão do script r3, com a mesma identificação do coletor (e-mail institucional), 6 s entre pedidos e as respostas guardadas com sha256. Os arquivos ficam fora do dataset, como nos diagnósticos anteriores.

Para cada veículo que passou na triagem:
1. robots.txt, conferido para o user-agent do coletor (C5);
2. API do WordPress: busca de tags e categorias de FII; se houver, o total de posts (`X-WP-Total`) e o post mais antigo (C6, C7, C8);
3. sitemaps declarados no robots.txt: só o índice e até 20 arquivos filhos, para contar endereços de FII quando não há API;
4. a página de seção ou tag de FII (C2) e, pela paginação, uma estimativa do número de itens;
5. 20 títulos de FII, da API ou da listagem (C3);
6. **decisão A4:** páginas de notícia (C2 e C6).
   - **A4a (recomendada):** até 3 páginas de notícia por veículo, para ver se há paywall e se a data de publicação está na página. Ficam só no diagnóstico.
   - **A4b:** nenhuma. A conferência fica para a fase 2, com o risco de incluir um portal que depois se mostra fechado.

Se nenhum meio der a contagem do C7, o veículo vai à decisão do usuário marcado como "indeterminado".

## 6. Validações

| Código | O que mede | Critério |
|---|---|---|
| V-A1 | Sensibilidade relativa de cada moldura: quantas das 3 fontes já incluídas (Suno, InfoMoney, Money Times) ela acha, e quantos domínios só ela acha | Relatar por moldura. A união das molduras precisa achar as 3; se não achar, a descoberta volta ao usuário antes da triagem |
| V-A2 | Registro completo | 100% dos domínios identificados com decisão e motivo |
| V-A3 | Conferência da triagem pelo usuário | 20 exclusões sorteadas (semente 20261127 + 1), ou todas se forem menos. Com mais de 2 discordâncias, a triagem é refeita com as regras esclarecidas |

A V-A1 segue a ideia de medir recall de termos de busca contra itens conhecidos [stryker2006searchterms]. Termos de busca não validados distorcem análises automáticas de conteúdo [mahl2023noise].

## 7. Congelamento e depois

- **Saídas:**
  - `cd07b_descoberta_v1/`: as listas das quatro molduras, o arquivo de triagem, o relatório das validações e o diagrama de fluxo, com manifesto e sha256;
  - `cd07b_lista_fontes_v1.yaml`: a lista final, com cada critério marcado.
- **Congelamento:** só com "ok" do usuário na lista final. O sha256 da lista entra no registro e pode ir ao orientador junto com o do manifesto da fase 1 (prova de data, regra E6).
- **Depois:** os portais novos entram numa versão 3 da configuração e, se precisarem de código novo (por exemplo, sites sem WordPress), numa revisão do coletor com proposta própria. A fase 1 dos portais novos sai numa pasta nova, `cd07b_indice_v2`; a `cd07b_indice_v1` não é tocada.

## 8. Interfaces e arquivos

- `cd07b_descobrir_cc.py` (M1), novo, roda no WSL:
  - lê os 346 tickers do CD01, com sha256 conferido;
  - consulta o índice por HTTPS (`https://data.commoncrawl.org/cc-index/table/cc-main/warc/`);
  - estágios: `--self-test`, prévia (uma coleta, mede bytes e tempo) e `--write`;
  - publica em pasta nova, sem sobrescrita, com manifesto.
- **Pacote novo:** DuckDB, para ler o Parquet por HTTPS, instalado no `.venv_gilberto` (decisão do usuário de 27/11). Para o ambiente continuar reproduzível, a instalação:
  - usa uma versão fixa, escolhida no dia da instalação (a estável mais recente para Python 3.12);
  - baixa o arquivo, confere o sha256 com o publicado pelo PyPI e instala com `--require-hashes --no-deps`;
  - grava um lock próprio com a versão e o hash, ao lado do lock da fase A;
  - guarda o `pip freeze` de antes e de depois: a única diferença permitida é o DuckDB. O `pip check` precisa passar;
  - roda de novo o self-test da CD07b 1.0.1, para mostrar que nada do que já funciona mudou.
- `diag_candidatos_cd07b_r4.py`: extensão do r3, sem pacote novo.
- **M2, M3 e M4:** feitas pelo Claude, com os CSVs entregues no espelho (`registros/2026-11-27/`) e sha256.

## 9. Testes

- **Self-test do M1, offline:**
  - Parquet sintético com hosts `.br` e de fora;
  - ticker como palavra inteira (`mxrf11` entra, `mxrf110` não);
  - termos de FII no caminho;
  - corte de 20 URLs;
  - regra do orçamento;
  - recusa de sobrescrita.
- **Sorteio do M2:** reproduzido duas vezes, com a lista impressa no log.
- **Self-test do r4:** API simulada, sitemap simulado, robots.txt com bloqueio e contagem dos 20 títulos de FNET.

## 10. Riscos e limitações

- **Tempo:** é a principal desvantagem. A fase 2 atrasa; a prévia do M1 mede o custo antes do `--write`.
- **Triagem por um só juiz** (o Claude). A V-A3 e a revisão da lista final pelo usuário reduzem o risco.
- **M2 não é reproduzível,** e o M1 tem viés de cobertura. A combinação das molduras e a V-A1 tornam isso visível no artigo, em vez de escondido.
- **Pacote novo no ambiente do projeto:** é mais uma dependência a documentar no artigo. O risco de quebrar o que já roda é pequeno e fica conferido pelo `pip freeze`, pelo `pip check` e pelo self-test da CD07b.
- **Termos de uso:** continua valendo a decisão de 20/11 (raspar sem pedir autorização). Login, paywall, fórum e comentários seguem fora.

## 11. Ordem de execução, depois do "ok"

1. **Claude:** M3 e M4, a partir dos documentos e da tabela da CD07a.
2. **Claude:** M2, as 36 consultas.
3. **Claude:** script do M1 com self-test e bloco de instalação. **Usuário:** instala o DuckDB no `.venv_gilberto` pelo bloco, roda self-test, prévia e `--write` no WSL.
4. **Claude:** triagem, V-A1 e V-A2. **Usuário:** V-A3 (20 exclusões).
5. **Usuário:** roda o diagnóstico r4.
6. **Claude:** lista final. **Usuário:** "ok" para congelar.

## 12. Decisões pedidas

- **A1:** molduras de descoberta (recomendada: A1c, as quatro).
- **A2:** volume mínimo (recomendada: A2b, pelo menos 100 itens).
- **A3:** portais que republicam o FNET (recomendada: A3a, só como conferência cruzada).
- **A4:** páginas de notícia no diagnóstico (recomendada: A4a, até 3 por veículo).

## 13. Referências, por nível

- **Information Sciences:** [gao2022multiplenews] (várias fontes de notícia com peso por fonte). Nada sobre descoberta ou seleção de fontes na web.
- **Elsevier:**
  - [chakrabarti1999focused] (*Computer Networks*): descoberta de recursos da web sobre um tema, a partir de exemplos;
  - [page2021prisma] (*Journal of Clinical Epidemiology*): critérios de elegibilidade e fluxo de identificação, triagem e inclusão;
  - [carosia2021investment] (*Expert Systems with Applications*): notícias brasileiras coletadas direto dos portais.
- **Outros:**
  - descoberta por consultas: [baroni2004bootcat];
  - limites do buscador: [kilgarriff2007googleology];
  - validação de termos de busca: [stryker2006searchterms], [mahl2023noise];
  - várias molduras: [lohr2021multipleframe];
  - Common Crawl: [baack2024commoncrawl], [commoncrawl_urlindex2026];
  - cobertura não aleatória: [fang2009media];
  - fontes da moldura M3: [santos2023finbertptbr], [lucasalmda2025ptnews], [januario2022], [meier2026finbertimbau].
- **Preprints:** nenhum.
