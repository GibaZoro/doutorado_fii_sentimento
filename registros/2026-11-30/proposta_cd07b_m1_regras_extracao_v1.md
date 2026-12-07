# PROPOSTA CD07b — M1: regras de extração por site e limpeza de molde (`cd07b_textos_v2`)

- **Data:** 30/11/2026, 12h10.
- **Situação:** proposta. Nada foi implementado. Só vale com "aprovado" ou "ok".
- **Base:**
  - V-N6 reprovada (Parte 8, N8bb): 51 de 60, com as falhas em 5 fontes;
  - diagnósticos 1.0.0 e 1.1.0 (N8bc), só com seletores e contagens, sem texto de notícia. Saída em `registros/2026-11-30/diag_vn6_v110/diag_vn6_saida.txt`;
  - E3b ("regras por site só onde a V-N6 falhar") e F4a (proposta da revisão 1.2.0).
- **Citações:** chaves `[chave]` de `referencias_corpus_textual.bib` e `referencias_corpus_textual_p2.bib`. Níveis: [IS] Information Sciences, [Elsevier], [outro], [preprint].

---

## 1. O que o diagnóstico mostrou

| Fonte (V-N6) | Problema medido | Tamanho |
|---|---|---|
| daytradebrasil (0 de 4) | **Notícia em vídeo:** o texto da página é curto e foi extraído inteiro. A "mensagem de JavaScript" é do player do YouTube no quadro sem scripts da V-N6. O lixo vem das linhas de autor, data e categoria e do título de "posts relacionados" | vídeo em 2.206 de 2.882 páginas; linhas de autor/data em 520; "relacionados" em 408 |
| investidor10 (0 de 2) | **Janelas pop-up** (cadastro, vendas) e **menu** dentro do texto; lista de "outras notícias" dentro do artigo | pop-ups em 947 de 977; menu em ~650; 20% do texto vem de fora do artigo (mediana) |
| orionresearch (1 de 2) | **Pop-up e rodapé** em parte das páginas; bloco promocional `orion-hub-link`; **título do SEO** em vez do H1 | pop-up em 60 páginas; bloco em 329; título ≠ H1 em 907 de 967 |
| investnews (0 de 1) | **Anúncio flutuante** e **biografia do autor** dentro do texto | anúncio em 115 de 251; biografia de até ~600 caracteres; título ≠ H1 em 71 |
| capitalizo (1 de 2) | **Blocos repetidos dentro do post** (chamadas, assinatura, link do YouTube), num bloco `col-lg` no fim | 786 de 815 páginas; ~730 caracteres por página (mediana) |

**Molde nas outras fontes:** são linhas de 20 ou mais caracteres que se repetem em 1% ou mais das páginas da fonte, e em pelo menos 5. Elas também aparecem em fontes que passaram na V-N6:
- borainvestir: 89% das páginas;
- forbes: 99%;
- nordinvestimentos: 97%;
- mercadohoje: 94%, com ~575 caracteres por página. É o caso que a F4a marcou;
- monitordomercado: 70%;
- infomoney: 84%, com linhas curtas (~30 caracteres);
- suno: 37%;
- moneytimes: 39%;
- acionista: 20%;
- fundsexplorer, statusinvest e neofeed: 0.

A V-N6 tem de 1 a 5 páginas por fonte e não tem poder para achar esse lixo fonte a fonte.

## 2. O que não muda

- coleta e WARC;
- datas (API > JSON-LD > `article:published_time` > htmldate) e janela;
- trafilatura 2.4.0 com as mesmas opções da v1;
- D2: textos só no WSL;
- critério da V-N6;
- a `cd07b_textos_v1` fica intacta, e a v2 sai em pasta nova.

## 3. Decisões pedidas

### M1 — Regras por site (as 5 fontes com falha, E3b)

- **M1a (recomendada): conteúdo do artigo por seletor, com remoção de blocos conhecidos, e a mesma trafilatura depois** [kushmerick2000wrapper; ferrara2014webextraction; bevendorff2023extraction].
  - O HTML do WARC é recortado no **conteúdo do artigo**, os blocos listados são removidos, e a trafilatura roda sobre o que sobra, com as mesmas opções.
  - Os seletores foram tirados do diagnóstico e ficam fixados agora, antes da nova amostra:

    | Fonte | Conteúdo do artigo | Remover dentro dele |
    |---|---|---|
    | daytradebrasil | `div.entry-content` | — (autor, data, relacionados, barra lateral e título repetido ficam fora do recorte) |
    | investidor10 | `div.news-container` | `aside`, `.modal-default`, `.modal-signup` |
    | orionresearch | `.elementor-widget-theme-post-content` | `.orion-hub-link` |
    | investnews | `article.default-post-template` | `.floating-ad-container`, `.author-description`, `section.related-posts`, `.newsletter-component`, `.share`, `.exclusiva-banner`, `.related-tags` |
    | capitalizo | `.elementor-widget-theme-post-content` | `[class*="col-lg"]` |

  - **Travas:**
    - sem o seletor de conteúdo na página, a extração usa a página inteira, como na v1, e a página é marcada `regra_sem_conteudo`;
    - se a remoção tirar mais da metade do texto do recorte, ela não é aplicada, e a página é marcada `regra_remocao_grande`;
    - a contagem de páginas marcadas por fonte aparece na prévia.
- **M1b:** extrator próprio para as 5 fontes (texto dos `p`, `h2`, `h3` e `li` do recorte), sem trafilatura. Dá mais controle, mas usa um método diferente do das outras 21 fontes.
- **M1c:** mudar as opções da trafilatura para todas as fontes (`favor_precision`). Não ataca os problemas medidos: pop-up e anúncio continuam no corpo da página. Também troca o texto de todas as fontes sem diagnóstico [bevendorff2023extraction].

### M2 — Linhas de molde (repetidas no mesmo site)

A regra: **uma linha do texto extraído com 20 ou mais caracteres, que aparece igual (depois de normalizada) em 1% ou mais das páginas da fonte e em pelo menos 5, é removida.**
- É a medida do diagnóstico, fixada agora.
- A contagem vale por fonte, nas páginas do corpus.
- Ficam registrados, por página, o número de linhas e de caracteres removidos.
- A lista das linhas removidas, com o texto, fica só no WSL, para você conferir.

O fundamento é a detecção de molde por repetição entre páginas do mesmo site [alassi2013template; baryossef2002template; yi2003noise; kohlschutter2010boilerplate].

- **M2a (recomendada): em todas as 26 fontes.**
  - O molde aparece em fontes que passaram na V-N6, e a V-N6 não tem poder para achá-lo fonte a fonte. É o mesmo caso que a F4a já tinha marcado no mercadohoje.
  - Para o sentimento, uma chamada ou um aviso legal repetido em centenas de notícias pesa como texto da notícia.
  - **É uma ampliação da E3b**, que previa regra só onde a V-N6 falhasse. Por isso fica pedida aqui.
- **M2b:** só nas 5 fontes da M1. Fica dentro da E3b, mas o molde das outras 21 fica, com a marca F4a onde houver.
- **M2c:** nenhuma remoção; só a marca.

**Risco da M2a:** remover uma frase legítima que se repete, como uma descrição padrão do IFIX numa fonte pequena. Mitigação:
- a nova V-N6 sorteia páginas com as maiores remoções (M4);
- a lista do que saiu fica no WSL para você conferir.

### M3 — Título

O título extraído hoje é o da trafilatura, que em alguns sites prefere o `og:title` (SEO). Na V-N6, 9 títulos estavam errados, em 7 fontes, o que é só descritivo.

- **M3a (recomendada): título = o H1 da página, quando há exatamente um H1 com texto.** Com zero ou dois ou mais H1, fica o título da trafilatura.
  - Vale para as 26 fontes. A prévia mostra, por fonte, quantos títulos mudam.
  - O título da v1 fica guardado numa coluna própria.
  - Na orionresearch, o H1 único difere do `og:title` em quase todas as páginas (só 58 de 967 são iguais). É o caso que a regra corrige.
- **M3b:** H1 só na orionresearch e no investnews, os sites medidos.
- **M3c:** sem mudança. O título segue só descritivo.

Não achei artigo específico para esta escolha. É uma decisão de desenho: o H1 é a manchete que o leitor vê.

### M4 — Notícias em vídeo e nova V-N6 (V-N6b)

**Vídeo:**
- **M4a (recomendada):**
  - as páginas com vídeo ficam no corpus com o texto que têm;
  - uma coluna nova, `com_video`, marca o vídeo embutido no conteúdo do artigo nas 5 fontes da M1 e na página nas outras;
  - na V-N6b, "completo" passa a ser "todo o texto da página". O vídeo não é texto;
  - as páginas curtas continuam com a marca "curto".
- **M4b:** tirar do corpus as páginas com vídeo e menos de 300 caracteres (71 no daytradebrasil).
- **Fora de escopo:** transcrever os vídeos. Teria custo, erro de reconhecimento de fala e os termos do YouTube.

**V-N6b** (nova semente; mesmo critério: ≥ 0,90 e Wilson inferior ≥ 0,80 na amostra principal):
- **M4a, recomendada:** 95 páginas, cerca de 2 h de conferência:
  - 60 na amostra principal, estratificadas como na F4a;
  - 5 extras para cada fonte da M1 (25). A fonte com menos de 4 de 5 ok volta como decisão;
  - 10 extras entre as páginas com mais texto removido pela M2, uma por fonte, nas fontes com mais remoção;
- **M4b:** só as 60 da amostra principal. Fica sem poder para as regras de cada fonte.

## 4. Implementação, depois do "ok"

Um script novo, `cd07b_limpar_textos.py` 1.0.0, separado do coletor. O coletor 1.2.0 instalado não muda.

1. **Leitura:**
   - lê a `cd07b_textos_v1`, conferida pelo manifesto;
   - lê o WARC com as funções do coletor 1.2.0, conferido pelo sha256.
2. **Extração:** M1 nas 5 fontes; M2, M3 e M4 em todas.
3. **Conferências automáticas** (V-E2; nada é publicado se falharem):
   - **V-E2a:** nas fontes sem regra de site, o texto v2 é exatamente o texto v1 menos as linhas de molde removidas, em 100% das páginas;
   - **V-E2b:** nas 5 fontes, a re-extração sem regra reproduz o texto v1 em 100% das páginas. Isso prova que o ambiente e a trafilatura são os mesmos.
4. **Publicação:**
   - grava em `data/text_corpus/staging/cd07b_textos_v2/`, com manifesto e tabela sem texto, copiada para o espelho;
   - grava a lista do que saiu, com texto, só no WSL.
5. **Prévia antes do SIM:** por fonte, mostra:
   - páginas com regra;
   - marcas `regra_sem_conteudo` e `regra_remocao_grande`;
   - linhas e caracteres de molde removidos;
   - títulos trocados;
   - páginas com vídeo.
6. **`cd07b_vn6.py` 1.1.0:**
   - lê a v2;
   - sorteia a V-N6b com extras;
   - traz a instrução nova sobre vídeo.
7. **Testes:**
   - self-test com páginas sintéticas de cada regra e trava;
   - mutações;
   - ensaio do roteiro;
   - barra única de progresso.

**Tempo:**
- implementação e testes: cerca de 3 h;
- no WSL: a limpeza leva cerca de 20 a 40 min, pela re-extração das ~5.900 páginas das 5 fontes;
- a V-N6b leva cerca de 2 h.

## 5. Referências, por nível

- **Information Sciences:** [alassi2013template]. Detecção de molde entre páginas do mesmo site, para reduzir o ruído antes da mineração.
- **Elsevier:**
  - [ferrara2014webextraction]: extração com regras por site e a manutenção delas quando o site muda; ganho de acurácia com regras escritas por pessoas;
  - [kushmerick2000wrapper]: o extrator por site como prática de base.
- **Outros:**
  - [baryossef2002template]: o molde viola as premissas da mineração de texto, e limpá-lo é papel da coleta;
  - [yi2003noise]: os blocos de ruído de um site têm o mesmo conteúdo e estilo entre páginas, e o conteúdo principal varia;
  - [kohlschutter2010boilerplate], [bevendorff2023extraction], [barbaresi2021trafilatura];
  - [wilson1927], [brown2001interval].
- **Preprints:** nenhum.

## 6. Resumo das decisões

| Código | Decisão | Recomendação |
|---|---|---|
| M1 | Regras nas 5 fontes com falha | M1a: recorte do conteúdo por seletor e remoção de blocos, com a mesma trafilatura e travas |
| M2 | Linhas de molde | M2a: remover em todas as 26 fontes (ampliação da E3b) |
| M3 | Título | M3a: H1 único da página, com reserva para o título da trafilatura |
| M4 | Vídeo e V-N6b | M4a: vídeo fica e é marcado; V-N6b com 60 + 25 + 10 páginas |
