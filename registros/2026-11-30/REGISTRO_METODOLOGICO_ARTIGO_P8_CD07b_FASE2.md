# Registro metodológico para o artigo — Parte 8: fase 2 da CD07b, coleta e extração do texto das notícias (desde 30/11/2026)

- **Atualizado em:** 30/11/2026, 15h55 (N8bg: limpeza 1.0.1 publicada em `cd07b_textos_v3`, com a V-E2 e a V-E2c aprovadas; trava em 253 páginas; 2 linhas protegidas do IRDM11; 0 de 36.301 páginas fora das 5 fontes mudaram; conferência da tabela sem texto; `sortear` liberado; N8bf: conferência às cegas, 20 de 30 e kappa 0,53 depois do esclarecimento do rótulo D; segunda olhada com o motivo de cada linha; proposta 1.0.1 versão 2 aprovada às 14h44, com R1a′, R2a e R3a; limpeza 1.0.1 e V-N6 1.1.1 entregues às 15h00; N8be: limpeza 1.0.0 publicada (`cd07b_textos_v2`); defeito da M1a no investidor10 achado pela tabela sem texto e confirmado por diagnóstico só de leitura; proposta da limpeza 1.0.1 com a trava de cobertura; conferência humana às cegas com previsão pré-registrada às 14h08; N8bd: proposta M1 aprovada às 12h39, com M1a, M2a, M3a e M4a; limpeza 1.0.0 e V-N6 1.1.0 entregues às 13h05; N8bc: diagnósticos 1.0.0 e 1.1.0 da V-N6 reprovada; a mensagem de JavaScript do daytradebrasil vem do player do YouTube, não do texto extraído; pop-ups, anúncios e molde medidos; proposta M1 escrita; N8bb: V-N6 reprovada, com 51 de 60 páginas ok e as falhas em 5 fontes; N8ba: extração completa, V-N7 aprovada, regra própria para o mercadohoje e decisão L2 do usuário, sem passada 3; N8az: script da V-N6 entregue; N8ay: L1a aprovada, passada 2 e prévia do `extrair`; N8ax: fim da passada 1 da coleta da fase 2 e decisão L1 pedida).
- **Relação com as outras partes:** continua a Parte 6 (`REGISTRO_METODOLOGICO_ARTIGO_P6_CD07b_A_LISTA_V1_1.md`, N8ak a N8aw), com a numeração mantida. A proposta da fase 2, as decisões F1a a F4a, a instalação e a prévia estão na Parte 6 (N8as a N8aw). Esta parte foi separada em 30/11 pelo mesmo motivo de tamanho. As oito partes seguem as mesmas regras de governança (seção 1 da Parte 1).
- **Bibliografia:** a mesma das Partes 2 a 6, `referencias_corpus_textual_p2.bib`. Em LaTeX: `\bibliography{referencias_corpus_textual,referencias_corpus_textual_p2}`.
- **Citações:** no formato `[chave]`.

---

## N8ax. Coleta da fase 2: fim da passada 1 (29/11/2026, 9h54, a 30/11/2026, 0h47; conferida às 7h10)

**Execução:**
- coletor 1.2.0 no WSL, sessão `20261129T125415Z`, de 12h54 UTC de 29/11 a 03h47 UTC de 30/11. Foram 15,52 h, sem interrupção, contra cerca de 15,5 h estimadas na prévia. O site mais lento foi o fiis.com.br, com 11.148 páginas;
- a coleta do FNET (Parte 7) rodou ao mesmo tempo, num terminal separado, desde 18h45 de 29/11;
- **diários sem texto** no espelho (`registros/2026-11-29/cd07b_fase2_coleta/`), com os sha256 conferidos aqui:
  - `plano_fase2.csv` (68981dd7…, igual ao da prévia);
  - `20261129T125415Z/eventos.jsonl` (150731a3…);
  - `20261129T125415Z/resumo_sessao.json` e `resumo_sessao.txt`;
- o WARC tem 26 arquivos, um por site, e fica só no WSL. O sha256 de cada um está no evento `fim` do diário.

**Resultado das 42.484 páginas do plano:**
- **ok: 42.315 (99,60%);**
- removida (404): 122, sendo 118 do exame e 4 do clubefiinews;
- redirecionamentos demais: 40, todos do exame;
- falha (HTTP 500): 5, sendo 4 do exame e 1 do investidor10;
- externo: 2, ambos do capitalizo, com redirecionamento 301 para `conteudo.capitalizo.com.br` (e-book e página de conteúdo).

**Por site:**
- 24 dos 26 sites tiveram 100% de ok, ou só páginas removidas e externas (clubefiinews com 1.484 de 1.488; capitalizo com 815 de 817; investidor10 com 1.098 de 1.099);
- nenhum site parou pelas regras da E7a.

**Exame** (615 páginas; 453 ok, ou 73,7%):
- **118 removidas (404):** todas em `/invest/`; pela data do índice (API do WordPress), 67 de 2021, 45 de 2022 e 6 de outros anos. A API ainda lista esses posts, mas as páginas dão 404. Pela regra da F3a, fixada antes, são resultado final. Com isso, o exame fica com 58 páginas de 2021 e 45 de 2022, contra 132 e 92 no plano.
- **40 com redirecionamentos demais:** 35 em `/mercado-imobiliario/`, 3 em `/invest/` e 2 em `/economia/`. A URL redireciona para ela mesma até o limite de 5, sem código final. É o mesmo padrão visto na prévia (N8aw). As datas se espalham de 2011 a 2022 (12 de 2012, 11 de 2013, 6 de 2021). Os anos de 2012 e 2013 continuam com 55 e 63 páginas ok do exame.
- **4 falhas (500):** 3 em `/revista-exame/` e 1 em `/invest/`, todas entre 13h02 e 13h56 UTC de 29/11.

**Passada 2 (F3a):** já liberada, porque a passada 1 desses domínios terminou há mais de 12 h. Ela vai levar as 5 páginas com falha (4 do exame e 1 do investidor10).

**Decisão pedida (L1), registrada antes como "volta como decisão" se o ciclo de redirecionamentos do exame aparecesse em muitas páginas (N8aw):**
- **L1a (recomendada):** manter as 40 como resultado final ("redirecionamentos demais") e relatar a limitação.
  - São 40 de 42.484 páginas (0,09%) e de uma fonte só, espalhadas por vários anos, sem criar buraco num período.
  - Recuperar essas páginas exigiria mudar a forma de pedir do coletor (guardar cookies entre redirecionamentos). Seria uma revisão nova, com testes e aprovação, para no máximo 40 páginas.
  - O coletor não guarda cookies por desenho, para que cada pedido seja independente e reprodutível.
- **L1b:** revisão 1.2.1 com cookies só para essas 40 páginas e uma passada extra só para elas. Cerca de 1 h de implementação e testes, e alguns minutos de coleta.
- **Fundamento:**
  - Information Sciences: nada;
  - Elsevier: nada específico;
  - outros: [olston2010crawling] (falhas de coleta relatadas como parte do processo) e [nosek2018preregistration] (decisão relatada);
  - preprints: nenhum.

**Limitações registradas:**
- exame: 118 páginas de 2021 e 2022 removidas do site e 40 inacessíveis por ciclo de redirecionamento;
- capitalizo: 2 páginas que viraram páginas de conteúdo em outro host.

**Situação:** L1a aprovada às 7h21 (N8ay).

## N8ay. L1a aprovada; passada 2; prévia do `extrair`; extração liberada (30/11/2026, 7h19 a 7h25)

**Aprovação:** "ok" às 7h21 para a L1a. As 40 páginas do exame com redirecionamentos demais ficam como resultado final, relatado como limitação.

**Passada 2 (F3a)** (sessão `20261130T101908Z`, 0,03 h):
- as 5 páginas deram HTTP 500 de novo: 4 do exame e 1 do investidor10;
- passada 3, a última, liberada às 19h19 (investidor10) e às 19h21 (exame) de 30/11;
- situação acumulada: ok 42.315; removida 122; redirecionamentos demais 40; falha 5; externo 2.

**Prévia do `extrair`** (nada gravado; 3 páginas por fonte, 78 no total):
- todas com texto (de 344 a 8.715 caracteres), data de publicação e integridade 1;
- **origem da data:** API do WordPress nas fontes de API; JSON-LD do artigo no acionista, borainvestir, investidor10, monitordomercado, statusinvest, clubefiinews, empiricus e nordinvestimentos;
- as 3 páginas do clicagoias têm de 344 a 410 caracteres, perto do limite de 300 da marca "curto";
- o urllib3 avisou que não tem suporte a proxy SOCKS (`DependencyWarning`). O aviso é inofensivo, porque nenhum proxy é usado.

**Decisão de ordem (do Claude, comunicada):** a extração completa roda já, sem esperar a passada 3.
- As 5 páginas abertas ficam como "pendente" na tabela de situação.
- Se alguma voltar na passada 3, a extração é refeita numa pasta nova (`cd07b_textos_v2`). A extração é determinística e é conferida pela V-N7.

**Situação:** `extrair --write` liberado às 7h25, com cópia das tabelas sem texto para `registros/2026-11-30/cd07b_textos_v1/`.

## N8az. Script da V-N6 entregue (30/11/2026, 7h25 a 7h45)

**Arquivos** (`registros/2026-11-30/cd07b_vn6_v100/`):
- `cd07b_vn6.py` 1.0.0 (sha256 7f322ee4…, 864 linhas);
- `rodar_cd07b_vn6.sh` (87d5c472…), com `instalar`, `sortear`, `abrir` e `avaliar`;
- `INSTRUCOES_CD07b_VN6.md`;
- `testes_vm/`. A imagem de exemplo fica fora do `SHA256SUMS`, porque a cópia para o espelho recodifica imagens.

**O que faz:**
- **`sortear`:**
  - lê a publicação do `extrair` e confere os arquivos pelo manifesto dela;
  - usa o coletor 1.2.0 instalado como biblioteca, conferido pelo sha256, para ler o WARC e decodificar o HTML;
  - sorteia a amostra e grava a amostra sem texto e a página HTML, com texto, só no WSL (`staging/cd07b_vn6_v1_amostra/`).
- **Página:**
  - à esquerda, o texto extraído; à direita, a página original do WARC, sem scripts e com o endereço original como base;
  - alternativa: o texto visível da página original, ou o link para o site;
  - três perguntas por página: completo (sim, não, não é notícia), lixo (não, sim) e título certo (sim, não);
  - as respostas ficam no navegador e são baixadas num CSV com o sha256 da amostra.
- **`avaliar`:**
  - confere a amostra pelo manifesto e confere se as respostas são dela, sem itens faltando, repetidos ou sem resposta;
  - calcula a V-N6 na amostra principal e descreve os resultados por fonte e os extras;
  - grava em `staging/cd07b_vn6_v1/`; as observações ficam num arquivo à parte, só no WSL.

**Escolhas de implementação (refinamentos da F4a, comunicados):**
- **população:** páginas que ficam no corpus: HTML, sem erro de extração e com janela "dentro" ou "sem_data" pela data da própria página;
- **alocação:** 1 por fonte; as outras 34 por maiores restos (Hamilton), proporcionais ao tamanho da fonte na população, com empate desfeito pelo nome;
- **sorteio:** semente derivada do sha256 de "20261130:<fonte>", sobre as URLs ordenadas. A ordem de apresentação é sorteada (semente 20261130), sem agrupar por fonte e sem mostrar as marcas;
- **página "ok":** completo = sim e lixo = não. "Não é notícia" conta como não ok, o que é conservador. O título é só descritivo;
- **critério:** só na amostra principal: proporção ≥ 0,90 e Wilson inferior ≥ 0,80 [wilson1927; brown2001interval]. Também sai uma estimativa ponderada pelo volume das fontes, só descritiva;
- **extras:** as fontes com mais de 10% de páginas marcadas ganham 10 páginas a mais, num estrato à parte, fora do critério.

**Testes** (contêiner do Claude, Python 3.13.18):
- **self-test:** 39 verificações, num projeto sintético com 4 fontes, 123 páginas e WARC com e sem gzip. Cobrem Wilson (55 de 60 aprova, 54 de 60 reprova), alocação, exclusões, extras, sorteio determinístico, ordem sorteada, escape do texto na página, original sem scripts, D2, conferências de integridade e respostas inválidas;
- **mutações:** 16 erros postos de propósito, todos pegos;
- **página no Chrome sem interface:** sem erro de JavaScript; respostas guardadas depois de recarregar; CSV baixado com aspas e acentos. Uma falha foi achada e corrigida: as setas do teclado, com o foco num botão de opção, trocavam a resposta marcada. Agora elas só navegam;
- **ensaio do roteiro:** `instalar` (2 vezes), `sortear` com prévia e SIM, `sortear` de novo, `avaliar` sem CSV, página respondida no navegador, `avaliar` (57 de 60, aprovada), `avaliar` de novo (sem sobrescrita), resposta "nao" na confirmação, espelho sem texto e script do espelho alterado.

**Situação:** a extração terminou e a V-N7 foi aprovada (N8ba). `instalar` e `sortear` liberados.

## N8ba. Extração completa; V-N7 aprovada; regra própria para o mercadohoje; sem passada 3, por decisão do usuário (30/11/2026, 7h48 a 8h00)

**Execução:**
- `extrair --write` no WSL, das 7h48 às 7h54 (5,7 min, ou 344,6 s, com vários processos);
- publicado em `data/text_corpus/staging/cd07b_textos_v1/`:
  - manifesto `cd07b_textos_manifesto.json` (sha256 ad63edf8…);
  - textos em `cd07b_textos.parquet` (847f35fa…), só no WSL (D2);
- o manifesto guarda:
  - o script (b11ae1a5…, 1.2.0) e o plano (68981dd7…);
  - os diários das duas sessões (150731a3… e 27b7aa6d…);
  - o sha256 dos 26 WARCs;
  - as opções do trafilatura e do htmldate e os limites das marcas F4a;
- **ambiente:** Python 3.12.3, trafilatura 2.4.0, htmldate 1.11.0, lxml 6.1.3, pandas 3.0.5, pyarrow 25.0.1, charset-normalizer 3.5.3, courlan 1.5.0 e dateparser 1.5.1;
- **cópia das tabelas sem texto** no espelho (`registros/2026-11-30/cd07b_textos_v1/`), com o `SHA256SUMS_wsl.txt` gerado no WSL. Os 6 arquivos foram conferidos aqui e batem.

**Resultado:**
- **42.315 páginas extraídas** (todas as que deram ok na coleta);
- **tamanho do texto:** mediana de 2.446 caracteres; p10 de 1.307; p90 de 5.072;
- **origem da data de publicação** (ordem da seção 5 da proposta):
  - API do WordPress: 31.472 (74,4%);
  - JSON-LD do artigo: 10.811 (25,5%);
  - htmldate: 30 (29 do borainvestir);
  - JSON-LD de outro tipo: 2;
  - nenhuma página ficou sem data;
- **janela, pela data da própria página:**
  - dentro: 41.298;
  - depois: 1.017 (2,4%);
  - antes e sem data: nenhuma;
- **as 1.017 depois da janela** entraram pela F1a (`lastmod` "depois") e saem do corpus:
  - statusinvest 463, suno 209, clubefiinews 139, investidor10 121, borainvestir 43;
  - empiricus 17, nordinvestimentos 15, infomoney 7, monitordomercado 3;
- **corpus da fase 2:** 41.298 páginas.

**Marcas F4a:**
- **curto** (menos de 300 caracteres): 106 páginas. Daytradebrasil tem 96 (3,3%, abaixo do limite de 10%). As outras 10 são acionista 7, clicagoias 1, monitordomercado 1 e nordinvestimentos 1;
- **sem título, sem data e paywall:** nenhuma página;
- **trecho repetido:** só no mercadohoje. São 2 trechos distintos, cada um com 200 caracteres ou mais e presente em 20% ou mais das páginas. Aparecem em 254 das 305 páginas (83,3%). As outras 25 fontes não têm nenhum trecho repetido;
- **conflito de data entre a API e a página** (mais de 1 dia): 3 páginas, uma no exame, uma no moneytimes e uma na suno.

**Regra própria (F4a e E3b):**
- só o mercadohoje passa do limite de 10% de páginas marcadas (0,833);
- pela F4a, ele ganha regra própria de extração e mais 10 páginas na V-N6;
- todas as outras fontes ficam abaixo do limite; a maior fração é a do daytradebrasil (0,033).

**V-N7 aprovada:** os 6 itens chegaram a 100%:
- registro `response` no WARC: 42.315;
- URI do WARC igual à URL final: 42.315;
- sha256 do original igual ao do diário: 42.315;
- sha256 do texto reproduzido: 42.315;
- extração determinística na amostra: 50 de 50;
- páginas do plano com situação: 42.484.

**Decisão do usuário (L2, 7h55): sem passada 3.**
- **Motivo, nas palavras do usuário:** "já fizemos 2 testes e nao deu certo, e é uma quantidade muito pouca."
- A decisão cabe na F3a, que previa "até 2 sessões a mais".
- **Páginas afetadas:** as 5 ficam como **não recuperadas**, com HTTP 500 nas 2 sessões.
  - São 4 do exame (3 em `/revista-exame/` e 1 em `/invest/`) e 1 do investidor10.
  - As tentativas tiveram cerca de 21 h de intervalo: 13h02 a 13h56 UTC de 29/11 e 10h19 UTC de 30/11.
  - Na tabela `cd07b_situacao_urls.csv` da `cd07b_textos_v1`, elas aparecem como "pendente". Leia-se "não recuperada (L2)".
- **Efeito:** 5 de 42.484 páginas (0,012%).
- **Consequência:** a `cd07b_textos_v1` passa a ser a extração de referência. A `cd07b_textos_v2`, prevista na N8ay só para o caso de a passada 3 recuperar páginas, deixa de ser necessária por esse motivo.
- **Parecer do Claude:** de acordo, pelo efeito desprezível.

**Decisão de ordem (do Claude, comunicada):**
- a V-N6 roda já, sobre a `cd07b_textos_v1`, com as 10 páginas extras do mercadohoje;
- a regra própria do mercadohoje vem numa proposta depois da conferência, informada pelo que ela mostrar;
- pedido ao usuário, válido para todas as fontes e sem indicar qual fonte foi marcada: ao responder que há lixo, anotar na observação o que é.

**Limitações registradas (acréscimo):**
- 5 páginas não recuperadas por HTTP 500 persistente (4 do exame e 1 do investidor10);
- o texto do mercadohoje carrega 2 trechos repetidos em 83% das páginas, até que a regra própria seja aplicada.

**Situação:** `instalar` e `sortear` da V-N6 liberados às 8h00. A conferência tem 70 páginas (60 da amostra principal e 10 extras do mercadohoje) e leva cerca de 1h10.

## N8bb. V-N6 reprovada (30/11/2026, 8h00 a 10h12)

**Execução:** o usuário conferiu as 70 páginas na página HTML. O `avaliar` gravou o resultado em `data/text_corpus/staging/cd07b_vn6_v1`. As tabelas sem texto foram copiadas para `registros/2026-11-30/cd07b_vn6_v1/`; as observações ficam só no WSL.

**Resultado da amostra principal:**
- **51 de 60 páginas ok** (completas e sem lixo): 0,850, com Wilson de 95% de 0,739 a 0,919;
- **critério pré-registrado:** proporção ≥ 0,90 e Wilson inferior ≥ 0,80 [wilson1927; brown2001interval]. **V-N6 REPROVADA;**
- **estimativa ponderada pelo volume das fontes,** só descritiva: 0,879;
- **motivos:** 4 incompletas, 9 com lixo e 0 "não é notícia". O título estava errado em 9 páginas, o que é só descritivo.

**Por fonte:**
- as 9 páginas com falha estão em 5 fontes:
  - daytradebrasil: 0 de 4 ok, as 4 incompletas e com lixo;
  - investidor10: 0 de 2, com lixo;
  - capitalizo: 1 de 2, com lixo;
  - investnews: 0 de 1, com lixo e com o título errado;
  - orionresearch: 1 de 2, com lixo e 2 títulos errados;
- as outras 21 fontes tiveram 49 de 49 páginas ok;
- **mercadohoje,** a fonte marcada pela F4a com 2 trechos repetidos: 1 de 1 na principal e **10 de 10 nos extras**, sem nenhum lixo apontado.

**Leitura:** pela E3b ("regras por site entram só onde a V-N6 falhar") e pela F4a, as fontes com falha ganham regra própria de extração. Depois vêm uma nova extração (`cd07b_textos_v2`) e uma nova rodada da V-N6, com amostra nova.

**Em aberto:**
- a regra própria do mercadohoje, prevista pela marca automática, não foi confirmada pela conferência (11 de 11 ok);
- os detalhes das falhas estão nas observações do usuário, que ficam no WSL. Foram pedidos ao usuário, sem texto das notícias, para desenhar as regras.

**Observações do usuário** (10h18; só endereço e anotação, sem texto das notícias):
- **daytradebrasil:** nos 4 itens, o texto extraído é uma mensagem de erro de JavaScript ("Ocorreu um erro. Não é possível executar o JavaScript"), e não a notícia. A página guardada no WARC não traz o corpo da notícia. É um problema da coleta nesse site; a marca "curto" pegou 96 páginas;
- **capitalizo (1), investidor10 (2) e orionresearch (1):** propaganda dentro do texto extraído;
- **investnews (1):** lixo, sem anotação;
- **títulos (descritivo):** em vários sites, o título extraído é o do SEO (`og:title`) e não o que aparece na página. Às vezes o título verdadeiro vem na segunda linha do texto;
- **mercadohoje, item 005:** a página é de notícias de mercado, mas parece não falar de FII. É uma questão do vínculo (V-N2), não da extração.

**Próximo passo:** um diagnóstico sem texto das notícias, que mede por site quantas páginas têm a mensagem de erro e quais blocos de propaganda aparecem. Depois vem a proposta das regras por site (M1).

**Situação:** aguardando o diagnóstico.

## N8bc. Diagnóstico da V-N6 reprovada: revisões 1.0.0 e 1.1.0; proposta M1 (30/11/2026, 10h20 a 12h10)

**Diagnóstico 1.0.0** (`registros/2026-11-30/diag_vn6/`; `diag_cd07b_vn6_falhas.py`, sha256 c4b65ef1…):
- só lê o projeto e não imprime texto de notícia;
- confere o manifesto da extração e o sha256 do coletor 1.2.0;
- rodado pelo usuário às 10h30, com 3.015 páginas de 4 fontes analisadas no HTML.

**Resultados da 1.0.0:**
- **daytradebrasil:**
  - a mensagem "Ocorreu um erro. Não é possível executar o JavaScript." **não está no texto extraído** (0 de 2.882 páginas);
  - ela é a mensagem do player do YouTube embutido na página. A página da V-N6 mostra o original sem scripts (quadro *sandbox*), e o player mostra o erro;
  - **isso corrige a leitura registrada em N8bb:** o texto extraído não é a mensagem de erro, e o WARC guarda a página;
  - fica em aberto se o texto do artigo que não entrou no extraído (por exemplo, 1.654 contra 447 caracteres no item 018) é corpo da notícia ou comentário e chamadas. A fonte tem 96 páginas curtas (menos de 300 caracteres) e mediana de 879 caracteres;
- **orionresearch:**
  - no item 013, só 63,5% das palavras do extraído estão no artigo: cerca de 4.500 dos 6.157 caracteres vieram de fora dele;
  - o título extraído é igual ao H1 em só 60 de 967 páginas;
- **investnews:**
  - o bloco `div.floating-ad-container` (anúncio, mediana de 713 caracteres) entrou no texto extraído em 106 de 252 páginas;
  - o título extraído é igual ao H1 em 181 de 252;
- **investidor10:**
  - legendas de imagem (`figure`) entraram no texto em 124 de 977 páginas;
  - nos 2 itens com falha, 88% e 77% das palavras do extraído estão no artigo;
- **capitalizo:** o anúncio não foi localizado.

**Duas falhas de medida da 1.0.0:**
- o padrão de propaganda "widget" marcou o invólucro do conteúdo do Elementor, que guarda o artigo inteiro (capitalizo e orionresearch). Isso escondeu os blocos internos;
- o `text_content()` do lxml cola o fim de um parágrafo no início do seguinte. A cobertura medida fica um pouco menor do que a real, sem mudar a conclusão do orionresearch.

**Diagnóstico 1.1.0** (`registros/2026-11-30/diag_vn6_v110/`; sha256 daf1b64d…; self-test com 16 verificações):
- **correções:**
  - texto com espaço nas fronteiras de bloco;
  - o invólucro (elemento com 80% ou mais do texto do artigo) sai da busca de propaganda;
- **seções novas:**
  - linhas de molde no texto extraído, nas 26 fontes: linhas de 20 ou mais caracteres em 1% ou mais das páginas da fonte, e em 5 ou mais. São comparadas com a marca F4a, que usa 200 ou mais caracteres em 20%;
  - vídeo embutido no artigo, e o texto do artigo que ficou fora do extraído, por região;
  - origem do texto extraído (dentro ou fora do artigo, e de que regiões);
  - blocos de molde que entraram no extraído;
  - mapa das 9 páginas com falha;
  - título contra H1, `og:title` e `<title>`;
- só seletores, contagens e domínios de links. Nenhum texto de notícia;
- às 12h01, o usuário rodou a 1.0.0 de novo por engano (pasta antiga). O comando da 1.1.0 foi reenviado.

**Resultados da 1.1.0** (rodada às 12h03; 5.893 páginas de 5 fontes no HTML; saída em `registros/2026-11-30/diag_vn6_v110/diag_vn6_saida.txt`):
- **daytradebrasil:**
  - **vídeo no artigo em 2.206 de 2.882 páginas** (77%). Nos itens com falha, o texto extraído é todo o texto do artigo (2 a 4 parágrafos), e a notícia é o vídeo;
  - o que não entrou é barra lateral, "posts relacionados", metadados e título repetido;
  - lixo pequeno: autor, data e categoria em 520 páginas; o título de "relacionados" em 408; parágrafos repetidos em cerca de 110;
- **investidor10:**
  - janelas pop-up (cadastro e vendas) no texto em 947 de 977 páginas; menu em cerca de 650;
  - mediana de 20% do texto vinda de fora do artigo, com mais de 10% em 650 páginas;
  - lista de "outras notícias" repetida dentro do artigo;
- **orionresearch:**
  - pop-up e rodapé em 60 páginas. No item 013, cerca de 4.500 caracteres;
  - bloco promocional `orion-hub-link` em 329 páginas;
  - título extraído igual ao `og:title` em 965 e ao H1 em 60;
- **investnews:**
  - anúncio flutuante em 115 de 251 páginas;
  - biografia do autor (`author-description`, até ~600 caracteres) no texto;
  - título ≠ H1 em 71;
- **capitalizo:** blocos repetidos dentro do post (chamadas e assinatura, num bloco `col-lg`) em 786 de 815 páginas, com ~730 caracteres por página na mediana;
- **molde no texto extraído das 26 fontes:** linhas de 20 ou mais caracteres em 1% ou mais das páginas da fonte, e em 5 ou mais. Aparecem também em fontes que passaram na V-N6:
  - borainvestir 89% das páginas, forbes 99%, nordinvestimentos 97%, mercadohoje 94% (~575 caracteres), monitordomercado 70%;
  - infomoney 84%, com linhas curtas;
  - fundsexplorer, statusinvest e neofeed: 0.

**Proposta M1 escrita às 12h10** (`claude/proposta_cd07b_m1_regras_extracao_v1.md`; espelho `registros/2026-11-30/`). Decisões pedidas:
- **M1, regras nas 5 fontes:** recomendada a M1a. O HTML é recortado no conteúdo do artigo por seletor, os blocos listados são removidos, e a mesma trafilatura roda depois. Há travas para conteúdo ausente e para remoção grande;
- **M2, linhas de molde:** recomendada a M2a, remoção em todas as 26 fontes. É uma ampliação da E3b, pedida explicitamente;
- **M3, título:** recomendada a M3a, H1 único da página, com reserva para o título da trafilatura;
- **M4, vídeo e V-N6b:** recomendada a M4a. O vídeo fica e é marcado; "completo" passa a ser "todo o texto da página"; a V-N6b tem 60 páginas principais + 25 extras das 5 fontes + 10 das maiores remoções de molde;
- **conferências automáticas novas:**
  - V-E2a: fontes sem regra, v2 = v1 menos as linhas de molde;
  - V-E2b: re-extração sem regra = v1;
- **fundamento:**
  - Information Sciences: [alassi2013template];
  - Elsevier: [ferrara2014webextraction], [kushmerick2000wrapper];
  - outros: [baryossef2002template], [yi2003noise], [kohlschutter2010boilerplate], [bevendorff2023extraction];
  - preprints: nenhum;
- **bibliografia:** 5 entradas novas em `referencias_corpus_textual_p2.bib`, que passa de 95 para 100.

**Situação:** aguardando "ok" ou "aprovado" na proposta M1.

## N8bd. Proposta M1 aprovada; limpeza 1.0.0 e V-N6 1.1.0 entregues (30/11/2026, 12h39 a 13h05)

**Aprovação:** "ok para M1" às 12h39. Leitura adotada: a proposta M1 inteira, com as escolhas recomendadas M1a, M2a, M3a e M4a. A mensagem anterior chamava a proposta toda de "M1".

**Entrega** (`registros/2026-11-30/cd07b_m1_v100/`; `sha256sum -c` conferido no espelho às 13h05):
- `cd07b_limpar_textos.py` 1.0.0 (sha256 7512173a…, 1.161 linhas): lê a `cd07b_textos_v1` (conferida pelo manifesto) e o WARC, com o coletor 1.2.0 como biblioteca, e publica a `cd07b_textos_v2`;
- `cd07b_vn6.py` 1.1.0 (a6b048a2…, 951 linhas): a V-N6b;
- `rodar_cd07b_m1.sh` (5a71168b…), com os comandos:
  - `instalar`: guarda a V-N6 1.0.0 em `archive/CD07b_VN6_R100_20261130/`;
  - `limpar`: prévia com a barra, SIM e publicação;
  - `sortear`, `abrir` e `avaliar`;
- `INSTRUCOES_CD07b_M1.md`, `diff_vn6_100_110.txt` e `testes/`.

**O que a limpeza faz** (método da proposta, sem mudança):
- M1a nas 5 fontes, com as travas `regra_sem_conteudo` e `regra_remocao_grande`;
- M2a nas 26 fontes;
- M3a e M4a;
- **conferências automáticas** (nada é publicado se alguma falhar, nem a prévia segue para o SIM):
  - V-E2a: páginas sem regra aplicada, v2 igual à v1 menos o molde;
  - V-E2b: a re-extração da página inteira, nas 5 fontes, reproduz texto e título da v1.
- **Saídas:**
  - parquet com o texto v2 e o título da v1;
  - tabela sem texto com as colunas novas: marcas da regra, molde removido, `n_h1`, `titulo_h1_repetido`, `titulo_mudou`, `com_video` e os valores da v1;
  - resumo por fonte;
  - `cd07b_ve2.csv`;
  - situação das URLs e marcas por fonte recalculadas;
  - lista das linhas de molde com o texto (`cd07b_molde_linhas_COM_TEXTO.csv`, só no WSL, D2).

**Escolhas de implementação** (refinamentos comunicados na entrega):
- os seletores CSS são traduzidos para XPath no próprio script, sem o pacote cssselect. A classe casa como palavra do atributo, como no CSS: `.share` não pega `shareholder-info`;
- com mais de um conteúdo na página (fora os aninhados), vale o de mais texto, e a contagem fica registrada;
- **trava a mais:** se a trafilatura não devolver texto do recorte, fica o texto da v1 (marca `regra_extracao_vazia`);
- o molde é contado nas páginas do corpus e removido de todas as páginas da fonte. Nas 5 fontes, é contado no texto já recortado;
- **trava a mais no título:** um H1 que se repete como o molde (o nome do site) não vira título (marca `titulo_h1_repetido`);
- as marcas da F4a são recalculadas no texto v2 com as funções do coletor, e as da v1 ficam em colunas próprias;
- **conferências a mais na V-E2:**
  - página lida sem erro;
  - original do WARC igual ao da v1 (sha256);
  - extração determinística numa amostra de 50 (semente 20261139);
- **Ctrl+C:** vira interrupção (SIGTERM, código 130), sem publicação pela metade;
- **V-N6b:**
  - semente 20261141, fixada antes do sorteio;
  - mesmo algoritmo de alocação e sorteio da 1.0.0;
  - os extras da regra saem do gerador da fonte, depois da principal;
  - extras do molde: nas 10 fontes com mais caracteres removidos (na população, fora das páginas já sorteadas), a página com mais remoção, sem sorteio;
  - fonte da regra com mais de 1 não ok em 5 volta como decisão;
  - página do molde não ok também volta como decisão (descritivo);
  - "não é notícia" deixou de incluir "vídeo sem texto" (M4a).

**Testes** (no contêiner do Claude, com Python 3.13.18, trafilatura 2.4.0, lxml 6.1.3, pandas 3.0.5 e pyarrow 26.0.1; a trafilatura e o htmldate entraram só no ambiente de teste do Claude, sem tocar no `.venv_gilberto`):
- **self-test da limpeza, 86 verificações.** A v1 sintética é feita pelo próprio `extrair_pagina` do coletor 1.2.0, com páginas sintéticas das 5 fontes e de 2 outras. Cobre:
  - regra, remoção e as três travas;
  - dois conteúdos;
  - vídeo dentro e fora do recorte;
  - H1 único, dois, nenhum e repetido;
  - molde: limite de 5, linha abaixo do limite, linha só fora da janela e marca F4a recalculada;
  - V-E2a e V-E2b reprovadas sem publicar;
  - original adulterado, v1 alterada, coletor com outro sha256, D2, determinismo e sem sobrescrita;
- self-test da V-N6b: 47 verificações;
- mutações: 21 de 21 pegas na limpeza e 11 de 11 na V-N6b;
- **ensaio do roteiro, 21 de 21.** Cobre:
  - instalação, com a guarda da 1.0.0;
  - prévia sem SIM e publicação;
  - espelho sem texto;
  - sorteio e avaliação;
  - SIGTERM no meio da gravação e Ctrl+C no roteiro;
  - V-E2 reprovada.

**Tempo esperado no WSL:** cada passada lê as cerca de 42 mil páginas do WARC e roda a trafilatura duas vezes nas cerca de 6 mil páginas das 5 fontes. Isso vale para a prévia e de novo para a gravação. A estimativa é de 5 a 15 min por passada com 6 processos, mais se o CD04 estiver rodando ao mesmo tempo.

**Situação:** aguardando `instalar` e `limpar` no WSL.

## N8be. Limpeza 1.0.0 publicada; defeito da M1a no investidor10; diagnóstico; proposta da 1.0.1; conferência às cegas (30/11/2026, 13h10 a 14h15)

**Instalação e limpeza no WSL** (log colado pelo usuário às 13h40):
- `instalar`: self-tests aprovados nas cópias do espelho e nas instaladas (limpeza com 86 verificações; V-N6b com 47); V-N6 1.0.0 guardada em `archive/CD07b_VN6_R100_20261130/`;
- `limpar`, prévia (6 processos, 3,3 min, 42.315 páginas, 6.014 das 5 fontes com regra): **V-E2 aprovada** em todos os itens (V-E2a 36.447 de 36.447; V-E2b texto e título 6.014 de 6.014; original igual ao WARC e leitura sem erro 42.315 de 42.315; determinismo 50 de 50);
- **totais:**
  - regra aplicada em 5.868 páginas;
  - travas: sem conteúdo 8, remoção grande 297, extração vazia 138;
  - molde removido em 12.929 páginas (4.864.766 caracteres);
  - títulos trocados 14.108; com vídeo 6.706;
  - curtas 106 → 780; vazias na v2: 102;
  - **marca F4a 254 → 0** (os trechos repetidos do mercadohoje saíram como molde);
- o usuário digitou SIM e a `cd07b_textos_v2` foi publicada em `data/text_corpus/staging/cd07b_textos_v2`, com as tabelas sem texto no espelho (`registros/2026-11-30/cd07b_textos_v2/`).

**Leitura da tabela sem texto pelo Claude (13h40):**
- as 102 páginas vazias são 19 do acionista (relatórios em PDF cuja página só tinha 2 linhas de molde, 339 caracteres) e 83 do investidor10;
- páginas do corpus com texto v2 abaixo de 20% do v1: investidor10 166 de 977 (17%); daytradebrasil 219 de 2.882;
- **recomendação do Claude:** não rodar o `sortear`, porque a V-N6b, com 6 a 8 páginas por fonte com regra, teria de 23% a 33% de chance de não pegar um defeito de 17%. Diagnóstico só de leitura proposto e aprovado ("ok" às 13h46).

**Diagnóstico `cd07b_diag_m1a.py` 1.0.0** (`registros/2026-11-30/cd07b_diag_m1a_v100/`; sha256 dfc82041…; testes 13 de 13 num projeto sintético):
- **método:** em cada fonte com regra, até 8 páginas "ruins" (v2 < 20% da v1) e 8 "boas" (≥ 60%), do corpus, semente 20261142. Para cada página:
  - re-extrai a página inteira e o recorte;
  - localiza no HTML cada linha da v1 (o menor elemento que a contém) e diz se ela ficou fora do recorte, saiu com os blocos removidos, foi mantida ou foi perdida pela trafilatura no recorte;
  - mede a **cobertura** (caracteres das linhas da v1 de dentro do recorte que a trafilatura manteve) em 5 extrações: a da v2, `favor_recall`, recorte em `<article>`, poda (ancestrais sem irmãos) e texto bruto;
- **D2:** o relatório só tem URLs, tags, classes e números. Uma trava barra a gravação se 6 palavras seguidas de qualquer linha das páginas aparecerem nele. O teste com vazamento parcial de texto, feito de propósito, mostrou que a primeira versão da trava (que só procurava a linha inteira) não pegava trechos. Foi corrigida antes da entrega;
- rodado pelo usuário às 13h55 (relatório `diag_m1a_20261130_135528.txt`, 66 páginas, nenhuma com erro).

**Resultados:**
- **investidor10:** em 4 das 8 ruins, a trafilatura no recorte perde o corpo da notícia (`div.news-body > div.news-body--content`, feito de `div` aninhados, sem `p`), com cobertura de 0%, 0%, 34% e 48%. A página inteira (v1) tinha esse texto. Nessas páginas, `favor_recall` recupera de 79% a 100% e o texto bruto 100%. Nas outras 4 ruins, a cobertura é de 80% a 96%; a queda vem do lixo fora do recorte (pop-ups) e de cerca de 900 caracteres de molde. Nas 8 boas, a cobertura é de 84% a 100%; perdem-se o subtítulo, a linha de autor e data e a legenda;
- **daytradebrasil:** cobertura de 100% nas 16. Das 219 ruins, 102 são páginas-modelo "analise-de-acoes-opcoes-fundamentos-fundos-imob-NN", com o mesmo texto, removidas como molde (não são notícia). As outras 117 (74 com vídeo) têm de 17 a 134 caracteres em `div.entry-content`; o resto da v1 era a área de título, autor e data, que a M1a tira de propósito;
- **orionresearch** (17 ruins) e **investnews** (2): limpeza certa. A v1 tinha cerca de 4.300 caracteres de formulário e chamada fora do artigo, ou era quase toda rodapé;
- **capitalizo:** nenhuma ruim.

**Correção registrada:** às 13h40, o Claude tinha apontado o daytradebrasil como defeituoso pela razão v2/v1. O diagnóstico mostrou que a razão confundiu limpeza correta com perda.

**Proposta da limpeza 1.0.1** (`claude/proposta_cd07b_limpeza_101_v1.md`, 14h00; espelho `registros/2026-11-30/`):
- **R1a (recomendada):** trava de cobertura nas 5 fontes. Com menos de 80% de cobertura, a regra não vale na página: fica o texto da v1 (página inteira), depois o molde, com a marca `regra_cobertura_baixa`;
- R1b: `favor_recall` só no investidor10; R1c: texto bruto do corpo, sem trafilatura;
- **V-E2c:** cobertura ≥ 80% onde a regra ficou, e a trava em no máximo 1/3 das páginas com regra de cada fonte;
- saída `cd07b_textos_v3`; a V-N6b sorteia da v3;
- **fundamento:** Information Sciences: nada específico; Elsevier: [ferrara2014webextraction]; outros: [bevendorff2023extraction], [barbaresi2021trafilatura]; preprints: nenhum.

**Conferência humana às cegas, pedida pelo usuário às 14h05** ("Eu gostaria de avaliar essas paginas ruins, pelo menos algumas delas, para verificar se nos estamos em concordancia"):
- **parecer do Claude:** vale a pena. O Claude não lê o texto (D2), e a conferência testa o limiar de 80% antes da implementação;
- **desenho:**
  - 30 páginas do diagnóstico, em ordem sorteada (semente 20261143), sem mostrar o grupo: 16 do investidor10 (8 ruins e 8 boas), 8 do daytradebrasil, 4 da orionresearch e 2 da investnews;
  - v1 e v2 lado a lado, com as linhas que saíram e as que entraram marcadas;
  - um rótulo por página: A (a v2 tem toda a notícia; saiu só lixo), B (perdeu parte da notícia), C (perdeu quase toda), D (não é notícia);
- **previsão do Claude pré-registrada às 14h08** (`previsoes_claude.csv`, sha256 954889be7de65d61a052c816aa1e88958eebc76e065b2cc80e5dc58a9746ff59), antes de o usuário ver as páginas: A 11, B 5, C 4, D 10;
- `cd07b_ver_ruins.py` 1.0.0 (`registros/2026-11-30/cd07b_ver_ruins_v100/`, sha256 02d7402d…): a página fica só no WSL (`logs/cd07b_ver_ruins/`); o `comparar` mede a concordância e o kappa de Cohen [cohen1960] e mostra o que a trava de 80% faria com os rótulos do usuário.

**Situação:** aguardando a conferência do usuário. A 1.0.1 fica parada até o resultado e o "ok".

## N8bf. Conferência humana; proposta 1.0.1 versão 2 aprovada; limpeza 1.0.1 e V-N6 1.1.1 entregues (30/11/2026, 14h08 a 15h00)

**Rodada às cegas** (resultado colado pelo usuário às 14h21; `cd07b_ver_ruins_v100/ver_ruins_resultado_20261130_142109.*`, sem texto):
- 30 de 30 rotulados; 17 iguais à previsão pré-registrada (0,57); kappa de Cohen 0,36 [cohen1960];
- matriz (usuário × Claude): A: 9, 4, 0, 1; B: 2, 0, 1, 0; C: 0, 1, 0, 1; D: 0, 0, 3, 8;
- **esclarecimento do usuário** (perguntas às 14h25, sem ver o texto de novo): nos itens 2, 18 e 24 (investidor10, v2 vazia), a v1 tinha a notícia. O rótulo D ("só lixo") foi lido como "a v2 é só lixo". Com o rótulo C nesses três, ficam **20 de 30 (0,67) e kappa 0,53**. Os dois resultados ficam registrados, e a ambiguidade do D é uma limitação do instrumento;
- **trava de 80% (versão 1):** pega 4 páginas do investidor10, todas com notícia perdida segundo o usuário (3 C e 1 B), e nenhuma das 13 páginas A. Deixa escapar o item 5 (C), com cobertura de 80%;
- **previsões erradas do Claude sem efeito na trava:** 3 páginas boas do investidor10 que perderam só subtítulo, autor e legenda (Claude B, usuário A), e o item 10 do investnews (Claude D, usuário A);
- **outras respostas às perguntas:** nos itens 19 e 23 (orionresearch), o que faltou "é texto próprio da nota"; no item 1 (daytradebrasil), o que faltou "é a descrição do vídeo".

**Segunda olhada** (`cd07b_ver_ruins.py` 1.1.0, comando `motivos`; `registros/2026-11-30/cd07b_ver_ruins_v110/`, sha256 1c0c76b6…; 8 páginas; cada linha da v1 que não está na v2 colorida pelo motivo: molde, fora do recorte, blocos removidos ou perdida pela trafilatura):
- caracteres por motivo (resumo sem texto): itens 2 e 16 do investidor10 com 1.117 e 1.995 caracteres perdidos pela trafilatura no recorte; item 5 com 707; orionresearch com 720 (itens 19 e 23) ou 187 (15 e 28) de molde e cerca de 4.700 fora do recorte; item 1 do daytradebrasil com 585 fora do recorte;
- **marcação do usuário** (14h39): no investidor10, a notícia que faltou está nas linhas perdidas pela trafilatura (itens 2 e 16). No item 5, "não faltou notícia". Nas 4 notas do IRDM11, a notícia que faltou está nas linhas de molde. O item 1 ficou sem marca;
- **comentário do usuário:** "Aparentemente várias das notícias faltaram partes que indicam algum relatório, porque vi que contém descrição de páginas";
- **divergências registradas:**
  - item 5: C na rodada às cegas, "não faltou notícia" na segunda olhada;
  - itens 15 e 28 do orionresearch: A às cegas, perda no molde com as cores;
- **leitura:**
  - a perda do investidor10 é da trafilatura no recorte;
  - a M2a também tira texto repetido dentro da série de um mesmo fundo (as 12 notas do IRDM11), o que não é molde do site;
  - o daytradebrasil perde a descrição de parte dos vídeos.

**Proposta da limpeza 1.0.1, versão 2** (`claude/proposta_cd07b_limpeza_101_v2.md`, cerca de 14h40):
- **R1a′:** a trava com a cobertura medida sem as linhas de molde. As linhas de molde dentro do recorte contavam como mantidas; no item 5, a cobertura cai de 80% para cerca de 46%;
- **R2a:** uma linha repetida não é molde quando todas as páginas do corpus em que aparece têm um único código de FII, o mesmo em todas. O fundamento é a definição de molde como o que se repete entre as páginas do site, enquanto o conteúdo principal varia [baryossef2002template; yi2003noise; alassi2013template]. Não foi achado artigo específico sobre texto repetido dentro de séries; é uma decisão de desenho;
- **R3a:** a descrição de vídeo do daytradebrasil fora do recorte fica como limitação, medida pela V-N6b;
- **alternativas recusadas:** R1a (medida com molde), R1b (`favor_recall`), R1c (texto bruto), R2b (mínimo de 20 páginas), R2c (sem mudança), R3b (v1 quando o recorte é curto);
- **aprovação:** "ok" às 14h44, com R1a′, R2a e R3a.

**Entrega** (`registros/2026-11-30/cd07b_m1_v101/`; `sha256sum -c` conferido no espelho às 15h00):
- `cd07b_limpar_textos.py` 1.0.1 (sha256 99516bcf…, 1.383 linhas): saída `staging/cd07b_textos_v3`;
- `cd07b_vn6.py` 1.1.1 (21b8c75d…): só o caminho, para a v3;
- `rodar_cd07b_m1.sh` (d934a607…): guarda a limpeza 1.0.0 em `archive/CD07b_LIMPEZA_R100_20261130/` e a V-N6 1.1.0 em `archive/CD07b_VN6_R110_20261130/`;
- `INSTRUCOES_CD07b_M1_101.md`, os diffs e `testes/`.

**Escolhas de implementação** (comunicadas na entrega):
- **trava:**
  - o molde usado na cobertura é o provisório, contado como na 1.0.0;
  - depois da trava, o molde é contado de novo com os textos finais;
  - os resultados originais dos processos ficam intactos, para a conferência de determinismo;
- **código de FII:** expressão `[a-z]{4}1[1-4]` com fronteiras, no endereço e no título da v1;
- **V-E2c,** sem a qual nada é publicado:
  - cobertura de 80% ou mais onde a regra ficou;
  - trava em no máximo 1/3 das páginas com regra de cada fonte;
  - conferência independente de que cada linha protegida está só em páginas de um mesmo FII e no limite do molde;
- **D2:** a lista das linhas protegidas, com texto, fica só no WSL (`cd07b_molde_protegidas_COM_TEXTO.csv`).

**Testes** (contêiner do Claude, agora com 2 núcleos):
- **self-test da limpeza, 105 verificações.** Cobre:
  - a trava com e sem molde;
  - a V-E2c aprovada e reprovada;
  - uma série sintética do ABCD11 (protegida) e três linhas que continuam molde: dois FIIs na mesma página, página sem código e notas de dois fundos;
  - a conferência independente das protegidas;
- self-test da V-N6b: 47 verificações;
- **mutações: 33 de 33 pegas** (21 da 1.0.0 e 12 novas). Uma escapou na primeira rodada: "V-E2c das protegidas sempre aprovada". Foram acrescentados testes da conferência com casos que devem reprovar;
- **ensaio do roteiro: 22 de 22.** O teste do Ctrl+C falhou duas vezes por corrida de tempo: a prévia do projeto pequeno acabava antes do sinal. Foi refeito com um projeto maior e o sinal enviado quando o processo da limpeza já está rodando.

**Situação:** aguardando `instalar` e `limpar` da 1.0.1 no WSL. O usuário vai mandar a tela antes do `sortear`.

## N8bg. Limpeza 1.0.1 instalada; `cd07b_textos_v3` publicada; conferência da tabela sem texto (30/11/2026, 15h01 a 15h55)

**Instalação e limpeza no WSL** (tela colada pelo usuário às 15h51; log `limpar_20261130_150152.txt`):
- `instalar`: self-tests aprovados nas cópias do espelho e nas instaladas (limpeza com 105 verificações; V-N6b com 47); limpeza 1.0.0 guardada em `archive/CD07b_LIMPEZA_R100_20261130/` e V-N6 1.1.0 em `archive/CD07b_VN6_R110_20261130/`;
- `limpar`, prévia (6 processos, 3,6 min): **V-E2 aprovada** em todos os itens:
  - leitura sem erro e original igual ao WARC: 42.315 de 42.315;
  - V-E2a: 36.700 de 36.700; V-E2b, texto e título: 6.014 de 6.014; determinismo: 50 de 50;
  - **V-E2c:** cobertura ≥ 0,80 onde a regra ficou, 5.282 de 5.282; trava até 1/3 por fonte, 5 de 5 (capitalizo 0 de 815, daytradebrasil 0 de 2.882, investidor10 220 de 1.098, investnews 33 de 252, orionresearch 0 de 967); linhas protegidas só de um FII, 2 de 2;
- o usuário digitou SIM; gravação em 3,6 min; publicada em `data/text_corpus/staging/cd07b_textos_v3`. As tabelas sem texto foram para `registros/2026-11-30/cd07b_textos_v3/`, e o `sha256sum -c` deu OK nos 8 arquivos copiados (os 3 com texto ficam só no WSL, D2).

**Totais:**
- regra aplicada em 5.615 páginas (5.868 da 1.0.0 menos as 253 da trava);
- **trava de cobertura (`regra_cobertura_baixa`): 253** (investidor10 220, investnews 33);
- molde removido em 12.979 páginas, 4.977.961 caracteres (1.0.0: 12.929 e 4.864.766). O aumento vem das páginas travadas, cujo texto da v1 tem mais linhas de molde;
- **linhas protegidas (R2a):** 2 linhas distintas, em 12 páginas, 6.396 caracteres, todas do orionresearch e do IRDM11;
- curtas 106 → 650 (v2: 780); **vazias 19** (v2: 102), todas do acionista (relatórios em PDF); marca F4a 254 → 0.

**Conferência do Claude** (só a tabela sem texto da v3 e da v2, lida por um script no VM; nenhum texto de notícia):
- **fora das 5 fontes com regra, 0 de 36.301 páginas mudaram** entre a v2 e a v3 (sha256 do texto). A 1.0.1 não mexeu no que não devia;
- **no corpus (41.298 páginas):**
  - investidor10: trava em 173 de 977; páginas com v3 abaixo de 20% da v1, 21 (v2: 166); vazias 0 (v2: 71); mediana v3/v1 de 0,66 (v2: 0,40);
  - nas 220 páginas travadas do investidor10, a cobertura tem mediana 0,0, terceiro quartil 0,36 e máximo 0,796: na maioria, o recorte perdia todo o corpo da notícia;
  - investnews: trava em 33; cobertura nas travadas de 0 a 0,75, mediana 0,51;
  - capitalizo e daytradebrasil: nenhuma mudança; orionresearch: 12 páginas mudaram, as das linhas protegidas;
- **cobertura indefinida em 333 páginas com regra** (332 do daytradebrasil e 1 do investnews): nenhuma linha da v1 com 20 caracteres ou mais fica dentro do recorte, e a trava não age.
  - No daytradebrasil, são 238 com vídeo e 63 páginas-modelo; a mediana vai de 635 caracteres na v1 para 114 na v3.
  - É o caso da R3a (o texto fora do recorte, como a descrição do vídeo), aprovado como limitação e medido pela V-N6b.
  - A V-E2c conta 5.282 = 5.615 − 333. Esse comportamento não estava escrito na proposta nem na entrega e fica registrado aqui.
- **os itens da conferência às cegas na v3:**
  - investidor10 com notícia perdida segundo o usuário (itens 2, 16, 18 e 24): os 4 travados, com cobertura 0;
  - item 5 (C às cegas; "não faltou notícia" na segunda olhada): travado (0,46);
  - item 7 (A): travado, com cobertura de 0,794, logo abaixo do limiar. A página volta ao texto da v1 sem o molde, com razão v3/v1 de 0,69, parecida com a das páginas boas (0,62 a 0,81). O custo é lixo que não é molde, e não notícia perdida;
  - as outras 10 páginas A do investidor10: nenhuma travada;
  - orionresearch, IRDM11: os itens 19 e 23 ganharam 2 linhas protegidas cada (533 caracteres). Nos itens 15, 19, 23 e 28 continua saindo uma linha de 187 caracteres, que não foi protegida porque aparece também em páginas de outro FII ou sem código. Pela regra aprovada, é molde; na segunda olhada, o usuário tinha marcado a perda nas linhas de molde dessas notas. Fica como divergência e limitação (187 caracteres por nota).

**Leitura:** a v3 está de acordo com o desenho aprovado (R1a′, R2a e R3a). A perda do investidor10 foi corrigida, e a trava errou para o lado conservador (lixo, não notícia).

**Próximo passo:** `sortear` da V-N6b sobre a v3 (95 páginas, cerca de 2 h), depois `avaliar`. O CD04 2.1.1 (Parte 7) pode rodar, porque o `limpar` terminou.

**Situação:** `sortear` liberado às 15h55.
