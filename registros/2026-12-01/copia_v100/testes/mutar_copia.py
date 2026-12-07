"""Mutacoes da copia_seguranca.py: cada uma tem de reprovar o self-test."""
import subprocess, sys, os, tempfile, shutil
SRC = sys.argv[1]
s0 = open(SRC, encoding="utf-8").read()
M = [
 ("sem releitura", 'if sha_dst != h.hexdigest():', 'if False:'),
 (".venv entra na copia", 'or e.name.startswith(".venv")', 'or False'),
 ("retomada desligada", 'if e.get("status") == "em_andamento":', 'if False:'),
 ("incremental ignora a data", 'if c and c[0] == b and c[1] == m:', 'if c and c[0] == b:'),
 ("incremental nao confere a origem", 'if sha != cat_ant[rel][2]:', 'if False:'),
 ("verificar ignora sha256", 'elif os.path.getsize(caminho) != b or sha_arquivo(caminho, prog.soma) != sha:', 'elif os.path.getsize(caminho) != b:'),
 ("alteracao durante a copia ignorada", 'if (st0.st_size, st0.st_mtime_ns) != (st1.st_size, st1.st_mtime_ns) or os.path.getsize(tmp) != st0.st_size:', 'if os.path.getsize(tmp) != st0.st_size:'),
 ("sem trava de espaco", 'if plano["bytes_copiar"] * FOLGA > info["livre_bytes"]:', 'if False:'),
 ("sem trava de nuvem", 'if any(n in baixo for n in NUVEM):', 'if False:'),
 ("sem trava FAT32", 'if grandes:\n            raise Parada', 'if False:\n            raise Parada'),
 ("sem trava de maiusculas", '    if col:\n        a, b = col[0]', '    if False:\n        a, b = col[0]'),
 ("retomada repete tudo", 'lista = [r for r in self.plano["copiar"] if r not in self.feitos]', 'lista = list(self.plano["copiar"])'),
 ("catalogo aponta para a pasta errada", 'catalogo[rel] = cat_ant[rel]', 'catalogo[rel] = (*cat_ant[rel][:3], cop.pasta)'),
 ("registros sem divergencia", '            if sha == sha_cat:\n                conf += 1', '            if True:\n                conf += 1'),
 ("sem trava do C:", 'if letra == "C":', 'if False:'),
 ("progresso sem releitura", 'total = 2 * plano["bytes_copiar"] + plano["bytes_conferir"]', 'total = plano["bytes_copiar"] + plano["bytes_conferir"]'),
 ("SIGTERM ignorado", 'signal.signal(signal.SIGTERM, _interromper)', 'signal.signal(signal.SIGTERM, signal.SIG_IGN)'),
 ("sem fsync no feitos e sem anotar", 'self._w.writerow([rel, b, m, sha])', 'pass'),
]
ok = 0
for nome, a, b in M:
    if s0.count(a) != 1:
        print(f"ERRO mutacao nao aplicavel: {nome} ({s0.count(a)})"); continue
    d = tempfile.mkdtemp()
    p = os.path.join(d, "copia_seguranca.py")
    open(p, "w", encoding="utf-8").write(s0.replace(a, b))
    r = subprocess.run([sys.executable, p, "--self-test"], capture_output=True, text=True, timeout=300)
    pega = "APROVADO" not in r.stdout
    ok += pega
    print(("PEGA     " if pega else "ESCAPOU  ") + nome)
    shutil.rmtree(d, ignore_errors=True)
print(f"MUTACOES: {ok} de {len(M)} pegas")
