# Registro metodológico para o artigo — Parte 11: CD07b, V-N6b e passos seguintes (desde 30/11/2026)

- **Atualizado em:** 01/12/2026, 0h10 (N8bh: V-N6b reprovada, com 47 de 60; todas as falhas são lixo ou "não é notícia"; decisão N1 pedida).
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
