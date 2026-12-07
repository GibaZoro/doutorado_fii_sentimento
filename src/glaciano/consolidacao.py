# -*- coding: utf-8 -*-
"""
Motor da camada canônica de resultados RM01-RM07.

A camada RM é ESTRITAMENTE DE CONSOLIDAÇÃO. Ela lê artefatos científicos já
congelados de 00-17 e S00-S06, seleciona, reorganiza e verifica — e nada mais.

PROIBIDO em qualquer RMxx: retreinar, recalcular previsão, refazer SHAP,
reestimar inferência, escolher novo suporte por resultado, reconstruir análise
já realizada por um Sxx. Cada análise científica acontece UMA vez.

CSV é o formato canônico desta camada (especificação §3), com precisão numérica
integral: arredondamento pertence exclusivamente à camada de apresentação, que
é o 20 e o 21. Gravar já arredondado aqui tornaria impossível auditar a
diferença entre um número do texto e o artefato que o produziu.

`float_precision="round_trip"` NA LEITURA, E NÃO formato especial na escrita. O
`to_csv` do pandas já grava a representação mais curta que reconstrói o float64;
quem perdia bits era o `read_csv`, cujo parser rápido é inexato por padrão. A
diferença medida foi de 4,136e-25 num p-value de 2,8e-09 — uma ULP, invisível em
qualquer inspeção e suficiente para quebrar uma verificação de identidade entre
camadas. Forçar 17 dígitos na escrita PIOROU: introduziu divergência em quatro
valores adicionais.

Colunas canônicas da especificação §4, quando aplicáveis:

    run_id · section_id · config_id · target · horizon · window · model
    scenario · metric · n_obs · value

ORDENAÇÃO DETERMINÍSTICA antes de salvar: dois runs com as mesmas entradas
precisam produzir o mesmo conteúdo.

DUAS IMPRESSÕES DIGITAIS, E A DISTINÇÃO IMPORTA. A especificação §4 exige a
coluna `run_id` em cada CSV, e ela muda a cada execução — logo o SHA-256 do
ARQUIVO muda a cada execução, mesmo sem nenhuma alteração de resultado. Provar
isolamento por hash bruto seria impossível, e concluir "mudou tudo" a partir
disso seria falso.

    sha256_arquivo    inclui run_id · muda a cada execução · serve ao 22 para
                      identificar EXATAMENTE qual execução produziu o artefato
    sha256_conteudo   exclui run_id · estável entre execuções · é ele que prova
                      que um rerun não alterou resultado

Ambos vão ao manifesto. Sem os dois, um rerun legítimo de um único CSV
pareceria ter tocado todos os outros.
"""
from __future__ import annotations

import hashlib
import json
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence

import pandas as pd

CANONICAS = ["run_id", "section_id", "config_id", "target", "horizon", "window",
             "model", "scenario", "metric", "n_obs", "value"]


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


class Consolidador:
    """
    Contexto de um RMxx: valida entradas, grava saídas, emite manifesto.

    A validação de entrada acontece ANTES de qualquer leitura de conteúdo: se um
    artefato declarado não existe, o RM falha sem produzir nada. Meio produto é
    pior que produto nenhum, porque parece completo.
    """

    def __init__(self, numero: str, nome: str, secao: str, raiz: Path,
                 claims: Sequence[str] = ()):
        self.numero, self.nome, self.secao = numero, nome, secao
        self.raiz = raiz
        self.claims = list(claims)
        self.run = run_id()
        self.t0 = time.time()
        self.saida = raiz / "outputs" / "results" / "mestrado" / (
            "%s_%s" % (numero, nome.replace("resultados_", "")))
        self.entradas: Dict[str, str] = {}
        self.produzidos: Dict[str, Dict[str, Any]] = {}
        self.fontes: Dict[str, str] = {}
        self.notas: Dict[str, Any] = {}

    # ------------------------------------------------------------- entradas
    def exigir(self, *caminhos: str) -> None:
        """Existência e hash de cada entrada declarada, antes de ler conteúdo."""
        faltando = []
        for c in caminhos:
            p = self.raiz / c
            if not p.exists():
                faltando.append(c)
            else:
                self.entradas[c] = sha256(p)
        if faltando:
            raise SystemExit("%s: entradas declaradas ausentes: %s"
                             % (self.numero, faltando))

    def ler(self, caminho: str, **kw) -> pd.DataFrame:
        p = self.raiz / caminho
        if caminho not in self.entradas:
            raise SystemExit("%s: leitura de entrada NÃO declarada: %s"
                             % (self.numero, caminho))
        if p.suffix == ".parquet":
            return pd.read_parquet(p, **kw)
        return pd.read_csv(p, float_precision="round_trip", **kw)

    # -------------------------------------------------------------- saídas
    def gravar(self, d: pd.DataFrame, nome: str, ordenar: Sequence[str],
               fonte: str, claim: str = "") -> None:
        """
        Grava um CSV da camada, com ordenação determinística e proveniência.

        `fonte` nomeia o artefato científico de origem de cada arquivo. Sem isso
        a auditoria cruzada não consegue dizer de onde veio um número, e a
        camada RM viraria uma segunda origem de resultado.
        """
        if not nome.startswith(self.numero.lower() + "_"):
            raise SystemExit("%s: nome fora do padrão rm0*_*.csv: %s"
                             % (self.numero, nome))
        faltam = [c for c in ordenar if c not in d.columns]
        if faltam:
            raise SystemExit("%s/%s: chave de ordenação inexistente: %s"
                             % (self.numero, nome, faltam))
        d = d.copy()
        d.insert(0, "run_id", self.run)
        d.insert(1, "section_id", self.secao)
        d = d.sort_values(list(ordenar), kind="mergesort").reset_index(drop=True)
        self.saida.mkdir(parents=True, exist_ok=True)
        p = self.saida / nome
        d.to_csv(p, index=False, encoding="utf-8", date_format="%Y-%m-%d")
        conteudo = hashlib.sha256(
            d.drop(columns=["run_id"]).to_csv(index=False).encode()).hexdigest()
        self.produzidos[nome] = {
            "linhas": int(len(d)), "colunas": list(d.columns),
            "sha256_arquivo": sha256(p), "sha256_conteudo": conteudo,
            "ordenacao": list(ordenar),
            "fonte_cientifica": fonte, "claim": claim}
        self.fontes[nome] = fonte

    def nota(self, chave: str, valor: Any) -> None:
        self.notas[chave] = valor

    # ----------------------------------------------------------- manifesto
    def fechar(self) -> dict:
        man = {
            "script": "%s_%s.py" % (self.numero.lower(), self.nome),
            "numero": self.numero, "secao": self.secao, "run_id": self.run,
            "camada": "RM — consolidacao canonica de resultados do mestrado",
            "natureza": "ESTRITAMENTE_CONSOLIDACAO",
            "proibicoes_respeitadas": {
                "retreinar": False, "recalcular_previsao": False,
                "refazer_shap": False, "reestimar_inferencia": False,
                "escolher_novo_suporte_por_resultado": False,
                "reconstruir_analise_de_Sxx": False},
            "claims_atendidos": self.claims,
            "entradas_sha256": self.entradas,
            "n_entradas": len(self.entradas),
            "saidas": self.produzidos,
            "n_saidas": len(self.produzidos),
            "fonte_cientifica_por_arquivo": self.fontes,
            "notas": self.notas,
            "ambiente": {"python": sys.version.split()[0],
                         "plataforma": platform.platform(),
                         "pandas": pd.__version__},
            "recursos": {"tempo_s": round(time.time() - self.t0, 1),
                         "uso_de_infraestrutura_paga": False,
                         "custo_externo_usd": 0.0},
        }
        mp = self.raiz / "logs" / "manifests" / (
            "%s_%s__%s.json" % (self.numero.lower(), self.nome, self.run))
        mp.write_text(json.dumps(man, ensure_ascii=False, indent=2, default=str),
                      encoding="utf-8")
        print("  %s · %d entradas · %d CSVs · %.1f s"
              % (self.numero, len(self.entradas), len(self.produzidos),
                 time.time() - self.t0))
        for n, info in sorted(self.produzidos.items()):
            print("      %-38s %6d linhas   conteudo %s" % (
                n, info["linhas"], info["sha256_conteudo"][:12]))
        return man


class Editorial:
    """
    Motor de 18-Fase 5 e 19-Fase 5: TRANSFORMADOR, não analisador.

    A única fonte científica é a camada RM01-RM07. Ler `outputs/predictions/`,
    o 13, o 14, o 15, o 16, o 17 ou qualquer Sxx aqui recriaria uma segunda
    origem para números que já têm dono — e a parede entre resultado científico
    e publicação existe exatamente para impedir isso.

    PERMITIDO: pivot, filtro, reshape, ordenação, rótulo, normalização para
    escala gráfica.
    PROIBIDO: teste novo, métrica nova, seleção de suporte nova, agregação que
    mude o estimando.

    `suporte` NÃO DESAPARECE EM SILÊNCIO. Se um produto do RM03 traz `proprio` e
    `comum` e a peça usa só um, o filtro fica gravado no figdata e no manifesto.
    Sem isso, uma figura pareceria falar do desempenho e estaria falando de
    metade dele.
    """

    FONTE_UNICA = "outputs/results/mestrado"
    PROIBIDAS = ("outputs/predictions", "outputs/reports/13_",
                 "outputs/reports/14_", "outputs/reports/15_",
                 "outputs/reports/16_", "outputs/reports/17_",
                 "outputs/reports/S0", "outputs/reports/fase5_")

    def __init__(self, numero: str, nome: str, destino: str, raiz: Path):
        self.numero, self.nome = numero, nome
        self.raiz = raiz
        self.destino = raiz / "outputs" / destino
        self.run = run_id()
        self.t0 = time.time()
        self.entradas: Dict[str, str] = {}
        self.produzidos: Dict[str, Dict[str, Any]] = {}

    def ler_rm(self, rm: str, arquivo: str) -> pd.DataFrame:
        cam = "%s/%s/%s" % (self.FONTE_UNICA, rm, arquivo)
        if any(p in cam for p in self.PROIBIDAS):
            raise SystemExit("%s: leitura fora da camada RM: %s" % (self.numero, cam))
        p = self.raiz / cam
        if not p.exists():
            raise SystemExit("%s: produto RM ausente: %s" % (self.numero, cam))
        self.entradas[cam] = sha256(p)
        return pd.read_csv(p, float_precision="round_trip")

    def gravar(self, d: pd.DataFrame, nome: str, peca: str, claim: str,
               rm_origem: str, ordenar: Sequence[str],
               filtros: Dict[str, Any] | None = None,
               transformacoes: Sequence[str] = ()) -> None:
        if not nome.startswith(self.numero + "_"):
            raise SystemExit("%s: nome fora do padrão: %s" % (self.numero, nome))
        d = d.copy()
        # Os CSVs da camada RM já trazem run_id e section_id. Sobrescrevê-los
        # apagaria QUAL execução do RM produziu o número; renomeá-los preserva a
        # cadeia inteira, do RM até a figura.
        d = d.rename(columns={"run_id": "rm_run_id", "section_id": "rm_section_id",
                              "claim": "rm_claim", "peca": "rm_peca",
                              "rm_origem": "rm_origem_anterior"})
        d.insert(0, "run_id", self.run)
        d.insert(1, "peca", peca)
        d.insert(2, "claim", claim)
        d.insert(3, "rm_origem", rm_origem)
        d = d.sort_values(list(ordenar), kind="mergesort").reset_index(drop=True)
        self.destino.mkdir(parents=True, exist_ok=True)
        p = self.destino / nome
        d.to_csv(p, index=False, encoding="utf-8", date_format="%Y-%m-%d")
        self.produzidos[nome] = {
            "peca": peca, "claim": claim, "rm_origem": rm_origem,
            "linhas": int(len(d)), "colunas": list(d.columns),
            "sha256_arquivo": sha256(p),
            "sha256_conteudo": hashlib.sha256(
                d.drop(columns=["run_id"]).to_csv(index=False).encode()).hexdigest(),
            "filtros_aplicados": filtros or {},
            "transformacoes_graficas": list(transformacoes),
            "calculo_cientifico_novo": False}

    def fechar(self, notas: Dict[str, Any] | None = None) -> dict:
        man = {
            "script": "%s_%s.py" % (self.numero, self.nome), "run_id": self.run,
            "camada": "EDITORIAL — transformador, nao analisador",
            "fonte_unica": self.FONTE_UNICA,
            "leu_fora_da_camada_RM": False,
            "calculo_cientifico_novo": False,
            "entradas_sha256": self.entradas, "n_entradas": len(self.entradas),
            "saidas": self.produzidos, "n_saidas": len(self.produzidos),
            "notas": notas or {},
            "recursos": {"tempo_s": round(time.time() - self.t0, 1),
                         "custo_externo_usd": 0.0},
        }
        mp = self.raiz / "logs" / "manifests" / (
            "%s_%s__%s.json" % (self.numero, self.nome, self.run))
        mp.write_text(json.dumps(man, ensure_ascii=False, indent=2, default=str),
                      encoding="utf-8")
        print("  %s · %d produtos RM lidos · %d arquivos · %.1f s"
              % (self.numero, len(self.entradas), len(self.produzidos),
                 time.time() - self.t0))
        for n, i in sorted(self.produzidos.items()):
            print("      %-46s %6d linhas  %-5s %s"
                  % (n, i["linhas"], i["peca"], i["claim"]))
        return man
