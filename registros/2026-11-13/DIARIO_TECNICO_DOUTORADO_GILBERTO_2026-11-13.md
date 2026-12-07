# DIÁRIO TÉCNICO — DOUTORADO_GILBERTO

**Data:** 13/11/2026 (sexta-feira). Registro de encerramento do dia.

**Frente:** dataset de sentimentos. O dia cobriu:
- a auditoria V5 do OCR, aprovada e publicada;
- o diagnóstico de seleção dentro de D1;
- a proposta CD05, aprovada;
- o registro metodológico e a bibliografia para o artigo;
- a implementação e a instalação do CD05;
- a nova configuração do CD02;
- as prévias do CD05 e do CD02;
- o diagnóstico das ligações de versões.

**Estado:**
- `cd04_v2_auditoria_v5` foi publicada, com a V5 APROVADA.
- `scripts/cd05_selecionar_segmentar_fnet.py` (revisão 1.0.0) foi instalado.
- `config/fontes_textuais.yaml` foi trocado, com a fonte `fnet_cd04_v2` ativa. A versão anterior está arquivada.
- **Nada foi publicado pelo CD05 nem pelo CD02**: só houve prévias.
- **Nenhum script 00–27 foi alterado.** O `.venv_gilberto` não recebeu pacote novo.
- **Dois ajustes no CD05 foram aprovados e ficam para 14/11** (revisão 1.0.1, seção 8).

## 1. Decisões do usuário nesta data

1. **V5 rotulada e avaliada.** O resultado foi publicado com `--write`.
2. **Proposta CD05 aprovada**, com resposta "Ok": as recomendações S1–S4 e as validações V6–V9.
3. **Pedido permanente:** "Guarde todas informações do que esta sendo feito e tambem de referencias para me auxiliar quando for escrever o artigo." O pedido foi registrado na memória do Projeto e virou dois documentos vivos (seção 5).
4. **CD05 revisão 1.0.0 e nova config do CD02 instalados**, com aprovação pela execução do bloco. Antes, o usuário foi informado dos seis refinamentos de implementação (seção 6.2).
5. **Diagnóstico das versões executado** (seção 7).
6. **Ajustes 1 e 2 aprovados** ("Ok, concordo"), para implementar em 14/11 (seção 8).

## 2. Auditoria V5 (OCR) — concluída

- **Rotulagem:** 30 páginas aceitas pelo OCR, rotuladas na página HTML (`registros/2026-11-12/auditoria_cd04_v5/`).
- **Resultado:** 29 de 30 COMPLETO, proporção de 0,967 (IC 95% de Wilson de 0,833 a 0,994). Critério: ≥ 0,80. **APROVADO.**
- **A exceção:** uma página que só tem cabeçalho e número, lida corretamente pelo OCR.
- **Publicação:** `data/text_corpus/registry/cd04_v2_auditoria_v5/`, com `cd04_avaliacao_v5.json` e manifesto.
- **Uso:** o CD05 exige `v5.aprovado = true` antes de rodar.

## 3. Diagnóstico de seleção em D1 (somente leitura)

**Script:** `diag_selecao_d1.py`, sha256 9e0aa16a95117f74996e514f2c9d6b0498ca121e14f7d8501e0c86bfa8a0a1fe.
- Leu a `cd04_v2` e gravou só fora do projeto, em `registros/2026-11-13/diag_selecao_d1/` (`tipos.csv`, `status_versoes.csv`, `documentos.csv`, `amostras.jsonl`). Saída do terminal: `diag_selecao_d1_saida.txt`.
- **Medidas por categoria, tipo e espécie:**
  - repetição de frases entre documentos e no mesmo FII (frases de 40 caracteres ou mais, normalizadas);
  - um indicador exploratório de termos de avaliação da gestão, sem léxico validado;
  - versões e status.

**Por grupo** (documentos que entram no CD02):

| Grupo | Documentos | % dos caracteres | Repetição mediana entre documentos | Repetição mediana no mesmo FII |
|---|---|---|---|---|
| G1 — Relatórios | 1.707 | 57% | 0,67 | 0,82 |
| G2 — Fato Relevante e Comunicado | 1.013 | 9% | 0,26 | 0,51 |
| G3 — Assembleia e Atos | 1.132 | 30% | 0,23 | 0,69 |
| G4 — Aviso, Rentabilidade e Perfil | 660 | 3% | 1,00 | 1,00 |
| G5 — Outras Informações / Outros Documentos | 23 | 1% | 0,46 | 0,62 |

- **Status atual dos documentos D1:** AC 4.170, IC 241, CC 171. Todos continuam visíveis no FNET.
- **Modalidades:** AP (apresentação), RE (reapresentação espontânea) e RC (reapresentação por exigência).
- **Incidente sem efeito:** um comando de consulta de status enviado ao usuário falhou com `KeyError: 'cnpj'`, porque o inventário não tem essa coluna. A primeira tabela já bastava.

## 4. Proposta CD05 — aprovada

**Arquivos:**
- `PROPOSTA_CD05_selecao_corpus_sentimento_v1.md` (sha 77ad795f00d4bebb63f5ee162cd05ddadb7c763abc8206b3d7255064d3b20681);
- `referencias_cd05.bib` (sha 9eb72b8a295f41be617c69d1a5ab1a6eb787791b56a5f406100c1967be0c272f).

**Decisões:**
- **S1 — grupos:** G1 e G2 na análise principal; G3 e G5 como sensibilidade; G4 fora da análise de sentimento.
- **S2 — versões:**
  - cada documento é uma safra, disponível a partir da `dataEntrega`;
  - o status atual não filtra a amostra;
  - famílias de versões contam uma vez em cada data *t*;
  - sensibilidade sem os cancelados.
- **S3 — frases:**
  - segmentação com marcas calculadas só com documentos anteriores;
  - duas variantes: nível e novidade.
- **S4 — CD02:** recebe todos os 4.535 documentos; a seleção fica no CD05; a integração ao painel depende do 27 revisado.

**Validações pré-registradas:**

| Código | Critério |
|---|---|
| V6 | ≤ 0,10 de frases avaliativas entre as "padrão entre FIIs" |
| V7 | Descritiva |
| V8 | ≥ 0,90 de frases inteiras |
| V9 | ≥ 0,90 de ligações certas |

## 5. Registro para o artigo (pedido permanente do usuário)

**Documentos criados:**
- `REGISTRO_METODOLOGICO_ARTIGO.md`: objetivo, pipeline, métodos por etapa, desvios, limitações e recursos de PLN;
- `referencias_corpus_textual.bib`: bibliografia consolidada, com **56 entradas** ao fim do dia. Incluem Broder (1997) e Read et al. (2012), acrescentados na implementação do CD05.

**Onde ficam:**
- no Projeto do claude.ai: `claude/registro_metodologico_artigo.md` e `claude/referencias_corpus_textual.bib`;
- em `$P3`;
- em `documentacao/`, copiados pelo bloco de instalação com `--backup=numbered`.

**Regra:** os dois são atualizados a cada etapa.

## 6. CD05 — implementação e instalação

### 6.1 O script

**Arquivo:** `scripts/cd05_selecionar_segmentar_fnet.py`, revisão 1.0.0, sha256 475106ab7a56c33f4beaf3e0889e35c7294a3b4e7dae357bf9a39480ce824401. Não usa pacote novo.

**Estágios:**
- prévia;
- `--write`, que publica `cd05_v1`;
- `--estagio avaliar --auditoria <csv> [--write]`, que publica `cd05_v1_auditoria`;
- `--self-test`.

**Entradas e gates** (somente leitura):
- `cd04_v2`: documentos, páginas, vínculo documento–FII e manifesto, com o V3 aprovado;
- `cd04_v2_auditoria_v5`, com a V5 aprovada;
- o inventário do CD03, de onde vêm a modalidade e a descrição do status.

Uma categoria ou um tipo sem grupo interrompe a execução.

**Saídas de `cd05_v1`:**
- `cd05_documentos_selecao.parquet`: grupo, uso, motivo, status, modalidade, família, ordem na família, ids substituído e substituto, `valido_ate`, tipo de ligação, semelhança e contagens por documento;
- `cd05_frases.parquet`: id, ordem, página, fonte do texto, tipo da unidade, texto, chave e as marcas `repetida_doc`, `repetida_fii`, `padrao_entre_fiis`, `tabela_numero`, `titulo`, `fragmento`, `narrativa` e `nova`;
- `cd05_resumo_grupos.csv`;
- a auditoria cega: `cd05_auditoria.csv`, `cd05_auditoria_chave.csv` (separado da planilha) e `cd05_auditoria_instrucoes.txt`;
- o manifesto.

**Página de rotulagem:** `modelo_cd05.html` (sha 642b2f8d84b2eb3c8881f6ff72061f4799faed647f8b8e365ffe180f2006460e) e `gerar_html_cd05.py` (sha 2066f6fca2608cd3e54c800f0152745224012a2dcc7155fdaf92feaa94744633). Ficam em `$P3` e em `gerador/` na VM. A página não lê a chave das amostras.

### 6.2 Decisões de implementação não escritas na proposta

O usuário foi informado delas na entrega. Os refinamentos 1 a 3 vieram da inspeção de unidades da amostra do piloto, com 34 documentos.

1. **Marca `fragmento`, fora da narrativa:**
   - unidade com no máximo 1 palavra de 2 ou mais letras;
   - ou que começa em minúscula;
   - ou que não é item nem título e não termina em pontuação.
2. **`titulo`** também para unidades toda em maiúsculas e para itens de lista curtos. As palavras são contadas só as alfabéticas.
3. **Junção de linha longa de prosa** sem pontuação final com a linha seguinte (≥ 50 caracteres, menos de 15% de dígitos, com palavra funcional). Exceção: a seguinte começa com um rótulo do tipo "Xxx:".
4. **`repetida_doc`**: marca descritiva, fora das variantes.
5. **Versões:** semelhança de Broder em 5-shingles de palavras, com limiar de 0,5 quando há mais de uma família candidata.
6. **V7:** sorteada entre as repetidas no FII que não são padrão, para não sobrepor a V6.

**Leitura informal** (não é a V8): na amostra do piloto, a proporção de unidades narrativas que formam frase inteira passou de cerca de 80% para cerca de 90% com os refinamentos 1 a 3.

### 6.3 Testes e instalação

**Self-test** (projeto sintético com 5 FIIs) aprovado em três ambientes:

| Ambiente | Python | pandas |
|---|---|---|
| Ambiente do Claude | 3.13 | 3 |
| VM | 3.10 | 2.3 |
| Projeto | 3.12 | 3, com pyarrow |

- O self-test cobre:
  - segmentação;
  - grupos;
  - versões (ligação única, por semelhança e de semelhança baixa);
  - marcas só com o passado (lotes de mesmo `available_at`);
  - auditoria cega e embaralhada;
  - avaliação aprovada, reprovada, adulterada e no CSV do Excel;
  - os gates de entrada;
  - publicação sem sobrescrita.
- **No projeto,** o self-test também leu os dados reais: 200 documentos, 14.829 unidades.
- **Amostra do piloto, no ambiente do Claude:** 32 documentos segmentados, 17.061 unidades, 2.802 narrativas de G1/G2. A prévia do CD02 com a nova config leu os 32 documentos sem erro.

**Instalação** (registros em `logs/audits/cd05_v1_20261113/`):

| Arquivo | sha256 |
|---|---|
| `scripts/cd05_selecionar_segmentar_fnet.py` | 475106ab7a56c33f4beaf3e0889e35c7294a3b4e7dae357bf9a39480ce824401 |
| `config/fontes_textuais.yaml` (novo, com `fnet_cd04_v2` e `ativo: true`) | 8e6f638b0db2b568f983a33f7de26cfa50fcf5990f3c0740e7e42bfc945cde4d |
| `archive/CD02_CFG_R01_20261113/fontes_textuais.yaml` (anterior, com `fontes: []`) | cb44eafe50a2351fffc2d6857806eacb531c11026b264fd94a8045cf10e1aeb6 |

A proposta e a `referencias_cd05.bib` foram copiadas para `documentacao/`.

### 6.4 Prévia do CD05 (projeto completo, nada publicado)

**Documentos:** 4.582 no total.

| Uso | Documentos |
|---|---|
| Principal (G1 1.707 + G2 1.013) | 2.720 |
| Sensibilidade (G3 1.132 + G5 23) | 1.155 |
| Fora do sentimento (G4) | 660 |
| Fora do CD02 (PRECISA_OCR 37, ESTRUTURADO 6, IDIOMA_EN 4) | 47 |

**Unidades:**
- 1.019.784 no total;
- 239.457 narrativas (23%);
- 78.747 novas;
- mediana de 25 caracteres por unidade (percentil 99: 453).
- 1 documento ficou com as páginas inconsistentes: unidades com página 0.

**Por grupo:**

| Grupo | Narrativas | Novas | Narrativas por documento (mediana) | Novas por documento (mediana) | Repetida no FII | Padrão entre FIIs |
|---|---|---|---|---|---|---|
| G1 | 156.412 | 39.344 | 73 | 17 | 0,86 | 0,23 |
| G2 | 14.884 | 8.795 | 8 | 5 | 0,62 | 0,16 |

As duas últimas colunas são proporções sobre todas as unidades do grupo.

**Versões:**
- 257 reapresentações;
- 254 pares ligados: 247 por chave única e 7 por semelhança;
- 2 com semelhança baixa;
- 1 sem anterior;
- mediana da semelhança nos pares ligados: 0,966;
- 25 pares abaixo de 0,5.

**Populações da auditoria:**

| Validação | População | Sorteados |
|---|---|---|
| V6 | 2.922 | 40 |
| V7 | 120.235 | 40 |
| V8 | 171.296 | 50 |
| V9 | 254 | 30 |

### 6.5 Prévia do CD02 (nada publicado)

- 4.535 ocorrências, todas com `available_at` verificado;
- 4.398 documentos canônicos;
- 137 duplicatas exatas de título e texto;
- campos 25–27 OK.

O aviso de sempre continua: o 27 original não usa a ponte por fonte e data.

## 7. Diagnóstico das ligações de versões (somente leitura)

**Motivo:** os 25 pares com semelhança abaixo de 0,5, todos ligados por chave única.

**Script:** `diag_cd05_versoes.py`, sha256 0e892430c22cec4b669b444db929ea494d763f462097cbb7d8ee93d672529faf. Usa as funções do CD05 instalado. Saída em `registros/2026-11-13/diag_cd05_versoes/` (`reapresentacoes.csv`, `ic_sem_sucessor.csv`) e `diag_cd05_versoes_saida.txt`.

**Achados:**
1. **Os 25 pares de baixa semelhança estão certos.** Em todos, a versão anterior está IC (24) ou CC (1), e a nova é a versão seguinte (n → n+1).
   - Cerca de 20 são o mesmo documento com outra forma:
     - retificação;
     - ata reenviada com o registro do cartório;
     - uma versão por OCR e a outra com texto nativo;
     - documento ampliado ou completado.
   - Cerca de 5 são **arquivo trocado** no primeiro envio:
     - VCRR11, relatório de mai/2026: a versão 1 era o relatório do PATC11;
     - RBFM11, Rentabilidade de 07/2019: a versão 1 eram as demonstrações financeiras;
     - RBFM11, AGE de 2022: a proposta foi enviada no lugar do edital, e o edital foi reenviado;
     - VSHO11, AGO de 2021: a versão 1 eram as demonstrações contábeis;
     - CARE11, AGE de 2018: a versão 1 era uma carta-proposta, e a 2 o material completo.
2. **Casos com mais de uma família candidata** (9 casos): 3 erros, mostrados pelos "IC sem sucessor".

   | Documento | Resultado | Situação real |
   |---|---|---|
   | ABCP11, Relatório Gerencial de 31/10/2016, v2 (6850) | Sem ligação (semelhança 0,003) | A v1 IC (6566) era um informe numérico enviado por engano |
   | HGCR11, AGE de 24/05/2024, "Outros Documentos", v3 (641316) | Sem ligação (0,37) | É a impressão da página web do FAQ. A v2 IC (636890) continuaria valendo |
   | TRXF11, Fato Relevante de 19/09/2024, v2 (742317) | Ligado à v1 CC (741821) | O FNET marcou como inativa (substituída) a outra v1, IC (741803) |

3. **Sem ligação possível:** o relatório de 30/07/2021 do TRXF11, v2 (199944). A data de referência mudou na correção, e nenhuma família tem a mesma chave. Limitação: 1 em 257.
4. **Três pares AC → AC** de mesma versão (2 → 2) e semelhança 1,0: são envios duplicados. A ligação faz contarem uma vez só, o que está correto.

## 8. Ajustes aprovados para 14/11 (CD05 revisão 1.0.1)

1. **V9:**
   - novo rótulo **ARQUIVO_TROCADO**: a versão anterior não corresponde ao tipo ou à data indicados, e a reapresentação corrige o envio. Conta como ligação certa;
   - o painel da V9 passa a mostrar tipo, espécie, data de referência e versões do FNET;
   - o critério continua ≥ 0,90 de ligações certas.
2. **Reapresentação com mais de uma família candidata.** A regra passa a ser, em ordem:
   1. só as famílias cuja última versão é a versão − 1;
   2. se só uma delas está IC no FNET, liga a ela;
   3. senão, semelhança ≥ 0,5, como antes.

   **Fundamento:** usar o controle de versões da fonte primária antes da heurística de texto. Não há artigo específico; a regra segue a linha das safras de dados (Croushore e Stark, 2001).
   **Informação do futuro:** a marca IC é posta pelo FNET no ato da reapresentação, e a ligação só vale a partir da `available_at` da nova.
   **Efeito esperado:** corrige os 3 casos da seção 7 e mantém os outros 6. A prévia vai confirmar.

## 9. Incidentes e correções

1. **`KeyError: 'cnpj'`** no comando de consulta de status. Sem efeito (seção 3).
2. **Self-test, durante o desenvolvimento:**
   - `'ª'.islower()` é verdadeiro no Python, o que quebrava a regra de caixa alta. Corrigido: só contam letras que têm maiúscula e minúscula;
   - regex de marcadores de fonte Symbol corrigida.

   As duas falhas foram resolvidas antes da entrega e não afetam o que foi instalado.
3. **Escrita no Projeto:** a gravação da bibliografia exigiu releitura completa do arquivo. Refeita.

## 10. Observações para as etapas seguintes

- **Para o 25–27:** usar `cd05_documentos_selecao` (grupo, uso, `familia_id`, `valido_ate`) e `cd05_frases` (narrativa e nova) em vez de filtrar por categoria no 27.
- **Para o 27:** cada família conta uma vez em *t*, pela versão com `available_at ≤ t < valido_ate`. Análise de sensibilidade sem os CC (`cancelado_hoje`).
- **Para o 26:** classificar frases narrativas (nível) ou novas (novidade), não o documento inteiro. Isso resolve o corte por `max_length`.
- **Arquivos trocados:** ficam valendo só até a correção (ex.: o VCRR11 com o texto do PATC11 por 1 dia). É o tratamento correto de safra.
- **G1:** 75% das unidades são títulos e rótulos, 34% tabela e número. A parte narrativa é 20% das unidades.

## 11. Pendências e ordem de retomada

1. **14/11 — CD05 revisão 1.0.1**, com os ajustes 1 e 2 da seção 8:
   - self-test;
   - bloco de instalação (arquivar a 1.0.0 em `archive/CD05_R01_20261114/`);
   - nova prévia: conferir as ligações dos 9 casos com várias candidatas.
2. `--write` do CD05 (`cd05_v1`) e do CD02 (`staging/cd02_v1_1`).
3. Copiar `cd05_auditoria.csv` para o espelho, gerar `auditoria_cd05.html` na VM e rotular as 160 linhas (A: 80, B: 50, C: 30).
4. Rodar `--estagio avaliar`: prévia, depois `--write`.
5. Atualizar o registro metodológico e a bibliografia (Projeto, `$P3` e `documentacao/`).
6. Protocolo de anotação e subjetividade, antes do 26; escolha do modelo do 26; revisão do 27.
7. Kappa (opcional); direitos das notícias, para o orientador; P19; P1–P18; cópia de segurança de `data/text_corpus/raw/`.
8. **Escala para os 346 FIIs:** cerca de 30 mil páginas de OCR. Tipos novos do FNET exigirão decisão de grupo (o CD05 para quando encontra um).

## 12. Estado de encerramento

**Confirmado:**
- V5 aprovada e publicada;
- proposta CD05 aprovada;
- CD05 1.0.0 instalado;
- config do CD02 ativada e a anterior arquivada;
- prévias do CD05 e do CD02 coerentes;
- diagnóstico das versões feito;
- ajustes da revisão 1.0.1 aprovados;
- registro metodológico e bibliografia atualizados.

**Não realizado:**
- revisão 1.0.1;
- `--write` do CD05 e do CD02;
- auditoria V6–V9;
- anotação e classificação;
- qualquer alteração nos scripts 00–27.

**Ponto de retomada:** implementar a revisão 1.0.1 do CD05 (seção 8).
