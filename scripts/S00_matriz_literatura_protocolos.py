#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
S00_matriz_literatura_protocolos.py — ETAPA 0 da camada secundária da Fase 5.

Congela a matriz de literatura ANTES de qualquer cálculo secundário. Nada de
S01 a S06 pode rodar antes de o SHA-256 desta matriz estar registrado.

REGRA DE EXTRAÇÃO: só entra o que está explicitamente suportado pelo documento.
`INFORMACAO_INSUFICIENTE` é resposta válida e PREFERÍVEL a uma inferência
plausível. Lacuna não se completa por conhecimento geral.

SEIS TRABALHOS: cinco com documento primário completo lido em 10/09/2026, e
Cohen et al. sob regime especial — resumo estruturado fornecido pelo usuário,
documento primário indisponível, extração restrita ao conteúdo explícito do
resumo. Cohen NÃO bloqueia o fechamento da matriz e NÃO entra no S06.

Formato LONGO: uma linha por (artigo, elemento). O estado de harmonização é
propriedade do ELEMENTO, não do artigo — misturar os dois foi o que produziu, na
literatura que lemos, afirmações de comparabilidade que o dado não sustenta.

Camada secundária pós-hoc. Não lê previsão, não lê modelo, não altera nada da
Fase 1 a 4.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import pandas as pd                                         # noqa: E402

REPORTS = RAIZ / "outputs" / "reports"

EXATO = "REPRODUZIVEL_EXATAMENTE"
PARCIAL = "REPRODUZIVEL_PARCIALMENTE"
NAO_HARM = "NAO_HARMONIZAVEL"
INSUF = "INFORMACAO_INSUFICIENTE"

# Uma linha INFORMACAO_INSUFICIENTE pode DOCUMENTAR por que a informacao falta,
# mas nunca afirmar um valor utilizavel. A distincao e feita por prefixo
# declarado: sem prefixo, o campo tem de ficar vazio.
MARCADORES_INSUF = ("AMBIGUO NO DOCUMENTO PRIMARIO:", "NAO CONSTA:")

ELEMENTOS = [
    "mercado", "ativo", "frequencia", "alvo", "unidade_de_analise", "horizonte",
    "preditores", "modelos", "benchmark", "definicao_exata_da_metrica",
    "pooling", "tuning", "desenho_temporal", "inferencia", "xai",
    "estabilidade_xai", "contribuicao_reivindicada",
    "limitacao_relevante_para_nos",
]

# (valor, estado, localizacao) — localizacao vazia significa que o campo é
# INSUF e não há onde apontar.
L = {
 "mercado": ("Estados Unidos", EXATO, "Sec. 3, p. 577"),
 "ativo": ("486 REITs listados em NYSE, AMEX e NASDAQ; CRSP", EXATO, "Sec. 3, p. 577"),
 "frequencia": ("mensal", EXATO, "Sec. 3, p. 577"),
 "alvo": ("retorno excedente individual sobre a T-bill de 1 mes", EXATO, "Sec. 3, p. 577"),
 "unidade_de_analise": ("REIT x mes", EXATO, "Sec. 4.1, p. 579"),
 "horizonte": ("1 mes a frente", EXATO, "Eq. 1-2, p. 577-578"),
 "preditores": ("863 = 94 caracteristicas x (8 macro + 1) + 17 dummies setoriais", EXATO, "Eq. 3, p. 578"),
 "modelos": ("14: OLS, OLS-2, OLS-3, PCR, LASSO, ENet, RF, GBRT, ERT, NN1-NN5", EXATO, "Sec. 3, p. 578"),
 "benchmark": ("previsao ZERO; denominador soma(r^2), R2 nao centralizado", EXATO, "Sec. 4.1, p. 579"),
 "definicao_exata_da_metrica": ("R2_oos = 1 - soma_(i,t) (r - r_hat)^2 / soma_(i,t) r^2", EXATO, "Sec. 4.1, p. 579"),
 "pooling": ("agrupado entre REITs e ao longo do tempo; avaliacao de painel", EXATO, "Sec. 4.1, p. 579"),
 "tuning": ("NENHUM; hiperparametros default; declarado como limite inferior", EXATO, "Sec. 3, p. 578"),
 "desenho_temporal": ("divisao unica 50/50; treino 1990-2005, teste 2006-2021; refit anual, treino +1 ano, teste 12 meses; SEM amostra de validacao", EXATO, "Sec. 3, p. 578"),
 "inferencia": ("ausente para acuracia preditiva; nao ha DM nem correcao de multiplicidade. Ha t-stat de Sharpe no nivel de carteira", PARCIAL, "Tabelas 1-3 e 10"),
 "xai": ("importancia por zerar o preditor dentro de cada amostra de treino e medir a reducao de R2, com media entre amostras", EXATO, "Sec. 4.10, p. 590-591"),
 "estabilidade_xai": ("apenas descritiva: relatam que os top-10 permanecem 'relatively stable over time' no Apendice H; sem metrica de estabilidade", PARCIAL, "Sec. 4.10, p. 595; Apendice H"),
 "contribuicao_reivindicada": ("REITs sao mais previsiveis que acoes; ganhos economicos significativos; R2_oos de 5,01% (NN1), 4,52% (ERT), 3,37% (ENet)", EXATO, "Resumo; Tabela 1"),
 "limitacao_relevante_para_nos": ("o R2 e relativo a previsao zero, nao a media historica OOS; sem tuning; sem inferencia de acuracia; previsibilidade concentrada em 2020-2021 (excluindo-os, ENet cai de 3,37 para 1,29 e ERT de 4,52 para 1,23)", EXATO, "Tabela 2, coluna 'All ex 20-21'"),
}

J = {
 "mercado": ("Estados Unidos", EXATO, "Sec. Data"),
 "ativo": ("151 REITs de acoes, constituintes do indice NAREIT", EXATO, "Introducao, p. 3"),
 "frequencia": ("SEMANAL; 114.806 observacoes transversais", EXATO, "Introducao, p. 3; Tabela 1"),
 "alvo": ("DOIS alvos simultaneos: retorno semanal e volatilidade semanal (desvio dos cinco retornos diarios)", EXATO, "Tabela 1, p. 9"),
 "unidade_de_analise": ("REIT x semana", EXATO, "Tabela 1, p. 9"),
 "horizonte": ("1 semana", PARCIAL, "Tabela 1, p. 9"),
 "preditores": ("24 variaveis: tipo de propriedade, contabeis e macroeconomicas", EXATO, "Tabela 1, p. 9-10"),
 "modelos": ("XGBoost", EXATO, "Sec. Methodology, p. 10"),
 "benchmark": ("LASSO, e apenas para as estimativas de retorno; os autores declaram que comparar com regressao tradicional nao e o foco", EXATO, "Sec. Methodology, p. 13; Sec. Results, p. 16"),
 "definicao_exata_da_metrica": ("AMBIGUO NO DOCUMENTO PRIMARIO: a Tabela 3 imprime R2 = 1 - soma(y - y_hat)^2 / soma(y_barra)^2, cujo denominador e n vezes a media ao quadrado. Ou e erro tipografico para soma(y - y_barra)^2, o R2 usual, ou e denominador nao padrao; escolher entre as duas leituras seria inventar. MSE e MAE constam com formula inequivoca", INSUF, ""),
 "pooling": ("", INSUF, ""),
 "tuning": ("busca de hiperparametros no inicio de cada ano", EXATO, "Sec. Methodology, p. 13"),
 "desenho_temporal": ("janela expansiva, 27 passagens; primeira usa 5 anos com 80% treino e 20% teste; treino cresce 1 ano por iteracao", EXATO, "Sec. Methodology, p. 13; Fig. 2"),
 "inferencia": ("ausente; sem teste formal de diferenca de acuracia e sem correcao de multiplicidade", PARCIAL, "Sec. Results, p. 16"),
 "xai": ("SHAP e ALE, calculados sobre o conjunto de TREINO", EXATO, "Sec. Feature Importance, p. 14-15"),
 "estabilidade_xai": ("por INSPECAO VISUAL: top-10 em quatro subperiodos (Figs. 3-4) e series anuais de dois agregados, macro x REIT-specific (Figs. 5-6). A Tabela 4 traz Spearman entre drivers de RETORNO e de VOLATILIDADE, NAO entre janelas de tempo. Sem metrica de estabilidade entre janelas, sem contabilidade de suporte, sem inferencia", EXATO, "Sec. Results, p. 16-20; Tabela 4, p. 18"),
 "contribuicao_reivindicada": ("nenhuma variavel domina consistentemente; a importancia varia no tempo; macro perde peso e caracteristicas proprias do REIT ganham; em crises os drivers de risco e retorno se correlacionam mais", EXATO, "Resumo; Sec. Results"),
 "limitacao_relevante_para_nos": ("SHAP no treino, nao fora da amostra; instabilidade afirmada mas nao medida; apenas 24 variaveis, de modo que o problema de preenchimento do top-K praticamente nao se manifesta; benchmark unico e declaradamente secundario", EXATO, "derivado dos campos acima"),
}

H = {
 "mercado": ("Estados Unidos, Reino Unido e Australia", EXATO, "Resumo"),
 "ativo": ("30 REITs, mais 30 acoes e 30 titulos para a carteira", EXATO, "Resumo; Sec. 1, p. 3"),
 "frequencia": ("diaria", EXATO, "Sec. 1, p. 3"),
 "alvo": ("PRECO futuro do REIT, nao retorno", EXATO, "Resumo; Sec. 1"),
 "unidade_de_analise": ("ativo x dia", PARCIAL, "Sec. 1, p. 3"),
 "horizonte": ("periodos de 30, 60, 90, 120 e 150 dias; dois metodos: um dia a frente fora da amostra e N dias a frente", EXATO, "Sec. 1, p. 3"),
 "preditores": ("precos historicos do REIT mais indicadores de analise tecnica (medias moveis, MACD, Bollinger, momentum)", EXATO, "Sec. 1, p. 3; Sec. 2.3, p. 8"),
 "modelos": ("LR, SVR, kNN, XGBoost e LSTM", EXATO, "Resumo"),
 "benchmark": ('Quatro categorias de comparacao na regressao: modelos ML sem indicadores tecnicos, HLTM, TBATS e ARIMA. A otimizacao de carteira utiliza comparadores adicionais.', EXATO, 'Sec. 4.3.1-4.3.2, p. 22-26'),
 "definicao_exata_da_metrica": ('RMSE = sqrt(soma_i(P_i-P_hat_i)^2/n), calculado por ativo sobre precos na escala original, em USD.', EXATO, 'Sec. 3.5, Eq. 11, p. 14-15'),
 "pooling": ("", INSUF, ""),
 "tuning": ('Grid search por ativo nos algoritmos com hiperparametros ajustaveis; LR sem tuning. Ajustados os hiperparametros, os modelos sao treinados sobre treino mais validacao para avaliacao no teste.', EXATO, 'Sec. 3.4, p. 14; Sec. 4.2, p. 21-22'),
 "desenho_temporal": ('Treino jan/2019-jul/2020 (218 pontos); validacao jul/2020-jan/2021 (110 pontos); teste jan/2021-jul/2021 (154 pontos). Os meses de fronteira se sobrepoem nas descricoes textuais; datas exatas de corte exigem cautela.', PARCIAL, 'Sec. 3.1, p. 9; Sec. 4.2, p. 21'),
 "inferencia": ('Testes bilaterais de Kolmogorov-Smirnov para comparar distribuicoes de RMSE entre algoritmos com e sem indicadores tecnicos, com Bonferroni para cinco periodos (alfa ajustado 0,01). O artigo tambem emprega KS na comparacao de distribuicoes de retorno e risco das carteiras. Nao equivale ao teste DM de perdas preditivas.', PARCIAL, 'Sec. 5, resultados das comparacoes de RMSE e de carteiras, p. 28-32'),
 "xai": ("SHAP e SAGE", EXATO, "Resumo; Sec. 1, p. 3"),
 "estabilidade_xai": ("", INSUF, ""),
 "contribuicao_reivindicada": ("indicadores tecnicos reduzem o erro de previsao em ate 60% em alguns casos, e a carteira com esses indicadores supera a construida so com precos passados", EXATO, "Resumo"),
 "limitacao_relevante_para_nos": ("prever PRECO, serie fortemente autocorrelacionada, torna a taxa de erro pouco informativa sobre habilidade preditiva de RETORNO; nao harmonizavel com o nosso alvo", EXATO, "derivado do campo alvo"),
}

G = {
 "mercado": ("Estados Unidos", EXATO, "Sec. 2.1, p. 226"),
 "ativo": ("10.075 firmas; acoes, nao REITs", EXATO, "Sec. 2.1, p. 227"),
 "frequencia": ("mensal", EXATO, "Sec. 2.1, p. 226"),
 "alvo": ("retorno do mes seguinte, como retorno excedente e como retorno anormal sobre mercado, FF3 e FF4", EXATO, "Sec. 2.1, p. 227"),
 "unidade_de_analise": ("firma x mes", EXATO, "Sec. 2.1, p. 227"),
 "horizonte": ("1 mes a frente", EXATO, "Sec. 2.1, p. 227"),
 "preditores": ("664 = 166 caracteristicas x (3 fatores macro latentes + 1); os 3 fatores vem de PCA sobre 12 variaveis de Welch e Goyal", EXATO, "Sec. 2.1, p. 227"),
 "modelos": ("LR, RF, Extra Tree Regressor, XGBoost e DNN com 1 a 5 camadas", EXATO, "Sec. 2.2, p. 228"),
 "benchmark": ('O R2_OOS nao centrado possui denominador soma(r^2), matematicamente equivalente ao benchmark de previsao zero; o artigo nao o apresenta como modelo benchmark nominal independente.', PARCIAL, 'Sec. 2.4, Eq. 9, p. 232'),
 "definicao_exata_da_metrica": ('R2_OOS = 1 - soma((r-r_hat)^2)/soma(r^2) sobre a amostra de teste; MAE e MSE tambem possuem formulas explicitas.', EXATO, 'Sec. 2.4, Eqs. 7-9, p. 232'),
 "pooling": ("", INSUF, ""),
 "tuning": ("grid search", PARCIAL, "Sec. 3, p. 225"),
 "desenho_temporal": ('Amostra principal jan/2000-jul/2019. Sec. 2.4: treino 2000-2017, teste 2018-2019. Sec. 4.2 menciona treino ate 2018 e teste 2018-2019, uma inconsistencia textual que nao deve ser resolvida por inferencia. Robustez com particao aleatoria e janelas moveis.', PARCIAL, 'Sec. 2.4, p. 232; Sec. 4.2, p. 244-246'),
 "inferencia": ("nao ha teste de diferenca de acuracia; a significancia reportada e economica, por carteiras long-short", PARCIAL, "Sec. 3, p. 225"),
 "xai": ("SHAP, confrontado com LOOM (leave-one-out ao estilo de Gu et al. 2020) e com carteiras long-short por valor da feature", EXATO, "Sec. 2, p. 225"),
 "estabilidade_xai": ("", INSUF, ""),
 "contribuicao_reivindicada": ("momentum e features de negociacao tem alto poder preditivo; boosting tem melhor desempenho fora da amostra; SHAP e menos custoso que LOOM", EXATO, "Resumo; Sec. 1, p. 225"),
 "limitacao_relevante_para_nos": ("relatam que SHAP e LOOM discordam, com beta e roaq importantes pelo SHAP e nao importantes pelo LOOM, mas chamam a diferenca de 'slight', NAO a quantificam, NAO a testam e NAO a organizam por blocos informacionais. E exatamente a lacuna do S04-Fase 5", EXATO, "Sec. 1, p. 225"),
}

W = {
 "mercado": ("Estados Unidos", EXATO, "Sec. 2.2"),
 "ativo": ("indice agregado FTSE NAREIT U.S. Real Estate, nao fundos individuais", EXATO, "Sec. 2.2"),
 "frequencia": ("mensal", PARCIAL, "Sec. 2.2"),
 "alvo": ("retorno do indice de REITs", EXATO, "Eq. 2"),
 "unidade_de_analise": ("serie temporal do indice; NAO ha corte transversal", EXATO, "Sec. 2.2"),
 "horizonte": ("nao se aplica: causalidade dentro da amostra, nao previsao", NAO_HARM, "Sec. 2.1"),
 "preditores": ("5 macro: PIB, indice Dow Jones, taxa de juros efetiva, desemprego e inflacao esperada; 1994.01 a 2019.12", EXATO, "Sec. 2.2"),
 "modelos": ("Bootstrap Fourier Granger Causality in Quantiles (BFGQC), com expansao de Fourier e teste de Wald", EXATO, "Eq. 1-3"),
 "benchmark": ("nao se aplica", NAO_HARM, "Sec. 2.1"),
 "definicao_exata_da_metrica": ("estatistica de Wald sobre quantis; 10.000 iteracoes de bootstrap; lags 2 e frequencia 1,5 por AIC", EXATO, "Eq. 3; Sec. 3.1; Tabela 3"),
 "pooling": ("nao se aplica; serie unica", NAO_HARM, "Sec. 2.2"),
 "tuning": ("selecao de lag e de frequencia por AIC", EXATO, "Sec. 2.1; Sec. 3.1"),
 "desenho_temporal": ("nao ha divisao treino-teste; analise integral dentro da amostra", NAO_HARM, "Sec. 2"),
 "inferencia": ("teste de Wald por quantil, com valores criticos por bootstrap a 1%, 5% e 10%; sem correcao de multiplicidade entre os quantis", EXATO, "Tabelas 4-5"),
 "xai": ("nao se aplica", NAO_HARM, ""),
 "estabilidade_xai": ("nao se aplica", NAO_HARM, ""),
 "contribuicao_reivindicada": ("PIB causa positivamente o retorno de REITs em quase todos os quantis, exceto o 0,1; o indice acionario tem efeito negativo em todos os quantis; juros e desemprego atuam em quantis especificos; inflacao esperada NAO e significativa", EXATO, "Sec. 3.1; Tabela 4; Sec. 4"),
 "limitacao_relevante_para_nos": ("causalidade em quantis DENTRO da amostra, no nivel do indice, sem previsao fora da amostra. Sustenta economicamente o bloco M, que e o unico consistentemente util na nossa ablation, mas nao pode ser lido como previsibilidade", EXATO, "Sec. 4"),
}

# COHEN — regime especial. Fonte: resumo estruturado fornecido pelo usuario em
# 10/09/2026. Documento primario indisponivel. Nada abaixo pode ser ampliado.
C = {
 "mercado": ("zona do euro / mercado europeu de REITs", PARCIAL, "resumo fornecido"),
 "ativo": ("EU-REIT Index, indice agregado", PARCIAL, "resumo fornecido"),
 "frequencia": ("trimestral", PARCIAL, "resumo fornecido"),
 "alvo": ("desempenho e dinamica do EU-REIT Index", PARCIAL, "resumo fornecido"),
 "unidade_de_analise": ("serie temporal do indice", PARCIAL, "resumo fornecido"),
 "horizonte": ("", INSUF, ""),
 "preditores": ("conjunto macroeconomico ampliado: business cycle, bond yields, PPI, producao industrial, credito ao setor privado, ganhos por hora na industria, volumes de construcao e alvaras residenciais", PARCIAL, "resumo fornecido"),
 "modelos": ("ARDL, VECM e causalidade de Granger; relacoes de curto e longo prazo", PARCIAL, "resumo fornecido"),
 "benchmark": ("", INSUF, ""),
 "definicao_exata_da_metrica": ("NAO CONSTA: RMSE, MAE, MAPE e Theil U2 sao declarados, mas as definicoes matematicas nao constam do resumo", INSUF, ""),
 "pooling": ("", INSUF, ""),
 "tuning": ("", INSUF, ""),
 "desenho_temporal": ("NAO CONSTA: janela de treino e teste; o periodo Q3 2006 a Q4 2019 esta em outro campo", INSUF, ""),
 "inferencia": ("NAO CONSTA: correcao por multiplicidade; a causalidade de Granger esta declarada", INSUF, ""),
 "xai": ("nao se aplica", NAO_HARM, "resumo fornecido"),
 "estabilidade_xai": ("nao se aplica", NAO_HARM, "resumo fornecido"),
 "contribuicao_reivindicada": ("o conjunto macroeconomico ampliado acrescenta informacao para avaliacao e forecasting de EU-REITs, melhorando a precisao; sinais: business cycle ciclico, PPI negativo, producao industrial negativa, credito privado negativo, ganhos por hora negativos, volumes de construcao positivos, alvaras residenciais positivos", PARCIAL, "resumo fornecido"),
 "limitacao_relevante_para_nos": ("inferencia causal em serie de indice, NAO harmonizavel com o nosso forecasting OOS transversal. Util para a DISCUSSAO do artigo principal, sustentando que a literatura encontra valor nos macrodrivers, o que dialoga com o bloco M ser o unico consistentemente util na nossa ablation. NAO entra no S06-Fase 5: o protocolo de avaliacao completo e desconhecido", PARCIAL, "resumo fornecido"),
}

ARTIGOS = [
 ("leow_lindenthal_2025", "Enhancing real estate investment trust return forecasts using machine learning",
  "Real Estate Economics 53(3):574-606, 2025", "DOCUMENTO_PRIMARIO_COMPLETO", L),
 ("jenett_et_al_2025", "Dynamics of REIT Returns and Volatility: Analyzing Time-Varying Drivers Through an Explainable Machine Learning Approach",
  "Journal of Real Estate Finance and Economics 72:1-40, 2025", "DOCUMENTO_PRIMARIO_COMPLETO", J),
 ("habbab_et_al_2025", "Improving REITs time-series prediction accuracy using machine learning and technical analysis indicators",
  "Artificial Intelligence Review 58:70, 2025", "DOCUMENTO_PRIMARIO_COMPLETO", H),
 ("goswami_uddin_2026", "Significance of predictors: revisiting stock return predictions using explainable AI",
  "Annals of Operations Research 357:223-257, 2026", "DOCUMENTO_PRIMARIO_COMPLETO", G),
 ("wu_wang_2024", "Revisiting the nexus of REITs returns and macroeconomic variables",
  "Finance Research Letters 59:104837, 2024", "DOCUMENTO_PRIMARIO_COMPLETO", W),
 ("cohen_burinskas_fateye_2026", "Reevaluating macroeconomic drivers for European REIT (EU-REIT) index: an extended exploration of performance factors",
  "DOI 10.1108/JERER-03-2025-0035", "USER_PROVIDED_STRUCTURED_SUMMARY", C),
]

RESTRICAO = {
    "DOCUMENTO_PRIMARIO_COMPLETO": "PDF lido em 10/09/2026",
    "USER_PROVIDED_STRUCTURED_SUMMARY":
        "SOMENTE_CONTEUDO_EXPLICITO_DO_RESUMO; proibido inferir formula, "
        "numero de observacoes, criterios de selecao, especificacao ARDL nao "
        "descrita, detalhes de robustez ou resultados de tabelas nao fornecidos",
}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main() -> int:
    argparse.ArgumentParser(description="ETAPA 0 — matriz de literatura.").parse_args()
    t0 = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    linhas = []
    for chave, titulo, veiculo, fonte, campos in ARTIGOS:
        faltando = set(ELEMENTOS) - set(campos)
        if faltando:
            raise SystemExit("%s sem os elementos %s" % (chave, sorted(faltando)))
        for el in ELEMENTOS:
            valor, estado, onde = campos[el]
            if estado == INSUF and valor.strip() == "" and onde:
                raise SystemExit("%s.%s: INSUF com localizacao" % (chave, el))
            linhas.append({
                "artigo": chave, "titulo": titulo, "veiculo": veiculo,
                "source_type": fonte,
                "documento_primario_disponivel": fonte == "DOCUMENTO_PRIMARIO_COMPLETO",
                "restricao_de_extracao": RESTRICAO[fonte],
                "elemento": el, "valor": valor,
                "estado_harmonizacao": estado,
                "localizacao_no_artigo": onde,
                "entra_no_S06": chave != "cohen_burinskas_fateye_2026",
            })
    d = pd.DataFrame(linhas)

    est = set(d.estado_harmonizacao)
    if not est <= {EXATO, PARCIAL, NAO_HARM, INSUF}:
        raise SystemExit("estado fora dos quatro declarados: %s" % (est,))
    if len(d) != len(ARTIGOS) * len(ELEMENTOS):
        raise SystemExit("matriz incompleta")
    if d.duplicated(["artigo", "elemento"]).any():
        raise SystemExit("par (artigo, elemento) duplicado")
    # lacuna nunca se completa por conhecimento geral
    ins = d[(d.estado_harmonizacao == INSUF) & (d.valor.str.len() > 0)]
    if len(ins) and not ins.valor.str.startswith(MARCADORES_INSUF).all():
        raise SystemExit("INFORMACAO_INSUFICIENTE com conteudo afirmativo: %s"
                         % ins[~ins.valor.str.startswith(MARCADORES_INSUF)]
                         [["artigo", "elemento"]].to_dict("records"))
    coh = d[d.artigo == "cohen_burinskas_fateye_2026"]
    if coh.entra_no_S06.any():
        raise SystemExit("Cohen marcado para entrar no S06")
    if (coh.estado_harmonizacao == EXATO).any():
        raise SystemExit("Cohen com elemento REPRODUZIVEL_EXATAMENTE")

    saida = REPORTS / "fase5_matriz_literatura_protocolos.csv"
    d.to_csv(saida, index=False)
    h = sha256(saida)

    resumo = d.groupby(["artigo", "estado_harmonizacao"]).size().unstack(fill_value=0)
    print("ETAPA 0 · matriz de literatura congelada")
    print(resumo.to_string())
    print("\n  trabalhos %d · elementos por trabalho %d · linhas %d"
          % (d.artigo.nunique(), len(ELEMENTOS), len(d)))
    print("  documento primario %d · resumo estruturado %d"
          % (d[d.documento_primario_disponivel].artigo.nunique(),
             d[~d.documento_primario_disponivel].artigo.nunique()))
    print("  elegiveis ao S06: %s" % sorted(d[d.entra_no_S06].artigo.unique()))
    print("  SHA-256: %s" % h)

    manifesto = {
        "script": "S00_matriz_literatura_protocolos.py", "run_id": run_id,
        "etapa": "ETAPA 0 da camada secundaria da Fase 5",
        "pre_especificado": False,
        "natureza": "analise_secundaria_pos_hoc",
        "reabre_congelamento": False, "reabre_fases_1_a_4": False,
        "hash_script": sha256(RAIZ / "scripts" / "S00_matriz_literatura_protocolos.py"),
        "outputs": {"fase5_matriz_literatura_protocolos.csv": h},
        "trabalhos": {c: f for c, _, _, f, _ in ARTIGOS},
        "contagens": {
            "trabalhos": int(d.artigo.nunique()),
            "elementos_por_trabalho": len(ELEMENTOS),
            "linhas": int(len(d)),
            "por_estado": d.estado_harmonizacao.value_counts().to_dict()},
        "cohen_regime_especial": {
            "source_type": "USER_PROVIDED_STRUCTURED_SUMMARY",
            "documento_primario_disponivel": False,
            "bloqueia_fechamento_da_matriz": False,
            "entra_no_S06": False,
            "restricao": RESTRICAO["USER_PROVIDED_STRUCTURED_SUMMARY"],
            "documento_primario_obtido_depois":
                "podera enriquecer a matriz, mas NAO modifica retroativamente "
                "os protocolos secundarios ja congelados"},
        "le_previsao_ou_modelo": False,
        "altera_artefato_das_fases_1_a_4": False,
        "recursos": {"tempo_s": round(time.time() - t0, 1),
                     "uso_de_infraestrutura_paga": False, "custo_externo_usd": 0.0},
    }
    mp = RAIZ / "logs" / "manifests" / ("S00_matriz_literatura_protocolos__%s.json" % run_id)
    mp.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2, default=str),
                  encoding="utf-8")
    print("  manifesto: %s" % mp.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
