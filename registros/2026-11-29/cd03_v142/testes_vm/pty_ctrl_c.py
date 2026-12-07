"""Roda um comando num terminal (pty), espera N segundos e aperta Ctrl+C, como o usuario faria.

Uso: python pty_ctrl_c.py <segundos> <comando...>; imprime o que apareceu no terminal (com \\r como quebra)."""
import os
import pty
import select
import sys
import time

espera = float(sys.argv[1])
pid, fd = pty.fork()
if pid == 0:
    os.execvp(sys.argv[2], sys.argv[2:])
saida = b""
t0 = time.time()
enviado = False
while True:
    if not enviado and time.time() - t0 > espera:
        os.write(fd, b"\x03")
        enviado = True
    r, _, _ = select.select([fd], [], [], 0.2)
    if r:
        try:
            dado = os.read(fd, 4096)
        except OSError:
            break
        if not dado:
            break
        saida += dado
    done, status = os.waitpid(pid, os.WNOHANG)
    if done:
        try:
            while True:
                r, _, _ = select.select([fd], [], [], 0.1)
                if not r:
                    break
                dado = os.read(fd, 4096)
                if not dado:
                    break
                saida += dado
        except OSError:
            pass
        break
print(saida.decode("utf-8", "replace").replace("\r", "\n"))
print("codigo de saida do roteiro:", os.waitstatus_to_exitcode(status))
