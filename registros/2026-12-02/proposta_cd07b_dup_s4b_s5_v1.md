# Proposta — duplicatas entre sites (S4b) e páginas-casca (S5), versão 1

- **Data:** 02/12/2026, 7h30.
- **Situação:** **aprovada** com "ok S4b e S5" às 6h51 de 02/12, a partir das opções levadas ao usuário às 21h05 de 01/12 (registro P12, seção N8ca). Este documento registra o desenho aprovado, os detalhes de implementação que as opções não fixavam e o fundamento.
- **Origem:** a auditoria cega S2a das duplicatas (01/12, 20h56) não validou nenhum limiar: 0,5–0,7 deu 5 de 20 e ≥ 0,7 deu 14 de 20, contra o critério de 0,90 por faixa. Pela regra pré-registrada, as marcas não foram publicadas.

## 1. O que a S2a mostrou (análise feita depois do resultado, não pré-registrada)

| Tipo de par | "Sim" na S2a |
|---|---|
| sites diferentes | 20 de 21 (0,952; Wilson 0,773 a 0,992) |
| mesmo site | 2 de 39 (0,051; Wilson 0,014 a 0,169) |

- Os 6 "não" da faixa ≥ 0,7 são todos do mesmo site: séries recorrentes (resultados mensais, tabelas diárias, carteiras) e páginas com o mesmo corpo.
- No acionista, 101 páginas curtas formam grupos de texto igual (mediana de 33 shingles, contra 303 no site). O item 16 mostrou 7 relatórios diferentes com o mesmo texto de 27 shingles. A leitura provável, ainda não conferida no texto, é de páginas bloqueadas por cadastro, como o item 020 da V-N6d.

## 2. S4b — marca só entre sites diferentes, com auditoria nova

**Regra:** uma página é quase duplicata se a página anterior mais parecida **de outra fonte** tem Jaccard ≥ limiar. Edições de uma série do mesmo site nunca são marcadas. O resto do método não muda:
- 5-shingles com dígitos trocados por 0;
- MinHash 128, LSH 32 × 4 e Jaccard exato;
- só com o passado;
- escopos separados;
- lote comparar (S3b).

**Por que é preciso uma auditoria nova:** a regra foi escolhida depois de ver os rótulos da S2a. Validá-la nos mesmos 60 pares seria circular, porque a escolha já se ajustou a eles. A validação tem de usar dados novos, não usados na escolha [dwork2015reusable].

**Auditoria cega S4b:**
- 20 pares por faixa (0,3–0,5, só descritiva; 0,5–0,7; ≥ 0,7), do escopo principal, só pares de fontes diferentes;
- o par de cada página é o anterior mais parecido de outra fonte;
- mesmo critério da S2a: precisão ≥ 0,90 em cada faixa a partir do limiar, com "incerto" contando como "não". Vale o limiar 0,5; se a faixa 0,5–0,7 falhar, vale 0,7; se a faixa ≥ 0,7 também falhar, nenhum limiar é validado;
- mesma página cega e mesma definição de "mesma notícia".

**Detalhes de implementação** (as opções não fixavam; comunicados na entrega):
1. **Semente 20261205**, fixada antes do sorteio. Não foi usada antes no projeto.
2. **Independência:** a amostra exclui todo par em que **qualquer uma das duas páginas** apareceu na S2a (120 endereços). Isso é mais estrito que "sem os 60 pares já vistos".
3. **Reprodução:** a tabela de pares não depende da regra. Antes de gravar, o script recalcula a tabela e confere, byte a byte, que ela é idêntica à do cálculo da S2a (mesmo sha256). Se não for, para sem gravar.
4. **Pastas próprias:** `staging/cd07b_dup_calculo_v2`, `staging/cd07b_dup_auditoria_v2` e `registry/cd07b_dup_v2`. Nada da S2a é alterado, e a página baixa outro arquivo (`cd07b_dup_s4b_rotulos.csv`).
5. **Cadeias:** cada marca aponta para uma página de outra fonte. A original é a raiz da cadeia e pode, numa cadeia A ← B ← C, ser do mesmo site da página.

**Limitação que fica:** a republicação dentro do mesmo site (como a mesma notícia em dois endereços do fundsexplorer) não é marcada pela S4b. Na S2a, ela apareceu em 2 dos 39 pares do mesmo site. A S5 confere os grupos de texto igual dentro de um site.

## 3. S5 — páginas-casca, conferidas grupo a grupo

**Detecção (fixada antes de rodar nos dados reais; só as tabelas sem texto do cálculo da S2a):**
- escopo principal;
- pares da **mesma fonte** com Jaccard **sem trocar dígitos** ≥ 0,95, isto é, texto praticamente idêntico, inclusive nos números. Tabelas diárias com outros números ficam de fora;
- grupos = componentes conexos desses pares, com 2 ou mais páginas.

**Detalhe de implementação:** as opções falavam de páginas "curtas e iguais". O script não aplica corte de tamanho: mostra todos os grupos de texto igual e informa o tamanho mediano. A pessoa decide, porque qualquer corte de tamanho seria arbitrário. Pela tabela do espelho, devem aparecer cerca de 68 grupos e 182 páginas: 11 grupos de 3 ou mais páginas do acionista (67 páginas), 1 do fundsexplorer e 56 pares.

**Conferência:** uma tela por grupo, só no WSL. A tela mostra a fonte, o número de páginas, até 12 títulos e o texto da primeira página. A pergunta é "este texto é notícia?":
- **não é notícia (casca):** bloqueio ou cadastro, página de erro, só menu ou molde;
- **é notícia:** mesmo que repetida;
- **incerto.**

**Decisão:** só os grupos "não é notícia" saem do dataset de sentimento. "É notícia" e "incerto" ficam. O resultado vai para `registry/cd07b_casca_v1`, com uma linha por página e a marca `nao_e_noticia`.

**Fundamento:** blocos que se repetem entre páginas do mesmo site são sinal clássico de molde, separado do conteúdo [alassi2013template; kohlschutter2010boilerplate]. Uma página que é só molde não tem notícia para receber sentimento.

## 4. Fundamento da S4b

- **Information Sciences:** nada específico sobre quase duplicatas de notícias entre sites (buscas de 02/12). Para a S5, já na bibliografia: [alassi2013template].
- **Elsevier:** nada novo (buscas de 02/12). Já na bibliografia: [broder2000minwise] (base do MinHash).
- **Outros:**
  - [tetlock2011stale] (Review of Financial Studies): a notícia repetida é informação velha. Mede a "staleness" pela semelhança textual com as notícias anteriores sobre a mesma empresa, e o mercado reage de modo diferente a ela. Contar a mesma notícia várias vezes infla o sinal;
  - [alonso2013duplicate] (AIRS 2013, LNCS): em notícias, as quase duplicatas são sobretudo artigos sindicados, republicados em outros sites com outro título e outro molde;
  - [dwork2015reusable] (Science): uma análise escolhida depois de ver os dados precisa de dados novos para ser validada;
  - já na bibliografia: [theobald2008spotsigs], [rodier2020neardup], [wilson1927] e [brown2001interval].
- **Preprints:** nenhum citado.

**Bibliografia:** 2 entradas novas em `referencias_corpus_textual_p2.bib` ([alonso2013duplicate] e [dwork2015reusable]); [tetlock2011stale] já estava nela. As páginas de [alonso2013duplicate] ficam marcadas "conferir".

## 5. Entrega

`registros/2026-12-02/cd07b_dup_v110/`:
- `cd07b_dup.py` 1.1.0, que traz a opção `--regra entre_fontes`. A regra `todas` dá as mesmas saídas da 1.0.0, conferido;
- `cd07b_casca.py` 1.0.0;
- roteiro `rodar_cd07b_dup.sh` 1.1.0. O `instalar` guarda a 1.0.0 em `archive/`;
- `INSTRUCOES` e `testes/`.
