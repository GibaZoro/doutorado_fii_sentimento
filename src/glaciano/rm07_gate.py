
from pathlib import Path
import csv
import hashlib
import json

FONTES = {'S01_sensibilidade_benchmark.parquet': '8b3e8421e8e3316ef0c6ed91758f3247cc6dfc5b51ee76d1a0cc57c72ef613ff', 'S01_sign_transition.csv': '4c2c02697a31878a46ff4c68ce88c9f21af73ee6acfd14b2d4eb438ef60ef73e', 'S01_ranking_sensitivity.csv': 'd2fd0f200eea44cef459c7428147e91772d10cb89fb96d0e69981abe2485031e', 'S01_suporte_pareado_diagnostico.parquet': '0e8a72defe1a85009057851c2d67d1adbfaf2d0b55483320cb65df02c98e16e8', 'S06_sensibilidade_protocolo.parquet': 'd49506fb9bd62af7f287650ff516cd103f58a6249384484dc01b35759548b87e', 'S06_inventario_componentes.csv': '141987bb6db0bf0704d132b6b9e9eb3d3dffc0ed3c62d7d07602c1ed4247cc32', 'S06_consolidacao_claims.csv': '65bf4ac9ed4e1aa1c032f45c1eda4906f6e24aae6a134dba957070b216210811', 'S06_arquitetura_narrativa.csv': 'ef4712f20a8b342fbc10bef5cbc397495c1accb169e7e389a91e43f05b6478a4', 'fase5_matriz_literatura_protocolos.csv': 'f33d07011c57b62d736960ea945f36b38f0acc1c409f4bf1362c33cc2282a8b1', '05_config_universo.csv': '3a2abdcecb2de02b808efbe82584230b8be1181b545c3fcead636075154880ad', '12_config_execucao.csv': 'cc798ace5d591e47a964e38d0b7428ade71731462172b8bd28907c8640813c1c'}
PRODUTOS = {'rm07_sensibilidades.csv': (520, '9cb1edfc086f677e77ffc89e6b53b145775fbae9ef02d3428b516b6a464d0bda'), 'rm07_robustez_modelos.csv': (130, 'f519db8cbf73ba82d61107355df1ff4b8dd0401b0d7c02d8bd2699fc61dcc45b'), 'rm07_robustez_blocos.csv': (30, '7b4176b94eaf3cc0bd7521ddbfda1ef71a3e37fff53b5f78f1f8a0ffb9ffee6e'), 'rm07_convencoes_publicadas.csv': (140, '43c4421cb69666e91e1840b18977a05a414c32b47c259c43f3d04f9dc97cf456'), 'rm07_inventario_literatura.csv': (30, '998df8c4a6ef96ca225aec7344cf2eebaab0f6295b876d21efa6fd9b50927e21'), 'rm07_sintese_evidencias.csv': (12, '92b6ce5dbe8e976ef8dfc69f03766070d13a7cd6edcb20c001a7d82d558f3fd4'), 'rm07_resposta_pergunta_central.csv': (10, '0d3f1a71eaee65a1a72009373f75c5f71f4087eda3fb1e4ceec3a2feadf00b86')}

PREFIXO = "rm07_resultados_sensibilidades_sintese__"
PASTA = "RM07_sensibilidades_sintese"

def sha(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1048576), b""):
            h.update(b)
    return h.hexdigest()

def exigir(condicao, mensagem):
    if not condicao:
        raise RuntimeError(mensagem)

def verificar(raiz):
    raiz = Path(raiz).resolve()
    pasta = raiz / "outputs/results/mestrado" / PASTA
    mdir = raiz / "logs/manifests"

    exigir(pasta.is_dir() and not pasta.is_symlink(),
           "diretorio RM07 invalido")
    exigir(mdir.is_dir() and not mdir.is_symlink(),
           "diretorio de manifestos invalido")

    manifestos = sorted(mdir.glob(PREFIXO + "*.json"))
    exigir(len(manifestos) == 1,
           "manifesto RM07 ausente ou ambiguo")

    mp = manifestos[0]
    exigir(mp.is_file() and not mp.is_symlink(),
           "manifesto RM07 invalido")

    man = json.loads(mp.read_text(encoding="utf-8"))
    exigir(
        mp.name == PREFIXO + man["run_id"] + ".json",
        "nome de manifesto divergente"
    )
    exigir(man["numero"] == "RM07", "numero divergente")
    exigir(man["secao"] == "4.7", "secao divergente")
    exigir(
        man["natureza"] == "ESTRITAMENTE_CONSOLIDACAO",
        "natureza divergente"
    )
    exigir(
        man["claims_atendidos"] == ["C02", "C08"],
        "claims divergentes"
    )
    exigir(
        man["n_entradas"] == 11 and man["n_saidas"] == 7,
        "quantidades divergentes"
    )

    esperadas = {
        "outputs/reports/" + nome: digest
        for nome, digest in FONTES.items()
    }
    exigir(
        man["entradas_sha256"] == esperadas,
        "proveniencia cientifica divergente"
    )
    exigir(
        set(man["saidas"]) == set(PRODUTOS),
        "conjunto de produtos divergente"
    )
    exigir(
        sorted(p.name for p in pasta.iterdir())
        == sorted(PRODUTOS),
        "diretorio RM07 incompleto ou inesperado"
    )

    for nome, (quantidade, digest) in PRODUTOS.items():
        p = pasta / nome
        info = man["saidas"][nome]

        exigir(p.is_file() and not p.is_symlink(),
               nome + ": arquivo invalido")
        exigir(sha(p) == info["sha256_arquivo"],
               nome + ": arquivo alterado")
        exigir(info["sha256_conteudo"] == digest,
               nome + ": conteudo cientifico divergente")
        exigir(int(info["linhas"]) == quantidade,
               nome + ": linhas divergentes")
        exigir(info["colunas"][:2] == ["run_id", "section_id"],
               nome + ": colunas reservadas divergentes")

        with p.open(encoding="utf-8", newline="") as f:
            leitor = csv.reader(f)
            cabecalho = next(leitor)
            exigir(cabecalho == info["colunas"],
                   nome + ": cabecalho divergente")
            total = 0
            for linha in leitor:
                total += 1
                exigir(
                    len(linha) == len(cabecalho)
                    and linha[0] == man["run_id"]
                    and linha[1] == "4.7",
                    nome + ": linha ou run_id divergente"
                )

        exigir(total == quantidade,
               nome + ": numero de registros divergente")

    return man["run_id"]

def exigir_rm07(raiz):
    try:
        return verificar(raiz)
    except (RuntimeError, OSError, ValueError,
            KeyError, TypeError, StopIteration,
            csv.Error) as e:
        raise SystemExit(
            "RM07_GATE_BLOQUEADO: " + str(e)
        ) from e
