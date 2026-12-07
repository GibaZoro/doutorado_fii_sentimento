# PROPOSTA CD03 v1 — Coletor de documentos FNET (etapa 24a do corpus textual)

**Data:** 11/11/2026 · **Estado:** proposta para aprovação; nenhum código escrito.  
**Escopo do piloto:** 20 FIIs de `data/text_corpus/registry/pf00_v2/pf00v2_amostra_piloto_aprovada.csv`, documentos de toda a vida de cada fundo (2010–2026).

## 1. Problema

O CD02 v1.1 (candidato do script 24) só ingere arquivos locais com texto já extraído; não baixa nem extrai documentos. Não existe no projeto nenhuma camada que obtenha, do FNET, os documentos textuais dos FIIs (relatórios gerenciais, fatos relevantes, comunicados etc.) preservando o original, a versão e a data de entrega. O cache atual de `data/raw/fnet/` contém apenas avisos estruturados de rendimentos (categoria 14/tipo 41), usados pelo 02c.

## 2. Fundamento e evidências (sondagem de 11/11/2026, poucas requisições)

- **Consulta:** `pesquisarGerenciadorDocumentosDados` (o mesmo endpoint do 02c), filtrando `tipoFundo=1` e `cnpjFundo` pontuado; máximo de 200 registros por página (paginação por `s`).
- **Status e versões:** sem o parâmetro `situacao`, a consulta devolve **todos** os estados. Exemplo (CNPJ 41.320.997/0001-44): 235 registros = 222 ativos (AC) + 8 cancelados (CC) + 5 inativos (IC); versões 1 a 3. Inclui Relatório Gerencial cancelado e inativo.
- **Data de entrega:** campo `dataEntrega` com precisão de minuto (ex.: `15/05/2025 16:20`); `dataReferencia` é a competência. Outros campos úteis: `id`, `categoriaDocumento`, `tipoDocumento`, `especieDocumento`, `status`, `descricaoStatus`, `versao`, `modalidade` (AP = apresentação; reapresentações por exigência/espontânea), `fundoOuClasse`, `nomePregao`, `descricaoFundo`, `informacoesAdicionais`. O campo `cnpjFundo` vem nulo na resposta → o CNPJ consultado precisa ser registrado pelo coletor.
- **Original:** `downloadDocumento?id=N` devolve o arquivo do administrador (no exemplo, `application/pdf`, 838 kB) com nome `41320997000144-REL15052025V01-000905371.pdf`, isto é, **CNPJ + tipo + data + versão + id** → evidência independente para conferir a identidade.
- **Categorias (ids):** 7 Relatórios; 1 Fato Relevante; 3 Comunicado ao Mercado; 4 Aviso aos Cotistas; 2 Assembleia; 11 Atos de Deliberação do Administrador; 10 Outras Informações; 6 Informes Periódicos; 14 Aviso aos Cotistas – Estruturado; 8 Oferta Pública de Distribuição; 13 Laudo de Avaliação; entre outras.
- **Volume:** o fundo do exemplo (desde 2022) tem ~41 relatórios gerenciais e ~70 documentos textuais em 4,5 anos → a meta de 200 por fundo provavelmente só será atingida por fundos antigos; o piloto vai medir.
- **Identidade:** o 02c obtém o CNPJ pelo ISIN no informe mensal da CVM, mas guarda **um CNPJ por ISIN** (o primeiro ano). Após a RCVM 175, parte dos FIIs passou a ter CNPJ de classe (`fundoOuClasse = Classe`; MAGM11 tem CNPJ de fundo e de classe) → documentos podem estar sob mais de um CNPJ.

## 3. Alteração proposta

Script novo `scripts/cd03_coletar_documentos_fnet.py`. **Não altera nenhum script existente.** Padrão do cd01/CD02: pré-visualização por padrão; `--write` publica pasta nova; nunca sobrescreve; rede só com `--allow-network`.

### Estágio 0 — CNPJs por FII (sem rede)
- Entrada: `cd01_associacoes_isin.parquet` (ISINs validados por FII) + zips já em cache `data/raw/cvm/02a_cvm_inf_mensal_{2016..2026}.zip`.
- Saída: **todos** os pares (FII, ISIN, CNPJ, coluna de origem, primeiro e último mês observados), lendo as variantes de coluna existentes (ex.: `CNPJ_Fundo_Classe`, `CNPJ_Fundo`). MAGM11 recebe também os CNPJs informados (estado pendente de conferência).
- FII sem CNPJ resolvido fica registrado como `SEM_CNPJ`, sem busca por nome.

### Estágio 1 — Metadados (rede; leve)
- Para cada CNPJ: paginação completa, sem filtro de categoria e de situação. Cada resposta bruta é gravada como veio (JSON), com URL, parâmetros, horário UTC e cabeçalhos HTTP.
- Inventário: uma linha por documento FNET (`id`), com todos os campos, CNPJ(s) consultado(s) e FII(s) associado(s). Mesmo `id` vindo de dois CNPJs vira uma linha só, com ambos registrados.

### Estágio 2 — Originais (rede; pesado)
- Baixa somente as categorias textuais aprovadas (seção 6, decisão D1), **todas as versões e estados**.
- Grava os bytes exatamente como recebidos: `data/text_corpus/raw/fnet/documentos/<id>/<sha256>.<ext>` + `<id>.meta.json` (URL, status HTTP, Content-Type, nome do arquivo informado, bytes, sha256, horário da coleta).
- Confere o CNPJ do nome do arquivo com o CNPJ consultado; divergência = `ALERTA_IDENTIDADE` (não bloqueia, não descarta).
- Retomada: arquivo existente com o mesmo sha256 é reaproveitado; nunca regravado.

### Saídas publicadas (pasta nova, ex.: `data/text_corpus/registry/cd03_v1/`)
- `cd03_cnpjs_fii.parquet` (estágio 0) · `cd03_inventario_fnet.parquet` (estágio 1) · `cd03_downloads.parquet` (estágio 2) · `cd03_cobertura.csv` (FII × ano × categoria × status) · `cd03_manifesto.json` (hashes de script, insumos e saídas; parâmetros; contagens).

### Regra temporal (para o CD02 depois)
- `published_at = available_at = dataEntrega`, interpretada no fuso America/Sao_Paulo e convertida para UTC; evidência registrada: "data de entrega na grade pública do Fundos.NET". `dataReferencia` fica como competência, nunca como disponibilidade. A defasagem mínima de 1 semana do projeto continua valendo.

## 4. Efeito nas interfaces

- Scripts 00–27, CD02 v1.1 e cd01: **sem alteração**.
- `data/raw/fnet/` (cache do 02c): **não tocado**; o CD03 grava em `data/text_corpus/raw/fnet/`.
- Próxima etapa (CD04, extração PDF/HTML → texto com método declarado) lerá `cd03_downloads.parquet` e produzirá a entrada `local_parquet` do CD02 (`title`, `text`, `published_at`, `available_at`, `url`, `artifact_path`, `extraction_method`, `availability_evidence`).
- Dependências: biblioteca padrão + pandas/pyarrow já instalados. Nenhuma instalação nova.

## 5. Testes (`--self-test`, offline, com respostas simuladas)

1. Paginação: 3 páginas simuladas → inventário com todos os registros, sem duplicata.
2. Mesmo `id` sob dois CNPJs → uma linha, dois CNPJs registrados.
3. Estados AC/IC/CC e versões 1–3 preservados; nada filtrado por status.
4. `dataEntrega` → UTC correto, inclusive data em horário de verão antigo (ex.: jan/2018) e formato inválido → nulo + motivo.
5. Nome de arquivo com CNPJ divergente → `ALERTA_IDENTIDADE`.
6. Filtro de categorias aplicado só ao estágio 2 (metadados de todas as categorias continuam no inventário).
7. Retomada: segunda execução não baixa de novo nem altera arquivo existente.
8. Bloqueio de sobrescrita da pasta publicada e recusa de destino fora do projeto.
9. Sem `--allow-network`, qualquer tentativa de acesso à rede falha.

## 6. Decisões para aprovação

- **D1 — Categorias com download do original no piloto:** 7 Relatórios, 1 Fato Relevante, 3 Comunicado ao Mercado, 4 Aviso aos Cotistas (não estruturado), 2 Assembleia, 11 Atos de Deliberação do Administrador, 10 Outras Informações. Fora do download (só metadados): 6 Informes Periódicos e 14 Aviso Estruturado (já usados no painel quantitativo), Regulamento, Oferta Pública, Laudos e demais categorias jurídicas/cadastrais. A seleção para sentimento (o que é texto opinativo × institucional) fica para depois do piloto, com os números na mão.
- **D2 — Regra temporal** da seção 3.
- **D3 — Nome e local:** `scripts/cd03_coletar_documentos_fnet.py`; brutos em `data/text_corpus/raw/fnet/`; publicação em `data/text_corpus/registry/cd03_v1/`.
- **D4 — Ritmo de coleta:** 1 conexão por vez, pausa de 0,5 s entre requisições, timeout curto com até 6 tentativas (experiência do 02c); User-Agent identificando uso acadêmico.

## 7. Riscos e mitigação

| Risco | Mitigação |
|---|---|
| FNET instável (requisições penduradas) | timeouts curtos, retentativas, retomada por cache |
| CNPJ ausente ou incompleto (classe RCVM 175) | todos os pares ISIN–CNPJ da CVM; `SEM_CNPJ` explícito; conferência pelo nome do arquivo |
| Documentos antes de jun/2016 escassos | medido e reportado na cobertura; não preenchido |
| Fuso de `dataEntrega` não documentado pela B3 | premissa explícita (America/Sao_Paulo) + defasagem de 1 semana absorve erro de horas |
| PDFs digitalizados sem texto | detectado no CD04; OCR só se o volume justificar |
| Volume em disco | estimativa do piloto ~20 FIIs × ~150 docs × ~1 MB ≈ 3 GB; universo completo ~40 GB (936 GB livres) |
| Uso dos documentos | divulgação regulatória pública; arquivo interno; pacote público com ids, hashes e indicadores |

## 8. Execução após aprovação

1. Escrevo o script e o `--self-test`; você roda o self-test.
2. Estágio 0 sem rede (pré-visualização) → conferimos os CNPJs dos 20 FIIs.
3. Estágio 1 com rede (metadados) → conferimos a cobertura antes de baixar arquivos.
4. Estágio 2 (originais) → `--write`, manifesto e importação do registro no diário.
