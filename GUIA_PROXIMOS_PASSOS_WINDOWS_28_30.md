# Guia operacional — integração dos scripts 28, 29 e 30

Data: 15/10/2026. Esta atualização **não refaz** o núcleo 00–27 nem usa TEST para seleção.

## 1. O que foi conectado

- `src/gilberto/walkforward.py` lê o arquivo real do legado `data/processed/09_splits_walkforward.parquet`, sem gerar janelas alternativas. Confere as datas, a chave `(target,horizon,window)` e o embargo de `h` semanas.
- O arquivo `08_targets__hN.parquet` contém `retorno_total` ou `retorno_preco` e suas flags `*_elegivel`; `06_painel_macro.parquet` fornece `elegivel`. As features novas vêm de `27_features_sentimento.parquet`.
- **28:** para cada janela, testa ordens ARIMA/ARIMAX em VALIDATION e escolhe a ordem de menor erro de validação; no TEST congela a escolha. Cada forecast só observa rótulos cuja origem `s` satisfaz `s+h <= data_de_previsao`; não usa labels TEST para fit. Variáveis exógenas até a data de decisão precisam ter disponibilidade temporal auditável. O script não roda redes profundas.
- **29:** exige evidências de validação `29_metricas_validacao_meta.csv` **por janela**, com datas que correspondem ao 09. Produz `29_features_selecionadas.csv` também por janela. Não gera por si só as evidências de SHAP/permutação: esta ponte científica está pendente.
- **30:** usa `29_features_selecionadas.csv` por janela, as features quantitativas previamente pré-processadas pelo **10**, padroniza as features textuais com estatísticas exclusivamente de TRAIN e reconstrói as famílias do script **12**. Aceita uma de duas políticas explícitas: reutilizar hiperparâmetros do 12 ou retunar usando TRAIN/VALIDATION da janela. O ajuste final usa TRAIN+VALIDATION com embargo; o TEST apenas recebe previsão. Emite também um ensemble (`mean`/`median`, sujeito a configuração prévia).
- **31:** recebe a saída agregada `30_previsoes_finalistas_oos.parquet`, no contrato que já esperava.

## 2. Como você pode ajudar agora — sem refazer trabalho anterior

### A. Preserve a cópia atual

1. Faça backup do ZIP anterior e da pasta em que os scripts já rodam.
2. Extraia a nova versão em uma pasta separada, por exemplo `C:\Doutorado_Gilberto`.
3. Se o seu computador já tiver dados/resultados, **não substitua `data/`, `models/`, `outputs/` ou `logs/` com as pastas vazias do ZIP**. Copie apenas os scripts/arquivos novos ou combine preservando os dados reais.
4. No VS Code, abra a pasta raiz do projeto (a que contém `scripts`, `src` e `config`).

### B. Localize os insumos produzidos anteriormente

Os arquivos reais não vieram no ZIP enviado. Precisaremos dos seguintes, gerados pelo pipeline legado e pela etapa textual (não são novas escolhas metodológicas):

```text
data/processed/06_painel_macro.parquet
data/processed/08_targets__h1.parquet       # ou h4, h13, h26 conforme o horizonte
data/processed/09_splits_walkforward.parquet
data/processed/10_matriz__h1__j01.parquet    # e as demais janelas para o horizonte
data/processed/27_features_sentimento.parquet
outputs/reports/12_selecao_hiperparametros.csv
outputs/reports/29_metricas_validacao_meta.csv  # ainda pode NÃO existir
```

Também precisamos manter `config/config.yaml`, `config/doutorado.yaml`, os metadados de 07/10/12 e, caso existam, resultados de importância/SHAP, estabilidade explicativa e ablação usados para construir as evidências do 29.

Para conferir no **PowerShell**, na raiz do projeto:

```powershell
Get-Item data/processed/09_splits_walkforward.parquet
Get-Item data/processed/27_features_sentimento.parquet
Get-ChildItem data/processed/10_matriz__h*__j*.parquet
Get-Item outputs/reports/12_selecao_hiperparametros.csv
Get-ChildItem outputs/reports/*shap*, outputs/reports/*estabilidade* -ErrorAction SilentlyContinue
```

Não crie Parquets artificiais para a pesquisa. Se um arquivo estiver ausente, envie a listagem da pasta ou o erro; verificaremos se é possível gerá-lo a partir do estágio anterior sem refazer etapas já validadas.

### C. Verifique ambiente Python e GPU

Use o **ambiente original de Python 3.12** sempre que possível. Não substitua versões congeladas pelo legado sem auditoria.

```powershell
python --version
python -m pip show pandas pyarrow statsmodels optuna xgboost lightgbm catboost
nvidia-smi
```

Caso seja necessário instalar o ambiente do zero, veja `env/requirements_legacy.txt` e depois `env/requirements_doutorado.txt`. A instalação pode levar tempo e alguns pacotes dependem da versão de Python e da GPU; não troque bibliotecas indiscriminadamente se houver conflito. O XGBoost legado exige CUDA.

### D. Registre as escolhas científicas ainda indefinidas

Edite **somente depois de definir a escolha com o orientador/protocolo**, em `config/doutorado.yaml`:

| Campo | O que precisa ser decidido | Observação |
|---|---|---|
| `portfolio.target_coluna` | `retorno_total` ou `retorno_preco` | Legado: primário `retorno_total`; secundário `retorno_preco` |
| `portfolio.horizon_weeks` | horizonte a testar | Legado principal: 1, 4, 13, 26 semanas |
| `modelos_temporais.minimo_observacoes_por_fii` | mínimo para ajustar ARIMA/ARIMAX | Não adivinhar |
| `modelos_temporais.econometricos.arima.ordens_candidatas` | grade `[[p,d,q], ...]` | Pré-registrar; nunca selecionar em TEST |
| `modelos_temporais.econometricos.arimax.exog_features` | exógenas disponíveis à data da previsão | Necessárias somente se ARIMAX ativo |
| `retreino_finalistas.familias` | famílias finalistas | Protocolo legado menciona XGBoost, CatBoost e LightGBM; confirmar para o doutorado |
| `retreino_finalistas.reutilizar_hiperparametros_legado` | `true` ou `false` | Política exclusiva |
| `retreino_finalistas.retunar_no_painel_enriquecido` | `true` ou `false` | Inverso da anterior |
| `retreino_finalistas.n_trials_optuna` | número de trials se optar por retuning | Somente então obrigatório |
| `retreino_finalistas.agregacao_modelos` | `mean` ou `median` | Pré-definir antes da avaliação |
| `meta_selecao.*` | critérios SHAP/recorrência/Jaccard/ganho | Congelar antes de rodar o 29 |

Os `null` continuam intencionalmente bloqueantes. **Não substitua todos por um conjunto de valores exemplificativos só para obter um resultado.**

### E. Ponto crítico: construir as evidências do 29

O arquivo `outputs/reports/29_metricas_validacao_meta.csv` ainda não tem produtor automático comprovado no pacote. Ele deve derivar de resultados de validação, SHAP/estabilidade/permutação gerados em cada janela histórica, nunca de resultados de TEST.

O contrato que o 29 agora exige é:

```text
target,horizon,window,feature,split_role,validation_end,ganho_validacao,recorrencia_shap,jaccard_shap
```

- `split_role`: exclusivamente `validation`.
- `validation_end`: deve ser igual à data registrada no script 09 para aquela combinação `(target,horizon,window)`.
- Métricas: calculadas com evidências de validação daquela própria janela; não reutilizar estabilidade calculada posteriormente com informação futura.

**Você não precisa calcular essas métricas manualmente.** Se ainda não houver essa tabela, envie os relatórios existentes de 12, 14, 15 e 16 e a estrutura dos diretórios de saída; construiremos em uma próxima iteração o produtor automatizado sem adulterar as regras científicas.

### F. Execute preflight e testes antes da execução científica

```powershell
python -m compileall -q scripts src tests
python -m pytest -q tests/test_walkforward_28_30.py
python scripts/28_treinar_modelos_temporais_sensibilidade.py --preflight
python scripts/30_retreinar_modelos_finalistas.py --preflight
```

`--preflight` pode retornar código 2 / `bloqueado`: isso é correto enquanto houver decisões pendentes ou dados ausentes. Não significa falha do Python.

Quando **todos os arquivos, decisões e dependências** estiverem conferidos, faça primeiro uma execução diagnóstica de **uma janela**, sem tratar os resultados parciais como ciência:

```powershell
python scripts/28_treinar_modelos_temporais_sensibilidade.py --limit-windows 1
python scripts/29_selecao_metaexplicavel.py
python scripts/30_retreinar_modelos_finalistas.py --limit-windows 1
```

Para a execução científica completa (após auditar a execução diagnóstica):

```powershell
python scripts/28_treinar_modelos_temporais_sensibilidade.py
python scripts/29_selecao_metaexplicavel.py
python scripts/30_retreinar_modelos_finalistas.py
python scripts/31_gerar_previsoes_portfolio.py
```

O **29 é obrigatório antes do 30**, mas pode ser feito antes ou depois do 28, desde que seus insumos sejam exclusivos da validação.

### G. O que enviar para continuarmos

1. Se for possível: o ZIP da pasta de código e os arquivos Parquet/CSV acima, **sem credenciais/tokens**. Se os painéis forem muito grandes, envie só a listagem e amostras com **estrutura/colunas**, não invente registros.
2. O conteúdo do terminal com `--preflight` de 28 e 30 e eventuais traceback(s).
3. Confirmação dos valores científicos do item D, se já foram aprovados; caso contrário, diga quais dependem de reunião com orientador.
4. Informe Python, GPU/driver (saída do `nvidia-smi`), memória RAM disponível e espaço livre para estimarmos viabilidade da execução completa, especialmente modelos por janela/fundo.

## 3. Validação obtida nesta entrega

- `python -m compileall -q scripts src tests`: aprovado.
- `python -m pytest -q tests`: **12 testes aprovados** (5 anteriores + 7 novos de integração, segurança temporal e retuning), com entradas sintéticas.
- Os testes alteraram deliberadamente `y_true` em TEST e verificaram que as previsões de 28 e 30 permaneciam inalteradas.
- `pyarrow` não estava instalado no ambiente de preparação, e o acesso ao repositório de pacotes não estava disponível. Os testes simularam apenas o mecanismo de persistência Parquet usando Pickle; **não** atestam leitura/escrita Parquet real.
- Os arquivos empíricos do painel e os relatórios do legado não estão presentes no ZIP recebido. Nenhum backtest real nem resultado científico foi produzido.

## 4. Pendências metodológicas que permanecem

- Proveniência automática e verificável do relatório 29; refit temporal ARIMA/ARIMAX em dados reais pode ser computacionalmente elevado; arquiteturas profundas do 28 ainda não foram implementadas.
- Cenários de ablação no 30 além de `R1D` ainda precisam de implementação e aprovação de critérios de comparação.
- GARCH/risco, capacidade de liquidez e SPA continuam sujeitos às ressalvas anteriores. Esses pontos não foram apresentados como concluídos nesta entrega.
