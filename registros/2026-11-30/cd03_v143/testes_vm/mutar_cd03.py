"""Testes de mutacao do CD03 1.4.3: cada erro posto de proposito precisa fazer o self-test falhar."""
import subprocess
import sys
import tempfile
from pathlib import Path

PY = sys.argv[1]
fonte = Path(sys.argv[2]).read_text(encoding="utf-8")
OK = "CD03-TESTE: APROVADO (v1.4"

MUTACOES = [
    ("1.4.3: decisao pre-registrada em par R3 tratada como manual", 'if r_red == "R3" and not anterior:', 'if r_red == "R3":'),
    ("1.4.3: decisao posterior em par R1/R2 tratada como manual", 'if r_red == "R3" and not anterior:', 'if not anterior:'),
    ("1.4.3: toda decisao concorda", 'tipo, concorda = ("pre_registrada" if anterior else "regra"), d_red == dz["decisao"]',
     'tipo, concorda = ("pre_registrada" if anterior else "regra"), True'),
    ("1.4.3: decisoes manuais R3 nao contadas", '"decisoes_manuais_r3": int(repro["tipo"].eq("manual_R3").sum()) if len(repro) else 0,',
     '"decisoes_manuais_r3": 0,'),
    ("1.4.3: data da regra errada (todas viram pre-registradas)", 'DATA_REGRA_J1A = "2026-11-29"', 'DATA_REGRA_J1A = "2099-01-01"'),
    ("R1 sem exigir a parada do incumbente", "elif len(o) == 1 and max(mi) <= o[0]:", "elif len(o) == 1:"),
    ("R2 sem exigir que o incumbente continue ate o fim do entrante",
     "elif len(o) >= 2 and max(mi) >= max(me):", "elif len(o) >= 2:"),
    ("R2 com 1 mes de sobreposicao", "elif len(o) >= 2 and max(mi) >= max(me):", "elif len(o) >= 1 and max(mi) >= max(me):"),
    ("R2 estrita da 1.4.0 (lacunas do incumbente impedem)", "elif len(o) >= 2 and max(mi) >= max(me):",
     "elif len(o) >= 2 and me <= mi:"),
    ("R2 exige que o incumbente passe do fim do entrante", "elif len(o) >= 2 and max(mi) >= max(me):",
     "elif len(o) >= 2 and max(mi) > max(me):"),
    ("empate no inicio ignorado", "elif min(mx) == min(my):", "elif False:"),
    ("3 CNPJs tratados como pares", "if len(comp[x]) >= 3:", "if len(comp[x]) >= 4:"),
    ("entrante ligado por outro ISIN ignorado", "            if outras:\n", "            if False:\n"),
    ("incumbente pela ordem do CNPJ", "inc, ent = (x, y) if min(mx) <= min(my) else (y, x)", "inc, ent = (x, y)"),
    ("R1 redige so um CNPJ", 'regra, decs = "R1", [(inc, "MANTER"), (ent, "MANTER")]', 'regra, decs = "R1", [(ent, "MANTER")]'),
    ("R2 exclui o incumbente", 'regra, decs = "R2", [(ent, "EXCLUIR")]', 'regra, decs = "R2", [(inc, "EXCLUIR")]'),
    ("reproducao do registro ignorada", 'if len(repro) and not bool(repro["concorda"].all()):', "if False:"),
    ("propostas repetem decisoes ja registradas",
     'propostas = rasc.loc[[(f, c) not in ja for f, c in zip(rasc["FII"], rasc["cnpj"])]].copy()',
     "propostas = rasc.copy()"),
    ("previa das identidades grava",
     '    if not a.write:\n        print("PRE-VISUALIZACAO: nada gravado. Use --write para gravar em", IDENT_DIR)',
     '    if False:\n        print("PRE-VISUALIZACAO: nada gravado. Use --write para gravar em", IDENT_DIR)'),
    ("meses do ISIN vazios", 'if ln["origem"].startswith("cvm_inf_mensal") else "[]")', 'if False else "[]")'),
    ("evidencia do FNET nao entra", "    if len(pares) and len(ev):\n", "    if False:\n"),
    ("aprovar sem guardar o registro anterior", "        shutil.copy2(destino, arq_dir / destino.name)\n", "        pass\n"),
    ("pasta do arquivo reaproveitada no mesmo segundo",
     "            p.mkdir(exist_ok=False)\n            return p\n        except FileExistsError:\n            continue",
     "            p.mkdir(exist_ok=True)\n            return p\n        except FileExistsError:\n            continue"),
    ("aprovar sem conferir o manifesto", "if esperado is not None and esperado != sha256_arquivo(p):", "if False:"),
    ("previa do aprovar grava",
     '    if not a.write:\n        print("PRE-VISUALIZACAO: o registro nao foi alterado.',
     '    if False:\n        print("PRE-VISUALIZACAO: o registro nao foi alterado.'),
    ("documentos sem parada por falhas seguidas",
     '            if seguidas >= LIMITE_FALHAS_SEGUIDAS:\n                msg = (f"PARADA: {seguidas} documentos',
     '            if False:\n                msg = (f"PARADA: {seguidas} documentos'),
    ("contagem de falhas nao zera com sucesso",
     "                n_alerta += int(res.get(\"alerta_identidade\", False))\n                seguidas = 0\n",
     "                n_alerta += int(res.get(\"alerta_identidade\", False))\n"),
    ("metadados sem parada por falhas seguidas",
     '            if seguidas >= LIMITE_FALHAS_SEGUIDAS:\n                msg = (f"PARADA: {seguidas} CNPJs',
     '            if False:\n                msg = (f"PARADA: {seguidas} CNPJs'),
    ("SIGTERM ignorado nos documentos",
     "            if _PARAR[\"sinal\"]:\n                msg = (f\"INTERROMPIDO ({_PARAR['sinal']}) depois de {k} documentos",
     "            if False:\n                msg = (f\"INTERROMPIDO ({_PARAR['sinal']}) depois de {k} documentos"),
    ("sem conferencia de espaco antes dos downloads", "if livre - estimativa < FOLGA_ESTIMATIVA_GIB * GIB:", "if False:"),
    ("sem conferencia de espaco durante os downloads", "if livre < MINIMO_LIVRE_GIB * GIB:", "if False:"),
    ("progresso sem o codigo de saida", '"codigo_saida": int(codigo)', '"codigo_saida": 0'),
    ("universo do CD01 ignorado",
     'fiis = ler_universo_cd01(raiz) if universo == "cd01" else ler_amostra(raiz, a.amostra)',
     "fiis = ler_amostra(raiz, a.amostra)"),
    ("publicacao com par pendente", "    if n_pend:\n        print(\"ERRO: publicacao bloqueada", "    if False:\n        print(\"ERRO: publicacao bloqueada"),
]

escaparam = []
with tempfile.TemporaryDirectory() as d:
    for i, (nome, velho, novo) in enumerate(MUTACOES, 1):
        n = fonte.count(velho)
        assert n == 1, f"mutacao {i} ({nome}): ancora encontrada {n} vezes"
        alvo = Path(d) / f"m{i:02d}" / "scripts" / "cd03_coletar_documentos_fnet.py"
        alvo.parent.mkdir(parents=True)
        alvo.write_text(fonte.replace(velho, novo), encoding="utf-8")
        r = subprocess.run([PY, str(alvo), "--self-test"], capture_output=True, text=True, timeout=600)
        pegou = r.returncode != 0 or OK not in r.stdout
        print(f"{i:2d}. {'PEGA ' if pegou else 'ESCAPOU'}  {nome}", flush=True)
        if not pegou:
            escaparam.append(nome)
print(f"\nMUTACOES: {len(MUTACOES)}; pegas: {len(MUTACOES) - len(escaparam)}; escaparam: {len(escaparam)}")
sys.exit(1 if escaparam else 0)
