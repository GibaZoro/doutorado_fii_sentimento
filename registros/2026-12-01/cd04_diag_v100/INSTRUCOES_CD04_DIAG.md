# CD04 — diagnóstico só de leitura dos documentos ERRO e VAZIO, entrega 1.0.0

**Situação (01/12/2026, 20h45):** pronto e testado. **Só instalar e rodar depois do "ok" do usuário.**

**O que é:** a pendência das seções 7.19 e 7.22 do registro P9. Na `cd04_v3`, 51 documentos do D1 ficaram fora do CD02 por ERRO (44) ou VAZIO (7), e continuam assim na `cd04_v4`. O diagnóstico abre esses documentos de novo para dizer por que falharam e se há caminho de recuperação. Ele serve para relatar a perda como limitação ou para propor uma revisão do CD04.

**O que não faz:** não muda o CD04, as publicações nem nada em `data/`. Não guarda texto de documento: o CSV, o resumo e o manifesto só têm contagens, classes e mensagens curtas de erro.

## Arquivos

| Arquivo | O que é |
|---|---|
| `cd04_diag_erro_vazio.py` | script 1.0.0, com prévia, `--write --saida` e `--self-test` |
| `rodar_cd04_diag.sh` | roteiro, com os modos `instalar` e `diagnosticar` |
| `testes/` | saídas do self-test, das mutações e do ensaio, com os scripts que as geram |

## O que mede, por documento

1. **Integridade:** se o original existe e se o sha256 confere com o do CD03.
2. **Tipo real pelo conteúdo, não pela extensão:** pdf, docx, xlsx, pptx, ole (doc/xls antigos), html, xml, rtf, texto ou desconhecido. Nos formatos que não são PDF, conta os caracteres legíveis, sem guardar o texto.
3. **PDF:**
   - abre com o pdfium (o extrator do CD04) e com o pypdf (o da V1);
   - conta páginas, caracteres e objetos por tipo (texto, caminho, imagem, sombreamento, forma);
   - verifica cifragem, campos de formulário com valor e anotações com conteúdo.
4. **Tinta:** cada página é renderizada a 72 dpi. A página tem tinta se pelo menos 0,1% dos pixels são escuros (< 128). Isso separa a página realmente em branco da página desenhada sem texto, por exemplo com letras feitas de linhas.
5. **OCR de teste:** só em documento com tinta e sem texto, nas até 3 páginas com mais tinta. Usa o tesseract com `por`, psm 3 e 300 dpi, como o CD04, e conta palavras e a confiança mediana. O texto lido é descartado.

## Regras do diagnóstico (fixas, nesta ordem)

| Diagnóstico | Quando | Caminho de recuperação |
|---|---|---|
| ORIGINAL_AUSENTE | o arquivo não existe | refazer o download no CD03 |
| SHA256_DIVERGENTE | o sha256 não confere | conferir o original contra o CD03 |
| OUTRO_FORMATO_COM_TEXTO | não é PDF e tem pelo menos 20 caracteres legíveis | extrator do formato numa revisão do CD04 |
| OUTRO_FORMATO_SEM_TEXTO_LIDO | não é PDF e não se leu texto | relatar como limitação |
| PDF_COM_EXTENSAO_ERRADA | é PDF com outra extensão, e tem texto | extrair como PDF numa revisão do CD04 |
| ABRE_AGORA_COM_TEXTO | era ERRO, mas o pdfium abre hoje e acha texto | refazer a extração desse documento |
| PDF_PROTEGIDO | o pdfium não abre e o PDF é cifrado com senha | sem recuperação |
| PDF_LIDO_PELO_PYPDF | o pypdf acha texto que o pdfium não acha | extrair com o pypdf numa revisão do CD04 |
| PDF_CORROMPIDO | nenhum leitor abre | sem recuperação |
| PDF_SEM_PAGINAS | abre, mas sem páginas | sem recuperação |
| TEXTO_EM_FORMULARIO_OU_ANOTACAO | o texto está em campos de formulário ou anotações | ler os campos numa revisão do CD04 |
| TINTA_SEM_TEXTO_OCR_LE | há tinta sem texto, e o OCR acha pelo menos 20 palavras | OCR numa revisão do CD04 |
| TINTA_SEM_TEXTO_OCR_NAO_LE | há tinta sem texto, e o OCR não acha palavras | sem recuperação provável |
| EM_BRANCO_REAL | sem texto e sem tinta | sem recuperação |
| TEMPO_ESGOTADO / ERRO_DO_DIAGNOSTICO | o diagnóstico passou de 300 s ou falhou nesse documento | rodar de novo; nada é inventado sobre ele |

Os limiares de 20 caracteres e de psm 3/300 dpi são os do CD04. Os limiares de tinta (0,1%) e de OCR (20 palavras) são deste diagnóstico, fixados antes de rodar nos dados reais. Os números de cada documento saem no CSV, para conferência.

## Testes

- **self-test: 74 verificações.** Cobrem:
  - as regras, ramo a ramo;
  - o tipo real pelo conteúdo;
  - o TSV do tesseract;
  - o tempo-limite;
  - um projeto falso com 13 casos: ausente, sha divergente, docx, doc antigo, PDF truncado, PDF cifrado, HTML com extensão .pdf, PDF que abre agora, página em branco, letras desenhadas com retângulos (lidas pelo OCR), retângulo sem letras, formulário com um campo preenchido e outro vazio, PDF com extensão .doc;
  - a conferência dos manifestos e a das classes entre v3 e v4;
  - a prévia que não grava e a pasta nova;
  - a ausência de texto de documento nas saídas;
  - o determinismo do CSV.
- **mutações: 28 de 28 pegas** (`testes/mutacoes_diag.txt`).
- **ensaio do roteiro num projeto falso: 15 de 15** (`testes/ensaio_diag.txt`). Cobre a prévia sem SIM, a gravação com cópia conferida no espelho, nada mudado em `data/` e o script alterado.

## Passos, depois do "ok"

```bash
cd ~/projetos/Doutorado_Gilberto
E="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-01/cd04_diag_v100"
bash "$E/rodar_cd04_diag.sh" instalar
bash "$E/rodar_cd04_diag.sh" diagnosticar
```

O `diagnosticar` mostra a prévia, que deve levar poucos minutos, e pede SIM para gravar em `logs/cd04_diag_erro_vazio/` e copiar para o espelho, em `registros/2026-12-01/cd04_diag_erro_vazio/`. Pode rodar em outro terminal, enquanto as duplicatas são avaliadas: os dois não usam os mesmos arquivos.
