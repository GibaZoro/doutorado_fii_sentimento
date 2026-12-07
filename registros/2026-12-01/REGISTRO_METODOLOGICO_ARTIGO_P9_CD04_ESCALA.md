# Registro metodológico para o artigo — Parte 9: CD04 na escala dos 346 FIIs (desde 30/11/2026)

- **Atualizado em:** 01/12/2026, 21h05 (7.26: diagnóstico só de leitura dos 51 documentos ERRO e VAZIO: 29 downloads vazios (0 bytes) aceitos como OK pelo CD03, 7 VAZIO com texto desenhado que o OCR lê, 4 PDF corrompidos, 2 Word, 9 a conferir; registrado como limitação, com correções para a próxima revisão; 7.25: V5' aprovada, 28 de 30 COMPLETO (0,933), com Wilson de 0,787 a 0,982; 2 páginas com ordem trocada nos Atos de Deliberação; V2', V4' e V5' aprovadas nos fundos novos; `cd04_v4_auditoria_v5` publicada; 7.24: V2' aprovada, 29 de 30 COMPLETO, com Wilson de 0,833 a 0,994; V4' aprovada, com revocação de 0,962 e precisão de 1,0; `cd04_v3_auditoria` publicada; 7.23: as páginas de auditoria V2' e V5' não funcionavam, por um erro de sintaxe no JavaScript gerado pelo CD04 2.1.1; cópias corrigidas no espelho, aprovadas com "ok" às 7h41; 7.22: `cd04_v4` publicada com o OCR das 25.382 páginas; V-E0 aprovada; 14.684 páginas aceitas (57,9%); PRECISA_OCR de 2.582 para 540 documentos; 66.894 documentos no CD02; memória e tempo dentro da estimativa; próximos: V5', V2' e V4'; 7.21: Q2a aprovada às 21h24; roteiro 2.1.3 entregue às 22h05, com o laço do OCR separado da fase depois dele; testes com as curvas reais: estimativa do `ocr` de 7,9 GiB; 7.20: prévia do `ocr` com V-E0 aprovada, mas parada por uma estimativa de 59,2 GiB, que é erro do estimador: a fase depois do laço já tem o tamanho total na prévia; decisão Q2 pedida; 7.19: `cd04_v3` publicada, com 67.635 documentos, V-E0 aprovada, 64.852 no CD02 e 25.382 páginas para o OCR; proporções iguais às do piloto; 44 ERRO e 7 VAZIO a diagnosticar; pico do processo principal 9% acima da estimativa; 7.18: prévia do `extrair` com o roteiro 2.1.2; V-E0 4.582 de 4.582; estimativa de 4,8 GiB contra 12,0 GiB; curva conferida; SIM liberado; 7.17: roteiro 2.1.2 entregue, com estimativa pela curva de memória e trava ao vivo; ensaio 49 de 49, mutações 7 de 7 no roteiro e 12 de 12 no estimador; 7.16: Q1a aprovada às 16h12; 7.15: CD04 2.1.1 instalada; V-E0 aprovada de novo; a prévia parou outra vez na trava de memória (21,6 GiB estimados), mas o pico da prévia vem da leitura do CD03, e o estimador multiplicava a carga pelo volume; as estimativas da 2.1.0 e da 2.1.1 não valem; decisão Q1 pedida).
- **Relação com as outras partes:** continua a Parte 7 (`claude/registro_metodologico_artigo_p7_fnet_escala.md`, seções 7.1 a 7.14), com a numeração mantida. Foi separada em 30/11, às 16h25, porque a Parte 7 passou do tamanho de uma leitura inteira. As nove partes seguem as mesmas regras de governança (seção 1 da Parte 1).
- **Bibliografia:** `referencias_corpus_textual.bib` (Partes 1, 7 e 9, FNET). Em LaTeX: `\bibliography{referencias_corpus_textual,referencias_corpus_textual_p2}`.
- **Citações:** no formato `[chave]`.

---

## 7.15 CD04 2.1.1 instalada; a prévia parou de novo na trava de memória; o erro é do estimador (30/11/2026, 15h57 a 16h20)

**Execução no WSL** (tela colada pelo usuário às 16h07; logs no espelho, `registros/2026-11-30/cd04_v211/logs/`):
- `instalar`: a 2.1.0 foi guardada em `archive/CD04_R210_20261130/` e a 2.1.1 instalada; self-test aprovado, inclusive a parte "textos em disco"; 12 processos; 12,1 GiB de memória disponível (RAM + swap livre);
- `extrair`, prévia só com o piloto (6 min): **V-E0 aprovada, 4.582 de 4.582**; 37.686 páginas; 1.628 páginas para OCR;
- linha da 2.1.1: `MEMORIA: principal_kb=1135860 filhos_kb=1135860`; pico medido de fora (`pico_memoria_kb.txt`): 1.135.860 KB; queda da memória livre durante a prévia: de 12.360.088 para 10.646.640 KB (1,6 GiB);
- **estimativa para os 67.635 documentos: cerca de 21,6 GiB, contra 12,1 GiB disponíveis.** A trava de 85% parou antes do SIM, e nada foi publicado. Tempo estimado: cerca de 97 min.

**Análise do Claude (16h20): a estimativa não vale.**
- O pico do processo principal é **igual, ao quilobyte**, ao do maior processo filho e ao medido de fora. No Linux, o pico registrado de um processo filho já começa com a memória do processo que o criou, no momento da criação. Os filhos são criados quando a extração começa. A igualdade mostra que o processo principal já estava no pico de 1,1 GiB nesse momento e não passou dele depois: o pico veio da leitura do inventário do CD03 e da referência da V-E0.
- A leitura do CD03 já é do tamanho total na prévia: o `ler_cd03` lê os 149.742 documentos do inventário e monta os 67.635 de D1 antes de separar os 4.582 do piloto.
- **A 2.1.0 teve o mesmo pico (1.117.540 KB),** mesmo guardando na memória todo o texto do piloto (62,8 milhões de caracteres só na entrada do CD02, sem contar o texto das páginas). O crescimento com os documentos coube dentro da memória liberada depois da carga e não aparece no pico.
- **Erro de desenho do estimador** (2.1.0 e 2.1.1): ele multiplica o pico da prévia (menos a parte fixa das bibliotecas) pela razão de volume (14,8). Como o pico vem da carga, que não cresce com o volume, as estimativas de 28,1 GiB (2.1.0, seção 7.14) e de 21,6 GiB (2.1.1) estão infladas. O "maior processo filho, 1,1 GiB" também é herdado e não mede os filhos.
- **Consequência para a seção 7.14:** a parada da 2.1.0 também veio desse erro, e não de uma medida. A 2.1.1 continua útil: sem ela, o texto de todos os documentos e páginas ficaria na memória até a gravação (da ordem de 2 bilhões de caracteres, com as cópias do pandas).
- **Conta de ordem de grandeza (não medida):** o processo principal guarda os dados sem texto de cerca de 67 mil documentos e cerca de 550 mil páginas (pela razão do piloto, 8,2 páginas por documento), algo entre 1 e 3 GiB. Por ser uma conta, ela não substitui a medida nem justifica passar por cima da trava.

**Decisão pedida (Q1):**
- **Q1a (recomendada):** revisão 2.1.2 só do roteiro (o CD04 continua na 2.1.1):
  - na prévia, a memória do processo principal (VmRSS) é lida a cada 0,5 s, e a carga do CD03 (antes do início da extração) fica separada do crescimento durante a extração. A estimativa usa só o crescimento × 14,8 × 1,5, mais a carga e os filhos;
  - trava ao vivo durante o SIM: com RAM + swap livre abaixo de 1,5 GiB, o trabalho é parado (SIGTERM, código 130), sem nada publicado;
  - testes: self-test, ensaio com um CD04 simulado que imita a carga e o crescimento, e a trava ao vivo parando de fato;
- **Q1b:** medir antes de mudar: prévia ampliada com `--limite 20000` (cerca de 30 min, nada publicado) e um monitor de memória;
- **Q1c:** só a trava ao vivo, sem estimativa.
- Correção de implementação, sem mudança de método; não há fundamento bibliográfico a citar.

**Situação:** Q1a aprovada às 16h12 (seção 7.16).

## 7.16 Q1a aprovada; roteiro 2.1.2 em implementação (30/11/2026, 16h12)

**Aprovação:** "ok" às 16h12, lido como a Q1a, a opção recomendada.

**O que entra no roteiro 2.1.2** (o script do CD04 continua na revisão 2.1.1, sha256 c6fa428d…):
- **estimativa pela curva de memória da prévia:** a memória em uso (VmRSS) do processo principal é lida a cada 0,5 s. A carga do CD03 e da referência, antes do início da extração, fica separada do crescimento durante a extração. O processo principal na escala completa é estimado como a carga mais o crescimento × razão de volume × 1,5; os filhos entram pela memória que de fato usaram na prévia;
- **trava ao vivo durante o SIM:** com RAM + swap livre abaixo de 1,5 GiB, o roteiro manda SIGTERM ao trabalho, que para com o código 130, sem nada publicado e sem pasta temporária;
- as duas coisas valem também para o `ocr`.

**Situação:** entregue às 17h40 (seção 7.17).

## 7.17 Roteiro 2.1.2 entregue (30/11/2026, 17h40)

**Entrega:** `registros/2026-11-30/cd04_v212/`, conferida no espelho com `sha256sum -c`:
- `rodar_cd04_346.sh`, roteiro 2.1.2 (sha256 52445806…);
- `monitor_memoria_cd04.py`, novo (1f43800c…);
- `cd04_extrair_texto_fnet.py`, o mesmo da 2.1.1 (c6fa428d…), já instalado no WSL; não é preciso reinstalar;
- `INSTRUCOES_CD04_212.md`, `diff_roteiro_211_212.txt` (contra o roteiro 2.1.1, 10c62255…) e `testes/`.

**Como ficou:**
- **Monitor de memória.** É um processo à parte, que só lê o `/proc` e o arquivo de progresso do CD04. A cada 0,5 s na prévia (2 s no SIM), grava:
  - o tempo;
  - a etapa e o progresso;
  - a memória em uso (VmRSS) do processo principal do CD04;
  - a soma dos processos filhos;
  - a memória livre (MemAvailable + SwapFree).

  A curva vai para `logs/cd04_346/memoria_previa_<estágio>_<data>.csv`, sem nenhum texto, e é copiada para o espelho. O processo principal é achado como o descendente cujo comando contém o nome do script, e não o lançador.
- **Estimativa.** A etapa principal é a de maior total no progresso. Entram nela:
  - a **carga**: o pico do processo principal antes da etapa principal;
  - o **crescimento**: o quanto o processo principal cresce durante a etapa principal;
  - um **modelo pelo tamanho dos metadados**: n × (2,0 + 1,15 × páginas por documento) KiB, com os tamanhos de dicionário e DataFrame medidos em Python. No `ocr` não há modelo, porque a prévia já carrega as tabelas sem texto da `cd04_v3` inteira.

  O processo principal na escala completa é estimado como o maior entre a carga e a base + 1,5 × max(crescimento × razão de volume, modelo). Os filhos entram com margem de 1,5. Se o total passar de 85% da memória disponível, o roteiro para antes do SIM, como antes. Com menos de 3 medidas na etapa principal, a estimativa sai como SEM_MEDIDA e o roteiro também para.
- **Trava ao vivo.** Vale na prévia e no SIM, do `extrair` e do `ocr`. Com RAM + swap livre abaixo de 1,5 GiB (ajustável por `CD04_MIN_LIVRE_GIB`), o monitor grava o motivo e manda SIGTERM ao grupo de processos do trabalho, repetindo a cada 60 s. O trabalho termina com o código 130:
  - nada é publicado e nenhuma pasta temporária fica para trás;
  - o ESTADO ganha a linha `parada_memoria`;
  - a tela mostra "PARADO PELA TRAVA DE MEMORIA" e o motivo.

  O monitor ignora o SIGTERM para não parar junto.
- O `extrair` confere o sha256 do monitor contra o `SHA256SUMS` da entrega e para se não bater.

**Testes** (no container do Claude, com Python 3.13 e pandas 3):
- **estimador:** 21 de 21 casos (`teste_estimar_212.txt`); 12 de 12 mutações pegas (`mutacoes_estimar_212.txt`). Duas das mutações, o limite de 85% e medidas com o processo principal zerado, só passaram a ser pegas depois de acréscimos aos testes;
- **trava** (subconjunto do ensaio): 8 de 8 (`ensaio_trava_212.txt`);
- **mutações do roteiro e do monitor:** 7 de 7 pegas (`mutacoes_roteiro_212.txt`). Entre elas: o monitor nunca parar, o SIM sem o limite, a prévia ignorando a trava, o monitor achando o processo errado e o `extrair` sem conferir o monitor;
- **ensaio completo do roteiro:** 49 de 49 (`ensaio_roteiro_212.txt`), com o CD04 real num projeto sintético:
  - instalar, prévia e SIM do `extrair`, `auditar`, `avaliar`, `ocr` e `estado`;
  - `parar` no meio;
  - V-E0 reprovada;
  - trava ao vivo no SIM, com 2,2 GiB de lastro para baixar a memória livre: parou com o código 130, nada publicado, CD04, filhos e monitor terminados, e o processo principal medido era o CD04 (mais de 80 MB), não o lançador;
  - trava na prévia;
  - monitor alterado no espelho;
  - instalação sobre a 2.0.0.

**Próximo passo (usuário):** rodar `extrair` desta pasta, responder NAO e mandar a tela. O Claude confere a curva de memória no espelho antes do SIM.

## 7.18 Prévia do `extrair` com o roteiro 2.1.2: estimativa de 4,8 GiB; SIM liberado (30/11/2026, 17h40 a 18h55)

**Execução no WSL** (prévia às 17h40, com resposta NAO; tela colada às 18h50; log `previa_extrair_20261130_174008.txt` e curva `memoria_previa_extrair_20261130_174008.csv` no espelho, em `cd04_v212/logs/`):
- **V-E0 aprovada, 4.582 de 4.582** (0 divergentes e 0 ausentes), com 12 processos, em 6 min;
- **memória medida** (769 medidas, a cada 0,5 s):
  - carga antes da extração: 1,08 GiB, nos primeiros 4,5 s (leitura do CD03);
  - processo principal durante a extração: de 0,55 a 0,67 GiB, com crescimento de 25 MiB;
  - processos filhos: soma de 2,03 GiB no pico;
  - queda da memória livre: 2,02 GiB; mínimo de memória livre, 10,09 GiB;
- **estimativa para os 67.635 documentos:**
  - processo principal de cerca de 1,8 GiB. O crescimento medido × 14,8 dá 363 MiB, e o modelo pelos metadados, com 8,2 páginas por documento, dá 757 MiB; vale o maior, com margem de 1,5;
  - filhos de cerca de 3,0 GiB, com margem de 1,5;
  - **total de cerca de 4,8 GiB, contra 12,0 GiB disponíveis**, abaixo do limite de 85% (10,2 GiB);
- tempo estimado: cerca de 91 min; disco livre: 867 GiB.

**Conferência do Claude (18h55, na curva do espelho):**
- o processo medido é o CD04, e não o lançador: 0,55 GiB ou mais durante toda a extração;
- o pico de 1,08 GiB está só na carga, como diagnosticado na seção 7.15;
- o crescimento medido por documento (cerca de 5,6 KiB) fica abaixo do modelo pelos metadados (cerca de 11 KiB). O modelo é o que decide a estimativa, e por isso ela é conservadora;
- a medida confirma que as paradas da 2.1.0 (28,1 GiB) e da 2.1.1 (21,6 GiB) foram artefato do estimador antigo.

**Próximo passo (usuário):** rodar `extrair` de novo e digitar SIM. A prévia se repete (cerca de 6 min) e a extração roda em segundo plano (cerca de 91 min), com a trava ao vivo ligada. Depois, mandar a tela final.

## 7.19 `cd04_v3` publicada: texto nativo dos 67.635 documentos de D1 (30/11/2026, 19h05 a 20h50)

**Execução no WSL:**
- prévia às 18h55, com SIM;
- `extrair --write` em segundo plano às 19h04, com 12 processos e a trava ao vivo ligada;
- tela final colada às 20h56;
- log `logs/cd04_346/fundo_extrair_20261130_185533.txt`;
- manifesto (gerado às 23h49 UTC), página e planilha da auditoria V2' copiados para o espelho, em `cd04_v212/cd04_v3/`.

**Resultado** (`registry/cd04_v3`, revisão 2.1.1, versão metodológica CD04_v3):
- **V-E0 aprovada:** os 4.582 documentos do piloto saíram idênticos a `cd04_v1` (0 divergentes, 0 ausentes);
- 67.635 documentos e 552.566 páginas (8,2 páginas por documento, como no piloto);
- idioma: 67.434 em português e 52 em inglês;
- 64.852 documentos entram no CD02 (95,9%), com 955,2 milhões de caracteres; ficam fora PRECISA_OCR 2.582, ESTRUTURADO 98, IDIOMA_EN 52, ERRO 44 e VAZIO 7;
- 25.382 páginas vão para o OCR (4,6%);
- **V1 (concordância pdfium × pypdf):** 552.566 páginas comparadas, F1 mediana de 1,0 e 12.782 páginas abaixo do limiar (2,3%; no piloto, 2,4%);
- amostra da auditoria V2' gerada: 60 páginas de fundos novos (30 sorteadas e 30 de baixa concordância).

**Comparação com o piloto (`cd04_v1`, 4.582 documentos):**

| Classe do documento | Escala (67.635) | Só fundos novos (63.053) | Piloto (4.582) |
|---|---|---|---|
| OK | 61.076 (90,3%) | 56.895 (90,2%) | 4.181 (91,2%) |
| PARCIAL | 3.828 (5,7%) | 3.587 (5,7%) | 241 (5,3%) |
| PRECISA_OCR | 2.582 (3,8%) | 2.428 (3,9%) | 154 (3,4%) |
| ESTRUTURADO | 98 (0,14%) | 92 (0,15%) | 6 (0,13%) |
| ERRO | 44 (0,07%) | 44 | 0 |
| VAZIO | 7 (0,01%) | 7 | 0 |

- Páginas por qualidade: OK 92,8%, VAZIA 4,3%, TABELA 2,3%, CODIFICACAO_SUSPEITA 0,3%, IDIOMA_EN 0,3% e EM_BRANCO 0,1%.
- Os fundos novos têm proporções muito próximas às do piloto. A diferença está nas classes ERRO (44) e VAZIO (7), que não apareceram no piloto e ficam fora do CD02. **Pendência:** diagnóstico só de leitura desses 51 documentos (arquivo corrompido, protegido ou vazio), para relatar como limitação ou tentar recuperar.

**Memória e tempo:**
- duração de 106 min, contra cerca de 91 min estimados;
- pela curva do monitor (3.278 medidas a cada 2 s): processo principal de 0,49 a 1,82 GiB, filhos com até 2,47 GiB somados, uso total de até 3,10 GiB e mínimo de 9,13 GiB livres. A trava não precisou agir;
- pelo próprio CD04 (pico registrado pelo sistema), o processo principal chegou a 1,92 GiB. A estimativa da prévia para ele era de cerca de 1,8 GiB (1,76 GiB na conta). **O pico real ficou 9% acima da estimativa**, provavelmente pela fase de gravação no fim, que a prévia só com o piloto mede pouco. O total ficou bem abaixo do estimado (3,1 contra 4,8 GiB), porque a estimativa dos filhos era folgada. Fica registrado para o `ocr`: a margem do processo principal não é garantia, e a trava ao vivo continua sendo a proteção.

**Próximos passos (podem correr em paralelo):**
1. **V2' e V4' (usuário):** `auditar v2` abre a página das 60 páginas; depois do rótulo, `avaliar v2`. Critérios fixados antes (J3a): V2' COMPLETO ≥ 0,80 nas 30 sorteadas, com Wilson; V4' revocação das marcas ≥ 0,90 nas 60;
2. **OCR:** `ocr` (prévia com a V-E0 contra `cd04_v2`; com SIM, OCR das 25.382 páginas com limiar fixo 87 e publicação de `cd04_v4`); depois, V5'.

## 7.20 Prévia do `ocr`: V-E0 aprovada, mas a estimativa (59,2 GiB) parou antes do SIM; o erro é do estimador (30/11/2026, 21h11 a 21h22)

**Execução no WSL** (tela colada às 21h19; curva `memoria_previa_ocr_20261130_211116.csv` no espelho, em `cd04_v212/logs/`):
- OCR das 1.628 páginas do piloto em 7 min, com 12 processos e Tesseract 5.3.4 (`por`, modelo c4932b937207);
- J2a: limiar fixo 87, igual ao da referência;
- **V-E0 aprovada:** 4.582 de 4.582 documentos idênticos à `cd04_v2`;
- estimativa para as 25.382 páginas (15,6 vezes): processo principal de cerca de 57,9 GiB ("crescimento" de 2.462 MiB × 15,6 × 1,5), filhos de 1,3 GiB e **total de 59,2 GiB, contra 11,9 GiB disponíveis**. A trava de 85% parou antes do SIM, e nada foi publicado. Tempo estimado: cerca de 132 min.

**Análise do Claude (cerca de 21h22), pela curva e pelo código da 2.1.1:**
- **Durante o laço do OCR** (924 medidas, com feitos menor que o total), o processo principal ficou estável: de 1,67 GiB no início para 1,78 GiB no fim (mediana das 10 últimas medidas). O acúmulo foi de 120 MiB para 1.628 páginas, cerca de 75 KiB por página: os resultados do OCR guardados até o fim. O pico passageiro foi de 1,95 GiB, durante a renderização das páginas.
- **Os 2,4 GiB de "crescimento" vieram depois do laço** (28 medidas, entre 463 e 476 s, com o progresso já em 1.628 de 1.628). Pico de 4,07 GiB.
- **Essa fase já tem o tamanho total na prévia.** O `ler_cd04_v1_leve` lê a `cd04_v3` inteira: 67.635 documentos e 552.566 páginas, sem texto. O `reclassificar_em_blocos` reclassifica todos os documentos, e não só os do piloto, lendo o texto nativo de todas as páginas em blocos. A tabela inteira das páginas também é montada para medir esse pico (comentário da 2.1.1). Na prévia, o texto de cada documento ainda fica na memória (sem `TextosEmDisco`); no SIM, ele vai para o disco. Ou seja, essa fase não cresce com o número de páginas de OCR, e na prévia ela é até maior do que será no SIM.
- **Erro de desenho do estimador da 2.1.2, para o `ocr`:** ele tratou todo o aumento dentro da etapa "OCR das páginas" como proporcional às páginas e o multiplicou por 15,6, inclusive a fase posterior ao laço. Na seção 7.17, o Claude registrou que a prévia do `ocr` já carrega as tabelas da `cd04_v3` inteira, mas não percebeu que a reclassificação também tem o tamanho total. A estimativa de 59,2 GiB não vale.
- **Conta com a separação (mesma curva):** o pico depois do laço (4,07 GiB) entra uma vez, mais 1,5 × o acúmulo do laço × (razão − 1), ou seja, 1,5 × 120 MiB × 14,6 = 2,6 GiB. Dá cerca de 6,6 GiB para o processo principal, 1,25 GiB para os filhos e **7,9 GiB no total**, contra o limite de 10,1 GiB (85% de 11,9).

**Decisão pedida (Q2):**
- **Q2a (recomendada):** roteiro 2.1.3, só no estimador do `ocr`. O laço do OCR, ou seja, as medidas com feitos menor que o total, fica separado da fase depois dele. O acúmulo do laço (mediana das 10 últimas medidas do laço menos o início) é multiplicado por (razão − 1), com margem de 1,5. Esse valor é somado ao maior pico medido (o de depois do laço ou o do próprio laço). O `extrair` não muda: lá a prévia só processa os documentos do piloto, e a fase final cresce com o volume. O CD04 continua na 2.1.1, e a trava de 85% e a trava ao vivo continuam. Testes: casos com a curva real, mutações e ensaio do roteiro;
- **Q2b:** liberar o SIM do `ocr` sem a estimativa, só com a trava ao vivo. Não é recomendada: tira uma proteção, e uma parada no meio custaria cerca de 2 h;
- correção de implementação, sem mudança de método; não há fundamento bibliográfico a citar.

**Situação:** Q2a aprovada às 21h24 (seção 7.21).

## 7.21 Q2a aprovada; roteiro 2.1.3 entregue (30/11/2026, 21h24 a 22h05)

**Aprovação:** "ok" às 21h24, lido como a Q2a, a opção recomendada.

**Entrega:** `registros/2026-11-30/cd04_v213/`, conferida no espelho com `sha256sum -c`:
- `rodar_cd04_346.sh`, roteiro 2.1.3 (sha256 e6a79267…);
- `monitor_memoria_cd04.py`, o mesmo da 2.1.2 (1f43800c…);
- `cd04_extrair_texto_fnet.py`, o mesmo da 2.1.1 (c6fa428d…), já instalado; não é preciso reinstalar;
- `INSTRUCOES_CD04_213.md`;
- `diff_roteiro_212_213.txt`: muda só o cabeçalho e o estimador;
- `testes/`, com as curvas reais do WSL de 30/11 (só números, sem texto) como casos de teste.

**O que mudou** (só no `ocr`; o `extrair` ficou igual):
- o laço do OCR são as medidas da etapa principal com o progresso ainda não terminado (feitos menor que o total). Com menos de 3 medidas nele, a estimativa sai como SEM_MEDIDA e o roteiro para;
- o acúmulo do laço é a mediana das 10 últimas medidas menos a primeira, e nunca é negativo;
- processo principal na escala completa = maior entre a carga e (maior pico medido, no laço ou depois dele) + 1,5 × acúmulo × (razão − 1);
- os filhos, a trava de 85% e a trava ao vivo não mudaram.

**Testes** (no container do Claude, com Python 3.13 e pandas 3):
- **estimador: 44 de 44** (`teste_estimar_213.txt`):
  - com a curva real do `ocr`, a 2.1.3 dá processo principal de cerca de 6,6 GiB, filhos de 1,3 GiB e total de 7,9 GiB. Passa com 11,9 GiB disponíveis e para com 9 GiB. O acúmulo multiplicado por (razão − 1), de 1.750 MiB, foi conferido por uma conta independente, feita direto na curva. A 2.1.2 reproduz os 57,9 GiB da tela;
  - com a curva real do `extrair` e com as curvas sintéticas, a saída da 2.1.3 é idêntica à da 2.1.2;
  - casos sintéticos: pico depois do laço entra uma vez; acúmulo pela mediana; pico passageiro no laço não é multiplicado; memória caindo no laço dá acúmulo 0; menos de 3 medidas no laço dá SEM_MEDIDA; V3 antes do OCR; carga dominante;
- **mutações do estimador: 23 de 23 pegas** (`mutacoes_estimar_213.txt`): as 12 da 2.1.2 e 11 novas do `ocr`, entre elas a volta do erro da 2.1.2. A mutação "acúmulo negativo aceito" só passou a ser pega depois de um caso a mais no teste;
- **ensaio completo do roteiro: 50 de 50** (`ensaio_roteiro_213.txt`), com o CD04 real num projeto sintético. Inclui uma verificação nova, a de que a prévia do `ocr` mostra a estimativa com o laço separado;
- **trava (subconjunto): 8 de 8; mutações do roteiro e do monitor: 7 de 7 pegas** (`ensaio_trava_213.txt` e `mutacoes_roteiro_213.txt`).

**Próximo passo (usuário):** `ocr` a partir da pasta `cd04_v213`. Se aparecerem a V-E0 aprovada e nenhum PARE, digitar SIM (cerca de 2 h em segundo plano) e mandar a tela final. A auditoria V2' pode usar a mesma pasta.

## 7.22 `cd04_v4` publicada: OCR das 25.382 páginas (30/11/2026, 22h57, a 01/12/2026, 1h40)

**Execução no WSL** (tela colada pelo usuário em 01/12, às 7h05; log `logs/cd04_346/fundo_ocr_20261130_225657.txt`, no WSL; prévia e curvas de memória no espelho, em `cd04_v213/logs/`):
- **prévia às 22h57, com o roteiro 2.1.3:**
  - V-E0 aprovada, 4.582 de 4.582;
  - laço do OCR estável, com acúmulo de 93 MiB nas 1.628 páginas do piloto; pico depois do laço de 4,07 GiB;
  - estimativa: processo principal de cerca de 6,1 GiB, filhos de 1,3 GiB e **total de 7,3 GiB, contra 11,8 GiB disponíveis**; cerca de 142 min;
- **SIM às 23h11:** `ocr --write` em segundo plano, com 12 processos e a trava ao vivo ligada;
- **manifesto, planilha e página da auditoria V5'** copiados para o espelho, em `cd04_v213/cd04_v4/`.

**Resultado** (`registry/cd04_v4`, revisão 2.1.1, versão metodológica CD04_v4):
- Tesseract 5.3.4 (`por`, modelo c4932b937207), 300 dpi, psm 3; **limiar fixo de 87 (J2a)**;
- **V3, só diagnóstico (APROVADO):**
  - 50 páginas e 250 execuções em 5 condições de imagem;
  - CER mediano na condição limpa: 0,008;
  - Spearman entre confiança e CER: −0,84;
  - o limiar que a V3 escolheria pelo J de Youden é 89 (sensibilidade 0,745 e especificidade 0,894). Pela J2a, o limiar continua 87;
- **V-E0 aprovada:** 4.582 de 4.582 documentos do piloto idênticos à `cd04_v2`;
- **páginas de OCR: 14.684 de 25.382 aceitas (57,9%)** e 10.698 rejeitadas. Nas páginas dos fundos novos, foram 13.848 de 23.754 (58,3%); no piloto, 836 de 1.628 (51,4%). Motivos da rejeição:
  - confiança abaixo do limiar: 8.737;
  - qualidade vazia: 1.888;
  - idioma inglês: 70;
  - em branco: 2;
  - codificação suspeita: 1;
- **aceitas por qualidade:** OK 14.621 e TABELA 63;
- **por categoria** (aceitas de total):

| Categoria | Aceitas | Total | % |
|---|---|---|---|
| Relatórios | 9.469 | 18.375 | 51,5 |
| Assembleia | 2.248 | 3.088 | 72,8 |
| Atos de Deliberação do Administrador | 2.062 | 2.608 | 79,1 |
| Fato Relevante | 282 | 482 | 58,5 |
| Comunicado ao Mercado | 291 | 427 | 68,1 |
| Aviso aos Cotistas | 257 | 262 | 98,1 |
| Outras Informações | 75 | 140 | 53,6 |

  Os relatórios (gerenciais, com gráficos e tabelas) concentram 83% das rejeições (8.906 de 10.698), como no piloto;
- **documentos:**
  - PRECISA_OCR caiu de 2.582 para 540; OK subiu de 61.076 para 62.918; PARCIAL, de 3.828 para 4.028;
  - **entram no CD02 66.894 de 67.635 documentos (98,9%)**, contra 64.852 sem OCR; 2.955 deles usam texto de OCR;
  - ficam fora 741: PRECISA_OCR 540, ESTRUTURADO 98, IDIOMA_EN 52, ERRO 44 e VAZIO 7;
  - caracteres no CD02: 980,95 milhões, dos quais 24,54 milhões (2,5%) vêm do OCR;
- **auditoria V5' gerada:** 30 páginas aceitas pelo OCR, sorteadas com a semente 20261135. Critério fixado antes: proporção de COMPLETO ≥ 0,80, com o intervalo de Wilson informado.

**Memória e tempo** (curva do monitor, com 4.664 medidas a cada 2 s):
- **duração:** OCR em 8.652,7 s (2,40 h); o trabalho inteiro levou 2,48 h, contra cerca de 142 min estimados;
- **processo principal:**
  - no laço, foi de 1,42 a 1,93 GiB, com pico passageiro de 2,38 GiB. O acúmulo foi de cerca de 0,5 GiB, abaixo dos 1,36 GiB estimados;
  - depois do laço, teve pico de 2,77 GiB, abaixo dos 4,07 GiB da prévia. Isso confirma a leitura da seção 7.20: no SIM, o texto vai para o disco, e essa fase fica menor que na prévia;
- **filhos:** pico de 1,42 GiB somados, um pouco acima da estimativa de 1,3 GiB. O total cobriu a diferença;
- **memória livre:** caiu de 12,01 para 8,85 GiB, uma queda máxima de 3,15 GiB, contra 7,3 GiB estimados. A trava ao vivo (1,5 GiB) não chegou perto de agir;
- **a linha `MEMORIA` da tela não mede a soma dos filhos:** o `filhos_kb` (2,93 GB) vem do `ru_maxrss` de RUSAGE_CHILDREN, que no Linux é o pico do maior filho e inclui a memória herdada do processo principal (seção 7.15). A medida dos filhos é a do monitor.

**Limitações para o artigo:**
- **540 documentos (0,8% de D1) continuam sem texto utilizável e ficam fora do CD02.** Nas 10.698 páginas rejeitadas, o texto não entra, e o documento pode ficar PARCIAL;
- **sem detecção de orientação:** páginas escaneadas giradas tendem a sair ilegíveis e ser rejeitadas (limite registrado no manifesto);
- a taxa de aceitação parecida com a do piloto (58% contra 51%) indica que os fundos novos não trouxeram um tipo de página pior para o OCR.

**Próximos passos (usuário, podem correr em paralelo):**
1. **V5':** `auditar v5` abre a página das 30 páginas; depois do rótulo, `avaliar v5`;
2. **V2' e V4':** `auditar v2` e `avaliar v2`, ainda pendentes (seção 7.19);
3. **pendência do Claude:** diagnóstico só de leitura dos 44 ERRO e 7 VAZIO.

## 7.23 Páginas de auditoria V2' e V5' sem botões; cópias corrigidas (01/12/2026, 7h37 a 7h50)

**Problema (relatado pelo usuário às 7h37):** a página aberta por `auditar v2` não mostrava as opções de rótulo e não passava para a página seguinte.

**Causa (Claude):**
- no código do botão "Baixar CSV rotulado", o gerador da página no CD04 2.1.1 escreveu uma quebra de linha de verdade dentro de um texto do JavaScript (`linhas.join("…")`), em vez da sequência `\n`;
- isso é um erro de sintaxe que impede o script inteiro de rodar: sem script, os botões dos rótulos e a navegação não aparecem;
- **o mesmo defeito está na página da V5'**, e também nas cópias publicadas em `registry/cd04_v3` e `registry/cd04_v4`;
- conferido com `node --check`: a original dá erro de sintaxe, e a corrigida passa;
- os testes do Claude conferiam só que a página existia, e não que o JavaScript funcionava. É erro de implementação, sem efeito nos dados.

**Correção, aprovada com "ok" às 7h41:**
- cópias novas ao lado das originais, sem sobrescrever nada:
  - `cd04_v213/cd04_v3/auditoria_v2_corrigida.html` (sha256 114ee404…; original 71633728…);
  - `cd04_v213/cd04_v4/auditoria_v5_corrigida.html` (f2df07ea…; original 1b96bb3b…);
- muda só a linha do botão de baixar. Os dados, as imagens, o nome do CSV e a chave em que o navegador guarda os rótulos ficam iguais, então o `avaliar` funciona como antes;
- **pendência:** corrigir o gerador na próxima revisão do script do CD04, com um teste que rode o JavaScript da página (`node --check`).

**Próximo passo (usuário):** rotular a V2' e a V5' nas páginas corrigidas; depois, `avaliar v2` e `avaliar v5`.

## 7.24 V2' e V4' aprovadas nos fundos novos (01/12/2026, 8h12 a 8h14)

**Execução no WSL:**
- o usuário rotulou as 60 páginas na página corrigida (seção 7.23); o CSV `cd04_auditoria_v2_346_rotulada.csv` foi baixado às 8h12 (sha256 6a750477…);
- `avaliar v2` com SIM às 8h14: publicado em `registry/cd04_v3_auditoria`, com resultado copiado para o espelho em `cd04_v213/avaliacao_v2/` (`cd04_avaliacao_v2_v4.json`, bcad3f7d…).

**V2' (texto nativo, 30 páginas sorteadas de fundos novos):**
- **APROVADA:** 29 de 30 COMPLETO (0,967; Wilson de 95% de 0,833 a 0,994), contra o critério fixado antes de 0,80 [wilson1927];
- a única exceção é uma página com FALTA_TEXTO (item 21), que tinha qualidade automática OK.

**V4' (marcas de qualidade, 60 páginas):**
- **APROVADA:** revocação de 0,962 (25 de 26 páginas com problema estavam marcadas), contra o critério de 0,90; precisão de 1,0 (0 marcas em páginas sem problema); 34 verdadeiros negativos. Não é preciso ajustar os limiares;
- o único falso negativo é a mesma página com FALTA_TEXTO;
- nas 30 páginas de baixa concordância pdfium × pypdf, a maioria é escaneada: 24 PAGINA_SEM_TEXTO_EXTRAIDO, todas com qualidade VAZIA, e por isso vão para o OCR. Há também 4 COMPLETO e 2 LIXO (uma TABELA e uma CODIFICACAO_SUSPEITA, ambas marcadas).

**Comparação com o piloto:** a extração nativa nos fundos novos tem a mesma qualidade aceita no piloto. As marcas automáticas continuam separando as páginas que precisam de OCR.

**Próximo passo (usuário):** V5' (OCR), na página corrigida `cd04_v213/cd04_v4/auditoria_v5_corrigida.html`; depois, `avaliar v5`.

## 7.25 V5' aprovada: OCR nos fundos novos (01/12/2026, 9h08 a 9h20)

**Execução no WSL:**
- o usuário rotulou as 30 páginas aceitas pelo OCR na página corrigida (seção 7.23); o CSV `cd04_auditoria_v5_346_rotulada.csv` foi baixado às 9h08 (sha256 7e4fdc76…);
- `avaliar v5` com SIM às 9h10: publicado em `registry/cd04_v4_auditoria_v5`, com o resultado copiado para o espelho, em `cd04_v213/avaliacao_v5/`:
  - `cd04_avaliacao_v5.json` (7b5de835…);
  - manifesto (5248a5d8…), que registra a amostra `cd04_v4/cd04_auditoria_v5.csv` (c93bb7d8…) e o script 2.1.1 (c6fa428d…).

**V5' (30 páginas aceitas pelo OCR, de fundos novos, semente 20261135):**
- **APROVADA:** 28 de 30 COMPLETO (0,933; Wilson de 95% de 0,787 a 0,982), contra o critério fixado antes, de proporção ≥ 0,80, com o intervalo de Wilson informado (J3a) [wilson1927; brown2001interval];
- o limite inferior de Wilson (0,787) fica um pouco abaixo de 0,80. Pelo critério pré-registrado, ele é informado e não decide. Com 30 páginas, só 29 ou 30 COMPLETO dariam limite inferior acima de 0,80. Fica registrado como incerteza da estimativa;
- **as 2 páginas não COMPLETO** são de "Atos de Deliberação do Administrador" e têm o rótulo ORDEM_TROCADA. Segundo a observação do usuário, "primeiro vem as letras de itens, e depois vem o texto dos itens, mas o texto está completo". Leitura provável do Claude, não conferida nas imagens: o OCR (psm 3, análise automática do leiaute) leu a coluna das letras dos itens separada da coluna do texto. Nada se perdeu, mas a ordem muda;
- **por categoria:**
  - Relatórios 14 de 14;
  - Assembleia 4 de 4;
  - Atos de Deliberação do Administrador 2 de 4 (2 ORDEM_TROCADA);
  - Aviso aos Cotistas, Comunicado ao Mercado, Fato Relevante e Outras Informações, 2 de 2 cada;
- **observações do usuário nas páginas COMPLETO:** 10 páginas têm figura, gráfico ou tabela, 5 delas com texto dentro da figura. Foram rotuladas COMPLETO. As observações não dizem se o texto das figuras entrou no OCR.

**Comparação com o piloto:** a V5 do piloto deu 29 de 30 (0,967; Wilson de 0,833 a 0,994), com uma página só de cabeçalho e número como exceção (Parte 1). A V5' dos fundos novos (0,933) fica dentro da incerteza da V5. Junto com a taxa de aceitação parecida (seção 7.22), o resultado apoia manter o limiar fixo de 87 (J2a).

**Situação do CD04 na escala:** as três auditorias dos fundos novos foram aprovadas: V2' (0,967), V4' (revocação de 0,962) e V5' (0,933). A `cd04_v4` passa a ser a publicação validada do texto do FNET para os 346 FIIs: 66.894 documentos no CD02, 2.955 deles com texto de OCR.

**Cuidados para o script 25 (divisão em frases), registrados como pendência:**
- itens de lista lidos fora de ordem pelo OCR (letras numa coluna, texto noutra), como nas 2 páginas da V5'. As letras soltas ("a)", "b)") viram linhas curtas, que a segmentação trata como fragmento;
- páginas com gráficos e tabelas, em que o OCR pode ler rótulos de gráfico e células junto com o texto. O filtro narrativo do 25 (A1 e A2, Parte 1) já tira linhas curtas e repetidas, mas o efeito no texto de OCR não foi medido;
- as duas coisas valem só para o texto de OCR (2,5% dos caracteres) e entram como limitação, ou como teste a fazer no 25.

**Pendências do CD04 que continuam:**
- diagnóstico só de leitura dos 44 ERRO e 7 VAZIO (seção 7.19);
- corrigir o gerador das páginas de auditoria na próxima revisão do script, com `node --check` nos testes (seção 7.23).

**Próximo passo:** o FNET está pronto para entrar no CD02 junto com as notícias, quando a CD07b passar na V-N6c.

## 7.26 Diagnóstico só de leitura dos 44 ERRO e 7 VAZIO (01/12/2026, 20h19 a 21h05)

**Origem:** pendência das seções 7.19 e 7.22. Às 20h19, enquanto rotulava a auditoria das duplicatas das notícias, o usuário perguntou: "Enquanto eu vou avaliando você pode ir adiantando algum código?" O Claude escolheu esta pendência, que não dependia de decisão nova.

**Entrega (20h45; `registros/2026-12-01/cd04_diag_v100/`, conferida no espelho com `sha256sum -c`):**
- `cd04_diag_erro_vazio.py` 1.0.0 (ee60c430…) e o roteiro `rodar_cd04_diag.sh` (24491a04…), com os modos `instalar` e `diagnosticar`;
- só leitura: lê a `cd04_v3` e a `cd04_v4`, conferidas pelos manifestos, e os originais, conferidos pelo sha256 do CD03. Não muda o CD04 nem `data/`. Grava em `logs/` e no espelho, sem texto de documento;
- **o que mede por documento:**
  - integridade (o original existe e o sha256 confere);
  - tipo real pelo conteúdo, e não pela extensão;
  - abertura com pdfium (o extrator do CD04) e pypdf (o da V1): páginas, caracteres, objetos por tipo, cifragem, campos de formulário e anotações com conteúdo;
  - tinta: página renderizada a 72 dpi; tem tinta se pelo menos 0,1% dos pixels são escuros (< 128);
  - OCR de teste (tesseract `por`, psm 3, 300 dpi, como o CD04) nas até 3 páginas com mais tinta de documentos sem texto. Conta palavras e a confiança mediana; o texto é descartado;
- **diagnóstico por regras fixas, nesta ordem:** ORIGINAL_AUSENTE, SHA256_DIVERGENTE, OUTRO_FORMATO_COM_TEXTO (≥ 20 caracteres legíveis) ou SEM_TEXTO_LIDO, PDF_COM_EXTENSAO_ERRADA, ABRE_AGORA_COM_TEXTO, PDF_PROTEGIDO, PDF_LIDO_PELO_PYPDF, PDF_CORROMPIDO, PDF_SEM_PAGINAS, TEXTO_EM_FORMULARIO_OU_ANOTACAO, TINTA_SEM_TEXTO_OCR_LE (≥ 20 palavras) ou OCR_NAO_LE, EM_BRANCO_REAL. Os limiares de 20 caracteres, psm 3 e 300 dpi são os do CD04; os de tinta (0,1%) e de OCR (20 palavras) são do diagnóstico, fixados antes de rodar nos dados reais;
- **testes:** self-test com 74 verificações, cobrindo as regras ramo a ramo e um projeto falso com 13 casos (entre eles letras desenhadas com retângulos, lidas pelo OCR, e um formulário com um campo preenchido e outro vazio); mutações 28 de 28 pegas; ensaio do roteiro 15 de 15.

**Aprovação:** "ok para o código que você fez", às 20h47.

**Execução (20h48 e 20h49; prévia de 26 s e gravação de 25 s):** self-test aprovado na cópia do espelho e na instalada; gravado em `logs/cd04_diag_erro_vazio/diag_20261201_204858`; cópia no espelho, em `registros/2026-12-01/cd04_diag_erro_vazio/`, conferida pelo Claude com `sha256sum -c`.

**Resultado:**
- os 51 documentos são os mesmos na `cd04_v3` e na `cd04_v4`; os 44 ERRO tinham todos o motivo PDFIUM ("Data format error");
- todos têm a extensão .pdf. **Tipo real pelo conteúdo:** 29 arquivos de 0 bytes, 11 PDF, 5 desconhecidos, 4 de texto e 2 Word (docx);
- **leitura por grupo** (a coluna de leitura é do Claude, a partir do CSV, sem texto):

| Grupo | Documentos | O que mostra | Caminho |
|---|---|---|---|
| Download vazio (0 bytes; o sha256 confere com o do CD03) | 29 | o CD03 aceitou como OK um download vazio; 11 são de 2020 | baixar de novo do FNET; o CD03 deve recusar arquivo de 0 bytes |
| VAZIO com tinta | 7 | páginas sem objeto de texto nem de imagem, mas com desenho; o OCR de teste achou de 302 a 1.322 palavras, com confiança mediana de 96,3 a 96,5 | OCR dessas páginas numa revisão do CD04 |
| PDF corrompido | 4 | nenhum leitor abre (pypdf: "Invalid object in /Pages" em 2; "Stream has ended unexpectedly" em 2) | sem recuperação pelo arquivo; baixar de novo pode resolver, se o problema veio do download |
| Word com extensão .pdf | 2 | 8.543 e 694 caracteres legíveis | extrator de docx |
| Texto | 4 | um tem 4 bytes; três têm de 0,4 a 5,9 milhões de caracteres legíveis | conferir o conteúdo antes (pode ser página de erro ou dado codificado, e não o documento) |
| Desconhecido | 5 | binário que não é PDF, Office, HTML, XML nem RTF (de 122 KB a 3,5 MB) | identificar o formato (pode ser imagem) |

- **categorias:** Relatório Gerencial 13, Aviso aos Cotistas 10, Comunicado ao Mercado 8, Assembleia 9, Fato Relevante 5, Atos de Deliberação 3, outros relatórios 2 e outras informações 1;
- **alcance:** 51 de 67.635 documentos de D1 (0,075%), em 36 FIIs (no máximo 4 por FII), entregues de 2017 a 2026.

**Correção do Claude sobre os rótulos do resumo gravado:**
- o diagnóstico pôs os 29 arquivos de 0 bytes em OUTRO_FORMATO_SEM_TEXTO_LIDO ("sem leitor; relatar como limitação"). É uma lacuna das regras, que não tinham um caso para arquivo vazio. O tipo real está certo no CSV (`vazio_0_bytes`), e a leitura correta é "download vazio, a refazer";
- da mesma forma, OUTRO_FORMATO_COM_TEXTO nos 3 arquivos de texto quer dizer caracteres legíveis, e não conteúdo do documento conferido;
- por isso, a linha "com caminho de recuperação: 12 de 51" do resumo subestima. Pela leitura correta, 38 têm caminho claro (29 downloads, 7 OCR e 2 Word), 4 talvez se recuperem com novo download e 9 precisam ser conferidos;
- o resumo gravado não foi mudado; a correção fica registrada aqui.

**Achado mais amplo, não medido:** os 7 VAZIO mostram páginas com texto desenhado como figura vetorial, sem objeto de texto nem de imagem. O CD04 as classifica como EM_BRANCO e não as manda para o OCR. A `cd04_v3` tem 636 páginas EM_BRANCO, e as que não estão nesses 7 documentos ficam em documentos que entraram no CD02. Algumas podem ter texto perdido. Fica como item da próxima revisão: renderizar as páginas EM_BRANCO, medir a tinta e mandar para o OCR as que tiverem.

**Recomendação do Claude (21h05):** registrar agora como limitação, pelo peso pequeno, e juntar as correções na próxima revisão do CD03 e do CD04:
- CD03: recusar download de 0 bytes e baixar de novo os 29 vazios e os 4 corrompidos;
- CD04: OCR das páginas EM_BRANCO com tinta; extrator de docx; conferir os 4 de texto e os 5 desconhecidos;
- corrigir o gerador das páginas de auditoria com `node --check` (seção 7.23).

Nenhuma delas é urgente para a qualificação.
