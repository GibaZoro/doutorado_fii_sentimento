# Registro metodológico para o artigo — Parte 11: CD07b, V-N6b e passos seguintes (desde 30/11/2026)

- **Atualizado em:** 01/12/2026, 15h50 (N8br: nomes duplicados em `documentacao/` por erro na linha `cp` do Claude, resolvidos; cópia completa concluída, 202.176 arquivos e 0 falhas; 6 divergências de sha256 registrados, com explicação; amostra da V-N3' igual à do Claude; coleta parada no robots.txt do Wayback, sem resposta; N8bq: proposta aprovada com "ok" (10h18) nas opções recomendadas; cópia de segurança 1.0.0 e V-N3' 1.0.0 implementadas, testadas e entregues; HD em D:\Arquivos Gilberto; incremental já incluído; 5 referências no bib; N8bp: trabalho em paralelo à V-N6c; o usuário escolheu V-N3', duplicatas entre sites e cópia de segurança para HD externo; contagem exata de duplicatas pelo espelho: 124 cópias excedentes (0,32%) e só 1 grupo entre fontes; indicador pela URL: 533 casos entre fontes sem texto idêntico; proposta C, D e S escrita; N8bo: limpeza 1.0.2 instalada e `cd07b_textos_v4` publicada; V-E2d aprovada; 8.025 páginas com remoção, 0,67% dos caracteres; 28 travas; conferência do Claude nas tabelas sem texto; N8bn: limpeza 1.0.2 aprovada ("ok" 8h44) e implementada: `cd07b_limpar_v4.py` 1.0.2, `cd07b_vn6.py` 1.2.0 (V-N6c) e roteiro `rodar_cd07b_l1.sh`, entregues em `registros/2026-12-01/cd07b_l1_v102/`; duas mudanças de implementação explicadas; bib com kanaris2009genre e abercrombie2025consistency conferidos; N8bm: respostas do usuário: vídeo varia de página para página; aviso legal não é lixo; os "leia também" do investidor10 eram chamadas, o que dá 45 de 60 descritivo na V-N6b; proposta da limpeza 1.0.2 escrita; N8bl: diagnóstico 1.0.2 rodado; trava limpa; padrões acham 11 de 26 páginas com lixo; vídeo é a maior fonte de lixo sem padrão; deriva confirmada nos anúncios de corretora; perguntas para a 1.0.2; N8bk: a 1.0.1 também foi barrada; a hipótese dos números estava errada; causa provável: trechos do endereço na parte G; revisão 1.0.2 aprovada e entregue; N8bj: a trava D2 barrou a 1.0.0 no WSL por 275 linhas; causa provável: linhas só de números; revisão 1.0.1 aprovada e entregue; N8bi: N1a aprovada; o usuário confirmou que, na V-N6, não marcou como lixo a propaganda dentro do corpo; diagnóstico da V-N6b 1.0.0 entregue).
- **Relação com as outras partes:** continua a Parte 8 (`claude/registro_metodologico_artigo_p8_cd07b_fase2.md`, seções N8ax a N8bg), com a numeração mantida. Foi aberta porque a Parte 8 chegou perto do tamanho de uma leitura inteira. Segue as mesmas regras de governança (seção 1 da Parte 1).
- **Bibliografia:** `referencias_corpus_textual_p2.bib` (Partes 2 a 8 e 11). Em LaTeX: `\bibliography{referencias_corpus_textual,referencias_corpus_textual_p2}`.
- **Citações:** no formato `[chave]`.

---

## N8bh. V-N6b reprovada (30/11/2026, 21h30 a 23h57)

**Execução:**
- O usuário conferiu as 95 páginas na página HTML da V-N6 1.1.1: 60 da amostra principal, 25 extras das 5 fontes com regra de site (5 por fonte) e 10 extras do molde.
- **23h34:** o usuário relatou que quase todas as páginas tinham o texto da notícia, que algumas eram de vídeo e que "algumas frases de propagandas aparecem em algumas notícias, mas são texto que foram extraídos corretamente".
- **Esclarecimento do Claude, antes do `avaliar`:** pela definição fixada antes e escrita na página de conferência, anúncio, convite para newsletter, "leia também" e semelhantes contam como lixo, mesmo quando o site foi extraído corretamente. A pergunta é se o texto extraído tem só o corpo da notícia. Foi com essa regra que a V-N6 contou o anúncio do investnews. O usuário corrigiu os rótulos antes da avaliação, sem ter visto nenhum resultado.
- **23h57:** `avaliar` com SIM. Rótulos em `cd07b_vn6b_rotulos_20261130_235703.csv` (sha256 08e74437…). Publicado em `data/text_corpus/staging/cd07b_vn6b`. As tabelas sem texto foram copiadas para o espelho, em `registros/2026-11-30/cd07b_vn6b/`. As observações (`cd07b_vn6_observacoes.csv`, 8cbbd034…) ficam só no WSL, porque podem citar trechos das notícias.

**Resultado da amostra principal:**
- **47 de 60 páginas completas e sem lixo:** 0,783, com Wilson de 95% de 0,664 a 0,869;
- critério fixado antes: proporção ≥ 0,90 e Wilson inferior ≥ 0,80 [wilson1927; brown2001interval]. **V-N6b REPROVADA;**
- estimativa ponderada pelo volume das fontes, só descritiva: 0,789;
- **motivos:** 0 incompletas, 12 com lixo, 1 "não é notícia" e 0 títulos errados. Na V-N6 tinham sido 4 incompletas e 9 com lixo.

**Por fonte, na amostra principal:**
- **com falha:**
  - acionista 2 de 3 (1 lixo);
  - capitalizo 1 de 2 (1 lixo);
  - daytradebrasil 1 de 4 (2 lixo, 1 não é notícia);
  - empiricus 1 de 2 (1 lixo);
  - forbes 0 de 1 (1 lixo);
  - infomoney 2 de 4 (2 lixo);
  - moneytimes 2 de 4 (2 lixo);
  - monitordomercado 0 de 1 (1 lixo);
  - suno 5 de 6 (1 lixo);
- **sem falha:** as outras 17 fontes, com 33 de 33 páginas.

**As 5 fontes com regra de site (M1a), somando a amostra principal e os extras:**

| Fonte | Principal | Extras da regra | Extras do molde |
|---|---|---|---|
| investnews | 1 de 1 | 5 de 5 | — |
| investidor10 | 2 de 2 | 4 de 5 | 1 de 1 |
| orionresearch | 2 de 2 | 4 de 5 | — |
| capitalizo | 1 de 2 | 0 de 5 (5 lixo) | 0 de 1 |
| daytradebrasil | 1 de 4 | 1 de 5 (4 lixo, 1 não é notícia) | 0 de 1 (lixo e não é notícia) |

- **Extras do molde:** 8 de 10 ok; falharam capitalizo, daytradebrasil e infomoney. A do infomoney foi a única página incompleta das 95: uma lista de ofertas do banco de títulos.
- **Voltam como decisão** pela regra fixada antes (mais de 1 não ok em 5 nos extras da regra de site, ou página não ok nos extras do molde): capitalizo e daytradebrasil (regra de site), e capitalizo, daytradebrasil e infomoney (molde).

**Leitura do Claude (0h10):**
- **A completude melhorou:** nenhuma página incompleta na amostra principal, contra 4 na V-N6. As regras de recorte resolveram as perdas e os pop-ups de investnews, investidor10 e orionresearch.
- **Todas as falhas são lixo ou "não é notícia".** O lixo aparece agora em fontes que tiveram 49 de 49 páginas ok na V-N6: infomoney, moneytimes, suno, forbes, monitordomercado, acionista e empiricus.
- **A limpeza só tira linhas e nunca acrescenta texto.** Restam duas explicações, que os dados atuais não separam:
  1. as amostras novas pegaram páginas com propaganda dentro do corpo, que a amostra da V-N6 não pegou;
  2. a regra de lixo foi aplicada com mais rigor nesta rodada, depois do esclarecimento. Nesse caso, o resultado da V-N6 (0,85) também estava otimista.
- **daytradebrasil:** as 3 páginas "não é notícia" são guias e vídeos educativos, a julgar pelos endereços ("como escolher…", "como receber renda…", "análise de ações…"). A fonte mistura notícia com material educativo.
- **capitalizo:** 0 de 5 nos extras da regra de site. O que a regra 1.0.1 tira dessa fonte não basta.
- Nenhum texto de notícia foi lido pelo Claude. A leitura usa as tabelas sem texto e os endereços das páginas.

**Decisão pedida (N1):**
- **N1a (recomendada):** diagnóstico só de leitura, sem texto de notícia na saída, das 27 páginas não ok e das fontes delas:
  - as linhas de propaganda são procuradas por padrões fixados antes ("assine", "newsletter", "clique aqui", "abra sua conta", "leia também", "baixe", "cadastre-se", redes sociais e semelhantes), com a frequência por fonte e a região do HTML de onde vêm;
  - as observações do usuário, que ficam no WSL, são contadas por tipo de lixo, por palavras-chave, e só as contagens saem;
  - o diagnóstico separa o que já existia na `cd07b_textos_v1` do que restou depois da limpeza.

  Depois vêm a proposta da limpeza 1.0.2 (regras de propaganda por fonte e o caso do material educativo do daytradebrasil) e uma V-N6c, com amostra nova e o mesmo critério;
- **N1b:** registrar a V-N6b como reprovada e tratar o lixo restante no nível da frase (scripts 25 e 26), seguindo para a V-N2 e a V-N3'. Seria um desvio do critério fixado antes, e a contaminação não ficaria medida. Não é recomendada.

**Pergunta ao usuário, para a leitura:** na V-N6, as frases de propaganda dentro do corpo da notícia foram marcadas como lixo?

---

## N8bi. N1a aprovada e deriva do avaliador confirmada (01/12/2026, 0h05 a 0h30)

**Aprovação e resposta (0h05):** "ok para N1a. Na primeira rodada provavelmente tinha as propagandas como nessa, mas eu não avaliei como lixo nela."

**O que isso muda na leitura de N8bh:**
- Das duas explicações, a segunda fica confirmada pelo próprio avaliador: houve **deriva do avaliador**. A definição de lixo era a mesma nas duas rodadas, escrita na página de conferência. O que mudou foi a aplicação, depois do esclarecimento de 30/11 (23h34).
- **O resultado da V-N6 (51 de 60, 0,85) estava otimista quanto ao lixo.** As duas rodadas não são comparáveis nesse item: a queda aparente de 9 para 12 páginas com lixo não mostra que a limpeza piorou o texto. A limpeza só tira linhas.
- A completude é comparável, porque o critério de "completo" não mudou: 4 incompletas na V-N6 e 0 na V-N6b.
- **Para o artigo:** a regra de lixo precisa ser lembrada ao avaliador antes de cada rodada, com exemplos, e a V-N6c deve trazer na própria página um lembrete curto do que conta como lixo. A literatura sobre deriva de anotador e diretrizes de rotulagem entra, com as referências conferidas, na proposta da limpeza 1.0.2.
- A parte F do diagnóstico mede o tamanho da deriva sem novo rótulo humano.

**Diagnóstico entregue (0h30):** `cd07b_diag_vn6b.py` 1.0.0 (sha256 9ac859a6…), em `registros/2026-12-01/cd07b_diag_vn6b_v100/`, com instruções, SHA256SUMS e testes.
- **Só leitura:** nada é gravado em `data/`.
- **Entradas:** textos v1 e v3, resultado e observações da V-N6b, resultado da 1ª rodada (se existir), WARC e limpeza 1.0.1 (sha256 conferido).
- **Padrões fixados antes de rodar** (sha256 d2b485fc…), sobre a linha normalizada (minúsculas, sem acento, sem pontuação):
  - 9 tipos: newsletter, "leia também" e semelhantes, conta em corretora e cupom, material gratuito, redes sociais, publicidade, aviso legal, comentários e cotações soltas;
  - "lixo pela definição" = os 8 tipos que a definição da página cobre. O **aviso legal** ("não constitui recomendação…") fica à parte, porque não está na definição; se ele conta como lixo é decisão do usuário na proposta 1.0.2;
  - os padrões servem para **medir, não para limpar**. A regra de limpeza vem em proposta própria.
- **Partes do relatório:**
  - **A:** tabela 2x2 rótulo de lixo × padrão nas 95 páginas e na amostra principal; tipos e posição no texto (início, meio, fim); item por item nas 27 reprovadas; lixo sem padrão e padrão sem lixo;
  - **B:** as observações, contadas por tema (propaganda, vídeo, não é notícia, cortado, outra notícia, menu ou rodapé, redes, aviso);
  - **C:** onde ficam no HTML as linhas com padrão (classes, dentro ou fora de `<article>` e do seletor da regra) e quantas linhas boas sairiam junto se o bloco fosse removido por seletor;
  - **D:** frequência de cada tipo no corpus inteiro, por fonte, na v3 e na v1;
  - **E:** repetição dessas linhas entre páginas da mesma fonte, abaixo do limite do molde ("quase molde");
  - **F:** 1ª rodada: a mesma 2x2 no texto v1, as páginas sorteadas nas duas rodadas e um cenário pessimista. O cenário é um limite, não uma nova rotulagem;
  - **G:** endereço das páginas "não é notícia" (primeiro trecho do caminho e palavras de conteúdo educativo), sem URL no relatório.
- **D2:**
  - o relatório não tem texto de notícia, das observações nem URL;
  - a trava confere 6 palavras seguidas de qualquer linha dos textos v1 e v3, das observações e dos blocos de HTML lidos, sem acento e sem maiúsculas. Se achar, nada é gravado (código 3);
  - por isso o relatório pode ser enviado ao Claude.
- **Testes** (projeto sintético com resposta conhecida; limpeza 1.0.1 e coletor 1.2.0 reais): 31 de 31 ok; 12 de 12 mutações pegas.
  - Duas mutações escaparam na primeira rodada e os testes foram reforçados: gravação com sobrescrita, pega com um arquivo criado durante a execução; e a 1ª rodada lida no texto v3, pega com uma página cujo lixo só existe na v1.
  - Ensaio de escala: 8.036 páginas em 39 s.
  - Rodou também no projeto sintético feito pelos scripts reais (limpeza 1.0.1 e V-N6 1.1.1), para conferir os formatos dos arquivos.
- **Cuidado metodológico para a 1.0.2:** as 95 páginas da V-N6b vão servir para desenhar a limpeza 1.0.2. Por isso, a V-N6c precisa de amostra nova, sorteada sem essas páginas, para que a regra não seja avaliada nas mesmas páginas em que foi ajustada.

**Próximo passo (usuário):** rodar o diagnóstico no WSL (comando nas instruções) e enviar o relatório. Depois, a proposta da limpeza 1.0.2 e a V-N6c.

---

## N8bj. A trava D2 barrou o diagnóstico 1.0.0; revisão 1.0.1 (01/12/2026, 7h07 a 7h35)

**Execução no WSL (7h07):**
- SHA256SUMS conferido; a 1.0.0 leu 41.298 páginas do corpus e 24 páginas da amostra com padrão no texto v3;
- **TRAVA D2: 275 linhas** de texto apareceriam no relatório. **Nada foi gravado**, como previsto no desenho.

**Causa provável (Claude, 7h15):**
- linhas de notícia só com números, como tabelas de percentuais ("0,0% 0,0% …"), viram, depois da normalização, sequências como "0 0 0 0 0 0";
- as tabelas de contagem do relatório ("0 (0) 0 (0) …") viram a mesma sequência;
- **testado no container:** uma linha de tabela assim aciona a trava da 1.0.0; outras linhas numéricas não acionam. Não há texto de notícia envolvido: são coincidências de números.

**Revisão 1.0.1, aprovada com "ok" às 7h28** (entregue em `registros/2026-12-01/cd07b_diag_vn6b_v101/`; script 993ffcb4…; diferença em `diff_diag_vn6b_100_101.txt`):
- **só a trava muda.** Ela passa a contar só palavras, ou seja, trechos com ao menos uma letra, dos dois lados, no texto lido e no relatório. Números soltos não são texto da notícia;
- **linha curta** (menos de 6 palavras): conta se as palavras somarem 20 ou mais caracteres;
- **na tela:**
  - quantas linhas a regra 1.0.0 barraria, separadas em "só números" e "com letras". Isso confirma a causa nos dados reais e precisa reproduzir as 275;
  - se a trava barrar, em que parte do relatório (A a G), sem texto;
- frases reais vazadas continuam barradas, inclusive com números no meio;
- **testes:** 37 de 37 e 15 de 15 mutações pegas. O projeto sintético ganhou uma tabela só de números numa página: a 1.0.0 barra o relatório (2 linhas) e a 1.0.1 grava.

**Para o artigo:** a trava D2 é uma salvaguarda conservadora. O primeiro bloqueio foi um falso positivo, e a regra foi ajustada com a definição de "palavra" explícita, sem desligar a trava. A contagem pela regra antiga fica registrada na tela de cada execução.

**Próximo passo (usuário):** rodar a 1.0.1 e mandar a tela.

---

## N8bk. A 1.0.1 também foi barrada; a causa era outra; revisão 1.0.2 (01/12/2026, 7h37 a 7h50)

**Execução no WSL (7h37):**
- a 1.0.1 foi barrada pela trava com as mesmas 275 linhas;
- a tela nova mostrou: tipo "linha inteira" 275, parte "?" 275, e, pela regra 1.0.0, **0 só com números e 275 com letras**.

**Leitura do Claude (7h40):**
- **a hipótese de N8bj (números) estava errada.** As 275 são linhas curtas inteiras, com letras;
- **causa provável:** a parte G mostrava os primeiros trechos do endereço das páginas. Pelos metadados do espelho (sem texto), entre os 4 mais comuns por fonte há trechos que, normalizados, passam de 20 caracteres:
  - "logisticos-industriais" (clubefiinews, 269 páginas);
  - "tipos-de-investimentos" (borainvestir, 120);
  - "objetivos-financeiros" (borainvestir, 11);
  - "empiricus-podcast-videos" (empiricus, 1);
- esses trechos também aparecem como linha de categoria dentro do texto das páginas, e as 269 do clubefiinews mais alguns casos parecidos explicam as 275. A trava cumpriu o papel: não houve texto de notícia no relatório, mas ela não tem como distinguir uma coincidência;
- a regra dos números da 1.0.1 não fez diferença nos dados reais. Ela fica, porque não enfraquece a trava (testes de vazamento mantidos).

**Revisão 1.0.2, aprovada com "ok" às 7h41** (`registros/2026-12-01/cd07b_diag_vn6b_v102/`; script 2a208b99…; `diff_diag_vn6b_101_102.txt`):
- **parte G só com contagens:** por fonte, páginas com palavra educativa no endereço, número de primeiros trechos diferentes, páginas com o título logo depois do domínio e páginas com ano no endereço. Nenhum trecho de endereço sai no relatório;
- **a análise dos trechos do endereço passa a ser feita pelo Claude** direto nos metadados do espelho, que já têm as URLs. Por exemplo, o "tipos-de-investimentos" do borainvestir parece uma seção de material educativo, como o daytradebrasil;
- **a trava não muda.** Ela passa a dizer também em que parte do relatório está cada linha curta encontrada;
- **testes:** 38 de 38 e 17 de 17 mutações pegas. O projeto sintético ganhou uma linha de categoria igual ao primeiro trecho do endereço de uma fonte: a 1.0.1 barra com a mesma tela vista no WSL, e a 1.0.2 grava.

**Para o artigo:** a trava D2 barrou duas vezes por coincidências, e não por vazamento: primeiro por trechos de endereço que repetem rótulos de categoria das páginas. A primeira correção (números) foi feita por uma hipótese que os dados não confirmaram. Fica a lição de método: medir a causa (a tela por tipo e por parte) antes de mudar a regra.

**Próximo passo (usuário):** rodar a 1.0.2 e mandar a tela.

---

## N8bl. Diagnóstico 1.0.2 rodado: resultado (01/12/2026, 7h44 a 8h10)

**Execução (7h44):** relatório `registros/2026-12-01/cd07b_diag_vn6b_v102/diag_vn6b_20261201_074447.txt` (sem texto). Trava D2 limpa: 1.563.599 linhas conferidas, e a regra 1.0.0 daria 0. **Isso confirma a causa de N8bk:** a única mudança no relatório foi a parte G, e as 275 coincidências sumiram com ela.

**A. Padrões × rótulo de lixo (95 páginas, texto v3):**
- os padrões acham **11 de 26 páginas com lixo (42%)**; na amostra principal, 7 de 12. Em páginas sem lixo, acham 12 de 69 (17%);
- **padrão sem lixo:**
  - investidor10 "leia também" (6 páginas);
  - mercadohoje cotações (2), que fazem parte do conteúdo dos resumos de mercado;
  - "Publicidade" do infomoney (2);
- **lixo sem padrão: 15 páginas.** 10 delas têm observação de vídeo: capitalizo 6, daytradebrasil 4. Das 7 do capitalizo, 6 são de vídeo;
- posição: anúncio de corretora e redes sociais no fim ou no meio; "Publicidade" no início.

**B. Observações** (32 páginas, só temas): vídeo 18 (daytradebrasil 10, capitalizo 6, investnews 2), propaganda 7, redes 7, outro 9, não é notícia 3, aviso 1, outra notícia 1.

**C. HTML:**
- as linhas com padrão ficam, quase sempre, dentro do mesmo bloco do texto da notícia. Tirar o bloco levaria junto de 80% a 100% das linhas boas (daytradebrasil, forbes, suno, moneytimes, investidor10, mercadohoje). Por isso, a limpeza tem de ser por linha;
- **exceção, infomoney:** o rótulo "Publicidade" fica em `p.py-2.mt-auto`, e tirar esse elemento não levaria nenhuma linha boa (0 de 349, em 5 páginas).

**D. Corpus inteiro (41.298 páginas):**
- linhas com lixo pela definição em 10.162 páginas (24,6%; 11.273 na v1), mas só cerca de 1% dos caracteres;
- daytradebrasil tem 48% das páginas e 8% dos caracteres;
- o infomoney tem o "Publicidade" em 3.135 de 3.297 páginas, sempre no início.

**E. Repetição:** nenhuma linha com padrão chega ao limite do molde, mas muitas se repetem em 2 páginas ou mais da mesma fonte, abaixo do limite ("quase molde"). Exemplos: daytradebrasil redes sociais, 169 linhas em 649 páginas; infomoney "leia também", 262 linhas em 633 páginas; suno "leia também", 124 linhas em 414 páginas.

**F. 1ª rodada (texto v1):**
- padrão em 21 de 61 páginas rotuladas sem lixo (34%), contra 12 de 69 na V-N6b (17%);
- **anúncio de corretora:** 13 páginas com esse padrão foram rotuladas sem lixo na 1ª rodada; na V-N6b, as 3 com esse padrão foram rotuladas com lixo. Teste exato de Fisher: p ≈ 0,002. As amostras são diferentes, mas o resultado confirma a deriva relatada pelo usuário;
- **cenário pessimista da 1ª rodada:** 40 de 60 (0,67) em vez de 51 de 60. É um limite, porque os padrões também acham linhas que não são lixo;
- nenhuma página foi sorteada nas duas rodadas.

**G. Endereço:** as 3 páginas "não é notícia" são do daytradebrasil; 2 têm palavra educativa no endereço. A palavra também aparece em 13 notícias, então o endereço sozinho não separa notícia de material educativo. No corpus, 34% das páginas do daytradebrasil têm essas palavras.

**`com_video` da limpeza** (tabela por fonte no espelho): marca qualquer vídeo embutido. Ele aparece em daytradebrasil 2.206 de 2.882, infomoney 1.825 de 3.297 e capitalizo 424 de 815. Não serve sozinho para tirar páginas.

**Leitura do Claude:**
- o lixo restante tem três naturezas:
  1. páginas de vídeo (capitalizo e daytradebrasil);
  2. linhas de propaganda e chamadas, a maioria repetida entre páginas da mesma fonte;
  3. material educativo (daytradebrasil);
- padrões sozinhos não bastam para a V-N6c passar;
- **regra candidata para as linhas:** padrão fixado antes e repetição em 2 ou mais páginas da mesma fonte. A repetição indica bloco de propaganda, e a regra fica mais precisa que o padrão sozinho;
- o "Publicidade" do infomoney sai por seletor.

**Perguntas ao usuário, antes da proposta 1.0.2:**
1. nas páginas de vídeo do capitalizo e do daytradebrasil, o lixo era o texto todo (descrição ou divulgação do vídeo, sem notícia) ou linhas sobre o vídeo dentro de uma notícia?
2. o aviso legal ("não constitui recomendação…") conta como lixo?
3. opcional: as 6 páginas do investidor10 com padrão "leia também" e rótulo sem lixo (itens 028, 031, 051, 065, 075 e 079) tinham chamada para outra notícia que passou despercebida, ou frase normal da notícia?

---

## N8bm. Respostas do usuário e proposta da limpeza 1.0.2 (01/12/2026, 8h20 a 8h55)

**Respostas (8h20):**
1. **Páginas de vídeo do capitalizo e do daytradebrasil:** "varia de página para página". Em algumas, dá para extrair notícia dos comentários sobre o vídeo.
2. **Aviso legal** ("este conteúdo não constitui recomendação de investimento"): **não é lixo**. Depende do contexto, mas costuma vir depois de opinião ou análise sobre um fundo; quem opina não se compromete caso o leitor invista.
3. **investidor10:** o usuário reabriu as 6 páginas (itens 028, 031, 051, 065, 075 e 079). As linhas "leia também" eram chamadas para outra notícia, ou seja, lixo pela definição, que passaram despercebidas.

**Consequências:**
- **V-N6b, correção descritiva:** 075 e 079 são da amostra principal. Pela definição, o resultado seria 45 de 60 (0,750), e não 47 de 60. O resultado publicado não muda; a correção fica registrada, como mais um sinal de variação na aplicação da regra de lixo;
- **aviso legal:** sai da lista do que conta como lixo. Na definição da página da V-N6c, ele aparece como exemplo do que não é lixo.

**Proposta escrita (8h50):** `claude/proposta_cd07b_limpeza_102_v1.md` (espelho `registros/2026-12-01/`):
- **L1a (recomendada), linhas:** sai a linha que cumpre uma das três condições:
  1. começa como chamada para outra notícia ("leia também", "veja também"…), mesmo que seja única;
  2. é um rótulo de publicidade;
  3. casa com um padrão fixado antes e se repete em 2 ou mais páginas da mesma fonte.

  Aviso legal e cotações nunca saem. Trava por página: mais de 50% dos caracteres, ou sobra de menos de 200. Base: [alassi2013template; baryossef2002template; yi2003noise; kohlschutter2010boilerplate; ferrara2014webextraction; kushmerick2000wrapper];
- **L2a (recomendada), vídeo:** as páginas de vídeo do capitalizo e do daytradebrasil (cerca de 2.630) vão para um subcorpus à parte, que pode ser desfeito. A perda é medida em 30 páginas na V-N6c, e a L2c (classificador por página) volta se mais de 30% delas tiverem notícia. Base: [kanaris2009genre];
- **L3a (recomendada), V-N6c:** amostra nova, sem as páginas da V-N6 e da V-N6b; mesmo critério; extras de capitalizo, daytradebrasil, infomoney e investidor10; lembrete com exemplos na página. Base: [wilson1927; brown2001interval; abercrombie2025consistency, preprint];
- **referências novas, a incluir no `.bib` com a implementação:** kanaris2009genre (*Information Processing & Management*, Elsevier; DOI a conferir) e abercrombie2025consistency (arXiv:2301.10684; workshop).

**Próximo passo:** aprovação da proposta ("ok" aprova L1a, L2a e L3a).

---

## N8bn. Limpeza 1.0.2 aprovada e implementada (01/12/2026, 8h44 a 9h10)

**Aprovação (8h44):** "ok" para a `proposta_cd07b_limpeza_102_v1.md`, com L1a, L2a e L3a. Às 9h09, o usuário repetiu o "ok".

**Correção de horário em N8bm:** a proposta foi escrita entre 8h20 e 8h44, antes da aprovação. O "8h50" de N8bm era uma estimativa errada.

**Entrega:** `registros/2026-12-01/cd07b_l1_v102/`, com `INSTRUCOES_CD07b_L1_102.md`, `SHA256SUMS` (16 arquivos, conferido no espelho), diferenças e testes.
- **`cd07b_limpar_v4.py` 1.0.2** (sha256 3c9a4123…), script novo: lê a `cd07b_textos_v3` e grava a `cd07b_textos_v4`. A v3 não muda.
- **`cd07b_vn6.py` 1.2.0** (6d60f17b…): V-N6c sobre a v4. A 1.1.1 (21b8c75d…) vai para `archive/CD07b_VN6_R111_20261201/`.
- **`rodar_cd07b_l1.sh`** (e4a85467…): `instalar`, `limpar`, `sortear`, `abrir` e `avaliar`, no modelo do roteiro da M1, com barra única de progresso.

**O que a limpeza 1.0.2 faz:**
- **L1a, linhas.** Sai a linha que:
  1. começa como chamada para outra notícia ("leia também/mais/a seguir", "veja também/mais/a seguir", "notícias relacionadas", "mais lidas", "recomendados para você", "você também pode gostar"), mesmo que seja única;
  2. é rótulo de publicidade (a linha inteira é "publicidade", "anúncio", "patrocinado", "conteúdo patrocinado", "publieditorial" ou "advertisement", ou contém "continua depois da publicidade");
  3. casa com um dos padrões fixados antes no diagnóstico da V-N6b (newsletter, chamada, conta em corretora ou cupom, material gratuito, redes sociais, comentários) e se repete em 2 ou mais páginas do corpus da mesma fonte. A chave da linha é a do molde da 1.0.1.

  Aviso legal e cotações nunca saem: a proteção vale mesmo quando a linha casa com outro padrão. Os padrões são cópia literal dos do diagnóstico, conferida pelo sha256 (1711cbd7…).
- **Trava por página:** se a remoção tirar mais de 50% dos caracteres ou deixar menos de 200, a página fica como estava e ganha `l1_trava = 1`.
- **L2a:** páginas com `com_video` do capitalizo e do daytradebrasil ganham `escopo = video`; as outras, `escopo = principal`. Nada é apagado, e a decisão pode ser desfeita.
- **V-E2d,** sem a qual nada é publicado:
  - as páginas da v3 e da v4 são as mesmas;
  - o texto da v4 é o da v3 menos as linhas removidas;
  - aviso legal e cotações não saíram;
  - toda linha da condição 3 tinha repetição;
  - a trava pega no máximo 1/3 das páginas candidatas de cada fonte;
  - os sha256 e tamanhos batem com o texto da v4, e, nas páginas sem remoção, os sha256 são iguais aos da v3.
- **Saídas:**
  - o parquet ganha `n_chars_v3`, `l1_linhas_cond1/2/3`, `l1_chars_removidos`, `l1_trava`, `l1_candidata`, `escopo` e as colunas `*_v3`;
  - tabelas sem texto: metadados, resumo por fonte e condição, V-E2d e resumo;
  - as linhas removidas, com texto, ficam só no WSL (`cd07b_l1_linhas_removidas_COM_TEXTO.csv`).

**Duas mudanças em relação ao texto da proposta, explicadas ao usuário na entrega:**
1. **Script novo, e não a revisão 1.0.2 do `cd07b_limpar_textos.py`.** O script que gerou a v3 (1.0.1, 99516bcf…) fica instalado e intacto, e a v3 continua reproduzível. A etapa, as regras e os critérios são os da proposta.
2. **Campos que dependem do texto são recalculados na v4,** como a 1.0.1 fez na v3: `n_chars`, `n_paragrafos`, `sha256_extraido`, `sha256_normalizado`, `marca_curto` e as marcas F4a (trecho repetido e `marcada`). Para isso, são usadas as funções do coletor 1.2.0, conferido pelo sha256. Os valores da v3 ficam nas colunas `*_v3`.
   - Sem isso, o sha256 publicado não seria o do texto da v4, e o pacote do Zenodo ficaria inconsistente.
   - No projeto montado pelo pipeline real (284 páginas, sem linhas a remover), os sha256 recalculados ficaram iguais aos da v3 nas 284 páginas. Isso mostra que o recálculo usa a mesma função da 1.0.1.
   - As colunas novas são gravadas como texto, como as da v3.

**V-N6c (L3a):**
- **amostra principal:** 60 páginas do escopo principal, sem as 70 da V-N6 (`staging/cd07b_vn6_v1_amostra`) e as 95 da V-N6b (`staging/cd07b_vn6b_amostra`). Sem uma das duas amostras, nada é sorteado. A alocação é a mesma da F4a. A semente nova, 20261201, foi fixada antes do sorteio. O critério não muda: proporção ≥ 0,90 e Wilson inferior ≥ 0,80 [wilson1927; brown2001interval];
- **extras de decisão:** 5 de cada fonte (capitalizo, daytradebrasil, infomoney e investidor10), fora da principal. Mais de 1 não ok em 5 volta como decisão;
- **estrato vídeo:** 30 páginas do subcorpus vídeo, sorteadas com a semente, só com a pergunta "a página tem notícia aproveitável em texto?". O resultado sai com Wilson. Se mais de 30% tiverem notícia, a L2c volta como decisão. Nessas páginas, a página de conferência mostra um aviso e só essa pergunta;
- **lembrete na página** [abercrombie2025consistency], sempre visível no alto:
  - é lixo: "leia também" e chamada para outra notícia, rótulo "Publicidade", convite para newsletter, canal ou redes sociais, anúncio de corretora ou de curso;
  - não é lixo: aviso legal depois de opinião ou análise, e cotações num resumo de mercado;
- **pastas e arquivos novos:** `staging/cd07b_vn6c_amostra`, `staging/cd07b_vn6c` e `cd07b_vn6c_rotulos.csv`. O manifesto da amostra registra o sha256 das duas amostras anteriores.

**Testes (container):**
- **self-test da limpeza v4:** 56 verificações. Cobre:
  - chamada única, rótulo, linha com padrão repetida (sai) e única (fica), aviso legal e cotação (ficam);
  - a trava pelos 50% e a trava pelos 200 caracteres, cada uma num caso separado;
  - a V-E2d reprovada com mais de 1/3 de travas;
  - o escopo vídeo só nas 2 fontes;
  - sha256 e marca F4a recalculados: uma newsletter longa repetida sai e a marca cai; um trecho comum repetido continua marcado;
  - a conferência dos sha256 pega um sha256 ou um tamanho errado;
  - coletor alterado recusado.
- **self-test da V-N6c:** 64 verificações, com o `node --check` do JavaScript da página, para não repetir o defeito das páginas do CD04 (P9, 7.23).
- **página num navegador de verdade** (Chrome sem tela, Playwright): todos os itens respondidos com cliques, CSV baixado pelo botão e avaliado. 87 verificações, sem erro de JavaScript;
  - o teste achou um ponto de uso, não um defeito: com o cursor na caixa de observação, as setas movem o cursor, e não a página.
- **mutações:** 21 de 21 pegas na limpeza v4 e 17 de 17 na V-N6c. Na primeira rodada, escapou a mutação da trava de 50%, porque o único caso de trava era o dos 200 caracteres; foi criado um caso só dos 50%.
- **ensaio do roteiro:** 25 de 25, numa cópia do projeto sintético no estado do WSL de hoje (limpeza 1.0.1 e V-N6 1.1.1 instaladas, v3 e amostras publicadas). Cobre:
  - instalação, com a V-N6 1.1.1 guardada;
  - recusa de SHA256SUMS alterado, de V-N6 desconhecida, de limpeza v4 diferente e de projeto sem a amostra da V-N6;
  - prévia e SIM; v4 publicada sem mudar a v3 nem a amostra da V-N6b;
  - espelho sem texto, conferido pelo sha256;
  - sorteio sem nenhuma página das amostras anteriores;
  - página respondida no Chrome; avaliação pela pasta Downloads;
  - Ctrl+C no meio da prévia: código 130, nada gravado e nenhuma pasta temporária (o script passou a tratar o sinal TERM do roteiro).
- **tempo:** prévia em 41.180 páginas sintéticas em 16 s.

**Referências conferidas (bib):**
- kanaris2009genre: *Information Processing & Management* 45(5):499–512, Elsevier, DOI 10.1016/j.ipm.2009.05.003 (Crossref);
- abercrombie2025consistency: publicado nos anais do 4º Workshop on Perspectivist Approaches to NLP (ACL, nov. 2025, p. 63–74, DOI 10.18653/v1/2025.nlperspectives-1.6), com 5 autores. A versão do arXiv (2301.10684, 3 autores) é a preprint. A proposta tinha citado como preprint aceito em workshop.

**Imagens dos testes:** os PNG com a página (texto sintético) foram recodificados na cópia para o espelho. Por isso, ficaram fora do SHA256SUMS.

**Próximo passo (usuário):** `instalar` e `limpar` no WSL, com a tela da prévia enviada antes do `sortear`.

---

## N8bo. Limpeza 1.0.2 instalada; `cd07b_textos_v4` publicada (01/12/2026, 9h26 a 9h45)

**Execução no WSL** (tela colada às 9h31; log `limpar_20261201_092647.txt` e tabelas sem texto no espelho, em `registros/2026-12-01/cd07b_textos_v4/`):
- **`instalar`:** SHA256SUMS conferido; a V-N6 1.1.1 foi guardada em `archive/CD07b_VN6_R111_20261201/`. Os self-tests passaram: limpeza v4 com 56 verificações e V-N6c com 63. O WSL não tem `node`, então o `node --check` da página ficou só nos testes da entrega, como previsto nas instruções;
- **`limpar`:** prévia em 74 s, com a barra única; SIM; gravação em 82 s. Publicado em `staging/cd07b_textos_v4`.

**Resultado (42.315 páginas; 41.298 no corpus):**
- **L2a:** 2.630 páginas do corpus no escopo vídeo (daytradebrasil 2.206 e capitalizo 424); 38.668 no escopo principal;
- **L1a:**
  - 8.053 páginas com linhas candidatas e 8.025 com remoção;
  - linhas removidas: 6.349 chamadas, 3.151 rótulos de publicidade e 3.494 por padrão e repetição;
  - 786.328 caracteres removidos, 0,67% dos 118,2 milhões;
- **travas:** 28 páginas (daytradebrasil 24 e acionista 4), 21 delas no escopo vídeo. Nenhuma fonte passou de 1/3 das candidatas;
- **por fonte, as maiores remoções:**
  - daytradebrasil: 899 páginas e 4,19% dos caracteres, quase tudo por padrão e repetição (1.433 linhas);
  - investidor10: 724 páginas e 2,2% (754 chamadas);
  - infomoney: 3.232 de 3.297 páginas e 1,66% (3.140 rótulos "Publicidade" e 2.900 chamadas). O diagnóstico tinha achado o rótulo em 3.135 páginas;
  - moneytimes: 784 páginas e 1,53%;
  - fiis: 1.085 páginas e 0,33%;
  - suno: 837 páginas e 0,38%;
- **V-E2d APROVADA**, nos seis itens:
  - páginas iguais;
  - texto v4 = v3 menos as linhas removidas;
  - 0 linhas protegidas removidas;
  - 0 linhas da condição 3 sem repetição;
  - nenhuma fonte com trava acima de 1/3;
  - sha256 e tamanhos certos.

**Conferência do Claude (9h40), nas tabelas sem texto do espelho:**
- **integridade:**
  - o espelho confere com o `SHA256SUMS_wsl.txt`, e o manifesto confere com a tabela de metadados;
  - o manifesto registra a entrada certa: o sha256 dos metadados da v3 (313cd896…) é igual ao da cópia da v3 no espelho;
  - registra também a revisão 1.0.2, a V-E2d e a V-E2 aprovadas, o coletor b11ae1a5…, os padrões 1711cbd7… e o script 3c9a4123…;
- **mesmas 42.315 URLs, na mesma ordem.** Nenhuma coluna da v3 mudou fora dos campos que dependem do texto, e as colunas `*_v3` são iguais aos valores da v3;
- **sha256 novo em exatamente 8.025 páginas,** as mesmas com remoção. A diferença entre o tamanho da v3, o da v4 e os caracteres removidos é só de quebras de linha (mediana 0, máximo 21);
- **quanto sai por página** (corpus, 7.963 páginas com remoção): mediana de 2,9%, percentil 90 de 10,4%, percentil 99 de 31,5% e máximo de 49,2%;
- **escopo principal:**
  - 7.284 páginas com remoção;
  - 39 perderam mais de 30%: daytradebrasil 23, moneytimes 6, infomoney 3, monitordomercado 3, acionista 2 e neofeed 2;
  - 11 ficaram com menos de 300 caracteres (eram 300 ou mais) e passam a ter `marca_curto`;
  - no total, `marca_curto` foi de 650 para 681 páginas;
- **linhas por página:** chamadas em 4.057 páginas (até 11 numa página), rótulos em 3.143 (até 2) e padrão e repetição em 2.732 (até 8);
- **marca F4a (trecho repetido):** 0 páginas na v3 e 0 na v4. A limpeza 1.0.0 já tinha zerado essa marca (Parte 8, N8be);
- **população da V-N6c** (escopo principal, antes de tirar as amostras anteriores): 38.668 páginas, com capitalizo 391, daytradebrasil 676, infomoney 3.297 e investidor10 977. Dá para tirar os 5 extras de cada fonte.

**Leitura:**
- a limpeza tirou pouco texto (0,67%) e muito lixo localizado. O efeito maior é no daytradebrasil, que é a fonte com mais linhas de redes sociais repetidas (N8bl, parte E);
- as páginas que perderam mais de 30%, e as que ficaram curtas, estão sobretudo no daytradebrasil. A V-N6c mede se a remoção foi certa. Pela condição 1, uma frase normal que começa com "Leia mais" pode ter saído. Esse risco foi registrado na proposta e só é medido na conferência humana, porque o Claude não lê o texto (D2).

**Próximo passo (usuário):** `sortear`. Depois vem a conferência das cerca de 110 páginas da V-N6c (60 principais, até 20 extras e 30 de vídeo, estas só com uma pergunta) e o `avaliar`.

---

## N8bp. Trabalho em paralelo à V-N6c: escolhas, duplicatas exatas e proposta C, D e S (01/12/2026, 10h00 a 10h25)

**Pedido (10h00):** "Estou avaliando as paginas, vai demorar um pouco. Tem outra coisa que pode ir rodando no WSL ou que voce possa ir fazendo em script para redermos com o tempo?"

**Escolhas do usuário (10h05, entre opções apresentadas pelo Claude):** V-N3' (datas), duplicatas entre sites e cópia de segurança do `raw/`, com destino num **HD externo**. O diagnóstico dos 44 ERRO e 7 VAZIO do CD04 não foi escolhido agora. Escolher o tema não é aprovação: cada item segue proposta → "ok" → entrega com testes.

**Duplicatas exatas, contadas pelo Claude no container** (metadados da v4 no espelho, sha256 43052edf… igual ao `SHA256SUMS_wsl.txt`; sem texto; tabelas em `registros/2026-12-01/dedup_previa/`):
- população: escopo principal dentro da janela, 38.668 páginas de 26 fontes, com 38.544 `sha256_normalizado` distintos;
- 76 grupos com o mesmo hash, somando 200 páginas: **124 cópias excedentes (0,32%)**;
- 75 grupos dentro da mesma fonte: daytradebrasil 33 grupos e 113 páginas, infomoney 18 e 36, fundsexplorer 10 e 21, acionista 5 e 10, nordesteinvesting 4 e 8, e outros 5 grupos. 15 grupos têm menos de 300 caracteres;
- **só 1 grupo entre fontes:** fiis e nordesteinvesting, em 09/06/2025, com 4.143 caracteres;
- 73 dos 76 grupos têm todas as cópias em menos de 24 h; o maior intervalo é de 28 dias;
- 1 par de endereços que redirecionam para a mesma URL final (nordinvestimentos);
- escopo vídeo (fora da população): 50 grupos e 193 cópias excedentes.

**Indicador pela URL (metadado, não texto):** o mesmo final de endereço com pelo menos 5 palavras (sem extensão e sem número longo no fim) aparece em 2 ou mais fontes, com datas até 7 dias, em 533 casos, somando 1.289 páginas de 18 fontes. Em nenhum desses casos o `sha256_normalizado` é igual entre as páginas.
- maiores combinações: clicagoias + moneytimes 153 (os finais de endereço trazem as mesmas siglas, como `-mtm` e `-jcav`); fiis + fundsexplorer + statusinvest + suno 70; fundsexplorer + statusinvest + suno 69; statusinvest + suno 51; fiis + suno 50;
- **leitura:** a republicação entre portais existe e não aparece no hash exato, porque o texto extraído difere na formatação. Isso justifica a etapa por trechos (shingles) de N5.3. Mesmo final de endereço não prova mesmo texto.

**Fatos levantados para a V-N3':**
- na sondagem CD07a, todas as 23 consultas ao Wayback esgotaram o tempo, com cerca de 3,7 h perdidas (Parte 2, N8d). Daí a sonda curta antes da rodada e as paradas por falhas seguidas;
- limites do Wayback em 2026: a biblioteca Python `wayback` reduziu o padrão para 24 pedidos por minuto na v0.5.1 (19/06/2026), para acompanhar o limite imposto pelo servidor [wayback_py_changelog]; o Internet Archive relatou em 15/09/2026 proteções contra tráfego automático com respostas 429, sem números [ia2026access];
- a configuração v5 tem, para várias fontes, a página de listagem de FIIs (`listagens`), usável como evidência de listagem;
- **nota para a análise final:** 30.361 das 38.668 páginas (79%) têm data de atualização, quase sempre a "modified" da API do WordPress. A sensibilidade pré-registrada "sem as notícias com marca 'atualizado em'" vai precisar de definição operacional antes do uso.

**Proposta escrita (10h25):** `claude/proposta_paralelo_vn3_copia_dup_v1.md` (espelho `registros/2026-12-01/`):
- **C, cópia de segurança:** C1a (recomendada) projeto inteiro sem ambiente e caches, ou C1b só `raw/`; pasta nova por cópia no HD; sha256 na cópia e na releitura; conferência com os sha256 já registrados; retomada; modo `verificar`; C2 pede confirmação explícita de que os textos D2 vão para um HD do usuário, fora de nuvem e fora do espelho;
- **D, V-N3':** população de 38.668 páginas; mínimo de 3 por fonte e o resto proporcional (de 38 a 3 por fonte; 100 dos 181 estratos fonte × ano); semente 20261202; evidência pelo Wayback (a própria URL e, se preciso, listagens até 7 dias depois); CC-NEWS e GDELT fora, com motivo; critério pré-registrado sem mudança; conferência do título só descritiva; 12 pedidos por minuto, sonda, paradas por 429 e por falhas;
- **S, duplicatas:** 5-shingles, MinHash 128 com LSH 32 × 4, Jaccard exato, só com o passado; S2a (recomendada) limiar 0,5 com auditoria cega de 60 pares; roda depois da V-N6c.
- **referências novas,** a incluir no `.bib` depois da aprovação: broder2000minwise (*Journal of Computer and System Sciences*, Elsevier, DOI 10.1006/jcss.1999.1690), theobald2008spotsigs (SIGIR 2008, DOI 10.1145/1390334.1390431), ainsworth2011archived (JCDL 2011, p. 133–136; DOI a conferir), wayback_py_changelog e ia2026access (fontes técnicas, sem revisão por pares). Information Sciences: nada encontrado.

**Próximo passo (usuário):** responder à proposta ("ok" com as escolhas) e informar a letra do HD. A conferência da V-N6c continua em paralelo.

---

## N8bq. Proposta C, D e S aprovada; cópia de segurança e V-N3' entregues (01/12/2026, 10h18 a 11h05)

**Aprovação (10h18):** "ok", com o caminho do HD externo (`D:\Arquivos Gilberto`) e o pedido de criar uma pasta para o backup dentro dela. Pergunta do usuário: "Depois quando tivermos mais na frente tem como fazer so um incremental, certo? Sem precisar copiar tudo de novo".
- **Leitura do "ok" pelo Claude, registrada na entrega:** as opções recomendadas da proposta, ou seja, C1a (projeto inteiro, sem o ambiente), C2 (textos D2 no HD do usuário, fora de nuvem e fora do espelho), D1 a D6 como propostos e S1 + S2a.
- **Resposta à pergunta:** sim; o modo incremental foi incluído já na 1.0.0 da cópia.

### Cópia de segurança 1.0.0 (item C)

**Entrega:** `registros/2026-12-01/copia_v100/` (SHA256SUMS de 8 arquivos, sha256 da lista eb626042…, conferido no espelho):
- `copia_seguranca.py` 1.0.0 (sha256 90efab96…), só biblioteca padrão do Python;
- `rodar_copia.sh` (f80b58d9…), com `instalar`, `copiar`, `acompanhar`, `parar`, `verificar` e `incremental`, no modelo dos roteiros anteriores (execução em segundo plano com `setsid nohup` e barra única);
- `INSTRUCOES_COPIA.md` e `testes/`.

**O que faz:**
- **destino:** `D:\Arquivos Gilberto\doutorado_backup\<AAAAMMDD_HHMMSS>_completa\` (ou `_incremental`), sempre numa pasta nova;
- **fora da cópia:** `.venv*`, `__pycache__`, `.cache`, `.ipynb_checkpoints`, `node_modules`, caches de teste e `logs/copia/` (o log e o progresso da própria cópia, que mudam enquanto ela roda);
- **cada arquivo:** sha256 durante a leitura, gravação como `.parcial` com `fsync`, renomeação, releitura do destino e conferência do sha256. Se a releitura não bater, há uma segunda tentativa; depois, o arquivo vai para a lista de falhas;
- **arquivo alterado durante a cópia** (tamanho ou data): copiado de novo no fim; se mudar outra vez, fica como "em uso". Isso não é falha: a cópia fica `concluida_com_arquivos_em_uso`, e o arquivo entra no próximo incremental;
- **incremental:** compara tamanho e data com o catálogo da última cópia concluída. Os arquivos com tamanho e data iguais têm o sha256 recalculado na origem; se o conteúdo mudou sem mudar a data, o arquivo é copiado de novo e relatado (possível corrupção). Arquivos removidos são só relatados;
- **catálogo** (`_copia/catalogo.csv`): todos os arquivos do projeto no momento da cópia, com tamanho, data, sha256 e a pasta do HD que guarda a cópia. O `verificar` segue essa cadeia (completa + incrementais). Restaurar é copiar a completa e depois as incrementais, em ordem;
- **conferência com os sha256 já registrados** no projeto (listas `SHA256SUMS*` e manifestos `.json`): só relato, em `registros_divergentes.csv`;
- **travas:** destino em `/mnt/<letra>`, diferente do `C:`, montado e em outro dispositivo; nome com "OneDrive", "Google Drive", "Dropbox" ou "iCloud" recusado (regra D2); espaço livre de pelo menos o total + 10%; FAT32 com arquivo acima de 4 GiB recusado (o sistema de arquivos vem do PowerShell, `Get-Volume`); nomes que só diferem em maiúsculas e nomes reservados do Windows recusados;
- **retomada:** uma cópia interrompida fica `em_andamento`; rodar `copiar` de novo continua na mesma pasta, pulando os arquivos anotados em `feitos.csv`;
- **saídas:** no HD, `_copia/` com catálogo, `SHA256SUMS`, manifesto (versão e sha256 do script, horários, contagens) e listas; no WSL, cópia do manifesto, do catálogo e do log em `documentacao/copias/<pasta>/`; no espelho, só manifesto, listas e log (sem o catálogo).

**Testes** (container do Claude, Python 3.13):
- self-test: 51 de 51 (projeto sintético com arquivo grande, nome com espaço e acento, link simbólico, `.venv`, `SHA256SUMS` e manifesto `.json`);
- mutações: 18 de 18 pegas. Uma escapou na primeira rodada ("sem trava do C:"), porque o teste aceitava qualquer mensagem com "C:"; o teste passou a exigir a mensagem da trava;
- ensaio do roteiro: 21 de 21 (instalar, copiar com NAO e com SIM, verificar, parar e retomar, segunda cópia completa em pasta nova, incremental, verificar a cadeia, HD não montado, pasta "Arquivos Gilberto" ausente, SHA256SUMS alterado);
- **defeitos achados e corrigidos antes da entrega:** pasta e relatório com o mesmo segundo no nome (a cópia passou a esperar o segundo seguinte); `scripts/` inexistente no projeto do ensaio; `SHA256SUMS_wsl.txt` do espelho incluía a si mesmo; variável da barra declarada de forma errada no roteiro; o log da própria cópia mudava durante a cópia (daí a exclusão de `logs/copia/`); formatação de números.

### V-N3' 1.0.0 (item D)

**Entrega:** `registros/2026-12-01/cd07b_vn3_v100/`:
- `cd07b_vn3.py` 1.0.0 (sha256 e6c7f6bf…), com `sortear`, `coletar` e `avaliar`;
- `rodar_cd07b_vn3.sh` (75f92cce…), com `instalar`, `sortear`, `coletar`, `acompanhar`, `parar` e `avaliar`;
- `INSTRUCOES_CD07b_VN3.md` e `testes/` (com um Wayback simulado).

**O que faz** (proposta, item D):
- **amostra:** 200 das 38.668 páginas do escopo principal dentro da janela (metadados da v4); pelo menos 3 por fonte e o resto proporcional; dentro da fonte, proporcional ao ano; semente 20261202; ordem de coleta sorteada. O Claude rodou o sorteio na cópia dos metadados do espelho (sha256 43052edf…): de 38 (fiis) a 3 por fonte, 100 dos 181 estratos, 5 notícias de 2010 a 2016, 162 com data de atualização; o `cd07b_vn3_amostra.csv` sai com sha256 97283f62…, e o do WSL tem de ser igual;
- **robots.txt do Wayback:** lido a cada rodada, sem cache. Se proibir `/cdx/`, nada é consultado (código 5); se proibir só `/web/`, E2 e a conferência do título ficam de fora e são relatadas;
- **sonda:** 5 consultas CDX; com 3 ou mais falhas, a coleta não começa (código 4);
- **E1:** CDX da URL e da URL final (se diferente), só status 200, as 5 capturas mais antigas;
- **D5 (título, só descrição):** a captura mais antiga de E1 é baixada no modo `id_`, e o título extraído (do parquet, só no WSL) é procurado no texto normalizado da captura;
- **E2:** só quando E1 não confirma; CDX da página de listagem da configuração v5 (quando existe) e da página inicial, de 1 dia antes a 7 dias depois da data declarada, uma captura por dia; no máximo 3 capturas lidas por notícia, a listagem primeiro; procura o endereço da notícia entre os links;
- **rede:** 1 pedido a cada 5 s; limite de 30 s; 2 tentativas; uma resposta 429 faz pausa de 10 min, e a segunda encerra a rodada; 5 falhas seguidas encerram a rodada; cache por pedido no WSL, e rodar de novo continua sem repetir pedidos;
- **avaliação:** confirma (T − D ≤ 7 dias), tardia, sem evidência e incompleta; critério pré-registrado sobre confirma ÷ (confirma + tardia); descrições: pior caso, ponderada por fonte × ano, sem data de atualização, marca "anterior", origem da evidência e título;
- **D2:** a amostra, o resultado da coleta e a saída têm só URL, datas, contagens e marcas; as páginas baixadas do Wayback ficam no cache do WSL.

**Três detalhes de implementação que a proposta não fixava, explicados ao usuário na entrega:**
1. **E2 lê no máximo 3 capturas por notícia,** somando listagem e página inicial, para manter o volume perto do previsto (cerca de 650 pedidos);
2. **o robots.txt do Wayback é respeitado,** como na coleta dos portais (E7a);
3. **notícias incompletas** (algum pedido falhou e não houve evidência) ficam fora do denominador, como as sem evidência, e contam como falha no pior caso. Com mais de 10 (5% da amostra), o resultado não é gravado e é preciso rodar `coletar` de novo.

**Testes** (container do Claude, Python 3.13, com pandas, pyarrow e PyYAML):
- self-test: 44 de 44, com um Wayback simulado (servidor HTTP local) e seis tipos de caso com resposta conhecida: captura 1 dia depois, captura 30 dias depois com listagem até 7 dias, captura 30 dias depois sem listagem, nenhuma captura, captura 10 dias antes e título diferente;
- cobre também: sorteio determinístico, mínimo por fonte, Wilson (55 de 60: 0,819 a 0,964), critério (55/60 e 171/190 reprovam; 196/200 e 180/190 aprovam), robots.txt proibindo `/cdx/` ou `/web/`, sonda com 3 falhas, Wayback inacessível, uma e duas respostas 429, 5 falhas seguidas, ritmo medido no servidor, cache e retomada, SIGTERM, limite de incompletas, D2 nas saídas e metadados com BOM (como os do WSL);
- **mutações:** 18 de 18 pegas (sem ritmo, 429 repetido, falhas seguidas, cache, robots.txt de `/cdx/` e de `/web/`, janela de 35 dias, E2 desligada, título sempre "sim", sonda, critério sem Wilson, título vazando para a tabela, sobrescrita, mínimo por fonte, limite de incompletas, SIGTERM, robots.txt no cache e vídeo na população);
- **ensaio do roteiro:** 14 de 14 (instalar, sortear com NAO e com SIM, sonda com NAO, coletar, parar e continuar, espelho sem título, avaliar, avaliar de novo, SHA256SUMS alterado);
- **defeitos achados e corrigidos antes da entrega:** o meta do WSL tem BOM (lido agora com `utf-8-sig`; o teste passou a usar BOM); o robots.txt ia para o cache (agora é lido de novo a cada rodada); a barra não chegava a 100%; o limite inferior de Wilson esperado no teste estava errado (0,818 em vez de 0,819; a função estava certa).

**Entregas conferidas no espelho** (`sha256sum -c` pelo Claude): `copia_v100/` (lista eb626042…, 8 arquivos) e `cd07b_vn3_v100/` (lista 2072e50a…, 9 arquivos). A cópia foi avisada ao usuário às 10h40, antes do fim dos testes da V-N3'.

**Bibliografia:** 5 entradas novas em `referencias_corpus_textual_p2.bib` (102 → 107): broder2000minwise (*Journal of Computer and System Sciences*, Elsevier), theobald2008spotsigs (SIGIR 2008), ainsworth2011archived (JCDL 2011, DOI 10.1145/1998076.1998100 conferido), wayback_py_changelog e ia2026access (fontes técnicas, sem revisão por pares).

**Item S (duplicatas por trechos):** o script vem depois, para rodar depois da V-N6c, como aprovado.

**Próximo passo (usuário):** rodar a cópia (`instalar` e `copiar`) e a V-N3' (`instalar`, `sortear`, `coletar`; depois `avaliar`), enquanto continua a V-N6c, e mandar as telas.

---

## N8br. Nomes duplicados em `documentacao/`; cópia completa concluída; amostra da V-N3' e parada no robots.txt do Wayback (01/12/2026, 12h05 a 15h50)

**Correção de N8bq:** o aviso ao usuário de que a cópia estava pronta foi dado entre 10h40 e 10h52, e não exatamente às 10h40.

### Nomes duplicados em `documentacao/` (12h05 a 12h13)

- **12h05:** a prévia da cópia parou (código 2, nada copiado) pela trava de nomes: `documentacao/registro_metodologico_artigo_p11_cd07b_vn6b.md` e `documentacao/REGISTRO_METODOLOGICO_ARTIGO_P11_CD07b_VN6b.md` só diferem em maiúsculas, e o Windows (NTFS) trataria os dois como o mesmo arquivo.
- **Causa: erro do Claude.** As linhas `cp` de 10h25 e 11h05 usaram o nome em minúsculas, mas a pasta do WSL já guardava o P11 em maiúsculas. O arquivo em minúsculas era a versão 4dd7e14c57f6 (linha de 10h25); o de maiúsculas, a 2bdfa5231cef; a linha de 11h05 (b3efc394c07f) não tinha sido rodada.
- **12h07:** o usuário rodou de novo só o `copiar` (o bloco de correção ainda não tinha sido rodado), e a prévia parou igual. **12h10:** o bloco seguinte conferiu os sha256 e não trocou nada, porque o arquivo em minúsculas não era a versão esperada ("NAO TROCADO"), como previsto no próprio bloco.
- **Correção (12h13):** o arquivo em minúsculas foi para `archive/documentacao_duplicata_20261201/`, sem apagar nada; a versão atual entrou no nome em maiúsculas, e o bib foi atualizado, os dois com `cp --backup=numbered` (as versões anteriores ficam como `.~1~`). Os três códigos conferiram: b3efc394c07f, 9bb96e34a092 e e5ddb1e45e86.
- **Convenção dos nomes em `documentacao/`, vista na listagem do usuário:** `REGISTRO_METODOLOGICO_ARTIGO_P11_CD07b_VN6b.md` e `REGISTRO_METODOLOGICO_ARTIGO_P2_NOTICIAS.md` em maiúsculas; `estado_corpus_textual.md`, os `.bib` (com cópias numeradas antigas, `.~1~` a `.~4~`) e as propostas em minúsculas. Daqui em diante, as linhas `cp` usam esses nomes, com `cp --backup=numbered`.
- **Para o artigo (método):** a trava de nomes da cópia, pensada para o NTFS, achou uma inconsistência real na documentação antes de qualquer gravação.

### Cópia de segurança completa (12h14 a 15h23)

**Prévia (12h13):**
- 202.176 arquivos, 82,89 GB. As maiores pastas: `data/text_corpus/raw` (137.311 arquivos, 63,83 GB), `models/` (10,64 GB), `data/text_corpus/registry` (3,07 GB), o resto de `data/` (2,14 GB), `outputs/` (1,21 GB) e `archive/` (1,06 GB);
- fora da cópia: `.venv_gilberto`, `.venv_glaciano`, `__pycache__` e `logs/copia`; 6 links simbólicos, registrados no catálogo e não copiados;
- HD com 406,72 GB livres, NTFS, montado em `/mnt/d` (9p);
- aviso: 13 nomes com `:` (arquivos `…:Zone.Identifier`, marcas de arquivo baixado no Windows). O WSL converte o caractere na cópia.

**Execução:** SIM às 12h14; terminou às 15h23 (3h09), com a barra única.
- **STATUS: CONCLUIDA.** 202.176 arquivos (89.001.604.480 bytes) copiados e conferidos pelo sha256 na leitura e na releitura; 0 falhas, 0 em uso e 0 sem cópia;
- pasta no HD: `D:\Arquivos Gilberto\doutorado_backup\20261201_121417_completa\`;
- manifesto, listas e log no WSL (`documentacao/copias/20261201_121417_completa/`, com o catálogo) e no espelho (`registros/2026-12-01/copia_seguranca/20261201_121417_completa/`, sem o catálogo), conferidos pelo Claude com `sha256sum -c`;
- o manifesto registra o script 90efab96… (1.0.0) e o Python 3.12.3.

**Conferência com os sha256 já registrados no projeto:** 1.319 conferem; 6 divergem:
- `config/cd03_decisoes_identidade.csv`, nos manifestos de `cd03_v1` e de duas pastas de `cd03_v2_identidades` (29/11, 21h42 e 21h56): registrado 401f5816…, atual 1829ebd2…. **É legítimo:** a aprovação K2a (30/11, 10h03; Parte 7, seção 7.9) trocou o registro de decisões, que passou a ter 31 decisões e o sha256 1829ebd2…, e o anterior foi para `archive/CD03_DECISOES_20261130T130308Z/`. Os manifestos guardam a versão usada naquele momento;
- `scripts/15_explicabilidade_shap.py`, `16_estabilidade_explicativa.py` e `17_testes_estatisticos_previsao.py`, diante dos manifestos de patches de 29/10 (`logs/patches/…`). **Explicação provável:** os scripts mudaram depois desses patches. Fica a conferir na lista de patches.
- Nenhuma divergência na camada bruta entre os arquivos que têm sha256 em listas `SHA256SUMS` ou em manifestos `.json`. A conferência não lê parquets, então os sha256 dos PDFs do FNET guardados em tabelas (por exemplo, `cd03_downloads.parquet`) não entraram nela; a integridade da cópia em si vem da releitura de cada arquivo.

**Pendência 8 (cópia fora do WSL): resolvida.** Falta o `verificar`, depois de desconectar e reconectar o HD, para reler tudo do disco. As próximas cópias serão incrementais.

### V-N3': instalação, amostra e parada no robots.txt (13h56 a 13h58)

- **`instalar`:** SHA256SUMS conferido; Python 3.12.3, PyYAML 6.0.3 e pyarrow 25.0.1; self-test 44 de 44 (cópia do espelho e instalada, 35 s cada);
- **`sortear` (SIM):** 38.668 páginas; de 38 (fiis) a 3 por fonte; 100 de 181 estratos. Gravada em `staging/cd07b_vn3_amostra` e copiada para o espelho. **O `cd07b_vn3_amostra.csv` tem sha256 97283f629bbf4d96…, igual ao sorteio feito pelo Claude na cópia dos metadados**, e o espelho confere com o `SHA256SUMS_wsl.txt`;
- **`coletar`, prévia (13h57):** "o robots.txt do Wayback nao respondeu; nada foi consultado" (código 4), depois de 66 s (2 tentativas com limite de 30 s). Nenhuma consulta CDX foi feita.

**Leitura do Claude:**
- o desenho funcionou: a parada veio em 66 s, e não em horas, como na CD07a;
- é o mesmo sintoma da CD07a (15/11): nenhuma resposta, só tempo esgotado, sem 403 nem 429. A causa provável está no caminho de rede entre o WSL e o web.archive.org (IPv6, rede do WSL ou bloqueio da rede do usuário pelo Internet Archive), e não no script;
- **diagnóstico pedido** (só leitura, 5 pedidos): resolução do nome, `curl` por IPv4 e por IPv6, archive.org e um site de controle, e o robots.txt aberto no navegador do Windows. Caminhos conforme o resultado: só o IPv6 falha → revisão para forçar IPv4 (com "ok"); o Windows abre e o WSL não → configuração de rede do WSL; nada abre o Wayback → decisão do usuário sobre a V-N3'.

**Próximo passo (usuário):** diagnóstico de rede; conferência da V-N6c e `avaliar`; `verificar` da cópia quando der.

