"""Diagnostico r3 da CD07b (26/11/2026): portais candidatos da E1b (proposta v2, secao 3).

Para cada portal: le o robots.txt e, so se ele permitir, pergunta a API publica do WordPress pelas tags e categorias
de FIIs (id, nome, contagem). Usa a mesma identificacao do coletor e 6 s entre pedidos ao mesmo portal. Guarda cada
resposta como veio, com cabecalhos, e escreve SHA256SUMS.txt. Nao faz parte do dataset e nao baixa noticia nenhuma.

Uso: python diag_candidatos.py <pasta_de_saida> <email_de_contato>
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from pathlib import Path

PORTAIS = {
    "einvestidor": "einvestidor.estadao.com.br",
    "seudinheiro": "www.seudinheiro.com",
    "exame": "exame.com",
    "fiis": "fiis.com.br",
    "fundsexplorer": "www.fundsexplorer.com.br",
    "valor": "valor.globo.com",
}
CONSULTAS = [
    ("tags_fundos_imobiliarios", "wp-json/wp/v2/tags", {"search": "fundos imobiliarios", "per_page": 20, "_fields": "id,count,slug,link"}),
    ("tags_fii", "wp-json/wp/v2/tags", {"search": "fii", "per_page": 20, "_fields": "id,count,slug,link"}),
    ("categorias_fundos", "wp-json/wp/v2/categories", {"search": "fundos", "per_page": 20, "_fields": "id,count,slug,link"}),
]
PAUSA_S = 6


def pedir(url: str, ua: str, aceitar: str) -> tuple[int, dict, bytes, str]:
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": aceitar, "Accept-Encoding": "identity",
                                               "Accept-Language": "pt-BR,pt;q=0.9"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.status, dict(r.headers), r.read(5_000_000), r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers or {}), e.read(5_000_000) if e.fp else b"", url
    except Exception as e:  # rede, TLS, tempo esgotado
        return 0, {}, repr(e).encode(), url


def main() -> int:
    saida, email = Path(sys.argv[1]), sys.argv[2]
    saida.mkdir(parents=True, exist_ok=False)
    ua = f"doutorado-fii-corpus/1.0 (+pesquisa academica de doutorado; CD07b; contato: {email})"
    resumo = []
    for nome, dom in PORTAIS.items():
        st, cab, corpo, final = pedir(f"https://{dom}/robots.txt", ua, "text/plain,*/*;q=0.5")
        (saida / f"{nome}_robots.corpo").write_bytes(corpo)
        (saida / f"{nome}_robots.cabecalho.json").write_text(json.dumps({"status": st, "url_final": final, **cab}, indent=1))
        rp = urllib.robotparser.RobotFileParser()
        if st == 200:
            rp.parse(corpo.decode("utf-8", "replace").splitlines())
            pode = True
        elif 400 <= st < 500 and st not in (401, 403):
            rp.parse([])
            pode = True
        else:
            pode = False
        linha = {"portal": nome, "dominio": dom, "robots": st, "consultas": {}}
        print(f"[{nome}] robots.txt {st}" + ("" if pode else " -> sem consultas (proibicao total)"), flush=True)
        for rot, caminho, params in CONSULTAS:
            if not pode:
                break
            url = f"https://{dom}/{caminho}?{urllib.parse.urlencode(params)}"
            if not rp.can_fetch(ua, url):
                linha["consultas"][rot] = "bloqueado_robots"
                print(f"  {rot}: bloqueado pelo robots.txt", flush=True)
                continue
            time.sleep(PAUSA_S)
            st2, cab2, corpo2, final2 = pedir(url, ua, "application/json")
            (saida / f"{nome}_{rot}.corpo").write_bytes(corpo2)
            (saida / f"{nome}_{rot}.cabecalho.json").write_text(json.dumps({"status": st2, "url_final": final2, **cab2}, indent=1))
            try:
                dados = json.loads(corpo2.decode("utf-8-sig"))
                itens = [(d.get("id"), d.get("slug"), d.get("count")) for d in dados] if isinstance(dados, list) else str(dados)[:120]
            except Exception:
                itens = f"nao_json ({cab2.get('Content-Type', '')})"
            linha["consultas"][rot] = {"status": st2, "itens": itens}
            print(f"  {rot}: {st2} {itens if isinstance(itens, str) else itens[:8]}", flush=True)
        resumo.append(linha)
        time.sleep(PAUSA_S)
    (saida / "resumo.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=1))
    with open(saida / "SHA256SUMS.txt", "w") as f:
        for p in sorted(saida.iterdir()):
            if p.name != "SHA256SUMS.txt":
                f.write(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n")
    print("ok:", saida)
    return 0


if __name__ == "__main__":
    sys.exit(main())
