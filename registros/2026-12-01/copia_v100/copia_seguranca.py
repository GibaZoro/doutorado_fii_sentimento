#!/usr/bin/env python3
"""Copia de seguranca do projeto para um HD externo.

Proposta: claude/proposta_paralelo_vn3_copia_dup_v1.md, item C ("ok" do usuario em 01/12/2026, 10h18: C1a e C2).

Modos:
  previa       mede o que seria copiado e confere o destino (nada e gravado)
  copiar       copia completa numa pasta nova  <destino>/<AAAAMMDD_HHMMSS>_completa/   (com --write)
  incremental  so arquivos novos ou alterados desde a ultima copia concluida, numa pasta nova
               <destino>/<AAAAMMDD_HHMMSS>_incremental/   (com --write)
  verificar    rele do HD todos os arquivos da ultima copia (ou de --copia) e confere o sha256

Regras:
  - nunca sobrescreve uma copia: cada execucao cria uma pasta nova; uma copia interrompida e retomada
    na mesma pasta (so ela), pulando o que ja foi conferido;
  - cada arquivo: sha256 durante a leitura, gravacao como .parcial com fsync, renomeacao, releitura do
    destino e conferencia do sha256; se nao bater, uma nova tentativa; depois disso, fica na lista de falhas;
  - arquivo alterado durante a copia (tamanho ou data): copiado de novo no fim; se mudar outra vez, fica
    como "em uso";
  - incremental: o arquivo com o mesmo tamanho e a mesma data da copia anterior tem o sha256 recalculado
    na origem (a menos de --sem-conferir-origem); se o sha256 mudou sem mudar a data, ele e copiado de novo
    e relatado (possivel corrupcao);
  - o catalogo (_copia/catalogo.csv) lista todos os arquivos do projeto naquele momento e, para cada um,
    a pasta do HD que guarda a copia; restaurar = copiar a completa e depois as incrementais, em ordem;
  - conferencia com os sha256 ja registrados no projeto (SHA256SUMS e manifestos .json): so relato.
So biblioteca padrao do Python.
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unicodedata

VERSAO = "1.0.0"
MARCA_TESTE = "COPIA-SEGURANCA-TESTE"
CHUNK = 8 * 1024 * 1024
EXCLUIR_DIRS = {"__pycache__", ".cache", ".ipynb_checkpoints", "node_modules", ".pytest_cache", ".mypy_cache"}
EXCLUIR_REL = {"logs/copia"}   # o log e o progresso da propria copia mudam enquanto ela roda
NUVEM = ("onedrive", "google drive", "googledrive", "dropbox", "icloud", "meu drive", "my drive")
RESERVADOS = {"con", "prn", "aux", "nul"} | {f"com{i}" for i in range(1, 10)} | {f"lpt{i}" for i in range(1, 10)}
INVALIDOS_WIN = set('<>:"\\|?*')
LIMITE_FAT32 = int(os.environ.get("COPIA_TESTE_LIMITE_FAT32", str(4 * 1024 ** 3 - 1)))
FOLGA = 1.10
RAW = "data/text_corpus/raw"
PASTA_RE = re.compile(r"^(\d{8}_\d{6})_(completa|incremental)$")
CAMPOS_CAT = ["caminho", "bytes", "mtime_ns", "sha256", "pasta"]


class Parada(Exception):
    """Erro esperado: a mensagem vai para a tela e o codigo de saida e 2."""


def _interromper(signum, frame):
    raise KeyboardInterrupt


# ----------------------------------------------------------------------------------------------- utilidades
def agora():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def gb(n):
    return f"{n / 1024 ** 3:,.2f} GB".replace(",", "X").replace(".", ",").replace("X", ".")


def num(n):
    return f"{n:,}".replace(",", ".")


def sha_arquivo(caminho, cb=None):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        while True:
            b = f.read(CHUNK)
            if not b:
                break
            h.update(b)
            if cb:
                cb(len(b))
    return h.hexdigest()


def gravar_json_atomico(caminho, obj):
    tmp = caminho + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, caminho)


class Progresso:
    """JSON lido pela barra do roteiro: bytes feitos/total, regravado no maximo 1 vez por segundo."""

    def __init__(self, caminho, total, etapa):
        self.caminho, self.total, self.etapa = caminho, max(int(total), 1), etapa
        self.feitos, self.t0, self.ult = 0, time.time(), 0.0
        self.arquivos, self.arquivos_total = 0, 0
        self.gravar(forcar=True)

    def soma(self, n):
        self.feitos += n
        self.gravar()

    def gravar(self, forcar=False, terminado=False):
        if not self.caminho:
            return
        t = time.time()
        if not forcar and not terminado and t - self.ult < 1.0:
            return
        self.ult = t
        dec = t - self.t0
        if terminado:
            self.feitos = self.total
        eta = None
        if self.feitos > 0 and dec > 20:
            eta = dec * (self.total - self.feitos) / self.feitos
        try:
            gravar_json_atomico(self.caminho, {
                "etapa": self.etapa, "feitos": min(self.feitos, self.total), "total": self.total,
                "arquivos": self.arquivos, "arquivos_total": self.arquivos_total,
                "decorrido_s": round(dec, 1), "eta_s": None if eta is None else round(eta),
                "terminado": terminado})
        except OSError:
            pass


# ----------------------------------------------------------------------------------------------- origem
def varrer(proj, escopo):
    """Arquivos regulares da origem: {caminho_relativo: (bytes, mtime_ns)}, mais links e ignorados."""
    raiz = proj if escopo == "projeto" else os.path.join(proj, RAW)
    if not os.path.isdir(raiz):
        raise Parada(f"origem nao encontrada: {raiz}")
    arquivos, links, ignorados, excluidos = {}, [], [], []
    pilha = [raiz]
    while pilha:
        d = pilha.pop()
        try:
            ents = list(os.scandir(d))
        except OSError as e:
            ignorados.append((os.path.relpath(d, proj), f"pasta ilegivel: {e}"))
            continue
        for e in ents:
            rel = os.path.relpath(e.path, proj).replace(os.sep, "/")
            if e.is_symlink():
                links.append((rel, os.readlink(e.path)))
            elif e.is_dir(follow_symlinks=False):
                if e.name in EXCLUIR_DIRS or e.name.startswith(".venv") or rel in EXCLUIR_REL:
                    excluidos.append(rel)
                else:
                    pilha.append(e.path)
            elif e.is_file(follow_symlinks=False):
                if e.name.endswith(".parcial"):
                    excluidos.append(rel)
                    continue
                st = e.stat(follow_symlinks=False)
                arquivos[rel] = (st.st_size, st.st_mtime_ns)
            else:
                ignorados.append((rel, "nao e arquivo comum"))
    return arquivos, sorted(links), sorted(ignorados), sorted(excluidos)


def problemas_de_nome(arquivos):
    """Nomes que o Windows (NTFS) nao aceita ou confunde: maiusculas/minusculas, reservados, caracteres."""
    colisoes, reservados, invalidos = [], [], []
    vistos = {}
    for rel in arquivos:
        partes = rel.split("/")
        for i in range(len(partes)):
            pref = "/".join(partes[: i + 1])
            chave = unicodedata.normalize("NFC", pref).casefold()
            ant = vistos.setdefault(chave, pref)
            if ant != pref:
                colisoes.append((ant, pref))
        for p in partes:
            base = p.split(".")[0].casefold()
            if base in RESERVADOS:
                reservados.append(rel)
            if any(c in INVALIDOS_WIN for c in p) or p.endswith((" ", ".")):
                invalidos.append(rel)
    return sorted(set(colisoes)), sorted(set(reservados)), sorted(set(invalidos))


def tamanhos_por_pasta(arquivos):
    tops = {}
    for rel, (b, _) in arquivos.items():
        partes = rel.split("/")
        if partes[0] == "data" and len(partes) > 3 and partes[1] == "text_corpus":
            chave = "/".join(partes[:3])
        elif len(partes) > 1:
            chave = partes[0] + "/"
        else:
            chave = "(raiz)"
        n, s = tops.get(chave, (0, 0))
        tops[chave] = (n + 1, s + b)
    return dict(sorted(tops.items(), key=lambda kv: -kv[1][1]))


def registros_do_projeto(proj, arquivos):
    """sha256 ja registrados no projeto: listas SHA256SUMS* e manifestos .json -> {caminho: {sha, fontes}}."""
    hexre = re.compile(r"^[0-9a-f]{64}$")
    reg = {}

    def anota(rel, sha, fonte):
        rel = os.path.normpath(rel).replace(os.sep, "/")
        if rel in arquivos and hexre.match(sha):
            reg.setdefault(rel, []).append((sha, fonte))

    for rel in list(arquivos):
        nome = rel.rsplit("/", 1)[-1]
        pasta = rel.rsplit("/", 1)[0] if "/" in rel else ""
        if arquivos[rel][0] > 50 * 1024 ** 2:
            continue
        caminho = os.path.join(proj, rel)
        if nome.upper().startswith("SHA256SUMS"):
            try:
                linhas = open(caminho, encoding="utf-8", errors="replace").read().splitlines()
            except OSError:
                continue
            for ln in linhas:
                m = re.match(r"^([0-9a-f]{64})\s+\*?(.+?)\s*$", ln)
                if m:
                    alvo = m.group(2)
                    for cand in (os.path.join(pasta, alvo), alvo):
                        if os.path.normpath(cand).replace(os.sep, "/") in arquivos:
                            anota(cand, m.group(1), rel)
                            break
        elif nome.endswith(".json") and ("manifest" in nome.lower() or "manifesto" in nome.lower()):
            try:
                obj = json.load(open(caminho, encoding="utf-8"))
            except (OSError, ValueError):
                continue

            def anda(o):
                if isinstance(o, dict):
                    alvo, sha = None, None
                    for k, v in o.items():
                        if isinstance(v, str) and hexre.match(v) and "sha" in k.lower():
                            sha = v
                        if isinstance(v, str) and k.lower() in ("arquivo", "caminho", "path", "file", "nome",
                                                                "arquivo_warc", "warc", "warc_arquivo"):
                            alvo = v
                    if sha and alvo:
                        for cand in (os.path.join(pasta, alvo), alvo):
                            if os.path.normpath(cand).replace(os.sep, "/") in arquivos:
                                anota(cand, sha, rel)
                                break
                    for k, v in o.items():
                        if isinstance(v, str) and hexre.match(v) and ("." in k or "/" in k):
                            for cand in (os.path.join(pasta, k), k):
                                if os.path.normpath(cand).replace(os.sep, "/") in arquivos:
                                    anota(cand, v, rel)
                                    break
                        else:
                            anda(v)
                elif isinstance(o, list):
                    for v in o:
                        anda(v)

            anda(obj)
    return reg


# ----------------------------------------------------------------------------------------------- destino
def ponto_de_montagem(caminho):
    p = os.path.abspath(caminho)
    while not os.path.ismount(p):
        p = os.path.dirname(p)
    tipo, opcoes = "?", ""
    try:
        for ln in open("/proc/mounts", encoding="utf-8"):
            c = ln.split()
            if len(c) >= 4 and c[1].replace("\\040", " ") == p:
                tipo, opcoes = c[2], c[3]
    except OSError:
        pass
    return p, tipo, opcoes


def letra_windows(base):
    m = re.match(r"^/mnt/([a-zA-Z])(/|$)", os.path.abspath(base))
    return m.group(1).upper() if m else None


def sistema_de_arquivos(base):
    if os.environ.get("COPIA_TESTE_FS"):
        return os.environ["COPIA_TESTE_FS"]
    letra = letra_windows(base)
    if not letra or not shutil.which("powershell.exe"):
        return "?"
    try:
        r = subprocess.run(["powershell.exe", "-NoProfile", "-Command",
                            f"(Get-Volume -DriveLetter {letra}).FileSystem"],
                           capture_output=True, text=True, timeout=30)
        return (r.stdout or "").strip() or "?"
    except (OSError, subprocess.SubprocessError):
        return "?"


def existente_mais_proximo(p):
    p = os.path.abspath(p)
    while not os.path.exists(p):
        p = os.path.dirname(p)
    return p


def conferir_destino(proj, base, permitir_mesmo_disco=False):
    """Para (Parada) se o destino for inseguro. Devolve um dicionario com o que foi conferido."""
    base = os.path.abspath(base)
    info = {"destino": base}
    baixo = base.casefold()
    if any(n in baixo for n in NUVEM):
        raise Parada(f"o destino parece estar numa pasta sincronizada com nuvem ({base}); a regra D2 nao permite")
    if os.path.commonpath([os.path.abspath(proj), base]) == os.path.abspath(proj):
        raise Parada("o destino esta dentro do projeto")
    ex = existente_mais_proximo(base)
    if not permitir_mesmo_disco:
        letra = letra_windows(base)
        if letra is None:
            raise Parada(f"o destino precisa ser uma unidade do Windows montada em /mnt/<letra> ({base})")
        if letra == "C":
            raise Parada("o destino esta no C:, o mesmo disco fisico do WSL; use o HD externo")
        if not os.path.ismount(f"/mnt/{letra.lower()}"):
            raise Parada(f"a unidade {letra}: nao esta montada em /mnt/{letra.lower()}")
        if os.stat(ex).st_dev == os.stat(proj).st_dev:
            raise Parada("o destino esta no mesmo dispositivo do projeto")
        mp, tipo, opc = ponto_de_montagem(ex)
        info.update({"montagem": mp, "tipo_montagem": tipo, "opcoes_montagem": opc})
    livre = int(os.environ.get("COPIA_TESTE_LIVRE_BYTES", shutil.disk_usage(ex).free))
    info["livre_bytes"] = livre
    info["sistema_arquivos"] = sistema_de_arquivos(base)
    return info


def copias_existentes(base):
    if not os.path.isdir(base):
        return []
    out = []
    for nome in sorted(os.listdir(base)):
        m = PASTA_RE.match(nome)
        if not m:
            continue
        est = os.path.join(base, nome, "_copia", "estado.json")
        try:
            e = json.load(open(est, encoding="utf-8"))
        except (OSError, ValueError):
            e = {"status": "sem_estado"}
        out.append((nome, m.group(2), e))
    return out


def ultima_concluida(base):
    ok = [c for c in copias_existentes(base) if str(c[2].get("status", "")).startswith("concluida")]
    return ok[-1] if ok else None


def em_andamento(base):
    for nome, tipo, e in copias_existentes(base):
        if e.get("status") == "em_andamento":
            return nome, tipo, e
    return None


def ler_catalogo(pasta):
    cat = {}
    with open(os.path.join(pasta, "_copia", "catalogo.csv"), encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            cat[r["caminho"]] = (int(r["bytes"]), int(r["mtime_ns"]), r["sha256"], r["pasta"])
    return cat


# ----------------------------------------------------------------------------------------------- previa
def montar_plano(proj, base, escopo, tipo, conferir_origem):
    arquivos, links, ignorados, excluidos = varrer(proj, escopo)
    plano = {"arquivos": arquivos, "links": links, "ignorados": ignorados, "excluidos": excluidos,
             "tipo": tipo, "escopo": escopo, "anterior": None, "copiar": sorted(arquivos),
             "candidatos_iguais": [], "removidos": []}
    if tipo == "incremental":
        ult = ultima_concluida(base)
        if not ult:
            raise Parada("nao ha copia concluida no destino; a primeira tem de ser completa ('copiar')")
        if ult[2].get("escopo") != escopo:
            raise Parada(f"a ultima copia ({ult[0]}) tem escopo '{ult[2].get('escopo')}', diferente de '{escopo}'")
        cat = ler_catalogo(os.path.join(base, ult[0]))
        plano["anterior"] = ult[0]
        plano["catalogo_anterior"] = cat
        copiar, iguais = [], []
        for rel, (b, m) in sorted(arquivos.items()):
            c = cat.get(rel)
            if c and c[0] == b and c[1] == m:
                iguais.append(rel)
            else:
                copiar.append(rel)
        plano["copiar"], plano["candidatos_iguais"] = copiar, iguais
        plano["removidos"] = sorted(set(cat) - set(arquivos))
    plano["bytes_copiar"] = sum(arquivos[r][0] for r in plano["copiar"])
    plano["bytes_conferir"] = sum(arquivos[r][0] for r in plano["candidatos_iguais"]) if conferir_origem else 0
    return plano


def imprimir_previa(proj, base, plano, info, permitir_mesmo_disco):
    arquivos = plano["arquivos"]
    total = sum(b for b, _ in arquivos.values())
    print(f"Copia de seguranca {VERSAO} - previa ({plano['tipo']}, escopo {plano['escopo']}); nada e gravado")
    print(f"Origem: {proj}")
    print(f"Destino: {base}")
    print(f"Arquivos na origem: {num(len(arquivos))} ({gb(total)})")
    print("Por pasta (arquivos, tamanho):")
    for k, (n, s) in tamanhos_por_pasta(arquivos).items():
        print(f"  {k:<45} {num(n):>8}  {gb(s):>12}")
    if plano["excluidos"]:
        ex = [e for e in plano["excluidos"] if "/" not in e.rstrip("/")] or plano["excluidos"]
        print(f"Fora da copia (ambiente e caches): {len(plano['excluidos'])} itens, por exemplo {', '.join(ex[:5])}")
    if plano["links"]:
        print(f"Links simbolicos (registrados no catalogo, nao copiados): {len(plano['links'])}")
    if plano["ignorados"]:
        print(f"Ignorados (nao sao arquivos comuns ou sem leitura): {len(plano['ignorados'])}")
    if arquivos:
        maior = max(arquivos.items(), key=lambda kv: kv[1][0])
        print(f"Maior arquivo: {maior[0]} ({gb(maior[1][0])})")
    if plano["tipo"] == "incremental":
        print(f"Copia anterior: {plano['anterior']}")
        print(f"  iguais pelo tamanho e pela data: {num(len(plano['candidatos_iguais']))}")
        print(f"  novos ou alterados (serao copiados): {num(len(plano['copiar']))} ({gb(plano['bytes_copiar'])})")
        print(f"  removidos desde a anterior (so relatados): {num(len(plano['removidos']))}")
    else:
        print(f"Serao copiados: {num(len(plano['copiar']))} arquivos ({gb(plano['bytes_copiar'])})")
    print(f"Espaco livre no destino: {gb(info['livre_bytes'])}; necessario com 10% de folga: {gb(plano['bytes_copiar'] * FOLGA)}")
    print(f"Sistema de arquivos do destino: {info['sistema_arquivos']}"
          + ("" if permitir_mesmo_disco else f" (montagem {info.get('tipo_montagem', '?')} em {info.get('montagem', '?')})"))
    anteriores = copias_existentes(base)
    if anteriores:
        print("Copias ja existentes no destino:")
        for nome, tipo, e in anteriores:
            print(f"  {nome}  {e.get('status', '?')}")
    print("D2: a copia leva os WARC e os parquets com texto de noticias para o HD. Mantenha o HD fora de pastas")
    print("    sincronizadas com nuvem e nao copie nada dele para o espelho.")


def conferir_plano(plano, info):
    """Paradas que dependem do plano (espaco, FAT32, nomes)."""
    col, res, inv = problemas_de_nome(plano["arquivos"])
    if col:
        a, b = col[0]
        raise Parada(f"{len(col)} nomes diferem so em maiusculas/minusculas (o Windows confunde), por exemplo {a} e {b}")
    if res:
        raise Parada(f"{len(res)} arquivos com nome reservado do Windows, por exemplo {res[0]}")
    if inv:
        print(f"AVISO: {len(inv)} nomes com caracteres que o Windows nao aceita (o WSL converte), por exemplo {inv[0]}")
    if plano["bytes_copiar"] * FOLGA > info["livre_bytes"]:
        raise Parada(f"espaco insuficiente no destino: livre {gb(info['livre_bytes'])}, "
                     f"necessario {gb(plano['bytes_copiar'] * FOLGA)} (copia + 10%)")
    fs = str(info.get("sistema_arquivos", "?")).upper()
    if fs.startswith("FAT") and fs != "EXFAT":
        grandes = [r for r in plano["copiar"] if plano["arquivos"][r][0] > LIMITE_FAT32]
        if grandes:
            raise Parada(f"o destino e {fs} e {len(grandes)} arquivos passam de 4 GiB, por exemplo {grandes[0]}")
        print(f"AVISO: o destino e {fs} (limite de 4 GiB por arquivo); nenhum arquivo passa disso agora")
    if fs == "?":
        print("AVISO: nao foi possivel saber o sistema de arquivos do destino (NTFS e exFAT servem)")


# ----------------------------------------------------------------------------------------------- copia
class Copiador:
    def __init__(self, proj, base, pasta, plano, progresso, conferir_origem):
        self.proj, self.base, self.pasta, self.plano = proj, base, pasta, plano
        self.dir = os.path.join(base, pasta)
        self.meta = os.path.join(self.dir, "_copia")
        self.prog = progresso
        self.conferir_origem = conferir_origem
        self.falhas, self.em_uso, self.alterados_sem_data = [], [], []
        self.feitos = {}
        self._fe, self._n_desde_sync, self._t_sync = None, 0, time.time()

    # registro incremental do que ja foi conferido (para retomar)
    def abrir_feitos(self):
        caminho = os.path.join(self.meta, "feitos.csv")
        if os.path.exists(caminho):
            with open(caminho, encoding="utf-8", newline="") as f:
                for r in csv.reader(f):
                    if len(r) == 4 and re.match(r"^[0-9a-f]{64}$", r[3]):
                        self.feitos[r[0]] = (int(r[1]), int(r[2]), r[3])
        self._fe = open(caminho, "a", encoding="utf-8", newline="")
        self._w = csv.writer(self._fe)

    def anota_feito(self, rel, b, m, sha):
        self.feitos[rel] = (b, m, sha)
        self._w.writerow([rel, b, m, sha])
        self._fe.flush()
        self._n_desde_sync += 1
        if self._n_desde_sync >= 200 or time.time() - self._t_sync > 30:
            os.fsync(self._fe.fileno())
            self._n_desde_sync, self._t_sync = 0, time.time()

    def fechar_feitos(self):
        if self._fe:
            self._fe.flush()
            os.fsync(self._fe.fileno())
            self._fe.close()
            self._fe = None

    def _teste_hook(self, nome, rel, caminho):
        alvo = os.environ.get(nome)
        if alvo and alvo == rel:
            if os.environ.get(nome + "_SEMPRE") != "1":
                os.environ[nome] = ""   # uma vez so
            if nome == "COPIA_TESTE_ALTERAR":
                with open(caminho, "r+b") as f:
                    f.write(b"Z")
            elif nome == "COPIA_TESTE_CORROMPER":
                with open(caminho, "r+b") as f:
                    f.write(b"X")

    def copiar_um(self, rel):
        """'ok' | 'alterado' | 'releitura'. O destino desta copia nunca e de outra copia."""
        src = os.path.join(self.proj, rel)
        dst = os.path.join(self.dir, rel)
        st0 = os.stat(src)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        tmp = dst + ".parcial"
        h = hashlib.sha256()
        with open(src, "rb") as fi, open(tmp, "wb") as fo:
            primeiro = True
            while True:
                b = fi.read(CHUNK)
                if not b:
                    break
                if primeiro:
                    self._teste_hook("COPIA_TESTE_ALTERAR", rel, src)
                    primeiro = False
                h.update(b)
                fo.write(b)
                self.prog.soma(len(b))
                if os.environ.get("COPIA_TESTE_LENTO"):
                    time.sleep(float(os.environ["COPIA_TESTE_LENTO"]))
            fo.flush()
            os.fsync(fo.fileno())
        st1 = os.stat(src)
        if (st0.st_size, st0.st_mtime_ns) != (st1.st_size, st1.st_mtime_ns) or os.path.getsize(tmp) != st0.st_size:
            os.remove(tmp)
            return "alterado", None
        if os.path.exists(dst):
            # so acontece ao retomar esta mesma copia (renomeado, mas nao anotado em feitos.csv)
            os.remove(dst)
        os.replace(tmp, dst)
        self._teste_hook("COPIA_TESTE_CORROMPER", rel, dst)
        sha_dst = sha_arquivo(dst, self.prog.soma)
        if sha_dst != h.hexdigest():
            return "releitura", None
        return "ok", (st0.st_size, st0.st_mtime_ns, h.hexdigest())

    def copiar_um_seguro(self, rel):
        try:
            return self.copiar_um(rel)
        except OSError as e:
            self.falhas.append((rel, f"erro de leitura ou gravacao: {e}"))
            return "erro", None

    def executar(self):
        lista = [r for r in self.plano["copiar"] if r not in self.feitos]
        ja = len(self.plano["copiar"]) - len(lista)
        if ja:
            self.prog.soma(2 * sum(self.feitos[r][0] for r in self.plano["copiar"] if r in self.feitos))
        self.prog.arquivos = ja
        self.prog.arquivos_total = len(self.plano["copiar"]) + len(self.plano["candidatos_iguais"])
        parar_apos = int(os.environ.get("COPIA_TESTE_PARAR_APOS", "0") or 0)
        novos = 0
        repetir = []
        for rel in lista:
            r, dados = self.copiar_um_seguro(rel)
            if r == "releitura":
                r, dados = self.copiar_um_seguro(rel)
                if r == "releitura":
                    self.falhas.append((rel, "sha256 do destino diferente da origem, 2 tentativas"))
            if r == "alterado":
                repetir.append(rel)
            elif r == "ok":
                self.anota_feito(rel, *dados)
            self.prog.arquivos += 1
            novos += 1
            if parar_apos and novos >= parar_apos:
                raise KeyboardInterrupt
        for rel in repetir:
            r, dados = self.copiar_um_seguro(rel)
            if r == "ok":
                self.anota_feito(rel, *dados)
            elif r == "alterado":
                self.em_uso.append(rel)
            else:
                self.falhas.append((rel, "sha256 do destino diferente da origem"))

    def conferir_iguais(self, cat_ant):
        """Incremental: rele na origem os arquivos com mesmo tamanho e data; sha256 diferente -> copia."""
        self.prog.etapa = "conferindo a origem"
        extra = []
        for rel in self.plano["candidatos_iguais"]:
            sha = sha_arquivo(os.path.join(self.proj, rel), self.prog.soma)
            if sha != cat_ant[rel][2]:
                self.alterados_sem_data.append(rel)
                extra.append(rel)
            self.prog.arquivos += 1
        return extra


def escrever_saidas(cop, plano, inicio, fim, cat_ant, conferir_origem, script_sha, reg):
    meta = cop.meta
    catalogo = {}
    for rel, (b, m) in plano["arquivos"].items():
        if rel in cop.feitos:
            fb, fm, fs = cop.feitos[rel]
            catalogo[rel] = (fb, fm, fs, cop.pasta)
        elif cat_ant and rel in cat_ant and rel in plano["candidatos_iguais"] and rel not in cop.alterados_sem_data:
            catalogo[rel] = cat_ant[rel]
    with open(os.path.join(meta, "catalogo.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(CAMPOS_CAT)
        for rel in sorted(catalogo):
            w.writerow([rel, *catalogo[rel]])
    with open(os.path.join(meta, "SHA256SUMS"), "w", encoding="utf-8") as f:
        for rel in sorted(cop.feitos):
            f.write(f"{cop.feitos[rel][2]}  {rel}\n")
    with open(os.path.join(meta, "links.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["caminho", "alvo"])
        w.writerows(plano["links"])
    with open(os.path.join(meta, "removidos.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["caminho"])
        w.writerows([[r] for r in plano["removidos"]])
    with open(os.path.join(meta, "falhas.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["caminho", "motivo"])
        w.writerows(cop.falhas)
        w.writerows([[r, "em uso: mudou durante a copia, duas vezes"] for r in cop.em_uso])
    div = []
    conf = 0
    for rel, lst in sorted(reg.items()):
        sha_cat = catalogo.get(rel, (0, 0, None, None))[2]
        if sha_cat is None:
            continue
        for sha, fonte in lst:
            if sha == sha_cat:
                conf += 1
            else:
                div.append((rel, fonte, sha, sha_cat))
    with open(os.path.join(meta, "registros_divergentes.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["caminho", "registrado_em", "sha256_registrado", "sha256_atual"])
        w.writerows(div)
    faltam = sorted(set(plano["arquivos"]) - set(catalogo))
    if cop.falhas or set(faltam) - set(cop.em_uso):
        status = "concluida_com_falhas"
    elif cop.em_uso:
        status = "concluida_com_arquivos_em_uso"
    else:
        status = "concluida"
    manifesto = {
        "script": "copia_seguranca.py", "versao": VERSAO, "sha256_script": script_sha,
        "tipo": plano["tipo"], "escopo": plano["escopo"], "origem": cop.proj, "destino": cop.dir,
        "copia_anterior": plano["anterior"], "inicio": inicio, "fim": fim, "status": status,
        "arquivos_na_origem": len(plano["arquivos"]),
        "bytes_na_origem": sum(b for b, _ in plano["arquivos"].values()),
        "arquivos_copiados": len(cop.feitos), "bytes_copiados": sum(v[0] for v in cop.feitos.values()),
        "arquivos_de_copias_anteriores": len(catalogo) - len(cop.feitos),
        "alterados_sem_mudar_data": cop.alterados_sem_data,
        "conferencia_da_origem_no_incremental": conferir_origem if plano["tipo"] == "incremental" else None,
        "removidos_desde_a_anterior": len(plano["removidos"]),
        "falhas": len(cop.falhas), "em_uso": len(cop.em_uso), "sem_copia": len(faltam),
        "links_simbolicos": len(plano["links"]), "ignorados": len(plano["ignorados"]),
        "fora_da_copia": sorted(set(e.rsplit("/", 1)[-1] for e in plano["excluidos"])),
        "registros_conferidos": conf, "registros_divergentes": len(div),
        "python": sys.version.split()[0],
        "sha256": {n: sha_arquivo(os.path.join(meta, n)) for n in
                   ("catalogo.csv", "SHA256SUMS", "links.csv", "removidos.csv", "falhas.csv",
                    "registros_divergentes.csv")},
    }
    gravar_json_atomico(os.path.join(meta, "manifesto_copia.json"), manifesto)
    return manifesto, catalogo, div, faltam


def rodar_copia(args, tipo):
    proj = os.path.abspath(args.root)
    base = os.path.abspath(args.destino)
    info = conferir_destino(proj, base, args.permitir_mesmo_disco)
    conferir_origem = not args.sem_conferir_origem
    retomada = em_andamento(base) if os.path.isdir(base) else None
    if retomada and retomada[1] != ("completa" if tipo == "completa" else "incremental"):
        raise Parada(f"ha uma copia {retomada[1]} interrompida ({retomada[0]}); termine-a com o modo dela antes")
    if retomada and retomada[2].get("escopo") != args.escopo:
        raise Parada(f"ha uma copia interrompida ({retomada[0]}) com outro escopo ({retomada[2].get('escopo')})")
    if tipo == "incremental" and retomada:
        # retomar um incremental: a base dele e a anterior registrada no estado
        pass
    plano = montar_plano(proj, base, args.escopo, tipo, conferir_origem)
    if retomada and tipo == "incremental" and retomada[2].get("copia_anterior") != plano["anterior"]:
        raise Parada("a copia incremental interrompida tem outra copia anterior; nada foi feito")
    if not args.write:
        imprimir_previa(proj, base, plano, info, args.permitir_mesmo_disco)
        if retomada:
            print(f"Ha uma copia interrompida ({retomada[0]}): com --write ela e retomada, sem repetir o que ja foi conferido.")
        conferir_plano(plano, info)
        print("PREVIA OK")
        print("Para gravar: acrescente --write")
        return 0
    conferir_plano(plano, info)
    if retomada:
        pasta = retomada[0]
        inicio = retomada[2].get("inicio", agora())
        print(f"Retomando a copia interrompida {pasta}")
    else:
        for _ in range(5):   # o nome tem o segundo; outra copia no mesmo segundo espera o seguinte
            carimbo = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
            pasta = f"{carimbo}_{'completa' if tipo == 'completa' else 'incremental'}"
            if not os.path.exists(os.path.join(base, pasta)):
                break
            time.sleep(1.0)
        else:
            raise Parada(f"a pasta {pasta} ja existe no destino; nada foi feito")
        os.makedirs(os.path.join(base, pasta, "_copia"))   # falha se ja existir: nunca reaproveita
        inicio = agora()
    print(f"PASTA_COPIA={pasta}", flush=True)
    estado_arq = os.path.join(base, pasta, "_copia", "estado.json")
    estado = {"status": "em_andamento", "tipo": tipo, "escopo": args.escopo, "inicio": inicio,
              "copia_anterior": plano["anterior"], "versao": VERSAO}
    gravar_json_atomico(estado_arq, estado)
    total = 2 * plano["bytes_copiar"] + plano["bytes_conferir"]
    prog = Progresso(args.progresso, total, "copiando")
    prog.arquivos_total = len(plano["copiar"]) + len(plano["candidatos_iguais"])
    cop = Copiador(proj, base, pasta, plano, prog, conferir_origem)
    cop.abrir_feitos()
    try:
        if tipo == "incremental" and conferir_origem:
            extra = cop.conferir_iguais(plano["catalogo_anterior"])
            if extra:
                plano["copiar"] = sorted(set(plano["copiar"]) | set(extra))
                prog.total += 2 * sum(plano["arquivos"][r][0] for r in extra)
            prog.etapa = "copiando"
        cop.executar()
    except KeyboardInterrupt:
        cop.fechar_feitos()
        print(f"\nINTERROMPIDA: {len(cop.feitos)} arquivos conferidos ficam anotados; rode de novo para retomar {pasta}")
        return 130
    cop.fechar_feitos()
    prog.etapa = "gravando o catalogo"
    prog.gravar(forcar=True)
    script_sha = sha_arquivo(os.path.abspath(__file__))
    reg = registros_do_projeto(proj, plano["arquivos"])
    man, catalogo, div, faltam = escrever_saidas(cop, plano, inicio, agora(),
                                                 plano.get("catalogo_anterior"), conferir_origem, script_sha, reg)
    estado.update({"status": man["status"], "fim": man["fim"]})
    gravar_json_atomico(estado_arq, estado)
    prog.gravar(terminado=True)
    print(f"Copia {man['tipo']} gravada em {cop.dir}")
    print(f"  arquivos copiados e conferidos (sha256 na leitura e na releitura): {num(man['arquivos_copiados'])} "
          f"({gb(man['bytes_copiados'])})")
    if tipo == "incremental":
        print(f"  mantidos das copias anteriores: {num(man['arquivos_de_copias_anteriores'])}")
        print(f"  alterados sem mudar a data (copiados de novo): {len(man['alterados_sem_mudar_data'])}")
        print(f"  removidos desde a anterior: {man['removidos_desde_a_anterior']}")
    print(f"  falhas: {man['falhas']}; em uso: {man['em_uso']}; sem copia: {man['sem_copia']}")
    if man["em_uso"]:
        print(f"  {man['em_uso']} arquivos mudaram durante a copia (outro trabalho rodando?); ficam para o proximo incremental")
    print(f"  sha256 ja registrados no projeto: {man['registros_conferidos']} conferem, "
          f"{man['registros_divergentes']} divergem (lista em _copia/registros_divergentes.csv)")
    print(f"STATUS: {man['status'].upper()}")
    return 3 if man["status"] == "concluida_com_falhas" else 0


# ----------------------------------------------------------------------------------------------- verificar
def rodar_verificar(args):
    base = os.path.abspath(args.destino)
    alvo = args.copia or (ultima_concluida(base) or (None,))[0]
    if not alvo:
        raise Parada("nenhuma copia concluida no destino")
    cat = ler_catalogo(os.path.join(base, alvo))
    total = sum(v[0] for v in cat.values())
    prog = Progresso(args.progresso, total, "relendo o HD")
    prog.arquivos_total = len(cat)
    ok, ruins, ausentes = 0, [], []
    try:
        for rel, (b, m, sha, pasta) in sorted(cat.items()):
            caminho = os.path.join(base, pasta, rel)
            if not os.path.isfile(caminho):
                ausentes.append(rel)
            elif os.path.getsize(caminho) != b or sha_arquivo(caminho, prog.soma) != sha:
                ruins.append(rel)
            else:
                ok += 1
            prog.arquivos += 1
    except KeyboardInterrupt:
        print("\nINTERROMPIDA: nada foi gravado")
        return 130
    carimbo = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    rel_arq = os.path.join(base, alvo, "_copia", f"verificacao_{carimbo}.txt")
    k = 2
    while os.path.exists(rel_arq):
        rel_arq = os.path.join(base, alvo, "_copia", f"verificacao_{carimbo}_{k}.txt")
        k += 1
    linhas = [f"verificacao {agora()} (copia_seguranca {VERSAO}) da copia {alvo}",
              f"arquivos no catalogo: {len(cat)}", f"conferem: {ok}", f"sha256 ou tamanho diferente: {len(ruins)}",
              f"ausentes: {len(ausentes)}"] + [f"DIFERENTE {r}" for r in ruins] + [f"AUSENTE {r}" for r in ausentes]
    with open(rel_arq, "x", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")
    prog.gravar(terminado=True)
    print("\n".join(linhas[:5]))
    for r in (ruins + ausentes)[:10]:
        print("  ", r)
    print(f"VERIFICACAO: {'OK' if not (ruins or ausentes) else 'COM PROBLEMAS'} ({rel_arq})")
    return 0 if not (ruins or ausentes) else 3


# ----------------------------------------------------------------------------------------------- self-test
def self_test():
    py = sys.executable
    me = os.path.abspath(__file__)
    falhas = []
    n = [0]

    def ok(cond, nome):
        n[0] += 1
        print(("ok    " if cond else "FALHA ") + nome)
        if not cond:
            falhas.append(nome)

    def roda(*a, env=None):
        e = dict(os.environ)
        for k in list(e):
            if k.startswith("COPIA_TESTE_"):
                del e[k]
        e.update(env or {})
        r = subprocess.run([py, me, *a], capture_output=True, text=True, env=e)
        return r.returncode, r.stdout + r.stderr

    tmp = tempfile.mkdtemp(prefix="copia_teste_")
    proj = os.path.join(tmp, "proj")
    dest = os.path.join(tmp, "hd", "doutorado_backup")

    def escreve(rel, dados, mtime=None):
        p = os.path.join(proj, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(dados)
        if mtime:
            os.utime(p, ns=(mtime, mtime))

    grande = os.urandom(CHUNK * 2 + 12345)
    escreve("data/text_corpus/raw/portais/x.com/20261129/a.warc.gz", grande)
    escreve("data/text_corpus/raw/fnet/doc 1 ção.pdf", b"%PDF-1.4 teste\n")
    escreve("data/text_corpus/raw/vazio.txt", b"")
    escreve("data/text_corpus/registry/v1/tabela.csv", b"a,b\n1,2\n")
    escreve("data/text_corpus/registry/v1/manifesto.json",
            json.dumps({"arquivos": [{"arquivo": "tabela.csv",
                                      "sha256": hashlib.sha256(b"a,b\n1,2\n").hexdigest()}]}).encode())
    escreve("data/text_corpus/staging/s/SHA256SUMS",
            (hashlib.sha256(b"rotulos\n").hexdigest() + "  rotulos.csv\n" + "0" * 64 + "  outro.txt\n").encode())
    escreve("data/text_corpus/staging/s/rotulos.csv", b"rotulos\n")
    escreve("data/text_corpus/staging/s/outro.txt", b"diferente do registrado\n")
    escreve("config/cfg.yaml", b"versao: 5\n")
    escreve(".venv_gilberto/lib/pacote.py", b"x = 1\n")
    escreve("scripts/__pycache__/a.pyc", b"\x00")
    escreve("scripts/a.py", b"print(1)\n")
    os.symlink("scripts/a.py", os.path.join(proj, "link_a.py"))
    base_args = ["--root", proj, "--destino", dest, "--permitir-mesmo-disco"]

    # 1. previa
    rc, out = roda("previa", *base_args)
    ok(rc == 0 and "PREVIA OK" in out, "previa roda e aprova")
    ok("Arquivos na origem: 10 " in out, "previa conta 10 arquivos (sem .venv, __pycache__ e link)")
    ok("Links simbolicos" in out and "D2:" in out, "previa mostra links e o aviso D2")
    ok(not os.path.exists(dest), "previa nao grava nada")

    # 2. destinos recusados
    rc, out = roda("previa", "--root", proj, "--destino", os.path.join(tmp, "hd2"))
    ok(rc == 2 and "/mnt/<letra>" in out, "destino fora de /mnt/<letra> recusado sem a opcao de teste")
    rc, out = roda("previa", "--root", proj, "--destino", "/mnt/c/Users/x/backup")
    ok(rc == 2 and "mesmo disco fisico" in out, "destino no C: recusado")
    rc, out = roda("previa", "--root", proj, "--destino", os.path.join(tmp, "OneDrive", "b"), "--permitir-mesmo-disco")
    ok(rc == 2 and "nuvem" in out, "destino em pasta de nuvem recusado")
    rc, out = roda("previa", "--root", proj, "--destino", os.path.join(proj, "bk"), "--permitir-mesmo-disco")
    ok(rc == 2 and "dentro do projeto" in out, "destino dentro do projeto recusado")
    rc, out = roda("previa", *base_args, env={"COPIA_TESTE_LIVRE_BYTES": "1000"})
    ok(rc == 2 and "espaco insuficiente" in out, "espaco insuficiente recusado")
    rc, out = roda("previa", *base_args, env={"COPIA_TESTE_FS": "FAT32", "COPIA_TESTE_LIMITE_FAT32": "1000"})
    ok(rc == 2 and "FAT32" in out and "4 GiB" in out, "FAT32 com arquivo acima do limite recusado")
    rc, out = roda("previa", *base_args, env={"COPIA_TESTE_FS": "exFAT", "COPIA_TESTE_LIMITE_FAT32": "1000"})
    ok(rc == 0, "exFAT aceito")

    # 3. copia completa
    prog = os.path.join(tmp, "prog.json")
    rc, out = roda("copiar", *base_args, "--write", "--progresso", prog)
    ok(rc == 0 and "STATUS: CONCLUIDA" in out, "copia completa concluida")
    cps = copias_existentes(dest)
    ok(len(cps) == 1 and cps[0][1] == "completa" and cps[0][2]["status"] == "concluida", "pasta nova *_completa")
    p1 = os.path.join(dest, cps[0][0])
    iguais = all(open(os.path.join(p1, r), "rb").read() == open(os.path.join(proj, r), "rb").read()
                 for r in varrer(proj, "projeto")[0])
    ok(iguais, "todos os arquivos copiados com o mesmo conteudo")
    ok(not os.path.exists(os.path.join(p1, ".venv_gilberto")) and not os.path.exists(os.path.join(p1, "scripts/__pycache__")),
       ".venv e __pycache__ fora da copia")
    cat = ler_catalogo(p1)
    ok(len(cat) == 10 and all(v[3] == cps[0][0] for v in cat.values()), "catalogo com 10 arquivos apontando para a copia")
    ok(all(sha_arquivo(os.path.join(p1, r)) == v[2] for r, v in cat.items()), "sha256 do catalogo confere com o HD")
    sums = open(os.path.join(p1, "_copia", "SHA256SUMS"), encoding="utf-8").read().splitlines()
    r = subprocess.run(["sha256sum", "-c", "--quiet", os.path.join(p1, "_copia", "SHA256SUMS")], cwd=p1,
                       capture_output=True, text=True) if shutil.which("sha256sum") else None
    ok(len(sums) == 10 and (r is None or r.returncode == 0), "SHA256SUMS confere com sha256sum -c")
    man = json.load(open(os.path.join(p1, "_copia", "manifesto_copia.json"), encoding="utf-8"))
    ok(man["registros_conferidos"] == 2 and man["registros_divergentes"] == 1,
       "conferencia com sha256 registrados: 2 conferem, 1 diverge")
    ok(man["links_simbolicos"] == 1 and man["sha256_script"] == sha_arquivo(me), "manifesto com link e sha do script")
    pj = json.load(open(prog, encoding="utf-8"))
    ok(pj["terminado"] and pj["feitos"] == pj["total"] == 2 * man["bytes_copiados"], "progresso chega a 100% (copia + releitura)")

    # 4. verificar
    rc, out = roda("verificar", "--destino", dest)
    ok(rc == 0 and "VERIFICACAO: OK" in out, "verificar: tudo confere")
    with open(os.path.join(p1, "config/cfg.yaml"), "r+b") as f:
        f.write(b"X")
    rc, out = roda("verificar", "--destino", dest)
    ok(rc == 3 and "sha256 ou tamanho diferente: 1" in out, "verificar pega arquivo alterado no HD")
    with open(os.path.join(p1, "config/cfg.yaml"), "r+b") as f:
        f.write(b"v")
    os.rename(os.path.join(p1, "scripts/a.py"), os.path.join(tmp, "a.py"))
    rc, out = roda("verificar", "--destino", dest)
    ok(rc == 3 and "ausentes: 1" in out, "verificar pega arquivo ausente no HD")
    os.rename(os.path.join(tmp, "a.py"), os.path.join(p1, "scripts/a.py"))
    ok(len([n for n in os.listdir(os.path.join(p1, "_copia")) if n.startswith("verificacao_")]) >= 1,
       "verificar grava relatorio novo na pasta da copia")

    # 5. interrupcao e retomada (uma segunda copia completa, numa pasta nova)
    time.sleep(1.1)
    rc, out = roda("copiar", *base_args, "--write", env={"COPIA_TESTE_PARAR_APOS": "4"})
    ok(rc == 130 and "INTERROMPIDA" in out, "copia interrompida devolve 130")
    cps = copias_existentes(dest)
    ok(len(cps) == 2 and cps[1][2]["status"] == "em_andamento", "copia interrompida fica em_andamento numa pasta nova")
    feitos = open(os.path.join(dest, cps[1][0], "_copia", "feitos.csv"), encoding="utf-8").read().splitlines()
    ok(len(feitos) == 4, "4 arquivos anotados antes da interrupcao")
    rc, out = roda("previa", *base_args)
    ok("copia interrompida" in out, "previa avisa a copia interrompida")
    rc, out = roda("copiar", *base_args, "--write", "--progresso", prog)
    cps = copias_existentes(dest)
    ok(rc == 0 and "Retomando" in out and len(cps) == 2 and cps[1][2]["status"] == "concluida",
       "retomada conclui na mesma pasta")
    feitos = open(os.path.join(dest, cps[1][0], "_copia", "feitos.csv"), encoding="utf-8").read().splitlines()
    ok(len(feitos) == 10, "retomada copia so os 6 que faltavam")
    rc, out = roda("copiar", *base_args, "--write", "--escopo", "raw")
    ok(rc == 0, "copia com escopo raw")
    cps = copias_existentes(dest)
    cr = ler_catalogo(os.path.join(dest, cps[-1][0]))
    ok(len(cr) == 3 and all(k.startswith("data/text_corpus/raw/") for k in cr), "escopo raw: so os 3 arquivos do raw/")

    # 5b. SIGTERM (o 'parar' do roteiro) no meio de um arquivo grande
    dest4 = os.path.join(tmp, "hd", "b4")
    e = {k: v for k, v in os.environ.items() if not k.startswith("COPIA_TESTE_")}
    e["COPIA_TESTE_LENTO"] = "0.4"
    pr = subprocess.Popen([py, me, "copiar", "--root", proj, "--destino", dest4, "--permitir-mesmo-disco", "--write"],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=e)
    time.sleep(1.5)
    pr.send_signal(signal.SIGTERM)
    out = pr.communicate(timeout=60)[0]
    c4 = copias_existentes(dest4)
    ok(pr.returncode == 130 and c4 and c4[-1][2]["status"] == "em_andamento", "SIGTERM: codigo 130 e copia em_andamento")

    # 5c. arquivo que muda nas duas tentativas: em uso, nao e falha
    dest5 = os.path.join(tmp, "hd", "b5")
    rc, out = roda("copiar", "--root", proj, "--destino", dest5, "--permitir-mesmo-disco", "--write",
                   env={"COPIA_TESTE_ALTERAR": "config/cfg.yaml", "COPIA_TESTE_ALTERAR_SEMPRE": "1"})
    ok(rc == 0 and "STATUS: CONCLUIDA_COM_ARQUIVOS_EM_USO" in out and "em uso: 1" in out,
       "arquivo que muda nas duas tentativas: em uso, status proprio, codigo 0")
    with open(os.path.join(proj, "config/cfg.yaml"), "wb") as f:
        f.write(b"versao: 5\n")
    os.makedirs(os.path.join(proj, "logs", "copia"), exist_ok=True)
    with open(os.path.join(proj, "logs", "copia", "copiar_x.txt"), "w") as f:
        f.write("log da propria copia")
    ok("logs/copia/copiar_x.txt" not in varrer(proj, "projeto")[0], "logs/copia fica fora da copia")

    # 6. arquivo alterado durante a copia e falha na releitura
    dest2 = os.path.join(tmp, "hd", "b2")
    a2 = ["--root", proj, "--destino", dest2, "--permitir-mesmo-disco"]
    alvo = "data/text_corpus/raw/portais/x.com/20261129/a.warc.gz"
    rc, out = roda("copiar", *a2, "--write", env={"COPIA_TESTE_ALTERAR": alvo})
    c2 = copias_existentes(dest2)[-1]
    cat2 = ler_catalogo(os.path.join(dest2, c2[0]))
    ok(rc == 0 and sha_arquivo(os.path.join(proj, alvo)) == cat2[alvo][2] and
       sha_arquivo(os.path.join(dest2, c2[0], alvo)) == cat2[alvo][2] and
       cat2[alvo][1] == os.stat(os.path.join(proj, alvo)).st_mtime_ns,
       "arquivo alterado durante a copia e copiado de novo no fim, com o conteudo novo")
    time.sleep(1.1)
    rc, out = roda("copiar", *a2, "--write", env={"COPIA_TESTE_CORROMPER": "config/cfg.yaml"})
    ok(rc == 0, "falha na releitura: a segunda tentativa resolve")
    with open(os.path.join(proj, "config/cfg.yaml"), "rb") as f:
        orig_cfg = f.read()
    time.sleep(1.1)
    rc, out = roda("copiar", *a2, "--write",
                   env={"COPIA_TESTE_CORROMPER": "config/cfg.yaml", "COPIA_TESTE_CORROMPER_SEMPRE": "1"})
    ok(rc == 3 and "STATUS: CONCLUIDA_COM_FALHAS" in out and "falhas: 1" in out,
       "releitura sempre diferente: arquivo nas falhas e status com falhas")
    ok(open(os.path.join(proj, "config/cfg.yaml"), "rb").read() == orig_cfg, "a origem nao e tocada")

    # 7. incremental
    dest3 = os.path.join(tmp, "hd", "b3")
    a3 = ["--root", proj, "--destino", dest3, "--permitir-mesmo-disco"]
    rc, out = roda("incremental", *a3)
    ok(rc == 2 and "primeira tem de ser completa" in out, "incremental sem copia anterior recusado")
    rc, out = roda("copiar", *a3, "--write")
    base_c = copias_existentes(dest3)[-1][0]
    sha_antes = {r: sha_arquivo(os.path.join(dest3, base_c, r)) for r in ler_catalogo(os.path.join(dest3, base_c))}
    escreve("data/text_corpus/registry/v2/novo.csv", b"novo\n")
    time.sleep(0.01)
    escreve("scripts/a.py", b"print(2)  # alterado\n")
    os.remove(os.path.join(proj, "data/text_corpus/raw/vazio.txt"))
    cfg = os.path.join(proj, "config/cfg.yaml")
    os.utime(cfg, ns=(os.stat(cfg).st_atime_ns, os.stat(cfg).st_mtime_ns + 5_000_000_000))
    fnet = os.path.join(proj, "data/text_corpus/raw/fnet/doc 1 ção.pdf")
    st = os.stat(fnet)
    with open(fnet, "r+b") as f:
        f.write(b"%PDF-9")
    os.utime(fnet, ns=(st.st_atime_ns, st.st_mtime_ns))
    time.sleep(1.1)
    rc, out = roda("incremental", *a3)
    ok(rc == 0 and "novos ou alterados (serao copiados): 3 " in out and "removidos desde a anterior (so relatados): 1" in out,
       "previa do incremental: 3 novos ou alterados (1 so com data nova), 1 removido")
    rc, out = roda("incremental", *a3, "--write", "--progresso", prog)
    cps = copias_existentes(dest3)
    inc = cps[-1][0]
    ok(rc == 0 and inc.endswith("_incremental") and len(cps) == 2, "incremental numa pasta nova *_incremental")
    copiados = sorted(open(os.path.join(dest3, inc, "_copia", "feitos.csv"), encoding="utf-8").read().split("\n"))
    nomes = sorted(l.split(",")[0].strip('"') for l in copiados if l)
    ok(nomes == sorted(["data/text_corpus/registry/v2/novo.csv", "scripts/a.py", "config/cfg.yaml",
                        "data/text_corpus/raw/fnet/doc 1 ção.pdf"]),
       "incremental copia o novo, o alterado, o de data nova e o alterado sem mudar a data")
    mi = json.load(open(os.path.join(dest3, inc, "_copia", "manifesto_copia.json"), encoding="utf-8"))
    ok(mi["alterados_sem_mudar_data"] == ["data/text_corpus/raw/fnet/doc 1 ção.pdf"], "alterado sem mudar a data relatado")
    ci = ler_catalogo(os.path.join(dest3, inc))
    ok(len(ci) == 10 and "data/text_corpus/raw/vazio.txt" not in ci and ci["data/text_corpus/registry/v1/tabela.csv"][3] == base_c
       and ci["scripts/a.py"][3] == inc, "catalogo do incremental: todos os arquivos atuais, com a pasta certa")
    rc, out = roda("verificar", "--destino", dest3)
    ok(rc == 0 and "conferem: 10" in out, "verificar segue a cadeia completa + incremental")
    rc, out = roda("incremental", *a3, "--sem-conferir-origem")
    ok("novos ou alterados (serao copiados): 0 " in out, "sem mudancas, o incremental nao tem nada a copiar")

    # 8. nomes
    escreve("dados/Nome.txt", b"1")
    escreve("dados/nome.txt", b"2")
    rc, out = roda("previa", *base_args)
    ok(rc == 2 and "maiusculas" in out, "nomes que diferem so em maiusculas recusados")
    os.remove(os.path.join(proj, "dados/nome.txt"))
    escreve("dados/aux.txt", b"3")
    rc, out = roda("previa", *base_args)
    ok(rc == 2 and "reservado" in out, "nome reservado do Windows recusado")
    os.remove(os.path.join(proj, "dados/aux.txt"))

    # 9. nunca sobrescreve: arquivos das copias anteriores intactos
    ok(all(sha_arquivo(os.path.join(dest3, base_c, r)) == v for r, v in sha_antes.items()),
       "a copia completa anterior nao foi alterada pelo incremental")

    shutil.rmtree(tmp, ignore_errors=True)
    print(f"{MARCA_TESTE}: {'APROVADO' if not falhas else 'REPROVADO'} ({n[0] - len(falhas)} de {n[0]} verificacoes)")
    return 0 if not falhas else 1


# ----------------------------------------------------------------------------------------------- main
def main(argv=None):
    signal.signal(signal.SIGTERM, _interromper)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("modo", nargs="?", choices=["previa", "copiar", "incremental", "verificar"])
    ap.add_argument("--root", default=".")
    ap.add_argument("--destino")
    ap.add_argument("--escopo", choices=["projeto", "raw"], default="projeto")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--copia", help="verificar: nome da pasta da copia (padrao: a ultima concluida)")
    ap.add_argument("--progresso", help="arquivo JSON de progresso para a barra do roteiro")
    ap.add_argument("--sem-conferir-origem", action="store_true",
                    help="incremental: nao recalcula o sha256 dos arquivos com mesmo tamanho e data")
    ap.add_argument("--permitir-mesmo-disco", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if not a.modo or not a.destino:
        ap.error("informe o modo e --destino")
    try:
        if a.modo == "previa":
            a.write = False
            return rodar_copia(a, "completa")
        if a.modo == "copiar":
            return rodar_copia(a, "completa")
        if a.modo == "incremental":
            return rodar_copia(a, "incremental")
        return rodar_verificar(a)
    except Parada as e:
        print(f"PARE: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
