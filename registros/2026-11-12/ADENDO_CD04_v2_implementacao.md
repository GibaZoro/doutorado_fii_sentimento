# Adendo — CD04 v2: decisões de implementação do OCR

- Data: 12/11/2026
- Complementa: `PROPOSTA_CD04_v2_ocr.md`, aprovada em 12/11/2026
- Script: `scripts/cd04_extrair_texto_fnet.py`, revisão 2.0.0, estágio `ocr`
- Situação: **aguarda aprovação**. A aprovação acontece ao instalar o script.

A proposta deixou alguns pontos em aberto para a implementação. Este adendo registra como cada um foi resolvido, além de **um desvio** (item 1) e **uma escolha feita depois de um piloto** (item 4).

## 1. Métrica de erro do V3 (desvio da proposta)

**O que a proposta dizia:** usar a *flexible character accuracy* (FCA; Clausner et al., 2020).

**Por que não foi possível:** a FCA testa 768 combinações de coeficientes, cada uma com comparações de trechos por janela deslizante. Em Python puro, sem instalar pacote novo, isso fica inviável para 250 páginas inteiras.

**O que foi implementado:** uma taxa de erro de caracteres (CER) que também não depende da ordem de leitura, calculada por pareamento de palavras:
- palavras idênticas formam par sem custo;
- as palavras restantes são pareadas pela maior economia em distância de edição;
- o que sobra conta como remoção ou inserção;
- espaços não contam;
- antes da comparação, o texto é normalizado (NFKC, aspas e traços tipográficos, hífen opcional).

Todo pareamento é um roteiro de edição válido. Por isso o resultado é **conservador**: pode superestimar o erro, nunca subestimar. O exemplo típico é o OCR juntar ou separar palavras, o que conta mais de um erro.

O critério pré-registrado continua o mesmo: **CER mediana ≤ 2% na condição limpa**. O F1 de palavras também é informado.

## 2. Quais páginas entram no V3

São 50 páginas que atendem a todos estes requisitos:
- qualidade OK;
- **nenhum objeto de imagem** na página. O texto de dentro de imagens não está no texto nativo, que é a referência; ele apareceria no OCR como erro de inserção;
- pelo menos 200 caracteres;
- F1 entre pdfium e pypdf de pelo menos 0,90.

A amostra é estratificada por categoria (mínimo de 2 por categoria) e usa semente fixa.

## 3. Degradações sintéticas para calibrar o limiar

Só com a condição limpa, quase não há variação de confiança. Seguindo Hamdi et al. (2019) e Hegghammer (2022), que degradaram imagens para testar OCR, cada página do V3 é lida em mais quatro condições, todas determinísticas (semente por página e condição):

| Condição | Como é feita |
|---|---|
| `baixa_resolucao` | renderizada a 100 dpi e ampliada para 300 dpi |
| `desfoque` | desfoque gaussiano de 2 px |
| `sal_pimenta` | 3% dos pixels trocados por preto ou branco |
| `combinada` | 150 dpi ampliado + desfoque de 1 px + ruído gaussiano (σ = 20) + 1% de sal e pimenta + JPEG com qualidade 40 |

## 4. Regra do limiar de confiança (escolhida depois de um piloto)

**Regra:** cada execução do V3 é classificada como aceitável se **CER ≤ 10%**. Segundo Holley (2009), abaixo de 90% de acurácia de caracteres o OCR é "ruim". O limiar é a confiança média que maximiza o **índice J de Youden** (sensibilidade + especificidade − 1; Youden, 1950; Fluss et al., 2005):
- em caso de empate, vale o menor valor;
- são exigidas pelo menos 10 execuções aceitáveis e 10 não aceitáveis.

**Transparência:** a primeira versão usava "aceitável" = CER ≤ 2%, que é o "OCR bom" de Holley (2009). Ela foi testada no piloto com 34 documentos reais (285 páginas para OCR):

| Corte de "aceitável" | Limiar | Sensibilidade / especificidade no V3 | Páginas reais aceitas |
|---|---|---|---|
| CER ≤ 2% | 94 | 0,93 / 0,90 | 9 de 285 |
| **CER ≤ 10% (adotado)** | **83** | 0,89 / 0,86 | 68 de 285 |

Com o corte de 2%, a regra rejeitou páginas legíveis, por exemplo uma ata com confiança de 93,97. A causa é que escaneamentos reais têm confiança menor do que renderizações limpas, mesmo quando o texto sai bom.

Com o corte de 10%:
- as páginas rejeitadas por confiança são, em sua maioria, um regulamento escaneado ilegível (confiança entre 40 e 50);
- nas execuções do V3 acima do limiar, a CER mediana é de 1,2% e o percentil 90 é de 6,2%.

O que equilibra essa escolha:
- a auditoria V5, feita com páginas reais aceitas, tem critério de proporção de COMPLETO ≥ 0,80;
- a análise de sensibilidade compara os resultados com e sem documentos com OCR.

## 5. Aceitação de cada página

A página é aceita (ACEITO) se as duas condições forem atendidas:
1. as regras E2 dão `OK` ou `TABELA`;
2. a confiança média é maior ou igual ao limiar.

Nos demais casos ela fica como `OCR_REJEITADO`. O motivo é registrado (`QUALIDADE_VAZIA`, `QUALIDADE_IDIOMA_EN`, `CONFIANCA_ABAIXO_DO_LIMIAR`...) e o texto fica guardado. Páginas que o OCR lê como inglês são rejeitadas porque o modelo usado é o `por`.

Falhas técnicas ficam como `OCR_ERRO`. Exemplos: original ausente, sha256 divergente, falha de renderização, tempo esgotado (300 s).

## 6. Documentos

**Reclassificação:** a classe do documento é recalculada com a qualidade final de cada página.

**Método registrado:**
- documento com página aceita no OCR: `cd04_v2_pdfium_nativo+ocr` (mais `_parcial`, se for o caso);
- documento sem página aceita no OCR: mantém o texto e o método da v1, idênticos. O self-test confere isso.

**Colunas novas:**
- `classe_extracao_v1`;
- `motivo_fora_cd02_v1`;
- `metodo_v1`;
- `com_ocr`;
- `n_paginas_ocr_*`;
- `n_chars_ocr`;
- `frac_chars_ocr`.

## 7. V5

**Instruções de rotulagem:** são as mesmas da rodada 2 da auditoria V2, com uma regra a mais, fixada antes da auditoria:
- letras trocadas isoladas, em palavras que continuam reconhecíveis, contam como COMPLETO;
- trocas que tornam a palavra ou a frase irreconhecível contam como LIXO.

**Amostra:** 30 páginas aceitas, estratificadas por categoria.

**Critério:** proporção pontual de COMPLETO ≥ 0,80, com o intervalo de Wilson de 95% informado.

## 8. Execução e reprodutibilidade

**Renderização:** a página é renderizada a 300 dpi, em escala de cinza, no processo principal, porque o pdfium não é seguro com threads. Se a imagem passar de 40 megapixels, o dpi é reduzido e o valor usado fica registrado.

**Tesseract:** roda em 4 subprocessos, com `OMP_THREAD_LIMIT=1`, `--psm 3` e `page_separator` vazio.

**Rastreabilidade:** para cada página, ficam registrados o sha256 dos pixels, a confiança média, o número de palavras, o dpi e o método.

**Ordem de execução:**
- o V3 roda primeiro;
- se o V3 reprovar, o OCR não é executado e nada é publicado (código de saída 3);
- a `cd04_v1` não é alterada; o self-test confere os sha256 antes e depois.

**Reprodutibilidade conferida:**
- a mesma imagem gera o mesmo texto e as mesmas confianças;
- o V3 repetido no piloto deu o mesmo limiar.

## 9. Limitações

- O OCR não detecta a orientação da página. Páginas escaneadas giradas tendem a ser rejeitadas.
- O limiar depende dos tipos de degradação escolhidos, que foram fixados antes da execução no corpus completo.
- O ponto de corte de Youden estimado empiricamente é variável (Fluss et al., 2005). Por isso, sensibilidade e especificidade no limiar ficam registradas.
- A CER do V3 é conservadora (item 1).

## Referências novas

Estão em `referencias_cd04_ocr.bib`. Nenhuma foi encontrada no *Information Sciences* nem em outro periódico da Elsevier.

- Holley (2009), *D-Lib Magazine*.
- Youden (1950), *Cancer*.
- Fluss, Faraggi & Reiser (2005), *Biometrical Journal*.
