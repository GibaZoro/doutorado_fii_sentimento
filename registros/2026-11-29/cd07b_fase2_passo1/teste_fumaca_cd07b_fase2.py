#!/usr/bin/env python3
"""Teste de fumaca da instalacao do passo 1 da fase 2 da CD07b (29/11/2026).

Confere, sem acessar a internet, que:
  1. os pacotes do lock estao instalados exatamente nas versoes do lock;
  2. o trafilatura 2.4.0 extrai o corpo de uma noticia sintetica e deixa de fora menu,
     barra lateral e rodape;
  3. o trafilatura le titulo, autor e data de publicacao;
  4. o htmldate 1.11.0 acha a data original (publicacao) e a ultima (atualizacao);
  5. duas extracoes seguidas dao o mesmo texto (resultado deterministico).

A pagina e inventada; nenhum texto de portal real entra no teste.

Uso:  python teste_fumaca_cd07b_fase2.py <lock>
Saida: uma linha por verificacao e, no fim, "TESTE DE FUMACA OK: N verificacoes".
Sai com codigo 1 se alguma verificacao falhar.
"""
from __future__ import annotations

import hashlib
import re
import socket
import sys
import warnings
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

VERSAO = "1.0.0"

# --- a rede fica bloqueada durante todo o teste --------------------------------------------
def _sem_rede(*_a, **_k):
    raise RuntimeError("rede bloqueada no teste de fumaca")

socket.socket.connect = _sem_rede          # type: ignore[assignment]
socket.create_connection = _sem_rede       # type: ignore[assignment]
warnings.simplefilter("ignore")            # avisos de dependencias opcionais nao interessam aqui

HTML = """<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<title>FII XPTO11 anuncia rendimento de R$ 0,85 por cota | Portal Exemplo</title>
<meta property="og:title" content="FII XPTO11 anuncia rendimento de R$ 0,85 por cota">
<meta property="article:published_time" content="2023-05-10T09:30:00-03:00">
<meta property="article:modified_time" content="2024-01-02T11:00:00-03:00">
<script type="application/ld+json">{"@context":"https://schema.org","@type":"NewsArticle","headline":"FII XPTO11 anuncia rendimento de R$ 0,85 por cota","datePublished":"2023-05-10T09:30:00-03:00","dateModified":"2024-01-02T11:00:00-03:00","author":{"@type":"Person","name":"Maria Exemplo"}}</script>
</head><body>
<header><nav><a href="/">Início</a> <a href="/fiis">FIIs</a> <a href="/acoes">Ações</a> MENU-DO-SITE</nav></header>
<main><article><h1>FII XPTO11 anuncia rendimento de R$ 0,85 por cota</h1>
<p class="byline">Por Maria Exemplo, 10/05/2023</p>
<p>O fundo imobiliário XPTO11 informou nesta quarta-feira que vai distribuir R$ 0,85 por cota aos investidores, valor acima do pago no mês anterior.</p>
<p>Segundo o comunicado, o aumento reflete a renegociação de dois contratos de locação em galpões logísticos localizados no interior de São Paulo.</p>
<p>A gestora afirmou que a vacância do portfólio caiu para 3,2% e que não há novas emissões previstas para o semestre.</p>
</article></main>
<aside><h3>Mais lidas</h3><ul><li><a href="/x">BARRA-LATERAL notícia 1</a></li><li><a href="/y">BARRA-LATERAL notícia 2</a></li></ul></aside>
<footer>RODAPE-DO-SITE © 2026 Portal Exemplo. Todos os direitos reservados.</footer>
</body></html>"""

PARAGRAFOS = [
    "O fundo imobiliário XPTO11 informou nesta quarta-feira que vai distribuir R$ 0,85 por cota",
    "o aumento reflete a renegociação de dois contratos de locação em galpões logísticos",
    "a vacância do portfólio caiu para 3,2% e que não há novas emissões previstas",
]
FORA = ["MENU-DO-SITE", "BARRA-LATERAL", "RODAPE-DO-SITE"]
TITULO = "FII XPTO11 anuncia rendimento de R$ 0,85 por cota"


def ler_lock(caminho: Path) -> dict[str, str]:
    pacotes = {}
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([A-Za-z0-9_.-]+)==([^\s\\]+)", linha)
        if m:
            pacotes[m.group(1)] = m.group(2)
    return pacotes


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    lock = Path(sys.argv[1])
    resultados: list[tuple[str, bool, str]] = []

    def conferir(nome: str, ok: bool, detalhe: str = "") -> None:
        resultados.append((nome, bool(ok), detalhe))
        print(f"  {'ok   ' if ok else 'FALHA'} {nome}" + (f"  ({detalhe})" if detalhe else ""))

    print(f"teste de fumaca {VERSAO}; lock {lock.name} sha256 {hashlib.sha256(lock.read_bytes()).hexdigest()[:12]}...")
    esperado = ler_lock(lock)
    conferir("lock com 10 pacotes", len(esperado) == 10, f"{len(esperado)} no lock")
    for nome, ver in sorted(esperado.items()):
        try:
            inst = version(nome)
        except PackageNotFoundError:
            inst = "ausente"
        conferir(f"versao de {nome}", inst == ver, f"instalado {inst}, lock {ver}")

    import htmldate
    import trafilatura

    texto = trafilatura.extract(HTML, include_comments=False, include_tables=False, favor_precision=True) or ""
    for p in PARAGRAFOS:
        conferir(f"corpo extraido: '{p[:40]}...'", p in texto)
    for marca in FORA:
        conferir(f"fora do texto: {marca}", marca not in texto)

    doc = trafilatura.bare_extraction(HTML, with_metadata=True)
    conferir("titulo lido", getattr(doc, "title", None) == TITULO, str(getattr(doc, "title", None)))
    conferir("autor lido", getattr(doc, "author", None) == "Maria Exemplo", str(getattr(doc, "author", None)))
    conferir("data de publicacao (trafilatura)", getattr(doc, "date", None) == "2023-05-10", str(getattr(doc, "date", None)))

    original = htmldate.find_date(HTML, original_date=True, extensive_search=True, outputformat="%Y-%m-%d")
    ultima = htmldate.find_date(HTML, original_date=False, extensive_search=True, outputformat="%Y-%m-%d")
    conferir("data original (htmldate)", original == "2023-05-10", str(original))
    conferir("data de atualizacao (htmldate)", ultima == "2024-01-02", str(ultima))

    texto2 = trafilatura.extract(HTML, include_comments=False, include_tables=False, favor_precision=True) or ""
    conferir("extracao deterministica", texto == texto2,
             hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12])

    falhas = [r for r in resultados if not r[1]]
    if falhas:
        print(f"TESTE DE FUMACA FALHOU: {len(falhas)} de {len(resultados)} verificacoes")
        return 1
    print(f"TESTE DE FUMACA OK: {len(resultados)} verificacoes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
