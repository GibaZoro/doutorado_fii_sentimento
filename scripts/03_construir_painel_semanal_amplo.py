#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
03_construir_painel_semanal_amplo.py — Painel semanal amplo W-FRI.

CONTRATO (ver MANIFESTO_SCRIPTS.md, gerado de src/glaciano/manifesto.py)

  Entradas
    data/interim/csv/02_*.csv
    outputs/reports/02_*.csv
    data/interim/02c_proventos_reconciliados.csv
    outputs/reports/02c_exclusoes_proventos.csv
    data/raw/cvm/02a_cvm_inf_mensal_<ano>.zip
    config/config.yaml

  Saídas
    data/processed/03_painel_semanal_amplo.parquet
    data/processed/03_registro_preenchimento.parquet
    data/processed/03_linhagem_variaveis.csv
    data/processed/03_proventos_proveniencia.parquet
    outputs/reports/03_exclusoes_observacoes.csv
    outputs/reports/03_disponibilidade_dai.csv
    outputs/reports/03_cotacoes_duplicatas_identicas.csv
    outputs/reports/03_semana_final_incompleta.csv
    logs/manifests/03_construir_painel_semanal_amplo__<run_id>.json

  Consumidores: 04, 05, 07, 08, RM01, RM02

FRONTEIRA DE IDIOMA. Entra código mnemônico, sai chave científica (FII, week).
As colunas das variáveis brutas CONSERVAM o mnemônico: renomear as 85 para nomes
científicos em inglês exigiria inventar 85 nomes que nenhum documento do projeto
define, e quebraria a ligação com o dicionário, que é a fonte única dos nomes. O
que traduz é `03_linhagem_variaveis.csv`. Chaves, marcações e agregados derivados
usam os nomes que o contrato fixa.

PRIMEIRO SCRIPT QUE EXIGE O VENV. Os scripts 00 a 02c rodam com stdlib pura, de
propósito; daqui em diante valem as versões de env/requirements.txt.

NÃO EXECUTAR NO MAC — ver NAO_EXECUTAR_PIPELINE_AQUI.txt. O ambiente operacional
é avell1:/mnt/Ave458-35GB/Projeto_Glaciano.
"""
from __future__ import annotations

import argparse
import hashlib
import zipfile
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import numpy as np                                          # noqa: E402
import pandas as pd                                         # noqa: E402

from glaciano import config as cfgmod                       # noqa: E402
from glaciano import dicionario as dic                      # noqa: E402

INTERIM = RAIZ / "data" / "interim"
PROCESSED = RAIZ / "data" / "processed"
REPORTS = RAIZ / "outputs" / "reports"

# Blocos com uma linha por (FII, DTREF): entram no painel por junção direta.
BLOCOS_SIMPLES = ["demonstrativos"]
# Blocos com N linhas por (FII, DTREF): exigem agregação declarada.
BLOCOS_ANINHADOS = ["ativos", "imoveis"]
# Peso da média ponderada de cada bloco aninhado, quando a variável é percentual.
PESO_PONDERACAO = {"imoveis": "IAREA", "ativos": "AVALO"}

# Semântica de cada marcação do bloco P, declarada na linhagem em vez de
# inferida do nome da coluna. As três dimensões são independentes: um evento
# pode estar identificado e mesmo assim não compor o retorno total, e não compor
# o retorno total não é o mesmo que tornar a janela incerta.
#
#   provento confirmado da cota  → entra no valor · não contamina
#   NAO_RESOLVIDO                → não entra      · contamina
#   AMBIGUO final                → não entra      · contamina
#   recibo de subscrição         → não entra      · não contamina, fica p/ auditoria
SEMANTICA_EVENTO: Dict[str, Tuple[str, int, int]] = {
    "provento_validado_semana":            ("provento_cota", 1, 0),
    "n_proventos_validados_semana":        ("provento_cota", 1, 0),
    "tem_provento_nao_resolvido_semana":   ("nao_resolvido", 0, 1),
    "n_proventos_nao_resolvidos_semana":   ("nao_resolvido", 0, 1),
    "tem_provento_ambiguo_semana":         ("ambiguo", 0, 1),
    "n_proventos_ambiguos_semana":         ("ambiguo", 0, 1),
    "tem_evento_recibo_subscricao_semana": ("recibo_subscricao", 0, 0),
    "n_eventos_recibo_subscricao_semana":  ("recibo_subscricao", 0, 0),
}

# Tipo das colunas derivadas. Sem isto toda derivada seria `marcacao`, e uma
# soma monetária tipada como marcação some das descritivas da RM02, da auditoria
# de extremos do 04 e do roteamento do 07 — foi o que aconteceu com
# provento_validado_semana até 2026-09-03.
TIPO_DERIVADO: Dict[str, str] = {
    "negociou_semana": "marcacao", "preco_stale": "marcacao",
    "n_pregoes_semana": "inteiro", "idade_preco_semanas": "real",
    "provento_validado_semana": "monetario",
    "ativos_n_linhas": "inteiro", "imoveis_n_linhas": "inteiro",
}


# ELEGIBILIDADE PREDITIVA, declarada e nunca inferida do tipo. Ser quantitativa
# não torna uma coluna elegível: as contagens por status de reconciliação e os
# marcadores de idade descrevem o PROCESSO de construção e validação da base, não
# o estado econômico disponível ao investidor. Deixá-las entrar faria o modelo
# aprender características do procedimento de reconciliação.
#
# idade_preco_semanas e n_pregoes_semana saem do conjunto preditivo principal: o
# bloco C já traz quantidade e volume negociados, e mantê-los também como feature
# misturaria informação econômica com a própria mecânica que forma o universo U0.
# Se um dia quisermos testar liquidez operacional como informação preditiva, que
# seja em sensibilidade identificada, não no baseline.
ELEGIBILIDADE_DERIVADA: Dict[str, Tuple[int, str]] = {
    "provento_validado_semana":            (1, "economic_information"),
    "n_proventos_validados_semana":        (1, "economic_information"),
    "ativos_n_linhas":                     (1, "economic_information"),
    "imoveis_n_linhas":                    (1, "economic_information"),
    "idade_preco_semanas":                 (0, "audit_quality"),
    "n_pregoes_semana":                    (0, "audit_quality"),
    "negociou_semana":                     (0, "audit_quality"),
    "preco_stale":                         (0, "audit_quality"),
}


# ELEGIBILIDADE DE WINSORIZACAO, declarada e nunca inferida do nome. Contagem
# discreta de evento raro nao pode ser winsorizada por quantil: a contagem
# semanal de proventos e zero em mais de 99,9% das observacoes, entao
# q0.001 == q0.999 == 0 e o clip zera a coluna inteira, destruindo justamente o
# sinal raro que ela carrega. O valor monetario continuo (provento_validado_semana)
# permanece elegivel.
WINSORIZACAO_NAO_ELEGIVEL: Dict[str, str] = {
    "n_proventos_validados_semana": "DISCRETE_EVENT_COUNT",
}


def winsorizavel(col: str, tipo: str) -> Tuple[int, str]:
    """(winsorization_eligible, winsorization_reason)."""
    if col in WINSORIZACAO_NAO_ELEGIVEL:
        return 0, WINSORIZACAO_NAO_ELEGIVEL[col]
    if tipo not in ("monetario", "inteiro", "real", "percentual"):
        return 0, "NAO_CONTINUA"
    return 1, ""


def elegibilidade(col: str, bloco: str, tipo: str) -> Tuple[int, str]:
    """(predictive_eligible, feature_role) — explícito para toda variável."""
    if col in ELEGIBILIDADE_DERIVADA:
        return ELEGIBILIDADE_DERIVADA[col]
    if col.startswith("preenchido_ffill_"):
        return 0, "audit_quality"
    if col.endswith("_data_disponibilidade") or col.endswith("_availability_status"):
        return 0, "audit_quality"
    # Toda contagem ou marcação por status de reconciliação do 02c é auditoria.
    if col.startswith(("tem_provento_", "tem_evento_", "n_proventos_", "n_eventos_")):
        return 0, "audit_reconciliation"
    if tipo in ("monetario", "inteiro", "real", "percentual"):
        return 1, "economic_information"
    return 0, "identificacao"


def tipo_derivado(col: str) -> str:
    if col in TIPO_DERIVADO:
        return TIPO_DERIVADO[col]
    if col.startswith("n_") and col.endswith("_semana"):
        return "inteiro"
    if col.startswith("tem_") or col.startswith("preenchido_ffill_"):
        return "marcacao"
    if col.endswith("_data_disponibilidade"):
        return "data"
    if col.endswith("_availability_status"):
        return "texto"
    return "marcacao"


# Limites representáveis em datetime64[ns] (1677-09-21 a 2262-04-11), com folga
# para o arredondamento até a sexta-feira. Literais em vez de
# pd.Timestamp.min/max porque normalizar os próprios extremos já estoura.
_LIM_MIN = pd.Timestamp("1678-01-01")
_LIM_MAX = pd.Timestamp("2261-01-01")


# --------------------------------------------------------------------- apoio

def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as fh:
        for bloco in iter(lambda: fh.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def semana_wfri(datas: pd.Series) -> pd.Series:
    """
    Mapeia cada data para a sexta-feira que fecha a sua semana.

    `to_period('W-FRI')` define semanas que TERMINAM na sexta; `end_time`
    normalizado é a chave `week` do painel — datetime64[ns], sem fuso, como o
    DESENHO_ESTRUTURA §6 exige.
    """
    # Data fora do alcance do datetime64[ns] vira NaT em vez de estourar. A
    # camada bruta traz sentinelas: dois proventos com data com 9999-12-31,
    # preservados verbatim pelo 01 porque data/raw/ é imutável. Elas ficam fora
    # da janela analítica de qualquer modo, e são anotadas no livro de exclusões
    # — o que não pode acontecer é a construção do painel morrer por causa
    # delas, nem a sentinela virar uma semana plausível.
    seguras = datas.where(datas.between(_LIM_MIN, _LIM_MAX))
    semana = seguras.dt.to_period("W-FRI").dt.end_time.dt.normalize()
    # datetime64[ns] explícito: o pandas 3 passou a devolver [us] e o
    # DESENHO_ESTRUTURA §6 fixa [ns] como a chave do painel. Deixar variar com a
    # versão da biblioteca faria a chave mudar de tipo entre execuções.
    return semana.astype("datetime64[ns]")


def tipos_do_bloco(bloco: str) -> Dict[str, Tuple[str, str, str, str]]:
    return dict(dic.CAMPOS[bloco])


def numerica(serie: pd.Series) -> pd.Series:
    return pd.to_numeric(serie, errors="coerce")


# ---------------------------------------------------------------- [1] leitura

def ler_bloco(nome: str, coluna_data: str) -> pd.DataFrame:
    caminho = INTERIM / "csv" / "02_{}.csv".format(nome)
    df = pd.read_csv(caminho, dtype=str, keep_default_na=False, na_values=[""])
    df[coluna_data] = pd.to_datetime(df[coluna_data], errors="coerce")
    return df


def recortar_janela(df: pd.DataFrame, coluna_data: str, bloco: str,
                    inicio: pd.Timestamp, fim: pd.Timestamp,
                    exclusoes: List[Dict[str, Any]]) -> pd.DataFrame:
    """
    Aplica a janela analítica e ANOTA o que ficou de fora.

    Regra estrutural 9: nada é descartado em silêncio. A janela é parâmetro do
    03 e reversível sem recoletar — mas a linha que ela remove precisa constar
    do livro de exclusões, ou vira diferença de contagem sem causa no artigo.
    """
    dentro = df[coluna_data].between(inicio, fim)
    fora = df.loc[~dentro & df[coluna_data].notna()]
    if len(fora):
        g = (fora.assign(week=semana_wfri(fora[coluna_data]))
                 .groupby(["FII", "week"], observed=True).size()
                 .reset_index(name="n_linhas"))
        for r in g.itertuples(index=False):
            exclusoes.append({
                "FII": r.FII, "week": r.week, "stage": "03_janela_analitica",
                "rule": "FORA_DA_JANELA_ANALITICA",
                "reason": "{}: data fora de [{:%Y-%m-%d}, {:%Y-%m-%d}] ({} linhas)"
                          .format(bloco, inicio, fim, r.n_linhas)})
    sem_data = int(df[coluna_data].isna().sum())
    return df.loc[dentro].copy(), sem_data


# ----------------------------------------------- integridade da semana final

COLUNAS_SEMANA_PARCIAL = [
    "FII", "bloco", "data_origem", "week_wfri", "indice_origem_csv",
    "status", "usar_no_painel", "valor", "motivo",
]


def auditar_semana_final_incompleta(
        df: pd.DataFrame, bloco: str, coluna_data: str,
        fim_completo: pd.Timestamp, fim_configurado: pd.Timestamp
        ) -> pd.DataFrame:
    """Registra cada linha na fração final sem fechamento W-FRI completo.

    Apenas auditoria: não altera o df de entrada, os CSVs do 02 nem o 02c.
    A exclusão propriamente dita ocorre em `recortar_janela` ou
    `proventos_semanais` ao receberem `fim_completo` como limite efetivo.
    """
    if fim_completo >= fim_configurado:
        return pd.DataFrame(columns=COLUNAS_SEMANA_PARCIAL)
    sel = df.loc[df[coluna_data].gt(fim_completo)
                 & df[coluna_data].le(fim_configurado)]
    if sel.empty:
        return pd.DataFrame(columns=COLUNAS_SEMANA_PARCIAL)
    semanas_finais = semana_wfri(sel[coluna_data])
    registros = []
    for (indice, r), week in zip(sel.iterrows(), semanas_finais):
        registros.append({
            "FII": r["FII"], "bloco": bloco,
            "data_origem": r[coluna_data].strftime("%Y-%m-%d"),
            "week_wfri": week.strftime("%Y-%m-%d"),
            "indice_origem_csv": int(indice) + 2,
            "status": r.get("status", ""),
            "usar_no_painel": r.get("usar_no_painel", ""),
            "valor": r.get("VALOR", ""),
            "motivo": "SEMANA_FINAL_INCOMPLETA_WFRI",
        })
    return pd.DataFrame(registros, columns=COLUNAS_SEMANA_PARCIAL)


# ------------------------------------------------------- deduplicação de integridade

def deduplicar_cotacoes_identicas(cot: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Resolve SOMENTE repetições integrais, sem alterar a camada bruta do 02.

    Uma chave (FII, CDATA) com valores divergentes bloqueia a execução em vez
    de decidir arbitrariamente qual preço, quantidade ou volume seria válido.
    A auditoria preserva a identidade de cada chave e o número de linhas
    duplicadas removidas para a construção do painel semanal.
    """
    chave = ["FII", "CDATA"]
    cols = list(cot.columns)
    repetidas = cot.loc[cot.duplicated(chave, keep=False)]
    registros = []
    for (fii, data), grupo in repetidas.groupby(chave, sort=True, dropna=False):
        if len(grupo.drop_duplicates(subset=cols)) != 1:
            raise ValueError(
                "Cotações divergentes na mesma chave FII × CDATA: "
                "{} em {} ({} registros). Verificar a fonte antes de agregar.".format(
                    fii, data, len(grupo)))
        exemplo = grupo.iloc[0]
        # Hash da linha padronizada torna o tratamento auditável entre versões.
        serializado = json.dumps(
            {c: (None if pd.isna(exemplo[c]) else str(exemplo[c])) for c in cols},
            ensure_ascii=False, sort_keys=True)
        registros.append({
            "FII": fii,
            "CDATA": str(data.date() if hasattr(data, "date") else data),
            "n_ocorrencias": len(grupo),
            "n_removidas": len(grupo) - 1,
            "registros_identicos": True,
            "sha256_linha_normalizada": hashlib.sha256(serializado.encode("utf-8")).hexdigest(),
        })
    auditoria = pd.DataFrame(registros, columns=[
        "FII", "CDATA", "n_ocorrencias", "n_removidas",
        "registros_identicos", "sha256_linha_normalizada"])
    # Após detectar divergências, conservar a primeira ocorrência integral,
    # respeitando a ordem da coleta; nunca somar cotações duplicadas.
    sem_repeticao = cot.drop_duplicates(subset=chave, keep="first").copy()
    return sem_repeticao, auditoria


# ------------------------------------------------------- [2] bloco C semanal

def agregar_cotacoes(cot: pd.DataFrame, stale_max: int) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Diário → semanal, com marcação de negociação, stale fill e idade do preço.

    `negociou_semana` não é dedutível de preço nulo depois: uma semana sem
    pregão e uma semana com pregão e preço ausente ficariam idênticas. A
    marcação nasce aqui ou não nasce nunca — DESENHO §5.
    """
    for c in ["CPABE", "CPMAX", "CPMIN", "CPMED", "CPULT", "CQTOT", "CVTOT"]:
        cot[c] = numerica(cot[c])
    cot["week"] = semana_wfri(cot["CDATA"])
    cot["_pm_x_q"] = cot["CPMED"] * cot["CQTOT"]

    g = cot.groupby(["FII", "week"], observed=True)
    sem = g.agg(
        CPABE=("CPABE", "first"), CPMAX=("CPMAX", "max"), CPMIN=("CPMIN", "min"),
        CPULT=("CPULT", "last"), CQTOT=("CQTOT", "sum"), CVTOT=("CVTOT", "sum"),
        _pm_x_q=("_pm_x_q", "sum"), n_pregoes_semana=("CDATA", "count"),
        _ultima_data=("CDATA", "max"),
    ).reset_index()

    # Preço médio semanal ponderado por quantidade negociada, como o dicionário
    # declara para CPMED. Semana sem quantidade cai para a média simples do
    # fechamento: ponderar por zero não é média, é divisão por zero disfarçada.
    sem["CPMED"] = np.where(sem["CQTOT"] > 0, sem["_pm_x_q"] / sem["CQTOT"], np.nan)
    sem["CPMED"] = sem["CPMED"].fillna(sem["CPULT"])
    sem["negociou_semana"] = (sem["CQTOT"].fillna(0) > 0).astype("int8")
    return sem.drop(columns=["_pm_x_q"]), cot


def espinha_do_painel(primeira: pd.Series, semanas: pd.DatetimeIndex) -> pd.DataFrame:
    """
    Uma linha por (FII, week) da primeira semana COM QUALQUER DADO até o fim da
    janela.

    A primeira semana vem da união dos blocos, não só das cotações. Há 80 fundos
    com demonstrativos e sem histórico de preço: fazer a espinha nascer no
    primeiro pregão os deixaria fora do painel sem uma linha sequer — exclusão
    silenciosa de fundo, que a regra estrutural 9 proíbe e que apareceria na
    RM01 como diferença de contagem sem causa. Eles entram com
    negociou_semana=0 e preço ausente; excluir por falta de liquidez é decisão
    do 05, com regra congelada, e não efeito colateral da construção.

    O painel é AMPLO de propósito: fundo que parou de negociar também continua
    presente, com o preço envelhecendo.
    """
    linhas = []
    for fii, ini in primeira.items():
        ws = semanas[semanas >= ini]
        if len(ws):
            linhas.append(pd.DataFrame({"FII": fii, "week": ws}))
    return pd.concat(linhas, ignore_index=True)


def aplicar_stale_fill(painel: pd.DataFrame, stale_max: int) -> pd.DataFrame:
    """
    Preenche o preço por no máximo `painel.stale_fill_max_semanas` semanas.

    Além do limite o preço fica ausente — mas `idade_preco_semanas` continua
    contando, porque é dela que o 05 precisa para a regra do universo mínimo.
    """
    painel = painel.sort_values(["FII", "week"])
    g = painel.groupby("FII", observed=True)

    observada = painel["week"].where(painel["n_pregoes_semana"].fillna(0) > 0)
    painel["_ultima_obs"] = observada.groupby(painel["FII"], observed=True).ffill()
    idade = (painel["week"] - painel["_ultima_obs"]).dt.days / 7.0
    painel["idade_preco_semanas"] = idade.astype("Float64")

    for c in ["CPABE", "CPMAX", "CPMIN", "CPMED", "CPULT"]:
        cheio = g[c].ffill()
        painel[c] = cheio.where(painel["idade_preco_semanas"] <= stale_max)
    painel["preco_stale"] = ((painel["idade_preco_semanas"] > 0) &
                             (painel["idade_preco_semanas"] <= stale_max)
                             ).fillna(False).astype("int8")
    painel["negociou_semana"] = painel["negociou_semana"].fillna(0).astype("int8")
    painel["n_pregoes_semana"] = painel["n_pregoes_semana"].fillna(0).astype("int32")
    # CQTOT e CVTOT são zero de verdade na semana sem negócio: zero negociado é
    # fato econômico, não ausência. Já o preço ausente continua ausente — a
    # distinção é a regra estrutural 12.
    for c in ["CQTOT", "CVTOT"]:
        painel[c] = painel[c].fillna(0.0)
    return painel.drop(columns=["_ultima_obs", "_ultima_data"])


# --------------------------------------------- [3] blocos D, A, I por semana

def agregar_aninhado(df: pd.DataFrame, bloco: str) -> pd.DataFrame:
    """
    N linhas por (FII, DTREF) → uma linha, por REGRA DE TIPO, não por variável.

    A regra é do tipo declarado no dicionário, e não uma escolha caso a caso:
      monetario, inteiro  → soma
      percentual          → média simples E média ponderada, as duas
      real                → média simples
      texto, data         → não entram no painel; ficam na camada bruta

    As duas médias do percentual existem porque escolher entre vacância simples e
    vacância ponderada por área é decisão científica com efeito no número, e não
    está congelada em lugar nenhum. Guardar as duas custa uma coluna e mantém a
    escolha viva para o 07 sem reprocessar o painel; escolher uma calado seria
    fixar a decisão dentro do código, que é o que o projeto proíbe.
    """
    campos = tipos_do_bloco(bloco)
    peso_col = PESO_PONDERACAO[bloco]
    for c, (_, tipo, _, _) in campos.items():
        if c in df.columns and tipo in ("monetario", "inteiro", "real", "percentual"):
            df[c] = numerica(df[c])
    if peso_col in df.columns:
        df[peso_col] = numerica(df[peso_col])

    g = df.groupby(["FII", "DTREF"], observed=True)
    saida = g.size().reset_index(name="{}_n_linhas".format(bloco))

    for c, (_, tipo, _, _) in campos.items():
        if c not in df.columns:
            continue
        if tipo in ("monetario", "inteiro"):
            saida[c] = g[c].sum(min_count=1).values
        elif tipo == "real":
            saida[c] = g[c].mean().values
        elif tipo == "percentual":
            saida["{}_media_simples".format(c)] = g[c].mean().values
            prod = df[c] * df[peso_col]
            num = prod.groupby([df["FII"], df["DTREF"]], observed=True).sum(min_count=1)
            den = df[peso_col].groupby([df["FII"], df["DTREF"]], observed=True).sum(min_count=1)
            pond = (num / den.replace(0, np.nan)).reset_index(drop=True)
            saida["{}_media_pond".format(c)] = pond.values
    return saida


def juntar_com_ffill(painel: pd.DataFrame, fonte: pd.DataFrame, bloco: str,
                     registro: List[pd.DataFrame],
                     disp: pd.DataFrame) -> pd.DataFrame:
    """
    Leva o bloco de baixa frequência para a grade semanal e propaga para a
    frente, MARCANDO cada semana preenchida e a defasagem em relação à origem.

    Sem cap de semanas: nenhum documento do projeto congela um. Registrar a
    defasagem deixa o 04 e o 05 decidirem com número na mão, o que é melhor que
    um cap escolhido aqui, que seria decisão metodológica dentro do código.
    """
    fonte = fonte.copy()
    fonte["week"] = semana_wfri(fonte["DTREF"])
    # Mais de um DTREF na mesma semana: fica o mais recente, e o descarte é
    # anotado pelo chamador via 02_duplicatas_versao.csv do próprio 02.
    fonte = (fonte.sort_values(["FII", "week", "DTREF"])
                  .drop_duplicates(["FII", "week"], keep="last"))
    fonte = fonte.rename(columns={"DTREF": "_origem_{}".format(bloco)})

    cols = [c for c in fonte.columns if c not in ("FII", "week")]
    painel = painel.merge(fonte, on=["FII", "week"], how="left")
    painel = painel.sort_values(["FII", "week"])
    g = painel.groupby("FII", observed=True)

    observado = painel["_origem_{}".format(bloco)].notna()
    for c in cols:
        painel[c] = g[c].ffill()
    origem = "_origem_{}".format(bloco)
    defas = (painel["week"] - painel[origem]).dt.days / 7.0
    marca = "preenchido_ffill_{}".format(bloco)
    painel[marca] = (painel[origem].notna() & ~observado).astype("int8")

    reg = pd.DataFrame({
        "FII": painel["FII"], "week": painel["week"], "bloco": bloco,
        "metodo_preenchimento": np.where(
            painel[origem].isna(), "ausente",
            np.where(observado, "observado", "ffill")),
        "data_origem_valor": painel[origem],
        "defasagem_semanas": defas.astype("Float64"),
        "n_variaveis": len([c for c in cols if not c.startswith("_")]),
    })
    registro.append(reg)

    # Disponibilidade da célula: a do DTREF que a preencheu. O valor fica onde
    # está — quem mascara é o 07. Aqui só se declara quando ele passou a existir.
    d = disp[["FII", "DTREF", "week_disponibilidade", "availability_status"]].rename(
        columns={"DTREF": origem,
                 "week_disponibilidade": "{}_data_disponibilidade".format(bloco),
                 "availability_status": "{}_availability_status".format(bloco)})
    painel = painel.merge(d.drop_duplicates(["FII", origem]), on=["FII", origem],
                          how="left")
    painel["{}_availability_status".format(bloco)] = painel[
        "{}_availability_status".format(bloco)].fillna("SEM_DADO")
    return painel.drop(columns=[origem])


# ------------------------------------------- disponibilidade de D, A e I

def semana_disponibilidade(entregas: pd.Series) -> pd.Series:
    """
    Primeira sexta-feira ESTRITAMENTE posterior à data de entrega.

    `Data_Entrega` da CVM tem resolução de dia, não de hora. Entrega ocorrida na
    própria sexta não pode ser presumida conhecida antes do fechamento, então ela
    só passa a valer na sexta seguinte. Elimina a ambiguidade intradiária sem
    inventar horário; se a CVM passar a expor timestamp confiável, a regra pode
    ser refinada.
    """
    sexta = semana_wfri(entregas)
    return sexta.where(sexta > entregas, sexta + pd.Timedelta(days=7))


def disponibilidade_dai(dtrefs: pd.DataFrame) -> pd.DataFrame:
    """
    (FII, DTREF) → quando o informe daquela competência foi efetivamente entregue.

    DTREF é data de REFERÊNCIA e não diz quando o mercado soube. A data real vem
    do informe mensal estruturado da CVM, já baixado pelo 02c. Medido em
    03/09/2026: a defasagem mediana do fim da competência até a entrega é de 15
    dias, mas 24,21% das entregas passam disso e a cauda vai a 1.517 dias — uma
    defasagem fixa de 15 dias entregaria ao modelo, em um quarto dos informes,
    um dado que ainda não existia.

    REAPRESENTAÇÃO: não há vínculo inequívoco entre o valor que a OkaneBox
    devolve e a versão da CVM. Por isso usa-se a entrega da ÚLTIMA versão da
    competência — usar a primeira disponibilizaria retroativamente um valor que
    pode ter vindo da reapresentação posterior. São 9 competências em 31.514.

    SEM ENTREGA DOCUMENTADA não vira estimativa: `data_disponibilidade` fica NaT
    e o valor não é utilizável em semana alguma. O fato de a OkaneBox ter o valor
    não demonstra quando o mercado poderia conhecê-lo. O motivo documental é
    preservado separado, porque as duas causas são distintas.
    """
    partes = []
    for z in sorted((RAIZ / "data" / "raw" / "cvm").glob("*.zip")):
        zf = zipfile.ZipFile(z)
        nome = [x for x in zf.namelist() if "geral" in x][0]
        g = pd.read_csv(zf.open(nome), sep=";", encoding="latin-1", dtype=str,
                        low_memory=False)
        g = g.rename(columns={"CNPJ_Fundo_Classe": "CNPJ", "CNPJ_Fundo": "CNPJ"})
        partes.append(g[[c for c in ("CNPJ", "Data_Referencia", "Versao",
                                     "Data_Entrega", "Codigo_ISIN") if c in g.columns]])
    if not partes:
        raise SystemExit(
            "data/raw/cvm/ vazio: o informe mensal estruturado é obrigatório para "
            "datar D, A e I. Rode o 02c antes.")
    cvm = pd.concat(partes, ignore_index=True)
    cvm["Data_Referencia"] = pd.to_datetime(cvm["Data_Referencia"], errors="coerce")
    cvm["Data_Entrega"] = pd.to_datetime(cvm["Data_Entrega"], errors="coerce")
    cvm["Versao"] = pd.to_numeric(cvm["Versao"], errors="coerce")
    cvm["ISIN"] = cvm["Codigo_ISIN"].astype(str).str.strip()

    # ISIN não serve de chave: 18,5% dos registros da CVM o trazem vazio e 87
    # ISINs aparecem sob mais de um CNPJ. Serve só para descobrir o CNPJ do
    # fundo uma vez; a junção da competência é por CNPJ.
    valido = cvm[(cvm["ISIN"] != "") & (cvm["ISIN"] != "nan")]
    mapa = (valido[["ISIN", "CNPJ"]].drop_duplicates()
            .groupby("ISIN")["CNPJ"].agg(lambda s: s.mode().iat[0]))

    ult = (cvm.sort_values(["Versao", "Data_Entrega"], kind="stable").groupby(["CNPJ", "Data_Referencia"])
              .agg(versao_usada=("Versao", "last"),
                   data_entrega=("Data_Entrega", "last"),
                   n_versoes=("Versao", "count")).reset_index())

    d = dtrefs.copy()
    d["CNPJ"] = d["DISIN"].astype(str).str.strip().map(mapa)
    d = d.merge(ult, left_on=["CNPJ", "DTREF"],
                right_on=["CNPJ", "Data_Referencia"], how="left")
    d["week_disponibilidade"] = semana_disponibilidade(d["data_entrega"])
    d["availability_status"] = np.where(d["data_entrega"].notna(),
                                        "DISPONIVEL", "SEM_ENTREGA_DOCUMENTADA")
    d["availability_motivo"] = np.where(
        d["data_entrega"].notna(), "",
        np.where(d["CNPJ"].isna(), "SEM_IDENTIDADE_CVM",
                 "COMPETENCIA_SEM_INFORME_ESTRUTURADO"))
    d["availability_rule"] = np.where(
        d["data_entrega"].notna(), "cvm_data_entrega_next_week_if_friday",
        "unavailable_without_documented_delivery")
    d["availability_source"] = np.where(d["data_entrega"].notna(),
                                        "cvm_inf_mensal_fii", "")
    return d[["FII", "DTREF", "DISIN", "CNPJ", "versao_usada", "n_versoes",
              "data_entrega", "week_disponibilidade", "availability_status",
              "availability_motivo", "availability_rule", "availability_source"]]


# ------------------------------------------------------------ [4] proventos

def proventos_semanais(inicio, fim, exclusoes: List[Dict[str, Any]]
                       ) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, int]]:
    """
    Proveniência evento a evento e agregação semanal, com a incerteza junto.

    `usar_no_painel` do 02c é a AUTORIDADE sobre o que entra no valor do
    provento; o `status` dirige as marcações de contaminação que o 08 usa para
    anular janelas. Propagar só o validado deixaria o 08 sem como saber que a
    janela está contaminada sem voltar ao 02c, e a regra
    `preservar_nao_imputar_propagar_contaminacao_v1` ficaria sem efeito.
    """
    caminho = INTERIM / "02c_proventos_reconciliados.csv"
    pr = pd.read_csv(caminho, dtype=str, keep_default_na=False, na_values=[""])

    # LIVRO DE EXCLUSÕES DO 02c. A coluna `motivo` do arquivo reconciliado vem
    # vazia justamente nos eventos excluídos; a regra e a razão moram no livro,
    # e é ele que explica os 989 fora do painel — 501 por recibo de subscrição,
    # 353 por ISIN não identificado, 126 por instrumento não elegível, 8 por
    # identidade confirmada com instrumento não elegível e 1 por adjudicação sem
    # discriminador. Sem esta junção, a proveniência carregaria evento excluído
    # sem causa rastreável, e a RM01 reportaria exclusão sem motivo.
    ex = pd.read_csv(REPORTS / "02c_exclusoes_proventos.csv",
                     dtype=str, keep_default_na=False, na_values=[""])
    chave = ["FII", "DATA_COM", "ISIN", "VALOR"]
    ex = ex.drop_duplicates(chave)[chave + ["exclusion_rule", "exclusion_reason"]]
    pr = pr.merge(ex, on=chave, how="left")

    pr["DATA_COM"] = pd.to_datetime(pr["DATA_COM"], errors="coerce")
    pr["VALOR"] = numerica(pr["VALOR"])
    pr["usar_no_painel"] = numerica(pr["usar_no_painel"]).fillna(0).astype("int8")
    pr["em_grupo_ambiguo"] = numerica(pr["em_grupo_ambiguo"]).fillna(0).astype("int8")
    pr["week"] = semana_wfri(pr["DATA_COM"])

    # Evento fora da janela ou sem data com utilizável sai do painel — mas vai
    # anotado. São 5 na coleta de 2026-09-03: três anteriores a 2010 e dois com
    # a sentinela 9999-12-31 vinda da origem. Todos já com usar_no_painel=0, o
    # que não os dispensa do registro: a RM01 reporta 353 NAO_RESOLVIDO no
    # fechamento do 02c e o painel contabiliza 349; sem esta linha, a diferença
    # de 4 aparece no artigo sem causa.
    dentro = pr["DATA_COM"].between(inicio, fim)
    for r in pr.loc[~dentro].itertuples(index=False):
        bruta = getattr(r, "DATA_COM")
        exclusoes.append({
            "FII": r.FII, "week": pd.NaT, "stage": "03_janela_analitica",
            "rule": "PROVENTO_FORA_DA_JANELA_ANALITICA",
            "reason": "data_com={} fora de [{:%Y-%m-%d}, {:%Y-%m-%d}]; status={}, "
                      "usar_no_painel={}".format(
                          "sem data" if pd.isna(bruta) else "{:%Y-%m-%d}".format(bruta),
                          inicio, fim, r.status, r.usar_no_painel)})
    prov = pr.loc[dentro].copy()
    prov["event_id"] = (prov["FII"] + "|" +
                        prov["DATA_COM"].dt.strftime("%Y-%m-%d") + "|" +
                        prov["ISIN"].fillna("SEM_ISIN") + "|" +
                        prov.index.astype(str))

    proveniencia = prov[["FII", "DATA_COM", "week", "event_id", "status",
                         "usar_no_painel", "em_grupo_ambiguo", "VALOR", "ISIN",
                         "isin_tipo", "TIPO_PROVENTO", "motivo",
                         "exclusion_rule", "exclusion_reason"]].rename(columns={
                             "DATA_COM": "data_com", "status": "status_reconciliacao",
                             "VALOR": "valor", "TIPO_PROVENTO": "tipo_provento"})
    # `motivo` vazio num evento excluído é lacuna, não ausência de causa: a razão
    # está no livro. Preenche sem sobrescrever o que o 02c já tenha escrito.
    proveniencia["motivo"] = proveniencia["motivo"].fillna(
        proveniencia["exclusion_reason"])

    # CONTAMINAÇÃO É INCERTEZA RESIDUAL, não histórico de dúvida já resolvida.
    # `_ambiguo` conta SOMENTE o status final AMBIGUO. Marcar também os membros
    # de grupo ambíguo descartados faria o 08 anular janelas válidas: os 501
    # descartados de grupo são recibos de subscrição, excluídos pela regra
    # `provento_de_recibo_de_subscricao` — título distinto da cota negociada —,
    # e não sobras de uma adjudicação incerta. A dúvida do grupo foi resolvida
    # por evidência externa; o que resta é um instrumento que não compõe o
    # provento da cota, o que é fato, não incerteza.
    prov["_nao_resolvido"] = (prov["status"] == "NAO_RESOLVIDO").astype("int8")
    prov["_ambiguo"] = (prov["status"] == "AMBIGUO").astype("int8")
    prov["_recibo"] = (prov["exclusion_rule"] ==
                       "provento_de_recibo_de_subscricao").astype("int8")
    prov["_valor_painel"] = prov["VALOR"].where(prov["usar_no_painel"] == 1)

    g = prov.groupby(["FII", "week"], observed=True)
    sem = g.agg(
        provento_validado_semana=("_valor_painel", "sum"),
        n_proventos_validados_semana=("_valor_painel", "count"),
        n_proventos_nao_resolvidos_semana=("_nao_resolvido", "sum"),
        n_proventos_ambiguos_semana=("_ambiguo", "sum"),
        n_eventos_recibo_subscricao_semana=("_recibo", "sum"),
        n_proventos_semana=("event_id", "count"),
    ).reset_index()

    # Uma coluna por status: mantém recalculável qualquer outra definição de
    # contaminação sem reprocessar os cinco CSVs.
    por_status = (prov.groupby(["FII", "week", "status"], observed=True)
                      .size().unstack("status", fill_value=0))
    por_status.columns = ["n_proventos_{}_semana".format(c.lower())
                          for c in por_status.columns]
    sem = sem.merge(por_status.reset_index(), on=["FII", "week"], how="left")

    sem["tem_provento_nao_resolvido_semana"] = (
        sem["n_proventos_nao_resolvidos_semana"] > 0).astype("int8")
    sem["tem_provento_ambiguo_semana"] = (
        sem["n_proventos_ambiguos_semana"] > 0).astype("int8")
    # Recibo de subscrição NÃO é contaminação: é instrumento identificado e
    # deliberadamente fora do painel. Fica em campo próprio para que o 04 e a
    # RM01 possam caracterizá-lo sem que o 08 o confunda com incerteza.
    sem["tem_evento_recibo_subscricao_semana"] = (
        sem["n_eventos_recibo_subscricao_semana"] > 0).astype("int8")

    fora = pr.loc[~dentro & pr["DATA_COM"].notna()]
    estat = {
        "eventos_total": int(len(pr)),
        "eventos_na_janela": int(len(prov)),
        "eventos_fora_da_janela": int(len(fora)),
        "eventos_sem_data_com": int(pr["DATA_COM"].isna().sum()),
        "usar_no_painel_1": int((prov["usar_no_painel"] == 1).sum()),
        # Dois recortes, explicitamente reconciliados: a RM01 precisa reportar o
        # corpus completo do 02c e a janela analítica do 03, ou as quedas de
        # 353→349 e 12.594→12.593 aparecem como inconsistência em vez de
        # exclusão temporal declarada.
        "status_corpus_total": {k: int(v) for k, v in
                                pr["status"].value_counts().items()},
        "status": {k: int(v) for k, v in prov["status"].value_counts().items()},
        "exclusion_rule_corpus_total": {k: int(v) for k, v in
                                        pr["exclusion_rule"].value_counts().items()},
        "exclusion_rule_janela": {k: int(v) for k, v in
                                  prov["exclusion_rule"].value_counts().items()},
        "excluidos_sem_regra_no_livro": int(
            ((pr["usar_no_painel"] == 0) & pr["exclusion_rule"].isna()).sum()),
    }
    if estat["excluidos_sem_regra_no_livro"]:
        raise SystemExit(
            "{} evento(s) fora do painel sem regra no livro de exclusões do 02c. "
            "Exclusão sem causa rastreável não entra no painel."
            .format(estat["excluidos_sem_regra_no_livro"]))
    return sem, proveniencia, estat


# ------------------------------------------------------------- [5] linhagem

def montar_linhagem(colunas_painel: List[str]) -> pd.DataFrame:
    """
    variavel_cientifica → codigo_mnemonico → bloco_origem, do dicionário.

    A RM02 exige source_block para TODA variável, e o 07_registro_features só
    cobre as derivadas. Esta é a linhagem da camada bruta; é gerada do
    dicionario.py e não escrita à mão, para não poder descrever coluna que o
    painel não tem.
    """
    linhas = []
    for bloco, campos in dic.CAMPOS.items():
        letra = dic.BLOCOS[bloco]["letra"]
        for cod, (orig, tipo, unidade, desc) in campos.items():
            for col, transf, agg, peso in _variantes(cod, bloco, colunas_painel):
                linhas.append({
                    "variavel_cientifica": col, "source_variable": cod,
                    "source_block": letra, "aggregation_method": agg,
                    "weight_variable": peso, "event_type": None,
                    "eligible_for_total_return": None, "contaminates_target": None,
                    "predictive_eligible": elegibilidade(col, letra, tipo)[0],
                    "feature_role": elegibilidade(col, letra, tipo)[1],
                    "winsorization_eligible": winsorizavel(col, tipo)[0],
                    "winsorization_reason": winsorizavel(col, tipo)[1],
                    "codigo_mnemonico": cod,
                    "bloco_origem": letra, "bloco_nome": bloco,
                    "campo_original": orig, "tipo": tipo, "unidade": unidade,
                    "transformacao": transf,
                    "regra_disponibilidade": _disponibilidade(bloco),
                    "descricao": desc})
    for col, bloco, letra, transf, agg, peso in _derivadas(colunas_painel):
        tipo_evento, elegivel, contamina = SEMANTICA_EVENTO.get(col, (None, None, None))
        linhas.append({
            "variavel_cientifica": col, "source_variable": "(derivado)",
            "source_block": letra, "aggregation_method": agg,
            "weight_variable": peso, "event_type": tipo_evento,
            "eligible_for_total_return": elegivel, "contaminates_target": contamina,
            "predictive_eligible": elegibilidade(col, letra, tipo_derivado(col))[0],
            "feature_role": elegibilidade(col, letra, tipo_derivado(col))[1],
            "winsorization_eligible": winsorizavel(col, tipo_derivado(col))[0],
            "winsorization_reason": winsorizavel(col, tipo_derivado(col))[1],
            "codigo_mnemonico": "(derivado)",
            "bloco_origem": letra, "bloco_nome": bloco, "campo_original": "(derivado)",
            "tipo": tipo_derivado(col), "unidade": "", "transformacao": transf,
            "regra_disponibilidade": _disponibilidade(bloco), "descricao": ""})
    df = pd.DataFrame(linhas)
    df = df[df["variavel_cientifica"].isin(colunas_painel)].reset_index(drop=True)

    # Duas colunas com o mesmo source_variable só se distinguem por
    # aggregation_method e weight_variable. Se o par não for único, média
    # simples e ponderada ficam semanticamente indistinguíveis na linhagem — que
    # é exatamente o que guardar as duas deveria evitar.
    dup = df.duplicated(["source_variable", "aggregation_method",
                         "weight_variable"], keep=False)
    ambiguas = df.loc[dup & (df["source_variable"] != "(derivado)")]
    if len(ambiguas):
        raise SystemExit(
            "linhagem ambígua: {} coluna(s) com (source_variable, "
            "aggregation_method, weight_variable) repetido — {}".format(
                len(ambiguas), list(ambiguas["variavel_cientifica"])[:6]))

    # Toda marcação do bloco P declara elegibilidade e contaminação. É essa
    # declaração que o 08 lê para saber o que anula janela; deixá-la implícita
    # devolveria a decisão para a leitura do nome da coluna, que foi exatamente
    # o erro que confundiu recibo de subscrição com evento ambíguo.
    sem_eleg = df.loc[~df["predictive_eligible"].isin([0, 1]), "variavel_cientifica"]
    if len(sem_eleg):
        raise SystemExit(
            "variável sem predictive_eligible declarado: {}. Ausência do campo "
            "nunca é `true`.".format(list(sem_eleg)[:8]))

    marcas = [c for c in SEMANTICA_EVENTO if c in colunas_painel]
    sem_semantica = df.loc[df["variavel_cientifica"].isin(marcas) &
                           df["event_type"].isna(), "variavel_cientifica"]
    if len(sem_semantica):
        raise SystemExit(
            "marcação do bloco P sem semântica declarada na linhagem: {}"
            .format(list(sem_semantica)))
    return df


def _variantes(cod: str, bloco: str, colunas: List[str]):
    """Devolve (coluna, transformação, aggregation_method, weight_variable)."""
    if bloco == "cotacoes":
        mapa = {"CPABE": ("primeiro pregão da semana", "first", None),
                "CPMAX": ("máximo da semana", "max", None),
                "CPMIN": ("mínimo da semana", "min", None),
                "CPULT": ("último pregão da semana", "last", None),
                "CPMED": ("média ponderada por CQTOT na semana",
                          "weighted_mean", "CQTOT"),
                "CQTOT": ("soma na semana", "sum", None),
                "CVTOT": ("soma na semana", "sum", None),
                "CDATA": ("(chave, vira week)", "none", None)}
        if cod not in colunas:
            return []
        t, a, p = mapa.get(cod, ("agregação semanal", "none", None))
        return [(cod, t, a, p)]
    if bloco == "demonstrativos":
        if cod not in colunas:
            return []
        return [(cod, "valor do DTREF vigente, forward fill semanal", "none", None)]

    peso = PESO_PONDERACAO.get(bloco)
    saida = []
    if cod in colunas:
        saida.append((cod, "soma sobre as linhas do DTREF, forward fill semanal",
                      "sum", None))
    if cod + "_media_simples" in colunas:
        saida.append((cod + "_media_simples",
                      "média simples sobre as linhas do DTREF, forward fill semanal",
                      "mean", None))
    if cod + "_media_pond" in colunas:
        saida.append((cod + "_media_pond",
                      "média ponderada por {} sobre as linhas do DTREF, "
                      "forward fill semanal".format(peso),
                      "weighted_mean", peso))
    return saida


def _disponibilidade(bloco: str) -> str:
    if bloco == "cotacoes":
        return "disponível no fechamento da semana"
    if bloco == "proventos":
        return "disponível na data com"
    return "disponível a partir da publicação do demonstrativo (DTREF)"


def _derivadas(colunas: List[str]):
    """Devolve (coluna, bloco, letra, transformação, aggregation_method, peso)."""
    fixas = [
        ("negociou_semana", "cotacoes", "C",
         "1 quando houve quantidade negociada na semana", "flag", None),
        ("n_pregoes_semana", "cotacoes", "C", "contagem de pregões na semana",
         "count", None),
        ("preco_stale", "cotacoes", "C", "1 quando o preço veio de stale fill",
         "flag", None),
        ("idade_preco_semanas", "cotacoes", "C",
         "semanas desde o último pregão observado", "derived", None),
        ("provento_validado_semana", "proventos", "P",
         "soma de VALOR com usar_no_painel=1", "sum", None),
        ("n_proventos_validados_semana", "proventos", "P",
         "contagem com usar_no_painel=1", "count", None),
        ("tem_provento_nao_resolvido_semana", "proventos", "P",
         "1 se há status NAO_RESOLVIDO — incerteza residual, contamina o 08",
         "flag", None),
        ("n_proventos_nao_resolvidos_semana", "proventos", "P",
         "contagem de NAO_RESOLVIDO", "count", None),
        ("tem_provento_ambiguo_semana", "proventos", "P",
         "1 se há status final AMBIGUO — incerteza residual, contamina o 08",
         "flag", None),
        ("n_proventos_ambiguos_semana", "proventos", "P",
         "contagem de status final AMBIGUO", "count", None),
        ("tem_evento_recibo_subscricao_semana", "proventos", "P",
         "1 se há recibo de subscrição excluído — instrumento identificado, "
         "NÃO contamina o 08", "flag", None),
        ("n_eventos_recibo_subscricao_semana", "proventos", "P",
         "contagem de exclusões por provento_de_recibo_de_subscricao",
         "count", None),
        ("n_proventos_semana", "proventos", "P", "contagem de eventos na semana",
         "count", None),
        ("ativos_n_linhas", "ativos", "A", "número de ativos no DTREF vigente",
         "count", None),
        ("imoveis_n_linhas", "imoveis", "I", "número de imóveis no DTREF vigente",
         "count", None),
    ]
    nomes = {x[0] for x in fixas}
    saida = [t for t in fixas if t[0] in colunas]
    for c in colunas:
        if c.startswith("preenchido_ffill_"):
            bloco = c.replace("preenchido_ffill_", "")
            letra = dic.BLOCOS.get(bloco, {}).get("letra", "")
            saida.append((c, bloco, letra,
                          "1 quando a semana veio de forward fill", "flag", None))
        elif c.endswith("_data_disponibilidade"):
            bloco = c.replace("_data_disponibilidade", "")
            letra = dic.BLOCOS.get(bloco, {}).get("letra", "")
            saida.append((c, bloco, letra,
                          "sexta-feira a partir da qual o informe da competência "
                          "estava entregue (CVM)", "derived", None))
        elif c.endswith("_availability_status"):
            bloco = c.replace("_availability_status", "")
            letra = dic.BLOCOS.get(bloco, {}).get("letra", "")
            saida.append((c, bloco, letra,
                          "DISPONIVEL | SEM_ENTREGA_DOCUMENTADA | SEM_DADO",
                          "flag", None))
        elif c.startswith("n_proventos_") and c.endswith("_semana") and c not in nomes:
            saida.append((c, "proventos", "P",
                          "contagem por status de reconciliação do 02c",
                          "count", None))
    return saida


# ------------------------------------------------------------------ execução

def main() -> int:
    ap = argparse.ArgumentParser(description="Constrói o painel semanal amplo W-FRI.")
    ap.add_argument("--raiz", default=str(RAIZ))
    ap.add_argument("--force", action="store_true",
                    help="regrava as saídas mesmo que já existam")
    args = ap.parse_args()

    t0 = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    cfg = cfgmod.carregar(RAIZ / "config" / "config.yaml")

    # Parâmetros DECIDIDOS. `exigir` falha alto se algum estiver nulo: o 03 não
    # inventa janela, frequência nem limite de stale fill.
    inicio = pd.Timestamp(cfgmod.exigir(cfg, "periodo.inicio"))
    fim = pd.Timestamp(cfgmod.exigir(cfg, "periodo.fim"))
    freq = cfgmod.exigir(cfg, "calendario.frequencia")
    stale_max = int(cfgmod.exigir(cfg, "painel.stale_fill_max_semanas"))
    ffill_blocos = cfgmod.exigir(cfg, "painel.forward_fill_blocos")
    if freq != "W-FRI":
        raise SystemExit("calendario.frequencia={!r}; o 03 constrói W-FRI.".format(freq))

    destino = PROCESSED / "03_painel_semanal_amplo.parquet"
    if destino.exists() and not args.force:
        raise SystemExit("{} já existe. Use --force para regravar.".format(destino.name))

    print("Painel semanal amplo · janela {:%Y-%m-%d} a {:%Y-%m-%d} · {}"
          .format(inicio, fim, freq))
    # astype: date_range também nasce em [us] no pandas 3, e a grade é o outro
    # lado da chave — os dois precisam ser [ns] ou o merge compara tipos
    # diferentes por coerção implícita.
    semanas = pd.date_range(inicio, fim, freq="W-FRI").astype("datetime64[ns]")
    if not len(semanas):
        raise SystemExit("Janela não contém uma sexta-feira W-FRI completa.")
    # O fim configurado pode cair no meio da semana: 2026-08-10 (segunda)
    # pertence a W-FRI 2026-08-14, que não está integralmente observada.
    # Recuar somente a fronteira ANALÍTICA para a última sexta-feira completa;
    # o período configurado e todas as linhas excluídas ficam documentados.
    fim_configurado = fim
    fim = semanas[-1]
    print("  semanas na grade: {}".format(len(semanas)))
    print("  fechamento semanal completo: {:%Y-%m-%d} · fim configurado: {:%Y-%m-%d}".
          format(fim, fim_configurado))

    exclusoes: List[Dict[str, Any]] = []
    registro: List[pd.DataFrame] = []
    auditorias_semana_parcial: List[pd.DataFrame] = []

    print("\n[1] Leitura dos cinco blocos")
    cot = ler_bloco("cotacoes", "CDATA")
    auditorias_semana_parcial.append(auditar_semana_final_incompleta(
        cot, "cotacoes", "CDATA", fim, fim_configurado))
    cot, _ = recortar_janela(cot, "CDATA", "cotacoes", inicio, fim, exclusoes)
    cot, auditoria_duplicatas_cotacoes = deduplicar_cotacoes_identicas(cot)
    if len(auditoria_duplicatas_cotacoes):
        for item in auditoria_duplicatas_cotacoes.itertuples(index=False):
            data = pd.Timestamp(item.CDATA)
            exclusoes.append({
                "FII": item.FII, "week": semana_wfri(pd.Series([data])).iloc[0],
                "stage": "03_integridade_cotacoes",
                "rule": "DUPLICATA_IDENTICA_FII_DATA",
                "reason": "{} linha(s) idêntica(s) excedente(s), preservada a primeira; sha256={}".format(
                    item.n_removidas, item.sha256_linha_normalizada)})
        print("  duplicatas integrais de cotação removidas somente na agregação: {}".format(
            int(auditoria_duplicatas_cotacoes["n_removidas"].sum())))
    cot_sem, _ = agregar_cotacoes(cot, stale_max)
    print("  {:<15} linhas: {:>7}  ·  fundos: {}"
          .format("cotacoes", len(cot), cot_sem["FII"].nunique()))

    brutos: Dict[str, pd.DataFrame] = {}
    for bloco in BLOCOS_SIMPLES + BLOCOS_ANINHADOS:
        if bloco not in ffill_blocos:
            raise SystemExit(
                "painel.forward_fill_blocos não inclui {!r}; o 03 não decide "
                "sozinho se um bloco propaga.".format(bloco))
        b = ler_bloco(bloco, "DTREF")
        auditorias_semana_parcial.append(auditar_semana_final_incompleta(
            b, bloco, "DTREF", fim, fim_configurado))
        b, _ = recortar_janela(b, "DTREF", bloco, inicio, fim, exclusoes)
        brutos[bloco] = b
        print("  {:<15} linhas: {:>7}  ·  fundos: {}"
              .format(bloco, len(b), b["FII"].nunique()))

    pr_auditoria = pd.read_csv(
        INTERIM / "02c_proventos_reconciliados.csv", dtype=str,
        keep_default_na=False, na_values=[""])
    pr_auditoria["DATA_COM"] = pd.to_datetime(
        pr_auditoria["DATA_COM"], errors="coerce")
    auditorias_semana_parcial.append(auditar_semana_final_incompleta(
        pr_auditoria, "proventos", "DATA_COM", fim, fim_configurado))
    semana_parcial = pd.concat(auditorias_semana_parcial, ignore_index=True)
    print("  semana final incompleta (fora da grade W-FRI): {} registro(s)".
          format(len(semana_parcial)))
    if len(semana_parcial):
        for bloco, n in semana_parcial["bloco"].value_counts().items():
            print("    {:<15} {:>7}".format(bloco, n))
    prov_sem, proveniencia, estat_prov = proventos_semanais(inicio, fim, exclusoes)
    print("  {:<15} linhas: {:>7}  ·  fundos: {}"
          .format("proventos", len(proveniencia), proveniencia["FII"].nunique()))

    # Espinha pela UNIÃO dos CINCO blocos — ver espinha_do_painel(). Provento é
    # dado do fundo como qualquer outro: há três eventos anteriores ao primeiro
    # pregão e ao primeiro demonstrativo do seu fundo, e uma espinha que os
    # ignorasse os perderia no merge, sem erro e sem registro.
    primeiras = [cot_sem.groupby("FII", observed=True)["week"].min(),
                 proveniencia.groupby("FII", observed=True)["week"].min()]
    for bloco, b in brutos.items():
        primeiras.append(semana_wfri(b["DTREF"]).groupby(b["FII"]).min())
    primeira = pd.concat(primeiras).groupby(level=0).min()
    print("  fundos no painel: {}  (com cotação: {}  ·  sem cotação: {})"
          .format(len(primeira), cot_sem["FII"].nunique(),
                  len(primeira) - cot_sem["FII"].nunique()))

    print("\n[2] Grade semanal, negociação e stale fill")
    painel = espinha_do_painel(primeira, semanas)
    painel = painel.merge(cot_sem, on=["FII", "week"], how="left")
    painel = aplicar_stale_fill(painel, stale_max)
    print("  linhas do painel: {}  ·  semanas negociadas: {}  ·  stale: {}"
          .format(len(painel), int(painel["negociou_semana"].sum()),
                  int(painel["preco_stale"].sum())))

    print("\n[3] Disponibilidade documental de D, A e I")
    isin_por_fii = (brutos["demonstrativos"].dropna(subset=["DISIN"])
                    .groupby("FII")["DISIN"].agg(lambda x: x.mode().iat[0]))
    universo_dtref = (pd.concat([b[["FII", "DTREF"]] for b in brutos.values()])
                      .drop_duplicates().reset_index(drop=True))
    universo_dtref["DISIN"] = universo_dtref["FII"].map(isin_por_fii)
    disp = disponibilidade_dai(universo_dtref)
    n_ok = int((disp["availability_status"] == "DISPONIVEL").sum())
    print("  competências (FII, DTREF): {}  ·  com entrega documentada: {} ({:.2f}%)"
          .format(len(disp), n_ok, 100.0 * n_ok / len(disp)))
    for motivo, n in disp.loc[disp["availability_motivo"] != "",
                              "availability_motivo"].value_counts().items():
        print("    {:<38} {:>6}".format(motivo, n))
    rea = int((disp["n_versoes"] > 1).sum())
    print("    {:<38} {:>6}  (usa a entrega da última versão)"
          .format("competências reapresentadas", rea))

    print("\n[4] Demonstrativos, ativos e imóveis na grade")
    for bloco in BLOCOS_SIMPLES + BLOCOS_ANINHADOS:
        bruto = brutos[bloco]
        if bloco in BLOCOS_ANINHADOS:
            fonte = agregar_aninhado(bruto, bloco)
        else:
            campos = tipos_do_bloco(bloco)
            for c, (_, tipo, _, _) in campos.items():
                if c in bruto.columns and tipo in ("monetario", "inteiro",
                                                   "real", "percentual"):
                    bruto[c] = numerica(bruto[c])
            fonte = bruto.sort_values(["FII", "DTREF"])
        painel = juntar_com_ffill(painel, fonte, bloco, registro, disp)
        print("  {:<15} DTREF agregados: {:>7}  ·  semanas preenchidas: {}"
              .format(bloco, len(fonte),
                      int(painel["preenchido_ffill_{}".format(bloco)].sum())))

    print("\n[5] Proventos reconciliados")
    painel = painel.merge(prov_sem, on=["FII", "week"], how="left")
    # A espinha nasce da união dos cinco blocos, então todo evento tem linha.
    # Se algum não tiver, é perda silenciosa de valor: falha alto.
    perdidos = len(proveniencia) - int(painel["n_proventos_semana"].fillna(0).sum())
    if perdidos:
        raise SystemExit(
            "{} evento(s) de provento sem (FII, week) correspondente no painel. "
            "A espinha não cobre a data com — corrigir antes de gravar.".format(perdidos))
    for c in painel.columns:
        if c.startswith(("n_proventos_", "tem_provento_",
                         "n_eventos_", "tem_evento_")):
            painel[c] = painel[c].fillna(0).astype("int32")
    print("  eventos na janela: {}  ·  usar_no_painel=1: {}"
          .format(estat_prov["eventos_na_janela"], estat_prov["usar_no_painel_1"]))
    for k in sorted(estat_prov["status"]):
        print("    {:<34} {:>6}".format(k, estat_prov["status"][k]))

    print("\n[6] Linhagem e gravação")
    painel = painel.sort_values(["FII", "week"]).reset_index(drop=True)
    linhagem = montar_linhagem(list(painel.columns))
    reg_preench = pd.concat(registro, ignore_index=True)
    excl = pd.DataFrame(exclusoes, columns=["FII", "week", "stage", "rule", "reason"])

    PROCESSED.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    saidas = {
        "data/processed/03_painel_semanal_amplo.parquet": (painel, "parquet"),
        "data/processed/03_registro_preenchimento.parquet": (reg_preench, "parquet"),
        "data/processed/03_proventos_proveniencia.parquet": (proveniencia, "parquet"),
        "data/processed/03_linhagem_variaveis.csv": (linhagem, "csv"),
        "outputs/reports/03_exclusoes_observacoes.csv": (excl, "csv"),
        "outputs/reports/03_disponibilidade_dai.csv": (disp, "csv"),
        "outputs/reports/03_cotacoes_duplicatas_identicas.csv":
            (auditoria_duplicatas_cotacoes, "csv"),
        "outputs/reports/03_semana_final_incompleta.csv":
            (semana_parcial, "csv"),
    }
    for rel, (df, fmt) in saidas.items():
        p = RAIZ / rel
        if fmt == "parquet":
            df.to_parquet(p, index=False)
        else:
            df.to_csv(p, index=False, encoding="utf-8")
        print("  gravado  {:<52} {:>9} linhas".format(rel, len(df)))

    manifesto = {
        "script": "03_construir_painel_semanal_amplo.py", "run_id": run_id,
        "python": sys.version.split()[0],
        "versoes": {"pandas": pd.__version__, "numpy": np.__version__},
        "parametros": {"periodo_inicio": str(inicio.date()),
                       "periodo_fim": str(fim.date()),
                       "periodo_fim_configurado": str(fim_configurado.date()),
                       "criterio_fim": "ultima_sexta_feira_WFRI_completa",
                       "frequencia": freq,
                       "stale_fill_max_semanas": stale_max,
                       "forward_fill_blocos": ffill_blocos},
        "entradas": {rel: sha256(RAIZ / rel) for rel in [
            "data/interim/csv/02_cotacoes.csv", "data/interim/csv/02_proventos.csv",
            "data/interim/csv/02_demonstrativos.csv", "data/interim/csv/02_ativos.csv",
            "data/interim/csv/02_imoveis.csv",
            "data/interim/02c_proventos_reconciliados.csv",
            "outputs/reports/02c_exclusoes_proventos.csv", "config/config.yaml"]},
        "disponibilidade_dai": {
            "competencias": int(len(disp)),
            "com_entrega_documentada": n_ok,
            "sem_entrega": {k: int(v) for k, v in disp.loc[
                disp["availability_motivo"] != "", "availability_motivo"]
                .value_counts().items()},
            "reapresentadas": rea},
        "saidas": {rel: sha256(RAIZ / rel) for rel in saidas},
        "contagens": {
            "linhas_painel": int(len(painel)), "fundos": int(painel["FII"].nunique()),
            "semanas": int(painel["week"].nunique()),
            "colunas_painel": int(painel.shape[1]),
            "semanas_negociadas": int(painel["negociou_semana"].sum()),
            "semanas_preco_stale": int(painel["preco_stale"].sum()),
            "variaveis_na_linhagem": int(len(linhagem)),
            "exclusoes_observacoes": int(len(excl)),
            "semana_final_incompleta_registros_auditados": int(len(semana_parcial)),
            "semana_final_incompleta_por_bloco": {k: int(v) for k, v in
                semana_parcial["bloco"].value_counts().items()},
            "semana_final_incompleta_proventos_elegiveis": int(
                ((semana_parcial["bloco"] == "proventos") &
                 (semana_parcial["usar_no_painel"] == "1")).sum()),
            "duplicatas_identicas_cotacoes_descartadas_na_agregacao": int(
                auditoria_duplicatas_cotacoes["n_removidas"].sum()) if len(
                    auditoria_duplicatas_cotacoes) else 0,
            "proventos": estat_prov},
        "segundos": round(time.time() - t0, 1),
    }
    mp = RAIZ / "logs" / "manifests" / \
        "03_construir_painel_semanal_amplo__{}.json".format(run_id)
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n" + "=" * 58)
    print("  painel      : {} linhas × {} colunas".format(len(painel), painel.shape[1]))
    print("  fundos      : {}  ·  semanas: {}"
          .format(painel["FII"].nunique(), painel["week"].nunique()))
    print("  negociação  : {} semanas com negócio ({:.1f}%)".format(
        int(painel["negociou_semana"].sum()),
        100.0 * painel["negociou_semana"].mean()))
    print("  stale fill  : {} semanas".format(int(painel["preco_stale"].sum())))
    print("  linhagem    : {} variáveis".format(len(linhagem)))
    print("  manifesto   : {}".format(mp.name))
    print("  tempo       : {:.1f}s".format(time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
