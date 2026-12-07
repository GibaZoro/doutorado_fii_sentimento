# DIÁRIO TÉCNICO — DOUTORADO_GILBERTO

**Data:** 14/11/2026 (sábado). Registro de encerramento do dia.

**Frente:** dataset de sentimentos, etapas CD05 (seleção, versões e segmentação em frases) e CD06 (padrão-ouro de frases). O dia cobriu:
- a revisão 1.0.1 do CD05, instalada e publicada (`cd05_v1`), com o CD02 republicado;
- a auditoria cega V6–V9 da v1, com a V8 reprovada;
- a proposta CD05 v2 (filtro narrativo), aprovada;
- o diagnóstico da regra A1 e a revisão 2.1.0, com a A1 por cobertura;
- a publicação da `cd05_v2` e a rodada 2 da V8;
- a separação, feita depois da rodagem, entre integridade da segmentação e tipo de conteúdo, e a decisão de levar o tipo de conteúdo para o script 26;
- o protocolo de anotação 26-A, as diretrizes v1 e a proposta do CD06, aprovados;
- a escolha do segundo anotador (colega do projeto) e a discussão sobre IA como anotador;
- o CD06 revisão 1.0.0 (sorteio e página de rotulagem), instalado e publicado (`cd06_v1_amostras`), com as páginas da calibração geradas e a do colega enviada.

**Estado ao fim do dia:**
- `scripts/cd05_selecionar_segmentar_fnet.py`: revisão **2.1.0** instalada (sha 695096c00ccf816140fc5fd1b5b3eb89ad7929a6202e01fa22a0dd3e02b7689d). As versões anteriores estão arquivadas:
  - 1.0.0 em `archive/CD05_R01_20261114/`;
  - 1.0.1 em `archive/CD05_R02_20261114/`.
- **Publicações novas em `data/text_corpus/`:**
  - `registry/cd05_v1` e `registry/cd05_v1_auditoria`;
  - `staging/cd02_v1_1`;
  - `registry/cd05_v2` e `registry/cd05_v2_auditoria`;
  - `registry/cd06_v1_amostras`.
- **A versão de trabalho é a `cd05_v2`.**
- **Scripts novos:** `scripts/cd06_anotacao_frases.py` (revisão 1.0.0, sha f0bce8f360e0aead712e239c8ce90589020015da9b9ab04876f6426dca730dae), `scripts/gerar_html_cd06.py` (eae9ea905560aac809af2fb05cb6499cfbded138e34032d4f966e817ee0e8383) e `scripts/modelo_cd06.html` (faa74ed5db4ae15d5ca340427e6be7b57427a23f4b125309f4645854d727695a).
- **Nenhum script 00–27 foi alterado.** O `.venv_gilberto` não recebeu pacote novo.

## 1. Decisões do usuário nesta data

1. **"Vamos continuar."** Execução do bloco de instalação da revisão 1.0.1, aprovada em 13/11.
2. **Publicação** da `cd05_v1` e da `staging/cd02_v1_1`, com `--write`.
3. **Auditoria V6–V9 da v1** rotulada na página HTML; `avaliar` em prévia e depois com `--write`.
4. **"Aprovo A e instrucao da rodada 2."** Aprovação da proposta CD05 v2, opção A (regras A1–A3), da instrução revisada da pergunta B e de uma amostra nova de 50 para a V8.
5. **"Aprovo"** a A1 por cobertura (revisão 2.1.0), depois do diagnóstico no corpus inteiro.
6. **Instalação da 2.1.0, publicação da `cd05_v2`, rotulagem da rodada 2 e publicação da `cd05_v2_auditoria`.**
7. **Observação do usuário** sobre a rodada 2: as unidades marcadas como NAO_E_FRASE são frases inteiras, mas são itens de tópico, notas de rodapé ou explicações; só uma não forma frase.
8. **"ok"** para registrar a separação entre integridade da segmentação e tipo de conteúdo e para seguir pela opção 2: o tipo de conteúdo vai para o protocolo do script 26.
9. **"Sim"** para preparar a proposta do protocolo de anotação; **"ok"** aprovando a proposta 26-A.
10. **Segundo anotador:** um colega que faz parte do projeto. A IA como segundo anotador foi discutida e não adotada; como terceiro anotador, fora do padrão-ouro, ainda não foi decidido.
11. **Proposta do CD06 aprovada** ao seguir com o colega e pedir o material da rotulagem.
12. **Instalação do CD06 1.0.0, prévia e `--write`** do sorteio; páginas da calibração geradas; página e mensagem enviadas ao colega.
13. **Reunião de calibração:** o usuário perguntou se ela poderia ser dispensada com kappa ≥ 0,60. A recomendação foi mantê-la, porque com 40 frases o IC do kappa é de cerca de ±0,23. Nenhuma regra de dispensa foi registrada, e vale o protocolo aprovado.
14. **Rotulagem da calibração pelo autor:** fica para 15/11.

## 2. CD05 revisão 1.0.1 — instalação e publicação da v1

- **Instalação:** o self-test foi aprovado no projeto (200 documentos reais, 14.829 unidades). O sha do script anterior conferiu (1.0.0, 475106ab…), e a 1.0.1 foi instalada (sha 74153000642405769867561eb98c0cd23cafe9347d76a6b1334d039c3431ced8).
- **Versões:** os 3 casos com várias candidatas que a 1.0.0 errava ligaram certo: 6850 → 6566, 641316 → 636890 e 742317 → 741803. Ao todo, 256 pares foram ligados. Nenhum documento inativo ficou sem sucessor. Só o TRXF11 199944 ficou sem ligação, porque a data de referência mudou.
- **Publicação `cd05_v1`:** 6 arquivos, manifesto conferido.
  - 4.582 documentos: principal 2.720, sensibilidade 1.155, fora do sentimento 660, fora do CD02 47;
  - 1.019.784 unidades, 239.457 narrativas e 78.747 novas.
- **CD02:** publicado em `staging/cd02_v1_1`, com 4.535 ocorrências e 4.398 canônicos.

## 3. Auditoria cega V6–V9 da v1 (`cd05_v1_auditoria`)

| Validação | Resultado | IC 95% (Wilson) | Critério | Situação |
|---|---|---|---|---|
| V6 — padrão entre FIIs avaliativo | 1/40 = 0,025 | 0,004–0,129 | ≤ 0,10 | aprovado |
| V7 — repetido no FII avaliativo | 12/40 = 0,30 | 0,18–0,45 | descritivo | 1 ILEGIVEL |
| V8 — frase inteira | 31/50 = 0,62 | 0,48–0,74 | ≥ 0,90 | **reprovado** |
| V9 — ligação certa | 27/30 = 0,90 | 0,74–0,97 | ≥ 0,90 | aprovado |

- **V9:** 26 MESMO_DOCUMENTO, 1 ARQUIVO_TROCADO e 3 DOCUMENTO_DIFERENTE. Os diferentes são 3921 → 4341 (ABCP11), 125629 → 125706 (CARE11) e 328268 → 329724 (RBRP11).
- **V7:** alguns rótulos AVALIATIVA foram dados a frases de fato ou de texto legal, então a proporção pode estar inflada. Para o 26: rodada de calibração e segundo anotador, com kappa.
- **V8:** os 19 erros são todos NAO_E_FRASE; nenhum é cortada ou grudada.
  - 15 são estruturais: nomes com "S.A.", itens de garantia, cabeçalho, "Fonte:", notas de rodapé, rodapés e rótulo seguido de valor.
  - 4 são frases completas.

## 4. Proposta CD05 v2 — aprovada (opção A)

- **Arquivo:** `registros/2026-11-14/PROPOSTA_CD05_v2_filtro_narrativo_V8.md` (sha 82980836c7394d20df755913d37f5a876b895d100b79e11d059ad64617681a42).
- **Literatura:** nada específico na *Information Sciences* nem em outras revistas da Elsevier. As bases foram Kohlschütter et al. (2010) e Lin (2003); Web2Text e BoilerNet entraram como opção C.
- **Regras:**
  - **A1 `margem_pagina`:** cabeçalho e rodapé corridos;
  - **A2 `curta`:** menos de 7 palavras não é narrativa;
  - **A3:** "S.A.", "Ltda.", "Cia." e "Sec." no fim da unidade não contam como pontuação final.
- **Trava:** se a A2 retirar mais de 5% dos caracteres narrativos de G1/G2, a decisão volta ao usuário.
- **Rodada 2 da V8:** instrução revisada; amostra nova de 50, com semente 20261114 + 8. V6, V7 e V9 são herdadas da v1.

## 5. Implementação da v2 e diagnóstico da A1

- **Revisão 2.0.0** (sha ea5706677262c693dd29db4286e5c799dc347891c00535e4e2c4bbd048a54ab9, em `registros/2026-11-14/cd05_v2/`): self-test aprovado no ambiente do Claude e na VM.
- **Página de rotulagem** com título e nome do CSV próprios:
  - `modelo_cd05.html`, sha 846803359c125b4f1d16eea08a799e9ae471d146dc6d24ea6082e93c24620008;
  - `gerar_html_cd05.py`, sha 251628f33cfaac110eb9f895df5457eefc64a2b1f59a4f06ebcd7de57b2788a4, com `--titulo` e `--arquivo`.
- **Achado na prévia do piloto:** a A1, como aprovada (chave em 3 ou mais páginas), retirava 11% da narrativa. Quase tudo vinha de um relatório de 526 páginas, e do meio da página. Por isso a instalação foi adiada.
- **Diagnóstico somente leitura no corpus inteiro:**
  - `diag_cd05_v2_a1.py` (sha bcdb35e5…): o item 4 falhou por erro do Claude, porque o CSV baixado da página não traz o texto;
  - `diag_cd05_v2_a1_r2.py` (sha 5988eee3db1f1bbf0b5e7fda9c8ff4c95f41813c116af148a095bd2d8d4bde3): saída em `registros/2026-11-14/diag_cd05_v2_a1_r2/`.

| Regra | Narrativas G1/G2 | Caracteres | Documentos com retirada |
|---|---|---|---|
| A1 aprovada | 130.049 | 20,83 milhões | 500 |
| Cobertura (> 40%/70% das páginas) | 132.654 | 21,15 milhões | 154 |
| Lin/dedoc (k = 4 + cobertura) | 133.088 | 21,18 milhões | 126 |

- **Parâmetros:** vêm da implementação pública do método de Lin (2003) na biblioteca dedoc, que é software e não artigo revisado por pares.
- **Rodada 1 da V8:** as três regras deram resultado idêntico.
- **Decisão:** A1 por cobertura, sem posição na página. A posição em unidades não equivale à posição em linhas, e 14 avisos de rodapé ficavam a 4 ou 5 unidades da borda.

## 6. Revisão 2.1.0 — instalação e publicação da `cd05_v2`

- **Script:** sha 695096c0…, em `registros/2026-11-14/cd05_v2_r210/`. Self-test aprovado no Claude, na VM e no projeto (200 documentos). A 1.0.1 conferiu pelo sha e foi arquivada.
- **Prévia e publicação** (`cd05_v2`, 6 arquivos, manifesto conferido):
  - população da V8: 132.654 unidades;
  - A1 retira 7.847 unidades (2,4% dos caracteres da base da v1);
  - A2 retira 27.719 unidades (3,35%, abaixo da trava);
  - mediana de narrativas e novas por documento: G1 com 63 e 16; G2 com 6 e 4;
  - 80 documentos principais ficam sem narrativa, por causa da A2;
  - versões e CD02 iguais aos da v1.
- **Kit da rodada 2:** em `registros/2026-11-14/auditoria_cd05_v2/`. São 50 itens B: 45 Relatórios, 3 Comunicados e 2 Fatos Relevantes. A página foi gerada no WSL. A chave foi copiada para o espelho só depois da rotulagem (sha 879dfd4e…).

## 7. Rodada 2 da V8 (`cd05_v2_auditoria`)

- **CSV rotulado:** sha a880128566c972dcbd7e8b8ee4102c9b8444f9b194c234d93492938cbb9c8705.
- **Resultado:** 41/50 FRASE_INTEIRA = **0,82** (IC de 0,69 a 0,90), **reprovado**. Os 9 erros são 8 NAO_E_FRASE e 1 FRASES_GRUDADAS:
  - notas de rodapé com marcador (18, 35, 46);
  - itens de lista sem verbo (33, 43, 44);
  - itens "Termo: …" ou itens de lista com frase (38, 40, 42).
- **Rótulos não alterados** depois de ver o resultado.
- **Observação do usuário e análise posterior, não pré-registrada:** a pergunta B misturou integridade da segmentação e tipo de conteúdo. Com os rótulos existentes:
  - **segmentação íntegra:** 50/50 = 1,00 na rodada 1 e 49/50 = 0,98 na rodada 2 (IC de 0,90 a 1,00). A única falha é o item 46, uma nota com letras espaçadas;
  - **frase do corpo do texto** (o critério pré-registrado): 0,62 e 0,82.
- **Decisão (opção 2):**
  - a `cd05_v2` é a versão de trabalho;
  - o critério pré-registrado continua reprovado e é relatado assim;
  - o tipo de conteúdo e a subjetividade vão para o protocolo de anotação do 26, com três perguntas separadas: segmentação, tipo de conteúdo e se a unidade é avaliativa;
  - a regra de nota de rodapé não será implementada agora.
- **Falha no desenho da instrução:** a mistura dos dois construtos veio da instrução escrita pelo Claude. Fica registrada como lição para o protocolo do 26.

## 8. Protocolo de anotação 26-A (aprovado)

- **Arquivos** em `registros/2026-11-14/`:
  - `PROPOSTA_26A_protocolo_anotacao_frases.md` (sha b1ddabdb…);
  - `DIRETRIZES_ANOTACAO_26A_v1.md` (sha b98e57c7…), com exemplos inventados;
  - `PROPOSTA_CD06_anotacao_frases.md` (sha 0cca67c3…).
- **Perguntas:** Q1 segmentação, Q2 tipo de conteúdo, Q3 subjetividade, Q4 polaridade para o cotista e Q5 orientação temporal. Q2 a Q5 só valem quando Q1 = OK.
- **Desenho:** calibração com 40 frases e reunião; padrão-ouro de 500 (G1 350, G2 150); 150 delas rotuladas também pelo colega; critério kappa ≥ 0,60 em Q2–Q5.
- **Literatura:** na *Information Sciences*, só Chenlo e Losada (2014). Na discussão sobre IA como anotador, nada na *Information Sciences* nem em outras revistas da Elsevier.

## 9. CD06 revisão 1.0.0 — sorteio e página de rotulagem

- **Conteúdo:** só o estágio `sortear` e a página. `avaliar-calibracao`, `avaliar` e `consolidar` vêm na revisão 1.1.0.
- **Testes:** self-test aprovado no ambiente do Claude (Python 3.13), na VM (Python 3.10) e no projeto. A lógica da página foi testada em Node.js e no Chrome sem interface.
- **Sorteio publicado em `registry/cd06_v1_amostras`** (log em `registros/2026-11-14/cd06_sortear_write_20261114.log`):
  - narrativas G1/G2: 132.654;
  - já rotuladas no CD05: 180 unidades (V6 40, V7 40, V8 50 + 50), com 148 textos distintos;
  - excluídas por texto já rotulado: **7.337 unidades (5,5%)**;
  - população: 125.317.

| Estrato | População | Padrão-ouro | Peso | Reposições | Concordância |
|---|---|---|---|---|---|
| G1-nova | 36.491 | 113 | 322,9 | 0 | 34 |
| G1-repetida | 76.739 | 237 | 323,8 | 25 | 71 |
| G2-nova | 8.112 | 101 | 80,3 | 0 | 30 |
| G2-repetida | 3.975 | 49 | 81,1 | 2 | 15 |

- **Calibração:** 40 frases (G1-nova 15, G1-repetida 20, G2-nova 4, G2-repetida 1); 12.101 unidades excluídas por texto igual ao do padrão-ouro; 1 reposição.
- **Soma dos pesos:** 125.317. Sementes de 20261116 a 20261129.
- **Páginas:** `registros/2026-11-14/cd06_calibracao/rotulagem_calibracao_A.html` e `rotulagem_calibracao_B.html`. A do colega foi enviada pelo WhatsApp com as instruções.
- **Chave** (`cd06_chave.csv`): só no WSL.
- **Achado para decidir:** a exclusão do que o autor já rotulou retirou 7.337 unidades, bem mais que as 180 previstas, porque vários desses 148 textos se repetem muito (avisos e textos padrão). O padrão-ouro não cobre esses 5,5% da população. Opções a avaliar em 15/11: manter e registrar como limitação, ou acrescentar um estrato complementar com esses textos. Nada disso afeta a calibração.

## 10. Registro para o artigo e bibliografia

- **`REGISTRO_METODOLOGICO_ARTIGO.md`:** seções 3.7, 3.8 (protocolo 26-A) e 3.9 (segundo anotador e CD06); desvios 11 a 14; limitações atualizadas.
- **`referencias_corpus_textual.bib`** (sha 6274fe153ab9b9d79b170f21f1ef061066e1ae82c7532ba0f91c3d47ea383e41): **81 entradas**. Novas hoje:
  - CD05 v2: kohlschutter2010boilerplate, lin2003headerfooter, vogels2018web2text, leonhardt2020boilernet, liu2003headerfooter e dedoc_headerfooter (software);
  - protocolo 26-A: chenlo2014subjectivity, wiebe2005annotating, artstein2008agreement, landis1977measurement, sim2005kappa, pustejovsky2012annotation, takala2014goldstandard, montariol2022multitask, li2010fls, carosia2021investment, gilardi2023chatgpt, pangakis2023validation (preprint) e pangakis2025humans;
  - IA como anotador: reiss2023reliability (preprint), baumann2025llmhacking (preprint), aguda2024financial, bojic2025comparing, voutsa2025biased e romero2025opportunities.
- **Onde ficam:** no Projeto do claude.ai, em `registros/2026-11-14/` e em `documentacao/`.

## 11. Incidentes

- O diagnóstico da A1, revisão 1, falhou no item 4 com `KeyError: 'texto'`. Os itens 1 a 3 foram gravados. A revisão 2 do diagnóstico corrigiu.
- Nenhum dado foi alterado sem previsão. Nenhuma publicação foi sobrescrita.

## 12. Próximos passos (15/11)

1. **Autor:** rotular a calibração em `rotulagem_calibracao_A.html`, sem conversar com o colega até os dois terminarem.
2. **Claude:** implementar o CD06 revisão 1.1.0, começando pelo `avaliar-calibracao` (kappa, alfa, matriz de confusão e lista de divergências), com self-test.
3. **Decidir** sobre os 7.337 textos já rotulados fora do padrão-ouro (limitação ou estrato complementar).
4. Receber o CSV do colega; reunião de calibração; diretrizes v2; rodada principal.
5. Depois: escolha do modelo do 26 e revisão do 27; script 25 (letras espaçadas); direitos das notícias com o orientador; P19; P1–P18; cópia de segurança de `data/text_corpus/raw/`; escala para os 346 FIIs.
