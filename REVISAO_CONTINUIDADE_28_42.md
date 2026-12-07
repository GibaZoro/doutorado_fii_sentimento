# REVISÃO E CONTINUIDADE — 08/10/2026

Fonte: `STATUS_TRANSFERENCIA.md` lido antes das alterações.

## Preservação
- Scripts 00–21 e `src/glaciano/` preservados; 22–23 reconstruídos e revisados.
- 23 agora restringe a inclusão de scripts numerados a 00–23, preservando fronteira R0-D.
- 24: ajuste de URL ausente no detector de duplicatas.
- 25: vínculo determinístico, com múltiplas entidades explícitas.
- 26: depende de modelo e classes congelados no YAML.
- 27: deslocamento semanal >=1 e estatísticas textuais ausentes continuam NaN.

## Implementação nova 28–42
- 28: validação de configuração ARIMA/ARIMAX; **execução econométrica bloqueada** até adaptação do contrato de splits e targets as-of. Deep learning não implementado.
- 29: seleção por critérios explícitos de VALIDATION, depende de diagnóstico de entrada identificado.
- 30: verifica política de treino e bloqueia até conectar contratos de janelas/modelos legados.
- 31: transforma previsões congeladas do teste em entradas de portfólio.
- 32: Ledoit-Wolf com janela histórica; GARCH, downside e CVaR ainda não implementados nesta etapa.
- 33: otimizador média-variância, custos e turnover; bloqueia participação em volume até existir volume as-of e capacidade verificável.
- 34: avaliação líquida com alinhamento de holding informado externamente; não fabrica retornos.
- 35: Newey-West; bootstrap e SPA ainda não implementados.
- 36: Markov-Switching **somente ex post**.
- 37–40: artefatos de publicação a partir de resultados verificados.
- 41: inventário de configuração, hashes e versões, **não** certificação de execução científica.
- 42: pacote condicionado a parâmetros definidos e produtos anteriores.

## Lacunas cientificamente bloqueantes
- Parâmetros `null` do config continuam pendentes, não foram arbitrados.
- Não há outputs empíricos necessários no ZIP de transferência: a execução integral com dados reais não ocorreu.
- Vários componentes são implementações parciais que precisam completar contratos, métodos e testes antes de uso científico.
- `--preflight` verifica parâmetros requeridos, não garante dados, compatibilidade ou rigor empírico.

## Sequência segura
1. Definir previamente parâmetros, fontes, universo e contrato de splits temporais.
2. Conectar e validar 28 e 30 com treino/validação, refit as-of e previsões OOS.
3. Completar GARCH/downside/CVaR, liquidez/execução realista, bootstrap/SPA e sensibilidades.
4. Validar regressões temporais, stress tests, comparações de benchmark, testes end-to-end e só então publicar.
