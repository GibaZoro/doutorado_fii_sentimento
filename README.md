# Doutorado: sentimento textual dos FIIs brasileiros

Repositório privado de trabalho. Reúne o código e a documentação da construção do corpus textual (FNET e notícias) e do padrão-ouro de sentimento dos 346 FIIs, de 2010 a 2026. Os dados não estão aqui: a seção "O que não está aqui" diz o que ficou de fora e por quê.

Situação em 07/12/2026.

## Onde está cada etapa

| Etapa | Situação | Onde ler |
| --- | --- | --- |
| FNET: coleta e texto | 67.635 documentos baixados; 66.894 com texto no corpus; auditorias V2', V4' e V5' aprovadas | Registros P7 e P9 |
| Notícias: coleta e limpeza | 26 portais; 37.601 páginas no escopo principal (`cd07b_textos_v5`, aprovada na V-N6d); 665 cópias entre portais marcadas; 80 páginas que não são notícia retiradas; datas definidas | Registros P2, P3 a P6, P8, P11 e P12 |
| Frases e vínculo com o FII | `cd05_v3` (frases do FNET) e `cd25_v2` (vínculo frase–FII); 259 de 346 FIIs com 200 documentos ou mais | Registro P12 |
| Padrão-ouro de sentimento | Calibração feita; rotulagem em andamento | `STATUS_PADRAO_OURO.md` |
| Modelos de sentimento | Alternativas em discussão com o orientador; nenhum código ainda | Seção "Modelos candidatos" |

O resumo geral de tudo está no arquivo de estado (`estado_corpus_textual.md`), em `documentacao/`.

## Organização

- `scripts/`, `src/`, `config/`, `tests/`: código do projeto. Os scripts rodam no WSL (Ubuntu 24.04), com Python 3.12.3 num ambiente virtual próprio; os requisitos estão em `env/`.
- `documentacao/`: estado do corpus, registros metodológicos, diários técnicos e bibliografia (.bib).
- `registros/<data>/`: cada proposta, o script entregue, o roteiro de instalação, os manifestos (sha256) e as tabelas de resultado sem texto, organizados pela data.
- `README_projeto.md`: o README original do projeto.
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

A pasta é montada pelo script `exportar_github.py` (versão 1.0.2), que copia só o que está numa lista permitida e barra textos de notícias, e-mails, senhas e arquivos grandes. Para atualizar, o script é rodado de novo e o resultado é enviado.
