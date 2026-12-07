# Proposta: limpeza 1.0.3 dirigida e V-N6d em duas etapas — v1 (01/12/2026, 18h10)

**Contexto:**
- **V-N6c reprovada às 17h48** (Parte 12, N8bt): 50 de 60 páginas ok no escopo principal (0,833; Wilson de 0,720 a 0,907).
- **As 10 falhas são lixo, de três tipos:**
  1. propaganda do próprio portal no fim da notícia (acionista, orionresearch, clubefiinews, infomoney, capitalizo);
  2. chamadas que os padrões da L1a não pegam ("Mais matérias", "Mais sobre FII?", "clique aqui");
  3. páginas de vídeo do daytradebrasil no escopo principal.
- **Extras:** capitalizo 0 de 5 e daytradebrasil 0 de 5.
- **Escolha do usuário (17h53):** "L-A. Mas com menos páginas para analisar, caso seja possível." É uma escolha de direção, não uma aprovação. Esta proposta detalha a L-A e reduz a conferência.

## P1. Capitalizo e daytradebrasil fora do escopo principal

- **P1a (recomendada):** as 1.067 páginas do escopo principal dessas duas fontes (capitalizo 391, daytradebrasil 676; 2,8% do principal) passam para o escopo `secundario`.
  - Ficam no corpus, com texto e sha256, mas fora do dataset de sentimento, como o subcorpus vídeo (L2a).
  - **Motivo:** nas três rodadas da V-N6, as duas fontes falharam em todas as formas de conferência (V-N6c: 0 de 10 nos extras e 3 de 3 falhas no principal). O conteúdo delas é sobretudo vídeo e propaganda da própria casa.
  - **Custo:** perder 2,8% das páginas do principal. A cobertura por FII dessas páginas é medida e relatada.
- **P1b:** regras próprias para as duas fontes. Não recomendada: seria a terceira tentativa nessas fontes, e o texto é sobretudo vídeo.

## P2. Regras de cauda e chamadas, com critérios fixados antes

**Âncoras.** Estão listadas aqui antes de qualquer contagem e vêm das observações da V-N6c. O texto é comparado normalizado (NFKC, minúsculas, sem acentos).

| Fonte | Âncoras |
|---|---|
| acionista | linha "mais materias"; "clube acionista"; "filtro avancado dos fiis"; "quer saber se ele entra na sua estrategia" |
| orionresearch | "orion research" junto com "carteira recomendada", "portfolios", "confira aqui" ou "clique aqui" no mesmo parágrafo |
| clubefiinews | "o clube fii oferece"; "basta acessar o menu" |
| infomoney | "mba em acoes"; "do infomoney em parceria"; (confere, confira ou assista) até 120 caracteres antes de "liga de fiis" ou "canal do infomoney" |
| nordinvestimentos | "clique (aqui\|abaixo) para (acessar\|ler)" |
| todas (chamada em linha curta, até 80 caracteres) | "mais materias"; "mais sobre … ?"; "confira aqui"; "confira acessando o link abaixo"; "clique aqui e acesse" |

**Corte.**
- Para as âncoras de fonte: do início do parágrafo da âncora até o fim do texto. Se a linha logo antes for um título curto (até 80 caracteres, sem ponto final), o corte começa nela.
- Para as chamadas: só a linha.
- **Trava:** página em que o corte passaria de 35% dos caracteres fica sem corte e marcada.
- As proteções da L1a continuam: aviso legal, cotações e as séries de um único FII nunca são cortados.

**P2a (recomendada): diagnóstico só de leitura antes, com critérios de aceitação de cada âncora fixados aqui.**
- **O diagnóstico** roda no WSL e grava só contagens, sem texto. Para cada âncora, informa:
  - quantas páginas pega, por fonte;
  - a posição do primeiro acerto, em fração do texto;
  - os caracteres que sairiam (mediana e p90);
  - quantas páginas cairiam na trava.
- **Critérios de aceitação** (uma âncora entra na limpeza só se cumprir os dois):
  - (i) pelo menos 90% dos acertos começam nos últimos 40% do texto;
  - (ii) a mediana do que sairia é de no máximo 20% da página.
- Âncora reprovada fica de fora e é relatada. Não há outra rodada de escolha: o diagnóstico só aplica os critérios, sem nova decisão.
- **Conferência de integridade, como na V-E2d:** páginas que não foram tocadas ficam com sha256 igual ao da v4.

**P2b:** aplicar as âncoras sem diagnóstico. Mais rápida, mas sem medir o risco de cortar notícia.

## P3. V-N6d com menos páginas: duas etapas

Em relação à V-N6c (110 páginas: 60 principais, 20 extras e 30 de vídeo):
- **sem extras e sem vídeo:** com a P1a não sobram fontes em decisão, e o vídeo já foi medido;
- **amostra:** 60 páginas novas do escopo principal, sem as páginas das rodadas anteriores, com a mesma alocação por fonte da V-N6c (sem as 2 fontes que saem) e semente nova. Depois, a ordem das 60 é sorteada;
- **mesmo critério:** proporção ≥ 0,90 e Wilson inferior ≥ 0,80, com o mesmo lembrete na página.

**P3a (recomendada): plano de amostragem dupla** [dodge1959sampling; iso28592_2017; nist_handbook_double]:
- **Etapa 1:** você rotula as 30 primeiras.
  - **Aprova** se tiver pelo menos 29 de 30 ok. É a mesma fórmula do critério: 29 de 30 dá 0,967, com Wilson inferior de 0,833.
  - **Reprova** se tiver 6 ou mais falhas, porque aí já não dá para chegar a 55 de 60.
- **Etapa 2,** nos outros casos: você rotula as outras 30, e vale o critério com 60 (pelo menos 55 de 60).

**P3b:** igual, mas a etapa 1 só aprova com 30 de 30.

**P3c:** 60 páginas de uma vez, como antes.

**Chance de aprovar e número médio de páginas, pela proporção verdadeira de páginas ok** (binomial exata):

| Proporção ok | P3c: aprova | P3a: aprova | P3a: páginas | P3b: aprova | P3b: páginas |
|---|---|---|---|---|---|
| 0,80 | 0,012 | 0,020 | 42,5 | 0,013 | 42,8 |
| 0,85 | 0,097 | 0,118 | 49,9 | 0,099 | 51,1 |
| 0,90 | 0,437 | 0,465 | 52,3 | 0,440 | 56,5 |
| 0,95 | 0,921 | 0,927 | 43,3 | 0,922 | 53,5 |
| 0,97 | 0,991 | 0,992 | 36,8 | 0,991 | 48,0 |
| 0,99 | 1,000 | 1,000 | 31,1 | 1,000 | 37,8 |

**Leitura da tabela:**
- A P3a quase não muda o risco de aprovar uma limpeza ruim: com 80% de páginas ok, sobe de 1,2% para 2,0%.
- Em troca, ela reduz o trabalho para cerca de 31 a 43 páginas quando a limpeza funciona, e para cerca de 43 quando falha cedo. A V-N6c tinha 110.
- A P3b protege um pouco mais e economiza menos.

## Implementação, depois do "ok"

1. **Diagnóstico 1.0.0:** só leitura, só contagens.
2. **Limpeza 1.0.3:** script novo, da v4 para a `staging/cd07b_textos_v5`; a v4 não muda. Com V-E2e: integridade, travas, cobertura e linhas protegidas.
3. **`cd07b_vn6.py` 1.3.0:** sorteio da V-N6d e `avaliar` em duas etapas. A página mostra "etapa 1: itens 1 a 30" e só libera os itens 31 a 60 se o `avaliar` mandar continuar.
4. **Roteiro** com `instalar`, `diagnosticar`, `limpar`, `sortear`, `abrir` e `avaliar`.
5. **Testes:** self-tests, mutações, ensaio do roteiro e página no Chromium.
6. **Duplicatas (S):** a entrada passa para a v5, e a trava passa a exigir a V-N6d aprovada. São só essas duas linhas do roteiro.

## Fundamento, por nível

- **Information Sciences:** [alassi2013template], já na bibliografia: detectar e remover o texto de molde de um site melhora as tarefas de mineração seguintes.
- **Elsevier:** nada encontrado nas buscas de 01/12 sobre planos de amostragem dupla em conferência de anotação.
- **Outros:**
  - [kohlschutter2010boilerplate] (WSDM 2010): características simples do texto separam conteúdo de molde em páginas de notícia;
  - já na bibliografia: [baryossef2002template], [yi2003noise], [barbaresi2021trafilatura];
  - amostragem dupla: [dodge1959sampling] (livro de referência) e [iso28592_2017] (norma de planos duplos por atributos com amostra mínima);
  - intervalos: já na bibliografia, [wilson1927] e [brown2001interval].
- **Fonte técnica, sem revisão por pares:** [nist_handbook_double] (NIST/SEMATECH e-Handbook, seção 6.2.4).
- **Preprints:** nenhum citado. O BoilerNet (arXiv 2004.14294) foi visto e não é necessário.

**Bibliografia:** 4 entradas novas em `referencias_corpus_textual_p2.bib` depois da aprovação: Kohlschütter et al. 2010, Dodge e Romig 1959, ISO 28592:2017 e o NIST e-Handbook.

## Para aprovar

Responda **"ok P1a, P2a e P3a"** ou indique outras letras. A S3 das duplicatas (recomendada a S3b) pode ir na mesma resposta.
