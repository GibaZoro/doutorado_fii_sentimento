# Proposta CD05 v2 — filtro de unidades narrativas e rodada 2 da V8

**Data:** 14/11/2026.
**Motivo:** reprovação da V8 na auditoria do `cd05_v1`, publicada em `cd05_v1_auditoria`. A V8 deu 31 de 50 FRASE_INTEIRA, proporção 0,62 (IC 95% de Wilson de 0,48 a 0,74), contra o critério ≥ 0,90.
**Situação:** aguarda aprovação. Nada foi alterado.

## 1. Diagnóstico dos 19 erros

| Rótulo | Unidades |
|---|---|
| FRASE_INTEIRA | 31 |
| NAO_E_FRASE | 19 |
| FRASE_CORTADA | 0 |
| FRASES_GRUDADAS | 0 |

**A segmentação acerta as fronteiras.** O que falha é o filtro que decide o que é narrativo.

**15 erros estruturais** (fragmentos sem frase):
- **Nomes de empresa** terminados em "S.A." ou "Sec.": 81, 84, 127. O ponto da abreviação passa como fim de frase.
- **Itens de lista sem frase,** como "▪ Aval dos sócios;" e "Alienação fiduciária do imóvel;": 87, 100, 103, 120.
- **Cabeçalho do relatório:** "Relatório Mensal de Gestão – Agosto de 2021 (Data-base: 31/08/2021).": 96.
- **Fonte de gráfico** ("Fonte: Cyrela.") e **notas de rodapé** ("¹Ranking de Gestão ANBIMA, março/2022.", "¹Termos e definições no Glossário.", "12 Fundo transferido no dia 06/12/2023."): 97, 102, 107, 114.
- **Rodapé de página** ("Material de Divulgação.", "Fundo integrante do IFIX – …"): 115, 118.
- **Rótulo seguido de valor,** sem verbo ("• Período e foco: ação permanente …"): 128.

**4 frases completas marcadas como NAO_E_FRASE,** provavelmente por serem rodapé ou estarem num quadro: 90, 104, 109, 122.

**Rótulos inconsistentes com a instrução.**
- A instrução dizia "frase (ou item de lista) completa" = FRASE_INTEIRA. Ainda assim, itens de lista sem verbo foram marcados como NAO_E_FRASE.
- Avisos do mesmo tipo receberam rótulos diferentes: "Leia o Regulamento…" ficou como NAO_E_FRASE no item 90, enquanto "Leia previamente…" ficou como FRASE_INTEIRA nos itens 93 e 98.
- **Conclusão:** o critério usado na prática (frase com sentido próprio; item sem frase não conta) é mais útil para sentimento do que o da instrução. Ele passa a ser o critério escrito da rodada 2 (seção 4).
- **O resultado não depende dessa ambiguidade.** Mesmo que as 4 frases completas fossem contadas como inteiras, a V8 daria 35/50 = 0,70: continuaria reprovada.

## 2. Literatura

**Prioridade de busca:**
- *Information Sciences* e outros periódicos da Elsevier: nada específico encontrado, nas buscas de 14/11, para remover cabeçalho e rodapé de PDF ou para filtrar unidades narrativas.
- Referências de outros veículos:
  - **[kohlschutter2010boilerplate]** (WSDM 2010): classifica blocos de texto em conteúdo × *boilerplate*. Mostra que só duas variáveis rasas, número de palavras e densidade de links, bastam para precisão competitiva. Em PDF não há links; fica o número de palavras.
  - **[lin2003headerfooter]** (SPIE, Document Recognition and Retrieval X, 2003): extrai cabeçalho e rodapé comparando as linhas entre páginas do mesmo documento.
  - **[vogels2018web2text; leonhardt2020boilernet]**: tratam a remoção de *boilerplate* como rotulagem de sequência supervisionada (CNN + HMM; LSTM). Exigem dados de treino rotulados. O primeiro é de conferência (ECIR 2018), também em preprint arXiv 1801.02607.

## 3. Opções

| | Regras | Pacote novo | Custo | Na amostra reprovada* |
|---|---|---|---|---|
| **A (recomendada)** | A1 + A2 + A3, abaixo | Não | Perde frases curtas genuínas (< 7 palavras, ex.: "Seguimos otimistas.") | A2 pega 12 dos 15 estruturais. A1 deve pegar cabeçalho e rodapés que se repetem (96, 115, 118 e, talvez, 90 e 109). |
| **B** | A1 + exigência de verbo finito, por etiquetador morfossintático (spaCy `pt_core_news`, treinado no UD Bosque) | Sim, spaCy e modelo (precisa de aprovação do ambiente) | Perde frases nominais genuínas ("Excelente resultado no mês."). Erros do etiquetador em fragmentos de PDF | Pega os 15 estruturais |
| **C** | Classificador supervisionado narrativo × não narrativo, por rotulagem de sequência | Sim | Exige centenas de unidades rotuladas | — |

\* **Aviso:** estimativas feitas na própria amostra reprovada. Por isso são otimistas e não servem de validação.

**Regras da opção A:**
- **A1 — cabeçalho e rodapé corridos** [lin2003headerfooter]: unidade cuja chave aparece em 3 ou mais páginas diferentes do mesmo documento. Marca nova `margem_pagina`, que fica fora da narrativa.
- **A2 — tamanho mínimo** [kohlschutter2010boilerplate]: a unidade narrativa precisa ter pelo menos 7 palavras alfabéticas. Na amostra, a menor FRASE_INTEIRA tinha 8 ("A rentabilidade divulgada não é líquida de impostos.").
- **A3 — ponto de abreviação:** "S.A.", "Ltda.", "Cia." e "Sec." no fim da unidade não contam como pontuação final.

**Sobre a opção C:** fica para o protocolo de anotação do script 26, que já prevê detecção de subjetividade. Lá, um único modelo pode separar "não é frase", "fato" e "avaliação".

## 4. Validação (pré-registro da rodada 2 da V8)

- **Amostra:** 50 unidades narrativas novas de G1/G2, sorteadas na `cd05_v2` com outra semente (20261114 + 8).
- **Critério:** o mesmo, FRASE_INTEIRA ≥ 0,90, sobre todas as unidades.
- **Instrução revisada** (fixada antes do sorteio):
  - **FRASE_INTEIRA:** frase completa, com sentido próprio, do corpo do texto ou de item de lista. Inclui avisos legais escritos como frase.
  - **FRASE_CORTADA** e **FRASES_GRUDADAS:** como antes.
  - **NAO_E_FRASE:** título ou cabeçalho; texto repetido na margem das páginas; nota de rodapé ou fonte; nome solto (empresa, fundo); item de lista sem frase (ex.: "Aval dos sócios;"); rótulo seguido de valor; linha de tabela; número solto.
- **V6, V7 e V9 não são refeitas:**
  - a V9 não muda, porque as famílias de versões são as mesmas;
  - a V6 foi medida numa população que só encolhe com o filtro mais rigoroso. O risco de a proporção avaliativa passar de 0,10 é baixo (1/40 observado). O resultado fica registrado como da v1;
  - a V7 é descritiva.
- **A rodada 1 fica registrada como reprovada.** O artigo relata as duas rodadas.

## 5. O que muda

- **CD05 v2** (revisão 2.0.0), publicado numa pasta nova, `cd05_v2`, com auditoria em `cd05_v2_auditoria`. As pastas `cd05_v1` e `cd05_v1_auditoria` ficam como registro.
- **Novas marcas e regras:**
  - marca `margem_pagina`;
  - regra de tamanho mínimo da narrativa;
  - regra do ponto de abreviação;
  - `narrativa` = não `tabela_numero`, não `titulo`, não `fragmento`, não `margem_pagina` e pelo menos 7 palavras alfabéticas;
  - `nova` como antes.
- **A prévia passa a mostrar o custo de cada regra:**
  - quantas unidades e caracteres narrativos cada uma tira;
  - quantos documentos de G1/G2 ficam sem nenhuma narrativa.
- **Auditoria da v2:** só a pergunta B, com 50 itens novos.
- **CD02:** não muda; recebe os documentos inteiros.

## 6. Riscos

- **A2 elimina frases curtas avaliativas.** A prévia mede a perda. Se passar de 5% dos caracteres narrativos de G1/G2, a decisão volta para o usuário antes do `--write`.
- **A1 em documentos de 1 ou 2 páginas** não tem efeito. Um rodapé numa página só continua passando, e a regra A2 é que pega.
- **Rótulo do usuário:** a rodada 2 depende de aplicar a instrução nova de forma consistente. Opcional: um segundo rotulador numa parte das 50 unidades, para calcular o kappa [cohen1960].
