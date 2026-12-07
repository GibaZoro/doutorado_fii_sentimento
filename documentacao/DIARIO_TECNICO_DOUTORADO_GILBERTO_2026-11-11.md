# DIÁRIO TÉCNICO — DOUTORADO_GILBERTO

**Data:** 11/11/2026 (quarta-feira)  
**Frente:** Dataset de sentimentos — reconstrução do estado, auditoria de fontes, ambiente textual e amostra do piloto FNET  
**Estado:** **nenhuma coleta textual foi realizada**; **nenhum script 00–27 foi alterado**; o ambiente `.venv_gilberto` recebeu 11 pacotes novos (Fase A), instalados por lock com hash.

## 0. Lacuna documental 09–10/11

Não há diário de 09/11 e 10/11. O estado desse período foi reconstruído a partir dos arquivos do projeto (datas de modificação, manifestos e conteúdo dos scripts). A conversa compartilhada de outra ferramenta, consultada nesta data, tratava da revisão do artigo e dos slides da qualificação, não do trabalho de 09/11.

## 1. Decisões do usuário nesta data

1. Scripts da continuação executados no `.venv_gilberto`.
2. Período do corpus: 2010–2026 (duração do painel), apenas os 346 FIIs do `U0_26_13`; documentos coletados ao longo de toda a vida do fundo, máscara semanal de elegibilidade aplicada só na modelagem.
3. Somente fontes auditáveis.
4. Preservar todos os arquivos originais das fontes do dataset de sentimento.
5. Piloto aprovado: **somente FNET**, 15–20 FIIs.
6. Bibliotecas da Fase A aprovadas e instaladas.
7. **Amostra do piloto PF00 v2 aprovada** (seção 6).
8. Notícias: explorar datasets gerais do mercado financeiro brasileiro (Kaggle/Hugging Face) e filtrar FIIs; interesse no corpus do FinBERT-PT-BR. Direitos de uso ainda indefinidos; levar ao orientador.
9. Rótulos: ainda não definidos; datasets rotulados encontrados servirão de benchmark externo e referência bibliográfica.

## 2. Estado reconstruído (09/11)

- `scripts/cd01_construir_cadastro_identidades_fii.py` executado em 09/11 13:03 UTC → `data/text_corpus/registry/cd01_v1/` (346 FIIs; 840 pares FII–nome; 793 nomes normalizados; 1 nome compartilhado; 329 FIIs com ISIN validado em proventos). MAGM11 com CNPJs informados pelo usuário, estado `INFORMADO_PENDENTE_CONFERENCIA_DOCUMENTAL_LOCAL`.
- `scripts/24_coletar_corpus_textual_fii_candidato.py` (CD02 v1) e `..._candidato_v1_1.py` (CD02 v1.1) criados em 09/11; **nunca executados com `--write`** (não há saída em `data/text_corpus/`).
- **CD02 v1.1 `--self-test` executado em 11/11: APROVADO** — 8 ocorrências, 5 canônicos, 3 duplicatas exatas, 7 com `available_at` verificado e 1 sem, ponte ocorrência–canônico íntegra, arquivamento e bloqueio de sobrescrita OK; fontes e projeto real não alterados.
- Limite do CD02 v1.1: ingere apenas CSV/JSONL/Parquet locais com texto já extraído e RSS; não baixa nem extrai PDF/HTML. Aviso no próprio script: o 27 original não consome a ponte de ocorrências.
- `config/fontes_textuais.yaml` e `config/aliases_fii.csv` continuam vazios.
- `data/raw/fnet/` (56.112 arquivos) contém avisos de rendimentos da reconciliação de proventos (02c), não relatórios gerenciais.

## 3. Auditoria de fontes (resumo)

Detalhe no documento `claude/inventario_fontes_textuais.md` do Projeto Doutorado (claude.ai).

- **FNET:** fonte principal. Envio de informações periódicas e eventuais de FII exclusivamente pelo Fundos.Net a partir de jun/2016 (Ofício-Circular CVM/SIN 4/2016) → texto esparso antes disso. Grade pública com Data de Entrega, Status e Versão; reapresentação inativa a versão anterior; cancelados continuam públicos. Regra: guardar todas as versões, `available_at` = entrega de cada versão.
- **Acervos com data independente (CC-NEWS, GDELT, Wayback):** viáveis para descoberta e prova temporal de notícias; não concedem direitos sobre o conteúdo de terceiros.
- **Portais de notícias diretos:** termos de uso frequentemente proíbem raspagem/mineração; LDA sem fair use amplo; exceção de mineração só proposta no PL 2338/2023 → bloqueado até autorização.
- **Excluídos:** relatórios de análise pagos, X/Twitter, fóruns.

## 4. Datasets e rótulos (resumo)

- Nenhum dataset de notícias sobre FIIs com licença aberta foi encontrado.
- Corpus do FinBERT-PT-BR (2,7 milhões de notícias de Valor, Exame e InfoMoney, 2006–2021): **não publicado**; o modelo é público (Apache 2.0) e pode ser candidato A4. Pedido do corpus aos autores possível, com a mesma questão de direitos.
- Úteis para rótulos/benchmark: Januário et al. (828 notícias, CC BY-NC 4.0, texto pré-processado), Abilio, Coelho e Silva 2026 (teleconferências de bancos, vários anotadores, CC BY-NC 4.0), Financial PhraseBank traduzido para PT.
- Referências em `referencias_pln_sentimento.bib` (pasta de propostas).

## 5. Ambiente `.venv_gilberto` — Fase A

1. `pip freeze --all` antes (41 linhas) e constraints derivadas (sem `-e`/`@`).
2. Dry-run com constraints: 11 pacotes novos; nenhum existente alterado (Pillow 13.0.0 e typing-extensions 4.16.0 mantidos).
3. Lock com hash SHA-256 gerado do relatório do dry-run: `env/requirements_texto_fase_a.lock.txt`.
4. Instalação: `pip install --no-deps --require-hashes -r requirements_texto_fase_a.lock.txt` → beautifulsoup4 4.15.0, cffi 2.1.1, charset-normalizer 3.5.2, cryptography 50.0.2, lxml 6.1.3, pdfminer.six 20260107, pdfplumber 0.11.10, pycparser 3.12, pypdf 7.0.1, pypdfium2 5.15.2, soupsieve 4.1.
5. `pip check`: **No broken requirements found.** Diff de freeze (52 linhas depois): somente os 11 adicionados.
6. HTTP do coletor continuará com `urllib` (como no 02c). Fase B (trafilatura, warcio, feedparser) e OCR adiados.

## 6. Amostra do piloto FNET

### PF00 v1 (substituída)
Estratos = segmento fino × coorte (antes/depois de 01/06/2016). Resultado: 20 FIIs, mas 11 com primeira semana elegível em 2024–2026 (EIRA11 com 18 semanas; RBFM11 com 4) → não permitiria medir a cobertura documental de 2016–2023. Causa: 308 dos 346 FIIs entram depois de jun/2016; coorte única cobria dez anos.

### PF00 v2 (aprovada)
- Macrossegmento: PAPEL (Títulos e Val. Mob.), TIJOLO (Lajes, Logística, Shoppings, Residencial, Hospital, Escritórios, Hotel, Varejo), MISTO (Híbrido, Multicategoria, Outros).
- Coorte pela primeira semana elegível: até mai/2016 (38 FIIs) | jun/2016–dez/2020 (82) | desde 2021 (226).
- Parte estratificada: ≥ 104 semanas elegíveis (246 aptos); 15 vagas = 1 por estrato + proporcional (maiores restos); liquidez = mediana de CVTOT nas semanas elegíveis; estratos de 1 vaga alternam quantil 1/6, 5/6, 1/2; diversidade de segmento fino dentro do estrato.
- Casos de borda (isentos do mínimo): MAGM11 (sem DNOME), RBFM11 (8 denominações; no painel desde 2017, elegível só em 2026), RECD11 e RECM11 (nome normalizado compartilhado), TRXF11 (20 ISINs validados).
- **Amostra (20 FIIs):** ABCP11, BNFS11, BROF11, CARE11, EDFO11, EQIR11, GTWR11, HGCR11, KFOF11, KISU11, MAGM11, RBFM11, RBOP11, RBRP11, RECD11, RECM11, TRXF11, VCRR11, VGIR11, VSHO11.
- Cobertura: coortes 3 / 7 / 10; macrossegmentos MISTO 9, PAPEL 5, TIJOLO 5, sem macro 1; tercis de liquidez média 8, alta 8, baixa 4; 8 de 13 segmentos finos.
- SHA-256 dos insumos: `06_painel_macro.parquet` 67964f9815be02877935ad8a68d97fd577d5e5e39ec53a3d042fd9fef3ebed70; `cd01_cadastro_fiis.parquet` 54e42771700981995c6fbc685776b241074db241ecc370812edb86939d030816; `cd01_denominacoes_fiis.parquet` 09249f81a78b8246d557bb06c8b0f16617209cc458af6eec184ac13e1fa7f95f (coincidem com o manifesto do cd01).
- Caracterização exportada: 0090c2b68ad62939baa1f0142900e0f76780a63af03307d31644b0f54deb4ee6. Lista aprovada: b84bbf6f2357defb7127832f995c7718fdd7b4a1a413cea548156ae45a162fa7.
- Observação: na impressão da v2, colunas numéricas adjacentes aparecem coladas; problema apenas visual.

## 7. Pendências e ordem de retomada

1. Proposta formal do coletor FNET (`24a`) no formato problema / fundamento / alteração / interfaces / testes / riscos, para aprovação antes do código.
2. Levar ao orientador a questão de direitos das notícias; preparar registro de datasets candidatos (origem, licença, titular, período, precisão de data, menções a FIIs após filtro).
3. Protocolo de anotação (unidade de análise, filtro de relevância, alvo por FII, classes, dupla anotação com kappa) antes do script 26.
4. P1–P18 continuam pendentes; o piloto deve gerar evidência para P2–P5, P7–P11 e P16.
5. Conferir documentalmente os CNPJs do MAGM11.

## 8. Estado de encerramento

**Confirmado:** CD02 v1.1 aprovado no self-test; ambiente Fase A instalado e verificado; amostra do piloto aprovada.  
**Não realizado:** coleta FNET; extração de texto; vínculo documento–FII; anotação; classificação de sentimento; alteração dos scripts 24–27.  
**Ponto de retomada:** proposta formal do `24a`.
