# Registro metodológico para o artigo — Parte 8: fase 2 da CD07b, coleta e extração do texto das notícias (desde 30/11/2026)

- **Atualizado em:** 30/11/2026, 8h00 (N8ba: extração completa, V-N7 aprovada, regra própria para o mercadohoje e decisão L2 do usuário, sem passada 3; N8az: script da V-N6 entregue; N8ay: L1a aprovada, passada 2 e prévia do `extrair`; N8ax: fim da passada 1 da coleta da fase 2 e decisão L1 pedida).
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
