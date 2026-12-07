# Continuidade técnica — 15/10/2026

Base: `Doutorado_Gilberto_continuacao_28_42.zip`; alterações incrementais, sem reconstrução do núcleo 00–27.

## Código efetivamente ampliado
- `32`: adicionadas matrizes de semivariação/downside e de volatilidade GARCH univariado + correlação Ledoit-Wolf; também CVaR histórico por ativo (não CVaR de carteira). Todas as estimações são feitas com semanas estritamente anteriores à decisão. O output das covariâncias passou a ter múltiplos métodos sob a coluna `method`.
- `33`: novo parâmetro bloqueante `risco.metodo_portfolio`, para escolher **antes** da análise OOS qual matriz de risco será consumida. Corrigido limite de turnover para incluir a liquidação de posições de ativos que deixaram a carteira. Ausências e duplicatas não são descartadas silenciosamente. Participação no volume permanece bloqueada por falta de contrato auditável de volumes e preços as-of.
- `35`: implementados IC bootstrap circular de blocos e diagnóstico múltiplo bootstrap max-t centrado, se houver colunas `net_*` de estratégias candidatas. O max-t **não equivale ao teste SPA de Hansen** e é rotulado como tal. O SPA continua pendente.
- Testes sintéticos, determinísticos e locais em `tests/test_continuacao_risco_inferencia.py`.

## Execução e limitações
- Testes unitários sintéticos: 5 aprovados.
- `compileall` de scripts/src/tests: aprovado.
- Preflight script 32: bloqueado corretamente para parâmetros não definidos (janela, mínimo de observações, alpha CVaR).
- Bibliotecas `arch` e `cvxpy` não estão presentes neste ambiente de validação. Estão declaradas em `env/requirements_doutorado.txt`. A estimação GARCH e o solver não foram executados aqui.
- Nenhuma saída científica foi gerada: o ZIP não contém o painel `data/processed` nem resultados herdados necessários para execução real.

## Pendências prioritárias preservadas
1. `28`: alinhar `09_splits_walkforward.parquet` (nome real do legado) e contratos de labels disponíveis as-of. ARIMA/ARIMAX ainda não executados; implementar as arquiteturas temporais sob grade de validação aprovada.
2. `30`: integrar refit dos modelos legados e retuning opcional com treino/validação por janela. `TEST` nunca é usado na seleção.
3. `32`: validar GARCH em séries reais, checar convergência, sazonalidade, missingness e estabilidade da correlação; verificar custo computacional.
4. `33`: finalizar capacidade, volume e notional as-of; avaliar solver com dados reais.
5. `35`: implementar SPA propriamente dito, caso aprovado no desenho; não substituir por max-t como se fossem o mesmo método.
6. Avaliar `34` com benchmarks alinhados e checar horizonte/holding; auditoria end-to-end 28–42 e documentação de resultados.

Nenhum parâmetro metodológico null foi arbitrado; foi adicionado `risco.metodo_portfolio: null` para decisão explícita.
