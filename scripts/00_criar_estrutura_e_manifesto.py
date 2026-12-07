#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
00_criar_estrutura_e_manifesto.py — Mestrado Glaciano

Prepara o projeto e declara o que ele deve conter. Dois estágios numa execução:

  ESTRUTURA  cria diretórios, config.yaml, .gitignore e README;
             confere permissão da credencial e integridade da árvore.
  MANIFESTO  gera MANIFESTO_SCRIPTS.md a partir de src/glaciano/manifesto.py e
             valida os arquivos em disco contra as três regras de numeração.

Os dois andam juntos porque respondem à mesma pergunta — *o projeto está onde
deveria estar?* — e porque a validação de nomenclatura só faz sentido depois que
os diretórios existem.

Regras verificadas no estágio MANIFESTO:
  R1  todo script começa com o número da sua ordem de execução
  R2  todo material de saída agregado leva o número do script que o criou
  R3  números inteiros e sequenciais; letra só para inserção posterior,
      presa ao inteiro anterior e em ordem alfabética sem lacuna

Idempotente e ADITIVO: nunca apaga, nunca sobrescreve arquivo existente. Um
arquivo já presente é reportado como `mantido`. Para regravar os arquivos-modelo
(config, README, gitignore) use --force; os dados nunca são tocados, em nenhuma
circunstância.

Estrutura conforme DESENHO_ESTRUTURA.md e "Arquitetura completa da seção de
Resultados.md", incluindo a camada científica outputs/results/mestrado/.

Único script executável num diretório vazio. Somente stdlib.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import csv
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Tuple

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from glaciano import manifesto as man  # noqa: E402

# --------------------------------------------------------------- diretórios
# (caminho, cria .gitkeep?, papel)
DIRETORIOS: List[Tuple[str, bool, str]] = [
    ("config",                          False, "parâmetros e credenciais"),
    ("scripts",                         False, "executáveis 00–23 e a família 17a_RM–17g_RM"),
    ("src/glaciano",                    False, "biblioteca importada, nunca executada"),
    ("src/gilberto",                    False, "extensões do doutorado 24–42"),
    ("data/text_corpus/raw",            True,  "corpus textual bruto do doutorado"),
    ("data/text_corpus/normalized",     True,  "corpus textual normalizado"),
    ("outputs/results/doutorado",       True,  "resultados científicos do doutorado"),
    ("outputs/risk",                    True,  "matrizes e diagnósticos de risco"),
    ("outputs/portfolio",               True,  "pesos e retornos de carteiras"),
    ("logs/manifests_doutorado",        True,  "manifestos dos scripts 24–42"),

    ("data/raw/okanebox",               True,  "JSON verbatim da API — IMUTÁVEL, só o 01 escreve"),
    ("data/external",                   True,  "CSV da B3, séries macro baixadas"),
    ("data/interim/csv",                True,  "CSVs achatados com códigos mnemônicos (02a)"),
    ("data/processed",                  True,  "painéis, features, targets, splits, matrizes"),

    ("models",                          True,  "modelos serializados por janela walk-forward"),

    ("outputs/predictions",             True,  "previsões OOS por modelo × target × janela"),
    ("outputs/results/mestrado/RM01_formacao_amostra",        True, "4.1 formação da amostra"),
    ("outputs/results/mestrado/RM02_caracterizacao_painel",   True, "4.2 caracterização do painel"),
    ("outputs/results/mestrado/RM03_previsao_oos",            True, "4.3 previsão fora da amostra"),
    ("outputs/results/mestrado/RM04_ablacao_informacional",   True, "4.4 ablação por bloco"),
    ("outputs/results/mestrado/RM05_explicabilidade",         True, "4.5 explicabilidade SHAP"),
    ("outputs/results/mestrado/RM06_estabilidade_inferencia", True, "4.6 estabilidade e inferência"),
    ("outputs/results/mestrado/RM07_sensibilidades_sintese",  True, "4.7 sensibilidades e síntese"),
    ("outputs/figdata",                 True,  "dados finais das figuras — única entrada do 20"),
    ("outputs/tabdata",                 True,  "dados finais das tabelas — única entrada do 21"),
    ("outputs/figures",                 True,  "PDFs vetoriais publicados"),
    ("outputs/tables",                  True,  "arquivos .tex publicados"),
    ("outputs/reports",                 True,  "auditorias e relatórios de validação"),
    ("outputs/package",                 True,  "pacote final do artigo (23)"),

    ("logs",                            True,  "logs de execução"),
    ("logs/manifests",                  True,  "um manifesto JSON por execução de script"),

    ("notebooks/colab",                 True,  "wrappers finos para os scripts 12, 14 e 15"),
    ("env",                             False, "requirements.txt e requirements-colab.txt"),
    ("tests",                           False, "testes de contrato e de anti-vazamento"),
]

# Diretórios grandes e reconstruíveis, candidatos a ficar fora da sincronia do
# Dropbox. Aplicado apenas com --dropbox-ignore, nunca por padrão: marcar como
# ignorado significa deixar de ter backup.
CANDIDATOS_DROPBOX_IGNORE = ["data/raw", "data/interim", "models", "logs"]


# ------------------------------------------------------------ arquivos-modelo

CONFIG_YAML = """\
# config.yaml — Mestrado Glaciano
#
# FONTE ÚNICA dos parâmetros do projeto. Nenhum script pode ter valor hardcoded;
# a CLI apenas sobrescreve o que está aqui.
#
# A seção 24 da "Arquitetura completa da seção de Resultados" exige que as
# definições científicas estejam CONGELADAS antes do fechamento dos Resultados,
# e que os scripts RM01-RM07 apenas as leiam. Enquanto `congelado: false`, os
# valores abaixo são PROPOSTAS e nao decisoes.

projeto:
  nome: mestrado_glaciano
  titulo: >-
    Previsao explicavel multi-horizonte de retornos em FIIs brasileiros
    com painel semanal auditavel
  pergunta_cientifica: >-
    Quais blocos informacionais melhoram a previsao fora da amostra de
    retornos de FIIs brasileiros?
  seed: 42

# ---------------------------------------------------------------------------
# CONGELAMENTO CIENTIFICO
# Vire para true somente quando todos os itens de `pendentes` estiverem
# decididos. O script 22 registra este estado no relatorio de reprodutibilidade.
congelamento:
  congelado: false
  pendentes:
    - metrica_principal
    - taxonomia_ablacao
    - correcao_multiplas_comparacoes_metodo
    - correcao_multiplas_comparacoes_familia
    - criterios_selecao_finalistas
    - explicabilidade_top_k
    - bootstrap_replicacoes
  decididos:
    janela_temporal_analitica: "2010-01-04 a 2026-08-10, decidido em 2026-08-13"
    regra_adjudicacao_proventos: >-
      identidade_instrumento_v1, decidido em 2026-09-03 apos a caracterizacao
      dos 481 casos AMBIGUO e a auditoria dos 14 sem criterio objetivo
    regra_nao_resolvido_proventos: >-
      preservar_nao_imputar_propagar_contaminacao_v1, decidido em 2026-09-03
      apos a auditoria dos 22 fundos com mais de 25% do valor nao resolvido
    criterios_extremo_auditoria: >-
      z_score 5,0 e percentil 0,001-0,999 ativos; IQR implementado e desligado,
      decidido em 2026-09-03 apos o IQRx3 classificar 681.345 observacoes
    protocolo_tuning_12: >-
      Optuna TPE com orcamento por numero de trials (6.768 no total), seed
      derivada por SHA-256, um estudo por model x target x horizon x window,
      selecao por MSE de VALIDATION e refit final em TRAIN+VALIDATION sem early
      stopping; LightGBM e CatBoost em CPU por reprodutibilidade, XGBoost em CUDA
      somente apos preflight aprovado, decidido em 2026-09-04
    linhas_referencia_11: >-
      referencia_principal media_historica_train_global; minimo de 26 observacoes
      elegiveis no TRAIN do fundo para a media por FII, sem fallback para a media
      global; IFIX apenas como ifix_lag_h, baseline preditivo retrospectivo;
      grade de regularizacao por modelo com alpha_max calculado no TRAIN,
      decidido em 2026-09-03
    targets_e_horizontes: >-
      horizontes_principais [1, 4, 13, 26], primario retorno_total, secundario
      retorno_preco, S4 com 12 semanas, decidido em 2026-09-03
    preprocessamento_antivazamento: >-
      imputacao pela mediana do treino, winsorizacao q0.001-q0.999 do treino e
      z-score do treino, nesta ordem; feature sem suporte ou com variancia zero no
      treino fica inativa na janela, decidido em 2026-09-03
    esquema_walk_forward: >-
      treino minimo 260 semanas, validacao 52, teste 52, passo 52, teste nao
      sobreposto e embargo por horizonte, decidido em 2026-09-03
    regra_universo_minimo: >-
      26/13/1 prospectiva (U0_26_13), com S5_sem_atividade_recente retirando
      somente o criterio 13/26, decidido em 2026-09-03 com o diagnostico do 04

# ---------------------------------------------------------------------------
# COLETA (script 01) - ja executado
coleta:
  fonte: okanebox
  base_url: https://www.okanebox.com.br/api
  csv_fundos: data/external/fundosListados-18-02-26.csv
  coluna_codigo: "Codigo"
  bearer_env: OKANEBOX_BEARER
  credenciais: config/credenciais.json
  # A camada bruta nao recorta: sentinelas largas de proposito.
  data_inicio: "19900101"
  data_fim: "20261231"
  workers: 4
  tentativas: 4
  timeout: 60

# ---------------------------------------------------------------------------
# PROVENTOS (script 02c) - DECIDIDAS em 2026-09-03
#
# Duas politicas distintas, porque os problemas sao de naturezas diferentes:
# AMBIGUO tem evidencia com mais de um candidato plausivel; NAO_RESOLVIDO nao
# tem evidencia alguma. Ver NOTA_PROVENTOS_DUPLICADOS.md e os diagnosticos
# 02c_ambiguos_caracterizacao.csv e 02c_alto_impacto_valor_auditoria.csv.
proventos:
  # Hierarquia de identidade objetiva. Nenhum passo escolhe por conveniencia:
  # cada um exige um discriminador documental. Sem discriminador, AMBIGUO.
  #   1. codigo de negociacao do FNET aponta 1 candidato e ele e cota principal
  #   2. FNET nao discrimina, mas ha exatamente 1 cota principal
  #   3. nenhum candidato e cota principal — ELEGIBILIDADE ECONOMICA VEM ANTES DE
  #      IDENTIDADE. Se a identidade estiver confirmada (ticker ou CVM apontam 1),
  #      sai VALIDADO_IDENTIDADE_NAO_ELEGIVEL; senao, NAO_ELEGIVEL_INSTRUMENTO.
  #      Nos dois casos usar_no_painel=0: confirmar QUEM recebeu nao torna o
  #      recibo o instrumento do painel.
  #   4. CVM associa ao CNPJ do fundo exatamente 1 candidato QUE SEJA cota
  #      principal (identificar um recibo nao resolve o provento da cota)
  #   5. varios ISINs sob o MESMO CNPJ: campos economicos iguais -> colapsa como
  #      evento unico da entidade, preservando todos os ISINs na proveniencia;
  #      valores diferentes -> AMBIGUO
  #   6. sem discriminador objetivo -> AMBIGUO
  regra_adjudicacao: identidade_instrumento_v1

  # NAO imputar, NAO assumir zero, NAO escolher maximo, NAO somar e NAO excluir
  # o fundo inteiro. O evento fica armazenado com usar_no_painel=0 e a incerteza
  # e propagada ao nivel do TARGET, no script 08: janela de retorno total que
  # contenha evento NAO_RESOLVIDO recebe NA e elegibilidade 0, com motivo
  # PROVENTO_NAO_RESOLVIDO. Retorno de preco e features sem provento seguem
  # utilizaveis. Evidencia: HOSI11 tem 46,3% do valor nao resolvido mas perderia
  # 0,3% das origens em h=1 e 8,3% em h=26 — excluir o fundo destruiria serie valida.
  regra_nao_resolvido: preservar_nao_imputar_propagar_contaminacao_v1

# ---------------------------------------------------------------------------
# JANELA ANALITICA (script 03) - DECIDIDA
periodo:
  inicio: "2010-01-04"
  fim: "2026-08-10"
  observacao: >-
    DECIDIDO em 2026-08-13: sem recorte em 2016. A janela analitica acompanha a
    cobertura real da camada bruta - do primeiro pregao disponivel na API ate o
    ultimo dia coletado. Preserva o historico de 42 fundos que negociavam antes
    de 2016, incluindo KNRI11 (2010-12-01) e HGLG11 (2011-03-02).

calendario:
  frequencia: "W-FRI"
  fuso: "America/Sao_Paulo"

# ---------------------------------------------------------------------------
# PAINEL (script 03) e UNIVERSO (script 05)
painel:
  stale_fill_max_semanas: 1
  forward_fill_blocos: [demonstrativos, ativos, imoveis]

# ---------------------------------------------------------------------------
# AUDITORIA DO PAINEL (script 04) - DECIDIDA em 2026-09-03
#
# EXTREMO DETECTADO NAO SIGNIFICA OBSERVACAO EXCLUIDA. O 04 audita: nao
# winsoriza, nao remove e nao corrige. Qualquer transformacao pertence ao 10 e e
# ajustada somente na janela de treino.
#
# iqr fica ATIVO: false, e nao apagado. Na execucao de 2026-09-03 o IQR x 3
# classificou 681.345 observacoes e marcou 12 a 16% de dezenas de variaveis:
# no painel atual ele nao separa ocorrencia excepcional, captura parte
# substancial da cauda natural das distribuicoes financeiras. Manter a
# capacidade implementada e desligada torna a escolha reproduzivel e reversivel;
# apagar o codigo faria a decisao desaparecer junto. Evidencia arquivada em
# archive/04_pre_config_criterios_extremo/.
auditoria:
  criterios_extremo:
    z_score:
      ativo: true
      limite: 5.0
    percentil:
      ativo: true
      inferior: 0.001
      superior: 0.999
    iqr:
      ativo: false
      multiplicador: 3.0

# UNIVERSO OPERACIONAL (script 05) - DECIDIDA em 2026-09-03
#
# 26/13/1 aplicada PROSPECTIVAMENTE em cada (FII, week): a elegibilidade de t usa
# somente informacao conhecida ate t. Nenhum fundo e excluido por informacao
# futura, e nenhuma semana e excluida so por nao ter negociado nela - o painel
# preve stale fill de uma semana, e painel amplo nao e universo operacional.
#
#   elegivel(t) = preco_valido(t)
#                 AND idade_preco_semanas(t) <= 1
#                 AND n_negociadas_acumuladas_ate_t >= 26
#                 AND n_negociadas_em_[t-25, t] >= 13
#
# Os 80 fundos que nunca negociaram nao precisam de exclusao global: eles
# simplesmente nunca satisfazem a regra, em semana nenhuma.
#
# ATENCAO A UMA INVERSAO DE CONVENCAO. Em todo o resto deste arquivo, `null`
# significa DECISAO PENDENTE e o script falha. Dentro de um cenario de universo,
# `null` significa CRITERIO NAO APLICADO NAQUELE CENARIO - e o que define o S5. O
# 05 exige que janela_atividade_recente_semanas e minimo_semanas_negociadas_recentes
# sejam nulos JUNTOS; um so nulo e erro, nao cenario.
universo:
  regra:
    principal:
      scenario_id: U0_26_13
      minimo_semanas_negociadas_acumuladas: 26
      janela_atividade_recente_semanas: 26
      minimo_semanas_negociadas_recentes: 13
      idade_preco_maxima_semanas: 1
      exigir_preco_valido: true
      modo_temporal: as_of_week

    # S5 da RM07: retira SOMENTE a exigencia de atividade recente, mantendo todo
    # o resto. Responde a uma pergunta especifica - os resultados dependem de
    # exigir negociacao em ao menos metade das ultimas 26 semanas? - sem
    # introduzir outro limiar arbitrario como 6/26 ou 20/26.
    sensibilidade_s5:
      scenario_id: S5_sem_atividade_recente
      minimo_semanas_negociadas_acumuladas: 26
      janela_atividade_recente_semanas: null
      minimo_semanas_negociadas_recentes: null
      idade_preco_maxima_semanas: 1
      exigir_preco_valido: true
      modo_temporal: as_of_week

  observacao: >-
    DECIDIDO em 2026-09-03 com o diagnostico do 04 na mao: 39,9% das observacoes
    sem negociacao na semana, 8,1% com idade de preco acima do limite e 80 fundos
    que nunca negociaram. A logica 26/13/1 vem do prototipo v11 e foi confirmada,
    nao herdada.

# ---------------------------------------------------------------------------
# MACRO (script 06) - PENDENTE
# Cada serie precisa de fonte, identificador na fonte, frequencia de origem,
# regra de agregacao para W-FRI e defasagem de divulgacao. A defasagem NAO e
# detalhe operacional: alocar o IPCA na semana a que ele se refere, e nao na de
# divulgacao, entrega ao modelo um numero que ninguem tinha - vazamento que
# produz serie plausivel e desempenho melhor, sem aparecer em metrica alguma.
# Proposta anotada no DESENHO_ESTRUTURA §8.6: SELIC, CDI, IPCA e dolar pela API
# SGS do Banco Central; IFIX e Ibovespa pela B3. Proposta, nao decisao.
macro:
  # DECIDIDA em 2026-09-03. Seis series. A defasagem de divulgacao NAO e detalhe
  # operacional: alocar o IPCA na semana de referencia, e nao na de divulgacao,
  # entrega ao modelo um numero que ninguem tinha - vazamento que produz serie
  # plausivel e desempenho melhor sem aparecer em metrica alguma.
  #
  # Meta Selic (432) e nao Selic efetiva (1178): a 432 representa a postura de
  # politica monetaria definida pelo Copom. O CDI (12) permanece porque mede
  # outra dimensao - remuneracao diaria do interbancario, em % ao dia. Usar 1178
  # junto do CDI acrescentaria variavel quase colinear sem ganho conceitual.
  series:

    - series_id: SELIC_META
      source: BCB_SGS
      source_id: 432
      frequencia_origem: diaria
      agregacao_semanal: last_available
      disponibilidade: data_observacao
      inicio_disponibilidade: "1999-03-05"

    # D+1 util e regra CONSERVADORA do estudo, nao caracteristica da fonte: a
    # taxa de um dia entra na semana seguinte se o proximo dia util cair depois
    # da sexta. Atrasa de proposito; nunca antecipa.
    - series_id: CDI
      source: BCB_SGS
      source_id: 12
      frequencia_origem: diaria
      agregacao_semanal: compound
      disponibilidade: proximo_dia_util
      lag_divulgacao_dias_uteis: 1

    # A serie 433 do SGS e indexada pelo MES DE REFERENCIA e nao sabe quando o
    # numero foi conhecido. A data efetiva vem do calendario do IBGE (competencia
    # 2016-12 em diante) e dos releases da Agencia de Noticias (2010-01 a
    # 2016-11), reconstruidos em 2026-09-03: 199 competencias DIVULGADAS e 1
    # AGENDADA. PROIBIDA qualquer formula do tipo mes de referencia + N dias.
    - series_id: IPCA
      source: BCB_SGS
      source_id: 433
      source_disponibilidade: IBGE_CALENDARIO_E_AGENCIA_RELEASES
      frequencia_origem: mensal
      agregacao_semanal: last_released
      disponibilidade: data_divulgacao
      lag_divulgacao_fixo: null

    - series_id: USD_BRL_PTAX_VENDA
      source: BCB_SGS
      source_id: 1
      frequencia_origem: diaria
      agregacao_semanal: last_available
      disponibilidade: data_observacao

    # A B3 fornece 418 fechamentos RETROATIVOS do IFIX anteriores a estreia
    # publica de 03/09/2012 - 1 em 2010, 249 em 2011 e 168 em 2012. A serie tem
    # data-base em 30/12/2010, mas passou a ser divulgada so em 03/09/2012:
    # valor retroativo nao era informacao disponivel na epoca.
    - series_id: IFIX
      source: B3
      source_id: IFIX
      frequencia_origem: diaria
      agregacao_semanal: last_close
      disponibilidade: fechamento
      inicio_disponibilidade: "2012-09-03"
      valores_retroativos_anteriores_proibidos: true

    - series_id: IBOV
      source: B3
      source_id: IBOV
      frequencia_origem: diaria
      agregacao_semanal: last_close
      disponibilidade: fechamento

  observacao: >-
    O 06 NAO cria retorno, diferenca, media movel nem lag. A unica composicao
    permitida e a do CDI, que e a propria agregacao temporal da taxa diaria.
    Transformacao preditiva pertence ao 07.

# ---------------------------------------------------------------------------
# TAXONOMIA DA ABLACAO (script 14, RM04) - PENDENTE
# Os cinco blocos brutos sao C, P, D, A, I (ver DICIONARIO_VARIAVEIS.md) mais o
# bloco macro. Agrupar ou separar A e I e decisao cientifica do projeto, nao
# do agente. Deixado explicitamente nulo.
ablacao:
  taxonomia: null
  observacao: "PENDENTE - definir agrupamento dos blocos C/P/D/A/I e macro"

# ---------------------------------------------------------------------------
# FEATURES, TARGETS, SPLITS - PENDENTES
# FEATURES (script 07) - ESCALAS TEMPORAIS DECIDIDAS em 2026-09-03
#
# Escalas economicamente interpretaveis na grade semanal W-FRI:
#   1 semana imediato · 4 ~1 mes · 13 ~1 trimestre · 26 ~1 semestre · 52 ~1 ano
#
# 2 e 8 NAO entram: com 121 colunas ja no painel, malha mais densa multiplica
# dimensionalidade e redundancia antes mesmo de media movel, volatilidade,
# momentum e ranks. O projeto avalia ganho informacional POR BLOCO, nao procura
# milhares de defasagens ate alguma funcionar.
#
# Janela movel de 1 semana nao entra porque nao agrega informacao. Trimestre e
# 13 e nao 12: na grade semanal, 13 semanas representa melhor o trimestre.
#
# ATENCAO: as escalas estao congeladas, a EXECUCAO do 07 nao. Falta fechar a
# availability_rule dos blocos D, A e I - DTREF e data de REFERENCIA, nao de
# disponibilidade. Ver a sondagem CVM/FNET.
features:
  lags: [1, 4, 13, 26, 52]
  janelas_movel: [4, 13, 26, 52]

# TARGETS (script 08) - DECIDIDOS em 2026-09-03
#
# Horizontes na grade semanal W-FRI: 1 semana, ~1 mes, ~1 trimestre, ~1 semestre.
# 13 e nao 12 pelo mesmo motivo ja adotado nas janelas moveis: 13 semanas
# representam melhor um trimestre numa grade semanal. O v11 usava 12; e
# antecedente metodologico, nao norma - e 12 nao desaparece, vira o S4.
#
# PRIMARIO retorno_total. A pergunta do mestrado e previsao de RETORNOS de FIIs, e
# o desenho preve provento como bloco informacional; usar so valorizacao da cota
# excluiria parcela economicamente relevante do retorno do investidor. E e o que
# da funcao direta a reconciliacao do 02c e a propagacao de incerteza do 08.
#
#   retorno_total(t,h) = (P[t+h] - P[t] + proventos elegiveis em (t, t+h]) / P[t]
#   sem presumir reinvestimento intermediario
#
# SECUNDARIO retorno_preco = P[t+h]/P[t] - 1. Teste de robustez: permite verificar
# se o ganho informacional do retorno_total aparece tambem sem os proventos.
#
# Yield futuro, risco futuro e ranking transversal saem como ARTEFATOS AUXILIARES
# do 08, nao como alvos de modelagem: multiplicar 11-17 por cinco tipos de target
# inflaria a multiplicidade inferencial sem responder nada a mais. O RankIC ja e
# metrica OOS sobre a previsao continua, e nao exige treinar modelo de rank.
targets:
  primario: retorno_total
  secundarios: [retorno_preco]
  horizontes_principais: [1, 4, 13, 26]
  # S4 da RM07: 12 semanas, para comparabilidade com o prototipo v11.
  horizontes_sensibilidade: [12]

# SPLITS WALK-FORWARD (script 09) - DECIDIDOS em 2026-09-03
#
# Anual e NAO SOBREPOSTO na avaliacao:
#   260 semanas de treino minimo   ~5 anos, expoe o modelo a regimes distintos
#    52 semanas de validacao       tuning e selecao sobre um ciclo anual completo
#    52 semanas de teste           cada janela OOS e um ano, o que facilita leitura
#                                  temporal, estabilidade SHAP e comparacao entre janelas
#    52 semanas de passo           blocos de teste sem sobreposicao
#
# passo == teste no cenario principal: varias avaliacoes quase repetidas do mesmo
# periodo inflariam a multiplicidade sem acrescentar evidencia. Janela movel com
# frequencia maior, se um dia interessar, e SENSIBILIDADE, nao especificacao.
#
# Teste de 26 semanas foi considerado e recusado: dobraria o numero de
# treinamentos e fragmentaria a analise temporal com ganho cientifico pequeno.
#
# Treino minimo NAO foi elevado a sete ou oito anos para dar mais cobertura a
# D/A/I: isso mudaria a pergunta empirica em silencio, descartando anos em que
# mercado, proventos e macro ja existiam. A disponibilidade desigual dos blocos e
# fato documentado e deve aparecer na caracterizacao e na ablacao, nao ser
# eliminada pelo split.
#
# EMBARGO POR HORIZONTE, nunca constante: o target em t realiza em t+h, entao as
# h ultimas semanas de treino ja contem realizacao do periodo seguinte. h=1, h=4,
# h=13 e h=26 nao podem compartilhar um mesmo numero arbitrario.
splits:
  esquema: walk_forward
  embargo: por_horizonte
  treino_min_semanas: 260
  validacao_semanas: 52
  teste_semanas: 52
  passo_semanas: 52

# PRE-PROCESSAMENTO (script 10) - DECIDIDO em 2026-09-03
#
# ORDEM CONGELADA, e nao ha outra:
#   1. selecionar features ativas no split
#   2. ajustar imputacao no TREINO   3. imputar
#   4. ajustar winsorizacao no TREINO 5. winsorizar
#   6. ajustar padronizacao no TREINO 7. padronizar
#   8. transformar validation/test com os parametros ja congelados
#
# Mediana e nao media na imputacao: ha caudas pesadas e missingness expressiva.
# Proibidos: media/mediana global, forward fill adicional no 10, KNN, MICE,
# qualquer informacao de validation/test e valor vindo de outra janela.
#
# FEATURE SEM SUPORTE NO TREINO nao e imputada, winsorizada nem padronizada: ela
# fica INATIVA naquela janela e vale 0 depois da transformacao. Vale para D/A/I
# nas primeiras janelas, porque esses blocos so comecam em 2016/2017 - calcular
# mediana de nada, ou aproveitar valor que so aparece em validation/test, seria
# vazamento disfarcado de imputacao. Variancia zero no treino tambem inativa a
# feature: nao se inventa escala nem se divide por zero.
preprocessamento:
  # Anti-vazamento: toda estatistica e ajustada SOMENTE na janela de treino.
  ajuste: apenas_treino

  imputacao:
    metodo: mediana_treino
    # A mascara de imputacao e AUDITORIA. O modelo nao deve aprender diretamente
    # quais celulas foram preenchidas.
    adicionar_indicador_ao_modelo: false

  winsorizacao:
    metodo: quantil_treino
    inferior: 0.001
    superior: 0.999

  padronizacao:
    metodo: zscore_treino

# ---------------------------------------------------------------------------
# MODELAGEM E AVALIACAO - PENDENTES
# LINHAS DE REFERENCIA (script 11)
#
# `media_historica` foi desdobrada em duas: a media do TRAIN inteiro e a media do
# TRAIN do proprio fundo. Sao referencias diferentes - a primeira pergunta se o
# modelo supera o mercado medio, a segunda se ele supera a propria historia do
# fundo - e colapsa-las numa so esconderia qual delas o artigo usou.
#
# IFIX como linha de referencia usa o retorno do indice nas h semanas ANTERIORES
# a t para prever o retorno do fundo nas h semanas seguintes. A leitura
# alternativa - comparar contra o retorno FUTURO do indice - nao e previsao: usa
# informacao que nao existia em t. PENDENTE de confirmacao.
modelos:
  baselines:
    - retorno_zero
    - media_historica_train_global
    - media_historica_train_por_fii
    - ifix_lag_h
    - ols
    - ridge
    - lasso
    - elasticnet

  # DECIDIDA em 2026-09-03. Grade POR MODELO: Ridge, Lasso e ElasticNet penalizam
  # em escalas distintas, e uma lista unica de alpha seria adequada a no maximo
  # um deles.
  #
  # Ridge usa alpha absoluto. Lasso e ElasticNet usam fator RELATIVO a alpha_max,
  # calculado exclusivamente no TRAIN, porque o alpha absoluto que zera os
  # coeficientes depende da escala do target - fixa-lo sem isso amarraria a grade
  # a uma unidade que muda entre targets e horizontes.
  #
  #   alpha_max = max(|X_train' y_train|) / (n_train * l1_ratio)
  #   com l1_ratio = 1 no Lasso, que reduz a max(|X'y|)/n
  #
  # Selecao pela menor MSE de VALIDATION. Empate: vence o mais regularizado,
  # isto e, o maior alpha; persistindo, a menor complexidade efetiva (menos
  # coeficientes nao nulos). O TEST nunca desempata.
  grade_regularizacao:
    # CORRECAO de 04/09/2026. O Ridge do scikit-learn minimiza
    # ||y - Xw||^2 + alpha*||w||^2, SEM dividir por n; Lasso e ElasticNet
    # normalizam a perda por n. Uma grade fixa de alpha nao representa a mesma
    # intensidade de regularizacao quando o TRAIN cresce entre janelas - de ~9 mil
    # observacoes na j01 a ~66 mil na j09. Por isso a grade e de lambda
    # normalizado, convertido em cada split:
    #
    #   alpha_estimador = n_train * lambda_ridge
    #
    # Lasso e ElasticNet NAO mudam de convencao: continuam relativos a alpha_max,
    # porque a funcao objetivo deles ja normaliza por n. Nao misturar as duas.
    ridge:
      lambda:
        - 1.0e-8
        - 1.0e-7
        - 1.0e-6
        - 1.0e-5
        - 1.0e-4
        - 1.0e-3
        - 1.0e-2
        - 1.0e-1
        - 1.0
        - 10.0
        - 100.0
        - 1000.0
        # EXTENSAO UNICA E CONTROLADA, 04/09/2026: 34 de 94 selecoes ficaram em
        # lambda=1000, o teto anterior. Os quatro menores valores da grade nunca
        # foram escolhidos, entao a busca nao esta truncada por baixo.
        - 10000.0
        - 100000.0
    lasso:
      alpha_relativo_alpha_max:
        - 1.0
        - 0.5
        - 0.2
        - 0.1
        - 0.05
        - 0.02
        - 0.01
        - 0.005
        - 0.002
        - 0.001
        - 0.0005
        - 0.0002
        - 0.0001
    elasticnet:
      l1_ratio:
        - 0.1
        - 0.25
        - 0.5
        - 0.75
        - 0.9
      alpha_relativo_alpha_max:
        - 1.0
        - 0.5
        - 0.2
        - 0.1
        - 0.05
        - 0.02
        - 0.01
        - 0.005
        - 0.002
        - 0.001
        - 0.0005
        - 0.0002
        - 0.0001

  # COORDINATE DESCENT (Lasso e ElasticNet) - DECIDIDO em 04/09/2026.
  # A tolerancia NAO foi relaxada: relaxar tol faria o aviso sumir sem que a
  # solucao melhorasse. O que sobe e o teto de iteracoes. O caminho de alpha e
  # percorrido do maior para o menor, com warm start DENTRO da trajetoria - nunca
  # entre janelas, targets, horizontes ou l1_ratio diferentes.
  #
  # Candidato que nao converge NAO pode ser selecionado. Combinacao sem nenhum
  # candidato convergido derruba a execucao.
  coordinate_descent:
    max_iter: 100000
    warm_start_path: true
    selection: cyclic

  # CLASSIFICACAO CIENTIFICA DOS MODELOS - DECIDIDA em 04/09/2026.
  # Declarada, nunca inferida. `padrao` vale para todo modelo nao listado.
  classificacao:
    padrao:
      status_modelo: ADMISSIVEL
      admissivel_comparacao_principal: 1
      admissivel_interpretacao_coeficientes: 1
      admissivel_finalista: 1
      admissivel_ablacao: 1
      justificativa: "linha de referencia admissivel na comparacao cientifica"
    ridge:
      status_modelo: SHRINKAGE_ASSINTOTICO
      admissivel_comparacao_principal: 1
      admissivel_interpretacao_coeficientes: 1
      admissivel_finalista: 1
      admissivel_ablacao: 1
      justificativa: >-
        A validacao favorece com frequencia regularizacao forte o bastante para
        aproximar o modelo da previsao constante dada por
        media_historica_train_global. Com lambda crescente, validation_mse
        converge para o limite constante e a norma L2 dos coeficientes vai a
        zero - de 11,83 em lambda=1e-8 para 3,0e-6 em lambda=1e5. O salto de
        1000 para 100000, com 10000 nunca selecionado, decorre do desempate numa
        regiao praticamente plana: a diferenca entre os dois e de cerca de
        2e-6. NAO interpretar lambda=100000 como intensidade economicamente
        otima especifica. Grade NAO sera ampliada novamente.
        O Ridge nao produz esparsidade: reportar norma L2 dos coeficientes,
        distribuicao absoluta, distancia do MSE ao limite constante e lambda
        selecionado - NUNCA contagem relativa de coeficientes relevantes.
    ols:
      status_modelo: DIAGNOSTICO_NUMERICO
      admissivel_comparacao_principal: 0
      admissivel_interpretacao_coeficientes: 0
      admissivel_finalista: 0
      admissivel_ablacao: 0
      justificativa: >-
        74 de 94 ajustes com deficiencia de posto; numero de condicao mediano
        aproximadamente 1,5e18; MSE OOS medio aproximadamente 349,16; razao
        mediana de MSE frente a referencia aproximadamente 18,94; 0 de 94
        combinacoes superaram a referencia principal. Os resultados NAO sao
        descartados: ficam como evidencia transparente de que a regressao linear
        nao regularizada e numericamente instavel na matriz de features adotada.
        A RM03 reporta o OLS em separado, sem deixar seus valores extremos
        distorcerem escala, media ou ranking dos modelos admissiveis.

  # Minimo de observacoes no TRAIN para calcular a media historica do proprio
  # fundo. Abaixo disso a previsao sai NaN e o fundo e registrado em
  # 11_fallbacks_media_por_fii.csv - nao ha queda silenciosa para a media global,
  # porque isso trocaria uma referencia por outra sem que nada acusasse.
  minimo_obs_treino_por_fii: 26
  arvores: [rf, extratrees, xgboost, lightgbm, catboost, histgb]
  # DECIDIDA em 2026-09-03. A media do TRAIN inteiro, recalculada em cada janela.
  # Nao e a media por FII: fundo novo ou com pouco historico geraria cobertura
  # desigual do proprio benchmark entre observacoes e janelas, e a referencia
  # deixaria de ser comparavel entre elas.
  referencia_principal: media_historica_train_global
  # PROTOCOLO DE TUNING (script 12) - CONGELADO em 04/09/2026.
  #
  # ORCAMENTO POR NUMERO DE TENTATIVAS, nunca por tempo de execucao. Tempo de
  # maquina nao e criterio cientifico de selecao: se o Colab interromper, retoma-se
  # o estudo a partir do checkpoint ate completar o numero congelado de trials.
  #
  # Um estudo INDEPENDENTE por model x target x horizon x window. Com 94
  # combinacoes: 6.768 trials de tuning e 564 refits finais.
  #
  # n_jobs=1 dentro de cada estudo: a documentacao do Optuna alerta que a
  # otimizacao paralela dificulta reproduzir a sequencia exata de amostragem.
  protocolo_tuning:
    metodo: optuna_tpe
    metrica_selecao: mse_validacao
    seed_base: 20260907
    n_startup_trials: 4
    trials_paralelos_por_estudo: 1

    orcamento_trials:
      random_forest: 8
      extra_trees: 8
      hist_gradient_boosting: 12
      xgboost: 16
      lightgbm: 16
      catboost: 12

    # Backend por familia. LightGBM e CatBoost em CPU por REPRODUTIBILIDADE, nao
    # por desempenho: o LightGBM so oferece deterministic=true em CPU e a
    # documentacao do CatBoost declara o treino em GPU como nao deterministico.
    # XGBoost pode usar CUDA, mas SO depois de preflight que treine duas vezes a
    # mesma configuracao e compare as previsoes. Sem aprovacao no preflight, NAO
    # ha fallback silencioso para CPU: para e reporta.
    backend:
      random_forest: cpu
      extra_trees: cpu
      hist_gradient_boosting: cpu
      lightgbm: cpu_deterministico
      catboost: cpu
      xgboost: cuda_apos_preflight

    # AMBIENTE REMOTO do XGBoost - decidido em 04/09/2026. A escolha da Vast nao e
    # por desempenho bruto: e por CONTROLE OPERACIONAL. A execucao la permanece
    # integrada ao fluxo de checkpoints, manifestos e retomada; o Colab, nao.
    # Para matrizes de no maximo ~50 mil linhas x 569 features, os 24 GB da 4090
    # sao folgados - a A100 traz vantagens que este problema nao usa.
    #
    # UM ESTUDO NAO SE DIVIDE ENTRE AMBIENTES. Se a Vast falhar e for preciso
    # migrar para a contingencia, PARA antes, registra a mudanca e recomeca o
    # estudo inteiro no novo ambiente.
    #
    # SERVICO PAGO: se a execucao exigir nova recarga de creditos, PARE e avise
    # antes de iniciar a carga completa.
    backend_xgboost_principal: vast_rtx4090
    backend_xgboost_contingencia: colab_a100
    tolerancia_reprodutibilidade_max_abs: 1.0e-10

    # Seed por estudo, derivada de seed_base + model + target + horizon + window
    # por SHA-256. NAO usar hash() nativo do Python: ele nao e identificador
    # persistente entre ambientes nem entre execucoes.
    derivacao_seed: sha256

    refit_final:
      dados: train_mais_validation
      early_stopping: false
      n_estimators_de: best_iteration_mais_um

    # Falha operacional nao vira resultado ausente em silencio. Estudo que
    # acumular 3 trials falhos por causa operacional para e reporta.
    max_trials_falhos_por_estudo: 3
  criterios_selecao_finalistas: null

avaliacao:
  metrica_principal: null
  metricas: [mae, mse, rmse, r2_oos, acerto_direcional, rankic]

inferencia:
  # METODO e FAMILIA sao decisoes cientificas DISTINTAS e ambas alteram p_adjusted.
  # A familia define o conjunto de hipoteses dentro do qual a correcao e aplicada:
  # corrigir por target, por horizonte, por metrica, por target x horizonte ou
  # globalmente produz p_adjusted diferente para a MESMA estatistica. O agente nao
  # decide nenhuma das duas.
  #
  # O script 17 le as duas ANTES de testar, porque a correcao exige conhecer a
  # familia completa: nao se testa um par, ajusta e grava. Enquanto qualquer uma
  # estiver nula, o 17 roda somente em modo diagnostico e NAO declara p_adjusted.
  correcao_multiplas_comparacoes:
    metodo: null      # holm, benjamini_hochberg, bonferroni ou outro aprovado
    familia: null     # por_target, por_horizonte, por_metrica, target_x_horizonte, global
  nivel_confianca: 0.95
  bootstrap_replicacoes: null

explicabilidade:
  top_k: null

# ---------------------------------------------------------------------------
# APRESENTACAO
# Precisao integral ate o script 19; arredondamento apenas em 20 e 21.
apresentacao:
  precisao_csv_cientifico: integral
  arredondamento: somente_scripts_20_21
  figuras:
    formato: pdf
    largura_cm: 16
"""

GITIGNORE = """\
# Credenciais — nunca versionar
config/credenciais.json
config/config.local.yaml
.env

# Dados: reconstrutíveis pelos scripts 01 e 02a
data/raw/
data/interim/
data/external/*.csv

# Artefatos pesados
models/
outputs/predictions/
*.parquet

# Execução
logs/
!logs/manifests/
__pycache__/
*.pyc
.venv/
venv/

# Sistema
.DS_Store
"""

README = """\
# Projeto Glaciano — Mestrado

Previsão explicável multi-horizonte de retornos em FIIs brasileiros
com painel semanal auditável.

**Pergunta científica:** quais blocos informacionais melhoram a previsão fora da
amostra de retornos de FIIs brasileiros?

## Documentos de referência

| Arquivo | Papel |
|---|---|
| `DESENHO_ESTRUTURA.md` | árvore, fluxo de dados e contrato dos scripts |
| `Arquitetura completa da seção de Resultados.md` | camada científica 17a_RM–17g_RM |
| `DICIONARIO_VARIAVEIS.md` | as 85 variáveis brutas — **gerado, não editar** |
| `config/config.yaml` | parâmetros — fonte única |

## Execução

Fase 1, na ordem — do 03 em diante exige o venv de `env/requirements.txt`:

```bash
python3 scripts/00_criar_estrutura_e_manifesto.py      # estrutura + manifesto
python3 scripts/01_coletar_dados_okanebox.py           # coleta bruta
python3 scripts/02_achatar_validar_dados_brutos.py     # CSVs, dicionário, validação
python3 scripts/02c_reconciliar_proventos_b3_cvm.py    # proventos contra B3 e CVM/FNET
python3 scripts/03_construir_painel_semanal_amplo.py   # painel semanal W-FRI
python3 scripts/04_auditar_painel_amplo.py             # cobertura, flags, chaves
python3 scripts/05_construir_painel_mercado_minimo.py  # universo operacional
python3 scripts/06_integrar_macro_financeiro.py        # bloco macro por divulgação
python3 scripts/07_gerar_features_temporais.py         # features, as-of para D/A/I
python3 scripts/08_definir_targets_horizontes.py       # targets multi-horizonte
python3 scripts/09_criar_splits_walk_forward.py        # janelas com embargo
python3 scripts/10_preprocessar_modelagem.py           # matrizes sem vazamento
```

Depois de alterar qualquer contrato, rode o teste da cadeia antes de regerar o
manifesto — ver abaixo.

## Fases

| Fase | Nome | Scripts |
|---:|---|---|
| 1 | Construção do corpus | `00`–`10` — **FECHADA em 03/09/2026** |
| 2 | Previsão fora da amostra | `11`–`13` — em curso |
| 3 | Contribuição dos blocos | `14` |
| 4 | Explicabilidade e inferência | `15`–`17` |
| 5 | Consolidação científica | `RM01`–`RM07` |
| 6 | Artigo e pacote final | `18`–`23` |

A fase organiza o trabalho; a numeração dos scripts permanece canônica.

Estado: Fase 1 fechada, corpus congelado em `archive/CONGELAMENTO_FASE1_20260903.json`.
Ver `MANIFESTO_SCRIPTS.md` para a cadeia completa e o detalhamento de cada fase.

Depois de alterar qualquer contrato em `src/glaciano/manifesto.py`:

```bash
python3 tests/test_pipeline_dependency_contract.py    # cadeia produtor → artefato → consumidor
python3 scripts/00_criar_estrutura_e_manifesto.py     # regenera o manifesto
```

Os scripts 12, 14 e 15 rodam em Colab; os demais, localmente.

## Regras invioláveis

1. `data/raw/` é imutável — só o script 01 escreve lá.
2. Anti-vazamento é estrutural: estatísticas ajustadas somente na janela de treino.
3. Nenhum resultado científico nasce nos scripts 18–21.
4. Todo número publicado existe antes num CSV da família `17a_RM`–`17g_RM`.
5. Nada é descartado em silêncio: exclusão sem registro é proibida.
6. Precisão integral até o script 19; arredondamento só em 20 e 21.
"""


# ------------------------------------------------------------ operações

def criar_diretorios(raiz: Path) -> Dict[str, int]:
    contagem = {"criados": 0, "existentes": 0, "gitkeep": 0}
    for rel, gitkeep, papel in DIRETORIOS:
        d = raiz / rel
        if d.exists():
            contagem["existentes"] += 1
        else:
            d.mkdir(parents=True, exist_ok=True)
            contagem["criados"] += 1
            print("  criado    {}".format(rel))
        if gitkeep:
            marca = d / ".gitkeep"
            if not marca.exists():
                marca.write_text("# {}\n".format(papel), encoding="utf-8")
                contagem["gitkeep"] += 1
    return contagem


def criar_arquivo(caminho: Path, conteudo: str, force: bool) -> str:
    if caminho.exists() and not force:
        return "mantido"
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(conteudo, encoding="utf-8")
    return "gravado"


def aplicar_dropbox_ignore(raiz: Path) -> List[str]:
    """Marca diretórios como ignorados pelo Dropbox (macOS). Opt-in."""
    aplicados = []
    for rel in CANDIDATOS_DROPBOX_IGNORE:
        d = raiz / rel
        if not d.exists():
            continue
        try:
            subprocess.run(
                ["xattr", "-w", "com.dropbox.ignored", "1", str(d)],
                check=True, capture_output=True)
            aplicados.append(rel)
        except Exception as e:
            print("  AVISO: não foi possível marcar {}: {}".format(rel, e))
    return aplicados


def verificar(raiz: Path) -> List[str]:
    """Confere que a estrutura está completa. Devolve a lista de problemas."""
    problemas = []
    for rel, _gk, _p in DIRETORIOS:
        if not (raiz / rel).is_dir():
            problemas.append("diretório ausente: " + rel)
    for rel in ("config/config.yaml", ".gitignore", "README.md"):
        if not (raiz / rel).exists():
            problemas.append("arquivo ausente: " + rel)
    cred = raiz / "config" / "credenciais.json"
    if cred.exists():
        modo = oct(cred.stat().st_mode)[-3:]
        if modo != "600":
            problemas.append(
                "config/credenciais.json com permissão {} (esperado 600)".format(modo))
    return problemas


def hash_arquivo(caminho: Path) -> str:
    if not caminho.exists():
        return ""
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


# Fixtures de projeto: insumos de configuração, isentos de R2 por decisão declarada.
ISENTOS_R2 = {
    "config.yaml", "credenciais.json", "config.local.yaml", "logging.yaml",
    "README.md", ".gitignore", ".gitkeep", ".DS_Store",
    "DESENHO_ESTRUTURA.md", "MANIFESTO_SCRIPTS.md",
    "Arquitetura completa da seção de Resultados.md",
    "requirements.txt", "requirements-colab.txt",
    "fundosListados-18-02-26.csv", "relatorio_metodologico_v11.txt",
    "Arquitetura completa da seção de Resultados.md",
}

# Diretórios cujo conteúdo é material de saída sujeito a R2.
DIRS_SAIDA = ["data/interim", "data/processed", "models", "outputs", "logs/manifests"]

# Áreas de ARQUIVO: material retirado do namespace operacional sem ser apagado.
# Isento de R2 por decisão declarada — um artefato arquivado guarda o nome que
# tinha quando foi produzido, e é isso que o torna útil como proveniência.
# Renomeá-lo para satisfazer R2 falsificaria a história que ele existe para contar.
#
# Criadas em 2026-09-03 ao arquivar os resíduos do nome `02a` da reconciliação de
# proventos; ver archive/MIGRACAO_20260903_residuos_02a.json, que registra caminho
# anterior, caminho novo, SHA-256, data e motivo de cada arquivo movido.
#
# NENHUM script do pipeline lê destes caminhos. O `archive/` fica fora de
# DIRS_SAIDA de propósito: material superado não pode ser alcançado por glob.
DIRS_ARQUIVO = ["logs/manifests/arquivo", "archive"]

# Aceita "03_", "05c_" e "17a_RM_". Os grupos concatenados formam o prefixo.
PADRAO_NUMERO = re.compile(r"^(\d{2})([a-z])?(_RM)?_")


# ------------------------------------------------------------ validação

def validar_scripts(raiz: Path) -> List[Dict[str, str]]:
    """R1: todo arquivo em scripts/ tem número, e bate com o manifesto."""
    achados: List[Dict[str, str]] = []
    pasta = raiz / "scripts"
    declarados = {s.arquivo: s for s in man.SCRIPTS}
    em_disco = sorted(p.name for p in pasta.glob("*.py"))

    for nome in em_disco:
        if not PADRAO_NUMERO.match(nome):
            achados.append({"regra": "R1", "severidade": "erro", "alvo": "scripts/" + nome,
                            "problema": "arquivo de script sem numero de sequencia"})
        elif nome not in declarados:
            achados.append({"regra": "R1", "severidade": "erro", "alvo": "scripts/" + nome,
                            "problema": "script em disco nao declarado no manifesto"})

    for arquivo, s in declarados.items():
        if s.status == "pronto" and arquivo not in em_disco:
            achados.append({"regra": "R1", "severidade": "erro", "alvo": "scripts/" + arquivo,
                            "problema": "manifesto marca 'pronto' mas o arquivo nao existe"})
    return achados


def validar_saidas(raiz: Path) -> List[Dict[str, str]]:
    """R2: todo material de saída em disco carrega prefixo de script válido."""
    achados: List[Dict[str, str]] = []
    validos = {man.prefixo_esperado(s.numero).lower() for s in man.SCRIPTS}

    for rel in DIRS_SAIDA:
        base = raiz / rel
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            if not p.is_file() or p.name in ISENTOS_R2 or p.name.startswith("."):
                continue
            rp = p.relative_to(raiz).as_posix()
            if any(rp.startswith(a + "/") for a in DIRS_ARQUIVO):
                continue
            m = PADRAO_NUMERO.match(p.name)
            if not m:
                achados.append({
                    "regra": "R2", "severidade": "erro",
                    "alvo": str(p.relative_to(raiz)),
                    "problema": "saida sem prefixo do script produtor"})
                continue
            prefixo = m.group(1) + (m.group(2) or "") + (m.group(3) or "")
            if prefixo.lower() not in validos:
                achados.append({
                    "regra": "R2", "severidade": "erro",
                    "alvo": str(p.relative_to(raiz)),
                    "problema": "prefixo '{}' nao corresponde a script do manifesto".format(prefixo)})
    return achados


def validar_raw(raiz: Path) -> List[Dict[str, str]]:
    """
    R2 na camada bruta, sem exceção.

    São ~1.500 arquivos: o achado é AGREGADO por diretório, senão uma coleta
    malformada geraria mil linhas idênticas e o relatório viraria ilegível.
    """
    achados: List[Dict[str, str]] = []
    base = raiz / "data" / "raw"
    if not base.exists():
        return achados
    sem_prefixo: Dict[str, int] = {}
    total = 0
    for p in sorted(base.rglob("*")):
        if not p.is_file() or p.name.startswith("."):
            continue
        total += 1
        if not PADRAO_NUMERO.match(p.name):
            pai = str(p.parent.relative_to(raiz))
            sem_prefixo[pai] = sem_prefixo.get(pai, 0) + 1
    for pai, n in sorted(sem_prefixo.items()):
        achados.append({
            "regra": "R2", "severidade": "erro",
            "alvo": pai + "/",
            "problema": "{} arquivo(s) sem prefixo do produtor".format(n)})
    return achados


# ------------------------------------------------------------ markdown

def gerar_markdown(raiz: Path, achados: List[Dict[str, str]], run_id: str) -> Path:
    L: List[str] = []
    A = L.append

    prontos = sum(1 for s in man.SCRIPTS if s.status == "pronto")
    inseridos = [s for s in man.SCRIPTS if s.inserido]

    A("# Manifesto dos scripts — Mestrado Glaciano")
    A("")
    A("Gerado por `scripts/00_criar_estrutura_e_manifesto.py` · execução `{}`  ".format(run_id))
    A("{} scripts declarados · {} prontos · {} pendentes".format(
        len(man.SCRIPTS), prontos, len(man.SCRIPTS) - prontos))
    A("")
    A("> **Gerado automaticamente** a partir de `src/glaciano/manifesto.py`.")
    A("> Não editar à mão. Para alterar um script, edite o módulo e reexecute.")
    A("")

    A("## Divisão em fases")
    A("")
    A("A fase é o agrupamento **metodológico** do trabalho; ela não substitui a")
    A("numeração. `00–23` e `RM01–RM07` permanecem os identificadores canônicos.")
    A("")
    A("```text")
    A("FASE    agrupamento metodológico do trabalho")
    A("SCRIPT  unidade operacional numerada")
    A("RM      camada científica de consolidação")
    A("```")
    A("")
    A("| Fase | Nome | Scripts | Estado |")
    A("|---:|---|---|---|")
    for f in man.FASES:
        est = {"fechada": "**FECHADA em {}**".format(f.fechada_em),
               "em_curso": "em curso", "pendente": "pendente"}[f.estado]
        A("| {} | {} | `{}` | {} |".format(
            f.numero, f.nome, "`, `".join(f.scripts), est))
    A("")
    for f in man.FASES:
        A("### Fase {} — {}".format(f.numero, f.nome))
        A("")
        A(f.objetivo)
        A("")
        A("**Entrega:** " + "; ".join(f.entrega) + ".")
        A("")
        if f.travas:
            A("**Travas:** " + "; ".join("`{}`".format(t) for t in f.travas) + ".")
            A("")
        A("**Encerramento:** " + f.criterio)
        A("")
        if f.estado == "fechada":
            A("> **FASE {} FECHADA EM {}.** Corpus congelado em".format(
                f.numero, f.fechada_em))
            A("> `archive/CONGELAMENTO_FASE1_20260903.json` — 142 artefatos, 1,67 GB,")
            A("> com SHA-256 e tamanho de cada um, hash do `config.yaml`, hash do")
            A("> `MANIFESTO_SCRIPTS.md` e `run_id` da execução final de cada script.")
            A("> Script de fase posterior NÃO pode alterar o corpus congelado.")
            A("")
    A("---")
    A("")

    A("## Regras de numeração")
    A("")
    A("**R1 — Todo script começa com o número da sua ordem de execução.**")
    A("")
    A("**R2 — Todo material de saída leva o número do script que o criou.**")
    A("")
    A("```")
    A("03_painel_semanal_amplo.parquet      criado pelo script 03")
    A("13_metricas_oos.parquet              criado pelo script 13")
    A("17d_RM_ganho_incremental.csv         criado pelo script 17d_RM")
    A("```")
    A("")
    A("Exceção única:")
    A("")
    A("*Fixtures* de projeto — `config/config.yaml`, `README.md`, `.gitignore`,")
    A("`.gitkeep` — são insumos de configuração, não material de saída.")
    A("Não há outra exceção: os JSONs por fundo da camada bruta também levam o")
    A("prefixo — `data/raw/okanebox/HGLG11/01_cotacoes.json`.")
    A("")
    A("**R3 — Números inteiros e sequenciais. Letra apenas para inserção posterior.**")
    A("")
    A("A letra marca um retorno: registra que aquele passo não existia no desenho")
    A("original. Ela se prende ao inteiro **anterior** e avança em ordem alfabética:")
    A("")
    A("```")
    A("01a = primeiro script inserido depois do 01")
    A("05c = terceiro script inserido depois do 05")
    A("```")
    A("")
    A("**Família RM — camada científica.** Os sete scripts de Resultados são")
    A("inserções depois do 17 e seguem R3 como qualquer inserção, com o marcador")
    A("`RM` anexado: `17a_RM_resultados_formacao_amostra.py`, saídas `17a_RM_*.csv`.")
    A("")
    A("O `17` cumpre R1 sem ambiguidade — roda depois do 17. A letra cumpre R3 —")
    A("marca passo que não existia no desenho 00–23. O `RM` mantém a separação")
    A("exigida pela Arquitetura de Resultados.")
    A("")
    A("| Manifesto | Arquitetura de Resultados | Subseção |")
    A("|---|---|---|")
    A("| `17a_RM` | RM01 | 4.1 Formação do painel e da amostra |")
    A("| `17b_RM` | RM02 | 4.2 Caracterização do painel |")
    A("| `17c_RM` | RM03 | 4.3 Desempenho preditivo OOS |")
    A("| `17d_RM` | RM04 | 4.4 Contribuição incremental dos blocos |")
    A("| `17e_RM` | RM05 | 4.5 Explicabilidade |")
    A("| `17f_RM` | RM06 | 4.6 Estabilidade e inferência |")
    A("| `17g_RM` | RM07 | 4.7 Sensibilidades e síntese |")
    A("")
    if inseridos:
        A("**Inserções registradas até agora:**")
        A("")
        A("| Número | Script | Por que foi inserido |")
        A("|---|---|---|")
        for s in inseridos:
            A("| `{}` | `{}` | {} |".format(s.numero, s.arquivo, s.nota or "—"))
        A("")

    A("## Ordem de execução")
    A("")
    A("```")
    A(" → ".join(s.numero for s in man.SCRIPTS))
    A("```")
    A("")

    for etapa, titulo in man.ETAPAS.items():
        do_grupo = [s for s in man.SCRIPTS if s.etapa == etapa]
        if not do_grupo:
            continue
        A("## {}".format(titulo))
        A("")
        for s in do_grupo:
            marca = "✅" if s.status == "pronto" else "⬜"
            amb = " · Colab" if s.ambiente == "colab" else ""
            A("### {} `{}` — {}{}".format(marca, s.arquivo, s.titulo, amb))
            A("")
            A("**Entradas**")
            A("")
            for e in s.entradas:
                A("- `{}`".format(e))
            A("")
            A("**Saídas**")
            A("")
            for o in s.saidas:
                A("- `{}`".format(o))
            A("")
            A("**Consumidores:** {}".format(
                ", ".join("`{}`".format(c) for c in s.consumidores)))
            A("")
            if s.nota:
                A("> {}".format(s.nota))
                A("")

    A("## Validação da nomenclatura em disco")
    A("")
    if not achados:
        A("Nenhuma divergência: todos os scripts e artefatos em disco obedecem R1, R2 e R3.")
    else:
        A("**{} divergências** entre o manifesto e os arquivos em disco.".format(len(achados)))
        A("")
        A("| Regra | Alvo | Problema |")
        A("|---|---|---|")
        for a in achados:
            A("| {} | `{}` | {} |".format(a["regra"], a["alvo"], a["problema"]))
    A("")

    destino = raiz / "MANIFESTO_SCRIPTS.md"
    destino.write_text("\n".join(L), encoding="utf-8")
    return destino



# ------------------------------------------------------------ main

def main() -> None:
    p = argparse.ArgumentParser(
        description="Cria a estrutura do projeto e gera/valida o manifesto dos scripts.")
    p.add_argument("--raiz", default=str(RAIZ))
    p.add_argument("--force", action="store_true",
                   help="Regrava config.yaml, .gitignore e README. Não toca em dados.")
    p.add_argument("--dropbox-ignore", action="store_true",
                   help="Marca data/raw, data/interim, models e logs como ignorados "
                        "pelo Dropbox. ATENÇÃO: diretório ignorado deixa de ter backup.")
    p.add_argument("--somente-verificar", action="store_true",
                   help="Não escreve nada: confere estrutura e nomenclatura e sai.")
    args = p.parse_args()

    raiz = Path(args.raiz)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    # ---------------------------------------------------- somente verificar
    if args.somente_verificar:
        problemas = verificar(raiz)
        achados = validar_scripts(raiz) + validar_saidas(raiz) + validar_raw(raiz)
        for x in problemas:
            print("  estrutura: " + x)
        for a in achados:
            print("  [{}] {} — {}".format(a["regra"], a["alvo"], a["problema"]))
        if problemas or achados:
            raise SystemExit(1)
        print("Estrutura completa e íntegra. Nomenclatura conforme R1, R2 e R3.")
        return

    # ---------------------------------------------------- estágio 1: estrutura
    print("Raiz: {}\n".format(raiz))
    print("[1/2] Estrutura")
    contagem = criar_diretorios(raiz)

    arquivos = {
        "config/config.yaml": CONFIG_YAML,
        ".gitignore": GITIGNORE,
        "README.md": README,
    }
    estados = {}
    for rel, conteudo in arquivos.items():
        estados[rel] = criar_arquivo(raiz / rel, conteudo, args.force)
        print("  {:<9} {}".format(estados[rel], rel))

    # A credencial nunca deve ficar legível para outros usuários.
    cred = raiz / "config" / "credenciais.json"
    if cred.exists():
        cred.chmod(0o600)

    ignorados = aplicar_dropbox_ignore(raiz) if args.dropbox_ignore else []
    if ignorados:
        print("  Dropbox ignore aplicado em: {}".format(", ".join(ignorados)))

    problemas = verificar(raiz)

    # ---------------------------------------------------- estágio 2: manifesto
    # Depois da estrutura, porque a validação de nomenclatura precisa dos
    # diretórios de saída já existentes para varrer.
    print("\n[2/2] Manifesto")
    achados = validar_scripts(raiz) + validar_saidas(raiz) + validar_raw(raiz)
    md = gerar_markdown(raiz, achados, run_id)
    print("  gravado   {}".format(md.name))

    rel_csv = raiz / "outputs" / "reports" / "00_validacao_nomenclatura.csv"
    rel_csv.parent.mkdir(parents=True, exist_ok=True)
    with open(rel_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["regra", "severidade", "alvo", "problema"])
        w.writeheader()
        for a in achados:
            w.writerow(a)
    print("  gravado   {}".format(rel_csv.relative_to(raiz)))

    # ---------------------------------------------------- manifesto de execução
    manifesto = {
        "script": "00_criar_estrutura_e_manifesto.py",
        "run_id": run_id,
        "python": sys.version.split()[0],
        "raiz": str(raiz),
        "estrutura": {
            "diretorios_esperados": len(DIRETORIOS),
            "criados": contagem["criados"],
            "ja_existentes": contagem["existentes"],
            "gitkeep_criados": contagem["gitkeep"],
            "arquivos": estados,
            "sha256": {rel: hash_arquivo(raiz / rel) for rel in arquivos},
            "dropbox_ignore": ignorados,
            "problemas": problemas,
            "integra": not problemas,
        },
        "manifesto_scripts": {
            "n_scripts": len(man.SCRIPTS),
            "n_prontos": sum(1 for s in man.SCRIPTS if s.status == "pronto"),
            "n_parciais": sum(1 for s in man.SCRIPTS if s.status == "parcial"),
            "n_divergencias": len(achados),
            "divergencias": achados,
        },
        "saidas": [str(md.relative_to(raiz)), str(rel_csv.relative_to(raiz))],
    }
    destino = raiz / "logs" / "manifests" / \
        "00_criar_estrutura_e_manifesto__{}.json".format(run_id)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2),
                       encoding="utf-8")

    # ---------------------------------------------------- resumo
    print("\n" + "=" * 58)
    print("Diretórios: {} esperados · {} criados · {} já existentes".format(
        len(DIRETORIOS), contagem["criados"], contagem["existentes"]))
    print("Scripts declarados: {} ({} prontos, {} parciais)".format(
        len(man.SCRIPTS),
        sum(1 for s in man.SCRIPTS if s.status == "pronto"),
        sum(1 for s in man.SCRIPTS if s.status == "parcial")))
    if problemas:
        print("PROBLEMAS DE ESTRUTURA:")
        for x in problemas:
            print("  - " + x)
    if achados:
        print("DIVERGÊNCIAS DE NOMENCLATURA: {}".format(len(achados)))
        for a in achados:
            print("  [{}] {} — {}".format(a["regra"], a["alvo"], a["problema"]))
    if not problemas and not achados:
        print("Estrutura íntegra e nomenclatura conforme R1, R2 e R3.")
    print("manifesto de execução: {}".format(destino.name))
    if not ignorados:
        print("\nNota: data/raw, data/interim, models e logs continuam sincronizando")
        print("no Dropbox. Use --dropbox-ignore para excluí-los da sincronia")
        print("(ganha velocidade, perde backup).")


if __name__ == "__main__":
    main()
