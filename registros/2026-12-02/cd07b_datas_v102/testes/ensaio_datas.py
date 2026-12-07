#!/usr/bin/env python3
"""Ensaio do roteiro rodar_cd07b_datas.sh num projeto falso, com um Wayback simulado (sem rede).
Uso: python ensaio_datas.py <pasta da entrega> <python>"""
import csv, datetime as dt, gzip, hashlib, http.server, json, os, shutil, socketserver, subprocess, sys, tempfile, threading
import urllib.parse

ENT_ORIG, PY = os.path.abspath(sys.argv[1]), sys.argv[2]
falhas, n = [], [0]


def ok(c, nome):
    n[0] += 1
    print(("ok    " if c else "FALHA ") + nome)
    if not c:
        falhas.append(nome)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


tmp = tempfile.mkdtemp(prefix="ensaio_datas_")
proj = os.path.join(tmp, "proj")
ent = os.path.join(tmp, "espelho", "registros", "2026-12-02", "cd07b_datas_v100")
os.makedirs(ent)
for f in ("cd07b_datas.py", "rodar_cd07b_datas.sh"):
    shutil.copy(os.path.join(ENT_ORIG, f), ent)
with open(os.path.join(ent, "SHA256SUMS"), "w") as f:
    for nm in ("cd07b_datas.py", "rodar_cd07b_datas.sh"):
        f.write(f"{sha(os.path.join(ent, nm))}  {nm}\n")
meta_dir = os.path.join(proj, "data/text_corpus/staging/cd07b_textos_v5")
vn3_dir = os.path.join(proj, "data/text_corpus/registry/cd07b_vn3_v1")
for d in (meta_dir, vn3_dir, os.path.join(proj, "config"), os.path.join(proj, "scripts")):
    os.makedirs(d)
open(os.path.join(proj, "config/cd07b_fontes.yaml"), "w").write('contato: "<e-mail removido>"\nfontes: []\n')
linhas, caps = [], []
for f, k, pasta in (("fa", 50, "noticias/"), ("fb", 30, ""), ("fc", 4, "")):
    for i in range(k):
        d = dt.datetime(2020 + i % 6, 1 + i % 12, 1 + i % 27, 9, tzinfo=dt.timezone.utc)
        u = f"https://www.{f}.com.br/{pasta}n-{i}/"
        linhas.append({"url": u, "url_final": u, "fonte": f, "escopo": "principal", "janela": "dentro",
                       "data_publicacao_utc": d.isoformat(), "data_publicacao_origem": "api_wp",
                       "data_atualizacao_utc": (d + dt.timedelta(days=3)).isoformat() if i % 2 else ""})
        uk = f"br,com,{f})/{pasta}n-{i}"
        if i % 3 == 0:
            caps.append((uk, (d + dt.timedelta(days=1)).strftime("%Y%m%d%H%M%S"), "200"))
        elif i % 3 == 1:
            caps.append((uk, (d + dt.timedelta(days=50)).strftime("%Y%m%d%H%M%S"), "200"))
linhas.append({"url": "https://www.fa.com.br/noticias/video/", "url_final": "", "fonte": "fa", "escopo": "video",
               "janela": "dentro", "data_publicacao_utc": "2023-01-01T00:00:00+00:00", "data_publicacao_origem": "api_wp",
               "data_atualizacao_utc": ""})
caps.sort()
pm = os.path.join(meta_dir, "cd07b_textos_meta.csv")
with open(pm, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(linhas[0].keys()))
    w.writeheader()
    w.writerows(linhas)
json.dump({"outputs_sha256": {"cd07b_textos_meta.csv": sha(pm)}}, open(os.path.join(meta_dir, "cd07b_textos_manifesto.json"), "w"))


def grava_vn3(rows):
    p = os.path.join(vn3_dir, "cd07b_vn3.csv")
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "url", "t_e1"])
        w.writeheader()
        w.writerows(rows)
    json.dump({"sha256": {"cd07b_vn3.csv": sha(p)}}, open(os.path.join(vn3_dir, "cd07b_vn3_manifesto.json"), "w"))


def surt(u):
    p = urllib.parse.urlsplit(u if "://" in u else "http://" + u)
    h = p.netloc.lower().removeprefix("www.")
    return ",".join(reversed(h.split("."))) + ")" + urllib.parse.unquote(p.path).lower().rstrip("/")


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def r(self, st, corpo):
        self.send_response(st)
        if corpo:
            corpo = gzip.compress(corpo)
            self.send_header("Content-Encoding", "gzip")
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path)
        if u.path == "/robots.txt":
            return self.r(404, b"")
        q = dict(urllib.parse.parse_qsl(u.query))
        if q.get("matchType") == "prefix":
            pre = surt(q["url"]).rstrip("/") + "/"
            pre = pre if ")/" in pre else pre.replace(")", ")/", 1)
            sel = [c for c in caps if c[0].startswith(pre)]
            pags = [sel[i:i + 20] for i in range(0, len(sel), 20)] or [[]]
            if q.get("showNumPages"):
                return self.r(200, f"{len(pags)}".encode())
            pg = pags[int(q["page"])] if int(q["page"]) < len(pags) else []
            return self.r(200, "".join(f"{a} {b} {c}\n" for a, b, c in pg).encode())
        alvo = surt(q["url"])
        lst = sorted(c for c in caps if c[0] == alvo)[:5]
        return self.r(200, json.dumps([["timestamp", "original", "statuscode"]] + [[c[1], q["url"], c[2]] for c in lst]).encode() if lst else b"[]")


srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), H)
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_address[1]}"
env = dict(os.environ, DATAS_PROJ=proj, DATAS_PY=PY, DATAS_SIM="SIM",
           DATAS_EXTRA=f"--wayback-base {base} --intervalo 0.02 --timeout 3 --pausa-falha 0.02 --espera-429 0.2")
rot = os.path.join(ent, "rodar_cd07b_datas.sh")


def roda(modo, **kw):
    e = dict(env, **kw)
    p = subprocess.run(["bash", rot, modo], env=e, capture_output=True, text=True, timeout=300)
    return p.returncode, p.stdout + p.stderr


grava_vn3([])
rc, out = roda("coletar")
ok(rc == 1 and "rode antes 'instalar'" in out, "coletar antes de instalar: para")
ANTERIOR = os.environ.get("ENSAIO_SCRIPT_100") or os.environ.get("ENSAIO_SCRIPT_101")
if ANTERIOR:
    shutil.copy(ANTERIOR, os.path.join(proj, "scripts/cd07b_datas.py"))
orig_rot = open(rot, encoding="utf-8").read()
open(rot, "a", encoding="utf-8").write("# alterado\n")
rc, out = roda("instalar")
ok(rc == 1 and "nao conferem" in out and (ANTERIOR or not os.path.exists(os.path.join(proj, "scripts/cd07b_datas.py"))),
   "instalar com arquivo alterado na pasta: para sem instalar")
open(rot, "w", encoding="utf-8").write(orig_rot)
rc, out = roda("instalar")
if rc:
    print(out[-1500:])
ok(rc == 0 and "INSTALACAO OK" in out and sha(os.path.join(proj, "scripts/cd07b_datas.py")) == sha(os.path.join(ent, "cd07b_datas.py")),
   "instalar: self-test e copia conferida")
for _rev, _env in (("100", "ENSAIO_SCRIPT_100"), ("101", "ENSAIO_SCRIPT_101")):
    if os.environ.get(_env):
        arq = [d for d in os.listdir(os.path.join(proj, "archive")) if d.startswith(f"CD07b_DATAS_R{_rev}_")] if os.path.isdir(os.path.join(proj, "archive")) else []
        ok(f"A 1.0.{_rev[-1]} foi guardada" in out and len(arq) == 1
           and sha(os.path.join(proj, "archive", arq[0] if arq else "x", "cd07b_datas.py")) == sha(os.environ[_env]),
           f"instalar sobre a 1.0.{_rev[-1]}: guarda a versao anterior em archive/")
rc, out = roda("instalar"); print(out[-1500:]) if rc else None
ok(rc == 0 and "INSTALACAO OK" in out, "instalar de novo (mesmo script): ok")
rc, out = roda("coletar", DATAS_SIM="nao")
ok(rc == 0 and "PREVIA OK" in out and "Nada foi gravado" in out and not os.path.exists(os.path.join(proj, "data/text_corpus/staging/cd07b_datas_cache")),
   "coletar sem SIM: so a previa, nada gravado")
ok("Teste 1: sonda de fa.com.br/noticias/" in out and "Teste 2: pagina 0" in out and "Estimativa da sonda" in out,
   "previa O1: testes de sonda e de pagina, com estimativas")
rc, out = roda("coletar")
ok(rc == 0 and "COLETA: CONCLUIDA" in out and "Resultado da coleta (sem texto) copiado" in out, "coletar com SIM: coleta e espelho")
ok("Plano:" in out and "fa.com.br/noticias/" in out and "prefixo" in out and "passos" in out, "coletar mostra o plano da sonda e a barra")
dc = os.path.join(tmp, "espelho", "registros", "2026-12-02", "cd07b_datas_coleta")
ok(os.path.exists(os.path.join(dc, "coleta_resultado.csv")) and os.path.exists(os.path.join(dc, "SHA256SUMS_wsl.txt")),
   "espelho da coleta com SHA256SUMS_wsl.txt")
rc, out = roda("coletar")
ok(rc == 0 and "ja terminou" in out, "coletar de novo: avisa que terminou")
res = {r["url"]: r for r in csv.DictReader(open(os.path.join(proj, "data/text_corpus/staging/cd07b_datas_cache/coleta_resultado.csv")))}
am = [l for l in linhas if l["escopo"] == "principal"][::7]
ruim = [{"id": f"N{i}", "url": l["url"], "t_e1": res[l["url"]]["t_e1"]} for i, l in enumerate(am)]
ruim[1]["t_e1"] = "2001-01-01T00:00:00+00:00"
grava_vn3(ruim)
rc, out = roda("avaliar")
ok(rc == 1 and "DIFERENCAS" in out and "as datas nao podem ser gravadas" in out and not os.path.exists(os.path.join(proj, "data/text_corpus/registry/cd07b_datas_v1")),
   "avaliar com diferenca na conferencia: para e nao grava")
bom = [{"id": f"N{i}", "url": l["url"], "t_e1": res[l["url"]]["t_e1"]} for i, l in enumerate(am)]
grava_vn3(bom)
rc, out = roda("avaliar", DATAS_SIM="nao")
ok(rc == 0 and f"iguais {len(am)}, diferentes 0" in out and "Nada foi gravado" in out, "avaliar sem SIM: previa com conferencia, nada gravado")
rc, out = roda("avaliar")
saida = os.path.join(proj, "data/text_corpus/registry/cd07b_datas_v1")
ds = os.path.join(tmp, "espelho", "registros", "2026-12-02", "cd07b_datas")
ok(rc == 0 and os.path.exists(os.path.join(saida, "cd07b_datas_manifesto.json")) and os.path.exists(os.path.join(ds, "cd07b_datas.csv")),
   "avaliar com SIM: grava e copia para o espelho")
r = subprocess.run(["sha256sum", "-c", "--quiet", "SHA256SUMS_wsl.txt"], cwd=ds, capture_output=True)
ok(r.returncode == 0, "espelho do resultado confere com SHA256SUMS_wsl.txt")
rows = list(csv.DictReader(open(os.path.join(saida, "cd07b_datas.csv"))))
k1 = sum(1 for l in linhas if l["escopo"] == "principal" and int(l["url"].rstrip("/").split("-")[-1]) % 3 == 0)
ok(len(rows) == 84 and sum(1 for x in rows if x["classe"] == "confirma") == k1, f"84 noticias; confirma = {k1}")
ok(sum(int(x["atualizada_24h"]) for x in rows) == sum(1 for l in linhas if l["escopo"] == "principal" and l["data_atualizacao_utc"]),
   "U1 na saida")
rc, out = roda("avaliar")
ok(rc == 0 and "ja foram gravadas" in out, "avaliar de novo: mostra o resumo, nao regrava")
srv.shutdown()
shutil.rmtree(tmp, ignore_errors=True)
print(f"ENSAIO DATAS: {n[0] - len(falhas)} de {n[0]}" + (" (FALHAS: " + "; ".join(falhas) + ")" if falhas else ""))
sys.exit(1 if falhas else 0)
