# PROPOSTA CD05 v1 — Seleção do corpus FNET para sentimento e ligação ao CD02

- **Data:** 13/11/2026
- **Situação:** aguarda aprovação
- **Entrada:** `data/text_corpus/registry/cd04_v2/`, com V3 e V5 aprovados
- **Diagnóstico:** `registros/2026-11-13/diag_selecao_d1/`, somente leitura

## 1. Problema

A `cd04_v2` entrega 4.535 documentos D1 com texto. Nem todo esse texto serve para medir sentimento:

- **Texto numérico.** As tabelas de Rentabilidade (398 documentos) se repetem em 100% do texto, na mediana. Os avisos de rendimentos (245 documentos) se repetem em 90%. A informação deles é numérica e já está no painel quantitativo (proventos e preços).
- **Texto procedimental.** Editais, atas, instrumentos de alteração de regulamento e laudos descrevem procedimentos e atos jurídicos.
- **Modelo fixo dentro do relatório gerencial.** Na mediana, 68% do texto de um relatório gerencial reaparece em 5 ou mais documentos. Dentro do mesmo FII, a repetição sobe para 82%: descrição do fundo, quadro de informações, avisos legais.
- **Limite de tamanho no script 26.** O 26 classifica o texto com um modelo Transformer, que tem tamanho máximo de entrada (`max_length`). Um relatório de 18 mil caracteres é cortado e só o começo é lido.
- **Retificações.** 412 documentos têm versão maior que 1, e os status variam entre AC, CC e IC (seção S2).

A literatura aponta o risco de usar esse texto sem filtro. Classificadores de polaridade forçam frases sem opinião para "positivo" ou "negativo". Por isso, separar fato de opinião é uma etapa essencial da análise de sentimento (Chaturvedi et al., 2018).

## 2. Diagnóstico (documentos que entram no CD02)

| Grupo | O que contém | Documentos | Caracteres (% do total) | Repetição mediana entre documentos* | Repetição mediana no mesmo FII* |
|---|---|---|---|---|---|
| **G1 — Comunicação da gestão** | Relatório Gerencial, Outros Relatórios, Relatório Anual | 1.707 | 36,8 mi (57%) | 0,67 | 0,82 |
| **G2 — Eventos** | Fato Relevante, Comunicado ao Mercado | 1.013 | 5,7 mi (9%) | 0,26 | 0,51 |
| **G3 — Governança** | Assembleia (edital, ata, proposta, laudo…), Atos do Administrador | 1.132 | 19,5 mi (30%) | 0,23 | 0,69 |
| **G4 — Estruturado/numérico** | Aviso aos Cotistas, Rentabilidade, Perfil do Fundo | 660 | 1,9 mi (3%) | 1,00 | 1,00 |
| **G5 — Outros** | Outras Informações / Outros Documentos | 23 | 0,8 mi (1%) | 0,46 | 0,62 |

\* Proporção dos caracteres em frases (com pelo menos 40 caracteres e dígitos normalizados) que também aparecem em 5 ou mais documentos, ou em outro documento do mesmo FII. **Atenção:** o diagnóstico contou repetições com o corpus inteiro, inclusive documentos posteriores. A regra proposta em S3 só olha para documentos anteriores.

Os 20 FIIs aparecem em G1 e G2 em todos os anos de 2016 a 2026. Em G1, cada FII tem mediana de 90 documentos.

## 3. Decisões propostas

### S1 — Quais grupos de documentos entram na análise de sentimento

| Opção | Descrição | Prós | Contras |
|---|---|---|---|
| A | Todos os grupos, com o mesmo tratamento | Cobertura máxima | Mistura tabelas e texto jurídico com opinião; G3 tem 30% do texto e pouca avaliação (1,3 termo avaliativo por mil palavras, contra 6,2 em G1) |
| **B (recomendada)** | **G1 e G2 na análise principal; G3 e G5 como análise de sensibilidade, em atributos separados; G4 fora da análise de sentimento** | Concentra o sinal onde a literatura encontra informação: comunicação da gestão e divulgação de eventos. Mantém G3 testável e não descarta nada do corpus | Exige atributos por grupo no 27 |
| C | Só G1 | Texto mais homogêneo | Perde os fatos relevantes, que são as divulgações de eventos materiais |

**Fundamento:**
- **Comunicação da gestão de REITs, os equivalentes americanos dos FIIs:**
  - o tom das teleconferências explica os retornos anormais do anúncio (Doran et al., 2012);
  - a linguagem do MD&A (análise da administração) sinaliza o desempenho futuro (Koelbl, 2020);
  - o tom prospectivo das demonstrações prevê retornos em mercados fracos (Carstens & Freybote, 2021).
- **Fora de REITs** (Elsevier):
  - o tom das teleconferências prevê retornos anormais e volume (Price et al., 2012, *Journal of Banking & Finance*);
  - o tom informa mais quanto maior a assimetria de informação (Boudt et al., 2018, *International Review of Financial Analysis*). Isso é pertinente para FIIs, com investidor majoritariamente pessoa física.
- **Divulgações regulatórias de eventos**, como os *ad hoc announcements* alemães (análogos ao Fato Relevante): têm capacidade preditiva (Feuerriegel & Gordon, 2018, *Decision Support Systems*).
- **G4:** o conteúdo é numérico, e esse tipo de informação pertence ao painel quantitativo, não à classificação de texto.
- **Separação por grupo:** segue a regra de 08/11 de tratar fontes separadamente. O modelo final decide se G3 acrescenta algo, numa ablação pré-registrada.

**Nada é apagado.** O grupo de cada documento vai para uma tabela de seleção (S4). Todos os documentos continuam no CD02.

### S2 — Versões e status (retificações e cancelamentos)

**O que o FNET informa** (inventário do CD03, documentos D1):

| status | descricaoStatus | Apresentação (AP) | Reapresentação espontânea (RE) | Reapresentação por exigência (RC) | Total |
|---|---|---|---|---|---|
| AC | Ativo com visualização | 3.953 | 208 | 9 | 4.170 |
| IC | Inativo com visualização | 213 | 28 | — | 241 |
| CC | Cancelado com visualização | 159 | 12 | — | 171 |

**Como ler a tabela:**
- Os três status continuam visíveis no FNET ("com visualização").
- O status é o **estado de hoje** de cada documento, não o estado na data da entrega.
- Os 241 inativos são, em sua maioria, apresentações originais (213 AP). Isso é compatível com as 217 reapresentações ativas (RE e RC): o original fica inativo quando é reapresentado. A ligação entre versões ainda será conferida (V9).

**Princípio:** cada documento conta como uma "safra" (*vintage*), disponível a partir da sua própria `dataEntrega`. É o tratamento usado em bases de dados em tempo real (Croushore & Stark, 2001, *Journal of Econometrics*): em cada data *t*, só vale o que o mercado tinha visto até *t*. Uma reapresentação nunca substitui retroativamente a versão anterior.

| Opção | Regra | Prós | Contras |
|---|---|---|---|
| **A (recomendada)** | **Todos os status entram na análise principal, cada um na sua data. Versões do mesmo documento formam uma família. No atributo "nível", cada família conta uma vez em *t*, pela versão mais recente disponível em *t*. No atributo "novidade", as frases repetidas da versão anterior já são marcadas pela regra de S3. Análise de sensibilidade: sem os cancelados (CC)** | Não usa o status de hoje, que é informação do futuro, para escolher a amostra; não conta duas vezes o mesmo documento reapresentado | Exige ligar as versões (V9) |
| B | Usar só o status atual AC | Simples | Seleção pelo estado de hoje: descarta o que o mercado viu na época (antecipação de informação na amostra) |
| C | Todas as versões como documentos independentes | Simples | Conta duas vezes o conteúdo reapresentado |

**Ligação das versões:** a chave é CNPJ + categoria + tipo + espécie + data de referência, ordenada por data de entrega e versão. Quando a mesma chave tem mais de uma apresentação (AP), a ligação usa similaridade de texto. Abaixo do limiar, o documento fica sem família e conta como independente.

### S3 — Unidade de análise e filtros dentro do documento

| Opção | Descrição | Prós | Contras |
|---|---|---|---|
| A | Documento inteiro | Simples | O 26 corta o texto pelo `max_length`; o modelo fixo domina o resultado |
| **B (recomendada)** | **Documento segmentado em frases, com marcas determinísticas e calculadas só com o passado.** Cada frase recebe: (i) **repetida no FII** — já apareceu num documento *anterior* do mesmo FII; (ii) **padrão entre FIIs** — já apareceu antes em documentos de pelo menos 3 *outros* FIIs; (iii) **tabela ou número** — regras E2 aplicadas à frase; (iv) **título curto** | Nada é apagado, porque são marcas, não exclusões. Permite dois atributos por documento: **nível** (todas as frases narrativas) e **novidade** (só frases sem marca de repetição). Não usa informação do futuro | Os limiares precisam ser validados (V6) |
| C | Extrair só a seção "Mensagem/Palavras do gestor" pelo título | Alta precisão para opinião | Os modelos de relatório variam entre gestoras; a cobertura é incerta na escala de 346 FIIs |

**Fundamento:**
- **Repetido versus novo:** a modificação do texto em relação ao relatório anterior está associada à reação do preço (Brown & Tucker, 2011). A mudança de tom em relação aos relatórios anteriores tem informação incremental, maior quando o ambiente de informação é fraco (Feldman et al., 2010).
- **Texto padrão:** repetição, redundância e texto "pegajoso" são atributos de divulgação estudados na literatura (Lang & Stice-Lawrence, 2015; Dyer et al., 2017, *Journal of Accounting and Economics*, Elsevier). A regra aqui é *inspirada* nessas medidas, sem reproduzir os limiares exatos delas.
- **Frases antes da polaridade:** classificar frases e depois agregar segue Pang & Lee (2004) e o levantamento de Chaturvedi et al. (2018, *Information Fusion*, Elsevier).
- **Opção C:** recuperar seções narrativas de PDFs não padronizados foi tratado por El-Haj et al. (2020). Fica como refinamento futuro.
- **O que fica para o 26 e para o protocolo de anotação:** a detecção de subjetividade (frase opinativa ou factual) e o modelo de polaridade. Esta proposta só prepara as frases.

**Por que "só com o passado":** decidir se uma frase de março é "padrão" olhando relatórios de dezembro usa informação que não existia em março. Os limiares (documento anterior do mesmo FII; 3 outros FIIs) não dependem do tamanho do corpus, então valem na escala de 346 FIIs.

### S4 — Ligação ao CD02

| Opção | Descrição |
|---|---|
| **A (recomendada)** | O CD02 recebe as 4.535 entradas da `cd04_v2`. A seleção (S1) e as frases (S3) ficam em tabelas próprias do CD05, ligadas pelo id do FNET. A seleção é reversível e não exige nova ingestão |
| B | Gerar uma entrada filtrada só com G1 e G2 |

**Passos da opção A:**
1. Incluir a fonte `fnet_cd04_v2` em `config/fontes_textuais.yaml`, com `ativo: true`, a partir do modelo `cd04_fonte_cd02.yaml`. A entrada já traz `available_at` explícito com evidência por linha.
2. Rodar o CD02 v1.1 primeiro em prévia e depois com `--write`. A saída vai para `data/text_corpus/staging/cd02_v1_1` e **não altera o CD02**.

**Cuidados:**
- O CD02 grava `text_clean` com os espaços colapsados. A segmentação do CD05 usa o texto da `cd04_v2`, que preserva quebras de linha e separadores de página.
- O CD02 avisa que o **27 original não usa a ponte de ocorrências**. A integração ao painel continua bloqueada até a revisão do 27, que fica fora desta proposta.

## 4. Implementação (após aprovação)

**Mudança de configuração:** a entrada `fnet_cd04_v2` em `config/fontes_textuais.yaml` (S4). O arquivo anterior fica em `archive/`.

**Novo script:** `scripts/cd05_selecionar_segmentar_fnet.py`, com o mesmo padrão do CD03 e do CD04:
- prévia sem `--write`;
- publicação em pasta nova, `data/text_corpus/registry/cd05_v1/`;
- manifesto com sha256;
- `--self-test`.

**Saídas:**
- `cd05_documentos_selecao.parquet`: id do FNET, grupo, uso (`principal`, `sensibilidade` ou `fora_sentimento`), motivo, status, modalidade, família, ordem na família, id substituído (S2) e `available_at`;
- `cd05_frases.parquet`: id, ordem, página, texto da frase e as marcas `repetida_fii`, `padrao_entre_fiis`, `tabela_numero` e `titulo`, além de `n_chars`;
- `cd05_auditoria_v6.csv`, com as imagens ou trechos para conferência (seção 5).

**Segmentação:** regras para português, sem pacote novo:
- junta as quebras de linha do PDF quando a linha não termina em pontuação e a seguinte começa em minúscula;
- separa por `.`, `!`, `?` e `;` seguidos de maiúscula ou número;
- mantém uma lista de abreviações: Sr., Sra., nº, art., S.A., Ltda., p.ex. …;
- trata itens de lista e títulos como unidades próprias.

## 5. Validação pré-registrada

| Código | O que mede | Como | Critério |
|---|---|---|---|
| V6 | Precisão da marca "padrão entre FIIs" | Auditoria de 40 frases marcadas, sorteadas com semente. Rótulo: a frase traz avaliação ou perspectiva sobre o fundo ou o mercado? | Proporção avaliativa ≤ 0,10 (Wilson 95% informado) |
| V7 | Composição das frases "repetidas no FII" | Auditoria de 40 frases, com o mesmo rótulo | Descritivo, sem critério: justifica manter as duas variantes, nível e novidade |
| V8 | Qualidade da segmentação | Auditoria de 50 unidades de G1 e G2: frase inteira, frase cortada ou frases grudadas | Proporção de frases inteiras ≥ 0,90 |
| V9 | Ligação entre versões (S2) | Auditoria de 30 pares ligados (versão anterior → reapresentação): mesmo documento? | Proporção de ligações corretas ≥ 0,90 |

As auditorias usam uma página HTML igual à da V5, com rotulagem cega. Se algum critério reprovar, o resultado é registrado e a correção volta para aprovação.

## 6. Interfaces

- **Lê:** `cd04_v2` (documentos, entrada do CD02 e vínculo documento–FII) e `cd03_v1` (inventário, para S2).
- **Não altera:** `cd04_v1`, `cd04_v2` e o CD02.
- **Usado por:** o 26 classificará `cd05_frases` conforme o grupo e as marcas; o 27 agregará por FII e semana com lag ≥ 1. A agregação por fonte depende da revisão do 27.

## 7. Riscos e limitações

- **Termos avaliativos:** são um indicador exploratório, sem léxico validado. Servem para descrever, não para decidir.
- **Repetição real versus modelo fixo:** uma frase avaliativa repetida todo mês ("seguimos confiantes") vira "repetida no FII". Por isso a variante "nível" mantém essas frases.
- **Limiares:** "3 outros FIIs" e "documento anterior" são escolhas de desenho, avaliadas por V6 e V7.
- **G3 e G4:** na análise principal, só G1 e G2 entram. G3 entra como sensibilidade; G4 sai porque é numérico.
- **Literatura:** não foi encontrado estudo acadêmico de análise textual de documentos de FIIs brasileiros. A evidência vem de REITs e de divulgação corporativa em geral.

## 8. Fora desta proposta

- protocolo de anotação;
- detecção de subjetividade;
- escolha do modelo do 26;
- revisão do 27;
- notícias e comentários, que terão propostas próprias.

## 9. Decisões pedidas ao usuário

1. **S1 — grupos:** opção B (G1 e G2 principais; G3 e G5 como sensibilidade; G4 fora).
2. **S2 — versões:** opção A (cada versão na sua data; família conta uma vez; sensibilidade sem CC).
3. **S3 — frases:** opção B (frases com marcas calculadas só com o passado; variantes nível e novidade).
4. **S4 — CD02:** opção A (CD02 recebe tudo; seleção em tabela própria).
5. **Validações V6, V8 e V9 com os critérios da seção 5; V7 descritiva.**

## Referências

**Níveis de busca:**
- *Information Sciences*: nenhum artigo pertinente encontrado para estes pontos.
- Elsevier: Price et al. 2012 (JBF); Boudt et al. 2018 (IRFA); Feuerriegel & Gordon 2018 (DSS); Croushore & Stark 2001 (J. Econometrics); Lang & Stice-Lawrence 2015 (JAE); Dyer et al. 2017 (JAE); Chaturvedi et al. 2018 (Information Fusion); Kearney & Liu 2014 (IRFA); Kumar & Ravi 2016 (Knowledge-Based Systems).
- Outros periódicos e eventos: Doran et al. 2012 (JREFE); Koelbl 2020 (JPIF); Carstens & Freybote 2021 (JRER); Brown & Tucker 2011 (JAR); Feldman et al. 2010 (RAS); Pang & Lee 2004 (ACL); El-Haj et al. 2020 (ABR).

Detalhes completos em `referencias_cd05.bib`.
