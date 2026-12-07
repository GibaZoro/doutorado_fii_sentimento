# Estado do corpus textual (scripts 24–27) — atualizado em 30/11/2026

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
- `claude/registro_metodologico_artigo_p8_cd07b_fase2.md`: Parte 8, fase 2 da CD07b, coleta e extração do texto das notícias (N8ax em diante, desde 30/11). Separada da Parte 6 pelo mesmo motivo de tamanho;
- `claude/registro_metodologico_artigo_p7_fnet_escala.md`: Parte 7, escala do FNET para os 346 FIIs (seções 7.1 a 7.14, desde 29/11). Aberta à parte porque a Parte 1 é grande demais para uma leitura inteira;
- `claude/registro_metodologico_artigo_p9_cd04_escala.md`: Parte 9, CD04 na escala dos 346 (seções 7.15 em diante, desde 30/11, 16h25). Separada da Parte 7 pelo mesmo motivo de tamanho, com a numeração mantida;
- `claude/registro_metodologico_artigo_p11_cd07b_vn6b.md`: Parte 11, CD07b a partir da V-N6b (N8bh em diante, desde 30/11, 23h57). Continua a Parte 8, que chegou perto do tamanho de uma leitura inteira;
- `claude/registro_metodologico_artigo_p10_cd06_calibracao.md`: Parte 10, CD06 a partir da calibração A × B (seção 3.10 em diante, desde 30/11, 17h15). Continua as seções 3.8 e 3.9 da Parte 1, que é grande demais para uma leitura inteira;
- bibliografia consolidada em dois arquivos desde 15/11, com 187 entradas e chaves únicas entre eles: `claude/referencias_corpus_textual.bib` (Parte 1 e Parte 7, FNET, 87 entradas; em 29/11 entraram Fellegi e Sunter 1969, Tromp et al. 2011, Zhu et al. 2015, Li et al. 2011, Collins et al. 2015 e Moreno-Torres et al. 2012) e `claude/referencias_corpus_textual_p2.bib` (Partes 2 a 8, notícias e índice de mercado, 100 entradas; em 30/11 entraram as 5 da proposta M1 (Alassi e Alhajj 2013, Ferrara et al. 2014, Kushmerick 2000, Bar-Yossef e Rajagopalan 2002 e Yi et al. 2003); de 27 a 29/11 entraram as da proposta CD07b-A, da moldura M3, do diagnóstico r4, incluídas as RFC 3987 e 3490 da revisão 1.0.4, as da lista provisória (Schonfeld e Shivakumar 2009, Cochrane Handbook 5.1 e MECIR), a da revisão 1.1.0 do coletor (Nosek et al. 2018) e as da proposta da revisão 1.2.0 (Cho et al. 1998, Olston e Najork 2010 e o protocolo do sitemaps.org)). Em LaTeX: `\bibliography{referencias_corpus_textual,referencias_corpus_textual_p2}`.

Os documentos estão neste Projeto e também em `documentacao/` no WSL. **Atualizar a cada etapa.**

**Histórico:** em 30/11 as partes antigas (frente de notícias de 15 a 20/11, CD05 de 14/11 e as seções do piloto CD03, CD04 e CD05) foram movidas sem mudança para `claude/estado_corpus_textual_historico.md`, para que o estado caiba numa leitura só.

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
  - **27/11 a 29/11, em resumo** (detalhes, números, sha256 e decisões nos registros P4, P5 e P6, seções N8q a N8av):
    - **CD07b-A:** quatro molduras de descoberta (M1 Common Crawl com DuckDB 1.5.6 instalado no `.venv_gilberto`; M2 buscador; M3 literatura; M4 CD07a); triagem com 117 hosts; diagnóstico r4 (revisões 1.0.0 a 1.0.4) e rodada única do r4c; regra G1a. **Lista v1.1 congelada** (`registros/2026-11-28/cd07b_descoberta_v1_1/`): 23 fontes novas, 26 no total;
    - **coletor 1.1.0** (062a3fb4…) e configurações v3, v4 e v5: índices v2 (19 fontes), v3 (4 fontes) e `v3_rep` (repetição H1a do acionista, que fechou com 78 de 100 arquivos de sitemap);
    - **fase 1 encerrada:** 41.473 itens na janela; 22.942 ligados a FII; 292 de 346 FIIs com notícia; mediana 12; 48 na meta de 200 com o FNET. A estimativa do statusinvest no r4 estava inflada (1.897 reais contra 9.486);
    - **fase 2:**
      - proposta da revisão 1.2.0 (`claude/proposta_cd07b_rev120_fase2_v1.md`), aprovada com "ok" às 8h56 de 29/11: F1a (42.484 páginas, janela e `lastmod` "depois"), F2a (ordem sorteada com semente fixa), F3a (retomável, até 2 passadas a mais, com 12 h de intervalo) e F4a (V-N6 com 60 páginas estratificadas e marcas automáticas);
      - passo 1 instalado às 9h14 (trafilatura 2.4.0, htmldate 1.11.0 e dependências; charset-normalizer de 3.5.2 para 3.5.3; `registros/2026-11-29/cd07b_fase2_passo1/`);
      - **coletor 1.2.0 entregue às 9h50** (`registros/2026-11-29/cd07b_v120/`; script b11ae1a5…; roteiro `rodar_cd07b_fase2.sh` 18c098a8…), com os subcomandos `coletar` e `extrair`. Self-test 201 no VM (202 esperadas no WSL); 24 mutações pegas;
      - **9h44: instalação e prévia ok** (N8aw): self-test 202; a 1.1.0 está em `archive/CD07b_R110_20261129/`; 50 de 52 páginas com 200 (1 falha de rede no capitalizo, repetível; 1 ciclo de redirecionamento no exame, que é final); extração com título, texto e data nas 50; estimativa de cerca de 15,5 h e cerca de 1,9 GB de WARC;
      - **9h55: coleta liberada. 9h56: coleta iniciada pelo usuário** (`rodar_cd07b_fase2.sh coletar`);
      - **30/11, 0h47: passada 1 encerrada** (15,52 h, sem interrupção; Parte 8, N8ax; diários sem texto em `registros/2026-11-29/cd07b_fase2_coleta/`): **42.315 de 42.484 páginas ok (99,60%)**; 122 removidas (404; 118 do exame em `/invest/`, de 2021 e 2022); 40 com redirecionamentos demais (exame); 5 falhas (HTTP 500; 4 do exame e 1 do investidor10), já liberadas para a passada 2; 2 externas (capitalizo). 24 dos 26 sites com tudo ok ou só removidas e externas;
      - **L1a aprovada (7h21):** os 40 ciclos de redirecionamento do exame ficam como resultado final, relatado como limitação;
      - **passada 2 (7h19):** as 5 páginas deram HTTP 500 de novo;
      - **L2, decisão do usuário (7h55): sem passada 3.** As 5 páginas (4 do exame e 1 do investidor10) ficam como não recuperadas (0,012%). Na tabela de situação, elas aparecem como "pendente";
      - **prévia do `extrair` ok** (78 páginas, todas com texto, data e integridade); **`extrair --write` liberado às 7h25**;
      - **V-N6: `cd07b_vn6.py` 1.0.0 entregue às 7h45** (`registros/2026-11-30/cd07b_vn6_v100/`; 7f322ee4…; roteiro `rodar_cd07b_vn6.sh` com `instalar`, `sortear`, `abrir` e `avaliar`; self-test 39; 16 mutações pegas);
      - **7h54: extração gravada** em `staging/cd07b_textos_v1` (manifesto ad63edf8…; cópia sem texto conferida no espelho, em `registros/2026-11-30/cd07b_textos_v1/`). É a extração de referência (Parte 8, N8ba):
        - 42.315 páginas extraídas, todas com data;
        - 41.298 dentro da janela, que formam o corpus; 1.017 depois da janela, que saem;
        - **V-N7 aprovada** (6 de 6 itens);
        - **o mercadohoje passou do limite da F4a** (2 trechos repetidos em 83% das páginas): ganha regra própria, a propor depois da V-N6, e 10 páginas extras na conferência;
      - **10h12: V-N6 REPROVADA** (Parte 8, N8bb):
        - 51 de 60 páginas ok (0,850), com Wilson de 0,739 a 0,919, contra o critério de 0,90 e Wilson inferior de 0,80;
        - as falhas estão em 5 fontes: daytradebrasil 0 de 4, investidor10 0 de 2, capitalizo 1 de 2, investnews 0 de 1 e orionresearch 1 de 2;
        - as outras 21 fontes tiveram 49 de 49 ok;
        - o mercadohoje teve 11 de 11 ok (1 na principal e 10 extras);
      - **diagnóstico da reprovação** (Parte 8, N8bc; só leitura, sem texto de notícia):
        - 1.0.0 rodada às 10h30. A mensagem de JavaScript do daytradebrasil não está no texto extraído: vem do player do YouTube no quadro sem scripts da página da V-N6. O orionresearch puxa texto de fora do artigo (item 013). O investnews tem um bloco de anúncio em 42% das páginas. O investidor10 traz legendas. O capitalizo não foi localizado;
        - 1.1.0 entregue às 10h43 (`registros/2026-11-30/diag_vn6_v110/`, daf1b64d…) e rodada às 12h03:
          - daytradebrasil é notícia em vídeo (77% das páginas) e não perde texto;
          - investidor10 tem pop-ups e menu no texto (mediana de 20% vinda de fora do artigo);
          - orionresearch tem pop-up, rodapé e título do SEO;
          - investnews tem anúncio e biografia do autor;
          - capitalizo tem blocos repetidos no post;
          - há molde também em fontes que passaram;
      - **12h10: proposta M1 escrita** (`claude/proposta_cd07b_m1_regras_extracao_v1.md`). Recomendadas: M1a (recorte por seletor nas 5 fontes), M2a (molde removido nas 26, ampliação da E3b), M3a (título pelo H1 único) e M4a (vídeo marcado; V-N6b com 95 páginas);
      - **12h39: M1 aprovada ("ok para M1"; lida como M1a, M2a, M3a e M4a). 13h05: limpeza 1.0.0 e V-N6 1.1.0 entregues** (Parte 8, N8bd; `registros/2026-11-30/cd07b_m1_v100/`):
        - `cd07b_limpar_textos.py` 7512173a…; `cd07b_vn6.py` 1.1.0 a6b048a2…;
        - roteiro `rodar_cd07b_m1.sh` 5a71168b…, com `instalar`, `limpar`, `sortear`, `abrir` e `avaliar`;
        - testes: self-tests com 86 e 47 verificações; mutações 21 de 21 e 11 de 11; ensaio do roteiro 21 de 21;
        - travas a mais, comunicadas: `regra_extracao_vazia` e H1 repetido não vira título;
      - **13h40: limpeza 1.0.0 publicada** (`staging/cd07b_textos_v2`; V-E2 aprovada; marca F4a 254 → 0; Parte 8, N8be). Pela tabela sem texto, o investidor10 tinha 166 de 977 páginas com menos de 20% do texto da v1. O Claude recomendou não sortear a V-N6b ainda;
      - **13h46: diagnóstico só de leitura aprovado ("ok"); 13h55: rodado** (`cd07b_diag_m1a.py` 1.0.0, dfc82041…; relatório `diag_m1a_20261130_135528.txt`, 66 páginas):
        - investidor10: em 4 de 8 páginas ruins, a trafilatura no recorte perde o corpo da notícia (cobertura de 0% a 48%);
        - daytradebrasil: cobertura de 100%; a queda era limpeza correta (102 páginas-modelo e a área de título e autor). O Claude tinha apontado o daytradebrasil como defeituoso às 13h40 e corrigiu;
        - orionresearch e investnews: limpeza certa;
      - **14h05 a 14h39: conferência humana às cegas, pedida pelo usuário** (30 páginas; previsão do Claude pré-registrada, 954889be…): 17 de 30 (kappa 0,36), ou 20 de 30 (kappa 0,53) com o rótulo D esclarecido. Na segunda olhada (`cd07b_ver_ruins.py` 1.1.0, `motivos`), o usuário achou notícia perdida pela trafilatura no investidor10 e texto de série de fundo (IRDM11) removido como molde;
      - **14h44: proposta 1.0.1 versão 2 aprovada ("ok"; R1a′, R2a e R3a; `claude/proposta_cd07b_limpeza_101_v2.md`):** trava de cobertura de 80%, sem contar as linhas de molde; linha repetida só em páginas de um único FII não é molde; a descrição de vídeo do daytradebrasil fica como limitação;
      - **15h00: limpeza 1.0.1 e V-N6 1.1.1 entregues** (Parte 8, N8bf; `registros/2026-11-30/cd07b_m1_v101/`): `cd07b_limpar_textos.py` 99516bcf… (saída `staging/cd07b_textos_v3`), `cd07b_vn6.py` 1.1.1 21b8c75d…, roteiro d934a607…. Testes: self-tests 105 e 47; mutações 33 de 33; ensaio do roteiro 22 de 22. A V-E2c (cobertura, trava em até 1/3 por fonte e conferência das linhas protegidas) barra a publicação;
      - **15h09: limpeza 1.0.1 publicada** (`staging/cd07b_textos_v3`; Parte 8, N8bg): V-E2 e V-E2c aprovadas; trava em 253 páginas (investidor10 220, investnews 33); 2 linhas protegidas (IRDM11, 12 páginas); vazias 19 (acionista). **Conferência do Claude (15h55):** 0 de 36.301 páginas fora das 5 fontes mudaram; investidor10 sem vazias e com 21 páginas abaixo de 20% da v1 (eram 166); os 4 itens com notícia perdida na conferência às cegas foram travados. Registrados: 333 páginas com cobertura indefinida (caso da R3a) e a linha de 187 caracteres das notas do IRDM11, que continua como molde;
      - **23h57: V-N6b REPROVADA** (Parte 11, N8bh; tabelas sem texto em `registros/2026-11-30/cd07b_vn6b/`): 47 de 60 (0,783; Wilson de 0,664 a 0,869); 0 incompletas, 12 com lixo, 1 "não é notícia". As regras de recorte resolveram investnews, investidor10 e orionresearch; voltam como decisão capitalizo, daytradebrasil e infomoney. O lixo (propaganda) aparece agora também em fontes que passaram na V-N6. Antes do `avaliar`, o Claude lembrou que propaganda conta como lixo pela definição da página, e o usuário corrigiu os rótulos;
      - **próximo passo:** decisão N1 (recomendada N1a: diagnóstico só de leitura das 27 páginas não ok e das fontes delas, depois a limpeza 1.0.2 e a V-N6c com amostra nova). Pergunta em aberto: se, na V-N6, as frases de propaganda dentro do corpo foram marcadas como lixo. A V-N2 e a V-N3' (portão G2) esperam;
  - **frase de retomada:** "Retomar CD07b: fase 2" (desde 29/11; antes era "Retomar CD07b: ampliação dos candidatos").
- **ESCALA DO FNET PARA OS 346 (desde 29/11, 10h00; Parte 7 do registro):**
  - o usuário pediu para rodar o FNET ao mesmo tempo que a coleta das notícias (outro host, sem interferência). A frente do FNET, pausada desde 20/11, volta por aqui;
  - **proposta escrita às 10h25:** `claude/proposta_fnet_escala_346_v1.md` (espelho `registros/2026-11-29/`). CD03 revisão 1.4.0 e CD04 revisão 2.1.0. **Decisões pedidas:** J1 (conflitos de identidade; recomendada J1a, regra R1/R2/R3 fixada antes, que só redige as decisões), J2 (limiar do OCR; recomendada J2a, 87 fixo) e J3 (auditorias nos fundos novos; recomendada J3a, V2', V4' e V5');
  - volume esperado pela extrapolação do piloto: cerca de 80 mil documentos em D1, cerca de 60 GB e cerca de 20 h de download; o roteiro exige 80 GB livres;
  - **aprovada com "ok" às 10h47 (J1a, J2a e J3a)**, já com as travas de disco (10h45): estimativa depois dos metadados com 20 GiB de folga e parada abaixo de 15 GiB livres no `C:` (medido às 10h44: 96 GB livres no `C:`);
  - **CD03 revisão 1.4.0 entregue às 14h10** (`registros/2026-11-29/cd03_v140/`; script 90893986…; roteiro `rodar_fnet_346.sh` cd39be0a… com `instalar`, `identidades`, `coletar`, `aprovar`, `publicar` e `parar`). Self-test com 14 + 12 grupos; 26 mutações pegas; ensaio do roteiro sem rede. Refinamentos da regra, comunicados: a condição de R2 implementada como "os meses do entrante estão contidos nos do incumbente", e o entrante ligado ao FII por outro ISIN vai para R3;
  - **18h13: instalada no WSL** (Python 3.12.3, self-test 14 + 12) e **`identidades` rodado**: 346 FIIs, todos com CNPJ; 371 CNPJs; 24 FIIs com conflito, 48 pares (R2 10, R3 38). **A conferência pré-registrada falhou no KISU11** (R3 em vez de R2; TRXF11 reproduziu): a implementação da R2 era mais estrita que o texto aprovado (o incumbente tem 2 meses sem informe no período do entrante). Nada gravado; o `coletar` não começa sem as identidades. **Decisão K1 pedida** (Parte 7, seção 7.4): recomendada K1a, implementar a R2 como no texto aprovado (KISU11 e HUSC11 passam a R2; R2 12 e R3 36);
  - **18h23: K1a aprovada ("ok"). 18h45: CD03 revisão 1.4.1 entregue** (`registros/2026-11-29/cd03_v141/`; script 32acd14f…; roteiro f606d9c1…). Só a R2 muda (sobreposição de 2 meses ou mais, e o incumbente até o último mês do entrante). Self-test com 14 + 12 grupos (KKKK11 agora igual ao KISU11 real); 28 mutações pegas; ensaio do roteiro com a instalação sobre a 1.4.0. Esperado no WSL: reprodução de 2 de 2, R2 12 e R3 36;
  - **18h37: o self-test da 1.4.1 falhou no WSL** (nada instalado): o `aprovar` criava a pasta do arquivo com o carimbo só até o segundo, e duas aprovações do teste caíram no mesmo segundo. Erro de implementação, já presente na 1.4.0 e independente da K1a. **18h55: CD03 revisão 1.4.2 entregue** (`registros/2026-11-29/cd03_v142/`; script 39bdb0d9…; roteiro 2b317ad6…), que só corrige isso (pasta `_2`, `_3`…). Testes: self-test, relógio parado (a 1.4.1 falha, a 1.4.2 passa), 29 mutações pegas e ensaio do roteiro (Parte 7, seção 7.6);
  - **18h42: 1.4.2 instalada no WSL e `identidades` gravado** (`registry/cd03_v2_identidades/20261129T214252Z_7bc12c/`). **Reprodução OK, 2 de 2** (KISU11 e TRXF11); R2 12 e R3 36, como previsto; 10 decisões R2 EXCLUIR redigidas (APTO11, DAMT11, EDGA11, HCTR11, HSAF11, HUSC11, PATL11, SEQR11, XPML11 e ZAGH11), aguardando aprovação com a evidência do FNET (Parte 7, seção 7.7);
  - **`coletar` concluído** (de 18h44 de 29/11 a cerca de 9h30 de 30/11, 14,78 h; Parte 7, seção 7.8):
    - **57.751 documentos baixados, 0 falhas;** com os 4.582 do piloto, são 62.333 em D1; o inventário tem 138.332 documentos;
    - reprodução OK, 2 de 2;
    - **22 FIIs com conflito ainda estão sem documentos.** São cerca de 5,1 mil a baixar depois da decisão;
  - **decisão K2 pedida (9h50):** recomendada a K2a, aprovar as 29 exclusões (10 R2 e 19 R3, todas de outro fundo pelo nome na CVM e no FNET). O arquivo está em `registros/2026-11-30/cd03_k2/cd03_decisoes_k2.csv` (c96cb4d9…) e foi conferido com as funções da 1.4.2: 0 pendentes, 1 CNPJ por FII;
  - **10h03: K2a aprovada ("ok") e registrada.** O registro tem 31 decisões (sha256 1829ebd2…), e o anterior foi para `archive/CD03_DECISOES_20261130T130308Z/` (Parte 7, seção 7.9);
  - **10h14: o `coletar` parou no `identidades`** (código 3: 12 de 31 reproduzidas). A conferência do registro não aceitava as decisões manuais R3. Foi erro de implementação, e nada foi gravado;
  - **cerca de 10h30: CD03 revisão 1.4.3 entregue** (`registros/2026-11-30/cd03_v143/`; script c7ce88d8…; roteiro 95cedd4a…; Parte 7, seção 7.10):
    - as decisões manuais de pares R3 saem da conferência; as anteriores à regra e as de pares R1/R2 continuam conferidas;
    - no registro real, 12 de 12 e 19 manuais;
    - testes: self-test 14 + 13, 34 mutações pegas, relógio parado e ensaio sobre a 1.4.2;
  - **10h32: 1.4.3 instalada no WSL; 11h51: `coletar` concluído** (Parte 7, seção 7.12). Foram 5.302 de 5.302 documentos dos 22 FIIs, com 0 falhas e reprodução de 12 de 12, mais 19 decisões manuais R3. **Os 67.635 documentos de D1 estão baixados;**
  - **12h30: CD04 revisão 2.1.0 entregue** (`registros/2026-11-30/cd04_v210/`; script b69dbc13…; roteiro `rodar_cd04_346.sh` ca478eb2… com `instalar`, `extrair`, `auditar`, `avaliar`, `ocr`, `estado` e `parar`; Parte 7, seção 7.11):
    - `--escala346`: `cd03_v2` → `cd04_v3` (texto nativo, em paralelo) → `cd04_v4` (OCR, limiar fixo 87);
    - V-E0 com os 4.582 documentos do piloto; V2', V4' e V5' só nos fundos novos;
    - prévia só com o piloto antes do SIM, com estimativa de memória e tempo e trava em 85% da memória disponível (67.635 documentos em D1, 14,8 vezes o piloto);
    - testes: self-test, 16 mutações pegas e ensaio do roteiro com 31 verificações, entre elas `parar` no meio e V-E0 reprovada;
  - **12h24: `cd03_v2` publicada** (Parte 7, seção 7.13): 346 FIIs, 347 CNPJs, 31 decisões, 0 pares pendentes; inventário com 149.742 documentos, os 67.635 de D1 baixados, com 0 falhas e 0 pendentes; espelho conferido (`cd03_v143/cd03_v2/`);
  - **13h07: CD04 2.1.0 instalada no WSL; a prévia do `extrair` parou pela memória** (Parte 7, seção 7.14): V-E0 aprovada, 4.582 de 4.582; estimativa de cerca de 28,1 GiB para os 67.635 documentos, contra 12,0 GiB disponíveis. A trava de 85% parou antes do SIM, e nada foi publicado. A causa é o processo principal guardar todo o texto até o fim;
  - **13h13: opção A aprovada ("ok"): revisão 2.1.1, com o texto em disco** (mesmo método e mesmas tabelas). **15h43: CD04 2.1.1 entregue** (`registros/2026-11-30/cd04_v211/`; script c6fa428d…; roteiro 10c62255…):
    - blocos de 2.000 linhas ou 4 milhões de caracteres; leitura em lotes de 256;
    - memória no teste sintético: gravação +37 MB, contra +152 MB na 2.1.0;
    - igualdade 2.1.0 × 2.1.1: IGUALDADE OK (6 publicações, 33 parquets);
    - mutações 14 de 14 (4 pegas só depois de acréscimos ao self-test); ensaio do roteiro 35 de 35;
  - **15h57: CD04 2.1.1 instalada; 16h07: a prévia parou de novo na trava de memória** (Parte 7, seção 7.15): V-E0 aprovada, 4.582 de 4.582; estimativa de 21,6 GiB. **O erro é do estimador:** o pico da prévia (1,1 GiB, igual na 2.1.0) vem da leitura do CD03, que já é do tamanho total, e o estimador o multiplicava por 14,8. As estimativas da 2.1.0 e da 2.1.1 não valem. Uso real da prévia: 1,6 GiB;
  - **decisão Q1 (Parte 9, seções 7.15 e 7.16): Q1a aprovada ("ok", 16h12):** roteiro 2.1.2, com a estimativa só pelo crescimento durante a extração (memória do processo principal lida a cada 0,5 s) e uma trava ao vivo durante o SIM (para abaixo de 1,5 GiB livres, sem publicar). O script do CD04 continua na 2.1.1;
  - **17h40: roteiro 2.1.2 entregue** (Parte 9, seção 7.17; `registros/2026-11-30/cd04_v212/`, conferida com `sha256sum -c`; roteiro 52445806…; `monitor_memoria_cd04.py` 1f43800c…; o CD04 continua na 2.1.1, c6fa428d…, sem reinstalar). Monitor de memória a cada 0,5 s na prévia; estimativa pela carga, pelo crescimento × razão e pelo tamanho dos metadados, com margem de 1,5; trava ao vivo abaixo de 1,5 GiB livres, na prévia e no SIM, do `extrair` e do `ocr`. Testes: estimador 21 de 21 e mutações 12 de 12; mutações do roteiro 7 de 7; ensaio 49 de 49, com a trava parando de fato;
  - **17h40: prévia do `extrair` com o roteiro 2.1.2** (Parte 9, seção 7.18): V-E0 aprovada, 4.582 de 4.582; carga de 1,08 GiB, crescimento de 25 MiB e filhos com 2,03 GiB; **estimativa de cerca de 4,8 GiB contra 12,0 GiB disponíveis**; cerca de 91 min. A curva foi conferida pelo Claude às 18h55, e o SIM está liberado;
  - **19h04 a 20h50: `cd04_v3` publicada** (Parte 9, seção 7.19): V-E0 aprovada (piloto idêntico); 67.635 documentos e 552.566 páginas; OK 90,3%, PARCIAL 5,7%, PRECISA_OCR 3,8%, ESTRUTURADO 98, ERRO 44 e VAZIO 7; 64.852 documentos no CD02 (955,2 milhões de caracteres); 25.382 páginas para o OCR; V1 com 2,3% das páginas abaixo do limiar. Proporções iguais às do piloto. 106 min; uso total de até 3,1 GiB; o pico do processo principal (1,92 GiB) ficou 9% acima da estimativa. Página da V2' copiada para o espelho (`cd04_v212/cd04_v3/`);
  - **21h11: prévia do `ocr`** (Parte 9, seção 7.20): V-E0 aprovada (4.582 de 4.582 iguais à `cd04_v2`), mas a estimativa de 59,2 GiB parou antes do SIM. **É erro do estimador:** o laço do OCR ficou estável (acúmulo de 120 MiB); os 2,4 GiB vieram da reclassificação depois do laço, que na prévia já tem o tamanho total. **Q2a aprovada ("ok", 21h24). 22h05: roteiro 2.1.3 entregue** (Parte 9, seção 7.21; `registros/2026-11-30/cd04_v213/`; roteiro e6a79267…; o CD04 continua na 2.1.1): só a estimativa do `ocr` muda, separando o laço da fase depois dele. Com a curva real, a estimativa fica em 7,9 GiB. Testes: estimador 44 de 44; mutações 23 de 23; ensaio 50 de 50; trava 8 de 8; mutações do roteiro 7 de 7;
  - **próximo passo (usuário):** `ocr` a partir da pasta `cd04_v213` (prévia; com a V-E0 aprovada e sem PARE, SIM; cerca de 2 h); depois, a V5'. Também: `auditar v2` e `avaliar v2` (V2' e V4'). Pendência: diagnóstico só de leitura dos 44 ERRO e 7 VAZIO. A V-N6b das notícias segue (o usuário está rotulando);
  - **frase de retomada:** "Retomar FNET: escala para os 346".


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
- **30/11, 12h30 (usuário):** o colega (B) já rotulou a calibração; falta só a do usuário (A). Direção do usuário (não é aprovação): **o próximo envio para B deve ser o definitivo**, para não mandar avaliações a ele toda hora. Isso entra na revisão da proposta do CD06, que já precisa incluir frases de notícia (meta da qualificação). Até lá, o CSV de B fica guardado sem ser aberto, e A rotula a sua parte sem ver as respostas de B.
- **30/11, 15h03:** o usuário perguntou o que fazer enquanto a limpeza roda. Sugestão do Claude: rotular agora a calibração A (`rotulagem_calibracao_A.html`), sem abrir a página nem o CSV de B. Depois vem a revisão 1.1.0 (`avaliar-calibracao`).
- **Cegamento:** a `cd06_chave.csv` fica só no WSL. O usuário não abre a página de B.
- **30/11, 17h08: CSVs de A e B recebidos (A rotulou às 15h07, sem ver B). 17h15: análise descritiva da calibração feita pelo Claude** (Parte 10, seção 3.10; preliminar, a ser reproduzida pelo `avaliar-calibracao` da 1.1.0 no WSL):
  - κ de Cohen: Q1 0,375 (concordância 0,925, nos 40 itens); Q2 0,171; Q3 0,303; Q4 0,158; Q5 0,647 (nos 36 itens com Q1 = OK nos dois). IC 95% por bootstrap (2.000, semente 20261119);
  - Q4: 16 de 18 divergências são A polar × B NEUTRA ou INCERTO, sem nenhum POSITIVA × NEGATIVA (A polar em 19 de 36; B em 4 de 36). Q3: 10 de 11 são A AVALIATIVA × B FACTUAL. Q2: uso de DEFINICAO, OUTRO, ITEM_LISTA e AVISO_LEGAL. Q1: 3 divergências, abaixo da expectativa de 0,95. Um item fora do tema (vacinação);
  - com as diretrizes v1, Q2, Q3 e Q4 ficariam abaixo do κ ≥ 0,60. A v2 é medida na subamostra de concordância (150 de B, no pacote definitivo), sem rodada extra de calibração;
  - saídas em `registros/2026-11-30/cd06_calibracao_v1/` (conferidas com `sha256sum -c`) e na planilha da reunião "CD06 calibração: divergências A × B" (artefato privado), com colunas para a decisão e a regra da v2;
  - **próximo passo:** reunião A + B (o usuário vai marcar com o colega), começando pela Q4 e pela Q3; depois, diretrizes v2 e revisão da proposta do CD06 (pacote definitivo para B, com frases de notícia).
- **Protocolo 26-A (Q1–Q5, padrão-ouro de 500, segundo anotador em 150, kappa ≥ 0,60), CD06 1.0.0 e CD05 v2:** detalhes em `claude/estado_corpus_textual_historico.md` e nos documentos de `registros/2026-11-14/`.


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
- **Ferramenta (decisão do usuário, 30/11, 19h11):** o trabalho continua no claude.ai, com este Projeto e o espelho. A migração para o Claude Code foi discutida e não adotada, para evitar erros na troca. O usuário roda os comandos no WSL e manda a tela; o Claude lê no espelho os logs e as tabelas sem texto.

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


## Outros artefatos
- `cd01_v1`, de 09/11: 346 FIIs, 329 com ISIN validado.
- CD02 v1.1 publicado em 14/11 (`staging/cd02_v1_1`), com a fonte `fnet_cd04_v2`.
- Fase A instalada por lock com hash.

## Meta da qualificação (definida pelo usuário em 30/11/2026, 12h28)

- O orientador pede o **dataset de sentimento pronto, no nível de registro no Zenodo**, para a qualificação.
- O registro depende só da autorização dele. O uso dos dados no artigo pode vir depois do registro.
- **Pacote público:** links, sha256, metadados (FII, datas, `available_at`, fonte), escores de sentimento e a ficha do dataset (*datasheet*). Sem os textos.
- **Caminho:**
  1. FNET e notícias validados e unidos no CD02;
  2. vínculo (25);
  3. padrão-ouro do CD06, que é o gargalo da rotulagem humana. A amostra precisa ter frases de notícia, o que pede uma revisão da proposta do CD06;
  4. modelo de sentimento avaliado contra o padrão-ouro, e escores (26);
  5. pacote do Zenodo.
- **Previsão dada ao usuário em 30/11:** os dois corpus validados nesta semana, se as conferências passarem. Os escores de sentimento não saem nesta semana.

## Pendências, na ordem
1. CD06 (padrão-ouro do 26): calibração (A e B) rotulada, com análise descritiva feita em 30/11 (Parte 10, seção 3.10); revisão 1.1.0 (avaliação); cobertura dos 7.337 textos já rotulados; reunião e diretrizes v2; rotulagem; concordância; consolidação. Decidir sobre a IA como terceiro anotador. Ao escalar para os 346 FIIs, avaliar uma amostra complementar dos fundos novos.
2. CD07 (notícias): CD07 e CD07a aprovadas e a sondagem executada e conferida em 15/11. O sinal por fundo não é viável com fontes abertas. O orientador respondeu e quer mais dados: as bases dele e, se viável, APIs pagas. Em 20/11 decidiu-se raspar os portais sem pedir autorização. A meta é a de 08/11: 200 documentos associados por FII, somando todas as fontes. A CD07b v2 foi aprovada em 20/11 (16h45); a revisão 1.0.0 (fase 1) foi instalada e teve prévia em 26/11; a revisão 1.0.1 foi aprovada, implementada e executada em 26/11 (fase 1: 14.198 manchetes). Portão G1 aberto: em 26/11 o usuário decidiu ampliar a lista de portais candidatos por procedimento documentado; a proposta CD07b-A foi escrita em 27/11 (v1.1 no mesmo dia, com o DuckDB no `.venv_gilberto`) e aprovada com "ok" às 14h43; as quatro molduras foram feitas (M1 executada no WSL em 27/11) e a triagem deixou 117 hosts para o diagnóstico r4 e passou na V-A3 (0 discordâncias em 20); o script do r4 foi entregue e corrigido três vezes depois das prévias (revisões 1.0.1 a 1.0.3); o `--write` do r4 rodou em 27/11 e a revisão 1.0.4 foi aprovada às 22h40, para repetir os 19 hosts com falha técnica; a prévia da 1.0.4 foi feita e a regra F7 aprovada às 23h07; a repetição dos 19 rodou em 28/11 e a lista final provisória (19 incluídos, 22 indeterminados) foi enviada; em 28/11 (10h04) foi aprovada a E1 e a lista v1 foi congelada (19 incluídos, 22 aguardando uma rodada única do diagnóstico complementar); a revisão 1.1.0 do coletor foi aprovada (10h15), entregue e executada (índice v2 com as 19 fontes, 22.808 itens relevantes); a rodada única do diagnóstico complementar (r4c) e a regra G1a deram a lista v1.1, congelada com 23 fontes novas (26 fontes de notícias no total); a coleta das 4 fontes novas foi feita em 28 e 29/11 (índice v3). O acionista ficou incompleto, e a repetição H1a recuperou 1 dos 23 arquivos que faltavam, fechando com 78 de 100. A fase 1 está encerrada (41.473 itens na janela; 292 FIIs com notícia). A fase 2 (texto) foi coletada e extraída em 29 e 30/11: `cd07b_textos_v1`, com 41.298 páginas no corpus e a V-N7 aprovada. A V-N6 reprovou (51 de 60); a proposta M1 (regras por site, molde nas 26 fontes, título pelo H1 e vídeo) foi aprovada às 12h39 de 30/11 e a limpeza 1.0.0 foi entregue às 13h05 e publicada às 13h40 (`cd07b_textos_v2`). O diagnóstico e a conferência humana às cegas acharam perda de notícia no investidor10 e texto de série de fundo removido como molde; a limpeza 1.0.1 (trava de cobertura e proteção das séries de um único FII) foi aprovada às 14h44 e entregue às 15h00. A limpeza 1.0.1 foi publicada às 15h09 (`cd07b_textos_v3`) e conferida. A V-N6b reprovou às 23h57 (47 de 60, só por lixo e "não é notícia"; decisão N1 pedida). Falta resolver o lixo restante (N1), a V-N2 e a V-N3' (portão G2) e a deduplicação entre sites. O molde do mercadohoje entra na M2a. O Zenodo fica para depois da autorização do orientador. Pendente: registrar as decisões da reunião de 19/11; eventual piloto de APIs pagas; eventual CD08. As "bases" do orientador eram os links dele, já incluídos. Também pendentes: confirmação da EBC; pedido opcional ao Infini-News; conferir DOIs e números marcados "conferir" na bibliografia (Jiang et al. 2019 na versão publicada e os 6 artigos achados no Portal CAPES).
3. No script 25: tratar o texto com letras espaçadas ("P E R G U N T A S"; item 46 da rodada 2) e remover os caracteres invisíveis (U+200C e semelhantes), que aparecem nos títulos do fiis.com.br (N8aw).
4. Escolha do modelo do 26 e revisão do 27.
5. Kappa da V2 com segundo rotulador, opcional, com o orientador.
6. P19: auditoria dos 87 ISINs com mais de um CNPJ no script 03.
7. P1–P18.
8. Cópia de segurança de `data/text_corpus/raw/`. Fica mais importante com a escala do FNET (de cerca de 3,4 GB para cerca de 60 GB).
9. Escala do FNET para os 346 FIIs: cerca de 30 mil páginas de OCR, ou cerca de 2,5 h com 12 processos. **Passou a ser prioritária (20/11):** é a maior parte da meta de 200 documentos por FII e condição para o dataset da qualificação. **Em 29/11:** proposta aprovada ("ok", 10h47), CD03 1.4.0 entregue (14h10) e instalada no WSL (18h13); a conferência da regra J1a falhou no KISU11; K1a aprovada (18h23) e revisão 1.4.1 entregue (18h45); o self-test dela falhou no WSL por um erro no `aprovar` (18h37), e a revisão 1.4.2 foi entregue, instalada e rodou as identidades (18h42, reprodução de 2 de 2); em 30/11 a coleta terminou (57.751 documentos, 0 falhas) e a decisão K2 foi pedida. Em 30/11: K2a aprovada e registrada (10h03); CD03 1.4.3 entregue e instalada no WSL (10h32); `coletar` dos 22 FIIs concluído (11h51; os 67.635 de D1 estão baixados); CD04 2.1.0 entregue (12h30); `cd03_v2` publicada (12h24); a prévia do CD04 2.1.0 no WSL aprovou a V-E0 (4.582 de 4.582), mas parou pela trava de memória (13h07); CD04 2.1.1, com o texto em disco, entregue (15h43) e instalada (15h57); a prévia dela parou de novo (16h07), por um erro do estimador de memória, e a Q1a (roteiro 2.1.2) foi aprovada às 16h12; o roteiro 2.1.2 foi entregue às 17h40, e a prévia dele estimou 4,8 GiB (SIM liberado às 18h55); a `cd04_v3` foi publicada às 20h50 (67.635 documentos, 64.852 no CD02); a prévia do `ocr` parou por outro erro do estimador, e o roteiro 2.1.3 foi entregue às 22h05 (Q2a). Falta o `ocr` e as auditorias V2', V4' e V5' (Parte 7 do registro, seções 7.4 a 7.14, e Parte 9, desde a 7.15).
