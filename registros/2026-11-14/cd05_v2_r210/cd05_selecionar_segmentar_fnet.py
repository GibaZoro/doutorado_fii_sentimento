#!/usr/bin/env python3
"""CD05 - selecao do corpus FNET para sentimento e segmentacao em frases (etapa 24c).

Proposta aprovada em 13/11/2026: documentacao/PROPOSTA_CD05_selecao_corpus_sentimento_v1.md.
v2 (revisao 2.0.0; proposta PROPOSTA_CD05_v2_filtro_narrativo_V8.md, aprovada em 14/11/2026, apos a
reprovacao da V8 na v1): filtro narrativo com A1 (cabecalho/rodape corrido), A2 (>= 7 palavras) e A3
(ponto de abreviacao final); rodada 2 da V8 com amostra nova e instrucao revisada. Publica cd05_v2.
Revisao 2.1.0 (aprovada em 14/11/2026, depois do diagnostico diag_cd05_v2_a1_r2 e antes de qualquer
rotulagem da rodada 2): a A1 passa a exigir cobertura (chave em mais de 40% das paginas com texto, ou 70%
em documentos com menos de 6 paginas), como na implementacao do metodo de Lin (2003) na biblioteca dedoc.

Entrada (somente leitura):
  - publicacao cd04_v2 (documentos com texto, paginas, vinculo documento-FII), com V3 aprovado
    no manifesto e V5 aprovado em cd04_v2_auditoria_v5;
  - inventario do CD03 (cd03_v1), para modalidade (AP/RE/RC) e descricao do status.
Nada e apagado: a selecao e as marcas sao colunas; o CD02 recebe todos os documentos da cd04_v2.

S1  Grupo de cada documento por categoria/tipo do FNET:
      G1 comunicacao da gestao (Relatorios)                     -> principal
      G2 eventos (Fato Relevante, Comunicado ao Mercado)        -> principal
      G3 governanca (Assembleia, Atos do Administrador)         -> sensibilidade
      G5 outros (Outras Informacoes / Outros Documentos)        -> sensibilidade
      G4 estruturado/numerico (Aviso aos Cotistas, Rentabilidade, Perfil do Fundo) -> fora_sentimento
    Documento fora do CD02 (motivo_fora_cd02 do CD04) -> uso fora_cd02. Categoria/tipo sem
    mapeamento interrompe a execucao (nenhuma atribuicao silenciosa).
S2  Cada documento e uma "safra" disponivel desde a propria dataEntrega; o status de hoje
    (AC/IC/CC) nao filtra. Versoes formam familias pela chave CNPJ + categoria + tipo + especie +
    data de referencia, em ordem de entrega/versao. Reapresentacao (RE/RC ou versao > 1) liga a
    familia unica da chave; com mais de uma familia candidata (revisao 1.0.1): ficam as de ultima versao
    = versao - 1; se uma unica delas esta inativa (IC) no FNET, liga a ela; senao, a de maior semelhanca
    (resemblance de Broder, 1997, em 5-shingles de palavras) se >= 0,5; senao fica independente.
    Saida: familia, ordem, id substituido/substituto e validade [available_at, valido_ate).
S3  Segmentacao por regras (sem pacote novo), pagina a pagina: junta quebras de linha do PDF,
    separa itens de lista e frases (. ! ? ; ... seguidos de maiuscula/numero, com lista de
    abreviacoes; linha longa de prosa sem pontuacao continua na seguinte). Marcas por unidade, calculadas so com documentos ANTERIORES (lotes de mesmo
    available_at nao se enxergam):
      repetida_fii       chave da frase ja apareceu em documento anterior do mesmo FII;
      padrao_entre_fiis  ja apareceu antes em documentos de >= 3 outros FIIs;
      tabela_numero      regra E2 de TABELA aplicada a unidade (digitos >= 0,30 e funcionais < 0,10);
      titulo             unidade curta (<= 10 palavras alfabeticas) sem pontuacao final (inclusive item de
                         lista curto), ou toda em maiusculas (refinamentos de implementacao);
      fragmento          (refinamento de implementacao) unidade com no maximo 1 palavra de 2+ letras, que
                         comeca em minuscula, ou que nao e item nem titulo e nao termina em . ! ? ; : ...
                         (linha de tabela com rotulos, frase cortada por pagina/coluna);
      repetida_doc       (descritiva, fora das variantes) chave repetida dentro do mesmo documento.
      margem_pagina      (v2, A1) cabecalho/rodape corrido: chave em >= 3 paginas do mesmo documento e em
                         mais de 40% das paginas com texto (mais de 70% se o documento tem menos de 6 paginas)
                         (Lin, 2003);
      curta              (v2, A2) menos de 7 palavras alfabeticas (Kohlschutter et al., 2010);
      A3 (v2)            "S.A.", "Ltda.", "Cia.", "Sec." no fim da unidade nao contam como pontuacao final.
    narrativa = nao tabela_numero, titulo, fragmento, margem_pagina nem curta;
    nova = narrativa sem repetida_fii e sem padrao_entre_fiis.
    Variantes: nivel (unidades narrativas) e novidade (unidades novas).
    Chave: blake2b de 8 bytes do texto normalizado (NFKC, minusculas, sem marcador de item,
    digitos -> 0, espacos colapsados).
V6-V9 Auditoria cega pre-registrada (planilha unica, chave de amostras em arquivo separado). Na v2 so a
      rodada 2 da V8 e sorteada (semente 20261114 + 8); V6, V7 e V9 vem da cd05_v1_auditoria:
      V6 40 unidades narrativas G1/G2 marcadas padrao_entre_fiis: prop. avaliativa <= 0,10;
      V7 40 unidades narrativas G1/G2 repetida_fii e nao padrao: descritiva;
      V8 50 unidades narrativas G1/G2: prop. FRASE_INTEIRA >= 0,90 (todos os rotulos no denominador);
      V9 30 pares ligados (anterior -> reapresentacao): prop. de ligacoes certas (MESMO_DOCUMENTO ou
         ARQUIVO_TROCADO, revisao 1.0.1) >= 0,90; a planilha mostra os metadados do FNET, sem o status.
      Intervalo de Wilson de 95% informado. Estagio "avaliar" confere a planilha rotulada.

Uso (raiz do projeto, .venv_gilberto ativo):
  python scripts/cd05_selecionar_segmentar_fnet.py                    # previa, nada gravado
  python scripts/cd05_selecionar_segmentar_fnet.py --write            # publica cd05_v2
  python scripts/cd05_selecionar_segmentar_fnet.py --estagio avaliar --auditoria <csv> [--write]
  python scripts/cd05_selecionar_segmentar_fnet.py --self-test
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import os
import platform
import random
import re
import shutil
import sys
import tempfile
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import pandas as pd

VERSAO = "CD05_v2"
REVISAO_SCRIPT = "2.1.0"
CD03_PADRAO = "data/text_corpus/registry/cd03_v1"
CD04_PADRAO = "data/text_corpus/registry/cd04_v2"
CD04_V5_PADRAO = "data/text_corpus/registry/cd04_v2_auditoria_v5"
SAIDA_PADRAO = "data/text_corpus/registry/cd05_v2"
SAIDA_AVALIACAO = "data/text_corpus/registry/cd05_v2_auditoria"
AVALIACAO_V1 = "data/text_corpus/registry/cd05_v1_auditoria/cd05_avaliacao_v6_v9.json"
SEMENTE = 20261114          # v2 (rodada 2 da V8); a v1 usou SEMENTE_V1
SEMENTE_V1 = 20261113
SEPARADOR_PAGINA = "\n\f\n"
QUALIDADES_TEXTO = ("OK", "TABELA")

# ----------------------------------------------------------------- S1: grupos
GRUPO_POR_CATEGORIA = {
    "relatorios": "G1",
    "fato relevante": "G2",
    "comunicado ao mercado": "G2",
    "assembleia": "G3",
    "atos de deliberacao do administrador": "G3",
    "aviso aos cotistas": "G4",
}
GRUPO_OUTRAS_INFORMACOES = {          # categoria "Outras Informacoes": por tipo
    "rentabilidade": "G4",
    "perfil do fundo": "G4",
    "perfil do fundo (estruturado)": "G4",
    "outros documentos": "G5",
    "relatorio gerencial em ingles": "G5",
    "demonstracoes financeiras em ingles": "G5",
}
USO_POR_GRUPO = {"G1": "principal", "G2": "principal", "G3": "sensibilidade", "G5": "sensibilidade",
                 "G4": "fora_sentimento"}
NOME_GRUPO = {"G1": "comunicacao_gestao", "G2": "eventos", "G3": "governanca", "G4": "estruturado_numerico",
              "G5": "outros"}

# ----------------------------------------------------------------- S2: versoes
MODALIDADES_REAPRESENTACAO = ("RE", "RC")
SHINGLE_PALAVRAS = 5
LIMIAR_SEMELHANCA = 0.5

# ----------------------------------------------------------------- S3: segmentacao e marcas
MIN_OUTROS_FIIS = 3
MAX_PALAVRAS_TITULO = 10
# v2 (proposta CD05 v2, aprovada em 14/11/2026, apos a reprovacao da V8 na v1)
MIN_PAGINAS_MARGEM = 3            # A1: chave em >= 3 paginas do mesmo documento ...
COBERTURA_MARGEM = 0.4            # ... e em mais de 40% das paginas com texto (documento com >= 6 paginas)
COBERTURA_MARGEM_CURTO = 0.7      # ... ou em mais de 70% (documento com menos de 6 paginas)
PAGINAS_DOC_CURTO = 6             # revisao 2.1.0 (aprovada em 14/11): limiares da implementacao do metodo de
                                  # Lin (2003) na biblioteca dedoc; a posicao na pagina nao e usada
MIN_PALAVRAS_NARRATIVA = 7        # A2: unidade narrativa com >= 7 palavras alfabeticas
ABREV_FINAL = ("s.a.", "ltda.", "cia.", "sec.")   # A3: ponto de abreviacao no fim nao e pontuacao final
LIMITE_PERDA_A2 = 0.05            # perda maxima de caracteres narrativos de G1/G2 pela A2 sem nova decisao
PROSA = {"min_chars": 50, "digitos_max": 0.15}       # linha longa de prosa sem pontuacao final continua na seguinte
LIMIARES_TABELA = {"digitos_min": 0.30, "func_pt_max": 0.10}       # regra E2 (CD04) de TABELA
FUNC_PT = set("""de a o que e do da em um para com nao uma os no se na por mais as dos como mas ao
das ou seu sua pelo pela foi ser sao fundo cotas cotistas valor mes""".split())   # identica ao CD04 (E2)
RE_TOKEN_ASCII = re.compile(r"[a-z]+")
RE_PALAVRA = re.compile(r"\w+", re.UNICODE)
RE_PALAVRA_ALFA = re.compile(r"[^\W\d_]+", re.UNICODE)
RE_ROTULO_INICIO = re.compile(r"^[^\s:]+(?: [^\s:]+){0,2}:")
RE_DIGITOS = re.compile(r"\d")
RE_ESPACOS = re.compile(r"\s+")
CHARS_MARCADOR = "•▪●◦‣∙■□▫◆◇►▶➢➤✓✔➔→-–—*\uf0a7\uf0b7\uf076\uf0d8\uf0fc"   # \uf0..: marcadores de fonte Symbol/Wingdings
RE_ITEM = re.compile(r"^(?:[•▪●◦‣∙■□▫◆◇►▶➢➤✓✔➔→\-–—*]\s+|[\uf000-\uf0ff]\s*|\(?\d{1,2}[.)]\s+|\(?[A-Za-z]\)\s+|"
                     r"\(?[ivxIVX]{1,5}\)\s+|[IVX]{1,5}\s*[-–—]\s+)")
RE_FIM_TERMINAL = re.compile(r"[.!?;:…][\"'”’»)\]]*$")
RE_FIM_FRASE = re.compile(r"[.!?;…][\"'”’»)\]]*$")
RE_CANDIDATO = re.compile(r"[.!?;…]+[\"'”’»)\]]*(?=\s)")
RE_NUMERO_ITEM = re.compile(r"\(?\d{1,2}\.")
RE_SIGLA_PONTOS = re.compile(r"(?:[^\W\d_]{1,3}\.)+[^\W\d_]{1,3}", re.UNICODE)
FECHAMENTOS = "\"'”’»)]"
ABERTURAS = "\"“'«(["
JUNCAO = set("""de da do das dos a o as os e em no na nos nas num numa com para pra por pelo pela pelos pelas
que ao aos à às um uma uns umas se ou entre sobre sem sob até como mais menos seu sua seus suas este esta
estes estas esse essa esses essas cujo cuja cujos cujas onde quando também não nem r$ us$ via contra desde
perante após ante conforme segundo mediante durante""".split())
ABREVIACOES = set("""sr sra srs sras dr dra drs dras prof profa profs eng enga adv exmo exma exmos ilmo ilma
art arts inc incs par § nº n° n núm num pág pag págs pags p pp fl fls cap caps obs aprox máx max mín min ref refs
cf vs av tel cep doc docs vol ed op cit ltda cia jan fev mar abr mai jun jul ago set out nov dez""".split())

# ----------------------------------------------------------------- V6-V9: auditoria
N_V6, N_V7, N_V8, N_V9 = 40, 40, 50, 30
AUDITORIA_PADRAO = {"V8": N_V8}   # v2: so a rodada 2 da V8; V6, V7 e V9 vem da cd05_v1_auditoria
CRITERIOS = {"v6_prop_avaliativa_max": 0.10, "v8_prop_frase_inteira_min": 0.90,
             "v9_prop_ligacao_certa_min": 0.90}
LIGACAO_CERTA = ("MESMO_DOCUMENTO", "ARQUIVO_TROCADO")      # V9: rotulos que contam como ligacao certa
PERGUNTAS = {
    "A": ("AVALIATIVA", "NAO_AVALIATIVA", "ILEGIVEL"),
    "B": ("FRASE_INTEIRA", "FRASE_CORTADA", "FRASES_GRUDADAS", "NAO_E_FRASE"),
    "C": ("MESMO_DOCUMENTO", "ARQUIVO_TROCADO", "DOCUMENTO_DIFERENTE", "INCERTO"),
}
CAMPOS_AUDITORIA = ["ordem", "pergunta", "id", "ordem_unidade", "id_anterior", "fiis", "categoria", "tipo",
                    "data_entrega", "metadados", "texto", "contexto_antes", "contexto_depois", "texto_anterior",
                    "rotulos_validos", "rotulo", "observacao"]
CAMPOS_CHAVE = ["ordem", "amostra", "pergunta", "id", "ordem_unidade", "id_anterior", "grupo", "ligacao",
                "similaridade"]
IDENTIFICACAO = ("pergunta", "id", "ordem_unidade", "id_anterior")
CHARS_EXCERTO_V9 = 2500
INSTRUCOES_AUDITORIA = """AUDITORIA DO CD05 v2 - rodada 2 da V8 (pergunta B) - como rotular

Cada linha traz uma unidade (frase) com a unidade anterior e a seguinte do mesmo documento. Preencha so a
coluna "rotulo" (e, se quiser, "observacao"). Nao altere as outras colunas.
As perguntas A e C (V6, V7 e V9) foram feitas na v1 (cd05_v1_auditoria) e nao sao refeitas.

PERGUNTA B - A unidade em destaque e uma frase inteira? (instrucao revisada, aprovada em 14/11/2026)
  FRASE_INTEIRA   frase completa, com sentido proprio, do corpo do texto ou de item de lista; inclui aviso
                  legal escrito como frase (ex.: "A rentabilidade divulgada nao e liquida de impostos.").
  FRASE_CORTADA   falta um pedaco no inicio ou no fim (a frase continua na unidade vizinha).
  FRASES_GRUDADAS duas ou mais frases que deveriam estar separadas, ou texto de colunas/tabela misturado.
  NAO_E_FRASE     titulo ou cabecalho; texto repetido na margem das paginas; nota de rodape ou fonte
                  ("Fonte: ..."); nome solto (empresa, fundo); item de lista sem frase (ex.: "Aval dos
                  socios;"); rotulo seguido de valor; linha de tabela; numero solto.
  Criterio pre-registrado: proporcao de FRASE_INTEIRA >= 0,90 sobre todas as unidades auditadas.

Ao terminar, salve como CSV e rode:
  python scripts/cd05_selecionar_segmentar_fnet.py --estagio avaliar --auditoria <csv> [--write]
"""


# ----------------------------------------------------------------- utilitarios

def agora_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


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


def norm_rotulo(s: str) -> str:
    return RE_ESPACOS.sub(" ", sem_acento(txt(s)).lower()).strip()


def versao_int(v: Any) -> int:
    try:
        return int(float(txt(v)))
    except ValueError:
        return 0


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[Optional[float], Optional[float]]:
    if n == 0:
        return None, None
    p = k / n
    den = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / den
    meia = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return round(centro - meia, 4), round(centro + meia, 4)


# ----------------------------------------------------------------- S1

def grupo_de(categoria: str, tipo: str) -> Optional[str]:
    c = norm_rotulo(categoria)
    if c == "outras informacoes":
        return GRUPO_OUTRAS_INFORMACOES.get(norm_rotulo(tipo))
    return GRUPO_POR_CATEGORIA.get(c)


# ----------------------------------------------------------------- S3: segmentacao

def eh_item(linha: str) -> bool:
    return bool(RE_ITEM.match(linha))


def ultima_palavra(s: str) -> str:
    partes = s.split()
    return partes[-1].lower().strip(",.;:!?\"'”’»)]([“«") if partes else ""


def tipo_juncao(a: str, b: str) -> str:
    """'' (nao junta), ' ' (junta com espaco) ou '-' (hifenizacao: junta sem espaco)."""
    if not a or not b or eh_item(b) or RE_FIM_TERMINAL.search(a):
        return ""
    if a.endswith("-") and len(a) > 1 and a[-2].isalpha() and b[0].islower():
        return "-"
    if b[0].islower():
        return " "
    if a[-1] in ",([/–—":
        return " "
    ult = ultima_palavra(a)
    if ult in JUNCAO:
        return " "
    if b[0].isdigit() and len(ult) >= 2 and ult.isalpha() and ult == ult.lower():
        return " "
    if b[0].isalpha() and not RE_ROTULO_INICIO.match(b) and eh_linha_de_prosa(a):
        return " "
    return ""


def eh_linha_de_prosa(a: str) -> bool:
    """Linha longa, terminada em letra/numero, nao toda em maiusculas, com poucos digitos e com palavra
    funcional do portugues: tipica de paragrafo quebrado pelo PDF (ex.: "...da Rio" + "Bravo, ...")."""
    if len(a) < PROSA["min_chars"] or not a[-1].isalnum():
        return False
    letras = [c for c in a if c.isalpha()]
    if not letras or all(c.isupper() for c in letras):
        return False
    nb = [c for c in a if not c.isspace()]
    if sum(1 for c in nb if c.isdigit()) / len(nb) >= PROSA["digitos_max"]:
        return False
    return any(t in FUNC_PT for t in RE_TOKEN_ASCII.findall(sem_acento(a.lower())))


def blocos_da_pagina(texto: str) -> list[tuple[str, bool]]:
    """Junta as linhas do PDF em blocos (paragrafos ou itens). Retorna (texto, eh_item)."""
    blocos: list[tuple[str, bool]] = []
    atual, item_atual, ultima = "", False, ""
    for bruta in texto.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        linha = RE_ESPACOS.sub(" ", bruta).strip()
        if not linha:
            if atual:
                blocos.append((atual, item_atual))
            atual, item_atual, ultima = "", False, ""
            continue
        if atual:
            j = tipo_juncao(ultima, linha)
            if j == " ":
                atual += " " + linha
            elif j == "-":
                atual += linha
            else:
                blocos.append((atual, item_atual))
                atual, item_atual = linha, eh_item(linha)
        else:
            atual, item_atual = linha, eh_item(linha)
        ultima = linha
    if atual:
        blocos.append((atual, item_atual))
    return blocos


def eh_abreviacao(token: str) -> bool:
    t = token.lstrip(ABERTURAS).lower()
    if not t:
        return False
    if t in ABREVIACOES:
        return True
    if len(t) == 1 and t.isalpha():
        return True
    return bool(RE_SIGLA_PONTOS.fullmatch(t))


def dividir_frases(bloco: str) -> list[str]:
    frases, ini = [], 0
    for m in RE_CANDIDATO.finditer(bloco):
        if m.start() < ini:
            continue
        j = m.end()
        while j < len(bloco) and bloco[j].isspace():
            j += 1
        if j >= len(bloco):
            break
        prox = bloco[j]
        if prox in ABERTURAS and j + 1 < len(bloco):
            prox = bloco[j + 1]
        if not (prox.isupper() or prox.isdigit() or prox in CHARS_MARCADOR):
            continue
        pontuacao = m.group(0).rstrip(FECHAMENTOS)
        if pontuacao == ".":
            antes = bloco[ini:m.start()].split()
            if antes and eh_abreviacao(antes[-1]):
                continue
            if RE_NUMERO_ITEM.fullmatch(bloco[ini:m.end()].strip()):      # "1. Resultado": marcador de item
                continue
        frases.append(bloco[ini:m.end()].strip())
        ini = j
    resto = bloco[ini:].strip()
    if resto:
        frases.append(resto)
    return [f for f in frases if f]


def segmentar_pagina(texto: str) -> list[tuple[str, str]]:
    """Unidades (texto, tipo_unidade) de uma pagina; tipo_unidade em {'frase', 'item_lista'}."""
    unidades = []
    for bloco, item in blocos_da_pagina(texto):
        for f in dividir_frases(bloco):
            unidades.append((f, "item_lista" if item else "frase"))
    return unidades


def norm_chave(s: str) -> str:
    s = RE_ITEM.sub("", unicodedata.normalize("NFKC", s).strip()).lower()
    s = RE_DIGITOS.sub("0", s)
    return RE_ESPACOS.sub(" ", s).strip()


def chave_frase(s: str) -> int:
    d = hashlib.blake2b(norm_chave(s).encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(d, "big", signed=True)


def eh_tabela_numero(s: str) -> bool:
    """Regra E2 (CD04) de pagina TABELA aplicada a unidade."""
    nb = [c for c in s if not c.isspace()]
    if not nb:
        return False
    digitos = sum(1 for c in nb if c.isdigit()) / len(nb)
    tokens = RE_TOKEN_ASCII.findall(sem_acento(s.lower()))
    func = sum(1 for t in tokens if t in FUNC_PT) / len(tokens) if tokens else 0.0
    return digitos >= LIMIARES_TABELA["digitos_min"] and func < LIMIARES_TABELA["func_pt_max"]


def tem_pontuacao_final(s: str, terminal: bool = False) -> bool:
    """Pontuacao final de frase (. ! ? ; ...; com terminal=True tambem ':'). A3 (v2): o ponto de uma
    abreviacao final ("S.A.", "Ltda.", "Cia.", "Sec.") nao conta como fim de frase."""
    partes = s.split()
    if partes and partes[-1].lower().rstrip(FECHAMENTOS) in ABREV_FINAL:
        return False
    return bool((RE_FIM_TERMINAL if terminal else RE_FIM_FRASE).search(s))


def caixa_alta(s: str) -> bool:
    letras = [c for c in s if c.isalpha() and c.upper() != c.lower()]   # so letras com caixa (exclui "ª", "º")
    return len(letras) >= 3 and all(c.isupper() for c in letras)


def eh_titulo(s: str, n_palavras: int) -> bool:
    """Titulo/rotulo: unidade curta (<= 10 palavras alfabeticas) sem pontuacao final de frase (inclusive item
    de lista curto, como "- Despesas Operacionais"), ou unidade toda em maiusculas (cabecalhos, nomes de
    empresas, avisos em caixa alta)."""
    return caixa_alta(s) or (not tem_pontuacao_final(s) and n_palavras <= MAX_PALAVRAS_TITULO)


def eh_fragmento(s: str, tipo_unidade: str, titulo: bool) -> bool:
    """Pedaco que nao forma frase: (a) no maximo 1 palavra de 2+ letras (".", "S.A.", "Helbor;");
    (b) comeca em letra minuscula, depois do marcador de item (continuacao de frase cortada); ou
    (c) nao e item nem titulo e nao termina em . ! ? ; : ... (linha de tabela com rotulos, frase cortada
    por quebra de pagina/coluna)."""
    if sum(1 for w in RE_PALAVRA_ALFA.findall(s) if len(w) >= 2) <= 1:
        return True
    corpo = RE_ITEM.sub("", s).lstrip(ABERTURAS + " ")
    if corpo[:1].islower():
        return True
    return tipo_unidade != "item_lista" and not titulo and not tem_pontuacao_final(s, terminal=True)


# ----------------------------------------------------------------- S2: familias de versoes

def shingles(texto: str, w: int = SHINGLE_PALAVRAS) -> frozenset:
    palavras = RE_PALAVRA.findall(RE_DIGITOS.sub("0", unicodedata.normalize("NFKC", texto).lower()))
    if not palavras:
        return frozenset()
    if len(palavras) < w:
        return frozenset([" ".join(palavras)])
    return frozenset(" ".join(palavras[i:i + w]) for i in range(len(palavras) - w + 1))


def semelhanca(a: frozenset, b: frozenset) -> Optional[float]:
    """Resemblance de Broder (1997): |A inter B| / |A uniao B| dos conjuntos de shingles."""
    if not a or not b:
        return None
    return round(len(a & b) / len(a | b), 4)


def chave_familia(d: dict) -> tuple:
    cnpjs = ";".join(sorted(x.strip() for x in d["cnpjs"].split(";") if x.strip()))
    return (cnpjs, norm_rotulo(d["categoria"]), norm_rotulo(d["tipo"]), norm_rotulo(d["especie"]),
            d["data_referencia"].strip())


def ligar_versoes(docs: list[dict]) -> dict[int, dict]:
    """Familias de versoes (S2). docs: id, cnpjs, categoria, tipo, especie, data_referencia, ts, versao,
    modalidade, texto. Retorna por id: familia_id, ordem_familia, substitui_id, substituido_por_id,
    ligacao, similaridade, n_candidatos, n_candidatos_versao.

    Com uma so familia na chave, liga a ela (REAPRESENTACAO_CHAVE_UNICA). Com mais de uma (revisao 1.0.1):
      1. ficam so as familias cuja ultima versao e a versao do documento - 1 (se houver alguma);
      2. se uma unica delas esta inativa (status IC) no FNET, liga a ela (REAPRESENTACAO_VERSAO_INATIVA);
      3. senao, a de maior semelhanca, se >= LIMIAR_SEMELHANCA (REAPRESENTACAO_SIMILARIDADE);
         abaixo do limiar, o documento fica independente (REAPRESENTACAO_SIMILARIDADE_BAIXA).
    O status IC e posto pelo FNET no ato da reapresentacao e a ligacao so vale a partir da available_at
    do documento novo: nao ha informacao do futuro nos valores em t."""
    ordem = sorted(docs, key=lambda d: (d["ts"], versao_int(d["versao"]), d["id"]))
    cache: dict[int, frozenset] = {}

    def sh(d: dict) -> frozenset:
        if d["id"] not in cache:
            cache[d["id"]] = shingles(d["texto"])
        return cache[d["id"]]

    por_id = {d["id"]: d for d in docs}
    membros: dict[int, list[int]] = {}
    fams_chave: dict[tuple, list[int]] = defaultdict(list)
    res: dict[int, dict] = {}
    for d in ordem:
        k = chave_familia(d)
        reap = d["modalidade"] in MODALIDADES_REAPRESENTACAO or versao_int(d["versao"]) > 1
        info = {"ligacao": "APRESENTACAO", "similaridade": None, "n_candidatos": 0, "n_candidatos_versao": 0,
                "familia_id": d["id"]}
        if reap:
            cands = list(fams_chave[k])
            ultimo = {f: por_id[membros[f][-1]] for f in cands}
            seq = [f for f in cands if versao_int(ultimo[f]["versao"]) == versao_int(d["versao"]) - 1]
            info.update(n_candidatos=len(cands), n_candidatos_versao=len(seq))
            if not cands:
                info["ligacao"] = "REAPRESENTACAO_SEM_ANTERIOR"
            elif len(cands) == 1:
                info.update(ligacao="REAPRESENTACAO_CHAVE_UNICA", familia_id=cands[0],
                            similaridade=semelhanca(sh(ultimo[cands[0]]), sh(d)))
            else:
                pool = seq or cands
                inativas = [f for f in pool if ultimo[f]["status"] == "IC"]
                sims = [(semelhanca(sh(ultimo[f]), sh(d)), f) for f in pool]
                if len(inativas) == 1:
                    f = inativas[0]
                    info.update(ligacao="REAPRESENTACAO_VERSAO_INATIVA", familia_id=f,
                                similaridade=dict((g, s) for s, g in sims)[f])
                else:
                    validas = [(s, f) for s, f in sims if s is not None]
                    if validas:
                        s, f = max(validas, key=lambda x: (x[0], ultimo[x[1]]["ts"], x[1]))
                        info["similaridade"] = s
                        if s >= LIMIAR_SEMELHANCA:
                            info.update(ligacao="REAPRESENTACAO_SIMILARIDADE", familia_id=f)
                        else:
                            info["ligacao"] = "REAPRESENTACAO_SIMILARIDADE_BAIXA"
                    else:
                        info["ligacao"] = "REAPRESENTACAO_SEM_TEXTO"
        f = info["familia_id"]
        if f == d["id"]:
            membros[f] = [d["id"]]
            fams_chave[k].append(f)
            info["substitui_id"] = None
        else:
            info["substitui_id"] = membros[f][-1]
            membros[f].append(d["id"])
        res[d["id"]] = info
    for f, ids in membros.items():
        for pos, i in enumerate(ids):
            res[i]["ordem_familia"] = pos + 1
            res[i]["substituido_por_id"] = ids[pos + 1] if pos + 1 < len(ids) else None
    return res


# ----------------------------------------------------------------- leitura das entradas

def ler_entradas(raiz: Path, cd03_dir: str, cd04_dir: str, v5_dir: str) -> dict:
    b4, b3, b5 = raiz / cd04_dir, raiz / cd03_dir, raiz / v5_dir
    arquivos4 = ["cd04_documentos.parquet", "cd04_paginas.parquet", "cd04_documento_fii.parquet",
                 "cd04_manifesto.json"]
    faltam = [f"{cd04_dir}/{a}" for a in arquivos4 if not (b4 / a).is_file()]
    faltam += [f"{cd03_dir}/{a}" for a in ["cd03_inventario_fnet.parquet"] if not (b3 / a).is_file()]
    faltam += [f"{v5_dir}/{a}" for a in ["cd04_avaliacao_v5.json"] if not (b5 / a).is_file()]
    if faltam:
        raise FileNotFoundError(f"Entradas ausentes: {faltam}")
    man = json.loads((b4 / "cd04_manifesto.json").read_text(encoding="utf-8"))
    if man.get("versao_metodologica") != "CD04_v2":
        raise ValueError(f"{cd04_dir} nao e a publicacao CD04_v2 (versao {man.get('versao_metodologica')})")
    if txt((man.get("v3") or {}).get("status")) != "APROVADO":
        raise ValueError("V3 do CD04 nao aprovado no manifesto da cd04_v2")
    v5 = json.loads((b5 / "cd04_avaliacao_v5.json").read_text(encoding="utf-8"))
    if (v5.get("v5") or {}).get("aprovado") is not True:
        raise ValueError("V5 do CD04 nao aprovado (cd04_avaliacao_v5.json)")
    insumos = {f"{cd04_dir}/{a}": sha256_arquivo(b4 / a) for a in arquivos4}
    insumos[f"{cd03_dir}/cd03_inventario_fnet.parquet"] = sha256_arquivo(b3 / "cd03_inventario_fnet.parquet")
    insumos[f"{v5_dir}/cd04_avaliacao_v5.json"] = sha256_arquivo(b5 / "cd04_avaliacao_v5.json")

    cols_doc = ["id", "categoria", "tipo", "especie", "status", "versao", "available_at", "data_entrega_local",
                "data_referencia", "fiis", "cnpjs", "texto", "n_chars_texto", "motivo_fora_cd02", "classe_extracao",
                "com_ocr"]
    d = pd.read_parquet(b4 / "cd04_documentos.parquet", columns=cols_doc)
    faltam_c = [c for c in cols_doc if c not in d.columns]
    if faltam_c:
        raise ValueError(f"cd04_documentos sem colunas {faltam_c}")
    docs = []
    for r in d[cols_doc].to_dict("records"):
        disp = txt(r["available_at"])
        docs.append({"id": int(r["id"]), "categoria": txt(r["categoria"]), "tipo": txt(r["tipo"]),
                     "especie": txt(r["especie"]), "status": txt(r["status"]), "versao": txt(r["versao"]),
                     "available_at": disp, "ts": pd.Timestamp(disp).tz_convert("UTC") if disp else None,
                     "data_entrega_local": txt(r["data_entrega_local"]),
                     "data_referencia": txt(r["data_referencia"]), "fiis": txt(r["fiis"]), "cnpjs": txt(r["cnpjs"]),
                     "texto": txt(r["texto"]), "motivo_fora_cd02": txt(r["motivo_fora_cd02"]),
                     "classe_extracao": txt(r["classe_extracao"]),
                     "com_ocr": txt(r["com_ocr"]).strip().lower() in ("true", "1")})
    if len({x["id"] for x in docs}) != len(docs):
        raise ValueError("cd04_documentos com id duplicado")
    docs.sort(key=lambda x: x["id"])

    p = pd.read_parquet(b4 / "cd04_paginas.parquet", columns=["id", "pagina", "qualidade_final", "fonte_texto"])
    paginas: dict[int, list[tuple[int, str]]] = defaultdict(list)
    for i, pg, q, fonte in zip(p["id"].tolist(), p["pagina"].tolist(), p["qualidade_final"].tolist(),
                               p["fonte_texto"].tolist()):
        if txt(q) in QUALIDADES_TEXTO:
            paginas[int(i)].append((int(pg), txt(fonte)))
    for v in paginas.values():
        v.sort()

    f = pd.read_parquet(b4 / "cd04_documento_fii.parquet", columns=["id", "FII"])
    fiis_doc: dict[int, list[str]] = defaultdict(list)
    for i, fii in zip(f["id"].tolist(), f["FII"].tolist()):
        if txt(fii) and txt(fii) not in fiis_doc[int(i)]:
            fiis_doc[int(i)].append(txt(fii))

    inv = pd.read_parquet(b3 / "cd03_inventario_fnet.parquet")
    precisa = ["id", "modalidade", "descricaoModalidade", "descricaoStatus"]
    faltam_c = [c for c in precisa if c not in inv.columns]
    if faltam_c:
        raise ValueError(f"inventario do CD03 sem colunas {faltam_c} (necessarias para S2)")
    meta: dict[int, dict] = {}
    for r in inv[precisa].to_dict("records"):
        i = int(r["id"])
        m = {"modalidade": txt(r["modalidade"]).strip().upper(),
             "descricao_modalidade": txt(r["descricaoModalidade"]),
             "descricao_status": txt(r["descricaoStatus"])}
        if i in meta and meta[i] != m:
            raise ValueError(f"inventario do CD03 com metadados divergentes para o id {i}")
        meta[i] = m
    sem_meta = [x["id"] for x in docs if x["id"] not in meta]
    if sem_meta:
        raise ValueError(f"{len(sem_meta)} documentos da cd04_v2 sem linha no inventario do CD03: {sem_meta[:10]}")
    for x in docs:
        x.update(meta[x["id"]])
    return {"docs": docs, "paginas": dict(paginas), "fiis_doc": dict(fiis_doc), "insumos": insumos}


# ----------------------------------------------------------------- execucao principal

COLS_FRASES = ["id", "ordem", "pagina", "fonte_texto", "tipo_unidade", "texto", "n_chars", "n_palavras", "chave",
               "repetida_doc", "repetida_fii", "padrao_entre_fiis", "tabela_numero", "titulo", "fragmento",
               "margem_pagina", "curta", "narrativa", "nova"]


def eh_margem(paginas_da_chave: int, paginas_com_texto: int, limiar: float) -> bool:
    """A1 (revisao 2.1.0): chave em >= MIN_PAGINAS_MARGEM paginas e em mais de `limiar` das paginas com texto."""
    return (paginas_da_chave >= MIN_PAGINAS_MARGEM and paginas_com_texto > 0
            and paginas_da_chave / paginas_com_texto > limiar)


def segmentar_documentos(docs: list[dict], paginas: dict[int, list[tuple[int, str]]]) -> tuple[dict, dict, dict]:
    """Colunas das unidades, intervalo de unidades por documento e contagens de controle."""
    col: dict[str, list] = {c: [] for c in COLS_FRASES if c not in (
        "repetida_fii", "padrao_entre_fiis", "narrativa", "nova")}
    faixa: dict[int, tuple[int, int]] = {}
    ctrl = Counter()
    for d in docs:
        if d["motivo_fora_cd02"] or not d["texto"].strip():
            continue
        partes = d["texto"].split(SEPARADOR_PAGINA)
        pgs = paginas.get(d["id"], [])
        if len(pgs) == len(partes):
            mapa = pgs
        else:
            ctrl["docs_paginas_inconsistentes"] += 1
            mapa = [(0, "")] * len(partes)
        ini = len(col["id"])
        ordem = 0
        vistas: set[int] = set()
        paginas_chave: dict[int, set[int]] = defaultdict(set)
        for n_parte, ((pg, fonte), parte) in enumerate(zip(mapa, partes)):
            for texto, tipo in segmentar_pagina(parte):
                ordem += 1
                k = chave_frase(texto)
                n_pal = len(RE_PALAVRA_ALFA.findall(texto))
                col["id"].append(d["id"])
                col["ordem"].append(ordem)
                col["pagina"].append(pg)
                col["fonte_texto"].append(fonte)
                col["tipo_unidade"].append(tipo)
                col["texto"].append(texto)
                col["n_chars"].append(len(texto))
                col["n_palavras"].append(n_pal)
                col["chave"].append(k)
                col["repetida_doc"].append(k in vistas)
                col["tabela_numero"].append(eh_tabela_numero(texto))
                tit = eh_titulo(texto, n_pal)
                col["titulo"].append(tit)
                col["fragmento"].append(eh_fragmento(texto, tipo, tit))
                col["curta"].append(n_pal < MIN_PALAVRAS_NARRATIVA)
                vistas.add(k)
                paginas_chave[k].add(n_parte)
        # A1: cabecalho/rodape corrido = chave em >= MIN_PAGINAS_MARGEM paginas e com cobertura acima do limiar
        n_pag = len(set().union(*paginas_chave.values())) if paginas_chave else 0
        lim = COBERTURA_MARGEM if n_pag >= PAGINAS_DOC_CURTO else COBERTURA_MARGEM_CURTO
        col["margem_pagina"].extend(eh_margem(len(paginas_chave[col["chave"][u]]), n_pag, lim)
                                    for u in range(ini, len(col["id"])))
        faixa[d["id"]] = (ini, len(col["id"]))
        ctrl["docs_segmentados"] += 1
    return col, faixa, dict(ctrl)


def marcar_repeticoes(col: dict, faixa: dict[int, tuple[int, int]], docs: list[dict],
                      fiis_doc: dict[int, list[str]]) -> None:
    """repetida_fii e padrao_entre_fiis so com documentos anteriores; mesmo available_at = mesmo lote."""
    n = len(col["id"])
    rep, pad = [False] * n, [False] * n
    codigo: dict[str, int] = {}
    proprios = {i: frozenset(codigo.setdefault(f, len(codigo)) for f in fiis_doc.get(i, [])) for i in faixa}
    teto = MIN_OUTROS_FIIS + max((len(s) for s in proprios.values()), default=0) + 1
    vistos_fii: set[tuple[int, int]] = set()
    fiis_chave: dict[int, set[int]] = {}
    chaves = col["chave"]
    lotes: dict[Any, list[int]] = defaultdict(list)
    ts = {d["id"]: d["ts"] for d in docs}
    for i in faixa:
        lotes[ts[i]].append(i)
    for t in sorted(lotes):
        ids = sorted(lotes[t])
        for i in ids:
            own = proprios[i]
            a, b = faixa[i]
            for u in range(a, b):
                k = chaves[u]
                rep[u] = any((f, k) in vistos_fii for f in own)
                s = fiis_chave.get(k)
                pad[u] = s is not None and len(s - own) >= MIN_OUTROS_FIIS
        for i in ids:
            own = proprios[i]
            a, b = faixa[i]
            for u in range(a, b):
                k = chaves[u]
                for f in own:
                    vistos_fii.add((f, k))
                s = fiis_chave.setdefault(k, set())
                if len(s) < teto:
                    s.update(own)
    col["repetida_fii"], col["padrao_entre_fiis"] = rep, pad
    col["narrativa"] = [not (tb or ti or fg or mg or ct) for tb, ti, fg, mg, ct in zip(
        col["tabela_numero"], col["titulo"], col["fragmento"], col["margem_pagina"], col["curta"])]
    col["nova"] = [nv and not r and not p for nv, r, p in zip(col["narrativa"], rep, pad)]


def tabela_selecao(docs: list[dict], fam: dict[int, dict], col: dict, faixa: dict[int, tuple[int, int]],
                   fiis_doc: dict[int, list[str]]) -> pd.DataFrame:
    ts_por_id = {d["id"]: d["available_at"] for d in docs}
    linhas = []
    for d in docs:
        g = grupo_de(d["categoria"], d["tipo"])
        uso = "fora_cd02" if d["motivo_fora_cd02"] else USO_POR_GRUPO[g]
        motivo = d["motivo_fora_cd02"] if d["motivo_fora_cd02"] else f"{g}_{NOME_GRUPO[g]}"
        a, b = faixa.get(d["id"], (0, 0))
        narr = [u for u in range(a, b) if col["narrativa"][u]]
        novas = [u for u in narr if col["nova"][u]]
        fi = fam[d["id"]]
        sucessor = fi["substituido_por_id"]
        linhas.append({
            "id": d["id"], "fiis_doc": ";".join(fiis_doc.get(d["id"], [])), "fiis": d["fiis"],
            "categoria": d["categoria"], "tipo": d["tipo"], "especie": d["especie"],
            "grupo": g, "nome_grupo": NOME_GRUPO[g], "uso": uso, "motivo": motivo,
            "entra_cd02": not d["motivo_fora_cd02"],
            "status": d["status"], "descricao_status": d["descricao_status"], "cancelado_hoje": d["status"] == "CC",
            "modalidade": d["modalidade"], "descricao_modalidade": d["descricao_modalidade"], "versao": d["versao"],
            "available_at": d["available_at"], "data_entrega_local": d["data_entrega_local"],
            "data_referencia": d["data_referencia"],
            "familia_id": fi["familia_id"], "ordem_familia": fi["ordem_familia"],
            "substitui_id": fi["substitui_id"], "substituido_por_id": sucessor,
            "valido_ate": ts_por_id[sucessor] if sucessor is not None else "",
            "ultima_versao": sucessor is None, "ligacao": fi["ligacao"], "similaridade": fi["similaridade"],
            "n_candidatos": fi["n_candidatos"], "n_candidatos_versao": fi["n_candidatos_versao"],
            "n_unidades": b - a, "n_narrativas": len(narr), "n_novas": len(novas),
            "n_chars_texto": len(d["texto"]),
            "chars_narrativas": sum(col["n_chars"][u] for u in narr),
            "chars_novas": sum(col["n_chars"][u] for u in novas),
            "classe_extracao": d["classe_extracao"], "com_ocr": d["com_ocr"],
        })
    t = pd.DataFrame(linhas)
    for c in ("substitui_id", "substituido_por_id"):
        t[c] = pd.array([None if v is None or (isinstance(v, float) and math.isnan(v)) else int(v)
                         for v in t[c].tolist()], dtype="Int64")
    t["similaridade"] = pd.array([None if v is None else float(v) for v in t["similaridade"].tolist()],
                                 dtype="Float64")
    return t


def tabela_frases(col: dict, sel: pd.DataFrame) -> pd.DataFrame:
    f = pd.DataFrame({c: col[c] for c in COLS_FRASES})
    f["chave"] = f["chave"].astype("int64")
    for c in ("ordem", "pagina", "n_chars", "n_palavras"):
        f[c] = f[c].astype("int64")
    g = dict(zip(sel["id"].tolist(), sel["grupo"].tolist()))
    u = dict(zip(sel["id"].tolist(), sel["uso"].tolist()))
    f.insert(1, "grupo", [g[i] for i in f["id"].tolist()])
    f.insert(2, "uso", [u[i] for i in f["id"].tolist()])
    return f


def resumo_grupos(sel: pd.DataFrame, fr: pd.DataFrame) -> pd.DataFrame:
    linhas = []
    for (g, uso), s in sel.groupby(["grupo", "uso"], sort=True):
        ids = set(s["id"].tolist())
        u = fr[fr["id"].isin(ids)]
        n_u = len(u)
        linhas.append({
            "grupo": g, "nome_grupo": NOME_GRUPO[g], "uso": uso, "n_documentos": len(s),
            "n_familias": int(s["familia_id"].nunique()), "n_cancelados_hoje": int(s["cancelado_hoje"].sum()),
            "n_unidades": n_u, "n_narrativas": int(u["narrativa"].sum()), "n_novas": int(u["nova"].sum()),
            "prop_tabela_numero": round(float(u["tabela_numero"].mean()), 4) if n_u else None,
            "prop_titulo": round(float(u["titulo"].mean()), 4) if n_u else None,
            "prop_fragmento": round(float(u["fragmento"].mean()), 4) if n_u else None,
            "prop_margem_pagina": round(float(u["margem_pagina"].mean()), 4) if n_u else None,
            "prop_curta": round(float(u["curta"].mean()), 4) if n_u else None,
            "prop_repetida_fii": round(float(u["repetida_fii"].mean()), 4) if n_u else None,
            "prop_padrao_entre_fiis": round(float(u["padrao_entre_fiis"].mean()), 4) if n_u else None,
            "chars_texto": int(s["n_chars_texto"].sum()), "chars_narrativas": int(s["chars_narrativas"].sum()),
            "chars_novas": int(s["chars_novas"].sum()),
            "mediana_narrativas_por_doc": float(s["n_narrativas"].median()) if len(s) else None,
            "mediana_novas_por_doc": float(s["n_novas"].median()) if len(s) else None,
        })
    return pd.DataFrame(linhas)


def resumo_versoes(sel: pd.DataFrame) -> dict:
    lig = sel.loc[sel["substitui_id"].notna()]
    sims = [float(x) for x in lig["similaridade"].dropna().tolist()]
    sims.sort()
    return {
        "ligacao": dict(Counter(sel["ligacao"].tolist())),
        "n_familias": int(sel["familia_id"].nunique()),
        "n_familias_com_mais_de_uma_versao": int((sel.groupby("familia_id").size() > 1).sum()),
        "n_pares_ligados": len(lig),
        "similaridade_pares_ligados": {
            "n": len(sims), "min": sims[0] if sims else None, "mediana": sims[len(sims) // 2] if sims else None,
            "n_abaixo_limiar": sum(1 for s in sims if s < LIMIAR_SEMELHANCA)},
        "status_x_modalidade": {f"{a}|{b}": int(n) for (a, b), n in
                                sel.groupby(["status", "modalidade"]).size().items()},
    }


# ----------------------------------------------------------------- V6-V9: amostra de auditoria

def _contexto(fr_doc: list[tuple[int, str]], ordem: int) -> tuple[str, str]:
    textos = dict(fr_doc)
    return textos.get(ordem - 1, ""), textos.get(ordem + 1, "")


def amostra_auditoria(sel: pd.DataFrame, fr: pd.DataFrame, textos_doc: dict[int, str],
                      alvo: Optional[dict[str, int]] = None) -> tuple[list[dict], list[dict], dict]:
    """Planilha cega (linhas) e chave das amostras. Amostragem aleatoria simples com semente fixa.
    alvo: tamanho por amostra (V6, V7, V8, V9); so as amostras presentes sao sorteadas. Padrao da v2: so V8."""
    alvo = dict(AUDITORIA_PADRAO if alvo is None else alvo)
    meta = sel.set_index("id")
    princ = fr[(fr["uso"] == "principal") & fr["narrativa"]].sort_values(["id", "ordem"])
    pops = {
        "V6": princ[princ["padrao_entre_fiis"]],
        "V7": princ[princ["repetida_fii"] & ~princ["padrao_entre_fiis"]],
        "V8": princ,
    }
    pares = sel.loc[sel["substitui_id"].notna()].sort_values("id")
    tamanhos = {"V6": len(pops["V6"]), "V7": len(pops["V7"]), "V8": len(pops["V8"]), "V9": len(pares)}
    escolhidas: dict[str, list] = {"V6": [], "V7": [], "V8": [], "V9": []}
    for k, semente_k in (("V6", 6), ("V7", 7), ("V8", 8)):
        if k not in alvo:
            continue
        idx = list(range(len(pops[k])))
        rnd = random.Random(SEMENTE + semente_k)
        sel_idx = sorted(rnd.sample(idx, min(alvo[k], len(idx))))
        escolhidas[k] = [pops[k].iloc[j] for j in sel_idx]
    if "V9" in alvo:
        idx9 = list(range(len(pares)))
        sel9 = sorted(random.Random(SEMENTE + 9).sample(idx9, min(alvo["V9"], len(idx9))))
        escolhidas["V9"] = [pares.iloc[j] for j in sel9]

    ids_ctx = {int(r["id"]) for k in ("V6", "V7", "V8") for r in escolhidas[k]}
    ctx = {i: list(zip(g["ordem"].astype(int).tolist(), g["texto"].tolist()))
           for i, g in fr[fr["id"].isin(ids_ctx)].groupby("id")}

    def base(i: int) -> dict:
        m = meta.loc[i]
        return {"id": i, "fiis": txt(m["fiis"]), "categoria": txt(m["categoria"]), "tipo": txt(m["tipo"]),
                "data_entrega": txt(m["data_entrega_local"]) or txt(m["available_at"])}

    def metadados(ant: int, i: int) -> str:
        """Metadados do FNET para a pergunta C. O status de hoje (AC/IC/CC) nao e mostrado, para o
        julgamento nao depender da marca que a regra de ligacao usa."""
        m = meta.loc[i]
        ref = (f"Categoria: {txt(m['categoria'])} | Tipo: {txt(m['tipo']) or '-'} | "
               f"Especie: {txt(m['especie']) or '-'} | Data de referencia: {txt(m['data_referencia']) or '-'}")
        def versao(j: int, papel: str) -> str:
            x = meta.loc[j]
            return (f"{papel}: documento {j}, versao {txt(x['versao'])} "
                    f"({txt(x['descricao_modalidade']) or txt(x['modalidade'])}), entregue em "
                    f"{(txt(x['data_entrega_local']) or txt(x['available_at']))[:16]}")
        return "\n".join([ref, versao(ant, "Versao anterior"), versao(i, "Reapresentacao")])

    def item_unidade(r, amostra: str, pergunta: str) -> tuple[dict, dict]:
        i, o = int(r["id"]), int(r["ordem"])
        antes, depois = _contexto(ctx[i], o) if pergunta == "B" else ("", "")
        lin = dict(base(i), pergunta=pergunta, ordem_unidade=o, id_anterior="", texto=r["texto"],
                   contexto_antes=antes, contexto_depois=depois, texto_anterior="",
                   rotulos_validos=" | ".join(PERGUNTAS[pergunta]), rotulo="", observacao="")
        ch = {"amostra": amostra, "pergunta": pergunta, "id": i, "ordem_unidade": o, "id_anterior": "",
              "grupo": txt(r["grupo"]), "ligacao": "", "similaridade": ""}
        return lin, ch

    bloco_a = [item_unidade(r, "V6", "A") for r in escolhidas["V6"]] + \
              [item_unidade(r, "V7", "A") for r in escolhidas["V7"]]
    random.Random(SEMENTE + 67).shuffle(bloco_a)
    bloco_b = [item_unidade(r, "V8", "B") for r in escolhidas["V8"]]
    bloco_c = []
    for r in escolhidas["V9"]:
        i, ant = int(r["id"]), int(r["substitui_id"])
        lin = dict(base(i), pergunta="C", ordem_unidade="", id_anterior=ant, metadados=metadados(ant, i),
                   texto=textos_doc.get(i, "")[:CHARS_EXCERTO_V9], contexto_antes="", contexto_depois="",
                   texto_anterior=textos_doc.get(ant, "")[:CHARS_EXCERTO_V9],
                   rotulos_validos=" | ".join(PERGUNTAS["C"]), rotulo="", observacao="")
        ch = {"amostra": "V9", "pergunta": "C", "id": i, "ordem_unidade": "", "id_anterior": ant,
              "grupo": txt(r["grupo"]), "ligacao": txt(r["ligacao"]),
              "similaridade": "" if pd.isna(r["similaridade"]) else float(r["similaridade"])}
        bloco_c.append((lin, ch))
    linhas, chave = [], []
    for ordem, (lin, ch) in enumerate(bloco_a + bloco_b + bloco_c, 1):
        lin["ordem"], ch["ordem"] = ordem, ordem
        linhas.append({c: lin.get(c, "") for c in CAMPOS_AUDITORIA})
        chave.append({c: ch.get(c, "") for c in CAMPOS_CHAVE})
    info = {"populacoes": tamanhos, "alvo": alvo,
            "sorteados": {k: len(v) for k, v in escolhidas.items() if k in alvo}, "semente": SEMENTE}
    return linhas, chave, info


def csv_bytes(linhas: list[dict], campos: list[str]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=campos, quoting=csv.QUOTE_ALL)
    w.writeheader()
    w.writerows(linhas)
    return ("﻿" + buf.getvalue()).encode("utf-8")


# ----------------------------------------------------------------- avaliacao (V6-V9)

def ler_csv_rotulado(caminho: Path) -> list[dict]:
    """CSV rotulado: separador ',', ';' ou tabulacao; UTF-8 (com/sem BOM) ou Windows-1252."""
    dados = caminho.read_bytes()
    try:
        texto = dados.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = dados.decode("cp1252")
    primeira = texto.splitlines()[0] if texto else ""
    sep = max([",", ";", "\t"], key=lambda c: primeira.count(c))
    linhas = list(csv.DictReader(io.StringIO(texto, newline=""), delimiter=sep))
    return [{(k or "").strip(): (v or "") for k, v in l.items()} for l in linhas]


def conferir_rotulada(rotulada: list[dict], publicada: list[dict], chave: list[dict]) -> list[dict]:
    """Junta rotulos (por 'ordem') a planilha publicada, conferindo a identificacao, e anexa a amostra."""
    por_ordem = {l.get("ordem", "").strip(): l for l in rotulada}
    if set(por_ordem) != {l["ordem"] for l in publicada}:
        raise ValueError("a planilha rotulada nao tem as mesmas linhas (coluna 'ordem') da publicada")
    divergentes = [l["ordem"] for l in publicada
                   if any(por_ordem[l["ordem"]].get(c, "").strip() != l[c].strip() for c in IDENTIFICACAO)]
    if divergentes:
        raise ValueError(f"colunas de identificacao alteradas nas linhas (ordem): {divergentes[:20]}")
    ch = {l["ordem"]: l for l in chave}
    if set(ch) != {l["ordem"] for l in publicada} or any(
            ch[l["ordem"]][c].strip() != l[c].strip() for l in publicada for c in IDENTIFICACAO):
        raise ValueError("chave de amostras inconsistente com a planilha publicada")
    saida = []
    for l in publicada:
        r = por_ordem[l["ordem"]]
        saida.append(dict(l, rotulo=r.get("rotulo", "").strip().upper(), observacao=r.get("observacao", ""),
                          amostra=ch[l["ordem"]]["amostra"], ligacao=ch[l["ordem"]]["ligacao"]))
    return saida


def _prop(rot: list[str], alvo) -> dict:
    alvos = (alvo,) if isinstance(alvo, str) else tuple(alvo)
    k, n = sum(1 for r in rot if r in alvos), len(rot)
    return {"n": n, "k": k, "prop": round(k / n, 4) if n else None, "ic95_wilson": wilson(k, n),
            "rotulos": dict(Counter(rot))}


def avaliar_v6_v9(linhas: list[dict]) -> dict:
    invalidas = [l["ordem"] for l in linhas if l["rotulo"] not in PERGUNTAS.get(l["pergunta"], ())]
    if invalidas:
        raise ValueError(f"rotulos ausentes ou invalidos nas linhas (ordem): {invalidas[:20]}; validos: "
                         f"{ {k: list(v) for k, v in PERGUNTAS.items()} }")
    por = defaultdict(list)
    for l in linhas:
        por[l["amostra"]].append(l["rotulo"])
    presentes = {f"v{k[1:]}" for k in por}
    v6, v7 = _prop(por["V6"], "AVALIATIVA"), _prop(por["V7"], "AVALIATIVA")
    v8, v9 = _prop(por["V8"], "FRASE_INTEIRA"), _prop(por["V9"], LIGACAO_CERTA)
    v6.update(criterio_prop_max=CRITERIOS["v6_prop_avaliativa_max"],
              aprovado=None if v6["prop"] is None else v6["prop"] <= CRITERIOS["v6_prop_avaliativa_max"])
    v7.update(criterio="descritivo")
    v8.update(criterio_prop_min=CRITERIOS["v8_prop_frase_inteira_min"],
              aprovado=None if v8["prop"] is None else v8["prop"] >= CRITERIOS["v8_prop_frase_inteira_min"])
    v9.update(criterio_prop_min=CRITERIOS["v9_prop_ligacao_certa_min"], rotulos_ligacao_certa=list(LIGACAO_CERTA),
              aprovado=None if v9["prop"] is None else v9["prop"] >= CRITERIOS["v9_prop_ligacao_certa_min"])
    lig = defaultdict(Counter)
    for l in linhas:
        if l["amostra"] == "V9":
            lig[l["ligacao"]][l["rotulo"]] += 1
    v9["rotulos_por_ligacao"] = {k: dict(v) for k, v in sorted(lig.items())}
    return {k: v for k, v in {"v6": v6, "v7": v7, "v8": v8, "v9": v9}.items() if k in presentes}


# ----------------------------------------------------------------- publicacao

def publicar(raiz: Path, destino_rel: str, arquivos: dict[str, Any], manifesto: dict, nome_manifesto: str) -> Path:
    destino = (raiz / destino_rel).resolve()
    if not destino.is_relative_to(raiz.resolve()):
        raise ValueError("Destino fora da raiz do projeto")
    if destino.exists():
        raise FileExistsError(f"Saida existente, sem sobrescrita: {destino}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=".cd05_tmp_", dir=destino.parent))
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


def parametros() -> dict:
    return {
        "grupos": {"por_categoria": GRUPO_POR_CATEGORIA, "outras_informacoes_por_tipo": GRUPO_OUTRAS_INFORMACOES,
                   "uso_por_grupo": USO_POR_GRUPO, "nome_grupo": NOME_GRUPO},
        "versoes": {"modalidades_reapresentacao": list(MODALIDADES_REAPRESENTACAO),
                    "chave": ["cnpjs", "categoria", "tipo", "especie", "data_referencia"],
                    "semelhanca": "resemblance de Broder (1997) em shingles de palavras (digitos -> 0)",
                    "shingle_palavras": SHINGLE_PALAVRAS, "limiar_semelhanca": LIMIAR_SEMELHANCA,
                    "uma_familia_na_chave": "liga sem limiar (similaridade registrada)",
                    "varias_familias_na_chave": ["ultima versao = versao - 1", "unica com status IC",
                                                 "semelhanca >= limiar_semelhanca"]},
        "marcas": {"min_outros_fiis": MIN_OUTROS_FIIS, "max_palavras_titulo": MAX_PALAVRAS_TITULO,
                   "juncao_linha_de_prosa": PROSA,
                   "narrativa_v1": "nao tabela_numero, nao titulo e nao fragmento",
                   "tabela_numero": LIMIARES_TABELA, "chave": "blake2b-8 de NFKC/minusculas/sem marcador/digitos->0",
                   "n_abreviacoes": len(ABREVIACOES), "n_palavras_juncao": len(JUNCAO)},
        "filtro_narrativo_v2": {"a1_min_paginas_margem": MIN_PAGINAS_MARGEM,
                                "a1_cobertura_min_exclusiva": {f">= {PAGINAS_DOC_CURTO} paginas": COBERTURA_MARGEM,
                                                               f"< {PAGINAS_DOC_CURTO} paginas": COBERTURA_MARGEM_CURTO},
                                "a1_fonte_limiares": "dedoc HeaderFooterDetector (implementacao de lin2003headerfooter)",
                                "a2_min_palavras_narrativa": MIN_PALAVRAS_NARRATIVA,
                                "a3_abreviacoes_finais": list(ABREV_FINAL), "limite_perda_a2": LIMITE_PERDA_A2,
                                "narrativa": "nao tabela_numero, titulo, fragmento, margem_pagina nem curta"},
        "auditoria": {"amostras": AUDITORIA_PADRAO, "criterios": CRITERIOS, "semente": SEMENTE,
                      "semente_v1": SEMENTE_V1, "herdados_da_v1": ["V6", "V7", "V9"],
                      "chars_excerto_v9": CHARS_EXCERTO_V9},
    }


def custo_filtro(fr: pd.DataFrame, sel: pd.DataFrame) -> dict:
    """Custo das regras A1 (margem_pagina) e A2 (curta) nas unidades de G1/G2 que seriam narrativas pela v1."""
    u = fr[fr["uso"] == "principal"]
    base = u[~u["tabela_numero"] & ~u["titulo"] & ~u["fragmento"]]
    a1 = base[base["margem_pagina"]]
    a2 = base[~base["margem_pagina"] & base["curta"]]
    fim = u[u["narrativa"]]
    chars_base = int(base["n_chars"].sum())
    princ = sel[(sel["uso"] == "principal")]
    return {
        "base_v1": {"unidades": len(base), "chars": chars_base},
        "retiradas_a1_margem_pagina": {"unidades": len(a1), "chars": int(a1["n_chars"].sum())},
        "retiradas_a2_curta": {"unidades": len(a2), "chars": int(a2["n_chars"].sum())},
        "narrativas_v2": {"unidades": len(fim), "chars": int(fim["n_chars"].sum())},
        "perda_a2_frac_chars": round(int(a2["n_chars"].sum()) / chars_base, 4) if chars_base else 0.0,
        "limite_perda_a2": LIMITE_PERDA_A2,
        "docs_principais_sem_narrativa": int((princ["n_narrativas"] == 0).sum()),
        "docs_principais": len(princ),
    }


def processar(raiz: Path, cd03: str, cd04: str, v5: str, limite: Optional[int] = None,
              n_auditoria: Optional[dict[str, int]] = None) -> dict:
    ent = ler_entradas(raiz, cd03, cd04, v5)
    docs = ent["docs"]
    sem_grupo = sorted({(d["categoria"], d["tipo"]) for d in docs if grupo_de(d["categoria"], d["tipo"]) is None})
    if sem_grupo:
        raise ValueError(f"categoria/tipo sem grupo definido (decisao pendente, nada publicado): {sem_grupo}")
    sem_data = [d["id"] for d in docs if d["ts"] is None and not d["motivo_fora_cd02"]]
    if sem_data:
        raise ValueError(f"documentos do CD02 sem available_at: {sem_data[:10]}")
    if limite:
        com_data = sorted((d for d in docs if d["ts"] is not None), key=lambda d: (d["ts"], d["id"]))[:limite]
        manter = {d["id"] for d in com_data}
        docs = [d for d in docs if d["id"] in manter]
    for d in docs:                                   # documentos sem data entram nas familias pelo fim
        if d["ts"] is None:
            d["ts"] = pd.Timestamp.max.tz_localize("UTC")
    fam = ligar_versoes(docs)
    col, faixa, ctrl = segmentar_documentos(docs, ent["paginas"])
    marcar_repeticoes(col, faixa, docs, ent["fiis_doc"])
    for d in docs:
        if d["ts"] == pd.Timestamp.max.tz_localize("UTC"):
            d["ts"] = None
    sel = tabela_selecao(docs, fam, col, faixa, ent["fiis_doc"])
    fr = tabela_frases(col, sel)
    rg = resumo_grupos(sel, fr)
    textos = {d["id"]: d["texto"] for d in docs}
    linhas, chave, info_aud = amostra_auditoria(sel, fr, textos, n_auditoria)
    resumo = {
        "documentos": len(sel), "uso": dict(Counter(sel["uso"].tolist())),
        "grupo": dict(Counter(sel["grupo"].tolist())),
        "fora_cd02_por_motivo": dict(Counter(sel.loc[sel["uso"] == "fora_cd02", "motivo"].tolist())),
        "unidades": len(fr), "narrativas": int(fr["narrativa"].sum()), "novas": int(fr["nova"].sum()),
        "controle_segmentacao": ctrl,
        "n_chars_unidade": {"mediana": float(fr["n_chars"].median()) if len(fr) else None,
                            "p99": float(fr["n_chars"].quantile(0.99)) if len(fr) else None,
                            "max": int(fr["n_chars"].max()) if len(fr) else None},
        "versoes": resumo_versoes(sel), "auditoria": info_aud, "custo_filtro_v2": custo_filtro(fr, sel),
        "fiis_sem_vinculo": int((sel["fiis_doc"] == "").sum()),
    }
    return {"sel": sel, "fr": fr, "rg": rg, "linhas": linhas, "chave": chave, "resumo": resumo,
            "insumos": ent["insumos"]}


def imprimir_resumo(res: dict) -> None:
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    r = res["resumo"]
    print("documentos:", r["documentos"], "| uso:", r["uso"])
    print("fora do CD02 por motivo:", r["fora_cd02_por_motivo"])
    print("unidades:", r["unidades"], "| narrativas:", r["narrativas"], "| novas:", r["novas"],
          "| controle:", r["controle_segmentacao"], "| chars por unidade:", r["n_chars_unidade"])
    print("documentos sem FII vinculado:", r["fiis_sem_vinculo"])
    print("\nresumo por grupo:")
    print(res["rg"][["grupo", "uso", "n_documentos", "n_familias", "n_unidades", "n_narrativas", "n_novas",
                     "prop_tabela_numero", "prop_titulo", "prop_fragmento", "prop_margem_pagina", "prop_curta",
                     "prop_repetida_fii", "prop_padrao_entre_fiis",
                     "mediana_narrativas_por_doc", "mediana_novas_por_doc"]].to_string(index=False))
    print("\nversoes:", json.dumps(r["versoes"], ensure_ascii=False))
    print("auditoria:", json.dumps(r["auditoria"], ensure_ascii=False))
    print("custo do filtro v2 (G1/G2):", json.dumps(r["custo_filtro_v2"], ensure_ascii=False))


def executar_selecao(a: argparse.Namespace) -> int:
    raiz = a.root.resolve()
    if a.write and a.limite:
        print("ERRO: --limite so vale para a previa (sem --write).")
        return 2
    try:
        res = processar(raiz, a.cd03, a.cd04, a.cd04_auditoria, limite=a.limite)
    except (FileNotFoundError, ValueError) as e:
        print("ERRO:", e)
        return 2
    print(f"=== {VERSAO} (revisao {REVISAO_SCRIPT}) | selecao e segmentacao ===")
    imprimir_resumo(res)
    saida = a.output_dir or SAIDA_PADRAO
    perda = res["resumo"]["custo_filtro_v2"]["perda_a2_frac_chars"]
    if perda > LIMITE_PERDA_A2:
        print(f"\nAVISO: a regra A2 retira {perda:.1%} dos caracteres narrativos de G1/G2 (limite "
              f"{LIMITE_PERDA_A2:.0%}). Pela proposta aprovada, a decisao volta para o usuario antes do --write.")
        if a.write and not a.aceitar_perda_a2:
            print("ERRO: publicacao bloqueada. Depois da decisao registrada, use --aceitar-perda-a2.")
            return 2
    if not a.write:
        print("\nPRE-VISUALIZACAO: nada publicado. Use --write para publicar em", saida)
        return 0
    manifesto = {
        "versao_metodologica": VERSAO, "aceitou_perda_a2_acima_do_limite": bool(perda > LIMITE_PERDA_A2), "revisao_script": REVISAO_SCRIPT, "gerado_utc": agora_utc(),
        "parametros": parametros(), "resumo": res["resumo"], "inputs_sha256": res["insumos"],
        "entradas": {"cd03": a.cd03, "cd04": a.cd04, "cd04_auditoria_v5": a.cd04_auditoria},
        "script": {"sha256": sha256_arquivo(Path(__file__).resolve())},
        "bibliotecas": {"python": platform.python_version(), "pandas": versao_pacote("pandas"),
                        "pyarrow": versao_pacote("pyarrow")},
    }
    arquivos = {"cd05_documentos_selecao.parquet": res["sel"], "cd05_frases.parquet": res["fr"],
                "cd05_resumo_grupos.csv": res["rg"],
                "cd05_auditoria.csv": csv_bytes(res["linhas"], CAMPOS_AUDITORIA),
                "cd05_auditoria_chave.csv": csv_bytes(res["chave"], CAMPOS_CHAVE),
                "cd05_auditoria_instrucoes.txt": INSTRUCOES_AUDITORIA.encode("utf-8")}
    try:
        destino = publicar(raiz, saida, arquivos, manifesto, "cd05_manifesto.json")
    except (FileExistsError, ValueError) as e:
        print("ERRO:", e)
        return 2
    print("\nPUBLICADO EM:", destino)
    return 0


def executar_avaliacao(a: argparse.Namespace) -> int:
    raiz = a.root.resolve()
    if not a.auditoria:
        print("ERRO: informe --auditoria <csv rotulado>.")
        return 2
    pub = raiz / (a.output_dir or SAIDA_PADRAO)
    publicada_csv, chave_csv = pub / "cd05_auditoria.csv", pub / "cd05_auditoria_chave.csv"
    for p in (publicada_csv, chave_csv):
        if not p.is_file():
            print(f"ERRO: arquivo publicado nao encontrado: {p}")
            return 2
    caminho = Path(a.auditoria).resolve()
    with publicada_csv.open(encoding="utf-8-sig", newline="") as f:
        publicada = list(csv.DictReader(f))
    with chave_csv.open(encoding="utf-8-sig", newline="") as f:
        chave = list(csv.DictReader(f))
    try:
        linhas = conferir_rotulada(ler_csv_rotulado(caminho), publicada, chave)
        res = avaliar_v6_v9(linhas)
    except ValueError as e:
        print("ERRO:", e)
        return 2
    print(f"=== {VERSAO} | avaliar {', '.join(k.upper() for k in res)} | {len(linhas)} linhas rotuladas ===")
    print(json.dumps(res, ensure_ascii=False, indent=2))
    for k in ("v6", "v8", "v9"):
        if k in res and res[k]["aprovado"] is False:
            print(f"AVISO: {k.upper()} reprovado: o resultado e registrado e a correcao volta para aprovacao.")
    herdados = {}
    v1 = raiz / AVALIACAO_V1
    if v1.is_file():
        r1 = json.loads(v1.read_text(encoding="utf-8"))
        herdados = {k: r1[k] for k in ("v6", "v7", "v9") if k in r1 and k not in res}
        if herdados:
            print("herdados da v1 (nao refeitos):",
                  {k: {"prop": v.get("prop"), "aprovado": v.get("aprovado")} for k, v in herdados.items()})
    saida = a.output_avaliacao or SAIDA_AVALIACAO
    if not a.write:
        print("\nPRE-VISUALIZACAO: nada publicado. Use --write para publicar em", saida)
        return 0
    manifesto = {"versao_metodologica": VERSAO, "revisao_script": REVISAO_SCRIPT, "gerado_utc": agora_utc(),
                 "resultado": res, "criterios": CRITERIOS, "herdados_da_v1": herdados,
                 "inputs_sha256": {caminho.name: sha256_arquivo(caminho),
                                   str(publicada_csv.relative_to(raiz)): sha256_arquivo(publicada_csv),
                                   str(chave_csv.relative_to(raiz)): sha256_arquivo(chave_csv),
                                   **({AVALIACAO_V1: sha256_arquivo(v1)} if v1.is_file() else {})},
                 "script": {"sha256": sha256_arquivo(Path(__file__).resolve())}}
    try:
        destino = publicar(raiz, saida, {"cd05_auditoria_rotulada.csv": caminho.read_bytes(),
                                         "cd05_avaliacao_v6_v9.json": json_bytes(res)},
                           manifesto, "cd05_avaliacao_manifesto.json")
    except (FileExistsError, ValueError) as e:
        print("ERRO:", e)
        return 2
    print("\nPUBLICADO EM:", destino)
    return 0


# ----------------------------------------------------------------- self-test

def _casos_segmentacao() -> None:
    casos = [
        # quebra de linha do PDF com minuscula na linha seguinte
        ("O objetivo do Fundo e proporcionar aos cotistas renda\nmensal por meio de locacao.",
         ["O objetivo do Fundo e proporcionar aos cotistas renda mensal por meio de locacao."]),
        # linha termina em palavra funcional e a seguinte comeca com nome proprio
        ("Os edificios ficam na cidade de\nBrasilia e funcionam como sede.",
         ["Os edificios ficam na cidade de Brasilia e funcionam como sede."]),
        # titulo seguido de texto: nao junta
        ("Mensagem do Gestor\nO resultado do mes foi positivo. A vacancia caiu.",
         ["Mensagem do Gestor", "O resultado do mes foi positivo.", "A vacancia caiu."]),
        # abreviacoes, sigla com pontos e numero decimal
        ("A Sra. Ana assinou pelo Banco S.A. Silva em 10.11.2026. O art. 5 foi cumprido; Nada mais.",
         ["A Sra. Ana assinou pelo Banco S.A. Silva em 10.11.2026.", "O art. 5 foi cumprido;", "Nada mais."]),
        # itens de lista com continuacao
        ("Destaques:\n▪ O Fundo apresentou resultado de R$0,82 por cota.\n▪ A distribuicao foi de R$0,79,\n"
         "representando 96% do resultado.",
         ["Destaques:", "▪ O Fundo apresentou resultado de R$0,82 por cota.",
          "▪ A distribuicao foi de R$0,79, representando 96% do resultado."]),
        # R$ no fim da linha e valor na seguinte; linha em branco separa paragrafos
        ("O patrimonio liquido somou R$\n74.171.847,58 no mes.\n\nTabela 1",
         ["O patrimonio liquido somou R$ 74.171.847,58 no mes.", "Tabela 1"]),
        # hifenizacao
        ("A compra foi pre-\nvista no regulamento.", ["A compra foi pre-vista no regulamento."]),
        # linha longa de prosa terminada em nome proprio continua na seguinte; rotulo "Xxx:" nao junta
        ("As informacoes sao de propriedade unica e exclusiva da Rio\nBravo, conforme o regulamento.\n"
         "Paredes: alvenaria rebocada revestida com ceramica de boa qualidade\nTeto: laje pintada.",
         ["As informacoes sao de propriedade unica e exclusiva da Rio Bravo, conforme o regulamento.",
          "Paredes: alvenaria rebocada revestida com ceramica de boa qualidade", "Teto: laje pintada."]),
        # reticencias e exclamacao
        ("Seguimos confiantes... O mercado reagiu! Veja abaixo.",
         ["Seguimos confiantes...", "O mercado reagiu!", "Veja abaixo."]),
    ]
    for entrada, esperado in casos:
        obtido = [t for t, _ in segmentar_pagina(entrada)]
        assert obtido == esperado, (entrada, obtido)
    tipos = [t for _, t in segmentar_pagina("Texto:\n- primeiro item\n• segundo item.\n1. Terceiro item\n\uf0b7Quarto item")]
    assert tipos == ["frase", "item_lista", "item_lista", "item_lista", "item_lista"], tipos
    assert not eh_item("-0,45% no mes") and caixa_alta("DESDOBRAMENTO DA 1ª EMISSAO")
    assert [t for t, _ in segmentar_pagina("2. Resultado do mes")] == ["2. Resultado do mes"]
    assert eh_tabela_numero("1,05% 2,93% 0,78% 11,05%") and eh_tabela_numero("R$ 0,79 5,8")
    assert not eh_tabela_numero("O Fundo distribuiu R$ 0,79 por cota em outubro de 2022.")
    assert eh_titulo("Resultado e Rendimentos", 3) and not eh_titulo("Seguimos otimistas.", 2)
    assert eh_titulo("- Despesas Operacionais", 2) and not eh_titulo("- Revisamos o orcamento do ano.", 5)
    assert eh_titulo("Quantidade de Cotas 15.418.106 15.418.106 15.418.106", 3)
    longa = "Inaugurado em 1997 reune parte das marcas mais solidas do varejo nacional com"
    assert eh_fragmento(longa, "frase", False) and not eh_fragmento(longa + " lojas.", "frase", False)
    assert not eh_fragmento(longa, "item_lista", False) and not eh_fragmento("Os ativos estao em:", "frase", False)
    assert eh_fragmento(".", "frase", False) and eh_fragmento("S.A.", "frase", False)
    assert eh_fragmento("Helbor;", "frase", False) and not eh_fragmento("Seguimos otimistas.", "frase", False)
    assert eh_fragmento("(cinco) vezes a quantia mensal do aluguel;", "frase", False)
    assert not eh_fragmento("2019 foi um ano desafiador para o fundo.", "frase", False)
    assert eh_titulo("OLIVEIRA TRUST DISTRIBUIDORA DE TITULOS E VALORES MOBILIARIOS S.A.", 9)
    assert eh_titulo("3. INFORMACOES COMPLEMENTARES", 2)
    # revisao 2.1.0, A1 por cobertura
    assert eh_margem(3, 7, COBERTURA_MARGEM) and not eh_margem(3, 8, COBERTURA_MARGEM)
    assert not eh_margem(4, 10, COBERTURA_MARGEM) and eh_margem(5, 10, COBERTURA_MARGEM)
    assert not eh_margem(2, 2, COBERTURA_MARGEM_CURTO) and not eh_margem(3, 5, COBERTURA_MARGEM_CURTO)
    assert eh_margem(4, 5, COBERTURA_MARGEM_CURTO) and not eh_margem(3, 0, COBERTURA_MARGEM)
    # v2, A3: ponto de abreviacao final nao e pontuacao final
    assert not tem_pontuacao_final("Administrador Banco Fator S.A.") and eh_titulo("Banco Bradesco S.A.", 2)
    assert not tem_pontuacao_final("CRI 38 CRI Iguatemi Salvador Gaia Sec.", terminal=True)
    assert tem_pontuacao_final("A Rio Bravo e a gestora do fundo desde 2016.")
    assert tem_pontuacao_final("Os ativos estao em:", terminal=True) and not tem_pontuacao_final("Os ativos estao em:")
    assert chave_frase("▪ Distribuimos R$ 0,79 por cota.") == chave_frase("Distribuimos  R$ 0,85 por cota.")
    assert chave_frase("Distribuimos R$ 0,79 por cota.") != chave_frase("Distribuimos R$ 0,79 por cotista.")
    a, b = shingles("um dois tres quatro cinco seis"), shingles("um dois tres quatro cinco sete")
    assert semelhanca(a, b) == round(1 / 3, 4) and semelhanca(a, frozenset()) is None
    assert grupo_de("Relatórios", "Relatório Gerencial") == "G1" and grupo_de("Outras Informações", "Rentabilidade") == "G4"
    assert grupo_de("Outras Informações", "Outros Documentos") == "G5" and grupo_de("Outras Informações", "Novo") is None
    assert wilson(0, 0) == (None, None) and wilson(36, 40)[0] < 0.9 < wilson(36, 40)[1]


def _projeto_sintetico(raiz: Path) -> dict:
    """Projeto minimo com cd03_v1, cd04_v2 e cd04_v2_auditoria_v5. Datas e FIIs controlados."""
    comum = "Este material tem carater meramente informativo e nao constitui oferta de cotas do fundo."
    aval_a = "Acreditamos que a vacancia do portfolio deve cair nos proximos meses, com R$ 0,80 por cota."
    aval_a2 = "Acreditamos que a vacancia do portfolio deve cair nos proximos meses, com R$ 0,95 por cota."
    tabela = "1,05% 2,93% 0,78% 11,05%"
    fato1 = ("O Fundo comunica a aquisicao do imovel logistico localizado em Cajamar pelo valor de "
             "R$ 120 milhoes, com renda mensal estimada de R$ 1,1 milhao e contrato atipico de dez anos.")
    fato1b = fato1 + " Retifica-se o prazo do contrato, que e de doze anos."
    com_x = ("A administradora informa a alteracao do endereco de atendimento aos cotistas, que passa a ser "
             "a Avenida Paulista, numero 1000, a partir do proximo mes, sem qualquer outra mudanca.")
    com_y = ("O Fundo esclarece a noticia veiculada na imprensa sobre a renegociacao do contrato de locacao "
             "com o inquilino principal, que segue em andamento e sem decisao tomada pela gestao.")
    outro = ("Fica convocada a assembleia geral extraordinaria para deliberar sobre a sexta emissao de cotas, "
             "nos termos do regulamento e da regulamentacao vigente da comissao de valores mobiliarios.")

    novidade = "Novidade relevante do mes sobre a locacao do galpao em Cajamar."
    rodape = "Material publicitario do fundo com informacoes destinadas exclusivamente aos cotistas."
    duas = "Esta frase longa aparece em apenas duas paginas deste relatorio mensal."
    paginas4 = SEPARADOR_PAGINA.join([
        f"A vacancia fisica do portfolio caiu para tres por cento no mes de agosto.\n{rodape}\n{duas}",
        f"O resultado distribuido foi de oitenta centavos por cota no periodo.\n{rodape}\n{duas}",
        f"A gestao renegociou dois contratos de locacao com reajuste acima da inflacao.\n{rodape}",
        f"Os cotistas aprovaram a nova emissao de cotas em assembleia extraordinaria.\n{rodape}"])
    corpo8 = [f"O imovel numero {n} do portfolio manteve a ocupacao estavel durante o trimestre." for n in
              ("um", "dois", "tres", "quatro", "cinco", "seis", "sete", "oito")]
    rodape8 = "Este material foi preparado pela gestora e nao constitui oferta de cotas do fundo."
    tres8 = "A gestora segue avaliando novas aquisicoes de galpoes logisticos na regiao sudeste."
    paginas8 = SEPARADOR_PAGINA.join(
        f"{c}" + (f"\n{rodape8}" if n % 2 == 0 else "") + (f"\n{tres8}" if n in (1, 4, 6) else "")
        for n, c in enumerate(corpo8))
    corpo5 = [f"A receita de locacao do mes {n} veio em linha com o orcamento aprovado pela gestao." for n in
              ("um", "dois", "tres", "quatro", "cinco")]
    tres5 = "O fundo mantem reserva de caixa suficiente para as despesas dos proximos seis meses."
    quatro5 = "As informacoes deste relatorio nao representam garantia de rentabilidade futura ao cotista."
    paginas5 = SEPARADOR_PAGINA.join(
        f"{c}" + (f"\n{tres5}" if n < 3 else "") + (f"\n{quatro5}" if n > 0 else "") for n, c in enumerate(corpo5))
    info_num = "Numero de cotistas 539 e patrimonio liquido de R$ 120 milhoes na competencia de julho."
    fato2 = ("O Fundo comunica a assinatura de contrato de locacao de nova area no edificio corporativo, com "
             "inicio no proximo trimestre.")
    fato3 = ("Comunicamos aos cotistas e ao mercado em geral a conclusao da venda do galpao localizado em "
             "Barueri, com ganho de capital.")
    fato4 = ("O Fundo informa a aprovacao da distribuicao extraordinaria de rendimentos aos cotistas, a ser "
             "paga no dia quinze do proximo mes.")
    faq = ("Perguntas frequentes sobre a consulta formal: por que a assembleia foi convocada e como votar pela "
           "plataforma eletronica do administrador.")
    faq_web = ("Pagina da internet impressa com o FAQ das assembleias dos fundos e instrucoes de navegacao no "
               "portal de investidores.")
    outro2 = ("Material de apoio da assembleia com a proposta de alteracao do regulamento e a justificativa da "
              "administradora para a mudanca.")

    def doc(i, fii, cat, tipo, t, texto, especie="", status="AC", versao="1", mod="AP", ref="", motivo="",
            paginas=None):
        return {"id": i, "fii": fii, "categoria": cat, "tipo": tipo, "especie": especie, "status": status,
                "versao": versao, "modalidade": mod, "data_referencia": ref, "t": t, "texto": texto,
                "motivo": motivo, "paginas": paginas}

    R, F, C = "Relatórios", "Fato Relevante", "Comunicado ao Mercado"
    RG = "Relatório Gerencial"
    docs = [
        doc(101, "AAAA11", R, RG, "2020-01-10T12:00:00+00:00",
            f"Relatorio Gerencial\n{aval_a}\n{tabela}{SEPARADOR_PAGINA}{comum}", ref="12/2019",
            paginas=[(1, "OK", "nativo"), (2, "VAZIA", ""), (3, "OK", "ocr")]),
        doc(201, "BBBB11", R, RG, "2020-01-10T12:00:00+00:00", f"Relatorio Mensal\n{comum}", ref="12/2019"),
        doc(301, "CCCC11", R, RG, "2020-02-10T12:00:00+00:00", f"{comum}\nNotas do gestor.", ref="01/2020"),
        doc(401, "DDDD11", R, RG, "2020-02-10T12:00:00+00:00", f"{comum}", ref="01/2020"),
        doc(501, "EEEE11", R, RG, "2020-03-10T12:00:00+00:00", f"{comum}", ref="02/2020"),
        doc(102, "AAAA11", R, RG, "2020-03-10T12:00:00+00:00", f"{aval_a2}\n{comum}\n{novidade}",
            ref="01/2020"),
        doc(103, "AAAA11", F, "", "2020-04-01T12:00:00+00:00", fato1, ref="01/04/2020", status="IC"),
        doc(104, "AAAA11", F, "", "2020-04-02T12:00:00+00:00", fato1b, ref="01/04/2020", versao="2", mod="RE"),
        doc(105, "AAAA11", F, "", "2020-04-03T12:00:00+00:00", fato1b + " Sem outras alteracoes.", ref="01/04/2020",
            versao="3", mod="RC"),
        doc(106, "AAAA11", C, "Outros Comunicados", "2020-05-01T12:00:00+00:00", com_x, ref="01/05/2020"),
        doc(107, "AAAA11", C, "Outros Comunicados", "2020-05-01T13:00:00+00:00", com_y, ref="01/05/2020"),
        doc(108, "AAAA11", C, "Outros Comunicados", "2020-05-02T12:00:00+00:00", com_y + " Atualizado.",
            ref="01/05/2020", versao="2", mod="RE"),
        doc(109, "AAAA11", C, "Outros Comunicados", "2020-05-03T12:00:00+00:00", outro, ref="01/05/2020",
            versao="2", mod="RE"),
        doc(110, "AAAA11", F, "", "2020-06-01T12:00:00+00:00", fato1, ref="01/06/2020", versao="2", mod="RE"),
        doc(111, "AAAA11", "Assembleia", "AGE", "2020-06-02T12:00:00+00:00", outro, especie="Edital de Convocação"),
        doc(112, "AAAA11", "Aviso aos Cotistas", "", "2020-06-03T12:00:00+00:00", "Rendimento de R$ 0,80 por cota."),
        doc(113, "AAAA11", "Outras Informações", "Rentabilidade", "2020-06-04T12:00:00+00:00", tabela),
        doc(114, "AAAA11", "Outras Informações", "Outros Documentos", "2020-06-05T12:00:00+00:00", com_x),
        doc(115, "AAAA11", R, RG, "2020-06-06T12:00:00+00:00", "", ref="05/2020", motivo="PRECISA_OCR"),
        doc(116, "AAAA11", R, RG, "2020-07-06T12:00:00+00:00", f"{aval_a}\n{comum}", ref="06/2020", status="CC"),
        doc(128, "AAAA11", R, RG, "2020-11-06T12:00:00+00:00", paginas4, ref="10/2020"),
        doc(140, "AAAA11", R, RG, "2020-12-06T12:00:00+00:00", paginas8, ref="11/2020"),
        doc(141, "AAAA11", R, RG, "2021-01-06T12:00:00+00:00", paginas5, ref="12/2020"),
        # revisao 1.0.1: varias familias na chave -> versao - 1, depois unica IC, depois semelhanca
        doc(117, "AAAA11", F, "", "2020-08-01T12:00:00+00:00", info_num, ref="01/08/2020", status="IC"),
        doc(118, "AAAA11", F, "", "2020-08-01T13:00:00+00:00", fato2, ref="01/08/2020"),
        doc(119, "AAAA11", F, "", "2020-08-02T12:00:00+00:00", fato3, ref="01/08/2020", versao="2", mod="RE"),
        doc(120, "AAAA11", F, "", "2020-09-01T12:00:00+00:00", fato4, ref="01/09/2020", status="IC"),
        doc(121, "AAAA11", F, "", "2020-09-01T13:00:00+00:00", fato4 + " Copia.", ref="01/09/2020", status="CC"),
        doc(122, "AAAA11", F, "", "2020-09-02T12:00:00+00:00", fato4 + " Copia. Retificado.", ref="01/09/2020",
            versao="2", mod="RE"),
        doc(123, "AAAA11", F, "", "2020-10-01T12:00:00+00:00", faq, ref="01/10/2020", status="IC"),
        doc(124, "AAAA11", F, "", "2020-10-02T12:00:00+00:00", faq + " Atualizado em outubro.", ref="01/10/2020",
            versao="2", mod="RE", status="IC"),
        doc(125, "AAAA11", F, "", "2020-10-02T13:00:00+00:00", outro2, ref="01/10/2020", status="IC"),
        doc(126, "AAAA11", F, "", "2020-10-03T12:00:00+00:00", faq_web, ref="01/10/2020", versao="3", mod="RE"),
        doc(127, "AAAA11", F, "", "2020-10-04T12:00:00+00:00", outro2 + " Atualizado.", ref="01/10/2020",
            versao="2", mod="RE"),
    ]
    reg = raiz / "data/text_corpus/registry"
    (reg / "cd03_v1").mkdir(parents=True)
    (reg / "cd04_v2").mkdir(parents=True)
    (reg / "cd04_v2_auditoria_v5").mkdir(parents=True)
    desc_st = {"AC": "Ativo com visualização", "IC": "Inativo com visualização", "CC": "Cancelado com visualização"}
    desc_mod = {"AP": "Apresentação", "RE": "Reapresentação espontânea", "RC": "Reapresentação por exigência"}
    inv = pd.DataFrame([{"id": d["id"], "categoriaDocumento": d["categoria"], "status": d["status"],
                         "descricaoStatus": desc_st[d["status"]], "versao": d["versao"],
                         "modalidade": d["modalidade"], "descricaoModalidade": desc_mod[d["modalidade"]]}
                        for d in docs])
    inv.to_parquet(reg / "cd03_v1/cd03_inventario_fnet.parquet", index=False)
    cnpj = {f: f"{n:02d}.000.000/0001-00" for n, f in enumerate(["AAAA11", "BBBB11", "CCCC11", "DDDD11", "EEEE11"])}
    pd.DataFrame([{
        "id": d["id"], "categoria": d["categoria"], "tipo": d["tipo"], "especie": d["especie"], "status": d["status"],
        "versao": d["versao"], "available_at": d["t"], "data_entrega_local": "", "data_referencia": d["data_referencia"],
        "fiis": d["fii"], "cnpjs": cnpj[d["fii"]], "texto": d["texto"], "n_chars_texto": len(d["texto"]),
        "motivo_fora_cd02": d["motivo"], "classe_extracao": "PRECISA_OCR" if d["motivo"] else "OK", "com_ocr": False}
        for d in docs]).to_parquet(reg / "cd04_v2/cd04_documentos.parquet", index=False)
    pags = []
    for d in docs:
        lista = d["paginas"] or [(n + 1, "OK", "nativo") for n in range(len(d["texto"].split(SEPARADOR_PAGINA)))]
        for pg, q, fonte in lista:
            pags.append({"id": d["id"], "pagina": pg, "qualidade_final": q, "fonte_texto": fonte, "texto": "x"})
    pd.DataFrame(pags).to_parquet(reg / "cd04_v2/cd04_paginas.parquet", index=False)
    pd.DataFrame([{"id": d["id"], "FII": d["fii"], "cnpj": cnpj[d["fii"]]} for d in docs]).to_parquet(
        reg / "cd04_v2/cd04_documento_fii.parquet", index=False)
    (reg / "cd04_v2/cd04_manifesto.json").write_bytes(json_bytes({"versao_metodologica": "CD04_v2",
                                                                    "v3": {"status": "APROVADO"}}))
    (reg / "cd04_v2_auditoria_v5/cd04_avaliacao_v5.json").write_bytes(json_bytes({"v5": {"aprovado": True}}))
    (reg / "cd05_v1_auditoria").mkdir(parents=True)
    (reg / "cd05_v1_auditoria/cd05_avaliacao_v6_v9.json").write_bytes(json_bytes({
        "v6": {"prop": 0.025, "aprovado": True}, "v7": {"prop": 0.3, "criterio": "descritivo"},
        "v8": {"prop": 0.62, "aprovado": False}, "v9": {"prop": 0.9, "aprovado": True}}))
    return {"comum": comum, "aval_a": aval_a, "aval_a2": aval_a2, "tabela": tabela, "novidade": novidade,
            "rodape": rodape, "duas": duas, "rodape8": rodape8, "tres8": tres8, "tres5": tres5, "quatro5": quatro5}


def _rotular(linhas: list[dict], chave: list[dict], ruim: set[str] = frozenset()) -> list[dict]:
    amostra = {c["ordem"]: c["amostra"] for c in chave}
    certo = {"V6": "NAO_AVALIATIVA", "V7": "AVALIATIVA", "V8": "FRASE_INTEIRA", "V9": "MESMO_DOCUMENTO"}
    errado = {"V6": "AVALIATIVA", "V7": "NAO_AVALIATIVA", "V8": "FRASE_CORTADA", "V9": "DOCUMENTO_DIFERENTE"}
    return [dict(l, rotulo=(errado if amostra[l["ordem"]] in ruim else certo)[amostra[l["ordem"]]]) for l in linhas]


def _self_test(raiz_projeto: Path) -> None:
    _casos_segmentacao()
    tmp = Path(tempfile.mkdtemp(prefix="cd05_selftest_"))
    try:
        raiz = tmp / "proj"
        txts = _projeto_sintetico(raiz)
        reg = raiz / "data/text_corpus/registry"
        antes = {p.name: sha256_arquivo(p) for p in sorted(reg.rglob("*")) if p.is_file()}
        ns = argparse.Namespace(root=raiz, cd03=CD03_PADRAO, cd04=CD04_PADRAO, cd04_auditoria=CD04_V5_PADRAO,
                                write=False, limite=None, output_dir=None, auditoria=None, output_avaliacao=None,
                                aceitar_perda_a2=False)
        # previa: nada gravado
        assert executar_selecao(ns) == 0 and not (raiz / SAIDA_PADRAO).exists()
        todas = {"V6": 2, "V7": 2, "V8": 3, "V9": 2}
        res = processar(raiz, CD03_PADRAO, CD04_PADRAO, CD04_V5_PADRAO, n_auditoria=todas)
        sel, fr = res["sel"].set_index("id"), res["fr"]

        def unid(i: int, texto: str) -> pd.Series:
            m = fr[(fr["id"] == i) & (fr["texto"] == texto)]
            assert len(m) == 1, (i, texto, fr[fr["id"] == i]["texto"].tolist())
            return m.iloc[0]

        # S1: grupos e usos
        assert sel.loc[101, "uso"] == "principal" and sel.loc[103, "grupo"] == "G2"
        assert sel.loc[111, "uso"] == "sensibilidade" and sel.loc[114, "grupo"] == "G5"
        assert sel.loc[112, "uso"] == "fora_sentimento" and sel.loc[113, "grupo"] == "G4"
        assert sel.loc[115, "uso"] == "fora_cd02" and sel.loc[115, "motivo"] == "PRECISA_OCR"
        assert sel.loc[115, "n_unidades"] == 0 and sel.loc[116, "cancelado_hoje"] and not sel.loc[101, "cancelado_hoje"]
        # S3: marcas so com o passado
        c201, c301, c501 = unid(201, txts["comum"]), unid(301, txts["comum"]), unid(501, txts["comum"])
        assert not c201["padrao_entre_fiis"] and not c301["padrao_entre_fiis"]          # 1 ou 2 outros FIIs
        assert c501["padrao_entre_fiis"] and not c501["repetida_fii"]                    # A, B, C, D antes
        c102 = unid(102, txts["comum"])
        assert c102["padrao_entre_fiis"] and c102["repetida_fii"]                        # B, C, D (E no mesmo lote)
        a102 = unid(102, txts["aval_a2"])
        assert a102["repetida_fii"] and not a102["padrao_entre_fiis"] and not a102["nova"] and a102["narrativa"]
        n102 = unid(102, txts["novidade"])
        assert n102["nova"] and not n102["repetida_fii"]
        a101 = unid(101, txts["aval_a"])
        assert a101["nova"] and a101["pagina"] == 1 and a101["fonte_texto"] == "nativo"
        assert unid(101, txts["comum"])["pagina"] == 3 and unid(101, txts["comum"])["fonte_texto"] == "ocr"
        t101 = unid(101, txts["tabela"])
        assert t101["tabela_numero"] and not t101["narrativa"]
        assert unid(101, "Relatorio Gerencial")["titulo"]
        # v2, A2: frase curta (< 7 palavras) nao e narrativa
        c301 = unid(301, "Notas do gestor.")
        assert c301["curta"] and not c301["narrativa"] and not c301["titulo"]
        # v2, A1: rodape em 4 paginas sai da narrativa; frase em 2 paginas continua
        r128 = fr[(fr["id"] == 128) & (fr["texto"] == txts["rodape"])]
        assert len(r128) == 4 and r128["margem_pagina"].all() and not r128["narrativa"].any()
        d128 = fr[(fr["id"] == 128) & (fr["texto"] == txts["duas"])]
        assert len(d128) == 2 and not d128["margem_pagina"].any() and d128["narrativa"].all()
        assert d128["repetida_doc"].tolist() == [False, True]
        # revisao 2.1.0: cobertura. 8 paginas: rodape em 4 (50% > 40%) sai; frase em 3 (37,5%) fica
        def marcas(i, t):
            x = fr[(fr["id"] == i) & (fr["texto"] == t)]
            return len(x), bool(x["margem_pagina"].all()), bool(x["narrativa"].all())
        assert marcas(140, txts["rodape8"]) == (4, True, False), marcas(140, txts["rodape8"])
        assert marcas(140, txts["tres8"]) == (3, False, True), marcas(140, txts["tres8"])
        # 5 paginas (menos de 6): frase em 3 (60% <= 70%) fica; frase em 4 (80%) sai
        assert marcas(141, txts["tres5"]) == (3, False, True), marcas(141, txts["tres5"])
        assert marcas(141, txts["quatro5"]) == (4, True, False), marcas(141, txts["quatro5"])
        custo = res["resumo"]["custo_filtro_v2"]
        assert custo["retiradas_a1_margem_pagina"]["unidades"] >= 4 and custo["retiradas_a2_curta"]["unidades"] >= 1
        assert not unid(116, txts["aval_a"])["nova"]                                      # CC: marcas iguais
        # S2: familias de versoes
        assert sel.loc[104, "substitui_id"] == 103 and sel.loc[104, "ligacao"] == "REAPRESENTACAO_CHAVE_UNICA"
        assert sel.loc[105, "substitui_id"] == 104 and sel.loc[105, "ordem_familia"] == 3
        assert sel.loc[103, "substituido_por_id"] == 104 and sel.loc[103, "valido_ate"] == "2020-04-02T12:00:00+00:00"
        assert sel.loc[105, "ultima_versao"] and sel.loc[105, "familia_id"] == 103
        assert sel.loc[108, "substitui_id"] == 107 and sel.loc[108, "ligacao"] == "REAPRESENTACAO_SIMILARIDADE"
        assert sel.loc[109, "ligacao"] == "REAPRESENTACAO_SIMILARIDADE_BAIXA" and pd.isna(sel.loc[109, "substitui_id"])
        assert sel.loc[109, "familia_id"] == 109 and sel.loc[109, "n_candidatos"] == 2
        assert sel.loc[110, "ligacao"] == "REAPRESENTACAO_SEM_ANTERIOR"
        assert sel.loc[106, "ligacao"] == "APRESENTACAO" and sel.loc[106, "ultima_versao"]
        # revisao 1.0.1: unica candidata inativa (texto sem semelhanca: arquivo trocado)
        assert sel.loc[119, "ligacao"] == "REAPRESENTACAO_VERSAO_INATIVA" and sel.loc[119, "substitui_id"] == 117
        assert sel.loc[117, "substituido_por_id"] == 119 and sel.loc[118, "ultima_versao"]
        assert sel.loc[119, "similaridade"] < LIMIAR_SEMELHANCA
        # inativa (IC) vence a copia cancelada (CC) mais parecida
        assert sel.loc[122, "substitui_id"] == 120 and sel.loc[122, "ligacao"] == "REAPRESENTACAO_VERSAO_INATIVA"
        assert sel.loc[121, "ultima_versao"] and pd.isna(sel.loc[121, "substituido_por_id"])
        # filtro de versao - 1: duas familias inativas, so uma com a versao anterior
        assert sel.loc[126, "substitui_id"] == 124 and sel.loc[126, "ligacao"] == "REAPRESENTACAO_VERSAO_INATIVA"
        assert sel.loc[126, "n_candidatos"] == 2 and sel.loc[126, "n_candidatos_versao"] == 1
        assert sel.loc[126, "ordem_familia"] == 3 and sel.loc[123, "familia_id"] == 123
        assert sel.loc[127, "substitui_id"] == 125 and sel.loc[127, "ligacao"] == "REAPRESENTACAO_VERSAO_INATIVA"
        # sem inativa entre as candidatas, a semelhanca decide (108) e o limiar barra (109)
        assert sel.loc[108, "n_candidatos_versao"] == 2 and sel.loc[109, "n_candidatos_versao"] == 1
        # a reapresentacao 104 repete a frase do 103 (mesmo FII): marcada como repetida
        assert unid(104, fr[fr["id"] == 103]["texto"].iloc[0])["repetida_fii"]
        # contagens por documento coerentes com as unidades
        for i, g in fr.groupby("id"):
            assert sel.loc[i, "n_unidades"] == len(g) and sel.loc[i, "n_novas"] == int(g["nova"].sum())
        # auditoria: tamanhos, cegueira e embaralhamento
        lin, ch = res["linhas"], res["chave"]
        cont = Counter(c["amostra"] for c in ch)
        pops = res["resumo"]["auditoria"]["populacoes"]
        assert cont == Counter({k: min(n, pops[k]) for k, n in todas.items()}), cont
        assert "amostra" not in lin[0] and all(l["rotulo"] == "" for l in lin)
        assert [l["pergunta"] for l in lin] == sorted(l["pergunta"] for l in lin)
        v9 = [l for l in lin if l["pergunta"] == "C"]
        assert all(l["texto"] and l["texto_anterior"] for l in v9)
        assert all(l["metadados"] and "Versao anterior" in l["metadados"] for l in v9)
        assert not any(w in l["metadados"] for l in v9 for w in ("Inativo", "Cancelado", "Ativo", "IC", "CC"))
        assert all(l["metadados"] == "" for l in lin if l["pergunta"] != "C")
        v8 = [l for l in lin if l["pergunta"] == "B"]
        assert all("contexto_antes" in l for l in v8)
        # v2: a amostra padrao so tem a rodada 2 da V8 (pergunta B), com a semente nova
        padrao = processar(raiz, CD03_PADRAO, CD04_PADRAO, CD04_V5_PADRAO)
        assert {c["amostra"] for c in padrao["chave"]} == {"V8"} and {l["pergunta"] for l in padrao["linhas"]} == {"B"}
        assert padrao["resumo"]["auditoria"]["semente"] == 20261114
        # reprodutibilidade
        res2 = processar(raiz, CD03_PADRAO, CD04_PADRAO, CD04_V5_PADRAO, n_auditoria=todas)
        assert res2["linhas"] == lin and res2["fr"].equals(res["fr"])
        # v2: trava da A2 (perda acima do limite volta para o usuario antes do --write)
        ns.write = True
        limite_orig = globals()["LIMITE_PERDA_A2"]
        globals()["LIMITE_PERDA_A2"] = -1.0
        try:
            assert executar_selecao(ns) == 2 and not (raiz / SAIDA_PADRAO).exists()
        finally:
            globals()["LIMITE_PERDA_A2"] = limite_orig
        # publicacao, sem sobrescrita, entradas intactas
        assert executar_selecao(ns) == 0
        pub = raiz / SAIDA_PADRAO
        man = json.loads((pub / "cd05_manifesto.json").read_text(encoding="utf-8"))
        assert man["aceitou_perda_a2_acima_do_limite"] is False and man["revisao_script"] == REVISAO_SCRIPT
        assert man["versao_metodologica"] == VERSAO and set(man["outputs_sha256"]) == {
            "cd05_documentos_selecao.parquet", "cd05_frases.parquet", "cd05_resumo_grupos.csv", "cd05_auditoria.csv",
            "cd05_auditoria_chave.csv", "cd05_auditoria_instrucoes.txt"}
        assert executar_selecao(ns) == 2
        depois = {p.name: sha256_arquivo(p) for p in sorted((reg / "cd03_v1").rglob("*")) if p.is_file()}
        depois.update({p.name: sha256_arquivo(p) for p in sorted((reg / "cd04_v2").rglob("*")) if p.is_file()})
        assert all(antes[k] == v for k, v in depois.items())
        fr_pub = pd.read_parquet(pub / "cd05_frases.parquet")
        assert len(fr_pub) == len(fr) and str(fr_pub["chave"].dtype) == "int64"
        sel_pub = pd.read_parquet(pub / "cd05_documentos_selecao.parquet")
        assert str(sel_pub["substitui_id"].dtype) == "Int64"
        # avaliacao: aprovado, reprovado, adulterado, separador ';' em cp1252
        with (pub / "cd05_auditoria.csv").open(encoding="utf-8-sig", newline="") as f:
            publ = list(csv.DictReader(f))
        with (pub / "cd05_auditoria_chave.csv").open(encoding="utf-8-sig", newline="") as f:
            chv = list(csv.DictReader(f))
        rot = tmp / "rotulada.csv"
        rot.write_bytes(csv_bytes(_rotular(publ, chv), CAMPOS_AUDITORIA))
        nsa = argparse.Namespace(root=raiz, auditoria=str(rot), output_dir=None, output_avaliacao=None, write=False)
        assert executar_avaliacao(nsa) == 0 and not (raiz / SAIDA_AVALIACAO).exists()
        r_pub = avaliar_v6_v9(conferir_rotulada(ler_csv_rotulado(rot), publ, chv))
        assert set(r_pub) == {"v8"} and r_pub["v8"]["aprovado"]
        # V6, V7 e V9 com a amostra completa (todas as amostras), em memoria
        publ_pub, chv_pub = publ, chv
        publ = list(csv.DictReader(io.StringIO(csv_bytes(lin, CAMPOS_AUDITORIA).decode("utf-8-sig"))))
        chv = list(csv.DictReader(io.StringIO(csv_bytes(ch, CAMPOS_CHAVE).decode("utf-8-sig"))))
        r_ok = avaliar_v6_v9(conferir_rotulada(_rotular(publ, chv), publ, chv))
        assert r_ok["v6"]["aprovado"] and r_ok["v8"]["aprovado"] and r_ok["v9"]["aprovado"]
        assert r_ok["v7"]["prop"] == 1.0 and r_ok["v7"]["criterio"] == "descritivo"
        r_mal = avaliar_v6_v9(conferir_rotulada(_rotular(publ, chv, {"V6", "V8", "V9"}), publ, chv))
        assert r_mal["v6"]["aprovado"] is False and r_mal["v8"]["aprovado"] is False and r_mal["v9"]["aprovado"] is False
        trocado = [dict(l, rotulo="ARQUIVO_TROCADO") if l["pergunta"] == "C" else l for l in _rotular(publ, chv)]
        r_tr = avaliar_v6_v9(conferir_rotulada(trocado, publ, chv))
        assert r_tr["v9"]["aprovado"] and r_tr["v9"]["prop"] == 1.0
        adult = [dict(l) for l in _rotular(publ, chv)]
        adult[0]["id"] = "999999"
        try:
            conferir_rotulada(adult, publ, chv)
            raise AssertionError("planilha adulterada aceita")
        except ValueError:
            pass
        invalida = _rotular(publ, chv)
        invalida[0]["rotulo"] = "TALVEZ"
        try:
            avaliar_v6_v9(conferir_rotulada(invalida, publ, chv))
            raise AssertionError("rotulo invalido aceito")
        except ValueError:
            pass
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=CAMPOS_AUDITORIA, delimiter=";")
        w.writeheader()
        w.writerows(_rotular(publ, chv))
        rot2 = tmp / "rotulada_excel.csv"
        rot2.write_bytes(buf.getvalue().encode("cp1252", errors="replace"))
        assert avaliar_v6_v9(conferir_rotulada(ler_csv_rotulado(rot2), publ, chv))["v8"]["aprovado"]
        nsa.write = True
        assert executar_avaliacao(nsa) == 0 and (raiz / SAIDA_AVALIACAO / "cd05_avaliacao_v6_v9.json").is_file()
        man_av = json.loads((raiz / SAIDA_AVALIACAO / "cd05_avaliacao_manifesto.json").read_text(encoding="utf-8"))
        assert set(man_av["resultado"]) == {"v8"} and set(man_av["herdados_da_v1"]) == {"v6", "v7", "v9"}
        assert AVALIACAO_V1 in man_av["inputs_sha256"]
        assert executar_avaliacao(nsa) == 2
        # gates de entrada: V5 nao aprovado e categoria sem grupo
        v5p = reg / "cd04_v2_auditoria_v5/cd04_avaliacao_v5.json"
        v5p.write_bytes(json_bytes({"v5": {"aprovado": False}}))
        try:
            ler_entradas(raiz, CD03_PADRAO, CD04_PADRAO, CD04_V5_PADRAO)
            raise AssertionError("V5 reprovado aceito")
        except ValueError:
            pass
        v5p.write_bytes(json_bytes({"v5": {"aprovado": True}}))
        dp = reg / "cd04_v2/cd04_documentos.parquet"
        d = pd.read_parquet(dp)
        d.loc[d["id"] == 113, "tipo"] = "Tipo Novo"
        d.to_parquet(dp, index=False)
        try:
            processar(raiz, CD03_PADRAO, CD04_PADRAO, CD04_V5_PADRAO)
            raise AssertionError("categoria/tipo sem grupo aceito")
        except ValueError as e:
            assert "Tipo Novo" in str(e)
        # projeto real (somente leitura), quando houver cd04_v2
        real = ""
        if all((raiz_projeto / x).is_file() for x in (f"{CD04_PADRAO}/cd04_manifesto.json",
                                                       f"{CD03_PADRAO}/cd03_inventario_fnet.parquet",
                                                       f"{CD04_V5_PADRAO}/cd04_avaliacao_v5.json")):
            r = processar(raiz_projeto, CD03_PADRAO, CD04_PADRAO, CD04_V5_PADRAO, limite=200)
            real = f"; projeto: {r['resumo']['documentos']} docs (limite 200), {r['resumo']['unidades']} unidades"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"CD05-TESTE: APROVADO ({VERSAO}, revisao {REVISAO_SCRIPT}; segmentacao, grupos, versoes, marcas so "
          f"com o passado, auditoria cega, avaliacao V6-V9, publicacao sem sobrescrita{real})")


# ----------------------------------------------------------------- CLI

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--estagio", choices=["selecionar", "avaliar"], default="selecionar")
    ap.add_argument("--cd03", default=CD03_PADRAO, help="publicacao do CD03 (inventario)")
    ap.add_argument("--cd04", default=CD04_PADRAO, help="publicacao cd04_v2")
    ap.add_argument("--cd04-auditoria", default=CD04_V5_PADRAO, help="publicacao com a avaliacao V5 do CD04")
    ap.add_argument("--write", action="store_true", help="publica em pasta nova (nunca sobrescreve)")
    ap.add_argument("--limite", type=int, default=None, help="previa: N primeiros documentos por data de entrega")
    ap.add_argument("--output-dir", default=None, help=f"selecionar: padrao {SAIDA_PADRAO}; avaliar: publicacao "
                                                       f"com a planilha (padrao {SAIDA_PADRAO})")
    ap.add_argument("--auditoria", default=None, help="avaliar: CSV de auditoria rotulado")
    ap.add_argument("--output-avaliacao", default=None, help=f"avaliar: padrao {SAIDA_AVALIACAO}")
    ap.add_argument("--aceitar-perda-a2", action="store_true",
                    help="publica mesmo com perda da regra A2 acima do limite (so depois de decisao registrada)")
    ap.add_argument("--self-test", action="store_true", help="testes offline em pasta temporaria")
    a = ap.parse_args()
    if a.self_test:
        _self_test(a.root.resolve())
        return 0
    return executar_avaliacao(a) if a.estagio == "avaliar" else executar_selecao(a)


if __name__ == "__main__":
    sys.exit(main())
