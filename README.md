# Doutorado: sentimento textual dos FIIs brasileiros

Repositório privado de trabalho. Reúne o código e a documentação do projeto, desde o núcleo herdado do mestrado do Glaciano até a construção do corpus textual (FNET e notícias) e do padrão-ouro de sentimento dos 346 FIIs, de 2010 a 2026. Os dados não estão aqui: a seção "O que não está aqui" diz o que ficou de fora e por quê.

Situação em 07/12/2026.

## Onde paramos

- **Etapa atual: análise das frases (padrão-ouro de sentimento, CD06).** A rotulagem do anotador A (Gilberto) está em andamento: 500 frases do FNET e 250 de notícias. A rotulagem do anotador B (Glaciano), com 200 frases, espera a decisão do orientador sobre o papel do segundo anotador, o uso de IA como terceiro anotador e a página que salva o trabalho parcial (e-mail de 03/12/2026). O detalhe está em `STATUS_PADRAO_OURO.md`.
- **Em discussão com o orientador:** os modelos de sentimento que serão comparados com o padrão-ouro (seção "Modelos candidatos").
- **Pronto e validado:** os dois corpus (FNET e notícias), as frases e o vínculo de cada frase com o FII.

## O que já foi feito, do início até agora

### 1. Núcleo herdado do mestrado do Glaciano (scripts 00 a 23)

Previsão explicável, em vários horizontes, dos retornos de FIIs brasileiros com um painel semanal auditável. Pergunta do mestrado: quais blocos de informação melhoram a previsão fora da amostra.

- **Scripts 00 a 10 (construção do painel):** coleta dos dados (Okanebox), validação, conferência dos proventos com a B3 e a CVM, painel semanal (sextas-feiras), auditoria, universo operacional, bloco macroeconômico pela data de divulgação, variáveis temporais sem informação do futuro, alvos em vários horizontes, janelas walk-forward com embargo e matrizes de modelagem sem vazamento. Fase fechada e congelada em 03/09/2026.
- **Scripts 11 a 23 (previsão e artigo):** linhas de referência, modelos de árvores, avaliação fora da amostra, ablação por blocos, explicabilidade com SHAP, estabilidade das explicações, testes estatísticos e pacote do artigo 1 (figuras, tabelas e reprodutibilidade).
- O README original do mestrado está em `README_projeto.md`.

### 2. Passagem para o doutorado (outubro de 2026)

- **08/10/2026:** o núcleo 00–23 foi trazido para o projeto do doutorado com o objetivo de reprodutibilidade do método (não de réplica numérica exata). Mudanças só de portabilidade (GPU local no script 12, compatibilidade com Windows nos scripts 15 a 17 e 20); os scripts 22 e 23, que não vieram no material original, foram reconstruídos. O código novo do doutorado fica em `src/gilberto/`, separado do legado em `src/glaciano/`.
- **08 a 15/10/2026:** primeira versão dos scripts 24 a 42 (texto, sentimento, seleção de variáveis, risco, carteiras, testes e regimes), com testes em dados sintéticos e os parâmetros científicos ainda bloqueados. Nenhum resultado científico desses scripts foi gerado ainda.

### 3. Regras do dataset de sentimento (08/11/2026)

Período de 2010 a 2026; só os 346 FIIs elegíveis; só fontes auditáveis; todos os originais guardados, com sha256; data de disponibilidade (`available_at`) comprovada e defasagem mínima de 1 semana na integração ao painel; ausência de documento não conta como sentimento neutro; meta de pelo menos 200 documentos por FII, somando as fontes.

### 4. Corpus do FNET (09/11 a 01/12/2026)

- **Piloto com 20 FIIs (09 a 14/11):** cadastro dos fundos (ticker, ISIN e CNPJ), coletor do FNET, extração do texto dos PDFs, OCR das páginas sem texto, seleção dos documentos para sentimento e segmentação em frases, com auditorias humanas em cada etapa.
- **Escala para os 346 FIIs (29/11 a 01/12):** 67.635 documentos baixados, sem falhas; 552.566 páginas; 66.894 documentos com texto (98,9%), dos quais 2.955 com texto de OCR. As três auditorias da escala foram aprovadas.

### 5. Corpus de notícias (15/11 a 03/12/2026)

- **15 a 20/11:** sondagem das fontes abertas (sinal por fundo insuficiente) e decisão, com o orientador, de coletar os portais sobre FIIs. Os textos ficam só no arquivo privado do projeto.
- **26 a 28/11:** lista de portais ampliada por procedimento documentado (consultas fixas e critérios definidos antes): 26 portais.
- **29 e 30/11:** coleta das páginas: 42.315 de 42.484 (99,6%).
- **30/11 e 01/12:** limpeza do texto (propaganda, menus, chamadas, páginas de vídeo), em cinco versões, com conferências humanas por amostragem até a aprovação da versão 5: 37.601 páginas no escopo principal.
- **02 e 03/12:** cópias entre portais marcadas (665 páginas; limiar validado em auditoria), 80 páginas que não são notícia retiradas e datas conferidas no Internet Archive. A análise principal usa a data do site, e a evidência do arquivo fica como análise de sensibilidade.

### 6. Frases e vínculo com os FIIs (03 e 04/12/2026)

- **FNET nos 346 fundos em frases:** 14,7 milhões de unidades, das quais cerca de 3 milhões são frases narrativas. Auditorias aprovadas nos fundos novos.
- **Vínculo frase–FII:** no FNET, pelo CNPJ do emissor; nas notícias, pelo código do fundo, com auditoria de 200 de 200 vínculos corretos.
- **Cobertura:** 259 de 346 FIIs com 200 documentos ou mais (mediana de 354); 41,3% das semanas-FII elegíveis têm notícia, o que torna viável um sinal por fundo.

### 7. Padrão-ouro de sentimento: análise das frases (desde 14/11/2026)

- Protocolo de anotação com cinco perguntas por frase (Q1 a Q5) e meta de kappa de pelo menos 0,60.
- Sorteio das 500 frases do FNET (14/11) e das 250 frases de notícia (02/12).
- Calibração com 40 frases rotuladas pelos dois anotadores (30/11), reunião sobre as divergências (01/12) e diretrizes de anotação v2 (02/12).
- Rotulagem em andamento (seção "Onde paramos").

## Próximos passos

1. Terminar a rotulagem (A e B), medir a concordância e consolidar o padrão-ouro.
2. Avaliar os modelos de sentimento contra o padrão-ouro e gerar os escores por FII e semana (script 26).
3. Integrar o sentimento ao painel com defasagem contra vazamento (script 27) e registrar o dataset no Zenodo (links, sha256, datas e escores; sem os textos).
4. Seguir os scripts 28 a 42 (seleção de variáveis, carteiras com custos e liquidez, testes e regimes).

## Organização

- `scripts/`, `src/`, `config/`, `tests/`: código do projeto. Os scripts rodam no WSL (Ubuntu 24.04), com Python 3.12.3 num ambiente virtual próprio; os requisitos estão em `env/`.
- `documentacao/`: estado do corpus, registros metodológicos, diários técnicos e bibliografia (.bib).
- `registros/<data>/`: cada proposta, o script entregue, o roteiro de instalação, os manifestos (sha256) e as tabelas de resultado sem texto, organizados pela data.
- `README_projeto.md`: o README original do mestrado.
- `STATUS_PADRAO_OURO.md`: o que foi feito e o que falta no padrão-ouro.
- `MANIFESTO_EXPORT.tsv`: cada arquivo deste repositório, com tamanho, sha256, origem (projeto ou espelho) e o que foi alterado na cópia.

## O que não está aqui

- **Texto das notícias e páginas coletadas (WARC):** ficam só no computador do autor, porque os portais não autorizaram a reprodução.
- **PDFs e textos do FNET (cerca de 60 GB):** são documentos públicos da CVM, grandes demais para o GitHub. Disponíveis sob pedido.
- **Colunas de texto das tabelas:** foram retiradas na cópia; a coluna `acao` do `MANIFESTO_EXPORT.tsv` diz quais.
- **Kits de rotulagem, rótulos em andamento e a chave do sorteio do padrão-ouro:** ficam de fora até o fim da rotulagem, para manter o cegamento dos dois anotadores.
- **Também ficam de fora:** logs, planilhas, páginas HTML, modelos treinados e ambientes virtuais. O limite por arquivo é o do GitHub (100 MB).

## Modelos candidatos (em discussão)

| Modelo | Domínio | Idioma | Link |
| --- | --- | --- | --- |
| FinBERT-PT-BR | Finanças | Português | https://huggingface.co/lucas-leme/FinBERT-PT-BR |
| FinBERT-tone | Finanças | Inglês | https://huggingface.co/yiyanghkust/finbert-tone |
| IAS40BERT-sentiment | Empresas imobiliárias (reavaliação de imóveis, IAS 40) | Inglês | https://huggingface.co/ThomasKaspereit/IAS40BERT-sentiment |
| BERTimbau + ReLi | Controle: resenhas de livros | Português | https://huggingface.co/neuralmind/bert-base-portuguese-cased e https://huggingface.co/datasets/ruanchaves/reli-sa |

Além deles, o pipeline clássico de Brandão et al. (2025), com os quatro estágios de pré-processamento, entraria como linha de base. Todos seriam avaliados contra o padrão-ouro.

## Como este repositório é gerado

A pasta é montada pelo script `exportar_github.py` (versão 1.0.3), que copia só o que está numa lista permitida e barra textos de notícias, e-mails, senhas e arquivos grandes. Para atualizar, o script é rodado de novo e o resultado é enviado.
