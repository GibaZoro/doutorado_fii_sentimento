#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
02_achatar_validar_dados_brutos.py — Mestrado Glaciano

Achata os JSONs brutos da OkaneBox em CSVs tabulares com nomes de coluna
mnemônicos (<=5 caracteres) e gera o dicionário de variáveis em Markdown.

O que este script FAZ:
  - percorre data/raw/okanebox/<TICKER>/01_{cotacoes,demonstrativos,proventos}.json
  - extrai as duas listas aninhadas de demonstrativos (`ativos` e `imoveis`)
  - renomeia cada campo para o código de src/glaciano/dicionario.py
  - grava 5 CSVs, um por bloco, preservando a granularidade nativa
  - grava DICIONARIO_VARIAVEIS.md com cobertura real medida nos dados

O que este script NÃO FAZ, por decisão:
  - não agrega para frequência semanal (script 03)
  - não imputa, winsoriza nem trata outlier (script 10)
  - não descarta linha nem coluna por qualidade (script 02 de validação)
  - não deduplica por Versao — apenas reporta a incidência

Os blocos têm granularidades diferentes e por isso não cabem em um único CSV:
cotações é diária, proventos é por evento, demonstrativos é por data de
referência, e ativos/imóveis têm N linhas por fundo × data. Unir tudo exigiria
agregar, e agregar aqui esconderia a matéria-prima que os scripts seguintes
precisam auditar. A junção acontece no script 03, pelas chaves FII e DTREF.

Somente stdlib.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from glaciano import config as cfgmod  # noqa: E402
from glaciano import dicionario as dic  # noqa: E402


# ------------------------------------------------------------ normalização

def normalizar(valor: Any, tipo: str) -> str:
    """
    Converte o valor bruto em texto para o CSV, sem alterar o dado.

    Regras mínimas e reversíveis:
      - None vira campo vazio (distinto de zero)
      - data ISO com hora zerada perde a hora, que é sempre 00:00:00
      - identificador numérico vira texto sem notação científica nem `.0`
    """
    if valor is None:
        return ""

    if tipo == "data":
        texto = str(valor)
        # A API devolve sempre 'AAAA-MM-DDT00:00:00'; a hora não carrega informação.
        if len(texto) >= 10 and texto[4] == "-" and "T" in texto:
            return texto[:10]
        return texto

    if isinstance(valor, float):
        # CNPJ e afins chegam como float e viram '7.26e+13' se não tratados.
        if valor.is_integer() and abs(valor) >= 1e10:
            return str(int(valor))
        return repr(valor)

    if isinstance(valor, bool):
        return "1" if valor else "0"

    return str(valor)


def linha_csv(registro: Dict[str, Any], campos: Dict[str, Tuple[str, str, str, str]],
              chaves: Dict[str, str]) -> Dict[str, str]:
    """Monta uma linha do CSV traduzindo campo original -> código mnemônico."""
    saida: Dict[str, str] = dict(chaves)
    for codigo, (original, tipo, _u, _d) in campos.items():
        saida[codigo] = normalizar(registro.get(original), tipo)
    return saida


# ------------------------------------------------------------ leitura

def ler_json(caminho: Path) -> Any:
    if not caminho.exists():
        return None
    try:
        with open(caminho, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print("  AVISO: falha lendo {}: {}".format(caminho, e))
        return None


def iterar_fundos(raiz_raw: Path) -> Iterator[Path]:
    for d in sorted(p for p in raiz_raw.iterdir() if p.is_dir()):
        yield d


# ------------------------------------------------------------ tipos

_NUMERICOS = {"real", "monetario", "percentual", "inteiro"}


def _tipo_ok(valor: str, tipo: str) -> bool:
    """O valor não vazio é compatível com o tipo declarado no dicionário?"""
    if tipo in _NUMERICOS:
        try:
            float(valor)
            return True
        except ValueError:
            return False
    if tipo == "data":
        return len(valor) == 10 and valor[4] == "-" and valor[7] == "-"
    return True   # texto aceita qualquer coisa


# ------------------------------------------------------------ extração

def extrair(raiz_raw: Path, destino: Path, verbose: bool,
            janela: Tuple[str, str]) -> Dict[str, Any]:
    """Percorre os fundos uma única vez, escrevendo os 5 CSVs em streaming."""
    destino.mkdir(parents=True, exist_ok=True)

    handles: Dict[str, Any] = {}
    escritores: Dict[str, csv.DictWriter] = {}
    for bloco, campos in dic.CAMPOS.items():
        colunas = list(dic.CHAVES.keys()) + list(campos.keys())
        # Cotações e proventos não têm data de referência de demonstrativo.
        if bloco in ("cotacoes", "proventos"):
            colunas = ["FII"] + list(campos.keys())
        f = open(destino / ("02_" + bloco + ".csv"), "w", encoding="utf-8", newline="")
        w = csv.DictWriter(f, fieldnames=colunas, extrasaction="ignore")
        w.writeheader()
        handles[bloco] = f
        escritores[bloco] = w

    contagem: Counter = Counter()
    preenchidos: Counter = Counter()
    invalidos: Counter = Counter()          # valor que não casa com o tipo declarado
    fundos_por_bloco: Dict[str, set] = {b: set() for b in dic.CAMPOS}
    datas: Dict[str, Dict[str, Any]] = {
        b: {"min": "", "max": "", "fora_janela": 0, "malformadas": 0} for b in dic.CAMPOS}
    chaves_vistas: Dict[str, set] = {"cotacoes": set(), "demonstrativos": set()}
    dup_chave: Counter = Counter()
    chave_vazia: Counter = Counter()
    duplicatas_versao: List[Dict[str, Any]] = []
    blocos_por_fundo: Dict[str, Dict[str, int]] = {}
    n_fundos = 0

    def _auditar(bloco: str, linha: Dict[str, str]) -> None:
        """Acumula preenchimento, aderência de tipo e amplitude de datas."""
        campos = dic.CAMPOS[bloco]
        for k, v in linha.items():
            if v != "":
                preenchidos[(bloco, k)] += 1
            info = campos.get(k)
            if info is None or v == "":
                continue
            tipo = info[1]
            if not _tipo_ok(v, tipo):
                invalidos[(bloco, k)] += 1
            if tipo == "data":
                d = datas[bloco]
                if len(v) != 10 or v[4] != "-":
                    d["malformadas"] += 1
                    continue
                if not d["min"] or v < d["min"]:
                    d["min"] = v
                if not d["max"] or v > d["max"]:
                    d["max"] = v
                if v < janela[0] or v > janela[1]:
                    d["fora_janela"] += 1

    for pasta in iterar_fundos(raiz_raw):
        ticker = pasta.name
        n_fundos += 1
        blocos_por_fundo[ticker] = {b: 0 for b in dic.CAMPOS}

        # ---- cotações
        for reg in (ler_json(pasta / "01_cotacoes.json") or []):
            if not isinstance(reg, dict):
                continue
            linha = linha_csv(reg, dic.CAMPOS["cotacoes"], {"FII": ticker})
            escritores["cotacoes"].writerow(linha)
            contagem["cotacoes"] += 1
            fundos_por_bloco["cotacoes"].add(ticker)
            blocos_por_fundo[ticker]["cotacoes"] += 1
            _auditar("cotacoes", linha)
            # (FII, data do pregão) tem de ser única
            ch = (ticker, linha.get("CDATA", ""))
            if not ch[1]:
                chave_vazia["cotacoes"] += 1
            elif ch in chaves_vistas["cotacoes"]:
                dup_chave["cotacoes"] += 1
            else:
                chaves_vistas["cotacoes"].add(ch)

        # ---- proventos
        for reg in (ler_json(pasta / "01_proventos.json") or []):
            if not isinstance(reg, dict):
                continue
            linha = linha_csv(reg, dic.CAMPOS["proventos"], {"FII": ticker})
            escritores["proventos"].writerow(linha)
            contagem["proventos"] += 1
            fundos_por_bloco["proventos"].add(ticker)
            blocos_por_fundo[ticker]["proventos"] += 1
            _auditar("proventos", linha)
            # Proventos não têm chave única: o mesmo fundo pode ter mais de um
            # evento na mesma data com tipos distintos. Só a data vazia é erro.
            if not linha.get("PDCOM"):
                chave_vazia["proventos"] += 1

        # ---- demonstrativos + listas aninhadas
        dem = ler_json(pasta / "01_demonstrativos.json")
        if isinstance(dem, dict):
            for data_ref, info in dem.items():
                if not isinstance(info, dict):
                    continue
                chaves_key = normalizar(data_ref, "data")
                chaves = {"FII": ticker, "DTREF": chaves_key}

                linha = linha_csv(info, dic.CAMPOS["demonstrativos"], chaves)
                escritores["demonstrativos"].writerow(linha)
                contagem["demonstrativos"] += 1
                fundos_por_bloco["demonstrativos"].add(ticker)
                blocos_por_fundo[ticker]["demonstrativos"] += 1
                _auditar("demonstrativos", linha)
                ch = (ticker, chaves_key)
                if not chaves_key:
                    chave_vazia["demonstrativos"] += 1
                elif ch in chaves_vistas["demonstrativos"]:
                    dup_chave["demonstrativos"] += 1
                else:
                    chaves_vistas["demonstrativos"].add(ch)

                for nome_lista, bloco in (("ativos", "ativos"), ("imoveis", "imoveis")):
                    itens = info.get(nome_lista) or []
                    if not isinstance(itens, list):
                        continue
                    vistos_versao: Counter = Counter()
                    for item in itens:
                        if not isinstance(item, dict):
                            continue
                        sub = linha_csv(item, dic.CAMPOS[bloco], chaves)
                        escritores[bloco].writerow(sub)
                        contagem[bloco] += 1
                        fundos_por_bloco[bloco].add(ticker)
                        blocos_por_fundo[ticker][bloco] += 1
                        _auditar(bloco, sub)
                        vistos_versao[item.get("Versao")] += 1
                    # Mais de uma Versao na mesma data = informe retificado. Não é
                    # erro; é decisão do script 03 manter a maior. Aqui só registra.
                    if len(vistos_versao) > 1:
                        duplicatas_versao.append({
                            "bloco": bloco, "FII": ticker, "DTREF": chaves_key,
                            "n_versoes": len(vistos_versao),
                            "versoes": "|".join(str(v) for v in sorted(
                                vistos_versao, key=lambda x: (x is None, x))),
                            "n_itens": sum(vistos_versao.values()),
                        })

        if verbose and n_fundos % 50 == 0:
            print("  {} fundos processados...".format(n_fundos))

    for f in handles.values():
        f.close()

    return {
        "n_fundos": n_fundos,
        "linhas": dict(contagem),
        "preenchidos": preenchidos,
        "invalidos": invalidos,
        "fundos_por_bloco": {b: len(s) for b, s in fundos_por_bloco.items()},
        "datas": datas,
        "dup_chave": dict(dup_chave),
        "chave_vazia": dict(chave_vazia),
        "duplicatas_versao": duplicatas_versao,
        "versoes_multiplas": len(duplicatas_versao),
        "blocos_por_fundo": blocos_por_fundo,
        "janela": janela,
    }


# ------------------------------------------------------------ validação

def gravar_validacao_blocos(stats, destino: Path) -> Path:
    """Cobertura e aderência de tipo, variável a variável."""
    caminho = destino / "02_validacao_blocos.csv"
    campos = ["bloco", "variavel", "campo_origem", "tipo", "unidade",
              "n_linhas", "n_preenchidos", "preenchimento_pct",
              "n_tipo_invalido", "tipo_invalido_pct", "status"]
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        for bloco, defs in dic.CAMPOS.items():
            n = stats["linhas"].get(bloco, 0)
            for cod, (orig, tipo, unid, _d) in defs.items():
                ok = stats["preenchidos"].get((bloco, cod), 0)
                inval = stats["invalidos"].get((bloco, cod), 0)
                pct = (100.0 * ok / n) if n else 0.0
                # Vazio total e tipo quebrado são coisas diferentes: a primeira é
                # candidata a descarte, a segunda é defeito que exige investigação.
                if inval:
                    status = "tipo_invalido"
                elif ok == 0:
                    status = "vazio_total"
                elif pct < 5.0:
                    status = "cobertura_muito_baixa"
                else:
                    status = "ok"
                w.writerow({
                    "bloco": bloco, "variavel": cod, "campo_origem": orig,
                    "tipo": tipo, "unidade": unid or "", "n_linhas": n,
                    "n_preenchidos": ok, "preenchimento_pct": round(pct, 4),
                    "n_tipo_invalido": inval,
                    "tipo_invalido_pct": round(100.0 * inval / n, 4) if n else 0.0,
                    "status": status})
    return caminho


def gravar_validacao_chaves(stats, destino: Path) -> Path:
    """Controles estruturais por bloco. status=FALHA exige ação antes do 03."""
    caminho = destino / "02_validacao_chaves.csv"
    ini, fim = stats["janela"]
    linhas: List[Dict[str, Any]] = []

    def add(bloco, checagem, n, esperado_zero=True, obs=""):
        linhas.append({
            "bloco": bloco, "checagem": checagem, "n_violacoes": n,
            "status": ("OK" if n == 0 else "FALHA") if esperado_zero else "INFO",
            "observacao": obs})

    for bloco in dic.CAMPOS:
        d = stats["datas"][bloco]
        add(bloco, "data_malformada", d["malformadas"])
        add(bloco, "chave_temporal_vazia", stats["chave_vazia"].get(bloco, 0))
        add(bloco, "data_fora_da_janela", d["fora_janela"], esperado_zero=False,
            obs="janela analitica {} a {}; a camada bruta nao recorta".format(ini, fim))
        add(bloco, "amplitude_temporal", 0, esperado_zero=False,
            obs="{} a {}".format(d["min"] or "-", d["max"] or "-"))

    add("cotacoes", "duplicata_FII_x_data_pregao", stats["dup_chave"].get("cotacoes", 0))
    add("demonstrativos", "duplicata_FII_x_DTREF",
        stats["dup_chave"].get("demonstrativos", 0))
    add("ativos", "multiplas_versoes_por_DTREF",
        sum(1 for x in stats["duplicatas_versao"] if x["bloco"] == "ativos"),
        esperado_zero=False, obs="informe retificado; deduplicacao e do script 03")
    add("imoveis", "multiplas_versoes_por_DTREF",
        sum(1 for x in stats["duplicatas_versao"] if x["bloco"] == "imoveis"),
        esperado_zero=False, obs="informe retificado; deduplicacao e do script 03")

    with open(caminho, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["bloco", "checagem", "n_violacoes",
                                          "status", "observacao"])
        w.writeheader()
        for x in linhas:
            w.writerow(x)
    return caminho, linhas


def gravar_duplicatas_versao(stats, destino: Path) -> Path:
    caminho = destino / "02_duplicatas_versao.csv"
    campos = ["bloco", "FII", "DTREF", "n_versoes", "versoes", "n_itens"]
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        for x in sorted(stats["duplicatas_versao"],
                        key=lambda r: (r["bloco"], r["FII"], r["DTREF"])):
            w.writerow(x)
    return caminho


def gravar_exclusoes_fundos(stats, destino: Path) -> Path:
    """
    Livro de exclusões do estágio 02 — entrada obrigatória do 17a_RM.

    O script 02 NÃO exclui ninguém: ele classifica e registra. A exclusão de fato
    acontece no 05 (universo operacional). Mas a regra e o motivo precisam ser
    gravados no momento em que o fato é observado; reconstruir depois transforma
    a diferença entre dois totais em mistério.
    """
    caminho = destino / "02_exclusoes_fundos.csv"
    campos = ["FII", "stage", "included", "exclusion_rule", "exclusion_reason",
              "n_cotacoes", "n_demonstrativos", "n_proventos", "n_ativos", "n_imoveis"]
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        for fii in sorted(stats["blocos_por_fundo"]):
            b = stats["blocos_por_fundo"][fii]
            tem_algum = any(b[x] > 0 for x in dic.CAMPOS)
            if not tem_algum:
                incl, regra = 0, "sem_dado_em_nenhum_bloco"
                motivo = "API respondeu 200 com colecao vazia nos tres endpoints"
            elif b["cotacoes"] == 0:
                incl, regra = 1, "sem_serie_de_precos"
                motivo = ("fundo sem historico de negociacao; nao sustenta retorno "
                          "nem liquidez - decisao final no script 05")
            elif b["demonstrativos"] == 0:
                incl, regra = 1, "sem_demonstrativos"
                motivo = "sem bloco patrimonial; P/VP e patrimonio ficam indisponiveis"
            else:
                incl, regra, motivo = 1, "", ""
            w.writerow({
                "FII": fii, "stage": "02_achatar_validar", "included": incl,
                "exclusion_rule": regra, "exclusion_reason": motivo,
                "n_cotacoes": b["cotacoes"], "n_demonstrativos": b["demonstrativos"],
                "n_proventos": b["proventos"], "n_ativos": b["ativos"],
                "n_imoveis": b["imoveis"]})
    return caminho


def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for pedaco in iter(lambda: f.read(1 << 20), b""):
            h.update(pedaco)
    return h.hexdigest()


# ------------------------------------------------------------ dicionário .md

def gerar_markdown(stats: Dict[str, Any], destino_csv: Path, caminho_md: Path,
                   run_id: str) -> None:
    """Gera o dicionário. Cobertura é medida nos dados, não declarada à mão."""
    linhas: List[str] = []
    A = linhas.append

    total = dic.total_variaveis()
    A("# Dicionário de variáveis — dados brutos de FIIs (OkaneBox)")
    A("")
    A("Projeto Glaciano · mestrado · gerado por `scripts/02_achatar_validar_dados_brutos.py`  ")
    A("Execução: `{}` · {} variáveis em {} blocos · {} fundos".format(
        run_id, total, len(dic.CAMPOS), stats["n_fundos"]))
    A("")
    A("> Arquivo **gerado automaticamente** a partir de `src/glaciano/dicionario.py`.")
    A("> Não editar à mão: alterações são sobrescritas. Para mudar um código ou uma")
    A("> descrição, edite o módulo e reexecute o script.")
    A("")

    A("## Convenção dos códigos")
    A("")
    A("Todo código é alfanumérico maiúsculo com **no máximo 5 caracteres**, no formato")
    A("`<letra do bloco><mnemônico>`:")
    A("")
    A("| Letra | Bloco | Granularidade | Arquivo |")
    A("|---|---|---|---|")
    for bloco, meta in dic.BLOCOS.items():
        A("| `{}` | {} | {} | `{}.csv` |".format(
            meta["letra"], meta["titulo"], meta["granularidade"], bloco))
    A("")
    A("A letra de origem permite identificar a procedência de qualquer coluna sem")
    A("consultar tabela, e evita colisão quando os blocos forem unidos no painel do")
    A("script 03 — `AVALO` (valor de ativo em carteira) e `PVALO` (valor do provento)")
    A("vêm ambos de um campo chamado `Valor`/`VALOR` na origem.")
    A("")

    A("## Chaves de junção")
    A("")
    A("Presentes em mais de um bloco; são elas que permitem o join.")
    A("")
    A("| Código | Campo de origem | Tipo | Descrição |")
    A("|---|---|---|---|")
    for codigo, (orig, tipo, _u, desc) in dic.CHAVES.items():
        A("| `{}` | `{}` | {} | {} |".format(codigo, orig, tipo, desc))
    A("")
    A("`DTREF` existe apenas em `demonstrativos`, `ativos` e `imoveis`. Em `cotacoes`")
    A("a marca temporal é `CDATA` (data do pregão) e em `proventos` há três datas")
    A("distintas — `PDAPR`, `PDCOM` e `PDPAG` — que não são intercambiáveis.")
    A("")

    for bloco, campos in dic.CAMPOS.items():
        meta = dic.BLOCOS[bloco]
        n_linhas = stats["linhas"].get(bloco, 0)
        n_fundos_bloco = stats["fundos_por_bloco"].get(bloco, 0)

        A("## Bloco `{}` — {} ({})".format(meta["letra"], meta["titulo"], bloco))
        A("")
        A("- **Arquivo:** `data/interim/csv/{}.csv`".format(bloco))
        A("- **Origem:** `{}`".format(meta["origem"]))
        A("- **Granularidade:** {}".format(meta["granularidade"]))
        A("- **Linhas:** {:,} · **fundos com dados:** {}".format(n_linhas, n_fundos_bloco))
        A("- **Variáveis:** {}".format(len(campos)))
        A("")
        A("{}".format(meta["nota"]))
        A("")
        A("| Código | Campo original | Tipo | Unidade | Preench. | Descrição |")
        A("|---|---|---|---|---|---|")
        for codigo, (orig, tipo, unid, desc) in campos.items():
            n = stats["preenchidos"].get((bloco, codigo), 0)
            pct = (100.0 * n / n_linhas) if n_linhas else 0.0
            A("| `{}` | `{}` | {} | {} | {:.1f}% | {} |".format(
                codigo, orig, tipo, unid or "—", pct, desc))
        A("")

    A("## Notas de leitura")
    A("")
    A("**Preenchimento** é a fração de linhas do bloco em que a variável não está")
    A("vazia. Percentual baixo não significa erro: campos de resultado contábil")
    A("(`DRLRC`, `DLUCL`) só passaram a ser informados em anos recentes, e campos de")
    A("obra (`ICOBR`, `ICCPR`) só se aplicam a imóveis em construção. Essa coluna")
    A("existe para que a decisão de descartar uma variável seja tomada com o número")
    A("à vista, no script 02 de validação, e não por impressão.")
    A("")
    A("**Percentuais vêm em fração decimal** na origem (`0.0072` = 0,72%). Nenhuma")
    A("conversão foi aplicada — o dado está como a API entregou.")
    A("")
    A("**Campo vazio é distinto de zero.** `None` da API virou string vazia; zeros")
    A("são zeros de verdade. Confundir os dois inventaria patrimônio inexistente.")
    A("")
    A("**Duplicação conhecida:** `DCEMI` e `DQCEM` vêm de dois campos distintos da")
    A("API que deveriam ser idênticos. Ambos foram preservados para que a conferência")
    A("de divergência seja possível.")
    A("")
    A("**`AVERS`/`IVERS` indicam versão do informe.** Uma mesma data de referência")
    A("pode ter mais de uma versão quando o administrador retifica a entrega; foram")
    A("detectados **{} casos** de múltiplas versões numa mesma data.".format(
        stats["versoes_multiplas"]))
    A("A deduplicação — manter a maior versão — é decisão do script 03, não desta etapa.")
    A("")

    caminho_md.write_text("\n".join(linhas), encoding="utf-8")


# ------------------------------------------------------------ main

def main() -> None:
    p = argparse.ArgumentParser(
        description="Achata os JSONs brutos em CSVs com códigos mnemônicos e gera o dicionário.")
    p.add_argument("--raw", default=str(RAIZ / "data" / "raw" / "okanebox"))
    p.add_argument("--saida-csv", default=str(RAIZ / "data" / "interim" / "csv"))
    p.add_argument("--saida-md", default=str(RAIZ / "02_DICIONARIO_VARIAVEIS.md"))
    p.add_argument("--config", default=str(RAIZ / "config" / "config.yaml"))
    p.add_argument("--saida-reports", default=str(RAIZ / "outputs" / "reports"))
    p.add_argument("--quieto", action="store_true")
    args = p.parse_args()

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    raiz_raw = Path(args.raw)
    if not raiz_raw.exists():
        raise SystemExit("Camada bruta não encontrada: {}".format(raiz_raw))

    cfg = cfgmod.carregar(Path(args.config))
    janela = (str(cfgmod.exigir(cfg, "periodo.inicio")),
              str(cfgmod.exigir(cfg, "periodo.fim")))

    print("Codebook: {} variáveis em {} blocos.".format(
        dic.total_variaveis(), len(dic.CAMPOS)))
    print("Janela analítica do config: {} a {}".format(*janela))
    inicio = time.time()

    destino = Path(args.saida_csv)
    stats = extrair(raiz_raw, destino, verbose=not args.quieto, janela=janela)

    caminho_md = Path(args.saida_md)
    gerar_markdown(stats, destino, caminho_md, run_id)

    # ---- validação
    reports = Path(args.saida_reports)
    reports.mkdir(parents=True, exist_ok=True)
    v_blocos = gravar_validacao_blocos(stats, reports)
    v_chaves, checagens = gravar_validacao_chaves(stats, reports)
    v_versao = gravar_duplicatas_versao(stats, reports)
    v_excl = gravar_exclusoes_fundos(stats, reports)

    falhas = [c for c in checagens if c["status"] == "FALHA"]

    # ---- manifesto de execução (regra 5 do DESENHO_ESTRUTURA)
    saidas = ([destino / ("02_" + b + ".csv") for b in dic.CAMPOS] +
              [caminho_md, v_blocos, v_chaves, v_versao, v_excl])
    entradas = sorted(raiz_raw.rglob("01_*.json"))
    manifesto = {
        "script": "02_achatar_validar_dados_brutos.py",
        "run_id": run_id,
        "python": sys.version.split()[0],
        "parametros": {"raw": str(raiz_raw), "config": args.config,
                       "janela_analitica": list(janela)},
        "entradas": {"n_arquivos_json": len(entradas),
                     "n_fundos": stats["n_fundos"],
                     "inventario_sha256": sha256(raiz_raw / "01_inventario_coleta.csv")
                     if (raiz_raw / "01_inventario_coleta.csv").exists() else ""},
        "saidas": {str(x.relative_to(RAIZ)): {"bytes": x.stat().st_size,
                                              "sha256": sha256(x)}
                   for x in saidas if x.exists()},
        "linhas_por_bloco": stats["linhas"],
        "validacao": {
            "n_checagens": len(checagens),
            "n_falhas": len(falhas),
            "falhas": [{"bloco": c["bloco"], "checagem": c["checagem"],
                        "n": c["n_violacoes"]} for c in falhas],
            "duplicatas_versao": stats["versoes_multiplas"],
        },
        "codebook_sha256": sha256(RAIZ / "src" / "glaciano" / "dicionario.py"),
    }
    man_path = RAIZ / "logs" / "manifests" / \
        "02_achatar_validar_dados_brutos__{}.json".format(run_id)
    man_path.parent.mkdir(parents=True, exist_ok=True)
    man_path.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2),
                        encoding="utf-8")

    decorrido = time.time() - inicio
    print("\n" + "=" * 58)
    print("Concluído em {:.1f}s · {} fundos".format(decorrido, stats["n_fundos"]))
    for bloco in dic.CAMPOS:
        arq = destino / ("02_" + bloco + ".csv")
        mb = arq.stat().st_size / 1e6 if arq.exists() else 0.0
        print("  {:<16} {:>9,} linhas · {:>2} vars · {:>7.1f} MB".format(
            bloco, stats["linhas"].get(bloco, 0), len(dic.CAMPOS[bloco]), mb))
    print("  dicionário: {}".format(caminho_md.name))
    print("\nValidação")
    for c in checagens:
        if c["status"] == "FALHA":
            print("  FALHA  {:<14} {:<28} {}".format(
                c["bloco"], c["checagem"], c["n_violacoes"]))
    n_vazias = sum(1 for b, d in dic.CAMPOS.items() for k in d
                   if stats["preenchidos"].get((b, k), 0) == 0)
    n_inval = sum(1 for k in stats["invalidos"] if stats["invalidos"][k] > 0)
    excl = sum(1 for f, b in stats["blocos_por_fundo"].items()
               if not any(b[x] > 0 for x in dic.CAMPOS))
    print("  {} checagens · {} falhas".format(len(checagens), len(falhas)))
    print("  {} variáveis vazias em 100% das linhas".format(n_vazias))
    print("  {} variáveis com valor fora do tipo declarado".format(n_inval))
    print("  {} fundos sem dado em nenhum bloco".format(excl))
    print("  {} casos de múltiplas versões na mesma data".format(
        stats["versoes_multiplas"]))
    print("  relatórios: {}".format(reports))
    print("  manifesto:  {}".format(man_path.name))


if __name__ == "__main__":
    main()
