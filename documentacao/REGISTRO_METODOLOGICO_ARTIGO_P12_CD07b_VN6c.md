# Registro metodológico para o artigo — Parte 12: CD07b a partir da V-N6c (desde 01/12/2026, 16h05)

- **Atualizado em:** 04/12/2026, 08h48 (N8di: CD25 1.1.1 instalada; `cd25_v2` e `cd25_cobertura_v2` publicadas, iguais à v1 fora dos nomes). Antes: 03/12/2026, 22h30 (N8dh: "ok NM1a" e CD25 1.1.1 entregue). Antes: 03/12/2026, 22h08 (N8dg: origem do "59" e opções NM1a e NM1b para os nomes). Antes: 03/12/2026, 22h05 (N8df: V-N2 gravada, APROVADA). Antes: 03/12/2026, 21h58 (N8de: V-N2 rotulada; contagem prévia do Claude, observações do usuário e erro do nome do RBVA11). Antes: 03/12/2026, 16h00 (N8dd: `cd25_cobertura_v1` publicada: V-N8 259/192/151, V-N4 0,1%, V-N1 41,3%). Antes: 03/12/2026, 15h55 (N8dc: V8' e V9' aprovadas). Antes: 03/12/2026, 15h48 (N8db: CD25 1.1.0, modo `cobertura`, entregue). Antes: 03/12/2026, 14h22 (N8da: "ok DT1"). Antes: 03/12/2026, 14h15 (N8cz: datas, opções DT1 e DT2). Antes: 03/12/2026, 14h02 (N8cy: dúvida sobre a P2 da V-N2, respondida pela definição da página). Antes: 03/12/2026, 13h55 (N8cx: datas gravadas, `cd07b_datas_v1`, e decisões V1a × D1 e das 65 anteriores). Antes: 03/12/2026, 13h45 (N8ct: terceira rodada das datas, 0 incompletas; N8cw: `cd25_v1` publicada e retrato das páginas com vários fundos). Antes: 03/12/2026, 13h32 (N8cu: tela da instalação do CD05 v3, 374 verificações no WSL). Antes: 03/12/2026, 13h10 (N8ct: segunda rodada das datas, com 3.934 incompletas; N8cu: `cd05_v3` publicada; N8cv: Parte B do 25, `cd25_vincular_fii.py` 1.0.0, entregue). Antes: 03/12/2026, 12h42 (N8ct: prévia da nova rodada das datas parada por 503 do Wayback). Antes: 03/12/2026, 12h00 (N8cs: "ok M1" e CD05 v3 1.0.1 entregue; N8ct: coleta das datas 1.0.2 concluída com 17.191 incompletas). Antes: 03/12/2026, 11h20 (N8cr: prévia do CD05 v3, V-E0 aprovada e parada pela estimativa de memória). Antes: 03/12/2026, 11h06 (N8cq: Parte A do 25 implementada, `cd05v3_fnet_346.py` 1.0.0). Antes: 03/12/2026, 10h35 (N8cp: páginas com vários fundos, Z8 e aprovação da proposta do 25). Antes: 03/12/2026, 10h25 (N8co: S4b avaliada, limiar 0,7 validado). Antes: 03/12/2026, 08h35 (N8cn: o que adiantar sem o orientador, S4b ainda sem rótulos e proposta do script 25). Antes: 02/12/2026, 23h27 (N8cm: estimativa da cobertura por FII contra a meta de 200). Antes: 02/12/2026, 19h05 (N8cl: S5 gravada). Antes: 02/12/2026, 18h50 (N8ck: "ok R1", 1.0.2 das datas entregue e rótulos da S5 recebidos). Antes: 02/12/2026, 18h35 (N8cj: plano da sonda, proposta R1 e revisão 1.0.2 das datas). Antes: 02/12/2026, 18h15 (N8ci: coleta da 1.0.1 iniciada, estimativa de cerca de 20 h e pedido de via mais rápida). Antes: 02/12/2026, 17h55 (N8ch: instalação da 1.0.1, prévia parada na sonda e diagnóstico). Antes: 02/12/2026, 17h35 (N8cg: prévia lenta, "ok O1" e revisão 1.0.1 das datas). Antes: 02/12/2026, 10h05 (N8cf: "U1 e B ok", desvio da E2 e entrega do `cd07b_datas.py` 1.0.0). Antes: 02/12/2026, 07h50 (N8ce), 07h32 (N8cb a N8cd) e 01/12/2026, 21h05.
- **Relação com as outras partes:** continua a Parte 11 (`claude/registro_metodologico_artigo_p11_cd07b_vn6b.md`, N8bh a N8br), que chegou perto do tamanho de uma leitura inteira. A numeração continua (N8bs em diante). Segue as regras de governança da seção 1 da Parte 1.
- **Bibliografia:** `referencias_corpus_textual_p2.bib`. Entradas novas nesta parte: [kohlschutter2010boilerplate], [dodge1959sampling], [iso28592_2017] e [nist_handbook_double] (N8bv); [alonso2013duplicate] e [dwork2015reusable] (N8cb); [ball1988eventdate], [lakens2024deviate] e [willroth2024bestlaid] (N8cd); [xiang2022targetfin], [consoli2022figas], [passonneau2014cmd] e [gawronsky2026ccfinance] (N8cn).
- **Citações:** no formato `[chave]`.

---

## N8bs. V-N3': diagnóstico de rede (01/12/2026, 16h05 a 16h11)

**Testes do usuário:**
- **No WSL:**
  - `getent ahosts web.archive.org` deu 207.241.237.3 (o endereço resolve certo);
  - `curl -4` no robots.txt deu tempo esgotado em 20 s (código 000);
  - `curl -6` deu "Could not resolve host": o site não tem endereço IPv6, então o IPv6 não é a causa;
  - archive.org respondeu 200 em 0,74 s e google.com respondeu 200 em 0,62 s.
- **No Chrome do Windows:** web.archive.org/robots.txt deu `ERR_CONNECTION_TIMED_OUT`.
- **No celular, só com dados móveis (16h11):** o site respondeu, com 404 no robots.txt.

**Leitura do Claude:**
- o bloqueio é do caminho entre a rede de casa e o endereço do Wayback. Não é do WSL nem do script, e já existia na CD07a (15/11), antes de qualquer consulta do projeto;
- **duas causas possíveis, que não dá para separar daqui:**
  - bloqueio do endereço de casa pelo próprio Internet Archive, que em 15/09/2026 admitiu bloquear usuários por engano e pediu contato por e-mail com sistema, navegador e endereço [ia2026access];
  - bloqueio na operadora, que expira a conexão mesmo com o nome resolvendo certo;
- **robots.txt com 404:** o script trata como ausência de restrição (convenção do protocolo [rfc9309_robots]) e trata 401 e 403 como proibição. O Claude conferiu isso no código da 1.0.0 (função `conferir_robots`).

**Caminho indicado ao usuário:**
- rodar o `coletar` com o notebook ligado ao roteador do celular, em cerca de 2 a 2,5 h, a 1 pedido a cada 5 s;
- pedido de liberação ao Internet Archive, opcional; o e-mail seria escrito pelo Claude e enviado pelo usuário.

O registro deixa explícito que o script se identifica pelo user-agent, respeita o robots.txt e o ritmo, e que o bloqueio é anterior ao projeto. **Situação às 18h00:** coleta ainda não rodada.

**O que a V-N3' coleta** (explicação pedida pelo usuário às 16h20; aqui para a redação do artigo): é a conferência das datas de publicação com uma fonte independente do portal, o Wayback. Nenhuma notícia nova entra no corpus. Para cada uma das 200 notícias, o script busca:
- a primeira cópia do endereço (E1);
- o título dessa cópia (D5);
- as cópias da página inicial e das listagens entre D − 1 e D + 7 que trazem o link (E2).

Ficam guardadas só as datas das cópias e algumas páginas arquivadas, no cache do WSL.

## N8bt. V-N6c: resultado (01/12/2026, 17h35 a 17h48)

**Sequência:**
- **17h35:** o usuário mandou o CSV de rótulos (`cd07b_vn6c_rotulos.csv`). O Claude fez uma contagem prévia, que não vale como registro: 46 de 60 no escopo principal (0,767; Wilson de 0,646 a 0,856), REPROVADA. O CSV tem trechos de notícia nas observações, e o Claude não o guardou.
- **Ainda às 17h35:** o Claude apontou 3 rótulos que pareciam contrariar a definição da página: 008 (moneytimes, "Disclaimer", aviso legal pela regra de 8h20), 081 (suno, quadro "O que é o IFIX") e 096 (suno, lixo sem observação). Disse que, mesmo corrigidos 008 e 081, o resultado seria 48 de 60, ainda reprovado.
- **17h45:** o usuário mandou uma segunda versão. Mudaram 6 itens:

| Item | Fonte (estrato) | Mudança | Base pela definição |
|---|---|---|---|
| 008 | moneytimes (principal) | lixo sim → não | aviso legal não é lixo (regra de 8h20) |
| 081 | suno (principal) | lixo sim → não | quadro explicativo não está na lista de lixo |
| 096 | suno (principal) | lixo sim → não | rótulo sem observação, revisto pelo usuário |
| 016 | infomoney (extra) | lixo não → sim | divulgação do programa do portal no YouTube é propaganda |
| 026 | monitordomercado (principal) | lixo sim → não, nota "Mais sobre FII?" apagada | **contra a definição:** "Mais sobre…" é chamada |
| 037 | acionista (principal) | lixo já era "não"; a nota que descrevia a propaganda do "Filtro Avançado" foi apagada | **contra a definição e incoerente** com 007 e 013 (mesma propaganda, marcadas como lixo) |

- **Recomendação do Claude (17h45):** marcar 026 e 037 como lixo (48 de 60). Ele avisou que rótulo revisto depois de uma contagem prévia só se sustenta com motivo pela definição.
- **17h48: `avaliar` gravado** com a segunda versão, sem mudar 026 e 037.

**Resultado oficial** (`staging/cd07b_vn6c`; espelho `registros/2026-12-01/cd07b_vn6c/`, conferido; rótulos com sha256 `7cbf7255…`; amostra `163bc665…`):
- **principal: 50 de 60 (0,833; Wilson de 0,720 a 0,907). V-N6c: REPROVADA** (critério: proporção ≥ 0,90 e Wilson inferior ≥ 0,80);
- motivos no principal: lixo 10, dos quais 2 também "não é notícia" (páginas de vídeo do daytradebrasil que ficaram no escopo principal); incompleto 0; título errado 0;
- por fonte, falhas no principal:

| Fonte | Ok | Participação no principal |
|---|---|---|
| acionista | 2 de 4 | 7,06% |
| orionresearch | 0 de 2 | 2,50% |
| daytradebrasil | 0 de 2 | 1,75% |
| clubefiinews | 1 de 2 | 3,48% |
| infomoney | 3 de 4 | 8,53% |
| nordinvestimentos | 0 de 1 | 1,08% |
| capitalizo | 0 de 1 | 1,01% |

  As outras 19 fontes tiveram tudo ok;
- estimativa ponderada pelo volume das fontes (descritiva): 0,863;
- **extras:** capitalizo 0 de 5 e daytradebrasil 0 de 5, que voltam como decisão; infomoney 4 de 5; investidor10 4 de 5;
- **subcorpus vídeo:** 9 de 30 com notícia aproveitável (0,30; Wilson de 0,167 a 0,479); capitalizo 5 de 5, daytradebrasil 4 de 25. Pela regra fixada antes ("mais de 30%"), a L2c não volta como decisão.

**Sensibilidade (Claude):** com 026 e 037 como lixo, pela definição, seriam 48 de 60 (0,80). A conclusão (REPROVADA) não muda com nenhuma das versões. **Desvio a relatar:** os rótulos foram revistos depois da contagem prévia do Claude. Quatro mudanças têm base na definição (uma delas, a 016, piorou o resultado); duas (026 e 037) não têm motivo registrado.

**O que sobrou de lixo** (pelas observações, lidas pelo Claude sem guardar):
- **propaganda do próprio portal no fim da notícia:** Clube Acionista e "Filtro Avançado dos FIIs", carteira recomendada da Orion Research, ferramenta do Clube FII, MBA e programa da InfoMoney, "Vídeo do Dia", "Artigo do Dia" e "Notícia do Dia" do Capitalizo com a assinatura "Tiago";
- **chamadas que os padrões da L1a não pegam:** "Mais matérias", "Mais sobre FII?", "clique aqui/abaixo";
- **páginas de vídeo do daytradebrasil no escopo principal** (sem a marca `com_video`).

**Decisão do usuário:** L-A, às 17h53. A proposta e a implementação estão na N8bv.

## N8bu. Duplicatas entre sites: script 1.0.0 entregue (01/12/2026, 17h19 a 17h50)

**Pedido do usuário (17h19):** "Tem alguma coisa que voce ir adiantando agora, enquanto eu finalizo a avaliacao das noticias?" O Claude escolheu o item S, já aprovado (S1 + S2a, 10h18), que não dependia de decisão nova.

**Achado antes de escrever, na tabela sem texto da v4:**
- **no escopo principal, 24 dos 76 grupos de cópias exatas têm todas as cópias no mesmo minuto;** 208 instantes repetidos somam 433 páginas;
- pela regra aprovada ("mesma data e hora formam um lote, como no CD02"), essas cópias não seriam comparadas entre si;
- `available_at` é sempre a data de publicação + 7 dias (41.298 de 41.298), então ordenar por uma ou pela outra dá o mesmo;
- só 7 páginas têm hora 00:00:00, o que afasta datas sem hora.

**Decisão pedida (S3):**
- **S3a:** como aprovado; as cópias do mesmo minuto ficam sem marca e contam em dobro no sinal;
- **S3b (recomendada):** comparar também dentro do lote, com a original escolhida pela ordem (fonte, endereço). Não há olhar para o futuro, porque as páginas do lote ficam disponíveis no mesmo instante.

O script faz as duas opções (`--lote`). O roteiro usa a S3a até a resposta.

**Entrega** (`registros/2026-12-01/cd07b_dup_v100/`, conferida com `sha256sum -c`; lista `SHA256SUMS` 5b9ec490…):
- `cd07b_dup.py` 1.0.0 (35cbdab9…), com os modos `calcular`, `sortear`, `avaliar` e `--self-test`;
- `rodar_cd07b_dup.sh` (49e2181e…), com os modos `instalar`, `calcular`, `sortear`, `abrir` e `avaliar`;
- `INSTRUCOES_CD07b_DUP.md` e `testes/`.

**Método implementado** [broder1997resemblance; broder2000minwise; theobald2008spotsigs]:
- 5-shingles do corpo (NFKC, minúsculas, dígitos → 0); MinHash com 128 funções; LSH com 32 faixas de 4; Jaccard exato nos candidatos;
- chance de um par virar candidato: 1 − (1 − J⁴)³²; 0,873 em J = 0,5 e 0,9999 em J = 0,7;
- só com o passado; escopos principal e vídeo separados;
- cada página aponta para a anterior mais parecida, e a original é a raiz da cadeia;
- tabelas sem texto, com os pares de Jaccard ≥ 0,3 e as marcas nos limiares 0,5 e 0,7.

**Auditoria S2a:**
- até 20 pares por faixa (0,3–0,5; 0,5–0,7; ≥ 0,7), sorteados do par anterior mais parecido de cada página do escopo principal, com semente 20261203;
- página cega: ordem e lado sorteados, sem site, data nem semelhança;
- "mesma notícia?" sim, não ou incerto; incerto conta como não;
- limiar: 0,5 se as faixas 0,5–0,7 e ≥ 0,7 tiverem precisão ≥ 0,90; se não, 0,7; se ≥ 0,7 também falhar, nenhum limiar e nenhuma marca publicada;
- a chave (Jaccard e faixa de cada par) e a página ficam só no WSL.

**Detalhes de implementação comunicados ao usuário:**
1. **MinHash com (a·x + b) mod (2^61 − 1), com a e b em toda a faixa** e o produto feito em duas partes, para não estourar 64 bits. A primeira versão (a < 2^31) teve desvio da estimativa 1,5 vez o teórico: 0,061 contra 0,040 em 400 pares. A versão entregue teve 0,041 contra 0,040, e o self-test confere viés e variância.
2. Só o corpo da notícia, sem o título, porque os portais reescrevem títulos.
3. Cópias dentro do mesmo site também são marcadas; o resumo separa mesma fonte de outra fonte.
4. Medida só descritiva: o Jaccard sem trocar os dígitos, para contar as marcas que só existem pela troca de dígitos (boletins diários iguais com outros números). A auditoria cega mostra se isso derruba a precisão.
5. Trava: o `calcular` só roda com a V-N6c gravada e aprovada. **Com a V-N6c reprovada, a entrada e essa trava serão ajustadas conforme a decisão sobre a limpeza.**

**Testes:**
- self-test com 62 verificações, entre elas força bruta contra o LSH, limites das faixas, regra de decisão (17 de 20 reprova; 18 de 20 passa), escape do texto na página e `node --check`;
- mutações: 20 de 20 pegas;
- ensaio do roteiro num projeto falso: 19 de 19;
- página aberta no Chromium: navegação, respostas guardadas depois de recarregar e CSV baixado, sem erro de JavaScript;
- corpus sintético de 41.298 páginas: cerca de 70 s por passada e 0,5 GB de memória.

**Situação:** não instalado. Espera a decisão S3 e a V-N6d. Pela proposta 103 (item 6), a entrada passa para a v5 e a trava passa a exigir a V-N6d aprovada.

## N8bv. Limpeza 1.0.3 (L-A) e V-N6d em duas etapas (01/12/2026, 17h53 a 19h15)

**Escolha do usuário (17h53):** "L-A. Mas com menos páginas para analisar, caso seja possível." O Claude registrou como escolha de direção, não como aprovação.

**Proposta** (`claude/proposta_cd07b_limpeza_103_v1.md`, 18h10):
- **P1a:** capitalizo e daytradebrasil saem do escopo principal para o novo escopo `secundario`. São 1.067 páginas (391 e 676), 2,8% do principal. Ficam no corpus, fora do dataset de sentimento;
- **P2a:** 14 âncoras fixadas antes de qualquer contagem: 9 de cauda, por fonte, e 5 de chamada, em linha curta de qualquer fonte. Um diagnóstico só de leitura aplica dois critérios de aceitação, sem nova rodada de escolha:
  - (i) pelo menos 90% dos acertos começam nos últimos 40% do texto;
  - (ii) a mediana do que sairia é de no máximo 20% da página;
- **trava por página:** se o corte passaria de 35%, a página fica sem corte e marcada;
- **P3a:** V-N6d com 60 páginas novas do principal, num plano de amostragem dupla [dodge1959sampling; iso28592_2017; nist_handbook_double]:
  - etapa 1, com 30 páginas: aprova com 29 ou 30 ok, reprova com 6 ou mais falhas;
  - etapa 2, nos outros casos: o critério com as 60 (pelo menos 55 ok);
  - pela binomial exata, a chance de aprovar uma limpeza com 80% de páginas ok sobe de 0,012 (60 de uma vez) para 0,020;
  - o número médio de páginas fica entre 31 e 52, contra 110 na V-N6c;
- **fundamento:** [alassi2013template] (Information Sciences) e [kohlschutter2010boilerplate]. Nada achado em outros periódicos Elsevier sobre planos duplos em conferência de anotação. Nenhum preprint citado.

**Aprovação:** "ok P1a, P2a e P3a", às 18h42. A S3 das duplicatas não veio na resposta e continua pendente.

**Diagnóstico 1.0.0** (`cd07b_diag_l3.py`, sha256 e50f32f5…; entregue logo depois da aprovação, em `registros/2026-12-01/cd07b_l3_diag_v100/`):
- só leitura e só contagens, sem texto;
- a definição das âncoras é conferida por um sha256 próprio (67fee9e1227a…);
- **testes:** self-test com 32 verificações; mutações 14 de 14 pegas; ensaio do roteiro 8 de 8.

**Resultado do diagnóstico** (rodado pelo usuário às 18h54 e gravado em `staging/cd07b_l3_diagnostico`; espelho `registros/2026-12-01/cd07b_l3_diagnostico/`; entrada: parquet da v4 com sha256 a415621d…):
- **P1a:** capitalizo 391 e daytradebrasil 676; o principal passa a ter 37.601 páginas;
- **âncoras aceitas, 4 de 14:**

| Âncora | Páginas | Nos últimos 40% | Corte: mediana | Corte: p90 | Na trava |
|---|---|---|---|---|---|
| acionista_estrategia | 1 | 100% | 12,3% | 12,3% | 0 |
| orion_carteira | 279 | 100% | 9,0% | 12,4% | 0 |
| infomoney_programa | 88 | 95,5% | 6,8% | 17,2% | 4 |
| chamada_mais_sobre | 78 | 100% | 1,2% | 1,7% | 0 |

- **âncoras recusadas:**

| Âncora | Páginas | Nos últimos 40% | Corte: mediana | Motivo |
|---|---|---|---|---|
| acionista_mais_materias | 2.601 | 0,7% | 78,7% | (i) e (ii) |
| acionista_clube | 1.566 | 80,9% | 28,3% | (i) e (ii) |
| acionista_filtro | 99 | 92,9% | 24,0% | (ii) |
| clubefii_ferramenta | 45 | 75,6% | 13,1% | (i) |
| infomoney_mba | 11 | 18,2% | 77,9% | (i) e (ii) |
| nord_clique | 1 | 100% | 32,9% | (ii) |
| chamada_mais_materias | 2.601 | 0,7% | 0,7% | (i) |
| chamada_clique_acesse | 2 | 50% | 1,8% | (i) |

  chamada_confira_aqui e chamada_confira_link não tiveram acertos.

**Leitura do Claude (cerca de 19h, comunicada ao usuário):**
- os critérios protegeram a notícia: as âncoras recusadas cortariam muito texto ou começariam o corte no meio da página;
- a propaganda do Clube Acionista, do "Filtro Avançado" e da ferramenta do Clube FII continua no texto;
- **estimativa grosseira, feita com poucas páginas, a partir das 10 falhas da V-N6c:**
  - 3 somem com a P1a e 2 com a âncora da Orion; a da InfoMoney talvez também;
  - devem sobrar cerca de 4 (acionista 2, Clube FII 1, Nord 1);
  - isso dá 92% a 94% de páginas ok e, pelo plano P3a, chance de aprovar entre 0,67 e 0,86 (binomial exata: 0,674 com 92% e 0,861 com 94%);
- **observação para o artigo:** a linha "Mais matérias" do acionista está no começo da página em 99% dos acertos. O critério (i) foi pensado para corte de cauda, mas também barrou a remoção dessa linha sozinha, que tiraria só 0,7% do texto. Pela proposta não houve nova escolha. Fica como limitação, e a V-N6d mede o efeito.

**Implementação** (`registros/2026-12-01/cd07b_l3_v103/`, entregue às 19h12 e conferida com `sha256sum -c` no espelho):
- `cd07b_limpar_v5.py` 1.0.3 (sha256 b361bed7…), de `cd07b_textos_v4` para `cd07b_textos_v5`; a v4 não muda;
- `cd07b_vn6d.py` 1.0.0 (40b5ec1b…);
- `rodar_cd07b_l3.sh` (353a901c…), com os modos `instalar`, `limpar`, `sortear`, `abrir` e `avaliar`;
- `INSTRUCOES_CD07b_L3_V103.md` e `testes/`.

**Escolhas de implementação** (comunicadas ao usuário):
1. **Trava por página.** Age com corte acima de 35% (proposta) e também quando a página ficaria com menos de 200 caracteres, como na L1a e no diagnóstico já gravado. A V-E2e não publica nada se mais de 1/3 das páginas candidatas de uma fonte cair na trava, como na V-E2d.
2. **Séries de um único FII.** A proposta diz que elas "nunca são cortadas". A limpeza usa a lista de linhas protegidas da 1.0.1 (R2a), conferida pelo sha256 do manifesto da v3. São 2 linhas, ambas do orionresearch. Essas linhas nunca saem e nunca servem de início de corte. O diagnóstico não usou a lista, então os cortes reais são iguais ou menores que os que ele mediu.
3. **V-E2e.** Além das conferências da V-E2d:
   - séries de um único FII mantidas;
   - nenhuma página alterada com corte acima de 35% ou com menos de 200 caracteres;
   - nenhuma âncora aceita sobrando no texto fora das páginas na trava;
   - escopo mudado só pela P1a;
   - definição das âncoras igual à do diagnóstico, pelo sha256, e diagnóstico feito sobre a mesma v4.
4. **Cobertura da P1a.** A proposta pede a cobertura por FII. A limpeza conta as páginas do principal por código no formato de FII (4 letras e 11 a 14, no endereço, no título e no texto), antes e depois da P1a, em `cd07b_p1a_cobertura_codigos.csv`, sem texto. O formato também pega units de ações. É uma medida descritiva.
5. **Script da V-N6d.** A proposta falava em `cd07b_vn6.py` 1.3.0. O script é novo, para a V-N6c 1.2.0 continuar como foi usada. Ele mantém o critério, o algoritmo de alocação (1 por fonte e o resto pelos maiores restos) e o lembrete, sem as partes de vídeo.
6. **Sorteio.**
   - **Semente:** 20261204, fixada antes.
   - **Fora da amostra:** as páginas das três amostras anteriores (V-N6, V-N6b e V-N6c), de todos os estratos.
   - **Ordem:** as 60 são embaralhadas e a etapa 1 fica com os itens 001 a 030. Por isso a etapa 1 é uma subamostra aleatória da amostra estratificada, como previsto na proposta.
7. **Etapa 2.** A página só é gerada quando a etapa 1 manda continuar, depois de conferir de novo a v5. O resultado final fica em `staging/cd07b_vn6d/cd07b_vn6d_resumo.txt`, na linha "V-N6d: APROVADA" ou "V-N6d: REPROVADA".

**Testes** (contêiner do Claude):
- self-test da limpeza com 57 verificações, entre elas:
  - trava pelos 35% e pela sobra mínima;
  - séries de um único FII antes e dentro do corte;
  - casos da V-E2e que devem reprovar;
  - cobertura da P1a;
- self-test da V-N6d com 49 verificações. Ele refaz a tabela de características operacionais da proposta (6 linhas, com tolerância de 0,0006 na chance de aprovar e de 0,06 no número médio de páginas) e cobre as três saídas da etapa 1;
- **mutações: 55 de 55 pegas** (33 na limpeza e 22 na V-N6d). Na primeira rodada escaparam 4, e foram acrescentados testes:
  - trava só pelos 35%;
  - limiar de proporção que só vale sozinho com n grande;
  - semente;
  - etapa 2 sem a etapa 1 mandar continuar;
- ensaio do roteiro num projeto falso: 21 de 21;
- páginas das duas etapas no Chromium sem tela: 20 de 20. Cobre navegação, respostas guardadas depois de recarregar, CSV baixado que passa no `avaliar`, texto mostrado sem rodar scripts e quadro sem scripts.

**Situação às 19h15:** entregue, sem instalar. Próximo passo do usuário: `instalar` e `limpar`.

## N8bw. Limpeza 1.0.3 instalada e `cd07b_textos_v5` publicada (01/12/2026, 19h12 a 19h17)

**Instalação:** self-tests com 57 e 49 verificações, aprovados na cópia do espelho e na instalada. O ambiente tem Python 3.12.3, lxml 6.1.3, pandas 3.0.5 e pyarrow 25.0.1.

**Prévia (19h13, 68 s) e gravação (cerca de 19h16, 75 s):** publicada em `staging/cd07b_textos_v5`. As tabelas sem texto estão no espelho, em `registros/2026-12-01/cd07b_textos_v5/`, conferidas pelo Claude com `sha256sum -c`. Manifesto:
- revisão 1.0.3, V-E2e aprovada, 42.315 páginas;
- escopos principal, secundário e vídeo;
- entrada: parquet da v4 com sha256 a415621d…; manifesto do diagnóstico b2d695d8…;
- âncoras com sha256 67fee9e1227a…; script b361bed7…; coletor b11ae1a5….

**Resultado:**
- **P1a:** 1.067 páginas passam para o escopo secundário (capitalizo 391, daytradebrasil 676); o principal passa de 38.668 na v4 para 37.601 na v5;
- **P2a:** 446 páginas com âncora aceita; 442 com remoção e 4 na trava (todas da InfoMoney, 4 de 88);
  - linhas removidas: 390 de cauda e 78 de chamada;
  - 94.470 caracteres removidos, de 108.458.063 do principal (0,09%);
  - nenhuma linha protegida caiu dentro de um corte. As 2 linhas das séries de um único FII não estavam em zona de corte;
- **por fonte:**

| Fonte | Páginas com remoção | Na trava | Linhas (cauda/chamada) | Caracteres da fonte |
|---|---|---|---|---|
| orionresearch | 279 | 0 de 279 | 280/0 | 2,73% |
| infomoney | 84 | 4 de 88 | 108/0 | 0,19% |
| monitordomercado | 78 | 0 de 78 | 0/78 | 0,30% |
| acionista | 1 | 0 de 1 | 2/0 | 0,0% |

- **campos recalculados:** 442 páginas com sha256 novo (exatamente as com remoção); marca F4a em 0 páginas na v4 e 0 na v5;
- **V-E2e:** as 11 conferências aprovadas.

**Cobertura da P1a por código no formato de FII** (`cd07b_p1a_cobertura_codigos.csv`):
- 1.424 códigos aparecem no principal da v4, e 166 perdem páginas;
- 3 ficam sem página no principal: CALR11 (1 página), CPLE11 (6) e XYWZ11 (1). Nenhum deles está entre os 346 FIIs elegíveis da `cd03_v2`: CPLE11 é a unit de uma ação, e XYWZ11 parece código de exemplo;
- **conferência do Claude contra os 346 FIIs** (tabela de identidade da `cd03_v2`, sem texto):
  - 107 FIIs elegíveis perdem alguma página;
  - **nenhum fica sem página no principal;**
  - perda mediana de 0,4% das páginas de cada FII, e máxima de 7,1%;
  - o menor caso é o RCFA11, que passa de 14 para 13 páginas.

**Leitura:** a limpeza fez o que a proposta e o diagnóstico previam, com efeito pequeno e localizado. Pela N8bv, a propaganda do Clube Acionista e da ferramenta do Clube FII continua no texto, e a V-N6d mede o efeito disso.

**Próximo passo:** `sortear` e a etapa 1 da V-N6d (30 páginas).

## N8bx. V-N6d: sorteio, etapa 1, conferência das marcas, regra do rótulo de seção e aprovação (01/12/2026, 19h18 a 19h54)

**Sorteio (19h18; `staging/cd07b_vn6d_amostra`; espelho conferido; amostra c33f77f6…; manifesto da v5 48f79c16…):**
- **população:** 37.393 páginas do principal da v5, sem as 208 das amostras da V-N6, da V-N6b e da V-N6c;
- **amostra:** 60 páginas em 24 fontes, com semente 20261204. Por fonte, com as da etapa 1 entre parênteses: fiis 12 (7), suno 7 (3), moneytimes 5 (3), acionista 4 (2), infomoney 4 (1), fundsexplorer 3 (2), clubefiinews 2 (2), empiricus 2 (1), exame 2 (1), investidor10 2 (1), orionresearch 2 (1), nordesteinvesting 2 (0), statusinvest 2 (0), e 1 cada para outras 11 fontes;
- a etapa 1 (itens 001 a 030) cobriu 17 das 24 fontes.

**Etapa 1, rótulos do usuário (19h36; CSV com sha256 8d463ae0…; 30 itens):**
- 29 de 30 ok;
- a única falha é o item 020 (acionista), "não é notícia", com a observação do usuário: conteúdo bloqueado por cadastro;
- o CSV não tem trecho de notícia; o Claude não o guardou.

**Cuidado do Claude (19h38):**
- todas as 30 foram marcadas "sem lixo", inclusive páginas das fontes cujas marcas de propaganda foram recusadas no diagnóstico (acionista, Clube FII, Nord e InfoMoney);
- com 29 de 30, uma página com lixo mudaria o resultado;
- **conferência só de leitura (19h40)**, rodada pelo usuário com o diagnóstico instalado (e50f32f5…). Ela aplicou as 14 âncoras fixadas na proposta ao texto da v5 dos 30 itens, sem mostrar texto. Resultado: **só o item 015 (acionista) tinha uma marca**, a linha "Mais matérias", a 9% do texto. Nenhuma página tinha a propaganda do Clube Acionista, do "Filtro Avançado", do Clube FII, do MBA ou da Nord.

**Discussão sobre o item 015:**
- **19h41:** o Claude leu a linha, pela definição da página, como menu ou chamada (lixo), lembrando que na V-N6c "Mais matérias" apareceu nas observações como lixo;
- **19h43:** o usuário: "é como se fosse um subtítulo para apresentar chamadas de outras matérias". O Claude recomendou lixo;
- **19h46:** o usuário gravou a etapa 1 com o 015 como lixo (CSV 94a92ad7…): **28 de 30 (0,9333; Wilson de 0,7868 a 0,9815; ponderada 0,9203), CONTINUAR**, em `staging/cd07b_vn6d_etapa1`. A página da etapa 2 foi gerada em `staging/cd07b_vn6d_etapa2_pagina` e não foi usada;
- **19h47:** o usuário: "Não precisa avaliar mais. Vamos seguir com o que temos." O Claude apontou que parar muda o plano aprovado e levou as opções A (etapa 2), B (encerrar sem aprovação) e C (29 de 30 com regra explícita);
- **19h48:** o usuário esclareceu: "ela indica mais matérias a seguir, e aí vem o texto da matéria". Com isso a linha deixa de ser chamada para outra notícia e passa a ser um rótulo de seção solto, seguido do texto da própria notícia. O Claude revisou a análise:
  - caso de fronteira: ao pé da letra parece menu (lixo); pelo objetivo, são duas palavras sem conteúdo nem sentimento;
  - recomendou a A, que torna o resultado independente da leitura, e declarou a C aceitável com registro;
- **19h50: "ok C".**

**Regra aprovada (19h50), complemento da definição de lixo:** *rótulo de seção do site sozinho numa linha (como "Mais matérias"), seguido do texto da própria notícia, não é lixo.* Vale para as próximas conferências.
- **Fixada depois da contagem.** Na leitura estrita, a etapa 1 daria 28 de 30 e mandaria continuar.
- **Mudança de entendimento em relação à V-N6c:** nas observações da V-N6c, "Mais matérias" apareceu como lixo.
- **Alcance:** a linha está em 2.601 das 2.720 páginas do acionista no principal (cerca de 7% do principal). Pela regra, fica no texto. Para o artigo: é uma linha neutra, de duas palavras, sem efeito esperado no sentimento; vai declarada como limitação.

**Gravação pela regra C (19h53 e 19h54).** Para não sobrescrever o registro das 19h46, o CSV original (8d463ae0…) foi gravado numa pasta nova da etapa 1, `staging/cd07b_vn6d_etapa1_regraC` (manifesto 360e39c4…). O resultado final foi para `staging/cd07b_vn6d`. As duas pastas têm cópia sem texto no espelho, conferida pelo Claude com `sha256sum -c`.

**Resultado oficial da V-N6d:**
- **29 de 30 (0,9667; Wilson de 0,8333 a 0,9941). V-N6d: APROVADA** na etapa 1 do plano duplo (P3a: aprova com 29 ou 30);
- estimativa ponderada pelo volume das fontes (descritiva): 0,9601;
- falhas: só a 020 (acionista, não é notícia: conteúdo bloqueado por cadastro). Incompletas 0, lixo 0, título errado 0;
- por fonte: acionista 1 de 2; as outras 16 fontes da etapa 1 tiveram tudo ok.

**Sensibilidade e limitações, para o artigo:**
- **leitura estrita da definição** (015 como lixo): 28 de 30, sem aprovação na etapa 1; o plano pediria a etapa 2, que não foi feita;
- **cobertura:** 7 das 24 fontes da amostra (nordesteinvesting, statusinvest, borainvestir, bpmoney, capitalist, investnews e monitordomercado) só tinham páginas na etapa 2 e não foram conferidas na V-N6d. Nenhuma delas teve falha no principal da V-N6c. A página de monitordomercado da V-N6c (item 026) tinha a chamada "Mais sobre FII?", que a âncora aceita agora remove;
- **série de conferências:** V-N6 (51 de 60), V-N6b (47 de 60), V-N6c (50 de 60) e V-N6d (29 de 30). Entre uma e outra houve deriva do avaliador (N8bi), revisões de rótulos com e sem motivo (N8bt) e esta regra fixada depois da contagem. O conjunto vai relatado inteiro.

**Consequências:**
- a `cd07b_textos_v5` é a publicação validada do corpus de notícias, com escopo principal de 37.601 páginas;
- a deduplicação (S) passa a usar a v5 e a exigir a V-N6d aprovada (proposta 103, item 6). A troca no roteiro e a resposta à S3 foram feitas depois (N8by).

## N8by. Duplicatas: decisão S3b e roteiro 1.0.1 (01/12/2026, 19h55 a 20h05)

**Decisão S3 (19h58): "ok S3b".** Antes, o usuário escreveu só "S3b"; pela regra de aprovação ("só quando eu colocar 'aprovado' ou 'ok'"), isso não foi tratado como aprovação, e o Claude esperou o "ok".
- **S3a (texto aprovado em 10h18):** páginas com a mesma data e hora formam um lote, como no CD02, e não são comparadas entre si;
- **S3b (escolhida, recomendada pelo Claude em N8bu):** compara também dentro do lote. A original é a primeira pela ordem (fonte, endereço);
- **por quê:** na v4, 24 dos 76 grupos de cópias exatas do principal tinham todas as cópias no mesmo minuto (433 páginas dividiam o instante com outra). Pela S3a, essas cópias ficariam sem marca e contariam em dobro no sinal;
- **olhar para o futuro:** não há, porque as páginas de um lote ficam disponíveis no mesmo instante. A escolha da original dentro do lote é arbitrária mas fixa e reprodutível;
- **para o artigo:** é um desvio declarado do pré-registro N5.3 (regra do lote do CD02), decidido antes de rodar a deduplicação no corpus, com base só na contagem de cópias exatas.

**Roteiro 1.0.1 entregue (20h05; `registros/2026-12-01/cd07b_dup_v101/`; `SHA256SUMS` conferido no espelho).** O script `cd07b_dup.py` é o mesmo da 1.0.0 (35cbdab9…); só o roteiro `rodar_cd07b_dup.sh` (6c9d6c56…) e os testes mudaram:
- `LOTE=comparar` (S3b);
- entrada `cd07b_textos_v5`, passada com `--entrada` na prévia e na gravação do `calcular` (proposta 103, item 6);
- trava: o `calcular` só roda com `staging/cd07b_vn6d/cd07b_vn6d_resumo.txt` contendo a linha `V-N6d: APROVADA`. A V-N6c aprovada não basta;
- `sortear` e `avaliar` leem a entrada do manifesto do cálculo e não mudaram;
- os escopos continuam separados, agora três na v5 (principal, secundário e vídeo). A auditoria cega S2a continua só no principal.

**Testes:**
- self-test do script: 62 verificações, aprovado;
- mutações do script: 20 de 20 pegas (resultado idêntico ao da 1.0.0);
- mutações do roteiro (novas): 6 de 6 pegas: lote de volta a separado, entrada de volta à v4, trava de volta à V-N6c, trava sem exigir "APROVADA", trava sem exigir o arquivo, e `--entrada` fora da gravação;
- ensaio do roteiro num projeto falso: 23 de 23. Os itens novos conferem que a V-N6c aprovada não libera o `calcular`, que os pares do mesmo instante saem "comparados", que o manifesto registra a v5 e o lote comparar (a v4 não é lida) e que o escopo secundário só é comparado dentro dele.

**Próximo passo (usuário):** `instalar` e `calcular` (prévia, depois a gravação com SIM). Depois, `sortear`, rotular os pares às cegas e `avaliar`.

## N8bz. Duplicatas: cálculo gravado, sorteio da auditoria S2a e dúvida sobre "mesma notícia" (01/12/2026, 20h07 a 20h19)

**Instalação (cerca de 20h07):** self-test aprovado na cópia do espelho e na instalada (61 verificações no WSL, que não tem `node`; o `node --check` foi feito nos testes da entrega). Ambiente: Python 3.12.3, numpy 2.5.2, pandas 3.0.5, pyarrow 25.0.1.

**Prévia (59 s) e gravação (`staging/cd07b_dup_calculo_v1`; espelho `registros/2026-12-01/cd07b_dup_calculo/`, conferido pelo Claude com `sha256sum -c`; manifesto 27e75dff…):**
- entrada `cd07b_textos_v5` (meta 032f5479…, parquet 12ff99e5…), lote `comparar` (S3b);
- 41.298 páginas no corpus (principal 37.601, secundário 1.067, vídeo 2.630); 19 sem texto fora da comparação; 1.017 fora da janela;
- LSH: 22.921 candidatos; maior balde 67; 16.240 pares com Jaccard ≥ 0,3;
- **escopo principal:**

| Limiar | Quase duplicatas | Mesma fonte / outra fonte | Dias até a original (mediana; p90; máximo) | Só existem pela troca de dígitos | Pares do mesmo instante |
|---|---|---|---|---|---|
| 0,5 | 2.103 (5,59%) | 1.231 / 872 | 6,96; 276,04; 1.968,9 | 692 | 55 |
| 0,7 | 1.079 (2,87%) | 419 / 660 | 0,63; 75,93; 1.968,9 | 169 | 53 |

- **por fonte (limiar 0,5):** fiis 518, nordesteinvesting 497, suno 461, acionista 219, infomoney 156, orionresearch 55; as outras 16 fontes com 37 ou menos. No limiar 0,7, nordesteinvesting tem 484 de 1.079;
- **secundário:** 141 (0,5) e 103 (0,7), todas do daytradebrasil e da mesma fonte; **vídeo:** 471 e 380, idem.

**Leitura do Claude (20h08), antes da auditoria:**
- um terço das marcas no 0,5 (692) só existe pela troca de dígitos por 0, o que indica boletins recorrentes com outros números. A página da auditoria já os classifica como "não", e a S2a mede o efeito: se a faixa 0,5–0,7 falhar, o limiar sobe para 0,7, como pré-registrado;
- a cauda longa de dias até a original (p90 de 276 dias no 0,5) indica texto repetido ao longo do tempo (molde ou boletim), mais do que republicação; no 0,7, a mediana de 0,63 dia combina com republicação;
- a concentração no nordesteinvesting fica registrada para a leitura dos resultados;
- efeito da S3b: 55 páginas do mesmo instante passam a ser marcadas (pela S3a ficariam sem marca).

**Sorteio (20h10; `staging/cd07b_dup_auditoria`; espelho `cd07b_dup_auditoria/`, conferido; amostra 9d223430…; semente 20261203):** pares disponíveis por faixa, contando o par anterior mais parecido de cada página do principal: 0,3–0,5 1.293; 0,5–0,7 1.024; ≥ 0,7 1.079 (as duas últimas somam as 2.103 marcas do 0,5). Foram sorteados 20 por faixa (60). A chave e a página ficam só no WSL.

**Dúvida do usuário durante a rotulagem (20h12):** "se o texto for diferente, com palavras e parágrafos diferentes, mas estiver falando da mesma notícia do fundo, eu marco sendo a mesma notícia?" O Claude respondeu pela definição que já estava na página, fixada antes do sorteio. Não há regra nova:
- **sim:** mesmo fato ou anúncio, da mesma ocasião, mesmo com outras palavras, outro título, versão resumida ou ampliada, no mesmo site ou em outro;
- **não:** mesmo fundo com outro fato, ou o mesmo tipo de fato em outra ocasião (por exemplo, dividendo de outro mês), ou boletim recorrente de outro dia com outros números;
- **incerto:** só em dúvida real depois de ler os dois (por exemplo, um texto só sobre o fato e outro que é um resumo de vários fundos em que o fato é um item). Conta como "não".

**Situação às 20h45:** rotulagem em andamento. O resultado está na N8ca.

## N8ca. Duplicatas: auditoria S2a sem limiar validado; análise por tipo de par; páginas-casca; decisão S4 pedida (01/12/2026, 20h47 a 21h05)

**Rótulos, primeira versão (20h47; CSV 2543263f…, amostra 9d223430…):** 60 de 60 respondidos: 24 "sim", 36 "não" e 0 "incerto". O item 43 tem uma observação com trecho de notícia; o Claude não guardou o arquivo nem o trecho.

**Conferência do Claude antes do `avaliar` (20h48), sem conhecer as faixas** (a chave fica no WSL):
- conta: cada faixa precisa de pelo menos 18 "sim" em 20. O limiar 0,5 exige as duas faixas de cima (pelo menos 36 "sim") e já não podia ser validado com 24;
- pelos endereços, nas duas direções, cinco itens pareciam contrariar a definição: 5, 31, 57 e 27 (marcados "sim") e 39 (marcado "não"). A recomendação foi mudar só se, relendo, o rótulo contrariasse a definição.

**Rótulos, segunda versão (20h55; CSV 73ec067e…):** o usuário mudou os itens 5 e 31 de "sim" para "não" ("Alterei dois itens que você falou que realmente estavam errados"):
- 5: dias diferentes;
- 31: resumo de vários fundos (pela regra da página, "incerto", que conta como "não");
- ficaram 22 "sim" e 38 "não". O Claude conferiu que nada mais mudou.

**`avaliar` (20h56; `registry/cd07b_dup_v1`; espelho `registros/2026-12-01/cd07b_dup/`, conferido pelo Claude com `sha256sum -c`, sem as observações):** o roteiro leu o CSV novo, `cd07b_dup_rotulos (1).csv` (73ec067e…). O usuário digitou SIM logo depois da prévia, sem mandar a tela antes, como tinha sido pedido. Isso não muda nada, porque o critério é pré-registrado.

| Faixa | Sim | Precisão | Wilson 95% | Resultado |
|---|---|---|---|---|
| 0,3–0,5 | 3 de 20 | 0,150 | 0,052 a 0,360 | descritiva |
| 0,5–0,7 | 5 de 20 | 0,250 | 0,112 a 0,469 | não passa |
| ≥ 0,7 | 14 de 20 | 0,700 | 0,481 a 0,855 | não passa |

**S2a: NENHUM LIMIAR VALIDADO.** Pela regra pré-registrada, as marcas de quase duplicata não são publicadas, e o sinal conta todas as páginas.

**Sensibilidade:** os itens 5 e 31 estavam na faixa 0,3–0,5 (J de 0,339 e 0,316), que não entra no critério. Com a primeira versão dos rótulos, o resultado seria o mesmo.

**Análise descritiva do Claude, depois do resultado** (tabela de respostas do espelho, sem texto; feita a posteriori, não pré-registrada):

| Faixa | Pares entre fontes diferentes | Pares da mesma fonte |
|---|---|---|
| 0,3–0,5 | 3 de 3 "sim" | 0 de 17 |
| 0,5–0,7 | 4 de 5 | 1 de 15 |
| ≥ 0,7 | 13 de 13 (Wilson 0,772 a 1,0) | 1 de 7 |
| total | **20 de 21 (0,952; Wilson 0,773 a 0,992)** | **2 de 39 (0,051; Wilson 0,014 a 0,169)** |

- os 6 "não" da faixa ≥ 0,7 são todos da mesma fonte: fiis (2), infomoney, acionista (2) e orionresearch. São séries recorrentes (resultados mensais, tabelas diárias, carteiras) e páginas com o mesmo corpo;
- o único "não" entre fontes é o item 10 (borainvestir × clubefiinews, J 0,6996): dois textos explicativos sobre o mesmo tema;
- os dois "sim" da mesma fonte são o item 7 (fundsexplorer, a mesma notícia em dois endereços, J 1,0) e o 57 (fiis, J 0,618);
- **leitura:** a semelhança de trechos separa bem a republicação entre sites, mas não separa a notícia repetida de uma edição nova da mesma série no mesmo site. A troca de dígitos por 0 aproxima ainda mais essas edições.

**Achado: páginas-casca no acionista** (tabela de pares do cálculo, sem texto):
- há 553 pares da mesma fonte com J ≥ 0,95: 327 do acionista e 202 da infomoney;
- no acionista, 101 páginas formam grupos com J ≥ 0,95 (o maior tem 21 páginas). A mediana é de 33 shingles por página, contra 303 nas páginas do acionista no principal;
- o item 16 do sorteio é um desses casos: 7 relatórios diferentes (carteiras e relatórios setoriais de 2022 a 2025) têm o mesmo texto de 27 shingles (J = 1,0, também sem trocar os dígitos);
- leitura provável, não conferida no texto: página bloqueada por cadastro, como o item 020 da V-N6d ("não é notícia");
- na infomoney, a mediana do J com os dígitos é 0,785: tabelas diárias, como as ofertas do BTC, com números diferentes.

**Decisão pedida (S4), com as opções levadas ao usuário às 21h05:**
- **S4a:** seguir o pré-registro, sem marcas. A republicação entre sites (pelo menos 873 páginas no 0,5, 2,3% do principal) conta mais de uma vez no sinal, como limitação;
- **S4b (recomendada):** regra nova, só entre fontes diferentes. Uma página é quase duplicata se a anterior mais parecida de outra fonte tem J ≥ limiar; as séries do mesmo site nunca são marcadas. Como a regra saiu desta auditoria, ela precisa de uma auditoria cega nova e independente, com semente nova, só pares entre fontes e sem os 60 pares já vistos, mantendo o critério (≥ 0,90 em cada faixa; 0,5 e, se falhar, 0,7). Exige a revisão 1.1.0 do script e uma proposta com fundamento;
- **S5 (com qualquer das duas):** conferência só de leitura das páginas-casca: grupos de páginas curtas e iguais dentro de uma fonte. Se confirmadas, elas viram "não é notícia" e saem do dataset de sentimento.

---

## N8cb. Duplicatas: "ok S4b e S5" e entrega da revisão 1.1.0 (02/12/2026, 06h51 a 07h30)

**Mensagem do usuário (06h51):** "ok S4b e S5. Creio que ja rodei P12 / eu fiz uma coleta ontem pelo celular, nao sei se mandei aqui para voce a tela, e dificil que fechei o terminal ontem, entao nao sei verificar / Me envie novamente D1-D6 do CD06 para avaliar".
- **Aprovação:** "ok" vale como aprovação (regra do usuário). Ficam aprovadas as opções S4b e S5 como levadas às 21h05 de 01/12 (N8ca).
- "Creio que ja rodei P12": o usuário acredita já ter copiado a Parte 12 para `documentacao/`. As linhas de cópia desta entrega conferem com `cmp` antes de copiar.
- A coleta pelo celular está em N8cc. D1 a D6 estão na Parte 10, seção 3.12.

**Proposta:** `claude/proposta_cd07b_dup_s4b_s5_v1.md` registra o desenho aprovado, os detalhes de implementação que as opções não fixavam e o fundamento. Detalhes fixados pelo Claude e comunicados na entrega:
- **S4b:**
  - semente 20261205, nunca usada no projeto;
  - a amostra exclui todo par em que qualquer das duas páginas apareceu na S2a (120 endereços), o que é mais estrito que excluir os 60 pares;
  - antes de gravar, o script recalcula a tabela de pares e confere que ela é idêntica, byte a byte, à do cálculo da S2a. Se não for, para sem gravar (código 3);
  - pastas próprias (`staging/cd07b_dup_calculo_v2`, `staging/cd07b_dup_auditoria_v2`, `registry/cd07b_dup_v2`) e arquivo de rótulos próprio (`cd07b_dup_s4b_rotulos.csv`). Nada da S2a muda.
- **S5:** sem corte de tamanho. O script mostra todos os grupos de texto igual da mesma fonte (J sem trocar dígitos ≥ 0,95, componentes conexos com 2 ou mais páginas) e informa o tamanho mediano. Qualquer corte de tamanho seria arbitrário. Pela tabela do espelho, devem aparecer cerca de 68 grupos e 182 páginas.

**Fundamento (detalhe na proposta):**
- Information Sciences: nada específico sobre quase duplicatas de notícias; para a S5, [alassi2013template].
- Elsevier: nada novo; [broder2000minwise].
- Outros: [tetlock2011stale], [alonso2013duplicate] e [dwork2015reusable], além de [theobald2008spotsigs], [rodier2020neardup], [wilson1927] e [brown2001interval].
- Preprints: nenhum.
- Entradas novas no bib: [alonso2013duplicate] e [dwork2015reusable].

**Entrega** (`registros/2026-12-02/cd07b_dup_v110/`):
- `cd07b_dup.py` 1.1.0, com a opção `--regra` (`todas` ou `entre_fontes`). Com `todas`, as saídas são iguais às da 1.0.0;
- `cd07b_casca.py` 1.0.0 (S5);
- roteiro `rodar_cd07b_dup.sh` 1.1.0. O `instalar` guarda a 1.0.0 em `archive/CD07b_DUP_R100_<data>/`;
- `INSTRUCOES_CD07b_DUP_110.md` e `testes/`.

**Testes do Claude** (fora do projeto real, com dados de ensaio):

| Teste | Resultado |
|---|---|
| teste próprio do `cd07b_dup.py` | 102 verificações, aprovado |
| teste próprio do `cd07b_casca.py` | 21 de 21 |
| igualdade 1.0.0 × 1.1.0 com a regra `todas` | 12 de 12 |
| mutações no `cd07b_dup.py` | 32 de 32 pegas |
| mutações no `cd07b_casca.py` | 14 de 14 pegas |
| página da S5 no Chromium (inclui baixar o CSV e passar no `avaliar`) | 10 de 10 |
| ensaio do roteiro | 31 de 31 |
| mutações no roteiro | 10 de 10 pegas |

**Situação:** S4b e S5 entregues; nada rodado nos dados reais.

---

## N8cc. V-N3': coleta concluída e resultado gravado: REPROVADA (02/12/2026, 06h58 a 07h03)

**Coleta:**
- o usuário disse às 06h51 que tinha feito uma coleta pelo celular em 01/12 (caminho indicado em N8bs) e que fechou o terminal sem ver a tela;
- a rodada de 02/12 terminou às 06h58m54s com 200 notícias e 0 incompletas. Ela usou 642 respostas do cache do WSL e fez só 15 pedidos à rede, sem falhas e sem 429. Isso mostra que a coleta de 01/12 tinha gravado quase tudo no cache;
- robots.txt do Wayback: 404, tratado como ausência de restrição (N8bs).

**`avaliar`:**
- o usuário mandou a prévia;
- o Claude respondeu que podia digitar SIM, porque o critério é pré-registrado e a prévia não tinha problema de execução;
- gravado às 07h02m50s em `registry/cd07b_vn3_v1`;
- espelho: `registros/2026-12-01/cd07b_vn3/` (manifesto a305218d…; `cd07b_vn3.csv` 8b4fbfad…; `cd07b_vn3_por_fonte.csv` 0c0a1bfc…; `cd07b_vn3_resumo.txt` c6e553ae…). O Claude conferiu os quatro sha256 contra `SHA256SUMS_wsl.txt`. As saídas têm só URL, datas, contagens e marcas, sem texto.

**Resultado** (amostra de 200 das 38.668 notícias do escopo principal dos metadados v4, semente 20261202):

| Classe | Notícias |
|---|---|
| confirma (primeira evidência até 7 dias depois da data declarada) | 63 |
| tardia (primeira evidência mais de 7 dias depois) | 99 |
| sem evidência no Wayback | 38 |
| incompleta | 0 |

- **Critério pré-registrado** (entre as notícias com evidência): 63 de 162 = 0,389; Wilson 95% de 0,317 a 0,466. O critério exige pelo menos 0,90 e limite inferior de Wilson de pelo menos 0,85. **V-N3' REPROVADA.**
- **Descritivo:**
  - pior caso (sem evidência contada como falha): 63 de 200 = 0,315 (Wilson 0,255 a 0,382);
  - ponderado por fonte × ano, entre as com evidência: 0,413;
  - sem data de atualização na página: 14 de 29 = 0,483;
  - evidência mais de 1 dia **antes** da data declarada: 1 notícia (nordinvestimentos);
  - origem da evidência: a própria URL (E1) em 151; listagem ou página inicial (E2) em 11;
  - T − D (primeira evidência menos data declarada): mediana 23,9 dias, p10 0,0 e p90 433,8 dias;
  - título na captura mais antiga (E1): confere em 146, não confere em 15.
- **Por fonte (n; confirma; tardia; sem evidência):**
  - confirmam bem: moneytimes 15; 11; 4; 0 e infomoney 13; 10; 2; 1;
  - nunca confirmam, com evidência: statusinvest 8; 0; 8; 0, nordesteinvesting 5; 0; 5; 0, bpmoney 4; 0; 4; 0, investnews 4; 0; 4; 0 e capitalizo 4; 0; 4; 0;
  - quase sem evidência: acionista 12; 2; 0; 10 e daytradebrasil 5; 0; 1; 4;
  - as maiores: fiis 38; 8; 25; 5 e suno 23; 10; 10; 3.
- A amostra saiu dos metadados v4. Ela inclui capitalizo e daytradebrasil, que depois passaram a escopo secundário.

**Consequência pré-registrada** (proposta CD07b v2, seção 5): "se o critério falhar, a análise principal usa só as notícias com evidência, datadas por ela". Com isso, `available_at` passa a ser a data da evidência + 7 dias, a mesma defasagem de uma semana usada hoje com a data declarada.

**Leitura do Claude (07h03, para a análise que vem a seguir):**
- a datação pelo Wayback mede quando a página foi arquivada, não quando foi publicada. "Tardia" junta dois casos que este desenho não separa: atraso do arquivo e data declarada errada;
- três sinais apontam mais para atraso do arquivo que para erro de data, mas não provam nada:
  - só 1 notícia teve evidência antes da data declarada;
  - o título confere em 146 de 161 capturas;
  - os sites muito arquivados confirmam e os pouco arquivados ficam tardios;
- aplicada como está, a consequência pré-registrada exige evidência do Wayback para as cerca de 37,6 mil notícias e acrescenta um atraso mediano de cerca de 24 dias a cada notícia. Isso pode tirar o valor do sinal de curto prazo;
- **decisão pendente:** o Claude prepara uma análise das tabelas sem texto (T − D por fonte, frequência de arquivamento, datas no endereço) e opções com fundamento, para o usuário decidir (N8cd).

---

## N8cd. V-N3': análise da reprovação e opções para a datação (02/12/2026, 07h05 a 07h32)

**Documento:** `claude/proposta_cd07b_vn3_datacao_v1.md`, para decisão. A análise foi feita depois do resultado e não estava pré-registrada. Ela não muda o resultado da V-N3'.

**Entradas** (ambiente de análise do Claude, só tabelas sem texto):
- `cd07b_vn3.csv` do espelho (8b4fbfad…);
- metadados v4 do espelho (43052edf…): fonte, URL e colunas de data.

**Achados:**
- **datas declaradas coerentes:** na população de 38.668, 28.842 (75%) vêm da API do WordPress, 9.810 do JSON-LD do artigo e 16 do htmldate. A data da API e a da página discordam em só 3;
- **a página inicial mostra atraso do arquivo:** nas 11 notícias confirmadas pela E2, a primeira captura da própria URL (E1) veio de 11 a 818 dias depois da data declarada. Só com a E1, seriam 10 tardias e 1 sem evidência;
- **53 das 99 tardias** não tinham nenhuma captura da página inicial ou da listagem na janela, e para essas não há como separar atraso do arquivo de erro de data;
- **fontes:** a correlação de Spearman entre a mediana de capturas da URL por fonte e a taxa de confirmação é 0,40 (p = 0,09; 19 fontes). O fiis, com 30% do corpus, confirma 8 de 33, com mediana de 1,5 captura;
- **tardias:** mediana de T − D de 43 dias, e 20 passam de 1 ano;
- **ponderado por fonte × ano:** 82,9% com evidência; entre elas, T − D tem mediana de 21 dias, e cerca de 59% mudam de semana no painel;
- **mediana de T − D:** o script dá 23,9 dias e a interpolação linear dá 23,4. A diferença vem só da definição de mediana;
- **carga da E2 em todo o corpus:** 14.503 pares fonte × dia.

**Leitura:** a reprovação vem sobretudo de uma hipótese auxiliar falsa, a de que o Wayback arquiva a notícia em até 7 dias [ainsworth2011archived; salaheldeen2013carbon]. Os dados não mostram datas erradas, mas não provam que estão certas.

**Opções levadas ao usuário:**
- **V1, caminho da datação:**
  - **V1a (recomendada):** seguir a regra pré-registrada (análise principal só com evidência, datada por ela), com a data declarada como sensibilidade não pré-registrada numa tabela de desvios [willroth2024bestlaid];
  - **V1b (não recomendada):** desvio para a data declarada, justificado pela hipótese auxiliar falseada [lakens2024deviate];
  - **V1c (não agora):** validação nova pela página inicial, pré-registrada antes de coletar.
- **V2, base do sorteio do CD06:** V2a (recomendada), todas as notícias do escopo principal depois da S5, com ou sem evidência; V2b, só com evidência.
- **V3, escopo da coleta:** V3a (recomendada), E1 por prefixo na API CDX e E2 só quando a E1 não confirma; V3b, só E1.

**Fundamento:**
- Information Sciences: nada encontrado sobre datar notícias por arquivos da web.
- Elsevier: [ball1988eventdate] (incerteza na data do evento reduz o poder, sem criar efeito falso); [croushore2001realtime].
- Outros: [lakens2024deviate], [willroth2024bestlaid], [salaheldeen2013carbon], [ainsworth2011archived] e [waybackcdx_doc].
- Preprints: nenhum.
- Entradas novas no bib: [ball1988eventdate], [lakens2024deviate] e [willroth2024bestlaid].

**Situação:** decisões pedidas às 07h32. A resposta está na N8ce.

---

## N8ce. Datação: "ok V1a, V2a e V3a" e proposta de implementação (02/12/2026, 07h46 a 07h50)

**Aprovação (07h46):** "ok V1a, V2a e V3a". Fica decidido:
- **V1a:** a análise principal usa só as notícias com evidência independente, com `available_at` = T + 7 dias, em que T é a evidência mais antiga (E1 ou E2). É a consequência pré-registrada da V-N3' (proposta CD07b v2, seção 5). A data declarada fica no dataset, com a sua origem, e entra numa análise de sensibilidade **não pré-registrada**, relatada na tabela de desvios [willroth2024bestlaid];
- **V2a:** as frases de notícia do CD06 são sorteadas de todas as notícias do escopo principal, depois da S5, com ou sem evidência. O sorteio não espera a coleta das evidências;
- **V3a:** evidência para todo o escopo principal: E1 por consulta de prefixo na API CDX, e E2 só quando a E1 não confirma, com as mesmas regras da V-N3'.

**Correção de horários:** os horários "07h45" e "07h50" escritos antes nas N8cb e N8cd, no estado, na proposta da datação e nas `INSTRUCOES` da entrega 1.1.0 eram estimativas do Claude. Pelas datas dos arquivos no espelho, a entrega 1.1.0 foi gravada às 07h30 e os registros às 07h32. Os horários dos registros foram corrigidos. As `INSTRUCOES` ("7h45") não mudaram, para não alterar o `SHA256SUMS` da entrega.

**Fatos levantados para a implementação** (metadados v4 do espelho, sem texto; escopo principal sem capitalizo e daytradebrasil, 37.601 notícias):
- **estrutura dos endereços:** 37 prefixos (host + primeira pasta com pelo menos 20 notícias) cobrem 29.798 notícias. Exemplos: `fiis.com.br/noticias/` com 11.148 e `suno.com.br/noticias/` com 6.184. Outras 7.803 têm o nome da notícia direto na raiz do site: moneytimes 3.858, acionista 2.731, nordesteinvesting 648, capitalist 166 e o resto espalhado;
- **E2:** a V-N3' consulta a CDX da listagem e da página inicial para cada notícia. A mesma lista de capturas por dia sai de uma consulta por página e por site para todo o período, e a escolha por notícia (de D − 1 a D + 7, até 3 capturas, listagem antes) é refeita no computador. As capturas baixadas ficam num cache e servem a todas as notícias do mesmo dia;
- **data de atualização:** 29.360 notícias (78,1%) têm data de atualização, quase sempre a `modified` do WordPress. Atualizadas mais de 1 h depois da publicação: 6.462 (17,2%); mais de 24 h: 3.226 (8,6%); mais de 30 dias: 1.481 (3,9%). Em 1.839 a atualização é anterior à publicação, típico de post agendado.

**Proposta de implementação:** `claude/proposta_cd07b_datas_impl_v1.md`, para "ok". Decisão pedida: **U**, a definição de "notícia atualizada" para a sensibilidade pré-registrada (recomendada U1, atualizada mais de 24 h depois da publicação).

---

## N8cf. Datas: "U1 e B ok", desvio da E2 e entrega do `cd07b_datas.py` 1.0.0 (02/12/2026, 09h01 a 10h05)

**Pergunta do usuário (09h01):** "O que necessariamente esse script datas esta fazendo? Achei o tempo demorado demais. Na previa que fizemos ontem deu tudo certo?"

**Resposta do Claude:**
- **ontem:** a coleta da V-N3' pelo celular deu certo. A rodada de 02/12 reaproveitou 642 respostas dela e fez só 15 pedidos novos, sem falha e com 0 incompletas (N8cc);
- **o que o script faz:** a V-N3' para as 37.601 notícias. A E1 é a primeira captura da própria notícia. A E2 só entra quando a E1 não confirma: o script baixa a página inicial ou a listagem arquivada daquela semana e procura o link;
- **por que demora:** o ritmo é de 1 pedido a cada 5 s, metade do limite adotado pela biblioteca `wayback` [wayback_py_changelog]. No pior caso, a E1 leva até cerca de 11 h e a E2 cerca de 20 h. Na amostra da V-N3', a E2 mudou a data de só 11 de 200 notícias (5,5%);
- **opções:**
  - A (recomendada): E1 agora e E2 depois, em sessões, sem mudar o método;
  - B: só a E1, como desvio registrado;
  - C: ritmo mais rápido, não recomendada, por risco de bloqueio.

**Decisão do usuário (09h13):** "U1 e B ok. Estamos com o tempo curto, creio que esses 5,5% perdidos traz pouco prejuizo pelo tanto de horas que sera executado. Preciso terminar esse dataset até o final de semana."
- **U1:** "notícia atualizada", na sensibilidade pré-registrada, é a que tem data de atualização mais de 24 h depois da publicação. No principal da v5 são 3.226 de 37.601 notícias (8,6%).
- **B:** a coleta usa só a E1. O Claude tinha recomendado a A; o usuário escolheu a B pelo prazo.
- **Prazo informado:** o dataset tem de estar pronto até o fim de semana (5 e 6/12/2026).

**Desvio registrado** (formato de [willroth2024bestlaid]):
- **planejado:** evidência independente mais antiga "da própria notícia ou de uma listagem que a contenha" (pré-registro CD07b v2, seção 5); V3a aprovada às 07h46;
- **feito:** só a primeira captura da própria notícia (E1);
- **quando:** antes de qualquer coleta no corpus inteiro. A decisão não dependeu de nenhum resultado da coleta;
- **por quê:** a E2 custaria até cerca de 20 h de coleta pelo celular, contra o prazo do dataset;
- **efeito esperado, pela amostra da V-N3':**
  - 11 de 200 notícias (5,5%) tinham a evidência mais antiga pela E2. Sem ela, 10 passam a ter uma evidência mais tardia e 1 fica sem evidência (cerca de 0,5% de cobertura a menos);
  - a direção é conservadora: sem a E2, a data só pode ficar mais tarde, e não há risco de olhar para a frente. O efeito é só perda de poder, como em [ball1988eventdate].

**Entrega** (`registros/2026-12-02/cd07b_datas_v100/`):
- `cd07b_datas.py` 1.0.0, com os modos `coletar` (prévia e `--write`) e `avaliar` (prévia e `--write`);
- roteiro `rodar_cd07b_datas.sh`, com `instalar`, `coletar`, `acompanhar`, `parar` e `avaliar`;
- `INSTRUCOES_CD07b_DATAS_100.md` e `testes/`.

**Detalhes de implementação, fixados antes de qualquer consulta real:**
- **grupos (v5 real, sem rede):** 48 prefixos candidatos (pasta com pelo menos 20 notícias, ou o resto do site quando passa de 20), mais 67 notícias que já vão para o modo exato. O endereço final fica fora do prefixo em 1 notícia, que ganha uma consulta exata a mais;
- **consulta por prefixo:** filtro de status 200 e paginação, sem `collapse`. A documentação da CDX não diz se o `collapse` vem antes ou depois do filtro, e o `collapse` compara só linhas vizinhas [waybackcdx_doc]. A captura mais antiga de cada endereço é escolhida no computador, e o status é conferido de novo;
- **correspondência:** pelo `urlkey` da CDX, sem esquema, sem `www`, em minúsculas e sem barra final; endereços com parâmetros ficam de fora, como na consulta exata. Na v5 não há endereço com parâmetros nem com maiúsculas no caminho;
- **horizonte do índice:** a documentação diz que o índice paginado pode estar um pouco menos atual que o não paginado [waybackcdx_doc]. O script registra o horizonte (a captura mais recente vista nas páginas). Na conferência, uma captura da V-N3' posterior a esse horizonte é listada, mas não reprova;
- **transferência com gzip,** por causa do plano de dados do celular. A prévia mede o tamanho de uma página real e estima os megabytes;
- **erro numa página:** o grupo inteiro fica incompleto, e o erro não é guardado no cache, para ser tentado de novo na rodada seguinte;
- **incompletas:** o `avaliar` não grava com mais de 20, e as incompletas ficam fora da análise principal;
- **conferência com a V-N3':** a E1 tem de ser idêntica nas notícias da amostra que estão no principal da v5 (191). Se não for, o `avaliar` para (código 3) sem gravar.

**Testes** (container do Claude, com Wayback simulado):

| Teste | Resultado |
|---|---|
| self-test | 47 verificações |
| mutações no script | 24 de 24 pegas |
| ensaio do roteiro num projeto falso | 16 de 16 |
| mutações no roteiro | 7 de 7 pegas |

- **Mutações que escaparam na primeira rodada:** 5. Foram acrescentados testes: servidor que ignora o filtro de status, endereço final com captura mais antiga nos dois modos, evidência 12 h antes da data, página com erro 404 e grupo pequeno numa pasta. Depois disso, 24 de 24. No roteiro, 2 de 7 mutações escaparam e foram acrescentados ao ensaio um arquivo alterado na pasta da entrega e a mensagem exata da parada. A conferência do ritmo no self-test falhou 1 vez em 10 sob carga (chegada dos pedidos com atraso variável no servidor simulado) e passou a usar a média e o p10 dos intervalos.

**Situação às 10h05:** entregue, sem instalar. Próximo passo do usuário: `instalar` e `coletar` pelo roteador do celular, mandando a tela da prévia antes do SIM.

---

## N8cg. Datas: prévia lenta, diagnóstico, "ok O1" e revisão 1.0.1 (02/12/2026, 16h28 a 17h35)

**Situação (16h28):** "Ja tem mais de 12 min de previa e nada ainda". Às 16h29 o usuário interrompeu a prévia; nada tinha sido gravado. Às 16h30: "Vamos analisar um pouco melhor essa situacao, podemos mudar algo para demorar menos, caso seja preciso mudar regras definidas la tras podemos fazer isso tambem".

**Erro de desenho do Claude:** a prévia da 1.0.0 perguntava ao Wayback o número de páginas dos 48 prefixos candidatos e só mostrava algo no fim. Isso contraria a regra de progresso visível. O Claude não conseguiu testar o Wayback do próprio ambiente: a máquina ligada ao computador do usuário não tem acesso à rede.

**Diagnóstico** (tela do usuário, 17h13, notebook no celular):
- o log da prévia parou depois de "robots.txt: status 404; /cdx/ permitido", ou seja, dentro da sonda;
- uma sonda manual (`curl` com `showNumPages` para `fiis.com.br/noticias/`) respondeu `7` em 9,7 s.

**Leitura:**
- o Wayback responde pelo celular, mas leva cerca de 10 s por pergunta. Isso é mais que o intervalo de 5 s, então o ritmo não é o gargalo;
- a sonda dos 48 prefixos sozinha leva cerca de 8 min ou mais;
- o prefixo é o que salva tempo: `fiis.com.br/noticias/` tem 7 páginas para 11.148 notícias, contra cerca de 31 h em consultas individuais a 10 s cada;
- o risco era a regra da 1.0.0 (páginas × 20 ≤ notícias). Ela podia mandar moneytimes (3.858) ou acionista (2.731) para consultas individuais, com cerca de 11 h e 8 h a mais.

**Opções levadas ao usuário:**
- **O1 (recomendada):** prévia de cerca de 1 min, com 3 pedidos de teste que medem o tempo e o tamanho reais. A sonda vai para dentro da coleta, com a barra. Regra nova: prefixo sempre que páginas ≤ notícias do grupo;
- **O2:** ritmo de 1 pedido a cada 3 s. **Retirada**, porque o tempo de resposta (cerca de 10 s) domina;
- **O3:** voltar à data declarada na análise principal. Não recomendada, porque desfaz a V1a.

**Pergunta do usuário (17h16):** quanto se cobriria só com consultas por pasta ou site, sem as individuais, e se isso afetaria o projeto. Conta do Claude na v5, sem rede:
- **pasta:** 37 prefixos, 29.798 notícias (79,2%);
- **site inteiro:** 11 prefixos, 7.736 notícias (20,6%): moneytimes 3.858, acionista 2.731, nordesteinvesting 648, capitalist 166, e cerca de 333 restos de portais grandes (clubefiinews 81, investnews 52, exame 49, borainvestir 39, bpmoney 38, neofeed 38, infomoney 36);
- **individual:** 67 notícias (0,18%): forbes 19, guiadoinvestidor 15, mercadohoje 14, empiricus 10, orionresearch 9;
- **sem as consultas individuais:** cobertura entre 98,9% e 99,8%, com perda concentrada por fonte (até 38% do neofeed) e economia de no máximo cerca de 1 h de máquina. Recomendação: manter as individuais (O1 completa); a O1b, sem elas, foi apresentada como defensável.

**Decisão (17h20):** "ok O1. E depois que fornecer o script dela, vamos para proximas etapas que nao depende dela, em que podemos rodar em paralelo."

**Mudança de regra registrada:**
- **regra do modo:** passa de "páginas × 20 ≤ notícias do grupo" para "páginas ≤ notícias do grupo";
- **efeito:** só no número de pedidos e nos megabytes, porque uma página de prefixo é maior que uma consulta individual. O resultado não muda: prefixo e consulta individual dão a mesma E1, e a conferência com a V-N3' continua;
- **prévia:** sem a sonda completa;
- **tempo-limite da sonda:** 60 s.

**Entrega da revisão 1.0.1** (`registros/2026-12-02/cd07b_datas_v101/`):
- `cd07b_datas.py` 1.0.1 e o roteiro, cujo `instalar` guarda a 1.0.0 em `archive/CD07b_DATAS_R100_<data>/`;
- `INSTRUCOES_CD07b_DATAS_101.md` e `testes/`;
- a 1.0.1 inclui a barra da sonda que o Claude tinha começado antes do "ok", e que não muda o método.

**Testes:**

| Teste | Resultado |
|---|---|
| self-test | 51 de 51 |
| mutações no script | 26 de 26 pegas (2 novas: regra antiga do prefixo e prévia sem a página de teste) |
| ensaio do roteiro (com a instalação sobre a 1.0.0) | 18 de 18 |
| mutações no roteiro | 7 de 7 pegas |

**Situação às 17h35:** entregue, sem instalar. Próximo passo do usuário: `instalar` e `coletar` pelo celular, com a tela da prévia antes do SIM. Pedido do usuário: seguir em paralelo com as etapas que não dependem das datas.

## N8ch. Datas 1.0.1: instalação, prévia parada na sonda e diagnóstico (02/12/2026, 17h44 a 17h50)

**Instalação (tela do usuário, 17h45):**
- self-test da cópia do espelho e do instalado: 51 de 51;
- a 1.0.0 foi guardada em `archive/CD07b_DATAS_R100_20261202/`.

**Prévia (log `coletar_previa_20261202_174411.txt`):**
- população de 37.601 notícias; robots.txt com status 404 e `/cdx/` permitido;
- 48 prefixos candidatos (37.534 notícias) e 67 notícias em consulta individual;
- **parada com código 4:** a sonda de teste (`fiis.com.br/noticias/`) não respondeu ou respondeu com erro. Nada foi gravado. Tudo levou menos de 1 minuto entre o início do log (17h44) e a mensagem do usuário (17h45). Então não foi o tempo limite de 60 s esgotado duas vezes: foi um erro rápido, nas duas tentativas.
- **Falha de diagnóstico do script (do Claude):** a mensagem de parada não mostra o código HTTP nem o erro.

**Diagnóstico (usuário, 17h48):** o mesmo pedido da sonda, feito três vezes em Python e uma em curl:

| Pedido | Status | Tempo | Resposta |
|---|---|---|---|
| como o script (UA do projeto + gzip) | 200 | 5,6 s | 7 |
| UA do projeto, sem gzip | 200 | 5,6 s | 7 |
| UA genérico, sem gzip | 200 | 6,0 s | 7 |
| curl | 200 | 10,3 s | — |

**Leitura:** o pedido do script está certo. A parada foi uma falha momentânea do Wayback ou da rede. O usuário não confirmou se o notebook estava no roteador do celular na primeira tentativa.

**Risco encontrado na 1.0.1, sem efeito no resultado:**
- na coleta com `--write`, uma sonda que falha (rede ou erro 5xx) devolve "sem resposta válida", e o grupo passa para consulta individual, notícia por notícia;
- a data E1 sai igual, porque a consulta exata é o método da V-N3', mas a coleta pode ficar horas mais longa;
- **contorno combinado com o usuário (17h50):**
  - conferir o log depois da fase da sonda ("sem resposta valida");
  - se aparecer, rodar `parar` e `coletar` de novo, porque as sondas com resposta 200 ficam no cache;
- uma revisão 1.0.2 (sonda repetida até 3 vezes, parada em vez de troca de modo, código do erro nas mensagens) só será feita se o problema aparecer.

**Próximo passo do usuário:** `coletar` de novo pelo celular. Com "PREVIA OK", responder SIM sem esperar o Claude e mandar a tela depois.

## N8ci. Datas 1.0.1: coleta iniciada, estimativa de cerca de 20 h e pedido de via mais rápida (02/12/2026, 17h52 a 18h12)

**Prévia (log `coletar_previa_20261202_175245.txt`):**
- teste 1: sonda de `fiis.com.br/noticias/` (11.148 notícias), 7 páginas, resposta em 5,1 s;
- teste 2: página 0, 1.128 capturas com status 200, 0,03 MB transferidos, resposta em 17,9 s;
- PREVIA OK. O usuário respondeu SIM, e a coleta começou às 17h53 em segundo plano (log `coletar_20261202_175245.txt`).

**Tela do usuário (18h10):** "6 de 1655 passos, 63 pedidos, última resposta 13,5 s, 0:04:29, faltam ~1236 min".
- O relógio da fase de coleta começa depois da sonda. Então são 1.655 pedidos previstos (páginas dos prefixos, endereços finais e consultas individuais), a cerca de 45 s por passo nos primeiros minutos. Isso dá cerca de 20 h.
- Dos 63 pedidos, cerca de 49 foram robots.txt e sonda. Os cerca de 14 restantes para 6 passos indicam repetição de páginas que falharam na primeira tentativa: o script repete uma vez em falha de rede ou erro 5xx, com pausa de 10 s.

**Mensagem do usuário (18h10):** "Nao terei dados suficiente na rede do celular para isso, a previsao de 20 horas. Nao concordo mais com esse termos. Vamos pensar em uma via mais rápida."

**Leitura do Claude (18h12), a confirmar com a tela pedida:**
- o custo vem do número de páginas do índice. A hipótese é que os grupos de site inteiro (moneytimes, acionista e outros) cobrem o site todo, e não só as notícias. Pela regra O1 (prefixo sempre que páginas ≤ notícias), eles ficaram no modo de prefixo com muitas páginas;
- **erro de previsão do Claude:** na proposta O1, o tempo estimado não considerou o número de páginas dos prefixos de site inteiro nem a taxa de falha das páginas;
- **dados móveis:** pela prévia, cerca de 0,03 MB por página. A tela pedida mostra o tamanho real do cache.

**Pedidos ao usuário (18h12):**
- `parar` a coleta, sem perda, porque o cache fica;
- mandar o plano da sonda (páginas por grupo) e o tamanho do cache.

**Vias levadas ao usuário (decisão pendente):**
- **D1:** data declarada na análise principal (`available_at` = D + 7 dias), sem as "atualizadas" (U1), com o Wayback como conferência na amostra da V-N3'. Sem coleta nova. Desvio do pré-registro, justificado pela V-N3' (atraso do arquivo, datas coerentes) e declarado na tabela de desvios [lakens2024deviate; willroth2024bestlaid];
- **D2:** manter a V1a só nos grupos de pasta (cerca de 79% das notícias); os grupos de site inteiro ficam fora da análise principal;
- **recomendação condicional:** D2 se os grupos de pasta custarem menos de cerca de 1 h; se não, D1.

## N8cj. Datas: plano da sonda, proposta R1 e revisão 1.0.2 (02/12/2026, 18h14 a 18h35)

**Tela do usuário (18h14):** coleta parada ("INTERROMPIDA") e o plano da sonda.
- **Plano:** 39 prefixos (36.623 notícias, 666 páginas); 978 notícias em consulta individual; cerca de 1.655 pedidos.
- **Maiores custos:**
  - `infomoney.com.br/mercados/` (621 notícias) em modo individual, porque a sonda dele falhou. A 1.0.1 manda o grupo para consulta individual quando a sonda falha, o risco registrado na N8ch;
  - `moneytimes.com.br/` com 265 páginas;
  - os grupos de site inteiro com muitas páginas: `infomoney.com.br/` (1.290), `exame.com/` (512), `investnews.com.br/` (98), `capitalist.com.br/` (94), `bpmoney.com.br/` (59) e `neofeed.com.br/` (59). Os com mais páginas que notícias foram para consulta individual, que nesses casos custa menos.
- **Cache:** 1,7 MB em 59 respostas guardadas (cerca de 29 KB cada). A coleta inteira fica em torno de 30 a 60 MB; dado móvel não é o problema.

**Leitura:** o custo vem das 978 consultas individuais e do tempo de resposta do Wayback (15 a 20 s), com um pedido de cada vez. O espaçamento de 5 s não é o gargalo.

**Proposta R1 (18h17; aguarda "ok"):** revisão 1.0.2, sem mudar o método nem o resultado (mesmas consultas, mesma E1).
1. **Sonda:**
   - falha de rede ou 5xx é repetida até 3 vezes; se continuar, a coleta para, em vez de passar o grupo para o modo individual;
   - resposta 4xx continua valendo "sem paginação";
   - resposta que não é 200 não é lida do cache, porque a 1.0.1 guardava a resposta não-200 da sonda.
2. **Até 3 pedidos em andamento**, com o início de cada um espaçado de 5 s (12 por minuto, o mesmo ritmo para o Wayback).
3. **Previsão de tempo** pelo ritmo dos últimos 10 min.
4. **Código do erro** nas mensagens de parada.

Estimativa: cerca de 1.050 pedidos, cerca de 2 h, de 30 a 60 MB. A alternativa D1 (N8ci) continua possível.

**Pergunta do usuário (18h22):** "Com o que temos de dados das datas não conseguimos progredir? Ficaria inviavel?"

**Resposta do Claude (18h25):**
- não fica inviável. As 37.601 notícias têm data declarada, coerente pela V-N3'. O CD06, o vínculo (25) e o modelo (26) não dependem das datas, que só entram no `available_at` do painel e do pacote;
- **sugestão:**
  - seguir com o que não depende das datas;
  - rodar a R1 quando der (cerca de 2 h);
  - decidir entre a V1a (pré-registrada) e a D1 (desvio declarado) **antes de qualquer análise de previsão e sem ver resultados**;
  - se a coleta não couber até o fim de semana, a D1 é a saída, com o desvio registrado [lakens2024deviate; willroth2024bestlaid].

**Implementação da 1.0.2** (feita antes do "ok", para entregar assim que ele vier; nada instalado):
- as consultas viram tarefas independentes (páginas de prefixo, endereços finais e consultas exatas). O resultado é montado depois, na ordem do plano, e não depende da ordem de chegada;
- **pausa por 429:** vale para todos os pedidos. Na segunda resposta 429, a coleta para;
- **interrupção:** com `parar`, os pedidos em andamento terminam (até 120 s), e o roteiro espera até 150 s;
- **instalação:** o `instalar` guarda a 1.0.1 (`cceef81c32ba…`) em `archive/CD07b_DATAS_R101_<data>/` e não instala se a coleta da 1.0.1 ainda estiver rodando;
- **self-test:** 61 de 61, estável em 5 rodadas. Os testes novos verificam:
  - paralelo 3 e serial dão o resultado da coleta de referência;
  - no máximo 3 pedidos em andamento, de fato mais de 1;
  - o início dos pedidos continua espaçado;
  - a pausa por 429 vale para todos;
  - a sonda que falha e depois responde é repetida; a que continua falhando para com o código do erro;
  - depois da parada, só a sonda que falhou vai de novo à rede;
  - a resposta não-200 guardada pela 1.0.1 não é reaproveitada;
  - a previsão usa o ritmo recente.

## N8ck. "ok R1", datas 1.0.2 entregue e rótulos da S5 (02/12/2026, 18h27 a 18h50)

**Aprovação (18h27):** "ok R1. Estou avaliando CD07b - páginas-casca."

**Entrega da 1.0.2 (18h44; `registros/2026-12-02/cd07b_datas_v102/`, conferida com `sha256sum -c` no espelho):**
- `cd07b_datas.py` 1.0.2 (`84416a29a286…`) e roteiro (`dd54bb9c0883…`);
- `INSTRUCOES_CD07b_DATAS_102.md` e `testes/`.

**Testes:**

| Teste | Resultado |
|---|---|
| self-test | 62 de 62 |
| ensaio do roteiro | 17 de 17 |
| ensaio do roteiro com a instalação sobre a 1.0.1 | 18 de 18 |
| mutações no roteiro | 8 de 8 pegas |
| mutações no script | 33 de 34 pegas na rodada completa |

**A mutação que escapou:** "cache grava página com erro". Na 1.0.2 a leitura já ignora o que não é 200, então ela não mudava o resultado. Foi acrescentado o teste "página com erro não é guardada no cache", e com ele a mutação passou a ser pega (reconferido: 61 de 62).

**Rótulos da S5 (CSV recebido às 18h43; sha256 `2b1c7fef8a2c…`; amostra `2472bcac…`, igual à do `casca_preparar`; sem observações):**

| Resposta | Grupos | Páginas |
|---|---|---|
| não é notícia | 18 | 80 (acionista 74, infomoney 6) |
| é notícia | 48 | 98 |
| incerto | 2 | 4 |

Pela regra aprovada, só as 80 páginas "não é notícia" (0,21% do principal) saem do dataset de sentimento. O resultado é gravado pelo `casca_avaliar`.

**Próximo passo do usuário:**
- `casca_avaliar` da S5;
- datas: `parar` (se a 1.0.1 estiver rodando), `instalar` e `coletar` da 1.0.2 pelo celular.

## N8cl. S5: resultado gravado (02/12/2026, 19h00 a 19h01)

**`casca_avaliar`** (tela do usuário, 19h01; log `casca_avaliar_20261202_190056.txt`):
- respostas: `cd07b_casca_rotulos.csv`, sha256 `2b1c7fef8a2c…`, o mesmo arquivo conferido na N8ck;
- preparação `2472bcacb446…`;
- o usuário respondeu SIM depois da prévia.

**Gravado em `registry/cd07b_casca_v1`.** O espelho (`registros/2026-12-02/cd07b_casca/`) foi conferido pelo Claude com `sha256sum -c` às 19h01. Manifesto:
- regra: só os grupos "não é notícia" saem do dataset de sentimento; "é notícia" e "incerto" ficam;
- 80 páginas "não é notícia" (acionista 74, infomoney 6);
- as observações ficam só no WSL.

**Consequência:** 80 de 37.601 páginas do principal (0,21%) recebem a marca `nao_e_noticia` e ficam fora do dataset de sentimento. O sorteio das frases de notícia do CD06 não muda, porque a N1a já tira as 182 páginas candidatas, qualquer que seja o rótulo.


## N8cm. Cobertura por FII contra a meta de 200 documentos: estimativa (02/12/2026, 23h22 a 23h27)

**Pergunta do usuário (23h22):** temos pelo menos 200 notícias/FNET de cada fundo, como definido no início? O orientador deve perguntar.

**Como foi estimado (tabelas sem texto do espelho; ambiente de análise do Claude):**
- **FNET:** documentos de D1 baixados por FII na `cd03_v2` (`cd03_cobertura.csv`), só com situação AC, para contar cada documento uma vez sem as versões substituídas (IC) e as canceladas (CC). D1 tem 67.635 documentos: AC 62.162, IC 3.246 e CC 2.227. A ligação de versões do CD05 não foi rodada na escala dos 346, e o CD02 com texto (66.894) não tem tabela por FII no espelho;
- **notícias:** páginas do escopo principal da `cd07b_textos_v5`, dentro da janela (37.601), menos as 80 "não é notícia" da S5 (37.521), ligadas ao FII pelo campo `fiis` dos índices da fase 1 (v1, v2, v3 e v3_rep; título, URL, etiquetas e nomes). São 22.503 notícias com pelo menos um FII e 27.174 pares notícia–FII. Não é o vínculo do script 25, que vai usar o corpo do texto e ainda não existe; pelo sorteio do CD06, 30.523 notícias têm frase narrativa com código de FII no corpo. As quase duplicatas entre portais (S4b) não foram tiradas.

**Resultado (`cobertura_meta200_por_fii.csv`, espelho `registros/2026-12-02/cobertura_meta200/`):**

| Medida por FII | Mediana | P25–P75 | Mín.–máx. | FIIs com 200 ou mais |
|---|---|---|---|---|
| FNET (AC) | 156 | 93–259 | 9–603 | 124 |
| Notícias (índice) | 12 | 2–70 | 0–1.251 | 39 |
| Total | 190 | 109–337 | 9–1.658 | **165 de 346 (47,7%)** |

- Contando também as versões do FNET (IC e CC), 177 de 346;
- 58 FIIs sem nenhuma notícia ligada pelo índice;
- faltam 16.311 documentos para todos chegarem a 200; nos que não chegam, a mediana da falta é 88;
- distribuição do total: menos de 50, 31 FIIs; de 50 a 100, 45; de 100 a 150, 53; de 150 a 200, 52; de 200 a 400, 104; de 400 a 800, 48; 800 ou mais, 13.

**Pela idade do fundo (primeira entrega no FNET):**

| Início | FIIs | Atingem | Mediana do total |
|---|---|---|---|
| 2016–17 | 115 | 94 | 344 |
| 2018–19 | 61 | 38 | 221 |
| 2020–21 | 84 | 24 | 157 |
| 2022–23 | 47 | 9 | 86 |
| 2024–26 | 39 | 0 | 43 |

Dos 181 FIIs abaixo da meta, 77 começaram no FNET em 2022 ou depois. Entre os 176 com início até 2019, 132 atingem a meta.

**Leitura:** a meta de 08/11 era meta, não resultado (estado, "Decisões confirmadas"). Pela estimativa atual, menos da metade dos FIIs chega a 200; a falta se concentra nos fundos novos, que não têm histórico para isso. O número oficial é o da V-N8 (cobertura conjunta por FII, pré-registrada), depois do vínculo do script 25 (com a V-N2) e das duplicatas (S4b). Os "datasets prontos" previstos como terceira fonte ainda não entraram.

---

## N8cn. O que adiantar sem o orientador, S4b ainda sem rótulos e proposta do script 25 (03/12/2026, 08h19 a 08h35)

**Pedido do usuário (08h19):** "Enviei para ele, o que podemos ir fazendo sem precisar da decisão dele, para irmos adiantando o trabalho? Lembro que tem a questao do wayback". O e-mail ao orientador (padrão-ouro e cobertura, com o CSV da N8cm) foi enviado; a resposta é esperada.

**Conferência no espelho (08h20):** nenhuma execução nova desde a noite; as datas 1.0.2 ainda não rodaram.

**Resposta do Claude:**
- **usuário:** datas 1.0.2 pelo roteador do celular (`parar`, `instalar`, `coletar`, depois `avaliar`), os 500 do FNET e a S4b;
- **Claude, nesta ordem:** proposta do script 25 (vínculo e contagem oficial por fundo, V-N8), proposta do 26 (modelo e inferência; se a IA1 for escolhida, o modelo do 26 tem de ser outro) e a página das 250 frases de notícia de A.

**S4b (08h27 a 08h30).** O usuário perguntou se já tinha rotulado 60 pares.
- Os 60 que ele lembrava são da **S2a** (01/12, 20 por faixa, `avaliar` às 20h56).
- A S4b é uma amostra nova de 60 pares, só entre fontes diferentes e sem nenhuma página da S2a (sorteio de 02/12, 07h46).
- Às 08h30 o `ls` no Downloads não achou `cd07b_dup_s4b_rotulos*.csv`, e o `avaliar` parou por isso, sem gravar nada. **A S4b ainda não foi rotulada.**
- A S4b só entra na contagem final (V-N8), que vai prever limites com e sem ela.

**Achado ao preparar a proposta do 25 (08h20 a 08h32).** O CD05 (divisão em frases do FNET, famílias de versões e grupos) só rodou no piloto (`cd05_v2`, 20 FIIs). Na escala dos 346 ele não existe. Daí vêm:
- as frases do FNET que o 26 vai classificar;
- a regra "versões contam uma vez" da meta de 200.

A estimativa da N8cm usou a situação AC como substituta das famílias.

**Proposta (08h32):** `claude/proposta_cd25_vinculo_fii_v1.md` (espelho `registros/2026-12-03/`), para "ok".
- **Parte A:** script novo `cd05v3_fnet_346.py`, que importa as regras do CD05 2.1.0 pelo sha (a 2.1.0 continua instalada para o CD06). Muda só a escala (blocos, paralelo, marcas do passado numa passada numérica, trava de memória) e a marca A4 de letras espaçadas (pendência 3 do estado). Conferência V-E0 com o piloto.
- **Parte B:** script novo `cd25_vincular_fii.py`:
  - **FNET:** pelo CNPJ;
  - **notícias:** pelo código, com a mesma expressão e a mesma segmentação do CD06, a retirada dos caracteres invisíveis (pendência N8aw) e a conferência de reprodução do sorteio do CD06 (37.419 notícias; 30.523 com frase elegível; 164.197 frases).
- **Parte C:** V-N2 (200 vínculos; INCERTO conta como não, fixado antes dos dados), V-N4 por contenção (k = 7) e V-N8 com as contagens C1 (meta) e C2 (documentos com frase na população validada).

**Decisões pedidas:**

| Código | Assunto | Recomendada |
|---|---|---|
| Z0 | Ordem com o CD02 | Z0a: o 25 lê direto as publicações validadas; o CD02 entra com o 27 |
| Z1 | Auditoria nos fundos novos | Z1a: V8' (30, só segmentação, Q1) e V9' (30 pares) |
| Z2 | Letras espaçadas | Z2a: marca e sai da narrativa |
| Z3 | Nomes (nível 2) | Z3a: marcados, fora da contagem principal e do sentimento; 30 na V-N2, descritivos |
| Z4 | FII citado em documento do FNET | Z4a: registrado, sem vínculo de sentimento |
| Z5 | Validade do código na data | Z5a: janela de entregas do fundo na `cd03_v2` |
| Z6 | V-N4 e duplicatas na contagem | Z6a: contagem com limites alto e baixo |
| Z7 | V-N2 | Z7a: 200 por amostra simples, mais a pergunta de relevância descritiva |

**Sementes reservadas:** V-N2 20261221, V8' 20261222 e V9' 20261223.

**Literatura (buscas de 03/12):**
- **Information Sciences:** nada específico sobre vínculo de notícias a empresas ou fundos, como nas buscas de 15/11.
- **Elsevier:** sentimento dirigido a um alvo [xiang2022targetfin] e por aspecto [consoli2022figas].
- **Outras:** detecção de menções a empresas [passonneau2014cmd]. Na sondagem de 54 menções, o nome exato teve cobertura de 17%; mais menções não melhoraram a previsão.
- **Preprint:** vínculo datado em notícias arquivadas [gawronsky2026ccfinance]:
  - âncora de código explícito: 294 de 300 corretos;
  - nome único datado: precisão de 0,99 e cobertura de 0,42;
  - 3 menções como "assunto principal": precisão de 0,66;
  - o código pode mudar de dono com o tempo.

## N8co. S4b: rótulos, avaliação e limiar 0,7 validado (03/12/2026, 10h16 a 10h25)

**Rótulos (10h16):** o usuário mandou `cd07b_dup_s4b_rotulos.csv` (sha256 `cf1d1075c04a…`). O CSV tem observações em 3 itens, com comentários do usuário e sem trecho de notícia. O Claude não guardou o arquivo.

**Conferência do Claude antes do `avaliar`** (sem a chave das faixas, que fica no WSL):
- os 60 itens e endereços são iguais aos da amostra do espelho (`cd07b_dup_auditoria.csv`; amostra `8c36449bf1a7…`);
- **respostas:** 55 "sim" e 5 "não" (itens 21, 25, 36, 52 e 55, agendas de ofertas ou de pagamentos de semanas diferentes);
- as observações dos itens 1, 41 e 47 ("parte igual, parte diferente") descrevem a mesma ocasião, que é "sim" pela definição;
- pelos endereços, nenhum rótulo contraria a definição. O único caso com datas aparentemente diferentes, o item 54, confere: o Copom subiu a Selic para 15% em 18/06/2025, e 19/06/2025 foi Corpus Christi, sem pregão. O "primeiro pregão com Selic a 15%" foi, portanto, em 20/06/2025, a mesma data do fechamento do IFIX do outro texto;
- nenhum rótulo foi mudado.

**`avaliar` (10h20; SIM às 10h21):** gravado em `registry/cd07b_dup_v2`. A cópia sem texto e sem as observações está no espelho, em `registros/2026-12-02/cd07b_dup_s4b/`, conferida pelo Claude com `sha256sum -c` às 10h21:
- manifesto: script `9bcdb11f…`, amostra `8c36449b…`, rótulos `cf1d1075…`, cálculo `df222212…`, regra `entre_fontes`, lote comparar e limiar 0,7;
- marcas: `cd07b_dup_marcas.csv` (`6e47ff3f…`).

| Faixa | Sim | Precisão | Wilson 95% | Resultado |
|---|---|---|---|---|
| 0,3–0,5 | 18 de 20 | 0,900 | 0,699 a 0,972 | descritiva |
| 0,5–0,7 | 17 de 20 | 0,850 | 0,640 a 0,948 | não passa |
| ≥ 0,7 | 20 de 20 | 1,000 | 0,839 a 1,000 | passa |

**S4b: LIMIAR 0,7 VALIDADO**, pela regra pré-registrada (se a faixa 0,5–0,7 falha, o limiar sobe para 0,7).
- Os 3 "não" da faixa 0,5–0,7 são os itens 21, 25 e 36, todos agendas de ofertas da semana (fiis × suno), com J de 0,50 a 0,58. É o mesmo padrão de série recorrente visto na S2a, agora entre sites.
- Os 2 "não" da faixa 0,3–0,5 são os itens 52 e 55.

**Marcas no escopo principal:** 665 de 37.601 páginas (1,77%) são quase duplicatas de outra fonte, e o sinal conta só as originais. Nos escopos secundário (1.067) e vídeo (2.630), nenhuma foi marcada.

**Descrição das 665 (tabela de marcas, sem texto; análise do Claude depois do resultado):**
- **por fonte da cópia:** nordesteinvesting 484, fiis 71, suno 28, borainvestir 26, bpmoney 24, moneytimes 13, empiricus 4, investnews 3;
- **pares mais comuns (cópia → original):** nordesteinvesting → fiis 454, fiis → nordesteinvesting 42, borainvestir → clubefiinews 26, fiis → suno 25, bpmoney → acionista 24, suno → fiis 23;
- **dias até a original:** mediana de 0,51, p90 de 1,03 e máximo de 33,1. É republicação, e não série recorrente;
- **sobreposição com as 80 páginas "não é notícia" da S5:** nenhuma.

**Para o artigo:**
- a regra foi escolhida a partir da S2a e validada numa amostra nova e independente (S4b), com semente nova e sem nenhuma página da S2a [dwork2015reusable];
- a republicação entre portais concentra-se num par de fontes (nordesteinvesting → fiis, 68% das marcas) [alonso2013duplicate].

**Consequência para o script 25:** na contagem da V-N8, as cópias entre portais saem pela regra validada (limiar 0,7). Os limites "com e sem a remoção" da proposta (Z6a) ficam só para a notícia que repete o FNET (V-N4).

## N8cp. Páginas com vários fundos, decisão Z8 e aprovação da proposta do script 25 (03/12/2026, 10h24 a 10h29)

**Pergunta do usuário (10h24), antes do "ok":** quando a página tem notícias de dois ou mais fundos, além do principal, como fica a contagem? E como fica a avaliação?

**Resposta do Claude (pelas regras já aprovadas), com um exemplo inventado** (página "Semana dos FIIs" com o XPTO11, que aumentou o lucro, o ABCD11, que anunciou uma oferta, e o QWER11, só numa tabela):
- **contagem C1 (meta de 200, pré-registrada em 20/11):** a página conta 1 para cada fundo citado, sem fundo "principal": +1 para cada um dos três;
- **contagem C2 (descritiva):** só os fundos com frase narrativa que cita o código: XPTO11 e ABCD11, mas não o QWER11;
- **sentimento:**
  - cada frase vai para o fundo que ela cita;
  - a frase sem código ("O fundo também informou que…") não vai para ninguém (N3a);
  - a frase com dois fundos recebe um rótulo só, pela E2a das diretrizes v2 (mesma direção, ou MISTA). A direção por fundo se perde, e isso fica como limitação;
- **V-N2:** a unidade é o par página–fundo. O fundo citado de passagem é CORRETO na pergunta 1 (critério) e NÃO na pergunta 2 (assunto principal, descritiva).

**Ponto levantado pelo Claude:** as páginas de resumo inflam a contagem dos fundos citados de passagem. Numa base em inglês, só cerca de 1 em 3 emissores ligados era o assunto da notícia [gawronsky2026ccfinance, preprint]. Daí a decisão nova:
- **Z8a (recomendada):** mantém a C1 e acrescenta a C3, de sensibilidade, só com vínculos de notícia em que o fundo é relevante (código no título ou no primeiro parágrafo). O critério foi fixado antes dos dados, e o FNET entra igual à C1;
- **Z8b:** só a C1.

**Aprovação (10h29): "ok Z0a a Z8a".** Ficam aprovadas todas as recomendadas da proposta (`claude/proposta_cd25_vinculo_fii_v1.md`, atualizada com a Z8 e a aprovação):
- Z0a, ordem;
- Z1a, V8' e V9';
- Z2a, letras espaçadas;
- Z3a, nomes;
- Z4a, FII citado no FNET;
- Z5a, janela do fundo;
- Z6a, limites só para a V-N4, porque a S4b já foi validada (N8co);
- Z7a, V-N2;
- Z8a, contagem C3.

**Próximo passo (Claude):** implementar a Parte A (`cd05v3_fnet_346.py`, com roteiro e testes) e depois a Parte B.

## N8cq. Parte A do script 25 implementada: `cd05v3_fnet_346.py` 1.0.0 (03/12/2026, 10h30 a 11h06)

**Entrega:** espelho `registros/2026-12-03/cd05v3_v100/` (conferido com `sha256sum -c` às 11h06). A pasta tem:
- `cd05v3_fnet_346.py` (sha256 0201b97a…);
- `modelo_cd05v3.html` (ad5c634b…), a página da V8'/V9';
- `rodar_cd05v3.sh` (676e761b…), com os modos `instalar`, `segmentar`, `sortear`, `abrir` e `avaliar`;
- `INSTRUCOES_CD05V3_100.md`.

**O que o script faz (sem mudar o método do CD05):**
- **Regras.** Importa o CD05 2.1.0 instalado (sha256 695096c0…) e chama as mesmas funções de grupos (S1), versões (S2), segmentação e marcas A1 a A3. As regras não são copiadas, e a 2.1.0 continua instalada.
- **Escala:**
  - os documentos são lidos em blocos e segmentados em paralelo, 12 processos por padrão;
  - `repetida_fii` e `padrao_entre_fiis` saem numa passada numérica, com a definição da 2.1.0. Só conta o passado. O mesmo `available_at` forma um lote que não se enxerga. Padrão = a chave foi vista antes em 3 ou mais outros FIIs;
  - as versões (S2) são ligadas pela função da 2.1.0, com os shingles guardados como hash blake2b de 64 bits. O resultado é o mesmo, salvo colisão de hash, cuja probabilidade é desprezível;
  - trava de memória ao vivo: para sem publicar abaixo de 1,5 GiB disponíveis;
  - a prévia estima a memória da escala (500 B por unidade) e para se passar de 85% do disponível.
- **A4 (Z2a).** A regra é a expressão `(?<!\S)(?:[^\W\d_] ){3,}[^\W\d_](?!\S)`: 4 ou mais letras isoladas em sequência, separadas por um espaço. A unidade recebe `letras_espacadas` e sai da narrativa e das "novas". A coluna fica no fim da tabela de frases; as colunas da 2.1.0 não mudam.

**Decisões de implementação, dentro do que foi aprovado:**
1. **V-E0 do CD05.** O piloto (os documentos da `cd05_v2`) é refeito sozinho. O critério é o da proposta: mesmas unidades (texto, ordem, página) e mesmas marcas locais, mais as colunas que só dependem do texto (tipo, tamanho, chave, repetida no documento). A exceção são as unidades A4, que ficam listadas.
   - O resto é comparado e relatado como **descritivo, sem parar**: fonte do texto, grupo e uso, marcas do passado, narrativa e nova fora da A4, e a tabela de seleção.
   - Motivo: o inventário do CD03 v2 pode trazer status novos, por exemplo uma versão que ficou inativa depois da coleta do piloto. Isso mudaria a seleção sem erro de implementação.
   - A equivalência completa com a 2.1.0 é conferida no self-test.
2. **Fundos novos da V8'/V9' (Z1a: "só entre os 326 fundos novos").** Entram os documentos fora do piloto, com FII vinculado e sem nenhum FII do piloto.
   - Ficam de fora os documentos posteriores dos 20 fundos do piloto, os conjuntos com um fundo do piloto e os documentos sem FII.
   - Na V5 do CD04, "fundos novos" era só "documentos fora do piloto". A definição aqui é mais estrita e segue o texto aprovado.
3. **Espelho.** Recebe só tabelas sem texto: manifesto, resumos, tabela de seleção, V-E0, e o manifesto e as instruções da amostra. As frases, a planilha e a página da auditoria e o CSV rotulado ficam no WSL. A chave só vai ao espelho depois do `avaliar`.

**Verificação da implementação:**
- **Self-test com 369 verificações:**
  - a 2.1.0 inteira roda como oráculo numa escala sintética com fundos novos. A base tem lote de mesma data, frase repetida no próprio fundo e em 3 outros, documento conjunto, documento sem FII, fora do CD02, páginas inconsistentes, os quatro tipos de ligação de versão e unidades A4;
  - o resultado é comparado coluna a coluna, nas frases, na seleção, no resumo por grupo e no custo do filtro. Tudo é igual, salvo as unidades A4;
  - também entram: as marcas numéricas contra a 2.1.0 em dados aleatórios com empates de data (3 sementes); os shingles em hash contra os exatos em 120 pares com caixa, acentos, ligaturas e números; o mesmo resultado com 1 ou 2 processos e lotes diferentes; as travas (V-E0, tipo sem grupo, V5' não aprovada, 2.1.0 com outro sha, manifesto, memória, estimativa, sem sobrescrita); e a fronteira exata do critério 0,90.
- **Mutações:** 20 erros plantados de propósito; o self-test pegou os 20.
- **Ensaio do roteiro** numa cópia sintética do projeto: instalar, segmentar, sortear, página e avaliar. A página foi rotulada num Chromium automático, com 0 erros no console, e o CSV baixado foi aceito.
- **Escala sintética:** 80 mil documentos e 2,3 milhões de unidades em 100 s com 2 processos. O pico do processo principal foi de 1,16 GiB (cerca de 310 B por unidade), depois de guardar o `uso` como categoria e congelar o coletor de lixo antes dos processos (`gc.freeze`).

**Para o artigo:**
- a extensão do CD05 à escala foi verificada contra a implementação de referência (2.1.0) usada como oráculo, coluna a coluna, e por testes de mutação;
- a única mudança de regra é a A4, aprovada antes de ver os dados da escala, e a V-E0 mostra o seu efeito no piloto;
- referências: nenhuma nova. O método é o da 2.1.0, já referenciado.

**Próximo passo:**
- usuário: `instalar` e `segmentar`, mandando a tela da prévia antes do SIM;
- Claude: Parte B (`cd25_vincular_fii.py`), depois a proposta do 26 e a página das 250 frases de notícia de A.

## N8cr. CD05 v3: prévia com V-E0 aprovada e parada pela estimativa de memória (03/12/2026, 11h10 a 11h20)

**Prévia (log `logs/cd05_v3/segmentar_previa_20261203_111028.txt`; tela do usuário às 11h11).** A instalação foi feita antes, sem tela enviada.
- **Entradas:**
  - `cd04_v4` com 67.635 documentos e 21 combinações de categoria e tipo, todas com grupo;
  - 6,3 GiB de memória disponível no início.
- **Piloto refeito sozinho:** 4.582 documentos e 1.019.784 unidades, segmentados em cerca de 10 s com 12 processos.
- **V-E0 do CD05: APROVADA.**
  - unidades e documentos iguais aos da `cd05_v2` (1.019.784 e 4.582), sem nenhuma divergência no critério;
  - **nenhuma diferença descritiva:** sem AVISO, então as marcas do passado, as famílias e a seleção também saíram iguais;
  - **A4 no piloto:** 4.609 unidades com letras espaçadas; 805 delas eram narrativas pela 2.1.0 e saem da narrativa.
- **Estimativa da escala (razão de caracteres 15,2):**
  - cerca de 15,5 milhões de unidades;
  - cerca de 2 min de segmentação;
  - mais 7,2 GiB de memória, a 500 B por unidade, contra 6,0 GiB disponíveis.
- **PARE (código 4):** a estimativa passa de 85% da memória disponível. Nada foi publicado.

**Leitura do Claude:**
- **a memória disponível caiu à metade:** nas prévias do CD04 (30/11) eram cerca de 12,0 GiB, e agora 6,3 GiB. Algo ocupa cerca de 6 GiB no WSL. Foi pedida ao usuário a lista dos processos que mais usam memória;
- **a estimativa é grosseira:** os 500 B por unidade vêm da escala sintética (cerca de 310 B medidos, com margem). Nessa medida, parte é texto que passa pelo processo principal e memória que o alocador não devolve;
- **a trava ao vivo da 1.0.0 só age durante a segmentação.** Nas fases seguintes (marcas do passado, resumos, gravação), a falta de memória faria o Linux matar o processo. Nada seria publicado, mas sobraria a pasta temporária.

**Opções levadas ao usuário (decisão pendente):**
- **M1 (recomendada):** revisão 1.0.1, só de implementação, com o mesmo método e as mesmas saídas:
  - os processos gravam o texto direto no disco, e o processo principal guarda só números, em tipos compactos;
  - trava ao vivo em todas as fases: para sem publicar e apaga a pasta temporária;
  - estimativa medida no próprio piloto;
  - self-test com igualdade contra a 1.0.0 e contra a 2.1.0.
- **M2:** liberar a memória do WSL e rodar a 1.0.0 como está, com o risco descrito acima fora da segmentação.

## N8cs. CD05 v3: "ok M1" e revisão 1.0.1 entregue (03/12/2026, 11h19 a 11h56)

**Memória no WSL (tela do usuário, 11h19):**
- 9,7 GiB no total e 7,4 GiB disponíveis;
- a coleta das datas 1.0.2 rodava havia 2h30 e ocupava 1,0 GB;
- o VS Code somava cerca de 1,1 GB.

A queda em relação aos cerca de 12 GiB de 30/11 vem do total menor do WSL e desses processos. O Claude recomendou não parar a coleta.

**Aprovação (11h20): "ok M1".**

**Entrega:** `registros/2026-12-03/cd05v3_v101/`, conferida no espelho com `sha256sum -c` às 11h56:
- `cd05v3_fnet_346.py` 1.0.1 (sha256 ce4c0c6451bb…);
- `modelo_cd05v3.html`, igual ao da 1.0.0;
- `rodar_cd05v3.sh` (6bdfcac6ae71…);
- `INSTRUCOES_CD05V3_101.md`.

**O que mudou (só implementação; método e saídas iguais):**
1. **Processo vigiado.** O `segmentar` roda num processo filho, num grupo de processos próprio. O supervisor confere a memória disponível a cada 0,25 s, em todas as fases. Abaixo de 1,5 GiB, se o filho for encerrado pelo sistema (por exemplo, pelo OOM do Linux) ou com Ctrl+C, ele mata o grupo, não publica e apaga a pasta temporária. A saída do filho chega à tela por um cano.
2. **Texto direto no disco.** Os processos de segmentação gravam o texto num parquet por lote, e ao processo principal voltam só arrays numéricos.
3. **Menos memória nas fases seguintes.** As marcas do passado usam inteiros de 32 bits onde cabem e apagam os temporários logo. Os resumos da 2.1.0 recebem tabelas estreitas, só com as colunas que cada um lê.
4. **Estimativa de memória.**
   - O teto é de 250 B por unidade, com margem de 1,25. Numa base sintética do tamanho real (15,4 milhões de unidades, 1,08 bilhão de caracteres), o pico do processo principal foi de 3,3 GiB, cerca de 190 B por unidade acima da base.
   - A medida do piloto (VmHWM, zerado por `clear_refs`) é mostrada, e só é usada se ficar abaixo do teto. Num piloto sintético de 740 mil unidades ela deu 487 B por unidade, porque inclui custos fixos de leitura e de alocação.
   - Para os dados reais, a estimativa passa de cerca de 7,2 GiB para cerca de 4,5 GiB.
5. **Instalação.** O `instalar` guarda a 1.0.0 (0201b97a…) em `archive/CD05V3_R100_<data>/`. A 1.0.0 não publicou nada.

**Verificação:**
- **self-test:** 375 verificações, aprovado também com o SIGINT ignorado, como no segundo plano do roteiro;
- **mutações:** 24 de 24 pegas. A conferência da ordem dos lotes é defensiva: nenhum caso a dispara, e ela ficou fora da contagem;
- **igualdade 1.0.0 × 1.0.1:** 80 mil documentos sintéticos e 2,28 milhões de unidades; frases, seleção, resumo por grupo, resumo, V-E0 e piloto na escala idênticos;
- **ensaio parecido com o real:**
  - a 2.1.0 gerou a `cd05_v2` com 4.634 documentos e 738.598 unidades, e 62 mil documentos de 326 fundos novos foram acrescentados;
  - V-E0 aprovada;
  - escala com 10.722.752 unidades publicada em 4 min, com 2 processos;
  - memória disponível mínima de 5,3 GiB, com 7,0 GiB no início;
- **ensaio do roteiro:** instalação sobre a 1.0.0 (guardada em `archive/`), prévia, gravação, sorteio, página rotulada no Chromium (0 erros), avaliação e reinstalação. Nenhuma pasta temporária sobrou, e nenhum texto foi ao espelho.

**Próximo passo do usuário:** `instalar` e `segmentar` da 1.0.1, mandando a tela da prévia antes do SIM.

## N8ct. Datas 1.0.2: coleta concluída, com 17.191 incompletas (03/12/2026, 08h31 a 11h55)

**Execução (tela do usuário, 11h55):**
- `parar`, `instalar` (self-test 62 de 62; a 1.0.1 foi para `archive/CD07b_DATAS_R101_20261203/`) e `coletar` pelo celular;
- **prévia:** sonda de `fiis.com.br/noticias/` com 7 páginas em 3,7 s; página de teste em 18,4 s;
- **coleta:** de 08h34 a 11h54 (3h20).

**Plano da sonda:**
- 40 prefixos (37.244 notícias, 881 páginas) e 357 notícias em consulta exata, em cerca de 1.249 pedidos;
- grupos de site inteiro com mais páginas que notícias foram para o modo exato: `exame.com/` (512 páginas), `infomoney.com.br/` (1.290) e outros;
- nenhum prefixo ficou sem paginação.

**Resultado** (espelho `registros/2026-12-02/cd07b_datas_coleta/`, conferido pelo Claude com `sha256sum -c`):
- 1.430 pedidos na rede, 59 do cache, **44 falhas**, 0 respostas 429, 76 MB;
- 37.601 notícias: **20.410 completas** (16.321 com E1 e 4.089 sem captura) e **17.191 incompletas**;
- **onde estão as incompletas:** basta uma página com falha para o grupo inteiro ficar incompleto, e as 44 falhas caíram em prefixos grandes:

| Site | Incompletas |
|---|---|
| suno | 6.184 de 6.184 |
| moneytimes | 3.858 de 3.858 |
| infomoney | 3.184 de 3.297 |
| acionista | 2.731 de 2.731 |
| exame | 404 de 453 |
| monitordomercado | 233 |
| investnews | 200 |
| capitalist | 166 |
| forbes | 106 |
| mercadohoje | 86 |
| borainvestir | 39 |

**12h38: a nova rodada parou na prévia** (log `coletar_previa_20261203_123807.txt`). O robots.txt e a sonda responderam (7 páginas em 5,5 s), mas a página de teste (`fiis.com.br/noticias/`, página 0) voltou com **503 do Wayback** (serviço indisponível, falha do lado do arquivo). Nada foi gravado. Orientação: testar a resposta com um pedido manual e repetir o `coletar` alguns minutos depois.

**Leitura:** o `avaliar` não grava com mais de 20 incompletas. Pela regra da 1.0.2, as páginas com resposta 200 ficam no cache, e uma nova rodada do `coletar` só pede de novo as 44 que falharam (cerca de 5 min pelo celular). **Próximo passo do usuário:** `coletar` de novo, pelo roteador do celular, e depois `avaliar`.

**Segunda rodada (12h42 a 12h52; log `coletar_20261203_124204.txt`, no mesmo espelho):**
- a prévia passou na segunda tentativa, 4 min depois do 503;
- o plano saiu igual ao da primeira rodada (40 prefixos e 357 notícias em consulta exata), agora todo respondido pelo cache;
- **resultado:** 57 pedidos na rede, 1.253 do cache, **2 falhas**, 0 respostas 429, 4 MB;
- **3.934 incompletas**, em 2 prefixos: `moneytimes.com.br/` (3.858, 265 páginas) e `exame.com/mercado-imobiliario/` (76, 4 páginas). As outras 13.257 incompletas da primeira rodada ficaram completas.

**Leitura:** a regra da 1.0.2 funcionou como previsto, porque só as páginas com falha foram pedidas de novo. Faltam 2 páginas. **Próximo passo do usuário:** mais um `coletar`, pelo celular, e depois o `avaliar` (que só grava com até 20 incompletas).

**Terceira rodada (13h32 a 13h36; log `coletar_20261203_133252.txt`; `coleta_estado.json` conferido no espelho):**
- prévia ok, com o Wayback mais lento: página de teste em 39,6 s;
- **resultado:** 4 pedidos na rede, 1.295 do cache, **0 falhas**, 0 respostas 429, 0,2 MB;
- **37.601 notícias, 0 incompletas.** Horizonte do índice paginado: 03/12/2026, 04h18 UTC.

**Observação sobre o roteiro:** a linha "Próximo passo: ... avaliar" aparece mesmo com incompletas acima do limite do `avaliar`. A linha anterior ("rode 'coletar' de novo") é a que vale. Ajustar a mensagem numa revisão futura; o resultado não muda.

**Coleta completa em três rodadas** (08h34 a 13h36): 1.491 pedidos na rede no total (1.430 + 57 + 4), cerca de 80 MB. **Próximo passo do usuário:** `avaliar` (prévia, tela antes do SIM). Antes de gravar, ele confere que a E1 é idêntica à da V-N3' nas notícias da amostra que estão no principal da v5.

## N8cu. CD05 v3 1.0.1: instalação, prévia e `cd05_v3` publicada (03/12/2026, 12h44 a 12h49)

**Execução (logs no espelho `registros/2026-12-03/cd05_v3/`, conferidos pelo Claude às 13h07; tela completa recebida às 13h30, igual aos logs):**
- `instalar`: self-test aprovado na cópia do espelho (6 s) e na instalada (10 s), com **374 verificações**. São 375 no contêiner do Claude; a que falta é o `node --check` da página, pulado porque o WSL não tem `node`, como na N8bz. A 1.0.0 foi guardada em `archive/CD05V3_R100_20261203`;
- **prévia** (`segmentar_previa_20261203_124422.txt`):
  - V-E0 **APROVADA**: o piloto refeito saiu igual à `cd05_v2` (1.019.784 unidades e 4.582 documentos); a A4 marca 4.609 unidades e tira 805 da narrativa;
  - memória medida no piloto: **81 B por unidade**, abaixo do teto de 250, e por isso usada;
  - estimativa: cerca de 15,5 milhões de unidades, 2 min e **mais 1,5 GiB**, com 6,5 GiB disponíveis;
  - memória disponível mínima na prévia: 6,0 GiB;
- **gravação** (`segmentar_20261203_124422.txt`; 12 processos):
  - a medida do piloto deu 111 B por unidade, e a estimativa subiu para mais 2,0 GiB (disponíveis 6,2 GiB). A medida variou entre as duas rodadas (81 e 111 B), sempre abaixo do teto;
  - escala: 67.635 documentos em 139 s; total de 2,6 min;
  - **memória disponível mínima: 4,1 GiB**, sem acionar a trava (1,5 GiB).

**`registry/cd05_v3` (manifesto de 03/12, 15h49 UTC; revisão 1.0.1):**

| Medida | Valor |
|---|---|
| Documentos | 67.635 |
| Uso principal | 41.954 |
| Uso sensibilidade | 16.190 |
| Fora do sentimento (G4) | 8.750 |
| Fora do CD02 | 741 |
| Unidades | 14.718.287 |
| Narrativas | 2.994.755 |
| Narrativas novas | 879.546 |
| Documentos sem FII vinculado | 0 |

- **versões:** 64.271 apresentações; 3.265 reapresentações por chave única, 79 de versão inativa, 19 sem anterior e 1 por similaridade;
- **A4 (letras espaçadas):** 31.592 unidades marcadas, das quais 3.570 saem da narrativa;
- **custo do filtro em G1 e G2:** de 2.678.663 unidades da regra v1, saem 116.445 pela A1 (margem de página) e 344.622 pela A2 (curta), e ficam 2.214.191 narrativas. A perda da A2 é de 2,8% dos caracteres, abaixo do limite de 5%. Ficam 432 documentos principais sem narrativa, de 41.954;
- **sha256 das saídas** (`SHA256SUMS_wsl.txt`):
  - `cd05_documentos_selecao.parquet` 98d44476…;
  - `cd05_manifesto.json` ff2782b3…;
  - `cd05_resumo.txt` 40d020ad…;
  - `cd05_resumo_grupos.csv` 5eb49f1d…;
  - `cd05_ve0.json` 6d9eabaf….

**Piloto dentro da escala (descritivo, fora do critério):**

| Marca nas unidades do piloto | Na `cd05_v2` | Na escala | Mudaram |
|---|---|---|---|
| repetida no mesmo FII | 810.339 | 810.339 | 0 |
| padrão entre FIIs | 222.405 | 473.272 | 250.867 |
| nova | 72.769 | 64.946 | 7.823 |

Nenhum campo das famílias de versões mudou.

**Leitura para o artigo:**
- A marca "padrão entre FIIs" depende de quantos fundos estão na base. Com 346 fundos, mais frases do piloto aparecem também em outros fundos: textos de administrador comum, avisos e modelos de relatório.
- Por isso, 7.823 unidades que eram "novas" no piloto (cerca de 11% de 72.769) deixam de ser na escala.
- O sorteio do padrão-ouro do FNET (14/11) usou a marca da `cd05_v2`. Ele continua válido para a população em que foi sorteado (os 20 fundos do piloto, com a marca da `cd05_v2`), e os pesos dos estratos "nova" e "repetida" valem para essa população, não para a escala.
- **Limitação a declarar:** a marca de repetição é relativa ao conjunto de fundos. Este achado reforça a pendência da amostra complementar dos fundos novos (seção 2 da proposta do 25), que espera a decisão do orientador.

## N8cv. Parte B do script 25: `cd25_vincular_fii.py` 1.0.0 entregue (03/12/2026, 12h43 a 13h09)

**Pedido (12h43):** "Enquanto isso conseguimos adiantar alguma coisa?". Enquanto as datas e o CD05 v3 rodavam, o Claude implementou a Parte B aprovada em 10h29 ("ok Z0a a Z8a"), menos a contagem por fundo, que vai na revisão seguinte.

**Entrega:** `registros/2026-12-03/cd25_v100/`, conferida no espelho com `sha256sum -c` às 13h05:
- `cd25_vincular_fii.py` 1.0.0 (sha256 875963298d1c…, cerca de 1.500 linhas);
- `modelo_cd25_vn2.html` (8712da434284…);
- `rodar_cd25.sh` (72abb886a800…), com `instalar`, `vincular`, `sortear`, `abrir` e `avaliar`;
- `INSTRUCOES_CD25_100.md` (ec9c525a59ac…).

**Dependências conferidas pelo roteiro:**
- `scripts/cd06_noticias.py`: a segmentação e a regra de narrativa são importadas dele e conferidas pelo sha256 (ab960aac…);
- CD05 2.1.0: regras de unidade e expressão do código.

**Entradas:**
- `cd07b_textos_v5`;
- casca: os candidatos e a S5 (`cd07b_casca_v1`);
- S4b (`cd07b_dup_v2`, exigida com `s4b_aprovada` e a regra entre fontes);
- `cd03_v2`, para a identidade e a janela do fundo;
- CD01, para as denominações;
- `cd04_v4` e `cd05_v3`;
- `cd06_v2_noticias`, para a conferência de reprodução.

**Como cada decisão foi implementada:**
- **FNET:**
  - o documento é ligado pelo CNPJ (`cd04_documento_fii`). Se o mapa documento → fundo da `cd04_v4` diferir do da `cd05_v3`, o script para (Parada 3);
  - as unidades de uso principal e de sensibilidade ligam ao emissor; `fora_sentimento` não entra;
  - **Z4a:** um código de outro dos 346 numa frase vira uma linha `citado`, sem sentimento. A busca é vetorizada (pré-filtro por expressão no pyarrow).
- **Notícias, nível 1 (código):**
  - a expressão do CD06, filtrada pelos 346, no título e no corpo;
  - antes da busca, saem só os invisíveis U+200B a U+200D, U+2060, U+FEFF e U+00AD;
  - as variantes 12, 13 e 14 e o fracionário F não ligam e são contados à parte;
  - todas as páginas da v5 entram. O escopo, a janela, a S5 (`nao_e_noticia`) e a S4b (`quase_duplicata`) ficam em colunas, para a contagem.
- **Z5a (janela do fundo):** vai da primeira à última entrega do fundo na `cd03_v2`. Fica aberta para trás quando a primeira entrega é anterior a 01/07/2016, o início do FNET. Usa a data declarada da notícia, provisória até a decisão V1a × D1. Fora da janela, a marca é `fora_janela_fii`.
- **Z3a (nível 2, nome):**
  - entram o nome de pregão, o nome registrado e as denominações do CD01;
  - tudo sem acento e sem diferença de maiúsculas, com correspondência por índice de palavras e o nome mais longo primeiro;
  - os nomes de mais de um fundo ficam excluídos;
  - o contexto `fii|fiis|fundo|fundos|imobiliario` tem de estar na mesma frase;
  - o fundo já ligado pelo código na página não ganha um vínculo por nome;
  - o vínculo fica marcado e fora da contagem.
- **Relevância (descritiva):** número de menções, código no título e código no primeiro parágrafo.
- **Conferência de reprodução do CD06, automática:** o vincular confere os sha256 do manifesto do CD06 (v5, casca e cd03). Depois refaz a população e as frases, e exige que batam:
  - as 37.419 notícias, das quais 30.523 com frase elegível;
  - as 164.197 frases;
  - a chave e o número de frases de cada uma das 250 sorteadas.
  
  Se algo não bater, nada é publicado. Frases mudadas pela retirada dos invisíveis ficam listadas.
- **V-N2, pré-registrada:**
  - **população:** vínculos por código de páginas no principal, na janela da CD07b, fora da S5, dentro da janela do fundo e fora da S4b;
  - **amostra:** 200 vínculos por código (amostragem aleatória simples, semente 20261221), mais 30 por nome (estrato descritivo, semente 202612211). A ordem da página usa a semente 202612212;
  - **perguntas:** P1 (o texto fala deste fundo?) e P2 (o fundo é o assunto principal?). A P2 é descritiva e mede o *proxy* da C3;
  - **critério:** proporção correta ≥ 0,95 e limite inferior de Wilson ≥ 0,90 [wilson1927; brown2001interval]. INCERTO conta como não: 190 de 200 aprova, 189 reprova.
- **Saídas** (`registry/cd25_v1`, com manifesto):
  - `cd25_documento_fii.parquet`;
  - `cd25_frase_fii_noticias.parquet` e `cd25_frase_fii_fnet.parquet`, sem texto;
  - `cd25_por_fii.csv`, `cd25_resumo.txt` e `cd25_reproducao_cd06.json`.
  
  A V-N2 grava em `registry/cd25_vn2_amostra` e em `registry/cd25_vn2`.

**Desvios em relação à proposta, a registrar:**
1. **A tabela de frases foi dividida em duas** (notícias e FNET). As colunas de cada fonte são diferentes, e a do FNET tem cerca de 10 milhões de linhas.
2. **A comparação com o índice da fase 1 ainda não foi implementada:** notícias ligadas pelo índice e não pelo texto, e o contrário, por fonte. É uma conferência descritiva da seção 3.2 da proposta e vai no modo `cobertura` (revisão 1.1.0), junto com a V-N8 (C1, C2 e C3) e a V-N4 por contenção. Isso não muda o vínculo nem a V-N2.

**Verificação:**
- **self-test:** 65 verificações. Cobrem:
  - o código: dentro de palavra, em minúsculas, as variantes, o fracionário, com invisível no meio e fora dos 346;
  - a janela do fundo, para trás e para a frente;
  - os nomes: com e sem contexto, ambíguo, contido em outro, e o fundo já ligado pelo código;
  - S5, S4b e o escopo vídeo;
  - a reprodução do CD06, certa e com falha;
  - o FNET pelo CNPJ, a divergência entre `cd04` e `cd05_v3` e a Z4a;
  - a V-N2: sorteio, página e critério na fronteira exata;
- **mutações:** 23 de 23 pegas, refeitas às 13h08 no arquivo final. Três mutações escaparam durante o desenvolvimento, e cada uma ganhou um teste:
  - "nome mesmo com código";
  - "sobrescrita";
  - uma contagem fixa no resumo;
- **desempenho:** 42 mil notícias sintéticas, com 179 milhões de caracteres, em cerca de 91 s; 10,7 milhões de unidades do FNET em cerca de 7 s;
- **ensaio do roteiro com os arquivos finais:**
  - instalação;
  - vincular, com a reprodução do CD06 APROVADA;
  - sorteio;
  - página da V-N2 num Chromium automático, com 0 erros, CSV parcial e completo e progresso mantido ao recarregar;
  - avaliar gravado.

**Privacidade:** a página da V-N2 (com texto), a chave da amostra e o CSV rotulado ficam só no WSL. Ao espelho vão só tabelas sem texto.

**Próximo passo do usuário:** `instalar` e `vincular` (prévia), mandando a tela antes do SIM; depois, `sortear` e a rotulagem dos 230 itens, que leva cerca de 45 a 60 min.


## N8cw. CD25 1.0.0: instalação, vínculo publicado e retrato das páginas com vários fundos (03/12/2026, 13h33 a 13h45)

**Execução (tela do usuário às 13h38; logs `vincular_previa_20261203_133340.txt` e `vincular_20261203_133340.txt` no espelho `registros/2026-12-03/cd25_v1/`, conferidos pelo Claude com `sha256sum -c`):**
- `instalar`: self-test aprovado na cópia do espelho e na instalada, com **64 verificações**. São 65 no contêiner do Claude; a que falta é o `node --check` da página, pulado porque o WSL não tem `node`;
- `vincular`: o usuário rodou a prévia e digitou SIM em seguida, sem mandar a tela antes. A prévia não tinha problema, e a gravação repetiu os mesmos números;
- notícias em cerca de 95 s; FNET (14,7 milhões de unidades) em 7 a 10 s.

**Conferência de reprodução do CD06: APROVADA.**
- 37.419 notícias, das quais 30.523 com frase elegível, e 164.197 frases, iguais às do CD06;
- 250 de 250 frases sorteadas reproduzidas, sem falhas;
- a retirada dos invisíveis muda o texto das frases elegíveis de 551 notícias, sem mudar as contagens nem as sorteadas.

**`registry/cd25_v1`** (manifesto de 03/12, 16h37 UTC; revisão 1.0.0; sha256 no espelho):
- `cd25_documento_fii.parquet` 885f6528…;
- `cd25_manifesto.json` 88bd0a59…;
- `cd25_por_fii.csv` 046882e5…;
- `cd25_reproducao_cd06.json` bc683a58…;
- `cd25_resumo.txt` e24810851b22….

**Números (resumo do script):**
- **FIIs:** 346. Nomes de fundo usados: 1.459; excluídos por serem de mais de um fundo: 2. Janelas abertas para trás (Z5a): 92.
- **FNET:**
  - 67.635 documentos, todos ligados ao emissor pelo CNPJ (0 sem FII);
  - 14.469.296 unidades ligadas ao emissor (as 14.718.287 da `cd05_v3`, menos as 248.991 do G4);
  - **Z4a:** 90.581 pares documento–FII citado (129.911 unidades, sem sentimento).
- **Notícias:**
  - 42.315 páginas da v5: principal 38.618 (37.601 na janela e 1.017 fora), vídeo 2.630 e secundário 1.067;
  - **nível 1 (código):** 157.121 vínculos página–FII;
  - **nível 2 (nome, fora da contagem):** 2.506 vínculos;
  - **invisíveis:** estão em 631 páginas, mas só 1 código (no título) aparece depois da retirada;
  - **não ligam:** 954 variantes (12, 13, 14), 0 fracionários e 58.927 menções a códigos fora dos 346;
  - **contagem principal** (nível 1, principal, dentro da janela do painel, sem as 80 da S5): **151.795 vínculos em 31.685 páginas**. Fora da janela do fundo: 135; quase duplicatas (S4b): 1.900;
  - **relevância (descritiva):** código no título em 26.051; no primeiro parágrafo em 20.405; 3 ou mais menções em 35.580;
  - **frases elegíveis com mais de um fundo:** 40.724 de 189.086 (21,5%). É a fração afetada pela regra E2a (um rótulo por frase).

**Retrato das páginas com vários fundos** (análise descritiva do Claude, depois da publicação, na tabela sem texto do espelho; não é a V-N8):

| FIIs na página | Páginas | Vínculos | % dos vínculos |
|---|---|---|---|
| 1 | 16.736 | 16.736 | 11,0 |
| 2 | 3.108 | 6.216 | 4,1 |
| 3 | 2.022 | 6.066 | 4,0 |
| 4 a 5 | 2.494 | 11.085 | 7,3 |
| 6 a 10 | 4.462 | 35.564 | 23,4 |
| 11 a 20 | 2.009 | 27.385 | 18,0 |
| 21 a 50 | 573 | 18.425 | 12,1 |
| mais de 50 | 281 | 30.318 | 20,0 |

- A mediana é de 1 fundo por página, e a média é de 4,79. Metade das páginas cita um fundo só, mas **74% dos vínculos vêm de páginas com 6 ou mais fundos**, e 20% vêm de 281 páginas com mais de 50 (tabelas, agendas e rankings).
- **Só 19,6% dos vínculos são "relevantes"** (código no título ou no primeiro parágrafo: 29.809 de 151.795), e 51,6% têm pelo menos uma frase elegível (78.396).
- **Por fonte**, fundos por página e % de vínculos relevantes:
  - fiis 4,30 e 28,4%;
  - suno 5,99 e 15,3%;
  - moneytimes 6,67 e 2,0%;
  - infomoney 8,09 e 7,9%;
  - orionresearch 8,83 e 10,6%;
  - acionista 2,13 e 49,0%;
  - borainvestir 17,25 e 0%.
- **Comparação:** pelo índice da fase 1 (N8cm) eram 27.174 pares notícia–FII. O corpo do texto traz cerca de 5,6 vezes mais, quase todos em listas e tabelas.

**Estimativa preliminar da cobertura por fundo** (análise do Claude; **não é a V-N8**: falta a retirada da V-N4, e as datas ainda são as declaradas). FNET por família de versões (G1, G2, G3 e G5). Notícias do principal, nível 1, dentro da janela do fundo e sem as quase duplicatas da S4b (1.898).

| Contagem | Mediana por FII | FIIs com 200 ou mais |
|---|---|---|
| FNET sozinho | 144 | 109 |
| C1 (meta, pré-registrada) | 361 | 260 de 346 |
| C2 (com frase elegível) | 233 | 199 |
| C3 (só relevantes) | 178 | 157 |

- **Sem notícia:** 8 FIIs ficam sem nenhuma notícia na C1, e 40 sem notícia relevante.
- **Por ano de início do fundo** (primeira entrega no FNET), quantos atingem 200 na C1 e na C3:
  - até 2017: 98 e 84 de 110;
  - 2018–19: 56 e 37 de 62;
  - 2020–21: 72 e 26 de 88;
  - 2022–23: 26 e 9 de 47;
  - 2024–26: 8 e 1 de 39.
- A C1 sem a V-N4 é um limite alto: a retirada da V-N4 só pode diminuir a contagem.

**Leitura para o artigo:**
- a meta de 200 pela C1 é atingida por cerca de 3/4 dos fundos, mas boa parte dessa contagem vem de páginas-lista em que o fundo só aparece numa tabela. A C3, de sensibilidade (Z8a, critério fixado antes dos dados), fica perto da estimativa da N8cm (157 contra 165);
- a diferença entre C1 e C3 tem de ser relatada junto com a meta, porque a C1 sozinha passa a ideia de uma cobertura informativa que não existe;
- a V-N2 sorteia vínculos, não páginas. Por isso cerca de 3/4 da amostra deve vir de páginas com 6 ou mais fundos. A pergunta 1 (o código se refere ao fundo, mesmo de passagem) deve dar alta; a pergunta 2 (assunto principal), descritiva, mede quanto da C1 é informativo. É o desenho aprovado (Z7a e Z8a), sem mudança.

**Próximo passo do usuário:** `sortear` da V-N2 e rotulagem dos 230 itens.

## N8cx. Datas 1.0.2: `avaliar` gravado e o que fica para decidir (03/12/2026, 13h47 a 13h55)

**Prévia (13h47; o usuário mandou a tela antes do SIM, como pedido):**
- 37.601 notícias; coleta terminada às 13h36; horizonte do índice paginado 03/12, 04h18 UTC;
- **conferência com a V-N3': 191 de 191 iguais**, 0 diferentes e 0 explicadas pelo horizonte. Ficaram fora da população 9 notícias da amostra (capitalizo e daytradebrasil, hoje no escopo secundário);
- o Claude liberou o SIM às 13h48.

**Gravação (13h49):** `registry/cd07b_datas_v1`; espelho `registros/2026-12-02/cd07b_datas/`, conferido pelo Claude com `sha256sum -c`. Sha256:
- `cd07b_datas.csv` 7e07ce94ebff…;
- `cd07b_datas_manifesto.json` 9cdbb1a5e4ac…;
- `cd07b_datas_por_ano.csv` 2496ac874094…;
- `cd07b_datas_por_fonte.csv` 3618f728004d…;
- `cd07b_datas_resumo.txt` ecef2f1c4971….

**Resultado (V1a com a opção B, só a E1):**

| Classe | Notícias | % |
|---|---|---|
| confirma (T − D ≤ 7 dias) | 11.359 | 30,2 |
| tardia | 18.577 | 49,4 |
| sem evidência | 7.665 | 20,4 |
| incompleta | 0 | 0 |

- **Com evidência, que entram na análise principal pela V1a:** 29.936 (79,6%).
- **T − D:** mediana de 18,7 dias, p10 de 0,0 e p90 de 384,3 dias.
- **Evidência mais de 1 dia antes da data declarada:** 65. **Atualizadas mais de 24 h depois (U1):** 3.226.
- **Modo da E1:** prefixo 37.244, exato 357.
- **Coerência com a amostra da V-N3'** (200 notícias): lá eram 31,5% confirma, 49,5% tardia e 19% sem evidência, contra 30,2%, 49,4% e 20,4% aqui.
- **Por fonte (sem evidência):** acionista 1.903 de 2.731 (70%), monitordomercado 122 de 233, fiis 2.086 de 11.148, infomoney 470 de 3.297. **Confirmam mais:** moneytimes 2.542 de 3.858 e infomoney 2.345 de 3.297.
- **Por ano:**
  - nenhuma notícia de 2010 a 2018 (1.091 notícias, 2,9%) confirma: são tardias ou sem evidência;
  - a confirmação começa em 2019 e é maior em 2021 e 2022 (60% e 62%);
  - em 2024 a 2026 é de cerca de 20%.

**Efeito na semana do painel** (análise descritiva do Claude, na tabela sem texto, sem nenhum resultado de previsão). Nas 29.936 com evidência, comparando `available_at` pela evidência (T + 7) com `available_at` pela data declarada (D + 7), na semana W-FRI:
- mesma semana: 29,5%;
- 1 semana ou mais depois: 70,3%;
- mais de 4 semanas depois: 39,0%;
- semana anterior: 62 notícias.

**Decisões que ficam (para "ok"; tomar antes de qualquer análise de previsão e sem ver resultados):**
1. **V1a × D1.** A V1a foi aprovada em 02/12, às 07h46, e é a consequência pré-registrada da V-N3' reprovada. A D1 (data declarada na análise principal, com desvio declarado) foi levantada às 18h12 de 02/12 só como saída se a coleta não ficasse pronta. A coleta ficou pronta, e a recomendação do Claude continua sendo manter a V1a, com a data declarada como sensibilidade. O custo da V1a agora está medido: 20,4% das notícias saem, e 70% das que ficam mudam de semana. Esse custo vai relatado como limitação: perda de poder, sem criar efeito falso [ball1988eventdate].
2. **As 65 notícias com captura antes da data declarada** (coluna `anterior`). Pela regra atual, `available_at` = T + 7, o que põe o texto de hoje antes da data em que o site diz que ele foi publicado. Se a página foi atualizada depois, isso olha para a frente. **Recomendado:** `available_at` = max(T, D) + 7 nessas notícias. Isso afeta 0,17% das notícias e se aplica na montagem do painel (27), sem coleta nova.

## N8cy. V-N2: dúvida sobre a P2 em notícia de vários fundos (03/12/2026, 13h59 a 14h02)

**Dúvida do usuário (13h59), no começo da rotulagem, com um exemplo inventado:** o título é "A, B, C e D são destaques do Bom Dia FIIs", e cada fundo tem o seu trecho no texto. Com o fundo B selecionado, a P1 é CORRETO. Mas na P2 ("o fundo é o assunto principal?") não dá para dizer sim ou não, porque a notícia também trata dos outros três.

**Resposta do Claude, pela definição que já estava na página** (fixada antes do sorteio; **sem regra nova**). A página define a P2 como "SIM = a notícia é sobre este fundo; NÃO = ele aparece de passagem". Na P1, a mesma página dá lista, tabela e ranking como exemplos de "de passagem". "Assunto principal" não quer dizer "único assunto":
- **SIM:** o fundo tem conteúdo próprio na notícia, isto é, um trecho com fato, anúncio ou análise sobre ele, mesmo que a notícia trate de outros fundos da mesma forma. É o caso do exemplo;
- **NÃO:** o fundo só aparece como item de lista, tabela, agenda ou ranking (mesmo com um número próprio, como o valor do dividendo), ou é citado uma vez numa notícia sobre outro assunto;
- **INCERTO:** só em dúvida real depois de ler, com observação.

**Por quê:** a P2 mede se o critério da C3 (código no título ou no primeiro parágrafo) separa a notícia com conteúdo sobre o fundo da simples menção. É isso que importa para a contagem de sensibilidade e para o sentimento. Itens já rotulados de outro jeito podem ser revistos pela mesma definição antes de baixar o CSV, porque a P2 é descritiva e nenhum resultado foi visto.

## N8cz. Datas: o usuário não aceita perder 20% das notícias; opções DT1 e DT2 (03/12/2026, 14h04 a 14h15)

**Mensagem do usuário (14h04):** "Sobre as datas, não podemos perder 20% das noticias, principalmente sendo as que mais sairao serao as mais antigas que já são mais dificeis de aparecer, temos que ver isso". É direção, não aprovação.

**Fatos levantados pelo Claude** (`cd07b_datas.csv` do espelho, sem texto; nenhum resultado de previsão):

| Período (data declarada) | Notícias | Sem evidência | % sem evidência | % do total sem evidência | Mediana de T − D nas tardias |
|---|---|---|---|---|---|
| 2010–2018 | 1.091 | 628 | 57,6 | 8,2 | 2.989 dias |
| 2019–2021 | 4.412 | 459 | 10,4 | 6,0 | 379 dias |
| 2022–2023 | 8.949 | 1.288 | 14,4 | 16,8 | 185 dias |
| 2024–2026 | 23.149 | 5.290 | 22,9 | 69,0 | 33 dias |

- **Em proporção,** as antigas perdem mais. Pela V1a, as de 2010 a 2018 que ficam (as tardias) são datadas, na mediana, cerca de 8 anos depois da data declarada. Na prática, o período antigo do painel fica sem notícia;
- **em número,** 69% das perdas são de 2024 a 2026: o arquivo ainda não capturou muitas páginas recentes, e o acionista perde 70% das suas;
- **origem da data declarada:** API do WordPress em 27.775 notícias (33,1% confirmam), JSON-LD em 9.810 (21,9%) e htmldate em 16;
- **data de atualização:** 29.360 notícias têm. Usar max(declarada, atualização) + 7 muda a semana do painel de 2.681 (7,1%); as atualizadas mais de 24 h depois (U1) são 3.226.

**Ponto de partida, sem mudar:** o dataset (pacote do Zenodo) guarda as 37.601 notícias com as duas datas, a declarada e a do arquivo, e a classe. A escolha só decide qual data a análise principal de previsão usa.

**Opções levadas ao usuário (decidir antes de qualquer análise de previsão):**
- **DT1 (recomendada nesta mensagem):** análise principal com a data do site, `available_at` = max(D, data de atualização) + 7, para as 37.601. É desvio declarado do pré-registro, decidido antes dos resultados, e a V1a pré-registrada vai como sensibilidade ao lado [lakens2024deviate; willroth2024bestlaid]. **Motivos:**
  - a V-N3' reprovou por uma hipótese auxiliar falsa, a de que o arquivo captura a notícia em até 7 dias, e não por erro de data mostrado [ainsworth2011archived; salaheldeen2013carbon];
  - as datas declaradas são coerentes (a API e a página discordam em 3 de 38.668), e onde o arquivo vigia de perto elas confirmam (moneytimes 66%, infomoney 71%). Na amostra da V-N3', as 11 notícias com a listagem arquivada na semana confirmaram a data declarada;
  - a data do arquivo mede quando o arquivo passou, não quando o mercado leu: 70% das notícias mudariam de semana, e as antigas seriam datadas anos depois. O erro na data reduz o poder, sem criar efeito falso [ball1988eventdate], mas aqui ele é sistemático;
  - o risco de olhar para a frente com a data do site fica limitado. A atualização é tratada pelo max(D, atualização). As 65 notícias com captura antes da data declarada ficam mais tarde, não mais cedo. Há a folga de 7 dias e a defasagem de 1 semana do painel. **O que não dá para descartar:** data recuada pelo próprio site, que o arquivo não consegue mostrar;
- **DT2:** manter a V1a (pré-registrada, aprovada em 02/12), com a data do site como sensibilidade. É mais protegida contra datas erradas, mas tira 20,4% e muda a semana de 70% das que ficam.

**Literatura:** Information Sciences, nada sobre datar notícias por arquivos da web (busca de 02/12, N8cd); Elsevier, [ball1988eventdate]; outras, [lakens2024deviate], [willroth2024bestlaid], [ainsworth2011archived] e [salaheldeen2013carbon]. Nenhuma entrada nova no bib.

**Mudança de recomendação, para o registro:** em 02/12 (N8cd), o Claude recomendou a V1a. A mudança vem do custo medido na população inteira: as antigas datadas anos depois, 70% de mudança de semana, perdas concentradas em fontes. Ela vem também da prioridade dada pelo usuário à cobertura. Nenhum resultado de previsão existe ainda.

## N8da. Datas: "ok DT1" (03/12/2026, 14h19)

**Aprovação (14h19): "ok DT1".** Fica decidido, antes de qualquer análise de previsão e sem nenhum resultado visto:
- **análise principal:** todas as 37.601 notícias do principal da v5 (menos as 80 da S5, como em todo o dataset de sentimento), com `available_at` = max(data declarada, data de atualização) + 7 dias. Sem data de atualização, vale a declarada + 7. A data de atualização vem de `data_atualizacao_utc`, em `cd07b_datas_v1`;
- **sensibilidade pré-registrada da V-N3' (V1a):** só as 29.936 notícias com evidência no arquivo, com `available_at` = T + 7;
- **sensibilidade U1 (pré-registrada):** sem as 3.226 notícias atualizadas mais de 24 h depois da publicação;
- **as 65 notícias com captura antes da data declarada:** resolvidas pela DT1, porque ficam com a data mais tardia. A decisão separada da N8cx deixa de ser necessária.

**Desvio a relatar** (formato de [willroth2024bestlaid]):
- **planejado:** consequência pré-registrada da V-N3' reprovada, a análise principal só com notícias com evidência, datadas por ela (proposta CD07b v2, seção 5; V1a aprovada em 02/12, às 07h46);
- **feito:** análise principal pela data do site, com a data de atualização quando mais tardia, e a V1a como sensibilidade;
- **quando:** 03/12, às 14h19, depois da coleta completa e antes de qualquer análise de previsão;
- **por quê:** a hipótese auxiliar falsa (arquivo em até 7 dias), as datas coerentes e o custo da V1a, que tira 20,4% das notícias e muda a semana de 70% das que ficam. Detalhes na N8cz [lakens2024deviate];
- **risco que fica:** data recuada pelo próprio site, que o arquivo não mostra. A V1a, como sensibilidade, mostra se o resultado depende disso.

**Onde entra:** na montagem do painel (27) e no pacote do Zenodo. Este traz as três colunas: `available_at` pela DT1, pela V1a e pela data declarada + 7, com a classe da evidência. Nenhum script muda agora; a `cd07b_datas_v1` já tem tudo o que a DT1 precisa.

## N8db. Parte C do script 25: `cd25_vincular_fii.py` 1.1.0, modo `cobertura` (03/12/2026, 15h16 a 15h46)

**Pedido (15h16):** "Estou avaliando. Enquanto isso, se voce puder adiantar algum codigo que consiga, para irmos andando com o projeto." O Claude escolheu o modo `cobertura`, já aprovado (Z6a e Z8a, "ok Z0a a Z8a" às 10h29), com as datas pela DT1 ("ok DT1" às 14h19). Ele não pede decisão nova e fecha o desvio 2 da N8cv: a comparação com o índice da fase 1.

**Entrega:** `registros/2026-12-03/cd25_v110/`, conferida no espelho com `sha256sum -c` às 15h45:
- `cd25_vincular_fii.py` 1.1.0 (sha256 423e2cdd94a2…, cerca de 2.230 linhas);
- `modelo_cd25_vn2.html`, igual ao da 1.0.0 (8712da434284…);
- `rodar_cd25.sh` (2fa1f0fe0061…). O `instalar` guarda a 1.0.0 (875963298d1c…) em `archive/CD25_R100_<data>/`, e há um modo novo, `cobertura`;
- `INSTRUCOES_CD25_110.md` (c45cc986551c…).

Os modos `vincular`, `sortear-vn2` e `avaliar-vn2` não mudam. A página e o sorteio da V-N2 feitos com a 1.0.0 continuam valendo. Depois de instalar a 1.1.0, o `avaliar` usa o roteiro da `cd25_v110`.

**Entradas do `cobertura`, todas conferidas pelo manifesto:**
- `cd25_v1`, com a reprodução do CD06 aprovada. Trava: os manifestos da v5, da `cd05_v3`, da `cd04_v4`, da S5, da S4b e da `cd03_v2` têm de ser os mesmos registrados no vínculo; se não, código 3;
- `cd05_v3/cd05_documentos_selecao.parquet`: família, uso, grupo, número de narrativas e cancelado;
- `cd04_v4/cd04_documentos.parquet`: o texto do FNET, o mesmo que o CD05 usa;
- o corpo das notícias na v5;
- `cd07b_datas_v1`: data declarada e de atualização (DT1);
- o painel `data/processed/06_painel_macro.parquet` (FII, week, `elegivel__U0_26_13`), o mesmo da V-N1 do portão G1;
- os índices da fase 1 (v1, v2, v3 e v3_rep).

**Regras implementadas:**
- **Base das notícias:** vínculos de nível 1, escopo principal, dentro da janela do painel, sem a S5, dentro da janela do fundo (Z5a) e sem a S4b.
- **V-N4** [broder1997resemblance]:
  - contenção dos 5-gramas de palavras do corpo da notícia, sem os invisíveis e sem o título, como na S4b;
  - a normalização é a do CD05 (`CD05.shingles`: NFKC, minúsculas, dígitos trocados por 0, palavras pela `RE_PALAVRA` do CD05);
  - entram os documentos do FNET do mesmo fundo, de qualquer uso, entregues em [D − 7 dias, D]. Se a notícia foi atualizada, entram também os de [M − 7 dias, M]. As duas pontas são incluídas;
  - **Z6a:** a contagem alta tira os vínculos com contenção de 0,8 ou mais, e a baixa os de 0,5 ou mais;
  - a contenção só pela janela da publicação também fica registrada.
- **V-N8:**
  - **C1:** famílias de versões do FNET de uso principal ou sensibilidade (G1, G2, G3 e G5), com entrega dentro da janela do painel pela data de Brasília (04/01/2010 a 10/08/2026), mais as notícias da base sem a V-N4, em duas versões, alta e baixa;
  - **C2:** famílias com pelo menos uma narrativa, mais as notícias da C1 alta com frase elegível;
  - **C3:** o FNET da C1, mais as notícias da C1 alta com o código no título ou no primeiro parágrafo (Z8a);
  - meta de 200, com a lista dos fundos que mudam de lado entre a alta e a baixa;
  - comparação entre os fundos que atingem e os que não atingem, por ano de início no FNET.
- **V-N1:** semanas W-FRI elegíveis do painel com pelo menos uma notícia da C1 alta. A semana vem da data DT1 em Brasília. Limiar de 25%, com o recorte 2017–2026. A fração de semanas com algum documento (FNET ou notícia) é descritiva.
- **Índice × texto:** nas páginas do principal na janela, sem a S5, os pares fundo–página achados só pelo texto (nível 1), só pelo índice (campo `fiis`, só os 346) e pelos dois, por fonte. Também as páginas que não estão em nenhum índice.

**Decisões de implementação, dentro do aprovado (para o registro):**
1. **Janela da atualização na V-N4.** A proposta dizia "7 dias anteriores" à notícia, com a data provisória até a datação. Pela DT1, o texto guardado é o da última atualização. Por isso a janela também cobre os 7 dias antes da atualização, e a contenção só pela publicação fica ao lado.
2. **Título fora da V-N4**, como na S4b (os portais reescrevem títulos).
3. **Documentos fora do CD02** (sem texto) não entram na C1 do FNET. Famílias com todos os documentos cancelados entram, mas são contadas à parte.
4. **Os 5-gramas viram inteiros de 64 bits:** blake2b de 8 bytes por palavra, combinado de forma polinomial módulo 2^64, para caber na memória. O self-test confere contra os conjuntos de texto do CD05 em 200 textos e 300 trios: mesma contagem, sem colisão, e mesma contenção.
5. **Janela do painel no FNET pela data de Brasília,** como o painel W-FRI. Há 2.316 documentos de emissor entregues depois de 10/08/2026, que ficam fora e são contados à parte.

**Verificação:**
- **self-test:** 103 verificações (eram 65);
- **mutações:** 59 de 59 pegas, sendo 23 da 1.0.0 e 36 novas. Na primeira rodada das novas, 4 escaparam: contagem baixa pela contenção da publicação, dígitos e maiúsculas fora da normalização, e o fuso da janela do painel. Para cada uma foi acrescentado um teste;
- **ensaio do roteiro:** 14 de 14, num projeto com a 1.0.0 instalada, o vínculo e o sorteio da V-N2 feitos por ela. Cobre:
  - a instalação da 1.1.0, com a 1.0.0 guardada;
  - a recusa do roteiro antigo;
  - o `cobertura` com prévia, gravação e espelho sem texto, com o sha256 conferido;
  - a recusa de gravar de novo;
  - o `avaliar` da V-N2 pelo roteiro novo;
- **escala sintética** (67.600 documentos do FNET com cerca de 1,1 bilhão de caracteres, 42.315 notícias e 151 mil vínculos): 96 s, com pico de memória de 2,6 GB.

**Próximo passo do usuário:** `instalar` e `cobertura` da 1.1.0, com a tela da prévia antes do SIM.

## N8dc. CD05 v3: V8' e V9' nos fundos novos, APROVADAS (03/12/2026, 15h12 a 15h51)

**Sorteio (15h12; `sortear_20261203_151211.txt`; espelho `registros/2026-12-03/cd05_v3_auditoria_amostra/`, conferido):**
- fundos novos (Z1a): 63.053 documentos fora do piloto, com FII vinculado e sem nenhum dos 20 fundos do piloto;
- **V8':** 30 unidades narrativas, de uma população de 2.082.237, com semente 20261222;
- **V9':** 30 pares de versões ligadas, de 3.089, com semente 20261223;
- manifesto da `cd05_v3` ff2782b3…; script 1.0.1 (ce4c0c6451bb…); modelo ad5c634b….

**Rótulos (CSV recebido às 15h49; um rotulador, o autor, como no piloto):** uma observação, no item 58 ("versão anterior está sem texto, e a nova versão contém texto"), sem trecho de documento. O Claude conferiu os rótulos e não guardou o CSV.

**`avaliar` (15h51; o usuário mandou a prévia antes do SIM; gravado em `registry/cd05_v3_auditoria`).** Espelho `registros/2026-12-03/cd05_v3_auditoria/`, conferido pelo Claude com `sha256sum -c`, sem as observações:
- `cd05_v3_auditoria_chave.csv` 326f752090c3…;
- `cd05_v3_avaliacao.json` 51cbfb9c6b43…;
- `cd05_v3_avaliacao_manifesto.json` a948aa09c01e…;
- `cd05_v3_avaliacao_resumo.txt` 32e2b7787a8b….

| Auditoria | Resultado | Wilson 95% | Critério | Situação |
|---|---|---|---|---|
| V8', frase bem cortada | 30 OK de 30 (1,00) | 0,887 a 1,000 | ≥ 0,90 | **APROVADA** |
| V9', ligação de versões certa | 28 de 30 (0,933) | 0,787 a 0,982 | ≥ 0,90 | **APROVADA** |

- **V9' por rótulo:** 27 MESMO_DOCUMENTO, 1 ARQUIVO_TROCADO e 2 DOCUMENTO_DIFERENTE.
- **Por tipo de ligação:** chave única 26 / 2 / 1; versão inativa 1 MESMO_DOCUMENTO.
- **Item 58 (RBDS11, aviso aos cotistas):** a versão 1 tem 0 caracteres (extração com ERRO) e a versão 2 tem 472. O rótulo foi ARQUIVO_TROCADO. MESMO_DOCUMENTO também contaria como ligação certa, então o resultado não depende disso.

**Os 2 DOCUMENTO_DIFERENTE** (tabela de seleção do espelho, sem texto):
- **item 41:** CTXT11, Ata da Assembleia (AGO), versão 1 (172037, 07/05/2021) → versão 2 (177555, 18/05/2021), com a mesma data de referência, ligadas por chave única, semelhança 0,592;
- **item 49:** HBCR11, Carta Consulta (AGE), versão 3 (632243) → versão 4 (632245), entregues com 2 minutos de diferença, ligadas por chave única, semelhança 0,580.

**Leitura para o artigo:**
- a segmentação e a ligação de versões do CD05, desenhadas no piloto de 20 fundos, se mantêm nos 326 fundos novos, com critério pré-registrado e amostra independente [collins2015tripod];
- **limitação:** os erros de ligação se repetem no mesmo tipo de documento. No piloto, os 3 DOCUMENTO_DIFERENTE da V9 também eram de assembleia (edital de AGE e retificação; N3.7 da Parte 1). Agora, os 2 são de assembleia, ligados por chave única com semelhança abaixo de 0,6. Na chave única a ligação não exige limiar, mas a semelhança fica registrada;
- **possível melhoria, numa próxima revisão e sem mudar esta validação:** nos documentos de assembleia ligados por chave única com semelhança baixa, manter as duas versões válidas. Isso exige proposta, com o limiar fixado antes de ver os dados.

**Consequência:** com a V-E0 (N8cu) e agora a V8' e a V9', a `cd05_v3` está validada nos 346 fundos. É a fonte das frases do FNET para o 26.

## N8dd. CD25 1.1.0: instalação e `cd25_cobertura_v1` publicada; V-N8, V-N4 e V-N1 (03/12/2026, 15h50 a 15h57)

**Execução (tela do usuário às 15h53, com a prévia antes do SIM, e às 15h57; logs `cobertura_previa_20261203_155022.txt` e `cobertura_20261203_155022.txt`):**
- `instalar`: self-test com 102 verificações no WSL. São 103 no contêiner do Claude; a que falta é o `node --check`. A 1.0.0 foi para `archive/CD25_R100_20261203`;
- `cobertura`: FNET (26.767 documentos para a V-N4) em 44 s, notícias em 8 a 11 s e contenção em 46 s.

**`registry/cd25_cobertura_v1`** (espelho `registros/2026-12-03/cd25_cobertura_v1/`, conferido pelo Claude com `sha256sum -c`). Sha256:
- `cd25_cobertura_por_fii.csv` 9e823a553c49…;
- `cd25_vn4_contencao.parquet` 03f8295b1a73…;
- `cd25_vn4_por_fonte.csv` 5886e060a4c5…;
- `cd25_cobertura_grupos.csv` 9e927b9efbe2…;
- `cd25_comparacao_indice.csv` 9d287a0935c5…;
- `cd25_cobertura_resumo.txt` cfb5f183f29b…;
- `cd25_cobertura_manifesto.json` 4cb5ce8daf15….

**FNET (C1):** 53.179 famílias G1, G2, G3 e G5 nos 346 FIIs. Ficaram fora da janela do painel 2.060 documentos, entregues depois de 10/08/2026. Famílias só com documentos cancelados: 1.915.

**Base das notícias:** 149.762 vínculos em 31.061 páginas.

**V-N4 (pré-registrada):**
- 79.286 vínculos têm FNET do mesmo fundo na janela;
- **contenção ≥ 0,5: 182 vínculos (0,1%; 172 páginas); ≥ 0,8: 10 (8 páginas)**. A fonte é quase sempre o fiis.com.br (157 e 9); depois vêm suno (4) e acionista (1);
- nenhum vínculo sai só pela janela da atualização. 17 vínculos são de páginas sem texto para comparar e ficam na contagem;
- **distribuição** (descritiva, nos 79.286): mediana de 0,002, p90 de 0,053, p99 de 0,337 e p99,9 de 0,591. 33.328 têm contenção 0, e 40.982 ficam entre 0 e 0,1;
- **leitura:** as notícias quase não copiam o FNET do próprio fundo. A V-N4 tira muito pouco da contagem.

**V-N8 (meta de 200):**

| Contagem | FIIs com 200 ou mais | Mediana | p25–p75 |
|---|---|---|---|
| C1 alta (meta) | **259 de 346** | 354 | 198–782 |
| C1 baixa | 259 | 354 | — |
| C2 | 192 | 226 | 121–440 |
| C3 | 151 | 169 | 98–286 |

- **nenhum fundo muda de lado entre a C1 alta e a baixa.** Pela Z6a, o limiar da V-N4 não importa para a meta;
- **sem notícia na C1:** 8 FIIs (BLUE11, BSLT11, EGDB11, GCDL11, GSRF11, HOMS11, STYI11 e TRPL11). Sem notícia relevante (C3): 40;
- **os dois grupos (C1):**

| Grupo | FIIs | Início mediano no FNET | Semanas elegíveis | FNET | Notícias |
|---|---|---|---|---|---|
| atingem | 259 | 2019 | 269 | 170 | 300 |
| não atingem | 87 | 2022 | 65 | 49 | 34 |

- **por início no FNET** (FIIs; atingem C1; C2; C3):
  - até 2017: 110; 98; 85; 82;
  - 2018–19: 62; 56; 44; 35;
  - 2020–21: 88; 72; 43; 25;
  - 2022–23: 47; 26; 16; 9;
  - 2024–26: 39; 7; 4; 0;
- **comparação com a estimativa preliminar da N8cw:** 259, 192 e 151, contra 260, 199 e 157. A diferença vem da janela do painel no FNET e dos documentos fora do CD02.

**V-N1 (pré-registrada):** 36.279 de 87.851 semanas-FII elegíveis com notícia da C1: **41,3%, acima do limiar de 25%. Pela regra, o sinal de notícia por fundo é VIÁVEL.**
- recorte 2017–2026: 45,1% (35.753 de 79.206);
- 233 FIIs têm 25% ou mais;
- semanas com algum documento (FNET ou notícia): 56,6%;
- **comparação:** no portão G1 (26/11) eram 4,6% (4.072 de 87.851), só com 3 portais e o vínculo pelo índice de manchetes. O denominador é o mesmo (87.851);
- **ressalva para o artigo:** a C1 inclui menções só em tabelas e listas (74% dos vínculos vêm de páginas com 6 ou mais fundos; N8cw). A V-N1 só com as notícias relevantes (C3) fica como verificação descritiva. Ela precisa do painel e será calculada na montagem do painel (27).

**Índice da fase 1 × texto** (37.521 páginas do principal na janela, sem a S5; nenhuma fora dos índices):
- pares fundo–página: nos dois 27.110, só no texto 124.685, só no índice 64;
- os 27.174 pares do índice são os mesmos da estimativa da N8cm, e o texto acha 99,8% deles;
- as fontes com mais pares só no texto são infomoney (15.522 de 16.454) e moneytimes (19.934 de 20.586), em que o índice ligava o fundo só pelas etiquetas.

**Desvio 2 da N8cv:** fechado. A comparação com o índice foi feita.

## N8de. V-N2 rotulada: contagem prévia, observações do usuário e erro do nome do RBVA11 (03/12/2026, 21h50 a 21h58)

**Entrada (21h50):** o usuário mandou o CSV rotulado da V-N2 (230 itens: 200 por código e 30 por nome). O CSV não é guardado pelo Claude e não vai ao espelho. O resultado oficial é o do `avaliar` da `cd25_v110` no WSL, que confere o CSV contra a chave; esta seção traz a contagem prévia, feita pelo Claude no seu ambiente de análise, ligando o CSV à tabela sem texto `cd25_documento_fii.parquet` (espelho `cd25_v1`). Os 200 itens ligaram.

**Observações do usuário (21h50), em resumo:**
1. quando o fundo estava no título, quase sempre era o assunto principal da notícia;
2. em todos os itens do RBVA11 a página destacava o número "59", e não o nome do fundo;
3. fundos em tabelas, listas e rankings são quase sempre secundários;
4. o fundo citado muitas vezes tende a ser o assunto principal.

**Contagem prévia, P1 (critério pré-registrado: p ≥ 0,95 e Wilson inferior ≥ 0,90, só no estrato por código):**
- **código: 200 de 200 CORRETO (Wilson de 0,981 a 1,0). Pela contagem prévia, a V-N2 passa;** nenhum INCERTO;
- **nome (descritivo, Z3a): 23 de 30 (0,767; Wilson de 0,591 a 0,882).** Os 7 ERRADO são todos do RBVA11, todos com o "59" destacado. Sem o RBVA11, 23 de 23 (Wilson de 0,857 a 1,0).

**Erro do Claude no dicionário de nomes (Z3a):** o "59" não é problema da fonte. A regra junta nomes da `cd03_v2` e as denominações do CD01 e só descarta o nome igual ao próprio código. Não há regra para nome sem letra. Na `cd03_identidade.csv` (espelho `cd03_v143/cd03_v2/`), o RBVA11 só tem "FII RIOB VA" e "RIO BRAVO RENDA VAREJO FUNDO DE INVESTIMENTO IMOBILIÁRIO DE RESPONSABILIDADE LIMITADA"; o "59" vem, portanto, das denominações do CD01, a conferir no WSL. **Tamanho:** o RBVA11 tem 862 dos 2.506 vínculos por nome (34,4%). **Efeito:** só na marca de nível 2, que está fora da contagem principal, da C1 a C3, da V-N1 e do sentimento (Z3a). Nenhum número publicado da `cd25_cobertura_v1` muda. Antes do pacote do Zenodo, as linhas de nome do RBVA11 precisam ser corrigidas, na próxima revisão do CD25, com a regra mínima para nomes (por exemplo, exigir letra e tamanho mínimo), a fixar depois de ver a lista de nomes suspeitos.

**P2, "o fundo é assunto principal?" (descritiva):**
- código: SIM em 79 de 200 (0,395; Wilson de 0,330 a 0,464); nome: 3 de 30. Cerca de 4 em 10 vínculos por código têm o fundo como assunto. Numa base em inglês era cerca de 1 em 3 [gawronsky2026ccfinance, preprint];
- **proxies pré-registrados (Z7a e Z8a):**
  - código no título ou no primeiro parágrafo (C3): precisão 39 de 39 (1,0; Wilson de 0,910 a 1,0), cobertura 39 de 79 (0,494). A C3 não erra, mas deixa de fora metade dos fundos que são assunto: é um limite inferior;
  - 3 menções ou mais: precisão 43 de 47 (0,915), cobertura 43 de 79 (0,544). Na base em inglês, a precisão foi de 0,66 [gawronsky2026ccfinance, preprint];
- **análise exploratória, não pré-registrada, que confere as observações do usuário:**
  - título: 36 de 36 SIM (observação 1);
  - número de fundos na página: 1 fundo, 27 de 27 SIM; 2 a 5, 17 de 25; 6 a 20, 33 de 87; mais de 20, 2 de 61 (observação 3: as listas grandes são quase sempre secundárias; as médias se dividem);
  - menções: 1, 17 de 124 SIM; 2, 19 de 29; 3 ou 4, 12 de 16; 5 ou mais, 31 de 31 (observação 4);
  - 2 menções ou mais: precisão 0,816 e cobertura 0,785.
- **Leitura:** a C1 (todos os fundos citados) e a C3 (só título ou primeiro parágrafo) funcionam como limites superior e inferior para o número de notícias em que o fundo é o assunto. Uma regra nova de relevância escolhida nesta amostra teria desempenho otimista nos mesmos 200 itens. Se for usada (por exemplo, para ponderar notícias no 27), ela precisa ser fixada antes e conferida numa amostra nova. A decisão fica para a proposta do 26 e do 27.

**Próximos passos:**
- **usuário:** `avaliar` da `cd25_v110` (prévia, SIM e tela) e o diagnóstico só de leitura dos nomes suspeitos (origem do "59");
- **Claude:** registrar o resultado oficial e propor a regra mínima para nomes, para a próxima revisão do CD25.

## N8df. V-N2: `avaliar` gravado, APROVADA (03/12/2026, 22h01)

**Execução (tela do usuário às 22h01; log `avaliar_20261203_220111.txt`):** o roteiro da `cd25_v110` leu `Downloads/cd25_vn2_rotulada.csv` (sha256 317ab1383e4c…), conferiu o CSV contra a chave da amostra (manifesto a33f34befea4…) e mostrou a prévia; o usuário digitou SIM.

**Gravado em `registry/cd25_vn2`** (manifesto de 04/12, 01h01 UTC; revisão 1.1.0; `aprovado: true`). Espelho `registros/2026-12-03/cd25_vn2/`, conferido pelo Claude com `sha256sum -c` às 22h01, sem texto e sem as observações:
- `cd25_vn2_avaliacao.json` 38be86734237…;
- `cd25_vn2_avaliacao_resumo.txt` 0b8666729b18…;
- `cd25_vn2_chave.csv` 6f53ce5a46ef…;
- `cd25_vn2_manifesto.json` e235784e155a….

**Resultado oficial, igual à contagem prévia da N8de:**
- **código: 200 de 200 CORRETO (1,0; Wilson de 0,9812 a 1,0). V-N2: APROVADA** (critério p ≥ 0,95 e Wilson inferior ≥ 0,90);
- nome (descritivo): 23 de 30 (0,7667; Wilson de 0,5907 a 0,8821), com os 7 erros do RBVA11;
- P2: código SIM 79 e NAO 121; nome SIM 3 e NAO 27;
- proxy título ou primeiro parágrafo: vp 39, fp 0, fn 40, vn 121 (precisão 1,0; cobertura 0,4937); 3 menções: vp 43, fp 4, fn 36, vn 117 (precisão 0,9149; cobertura 0,5443).

**Consequências:**
- o vínculo das notícias pelo código (nível 1) está validado: a situação "detectado" (P10) passa a "conferido" para a contagem principal;
- com a V-N2, a V-N4, a V-N8 e a V-N1 (N8dd), as validações pré-registradas do script 25 estão feitas;
- pendente: a regra mínima para nomes (N8de), que espera o diagnóstico da origem do "59".

## N8dg. Nomes: origem do "59" e opções para a regra mínima (03/12/2026, 22h03 a 22h08)

**Diagnóstico só de leitura (tela do usuário às 22h03)** sobre `cd01_v1/cd01_denominacoes_fiis.parquet` e `cd03_v2/cd03_identidade.csv`:
- o CD01 tem 6 denominações do RBVA11, todas com `status_nome` OBSERVADO_PAINEL, `apto_vinculacao_automatica` falso e fonte `data/processed/06_painel_macro.parquet:DNOME`. **Uma delas é "59"**, observada em 9 semanas, de 02/12/2022 a 27/01/2023. As outras são nomes reais do fundo, de antes e depois ("Agências Caixa", "Rio Bravo Renda Varejo");
- o "59" está, portanto, no campo DNOME do painel nessas semanas. É um erro do dado de origem do painel, que o CD01 apenas registrou;
- **nos nomes dos 346 fundos (CD01 e CD03), só esse é sem letra ou tem até 3 caracteres.**

**Onde o Claude errou:** o CD01 marca as suas denominações como não aptas a vínculo automático sem validação. A Z3a usou essas denominações (com validação descritiva na V-N2), mas a implementação não exigiu do nome nem uma letra.

**Achado lateral:** há denominações com palavras grudadas ("IMOBILIARIORIO BRAVO"). Elas apenas não casam com o texto; não causam erro.

**Opções levadas ao usuário (para "ok"):**
- **NM1a (recomendada):** regra mínima, fixada agora: o nome só entra se, depois de normalizado, tiver pelo menos uma letra e 4 caracteres ou mais. Hoje ela só tira o "59". Implementação: CD25 1.1.1, que grava em pastas novas (`cd25_v2` e `cd25_cobertura_v2`, sem sobrescrever) e confere sozinha que tudo no nível 1 sai igual à `cd25_v1` e à `cd25_cobertura_v1`. Com isso, a V-N2, a V-N4, a V-N8 e a V-N1 continuam valendo sem rótulo novo. Os 862 vínculos por nome do RBVA11 ficam só os que casam com nomes reais. Nos nomes que sobram, a V-N2 deu 23 de 23 (Wilson de 0,857 a 1,0; descritivo). Custo para o usuário: `instalar`, `vincular` e `cobertura`, cerca de 5 min;
- **NM1b:** sem rodada nova. O nível 2 sai do pacote do Zenodo, e o erro fica como limitação.

**Fundamento:** regra de qualidade de dados, sem literatura específica (Information Sciences, Elsevier e outras: nada sobre esse ponto). O próprio CD01 avisa que nome observado não habilita vínculo automático sem validação, e a correspondência exata de nome é usada justamente pela precisão [passonneau2014cmd; gawronsky2026ccfinance, preprint]. A regra foi escolhida depois de ver o erro; vai declarada como correção de implementação da Z3a, e a lista de nomes suspeitos, com 1 item, mostra que ela não muda mais nada.

## N8dh. Nomes: "ok NM1a" e CD25 1.1.1 entregue (03/12/2026, 22h08 a 22h28)

**Aprovação (22h08): "ok NM1a".** Regra mínima dos nomes (Z3a): o nome só entra se, depois de normalizado (sem acento, minúsculas, o que não é letra nem dígito vira espaço), tiver pelo menos uma letra e 4 caracteres ou mais, contando os espaços. É a mesma conta do diagnóstico da N8dg, que achou só o "59" do RBVA11.

**Entrega:** `registros/2026-12-03/cd25_v111/`, conferida no espelho com `sha256sum -c` às 22h28:
- `cd25_vincular_fii.py` 1.1.1 (sha256 04bb24976790…, cerca de 2.580 linhas);
- `modelo_cd25_vn2.html`, igual (8712da434284…);
- `rodar_cd25.sh` (8793d08b46a0…). O `instalar` guarda a 1.1.0 (423e2cdd94a2…) em `archive/CD25_R110_<data>/`;
- `INSTRUCOES_CD25_111.md` (ffd567465e3d…).

**O que mudou:**
- `ler_identidade`: o nome que não passa na regra sai antes de qualquer outra (inclusive da lista de nomes de mais de um fundo) e fica listado em `nomes_invalidos_nm1a`, no resumo e no manifesto;
- **pastas novas, sem sobrescrever:** o `vincular` grava em `cd25_v2` e o `cobertura` em `cd25_cobertura_v2`. A `cd25_v1` (gravada pela 1.0.0) e a `cd25_cobertura_v1` (pela 1.1.0) ficam como estão;
- **conferência de igualdade no `vincular`**, contra a `cd25_v1`, antes de gravar e já na prévia:
  - fora do nível 2, as linhas da tabela de documentos e da de frases das notícias têm de ser as mesmas (comparadas como multiconjunto, por um hash de 64 bits por linha);
  - no nível 2, as linhas novas têm de estar todas na `cd25_v1`, e as que somem só podem ser de fundos com nome recusado pela regra;
  - as frases do FNET têm de ser iguais coluna a coluna; a tabela por fundo, igual fora de `noticias_nome` (que só pode diminuir, e só nos fundos afetados); a reprodução do CD06 e a contagem principal, iguais;
  - se algo diferir, código 3 e nada publicado. O relatório vai em `cd25_igualdade_v1.txt` e no manifesto;
- **conferência de igualdade no `cobertura`**, contra a `cd25_cobertura_v1`: as quatro tabelas CSV idênticas byte a byte, a tabela da contenção da V-N4 igual, o resumo igual fora da linha da revisão e o resumo do manifesto igual. Se algo diferir, código 3;
- **manifesto do vínculo:** a situação passa a "nível 1 conferido pela V-N2 aprovada", com o sha256 do manifesto da `cd25_vn2`. A amostra da V-N2 saiu da `cd25_v1`, e a igualdade garante que o nível 1 é o mesmo na `cd25_v2`.

**Por que o vínculo de hoje vale para a 1.1.1:** a `cd25_v1` foi gravada pela 1.0.0. Pela comparação do código, a parte do vínculo é idêntica na 1.0.0, na 1.1.0 e na 1.1.1, salvo a regra nova. O cálculo é sequencial e determinístico.

**Verificação:**
- **self-test:** 126 verificações (eram 103). As novas cobrem: a regra ("59", "o", "abc", "1234" e "12 3" recusados; "ab c", "alfa" e "fii 59" aceitos); a lista dos nomes recusados; uma `cd25_v1` simulada com a regra antiga (o nome "o" de um fundo de teste liga em várias páginas, como o "59"), com a igualdade aprovada e só os nomes desse fundo removidos; e as travas (nível 1 diferente, nome novo, nome sumido de outro fundo, tabela por fundo, frases do FNET, contagem principal, reprodução do CD06, cobertura com CSV, contenção ou resumo diferentes, e `cd25_v1` alterada fora do manifesto);
- **erros plantados:** 23 de 23 pegos. Na primeira rodada, 21 de 22: a falta de comparação da contagem principal escapou, e o self-test ganhou essa trava e a da reprodução do CD06;
- **ensaio do roteiro num projeto falso:** 24 de 24. O vínculo, a V-N2 e a cobertura foram feitos pela 1.1.0; depois a 1.1.1 foi instalada (1.1.0 guardada) e rodada. A igualdade foi aprovada nos dois modos (contra a `cd25_v1` e a `cd25_cobertura_v1` gravadas pela 1.1.0), os vínculos do nome inválido sumiram, a tabela por fundo da cobertura saiu idêntica byte a byte, o espelho foi conferido e não tem texto, a falta da `cd25_v1` para o roteiro e uma `cd25_v1` mexida no nível 1 para sem gravar;
- **tempo da conferência,** com tabelas do tamanho real (1,2 milhão de frases e 15 milhões de unidades do FNET, sintéticas): cerca de 4 s.

**Esperado nos dados reais:** "(NM1a) 1 (RBVA11: '59')", igualdade APROVADA nos dois modos, vínculos por nome do RBVA11 menores (eram 862) e nenhum número da cobertura diferente.

**Próximo passo do usuário:** `instalar`, `vincular` e `cobertura` da `cd25_v111`, conferindo as linhas da igualdade na prévia antes do SIM.

## N8di. CD25 1.1.1: `cd25_v2` e `cd25_cobertura_v2` publicadas (04/12/2026, 07h58 a 08h44)

**Execução (telas do usuário às 08h06, 08h09 e 08h44).** A tela do `instalar` não foi enviada; o `vincular` mostra a revisão 1.1.1 instalada. O usuário mandou a prévia do `vincular` antes do SIM; o Claude a liberou às 08h06.

**`vincular`** (logs `vincular_previa_20261204_075848.txt` e `vincular_20261204_075848.txt`; notícias em cerca de 100 s, FNET em 7 a 12 s):
- **NM1a:** 1 nome fora, "59" do RBVA11; nomes usados 1.458 (eram 1.459);
- **igualdade com a `cd25_v1` (gravada pela 1.0.0): APROVADA.** Fora do nível 2: documentos (315.337 linhas), frases das notícias (193.596) e frases do FNET iguais. Nível 2: vínculos por nome de 2.506 para 1.645 (861 removidos, todos do RBVA11; resta 1 vínculo do RBVA11, pelo nome real) e frases de nome de 2.702 para 1.793. Na tabela por fundo, `noticias_nome` do RBVA11 cai 855 (contagem do escopo principal);
- reprodução do CD06 aprovada e contagem principal igual (151.795 vínculos em 31.685 páginas);
- **gravado em `registry/cd25_v2`** (manifesto de 04/12, 11h09 UTC; revisão 1.1.1). Espelho `registros/2026-12-03/cd25_v2/`, conferido pelo Claude com `sha256sum -c`:
  - `cd25_documento_fii.parquet` 49af0919269e…;
  - `cd25_igualdade_v1.txt` 46bcf7904ca6…;
  - `cd25_manifesto.json` d39b9589fd41…;
  - `cd25_por_fii.csv` fcd2e43e0939…;
  - `cd25_reproducao_cd06.json` bc683a587011… (igual ao da `cd25_v1`);
  - `cd25_resumo.txt` e935375fdb50…;
- situação registrada no manifesto: nível 1 conferido pela V-N2 aprovada (manifesto da `cd25_vn2` e235784e155a…), com a amostra sorteada da `cd25_v1` e o nível 1 igual pela conferência; nível 2 descritivo.

**`cobertura`** (logs `cobertura_previa_20261204_081000.txt` e `cobertura_20261204_081000.txt`; FNET da V-N4 em 50 s, notícias em 8 s, contenção em 48 s):
- **igualdade com a `cd25_cobertura_v1` (gravada pela 1.1.0): APROVADA** (tabelas, contenção e resumo iguais);
- **gravado em `registry/cd25_cobertura_v2`** (manifesto de 04/12, 11h40 UTC). Espelho `registros/2026-12-03/cd25_cobertura_v2/`, conferido pelo Claude com `sha256sum -c`. As quatro tabelas CSV conferem byte a byte com as da `cd25_cobertura_v1` (`cmp`), e a contenção da V-N4 tem o mesmo sha256 (03f8295b1a73…). Só o manifesto (f382c3fff382…) e o resumo (9871b2f150c7…, linha da revisão) são novos;
- números iguais aos da N8dd: V-N8 C1 259 de 346 (alta e baixa), C2 192, C3 151; V-N4 182 vínculos ≥ 0,5 e 10 ≥ 0,8; V-N1 41,3% (VIÁVEL).

**Consequências:**
- as publicações de referência do script 25 passam a ser a `cd25_v2` (vínculo) e a `cd25_cobertura_v2` (cobertura). A `cd25_v1` e a `cd25_cobertura_v1` ficam como histórico;
- o erro do "59" (N8de) está corrigido; os vínculos por nome que vão ao pacote do Zenodo saem da `cd25_v2`;
- **script 25 fechado:** vínculo, V-N2, V-N4, V-N8 e V-N1 feitos, com a regra dos nomes corrigida.
