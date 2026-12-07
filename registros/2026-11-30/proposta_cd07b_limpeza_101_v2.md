# PROPOSTA CD07b — limpeza revisão 1.0.1, versão 2 da proposta (trava de cobertura; molde de série; `cd07b_textos_v3`)

- **Data:** 30/11/2026, 14h50. Substitui a versão 1 (14h00), que não chegou a ser aprovada.
- **Situação:** proposta. Nada foi instalado. Só vale com "aprovado" ou "ok".
- **O que mudou desde a versão 1:** a conferência humana pedida pelo usuário às 14h05:
  - **rodada às cegas** (30 páginas; previsão do Claude pré-registrada às 14h08, sha256 954889be…);
  - **segunda olhada** (8 páginas, com cada linha que saiu marcada pelo motivo). Os resultados estão em `registros/2026-11-30/cd07b_ver_ruins_v100/` e `cd07b_ver_ruins_v110/`, sem texto.
- **Citações:** chaves de `referencias_corpus_textual.bib` e `referencias_corpus_textual_p2.bib`. Níveis: [IS] Information Sciences, [Elsevier], [outro], [preprint].

---

## 1. O que a conferência mostrou

**Rodada às cegas:**
- 17 de 30 iguais à previsão do Claude (0,57; kappa 0,36 [cohen1960]).
- O usuário depois esclareceu que, nos itens 2, 18 e 24, a v1 tinha a notícia. Então o rótulo é C, e não D: o D ("só lixo") estava ambíguo.
- Com isso, ficam 20 de 30 (0,67; kappa 0,53). Os dois números ficam registrados.

**Trava de 80% (versão 1):**
- pega 4 páginas do investidor10, todas com notícia perdida segundo o usuário (3 C e 1 B);
- não pega nenhuma das 13 páginas A.

**Segunda olhada** (cor do motivo de cada linha que saiu):
- **investidor10 (itens 2 e 16):** a notícia perdida estava nas linhas que a trafilatura perdeu no recorte. Isso confirma a causa medida no diagnóstico.
- **investidor10 (item 5):** "não faltou notícia". Na rodada às cegas ele tinha sido marcado C. As linhas que saíram são itens de lista que, segundo o usuário, parecem conteúdo de relatório. A divergência fica registrada.
- **orionresearch (itens 15, 19, 23 e 28; as notas mensais do IRDM11):** nas 4, o texto da notícia que faltou estava nas **linhas de molde**. São linhas iguais em 12 notas do mesmo fundo (720 ou 187 caracteres por página). Na rodada às cegas, 2 das 4 tinham sido marcadas A.
- **daytradebrasil (item 1):** a descrição do vídeo fica fora de `div.entry-content` (resposta das 14h2x). Na segunda olhada nada foi marcado.

**Leitura:**
- a perda do investidor10 é da trafilatura no recorte, e a trava a pega;
- o molde (M2a) também tira **texto que se repete dentro da série de um mesmo fundo**. Isso não é molde do site;
- o daytradebrasil perde a descrição de parte dos vídeos.

## 2. Decisões pedidas

### R1 — Trava de cobertura (investidor10 e as outras 4 fontes com regra)

- **R1a′ (recomendada):** a trava da versão 1, com a cobertura medida **sem as linhas de molde**.
  - As linhas de molde dentro do recorte contavam como "mantidas" e escondiam a perda. No item 5, por exemplo, a cobertura medida era de 80%, e sem o molde é de cerca de 46%.
  - Com cobertura abaixo de 80%, a regra não vale na página: fica o texto da v1 (página inteira), menos o molde, com a marca `regra_cobertura_baixa`.
  - No item 5, isso só traz de volta a lista e linhas de molde. Pela segunda olhada, a notícia não muda.
- **R1a:** a medida da versão 1, com as linhas de molde.
- R1b e R1c, como na versão 1 (`favor_recall` ou texto bruto, só no investidor10).

### R2 — Linhas repetidas dentro da série de um mesmo fundo

- **R2a (recomendada): uma linha repetida não é molde quando todas as páginas do corpus em que ela aparece são do mesmo FII.**
  - "Do mesmo FII" quer dizer: um único código, como `IRDM11`, no endereço ou no título, e o mesmo código em todas essas páginas.
  - Linhas repetidas em páginas de FIIs diferentes, ou em páginas sem código, continuam molde. É o caso dos pop-ups, menus, avisos e chamadas, que aparecem em páginas de muitos fundos.
  - O fundamento é a definição de molde como o que se repete entre as páginas do site, enquanto o conteúdo principal varia [baryossef2002template; yi2003noise; alassi2013template]. Uma linha presa à série de um só fundo é conteúdo das páginas desse fundo, e não molde do site.
  - Frases repetidas dentro de uma série podem pesar várias vezes no sentimento. Isso é tratado depois, na deduplicação de frases do 26, com contagem explícita, e não na extração. A extração preserva o texto da notícia.
  - A prévia mostra, por fonte, as linhas e os caracteres protegidos.
- **R2b:** subir o mínimo do molde de 5 para 20 páginas. É mais simples, mas deixa o molde das fontes pequenas e não olha para o fundo.
- **R2c:** manter a M2a e registrar a perda como limitação. A V-N6b mede, com os 10 extras de molde.

Não achei artigo específico sobre texto repetido dentro de séries do mesmo assunto. É uma decisão de desenho sobre a definição de molde já citada.

### R3 — Descrição de vídeo fora do recorte (daytradebrasil)

- **R3a (recomendada): registrar como limitação.**
  - O caso está entre as 117 páginas curtas que não são modelo (74 com vídeo). Na amostra, foi 1 de 4.
  - A V-N6b mede, com os 5 extras do daytradebrasil.
- **R3b:** no daytradebrasil, quando o recorte tiver menos de 300 caracteres e a v1 tiver mais, fica a v1, menos o molde. Isso traz de volta, nessas páginas, as linhas de autor, data, categoria e "relacionados" que a M1a tirou de propósito.

## 3. Conferência automática nova (V-E2c), como na versão 1

- Em toda página em que a regra ficou, a cobertura sem molde é de 80% ou mais.
- Em nenhuma fonte a trava passa de 1/3 das páginas com regra.
- Com a R2a, também é conferido que toda linha protegida aparece só em páginas de um mesmo FII.

## 4. O que não muda

- M1a (seletores e blocos), M3a, M4a e as travas atuais;
- V-E2a, que passa a usar o molde final, e V-E2b;
- D2;
- critério e tamanho da V-N6b.

A `cd07b_textos_v2` fica guardada. A 1.0.1 lê a `cd07b_textos_v1` e publica a `cd07b_textos_v3`, e a V-N6b sorteia da v3.

## 5. Implementação, depois do "ok"

- `cd07b_limpar_textos.py` 1.0.1:
  - a trava R1a′ e as colunas `regra_cobertura` e `regra_cobertura_baixa`;
  - a proteção R2a, com a coluna `molde_linhas_protegidas` e a lista das linhas protegidas só no WSL;
  - a V-E2c e a saída `cd07b_textos_v3`;
- `cd07b_vn6.py` e o roteiro passam a apontar para a v3;
- testes:
  - self-test com a trava (cobertura com e sem molde) e com uma série sintética de um fundo só;
  - mutações;
  - ensaio do roteiro.
- **Tempo:** cerca de 1h30 aqui. No WSL, cerca de 7 minutos, entre prévia e gravação.

## 6. Referências, por nível

- **Information Sciences:** [alassi2013template].
- **Elsevier:** [ferrara2014webextraction].
- **Outros:** [baryossef2002template], [yi2003noise], [bevendorff2023extraction], [barbaresi2021trafilatura], [cohen1960].
- **Preprints:** nenhum.
