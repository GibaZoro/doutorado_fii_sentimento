# Proposta — revisão do CD06: diretrizes v2, frases de notícia e pacote definitivo para B (versão 1)

- **Data:** 02/12/2026, concluída às 17h52 (as diretrizes v2 foram escritas antes, entre 17h35 e 17h43). N6 e N7 revistas às 18h00, a pedido do usuário (menos itens para B).
- **Situação:** aprovados B1 (18h04) e as diretrizes v2 (18h08, "ok diretrizes v2", com E1a, E2a e E3a). Esperam "ok": N1a, N3a e o restante da revisão 1.1.0.
- **Base:**
  - protocolo 26-A e proposta do CD06 1.0.0 (aprovados em 14/11/2026);
  - registro, Parte 10, seções 3.10 a 3.12 (calibração A × B, reunião e pontos D1 a D6);
  - decisão V2a de 02/12, 07h46 (Parte 12, N8ce): o CD06 sorteia as frases de notícia de todo o escopo principal, depois da S5, sem esperar a coleta das datas;
  - direção do usuário de 30/11: **o próximo envio para B é o definitivo**.
- **Documento que acompanha:** `DIRETRIZES_ANOTACAO_26A_v2.md`, também para "ok".

---

## 1. O que muda

| Parte | Antes (26-A e CD06 1.0.0) | Agora |
|---|---|---|
| Diretrizes | v1, de antes da calibração | v2: regras da reunião, D1 a D6, exemplos reais da calibração e regras para notícias (itens E1 a E3) |
| Q2 | 6 categorias | mais FORA_DO_TEMA (D6), que bloqueia Q3 a Q5 |
| Amostra | 500 frases do FNET (A), com 150 também para B | as mesmas 500 e 150, **mais** frases de notícia (seção 3) |
| Kits | um kit por conjunto | um kit final por anotador, com FNET e notícias misturados |
| Avaliação | kappa por pergunta | kappa por pergunta e por fonte (FNET e notícias), com a regra da FORA_DO_TEMA (N8) |

O sorteio do FNET publicado em 14/11 (`registry/cd06_v1_amostras`) **não muda**: mesmas unidades, estratos, pesos e sementes. Ele foi feito antes de qualquer rotulagem principal. A calibração existe para ajustar as diretrizes, e isso estava previsto na 26-A.

**Conferido nos registros (18h00):** os CSVs de A recebidos até agora são só os da calibração (40 itens, 30/11) e os das auditorias do CD05 e das notícias. O kit de 500 do FNET ainda não foi rotulado.

---

## 2. Diretrizes v2: três pontos para decidir

As regras que vêm da reunião e de D1 a D6 já foram decididas. Faltam três pontos que a calibração não cobriu.

**E1 — avaliação genérica do mercado, sem fato concreto**
- **Situação:** a v1 (Q4, regra 5) mandava marcar "O cenário macroeconômico segue desafiador." como NEGATIVA. A D4 passou o otimismo sem fato concreto para NEUTRA (A 4 e A 6). Manter a v1 deixaria o pessimismo genérico com polaridade e o otimismo genérico sem. Isso puxa o padrão-ouro para o lado negativo.
- **E1a (recomendada):** NEUTRA nas duas direções. A polaridade fica para fatos concretos e para avaliações sobre o próprio fundo (E3).
- **E1b:** manter a regra 5 da v1, com a assimetria declarada como limitação.

**E2 — regras próprias das notícias** (seção 7 e Q4, regras 7 e 8, das diretrizes):
- o autor é o jornalista; opinião de gestor ou analista citado é AVALIATIVA (como já dizia a v1, Q3, regra 3);
- frase com vários fundos: se a direção é a mesma para todos, use essa direção; se as direções são opostas, use MISTA; fundo citado só como referência não conta;
- movimento de preço da cota é fato com direção;
- "Leia também" e chamadas são OUTRO; linha "XPTO11: R$ 0,95" é DEFINICAO.
- **E2a (recomendada):** como acima. É uma decisão por frase, igual à do FNET.
- **E2b:** anotar a polaridade por fundo citado, como no SEntFiN e no FinEntity [sinha2022sentfin; tang2023finentity]. É mais fiel quando há fundos com direções opostas, mas muda a unidade, a página e a avaliação. Não cabe no prazo. Com a E2a, isso fica como limitação: na frase MISTA, a direção de cada fundo se perde.

**E3 — recomendação ou avaliação de terceiro sobre o próprio fundo citado**
- **Situação:** é o conteúdo mais comum das notícias de FII ("corretora recomenda XPTO11"). A D4 tratou intenção e otimismo **da gestão**, mas não a recomendação de terceiro.
- **E3a (recomendada):** recomendação ou avaliação com direção, feita por analista, casa de análise ou agência de rating, sobre o próprio fundo citado → POSITIVA ou NEGATIVA (Q4, regra 6). O otimismo genérico e a intenção da gestão continuam NEUTRA. Fundamento:
  - a pergunta é se a informação tende a melhorar ou piorar o retorno do investidor [malo2014];
  - recomendações de corretoras carregam informação que move preços [womack1996];
  - a v1 já dava direção a mudança de rating.
- **E3b:** toda opinião sem fato concreto é NEUTRA, também a de terceiros. A Q4 fica só com fatos, e a opinião aparece só na Q3.

---

## 3. Frases de notícia

**N1 — base do sorteio**
- **População:** a mesma da coleta das datas: escopo principal da `cd07b_textos_v5`, dentro da janela, com data (37.601 notícias), conferida pelo manifesto.
- **Sem a S5:**
  - **N1a (recomendada):** tirar todas as páginas dos grupos candidatos da S5 (`staging/cd07b_casca_candidatos`; cerca de 182 páginas esperadas, 0,5%), qualquer que seja o rótulo. Não espera a sua conferência da S5, só o `casca_preparar`. As páginas "é notícia" que saem têm texto repetido, que a regra N4 tiraria de qualquer forma.
  - **N1b:** tirar só os grupos "não é notícia". Espera a sua conferência da S5.
- **Datas:** não entram. A marca de evidência de data entra depois como variável (V2a).

**N2 — unidade.** A frase da notícia é obtida pela mesma segmentação do FNET: a função `segmentar_pagina` do CD05 2.1.0 (sha256 `695096c0…`), importada do script instalado e conferida pelo sha.
- Ela é aplicada ao corpo da notícia limpo na v5, sem o título.
- Vale a mesma regra de narrativa do FNET, menos a A1, que depende de páginas de PDF. Ficam de fora tabela de números, título ou rótulo, fragmento e frase com menos de 7 palavras.
- O script 26 terá de usar a mesma função nas notícias. A Q1 mede a qualidade dessa segmentação nas notícias.

**N3 — que frases entram**
- **N3a (recomendada):** só frases narrativas que citam pelo menos um código da lista dos 346 FIIs elegíveis (`cd03_v2`), em maiúsculas e como palavra inteira.
  - **Vantagem:** a frase tem um alvo explícito, e a pergunta "para o cotista de qual fundo?" tem resposta na própria frase. Notícias de FII costumam citar vários fundos, e a ligação frase–fundo pelo código é a forma natural de levar o sentimento ao fundo [sinha2022sentfin].
  - **Consequência:** só as frases com código ficam validadas. O script 26 deve usar, nas notícias, as frases que citam o fundo, ou marcar o uso das demais como não validado.
- **N3b:** todas as frases narrativas da notícia. Representa melhor tudo o que o 26 vai classificar, mas a frase sem código tem alvo implícito. As diretrizes teriam de dizer qual é o fundo da frase, e a página teria de mostrar o fundo da notícia, o que quebra parte do cegamento.

**N4 — uma frase por notícia e textos repetidos**
- **Uma frase por notícia:** sorteada entre as elegíveis daquela notícia, para não concentrar a amostra em poucas notícias longas.
- **Textos repetidos:** a chave de texto é a do CD05 (`chave_frase`: sem marcador, minúsculas, dígitos trocados por 0).
  - Se a chave da frase sorteada já estiver na amostra, ou for igual à de uma frase do FNET já sorteada, sorteia-se outra notícia do mesmo estrato.
  - A troca fica registrada.
  - Isso também cobre a republicação entre sites, sem esperar a S4b.

**N5 — desenho amostral (em dois estágios)**
- **Estratos:** a fonte (portal). Alocação proporcional ao número de notícias elegíveis de cada fonte, pelo método dos maiores restos. Fonte com cota zero fica registrada.
- **Estágio 1:** notícias por amostragem simples dentro do estrato.
- **Estágio 2:** uma frase elegível, uniforme, dentro da notícia.
- **Peso de cada frase:** `(N_h / n_h) × k_i`, em que `k_i` é o número de frases elegíveis da notícia. Com esse peso, as estimativas valem para a população de frases [lohr2022sampling]. `N_h`, `n_h` e `k_i` ficam na chave.
- **Subamostra de B:** sorteada dentro das notícias de A, proporcional aos estratos, como no FNET.
- **Sementes:** `20261202 + 1` (notícias de A), `+ 2` (subamostra de B) e `+ 3` e `+ 4` (ordem dos kits de A e de B), registradas no manifesto.

**N6 — tamanho** (revisto às 18h00, a pedido do usuário às 17h59: menos itens para B, por causa do prazo; a parte de A pode crescer)
- **Notícias para A: 250.** O tamanho do padrão-ouro de notícias depende só de A.
- **Subamostra de B:**

| Opção | B: FNET | B: notícias | Total de B | Kappa |
|---|---|---|---|---|
| **B1 (recomendada)** | 150 (pré-registrado, sem mudança) | 50 | 200 | FNET com o critério pré-registrado; notícias e conjunto das 200 descritivos |
| B2 | 100 (desvio do pré-registro) | 50 | 150 | FNET com o critério em 100 itens, como desvio declarado; notícias descritivo |
| B3 | 150 | 100 | 250 | como na primeira versão desta proposta, com critério também nas notícias (N7a) |

- **Precisão do kappa:** cenário kappa = 0,70 com concordância ao acaso de 0,5, aproximação de grande amostra; o IC relatado será o do bootstrap [sim2005kappa]. A semiamplitude do IC de 95% fica em cerca de:
  - ±0,20 com 50 itens;
  - ±0,14 com 100;
  - ±0,11 com 150;
  - ±0,10 com 200.
- **Por que B1:**
  - mantém o critério pré-registrado do FNET intacto;
  - tira 50 itens de B;
  - 50 notícias dão uma estimativa grosseira, mas real, da concordância nas notícias;
  - a medida conjunta das 200 tem boa precisão, porque as diretrizes são as mesmas nas duas fontes.
- **B2** tira mais 50 itens de B, mas reduz a amostra pré-registrada do FNET.
- **Segurança, nas três opções:** a página de B traz os itens em ordem sorteada e salva o progresso. Se B não terminar tudo, o que ele fez continua sendo uma subamostra aleatória. O critério seria aplicado com menos itens, como desvio declarado.

**N7 — critério de concordância nas notícias**
- **FNET:** kappa ≥ 0,60 em Q2 a Q5, pré-registrado na 26-A. Não muda. Na B2 é aplicado em 100 itens.
- **Notícias:**
  - **com B1 ou B2:** só descritivo (N7b), porque 50 itens não sustentam um critério;
  - **com B3:** o mesmo critério, aplicado em separado (N7a), fixado antes de qualquer rotulagem de notícia e declarado na tabela de desvios como emenda ao pré-registro [willroth2024bestlaid; lakens2024deviate].
- **Em todos os casos:**
  - também são relatados a concordância observada, o alfa, a prevalência de cada categoria [feinstein1990paradoxes; sim2005kappa] e o kappa conjunto das duas fontes;
  - se uma pergunta reprovar no FNET, a correção volta para a sua aprovação, como na 26-A.

**N8 — FORA_DO_TEMA na concordância**
- **Q2:** FORA_DO_TEMA é uma categoria a mais. Entram os itens em que os dois marcaram Q1 = OK.
- **Q3 a Q5:** entram os itens com Q1 = OK nos dois **e sem FORA_DO_TEMA em nenhum dos dois**.
  - Essa regra não é uma escolha: se um anotador marca FORA_DO_TEMA, ele não responde Q3 a Q5, e não há par para comparar.
  - É a mesma lógica da Q1, que já tirava da conta os itens em que um dos dois não marcou OK.
  - Quantos itens saem por anotador fica relatado. Uma assimetria grande aparece ali.
- **Padrão-ouro:** a frase com FORA_DO_TEMA final, depois da adjudicação, fica fora do padrão-ouro de sentimento e é contada.

---

## 4. Pacote definitivo para B

| Item | Conteúdo | Por onde vai |
|---|---|---|
| Diretrizes v2 | documento com exemplos da calibração (FNET público) e exemplos de notícia **inventados** | espelho e para B |
| Página `rotulagem_final_B.html` | FNET + notícias conforme a N6 (B1: 150 + 50), misturados em ordem sorteada | gerada no WSL e enviada direto para B (D2: texto de notícia não passa pelo espelho) |
| CSV baixado | `cd06_final_B_rotulado.csv` | volta para o WSL; não vai para o espelho, porque a observação pode conter trecho de notícia |

**Na página** (`modelo_cd06_v2.html`):
- as definições da v2 na tela;
- o botão FORA_DO_TEMA na Q2, que desativa Q3 a Q5;
- Q2 a Q5 desativadas quando Q1 ≠ OK;
- o progresso salvo no navegador;
- nada enviado pela rede;
- fonte, portal, título, data e endereço não aparecem;
- o contexto é a frase anterior e a seguinte do mesmo texto. O cegamento é parcial, como no FNET: o contexto pode citar o portal.

**Seu kit (A):** `rotulagem_final_A.html`, com 500 do FNET + 250 de notícias, misturados. **Mudado em 02/12, 18h05, pelo prazo:** o kit de A foi dividido. A página dos 500 do FNET com as diretrizes v2 foi entregue às 18h10 (`cd06_pagina_v2_v100`), e as 250 notícias vêm depois, com a 1.1.0 (registro, Parte 10, seção 3.14).

**Por que misturar FNET e notícias num kit só:** a fadiga e a mudança de critério ao longo das sessões atingem as duas fontes por igual, e a comparação entre fontes não fica confundida com a ordem de rotulagem.

**Chave:** `cd06_chave_v2.csv`, só no WSL até o fim da rotulagem (com texto de notícia, fica só no WSL sempre). O espelho recebe só tabelas sem texto: contagens por estrato, trocas da N4, sementes e sha256.

---

## 5. CD06 revisão 1.1.0

| Estágio | Novo? | O que faz | Publica em (com `--write`) |
|---|---|---|---|
| `sortear-noticias` | novo | N1 a N5: população, segmentação, elegibilidade, sorteio, pesos e trocas | `registry/cd06_v2_noticias/` (com texto, só no WSL) + resumo sem texto |
| `montar-kits` | novo | junta os itens do FNET (`cd06_v1_amostras`) e das notícias; gera os kits finais de A e de B, as páginas v2 e a chave v2 | `registry/cd06_v2_kits/` |
| `avaliar` | revisto | concordância por pergunta e por fonte, com a regra N8, IC por bootstrap (2.000 reamostragens dentro de cada fonte) e critérios N7; divergências para a adjudicação | `registry/cd06_v2_concordancia/` |
| `consolidar` | revisto | padrão-ouro final, com fonte, pesos do FNET e das notícias, `adjudicado_autor` e FORA_DO_TEMA | `registry/cd06_v2_padrao_ouro/` |
| `avaliar-calibracao` | opcional | refaz, em script, a análise descritiva da seção 3.10, para reprodutibilidade | `registry/cd06_v1_calibracao/` |

**Regras de sempre:**
- prévia sem `--write`;
- pasta nova com manifesto;
- nada sobrescrito;
- self-test com dados sintéticos;
- mutações;
- roteiro com barra de progresso;
- a 1.0.0 guardada em `archive/`;
- nenhum pacote novo (pandas, numpy e biblioteca padrão).

**Testes novos:**
- a população confere com o manifesto da v5;
- as páginas da S5 saem;
- a segmentação é idêntica à do CD05 nas mesmas entradas;
- a regex de código não pega códigos fora da lista nem códigos dentro de palavras;
- uma frase por notícia;
- trocas da N4 (texto repetido e colisão com o FNET);
- os pesos somam o número de frases elegíveis;
- a subamostra de B fica dentro das notícias de A;
- reprodutibilidade das sementes;
- a página não mostra fonte, título, data nem endereço;
- FORA_DO_TEMA bloqueia Q3 a Q5;
- a regra N8 é verificada com contas feitas à mão;
- o kappa e o alfa são comparados com valores conhecidos;
- a planilha adulterada é recusada.

**Ordem de entrega:** primeiro `sortear-noticias` e `montar-kits`, que são o que falta para enviar o pacote a B; depois `avaliar` e `consolidar`, enquanto vocês rotulam.

**Depende de:**
- "ok" nesta proposta e nas diretrizes v2;
- o `casca_preparar` da S5 (com N1a).

**Não depende de:** datas, rótulos da S4b nem rótulos da S5 (com N1a).

---

## 6. Literatura (por prioridade)

- **Information Sciences:** nada específico sobre protocolo de anotação de frases de notícias financeiras por fundo ou por entidade (buscas de 02/12). Como no registro de 14/11, também não há protocolo para documentos financeiros.
- **Outras da Elsevier:**
  - Feinstein e Cicchetti (1990), *Journal of Clinical Epidemiology*: o paradoxo do kappa com prevalência desequilibrada. É o motivo para relatar também a concordância observada e a prevalência [feinstein1990paradoxes].
- **Outras:**
  - Malo et al. (2014): anotação na perspectiva do investidor [malo2014];
  - Sinha et al. (2022), SEntFiN: manchetes com várias entidades e sentimentos opostos; anotação por entidade [sinha2022sentfin];
  - Tang et al. (2023), FinEntity: sentimento por entidade em notícias financeiras, EMNLP 2023 [tang2023finentity];
  - Balahur et al. (2010): em citações de notícias, anotar só a opinião sobre o alvo, separada das boas e más notícias relatadas, aumentou a concordância [balahur2010news]. Aqui a perspectiva do cotista conta os fatos com direção, como em Malo et al.; a separação entre opinião e fato fica na Q3;
  - Womack (1996): recomendações de corretoras têm valor informacional para o preço (E3a) [womack1996];
  - Lohr (2022): amostragem em dois estágios e pesos [lohr2022sampling];
  - Sim e Wright (2005): tamanho da amostra e precisão do kappa [sim2005kappa];
  - Willroth e Atherton (2024) e Lakens (2024): como relatar desvios e emendas ao pré-registro [willroth2024bestlaid; lakens2024deviate].

As novas entradas vão para `referencias_corpus_textual.bib` (Parte 1, FNET e anotação). O FinEntity tem páginas e DOI marcados "conferir".

---

## 7. Para aprovar

1. Diretrizes v2 (documento à parte), com **E1**, **E2** e **E3**.
2. **N1** (base), **N3** (que frases entram), **N6** (subamostra de B: B1, B2 ou B3) e, por consequência, **N7**.
3. O restante como descrito: N2, N4, N5, N8, o pacote para B e a revisão 1.1.0.

Recomendadas: E1a, E2a, E3a, N1a, N3a e B1 (com N7b).
