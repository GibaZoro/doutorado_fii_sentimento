# DIÁRIO TÉCNICO — DOUTORADO_GILBERTO

**Data:** 11/11/2026 (quarta-feira) — **versão 2**, encerramento do dia. Esta versão é o registro completo do dia. A v1 (14h56) é mantida sem alteração.

**Frente:** Dataset de sentimentos. O dia cobriu a reconstrução do estado, a auditoria de fontes, o ambiente textual, a amostra do piloto, o coletor FNET (CD03) e a primeira coleta publicada.

**Estado:**
- A coleta FNET do piloto (20 FIIs) foi concluída e publicada em `data/text_corpus/registry/cd03_v1/`.
- **Nenhum script 00–27 foi alterado.**
- Novo script: `scripts/cd03_coletar_documentos_fnet.py`, da v1 à v1.3, cada versão proposta e aprovada antes da instalação.
- Novo insumo versionado: `config/cd03_decisoes_identidade.csv`.
- O ambiente `.venv_gilberto` recebeu os 11 pacotes da Fase A.

## 0. Lacuna documental 09–10/11

- Não há diário de 09/11 nem de 10/11.
- O estado desse período foi reconstruído a partir dos arquivos do projeto: datas de modificação, manifestos e conteúdo dos scripts.
- A conversa compartilhada de outra ferramenta, consultada nesta data, tratava da revisão do artigo e dos slides da qualificação, e não do trabalho de 09/11.

## 1. Decisões do usuário nesta data

1. Os scripts da continuação rodam no `.venv_gilberto`.
2. Período do corpus: 2010–2026 (duração do painel), apenas os 346 FIIs do `U0_26_13`. Os documentos são coletados ao longo de toda a vida do fundo; a máscara semanal de elegibilidade só é aplicada na modelagem.
3. Somente fontes auditáveis.
4. Preservar todos os arquivos originais das fontes do dataset de sentimento.
5. Piloto aprovado: **somente FNET**, com 15–20 FIIs.
6. Bibliotecas da Fase A aprovadas e instaladas.
7. **Amostra do piloto PF00 v2 aprovada** (seção 6).
8. Notícias: explorar datasets gerais do mercado financeiro brasileiro (Kaggle/Hugging Face) e filtrar FIIs. Há interesse no corpus do FinBERT-PT-BR. Os direitos de uso continuam indefinidos e serão levados ao orientador.
9. Rótulos: ainda não definidos. Os datasets rotulados encontrados servirão de benchmark externo e de referência bibliográfica.
10. **Proposta CD03 v1 aprovada**, com as decisões D1–D4 (seção 7.1).
11. **Patches CD03 v1.1, v1.2 e v1.3 aprovados.** A v1.1 foi aprovada de forma explícita. A v1.2 e a v1.3 foram aprovadas com a execução, pelo usuário, dos blocos de instalação apresentados como "só se aprovar".
12. **Exclusões de identidade aprovadas:** KISU11 × 65.923.811/0001-00 e TRXF11 × 63.134.454/0001-75. O registro foi copiado para `config/` (seção 7.5).

## 2. Estado reconstruído (09/11)

- `scripts/cd01_construir_cadastro_identidades_fii.py` foi executado em 09/11 às 13:03 UTC. Saída: `data/text_corpus/registry/cd01_v1/`.
  - 346 FIIs; 840 pares FII–nome; 793 nomes normalizados; 1 nome compartilhado.
  - 329 FIIs com ISIN validado em proventos.
  - MAGM11 tem CNPJs informados pelo usuário. Situação: `INFORMADO_PENDENTE_CONFERENCIA_DOCUMENTAL_LOCAL`, conferida no FNET nesta data (seção 7.5).
- `scripts/24_coletar_corpus_textual_fii_candidato.py` (CD02 v1) e `..._candidato_v1_1.py` (CD02 v1.1) foram criados em 09/11 e **nunca executados com `--write`**.
- **Self-test do CD02 v1.1 em 11/11: APROVADO.**
- Limite do CD02 v1.1: ingere apenas CSV/JSONL/Parquet locais com texto já extraído, e RSS.
- `config/fontes_textuais.yaml` e `config/aliases_fii.csv` continuam vazios.
- `data/raw/fnet/` (56.112 arquivos) guarda os avisos de rendimentos do 02c. Não contém relatórios gerenciais.

## 3. Auditoria de fontes (resumo)

O detalhamento está no documento `claude/inventario_fontes_textuais.md` do Projeto Doutorado (claude.ai).

- **FNET:** fonte principal. Desde jun/2016, os documentos de FII são enviados exclusivamente pelo Fundos.Net (Ofício-Circular CVM/SIN 4/2016). Todas as versões são guardadas; `available_at` é a entrega de cada versão.
- **CC-NEWS, GDELT e Wayback:** úteis para descobrir notícias e provar quando foram publicadas. Não dão direitos sobre o conteúdo.
- **Portais de notícias diretos:** bloqueados até haver autorização (termos de uso, LDA, PL 2338/2023).
- **Excluídos:** relatórios pagos, X/Twitter e fóruns.

## 4. Datasets e rótulos (resumo)

- Nenhum dataset de notícias sobre FIIs com licença aberta foi encontrado.
- O corpus do FinBERT-PT-BR não foi publicado. O modelo é público (Apache 2.0) e é candidato à abordagem A4.
- Fontes úteis para rótulos e benchmark:
  - Januário et al. (CC BY-NC 4.0);
  - Abilio, Coelho e Silva 2026 (CC BY-NC 4.0);
  - Financial PhraseBank traduzido para o português.
- Referências em `referencias_pln_sentimento.bib`.

## 5. Ambiente `.venv_gilberto` — Fase A

- 11 pacotes instalados por lock com hash: `env/requirements_texto_fase_a.lock.txt`, com `pip install --no-deps --require-hashes`.
- Pacotes: beautifulsoup4 4.15.0, cffi 2.1.1, charset-normalizer 3.5.2, cryptography 50.0.2, lxml 6.1.3, pdfminer.six 20260107, pdfplumber 0.11.10, pycparser 3.12, pypdf 7.0.1, pypdfium2 5.15.2, soupsieve 4.1.
- `pip check` sem problemas. A comparação de freeze mostra apenas os 11 pacotes adicionados, nenhum alterado.

## 6. Amostra do piloto FNET (PF00 v2, aprovada)

- **20 FIIs:** ABCP11, BNFS11, BROF11, CARE11, EDFO11, EQIR11, GTWR11, HGCR11, KFOF11, KISU11, MAGM11, RBFM11, RBOP11, RBRP11, RECD11, RECM11, TRXF11, VCRR11, VGIR11, VSHO11.
- Critérios, coortes, insumos e hashes: ver a v1 deste diário, seção 6. A PF00 v1 foi substituída por viés de coorte.
- Lista aprovada: `data/text_corpus/registry/pf00_v2/pf00v2_amostra_piloto_aprovada.csv`, sha256 b84bbf6f2357defb7127832f995c7718fdd7b4a1a413cea548156ae45a162fa7.

## 7. Coletor FNET — CD03

### 7.1 Proposta v1 e decisões D1–D4 (`documentacao/PROPOSTA_CD03_coletor_fnet_v1.md`)

**D1 — Categorias com download do original:**
- 7 Relatórios
- 1 Fato Relevante
- 3 Comunicado ao Mercado
- 4 Aviso aos Cotistas (não estruturado)
- 2 Assembleia
- 11 Atos de Deliberação do Administrador
- 10 Outras Informações

Todas as versões e estados são baixados. As demais categorias ficam só nos metadados. A escolha do que entra na análise de sentimento fica para depois do piloto.

**D2 — Regra temporal:** `available_at` = `dataEntrega` do FNET, lida em America/Sao_Paulo e convertida para UTC. Quando o horário é ambíguo ou inexistente, vale o UTC mais tardio. `dataReferencia` é competência e nunca indica disponibilidade.

**D3 — Locais:**
- script: `scripts/cd03_coletar_documentos_fnet.py`
- originais e metadados brutos: `data/text_corpus/raw/fnet/`
- publicação: `data/text_corpus/registry/cd03_v1/`

**D4 — Ritmo:** uma conexão por vez; pausa de 0,5 s; timeout de 15 s; até 6 tentativas; User-Agent acadêmico.

Estágios do coletor: `cnpjs` (sem rede), `metadados`, `documentos` e `publicar`.
- Sem `--write`, o coletor só mostra uma prévia; a rede só é usada com `--allow-network`.
- A camada bruta só recebe acréscimos e nunca é regravada.
- Cada publicação vai para uma pasta nova.

### 7.2 Versões do script

| Versão | sha256 | Mudança | Local |
|---|---|---|---|
| v1 | 528f77a45d421bda65186f7729564b58c243348e472948b417e26b540a2fc739 | Coletor em 4 estágios | `archive/CD03_R01_20261111/` |
| v1.1 | d5cfa809fb342a827fc4ab23e0caaa22936401bfd98afe8b783f63be207d0327 | Reserva pelo ISIN do demonstrativo mais recente, só para FII sem CNPJ; diagnóstico de identidade | `archive/CD03_R02_20261111/` |
| v1.2 | 91e1bed092c2cd08b73099d6da8c931a62ff8cf9de23710ad655b22992c1e395 | Correção de `int('')` para CNPJ sem documentos com strings pyarrow; alertas por nome de pregão | `archive/CD03_R03_20261111/` |
| v1.3 | 937a9fdba50be82b50b1270679b3a36a94ba6103804579d8f8e1ea99e7a029f9 | Sobreposição de ISIN na CVM + registro de decisões de identidade | `scripts/` (vigente) |

- As propostas `PROPOSTA_CD03_v1_1_patch.md`, `_v1_2_patch.md` e `_v1_3_patch.md` estão em `documentacao/`.
- Self-test da v1.3 no ambiente do projeto: **APROVADO**, com 14 grupos de teste.

### 7.3 Execução

1. **Estágio 0 (v1):** 20 FIIs e 22 CNPJs. O RECD11 ficou `SEM_CNPJ`, porque o ISIN validado BRRECDCTF004 não consta na CVM.
2. **Estágio 1 (v1, run `20261111T152034Z_ed2343`):** os 22 CNPJs completos, com 9.914 documentos distintos.
3. **Lote de 50 originais (v1):** 50 baixados, nenhuma falha, nenhum alerta.
4. **v1.1:** o RECD11 foi resolvido pela reserva.
   - ISIN BR0HV6CTF003, do demonstrativo de 2026-09-01, ligado ao CNPJ 53.260.548/0001-37.
   - O estágio 1 rodou só para esse CNPJ (run `20261111T173254Z_cbc5db`): 128 documentos.
   - Inventário: 10.042 documentos, dos quais 4.604 em D1.
5. **v1.2:** o diagnóstico de identidade apontou dois CNPJs suspeitos.
   - KISU11, CNPJ 65.923.811/0001-00, com pregão "FII RRES".
   - TRXF11, CNPJ 63.134.454/0001-75, sem nome de pregão.
6. **Download completo (v1.2, run `20261111T204336Z_cfff93`):**
   - 4.552 originais baixados, 2 falhas (ids 484977 e 517081), nenhum alerta.
   - Retentativa com a v1.3: os 2 documentos baixados.
7. **v1.3:** 2 conflitos detectados, 2 exclusões, 0 pendentes. Inventário atribuído: 9.973 documentos, dos quais 4.582 em D1.
8. **Publicação (v1.3):** `data/text_corpus/registry/cd03_v1/`, com os arquivos:
   - `cd03_cnpjs_fii.parquet`
   - `cd03_inventario_fnet.parquet`
   - `cd03_downloads.parquet`
   - `cd03_cobertura.csv`
   - `cd03_identidade.csv`
   - `cd03_decisoes_identidade.csv`
   - `cd03_manifesto.json`, que contém os sha256 das saídas e dos insumos

### 7.4 Resultados

**Contagens da publicação:**
- 20 FIIs, nenhum sem CNPJ.
- 21 CNPJs atribuídos, todos com coleta completa.
- 0 pares pendentes e 2 excluídos por decisão.
- 9.973 documentos no inventário, dos quais 4.582 em D1.
- 4.582 downloads OK; 0 falhas; 0 pendentes.
- 0 alertas de identidade, 0 datas de entrega inválidas e 0 divergências de metadados.
- 0 pares com alerta de pregão.

**Originais na camada bruta:**
- 4.604 arquivos: os 4.582 atribuídos e 22 dos CNPJs excluídos, baixados pela v1.2 antes da exclusão. Esses 22 ficam guardados pelo id, fora do inventário.
- Formatos: 4.598 PDF (todos com assinatura `%PDF-`) e 6 XML (`text/xml`).
- O CNPJ no nome do arquivo confere nos 4.604.
- Tamanho: de 2.451 B a 10,1 MB; mediana de 311 kB; total de 3,39 GB.

**Cobertura temporal:**
- Não há nenhum documento antes de 2016. As primeiras entregas são de junho de 2016 (BNFS11, em 01/06/2016), o que é coerente com o OC CVM/SIN 4/2016.
- Para o FNET, a série textual começa em jun/2016. As semanas anteriores ficam como "sem documento", e não como neutras.
- A tabela final está em `cd03_cobertura.csv`.

### 7.5 Identidade e decisões

- **RECD11 e RECM11:** separados corretamente. O RECD11 tem o pregão "FII RECD" em 128 documentos; o RECM11, "FII RECM" em 132.
- **MAGM11:** o FNET confirma que se trata do fundo (60.395.755/0001-64, "MAG MULT FII RESPONSABILIDADE LIMITADA") e da classe (60.355.424/0001-09, "MAG MULTIESTRATÉGIA CLASSE…") do mesmo MAG Multiestratégia, com o pregão "FII MAGM" nos dois. Com isso, a pendência de conferência documental fica **encerrada pelos metadados do FNET**.
- **`nomePregao`:** é o nome de pregão atual da B3, abreviado, e se repete em todos os documentos do CNPJ. Em 15 de 23 pares ele não contém o código do FII, por isso não serve como teste de código.
- **Conflitos de ISIN na CVM:** em ambos os casos, outro fundo declarou no informe mensal o ISIN do FII.

  | FII | CNPJ excluído | Fundo real | Sobreposição com o CNPJ do FII |
  |---|---|---|---|
  | KISU11 | 65.923.811/0001-00 | Riviera Residencial, pregão FII RRES, constituído em 30/03/2026 | 3 meses (2026-07 a 2026-09) |
  | TRXF11 | 63.134.454/0001-75 | Liquidez Projetos GD, classe sem pregão | 11 meses (2025-11 a 2026-09) |

  - No KISU11, o CNPJ do Kilima não informa esse ISIN em mai–jun/2026. Por isso, a sobreposição é de 3 meses, e não dos 5 citados na proposta. A decisão não muda.
  - Decisão: **EXCLUIR**. O registro está em `config/cd03_decisoes_identidade.csv` (sha256 401f5816d504c83dcf217ab52bd2c7db2e8506689ab1a102b48d47d550522d09), com os ids do FNET e os nomes da CVM como evidência.
- **Lição para a escala de 346 FIIs:** o `Codigo_ISIN` do informe mensal da CVM não é confiável sozinho. A v1.3 detecta esses casos automaticamente e bloqueia a publicação até haver uma decisão registrada.

## 8. Observação sobre o núcleo do mestrado (somente leitura; nada alterado)

- **02c:** monta o mapa ISIN → CNPJ com `setdefault` e fica com o primeiro `CNPJ_Fundo_Classe` visto (a partir de 2021). No KISU11 e no TRXF11, o CNPJ escolhido é o correto.
- **03:** escolhe o CNPJ pela moda depois de `drop_duplicates`, o que na prática dá o menor CNPJ em ordem lexicográfica. Nesses dois casos o resultado é correto, mas por acaso.
- O próprio 03 registra 87 ISINs que aparecem sob mais de um CNPJ. **Fica proposta uma auditoria dessas associações**, como nova pendência, sem alteração de script agora.

## 9. Incidentes e correções

1. **Self-test da v1.1 reprovado no ambiente do projeto.**
   - Erro: `ValueError: invalid literal for int() with base 10: ''` em `tabela_identidade`, para um CNPJ sem documentos com strings pyarrow.
   - O bloco de comandos não condicionava a instalação ao resultado do teste. Por isso, a v1.1 entrou em `scripts/` e foi usada nos estágios 0 e 1 e na prévia.
   - Os resultados continuam válidos, porque o caminho com erro não é atingido com os dados reais.
   - Correção na v1.2. Desde então, os blocos de instalação só copiam o script se o self-test passar.
2. **Log do estágio 2 vazio durante a execução.** A saída do Python para arquivo fica em buffer. O progresso foi acompanhado pela contagem dos `.meta.json`. Em execuções longas, usar `python -u`.
3. **Trecho de cobertura com erro.** O módulo era carregado sem registro em `sys.modules` (dataclass + importlib). O trecho foi corrigido; o arquivo `cd03_cobertura_previa.txt` ficou vazio.
4. **2 falhas de download.** Recuperadas na retentativa.

## 10. Pendências e ordem de retomada

1. **CD04 — extrator de texto.**
   - Proposta formal antes do código.
   - Converte PDF (4.598) e XML (6) em texto, com o método declarado, para alimentar o CD02 (`local_parquet`).
   - Precisa medir a proporção de PDFs sem camada de texto. OCR fica fora da Fase A.
2. **Seleção para sentimento dentro de D1** (texto opinativo × institucional), com os números do piloto.
3. **Direitos das notícias:** levar ao orientador; montar o registro de datasets candidatos.
4. **Protocolo de anotação**, antes do script 26.
5. **Auditoria ISIN → CNPJ do script 03** (87 ISINs com mais de um CNPJ). Nova pendência; sugestão de numeração: P19.
6. **P1–P18** continuam pendentes. O piloto gera evidência para P2–P5, P7–P11 e P16.
7. **Cópia de segurança** da camada bruta textual (`data/text_corpus/raw/`, 3,39 GB) fora do WSL.
8. **Planejamento da escala para os 346 FIIs**, por extrapolação ingênua do piloto: cerca de 80 mil documentos em D1, cerca de 60 GB e cerca de 20 h de download no ritmo de 65 por minuto. Os conflitos de ISIN exigirão decisões registradas.

## 11. Estado de encerramento

**Confirmado:**
- CD02 v1.1 aprovado no self-test.
- Ambiente Fase A instalado.
- Amostra do piloto aprovada.
- CD03 v1.3 aprovado no self-test do projeto.
- Coleta FNET dos 20 FIIs concluída: 9.973 documentos no inventário e 4.582 originais D1, todos baixados.
- Duas exclusões de identidade registradas.
- Publicação `cd03_v1` concluída.

**Não realizado:**
- extração de texto;
- vínculo documento–FII no CD02;
- anotação;
- classificação de sentimento;
- alteração dos scripts 24–27.

**Ponto de retomada:** proposta formal do CD04 (extrator de texto).
