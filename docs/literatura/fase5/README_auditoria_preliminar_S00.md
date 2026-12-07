# Auditoria preliminar das fontes primárias do S00

Os cinco PDFs foram identificados como os trabalhos declarados no script `S00_matriz_literatura_protocolos.py`. Os bytes dos PDFs originais foram mantidos e seus SHA-256 estão no manifesto JSON.

**Limite:** esta é uma identificação documental e triagem de inconsistências pontuais. Não é validação integral dos 90 elementos dos cinco artigos nem aprovação científica final do S00.

## Pendências objetivas
- Habbab et al. (2025), PDF p. 14, seção 3.5, Eq. (11): RMSE está explicitamente definido; S00 o marca como informação insuficiente.
- Habbab et al. (2025), PDF p. 14 e 22: há grid search e procedimento de tuning; S00 marca o item como informação insuficiente.
- Habbab et al. (2025), PDF p. 23: há quatro comparadores regressivos, incluindo a versão ML sem indicadores técnicos, não só HLTM/TBATS/ARIMA.
- Goswami e Uddin (2026), PDF p. 10, Eq. (9): R2 OOS é definido, mas S00 diz que não consta.
- Goswami e Uddin (2026), PDF p. 10: partição treino (2000-2017) e teste (2018-2019) explícita, não registrada no campo temporal atual.

Não alterar S00 automaticamente: revisar as entradas sob controle de mudança e documentar proveniência antes de congelar a matriz. Cohen permanece fora do pacote; sua fonte é resumo estruturado, conforme o contrato S00.
