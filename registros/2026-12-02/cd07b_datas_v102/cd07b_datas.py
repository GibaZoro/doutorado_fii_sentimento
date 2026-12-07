#!/usr/bin/env python3
"""CD07b: evidencia independente de data (E1, primeira captura no Wayback) para todo o escopo principal.

Revisao 1.0.2 (proposta R1, 02/12/2026, depois da coleta de 17h53 com cerca de 20 h previstas):
  - ate PARALELO (3) pedidos em andamento ao mesmo tempo; o INICIO de cada pedido continua espacado de 5 s (mesmo
    ritmo para o Wayback). O resultado e o mesmo da execucao serial (conferido no self-test);
  - sonda: falha de rede ou 5xx e repetida ate 3 vezes; se continuar, a coleta PARA (antes, o grupo passava para o
    modo individual em silencio). Resposta 4xx continua valendo como "sem paginacao" (modo individual);
  - respostas que nao sao 200 nao sao lidas do cache (a 1.0.1 guardava a resposta nao-200 da sonda);
  - previsao de tempo pelo ritmo dos ultimos 10 min; mensagens de parada com o codigo ou o erro.

Revisao 1.0.1 (opcao O1, "ok O1" em 02/12/2026, 17h20):
  - a previa faz so 3 pedidos (robots.txt, sonda de teste e pagina 0 do maior prefixo de pasta) e mede o tempo e o
    tamanho reais; a sonda dos 48 prefixos passa para dentro da coleta, com uma linha por prefixo e a barra;
  - regra do modo: o prefixo e usado sempre que o numero de paginas nao passa do numero de noticias do grupo
    (na 1.0.0: paginas x 20 <= noticias). O resultado nao muda; muda so o numero de pedidos;
  - a sonda espera no maximo 60 s por resposta.

Decisoes: proposta_cd07b_vn3_datacao_v1.md ("ok V1a, V2a e V3a", 02/12/2026, 07h46) e proposta_cd07b_datas_impl_v1.md
("U1 e B ok", 02/12/2026, 09h13: so a E1; a E2 fica fora, como desvio registrado; "atualizada" = data de atualizacao
mais de 24 h depois da publicacao).

Modos (na raiz do projeto):
  coletar  [--write]   sem --write: robots.txt, sonda dos prefixos e estimativa (nada e gravado);
                       com --write: coleta com cache e retomada, 1 pedido a cada 5 s, paradas por 429 e por falhas
  avaliar  [--write]   classifica cada noticia, confere com a V-N3' e grava registry/cd07b_datas_v1

E1: primeira captura com status 200 da propria noticia (endereco e endereco final).
  modo prefixo: consulta paginada da CDX por prefixo (host + primeira pasta, ou o host inteiro), filtro status 200,
                e a captura mais antiga de cada endereco e escolhida no computador;
  modo exato:   uma consulta por noticia, igual a da V-N3'.
  A regra que escolhe o modo so muda o numero de pedidos; a conferencia com a V-N3' garante o mesmo resultado.
Classe: confirma (T - D <= 7 dias), tardia, sem_evidencia, incompleta. available_at_evidencia = T + 7 dias.
D2: o script nao le titulos nem textos; as saidas tem so URL, datas, contagens e marcas.
"""
import argparse
import csv
import datetime as dt
import gzip
import hashlib
import json
import math
import os
import re
import signal
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser

VERSAO = "1.0.2"
MARCA_TESTE = "CD07b-DATAS-TESTE"
JANELA = dt.timedelta(days=7)
ANTES = dt.timedelta(days=1)
ATUALIZADA_H = 24                 # U1
MIN_GRUPO = 20                    # noticias por prefixo candidato
NOTICIAS_POR_PAGINA = 1           # O1: usa o prefixo se paginas <= noticias do grupo (1.0.0: paginas * 20)
INTERVALO_S = 5.0
PARALELO = 3                      # R1: pedidos em andamento ao mesmo tempo (inicio espacado de INTERVALO_S)
SONDA_TENTATIVAS = 3              # R1
ETA_JANELA_S = 600                # R1: previsao pelo ritmo dos ultimos 10 min
TIMEOUT_S = 30
TIMEOUT_PAGINA_S = 120
TIMEOUT_SONDA_S = 60
PAUSA_FALHA_S = 10.0
ESPERA_429_S = 600.0
FALHAS_SEGUIDAS_MAX = 5
MAX_INCOMPLETAS = 20
WAYBACK = "https://web.archive.org"

META = "data/text_corpus/staging/cd07b_textos_v5/cd07b_textos_meta.csv"
MANIF = "data/text_corpus/staging/cd07b_textos_v5/cd07b_textos_manifesto.json"
CFG = "config/cd07b_fontes.yaml"
VN3 = "data/text_corpus/registry/cd07b_vn3_v1"
CACHE = "data/text_corpus/staging/cd07b_datas_cache"
SAIDA = "data/text_corpus/registry/cd07b_datas_v1"


class Parada(Exception):
    """Para a execucao com codigo proprio (2 = entrada; 3 = conferencia; 4 = rede; 5 = robots.txt)."""

    def __init__(self, msg, codigo=2):
        super().__init__(msg)
        self.codigo = codigo


def _interromper(signum, frame):
    raise KeyboardInterrupt


def sha_arquivo(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def agora_iso():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def gravar_json(p, obj):
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def parse_iso(s):
    if not s:
        return None
    d = dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)


def parse_ts(ts):
    return dt.datetime.strptime(ts[:14].ljust(14, "0"), "%Y%m%d%H%M%S").replace(tzinfo=dt.timezone.utc)


def host_de(u):
    h = urllib.parse.urlsplit(str(u)).netloc.lower().split("@")[-1].split(":")[0]
    return h[4:] if h.startswith("www.") else h


def chave(u):
    """Endereco normalizado como no urlkey do Wayback: sem esquema, sem www, minusculas, sem barra final."""
    p = urllib.parse.urlsplit(str(u or "").strip())
    return (host_de(u) + urllib.parse.unquote(p.path)).lower().rstrip("/")


def chave_do_urlkey(k):
    """'br,com,fiis)/noticias/x' -> 'fiis.com.br/noticias/x'; None se tiver parametros (?)."""
    if "?" in k or ")" not in k:
        return None
    hp, caminho = k.split(")", 1)
    partes = [x for x in hp.split(",") if x]
    if partes and partes[-1].startswith("www"):
        partes = partes[:-1]
    host = ".".join(reversed(partes)).split(":")[0]
    return (host + urllib.parse.unquote(caminho)).lower().rstrip("/")


def grupo_de(u):
    p = urllib.parse.urlsplit(str(u))
    partes = [x for x in p.path.split("/") if x]
    return host_de(u), (partes[0].lower() if len(partes) > 1 else "")


# ----------------------------------------------------------------------------------------------- populacao
def ler_populacao(root):
    p, pm = os.path.join(root, META), os.path.join(root, MANIF)
    if not (os.path.exists(p) and os.path.exists(pm)):
        raise Parada(f"metadados da v5 nao encontrados: {META}")
    man = json.load(open(pm, encoding="utf-8"))
    sha_meta = sha_arquivo(p)
    if (man.get("outputs_sha256") or {}).get("cd07b_textos_meta.csv") != sha_meta:
        raise Parada("os metadados da v5 nao conferem com o manifesto")
    pop = []
    with open(p, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if r.get("escopo") != "principal" or r.get("janela") != "dentro":
                continue
            d = parse_iso(r.get("data_publicacao_utc"))
            if d is None:
                continue
            u = parse_iso(r.get("data_atualizacao_utc"))
            pop.append({"url": r["url"], "url_final": r.get("url_final") or r["url"], "fonte": r["fonte"],
                        "ano": d.year, "D": d, "origem_data": r.get("data_publicacao_origem", ""),
                        "data_atualizacao_utc": u.isoformat() if u else "",
                        "atualizada_24h": int(bool(u) and (u - d).total_seconds() > ATUALIZADA_H * 3600)})
    if not pop:
        raise Parada("populacao vazia (escopo principal, dentro da janela, com data)")
    if len({chave(x["url"]) for x in pop}) != len(pop):
        raise Parada("ha noticias com o mesmo endereco normalizado")
    return pop, sha_meta


def planejar_grupos(pop):
    """Candidatos a prefixo: host + primeira pasta com >= MIN_GRUPO noticias; o resto de cada host, se >= MIN_GRUPO,
    vira um candidato pelo host inteiro; o que sobra vai para o modo exato."""
    hs = {}
    for x in pop:
        hs.setdefault(grupo_de(x["url"]), []).append(x)
    cands, resto, exatas = [], {}, []
    for (h, s), xs in sorted(hs.items()):
        if s and len(xs) >= MIN_GRUPO:
            cands.append({"prefixo": f"{h}/{s}/", "noticias": xs})
        else:
            resto.setdefault(h, []).extend(xs)
    for h, xs in sorted(resto.items()):
        if len(xs) >= MIN_GRUPO:
            cands.append({"prefixo": f"{h}/", "noticias": xs})
        else:
            exatas.extend(xs)
    return cands, exatas


def usa_prefixo(paginas, n_noticias):
    return paginas is not None and paginas * NOTICIAS_POR_PAGINA <= n_noticias


# ----------------------------------------------------------------------------------------------- rede
class Cliente:
    """Pedidos com inicio espacado (intervalo minimo entre inicios, valido entre threads), cache, gzip, paradas por 429
    e por falhas seguidas. Pode ser usado por ate PARALELO threads ao mesmo tempo."""

    def __init__(self, base, ua, cache_dir=None, intervalo=INTERVALO_S, timeout=TIMEOUT_S, pausa_falha=PAUSA_FALHA_S,
                 espera_429=ESPERA_429_S, log=print):
        self.base, self.ua, self.cache_dir = base.rstrip("/"), ua, cache_dir
        self.intervalo, self.timeout, self.pausa_falha, self.espera_429 = intervalo, timeout, pausa_falha, espera_429
        self.log = log
        self.ultimo = 0.0
        self.falhas_seguidas = 0
        self.n429 = 0
        self.contagem = {"rede": 0, "cache": 0, "falhas": 0, "429": 0, "bytes_rede": 0}
        self.ultima_resposta_s = None
        self.ultimo_erro = ""
        self.pausa_ate = 0.0
        self.parar = threading.Event()
        self._trava = threading.Lock()
        self._local = threading.local()

    def _arq(self, url):
        k = hashlib.sha256(url.encode("utf-8")).hexdigest()
        return os.path.join(self.cache_dir, k[:2], k)

    def tempo_local(self):
        """Tempo da ultima resposta recebida por esta thread."""
        return getattr(self._local, "t", None)

    def _ler_cache(self, url):
        if not self.cache_dir:
            return None
        a = self._arq(url)
        if not os.path.exists(a + ".json"):
            return None
        meta = json.load(open(a + ".json", encoding="utf-8"))
        with gzip.open(a + ".gz", "rb") as f:
            corpo = f.read()
        if hashlib.sha256(corpo).hexdigest() != meta["sha256"]:
            return None
        return meta["status"], corpo

    def _gravar_cache(self, url, status, corpo, tipo):
        if not self.cache_dir:
            return
        a = self._arq(url)
        os.makedirs(os.path.dirname(a), exist_ok=True)
        tmp = f"{a}.gz.tmp{threading.get_ident()}"
        with gzip.open(tmp, "wb") as f:
            f.write(corpo)
        os.replace(tmp, a + ".gz")
        gravar_json(a + ".json", {"url": url, "tipo": tipo, "status": status, "bytes": len(corpo),
                                  "sha256": hashlib.sha256(corpo).hexdigest(), "quando": agora_iso()})

    def _esperar_vez(self):
        """Espera a vez de comecar um pedido: INTERVALO_S depois do inicio anterior (de qualquer thread) e depois de
        uma pausa por 429."""
        while True:
            if self.parar.is_set():
                raise Parada("interrompida", 130)
            with self._trava:
                agora = time.monotonic()
                alvo = max(self.ultimo + self.intervalo, self.pausa_ate)
                if agora >= alvo:
                    self.ultimo = agora
                    return
                falta = alvo - agora
            time.sleep(min(falta, 0.5))

    def _conta(self, chave_, n=1):
        with self._trava:
            self.contagem[chave_] += n

    def get(self, url, tipo, timeout=None, usar_cache=True, cache_so_200=False):
        """(status, corpo) ou None (falha de rede). Parada(4) em 429 repetido ou falhas seguidas."""
        c = self._ler_cache(url) if usar_cache else None
        if c is not None and (c[0] == 200 or not cache_so_200):
            self._conta("cache")
            self._local.t = None
            return c
        for tentativa in range(2):
            self._esperar_vez()
            self._conta("rede")
            t_ini = time.monotonic()
            try:
                req = urllib.request.Request(url, headers={"User-Agent": self.ua, "Accept-Encoding": "gzip"})
                with urllib.request.urlopen(req, timeout=timeout or self.timeout) as r:
                    status, corpo, enc = r.status, r.read(), (r.headers.get("Content-Encoding") or "").lower()
            except urllib.error.HTTPError as e:
                status, corpo, enc = e.code, (e.read() or b""), (e.headers.get("Content-Encoding") or "").lower()
            except (urllib.error.URLError, OSError, ValueError) as e:
                status, corpo, enc = None, str(e).encode(), ""
            self.ultima_resposta_s = self._local.t = round(time.monotonic() - t_ini, 1)
            self._conta("bytes_rede", len(corpo))
            if enc == "gzip" and corpo:
                try:
                    corpo = gzip.decompress(corpo)
                except OSError:
                    status, corpo = None, b"resposta gzip corrompida"
            if status == 429:
                with self._trava:
                    self.n429 += 1
                    self.contagem["429"] += 1
                    segunda = self.n429 >= 2
                    if not segunda:
                        self.pausa_ate = max(self.pausa_ate, time.monotonic() + self.espera_429)
                if segunda:
                    raise Parada("o Wayback respondeu 429 (excesso de pedidos) pela segunda vez; rodada encerrada. "
                                 "Rode de novo mais tarde: o que ja foi coletado fica no cache", 4)
                self.log(f"AVISO: 429 do Wayback; pausa de {self.espera_429:.0f} s para todos os pedidos")
                continue
            if status is None or status >= 500:
                self.ultimo_erro = f"status {status}" if status else corpo[:120].decode("utf-8", errors="replace")
                if tentativa == 0:
                    time.sleep(self.pausa_falha)
                    continue
                with self._trava:
                    self.contagem["falhas"] += 1
                    self.falhas_seguidas += 1
                    demais = self.falhas_seguidas >= FALHAS_SEGUIDAS_MAX
                if demais:
                    raise Parada(f"{FALHAS_SEGUIDAS_MAX} pedidos seguidos falharam (ultimo: {self.ultimo_erro}); "
                                 "rodada encerrada. Rode de novo mais tarde: o que ja foi coletado fica no cache", 4)
                return None
            if status != 200:
                self.ultimo_erro = f"status {status}"
            with self._trava:
                self.falhas_seguidas = 0
            if usar_cache and (status == 200 or not cache_so_200):
                self._gravar_cache(url, status, corpo, tipo)
            return status, corpo
        with self._trava:
            self.contagem["falhas"] += 1
            self.falhas_seguidas += 1
            demais = self.falhas_seguidas >= FALHAS_SEGUIDAS_MAX
        if demais:
            raise Parada(f"pedidos seguidos falharam (ultimo: {self.ultimo_erro}); rodada encerrada", 4)
        return None

    def url_cdx(self, q):
        return f"{self.base}/cdx/search/cdx?{urllib.parse.urlencode(q)}"

    def cdx_exato(self, url):
        """Igual a V-N3': as 5 capturas mais antigas com status 200 do endereco. None = falha."""
        q = {"url": url, "output": "json", "fl": "timestamp,original,statuscode", "filter": "statuscode:200", "limit": "5"}
        r = self.get(self.url_cdx(q), "cdx")
        if r is None:
            return None
        status, corpo = r
        if status != 200:
            return []
        txt = corpo.decode("utf-8", errors="replace").strip()
        if not txt:
            return []
        try:
            linhas = json.loads(txt)
        except ValueError:
            return None
        if not linhas:
            return []
        cab = linhas[0]
        return sorted((dict(zip(cab, l)) for l in linhas[1:]), key=lambda d: d["timestamp"])

    def n_paginas(self, prefixo):
        """(paginas, situacao): situacao 'ok'; 'sem_paginacao' (resposta 4xx: vai para o modo individual); ou 'falha'
        (rede, 5xx ou resposta ilegivel: a sonda e repetida e, se continuar, a coleta para)."""
        q = {"url": prefixo, "matchType": "prefix", "showNumPages": "true"}
        r = self.get(self.url_cdx(q), "sonda", timeout=TIMEOUT_SONDA_S, cache_so_200=True)
        if r is None:
            return None, "falha"
        if r[0] != 200:
            return None, ("sem_paginacao" if 400 <= r[0] < 500 else "falha")
        try:
            return int(r[1].decode("ascii", errors="replace").strip().split()[0]), "ok"
        except (ValueError, IndexError):
            self.ultimo_erro = "resposta da sonda ilegivel"
            return None, "falha"

    def url_pagina(self, prefixo, i):
        return self.url_cdx({"url": prefixo, "matchType": "prefix", "fl": "urlkey,timestamp,statuscode",
                             "filter": "statuscode:200", "page": str(i)})

    def pagina(self, prefixo, i):
        """Linhas (urlkey, timestamp) com status 200 de uma pagina; None = falha."""
        r = self.get(self.url_pagina(prefixo, i), "pagina", timeout=TIMEOUT_PAGINA_S, cache_so_200=True)
        if r is None or r[0] != 200:
            return None
        out = []
        for ln in r[1].decode("utf-8", errors="replace").splitlines():
            p = ln.split()
            if len(p) >= 3 and p[2] == "200" and re.fullmatch(r"\d{14}", p[1]):
                out.append((p[0], p[1]))
        return out


def ua_do_projeto(root):
    import yaml
    p = os.path.join(root, CFG)
    if not os.path.exists(p):
        raise Parada(f"configuracao nao encontrada: {CFG}")
    cfg = yaml.safe_load(open(p, encoding="utf-8"))
    contato = str(cfg.get("contato") or "").strip()
    if not contato:
        raise Parada("a configuracao nao tem contato (campo 'contato'); o user-agent precisa dele")
    return f"CD07b-DATAS/1.0 (+pesquisa academica de doutorado; evidencia de datas; contato: {contato})", sha_arquivo(p)


def conferir_robots(cli):
    r = cli.get(f"{cli.base}/robots.txt", "robots", usar_cache=False)
    if r is None:
        raise Parada("o robots.txt do Wayback nao respondeu; nada foi consultado", 4)
    status, corpo = r
    rp = urllib.robotparser.RobotFileParser()
    if status == 200:
        rp.parse(corpo.decode("utf-8", errors="replace").splitlines())
    elif status in (401, 403):
        raise Parada(f"o robots.txt do Wayback respondeu {status}; tratado como proibicao", 5)
    else:
        rp.parse([])
    if not rp.can_fetch(cli.ua, f"{cli.base}/cdx/search/cdx?url=exemplo.com"):
        raise Parada("o robots.txt do Wayback proibe /cdx/ para este user-agent; nada foi consultado", 5)
    return status


class Progresso:
    def __init__(self, caminho, total, fase="coleta", cli=None, relogio=time.time):
        self.relogio = relogio
        self.caminho, self.total, self.feitos, self.t0, self.ult = caminho, max(total, 1), 0, relogio(), 0.0
        self.pedidos, self.fase, self.cli = 0, fase, cli
        self.hist = []    # (instante, feitos), para a previsao pelo ritmo recente (R1)

    def previsao(self, t):
        """Segundos restantes pelo ritmo dos ultimos ETA_JANELA_S (no minimo 30 s de historico); sem ritmo, None."""
        self.hist.append((t, self.feitos))
        while len(self.hist) > 2 and t - self.hist[1][0] >= ETA_JANELA_S:
            self.hist.pop(0)
        t0, f0 = self.hist[0]
        if t - t0 < 30 or self.feitos <= f0:
            return None
        return (self.total - self.feitos) * (t - t0) / (self.feitos - f0)

    def gravar(self, forcar=False, terminado=False):
        if not self.caminho:
            return
        t = self.relogio()
        if not forcar and not terminado and t - self.ult < 1:
            return
        self.ult = t
        dec = t - self.t0
        eta = self.previsao(t)
        try:
            gravar_json(self.caminho, {"fase": self.fase, "feitos": self.total if terminado else self.feitos,
                                       "total": self.total, "pedidos": self.cli.contagem["rede"] if self.cli else self.pedidos,
                                       "ultima_resposta_s": self.cli.ultima_resposta_s if self.cli else None,
                                       "decorrido_s": round(dec, 1), "eta_s": None if eta is None else round(eta),
                                       "terminado": terminado})
        except OSError:
            pass


# ----------------------------------------------------------------------------------------------- coleta
def executar(cli, tarefas, paralelo=1, ao_terminar=None):
    """Roda as tarefas (funcoes sem argumentos) com ate `paralelo` em andamento e devolve os resultados na ordem das
    tarefas. ao_terminar(i, resultado) roda na thread principal. Uma Parada numa tarefa para tudo."""
    res = [None] * len(tarefas)
    if paralelo <= 1:
        for i, f in enumerate(tarefas):
            res[i] = f()
            if ao_terminar:
                ao_terminar(i, res[i])
        return res
    from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
    ex = ThreadPoolExecutor(max_workers=paralelo)
    try:
        futs = {ex.submit(f): i for i, f in enumerate(tarefas)}
        pend = set(futs)
        while pend:
            prontos, pend = wait(pend, timeout=0.5, return_when=FIRST_COMPLETED)
            for fu in sorted(prontos, key=lambda x: futs[x]):
                i = futs[fu]
                res[i] = fu.result()
                if ao_terminar:
                    ao_terminar(i, res[i])
    except BaseException:
        cli.parar.set()
        ex.shutdown(wait=False, cancel_futures=True)
        raise
    ex.shutdown(wait=True)
    return res


def sondar(cli, pop, prog_caminho=None, log=None, paralelo=1):
    cands, exatas = planejar_grupos(pop)
    prog = Progresso(prog_caminho, len(cands), fase="sonda", cli=cli) if prog_caminho else None
    if prog:
        prog.gravar(forcar=True)

    def uma(c):
        for k in range(1, SONDA_TENTATIVAS + 1):
            pg, sit = cli.n_paginas(c["prefixo"])
            if sit != "falha":
                return pg, sit, k, cli.tempo_local()
        return None, "falha", SONDA_TENTATIVAS, cli.tempo_local()

    feitos = [0]

    def ao_terminar(i, r):
        feitos[0] += 1
        pg, sit, k, t = r
        if log:
            desc = {"ok": f"{pg} paginas", "sem_paginacao": "sem paginacao (resposta 4xx): modo individual",
                    "falha": f"FALHOU ({cli.ultimo_erro})"}[sit]
            quando = "resposta do cache" if t is None else f"resposta em {t} s"
            log(f"sonda {feitos[0]} de {len(cands)}: {cands[i]['prefixo']} -> {desc} ({quando}"
                f"{'' if k == 1 else f'; {k} tentativas'})")
        if prog:
            prog.feitos = feitos[0]
            prog.gravar(forcar=True)

    res = executar(cli, [lambda c=c: uma(c) for c in cands], paralelo, ao_terminar)
    falhas = [c["prefixo"] for c, r in zip(cands, res) if r[1] == "falha"]
    if falhas:
        raise Parada(f"a sonda falhou em {len(falhas)} prefixo(s) depois de {SONDA_TENTATIVAS} tentativas "
                     f"({', '.join(falhas[:5])}; ultimo erro: {cli.ultimo_erro}). Nada foi coletado. Rode 'coletar' de "
                     "novo mais tarde: as sondas que responderam ficam no cache", 4)
    plano = []
    for c, (pg, sit, k, t) in zip(cands, res):
        modo = "prefixo" if usa_prefixo(pg, len(c["noticias"])) else "exato"
        plano.append({"prefixo": c["prefixo"], "noticias": c["noticias"], "paginas": pg, "modo": modo})
    return plano, exatas


def precisa_final(x, prefixo):
    kf = chave(x["url_final"])
    return kf != chave(x["url"]) and not kf.startswith(prefixo.rstrip("/").lower() + "/")


def pedidos_previstos(plano, exatas):
    n = 0
    for g in plano:
        if g["modo"] == "prefixo":
            n += max(g["paginas"], 1) + sum(1 for x in g["noticias"] if precisa_final(x, g["prefixo"]))
        else:
            n += sum(1 + (chave(x["url_final"]) != chave(x["url"])) for x in g["noticias"])
    return n + sum(1 + (chave(x["url_final"]) != chave(x["url"])) for x in exatas)


def e1_exata(cli, x, so_final=False):
    """(t_e1 iso ou '', completo)."""
    urls = [x["url_final"]] if so_final else [x["url"]] + ([x["url_final"]] if chave(x["url_final"]) != chave(x["url"]) else [])
    ts, completo = [], 1
    for u in urls:
        c = cli.cdx_exato(u)
        if c is None:
            completo = 0
            continue
        ts.extend(d["timestamp"] for d in c)
    return (parse_ts(min(ts)).isoformat() if ts else ""), completo


def coletar_tudo(cli, plano, exatas, prog=None, paralelo=1):
    """Devolve {url: {t_e1, modo_e1, completo}} e o horizonte do indice paginado (maior timestamp visto).
    As consultas viram tarefas independentes (paginas de prefixo, enderecos finais e consultas exatas), rodadas com ate
    `paralelo` em andamento; o resultado e montado depois, na ordem do plano, e nao depende da ordem de chegada."""
    tarefas, rot = [], []   # rot: (tipo, indice do grupo, chave, passos)
    for gi, g in enumerate(plano):
        if g["modo"] == "prefixo":
            for i in range(max(g["paginas"], 1)):
                tarefas.append(lambda g=g, i=i: cli.pagina(g["prefixo"], i))
                rot.append(("pagina", gi, i, 1))
            for x in g["noticias"]:
                if precisa_final(x, g["prefixo"]):
                    tarefas.append(lambda x=x: e1_exata(cli, x, so_final=True))
                    rot.append(("final", gi, x["url"], 1))
        else:
            for x in g["noticias"]:
                tarefas.append(lambda x=x: e1_exata(cli, x))
                rot.append(("exata", gi, x["url"], 1 + (chave(x["url_final"]) != chave(x["url"]))))
    for x in exatas:
        tarefas.append(lambda x=x: e1_exata(cli, x))
        rot.append(("exata", None, x["url"], 1 + (chave(x["url_final"]) != chave(x["url"]))))

    def ao_terminar(i, r):
        if prog:
            prog.feitos += rot[i][3]
            prog.pedidos = cli.contagem["rede"]
            prog.gravar()

    saidas = executar(cli, tarefas, paralelo, ao_terminar)
    paginas, finais, exatos = {}, {}, {}
    for (tipo, gi, k, _), r in zip(rot, saidas):
        if tipo == "pagina":
            paginas.setdefault(gi, []).append(r)
        elif tipo == "final":
            finais[k] = r
        else:
            exatos[k] = r
    res, horizonte = {}, ""
    for gi, g in enumerate(plano):
        if g["modo"] == "prefixo":
            alvo = {}
            for x in g["noticias"]:
                alvo.setdefault(chave(x["url"]), []).append(x["url"])
                if not precisa_final(x, g["prefixo"]):
                    alvo.setdefault(chave(x["url_final"]), []).append(x["url"])
            menor, completo = {}, 1
            for linhas in paginas.get(gi, []):
                if linhas is None:
                    completo = 0
                    continue
                for uk, ts in linhas:
                    if ts > horizonte:
                        horizonte = ts
                    k = chave_do_urlkey(uk)
                    if k in alvo:
                        for u in alvo[k]:
                            if u not in menor or ts < menor[u]:
                                menor[u] = ts
            for x in g["noticias"]:
                t, comp = (parse_ts(menor[x["url"]]).isoformat() if x["url"] in menor else ""), completo
                if precisa_final(x, g["prefixo"]):
                    tf, cf = finais[x["url"]]
                    comp = comp and cf
                    if tf and (not t or tf < t):
                        t = tf
                res[x["url"]] = {"t_e1": t, "modo_e1": "prefixo", "completo": int(comp)}
        else:
            for x in g["noticias"]:
                t, comp = exatos[x["url"]]
                res[x["url"]] = {"t_e1": t, "modo_e1": "exato", "completo": comp}
    for x in exatas:
        t, comp = exatos[x["url"]]
        res[x["url"]] = {"t_e1": t, "modo_e1": "exato", "completo": comp}
    return res, horizonte


CAMPOS_COLETA = ["url", "t_e1", "modo_e1", "completo"]


def modo_coletar(a):
    root = a.root
    pop, sha_meta = ler_populacao(root)
    ua, sha_cfg = ua_do_projeto(root)
    base = a.wayback_base or WAYBACK
    cache_dir = os.path.join(root, CACHE) if a.write else None
    cli = Cliente(base, ua, cache_dir, a.intervalo, a.timeout, a.pausa_falha, a.espera_429)
    print(f"Datas {VERSAO} - E1 {'(gravando no cache)' if a.write else '(previa: robots.txt, uma sonda e uma pagina de teste; nada e gravado)'}")
    print(f"Populacao: {len(pop)} noticias do escopo principal da v5")
    print(f"Ritmo: ate {a.paralelo} pedidos em andamento, com inicio espacado de {a.intervalo:g} s; parada em 429 repetido "
          f"ou {FALHAS_SEGUIDAS_MAX} falhas seguidas")
    st = conferir_robots(cli)
    print(f"robots.txt: status {st}; /cdx/ permitido")
    cands0, exatas0 = planejar_grupos(pop)
    n_cand = sum(len(c["noticias"]) for c in cands0)
    print(f"Grupos: {len(cands0)} prefixos candidatos ({n_cand} noticias); {len(exatas0)} noticias em consulta individual", flush=True)
    if not a.write:
        pastas = [c for c in cands0 if c["prefixo"].count("/") > 1] or cands0
        g = max(pastas, key=lambda c: len(c["noticias"]))
        for _k in range(SONDA_TENTATIVAS):
            pg, sit = cli.n_paginas(g["prefixo"])
            if sit != "falha":
                break
        t_sonda = cli.ultima_resposta_s
        if pg is None:
            raise Parada(f"a sonda de teste ({g['prefixo']}) {'falhou' if sit == 'falha' else 'respondeu sem paginacao'} "
                         f"({cli.ultimo_erro}); nada foi gravado", 4)
        print(f"Teste 1: sonda de {g['prefixo']} ({len(g['noticias'])} noticias): {pg} paginas; resposta em {t_sonda} s", flush=True)
        b0 = cli.contagem["bytes_rede"]
        lin = cli.pagina(g["prefixo"], 0)
        t_pag = cli.ultima_resposta_s
        if lin is None:
            raise Parada(f"a pagina de teste ({g['prefixo']}, pagina 0) falhou ({cli.ultimo_erro}); nada foi gravado", 4)
        mb = (cli.contagem["bytes_rede"] - b0) / 1e6
        print(f"Teste 2: pagina 0 de {g['prefixo']}: {len(lin)} capturas com status 200; {mb:.2f} MB transferidos; resposta em {t_pag} s")
        ps = max(a.intervalo, (t_sonda or 0) / max(a.paralelo, 1))
        pp = max(a.intervalo, (t_pag or 0) / max(a.paralelo, 1))
        print(f"Com {a.paralelo} pedidos em andamento: ~{pp:.0f} s por pedido em media")
        print(f"Estimativa da sonda (dentro da coleta): {len(cands0)} perguntas x ~{ps:.0f} s = ~{len(cands0) * ps / 60:.0f} min")
        print(f"Estimativa por pagina de prefixo: ~{pp:.0f} s e ~{mb:.1f} MB. O numero de paginas de cada prefixo so se conhece na "
              f"sonda; pela regra, nunca passa do numero de noticias do grupo. A barra mostra o tempo restante depois da sonda.")
        print(f"Consultas individuais: {len(exatas0)} noticias x ~{ps:.0f} s = ~{len(exatas0) * ps / 60:.0f} min "
              f"(mais as dos prefixos que a sonda mandar para o modo individual)")
        print("PREVIA OK")
        print("Para gravar: acrescente --write")
        return 0
    print(f"Sonda: {len(cands0)} prefixos, ate {a.paralelo} perguntas em andamento, inicio espacado de {a.intervalo:g} s",
          flush=True)
    plano, exatas = sondar(cli, pop, a.progresso, log=lambda m: print(m, flush=True), paralelo=a.paralelo)
    falhou = [g for g in plano if g["paginas"] is None]
    if len(falhou) > len(plano) / 2:
        raise Parada(f"{len(falhou)} de {len(plano)} prefixos sem paginacao (resposta 4xx); rode de novo mais tarde "
                     "(as respostas ja recebidas ficam no cache)", 4)
    n_pref = sum(len(g["noticias"]) for g in plano if g["modo"] == "prefixo")
    pags = sum(max(g["paginas"], 1) for g in plano if g["modo"] == "prefixo")
    total = pedidos_previstos(plano, exatas)
    print(f"Sonda: {len(falhou)} prefixos sem paginacao (resposta 4xx; vao para o modo individual)")
    print(f"Plano: {sum(1 for g in plano if g['modo'] == 'prefixo')} prefixos ({n_pref} noticias, {pags} paginas); "
          f"{len(pop) - n_pref} noticias em consulta individual; ~{total} pedidos")
    for g in sorted(plano, key=lambda g: -len(g["noticias"])):
        print(f"  {g['prefixo']:<42} {len(g['noticias']):>6} noticias  paginas {g['paginas'] if g['paginas'] is not None else '-':>4}  {g['modo']}", flush=True)
    os.makedirs(cache_dir, exist_ok=True)
    prog = Progresso(a.progresso, total, fase="coleta", cli=cli)
    try:
        res, horizonte = coletar_tudo(cli, plano, exatas, prog, paralelo=a.paralelo)
    except KeyboardInterrupt:
        print("\nINTERROMPIDA; rode de novo para continuar (o cache e reaproveitado)")
        return 130
    incompletas = sum(1 for r in res.values() if not r["completo"])
    tmp = os.path.join(cache_dir, "coleta_resultado.csv.tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS_COLETA)
        w.writeheader()
        for x in pop:
            w.writerow({"url": x["url"], **res[x["url"]]})
    os.replace(tmp, os.path.join(cache_dir, "coleta_resultado.csv"))
    gravar_json(os.path.join(cache_dir, "coleta_estado.json"), {
        "versao": VERSAO, "fim": agora_iso(), "noticias": len(pop), "incompletas": incompletas,
        "pedidos": cli.contagem, "robots_status": st, "wayback": base, "intervalo_s": a.intervalo, "paralelo": a.paralelo,
        "sha256_meta_v5": sha_meta, "sha256_config": sha_cfg, "horizonte_indice_paginado": horizonte,
        "plano": [{"prefixo": g["prefixo"], "noticias": len(g["noticias"]), "paginas": g["paginas"], "modo": g["modo"]}
                  for g in plano],
        "noticias_modo_exato_fora_dos_prefixos": len(exatas)})
    prog.gravar(terminado=True)
    print(f"Coleta concluida: {len(pop)} noticias, {incompletas} incompletas; pedidos: {cli.contagem['rede']} na rede, "
          f"{cli.contagem['cache']} do cache, {cli.contagem['falhas']} falhas, {cli.contagem['429']} respostas 429; "
          f"{cli.contagem['bytes_rede'] / 1e6:.0f} MB")
    if incompletas:
        print("Ha noticias incompletas (pedido que falhou): rode 'coletar' de novo para tentar completar.")
    print("COLETA: CONCLUIDA")
    return 0


# ----------------------------------------------------------------------------------------------- avaliacao
def classificar(D, t_e1, completo):
    T = parse_iso(t_e1) if t_e1 else None
    if T is None:
        classe = "sem_evidencia" if int(completo) else "incompleta"
    elif T - D <= JANELA:
        classe = "confirma"
    else:
        classe = "tardia"
    return {"classe": classe, "T": T,
            "delta_horas": "" if T is None else f"{(T - D).total_seconds() / 3600:.1f}",
            "anterior": int(T is not None and T < D - ANTES),
            "available_at_evidencia_utc": "" if T is None else (T + JANELA).isoformat()}


def conferir_vn3(root, linhas_por_url, horizonte):
    """Compara a E1 com a gravada na V-N3' para as noticias da amostra que estao na populacao."""
    d = os.path.join(root, VN3)
    pc, pm = os.path.join(d, "cd07b_vn3.csv"), os.path.join(d, "cd07b_vn3_manifesto.json")
    if not (os.path.exists(pc) and os.path.exists(pm)):
        raise Parada(f"a V-N3' gravada nao foi encontrada ({VN3})")
    man = json.load(open(pm, encoding="utf-8"))
    if sha_arquivo(pc) != man["sha256"]["cd07b_vn3.csv"]:
        raise Parada("a tabela da V-N3' nao confere com o manifesto")
    iguais, diferentes, lag, fora, incompl = 0, [], [], 0, 0
    for r in csv.DictReader(open(pc, encoding="utf-8", newline="")):
        l = linhas_por_url.get(r["url"])
        if l is None:
            fora += 1
            continue
        if str(l["completo"]) != "1":
            incompl += 1
            continue
        a, b = r["t_e1"] or "", l["t_e1"] or ""
        if a == b:
            iguais += 1
        elif a and horizonte and parse_iso(a) > parse_ts(horizonte) and l["modo_e1"] == "prefixo":
            lag.append((r["url"], a, b))   # captura depois do horizonte do indice paginado
        else:
            diferentes.append((r["url"], a, b, l["modo_e1"]))
    return {"comparadas": iguais + len(diferentes) + len(lag), "iguais": iguais, "diferentes": diferentes,
            "depois_do_horizonte": lag, "fora_da_populacao": fora, "incompletas": incompl, "sha256_vn3": man["sha256"]["cd07b_vn3.csv"]}


def modo_avaliar(a):
    root = a.root
    pop, sha_meta = ler_populacao(root)
    pc, pe = os.path.join(root, CACHE, "coleta_resultado.csv"), os.path.join(root, CACHE, "coleta_estado.json")
    if not (os.path.exists(pc) and os.path.exists(pe)):
        raise Parada("a coleta ainda nao terminou (rode 'coletar --write')")
    est = json.load(open(pe, encoding="utf-8"))
    if est["sha256_meta_v5"] != sha_meta:
        raise Parada("a coleta e de outros metadados")
    res = {r["url"]: r for r in csv.DictReader(open(pc, encoding="utf-8", newline=""))}
    faltam = [x["url"] for x in pop if x["url"] not in res]
    if faltam:
        raise Parada(f"{len(faltam)} noticias sem resultado de coleta")
    linhas = []
    for x in pop:
        r = res[x["url"]]
        c = classificar(x["D"], r["t_e1"], r["completo"])
        linhas.append({"url": x["url"], "fonte": x["fonte"], "ano": x["ano"], "data_declarada_utc": x["D"].isoformat(),
                       "origem_data": x["origem_data"], "data_atualizacao_utc": x["data_atualizacao_utc"],
                       "atualizada_24h": x["atualizada_24h"], "t_e1": r["t_e1"], "modo_e1": r["modo_e1"],
                       "classe": c["classe"], "delta_horas": c["delta_horas"], "anterior": c["anterior"],
                       "available_at_declarada_utc": (x["D"] + JANELA).isoformat(),
                       "available_at_evidencia_utc": c["available_at_evidencia_utc"], "completo": r["completo"]})
    cont = {k: sum(1 for l in linhas if l["classe"] == k) for k in ("confirma", "tardia", "sem_evidencia", "incompleta")}
    if cont["incompleta"] > MAX_INCOMPLETAS:
        raise Parada(f"{cont['incompleta']} noticias incompletas (limite {MAX_INCOMPLETAS}); rode 'coletar' de novo")
    por_url = {l["url"]: l for l in linhas}
    conf = conferir_vn3(root, por_url, est.get("horizonte_indice_paginado", ""))
    com_ev = cont["confirma"] + cont["tardia"]
    deltas = sorted(float(l["delta_horas"]) for l in linhas if l["delta_horas"])

    def q(v, f):
        return "-" if not v else f"{v[min(len(v) - 1, int(f * (len(v) - 1) + 0.5))] / 24:.1f} d"

    porf, porano = {}, {}
    for l in linhas:
        for chv, dic in ((l["fonte"], porf), (l["ano"], porano)):
            d = dic.setdefault(chv, {"chave": chv, "n": 0, "confirma": 0, "tardia": 0, "sem_evidencia": 0,
                                     "incompleta": 0, "anterior": 0, "atualizada_24h": 0})
            d["n"] += 1
            d[l["classe"]] += 1
            d["anterior"] += l["anterior"]
            d["atualizada_24h"] += l["atualizada_24h"]
    n = len(linhas)
    res_txt = [
        f"Datas {VERSAO} - E1 para o escopo principal da v5 (V1a e opcao B: so a E1)",
        f"Noticias: {n}; coleta terminada em {est['fim']}; horizonte do indice paginado: {est.get('horizonte_indice_paginado') or '-'}",
        f"Classes: confirma {cont['confirma']} ({cont['confirma'] / n:.1%}), tardia {cont['tardia']} ({cont['tardia'] / n:.1%}), "
        f"sem evidencia {cont['sem_evidencia']} ({cont['sem_evidencia'] / n:.1%}), incompleta {cont['incompleta']}",
        f"Com evidencia (entram na analise principal): {com_ev} ({com_ev / n:.1%})",
        f"T - data declarada: mediana {q(deltas, 0.5)}, p10 {q(deltas, 0.1)}, p90 {q(deltas, 0.9)}",
        f"Evidencia mais de 1 dia antes da data declarada: {sum(l['anterior'] for l in linhas)}",
        f"Atualizadas mais de 24 h depois da publicacao (U1): {sum(l['atualizada_24h'] for l in linhas)}",
        f"Modo da E1: prefixo {sum(1 for l in linhas if l['modo_e1'] == 'prefixo')}, exato {sum(1 for l in linhas if l['modo_e1'] == 'exato')}",
        f"Conferencia com a V-N3' ({conf['comparadas']} noticias da amostra na populacao): iguais {conf['iguais']}, "
        f"diferentes {len(conf['diferentes'])}, explicadas pelo horizonte do indice {len(conf['depois_do_horizonte'])}",
        f"Pedidos da coleta: {est['pedidos']}",
    ]
    print("\n".join(res_txt))
    print("Por fonte (n, confirma, tardia, sem evidencia, incompleta):")
    for d in sorted(porf.values(), key=lambda d: -d["n"]):
        print(f"  {d['chave']:<20} {d['n']:>6} {d['confirma']:>6} {d['tardia']:>6} {d['sem_evidencia']:>6} {d['incompleta']:>4}")
    for u, va, vb in conf["depois_do_horizonte"]:
        print(f"  horizonte: {u}  V-N3' {va}  agora {vb or '-'}")
    if conf["diferentes"]:
        print("DIFERENCAS NA CONFERENCIA COM A V-N3' (url; V-N3'; agora; modo):")
        for u, va, vb, md in conf["diferentes"]:
            print(f"  {u}  {va or '-'}  {vb or '-'}  {md}")
        raise Parada(f"{len(conf['diferentes'])} noticias da amostra da V-N3' com E1 diferente; nada foi gravado", 3)
    if conf["comparadas"] == 0:
        raise Parada("nenhuma noticia da amostra da V-N3' na populacao; a conferencia nao pode ser feita", 3)
    if not a.write:
        print("Para gravar: acrescente --write")
        return 0
    dest = os.path.join(root, SAIDA)
    if os.path.exists(dest):
        raise Parada(f"{SAIDA} ja existe; nada foi gravado")
    tmp = dest + ".tmp_" + str(os.getpid())
    os.makedirs(tmp)
    with open(os.path.join(tmp, "cd07b_datas.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0].keys()))
        w.writeheader()
        w.writerows(linhas)
    campos = ["chave", "n", "confirma", "tardia", "sem_evidencia", "incompleta", "anterior", "atualizada_24h"]
    for nome, dic in (("cd07b_datas_por_fonte.csv", porf), ("cd07b_datas_por_ano.csv", porano)):
        with open(os.path.join(tmp, nome), "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=campos)
            w.writeheader()
            w.writerows(sorted(dic.values(), key=lambda d: str(d["chave"])))
    with open(os.path.join(tmp, "cd07b_datas_resumo.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(res_txt) + "\n")
    nomes = ("cd07b_datas.csv", "cd07b_datas_por_fonte.csv", "cd07b_datas_por_ano.csv", "cd07b_datas_resumo.txt")
    man = {"etapa": "CD07b datas (E1)", "versao": VERSAO, "sha256_script": sha_arquivo(os.path.abspath(__file__)),
           "quando": agora_iso(), "decisoes": {"V1a_V2a_V3a": "02/12/2026 07h46", "U1_e_B": "02/12/2026 09h13"},
           "parametros": {"janela_dias": 7, "atualizada_h": ATUALIZADA_H, "min_grupo": MIN_GRUPO,
                          "noticias_por_pagina": NOTICIAS_POR_PAGINA, "max_incompletas": MAX_INCOMPLETAS},
           "classes": cont, "conferencia_vn3": {k: (v if not isinstance(v, list) else len(v)) for k, v in conf.items()},
           "entrada": {"meta_v5": META, "sha256_meta_v5": sha_meta, "coleta": est},
           "sha256": {nm: sha_arquivo(os.path.join(tmp, nm)) for nm in nomes}}
    gravar_json(os.path.join(tmp, "cd07b_datas_manifesto.json"), man)
    os.rename(tmp, dest)
    print(f"Gravado em {SAIDA}")
    return 0


# ----------------------------------------------------------------------------------------------- self-test
def self_test():
    import http.server
    import io
    import contextlib
    import random
    import shutil
    import socketserver
    import subprocess
    falhas, n = [], [0]

    def ok(c, nome):
        n[0] += 1
        print(("ok    " if c else "FALHA ") + nome)
        if not c:
            falhas.append(nome)

    # 1. funcoes puras
    ok(chave("https://www.Fiis.com.br/noticias/x/") == chave("http://fiis.com.br/noticias/x") == "fiis.com.br/noticias/x",
       "chave: sem esquema, sem www, minusculas, sem barra final")
    ok(chave("https://a.com.br/not%C3%ADcia-x/") == "a.com.br/notícia-x", "chave: decodifica %XX")
    ok(chave_do_urlkey("br,com,fiis)/noticias/x") == "fiis.com.br/noticias/x", "urlkey -> chave")
    ok(chave_do_urlkey("br,com,fiis,www)/noticias/x") == "fiis.com.br/noticias/x", "urlkey com www -> chave")
    ok(chave_do_urlkey("br,com,fiis)/noticias/x?utm=1") is None, "urlkey com parametros fica de fora")
    ok(chave_do_urlkey("br,com,uai,mercadohoje)/2026/05/x") == "mercadohoje.uai.com.br/2026/05/x", "urlkey de subdominio")
    ok(grupo_de("https://www.fiis.com.br/noticias/x/") == ("fiis.com.br", "noticias") and grupo_de("https://m.com.br/x/") == ("m.com.br", ""),
       "grupo: host + primeira pasta; raiz sem pasta")
    ok(usa_prefixo(100, 100) and not usa_prefixo(101, 100) and not usa_prefixo(None, 100), "regra O1: paginas <= noticias")
    D = dt.datetime(2024, 5, 1, 12, tzinfo=dt.timezone.utc)
    c1 = classificar(D, (D + dt.timedelta(days=7)).isoformat(), 1)
    c2 = classificar(D, (D + dt.timedelta(days=7, seconds=1)).isoformat(), 1)
    c3 = classificar(D, "", 1)
    c4 = classificar(D, "", 0)
    c5 = classificar(D, (D - dt.timedelta(days=2)).isoformat(), 1)
    c6 = classificar(D, (D - dt.timedelta(hours=12)).isoformat(), 1)
    ok(c1["classe"] == "confirma" and c2["classe"] == "tardia" and c3["classe"] == "sem_evidencia"
       and c4["classe"] == "incompleta" and c5["classe"] == "confirma" and c5["anterior"] == 1 and c1["anterior"] == 0
       and c6["anterior"] == 0,
       "classes: 7 dias confirma, 7 dias + 1 s tardia, sem e incompleta, anterior")
    ok(c2["available_at_evidencia_utc"] == (D + dt.timedelta(days=14, seconds=1)).isoformat() and c3["available_at_evidencia_utc"] == "",
       "available_at_evidencia = T + 7 dias")

    # 2. projeto sintetico
    tmp = tempfile.mkdtemp(prefix="datas_teste_")
    root = os.path.join(tmp, "proj")
    for d in (os.path.dirname(META), "config", VN3):
        os.makedirs(os.path.join(root, d))
    rng = random.Random(11)
    linhas = []
    # fa: 60 noticias em /noticias/ (prefixo); fb: 45 na raiz (prefixo pelo host); fc: 30 na raiz (muitas paginas -> exato);
    # fd: 5 em /artigos/ (grupo pequeno -> exato); fe: 25 em /blog/ com o servidor sem paginacao (400 -> exato)
    tam = {"fa": 60, "fb": 45, "fc": 30, "fd": 5, "fe": 25}
    for f, k in tam.items():
        for i in range(k):
            d = dt.datetime(2019 + i % 7, 1 + i % 12, 1 + i % 27, 10, 0, tzinfo=dt.timezone.utc)
            pasta = {"fa": "noticias/", "fe": "blog/", "fd": "artigos/"}.get(f, "")
            u = f"https://www.{f}.com.br/{pasta}noticia-{f}-{i}/"
            uf = u
            if f == "fa" and i == 5:
                uf = f"https://www.{f}.com.br/outra-pasta/noticia-{f}-{i}-nova/"   # endereco final fora do prefixo
            if f == "fc" and i == 1:
                uf = f"https://www.{f}.com.br/movida-{i}/"                          # endereco final no modo exato
            atual = (d + dt.timedelta(hours=30)).isoformat() if i % 4 == 0 else ((d + dt.timedelta(hours=2)).isoformat() if i % 4 == 1 else "")
            linhas.append({"url": u, "url_final": uf, "fonte": f, "dominio": f"www.{f}.com.br", "escopo": "principal",
                           "janela": "dentro", "data_publicacao_utc": d.isoformat(), "data_publicacao_origem": "api_wp",
                           "data_atualizacao_utc": atual})
    for i in range(10):
        linhas.append({"url": f"https://www.fa.com.br/noticias/video-{i}/", "url_final": "", "fonte": "fa",
                       "dominio": "www.fa.com.br", "escopo": "video", "janela": "dentro",
                       "data_publicacao_utc": "2023-01-01T00:00:00+00:00", "data_publicacao_origem": "api_wp",
                       "data_atualizacao_utc": ""})
    pmeta = os.path.join(root, META)
    with open(pmeta, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0].keys()))
        w.writeheader()
        w.writerows(linhas)
    gravar_json(os.path.join(root, MANIF), {"outputs_sha256": {"cd07b_textos_meta.csv": sha_arquivo(pmeta)}})
    with open(os.path.join(root, CFG), "w", encoding="utf-8") as f:
        f.write('versao_config: 5\ncontato: "<e-mail removido>"\nfontes: []\n')

    # capturas do Wayback simulado: por noticia, varias capturas e status; variantes http/www/barra; parametros
    caps = []   # (urlkey, timestamp, status)
    esperado = {}
    pop_t, _ = ler_populacao(root)
    for j, x in enumerate(pop_t):
        D = x["D"]
        caso = j % 5
        k = chave(x["url"])
        h, caminho = k.split("/", 1)
        uk = ",".join(reversed(h.split("."))) + ")/" + caminho
        if caso == 0:      # confirma: 301 antes, 200 depois de 2 dias
            caps += [(uk, (D + dt.timedelta(hours=1)).strftime("%Y%m%d%H%M%S"), "301"),
                     (uk, (D + dt.timedelta(days=2)).strftime("%Y%m%d%H%M%S"), "200"),
                     (uk, (D + dt.timedelta(days=90)).strftime("%Y%m%d%H%M%S"), "200")]
            esperado[x["url"]] = D + dt.timedelta(days=2)
        elif caso == 1:    # tardia: 40 dias; e uma versao com parametros mais antiga, que nao conta
            caps += [(uk + "?utm_source=x", (D + dt.timedelta(days=1)).strftime("%Y%m%d%H%M%S"), "200"),
                     (uk, (D + dt.timedelta(days=40)).strftime("%Y%m%d%H%M%S"), "200")]
            esperado[x["url"]] = D + dt.timedelta(days=40)
        elif caso == 2:    # sem evidencia (so 404)
            caps += [(uk, (D + dt.timedelta(days=5)).strftime("%Y%m%d%H%M%S"), "404")]
            esperado[x["url"]] = None
        elif caso == 3:    # anterior
            caps += [(uk, (D - dt.timedelta(days=3)).strftime("%Y%m%d%H%M%S"), "200")]
            esperado[x["url"]] = D - dt.timedelta(days=3)
        else:              # nada
            esperado[x["url"]] = None
        if chave(x["url_final"]) != k:   # endereco final com captura mais antiga
            kf = chave(x["url_final"])
            hf, cf = kf.split("/", 1)
            caps.append((",".join(reversed(hf.split("."))) + ")/" + cf, (D + dt.timedelta(hours=5)).strftime("%Y%m%d%H%M%S"), "200"))
            esperado[x["url"]] = min(t for t in (esperado[x["url"]], D + dt.timedelta(hours=5)) if t is not None)
    for i in range(100):   # outras paginas do site fb (lixo do prefixo pelo host)
        caps.append((f"br,com,fb)/tag/t{i}", "20200101000000", "200"))
    for i in range(7000):  # o site fc tem muitas linhas: mais paginas que noticias -> modo exato
        caps.append((f"br,com,fc)/arquivo/a{i}", "20200101000000", "200"))
    caps.sort()
    LINHAS_PAG = 200
    srv_st = {"n": 0, "t": [], "falhar": False, "429": 0, "robots": "allow", "gzip": True, "paginas_pedidas": 0,
              "atraso": 0.0, "em_andamento": 0, "max_em_andamento": 0, "sonda_falha": {}, "sondas": 0}
    trava_srv = threading.Lock()

    def surt_q(u):
        k = chave(u if "://" in u else "http://" + u)
        h, _, c = k.partition("/")
        return ",".join(reversed(h.split("."))) + ")/" + c

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def responde(self, status, corpo):
            self.send_response(status)
            if srv_st["gzip"] and corpo and "gzip" in (self.headers.get("Accept-Encoding") or ""):
                corpo = gzip.compress(corpo)
                self.send_header("Content-Encoding", "gzip")
            self.end_headers()
            self.wfile.write(corpo)

        def do_GET(self):
            with trava_srv:
                srv_st["em_andamento"] += 1
                srv_st["max_em_andamento"] = max(srv_st["max_em_andamento"], srv_st["em_andamento"])
            try:
                if srv_st["atraso"]:
                    time.sleep(srv_st["atraso"])
                return self.do_GET2()
            finally:
                with trava_srv:
                    srv_st["em_andamento"] -= 1

        def do_GET2(self):
            with trava_srv:
                srv_st["n"] += 1
                srv_st["t"].append(time.monotonic())
            if srv_st["falhar"]:
                return self.responde(500, b"")
            if srv_st["429"] > 0:
                srv_st["429"] -= 1
                return self.responde(429, b"")
            u = urllib.parse.urlsplit(self.path)
            if u.path == "/robots.txt":
                return self.responde(200, {"allow": b"User-agent: *\nDisallow: /save/\n",
                                           "nocdx": b"User-agent: *\nDisallow: /cdx/\n"}[srv_st["robots"]])
            if u.path != "/cdx/search/cdx":
                return self.responde(404, b"")
            q = dict(urllib.parse.parse_qsl(u.query))
            if q.get("matchType") == "prefix":
                if q["url"].startswith("fe.com.br"):
                    return self.responde(400, b"pagination not supported")
                pre = surt_q(q["url"]).rstrip("/") + "/"
                sel = [c for c in caps if c[0].startswith(pre) or c[0] + "/" == pre]
                pags = [sel[i:i + LINHAS_PAG] for i in range(0, len(sel), LINHAS_PAG)] or [[]]
                if q.get("showNumPages") == "true":
                    with trava_srv:
                        srv_st["sondas"] += 1
                        nf = srv_st["sonda_falha"].get(q["url"], 0)
                        if nf:
                            srv_st["sonda_falha"][q["url"]] = nf - 1
                    if nf:
                        return self.responde(500, b"")
                    return self.responde(200, f"{len(pags)}\n".encode())
                srv_st["paginas_pedidas"] += 1
                pg = pags[int(q["page"])] if int(q["page"]) < len(pags) else []   # ignora o filtro: o script confere o status
                return self.responde(200, "".join(f"{a} {b} {c}\n" for a, b, c in pg).encode())
            alvo = surt_q(q["url"])
            lst = sorted(c for c in caps if c[0] == alvo and (q.get("filter") != "statuscode:200" or c[2] == "200"))
            lst = lst[: int(q.get("limit", "1000"))]
            corpo = json.dumps([["timestamp", "original", "statuscode"]] + [[c[1], q["url"], c[2]] for c in lst]) if lst else "[]"
            return self.responde(200, corpo.encode())

    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    rapido = ["--intervalo", "0.02", "--timeout", "3", "--pausa-falha", "0.02", "--espera-429", "0.2",
              "--wayback-base", base, "--root", root]

    def roda(*args):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try:
                rc = main(list(args))
            except SystemExit as e:
                rc = e.code
        return rc, buf.getvalue()

    pop, _ = ler_populacao(root)
    ok(len(pop) == 165 and all(x["fonte"] in tam for x in pop), "populacao: so o principal dentro da janela (165)")
    ok(sum(x["atualizada_24h"] for x in pop) == sum(1 for x in pop if int(x["url"].split("-")[-1].strip("/")) % 4 == 0),
       "U1: atualizada so com mais de 24 h (2 h nao conta)")
    cands, exatas = planejar_grupos(pop)
    ok(sorted(c["prefixo"] for c in cands) == ["fa.com.br/noticias/", "fb.com.br/", "fc.com.br/", "fe.com.br/blog/"]
       and len(exatas) == 5, "grupos: pasta, host da raiz e sobra pequena no modo exato")

    # 3. previa
    srv_st["robots"] = "nocdx"
    n0 = srv_st["n"]
    rc, out = roda("coletar", *rapido)
    ok(rc == 5 and srv_st["n"] - n0 == 1, "robots.txt proibindo /cdx/: para antes de qualquer consulta")
    srv_st["robots"] = "allow"
    n0 = srv_st["n"]
    rc, out = roda("coletar", *rapido)
    ok(rc == 0 and "PREVIA OK" in out and not os.path.exists(os.path.join(root, CACHE)), "previa: nada gravado")
    ok(srv_st["n"] - n0 == 3, f"previa O1: so 3 pedidos (robots.txt, sonda e pagina de teste); foram {srv_st['n'] - n0}")
    ok(re.search(r"^Teste 1: sonda de fa\.com\.br/noticias/ \(60 noticias\): \d+ paginas; resposta em [\d.]+ s$", out, re.M) is not None
       and re.search(r"^Teste 2: pagina 0 de fa\.com\.br/noticias/: \d+ capturas com status 200; [\d.]+ MB", out, re.M) is not None,
       "previa: sonda e pagina de teste do maior prefixo de pasta, com tempo e tamanho")
    ok("Estimativa da sonda (dentro da coleta): 4 perguntas" in out and "Consultas individuais: 5 noticias" in out,
       "previa: estimativas da sonda e das consultas individuais")
    ok("sonda 1 de" not in out, "previa: nao sonda os 48 prefixos")
    rc, out = roda("coletar", "--root", root, "--wayback-base", "http://127.0.0.1:9", "--intervalo", "0.01",
                   "--timeout", "1", "--pausa-falha", "0.01")
    ok(rc == 4, "Wayback inacessivel: para com codigo 4")

    # 4. coleta: prefixo = exato
    srv_st["t"] = []
    srv_st["429"] = 1
    prog = os.path.join(tmp, "prog.json")
    rc, out = roda("coletar", *rapido, "--write", "--progresso", prog)
    ok(rc == 0 and "COLETA: CONCLUIDA" in out and "1 respostas 429" in out, "coleta completa, com uma pausa de 429")
    difs = [b - a for a, b in zip(srv_st["t"], srv_st["t"][1:])]
    ok(difs and max(difs) >= 0.15, f"429: pausa para todos os pedidos (maior intervalo {max(difs):.3f} s; pausa 0,2 s)")
    sd = sorted(difs)
    ok(sd and sum(sd) / len(sd) >= 0.018 and sd[len(sd) // 10] >= 0.01,
       f"ritmo respeitado (media {sum(sd) / len(sd):.3f} s; p10 {sd[len(sd) // 10]:.3f} s; pedido 0,02 s)")
    pj = json.load(open(prog, encoding="utf-8"))
    ok(pj["terminado"] and pj["feitos"] == pj["total"] and pj["fase"] == "coleta", "progresso chega ao fim")
    ok(len(re.findall(r"^sonda \d+ de 4: \S+ -> .* \(resposta em [\d.]+ s\)$", out, re.M)) == 4,
       "coleta: uma linha por prefixo na sonda, com o tempo da resposta")
    ok(re.search(r"fa\.com\.br/noticias/\s+60 noticias\s+paginas\s+\d+\s+prefixo", out) is not None
       and re.search(r"fb\.com\.br/\s+45 noticias\s+paginas\s+\d+\s+prefixo", out) is not None
       and re.search(r"fc\.com\.br/\s+30 noticias\s+paginas\s+36\s+exato", out) is not None
       and re.search(r"fe\.com\.br/blog/\s+25 noticias\s+paginas\s+-\s+exato", out) is not None,
       "coleta: plano com prefixo, individual por paginas demais (36 > 30) e individual sem paginacao")
    res = {r["url"]: r for r in csv.DictReader(open(os.path.join(root, CACHE, "coleta_resultado.csv"), encoding="utf-8"))}
    certo = all((parse_iso(res[u]["t_e1"]) if res[u]["t_e1"] else None) == e for u, e in esperado.items())
    ok(certo, "E1 certa em todas as noticias (301 antes, versao com parametros, 404, anterior, endereco final)")
    ok({r["modo_e1"] for u, r in res.items() if u.startswith("https://www.fa.") or u.startswith("https://www.fb.")} == {"prefixo"}
       and {r["modo_e1"] for u, r in res.items() if u.startswith("https://www.fc.")} == {"exato"}
       and {r["modo_e1"] for u, r in res.items() if u.startswith("https://www.fe.")} == {"exato"},
       "modo por grupo como planejado")
    # mesmo resultado se tudo fosse exato
    cli = Cliente(base, "teste", None, 0.0, 3, 0.01, 0.1, log=lambda *a: None)
    ok(all(e1_exata(cli, x)[0] == res[x["url"]]["t_e1"] for x in pop), "modo prefixo = modo exato em todas as noticias")
    est = json.load(open(os.path.join(root, CACHE, "coleta_estado.json"), encoding="utf-8"))
    ok(est["horizonte_indice_paginado"] == max(c[1] for c in caps if c[2] == "200" and (c[0].startswith("br,com,fa)/noticias/") or c[0].startswith("br,com,fb)/"))),
       "horizonte = maior timestamp visto nas paginas")
    n1 = srv_st["n"]
    rc, out = roda("coletar", *rapido, "--write")
    ok(rc == 0 and srv_st["n"] - n1 == 2,
       "rodar de novo reaproveita o cache (so o robots.txt e a sonda sem paginacao, que nao e guardada, vao a rede)")
    srv_st["gzip"] = False
    shutil.rmtree(os.path.join(root, CACHE))
    rc, out = roda("coletar", *rapido, "--write")
    res2 = {r["url"]: r for r in csv.DictReader(open(os.path.join(root, CACHE, "coleta_resultado.csv"), encoding="utf-8"))}
    ok(rc == 0 and res2 == res, "sem gzip: mesmo resultado")
    srv_st["gzip"] = True

    # 5. avaliacao e conferencia com a V-N3'
    am = [x for j, x in enumerate(pop) if j % 3 == 0][:40]
    vrows = [{"id": f"N{i:03d}", "url": x["url"], "t_e1": res[x["url"]]["t_e1"]} for i, x in enumerate(am)]
    vrows.append({"id": "N999", "url": "https://www.zz.com.br/fora/", "t_e1": ""})   # fora da populacao (secundario)

    def grava_vn3(rows):
        p = os.path.join(root, VN3, "cd07b_vn3.csv")
        with open(p, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["id", "url", "t_e1"])
            w.writeheader()
            w.writerows(rows)
        gravar_json(os.path.join(root, VN3, "cd07b_vn3_manifesto.json"), {"sha256": {"cd07b_vn3.csv": sha_arquivo(p)}})

    grava_vn3(vrows)
    rc, out = roda("avaliar", "--root", root)
    ok(rc == 0 and "Para gravar" in out and "iguais 40, diferentes 0" in out, "avaliar: conferencia 40 de 40 iguais")
    ok(not os.path.exists(os.path.join(root, SAIDA)), "avaliar sem --write nao grava")
    k_conf = sum(1 for x in pop if esperado[x["url"]] is not None and esperado[x["url"]] - x["D"] <= JANELA)
    ok(f"confirma {k_conf} " in out, f"contagem de confirma ({k_conf})")
    ruim = [dict(r) for r in vrows]
    ruim[0]["t_e1"] = "2001-01-01T00:00:00+00:00"
    grava_vn3(ruim)
    rc, out = roda("avaliar", "--root", root, "--write")
    ok(rc == 3 and "DIFERENCAS" in out and not os.path.exists(os.path.join(root, SAIDA)), "conferencia com diferenca: para (3) e nao grava")
    lagr = [dict(r) for r in vrows]
    xp = next(x for x in am if res[x["url"]]["modo_e1"] == "prefixo" and not res[x["url"]]["t_e1"])
    i_lag = next(i for i, r in enumerate(lagr) if r["url"] == xp["url"])
    lagr[i_lag]["t_e1"] = "2099-01-01T00:00:00+00:00"
    grava_vn3(lagr)
    rc, out = roda("avaliar", "--root", root)
    ok(rc == 0 and "explicadas pelo horizonte do indice 1" in out, "captura depois do horizonte do indice: listada, nao reprova")
    grava_vn3(vrows)
    rc, out = roda("avaliar", "--root", root, "--write")
    ok(rc == 0 and os.path.exists(os.path.join(root, SAIDA, "cd07b_datas_manifesto.json")), "avaliar --write grava")
    rows = list(csv.DictReader(open(os.path.join(root, SAIDA, "cd07b_datas.csv"), encoding="utf-8")))
    ok(len(rows) == 165 and all(r["available_at_declarada_utc"] == (parse_iso(r["data_declarada_utc"]) + JANELA).isoformat() for r in rows),
       "saida: 165 noticias, available_at_declarada = D + 7")
    ok(all((r["available_at_evidencia_utc"] == "") == (r["classe"] in ("sem_evidencia", "incompleta")) for r in rows),
       "saida: available_at_evidencia so com evidencia")
    man = json.load(open(os.path.join(root, SAIDA, "cd07b_datas_manifesto.json"), encoding="utf-8"))
    ok(all(man["sha256"][nm] == sha_arquivo(os.path.join(root, SAIDA, nm)) for nm in man["sha256"]), "manifesto com sha256 das saidas")
    rc, out = roda("avaliar", "--root", root, "--write")
    ok(rc == 2, "avaliar de novo nao sobrescreve")

    # 6. paradas, retomada, incompletas e metadados alterados
    shutil.rmtree(os.path.join(root, SAIDA))
    shutil.rmtree(os.path.join(root, CACHE))
    srv_st["429"] = 2
    rc, out = roda("coletar", *rapido, "--write")
    ok(rc == 4 and "pela segunda vez" in out, "429 duas vezes: rodada encerrada (codigo 4)")
    srv_st["429"] = 0
    shutil.rmtree(os.path.join(root, CACHE), ignore_errors=True)
    limite = {"n": srv_st["n"] + 25}
    orig = H.do_GET2

    def falha_depois(self):
        if srv_st["n"] >= limite["n"]:
            srv_st["falhar"] = True
        return orig(self)
    H.do_GET2 = falha_depois
    rc, out = roda("coletar", *rapido, "--write")
    ok(rc == 4 and f"{FALHAS_SEGUIDAS_MAX} pedidos seguidos falharam" in out and "status 500" in out,
       "falhas seguidas: rodada encerrada (codigo 4), com o codigo do erro")
    H.do_GET2 = orig
    srv_st["falhar"] = False
    n2 = srv_st["n"]
    rc, out = roda("coletar", *rapido, "--write")
    res3 = {r["url"]: r for r in csv.DictReader(open(os.path.join(root, CACHE, "coleta_resultado.csv"), encoding="utf-8"))}
    ok(rc == 0 and res3 == res, "rodar de novo completa a coleta, com o mesmo resultado")
    ok(srv_st["n"] - n2 < pedidos_previstos(*sondar(Cliente(base, "t", None, 0, 3, 0.01, 0.1, log=lambda *a: None), pop)),
       "a retomada nao refaz o que ja estava no cache")
    # pagina que falha: grupo inteiro fica incompleto
    shutil.rmtree(os.path.join(root, CACHE))
    orig2 = H.do_GET2

    def falha_pagina(self):
        if "page=0" in self.path and "fa.com.br" in urllib.parse.unquote(self.path):
            srv_st["n"] += 1
            return self.responde(404, b"")
        return orig2(self)
    H.do_GET2 = falha_pagina
    rc, out = roda("coletar", *rapido, "--write")
    H.do_GET2 = orig2
    r4 = {r["url"]: r for r in csv.DictReader(open(os.path.join(root, CACHE, "coleta_resultado.csv"), encoding="utf-8"))}
    ok(rc == 0 and all(r4[x["url"]]["completo"] == "0" for x in pop if x["fonte"] == "fa")
       and all(r4[x["url"]]["completo"] == "1" for x in pop if x["fonte"] != "fa"), "pagina com erro (404): o grupo fica incompleto")
    metas_cache = [json.load(open(os.path.join(dp, f), encoding="utf-8")) for dp, _, fs in os.walk(os.path.join(root, CACHE))
                   for f in fs if f.endswith(".json") and len(f) == 69]
    ok(metas_cache and not any(m_["tipo"] == "pagina" and m_["status"] != 200 for m_ in metas_cache),
       "pagina com erro nao e guardada no cache")
    rc, out = roda("avaliar", "--root", root, "--write")
    ok(rc == 2 and "incompletas" in out and not os.path.exists(os.path.join(root, SAIDA)), "mais de 20 incompletas: nao grava")
    rc, out = roda("coletar", *rapido, "--write")
    r5 = {r["url"]: r for r in csv.DictReader(open(os.path.join(root, CACHE, "coleta_resultado.csv"), encoding="utf-8"))}
    ok(rc == 0 and r5 == res, "rodar de novo completa o grupo incompleto (o erro nao fica no cache)")
    # 7. R1 (1.0.2): paralelo = serial, pedidos em andamento, sonda repetida ou parada, cache nao-200, previsao
    shutil.rmtree(os.path.join(root, CACHE))
    srv_st["atraso"], srv_st["max_em_andamento"] = 0.08, 0
    srv_st["t"] = []
    rc, out = roda("coletar", *rapido, "--write", "--paralelo", "3")
    rp = {r["url"]: r for r in csv.DictReader(open(os.path.join(root, CACHE, "coleta_resultado.csv"), encoding="utf-8"))}
    ok(rc == 0 and rp == res, "paralelo 3: mesmo resultado da coleta de referencia")
    ok(2 <= srv_st["max_em_andamento"] <= 3, f"paralelo 3: ate 3 pedidos em andamento (maximo visto {srv_st['max_em_andamento']})")
    st_ = sorted(b - a for a, b in zip(srv_st["t"], srv_st["t"][1:]))
    ok(st_ and sum(st_) / len(st_) >= 0.018 and st_[len(st_) // 10] >= 0.01,
       f"paralelo 3: inicio dos pedidos continua espacado (media {sum(st_) / len(st_):.3f} s; p10 {st_[len(st_) // 10]:.3f} s)")
    shutil.rmtree(os.path.join(root, CACHE))
    srv_st["max_em_andamento"] = 0
    rc, out = roda("coletar", *rapido, "--write", "--paralelo", "1")
    rs = {r["url"]: r for r in csv.DictReader(open(os.path.join(root, CACHE, "coleta_resultado.csv"), encoding="utf-8"))}
    ok(rc == 0 and rs == res and srv_st["max_em_andamento"] == 1, "paralelo 1: um pedido de cada vez e o mesmo resultado")
    srv_st["atraso"] = 0.0
    shutil.rmtree(os.path.join(root, CACHE))
    srv_st["sonda_falha"] = {"fa.com.br/noticias/": 3}
    rc, out = roda("coletar", *rapido, "--write")
    ok(rc == 0 and re.search(r"fa\.com\.br/noticias/ -> \d+ paginas \(resposta em [\d.]+ s; 2 tentativas\)", out) is not None
       and re.search(r"fa\.com\.br/noticias/\s+60 noticias\s+paginas\s+\d+\s+prefixo", out) is not None,
       "sonda que falha e depois responde: repetida e o grupo fica no prefixo")
    shutil.rmtree(os.path.join(root, CACHE))
    srv_st["sonda_falha"] = {"fa.com.br/noticias/": 99}
    rc, out = roda("coletar", *rapido, "--write")
    ok(rc == 4 and "a sonda falhou em 1 prefixo(s)" in out and "status 500" in out
       and not os.path.exists(os.path.join(root, CACHE, "coleta_resultado.csv")),
       "sonda que continua falhando: para (codigo 4) com o erro, sem coletar")
    srv_st["sonda_falha"] = {}
    s0 = srv_st["sondas"]
    rc, out = roda("coletar", *rapido, "--write")
    ok(rc == 0 and srv_st["sondas"] - s0 == 1, "depois da parada: so a sonda que falhou vai a rede de novo")
    shutil.rmtree(os.path.join(root, CACHE))
    cli_c = Cliente(base, "t", os.path.join(root, CACHE), 0.0, 3, 0.01, 0.1, log=lambda *a: None)
    url_s = cli_c.url_cdx({"url": "fa.com.br/noticias/", "matchType": "prefix", "showNumPages": "true"})
    os.makedirs(os.path.dirname(cli_c._arq(url_s)), exist_ok=True)
    cli_c._gravar_cache(url_s, 404, b"", "sonda")
    rc, out = roda("coletar", *rapido, "--write")
    ok(rc == 0 and re.search(r"fa\.com\.br/noticias/\s+60 noticias\s+paginas\s+\d+\s+prefixo", out) is not None,
       "resposta nao-200 guardada no cache (1.0.1) nao e reaproveitada")
    relog = iter([0, 100, 400, 700, 1000, 1300])
    pr_ = Progresso(None, 100, relogio=lambda: next(relog))
    e1 = pr_.previsao(100)
    pr_.feitos = 10
    e2 = pr_.previsao(400)
    pr_.feitos = 40
    e3 = pr_.previsao(1000)
    pr_.feitos = 70
    e4 = pr_.previsao(1300)
    ok(e1 is None and abs(e2 - 2700) < 1e-6 and abs(e3 - 1200) < 1e-6 and abs(e4 - 450) < 1e-6,
       f"previsao pelo ritmo dos ultimos 10 min ({e2}, {e3}, {e4})")
    # SIGTERM
    shutil.rmtree(os.path.join(root, CACHE))
    me = os.path.abspath(__file__)
    pr = subprocess.Popen([sys.executable, me, "coletar", "--write", "--intervalo", "0.3", "--timeout", "3",
                           "--wayback-base", base, "--root", root], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    time.sleep(3)
    pr.send_signal(signal.SIGTERM)
    out = pr.communicate(timeout=60)[0]
    ok(pr.returncode == 130 and "INTERROMPIDA" in out, "SIGTERM: codigo 130")
    rc, out = roda("coletar", *rapido, "--write")
    ok(rc == 0 and "COLETA: CONCLUIDA" in out, "depois do SIGTERM, rodar de novo conclui")
    with open(pmeta, "a", encoding="utf-8") as f:
        f.write("\n")
    rc, out = roda("avaliar", "--root", root)
    ok(rc == 2 and "nao conferem com o manifesto" in out, "metadados alterados: para")
    srv.shutdown()
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"{MARCA_TESTE}: {'APROVADO' if not falhas else 'REPROVADO'} ({n[0] - len(falhas)} de {n[0]} verificacoes)")
    return 0 if not falhas else 1


def main(argv=None):
    signal.signal(signal.SIGTERM, _interromper)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("modo", nargs="?", choices=["coletar", "avaliar"])
    ap.add_argument("--root", default=".")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--progresso")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--paralelo", type=int, default=PARALELO, help="pedidos em andamento ao mesmo tempo (padrao 3)")
    ap.add_argument("--intervalo", type=float, default=INTERVALO_S, help=argparse.SUPPRESS)
    ap.add_argument("--timeout", type=float, default=TIMEOUT_S, help=argparse.SUPPRESS)
    ap.add_argument("--pausa-falha", type=float, default=PAUSA_FALHA_S, help=argparse.SUPPRESS)
    ap.add_argument("--espera-429", type=float, default=ESPERA_429_S, help=argparse.SUPPRESS)
    ap.add_argument("--wayback-base", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if not a.modo:
        ap.error("informe o modo")
    try:
        return {"coletar": modo_coletar, "avaliar": modo_avaliar}[a.modo](a)
    except Parada as e:
        print(f"PARE: {e}")
        return e.codigo
    except KeyboardInterrupt:
        print("\nINTERROMPIDA: nada foi publicado; o que ja esta no cache e reaproveitado na proxima vez")
        return 130


if __name__ == "__main__":
    sys.exit(main())
