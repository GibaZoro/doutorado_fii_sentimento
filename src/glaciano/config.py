# -*- coding: utf-8 -*-
"""
config.py — Leitor do config/config.yaml.

Não usa PyYAML de propósito: os scripts 00–02 rodam sem venv, só com stdlib, e a
coleta não pode depender de instalação. O parser cobre exatamente o subconjunto
de YAML usado no config.yaml do projeto:

  - mapeamentos aninhados por indentação
  - escalares: texto, inteiro, real, booleano, null/~
  - texto entre aspas simples ou duplas
  - listas inline  [a, b, c]
  - listas em bloco  - item
  - escalares dobrados  >-  (linhas seguintes, mais indentadas, unidas por espaço)
  - comentários com #  e linhas em branco

Qualquer construção fora disso levanta erro com o número da linha. Um parser que
adivinha é pior que parser nenhum: ele erra em silêncio no meio de um pipeline.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


class ErroConfig(Exception):
    pass


def _escalar(bruto: str, linha_num: int) -> Any:
    t = bruto.strip()
    if t == "" or t in ("null", "~"):
        return None
    if len(t) >= 2 and t[0] == t[-1] and t[0] in ("'", '"'):
        return t[1:-1]
    if t.lower() in ("true", "yes"):
        return True
    if t.lower() in ("false", "no"):
        return False
    if t.startswith("[") and t.endswith("]"):
        interno = t[1:-1].strip()
        if not interno:
            return []
        return [_escalar(x, linha_num) for x in interno.split(",")]
    try:
        return int(t)
    except ValueError:
        pass
    try:
        return float(t)
    except ValueError:
        pass
    return t


def _limpar(linha: str) -> str:
    """Remove comentário à direita, respeitando # dentro de aspas."""
    fora, aspas = [], ""
    for ch in linha:
        if aspas:
            if ch == aspas:
                aspas = ""
        elif ch in ("'", '"'):
            aspas = ch
        elif ch == "#":
            break
        fora.append(ch)
    return "".join(fora).rstrip()


def _indent(linha: str) -> int:
    return len(linha) - len(linha.lstrip(" "))


def carregar(caminho: Path) -> Dict[str, Any]:
    """Lê o YAML e devolve dicionário aninhado."""
    if not Path(caminho).exists():
        raise ErroConfig("config não encontrado: {}".format(caminho))

    cruas = Path(caminho).read_text(encoding="utf-8").split("\n")

    # (indentação, conteúdo, número da linha) apenas das linhas úteis
    linhas: List[Tuple[int, str, int]] = []
    for i, bruta in enumerate(cruas, 1):
        limpa = _limpar(bruta)
        if limpa.strip():
            linhas.append((_indent(limpa), limpa.strip(), i))

    raiz: Dict[str, Any] = {}
    _bloco(linhas, 0, len(linhas), raiz, cruas)
    return raiz


def _bloco(linhas, ini: int, fim: int, destino: Dict[str, Any], cruas) -> None:
    i = ini
    if i >= fim:
        return
    nivel = linhas[i][0]

    while i < fim:
        ind, texto, num = linhas[i]
        if ind < nivel:
            return
        if ind > nivel:
            raise ErroConfig("indentação inesperada na linha {}: {}".format(num, texto))

        if texto.startswith("- "):
            raise ErroConfig("lista em bloco sem chave na linha {}".format(num))

        if ":" not in texto:
            raise ErroConfig("linha {} não é 'chave: valor': {}".format(num, texto))

        chave, _, resto = texto.partition(":")
        chave, resto = chave.strip(), resto.strip()

        # Chave repetida no mesmo nivel: o dicionario aceitaria calado e o ultimo
        # venceria. Foi assim que um bloco `proventos:` congelado ficou anulado
        # por outro `proventos:` mais abaixo com valor null. Erro alto, sempre.
        if chave in destino:
            raise ErroConfig(
                "chave '{}' duplicada no mesmo nivel, linha {}. A segunda "
                "ocorrencia anularia a primeira em silencio.".format(chave, num))

        # descobre até onde vai o conteúdo aninhado desta chave
        j = i + 1
        while j < fim and linhas[j][0] > nivel:
            j += 1

        if resto in (">-", ">", "|", "|-"):
            # escalar dobrado: junta as linhas mais indentadas com espaço
            partes = [linhas[k][1] for k in range(i + 1, j)]
            destino[chave] = " ".join(partes)
        elif resto == "":
            if j > i + 1 and linhas[i + 1][1].startswith("- "):
                destino[chave] = _lista(linhas, i + 1, j)
            elif j > i + 1:
                sub: Dict[str, Any] = {}
                _bloco(linhas, i + 1, j, sub, cruas)
                destino[chave] = sub
            else:
                destino[chave] = None
        else:
            destino[chave] = _escalar(resto, num)

        i = j


def _lista(linhas, ini: int, fim: int) -> List[Any]:
    """
    Lista em bloco, de escalares OU de mapeamentos.

    O mapeamento foi acrescentado em 2026-09-03 para `macro.series`, onde cada
    item precisa declarar fonte, identificador, frequência, regra de agregação e
    defasagem de divulgação. Sem ele, a alternativa seria achatar a estrutura em
    chaves paralelas por série, que é o tipo de contorno que faz a configuração
    parar de descrever o que ela configura.

    O item começa em `- `; as linhas seguintes MAIS INDENTADAS que o traço
    pertencem a ele. Continuação com aninhamento próprio levanta erro em vez de
    ser adivinhada — vale a regra do módulo: parser que adivinha é pior que
    parser nenhum.
    """
    itens: List[Any] = []
    marcas = [k for k in range(ini, fim) if linhas[k][1].startswith("- ")]
    if not marcas:
        raise ErroConfig("lista sem item na linha {}".format(linhas[ini][2]))
    if marcas[0] != ini:
        raise ErroConfig(
            "item de lista malformado na linha {}".format(linhas[ini][2]))
    indent_traco = linhas[ini][0]
    for pos, k in enumerate(marcas):
        prox = marcas[pos + 1] if pos + 1 < len(marcas) else fim
        cabeca = linhas[k][1][2:].strip()
        corpo = list(range(k + 1, prox))
        for c in corpo:
            if linhas[c][0] <= indent_traco:
                raise ErroConfig(
                    "continuação de item de lista mal indentada na linha {}"
                    .format(linhas[c][2]))

        if ":" not in cabeca:
            if corpo:
                raise ErroConfig(
                    "item escalar com continuação na linha {}".format(linhas[k][2]))
            itens.append(_escalar(cabeca, linhas[k][2]))
            continue

        item: Dict[str, Any] = {}
        for texto, num in [(cabeca, linhas[k][2])] + \
                          [(linhas[c][1], linhas[c][2]) for c in corpo]:
            if ":" not in texto:
                raise ErroConfig(
                    "linha {} não é 'chave: valor' dentro do item: {}".format(num, texto))
            ck, _, cv = texto.partition(":")
            ck, cv = ck.strip(), cv.strip()
            if ck in item:
                raise ErroConfig(
                    "chave '{}' duplicada no item de lista, linha {}".format(ck, num))
            if cv == "":
                raise ErroConfig(
                    "aninhamento dentro de item de lista não é suportado, linha "
                    "{}: {}".format(num, texto))
            item[ck] = _escalar(cv, num)
        itens.append(item)
    return itens


def obter(cfg: Dict[str, Any], caminho: str, padrao: Any = None) -> Any:
    """Acesso por caminho pontilhado: obter(cfg, 'periodo.inicio')."""
    no: Any = cfg
    for parte in caminho.split("."):
        if not isinstance(no, dict) or parte not in no:
            return padrao
        no = no[parte]
    return no


def exigir(cfg: Dict[str, Any], caminho: str) -> Any:
    """Como obter(), mas falha alto quando o valor está ausente ou nulo."""
    valor = obter(cfg, caminho, None)
    if valor is None:
        raise ErroConfig(
            "config.yaml não define '{}'. Decisão pendente — ver "
            "congelamento.pendentes.".format(caminho))
    return valor
