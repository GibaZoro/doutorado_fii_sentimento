"""Roda o self-test do CD03 com o relogio parado num unico segundo (condicao do WSL em 29/11, 18h37).
Uso: python relogio_parado.py <cd03.py>. A 1.4.1 falha (FileExistsError no aprovar); a 1.4.2 precisa passar."""
import importlib.util
import sys
from datetime import datetime as _dt, timezone

spec = importlib.util.spec_from_file_location("cd03", sys.argv[1])
mod = importlib.util.module_from_spec(spec)
sys.modules["cd03"] = mod
spec.loader.exec_module(mod)


class Parado(_dt):
    @classmethod
    def now(cls, tz=None):
        return _dt(2026, 11, 29, 21, 37, 18, tzinfo=tz or timezone.utc)


mod.datetime = Parado
try:
    mod._self_test()
except Exception as e:  # noqa: BLE001
    print("RELOGIO PARADO: FALHOU:", type(e).__name__, e)
    sys.exit(1)
print("RELOGIO PARADO: APROVADO")
