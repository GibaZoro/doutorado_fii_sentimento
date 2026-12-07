# PROPOSTA CD07a — Script de sondagem das fontes de notícias e opiniões (contagens, sem montar corpus)

- **Data:** 15/11/2026. **Situação: aprovada pelo usuário em 15/11/2026** ("Aprovado"), com as recomendações E1–E5 sem ajuste.
  - A revisão 1.0.0 do script foi implementada em 15/11.
  - O self-test passou no ambiente do Claude (Python 3.13, pandas 3) e na VM (Python 3.10, pandas 2.3), com 78 verificações.
  - Arquivo: `registros/2026-11-15/cd07a_v1/cd07a_sondar_noticias.py`, sha256 665d4402…
- **Regra de aprovação (definida pelo usuário em 15/11):** só valem as palavras "aprovado" ou "ok". Outras respostas, como "vamos lá", servem para tirar dúvidas e não aprovam nada.
- **Base:** `PROPOSTA_CD07_noticias_fontes_abertas_v1.md`.
- **Decisões do usuário em 15/11, depois das dúvidas, com a mensagem "Aprovado":**
  - **D1 aprovada:** a direção da proposta CD07 (sondagem só de contagem primeiro; regras de `available_at`, vínculo e novidade; validações V-N1 a V-N5).
  - **D2 aprovada pelo usuário:** o texto de arquivos públicos e de datasets declarados abertos pode ser **processado só internamente**. O original fica no arquivo privado do projeto. O pacote público, que poderá ir para o Zenodo como o orientador sugeriu, leva só link, localização no arquivo, hash, datas e escores.
  - **D5:** notícias e opiniões ficam juntas na **sondagem** e separadas na **medida**. Cada tipo vira uma variável própria; comentários de pessoas seguem as regras da LGPD.
- **Script novo:** `scripts/cd07a_sondar_noticias.py`, revisão 1.0.0. Usa só a biblioteca padrão (urllib, gzip, zipfile, csv, json, hashlib, re) e o pandas com pyarrow já instalado no `.venv_gilberto`, apenas para ler os parquets do CD01. Nenhum pacote novo.
- **O que ele não faz:**
  - não monta o corpus de notícias;
  - não guarda o texto de nenhuma notícia;
  - não acessa portal de notícias diretamente.

  Guarda só contagens, URLs, datas e ponteiros (arquivo, posição e hash) para a coleta futura.

---

## 1. Problema

A proposta CD07 condiciona tudo a uma pergunta: **quantas notícias e colunas citam os 346 FIIs, por ano e por fonte?** Ninguém mediu isso. O resultado decide, pela V-N1 já fixada, se o sinal de imprensa será por fundo ou setorial. Também mostra quais domínios em português publicam sobre FIIs, para registrarmos a situação de licença de cada um (V-N5).

## 2. O que a checagem técnica de hoje mostrou

| Fonte | Situação em 15/11/2026 | Uso na sondagem |
|---|---|---|
| **Infini-News (índice de contagem)** | O endpoint de contagem está restrito à rede da universidade de Graz; a equipe busca liberação para acesso externo | **Fora por ora.** O registro fica no manifesto. O D4 (pedido de acesso) fica para depois. |
| **GDELT 2.0, fluxo traduzido** | Lista própria de arquivos (`masterfilelist-translation.txt`), com lotes de 15 min. O arquivo GKG mais recente tinha 6,66 MB compactado. O campo `TranslationInfo` traz a língua de origem (`srclc:`). | **M1:** amostra sistemática de arquivos GKG, guardando só as linhas com origem em português. |
| **CC-NEWS (Common Crawl)** | Arquivos WARC por mês. O tamanho de cada arquivo é medido na prévia, com pedido HEAD, antes de qualquer download. | **M2:** amostra de arquivos WARC, lida em fluxo. Guarda contagens e ponteiros, nunca o texto (permitido por D2). |
| **Wayback Machine (CDX)** | Consulta por URL exata é aberta. Consultas por domínio ou prefixo podem exigir autorização em sites populares, segundo um relato de maio/2026. Há limite de frequência. | **M3:** datas de captura de uma amostra de URLs achadas em M1/M2. A consulta por domínio é tentada uma vez por domínio, e a recusa fica registrada. |
| **Notícias da CVM (gov.br)** | O rodapé declara CC BY-ND 3.0. A listagem tem data e resumo por item, 30 por página, com o parâmetro `b_start:int` (cerca de 177 páginas). Não há RSS. | **M4:** percorre a listagem (título, data, resumo, URL) e conta menções a FII. A licença é conferida em cada página. |
| **Agência Brasil** | Reprodução autorizada para fins jornalísticos. Uso em pesquisa ainda sem confirmação escrita. | Sem acesso direto. Entra só pelas contagens de domínio em M1/M2. |
| **Datasets (Hugging Face)** | Um exemplo encontrado: `lucasalmda/pt-br-financial-news-sentiment`, com notícias de InfoMoney, Valor e Exame de 2016 a 2025. Traz URL, data de publicação, título e descrição, **sem o texto completo e sem data de captura**. A ficha declara MIT e também que os artigos vêm de publicações protegidas por direito autoral, para uso em pesquisa e ensino. A ficha mostra totais diferentes em lugares diferentes (43.363 e 56.498). | **M5:** (a) inventário por metadados da API do Hugging Face (licença declarada, campos, datas); (b) contagem de tickers nos títulos e descrições desse dataset. |

## 3. Entradas (somente leitura)

**Lista de FIIs:** `data/text_corpus/registry/cd01_v1/`, com o manifesto e o sha256 conferidos.
- `cd01_cadastro_fiis.parquet` dá os tickers.
- `cd01_denominacoes_fiis.parquet` dá os nomes. Os nomes só entram como **contagem de menor confiança**, porque o próprio CD01 diz que nomes observados não habilitam associação automática.
- As colunas são conferidas na implementação. O self-test lê o arquivo real quando ele existe, como no CD06.

**Termos genéricos**, numa lista versionada no script:
- "fundo imobiliário", "fundos imobiliários", "FII", "FIIs", "IFIX";
- nas URLs: `fundos-imobiliarios`, `fii`.

**Seções de opinião na URL**, para a marca de gênero de D5: `/colunas/`, `/coluna/`, `/opiniao/`, `/analise/`, `/blog/`.

## 4. Módulos

| Módulo | O que faz | Volume padrão (estimado na prévia) | O que guarda |
|---|---|---|---|
| **M1 GDELT** | Sorteia **1 arquivo GKG traduzido por semana**, de 19/02/2015 até hoje, com semente fixa e posição sorteada dentro da semana. Guarda as linhas com `srclc:por`. Extrai domínio, data do lote e URL. Marca as URLs com ticker, termo de FII ou seção de opinião. | Cerca de 610 arquivos, por volta de 4 GB se mantido o tamanho atual. A prévia calcula o valor exato pela lista de arquivos. | Os zips do GDELT (dado aberto, guardados como originais em `raw/gdelt/`); contagens por domínio e ano; URLs com marca. |
| **M2 CC-NEWS** | Sorteia arquivos WARC **estratificados por ano**, dentro de um **orçamento de download** (padrão de 20 GB). Lê cada arquivo em fluxo e, nos registros HTML em português (domínio `.br` ou `lang="pt"`), conta: artigos; menções a cada ticker no `<title>` e no corpo sem script/estilo; termos de FII; seção de opinião. Lê também a data declarada nas metatags (`article:published_time` e similares). | Até 20 GB, ajustável. | Por artigo com menção: URL, arquivo WARC, posição, tamanho, `WARC-Record-ID`, `WARC-Date`, hash do conteúdo e data declarada. **Nenhum texto.** |
| **M3 Wayback** | Para até 300 URLs sorteadas entre as achadas em M1/M2: primeira captura por URL exata. Tenta uma consulta por domínio para cada um dos 20 domínios com mais menções e registra a resposta (ok, 403 ou 429). | Cerca de 320 consultas, com pausa. | Data da primeira captura e status HTTP. |
| **M4 CVM** | Percorre a listagem de notícias da CVM. Conta itens que citam FII ou ticker no título ou no resumo. Confere o rodapé de licença em cada página. | Cerca de 180 páginas HTML. | Data, título, resumo, URL, marcas e hash do rodapé. O conteúdo é CC BY-ND e pode ser guardado sem alteração. |
| **M5 Datasets** | (a) Busca de metadados na API do Hugging Face (`language:pt` e palavras-chave de finanças e notícias). (b) Contagem de tickers e termos nos títulos e descrições do dataset `lucasalmda/pt-br-financial-news-sentiment`, por ano. | Metadados mais um arquivo de dezenas de MB. | Inventário (nome, licença declarada, campos, datas, se o texto completo está presente); contagens. Os títulos não são republicados. |

**Ritmo de acesso:** uma conexão por vez, pausa de 1 s entre pedidos a um mesmo serviço, até 6 tentativas com espera crescente e respeito ao cabeçalho `Retry-After`. O User-Agent é acadêmico, sem e-mail. Uma fonte que falha não derruba as outras: a falha fica registrada no manifesto.

## 5. Saídas

Em `data/text_corpus/registry/cd07a_sondagem_v1/`, pasta nova com manifesto e sem sobrescrita:

- `cd07a_contagens_ticker_ano_fonte.csv`: ticker × ano × fonte, com menções no título e no corpo, artigos distintos e marca de opinião;
- `cd07a_dominios_pt.csv`: domínio, artigos na amostra por ano, fração com menção a FII, situação de licença (`aberta`, `jornalistica`, `terceiros`, `desconhecida`) e fonte da situação;
- `cd07a_ponteiros_ccnews.csv` e `cd07a_urls_gdelt.csv`: ponteiros para a coleta futura;
- `cd07a_wayback.csv`, `cd07a_cvm_noticias.csv` e `cd07a_datasets_inventario.csv`;
- `cd07a_resumo.txt`, que traz:
  - as estimativas por ano para o conjunto inteiro (fração da amostra × total de arquivos), com IC por bootstrap por arquivo;
  - a **V-N1 preliminar**: limite superior da fração de semanas-FII com menção, antes de duplicatas e de checar o vínculo;
  - a diferença entre `WARC-Date`, data declarada e primeira captura no Wayback, uma prévia da V-N3;
- `cd07a_manifesto.json`: parâmetros, sementes, versões, sha256 das entradas e saídas, contagem de pedidos HTTP por fonte e falhas.

## 6. Como roda (padrão de sempre)

1. `--self-test`: testa tudo sem rede. Usa arquivos sintéticos: um WARC gzip com vários membros, um zip do GKG, respostas CDX em JSON, HTML da CVM e JSON da API do Hugging Face.
2. **Prévia, sem `--write`:** baixa só as listas (de arquivos do GDELT e de WARCs do CC-NEWS, primeira página da CVM, metadados do Hugging Face). Faz pedidos HEAD para medir os arquivos sorteados. Mostra o plano: quantos arquivos, quantos GB e tempo estimado. **Nada de conteúdo é baixado.**
3. **Com `--write`:** executa e publica. Aceita `--modulos M1,M2,...` para rodar por partes e `--orcamento-gb` para o M2.

## 7. Testes do self-test

- Leitor de WARC: gzip com vários membros, registro `response` com cabeçalho HTTP, `Content-Length` exato, registros não HTML ignorados.
- Ticker:
  - casa só os tickers da lista, com fronteira de palavra (`XPML11` casa; `XPML110` e `AXPML11` não);
  - `KLBN11` (unit de ação) não conta, porque não está na lista.
- Português: domínio `.br` ou `lang="pt"`; domínio `.pt` registrado à parte.
- Seção de opinião pela URL.
- Metatag de data declarada em três formatos.
- GKG: filtro `srclc:por` e extração de domínio.
- Amostragem: reprodutível com a mesma semente, estratificada por ano e dentro do orçamento.
- CVM: paginação e conferência do rodapé (falha se o texto da licença mudar).
- Publicação: não sobrescreve; o manifesto confere.
- Falha de rede simulada (403, 429, tempo esgotado): registrada sem derrubar a execução.

O self-test roda no ambiente do Claude e na VM, e depois no projeto.

## 8. Riscos e limites

- **É uma estimativa:** amostra de cerca de 0,15% dos lotes do GDELT e de uma fração dos WARCs do CC-NEWS. FIIs pequenos podem ter zero menções na amostra mesmo aparecendo na imprensa. Por isso a V-N1 preliminar é relatada com IC e a decisão final usa a coleta.
- **Menção ≠ notícia sobre o fundo:** um ticker em "mais lidas" ou num menu infla a contagem. Por isso o título e o corpo são contados separadamente. A precisão real é medida na V-N2, na coleta.
- **Wayback:** consultas por domínio podem ser recusadas. Nesse caso a prova temporal fica com o CC-NEWS e o GDELT.
- **CC-NEWS:** a cobertura de portais brasileiros é desconhecida e é justamente o que se mede. Conteúdo removido no futuro (pedidos de editores em 2026) não afeta a sondagem, porque ela guarda ponteiros. Afeta a coleta, que por isso guardará os originais.
- **Volume:** cerca de 24 GB de download no padrão (M1 + M2). A prévia mostra o número exato antes de qualquer coisa.
- **Tempo:** não estimado aqui. Depende da sua conexão; a prévia estima.

## 9. Decisões pedidas

| Código | Pergunta | Recomendação |
|---|---|---|
| **E1** | Orçamento do M2 (CC-NEWS) | 20 GB, ajustável depois da prévia |
| **E2** | Amostra do M1 (GDELT) | 1 arquivo por semana (cerca de 4 GB). Um por dia daria cerca de 28 GB. |
| **E3 = D3** | 346 FIIs | Sim. O piloto de 20 é relatado à parte. |
| **E4** | Guardar os zips do GDELT como originais | Sim. É dado aberto e permite refazer a sondagem. |
| **E5 (opcional)** | Contagem completa do GDELT pelo BigQuery (cota gratuita do Google, exige conta sua) | Não agora. Só se a amostra deixar dúvida. |

Para aprovar, responda "aprovado" ou "ok", com ajustes em E1–E5 se quiser. Depois disso implemento a revisão 1.0.0, rodo o self-test no ambiente do Claude e na VM e entrego o bloco de instalação com prévia.
