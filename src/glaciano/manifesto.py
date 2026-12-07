# -*- coding: utf-8 -*-
"""
manifesto.py — Registro canônico de todos os scripts do projeto.

FONTE ÚNICA DA VERDADE. `MANIFESTO_SCRIPTS.md` é gerado a partir daqui, e o
validador confere os arquivos em disco contra este registro. Um script que não
esteja aqui não deve existir; um artefato cujo produtor não esteja declarado
indica interface aberta.

===========================================================================
REGRAS DE NUMERAÇÃO
===========================================================================

R1. Todo script começa com o número que indica sua ordem de execução.

R2. Todo material de saída leva o número do script que o criou.
        03_painel_semanal_amplo.parquet
        13_metricas_oos.parquet
    Exceção única: *fixtures* de projeto — `config/config.yaml`, `README.md`,
    `.gitignore`, `.gitkeep` — são insumos de configuração, não material de
    saída. Todo o resto, inclusive os JSONs por fundo da camada bruta, leva o
    prefixo do produtor.

R3. Os números são inteiros e sequenciais. Letra só quando for preciso VOLTAR e
    inserir um script no meio de uma sequência já produzida. A letra se prende
    ao inteiro ANTERIOR e avança em ordem alfabética:
        00a = primeiro script inserido depois do 00
        05c = terceiro script inserido depois do 05
    A letra é, portanto, marca de retorno: ela registra que aquele passo não
    existia no desenho original.

FAMÍLIA RM — numeração PRÓPRIA, fora de R1/R3, decidida em 2026-09-03:
        RM01_resultados_formacao_amostra.py       → saídas rm01_*.csv
        ...
        RM07_resultados_sensibilidades_sintese.py → saídas rm07_*.csv

    Os RM não são inserções depois do 17. São SEÇÕES CIENTÍFICAS DA SEÇÃO DE
    RESULTADOS, não subetapas computacionais — chamá-los `17a_RM` sugeria que
    pertencem ao 17, e eles consomem 02b até 17 inteiro.

    A numeração própria é o que mantém separadas as quatro identificações que a
    "Arquitetura completa da seção de Resultados" §2 exige nunca colidirem:

        00–23   pipeline computacional do mestrado
        RM01–07 consolidação científica do mestrado
        24–42   continuidade computacional do doutorado
        RD01–.. consolidação científica do doutorado

    Preserva também a fronteira com o doutorado: os scripts 24–42 herdam o
    núcleo 00–23 e NUNCA consomem CSVs da camada RM, que é evidência publicada
    do mestrado e não entrada de modelagem.

===========================================================================
"""

from __future__ import annotations

import re
from collections import OrderedDict
from typing import Dict, List, NamedTuple

_INSERCAO = re.compile(r"^\d{2}[a-z](?:_RM)?$")


class Script(NamedTuple):
    numero: str          # "00", "00a", "RM01"
    slug: str            # nome do arquivo sem número nem extensão
    titulo: str
    etapa: str
    ambiente: str        # "local" | "colab" | "hibrido"
    entradas: List[str]
    saidas: List[str]
    consumidores: List[str]
    status: str          # "pronto" | "parcial" | "pendente"
    nota: str = ""

    @property
    def arquivo(self) -> str:
        return "{}_{}.py".format(self.numero, self.slug)

    @property
    def eh_rm(self) -> bool:
        """
        True para a família científica RM01–RM07.

        A família tem numeração PRÓPRIA, não derivada do 17: ela representa
        seções científicas de Resultados, não subetapas computacionais. É o que
        mantém separadas as quatro identificações do projeto — 00–23 pipeline do
        mestrado, RMxx resultados do mestrado, 24–42 pipeline do doutorado,
        RDxx resultados do doutorado.
        """
        return self.numero.startswith("RM")

    @property
    def inserido(self) -> bool:
        """True quando o número traz letra — ou seja, foi um retorno ao desenho."""
        return bool(_INSERCAO.match(self.numero))


class Fase(NamedTuple):
    """
    Agrupamento METODOLÓGICO do trabalho. Não substitui a numeração.

    FASE   organiza o fluxo científico e computacional
    SCRIPT unidade operacional numerada — 00–23 permanecem canônicos
    RM     camada científica de consolidação — RM01–RM07 permanecem canônicos

    A divisão em fases foi registrada em 2026-09-03, quando a primeira delas
    fechou. Ela existe para dizer o que cada bloco de trabalho ENTREGA e quando
    ele pode ser considerado encerrado — a numeração diz apenas em que ordem os
    scripts rodam.
    """
    numero: int
    nome: str
    scripts: List[str]
    objetivo: str
    entrega: List[str]
    travas: List[str]
    criterio: str
    estado: str          # "fechada" | "em_curso" | "pendente"
    fechada_em: str = ""


FASES: List[Fase] = [
    Fase(1, "Construção do corpus",
         ["00", "01", "02", "02c", "03", "04", "05", "06", "07", "08", "09", "10"],
         "Construir, validar, alinhar temporalmente, transformar e congelar o corpus "
         "usado por toda a modelagem posterior.",
         ["painel semanal auditável", "universo operacional", "bloco macroeconômico",
          "features", "targets", "splits walk-forward",
          "matrizes finais de modelagem"],
         [],
         "Corpus congelado, auditado e integralmente rastreável por hashes.",
         "fechada", "2026-09-03"),

    Fase(2, "Previsão fora da amostra", ["11", "12", "13"],
         "Produzir as previsões fora da amostra e calcular o desempenho preditivo.",
         ["previsões OOS de todos os modelos",
          "previsões para todas as janelas elegíveis",
          "previsões para todos os targets e horizontes",
          "métricas preditivas com suporte observacional declarado"],
         ["modelos.referencia_principal", "modelos.protocolo_tuning"],
         "Existir previsão rastreável para cada combinação elegível de "
         "(FII, week, target, horizon, window, model), com n_obs registrado em "
         "cada métrica.",
         "em_curso"),

    Fase(3, "Contribuição dos blocos informacionais", ["14"],
         "Medir quanto cada bloco informacional acrescenta ao desempenho preditivo. "
         "É a resposta científica central da dissertação.",
         ["resultados de ablação", "ganho por bloco", "perda por remoção de bloco",
          "comparação pareada entre cenários",
          "registro completo da configuração de cada cenário"],
         ["ablacao.taxonomia",
          "regra para janela sem feature ativa de D, A ou I"],
         "Cada bloco com contribuição medida nas DUAS perspectivas — adição e "
         "remoção — e pareamento de cenários registrado. Janela em que o bloco tem "
         "zero features ativas em 10_features_ativas.csv NÃO conta como bloco "
         "testado.",
         "pendente"),

    Fase(4, "Explicabilidade e inferência", ["15", "16", "17"],
         "Determinar quais variáveis conduzem as previsões, como a importância varia "
         "entre janelas, o que permanece estável e quais diferenças têm sustentação "
         "estatística.",
         ["SHAP", "persistência das features", "estabilidade temporal",
          "testes estatísticos", "bootstrap", "intervalos de confiança",
          "correção para múltiplas comparações"],
         ["modelos.criterios_selecao_finalistas", "explicabilidade.top_k",
          "inferencia.correcao_multiplas_comparacoes.metodo",
          "inferencia.correcao_multiplas_comparacoes.familia",
          "inferencia.bootstrap_replicacoes"],
         "Toda comparação inferencial elegível com estatística, p_value, p_adjusted, "
         "efeito, intervalo de confiança, n_obs, família e método de correção e "
         "alpha. p_value, p_adjusted e IC nascem no 17; a RM06 não refaz inferência.",
         "pendente"),

    Fase(5, "Consolidação científica",
         ["RM01", "RM02", "RM03", "RM04", "RM05", "RM06", "RM07",
          "S00", "S01", "S02", "S03", "S04", "S05", "S06"],
         "Transformar os produtos das fases anteriores nos CSVs científicos canônicos "
         "usados na redação dos Resultados.",
         ["CSVs canônicos das sete subseções do capítulo de Resultados"],
         [],
         "Todo número destinado ao artigo rastreável até um rm0*.csv e, por ele, até "
         "o produtor computacional. A camada RM consolida, seleciona, ordena e "
         "formata; não introduz inferência, target, métrica, split, transformação de "
         "feature nem cálculo que pertença ao produtor.",
         "pendente"),

    Fase(6, "Artigo e pacote final",
         ["18", "19", "20", "21", "22", "23"],
         "Produzir os artefatos finais de publicação e reprodutibilidade.",
         ["consolidações finais", "figuras em PDF", "tabelas em LaTeX",
          "relatório de reprodutibilidade", "manifestos", "pacote final do estudo"],
         ["inicialização do repositório Git"],
         "A cadeia 00–10 → 11–13 → 14 → 15–17 → RM01–RM07 → 18–23 executável e "
         "auditável sem operação manual que altere dados, parâmetros ou resultados.",
         "pendente"),
]


def fase_de(numero: str) -> Fase:
    """Fase a que o script pertence. Todo script pertence a exatamente uma."""
    for f in FASES:
        if numero in f.scripts:
            return f
    raise ValueError("script sem fase declarada: " + numero)


ETAPAS = OrderedDict([
    ("infra",       "Infraestrutura"),
    ("dados",       "Dados brutos e painel"),
    ("desenho",     "Features, targets e desenho experimental"),
    ("modelagem",   "Modelagem e avaliação"),
    ("explicacao",  "Explicabilidade e inferência"),
    ("cientifica",  "Camada científica — Resultados do artigo"),
    ("artigo",      "Consolidação e artigo"),
])

SCRIPTS: List[Script] = [
    # ------------------------------------------------------------- infra
    Script("00", "criar_estrutura_e_manifesto",
           "Criar a estrutura do projeto e gerar/validar o manifesto dos scripts",
           "infra", "local",
           ["src/glaciano/manifesto.py"],
           ["config/config.yaml (fixture)", ".gitignore (fixture)", "README.md (fixture)",
            "MANIFESTO_SCRIPTS.md",
            "outputs/reports/00_validacao_nomenclatura.csv",
            "logs/manifests/00_criar_estrutura_e_manifesto__<run_id>.json"],
           ["todos"], "pronto",
           "Único script executável em diretório vazio. Aditivo: nunca apaga dado. "
           "Dois estágios — estrutura e manifesto — porque a validação de "
           "nomenclatura só faz sentido com os diretórios já existentes."),

    # ------------------------------------------------------------- dados
    Script("01", "coletar_dados_okanebox", "Coletar dados brutos na API OkaneBox",
           "dados", "local",
           ["data/external/fundosListados-18-02-26.csv", "config/credenciais.json"],
           ["data/raw/okanebox/<TICKER>/01_cotacoes.json",
            "data/raw/okanebox/<TICKER>/01_demonstrativos.json",
            "data/raw/okanebox/<TICKER>/01_proventos.json",
            "data/raw/okanebox/01_inventario_coleta.csv",
            "logs/manifests/01_coletar_dados_okanebox__<run_id>.json"],
           ["02", "02c", "RM01"], "pronto",
           "Único script que escreve em data/raw/. Camada imutável. O 02c lê os "
           "JSONs brutos diretamente porque reconcilia o provento contra fonte "
           "externa antes do achatamento — não depende do 02. "
           "01_inventario_coleta.csv é o PRIMEIRO estágio de rm01_fluxo_amostra, "
           "`fundos coletados`: quantos tickers foram pedidos, quantos responderam e "
           "quantos vieram vazios. Sem ele o fluxo da amostra começa no 02 e a perda "
           "entre o universo listado e o universo com dados desaparece do artigo."),

    Script("02", "achatar_validar_dados_brutos",
           "Achatar os JSONs em CSVs, gerar o dicionário e validar os brutos",
           "dados", "local",
           ["data/raw/okanebox/<TICKER>/01_cotacoes.json",
            "data/raw/okanebox/<TICKER>/01_demonstrativos.json",
            "data/raw/okanebox/<TICKER>/01_proventos.json",
            "data/raw/okanebox/01_inventario_coleta.csv",
            "src/glaciano/dicionario.py", "config/config.yaml"],
           ["data/interim/csv/02_cotacoes.csv", "data/interim/csv/02_proventos.csv",
            "data/interim/csv/02_demonstrativos.csv", "data/interim/csv/02_ativos.csv",
            "data/interim/csv/02_imoveis.csv", "02_DICIONARIO_VARIAVEIS.md",
            "outputs/reports/02_validacao_blocos.csv",
            "outputs/reports/02_validacao_chaves.csv",
            "outputs/reports/02_exclusoes_fundos.csv",
            "outputs/reports/02_duplicatas_versao.csv",
            "logs/manifests/02_achatar_validar_dados_brutos__<run_id>.json"],
           ["03", "RM01", "14"], "pronto",
           "Achata, traduz para os códigos mnemônicos, gera o dicionário e valida. "
           "NÃO exclui nem deduplica: registra regra e motivo no livro de exclusões, "
           "entrada obrigatória do RM01. Exclusão não anotada no momento em que o "
           "fato é observado vira, no artigo, diferença de contagem sem causa. "
           "02_exclusoes_fundos.csv segue o esquema que rm01_exclusoes_fundos consome: "
           "FII, stage, included, exclusion_rule, exclusion_reason. "
           "CORRESPONDÊNCIA 02a/02b — a seção 3 da Arquitetura fixa a ordem "
           "00 → 01 → 02a → 02b → 02c → 03 e a RM01 nomeia `02b_validar_dados_brutos.py` "
           "como produtor. Os dois passos existem e estão implementados; o que não existe "
           "é a separação em dois arquivos. O estágio 02a produz os cinco CSVs de "
           "data/interim/csv/ e o 02_DICIONARIO_VARIAVEIS.md; o estágio 02b produz "
           "02_validacao_blocos.csv, 02_validacao_chaves.csv, 02_exclusoes_fundos.csv e "
           "02_duplicatas_versao.csv — estes quatro são o que a RM01 consome como `02b`. "
           "Declarar a correspondência fecha a cadeia produtor → artefato → consumidor "
           "sem separar o script: a separação reprocessaria os cinco CSVs e o dicionário "
           "sem alterar um único número científico. As letras a e b seguem RESERVADAS no "
           "validador; quando a separação acontecer, os arquivos nascem com o nome final "
           "e a reserva sai. Enquanto isso a divergência é de NOME, não de conteúdo, e "
           "está registrada no DESENHO_ESTRUTURA §8."),

    Script("02c", "reconciliar_proventos_b3_cvm",
           "Reconciliar os proventos da OkaneBox contra B3 e CVM/FNET pelo ISIN",
           "dados", "local",
           ["data/raw/okanebox/<TICKER>/01_proventos.json",
            "data/raw/okanebox/<TICKER>/01_demonstrativos.json",
            "config/config.yaml"],
           ["data/raw/cvm/02a_cvm_inf_mensal_<ano>.zip",
            "data/raw/b3/<TICKER>/02a_b3_supplement.json",
            "data/raw/fnet/<TICKER>/docs/02a_fnet_doc_<id>.json",
            "data/interim/02c_proventos_reconciliados.csv",
            "outputs/reports/02c_exclusoes_proventos.csv",
            "outputs/reports/02c_alertas_auditoria.csv",
            "outputs/reports/02c_ambiguos_caracterizacao.csv",
            "outputs/reports/02c_ambiguos_sem_criterio_detalhe.csv",
            "outputs/reports/02c_nao_resolvidos_caracterizacao.csv",
            "outputs/reports/02c_nao_resolvidos_por_fundo.csv",
            "outputs/reports/02c_alto_impacto_valor_auditoria.csv",
            "logs/manifests/02c_reconciliar_proventos_b3_cvm__<run_id>.json"],
           ["03", "RM01", "22"], "pronto",
           "Inserido depois do 02 por causa da anomalia dos proventos: a OkaneBox "
           "descarta o ISIN e agrega sob um ticker os proventos de todos os "
           "instrumentos do fundo. Adjudica pela regra `identidade_instrumento_v1` "
           "congelada no config.yaml; sem regra congelada, FALHA em vez de escolher. "
           "Prefixo de cache 02a_ preservado nos artefatos brutos já baixados — "
           "renomeá-los custaria 27 mil downloads e não muda nenhum número. "
           "02c_exclusoes_proventos.csv e 02c_alertas_auditoria.csv NÃO são diagnóstico "
           "descartável: o primeiro é entrada da RM01, que resume a reconciliação em "
           "rm01_reconciliacao_proventos.csv, e o segundo vai para a RM01 e para o 22 — "
           "alerta não bloqueante que não entra na trilha de auditoria é alerta que não "
           "existiu. A formação auditável da amostra da seção 4.1 começa na validação "
           "bruta e a reconciliação de provento faz parte dela. "
           "CONTAGENS DE FECHAMENTO, para uso no artigo: 353 NAO_RESOLVIDO, "
           "126 NAO_ELEGIVEL_INSTRUMENTO, 8 VALIDADO_IDENTIDADE_NAO_ELEGIVEL e "
           "Os cinco diagnósticos — 02c_ambiguos_caracterizacao, "
           "02c_ambiguos_sem_criterio_detalhe, 02c_nao_resolvidos_caracterizacao, "
           "02c_nao_resolvidos_por_fundo e 02c_alto_impacto_valor_auditoria — são a base "
           "de evidência CITADA no config.yaml como fundamento das duas regras "
           "congeladas. Vão para o 22: uma decisão metodológica cujo lastro não está na "
           "trilha de reprodutibilidade é uma decisão que ninguém consegue reexaminar. "
           "CONTAGENS DE FECHAMENTO, para uso no artigo: 353 NAO_RESOLVIDO, "
           "126 NAO_ELEGIVEL_INSTRUMENTO, 8 VALIDADO_IDENTIDADE_NAO_ELEGIVEL e "
           "1 AMBIGUO. São as do 02c completo, depois do FNET e da adjudicação. Os "
           "números da execução com B3 isolada — 8.929 NAO_RESOLVIDO e 143 AMBIGUO — são "
           "estado INTERMEDIÁRIO e não podem aparecer em nenhum resultado: descrevem o "
           "que se sabia antes de metade da evidência chegar."),

    Script("03", "construir_painel_semanal_amplo", "Construir o painel semanal amplo W-FRI",
           "dados", "local",
           ["data/interim/csv/02_*.csv", "outputs/reports/02_*.csv",
            "data/interim/02c_proventos_reconciliados.csv",
            "outputs/reports/02c_exclusoes_proventos.csv",
            "data/raw/cvm/02a_cvm_inf_mensal_<ano>.zip",
            "config/config.yaml"],
           ["data/processed/03_painel_semanal_amplo.parquet",
            "data/processed/03_registro_preenchimento.parquet",
            "data/processed/03_linhagem_variaveis.csv",
            "data/processed/03_proventos_proveniencia.parquet",
            "outputs/reports/03_exclusoes_observacoes.csv",
            "outputs/reports/03_disponibilidade_dai.csv",
            "logs/manifests/03_construir_painel_semanal_amplo__<run_id>.json"],
           ["04", "05", "07", "08", "RM01", "RM02"], "pronto",
           "Fronteira de idioma: entra com código mnemônico, sai com esquema "
           "científico e chave (FII, week) — week sempre em sexta-feira, "
           "datetime64[ns], sem fuso. "
           "Marca cada célula preenchida por forward fill ou stale fill — depois é "
           "indistinguível do observado. "
           "NOMES FIXOS das marcações, porque três consumidores dependem deles e nenhum "
           "pode adivinhar: preenchido_ffill_<bloco>, preco_stale, idade_preco_semanas e "
           "negociou_semana. O 04 os conta em 04_flags_qualidade, o 05 aplica a regra do "
           "universo sobre idade_preco_semanas e negociou_semana, e a RM01 separa "
           "presença no painel, negociação e elegibilidade em rm01_universo_temporal — "
           "distinção que some se a ausência de negociação virar apenas um NaN de preço. "
           "03_registro_preenchimento.parquet guarda célula a célula: FII, week, variavel, "
           "bloco, metodo_preenchimento (observado | ffill | stale | ausente), "
           "data_origem_valor, defasagem_semanas. "
           "03_linhagem_variaveis.csv é a linhagem da camada BRUTA — variavel_cientifica, "
           "codigo_mnemonico, bloco_origem (C | P | D | A | I), fonte, unidade, "
           "transformacao, regra_disponibilidade. É aqui que a tradução do mnemônico para "
           "o esquema científico fica registrada, e é daqui que a RM02 tira source_block "
           "para as variáveis brutas: o 07_registro_features só cobre as derivadas, e "
           "rm02_cobertura_variaveis e rm02_descritiva_variaveis exigem bloco para as "
           "duas famílias. "
           "03_exclusoes_observacoes.csv: FII, week, stage, rule, reason, no esquema que "
           "rm01_exclusoes_observacoes consome sem tradução. "
           "CONSOME SOMENTE 02c_proventos_reconciliados.csv, nunca 02_proventos.csv. "
           "PROPAGA A INCERTEZA, não só o provento validado: por (FII, week) leva "
           "provento_validado_semana, n_proventos_validados_semana, "
           "tem_provento_nao_resolvido_semana, n_proventos_nao_resolvidos_semana, "
           "tem_provento_ambiguo_semana e n_proventos_ambiguos_semana. "
           "CONTAMINAÇÃO É INCERTEZA RESIDUAL: tem_provento_ambiguo_semana conta "
           "somente o status final AMBIGUO. Os 501 eventos descartados por "
           "`provento_de_recibo_de_subscricao` são recibos de subscrição — título "
           "distinto da cota negociada, identidade conhecida — e entram em "
           "tem_evento_recibo_subscricao_semana e n_eventos_recibo_subscricao_semana, "
           "que NÃO contaminam o 08. Marcá-los como ambíguos anularia 376 semanas de "
           "target válido por uma dúvida que a adjudicação já resolveu. A linhagem "
           "declara event_type, eligible_for_total_return e contaminates_target por "
           "marcação, para que o 08 leia a regra em vez de inferi-la do nome. O artefato "
           "03_proventos_proveniencia.parquet guarda evento a evento (FII, data_com, "
           "week, event_id, status_reconciliacao, usar_no_painel, motivo). Sem isso "
           "o script 08 não consegue marcar as janelas contaminadas sem voltar ao 02c, "
           "e a regra `preservar_nao_imputar_propagar_contaminacao_v1` fica sem efeito."),

    Script("04", "auditar_painel_amplo", "Auditar cobertura, missing, extremos e elegibilidade",
           "dados", "local",
           ["data/processed/03_painel_semanal_amplo.parquet",
            "data/processed/03_registro_preenchimento.parquet",
            "data/processed/03_linhagem_variaveis.csv",
            "config/config.yaml"],
           ["outputs/reports/04_auditoria_cobertura.csv",
            "outputs/reports/04_flags_qualidade.csv",
            "outputs/reports/04_validacao_chaves_painel.csv",
            "outputs/reports/04_extremos.csv",
            "logs/manifests/04_auditar_painel_amplo__<run_id>.json"],
           ["05", "RM01", "RM02"], "pronto",
           "AUDITA, NÃO CORRIGE. Nenhuma linha sai do painel aqui: o script mede e "
           "sinaliza, e quem exclui é o 05, com regra congelada. Auditoria que já remove "
           "torna impossível saber o que teria acontecido sem a remoção. "
           "Esquemas mínimos exigidos a jusante — 04_auditoria_cobertura.csv: variavel, "
           "bloco_origem, n_total, n_nao_nulo, n_missing, missing_pct, cobertura_pct, "
           "n_fundos, data_min, data_max; é a entrada direta de rm02_cobertura_variaveis, "
           "e a RM02 agrega por bloco_origem para rm02_cobertura_blocos sem reabrir o "
           "painel. 04_flags_qualidade.csv: flag, escopo (painel | fundo | observacao), "
           "status, n, n_total, percentual, mapeado 1:1 em rm01_flags_qualidade; flags "
           "mínimas — forward_fill_demonstrativos, forward_fill_ativos, "
           "forward_fill_imoveis, stale_fill_preco, sem_negociacao, "
           "idade_preco_acima_limite, sem_preco_valido. A flag de ELEGIBILIDADE não nasce "
           "aqui: ela é do 05, e a RM01 junta as duas fontes. "
           "EXTREMO DETECTADO NÃO É OBSERVAÇÃO EXCLUÍDA: toda linha sai com "
           "status=sinalizado_nao_removido, e winsorização pertence ao 10, ajustada "
           "somente na janela de treino. Os critérios vêm de auditoria.criterios_extremo "
           "no config, nunca do código: z_score (limite 5,0) e percentil (0,001–0,999) "
           "ATIVOS; iqr implementado e DESLIGADO — na execução de 03/09 o IQR×3 "
           "classificou 681.345 observações e marcou 12 a 16% de dezenas de variáveis, "
           "descrevendo a cauda natural das distribuições em vez de localizar ocorrência "
           "excepcional. Fica desligado, não apagado, para que a escolha seja "
           "reversível; a evidência está em archive/04_pre_config_criterios_extremo/. "
           "04_extremos.csv: variavel, "
           "FII, week, valor, criterio, limite, status — sinaliza e conserva. "
           "04_validacao_chaves_painel.csv é saída NOVA: check, escopo, n_violations, "
           "status, com os seis controles que rm01_validacao_chaves exige — "
           "duplicacao_fii_week, week_fora_w_fri, data_fora_janela, ordenacao_temporal, "
           "fii_vazio, week_vazio. LACUNA FECHADA AQUI: o 02 valida as chaves da camada "
           "BRUTA, quando (FII, week) ainda não existe, e a grade W-FRI só pode ser "
           "conferida depois que o 03 a constrói. Sem este artefato a RM01 teria de "
           "recontar violações varrendo o painel, e o controle de chave do artigo passaria "
           "a ser calculado na camada que a Arquitetura proíbe de calcular."),

    Script("05", "construir_painel_mercado_minimo", "Definir o universo operacional mínimo",
           "dados", "local",
           ["data/processed/03_painel_semanal_amplo.parquet", "outputs/reports/04_*.csv",
            "config/config.yaml"],
           ["data/processed/05_universo_operacional.parquet",
            "outputs/reports/05_registro_universo.csv",
            "outputs/reports/05_exclusoes_fundos.csv",
            "outputs/reports/05_exclusoes_observacoes.csv",
            "outputs/reports/05_config_universo.csv",
            "logs/manifests/05_construir_painel_mercado_minimo__<run_id>.json"],
           ["06", "RM01", "RM02", "RM07", "07"], "pronto",
           "05_registro_universo.csv declara predictive_eligible=0 e "
           "feature_role=audit_quality para TODA coluna que o 05 acrescenta: "
           "componentes da regra, veredito e motivo. São mecânica do universo, não "
           "informação econômica — deixá-las virar feature faria o modelo aprender a "
           "própria régua que forma o U0. A declaração nasce aqui porque quem cria a "
           "coluna é quem sabe para que ela serve. "
           "REGRA PROSPECTIVA, congelada em 03/09/2026: U0_26_13 — preço válido, "
           "idade_preco_semanas <= 1, >= 26 semanas negociadas acumuladas até t e >= 13 "
           "nas últimas 26 fechando em t. Tudo as-of: `cumsum` e `rolling` olham só "
           "para trás, e nenhum fundo é excluído por informação futura — quem passa a "
           "negociar em 2020 é inelegível em 2015 e elegível depois, na mesma série. "
           "SEMANA SEM NEGOCIAÇÃO NÃO É, SOZINHA, EXCLUSÃO: 940 observações sem negócio "
           "seguem elegíveis dentro do stale fill de uma semana. Painel amplo não é "
           "universo operacional. "
           "S5_sem_atividade_recente retira SOMENTE o critério 13/26 e mantém o resto — "
           "responde se os resultados dependem de exigir negociação em metade das "
           "últimas 26 semanas, sem introduzir limiar novo. Invariante verificada: U0 é "
           "subconjunto de S5. Rendimento: U0 87.851 observações e 346 fundos; S5 89.279 "
           "e 356; painel 162.016 e 502. "
           "INVERSÃO DE CONVENÇÃO dentro de universo.regra: `null` ali significa critério "
           "NÃO APLICADO no cenário, não decisão pendente. O script exige que "
           "janela_atividade_recente_semanas e minimo_semanas_negociadas_recentes sejam "
           "nulos juntos; um só nulo é erro. Campo obrigatório nulo continua sendo "
           "pendência e derruba a execução. "
           "COLINEARIDADE ESPERADA: SEM_PRECO_VALIDO e PRECO_ACIMA_IDADE_MAXIMA marcam "
           "as mesmas 61.989 observações, porque o 03 zera CPULT exatamente quando a "
           "idade passa de painel.stale_fill_max_semanas, hoje igual a "
           "idade_preco_maxima_semanas. Os dois motivos continuam separados no livro: se "
           "os dois parâmetros divergirem, deixam de coincidir. "
           "ELEGIBILIDADE É POR (FII, week), não por fundo: um FII pode ser elegível em "
           "parte do período e não em outra. O parquet leva elegivel, "
           "motivo_inelegibilidade e os COMPONENTES da regra — semanas_negociadas_total, "
           "semanas_negociadas_ultimas_26, idade_preco_semanas —, não só o veredito. "
           "rm01_universo_temporal exige n_funds_eligible por semana, e a RM01 conta; ela "
           "não pode reaplicar a regra, porque reaplicar é decidir de novo. "
           "DOIS livros de exclusão, porque a RM01 tem dois destinos distintos: "
           "05_exclusoes_fundos.csv (FII, stage, included, exclusion_rule, "
           "exclusion_reason, n_semanas_avaliadas) alimenta rm01_exclusoes_fundos, e "
           "05_exclusoes_observacoes.csv (FII, week, stage, rule, reason) alimenta "
           "rm01_exclusoes_observacoes. Registrar só o fundo perde as semanas descartadas "
           "de fundos que permaneceram — a maior parte da perda desta etapa. "
           "05_config_universo.csv é saída NOVA: universo_id, regra, parâmetros efetivos, "
           "n_fundos, n_observacoes, data_min, data_max. LACUNA FECHADA AQUI: a "
           "sensibilidade S5 da RM07 é `universo operacional alternativo`, e a seção 14 da "
           "Arquitetura exige que S4 e S5 sejam identificados por scenario_id com "
           "configuração registrada. Sem universo_id gravado no momento da construção, a "
           "RM07 compara duas execuções sem poder provar em que elas diferem, e "
           "`conclusion_changed` fica sem lastro. O universo_id acompanha o parquet e "
           "chega ao 06, ao 09 e à previsão pela mesma cadeia do scenario_id do 12. "
           "universo.regra PENDENTE no config — o 26/13 do protótipo v11 é PROPOSTA "
           "anotada, não herança automática; com a chave nula o script falha."),

    Script("06", "integrar_macro_financeiro", "Integrar SELIC, CDI, IPCA, IFIX, Ibovespa e dólar",
           "dados", "local",
           ["data/processed/05_universo_operacional.parquet",
            "APIs BCB/SGS, B3 e IBGE", "config/config.yaml"],
           ["data/raw/macro/06_<serie>.json",
            "data/processed/06_painel_macro.parquet",
            "outputs/reports/06_registro_series_macro.csv",
            "outputs/reports/06_ipca_disponibilidade.csv",
            "logs/manifests/06_integrar_macro_financeiro__<run_id>.json"],
           ["07", "08", "09", "10", "11", "RM02", "22"], "pronto",
           "SEIS SÉRIES congeladas em 03/09/2026: SELIC_META (SGS 432, meta do Copom, "
           "não a efetiva 1178, que seria quase colinear com o CDI), CDI (SGS 12, com "
           "D+1 útil conservador do estudo), IPCA (SGS 433), USD_BRL_PTAX_VENDA (SGS 1), "
           "IFIX e IBOV (B3, fechamento diário por índice-ano). "
           "DISPONIBILIDADE DO IPCA RECONSTRUÍDA, não estimada. A série 433 é indexada "
           "pelo mês de REFERÊNCIA e não sabe quando o número foi conhecido. O "
           "06_ipca_disponibilidade.csv liga competência → release → data_divulgacao "
           "com fonte documental: 83 competências de 2010-01 a 2016-11 vindas dos "
           "releases da Agência de Notícias do IBGE e 116 de 2016-12 a 2026-07 do "
           "calendário estruturado — 199 DIVULGADAS. As 12 competências cobertas pelas "
           "duas vias concordam sem uma divergência. Nenhuma fórmula `referência + N "
           "dias` foi usada; a defasagem real varia de 4 a 12 dias e caiu ao longo do "
           "período, o que uma defasagem fixa teria apagado. "
           "AGENDADO NÃO É DIVULGADO: 2026-08 em diante saem com data_divulgacao nula e "
           "data_prevista_divulgacao preenchida, e nunca entram no painel. Previsão "
           "muda; transformá-la em data efetiva seria inventar disponibilidade. "
           "418 fechamentos RETROATIVOS do IFIX anteriores a 2012-09-03 descartados — a "
           "B3 os fornece, mas não eram informação disponível na época. "
           "COLETA EM JANELAS DE 5 ANOS com validação: a API do SGS falha de três "
           "maneiras em janela longa, e duas são silenciosas — 406, HTTP 200 com página "
           "HTML no corpo, e HTTP 200 com 3 registros. O User-Agent tem de ser "
           "exatamente `Mozilla/5.0`; com texto adicional o WAF devolve 406. "
           "NÃO CRIA retorno, diferença, média móvel nem lag: a única composição é a do "
           "CDI, agregação temporal da própria taxa diária. Transformação preditiva é "
           "do 07. Cada série leva `<serie>_data_disponibilidade` no painel, e é dela "
           "que as três invariantes bloqueantes vivem. "
           "As colunas macro são CONSTANTES no corte transversal — iguais para todos os "
           "FIIs na mesma semana. Não explicam ordenação entre fundos e por isso não "
           "sustentam RankIC sozinhas; entram como nível e como interação. Registrar "
           "isso evita a leitura de que um bloco sem ganho em RankIC foi refutado. "
           "Não recorta o universo: consome o 05 e devolve o mesmo painel acrescido das "
           "colunas macro, mantendo a chave (FII, week)."),

    # ------------------------------------------------------------- desenho
    Script("07", "gerar_features_temporais", "Criar lags, médias móveis, volatilidade, momentum e ranks",
           "desenho", "local",
           ["data/processed/06_painel_macro.parquet",
            "data/processed/03_linhagem_variaveis.csv",
            "data/processed/03_registro_preenchimento.parquet",
            "outputs/reports/03_disponibilidade_dai.csv",
            "outputs/reports/05_registro_universo.csv",
            "outputs/reports/06_registro_series_macro.csv", "config/config.yaml"],
           ["data/processed/07_features.parquet",
            "data/processed/07_registro_features.csv",
            "logs/manifests/07_gerar_features_temporais__<run_id>.json"],
           ["09", "10", "14", "15", "RM02", "RM05"], "pronto",
           "DUAS CAMADAS. O 03 alinha D, A e I pela COMPETÊNCIA e preserva o que a "
           "fonte informou — camada auditável. O 07 REALINHA pela data efetiva de "
           "disponibilidade e é a camada que o modelo enxerga. Medido em 03/09: no "
           "painel do 03, 97,3% das células D estão adiantadas em relação à entrega, "
           "com defasagem mediana de 5 semanas. Aplicar `data_disponibilidade > week → "
           "NaN` sobre a série alinhada por referência deixaria 2,4% do bloco D; o "
           "realinhamento as-of preserva 90,4%. A pergunta certa não é `esta célula já "
           "estava entregue?`, é `qual a competência mais recente já entregue nesta "
           "semana?`. A máscara literal continua valendo como TESTE, não como "
           "construção. "
           "A competência escolhida é a de maior DTREF já entregue até t — `cummax` "
           "sobre a ordem de disponibilidade —, não a entrega mais recente: informe "
           "atrasado de competência antiga não pode sobrepor um mais novo já entregue. "
           "Sem entrega documentada nunca é selecionada, e antes da primeira entrega o "
           "valor é NaN. Três invariantes bloqueantes por bloco: fonte disponível até "
           "t, nenhuma competência sem entrega usada, competência selecionada nunca "
           "retrocede. "
           "O 16 SAIU da lista de consumidores em 10/09: a linhagem que ele precisa "
           "passa a vir de 15_linhagem_features_completa.csv, e não daqui. O registro "
           "do 07 cobre as features declaradas diretamente; o 15-I01 mostrou que 72 "
           "features só recebem bloco pelas outras duas camadas da hierarquia de "
           "linhagem. Ler o 07 no 16 deixaria essas 72 sem bloco na persistência. O 07 "
           "continua a ser a origem da linhagem — o que mudou é o ponto da cadeia em "
           "que ela é lida, depois de resolvida. "
           "D_age_weeks, A_age_weeks e I_age_weeks ficam no parquet para AUDITORIA e "
           "não entram como feature — só entrariam se declarados variável. Não há "
           "limite de idade: nenhum parâmetro de staleness para D/A/I foi congelado. "
           "ROTEAMENTO POR BLOCO, não toda transformação para toda variável: C recebe "
           "lag, média móvel, volatilidade, momentum e rank transversal; P recebe lag e "
           "média móvel; D, A e I recebem SOMENTE lag, porque média de informação "
           "carregada entre entregas mede repetição do último informe, não dinâmica "
           "semanal; M recebe lag e média móvel, com volatilidade e momentum apenas nas "
           "séries de NÍVEL (IFIX, IBOV, PTAX) — volatilidade de taxa e de índice não "
           "são a mesma grandeza. "
           "ELEGIBILIDADE DECLARADA, NUNCA INFERIDA DO TIPO. Ser quantitativa não "
           "torna uma coluna candidata: o roteamento COMEÇA por predictive_eligible=1 e "
           "só depois considera bloco, tipo e transformação. Variável candidata sem o "
           "campo derruba a execução — ausência nunca é `true`. A declaração vem de "
           "quem cria a coluna: 03_linhagem_variaveis.csv, 05_registro_universo.csv e "
           "06_registro_series_macro.csv. "
           "FORA DO CONJUNTO PREDITIVO, por decisão de 03/09: idade_preco_semanas e "
           "n_pregoes_semana (audit_quality — o bloco C já traz quantidade e volume, e "
           "mantê-los misturaria informação econômica com a mecânica que forma o U0); "
           "toda contagem e marcação por status de reconciliação do bloco P "
           "(audit_reconciliation — descrevem o PROCESSO de construção e validação da "
           "base, não o estado econômico disponível ao investidor, e permiti-las faria "
           "o modelo aprender características do procedimento de reconciliação); e "
           "todas as colunas de mecânica do universo. Do bloco P permanecem elegíveis "
           "apenas provento_validado_semana e n_proventos_validados_semana. "
           "507 features declaradas — a contagem caiu de 633 depois da separação entre "
           "informação científica e variável de auditoria, e a redução é o resultado "
           "desejado, não perda. Verificação bloqueante: features derivadas de "
           "predictive_eligible=0 = 0. "
           "Nada olha para a frente: shift positivo, rolling "
           "fechando em t e rank transversal dentro da semana. "
           "VOLATILIDADE SOBRE VARIAÇÃO, não sobre nível: desvio-padrão do nível de um "
           "índice ou de uma cotação não é volatilidade — depende da escala e cresce "
           "junto com o próprio nível. Preços do bloco C e as três séries macro de "
           "nível entram como retorno semanal; CQTOT e CVTOT permanecem em nível, "
           "porque retorno de volume é indefinido nas 39,9% de semanas sem negócio e a "
           "dispersão do volume é a grandeza de interesse. O registro declara "
           "base_calculo por feature, para que a distinção não dependa do nome. "
           "CRÍTICO — 07_registro_features.csv é a espinha dorsal da rastreabilidade. "
           "Esquema: feature, source_variable, source_block, transformation, lag, "
           "window_length, availability_rule. A RM02 o consome inteiro em "
           "rm02_features_por_bloco; a RM05 agrega SHAP por bloco a partir dele; a RM04 "
           "liga ganho preditivo a bloco. Sem a linhagem, responder à pergunta "
           "científica vira adivinhar a origem pelo nome da coluna. NENHUMA feature pode "
           "perder a origem — a regra vale por construção, não por conferência posterior. "
           "availability_rule declara quando a feature está disponível sem olhar o "
           "futuro: é a prova anti-vazamento no nível da feature, complementar à do 10. "
           "features.lags e features.janelas_movel PENDENTES no config; o script não "
           "inventa lag nem janela. "
           "A classificação de bloco usada na ablação é a do config, não a inferida aqui: "
           "o código não decide se A e I são um bloco ou dois."),

    Script("08", "definir_targets_horizontes", "Definir targets de retorno, risco, yield e ranking",
           "desenho", "local",
           ["data/processed/06_painel_macro.parquet",
            "data/processed/03_proventos_proveniencia.parquet",
            "config/config.yaml"],
           ["data/processed/08_targets__h<N>.parquet",
            "data/processed/08_registro_targets.csv",
            "outputs/reports/08_cobertura_targets.csv",
            "logs/manifests/08_definir_targets_horizontes__<run_id>.json"],
           ["09", "10", "RM02"], "pronto",
           "CONGELADO em 03/09/2026: horizontes principais 1, 4, 13 e 26 semanas — 13 "
           "e não 12 pelo mesmo motivo das janelas móveis, porque 13 semanas "
           "representam melhor um trimestre numa grade semanal. O 12 do protótipo v11 "
           "não desapareceu: virou o horizonte alternativo S4 da RM07. "
           "PRIMÁRIO retorno_total, holding period, sem presumir reinvestimento: "
           "(P[t+h] - P[t] + proventos elegíveis em (t, t+h]) / P[t]. A janela é ABERTA "
           "à esquerda — comprar no fechamento de t dá direito ao provento cuja data "
           "com cai depois de t. SECUNDÁRIO retorno_preco = P[t+h]/P[t] - 1, que é o "
           "mesmo alvo sem a distribuição: é o contraste que permite verificar se o "
           "ganho informacional sobrevive quando o provento sai do alvo. "
           "AUXILIARES, não alvos de modelagem: yield futuro, risco futuro e ranking "
           "transversal. Multiplicar o experimento 11–17 por cinco famílias inflaria a "
           "multiplicidade inferencial sem responder nada a mais, e o RankIC já é "
           "métrica OOS sobre a previsão contínua — não é preciso treinar modelo de "
           "rank. "
           "PERDA MEDIDA por PROVENTO_NAO_CONFIRMADO, relativa ao retorno de preço: "
           "0,151% em h=1, 0,586% em h=4, 1,178% em h=13 e 1,934% em h=26. Cresce com "
           "o horizonte, como a auditoria de 02/09 previa, e continua pequena — "
           "confirma que preservar e propagar era melhor que excluir fundo. "
           "08_cobertura_targets.csv registra a cobertura por target × horizonte e é a "
           "evidência de que o alvo primário não foi escolhido às cegas. "
           "Esquema de 08_registro_targets.csv: target, horizon, definicao, formula, "
           "unidade, componentes (preco | preco+provento | risco | ranking), "
           "requer_provento, regra_disponibilidade. A RM02 declara target e horizon em "
           "rm02_descritiva_targets e não pode inferir do nome do arquivo o que "
           "`ret_h4` mede nem se ele depende de provento confirmado. "
           "Horizontes PENDENTES no config.yaml — é ESTE script que eles bloqueiam, "
           "não o 03. Aplica `preservar_nao_imputar_propagar_contaminacao_v1`: janela "
           "de retorno total que contenha evento AMBIGUO ou NAO_RESOLVIDO recebe "
           "target_total_return = NA, target_total_return_elegivel = 0 e motivo "
           "PROVENTO_NAO_CONFIRMADO. Não imputa, não assume zero e não exclui o fundo: "
           "retorno de preço e features sem provento seguem utilizáveis. Medido na "
           "auditoria de 02/09: HOSI11 tem 46,3% do valor não confirmado e perderia "
           "0,3% das origens em h=1 contra 8,3% em h=26 — o custo depende do horizonte, "
           "e por isso a regra é aplicada aqui, não no 02c."),

    Script("09", "criar_splits_walk_forward", "Criar janelas walk-forward com embargo por horizonte",
           "desenho", "local",
           ["data/processed/07_features.parquet", "data/processed/08_targets__h<N>.parquet",
            "data/processed/06_painel_macro.parquet", "config/config.yaml"],
           ["data/processed/09_splits_walkforward.parquet",
            "outputs/reports/09_cobertura_splits.csv",
            "logs/manifests/09_criar_splits_walk_forward__<run_id>.json"],
           ["10", "11", "12", "13", "14", "15", "17", "RM01", "RM03"], "pronto",
           "CONGELADO em 03/09/2026: treino mínimo 260 semanas (~5 anos), validação 52, "
           "teste 52 e passo 52 — teste OOS NÃO SOBREPOSTO, com janela de treino "
           "expansiva. passo == teste é invariante bloqueante: várias avaliações quase "
           "repetidas do mesmo período inflariam a multiplicidade sem acrescentar "
           "evidência, e janela móvel mais frequente é sensibilidade, não "
           "especificação. Teste de 26 semanas foi considerado e recusado — dobraria os "
           "treinamentos e fragmentaria a leitura temporal. Treino mínimo NÃO foi "
           "elevado para dar mais cobertura a D/A/I: isso mudaria a pergunta empírica "
           "em silêncio, descartando anos em que mercado, proventos e macro já "
           "existiam. "
           "GEOMETRIA RESULTANTE: 10 janelas em h=1 e h=4, 9 em h=13 e h=26; 520 e 468 "
           "semanas OOS únicas. O primeiro bloco de teste começa em 2016-12-30 para "
           "h=26 — 2010 a 2016 são aquecimento de treino e nunca são testados, "
           "consequência direta do treino mínimo somado ao embargo. Nenhuma janela sem "
           "suporte. "
           "A última janela exige h semanas ALÉM do fim do teste: sem isso o target da "
           "última semana testada não se realiza dentro do painel e a janela nasceria "
           "sem alvo, virando métrica calculada sobre nada no 13. "
           "PRODUTOR ÚNICO DA PARTIÇÃO. Sete scripts a jusante dependem dele e NENHUM "
           "reparticiona: 10 ajusta só no treino que o 09 declarou, 11 e 12 treinam nas "
           "janelas do 09, 13 agrega por elas, 14 exige que todo cenário use as mesmas, 15 "
           "materializa window nos produtos SHAP e 17 pareia por elas. Uma segunda "
           "definição de janela em qualquer um deles invalida a comparação inteira sem "
           "produzir erro visível. "
           "Esquema de 09_splits_walkforward.parquet: window, target, horizon, "
           "train_start, train_end, validation_start, validation_end, test_start, "
           "test_end, embargo_semanas, n_semanas_treino, n_semanas_teste, n_obs_treino, "
           "n_obs_teste. `window` é o identificador estável (j01, j02, …) que aparece em "
           "toda previsão, métrica, valor SHAP e teste estatístico — é a coluna de junção "
           "de metade do pipeline e não pode ser renumerada entre execuções. "
           "EMBARGO POR HORIZONTE, não constante: o target em t olha t+h, então as h "
           "últimas semanas de treino já contêm realização do período de teste. Embargo "
           "menor que o horizonte é vazamento; por isso o embargo é derivado de horizon e "
           "o script falha se alguma janela violar train_end + embargo < test_start. "
           "09_cobertura_splits.csv é saída NOVA (target, horizon, n_obs_elegiveis, "
           "n_obs_treino, n_obs_teste, n_obs_fora_de_janela, motivo, n_fundos, n_semanas, "
           "data_min, data_max). LACUNA FECHADA AQUI: o rm01_fluxo_amostra exige o estágio "
           "final `amostra utilizada na modelagem`, e ele não existe em nenhum artefato de "
           "02 a 05 — observação elegível que cai fora de toda janela, ou que perde o "
           "target pela regra de contaminação do 08, simplesmente não chega ao modelo. Sem "
           "este CSV a RM01 teria de reconstruir a contagem abrindo as matrizes do 10, o "
           "que é cálculo novo na camada científica, e a diferença entre o universo "
           "operacional e a amostra modelada apareceria no artigo sem causa declarada. A "
           "seção 15 da Arquitetura lista os produtores PRINCIPAIS da RM01 (02b–05); o "
           "estágio final vem daqui, e é a única entrada da RM01 fora daquela faixa. "
           "splits.treino_min_semanas, .validacao_semanas, .teste_semanas e .passo_semanas "
           "PENDENTES, e targets.horizontes_principais também — o embargo depende do "
           "horizonte. Com qualquer um nulo o script falha; não há esquema padrão."),

    Script("10", "preprocessar_modelagem", "Imputar, winsorizar e padronizar sem vazamento",
           "desenho", "local",
           ["data/processed/07_features.parquet",
            "data/processed/07_registro_features.csv",
            "data/processed/08_targets__h<N>.parquet",
            "data/processed/09_splits_walkforward.parquet",
            "data/processed/06_painel_macro.parquet",
            "config/config.yaml"],
           ["data/processed/10_matriz__h<H>__j<N>.parquet",
            "data/processed/10_mascara_imputacao__h<H>__j<N>.parquet",
            "data/processed/10_parametros_ajuste.json",
            "outputs/reports/10_features_ativas.csv",
            "logs/manifests/10_preprocessar_modelagem__<run_id>.json"],
           ["11", "12", "14", "15", "RM04", "22"], "pronto",
           "ORDEM CONGELADA em 03/09/2026, e não há outra: selecionar features ativas → "
           "ajustar imputação no treino → imputar → ajustar winsorização no treino → "
           "winsorizar → ajustar padronização no treino → padronizar → transformar "
           "validation e test com os parâmetros já congelados. A padronização vem DEPOIS "
           "da winsorização de propósito: antes, o desvio carregaria o extremo que "
           "acabou de ser cortado. "
           "Mediana e não média na imputação, por causa das caudas pesadas e da "
           "missingness alta. PROIBIDOS: média/mediana global, forward fill adicional "
           "aqui, KNN, MICE, qualquer informação de validation/test e valor vindo de "
           "outra janela. "
           "FEATURE SEM SUPORTE NO TREINO fica INATIVA na janela e vale exatamente 0 "
           "depois da transformação — não é imputada, winsorizada nem padronizada. "
           "Variância zero no treino também inativa. É o caso de D, A e I nas primeiras "
           "janelas: o treino da j01 vai de 2010 a 2014 e esses blocos só começam em "
           "2016/2017. Medido: em h=26, D só ganha suporte na j03 e A e I na j04; duas "
           "janelas não têm NENHUMA feature de D ativa e três não têm de A nem de I. "
           "A RM04 NÃO PODE afirmar que um bloco foi testado numa janela em que nenhuma "
           "feature dele tinha suporte de treino — por isso 10_features_ativas.csv "
           "(split_id, feature, n_train_observado, missing_rate_train, feature_ativa, "
           "motivo_inatividade) é entrada dela, e não relatório de conveniência. "
           "A MÁSCARA DE IMPUTAÇÃO É AUDITORIA, com predictive_eligible=0: o modelo não "
           "deve aprender quais células foram preenchidas. Gravada por split, em "
           "formato largo booleano — o formato longo daria 760 milhões de linhas. "
           "DUAS VERIFICAÇÕES DE VARIÂNCIA, não uma. A primeira olha o TRAIN bruto; a "
           "segunda, o TRAIN já imputado e winsorizado, porque imputar pela mediana e "
           "cortar nos quantis pode colapsar uma variável esparsa que passou na "
           "primeira. Sem a segunda, o 11 receberia coluna constante marcada como "
           "ativa: `VARIANCIA_ZERO_POS_TRANSFORMACAO`. Vale para todos os blocos. "
           "WINSORIZAÇÃO É DECLARADA PELO PRODUTOR, não inferida do nome: a linhagem "
           "traz winsorization_eligible e winsorization_reason, e o 07 os herda para as "
           "features derivadas. n_proventos_validados_semana e suas 9 derivadas saem "
           "com DISCRETE_EVENT_COUNT — a contagem semanal de proventos é zero em mais "
           "de 99,9% das observações, então q0.001 == q0.999 == 0 e o clip zerava a "
           "coluna inteira, destruindo justamente o sinal raro. Ela permanece "
           "predictive_eligible=1: a frequência histórica de distribuições é informação "
           "observável; o que não podia era a transformação apagá-la. "
           "Verificado na execução: 21.273 parâmetros, todos com ajustado_em=train; "
           "média do TRAIN padronizado com |μ| máximo de 6,6e-07 e desvio 1,0; features "
           "inativas exatamente 0; ZERO features ativas constantes chegando ao 11. "
           "Distribuição dos motivos sobre os 47 splits: 21.273 ATIVA (78,17%), 5.083 "
           "SEM_SUPORTE_NO_TREINO (18,68%), 857 VARIANCIA_ZERO (3,15%) e 0 "
           "VARIANCIA_ZERO_POS_TRANSFORMACAO. "
           "CHAVE OBRIGATÓRIA da matriz: FII, week, target, horizon, window, split_role "
           "(train | validation | test), as features e y. As quatro primeiras colunas não "
           "são metadado decorativo — é delas que 11 e 12 copiam FII, week e window para a "
           "previsão. Matriz sem FII e week produz previsão que a RM03 não consegue "
           "consolidar e que o 17 não consegue parear; o dado existe aqui e some para "
           "sempre no primeiro fit. LÊ O 08 porque a matriz precisa do y: sem os targets "
           "não há coluna dependente, e reconstruí-los depois pelo painel duplicaria a "
           "regra de contaminação de provento que só o 08 aplica. "
           "Toda estatística é ajustada SOMENTE na janela de treino declarada pelo 09 — "
           "nunca na validação, nunca no teste, nunca no painel inteiro. "
           "10_parametros_ajuste.json registra window, target, horizon, etapa "
           "(imputacao | winsorizacao | padronizacao), feature, estatistica, valor, "
           "n_treino e o intervalo de datas em que foi ajustada: é a prova auditável do "
           "anti-vazamento e a entrada do teste em tests/. "
           "PARÂMETRO POR FEATURE, nunca conjunto: é isso que permite ao 14 montar cenário "
           "de ablação removendo colunas desta mesma matriz sem reajustar nada e sem "
           "reparticionar — remover uma coluna não altera a padronização das outras. Se o "
           "ajuste dependesse do conjunto de features, cada cenário exigiria um "
           "pré-processamento próprio e a garantia de MESMOS SPLITS do 14 seria falsa. "
           "10_mascara_imputacao.parquet é saída NOVA (FII, week, window, feature, "
           "imputado, metodo, valor_original_ausente): a regra estrutural 12 proíbe que "
           "ausência vire zero em silêncio, e depois do fit o valor imputado é "
           "indistinguível do observado — exatamente o problema que o 03 resolve para "
           "forward fill. Sem a máscara, nem o 22 nem o teste anti-vazamento conseguem "
           "provar o que foi preenchido. "
           "preprocessamento.imputacao, .winsorizacao e .padronizacao PENDENTES no config; "
           "com qualquer uma nula o script falha em vez de escolher média, mediana ou "
           "limite de 1%."),

    # ------------------------------------------------------------- modelagem
    Script("11", "treinar_linhas_referencia", "Treinar baselines: zero, médias, IFIX e lineares",
           "modelagem", "local",
           ["data/processed/10_matriz__h<H>__j<N>.parquet",
            "outputs/reports/10_features_ativas.csv",
            "data/processed/09_splits_walkforward.parquet",
            "data/processed/06_painel_macro.parquet", "config/config.yaml"],
           ["models/11_<modelo>__<target>__h<H>__j<N>.pkl",
            "outputs/predictions/11_pred__<modelo>__<target>__h<H>__j<N>.parquet",
            "outputs/reports/11_auditoria_previsoes.csv",
            "outputs/reports/11_selecao_hiperparametros.csv",
            "outputs/reports/11_diagnostico_ols.csv",
            "outputs/reports/11_candidatos_regularizacao.csv",
            "outputs/reports/11_classificacao_modelos.csv",
            "outputs/reports/11_fallbacks_media_por_fii.csv",
            "logs/manifests/11_treinar_linhas_referencia__<run_id>.json"],
           ["13", "17", "RM03", "S01", "S03", "S06"], "pronto",
           "FECHADO em 04/09/2026. PRIMEIRO SCRIPT DA FASE 2. Consome o corpus congelado da Fase 1 e não o "
           "reconstrói: nenhum passo aqui refaz painel, universo, macro, features, "
           "targets, horizontes, splits ou pré-processamento. As matrizes do 10 entram "
           "como estão. "
           "OITO LINHAS DE REFERÊNCIA: retorno_zero, media_historica_train_global, "
           "media_historica_train_por_fii, ifix, ols, ridge, lasso e elasticnet. A "
           "média histórica foi desdobrada em duas porque são referências diferentes — "
           "uma pergunta se o modelo supera o retorno médio do mercado, a outra se ele "
           "supera a própria história do fundo — e colapsá-las esconderia qual delas o "
           "artigo usou. Ambas recalculadas em CADA janela, só com observações "
           "elegíveis do TRAIN. "
           "Fundo sem suporte no treino NÃO recebe fallback silencioso: a previsão sai "
           "NaN e o fundo vai para 11_fallbacks_media_por_fii.csv. Cair calado na média "
           "global trocaria uma referência por outra sem que nada acusasse. "
           "REFERÊNCIA PRINCIPAL congelada em 03/09/2026: media_historica_train_global. "
           "Não a média por FII — fundo novo ou com pouco histórico geraria cobertura "
           "desigual do próprio benchmark entre observações e janelas, e a referência "
           "deixaria de ser comparável entre elas. Mínimo de 26 observações elegíveis "
           "no TRAIN do fundo para a média por FII. "
           "ifix_lag_h, e não `ifix`: retorno observado do índice em [t-h, t], família "
           "market_momentum, baseline preditivo retrospectivo. O retorno do IFIX em "
           "(t, t+h] NÃO é conhecido em t e não entra aqui; comparar retorno realizado "
           "do FII contra retorno realizado do índice é resultado descritivo da RM03, "
           "nunca previsão OOS do 11. "
           "GRADE DE REGULARIZAÇÃO POR MODELO, não uma lista única, e em DUAS "
           "CONVENÇÕES que não se misturam. O Ridge do scikit-learn minimiza "
           "||y-Xw||² + α||w||² SEM dividir por n, enquanto Lasso e ElasticNet "
           "normalizam a perda por n: um α fixo de Ridge regulariza cada vez menos à "
           "medida que o TRAIN cresce, de ~9 mil observações na j01 a ~66 mil na j09. "
           "Por isso a grade do Ridge é de lambda normalizado, com "
           "alpha_estimador = n_train · lambda_ridge convertido em cada split. "
           "O alpha_estimador do Ridge NÃO é diretamente comparável ao alpha de Lasso "
           "ou ElasticNet: as funções objetivo usam convenções de normalização "
           "diferentes, e `lambda_ridge` é a penalização na função já normalizada pelo "
           "tamanho do TRAIN. Lasso e ElasticNet permanecem relativos a alpha_max = max(|X_train' y_train|) / "
           "(n_train · l1_ratio), calculado SÓ no TRAIN — o alpha absoluto que zera os "
           "coeficientes depende da escala do target, e fixá-lo amarraria a grade a uma "
           "unidade que muda entre targets e horizontes. l1_ratio do ElasticNet é "
           "congelado, nunca implícito. "
           "SELEÇÃO pela menor MSE de VALIDATION; empate vence o mais regularizado "
           "(maior alpha) e, persistindo, a menor complexidade efetiva. O TEST não "
           "desempata. 11_selecao_hiperparametros.csv registra window, target, horizon, "
           "model, alpha, l1_ratio e validation_mse, e sinaliza quando o alpha escolhido "
           "cai no limite da grade — busca possivelmente truncada, que se REPORTA, não "
           "se amplia por conta própria. "
           "COORDINATE DESCENT com max_iter alto e tolerância INTOCADA — relaxar tol "
           "faria o aviso sumir sem que a solução melhorasse. O caminho de alpha é "
           "percorrido do maior para o menor, com warm start dentro da trajetória e "
           "nunca entre janelas, targets, horizontes ou l1_ratio. Convergiu = parou "
           "pelo duality gap, não pelo teto de iterações. CANDIDATO NÃO CONVERGIDO NÃO "
           "PODE SER SELECIONADO, e combinação sem nenhum candidato convergido derruba "
           "a execução. 11_candidatos_regularizacao.csv guarda TODOS os candidatos com "
           "alpha, l1_ratio, n_iter, duality_gap, convergiu, validation_mse e "
           "coeficientes não nulos — é dele que sai a distinção entre resultado "
           "científico legítimo e falha de otimização. "
           "OLS sem seleção de hiperparâmetro e sem escolha de features na VALIDATION; "
           "11_diagnostico_ols.csv registra rank_matrix, condition_number e solver. Em "
           "04/09/2026 o OLS saiu com posto deficiente em 74 dos 94 ajustes e número de "
           "condição mediano de 1,5e18: marcado `diagnostico_numerico_pendente`, "
           "preservado sem alteração até decisão separada. "
           "FEATURE INATIVA NAQUELE SPLIT NÃO ENTRA NO MODELO: a disponibilidade vem de "
           "10_features_ativas.csv e não é reconstruída aqui. D não tem feature ativa "
           "em j01–j02; A e I em j01–j03. "

           "AUDITORIA antes de gravar, com quatro exigências em zero: uso de TEST no "
           "ajuste, chaves duplicadas, previsões fora do split correspondente e "
           "features inativas utilizadas. "
           "LEITURA CIENTÍFICA DO BLOCO LINEAR, fechada em 04/09/2026: "
           "media_historica_train_global é a referência principal; retorno_zero é "
           "baseline adicional competitivo — MSE médio 0,5440 contra 0,5443 da "
           "referência —, e NÃO foi promovido a referência, porque trocá-la depois de "
           "ver o resultado seria escolha pós-resultado. Lasso mostra forte shrinkage, "
           "com solução nula em 47,9% das combinações; ElasticNet segue o mesmo padrão "
           "em 43,6%, preservando poucos coeficientes; Ridge apresenta trajetória "
           "assintótica em direção à referência constante; OLS é diagnóstico numérico, "
           "fora da comparação científica principal. "
           "RIDGE = SHRINKAGE_ASSINTOTICO. Com lambda crescente, o validation_mse "
           "converge para o limite constante e a norma L2 dos coeficientes vai a zero — "
           "de 11,83 em lambda=1e-8 para 3,0e-6 em lambda=1e5. O salto de 1000 para "
           "100000, com 10000 nunca selecionado, decorre do desempate numa região "
           "praticamente plana: a diferença entre os dois é de cerca de 2e-6. NÃO "
           "interpretar lambda=100000 como intensidade economicamente ótima específica, "
           "e NÃO ampliar a grade de novo. Como o Ridge não produz esparsidade, a "
           "contagem relativa de coeficientes relevantes NÃO é resultado — reportar "
           "norma L2, distribuição absoluta dos coeficientes, distância do MSE ao limite "
           "constante e lambda selecionado. "
           "O QUE NÃO SE PODE CONCLUIR: que as 507 features sejam não preditivas. O "
           "resultado sustentado é mais restrito — os modelos lineares avaliados não "
           "extraíram ganho OOS robusto das features em relação à referência histórica "
           "global. A capacidade preditiva não linear só é testada no 12. "
           "Convergência resolvida: 94/94 vencedores convergidos em Lasso e em "
           "ElasticNet, e nenhuma combinação sem candidato convergido. Os 1.293 "
           "candidatos não convergidos, 17,6% do total, são todos extremos descartados "
           "pela trava — o n_iter mediano dos vencedores é 4 no Lasso e 22 no "
           "ElasticNet. "
           "11_classificacao_modelos.csv declara, por modelo, status_modelo e as quatro "
           "admissibilidades — comparação principal, interpretação de coeficientes, "
           "finalista e ablação. É ele que impede o OLS de entrar na seleção de "
           "finalistas, na Fase 3 e na inferência principal da Fase 4. "
           "ESQUEMA OBRIGATÓRIO da previsão, idêntico ao do 12: FII, week, target, "
           "horizon, window, model, scenario, y_true, y_pred. É a unidade que o 17 "
           "pareia para Diebold-Mariano e bootstrap — sem pareamento por observação OOS "
           "não há teste, e agregar antes de gravar destrói essa possibilidade para "
           "sempre. "
           "Cada previsão precisa poder ser ligada à janela do 09 por `window`, com "
           "train/validation/test e embargo recuperáveis a partir dela. "
           "modelos.referencia_principal PENDENTE no config: a RM03 exige "
           "reference_model em rm03_comparacao_referencia, e qual baseline é a "
           "referência do artigo é decisão científica, não do agente."),

    Script("12", "treinar_modelos_arvores", "Treinar RF, ExtraTrees, XGBoost, LightGBM, CatBoost e HistGB",
           "modelagem", "hibrido",
           ["data/processed/10_matriz__h<H>__j<N>.parquet",
            "outputs/reports/10_features_ativas.csv",
            "data/processed/09_splits_walkforward.parquet", "config/config.yaml"],
           ["outputs/reports/12_inputs_remotos_manifest.json",
            "outputs/reports/12_preflight_vast.json",
            "models/12_<modelo>__<target>__h<H>__j<N>.pkl",
            "outputs/predictions/12_pred__<modelo>__<target>__h<H>__j<N>.parquet",
            "outputs/reports/12_candidatos_tuning.csv",
            "outputs/reports/12_selecao_hiperparametros.csv",
            "outputs/reports/12_auditoria_tuning.csv",
            "outputs/reports/12_classificacao_modelos.csv",
            "outputs/reports/12_config_execucao.csv",
            "outputs/reports/12_incidentes.json",
            "logs/manifests/12_treinar_modelos_arvores__<run_id>.json"],
           ["13", "14", "15", "17", "RM03", "RM07", "22", "S01", "S03", "S06"], "pronto",
           "FECHADO em 09/09/2026: 6 famílias, 564 estudos, 6.768 trials previstos e "
           "6.768 completos, 564 refits, 4.004.802 previsões OOS. Auditoria integral "
           "sem erro: 0 estudos incompletos, 0 trials além do orçamento, 0 estudos sem "
           "vencedor, 0 modelos sem previsão, 0 previsões sem modelo, 0 chaves "
           "duplicadas, 0 previsões fora do TEST, 142/142 hashes da Fase 1. "
           "12_inputs_remotos_manifest.json declara o pacote remoto mínimo — 51 "
           "arquivos, 1,29 GB: as 47 matrizes, 10_features_ativas.csv, "
           "09_splits_walkforward.parquet, o config e o requirements. Traz bytes, "
           "sha256 e sha256_fase1 de cada insumo, e é conferido duas vezes: antes do "
           "upload e no runtime remoto. O PACOTE em si vive FORA da árvore do projeto "
           "(/mnt/Ave458-35GB/pacote_remoto_12), porque material de transporte dentro "
           "de outputs/ violaria R2 — o validador acusou isso na primeira tentativa. "
           "AMBIENTE HÍBRIDO, decidido em 04/09/2026. Avell1 em CPU: random_forest, "
           "extra_trees, hist_gradient_boosting, lightgbm (determinístico) e catboost. "
           "Vast.ai em CUDA, RTX 4090: xgboost, e só ele. "
           "A GTX 950M do Avell1 é Maxwell, compute capability SM 50, e o XGBoost 3.4.1 "
           "não é compilado para essa arquitetura — o erro é "
           "`This program was not compiled for SM 50`, não falta de VRAM. NÃO há "
           "fallback do XGBoost para CPU e NÃO se rebaixa a versão da biblioteca para "
           "recuperar suporte à placa. "
           "A divisão é OPERACIONAL e não altera splits, features, targets, horizontes, "
           "janelas, espaços de busca, número de trials, métrica de seleção, seeds nem "
           "a regra TRAIN/VALIDATION/TEST. Mudar de máquina não é mudar de experimento. "
           "A escolha da Vast sobre o Colab não é por desempenho bruto: é por CONTROLE "
           "OPERACIONAL. A execução lá permanece integrada ao fluxo de checkpoints, "
           "manifestos e retomada. Para matrizes de no máximo ~50 mil linhas × 569 "
           "features, os 24 GB da 4090 são folgados; a A100 traz vantagens que este "
           "problema não usa. A A100 do Colab fica como CONTINGÊNCIA declarada — "
           "backend_xgboost_principal=vast_rtx4090, "
           "backend_xgboost_contingencia=colab_a100. "
           "UM ESTUDO NÃO SE DIVIDE ENTRE AMBIENTES: se for preciso migrar por falha "
           "operacional, para-se antes, registra-se a mudança e recomeça-se o estudo "
           "inteiro no novo ambiente. "
           "O ambiente remoto NÃO recebe os 142 artefatos da Fase 1 — recebe apenas o "
           "subconjunto que o XGBoost lê, com 12_inputs_remotos_manifest.json "
           "declarando arquivo, bytes, sha256 e sha256_fase1 de cada insumo. A "
           "conferência acontece duas vezes: antes do upload e no runtime remoto, "
           "contra CONGELAMENTO_FASE1_20260903.json. Nenhuma matriz é regenerada lá e "
           "nenhum script de 00 a 10 roda lá. "
           "12_preflight_vast.json é o PORTÃO do backend remoto, escrito por "
           "tests/preflight_vast_xgboost.py — não por este script, do mesmo modo que "
           "12_inputs_remotos_manifest.json nasce no empacotamento. Fica declarado aqui "
           "porque carrega o prefixo do 12 e é a prova de que a máquina remota foi "
           "aceita antes de qualquer trial: GPU, VRAM, CUDA, versões idênticas às do "
           "Avell1, 51 insumos conferidos por hash e teste de reprodutibilidade com a "
           "tolerância lida ANTES do treino. Em 05/09/2026 a RTX 3090 deu diferença "
           "bit-idêntica entre duas execuções — max_abs_diff = 0,0 — contra tolerância "
           "de 1e-10. O 22 o consome como proveniência. "
           "SERVIÇO PAGO: se a execução exigir nova recarga de créditos, para-se antes "
           "de iniciar a carga completa. Tempo de máquina nunca foi critério científico "
           "neste projeto, e crédito consumido também não é. "
           "LightGBM e CatBoost permanecem em CPU mesmo havendo GPU remota: o "
           "LightGBM só oferece deterministic=true em CPU e o CatBoost declara o treino "
           "em GPU como não determinístico. Disponibilidade de GPU não é razão para "
           "trocar o backend congelado. "
           "Estudos diferentes podem rodar em momentos e máquinas diferentes sem alterar "
           "o desenho, desde que seed, versões, espaço de busca, n_trials, dados e "
           "protocolo permaneçam congelados. O que NÃO se divide é o estudo por dentro: "
           "trials_paralelos_por_estudo = 1, e a sequência do TPE não é alterada. "
           "Mesmo esquema de previsão do 11 — a identidade entre os dois é o que permite "
           "empilhar baselines e árvores num único rm03_previsoes_oos. "
           "scenario_id ESTÁVEL entre execuções: a RM04 cruza ablação com sensibilidades "
           "e a RM07 com robustez; identificador criado a posteriori não garante que os "
           "splits foram os mesmos. 12_config_execucao.csv registra, por scenario_id, os "
           "hiperparâmetros efetivos, a semente e o conjunto de features — é saída NOVA e "
           "existe porque RM04 e RM07 precisam provar que compararam o comparável. "
           "ANTI-VAZAMENTO: o conjunto de teste OOS não participa de escolha de "
           "hiperparâmetro, de feature nem de modelo. O early stopping olha SÓ a "
           "VALIDATION; o refit final roda em TRAIN+VALIDATION sem early stopping, com "
           "n_estimators = best_iteration + 1; a previsão do TEST é gerada uma única "
           "vez, depois do refit. O HistGB roda com early_stopping=False porque o "
           "interno do sklearn separa uma fração aleatória do TRAIN — partição não "
           "declarada no desenho. "
           "UM ESTUDO = model × target × horizon × window: 94 por família, 564 no "
           "total. Orçamento em NÚMERO DE TRIALS, nunca em tempo de execução — RF 8, "
           "ET 8, HistGB 12, LightGBM 16, CatBoost 12, XGBoost 16, somando 5.264 trials "
           "em CPU e 1.504 em CUDA. A seed sai de SHA-256 sobre (seed_base, model, "
           "target, horizon, window); `hash()` do Python é randomizado por processo e "
           "daria seeds diferentes entre execuções e máquinas. "
           "SAMPLER RESSEMEADO POR TRIAL, decidido em 08/09/2026 depois do teste de "
           "retomada. Com um único TPESampler semeado por estudo, o trial k depende do "
           "estado do RNG acumulado no processo: retomar no meio reinicia esse estado e "
           "a sequência diverge da de um estudo nunca interrompido — medido, os 2 "
           "primeiros trials coincidiam e o resto não, com vencedores de MSE 0,006177 e "
           "0,007151 para o MESMO estudo. A reprodutibilidade passaria a depender de "
           "ONDE a execução caiu, e nenhum parâmetro congelado registra isso. Semeando "
           "por SHA-256 de (seed do estudo, índice do trial), a sugestão do trial k "
           "depende só do histórico já gravado e de k — ambos idênticos com ou sem "
           "interrupção. Verificado: estudo interrompido com 1 trial e retomado "
           "reproduz os 16 trials do estudo contínuo, parâmetro a parâmetro. Isto NÃO "
           "altera protocolo congelado algum: seed_base, derivacao_seed=sha256, "
           "n_startup_trials, orçamento, espaços e métrica permanecem os mesmos. "
           "TRAVA DE EXECUÇÃO por storage: dois processos sobre o mesmo banco leem o "
           "mesmo número de trials concluídos e ambos completam o orçamento, deixando o "
           "estudo com MAIS trials do que o congelado — aconteceu no primeiro teste, 18 "
           "num orçamento de 16. Há trava por PID e uma verificação dura que derruba a "
           "execução se os trials processados excederem o orçamento. "
           "RETOMADA: o estado do TPE vive num storage SQLite do Optuna em "
           "logs/estado_12/, com identidade de estudo estável. Estudo com previsão "
           "gravada é pulado; estudo parcial continua do primeiro trial que falta; "
           "trial concluído nunca é repetido. ESTUDO_COMPLETO exige o orçamento "
           "processado E um vencedor admissível. Na Vast o estado científico é "
           "espelhado no Avell1 ao menos a cada estudo concluído, porque a instância é "
           "descartável e o checkpoint não pode viver só dentro dela. "
           "STATUS_TRIAL = RUNNING É REGISTRO OPERACIONAL ABANDONADO, decidido em "
           "09/09/2026. As 6.770 linhas de 12_candidatos_tuning.csv são 6.768 COMPLETE "
           "mais 2 RUNNING, resíduo das duas interrupções do processo no avell1 — o "
           "relançamento com stdout sem buffer e o encerramento para migrar de "
           "máquina. As duas linhas NÃO SÃO APAGADAS: elas são a prova de que a "
           "interrupção ocorreu e de que a retomada não repetiu trial concluído. Mas "
           "RUNNING não é trial válido: não conta para o orçamento congelado, não "
           "entra em seleção de hiperparâmetro, não entra em contagem científica e não "
           "entra em métrica alguma. Todo consumidor — 13, 17, RM03 — filtra por "
           "status_trial == COMPLETE antes de qualquer agregação. Os dois estudos "
           "afetados têm os 8 trials COMPLETE que o protocolo exige. "
           "12_candidatos_tuning.csv guarda TODOS os trials, inclusive os falhos, com "
           "parâmetros, validation_mse, best_iteration, tempo_fit, backend, "
           "status_trial e motivo_falha — trial descartado em silêncio apagaria a "
           "prova de que o orçamento foi cumprido. 12_selecao_hiperparametros.csv traz "
           "o vencedor por estudo; 12_auditoria_tuning.csv, as contagens por estudo; "
           "12_classificacao_modelos.csv, status_modelo e as quatro admissibilidades, "
           "no mesmo esquema do 11_classificacao_modelos.csv. "
           "SEMÂNTICA DE best_iteration DIFERE ENTRE AS BIBLIOTECAS, medido em "
           "08/09/2026 contra o número de árvores guardadas no booster: XGBoost e "
           "CatBoost expõem ÍNDICE 0-based (best=40 → 41 árvores; best=61 → "
           "tree_count_=62), e o refit usa best+1; o LightGBM expõe QUANTIDADE de "
           "boosting rounds (best_iteration_=44 → 44 árvores), porque o early "
           "stopping grava `earlyStopException.best_iteration + 1`, e o refit usa o "
           "próprio atributo. Somar 1 no LightGBM entregaria uma árvore a mais do que "
           "o modelo que a VALIDATION selecionou. A regra congelada — refit com o "
           "modelo validado inteiro — é a mesma; o que muda é como cada API a "
           "expressa. Há TRAVA antes do primeiro trial do LightGBM que mede "
           "best_iteration_, num_trees() do booster e o n_estimators do refit e exige "
           "os três iguais, derrubando a execução antes de qualquer previsão de TEST "
           "se uma atualização de biblioteca mudar a convenção. "
           "12_incidentes.json registra as ocorrências e o que cada uma afetou. "
           "12-I01, metadado: `melhor.user_attrs.get(\"best_iteration\", -1) or -1` "
           "transformava um best_iteration legítimo de 0 em -1, porque zero é falso "
           "em Python — e 0 é o valor mais comum, 204 dos 608 primeiros trials do "
           "XGBoost. Efeito científico nenhum: o refit usa max(best+1, 1), e -1 e 0 "
           "dão a mesma árvore única; 0 modelos e 0 previsões afetados. Corrigido por "
           "RECONSTRUÇÃO DETERMINÍSTICA de 12_selecao_hiperparametros.csv a partir de "
           "12_candidatos_tuning.csv com chave trial_vencedor — correção linha a linha "
           "acertaria só os casos que alguém procurou. O arquivo substituído tem o "
           "SHA-256 registrado e a cópia preservada em archive/. NUNCA usar `or` para "
           "atributo em que 0 é valor válido. "
           "12-I02, semântica de API: o +1 indevido no LightGBM. Detectado ANTES da "
           "execução da família — 0 modelos e 0 previsões afetados. "
           "NÃO INTERPRETAR DURANTE A EXECUÇÃO: best_iteration = 0 é registrado e a "
           "distribuição só é lida depois das 94 janelas da família; não se força "
           "número mínimo de árvores. Seleção em extremo de grade é reportada como "
           "frequência de limite inferior/superior por hiperparâmetro — ampliar espaço "
           "de busca é decisão de auditoria, jamais reação automática. "
           "protocolo_tuning PENDENTE no config; sem ele o script não escolhe "
           "hiperparâmetro por conta própria."),

    Script("13", "avaliar_previsoes_oos", "Avaliar MAE, MSE, RMSE, R²_OOS, acerto direcional e RankIC",
           "modelagem", "local",
           ["outputs/predictions/11_*.parquet", "outputs/predictions/12_*.parquet",
            "outputs/reports/11_classificacao_modelos.csv",
            "outputs/reports/12_classificacao_modelos.csv",
            "data/processed/09_splits_walkforward.parquet", "config/config.yaml"],
           ["outputs/reports/13_metricas_oos.parquet",
            "outputs/reports/13_rankic_semanal.parquet",
            "outputs/reports/13_definicao_metricas.csv",
            "outputs/reports/13_incidentes.json",
            "logs/manifests/13_avaliar_previsoes_oos__<run_id>.json"],
           ["14", "17", "22", "RM03", "RM04", "S01", "S02", "S03"], "pronto",
           "Esquemas mínimos — 13_metricas_oos: target, horizon, window, model, "
           "scenario, metric, value, n_obs. 13_rankic_semanal: week, target, horizon, "
           "window, model, rankic, n_funds. "
           "LACUNA FECHADA AQUI: 13_definicao_metricas.csv é saída NOVA, com metric, "
           "direcao_favoravel (maior_melhor | menor_melhor), definicao e n_minimo. A "
           "RM03 precisa da coluna `better` e a RM04 do sentido do ganho; sem esta "
           "tabela, cada consumidor reescreveria a convenção de que redução é boa para "
           "MAE/RMSE e aumento é bom para R²_OOS, RankIC e acerto direcional. Convenção "
           "científica repetida em três lugares diverge em algum deles. "
           "n_obs é OBRIGATÓRIO em toda métrica: quantas previsões OOS sustentam o "
           "número. A RM03 declara isso e não pode reconstruí-lo depois da agregação. "
           "RankIC é transversal POR SEMANA quando a pergunta envolve ordenação relativa "
           "entre FIIs; a série semanal intermediária é preservada e a agregação "
           "temporal nunca a substitui. "
           "Não retreina nada: lê previsões já produzidas por 11 e 12. "
           "CONVENÇÕES CONGELADAS em 09/09/2026: rankic_metodo spearman, "
           "rankic_minimo_fundos 10, n_minimo_por_metrica 30 e "
           "acerto_direcional_tratamento_zero excluir_zeros. A consequência para o "
           "baseline retorno_zero é INTENCIONAL — y_pred = 0 em toda observação o "
           "deixa sem suporte direcional, com status "
           "SEM_SUPORTE_APOS_EXCLUSAO_ZERO, em vez de receber 0% ou 100% de acerto "
           "por convenção arbitrária. "
           "O SUPORTE É DEFINIDO ANTES DO CÁLCULO e nunca delegado à nan_policy da "
           "biblioteca: escalares exigem y_true e y_pred finitos; o acerto "
           "direcional acrescenta y_true != 0 e y_pred != 0; o RankIC semanal exige "
           "pares finitos, 10 fundos e variância transversal positiva nos dois "
           "lados. Convenção de biblioteca não é definição científica. "
           "DUAS COBERTURAS, NUNCA MISTURADAS: cobertura_absoluta = "
           "n_obs_utilizaveis / n_obs_test_elegiveis responde quanto do TEST "
           "elegível o modelo cobre; cobertura_comum_relativa = "
           "n_obs_suporte_comum / n_obs_suporte_proprio responde quanto do próprio "
           "suporte sobrevive ao pareamento. media_historica_train_por_fii tem "
           "cobertura_absoluta média 0,6135 e cobertura_comum_relativa 1,0 — os dois "
           "números respondem perguntas diferentes, e a coluna única "
           "cobertura_relativa da primeira versão dava 1,0 para um modelo que cobre "
           "61% do TEST. "
           "13_incidentes.json registra 13-I01 a 13-I04, os quatro defeitos de "
           "09/09/2026, todos resolvidos SOMENTE no 13: RankIC sem filtrar pares "
           "finitos, que dava 4.888 de 4.888 semanas falsamente indefinidas para a "
           "média por FII; cobertura confundida; valor NaN com status OK em 752 "
           "células; e o pior, NaN de y_pred entrando no acerto direcional e sendo "
           "CONTADO COMO ERRO em 265.015 observações, produzindo número plausível e "
           "errado. Nenhum afetou 11 ou 12, e nenhum exigiu retreinamento. "
           "PARA A RM03: o suporte comum aos 14 modelos é a camada mais "
           "conservadora e fica limitado a ~61% dos elegíveis pela média por FII. "
           "Para comparar modelos de cobertura integral entre si, o suporte próprio "
           "já é pareado, e cobertura_absoluta permite verificar isso célula a "
           "célula em vez de presumir."),

    Script("14", "testar_ablation_blocos", "Medir o ganho incremental de cada bloco informacional",
           "modelagem", "colab",
           ["data/processed/10_matriz__h<H>__j<N>.parquet",
            "data/processed/09_splits_walkforward.parquet",
            "data/processed/07_registro_features.csv",
            "outputs/reports/10_features_ativas.csv",
            "outputs/reports/02_validacao_blocos.csv",
            "outputs/reports/12_selecao_hiperparametros.csv",
            "outputs/predictions/12_pred__<modelo>__<target>__h<H>__j<N>.parquet",
            "outputs/reports/13_metricas_oos.parquet",
            "outputs/reports/13_definicao_metricas.csv",
            "outputs/reports/12_config_execucao.csv",
            "config/config.yaml"],
           ["outputs/predictions/14_pred__<cenario>__<target>__h<H>__j<N>.parquet",
            "outputs/reports/14_selecao_modelo_portador.csv",
            "outputs/reports/14_definicao_cenarios.csv",
            "outputs/reports/14_disponibilidade_blocos.csv",
            "outputs/reports/14_metricas_ablation.parquet",
            "outputs/reports/14_contrastes_blocos.parquet",
            "outputs/reports/14_auditoria_ablation.csv",
            "outputs/reports/14_incidentes.json",
            "logs/manifests/14_testar_ablation_blocos__<run_id>.json"],
           ["RM04", "22", "S04"], "pronto",
           "ESTE script alimenta a pergunta científica central do mestrado: quais blocos "
           "informacionais melhoram a previsão fora da amostra. A RM04 apenas consolida. "
           "Esquemas mínimos — 14_cenarios_ablacao: scenario, uma coluna por bloco da "
           "taxonomia congelada, description. 14_ablacao_metricas: scenario, target, "
           "horizon, window, model, metric, value, n_obs. "
           "COMPARAÇÃO CONTROLADA, três garantias que nascem aqui e não podem ser "
           "verificadas depois: (1) MESMOS SPLITS — todo cenário usa o 09 sem "
           "reparticionar, e o script falha se algum cenário divergir; (2) MESMAS "
           "OBSERVAÇÕES OOS — o ganho é medido sobre o conjunto pareado, nunca sobre "
           "amostras de tamanhos diferentes; (3) DIREÇÃO DA MÉTRICA vem de "
           "13_definicao_metricas.csv, não de convenção reescrita aqui ou na RM04. "
           "14_pareamento_cenarios.csv é saída NOVA e existe por causa de (1) e (2): "
           "registra, por par de cenários comparado, o conjunto de janelas, o n pareado "
           "e o n descartado por não existir nos dois lados. Sem isso a RM04 teria de "
           "reconstruir o pareamento a partir das previsões — e um ganho medido sobre "
           "observações diferentes é ganho inventado. "
           "DUAS PERSPECTIVAS obrigatórias: adição (base versus base+bloco) e remoção "
           "(full versus full−bloco), identificadas em comparison_type, para que o "
           "resultado não dependa da ordem de inclusão. "
           "Resultado negativo é preservado: bloco sem ganho ou com perda entra no CSV "
           "como qualquer outro. "
           "ablacao.taxonomia PENDENTE no config — agrupar ou separar A e I é decisão "
           "científica do projeto. Com taxonomia nula o script falha; não há default."),

    # ------------------------------------------------------------- explicação
    Script("15", "explicabilidade_shap", "Calcular SHAP global, temporal e por horizonte",
           "explicacao", "colab",
           ["models/12_*.pkl", "data/processed/10_matriz__h<H>__j<N>.parquet",
            "data/processed/07_registro_features.csv",
            "data/processed/09_splits_walkforward.parquet"],
           ["outputs/reports/15_shap_valores/15_shap_valores__<familia>__<target>__h<H>__<janela>.parquet",
            "outputs/reports/15_shap_valores_manifest.csv",
            "outputs/reports/15_linhagem_features_completa.csv",
            "outputs/reports/15_incidentes.json",
            "outputs/reports/15_shap_global.parquet",
            "outputs/reports/15_shap_janela.parquet",
            "outputs/reports/15_shap_sinal.parquet",
            "logs/manifests/15_explicabilidade_shap__<run_id>.json"],
           ["16", "22", "RM05", "S04"], "pendente",
           "Esquemas mínimos exigidos pela RM05 — 15_shap_global: target, horizon, "
           "model, feature, source_variable, source_block, mean_abs_shap, mean_shap, "
           "rank, n_obs. 15_shap_janela: os mesmos mais window. 15_shap_sinal: target, "
           "horizon, window, model, feature, mean_shap, median_shap, positive_share, "
           "negative_share, dominant_sign. "
           "15_shap_valores é UM produto lógico materializado como DATASET PARTICIONADO em 282 Parquet WIDE, um por família × target × horizonte × janela, sob outputs/reports/15_shap_valores/. São 1,04e9 valores SHAP: 4,2 GB em float32 matricial contra 20,9 GB em formato longo, que quintuplicaria o armazenamento sem acrescentar conteúdo científico. O layout físico não estava congelado antes — é especificação de materialização, não mudança científica. Cada partição grava as CHAVES CANÔNICAS da observação (FII, week), não a posição 0..N-1, para que a auditoria prove observação SHAP ↔ observação da previsão ↔ observação do TEST sem depender da ordem física das linhas. As colunas SHAP seguem EXATAMENTE a ordem das features do modelo, e grava-se feature_order_hash além do feature_hash: hash de conjunto não detecta permutação. dtype float32 quando o backend produz nessa precisão, sem promoção artificial. 15_shap_valores_manifest.csv traz uma linha por partição com sha256, bytes, contagens, hashes de feature e de ordem, backend e o resultado da aditividade. Os AGREGADOS são o que o 16 consome: 15_shap_global e 15_shap_janela contêm tudo para Jaccard, rankings, persistência e sinal em K=10, 20 e 50, e o 16 NÃO relê os 4,2 GB. O bruto permanece para auditoria de aditividade e de agregação, reprodução de rankings, checagem de observação específica e o 22. Há RECONCILIAÇÃO obrigatória bruto↔agregado: mean(|SHAP|) por feature recalculado do bruto tem de bater com 15_shap_janela, provando que o agregado consumido pelo 16 deriva mesmo dos valores materializados. LINHAGEM OBRIGATÓRIA: feature -> source_variable -> source_block vem do "
           "07_registro_features.csv e é propagada em TODO produto. Sem ela a RM05 não "
           "agrega SHAP por bloco e a RM04 não liga ganho preditivo a bloco — a pergunta "
           "científica do mestrado fica sem resposta, e adivinhar o bloco pelo nome da "
           "feature não é resposta. "
           "A RM05 também produz rm05_shap_bloco (sum_abs_shap, share_abs_shap por "
           "bloco): é agregação dos valores individuais, permitida na camada RM porque "
           "não é resultado inferencial novo; mas depende de source_block chegar aqui. "
           "FINALISTAS CONGELADOS em 09/09/2026, ex ante: xgboost, catboost e lightgbm, "
           "conjunto GLOBAL de três famílias escolhido SÓ pela VALIDATION do 12. "
           "TEST, 13_metricas_oos e a inferência do 17 são PROIBIDOS na seleção — "
           "selecionar pelo TEST e depois testar no mesmo TEST é circular, e o 17 "
           "deve testar uma seleção definida, nunca criar retrospectivamente o "
           "conjunto que depois será explicado. Três e não um porque a VALIDATION "
           "separa o grupo de três das demais (mean_rank 1,96/2,26/2,31 contra 4,45 "
           "do quarto) mas não separa os três entre si; com três, o 15 responde se a "
           "explicação é coerente também ENTRE arquiteturas de boosting competitivas, "
           "e divergência entre elas também é resultado. São ainda as três mais "
           "baratas para SHAP: 26 a 85 MB de modelos contra 4 a 7 GB das florestas. "
           "SHAP é associação com a previsão do modelo, NUNCA evidência causal — a "
           "restrição vale desde a nomenclatura das colunas. "
           "15_shap_valores guarda o valor por observação: é dele que sai qualquer "
           "reagregação futura sem recalcular SHAP, que roda em Colab e é caro."),

    Script("16", "estabilidade_explicativa", "Calcular Jaccard, correlação de rankings e consistência de sinal",
           "explicacao", "local",
           ["outputs/reports/15_shap_global.parquet",
            "outputs/reports/15_shap_janela.parquet",
            "outputs/reports/15_shap_valores_manifest.csv",
            "outputs/reports/15_linhagem_features_completa.csv",
            "outputs/reports/15_incidentes.json",
            "config/config.yaml"],
           ["outputs/reports/16_jaccard.parquet",
            "outputs/reports/16_correlacao_rankings.parquet",
            "outputs/reports/16_estabilidade_sinal.parquet",
            "outputs/reports/16_persistencia_features.parquet",
            "outputs/reports/16_incidentes.json",
            "logs/manifests/16_estabilidade_explicativa__<run_id>.json"],
           ["22", "RM06", "S05"], "pendente",
           "Esquemas mínimos exigidos pela RM06 — 16_jaccard: target, horizon, model, "
           "window_a, window_b, k, jaccard. 16_correlacao_rankings: os mesmos mais "
           "method e correlation. 16_estabilidade_sinal: target, horizon, model, "
           "feature, n_windows, n_positive, n_negative, dominant_sign, sign_consistency. "
           "16_persistencia_features: target, horizon, model, feature, source_block, k, "
           "n_windows, n_top_k, persistence_rate. "
           "LACUNA FECHADA AQUI: a RM06 exige source_block na persistência e o 15 não é "
           "obrigado a propagá-lo em todos os produtos. A fonte de linhagem do 16 é "
           "15_linhagem_features_completa.csv, NÃO 07_registro_features.csv como estava "
           "declarado antes: o registro do 07 só cobre as features declaradas "
           "diretamente, e o 15-I01 mostrou que 72 features exigiam as outras duas "
           "camadas da hierarquia (nível agregado do 07 e catálogo declarativo de "
           "blocos). Ler o 07 aqui deixaria essas 72 sem bloco. Reconstruir bloco por "
           "nome de feature na camada RM quebraria a linhagem que o projeto inteiro "
           "existe para manter. "
           "COBERTURA CONFERIDA POR DUAS FONTES: o metadado gravado no 15_shap_global e "
           "a contagem derivada de 15_shap_valores_manifest.csv precisam coincidir; "
           "divergência interrompe o script antes de qualquer cálculo. O 15-I02 é "
           "HERDADO de 15_incidentes.json, não redescoberto pelo 16 — as janelas que o "
           "16 marca sem SHAP admissível têm de ser exatamente as que o 15 registrou. "
           "16_persistencia_features é saída NOVA: sem ela a RM06 teria de calcular "
           "persistência, e a camada científica não faz cálculo novo. "
           "explicabilidade.top_k CONGELADO em 20, com sensibilidades 10 e 50. K FIXO: conjunto de tamanho variável contamina o próprio Jaccard, que depende do tamanho dos conjuntos comparados — K proporcional daria 22 features numa célula e 57 noutra, e a estabilidade deixaria de ser comparável. K fixo DENTRO de cada análise: Jaccard de K=10 só se compara com K=10, nunca agregado com os outros. Empate exatamente no corte desempata pela identificação canônica da feature, para o conjunto ter exatamente K elementos. top_k NÃO seleciona feature do modelo, NÃO retreina e NÃO altera previsão. As sensibilidades não servem para escolher depois o resultado mais conveniente: a interpretação principal é K=20. "
           "dele; com top_k nulo o script falha em vez de assumir 10 ou 20. "
           "Pares de janela (window_a, window_b) exigem os splits do 09 já materializados "
           "nos produtos do 15; o 16 não redefine janela. "
           "16-I01 — TRÊS SUPORTES, NUNCA MISTURADOS: n_janelas_esperadas_celula (todas "
           "as janelas previstas), n_janelas_validas_celula (as com SHAP admissível) e "
           "n_janelas_elegiveis_feature (entre as válidas, as que contêm a feature "
           "ativa). O denominador da persistência é o TERCEIRO: feature ativa em 3 das 8 "
           "janelas válidas e no top-K nas 3 tem persistência 3/3 = 1, não 3/8, porque "
           "indisponibilidade não é instabilidade. Os três números são gravados lado a "
           "lado para a RM06 poder distinguir estabilidade de cobertura. "
           "AUSÊNCIA NÃO É SINAL ZERO: n_positive + n_negative + n_zero soma "
           "n_janelas_elegiveis_feature, e janela em que a feature não estava ativa não "
           "entra em nenhum dos três. Par que envolve janela sem SHAP admissível "
           "permanece como linha com NaN e status SHAP_NAO_ADMISSIVEL_ADITIVIDADE — não "
           "é apagado, não vira zero e não é imputado. "
           "Spearman roda sobre o UNIVERSO COMUM de features PRESENTES nas duas "
           "janelas, sem rank artificial para ausente e com empate tratado por posto "
           "médio. O estimando NÃO se restringe às features utilizadas: isso mediria "
           "concordância condicional a ter sido usada, que é outra pergunta. Quatro "
           "estados disjuntos, porque as causas são disjuntas — ESTIMAVEL, "
           "SHAP_NAO_ADMISSIVEL_ADITIVIDADE, SUPORTE_COMUM_INSUFICIENTE "
           "(n_features_comuns < 2) e RANKING_CONSTANTE (comum >= 2 e variância nula "
           "num dos lados, com ranking_constante_em A|B|AMBAS). Cardinalidade diferente "
           "entre janelas não implica, por si só, suporte comum menor que dois, e a "
           "causa não se presume: cada linha grava n_features_comuns e o motivo exato. "
           "16-I02 — O ZERO DO SHAP TEM DOIS PAPÉIS, e confundi-los era o defeito. No "
           "DENOMINADOR, mean_abs_shap = 0 é informação sobre o comportamento do "
           "modelo: a feature estava disponível e não foi usada, e continua elegível. "
           "Trocar o denominador para janelas com SHAP não nulo transformaria "
           "utilização rara em persistência perfeita — feature presente em 8 janelas e "
           "usada em 1 teria 1/1, não 1/8. No NUMERADOR, mean_abs_shap = 0 é "
           "importância global nula naquela janela; promovê-la às K mais importantes só "
           "para completar K posições inventa importância que o dado não contém e faz o "
           "Jaccard medir ordem alfabética. Daí k_effective = min(K, features com "
           "mean_abs_shap > 0), com comparação EXATA com zero — nenhum epsilon, nenhum "
           "limiar numérico novo. O desempate canônico vale só entre candidatas "
           "positivas empatadas. Cada linha do Jaccard grava k_requested, k_effective_a, "
           "k_effective_b, n_nonzero_a e n_nonzero_b; dois conjuntos vazios dão NaN com "
           "TOPK_INDEFINIDO_SEM_ATRIBUICAO, nunca J = 1, porque duas janelas em que o "
           "modelo não atribuiu importância a nada não concordam perfeitamente. "
           "No SINAL, sinal indefinido não é uma terceira direção ao lado de positivo e "
           "negativo: a consistência passa a ter denominador n_sign_defined e, sem sinal "
           "definido, é NaN com SEM_SINAL_DIRECIONAL. cobertura_sinal = n_sign_defined / "
           "n_janelas_elegiveis_feature separa `o modelo usou pouco` de `usou de forma "
           "inconsistente`, que antes produziam o mesmo número. "
           "O defeito passou por TODOS os portões estruturais da primeira corrida "
           "integral — contagens, intervalos e chaves fechavam — e por isso as "
           "regressões estão em tests/test_estabilidade_16.py, não só na auditoria."),

    Script("17", "testes_estatisticos_previsao", "Aplicar Diebold-Mariano, Newey-West e bootstrap",
           "explicacao", "local",
           ["outputs/predictions/11_*.parquet", "outputs/predictions/12_*.parquet",
            "outputs/reports/11_classificacao_modelos.csv",
            "outputs/reports/12_classificacao_modelos.csv",
            "outputs/reports/13_metricas_oos.parquet",
            "data/processed/09_splits_walkforward.parquet",
            "config/config.yaml"],
           ["outputs/reports/17_diebold_mariano.parquet",
            "outputs/reports/17_newey_west.parquet",
            "outputs/reports/17_bootstrap.parquet",
            "outputs/reports/17_familias_hipoteses.csv",
            "logs/manifests/17_testes_estatisticos_previsao__<run_id>.json"],
           ["RM06"], "pendente",
           "TODA a inferência nasce aqui: statistic, p_value, p_adjusted e IC. A RM06 "
           "consolida, nunca recalcula. Esquemas mínimos exigidos pela RM06 — "
           "17_diebold_mariano: target, horizon, model_a, model_b, loss, statistic, "
           "p_value, p_adjusted, decision, n_obs. 17_newey_west: target, horizon, "
           "comparison, estimate, std_error, statistic, p_value, p_adjusted, n_obs. "
           "17_bootstrap: target, horizon, comparison, metric, estimate, ci_lower, "
           "ci_upper, confidence_level, bootstrap_method, n_replications, n_obs. "
           "Os três carregam também correction_method, correction_family_id e alpha "
           "nas PRÓPRIAS LINHAS, não só no manifesto: auditar p_adjusted exige saber a "
           "família sem abrir outro arquivo. "
           "EXECUÇÃO EM CINCO FASES, nesta ordem: (1) carregar todas as comparações "
           "elegíveis; (2) executar os testes individuais; (3) formar as famílias de "
           "hipóteses conforme config; (4) aplicar a correção múltipla dentro de cada "
           "família; (5) gravar. É PROIBIDO o fluxo testa-ajusta-grava por par, porque "
           "p_adjusted depende do conjunto a que a hipótese pertence — corrigir antes "
           "de conhecer a família produz número errado com aparência de certo. "
           "17_familias_hipoteses.csv declara a composição de cada família, para que a "
           "correção seja reproduzível sem reexecutar. "
           "DESENHO INFERENCIAL CONGELADO em 09/09/2026. ESCOPO "
           "contra_referencia_principal: 12 modelos admissíveis não-referência × 2 "
           "targets × 5 horizontes = 120 hipóteses primárias. Todos-contra-todos "
           "daria 780 e responderia uma pergunta mais ampla que o artigo não faz, "
           "inflando a multiplicidade sem função central; comparações "
           "modelo-contra-modelo ficam DESCRITIVAS na RM03, e inferência par-a-par "
           "entre finalistas, se vier a ser necessária, será família SECUNDÁRIA "
           "declarada em separado. "
           "UNIDADE TEMPORAL É A SEMANA, não a linha FII×semana. Para cada modelo × "
           "referência × target × horizonte monta-se d_t = média transversal entre "
           "FIIs da diferença de perdas quadráticas, no suporte PAREADO daquela "
           "semana, e só então se concatenam cronologicamente as janelas OOS, com "
           "semana duplicada = 0 e ordem temporal estrita. Aplicar DM às centenas de "
           "milhares de linhas como se fossem uma série temporal seria "
           "PSEUDORREPLICAÇÃO: milhares de observações tratadas como temporalmente "
           "independentes. "
           "DM na variante Harvey-Leybourne-Newbold como PRINCIPAL, DM sem correção "
           "como diagnóstico — retornos multi-horizonte se sobrepõem e induzem "
           "autocorrelação no diferencial. Newey-West com kernel Bartlett e lag com "
           "piso horizonte-1, nunca implícito. "
           "Holm com família target_x_horizonte: 10 famílias de 12 hipóteses. Holm "
           "controla FWER como Bonferroni, é uniformemente mais poderoso e não exige "
           "independência; target_x_horizonte porque as afirmações do artigo são POR "
           "HORIZONTE, e juntar horizontes numa família única corrigiria uma "
           "afirmação com evidência de outra pergunta. "
           "Stationary bootstrap sobre a série semanal d_t, NUNCA sobre linhas "
           "FII×semana, com comprimento de bloco por seleção automática de "
           "Politis-White, piso no horizonte, falha do seletor caindo para o piso e "
           "sendo REGISTRADA; 10.000 réplicas, confiança 0,95. A autocorrelação de "
           "d_t é AUDITADA e reportada, não presumida: dependência forte pode "
           "prejudicar o comportamento do DM, e o teste não se aplica mecanicamente. "
           "Com qualquer decisão de inferência nula, roda em modo diagnóstico e NÃO "
           "declara p_adjusted. Os testes comparam previsões PAREADAS nas mesmas unidades OOS; "
           "daí a dependência do 09, que define as janelas."),

    # ------------------------------------------------------------- científica
    # ----------------------------------------------------------------------
    # CAMADA SECUNDÁRIA DA FASE 5 — aberta em 10/09/2026, DEPOIS do
    # fechamento formal da Fase 4 (archive/CONGELAMENTO_FASE4_20260910.json).
    #
    # PÓS-HOC E SECUNDÁRIA: nada aqui foi pré-especificado antes de ver os
    # resultados da Fase 4, e o artigo tem de dizer isso. Não reabre as Fases
    # 1 a 4, não sobrescreve produto delas e não treina modelo novo — consome
    # apenas previsões, ablations, SHAP e métricas já congelados.
    #
    # A ordem única está na seção 21 de "Especificação metodológica para
    # construção dos resultados.md"; as decisões pendentes vivem em
    # config/protocolo_fase5_secundaria.yaml como null.
    # ----------------------------------------------------------------------

    Script("S00", "matriz_literatura_protocolos", "Congelar a matriz de literatura da camada secundária",
           "explicacao", "local",
           ["cinco PDFs de literatura", "resumo estruturado de Cohen et al."],
           ["outputs/reports/fase5_matriz_literatura_protocolos.csv",
            "outputs/reports/S00_incidentes.json",
            "logs/manifests/S00_matriz_literatura_protocolos__<run_id>.json"],
           ["S06", "S03", "RM07"], "pronto",
           "ETAPA 0: nenhum Sxx pode rodar antes de o SHA-256 desta matriz estar "
           "registrado. Formato LONGO, uma linha por (artigo, elemento), porque o "
           "estado de harmonização é propriedade do ELEMENTO e não do artigo — "
           "misturar os dois é o que produz afirmações de comparabilidade que o dado "
           "não sustenta. Quatro estados: REPRODUZIVEL_EXATAMENTE, "
           "REPRODUZIVEL_PARCIALMENTE, NAO_HARMONIZAVEL, INFORMACAO_INSUFICIENTE. "
           "LACUNA NÃO SE COMPLETA POR CONHECIMENTO GERAL: INFORMACAO_INSUFICIENTE é "
           "resposta válida e preferível a uma inferência plausível. "
           "SEIS TRABALHOS: cinco com documento primário lido e Cohen et al. sob "
           "regime especial — resumo estruturado fornecido pelo usuário, documento "
           "primário indisponível, extração restrita ao conteúdo explícito. Cohen NÃO "
           "bloqueia o fechamento da matriz e NÃO entra no S06, porque o protocolo de "
           "avaliação completo é desconhecido; usá-lo lá inventaria a harmonização. "
           "O nome do artefato NÃO carrega o prefixo do script porque ele pertence à "
           "CAMADA, não a um Sxx: é insumo compartilhado de S01 a S06. Exceção "
           "declarada em tests/test_pipeline_dependency_contract.py."),


    Script("S03", "decomposicao_previsibilidade", "Decompor o MSE em nível, dispersão e ordenação",
           "explicacao", "local",
           ["outputs/predictions/11_*.parquet", "outputs/predictions/12_*.parquet",
            "outputs/reports/13_metricas_oos.parquet",
            "outputs/reports/fase5_matriz_literatura_protocolos.csv"],
           ["outputs/reports/S03_decomposicao_por_celula.parquet",
            "outputs/reports/S03_decomposicao_por_janela.parquet",
            "outputs/reports/S03_incidentes.json",
            "logs/manifests/S03_decomposicao_previsibilidade__<run_id>.json"],
           ["RM03"], "pronto",
           "NENHUM Sxx lê o parquet do S03: o S06 não o consome. A conexão entre "
           "decomposição e sensibilidade ao protocolo é INTERPRETATIVA e pertence à "
           "ETAPA 7. O contrato representa fluxo real de arquivos, não dependência "
           "conceitual — declarar consumidor por afinidade de leitura tornaria a "
           "cadeia decorativa. "
           "MSE = (mu_y - mu_yhat)^2 + (sigma_y - sigma_yhat)^2 + 2 sigma_y sigma_yhat "
           "(1 - rho). A identidade é EXATA com convenção única — ddof = 0 em todos os "
           "termos e MSE como média dos erros ao quadrado. Misturar ddof entre os "
           "termos quebraria a identidade por uma quantidade pequena e plausível, "
           "exatamente o tipo de erro que passa por inspeção visual; por isso a "
           "reconciliação é exigida contra tolerância declarada ANTES de ver os "
           "resíduos. sd_pred = 0 grava calibration_slope NaN com status "
           "PREDICAO_CONSTANTE, nunca slope forçado. "
           "NÃO RECALIBRA: recalibrar seria produzir um modelo novo depois de ver o "
           "erro. NÃO FAZ INFERÊNCIA. NÃO ALTERA O ESTIMANDO DO RankIC — apenas agrega "
           "o que o 13 gravou. "
           "OLS fica FORA do escopo principal: o 11 registrou 74 de 94 ajustes com "
           "posto deficiente e condition number mediano de 1,5e18, e o 13 já o marca "
           "com admissivel_comparacao_principal = False. Permanece no arquivo por "
           "janela, com escopo DIAGNOSTICO, para auditoria."),


    Script("S01", "sensibilidade_benchmark", "Recalcular o R2 OOS contra cada benchmark congelado",
           "explicacao", "local",
           ["outputs/predictions/11_*.parquet", "outputs/predictions/12_*.parquet",
            "outputs/reports/13_metricas_oos.parquet",
            "config/protocolo_fase5_secundaria.yaml"],
           ["outputs/reports/S01_sensibilidade_benchmark.parquet",
            "outputs/reports/S01_suporte_pareado_diagnostico.parquet",
            "outputs/reports/S01_sign_matrix.csv",
            "outputs/reports/S01_sign_transition.csv",
            "outputs/reports/S01_ranking_sensitivity.csv",
            "logs/manifests/S01_sensibilidade_benchmark__<run_id>.json"],
           ["S06", "RM07"], "pronto",
           "R2_OOS,b = 1 - soma(y - y_hat)^2 / soma(y - y_hat_b)^2, no MESMO suporte "
           "pareado. Com retorno_zero o denominador vira soma(y^2) e reproduz a "
           "convenção não centralizada de Leow e Lindenthal. Benchmark com cobertura "
           "incompleta usa apenas suporte comum e NUNCA faz fallback; suporte "
           "insuficiente grava NaN com status. Não cria benchmark novo e não faz "
           "inferência — isso é o S02. "
           "SENSIBILIDADE DO RANKING é INVARIANTE POR CONSTRUÇÃO quando o suporte é "
           "comum a todos os modelos da célula: SSE(benchmark) fica constante dentro "
           "da célula e R2_b vira transformação monótona de SSE_modelo. Observar zero "
           "inversões NÃO é achado, é consequência — por isso a coluna "
           "suporte_identico_na_celula é gravada junto, e a nota algébrica foi "
           "registrada no módulo ANTES da execução."),


    Script("S02", "inferencia_rankic", "Testar formalmente o RankIC semanal",
           "explicacao", "local",
           ["outputs/reports/13_rankic_semanal.parquet",
            "config/protocolo_fase5_secundaria.yaml"],
           ["outputs/reports/S02_inferencia_rankic.parquet",
            "outputs/reports/S02_familias_hipoteses.csv",
            "logs/manifests/S02_inferencia_rankic__<run_id>.json"],
           ["S06", "RM06"], "pronto",
           "POS_HOC_CONFIRMATORIA_SECUNDARIA e BILATERAL. O sinal positivo já foi "
           "observado; escolher agora um teste unilateral na direção já vista seria "
           "construir a hipótese depois do resultado. Unidade é a série semanal de "
           "RankIC, sem duplicação de semana. Modelos de previsão transversal "
           "constante têm RankIC indefinido e NÃO entram artificialmente na família — "
           "empiricamente o 13 produziu RankIC em 100 células, e os três ausentes são "
           "exatamente retorno_zero, media_historica_train_global e ifix_lag_h. "
           "O OLS TEM série de RankIC gravada e levaria a 110 células; fica fora do "
           "escopo principal pela mesma razão do S03 e do 13 — 74 de 94 ajustes com "
           "posto deficiente — e a exclusão é contada no manifesto, não silenciosa. "
           "MOTOR REUTILIZADO DO 17 sem exceção: mesma regra de lag automático, mesmo "
           "Bartlett, mesmo Politis-White, mesmo bootstrap, mesmo Holm. Criar aqui "
           "outra regra automática seria escolher procedimento com o resultado à "
           "vista. Pisos de lag h-1 e de bloco h vêm da sobreposição dos retornos de h "
           "passos, e a série semanal de RankIC herda essa autocorrelação por "
           "construção — medida em 10/09/2026, a acf1 mediana é 0,739 e chega a 0,947. "
           "Holm só depois da família COMPLETA: corrigir com família parcial produz "
           "número menor com aparência de certo."),


    Script("S04", "shap_versus_ablation", "Confrontar saliência SHAP com utilidade preditiva por ablation",
           "explicacao", "local",
           ["outputs/reports/15_shap_global.parquet",
            "outputs/reports/14_contrastes_blocos.parquet",
            "config/protocolo_fase5_secundaria.yaml"],
           ["outputs/reports/S04_shap_versus_ablation.parquet",
            "outputs/reports/S04_concordancia_por_celula.parquet",
            "outputs/reports/S04_resumo_por_horizonte.csv",
            "logs/manifests/S04_shap_versus_ablation__<run_id>.json"],
           ["S06", "RM05"], "pronto",
           "SOMENTE XGBoost na comparação principal, porque o 14 usa XGBoost como "
           "portador da ablation; misturar SHAP de CatBoost ou LightGBM com ablation "
           "do XGBoost mediria discordância entre MODELOS, não entre CONCEITOS. O "
           "contraste principal é o de REMOÇÃO, porque âncora e alternativo se referem "
           "ao mesmo modelo FULL, de onde o SHAP também deriva. "
           "BLOCO_SEM_FEATURE_ATIVA e ANCORA_VAZIA são estruturalmente não estimáveis e "
           "NUNCA viram efeito zero. Interpretação algébrica apenas: sem linguagem "
           "causal. "
           "A DISTINÇÃO QUE O SCRIPT EXISTE PARA NÃO PERDER, mesma família do 16-I02: "
           "SHAPShare = 0 em bloco ATIVO é RESULTADO — o modelo tinha o bloco e não o "
           "usou — e ENTRA na análise; BLOCO_SEM_FEATURE_ATIVA é AUSÊNCIA e não entra. "
           "Medido em 10/09/2026: 62 linhas de share zero em bloco ativo, todas "
           "admitidas, contra 120 de ausência estrutural, todas excluídas. Confundi-las "
           "trocaria 62 resultados por 62 ausências. "
           "top1_agreement por CONJUNTOS empatados, sem desempate lexical: empate entre "
           "blocos é resultado científico, e resolvê-lo por ordem alfabética inventaria "
           "um vencedor. SEM INFERÊNCIA: com até seis blocos por célula um p-value "
           "individual seria pouco informativo e abriria família pós-hoc."),


    Script("S05", "generalizacao_topk", "Generalizar o problema de preenchimento do top-K",
           "explicacao", "local",
           ["outputs/reports/16_incidentes.json",
            "config/protocolo_fase5_secundaria.yaml"],
           ["outputs/reports/S05_simulacao_topk.parquet",
            "logs/manifests/S05_generalizacao_topk__<run_id>.json"],
           ["—"], "pendente",
           "FORA da linha crítica do artigo principal, por decisão de 10/09/2026. "
           "Depende de busca bibliográfica sistemática de novidade ANTES de qualquer "
           "reivindicação. A afirmação permitida é `zero-padding distorceu a "
           "estabilidade medida NESTE experimento`; `systematic inflation in the "
           "literature` é PROIBIDA sem evidência externa. Caso analítico verificado "
           "numericamente: com q < K features não nulas, sem sobreposição entre elas e "
           "desempate determinístico comum, J_correto = 0 e J_padded = (K-q)/(K+q) — "
           "0,8182 para K=50 e q=5. Generalização só após datasets externos, que "
           "exigem autorização específica."),


    Script("S06", "sensibilidade_protocolo", "Medir a dependência da conclusão ao protocolo de avaliação",
           "explicacao", "local",
           ["outputs/reports/fase5_matriz_literatura_protocolos.csv",
            "outputs/reports/S01_sensibilidade_benchmark.parquet",
            "outputs/reports/S02_inferencia_rankic.parquet",
            "outputs/reports/S02_familias_hipoteses.csv",
            "outputs/reports/S04_shap_versus_ablation.parquet",
            "outputs/predictions/11_*.parquet", "outputs/predictions/12_*.parquet",
            "config/protocolo_fase5_secundaria.yaml"],
           ["outputs/reports/S06_sensibilidade_protocolo.parquet",
            "outputs/reports/S06_inventario_componentes.csv",
            "outputs/reports/S06_consolidacao_claims.csv",
            "outputs/reports/S06_arquitetura_narrativa.csv",
            "outputs/reports/S06_incidentes.json",
            "logs/manifests/S06_etapa7_consolidacao__<run_id>.json",
            "logs/manifests/S06_sensibilidade_protocolo__<run_id>.json"],
           ["RM07"], "pronto",
           "APLICA ÀS PREVISÕES CONGELADAS SOMENTE OS COMPONENTES DE AVALIAÇÃO "
           "EXATAMENTE HARMONIZÁVEIS. NÃO reproduz o protocolo dos artigos: não se "
           "reproduz o treinamento com hiperparâmetros default de Leow e Lindenthal "
           "sem retreinar, e a formulação frouxa exporia o artigo a uma crítica "
           "metodológica óbvia. Tuning, frequência de refit, composição das features e "
           "target diferente são registrados como diferenças de desenho, jamais "
           "emulados. O conjunto de protocolos é definido pela literatura publicada e "
           "fixado na ETAPA 0; acrescentar protocolo depois de ver o resultado que ele "
           "produz é PROIBIDO. "
           "DOIS PORTÕES, ambos declarados antes de calcular: estado na matriz igual a "
           "REPRODUZIVEL_EXATAMENTE, e aplicabilidade matemática aos nossos artefatos. "
           "Descrever com exatidão o desenho alheio NÃO o torna executável sobre os "
           "nossos produtos: a unidade REIT x mês de Leow e Lindenthal é EXATA e "
           "INAPLICÁVEL, porque emulá-la exigiria mudar a frequência. "
           "TRAVA DE HASH: a matriz canônica é a de S00-I01, e o hash predecessor faz o "
           "preflight FALHAR explicitamente — substituir o número sem deixar rastro "
           "seria pior do que falhar. "
           "O S03 NÃO é entrada: o S06 não lê o parquet dele. A conexão entre "
           "decomposição e sensibilidade ao protocolo é interpretativa e pertence à "
           "ETAPA 7, não à cadeia de arquivos. "
           "ARTIGO COM ZERO COMPONENTES NUMÉRICOS É RESULTADO LEGÍTIMO: medido em "
           "10/09/2026, dois artigos produzem número e quatro produzem apenas "
           "descrição. "
           "ETAPA 7 roda em scripts/S06_etapa7_consolidacao.py, sem número próprio: a "
           "numeração S00-S06 está congelada. Ela NÃO executa análise nova e lê todos os "
           "números dos artefatos em tempo de execução — foi copiando resumo antigo que a "
           "interpretação do bloco M se deformou entre uma leitura e outra."),

    Script("RM01", "resultados_formacao_amostra", "4.1 Formação do painel e da amostra analítica",
           "cientifica", "local",
           ["data/raw/okanebox/01_inventario_coleta.csv",
            "outputs/reports/02_*.csv",
            "outputs/reports/02c_exclusoes_proventos.csv",
            "outputs/reports/02c_alertas_auditoria.csv",
            "data/processed/03_*.parquet",
            "outputs/reports/03_exclusoes_observacoes.csv",
            "outputs/reports/04_*.csv",
            "data/processed/05_universo_operacional.parquet",
            "outputs/reports/05_*.csv",
            "outputs/reports/09_cobertura_splits.csv"],
           ["outputs/results/mestrado/RM01_formacao_amostra/rm01_fluxo_amostra.csv",
            ".../rm01_exclusoes_fundos.csv", ".../rm01_exclusoes_observacoes.csv",
            ".../rm01_universo_temporal.csv", ".../rm01_flags_qualidade.csv",
            ".../rm01_validacao_chaves.csv", ".../rm01_reconciliacao_proventos.csv",
            ".../rm01_alertas_dados.csv",
            "outputs/reports/rm01_incidentes.json",
            "logs/manifests/rm01_resultados_formacao_amostra__<run_id>.json"],
           ["18", "19", "22"], "pendente",
           "Não pode reconstruir o painel — apenas reconciliar contagens. "
           "PRODUTORES FORMAIS: 02b, 02c, 03, 04, 05 e 09. A lista não é mais `produtores "
           "principais`: a seção 4.1 conta desde a validação bruta até a amostra "
           "efetivamente usada na modelagem, e os dois extremos precisam de produtor "
           "nomeado. Antes do 09 não existe conhecimento suficiente para dizer quais "
           "observações participam de alguma janela walk-forward; consumir "
           "09_cobertura_splits.csv fecha a contabilidade da amostra sem invadir "
           "modelagem — a RM01 conta o que o 09 já decidiu, não reparticiona nada. "
           "Os estágios de rm01_fluxo_amostra têm produtor um a um: fundos coletados "
           "(01), fundos com dados (02, estágio 02b), painel amplo (03), universo "
           "operacional (05), observações elegíveis (04 e 05) e amostra utilizada na "
           "modelagem (09). "
           "rm01_reconciliacao_proventos.csv: scope, status, n_registros, n_fundos, "
           "usar_no_painel, percentual — uma linha por escopo e status de "
           "reconciliação. DOIS ESCOPOS OBRIGATÓRIOS: scope=corpus_total, os 13.084 "
           "eventos do 02c, e scope=janela_analitica, os 13.079 que o 03 admite no "
           "painel. Sem os dois, a queda de 353 para 349 NAO_RESOLVIDO e de 12.594 para "
           "12.593 VALIDADO aparece como inconsistência entre a reconciliação e o "
           "painel, quando é exclusão temporal declarada: cinco eventos com data com "
           "fora de [2010-01-04, 2026-08-10], três anteriores a 2010 e dois com a "
           "sentinela 9999-12-31 vinda da origem. "
           "TODA exclusão de provento tem regra nomeada no 02c_exclusoes_proventos.csv, "
           "e são cinco: provento_de_recibo_de_subscricao (501), isin_nao_identificado "
           "(353), instrumento_nao_elegivel (126), "
           "identidade_confirmada_instrumento_nao_elegivel (8) e "
           "adjudicacao_sem_discriminador (1). A RM01 reporta a regra, não recalcula "
           "nenhuma. "
           "USAR AS CONTAGENS DE FECHAMENTO, nunca as intermediárias: o 02c completo, "
           "depois do FNET e da adjudicação, fecha em 353 NAO_RESOLVIDO, "
           "126 NAO_ELEGIVEL_INSTRUMENTO, 8 VALIDADO_IDENTIDADE_NAO_ELEGIVEL e "
           "1 AMBIGUO. Os 8.929 NAO_RESOLVIDO da execução com B3 isolada descrevem o que "
           "se sabia antes de metade da evidência chegar; publicá-los seria relatar como "
           "resultado o estado de um pipeline pela metade. Os quatro status entram no CSV "
           "SEPARADOS — somá-los sob um rótulo único apaga que são problemas de naturezas "
           "diferentes. "
           "rm01_alertas_dados.csv registra por tipo os alertas NÃO bloqueantes do "
           "02c_alertas_auditoria.csv, com contagem e escopo: alerta que não é contado em "
           "lugar nenhum é indistinguível de alerta que nunca ocorreu. "
           "Conta e reconcilia; não reaplica regra de elegibilidade nem de exclusão."),

    Script("RM02", "resultados_caracterizacao_painel", "4.2 Caracterização do painel analítico",
           "cientifica", "local",
           ["outputs/reports/04_*.csv", "data/processed/03_linhagem_variaveis.csv",
            "data/processed/05_*.parquet", "data/processed/06_*.parquet",
            "outputs/reports/06_registro_series_macro.csv",
            "data/processed/07_*.csv", "data/processed/08_targets__h<N>.parquet",
            "data/processed/08_*.csv",
            "outputs/reports/08_cobertura_targets.csv"],
           ["outputs/results/mestrado/RM02_caracterizacao_painel/rm02_cobertura_blocos.csv",
            ".../rm02_cobertura_variaveis.csv", ".../rm02_descritiva_variaveis.csv",
            ".../rm02_descritiva_targets.csv", ".../rm02_features_por_bloco.csv",
            "logs/manifests/rm02_resultados_caracterizacao_painel__<run_id>.json"],
           ["18", "19", "22"], "pendente",
           "Descritivo puro: não modifica dados. Os modelos NÃO consomem estes CSVs — "
           "continuam lendo os artefatos de 07 a 10. "
           "source_block vem de TRÊS registros, um por família de variável, e a RM02 não "
           "infere nenhum: 03_linhagem_variaveis.csv para as brutas (C, P, D, A, I), "
           "06_registro_series_macro.csv para o bloco macro e 07_registro_features.csv "
           "para as derivadas. Uma variável sem bloco em qualquer um dos três é falha do "
           "produtor, não lacuna a preencher aqui. "
           "Calcula descritivas sobre o painel — permitido, é estatística descritiva de "
           "dado já produzido, não resultado inferencial novo. "
           "COBERTURA OBSERVADA NÃO É AUSÊNCIA ESTRUTURAL. O bloco I fecha em 12,6% de "
           "cobertura mediana porque só 298 dos 502 fundos têm imóveis: fundo de papel "
           "não tem vacância, e o NaN ali não é dado faltante. Mas a RM02 NÃO pode "
           "converter todo NaN do bloco I em `não aplicável` por atacado — só com "
           "classificação explícita do fundo que sustente a inaplicabilidade, e com as "
           "duas categorias separadas no CSV. Sem evidência de classificação, o valor "
           "permanece missing declarado. A regra 21 da Arquitetura exige distinguir 0, "
           "NaN, não aplicável e não calculável; presumir a terceira categoria a partir "
           "da ausência da primeira apagaria justamente a distinção."),

    Script("RM03", "resultados_previsao_oos", "4.3 Desempenho preditivo fora da amostra",
           "cientifica", "local",
           ["data/processed/09_*.parquet", "outputs/predictions/11_*.parquet",
            "outputs/predictions/12_*.parquet", "outputs/reports/13_*.parquet",
            "outputs/reports/11_auditoria_previsoes.csv",
            "outputs/reports/11_selecao_hiperparametros.csv",
            "outputs/reports/11_diagnostico_ols.csv",
            "outputs/reports/11_candidatos_regularizacao.csv",
            "outputs/reports/11_classificacao_modelos.csv",
            "outputs/reports/11_fallbacks_media_por_fii.csv",
            "outputs/reports/12_candidatos_tuning.csv",
            "outputs/reports/12_selecao_hiperparametros.csv",
            "outputs/reports/12_auditoria_tuning.csv",
            "outputs/reports/12_classificacao_modelos.csv",
            "outputs/reports/S03_decomposicao_por_celula.parquet"],
           ["outputs/results/mestrado/RM03_previsao_oos/rm03_inventario_previsoes_oos.csv",
            "outputs/results/mestrado/RM03_previsao_oos/rm03_decomposicao_erro.csv",
            ".../rm03_metricas_janela.csv", ".../rm03_metricas_resumo.csv",
            ".../rm03_rankic_semanal.csv", ".../rm03_comparacao_referencia.csv",
            ".../rm03_ranking_modelos.csv",
            "outputs/reports/rm03_incidentes.json",
            "logs/manifests/rm03_resultados_previsao_oos__<run_id>.json"],
           ["RM06", "RM07", "18", "19", "22"], "pendente",
           "RM03-I01: o contrato previa EMPILHAR as previsões OOS num único CSV de "
           "resultados. Isso produziria 9.079.523 linhas e 0,96 GB, e seria uma "
           "TERCEIRA cópia: as previsões observação a observação já são produto "
           "canônico dos 1.316 parquets do 11 e do 12, e o 13 já as agregou. Nenhum "
           "consumidor declarado a jusante precisa do duplicado observacional — o C03 "
           "vem consolidado do S03, o C04 do S02, a inferência do 17, e o 18/19 "
           "consomem produtos consolidados. O CSV empilhado foi substituído por "
           "rm03_inventario_previsoes_oos.csv, uma linha por arquivo de origem com "
           "SHA-256, contagens e cobertura temporal. outputs/predictions/ permanece a "
           "ÚNICA fonte canônica observação a observação. "
           "REGRA PARA O FUTURO: se um resultado posterior exigir previsão observação a "
           "observação, NÃO se altera o RM03 retroativamente — o produtor apropriado lê "
           "os parquets canônicos e gera SÓ o agregado necessário. "
           "SUPORTE É PARTE DA CHAVE CANÔNICA, no RM03 e em todo consumidor a jusante. "
           "O 13 grava cada métrica duas vezes, sobre o suporte PRÓPRIO do modelo e sobre "
           "o suporte COMUM ao par comparado — 7.896 linhas cada. Retirar `suporte` da "
           "chave não é detalhe de ordenação: colapsaria dois objetos estatísticos "
           "diferentes numa duplicata silenciosa. O 18 e o 19 NÃO podem descartá-lo "
           "implicitamente. "
           "NENHUM DOS DOIS É O SUPORTE CANÔNICO DA F1. A F1 não herda suporte do 13 nem "
           "do RM03: ela reúne dois claims que já têm suporte definido nos seus "
           "produtores — C01 pelo teste principal do 17, C02 pelo suporte comum aos "
           "quatro benchmarks do S01. Dentro do RM03, comparação descritiva entre modelos "
           "usa `comum`; caracterização de cada modelo no seu próprio alcance usa "
           "`proprio`. "
           "rm03_comparacao_referencia.csv é DESCRITIVO e NÃO entra na F1 principal: "
           "misturar estatística por janela do RM03, métrica sobre suporte reunido do S01 "
           "e inferência temporal do 17 faria três estimandos parecerem o mesmo "
           "resultado. Ele serve ao suplemento, marcado como descritivo. "
           "MEDIA DE R2 ENTRE JANELAS NÃO É R2: rm03_metricas_resumo declara a regra de "
           "agregação em coluna própria, e o R2 sobre suporte reunido vive no S01 e no "
           "S06. Confundir os dois foi o que produziu, numa leitura anterior, uma "
           "mediana de -0,34 onde o valor agrupado é -0,012. "
           "PORTA DA CAMADA SECUNDARIA (ARQ-I01): consome o S03-Fase 5 para o claim C03. A decomposicao NAO e refeita aqui - o S03 ja a calculou com identidade reconciliada. "
           "Não pode retreinar modelo."),

    Script("RM04", "resultados_ablacao_informacional", "4.4 Contribuição incremental dos blocos",
           "cientifica", "local",
           ["outputs/reports/13_*.parquet", "outputs/reports/14_*.parquet",
            "outputs/reports/14_*.csv",
            "outputs/reports/10_features_ativas.csv",
            "outputs/predictions/14_pred__<cenario>__j<N>.parquet",
            "outputs/results/mestrado/RM03_previsao_oos/*.csv"],
           ["outputs/results/mestrado/RM04_ablacao_informacional/rm04_cenarios_ablacao.csv",
            ".../rm04_metricas_ablacao.csv", ".../rm04_ganho_incremental.csv",
            ".../rm04_consistencia_blocos.csv", ".../rm04_ranking_blocos.csv",
            "outputs/reports/rm04_incidentes.json",
            "logs/manifests/rm04_resultados_ablacao_informacional__<run_id>.json"],
           ["RM06", "RM07", "18", "19", "22"], "pendente",
           "SEM PORTA S OBRIGATORIA (ARQ-I01): os claims C05a, C05b e C05c derivam todos do "
           "experimento de ablation do 14-Fase 3, e o RM04 continua consumindo-o "
           "diretamente. Para o C05c o RM04 REPRODUZ a agregacao deterministica ja decidida "
           "na ETAPA 7 - intersecao por elegibilidade, 54 celulas na remocao e 64 em A/D/I/M "
           "na adicao, mesmas estatisticas descritivas - e EXIGE igualdade com os numeros "
           "congelados. Divergindo, o RM04 FALHA: ele nao decide qual versao esta certa. "
           "Subseção mais diretamente ligada à pergunta científica. Preserva blocos "
           "sem ganho ou com perda preditiva."),

    Script("RM05", "resultados_explicabilidade", "4.5 Explicabilidade dos modelos finalistas",
           "cientifica", "local",
           ["outputs/reports/15_*.parquet", "data/processed/07_registro_features.csv",
            "outputs/reports/S04_concordancia_por_celula.parquet",
            "outputs/reports/S04_shap_versus_ablation.parquet"],
           ["outputs/results/mestrado/RM05_explicabilidade/rm05_shap_global.csv",
            "outputs/results/mestrado/RM05_explicabilidade/rm05_shap_versus_utilidade.csv",
            ".../rm05_shap_janela.csv", ".../rm05_shap_bloco.csv",
            ".../rm05_top_features.csv", ".../rm05_sinal_features.csv",
            "logs/manifests/rm05_resultados_explicabilidade__<run_id>.json"],
           ["RM06", "RM07", "18", "19", "22"], "pendente",
           "PORTA DA CAMADA SECUNDARIA (ARQ-I01): o claim C07 entra pelo PRODUTO CONGELADO do S04-Fase 5. O RM05 NAO le 14_contrastes_blocos.parquet e NAO reconstroi o cruzamento SHAP x ablation: cada analise cientifica acontece UMA vez. O S04 calcula, o RM05 consolida, o 18 vira figdata, o 20 desenha. "
           "SHAP como associação com a previsão, nunca como evidência causal."),

    Script("RM06", "resultados_estabilidade_inferencia", "4.6 Estabilidade explicativa e inferência",
           "cientifica", "local",
           ["outputs/reports/16_*.parquet", "outputs/reports/17_*.parquet",
            "outputs/reports/17_familias_hipoteses.csv",
            "outputs/results/mestrado/RM03_previsao_oos/*.csv",
            "outputs/results/mestrado/RM04_ablacao_informacional/*.csv",
            "outputs/results/mestrado/RM05_explicabilidade/*.csv",
            "outputs/reports/S02_inferencia_rankic.parquet",
            "outputs/reports/S02_familias_hipoteses.csv"],
           ["outputs/results/mestrado/RM06_estabilidade_inferencia/rm06_jaccard.csv",
            "outputs/results/mestrado/RM06_estabilidade_inferencia/rm06_inferencia_rankic.csv",
            ".../rm06_correlacao_rankings.csv", ".../rm06_estabilidade_sinal.csv",
            ".../rm06_persistencia_features.csv", ".../rm06_diebold_mariano.csv",
            ".../rm06_newey_west.csv", ".../rm06_bootstrap.csv",
            ".../rm06_inferencia_resumo.csv",
            "logs/manifests/rm06_resultados_estabilidade_inferencia__<run_id>.json"],
           ["RM07", "18", "19", "22"], "pendente"),

    Script("RM07", "resultados_sensibilidades_sintese", "4.7 Sensibilidades e síntese dos achados",
           "cientifica", "local",
           ["outputs/results/mestrado/RM03_previsao_oos/*.csv",
            "outputs/results/mestrado/RM04_ablacao_informacional/*.csv",
            "outputs/results/mestrado/RM05_explicabilidade/*.csv",
            "outputs/results/mestrado/RM06_estabilidade_inferencia/*.csv",
            "outputs/reports/05_config_universo.csv",
            "outputs/reports/12_config_execucao.csv",
            "execuções S1–S5",
            "outputs/reports/fase5_matriz_literatura_protocolos.csv",
            "outputs/reports/S01_sensibilidade_benchmark.parquet",
            "outputs/reports/S01_sign_transition.csv",
            "outputs/reports/S06_sensibilidade_protocolo.parquet",
            "outputs/reports/S06_inventario_componentes.csv",
            "outputs/reports/S06_consolidacao_claims.csv",
            "outputs/reports/S06_arquitetura_narrativa.csv"],
           ["outputs/results/mestrado/RM07_sensibilidades_sintese/rm07_sensibilidades.csv",
            "outputs/results/mestrado/RM07_sensibilidades_sintese/rm07_convencoes_publicadas.csv",
            "outputs/results/mestrado/RM07_sensibilidades_sintese/rm07_inventario_literatura.csv",
            ".../rm07_robustez_modelos.csv", ".../rm07_robustez_blocos.csv",
            ".../rm07_sintese_evidencias.csv", ".../rm07_resposta_pergunta_central.csv",
            "logs/manifests/rm07_resultados_sensibilidades_sintese__<run_id>.json"],
           ["18", "19", "22", "23"], "pendente",
           "PORTA DA CAMADA SECUNDARIA (ARQ-I01): claims C02 e C08, mais a matriz de literatura e as duas matrizes da ETAPA 7 para a sintese. Um claim pode ser composto por mais de um RM na camada editorial - a F1 junta C01 do RM06 com C02 do RM07 - sem que um RM invada a responsabilidade cientifica do outro. "
           "PORTA DA CAMADA SECUNDARIA (ARQ-I01): o claim C04 entra INTEIRO pelo S02-Fase 5, descritivo e inferencial juntos, para a F3 nao ter de juntar duas fontes na camada editorial. O RM03 pode manter o RankIC descritivo do 13, mas a peca do artigo consome a versao consolidada aqui. "
           "Não escreve conclusão narrativa: gera indicadores estruturados. "
           "overall_evidence exige regra congelada ANTES de ver os resultados."),

    # ------------------------------------------------------------- artigo
    Script("18", "consolidar_figdata_mestrado", "Consolidar os dados finais das figuras",
           "artigo", "local",
           ["outputs/results/mestrado/*/rm0*_*.csv"],
           ["outputs/figdata/18_fig<NN>_<slug>.csv",
            "logs/manifests/18_consolidar_figdata_mestrado__<run_id>.json"],
           ["20", "22"], "pendente",
           "Seleciona, pivota, ordena e renomeia. NÃO recalcula nada. Precisão integral."),

    Script("19", "consolidar_tabdata_mestrado", "Consolidar os dados finais das tabelas",
           "artigo", "local",
           ["outputs/results/mestrado/*/rm0*_*.csv"],
           ["outputs/tabdata/19_tab<NN>_<slug>.csv",
            "logs/manifests/19_consolidar_tabdata_mestrado__<run_id>.json"],
           ["21", "22"], "pendente",
           "Mesmas restrições do 18."),

    Script("20", "gerar_figuras_pdf_mestrado", "Gerar as figuras PDF vetoriais",
           "artigo", "local",
           ["outputs/figdata/18_fig<NN>_<slug>.csv"],
           ["outputs/figures/20_fig<NN>_<slug>.pdf",
            "logs/manifests/20_gerar_figuras_pdf_mestrado__<run_id>.json"],
           ["23"], "pendente",
           "Não enxerga data/, models/ nem results/. Aqui mora o arredondamento visual."),

    Script("21", "gerar_tabelas_tex_mestrado", "Gerar as tabelas .tex",
           "artigo", "local",
           ["outputs/tabdata/19_tab<NN>_<slug>.csv"],
           ["outputs/tables/21_tab<NN>_<slug>.tex",
            "logs/manifests/21_gerar_tabelas_tex_mestrado__<run_id>.json"],
           ["23"], "pendente"),

    Script("22", "relatorio_reprodutibilidade_mestrado", "Gerar hashes, versões e árvore de proveniência",
           "artigo", "local",
           ["logs/manifests/*.json", "outputs/results/mestrado/*/rm0*_*.csv",
            "outputs/reports/02c_*.csv",
            "outputs/reports/06_ipca_disponibilidade.csv",
            "data/processed/10_mascara_imputacao__h<H>__j<N>.parquet",
            "data/processed/10_parametros_ajuste.json",
            "outputs/reports/12_inputs_remotos_manifest.json",
            "outputs/reports/12_preflight_vast.json",
            "outputs/reports/12_incidentes.json",
            "outputs/reports/13_incidentes.json",
            "outputs/reports/14_incidentes.json",
            "outputs/reports/15_incidentes.json",
            "outputs/reports/16_incidentes.json",
            "outputs/reports/15_linhagem_features_completa.csv",
            "outputs/reports/15_shap_valores_manifest.csv",
            "config/config.yaml"],
           ["outputs/reports/22_reprodutibilidade.json",
            "outputs/reports/22_arvore_proveniencia.csv",
            "logs/manifests/22_relatorio_reprodutibilidade_mestrado__<run_id>.json"],
           ["23"], "pendente",
           "Exige commit Git no manifesto — o projeto ainda não é repositório."),

    Script("23", "montar_pacote_artigo_mestrado", "Montar o pacote final do artigo",
           "artigo", "local",
           ["outputs/results/mestrado/*/rm0*_*.csv",
            "outputs/figdata/18_fig<NN>_<slug>.csv",
            "outputs/tabdata/19_tab<NN>_<slug>.csv",
            "outputs/figures/20_fig<NN>_<slug>.pdf",
            "outputs/tables/21_tab<NN>_<slug>.tex",
            "outputs/reports/22_reprodutibilidade.json",
            "outputs/reports/22_arvore_proveniencia.csv",
            "config/config.yaml", "logs/manifests/*.json", "código"],
           ["outputs/package/23_pacote_artigo_mestrado/",
            "logs/manifests/23_montar_pacote_artigo_mestrado__<run_id>.json"],
           ["—"], "pendente"),

]


# ------------------------------------------------------------ consultas

def por_numero() -> "OrderedDict[str, Script]":
    return OrderedDict((s.numero, s) for s in SCRIPTS)


def prefixo_esperado(numero: str) -> str:
    """Prefixo que os artefatos daquele script devem carregar (regra R2)."""
    return numero.lower() if numero.startswith("RM") else numero


def validar() -> None:
    """Invariantes do registro. Chamado na importação."""
    # A divisão em fases não pode divergir do registro de scripts: fase que
    # menciona script inexistente, ou script sem fase, faria a Metodologia
    # descrever um projeto diferente do que roda.
    numeros = [s.numero for s in SCRIPTS]
    das_fases = [n for f in FASES for n in f.scripts]
    if sorted(das_fases) != sorted(numeros):
        faltam = sorted(set(numeros) - set(das_fases))
        sobram = sorted(set(das_fases) - set(numeros))
        raise ValueError(
            "divisão em fases não cobre exatamente os scripts declarados. "
            "Sem fase: {}. Em fase mas inexistentes: {}.".format(faltam, sobram))
    if len(das_fases) != len(set(das_fases)):
        raise ValueError("script em mais de uma fase")

    vistos = set()
    for s in SCRIPTS:
        if s.numero in vistos:
            raise ValueError("Número duplicado no manifesto: " + s.numero)
        vistos.add(s.numero)
        if s.etapa not in ETAPAS:
            raise ValueError("Etapa desconhecida em {}: {}".format(s.numero, s.etapa))
        if s.ambiente not in ("local", "colab", "hibrido"):
            raise ValueError("Ambiente inválido em {}: {}".format(s.numero, s.ambiente))
        if s.status not in ("pronto", "parcial", "pendente"):
            raise ValueError("Status inválido em {}: {}".format(s.numero, s.status))
        if not s.saidas:
            raise ValueError("Script sem saída declarada: " + s.numero)

    # R3: toda letra precisa de um inteiro-base existente, e as letras avançam
    # em ordem sem pular. 01c sem 01b é sinal de script removido sem registro.
    letras: Dict[str, List[str]] = {}
    for s in SCRIPTS:
        if s.inserido:
            nucleo = s.numero[:-3] if s.eh_rm else s.numero
            base, letra = nucleo[:-1], nucleo[-1]
            if base not in vistos:
                raise ValueError(
                    "{} não tem o inteiro-base {} no manifesto".format(s.numero, base))
            letras.setdefault(base, []).append(letra)
    # Letras já ocupadas por passos que existem no desenho normativo mas ainda
    # não foram separados em disco. A "Arquitetura completa da seção de
    # Resultados" §3 fixa a ordem 00 → 01 → 02a → 02b → 02c → 03, com
    # 02a = achatamento e 02b = validação; hoje ambos vivem no script 02, e o
    # DESENHO_ESTRUTURA §8 registra essa fusão como decisão EM ABERTO.
    #
    # Reservar as letras aqui é o que permite ao 02c nascer já com o nome final
    # sem forçar a separação do 02 — que reprocessaria os cinco CSVs e o
    # dicionário sem mudar um único número científico. Quando o 02 for separado,
    # apagar a entrada: as letras passam a ser preenchidas por scripts reais.
    RESERVADAS: Dict[str, List[str]] = {"02": ["a", "b"]}

    for base, seq in letras.items():
        completo = sorted(seq + RESERVADAS.get(base, []))
        esperado = [chr(ord("a") + i) for i in range(len(completo))]
        if completo != esperado:
            raise ValueError(
                "Letras não sequenciais após {}: {} (reservadas {}, esperado {})".format(
                    base, sorted(seq), RESERVADAS.get(base, []), esperado))


validar()
