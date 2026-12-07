# Atualização incremental — 15/10/2026

Base: ZIP `Doutorado_Gilberto_continuacao_15_10_2026.zip`.

Modificados: scripts 28, 29, 30. Novo: `src/gilberto/walkforward.py`, `tests/test_walkforward_28_30.py`, `GUIA_PROXIMOS_PASSOS_WINDOWS_28_30.md`.

Outros scripts 00–27 e 31–42 mantidos idênticos ao ZIP de entrada.

Contratos auditados: 09_splits_walkforward.parquet, 08_targets__hN.parquet, 10_matriz__hN__jNN.parquet, 12_selecao_hiperparametros.csv, 27_features_sentimento.parquet, 29_features_selecionadas.csv, 30_previsoes_finalistas_oos.parquet.

**28:** seleção ARIMA/ARIMAX apenas em VALIDATION com forecast as-of e bloqueio de rótulos TEST. A configuração das ordens e exógenas permanece `null` e científica. Não implementado deep learning.

**29:** seleção por janela para evitar informação futura em testes históricos; a tabela de métricas de validação é uma dependência ainda sem produtor automático. O formato global anterior não deve ser usado em TEST walk-forward.

**30:** ajuste usando 10 para features quantitativas, 27 para sentimento e parâmetros do produtor legado 12; retuning opcional apenas sobre VALIDATION (sem acesso a resultados TEST). Refit TRAIN+VALIDATION; ensemble opcional `mean`/`median` conforme configuração, cenário R1D. Cenários de ablação ainda pendentes.

Testes: 12/12 aprovados, dados sintéticos e Parquet emulado em teste. Compilação aprovada. Preflights dos scripts 28 e 30 bloqueados por configuração e dados ausentes, como esperado.

**Não houve execução científica empírica nesta entrega.**
