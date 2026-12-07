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
- `claude/registro_metodologico_artigo_p7_fnet_escala.md`: Parte 7, escala do FNET para os 346 FIIs (seções 7.1 em diante, desde 29/11). Aberta à parte porque a Parte 1 é grande demais para uma leitura inteira;
- bibliografia consolidada em dois arquivos desde 15/11, com 182 entradas e chaves únicas entre eles: `claude/referencias_corpus_textual.bib` (Parte 1 e Parte 7, FNET, 87 entradas; em 29/11 entraram Fellegi e Sunter 1969, Tromp et al. 2011, Zhu et al. 2015, Li et al. 2011, Collins et al. 2015 e Moreno-Torres et al. 2012) e `claude/referencias_corpus_textual_p2.bib` (Partes 2 a 6, notícias e índice de mercado, 95 entradas; de 27 a 29/11 entraram as da proposta CD07b-A, da moldura M3, do diagnóstico r4, incluídas as RFC 3987 e 3490 da revisão 1.0.4, as da lista provisória (Schonfeld e Shivakumar 2009, Cochrane Handbook 5.1 e MECIR), a da revisão 1.1.0 do coletor (Nosek et al. 2018) e as da proposta da revisão 1.2.0 (Cho et al. 1998, Olston e Najork 2010 e o protocolo do sitemaps.org)). Em LaTeX: `\bibliography{referencias_corpus_textual,referencias_corpus_textual_p2}`.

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
  - **27/11 a 29/11, em resumo** (detalhes, números, sha256 e decisões nos registros P4, P5 e P6, seções N8q a N8av):
    - **CD07b-A:** quatro molduras de descoberta (M1 Common Crawl com DuckDB 1.5.6 instalado no `.venv_gilberto`; M2 buscador; M3 literatura; M4 CD07a); triagem com 117 hosts; diagnóstico r4 (revisões 1.0.0 a 1.0.4) e rodada única do r4c; regra G1a. **Lista v1.1 congelada** (`registros/2026-11-28/cd07b_descoberta_v1_1/`): 23 fontes novas, 26 no total;
    - **coletor 1.1.0** (062a3fb4…) e configurações v3, v4 e v5: índices v2 (19 fontes), v3 (4 fontes) e `v3_rep` (repetição H1a do acionista, que fechou com 78 de 100 arquivos de sitemap);
    - **fase 1 encerrada:** 41.473 itens na janela; 22.942 ligados a FII; 292 de 346 FIIs com notícia; mediana 12; 48 na meta de 200 com o FNET. A estimativa do statusinvest no r4 estava inflada (1.897 reais contra 9.486);
    - **fase 2:**
      - proposta da revisão 1.2.0 (`claude/proposta_cd07b_rev120_fase2_v1.md`), aprovada com "ok" às 8h56 de 29/11: F1a (42.484 páginas, janela e `lastmod` "depois"), F2a (ordem sorteada com semente fixa), F3a (retomável, até 2 passadas a mais, com 12 h de intervalo) e F4a (V-N6 com 60 páginas estratificadas e marcas automáticas);
      - passo 1 instalado às 9h14 (trafilatura 2.4.0, htmldate 1.11.0 e dependências; charset-normalizer de 3.5.2 para 3.5.3; `registros/2026-11-29/cd07b_fase2_passo1/`);
      - **coletor 1.2.0 entregue às 9h50** (`registros/2026-11-29/cd07b_v120/`; script b11ae1a5…; roteiro `rodar_cd07b_fase2.sh` 18c098a8…), com os subcomandos `coletar` e `extrair`. Self-test 201 no VM (202 esperadas no WSL); 24 mutações pegas;
      - **9h44: instalação e prévia ok** (N8aw): self-test 202; a 1.1.0 está em `archive/CD07b_R110_20261129/`; 50 de 52 páginas com 200 (1 falha de rede no capitalizo, repetível; 1 ciclo de redirecionamento no exame, que é final); extração com título, texto e data nas 50; estimativa de cerca de 15,5 h e cerca de 1,9 GB de WARC;
      - **9h55: coleta liberada. 9h56: coleta iniciada pelo usuário** (`rodar_cd07b_fase2.sh coletar`, cerca de 16 a 18 h, com o computador ligado). Aguardando a tela final. A página da V-N6 e o roteiro do `extrair` ficam para depois da coleta;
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
  - **próximo passo: o usuário inicia o `coletar`** (cerca de 20 h). Depois: as decisões redigidas e os casos R3 para aprovação, com a evidência do FNET, e o CD04 2.1.0 durante os downloads;
  - **frase de retomada:** "Retomar FNET: escala para os 346".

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
3. No script 25: tratar o texto com letras espaçadas ("P E R G U N T A S"; item 46 da rodada 2) e remover os caracteres invisíveis (U+200C e semelhantes), que aparecem nos títulos do fiis.com.br (N8aw).
4. Escolha do modelo do 26 e revisão do 27.
5. Kappa da V2 com segundo rotulador, opcional, com o orientador.
6. P19: auditoria dos 87 ISINs com mais de um CNPJ no script 03.
7. P1–P18.
8. Cópia de segurança de `data/text_corpus/raw/`. Fica mais importante com a escala do FNET (de cerca de 3,4 GB para cerca de 60 GB).
9. Escala do FNET para os 346 FIIs: cerca de 30 mil páginas de OCR, ou cerca de 2,5 h com 12 processos. **Passou a ser prioritária (20/11):** é a maior parte da meta de 200 documentos por FII e condição para o dataset da qualificação. **Em 29/11:** proposta aprovada ("ok", 10h47), CD03 1.4.0 entregue (14h10) e instalada no WSL (18h13); a conferência da regra J1a falhou no KISU11; K1a aprovada (18h23) e revisão 1.4.1 entregue (18h45); o self-test dela falhou no WSL por um erro no `aprovar` (18h37), e a revisão 1.4.2 foi entregue, instalada e rodou as identidades (18h42, reprodução de 2 de 2); falta coletar, aprovar as decisões e entregar o CD04 2.1.0 (Parte 7 do registro, seções 7.4 a 7.7).
