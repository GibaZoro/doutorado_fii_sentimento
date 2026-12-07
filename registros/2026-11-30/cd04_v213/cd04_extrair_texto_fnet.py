#!/usr/bin/env python3
"""CD04 - extrator de texto dos originais FNET (etapa 24b do corpus textual).

v1 (estagio "extrair", publicacao cd04_v1): documentacao/PROPOSTA_CD04_extrator_texto_v1_1.md.
v2 (estagio "ocr", publicacao cd04_v2): documentacao/PROPOSTA_CD04_v2_ocr.md (aprovada em 12/11/2026).
O estagio "extrair" e identico ao da revisao 1.0.1.

Entrada (somente leitura): publicacao do CD03 (data/text_corpus/registry/cd03_v1) e
originais da camada bruta (data/text_corpus/raw/fnet/documentos). A extracao e
deterministica; os originais continuam sendo a fonte de verdade.

E1  Texto nativo do PDF com pdfium (pypdfium2), por pagina.
E2  Qualidade por pagina por regras transparentes: VAZIA (sem texto, com imagem),
    EM_BRANCO (sem texto e sem imagem; refinamento da implementacao), CODIFICACAO_SUSPEITA,
    TABELA, IDIOMA_EN, OK. Classe do documento: OK, PARCIAL, PRECISA_OCR, VAZIO,
    ESTRUTURADO (XML), ERRO, SEM_ORIGINAL. Paginas EM_BRANCO nao contam para a classe.
E3  Sem OCR nesta versao: as paginas VAZIA/CODIFICACAO_SUSPEITA vao para a lista de
    OCR; nunca viram texto vazio "neutro".
E4  Entrada do CD02 (local_parquet) sem artifact_path; available_at = published_at =
    dataEntrega do FNET (UTC) com evidencia por linha; vinculo com o FII em tabela
    propria (cd04_documento_fii.parquet).
V1  Concordancia pdfium x pypdf por pagina (F1 de palavras).
V2  Planilha de auditoria manual (60 paginas, com imagem de cada pagina).
V4  Estagio "avaliar": proporcao de paginas COMPLETO (intervalo de Wilson 95%) e
    precisao/revocacao das marcas de qualidade contra os rotulos manuais.

Revisao 1.0.1 (so o estagio "avaliar"; extracao inalterada): aceita a planilha salva
pelo Excel em portugues (separador ';', UTF-8 ou Windows-1252) e confere a planilha
rotulada contra a publicada (ordem, id, pagina, amostra, qualidade_auto); do arquivo
rotulado so sao usados "rotulo" e "observacao".

Revisao 2.0.0 - CD04 v2, estagio "ocr" (le cd04_v1, que nao e alterada; publica cd04_v2):
O1  Tesseract 5 local, modelo 'por', chamado por subprocesso (nenhum pacote pip novo).
O2  Pagina renderizada do proprio PDF a 300 dpi (escala de cinza), binarizacao interna do Tesseract.
O3  OCR das paginas VAZIA/CODIFICACAO_SUSPEITA; o texto so e aceito se as regras E2 derem OK ou
    TABELA e a confianca media das palavras for >= limiar calibrado em V3; senao OCR_REJEITADO
    (texto guardado, fora do CD02). Documentos reclassificados; extraction_method com "+ocr".
V3  50 paginas com texto nativo bom renderizadas e lidas pelo OCR; referencia = texto nativo.
    CER independente da ordem de leitura (pareamento de palavras; conservador) e F1 de palavras.
    Criterio: CER mediana <= 2% na condicao limpa. Degradacoes sinteticas fixas (baixa resolucao,
    desfoque, sal e pimenta, combinada) dao a variacao de confianca usada no limiar: execucao
    aceitavel = CER <= 10% (abaixo de 90% de acuracia o OCR e "ruim", Holley 2009); limiar =
    confianca que maximiza o J de Youden (Youden 1950; Fluss et al. 2005), com empate no menor valor
    e minimo de 10 execucoes aceitaveis e 10 nao aceitaveis.
V5  Planilha de auditoria com 30 paginas aceitas pelo OCR (com imagem); estagio "avaliar
    --planilha v5": proporcao de COMPLETO (Wilson 95%); criterio: proporcao >= 0,80.

Revisao 2.1.0 - escala para os 346 FIIs (proposta_fnet_escala_346_v1.md; "ok" em 29/11/2026 para J2a e J3a),
ativada por --escala346 (sem a opcao, tudo funciona como na 2.0.0):
  - entrada cd03_v2; o texto nativo vai para cd04_v3 e o OCR para cd04_v4 (pastas novas);
  - extrair em varios processos (--workers); o resultado e igual ao de 1 processo (cada documento e
    independente e a ordem e a do id);
  - J2a: limiar de confianca do OCR fixo (--limiar-fixo, padrao 87, o do piloto); a V3 roda so como
    diagnostico, com paginas so dos fundos novos, e o limiar que ela acharia fica registrado;
  - J3a: as amostras da V2', da V4' (as mesmas paginas da V2') e da V5' saem so de documentos dos fundos novos
    (os que nao estao na publicacao do piloto), com a semente 20261130. Criterios fixados antes: V2' COMPLETO
    >= 0,80 nas 30 sorteadas (Wilson informado); V4' revocacao das marcas >= 0,90; V5' COMPLETO >= 0,80;
  - V-E0 (limiar de 100%): os documentos do piloto saem com o mesmo sha256 de texto da cd04_v1 (extrair) e da
    cd04_v2 (ocr). Se algum diverge, nada e publicado (codigo 3);
  - --so-piloto: previa so com os documentos do piloto, que confere a V-E0 em minutos;
  - --progresso: arquivo JSON regravado no lugar, para a barra unica do roteiro;
  - a pagina HTML de auditoria do piloto (rodada 2 da V2 e V5) vai junto da planilha.

Revisao 2.1.1 (30/11/2026; "ok" do usuario as 13h13; so implementacao, metodo e tabelas iguais aos da 2.1.0):
  - o texto nao fica mais na memoria do processo principal; ficam so os metadados de documentos e paginas. Na 2.1.0
    o processo principal guardava o texto de todos os documentos e paginas ate o fim (estimativa de ~28 GiB para os
    67.635 documentos, contra 12 GiB livres);
  - extrair: o texto de cada documento e de cada pagina vai para um arquivo temporario em blocos assim que sai do
    processo filho; as tabelas com texto (documentos, paginas e entrada do CD02) sao gravadas em blocos, com o
    esquema da tabela inteira (os mesmos tipos e metadados da 2.1.0). Um bloco fecha com 2.000 linhas ou com
    4 milhoes de caracteres de texto, o que vier primeiro, para que documentos longos nao formem blocos grandes;
  - ocr: le a cd04_v3 sem os textos; o texto nativo e lido em blocos so quando e preciso (V3 e reclassificacao,
    documento a documento) e as paginas da cd04_v4 sao gravadas em blocos;
  - ao fim, a linha "MEMORIA: principal_kb=... filhos_kb=..." (picos do processo principal e dos filhos), usada pelo
    roteiro na estimativa de memoria.

Uso (na raiz do projeto, .venv_gilberto ativo):
  python scripts/cd04_extrair_texto_fnet.py --self-test
  python scripts/cd04_extrair_texto_fnet.py --limite 300            # previa rapida
  python -u scripts/cd04_extrair_texto_fnet.py --write              # publica cd04_v1
  python scripts/cd04_extrair_texto_fnet.py --estagio avaliar --auditoria <csv rotulado> [--write]
  python -u scripts/cd04_extrair_texto_fnet.py --estagio ocr --limite 40     # previa (V3 + 40 paginas)
  python -u scripts/cd04_extrair_texto_fnet.py --estagio ocr --write         # publica cd04_v2
  python scripts/cd04_extrair_texto_fnet.py --estagio avaliar --planilha v5 --auditoria <csv> [--write]
  Escala 346 (2.1.0): acrescentar --escala346 (e --workers N, --so-piloto na previa, --progresso <json>).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import logging
import math
import os
import random
import re
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import time
import unicodedata
from collections import Counter, defaultdict
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Optional

import pandas as pd

VERSAO = "CD04_v1"
REVISAO_SCRIPT = "2.1.1"
CD03_PADRAO = "data/text_corpus/registry/cd03_v1"
SAIDA_PADRAO = "data/text_corpus/registry/cd04_v1"
SAIDA_AVALIACAO = "data/text_corpus/registry/cd04_v1_auditoria"
CD02_SCRIPT = "scripts/24_coletar_corpus_textual_fii_candidato_v1_1.py"
URL_DOWNLOAD = "https://fnet.bmfbovespa.com.br/fnet/publico/downloadDocumento?id={id}"
METODO = "cd04_v1_pdfium_nativo"
SEMENTE = 20261112
SEPARADOR_PAGINA = "\n\f\n"
LIMIARES = {
    "min_chars_pagina": 20,          # abaixo: VAZIA
    "estranhos_max": 0.05,           # acima: CODIFICACAO_SUSPEITA
    "letras_max_codificacao": 0.30,  # letras < 30% e digitos < 30%: CODIFICACAO_SUSPEITA
    "digitos_max_codificacao": 0.30,
    "digitos_min_tabela": 0.30,      # digitos >= 30% e funcionais PT < 10%: TABELA
    "func_pt_max_tabela": 0.10,
    "func_en_min": 0.08,             # funcionais EN > PT e >= 8%: IDIOMA_EN
    "frac_ruins_precisa_ocr": 0.50,  # paginas VAZIA+CODIFICACAO >= 50%: PRECISA_OCR
    "f1_baixa_concordancia": 0.90,   # V1
}
N_AUDIT_SORTEIO, N_AUDIT_BAIXA, MIN_POR_CATEGORIA = 30, 30, 2
ESCALA_IMAGEM = 1.5                  # 108 dpi nas imagens da auditoria
FUNC_PT = set("""de a o que e do da em um para com nao uma os no se na por mais as dos como mas ao
das ou seu sua pelo pela foi ser sao fundo cotas cotistas valor mes""".split())
FUNC_EN = set("the of and to in is for on with as by are be this that from at or an fund units".split())
RE_TOKEN_ASCII = re.compile(r"[a-z]+")
RE_PALAVRA = re.compile(r"\w+", re.UNICODE)
QUALIDADES_RUINS = ("VAZIA", "CODIFICACAO_SUSPEITA")
QUALIDADES_TEXTO = ("OK", "TABELA")
ROTULOS = ("COMPLETO", "FALTA_TEXTO", "ORDEM_TROCADA", "LIXO", "PAGINA_SEM_TEXTO_EXTRAIDO", "PAGINA_SEM_TEXTO")
ROTULOS_PRECISA_OCR = ("LIXO", "PAGINA_SEM_TEXTO_EXTRAIDO")
COLUNAS_CD02 = ["title", "text", "published_at", "updated_at", "available_at", "url", "author",
                "language", "artifact_path", "extraction_method", "availability_evidence", "fnet_id"]
LIMITES = [
    "Sem OCR nesta versao: paginas sem texto ou com codificacao quebrada ficam na lista de OCR.",
    "Pagina sem texto e sem objeto de imagem = EM_BRANCO: nao vai para OCR e nao conta na classe do documento.",
    "Ordem de leitura do pdfium em layouts de apresentacao e notas de rodape nao e corrigida aqui.",
    "V1 (F1 de palavras) nao detecta ordem trocada; a ordem e avaliada na auditoria manual V2.",
    "Limiares de qualidade sao provisorios (calibrados na amostra de 12/11) e validados em V4.",
    "A selecao de categorias para sentimento nao e feita no CD04.",
]

INSTRUCOES_AUDITORIA = """AUDITORIA V2 DO CD04 - como rotular

Para cada linha de cd04_auditoria_v2.csv, abra a imagem indicada na coluna "imagem"
(pasta auditoria_v2/) e compare com a coluna "texto_extraido". Escreva UM rotulo na
coluna "rotulo" (exatamente como abaixo) e, se quiser, um comentario em "observacao".
Considere apenas o texto do corpo da pagina: logotipos, marcas d'agua, carimbos e
texto dentro de imagens decorativas nao contam.

COMPLETO                   todo o texto do corpo aparece, em ordem legivel
FALTA_TEXTO                parte do texto do corpo nao aparece
ORDEM_TROCADA              o texto aparece, mas em ordem que atrapalha a leitura
LIXO                       o texto extraido e ilegivel (simbolos, letras trocadas)
PAGINA_SEM_TEXTO_EXTRAIDO  a pagina tem texto de corpo visivel (ex.: escaneada), mas quase nada foi extraido
PAGINA_SEM_TEXTO           a pagina nao tem texto de corpo (so imagem, grafico sem texto ou em branco)

Nao altere as outras colunas. Ao terminar, salve como CSV UTF-8 e rode:
  python scripts/cd04_extrair_texto_fnet.py --estagio avaliar --auditoria <caminho do csv> [--write]
"""

# ----------------------------------------------------------------- v2 (OCR): parametros fixados antes da execucao
VERSAO_OCR = "CD04_v2"
SAIDA_V2 = "data/text_corpus/registry/cd04_v2"
SAIDA_AVALIACAO_V5 = "data/text_corpus/registry/cd04_v2_auditoria_v5"
METODO_OCR_DOC = "cd04_v2_pdfium_nativo+ocr"
OCR = {"motor": "tesseract", "idioma": "por", "psm": 3, "dpi": 300, "max_pixels": 40_000_000,
       "escala_de_cinza": True, "page_separator": "", "omp_thread_limit": 1, "timeout_s": 300}
CONDICOES_V3 = {                     # degradacoes sinteticas (Hamdi et al., 2019; Hegghammer, 2022)
    "limpa": {},
    "baixa_resolucao": {"dpi_origem": 100},
    "desfoque": {"raio_gauss_px": 2.0},
    "sal_pimenta": {"prop_pixels": 0.03},
    "combinada": {"dpi_origem": 150, "raio_gauss_px": 1.0, "sigma_ruido": 20.0, "prop_pixels": 0.01,
                  "jpeg_qualidade": 40},
}
V3 = {"n_paginas": 50, "min_chars": 200, "f1_pypdf_min": 0.90, "cer_mediana_max": 0.02, "cer_boa_max": 0.10,
      "min_execucoes_limiar": 10, "max_pares_palavras": 200_000}
N_AUDIT_V5, CRITERIO_V5, ESCALA_IMAGEM_V5 = 30, 0.80, 2.0   # 144 dpi nas imagens da auditoria V5
STATUS_OCR = ("ACEITO", "OCR_REJEITADO", "OCR_ERRO")
LIMITES_V2 = [
    "OCR so nas paginas VAZIA/CODIFICACAO_SUSPEITA da cd04_v1; paginas com texto nativo nao sao relidas.",
    "Sem deteccao de orientacao: paginas escaneadas giradas tendem a sair ilegiveis e ser rejeitadas.",
    "Sem pre-processamento de imagem (O2-A); binarizacao adaptativa reservada para o caso de V5 reprovar.",
    "V3 usa paginas com texto nativo renderizadas: a condicao limpa e otimista; as degradacoes sinteticas "
    "servem para calibrar o limiar de confianca, que depende dos tipos de degradacao (fixados antes).",
    "O limiar e a estimativa empirica do ponto de corte de Youden, que e variavel (Fluss et al., 2005); "
    "sensibilidade e especificidade no limiar ficam registradas.",
    "CER de V3 independente da ordem por pareamento de palavras: palavras unidas ou separadas pelo OCR "
    "contam mais de um erro, entao a CER tende a ser superestimada (conservadora).",
    "Paginas OCR_REJEITADO ficam fora do texto; os documentos continuam PRECISA_OCR ou PARCIAL.",
    "Documentos com texto de OCR ficam marcados (extraction_method com '+ocr'; coluna com_ocr) para a "
    "analise de sensibilidade.",
    "A ordem de leitura do OCR (blocos do Tesseract) nao e verificada automaticamente; V5 avalia.",
]
CAMPOS_V5 = ["ordem", "amostra", "id", "pagina", "categoria", "tipo", "fiis", "ano", "qualidade_auto",
             "conf_media", "n_chars", "imagem", "arquivo_original", "texto_extraido", "rotulo", "observacao"]

INSTRUCOES_AUDITORIA_V5 = """AUDITORIA V5 DO CD04 v2 - paginas lidas por OCR

Cada linha e uma pagina cujo texto foi lido da imagem pelo OCR (Tesseract) e ACEITO pelos
criterios automaticos. Abra a imagem indicada na coluna "imagem" (pasta auditoria_v5/), compare
com a coluna "texto_extraido" e escreva UM rotulo na coluna "rotulo".

Texto visivel = tudo o que uma pessoa leria na pagina: titulos, paragrafos, topicos, tabelas,
rotulos e legendas de graficos. So nao contam logotipos, marcas d'agua, carimbos, assinaturas
e o numero da pagina.

COMPLETO                   todo o texto visivel aparece no texto extraido (espacos e quebras de linha nao importam)
FALTA_TEXTO                aparece parte do texto visivel, mas falta algum trecho
ORDEM_TROCADA              todo o texto aparece, mas a ordem atrapalha a leitura
LIXO                       no lugar do texto visivel aparecem simbolos ou letras trocadas
PAGINA_SEM_TEXTO_EXTRAIDO  a pagina tem texto visivel, mas o texto extraido esta vazio ou quase vazio
PAGINA_SEM_TEXTO           a pagina nao tem NENHUM texto visivel alem de logotipo, numero, carimbo ou assinatura

Regra para erros de OCR (definida antes da auditoria): letras trocadas isoladas em palavras que
continuam reconheciveis (ex.: "cotístas", "rendirnentos") NAO impedem COMPLETO. Use LIXO quando as
trocas tornam palavras ou frases irreconheciveis. Se falta um trecho, use FALTA_TEXTO.

Criterio pre-registrado: proporcao de COMPLETO >= 0,80 (intervalo de Wilson de 95% informado).
Ao terminar, salve como CSV e rode:
  python scripts/cd04_extrair_texto_fnet.py --estagio avaliar --planilha v5 --auditoria <csv> [--write]
"""

# ----------------------------------------------------------------- 2.1.0: escala para os 346 (J2a, J3a, V-E0)
ESCALA346 = {
    "cd03": "data/text_corpus/registry/cd03_v2",
    "saida_extrair": "data/text_corpus/registry/cd04_v3",
    "saida_ocr": "data/text_corpus/registry/cd04_v4",
    "saida_avaliacao_v2": "data/text_corpus/registry/cd04_v3_auditoria",
    "saida_avaliacao_v5": "data/text_corpus/registry/cd04_v4_auditoria_v5",
    "referencia_extrair": "data/text_corpus/registry/cd04_v1",
    "referencia_ocr": "data/text_corpus/registry/cd04_v2",
    "versao_extrair": "CD04_v3", "versao_ocr": "CD04_v4",
    "semente": 20261130, "limiar_fixo": 87.0,
    "criterio_v2_prop_min": 0.80, "criterio_v4_revocacao_min": 0.90, "criterio_v5_prop_min": CRITERIO_V5,
    "fundos_novos": "documentos cujo id nao esta na publicacao de referencia do piloto (cd04_v1 ou cd04_v2)",
}
LIMITES_346 = [
    "Fundos novos = documentos fora da publicacao do piloto; as auditorias V2', V4' e V5' usam so esses documentos.",
    "Limiar do OCR fixo (J2a): a V3 dos fundos novos e so diagnostico; reprovacao nas auditorias volta como decisao.",
    "V-E0 confere o sha256 do texto de cada documento do piloto; a tabela de paginas nao entra na conferencia.",
]
INSTRUCOES_AUDITORIA_V2_346 = """AUDITORIA V2' DO CD04 v3 (escala 346) - mesmas definicoes da rodada 2 do piloto (12/11/2026)

Abra auditoria_v2.html (na mesma pasta das imagens auditoria_v2/) ou use a planilha cd04_auditoria_v2.csv.
Cada pagina vem de um documento de um FII novo (fora dos 20 do piloto).

Texto visivel = tudo o que uma pessoa leria na pagina: titulos, paragrafos, topicos, tabelas,
rotulos e legendas de graficos. So nao contam logotipos, marcas d'agua, carimbos, assinaturas
e o numero da pagina.

COMPLETO                   todo o texto visivel aparece no texto extraido (espacos e quebras de linha nao importam)
FALTA_TEXTO                aparece parte do texto visivel, mas falta algum trecho
ORDEM_TROCADA              todo o texto aparece, mas a ordem atrapalha a leitura
LIXO                       no lugar do texto visivel aparecem simbolos ou letras trocadas
PAGINA_SEM_TEXTO_EXTRAIDO  a pagina tem texto visivel, mas o texto extraido esta vazio ou quase vazio
PAGINA_SEM_TEXTO           a pagina nao tem NENHUM texto visivel alem de logotipo, numero, carimbo ou assinatura

Criterios fixados antes (J3a): V2' COMPLETO >= 0,80 nas 30 paginas sorteadas (intervalo de Wilson informado);
V4' revocacao das marcas de qualidade >= 0,90 nas 60 paginas.
Ao terminar, baixe o CSV rotulado e rode:
  python scripts/cd04_extrair_texto_fnet.py --estagio avaliar --escala346 --auditoria <csv> [--write]
"""

logging.getLogger("pypdf").setLevel(logging.ERROR)


# ----------------------------------------------------------------- utilitarios

def agora_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def sha256_texto(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def json_bytes(obj: Any) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n").encode("utf-8")


def txt(v: Any) -> str:
    """Valor como str do Python; '' para ausente (independe do dtype do pandas)."""
    if v is None:
        return ""
    try:
        if bool(pd.isna(v)):
            return ""
    except (TypeError, ValueError):
        pass
    return str(v)


def versao_pacote(nome: str) -> str:
    try:
        from importlib.metadata import version
        return version(nome)
    except Exception:
        return "ausente"


def sem_acento(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


# ----------------------------------------------------------------- E2: metricas e qualidade

def metricas(texto: str) -> dict:
    nb = [c for c in texto if not c.isspace()]
    n = len(nb)
    estranhos = sum(1 for c in nb if c == "�" or "" <= c <= "")
    letras = sum(1 for c in nb if c.isalpha())
    digitos = sum(1 for c in nb if c.isdigit())
    tokens = RE_TOKEN_ASCII.findall(sem_acento(texto.lower()))
    nt = len(tokens)
    return {
        "n_chars": len(texto.strip()),
        "prop_letras": round(letras / n, 4) if n else 0.0,
        "prop_digitos": round(digitos / n, 4) if n else 0.0,
        "prop_estranhos": round(estranhos / n, 4) if n else 0.0,
        "prop_func_pt": round(sum(1 for t in tokens if t in FUNC_PT) / nt, 4) if nt else 0.0,
        "prop_func_en": round(sum(1 for t in tokens if t in FUNC_EN) / nt, 4) if nt else 0.0,
    }


def qualidade_pagina(m: dict, L: dict = LIMIARES) -> str:
    if m["n_chars"] < L["min_chars_pagina"]:
        return "VAZIA" if m.get("n_imagens", 1) > 0 else "EM_BRANCO"
    if m["prop_estranhos"] > L["estranhos_max"] or (
            m["prop_letras"] < L["letras_max_codificacao"] and m["prop_digitos"] < L["digitos_max_codificacao"]):
        return "CODIFICACAO_SUSPEITA"
    if m["prop_digitos"] >= L["digitos_min_tabela"] and m["prop_func_pt"] < L["func_pt_max_tabela"]:
        return "TABELA"
    if m["prop_func_en"] > m["prop_func_pt"] and m["prop_func_en"] >= L["func_en_min"]:
        return "IDIOMA_EN"
    return "OK"


def classe_documento(qualidades: list[str], L: dict = LIMIARES) -> tuple[str, str]:
    """(classe_extracao, idioma). Paginas EM_BRANCO (sem texto e sem imagem) nao contam."""
    if not qualidades:
        return "ERRO", ""
    qualidades = [q for q in qualidades if q != "EM_BRANCO"]
    n = len(qualidades)
    if n == 0:
        return "VAZIO", ""
    ruins = sum(1 for q in qualidades if q in QUALIDADES_RUINS)
    bons = [q for q in qualidades if q not in QUALIDADES_RUINS]
    idioma = "en" if bons and sum(1 for q in bons if q == "IDIOMA_EN") / len(bons) > 0.5 else "pt"
    if ruins / n >= L["frac_ruins_precisa_ocr"]:
        return "PRECISA_OCR", idioma
    return ("PARCIAL" if ruins else "OK"), idioma


# ----------------------------------------------------------------- E1 e V1: extratores

def normalizar(t: str) -> str:
    return t.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")


def paginas_pdfium(caminho: Path) -> list[tuple[str, int]]:
    """(texto, numero de objetos de imagem) por pagina."""
    import pypdfium2 as pdfium
    import pypdfium2.raw as pdfium_c
    pdf = pdfium.PdfDocument(str(caminho))
    try:
        out = []
        for i in range(len(pdf)):
            pagina = pdf[i]
            tp = pagina.get_textpage()
            texto = normalizar(tp.get_text_range())
            tp.close()
            n_img = sum(1 for _ in pagina.get_objects(filter=[pdfium_c.FPDF_PAGEOBJ_IMAGE], max_depth=2))
            pagina.close()
            out.append((texto, n_img))
        return out
    finally:
        pdf.close()


def paginas_pypdf(caminho: Path) -> list[str]:
    import pypdf
    leitor = pypdf.PdfReader(str(caminho))
    return [normalizar(p.extract_text() or "") for p in leitor.pages]


def f1_palavras(a: str, b: str) -> float:
    """F1 entre os multiconjuntos de palavras (V1). Indiferente a ordem, por construcao."""
    ta, tb = Counter(RE_PALAVRA.findall(a.lower())), Counter(RE_PALAVRA.findall(b.lower()))
    na, nb = sum(ta.values()), sum(tb.values())
    if na == 0 and nb == 0:
        return 1.0
    if na == 0 or nb == 0:
        return 0.0
    inter = sum((ta & tb).values())
    p, r = inter / nb, inter / na
    return round(2 * p * r / (p + r), 4) if (p + r) else 0.0


def renderizar_png(caminho: Path, pagina: int, escala: float = ESCALA_IMAGEM) -> bytes:
    import io
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument(str(caminho))
    try:
        img = pdf[pagina - 1].render(scale=escala).to_pil()
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
    finally:
        pdf.close()


# ----------------------------------------------------------------- 2.1.0: progresso (barra do roteiro)

class Progresso:
    """Arquivo JSON de progresso, regravado no lugar (no maximo 1 vez por segundo, e sempre no fim)."""

    def __init__(self, caminho: Optional[Path], estagio: str):
        self.caminho, self.estagio = caminho, estagio
        self.total, self.etapa, self.t0, self.ultimo = 0, "", time.time(), 0.0
        self.dados: dict[str, Any] = {}

    def _gravar(self, forcar: bool = False) -> None:
        if self.caminho is None:
            return
        agora = time.time()
        if not forcar and agora - self.ultimo < 1.0:
            return
        self.ultimo = agora
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.caminho.parent / f".{self.caminho.name}.{os.getpid()}.tmp"
        tmp.write_bytes(json_bytes(self.dados))
        os.replace(tmp, self.caminho)

    def inicio(self, total: int, etapa: str) -> None:
        self.total, self.etapa, self.t0 = int(total), etapa, time.time()
        self.atualizar(0, forcar=True)

    def atualizar(self, feitos: int, forcar: bool = False) -> None:
        dec = time.time() - self.t0
        eta = (dec / feitos * (self.total - feitos)) if feitos else None
        self.dados = {"versao": REVISAO_SCRIPT, "estagio": self.estagio, "etapa": self.etapa, "pid": os.getpid(),
                      "total": self.total, "feitos": int(feitos), "decorrido_s": round(dec, 1),
                      "eta_s": None if eta is None else round(eta, 1), "atualizado_utc": agora_utc(),
                      "terminado": False, "codigo_saida": None, "mensagem": ""}
        self._gravar(forcar or feitos == self.total)

    def fim(self, codigo: int, mensagem: str) -> None:
        if not self.dados:
            self.atualizar(0)
        self.dados.update({"terminado": True, "codigo_saida": int(codigo), "mensagem": mensagem,
                           "atualizado_utc": agora_utc()})
        self._gravar(forcar=True)


def _progresso(a: argparse.Namespace, estagio: str) -> Progresso:
    c = getattr(a, "progresso", None)
    return Progresso(Path(c) if c else None, estagio)


# ----------------------------------------------------------------- 2.1.0: pagina HTML de auditoria (a do piloto)

ROTULOS_PAGINA = {
    "v2": [["COMPLETO", "todo o texto visível da página aparece no texto extraído (espaços e quebras de linha não importam)"],
           ["FALTA_TEXTO", "aparece parte do texto visível, mas falta algum trecho (parágrafo, tabela, rótulos de gráfico...)"],
           ["ORDEM_TROCADA", "todo o texto aparece, mas a ordem atrapalha a leitura"],
           ["LIXO", "no lugar do texto visível aparecem símbolos ou letras trocadas"],
           ["PAGINA_SEM_TEXTO_EXTRAIDO", "a página tem texto visível, mas o texto extraído está vazio ou quase vazio"],
           ["PAGINA_SEM_TEXTO", "a página não tem NENHUM texto visível além de logotipo, número da página, carimbo ou assinatura"]],
    "v5": [["COMPLETO", "todo o texto visível aparece no texto extraído (espaços, quebras de linha e letras trocadas "
                        "isoladas em palavras reconhecíveis não importam)"],
           ["FALTA_TEXTO", "aparece parte do texto visível, mas falta algum trecho (parágrafo, tabela, rótulos de gráfico...)"],
           ["ORDEM_TROCADA", "todo o texto aparece, mas a ordem atrapalha a leitura"],
           ["LIXO", "no lugar do texto visível aparecem símbolos ou letras trocadas que deixam palavras ou frases irreconhecíveis"],
           ["PAGINA_SEM_TEXTO_EXTRAIDO", "a página tem texto visível, mas o texto extraído está vazio ou quase vazio"],
           ["PAGINA_SEM_TEXTO", "a página não tem NENHUM texto visível além de logotipo, número da página, carimbo ou assinatura"]],
}
DICA_PAGINA = {
    "v2": ("<b>Texto visível</b> = tudo o que uma pessoa leria na página: títulos, parágrafos, tópicos, tabelas, rótulos e "
           "legendas de gráficos. Só não contam logotipos, marcas d'água, carimbos, assinaturas e o número da página. "
           "Compare com calma: a conferência leva cerca de 1 minuto por página."),
    "v5": ("<b>Texto visível</b> = tudo o que uma pessoa leria na página: títulos, parágrafos, tópicos, tabelas, rótulos e "
           "legendas de gráficos. Só não contam logotipos, marcas d'água, carimbos, assinaturas e o número da página.<br>"
           "<b>Erros do OCR</b>: letras trocadas isoladas em palavras que continuam reconhecíveis (ex.: “cotístas”, "
           "“rendirnentos”) <b>não</b> impedem COMPLETO. Use LIXO quando as trocas deixam palavras ou frases "
           "irreconhecíveis. Se falta um trecho, use FALTA_TEXTO. Compare com calma: cerca de 1 minuto por página."),
}
MODELO_PAGINA = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>@@TITULO@@</title>
<style>
  :root { --borda:#d0d4da; --fundo:#f6f7f9; --texto:#1d2330; --suave:#5b6474; --acento:#1f5fbf; --ok:#1d7a46; }
  * { box-sizing: border-box; }
  body { margin:0; font-family: system-ui, "Segoe UI", Arial, sans-serif; color:var(--texto); background:var(--fundo); }
  header { padding:10px 16px; background:#fff; border-bottom:1px solid var(--borda); display:flex; gap:16px; align-items:center; flex-wrap:wrap; }
  header h1 { font-size:16px; margin:0; }
  .meta { color:var(--suave); font-size:13px; }
  .progresso { margin-left:auto; font-size:13px; }
  main { display:grid; grid-template-columns: 1fr 1fr; gap:12px; padding:12px; height: calc(100vh - 200px); }
  .painel { background:#fff; border:1px solid var(--borda); border-radius:6px; overflow:auto; position:relative; }
  .painel h2 { font-size:12px; text-transform:uppercase; letter-spacing:.04em; color:var(--suave); margin:0; padding:8px 10px; border-bottom:1px solid var(--borda); position:sticky; top:0; background:#fff; }
  .painel img { width:100%; display:block; cursor:zoom-in; }
  .painel img.zoom { width:200%; cursor:zoom-out; }
  pre { white-space:pre-wrap; word-wrap:break-word; margin:0; padding:10px; font-family: Consolas, "Courier New", monospace; font-size:13px; line-height:1.45; }
  .vazio { color:var(--suave); font-style:italic; padding:10px; }
  footer { background:#fff; border-top:1px solid var(--borda); padding:10px 16px; }
  .rotulos { display:flex; gap:8px; flex-wrap:wrap; margin-bottom:8px; }
  .rotulos button { border:1px solid var(--borda); background:#fff; border-radius:6px; padding:7px 10px; font-size:13px; cursor:pointer; text-align:left; }
  .rotulos button small { display:block; color:var(--suave); font-size:11px; max-width:230px; }
  .rotulos button.sel { border-color:var(--acento); background:#e8f0fd; }
  .linha { display:flex; gap:8px; align-items:center; flex-wrap:wrap; }
  .linha input { flex:1; min-width:240px; padding:6px 8px; border:1px solid var(--borda); border-radius:6px; font-size:13px; }
  .nav button { padding:7px 12px; border:1px solid var(--borda); border-radius:6px; background:#fff; cursor:pointer; font-size:13px; }
  .nav button.prim { background:var(--acento); color:#fff; border-color:var(--acento); }
  #msg { font-size:13px; color:var(--ok); }
  #msg.erro { color:#b3261e; }
  .dica { font-size:12px; color:var(--suave); margin-top:6px; }
</style>
</head>
<body>
<header>
  <h1>@@TITULO@@</h1>
  <span class="meta" id="meta"></span>
  <span class="progresso" id="progresso"></span>
</header>
<main>
  <section class="painel"><h2>Página do documento (clique para ampliar)</h2><img id="img" alt="Imagem da página"></section>
  <section class="painel"><h2>@@PAINEL@@ · <span id="ntexto"></span></h2><div id="texto"></div></section>
</main>
<footer>
  <div class="rotulos" id="rotulos"></div>
  <div class="linha">
    <input id="obs" placeholder="Observação (opcional)">
    <span class="nav">
      <button id="ant">◀ Anterior</button>
      <button id="prox">Próxima ▶</button>
      <button id="pend">Próxima sem rótulo</button>
      <button id="baixar" class="prim">Baixar CSV rotulado</button>
    </span>
    <span id="msg"></span>
  </div>
  <div class="dica">Atalhos: teclas 1 a 6 escolhem o rótulo; setas ← → mudam de página. O progresso fica salvo neste navegador.
  @@DICA@@</div>
</footer>
<script>
const DADOS = @@DADOS@@;
const ROTULOS = @@ROTULOS@@;
const CHAVE = @@CHAVE@@;
const ARQUIVO = @@ARQUIVO@@;
let estado = {};
try { estado = JSON.parse(localStorage.getItem(CHAVE) || "{}"); } catch (e) { estado = {}; }
let i = 0;
function salvar() { try { localStorage.setItem(CHAVE, JSON.stringify(estado)); } catch (e) {} }
function feitos() { return DADOS.filter(d => estado[d.ordem] && estado[d.ordem].rotulo).length; }
function msg(t, erro) { const m = document.getElementById("msg"); m.textContent = t; m.className = erro ? "erro" : ""; }
const caixa = document.getElementById("rotulos");
ROTULOS.forEach(([r, desc], k) => {
  const b = document.createElement("button");
  b.dataset.r = r;
  b.innerHTML = (k + 1) + ". " + r + "<small>" + desc + "</small>";
  b.onclick = () => marcar(r);
  caixa.appendChild(b);
});
function marcar(r) {
  const d = DADOS[i];
  const n = d.texto_extraido.trim().length;
  if (r === "PAGINA_SEM_TEXTO" && n >= 200)
    msg("Atenção: o texto extraído desta página tem " + n + " caracteres. Se ele corresponde ao que aparece na página, o rótulo é COMPLETO.", true);
  else if (r === "COMPLETO" && n === 0)
    msg("Atenção: nada foi extraído desta página. Se ela tem texto visível, o rótulo é PAGINA_SEM_TEXTO_EXTRAIDO.", true);
  else msg("");
  estado[d.ordem] = Object.assign(estado[d.ordem] || {}, { rotulo: r });
  salvar(); mostrar();
}
function mostrar() {
  const d = DADOS[i];
  document.getElementById("meta").textContent =
    "Página " + d.ordem + " de " + DADOS.length + " · documento " + d.id + ", pág. " + d.pagina + " · " + d.categoria +
    (d.tipo ? " | " + d.tipo : "") + " · " + d.ano;
  document.getElementById("progresso").textContent = feitos() + " de " + DADOS.length + " rotuladas";
  const img = document.getElementById("img"); img.src = d.imagem; img.className = "";
  const t = document.getElementById("texto");
  t.innerHTML = "";
  if (d.texto_extraido.trim()) { const p = document.createElement("pre"); p.textContent = d.texto_extraido; t.appendChild(p); }
  else { const v = document.createElement("div"); v.className = "vazio"; v.textContent = "(nenhum texto extraído desta página)"; t.appendChild(v); }
  t.parentElement.scrollTop = 0; img.parentElement.scrollTop = 0;
  document.getElementById("ntexto").textContent = d.texto_extraido.trim().length + " caracteres";
  const atual = (estado[d.ordem] || {}).rotulo;
  caixa.querySelectorAll("button").forEach(b => b.classList.toggle("sel", b.dataset.r === atual));
  document.getElementById("obs").value = (estado[d.ordem] || {}).observacao || "";
}
document.getElementById("img").onclick = e => e.target.classList.toggle("zoom");
document.getElementById("obs").oninput = e => {
  const d = DADOS[i]; estado[d.ordem] = Object.assign(estado[d.ordem] || {}, { observacao: e.target.value }); salvar();
};
function ir(n) { i = Math.max(0, Math.min(DADOS.length - 1, n)); mostrar(); msg(""); }
document.getElementById("ant").onclick = () => ir(i - 1);
document.getElementById("prox").onclick = () => ir(i + 1);
document.getElementById("pend").onclick = () => {
  for (let k = 1; k <= DADOS.length; k++) { const j = (i + k) % DADOS.length;
    if (!(estado[DADOS[j].ordem] || {}).rotulo) { ir(j); return; } }
  msg("Todas as páginas têm rótulo.");
};
document.addEventListener("keydown", e => {
  if (e.target.tagName === "INPUT") return;
  if (e.key >= "1" && e.key <= "6") marcar(ROTULOS[+e.key - 1][0]);
  else if (e.key === "ArrowRight") { e.preventDefault(); ir(i + 1); }
  else if (e.key === "ArrowLeft") { e.preventDefault(); ir(i - 1); }
});
function q(v) { return '"' + String(v == null ? "" : v).replace(/"/g, '""') + '"'; }
document.getElementById("baixar").onclick = () => {
  const faltam = DADOS.filter(d => !(estado[d.ordem] || {}).rotulo).map(d => d.ordem);
  if (faltam.length) { msg("Faltam " + faltam.length + " páginas sem rótulo (ex.: " + faltam.slice(0, 8).join(", ") + ").", true); return; }
  const cab = ["ordem", "id", "pagina", "amostra", "qualidade_auto", "rotulo", "observacao"];
  const linhas = [cab.map(q).join(",")].concat(DADOS.map(d => {
    const s = estado[d.ordem] || {};
    return [d.ordem, d.id, d.pagina, d.amostra, d.qualidade_auto, s.rotulo, s.observacao || ""].map(q).join(",");
  }));
  const blob = new Blob(["﻿" + linhas.join("
") + "
"], { type: "text/csv;charset=utf-8" });
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob);
  a.download = ARQUIVO; document.body.appendChild(a); a.click(); a.remove();
  msg("Arquivo baixado: " + ARQUIVO + " (pasta Downloads).");
};
mostrar();
</script>
</body>
</html>
"""


def _json_script(obj: Any) -> str:
    """JSON seguro dentro de <script>: '<', '>' e '&' viram escapes unicode."""
    return (json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e")
            .replace("&", "\\u0026").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def pagina_auditoria(linhas: list[dict], planilha: str, titulo: str, painel: str, arquivo_csv: str) -> bytes:
    """Pagina HTML da auditoria (a mesma da rodada 2 do piloto): imagens pelo caminho relativo da coluna 'imagem';
    as respostas ficam no navegador e saem num CSV com ordem, id, pagina, amostra, qualidade_auto, rotulo, observacao."""
    campos = ["ordem", "id", "pagina", "amostra", "qualidade_auto", "categoria", "tipo", "ano", "imagem",
              "texto_extraido"]
    dados = [{c: "" if l.get(c) is None else str(l.get(c)) for c in campos} for l in linhas]
    chave = f"cd04_auditoria_{planilha}_" + hashlib.sha256(json_bytes(dados)).hexdigest()[:16]
    html = (MODELO_PAGINA.replace("@@TITULO@@", titulo).replace("@@PAINEL@@", painel)
            .replace("@@DICA@@", DICA_PAGINA[planilha]).replace("@@ROTULOS@@", _json_script(ROTULOS_PAGINA[planilha]))
            .replace("@@CHAVE@@", _json_script(chave)).replace("@@ARQUIVO@@", _json_script(arquivo_csv))
            .replace("@@DADOS@@", _json_script(dados)))
    return html.encode("utf-8")


# ----------------------------------------------------------------- 2.1.0: V-E0 (reprodutibilidade do piloto)

def ler_referencia_ve0(raiz: Path, pasta: str) -> tuple[dict[int, str], dict, dict]:
    """sha256 do texto por documento numa publicacao do CD04 do piloto, conferida pelo manifesto dela."""
    base = raiz / pasta
    man_p, doc_p = base / "cd04_manifesto.json", base / "cd04_documentos.parquet"
    if not man_p.is_file() or not doc_p.is_file():
        raise FileNotFoundError(f"publicacao de referencia da V-E0 incompleta: {pasta}")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    sha = sha256_arquivo(doc_p)
    if man.get("outputs_sha256", {}).get("cd04_documentos.parquet") != sha:
        raise RuntimeError(f"{pasta}/cd04_documentos.parquet difere do sha256 do manifesto da publicacao")
    df = pd.read_parquet(doc_p, columns=["id", "sha256_texto"])
    ref = {int(i): txt(x) for i, x in zip(df["id"].tolist(), df["sha256_texto"].tolist())}
    insumos = {f"{pasta}/cd04_manifesto.json": sha256_arquivo(man_p), f"{pasta}/cd04_documentos.parquet": sha}
    return ref, insumos, man


def conferir_ve0(docs: list[dict], ref: dict[int, str], referencia: str) -> dict:
    """V-E0: cada documento do piloto com o mesmo sha256 de texto da referencia; limiar de 100%."""
    novos = {int(r["id"]): txt(r["sha256_texto"]) for r in docs}
    ausentes = sorted(i for i in ref if i not in novos)
    diverg = sorted(i for i in ref if i in novos and novos[i] != ref[i])
    iguais = len(ref) - len(ausentes) - len(diverg)
    return {"referencia": referencia, "n_referencia": len(ref), "n_iguais": iguais,
            "n_ausentes": len(ausentes), "ausentes": ausentes[:50],
            "n_divergentes": len(diverg), "divergentes": diverg[:50],
            "proporcao": round(iguais / len(ref), 6) if ref else None, "limiar": 1.0,
            "aprovado": bool(ref) and iguais == len(ref)}


def imprimir_ve0(ve0: dict) -> None:
    print(f"\n--- V-E0 (reprodutibilidade do piloto; limiar 100%) ---")
    print(f"referencia: {ve0['referencia']} | documentos: {ve0['n_referencia']} | iguais: {ve0['n_iguais']} | "
          f"divergentes: {ve0['n_divergentes']} | ausentes: {ve0['n_ausentes']}")
    if ve0["n_divergentes"]:
        print("primeiros divergentes (id):", ve0["divergentes"][:20])
    if ve0["n_ausentes"]:
        print("primeiros ausentes (id):", ve0["ausentes"][:20])
    print("V-E0:", "APROVADA" if ve0["aprovado"] else "REPROVADA", flush=True)


# ----------------------------------------------------------------- leitura do CD03

def ler_cd03(raiz: Path, cd03_dir: str) -> tuple[list[dict], dict[str, list[str]], dict]:
    base = raiz / cd03_dir
    arquivos = ["cd03_inventario_fnet.parquet", "cd03_downloads.parquet", "cd03_cnpjs_fii.parquet",
                "cd03_manifesto.json"]
    faltam = [a for a in arquivos if not (base / a).is_file()]
    if faltam:
        raise FileNotFoundError(f"Publicacao do CD03 incompleta em {cd03_dir}: faltam {faltam}")
    insumos = {f"{cd03_dir}/{a}": sha256_arquivo(base / a) for a in arquivos}
    inv = pd.read_parquet(base / "cd03_inventario_fnet.parquet")
    dl = pd.read_parquet(base / "cd03_downloads.parquet")
    pares = pd.read_parquet(base / "cd03_cnpjs_fii.parquet")
    if "situacao_atribuicao" in pares.columns:
        pares = pares.loc[pares["situacao_atribuicao"].astype(str).eq("ATRIBUIDO")]
    fiis_por_cnpj: dict[str, list[str]] = defaultdict(list)
    for f, c in zip(pares["FII"].tolist(), pares["cnpj"].tolist()):
        if txt(c) and txt(f) not in fiis_por_cnpj[txt(c)]:
            fiis_por_cnpj[txt(c)].append(txt(f))
    ok = {int(i): (txt(a), txt(s)) for i, st, a, s in zip(dl["id"].tolist(), dl["status_download"].tolist(),
                                                          dl["arquivo"].tolist(), dl["sha256"].tolist())
          if txt(st) == "OK"}
    cols = [c for c in ["id", "categoriaDocumento", "tipoDocumento", "especieDocumento", "status", "versao",
                        "available_at", "data_entrega_local", "dataReferencia", "fiis", "cnpjs_consultados",
                        "categoria_com_download"] if c in inv.columns]
    docs = []
    for rec in inv[cols].to_dict("records"):
        if not bool(rec.get("categoria_com_download")):
            continue
        i = int(rec["id"])
        ts = rec.get("available_at")
        disp = None if txt(ts) in ("", "NaT") else pd.Timestamp(ts).tz_convert("UTC").isoformat()
        arquivo, sha = ok.get(i, ("", ""))
        docs.append({
            "id": i, "categoria": txt(rec.get("categoriaDocumento")), "tipo": txt(rec.get("tipoDocumento")),
            "especie": txt(rec.get("especieDocumento")), "status": txt(rec.get("status")),
            "versao": txt(rec.get("versao")), "available_at": disp,
            "data_entrega_local": txt(rec.get("data_entrega_local")),
            "data_referencia": txt(rec.get("dataReferencia")), "fiis": txt(rec.get("fiis")),
            "cnpjs": txt(rec.get("cnpjs_consultados")), "arquivo_original": arquivo, "sha256_original": sha,
        })
    docs.sort(key=lambda d: d["id"])
    return docs, dict(fiis_por_cnpj), insumos


# ----------------------------------------------------------------- extracao

def extrair_documento(raiz: Path, d: dict, com_v1: bool) -> tuple[dict, list[dict]]:
    t0 = time.time()
    r = dict(d)
    r.update({"formato": "", "bytes": None, "n_paginas": 0, "classe_extracao": "", "idioma": "", "motivo": "",
              "metodo": "", "f1_v1_mediana": None, "v1_status": "", "texto": "", "n_chars_texto": 0,
              "sha256_texto": "", "segundos": None})
    for q in ("OK", "TABELA", "IDIOMA_EN", "VAZIA", "EM_BRANCO", "CODIFICACAO_SUSPEITA"):
        r["n_paginas_" + q.lower()] = 0
    paginas: list[dict] = []
    if not d["arquivo_original"]:
        r.update(classe_extracao="SEM_ORIGINAL", motivo="download nao OK no cd03")
        return r, paginas
    caminho = raiz / d["arquivo_original"]
    if not caminho.is_file():
        r.update(classe_extracao="ERRO", motivo="ORIGINAL_AUSENTE")
        return r, paginas
    r["formato"] = caminho.suffix.lower().lstrip(".")
    r["bytes"] = caminho.stat().st_size
    if sha256_arquivo(caminho) != d["sha256_original"]:
        r.update(classe_extracao="ERRO", motivo="SHA256_DIVERGENTE")
        return r, paginas
    if r["formato"] == "xml":
        r.update(classe_extracao="ESTRUTURADO", motivo="XML estruturado (sem prosa)")
        return r, paginas
    if r["formato"] != "pdf":
        r.update(classe_extracao="ERRO", motivo=f"FORMATO_NAO_SUPORTADO:{r['formato']}")
        return r, paginas
    try:
        extraidas = paginas_pdfium(caminho)
        textos = [t for t, _ in extraidas]
        imagens = [n for _, n in extraidas]
    except Exception as e:
        r.update(classe_extracao="ERRO", motivo=f"PDFIUM:{type(e).__name__}:{str(e)[:100]}")
        return r, paginas
    f1s: list[Optional[float]] = [None] * len(textos)
    if com_v1:
        try:
            alt = paginas_pypdf(caminho)
            if len(alt) == len(textos):
                f1s = [f1_palavras(a, b) for a, b in zip(textos, alt)]
                r["v1_status"] = "OK"
            else:
                r["v1_status"] = f"N_PAGINAS_DIFERENTE:{len(alt)}"
        except Exception as e:
            r["v1_status"] = f"ERRO_PYPDF:{type(e).__name__}"
    else:
        r["v1_status"] = "NAO_EXECUTADO"
    qualidades = []
    for k, (t, n_img, f1) in enumerate(zip(textos, imagens, f1s), 1):
        m = metricas(t)
        m["n_imagens"] = n_img
        q = qualidade_pagina(m)
        qualidades.append(q)
        r["n_paginas_" + q.lower()] += 1
        paginas.append({"id": d["id"], "pagina": k, "qualidade": q, **m, "f1_pypdf": f1, "texto": t})
    classe, idioma = classe_documento(qualidades)
    texto_doc = SEPARADOR_PAGINA.join(p["texto"].strip() for p in paginas if p["qualidade"] in QUALIDADES_TEXTO)
    validos = sorted(f for f in f1s if f is not None)
    r.update({
        "n_paginas": len(textos), "classe_extracao": classe if textos else "ERRO",
        "motivo": "" if textos else "PDF_SEM_PAGINAS", "idioma": idioma,
        "metodo": METODO + ("_parcial" if classe == "PARCIAL" else ""),
        "f1_v1_mediana": validos[len(validos) // 2] if validos else None,
        "texto": texto_doc, "n_chars_texto": len(texto_doc), "sha256_texto": sha256_texto(texto_doc),
        "segundos": round(time.time() - t0, 3),
    })
    return r, paginas


def motivo_fora_cd02(r: dict) -> str:
    if r["classe_extracao"] not in ("OK", "PARCIAL"):
        return r["classe_extracao"]
    if r["idioma"] != "pt":
        return "IDIOMA_" + (r["idioma"] or "?").upper()
    if not r["texto"].strip():
        return "SEM_TEXTO_UTIL"
    if not r["available_at"]:
        return "SEM_AVAILABLE_AT"
    return ""


def entrada_cd02(docs: list[dict], cd03_nome: str = "cd03_v1") -> pd.DataFrame:
    linhas = []
    for r in docs:
        if r["motivo_fora_cd02"]:
            continue
        titulo = r["categoria"] + (f" | {r['tipo']}" if r["tipo"] else "")
        linhas.append({
            "title": titulo, "text": r["texto"], "published_at": r["available_at"], "updated_at": "",
            "available_at": r["available_at"], "url": URL_DOWNLOAD.format(id=r["id"]), "author": "",
            "language": "pt", "artifact_path": "", "extraction_method": r["metodo"],
            "availability_evidence": (f"FNET dataEntrega (inventario {cd03_nome}; id {r['id']}; versao {r['versao']}; "
                                      f"status {r['status']})"),
            "fnet_id": int(r["id"]),
        })
    return pd.DataFrame(linhas, columns=COLUNAS_CD02)


def documento_fii(docs: list[dict], fiis_por_cnpj: dict[str, list[str]]) -> pd.DataFrame:
    linhas = []
    for r in docs:
        vistos = set()
        for c in [x for x in r["cnpjs"].split(";") if x]:
            for f in fiis_por_cnpj.get(c, []):
                if (f, c) not in vistos:
                    vistos.add((f, c))
                    linhas.append({"id": r["id"], "url": URL_DOWNLOAD.format(id=r["id"]), "FII": f, "cnpj": c,
                                   "status": r["status"], "versao": r["versao"], "available_at": r["available_at"],
                                   "entrada_cd02": not r["motivo_fora_cd02"]})
    return pd.DataFrame(linhas, columns=["id", "url", "FII", "cnpj", "status", "versao", "available_at",
                                         "entrada_cd02"])


# ----------------------------------------------------------------- V2: amostra de auditoria

def alocar(tamanhos: dict[str, int], total: int, minimo: int) -> dict[str, int]:
    """Minimo por estrato + restante proporcional (maiores restos); nunca acima do tamanho do estrato."""
    cats = sorted(c for c, n in tamanhos.items() if n > 0)
    aloc = {c: min(minimo, tamanhos[c]) for c in cats}
    resto = max(0, min(total, sum(tamanhos.values())) - sum(aloc.values()))
    while resto > 0:
        livres = {c: tamanhos[c] - aloc[c] for c in cats if tamanhos[c] > aloc[c]}
        if not livres:
            break
        soma = sum(tamanhos[c] for c in livres)
        quotas = {c: resto * tamanhos[c] / soma for c in livres}
        inteiros = {c: min(int(quotas[c]), livres[c]) for c in livres}
        dist = sum(inteiros.values())
        if dist == 0:
            for c in sorted(livres, key=lambda c: (-(quotas[c] - int(quotas[c])), c))[:resto]:
                inteiros[c] = 1
            dist = sum(inteiros.values())
        for c, k in inteiros.items():
            aloc[c] += k
        resto -= dist
    return aloc


def amostra_auditoria(docs: list[dict], paginas: list[dict], n_sorteio: int = N_AUDIT_SORTEIO,
                      n_baixa: int = N_AUDIT_BAIXA, semente: int = SEMENTE,
                      excluir: Optional[set] = None) -> list[dict]:
    """V2 (e V2' na escala: excluir = ids do piloto, semente nova)."""
    rnd = random.Random(semente)
    excluir = excluir or set()
    por_doc = {r["id"]: r for r in docs}
    elegiveis = sorted((p for p in paginas if por_doc[p["id"]]["formato"] == "pdf" and p["id"] not in excluir),
                       key=lambda p: (p["id"], p["pagina"]))
    por_cat: dict[str, list[dict]] = defaultdict(list)
    for p in elegiveis:
        por_cat[por_doc[p["id"]]["categoria"]].append(p)
    aloc = alocar({c: len(g) for c, g in por_cat.items()}, n_sorteio, MIN_POR_CATEGORIA)
    escolhidas: list[tuple[str, dict]] = []
    chaves = set()
    for c in sorted(aloc):
        for p in rnd.sample(por_cat[c], aloc[c]):
            escolhidas.append(("SORTEIO", p))
            chaves.add((p["id"], p["pagina"]))
    resto = [p for p in elegiveis if (p["id"], p["pagina"]) not in chaves and p["f1_pypdf"] is not None]
    desempate = {(p["id"], p["pagina"]): rnd.random() for p in resto}
    resto.sort(key=lambda p: (p["f1_pypdf"], desempate[(p["id"], p["pagina"])]))
    for p in resto[:n_baixa]:
        escolhidas.append(("BAIXA_CONCORDANCIA", p))
    saida = []
    for ordem, (amostra, p) in enumerate(escolhidas, 1):
        r = por_doc[p["id"]]
        saida.append({
            "ordem": ordem, "amostra": amostra, "id": p["id"], "pagina": p["pagina"], "categoria": r["categoria"],
            "tipo": r["tipo"], "fiis": r["fiis"], "ano": (r["available_at"] or "")[:4],
            "qualidade_auto": p["qualidade"], "f1_pypdf": p["f1_pypdf"], "n_chars": p["n_chars"],
            "imagem": f"auditoria_v2/{p['id']}_p{p['pagina']:04d}.png", "arquivo_original": r["arquivo_original"],
            "texto_extraido": p["texto"], "rotulo": "", "observacao": "",
        })
    return saida


CAMPOS_V2 = ["ordem", "amostra", "id", "pagina", "categoria", "tipo", "fiis", "ano", "qualidade_auto",
             "f1_pypdf", "n_chars", "imagem", "arquivo_original", "texto_extraido", "rotulo", "observacao"]


def csv_auditoria(linhas: list[dict], campos: Optional[list[str]] = None) -> bytes:
    import io
    campos = campos or CAMPOS_V2
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=campos, quoting=csv.QUOTE_ALL)
    w.writeheader()
    w.writerows(linhas)
    return ("﻿" + buf.getvalue()).encode("utf-8")


# ----------------------------------------------------------------- V4: avaliacao

def wilson(k: int, n: int, z: float = 1.959964) -> tuple[Optional[float], Optional[float]]:
    if n == 0:
        return None, None
    p = k / n
    den = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / den
    meia = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return round(centro - meia, 4), round(centro + meia, 4)


def ler_csv_rotulado(caminho: Path) -> list[dict]:
    """CSV de auditoria rotulado: separador ',', ';' ou tabulacao; UTF-8 (com/sem BOM) ou Windows-1252."""
    import io
    dados = caminho.read_bytes()
    try:
        texto = dados.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = dados.decode("cp1252")
    primeira = texto.splitlines()[0] if texto else ""
    sep = max([",", ";", "\t"], key=lambda c: primeira.count(c))
    linhas = list(csv.DictReader(io.StringIO(texto, newline=""), delimiter=sep))
    return [{(k or "").strip(): (v or "") for k, v in l.items()} for l in linhas]


def conferir_rotulada(rotulada: list[dict], publicada: list[dict]) -> list[dict]:
    """Junta os rotulos a planilha publicada por 'ordem', conferindo as colunas de identificacao."""
    chave = ("id", "pagina", "amostra", "qualidade_auto")
    por_ordem = {l.get("ordem", "").strip(): l for l in rotulada}
    if set(por_ordem) != {l["ordem"] for l in publicada}:
        raise ValueError("a planilha rotulada nao tem as mesmas linhas (coluna 'ordem') da publicada")
    divergentes = [l["ordem"] for l in publicada
                   if any(por_ordem[l["ordem"]].get(c, "").strip() != l[c].strip() for c in chave)]
    if divergentes:
        raise ValueError(f"colunas de identificacao alteradas nas linhas (ordem): {divergentes[:20]}")
    return [dict(l, rotulo=por_ordem[l["ordem"]].get("rotulo", ""),
                 observacao=por_ordem[l["ordem"]].get("observacao", "")) for l in publicada]


def avaliar_auditoria(linhas: list[dict], criterio_v2: Optional[float] = None) -> dict:
    faltam = [l["ordem"] for l in linhas if l.get("rotulo", "").strip().upper() not in ROTULOS]
    if faltam:
        raise ValueError(f"rotulos ausentes ou invalidos nas linhas (ordem): {faltam[:20]}; validos: {list(ROTULOS)}")
    rot = [l["rotulo"].strip().upper() for l in linhas]
    sorteio = [r for l, r in zip(linhas, rot) if l["amostra"] == "SORTEIO"]
    k = sum(1 for r in sorteio if r == "COMPLETO")
    ic = wilson(k, len(sorteio))
    tp = fp = fn = tn = 0
    for l, r in zip(linhas, rot):
        pred = l["qualidade_auto"] in QUALIDADES_RUINS
        real = r in ROTULOS_PRECISA_OCR
        tp += pred and real
        fp += pred and not real
        fn += (not pred) and real
        tn += (not pred) and not real
    prec = round(tp / (tp + fp), 4) if tp + fp else None
    rev = round(tp / (tp + fn), 4) if tp + fn else None
    if criterio_v2 is not None:                     # 2.1.0 (J3a): V2' com criterio fixado antes; V4' >= 0,90
        prop = round(k / len(sorteio), 4) if sorteio else None
        return {
            "v2": {"n_sorteio": len(sorteio), "n_completo": k, "prop_completo": prop, "ic95_wilson": ic,
                   "rotulos_sorteio": dict(Counter(sorteio)),
                   "rotulos_baixa_concordancia": dict(Counter(r for l, r in zip(linhas, rot)
                                                             if l["amostra"] == "BAIXA_CONCORDANCIA")),
                   "criterio_prop_min": criterio_v2, "aprovado": prop is not None and prop >= criterio_v2},
            "v4": {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "precisao": prec, "revocacao": rev,
                   "criterio_revocacao_min": 0.9, "ajustar_limiares": (rev is not None and rev < 0.9),
                   "aprovado": rev is not None and rev >= 0.9},
        }
    return {
        "v2": {"n_sorteio": len(sorteio), "n_completo": k,
               "prop_completo": round(k / len(sorteio), 4) if sorteio else None,
               "ic95_wilson": ic, "rotulos_sorteio": dict(Counter(sorteio)),
               "rotulos_baixa_concordancia": dict(Counter(r for l, r in zip(linhas, rot)
                                                         if l["amostra"] == "BAIXA_CONCORDANCIA"))},
        "v4": {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "precisao": prec, "revocacao": rev,
               "criterio_revocacao_min": 0.9,
               "ajustar_limiares": (rev is not None and rev < 0.9)},
    }


def avaliar_v5(linhas: list[dict]) -> dict:
    """V5: proporcao de COMPLETO nas paginas aceitas pelo OCR; criterio pre-registrado: >= 0,80."""
    faltam = [l["ordem"] for l in linhas if l.get("rotulo", "").strip().upper() not in ROTULOS]
    if faltam:
        raise ValueError(f"rotulos ausentes ou invalidos nas linhas (ordem): {faltam[:20]}; validos: {list(ROTULOS)}")
    rot = [l["rotulo"].strip().upper() for l in linhas]
    k, n = sum(1 for r in rot if r == "COMPLETO"), len(rot)
    prop = round(k / n, 4) if n else None
    por_cat: dict[str, Counter] = defaultdict(Counter)
    for l, r in zip(linhas, rot):
        por_cat[l.get("categoria", "")][r] += 1
    return {"v5": {"n": n, "n_completo": k, "prop_completo": prop, "ic95_wilson": wilson(k, n),
                   "rotulos": dict(Counter(rot)), "rotulos_por_categoria": {c: dict(v) for c, v in sorted(por_cat.items())},
                   "criterio_prop_min": CRITERIO_V5,
                   "aprovado": (prop is not None and prop >= CRITERIO_V5)}}


# ----------------------------------------------------------------- publicacao

def destino_publicacao(raiz: Path, destino_rel: str) -> Path:
    destino = (raiz / destino_rel).resolve()
    if not destino.is_relative_to(raiz.resolve()):
        raise ValueError("Destino fora da raiz do projeto")
    if destino.exists():
        raise FileExistsError(f"Saida existente, sem sobrescrita: {destino}")
    return destino


def pasta_temporaria(raiz: Path, destino_rel: str) -> Path:
    """2.1.1: a pasta temporaria da publicacao, criada antes, para as tabelas gravadas em blocos."""
    destino = destino_publicacao(raiz, destino_rel)
    destino.parent.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix=".cd04_tmp_", dir=destino.parent))


def publicar(raiz: Path, destino_rel: str, arquivos: dict[str, Any], manifesto: dict, nome_manifesto: str,
             pronto: Optional[Path] = None) -> Path:
    """Publica em pasta nova, sem sobrescrita: tudo vai para uma pasta temporaria e so no fim e renomeado.
    2.1.1: 'pronto' e a pasta temporaria ja criada (com as tabelas gravadas em blocos); ela e apagada se der erro."""
    try:
        destino = destino_publicacao(raiz, destino_rel)
    except Exception:
        if pronto is not None and pronto.exists():
            shutil.rmtree(pronto)
        raise
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = pronto if pronto is not None else Path(tempfile.mkdtemp(prefix=".cd04_tmp_", dir=destino.parent))
    try:
        for nome, obj in arquivos.items():
            alvo = tmp / nome
            alvo.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(obj, pd.DataFrame):
                if nome.endswith(".csv"):
                    obj.to_csv(alvo, index=False, encoding="utf-8")
                else:
                    obj.to_parquet(alvo, index=False)
            else:
                alvo.write_bytes(obj)
        manifesto = dict(manifesto)
        manifesto["outputs_sha256"] = {str(p.relative_to(tmp)): sha256_arquivo(p)
                                       for p in sorted(tmp.rglob("*")) if p.is_file()}
        (tmp / nome_manifesto).write_bytes(json_bytes(manifesto))
        os.rename(tmp, destino)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    return destino


# ----------------------------------------------------------------- 2.1.1: textos fora da memoria

BLOCO_LINHAS = 2000
BLOCO_CHARS = 4_000_000          # 2.1.1: um bloco fecha com 2000 linhas ou 4 milhoes de caracteres de texto
LOTE_LEITURA = 256               # 2.1.1: linhas por lote na leitura dos parquets com texto


class TextosEmDisco:
    """2.1.1: guarda textos (com a chave id, pagina) fora da memoria, na ordem de chegada, num parquet temporario
    gravado em blocos; a leitura devolve (chave, texto) na mesma ordem, em blocos."""

    def __init__(self, caminho: Path):
        self.caminho, self.buf, self.n, self._w, self._chars = caminho, [], 0, None, 0

    def acrescentar(self, chave: tuple[int, int], texto: str) -> None:
        self.buf.append((chave, texto))
        self.n += 1
        self._chars += len(texto) if isinstance(texto, str) else 0
        if len(self.buf) >= BLOCO_LINHAS or self._chars >= BLOCO_CHARS:
            self._descarregar()

    def _descarregar(self) -> None:
        import pyarrow as pa
        import pyarrow.parquet as pq
        if not self.buf:
            return
        tab = pa.table({"id": pa.array([c[0] for c, _ in self.buf], type=pa.int64()),
                        "pagina": pa.array([c[1] for c, _ in self.buf], type=pa.int64()),
                        "texto": pa.array([t for _, t in self.buf], type=pa.large_string())})
        if self._w is None:
            self._w = pq.ParquetWriter(str(self.caminho), tab.schema)
        self._w.write_table(tab)
        self.buf, self._chars = [], 0

    def fechar(self) -> None:
        self._descarregar()
        if self._w is not None:
            self._w.close()
            self._w = None

    def ler(self) -> Iterator[tuple[tuple[int, int], str]]:
        self.fechar()
        if not self.n:
            return
        import pyarrow.parquet as pq
        for lote in pq.ParquetFile(str(self.caminho)).iter_batches(batch_size=LOTE_LEITURA):
            for i, pg, t in zip(lote.column("id").to_pylist(), lote.column("pagina").to_pylist(),
                                lote.column("texto").to_pylist()):
                yield (int(i), int(pg)), t


def gravar_parquet_em_blocos(destino: Path, linhas: list[dict], textos: Iterator[tuple[tuple[int, int], str]],
                             chave: Any, montar: Any, campo: str = "texto") -> int:
    """2.1.1: grava a mesma tabela que montar(linhas com o texto).to_parquet(index=False) gravaria, em blocos.
    O esquema (tipos e metadados do pandas) vem da tabela inteira com o texto vazio; cada bloco recebe os textos na
    ordem, conferidos pela chave. Devolve o numero de linhas gravadas."""
    import pyarrow as pa
    import pyarrow.parquet as pq
    inteira = montar([dict(x, **{campo: ""}) for x in linhas])
    if not len(inteira):
        inteira.to_parquet(destino, index=False)
        return 0
    esquema = pa.Schema.from_pandas(inteira, preserve_index=False)
    del inteira
    n = 0
    with pq.ParquetWriter(str(destino), esquema) as w:
        def escrever(bloco: list[dict]) -> int:
            df = montar(bloco)
            if len(df):
                w.write_table(pa.Table.from_pandas(df, schema=esquema, preserve_index=False))
            return len(df)
        bloco, chars = [], 0
        for x in linhas:                                         # o bloco fecha por linhas ou por caracteres
            k, t = next(textos)
            if k != chave(x):
                raise RuntimeError(f"textos fora de ordem: {k} no lugar de {chave(x)}")
            y = dict(x)
            y[campo] = t
            bloco.append(y)
            chars += len(t) if isinstance(t, str) else 0
            if len(bloco) >= BLOCO_LINHAS or chars >= BLOCO_CHARS:
                n += escrever(bloco)
                bloco, chars = [], 0
        if bloco:
            n += escrever(bloco)
    return n


class GravadorBlocos:
    """2.1.1: grava linhas (dicts) num parquet em blocos, com o esquema fixado antes (o da tabela inteira)."""

    def __init__(self, destino: Path, esquema: Any, colunas: list[str]):
        import pyarrow.parquet as pq
        self.esquema, self.colunas, self.buf, self.n, self._chars = esquema, colunas, [], 0, 0
        self.w = pq.ParquetWriter(str(destino), esquema)

    def acrescentar(self, linhas: list[dict]) -> None:
        for x in linhas:
            self.buf.append(x)
            t = x.get("texto")
            self._chars += len(t) if isinstance(t, str) else 0
            if len(self.buf) >= BLOCO_LINHAS or self._chars >= BLOCO_CHARS:
                self._descarregar()

    def _descarregar(self) -> None:
        import pyarrow as pa
        if self.buf:
            df = pd.DataFrame(self.buf, columns=self.colunas)
            self.w.write_table(pa.Table.from_pandas(df, schema=self.esquema, preserve_index=False))
            self.n += len(self.buf)
            self.buf, self._chars = [], 0

    def fechar(self) -> None:
        self._descarregar()
        self.w.close()


def textos_de_paginas(caminho: Path, chaves: set) -> dict[tuple[int, int], str]:
    """2.1.1: texto nativo de algumas paginas, lido em blocos de um parquet de paginas (cd04_v1/v3)."""
    import pyarrow.parquet as pq
    out: dict[tuple[int, int], str] = {}
    if not chaves:
        return out
    for lote in pq.ParquetFile(str(caminho)).iter_batches(batch_size=LOTE_LEITURA, columns=["id", "pagina", "texto"]):
        for i, pg, t in zip(lote.column("id").to_pylist(), lote.column("pagina").to_pylist(),
                            lote.column("texto").to_pylist()):
            k = (int(i), int(pg))
            if k in chaves:
                out[k] = txt(t)
    return out


def imprimir_memoria() -> None:
    """2.1.1: picos de memoria (KiB) do processo principal e do maior processo filho, para o roteiro."""
    try:
        import resource
        p = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        f = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        print(f"MEMORIA: principal_kb={p} filhos_kb={f}", flush=True)
    except (ImportError, OSError):
        pass


def yaml_fonte_cd02(id_fonte: str = "fnet_cd04_v1", saida: str = SAIDA_PADRAO, cd03_nome: str = "cd03_v1") -> bytes:
    return ("# Fonte sugerida para config/fontes_textuais.yaml (CD02). INATIVA: revisar antes de ativar.\n"
            "fontes:\n"
            f"  - id: {id_fonte}\n"
            "    ativo: false\n"
            "    tipo: relatorios\n"
            "    adapter: local_parquet\n"
            f"    path: {saida}/cd04_entrada_cd02.parquet\n"
            "    language: pt\n"
            "    available_equals_published: false\n"
            f'    availability_evidence: "FNET dataEntrega registrada pelo CD03 ({cd03_nome}); evidencia por linha"\n'
            '    license_note: "Documentos regulatorios publicos do Fundos.Net (B3/CVM)"\n').encode("utf-8")


# ----------------------------------------------------------------- execucao

def resumo(docs: list[dict], paginas: list[dict]) -> dict:
    v1 = [p["f1_pypdf"] for p in paginas if p["f1_pypdf"] is not None]
    v1.sort()
    return {
        "documentos_d1": len(docs),
        "classe_extracao": dict(Counter(r["classe_extracao"] for r in docs)),
        "idioma": dict(Counter(r["idioma"] for r in docs if r["idioma"])),
        "entrada_cd02": sum(1 for r in docs if not r["motivo_fora_cd02"]),
        "fora_cd02_por_motivo": dict(Counter(r["motivo_fora_cd02"] for r in docs if r["motivo_fora_cd02"])),
        "paginas": len(paginas),
        "paginas_por_qualidade": dict(Counter(p["qualidade"] for p in paginas)),
        "paginas_para_ocr": sum(1 for p in paginas if p["qualidade"] in QUALIDADES_RUINS),
        "v1_paginas_comparadas": len(v1),
        "v1_f1_mediana": v1[len(v1) // 2] if v1 else None,
        "v1_paginas_f1_abaixo_limiar": sum(1 for f in v1 if f < LIMIARES["f1_baixa_concordancia"]),
        "v1_status_documentos": dict(Counter(r["v1_status"].split(":")[0] for r in docs if r["v1_status"])),
        "caracteres_entrada_cd02": sum(r["n_chars_texto"] for r in docs if not r["motivo_fora_cd02"]),
    }


def _extrair_tarefa(args: tuple) -> tuple[dict, list[dict]]:
    """Unidade de trabalho de um processo filho (2.1.0)."""
    raiz_s, d, com_v1 = args
    return extrair_documento(Path(raiz_s), d, com_v1)


def extrair_todos(raiz: Path, docs_in: list[dict], com_v1: bool, workers: int = 1,
                  prog: Optional[Progresso] = None, textos_doc: Optional[TextosEmDisco] = None,
                  textos_pag: Optional[TextosEmDisco] = None) -> tuple[list[dict], list[dict]]:
    """Extrai na ordem de entrada (id). Com workers > 1, em processos separados; cada documento e independente,
    entao o resultado e o mesmo de 1 processo (so o tempo por documento muda).
    2.1.1: com textos_doc e textos_pag, os textos vao para o disco assim que chegam e ficam vazios na memoria."""
    docs: list[dict] = []
    paginas: list[dict] = []
    t0 = time.time()
    if prog is not None:
        prog.inicio(len(docs_in), "extrair texto nativo")

    def receber(k: int, r: dict, pgs: list[dict]) -> None:
        r["motivo_fora_cd02"] = motivo_fora_cd02(r)
        if textos_doc is not None:
            textos_doc.acrescentar((int(r["id"]), 0), r["texto"])
            r["texto"] = ""
        if textos_pag is not None:
            for p in pgs:
                textos_pag.acrescentar((int(p["id"]), int(p["pagina"])), p["texto"])
                p["texto"] = ""
        docs.append(r)
        paginas.extend(pgs)
        if prog is not None:
            prog.atualizar(k)
        if k % 250 == 0 or k == len(docs_in):
            print(f"  [{k}/{len(docs_in)}] {time.time() - t0:.0f}s", flush=True)

    if workers <= 1 or len(docs_in) < 2:
        for k, d in enumerate(docs_in, 1):
            r, pgs = extrair_documento(raiz, d, com_v1=com_v1)
            receber(k, r, pgs)
    else:
        import multiprocessing as mp
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=workers, mp_context=mp.get_context("spawn")) as ex:
            tarefas = [(str(raiz), d, com_v1) for d in docs_in]
            for k, (r, pgs) in enumerate(ex.map(_extrair_tarefa, tarefas, chunksize=4), 1):
                receber(k, r, pgs)
    return docs, paginas


def executar_extracao(a: argparse.Namespace) -> int:
    raiz = a.root.resolve()
    esc = bool(getattr(a, "escala346", False))
    so_piloto = bool(getattr(a, "so_piloto", False))
    workers = max(1, int(getattr(a, "workers", 1) or 1))
    versao = ESCALA346["versao_extrair"] if esc else VERSAO
    a.cd03 = getattr(a, "cd03", None) or (ESCALA346["cd03"] if esc else CD03_PADRAO)
    a.output_dir = a.output_dir or (ESCALA346["saida_extrair"] if esc else SAIDA_PADRAO)
    prog = _progresso(a, "extrair")
    if so_piloto and (not esc or a.write):
        print("ERRO: --so-piloto e so para a previa da escala (--escala346 sem --write).")
        return 2
    docs_in, fiis_por_cnpj, insumos = ler_cd03(raiz, a.cd03)
    ref: dict[int, str] = {}
    ref_dir = ""
    if esc:
        ref_dir = getattr(a, "referencia_ve0", None) or ESCALA346["referencia_extrair"]
        try:
            ref, ins_ref, _ = ler_referencia_ve0(raiz, ref_dir)
        except (FileNotFoundError, RuntimeError) as e:
            print("ERRO:", e)
            return 2
        insumos.update(ins_ref)
        if so_piloto:
            docs_in = [d for d in docs_in if d["id"] in ref]
    if a.limite is not None:
        if a.write:
            print("ERRO: --limite so e permitido na pre-visualizacao (publicacao exige todos os documentos).")
            return 2
        docs_in = docs_in[: a.limite]
    print(f"=== {versao} (revisao {REVISAO_SCRIPT}) | extrair | entrada {a.cd03} | documentos D1: {len(docs_in)}"
          f"{' (so os do piloto)' if so_piloto else ''} | V1: {'sim' if not a.sem_v1 else 'nao'} | "
          f"processos: {workers} ===", flush=True)
    if a.write:
        try:
            destino_publicacao(raiz, a.output_dir)
        except FileExistsError as e:
            print("ERRO:", e)
            prog.fim(2, str(e))
            return 2
    trabalho = Path(tempfile.mkdtemp(prefix="cd04_textos_"))     # 2.1.1: textos fora da memoria (apagado no fim)
    try:
        return _extrair_e_publicar(a, raiz, esc, so_piloto, workers, versao, prog, docs_in, fiis_por_cnpj, insumos,
                                   ref, ref_dir, trabalho)
    finally:
        shutil.rmtree(trabalho, ignore_errors=True)


def _extrair_e_publicar(a: argparse.Namespace, raiz: Path, esc: bool, so_piloto: bool, workers: int, versao: str,
                        prog: Progresso, docs_in: list[dict], fiis_por_cnpj: dict, insumos: dict, ref: dict,
                        ref_dir: str, trabalho: Path) -> int:
    td, tp = TextosEmDisco(trabalho / "documentos.parquet"), TextosEmDisco(trabalho / "paginas.parquet")
    docs, paginas = extrair_todos(raiz, docs_in, not a.sem_v1, workers, prog, textos_doc=td, textos_pag=tp)
    res = resumo(docs, paginas)
    print("\n--- Contagens ---")
    for chave, v in res.items():
        print(f"{chave}: {json.dumps(v, ensure_ascii=False)}")
    tab = pd.DataFrame([{"categoria": r["categoria"], "classe": r["classe_extracao"]} for r in docs])
    if len(tab):
        print("\n--- Classe de extracao por categoria ---")
        print(pd.crosstab(tab["categoria"], tab["classe"], margins=True).to_string())
    ve0 = None
    if esc:
        presentes = {r["id"] for r in docs}
        ref_cmp = ref if a.limite is None else {i: x for i, x in ref.items() if i in presentes}
        ve0 = conferir_ve0(docs, ref_cmp, ref_dir)
        ve0["parcial"] = a.limite is not None
        imprimir_ve0(ve0)
        res["ve0"] = {k: ve0[k] for k in ("n_referencia", "n_iguais", "n_divergentes", "n_ausentes", "aprovado")}
    semente_v2 = ESCALA346["semente"] if esc else SEMENTE
    auditoria = amostra_auditoria(docs, paginas, a.n_sorteio, a.n_baixa, semente=semente_v2,
                                  excluir=set(ref) if esc else None)
    print(f"\nAmostra de auditoria V2{chr(39) if esc else ''}: {len(auditoria)} paginas "
          f"({sum(1 for l in auditoria if l['amostra'] == 'SORTEIO')} sorteadas, "
          f"{sum(1 for l in auditoria if l['amostra'] == 'BAIXA_CONCORDANCIA')} de baixa concordancia)")
    if esc and not ve0["aprovado"]:
        print("\nV-E0 REPROVADA: os documentos do piloto nao reproduzem a referencia. Nada foi publicado; "
              "a decisao volta para aprovacao.")
        prog.fim(3, "V-E0 reprovada")
        return 3
    if not a.write:
        # 2.1.1: as tabelas inteiras sem texto, como na gravacao, para a previa medir esse pico de memoria
        cols_pag = ["id", "pagina", "qualidade", "n_chars", "n_imagens", "prop_letras", "prop_digitos", "prop_estranhos",
                    "prop_func_pt", "prop_func_en", "f1_pypdf", "texto"]
        _ = (pd.DataFrame([dict(x, texto="") for x in docs], columns=list(docs[0].keys()) if docs else []),
             pd.DataFrame(paginas, columns=cols_pag))
        del _
        print("\nPRE-VISUALIZACAO: nada publicado. Use --write para publicar em", a.output_dir)
        prog.fim(0, "previa concluida")
        return 0
    if a.sem_v1:
        print("ERRO: a publicacao exige V1 (remova --sem-v1).")
        return 2
    por_id = {r["id"]: r for r in docs}
    textos_aud = {}
    if auditoria:                                                # 2.1.1: so o texto das paginas da amostra
        chaves = {(int(l["id"]), int(l["pagina"])) for l in auditoria}
        textos_aud = {k: t for k, t in tp.ler() if k in chaves}
    for l in auditoria:
        l["texto_extraido"] = textos_aud.get((int(l["id"]), int(l["pagina"])), l["texto_extraido"])
    imagens = {l["imagem"]: renderizar_png(raiz / l["arquivo_original"], l["pagina"]) for l in auditoria}
    cols_doc = [c for c in docs[0].keys()] if docs else []
    cols_pag = ["id", "pagina", "qualidade", "n_chars", "n_imagens", "prop_letras", "prop_digitos", "prop_estranhos",
                "prop_func_pt", "prop_func_en", "f1_pypdf", "texto"]
    df_conc = pd.DataFrame(paginas, columns=cols_pag)[["id", "pagina", "qualidade", "n_chars", "f1_pypdf"]].copy()
    ocr = pd.DataFrame([{"id": p["id"], "pagina": p["pagina"], "qualidade": p["qualidade"], "n_chars": p["n_chars"],
                         "categoria": por_id[p["id"]]["categoria"], "fiis": por_id[p["id"]]["fiis"],
                         "classe_documento": por_id[p["id"]]["classe_extracao"],
                         "arquivo_original": por_id[p["id"]]["arquivo_original"]}
                        for p in paginas if p["qualidade"] in QUALIDADES_RUINS],
                       columns=["id", "pagina", "qualidade", "n_chars", "categoria", "fiis", "classe_documento",
                                "arquivo_original"])
    arquivos: dict[str, Any] = {
        "cd04_concordancia_paginas.parquet": df_conc,
        "cd04_documento_fii.parquet": documento_fii(docs, fiis_por_cnpj),
        "cd04_paginas_para_ocr.csv": ocr,
        "cd04_fonte_cd02.yaml": (yaml_fonte_cd02("fnet_cd04_v3", a.output_dir, Path(a.cd03).name) if esc
                                 else yaml_fonte_cd02()),
        "cd04_auditoria_v2.csv": csv_auditoria(auditoria),
        "cd04_auditoria_v2_instrucoes.txt": (INSTRUCOES_AUDITORIA_V2_346 if esc else INSTRUCOES_AUDITORIA).encode("utf-8"),
        **imagens,
    }
    if esc:
        arquivos["auditoria_v2.html"] = pagina_auditoria(
            auditoria, "v2", "Auditoria V2' do CD04 v3 — fundos novos (escala 346)", "Texto extraído pelo CD04",
            "cd04_auditoria_v2_346_rotulada.csv")
    manifesto = {
        "versao_metodologica": versao, "revisao_script": REVISAO_SCRIPT, "gerado_utc": agora_utc(),
        "script": {"caminho": str(Path(__file__).resolve()), "sha256": sha256_arquivo(Path(__file__).resolve())},
        "parametros": {"cd03": a.cd03, "metodo": METODO, "limiares": LIMIARES, "semente_v2": semente_v2,
                       "workers": workers,
                       "n_sorteio_v2": a.n_sorteio, "n_baixa_v2": a.n_baixa, "min_por_categoria_v2": MIN_POR_CATEGORIA,
                       "escala_imagem": ESCALA_IMAGEM, "separador_pagina": repr(SEPARADOR_PAGINA),
                       "funcionais_pt": sorted(FUNC_PT), "funcionais_en": sorted(FUNC_EN)},
        "bibliotecas": {"python": sys.version.split()[0], "pandas": pd.__version__,
                        "pypdfium2": versao_pacote("pypdfium2"), "pdfium": _versao_pdfium(),
                        "pypdf": versao_pacote("pypdf"), "pillow": versao_pacote("pillow")},
        "inputs_sha256": insumos, "contagens": res, "limites": LIMITES + (LIMITES_346 if esc else []),
    }
    if esc:
        manifesto["escala346"] = {"proposta": "proposta_fnet_escala_346_v1.md (J2a e J3a, 'ok' em 29/11/2026)",
                                  "fundos_novos": ESCALA346["fundos_novos"], "referencia_ve0": ref_dir,
                                  "n_documentos_piloto": len(ref),
                                  "n_documentos_novos": sum(1 for r in docs if r["id"] not in ref),
                                  "criterios": {"v2_prop_completo_min": ESCALA346["criterio_v2_prop_min"],
                                                "v4_revocacao_min": ESCALA346["criterio_v4_revocacao_min"]}}
        manifesto["ve0"] = ve0
    try:
        pub_tmp = pasta_temporaria(raiz, a.output_dir)
    except FileExistsError as e:
        print("ERRO:", e)
        prog.fim(2, str(e))
        return 2
    try:                                                         # 2.1.1: tabelas com texto gravadas em blocos
        print("gravando as tabelas com texto, em blocos", flush=True)
        chave_doc = lambda r: (int(r["id"]), 0)                  # noqa: E731
        gravar_parquet_em_blocos(pub_tmp / "cd04_documentos.parquet", docs, td.ler(), chave_doc,
                                 lambda ls: pd.DataFrame(ls, columns=cols_doc))
        gravar_parquet_em_blocos(pub_tmp / "cd04_paginas.parquet", paginas, tp.ler(),
                                 lambda p: (int(p["id"]), int(p["pagina"])), lambda ls: pd.DataFrame(ls, columns=cols_pag))
        gravar_parquet_em_blocos(pub_tmp / "cd04_entrada_cd02.parquet", docs, td.ler(), chave_doc,
                                 lambda ls: entrada_cd02(ls, Path(a.cd03).name))
        destino = publicar(raiz, a.output_dir, arquivos, manifesto, "cd04_manifesto.json", pronto=pub_tmp)
    except FileExistsError as e:
        print("ERRO:", e)
        prog.fim(2, str(e))
        return 2
    finally:
        if pub_tmp.exists():
            shutil.rmtree(pub_tmp)
    print("\nPUBLICADO EM:", destino)
    prog.fim(0, f"publicado em {a.output_dir}")
    return 0


def _versao_pdfium() -> str:
    try:
        import pypdfium2.version as v
        return str(getattr(v, "PDFIUM_INFO", "desconhecida"))
    except Exception:
        return "desconhecida"


def executar_avaliacao(a: argparse.Namespace) -> int:
    raiz = a.root.resolve()
    planilha = getattr(a, "planilha", "v2") or "v2"
    v5 = planilha == "v5"
    esc = bool(getattr(a, "escala346", False))
    if esc:
        cd04_dir = getattr(a, "cd04", None) or ESCALA346["saida_ocr" if v5 else "saida_extrair"]
        saida = getattr(a, "output_avaliacao", None) or ESCALA346["saida_avaliacao_v5" if v5 else "saida_avaliacao_v2"]
    else:
        cd04_dir = getattr(a, "cd04", None) or (SAIDA_V2 if v5 else SAIDA_PADRAO)
        saida = getattr(a, "output_avaliacao", None) or (SAIDA_AVALIACAO_V5 if v5 else SAIDA_AVALIACAO)
    if not a.auditoria:
        print("ERRO: informe --auditoria <csv rotulado>.")
        return 2
    caminho = Path(a.auditoria).resolve()
    publicada_csv = raiz / cd04_dir / f"cd04_auditoria_{planilha}.csv"
    if not publicada_csv.is_file():
        print(f"ERRO: planilha publicada nao encontrada: {publicada_csv}")
        return 2
    with publicada_csv.open(encoding="utf-8-sig", newline="") as f:
        publicada = list(csv.DictReader(f))
    try:
        linhas = conferir_rotulada(ler_csv_rotulado(caminho), publicada)
        res = avaliar_v5(linhas) if v5 else avaliar_auditoria(
            linhas, criterio_v2=ESCALA346["criterio_v2_prop_min"] if esc else None)
    except ValueError as e:
        print("ERRO:", e)
        return 2
    if esc:
        versao = ESCALA346["versao_ocr" if v5 else "versao_extrair"]
    else:
        versao = VERSAO_OCR if v5 else VERSAO
    print(f"=== {versao} (revisao {REVISAO_SCRIPT}) | avaliar {planilha}{chr(39) if esc else ''} | "
          f"{len(linhas)} paginas rotuladas ===")
    print(json.dumps(res, ensure_ascii=False, indent=2))
    if esc:
        if v5:
            print(f"V5': {'APROVADA' if res['v5']['aprovado'] else 'REPROVADA'} (COMPLETO {res['v5']['n_completo']} "
                  f"de {res['v5']['n']}; criterio >= {CRITERIO_V5})")
        else:
            print(f"V2': {'APROVADA' if res['v2']['aprovado'] else 'REPROVADA'} (COMPLETO {res['v2']['n_completo']} "
                  f"de {res['v2']['n_sorteio']} sorteadas; criterio >= {ESCALA346['criterio_v2_prop_min']}; "
                  f"Wilson {res['v2']['ic95_wilson']})")
            print(f"V4': {'APROVADA' if res['v4']['aprovado'] else 'REPROVADA'} (revocacao {res['v4']['revocacao']}; "
                  f"criterio >= 0,90)")
        if (v5 and not res["v5"]["aprovado"]) or (not v5 and not (res["v2"]["aprovado"] and res["v4"]["aprovado"])):
            print("AVISO: reprovacao na auditoria dos fundos novos: pela J3a, o caso volta como decisao.")
    if not v5 and res["v4"]["ajustar_limiares"]:
        print("AVISO: revocacao das marcas de qualidade abaixo de 0,9: propor ajuste dos limiares (E2).")
    if v5 and not res["v5"]["aprovado"] and not esc:
        print("AVISO: V5 reprovado (proporcao de COMPLETO < 0,80): a decisao (O1-B/C ou O2-B) volta para aprovacao.")
    if not a.write:
        print("\nPRE-VISUALIZACAO: nada publicado. Use --write para publicar em", saida)
        return 0
    manifesto = {"versao_metodologica": versao, "revisao_script": REVISAO_SCRIPT, "gerado_utc": agora_utc(),
                 "planilha": planilha, "escala346": esc, "resultado": res,
                 "inputs_sha256": {caminho.name: sha256_arquivo(caminho),
                                   str(publicada_csv.relative_to(raiz)): sha256_arquivo(publicada_csv)},
                 "script": {"sha256": sha256_arquivo(Path(__file__).resolve())}}
    nomes = (("cd04_auditoria_v5_rotulada.csv", "cd04_avaliacao_v5.json") if v5 else
             ("cd04_auditoria_v2_rotulada.csv", "cd04_avaliacao_v2_v4.json"))
    try:
        destino = publicar(raiz, saida, {nomes[0]: caminho.read_bytes(), nomes[1]: json_bytes(res)},
                           manifesto, "cd04_avaliacao_manifesto.json")
    except FileExistsError as e:
        print("ERRO:", e)
        return 2
    print("\nPUBLICADO EM:", destino)
    return 0


# ----------------------------------------------------------------- v2: motor de OCR (Tesseract por subprocesso)

def tesseract_info() -> dict:
    """Versao, idiomas, sha256 do modelo 'por' e versoes dos pacotes do sistema (para o manifesto)."""
    exe = shutil.which("tesseract")
    if not exe:
        raise RuntimeError("tesseract nao encontrado no PATH (instalar tesseract-ocr e tesseract-ocr-por)")
    v = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=60)
    versao_linhas = [s.strip() for s in (v.stdout + v.stderr).splitlines() if s.strip()]
    lst = subprocess.run([exe, "--list-langs"], capture_output=True, text=True, timeout=60)
    linhas = [s.strip() for s in (lst.stdout + lst.stderr).splitlines() if s.strip()]
    cab = next((k for k, s in enumerate(linhas) if s.startswith("List of available languages")), None)
    idiomas = linhas[cab + 1:] if cab is not None else []
    if OCR["idioma"] not in idiomas:
        raise RuntimeError(f"modelo '{OCR['idioma']}' ausente no tesseract (idiomas: {idiomas})")
    m = re.search(r'"([^"]+)"', linhas[cab]) if cab is not None else None
    candidatos = ([Path(m.group(1))] if m else []) + [Path(p) for p in (
        os.environ.get("TESSDATA_PREFIX", ""), "/usr/share/tesseract-ocr/5/tessdata",
        "/usr/share/tesseract-ocr/4.00/tessdata", "/usr/local/share/tessdata") if p]
    modelo = next((c / f"{OCR['idioma']}.traineddata" for c in candidatos
                   if (c / f"{OCR['idioma']}.traineddata").is_file()), None)
    dpkg = {}
    if shutil.which("dpkg-query"):
        for pkg in ("tesseract-ocr", "tesseract-ocr-por", "libtesseract5", "liblept5"):
            r = subprocess.run(["dpkg-query", "-W", "-f=${Version}", pkg], capture_output=True, text=True)
            dpkg[pkg] = r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else "ausente"
    versao = versao_linhas[0].split()[-1] if versao_linhas else "?"
    return {"executavel": exe, "versao": versao, "versao_completa": versao_linhas[:4], "idiomas": idiomas,
            "modelo": str(modelo) if modelo else "nao_encontrado",
            "modelo_sha256": sha256_arquivo(modelo) if modelo else "nao_encontrado", "dpkg": dpkg}


def metodo_ocr_pagina(info: dict, dpi: int) -> str:
    return f"tesseract_{info['versao']}_{OCR['idioma']}_psm{OCR['psm']}_{dpi}dpi"


def ler_tsv_confiancas(caminho: Path) -> list[float]:
    """Confianca (0-100) das palavras nao vazias (nivel 5 do TSV do Tesseract)."""
    confs = []
    for linha in caminho.read_text(encoding="utf-8", errors="replace").splitlines()[1:]:
        partes = linha.split("\t")
        if len(partes) >= 12 and partes[0] == "5" and partes[11].strip():
            try:
                c = float(partes[10])
            except ValueError:
                continue
            if c >= 0:
                confs.append(c)
    return confs


def ocr_arquivo(png: Path, dpi: int, exe: str, timeout: int = OCR["timeout_s"]) -> dict:
    """Roda o Tesseract numa imagem; devolve texto, confiancas das palavras e erro ('' se ok)."""
    base = png.with_suffix("")
    env = dict(os.environ, OMP_THREAD_LIMIT=str(OCR["omp_thread_limit"]))
    cmd = [exe, str(png), str(base), "--dpi", str(dpi), "-l", OCR["idioma"], "--psm", str(OCR["psm"]),
           "-c", f"page_separator={OCR['page_separator']}", "txt", "tsv"]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout, env=env)
        if p.returncode != 0:
            msg = p.stderr.decode("utf-8", "replace").strip().replace("\n", " ")[:150]
            return {"erro": f"RETORNO_{p.returncode}:{msg}", "texto": "", "confs": [],
                    "segundos": round(time.time() - t0, 2)}
        texto = normalizar(base.with_suffix(".txt").read_text(encoding="utf-8", errors="replace"))
        texto = texto.replace("\f", "").strip()
        return {"erro": "", "texto": texto, "confs": ler_tsv_confiancas(base.with_suffix(".tsv")),
                "segundos": round(time.time() - t0, 2)}
    except subprocess.TimeoutExpired:
        return {"erro": f"TIMEOUT_{timeout}s", "texto": "", "confs": [], "segundos": round(time.time() - t0, 2)}
    finally:
        for p_ in (png, base.with_suffix(".txt"), base.with_suffix(".tsv")):
            try:
                p_.unlink()
            except FileNotFoundError:
                pass


def imagem_pagina(pdf, pagina: int, dpi: float, max_pixels: int = OCR["max_pixels"]):
    """Pagina renderizada em escala de cinza; reduz o dpi se passar de max_pixels. (imagem PIL 'L', dpi)."""
    pg = pdf[pagina - 1]
    try:
        larg, alt = pg.get_size()
        px = (larg * dpi / 72) * (alt * dpi / 72)
        if px > max_pixels:
            dpi = max(1, int(dpi * math.sqrt(max_pixels / px)))
        img = pg.render(scale=dpi / 72).to_pil().convert("L")
    finally:
        pg.close()
    return img, int(round(dpi))


def ocr_em_paralelo(tarefas: Iterator[tuple], exe: str, workers: int, rotulo: str,
                    total: Optional[int] = None, ao_progresso: Any = None) -> dict:
    """tarefas: (chave, imagem PIL, dpi). A renderizacao (pdfium) fica no processo principal; os
    Tesseracts rodam em paralelo como subprocessos. O resultado nao depende da ordem de execucao."""
    resultados: dict = {}
    t0 = time.time()
    with tempfile.TemporaryDirectory(prefix="cd04_ocr_") as td, ThreadPoolExecutor(max_workers=workers) as ex:
        pend: dict = {}

        def coletar(feitos):
            for fut in feitos:
                chave, dpi, sha = pend.pop(fut)
                r = fut.result()
                r.update(dpi=dpi, sha256_imagem=sha)
                resultados[chave] = r
                n = len(resultados)
                if ao_progresso is not None:
                    ao_progresso(n)
                if n % 50 == 0 or (total and n == total):
                    eta = (time.time() - t0) / n * (total - n) if total else 0
                    print(f"  [{rotulo}] {n}/{total or '?'} paginas | {time.time() - t0:.0f}s | "
                          f"faltam ~{eta / 60:.1f} min", flush=True)

        for k, (chave, img, dpi) in enumerate(tarefas):
            png = Path(td) / f"p{k:06d}.png"
            img.save(png, format="PNG", compress_level=1, dpi=(dpi, dpi))
            sha = hashlib.sha256(img.tobytes()).hexdigest()
            pend[ex.submit(ocr_arquivo, png, dpi, exe)] = (chave, dpi, sha)
            if len(pend) >= 2 * workers:
                feitos, _ = wait(list(pend), return_when=FIRST_COMPLETED)
                coletar(feitos)
        while pend:
            feitos, _ = wait(list(pend), return_when=FIRST_COMPLETED)
            coletar(feitos)
    return resultados


def resumo_confianca(confs: list[float]) -> tuple[Optional[float], int]:
    return (round(sum(confs) / len(confs), 2) if confs else None), len(confs)


def aceitar_ocr(texto: str, conf: Optional[float], n_imagens: int, limiar: float) -> tuple[str, str, str, dict]:
    """O3: aceito se as regras E2 derem OK/TABELA e a confianca media >= limiar."""
    m = metricas(texto)
    m["n_imagens"] = n_imagens
    q = qualidade_pagina(m)
    if q not in QUALIDADES_TEXTO:
        return "OCR_REJEITADO", "QUALIDADE_" + q, q, m
    if conf is None or conf < limiar:
        return "OCR_REJEITADO", "CONFIANCA_ABAIXO_DO_LIMIAR", q, m
    return "ACEITO", "", q, m


# ----------------------------------------------------------------- v2: V3 (OCR contra texto nativo)

TRADUCAO_CER = str.maketrans({"‘": "'", "’": "'", "‚": "'", "“": '"', "”": '"', "„": '"', "–": "-",
                              "—": "-", "−": "-", "‐": "-", "‑": "-", " ": " ", "•": "*",
                              "­": None, "​": None, "﻿": None, "\x02": None})


def palavras_cer(t: str) -> list[str]:
    """Normalizacao para a CER: NFKC (ligaduras), aspas/tracos tipograficos, hifen opcional; separa por espaco."""
    return unicodedata.normalize("NFKC", t).translate(TRADUCAO_CER).split()


def levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if len(a) < len(b):
        a, b = b, a
    anterior = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        atual = [i]
        for j, cb in enumerate(b, 1):
            atual.append(min(anterior[j] + 1, atual[j - 1] + 1, anterior[j - 1] + (ca != cb)))
        anterior = atual
    return anterior[-1]


def cer_independente_ordem(ref: str, hip: str, max_pares: int = V3["max_pares_palavras"]) -> dict:
    """CER independente da ordem de leitura (motivacao: Clausner et al., 2020), por pareamento de palavras:
    palavras identicas pareadas sem custo; as restantes pareadas de forma gulosa pela maior economia
    (len(a)+len(b)-distancia de edicao); o que sobra conta como remocao/insercao. Espacos nao contam.
    Toda pareacao e um roteiro de edicao valido, entao o resultado e conservador (>= erro minimo)."""
    pr, ph = palavras_cer(ref), palavras_cer(hip)
    n_ref = sum(len(w) for w in pr)
    if n_ref == 0:
        return {"cer": None, "erros": None, "n_chars_ref": 0, "aproximado": False}
    cr, ch = Counter(pr), Counter(ph)
    comum = cr & ch
    rr, hh = sorted((cr - comum).elements()), sorted((ch - comum).elements())
    aproximado = len(rr) * len(hh) > max_pares
    erros = 0
    if rr and hh and not aproximado:
        pares = []
        for i, a in enumerate(rr):
            for j, b in enumerate(hh):
                d = levenshtein(a, b)
                pares.append((-(len(a) + len(b) - d), d, i, j))
        pares.sort()
        ur, uh = set(), set()
        for _, d, i, j in pares:
            if i not in ur and j not in uh:
                ur.add(i)
                uh.add(j)
                erros += d
        erros += sum(len(rr[i]) for i in range(len(rr)) if i not in ur)
        erros += sum(len(hh[j]) for j in range(len(hh)) if j not in uh)
    else:
        erros = sum(map(len, rr)) + sum(map(len, hh))
    return {"cer": round(erros / n_ref, 5), "erros": erros, "n_chars_ref": n_ref, "aproximado": aproximado}


def semente_execucao(*partes: Any) -> int:
    return int(hashlib.sha256("|".join(map(str, (SEMENTE,) + partes)).encode()).hexdigest()[:8], 16)


def degradar(img300, condicao: str, semente: int, renderizar_em) -> Any:
    """Degradacao sintetica deterministica (semente por pagina e condicao). renderizar_em(dpi) -> imagem."""
    import io
    import numpy as np
    from PIL import Image, ImageFilter
    p = CONDICOES_V3[condicao]
    img = img300
    if "dpi_origem" in p:
        img = renderizar_em(p["dpi_origem"]).resize(img300.size, Image.BILINEAR)
    if "raio_gauss_px" in p:
        img = img.filter(ImageFilter.GaussianBlur(p["raio_gauss_px"]))
    if "sigma_ruido" in p or "prop_pixels" in p:
        rng = np.random.default_rng(semente)
        arr = np.asarray(img, dtype=np.float64)
        if "sigma_ruido" in p:
            arr = arr + rng.normal(0.0, p["sigma_ruido"], arr.shape)
        arr = np.clip(np.rint(arr), 0, 255).astype(np.uint8)
        if "prop_pixels" in p:
            mascara = rng.random(arr.shape) < p["prop_pixels"]
            branco = rng.random(arr.shape) < 0.5
            arr[mascara & branco] = 255
            arr[mascara & ~branco] = 0
        img = Image.fromarray(arr)
    if "jpeg_qualidade" in p:
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=p["jpeg_qualidade"])
        buf.seek(0)
        img = Image.open(buf).convert("L")
        img.load()
    return img


def amostra_v3(docs_por_id: dict[int, dict], paginas: list[dict], n: int, semente: int = SEMENTE + 3,
               excluir: Optional[set] = None) -> list[dict]:
    """Paginas com texto nativo bom (OK, sem objeto de imagem, >= 200 caracteres, F1 pdfium x pypdf >= 0,90),
    estratificadas por categoria (minimo 2), semente fixa. Na escala, so dos fundos novos (excluir = piloto)."""
    rnd = random.Random(semente)
    excluir = excluir or set()
    elegiveis = sorted((p for p in paginas
                        if p["id"] not in excluir
                        and p["qualidade"] == "OK" and int(p["n_imagens"] or 0) == 0
                        and int(p["n_chars"]) >= V3["min_chars"] and p["f1_pypdf"] is not None
                        and p["f1_pypdf"] >= V3["f1_pypdf_min"]
                        and docs_por_id[p["id"]]["formato"] == "pdf"
                        and docs_por_id[p["id"]]["classe_extracao"] in ("OK", "PARCIAL", "PRECISA_OCR")),
                       key=lambda p: (p["id"], p["pagina"]))
    por_cat: dict[str, list[dict]] = defaultdict(list)
    for p in elegiveis:
        por_cat[docs_por_id[p["id"]]["categoria"]].append(p)
    aloc = alocar({c: len(g) for c, g in por_cat.items()}, n, MIN_POR_CATEGORIA)
    escolhidas = []
    for c in sorted(aloc):
        escolhidas.extend(rnd.sample(por_cat[c], aloc[c]))
    return sorted(escolhidas, key=lambda p: (p["id"], p["pagina"]))


def _mediana(v: list[float]) -> Optional[float]:
    return round(statistics.median(v), 5) if v else None


def _quantil(v: list[float], q: float) -> Optional[float]:
    return round(float(pd.Series(v, dtype="float64").quantile(q)), 5) if v else None


def avaliar_v3(execucoes: list[dict]) -> dict:
    """Criterio de V3 (CER mediana na condicao limpa) e limiar de confianca pelo indice J de Youden
    (Youden, 1950; Fluss et al., 2005): execucao aceitavel = CER <= 10% (abaixo de 90% de acuracia
    de caracteres o OCR e 'ruim', Holley, 2009);
    limiar = t inteiro que maximiza sensibilidade + especificidade - 1 (empate: menor t)."""
    validas = [e for e in execucoes if e["cer"] is not None]
    limpa = [e["cer"] for e in validas if e["condicao"] == "limpa"]
    med_limpa = _mediana(limpa)
    conf = [(e["conf_media"] or 0.0) for e in validas]
    boa = [e["cer"] <= V3["cer_boa_max"] for e in validas]
    n_boas, n_ruins = sum(boa), len(boa) - sum(boa)
    curva = []
    for t in range(0, 101):
        sel = [e["cer"] for e, c in zip(validas, conf) if c >= t]
        sens = sum(1 for b, c in zip(boa, conf) if b and c >= t) / n_boas if n_boas else None
        espec = sum(1 for b, c in zip(boa, conf) if not b and c < t) / n_ruins if n_ruins else None
        curva.append({"t": t, "n_aceitas": len(sel), "sensibilidade": None if sens is None else round(sens, 4),
                      "especificidade": None if espec is None else round(espec, 4),
                      "youden_j": None if sens is None or espec is None else round(sens + espec - 1, 4),
                      "cer_mediana_aceitas": _mediana(sel), "cer_p90_aceitas": _quantil(sel, 0.9)})
    limiar = None
    if n_boas >= V3["min_execucoes_limiar"] and n_ruins >= V3["min_execucoes_limiar"]:
        melhor = max(c["youden_j"] for c in curva)
        limiar = next(c["t"] for c in curva if c["youden_j"] == melhor)
    por_cond = {}
    for cond in CONDICOES_V3:
        g = [e for e in validas if e["condicao"] == cond]
        por_cond[cond] = {"n": len(g), "cer_mediana": _mediana([e["cer"] for e in g]),
                          "cer_p90": _quantil([e["cer"] for e in g], 0.9),
                          "conf_mediana": _mediana([e["conf_media"] or 0.0 for e in g]),
                          "f1_palavras_mediana": _mediana([e["f1_palavras"] for e in g])}
    spearman = None
    if len(validas) >= 3:
        s = pd.DataFrame({"c": [e["conf_media"] or 0.0 for e in validas], "e": [e["cer"] for e in validas]})
        spearman = round(float(s["c"].rank().corr(s["e"].rank())), 4)
    aprovado = med_limpa is not None and med_limpa <= V3["cer_mediana_max"]
    status = "APROVADO" if aprovado and limiar is not None else ("REPROVADO_CER" if not aprovado
                                                                  else "REPROVADO_SEM_LIMIAR")
    return {"status": status, "n_paginas": len({(e["id"], e["pagina"]) for e in execucoes}),
            "n_execucoes": len(execucoes), "n_execucoes_com_erro_ocr": sum(1 for e in execucoes if e["erro_ocr"]),
            "n_cer_aproximada": sum(1 for e in validas if e["aproximado"]),
            "cer_mediana_limpa": med_limpa, "criterio_cer_mediana_max": V3["cer_mediana_max"],
            "n_execucoes_aceitaveis": n_boas, "n_execucoes_nao_aceitaveis": n_ruins,
            "limiar_confianca": limiar,
            "no_limiar": next((c for c in curva if c["t"] == limiar), None),
            "regra_limiar": (f"execucao aceitavel = CER <= {V3['cer_boa_max']}; limiar = t inteiro em [0, 100] que "
                             "maximiza o J de Youden (sensibilidade + especificidade - 1) da confianca media; "
                             f"empate: menor t; minimo de {V3['min_execucoes_limiar']} execucoes de cada grupo"),
            "spearman_confianca_cer": spearman, "por_condicao": por_cond,
            "curva": [c for c in curva if c["t"] % 5 == 0 or c["t"] == limiar]}


def executar_v3(raiz: Path, docs_por_id: dict[int, dict], paginas: list[dict], n: int, info: dict,
                workers: int, semente: int = SEMENTE + 3, excluir: Optional[set] = None,
                ao_progresso: Any = None, buscar_textos: Any = None) -> tuple[list[dict], dict]:
    import pypdfium2 as pdfium
    amostra = amostra_v3(docs_por_id, paginas, n, semente, excluir)
    por_chave = {(p["id"], p["pagina"]): p for p in amostra}
    if buscar_textos is not None:                               # 2.1.1: paginas sem texto na memoria
        achados = buscar_textos(set(por_chave))
        por_chave = {k: dict(p, texto=achados.get(k, "")) for k, p in por_chave.items()}

    def tarefas():
        for doc_id in sorted({p["id"] for p in amostra}):
            pdf = pdfium.PdfDocument(str(raiz / docs_por_id[doc_id]["arquivo_original"]))
            try:
                for p in [q for q in amostra if q["id"] == doc_id]:
                    img300, dpi = imagem_pagina(pdf, p["pagina"], OCR["dpi"])
                    for cond in CONDICOES_V3:
                        img = degradar(img300, cond, semente_execucao(doc_id, p["pagina"], cond),
                                       lambda d: imagem_pagina(pdf, p["pagina"], d * dpi / OCR["dpi"])[0])
                        yield (doc_id, p["pagina"], cond), img, dpi
            finally:
                pdf.close()

    for doc_id in sorted({p["id"] for p in amostra}):
        d = docs_por_id[doc_id]
        if sha256_arquivo(raiz / d["arquivo_original"]) != d["sha256_original"]:
            raise RuntimeError(f"V3: sha256 divergente no original do documento {doc_id}")
    print(f"V3: {len(amostra)} paginas x {len(CONDICOES_V3)} condicoes = {len(amostra) * len(CONDICOES_V3)} "
          "execucoes de OCR", flush=True)
    res = ocr_em_paralelo(tarefas(), info["executavel"], workers, "V3", total=len(amostra) * len(CONDICOES_V3),
                          ao_progresso=ao_progresso)
    execucoes = []
    for (doc_id, pag, cond), r in sorted(res.items()):
        ref = por_chave[(doc_id, pag)]["texto"]
        conf, n_pal = resumo_confianca(r["confs"])
        c = cer_independente_ordem(ref, r["texto"]) if not r["erro"] else \
            {"cer": None, "erros": None, "n_chars_ref": None, "aproximado": False}
        execucoes.append({"id": doc_id, "pagina": pag, "categoria": docs_por_id[doc_id]["categoria"],
                          "condicao": cond, "dpi": r["dpi"], "sha256_imagem": r["sha256_imagem"],
                          "conf_media": conf, "n_palavras": n_pal, "cer": c["cer"], "erros": c["erros"],
                          "n_chars_ref": c["n_chars_ref"], "aproximado": c["aproximado"],
                          "f1_palavras": f1_palavras(ref, r["texto"]), "erro_ocr": r["erro"],
                          "segundos": r["segundos"], "texto_ocr": r["texto"], "texto_referencia": ref})
    return execucoes, avaliar_v3(execucoes)


# ----------------------------------------------------------------- v2: leitura da cd04_v1 e reclassificacao

COLS_TEXTO_DOC = ("categoria", "tipo", "especie", "status", "versao", "data_entrega_local", "data_referencia", "fiis",
                  "cnpjs", "arquivo_original", "sha256_original", "formato", "classe_extracao", "idioma", "motivo",
                  "metodo", "v1_status", "texto", "sha256_texto", "motivo_fora_cd02")


def _py(v: Any) -> Any:
    """Valor do pandas/numpy como tipo do Python; ausente -> None."""
    if v is None or v is pd.NaT or v is pd.NA:
        return None
    if isinstance(v, float) and math.isnan(v):
        return None
    if hasattr(v, "item") and not isinstance(v, (str, bytes)):
        try:
            v = v.item()
        except (ValueError, AttributeError):
            pass
        if isinstance(v, float) and math.isnan(v):
            return None
    return v


def ler_cd04_v1(raiz: Path, pasta: str) -> tuple[list[dict], list[dict], pd.DataFrame, dict]:
    base = raiz / pasta
    arquivos = ["cd04_documentos.parquet", "cd04_paginas.parquet", "cd04_documento_fii.parquet"]
    faltam = [a for a in arquivos + ["cd04_manifesto.json"] if not (base / a).is_file()]
    if faltam:
        raise FileNotFoundError(f"Publicacao do CD04 v1 incompleta em {pasta}: faltam {faltam}")
    man = json.loads((base / "cd04_manifesto.json").read_text(encoding="utf-8"))
    insumos = {f"{pasta}/cd04_manifesto.json": sha256_arquivo(base / "cd04_manifesto.json")}
    for a in arquivos:
        sha = sha256_arquivo(base / a)
        if man.get("outputs_sha256", {}).get(a) != sha:
            raise RuntimeError(f"{pasta}/{a} difere do sha256 registrado no manifesto da publicacao")
        insumos[f"{pasta}/{a}"] = sha
    docs = []
    for rec in pd.read_parquet(base / "cd04_documentos.parquet").to_dict("records"):
        r = {k: _py(v) for k, v in rec.items()}
        for k in COLS_TEXTO_DOC:
            if k in r:
                r[k] = txt(r[k])
        r["id"] = int(r["id"])
        r["available_at"] = txt(r.get("available_at")) or None
        for k in [c for c in r if c.startswith("n_paginas")] + ["n_chars_texto"]:
            r[k] = int(r[k] or 0)
        docs.append(r)
    paginas = []
    for rec in pd.read_parquet(base / "cd04_paginas.parquet").to_dict("records"):
        p = {k: _py(v) for k, v in rec.items()}
        p.update(id=int(p["id"]), pagina=int(p["pagina"]), qualidade=txt(p["qualidade"]), texto=txt(p["texto"]),
                 n_chars=int(p["n_chars"] or 0), n_imagens=int(p["n_imagens"] or 0))
        paginas.append(p)
    docs.sort(key=lambda d: d["id"])
    paginas.sort(key=lambda p: (p["id"], p["pagina"]))
    return docs, paginas, pd.read_parquet(base / "cd04_documento_fii.parquet"), insumos


def ler_cd04_v1_leve(raiz: Path, pasta: str) -> tuple[list[dict], list[dict], pd.DataFrame, dict]:
    """2.1.1: como ler_cd04_v1, mas sem o texto das paginas (vazio) e com o texto do documento so onde a
    reclassificacao do OCR nao o refaz (documento que nao e PDF, ERRO, SEM_ORIGINAL ou sem paginas)."""
    import pyarrow.parquet as pq
    base = raiz / pasta
    arquivos = ["cd04_documentos.parquet", "cd04_paginas.parquet", "cd04_documento_fii.parquet"]
    faltam = [a for a in arquivos + ["cd04_manifesto.json"] if not (base / a).is_file()]
    if faltam:
        raise FileNotFoundError(f"Publicacao do CD04 v1 incompleta em {pasta}: faltam {faltam}")
    man = json.loads((base / "cd04_manifesto.json").read_text(encoding="utf-8"))
    insumos = {f"{pasta}/cd04_manifesto.json": sha256_arquivo(base / "cd04_manifesto.json")}
    for a in arquivos:
        sha = sha256_arquivo(base / a)
        if man.get("outputs_sha256", {}).get(a) != sha:
            raise RuntimeError(f"{pasta}/{a} difere do sha256 registrado no manifesto da publicacao")
        insumos[f"{pasta}/{a}"] = sha
    cols_doc = pq.read_schema(str(base / "cd04_documentos.parquet")).names
    cols_pag = pq.read_schema(str(base / "cd04_paginas.parquet")).names
    paginas = []
    for rec in pd.read_parquet(base / "cd04_paginas.parquet", columns=[c for c in cols_pag if c != "texto"]).to_dict("records"):
        rec = {c: (rec[c] if c != "texto" else "") for c in cols_pag}
        p = {k: _py(v) for k, v in rec.items()}
        p.update(id=int(p["id"]), pagina=int(p["pagina"]), qualidade=txt(p["qualidade"]), texto="",
                 n_chars=int(p["n_chars"] or 0), n_imagens=int(p["n_imagens"] or 0))
        paginas.append(p)
    com_paginas = {p["id"] for p in paginas}
    docs = []
    for rec in pd.read_parquet(base / "cd04_documentos.parquet", columns=[c for c in cols_doc if c != "texto"]).to_dict("records"):
        rec = {c: (rec[c] if c != "texto" else "") for c in cols_doc}
        r = {k: _py(v) for k, v in rec.items()}
        for k in COLS_TEXTO_DOC:
            if k in r:
                r[k] = txt(r[k])
        r["id"] = int(r["id"])
        r["available_at"] = txt(r.get("available_at")) or None
        for k in [c for c in r if c.startswith("n_paginas")] + ["n_chars_texto"]:
            r[k] = int(r[k] or 0)
        docs.append(r)
    precisa = {d["id"] for d in docs if d["formato"] != "pdf" or d["classe_extracao"] in ("ERRO", "SEM_ORIGINAL")
               or d["id"] not in com_paginas}
    if precisa and "texto" in cols_doc:
        textos = {}
        for lote in pq.ParquetFile(str(base / "cd04_documentos.parquet")).iter_batches(batch_size=LOTE_LEITURA,
                                                                                       columns=["id", "texto"]):
            for i, t in zip(lote.column("id").to_pylist(), lote.column("texto").to_pylist()):
                if int(i) in precisa:
                    textos[int(i)] = txt(t)
        for d in docs:
            if d["id"] in precisa:
                d["texto"] = textos.get(d["id"], "")
    docs.sort(key=lambda d: d["id"])
    paginas.sort(key=lambda p: (p["id"], p["pagina"]))
    return docs, paginas, pd.read_parquet(base / "cd04_documento_fii.parquet"), insumos


def paginas_com_texto(caminho: Path) -> Iterator[tuple[int, int, str]]:
    """2.1.1: (id, pagina, texto) das paginas de uma publicacao do CD04, em blocos e na ordem (id, pagina)."""
    import pyarrow.parquet as pq
    anterior = None
    for lote in pq.ParquetFile(str(caminho)).iter_batches(batch_size=LOTE_LEITURA, columns=["id", "pagina", "texto"]):
        for i, pg, t in zip(lote.column("id").to_pylist(), lote.column("pagina").to_pylist(),
                            lote.column("texto").to_pylist()):
            k = (int(i), int(pg))
            if anterior is not None and k <= anterior:
                raise RuntimeError(f"paginas fora da ordem (id, pagina) em {caminho}: {k} depois de {anterior}")
            anterior = k
            yield k[0], k[1], txt(t)


def reclassificar_em_blocos(docs_v1: list[dict], paginas: list[dict], caminho_pag: Path,
                            textos_doc: Optional[TextosEmDisco], gravador: Optional[GravadorBlocos],
                            colunas_pag: list[str]) -> list[dict]:
    """2.1.1: o mesmo que reclassificar(docs_v1, paginas), documento a documento, com o texto nativo das paginas lido
    em blocos do parquet. Com gravador, grava as paginas (com o texto) da nova publicacao; com textos_doc, o texto do
    documento vai para o disco e fica vazio na memoria."""
    por_doc: dict[int, list[dict]] = defaultdict(list)
    for p in paginas:
        por_doc[p["id"]].append(p)
    fluxo = paginas_com_texto(caminho_pag)
    pend = next(fluxo, None)
    saida = []
    for d in docs_v1:
        txts: dict[int, str] = {}
        while pend is not None and pend[0] <= d["id"]:
            if pend[0] < d["id"]:
                raise RuntimeError(f"pagina do documento {pend[0]}, que nao esta na tabela de documentos")
            txts[pend[1]] = pend[2]
            pend = next(fluxo, None)
        pgs = []
        for p in sorted(por_doc.get(d["id"], []), key=lambda q: q["pagina"]):
            q = dict(p)
            q["texto"] = txts.get(p["pagina"], "")
            pgs.append(q)
        r = reclassificar([d], pgs)[0]
        if gravador is not None:
            gravador.acrescentar([{k: q.get(k) for k in colunas_pag} for q in pgs])
        if textos_doc is not None:
            textos_doc.acrescentar((r["id"], 0), r["texto"])
            r["texto"] = ""
        saida.append(r)
    if pend is not None:
        raise RuntimeError(f"pagina do documento {pend[0]}, que nao esta na tabela de documentos")
    return saida


def reclassificar(docs_v1: list[dict], paginas: list[dict]) -> list[dict]:
    """Classe, idioma, texto e metodo dos documentos a partir da qualidade final das paginas (OCR aceito)."""
    por_doc: dict[int, list[dict]] = defaultdict(list)
    for p in paginas:
        por_doc[p["id"]].append(p)
    saida = []
    for d in docs_v1:
        r = dict(d)
        r["classe_extracao_v1"], r["motivo_fora_cd02_v1"], r["metodo_v1"] = d["classe_extracao"], \
            d["motivo_fora_cd02"], d["metodo"]
        pgs = sorted(por_doc.get(d["id"], []), key=lambda p: p["pagina"])
        st = Counter(p["ocr_status"] for p in pgs if p["ocr_status"])
        r.update(n_paginas_ocr_tentadas=sum(st.values()), n_paginas_ocr_aceitas=st["ACEITO"],
                 n_paginas_ocr_rejeitadas=st["OCR_REJEITADO"], n_paginas_ocr_erro=st["OCR_ERRO"],
                 com_ocr=st["ACEITO"] > 0, n_chars_ocr=0, frac_chars_ocr=0.0)
        if pgs and d["formato"] == "pdf" and d["classe_extracao"] not in ("ERRO", "SEM_ORIGINAL"):
            for q in ("OK", "TABELA", "IDIOMA_EN", "VAZIA", "EM_BRANCO", "CODIFICACAO_SUSPEITA"):
                r["n_paginas_" + q.lower()] = sum(1 for p in pgs if p["qualidade_final"] == q)
            classe, idioma = classe_documento([p["qualidade_final"] for p in pgs])
            partes = [(p["ocr_texto"] if p["fonte_texto"] == "ocr" else p["texto"]).strip() for p in pgs
                      if p["qualidade_final"] in QUALIDADES_TEXTO]
            texto = SEPARADOR_PAGINA.join(partes)
            n_ocr = sum(len(p["ocr_texto"].strip()) for p in pgs
                        if p["fonte_texto"] == "ocr" and p["qualidade_final"] in QUALIDADES_TEXTO)
            base = METODO_OCR_DOC if r["com_ocr"] else METODO
            n_paginas_texto = sum(len(x) for x in partes)                       # sem os separadores
            r.update(classe_extracao=classe, idioma=idioma, texto=texto, n_chars_texto=len(texto),
                     sha256_texto=sha256_texto(texto), metodo=base + ("_parcial" if classe == "PARCIAL" else ""),
                     n_chars_ocr=n_ocr, frac_chars_ocr=round(n_ocr / n_paginas_texto, 4) if n_paginas_texto else 0.0)
        r["motivo_fora_cd02"] = motivo_fora_cd02(r)
        saida.append(r)
    return saida


def amostra_v5(docs_por_id: dict[int, dict], paginas: list[dict], n: int, semente: int = SEMENTE + 5,
               excluir: Optional[set] = None) -> list[dict]:
    """V5: paginas aceitas pelo OCR, estratificadas por categoria (minimo 2), semente fixa.
    Na escala (V5'), so dos fundos novos (excluir = piloto) e com semente nova."""
    rnd = random.Random(semente)
    excluir = excluir or set()
    aceitas = sorted((p for p in paginas if p["ocr_status"] == "ACEITO" and p["id"] not in excluir),
                     key=lambda p: (p["id"], p["pagina"]))
    por_cat: dict[str, list[dict]] = defaultdict(list)
    for p in aceitas:
        por_cat[docs_por_id[p["id"]]["categoria"]].append(p)
    aloc = alocar({c: len(g) for c, g in por_cat.items()}, n, MIN_POR_CATEGORIA)
    escolhidas = []
    for c in sorted(aloc):
        escolhidas.extend(rnd.sample(por_cat[c], aloc[c]))
    saida = []
    for ordem, p in enumerate(escolhidas, 1):
        r = docs_por_id[p["id"]]
        saida.append({"ordem": ordem, "amostra": "OCR_ACEITO", "id": p["id"], "pagina": p["pagina"],
                      "categoria": r["categoria"], "tipo": r["tipo"], "fiis": r["fiis"],
                      "ano": (r["available_at"] or "")[:4], "qualidade_auto": p["ocr_qualidade"],
                      "conf_media": p["ocr_conf_media"], "n_chars": p["ocr_n_chars"],
                      "imagem": f"auditoria_v5/{p['id']}_p{p['pagina']:04d}.png",
                      "arquivo_original": r["arquivo_original"], "texto_extraido": p["ocr_texto"],
                      "rotulo": "", "observacao": ""})
    return saida


def resumo_v2(docs_v1: list[dict], docs: list[dict], paginas: list[dict]) -> dict:
    ocr = [p for p in paginas if p["ocr_status"]]
    return {
        "documentos_d1": len(docs),
        "classe_extracao_v1": dict(Counter(r["classe_extracao"] for r in docs_v1)),
        "classe_extracao_v2": dict(Counter(r["classe_extracao"] for r in docs)),
        "entrada_cd02_v1": sum(1 for r in docs_v1 if not r["motivo_fora_cd02"]),
        "entrada_cd02_v2": sum(1 for r in docs if not r["motivo_fora_cd02"]),
        "entrada_cd02_com_ocr": sum(1 for r in docs if not r["motivo_fora_cd02"] and r["com_ocr"]),
        "fora_cd02_por_motivo": dict(Counter(r["motivo_fora_cd02"] for r in docs if r["motivo_fora_cd02"])),
        "paginas_ocr": len(ocr),
        "paginas_ocr_por_status": dict(Counter(p["ocr_status"] for p in ocr)),
        "paginas_ocr_rejeitadas_por_motivo": dict(Counter(p["ocr_motivo"] for p in ocr
                                                          if p["ocr_status"] == "OCR_REJEITADO")),
        "paginas_ocr_aceitas_por_qualidade": dict(Counter(p["ocr_qualidade"] for p in ocr
                                                          if p["ocr_status"] == "ACEITO")),
        "paginas_ocr_erro_por_motivo": dict(Counter(p["ocr_motivo"].split(":")[0] for p in ocr
                                                    if p["ocr_status"] == "OCR_ERRO")),
        "caracteres_entrada_cd02": sum(r["n_chars_texto"] for r in docs if not r["motivo_fora_cd02"]),
        "caracteres_ocr_entrada_cd02": sum(r["n_chars_ocr"] for r in docs if not r["motivo_fora_cd02"]),
    }


def _limiar_fixo(a: argparse.Namespace, esc: bool) -> Optional[float]:
    """J2a: com --escala346 o limiar e fixo (87, o do piloto), salvo --limiar-fixo explicito."""
    v = getattr(a, "limiar_fixo", None)
    if v is None and esc:
        v = ESCALA346["limiar_fixo"]
    return None if v is None else float(v)


COLS_PAG_OCR = ["ocr_status", "ocr_motivo", "ocr_qualidade", "ocr_conf_media", "ocr_n_palavras", "ocr_n_chars",
                "ocr_dpi", "ocr_metodo", "ocr_texto", "qualidade_final", "fonte_texto"]


def executar_ocr(a: argparse.Namespace) -> int:
    import pypdfium2 as pdfium
    raiz = a.root.resolve()
    esc = bool(getattr(a, "escala346", False))
    so_piloto = bool(getattr(a, "so_piloto", False))
    versao = ESCALA346["versao_ocr"] if esc else VERSAO_OCR
    entrada = getattr(a, "cd04", None) or (ESCALA346["saida_extrair"] if esc else SAIDA_PADRAO)
    saida = getattr(a, "output_dir", None) or (ESCALA346["saida_ocr"] if esc else SAIDA_V2)
    workers = max(1, int(getattr(a, "workers", 4) or 4))
    limiar_fixo = _limiar_fixo(a, esc)
    prog = _progresso(a, "ocr")
    if a.limite is not None and a.write:
        print("ERRO: --limite so e permitido na pre-visualizacao (publicacao exige todas as paginas).")
        return 2
    if so_piloto and (not esc or a.write):
        print("ERRO: --so-piloto e so para a previa da escala (--escala346 sem --write).")
        return 2
    try:
        info = tesseract_info()
    except RuntimeError as e:
        print("ERRO:", e)
        return 2
    try:
        docs_v1, paginas, doc_fii_v1, insumos = ler_cd04_v1_leve(raiz, entrada)    # 2.1.1: sem os textos
    except (FileNotFoundError, RuntimeError) as e:
        print("ERRO:", e)
        return 2
    pag_entrada = raiz / entrada / "cd04_paginas.parquet"
    if a.write:
        try:
            destino_publicacao(raiz, saida)
        except FileExistsError as e:
            print("ERRO:", e)
            prog.fim(2, str(e))
            return 2
    por_id = {d["id"]: d for d in docs_v1}
    ref: dict[int, str] = {}
    ref_dir, limiar_ref = "", None
    if esc:
        ref_dir = getattr(a, "referencia_ve0", None) or ESCALA346["referencia_ocr"]
        try:
            ref, ins_ref, man_ref = ler_referencia_ve0(raiz, ref_dir)
        except (FileNotFoundError, RuntimeError) as e:
            print("ERRO:", e)
            return 2
        insumos.update(ins_ref)
        limiar_ref = man_ref.get("parametros", {}).get("aceitacao", {}).get("confianca_min")
    alvo = [p for p in paginas if p["qualidade"] in QUALIDADES_RUINS]
    if so_piloto:
        alvo = [p for p in alvo if p["id"] in ref]
    if a.limite is not None:
        alvo = alvo[: a.limite]
    print(f"=== {versao} (revisao {REVISAO_SCRIPT}) | ocr | entrada {entrada} | paginas para OCR: {len(alvo)}"
          f"{' (so as do piloto)' if so_piloto else ''} | "
          f"tesseract {info['versao']} ({OCR['idioma']}, modelo sha256 {info['modelo_sha256'][:12]}) | "
          f"processos: {workers} ===", flush=True)
    if esc:
        print(f"J2a: limiar de confianca fixo {limiar_fixo} | referencia da V-E0: {ref_dir} "
              f"(limiar da referencia: {limiar_ref})", flush=True)

    # --- V3: na 2.0.0, calibra o limiar (sem limiar nao ha OCR); com limiar fixo (J2a), so diagnostico
    semente_v3 = (ESCALA346["semente"] if esc else SEMENTE) + 3
    if so_piloto:
        execucoes, v3 = [], {"status": "NAO_EXECUTADA", "motivo": "previa so com o piloto", "curva": []}
    else:
        n_v3 = getattr(a, "n_v3", V3["n_paginas"])
        prog.inicio(n_v3 * len(CONDICOES_V3), "V3 (diagnostico)" if limiar_fixo is not None else "V3")
        execucoes, v3 = executar_v3(raiz, por_id, paginas, n_v3, info, workers, semente=semente_v3,
                                    excluir=set(ref) if esc else None, ao_progresso=prog.atualizar,
                                    buscar_textos=lambda ch: textos_de_paginas(pag_entrada, ch))
        print("\n--- V3" + (" (diagnostico: so paginas dos fundos novos)" if esc else "") + " ---")
        print(json.dumps({k: v for k, v in v3.items() if k != "curva"}, ensure_ascii=False, indent=2))
        print("curva (t: aceitas | sensibilidade | especificidade | J | CER p90 das aceitas):")
        for c in v3.get("curva", []):
            print(f"  {c['t']:>3}: {c['n_aceitas']:>4} | {c['sensibilidade']} | {c['especificidade']} | "
                  f"{c['youden_j']} | {c['cer_p90_aceitas']}")
    if limiar_fixo is None:
        if v3["status"] != "APROVADO":
            print(f"\nV3 {v3['status']}: OCR NAO executado e nada publicado. Registrar este resultado; a decisao "
                  "(O1-B/C ou O2-B) volta para aprovacao.")
            prog.fim(3, "V3 reprovada")
            return 3
        limiar = float(v3["limiar_confianca"])
    else:
        limiar = float(limiar_fixo)
        if not so_piloto:
            print(f"\nJ2a: limiar fixo {limiar}; a V3 e so diagnostico (status {v3['status']}; limiar que ela "
                  f"acharia: {v3.get('limiar_confianca')}).", flush=True)
            if v3["status"] != "APROVADO":
                print("AVISO: a V3 dos fundos novos nao passou no criterio dela. Pela J2a, isso fica registrado como "
                      "diagnostico; as auditorias V5' e V2' decidem.", flush=True)

    # --- OCR das paginas da lista
    integros: dict[int, str] = {}
    for doc_id in sorted({p["id"] for p in alvo}):
        caminho = raiz / por_id[doc_id]["arquivo_original"]
        if not caminho.is_file():
            integros[doc_id] = "ORIGINAL_AUSENTE"
        elif sha256_arquivo(caminho) != por_id[doc_id]["sha256_original"]:
            integros[doc_id] = "SHA256_DIVERGENTE"
        else:
            integros[doc_id] = ""
    falhas_render: dict[tuple[int, int], str] = {}

    def tarefas():
        for doc_id in sorted({p["id"] for p in alvo}):
            if integros[doc_id]:
                continue
            pags = [p["pagina"] for p in alvo if p["id"] == doc_id]
            try:
                pdf = pdfium.PdfDocument(str(raiz / por_id[doc_id]["arquivo_original"]))
            except Exception as e:
                for pg in pags:
                    falhas_render[(doc_id, pg)] = f"PDFIUM:{type(e).__name__}"
                continue
            try:
                for pg in pags:
                    try:
                        img, dpi = imagem_pagina(pdf, pg, OCR["dpi"])
                    except Exception as e:
                        falhas_render[(doc_id, pg)] = f"RENDER:{type(e).__name__}:{str(e)[:80]}"
                        continue
                    yield (doc_id, pg), img, dpi
            finally:
                pdf.close()

    t0 = time.time()
    print(f"\nOCR: {len(alvo)} paginas", flush=True)
    total_ocr = sum(1 for p in alvo if not integros[p["id"]])
    prog.inicio(total_ocr, "OCR das paginas")
    res = ocr_em_paralelo(tarefas(), info["executavel"], workers, "OCR", total=total_ocr,
                          ao_progresso=prog.atualizar)
    segundos_ocr = round(time.time() - t0, 1)
    alvo_chaves = {(p["id"], p["pagina"]) for p in alvo}
    for p in paginas:
        p.update({c: None for c in COLS_PAG_OCR})
        p.update(ocr_status="", ocr_motivo="", ocr_texto="", ocr_metodo="", ocr_qualidade="",
                 qualidade_final=p["qualidade"], fonte_texto="nativo" if p["qualidade"] in QUALIDADES_TEXTO else "")
        p["_ocr_extra"] = {}
        chave = (p["id"], p["pagina"])
        if chave not in alvo_chaves:
            continue
        erro = integros[p["id"]] or falhas_render.get(chave, "")
        r = res.get(chave)
        if not erro and r is None:
            erro = "SEM_RESULTADO"
        if not erro and r["erro"]:
            erro = r["erro"]
        if erro:
            p.update(ocr_status="OCR_ERRO", ocr_motivo=erro)
            continue
        conf, n_pal = resumo_confianca(r["confs"])
        status, motivo, q, m = aceitar_ocr(r["texto"], conf, p["n_imagens"], limiar)
        p.update(ocr_status=status, ocr_motivo=motivo, ocr_qualidade=q, ocr_conf_media=conf, ocr_n_palavras=n_pal,
                 ocr_n_chars=m["n_chars"], ocr_dpi=r["dpi"], ocr_metodo=metodo_ocr_pagina(info, r["dpi"]),
                 ocr_texto=r["texto"])
        p["_ocr_extra"] = {"sha256_imagem": r["sha256_imagem"], "segundos": r["segundos"],
                           **{f"ocr_{k}": v for k, v in m.items() if k.startswith("prop_")}}
        if status == "ACEITO":
            p.update(qualidade_final=q, fonte_texto="ocr")
    trabalho = Path(tempfile.mkdtemp(prefix="cd04_textos_"))     # 2.1.1: textos fora da memoria (apagado no fim)
    try:
        return _ocr_reclassificar_e_publicar(a, raiz, esc, so_piloto, workers, versao, prog, info, entrada, saida,
                                             docs_v1, paginas, doc_fii_v1, insumos, por_id, ref, ref_dir,
                                             limiar_fixo, limiar, v3, execucoes, segundos_ocr, semente_v3,
                                             pag_entrada, trabalho, limiar_ref)
    finally:
        shutil.rmtree(trabalho, ignore_errors=True)


def _ocr_reclassificar_e_publicar(a: argparse.Namespace, raiz: Path, esc: bool, so_piloto: bool, workers: int,
                                  versao: str, prog: Progresso, info: dict, entrada: str, saida: str,
                                  docs_v1: list[dict], paginas: list[dict], doc_fii_v1: pd.DataFrame, insumos: dict,
                                  por_id: dict, ref: dict, ref_dir: str, limiar_fixo: Optional[float], limiar: float,
                                  v3: dict, execucoes: list[dict], segundos_ocr: float, semente_v3: int,
                                  pag_entrada: Path, trabalho: Path, limiar_ref: Any = None) -> int:
    cols_pag_v1 = ["id", "pagina", "qualidade", "n_chars", "n_imagens", "prop_letras", "prop_digitos",
                   "prop_estranhos", "prop_func_pt", "prop_func_en", "f1_pypdf", "texto"]
    colunas_pag = cols_pag_v1 + COLS_PAG_OCR
    td = TextosEmDisco(trabalho / "documentos.parquet") if a.write else None
    pub_tmp: Optional[Path] = None
    gravador = None
    try:
        if a.write:
            import pyarrow as pa
            pub_tmp = pasta_temporaria(raiz, saida)
            inteira = pd.DataFrame([{k: p.get(k) for k in colunas_pag} for p in paginas], columns=colunas_pag)
            esquema = pa.Schema.from_pandas(inteira, preserve_index=False)
            del inteira
            gravador = GravadorBlocos(pub_tmp / "cd04_paginas.parquet", esquema, colunas_pag)
        else:                                  # 2.1.1: a mesma tabela inteira, para a previa medir esse pico
            inteira = pd.DataFrame([{k: p.get(k) for k in colunas_pag} for p in paginas], columns=colunas_pag)
            del inteira
        print("reclassificando os documentos (texto nativo lido em blocos)", flush=True)
        docs = reclassificar_em_blocos(docs_v1, paginas, pag_entrada, td, gravador, colunas_pag)
        if gravador is not None:
            gravador.fechar()
        return _ocr_resto(a, raiz, esc, so_piloto, workers, versao, prog, info, entrada, saida, docs_v1, docs,
                          paginas, doc_fii_v1, insumos, por_id, ref, ref_dir, limiar_fixo, limiar, v3, execucoes,
                          segundos_ocr, semente_v3, td, pub_tmp, limiar_ref)
    finally:
        if pub_tmp is not None and pub_tmp.exists():
            shutil.rmtree(pub_tmp)


def _ocr_resto(a: argparse.Namespace, raiz: Path, esc: bool, so_piloto: bool, workers: int, versao: str,
               prog: Progresso, info: dict, entrada: str, saida: str, docs_v1: list[dict], docs: list[dict],
               paginas: list[dict], doc_fii_v1: pd.DataFrame, insumos: dict, por_id: dict, ref: dict, ref_dir: str,
               limiar_fixo: Optional[float], limiar: float, v3: dict, execucoes: list[dict], segundos_ocr: float,
               semente_v3: int, td: Optional[TextosEmDisco], pub_tmp: Optional[Path], limiar_ref: Any = None) -> int:
    res_v2 = resumo_v2(docs_v1, docs, paginas)
    res_v2["segundos_ocr"] = segundos_ocr
    ve0 = None
    if esc:
        if a.limite is not None:
            ve0 = {"referencia": ref_dir, "aprovado": None, "motivo": "nao calculada na previa com --limite"}
            print("\nV-E0: nao calculada na previa com --limite (use --so-piloto).")
        else:
            ve0 = conferir_ve0([d for d in docs if d["id"] in ref], ref, ref_dir)
            ve0["parcial"] = False
            imprimir_ve0(ve0)
            res_v2["ve0"] = {k: ve0[k] for k in ("n_referencia", "n_iguais", "n_divergentes", "n_ausentes",
                                                 "aprovado")}
    print("\n--- Contagens v2 ---")
    for chave, v in res_v2.items():
        print(f"{chave}: {json.dumps(v, ensure_ascii=False)}")
    tab = pd.DataFrame([{"categoria": p_cat, "status": p["ocr_status"]} for p in paginas if p["ocr_status"]
                        for p_cat in [por_id[p["id"]]["categoria"]]])
    if len(tab):
        print("\n--- Paginas de OCR por categoria e status ---")
        print(pd.crosstab(tab["categoria"], tab["status"], margins=True).to_string())
    if esc and ve0 is not None and ve0.get("aprovado") is False:
        print("\nV-E0 REPROVADA: os documentos do piloto nao reproduzem a cd04_v2. Nada foi publicado; "
              "a decisao volta para aprovacao.")
        prog.fim(3, "V-E0 reprovada")
        return 3
    if not a.write:
        print("\nPRE-VISUALIZACAO: nada publicado. Use --write para publicar em", saida)
        prog.fim(0, "previa concluida")
        return 0

    # --- publicacao cd04_v2 (cd04_v4 na escala)
    docs_por_id = {d["id"]: d for d in docs}
    semente_v5 = (ESCALA346["semente"] if esc else SEMENTE) + 5
    auditoria = amostra_v5(docs_por_id, paginas, getattr(a, "n_v5", N_AUDIT_V5), semente=semente_v5,
                           excluir=set(ref) if esc else None)
    imagens = {l["imagem"]: renderizar_png(raiz / l["arquivo_original"], l["pagina"], ESCALA_IMAGEM_V5)
               for l in auditoria}
    cols_doc = list(docs[0].keys()) if docs else []
    linhas_ocr = []
    for p in paginas:
        if not p["ocr_status"]:
            continue
        d = por_id[p["id"]]
        linhas_ocr.append({"id": p["id"], "pagina": p["pagina"], "categoria": d["categoria"], "fiis": d["fiis"],
                           "classe_documento_v1": d["classe_extracao"], "qualidade_nativa": p["qualidade"],
                           "n_imagens": p["n_imagens"], "status": p["ocr_status"], "motivo": p["ocr_motivo"],
                           "qualidade_ocr": p["ocr_qualidade"], "conf_media": p["ocr_conf_media"],
                           "n_palavras": p["ocr_n_palavras"], "n_chars": p["ocr_n_chars"], "dpi": p["ocr_dpi"],
                           "metodo": p["ocr_metodo"], "sha256_imagem": p["_ocr_extra"].get("sha256_imagem"),
                           "segundos": p["_ocr_extra"].get("segundos"),
                           **{k: p["_ocr_extra"].get(k) for k in ("ocr_prop_letras", "ocr_prop_digitos",
                                                                  "ocr_prop_estranhos", "ocr_prop_func_pt",
                                                                  "ocr_prop_func_en")},
                           "classe_documento_v2": docs_por_id[p["id"]]["classe_extracao"],
                           "arquivo_original": d["arquivo_original"], "texto": p["ocr_texto"]})
    df_ocr = pd.DataFrame(linhas_ocr)
    fii = doc_fii_v1.copy()
    entra = {d["id"]: not d["motivo_fora_cd02"] for d in docs}
    fii["entrada_cd02"] = [bool(entra.get(int(i), False)) for i in fii["id"].tolist()]
    df_v3 = pd.DataFrame(execucoes)
    cd03_nome = "cd03_v1"
    try:
        cd03_nome = Path(json.loads((raiz / entrada / "cd04_manifesto.json").read_text(encoding="utf-8"))
                         ["parametros"]["cd03"]).name
    except (KeyError, ValueError, OSError):
        pass
    arquivos: dict[str, Any] = {
        "cd04_paginas_ocr.parquet": df_ocr,
        "cd04_paginas_ocr_resumo.csv": df_ocr.drop(columns=["texto"]) if len(df_ocr) else df_ocr,
        "cd04_documento_fii.parquet": fii,
        "cd04_fonte_cd02.yaml": yaml_fonte_cd02("fnet_cd04_v4" if esc else "fnet_cd04_v2", saida, cd03_nome),
        "cd04_v3_ocr_referencia.parquet": df_v3,
        "cd04_v3_resultado.json": json_bytes(v3),
        "cd04_auditoria_v5.csv": csv_auditoria(auditoria, CAMPOS_V5),
        "cd04_auditoria_v5_instrucoes.txt": INSTRUCOES_AUDITORIA_V5.replace(
            "--planilha v5", "--planilha v5" + (" --escala346" if esc else "")).encode("utf-8"),
        **imagens,
    }
    if esc:
        arquivos["auditoria_v5.html"] = pagina_auditoria(
            auditoria, "v5", "Auditoria V5' do CD04 v4 — páginas lidas por OCR, fundos novos (escala 346)",
            "Texto lido pelo OCR (Tesseract)", "cd04_auditoria_v5_346_rotulada.csv")
    import numpy
    manifesto = {
        "versao_metodologica": versao, "revisao_script": REVISAO_SCRIPT, "gerado_utc": agora_utc(),
        "script": {"caminho": str(Path(__file__).resolve()), "sha256": sha256_arquivo(Path(__file__).resolve())},
        "parametros": {"entrada_cd04": entrada, "ocr": OCR, "workers": workers, "limiares_e2": LIMIARES,
                       "aceitacao": {"qualidades": list(QUALIDADES_TEXTO), "confianca_min": limiar},
                       "v3": {**V3, "n_paginas": getattr(a, "n_v3", V3["n_paginas"]), "condicoes": CONDICOES_V3,
                              "semente": semente_v3},
                       "v5": {"n": getattr(a, "n_v5", N_AUDIT_V5), "criterio_prop_completo_min": CRITERIO_V5,
                              "semente": semente_v5, "escala_imagem": ESCALA_IMAGEM_V5},
                       "limiar_fixo_j2a": limiar_fixo,
                       "metodo_documento_com_ocr": METODO_OCR_DOC},
        "ambiente_ocr": info,
        "bibliotecas": {"python": sys.version.split()[0], "pandas": pd.__version__, "numpy": numpy.__version__,
                        "pypdfium2": versao_pacote("pypdfium2"), "pdfium": _versao_pdfium(),
                        "pypdf": versao_pacote("pypdf"), "pillow": versao_pacote("pillow")},
        "inputs_sha256": insumos, "v3": {k: v for k, v in v3.items() if k != "curva"},
        "contagens": res_v2, "limites": LIMITES_V2 + (LIMITES_346 if esc else []),
    }
    if esc:
        manifesto["escala346"] = {"proposta": "proposta_fnet_escala_346_v1.md (J2a e J3a, 'ok' em 29/11/2026)",
                                  "fundos_novos": ESCALA346["fundos_novos"], "referencia_ve0": ref_dir,
                                  "limiar_fixo": limiar, "limiar_da_referencia": limiar_ref,
                                  "v3_diagnostico": {"status": v3.get("status"),
                                                     "limiar_que_a_v3_acharia": v3.get("limiar_confianca")},
                                  "criterio_v5_prop_min": ESCALA346["criterio_v5_prop_min"]}
        manifesto["ve0"] = ve0
    try:                                                         # 2.1.1: tabelas com texto gravadas em blocos
        print("gravando as tabelas com texto, em blocos", flush=True)
        chave_doc = lambda r: (int(r["id"]), 0)                  # noqa: E731
        gravar_parquet_em_blocos(pub_tmp / "cd04_documentos.parquet", docs, td.ler(), chave_doc,
                                 lambda ls: pd.DataFrame(ls, columns=cols_doc))
        gravar_parquet_em_blocos(pub_tmp / "cd04_entrada_cd02.parquet", docs, td.ler(), chave_doc,
                                 lambda ls: entrada_cd02(ls, cd03_nome))
        destino = publicar(raiz, saida, arquivos, manifesto, "cd04_manifesto.json", pronto=pub_tmp)
    except FileExistsError as e:
        print("ERRO:", e)
        prog.fim(2, str(e))
        return 2
    print(f"\nAuditoria V5{chr(39) if esc else ''}: {len(auditoria)} paginas aceitas pelo OCR (cd04_auditoria_v5.csv)")
    print("PUBLICADO EM:", destino)
    prog.fim(0, f"publicado em {saida}")
    return 0


# ----------------------------------------------------------------- self-test

def pdf_minimo(paginas: list[str], tamanho: int = 10) -> bytes:
    """PDF valido com texto ASCII em Helvetica (uma string por pagina; corpo em `tamanho` pt).
    '' = pagina em branco; '[IMAGEM]' = pagina so com uma imagem (sem texto)."""
    n = len(paginas)
    img = 4 + 2 * n
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            ("<< /Type /Pages /Kids [%s] /Count %d >>" % (" ".join(f"{4 + 2 * i} 0 R" for i in range(n)), n)).encode(),
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    for i, t in enumerate(paginas):
        if t == "[IMAGEM]":
            corpo = b"q 200 0 0 200 100 500 cm /Im1 Do Q"
        else:
            linhas = [ln.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") for ln in t.split("\n") if ln]
            corpo = (f"BT /F1 {tamanho} Tf 40 800 Td {round(tamanho * 1.3)} TL " + " ".join(f"({ln}) Tj T*" for ln in linhas) + " ET").encode() \
                if linhas else b""
        objs.append(("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> "
                     f"/XObject << /Im1 {img} 0 R >> >> /Contents {5 + 2 * i} 0 R >>").encode())
        objs.append(b"<< /Length %d >>\nstream\n" % len(corpo) + corpo + b"\nendstream")
    objs.append(b"<< /Type /XObject /Subtype /Image /Width 2 /Height 2 /ColorSpace /DeviceGray "
                b"/BitsPerComponent 8 /Length 4 >>\nstream\n\x80\x40\x40\x80\nendstream")
    out, offs = bytearray(b"%PDF-1.4\n"), []
    for k, o in enumerate(objs, 1):
        offs.append(len(out))
        out += b"%d 0 obj\n" % k + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offs)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    return bytes(out)


def pdf_de_imagens(imagens: list, dpi: int) -> bytes:
    import io
    buf = io.BytesIO()
    imagens[0].save(buf, format="PDF", resolution=dpi, save_all=True, append_images=imagens[1:])
    return buf.getvalue()


def pdf_imagem(paginas: list[str], dpi: int = 300) -> bytes:
    """PDF so de imagem (como um escaneamento): as paginas de pdf_minimo viram imagens, sem texto nativo."""
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument(pdf_minimo(paginas))
    try:
        imagens = [imagem_pagina(pdf, i + 1, dpi)[0] for i in range(len(pdf))]
    finally:
        pdf.close()
    return pdf_de_imagens(imagens, dpi)


def pdf_grafico(dpi: int = 300) -> bytes:
    """Pagina so com um grafico de barras (rotulos numericos), como imagem."""
    from PIL import Image, ImageDraw, ImageFont
    larg, alt = int(8.27 * dpi), int(11.69 * dpi)
    img = Image.new("L", (larg, alt), 255)
    dr = ImageDraw.Draw(img)
    try:
        fonte = ImageFont.load_default(size=44)
    except TypeError:
        fonte = ImageFont.load_default()
    x0, y0 = 300, 1800
    dr.line([(x0, 300), (x0, y0), (larg - 300, y0)], fill=0, width=6)
    for k, (ano, v) in enumerate(zip(["2021", "2022", "2023", "2024"], [0.62, 0.71, 0.80, 0.93])):
        x, topo = x0 + 150 + k * 450, y0 - int(v * 1300)
        dr.rectangle([x, topo, x + 250, y0], fill=90)
        dr.text((x + 40, y0 + 30), ano, fill=0, font=fonte)
        dr.text((x + 40, topo - 70), f"{v:.2f}".replace(".", ","), fill=0, font=fonte)
    return pdf_de_imagens([img], dpi)


def pdf_concatenado(*partes: bytes) -> bytes:
    import io
    import pypdf
    w = pypdf.PdfWriter()
    for p in partes:
        for pg in pypdf.PdfReader(io.BytesIO(p)).pages:
            w.add_page(pg)
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def _carregar_cd02(raiz_projeto: Path):
    caminho = raiz_projeto / CD02_SCRIPT
    if not caminho.is_file():
        return None
    spec = importlib.util.spec_from_file_location("cd02_v1_1_contrato", caminho)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["cd02_v1_1_contrato"] = mod
    spec.loader.exec_module(mod)
    return mod


def _self_test(raiz_projeto: Path) -> None:
    import types
    pt = ("O fundo distribuiu rendimentos aos cotistas no mes de setembro de 2025.\n"
          "A gestao manteve a estrategia de alocacao em CRI com garantia real e baixa alavancagem.\n") * 3
    pt2 = ("A administradora comunica aos cotistas a convocacao da assembleia geral para deliberar\n"
           "sobre a emissao de novas cotas do fundo e a alteracao do regulamento.\n") * 3
    pt3 = ("O relatorio gerencial apresenta a carteira do fundo, a vacancia dos imoveis e o resultado\n"
           "distribuido por cota no periodo, com comentarios da gestao sobre o mercado.\n") * 3
    lixo = ("!\"#$%&'*+,-./:;<=>?@[]^_`{|}~ " * 12 + "\n") * 3
    tabela = ("mai/13 R$ 35.038.868,13 365.972 R$ 95,74 R$ 202.410,24 R$ 0,55 -1,02% -1,79%\n"
              "jun/13 R$ 34.479.589,77 365.972 R$ 94,21 R$ 176.919,84 R$ 0,48 0,81% -1,00%\n") * 4
    en = ("The fund distributed income to unit holders in the month and the manager is confident that\n"
          "the portfolio of real estate receivables is well positioned for the next year.\n") * 3
    xml = ('<?xml version="1.0" encoding="UTF-8"?><FormularioPerfil><DadosGerais><NomeFundo>FUNDO A</NomeFundo>'
           "</DadosGerais></FormularioPerfil>").encode("utf-8")
    # id: (categoria, conteudo, fiis, cnpjs, status, versao, download)
    casos = {
        201: ("Relatórios", [pt, pt2], "AAAA11", "11.111.111/0001-11", "AC", "1", "OK"),
        202: ("Assembleia", ["[IMAGEM]"] * 3, "AAAA11", "11.111.111/0001-11", "AC", "1", "OK"),
        203: ("Relatórios", [lixo, lixo], "BBBB11", "22.222.222/0001-22", "AC", "1", "OK"),
        204: ("Outras Informações", [tabela, pt3], "BBBB11", "22.222.222/0001-22", "AC", "1", "OK"),
        205: ("Relatórios", [en, en], "AAAA11", "11.111.111/0001-11", "AC", "1", "OK"),
        206: ("Fato Relevante", [pt, pt3, pt2 + " adicional", "[IMAGEM]"], "AAAA11", "11.111.111/0001-11", "AC",
              "1", "OK"),
        207: ("Outras Informações", xml, "AAAA11", "11.111.111/0001-11", "AC", "1", "OK"),
        208: ("Comunicado ao Mercado", b"%PDF-1.4\nisto nao e um pdf valido\n", "AAAA11", "11.111.111/0001-11",
              "AC", "1", "OK"),
        209: ("Comunicado ao Mercado", [pt2 + " conjunto", pt3 + " conjunto"], "AAAA11;BBBB11",
              "11.111.111/0001-11;22.222.222/0001-22", "CC", "2", "OK"),
        210: ("Relatórios", None, "AAAA11", "11.111.111/0001-11", "AC", "1", "FALHA"),
        211: ("Relatórios", [pt], "AAAA11", "11.111.111/0001-11", "AC", "1", "SHA_ERRADO"),
        212: ("Informes Periódicos", [pt], "AAAA11", "11.111.111/0001-11", "AC", "1", "OK"),
        213: ("Aviso aos Cotistas", [pt3 + " aviso", ""], "BBBB11", "22.222.222/0001-22", "AC", "1", "OK"),
        214: ("Aviso aos Cotistas", ["", ""], "BBBB11", "22.222.222/0001-22", "AC", "1", "OK"),
        # v2: escaneado (so imagem), misto (nativo + escaneado) e pagina so com grafico
        215: ("Assembleia", pdf_imagem([pt2, pt]), "AAAA11", "11.111.111/0001-11", "AC", "1", "OK"),
        216: ("Relatórios", pdf_concatenado(pdf_minimo([pt3 + " misto"]), pdf_imagem([pt])), "BBBB11",
              "22.222.222/0001-22", "AC", "1", "OK"),
        217: ("Relatórios", pdf_grafico(), "BBBB11", "22.222.222/0001-22", "AC", "1", "OK"),
        218: ("Relatórios", pdf_minimo([pt, pt2, pt3], tamanho=5), "AAAA11", "11.111.111/0001-11", "AC", "1",
              "OK"),                                       # letra miuda: as degradacoes de V3 geram erros
    }
    with tempfile.TemporaryDirectory() as td:
        raiz = Path(td) / "proj"
        cd03 = raiz / CD03_PADRAO
        cd03.mkdir(parents=True)
        inv, dl = [], []
        for i, (cat, cont, fiis, cnpjs, st, ver, down) in casos.items():
            inv.append({"id": i, "categoriaDocumento": cat, "tipoDocumento": "Relatório Gerencial" if i == 201 else "",
                        "especieDocumento": "", "status": st, "versao": ver,
                        "available_at": pd.Timestamp("2025-05-15T19:20:00Z") + pd.Timedelta(days=i - 200),
                        "data_entrega_local": "2025-05-15T16:20:00-03:00", "dataReferencia": "",
                        "fiis": fiis, "cnpjs_consultados": cnpjs,
                        "categoria_com_download": cat != "Informes Periódicos"})
            if down == "FALHA":
                dl.append({"id": i, "status_download": "FALHA", "arquivo": None, "sha256": None})
                continue
            dados = cont if isinstance(cont, bytes) else pdf_minimo(cont)
            ext = "xml" if i == 207 else "pdf"
            sha = hashlib.sha256(dados).hexdigest()
            pasta = raiz / "data/text_corpus/raw/fnet/documentos" / str(i)
            pasta.mkdir(parents=True)
            (pasta / f"{sha}.{ext}").write_bytes(dados)
            dl.append({"id": i, "status_download": "OK", "arquivo": f"data/text_corpus/raw/fnet/documentos/{i}/{sha}.{ext}",
                       "sha256": "0" * 64 if down == "SHA_ERRADO" else sha})
        pd.DataFrame(inv).to_parquet(cd03 / "cd03_inventario_fnet.parquet")
        pd.DataFrame(dl).to_parquet(cd03 / "cd03_downloads.parquet")
        pd.DataFrame({"FII": ["AAAA11", "BBBB11", "CCCC11"],
                      "cnpj": ["11.111.111/0001-11", "22.222.222/0001-22", "99.999.999/0001-99"],
                      "situacao_atribuicao": ["ATRIBUIDO", "ATRIBUIDO", "EXCLUIDO_DECISAO"]}).to_parquet(
            cd03 / "cd03_cnpjs_fii.parquet")
        (cd03 / "cd03_manifesto.json").write_text("{}", encoding="utf-8")

        # --- funcoes isoladas
        assert f1_palavras("a b c", "a b c") == 1.0 and f1_palavras("", "") == 1.0 and f1_palavras("a", "") == 0.0
        assert f1_palavras("o fundo distribuiu rendimentos", "o fundo distribuiu") < 1.0
        assert f1_palavras("o fundo distribuiu", "distribuiu fundo o") == 1.0       # ordem: limite declarado
        assert qualidade_pagina(dict(metricas("curto"), n_imagens=1)) == "VAZIA"
        assert qualidade_pagina(dict(metricas("curto"), n_imagens=0)) == "EM_BRANCO"
        assert classe_documento(["OK", "EM_BRANCO"]) == ("OK", "pt") and classe_documento(["EM_BRANCO"])[0] == "VAZIO"
        assert qualidade_pagina(metricas(lixo)) == "CODIFICACAO_SUSPEITA"
        assert qualidade_pagina(metricas(tabela)) == "TABELA"
        assert qualidade_pagina(metricas(en)) == "IDIOMA_EN"
        assert qualidade_pagina(metricas(pt)) == "OK"
        assert qualidade_pagina(metricas("texto  " * 10)) == "CODIFICACAO_SUSPEITA"
        assert classe_documento(["OK", "VAZIA", "OK", "OK"]) == ("PARCIAL", "pt")
        assert classe_documento(["OK", "VAZIA"]) == ("PRECISA_OCR", "pt")
        assert classe_documento(["IDIOMA_EN", "IDIOMA_EN", "OK"]) == ("OK", "en")
        assert alocar({"a": 100, "b": 10, "c": 1}, 10, 2) == {"a": 7, "b": 2, "c": 1}
        assert sum(alocar({"a": 5, "b": 5}, 30, 2).values()) == 10                # nao passa do estrato
        lo, hi = wilson(27, 30)
        assert abs(lo - 0.7438) < 1e-3 and abs(hi - 0.9654) < 1e-3, (lo, hi)

        a = types.SimpleNamespace(root=raiz, cd03=CD03_PADRAO, write=False, limite=None, sem_v1=False,
                                  n_sorteio=N_AUDIT_SORTEIO, n_baixa=N_AUDIT_BAIXA, output_dir=None,
                                  auditoria=None, output_avaliacao=None)
        assert executar_extracao(a) == 0 and not (raiz / SAIDA_PADRAO).exists()   # previa nao grava
        a.write, a.limite = True, 3
        assert executar_extracao(a) == 2 and not (raiz / SAIDA_PADRAO).exists()   # --limite nao publica
        a.limite = None
        assert executar_extracao(a) == 0
        assert executar_extracao(a) == 2                                         # sem sobrescrita
        pub = raiz / SAIDA_PADRAO
        man = json.loads((pub / "cd04_manifesto.json").read_text(encoding="utf-8"))
        esperado = {"cd04_documentos.parquet", "cd04_paginas.parquet", "cd04_concordancia_paginas.parquet",
                    "cd04_documento_fii.parquet", "cd04_entrada_cd02.parquet", "cd04_paginas_para_ocr.csv",
                    "cd04_fonte_cd02.yaml", "cd04_auditoria_v2.csv", "cd04_auditoria_v2_instrucoes.txt"}
        assert esperado <= set(man["outputs_sha256"]), set(man["outputs_sha256"])
        assert man["versao_metodologica"] == VERSAO and man["parametros"]["limiares"] == LIMIARES
        docs = {int(r["id"]): r for r in pd.read_parquet(pub / "cd04_documentos.parquet").to_dict("records")}
        classe = {i: txt(r["classe_extracao"]) for i, r in docs.items()}
        assert classe == {201: "OK", 202: "PRECISA_OCR", 203: "PRECISA_OCR", 204: "OK", 205: "OK", 206: "PARCIAL",
                          207: "ESTRUTURADO", 208: "ERRO", 209: "OK", 210: "SEM_ORIGINAL", 211: "ERRO", 213: "OK",
                          214: "VAZIO", 215: "PRECISA_OCR", 216: "PRECISA_OCR", 217: "PRECISA_OCR", 218: "OK"}, classe
        assert int(docs[213]["n_paginas_em_branco"]) == 1 and int(docs[202]["n_paginas_vazia"]) == 3
        assert 212 not in docs                                                    # fora de D1
        assert txt(docs[211]["motivo"]) == "SHA256_DIVERGENTE" and txt(docs[205]["idioma"]) == "en"
        assert txt(docs[209]["status"]) == "CC" and txt(docs[209]["versao"]) == "2"
        assert int(docs[204]["n_paginas_tabela"]) == 1 and "R$ 35.038.868,13" in txt(docs[204]["texto"])
        assert int(docs[206]["n_paginas_vazia"]) == 1 and txt(docs[206]["metodo"]) == METODO + "_parcial"
        assert txt(docs[201]["v1_status"]) == "OK" and float(docs[201]["f1_v1_mediana"]) > 0.9
        assert txt(docs[201]["sha256_texto"]) == sha256_texto(txt(docs[201]["texto"]))
        fora = {i: txt(r["motivo_fora_cd02"]) for i, r in docs.items()}
        assert fora == {201: "", 202: "PRECISA_OCR", 203: "PRECISA_OCR", 204: "", 205: "IDIOMA_EN", 206: "",
                        207: "ESTRUTURADO", 208: "ERRO", 209: "", 210: "SEM_ORIGINAL", 211: "ERRO", 213: "",
                        214: "VAZIO", 215: "PRECISA_OCR", 216: "PRECISA_OCR", 217: "PRECISA_OCR", 218: ""}, fora
        ent = pd.read_parquet(pub / "cd04_entrada_cd02.parquet")
        assert list(ent.columns) == COLUNAS_CD02 and sorted(int(x) for x in ent["fnet_id"]) == [201, 204, 206, 209, 213, 218]
        assert set(ent["artifact_path"].tolist()) == {""} and set(ent["language"].tolist()) == {"pt"}
        assert all(txt(x).endswith("+00:00") for x in ent["available_at"]) and \
            ent["available_at"].tolist() == ent["published_at"].tolist()
        assert ent.loc[ent["fnet_id"].eq(201), "title"].iloc[0] == "Relatórios | Relatório Gerencial"
        assert ent.loc[ent["fnet_id"].eq(201), "url"].iloc[0] == URL_DOWNLOAD.format(id=201)
        assert "id 209; versao 2; status CC" in ent.loc[ent["fnet_id"].eq(209), "availability_evidence"].iloc[0]
        dfii = pd.read_parquet(pub / "cd04_documento_fii.parquet")
        assert sorted(dfii.loc[dfii["id"].eq(209), "FII"].tolist()) == ["AAAA11", "BBBB11"]
        assert "CCCC11" not in set(dfii["FII"])                                   # CNPJ excluido no cd03
        ocr = pd.read_csv(pub / "cd04_paginas_para_ocr.csv")
        assert Counter(ocr["id"].tolist()) == Counter({202: 3, 203: 2, 206: 1, 215: 2, 216: 1, 217: 1}), \
            Counter(ocr["id"].tolist())
        pag = pd.read_parquet(pub / "cd04_paginas.parquet")
        assert len(pag) == sum(int(r["n_paginas"]) for r in docs.values())
        with (pub / "cd04_auditoria_v2.csv").open(encoding="utf-8-sig", newline="") as f:
            aud = list(csv.DictReader(f))
        assert 0 < len(aud) <= N_AUDIT_SORTEIO + N_AUDIT_BAIXA
        assert len({(l["id"], l["pagina"]) for l in aud}) == len(aud)            # sem repeticao
        assert all((pub / l["imagem"]).is_file() for l in aud)
        assert (pub / aud[0]["imagem"]).read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
        assert (pub / "cd04_fonte_cd02.yaml").read_text(encoding="utf-8").count("ativo: false") == 1
        # amostra reproduzivel a partir das tabelas publicadas
        pags_pub = [dict(p, id=int(p["id"]), pagina=int(p["pagina"]),
                         f1_pypdf=None if pd.isna(p["f1_pypdf"]) else float(p["f1_pypdf"]))
                    for p in pag.to_dict("records")]
        docs_pub = [dict(d, id=int(d["id"]), formato=txt(d["formato"]), categoria=txt(d["categoria"]),
                         available_at=txt(d["available_at"]) or None) for d in docs.values()]
        assert [(l["id"], l["pagina"]) for l in aud] == [
            (str(x["id"]), str(x["pagina"])) for x in amostra_auditoria(docs_pub, pags_pub)]

        # --- V4: avaliacao da auditoria rotulada (arquivo fora do projeto)
        rot = Path(td) / "auditoria_rotulada.csv"
        for l in aud:
            l["rotulo"] = "LIXO" if l["qualidade_auto"] == "CODIFICACAO_SUSPEITA" else (
                "PAGINA_SEM_TEXTO_EXTRAIDO" if l["qualidade_auto"] == "VAZIA" else "COMPLETO")
        with rot.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(aud[0].keys()), quoting=csv.QUOTE_ALL)
            w.writeheader()
            w.writerows(aud)
        res = avaliar_auditoria(aud)
        assert res["v4"]["fn"] == 0 and res["v4"]["fp"] == 0 and res["v4"]["ajustar_limiares"] is False
        # revisao 1.0.1: planilha salva pelo Excel em portugues (';' e Windows-1252), com acento na observacao
        excel = Path(td) / "auditoria_excel.csv"
        with excel.open("w", encoding="cp1252", errors="replace", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(aud[0].keys()), delimiter=";")
            w.writeheader()
            w.writerows([dict(l, observacao="revisão ok", rotulo=l["rotulo"].lower() + " ") for l in aud])
        lidas = ler_csv_rotulado(excel)
        assert len(lidas) == len(aud) and lidas[0]["observacao"] == "revisão ok"
        juntas = conferir_rotulada(lidas, aud)
        assert avaliar_auditoria(juntas) == res                                   # mesmo resultado
        adulterada = [dict(l) for l in lidas]
        adulterada[0]["qualidade_auto"] = "OK" if aud[0]["qualidade_auto"] != "OK" else "VAZIA"
        for ruim in (adulterada, lidas[1:]):
            try:
                conferir_rotulada(ruim, aud)
                raise AssertionError("planilha rotulada inconsistente aceita")
            except ValueError:
                pass
        a.auditoria, a.write = str(excel), True
        assert executar_avaliacao(a) == 0 and (raiz / SAIDA_AVALIACAO / "cd04_avaliacao_v2_v4.json").is_file()
        assert json.loads((raiz / SAIDA_AVALIACAO / "cd04_avaliacao_v2_v4.json").read_text(encoding="utf-8")) == json.loads(json.dumps(res))
        aud[0]["rotulo"] = ""
        try:
            avaliar_auditoria(aud)
            raise AssertionError("rotulo vazio aceito")
        except ValueError:
            pass

        # --- v2: funcoes do OCR que nao dependem do Tesseract
        assert cer_independente_ordem("o fundo distribuiu", "o fundo distribuiu")["cer"] == 0.0
        assert cer_independente_ordem("linha um\nlinha dois", "linha dois\nlinha um")["cer"] == 0.0   # ordem
        c1 = cer_independente_ordem("rendimentos aos cotistas", "rendirnentos aos cotistas")
        assert c1["erros"] == 2 and abs(c1["cer"] - 2 / 22) < 1e-4, c1                     # m -> rn
        assert cer_independente_ordem("abc def", "")["cer"] == 1.0
        assert cer_independente_ordem("ﬁnanceiro “ok”", "financeiro \"ok\"")["cer"] == 0.0    # NFKC e aspas
        assert cer_independente_ordem("", "x")["cer"] is None and levenshtein("kitten", "sitting") == 3
        assert aceitar_ocr(pt, 95.0, 1, 80.0)[:3] == ("ACEITO", "", "OK")
        assert aceitar_ocr(pt, 70.0, 1, 80.0)[:2] == ("OCR_REJEITADO", "CONFIANCA_ABAIXO_DO_LIMIAR")
        assert aceitar_ocr(lixo, 99.0, 1, 0.0)[:2] == ("OCR_REJEITADO", "QUALIDADE_CODIFICACAO_SUSPEITA")
        assert aceitar_ocr("", None, 1, 0.0)[:2] == ("OCR_REJEITADO", "QUALIDADE_VAZIA")
        assert aceitar_ocr(tabela, 90.0, 1, 80.0)[2] == "TABELA" and aceitar_ocr(en, 99.0, 1, 0.0)[0] == "OCR_REJEITADO"
        tsv = Path(td) / "t.tsv"
        tsv.write_text("level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
                       "1\t1\t0\t0\t0\t0\t0\t0\t10\t10\t-1\t\n5\t1\t1\t1\t1\t1\t0\t0\t5\t5\t91.5\tfundo\n"
                       "5\t1\t1\t1\t1\t2\t0\t0\t5\t5\t40\t\"cotas\n5\t1\t1\t1\t1\t3\t0\t0\t5\t5\t88\t \n",
                       encoding="utf-8")
        assert ler_tsv_confiancas(tsv) == [91.5, 40.0]
        sint = [{"id": 1, "pagina": 1, "condicao": "limpa", "conf_media": 95.0, "cer": 0.0, "f1_palavras": 1.0,
                 "aproximado": False, "erro_ocr": ""}] * 12 + \
               [{"id": 2, "pagina": 1, "condicao": "combinada", "conf_media": 40.0 + k, "cer": 0.5, "f1_palavras": 0.3,
                 "aproximado": False, "erro_ocr": ""} for k in range(20)]
        v3s = avaliar_v3(sint)
        assert v3s["status"] == "APROVADO" and v3s["limiar_confianca"] == 60, v3s["limiar_confianca"]   # separa 59 de 95
        assert v3s["no_limiar"]["youden_j"] == 1.0 and v3s["n_execucoes_aceitaveis"] == 12
        sint_emp = sint + [dict(sint[0], conf_media=45.0)] * 3 + [dict(sint[12], conf_media=98.0)]
        assert avaliar_v3(sint_emp)["limiar_confianca"] == 60                    # J maximo; empate -> menor t
        assert avaliar_v3(sint[:12] + sint[12:21])["status"] == "REPROVADO_SEM_LIMIAR"   # 9 ruins < 10
        sint_ruim = [dict(e, cer=0.05) for e in sint[:12]]
        assert avaliar_v3(sint_ruim)["status"] == "REPROVADO_CER"
        from PIL import Image
        base_img = Image.new("L", (300, 200), 255)
        for cond in CONDICOES_V3:
            d1 = degradar(base_img, cond, 7, lambda d: base_img.resize((max(1, int(300 * d / 300)), 200)))
            d2 = degradar(base_img, cond, 7, lambda d: base_img.resize((max(1, int(300 * d / 300)), 200)))
            assert d1.size == base_img.size and d1.mode == "L" and d1.tobytes() == d2.tobytes(), cond
        assert degradar(base_img, "sal_pimenta", 1, None).tobytes() != degradar(base_img, "sal_pimenta", 2, None).tobytes()
        v5 = avaliar_v5([{"ordem": str(k), "rotulo": "COMPLETO" if k < 25 else "LIXO", "categoria": "x"}
                         for k in range(30)])
        assert v5["v5"]["prop_completo"] == round(25 / 30, 4) and v5["v5"]["aprovado"] is True
        assert avaliar_v5([{"ordem": "1", "rotulo": "LIXO"}])["v5"]["aprovado"] is False

        # --- v2: estagio "ocr" (precisa do Tesseract com o modelo 'por')
        try:
            info = tesseract_info()
        except RuntimeError as e:
            info, ocr_msg = None, f"PULADO ({e})"
        if info is not None:
            ocr_msg = _self_test_ocr(raiz, pub, info, pt, pt3)

        # --- 2.1.0: escala 346 (cd03_v2 -> cd04_v3 e cd04_v4; J2a, J3a e V-E0)
        msg346 = _self_test_346(raiz, pub, info, pt, pt2, pt3, lixo)
        msg211 = _self_test_211(raiz, pub)

        # --- contrato com o CD02 v1.1 (lido do projeto, somente leitura)
        cd02 = _carregar_cd02(raiz_projeto)
        if cd02 is None:
            contrato = f"PULADO ({CD02_SCRIPT} nao encontrado em {raiz_projeto})"
        else:
            cfg = {"fontes": [{"id": "fnet_cd04_teste", "ativo": True, "tipo": "relatorios",
                               "adapter": "local_parquet", "path": f"{SAIDA_PADRAO}/cd04_entrada_cd02.parquet",
                               "language": "pt"}]}
            d, meta, arquivar = cd02.ingest(raiz, cfg, clean_fn=lambda s: s)
            assert len(d) == 6 and bool(d["available_known"].all())
            assert set(d["availability_rule"].tolist()) == {"explicit_timestamp_with_evidence"}
            assert d["source_artifact_path"].isna().all() and len(arquivar) == 1   # so a entrada, nenhum original
            assert set(d["extraction_method"].tolist()) == {METODO, METODO + "_parcial"}
            assert cd02.REQUIRED_NEXT.issubset(d.columns) and set(d["source_type"]) == {"relatorios"}
            assert sorted(d["url"].tolist()) == sorted(URL_DOWNLOAD.format(id=i) for i in (201, 204, 206, 209, 213, 218))
            contrato = "OK"
            if info is not None:                                                  # entrada da v2, com OCR
                cfg["fontes"][0]["path"] = f"{SAIDA_V2}/cd04_entrada_cd02.parquet"
                d2, _, arquivar2 = cd02.ingest(raiz, cfg, clean_fn=lambda s: s)
                ids2 = sorted(int(u.rsplit("=", 1)[1]) for u in d2["url"].tolist())
                assert {201, 204, 206, 209, 213, 215, 216} <= set(ids2) and len(arquivar2) == 1, ids2
                assert set(d2["extraction_method"].tolist()) <= {METODO, METODO + "_parcial", METODO_OCR_DOC,
                                                                 METODO_OCR_DOC + "_parcial"}
                assert cd02.REQUIRED_NEXT.issubset(d2.columns) and bool(d2["available_known"].all())
                contrato = "OK (v1 e v2)"
        assert not list(raiz_projeto.glob(".cd04_tmp_*"))
    print(f"CD04-TESTE: APROVADO ({VERSAO} e {VERSAO_OCR}, revisao {REVISAO_SCRIPT}; OCR: {ocr_msg}; "
          f"escala 346: {msg346}; textos em disco: {msg211}; "
          f"contrato CD02: {contrato}; projeto real nao foi tocado)")


def _self_test_211(raiz: Path, pub_v1: Path) -> str:
    """2.1.1: textos fora da memoria. Gravacao em blocos = tabela inteira; ordem conferida; leitura leve e
    reclassificacao documento a documento = as da 2.1.0."""
    import io
    import pyarrow.parquet as pq
    t0 = time.time()
    tmp = raiz.parent / "t211"
    tmp.mkdir()
    # 0) publicacao feita por esta revisao: o texto da entrada do CD02 e o da auditoria V2 sao os das tabelas com texto
    dd = pd.read_parquet(pub_v1 / "cd04_documentos.parquet", columns=["id", "texto"])
    tx_doc = dict(zip(dd["id"].astype(int), dd["texto"]))
    ent = pd.read_parquet(pub_v1 / "cd04_entrada_cd02.parquet", columns=["fnet_id", "text"])
    assert len(ent) and any(str(t).strip() for t in ent["text"])
    assert all(t == tx_doc[int(i)] for i, t in zip(ent["fnet_id"], ent["text"])), "entrada do CD02 sem o texto do documento"
    pp = pd.read_parquet(pub_v1 / "cd04_paginas.parquet", columns=["id", "pagina", "texto"])
    tx_pag = {(int(i), int(g)): t for i, g, t in zip(pp["id"], pp["pagina"], pp["texto"])}
    aud = list(csv.DictReader(io.StringIO((pub_v1 / "cd04_auditoria_v2.csv").read_text(encoding="utf-8-sig"))))
    assert aud and any(x["texto_extraido"].strip() for x in aud)
    assert all(x["texto_extraido"] == tx_pag[(int(x["id"]), int(x["pagina"]))] for x in aud), "auditoria V2 sem o texto"
    # 1) textos em disco: varios blocos, ordem e conteudo
    n = BLOCO_LINHAS * 2 + 37
    td = TextosEmDisco(tmp / "t.parquet")
    for i in range(n):
        td.acrescentar((i, i % 3), f"texto {i} çãé" * (i % 4))
    lidos = list(td.ler())
    assert len(lidos) == n and lidos[5] == ((5, 2), "texto 5 çãé") and lidos[-1][0] == (n - 1, (n - 1) % 3)
    assert list(td.ler()) == lidos                                              # le de novo, igual
    vazio = TextosEmDisco(tmp / "v.parquet")
    assert list(vazio.ler()) == [] and not (tmp / "v.parquet").exists()
    # 2) gravacao em blocos = DataFrame inteiro (valores, tipos e metadados do pandas), com tipos mistos entre blocos
    linhas = [{"id": i, "a": (None if i > BLOCO_LINHAS else i), "f": (None if i % 2 else 0.5), "s": (None if i == 3 else "x"),
               "texto": "", "b": i % 2 == 0, "nada": None} for i in range(n)]
    textos = [f"t{i} ç" for i in range(n)]
    inteira = pd.DataFrame([dict(x, texto=t) for x, t in zip(linhas, textos)], columns=list(linhas[0]))
    inteira.to_parquet(tmp / "a.parquet", index=False)
    chave = lambda x: (x["id"], 0)                                              # noqa: E731
    it = iter([((i, 0), t) for i, t in enumerate(textos)])
    assert gravar_parquet_em_blocos(tmp / "b.parquet", linhas, it, chave, lambda ls: pd.DataFrame(ls, columns=list(linhas[0]))) == n
    da, db = pd.read_parquet(tmp / "a.parquet"), pd.read_parquet(tmp / "b.parquet")
    assert da.dtypes.to_dict() == db.dtypes.to_dict() and da.equals(db)
    sa, sb = pq.read_schema(tmp / "a.parquet"), pq.read_schema(tmp / "b.parquet")
    assert sa.equals(sb, check_metadata=True), (sa, sb)
    assert pq.ParquetFile(tmp / "b.parquet").num_row_groups >= 3                   # gravado em blocos
    trocado = [((1, 0), "x"), ((0, 0), "y")] + [((i, 0), "z") for i in range(2, n)]
    try:
        gravar_parquet_em_blocos(tmp / "c.parquet", linhas, iter(trocado), chave,
                                 lambda ls: pd.DataFrame(ls, columns=list(linhas[0])))
        raise AssertionError("textos fora de ordem aceitos")
    except RuntimeError as e:
        assert "fora de ordem" in str(e)
    filtro = lambda ls: pd.DataFrame([x for x in ls if x["id"] % 5 == 0], columns=list(linhas[0]))  # noqa: E731
    gravar_parquet_em_blocos(tmp / "d.parquet", linhas, iter([((i, 0), t) for i, t in enumerate(textos)]), chave, filtro)
    filtro(inteira.to_dict("records")).to_parquet(tmp / "e.parquet", index=False)
    assert pd.read_parquet(tmp / "d.parquet").equals(pd.read_parquet(tmp / "e.parquet"))   # blocos com linhas a menos
    # 3) leitura leve da cd04_v1 e reclassificacao documento a documento = 2.1.0
    docs_c, pags_c, fii_c, ins_c = ler_cd04_v1(raiz, str(pub_v1.relative_to(raiz)))
    docs_l, pags_l, fii_l, ins_l = ler_cd04_v1_leve(raiz, str(pub_v1.relative_to(raiz)))
    assert ins_c == ins_l and fii_c.equals(fii_l) and len(docs_c) == len(docs_l) and len(pags_c) == len(pags_l)
    assert [list(d) for d in docs_c] == [list(d) for d in docs_l]                       # mesmas colunas, mesma ordem
    precisa = 0
    for a, b in zip(docs_c, docs_l):
        assert {k: v for k, v in a.items() if k != "texto"} == {k: v for k, v in b.items() if k != "texto"}
        refaz = a["formato"] == "pdf" and a["classe_extracao"] not in ("ERRO", "SEM_ORIGINAL") and \
            any(p["id"] == a["id"] for p in pags_c)
        precisa += int(not refaz)
        assert b["texto"] == ("" if refaz else a["texto"]), a["id"]
    assert all(dict(a, texto="") == b for a, b in zip(pags_c, pags_l))
    for p in pags_c + pags_l:                                                   # campos do OCR como no executar_ocr
        p.update({c: None for c in COLS_PAG_OCR})
        p.update(ocr_status="", ocr_motivo="", ocr_texto="", ocr_metodo="", ocr_qualidade="",
                 qualidade_final=p["qualidade"], fonte_texto="nativo" if p["qualidade"] in QUALIDADES_TEXTO else "")
    ref = reclassificar(docs_c, pags_c)
    cols = ["id", "pagina", "qualidade", "n_chars", "n_imagens", "prop_letras", "prop_digitos", "prop_estranhos",
            "prop_func_pt", "prop_func_en", "f1_pypdf", "texto"] + COLS_PAG_OCR
    import pyarrow as pa
    inteira = pd.DataFrame([{k: q.get(k) for k in cols} for q in pags_c], columns=cols)
    gr = GravadorBlocos(tmp / "pag.parquet", pa.Schema.from_pandas(inteira, preserve_index=False), cols)
    td2 = TextosEmDisco(tmp / "docs.parquet")
    novo = reclassificar_em_blocos(docs_l, pags_l, pub_v1 / "cd04_paginas.parquet", td2, gr, cols)
    gr.fechar()
    textos_doc = dict((k[0], t) for k, t in td2.ler())
    assert [dict(r, texto="") for r in ref] == novo and {r["id"]: r["texto"] for r in ref} == textos_doc
    inteira.to_parquet(tmp / "pag_inteira.parquet", index=False)
    assert pd.read_parquet(tmp / "pag.parquet").equals(pd.read_parquet(tmp / "pag_inteira.parquet"))
    # pagina no parquet sem documento na tabela (depois do ultimo documento): erro claro, nada aceito em silencio
    pq_orfa = pd.read_parquet(pub_v1 / "cd04_paginas.parquet")
    extra = pq_orfa.iloc[[-1]].copy()
    extra["id"] = pq_orfa["id"].max() + 10 ** 6
    pd.concat([pq_orfa, extra], ignore_index=True).to_parquet(tmp / "pag_orfa.parquet", index=False)
    try:
        reclassificar_em_blocos(docs_l, pags_l, tmp / "pag_orfa.parquet", None, None, cols)
        raise AssertionError("pagina sem documento aceita")
    except RuntimeError as e:
        assert "nao esta na tabela de documentos" in str(e), e
    # 3b) documento que a reclassificacao nao refaz e que tem texto: o texto vem da v1 (copia da publicacao com um
    #     marcador no texto desse documento e o sha256 registrado de novo no manifesto da copia)
    com_pag = {p["id"] for p in pags_c}
    nao_refaz = [d["id"] for d in docs_c if d["formato"] != "pdf" or d["classe_extracao"] in ("ERRO", "SEM_ORIGINAL")
                 or d["id"] not in com_pag]
    assert nao_refaz, "o projeto sintetico precisa de documento que a reclassificacao nao refaz"
    rel_copia = str(pub_v1.relative_to(raiz)) + "_copia_211"
    copia = raiz / rel_copia
    shutil.copytree(pub_v1, copia)
    dfd = pd.read_parquet(copia / "cd04_documentos.parquet")
    dfd.loc[dfd["id"] == nao_refaz[0], "texto"] = "MARCADOR 2.1.1: texto do documento lido da v1"
    dfd.to_parquet(copia / "cd04_documentos.parquet", index=False)
    man_c = json.loads((copia / "cd04_manifesto.json").read_text(encoding="utf-8"))
    man_c["outputs_sha256"]["cd04_documentos.parquet"] = sha256_arquivo(copia / "cd04_documentos.parquet")
    (copia / "cd04_manifesto.json").write_text(json.dumps(man_c), encoding="utf-8")
    d_c = {d["id"]: d for d in ler_cd04_v1(raiz, rel_copia)[0]}
    d_l = {d["id"]: d for d in ler_cd04_v1_leve(raiz, rel_copia)[0]}
    assert d_l[nao_refaz[0]]["texto"] == d_c[nao_refaz[0]]["texto"] == "MARCADOR 2.1.1: texto do documento lido da v1"
    shutil.rmtree(copia)
    chaves = {(p["id"], p["pagina"]) for p in pags_c[::3]}
    assert textos_de_paginas(pub_v1 / "cd04_paginas.parquet", chaves) == \
        {(p["id"], p["pagina"]): p["texto"] for p in pags_c if (p["id"], p["pagina"]) in chaves}
    # 4) o bloco tambem fecha por caracteres (textos longos): grupos de linhas menores, mesma tabela
    global BLOCO_CHARS
    assert BLOCO_CHARS == 4_000_000
    antigo, BLOCO_CHARS = BLOCO_CHARS, 1000
    try:
        longos = [f"{i} " + "ç" * 400 for i in range(10)]                     # 3 textos passam de 1000 caracteres
        td3 = TextosEmDisco(tmp / "longos.parquet")
        for i, t in enumerate(longos):
            td3.acrescentar((i, 0), t)
        assert [t for _, t in td3.ler()] == longos and pq.ParquetFile(tmp / "longos.parquet").num_row_groups == 4
        lin = [{"id": i, "texto": ""} for i in range(10)]
        gravar_parquet_em_blocos(tmp / "longos_b.parquet", lin, iter([((i, 0), t) for i, t in enumerate(longos)]),
                                 lambda x: (x["id"], 0), lambda ls: pd.DataFrame(ls, columns=["id", "texto"]))
        pd.DataFrame({"id": range(10), "texto": longos}).to_parquet(tmp / "longos_a.parquet", index=False)
        assert pd.read_parquet(tmp / "longos_b.parquet").equals(pd.read_parquet(tmp / "longos_a.parquet"))
        assert pq.ParquetFile(tmp / "longos_b.parquet").num_row_groups == 4
        import pyarrow as pa
        df_l = pd.DataFrame({"id": range(10), "texto": longos})
        gl = GravadorBlocos(tmp / "longos_g.parquet", pa.Schema.from_pandas(df_l, preserve_index=False), ["id", "texto"])
        gl.acrescentar([{"id": i, "texto": t} for i, t in enumerate(longos[:5])])
        gl.acrescentar([{"id": i + 5, "texto": t} for i, t in enumerate(longos[5:])])
        gl.fechar()
        assert pd.read_parquet(tmp / "longos_g.parquet").equals(pd.read_parquet(tmp / "longos_a.parquet"))
        assert pq.ParquetFile(tmp / "longos_g.parquet").num_row_groups == 4
    finally:
        BLOCO_CHARS = antigo
    # 5) paginas fora da ordem (id, pagina): erro claro
    fora = pd.read_parquet(pub_v1 / "cd04_paginas.parquet").iloc[::-1]
    fora.to_parquet(tmp / "fora.parquet", index=False)
    try:
        list(paginas_com_texto(tmp / "fora.parquet"))
        raise AssertionError("paginas fora da ordem aceitas")
    except RuntimeError as e:
        assert "fora da ordem" in str(e)
    shutil.rmtree(tmp)
    return (f"OK (blocos de {BLOCO_LINHAS} linhas ou {BLOCO_CHARS} caracteres = tabela inteira, tipos e metadados; "
            f"ordem conferida; leitura leve e "
            f"reclassificacao = 2.1.0, {len(docs_l)} documentos, {precisa} com o texto lido da v1; {time.time() - t0:.0f}s)")


def _ler_csv_publicado(caminho: Path) -> list[dict]:
    with caminho.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _dados_pagina(html: str) -> list[dict]:
    i = html.index("const DADOS = ") + len("const DADOS = ")
    trecho, fim = json.JSONDecoder().raw_decode(html, i)
    assert "<" not in html[i:fim] and ">" not in html[i:fim], "DADOS sem escape na pagina"
    return trecho


def _self_test_346(raiz: Path, pub_v1: Path, info: Optional[dict], pt: str, pt2: str, pt3: str, lixo: str) -> str:
    """2.1.0: escala 346 sobre o projeto sintetico (cd03_v2 = piloto + fundos novos)."""
    import types
    t0 = time.time()
    v1, v2 = raiz / CD03_PADRAO, raiz / ESCALA346["cd03"]
    v2.mkdir(parents=True)
    inv = pd.read_parquet(v1 / "cd03_inventario_fnet.parquet").to_dict("records")
    dl = pd.read_parquet(v1 / "cd03_downloads.parquet").to_dict("records")
    novos = {301: ("Relatórios", [pt + " novo um", pt3 + " novo um", pt2 + " novo um"]),
             302: ("Assembleia", pdf_imagem([pt2 + " novo", pt + " novo"])),
             303: ("Fato Relevante", [pt2 + " fato novo", pt3 + " fato novo"]),
             304: ("Comunicado ao Mercado", [lixo, pt3 + " comunicado novo"]),
             305: ("Relatórios", [pt3 + " cinco", pt + " cinco", pt2 + " cinco"]),
             306: ("Aviso aos Cotistas", [pt + " aviso novo", pt2 + " aviso novo"])}
    for i, (cat, cont) in novos.items():
        dados = cont if isinstance(cont, bytes) else pdf_minimo(cont)
        sha = hashlib.sha256(dados).hexdigest()
        pasta = raiz / "data/text_corpus/raw/fnet/documentos" / str(i)
        pasta.mkdir(parents=True)
        (pasta / f"{sha}.pdf").write_bytes(dados)
        inv.append({"id": i, "categoriaDocumento": cat, "tipoDocumento": "", "especieDocumento": "", "status": "AC",
                    "versao": "1", "available_at": pd.Timestamp("2025-08-01T15:00:00Z") + pd.Timedelta(days=i - 300),
                    "data_entrega_local": "2025-08-01T12:00:00-03:00", "dataReferencia": "", "fiis": "DDDD11",
                    "cnpjs_consultados": "33.333.333/0001-33", "categoria_com_download": True})
        dl.append({"id": i, "status_download": "OK", "arquivo": f"data/text_corpus/raw/fnet/documentos/{i}/{sha}.pdf",
                   "sha256": sha})
    pd.DataFrame(inv).to_parquet(v2 / "cd03_inventario_fnet.parquet")
    pd.DataFrame(dl).to_parquet(v2 / "cd03_downloads.parquet")
    pd.DataFrame({"FII": ["AAAA11", "BBBB11", "CCCC11", "DDDD11"],
                  "cnpj": ["11.111.111/0001-11", "22.222.222/0001-22", "99.999.999/0001-99", "33.333.333/0001-33"],
                  "situacao_atribuicao": ["ATRIBUIDO", "ATRIBUIDO", "EXCLUIDO_DECISAO", "ATRIBUIDO"]}).to_parquet(
        v2 / "cd03_cnpjs_fii.parquet")
    (v2 / "cd03_manifesto.json").write_text("{}", encoding="utf-8")
    ref1 = {int(r["id"]): txt(r["sha256_texto"]) for r in
            pd.read_parquet(pub_v1 / "cd04_documentos.parquet").to_dict("records")}
    base = dict(root=raiz, cd03=None, write=False, limite=None, sem_v1=False, n_sorteio=N_AUDIT_SORTEIO,
                n_baixa=N_AUDIT_BAIXA, output_dir=None, auditoria=None, output_avaliacao=None, escala346=True,
                so_piloto=False, workers=2, referencia_ve0=None, progresso=None, limiar_fixo=None, cd04=None,
                planilha="v2", n_v3=V3["n_paginas"], n_v5=N_AUDIT_V5)
    pub3 = raiz / ESCALA346["saida_extrair"]
    prog = raiz.parent / "progresso_346.json"

    # uso: --so-piloto so na previa da escala
    assert executar_extracao(types.SimpleNamespace(**dict(base, so_piloto=True, write=True))) == 2
    assert executar_extracao(types.SimpleNamespace(**dict(base, so_piloto=True, escala346=False))) == 2
    # previa so do piloto: V-E0 aprovada, nada gravado, progresso concluido
    assert executar_extracao(types.SimpleNamespace(**dict(base, so_piloto=True, progresso=str(prog)))) == 0
    assert not pub3.exists()
    pj = json.loads(prog.read_text(encoding="utf-8"))
    assert pj["terminado"] and pj["codigo_saida"] == 0 and pj["feitos"] == pj["total"] == len(ref1), pj
    # publicacao com 2 processos
    assert executar_extracao(types.SimpleNamespace(**dict(base, write=True))) == 0
    man3 = json.loads((pub3 / "cd04_manifesto.json").read_text(encoding="utf-8"))
    assert man3["versao_metodologica"] == ESCALA346["versao_extrair"] and man3["revisao_script"] == REVISAO_SCRIPT
    assert man3["ve0"]["aprovado"] is True and man3["ve0"]["n_referencia"] == len(ref1) == man3["ve0"]["n_iguais"]
    assert man3["parametros"]["cd03"] == ESCALA346["cd03"] and man3["parametros"]["semente_v2"] == ESCALA346["semente"]
    assert man3["parametros"]["workers"] == 2 and man3["escala346"]["n_documentos_novos"] == len(novos)
    assert f"{ESCALA346['referencia_extrair']}/cd04_documentos.parquet" in man3["inputs_sha256"]
    assert {"auditoria_v2.html", "cd04_auditoria_v2.csv"} <= set(man3["outputs_sha256"])
    d3 = pd.read_parquet(pub3 / "cd04_documentos.parquet")
    assert {int(i): txt(x) for i, x in zip(d3["id"], d3["sha256_texto"]) if int(i) in ref1} == ref1   # piloto igual
    # o mesmo resultado com 1 processo
    assert executar_extracao(types.SimpleNamespace(**dict(base, write=True, workers=1,
                                                          output_dir="data/text_corpus/registry/cd04_v3_w1"))) == 0
    d31 = pd.read_parquet(raiz / "data/text_corpus/registry/cd04_v3_w1/cd04_documentos.parquet")
    for c in ("id", "sha256_texto", "classe_extracao", "n_paginas", "motivo_fora_cd02", "f1_v1_mediana"):
        assert d3[c].astype(str).tolist() == d31[c].astype(str).tolist(), c
    p3 = pd.read_parquet(pub3 / "cd04_paginas.parquet")
    p31 = pd.read_parquet(raiz / "data/text_corpus/registry/cd04_v3_w1/cd04_paginas.parquet")
    assert p3[["id", "pagina", "qualidade", "texto"]].equals(p31[["id", "pagina", "qualidade", "texto"]])
    assert sha256_arquivo(pub3 / "cd04_auditoria_v2.csv") == sha256_arquivo(
        raiz / "data/text_corpus/registry/cd04_v3_w1/cd04_auditoria_v2.csv")
    # V2' e V4': so paginas dos fundos novos; pagina HTML com as mesmas linhas e imagens
    aud = _ler_csv_publicado(pub3 / "cd04_auditoria_v2.csv")
    assert aud and all(int(l["id"]) in novos for l in aud), [l["id"] for l in aud]
    assert {l["amostra"] for l in aud} <= {"SORTEIO", "BAIXA_CONCORDANCIA"} and any(l["amostra"] == "SORTEIO" for l in aud)
    dados = _dados_pagina((pub3 / "auditoria_v2.html").read_text(encoding="utf-8"))
    assert [(d["ordem"], d["id"], d["pagina"]) for d in dados] == [(l["ordem"], l["id"], l["pagina"]) for l in aud]
    assert all((pub3 / d["imagem"]).read_bytes()[:8] == b"\x89PNG\r\n\x1a\n" for d in dados)
    assert "cd04_auditoria_v2_346_rotulada.csv" in (pub3 / "auditoria_v2.html").read_text(encoding="utf-8")
    ent = pd.read_parquet(pub3 / "cd04_entrada_cd02.parquet")
    assert all("inventario cd03_v2;" in x for x in ent["availability_evidence"])
    assert "fnet_cd04_v3" in (pub3 / "cd04_fonte_cd02.yaml").read_text(encoding="utf-8")
    # V-E0 reprovada: referencia com 1 sha256 diferente -> codigo 3 e nada publicado
    falsa = raiz / "data/text_corpus/registry/cd04_ref_falsa"
    falsa.mkdir(parents=True)
    df = pd.read_parquet(pub_v1 / "cd04_documentos.parquet")
    df.loc[df["id"].astype(int).eq(201), "sha256_texto"] = "0" * 64
    df.to_parquet(falsa / "cd04_documentos.parquet")
    (falsa / "cd04_manifesto.json").write_bytes(json_bytes(
        {"outputs_sha256": {"cd04_documentos.parquet": sha256_arquivo(falsa / "cd04_documentos.parquet")}}))
    a3 = types.SimpleNamespace(**dict(base, write=True, workers=1, referencia_ve0=str(falsa.relative_to(raiz)),
                                      output_dir="data/text_corpus/registry/cd04_v3_falsa"))
    assert executar_extracao(a3) == 3 and not (raiz / "data/text_corpus/registry/cd04_v3_falsa").exists()
    assert conferir_ve0([{"id": 201, "sha256_texto": "a"}], {201: "a", 202: "b"}, "x")["aprovado"] is False  # ausente
    (falsa / "cd04_manifesto.json").write_text('{"outputs_sha256": {"cd04_documentos.parquet": "x"}}', encoding="utf-8")
    assert executar_extracao(a3) == 2                                     # referencia adulterada
    # avaliar V2'/V4' com os criterios da J3a
    rot = raiz.parent / "auditoria_v2_346_rotulada.csv"
    with rot.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ordem", "id", "pagina", "amostra", "qualidade_auto", "rotulo", "observacao"])
        for l in aud:
            w.writerow([l["ordem"], l["id"], l["pagina"], l["amostra"], l["qualidade_auto"],
                        "PAGINA_SEM_TEXTO_EXTRAIDO" if l["qualidade_auto"] in QUALIDADES_RUINS else "COMPLETO", ""])
    av = types.SimpleNamespace(**dict(base, auditoria=str(rot), write=True, planilha="v2"))
    assert executar_avaliacao(av) == 0
    r2 = json.loads((raiz / ESCALA346["saida_avaliacao_v2"] / "cd04_avaliacao_v2_v4.json").read_text(encoding="utf-8"))
    sorteadas = [l for l in aud if l["amostra"] == "SORTEIO"]
    prop_esp = sum(1 for l in sorteadas if l["qualidade_auto"] not in QUALIDADES_RUINS) / len(sorteadas)
    assert r2["v2"]["prop_completo"] == round(prop_esp, 4) and r2["v2"]["aprovado"] is (prop_esp >= 0.8), r2["v2"]
    assert r2["v2"]["criterio_prop_min"] == ESCALA346["criterio_v2_prop_min"]
    assert r2["v4"]["aprovado"] is True and r2["v4"]["revocacao"] == 1.0, r2["v4"]
    juntas = [dict(l, rotulo="FALTA_TEXTO") for l in aud]
    assert avaliar_auditoria(juntas, criterio_v2=0.8)["v2"]["aprovado"] is False
    k = sum(1 for l in aud if l["amostra"] == "SORTEIO")
    so_80 = [dict(l, rotulo="COMPLETO") for l in aud]
    falhas = [i for i, l in enumerate(so_80) if l["amostra"] == "SORTEIO"][: k - math.ceil(0.8 * k)]
    for i in falhas:
        so_80[i]["rotulo"] = "FALTA_TEXTO"
    assert avaliar_auditoria(so_80, criterio_v2=0.8)["v2"]["aprovado"] is True          # 0,80 aprova
    if k - math.ceil(0.8 * k) + 1 <= k:
        so_80[[i for i, l in enumerate(so_80) if l["amostra"] == "SORTEIO"][k - math.ceil(0.8 * k)]]["rotulo"] = "LIXO"
        assert avaliar_auditoria(so_80, criterio_v2=0.8)["v2"]["aprovado"] is False
    assert _limiar_fixo(types.SimpleNamespace(limiar_fixo=None), True) == 87.0
    assert _limiar_fixo(types.SimpleNamespace(limiar_fixo=None), False) is None
    assert _limiar_fixo(types.SimpleNamespace(limiar_fixo=70), True) == 70.0
    assert (ESCALA346["criterio_v2_prop_min"], ESCALA346["criterio_v4_revocacao_min"], ESCALA346["criterio_v5_prop_min"],
            ESCALA346["limiar_fixo"], ESCALA346["semente"]) == (0.80, 0.90, 0.80, 87.0, 20261130)   # fixados na J2a/J3a
    msg = f"OK (extrair: V-E0 {len(ref1)} de {len(ref1)}, V2' so fundos novos, 1 e 2 processos iguais"
    if info is None:
        return msg + f"; OCR pulado; {time.time() - t0:.0f}s)"

    # --- ocr na escala: limiar fixo (J2a), V3 so diagnostico, V-E0 contra a cd04_v2, V5' so fundos novos
    pub2 = raiz / SAIDA_V2
    lim2 = float(json.loads((pub2 / "cd04_manifesto.json").read_text(encoding="utf-8"))
                 ["parametros"]["aceitacao"]["confianca_min"])
    ao = dict(base, workers=4, limiar_fixo=lim2, so_piloto=True, progresso=str(prog))
    pub4 = raiz / ESCALA346["saida_ocr"]
    assert executar_ocr(types.SimpleNamespace(**ao)) == 0 and not pub4.exists()       # previa do piloto: V-E0 ok
    pj = json.loads(prog.read_text(encoding="utf-8"))
    assert pj["terminado"] and pj["codigo_saida"] == 0 and pj["feitos"] == pj["total"] > 0, pj
    assert executar_ocr(types.SimpleNamespace(**dict(ao, limiar_fixo=101.0))) == 3    # outro limiar: piloto difere
    assert executar_ocr(types.SimpleNamespace(**dict(ao, write=True))) == 2           # --so-piloto nao publica
    assert executar_ocr(types.SimpleNamespace(**dict(ao, so_piloto=False, write=True))) == 0
    man4 = json.loads((pub4 / "cd04_manifesto.json").read_text(encoding="utf-8"))
    assert man4["versao_metodologica"] == ESCALA346["versao_ocr"]
    assert man4["parametros"]["aceitacao"]["confianca_min"] == lim2 == man4["parametros"]["limiar_fixo_j2a"]
    assert man4["escala346"]["limiar_fixo"] == lim2 and "limiar_que_a_v3_acharia" in man4["escala346"]["v3_diagnostico"]
    assert man4["ve0"]["aprovado"] is True and man4["ve0"]["n_referencia"] == len(ref1)
    assert man4["parametros"]["v3"]["semente"] == ESCALA346["semente"] + 3
    assert man4["parametros"]["v5"]["semente"] == ESCALA346["semente"] + 5
    v3r = pd.read_parquet(pub4 / "cd04_v3_ocr_referencia.parquet")
    assert len(v3r) > 0 and set(int(x) for x in v3r["id"]) <= set(novos), sorted(set(v3r["id"]))
    aud5 = _ler_csv_publicado(pub4 / "cd04_auditoria_v5.csv")
    assert aud5 and all(int(l["id"]) in novos for l in aud5), [l["id"] for l in aud5]
    dados5 = _dados_pagina((pub4 / "auditoria_v5.html").read_text(encoding="utf-8"))
    assert [d["id"] for d in dados5] == [l["id"] for l in aud5]
    d4 = pd.read_parquet(pub4 / "cd04_documentos.parquet")
    d2 = pd.read_parquet(pub2 / "cd04_documentos.parquet")
    assert {int(i): txt(x) for i, x in zip(d4["id"], d4["sha256_texto"]) if int(i) in ref1} == \
        {int(i): txt(x) for i, x in zip(d2["id"], d2["sha256_texto"])}
    assert bool(d4.loc[d4["id"].astype(int).eq(302), "com_ocr"].iloc[0])                # escaneado novo com OCR
    rot5 = raiz.parent / "auditoria_v5_346_rotulada.csv"
    with rot5.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ordem", "id", "pagina", "amostra", "qualidade_auto", "rotulo", "observacao"])
        for l in aud5:
            w.writerow([l["ordem"], l["id"], l["pagina"], l["amostra"], l["qualidade_auto"], "COMPLETO", ""])
    assert executar_avaliacao(types.SimpleNamespace(**dict(base, auditoria=str(rot5), write=True, planilha="v5"))) == 0
    r5 = json.loads((raiz / ESCALA346["saida_avaliacao_v5"] / "cd04_avaliacao_v5.json").read_text(encoding="utf-8"))
    assert r5["v5"]["aprovado"] is True and r5["v5"]["n"] == len(aud5)
    return msg + (f"; ocr: limiar fixo {lim2}, V-E0 {man4['ve0']['n_iguais']} de {len(ref1)}, outro limiar reprova, "
                  f"V3 diagnostico {man4['escala346']['v3_diagnostico']['status']}, V5' so fundos novos; "
                  f"{time.time() - t0:.0f}s)")


def _self_test_ocr(raiz: Path, pub_v1: Path, info: dict, pt: str, pt3: str) -> str:
    """Estagio 'ocr' sobre a publicacao sintetica cd04_v1 (pasta temporaria)."""
    import types
    t0 = time.time()
    sha_v1 = {p.name: sha256_arquivo(p) for p in pub_v1.rglob("*") if p.is_file()}
    a = types.SimpleNamespace(root=raiz, cd04=SAIDA_PADRAO, output_dir=None, write=False, limite=None, workers=4,
                              n_v3=V3["n_paginas"], n_v5=N_AUDIT_V5, auditoria=None, output_avaliacao=None,
                              planilha="v5")
    assert executar_ocr(a) == 0 and not (raiz / SAIDA_V2).exists()               # previa nao grava
    a.write, a.limite = True, 2
    assert executar_ocr(a) == 2 and not (raiz / SAIDA_V2).exists()               # --limite nao publica
    a.limite = None
    assert executar_ocr(a) == 0
    assert executar_ocr(a) == 2                                                  # sem sobrescrita
    assert sha_v1 == {p.name: sha256_arquivo(p) for p in pub_v1.rglob("*") if p.is_file()}   # v1 intacta
    pub = raiz / SAIDA_V2
    man = json.loads((pub / "cd04_manifesto.json").read_text(encoding="utf-8"))
    esperado = {"cd04_documentos.parquet", "cd04_paginas.parquet", "cd04_paginas_ocr.parquet",
                "cd04_paginas_ocr_resumo.csv", "cd04_documento_fii.parquet", "cd04_entrada_cd02.parquet",
                "cd04_fonte_cd02.yaml", "cd04_v3_ocr_referencia.parquet", "cd04_v3_resultado.json",
                "cd04_auditoria_v5.csv", "cd04_auditoria_v5_instrucoes.txt"}
    assert esperado <= set(man["outputs_sha256"]), set(man["outputs_sha256"])
    assert man["versao_metodologica"] == VERSAO_OCR and man["ambiente_ocr"]["modelo_sha256"] == info["modelo_sha256"]
    assert set(man["inputs_sha256"]) == {f"{SAIDA_PADRAO}/{n}" for n in ("cd04_manifesto.json",
                                         "cd04_documentos.parquet", "cd04_paginas.parquet",
                                         "cd04_documento_fii.parquet")}
    v3 = json.loads((pub / "cd04_v3_resultado.json").read_text(encoding="utf-8"))
    assert v3["status"] == "APROVADO" and v3["cer_mediana_limpa"] <= V3["cer_mediana_max"], v3
    assert v3["n_execucoes"] == v3["n_paginas"] * len(CONDICOES_V3) and v3["n_paginas"] >= 8, v3
    limiar = man["parametros"]["aceitacao"]["confianca_min"]
    assert limiar == v3["limiar_confianca"]
    ref = pd.read_parquet(pub / "cd04_v3_ocr_referencia.parquet")
    assert set(ref["condicao"]) == set(CONDICOES_V3)
    assert set(ref.groupby(["id", "pagina"])["sha256_imagem"].nunique()) == {len(CONDICOES_V3)}   # 5 imagens distintas

    docs1 = {int(r["id"]): r for r in pd.read_parquet(pub_v1 / "cd04_documentos.parquet").to_dict("records")}
    docs = {int(r["id"]): r for r in pd.read_parquet(pub / "cd04_documentos.parquet").to_dict("records")}
    classe = {i: txt(r["classe_extracao"]) for i, r in docs.items()}
    for i in (201, 204, 205, 207, 208, 209, 210, 211, 213, 214, 218):                 # sem OCR: igual a v1
        assert classe[i] == txt(docs1[i]["classe_extracao"]) and txt(docs[i]["texto"]) == txt(docs1[i]["texto"]), i
        assert txt(docs[i]["metodo"]) == txt(docs1[i]["metodo"]) and not bool(docs[i]["com_ocr"]), i
    assert classe[202] == "PRECISA_OCR" and classe[203] == "PRECISA_OCR"          # imagem sem texto; lixo
    assert classe[206] == "PARCIAL" and txt(docs[206]["metodo"]) == METODO + "_parcial"
    assert classe[215] == "OK" and txt(docs[215]["metodo"]) == METODO_OCR_DOC and bool(docs[215]["com_ocr"])
    assert txt(docs[215]["classe_extracao_v1"]) == "PRECISA_OCR" and int(docs[215]["n_paginas_ocr_aceitas"]) == 2
    t215 = txt(docs[215]["texto"]).lower()
    assert "cotistas" in t215 and "rendimentos" in t215 and "assembleia" in t215 and SEPARADOR_PAGINA in t215
    assert float(docs[215]["frac_chars_ocr"]) == 1.0
    assert classe[216] == "OK" and txt(docs[216]["metodo"]) == METODO_OCR_DOC
    t216 = txt(docs[216]["texto"])
    assert t216.startswith(pt3.strip()[:40]) and "rendimentos" in t216.split(SEPARADOR_PAGINA)[1]
    assert 0 < float(docs[216]["frac_chars_ocr"]) < 1
    pocr = {(int(r["id"]), int(r["pagina"])): r for r in pd.read_parquet(pub / "cd04_paginas_ocr.parquet").to_dict("records")}
    assert set(pocr) == {(202, 1), (202, 2), (202, 3), (203, 1), (203, 2), (206, 4), (215, 1), (215, 2), (216, 2),
                         (217, 1)}, set(pocr)
    st = {k: txt(r["status"]) for k, r in pocr.items()}
    assert all(st[k] == "OCR_REJEITADO" for k in pocr if k[0] in (202, 203)) and st[(206, 4)] == "OCR_REJEITADO"
    assert st[(215, 1)] == st[(215, 2)] == st[(216, 2)] == "ACEITO", st
    assert st[(217, 1)] in ("ACEITO", "OCR_REJEITADO")
    if st[(217, 1)] == "ACEITO":
        assert txt(pocr[(217, 1)]["qualidade_ocr"]) == "TABELA"
    assert all(float(pocr[k]["conf_media"]) >= limiar for k in pocr if st[k] == "ACEITO")
    assert all(txt(pocr[k]["metodo"]).startswith(f"tesseract_{info['versao']}_por_psm3_") for k in pocr
               if st[k] != "OCR_ERRO")
    pag = pd.read_parquet(pub / "cd04_paginas.parquet")
    assert len(pag) == len(pd.read_parquet(pub_v1 / "cd04_paginas.parquet"))
    assert set(pag.loc[pag["ocr_status"].astype(str).eq("ACEITO"), "fonte_texto"]) == {"ocr"}
    ent = pd.read_parquet(pub / "cd04_entrada_cd02.parquet")
    assert list(ent.columns) == COLUNAS_CD02
    mets = dict(zip(ent["fnet_id"].astype(int), ent["extraction_method"]))
    assert mets[215] == METODO_OCR_DOC and mets[201] == METODO and {201, 204, 206, 209, 213, 215, 216} <= set(mets)
    fii = pd.read_parquet(pub / "cd04_documento_fii.parquet")
    assert len(fii) == len(pd.read_parquet(pub_v1 / "cd04_documento_fii.parquet"))
    assert bool(fii.loc[fii["id"].eq(215), "entrada_cd02"].all())
    assert (pub / "cd04_fonte_cd02.yaml").read_text(encoding="utf-8").count("fnet_cd04_v2") == 1
    with (pub / "cd04_auditoria_v5.csv").open(encoding="utf-8-sig", newline="") as f:
        aud = list(csv.DictReader(f))
    assert 0 < len(aud) <= N_AUDIT_V5 and list(aud[0].keys()) == CAMPOS_V5
    assert all(st[(int(l["id"]), int(l["pagina"]))] == "ACEITO" for l in aud)
    assert all((pub / l["imagem"]).read_bytes()[:8] == b"\x89PNG\r\n\x1a\n" for l in aud)
    # reprodutibilidade do OCR: mesma imagem, mesmo texto e mesmas confiancas
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument(str(raiz / txt(docs[215]["arquivo_original"])))
    try:
        img, dpi = imagem_pagina(pdf, 1, OCR["dpi"])
    finally:
        pdf.close()
    with tempfile.TemporaryDirectory() as td2:
        rr = []
        for k in range(2):
            png = Path(td2) / f"r{k}.png"
            img.save(png, format="PNG", compress_level=1, dpi=(dpi, dpi))
            rr.append(ocr_arquivo(png, dpi, info["executavel"]))
    assert rr[0]["texto"] == rr[1]["texto"] == txt(pocr[(215, 1)]["texto"]) and rr[0]["confs"] == rr[1]["confs"]
    assert hashlib.sha256(img.tobytes()).hexdigest() == txt(pocr[(215, 1)]["sha256_imagem"])
    # V5: avaliacao da planilha rotulada
    rot = Path(raiz).parent / "auditoria_v5_rotulada.csv"
    with rot.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS_V5, quoting=csv.QUOTE_ALL)
        w.writeheader()
        w.writerows([dict(l, rotulo="COMPLETO") for l in aud])
    a.auditoria, a.write, a.cd04 = str(rot), True, None
    assert executar_avaliacao(a) == 0
    res5 = json.loads((raiz / SAIDA_AVALIACAO_V5 / "cd04_avaliacao_v5.json").read_text(encoding="utf-8"))
    assert res5["v5"]["n"] == len(aud) and res5["v5"]["aprovado"] is True
    assert executar_avaliacao(a) == 2                                            # sem sobrescrita
    return (f"OK (tesseract {info['versao']}; V3 CER mediana limpa {v3['cer_mediana_limpa']}, limiar "
            f"{limiar}; {len(pocr)} paginas; {time.time() - t0:.0f}s)")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--estagio", choices=["extrair", "avaliar", "ocr"], default="extrair")
    ap.add_argument("--cd03", default=None,
                    help=f"publicacao do CD03 (relativa ao projeto; padrao {CD03_PADRAO}, ou {ESCALA346['cd03']} "
                         "com --escala346)")
    ap.add_argument("--write", action="store_true", help="publica em pasta nova (nunca sobrescreve)")
    ap.add_argument("--limite", type=int, default=None,
                    help="previa: extrair = N primeiros documentos; ocr = N primeiras paginas da lista")
    ap.add_argument("--sem-v1", action="store_true", help="previa: pula a comparacao com pypdf")
    ap.add_argument("--n-sorteio", type=int, default=N_AUDIT_SORTEIO)
    ap.add_argument("--n-baixa", type=int, default=N_AUDIT_BAIXA)
    ap.add_argument("--output-dir", default=None,
                    help=f"extrair: padrao {SAIDA_PADRAO}; ocr: padrao {SAIDA_V2}")
    ap.add_argument("--auditoria", default=None, help="avaliar: CSV de auditoria rotulado")
    ap.add_argument("--planilha", choices=["v2", "v5"], default="v2", help="avaliar: auditoria V2 (cd04_v1) ou V5 (cd04_v2)")
    ap.add_argument("--cd04", default=None,
                    help=f"ocr: publicacao de entrada (padrao {SAIDA_PADRAO}); avaliar: publicacao com a planilha "
                         f"(padrao {SAIDA_PADRAO} para v2, {SAIDA_V2} para v5)")
    ap.add_argument("--output-avaliacao", default=None,
                    help=f"avaliar: padrao {SAIDA_AVALIACAO} (v2) ou {SAIDA_AVALIACAO_V5} (v5)")
    ap.add_argument("--workers", type=int, default=4,
                    help="processos em paralelo (ocr: Tesseract; extrair, desde a 2.1.0: documentos)")
    ap.add_argument("--escala346", action="store_true",
                    help="2.1.0: escala para os 346 (cd03_v2 -> cd04_v3 e cd04_v4; J2a, J3a e V-E0)")
    ap.add_argument("--so-piloto", action="store_true",
                    help="2.1.0, previa: so os documentos do piloto, com a conferencia V-E0")
    ap.add_argument("--limiar-fixo", type=float, default=None,
                    help=f"2.1.0, ocr: limiar de confianca fixo (J2a; padrao {ESCALA346['limiar_fixo']} com --escala346)")
    ap.add_argument("--referencia-ve0", default=None,
                    help=f"2.1.0: publicacao do piloto para a V-E0 (padrao {ESCALA346['referencia_extrair']} no "
                         f"extrair e {ESCALA346['referencia_ocr']} no ocr)")
    ap.add_argument("--progresso", default=None, help="2.1.0: arquivo JSON de progresso (barra do roteiro)")
    ap.add_argument("--n-v3", type=int, default=V3["n_paginas"], help="ocr: paginas da validacao V3")
    ap.add_argument("--n-v5", type=int, default=N_AUDIT_V5, help="ocr: paginas da auditoria V5")
    ap.add_argument("--self-test", action="store_true", help="testes offline em pasta temporaria")
    a = ap.parse_args()
    if a.self_test:
        _self_test(a.root.resolve())
        return 0
    if a.estagio == "avaliar":
        return executar_avaliacao(a)
    signal.signal(signal.SIGTERM, _sinal_para_interrupcao)     # 2.1.0: 'parar' do roteiro (SIGTERM ao grupo)
    try:
        rc = executar_ocr(a) if a.estagio == "ocr" else executar_extracao(a)
        imprimir_memoria()                                       # 2.1.1: para a estimativa do roteiro
        return rc
    except KeyboardInterrupt:
        print("\nINTERROMPIDO a pedido: nada foi publicado (a publicacao so existe depois da renomeacao final).",
              flush=True)
        return 130


def _sinal_para_interrupcao(signum, frame) -> None:
    """SIGTERM vira KeyboardInterrupt: os 'finally' rodam e a pasta temporaria da publicacao e removida."""
    raise KeyboardInterrupt


if __name__ == "__main__":
    sys.exit(main())
