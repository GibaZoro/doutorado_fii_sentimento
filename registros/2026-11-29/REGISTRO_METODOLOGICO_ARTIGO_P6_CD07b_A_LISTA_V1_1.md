# Registro metodológico para o artigo — Parte 6: rodada única da D1a, lista de fontes v1.1 e coleta das fontes novas (desde 28/11/2026)

- **Atualizado em:** 29/11/2026, 9h55 (N8aw: instalação e prévia da 1.2.0, coleta liberada; N8av: coletor 1.2.0 entregue; N8au: passo 1 instalado; N8at: F1a a F4a aprovadas e passo 1 entregue; N8as: proposta da revisão 1.2.0, fase 2; N8ar: resultado da H1a e fim da fase 1; N8aq: H1a aprovada, configuração v5 e roteiro; N8ak: prévia do r4c; N8al: rodada única; N8am: G1a e G2a aprovadas; N8an: G1a, lista v1.1 e configuração v4; N8ao: prévia da v4 e estimativa do statusinvest; N8ap: índice v3 e decisão H1).
- **Relação com as outras partes:** continua a Parte 5 (`REGISTRO_METODOLOGICO_ARTIGO_P5_CD07b_A_DIAGNOSTICO.md`, N8aa a N8aj), com a numeração mantida. Foi separada em 28/11, às 12h05, pelo mesmo motivo de tamanho. As seis partes seguem as mesmas regras de governança (seção 1 da Parte 1).
- **Bibliografia:** a mesma das Partes 2 a 5, `referencias_corpus_textual_p2.bib`. Em LaTeX: `\bibliography{referencias_corpus_textual,referencias_corpus_textual_p2}`.
- **Citações:** no formato `[chave]`.

---

## N8ak. Instalação e prévia do diagnóstico complementar r4c (28/11/2026, 11h07)

**No WSL:**
- os sha256 conferem;
- self-test com 35 verificações (`selftest_r4c_100.txt` no espelho);
- prévia com até 12 pedidos por host: 207 pedidos em 0,07 h, nada gravado (`previa_r4c_20261128_1107.txt`).

**O que a prévia mostrou** (números parciais, por causa do limite de 12 pedidos):
- **sitemaps:**
  - a correção do `outputType` funcionou: bloomberglinea e economia.estadao agora leem os arquivos filhos, que no r4 davam 404;
  - o economia.estadao tem 6.119 filhos de posts na janela, depois do filtro de data;
  - investidor10: o sitemap voltou a responder, com uma estimativa parcial de 8.338 (3 de 22 arquivos), a conferir na rodada e na F6;
  - sem sitemap achado na prévia: folha, valor.globo.com, valorinveste, capitalaberto, correio.rac, inteligenciafinanceira, uqbar e caminhoparariqueza.
- **API:**
  - clicagoias: 11 de 43 páginas, com estimativa parcial de 203;
  - fiibrasil.com: contagem exata de 2 pela categoria 15;
  - trademarketbrasil: 11 de 345 páginas, estimativa parcial de 377;
  - investidorinstitucional: 11 de 175 páginas, nenhum item de FII ainda.
- **listagem:** fiibrasil.com.br, 11 de 52 páginas.
- **3 notícias:** acionista e statusinvest, 3 de 3 abertas cada, sem paywall e com data (a mais antiga do acionista é de 14/02/2023).
- **traders.com.br (r4):** contagem exata de 37.
- **valor.com.br:** segue o valor.globo.com.

**Conclusão:** nenhum problema no script. Rodada única liberada às 11h15.

## N8al. Rodada única do diagnóstico complementar (r4c): resultado e decisões pedidas (28/11/2026, 11h12 a 11h22)

**Execução:**
- r4c 1.0.0 no WSL; 0,16 h; 502 pedidos;
- publicado em `diagnosticos/cd07b_r4c_v1/`;
- cópia no espelho (`registros/2026-11-28/cd07b_r4c_v1/`, sem o WARC), com os sha256 conferidos aqui (`SHA256SUMS_wsl.txt`);
- log: `write_r4c_20261128_1112.txt`.

**Resultado por host:**

| Host | Plano | Resultado | Leitura pelas regras (C7, F4, F6) |
|---|---|---|---|
| clicagoias | API exata | 184, exata (43 páginas); C2 e C6 do r4 | passa (≥ 100 exata) |
| acionista | 3 notícias | 3 de 3 abertas, sem paywall, com data; C7 do r4: 3.253 estimados (F6 30 de 30) | passa |
| statusinvest | 3 notícias | 3 de 3 abertas, sem paywall, com data; C7 do r4: 9.486 estimados (F6 30 de 30) | passa |
| investidor10 | sitemaps | 1.137, exata (os 22 arquivos de posts do índice, com 1.125 em `/noticias/sitemap.xml`); amostra 28 de 30 notícias de FII (2 sobre REITs) | C7 passa; **C2 e C6 não verificados nesta rodada** (só na prévia da 1.0.3, N8aa) |
| economia.estadao | sitemaps | 874 estimados (49 de 6.119 arquivos diários na janela; 7 itens de FII, 7 de 7 notícias de FII na F6) | C7 passa (estimativa ≥ 200); **C2 e C6 não verificados** |
| investidorinstitucional | amostra 30 | 107 estimados: 30 itens de FII em 25 de 175 páginas (IC95% 150 a 305 antes do paywall); 15 de 30 abertos com paywall | **estimativa entre 100 e 199** |
| trademarketbrasil | amostra 30 | 412 estimados (IC95% 289 a 587) | **F6 18 de 30 (60%)**: a maior parte é vídeo sobre investimentos em geral, por exemplo "Onde investir em 2026: ações, FIIs, bitcoin". A F6 não é aceita, e o C7 fica indeterminado |
| bloomberglinea | sitemaps | 75 estimados (50 de 1.879 arquivos) | C7 não |
| cnnbrasil | sitemaps | 66 estimados (50 de 547) | C7 não |
| fiibrasil.com | categoria exata | 2 | C7 não |
| fiibrasil.com.br | listagem exata | 9 (52 páginas) | C7 não |
| tc.com.br → traders.com.br | r4 | 37 | C7 não |
| istoedinheiro | sitemaps | só o `post-sitemap.xml` (os 2.000 posts mais recentes, 7 de FII); o índice dá XML inválido | **não recuperado**: a contagem não cobre o site |
| folha, valor.globo.com, valorinveste, capitalaberto, correio.rac, inteligenciafinanceira, uqbar, caminhoparariqueza | sitemaps | nenhum sitemap legível (404, 302 para fora ou HTML) | não recuperado (C6) |
| valor.com.br | segue | segue o valor.globo.com | não recuperado |

**Observações:**
- no acionista, as páginas abertas não deram texto em `<p>` (0 caracteres). Fica para conferir na fase 2;
- o economia.estadao cobre o portal do Estadão inteiro (`www.estadao.com.br`), inclusive `/einvestidor/` e `/economia/`. O host `estadao.com.br`, sem www, saiu por C5 (robots 403);
- para coletar o Estadão serão precisos cerca de 6.119 arquivos diários de sitemap, cerca de 8,5 h com 5 s entre pedidos.

**Casos que as regras pré-registradas não cobriam:**
- **G1:** contagem válida, mas C2 e C6 não verificados nesta rodada (investidor10 e economia.estadao). O plano da D1a só abria notícias no grupo I4.
  - **G1a (recomendada):** abrir 3 notícias de cada um, com a mesma regra já usada no acionista e no statusinvest (sorteio com semente fixa entre as URLs contadas pelo r4c). A contagem não é refeita; o desvio é relatado [nosek2018preregistration].
  - **G1b:** excluir os dois por C2 não verificado.
  - **G1c:** incluir e conferir o C2 na fase 2.
- **G2:** estimativa entre 100 e 199 no fim da rodada (investidorinstitucional, 107).
  - **G2a (recomendada):** excluir por C7 não confirmado. O limite de 200 para estimativas foi fixado por causa da incerteza da estimativa; aqui, além disso, metade das notícias abertas tem paywall.
  - **G2b:** incluir.
- **Fundamento:**
  - Information Sciences: nada;
  - Elsevier: [page2021prisma] (motivo de exclusão no fluxo);
  - outros: [nosek2018preregistration] (desvios relatados de forma transparente) e [cochrane_handbook_v51];
  - preprints: nenhum.

**Lista v1.1 provável** (com G1a, se o C2 passar, e G2a):
- entram 5 sites: clicagoias 184, acionista 3.253, statusinvest 9.486, investidor10 1.137 e economia.estadao 874;
- os outros 17 saem: C7 7 (contando trademarketbrasil e investidorinstitucional), não recuperado 10.

**Situação:** aguardando o "ok" do usuário para G1a e G2a, ou outra escolha.

## N8am. G1a e G2a aprovadas; script da conferência de C2 entregue (28/11/2026, 11h48)

**Aprovação:** "ok" às 11h48 para G1a e G2a.
- **G2a:** o investidorinstitucional sai por C7 não confirmado (estimativa de 107, entre 100 e 199).
- **G1a:** abrir 3 notícias do investidor10 e do economia.estadao, com a regra do plano noticias3 do r4c. É um desvio do plano da D1a, relatado aqui: no plano, esses dois sites só tinham contagem pelo sitemap.

**Script:** `conferir_c2_cd07b_r4c.py` 1.0.0 (sha256 1d51fb1f…, 261 linhas).
- Usa o r4c 1.0.0 como biblioteca (sha256 conferido).
- Entradas: manifesto do r4c (8eb50089…), `r4c_hosts.csv` e `r4c_amostra_urls.csv`, conferidos contra o manifesto.
- As candidatas são só as URLs contadas pelo r4c (economia.estadao 7; investidor10 30). O sorteio é o mesmo do plano noticias3 (semente fixa por host).
- Sem `--write`, mostra as URLs sorteadas e não faz pedido. Com `--write`, faz 6 pedidos de notícia (mais o robots.txt) e publica em `diagnosticos/cd07b_r4c_v1_c2/`.

**URLs sorteadas** (prévia no VM, com as entradas reais):
- economia.estadao:
  - `/economia/seu-dinheiro/bolsa-estuda-indice-para-fundo-imobiliario/`;
  - `/economia/bolsa-estuda-indice-para-fundo-imobiliario-imp-/`;
  - `/einvestidor/onde-investir/carteiras-recomendadas-fiis-para-agosto/`;
- investidor10:
  - `/noticias/5-fiis-ainda-vao-pagar-dividendos-em-2025-veja-117672/`;
  - `/noticias/fundo-imobiliario-paga-r-35-por-cota-nesta-sexta-13-107267/`;
  - `/noticias/fii-vbi-consumo-essencial-evbi11-vende-imovel-alugado-ao-gpa-por-r-40-5-mi-100365/`.

**Testes:**
- self-test com 9 verificações, no contêiner e no VM;
- **mutação:** 7 erros postos de propósito, e o self-test falhou em todos (sorteio sem semente, candidatas não contadas, host errado, manifesto sem sha256, tabela sem sha256, robots.txt ignorado, r4c sem sha256).

**Regra de leitura**, fixada antes do resultado: C2 passa se pelo menos 1 das 3 notícias abertas não tiver paywall. É a regra da "paywall parcial" da proposta CD07b-A: o veículo entra se houver conteúdo aberto. C6 passa se as notícias abertas tiverem data.

**Situação:** aguardando o usuário rodar o script no WSL.

## N8an. Resultado da G1a, lista de fontes v1.1 congelada e configuração v4 (28/11/2026, 11h51 a 12h05)

**G1a, rodada no WSL às 11h51** (`diagnosticos/cd07b_r4c_v1_c2/`; cópia conferida no espelho; prévia e `--write` com as mesmas 6 URLs da prévia no VM):
- **investidor10:** 3 de 3 notícias abertas, sem paywall e com data (de 25/10/2023 a 29/12/2025), com 1.900 a 3.000 caracteres de texto. C2 e C6 passam, e o site **entra**.
- **economia.estadao:** 3 de 3 notícias com paywall pela regra do r4, porque o JSON-LD traz `isAccessibleForFree` "false" (junto com "true", em outro bloco). Elas têm data (2012 e 2023).
  - Pela regra de leitura fixada antes do resultado (N8am), o C2 não passa, e o site **sai por C2**.
  - **Observação:** as páginas trazem de 4.300 a 5.700 caracteres de texto no HTML, o que pode indicar um paywall medido (algumas leituras grátis). A regra foi aplicada como estava, e a observação fica registrada para uma eventual revisão futura da lista, com decisão explícita.

**Lista de fontes v1.1**, em `registros/2026-11-28/cd07b_descoberta_v1_1/`. No WSL, vai para `registry/cd07b_descoberta_v1_1/`. Ela substitui a v1, e nenhum site fica aguardando.
- **Arquivos** (sha256 de cada um no `SHA256SUMS`):
  - `cd07b_lista_fontes_v1_1.yaml` (55cf040f…);
  - `cd07b_decisoes_por_host_v1_1.csv`, com 117 linhas (b7d679c1…);
  - `cd07b_fluxo_v1_1.md` (eeaeabeb…);
  - `cd07b_A_F6_conferencia_v1_1.csv` (8d82eca8…): 30 URLs do trademarketbrasil (18 sim) e 7 do economia.estadao (7 sim);
  - o manifesto (3da84ebb…), com os sha256 das entradas: lista v1, decisões v1, manifestos do r4c e da G1a.
- **Resultado dos 117:**
  - **23 incluídos:** os 19 da v1, mais statusinvest (9.486 estimados), acionista (3.253 estimados), investidor10 (1.137 exatos) e clicagoias (184 exatos);
  - **94 excluídos:**
    - C5: 32;
    - C7: 46 (39 da v1 e 7 da rodada);
    - não recuperado (C6): 10;
    - C1: 3;
    - C2: 2 (br.advfn e economia.estadao);
    - duplicado: 1.
- **Fontes de notícias:** 3 + 23 = **26**. A soma da C7 dos incluídos é de 38.338 (estimativas do diagnóstico).
- **Fluxo final** para o artigo: em `cd07b_fluxo_v1_1.md`. O desenho da figura fica para a escrita.

**Configuração v4** (`registros/2026-11-28/cd07b_cfg_v4/`; `cd07b_fontes.yaml` 9b8981d6…; `INSTRUCOES_CD07b_cfg_v4.md` 9a92bce9…):
- as 22 fontes da v3, sem mudança, conferidas por comparação;
- **4 novas**, com os tipos de leitura do coletor 1.1.0 (sem mudança de código, como previsto na E1):
  - clicagoias: `wp_posts_tipo`, rota posts;
  - acionista: índice de sitemap, filhos `post-sitemap`;
  - statusinvest: índice de notícias e os arquivos `post-sitemap` no host sem www. O robots.txt declara o índice em www, mas os arquivos ficam no host sem www;
  - investidor10: `/noticias/sitemap.xml` e `/sitemap-news.xml`;
- `lista_v1` com a contagem C7 da lista v1.1, para a V-A4;
- os padrões de endereço aceitam as 30 URLs contadas do acionista, do statusinvest e do investidor10;
- self-test com 135 verificações no contêiner e no VM, com a configuração real de 26 fontes;
- saída do `--write`: `data/text_corpus/registry/cd07b_indice_v3/`, só com as 4 fontes.

**Limitações registradas:**
- a F6 foi julgada por um só juiz;
- o Estadão saiu pelo sinal de paywall no JSON-LD, embora o HTML traga o texto;
- as estimativas do statusinvest e do acionista vêm de amostras pequenas de arquivos de sitemap. A V-A4 da coleta vai mostrar o valor real.

**Situação:** aguardando o usuário rodar os blocos 1 e 2 da configuração v4 (instalação, self-test e prévia das 4 fontes).

## N8ao. Instalação e prévia da configuração v4 (28/11/2026, 12h03; conferida às 20h30)

**No WSL:**
- os sha256 conferem;
- a configuração v3 foi para `archive/CD07b_CFG3_20261128/`, e a v4 foi instalada com o contato;
- a lista v1.1 foi para `registry/cd07b_descoberta_v1_1/`;
- self-test com 137 verificações (configuração real com 26 fontes; CD01 real com 346 tickers e 549 nomes; parquet disponível). Log `cd07b_cfg_v4/logs/selftest_cfg4.txt` no espelho.

**Prévia das 4 fontes** (log `cd07b_cfg_v4/logs/previa_cfg4_20261128_1203.txt`; nada gravado):
- robots.txt 200 nas 4, sem Crawl-delay; nenhuma parada;
- **clicagoias:** `X-WP-Total` de 4.293 posts em 43 páginas; na página 1, 4 de 100 itens com termo de FII ou ticker. É coerente com a contagem exata de 184 do r4c;
- **acionista:** índice com 109 arquivos, 100 deles de posts. A prévia lê só o primeiro e o último arquivo (2 e 18 URLs de FII), então a estimativa da prévia não é comparável com a do r4;
- **investidor10:** 1.104 URLs de FII em `/noticias/sitemap.xml` e 3 em `/sitemap-news.xml`. O r4c contou 1.137;
- **statusinvest:** os 4 arquivos `post-sitemap` têm 299, 532, 680 e 386 URLs de FII, **1.897 no total**.

**Achado: a estimativa do r4 para o statusinvest estava inflada.**
- O r4 estimou 9.486 a partir de 3 dos 31 arquivos de posts que achou (`amostra_3_de_31`, em `diag_r4_hosts.csv`). Os 918 URLs de FII dos 3 arquivos foram multiplicados por 31/3.
- Desses 31 arquivos, 27 ficam em `files.statusinvest.com.br` e são páginas de dados (cotações, proventos, relatórios e variação de FIIs e ações), bloqueadas pelo robots.txt desse host (403). Os outros são o `sitemap-geral` (5 entradas) e os 4 `post-sitemap` de notícias.
- Os 2 arquivos de notícias lidos pelo r4 (`post-sitemap2` com 532 e `post-sitemap4` com 386) dão os mesmos números na prévia da v4.
- **Efeito:** o statusinvest continua incluído (1.897 está bem acima do limite de 200 das estimativas), e a lista v1.1 não muda. A soma da C7 dos incluídos cai de cerca de 38.338 para cerca de 30.749. A V-A4 da coleta vai registrar a diferença.
- **Limitação do r4:** a extrapolação pela proporção de arquivos supõe que os arquivos não lidos sejam parecidos com os lidos. Isso falha quando o índice mistura sitemaps de notícias e de dados. A mesma suposição falhou no monitordomercado (N8aj), por outro motivo: lá os arquivos se repetiam.

**Redundância de leitura:** os 4 `post-sitemap` do statusinvest são lidos pelo índice e direto. São 4 pedidos a mais, e não há duplicação no índice, porque o coletor junta pela URL.

**Conclusão:** nenhum problema. Bloco 3 (`--write` em `data/text_corpus/registry/cd07b_indice_v3/`) liberado às 20h30.

**Situação:** aguardando o `--write` das 4 fontes e a cópia do índice v3 para o espelho.

## N8ap. Coleta da fase 1 nas 4 fontes novas: índice v3 (28/11/2026, 20h32 a 29/11, 0h01)

**Execução:**
- coletor 1.1.0 com a configuração v4, no WSL. Rodou de 23h32 UTC de 28/11 a 03h00 UTC de 29/11, em 3,47 h, por causa do acionista. A estimativa da prévia era de 0,1 h;
- publicado em `data/text_corpus/registry/cd07b_indice_v3/`;
- cópia no espelho (`registros/2026-11-28/cd07b_indice_v3/`, sem o WARC), com os sha256 conferidos aqui (`SHA256SUMS_wsl.txt`);
- log: `write_cfg4_20261128_2032.txt`;
- investidor10 e statusinvest terminaram às 20h33, e o clicagoias às 20h36. Só o acionista seguiu.

**Resultado por fonte** (as datas das 3 fontes de sitemap são do `lastmod`, não de publicação):

| Fonte | Pedidos | URLs no índice | Com data na janela | Depois da janela | V-A4 |
|---|---|---|---|---|---|
| clicagoias | 44 | 184 | 184 (data de publicação da API; todas de 2024) | 0 | 184 contra 184 exata: dentro de 5%; V-N9a aprovada (4.293 de 4.293 ids) |
| acionista | 259 | 2.714 | 2.714 | 0 | 2.714 contra 3.253 estimados (0,83); **coleta incompleta** |
| statusinvest | 10 | 1.896 | 1.433 | 463 | 1.433 contra 9.486 (0,15); a estimativa do r4 estava inflada (N8ao) |
| investidor10 | 3 | 1.102 | 978 | 124 | 978 contra 1.137 exata (0,86): fora de 5% |

**Acionista: parada pela regra de 10 falhas de rede seguidas.**
- Das 259 tentativas, 79 deram 200, 1 deu 301 e 179 esgotaram o tempo de 60 s (`TimeoutError`).
- O padrão foi regular: quase todo arquivo de sitemap esgotou o tempo nas 2 primeiras tentativas e respondeu na 3ª. Isso sugere que o site gera o arquivo na hora e demora mais de 60 s, e que a 3ª tentativa encontra o arquivo pronto.
- Os arquivos 12, 67, 69, 79, 80, 83, 84 e 85 falharam nas 3 tentativas. A falha seguida de 83, 84, 85 e da 1ª tentativa do 86 completou as 10, e o domínio parou.
- **Lidos 77 dos 100 arquivos de posts.** Faltam 23: 12, 67, 69, 79, 80 e 83 a 100. Pela numeração do sitemap, os de 83 a 100 devem ser os posts mais recentes.
- **Estimativa do que falta:** com a média de 35 URLs de FII por arquivo lido (2.714 em 77), cerca de 800.

**Datas do `lastmod` e a janela:**
- O `lastmod` é a data da última modificação, que nunca é anterior à publicação.
- Por isso, um item com `lastmod` **antes** da janela foi publicado antes dela, e excluir esse item é seguro.
- Um item com `lastmod` **depois** da janela pode ter sido publicado dentro dela e modificado depois. São 463 no statusinvest e 124 no investidor10. No v2 eram 214.
- **Para a proposta da fase 2:** os itens com data só pelo `lastmod` e marcados "depois" seguem como candidatos, e a data de publicação vem da própria página. Não há mudança na fase 1.
- A diferença do investidor10 na V-A4 vem sobretudo disso (978 + 124 = 1.102, contra 1.104 no sitemap) e da leitura do r4c em outros arquivos do índice.

**Cobertura somada do índice v1 + v2 + v3:**
- Regra: URL sem repetição, item com data na janela, FII pela coluna `fiis`. Cálculo feito aqui nas cópias do espelho.
- 41.456 itens na janela, 22.935 deles ligados a pelo menos 1 FII;
- 292 de 346 FIIs com pelo menos 1 notícia; mediana de 12 por FII; máximo 1.313;
- 48 FIIs atingem a meta de 200, contando o FNET.
- Pela mesma regra, o v1 + v2 dava 290 FIIs, mediana 10 e 44 na meta. A N8aj trazia 292, 10 e 45, com uma regra de contagem um pouco diferente.
- Contando também os itens "depois" pelo `lastmod`: 297 FIIs, mediana 13, 49 na meta.
- O FNET segue com só 20 FIIs, então a escala do FNET continua sendo o que mais pesa na meta.

**Decisão pedida (H1), sobre os 23 arquivos que faltaram no acionista:**
- **H1a (recomendada):** uma única repetição, só dos 23 arquivos, com o mesmo coletor 1.1.0 e os mesmos parâmetros.
  - A configuração v5 muda só o filtro `filhos` do acionista para esses 23 números.
  - A saída vai para uma pasta nova (`cd07b_indice_v3_rep`); o v3 fica como está, e a união pela URL fica para a fase 2.
  - O que não voltar fica como "não recuperado" no relato, sem nova tentativa.
  - É a mesma lógica da F3 do r4: repetir só por falha técnica, nunca por resultado ruim.
  - Cerca de 1 h, sem precisar de ninguém olhando.
- **H1b:** aceitar os 77 de 100 arquivos e registrar a limitação (falta o período mais recente do acionista).
- **H1c:** repetir o acionista inteiro (cerca de 4 h), sem ganho sobre a H1a.
- **Fundamento:**
  - Information Sciences: nada;
  - Elsevier: [page2021prisma] (relatar os registros não recuperados);
  - outros: [nosek2018preregistration] (desvio relatado);
  - preprints: nenhum.

**Situação:** aguardando o "ok" do usuário para a H1a, ou outra escolha.

## N8aq. H1a aprovada; configuração v5 e roteiro da repetição entregues (29/11/2026, 0h53 a 1h05)

**Aprovação:** "ok" às 0h53 para a H1a.

**Configuração v5** (`registros/2026-11-29/cd07b_cfg_v5/cd07b_fontes.yaml`, sha256 63905cb9…, contato vazio):
- igual à v4, menos a versão (`versao_config: 5`), o comentário da versão e o filtro `filhos` do acionista;
- o filtro passou de `post-sitemap\d*\.xml` para `/post-sitemap(12|67|69|79|80|8[3-9]|9[0-9]|100)\.xml`;
- conferido por comparação do YAML: as outras 25 fontes estão iguais, e no acionista só o filtro mudou;
- conferido na função de escolha do próprio coletor (`escolher_filhos`), num índice simulado com os 109 nomes do índice real (100 `post-sitemap` e 9 de tags, páginas e categorias):
  - são escolhidos exatamente os 23 arquivos que faltaram, sem nenhum dos 77 já lidos;
  - a prévia lê o 12 e o 100;
  - os nomes não mudam ao serem normalizados pelo coletor;
- self-test com 135 verificações no contêiner, com a configuração v5 (137 esperadas no WSL).

**Roteiro único** (`rodar_h1a_cd07b.sh`, sha256 a58cbf24…; `INSTRUCOES_CD07b_cfg_v5_H1a.md`, 17d922ad…). Primeiro uso da convenção de progresso visível de 28/11:
- confere os sha256 da pasta e o sha256 do coletor (1.1.0);
- guarda a v4 em `archive/CD07b_CFG4_20261129/` e instala a v5 com o contato da v4, sem mostrá-lo. Depois confere a configuração instalada contra o sha256 da v5, com o contato apagado;
- self-test: exige 137 verificações e 26 fontes;
- prévia do acionista, com uma linha a cada 15 s. Exige "filhos 23 de" e nenhuma parada;
- coleta em sessão separada do terminal (`setsid nohup`), com uma linha por minuto: arquivos lidos de 23, contados pelas respostas 200 no WARC menos o robots.txt e o índice; tempo passado; estimativa do que falta; idade da última resposta;
- cópia para o espelho (`registros/2026-11-29/cd07b_indice_v3_rep/`), sem o WARC, com conferência dos sha256;
- pode ser rodado de novo: se a coleta estiver rodando, só acompanha; se já tiver publicado, só copia; se a pasta de saída existir sem manifesto, para sem apagar nada.

**Testes do roteiro** (no contêiner, com um coletor simulado e intervalos curtos):
- passou de ponta a ponta, com a configuração instalada na versão 5 e o contato mantido;
- com SIGINT no grupo do terminal, o roteiro parou e a coleta continuou e publicou; rodar de novo fez só a cópia;
- parou antes de coletar nos 3 casos de erro testados: prévia com 22 arquivos, configuração do espelho alterada e coletor com outro sha256.

**Situação:** aguardando o usuário rodar o roteiro no WSL (cerca de 1 h) e avisar.

**Ajuste na convenção de progresso (29/11, 1h06 a 1h07):** o usuário pediu que o progresso seja uma barra única com a porcentagem, atualizada no lugar, como num instalador, e não linhas de tempo em tempo. Pediu também que o roteiro que já rodava não fosse mudado. A versão com a barra não foi entregue, e a convenção nova vale para os próximos scripts (estado, "Ambiente e convenções").

## N8ar. Resultado da H1a: 1 dos 23 arquivos recuperado (29/11/2026, 1h00 a 1h18)

**Execução** (roteiro `rodar_h1a_cd07b.sh`, no WSL):
- self-test com 137 verificações e 26 fontes (`cd07b_cfg_v5/logs/selftest_cfg5.txt`);
- prévia (`previa_cfg5_20261129_0100.txt`) de cerca de 6 min: "filhos 23 de 109", como esperado. Os 2 arquivos que ela lê, o 12 e o 100, responderam, com 17 e 18 URLs de FII;
- coleta de 04h06 a 04h17 UTC, em 0,19 h, com 14 pedidos;
- publicado em `data/text_corpus/registry/cd07b_indice_v3_rep/`;
- cópia no espelho (`registros/2026-11-29/cd07b_indice_v3_rep/`, sem o WARC), com os sha256 conferidos aqui (`SHA256SUMS_wsl.txt`).

**Resultado:**
- o arquivo 12 respondeu em 0,15 s, provavelmente já gerado pelo pedido da prévia. Trouxe 1.000 URLs, das quais 17 são de FII, todas novas em relação ao v3, com data na janela e 7 com ticker;
- os arquivos 67, 69 e 79 esgotaram o tempo de 60 s nas 3 tentativas. Já tinham falhado nas 3 tentativas na coleta do v3;
- com a 1ª tentativa do 80, foram 10 falhas seguidas, e o domínio parou de novo. Os arquivos de 83 a 100 não foram pedidos.

**Leitura pela regra fixada antes (N8ap, repetição única):**
- os 22 arquivos que faltam (67, 69, 79, 80 e 83 a 100) ficam como **"não recuperado"**;
- o acionista fecha com **78 de 100 arquivos** e **2.731 URLs de FII** (2.714 do v3 e 17 da repetição);
- faltam cerca de 770 URLs, pela média de 35 por arquivo. A maior parte deve ser do período mais recente.

**Diagnóstico técnico, para eventual revisão futura do coletor:**
- a regra de parada é por domínio. Três arquivos que nunca respondem, quando ficam em sequência, bastam para parar o site inteiro, embora a maioria dos outros arquivos responda na 3ª tentativa;
- uma revisão poderia pular o arquivo depois das 3 tentativas sem contar essas falhas para a parada do domínio;
- **não proposta agora:** o ganho seria de cerca de 770 URLs, menos de 2% dos 41,5 mil itens do índice, e a regra fixada antes encerra a tentativa.

**Cobertura somada do índice v1 + v2 + v3 + repetição** (mesma regra da N8ap):
- 41.473 itens na janela, 22.942 ligados a pelo menos 1 FII;
- 292 de 346 FIIs com notícia; mediana 12; máximo 1.313;
- 48 FIIs na meta de 200, com o FNET.

**Situação:** a fase 1 da CD07b está encerrada para as 26 fontes da lista v1.1. Índices: v1, v2, v3 e `cd07b_indice_v3_rep`, a juntar pela URL na fase 2.

## N8as. Proposta da revisão 1.2.0 do coletor: fase 2 (29/11/2026, 8h44 a 8h55)

**Pedido do usuário (8h44):** "Retomar CD07b: fase 2".

**Ponto de partida:** a proposta CD07b v2, aprovada em 20/11, já fixou as regras gerais da fase 2:
- quem entra;
- WARC e três sha256;
- E3b (trafilatura e htmldate);
- E4a (data declarada, validada pela V-N3');
- E7a (robots.txt, ritmo e paradas);
- D2;
- portão G2 (V-N2, V-N6 e V-N7).

A proposta nova (`claude/proposta_cd07b_rev120_fase2_v1.md`; espelho `registros/2026-11-29/`) só pede o que a fase 1 deixou em aberto.

**Números de partida** (calculados aqui nas cópias dos índices v1, v2, v3 e da repetição; URL sem repetição):
- 43.133 URLs, todas com `relevante` = 1;
- 41.473 com data na janela;
- 1.011 com data só pelo `lastmod` e marcada "depois";
- 649 com data de publicação real fora da janela (629 depois e 20 antes);
- 1.166 URLs fora do padrão de artigo do sitemap são notícias reais com nome curto, vindas das APIs (fechamentos do IFIX, por exemplo), e ficam;
- todas as fontes usam 5 s entre pedidos;
- tempo estimado de 16 a 18 h (o fiis.com.br, com 11.148 páginas, é o maior) e cerca de 1,5 GB de WARC.

**Plano em passos separados:**
1. instalação de trafilatura 2.4.0 (de 23/11/2026) e htmldate 1.11.0 (de 02/10/2026), as mais recentes no PyPI em 29/11, ambas Apache-2.0;
2. `coletar`: só baixa para o WARC, com retomada e barra de progresso;
3. `extrair`: sem rede, a partir do WARC, com saída em `staging/cd07b_textos_v1`;
4. V-N7 automática e V-N6 conferida pelo usuário.

O vínculo (V-N2) e a validação das datas (V-N3') ficam para a revisão seguinte.

**Decisões pedidas:**
- **F1 (quais páginas):**
  - F1a (recomendada): 42.484 páginas, ou seja, as da janela mais as do `lastmod` "depois", porque o `lastmod` é a data da última modificação [sitemaps_protocol];
  - F1b: só as da janela;
  - F1c: só as ligadas a um FII.
- **F2 (ordem):**
  - F2a (recomendada): sorteada com semente fixa, para que um corte deixe uma amostra aleatória do período [cho1998ordering, Elsevier];
  - F2b: cronológica.
- **F3 (falhas):**
  - F3a (recomendada): retomável, com até 2 sessões a mais, cada uma pelo menos 12 h depois da anterior; 404 e 410 ficam como "removida" [olston2010crawling];
  - F3b: sessão única.
- **F4 (leitura da V-N6):**
  - F4a (recomendada): 60 páginas no total, estratificadas por fonte (1 por fonte e 34 proporcionais ao volume), com marcas automáticas em todas: menos de 300 caracteres, sem título, trecho repetido em 20% ou mais das páginas da fonte e sem data. Uma fonte com mais de 10% de páginas marcadas ganha regra própria e mais 10 páginas na conferência. O critério continua ≥ 90% com Wilson ≥ 0,80, ou seja, 55 de 60;
  - F4b: 60 por fonte (1.560 páginas).

**Regras fixadas na proposta (contestáveis):**
- ordem das datas de publicação: API, JSON-LD `datePublished`, `article:published_time`, htmldate (data original, modo extensivo);
- a data de atualização fica num campo separado;
- uma diferença de mais de 1 dia entre a API e a página fica marcada.

**Fundamento:**
- Information Sciences: nada novo (busca de 29/11);
- Elsevier: [cho1998ordering];
- outros: [olston2010crawling] e [sitemaps_protocol], além das referências da v2;
- preprints: nenhum.

**Bibliografia:** entram [cho1998ordering], [olston2010crawling] e [sitemaps_protocol]. O arquivo `referencias_corpus_textual_p2.bib` passa a ter 95 entradas.

**Situação:** aguardando o "ok" do usuário para F1 a F4, ou outra escolha.

## N8at. F1a a F4a aprovadas; passo 1 (instalação de trafilatura e htmldate) entregue (29/11/2026, 8h56 a 9h10)

**Aprovação:** "ok" às 8h56 para F1a, F2a, F3a e F4a e para as regras fixadas na proposta (N8as).

**Lock** (`requirements_cd07b_fase2.lock.txt`, sha256 6922825f…):
- **Resolução:** feita no VM com o resolvedor do próprio pip (`--dry-run --report`), com Python 3.12 e Linux x86_64, contra o freeze do `.venv_gilberto` de 27/11. Os sha256 foram conferidos com o JSON do PyPI.
- **Entram 9 pacotes novos:**
  - trafilatura 2.4.0 e htmldate 1.11.0;
  - courlan 1.5.0, dateparser 1.5.1, regex 2026.11.25, pytz 2026.6, tzlocal 5.4.5, urllib3 2.8.0 e certifi 2026.11.20.
- **Muda 1 pacote que já existia:** o charset-normalizer passa de 3.5.2 para 3.5.3. O trafilatura 2.4.0 exige a 3.5.3 ou mais nova.
- **Sem mudança:** lxml 6.1.3, python-dateutil 4.0.0 e tzdata 2026.6, que já estão na versão pedida.
- **Licenças:**
  - Apache-2.0: trafilatura, htmldate, courlan e regex (o regex também traz CNRI-Python);
  - BSD-3-Clause: dateparser;
  - MIT: pytz, tzlocal, urllib3 e charset-normalizer;
  - MPL-2.0: certifi.
- **Para desfazer:** um lock à parte com o charset-normalizer 3.5.2 (`requirements_cd07b_fase2_desfazer.lock.txt`, 923027f7…).

**Roteiro único** (`rodar_passo1_cd07b_fase2.sh`, 3f901473…; `INSTRUCOES_CD07b_fase2_passo1.md`, 59eeaac3…; `teste_fumaca_cd07b_fase2.py` 1.0.0, fc08582d…), em `registros/2026-11-29/cd07b_fase2_passo1/`. As 11 etapas:
- conferência dos sha256 e do ambiente;
- freeze de antes;
- self-tests de todos os scripts de `scripts/` que têm `--self-test`, como linha de base;
- download com `--require-hashes` e conferência de cada arquivo com o PyPI;
- simulação sem internet: a instalação precisa trazer exatamente o que está no lock;
- instalação com `--no-index --no-deps --require-hashes`;
- freeze de depois: só pode mudar o que está no lock;
- `pip check`;
- teste de fumaça sem internet (23 verificações), com uma notícia inventada: versões, corpo sem menu, barra lateral e rodapé, título, autor, data de publicação e data de atualização;
- self-tests de novo: os que passavam precisam continuar passando, com o mesmo número de verificações;
- sha256 e cópia dos logs para o espelho.

Também:
- é o primeiro roteiro com a barra única de porcentagem, atualizada no lugar;
- tem o modo `--desfazer`, que volta o ambiente ao freeze de antes.

**Testes do roteiro no VM** (Python 3.12.16, pip 24.0; ambiente com as versões de 27/11 dos pacotes que o lock toca; scripts simulados):
- **rodada completa aprovada:** a simulação bateu com o lock, só o lock mudou, o `pip check` passou e o teste de fumaça deu 23 de 23;
- **rodar de novo:** o roteiro só informa que o passo já foi concluído;
- **`--desfazer`:** o freeze voltou a ficar igual ao de antes, duas vezes;
- **o roteiro parou nos 5 erros postos de propósito:**
  - um self-test que piora depois da instalação;
  - rodar de novo sem desfazer;
  - um lock alterado na pasta (sha256 da pasta);
  - um sha256 trocado dentro do lock (o pip recusou o download);
  - um lock diferente já em `env/`;
- **teste de fumaça:** com uma versão errada no lock, ele falha.

**Limitação:** o teste no VM não usou uma cópia inteira do `.venv_gilberto`. A simulação da etapa 6 confere a resolução no ambiente real antes de instalar qualquer coisa.

**Correção de horário:** a proposta (N8as) foi entregue antes das 8h56, e não às 9h20 como estava anotado.

**Situação:** aguardando o usuário rodar o roteiro no WSL e mandar a tela final.

## N8au. Passo 1 instalado no WSL (29/11/2026, 9h14)

**Resultado** (`cd07b_fase2_passo1/logs/` no espelho; os logs conferem com `SHA256SUMS_logs`):
- `PASSO 1 OK`;
- o freeze de antes era idêntico ao de 27/11;
- entraram os 9 pacotes novos, e o charset-normalizer passou de 3.5.2 para 3.5.3, exatamente como no lock;
- os 11 arquivos conferem com o PyPI;
- `pip check` sem problemas;
- teste de fumaça com 23 de 23 verificações.

**Self-tests** (12 scripts, antes e depois):
- 10 iguais;
- **CD04:** passa nas duas vezes. A última linha mudou só no tempo do OCR (63 s e 68 s) e no nome da pasta temporária;
- **`diag_candidatos_cd07b_r4.py` 1.0.4:** já falhava antes, como esperado, porque só roda com o coletor 1.0.1, substituído desde 28/11 (N8ag);
- nenhum piorou.

## N8av. Coletor 1.2.0 entregue: subcomandos coletar e extrair (29/11/2026, 9h15 a 9h50)

**Arquivos** (`registros/2026-11-29/cd07b_v120/`):
- `cd07b_coletar_portais.py` 1.2.0 (sha256 b11ae1a5…, 4.194 linhas);
- `rodar_cd07b_fase2.sh` (18c098a8…);
- `INSTRUCOES_CD07b_120.md` (98085818…);
- `testes_vm/`, com o self-test, as mutações e o ensaio.

A fase 1 (`indexar`) e a configuração v5 não mudam. Os 137 testes da 1.1.0 continuam no self-test.

**`coletar`:**
- **plano:** os quatro índices da fase 1 são juntados pela URL, cada um conferido pelo sha256 do próprio manifesto. Se uma URL se repetir, fica o registro com a data de maior prioridade; não houve nenhuma repetição.
- **F1a:** entram as páginas com janela "dentro", mais as com janela "depois" e data de origem `sitemap_lastmod`. Nos dados reais, são 42.484 = 41.473 + 1.011. Ficam de fora 649: 621 da API depois da janela, 20 da API antes dela e 8 do sitemap de notícias depois dela.
- **Host:** o "domínio" do plano é o host da URL, que é o que recebe os pedidos e cujo robots.txt vale. Ele tem que ser o domínio da fonte na configuração, com ou sem `www.`. Isso só acontece no clubefiinews (`clubefiinews.com.br` na configuração, `www.clubefiinews.com.br` nas URLs).
- **F2a:** ordem sorteada por domínio, com `random.Random`, a partir do sha256 de "20261129:<domínio>".
- **O plano fica gravado** na primeira sessão (`_cd07b_fase2/plano_fase2.csv`, com o sha256). Se um plano refeito for diferente do gravado, a coleta para antes de qualquer pedido.
- **Pedidos:** pelo mesmo `Coletor` da fase 1: robots.txt; 1 conexão por host; pelo menos 5 s entre pedidos, ou o Crawl-delay; Retry-After; parada depois de 5 respostas 429 ou 403 seguidas, ou de 10 timeouts seguidos. Um WARC novo por host e por sessão (`cd07b_fase2_<carimbo>.warc.gz`).
- **Resultados:**
  - finais: ok; removida (404 ou 410); bloqueada pelo robots.txt; externo (redirecionamento para outro host, com a URL de destino guardada); outro código HTTP;
  - repetíveis: falha (rede, 403, 429 ou 5xx).
- **F3a:**
  - um diário por sessão (`sessoes/<carimbo>/eventos.jsonl`), com cada linha gravada e sincronizada na hora;
  - uma passada sem registro de fim foi interrompida e continua só com o que ainda não foi pedido nela;
  - depois do fim de uma passada (concluída ou parada pela E7a), a seguinte só começa 12 h depois e leva as falhas e as páginas que ficaram sem pedido;
  - no máximo 3 passadas. O que sobrar fica "não recuperado".
- **Outros:**
  - uma trava impede duas coletas ao mesmo tempo;
  - SIGINT e SIGTERM encerram depois do pedido em curso;
  - o resumo da sessão traz o sha256 de cada WARC.
- **Progresso:** `logs/cd07b_fase2/progresso.json` a cada segundo. O tempo restante é o do site mais lento, pelo ritmo medido. O roteiro mostra uma barra única, atualizada no lugar.
- **Prévia (sem `--write`):** 2 páginas por fonte, com a extração mostrada (título, tamanho, data e origem, marcas) e a estimativa de tempo e de WARC. Nada é gravado.

**`extrair`** (sem rede; com vários processos):
- lê cada página pelo ponteiro do diário no WARC e confere o registro;
- **texto e título:** trafilatura 2.4.0 com opções fixas, gravadas no manifesto: sem comentários, com tabelas, sem links e imagens, sem deduplicação;
- **data de publicação, na ordem da seção 5 da proposta:** API do site, JSON-LD `datePublished` de um objeto do tipo Article (e de outro tipo, se não houver), `article:published_time` e htmldate (original, extensivo, com a data máxima igual ao dia da captura, para ser reprodutível). A data de atualização fica num campo separado. Diferença de mais de 1 dia entre a API e a página fica marcada.
- **`available_at`:** publicação + 7 dias (E4a).
- **Três sha256:** original (o corpo HTTP), extraído (o texto do trafilatura) e normalizado (NFC, sem HTML, espaços colapsados, título e corpo em linhas separadas).
- **Marcas F4a:**
  - menos de 300 caracteres;
  - sem título;
  - sem data;
  - trecho repetido: o mesmo parágrafo de 200 ou mais caracteres em 20% ou mais das páginas da fonte, e em pelo menos 2;
  - a fonte com mais de 10% de páginas marcadas é indicada para ganhar regra própria.
- **Também marcados:** paywall pelo JSON-LD, página fora da janela pela data da própria página, e página que não é HTML.
- **V-N7, automática (limiar de 100%):**
  - registro `response` do WARC;
  - URI do WARC igual à URL final;
  - sha256 do original igual ao do diário;
  - sha256 do texto reproduzido;
  - extração determinística numa amostra sorteada de 50;
  - todas as páginas do plano com situação.
- **Saída** em `staging/cd07b_textos_v1/`, em pasta nova:
  - os textos só em `cd07b_textos.parquet` (D2);
  - tabelas sem texto: meta, situação, marcas por fonte e V-N7.
- **Fica para depois:** a página da V-N6 e o sorteio dela (F4a) serão entregues com os textos reais em mãos, junto com o roteiro do `extrair`.

**Testes:**
- **self-test:** 201 verificações no VM, com Python 3.12, pip 24.0 e as versões do `.venv_gilberto`. No WSL devem ser 202, porque o CD01 real entra na conta. As 65 novas usam um projeto sintético com 2 fontes e páginas inventadas: plano, prévia, contato, trava, interrupção e retomada, as 12 h e o máximo de 3 passadas, 404 e 410, robots.txt, redirecionamentos, plano alterado, índice adulterado, ordem das datas, JSON-LD com duas datas, paywall, sem data, trecho repetido, codificação, os três sha256 reproduzidos do WARC, D2 e V-N7.
- **Mutações:** 24 erros postos de propósito; o self-test falhou em todos.
- **Plano real no VM:** com a configuração v5 e os índices do espelho, deu 42.484 páginas (plano sha256 68981dd7…) e cerca de 15,5 h para o site mais lento (fiis.com.br, 11.148 páginas). O VM não acessa os sites.
- **Ensaio sem rede**, com 3 sites simulados e 900 páginas:
  - SIGTERM depois de 1,5 s: 401 páginas gravadas, passada sem fim, sessão marcada como interrompida;
  - a retomada fez as 499 que faltavam, sem nenhuma repetida;
  - o `extrair` com 4 processos passou nas 6 verificações da V-N7.
- **Roteiro:**
  - `instalar` testado no VM: guarda a 1.1.0, instala a 1.2.0 e faz a prévia;
  - `coletar` testado com um coletor simulado, sem rede: acompanha até o fim e copia os diários; Ctrl+C num terminal real fecha só a barra, e a coleta continua; rodar de novo volta a mostrar a barra; também mostra "nada a coletar" e recusa um coletor instalado diferente.
  - Rodar o `coletar` real no VM foi bloqueado pela verificação automática de segurança, porque pediria páginas aos sites reais. Por isso, o teste foi com o coletor simulado.

**Situação:** aguardando o usuário rodar o `instalar` (prévia) no WSL e mandar a tela. A coleta só começa depois que a prévia for conferida.

## N8aw. Instalação e prévia do coletor 1.2.0 no WSL; coleta liberada (29/11/2026, 9h44 a 9h55)

**Instalação** (logs em `cd07b_v120/logs/` no espelho):
- os sha256 conferem;
- self-test com **202 verificações**, antes e depois da cópia, como esperado;
- a 1.1.0 foi para `archive/CD07b_R110_20261129/`.

**Prévia** (`previa_fase2_20261129_0944.txt`; nada gravado):
- **plano:** 42.484 páginas (41.473 na janela e 1.011 pelo `lastmod`), sha256 68981dd7…, igual ao calculado no VM;
- **robots.txt:** 200 em 25 sites; no clubefiinews deu 404, que pela regra da E7a significa sem restrição. Nenhum site parou;
- **páginas:** 50 de 52 vieram com 200;
- **extração:** todas as 50 com título e texto, de 382 a 8.715 caracteres, e nenhuma marca F4a. No acionista, onde o r4c não achou texto em `<p>`, o trafilatura extraiu 633 e 2.312 caracteres;
- **datas:**
  - nas fontes de API, a data veio da API e confere com a do índice;
  - nas fontes de sitemap, veio do JSON-LD do artigo;
  - a F1a funcionou como previsto. No monitordomercado, o `lastmod` era de 2023, e a página diz que a notícia é de abril de 2021. Já entre as páginas com `lastmod` "depois", 5 de 6 têm a publicação mesmo depois da janela (statusinvest, borainvestir, investidor10 e clubefiinews) e vão sair na extração;
- **tempo:** cerca de 15,5 h para o site mais lento (fiis.com.br, 11.148 páginas);
- **WARC:** cerca de 1,9 GB (página média de 204 KB; compressão 0,23).

**As 2 páginas sem 200:**
- **capitalizo:** "falha", da rede. É repetível e ganha a passada seguinte se falhar de novo na coleta;
- **exame:** `/mercado-imobiliario/os-melhores-fundos-imobiliarios-de-2012/` deu "redirecionamentos_demais" (mais de 5 redirecionamentos no mesmo host). É resultado final pela regra. Se isso aparecer em muitas páginas do exame na coleta, o caso volta como decisão. O coletor não guarda cookies, e um site que redireciona até receber um cookie entra em ciclo.

**Para o script 25:** o título do fiis.com.br traz caracteres invisíveis U+200C entre as palavras. A normalização do terceiro hash não os remove, o que é correto para o hash, mas a limpeza de texto do 25 deve removê-los. A pendência entra junto com a das letras espaçadas.

**Situação:** prévia conferida às 9h55, sem problema que impeça a coleta. Coleta liberada: `rodar_cd07b_fase2.sh coletar`.

