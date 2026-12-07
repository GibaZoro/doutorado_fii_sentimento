# Registro metodológico para o artigo — Parte 12: CD07b a partir da V-N6c (desde 01/12/2026, 16h05)

- **Atualizado em:** 02/12/2026, 23h27 (N8cm: estimativa da cobertura por FII contra a meta de 200). Antes: 02/12/2026, 19h05 (N8cl: S5 gravada). Antes: 02/12/2026, 18h50 (N8ck: "ok R1", 1.0.2 das datas entregue e rótulos da S5 recebidos). Antes: 02/12/2026, 18h35 (N8cj: plano da sonda, proposta R1 e revisão 1.0.2 das datas). Antes: 02/12/2026, 18h15 (N8ci: coleta da 1.0.1 iniciada, estimativa de cerca de 20 h e pedido de via mais rápida). Antes: 02/12/2026, 17h55 (N8ch: instalação da 1.0.1, prévia parada na sonda e diagnóstico). Antes: 02/12/2026, 17h35 (N8cg: prévia lenta, "ok O1" e revisão 1.0.1 das datas). Antes: 02/12/2026, 10h05 (N8cf: "U1 e B ok", desvio da E2 e entrega do `cd07b_datas.py` 1.0.0). Antes: 02/12/2026, 07h50 (N8ce), 07h32 (N8cb a N8cd) e 01/12/2026, 21h05.
- **Relação com as outras partes:** continua a Parte 11 (`claude/registro_metodologico_artigo_p11_cd07b_vn6b.md`, N8bh a N8br), que chegou perto do tamanho de uma leitura inteira. A numeração continua (N8bs em diante). Segue as regras de governança da seção 1 da Parte 1.
- **Bibliografia:** `referencias_corpus_textual_p2.bib`. Entradas novas nesta parte: [kohlschutter2010boilerplate], [dodge1959sampling], [iso28592_2017] e [nist_handbook_double] (N8bv); [alonso2013duplicate] e [dwork2015reusable] (N8cb); [ball1988eventdate], [lakens2024deviate] e [willroth2024bestlaid] (N8cd).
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
