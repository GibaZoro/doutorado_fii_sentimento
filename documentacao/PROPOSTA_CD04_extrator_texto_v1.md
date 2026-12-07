# Proposta — CD04 v1: extrator de texto dos originais FNET

- Data: 12/11/2026
- Script novo: `scripts/cd04_extrair_texto_fnet.py`
- Entrada: publicação `cd03_v1` e camada bruta `data/text_corpus/raw/fnet/`
- Situação: **aguarda aprovação**. Nada foi alterado no projeto.

## 1. Problema

O CD03 publicou 4.582 originais em D1: 4.576 PDFs e 6 XMLs. O CD02 (script 24 candidato v1.1) só aceita texto já extraído, com o método declarado. Falta a etapa que converte os originais em texto, de forma auditável, e entrega esse texto ao CD02 sem perder a data de disponibilidade nem o vínculo com o FII.

## 2. Fundamento (diagnóstico de 12/11, somente leitura)

Ferramentas usadas: `diag_cd04_perfil_originais.py` sobre os 4.604 originais e uma comparação de extratores numa amostra de 33 PDFs.

### Situação dos documentos

| Classe diagnóstica | Documentos | Observação |
|---|---|---|
| TEXTO | 4.356 (95,1%) | Camada de texto boa |
| SEM_TEXTO | 120 (2,6%) | Escaneados, 734 páginas; 76 são atas de assembleia |
| MISTO | 41 | 274 páginas sem texto, de 648 |
| TEXTO_SUSPEITO | 59 | 37 são tabelas numéricas de "Rentabilidade" (texto correto, pouca prosa); cerca de 20 têm **codificação quebrada**, em que o PDF tem "texto" mas ele sai como lixo |
| XML | 6 | `FormularioPerfil`: formulário estruturado de cadastro, sem prosa |

### Ausência sistemática sem OCR

A codificação quebrada se concentra nos relatórios gerenciais de BNFS11 e EDFO11 em 2018–2019 (14 documentos, provavelmente o mesmo modelo do administrador). Os escaneados se concentram em ABCP11, RBOP11 e RBFM11.

Sem OCR (leitura do texto a partir da imagem da página), esses fundos teriam **lacunas sistemáticas** em certos períodos, e não aleatórias. Isso pode enviesar a análise de sentimento.

### Comparação de extratores

Amostra de 33 PDFs (texto, tabelas, apresentações de PowerPoint, atas; 2016–2026):

| Extrator | Tempo total | Qualidade observada |
|---|---|---|
| **pdfium** (pypdfium2 5.15.2, já instalado) | 0,5 s | Igual ao pypdf e ao pdftotext em volume de texto e palavras funcionais |
| pypdf | 4,7 s | Equivalente |
| pdfplumber | 8,8 s | Junta palavras em alguns layouts; a proporção de palavras funcionais cai, por exemplo, de 0,395 para 0,335 |
| pdftotext (poppler) | 0,8 s | Equivalente, mas é um binário do sistema, fora do ambiente controlado |

Nenhum extrator recupera os PDFs de codificação quebrada.

### Teste de OCR (Tesseract, idioma português, 300 dpi)

O OCR recuperou bem as três páginas testadas: uma ata escaneada de 2017, o relatório do EDFO11 com codificação quebrada e um comunicado escaneado de 2022. O custo ficou entre 1,7 e 3,5 s por página.

### Volume

- 37.686 páginas.
- 65 milhões de caracteres.
- Extração nativa estimada em 3 a 5 minutos.
- OCR das cerca de 1.800 páginas necessárias: cerca de 75 minutos num núcleo de processador.

## 3. Decisões propostas

### E1 — Extrator

O extrator será o **pdfium** (`pypdfium2`), usando o texto nativo do PDF. A versão da biblioteca e a do binário pdfium ficam registradas no manifesto.

### E2 — Unidade de registro

O texto é guardado **por página**. Cada página recebe uma qualidade determinística:

| Qualidade | Regra |
|---|---|
| `VAZIA` | menos de 20 caracteres |
| `CODIFICACAO_SUSPEITA` | letras abaixo de 30% e dígitos abaixo de 30% dos caracteres, ou caracteres de substituição ou de uso privado acima de 5% |
| `TABELA` | dígitos em 30% ou mais e palavras funcionais do português abaixo de 10% |
| `IDIOMA_EN` | palavras funcionais do inglês acima das do português, e em 8% ou mais |
| `OK` | demais casos |

O documento recebe uma `classe_extracao`:
- `OK`;
- `PARCIAL`, quando há páginas vazias ou suspeitas, mas menos da metade;
- `PRECISA_OCR`, quando metade ou mais das páginas são vazias ou suspeitas;
- `ESTRUTURADO`, para XML;
- `ERRO`.

Os limiares são provisórios, calibrados na amostra, e ficam registrados no manifesto.

### E3 — OCR (proposta em duas etapas)

**Etapa 1 (agora):** o CD04 v1 só faz a extração nativa. Ele lista em `cd04_paginas_para_ocr.csv` as páginas que precisam de OCR e nunca preenche o texto que falta com vazio "neutro".

**Etapa 2 (próxima proposta):** um estágio `ocr` com Tesseract em português.

A etapa 2 exige instalar `tesseract-ocr` e `tesseract-ocr-por` no WSL com `sudo apt`. Isso muda o ambiente do sistema, fora do `.venv`, e por isso pede a sua aprovação separada. Com o OCR, o método passa a ser registrado por página, e a versão do texto muda só nas páginas afetadas.

**Recomendo aprovar as duas.** Sem OCR, BNFS11 e EDFO11 ficam sem relatórios em 2018–2019.

### E4 — Entrega ao CD02, sem alterar o CD02

| Campo do CD02 | Valor |
|---|---|
| `title` | `categoria \| tipo` (por exemplo, "Relatórios \| Relatório Gerencial"); o nome do FII fica fora do texto |
| `text` | Páginas `OK` e `TABELA`, separadas por quebra de página |
| `published_at` = `available_at` | `dataEntrega` do FNET em UTC (regra D2 do CD03) |
| `availability_evidence` | "FNET dataEntrega, inventário cd03_v1, id N, versão V" |
| `url` | URL de download do FNET com o id; é a chave única do documento |
| `language` | `pt` |
| `extraction_method` | Por exemplo, `pdfium_texto_nativo_v1` ou `pdfium_texto_nativo_v1+parcial` |
| `artifact_path` | **vazio** |

Por que `artifact_path` fica vazio: o CD02 copia cada original referenciado para a sua publicação, o que duplicaria 3,4 GB por execução, ou cerca de 60 GB na escala completa. A procedência continua garantida pelo id, pelo sha256 do original e pelas tabelas do CD04.

**Vínculo com o FII:** fica em `cd04_documento_fii.parquet` (url/id → FII, CNPJ, status, versão). O CD02 não carrega o FII, e no FNET esse vínculo é determinístico pelo CNPJ. Os scripts 25–27 vão precisar usar essa tabela, o que será tratado na revisão deles.

**Ficam fora da entrada do CD02, mas registrados com o motivo:**
- documentos sem texto utilizável (`PRECISA_OCR` até haver OCR);
- os 6 XML `ESTRUTURADO`;
- documentos majoritariamente em inglês (3).

A seleção de categorias para sentimento **não** é feita no CD04. Ela continua sendo decisão posterior. As tabelas de "Rentabilidade", por exemplo, entram como texto, com a marca `TABELA` nas páginas.

**Fonte do CD02:** o CD04 grava uma entrada sugerida (`cd04_fonte_cd02.yaml`) com `ativo: false`. Ativar essa fonte em `config/fontes_textuais.yaml` será um passo seu, depois de revisar.

### E5 — Locais

- Script: `scripts/cd04_extrair_texto_fnet.py`.
- Publicação em pasta nova: `data/text_corpus/registry/cd04_v1/`.
- A extração é determinística e barata. Por isso não há camada bruta própria: os originais continuam sendo a fonte de verdade.

## 4. Saídas (`cd04_v1/`)

| Arquivo | Conteúdo |
|---|---|
| `cd04_paginas.parquet` | id, página, métricas, qualidade e texto da página |
| `cd04_documentos.parquet` | id, categoria, tipo, status, versão, available_at, FIIs, CNPJs, formato, páginas, classe de extração, idioma, método, sha256 do original e do texto, texto |
| `cd04_documento_fii.parquet` | Vínculo documento × FII × CNPJ |
| `cd04_entrada_cd02.parquet` | Contrato de entrada do CD02 (`local_parquet`) |
| `cd04_fonte_cd02.yaml` | Fonte sugerida, inativa |
| `cd04_paginas_para_ocr.csv` | Páginas `VAZIA` ou `CODIFICACAO_SUSPEITA`, com o motivo |
| `cd04_manifesto.json` | Versões, limiares, sha256 das entradas (manifesto do cd03_v1 e inventário) e das saídas, contagens |

O CD04 segue as mesmas convenções do CD03:
- prévia sem `--write`;
- publicação em pasta nova, nunca sobrescrita;
- `--self-test` offline.

## 5. Testes (self-test)

PDFs sintéticos cobrindo:
- texto normal;
- páginas vazias;
- texto com codificação quebrada;
- tabela numérica;
- página em inglês;
- PDF corrompido;
- XML `FormularioPerfil`;
- documento com dois FIIs;
- versão 2 e status CC;
- original sem entrada no inventário.

Os testes verificam a qualidade por página, a classe do documento, as exclusões com motivo, a lista de OCR e o manifesto.

**Teste de contrato:** a `cd04_entrada_cd02.parquet` sintética é lida pela função `ingest` do próprio CD02 v1.1, importada do projeto apenas para leitura. O teste confere:
- `available_at` conhecido em todas as linhas;
- `extraction_method` preenchido;
- nenhum artefato copiado;
- as colunas exigidas pelos scripts 25–27 presentes.

## 6. Riscos

- **Limiares de qualidade heurísticos.** São revisáveis, e o manifesto os registra.
- **Ordem de leitura em relatórios no estilo PowerPoint** e notas de rodapé misturadas ao corpo do texto. É aceitável para a extração. A segmentação e a remoção de avisos legais repetidos ficam para a etapa de preparo do texto (25/26), não para o CD04.
- **Atualização do pdfium** pode alterar o texto. A versão é fixada pelo lock e registrada; o sha256 do texto permite detectar mudanças.
- **Escala.** Com 346 FIIs, a extração nativa leva cerca de 1 hora; o OCR, cerca de 20 horas num núcleo. Será preciso processar em paralelo e retomar de onde parou, o que fica para depois do piloto.
