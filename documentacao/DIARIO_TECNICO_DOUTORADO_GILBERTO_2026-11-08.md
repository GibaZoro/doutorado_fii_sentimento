# DIÁRIO TÉCNICO — DOUTORADO_GILBERTO

**Data:** 08/11/2026 (domingo)  
**Próxima retomada prevista:** 09/11/2026  
**Frente:** Dataset de sentimentos — preparação dos scripts 24–27 e do universo documental  
**Estado:** diagnóstico e planejamento; **nenhuma coleta textual, treinamento de sentimento ou alteração de código foi realizada nesta etapa**.

## 1. Objetivo e decisões metodológicas

Retomar a construção de um corpus textual histórico, associado aos FIIs do núcleo quantitativo, para produzir indicadores de sentimento por FII–semana e avaliar seu valor preditivo incremental. O desenho deverá respeitar as decisões previamente relatadas das conversas com o orientador, sempre que tecnicamente viáveis; limitações exigem evidências e justificativas documentadas.

Diretrizes registradas:

1. **Universo prioritário:** 346 FIIs que foram elegíveis ao menos uma vez no cenário quantitativo principal `U0_26_13`. A elegibilidade **por semana** não deve ser modificada nem retroativamente estendida.
2. **Meta inicial:** pelo menos **200 documentos associados por FII** (meta agregada de 69.200 associações documento–FII). Meta de cobertura, **não resultado atingido**, e sem inflar contagens por duplicação de um mesmo conteúdo.
3. **Fontes prioritárias:** documentos CVM/FNET, relatórios gerenciais narrativos, notícias especializadas e datasets públicos cuja proveniência, acesso histórico e licenças sejam verificáveis. X/Twitter **não será fonte obrigatória** se exigir API paga; conteúdo social e emojis ficam condicionados à viabilidade de obtenção legítima.
4. **Preservação integral:** armazenar, quando permitido, **o arquivo originalmente obtido** (PDF, HTML, JSON etc.), o texto extraído e o texto processado; guardar hash, URL, fonte, identificação, data de publicação, data comprovada de disponibilidade, versão, data de coleta e permissões de uso. Preservação interna e direito de redistribuição pública são coisas distintas.
5. **Disponibilidade temporal:** manter `available_at` auditável, ausência de documentos distinta de neutralidade e defasagem mínima conservadora de uma semana até decisão expressa em contrário. Nunca usar data de coleta atual como disponibilidade histórica.
6. **Associação às entidades:** respeitar um fundo com diversos nomes históricos e documentos vinculados a vários FIIs; não presumir identidade por coincidência de código ou nome e não forçar *fuzzy matching*.
7. **Tipos de texto:** analisar separadamente notícias e relatórios, pois estes podem conter linguagem institucional, fatos operacionais e informação já parcialmente expressa nos atributos quantitativos.
8. **PLN:** antes de fixar um classificador, propor comparação de quatro abordagens: (A1) léxico financeiro; (A2) TF–IDF + regressão logística/SVM; (A3) Transformer de português geral ajustado; (A4) Transformer financeiro em português. Protocolo com rótulos de referência, Macro-F1, métricas por classe, calibração, estratificação por fonte e custo. Não foi escolhido ou validado modelo algum.
9. **Controle de mudanças:** nenhuma correção dos scripts 24–27 será aplicada sem apresentar **problema, fundamento, alteração, efeito sobre interfaces, testes e riscos**, seguida da aprovação do usuário. Consultar os scripts e dados efetivamente executados; o trabalho de Glaciano é referência metodológica, mas não substitui evidência da execução própria.

## 2. Auditoria de scripts e arquivos

- Existem `scripts/24_coletar_corpus_textual_fii.py` (189 linhas), `25_vincular_entidades_textuais.py` (103 linhas), `26_classificar_sentimento_textual.py` (97 linhas) e `27_integrar_sentimento_painel.py` (108 linhas), datados de 23/10/2026. Os **quatro scripts foram inspecionados por leitura**, mas **não executados**.
- `config/fontes_textuais.yaml` contém `fontes: []`: **nenhuma fonte real está ativada**. A listagem de `data/text_corpus/` mostrou somente arquivos `.gitkeep` nos caminhos consultados; nenhum corpus coletado foi identificado.
- `config/aliases_fii.csv` contém apenas `FII,alias,tipo_alias,fonte`: **sem aliases cadastrados**.
- Configuração textual: `idioma_principal: pt`; `lag_min_semanas: 1`; `exigir_available_at: true`; `descartar_sem_available_at_na_integracao: true`.
- `24`: aceita CSV, JSONL, Parquet e RSS; extrai/normaliza campos, gera hashes e IDs, identifica duplicatas, exporta Parquet, cobertura e manifesto. A variável `text_raw` já é limpa; não é preservação do conteúdo original. A regra de deduplicação e de unicidade de `document_id`, o uso de `updated` como substituto de publicação no RSS, a conversão de datas e a persistência precisam de testes.
- `25`: obtém universo de `06_painel_macro.parquet` inteiro, vincula por ticker e aliases exatos; permite múltiplas associações por documento; não aplica *fuzzy matching*. Falta cadastro de aliases e validação do escopo dos 346 elegíveis.
- `26`: prevê Transformer congelado, três probabilidades, `sentiment_score = p_positivo - p_negativo`, intensidade `abs(score)` e entropia. `model_id`, mapeamento das classes, `batch_size` e `max_length` estão `null`. **Classificador não definido, não treinado nem executado nesta etapa.** O truncamento de documentos extensos e o sentimento único de documentos multientidade exigem avaliação.
- `27`: lê corpus, links e classificação, agrupa por semana de disponibilidade + lag, agrega médias, dispersão, probabilidades e contagens, integra a `07_features.parquet` em arquivo separado; preserva `NaN` para sentimento quando não há texto. Revisar escopo, cobertura por fonte e interfaces de identificação. `07_features.parquet` não possui colunas de elegibilidade identificadas pela busca de esquema.

## 3. Propostas de revisão identificadas — P1 a P18 (**todas pendentes**)

| ID | Revisão proposta |
|---|---|
| P1 | Separar identidade documental de ocorrência de coleta para tratar duplicatas sem erro de ID. |
| P2 | Preservar o original bruto e distinguir hashes de conteúdo original/extraído/normalizado. |
| P3 | Distinguir duplicatas, republicações e versões/atualizações sob a mesma URL. |
| P4 | Tratar `published` e `updated` de RSS em campos separados, sem equipará-los automaticamente. |
| P5 | Auditar fusos, precisão e evidência de `available_at` por fonte. |
| P6 | Fortalecer validação, escrita segura e manifestos com insumos externos e hashes. |
| P7 | Construir cadastro confiável de aliases com fontes e, quando possível, validade histórica. |
| P8 | Restringir coleta/identificação específica ao universo U0 dos 346 elegíveis, sem alterar a máscara semanal. |
| P9 | Manter vínculo determinístico como referência e avaliar outras evidências documentais validadas. |
| P10 | Diferenciar correspondência detectada de vínculo efetivamente validado. |
| P11 | Tratar documentos longos sem truncamento silencioso de informação relevante. |
| P12 | Comparar e validar candidatos de PLN antes de definir modelo e mapa de classes. |
| P13 | Definir regras para empates, baixa confiança e incerteza de classificação. |
| P14 | Definir critérios de seleção/relevância dos documentos antes da inferência, sem confundir vínculo e sentimento. |
| P15 | Registrar revisão exata do modelo, tokenizer, versões e parâmetros do ambiente. |
| P16 | Investigar sentimento orientado à entidade nos documentos que mencionam vários FIIs. |
| P17 | Produzir indicadores por fonte/tipo documental, além de agregação global para comparação. |
| P18 | Auditar integração ao painel `07_features` e controle do universo/elegibilidade sem sobrescrever dados legados. |

**Importante:** a aprovação conceitual das diretrizes **não foi tratada como autorização para editar código**. Antes dos patches, apresentar plano consolidado com prioridades, dependências, testes unitários e de regressão, e obter aprovação explícita.

## 4. Preparação do ambiente

- Ambientes disponíveis: `.venv_glaciano` (herdado, manter intacto) e `.venv_gilberto` (ambiente principal para os novos scripts).
- Ambiente `.venv_gilberto` foi ativado com `source .venv_gilberto/bin/activate`; Python **3.12.3**; pip **24.0**.
- `requirements_legacy.txt` foi instalado no `.venv_gilberto`; `python -m pip check` retornou **`No broken requirements found.`**
- Versões verificadas: NumPy **2.5.2**, pandas **3.0.5**, PyArrow **25.0.1**, scikit-learn **1.9.0**, SciPy **1.18.1**. Não se deve inferir que todas as dependências adicionais de `requirements_doutorado.txt` já estejam instaladas.
- `requirements_doutorado.txt` prevê PyYAML, psutil, arch, Transformers, Torch, cvxpy e feedparser, mas a instalação adicional e suas versões efetivas ainda precisam ser planejadas e auditadas. **Não instalar ou trocar versões silenciosamente**.
- Hardware consultado: NVIDIA GeForce **RTX 3060 Laptop GPU, 6.144 MiB**; espaço disponível aproximado **936 GB**. GPU presente não comprova ainda funcionamento do PyTorch/CUDA.

## 5. Verificação concluída do universo elegível

Arquivo de origem: `data/processed/06_painel_macro.parquet` (**127 colunas**). `data/processed/07_features.parquet` apresenta **590 colunas**.

| Indicador | Resultado |
|---|---:|
| Linhas no painel quantitativo | **162.017** |
| FIIs distintos no painel | **503** |
| `elegivel`: observações / fundos distintos | **87.851 / 346** |
| `elegivel__U0_26_13`: observações / fundos | **87.851 / 346** |
| `elegivel__S5_sem_atividade_recente`: observações / fundos | **89.279 / 356** |
| Divergências linha a linha `elegivel` versus U0 | **0** |
| Fundos do U0 com ao menos um `DNOME` | **345** |
| Fundo do U0 sem `DNOME` | **MAGM11** |
| Fundos do U0 com mais de um `DNOME` distinto | **241** |

Múltiplos `DNOME` podem representar abreviações, atualizações cadastrais ou alterações formais de nome; **não equiparar automaticamente**. `DFIIC` apresentou valores numéricos nos exemplos e **não é identificação nominal/CNPJ presumível**.

Arquivo B3 `data/external/fundosListados-18-02-26.csv`: codificação **cp1252**, separador **`;`**, colunas `Razão Social`, `Fundo`, `Código`. O cruzamento **exploratório**, pela retirada do sufixo numérico do ticker, produziu: **345 candidatos únicos, 1 código com múltiplos registros, 0 sem candidato**. Essa heurística **não comprova identidade jurídica**. Verificar o caso ambíguo e `MAGM11`; confrontar identificadores históricos B3/CVM/CNPJ/ISIN existentes na reconciliação do projeto.

## 6. Pendências imediatas e ordem de retomada

1. **Executar somente leitura** para identificar o cadastro B3 correspondente a `MAGM11` e o ticker com código-base ambíguo. O comando já foi fornecido na última resposta; **ainda não houve retorno de execução**.
2. Auditar nomes alternativos dos 346 FIIs, suas fontes, variações e períodos de observação, com checagem independente por identificadores oficiais disponíveis no pipeline.
3. Definir proposta de **cadastro mestre de entidades** e sua metodologia de validação; **não criar arquivo oficial nem sobrescrever `aliases_fii.csv` sem aprovação**.
4. Consolidar P1–P18, incluindo política de retenção de documentos originais, testes contra *look-ahead*, deduplicação, versão e verificação da integridade das interfaces 24–27. Submeter o plano ao usuário antes de editar scripts.
5. Auditar fontes e licenças; só então habilitar fontes verificadas e efetuar coleta-piloto com aproximadamente 15–20 FIIs (tamanho preliminar, sujeito a decisão), com cobertura temporal e documental explicitadas.
6. Após corpus e anotação de referência, comparar as quatro abordagens de PLN, testar por fonte e avaliar contribuição incremental pelo mesmo protocolo temporal do núcleo quantitativo.

### Primeiro comando a executar amanhã (somente leitura)

```bash
cd /home/gilberto_junior/projetos/Doutorado_Gilberto
source .venv_gilberto/bin/activate

python - <<'PY'
import re
import pandas as pd

p = pd.read_parquet(
    'data/processed/06_painel_macro.parquet',
    columns=['FII', 'DNOME', 'elegivel__U0_26_13']
)
p['FII'] = p['FII'].astype('string').str.upper().str.strip()
validos = sorted(p.loc[p['elegivel__U0_26_13'].eq(True), 'FII'].dropna().unique())

b3 = pd.read_csv(
    'data/external/fundosListados-18-02-26.csv',
    sep=';', encoding='cp1252', dtype='string'
)
b3['Código'] = b3['Código'].str.upper().str.strip()

print('=== MAGM11 NO PAINEL ===')
x = p.loc[p['FII'].eq('MAGM11')]
print('Linhas:', len(x), '| elegiveis:', int(x['elegivel__U0_26_13'].eq(True).sum()))
print('Nomes DNOME nao nulos:', x['DNOME'].dropna().nunique())
print('=== MAGM NO CADASTRO B3 ===')
print(b3.loc[b3['Código'].eq('MAGM'), ['Código', 'Fundo', 'Razão Social']].to_string(index=False))

print('=== CODIGOS COM MULTIPLOS REGISTROS B3 ===')
n = 0
for fii in validos:
    codigo = re.sub(r'\d{1,2}$', '', fii)
    registros = b3.loc[b3['Código'].eq(codigo), ['Código', 'Fundo', 'Razão Social']]
    if len(registros) > 1:
        n += 1
        print('FII:', fii, '| codigo-base:', codigo, '| registros:', len(registros))
        print(registros.to_string(index=False))
print('Fundos com ambiguidades:', n, '| universo:', len(validos))
PY
```

## 7. Estado de encerramento

**Confirmado:** infraestrutura básica do ambiente Gilberto, universo dos 346 FIIs no U0, 87.851 observações elegíveis, 241 fundos com múltiplos nomes, ausência de `DNOME` para MAGM11, existência dos scripts 24–27 e necessidade de revisar interfaces.  
**Não realizado:** nenhuma coleta do corpus; nenhum dataset histórico de sentimento concluído; nenhum treinamento/comparação de classificadores; nenhuma alteração dos scripts 24–27; nenhum teste de capacidade preditiva incremental.  
**Ponto exato de retomada:** verificar `MAGM11` e o único código-base ambíguo da B3; depois preparar o cadastro mestre e a proposta formal de patches para aprovação.
