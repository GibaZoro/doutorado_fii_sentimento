# Proposta — CD04 v2: estágio de OCR das páginas sem texto utilizável

- Data: 12/11/2026
- Base: CD04 v1, revisão 1.0.1, publicação `cd04_v1`
- Situação: **aguarda aprovação**, tanto do método quanto da mudança no ambiente do sistema. Nada foi alterado.

## 1. Problema

A publicação `cd04_v1` listou **1.628 páginas** para OCR, isto é, para leitura do texto a partir da imagem da página:
- 1.501 páginas só de imagem;
- 127 páginas com codificação quebrada.

Efeito nos documentos:
- 154 documentos ficaram fora do CD02 por precisarem de OCR;
- 241 entraram parciais, sem essas páginas.

A falta não é aleatória. Ela se concentra em:
- atas de assembleia escaneadas;
- relatórios de BNFS11 e EDFO11 de 2018–2019 com codificação quebrada;
- páginas de gráficos dos relatórios gerenciais.

Esse é o caso de dado que falta por causa do próprio processo, o que pode enviesar (Rubin, 1976).

## 2. Evidência e opções

**Sobre as fontes:** não encontrei no *Information Sciences* artigo sobre OCR, binarização ou avaliação de OCR. Usei:
- periódicos da Elsevier: *Pattern Recognition*, *Pattern Recognition Letters* e *Expert Systems with Applications*;
- outros periódicos e anais da área.

Referências em `referencias_cd04_ocr.bib`, que complementa `referencias_cd04.bib`.

### O1 — Motor de OCR

| Opção | Evidência | Avaliação |
|---|---|---|
| **A. Tesseract 5, local e aberto, modelo de português** | Motor documentado (Smith, 2007). No benchmark de Hegghammer (2022), ficou atrás dos serviços em nuvem, sobretudo em documentos ruidosos, e foi mais sensível ao ruído. No nosso teste, com uma ata escaneada, um relatório com codificação quebrada e um comunicado, o resultado foi legível. | **Recomendada.** Reproduzível offline, com versão fixa e custo zero. Coerente com o princípio de fontes auditáveis. |
| B. Serviços em nuvem (Google Document AI, Amazon Textract) | Os mais precisos no mesmo benchmark (Hegghammer, 2022). Custam cerca de US$ 1,50 por 1.000 páginas. | O modelo muda sem aviso, o que impede reproduzir o resultado. Fica como **checagem de robustez opcional**, só se V3 ou V5 reprovarem o Tesseract. |
| C. OCR aberto com aprendizado profundo (PaddleOCR, docTR, EasyOCR) | Não encontrei avaliação revisada por pares para documentos financeiros em português. | Dependências pesadas (PyTorch ou Paddle). Alternativa se A reprovar. |

### O2 — Imagem de entrada

| Opção | Evidência | Avaliação |
|---|---|---|
| **A. Página renderizada a 300 dpi a partir do próprio PDF, com a binarização interna do Tesseract** | A resolução de 300 dpi é a recomendada pela documentação do Tesseract. A renderização sai do original, sem nova digitalização. | **Recomendada** |
| B. Pré-processamento com binarização adaptativa (Sauvola & Pietikäinen, 2000) | É o método de referência para documentos degradados, com variantes recentes (Kaur et al., 2020). | Reservada: só entra se a auditoria V5 mostrar perdas em escaneamentos ruins |

### O3 — Quais páginas e quando aceitar o texto do OCR

O OCR roda nas 1.628 páginas da lista. O texto só é aceito se passar em **dois critérios**:
1. **As mesmas regras de qualidade do texto nativo (E2):** o resultado precisa sair `OK` ou `TABELA`.
2. **Confiança média das palavras** acima de um limiar **calibrado em V3**. A confiança do motor é usada como indicador de qualidade para aceitar ou rejeitar saídas de OCR (Navarro-Cerdan et al., 2015). Ela também entra entre os indicadores usados para prever a qualidade de digitalizações (Clausner et al., 2016).

As páginas reprovadas ficam como `OCR_REJEITADO`: o texto fica guardado para auditoria, mas não vai para o CD02.

**Páginas de gráfico:** o OCR de um gráfico produz rótulos e números, que tendem a ser marcados como `TABELA`. A proposta trata essas páginas como o texto nativo, com a mesma marca. A análise de sensibilidade nas etapas de sentimento, com e sem OCR e com e sem `TABELA`, mede o efeito.

### O4 — Validação, com critérios fixados antes de ver os resultados

| Código | O que mede | Como | Critério pré-registrado |
|---|---|---|---|
| **V3** | Qualidade do OCR com referência automática | 50 páginas com texto nativo bom, estratificadas por categoria, são renderizadas e passam pelo OCR. O texto nativo é a referência. A métrica é a acurácia de caracteres independente da ordem de leitura (*flexible character accuracy*; Clausner et al., 2020), mais o F1 de palavras. Esse desenho é análogo ao re-OCR de imagens limpas em Hamdi et al. (2019). | Taxa de erro de caracteres (CER) mediana ≤ 2%. A relação entre confiança e CER define o limiar de aceitação de O3. |
| **V5** | Qualidade em escaneamentos reais, com referência humana | 30 páginas aceitas pelo OCR, sorteadas entre os documentos que precisavam de OCR, com imagem ao lado do texto. São os mesmos rótulos da auditoria V2. | Proporção de COMPLETO ≥ 0,80, com intervalo de Wilson de 95% |

**Ressalva:** o V3 é otimista, porque a imagem renderizada é limpa. É por isso que o V5 existe. Se algum critério reprovar, o resultado é registrado, e a decisão entre a opção B ou C de O1, ou a B de O2, volta para aprovação.

A literatura mostra que o efeito do ruído de OCR depende da tarefa (van Strien et al., 2020; Hamdi et al., 2023; Nguyen et al., 2021). Por isso, além dos critérios, os documentos com OCR ficam **marcados** para a análise de sensibilidade.

### O5 — Ambiente (mudança no sistema, fora do `.venv`)

```bash
sudo apt-get install tesseract-ocr tesseract-ocr-por
```

- Antes de instalar, um ensaio sem alterar nada (`apt-get install -s`) mostra exatamente o que seria instalado, como foi feito com o pip na Fase A.
- O manifesto registra:
  - a saída de `tesseract --version`;
  - as versões dos pacotes, via `dpkg-query`;
  - o sha256 de `por.traineddata`.
- O Python chama o Tesseract por subprocesso. **Nenhum pacote pip novo.**

### O6 — Versionamento e execução

- Script `cd04_extrair_texto_fnet.py` v2, com novo estágio `ocr`:
  - lê a `cd04_v1` e os originais;
  - publica **`cd04_v2`** em pasta nova, com as mesmas tabelas da v1 atualizadas;
  - **a `cd04_v1` não é alterada.**
- Por página com OCR, ficam registrados:
  - o método, por exemplo `tesseract_5.x_por_300dpi`;
  - a confiança média;
  - se foi aceita ou rejeitada, e por quê;
  - o texto.
- O documento é reclassificado:
  - `PRECISA_OCR` pode virar `OK` ou `PARCIAL`;
  - o `extraction_method` da entrada do CD02 passa a indicar `+ocr`.
- Execução em paralelo, com 4 processos e `OMP_THREAD_LIMIT=1`. Estimativa: cerca de 20 minutos para as 1.628 páginas. O resultado não depende da ordem de execução.
- Self-test sintético: páginas-imagem com texto renderizado a partir de PDF, uma página de "lixo" e uma página só com gráfico. O self-test é pulado, com aviso, se o Tesseract não estiver instalado.

## 3. Riscos

- **OCR de escaneamentos ruins ou de páginas com carimbo e assinatura** pode gerar texto com erro. É mitigado pelos critérios de O3, pela auditoria V5 e pela marcação para sensibilidade.
- **Atualização do pacote do Tesseract** pode mudar o resultado. É mitigado registrando a versão e o sha256 do modelo, e repetindo V3 se a versão mudar.
- **Escala de 346 FIIs:** são cerca de 30 mil páginas, ou cerca de 6 horas com 4 processos.
