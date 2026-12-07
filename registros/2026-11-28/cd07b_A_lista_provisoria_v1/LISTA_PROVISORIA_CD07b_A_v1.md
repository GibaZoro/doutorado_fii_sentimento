# CD07b-A — Lista final provisória e proposta para os indeterminados (v1, 28/11/2026)

- **Situação:** é a lista provisória do passo 6 (seção 11 da proposta CD07b-A). Nada é congelado nem executado antes de "aprovado" ou "ok".
- **Base, conferida aqui:** os sha256 dos 9 arquivos de cada pasta conferem com o manifesto da pasta.
  - Diagnóstico r4 v1: revisão 1.0.3, manifesto 4bba66b9…, 117 hosts.
  - Repetição: revisão 1.0.4, manifesto 025432b4…, 19 hosts. Pela regra F3, ela substitui o v1 para esses 19.
- **Regras aplicadas:**
  - critérios C1 a C8 da proposta;
  - regras de decisão provisória do r4 (N8u a N8z);
  - F4 a F7, aprovadas com "ok" às 22h40 e às 23h07 de 27/11.
- **Arquivos desta pasta:**
  - `cd07b_A_decisoes_por_host_v1.csv`: os 117 hosts, com decisão, critério, motivo e observação;
  - `cd07b_A_F6_conferencia_v1.csv`: os 342 endereços sorteados, cada um com julgamento e motivo;
  - `cd07b_A_F6_resumo_v1.csv`: o resultado da F6 por host e por método.

---

## 1. Fluxo (números para o diagrama)

| Etapa | Hosts | Detalhe |
|---|---|---|
| Identificação | 388 | M1 238, M2 164, M3 12, M4 7 (união) |
| Triagem: excluídos | 268 | C1 236; C4 32 |
| Triagem: já são fontes | 3 | Suno, InfoMoney, Money Times |
| Diagnóstico r4 | 117 | |
| Excluídos no diagnóstico | 76 | ver abaixo |
| Indeterminados | 22 | seção 4 |
| **Incluídos (provisório)** | **19** | seção 3 |

**Os 76 excluídos no diagnóstico:**
- **C5, robots.txt ou acesso: 32.**
  - robots.txt recusado: 13 (11 com 403, 1 com 522 e 1 com 526). Pela regra E7a, recusa conta como proibição total.
  - Caminhos vetados no robots.txt: 1 (spacemoney).
  - Nome inexistente no DNS (código −2, F7): 9.
  - Nome sem endereço no DNS (código −5): 4. O rótulo depende da F8, seção 5.2.
  - DNS sem resposta (código −3, F7): 1 (ticker11).
  - DNS ok, mas o site não respondeu: 4.
- **C1, o domínio passou a outro site: 3.**
  - 1bilhao → wa.me (WhatsApp);
  - mercadonews → site de concursos;
  - osmelhoresinvestimentos → site de curso.
- **Duplicado: 1.** sunoresearch.com.br redireciona para a Suno, que já é fonte. Os artigos antigos caem na página geral, então o histórico de antes da troca de nome fica perdido.
- **C2, acesso recusado: 1.** br.advfn.com respondeu 403 na API, no sitemap e na seção.
- **C7, menos de 100 itens de FII na janela: 39.** Entre eles está o fiifacil.com.br, com 74.

## 2. Como as regras foram aplicadas

- **F4:** só o istoedinheiro.com.br cai. Os 10 itens datados estão fora da janela, e a API diz ter 962.475 itens. A contagem vira inválida, e o host fica indeterminado.
- **F5:** o valor.com.br leva ao mesmo artigo no valor.globo.com, com a extensão `.ghtml`. O histórico de 2013–2014 do Valor está lá, então o valor.com.br segue a decisão do valor.globo.com.
- **F6:** a conferência foi feita por método e por tipo de post, porque o r4 sorteia até 30 endereços de cada um. Os 342 endereços foram julgados pelo Claude, pelo endereço e pelo título; o arquivo pode ser auditado.
  - **Leitura usada:** não contam como notícia ou análise de FII:
    - o conteúdo educativo, que explica um conceito sem tratar de um fundo, um evento ou um período;
    - as páginas de dados: cotação, ficha do fundo, página de oferta de cotas e lista de segmento.
  - **O que essa leitura muda:** nenhuma decisão de inclusão, só as contagens.
    - fiis.com.br: fica só o tipo "news", com 10.655 itens. O tipo "article" é educativo (2 de 30 aceitos).
    - fundsexplorer.com.br: fica só "news", com 1.338. Os tipos "emissao" (0 de 30) e "post" (0 de 1) são páginas de dados.
    - investnews.com.br: fica só "post", com 689. O tipo "acoes" é de páginas de cotação (0 de 26).
  - **Amostras pequenas:** onde a estimativa vem de poucos itens, informamos o intervalo de 95% de Wilson. É só informação, não é regra de decisão.
    - investnews: 6 itens em 295 posts sorteados; 317 a 1.480 itens.
    - trademarketbrasil: 5 em 204; 362 a 1.929.
    - clicagoias: 10 em 293; 80 a 265.
- **F7:** a repetição deu os códigos de DNS −2, −3 e −5. O código −5 (`EAI_NODATA`) não estava na F7; a proposta F8 trata dele (seção 5.2).
- **C3 nos hosts lidos pelo sitemap:** o sitemap não traz títulos, então a regra A3 foi conferida pelos endereços. Nenhum tem termo de documento do FNET; o acionista tem 1 em 50 endereços.
- **C5 "parcial":** empiricus e monitordomercado vetam a API do WordPress no robots.txt, mas liberam o sitemap, que foi o meio usado. Por isso passam.

## 3. As 19 fontes incluídas (provisório)

"Itens" = itens de FII na janela. "Desde" = item mais antigo achado na janela.

| Host | Itens | Desde | Observação |
|---|---:|---|---|
| fiis.com.br | 10.655 (est.) | 2018-09 | só o tipo "news" (F6) |
| daytradebrasil.com.br | 2.882 | 2021-03 | posts de vídeo com descrição curta |
| monitordomercado.com.br | 2.787 (est.) | 2021-02 | listagem pelo sitemap; muitas notas padronizadas de início de negociação na B3 |
| fundsexplorer.com.br | 1.338 (est.) | 2023-03 | só "news" (F6) |
| orionresearch.com.br | 967 | 2023-11 | texto não extraído das páginas abertas: conferir na fase 2 |
| capitalizo.com.br | 779 | 2021-04 | os títulos recentes com a tag de FII são resumos diários do Ibovespa |
| investnews.com.br | 689 (est.) | 2020-01 | só "post" (F6); intervalo de 317 a 1.480 |
| nordesteinvesting.com.br | 647 | 2023-07 | pouco texto extraído das páginas abertas |
| exame.com | 615 | 2010-10 | texto não extraído das páginas abertas; é o único com histórico desde 2010 |
| empiricus.com.br | 548 (est.) | 2018-01 | listagem pelo sitemap; F6 28 de 30 |
| nordinvestimentos.com.br | 495 | 2025-07 | blog de análise |
| bpmoney.com.br | 411 | 2021-06 | a tag de FII inclui alguns itens fora do tema |
| clubefiinews.com.br | 410 | 2025-07 | portal de notícias do Clube FII |
| mercadohoje.uai.com.br | 303 | 2022-02 | cerca de 228 dos 303 itens são o boletim diário "Fundos imobiliários hoje" |
| borainvestir.b3.com.br | 202 | 2023-04 | portal de conteúdo da B3 |
| guiadoinvestidor.com.br | 191 | 2018-06 | |
| capitalist.com.br | 134 | 2020-08 | só 6 de 20 títulos recentes citam FII |
| forbes.com.br | 125 | 2018-06 | |
| neofeed.com.br | 100 | 2020-07 | no limite mínimo |

As observações não mudam a decisão, porque as regras foram fixadas antes. Elas servem à fase 2: lá, o vínculo de cada frase com um fundo filtra os itens que só levam a tag. Dos 19, só a exame.com tem itens de 2010 a 2017.

## 4. Os 22 indeterminados

| Grupo | Hosts | Por que ficou indeterminado |
|---|---|---|
| I1. Sem contagem (12) | valor.globo.com (e o valor.com.br, que segue a mesma decisão), folha.uol.com.br, economia.estadao.com.br, bloomberglinea.com.br, valorinveste.globo.com, inteligenciafinanceira.com.br, investidor10.com.br, capitalaberto.com.br, correio.rac.com.br, uqbar.com.br, caminhoparariqueza.com.br | Nenhum meio do r4 deu a contagem. Os padrões são: sitemaps cujos arquivos filhos são outros índices, que o r4 não segue (Folha, Estadão, Bloomberg Línea, Uqbar); sitemap e API inexistentes nos endereços tentados (Valor, Valor Investe, Inteligência Financeira, Capital Aberto); sitemap declarado em outro domínio (Correio); e respostas que não são XML (Caminho para a Riqueza). O investidor10 deu sitemap 200 na prévia e 404 no `--write` |
| I2. Estimativa entre 100 e 199 (3) | clicagoias.com.br (147), cnnbrasil.com.br (109), fiibrasil.com.br (104) | A regra manda à decisão do usuário. A estimativa da CNN vem de 20 dos 547 arquivos do sitemap |
| I3. Contagem inválida ou fraca (3) | istoedinheiro.com.br (F4), fiibrasil.com (608 na categoria, 30 depois do ajuste), investidorinstitucional.com.br (paywall nas 3 notícias abertas; estimativa feita com 3 itens) | |
| I4. Volume claro, C2 e C6 não verificados (2) | acionista.com.br (3.253 estimados, F6 30 de 30), statusinvest.com.br (9.486, F6 30 de 30) | No acionista, o limite de 60 pedidos acabou antes de abrir as notícias. No statusinvest, as páginas abertas eram listas de segmento, sem data |
| I5. Redireciona para domínio não diagnosticado (1) | tc.com.br | Leva ao traders.com.br |
| I6. Amostra pequena (1) | trademarketbrasil.com.br | 843 estimados com 5 itens, 2 deles duplicados; posts de vídeo com pouco texto |

## 5. Decisões pedidas

### 5.1 D1: o que fazer com os 22 indeterminados

- **D1a (recomendada): diagnóstico complementar só dos 22**, com regras fixadas antes. Ele roda numa revisão nova do r4, com self-test e prévia. As regras são:
  - **Sitemap:**
    - seguir índices dentro de índices, até 2 níveis;
    - ler até 50 arquivos filhos;
    - sem sitemap declarado, tentar uma lista fixa: `/sitemap.xml`, `/sitemap_index.xml`, `/sitemap-index.xml`, `/wp-sitemap.xml`, `/news-sitemap.xml`, `/sitemap-news.xml` e `/post-sitemap.xml`.
  - **API do WordPress, contagem exata:** ler todas as páginas da janela quando couberem no limite de pedidos. Vale para clicagoias, fiibrasil.com e, pela listagem, fiibrasil.com.br.
  - **API do WordPress, amostra maior:** nos outros casos, sortear até juntar 30 itens de FII para a F6. Vale para trademarketbrasil e investidorinstitucional. No investidorinstitucional, o C7 conta só os itens abertos, pela regra do paywall parcial da proposta.
  - **Notícias:** abrir 3 notícias da amostra do sitemap (acionista e statusinvest), para conferir C2 e C6.
  - **Destino do tc.com.br:** diagnosticar o traders.com.br.
  - **Limites:** até 200 pedidos por host, mantendo os 6 s entre pedidos.
  - **Critérios:** os mesmos limiares do C7, mais a F4 e a F6.
  - **Quem continuar sem contagem** sai por C6 e entra no diagrama de fluxo como "não recuperado".
  - **Custo:** uma revisão do script e uma execução de 1 a 2 h no WSL.
- **D1b: excluir os 22 agora**, como "sem meio verificado". É rápido, mas tira da lista os maiores portais gerais: Valor, Folha, Estadão, Bloomberg Línea, CNN Brasil, IstoÉ Dinheiro e Valor Investe. Tira também dois especializados com volume alto, Status Invest e Acionista. A lista ficaria enviesada para sites em WordPress, por um limite do diagnóstico e não por um critério de elegibilidade.
- **D1c: decidir um a um agora**, pelos indícios do r4.

**Por que a D1a.**
- Na revisão sistemática, quando a elegibilidade não pode ser decidida sem mais informação, o estudo fica como "aguardando avaliação" até a informação chegar [cochrane_handbook_v51]. Um estudo também não deve ser excluído só pela forma como seus dados foram relatados, porque isso pode introduzir viés [cochrane_mecir].
- O PRISMA 2020 pede que o fluxo mostre os registros buscados e não recuperados [page2021prisma, Elsevier].
- Nos portais, o equivalente é tentar meios de listagem fixados antes, antes de excluir. Um estudo sobre o protocolo Sitemaps mostra que o sitemap e o rastreamento por links se complementam e têm vantagens diferentes [schonfeld2009sitemaps].

**Literatura, por nível:**
- **Information Sciences:** nada sobre resolver elegibilidade indeterminada nem sobre a cobertura de sitemaps (busca de 28/11). Os artigos achados tratam de rastreadores focados.
- **Elsevier:** [page2021prisma].
- **Outros:** [cochrane_handbook_v51], [cochrane_mecir], [schonfeld2009sitemaps].
- **Preprints:** nenhum.

### 5.2 F8: o código −5 do DNS

A repetição deu `EAI_NODATA` (−5) em 4 hosts: ehtrend, exame.abril, investimentosnapratica e marketinsider. O código quer dizer que o nome existe, mas não tem endereço. A proposta é chamá-lo de "dns_sem_endereco", ao lado dos rótulos da F7.
- O rótulo vem do código do próprio host. Nesses 4, o `www.` deu −2.
- Os 4 saem por C5 de qualquer jeito, então só o motivo escrito no diagrama de fluxo muda.

### 5.3 Leitura da F6

É a leitura da seção 2: conferência por método, e conteúdo educativo e páginas de dados não contam. Ela não muda nenhuma inclusão.

**Para aprovar:** um "ok" vale para D1a, F8 e a leitura da F6 juntas. Para outra escolha, basta dizer qual.

## 6. Limitações para o artigo

- Portais grandes recusam o robots.txt com 403 (Estadão, UOL, XP, Itaú, Clear, Safra, Rico e outros) e ficam de fora pela regra E7a, mais conservadora que a RFC 9309 [rfc9309_robots].
- A contagem pela tag de FII segue a definição pré-registrada de item de FII. Em alguns veículos, a tag cobre itens que só citam FII de passagem (capitalizo, capitalist, bpmoney). A fase 2 filtra pelo vínculo de cada frase com um fundo.
- Artigos com nome curto (menos de 3 hífens no endereço) não contam pelo R1. As contagens são conservadoras.
- O histórico da Suno antes da troca de nome foi perdido nos redirecionamentos. O histórico de 2013–2014 do Valor está no valor.globo.com (F5).
- Dos 19 incluídos, só a exame.com tem itens de 2010 a 2017. A cobertura anterior a 2018 continua dependendo do FNET e das fontes já incluídas.
- A F6 foi julgada por um só juiz (o Claude), por endereço e título. Os 342 julgamentos ficam no arquivo para auditoria.

## 7. Referências novas

[schonfeld2009sitemaps], [cochrane_handbook_v51] e [cochrane_mecir] entram em `referencias_corpus_textual_p2.bib`. [page2021prisma] e [rfc9309_robots] já estão lá.
