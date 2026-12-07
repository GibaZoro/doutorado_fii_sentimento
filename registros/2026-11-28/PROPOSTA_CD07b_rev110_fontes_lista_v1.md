# Proposta CD07b — revisão 1.1.0 do coletor (as 19 fontes novas da lista v1)

- **Data:** 28/11/2026.
- **Base:**
  - proposta CD07b v2, aprovada em 20/11 (16h45);
  - revisão 1.0.1, aprovada em 26/11 (18h41);
  - lista de fontes v1, congelada em 28/11 depois do "ok" das 10h04 (E1, F8 e a leitura da F6).
- **O que não muda:**
  - a fase 1 é um índice de manchetes: título, data, URL e ticker;
  - a janela é a do painel (04/01/2010 a 10/08/2026);
  - o WARC guarda cada resposta com sha256;
  - pelo menos 5 s entre pedidos ao mesmo site, e o robots.txt é respeitado;
  - a saída é publicada em pasta nova, com manifesto.
- **Situação:** aguarda "ok". Nada foi implementado.

---

## 1. O que falta no coletor 1.0.1

Hoje o coletor lê três coisas: os posts de **uma** tag pela API do WordPress, páginas de listagem e sitemaps. As 19 fontes novas se dividem assim:

| Grupo | Fontes | Como o r4 contou | O coletor 1.0.1 já lê? |
|---|---|---|---|
| Sitemap (5) | borainvestir.b3, clubefiinews, nordinvestimentos, empiricus, monitordomercado | endereços com termo de FII no sitemap | **sim**: só falta configurar |
| Tags e categorias (11) | bpmoney, capitalist, capitalizo, daytradebrasil, exame, forbes, guiadoinvestidor, mercadohoje.uai, neofeed, nordesteinvesting, orionresearch | posts das tags e categorias de FII na janela (até 98 tags no orionresearch; categorias em 6 sites) | **não**: só lê uma tag por vez e não lê categorias |
| Tipo de post (3) | fiis.com.br ("news"), fundsexplorer ("news"), investnews ("post") | amostra do tipo, com filtro de termo de FII | **não**: não lê tipos de post |

Os tipos aceitos na F6 são esses três. O "article" do fiis.com.br e o "emissao" do fundsexplorer ficam de fora.

## 2. Decisões

### N1. Tags e categorias (11 fontes)

| Opção | O que faz | Prós | Contras |
|---|---|---|---|
| **N1a (recomendada)** | Novo tipo `wp_posts_termos`. A lista de ids das tags e categorias de FII fica **congelada na configuração**, tirada da tabela do r4 (`diag_r4_termos_api.csv`, linhas marcadas como FII). Antes de ler, o coletor confere se cada id ainda existe com o mesmo slug, como já faz na F1a. Tags e categorias vão em pedidos separados, só na janela (`after` e `before`), e os posts são juntados pelo id. | O que se coleta fica escrito na configuração e é o mesmo conjunto que o diagnóstico contou. | Uma tag criada depois de 27/11 fica de fora, o que pouco importa: a janela termina em 10/08/2026. |
| N1b | O coletor procura as tags de FII na hora, pelo mesmo padrão do r4. | Pega tags novas. | O conjunto lido pode mudar de uma execução para outra, o que é mais difícil de auditar. |

- **Detalhe que não pede decisão:** tags e categorias vão em pedidos separados porque a documentação lista o parâmetro de relação entre taxonomias (`tax_relation`, E ou OU) sem dizer qual é o padrão [wp_rest_posts]. Pedidos separados não dependem disso.

### N2. Tipos de post (3 fontes)

| Opção | O que faz | Prós | Contras |
|---|---|---|---|
| **N2a (recomendada)** | Novo tipo `wp_posts_tipo`. Lê todos os itens do tipo na janela e guarda no índice só os que têm termo de FII ou ticker no título ou no endereço. | É o mesmo predicado da C7 e da F6, e o mesmo do sitemap (relevância "fii"). A coleta fica comparável à contagem que decidiu a inclusão. | Pode perder notícia de FII sem termo nem ticker no título. |
| N2b | Guarda todos os itens do tipo, marcados como tema de FII. | Não perde nada. | Muito ruído: no investnews, só 6 de 295 itens da amostra eram de FII. |

- **Fundamento:**
  - nível Information Sciences: nada encontrado (busca de 28/11);
  - nível Elsevier: uma coleta focada guarda só as páginas que passam num predicado de relevância definido antes [chakrabarti1999focused];
  - outros: os argumentos `after`, `before`, `tags` e `categories` estão na documentação da API [wp_rest_posts], e há precedente de corpus montado pela API do WordPress [ford_corpress];
  - preprints: nenhum.

### V-A4. Conferência da coleta contra o diagnóstico (pré-registrada)

- Para cada fonte, os itens de FII coletados na janela são comparados com o n_c7 da lista v1:
  - **contagem exata:** diferença de até 5%, porque os sites apagam ou mudam posts;
  - **estimativa:** a contagem deve cair dentro do IC95% de Wilson quando ele existir; quando não existir, relata-se a razão entre coletado e estimado.

| Opção | O que faz |
|---|---|
| **V-A4a (recomendada)** | Só relatar. A lista não é reaberta por causa disso; uma fonte com menos de 100 itens coletados fica marcada no relato. |
| V-A4b | Excluir depois a fonte que tiver menos de 100 itens coletados. |

- **Por que V-A4a:** decidir de novo depois de ver os dados mistura o que foi previsto com o que foi ajustado a posteriori; o plano registrado antes evita isso [nosek2018preregistration]. Manter uma fonte com poucos itens também não prejudica o corpus.
- **Fundamento:** Information Sciences nada; Elsevier nada específico; outros [nosek2018preregistration] (PNAS); preprints nenhum.

## 3. Execução

- **Fontes:** só as 19 novas, em `registry/cd07b_indice_v2/`. O índice v1 (Suno, InfoMoney e Money Times) fica como está, e os dois se juntam na fase 2, sem repetir URL.
- **Pedidos:** cerca de 770, sendo 340 do investnews. Os sites rodam em paralelo, com uma conexão por site, então o tempo total é o do maior: cerca de 30 min.
- **Configuração v3:** as 3 fontes antigas sem mudança e as 19 novas, com o contato que você já preencheu no WSL.
- **Ordem:**
  1. self-test, com as 109 verificações atuais e as novas (N1, N2, conferência dos ids, janela, filtro);
  2. prévia, com poucos pedidos por fonte;
  3. `--write`.
- **Pacote novo:** nenhum.
- **Teste:** no VM, antes da entrega.

## 4. Para aprovar

Um "ok" vale para N1a, N2a e V-A4a juntas. Para outra escolha, basta dizer qual.
