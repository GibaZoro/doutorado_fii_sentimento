# -*- coding: utf-8 -*-
"""
dicionario.py — Códigos mnemônicos das variáveis brutas coletadas na API OkaneBox.

FONTE ÚNICA DA VERDADE. O CSV e o DICIONARIO_VARIAVEIS.md são ambos gerados a partir
deste arquivo; nenhum dos dois é editado à mão. Assim é impossível o dicionário
descrever uma coluna que o CSV não tem, ou vice-versa.

Convenção do código (alfanumérico, no máximo 5 caracteres):

    <B><MNEM>
     |    +-- mnemônico de 2 a 4 caracteres, derivado do nome original
     +------- letra do bloco de origem:
                C = cotações      (histórico diário de negociação)
                P = proventos     (rendimentos e amortizações)
                D = demonstrativos (balanço/estado patrimonial do fundo)
                A = ativos        (carteira de valores mobiliários — aninhado)
                I = imóveis       (carteira de imóveis — aninhado)

A letra do bloco permite ler a origem de qualquer coluna sem consultar tabela, e
sobrevive à junção dos blocos no painel do script 03, onde `Valor` de ativos e
`VALOR` de proventos colidiriam.

Chaves de identificação (`FII`, `DTREF`) repetem-se entre blocos por definição —
são elas que permitem o join.

Cada entrada: codigo -> (campo_original, tipo, unidade, descricao)
`tipo`   : texto | data | inteiro | real | percentual | monetario
`unidade`: BRL, %, m2, contagem, ou "" quando não se aplica
"""

from __future__ import annotations

from collections import OrderedDict
from typing import Dict, Tuple

# Descrição de cada bloco, usada no cabeçalho do .md.
BLOCOS: "OrderedDict[str, Dict[str, str]]" = OrderedDict([
    ("cotacoes", {
        "letra": "C",
        "titulo": "Cotações",
        "granularidade": "1 linha por fundo × pregão",
        "origem": "GET /api/acoes/hist/{simbolo}/{inicio}/{fim}/",
        "nota": "Único endpoint que aceita intervalo de datas. Frequência diária.",
    }),
    ("proventos", {
        "letra": "P",
        "titulo": "Proventos",
        "granularidade": "1 linha por fundo × evento de provento",
        "origem": "GET /api/acoes/proventos/{simbolo}/",
        "nota": "Evento discreto, não série temporal regular. Histórico integral.",
    }),
    ("demonstrativos", {
        "letra": "D",
        "titulo": "Demonstrativos",
        "granularidade": "1 linha por fundo × data de referência",
        "origem": "GET /api/fii/demonstrativos/{simbolo}/",
        "nota": ("Estado patrimonial e cadastral. Baixa frequência (mensal a "
                 "trimestral). Contém duas listas aninhadas, extraídas para os "
                 "blocos A e I."),
    }),
    ("ativos", {
        "letra": "A",
        "titulo": "Ativos em carteira",
        "granularidade": "N linhas por fundo × data de referência",
        "origem": "lista `ativos` aninhada em demonstrativos",
        "nota": "Composição da carteira de valores mobiliários.",
    }),
    ("imoveis", {
        "letra": "I",
        "titulo": "Imóveis em carteira",
        "granularidade": "N linhas por fundo × data de referência",
        "origem": "lista `imoveis` aninhada em demonstrativos",
        "nota": ("Composição da carteira imobiliária física. Fonte das únicas "
                 "variáveis operacionais do dataset: vacância, inadimplência e obras."),
    }),
])

# Chaves presentes em todos os blocos, criadas na extração (não vêm da API).
CHAVES: "OrderedDict[str, Tuple[str, str, str, str]]" = OrderedDict([
    ("FII",   ("(derivado)", "texto", "",
               "Ticker de negociação do fundo, com sufixo 11. Chave de junção entre "
               "todos os blocos.")),
    ("DTREF", ("(chave do dict)", "data", "",
               "Data de referência do registro. Nos demonstrativos é a chave do "
               "objeto JSON; propagada para os blocos aninhados A e I.")),
])

CAMPOS: "OrderedDict[str, OrderedDict[str, Tuple[str, str, str, str]]]" = OrderedDict()

# --------------------------------------------------------------- C — cotações
CAMPOS["cotacoes"] = OrderedDict([
    ("CDATA", ("DATPRG", "data", "",
               "Data do pregão.")),
    ("CPABE", ("PREABE", "monetario", "BRL",
               "Preço de abertura da cota no pregão.")),
    ("CPMAX", ("PREMAX", "monetario", "BRL",
               "Preço máximo negociado no pregão.")),
    ("CPMIN", ("PREMIN", "monetario", "BRL",
               "Preço mínimo negociado no pregão.")),
    ("CPMED", ("PREMED", "monetario", "BRL",
               "Preço médio do pregão. Base do preço semanal ponderado por volume.")),
    ("CPULT", ("PREULT", "monetario", "BRL",
               "Preço de fechamento do pregão. Referência de retorno.")),
    ("CQTOT", ("QUATOT", "inteiro", "contagem",
               "Quantidade total de cotas negociadas no pregão. Peso da média ponderada.")),
    ("CVTOT", ("VOLTOT", "monetario", "BRL",
               "Volume financeiro total negociado no pregão. Base de liquidez e "
               "da iliquidez de Amihud.")),
])

# --------------------------------------------------------------- P — proventos
CAMPOS["proventos"] = OrderedDict([
    ("PCODN", ("COD_NEG", "texto", "",
               "Código de negociação informado no provento. Redundante com FII, "
               "mantido para auditoria de divergência.")),
    ("PDAPR", ("DATA_APROVACAO", "data", "",
               "Data de aprovação do provento pelo administrador.")),
    ("PDCOM", ("DATA_COM", "data", "",
               "Data com: última data em que a cota é negociada com direito ao "
               "provento. É a data economicamente relevante para retorno total, "
               "não a de pagamento.")),
    ("PDPAG", ("DATA_PAGAMENTO", "data", "",
               "Data de crédito efetivo ao cotista.")),
    ("PTIPO", ("TIPO_PROVENTO", "texto", "",
               "Natureza do provento: RENDIMENTO, AMORTIZACAO e afins. Distinguir "
               "importa: amortização devolve principal e não é resultado.")),
    ("PVALO", ("VALOR", "monetario", "BRL",
               "Valor do provento por cota.")),
    ("PINFO", ("INFO", "texto", "",
               "Competência declarada do provento, geralmente o mês de referência.")),
    ("POBSE", ("OBSERVACOES", "texto", "",
               "Observações livres do administrador. Vazio em 100% dos 13.084 "
               "proventos coletados: o campo existe no contrato da API mas nunca "
               "é preenchido. Candidato a descarte no script 02.")),
])

# --------------------------------------------------------- D — demonstrativos
CAMPOS["demonstrativos"] = OrderedDict([
    # -- cadastro e classificação
    ("DNOME", ("Nome_Fundo", "texto", "",
               "Razão social do fundo.")),
    ("DISIN", ("Codigo_ISIN", "texto", "",
               "Código ISIN da cota. Identificador internacional estável.")),
    ("DDFUN", ("Data_Funcionamento", "data", "",
               "Data de início de funcionamento do fundo. Permite calcular idade "
               "do fundo sem depender do primeiro pregão observado.")),
    ("DPALV", ("Publico_Alvo", "texto", "",
               "Público-alvo declarado. Separa fundos de investidores em geral "
               "dos restritos a qualificados/profissionais.")),
    ("DMAND", ("Mandato", "texto", "",
               "Mandato declarado: Renda, Desenvolvimento, Títulos e Valores "
               "Mobiliários, Híbrido.")),
    ("DSEGM", ("Segmento_Atuacao", "texto", "",
               "Segmento operacional: Shoppings, Lajes Corporativas, Logística, "
               "Papel, Híbrido e afins.")),
    ("DTGES", ("Tipo_Gestao", "texto", "",
               "Tipo de gestão: Passiva ou Ativa.")),
    ("DNADM", ("Nome_Administrador", "texto", "",
               "Administrador do fundo.")),
    ("DCADM", ("CNPJ_Administrador", "texto", "",
               "CNPJ do administrador. Tipo instável na origem (número ou texto); "
               "normalizado para texto na extração.")),
    ("DMNEG", ("Mercado_Negociacao_Bolsa", "texto", "",
               "Indicador S/N de negociação em bolsa.")),
    # -- disponibilidades e aplicações financeiras
    ("DDISP", ("Disponibilidades", "monetario", "BRL",
               "Total de disponibilidades do fundo.")),
    ("DCAIX", ("Caixa", "monetario", "BRL",
               "Saldo em caixa e equivalentes.")),
    ("DTPUB", ("Titulos_Publicos", "monetario", "BRL",
               "Aplicações em títulos públicos federais.")),
    ("DTPRI", ("Titulos_Privados", "monetario", "BRL",
               "Aplicações em títulos privados.")),
    ("DFRFX", ("Fundos_Renda_Fixa", "monetario", "BRL",
               "Aplicações em fundos de renda fixa.")),
    # -- carteira de investimento
    ("DTINV", ("Total_Investido", "monetario", "BRL",
               "Total investido pelo fundo. Denominador natural dos percentuais "
               "de composição de carteira.")),
    ("DDBIM", ("Direitos_Bens_Imoveis", "monetario", "BRL",
               "Direitos sobre bens imóveis. Mede exposição imobiliária direta.")),
    ("DFIIC", ("FII", "monetario", "BRL",
               "Investimento em cotas de outros FIIs. Campo original chama-se "
               "'FII', renomeado para não colidir com a chave FII.")),
    ("DCRI", ("CRI_CRA", "monetario", "BRL",
              "Investimento em CRI e CRA. Marca fundos de papel.")),
    ("DOVM", ("Outros_Valores_Mobliarios", "monetario", "BRL",
              "Outros valores mobiliários. Grafia 'Mobliarios' é erro da API, "
              "preservado no campo de origem.")),
    # -- valores a receber
    ("DVREC", ("Valores_Receber", "monetario", "BRL",
               "Total de valores a receber.")),
    ("DCRAL", ("Contas_Receber_Aluguel", "monetario", "BRL",
               "Contas a receber de aluguel. Cruzada com inadimplência (IINAD), "
               "indica qualidade do recebível.")),
    ("DCRVI", ("Contas_Receber_Venda_Imoveis", "monetario", "BRL",
               "Contas a receber por venda de imóveis.")),
    ("DOVRE", ("Outros_Valores_Receber", "monetario", "BRL",
               "Outros valores a receber.")),
    # -- passivo
    ("DTPAS", ("Total_Passivo", "monetario", "BRL",
               "Passivo total do fundo.")),
    ("DRDIS", ("Rendimentos_Distribuir", "monetario", "BRL",
               "Rendimentos declarados e ainda não pagos. Antecipa o provento "
               "do período seguinte.")),
    ("DTXAP", ("Taxa_Administracao_Pagar", "monetario", "BRL",
               "Taxa de administração a pagar. Proxy de custo de gestão.")),
    ("DTXPP", ("Taxa_Performance_Pagar", "monetario", "BRL",
               "Taxa de performance a pagar. Não nula indica gestão com "
               "remuneração variável.")),
    ("DOVPA", ("Outros_Valores_Pagar", "monetario", "BRL",
               "Outros valores a pagar.")),
    # -- patrimônio e cotas
    ("DVATI", ("Valor_Ativo", "monetario", "BRL",
               "Valor total do ativo do fundo.")),
    ("DPTLI", ("Patrimonio_Liquido", "monetario", "BRL",
               "Patrimônio líquido. Numerador do valor patrimonial e base do P/VP.")),
    ("DCEMI", ("Cotas_Emitidas", "monetario", "contagem",
               "Cotas emitidas. Variação revela emissões e afeta comparabilidade "
               "de séries por cota.")),
    ("DQCEM", ("Quantidade_Cotas_Emitidas", "monetario", "contagem",
               "Quantidade de cotas emitidas. Duplica DCEMI na origem; ambas "
               "preservadas para conferência de divergência.")),
    ("DVPC", ("Valor_Patrimonial_Cotas", "monetario", "BRL",
              "Valor patrimonial por cota. Denominador do P/VP.")),
    ("DNCOT", ("Total_Numero_Cotistas", "real", "contagem",
               "Número total de cotistas. Proxy de pulverização da base.")),
    ("DDYME", ("Percentual_Dividend_Yield_Mes", "percentual", "%",
               "Dividend yield mensal informado pelo fundo. Vem em fração "
               "decimal (0,0072 = 0,72%).")),
    # -- resultado
    ("DRLRC", ("Resultado_Liquido_Renda_Contabil", "monetario", "BRL",
               "Resultado líquido contábil de renda. Chega como nulo em boa parte "
               "dos informes antigos, mas a cobertura agregada é alta.")),
    ("DRLTV", ("Resultado_Liquido_TVM_Contabil", "monetario", "BRL",
               "Resultado líquido contábil de títulos e valores mobiliários.")),
    ("DRLRL", ("Resultado_Liquido_Recurso_Liquidez_Financeiro", "monetario", "BRL",
               "Resultado líquido financeiro de recursos de liquidez.")),
    ("DTRDF", ("Total_Receitas_Despesas_Financeiro", "monetario", "BRL",
               "Total de receitas e despesas financeiras.")),
    ("DLUCL", ("Lucro_Liquido", "monetario", "BRL",
               "Lucro líquido do período.")),
])

# ---------------------------------------------------- A — ativos em carteira
CAMPOS["ativos"] = OrderedDict([
    ("AVERS", ("Versao", "inteiro", "",
               "Versão do informe. Maior versão substitui a anterior para a "
               "mesma data — deduplicar por (FII, DTREF) mantendo o máximo.")),
    ("ATIPO", ("Tipo", "texto", "",
               "Classe do ativo: FII, CRI, LCI, Outras Cotas de FI e afins.")),
    ("AEMIS", ("Emissor", "texto", "",
               "Nome do emissor do ativo.")),
    ("ACNPJ", ("CNPJ_Emissor", "texto", "",
               "CNPJ do emissor. Permite medir concentração por contraparte.")),
    ("AEMSS", ("Emissao", "texto", "",
               "Identificação da emissão.")),
    ("ASERI", ("Serie", "texto", "",
               "Série da emissão.")),
    ("ACACA", ("Codigo_Acao", "texto", "",
               "Código de negociação do ativo, quando listado.")),
    ("ANOMA", ("Nome_Ativo", "texto", "",
               "Nome do ativo.")),
    ("ADVEN", ("Data_Vencimento", "data", "",
               "Data de vencimento do ativo. Base de duration da carteira de papel.")),
    ("AQTDE", ("Quantidade", "real", "contagem",
               "Quantidade do ativo em carteira.")),
    ("AVALO", ("Valor", "monetario", "BRL",
               "Valor do ativo em carteira.")),
])

# --------------------------------------------------- I — imóveis em carteira
CAMPOS["imoveis"] = OrderedDict([
    ("IVERS", ("Versao", "inteiro", "",
               "Versão do informe. Mesma regra de deduplicação de AVERS.")),
    ("ICLAS", ("Classe", "texto", "",
               "Classe do imóvel: para renda acabados, em construção, para venda.")),
    ("INOMA", ("Nome_Imovel", "texto", "",
               "Nome do imóvel.")),
    ("IENDE", ("Endereco", "texto", "",
               "Endereço completo. Permite derivar concentração geográfica.")),
    ("IAREA", ("Area", "real", "m2",
               "Área do imóvel em metros quadrados.")),
    ("INUNI", ("Numero_Unidades", "real", "contagem",
               "Número de unidades do imóvel.")),
    ("IOCAR", ("Outras_Caracteristicas_Relevantes", "texto", "",
               "Características adicionais, geralmente o tipo do ativo.")),
    ("IVACA", ("Percentual_Vacancia", "percentual", "%",
               "Vacância do imóvel, em fração decimal. Variável operacional "
               "central: antecede queda de receita.")),
    ("IINAD", ("Percentual_Inadimplencia", "percentual", "%",
               "Inadimplência dos locatários, em fração decimal.")),
    ("ILOCA", ("Percentual_Locado", "percentual", "%",
               "Percentual locado do imóvel, em fração decimal.")),
    ("IVEND", ("Percentual_Vendido", "percentual", "%",
               "Percentual vendido, aplicável a imóveis para venda.")),
    ("IPREC", ("Percentual_Receitas_FII", "percentual", "%",
               "Participação do imóvel na receita total do fundo. Base direta "
               "de concentração de receita.")),
    ("ICOBR", ("Percentual_Conclusao_Obras_Realizado", "percentual", "%",
               "Percentual de conclusão de obras realizado.")),
    ("ICOBP", ("Percentual_Conclusao_Obras_Previsto", "percentual", "%",
               "Percentual de conclusão de obras previsto. Comparado a ICOBR, "
               "mede atraso de execução.")),
    ("ICCRE", ("Custo_Construcao_Realizado", "monetario", "BRL",
               "Custo de construção realizado.")),
    ("ICCPR", ("Custo_Construcao_Previsto", "monetario", "BRL",
               "Custo de construção previsto. Comparado a ICCRE, mede estouro "
               "de orçamento.")),
    ("IPCTI", ("Percentual_Imovel_Total_Investido", "percentual", "%",
               "Participação do imóvel no total investido pelo fundo.")),
])


def validar() -> None:
    """Garante as invariantes do codebook. Chamado na importação."""
    vistos: Dict[str, str] = {}
    for bloco, campos in CAMPOS.items():
        letra = BLOCOS[bloco]["letra"]
        for codigo, (original, tipo, _unid, desc) in campos.items():
            if not codigo.isalnum() or not codigo.isupper():
                raise ValueError("Código não alfanumérico maiúsculo: " + codigo)
            if len(codigo) > 5:
                raise ValueError("Código com mais de 5 caracteres: " + codigo)
            if not codigo.startswith(letra):
                raise ValueError(
                    "Código {} não começa com a letra do bloco {}".format(codigo, letra))
            if codigo in vistos:
                raise ValueError("Código duplicado: {} ({} e {})".format(
                    codigo, vistos[codigo], bloco))
            if not desc.strip():
                raise ValueError("Descrição vazia: " + codigo)
            vistos[codigo] = bloco
            _ = original, tipo
    for codigo in CHAVES:
        if len(codigo) > 5 or not codigo.isalnum():
            raise ValueError("Chave inválida: " + codigo)


def total_variaveis() -> int:
    return sum(len(c) for c in CAMPOS.values())


validar()
