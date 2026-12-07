# STATUS DE TRANSFERÊNCIA — Doutorado_Gilberto

Data: 2026-10-08

## Regra metodológica ativa
- Objetivo: reprodutibilidade metodológica, não réplica numérica exata do trabalho de Glaciano.
- O núcleo legado 00–23 deve preservar o protocolo científico; alterações permitidas são de portabilidade/infraestrutura e reconstrução documentada de 22–23, que não foram fornecidos originalmente.
- `src/glaciano/` permanece como camada legada/proveniência.
- `src/gilberto/` é a camada nova do doutorado.
- Nunca inventar resultados, parâmetros científicos, fontes de texto ou valores de custos/liquidez/turnover.
- TEST não participa de seleção de modelo, hiperparâmetro ou feature.

## Portabilidade já implementada
- Script 12: modo de GPU local para XGBoost/CUDA sem dependência de saldo/checkpoint de infraestrutura paga, mantendo falha explícita se CUDA não estiver disponível.
- Scripts 15–17: retirada da dependência Unix `resource` por utilitários portáteis.
- Script 20: descoberta de executáveis compatível com Windows.
- `src/glaciano/platform_utils.py`: telemetria/checagens multiplataforma.
- Script 00: estrutura preparada para a continuação do doutorado.

## Arquivos novos já criados
- `config/doutorado.yaml`
- `config/fontes_textuais.yaml`
- `config/aliases_fii.csv`
- `config/credenciais.example.json`
- `env/requirements_doutorado.txt`
- `src/gilberto/common.py`
- `src/gilberto/texto.py`
- `src/gilberto/risco.py`
- `src/gilberto/portfolio.py`
- `src/gilberto/preprocess.py`
- `src/gilberto/legacy_models.py`
- `src/gilberto/temporal.py`
- `src/gilberto/portfolio_stats.py`

## Scripts novos/reconstruídos já presentes
- 22_relatorio_reprodutibilidade_mestrado.py
- 23_montar_pacote_artigo_mestrado.py
- 24_coletar_corpus_textual_fii.py
- 25_vincular_entidades_textuais.py
- 26_classificar_sentimento_textual.py
- 27_integrar_sentimento_painel.py

## Scripts ainda não implementados
- 28 a 42.

## Posição dos três econométricos tradicionais
- 28: ARIMA/ARIMAX como benchmark/sensibilidade de previsão temporal.
- 32: GARCH(1,1) para volatilidade condicional/risco, não como simples modelo de retorno.
- 36: Markov-Switching para regimes; qualquer classificação que use a amostra toda deve ser marcada como ex post/descritiva e não pode vazar para a carteira.

## Regras para 24–27
- 24 coleta/preserva/normaliza texto e proveniência; não força sentimento nem entity link final.
- 25 faz ligação texto–FII com ticker/CNPJ/nome/aliases declarados; ambiguidades devem permanecer explícitas.
- 26 só roda com modelo de sentimento explicitamente configurado/congelado.
- 27 integra por disponibilidade temporal e aplica defasagem anti-look-ahead; ausência de texto não é automaticamente sentimento neutro.

## Próximo trabalho
1. Revisar 22–27 em detalhe e executar testes/preflights com entradas reais.
2. Implementar 28–42 conforme `DESENHO_DOUTORADO.txt` / `Doutorado_Gilberto(1).txt`.
3. Manter parâmetros científicos ainda não definidos como `null`/bloqueantes.
4. Rodar `compileall`, testes unitários, preflights e, só então, execução científica.
5. Gerar ZIP final de entrega após 28–42.

## Estado de validação do pacote atual
- `python -m compileall -q /mnt/data/Doutorado_Gilberto` passou sem erros de sintaxe no ambiente atual.
- Isso NÃO significa que o pipeline científico foi executado de ponta a ponta.
- Resultados científicos novos ainda não foram gerados/validados.
