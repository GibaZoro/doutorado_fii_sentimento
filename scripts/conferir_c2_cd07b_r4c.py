#!/usr/bin/env python3
"""CD07b-A - G1a: conferencia de C2 (paywall) e C6 (data) no investidor10 e no economia.estadao. Revisao 1.0.0.

Aprovacao: G1a ("ok", 28/11/2026 11h48). Na rodada unica do diagnostico complementar (diagnosticos/cd07b_r4c_v1) os
dois sites tiveram contagem valida, mas o plano de sitemaps nao abria noticias. G1a abre 3 noticias de cada um com a
mesma regra ja usada no acionista e no statusinvest (plano noticias3 do r4c: sorteio com semente fixa entre as URLs
contadas). A contagem nao e refeita; o desvio do plano fica relatado.

Usa o r4c 1.0.0 (scripts/diag_complementar_cd07b_r4c.py) como biblioteca, com sha256 conferido; o r4c confere o
coletor 1.1.0 e o r4 1.0.4. Entradas: diagnosticos/cd07b_r4c_v1 (manifesto e tabelas com sha256 conferido).

Uso (raiz do projeto, .venv_gilberto ativo):
  python scripts/conferir_c2_cd07b_r4c.py --self-test
  python scripts/conferir_c2_cd07b_r4c.py              # previa: mostra as 3 URLs sorteadas de cada site; nenhum pedido
  python scripts/conferir_c2_cd07b_r4c.py --write      # abre as 6 noticias e publica em diagnosticos/cd07b_r4c_v1_c2/
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import os
import platform
import random
import sys
import tempfile
import time
from pathlib import Path
from typing import Callable

VERSAO = "CD07b_A_conferir_c2"
REVISAO_SCRIPT = "1.0.0"
SHA_R4C = "fc309ff5936aff2013b2012fc78781197464da8efc09ad3fa4c4edebe32925cb"
SHA_MANIFESTO_R4C = "8eb500890d25fd62db4a3a2a8ac3613179b8756c2beb9c5dde9bb84cfda5227b"
R4C_PADRAO = "diagnosticos/cd07b_r4c_v1"
SAIDA_PADRAO = "diagnosticos/cd07b_r4c_v1_c2"
HOSTS_G1A = ("economia.estadao.com.br", "investidor10.com.br")
NOME_MANIFESTO = "cd07b_r4c_c2_manifesto.json"
C = None


def sha256_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def carregar(pasta_scripts: Path, sha_r4c: str = SHA_R4C):
    global C
    p = pasta_scripts / "diag_complementar_cd07b_r4c.py"
    if not p.exists() or sha256_arquivo(p) != sha_r4c:
        raise SystemExit(f"ERRO: r4c 1.0.0 ausente ou com sha256 diferente: {p}. Nada foi pedido.")
    spec = importlib.util.spec_from_file_location("diag_complementar_cd07b_r4c", p)
    C = importlib.util.module_from_spec(spec)
    sys.modules["diag_complementar_cd07b_r4c"] = C
    spec.loader.exec_module(C)
    if C.REVISAO_SCRIPT != "1.0.0":
        raise SystemExit("ERRO: o r4c importado nao e a revisao 1.0.0")
    C.carregar(pasta_scripts)
    return C


def ler_entradas(raiz: Path, r4c_rel: str, sha_manifesto: str = SHA_MANIFESTO_R4C) -> dict:
    pasta = raiz / r4c_rel
    pm = pasta / "cd07b_r4c_manifesto.json"
    if not pm.exists() or sha256_arquivo(pm) != sha_manifesto:
        raise SystemExit(f"ERRO: manifesto do r4c ausente ou com sha256 diferente: {pm}. Nada foi pedido.")
    saidas = json.loads(pm.read_text(encoding="utf-8")).get("outputs_sha256") or {}
    tab = {}
    for nome in ("r4c_hosts.csv", "r4c_amostra_urls.csv"):
        p = pasta / nome
        if not p.exists() or saidas.get(nome) != sha256_arquivo(p):
            raise SystemExit(f"ERRO: {nome} ausente ou diferente do manifesto do r4c. Nada foi pedido.")
        with open(p, encoding="utf-8-sig", newline="") as f:
            tab[nome] = list(csv.DictReader(f))
    hosts = {r["host"]: r for r in tab["r4c_hosts.csv"] if r["host"] in HOSTS_G1A}
    if set(hosts) != set(HOSTS_G1A):
        raise SystemExit("ERRO: a tabela de hosts do r4c nao tem os 2 sites da G1a")
    cands = {h: [a["url"] for a in tab["r4c_amostra_urls.csv"] if a["host"] == h and a.get("conta") == "1" and a.get("url")]
             for h in HOSTS_G1A}
    return {"hosts": hosts, "candidatas": cands, "shas": {"manifesto_r4c": sha_manifesto,
                                                          **{n: saidas[n] for n in ("r4c_hosts.csv", "r4c_amostra_urls.csv")}}}


def sorteio(host: str, cands: list[str]) -> list[str]:
    """O mesmo sorteio do plano noticias3 do r4c."""
    cands = list(dict.fromkeys(cands))
    rng = random.Random(C.SEMENTE ^ int(hashlib.sha256(host.encode()).hexdigest()[:8], 16))
    return rng.sample(cands, min(C.N_NOTICIAS_D1A, len(cands))) if cands else []


def conferir(host: str, entradas: dict, casador, ua: str, abrir: Callable, dormir: Callable, relogio: Callable,
             warc=None, pasta=None) -> tuple[dict, list[dict]]:
    R4, M = C.R4, C.M
    hu = entradas["hosts"][host].get("host_usado") or host
    ritmo = R4.Ritmo(R4.INTERVALO_S, dormir, relogio)
    s = R4.SessaoHost(hu, ua, ritmo.envolver(R4.abrir_ascii(abrir)), dormir, relogio, warc, pasta, ritmo)
    res = C._base_res(host, "noticias3_g1a")
    res["host_usado"] = hu
    res["dns"] = R4.checar_dns(hu)
    info = s.robots(hu)
    res["robots_status"] = info["status"]
    if info["status"] in ("falha_rede", "redirecionamentos_demais") or info["proibicao_total"]:
        res["etapa"], res["metodo"] = "robots", "parado_no_robots"
    else:
        C.plano_noticias3(s, res, casador, {"candidatas": entradas["candidatas"][host]})
    res["observacao"] = res["observacao"].lstrip("; ")
    res["pedidos"], res["parado"] = s.n_pedidos, s.parado()
    return res, s.capturas()


CAMPOS = ["host", "host_usado", "dns", "robots_status", "metodo", "noticias_lidas", "noticias_paywall", "noticias_com_data",
          "mais_antigo_janela", "pedidos", "parado", "observacao"]


def executar(a: argparse.Namespace, abrir: Callable | None = None, dormir: Callable = time.sleep,
             relogio: Callable[[], float] = time.monotonic, shas: dict | None = None) -> int:
    raiz = Path(a.root).resolve()
    shas = shas or {}
    carregar(raiz / "scripts", shas.get("r4c", SHA_R4C))
    entradas = ler_entradas(raiz, a.r4c, shas.get("manifesto", SHA_MANIFESTO_R4C))
    print("URLs sorteadas (regra do plano noticias3 do r4c):")
    for h in HOSTS_G1A:
        for u in sorteio(h, entradas["candidatas"][h]):
            print(f"  {h}: {u}")
    if not a.write:
        print("PREVIA: nenhum pedido foi feito. Para abrir as noticias: --write")
        return 0
    destino = (raiz / a.output_dir).resolve()
    if destino.exists():
        raise SystemExit(f"ERRO: {destino} ja existe; nada foi pedido.")
    R4, M = C.R4, C.M
    contato = R4.ler_contato(raiz / a.config)
    ua = M.montar_ua(contato)
    cd01 = M.ler_cd01(raiz, a.cd01)
    casador = M.Casador(cd01["tickers"], cd01["nomes"])
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=destino.name + ".tmp-", dir=destino.parent))
    inicio = C.agora_utc()
    linhas, noticias, capturas = [], [], []
    for h in HOSTS_G1A:
        warc = M.EscritorWarc(tmp / "warc" / f"{R4.grupo_de(h)}.warc.gz",
                              {"software": f"{VERSAO} {REVISAO_SCRIPT}", "format": "WARC File Format 1.1",
                               "description": "CD07b-A G1a: C2 e C6", "robots": "respeitado (E7a)"})
        try:
            res, caps = conferir(h, entradas, casador, ua, abrir or M._abrir_padrao, dormir, relogio, warc, tmp)
        finally:
            warc.fechar()
        linhas.append(res)
        noticias += res["_noticias"]
        capturas += caps
        print(f"{h}: {res['metodo']}; noticias {res['noticias_lidas']} (paywall {res['noticias_paywall']}, com data "
              f"{res['noticias_com_data']}); mais antigo {res['mais_antigo_janela'] or '-'}; {res['pedidos']} pedidos")
    arquivos = {"c2_hosts.csv": C._csv(linhas, CAMPOS), "c2_noticias.csv": C._csv(noticias, C.CAMPOS_NOTICIAS),
                "c2_capturas.csv": C._csv(capturas, M.CAMPOS_CAPTURAS)}
    for n, d in arquivos.items():
        (tmp / n).write_bytes(d)
    saidas = {str(p.relative_to(tmp)).replace(os.sep, "/"): sha256_arquivo(p) for p in sorted(tmp.rglob("*")) if p.is_file()}
    man = {"versao": VERSAO, "revisao_script": REVISAO_SCRIPT, "aprovacao": "G1a, ok 28/11/2026 11h48", "inicio_utc": inicio,
           "fim_utc": C.agora_utc(), "script_sha256": sha256_arquivo(Path(__file__).resolve()), "r4c_sha256": SHA_R4C,
           "entradas_sha256": entradas["shas"], "contato_sha256": hashlib.sha256(contato.encode()).hexdigest(),
           "hosts": list(HOSTS_G1A), "regra": "plano noticias3 do r4c (3 URLs sorteadas com semente fixa entre as contadas)",
           "ambiente": {"python": platform.python_version()}, "outputs_sha256": saidas}
    (tmp / NOME_MANIFESTO).write_text(json.dumps(man, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    os.replace(tmp, destino)
    print(f"Publicado em {destino.relative_to(raiz)}")
    return 0


def _self_test() -> int:
    ok = [0]

    def checa(cond: bool, msg: str) -> None:
        if not cond:
            raise AssertionError(msg)
        ok[0] += 1
    carregar(Path(__file__).resolve().parent)
    R4, M = C.R4, C.M
    R4.RESOLVER = lambda n, p: [("ok",)]
    rel = R4._Relogio()
    B = "https://www.estadao.com.br"
    rot = {f"{B}/robots.txt": (200, {"Content-Type": "text/plain"}, b"User-agent: *\nDisallow:\n"),
           "https://investidor10.com.br/robots.txt": (403, {"Content-Type": "text/plain"}, b"")}
    cands = [f"{B}/einvestidor/onde-investir/fii-numero-{i}-anuncia-dividendo/" for i in range(7)]
    for i, u in enumerate(cands):
        txt = "Conteudo exclusivo para assinantes" if i % 2 else "Texto aberto"
        rot[u] = R4._html(f'<meta property="article:published_time" content="2021-0{1 + i % 8}-01T10:00:00-03:00"><article><p>{txt}</p></article>')
    web = R4._Web(rot, rel)
    with tempfile.TemporaryDirectory() as td:
        raiz = Path(td)
        pasta = raiz / R4C_PADRAO
        pasta.mkdir(parents=True)
        (pasta / "r4c_hosts.csv").write_text('"host","host_usado"\n"economia.estadao.com.br","www.estadao.com.br"\n'
                                             '"investidor10.com.br","investidor10.com.br"\n', encoding="utf-8")
        linhas = ['"host","conta","url"'] + [f'"economia.estadao.com.br","1","{u}"' for u in cands] + \
                 ['"economia.estadao.com.br","0","https://www.estadao.com.br/x-y-z-w/"',
                  '"investidor10.com.br","1","https://investidor10.com.br/noticias/fii-a-b-c-1/"']
        (pasta / "r4c_amostra_urls.csv").write_text("\n".join(linhas) + "\n", encoding="utf-8")
        man = {"outputs_sha256": {n: sha256_arquivo(pasta / n) for n in ("r4c_hosts.csv", "r4c_amostra_urls.csv")}}
        (pasta / "cd07b_r4c_manifesto.json").write_text(json.dumps(man), encoding="utf-8")
        sm = sha256_arquivo(pasta / "cd07b_r4c_manifesto.json")
        e = ler_entradas(raiz, R4C_PADRAO, sm)
        checa(len(e["candidatas"]["economia.estadao.com.br"]) == 7 and len(e["candidatas"]["investidor10.com.br"]) == 1,
              "candidatas: so as URLs contadas pelo r4c")
        esc = sorteio("economia.estadao.com.br", cands)
        rng = random.Random(C.SEMENTE ^ int(hashlib.sha256(b"economia.estadao.com.br").hexdigest()[:8], 16))
        checa(esc == rng.sample(cands, 3) and len(set(esc)) == 3, "sorteio igual ao do plano noticias3 do r4c")
        res, caps = conferir("economia.estadao.com.br", e, M.Casador(["XPML11"]), "ua", web, rel.dormir, rel)
        abertas = [u for _, u, _ in web.chamadas if "/einvestidor/" in u]
        checa(sorted(abertas) == sorted(esc) and res["noticias_lidas"] == 3 and res["host_usado"] == "www.estadao.com.br",
              "abre as 3 sorteadas no host usado pelo r4c")
        esperado_pw = sum(1 for u in esc if cands.index(u) % 2)
        checa(res["noticias_paywall"] == esperado_pw and res["noticias_com_data"] == 3, "paywall e data conferidos por pagina")
        tempos = [t for t, _, _ in web.chamadas]
        checa(all(b - a >= R4.INTERVALO_S - 1e-9 for a, b in zip(tempos, tempos[1:])), "6 s entre pedidos")
        res2, _ = conferir("investidor10.com.br", e, M.Casador(["XPML11"]), "ua", web, rel.dormir, rel)
        checa(res2["etapa"] == "robots" and res2["noticias_lidas"] == 0 and
              not any("investidor10.com.br/noticias/" in u for _, u, _ in web.chamadas), "robots.txt recusado: nada e aberto")
        for desc, f in (("manifesto", lambda: ler_entradas(raiz, R4C_PADRAO, "0" * 64)),
                        ("r4c", lambda: carregar(Path(__file__).resolve().parent, "0" * 64))):
            try:
                f()
                recusou = False
            except SystemExit:
                recusou = True
            checa(recusou, f"sha256 diferente e recusado ({desc})")
        carregar(Path(__file__).resolve().parent)
        (pasta / "r4c_hosts.csv").write_text('"host","host_usado"\n"economia.estadao.com.br","outro.estadao.com.br"\n'
                                             '"investidor10.com.br","investidor10.com.br"\n', encoding="utf-8")
        try:
            ler_entradas(raiz, R4C_PADRAO, sm)
            recusou = False
        except SystemExit:
            recusou = True
        checa(recusou, "tabela diferente do manifesto e recusada")
    print(f"SELF-TEST OK: {ok[0]} verificacoes")
    return ok[0]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--r4c", default=R4C_PADRAO)
    ap.add_argument("--config", default="config/cd07b_fontes.yaml")
    ap.add_argument("--cd01", default="data/text_corpus/registry/cd01_v1")
    ap.add_argument("--output-dir", default=SAIDA_PADRAO)
    a = ap.parse_args()
    if a.self_test:
        _self_test()
        return 0
    return executar(a)


if __name__ == "__main__":
    sys.exit(main())
