# Proposta CD07b — limpeza 1.0.2: linhas de propaganda, páginas de vídeo e V-N6c (v1)

- **Data:** 01/12/2026, 8h50. **Situação:** aguardando aprovação ("ok" aprova as opções recomendadas; "aprovado" também vale).
- **Base:** registro P11, seções N8bh a N8bm; relatório do diagnóstico `registros/2026-12-01/cd07b_diag_vn6b_v102/diag_vn6b_20261201_074447.txt` (sem texto).
- **Regras de governança:** só prévia sem `--write`; publicação em pasta nova (`staging/cd07b_textos_v4`), sem mexer na v3; manifesto com sha256; textos das notícias só no WSL (D2).

---

## 1. Problema

- A V-N6b reprovou: 47 de 60 páginas ok (0,783; Wilson de 0,664 a 0,869), contra 0,90 e Wilson inferior de 0,80.
- **Correção descritiva (01/12, 8h20):** o usuário reabriu as 6 páginas do investidor10 com linha "leia também" rotuladas sem lixo. Todas eram chamadas para outra notícia, ou seja, lixo pela definição. Duas delas estão na amostra principal (itens 075 e 079). Pela definição, o resultado seria 45 de 60 (0,750). O registro publicado da V-N6b não muda; a correção fica anotada.
- O lixo restante tem três naturezas:
  1. linhas de propaganda e chamadas dentro do corpo da notícia;
  2. páginas de vídeo do capitalizo e do daytradebrasil;
  3. material educativo do daytradebrasil, que coincide com as páginas de vídeo: as 3 páginas "não é notícia" da V-N6b são de vídeo.

## 2. Evidência (diagnóstico 1.0.2, N8bl)

- Os padrões fixados antes acham propaganda em 11 de 26 páginas com lixo. Sozinhos, não bastam.
- Das 15 páginas com lixo sem nenhum padrão, 10 são de vídeo (capitalizo 6, daytradebrasil 4).
- As linhas de propaganda ficam dentro do mesmo bloco do texto da notícia. Tirar o bloco levaria de 80% a 100% das linhas boas, então a limpeza tem de ser por linha.
  - **Exceção:** o rótulo "Publicidade" do infomoney. Ele está em 3.135 de 3.297 páginas, sempre no início.
- Nenhuma linha com padrão chega ao limite do molde, mas muitas se repetem em 2 ou mais páginas da mesma fonte ("quase molde"). Exemplos:
  - daytradebrasil redes sociais: 169 linhas em 649 páginas;
  - infomoney "leia também": 262 linhas em 633 páginas;
  - suno "leia também": 124 linhas em 414 páginas;
  - suno anúncio de corretora: 69 linhas em 268 páginas.
- As chamadas "leia também" do investidor10 são quase todas únicas: 549 linhas em 529 páginas, cada uma com o título de outra notícia. A regra de repetição não pega esse caso, mas o começo da linha pega.
- A marca `com_video` vale para qualquer vídeo embutido: infomoney 1.825 de 3.297 páginas, daytradebrasil 2.206 de 2.882 e capitalizo 424 de 815. Sozinha, ela não separa página de vídeo de notícia com vídeo, exceto nas fontes em que o vídeo é o conteúdo.

## 3. Respostas do usuário (01/12, 8h20)

- **Páginas de vídeo:** "varia de página para página". Em algumas, dá para extrair notícia dos comentários sobre o vídeo.
- **Aviso legal** ("este conteúdo não constitui recomendação de investimento"): **não é lixo**. Costuma vir depois de opinião ou análise sobre um fundo; quem opina não se compromete caso o leitor invista.
- **investidor10:** as linhas "leia também" eram chamadas para outra notícia (lixo).

## 4. Opções

### L1. Linhas de propaganda e chamadas (todas as fontes)

**L1a (recomendada).** Uma linha da v3 sai quando cumpre uma das três condições:

1. **Chamada para outra notícia, pelo começo da linha:**
   - começos aceitos: "leia também", "leia mais", "leia a seguir", "veja também", "veja mais", "veja a seguir", "notícias/matérias/posts/artigos/conteúdos relacionados", "mais lidas", "recomendados para você", "você também pode gostar";
   - vale mesmo que a linha seja única;
   - "saiba mais" e "confira mais/também" ficam de fora, porque podem começar uma frase normal da notícia. Eles só saem pela condição 3.
2. **Rótulo de publicidade:** a linha inteira é "publicidade", "anúncio", "patrocinado", "conteúdo patrocinado" ou "publieditorial", ou contém "continua depois da publicidade". Isso cobre o rótulo do infomoney sem reler o HTML.
3. **Padrão e repetição:** a linha casa com um dos padrões fixados antes (newsletter, conta em corretora ou cupom, material gratuito, redes sociais, comentários ou as outras formas de chamada) e se repete em 2 ou mais páginas da mesma fonte. A chave é a mesma do molde: linha normalizada com 20 ou mais caracteres.

**Nunca saem:**
- aviso legal (decisão do usuário);
- cotações, que são conteúdo nos resumos de mercado do mercadohoje;
- linhas que não casam com nenhum padrão.

**Travas:**
- se a regra tiraria mais de 50% dos caracteres de uma página, ou a deixaria com menos de 200 caracteres, a página fica como está e ganha a marca `l1_trava`;
- se mais de um terço das páginas de uma fonte cair na trava, a V-E2d reprova e nada é publicado.

**Por que assim:**
- A repetição entre páginas do mesmo site é o sinal clássico de bloco de molde e ruído, separado do conteúdo principal, que varia de página para página:
  - nível 1, *Information Sciences*: [alassi2013template];
  - outros: [baryossef2002template; yi2003noise].
- Linhas curtas e chamadas são traços superficiais típicos de boilerplate [kohlschutter2010boilerplate].
- Regras por site, escritas à mão e conferidas por pessoas, são a prática de base da extração na web:
  - nível 2, Elsevier: [ferrara2014webextraction; kushmerick2000wrapper].
- Exigir padrão **e** repetição deixa a regra mais precisa que o padrão sozinho. Ela erra menos sobre frases normais, ao custo de deixar passar propaganda única.

**L1b.** A L1a, mais as linhas únicas com padrão de newsletter, corretora, material gratuito e redes sociais. Pega mais lixo, mas o risco de tirar frases normais não foi medido. Não é recomendada agora; fica como próximo passo se a V-N6c mostrar que a L1a não basta.

**L1c.** Sem regra de linhas: o lixo fica como limitação. A V-N6c provavelmente reprovaria de novo.

### L2. Páginas de vídeo do capitalizo e do daytradebrasil

**L2a (recomendada).** As páginas com `com_video` dessas duas fontes, em que o vídeo é o conteúdo, saem do corpus principal e vão para um **subcorpus "vídeo"**:
- são cerca de 2.630 páginas (daytradebrasil 2.206 e capitalizo 424), 6,4% do corpus;
- continuam nos dados, com a marca `escopo = video`, e a decisão pode ser desfeita;
- o dataset de sentimento usa o corpus principal;
- **a perda é medida:** a V-N6c inclui 30 páginas sorteadas do subcorpus vídeo, e o usuário diz se cada uma tem notícia aproveitável (sim ou não). A proporção, com Wilson, entra como limitação;
- **regra fixada antes:** se mais de 30% dessas páginas tiverem notícia, a L2c volta como decisão.

Fundamento: páginas de gêneros diferentes convivem no mesmo site, e separar o gênero da página é um problema próprio, com literatura própria. Nível 2, Elsevier: [kanaris2009genre]. Não achei artigo pertinente no nível 1 (*Information Sciences*) nesta busca.

**L2b.** Manter as páginas de vídeo no corpus, com a marca `escopo = video`, e tratar o lixo como limitação. É simples, mas a V-N6c tende a reprovar de novo: 10 das 15 páginas com lixo sem padrão são de vídeo.

**L2c.** Classificar página a página (notícia ou não) nessas duas fontes, com um modelo treinado em rótulos humanos (cerca de 200 páginas, 1 a 2 h de rotulagem) e avaliado à parte. É o mais preciso, mas custa rotulagem e um modelo novo. Pode ser feita depois, se a medida da L2a mostrar perda grande.

### L3. Validação: V-N6c

**L3a (recomendada).**
- **Amostra principal:** 60 páginas novas, sorteadas do corpus principal da v4 **sem as 95 páginas da V-N6b e as 70 da V-N6**, que foram usadas para desenhar as regras. A estratificação é a mesma da F4a.
- **Critério:** o mesmo, fixado antes: proporção ≥ 0,90 e Wilson inferior ≥ 0,80 [wilson1927; brown2001interval].
- **Extras:** 5 páginas de cada fonte que voltou como decisão (capitalizo, daytradebrasil, infomoney) e 5 do investidor10, com a mesma regra de antes (mais de 1 não ok em 5 volta como decisão). Mais as 30 páginas do subcorpus vídeo (L2a), só descritivas.
- **Lembrete na própria página de conferência**, com a definição fixada antes e exemplos:
  - **é lixo:** "leia também" e chamada para outra notícia; rótulo "Publicidade"; convite para newsletter, canal ou redes sociais; anúncio de corretora ou de curso;
  - **não é lixo:** aviso legal depois de opinião ou análise; cotações num resumo de mercado.

Fundamento: a 1ª rodada mostrou deriva do avaliador (N8bi e N8bl; anúncio de corretora, p ≈ 0,002). A literatura recomenda medir a estabilidade de quem rotula ao longo do tempo, além do acordo entre pessoas [abercrombie2025consistency, preprint aceito em workshop]. Um lembrete com exemplos na própria tarefa reduz a variação. Não achei artigo pertinente sobre deriva de anotador nos níveis 1 e 2 nesta busca.

**L3b.** Reusar a amostra da V-N6b. Não é recomendada: as regras foram desenhadas nessas páginas, e o resultado sairia otimista.

## 5. Implementação (depois do "ok")

- **`cd07b_limpar_textos.py` 1.0.2:**
  - nova etapa, v3 → `staging/cd07b_textos_v4`; a v3 fica como está;
  - tabela por fonte e por condição (1, 2, 3), sem texto: linhas e caracteres removidos e páginas na trava;
  - linhas removidas só no WSL (arquivo `*_COM_TEXTO.csv`);
  - V-E2d: travas, e conferência de que aviso legal e cotações não saíram.
- **`cd07b_vn6.py` 1.2.0:**
  - sorteio da V-N6c com as exclusões;
  - lembrete na página;
  - estrato descritivo de vídeo.
  - A página passa por `node --check` nos testes, para não repetir o defeito das páginas do CD04 (P9, seção 7.23).
- **Testes:**
  - self-test e mutações;
  - projeto sintético com chamada única, rótulo de publicidade, linha repetida com padrão, linha única com padrão (fica), aviso legal e cotação (ficam), trava de 50% e escopo vídeo;
  - ensaio do roteiro.
- **Tempo estimado:** cerca de 1,5 h de implementação e cerca de 10 min de limpeza no WSL.

## 6. Riscos

- A L1a deixa passar propaganda única. Se a V-N6c reprovar por isso, a L1b volta como decisão, com medida antes.
- A condição 1 pode, em casos raros, tirar uma frase normal que começa com "Leia mais…". A conferência da V-N6c mostra se isso acontece.
- A L2a perde notícias em parte das páginas de vídeo. A perda é medida e relatada.
- **Projeção na amostra da V-N6b, só para orientar (não é evidência):** das 13 falhas da amostra principal, 6 têm linhas que a L1a pode tirar e 4 são páginas de vídeo. O resultado vale na V-N6c, em páginas novas.

## 7. Referências

- **Já na bibliografia (`referencias_corpus_textual_p2.bib` e `referencias_corpus_textual.bib`):** alassi2013template (*Information Sciences*), ferrara2014webextraction (Elsevier), kushmerick2000wrapper (Elsevier), baryossef2002template, yi2003noise, kohlschutter2010boilerplate, wilson1927, brown2001interval.
- **Novas, a incluir no `.bib` com a implementação:**
  - **kanaris2009genre:** Kanaris, I.; Stamatatos, E. Learning to recognize webpage genres. *Information Processing & Management*, 45(5):499–512, 2009 (Elsevier). Volume e páginas conferidos no dblp em 01/12/2026; DOI a conferir.
  - **abercrombie2025consistency:** Abercrombie, G.; Rieser, V.; Hovy, D. Consistency is Key: Disentangling Label Variation in Natural Language Processing with Intra-Annotator Agreement. arXiv:2301.10684, aceito no 4th Workshop on Perspectivist Approaches to NLP (2025). **Preprint e workshop.**

## 8. Decisões pedidas

- **L1:** recomendada a L1a.
- **L2:** recomendada a L2a, com a medida da perda e a regra de volta para a L2c.
- **L3:** recomendada a L3a.
