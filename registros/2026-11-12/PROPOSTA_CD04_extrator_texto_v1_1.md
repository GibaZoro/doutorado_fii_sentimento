# Proposta — CD04 v1.1: extrator de texto dos originais FNET, revisada com embasamento científico

- Data: 12/11/2026
- Substitui: `PROPOSTA_CD04_extrator_texto_v1.md` (mantida, não apagada)
- Situação: **aguarda aprovação**. Nada foi alterado no projeto.

## 0. O que muda em relação à v1

1. Cada decisão passa a apresentar **opções**, a **evidência** da literatura e a **recomendação**.
2. Entra um **protocolo de validação** (V1–V4), com critérios mensuráveis. A v1 tinha apenas a comparação interna de 33 PDFs, sem referência humana.
3. Entra uma **análise de sensibilidade** prevista para as etapas de sentimento. Ela vai medir se os documentos com OCR ou os trechos de tabela mudam os resultados.

**Sobre as fontes, seguindo a prioridade pedida:**
- No periódico *Information Sciences* (Elsevier), encontrei um artigo pertinente ao pipeline de sentimento (Gao et al., 2022), usado na seção 4. Não encontrei nesse periódico artigo sobre extração de texto de PDF ou OCR.
- Para essas decisões, usei:
  - outros periódicos da Elsevier: *Information Processing & Management* e *International Review of Financial Analysis*;
  - outros periódicos relevantes: *Natural Language Engineering* (Cambridge), *Accounting and Business Research* (Taylor & Francis), *Journal of Accounting Research* (Wiley) e *Biometrika*;
  - anais de conferências da área (JCDL, ICDAR, iConference, ICAART, TREC).
- **Preprints sem revisão por pares** estão marcados como tal.

As referências completas estão em `referencias_cd04.bib`.

## 1. Problema e evidência local

Problema e diagnóstico continuam os da v1, seções 1 e 2:
- 4.576 PDFs e 6 XMLs;
- 95,1% com texto nativo bom;
- 120 escaneados;
- cerca de 20 com codificação quebrada, concentrados em BNFS11 e EDFO11 em 2018–2019;
- pdfium tão bom quanto pypdf e pdftotext na amostra, e 10 vezes mais rápido.

## 2. Decisões, opções e evidência

### E1 — Como extrair o texto

| Opção | Evidência | Avaliação |
|---|---|---|
| **A. Texto nativo, extrator baseado em regras (pdfium)** | Numa comparação de 10 extratores em 6 categorias de documentos (DocLayNet), PyMuPDF e pypdfium2 superaram os demais, com F1 acima de 0,95 em relatórios financeiros (Adhikari & Agarwal, 2025, *preprint*). Para PDFs nascidos digitais, extratores por regras são eficientes (idem). Na nossa amostra, o pdfium empatou com pypdf e pdftotext e foi o mais rápido. | **Recomendada** |
| B. Ferramentas para artigos científicos (GROBID, CERMINE, Nougat) | Avaliadas em artigos acadêmicos; o GROBID lidera em metadados e referências (Meuschke et al., 2023). Nougat só se destaca em documentos científicos e patentes (Adhikari & Agarwal, 2025). | Domínio diferente do nosso |
| C. OCR em todas as páginas, para ter um processo uniforme | Erros de OCR prejudicam de forma consistente tarefas de PLN posteriores (van Strien et al., 2020; Hamdi et al., 2023). | Pior que o texto nativo quando este existe |
| D. Extração com estrutura do documento (seções narrativas × tabelas) | Em relatórios anuais em PDF, a recuperação das seções narrativas passou de 95% de acerto em validação manual, e o método foi adaptado para relatórios em português (El-Haj et al., 2020). | Útil na etapa de preparo do texto (25/26), não no CD04 |

**Escolha recomendada:** A, com as validações V1 e V2. Benchmarks clássicos mostram que nenhum extrator é perfeito e que erros de ordem de leitura, palavras faltantes e palavras espúrias precisam ser medidos (Bast & Korzen, 2017).

### E2 — Qualidade de cada página

| Opção | Evidência | Avaliação |
|---|---|---|
| **A. Regras transparentes** (proporção de letras, dígitos, caracteres anômalos e palavras funcionais) | As regras de detecção de "lixo" em texto de OCR usam proporções desse tipo, como alfanuméricos sobre pontuação (Taghva et al., 2001; Kulp & Kontostathis, 2007). | **Recomendada**, com limiares validados em V4 |
| B. Classificador treinado (modelo de linguagem ou aprendizado supervisionado) | Exige rótulos que ainda não temos. | Possível evolução, se V4 mostrar regras insuficientes |

### E3 — Páginas sem texto ou com codificação quebrada

| Opção | Evidência | Avaliação |
|---|---|---|
| A. Não fazer OCR e excluir essas páginas | A falta se concentra em fundos e períodos específicos. É ausência que depende do próprio processo (*missing not at random*, Rubin, 1976), e inferir sem tratá-la pode enviesar. | Rejeitada |
| **B. OCR com Tesseract**, só nas páginas marcadas, com método registrado por página e qualidade medida (V3) | O Tesseract é aberto e documentado (Smith, 2007). O impacto do ruído de OCR depende da tarefa: a recuperação de informação tolera erros moderados (Taghva et al., 1996; Ghosh et al., 2016), mas reconhecimento de entidades e outras tarefas sofrem mais (Hamdi et al., 2023; van Strien et al., 2020). Por isso, medir e marcar. | **Recomendada** |
| C. OCR comercial ou por modelos de linguagem em nuvem | Não reproduzível offline, com custo, e conflita com o princípio de fontes auditáveis. | Rejeitada |

A recomendação mantém as duas etapas da v1:
1. **CD04 v1:** extração nativa, mais a lista de páginas para OCR.
2. **Estágio OCR:** proposta seguinte, que depende de instalar `tesseract-ocr` e `tesseract-ocr-por` com `sudo apt`.

### E4 — Entrega ao CD02

A entrega ao CD02 continua como na v1, sem alterar o CD02:
- disponibilidade = `dataEntrega` do FNET, com evidência;
- URL do FNET como chave;
- `artifact_path` vazio;
- vínculo com o FII em tabela própria.

**Fundamento:** em análise textual de finanças, a extração é uma das principais fontes de imprecisão, e a replicabilidade precisa ser garantida (Loughran & McDonald, 2016). Por isso, o método, a versão das bibliotecas e o sha256 de cada original e de cada texto ficam registrados.

A literatura também separa as fontes de sentimento: divulgações das empresas, mídia e internet (Kearney & Liu, 2014). Isso apoia a decisão já tomada de tratar os documentos do FNET separadamente das notícias.

## 3. Protocolo de validação

| Código | O que mede | Como | Critério ou saída |
|---|---|---|---|
| **V1** | Concordância entre extratores independentes | Em todas as páginas: F1 de palavras entre o texto do pdfium e o do pypdf. Os dois já estão instalados. Métricas baseadas em palavras e distâncias de edição são usuais nos benchmarks (Bast & Korzen, 2017; Meuschke et al., 2023). | Distribuição por categoria. Páginas com F1 abaixo de 0,90 entram como candidatas na amostra V2. |
| **V2** | Fidelidade do texto ao documento, com referência humana | Amostra de 60 páginas: 30 sorteadas e estratificadas por categoria, mais 30 entre as de menor concordância em V1. Você compara o texto extraído com a página do PDF e rotula: completo / falta texto / ordem trocada / lixo. É o mesmo tipo de validação manual por amostra usado por El-Haj et al. (2020). | Proporção de "completo", com intervalo de Wilson de 95%, para as páginas sorteadas. O CD04 gera a planilha de auditoria. Uma segunda rotulagem pelo orientador numa subamostra permitiria medir a concordância (kappa), o que é opcional. |
| **V3** | Qualidade do OCR neste gênero de documento | 50 páginas com texto nativo bom são transformadas em imagem a 300 dpi e passam pelo OCR. O texto nativo serve de referência, de modo análogo ao re-OCR de imagens limpas em Hamdi et al. (2019). | Taxa de erro de caracteres (CER) e de palavras (WER), mediana e p90. Fica no estágio OCR, na próxima proposta. |
| **V4** | Acerto das marcas de qualidade (E2) | Nas 60 páginas de V2: precisão e revocação das marcas `VAZIA` e `CODIFICACAO_SUSPEITA` em relação aos rótulos manuais. | Se a revocação ficar abaixo de 0,9, ajustar os limiares e registrar o ajuste. |

Custo estimado:
- V1 roda dentro do CD04 e acrescenta de 10 a 15 minutos.
- V2 exige cerca de 1 hora de conferência manual sua.
- V4 sai de V2 sem esforço adicional.

## 4. Para as etapas seguintes (sentimento)

- **Análise de sensibilidade:** os resultados de sentimento devem ser estimados com e sem documentos que passaram por OCR, e com e sem páginas `TABELA`. A literatura mostra que o efeito do ruído de OCR depende da tarefa (van Strien et al., 2020).
- **Referência do *Information Sciences* para o pipeline de sentimento:** Gao et al. (2022) constroem índices de sentimento de notícias por provedor, com o dicionário de Loughran-McDonald, e os combinam por pesos para prever o movimento de um índice de ações. É uma referência pertinente para as abordagens A1 (léxico) e para a agregação por fonte. Não é usada no CD04.

## 5. Saídas, testes e riscos

As saídas, os testes e os riscos da v1 continuam valendo. Acréscimos:

**Novas saídas:**
- `cd04_concordancia_paginas.parquet` (V1);
- `cd04_auditoria_v2.csv`, a planilha das 60 páginas, com id, página, caminho do original e texto extraído, e uma coluna para o seu rótulo.

**Manifesto:** registra a semente do sorteio de V2 e os limiares de E2.

**Novos testes:** F1 de palavras em casos conhecidos, com texto idêntico, texto com palavras faltando e texto com ordem trocada, e reprodutibilidade do sorteio de V2.
