# Registro metodológico para o artigo — corpus textual de FIIs (doutorado)

- **Atualizado em:** 14/11/2026, fim do dia (CD05 v2 publicada; protocolo de anotação 26-A aprovado; segundo anotador definido; CD06 revisão 1.0.0 instalada e sorteio publicado; calibração em andamento)
- **Como usar:** este registro é vivo e é atualizado a cada etapa. Os números e hashes definitivos estão nos manifestos de cada publicação e nos diários técnicos.
- **Bibliografia:** `referencias_corpus_textual.bib`. Cada chave citada aqui no formato `[chave]` está lá.

---

## 1. Objetivo e desenho geral

- **Objetivo:** construir um dataset de sentimento textual auditável para Fundos de Investimento Imobiliário (FIIs) brasileiros. O dataset será integrado ao painel semanal de previsão do núcleo do mestrado (scripts 00–23).
- **Universo:** 346 FIIs elegíveis (U0_26_13), entre 2010 e 2026.
- **Piloto:** 20 FIIs (amostra PF00 v2), somente FNET.
- **Princípios mantidos em todas as etapas:**
  - somente fontes auditáveis;
  - todo original preservado, com sha256;
  - publicações em pastas novas, sem sobrescrita, com manifesto;
  - critérios de validação fixados antes de ver os resultados;
  - nenhuma informação do futuro: `available_at` comprovado e lag mínimo de 1 semana na integração;
  - ausência de documento não conta como sentimento neutro.
- **Governança:** cada mudança de método passa por proposta com opções embasadas em artigos, nesta prioridade:
  1. *Information Sciences*;
  2. outros periódicos da Elsevier;
  3. outros periódicos.

  A aprovação do usuário vem antes da implementação, e o self-test é condição para instalar qualquer script.

## 2. Pipeline

| Etapa | Função | Situação (14/11/2026) | Publicação |
|---|---|---|---|
| CD01 | Cadastro de identidades dos FIIs (ticker, ISIN, CNPJ) | Concluída (09/11) | `cd01_v1` |
| CD02 v1.1 | Ingestão textual canônica (candidata ao 24) | Publicada com a fonte `fnet_cd04_v2` (14/11) | `staging/cd02_v1_1` |
| CD03 v1.3 | Coletor FNET (inventário e originais) | Concluída (11/11) | `cd03_v1` |
| CD04 v1 | Extração do texto nativo dos PDFs | Concluída (12/11) | `cd04_v1`, `cd04_v1_auditoria_r2` |
| CD04 v2 | OCR das páginas sem texto | Concluída (12–13/11) | `cd04_v2`, `cd04_v2_auditoria_v5` |
| CD05 | Seleção para sentimento, versões e segmentação em frases | v1 e v2 (revisão 2.1.0) publicadas e auditadas (14/11). V8 reprovada no critério pré-registrado (0,62 e 0,82); segmentação íntegra (1,00 e 0,98). A v2 é a versão de trabalho | `cd05_v1`, `cd05_v1_auditoria`, `cd05_v2`, `cd05_v2_auditoria` |
| CD06 | Amostragem, rotulagem e avaliação do padrão-ouro (protocolo 26-A) | Protocolo e proposta aprovados (14/11); segundo anotador: colega do projeto; revisão 1.0.0 instalada; sorteio publicado (população de 125.317; 500 / 150 / 40); calibração em andamento | `cd06_v1_amostras` |
| 25–27 | Vínculo, classificação de sentimento, integração ao painel | Pendentes; o 27 precisa de revisão | — |

## 3. Métodos por etapa (base para a seção de Métodos)

### 3.1 Identidade dos fundos (CD01; CD03)

- O CD01 cadastrou 346 FIIs, dos quais 329 têm ISIN validado em proventos.
- Os CNPJs dos 20 FIIs do piloto foram obtidos pelos informes mensais da CVM.
- **Achado metodológico:** o `Codigo_ISIN` do informe mensal da CVM não é confiável sozinho. Outro fundo pode declarar o ISIN de um FII listado. Isso aconteceu em dois casos:
  - KISU11 × 65.923.811/0001-00 (Riviera Residencial);
  - TRXF11 × 63.134.454/0001-75 (Liquidez Projetos GD).
- O CD03 v1.3 detecta a sobreposição de ISIN entre CNPJs e bloqueia a publicação até haver uma decisão registrada (`config/cd03_decisoes_identidade.csv`). Os dois casos foram excluídos.

### 3.2 Coleta no FNET (CD03)

- **Fonte:** Fundos.Net (B3/CVM). Desde jun/2016, os documentos de FII são enviados exclusivamente pelo Fundos.Net (Ofício-Circular CVM/SIN 4/2016) [cvm2016oficio].
- **Categorias com original baixado (D1):**
  - Relatórios;
  - Fato Relevante;
  - Comunicado ao Mercado;
  - Aviso aos Cotistas;
  - Assembleia;
  - Atos de Deliberação do Administrador;
  - Outras Informações.

  Todas as versões e todos os status foram baixados.
- **Regra temporal:**
  - `available_at` = `dataEntrega` do FNET, lida em America/Sao_Paulo e convertida para UTC;
  - quando o horário é ambíguo ou inexistente, vale o UTC mais tardio;
  - `dataReferencia` nunca indica disponibilidade.
- **Ritmo da coleta:** uma conexão por vez, pausa de 0,5 s, até 6 tentativas e User-Agent acadêmico.
- **Resultados:**
  - 21 CNPJs atribuídos;
  - 9.973 documentos no inventário, dos quais 4.582 em D1;
  - 4.604 originais (3,39 GB), sendo 4.598 PDF e 6 XML;
  - 0 falhas de download na versão final;
  - nenhum documento anterior a jun/2016, então a série textual do FNET começa em jun/2016.

### 3.3 Extração do texto nativo (CD04 v1)

**Fundamento da extração:**
- comparativos de ferramentas de extração de PDF [bast2017benchmark; meuschke2023benchmark; adhikari2025pdfparsing — preprint];
- PDFs "brilhantes" de relatórios [elhaj2020glossy];
- detecção de "lixo" textual [taghva2001garbage; kulp2007garbage].

**Diagnóstico prévio, somente leitura, dos 4.576 PDFs:**
- 4.356 com texto (95,1%);
- 120 sem texto, escaneados;
- 41 mistos;
- 59 com texto suspeito.

Num teste com 33 PDFs, o pdfium teve qualidade equivalente ao pypdf e ao pdftotext e foi o mais rápido. Nenhum extrator recuperou a codificação quebrada.

**E1 — extração:** texto por página com o pdfium.

**E2 — qualidade por página**, por regras transparentes:
- VAZIA: menos de 20 caracteres, com imagem;
- EM_BRANCO: menos de 20 caracteres, sem imagem;
- CODIFICACAO_SUSPEITA: mais de 5% de caracteres estranhos, ou menos de 30% de letras e menos de 30% de dígitos;
- TABELA: pelo menos 30% de dígitos e menos de 10% de palavras funcionais do português;
- IDIOMA_EN: palavras funcionais do inglês mais frequentes que as do português e em pelo menos 8%;
- OK: os demais casos.

**Classes de documento:** OK, PARCIAL, PRECISA_OCR (pelo menos 50% de páginas ruins), VAZIO, ESTRUTURADO, ERRO e SEM_ORIGINAL.

**E4 — entrega ao CD02:**
- contrato de colunas;
- `available_at` com evidência por linha;
- `artifact_path` vazio;
- vínculo documento–FII em tabela própria.

**Validações:**
- **V1 — concordância entre extratores.** F1 de palavras entre pdfium e pypdf em todas as 37.686 páginas. Mediana de 1,0; 917 páginas abaixo de 0,90.
- **V2 — auditoria manual de 60 páginas** (30 sorteadas e 30 de baixa concordância), com intervalo de Wilson [wilson1927; brown2001interval].
  - Rodada 1: **invalidada** por instrução ambígua. Fica registrada; resultado não usado.
  - Rodada 2: 26 de 30 sorteadas COMPLETO, 0,867 (IC 95% de 0,703 a 0,947).
- **V4 — marcas de qualidade.** Revocação de 0,917 (critério ≥ 0,90) e precisão de 0,759. Os limiares foram mantidos, sem ajuste depois dos resultados.

**Resultado:**
- documentos: 4.181 OK, 241 PARCIAL, 154 PRECISA_OCR e 6 ESTRUTURADO;
- 1.628 páginas encaminhadas para OCR;
- 4.418 documentos entram no CD02.

### 3.4 OCR (CD04 v2)

**Motor:** Tesseract 5.3.4, modelo `por` (sha256 c4932b93…7deb), via subprocesso [smith2007tesseract]. A página é renderizada a 300 dpi em cinza, com a binarização interna do Tesseract. A binarização adaptativa (Sauvola) ficou reservada [sauvola2000binarization; kaur2020modifiedsauvola].

**Aceitação:** a página é aceita se as regras E2 derem OK ou TABELA e se a confiança média das palavras for pelo menos o limiar calibrado no V3. Caso contrário, fica OCR_REJEITADO, com o texto guardado. A confiança como critério de rejeição segue [navarrocerdan2015rejection].

**V3 — exatidão do OCR:**
- 50 páginas com texto nativo bom foram renderizadas e lidas pelo OCR, com o texto nativo como referência.
- **Métrica:** CER independente da ordem de leitura, por pareamento de palavras, mais o F1 de palavras. É conservadora: pode superestimar o erro, nunca subestimar.
- **Desvio da proposta:** a FCA [clausner2020flexible] foi substituída por essa métrica, por ser inviável em Python puro.
- **Degradações sintéticas fixas**, para calibrar o limiar [hamdi2019nerocr; hegghammer2022ocr]:
  - baixa resolução (100 dpi);
  - desfoque (2 px);
  - sal e pimenta (3%);
  - combinação (150 dpi, desfoque, ruído, sal e pimenta e JPEG 40).
- **Critério:** CER mediana ≤ 2% na condição limpa.
- **Limiar de confiança:** o que maximiza o J de Youden [youden1950index; fluss2005youden], com leitura "aceitável" = CER ≤ 10% (abaixo de 90% de acurácia, o OCR é "ruim" [holley2009ocr]).
  - **Escolha feita depois de um piloto:** com CER ≤ 2%, o limiar foi 94 e só 9 de 285 páginas foram aceitas, inclusive com rejeição de páginas legíveis. Com CER ≤ 10%, o limiar foi 83 e 68 de 285 foram aceitas.
- **Resultado:**
  - V3 APROVADO, com CER mediana limpa de 1,36%;
  - limiar de 87: sensibilidade 0,80, especificidade 0,76, J de 0,558;
  - Spearman entre confiança e CER: −0,79;
  - resultado idêntico em três execuções, com 4 e com 12 processos.
- **Diagnóstico das 10 páginas limpas com CER acima de 10%:**
  - 6 têm títulos com letras separadas no texto nativo ("P E R G U N T A S"). É defeito da referência, não do OCR;
  - 3 têm gráficos;
  - 1 tem um carimbo DocuSign.

  Sem as 6 páginas de letras separadas, o limiar continua 87.

**Execução:**

| Resultado | Páginas |
|---|---|
| Aceitas | 836 |
| Rejeitadas por confiança | 609 |
| Rejeitadas por não terem texto | 180 |
| Rejeitadas por estarem em inglês | 3 |
| Erros | 0 |

- Documentos PRECISA_OCR: de 154 para 37.
- Entrada no CD02: de 4.418 para 4.535 documentos, dos quais 164 com texto de OCR. Eles ficam marcados com `+ocr` e `com_ocr` para a análise de sensibilidade.
- O texto de OCR soma 1,72 milhão de caracteres (2,7% do total).
- Das rejeições, 205 vêm de um único documento escaneado a cerca de 52 dpi em preto e branco puro. Testes com desfoque, binarização de Sauvola e 600 dpi não o recuperaram.

**V5 — auditoria manual de 30 páginas aceitas:** 29 de 30 COMPLETO, 0,967 (IC 95% de 0,833 a 0,994). Critério: ≥ 0,80. A única exceção era uma página só com cabeçalho e número, lida corretamente pelo OCR.

**Literatura de impacto do erro de OCR em PLN:**
- [vanstrien2020ocr; hamdi2023ocrner; nguyen2021postocr; taghva1996ocrranking; ghosh2016ocrir].
- Dados faltantes não aleatórios justificam fazer OCR em vez de descartar as páginas escaneadas [rubin1976missing].

### 3.5 Seleção, versões e segmentação (CD05; proposta aprovada em 13/11/2026)

**Diagnóstico, documentos que entram no CD02:**

| Grupo | Documentos | % dos caracteres | Repetição mediana entre documentos | Repetição mediana no mesmo FII |
|---|---|---|---|---|
| G1 — comunicação da gestão | 1.707 | 57% | 0,67 | 0,82 |
| G2 — eventos | 1.013 | 9% | 0,26 | 0,51 |
| G3 — governança | 1.132 | 30% | 0,23 | 0,69 |
| G4 — estruturado/numérico | 660 | 3% | 1,00 | 1,00 |
| G5 — outros | 23 | 1% | 0,46 | 0,62 |

**Status no FNET (documentos D1).** Todos continuam visíveis; o status é o estado de hoje:

| Status | Significado | Documentos |
|---|---|---|
| AC | Ativo com visualização | 4.170 |
| IC | Inativo com visualização | 241 |
| CC | Cancelado com visualização | 171 |

Modalidades: Apresentação, Reapresentação espontânea e Reapresentação por exigência.

**Decisões aprovadas:**
- **S1 — grupos.** G1 e G2 na análise principal; G3 e G5 como sensibilidade, em atributos separados; G4 fora da análise de sentimento, porque é numérico e já está no painel. Fundamento:
  - tom da gestão em REITs [doran2012reit; koelbl2020mdna; carstens2021reit];
  - teleconferências [price2012conference];
  - assimetria de informação [boudt2018tone];
  - divulgações regulatórias de eventos [feuerriegel2018adhoc];
  - levantamentos [kearney2014textual; loughran2016survey; kumar2016survey].
- **S2 — versões.**
  - Cada documento é uma safra (*vintage*), disponível na sua `dataEntrega` [croushore2001realtime].
  - O status atual não é usado para escolher a amostra, porque seria informação do futuro.
  - As versões formam uma família (CNPJ + categoria + tipo + espécie + data de referência), que conta uma vez em cada data *t*, pela versão mais recente disponível.
  - Sensibilidade: sem os cancelados.
- **S3 — frases.**
  - Cada documento é segmentado em frases, com marcas calculadas só com documentos anteriores: repetida no mesmo FII; texto padrão entre pelo menos 3 outros FIIs; tabela ou número; título.
  - Isso gera duas variantes por documento: **nível** (todas as frases narrativas) e **novidade** (só as frases novas).
  - Fundamento: modificação do texto [brown2011mdna]; mudança de tom [feldman2010tone]; *boilerplate* e texto "pegajoso" [lang2015textual; dyer2017evolution]; frase antes da polaridade [pang2004sentimental; chaturvedi2018facts].
  - A extração de seções ("mensagem do gestor") fica como refinamento futuro [elhaj2020glossy].
- **S4 — CD02.** Recebe os 4.535 documentos. A seleção fica em tabela própria do CD05. A integração ao painel depende da revisão do 27.

**Validações pré-registradas:**

| Código | O que mede | Critério |
|---|---|---|
| V6 | Proporção avaliativa entre 40 frases "padrão entre FIIs" | ≤ 0,10 |
| V7 | Composição de 40 frases "repetidas no FII" | Descritiva |
| V8 | Frases inteiras em 50 unidades segmentadas | ≥ 0,90 |
| V9 | Ligações corretas em 30 pares de versões | ≥ 0,90 |

### 3.6 Implementação do CD05 (13/11/2026)

**Script:** `scripts/cd05_selecionar_segmentar_fnet.py`, revisão 1.0.0. Sem pacote novo. Lê a `cd04_v2` (exige V3 aprovado no manifesto e V5 aprovado em `cd04_v2_auditoria_v5`) e o inventário do CD03. Publica `cd05_v1` em pasta nova, com manifesto.

**S1 — grupos, por categoria e tipo do FNET:**

| Categoria / tipo | Grupo | Uso |
|---|---|---|
| Relatórios (todos os tipos) | G1 | principal |
| Fato Relevante; Comunicado ao Mercado | G2 | principal |
| Assembleia; Atos de Deliberação do Administrador | G3 | sensibilidade |
| Outras Informações / Outros Documentos (e os dois tipos em inglês, que já ficam fora do CD02) | G5 | sensibilidade |
| Aviso aos Cotistas; Outras Informações / Rentabilidade, Perfil do Fundo, Perfil do Fundo (Estruturado) | G4 | fora_sentimento |
| Qualquer documento fora do CD02 (motivo do CD04) | — | fora_cd02 |

Categoria ou tipo sem grupo interrompe a execução. Na escala de 346 FIIs, um tipo novo exige decisão registrada.

**S2 — famílias de versões:**
- **Reapresentação:** modalidade RE ou RC, ou versão maior que 1.
- **Chave da família:** CNPJs + categoria + tipo + espécie + data de referência. Os documentos são processados em ordem de entrega, versão e id.
- **Uma família na chave:** a reapresentação liga a ela.
- **Mais de uma família:** liga à de maior semelhança, se for pelo menos 0,5. A semelhança é a *resemblance* de Broder (Jaccard dos conjuntos de 5-shingles de palavras, com dígitos trocados por 0) [broder1997resemblance]. Abaixo de 0,5, o documento fica independente.
- **Registro:** tipo de ligação e semelhança de todo par.
- **Saída:** família, ordem na família, id substituído e substituto, e validade [`available_at`, `valido_ate`). O 27 usa a validade para contar cada família uma vez em *t*.

**S3 — segmentação por regras, página a página** (abordagem baseada em regras, revisada em [read2012sbd]):
- **Junção de linhas do PDF.** A linha seguinte continua a atual quando:
  - começa em minúscula;
  - a atual termina em vírgula ou parêntese aberto;
  - a atual termina em palavra funcional ou "R$";
  - há hifenização;
  - a atual é uma linha longa de prosa: pelo menos 50 caracteres, termina em letra ou número, não está em maiúsculas, tem menos de 15% de dígitos e tem palavra funcional. Exceção: a seguinte começa com um rótulo do tipo "Xxx:".
- **Itens de lista:** marcadores gráficos, das fontes Symbol e Wingdings, e numeração "1.", "a)", "(ii)", "IV –".
- **Fronteira de frase:** `. ! ? ; …` seguidos de maiúscula, dígito ou marcador. Exceções: abreviação da lista, inicial, sigla com pontos ("S.A.") e número de item.

**Marcas por unidade:**
- **Chave:** blake2b de 8 bytes do texto normalizado (NFKC, minúsculas, sem marcador de item, dígitos trocados por 0).
- **`repetida_fii`:** a chave já apareceu num documento anterior do mesmo FII.
- **`padrao_entre_fiis`:** a chave já apareceu antes em documentos de pelo menos 3 outros FIIs.
- **Só com o passado:** as duas marcas acima usam só documentos anteriores. Documentos com o mesmo `available_at` formam um lote e não se enxergam.
- **`tabela_numero`:** regra E2 de TABELA aplicada à unidade.
- **`titulo`:** até 10 palavras alfabéticas sem pontuação final, ou unidade toda em maiúsculas.
- **`fragmento`:**
  - no máximo 1 palavra de 2 ou mais letras;
  - ou começa em minúscula;
  - ou não é item nem título e não termina em `. ! ? ; : …`.
- **`repetida_doc`:** chave repetida no próprio documento. É descritiva e fica fora das variantes.

**Variantes:**
- **Narrativa:** a unidade não é `tabela_numero`, nem `titulo`, nem `fragmento`.
- **Nova:** narrativa, sem `repetida_fii` e sem `padrao_entre_fiis`.

**Auditoria cega (V6–V9):**
- **Planilha única** com três perguntas:
  - A: a frase é avaliativa?
  - B: é uma frase inteira?
  - C: é o mesmo documento?
- **Cegamento:**
  - na pergunta A, as linhas de V6 e V7 vêm embaralhadas;
  - a chave das amostras fica em arquivo separado, que a página de rotulagem não lê.
- **Sorteio:** amostragem aleatória simples, com sementes fixas (20261113 + k):
  - de unidades, para V6–V8;
  - de pares, para V9.
- **Populações:**
  - V6: unidades narrativas de G1/G2 marcadas como padrão;
  - V7: unidades narrativas de G1/G2 repetidas no FII e não padrão;
  - V8: todas as unidades narrativas de G1/G2;
  - V9: pares ligados.
- **Estágio `avaliar`:** confere a planilha rotulada contra a publicada e calcula as proporções com intervalo de Wilson.

**Testes:**
- **Self-test:** projeto sintético com 5 FIIs, lotes de mesma data, famílias com ligação única, por semelhança e de semelhança baixa, gates de entrada, avaliação aprovada, reprovada e adulterada, e CSV do Excel.
- **Onde foi aprovado:**
  - no ambiente do Claude: Python 3.13, pandas 3;
  - na VM: Python 3.10, pandas 2.3.
- **Amostra do piloto:** 34 documentos com texto real e 1 FII. 32 foram segmentados em 17.061 unidades. Os documentos de G1 e G2 somam 2.802 unidades narrativas.
- **No projeto:** o self-test também foi aprovado com Python 3.12, pandas 3 e pyarrow, e leu 200 documentos reais.

**Prévia no projeto completo (13/11/2026, nada publicado):**

| Uso | Documentos |
|---|---|
| Principal (G1 1.707; G2 1.013) | 2.720 |
| Sensibilidade (G3 1.132; G5 23) | 1.155 |
| Fora do sentimento (G4) | 660 |
| Fora do CD02 | 47 |

- **Unidades:** 1.019.784 no total, com mediana de 25 caracteres. 239.457 são narrativas (23%) e 78.747 são novas.
- **G1:** 75% das unidades são títulos ou rótulos e 34% são tabela ou número; só 20% são narrativas. Por documento, na mediana, há 73 narrativas e 17 novas. Das unidades do G1, 86% repetem frase de documento anterior do mesmo FII e 23% são padrão entre FIIs.
- **G2:** por documento, 8 narrativas e 5 novas, na mediana.
- **Populações da auditoria:** V6 2.922; V7 120.235; V8 171.296; V9 254.
- **CD02:** 4.535 ocorrências, 4.398 documentos canônicos e 137 duplicatas exatas.

**Versões:**
- 257 reapresentações; 254 ligadas (247 por chave única, 7 por semelhança).
- Mediana da semelhança dos pares ligados: 0,966.
- **Diagnóstico** dos 25 pares abaixo de 0,5:
  - todos têm a versão anterior inativa (IC) ou cancelada no FNET, e a nova é a versão seguinte;
  - cerca de 20 são o mesmo documento com outra forma: retificação, registro em cartório, OCR × texto nativo ou documento ampliado;
  - cerca de 5 são arquivo trocado no primeiro envio, por exemplo o relatório de outro fundo ou as demonstrações financeiras no lugar da rentabilidade.
- **Casos com mais de uma família candidata:** dos 9, 3 terminaram errados. Dois ficaram sem ligação e um ligou à cópia cancelada em vez da versão que o FNET marcou como inativa. Os três foram detectados pela lista de documentos inativos sem sucessor.

**Revisão 1.0.1** (aprovada em 13/11 e implementada em 14/11; self-test aprovado no ambiente do Claude e na VM):
- **V9:**
  - novo rótulo ARQUIVO_TROCADO, que conta como ligação certa. Os rótulos ficam MESMO_DOCUMENTO, ARQUIVO_TROCADO, DOCUMENTO_DIFERENTE e INCERTO;
  - o critério passa a ser (MESMO_DOCUMENTO + ARQUIVO_TROCADO)/n ≥ 0,90;
  - a planilha e o painel mostram, para cada par, categoria, tipo, espécie, data de referência e, para as duas versões, número, modalidade e data de entrega;
  - o status de hoje (AC/IC/CC) não é mostrado, para o julgamento não depender da marca que a regra de ligação usa.
- **Mais de uma família candidata:** a regra passa a ser, em ordem:
  1. ficam só as famílias cuja última versão é a versão − 1;
  2. se uma única delas está inativa (IC), liga a ela;
  3. senão, vale a semelhança ≥ 0,5.

  A ligação passa a usar o controle de versões da fonte primária antes da heurística de texto [croushore2001realtime]. Não foi encontrado artigo específico sobre ligar reapresentações de documentos regulatórios.
- **Registro na tabela de seleção:**
  - o novo tipo de ligação `REAPRESENTACAO_VERSAO_INATIVA`;
  - `n_candidatos_versao`, o número de famílias com a versão anterior.
- **Casos de teste no self-test:**
  - arquivo trocado com uma única inativa, sem semelhança de texto;
  - inativa contra cópia cancelada mais parecida;
  - duas inativas, das quais só uma tem a versão anterior;
  - sem inativa, a semelhança decide.

### 3.7 Publicação da v1, auditoria V6–V9 e CD05 v2 (14/11/2026)

**Publicação da v1 (revisão 1.0.1):** `cd05_v1`, com 6 arquivos e manifesto conferido.
- 4.582 documentos: principal 2.720 (G1 1.707; G2 1.013), sensibilidade 1.155, fora do sentimento 660 e fora do CD02 47.
- 1.019.784 unidades; 239.457 narrativas; 78.747 novas.
- Versões: 257 reapresentações, 256 ligadas. Nenhum documento inativo ficou sem sucessor. A única sem ligação possível é TRXF11 199944, porque a data de referência mudou.
- CD02 republicado em `staging/cd02_v1_1`.

**Auditoria cega da v1** (um rotulador, o autor; publicada em `cd05_v1_auditoria`; IC de 95% de Wilson):

| Validação | Resultado | IC 95% | Critério pré-registrado | Situação |
|---|---|---|---|---|
| V6 — padrão entre FIIs avaliativo | 1/40 = 0,025 | 0,004–0,129 | ≤ 0,10 | aprovado |
| V7 — repetido no FII avaliativo | 12/40 = 0,30 | 0,18–0,45 | descritivo | — (1 ILEGIVEL) |
| V8 — narrativa é frase inteira | 31/50 = 0,62 | 0,48–0,74 | ≥ 0,90 | **reprovado** |
| V9 — ligação de versões certa | 27/30 = 0,90 | 0,74–0,97 | ≥ 0,90 | aprovado |

- **V9:** 26 MESMO_DOCUMENTO, 1 ARQUIVO_TROCADO e 3 DOCUMENTO_DIFERENTE, todos ligados por chave única. Os 3 diferentes:
  - 3921 → 4341 (ABCP11, edital de AGE e retificação);
  - 125629 → 125706 (CARE11, instrumento);
  - 328268 → 329724 (RBRP11, comunicado conjunto).

  Nesses casos, a versão anterior deveria continuar valendo. O critério foi atingido no limite, e o IC inferior é 0,74.
- **V7:** alguns rótulos AVALIATIVA foram dados a frases de fato ou de texto legal. A proporção de 0,30 pode estar inflada. Recomendação para o protocolo do script 26: rodada de calibração e segundo anotador numa parte da amostra, com kappa [cohen1960].
- **V8, diagnóstico dos 19 erros:** todos são NAO_E_FRASE; nenhum é FRASE_CORTADA ou FRASES_GRUDADAS. A segmentação acerta os limites; o que falha é o filtro do que é narrativa.
  - 15 estruturais:
    - nomes com "S.A." ou "Sec." no fim (3);
    - itens de garantia sem verbo (4);
    - cabeçalho (1);
    - "Fonte: …" (1);
    - notas de rodapé (3);
    - rodapés (2);
    - rótulo seguido de valor (1).
  - 4 frases completas rotuladas NAO_E_FRASE (itens 90, 104, 109 e 122 da planilha). Além disso, os itens de lista foram rotulados NAO_E_FRASE, embora a instrução escrita os contasse como frase.
  - Mesmo contando as 4 como inteiras, o resultado seria 35/50 = 0,70. O filtro precisava melhorar.

**Proposta CD05 v2 (aprovada em 14/11/2026, opção A):**
- **Literatura:** não há estudo específico em Information Sciences nem em outras revistas da Elsevier. A base é a remoção de boilerplate por atributos rasos, como o número de palavras [kohlschutter2010boilerplate], e a detecção de cabeçalho e rodapé por associação entre páginas [lin2003headerfooter]. As alternativas por aprendizado [vogels2018web2text; leonhardt2020boilernet] exigiriam centenas de unidades rotuladas (opção C, não escolhida).
- **Opção B, não escolhida:** exigir verbo finito com etiquetador morfossintático (spaCy, treinado no UD Bosque). Exigiria ambiente novo e perderia frases nominais genuínas.
- **Regras da opção A:**
  - **A1:** a unidade cuja chave aparece em 3 ou mais páginas do mesmo documento recebe a marca `margem_pagina` e sai da narrativa;
  - **A2:** a narrativa precisa ter pelo menos 7 palavras alfabéticas (marca `curta`). Na rodada 1, a menor FRASE_INTEIRA tinha 8;
  - **A3:** "S.A.", "Ltda.", "Cia." e "Sec." no fim da unidade não contam como pontuação final.
- **Trava:** se a A2 retirar mais de 5% dos caracteres narrativos de G1/G2, a decisão volta ao usuário antes do `--write`.
- **Rodada 2 da V8:**
  - instrução revisada: aviso legal escrito como frase é FRASE_INTEIRA; item de lista só é FRASE_INTEIRA se for frase;
  - NAO_E_FRASE passa a listar: título ou cabeçalho, texto repetido na margem, nota de rodapé ou fonte, nome solto, item de lista sem frase, rótulo seguido de valor, linha de tabela e número solto;
  - amostra nova de 50, com semente 20261114 + 8, para não validar as regras na mesma amostra que as inspirou;
  - mesmo critério: FRASE_INTEIRA ≥ 0,90.
- V6, V7 e V9 não são refeitas: os resultados da v1 são herdados e ficam no manifesto da avaliação da v2.

**Implementação da v2 (revisão 2.0.0):**
- Saídas novas `cd05_v2` e `cd05_v2_auditoria`. A v1 não é alterada.
- A segmentação (limites das unidades) é a mesma da v1; mudam só as marcas. Por isso as unidades da rodada 1 podem ser comparadas pela posição.
- O resumo traz o custo do filtro: unidades e caracteres retirados pela A1 e pela A2, e documentos principais que ficaram sem narrativa.
- A página de rotulagem passa a ter título e nome do CSV baixado próprios (`cd05_v2_auditoria_rotulada.csv`), para não misturar com o arquivo da v1.
- Self-test aprovado no ambiente do Claude (Python 3.13, pandas 3) e na VM (Python 3.10, pandas 2.3). Casos novos: A1 com rodapé em 4 páginas e frase em 2; A2; A3; trava da A2; amostra só da V8; avaliação com herdados.

**Prévia da v2 na amostra do piloto** (34 documentos; nada publicado):
- Base da v1 em G1/G2: 2.729 unidades e 538.671 caracteres.
- A2 retirou 206 unidades e 6.598 caracteres (1,2%, abaixo da trava de 5%).
- A1 retirou 437 unidades e 60.409 caracteres (11,2%):
  - 97% vieram de um único relatório gerencial de 526 páginas;
  - a maior parte estava no meio da página, e não nas primeiras ou últimas unidades. Eram cláusulas da oferta e itens de garantia repetidos em várias páginas, e não cabeçalho ou rodapé.
- Com a condição de posição do método citado [lin2003headerfooter], considerando só as k primeiras ou últimas unidades da página, a A1 retiraria 0,25% (k = 1), 0,9% (k = 2) e 1,7% (k = 3).
- Por isso, a decisão sobre a A1 foi adiada até um diagnóstico no corpus inteiro.

**Diagnóstico da A1 no corpus inteiro** (`diag_cd05_v2_a1.py`, somente leitura; revisão 2 do diagnóstico, sha 5988eee3…; saída em `registros/2026-11-14/diag_cd05_v2_a1_r2/`):
- **A1 aprovada em G1/G2:** retirou 18.456 unidades e 4,7% dos caracteres da base da v1, em 500 documentos. Dos caracteres retirados, 47% estavam nas 3 primeiras ou 3 últimas unidades da página e 36% a 5 unidades ou mais da borda.
- **Método de referência:** a implementação pública do método de Lin (2003) na biblioteca dedoc [dedoc_headerfooter; lin2003headerfooter; ver também liu2003headerfooter] usa:
  - as 4 primeiras e as 4 últimas linhas de cada página;
  - padrões presentes em mais de 40% das páginas comparadas, ou em mais de 70% nos documentos com menos de 6 páginas.

  A dedoc é software, não artigo revisado por pares. Não foi encontrado artigo sobre esses parâmetros na *Information Sciences* nem em outras revistas da Elsevier.
- **Variantes comparadas** (unidades narrativas de G1/G2; base da v1: 168.220 unidades e 22,44 milhões de caracteres):

| Regra | Unidades narrativas | Caracteres narrativos | Documentos com retirada |
|---|---|---|---|
| A1 aprovada (≥ 3 páginas, sem posição) | 130.049 | 20.826.883 | 500 |
| Cobertura (≥ 3 páginas e > 40%/70% das páginas) | 132.654 | 21.149.588 | 154 |
| Posição k = 4 + cobertura (Lin/dedoc) | 133.088 | 21.183.193 | 126 |

- A variante Lin/dedoc está contida na de cobertura. A diferença são 14 chaves de avisos legais que se repetem em quase todas as páginas, mas ficam a 4 ou 5 unidades da borda, porque número de página, site e logotipo vêm depois deles. As unidades são frases, não linhas, e a posição em unidades não equivale à posição em linhas.
- **Amostra de 25 chaves retiradas só pela A1 aprovada** (2.605 unidades com 7 ou mais palavras), lida pelo Claude: cerca de 11 frases genuínas, por exemplo "O LTV inicial médio da operação é de 38%.", e cerca de 14 não frases (legendas, itens de garantia, rótulo seguido de valor). Essa leitura é uma estimativa, sem rotulagem formal.
- **Rodada 1 da V8**, usada só para escolher a regra, porque é a amostra reprovada: as três regras deram resultado idêntico. Todas retiram 15 dos 19 NAO_E_FRASE e uma FRASE_INTEIRA, o aviso "A rentabilidade divulgada não é líquida de impostos.", repetido no rodapé das 19 páginas do documento.
- **A2:** retira 2,5% dos caracteres da base, abaixo da trava de 5%. Documentos principais sem nenhuma narrativa passam de 51 (base da v1) para 80, por causa da A2.

**Decisão (aprovada pelo usuário em 14/11/2026): A1 por cobertura, revisão 2.1.0.**
- Regra: `margem_pagina` = chave em 3 ou mais páginas do documento **e** em mais de 40% das páginas com texto, ou em mais de 70% quando o documento tem menos de 6 páginas. A posição na página não é usada.
- **Motivos:**
  - a regra passa a medir o que define cabeçalho e rodapé corridos, que é a recorrência na maior parte das páginas;
  - os limiares vêm da implementação de referência e não foram ajustados aos dados;
  - frases do corpo repetidas em poucas páginas deixam de ser descartadas.
- **Custo:** as não frases repetidas em poucas páginas, como legendas e itens de garantia, voltam para a narrativa. Pela leitura da amostra, a proporção da V8 pode cair até cerca de 1 ponto percentual. A rodada 2 mede o efeito.
- **Self-test da 2.1.0:** aprovado no ambiente do Claude e na VM. Casos novos:
  - rodapé em 4 de 8 páginas sai;
  - frase em 3 de 8 páginas fica;
  - em documento de 5 páginas, frase em 3 fica e frase em 4 sai.
- **Prévia na amostra do piloto:** a A1 não retira nada, porque nenhuma frase se repete na maior parte das páginas, e a A2 retira 1,7%. A população da V8 é igual à da variante de cobertura no diagnóstico.

**Publicação da v2** (revisão 2.1.0, sha 695096c0…; 1.0.1 arquivada em `archive/CD05_R02_20261114/`): `cd05_v2`, com 6 arquivos e manifesto conferido.
- **G1/G2:** 132.654 unidades narrativas e 21,15 milhões de caracteres. A A1 retira 7.847 unidades (2,4% dos caracteres da base da v1) e a A2 retira 27.719 (3,35%, abaixo da trava).
- **Narrativas e novas por documento, na mediana:** G1 com 63 e 16; G2 com 6 e 4. Na v1 eram 73 e 17; 8 e 5.
- **Documentos principais sem narrativa:** 80.
- **Total do corpus:** 193.497 narrativas e 72.769 novas.
- **Versões e CD02:** iguais aos da v1.

**Rodada 2 da V8** (amostra nova de 50, semente 20261114 + 8; um rotulador, o autor; publicada em `cd05_v2_auditoria`):
- **Resultado:** 41/50 FRASE_INTEIRA = **0,82**, IC 95% de Wilson de 0,69 a 0,90. **Reprovado** (critério ≥ 0,90).
- **Rótulos:** 8 NAO_E_FRASE e 1 FRASES_GRUDADAS; nenhuma FRASE_CORTADA.
- **Diagnóstico dos 9 erros**, depois da rotulagem:
  - **notas de rodapé com marcador (3):** "\*\*Yield anualizado considera…", "19. Participação de cada FII…" e uma nota com letras espaçadas ("\* C o n s i d e r a…"), esta rotulada FRASES_GRUDADAS;
  - **itens de lista sem verbo (3):** "• Análise do segmento de mercado…", "(i) Alienação fiduciária de 7 lajes…" e "IPCA de 5% a.a. para cálculo das Despesas Financeiras;";
  - **itens com "Termo: …" ou itens de lista com frase (3):** "• Absorção Bruta: Demonstra toda a ocupação…", "• Atmosfera: O ativo encerrou o mês com 87% de ocupação…" e "• Conforme explicado…, a Rio Bravo irá renunciar à taxa de gestão…".
- **Rótulos 40 e 42:** a parte depois do marcador parece ser uma frase completa, que a instrução escrita contaria como FRASE_INTEIRA. Os rótulos **não** foram alterados, porque alterar depois de ver o resultado enviesaria a medida. Mesmo contando os dois, o resultado seria 43/50 = 0,86, ainda reprovado. A fronteira entre "rótulo seguido de valor" e "rótulo seguido de frase" continua ambígua na instrução.
- **Natureza dos erros:** todos são texto objetivo e neutro (notas, definições, listas de garantias). Eles diluem a medida de tom, mas não invertem a polaridade.
- **Evolução:** de 0,62 (v1, rodada 1) para 0,82 (v2, rodada 2), em amostras diferentes.

**Análise posterior, não pré-registrada (14/11/2026, depois da rodagem e da publicação):**
- **Observação do rotulador:** as unidades marcadas como NAO_E_FRASE são, em geral, frases inteiras. Ele as marcou assim porque são itens de tópico, notas de rodapé ou explicações, como a instrução revisada pedia. Só uma (item 46) não forma frase.
- **O que isso revela:** a pergunta B juntou dois construtos num rótulo só:
  - **integridade da segmentação:** a unidade foi cortada ou grudada?
  - **tipo de conteúdo:** é corpo do texto, ou nota, item, definição ou aviso?

  Isso vem do desenho da instrução. Na rodada 1, NAO_E_FRASE já incluía "rodapé"; na rodada 2, passou a incluir também notas, itens sem frase e rótulo seguido de valor.
- **Separação feita só com os rótulos existentes**, sem alterar nenhum. Os rótulos FRASE_CORTADA e FRASES_GRUDADAS medem a segmentação; NAO_E_FRASE mede o tipo de conteúdo. IC de 95% de Wilson:

| Medida | Rodada 1 (v1) | Rodada 2 (v2) |
|---|---|---|
| Segmentação íntegra (nem FRASE_CORTADA nem FRASES_GRUDADAS) | 50/50 = 1,00 (0,93–1,00) | 49/50 = 0,98 (0,90–1,00) |
| FRASE_INTEIRA, critério pré-registrado (frase do corpo do texto) | 31/50 = 0,62 (0,48–0,74) | 41/50 = 0,82 (0,69–0,90) |

- **Relato:** o critério pré-registrado da V8 continua **reprovado** e é relatado assim. A separação é análise posterior. Ela mostra que a segmentação em frases (S3) funciona e que a diferença está no tipo de conteúdo: cerca de 18% das unidades narrativas da v2 são notas, itens, definições ou avisos (IC de 10% a 31%).

**Decisão (aprovada pelo usuário em 14/11/2026): opção 2.**
- O CD05 v2 (revisão 2.1.0) é a versão de trabalho, com a reprovação da V8 registrada e a análise posterior acima.
- O tipo de conteúdo e a subjetividade vão para o protocolo de anotação do script 26, com **perguntas separadas**:
  1. a unidade está bem segmentada?
  2. que tipo de conteúdo é (corpo, nota de rodapé, item de lista, definição, aviso legal)?
  3. é avaliativa?

  A detecção de subjetividade é uma etapa própria, antes da polaridade [pang2004sentimental; chaturvedi2018facts]. A literatura da *Information Sciences* será procurada na proposta do protocolo.
- A regra de nota de rodapé (opção 3) não será implementada agora. Se o 26 precisar, o tipo de conteúdo pode virar uma marca descritiva, sem retirar a unidade da narrativa.

### 3.8 Protocolo de anotação do padrão-ouro (proposta 26-A, aprovada em 14/11/2026)

**Arquivos** (em `registros/2026-11-14/`):
- `PROPOSTA_26A_protocolo_anotacao_frases.md`;
- `DIRETRIZES_ANOTACAO_26A_v1.md`, as diretrizes com exemplos ilustrativos inventados, para a calibração;
- `PROPOSTA_CD06_anotacao_frases.md`, a implementação, aprovada em 14/11/2026.

**Objetivo:** construir um padrão-ouro de frases rotuladas por pessoas. Ele avalia o classificador do script 26, qualquer que seja o modelo, e fica isolado de treino e de ajuste de prompts.

**Literatura** (por prioridade):
- **Nível 1:** subjetividade e polaridade da frase como tarefas distintas [chenlo2014subjectivity]. Não foi encontrado, na *Information Sciences*, protocolo de anotação para documentos financeiros.
- **Nível 2 (Elsevier):** [chaturvedi2018facts; carosia2021investment; kearney2014textual].
- **Outros:**
  - esquema de subjetividade [wiebe2005annotating];
  - perspectiva do investidor [malo2014; takala2014goldstandard];
  - baixa concordância sem calibração em relatórios anuais [montariol2022multitask];
  - frases prospectivas [li2010fls];
  - concordância [artstein2008agreement; cohen1960; landis1977measurement; sim2005kappa];
  - ciclo MATTER/MAMA [pustejovsky2012annotation];
  - LLM como anotador só com validação humana [gilardi2023chatgpt; pangakis2023validation — preprint; pangakis2025humans].

**Decisões aprovadas:**
- **Unidade:** frase narrativa de G1/G2 da `cd05_v2`. As 100 unidades da V8 ficam de fora.
- **Perguntas separadas, uma por construto:**

| Pergunta | Rótulos |
|---|---|
| Q1 segmentação | OK, CORTADA, GRUDADAS, ILEGIVEL |
| Q2 tipo de conteúdo | CORPO, NOTA_FONTE, ITEM_LISTA, DEFINICAO, AVISO_LEGAL, OUTRO |
| Q3 subjetividade | AVALIATIVA, FACTUAL |
| Q4 polaridade para o cotista | POSITIVA, NEGATIVA, NEUTRA, MISTA |
| Q5 orientação temporal | PROSPECTIVA, NAO_PROSPECTIVA |

  Q2 a Q5 só são respondidas quando Q1 = OK. Todas as perguntas têm INCERTO, sempre com observação.
- **Regras de julgamento:** perspectiva do cotista; só a informação da frase e do contexto imediato; sem conhecimento posterior.
- **Anotadores:** autor (A) e um segundo anotador humano (B). Em 14/11/2026, o usuário definiu B: um colega que faz parte do projeto (seção 3.9). O LLM entra só como apoio, validado contra os humanos, e nunca como gabarito.
- **Calibração:** 40 frases, A e B, com reunião sobre as divergências. As mudanças viram a versão 2 das diretrizes. Essas 40 ficam fora do padrão-ouro.
- **Amostra:**
  - padrão-ouro de 500, estratificado por G1/G2 × nova/repetida, com G2 sobreamostrado para cerca de 30% e pesos registrados;
  - subamostra de concordância de 150 dentro das 500.
  - **Precisão:** acurácia de 0,80 com IC de ±0,035; kappa perto de 0,6 com IC de cerca de ±0,12, por simulação.
- **Cegamento:** a página não mostra ticker, data, categoria nem tipo; a ordem é aleatória; nenhuma predição de modelo aparece. O padrão-ouro não é usado para treino.
- **Critérios pré-registrados:**
  - kappa ≥ 0,60 em Q2–Q5 para a pergunta virar rótulo do 26. Abaixo disso: revisão da diretriz, nova subamostra de 100 com outra semente e desvio registrado;
  - Q1 descritiva, com expectativa ≥ 0,95.
- **Adjudicação:** as divergências são discutidas; sem consenso, decide o autor, com a marca `adjudicado_autor`. Os rótulos originais ficam guardados.
- **Esforço estimado:** de 4,5 a 7 h para A (540 frases) e de 1,5 a 2,5 h para B (190).

### 3.9 Segundo anotador e implementação do CD06 (revisão 1.0.0, 14/11/2026)

**Segundo anotador (decisão do usuário, 14/11/2026):** um colega que faz parte do projeto.

**IA como segundo anotador:** discutida e não adotada. Motivos registrados:
- **O que o kappa mede:** entre o autor e uma IA, o kappa mostra se a IA concorda com o autor, e não se as diretrizes são reproduzíveis por outra pessoa.
- **Vieses sistemáticos dos LLMs em sentimento:** viés de neutralidade nos casos ambíguos [voutsa2025biased]; na polaridade de notícias financeiras, o perfil de risco implícito muda o rótulo [romero2025opportunities].
- **Circularidade:** o padrão-ouro avalia o classificador do 26, que pode ser um LLM.
- **Instabilidade:** a saída muda com pequenas alterações do prompt ou ao repetir a mesma entrada [reiss2023reliability — preprint]. Há também risco de conclusões erradas com dados anotados por LLM, e as anotações humanas são a principal proteção [baumann2025llmhacking — preprint].
- **Evidência a favor:** em sentimento, a concordância de LLMs com humanos pode ser alta [bojic2025comparing; gilardi2023chatgpt]. No domínio financeiro, os LLMs substituem anotadores não especialistas, mas não especialistas do domínio [aguda2024financial].
- **Literatura:** não foi encontrado artigo sobre o tema na *Information Sciences* nem em outras revistas da Elsevier.
- **Uso possível, ainda não decidido:** IA como terceiro anotador nas 150 frases da concordância, relatada à parte e fora do padrão-ouro.
- O Claude também não serviria como anotador independente, porque escreveu as diretrizes e viu as amostras da V8.

**Implementação** (`scripts/cd06_anotacao_frases.py`, revisão 1.0.0, com `gerar_html_cd06.py` e `modelo_cd06.html`; sem pacote novo):
- **Entrega em etapas:** a revisão 1.0.0 tem só o estágio `sortear` e a página de rotulagem. Os estágios `avaliar-calibracao`, `avaliar` e `consolidar` entram na revisão 1.1.0, antes de serem usados. As medidas e os critérios já estavam fixados na proposta aprovada.
- **Entradas conferidas:**
  - manifesto da `cd05_v2` com revisão 2.1.0 e sha256 dos dois parquets;
  - chaves de auditoria da v1 e da v2;
  - avaliação da V8 publicada.
- **Exclusão (refinamento de implementação):** saem da população as unidades cujo texto (chave do CD05) já foi rotulado pelo autor nas auditorias V6, V7 e V8 (180 unidades). A proposta previa só as 100 da V8. Motivo: a pergunta A da V6/V7 é a mesma da Q3.
- **Texto repetido:**
  - dentro de um conjunto, fica a primeira unidade da permutação, e a seguinte entra no lugar (reposição no mesmo estrato, com contagem);
  - a calibração não pode ter texto igual a uma unidade do padrão-ouro.
- **Alocação:** pelo maior resto, tanto dentro do grupo (nova × repetida) quanto na subamostra de concordância.
- **Kits:** sem id, fundo, data, categoria, tipo e estrato. Um código de verificação (os 10 primeiros caracteres hexadecimais do sha256 do texto) liga a planilha rotulada ao item sem expor a unidade.
- **Página de rotulagem:**
  - mostra a frase, as vizinhas, as cinco perguntas com definições curtas e as diretrizes completas embutidas, que abrem sozinhas no primeiro uso;
  - bloqueia Q2–Q5 quando Q1 ≠ OK e as exporta em branco nesse caso;
  - exige observação quando há INCERTO;
  - tem atalhos de teclado, salva o progresso no navegador e não envia nada pela rede;
  - o CSV baixado traz kit, item, código de verificação, Q1–Q5, observação, hora da última alteração e a identificação das diretrizes (versão e sha256 curto).
- **Testes:**
  - self-test no ambiente do Claude (Python 3.13, pandas 3) e na VM (Python 3.10, pandas 2.3). Cobre alocação, sorteio sem texto repetido, pesos (a soma é igual a N), concordância dentro dos 500, calibração fora deles, exclusão do que já foi rotulado, reprodutibilidade das sementes, kits cegos, contexto, travas de entrada, prévia sem texto, publicação sem sobrescrita e geração da página;
  - lógica da página testada em Node.js (completude, INCERTO, CSV) e no Chrome sem interface (teclas, cliques, bloqueio de Q2–Q5, download).
- **Ordem do trabalho:**
  1. calibração, com A e B separados;
  2. reunião sobre as divergências;
  3. diretrizes v2;
  4. padrão-ouro (A, 500 frases) e concordância (B, 150).

**Sorteio publicado** (`cd06_v1_amostras`, 14/11/2026; self-test também aprovado no projeto, com Python 3.12, pandas 3 e pyarrow):
- **Narrativas G1/G2 na `cd05_v2`:** 132.654.
- **Já rotuladas pelo autor no CD05:** 180 unidades (V6 40, V7 40, V8 50 na v1 e 50 na v2), com 148 textos distintos.
- **Excluídas por texto já rotulado:** 7.337 unidades (5,5%), muito mais que as 180, porque vários desses textos (avisos e textos padrão) se repetem em muitos documentos.
- **População do padrão-ouro:** 125.317 unidades.

| Estrato | População (N) | Padrão-ouro (n) | Peso (N/n) | Reposições por texto repetido | Concordância |
|---|---|---|---|---|---|
| G1-nova | 36.491 | 113 | 322,9 | 0 | 34 |
| G1-repetida | 76.739 | 237 | 323,8 | 25 | 71 |
| G2-nova | 8.112 | 101 | 80,3 | 0 | 30 |
| G2-repetida | 3.975 | 49 | 81,1 | 2 | 15 |
| **Total** | **125.317** | **500** | — | **27** | **150** |

- **Calibração:** 40 frases por amostragem simples (G1-nova 15, G1-repetida 20, G2-nova 4, G2-repetida 1). Ficaram de fora 12.101 unidades com texto igual ao de uma unidade do padrão-ouro; houve 1 reposição.
- **Sementes:** padrão-ouro 20261116, concordância 20261117, calibração 20261118; ordem dos kits de 20261126 a 20261129.
- **Páginas da calibração** geradas com as diretrizes v1 (v1:b98e57c7). A do segundo anotador foi enviada em 14/11.
- **Questão em aberto, para decidir antes da rodada principal:** o padrão-ouro não cobre os 7.337 textos já rotulados pelo autor (5,5% das unidades narrativas). Opções: manter e relatar como limitação, ou acrescentar um estrato complementar com esses textos, ponderado pela frequência. Nenhuma das duas afeta a calibração.

## 4. Desvios e decisões tomadas depois de ver dados (relatar no artigo)

1. **CD04 v1, EM_BRANCO:** página sem texto e sem imagem não vai para o OCR. É um refinamento da regra aprovada, comunicado ao usuário.
2. **V2, rodada 1 invalidada** por instrução ambígua ("texto do corpo"). A rodada 2 usou definições revisadas e rotulagem cega.
3. **V3:** a FCA foi substituída por uma CER independente da ordem, por pareamento de palavras, que é conservadora.
4. **Corte de "OCR aceitável":** CER ≤ 10% em vez de 2%, escolhido depois do piloto com 34 documentos.
5. **Diagnóstico do V3:** títulos com letras separadas inflavam a CER limpa. Verificou-se que o limiar não mudava, e o método foi mantido.
6. **V5:** uma regra para erros de OCR foi fixada antes da auditoria. Letras trocadas isoladas, em palavras reconhecíveis, contam como COMPLETO.
7. **CD05 — refinamentos de implementação, feitos antes de qualquer auditoria** e guiados pela inspeção de unidades da amostra do piloto (34 documentos que também fazem parte da população da V8):
   - a marca `fragmento`;
   - `titulo` também para unidades em maiúsculas e para itens de lista curtos;
   - palavras do título contadas só como alfabéticas;
   - a junção de linha longa de prosa;
   - a marca descritiva `repetida_doc`.

   Comunicados ao usuário na entrega do script. A V8 mede o efeito conjunto.
8. **CD05, S2 — parâmetros não fixados na proposta:**
   - shingles de 5 palavras e limiar de semelhança de 0,5, definidos antes de ver qualquer par;
   - com uma só família na chave, a ligação não exige limiar (conforme a proposta), mas a semelhança fica registrada.
9. **V7:** sorteada entre as unidades repetidas no FII que **não** são padrão entre FIIs, para não sobrepor a V6.
10. **CD05, revisão 1.0.1:** dois ajustes decididos depois de ver a prévia e o diagnóstico das versões, antes de qualquer rotulagem:
    - o rótulo ARQUIVO_TROCADO na V9, que define "ligação certa" para o caso de arquivo enviado por engano;
    - a regra de versão − 1 e status inativo nos casos com mais de uma família candidata.

    Aprovados pelo usuário em 13/11.
11. **CD05 v2, depois da reprovação da V8:**
    - as regras A1–A3 foram desenhadas a partir dos erros da rodada 1;
    - a instrução da pergunta B foi revisada depois de ver os rótulos da rodada 1.

    Para não validar na mesma amostra, a rodada 2 usa amostra nova, com outra semente. O resultado da rodada 1 (0,62) fica publicado e deve ser relatado. Aprovado pelo usuário em 14/11.
12. **CD05 v2, A1 por cobertura (revisão 2.1.0):** decidida depois de ver os dados da prévia e do diagnóstico, e antes de qualquer rotulagem da rodada 2. A prévia mostrou que a A1 aprovada (≥ 3 páginas, sem cobertura) descartava frases do corpo repetidas em poucas páginas. Os limiares de cobertura vêm da implementação de referência do método citado, e não de ajuste aos dados. Aprovada pelo usuário em 14/11.
13. **V8 — separação dos construtos depois da rodagem:** a divisão do resultado em integridade da segmentação e tipo de conteúdo foi feita depois de ver os dados, a partir de uma observação do rotulador. Usa só os rótulos existentes, sem alterá-los. O critério pré-registrado continua reprovado e é relatado como tal. A decisão de levar o tipo de conteúdo para o script 26, em vez de uma v3 com rodada 3, foi aprovada pelo usuário em 14/11.
14. **CD06, exclusão do que o autor já rotulou:** a proposta excluía as 100 unidades da V8. A implementação exclui também as 80 da V6/V7 e todas as unidades com texto igual a uma das 180, porque o autor já julgou essas frases quanto a serem avaliativas (Q3). Decidido antes do sorteio e comunicado ao usuário na entrega. O efeito só foi conhecido na prévia: as 180 unidades têm 148 textos distintos, que se repetem em 7.337 unidades (5,5% da narrativa G1/G2). A cobertura dessa parte está em aberto (seção 3.9).

## 5. Limitações (rascunho)

- **Piloto pequeno:** 20 FIIs. Na escala de 346, os conflitos de identidade exigem decisões registradas.
- **Início da série:** o FNET começa em jun/2016. As semanas anteriores ficam sem documento, e não como sentimento neutro.
- **Limites do OCR:**
  - sem detecção de orientação da página;
  - páginas de gráficos e escaneamentos de baixíssima resolução são rejeitados;
  - 37 documentos continuam sem texto (0,8%).
- **Calibração do limiar:** depende dos tipos de degradação sintética escolhidos. O ponto de corte de Youden estimado empiricamente é variável [fluss2005youden].
- **CER do V3:** conservadora. Palavras unidas ou separadas pelo OCR contam mais de um erro.
- **Texto nativo:** contém títulos com letras separadas, a tratar na limpeza (script 25).
- **Versões:** uma reapresentação (1 de 257) não tem ligação possível, porque a data de referência mudou na correção. Envios com arquivo trocado ficam valendo como safra até a correção, por exemplo um relatório de outro fundo durante 1 dia.
- **Segmentação por regras:** frases cortadas por quebra de página ou de coluna e tabelas com rótulos viram `fragmento` e saem das narrativas. A V8 mede a qualidade.
- **Filtro narrativo (v2):** são regras simples, desenhadas na amostra reprovada, e a validação depende da rodada 2.
  - A A2 perde frases curtas genuínas, com menos de 7 palavras (ex.: "Seguimos otimistas."). Com ela, 29 documentos principais ficam sem nenhuma narrativa (51 → 80).
  - A A1 por cobertura não pega notas repetidas em poucas páginas (ex.: nota de rodapé em 1/3 das páginas) nem margens em documentos de 1 ou 2 páginas.
  - Legendas, itens de garantia e rótulos repetidos continuam na narrativa.
- **V8 reprovada no critério pré-registrado nas duas rodadas** (0,62 e 0,82). A segmentação é íntegra (1,00 e 0,98), mas na v2 cerca de 18% das unidades narrativas (IC de 10% a 31%) são notas de rodapé, itens de lista, definições ou avisos, e não corpo do texto. Até o script 26 separar o tipo de conteúdo, esse texto objetivo dilui a medida de tom.
- **Desenho da instrução da V8:** a pergunta B misturou integridade da segmentação e tipo de conteúdo num rótulo só. A separação foi feita depois da rodagem.
- **Cobertura do padrão-ouro (CD06):** a população exclui 7.337 unidades (5,5%) com texto já rotulado pelo autor nas auditorias do CD05, sobretudo avisos e textos padrão repetidos. A menos que um estrato complementar seja acrescentado, as estimativas do padrão-ouro valem para os outros 94,5%.
- **Calibração com pouco G2:** a amostra simples de 40 frases tem só 5 do G2 (fatos relevantes e comunicados).
- **Rotulador único** nas auditorias V2–V9, o próprio autor. Na V8, as duas rodadas mostraram rótulos que divergem da instrução escrita: itens de lista na rodada 1; "rótulo seguido de frase" na rodada 2.
- **Versões (V9):** 3 de 30 pares ligados eram documentos diferentes (IC de 95% da proporção certa: 0,74–0,97). Nesses casos, a versão anterior deixa de valer cedo demais.
- **Indicador de termos avaliativos:** usado no diagnóstico de seleção, é exploratório e não tem léxico validado.
- **Literatura:** não foi encontrado estudo acadêmico de análise textual de documentos de FIIs brasileiros. A evidência vem de REITs e de divulgação corporativa. O mercado de FIIs é dominado por pessoas físicas [B3, citado em RCF/USP, DOI 10.1590/1808-057x20221667].

## 6. Recursos de PLN em português (levantamento de 11/11/2026)

**Datasets rotulados e de benchmark:**
- notícias da B3 [januario2022; januario2021dados], com 828 notícias rotuladas, CC BY-NC;
- [abilio2026; abilio2026dados], CC BY-NC;
- Financial PhraseBank [malo2014] e a tradução para o português [picanco_fpb_pt];
- tweets [difelippo2025dantestocks];
- léxicos setoriais [desouza2026lexicos].

**Modelos:** BERTimbau [souza2020bertimbau]. O FinBERT-PT-BR tem o modelo público, mas o corpus não foi publicado.

**Notícias:** [santana2019folha] (Folha, CC0 declarada). Os direitos de uso das notícias vão ao orientador.

**Concordância entre anotadores:** kappa de Cohen [cohen1960]. Opcional para a V2, com segundo rotulador.

## 7. Pendências que vão gerar texto no artigo

- Tipo de conteúdo (corpo × nota, item, definição, aviso) e subjetividade no protocolo de anotação do 26, com perguntas separadas (decisão de 14/11).
- Protocolo de anotação 26-A aprovado em 14/11 (seções 3.8 e 3.9). Pendentes:
  - calibração, com A e B separados (sorteio publicado em 14/11; página do segundo anotador enviada);
  - decidir sobre a cobertura dos 7.337 textos já rotulados (limitação ou estrato complementar);
  - revisão 1.1.0 do CD06 (`avaliar-calibracao`, `avaliar` e `consolidar`);
  - reunião de calibração e diretrizes v2;
  - rotulagem principal, concordância, adjudicação e consolidação do padrão-ouro;
  - decidir se a IA entra como terceiro anotador, fora do padrão-ouro.
- Escolha do modelo do 26.
- Revisão do 27.
- Escala para os 346 FIIs: cerca de 30 mil páginas de OCR.
- Notícias e comentários, com propostas próprias.
- P19: auditoria ISIN → CNPJ do script 03.
- P1–P18.
