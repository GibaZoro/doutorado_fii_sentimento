# PROPOSTA CD06 — Script de amostragem, página de rotulagem e avaliação da anotação (implementa a 26-A)

- **Data:** 14/11/2026. **Situação:** para aprovação do usuário. Nada é instalado antes da aprovação.
- **Base:**
  - proposta 26-A, aprovada em 14/11/2026;
  - `DIRETRIZES_ANOTACAO_26A_v1.md`.
- **Script novo:** `scripts/cd06_anotacao_frases.py`, revisão 1.0.0. Não usa pacote novo: só pandas, numpy e a biblioteca padrão.
- **O que ele não faz:** classificar sentimento. Ele só prepara e avalia o padrão-ouro que vai julgar o script 26.

---

## 1. Problema

A 26-A definiu **o que** rotular e **com que critério**. Falta o mecanismo, que precisa ser reprodutível e auditável:
- sortear as frases com sementes fixas e pesos de estrato;
- gerar páginas de rotulagem cegas, uma para cada anotador;
- calcular a concordância (kappa, alfa e intervalos);
- consolidar o padrão-ouro depois da adjudicação.

Tudo isso segue o padrão do CD05: prévia sem `--write`, publicação em pasta nova com manifesto e chave das amostras fora da página.

## 2. Entradas (somente leitura)

- `data/text_corpus/registry/cd05_v2/`: `cd05_frases.parquet` e `cd05_documentos_selecao.parquet`. O script exige o manifesto com `revisao_script = 2.1.0` e confere o sha256 de cada arquivo.
- `cd05_v1/cd05_auditoria_chave.csv` e `cd05_v2/cd05_auditoria_chave.csv`, para excluir as 100 unidades já usadas na V8.
- `cd05_v2_auditoria/`, para conferir que a avaliação da V8 foi publicada.

## 3. Estágios

| Estágio | O que faz | Publica em (com `--write`) |
|---|---|---|
| `sortear` | sorteia a calibração (40), o padrão-ouro (500) e a subamostra de concordância (150, dentro dos 500); gera os kits por anotador | `registry/cd06_v1_amostras/` |
| `avaliar-calibracao` | lê os CSVs rotulados de A e B na calibração; calcula a concordância descritiva e lista as divergências para a reunião | `registry/cd06_v1_calibracao/` |
| `avaliar` | lê o CSV de A (500) e o de B (150); calcula kappa e alfa por pergunta, com IC por bootstrap, e aplica os critérios pré-registrados; lista as divergências para a adjudicação | `registry/cd06_v1_concordancia/` |
| `consolidar` | lê a planilha de adjudicação e monta o padrão-ouro final, com rótulos de A, de B e final, a marca `adjudicado_autor` e os pesos de estrato | `registry/cd06_v1_padrao_ouro/` |

Todos os estágios aceitam `--self-test`. Sem `--write`, só mostram a prévia. Nenhum sobrescreve uma publicação existente.

## 4. Desenho amostral

**População:**
- unidades de `cd05_v2` com `uso = principal` (G1/G2) e `narrativa = True`: 132.654;
- menos as 100 unidades das duas rodadas da V8.

**Estratos:** grupo × novidade.

| Estrato | Definição |
|---|---|
| G1-nova | G1, `nova = True` |
| G1-repetida | G1, `nova = False` |
| G2-nova | G2, `nova = True` |
| G2-repetida | G2, `nova = False` |

**Alocação do padrão-ouro (500):**
- G1 recebe 350 e G2 recebe 150 (30%, sobreamostrado);
- dentro de cada grupo, a divisão entre nova e repetida é proporcional à população;
- peso de cada unidade: `N_estrato / n_estrato`. Os pesos ficam na chave e no padrão-ouro.

**Ordem do sorteio** (sementes fixas, registradas no manifesto):
1. Padrão-ouro: 500, por estrato, com a semente `20261115 + 1`.
2. Subamostra de concordância: 150 dentro dos 500, proporcional aos estratos, com a semente `20261115 + 2`.
3. Calibração: 40 por amostragem simples na população **sem** os 500, com a semente `20261115 + 3`.

**Textos idênticos:** se a mesma chave de texto aparecer duas vezes num conjunto, só a primeira fica e uma reposição é sorteada no mesmo estrato. A substituição fica registrada. Assim, ninguém rotula duas vezes o mesmo texto.

**Ordem de apresentação:** embaralhada por anotador, com sementes próprias. A e B veem os mesmos itens em ordens diferentes.

## 5. Kits e página de rotulagem

**Arquivos gerados:**

| Arquivo | Itens |
|---|---|
| `kit_calibracao_A.csv` | 40 |
| `kit_calibracao_B.csv` | os mesmos 40, em outra ordem |
| `kit_padrao_A.csv` | 500 |
| `kit_concordancia_B.csv` | 150 |
| `cd06_chave.csv` | só no WSL até o fim da rotulagem |

A `cd06_chave.csv` liga cada item à unidade, ao estrato, ao peso e ao conjunto. Ela não vai para o espelho antes de a rotulagem terminar.

**Colunas do kit** (sem nada que revele fundo ou data):
- `item`;
- `texto`;
- `contexto_antes`;
- `contexto_depois`;
- `q1` a `q5`;
- `observacao`.

Ficam de fora id do documento, ticker, data, categoria, tipo e estrato.

**Página:** `modelo_cd06.html`, gerada por `gerar_html_cd06.py`, no mesmo esquema da página do CD05.
- Cinco grupos de botões, com teclas de atalho. Q2 a Q5 ficam desativadas quando Q1 ≠ OK.
- A definição de cada rótulo, tirada das diretrizes, aparece na tela.
- O progresso é salvo no navegador.
- O nome do arquivo baixado identifica o kit e o anotador, por exemplo `cd06_calibracao_B_rotulado.csv`.
- A página não envia nada pela rede.

## 6. Avaliação

**Medidas, por pergunta** (Q1 em todos os itens; Q2–Q5 nos itens em que **os dois** marcaram Q1 = OK):
- concordância observada;
- kappa de Cohen [cohen1960];
- alfa de Krippendorff nominal [artstein2008agreement];
- matriz de confusão A × B;
- IC de 95% por bootstrap de itens, com 2.000 reamostragens e semente fixa.

INCERTO entra como uma categoria a mais no cálculo e também aparece separado.

**Critérios pré-registrados (26-A):**
- Q2, Q3, Q4 e Q5: kappa ≥ 0,60. Se uma pergunta não atingir o critério, o estágio marca `reprovado`, e a correção volta para a aprovação do usuário.
- Q1: descritiva, com expectativa de segmentação íntegra ≥ 0,95.

**Calibração:** as mesmas medidas, mas só descritivas. Não há critério, porque a calibração serve para ajustar as diretrizes.

**Adjudicação:**
- o estágio `avaliar` gera `cd06_divergencias.csv`, com os itens em que A e B discordam e os dois rótulos;
- o autor preenche `rotulo_final` e `motivo`;
- o `consolidar` confere que todas as divergências foram resolvidas antes de publicar.

## 7. Testes (self-test)

**Dados sintéticos:** 4 estratos, unidades com textos repetidos e unidades da V8 a excluir.

**O que o teste confere:**
- tamanhos por estrato e pesos (a soma dos pesos é igual a N);
- calibração sem sobreposição com os 500;
- subamostra de concordância contida nos 500;
- exclusão das unidades da V8;
- reposição de textos repetidos;
- sorteio reprodutível com a mesma semente e diferente com outra;
- a página não contém id, ticker nem data;
- **kappa:**
  - comparado com valores calculados à mão em tabelas conhecidas, com concordância perfeita, nula e parcial;
  - com a armadilha da prevalência alta;
- **alfa de Krippendorff:** comparado com um exemplo calculado à mão;
- bootstrap reprodutível;
- **leitura da planilha:** recusa planilha adulterada (texto ou itens trocados) e aceita CSV salvo pelo Excel (cp1252, `;`);
- bloqueio de Q2–Q5 quando Q1 ≠ OK;
- consolidação recusada se houver divergência sem `rotulo_final`;
- nenhuma sobrescrita.

**Onde roda:** no ambiente do Claude, na VM e no projeto. No projeto, o self-test também lê a `cd05_v2` real, sem gravar nada.

## 8. Riscos

- **Desbalanceamento:** a classe negativa pode ficar com menos de 50 frases. A prévia do `sortear` não mostra rótulos, porque eles ainda não existem; o risco só aparece depois. Se a classe ficar rara demais, a decisão sobre uma amostra suplementar volta ao usuário.
- **Contexto revela o fundo:** o contexto das frases vizinhas pode citar o nome do fundo ou datas. O cegamento é parcial, como a 26-A já registrou.
- **Kappa sensível à prevalência:** com classes muito desbalanceadas, o kappa cai mesmo com alta concordância observada [sim2005kappa]. Por isso, a concordância observada e o alfa também são relatados.
- **Segundo anotador indefinido:** o `sortear` pode rodar antes, mas o `avaliar` precisa do CSV de B.

## 9. Para aprovar

1. Os quatro estágios e as saídas acima.
2. O desenho amostral: estratos, alocação 350/150, sementes e reposição de textos repetidos.
3. As medidas e o bootstrap.
4. A página, com o cegamento descrito.

**Depois da aprovação:** implemento, rodo o self-test no ambiente do Claude e na VM e mando o bloco de instalação, com self-test e prévia do `sortear`, como nos scripts anteriores.
