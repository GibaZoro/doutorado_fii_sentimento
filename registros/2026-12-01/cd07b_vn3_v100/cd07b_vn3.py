#!/usr/bin/env python3
"""CD07b, V-N3': validacao das datas declaradas das noticias com evidencia do Wayback Machine.

Pre-registro: proposta_cd07b_coleta_portais_v2.md, secao 5 (E4a). Implementacao: proposta_paralelo_vn3_copia_dup_v1.md,
item D ("ok" do usuario em 01/12/2026, 10h18: D1 a D6 como propostos).

Modos (na raiz do projeto):
  sortear  [--write]   amostra de 200 noticias do escopo principal (v4), estratificada por fonte e ano (D1, D2)
  coletar  [--write]   sem --write: robots.txt e sonda de 5 consultas (nada e gravado); com --write: coleta completa,
                       com cache, ritmo de 1 pedido a cada 5 s, paradas por 429 e por falhas (D3, D5, D6)
  avaliar  [--write]   classifica cada noticia e aplica o criterio pre-registrado (D4, D7)

Criterio (pre-registrado): entre as noticias com evidencia, >= 90% com evidencia ate 7 dias depois da data declarada
e limite inferior de Wilson (95%) >= 0,85.
D2: titulos e textos ficam no WSL; as saidas tem so URL, datas, contagens e marcas.
"""
import argparse
import csv
import datetime as dt
import gzip
import hashlib
import html
import json
import math
import os
import random
import re
import signal
import sys
import tempfile
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser

VERSAO = "1.0.0"
MARCA_TESTE = "CD07b-VN3-TESTE"
SEMENTE = 20261202
N_TOTAL = 200
MIN_FONTE = 3
JANELA = dt.timedelta(days=7)
ANTES = dt.timedelta(days=1)
CRIT_P, CRIT_WILSON = 0.90, 0.85
INTERVALO_S = 5.0
TIMEOUT_S = 30
PAUSA_FALHA_S = 10.0
ESPERA_429_S = 600.0
FALHAS_SEGUIDAS_MAX = 5
MAX_CAPTURAS_E2 = 3
N_SONDA = 5
MAX_INCOMPLETOS = 10
WAYBACK = "https://web.archive.org"

META = "data/text_corpus/staging/cd07b_textos_v4/cd07b_textos_meta.csv"
MANIF_V4 = "data/text_corpus/staging/cd07b_textos_v4/cd07b_textos_manifesto.json"
PARQ = "data/text_corpus/staging/cd07b_textos_v4/cd07b_textos.parquet"
CFG = "config/cd07b_fontes.yaml"
AMOSTRA = "data/text_corpus/staging/cd07b_vn3_amostra"
CACHE = "data/text_corpus/staging/cd07b_vn3_cache"
SAIDA = "data/text_corpus/registry/cd07b_vn3_v1"


class Parada(Exception):
    """Para a execucao com codigo proprio (2 = entrada; 4 = rede; 5 = robots.txt)."""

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


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - m), min(1.0, c + m))


def decidir(k, n):
    """Criterio pre-registrado: proporcao >= 0,90 e limite inferior de Wilson >= 0,85 (n > 0)."""
    if n == 0:
        return False
    return k / n >= CRIT_P and wilson(k, n)[0] >= CRIT_WILSON


def parse_iso(s):
    if not s:
        return None
    d = dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)


def parse_ts(ts):
    return dt.datetime.strptime(ts[:14].ljust(14, "0"), "%Y%m%d%H%M%S").replace(tzinfo=dt.timezone.utc)


def norm_url(u, base=None):
    u = html.unescape(str(u or "")).strip()
    if base:
        u = urllib.parse.urljoin(base, u)
    p = urllib.parse.urlsplit(u)
    host = p.netloc.lower().split("@")[-1].split(":")[0]
    if host.startswith("www."):
        host = host[4:]
    return host + urllib.parse.unquote(p.path).rstrip("/")


def norm_texto(s):
    s = unicodedata.normalize("NFKD", html.unescape(str(s or "")))
    s = "".join(c for c in s if not unicodedata.combining(c)).casefold()
    return re.sub(r"[^0-9a-z]+", " ", s).strip()


def texto_da_pagina(b):
    t = b.decode("utf-8", errors="replace")
    t = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", t)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    return norm_texto(t)


def links_da_pagina(b, base):
    t = b.decode("utf-8", errors="replace")
    return {norm_url(h, base) for h in re.findall(r"""(?is)href\s*=\s*["']([^"']+)["']""", t)}


# ----------------------------------------------------------------------------------------------- sorteio
def maiores_restos(pesos, total):
    """pesos: {chave: peso}; devolve {chave: inteiro} somando total (maiores restos; empate pela chave)."""
    s = sum(pesos.values())
    if total <= 0 or s <= 0:
        return {k: 0 for k in pesos}
    q = {k: v * total / s for k, v in pesos.items()}
    base = {k: int(math.floor(v)) for k, v in q.items()}
    resto = total - sum(base.values())
    for k in sorted(q, key=lambda k: (-(q[k] - base[k]), str(k)))[:resto]:
        base[k] += 1
    return base


def ler_populacao(root):
    p = os.path.join(root, META)
    if not os.path.exists(p):
        raise Parada(f"metadados da v4 nao encontrados: {META}")
    pop = []
    with open(p, encoding="utf-8-sig", newline="") as f:   # o pandas grava com BOM
        for r in csv.DictReader(f):
            if r.get("escopo") != "principal" or r.get("janela") != "dentro":
                continue
            d = parse_iso(r.get("data_publicacao_utc"))
            if d is None:
                continue
            pop.append({"url": r["url"], "url_final": r.get("url_final") or r["url"], "fonte": r["fonte"],
                        "dominio": r.get("dominio", ""), "ano": d.year, "data_declarada_utc": d.isoformat(),
                        "tem_data_atualizacao": int(bool(r.get("data_atualizacao_utc")))})
    if not pop:
        raise Parada("populacao vazia (escopo principal, dentro da janela, com data)")
    return pop, sha_arquivo(p)


def sortear(pop, n_total=N_TOTAL):
    por_fonte = {}
    for x in pop:
        por_fonte.setdefault(x["fonte"], []).append(x)
    nf = {f: len(v) for f, v in por_fonte.items()}
    minimo = {f: min(MIN_FONTE, n) for f, n in nf.items()}
    resto = n_total - sum(minimo.values())
    if resto < 0:
        raise Parada("amostra menor que o minimo por fonte")
    extra = maiores_restos({f: nf[f] for f in nf}, resto)
    aloc_f = {f: min(nf[f], minimo[f] + extra[f]) for f in nf}
    falta = n_total - sum(aloc_f.values())
    while falta > 0:   # fonte pequena saturada: o que sobra vai para as maiores com espaco
        cand = sorted((f for f in nf if aloc_f[f] < nf[f]), key=lambda f: (-nf[f], f))
        if not cand:
            break
        aloc_f[cand[0]] += 1
        falta -= 1
    amostra, aloc = [], []
    for f in sorted(por_fonte):
        anos = {}
        for x in por_fonte[f]:
            anos.setdefault(x["ano"], []).append(x)
        aa = maiores_restos({a: len(v) for a, v in anos.items()}, aloc_f[f])
        for a in sorted(anos):
            k = min(aa[a], len(anos[a]))
            aloc.append({"fonte": f, "ano": a, "populacao": len(anos[a]), "amostra": k})
            if k:
                urls = sorted(anos[a], key=lambda x: x["url"])
                amostra.extend(random.Random(f"{SEMENTE}|{f}|{a}").sample(urls, k))
    ordem = list(range(len(amostra)))
    random.Random(f"{SEMENTE}|ordem").shuffle(ordem)
    for i, j in enumerate(ordem):
        amostra[j]["ordem"] = i + 1
    amostra.sort(key=lambda x: x["ordem"])
    for i, x in enumerate(amostra):
        x["id"] = f"N{i + 1:03d}"
    return amostra, aloc


CAMPOS_AMOSTRA = ["id", "ordem", "url", "url_final", "fonte", "dominio", "ano", "data_declarada_utc", "tem_data_atualizacao"]


def modo_sortear(a):
    root = a.root
    pop, sha_meta = ler_populacao(root)
    amostra, aloc = sortear(pop, a.n_total)
    print(f"V-N3' {VERSAO} - sorteio (semente {SEMENTE})")
    print(f"Populacao: {len(pop)} paginas do escopo principal, dentro da janela, com data; {len(set(x['fonte'] for x in pop))} fontes")
    porf = {}
    for x in amostra:
        porf[x["fonte"]] = porf.get(x["fonte"], 0) + 1
    print("Amostra por fonte: " + ", ".join(f"{f} {n}" for f, n in sorted(porf.items(), key=lambda kv: (-kv[1], kv[0]))))
    estr = sum(1 for r in aloc if r["amostra"] > 0)
    print(f"Total: {len(amostra)}; estratos fonte x ano com sorteio: {estr} de {len(aloc)}")
    if not a.write:
        print("Para gravar: acrescente --write")
        return 0
    dest = os.path.join(root, AMOSTRA)
    if os.path.exists(dest):
        raise Parada(f"{AMOSTRA} ja existe; nada foi gravado")
    tmp = dest + ".tmp_" + str(os.getpid())
    os.makedirs(tmp)
    with open(os.path.join(tmp, "cd07b_vn3_amostra.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS_AMOSTRA)
        w.writeheader()
        for x in amostra:
            w.writerow({k: x[k] for k in CAMPOS_AMOSTRA})
    with open(os.path.join(tmp, "cd07b_vn3_alocacao.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["fonte", "ano", "populacao", "amostra"])
        w.writeheader()
        w.writerows(aloc)
    man = {"etapa": "V-N3' sorteio", "versao": VERSAO, "sha256_script": sha_arquivo(os.path.abspath(__file__)),
           "semente": SEMENTE, "n_total": len(amostra), "minimo_por_fonte": MIN_FONTE, "quando": agora_iso(),
           "entrada": {"meta_v4": META, "sha256_meta_v4": sha_meta},
           "populacao": len(pop), "estratos": len(aloc), "estratos_com_sorteio": estr,
           "sha256": {n: sha_arquivo(os.path.join(tmp, n)) for n in ("cd07b_vn3_amostra.csv", "cd07b_vn3_alocacao.csv")}}
    gravar_json(os.path.join(tmp, "cd07b_vn3_amostra_manifesto.json"), man)
    os.rename(tmp, dest)
    print(f"Amostra gravada em {AMOSTRA}")
    return 0


def ler_amostra(root):
    p = os.path.join(root, AMOSTRA, "cd07b_vn3_amostra.csv")
    m = os.path.join(root, AMOSTRA, "cd07b_vn3_amostra_manifesto.json")
    if not (os.path.exists(p) and os.path.exists(m)):
        raise Parada("a amostra ainda nao foi sorteada (rode 'sortear --write')")
    man = json.load(open(m, encoding="utf-8"))
    if sha_arquivo(p) != man["sha256"]["cd07b_vn3_amostra.csv"]:
        raise Parada("a amostra nao confere com o manifesto")
    with open(p, encoding="utf-8", newline="") as f:
        am = list(csv.DictReader(f))
    return am, man


# ----------------------------------------------------------------------------------------------- rede
class Cliente:
    """Um pedido de cada vez, com intervalo minimo, cache, paradas por 429 e por falhas seguidas."""

    def __init__(self, base, ua, cache_dir=None, intervalo=INTERVALO_S, timeout=TIMEOUT_S,
                 pausa_falha=PAUSA_FALHA_S, espera_429=ESPERA_429_S, log=print):
        self.base, self.ua, self.cache_dir = base.rstrip("/"), ua, cache_dir
        self.intervalo, self.timeout, self.pausa_falha, self.espera_429 = intervalo, timeout, pausa_falha, espera_429
        self.log = log
        self.ultimo = 0.0
        self.falhas_seguidas = 0
        self.n429 = 0
        self.contagem = {"rede": 0, "cache": 0, "falhas": 0, "429": 0}

    def _chave(self, url):
        return hashlib.sha256(url.encode("utf-8")).hexdigest()

    def _ler_cache(self, url):
        if not self.cache_dir:
            return None
        k = self._chave(url)
        mj = os.path.join(self.cache_dir, k[:2], k + ".json")
        if not os.path.exists(mj):
            return None
        meta = json.load(open(mj, encoding="utf-8"))
        with gzip.open(os.path.join(self.cache_dir, k[:2], k + ".gz"), "rb") as f:
            corpo = f.read()
        if hashlib.sha256(corpo).hexdigest() != meta["sha256"]:
            return None
        return meta["status"], corpo

    def _gravar_cache(self, url, status, corpo, tipo):
        if not self.cache_dir:
            return
        k = self._chave(url)
        d = os.path.join(self.cache_dir, k[:2])
        os.makedirs(d, exist_ok=True)
        with gzip.open(os.path.join(d, k + ".gz.tmp"), "wb") as f:
            f.write(corpo)
        os.replace(os.path.join(d, k + ".gz.tmp"), os.path.join(d, k + ".gz"))
        gravar_json(os.path.join(d, k + ".json"), {"url": url, "tipo": tipo, "status": status, "bytes": len(corpo),
                                                   "sha256": hashlib.sha256(corpo).hexdigest(), "quando": agora_iso()})

    def _esperar_vez(self):
        falta = self.ultimo + self.intervalo - time.monotonic()
        if falta > 0:
            time.sleep(falta)
        self.ultimo = time.monotonic()

    def get(self, url, tipo, usar_cache=True):
        """(status, corpo) ou None (falha de rede). Parada(codigo 4) em 429 repetido ou falhas seguidas."""
        c = self._ler_cache(url) if usar_cache else None
        if c is not None:
            self.contagem["cache"] += 1
            return c
        for tentativa in range(2):
            self._esperar_vez()
            self.contagem["rede"] += 1
            try:
                req = urllib.request.Request(url, headers={"User-Agent": self.ua})
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    status, corpo = r.status, r.read()
            except urllib.error.HTTPError as e:
                status, corpo = e.code, (e.read() or b"")
            except (urllib.error.URLError, OSError, ValueError) as e:
                status, corpo = None, str(e).encode()
            if status == 429:
                self.n429 += 1
                self.contagem["429"] += 1
                if self.n429 >= 2:
                    raise Parada("o Wayback respondeu 429 (excesso de pedidos) pela segunda vez; rodada encerrada. "
                                 "Rode de novo mais tarde: o que ja foi coletado fica no cache", 4)
                self.log(f"AVISO: 429 do Wayback; pausa de {self.espera_429:.0f} s")
                time.sleep(self.espera_429)
                continue
            if status is None or status >= 500:
                if tentativa == 0:
                    time.sleep(self.pausa_falha)
                    continue
                self.contagem["falhas"] += 1
                self.falhas_seguidas += 1
                if self.falhas_seguidas >= FALHAS_SEGUIDAS_MAX:
                    raise Parada(f"{FALHAS_SEGUIDAS_MAX} pedidos seguidos falharam (ultimo: {status or corpo[:80]!r}); "
                                 "rodada encerrada. Rode de novo mais tarde: o que ja foi coletado fica no cache", 4)
                return None
            self.falhas_seguidas = 0
            if usar_cache:
                self._gravar_cache(url, status, corpo, tipo)
            return status, corpo
        self.contagem["falhas"] += 1
        self.falhas_seguidas += 1
        if self.falhas_seguidas >= FALHAS_SEGUIDAS_MAX:
            raise Parada("pedidos seguidos falharam; rodada encerrada", 4)
        return None

    # --- consultas do Wayback
    def cdx(self, url, de=None, ate=None, limite=5, por_dia=False):
        q = {"url": url, "output": "json", "fl": "timestamp,original,statuscode", "filter": "statuscode:200",
             "limit": str(limite)}
        if de:
            q["from"] = de
        if ate:
            q["to"] = ate
        if por_dia:
            q["collapse"] = "timestamp:8"
        r = self.get(f"{self.base}/cdx/search/cdx?{urllib.parse.urlencode(q)}", "cdx")
        if r is None:
            return None
        status, corpo = r
        if status != 200:
            return []   # 404 ou outra resposta final: sem capturas conhecidas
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

    def captura(self, ts, original):
        r = self.get(f"{self.base}/web/{ts}id_/{original}", "captura")
        if r is None:
            return None
        return r


def ua_do_projeto(root):
    import yaml
    p = os.path.join(root, CFG)
    if not os.path.exists(p):
        raise Parada(f"configuracao nao encontrada: {CFG}")
    cfg = yaml.safe_load(open(p, encoding="utf-8"))
    contato = str(cfg.get("contato") or "").strip()
    if not contato:
        raise Parada("a configuracao nao tem contato (campo 'contato'); o user-agent precisa dele")
    listagens = {}
    for f in cfg.get("fontes", []):
        listagens[f["id"]] = [str(l["url"]) for l in (f.get("listagens") or []) if l.get("url")]
    ua = f"CD07b-VN3/1.0 (+pesquisa academica de doutorado; validacao de datas V-N3'; contato: {contato})"
    return ua, listagens, sha_arquivo(p)


def conferir_robots(cli):
    r = cli.get(f"{cli.base}/robots.txt", "robots", usar_cache=False)   # sempre lido de novo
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
    cdx_ok = rp.can_fetch(cli.ua, f"{cli.base}/cdx/search/cdx?url=exemplo.com")
    web_ok = rp.can_fetch(cli.ua, f"{cli.base}/web/20200101000000id_/http://exemplo.com/")
    if not cdx_ok:
        raise Parada("o robots.txt do Wayback proibe /cdx/ para este user-agent; nada foi consultado", 5)
    return web_ok, status


def titulos_da_amostra(root, amostra):
    p = os.path.join(root, PARQ)
    if not os.path.exists(p):
        return {}, None
    import pyarrow.parquet as pq
    t = pq.read_table(p, columns=["url", "titulo"]).to_pydict()
    alvo = {x["url"] for x in amostra}
    return {u: ti for u, ti in zip(t["url"], t["titulo"]) if u in alvo}, sha_arquivo(p)


class Progresso:
    def __init__(self, caminho, total):
        self.caminho, self.total, self.feitos, self.t0, self.ult = caminho, max(total, 1), 0, time.time(), 0.0
        self.etapa = "coleta"
        self.pedidos = 0

    def gravar(self, forcar=False, terminado=False):
        if not self.caminho:
            return
        t = time.time()
        if not forcar and not terminado and t - self.ult < 1:
            return
        self.ult = t
        dec = t - self.t0
        eta = dec * (self.total - self.feitos) / self.feitos if self.feitos and dec > 20 else None
        try:
            gravar_json(self.caminho, {"etapa": self.etapa, "feitos": self.total if terminado else self.feitos,
                                       "total": self.total, "pedidos": self.pedidos, "decorrido_s": round(dec, 1),
                                       "eta_s": None if eta is None else round(eta), "terminado": terminado})
        except OSError:
            pass


def processar(cli, x, listagens, web_ok, titulos):
    """Evidencias de uma noticia; nunca guarda texto. Devolve um dicionario (completo=0 se algum pedido falhou)."""
    D = parse_iso(x["data_declarada_utc"])
    r = {"id": x["id"], "completo": 1, "t_e1": "", "n_capturas_e1": 0, "e1_url": "", "t_e2": "", "e2_origem": "",
         "e2_capturas_lidas": 0, "titulo_confere": "nao_baixado", "e2_feita": 0}
    urls = [x["url"]]
    if norm_url(x["url_final"]) != norm_url(x["url"]):
        urls.append(x["url_final"])
    caps = []
    for u in urls:
        c = cli.cdx(u, limite=5)
        if c is None:
            r["completo"] = 0
            continue
        caps.extend(c)
    if caps:
        prim = min(caps, key=lambda d: d["timestamp"])
        r["t_e1"] = parse_ts(prim["timestamp"]).isoformat()
        r["n_capturas_e1"] = len(caps)
        r["e1_url"] = prim["original"]
        titulo = titulos.get(x["url"])
        if not web_ok:
            r["titulo_confere"] = "robots_proibe"
        elif titulo is None:
            r["titulo_confere"] = "sem_titulo"
        elif len(norm_texto(titulo)) < 10:
            r["titulo_confere"] = "titulo_curto"
        else:
            cap = cli.captura(prim["timestamp"], prim["original"])
            if cap is None:
                r["completo"] = 0
            elif cap[0] != 200:
                r["titulo_confere"] = f"captura_{cap[0]}"
            else:
                r["titulo_confere"] = "sim" if norm_texto(titulo) in texto_da_pagina(cap[1]) else "nao"
    precisa_e2 = not r["t_e1"] or parse_iso(r["t_e1"]) - D > JANELA
    if precisa_e2 and web_ok:
        r["e2_feita"] = 1
        de = (D - ANTES).strftime("%Y%m%d")
        ate = (D + JANELA).strftime("%Y%m%d")
        alvo = norm_url(x["url_final"]), norm_url(x["url"])
        cands = []
        paginas = list(listagens.get(x["fonte"], [])) + [f"https://{x['dominio'] or urllib.parse.urlsplit(x['url']).netloc}/"]
        for ordem_pag, pag in enumerate(paginas):
            c = cli.cdx(pag, de=de, ate=ate, limite=MAX_CAPTURAS_E2, por_dia=True)
            if c is None:
                r["completo"] = 0
                continue
            cands.extend((ordem_pag, d["timestamp"], d["original"], "listagem" if ordem_pag < len(paginas) - 1 else "inicial")
                         for d in c)
        cands.sort(key=lambda t: (t[0], t[1]))
        lidos = 0
        achou = []
        for _, ts, orig, origem in cands:
            if lidos >= MAX_CAPTURAS_E2:
                break
            cap = cli.captura(ts, orig)
            lidos += 1
            if cap is None:
                r["completo"] = 0
                continue
            if cap[0] == 200 and (set(alvo) & links_da_pagina(cap[1], orig)):
                achou.append((ts, origem))
        r["e2_capturas_lidas"] = lidos
        if achou:
            ts, origem = min(achou)
            r["t_e2"] = parse_ts(ts).isoformat()
            r["e2_origem"] = origem
    elif precisa_e2:
        r["e2_feita"] = "robots_proibe"
    return r


CAMPOS_COLETA = ["id", "completo", "t_e1", "n_capturas_e1", "e1_url", "titulo_confere", "e2_feita", "t_e2", "e2_origem",
                 "e2_capturas_lidas"]


def modo_coletar(a):
    root = a.root
    amostra, man_am = ler_amostra(root)
    ua, listagens, sha_cfg = ua_do_projeto(root)
    base = a.wayback_base or WAYBACK
    cache_dir = os.path.join(root, CACHE) if a.write else None
    cli = Cliente(base, ua, cache_dir, a.intervalo, a.timeout, a.pausa_falha, a.espera_429)
    print(f"V-N3' {VERSAO} - coleta {'(gravando no cache)' if a.write else '(previa: robots.txt e sonda; nada e gravado)'}")
    print(f"Ritmo: 1 pedido a cada {a.intervalo:g} s; limite de {a.timeout} s; parada em 429 repetido ou "
          f"{FALHAS_SEGUIDAS_MAX} falhas seguidas")
    web_ok, st_robots = conferir_robots(cli)
    print(f"robots.txt: status {st_robots}; /cdx/ permitido; /web/ {'permitido' if web_ok else 'PROIBIDO (E2 e conferencia do titulo ficam de fora)'}")
    sonda = amostra[:N_SONDA]
    falhas, com_cap, em7 = 0, 0, 0
    for x in sonda:
        c = cli.cdx(x["url"], limite=5)
        if c is None:
            falhas += 1
        elif c:
            com_cap += 1
            if parse_ts(c[0]["timestamp"]) - parse_iso(x["data_declarada_utc"]) <= JANELA:
                em7 += 1
    print(f"Sonda: {len(sonda)} consultas CDX, {falhas} falhas, {com_cap} com captura, {em7} com captura ate 7 dias")
    if falhas >= 3:
        raise Parada("o Wayback nao respondeu a sonda (3 ou mais falhas); nada mais foi tentado", 4)
    n = len(amostra)
    ok_s = max(len(sonda) - falhas, 1)
    p_cap, p7 = com_cap / ok_s, em7 / ok_s
    est = int(n * 1.1 + n * p_cap * (1 if web_ok else 0) + n * (1 - p7) * (5 if web_ok else 0))
    print(f"Estimativa (pela sonda): ~{est} pedidos, ~{est * a.intervalo / 60:.0f} min mais esperas")
    if not a.write:
        print("PREVIA OK")
        print("Para gravar: acrescente --write")
        return 0
    titulos, sha_parq = titulos_da_amostra(root, amostra)
    os.makedirs(cache_dir, exist_ok=True)
    estado_p = os.path.join(cache_dir, "coleta_estado.json")
    prog = Progresso(a.progresso, n)
    res = []
    try:
        for x in amostra:
            res.append(processar(cli, x, listagens, web_ok, titulos))
            prog.feitos += 1
            prog.pedidos = cli.contagem["rede"]
            prog.gravar()
    except KeyboardInterrupt:
        print(f"\nINTERROMPIDA depois de {len(res)} noticias; rode de novo para continuar (o cache e reaproveitado)")
        return 130
    incompletos = sum(1 for r in res if not r["completo"])
    tmp = os.path.join(cache_dir, "coleta_resultado.csv.tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS_COLETA)
        w.writeheader()
        w.writerows(res)
    os.replace(tmp, os.path.join(cache_dir, "coleta_resultado.csv"))
    gravar_json(estado_p, {"versao": VERSAO, "fim": agora_iso(), "noticias": n, "incompletos": incompletos,
                           "pedidos": cli.contagem, "robots_status": st_robots, "web_permitido": web_ok,
                           "sha256_config": sha_cfg, "sha256_parquet_titulos": sha_parq,
                           "sha256_amostra": man_am["sha256"]["cd07b_vn3_amostra.csv"], "wayback": base,
                           "intervalo_s": a.intervalo})
    prog.gravar(terminado=True)
    print(f"Coleta concluida: {n} noticias, {incompletos} incompletas; pedidos: {cli.contagem['rede']} na rede, "
          f"{cli.contagem['cache']} do cache, {cli.contagem['falhas']} falhas, {cli.contagem['429']} respostas 429")
    if incompletos:
        print("Ha noticias incompletas (pedido que falhou): rode 'coletar' de novo para tentar completar.")
    print("COLETA: CONCLUIDA")
    return 0


# ----------------------------------------------------------------------------------------------- avaliacao
def classificar(x, r):
    D = parse_iso(x["data_declarada_utc"])
    ts = [parse_iso(t) for t in (r["t_e1"], r["t_e2"]) if t]
    T = min(ts) if ts else None
    if not int(r["completo"]) and T is None:
        classe = "incompleto"
    elif T is None:
        classe = "sem_evidencia"
    elif T - D <= JANELA:
        classe = "confirma"
    else:
        classe = "tardia"
    origem = ""
    if T is not None:
        origem = "e1" if r["t_e1"] and parse_iso(r["t_e1"]) == T else ("e2_" + r["e2_origem"])
    return {"T": T.isoformat() if T else "", "classe": classe, "origem_evidencia": origem,
            "delta_horas": "" if T is None else f"{(T - D).total_seconds() / 3600:.1f}",
            "anterior": int(T is not None and T < D - ANTES)}


def modo_avaliar(a):
    root = a.root
    amostra, man_am = ler_amostra(root)
    pc = os.path.join(root, CACHE, "coleta_resultado.csv")
    pe = os.path.join(root, CACHE, "coleta_estado.json")
    if not (os.path.exists(pc) and os.path.exists(pe)):
        raise Parada("a coleta ainda nao terminou (rode 'coletar --write')")
    est = json.load(open(pe, encoding="utf-8"))
    if est["sha256_amostra"] != man_am["sha256"]["cd07b_vn3_amostra.csv"]:
        raise Parada("a coleta e de outra amostra")
    res = {r["id"]: r for r in csv.DictReader(open(pc, encoding="utf-8", newline=""))}
    faltam = [x["id"] for x in amostra if x["id"] not in res]
    if faltam:
        raise Parada(f"{len(faltam)} noticias da amostra sem resultado de coleta")
    pop_estr = {(r["fonte"], int(r["ano"])): int(r["populacao"])
                for r in csv.DictReader(open(os.path.join(root, AMOSTRA, "cd07b_vn3_alocacao.csv"), encoding="utf-8"))}
    am_estr = {}
    for x in amostra:
        k = (x["fonte"], int(x["ano"]))
        am_estr[k] = am_estr.get(k, 0) + 1
    linhas = []
    for x in amostra:
        r = res[x["id"]]
        c = classificar(x, r)
        linhas.append({"id": x["id"], "url": x["url"], "fonte": x["fonte"], "ano": x["ano"],
                       "data_declarada_utc": x["data_declarada_utc"], "tem_data_atualizacao": x["tem_data_atualizacao"],
                       "t_e1": r["t_e1"], "n_capturas_e1": r["n_capturas_e1"], "t_e2": r["t_e2"],
                       "e2_origem": r["e2_origem"], "e2_capturas_lidas": r["e2_capturas_lidas"],
                       "T_evidencia": c["T"], "origem_evidencia": c["origem_evidencia"], "delta_horas": c["delta_horas"],
                       "classe": c["classe"], "anterior": c["anterior"], "titulo_confere": r["titulo_confere"],
                       "completo": r["completo"],
                       "peso": f"{pop_estr[(x['fonte'], int(x['ano']))] / am_estr[(x['fonte'], int(x['ano']))]:.4f}"})
    cont = {k: sum(1 for l in linhas if l["classe"] == k) for k in ("confirma", "tardia", "sem_evidencia", "incompleto")}
    k, n = cont["confirma"], cont["confirma"] + cont["tardia"]
    p = k / n if n else float("nan")
    lo, hi = wilson(k, n)
    aprovada = decidir(k, n)
    n_pior = len(linhas)
    lo_p, hi_p = wilson(k, n_pior)
    wk = sum(float(l["peso"]) for l in linhas if l["classe"] == "confirma")
    wn = sum(float(l["peso"]) for l in linhas if l["classe"] in ("confirma", "tardia"))
    sem_at = [l for l in linhas if str(l["tem_data_atualizacao"]) == "0"]
    k_sa = sum(1 for l in sem_at if l["classe"] == "confirma")
    n_sa = sum(1 for l in sem_at if l["classe"] in ("confirma", "tardia"))
    deltas = sorted(float(l["delta_horas"]) for l in linhas if l["delta_horas"])

    def q(v, f):
        if not v:
            return "-"
        return f"{v[min(len(v) - 1, int(f * (len(v) - 1) + 0.5))] / 24:.1f} d"

    porf = {}
    for l in linhas:
        d = porf.setdefault(l["fonte"], {"fonte": l["fonte"], "n": 0, "confirma": 0, "tardia": 0, "sem_evidencia": 0,
                                         "incompleto": 0, "anterior": 0})
        d["n"] += 1
        d[l["classe"]] += 1
        d["anterior"] += l["anterior"]
    tit = {}
    for l in linhas:
        if l["t_e1"]:
            tit[l["titulo_confere"]] = tit.get(l["titulo_confere"], 0) + 1
    res_txt = [
        f"V-N3' {VERSAO} - validacao das datas declaradas (pre-registro CD07b v2, secao 5)",
        f"Amostra: {len(linhas)} noticias (semente {SEMENTE}); coleta terminada em {est['fim']}",
        f"Classes: confirma {cont['confirma']}, tardia {cont['tardia']}, sem evidencia {cont['sem_evidencia']}, "
        f"incompleto {cont['incompleto']}",
        f"Criterio (entre as com evidencia): {k} de {n} = {p:.3f}; Wilson 95% {lo:.3f} a {hi:.3f}; "
        f"exige >= {CRIT_P:.2f} e Wilson inferior >= {CRIT_WILSON:.2f}",
        f"V-N3': {'APROVADA' if aprovada else 'REPROVADA'}",
        "Descritivo:",
        f"  pior caso (sem evidencia e incompletas contadas como falha): {k} de {n_pior} = {k / n_pior:.3f}; Wilson {lo_p:.3f} a {hi_p:.3f}",
        f"  ponderado por fonte x ano (entre as com evidencia): {wk / wn:.3f}" if wn else "  ponderado: -",
        f"  sem data de atualizacao: {k_sa} de {n_sa}" + (f" = {k_sa / n_sa:.3f}" if n_sa else ""),
        f"  evidencia antes da data declarada (mais de 1 dia): {sum(l['anterior'] for l in linhas)}",
        f"  evidencia pela propria URL (E1): {sum(1 for l in linhas if l['origem_evidencia'] == 'e1')}; "
        f"por listagem (E2): {sum(1 for l in linhas if l['origem_evidencia'].startswith('e2'))}",
        f"  T - data declarada: mediana {q(deltas, 0.5)}, p10 {q(deltas, 0.1)}, p90 {q(deltas, 0.9)}",
        "  titulo na captura mais antiga (E1): " + ", ".join(f"{k2} {v}" for k2, v in sorted(tit.items())),
        f"  pedidos: {est['pedidos']}",
    ]
    if not aprovada:
        res_txt.append("Regra pre-registrada: a analise principal usa so as noticias com evidencia, datadas por ela.")
    print("\n".join(res_txt))
    print("Por fonte (n, confirma, tardia, sem evidencia):")
    for f in sorted(porf.values(), key=lambda d: -d["n"]):
        print(f"  {f['fonte']:<20} {f['n']:>3} {f['confirma']:>3} {f['tardia']:>3} {f['sem_evidencia']:>3}")
    if cont["incompleto"] > MAX_INCOMPLETOS:
        raise Parada(f"{cont['incompleto']} noticias incompletas (limite {MAX_INCOMPLETOS}); rode 'coletar --write' de novo")
    if not a.write:
        print("Para gravar: acrescente --write")
        return 0
    dest = os.path.join(root, SAIDA)
    if os.path.exists(dest):
        raise Parada(f"{SAIDA} ja existe; nada foi gravado")
    tmp = dest + ".tmp_" + str(os.getpid())
    os.makedirs(tmp)
    campos = list(linhas[0].keys())
    with open(os.path.join(tmp, "cd07b_vn3.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(linhas)
    with open(os.path.join(tmp, "cd07b_vn3_por_fonte.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["fonte", "n", "confirma", "tardia", "sem_evidencia", "incompleto", "anterior"])
        w.writeheader()
        w.writerows(sorted(porf.values(), key=lambda d: d["fonte"]))
    with open(os.path.join(tmp, "cd07b_vn3_resumo.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(res_txt) + "\n")
    man = {"etapa": "V-N3'", "versao": VERSAO, "sha256_script": sha_arquivo(os.path.abspath(__file__)),
           "quando": agora_iso(), "criterio": {"p_min": CRIT_P, "wilson_min": CRIT_WILSON, "janela_dias": 7},
           "resultado": {"confirma": k, "com_evidencia": n, "p": p, "wilson": [lo, hi], "aprovada": aprovada,
                         "classes": cont},
           "entrada": {"amostra_manifesto": man_am, "coleta": est},
           "sha256": {nm: sha_arquivo(os.path.join(tmp, nm)) for nm in
                      ("cd07b_vn3.csv", "cd07b_vn3_por_fonte.csv", "cd07b_vn3_resumo.txt")}}
    gravar_json(os.path.join(tmp, "cd07b_vn3_manifesto.json"), man)
    os.rename(tmp, dest)
    print(f"Gravado em {SAIDA}")
    return 0


# ----------------------------------------------------------------------------------------------- self-test
def self_test():
    import http.server
    import socketserver
    falhas, n = [], [0]

    def ok(c, nome):
        n[0] += 1
        print(("ok    " if c else "FALHA ") + nome)
        if not c:
            falhas.append(nome)

    tmp = tempfile.mkdtemp(prefix="vn3_teste_")
    root = os.path.join(tmp, "proj")
    os.makedirs(os.path.join(root, os.path.dirname(META)))
    os.makedirs(os.path.join(root, "config"))
    # populacao sintetica: 4 fontes, anos variados; video e fora da janela nao entram
    rng = random.Random(7)
    linhas, titulos = [], {}
    tam = {"fa": 400, "fb": 100, "fc": 30, "fd": 2}
    for f, k in tam.items():
        for i in range(k):
            ano = 2019 + (i % 7) if f != "fd" else 2024
            d = dt.datetime(ano, 1 + i % 12, 1 + i % 27, 12, 0, tzinfo=dt.timezone.utc)
            u = f"https://www.{f}.com.br/noticia-{f}-{i}-sobre-fii/"
            linhas.append({"url": u, "url_final": u, "fonte": f, "dominio": f"www.{f}.com.br", "escopo": "principal",
                           "janela": "dentro", "data_publicacao_utc": d.isoformat(),
                           "data_atualizacao_utc": d.isoformat() if i % 3 == 0 else ""})
            titulos[u] = f"Titulo da noticia {f} numero {i} sobre o fundo"
    for i in range(20):
        linhas.append({"url": f"https://www.fa.com.br/video-{i}/", "url_final": "", "fonte": "fa", "dominio": "www.fa.com.br",
                       "escopo": "video", "janela": "dentro", "data_publicacao_utc": "2023-01-01T00:00:00+00:00",
                       "data_atualizacao_utc": ""})
        linhas.append({"url": f"https://www.fa.com.br/fora-{i}/", "url_final": "", "fonte": "fa", "dominio": "www.fa.com.br",
                       "escopo": "principal", "janela": "depois", "data_publicacao_utc": "2023-01-01T00:00:00+00:00",
                       "data_atualizacao_utc": ""})
    with open(os.path.join(root, META), "w", encoding="utf-8-sig", newline="") as f:   # com BOM, como o do WSL
        w = csv.DictWriter(f, fieldnames=list(linhas[0].keys()))
        w.writeheader()
        w.writerows(linhas)
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
        pq.write_table(pa.table({"url": list(titulos), "titulo": list(titulos.values()),
                                 "texto": ["texto"] * len(titulos)}), os.path.join(root, PARQ))
        tem_parquet = True
    except ImportError:
        tem_parquet = False
    with open(os.path.join(root, CFG), "w", encoding="utf-8") as f:
        f.write('versao_config: 5\ncontato: "<e-mail removido>"\nfontes:\n'
                '  - id: fa\n    dominio: www.fa.com.br\n    listagens:\n      - url: "https://www.fa.com.br/fiis/"\n'
                '  - id: fb\n    dominio: www.fb.com.br\n  - id: fc\n    dominio: www.fc.com.br\n'
                '  - id: fd\n    dominio: www.fd.com.br\n')
    me = os.path.abspath(__file__)

    # 1. sorteio
    pop, _ = ler_populacao(root)
    ok(len(pop) == 532 and all(x["fonte"] in tam for x in pop), "populacao: so escopo principal dentro da janela (532)")
    am1, al1 = sortear(pop, 60)
    am2, _ = sortear(pop, 60)
    cont = {}
    for x in am1:
        cont[x["fonte"]] = cont.get(x["fonte"], 0) + 1
    ok(len(am1) == 60 and [x["url"] for x in am1] == [x["url"] for x in am2], "sorteio de 60, deterministico")
    ok(cont.get("fd") == 2 and cont.get("fc", 0) >= 3 and cont.get("fb", 0) >= 3, "minimo de 3 por fonte (ou a fonte toda)")
    ok(cont["fa"] > cont["fb"] > cont["fc"], "resto proporcional ao volume")
    ok(len({x["url"] for x in am1}) == 60 and sorted(x["ordem"] for x in am1) == list(range(1, 61)), "sem repeticao; ordem 1..60")
    anos_fa = {}
    for x in am1:
        if x["fonte"] == "fa":
            anos_fa[x["ano"]] = anos_fa.get(x["ano"], 0) + 1
    ok(max(anos_fa.values()) - min(anos_fa.values()) <= 1 and len(anos_fa) == 7, "dentro da fonte, proporcional ao ano")
    ok(maiores_restos({"a": 1, "b": 1, "c": 1}, 2) == {"a": 1, "b": 1, "c": 0}, "maiores restos com empate pela chave")
    lo, hi = wilson(55, 60)
    ok(abs(lo - 0.8193) < 0.0005 and abs(hi - 0.9639) < 0.0005, "Wilson 55/60 = 0,819 a 0,964")
    ok(not decidir(55, 60) and decidir(196, 200) and not decidir(171, 190) and decidir(180, 190) and not decidir(0, 0),
       "criterio: 55/60 reprova (Wilson 0,819), 196/200 aprova, 171/190 reprova, 180/190 aprova")
    ok(norm_url("http://www.x.com.br/a-b/?utm=1#c") == norm_url("https://x.com.br/a-b") == "x.com.br/a-b", "normalizacao da URL")

    # 2. servidor simulado do Wayback
    amostra_final, _ = sortear(pop, 60)
    caps, paginas, cont_srv = {}, {}, {"n": 0, "t": [], "falhar": False, "429": 0, "robots": "allow"}
    casos = {}
    for i, x in enumerate(amostra_final):
        D = parse_iso(x["data_declarada_utc"])
        caso = ["e1_1d", "e1_30d_lista", "e1_30d", "nada", "anterior", "titulo_errado"][i % 6]
        casos[x["url"]] = caso
        nu = norm_url(x["url"])
        if caso in ("e1_1d", "titulo_errado"):
            caps[nu] = [(D + dt.timedelta(days=1)).strftime("%Y%m%d%H%M%S")]
        elif caso in ("e1_30d_lista", "e1_30d"):
            caps[nu] = [(D + dt.timedelta(days=30)).strftime("%Y%m%d%H%M%S")]
        elif caso == "anterior":
            caps[nu] = [(D - dt.timedelta(days=10)).strftime("%Y%m%d%H%M%S")]
        for ts in caps.get(nu, []):
            corpo = f"<html><title>x</title><h1>{titulos[x['url']] if caso != 'titulo_errado' else 'Outra coisa'}</h1></html>"
            paginas[(ts, nu)] = corpo
        if caso == "e1_30d_lista":
            pag = "https://www.fa.com.br/fiis/" if x["fonte"] == "fa" else f"https://www.{x['fonte']}.com.br/"
            ts = (D + dt.timedelta(days=2)).strftime("%Y%m%d%H%M%S")
            caps.setdefault(norm_url(pag), []).append(ts)
            paginas[(ts, norm_url(pag))] = f'<a href="{x["url"].replace("https://www.", "http://")}">n</a>'

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            cont_srv["n"] += 1
            cont_srv["t"].append(time.monotonic())
            if cont_srv.get("falhar_cdx", 0) > 0 and self.path.startswith("/cdx/"):
                cont_srv["falhar_cdx"] -= 1
                self.send_response(503)
                self.end_headers()
                return
            if cont_srv["falhar"]:
                self.send_response(500)
                self.end_headers()
                return
            if cont_srv["429"] > 0:
                cont_srv["429"] -= 1
                self.send_response(429)
                self.end_headers()
                return
            u = urllib.parse.urlsplit(self.path)
            if u.path == "/robots.txt":
                corpo = {"allow": "User-agent: *\nDisallow: /save/\n",
                         "nocdx": "User-agent: *\nDisallow: /cdx/\n",
                         "noweb": "User-agent: *\nDisallow: /web/\n"}[cont_srv["robots"]].encode()
                self.send_response(200)
                self.end_headers()
                self.wfile.write(corpo)
                return
            if u.path == "/cdx/search/cdx":
                q = dict(urllib.parse.parse_qsl(u.query))
                lst = sorted(caps.get(norm_url(q["url"]), []))
                if "from" in q:
                    lst = [t for t in lst if t[:8] >= q["from"][:8]]
                if "to" in q:
                    lst = [t for t in lst if t[:8] <= q["to"][:8]]
                lst = lst[: int(q.get("limit", "100"))]
                linhas = [["timestamp", "original", "statuscode"]] + [[t, q["url"], "200"] for t in lst]
                corpo = json.dumps(linhas if lst else []).encode()
                self.send_response(200)
                self.end_headers()
                self.wfile.write(corpo)
                return
            m = re.match(r"^/web/(\d{14})id_/(.+)$", self.path)
            if m:
                k = (m.group(1), norm_url(m.group(2)))
                if k in paginas:
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(paginas[k].encode())
                    return
            self.send_response(404)
            self.end_headers()

    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    rapido = ["--intervalo", "0.05", "--timeout", "3", "--pausa-falha", "0.05", "--espera-429", "0.3",
              "--wayback-base", base, "--root", root]

    def roda(*args):
        import io
        import contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try:
                rc = main(list(args))
            except SystemExit as e:
                rc = e.code
        return rc, buf.getvalue()

    rc, out = roda("sortear", "--root", root, "--n-total", "60")
    ok(rc == 0 and "Para gravar" in out and not os.path.exists(os.path.join(root, AMOSTRA)), "sortear sem --write nao grava")
    rc, out = roda("sortear", "--root", root, "--n-total", "60", "--write")
    ok(rc == 0 and os.path.exists(os.path.join(root, AMOSTRA, "cd07b_vn3_amostra.csv")), "sortear --write grava a amostra")
    rc, out = roda("sortear", "--root", root, "--n-total", "60", "--write")
    ok(rc == 2, "sortear de novo nao sobrescreve")
    am, _ = ler_amostra(root)
    ok([x["url"] for x in am] == [x["url"] for x in amostra_final], "amostra gravada = sorteio deterministico")
    txt = open(os.path.join(root, AMOSTRA, "cd07b_vn3_amostra.csv"), encoding="utf-8").read()
    ok("Titulo da noticia" not in txt, "D2: amostra sem titulo")

    # 3. coleta: previa, robots, sonda
    cont_srv["robots"] = "nocdx"
    n0 = cont_srv["n"]
    rc, out = roda("coletar", *rapido)
    ok(rc == 5 and cont_srv["n"] - n0 == 1, "robots.txt proibindo /cdx/: para antes de qualquer consulta")
    cont_srv["robots"] = "allow"
    rc, out = roda("coletar", *rapido)
    ok(rc == 0 and "PREVIA OK" in out and "Sonda: 5 consultas" in out and not os.path.exists(os.path.join(root, CACHE)),
       "previa: robots + sonda de 5, nada gravado")
    cont_srv["falhar"] = True
    rc, out = roda("coletar", *rapido)
    ok(rc == 4 and "nao respondeu" in out, "sonda com falhas: para com codigo 4")
    cont_srv["falhar"] = False
    cont_srv["falhar_cdx"] = 6   # 3 consultas da sonda falham nas 2 tentativas; as outras 2 respondem
    rc, out = roda("coletar", *rapido)
    ok(rc == 4 and "Sonda: 5 consultas CDX, 3 falhas" in out, "sonda com 3 de 5 falhas: para com codigo 4")
    cont_srv["falhar_cdx"] = 0
    rc, out = roda("coletar", "--root", root, "--wayback-base", "http://127.0.0.1:9", "--intervalo", "0.01",
                   "--timeout", "1", "--pausa-falha", "0.01")
    ok(rc == 4, "Wayback inacessivel: para com codigo 4")

    # 4. coleta completa, com pausa de 429 e ritmo
    cont_srv["t"] = []
    cont_srv["429"] = 1
    prog = os.path.join(tmp, "prog.json")
    rc, out = roda("coletar", *rapido, "--write", "--progresso", prog)
    ok(rc == 0 and "COLETA: CONCLUIDA" in out and "1 respostas 429" in out, "coleta completa, com uma pausa de 429")
    difs = [b - a for a, b in zip(cont_srv["t"], cont_srv["t"][1:])]
    ok(difs and min(difs) >= 0.04 and sum(difs) / len(difs) >= 0.05,
       f"ritmo minimo respeitado (menor intervalo medido no servidor {min(difs):.3f} s; pedido de 0,05 s)")
    pj = json.load(open(prog, encoding="utf-8"))
    ok(pj["terminado"] and pj["feitos"] == pj["total"] == 60, "progresso chega a 60 de 60")
    n1 = cont_srv["n"]
    rc, out = roda("coletar", *rapido, "--write")
    ok(rc == 0 and cont_srv["n"] - n1 == 1, "rodar de novo reaproveita o cache (so o robots.txt vai a rede)")
    cache_txt = ""
    for d, _, fs in os.walk(os.path.join(root, CACHE)):
        for f in fs:
            if f.endswith(".csv") or f.endswith(".json"):
                cache_txt += open(os.path.join(d, f), encoding="utf-8").read()
    ok("Titulo da noticia" not in cache_txt, "D2: tabelas do cache sem titulo")

    # 5. avaliacao
    rc, out = roda("avaliar", "--root", root)
    res = {r["id"]: r for r in csv.DictReader(open(os.path.join(root, CACHE, "coleta_resultado.csv"), encoding="utf-8"))}
    cl = {}
    for x in am:
        cl[x["url"]] = (classificar(x, res[x["id"]]), res[x["id"]])
    esperado = {"e1_1d": "confirma", "titulo_errado": "confirma", "e1_30d_lista": "confirma", "e1_30d": "tardia",
                "nada": "sem_evidencia", "anterior": "confirma"}
    ok(all(cl[u][0]["classe"] == esperado[c] for u, c in casos.items()), "classes certas nos 6 tipos de caso")
    ok(all(cl[u][0]["origem_evidencia"] == "e2_listagem" for u, c in casos.items() if c == "e1_30d_lista" and u.startswith("https://www.fa"))
       and all(cl[u][0]["origem_evidencia"] == "e2_inicial" for u, c in casos.items() if c == "e1_30d_lista" and not u.startswith("https://www.fa")),
       "E2: listagem da configuracao e pagina inicial")
    ok(all(cl[u][0]["anterior"] == (1 if c == "anterior" else 0) for u, c in casos.items()), "marca 'anterior' so no caso certo")
    ok(all(cl[u][1]["titulo_confere"] == ("nao" if c == "titulo_errado" else "sim") for u, c in casos.items()
           if c in ("e1_1d", "titulo_errado", "anterior")) if tem_parquet else True, "conferencia do titulo (D5)")
    ok(all(cl[u][1]["e2_feita"] == "0" for u, c in casos.items() if c in ("e1_1d", "anterior", "titulo_errado")),
       "E2 so quando E1 nao confirma")
    kk = sum(1 for c in casos.values() if esperado[c] == "confirma")
    nn = kk + sum(1 for c in casos.values() if esperado[c] == "tardia")
    ok(f"Criterio (entre as com evidencia): {kk} de {nn} =" in out, f"criterio sobre as com evidencia ({kk} de {nn})")
    ok("V-N3': REPROVADA" in out if kk / nn < CRIT_P else "V-N3': APROVADA" in out, "decisao pelo criterio")
    ok("Para gravar" in out and not os.path.exists(os.path.join(root, SAIDA)), "avaliar sem --write nao grava")
    rc, out = roda("avaliar", "--root", root, "--write")
    ok(rc == 0 and os.path.exists(os.path.join(root, SAIDA, "cd07b_vn3_manifesto.json")), "avaliar --write grava")
    saida_txt = "".join(open(os.path.join(root, SAIDA, f), encoding="utf-8").read() for f in os.listdir(os.path.join(root, SAIDA)))
    ok("Titulo da noticia" not in saida_txt, "D2: saida sem titulo")
    rc, out = roda("avaliar", "--root", root, "--write")
    ok(rc == 2, "avaliar de novo nao sobrescreve")

    # 6. paradas: 429 duas vezes; falhas seguidas; robots sem /web/; interrupcao e retomada
    import shutil
    for d in (CACHE, SAIDA):
        shutil.rmtree(os.path.join(root, d))
    cont_srv["429"] = 2
    rc, out = roda("coletar", *rapido, "--write")
    ok(rc == 4 and "pela segunda vez" in out, "429 duas vezes: rodada encerrada (codigo 4)")
    cont_srv["429"] = 0
    # falhas seguidas no meio da coleta: o servidor passa a falhar depois de alguns pedidos
    shutil.rmtree(os.path.join(root, CACHE), ignore_errors=True)
    limite = {"n": cont_srv["n"] + 20}
    orig = H.do_GET

    def falha_depois(self):
        if cont_srv["n"] >= limite["n"]:
            cont_srv["falhar"] = True
        return orig(self)
    H.do_GET = falha_depois
    rc, out = roda("coletar", *rapido, "--write")
    ok(rc == 4 and f"{FALHAS_SEGUIDAS_MAX} pedidos seguidos falharam" in out, "falhas seguidas: rodada encerrada (codigo 4)")
    H.do_GET = orig
    cont_srv["falhar"] = False
    n2 = cont_srv["n"]
    rc, out = roda("coletar", *rapido, "--write")
    ok(rc == 0 and "COLETA: CONCLUIDA" in out, "rodar de novo completa a coleta (retomada pelo cache)")
    ok(cont_srv["n"] - n2 < 200, "a retomada nao refaz o que ja estava no cache")
    shutil.rmtree(os.path.join(root, CACHE))
    cont_srv["robots"] = "noweb"
    rc, out = roda("coletar", *rapido, "--write")
    r2 = list(csv.DictReader(open(os.path.join(root, CACHE, "coleta_resultado.csv"), encoding="utf-8")))
    ok(rc == 0 and "/web/ PROIBIDO" in out and all(r["titulo_confere"] in ("robots_proibe", "nao_baixado") for r in r2)
       and not any(r["t_e2"] for r in r2), "robots sem /web/: sem E2 e sem conferencia do titulo")
    cont_srv["robots"] = "allow"
    shutil.rmtree(os.path.join(root, CACHE))
    # SIGTERM num processo separado
    import subprocess
    pr = subprocess.Popen([sys.executable, me, "coletar", "--write", "--intervalo", "0.3", "--timeout", "3",
                           "--wayback-base", base, "--root", root], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    time.sleep(4)
    pr.send_signal(signal.SIGTERM)
    out = pr.communicate(timeout=60)[0]
    ok(pr.returncode == 130 and "INTERROMPIDA" in out, "SIGTERM: codigo 130")
    n3 = cont_srv["n"]
    rc, out = roda("coletar", *rapido, "--write")
    ok(rc == 0 and "COLETA: CONCLUIDA" in out, "depois do SIGTERM, rodar de novo conclui")
    # incompletos demais
    rows = list(csv.DictReader(open(os.path.join(root, CACHE, "coleta_resultado.csv"), encoding="utf-8")))
    for r in rows[:12]:
        r["completo"], r["t_e1"], r["t_e2"] = "0", "", ""
    with open(os.path.join(root, CACHE, "coleta_resultado.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS_COLETA)
        w.writeheader()
        w.writerows(rows)
    rc, out = roda("avaliar", "--root", root, "--write")
    ok(rc == 2 and "incompletas" in out and not os.path.exists(os.path.join(root, SAIDA)), "mais de 10 incompletas: nao grava")
    srv.shutdown()
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"{MARCA_TESTE}: {'APROVADO' if not falhas else 'REPROVADO'} ({n[0] - len(falhas)} de {n[0]} verificacoes)")
    return 0 if not falhas else 1


def main(argv=None):
    signal.signal(signal.SIGTERM, _interromper)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("modo", nargs="?", choices=["sortear", "coletar", "avaliar"])
    ap.add_argument("--root", default=".")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--progresso")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--n-total", type=int, default=N_TOTAL, help=argparse.SUPPRESS)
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
        return {"sortear": modo_sortear, "coletar": modo_coletar, "avaliar": modo_avaliar}[a.modo](a)
    except Parada as e:
        print(f"PARE: {e}")
        return e.codigo
    except KeyboardInterrupt:
        print("\nINTERROMPIDA: nada foi publicado; o que ja esta no cache e reaproveitado na proxima vez")
        return 130


if __name__ == "__main__":
    sys.exit(main())
