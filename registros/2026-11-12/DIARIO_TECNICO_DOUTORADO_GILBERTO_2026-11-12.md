# DIÁRIO TÉCNICO — DOUTORADO_GILBERTO

**Data:** 12/11/2026 (quinta-feira). Registro de encerramento do dia.

**Frente:** dataset de sentimentos. O dia cobriu:
- o diagnóstico dos originais do FNET;
- o extrator de texto CD04 v1;
- as auditorias V2 e V4;
- a instalação do Tesseract;
- o CD04 v2, com OCR, publicado.

**Estado:**
- A publicação `cd04_v2` foi concluída. Ela entrega 4.535 documentos de texto prontos para o CD02.
- A auditoria V5, das páginas lidas pelo OCR, foi preparada e fica para 13/11.
- **Nenhum script 00–27 foi alterado.** O CD02 não foi executado com `--write`.
- Novo script: `scripts/cd04_extrair_texto_fnet.py`. Passou pela v1, pela revisão 1.0.1 e pela v2 (revisão 2.0.0). Cada versão foi proposta antes, e a instalação dependeu do self-test.
- O sistema recebeu o Tesseract via apt. O `.venv_gilberto` não recebeu nenhum pacote novo.

## 1. Decisões do usuário nesta data

1. **Diretriz permanente para propostas.** Escolher sempre a opção cientificamente mais confiável. Cada proposta apresenta opções embasadas em artigos, nesta ordem de prioridade:
   - periódico *Information Sciences*;
   - outros periódicos da Elsevier;
   - outras revistas relevantes.

   Dizer quando um nível não tem artigo pertinente e marcar os preprints. A diretriz foi registrada na memória do Projeto e no documento `claude/estado_corpus_textual.md`.
2. **Proposta CD04 v1.1 aprovada**, com resposta "ok".
3. **CD04 v1 e revisão 1.0.1 instalados.** A aprovação se deu pela execução dos blocos de instalação.
4. **Rodada 1 da auditoria V2 invalidada.** Foi feita a rodada 2, com definições revisadas (seção 3.4).
5. **Proposta CD04 v2 (OCR) aprovada,** com a frase "A proposta do OCR aprovada." Isso inclui a mudança no ambiente do sistema: `tesseract-ocr` e `tesseract-ocr-por`.
6. **CD04 v2 (revisão 2.0.0) instalado.** A aprovação foi pela execução. Antes, o usuário foi informado do desvio na métrica do V3 e do corte escolhido depois do piloto (seção 5.2).
   - O usuário perguntou se não eram poucas páginas aceitas. Depois da análise, decidiu seguir.
   - O usuário recusou incluir na V5 um grupo de páginas rejeitadas: "não precisa dessa v5 agora".
7. **A auditoria V5 fica para 13/11** e é o primeiro passo da retomada.

## 2. Diagnóstico dos originais (somente leitura)

**Script:** `diag_cd04_perfil_originais.py`, sha256 1e977d11608a9f14e3e6bcc6f903dfe7ea87706831e5a5cdc09f447efd5aa383. Gravou apenas fora do projeto, em `registros/2026-11-12/diag_cd04/`.

**Originais:**
- 4.604 originais no total: 4.582 atribuídos (4.576 PDFs e 6 XMLs) e 22 não atribuídos.
- Classes de diagnóstico: TEXTO 4.356; TEXTO_SUSPEITO 59; MISTO 41; SEM_TEXTO 120; XML 6.

**Páginas:**
- 37.686 no total.
- Por PDF: mediana de 3, percentil 95 de 27, máximo de 722.
- Perfil com o pdfium: mediana de 0,015 s por PDF. Nenhum erro de abertura.

**SEM_TEXTO:**
- Por categoria: Assembleia 76; Atos 17; Relatórios 15; Comunicado 7; Fato Relevante 5.
- Aparece em todos os anos de 2016 a 2026.

**Outros achados:**
- Produtores dos PDFs: em maioria Microsoft Word e PowerPoint. "Microsoft: Print To PDF" aparece em 269.
- Os 6 XMLs são `FormularioPerfil`, estruturados e sem prosa.
- Comparação de extratores em 33 PDFs:
  - pdfium foi tão bom quanto pypdf e pdftotext, e mais rápido;
  - pdfplumber junta palavras;
  - nenhum extrator recupera a codificação quebrada, concentrada em BNFS11 e EDFO11 em 2018–2019.

## 3. CD04 v1 — extrator de texto

### 3.1 Proposta v1.1

Arquivos: `documentacao/PROPOSTA_CD04_extrator_texto_v1_1.md` e `referencias_cd04.bib`.

**Extração:**
- **E1** — texto nativo por página, com o pdfium.
- **E2** — qualidade de cada página por regras transparentes: VAZIA, EM_BRANCO, CODIFICACAO_SUSPEITA, TABELA, IDIOMA_EN ou OK. Com base nisso, cada documento recebe uma classe: OK, PARCIAL, PRECISA_OCR, VAZIO, ESTRUTURADO, ERRO ou SEM_ORIGINAL.
- **E3** — a v1 não faz OCR. As páginas sem texto vão para uma lista de OCR e nunca viram texto vazio "neutro".
- **E4** — entrada do CD02 (`local_parquet`):
  - `artifact_path` vazio;
  - `available_at` = `published_at` = `dataEntrega` em UTC, com evidência por linha;
  - o vínculo com o FII fica em tabela própria (`cd04_documento_fii.parquet`).

**Validação:**
- **V1** — F1 de palavras entre pdfium e pypdf.
- **V2** — auditoria manual de 60 páginas: 30 sorteadas e 30 de baixa concordância.
- **V4** — precisão e revocação das marcas de qualidade.

**Refinamento da implementação, comunicado ao usuário:** uma página sem texto e sem objeto de imagem é EM_BRANCO. Ela não vai para o OCR nem conta na classe do documento.

### 3.2 Versões do script

| Versão | sha256 | Mudança | Local |
|---|---|---|---|
| v1 | 19e1b7516eaca4f6f3d8764d55b8afb10c6bc62e826ec0346f2c1a5fe543e61c | Estágios `extrair` e `avaliar` | `archive/CD04_R01_20261112/` |
| r1.0.1 | 97a626639576cf893274ecace6e0d50735754f13d901129c1018863fc0143097 | `avaliar` aceita o CSV salvo pelo Excel em português (`;`, Windows-1252) e confere a planilha rotulada contra a publicada | `archive/CD04_R02_20261112/` |
| v2 (r2.0.0) | 207e25d2d7272ea3c936dd5563ad95ee9e2e6e858b3bede79170e11a234183ed | Estágio `ocr` e avaliação da V5 | `scripts/` (vigente) |

### 3.3 Publicação `cd04_v1`

**Documentos:** 4.582 em D1.

| Classe | Documentos |
|---|---|
| OK | 4.181 |
| PARCIAL | 241 |
| PRECISA_OCR | 154 |
| ESTRUTURADO | 6 |

Idioma: 4.572 em português e 4 em inglês.

**Páginas:** 37.686.

| Qualidade | Páginas |
|---|---|
| OK | 34.980 |
| TABELA | 894 |
| IDIOMA_EN | 146 |
| VAZIA | 1.501 |
| CODIFICACAO_SUSPEITA | 127 |
| EM_BRANCO | 38 |

- Páginas para OCR: **1.628**.
- **V1:** F1 mediano de 1,0. Ficaram abaixo de 0,90 917 páginas.
- **Entrada no CD02:** 4.418 documentos e 62,8 milhões de caracteres. Ficaram de fora 154 por PRECISA_OCR, 6 ESTRUTURADO e 4 em inglês.

**sha256:**
- manifesto `ed540b676ec5415c18eada9d0e860b72b6d704d77c9efda586a46aa5120d9afd`
- `cd04_documentos.parquet` 9e8163db…
- `cd04_paginas.parquet` 56d2429f…
- `cd04_documento_fii.parquet` 5622a176…

### 3.4 Auditorias V2 e V4

**Rodada 1 — INVALIDADA.**
- A instrução "texto do corpo" era ambígua. Páginas das quais o CD04 extraiu centenas ou milhares de caracteres acabaram marcadas como "sem texto".
- Resultado, não usado: proporção de COMPLETO 0,4333 e revocação 0,8333.
- A publicação `data/text_corpus/registry/cd04_v1_auditoria/` foi mantida, não apagada. Ela fica como registro da rodada invalidada.

**Rodada 2.**
- Definição revisada: "texto visível" é tudo o que uma pessoa leria na página.
- A rotulagem foi feita numa página HTML que esconde a marca automática (rotulagem cega) e avisa quando o rótulo é incoerente.
- **V2:** 26 de 30 sorteadas COMPLETO, proporção 0,8667, intervalo de Wilson de 95% de 0,703 a 0,947. Entre as páginas com texto visível, 96% saíram completas.
- **V4:** revocação de 0,9167, acima do critério de 0,9, então os limiares E2 foram mantidos sem ajuste depois dos resultados. Precisão de 0,7586.
- Publicação: `data/text_corpus/registry/cd04_v1_auditoria_r2/`.
- **Opcional, sem decisão:** uma segunda rotulagem independente, pelo orientador, para calcular o kappa de Cohen.

## 4. Ambiente — Tesseract (mudança no sistema, fora do `.venv`)

- Registros em `logs/ambiente/tesseract_20261112/`: apt, dpkg antes e depois, ensaio e versões.
- O ensaio com `apt-get install -s` não removeria nenhum pacote.
- Foram adicionados 9 pacotes:
  - tesseract-ocr 5.3.4-1build5;
  - libtesseract5 5.3.4-1build5;
  - liblept5 1.82.0-3build4;
  - tesseract-ocr-por, -eng e -osd 1:4.1.0-2;
  - libarchive13t64 3.7.2-2ubuntu0.9;
  - libgif7 5.2.2-1ubuntu1.2;
  - libwebpmux3 1.3.2-0.4build3.
- Tesseract 5.3.4 com leptonica 1.82.0. Idiomas disponíveis: eng, osd e por.
- `por.traineddata`: sha256 c4932b937207a9514b7514d518b931a99938c02a28a5a5a553f8599ed58b7deb. O arquivo é idêntico ao do ambiente de teste do Claude.

## 5. CD04 v2 — OCR

### 5.1 Proposta aprovada

Arquivo: `documentacao/PROPOSTA_CD04_v2_ocr.md`, com `referencias_cd04_ocr.bib`.

- **O1** — Tesseract 5 local com o modelo `por`, chamado por subprocesso.
- **O2** — página renderizada do próprio PDF a 300 dpi, usando a binarização interna do Tesseract.
- **O3** — o texto é aceito se as regras E2 derem OK ou TABELA e se a confiança média for pelo menos o limiar calibrado no V3. Caso contrário, a página fica OCR_REJEITADO e o texto é guardado.
- **O4** — validações:
  - **V3:** CER mediana ≤ 2% na condição limpa;
  - **V5:** proporção de COMPLETO ≥ 0,80.
- **O5** — ambiente, conforme a seção 4.
- **O6** — nova publicação `cd04_v2`, sem alterar a `cd04_v1`.

### 5.2 Decisões de implementação

Estão em `documentacao/ADENDO_CD04_v2_implementacao.md`, sha256 c4d4c9354d09fdb3dbca5642ed98297a5747a57b674cfc8a354cf7b6c1a6120d.

1. **Métrica do V3 — desvio da proposta.** A FCA de Clausner et al. (2020) testa 768 combinações de coeficientes e é inviável em Python puro sem pacote novo.
   - Foi implementada uma CER que ignora a ordem de leitura, calculada por pareamento de palavras.
   - Ela é conservadora: pode superestimar o erro, nunca subestimar.
   - O F1 de palavras também é informado.
   - O critério de 2% foi mantido.
2. **Páginas do V3:** qualidade OK, nenhum objeto de imagem, pelo menos 200 caracteres e F1 entre pdfium e pypdf de pelo menos 0,90. Amostra estratificada por categoria, com semente fixa.
3. **Degradações sintéticas** para calibrar o limiar, como em Hamdi et al. (2019) e Hegghammer (2022):
   - baixa resolução, a 100 dpi;
   - desfoque de 2 px;
   - sal e pimenta em 3% dos pixels;
   - uma combinação, com 150 dpi, desfoque, ruído, sal e pimenta e JPEG com qualidade 40.
4. **Regra do limiar — escolhida depois de um piloto.**
   - Execução aceitável: CER ≤ 10%. Segundo Holley (2009), abaixo de 90% de acurácia o OCR é "ruim".
   - O limiar é o ponto que maximiza o J de Youden (Youden, 1950; Fluss et al., 2005).
   - A versão anterior usava CER ≤ 2%, o "OCR bom". Foi testada num piloto com 34 documentos reais e 285 páginas:

     | Corte | Limiar | Páginas aceitas |
     |---|---|---|
     | CER ≤ 2% | 94 | 9 |
     | CER ≤ 10% | 83 | 68 |

   - Com CER ≤ 2%, até uma ata legível, com confiança 93,97, foi rejeitada.
   - Os registros do piloto estão em `logs/audits/cd04_v2_20261112/piloto_cd04_v2/`.
5. **V5:** instruções da rodada 2, mais uma regra fixada antes da auditoria. Letras trocadas isoladas, em palavras que continuam reconhecíveis, contam como COMPLETO. Trocas que deixam a palavra irreconhecível contam como LIXO.

**Referências novas:** Holley (2009), *D-Lib Magazine*; Youden (1950), *Cancer*; Fluss, Faraggi e Reiser (2005), *Biometrical Journal*. Nenhuma foi encontrada no *Information Sciences* nem na Elsevier. Arquivo `referencias_cd04_ocr.bib`, sha256 ebe99d71….

### 5.3 Testes

**Self-test:**

| Ambiente | Resultado |
|---|---|
| Ambiente de teste do Claude (Tesseract e modelo idênticos ao do projeto) | APROVADO; OCR completo; limiar sintético 85 |
| VM do espelho (Python 3.10, pandas 2.3.3, sem `por`) | APROVADO; OCR pulado com aviso |
| Projeto (`--root .`) | APROVADO; mesmo limiar de 85, o que confirma a reprodutibilidade entre máquinas |

O self-test cobre:
- as funções de CER, aceitação, Youden e degradação (determinística);
- PDF escaneado, PDF misto, página só com gráfico e letra miúda;
- que a `cd04_v1` fica intacta, conferida por sha antes e depois;
- o contrato do CD02 com a entrada da v2;
- a reprodutibilidade do OCR, conferida com a mesma imagem;
- a avaliação da V5.

**Regressão:** o estágio `extrair` da v2 gera as mesmas tabelas da versão anterior na amostra do piloto.

**Instalação:** a r1.0.1 foi para `archive/CD04_R02_20261112/`. O adendo e a bibliografia foram para `documentacao/`. Os registros ficaram em `logs/audits/cd04_v2_20261112/`.

### 5.4 Prévia (`--limite 40`)

- V3 APROVADO.
- CER mediana limpa: 0,01364. Limiar: 87.
- 38 de 40 páginas aceitas.

### 5.5 Diagnóstico do V3

**Script:** `diag_cd04_v3.py`, sha256 ec3899cb0b347233b60daa52074cef790252473fa0fd82540d1c019adcc16551. Somente leitura.

O diagnóstico repetiu o limiar 87 e a CER de 0,01364 com 12 processos, contra 4 da prévia. O número de processos não muda o resultado.

**Páginas limpas com CER acima de 10%:** foram 10.
- 6 com títulos de letras separadas no texto nativo. Exemplos: "P E R G U N T A S  F R E Q U E N T E S" nos relatórios do KISU11 e "A T I V O S…" num comunicado do TRXF11.
  - Em 4 delas, o OCR leu corretamente, com confiança de 82 a 92. O erro é da referência.
  - As outras 2 também têm gráfico e confiança de cerca de 49.
- 2 com gráficos, em que o OCR lê ruído gráfico. Confiança de 55 e 80.
- 1 com tabela cujo texto nativo traz um texto de link que não aparece na imagem. Confiança de 82.
- 1 com carimbo DocuSign, que existe na imagem mas não no texto nativo. Confiança de 93.

**Efeito no limiar:** sem as 6 páginas de letras separadas, o limiar continua 87. O J de Youden sobe de 0,56 para 0,71, e a CER mediana limpa cai para 0,9%.

**Decisão:** nenhuma mudança de método.

### 5.6 Execução completa e publicação `cd04_v2`

- **Comando:** `--estagio ocr --write --workers 12`.
- **V3:** resultado idêntico ao da prévia. É a terceira repetição com o mesmo resultado.
  - APROVADO, com CER mediana limpa de 0,01364.
  - Limiar 87: sensibilidade 0,80, especificidade 0,76, J de 0,558.
  - Spearman entre confiança e CER: −0,79.
- **OCR:** 1.628 páginas em 488 s.

| Resultado | Páginas |
|---|---|
| Aceitas (834 OK, 2 TABELA) | 836 |
| Rejeitadas por confiança abaixo do limiar | 609 |
| Rejeitadas por qualidade VAZIA | 180 |
| Rejeitadas por qualidade IDIOMA_EN | 3 |
| Erros | 0 |

**Documentos:**

| Classe | v1 | v2 |
|---|---|---|
| OK | 4.181 | 4.269 |
| PARCIAL | 241 | 270 |
| PRECISA_OCR | 154 | 37 |
| ESTRUTURADO | 6 | 6 |

**Entrada no CD02:**
- Passou de 4.418 para **4.535** documentos.
- Desses, **164** têm texto de OCR. Eles ficam marcados com `extraction_method` igual a `cd04_v2_pdfium_nativo+ocr` e com `com_ocr`.
- Caracteres: 64,6 milhões, dos quais 1,72 milhão (2,7%) vêm do OCR.

**Páginas aceitas por categoria:**

| Categoria | Aceitas |
|---|---|
| Assembleia | 319 de 460 |
| Atos | 246 de 274 |
| Aviso aos Cotistas | 1 de 2 |
| Comunicado | 17 de 21 |
| Fato Relevante | 9 de 11 |
| Outras Informações | 0 de 4 |
| Relatórios | 244 de 856 |

**Publicação:** `data/text_corpus/registry/cd04_v2/`.
- Manifesto sha256 05d13d8488e15a54eeeb9da537ba8c1c32526d575e91a8ce46e41ee2aef89c22.
- `cd04_entrada_cd02.parquet` acd4d2d9…
- `cd04_documento_fii.parquet` 6ecce16a…
- `cd04_documentos.parquet` e789076d…
- `cd04_paginas_ocr.parquet` 5bcc51d3…
- `cd04_auditoria_v5.csv` 026363f2…
- A fonte sugerida para o CD02, `cd04_fonte_cd02.yaml` (`fnet_cd04_v2`), está **inativa**.

### 5.7 Análise das 792 rejeições

- **Concentração:** estão em 307 documentos, mas só o documento 43071 tem 205.
  - É um documento de 722 páginas com anexo escaneado em preto e branco puro (JBIG2), a cerca de 52 dpi.
  - Na tela é legível, mas o OCR devolve texto com muitos erros.
  - No piloto, foram testados desfoque, binarização de Sauvola (`thresholding_method=2`) e 600 dpi. A confiança subiu de cerca de 45 para cerca de 58, mas o texto continuou ruim.
- **Relatórios:** 561 das 612 rejeitadas eram páginas só de imagem.
  - 143 não têm texto nenhum: fotos e gráficos.
  - As demais são gráficos e infográficos com rótulos, com mediana de cerca de 970 caracteres.
- **Por classe do documento:**
  - 687 rejeitadas pertencem a documentos PARCIAL, que já entram no CD02;
  - 105 pertencem aos 37 documentos PRECISA_OCR.
- **Custo da regra:** 161 páginas foram rejeitadas com confiança entre 80 e 87. Pelo piloto, a maioria é tabela legível.

## 6. Incidentes e correções

1. **`avaliar` rodado sem rótulos.** A salvaguarda recusou a execução, com a mensagem de rótulos ausentes. Foi criada a página HTML de rotulagem.
2. **CSV salvo pelo Excel em português** (`;` e Windows-1252). Resolvido na revisão 1.0.1.
3. **Rodada 1 da V2 invalidada** por instrução ambígua (seção 3.4).
4. **Primeira regra do limiar** (CER ≤ 2%) rejeitava páginas legíveis no piloto. Foi trocada antes da entrega e informada ao usuário (seção 5.2).
5. **Métrica do V3:** desvio da FCA, informado ao usuário (seção 5.2).

## 7. Observações para as etapas seguintes

- **Títulos com letras separadas no texto nativo** (KISU11, TRXF11 e outros) entram no CD02 como letras soltas. Tratar na limpeza do texto, no script 25.
- Os scripts 25–27 devem usar `cd04_documento_fii.parquet` para o vínculo com o FII.
- **Análise de sensibilidade nas etapas de sentimento:**
  - com e sem documentos com OCR (`com_ocr`, `frac_chars_ocr`);
  - com e sem páginas TABELA;
  - os 37 documentos que continuam PRECISA_OCR ficam como dado ausente, não como neutros.
- **Notícias e comentários:** o CD04 é específico de PDF. Valem para todas as fontes:
  - fonte auditável;
  - original guardado com sha256;
  - `available_at` com evidência;
  - manifesto e publicação sem sobrescrita;
  - critérios fixados antes de ver os resultados;
  - o contrato do CD02;
  - o vínculo com o FII em tabela própria.

  Passos próprios dessas fontes, cada um com proposta própria:
  - remoção de *boilerplate* e deduplicação, no caso das notícias;
  - spam, robôs e anonimização (LGPD), no caso dos comentários.

## 8. Pendências e ordem de retomada

1. **Auditoria V5, primeiro passo de 13/11.**
   - Abrir `registros/2026-11-12/auditoria_cd04_v5/auditoria_cd04_v5.html` e rotular as 30 páginas.
   - Baixar `cd04_auditoria_v5_rotulada.csv`.
   - Rodar `--estagio avaliar --planilha v5 --auditoria <csv>`: primeiro em prévia, depois com `--write`.
   - Critério: proporção ≥ 0,80.
   - Se reprovar, a escolha entre as opções O1-B, O1-C e O2-B volta para aprovação.
2. **Depois da V5:** proposta de ativação da fonte `fnet_cd04_v2` no CD02 e de seleção para sentimento dentro de D1 (texto opinativo × institucional).
3. Kappa da auditoria V2, com segundo rotulador, se o usuário decidir fazer.
4. Direitos das notícias, para levar ao orientador; registro de datasets candidatos.
5. Protocolo de anotação, antes do script 26.
6. P19: auditoria ISIN → CNPJ do script 03.
7. P1–P18.
8. Cópia de segurança de `data/text_corpus/raw/` fora do WSL.
9. **Escala para os 346 FIIs.** Extrapolação do piloto: cerca de 30 mil páginas de OCR, ou cerca de 2,5 h com 12 processos.

## 9. Estado de encerramento

**Confirmado:**
- CD04 v1 publicado (`cd04_v1`).
- Auditorias V2 e V4 aprovadas na rodada 2 (`cd04_v1_auditoria_r2`).
- Tesseract instalado e registrado.
- CD04 v2 aprovado nos self-tests e publicado (`cd04_v2`), com V3 aprovado.
- Kit da V5 pronto.

**Não realizado:**
- auditoria V5;
- ativação da fonte no CD02;
- execução do CD02 com `--write`;
- anotação;
- classificação de sentimento;
- qualquer alteração nos scripts 00–27.

**Ponto de retomada:** rotulagem da V5.
