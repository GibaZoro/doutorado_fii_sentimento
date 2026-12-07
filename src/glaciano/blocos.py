# -*- coding: utf-8 -*-
"""
Mapeamento canônico feature → bloco informacional, para a ablação do 14.

SEIS BLOCOS:

    C  Cotações / mercado
    P  Proventos
    D  Demonstrativos
    A  Ativos em carteira
    I  Imóveis em carteira
    M  Macroeconomia

A PRIMEIRA LETRA DO NOME NÃO SERVE COMO REGRA. `CDI` começa com C e `IBOV` com
I, e ambos são MACRO — classificar por prefixo colocaria a taxa básica de juros
dentro de "cotações do fundo" e o Ibovespa dentro de "imóveis em carteira",
invertendo o sentido de dois contrastes inteiros. O mapeamento aqui é por
FONTE DECLARADA:

    M     os series_id de `macro.series` no config.yaml
    CPDAI os nomes de variável de 02_validacao_blocos.csv, produzido pelo 02
    derivadas  as features que o 07 criou sem herdar o nome bruto

Toda feature precisa cair em exatamente um bloco. `mapear()` falha alto se
alguma sobrar — bloco inferido por heurística é como um contraste inteiro passa
a medir outra coisa sem que nada acuse.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable, List

BLOCOS = ("C", "P", "D", "A", "I", "M")

_BLOCO_DE_ARQUIVO = {"cotacoes": "C", "proventos": "P", "demonstrativos": "D",
                     "ativos": "A", "imoveis": "I"}

# Features que o 07 derivou sem herdar o nome bruto do bloco de origem.
_DERIVADAS = {
    "provento_validado_semana": "P",
    "n_proventos_validados_semana": "P",
    "tem_evento_recibo_subscricao_semana": "P",
    "n_eventos_recibo_subscricao_semana": "P",
    "ativos_n_linhas": "A",
    "imoveis_n_linhas": "I",
}


def base(feature: str, mapa: Dict[str, str] | None = None) -> str:
    """
    Nome bruto por trás da feature derivada.

    Duas famílias de sufixo, com separadores diferentes:

        `CDI__lag13`            -> `CDI`            transformação temporal, `__`
        `ICOBP_media_pond`      -> `ICOBP`          agregação transversal, `_`

    A segunda existe porque os blocos A e I têm N linhas por fundo × data e
    precisam ser agregados antes de virar feature de painel. Sem o `mapa` a
    função só remove o sufixo `__`; com ele, procura o MAIOR prefixo que seja um
    nome declarado, de modo que a resolução continue sendo por nome existente e
    não por adivinhação de padrão.
    """
    nome = feature.split("__", 1)[0]
    if mapa is None or nome in mapa:
        return nome
    partes = nome.split("_")
    for corte in range(len(partes) - 1, 0, -1):
        cand = "_".join(partes[:corte])
        if cand in mapa:
            return cand
    return nome


def catalogo(raiz: Path, cfg: dict) -> Dict[str, str]:
    """Constrói base -> bloco a partir das duas fontes declaradas."""
    import pandas as pd

    mapa: Dict[str, str] = {}
    for s in cfg["macro"]["series"]:
        mapa[s["series_id"]] = "M"

    vb = pd.read_csv(raiz / "outputs" / "reports" / "02_validacao_blocos.csv")
    for bloco, variavel in zip(vb.bloco, vb.variavel):
        letra = _BLOCO_DE_ARQUIVO.get(str(bloco))
        if letra is None:
            raise SystemExit("bloco desconhecido em 02_validacao_blocos.csv: %s" % bloco)
        # Macro tem precedência: IFIX e IBOV existem como série macro e o nome
        # não pode ser reatribuído por coincidência de prefixo.
        mapa.setdefault(str(variavel), letra)

    mapa.update(_DERIVADAS)
    return mapa


def mapear(features: Iterable[str], mapa: Dict[str, str]) -> Dict[str, str]:
    """feature -> bloco. Falha alto se alguma feature não tiver bloco declarado."""
    out, orfas = {}, []
    for f in features:
        b = mapa.get(base(f, mapa))
        if b is None:
            orfas.append(f)
        else:
            out[f] = b
    if orfas:
        raise SystemExit(
            "%d features sem bloco declarado — o mapeamento precisa ser explícito, "
            "não inferido: %s" % (len(orfas), sorted(orfas)[:15]))
    return out


def features_do_cenario(cenario: str, por_bloco: Dict[str, List[str]]) -> List[str]:
    """Colunas de um cenário, a partir das features ATIVAS de cada bloco."""
    letras = CENARIOS[cenario]
    return sorted(f for b in letras for f in por_bloco.get(b, []))


# ---------------------------------------------------------------- cenários
#
# CORE = C + P não é escolha arbitrária: é o R0-M normativo, mercado mais
# dividendos básicos. FULL é o cenário preditivo completo.
CENARIOS: Dict[str, tuple] = {
    "C_ONLY": ("C",),
    "P_ONLY": ("P",),
    "CORE": ("C", "P"),
    "CORE_PLUS_D": ("C", "P", "D"),
    "CORE_PLUS_A": ("C", "P", "A"),
    "CORE_PLUS_I": ("C", "P", "I"),
    "CORE_PLUS_M": ("C", "P", "M"),
    "FULL": ("C", "P", "D", "A", "I", "M"),
    "FULL_MINUS_C": ("P", "D", "A", "I", "M"),
    "FULL_MINUS_P": ("C", "D", "A", "I", "M"),
    "FULL_MINUS_D": ("C", "P", "A", "I", "M"),
    "FULL_MINUS_A": ("C", "P", "D", "I", "M"),
    "FULL_MINUS_I": ("C", "P", "D", "A", "M"),
    "FULL_MINUS_M": ("C", "P", "D", "A", "I"),
}

# Dois contrastes por bloco: adição em contexto reduzido e remoção em contexto
# completo. Os dois NÃO são equivalentes — divergência entre eles pode indicar
# substituição, redundância ou interação, e no 14 isso é constatação descritiva,
# nunca interpretação.
CONTRASTES: Dict[str, Dict[str, tuple]] = {
    "C": {"adicao": ("P_ONLY", "CORE"), "remocao": ("FULL", "FULL_MINUS_C")},
    "P": {"adicao": ("C_ONLY", "CORE"), "remocao": ("FULL", "FULL_MINUS_P")},
    "D": {"adicao": ("CORE", "CORE_PLUS_D"), "remocao": ("FULL", "FULL_MINUS_D")},
    "A": {"adicao": ("CORE", "CORE_PLUS_A"), "remocao": ("FULL", "FULL_MINUS_A")},
    "I": {"adicao": ("CORE", "CORE_PLUS_I"), "remocao": ("FULL", "FULL_MINUS_I")},
    "M": {"adicao": ("CORE", "CORE_PLUS_M"), "remocao": ("FULL", "FULL_MINUS_M")},
}


# ------------------------------------------------------------- 15-I01

def linhagem_completa(raiz: Path, cfg: dict, features: Iterable[str]):
    """
    Linhagem `feature → source_variable → source_block` para TODAS as features.

    INCIDENTE 15-I01. O `07_registro_features.csv` registra 507 features no campo
    `feature`, mas o 10 manteve como colunas outras 72 que não têm linha própria
    ali: 56 variáveis de NÍVEL e 16 variáveis AGREGADAS. As 16 não precisam de
    regra nova — o próprio 07 já as declara, no campo `source_variable`, com
    `source_block` explícito, nas linhas das versões defasadas. Faltava só a
    linha da variável não-defasada.

    HIERARQUIA CANÔNICA, toda por igualdade exata, sem decompor nome:

        1. feature ∈ 07.feature                   usa a linhagem declarada
        2. feature ∈ 07.source_variable
           E feature ∉ catálogo declarativo       nivel_agregado, bloco do 07
        3. feature ∈ catálogo declarativo          nivel
        4. qualquer outro caso                     FAIL

    A condição `∉ catálogo` no ramo 2 não é detalhe: uma variável de nível como
    `CDI` TAMBÉM aparece em `07.source_variable`, nas linhas de `CDI__lag1` e
    afins. Sem ela o ramo 2 captura as 56 de nível e as rotula `nivel_agregado`,
    apagando a genealogia que os dois rótulos existem para preservar — foi o que
    a primeira implementação do resolvedor fez, com precedência ampla demais.
    `nivel_agregado` é RESIDUAL em relação às variáveis de nível declaradas.

    No ramo 2, a variável só é aceita se TODAS as linhas que a declaram como
    `source_variable` apontarem o MESMO `source_block`. Bloco majoritário ou
    primeira ocorrência seriam escolha, não leitura.

    Nenhum ramo usa prefixo, regex ou primeira letra. O 07 NÃO é alterado — é
    artefato da Fase 1, congelado.
    """
    import pandas as pd

    reg = pd.read_csv(raiz / "data" / "processed" / "07_registro_features.csv")
    do_07 = reg.set_index("feature")
    por_sv = reg.groupby("source_variable").source_block.agg(
        blocos=lambda s: sorted(set(map(str, s.dropna()))))
    declaradas = catalogo(raiz, cfg)

    linhas, orfas, conflitos = [], [], []
    for f in sorted(features):
        if f in do_07.index:                                    # ramo 1
            r = do_07.loc[f]
            linhas.append({"feature": f, "source_variable": r.source_variable,
                           "source_block": r.source_block,
                           "transformation": r.transformation,
                           "lineage_source": "07_registro_features.feature",
                           "lineage_method": "declarada_diretamente"})
        elif f in por_sv.index and f not in declaradas:         # ramo 2
            bl = por_sv.loc[f, "blocos"]
            if len(bl) != 1:
                conflitos.append((f, bl))
                continue
            linhas.append({"feature": f, "source_variable": f,
                           "source_block": bl[0],
                           "transformation": "nivel_agregado",
                           "lineage_source": "07_registro_features.source_variable",
                           "lineage_method": "source_variable_exata"})
        elif f in declaradas:                                   # ramo 3
            linhas.append({"feature": f, "source_variable": f,
                           "source_block": declaradas[f],
                           "transformation": "nivel",
                           "lineage_source": "catalogo_declarativo",
                           "lineage_method": "nivel_declarado_exato"})
        else:                                                   # ramo 4
            orfas.append(f)

    if conflitos:
        raise SystemExit(
            "15-I01: %d source_variable com bloco ambíguo — não se escolhe bloco "
            "majoritário nem primeira ocorrência: %s" % (len(conflitos), conflitos[:5]))
    if orfas:
        raise SystemExit(
            "15-I01: %d features sem correspondência declarativa única — a "
            "linhagem não se resolve por prefixo, regex ou primeira letra: %s"
            % (len(orfas), orfas[:15]))
    return pd.DataFrame(linhas)
