#!/usr/bin/env python3
"""CD06: frases de noticia do padrao-ouro e kit final do segundo anotador (B).

Proposta claude/proposta_cd06_revisao_pacote_b_v1.md (02/12/2026): B1 ("ok B1", 18h04), diretrizes v2 ("ok", 18h08),
N1a e N3a ("ok", 18h30). Revisao 1.0.0.

  N1a  populacao: escopo principal da cd07b_textos_v5, dentro da janela, com data (a mesma da coleta das datas),
       menos todas as paginas dos grupos candidatos da S5 (staging/cd07b_casca_candidatos), qualquer que seja o rotulo;
  N2   unidade: a segmentacao do CD05 2.1.0 (segmentar_pagina, conferida pelo sha256 do script instalado) aplicada ao
       corpo da noticia, com a regra de narrativa do CD05 sem a A1 (nao tabela de numeros, titulo, fragmento nem curta);
  N3a  elegivel: frase narrativa que cita pelo menos um codigo dos 346 FIIs (cd03_v2), em maiusculas, palavra inteira;
  N4   uma frase por noticia, uniforme entre as elegiveis; se a chave de texto (chave_frase do CD05) ja estiver na
       amostra ou nos kits do FNET (cd06_v1_amostras), sorteia-se outra noticia do mesmo estrato (troca registrada);
  N5   estratos = fonte; alocacao proporcional ao numero de noticias elegiveis (maiores restos); peso da frase =
       (N_h / n_h) x k_i; subamostra de B dentro das noticias de A, proporcional aos estratos; sementes 20261202 + 1..4;
  B1   A: 250 noticias; B: 50 delas. Kit final de B: as 150 frases do FNET do kit_concordancia_B (sorteio de 14/11) e
       as 50 noticias, misturadas em ordem sorteada.

Modos (na raiz do projeto):
  sortear [--write]   sem --write: previa (tudo calculado, nada gravado); com --write: publica registry/cd06_v2_noticias
  --self-test

Saidas (pasta nova, sem sobrescrita):
  kit_noticias_A.csv, kit_concordancia_B.csv     com texto: so no WSL (D2); a pagina de B vai direto do WSL para B
                                                 (o kit de B leva o nome do kit de concordancia, que a pagina v2 aceita)
  cd06_noticias_chave.csv, cd06_concordancia_B_chave.csv   sem texto, mas so no WSL ate o fim da rotulagem
  cd06_noticias_estratos.csv, cd06_noticias_resumo.txt, cd06_noticias_manifesto.json   sem texto: vao para o espelho
"""
import argparse
import csv
import hashlib
import importlib.util
import io
import json
import os
import random
import re
import shutil
import sys
import tempfile
import datetime as dt

VERSAO = "1.0.0"
MARCA_TESTE = "CD06-NOTICIAS-TESTE"
SEMENTE = 20261202
N_A, N_B = 250, 50
CHARS_VERIFICACAO = 10

V5 = "data/text_corpus/staging/cd07b_textos_v5"
META, MANIF_V5, PARQ = "cd07b_textos_meta.csv", "cd07b_textos_manifesto.json", "cd07b_textos.parquet"
CASCA = "data/text_corpus/staging/cd07b_casca_candidatos"
GRUPOS_CASCA, MANIF_CASCA = "cd07b_casca_grupos.csv", "cd07b_casca_candidatos_manifesto.json"
CD03 = "data/text_corpus/registry/cd03_v2"
IDENT, MANIF_CD03 = "cd03_identidade.csv", "cd03_manifesto.json"
CD05_SCRIPT = "scripts/cd05_selecionar_segmentar_fnet.py"
SHA_CD05 = "695096c00ccf816140fc5fd1b5b3eb89ad7929a6202e01fa22a0dd3e02b7689d"   # CD05 2.1.0
AMOSTRAS = "data/text_corpus/registry/cd06_v1_amostras"
MANIF_AMOSTRAS = "cd06_amostras_manifesto.json"
KITS_FNET = ("kit_padrao_A.csv", "kit_concordancia_B.csv", "kit_calibracao_A.csv")
SAIDA = "data/text_corpus/registry/cd06_v2_noticias"
MANIF_SAIDA = "cd06_noticias_manifesto.json"
CAMPOS_KIT = ["item", "verificacao", "texto", "contexto_antes", "contexto_depois",
              "q1", "q2", "q3", "q4", "q5", "observacao"]
CAMPOS_CHAVE = ["id", "url", "fonte", "N_h", "n_h", "k_i", "peso", "indice_unidade", "chave_frase", "verificacao",
                "codigos", "em_B", "item_kit_A", "item_kit_B"]
CAMPOS_CHAVE_B = ["item", "origem", "item_origem", "verificacao"]
CAMPOS_ESTRATOS = ["fonte", "noticias_populacao", "noticias_elegiveis", "frases_elegiveis", "n_A", "n_B", "trocas"]
RE_CODIGO = re.compile(r"(?<![0-9A-Za-z])([A-Z]{4}\d{2})(?![0-9A-Za-z])")


class Parada(Exception):
    def __init__(self, msg, codigo=2):
        super().__init__(msg)
        self.codigo = codigo


def sha_arquivo(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def verificacao(texto):
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:CHARS_VERIFICACAO]


def confere_manifesto(pasta, manifesto, nomes):
    pm = os.path.join(pasta, manifesto)
    if not os.path.exists(pm):
        raise Parada(f"manifesto nao encontrado: {pm}")
    man = json.load(open(pm, encoding="utf-8"))
    esperado = man.get("outputs_sha256") or {}
    for n in nomes:
        p = os.path.join(pasta, n)
        if not os.path.exists(p):
            raise Parada(f"arquivo nao encontrado: {p}")
        if esperado.get(n) != sha_arquivo(p):
            raise Parada(f"{p} nao confere com o manifesto")
    return sha_arquivo(pm)


def carregar_cd05(caminho):
    if not os.path.exists(caminho):
        raise Parada(f"script do CD05 nao encontrado: {caminho}")
    if sha_arquivo(caminho) != SHA_CD05:
        raise Parada(f"o script do CD05 nao e a revisao 2.1.0 (sha256 diferente): {caminho}")
    spec = importlib.util.spec_from_file_location("cd05_segmentacao", caminho)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def unidades(cd05, texto):
    """Unidades da noticia, na ordem: dicionarios com texto, narrativa e chave (regras do CD05, sem a A1)."""
    out = []
    for t, tipo in cd05.segmentar_pagina((texto or "").replace("\r\n", "\n").replace("\r", "\n")):
        n_pal = len(cd05.RE_PALAVRA_ALFA.findall(t))
        tit = cd05.eh_titulo(t, n_pal)
        narr = not (cd05.eh_tabela_numero(t) or tit or cd05.eh_fragmento(t, tipo, tit)
                    or n_pal < cd05.MIN_PALAVRAS_NARRATIVA)
        out.append({"texto": t, "narrativa": narr, "chave": cd05.chave_frase(t)})
    return out


def codigos(texto, fiis):
    return sorted({c for c in RE_CODIGO.findall(texto) if c in fiis})


def parse_iso(s):
    try:
        d = dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return None


def alocar(tamanhos, n):
    """Alocacao proporcional pelos maiores restos; empate pelo nome do estrato."""
    total = sum(tamanhos.values())
    if total == 0 or n == 0:
        return {h: 0 for h in tamanhos}
    if n > total:
        raise Parada(f"amostra de {n} maior que a populacao elegivel ({total})")
    exato = {h: n * v / total for h, v in tamanhos.items()}
    base = {h: int(x) for h, x in exato.items()}
    falta = n - sum(base.values())
    for h in sorted(tamanhos, key=lambda h: (-(exato[h] - base[h]), h))[:falta]:
        base[h] += 1
    return base


def ler_entradas(root, caminho_cd05):
    pv5 = os.path.join(root, V5)
    sha_man_v5 = confere_manifesto(pv5, MANIF_V5, [META, PARQ])
    pcas = os.path.join(root, CASCA)
    sha_man_casca = confere_manifesto(pcas, MANIF_CASCA, [GRUPOS_CASCA])
    pcd3 = os.path.join(root, CD03)
    sha_man_cd03 = confere_manifesto(pcd3, MANIF_CD03, [IDENT])
    pam = os.path.join(root, AMOSTRAS)
    sha_man_am = confere_manifesto(pam, MANIF_AMOSTRAS, list(KITS_FNET))
    cd05 = carregar_cd05(caminho_cd05)
    with open(os.path.join(pcas, GRUPOS_CASCA), encoding="utf-8-sig", newline="") as f:
        casca = {r["url"] for r in csv.DictReader(f)}
    with open(os.path.join(pcd3, IDENT), encoding="utf-8-sig", newline="") as f:
        fiis = {r["FII"].strip().upper() for r in csv.DictReader(f) if r.get("FII", "").strip()}
    if not fiis:
        raise Parada("lista de FIIs vazia na cd03_v2")
    pop, fora = [], {"fora_do_principal_ou_janela": 0, "sem_data": 0, "casca": 0}
    with open(os.path.join(pv5, META), encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if r.get("escopo") != "principal" or r.get("janela") != "dentro":
                fora["fora_do_principal_ou_janela"] += 1
                continue
            if parse_iso(r.get("data_publicacao_utc")) is None:
                fora["sem_data"] += 1
                continue
            if r["url"] in casca:
                fora["casca"] += 1
                continue
            pop.append({"url": r["url"], "fonte": r["fonte"]})
    if len({x["url"] for x in pop}) != len(pop):
        raise Parada("ha URL repetida na populacao")
    import pyarrow.parquet as pq
    t = pq.read_table(os.path.join(pv5, PARQ), columns=["url", "texto"]).to_pydict()
    textos = dict(zip(t["url"], t["texto"]))
    fnet = set()
    for k in KITS_FNET:
        with open(os.path.join(pam, k), encoding="utf-8-sig", newline="") as f:
            fnet |= {cd05.chave_frase(r["texto"]) for r in csv.DictReader(f)}
    with open(os.path.join(pam, "kit_concordancia_B.csv"), encoding="utf-8-sig", newline="") as f:
        leitor = csv.DictReader(f)
        if list(leitor.fieldnames or []) != CAMPOS_KIT:
            raise Parada("colunas do kit_concordancia_B diferentes do esperado")
        kit_b_fnet = list(leitor)
    shas = {"manifesto_v5": sha_man_v5, "manifesto_casca": sha_man_casca, "manifesto_cd03": sha_man_cd03,
            "manifesto_amostras": sha_man_am, "cd05_script": SHA_CD05, "n_fiis": len(fiis), "paginas_casca": len(casca)}
    return pop, fora, textos, fiis, fnet, kit_b_fnet, cd05, shas


def sortear(pop, textos, fiis, fnet, kit_b_fnet, cd05, n_a=N_A, n_b=N_B, semente=SEMENTE):
    # elegibilidade
    noticias = {}
    sem_texto = 0
    for x in pop:
        tx = textos.get(x["url"])
        if tx is None:
            sem_texto += 1
            continue
        us = unidades(cd05, tx)
        eleg = [i for i, u in enumerate(us) if u["narrativa"] and codigos(u["texto"], fiis)]
        noticias[x["url"]] = {"fonte": x["fonte"], "unidades": us, "eleg": eleg}
    pop_h, eleg_h, frases_h = {}, {}, {}
    for u, d in noticias.items():
        pop_h[d["fonte"]] = pop_h.get(d["fonte"], 0) + 1
        if d["eleg"]:
            eleg_h[d["fonte"]] = eleg_h.get(d["fonte"], 0) + 1
            frases_h[d["fonte"]] = frases_h.get(d["fonte"], 0) + len(d["eleg"])
    n_h = alocar(eleg_h, n_a)
    # A: noticias por estrato, uma frase por noticia, trocas por texto repetido
    rng = random.Random(semente + 1)
    usados = set(fnet)
    amostra, trocas = [], {h: 0 for h in eleg_h}
    for h in sorted(eleg_h):
        urls = sorted(u for u, d in noticias.items() if d["fonte"] == h and d["eleg"])
        rng.shuffle(urls)
        pegos = 0
        for u in urls:
            if pegos == n_h[h]:
                break
            d = noticias[u]
            i = d["eleg"][rng.randrange(len(d["eleg"]))]
            un = d["unidades"][i]
            if un["chave"] in usados:
                trocas[h] += 1
                continue
            usados.add(un["chave"])
            amostra.append({"url": u, "fonte": h, "N_h": eleg_h[h], "n_h": n_h[h], "k_i": len(d["eleg"]),
                            "peso": eleg_h[h] / n_h[h] * len(d["eleg"]), "indice_unidade": i,
                            "chave_frase": un["chave"], "texto": un["texto"],
                            "contexto_antes": d["unidades"][i - 1]["texto"] if i > 0 else "",
                            "contexto_depois": d["unidades"][i + 1]["texto"] if i + 1 < len(d["unidades"]) else "",
                            "codigos": " ".join(codigos(un["texto"], fiis))})
            pegos += 1
        if pegos < n_h[h]:
            raise Parada(f"o estrato {h} nao tem noticias suficientes depois das trocas ({pegos} de {n_h[h]})")
    for k, a in enumerate(amostra, 1):
        a["id"] = f"N{k:03d}"
        a["verificacao"] = verificacao(a["texto"])
    # B: subamostra proporcional dentro de A
    rng_b = random.Random(semente + 2)
    na_h = {}
    for a in amostra:
        na_h[a["fonte"]] = na_h.get(a["fonte"], 0) + 1
    nb_h = alocar(na_h, n_b)
    em_b = set()
    for h in sorted(na_h):
        ids = sorted(a["id"] for a in amostra if a["fonte"] == h)
        em_b |= set(rng_b.sample(ids, nb_h[h]))
    for a in amostra:
        a["em_B"] = int(a["id"] in em_b)
    # kit de noticias de A (ordem sorteada)
    ordem_a = list(amostra)
    random.Random(semente + 4).shuffle(ordem_a)
    kit_a = []
    for k, a in enumerate(ordem_a, 1):
        a["item_kit_A"] = k
        kit_a.append({"item": k, "verificacao": a["verificacao"], "texto": a["texto"],
                      "contexto_antes": a["contexto_antes"], "contexto_depois": a["contexto_depois"]})
    # kit final de B: FNET (150) + noticias de B, ordem sorteada
    base_b = [("fnet", r["item"], {k: r[k] for k in ("verificacao", "texto", "contexto_antes", "contexto_depois")})
              for r in kit_b_fnet]
    base_b += [("noticia", a["id"], {"verificacao": a["verificacao"], "texto": a["texto"],
                                     "contexto_antes": a["contexto_antes"], "contexto_depois": a["contexto_depois"]})
               for a in amostra if a["em_B"]]
    random.Random(semente + 3).shuffle(base_b)
    kit_b, chave_b = [], []
    por_id = {a["id"]: a for a in amostra}
    for k, (orig, it, r) in enumerate(base_b, 1):
        kit_b.append({"item": k, **r})
        chave_b.append({"item": k, "origem": orig, "item_origem": it, "verificacao": r["verificacao"]})
        if orig == "noticia":
            por_id[it]["item_kit_B"] = k
    if len({r["verificacao"] for r in kit_b}) != len(kit_b) or len({r["verificacao"] for r in kit_a}) != len(kit_a):
        raise Parada("codigo de verificacao repetido num kit")
    estratos = [{"fonte": h, "noticias_populacao": pop_h.get(h, 0), "noticias_elegiveis": eleg_h.get(h, 0),
                 "frases_elegiveis": frases_h.get(h, 0), "n_A": n_h.get(h, 0), "n_B": nb_h.get(h, 0),
                 "trocas": trocas.get(h, 0)} for h in sorted(pop_h)]
    cont = {"noticias_com_texto": len(noticias), "noticias_sem_texto": sem_texto,
            "noticias_elegiveis": sum(eleg_h.values()), "frases_elegiveis": sum(frases_h.values()),
            "n_A": len(amostra), "n_B": len(em_b), "trocas": sum(trocas.values()),
            "kit_final_B": len(kit_b), "kit_final_B_fnet": sum(1 for c in chave_b if c["origem"] == "fnet")}
    return amostra, kit_a, kit_b, chave_b, estratos, cont


def csv_bytes(campos, linhas):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=campos, lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    for l in linhas:
        w.writerow({c: l.get(c, "") for c in campos})
    return buf.getvalue().encode("utf-8")


def resumo_txt(fora, cont, estratos, shas, semente):
    L = [f"CD06 frases de noticia {VERSAO} (N1a, N2, N3a, N4, N5, B1)",
         f"Populacao: escopo principal da v5, dentro da janela, com data, sem as {shas['paginas_casca']} paginas candidatas da S5",
         f"  fora: {fora['fora_do_principal_ou_janela']} fora do principal ou da janela; {fora['sem_data']} sem data; "
         f"{fora['casca']} paginas da S5",
         f"Noticias com texto: {cont['noticias_com_texto']} (sem texto: {cont['noticias_sem_texto']})",
         f"Noticias com frase elegivel (narrativa com codigo de um dos {shas['n_fiis']} FIIs): {cont['noticias_elegiveis']}; "
         f"frases elegiveis: {cont['frases_elegiveis']}",
         f"Amostra A: {cont['n_A']} noticias (1 frase cada); B: {cont['n_B']} delas; trocas por texto repetido: {cont['trocas']}",
         f"Kit final de B: {cont['kit_final_B']} itens ({cont['kit_final_B_fnet']} do FNET + {cont['n_B']} noticias)",
         f"Sementes: A {semente + 1}; B {semente + 2}; ordem do kit de B {semente + 3}; ordem do kit de A {semente + 4}",
         "", f"{'fonte':<20} {'pop':>6} {'eleg':>6} {'frases':>7} {'n_A':>4} {'n_B':>4} {'trocas':>6}"]
    for e in estratos:
        L.append(f"{e['fonte']:<20} {e['noticias_populacao']:>6} {e['noticias_elegiveis']:>6} {e['frases_elegiveis']:>7} "
                 f"{e['n_A']:>4} {e['n_B']:>4} {e['trocas']:>6}")
    return "\n".join(L) + "\n"


def publicar(dest, arquivos, manifesto):
    if os.path.exists(dest):
        raise Parada(f"{dest} ja existe; nada foi gravado")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = tempfile.mkdtemp(prefix=".cd06n_tmp_", dir=os.path.dirname(dest))
    try:
        for n, b in arquivos.items():
            with open(os.path.join(tmp, n), "wb") as f:
                f.write(b)
        manifesto = dict(manifesto)
        manifesto["outputs_sha256"] = {n: sha_arquivo(os.path.join(tmp, n)) for n in sorted(arquivos)}
        with open(os.path.join(tmp, MANIF_SAIDA), "w", encoding="utf-8") as f:
            json.dump(manifesto, f, ensure_ascii=False, indent=2, sort_keys=True)
        os.rename(tmp, dest)
    finally:
        if os.path.exists(tmp):
            shutil.rmtree(tmp)


def modo_sortear(a):
    root = a.root
    caminho_cd05 = a.cd05 or os.path.join(root, CD05_SCRIPT)
    pop, fora, textos, fiis, fnet, kit_b_fnet, cd05, shas = ler_entradas(root, caminho_cd05)
    print(f"CD06 frases de noticia {VERSAO} - {'GRAVANDO' if a.write else 'previa (nada e gravado)'}", flush=True)
    amostra, kit_a, kit_b, chave_b, estratos, cont = sortear(pop, textos, fiis, fnet, kit_b_fnet, cd05, a.n_a, a.n_b)
    res = resumo_txt(fora, cont, estratos, shas, SEMENTE)
    print(res, end="")
    dest = os.path.join(root, SAIDA)
    if os.path.exists(dest):
        raise Parada(f"{SAIDA} ja existe; nada foi gravado")
    if not a.write:
        print("PREVIA OK")
        return 0
    arquivos = {"kit_noticias_A.csv": csv_bytes(CAMPOS_KIT, kit_a), "kit_concordancia_B.csv": csv_bytes(CAMPOS_KIT, kit_b),
                "cd06_noticias_chave.csv": csv_bytes(CAMPOS_CHAVE, amostra),
                "cd06_concordancia_B_chave.csv": csv_bytes(CAMPOS_CHAVE_B, chave_b),
                "cd06_noticias_estratos.csv": csv_bytes(CAMPOS_ESTRATOS, estratos),
                "cd06_noticias_resumo.txt": res.encode("utf-8")}
    man = {"script": "cd06_noticias.py", "versao": VERSAO, "script_sha256": sha_arquivo(os.path.abspath(__file__)),
           "criado_em_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "proposta": "claude/proposta_cd06_revisao_pacote_b_v1.md; B1 (ok 18h04), diretrizes v2 (ok 18h08), "
                       "N1a e N3a (ok 18h30), em 02/12/2026",
           "entradas": shas, "parametros": {"n_A": a.n_a, "n_B": a.n_b, "semente_base": SEMENTE,
                                             "sementes": {"A": SEMENTE + 1, "B": SEMENTE + 2, "ordem_kit_B": SEMENTE + 3,
                                                          "ordem_kit_A": SEMENTE + 4},
                                             "peso": "(N_h / n_h) x k_i", "alocacao": "proporcional, maiores restos",
                                             "elegivel": "frase narrativa do CD05 (sem A1) com codigo de FII da cd03_v2",
                                             "regex_codigo": RE_CODIGO.pattern},
           "fora": fora, "contagens": cont,
           "so_no_wsl": ["kit_noticias_A.csv", "kit_concordancia_B.csv", "cd06_noticias_chave.csv", "cd06_concordancia_B_chave.csv"],
           "vao_para_o_espelho": ["cd06_noticias_estratos.csv", "cd06_noticias_resumo.txt", MANIF_SAIDA]}
    publicar(dest, arquivos, man)
    print(f"PUBLICADO: {SAIDA}")
    return 0


# ------------------------------------------------------------------------------------------------- self-test
def projeto_sintetico(root, caminho_cd05):
    """Projeto falso para o self-test e o ensaio do roteiro: v5, S5, cd03_v2 e kits do FNET, com manifestos."""
    import pandas as pd
    for d in (V5, CASCA, CD03, AMOSTRAS, "scripts"):
        os.makedirs(os.path.join(root, d))
    shutil.copy(caminho_cd05, os.path.join(root, CD05_SCRIPT))
    rng = random.Random(5)
    fontes = {"fa": 40, "fb": 25, "fc": 10}
    meta, parq = [], []
    frase_fnet = "O fundo AAAA11 informou aos cotistas que a vacância física do portfólio caiu no mês."
    repetida = "O fundo BBBB11 comunicou a renovação do contrato de locação do galpão por mais dez anos."
    for f, k in fontes.items():
        for i in range(k):
            u = f"https://{f}.com.br/n/{i}/"
            if i % 3 == 0:
                tx = f"Texto sem codigo de fundo numero {i} com palavras suficientes aqui.\nOutra frase qualquer sem nada."
            else:
                cod = ["AAAA11", "BBBB11", "CCCC11"][i % 3]
                pal = f"{f}{chr(97 + i % 26)}{chr(97 + i // 26)}"
                tx = (f"Abertura da noticia {pal} sobre o mercado imobiliario em geral hoje.\n"
                      f"O fundo {cod} anunciou o pagamento {pal} por cota aos cotistas no mes.\n"
                      f"Segundo a gestora {pal}, o {cod} manteve a ocupacao alta no periodo.\n"
                      f"O {cod} subiu hoje.\n{cod} Dividendos\nFim.")
            if f == "fa" and i in (1, 2):
                tx = repetida + "\nFrase final sem codigo nenhum aqui para completar."
            if f == "fb" and i == 1:
                tx = frase_fnet + "\nMais uma linha sem codigo para completar o texto."
            esc, jan = ("principal", "dentro")
            if f == "fc" and i == 5:
                esc = "secundario"
            if f == "fc" and i == 7:
                jan = "fora"
            meta.append({"url": u, "fonte": f, "escopo": esc, "janela": jan,
                         "data_publicacao_utc": "2024-01-01T10:00:00+00:00"})
            parq.append({"url": u, "titulo": "t", "texto": tx})
    meta.append({"url": "https://fa.com.br/semdata/", "fonte": "fa", "escopo": "principal", "janela": "dentro",
                 "data_publicacao_utc": ""})
    pv5 = os.path.join(root, V5)
    with open(os.path.join(pv5, META), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(meta[0].keys()))
        w.writeheader()
        w.writerows(meta)
    pd.DataFrame(parq).to_parquet(os.path.join(pv5, PARQ), index=False)

    def manifesta(pasta, nome, arqs):
        json.dump({"outputs_sha256": {a: sha_arquivo(os.path.join(pasta, a)) for a in arqs}},
                  open(os.path.join(pasta, nome), "w"))
    manifesta(pv5, MANIF_V5, [META, PARQ])
    pc = os.path.join(root, CASCA)
    with open(os.path.join(pc, GRUPOS_CASCA), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["grupo", "fonte", "n_paginas", "ordem", "url"])
        w.writeheader()
        w.writerow({"grupo": "G001", "fonte": "fa", "n_paginas": 2, "ordem": 1, "url": "https://fa.com.br/n/4/"})
        w.writerow({"grupo": "G001", "fonte": "fa", "n_paginas": 2, "ordem": 2, "url": "https://fa.com.br/n/5/"})
    manifesta(pc, MANIF_CASCA, [GRUPOS_CASCA])
    p3 = os.path.join(root, CD03)
    with open(os.path.join(p3, IDENT), "w", encoding="utf-8", newline="") as f:
        f.write("FII,cnpj\nAAAA11,1\nBBBB11,2\nCCCC11,3\n")
    manifesta(p3, MANIF_CD03, [IDENT])
    pa = os.path.join(root, AMOSTRAS)
    for k, txts in (("kit_padrao_A.csv", [frase_fnet, "Frase do FNET numero um com varias palavras aqui."]),
                    ("kit_calibracao_A.csv", ["Frase da calibracao com varias palavras aqui e ali."]),
                    ("kit_concordancia_B.csv", [f"Frase do FNET para B numero {j} com varias palavras." for j in range(6)])):
        with open(os.path.join(pa, k), "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=CAMPOS_KIT)
            w.writeheader()
            for j, t in enumerate(txts, 1):
                w.writerow({"item": j, "verificacao": verificacao(t), "texto": t, "contexto_antes": "a",
                            "contexto_depois": "d", **{q: "" for q in ("q1", "q2", "q3", "q4", "q5", "observacao")}})
    manifesta(pa, MANIF_AMOSTRAS, list(KITS_FNET))

    return frase_fnet, repetida, pc, pv5


def self_test(caminho_cd05):
    import pandas as pd
    falhas, n = [], [0]

    def ok(c, nome):
        n[0] += 1
        print(("ok    " if c else "FALHA ") + nome)
        if not c:
            falhas.append(nome)

    cd05 = carregar_cd05(caminho_cd05)
    us = unidades(cd05, "O fundo XPTO11 anunciou a distribuição de R$ 0,95 por cota aos cotistas.\nDividendos\n"
                        "O ABCD11 também divulgou resultados.")
    ok([u["narrativa"] for u in us] == [True, False, False], "N2: narrativa do CD05 (titulo e frase curta ficam fora)")
    f3 = {"XPTO11", "ABCD11"}
    ok(codigos("O XPTO11 e o ABCD11 subiram; o QQQQ11 caiu.", f3) == ["ABCD11", "XPTO11"]
       and codigos("o xpto11 e o AXPTO11 e XPTO111 e XPTO11B", f3) == [], "N3a: codigo da lista, maiusculo, palavra inteira")
    ok(alocar({"a": 10, "b": 20, "c": 70}, 10) == {"a": 1, "b": 2, "c": 7}
       and sum(alocar({"a": 1, "b": 1, "c": 1}, 2).values()) == 2, "alocacao pelos maiores restos")
    tmp = tempfile.mkdtemp(prefix="cd06n_teste_")
    root = os.path.join(tmp, "proj")
    frase_fnet, repetida, pc, pv5 = projeto_sintetico(root, caminho_cd05)

    def manifesta(pasta, nome, arqs):
        json.dump({"outputs_sha256": {a: sha_arquivo(os.path.join(pasta, a)) for a in arqs}},
                  open(os.path.join(pasta, nome), "w"))
    class A:
        pass
    args = A()
    args.root, args.cd05, args.n_a, args.n_b, args.write = root, None, 12, 4, False
    buf = io.StringIO()
    import contextlib
    with contextlib.redirect_stdout(buf):
        rc = modo_sortear(args)
    out = buf.getvalue()
    ok(rc == 0 and "PREVIA OK" in out and not os.path.exists(os.path.join(root, SAIDA)), "previa: nada gravado")
    pop, fora, textos, fiis, fnet, kitb, m5, shas = ler_entradas(root, os.path.join(root, CD05_SCRIPT))
    ok(len(pop) == 71 and fora["casca"] == 2 and fora["sem_data"] == 1 and fora["fora_do_principal_ou_janela"] == 2,
       "N1a: populacao sem secundario, fora da janela, sem data e paginas da S5 (71)")
    am, ka, kb, chb, est, cont = sortear(pop, textos, fiis, fnet, kitb, m5, 12, 4)
    ok(len(am) == 12 and len(ka) == 12 and cont["n_B"] == 4 and len(kb) == 10 and cont["kit_final_B_fnet"] == 6,
       "tamanhos: 12 em A, 4 em B, kit de B com 6 do FNET + 4")
    ok(len({a["url"] for a in am}) == 12, "N4: uma frase por noticia")
    ok(all(a["codigos"] and m5.chave_frase(a["texto"]) == a["chave_frase"] for a in am), "todas as frases citam um FII")
    ok(all(unidades(m5, textos[a["url"]])[a["indice_unidade"]]["texto"] == a["texto"] for a in am), "indice da frase confere")
    ok(all(unidades(m5, textos[a["url"]])[a["indice_unidade"]]["narrativa"] for a in am)
       and any(codigos(u["texto"], fiis) and not u["narrativa"] for a in am for u in unidades(m5, textos[a["url"]])),
       "N2/N3a: so frases narrativas (as curtas e os titulos com codigo ficam fora)")
    ok(m5.chave_frase(frase_fnet) not in {a["chave_frase"] for a in am}, "N4: frase igual a uma do FNET nao entra")
    ok(sum(1 for a in am if a["chave_frase"] == m5.chave_frase(repetida)) <= 1, "N4: texto repetido entra uma vez so")
    e = {x["fonte"]: x for x in est}
    ok(e["fa"]["n_A"] + e["fb"]["n_A"] + e["fc"]["n_A"] == 12 and e["fa"]["n_A"] >= e["fb"]["n_A"] >= e["fc"]["n_A"],
       "N5: alocacao proporcional")
    ok(all(abs(a["peso"] - a["N_h"] / a["n_h"] * a["k_i"]) < 1e-9 for a in am), "N5: peso (N_h/n_h) x k_i")
    ok({a["id"] for a in am if a["em_B"]} <= {a["id"] for a in am} and sum(a["em_B"] for a in am) == 4
       and all(sum(1 for a in am if a["fonte"] == h and a["em_B"]) == e[h]["n_B"] for h in e)
       and e["fa"]["n_B"] >= e["fb"]["n_B"] >= e["fc"]["n_B"], "B dentro de A, proporcional aos estratos")
    pop_fb = [x for x in pop if x["fonte"] == "fb"]
    eleg_fb = sum(1 for x in pop_fb if any(u["narrativa"] and codigos(u["texto"], fiis) for u in unidades(m5, textos[x["url"]])))
    try:
        sortear(pop_fb, textos, fiis, fnet, kitb, m5, eleg_fb, 1)
        ok(False, "N4: a noticia com frase igual a uma do FNET nunca entra (todas as elegiveis pedidas: falta uma)")
    except Parada as ex:
        ok("nao tem noticias suficientes" in str(ex), "N4: a noticia com frase igual a uma do FNET nunca entra (todas as elegiveis pedidas: falta uma)")
    am_fb, *_ = sortear(pop_fb, textos, fiis, fnet, kitb, m5, eleg_fb - 1, 1)
    ok(m5.chave_frase(frase_fnet) not in {a["chave_frase"] for a in am_fb} and len(am_fb) == eleg_fb - 1,
       "N4: com uma a menos, todas as outras entram")
    ok(sorted(r["verificacao"] for r in kb) == sorted([r["verificacao"] for r in kitb]
                                                     + [a["verificacao"] for a in am if a["em_B"]]),
       "kit de B = FNET + noticias de B")
    ok([r["item"] for r in kb] == list(range(1, 11)) and [r["item"] for r in ka] == list(range(1, 13)), "itens 1..n")
    am2, ka2, kb2, *_ = sortear(pop, textos, fiis, fnet, kitb, m5, 12, 4)
    am3, *_ = sortear(pop, textos, fiis, fnet, kitb, m5, 12, 4, semente=SEMENTE + 100)
    ok([a["url"] for a in am2] == [a["url"] for a in am] and kb2 == kb, "mesma semente: mesmo sorteio")
    ok([a["url"] for a in am3] != [a["url"] for a in am], "outra semente: outro sorteio")
    args.write = True
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = modo_sortear(args)
    dest = os.path.join(root, SAIDA)
    ok(rc == 0 and os.path.exists(os.path.join(dest, MANIF_SAIDA)), "--write publica")
    man = json.load(open(os.path.join(dest, MANIF_SAIDA)))
    ok(all(man["outputs_sha256"][nm] == sha_arquivo(os.path.join(dest, nm)) for nm in man["outputs_sha256"]),
       "manifesto confere")
    textos_am = [a["texto"] for a in am] + [r["texto"] for r in kitb]
    sem_texto = ("cd06_noticias_estratos.csv", "cd06_noticias_resumo.txt", MANIF_SAIDA, "cd06_noticias_chave.csv",
                 "cd06_concordancia_B_chave.csv")
    ok(all(t not in open(os.path.join(dest, nm), encoding="utf-8").read() for nm in sem_texto for t in textos_am),
       "estratos, resumo, manifesto e chaves sem texto")
    kb_csv = list(csv.DictReader(open(os.path.join(dest, "kit_concordancia_B.csv"), encoding="utf-8")))
    ok(len(kb_csv) == 10 and list(kb_csv[0].keys()) == CAMPOS_KIT and all(not r["q1"] for r in kb_csv),
       "kit de B no formato do CD06, sem rotulos")
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            modo_sortear(args)
        ok(False, "nao sobrescreve")
    except Parada:
        ok(True, "nao sobrescreve")
    with open(os.path.join(pc, GRUPOS_CASCA), "a", encoding="utf-8") as f:
        f.write("G002,fb,2,1,https://fb.com.br/n/2/\n")
    try:
        ler_entradas(root, os.path.join(root, CD05_SCRIPT))
        ok(False, "S5 alterada: para")
    except Parada as ex:
        ok("nao confere" in str(ex), "S5 alterada: para")
    manifesta(pc, MANIF_CASCA, [GRUPOS_CASCA])
    with open(os.path.join(root, CD05_SCRIPT), "a", encoding="utf-8") as f:
        f.write("\n# alterado\n")
    try:
        ler_entradas(root, os.path.join(root, CD05_SCRIPT))
        ok(False, "CD05 diferente da 2.1.0: para")
    except Parada as ex:
        ok("2.1.0" in str(ex), "CD05 diferente da 2.1.0: para")
    shutil.copy(caminho_cd05, os.path.join(root, CD05_SCRIPT))
    with open(os.path.join(pv5, META), "a", encoding="utf-8") as f:
        f.write("\n")
    try:
        ler_entradas(root, os.path.join(root, CD05_SCRIPT))
        ok(False, "v5 alterada: para")
    except Parada as ex:
        ok("nao confere" in str(ex), "v5 alterada: para")
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"{MARCA_TESTE}: {'APROVADO' if not falhas else 'REPROVADO'} ({n[0] - len(falhas)} de {n[0]} verificacoes)")
    return 0 if not falhas else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("modo", nargs="?", choices=["sortear"])
    ap.add_argument("--root", default=".")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--cd05", help="caminho do script do CD05 2.1.0 (padrao: scripts/ do projeto)")
    ap.add_argument("--n-a", type=int, default=N_A, help=argparse.SUPPRESS)
    ap.add_argument("--n-b", type=int, default=N_B, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.self_test:
        c = a.cd05 or os.path.join(a.root, CD05_SCRIPT)
        if not os.path.exists(c):
            c = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cd05_selecionar_segmentar_fnet.py")
        return self_test(c)
    if not a.modo:
        ap.error("informe o modo")
    try:
        return modo_sortear(a)
    except Parada as e:
        print(f"PARE: {e}")
        return e.codigo


if __name__ == "__main__":
    sys.exit(main())
