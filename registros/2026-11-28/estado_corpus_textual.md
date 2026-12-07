# Estado do corpus textual (scripts 24–27) — atualizado em 29/11/2026

Registros completos, no projeto WSL:
- `documentacao/DIARIO_TECNICO_DOUTORADO_GILBERTO_2026-11-15.md` (frente de notícias: CD07, CD07a e mensagem ao orientador)
- `documentacao/DIARIO_TECNICO_DOUTORADO_GILBERTO_2026-11-14.md` (inclui o CD06)
- `documentacao/DIARIO_TECNICO_DOUTORADO_GILBERTO_2026-11-13.md`
- `documentacao/DIARIO_TECNICO_DOUTORADO_GILBERTO_2026-11-12.md`
- `documentacao/DIARIO_TECNICO_DOUTORADO_GILBERTO_2026-11-11_v2.md`

**Registro para o artigo:** a pedido do usuário (13/11), tudo o que é feito e todas as referências ficam guardados para a escrita do artigo:
- `claude/registro_metodologico_artigo.md`: Parte 1, FNET (CD01–CD06). Métodos, números, desvios e limitações, etapa por etapa;
- `claude/registro_metodologico_artigo_p2_noticias.md`: Parte 2, notícias e opiniões (desde 15/11): CD07, sondagem CD07a, índice de mercado, APIs pagas e as pendências da frente de notícias (N9). O registro foi dividido porque a Parte 1 ficou grande demais para uma leitura inteira. **Pendência:** acrescentar na Parte 1 a linha que aponta para as Partes 2 e 3, na próxima vez que ela for atualizada (retomada do CD06);
- `claude/registro_metodologico_artigo_p3_cd07b.md`: Parte 3, coleta nos portais (CD07b, seções N8h a N8m). Separada da Parte 2 em 26/11, pelo mesmo motivo de tamanho, com a numeração mantida. Usa a bibliografia da Parte 2;
- `claude/registro_metodologico_artigo_p4_cd07b_a.md`: Parte 4, ampliação da lista de portais candidatos (CD07b-A, seções N8n a N8z, desde 27/11). Separada da Parte 3 em 27/11, pelo mesmo motivo; as fases 2 e 3 da coleta voltam à Parte 3;
- `claude/registro_metodologico_artigo_p5_cd07b_a_diag.md`: Parte 5, diagnóstico r4 e lista final da CD07b-A (seções N8aa em diante, desde 27/11; N8af: E1, lista v1 e proposta 1.1.0 do coletor; N8ag: revisão 1.1.0 entregue; até N8aj). Desde 28/11, 12h05, a **Parte 6** (`claude/registro_metodologico_artigo_p6_cd07b_a_lista_v1_1.md`, N8ak em diante): rodada única da D1a, lista v1.1 e coleta das fontes novas. Separada da Parte 4 em 27/11, às 23h05, pelo mesmo motivo;
- bibliografia consolidada em dois arquivos desde 15/11, com 176 entradas e chaves únicas entre eles: `claude/referencias_corpus_textual.bib` (Parte 1, FNET, 81 entradas) e `claude/referencias_corpus_textual_p2.bib` (Partes 2 a 6, notícias e índice de mercado, 95 entradas; de 27 a 29/11 entraram as da proposta CD07b-A, da moldura M3, do diagnóstico r4, incluídas as RFC 3987 e 3490 da revisão 1.0.4, as da lista provisória (Schonfeld e Shivakumar 2009, Cochrane Handbook 5.1 e MECIR), a da revisão 1.1.0 do coletor (Nosek et al. 2018) e as da proposta da revisão 1.2.0 (Cho et al. 1998, Olston e Najork 2010 e o protocolo do sitemaps.org)). Em LaTeX: `\bibliography{referencias_corpus_textual,referencias_corpus_textual_p2}`.

Os documentos estão neste Projeto e também em `documentacao/` no WSL. **Atualizar a cada etapa.**

**FRASES DE RETOMADA (definidas em 15/11):**
- **"Retomar CD06: calibração do padrão-ouro"** → voltar à fase de anotação do CD06, a partir do ponto de retomada abaixo.
- **"O orientador respondeu"** → usada em 19/11 (resposta registrada na seção N8g do registro P2).
- **"Reunião com o orientador"** → registrar as decisões da reunião de 19/11 e, conforme elas, redigir a proposta seguinte (auditoria das bases do orientador, piloto de APIs pagas ou CD08). Nada é implementado sem "aprovado" ou "ok".
- Em 15/11 o usuário abriu em paralelo a **fase de notícias e opiniões** (nova frente, com proposta própria), enquanto o colega rotula a calibração.
- **Decisão do usuário (20/11, 16h38):**
  - a frente do FNET (escala para os 346 e calibração do CD06) fica **pausada** e será integrada depois;
  - o **foco agora são as notícias** (CD07b);
  - a data da qualificação ainda não existe: o orientador só vai marcá-la depois que o dataset estiver pronto;
  - **fluxo final combinado:** todas as fontes num corpus único (CD02), depois vínculo (25), frases e sentimento por PLN (26) e integração ao painel (27);
  - **fontes (16h42):** FNET, portais e datasets prontos. As "bases do orientador" eram os links dele.
- **CD07b v2 APROVADA (20/11, 16h45, "aprovado").** A revisão 1.0.0 faz só a fase 1 (índice de manchetes):
  - **arquivos:** `registros/2026-11-20/cd07b_v1/cd07b_coletar_portais.py` (sha256 170f3c28…) e `cd07b_fontes.yaml` (sha256 3de5a8e2…, contato vazio);
  - **testes:** self-test com 72 verificações, aprovado no container e na VM;
  - **próximo passo (usuário):**
    1. instalar no WSL, com self-test;
    2. preencher `contato` na configuração com o e-mail escolhido;
    3. rodar a prévia (`indexar`, sem `--write`) e mandar o log `registros/2026-11-20/cd07b_previa_20261120.log`;
  - **depois:** `--write`, portão G1 e revisão 1.1.0 (fases 2 e 3). Detalhes na seção N8i do registro P3.
- **CD07b em 26/11 (seção N8j do registro P3):**
  - 1.0.0 instalada no WSL: self-test com 74 verificações; contato preenchido com o e-mail institucional de discente da UFG;
  - **caminho do espelho no WSL:** `/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/` (com espaço; sempre entre aspas);
  - prévia feita (`registros/2026-11-20/cd07b_previa_20261126.log`) e dois diagnósticos (`registros/2026-11-26/diag_cd07b*/`). Problemas: barra lateral e menu entrando nas listagens (Suno e Money Times), InfoMoney sem histórico em HTML, Money Times sem sitemap. A API do WordPress responde nos três portais (4.780, 3.194 e 4.065 posts com tag de FII);
  - **`--write` não foi rodado;**
  - **proposta da revisão 1.0.1** escrita: `claude/proposta_cd07b_rev101_v1.md` (espelho `registros/2026-11-26/`). **Aprovada ("ok", 18h41): F1a (API + HTML de conferência) e F2a (sitemaps mensais do InfoMoney só na janela);**
  - **revisão 1.0.1 implementada** (seção N8k do registro P3): `registros/2026-11-26/cd07b_v101/cd07b_coletar_portais.py` (sha256 ac9d05b6…) e `cd07b_fontes.yaml` versão 2 (sha256 fd4e4c97…, contato vazio). Self-test com 107 verificações no container e na VM; conferida com as páginas reais dos diagnósticos;
  - **1.0.1 instalada e fase 1 executada em 26/11** (seção N8l do registro P3): self-test com 109 verificações; `--write` em 0,87 h, sem paradas; publicado em `registry/cd07b_indice_v1` (manifesto sha256 59b8e0da…; cópia conferida no espelho em `registros/2026-11-26/cd07b_indice_v1/`);
  - **índice:** 14.198 URLs (Suno 6.673; InfoMoney 3.460; Money Times 4.065); 6.295 ligadas a FII; todas as V-N9 aprovadas (Money Times sem dados de data na listagem);
  - **portão G1:** 260 de 346 FIIs com notícia, mediana 3; meta de 200 em 12 de 346; V-N1 4,6% (sinal por fundo não viável, vale o setorial); cobertura setorial de cerca de 99% das semanas desde 2019; fase 2 estimada em 13.555 páginas, cerca de 9 h;
  - **decisão de 26/11, 21h50** (seção N8m do registro P3): o usuário quer **ampliar a lista de portais candidatos** por procedimento documentado (descoberta com consultas fixas, critérios de inclusão fixados antes, diagnóstico de todos). É direção, não aprovação. O diagnóstico r3 (`registros/2026-11-26/diag_candidatos_cd07b.py`, sha256 addf07d6…) fica suspenso e ainda não rodou;
  - **27/11: proposta CD07b-A escrita** (seção N8n do registro P4): `claude/proposta_cd07b_a_ampliacao_candidatos_v1.md` (espelho `registros/2026-11-27/`). Quatro molduras de identificação (Common Crawl, buscador com 36 consultas fixas, literatura e datasets, tabela da CD07a), critérios C1 a C8 pré-registrados, diagnóstico r4 (substitui o r3) e validações V-A1 a V-A3. **Decisões pedidas:** A1 (recomendada A1c), A2 (A2b, 100 itens), A3 (A3a) e A4 (A4a);
  - **27/11, 14h41** (seção N8o do registro P4): o usuário concordou com as recomendações ("concordo" não aprova) e pediu que bibliotecas novas entrem no `.venv_gilberto`, sem ambiente separado (vale para o DuckDB e, depois, para trafilatura e htmldate). **Proposta v1.1** (`claude/proposta_cd07b_a_ampliacao_candidatos_v1_1.md`): instalação com versão e hash fixos, lock próprio, `pip freeze` antes e depois, `pip check` e self-test da CD07b. **Aprovada ("ok", 14h43; seção N8p): A1c, A2b, A3a e A4a;**
  - **27/11, execução (seção N8q do registro P4):** molduras M2 (36 consultas, 629 resultados, 164 hosts), M3 (12 hosts) e M4 (7 hosts) prontas; script da M1 `cd07b_descobrir_cc.py` 1.0.0 (sha256 e53eb475…) com self-test (57 verificações com CD01 sintético) e instruções de instalação do DuckDB 1.5.6. Tudo em `registros/2026-11-27/cd07b_A_molduras/`, com `SHA256SUMS`. DuckDB 1.5.6 instalado no `.venv_gilberto` (só ele entrou; `pip check` ok; self-tests 109 e 57). **M1 executada** (N8r e N8s, registro P4): 14 coletas, 12,6 GB, 36.755 URLs de 5.572 hosts, 238 acima do corte; publicada em `registry/cd07b_m1_cc_v1` (manifesto 678725f3…; cópia conferida no espelho). **Triagem feita** (N8s, registro P4; `registros/2026-11-27/cd07b_A_triagem/`): união de 388 hosts; 268 excluídos (236 C1, 32 C4; muito ruído de 'ifix' em 'crucifixo' e 'fii-' em 'efii'); 3 já fontes; 117 ao diagnóstico r4. V-A1 e V-A2 aprovadas. **V-A3 aprovada** (N8t, registro P4): "Concordo com todas" (17h14), 0 discordâncias em 20; a amostra não teve nenhuma das 32 exclusões por C4 (limitação registrada). Resposta em `registros/2026-11-27/cd07b_A_va3/`. **Script do diagnóstico r4 entregue** (N8u, registro P4): `diag_candidatos_cd07b_r4.py` 1.0.0 (sha256 34666047…), importa o coletor da CD07b 1.0.1 com sha256 conferido, sem pacote novo; self-test com 83 verificações (85 no WSL), conferido por mutação; espelho `registros/2026-11-27/cd07b_A_diag_r4/`. **Prévia da 1.0.0** (N8v): einvestidor.estadao 403 no robots.txt (sai por C5, regra E7a); exame.abril fora do ar; no investidor10 o C7 contou páginas de dados por ticker. **Revisão 1.0.1 aprovada ("ok", 17h55; N8w)**: R1 sitemap só conta endereço com cara de notícia (regra da fase 1); R2 seção editorial primeiro; R3 `host_inacessivel`; R4 prévia detalhada em 4 sites. Script sha256 179d74a1…, instalada no WSL (self-test 90). **Prévia da 1.0.1** (N8x): sunoresearch redireciona os artigos antigos para a página geral da Suno (histórico perdido); valor.globo sem API, sitemap nem seção (indeterminado); no fiis.com.br a categoria só tem fichas e as notícias parecem estar em outro tipo de post; no investidor10 a seção era a lista de fundos, com links do menu. **Revisão 1.0.2 aprovada ("ok", 18h11; N8y)**: R5 domínio antigo só vale se mantém o artigo; R6 WordPress com todos os tipos de post e amostra de 3 páginas de 100, contagem por tag ajustada pela fração de notícias; R7 sem links de menu, cabeçalho, rodapé e barra lateral; R8 tabela de URLs contadas e prévia detalhada. Script sha256 e58504c4…, instalada no WSL (self-test 103). **Prévia da 1.0.2** (N8z): fiis.com.br com cerca de 10.800 notícias de FII estimadas nos tipos "news" e "article"; sunoresearch agora "nao"; investidor10 ainda conta listas de segmento; nenhum C2 "sim". **Revisão 1.0.3 aprovada ("ok", 18h24; N8z)**: R9 sinal editorial no sitemap; R10 amostra sorteada por reservatório [vitter1985reservoir]; R11 C2 pelas notícias abertas; R12 tipos de notícia primeiro, sem web stories. Script sha256 35e5cd3b…, self-test 108 (109 no WSL), em `registros/2026-11-27/cd07b_A_diag_r4_103/`. 1.0.3 instalada (self-test 109). **Prévia da 1.0.3** (N8aa): sem problema novo; fiis.com.br e investidor10 passam provisoriamente em C2, C5 e C7. **`--write` do r4** (N8ab): 117 hosts, 1.593 pedidos, 0,8 h; publicado em `diagnosticos/cd07b_r4_v1/` (manifesto 4bba66b9…; tabelas no espelho em `cd07b_r4_v1/`). Resultado provisório: 31 parados no robots.txt (13 recusas, 18 inacessíveis), 6 redirecionam para outro domínio, 1 erro interno (fiifacil, endereço com "ç"), 23 passam provisoriamente em C2, C5 e C7; problemas no istoedinheiro (API ignorou os filtros), no investidor10 (sitemap 404) e no valor.com.br (R5 com `.ghtml`). **Revisão 1.0.4 e regras da lista final aprovadas ("ok", 22h40; N8ac):** F1 endereço com acento convertido para ASCII antes do pedido [rfc3987_iri]; F2 DNS antes do robots.txt ("host_inexistente" ou "host_inacessivel"); F3 repetição só dos 19 hosts com falha técnica, em `diagnosticos/cd07b_r4_v1_repeticao/`; F4 a F6 e o investidor10 "indeterminado" para a lista final. Script sha256 afec14ea…, self-test 118 (120 no WSL), em `registros/2026-11-27/cd07b_A_diag_r4_104/`. 1.0.4 instalada no WSL (self-test 120). **Prévia da 1.0.4** (N8ad, registro P5): fiifacil diagnosticado sem erro (74 notícias de FII, C7 "nao"); analisa.genialinvestimentos de novo inacessível; ticker11 com DNS `EAI_AGAIN` (−3). **Regra F7 aprovada ("ok", 23h07):** no relato da lista final, "host_inexistente" só para `EAI_NONAME` (−2); −3 e −4 viram "dns_sem_resposta" (o host sai por C5 nos dois casos). **Repetição dos 19 hosts** (N8ae, registro P5; 28/11, 9h26): publicada em `diagnosticos/cd07b_r4_v1_repeticao/` (manifesto 025432b4…; cópia conferida no espelho); nenhum dos 19 passou (DNS −2 em 9, −5 em 4, −3 em 1, sem resposta em 4; fiifacil com 74 itens). **Lista final provisória** (N8ae; `claude/lista_provisoria_cd07b_a_v1.md`; espelho `registros/2026-11-28/cd07b_A_lista_provisoria_v1/`): dos 117, 19 incluídos, 22 indeterminados e 76 excluídos (C5 32, C1 3, duplicado 1, C2 1, C7 39). **28/11, 10h04: "ok" para E1, F8 e a leitura da F6** (N8af, registro P5). Antes, o usuário perguntou quantas notícias já temos: fase 1 com 14.198 manchetes; os 19 incluídos somam 24.278 itens de FII estimados (juntos 38.476, 2,7 vezes); 6 dos 22 indeterminados têm estimativa válida (13.942, sendo statusinvest 9.486 e acionista 3.253, as mais frágeis). E1: os 19 congelados e coletados já; os 22 ficam "aguardando classificação" e passam por uma única rodada do diagnóstico complementar (regras D1a, sem correções depois; sem contagem saem como não recuperados); o que passar vira a lista v1.1. **Lista v1 congelada** em `registros/2026-11-28/cd07b_descoberta_v1/` (lista YAML 129812d5…, decisões por host, fluxo PRISMA com Mermaid, F6, manifesto 417b9f5c…, SHA256SUMS); no WSL vai para `registry/cd07b_descoberta_v1/`. **Proposta da revisão 1.1.0 do coletor** (`claude/proposta_cd07b_rev110_v1.md`): o 1.0.1 já lê os 5 sites de sitemap, mas não lê várias tags, categorias nem tipos de post; N1a ids de tags e categorias congelados na configuração; N2a tipo de post com filtro de termo ou ticker; V-A4a conferência coleta × diagnóstico só relatada; saída `registry/cd07b_indice_v2/` (só as 19; cerca de 770 pedidos, cerca de 30 min). **28/11, 10h15: "ok" para N1a, N2a e V-A4a; revisão 1.1.0 entregue** (N8ag, registro P5): `registros/2026-11-28/cd07b_v110/` (script 062a3fb4…, 2.636 linhas; configuração v3 ce6fb6ff… com as 3 fontes antigas sem mudança e as 19 novas: 11 `wp_posts_termos` com os ids que o r4 usou, 3 `wp_posts_tipo`, 5 sitemaps; `INSTRUCOES_CD07b_110.md`). Self-test 135 no contêiner e no VM (137 esperadas no WSL), 14 mutações pegas, prévia simulada sem rede nas 19. A instalação guarda a 1.0.1 e a config v2 em `archive/CD07b_R101_20261128/` e copia o contato. O r4 1.0.4 deixa de rodar (confere o sha do 1.0.1); a revisão do r4 para os 22 vai conferir o 1.1.0. Saída do `--write`: `data/text_corpus/registry/cd07b_indice_v2/`. Observação: o sitemap do monitordomercado parece ter arquivos repetidos (estimativa do r4 pode estar inflada; a V-A4 vai mostrar). **28/11, 10h29: instalação e prévia da 1.1.0 ok** (N8ah): self-test 137; 19 fontes sem parada; ids conferidos; totais da API iguais aos do r4; clubefiinews com ~1.493 relevantes contra 410 do r4 (o R9 do r4 deixou de fora as seções por segmento). `--write` liberado às 10h35. **28/11, 11h45: diagnóstico complementar entregue** (N8ai): `diag_complementar_cd07b_r4c.py` 1.0.0 (fc309ff5…; 35 verificações; 18 mutações pegas; VM ok), em `registros/2026-11-28/cd07b_A_diag_r4c_100/`; usa coletor 1.1.0 e r4 1.0.4 como bibliotecas; corrige o erro do r4 que tirava `outputType=xml` dos sitemaps filhos (só bloomberglinea e economia.estadao, ambos entre os 22); filho de sitemap com data fora da janela fica de fora. **28/11, 11h06: índice v2 publicado** (N8aj): 19 fontes, 0,56 h, sem paradas, V-N9a aprovada em todas; 23.022 URLs, 22.808 relevantes na janela (fiis.com.br 11.148; daytradebrasil 2.882; fundsexplorer 1.476; clubefiinews 1.349…); V-A4 só relatada: contagens exatas conferem; investnews 252 contra 689 estimados; monitordomercado 233 contra 2.787 (sitemap repetido e 27 de 111 arquivos com erro 500). Cobertura v1+v2: 292 de 346 FIIs com notícia (mediana 10; era 3); 45 atingem a meta de 200 com o FNET, que só cobre 20 FIIs (escala do FNET segue prioritária). **28/11, 11h07: prévia do r4c ok** (N8ak): self-test 35; 207 pedidos; a correção do `outputType` funcionou (bloomberglinea e economia.estadao leem os filhos); acionista e statusinvest com 3 notícias abertas, sem paywall e com data. Rodada única liberada às 11h15. **28/11, 11h22: rodada única do r4c publicada** (N8al; `diagnosticos/cd07b_r4c_v1/`, 502 pedidos, 0,16 h): passam clicagoias (184 exata), acionista e statusinvest (3 notícias abertas, sem paywall, com data), investidor10 (1.137 exata) e economia.estadao (874 estimados; F6 7 de 7); trademarketbrasil falha na F6 (18 de 30); investidorinstitucional 107 (entre 100 e 199); bloomberglinea 75, cnnbrasil 66, fiibrasil.com 2, fiibrasil.com.br 9, traders 37 saem por C7; istoedinheiro e 8 sites sem sitemap legível (Folha, Valor, Valor Investe…) e o valor.com.br ficam como não recuperados. **28/11, 11h48: "ok" para G1a e G2a** (N8am); investidorinstitucional sai por C7 não confirmado; script `conferir_c2_cd07b_r4c.py` 1.0.0 (1d51fb1f…; 9 verificações; 7 mutações pegas; prévia no VM com as entradas reais) em `registros/2026-11-28/cd07b_A_c2_g1a_100/`. **28/11, 11h51: G1a rodada** (N8an, registro P6): investidor10 passa (3 notícias abertas, sem paywall, com data); economia.estadao sai por C2 (paywall nas 3 pelo JSON-LD; o HTML traz o texto, possível paywall medido, observação registrada). **Lista v1.1 congelada** (`registros/2026-11-28/cd07b_descoberta_v1_1/`; lista 55cf040f…; manifesto 3da84ebb…): 23 incluídos (os 19 + statusinvest, acionista, investidor10, clicagoias), 94 excluídos (C5 32, C7 46, não recuperado 10, C1 3, C2 2, duplicado 1); 26 fontes de notícias. **Configuração v4** (`cd07b_cfg_v4/`, 9b8981d6…): as 22 da v3 sem mudança e as 4 novas, com o coletor 1.1.0; saída `cd07b_indice_v3`. **28/11, 12h03: instalação e prévia da v4 ok** (N8ao, registro P6; conferida às 20h30): self-test 137 com 26 fontes; as 4 sem parada. **Achado:** o statusinvest tem 1.897 URLs de FII nos 4 arquivos de notícias, e não 9.486. O r4 multiplicou 3 arquivos por 31, mas 27 dos 31 são páginas de dados do `files.statusinvest` bloqueadas pelo robots.txt. A fonte continua incluída, e a soma da C7 dos incluídos cai para cerca de 30.749. Bloco 3 liberado às 20h30. **29/11, 0h01: índice v3 publicado** (N8ap, registro P6; 3,47 h; cópia conferida no espelho): clicagoias 184 (exata), acionista 2.714, statusinvest 1.896 (1.433 na janela pelo `lastmod`) e investidor10 1.102 (978 na janela). **O acionista parou pela regra de 10 timeouts seguidos:** o site leva mais de 60 s para gerar cada arquivo de sitemap; foram lidos 77 de 100, e faltam 23 (cerca de 800 URLs de FII). Itens com data só pelo `lastmod` e marcados "depois" podem ter sido publicados na janela, o que fica para a proposta da fase 2. Cobertura v1+v2+v3 (URL sem repetição, data na janela): 41.456 itens; 292 de 346 FIIs com notícia; mediana 12; 48 na meta de 200 com o FNET. **29/11, 0h53: "ok" para a H1a** (N8aq, registro P6): repetição única só dos 23 arquivos do acionista. Configuração v5 (63905cb9…; só muda o filtro `filhos` do acionista) e roteiro único `rodar_h1a_cd07b.sh` (a58cbf24…), com conferências, progresso visível, coleta separada do terminal e cópia para o espelho, em `registros/2026-11-29/cd07b_cfg_v5/`. **29/11, 1h18: resultado da H1a** (N8ar, registro P6; `registry/cd07b_indice_v3_rep`, cópia conferida no espelho): só o arquivo 12 veio (17 URLs de FII). Os arquivos 67, 69 e 79 esgotaram o tempo nas 3 tentativas, como no v3, e a parada por 10 timeouts seguidos se repetiu antes dos arquivos 83 a 100. Pela regra fixada antes (repetição única), os 22 restantes ficam como "não recuperado". O acionista fecha com 78 de 100 arquivos e 2.731 URLs de FII; faltam cerca de 770, a maior parte do período mais recente. **Fase 1 encerrada para as 26 fontes:** 41.473 itens na janela; 22.942 ligados a FII; 292 de 346 FIIs com notícia; mediana 12; 48 na meta de 200 com o FNET. Revisão possível do coletor no futuro, não proposta agora: pular o arquivo que falha 3 vezes, sem contar essas falhas para a parada do domínio. **29/11, 8h55: proposta da revisão 1.2.0 (fase 2) escrita** (N8as, registro P6; `claude/proposta_cd07b_rev120_fase2_v1.md`; espelho `registros/2026-11-29/`). Ela só pede o que a v2 aprovada não fixou. Plano em passos separados: instalação de trafilatura 2.4.0 e htmldate 1.11.0; `coletar` (só baixa para o WARC, retomável, cerca de 16 a 18 h); `extrair` (sem rede, em `staging/cd07b_textos_v1`); V-N7 e V-N6. Vínculo (V-N2) e datas (V-N3') ficam para a revisão seguinte. **29/11, 8h56: "ok" para F1a** (42.484 páginas: janela e `lastmod` "depois"), **F2a** (ordem sorteada com semente fixa), **F3a** (retomável, até 2 sessões a mais, com 12 h de intervalo) e **F4a** (V-N6 com 60 páginas no total, estratificadas por fonte, mais marcas automáticas em todas) (N8at, registro P6). **Passo 1 entregue às 9h10** (`registros/2026-11-29/cd07b_fase2_passo1/`): lock com sha256 (6922825f…) com 9 pacotes novos (trafilatura 2.4.0, htmldate 1.11.0, courlan, dateparser, regex, pytz, tzlocal, urllib3, certifi) e o charset-normalizer de 3.5.2 para 3.5.3; roteiro único `rodar_passo1_cd07b_fase2.sh` (3f901473…) com barra de porcentagem, self-tests antes e depois, conferência com o PyPI, simulação sem internet, teste de fumaça (23 verificações) e modo `--desfazer`; testado no VM, inclusive com 5 erros postos de propósito. **Aguardando o usuário rodar o passo 1 no WSL.** Depois vêm o coletor 1.2.0 (`coletar` e `extrair`), com self-test e prévia, e a coleta;
  - **frase de retomada:** "Retomar CD07b: fase 2" (desde 29/11; antes era "Retomar CD07b: ampliação dos candidatos").

**FRENTE DE NOTÍCIAS (CD07), aberta em 15/11:**
- **Respostas do usuário:**
  - Direitos: "Só fontes abertas" (arquivos públicos e conjuntos licenciados, sem raspar portais).
  - Opiniões: marcou os três tipos e também "Só notícias, por ora". Leitura adotada: notícias agora, opiniões numa fase 2. Confirmação pedida (D5).
- **Situação em 15/11, fim da manhã:**
  - a proposta CD07 foi **aprovada** pelo usuário ("Aprovado"), com D1, D2 e D5;
  - **D2:** processamento só interno do texto de arquivos públicos e de datasets cuja licença é só do conjunto. O pacote público, futuramente no Zenodo como o orientador sugeriu, leva link, localização, hash, datas e escores;
  - **D5:** notícias e opiniões juntas na sondagem e separadas na medida;
  - **CD07a aprovada ("Aprovado", 15/11, E1–E5 como recomendado):**
    - revisão 1.0.0 implementada em `registros/2026-11-15/cd07a_v1/cd07a_sondar_noticias.py` (sha256 665d4402…);
    - self-test com 78 verificações, aprovado no Claude e na VM;
    - a VM não acessa as fontes, então os formatos reais são conferidos na prévia no WSL;
    - **instalado no WSL em 15/11:** self-test com o CD01 real (346 tickers, coluna `FII`; 549 nomes), 79 verificações;
    - **prévia:**
      - GDELT: 611 arquivos, 6,18 GB;
      - CC-NEWS: com 20 GB, só 1 arquivo por ano (cerca de 0,95 GB cada);
      - CVM: 30 itens na primeira página e licença encontrada;
      - Hugging Face: 130 datasets; o alvo tem 40 MB;
    - **E1 revisto pelo usuário ("aprovado", 10h28):** 24 GB, para ter 2 arquivos por ano;
    - **executado em 15/11** (`--orcamento-gb 24 --write`), com os 5 módulos ok. Publicado em `data/text_corpus/registry/cd07a_sondagem_v1/` (no WSL). Resultados brutos na seção N8c do registro P2:
      - CC-NEWS: 0 tickers em cerca de 10,3 mil registros PT-BR; 43 casamentos só por nome;
      - GDELT: 3 tickers na amostra (2025–2026);
      - V-N1 preliminar: 0,49% e 0,08%, contra o limiar de 25%;
      - CVM: 65 de 5.294 notícias citam FII;
      - Hugging Face: 56.498 registros, 8 com ticker;
    - **conferido em 15/11** (seção N8d do registro P2; cópia com sha conferido em `registros/2026-11-15/cd07a_sondagem_v1/`):
      - os 43 casamentos por nome são todos falsos positivos;
      - menções reais a fundo: só 3 (GDELT, InfoMoney e E-Investidor, 2025–2026);
      - termos genéricos de FII: 6 no GDELT e 4 no CC-NEWS;
      - os portais especializados em FII não aparecem nas fontes;
      - todas as consultas ao Wayback esgotaram o tempo (cerca de 3,7 h perdidas);
    - **conclusão preliminar:** o sinal por fundo não é viável com fontes abertas, então o caminho é o setorial (V-N1). O volume setorial segue incerto;
    - **15/11, noite: mensagem enviada ao orientador** (seção N8f do registro P2). Proposta: manter o FNET como voz dos gestores e acrescentar um índice de sentimento do investidor feito com indicadores de mercado da base do painel [baker2006sentiment; jiang2019manager]. Também pergunta se a universidade tem base de notícias licenciada;
    - **resposta do orientador (recebida até 19/11; seção N8g do registro P2):**
      - FNET + índice de mercado não basta: "não é só esses dados aí";
      - ele tem muitas bases baixadas de sites sobre fundos, com informações e notícias, que talvez não cubram todos os fundos; vai enviá-las quando voltar de viagem. **Esclarecido pelo usuário (20/11, 16h42):** eram os links que ele enviou em 20/11; não há outra base;
      - desenho sugerido: fazer a parte "igual à do Graciano" e depois filtrar os fundos com informação nas bases dele;
      - pediu os preços da API do X e de APIs de notícias; pode haver verba; o usuário se ofereceu para ajudar a pagar;
      - objetivo: trabalho robusto para publicar;
    - **preços conferidos em 19/11:**
      - X: US$ 0,005 por post, com teto de 3 milhões de leituras por mês; a busca no arquivo completo está incluída no pagamento por uso, segundo a página oficial; contagem a US$ 0,010 por pedido;
      - NewsAPI.ai: de US$ 90 a US$ 3.000 por mês, arquivo desde 2014, texto completo e desconto acadêmico; o português não está confirmado;
      - NewsAPI.org: US$ 449/mês, sem texto completo;
    - **20/11: orientação do orientador** (seção N8h do registro P3): coletar tudo o que for possível raspar sobre FIIs ("se tiver acesso e a raspagem for possível, usar") e incorporar datasets prontos. Ele enviou 14 links. Recomendação do Claude: começar por um índice de manchetes (título, data, URL e ticker), usar o texto completo só internamente, pedir autorização aos portais em paralelo e seguir boas práticas de coleta. **Decisão do usuário (20/11, 15h59): não pedir autorização aos portais; coletar o que for possível.** O orientador exige sha256 de todos os documentos, para a rastreabilidade e para o Zenodo. Nada coletado ainda. O usuário lembrou a **meta de pelo menos 200 documentos associados por FII** e pediu os documentos do Zenodo. **Proposta CD07b:** a v1 foi escrita em 20/11; depois das correções do usuário (16h22), saiu a **v2** (`claude/proposta_cd07b_coleta_portais_v2.md`; espelho `registros/2026-11-20/`). Resumo da v2:
      - **meta de 200:** é a diretriz 2 de 08/11 (diário de 08/11, seção 1). Conta todas as fontes juntas (FNET G1, G2, G3 e G5 por família, notícias e datasets), sem duplicação. O sentimento é medido separado por tipo. Meta agregada: 69.200 associações;
      - **janela do painel:** 04/01/2010 a 10/08/2026, com 866 sextas-feiras (W-FRI) de 08/01/2010 a 07/08/2026;
      - **Zenodo:** o pacote fica pronto, mas o depósito só acontece com a autorização do orientador, depois de o dataset ser usado no artigo. O usuário precisa do dataset pronto para a **qualificação**;
      - **fases:** três, com portões (índice de manchetes → texto em WARC com três sha256 → consolidação). A saída entra no CD02 como a fonte `portais_cd07b_v1`, para os scripts 25–27;
      - **decisões pedidas:**
        - E1: fontes;
        - E3: trafilatura e htmldate;
        - E4: data declarada validada por evidência independente;
        - E5: análise principal nos fundos que atingem a meta, com comparação pareada, e amostra completa como robustez;
        - E7: respeitar o robots.txt;
        - E8: datasets prontos;
      - **aguardando "aprovado" ou "ok"**;
      - **ponto crítico:** a meta depende sobretudo de levar o FNET aos 346 fundos. No piloto, são cerca de 190 documentos por fundo; as notícias sozinhas dão cerca de 13 por fundo;
      - **correção:** o "Graciano" do áudio do orientador é Glaciano (núcleo 00–23);
    - **reunião com o orientador marcada para 19/11.** Nada decidido. A pauta sugerida inclui: origem, datas e termos das bases dele; verba; qual era a API do artigo; piloto com contagem no X e teste da NewsAPI.ai; viés da subamostra de fundos com notícia [fang2009media];
    - **dados para um eventual CD08** (conferidos em 15/11): a base OkaneBox já tem preço, volume, PL, cotas emitidas, VP/cota, cotistas e DY mensal; o bloco macro (script 06) tem Selic, CDI, IPCA, PTAX e IFIX (desde 03/09/2012). Falta só a NTN-B;
    - **lição técnica:** numa futura versão do coletor, parar também após timeouts seguidos (o Wayback consumiu cerca de 3,7 h);
    - **refinamentos de implementação, comunicados:** três saídas a mais (`cd07a_estimativas_ano_fonte.csv`, `cd07a_datasets_contagens.csv`, `cd07a_arquivos_amostrados.csv`). O recorte do piloto de 20 FIIs sai da tabela por ticker, sem nova coleta.
  - a proposta do script **`claude/proposta_cd07a_sondagem_noticias_v1.md`** tem as escolhas E1–E5:
    - E1: orçamento do CC-NEWS, 20 GB;
    - E2: GDELT com 1 arquivo por semana, cerca de 4 GB;
    - E3: os 346 FIIs;
    - E4: guardar os zips do GDELT;
    - E5: BigQuery opcional.
  - **Checagem técnica:**
    - o índice de contagem do Infini-News está restrito à rede da universidade (fora por ora);
    - Wayback por domínio pode ser recusado;
    - CVM: listagem de 30 por página, com CC BY-ND 3.0 confirmado no rodapé;
    - dataset `lucasalmda/pt-br-financial-news-sentiment`: só títulos e descrições.
- **Proposta CD07:** `claude/proposta_cd07_noticias_fontes_abertas_v1.md`, também em `registros/2026-11-15/`. Conteúdo:
  - classes de fonte: N-A com licença aberta (GDELT, gov.br/CVM, Agência Brasil depois de confirmar com a EBC); N-B arquivo público com texto de terceiros (CC-NEWS, Infini-News, Wayback), que depende de D2; fora: portais, relatórios pagos, X e fóruns;
  - `available_at` = data de captura independente, com a data declarada só para sensibilidade;
  - vínculo por ticker válido na data, mais nome de pregão; unidade = frase que cita o fundo;
  - duplicatas causais; novidade contra a imprensa e **contra o FNET** (H-N1);
  - marca de gênero notícia × opinião;
  - V-N1 a V-N5 pré-registradas (V-N1: ≥ 25% das semanas-FII com notícia nova → sinal por fundo; abaixo disso, setorial);
  - primeiro passo: sondagem `CD07a`, só de contagem, sem baixar texto, rodando no WSL.
- **Decisões pedidas:**
  - D1: aprovar a direção;
  - D2: orientador decide sobre o texto de arquivos públicos;
  - D3: os 346 FIIs na sondagem;
  - D4: pedido de acesso ao Infini-News, feito pelo usuário (opcional);
  - D5: confirmar a leitura das respostas.
- **Fatos verificados em 15/11:**
  - PL 2338 continua na Câmara, sem parecer em out/2026, então não há exceção de mineração em vigor;
  - em 2026 editores dos EUA pediram ao Common Crawl a remoção de conteúdo (risco de reprodutibilidade);
  - Infini-News: cerca de 27,1 milhões de artigos em PT, de ago/2016 a abr/2026, acesso acadêmico mediante pedido, preprint;
  - GDELT: uso livre com citação;
  - Agência Brasil: reprodução para fins jornalísticos;
  - gov.br: CC BY-ND 3.0;
  - arXiv 2610.20630: sem link nem licença do conjunto.

**PONTO DE RETOMADA DO CD06 (pausado em 15/11 de manhã) — calibração em andamento:**
- **Em 14/11 à noite:** CD06 revisão 1.0.0 instalado no WSL (`scripts/cd06_anotacao_frases.py`, `gerar_html_cd06.py`, `modelo_cd06.html`). Sorteio publicado em `registry/cd06_v1_amostras`. Logs em `registros/2026-11-14/cd06_*_20261114.log`.
  - Narrativas G1/G2: 132.654. Excluídas por texto já rotulado no CD05: 7.337 (148 textos distintos, a partir de 180 unidades). População: 125.317.
  - Padrão-ouro: G1-nova 113, G1-repetida 237, G2-nova 101, G2-repetida 49 (pesos 322,9 / 323,8 / 80,3 / 81,1). Concordância: 34 / 71 / 30 / 15. Calibração: 40 (só 5 do G2).
  - Páginas em `registros/2026-11-14/cd06_calibracao/`. A do colega (B) foi enviada pelo WhatsApp em 14/11.
- **Próximos passos:**
  1. o usuário (A) rotula `rotulagem_calibracao_A.html`; o CSV baixado é `cd06_calibracao_A_rotulado.csv`;
  2. Claude implementa a revisão 1.1.0, começando pelo `avaliar-calibracao` (kappa, alfa, matriz de confusão e divergências), com self-test e bloco de instalação;
  3. decidir sobre os 7.337 textos já rotulados que ficaram fora do padrão-ouro (5,5%): limitação ou estrato complementar ponderado pela frequência;
  4. quando chegar o CSV de B (`cd06_calibracao_B_rotulado.csv`): rodar a avaliação; reunião; diretrizes v2.
- **Cegamento:** a `cd06_chave.csv` fica só no WSL. O usuário não abre a página de B.

**Antes (14/11):** a CD05 v2, **revisão 2.1.0** (sha 695096c0…), é a **versão de trabalho**. A 1.0.1 está em `archive/CD05_R02_20261114/`.
- **Publicações:** `cd05_v2` (6 arquivos, manifesto conferido) e `cd05_v2_auditoria`.
- **Rodada 2 da V8: 41/50 = 0,82** (IC de 0,69 a 0,90). O critério pré-registrado continua **reprovado**.
- **Análise posterior, não pré-registrada**, a partir de uma observação do usuário: a pergunta B misturou integridade da segmentação e tipo de conteúdo. Com os rótulos existentes:
  - segmentação íntegra: 1,00 (rodada 1) e 0,98 (rodada 2);
  - frase do corpo do texto: 0,62 e 0,82;
  - cerca de 18% das narrativas da v2 são notas, itens, definições ou avisos.
- **Decisão de 14/11 (opção 2):** sem v3. O tipo de conteúdo e a subjetividade vão para o protocolo de anotação do 26, com três perguntas separadas: segmentação, tipo de conteúdo e se a unidade é avaliativa. A regra de nota de rodapé não será implementada agora.
- **Protocolo de anotação 26-A aprovado em 14/11** ("ok"):
  - perguntas Q1–Q5: segmentação, tipo de conteúdo, subjetividade, polaridade para o cotista e orientação temporal;
  - calibração com 40 frases; padrão-ouro de 500, estratificado com pesos; segundo anotador em 150; kappa ≥ 0,60 por pergunta;
  - cegamento: sem ticker, data e categoria na página.
- **Documentos** em `registros/2026-11-14/`:
  - `PROPOSTA_26A_protocolo_anotacao_frases.md`;
  - `DIRETRIZES_ANOTACAO_26A_v1.md` (diretrizes com exemplos inventados);
  - `PROPOSTA_CD06_anotacao_frases.md`.
- **CD06 (14/11, fim da tarde):** a proposta foi aprovada e o **segundo anotador (B) é um colega do projeto**. A IA como segundo anotador foi discutida e não adotada; como terceiro anotador, fora do padrão-ouro, ainda não foi decidido.
  - **Revisão 1.0.0:** `cd06_anotacao_frases.py` (sha f0bce8f3…), `gerar_html_cd06.py` (eae9ea90…) e `modelo_cd06.html` (faa74ed5…), em `registros/2026-11-14/cd06_v1/`. Self-test aprovado no Claude e na VM. A página foi testada em Node e no Chrome sem interface.
  - **Conteúdo da 1.0.0:** só o `sortear` e a página. `avaliar-calibracao`, `avaliar` e `consolidar` vêm na 1.1.0.
  - **Exclusão:** saem as unidades com texto já rotulado na V6, V7 ou V8: 180 unidades, 148 textos e 7.337 unidades retiradas. A proposta previa só as 100 da V8; o refinamento foi comunicado.
  - **Blocos 1 e 2 rodados em 14/11:** self-test aprovado no projeto, prévia e publicação conferidas (500 / 150 / 40), páginas geradas.
  - **Mensagens de WhatsApp:** instruções e resumo enviados ao colega. O resumo para o orientador está pronto, com o pedido de orientação sobre o uso de notícias; não foi confirmado se já foi enviado.
  - A `cd06_chave.csv` fica só no WSL até o fim da rotulagem.
  - **Reunião de calibração:** o usuário perguntou se poderia ser dispensada com kappa ≥ 0,60. A recomendação foi mantê-la (com 40 frases, IC de cerca de ±0,23). Nenhuma regra de dispensa foi registrada.
- **Kit e chave:** em `registros/2026-11-14/auditoria_cd05_v2/`. A chave foi copiada depois da rotulagem. O CSV rotulado tem sha a880128…
- **Publicação da v2:** V8 com população de 132.654 unidades; A1 retira 2,4% e A2 retira 3,35%; mediana de narrativas por documento: G1 63 e G2 6; 80 documentos principais sem narrativa.
- **Auditoria da v1** (publicada em `cd05_v1_auditoria`):
  - V6 1/40 = 0,025, aprovada;
  - V7 12/40 = 0,30, descritiva;
  - V8 31/50 = 0,62 (IC 0,48–0,74), **reprovada**; os 19 erros são NAO_E_FRASE;
  - V9 27/30 = 0,90, aprovada (26 MESMO, 1 TROCADO, 3 DIFERENTE).
- **Proposta CD05 v2 aprovada em 14/11 (opção A):** A1 `margem_pagina`, A2 `curta` (< 7 palavras), A3 (S.A., Ltda., Cia. e Sec. não são pontuação final), instrução revisada da pergunta B e amostra nova de 50 (semente 20261114 + 8). V6, V7 e V9 são herdadas da v1. Trava: se a A2 retirar mais de 5% dos caracteres narrativos de G1/G2, volta ao usuário.
- **A1, revisão 2.1.0 (aprovada depois do diagnóstico):** chave em ≥ 3 páginas **e** em mais de 40% das páginas com texto (mais de 70% se o documento tem menos de 6 páginas), sem posição. Os limiares vêm da dedoc, que implementa Lin (2003).
- **Diagnóstico** (`registros/2026-11-14/diag_cd05_v2_a1_r2/`):
  - narrativa de G1/G2: 130.049 unidades com a A1 aprovada e 132.654 com a A1 por cobertura;
  - documentos afetados: de 500 para 154;
  - A2: 2,5%;
  - documentos principais sem narrativa: 51 → 80, por causa da A2;
  - na rodada 1 da V8, as variantes deram resultado idêntico.
- **Arquivos:**
  - `registros/2026-11-14/cd05_v2_r210/cd05_selecionar_segmentar_fnet.py`: revisão 2.1.0, sha 695096c0…; self-test aprovado no Claude e na VM;
  - a 2.0.0 (sha ea570667…) fica em `cd05_v2/`, como registro;
  - página de rotulagem: `cd05_v2/modelo_cd05.html` (846803…) e `gerar_html_cd05.py` (251628f3…), com `--titulo` e `--arquivo`. Na VM: `gerador/modelo_cd05_v2.html` e `gerar_html_cd05_v2.py`.
- **A chave das amostras** (`cd05_auditoria_chave.csv`) fica só no projeto WSL até o fim da rotulagem. Não copiar para o espelho.

## Diretriz do usuário para propostas (12/11/2026)
- Quer sempre a opção cientificamente mais confiável.
- Toda proposta traz opções embasadas em artigos científicos.
- Prioridade das fontes:
  1. periódico *Information Sciences*;
  2. outros periódicos da Elsevier;
  3. outras revistas relevantes.
- Dizer quando um nível não tem artigo pertinente e marcar preprints.
- **Regra de aprovação (15/11):** só "aprovado" ou "ok" aprovam uma proposta. Respostas como "vamos lá" servem para tirar dúvidas e não aprovam nada.

## Ambiente e convenções
- Projeto no WSL Ubuntu 24.04, em `/home/gilberto_junior/projetos/Doutorado_Gilberto`. Os scripts rodam no `.venv_gilberto` (Python 3.12.3, pandas 3 com pyarrow). A máquina tem 16 núcleos.
- **Progresso visível (pedido do usuário, 28/11, 21h; forma ajustada em 29/11, 1h07):** todo comando ou script que deve levar mais que alguns segundos mostra o progresso enquanto roda, como **uma barra única com a porcentagem, atualizada no lugar**, no estilo de um instalador (por exemplo `[########......] 43%  10 de 23  faltam ~30 min`), e não linhas repetidas de tempo em tempo. Quando a porcentagem não pode ser conhecida, basta uma linha única com um indicador girando e o tempo passado. Nos blocos de comando, nada de `| tail` no fim, que segura a saída até o término. Vale para os próximos scripts; o roteiro da H1a, já em execução, ficou como estava.
- **Bibliotecas novas (decisão de 27/11):** entram no próprio `.venv_gilberto`, sem ambiente separado, com versão e sha256 fixos, lock próprio, `pip freeze` antes e depois, `pip check` e novo self-test dos scripts já instalados.
- O espelho em Windows, `Documents\doutorado_espelho`, recebe cópia do projeto (sentido único). As propostas ficam em `registros/<data>/`.
- Toda alteração de script segue o formato problema, fundamento, alteração, interfaces, testes e riscos, e só é instalada com aprovação. O bloco de instalação só copia o script se o `--self-test` passar e se a versão anterior conferir pelo sha. Versões antigas vão para `archive/`.
- Regras dos dados:
  - sem `--write`, só prévia;
  - publicação em pasta nova, sem sobrescrita;
  - camada bruta só recebe acréscimos;
  - manifestos com sha256.
- O ambiente de teste do Claude tem o mesmo Tesseract e o mesmo `por.traineddata` do projeto, com sha idêntico.
- O container do Claude não acessa sites externos pelo terminal. Coletas e sondagens na web rodam no WSL.

## Decisões confirmadas
- Período de 2010 a 2026, apenas os 346 FIIs elegíveis (U0_26_13). Somente fontes auditáveis. Todos os originais preservados. Piloto somente com o FNET (20 FIIs, PF00 v2).
- **Meta de cobertura de 08/11:** pelo menos 200 documentos associados por FII, somando todas as fontes e sem duplicação (69.200 associações). É meta, não resultado.
- **Janela do painel:** 04/01/2010 a 10/08/2026 no `config`, com 866 sextas-feiras (W-FRI) de 08/01/2010 a 07/08/2026. Walk-forward expansivo de 260/52/52 semanas, com passo de 52 e embargo.
- Notícias: em 15/11, só fontes abertas. **Em 20/11 isso mudou:** seguindo o orientador, a decisão é raspar os portais sem pedir autorização. Os textos ficam só no arquivo privado (D2), e o sha256 de todos os documentos é obrigatório.
- Rótulos ainda não definidos. O usuário é novo em PLN e quer orientação passo a passo.
- Regras de 08/11:
  - `lag_min_semanas = 1`;
  - `available_at` auditável;
  - ausência de documento não é neutro;
  - vínculo determinístico entre documento e FII;
  - notícias e relatórios tratados em separado;
  - comparação A1–A4 por Macro-F1;
  - P1–P18 pendentes.
- O CD04 (PDF e OCR) é específico do FNET. Notícias e comentários terão propostas próprias, com os mesmos princípios.

## CD03 — coletor FNET (11/11, concluído)
- Script vigente: v1.3 (sha 937a9fdb…).
- Publicação `cd03_v1`: 21 CNPJs; 9.973 documentos, dos quais 4.582 em D1.
- Camada bruta: 4.604 originais, 3,39 GB. O FNET não tem documentos antes de jun/2016.
- Exclusões de identidade em `config/cd03_decisoes_identidade.csv`: KISU11 × 65.923.811/0001-00 e TRXF11 × 63.134.454/0001-75.
- O inventário traz `descricaoStatus` e `modalidade`:
  - AC = Ativo com visualização (4.170);
  - IC = Inativo com visualização (241);
  - CC = Cancelado com visualização (171);
  - modalidades AP (apresentação), RE (reapresentação espontânea) e RC (reapresentação por exigência).

## CD04 — extrator de texto (12–13/11, concluído)
Script vigente: `scripts/cd04_extrair_texto_fnet.py` v2, revisão 2.0.0 (sha 207e25d2…). As versões anteriores estão em `archive/CD04_R01_20261112/` e `archive/CD04_R02_20261112/`.

**`cd04_v1`:**
- 4.582 documentos: OK 4.181, PARCIAL 241, PRECISA_OCR 154, ESTRUTURADO 6.
- 1.628 páginas para OCR.
- V2, rodada 2: 26/30 COMPLETO, com Wilson de 0,703 a 0,947. A rodada 1 foi invalidada.
- V4: revocação de 0,917.

**`cd04_v2`, com OCR Tesseract 5.3.4 `por`:**
- **V3:** CER mediana limpa de 1,36% e limiar de confiança 87, pelo J de Youden com "aceitável" = CER ≤ 10%, corte escolhido depois de um piloto.
- **OCR:** 836 páginas aceitas e 792 rejeitadas.
- **Documentos:** PRECISA_OCR caiu de 154 para 37. A entrada no CD02 subiu para 4.535, das quais 164 com OCR.
- **V5 (`cd04_v2_auditoria_v5`):** 29/30 COMPLETO (0,967), com Wilson de 0,833 a 0,994. APROVADO.
- **Para o script 25:** os títulos com letras separadas no texto nativo ("P E R G U N T A S") precisam ser tratados na limpeza.
- **Para os scripts 25–27:** usar `cd04_documento_fii` para o vínculo com o FII.

## CD05 — seleção, versões e segmentação (proposta aprovada e implementada em 13/11)

Arquivos: `registros/2026-11-13/PROPOSTA_CD05_selecao_corpus_sentimento_v1.md` e `referencias_cd05.bib`. Diagnóstico em `diag_selecao_d1/`.

**Decisões:**
- **S1 — grupos.**
  - Principal: G1 (Relatórios) e G2 (Fato Relevante e Comunicado ao Mercado).
  - Sensibilidade: G3 (Assembleia e Atos do Administrador) e G5 (Outras Informações / Outros Documentos).
  - Fora da análise de sentimento: G4 (Aviso aos Cotistas, Rentabilidade e Perfil do Fundo), por ser numérico.
- **S2 — versões.** Cada documento vale como safra (*vintage*) a partir da sua `dataEntrega`, sem filtrar pelo status atual. As versões formam uma família (CNPJ + categoria + tipo + espécie + data de referência) que conta uma vez em cada data *t*. Sensibilidade: sem os cancelados.
- **S3 — frases.** Cada documento é segmentado em frases, com marcas calculadas só com documentos anteriores:
  - repetida no mesmo FII;
  - padrão entre pelo menos 3 outros FIIs;
  - tabela ou número;
  - título.

  Isso dá duas variantes por documento: nível e novidade.
- **S4 — CD02.** Ativar `fnet_cd04_v2` em `config/fontes_textuais.yaml` e fazer o CD02 receber os 4.535 documentos. A seleção fica em tabelas do CD05. A integração ao painel depende da revisão do 27.

**Validações:**
- V6: no máximo 10% de frases avaliativas entre 40 frases marcadas como "padrão entre FIIs".
- V7: composição de 40 frases repetidas no FII, só descritiva.
- V8: pelo menos 90% de frases inteiras em 50 unidades segmentadas.
- V9: pelo menos 90% de ligações corretas em 30 pares de versões.

**Implementação** (`scripts/cd05_selecionar_segmentar_fnet.py`: revisão 1.0.0 instalada em 13/11; revisão 1.0.1, sha 74153000…, instalada e publicada em 14/11):
- **Saídas em `cd05_v1`:**
  - `cd05_documentos_selecao.parquet`: grupo, uso, família, validade e contagens;
  - `cd05_frases.parquet`: unidades e marcas;
  - resumo por grupo;
  - auditoria cega: planilha, chave e instruções.
- **Estágio `avaliar`:** V6–V9, publicado em `cd05_v1_auditoria` (14/11).
- **Refinamentos de implementação, comunicados ao usuário:**
  - marca `fragmento`;
  - título também para unidades em caixa alta e para itens curtos;
  - junção de linha longa de prosa;
  - marca descritiva `repetida_doc`;
  - limiar de semelhança de 0,5 em 5-shingles [broder1997resemblance];
  - V7 sem sobreposição com a V6.
- **Config do CD02:** nova `config/fontes_textuais.yaml`, com `fnet_cd04_v2` e `ativo: true` (sha 8e6f638b…). A anterior (sha cb44eafe…) vai para `archive/CD02_CFG_R01_20261113/`.
- **Página de auditoria:** `modelo_cd05.html` e `gerar_html_cd05.py`, em `$P3` e em `gerador/` na VM.

**Prévia de 13/11 (nada publicado):**
- **Documentos:** principal 2.720, sensibilidade 1.155, fora do sentimento 660, fora do CD02 47.
- **Unidades:** 1.019.784; 239.457 narrativas e 78.747 novas.
- **Por documento, na mediana:** G1 com 73 narrativas e 17 novas; G2 com 8 e 5.
- **Versões:** 257 reapresentações, das quais 254 ligadas.
- **Populações da auditoria:** V6 2.922, V7 120.235, V8 171.296, V9 254.
- **CD02:** 4.535 ocorrências, 4.398 canônicos.

**Diagnóstico das versões** (`diag_cd05_versoes.py`, saída em `$P3/diag_cd05_versoes/`):
- os 25 pares com semelhança abaixo de 0,5 estão certos: são o mesmo documento ou um arquivo trocado, com a anterior IC/CC e versão n+1;
- 3 erros nos 9 casos com várias candidatas;
- 1 caso sem ligação possível: TRXF11 199944, porque a data de referência mudou.

## Outros artefatos
- `cd01_v1`, de 09/11: 346 FIIs, 329 com ISIN validado.
- CD02 v1.1 publicado em 14/11 (`staging/cd02_v1_1`), com a fonte `fnet_cd04_v2`.
- Fase A instalada por lock com hash.

## Pendências, na ordem
1. CD06 (padrão-ouro do 26): calibração (A e B); revisão 1.1.0 (avaliação); cobertura dos 7.337 textos já rotulados; reunião e diretrizes v2; rotulagem; concordância; consolidação. Decidir sobre a IA como terceiro anotador. Ao escalar para os 346 FIIs, avaliar uma amostra complementar dos fundos novos.
2. CD07 (notícias): CD07 e CD07a aprovadas e a sondagem executada e conferida em 15/11. O sinal por fundo não é viável com fontes abertas. O orientador respondeu e quer mais dados: as bases dele e, se viável, APIs pagas. Em 20/11 decidiu-se raspar os portais sem pedir autorização. A meta é a de 08/11: 200 documentos associados por FII, somando todas as fontes. A CD07b v2 foi aprovada em 20/11 (16h45); a revisão 1.0.0 (fase 1) foi instalada e teve prévia em 26/11; a revisão 1.0.1 foi aprovada, implementada e executada em 26/11 (fase 1: 14.198 manchetes). Portão G1 aberto: em 26/11 o usuário decidiu ampliar a lista de portais candidatos por procedimento documentado; a proposta CD07b-A foi escrita em 27/11 (v1.1 no mesmo dia, com o DuckDB no `.venv_gilberto`) e aprovada com "ok" às 14h43; as quatro molduras foram feitas (M1 executada no WSL em 27/11) e a triagem deixou 117 hosts para o diagnóstico r4 e passou na V-A3 (0 discordâncias em 20); o script do r4 foi entregue e corrigido três vezes depois das prévias (revisões 1.0.1 a 1.0.3); o `--write` do r4 rodou em 27/11 e a revisão 1.0.4 foi aprovada às 22h40, para repetir os 19 hosts com falha técnica; a prévia da 1.0.4 foi feita e a regra F7 aprovada às 23h07; a repetição dos 19 rodou em 28/11 e a lista final provisória (19 incluídos, 22 indeterminados) foi enviada; em 28/11 (10h04) foi aprovada a E1 e a lista v1 foi congelada (19 incluídos, 22 aguardando uma rodada única do diagnóstico complementar); a revisão 1.1.0 do coletor foi aprovada (10h15), entregue e executada (índice v2 com as 19 fontes, 22.808 itens relevantes); a rodada única do diagnóstico complementar (r4c) e a regra G1a deram a lista v1.1, congelada com 23 fontes novas (26 fontes de notícias no total); a coleta das 4 fontes novas foi feita em 28 e 29/11 (índice v3). O acionista ficou incompleto, e a repetição H1a recuperou 1 dos 23 arquivos que faltavam, fechando com 78 de 100. A fase 1 está encerrada (41.473 itens na janela; 292 FIIs com notícia). Falta a fase 2 (texto), com deduplicação entre sites e data de publicação tirada da página. O Zenodo fica para depois da autorização do orientador. Pendente: registrar as decisões da reunião de 19/11; eventual piloto de APIs pagas; eventual CD08. As "bases" do orientador eram os links dele, já incluídos. Também pendentes: confirmação da EBC; pedido opcional ao Infini-News; conferir DOIs e números marcados "conferir" na bibliografia (Jiang et al. 2019 na versão publicada e os 6 artigos achados no Portal CAPES).
3. No script 25: tratar o texto com letras espaçadas ("P E R G U N T A S"; item 46 da rodada 2).
4. Escolha do modelo do 26 e revisão do 27.
5. Kappa da V2 com segundo rotulador, opcional, com o orientador.
6. P19: auditoria dos 87 ISINs com mais de um CNPJ no script 03.
7. P1–P18.
8. Cópia de segurança de `data/text_corpus/raw/`.
9. Escala do FNET para os 346 FIIs: cerca de 30 mil páginas de OCR, ou cerca de 2,5 h com 12 processos. **Passou a ser prioritária (20/11):** é a maior parte da meta de 200 documentos por FII e condição para o dataset da qualificação.
