# Dicionário de variáveis — dados brutos de FIIs (OkaneBox)

Projeto Glaciano · mestrado · gerado por `scripts/02_achatar_validar_dados_brutos.py`  
Execução: `20261025T173342Z` · 85 variáveis em 5 blocos · 514 fundos

> Arquivo **gerado automaticamente** a partir de `src/glaciano/dicionario.py`.
> Não editar à mão: alterações são sobrescritas. Para mudar um código ou uma
> descrição, edite o módulo e reexecute o script.

## Convenção dos códigos

Todo código é alfanumérico maiúsculo com **no máximo 5 caracteres**, no formato
`<letra do bloco><mnemônico>`:

| Letra | Bloco | Granularidade | Arquivo |
|---|---|---|---|
| `C` | Cotações | 1 linha por fundo × pregão | `cotacoes.csv` |
| `P` | Proventos | 1 linha por fundo × evento de provento | `proventos.csv` |
| `D` | Demonstrativos | 1 linha por fundo × data de referência | `demonstrativos.csv` |
| `A` | Ativos em carteira | N linhas por fundo × data de referência | `ativos.csv` |
| `I` | Imóveis em carteira | N linhas por fundo × data de referência | `imoveis.csv` |

A letra de origem permite identificar a procedência de qualquer coluna sem
consultar tabela, e evita colisão quando os blocos forem unidos no painel do
script 03 — `AVALO` (valor de ativo em carteira) e `PVALO` (valor do provento)
vêm ambos de um campo chamado `Valor`/`VALOR` na origem.

## Chaves de junção

Presentes em mais de um bloco; são elas que permitem o join.

| Código | Campo de origem | Tipo | Descrição |
|---|---|---|---|
| `FII` | `(derivado)` | texto | Ticker de negociação do fundo, com sufixo 11. Chave de junção entre todos os blocos. |
| `DTREF` | `(chave do dict)` | data | Data de referência do registro. Nos demonstrativos é a chave do objeto JSON; propagada para os blocos aninhados A e I. |

`DTREF` existe apenas em `demonstrativos`, `ativos` e `imoveis`. Em `cotacoes`
a marca temporal é `CDATA` (data do pregão) e em `proventos` há três datas
distintas — `PDAPR`, `PDCOM` e `PDPAG` — que não são intercambiáveis.

## Bloco `C` — Cotações (cotacoes)

- **Arquivo:** `data/interim/csv/cotacoes.csv`
- **Origem:** `GET /api/acoes/hist/{simbolo}/{inicio}/{fim}/`
- **Granularidade:** 1 linha por fundo × pregão
- **Linhas:** 439,425 · **fundos com dados:** 424
- **Variáveis:** 8

Único endpoint que aceita intervalo de datas. Frequência diária.

| Código | Campo original | Tipo | Unidade | Preench. | Descrição |
|---|---|---|---|---|---|
| `CDATA` | `DATPRG` | data | — | 100.0% | Data do pregão. |
| `CPABE` | `PREABE` | monetario | BRL | 100.0% | Preço de abertura da cota no pregão. |
| `CPMAX` | `PREMAX` | monetario | BRL | 100.0% | Preço máximo negociado no pregão. |
| `CPMIN` | `PREMIN` | monetario | BRL | 100.0% | Preço mínimo negociado no pregão. |
| `CPMED` | `PREMED` | monetario | BRL | 100.0% | Preço médio do pregão. Base do preço semanal ponderado por volume. |
| `CPULT` | `PREULT` | monetario | BRL | 100.0% | Preço de fechamento do pregão. Referência de retorno. |
| `CQTOT` | `QUATOT` | inteiro | contagem | 100.0% | Quantidade total de cotas negociadas no pregão. Peso da média ponderada. |
| `CVTOT` | `VOLTOT` | monetario | BRL | 100.0% | Volume financeiro total negociado no pregão. Base de liquidez e da iliquidez de Amihud. |

## Bloco `P` — Proventos (proventos)

- **Arquivo:** `data/interim/csv/proventos.csv`
- **Origem:** `GET /api/acoes/proventos/{simbolo}/`
- **Granularidade:** 1 linha por fundo × evento de provento
- **Linhas:** 13,873 · **fundos com dados:** 443
- **Variáveis:** 8

Evento discreto, não série temporal regular. Histórico integral.

| Código | Campo original | Tipo | Unidade | Preench. | Descrição |
|---|---|---|---|---|---|
| `PCODN` | `COD_NEG` | texto | — | 100.0% | Código de negociação informado no provento. Redundante com FII, mantido para auditoria de divergência. |
| `PDAPR` | `DATA_APROVACAO` | data | — | 100.0% | Data de aprovação do provento pelo administrador. |
| `PDCOM` | `DATA_COM` | data | — | 100.0% | Data com: última data em que a cota é negociada com direito ao provento. É a data economicamente relevante para retorno total, não a de pagamento. |
| `PDPAG` | `DATA_PAGAMENTO` | data | — | 100.0% | Data de crédito efetivo ao cotista. |
| `PTIPO` | `TIPO_PROVENTO` | texto | — | 100.0% | Natureza do provento: RENDIMENTO, AMORTIZACAO e afins. Distinguir importa: amortização devolve principal e não é resultado. |
| `PVALO` | `VALOR` | monetario | BRL | 100.0% | Valor do provento por cota. |
| `PINFO` | `INFO` | texto | — | 100.0% | Competência declarada do provento, geralmente o mês de referência. |
| `POBSE` | `OBSERVACOES` | texto | — | 0.0% | Observações livres do administrador. Vazio em 100% dos 13.084 proventos coletados: o campo existe no contrato da API mas nunca é preenchido. Candidato a descarte no script 02. |

## Bloco `D` — Demonstrativos (demonstrativos)

- **Arquivo:** `data/interim/csv/demonstrativos.csv`
- **Origem:** `GET /api/fii/demonstrativos/{simbolo}/`
- **Granularidade:** 1 linha por fundo × data de referência
- **Linhas:** 35,447 · **fundos com dados:** 502
- **Variáveis:** 41

Estado patrimonial e cadastral. Baixa frequência (mensal a trimestral). Contém duas listas aninhadas, extraídas para os blocos A e I.

| Código | Campo original | Tipo | Unidade | Preench. | Descrição |
|---|---|---|---|---|---|
| `DNOME` | `Nome_Fundo` | texto | — | 100.0% | Razão social do fundo. |
| `DISIN` | `Codigo_ISIN` | texto | — | 95.4% | Código ISIN da cota. Identificador internacional estável. |
| `DDFUN` | `Data_Funcionamento` | data | — | 100.0% | Data de início de funcionamento do fundo. Permite calcular idade do fundo sem depender do primeiro pregão observado. |
| `DPALV` | `Publico_Alvo` | texto | — | 100.0% | Público-alvo declarado. Separa fundos de investidores em geral dos restritos a qualificados/profissionais. |
| `DMAND` | `Mandato` | texto | — | 97.1% | Mandato declarado: Renda, Desenvolvimento, Títulos e Valores Mobiliários, Híbrido. |
| `DSEGM` | `Segmento_Atuacao` | texto | — | 99.2% | Segmento operacional: Shoppings, Lajes Corporativas, Logística, Papel, Híbrido e afins. |
| `DTGES` | `Tipo_Gestao` | texto | — | 98.7% | Tipo de gestão: Passiva ou Ativa. |
| `DNADM` | `Nome_Administrador` | texto | — | 100.0% | Administrador do fundo. |
| `DCADM` | `CNPJ_Administrador` | texto | — | 100.0% | CNPJ do administrador. Tipo instável na origem (número ou texto); normalizado para texto na extração. |
| `DMNEG` | `Mercado_Negociacao_Bolsa` | texto | — | 100.0% | Indicador S/N de negociação em bolsa. |
| `DDISP` | `Disponibilidades` | monetario | BRL | 100.0% | Total de disponibilidades do fundo. |
| `DCAIX` | `Caixa` | monetario | BRL | 100.0% | Saldo em caixa e equivalentes. |
| `DTPUB` | `Titulos_Publicos` | monetario | BRL | 88.6% | Aplicações em títulos públicos federais. |
| `DTPRI` | `Titulos_Privados` | monetario | BRL | 84.0% | Aplicações em títulos privados. |
| `DFRFX` | `Fundos_Renda_Fixa` | monetario | BRL | 93.2% | Aplicações em fundos de renda fixa. |
| `DTINV` | `Total_Investido` | monetario | BRL | 100.0% | Total investido pelo fundo. Denominador natural dos percentuais de composição de carteira. |
| `DDBIM` | `Direitos_Bens_Imoveis` | monetario | BRL | 100.0% | Direitos sobre bens imóveis. Mede exposição imobiliária direta. |
| `DFIIC` | `FII` | monetario | BRL | 87.8% | Investimento em cotas de outros FIIs. Campo original chama-se 'FII', renomeado para não colidir com a chave FII. |
| `DCRI` | `CRI_CRA` | monetario | BRL | 100.0% | Investimento em CRI e CRA. Marca fundos de papel. |
| `DOVM` | `Outros_Valores_Mobliarios` | monetario | BRL | 81.3% | Outros valores mobiliários. Grafia 'Mobliarios' é erro da API, preservado no campo de origem. |
| `DVREC` | `Valores_Receber` | monetario | BRL | 100.0% | Total de valores a receber. |
| `DCRAL` | `Contas_Receber_Aluguel` | monetario | BRL | 86.4% | Contas a receber de aluguel. Cruzada com inadimplência (IINAD), indica qualidade do recebível. |
| `DCRVI` | `Contas_Receber_Venda_Imoveis` | monetario | BRL | 82.1% | Contas a receber por venda de imóveis. |
| `DOVRE` | `Outros_Valores_Receber` | monetario | BRL | 99.6% | Outros valores a receber. |
| `DTPAS` | `Total_Passivo` | monetario | BRL | 100.0% | Passivo total do fundo. |
| `DRDIS` | `Rendimentos_Distribuir` | monetario | BRL | 94.8% | Rendimentos declarados e ainda não pagos. Antecipa o provento do período seguinte. |
| `DTXAP` | `Taxa_Administracao_Pagar` | monetario | BRL | 99.9% | Taxa de administração a pagar. Proxy de custo de gestão. |
| `DTXPP` | `Taxa_Performance_Pagar` | monetario | BRL | 82.4% | Taxa de performance a pagar. Não nula indica gestão com remuneração variável. |
| `DOVPA` | `Outros_Valores_Pagar` | monetario | BRL | 99.6% | Outros valores a pagar. |
| `DVATI` | `Valor_Ativo` | monetario | BRL | 100.0% | Valor total do ativo do fundo. |
| `DPTLI` | `Patrimonio_Liquido` | monetario | BRL | 100.0% | Patrimônio líquido. Numerador do valor patrimonial e base do P/VP. |
| `DCEMI` | `Cotas_Emitidas` | monetario | contagem | 100.0% | Cotas emitidas. Variação revela emissões e afeta comparabilidade de séries por cota. |
| `DQCEM` | `Quantidade_Cotas_Emitidas` | monetario | contagem | 100.0% | Quantidade de cotas emitidas. Duplica DCEMI na origem; ambas preservadas para conferência de divergência. |
| `DVPC` | `Valor_Patrimonial_Cotas` | monetario | BRL | 100.0% | Valor patrimonial por cota. Denominador do P/VP. |
| `DNCOT` | `Total_Numero_Cotistas` | real | contagem | 100.0% | Número total de cotistas. Proxy de pulverização da base. |
| `DDYME` | `Percentual_Dividend_Yield_Mes` | percentual | % | 96.1% | Dividend yield mensal informado pelo fundo. Vem em fração decimal (0,0072 = 0,72%). |
| `DRLRC` | `Resultado_Liquido_Renda_Contabil` | monetario | BRL | 97.3% | Resultado líquido contábil de renda. Chega como nulo em boa parte dos informes antigos, mas a cobertura agregada é alta. |
| `DRLTV` | `Resultado_Liquido_TVM_Contabil` | monetario | BRL | 97.2% | Resultado líquido contábil de títulos e valores mobiliários. |
| `DRLRL` | `Resultado_Liquido_Recurso_Liquidez_Financeiro` | monetario | BRL | 97.3% | Resultado líquido financeiro de recursos de liquidez. |
| `DTRDF` | `Total_Receitas_Despesas_Financeiro` | monetario | BRL | 97.3% | Total de receitas e despesas financeiras. |
| `DLUCL` | `Lucro_Liquido` | monetario | BRL | 97.3% | Lucro líquido do período. |

## Bloco `A` — Ativos em carteira (ativos)

- **Arquivo:** `data/interim/csv/ativos.csv`
- **Origem:** `lista `ativos` aninhada em demonstrativos`
- **Granularidade:** N linhas por fundo × data de referência
- **Linhas:** 494,150 · **fundos com dados:** 479
- **Variáveis:** 11

Composição da carteira de valores mobiliários.

| Código | Campo original | Tipo | Unidade | Preench. | Descrição |
|---|---|---|---|---|---|
| `AVERS` | `Versao` | inteiro | — | 100.0% | Versão do informe. Maior versão substitui a anterior para a mesma data — deduplicar por (FII, DTREF) mantendo o máximo. |
| `ATIPO` | `Tipo` | texto | — | 100.0% | Classe do ativo: FII, CRI, LCI, Outras Cotas de FI e afins. |
| `AEMIS` | `Emissor` | texto | — | 99.7% | Nome do emissor do ativo. |
| `ACNPJ` | `CNPJ_Emissor` | texto | — | 99.3% | CNPJ do emissor. Permite medir concentração por contraparte. |
| `AEMSS` | `Emissao` | texto | — | 59.0% | Identificação da emissão. |
| `ASERI` | `Serie` | texto | — | 58.9% | Série da emissão. |
| `ACACA` | `Codigo_Acao` | texto | — | 0.7% | Código de negociação do ativo, quando listado. |
| `ANOMA` | `Nome_Ativo` | texto | — | 3.1% | Nome do ativo. |
| `ADVEN` | `Data_Vencimento` | data | — | 1.0% | Data de vencimento do ativo. Base de duration da carteira de papel. |
| `AQTDE` | `Quantidade` | real | contagem | 100.0% | Quantidade do ativo em carteira. |
| `AVALO` | `Valor` | monetario | BRL | 100.0% | Valor do ativo em carteira. |

## Bloco `I` — Imóveis em carteira (imoveis)

- **Arquivo:** `data/interim/csv/imoveis.csv`
- **Origem:** `lista `imoveis` aninhada em demonstrativos`
- **Granularidade:** N linhas por fundo × data de referência
- **Linhas:** 161,654 · **fundos com dados:** 303
- **Variáveis:** 17

Composição da carteira imobiliária física. Fonte das únicas variáveis operacionais do dataset: vacância, inadimplência e obras.

| Código | Campo original | Tipo | Unidade | Preench. | Descrição |
|---|---|---|---|---|---|
| `IVERS` | `Versao` | inteiro | — | 100.0% | Versão do informe. Mesma regra de deduplicação de AVERS. |
| `ICLAS` | `Classe` | texto | — | 100.0% | Classe do imóvel: para renda acabados, em construção, para venda. |
| `INOMA` | `Nome_Imovel` | texto | — | 99.8% | Nome do imóvel. |
| `IENDE` | `Endereco` | texto | — | 99.7% | Endereço completo. Permite derivar concentração geográfica. |
| `IAREA` | `Area` | real | m2 | 99.9% | Área do imóvel em metros quadrados. |
| `INUNI` | `Numero_Unidades` | real | contagem | 99.6% | Número de unidades do imóvel. |
| `IOCAR` | `Outras_Caracteristicas_Relevantes` | texto | — | 96.1% | Características adicionais, geralmente o tipo do ativo. |
| `IVACA` | `Percentual_Vacancia` | percentual | % | 86.8% | Vacância do imóvel, em fração decimal. Variável operacional central: antecede queda de receita. |
| `IINAD` | `Percentual_Inadimplencia` | percentual | % | 86.6% | Inadimplência dos locatários, em fração decimal. |
| `ILOCA` | `Percentual_Locado` | percentual | % | 2.1% | Percentual locado do imóvel, em fração decimal. |
| `IVEND` | `Percentual_Vendido` | percentual | % | 2.3% | Percentual vendido, aplicável a imóveis para venda. |
| `IPREC` | `Percentual_Receitas_FII` | percentual | % | 85.5% | Participação do imóvel na receita total do fundo. Base direta de concentração de receita. |
| `ICOBR` | `Percentual_Conclusao_Obras_Realizado` | percentual | % | 4.3% | Percentual de conclusão de obras realizado. |
| `ICOBP` | `Percentual_Conclusao_Obras_Previsto` | percentual | % | 4.3% | Percentual de conclusão de obras previsto. Comparado a ICOBR, mede atraso de execução. |
| `ICCRE` | `Custo_Construcao_Realizado` | monetario | BRL | 4.3% | Custo de construção realizado. |
| `ICCPR` | `Custo_Construcao_Previsto` | monetario | BRL | 4.3% | Custo de construção previsto. Comparado a ICCRE, mede estouro de orçamento. |
| `IPCTI` | `Percentual_Imovel_Total_Investido` | percentual | % | 8.6% | Participação do imóvel no total investido pelo fundo. |

## Notas de leitura

**Preenchimento** é a fração de linhas do bloco em que a variável não está
vazia. Percentual baixo não significa erro: campos de resultado contábil
(`DRLRC`, `DLUCL`) só passaram a ser informados em anos recentes, e campos de
obra (`ICOBR`, `ICCPR`) só se aplicam a imóveis em construção. Essa coluna
existe para que a decisão de descartar uma variável seja tomada com o número
à vista, no script 02 de validação, e não por impressão.

**Percentuais vêm em fração decimal** na origem (`0.0072` = 0,72%). Nenhuma
conversão foi aplicada — o dado está como a API entregou.

**Campo vazio é distinto de zero.** `None` da API virou string vazia; zeros
são zeros de verdade. Confundir os dois inventaria patrimônio inexistente.

**Duplicação conhecida:** `DCEMI` e `DQCEM` vêm de dois campos distintos da
API que deveriam ser idênticos. Ambos foram preservados para que a conferência
de divergência seja possível.

**`AVERS`/`IVERS` indicam versão do informe.** Uma mesma data de referência
pode ter mais de uma versão quando o administrador retifica a entrega; foram
detectados **0 casos** de múltiplas versões numa mesma data.
A deduplicação — manter a maior versão — é decisão do script 03, não desta etapa.
