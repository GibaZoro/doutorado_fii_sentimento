# Registro metodológico para o artigo — corpus textual de FIIs (doutorado)

- **Atualizado em:** 13/11/2026 (encerramento: prévia do CD05 e diagnóstico das versões)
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

| Etapa | Função | Situação (13/11/2026) | Publicação |
|---|---|---|---|
| CD01 | Cadastro de identidades dos FIIs (ticker, ISIN, CNPJ) | Concluída (09/11) | `cd01_v1` |
| CD02 v1.1 | Ingestão textual canônica (candidata ao 24) | Fonte `fnet_cd04_v2` configurada (13/11); prévia testada na amostra do piloto | — |
| CD03 v1.3 | Coletor FNET (inventário e originais) | Concluída (11/11) | `cd03_v1` |
| CD04 v1 | Extração do texto nativo dos PDFs | Concluída (12/11) | `cd04_v1`, `cd04_v1_auditoria_r2` |
| CD04 v2 | OCR das páginas sem texto | Concluída (12–13/11) | `cd04_v2`, `cd04_v2_auditoria_v5` |
| CD05 | Seleção para sentimento, versões e segmentação em frases | Revisão 1.0.0 instalada (13/11); prévia feita; revisão 1.0.1 aprovada, a implementar | — |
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

**Revisão 1.0.1, aprovada em 13/11 e a implementar:**
- **V9:** novo rótulo ARQUIVO_TROCADO, que conta como ligação certa. O painel da V9 passa a mostrar os metadados do FNET.
- **Mais de uma família candidata:** a regra passa a ser, em ordem:
  1. ficam só as famílias cuja última versão é a versão − 1;
  2. se uma única delas está inativa (IC), liga a ela;
  3. senão, vale a semelhança ≥ 0,5.

  A ligação passa a usar o controle de versões da fonte primária antes da heurística de texto [croushore2001realtime]. Não foi encontrado artigo específico sobre ligar reapresentações de documentos regulatórios.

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

- Execução do CD05 e auditoria V6–V9.
- Protocolo de anotação, antes do script 26.
- Escolha do modelo do 26.
- Revisão do 27.
- Escala para os 346 FIIs: cerca de 30 mil páginas de OCR.
- Notícias e comentários, com propostas próprias.
- P19: auditoria ISIN → CNPJ do script 03.
- P1–P18.
