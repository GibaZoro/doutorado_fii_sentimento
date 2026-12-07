# Proposta CD07b — revisão 1.0.1 do script (ajustes da fase 1)

- **Data:** 26/11/2026.
- **Base:** proposta `PROPOSTA_CD07b_coleta_portais_v2.md`, aprovada em 20/11 (16h45). Esta revisão não muda o desenho aprovado (fases, portões, meta de 200, janela do painel, três hashes, Zenodo só com autorização). Ela corrige o que a prévia mostrou e acrescenta uma forma de listar as notícias.
- **Situação:** aguarda "aprovado" ou "ok". Nenhum `--write` foi rodado.

---

## 1. Evidências (26/11/2026)

Arquivos no espelho, em `registros/`:

| O quê | Arquivo | sha256 |
|---|---|---|
| Self-test no WSL (74 verificações) | `2026-11-20/cd07b_selftest_20261126.log` | 915d0944… |
| Prévia da fase 1 | `2026-11-20/cd07b_previa_20261126.log` | bfdf6d84… |
| Diagnóstico 1 (6 pedidos) | `2026-11-26/diag_cd07b/SHA256SUMS.txt` | e90e3e0f… |
| Diagnóstico 2 (10 pedidos) | `2026-11-26/diag_cd07b_r2/SHA256SUMS.txt` | 0102d803… |

Os diagnósticos usaram a mesma identificação do coletor, com 6 s entre os pedidos. Os arquivos guardam as respostas como vieram.

## 2. O que foi encontrado

### Suno
- A listagem da tag funciona, com data e hora em cada item.
- **Problema:** cada página tem 10 notícias na lista principal (`div.cardsPage__listCard`) e mais 6 da barra lateral ("mais lidas" e "últimas notícias", em `aside.sidebarNoticias`), que não são da tag. Por isso a prévia contou 16 por página e estimou cerca de 7,6 mil notícias.
- A API do WordPress informa **4.780** posts com a tag (id 315), o que bate com cerca de 10 por página em 473 páginas.

### InfoMoney
- A página "tudo sobre fundos imobiliários" é um guia com 7 cartões. O resto carrega por JavaScript. A página 2 devolve os mesmos 7 cartões. **A listagem HTML não dá acesso ao histórico.**
- O índice de sitemaps tem 316 arquivos mensais `msm-post-sitemap-AAAA-MM.xml`, de 1999-09 a 2026-11. O filtro da 1.0.0 deixou todos de fora; só o sitemap de notícias recentes foi lido.
- O arquivo de 2019-05 tem 839 URLs. Todas as datas de modificação (`lastmod`) são de 01/05/2019 em diante, o que é coerente com arquivos organizados pelo mês de publicação. **Só 3 dessas URLs** têm termo de FII ou forma de ticker no endereço: o filtro por URL acha pouco.
- A API do WordPress responde:
  - tag 615 (`fundos-imobiliarios`): contagem de 3.666;
  - `/wp/v2/posts` com essa tag: **3.194** posts (cabeçalho `X-WP-Total`), em 32 páginas de 100;
  - o post mais antigo é de 22/02/2006;
  - cada item traz id, título, link, data de publicação no fuso do site e em GMT, e data de modificação.
  - A diferença entre 3.666 e 3.194 são conteúdos de outros tipos com a mesma tag (por exemplo, patrocinados ou colunas), que o endpoint de posts não devolve.

### Money Times
- **Problema 1:** a listagem pegava 3 links de fora da lista principal: o menu do topo ("Central de Fundos Imobiliários"), a barra "Tempo real" e o rodapé. A lista da tag fica em `main .news-list` (10 notícias por página).
- A paginação mostra só 5 links por vez, mas continua: a página 6 aponta para a 7 e a 8. O `--write` percorreria tudo; a estimativa da prévia (65 notícias) é que estava baixa.
- **Problema 2:** o sitemap foi desligado pelo próprio site. O endereço declarado no robots.txt redireciona para a página inicial (resposta 301, marcada como redirecionamento do Yoast), e o sitemap de notícias declarado dá 404. O "XML inválido" da prévia era a página inicial.
- A API do WordPress responde: tag 129168, contagem de 4.469; **4.065** posts em 41 páginas de 100.

### Sobre a API do WordPress
- É a interface pública padrão do WordPress. Pela documentação oficial, `per_page` vai até 100, e as respostas paginadas trazem `X-WP-Total` (total de registros) e `X-WP-TotalPages` [wp_rest_paginacao].
- `date` é a data de publicação no fuso do site, `date_gmt` a mesma data em GMT, e `modified`/`modified_gmt` a última modificação [wp_rest_posts].
- O robots.txt dos três portais não restringe `/wp-json/`.
- Há precedente de uso acadêmico: a ferramenta CorPress monta corpora a partir da API de sites WordPress, para pesquisa [ford_corpress].

## 3. Decisões

### F1. Como listar as notícias de cada tag

| Opção | O que faz | Prós | Contras |
|---|---|---|---|
| **F1a (recomendada)** | API do WordPress como lista principal nos três portais; a listagem HTML continua na Suno e no Money Times, como conferência | Lista completa da tag, com data e hora de publicação já na fase 1 nos três portais; o total do site (`X-WP-Total`) permite medir se a coleta ficou completa; HTML e API se conferem | Mais pedidos (cerca de 900 páginas HTML), mas ainda dentro de cerca de 0,8 h por portal em paralelo |
| F1b | Só a API | Cerca de 120 pedidos no total, poucos minutos | Sem conferência independente; se a API omitir algo, ninguém percebe |
| F1c | Só HTML (como na 1.0.0) | Nada novo no método | InfoMoney fica sem histórico; Money Times e InfoMoney ficam sem data até a fase 2 |

- **Por que F1a:** a data de publicação vem do sistema do próprio site, mas continua sendo data declarada. Por isso a regra da v2 se mantém: ela é validada na fase 2 contra a página e uma amostra do Wayback (V-N3'). A listagem HTML dá uma segunda leitura da mesma tag, tirada da página que o leitor vê.
- **Detalhes de implementação (não pedem decisão):**
  - pedidos com `orderby=id&order=asc`, para que posts novos entrem no fim e não desloquem as páginas durante a coleta;
  - só os campos necessários (`_fields=id,date,date_gmt,modified,modified_gmt,link,title`); o texto da notícia fica para a fase 2;
  - título com as entidades HTML decodificadas (`&#8211;` vira travessão);
  - cada resposta JSON vai para o WARC com sha256, como qualquer página;
  - para quando passar de `X-WP-TotalPages`, quando receber erro 400 de página inexistente ou quando uma página vier vazia;
  - `X-WP-Total` e a contagem da tag ficam registrados no início e no fim da coleta.

### F2. Sitemaps

| Opção | O que faz |
|---|---|
| **F2a (recomendada)** | InfoMoney: ler os sitemaps mensais de 2010-01 a 2026-08 (200 arquivos, cerca de 17 min), filtrando por ticker ou termo de FII no endereço. Suno: como na 1.0.0. Money Times: retirado da configuração, porque o site desligou o sitemap |
| F2b | Igual à F2a, mas lendo os 316 meses do InfoMoney (1999 a 2026) |
| F2c | Nenhum sitemap no InfoMoney (só a API) |

- **Por que F2a:** o sitemap acha notícias sobre FII que não receberam a tag (por exemplo, uma matéria de mercado com ticker no endereço). Ler só a janela do painel evita pedidos que não contariam para a meta.
- O mês do nome do arquivo fica registrado como `sitemap_mes`. **Não conta como data de publicação**: serve só para conferir a data da API (o mês tem de bater).

## 4. Correções (não pedem decisão)

1. **Escopo da listagem HTML:** cada listagem passa a ter um seletor da lista principal (Suno: `div.cardsPage__listCard`; Money Times: `main .news-list`). Só os links dentro dele contam. Se o seletor não achar nada numa página, a coleta daquele portal para com o motivo `escopo_nao_encontrado`, para que uma mudança de layout não passe em silêncio.
2. **InfoMoney sem listagem HTML:** a página "tudo sobre" sai da configuração (fica documentada).
3. **Redirecionamento para HTML:** quando um sitemap devolve HTML em vez de XML, o motivo registrado passa a ser `nao_xml:<tipo>`, em vez de "XMLSyntaxError".
4. **Prévia:** passa a ler a primeira página da API e a usar `X-WP-Total` na estimativa; as listagens HTML contam só os itens do escopo. Corrigido o "emmedia" do resumo.
5. **Exemplos reais na configuração:** os links da barra lateral e do menu encontrados em 26/11 entram em `exemplos_nao`, conferidos pelo self-test.

## 5. Datas

- **Nova origem de data:** `api_wp`, que conta como data de publicação e entra no topo da ordem de prioridade. A semana W-FRI usa a data no fuso do site (`date`, America/Sao_Paulo); o índice guarda também `date_gmt` e `modified_gmt`.
- Com isso, os três portais passam a ter data de publicação já na fase 1. As datas relativas ("há 3 dias") deixam de ser necessárias para os itens que vierem da API.
- A validação V-N3' da v2 continua: na fase 2, a data da API é comparada com a da página (`article:published_time`) e com uma amostra do Wayback.

## 6. Novas validações (fixadas antes do `--write`)

- **V-N9a (completude da API):** em cada portal, os posts distintos coletados pela API devem ser pelo menos o `X-WP-Total` do início da coleta. Diferenças ficam registradas.
- **V-N9b (HTML × API):** na Suno e no Money Times, pelo menos 99% dos itens da listagem HTML devem estar na API. Na Suno, que mostra data e hora na listagem, pelo menos 99% das datas devem coincidir no minuto. Os itens que só aparecem em uma das duas fontes ficam listados no resumo.
- **V-N9c (sitemap × API, InfoMoney):** o mês da data da API deve coincidir com o mês do arquivo do sitemap em pelo menos 99% das URLs presentes nos dois.
- Os limiares de 99% são escolha de projeto, não valores da literatura.

## 7. Volumes e tempo previstos

| Portal | API | HTML | Sitemaps | Tempo (5 s por pedido) |
|---|---|---|---|---|
| Suno | cerca de 48 páginas | cerca de 478 páginas | cerca de 66 | cerca de 0,8 h |
| InfoMoney | 32 páginas | — | cerca de 201 | cerca de 0,3 h |
| Money Times | 41 páginas | cerca de 407 páginas | — | cerca de 0,6 h |

- Os portais rodam em paralelo, com uma conexão por portal: cerca de **0,8 h** no total.
- **Notícias com tag de FII:** cerca de 12 mil (4.780 + 3.194 + 4.065), antes de tirar o que fica fora da janela do painel e as duplicatas. Os vínculos com fundos específicos saem do ticker ou do nome no título, pelas regras já aprovadas.
- **Meta de 200:** continua dependendo sobretudo do FNET. Mesmo que cada uma das cerca de 12 mil notícias citasse um fundo, seriam em média cerca de 35 por fundo. Na prática serão menos, porque muitas notícias são do setor e não de um fundo, e a cobertura se concentra nos fundos maiores.

## 8. Testes da 1.0.1

O self-test ganha verificações para:
- a API simulada: paginação, `X-WP-Total`, erro 400 na página além da última, títulos com entidades HTML e datas em GMT;
- o escopo da listagem: links de menu, barra lateral e rodapé ignorados, e parada quando o seletor não acha nada;
- o filtro dos sitemaps mensais limitado à janela e o registro de `sitemap_mes`;
- o sitemap que devolve HTML (`nao_xml`);
- as validações V-N9a, V-N9b e V-N9c em dados sintéticos.

Depois vêm o self-test no container, na VM e no WSL, e uma nova prévia antes do `--write`.

## 9. Literatura

- **Information Sciences e outras revistas Elsevier:** nada encontrado sobre o uso da API de sistemas de publicação (como o WordPress) para montar corpora de notícias.
- **Documentação e precedente:**
  - documentação oficial da API do WordPress: paginação e campos de data [wp_rest_paginacao; wp_rest_posts];
  - CorPress, ferramenta acadêmica que monta corpora pela API do WordPress [ford_corpress; software, sem revisão por pares].
- **Já no registro:** datar páginas da web é difícil [salaheldeen2013carbon]; a data de publicação declarada pela página pode ser extraída por heurísticas [barbaresi2020htmldate]. A data da API é a do sistema do site, e por isso passa pela mesma validação.

## 10. O que não muda

- A fase 1 continua sem baixar o texto das notícias.
- Valem o robots.txt, o intervalo mínimo de 5 s, a identificação com contato, a parada após bloqueios e a proibição de sobrescrever.
- A contagem da meta, a janela do painel, o vínculo por ticker e nome com contexto e o portão G1 seguem como aprovados na v2.
