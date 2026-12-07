#!/usr/bin/env python3
"""CD07b, V-N6c: conferencia manual do texto das noticias depois da limpeza 1.0.2 (cd07b_textos_v4).

Revisao 1.2.0 (01/12/2026), proposta claude/proposta_cd07b_limpeza_102_v1.md, aprovada com "ok" as 8h44 (L3a):
  - le a staging/cd07b_textos_v4 (limpeza 1.0.2, conferida pelo manifesto, com a V-E2 e a V-E2d aprovadas);
  - populacao da principal e dos extras: paginas do corpus com escopo 'principal', SEM as paginas sorteadas na V-N6
    (staging/cd07b_vn6_v1_amostra) e na V-N6b (staging/cd07b_vn6b_amostra), que serviram para desenhar as regras;
  - 60 na principal, com a mesma alocacao e o mesmo criterio (>= 0,90 e Wilson inferior >= 0,80); nova semente,
    20261201, fixada antes do sorteio;
  - extras: 5 de cada fonte que voltou como decisao (capitalizo, daytradebrasil, infomoney) e 5 do investidor10; mais
    de 1 nao ok em 5 volta como decisao;
  - estrato 'video' (L2a): 30 paginas sorteadas do subcorpus video (capitalizo e daytradebrasil com video), so com a
    pergunta "a pagina tem noticia aproveitavel?"; descritivo, com Wilson; se mais de 30% tiverem noticia, a L2c
    (classificador por pagina) volta como decisao;
  - lembrete com exemplos do que e e do que nao e lixo, sempre visivel na pagina (aviso legal e cotacoes de resumo de
    mercado nao sao lixo; "leia tambem", rotulo "Publicidade", convites e anuncios sao);
  - pastas novas: staging/cd07b_vn6c_amostra e staging/cd07b_vn6c; CSV de respostas cd07b_vn6c_rotulos.csv.

Historico (1.1.x, V-N6b):

Proposta M1 aprovada em 30/11/2026, 12h39 ("ok"): PROPOSTA_CD07b_M1_regras_extracao_v1.md, M4a.
  - 60 paginas na amostra principal, estratificadas como na F4a (1 por fonte, o resto proporcional ao volume);
  - 5 extras de cada fonte com regra de site (M1a), fora da principal: a fonte com menos de 4 de 5 ok volta como decisao;
  - 10 extras entre as paginas com mais texto removido pelo molde (M2a), uma por fonte, nas 10 fontes com mais caracteres
    removidos: a pagina com mais remocao de cada uma (descritivo; a que nao estiver ok volta como decisao);
  - criterio, sem mudanca: pelo menos 90% de textos completos e sem lixo, com limite inferior de Wilson >= 0,80, so nas
    60 paginas da amostra principal;
  - video (M4a): "completo" passa a ser "todo o texto da pagina"; o video nao e texto.

Revisao 1.1.1 (30/11/2026): so o caminho padrao dos textos, que passa a ser a staging/cd07b_textos_v3 (limpeza 1.0.1,
proposta_cd07b_limpeza_101_v2.md, "ok" as 14h44). Sorteio, criterio e pagina iguais aos da 1.1.0.

Revisao 1.1.0 (30/11/2026), sobre a 1.0.0 (V-N6 da v1). Muda so o que a M4a pede:
  - le a staging/cd07b_textos_v2 (desde a 1.1.1, a v3), conferida pelo manifesto, e exige a V-E2 aprovada nela;
  - nova semente (20261141), fixada antes do sorteio; o mesmo algoritmo de alocacao e de sorteio por fonte da 1.0.0;
  - os estratos extras da F4a (fonte com regra propria) saem; entram os da M4a;
  - instrucao nova sobre video na pagina de conferencia;
  - pastas novas: staging/cd07b_vn6b_amostra e staging/cd07b_vn6b.
Escolhas de implementacao da 1.0.0 mantidas: populacao = paginas do corpus (HTML, sem erro, janela 'dentro' ou
'sem_data'); ordem sorteada, sem agrupar por fonte e sem mostrar as marcas; "nao e noticia" conta como nao ok.

Subcomandos (sem --write, so previa; nada e gravado):
  sortear   le staging/cd07b_textos_v4, sorteia e grava a amostra (sem texto) e a pagina HTML (com texto, so no WSL)
  avaliar   le o CSV baixado da pagina (cd07b_vn6c_rotulos.csv), confere com a amostra e calcula a V-N6c

D2: o texto das noticias fica so no WSL. A pagina HTML e o arquivo de observacoes nao vao para o espelho.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html as htmllib
import importlib.util
import io
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

VERSAO = "CD07b_VN6c"
REVISAO = "1.2.0"
SHA_COLETOR = "b11ae1a58a62dfe9141eb45a18db6bd57fb29fa8830a976c461b25e7488a3522"   # coletor 1.2.0
COLETOR_PADRAO = "scripts/cd07b_coletar_portais.py"
TEXTOS_PADRAO = "data/text_corpus/staging/cd07b_textos_v4"   # 1.2.0: a v4 (limpeza 1.0.2)
AMOSTRA_PADRAO = "data/text_corpus/staging/cd07b_vn6c_amostra"
AVALIACAO_PADRAO = "data/text_corpus/staging/cd07b_vn6c"
VERSAO_TEXTOS = "CD07b_limpeza_v1"
SEMENTE = 20261201
N_PRINCIPAL = 60
N_EXTRA_DECISAO = 5
FONTES_EXTRA = ("capitalizo", "daytradebrasil", "infomoney", "investidor10")
N_VIDEO = 30
LIMIAR_VIDEO = 0.30           # mais de 30% das paginas de video com noticia: a L2c volta como decisao
MAX_FALHAS_REGRA = 1          # fonte com mais de 1 nao ok nas 5 extras (menos de 4 de 5) volta como decisao
AMOSTRAS_ANTERIORES = ("data/text_corpus/staging/cd07b_vn6_v1_amostra/cd07b_vn6_amostra.csv",
                       "data/text_corpus/staging/cd07b_vn6b_amostra/cd07b_vn6_amostra.csv")
LIMIAR_P = 0.90
LIMIAR_WILSON = 0.80
Z95 = 1.959963984540054
JANELAS_NO_CORPUS = ("dentro", "sem_data")
CAMPOS_AMOSTRA = ["item", "estrato", "fonte", "url", "url_final", "janela", "data_publicacao_utc", "data_publicacao_origem",
                  "n_chars", "marcada", "regra_aplicada", "molde_chars_removidos", "com_video", "l1_chars_removidos", "l1_trava",
                  "escopo", "sha256_normalizado",
                  "warc_arquivo", "warc_posicao", "warc_tamanho"]
CAMPOS_ALOCACAO = ["fonte", "paginas_extraidas", "populacao", "fora_janela", "sem_texto_ou_erro", "escopo_video",
                   "excluidas_anteriores", "n_principal", "n_extra_decisao", "n_video", "peso_principal"]
CAMPOS_ROTULOS = ["item", "url", "fonte", "estrato", "completo", "lixo", "titulo_ok", "noticia_video", "observacao",
                  "amostra_sha256"]
CAMPOS_RESULTADO = ["item", "estrato", "fonte", "url", "completo", "lixo", "titulo_ok", "noticia_video", "ok"]
CAMPOS_POR_FONTE = ["fonte", "estrato", "n", "ok", "incompleto", "com_lixo", "nao_noticia", "titulo_errado", "proporcao_ok",
                    "com_noticia_video", "volta_como_decisao"]
RESPOSTAS = {"completo": ("sim", "nao", "nao_noticia"), "lixo": ("nao", "sim"), "titulo_ok": ("sim", "nao")}
RESPOSTAS_VIDEO = {"noticia_video": ("sim", "nao")}


# ----------------------------------------------------------------- utilitarios

def agora_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def json_bytes(obj) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n").encode("utf-8")


def csv_bytes(linhas: list[dict], campos: list[str]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=campos, quoting=csv.QUOTE_ALL, lineterminator="\r\n", extrasaction="ignore")
    w.writeheader()
    w.writerows(linhas)
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


def ler_csv(p: Path) -> list[dict]:
    with p.open(encoding="utf-8-sig", newline="") as f:
        return [dict(r) for r in csv.DictReader(f)]


def wilson(k: int, n: int, z: float = Z95) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    p = k / n
    c = z * z
    meio = (p + c / (2 * n)) / (1 + c / n)
    larg = z * math.sqrt(p * (1 - p) / n + c / (4 * n * n)) / (1 + c / n)
    return meio - larg, meio + larg


def publicar(raiz: Path, destino_rel: str, arquivos: dict[str, bytes], manifesto: dict, nome_manifesto: str) -> Path:
    destino = (raiz / destino_rel).resolve()
    if not str(destino).startswith(str(raiz.resolve()) + os.sep):
        raise SystemExit("Destino fora da raiz do projeto")
    if destino.exists():
        raise SystemExit(f"Saida existente, sem sobrescrita: {destino}. Nada foi gravado.")
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=".vn6_tmp_", dir=destino.parent))
    try:
        for nome, dados in arquivos.items():
            (tmp / nome).write_bytes(dados)
        manifesto = dict(manifesto)
        manifesto["outputs_sha256"] = {p.name: sha256_arquivo(p) for p in sorted(tmp.iterdir()) if p.is_file()}
        (tmp / nome_manifesto).write_bytes(json_bytes(manifesto))
        os.rename(tmp, destino)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    return destino


def carregar_coletor(caminho: Path, sha_esperado: str | None):
    """Usa o coletor 1.2.0 instalado como biblioteca (leitura do WARC e decodificacao do HTML), conferido pelo sha256."""
    if not caminho.exists():
        raise SystemExit(f"Coletor nao encontrado: {caminho}")
    sha = sha256_arquivo(caminho)
    if sha_esperado and sha != sha_esperado:
        raise SystemExit(f"Coletor com sha256 inesperado ({sha[:12]}...); esperado o 1.2.0 ({sha_esperado[:12]}...).")
    spec = importlib.util.spec_from_file_location("cd07b_coletor_vn6", caminho)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, sha


def ler_textos(pasta: Path) -> tuple[pd.DataFrame, dict, str]:
    """Le a publicacao da limpeza (v2), exige a V-E2 aprovada e confere cada arquivo usado contra o manifesto dela."""
    man_p = pasta / "cd07b_textos_manifesto.json"
    if not man_p.exists():
        raise SystemExit(f"Manifesto ausente: {man_p}. Rode antes a limpeza 1.0.2 (cd07b_textos_v4). Nada foi gravado.")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    if (man.get("versao") != VERSAO_TEXTOS or str(man.get("revisao_script")) != "1.0.2" or str(man.get("ve2_aprovada")) != "1"
            or str(man.get("ve2d_aprovada")) != "1" or not man.get("regras_site")):
        raise SystemExit("A publicacao lida nao e a limpeza 1.0.2 com a V-E2 e a V-E2d aprovadas. Nada foi gravado.")
    for nome in ("cd07b_textos_meta.csv", "cd07b_textos.parquet"):
        p = pasta / nome
        if not p.exists() or sha256_arquivo(p) != man.get("outputs_sha256", {}).get(nome):
            raise SystemExit(f"{nome} ausente ou diferente do manifesto da extracao. Nada foi gravado.")
    meta = pd.read_csv(pasta / "cd07b_textos_meta.csv", dtype=str, keep_default_na=False, encoding="utf-8-sig")
    if "escopo" not in meta.columns or not set(meta["escopo"]) <= {"principal", "video"}:
        raise SystemExit("A tabela da limpeza nao tem a coluna escopo (principal ou video) da L2a. Nada foi gravado.")
    return meta, man, sha256_arquivo(man_p)


# ----------------------------------------------------------------- populacao, alocacao e sorteio

def _flag(v) -> bool:
    return str(v).strip() not in ("", "0", "0.0", "False", "false", "nan")


def populacao(meta: pd.DataFrame) -> pd.DataFrame:
    """Corpus (HTML, sem erro, janela dentro ou sem data), todos os escopos."""
    com_texto = ~meta["nao_html"].map(_flag) & (meta["erro_extracao"].str.strip() == "")
    return meta[com_texto & meta["janela"].isin(JANELAS_NO_CORPUS)].copy()


def ler_anteriores(raiz: Path) -> tuple[set[str], dict[str, str]]:
    """URLs sorteadas na V-N6 e na V-N6b: ficam fora da V-N6c (as regras foram desenhadas nelas). Devolve tambem o
    sha256 de cada amostra lida, para o manifesto."""
    urls, shas = set(), {}
    for rel in AMOSTRAS_ANTERIORES:
        p = raiz / rel
        if not p.exists():
            raise SystemExit(f"Amostra anterior nao encontrada: {rel}. Sem ela, a V-N6c nao fica independente. "
                             "Nada foi gravado.")
        lidas = {r["url"] for r in ler_csv(p)}
        if not lidas:
            raise SystemExit(f"Amostra anterior vazia: {rel}. Nada foi gravado.")
        urls |= lidas
        shas[rel] = sha256_arquivo(p)
    return urls, shas


def alocar(contagens: dict[str, int], n_total: int = N_PRINCIPAL) -> dict[str, int]:
    """1 por fonte com pagina; o resto por maiores restos (Hamilton), proporcional ao tamanho, sem passar do tamanho."""
    fontes = sorted(f for f, n in contagens.items() if n > 0)
    if not fontes:
        return {}
    if len(fontes) > n_total:
        raise SystemExit(f"{len(fontes)} fontes para {n_total} paginas: nao cabe 1 por fonte.")
    aloc = {f: 1 for f in fontes}
    resto = min(n_total, sum(contagens[f] for f in fontes)) - len(fontes)
    while resto > 0:
        livres = [f for f in fontes if aloc[f] < contagens[f]]
        tot = sum(contagens[f] for f in livres)
        quotas = {f: resto * contagens[f] / tot for f in livres}
        cheios = {f: min(int(math.floor(q)), contagens[f] - aloc[f]) for f, q in quotas.items()}
        dados = sum(cheios.values())
        for f, k in cheios.items():
            aloc[f] += k
        faltam = resto - dados
        ordem = sorted(livres, key=lambda f: (-(quotas[f] - math.floor(quotas[f])), f))
        for f in ordem:
            if faltam == 0:
                break
            if aloc[f] < contagens[f]:
                aloc[f] += 1
                faltam -= 1
        resto = faltam
        if resto > 0 and all(aloc[f] >= contagens[f] for f in fontes):
            break
    return aloc


def _rng_fonte(fonte: str) -> random.Random:
    return random.Random(int(sha256_bytes(f"{SEMENTE}:{fonte}".encode("utf-8"))[:16], 16))


def _int(v) -> int:
    try:
        return int(float(str(v).strip() or 0))
    except ValueError:
        return 0


def sortear(pop: pd.DataFrame, aloc: dict[str, int], pop_video: pd.DataFrame) -> list[dict]:
    """Principal: por fonte, com o gerador da fonte; extras de decisao: 5 das restantes das FONTES_EXTRA, com o mesmo
    gerador; video: N_VIDEO do subcorpus video, sorteio simples com a semente."""
    itens = []
    for fonte in sorted(aloc):
        urls = sorted(pop.loc[pop["fonte"] == fonte, "url"])
        rng = _rng_fonte(fonte)
        principal = rng.sample(urls, aloc[fonte])
        itens += [{"estrato": "principal", "fonte": fonte, "url": u} for u in principal]
        if fonte in FONTES_EXTRA:
            restantes = sorted(set(urls) - set(principal))
            itens += [{"estrato": "extra_decisao", "fonte": fonte, "url": u}
                      for u in rng.sample(restantes, min(N_EXTRA_DECISAO, len(restantes)))]
    vid = sorted(zip(pop_video["url"], pop_video["fonte"]))
    for u, f in random.Random(SEMENTE + 1).sample(vid, min(N_VIDEO, len(vid))):
        itens.append({"estrato": "video", "fonte": f, "url": u})
    random.Random(SEMENTE).shuffle(itens)
    for i, x in enumerate(itens, 1):
        x["item"] = f"{i:03d}"
    return itens


def montar_amostra(meta: pd.DataFrame, anteriores: set[str]) -> tuple[list[dict], list[dict]]:
    corpus = populacao(meta)
    livres = corpus[~corpus["url"].isin(anteriores)]
    pop = livres[livres["escopo"] == "principal"].copy()
    pop_video = livres[livres["escopo"] == "video"].copy()
    cont = Counter(pop["fonte"])
    aloc = alocar(dict(cont))
    itens = sortear(pop, aloc, pop_video)
    por_url = {r["url"]: r for r in livres.to_dict("records")}
    for x in itens:
        r = por_url[x["url"]]
        for k in CAMPOS_AMOSTRA:
            if k not in x:
                x[k] = r.get(k, "")
    tot = sum(cont.values())
    alocacao = []
    por_fonte_meta = Counter(meta["fonte"])
    fora = Counter(meta.loc[~meta["janela"].isin(JANELAS_NO_CORPUS), "fonte"])
    sem = Counter(meta.loc[meta["nao_html"].map(_flag) | (meta["erro_extracao"].str.strip() != ""), "fonte"])
    vid = Counter(corpus.loc[corpus["escopo"] == "video", "fonte"])
    exc = Counter(corpus.loc[corpus["url"].isin(anteriores), "fonte"])
    for f in sorted(set(por_fonte_meta) | set(cont)):
        alocacao.append({"fonte": f, "paginas_extraidas": por_fonte_meta.get(f, 0), "populacao": cont.get(f, 0),
                         "fora_janela": fora.get(f, 0), "sem_texto_ou_erro": sem.get(f, 0),
                         "escopo_video": vid.get(f, 0), "excluidas_anteriores": exc.get(f, 0),
                         "n_principal": aloc.get(f, 0),
                         "n_extra_decisao": sum(1 for x in itens if x["fonte"] == f and x["estrato"] == "extra_decisao"),
                         "n_video": sum(1 for x in itens if x["fonte"] == f and x["estrato"] == "video"),
                         "peso_principal": round(cont.get(f, 0) / tot, 6) if tot else ""})
    return itens, alocacao


# ----------------------------------------------------------------- pagina HTML

def _json_script(obj) -> str:
    return json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def original_html(col, raiz: Path, x: dict) -> tuple[str, str]:
    """HTML original do WARC, pronto para o quadro (sem scripts e com <base>), e o texto visivel dele."""
    try:
        cab, bloco = col.ler_registro_warc(raiz / x["warc_arquivo"], int(x["warc_posicao"]), int(x["warc_tamanho"]))
    except Exception as e:
        return "", f"[nao foi possivel ler o WARC: {type(e).__name__}]"
    cabs, _, payload = bloco.partition(b"\r\n\r\n")
    cabs_t = cabs.decode("utf-8", errors="replace")
    enc = col._cabecalho(cabs_t, "Content-Encoding").strip().lower()
    if enc in ("gzip", "x-gzip"):
        import gzip
        payload = gzip.decompress(payload)
    html_txt, _ = col.decodificar_html(payload, col._cabecalho(cabs_t, "Content-Type"))
    limpo = re.sub(r"(?is)<script\b.*?</script\s*>", "", html_txt)
    limpo = re.sub(r"(?is)<meta[^>]+http-equiv\s*=\s*[\"']?refresh[^>]*>", "", limpo)
    base = f'<base href="{htmllib.escape(x.get("url_final") or x["url"], quote=True)}" target="_blank">'
    if re.search(r"(?is)<head[^>]*>", limpo):
        limpo = re.sub(r"(?is)(<head[^>]*>)", lambda m: m.group(1) + base, limpo, count=1)
    else:
        limpo = base + limpo
    visivel = ""
    try:
        import lxml.html
        raiz_html = lxml.html.document_fromstring(re.sub(r"^\s*<\?xml[^>]*\?>", "", html_txt))
        for el in raiz_html.xpath("//script|//style|//noscript|//template|//svg"):
            el.drop_tree()
        linhas = [re.sub(r"[ \t\r\f\v]+", " ", s).strip() for s in raiz_html.text_content().split("\n")]
        visivel = "\n".join(s for s in linhas if s)
    except Exception as e:
        visivel = f"[texto visivel indisponivel: {type(e).__name__}]"
    return limpo, visivel


PAGINA = r"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<title>V-N6c: conferencia do texto das noticias (v4)</title>
<style>
 body{font-family:system-ui,Segoe UI,Arial,sans-serif;margin:0;background:#f4f4f4;color:#222}
 header{background:#fff;padding:10px 16px;border-bottom:1px solid #ccc;position:sticky;top:0;z-index:2}
 h1{font-size:17px;margin:0 0 4px} .pequeno{font-size:13px;color:#555}
 .barra{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:6px}
 button{font-size:14px;padding:5px 12px;cursor:pointer} .feito{color:#1a7f37;font-weight:600}
 main{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:10px;height:calc(100vh - 300px)}
 .col{background:#fff;border:1px solid #ccc;display:flex;flex-direction:column;min-height:0}
 .col h2{font-size:14px;margin:0;padding:6px 10px;background:#eee;border-bottom:1px solid #ccc}
 .rolar{overflow:auto;padding:10px;flex:1} pre{white-space:pre-wrap;font-family:Georgia,serif;font-size:15px;line-height:1.45;margin:0}
 iframe{border:0;width:100%;height:100%;flex:1;background:#fff}
 form{background:#fff;border-top:1px solid #ccc;padding:8px 16px;font-size:14px}
 fieldset{border:0;margin:0 28px 4px 0;padding:0;display:inline-block;vertical-align:top} legend{font-weight:600;padding:0}
 .obs{display:block;margin-right:0}
 label{margin-right:14px} textarea{width:100%;height:34px}
 #instr{display:none;background:#fffbe6;border:1px solid #e0c96b;padding:8px 12px;margin-top:6px;font-size:13px}
 #lembrete{background:#eef6ff;border:1px solid #9cc3e6;padding:5px 10px;margin-top:6px;font-size:13px;line-height:1.4}
 #avisovideo{display:none;background:#fdecea;border:1px solid #e3a59c;padding:4px 10px;margin-top:6px;font-size:13px}
</style></head><body>
<header>
 <h1>V-N6c: o texto extraído está completo e sem lixo?</h1>
 <div class="pequeno">Amostra __AMOSTRA_CURTA__ · __N__ páginas · respostas guardadas neste navegador · <a href="#" id="verinstr">instruções</a></div>
 <div id="instr">
  <b>Completo:</b> o texto extraído (à esquerda) traz todo o texto da notícia que está na página, do primeiro ao último parágrafo, sem cortes. Título, subtítulo, autor, data e legendas de foto podem faltar.<br>
  <b>Notícia com vídeo:</b> o vídeo não é texto. Se a página traz um vídeo e texto, marque "completo" quando todo o texto escrito da notícia estiver no extraído.<br>
  <b>Lixo:</b> há no texto extraído algo que não é o corpo da notícia: menu, rodapé, "leia também" e chamada para outra notícia, rótulo "Publicidade", anúncio de corretora ou de curso, convite para newsletter, canal ou redes sociais, comentários de leitores, trecho de outra notícia, tabela de cotações solta. Título, subtítulo, autor, data e legendas de foto não contam como lixo. Aviso legal depois de opinião ou análise ("este conteúdo não constitui recomendação de investimento") e cotações num resumo de mercado <b>não</b> são lixo.<br>
  <b>Página do subcorpus vídeo</b> (aviso vermelho): só a pergunta 4. Marque "sim" quando a página traz, em texto escrito (descrição, comentário sobre o vídeo), uma notícia que dá para entender sem assistir ao vídeo; "não" quando só há o vídeo, ou o texto não é notícia (aula, propaganda, chamada para o canal).<br>
  <b>Não é notícia:</b> a página original é uma lista, uma página de dados ou um erro.<br>
  <b>Título:</b> o título mostrado é o título da notícia.<br>
  À direita está a página original guardada na coleta, sem os scripts (algumas páginas aparecem sem estilo). Se o quadro estiver ruim, use "Ver o texto da página original" ou abra o endereço no site.
 </div>
 <div id="lembrete"><b>Lembrete.</b> <b>É lixo:</b> "leia também" e chamada para outra notícia; rótulo "Publicidade"; convite para newsletter, canal ou redes sociais; anúncio de corretora ou de curso. <b>Não é lixo:</b> aviso legal depois de opinião ou análise; cotações num resumo de mercado.</div>
 <div id="avisovideo"><b>Página do subcorpus vídeo:</b> responda só a pergunta 4 (a página tem notícia aproveitável em texto?).</div>
 <div class="barra">
  <button id="ant">◀ Anterior</button><b id="pos"></b><button id="prox">Próxima ▶</button>
  <span id="cont" class="pequeno"></span><span class="pequeno">(setas ← → do teclado também navegam)</span>
  <button id="baixar">Baixar respostas (CSV)</button>
  <span class="pequeno">Fonte: <b id="fonte"></b> · <a id="link" href="#" target="_blank" rel="noopener noreferrer">abrir no site</a> · publicação: <span id="data"></span></span>
 </div>
</header>
<main>
 <div class="col"><h2>Texto extraído</h2><div class="rolar"><pre id="titulo" style="font-weight:700;margin-bottom:10px"></pre><pre id="texto"></pre></div></div>
 <div class="col"><h2>Página original <button id="alternar" style="font-size:12px;padding:1px 8px">Ver o texto da página original</button></h2>
  <iframe id="quadro" sandbox="" referrerpolicy="no-referrer"></iframe>
  <div class="rolar" id="visivel" style="display:none"><pre id="visiveltxt"></pre></div></div>
</main>
<form id="form">
 <span id="fsnormal">
 <fieldset><legend>1. O texto extraído está completo?</legend>
  <label><input type="radio" name="completo" value="sim"> sim</label><label><input type="radio" name="completo" value="nao"> não</label><label><input type="radio" name="completo" value="nao_noticia"> a página não é uma notícia</label></fieldset>
 <fieldset><legend>2. O texto extraído tem lixo?</legend>
  <label><input type="radio" name="lixo" value="nao"> não</label><label><input type="radio" name="lixo" value="sim"> sim</label></fieldset>
 <fieldset><legend>3. O título está certo?</legend>
  <label><input type="radio" name="titulo_ok" value="sim"> sim</label><label><input type="radio" name="titulo_ok" value="nao"> não</label></fieldset>
 </span>
 <fieldset id="fsvideo" style="display:none"><legend>4. A página tem notícia aproveitável em texto?</legend>
  <label><input type="radio" name="noticia_video" value="sim"> sim</label><label><input type="radio" name="noticia_video" value="nao"> não</label></fieldset>
 <fieldset class="obs"><legend>Observação (opcional)</legend><textarea name="observacao"></textarea></fieldset>
</form>
__DADOS__
<script>
"use strict";
const AMOSTRA = "__AMOSTRA__";
const ITENS = JSON.parse(document.getElementById("indice").textContent);
const CHAVE = "cd07b_vn6c_" + AMOSTRA;
let resp = {};
try { resp = JSON.parse(localStorage.getItem(CHAVE) || "{}"); } catch (e) { resp = {}; }
let atual = 0;
function salvar() { try { localStorage.setItem(CHAVE, JSON.stringify(resp)); } catch (e) {} }
function dado(id) { return JSON.parse(document.getElementById(id).textContent); }
const NORMAL = ["completo", "lixo", "titulo_ok"], VIDEO = ["noticia_video"];
function campos(x) { return x.estrato === "video" ? VIDEO : NORMAL; }
function respondida(x) { const r = resp[x.item]; return !!r && campos(x).every(c => !!r[c]); }
function contar() {
  const n = ITENS.filter(respondida).length;
  const c = document.getElementById("cont");
  c.textContent = n + " de " + ITENS.length + " respondidas";
  c.className = n === ITENS.length ? "feito" : "pequeno";
}
function mostrar(i) {
  atual = Math.max(0, Math.min(ITENS.length - 1, i));
  const x = ITENS[atual], d = dado("d" + x.item);
  document.getElementById("pos").textContent = "Página " + (atual + 1) + " de " + ITENS.length + " (item " + x.item + ")";
  document.getElementById("fonte").textContent = x.fonte;
  const a = document.getElementById("link"); a.href = x.url; a.textContent = "abrir no site";
  document.getElementById("data").textContent = d.data || "sem data";
  document.getElementById("titulo").textContent = d.titulo || "[sem título]";
  document.getElementById("texto").textContent = d.texto || "[sem texto]";
  document.getElementById("quadro").srcdoc = d.original || "<p>Página original indisponível.</p>";
  document.getElementById("visiveltxt").textContent = d.visivel || "";
  const f = document.getElementById("form"), r = resp[x.item] || {}, video = x.estrato === "video";
  document.getElementById("fsnormal").style.display = video ? "none" : "inline";
  document.getElementById("fsvideo").style.display = video ? "inline-block" : "none";
  document.getElementById("avisovideo").style.display = video ? "block" : "none";
  for (const nome of NORMAL.concat(VIDEO)) {
    for (const el of f.querySelectorAll("input[name=" + nome + "]")) el.checked = (r[nome] === el.value);
  }
  f.observacao.value = r.observacao || "";
  contar();
}
document.getElementById("form").addEventListener("change", ev => {
  const x = ITENS[atual], f = document.getElementById("form");
  const r = resp[x.item] || {};
  for (const nome of campos(x)) {
    const el = f.querySelector("input[name=" + nome + "]:checked"); if (el) r[nome] = el.value;
  }
  r.observacao = f.observacao.value;
  resp[x.item] = r; salvar(); contar();
});
document.getElementById("form").observacao.addEventListener("input", () => {
  const x = ITENS[atual]; const r = resp[x.item] || {};
  r.observacao = document.getElementById("form").observacao.value; resp[x.item] = r; salvar();
});
document.getElementById("ant").onclick = () => mostrar(atual - 1);
document.getElementById("prox").onclick = () => mostrar(atual + 1);
document.getElementById("verinstr").onclick = ev => { ev.preventDefault(); const s = document.getElementById("instr"); s.style.display = s.style.display === "block" ? "none" : "block"; };
document.getElementById("alternar").onclick = () => {
  const q = document.getElementById("quadro"), v = document.getElementById("visivel"), b = document.getElementById("alternar");
  const ver = v.style.display === "none";
  v.style.display = ver ? "block" : "none"; q.style.display = ver ? "none" : "block";
  b.textContent = ver ? "Ver a página original" : "Ver o texto da página original";
};
function q(s) { return '"' + String(s == null ? "" : s).replace(/"/g, '""') + '"'; }
document.getElementById("baixar").onclick = () => {
  const linhas = [["item","url","fonte","estrato","completo","lixo","titulo_ok","noticia_video","observacao","amostra_sha256"].map(q).join(",")];
  for (const x of ITENS) {
    const r = resp[x.item] || {}, video = x.estrato === "video";
    linhas.push([x.item, x.url, x.fonte, x.estrato, video ? "" : (r.completo || ""), video ? "" : (r.lixo || ""),
                 video ? "" : (r.titulo_ok || ""), video ? (r.noticia_video || "") : "", r.observacao || "", AMOSTRA].map(q).join(","));
  }
  const blob = new Blob(["\ufeff" + linhas.join("\r\n") + "\r\n"], {type: "text/csv;charset=utf-8"});
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "cd07b_vn6c_rotulos.csv";
  document.body.appendChild(a); a.click(); a.remove();
};
document.addEventListener("keydown", ev => {
  if (ev.target && ev.target.tagName === "TEXTAREA") return;
  if (ev.key !== "ArrowRight" && ev.key !== "ArrowLeft") return;
  ev.preventDefault();   // sem isso, a seta tambem trocaria a opcao marcada no grupo em foco
  if (document.activeElement) document.activeElement.blur();
  mostrar(atual + (ev.key === "ArrowRight" ? 1 : -1));
});
mostrar(0);
</script></body></html>
"""


def montar_pagina(itens: list[dict], textos: dict[str, dict], originais: dict[str, tuple[str, str]], amostra_sha: str) -> str:
    indice = [{"item": x["item"], "url": x["url"], "fonte": x["fonte"], "estrato": x["estrato"]} for x in itens]
    blocos = [f'<script type="application/json" id="indice">{_json_script(indice)}</script>']
    for x in itens:
        t = textos.get(x["url"], {})
        orig, vis = originais.get(x["url"], ("", ""))
        d = {"titulo": t.get("titulo", ""), "texto": t.get("texto", ""), "original": orig, "visivel": vis,
             "data": (x.get("data_publicacao_utc") or "")[:16].replace("T", " ")}
        blocos.append(f'<script type="application/json" id="d{x["item"]}">{_json_script(d)}</script>')
    return (PAGINA.replace("__DADOS__", "\n".join(blocos)).replace("__AMOSTRA_CURTA__", amostra_sha[:12])
            .replace("__AMOSTRA__", amostra_sha).replace("__N__", str(len(itens))))


# ----------------------------------------------------------------- sortear

def executar_sortear(a: argparse.Namespace) -> int:
    raiz = Path(a.root).resolve()
    col, sha_col = carregar_coletor(raiz / a.coletor, None if a._sem_sha else SHA_COLETOR)
    pasta = raiz / a.textos
    meta, man_textos, sha_man_textos = ler_textos(pasta)
    anteriores, shas_anteriores = ler_anteriores(raiz)
    itens, alocacao = montar_amostra(meta, anteriores)
    principal = [x for x in itens if x["estrato"] == "principal"]
    ext_d = [x for x in itens if x["estrato"] == "extra_decisao"]
    vid = [x for x in itens if x["estrato"] == "video"]
    pop_n = sum(int(r["populacao"]) for r in alocacao)
    pop_v = sum(int(r["escopo_video"]) for r in alocacao)
    exc_n = sum(int(r["excluidas_anteriores"]) for r in alocacao)
    print(f"{'PREVIA ' if not a.write else ''}{VERSAO} {REVISAO} (sortear){': nada foi gravado' if not a.write else ''}")
    print(f"textos v4: {len(meta)} paginas; populacao da V-N6c (HTML, sem erro, janela dentro ou sem data, escopo "
          f"principal, fora das amostras anteriores): {pop_n}; paginas de video no corpus: {pop_v}; "
          f"paginas do corpus excluidas por estarem na V-N6 ou na V-N6b: {exc_n}")
    print(f"amostra: {len(principal)} na principal; {len(ext_d)} extras de decisao "
          f"({', '.join(sorted({x['fonte'] for x in ext_d})) or 'nenhuma'}); {len(vid)} do subcorpus video; total {len(itens)}")
    for r in alocacao:
        print(f"  {r['fonte']}: populacao principal {r['populacao']}; principal {r['n_principal']}; "
              f"extra {r['n_extra_decisao']}; video {r['n_video']} (de {r['escopo_video']}); "
              f"fora por estar em amostra anterior {r['excluidas_anteriores']}")
    if not a.write:
        print("\nPara gravar a amostra e a pagina: python scripts/cd07b_vn6.py sortear --write")
        return 0
    amostra_b = csv_bytes(itens, CAMPOS_AMOSTRA)
    amostra_sha = sha256_bytes(amostra_b)
    urls = {x["url"] for x in itens}
    df = pd.read_parquet(pasta / "cd07b_textos.parquet", columns=["url", "titulo", "texto"])
    textos = {r["url"]: r for r in df[df["url"].isin(urls)].to_dict("records")}
    if set(textos) != urls:
        raise SystemExit("Paginas da amostra sem texto no parquet. Nada foi gravado.")
    originais = {x["url"]: original_html(col, raiz, x) for x in itens}
    pagina = montar_pagina(itens, textos, originais, amostra_sha)
    arquivos = {"cd07b_vn6_amostra.csv": amostra_b, "cd07b_vn6_alocacao.csv": csv_bytes(alocacao, CAMPOS_ALOCACAO),
                "cd07b_vn6_pagina.html": pagina.encode("utf-8")}
    manifesto = {"versao": VERSAO, "revisao_script": REVISAO, "etapa": "sortear", "criado_em_utc": agora_utc(),
                 "script_sha256": sha256_arquivo(Path(__file__).resolve()), "coletor_sha256": sha_col,
                 "textos_manifesto_sha256": sha_man_textos, "textos_pasta": a.textos,
                 "amostra_sha256": amostra_sha, "semente": SEMENTE, "n_principal": len(principal),
                 "n_extra_decisao": len(ext_d), "fontes_extra": list(FONTES_EXTRA), "n_video": len(vid),
                 "populacao_principal": pop_n, "populacao_video": pop_v, "excluidas_anteriores": exc_n,
                 "amostras_anteriores_sha256": shas_anteriores, "janelas_no_corpus": list(JANELAS_NO_CORPUS),
                 "criterio": {"ok": "completo == sim e lixo == nao", "proporcao_minima": LIMIAR_P,
                              "wilson_inferior_minimo": LIMIAR_WILSON, "so_estrato": "principal",
                              "extra_decisao": f"mais de {MAX_FALHAS_REGRA} nao ok nas 5 extras da fonte: volta como decisao",
                              "video": f"descritivo; proporcao com noticia > {LIMIAR_VIDEO}: a L2c volta como decisao"},
                 "texto_so_no_wsl": "cd07b_vn6_pagina.html (D2); os outros arquivos nao tem texto"}
    pub = publicar(raiz, a.saida or AMOSTRA_PADRAO, arquivos, manifesto, "cd07b_vn6_amostra_manifesto.json")
    print(f"\namostra sha256: {amostra_sha}")
    print(f"Publicado em {pub.relative_to(raiz)}")
    print(f"Pagina: {(pub / 'cd07b_vn6_pagina.html').relative_to(raiz)}")
    return 0


# ----------------------------------------------------------------- avaliar

def avaliar(itens: list[dict], rotulos: list[dict], amostra_sha: str) -> dict:
    por_item = {x["item"]: x for x in itens}
    erros = []
    vistos = set()
    linhas = []
    for r in rotulos:
        it = r.get("item", "")
        if it not in por_item:
            erros.append(f"item {it!r} nao pertence a amostra")
            continue
        if it in vistos:
            erros.append(f"item {it} repetido")
            continue
        vistos.add(it)
        x = por_item[it]
        if r.get("url") != x["url"]:
            erros.append(f"item {it}: url diferente da amostra")
        if r.get("amostra_sha256") != amostra_sha:
            erros.append(f"item {it}: respostas de outra amostra")
        video = x["estrato"] == "video"
        exigidos = RESPOSTAS_VIDEO if video else RESPOSTAS
        for campo, validos in exigidos.items():
            if r.get(campo, "") not in validos:
                erros.append(f"item {it}: {campo} sem resposta valida ({r.get(campo, '')!r})")
        if video:
            linhas.append({**x, "completo": "", "lixo": "", "titulo_ok": "", "noticia_video": r.get("noticia_video", ""),
                           "observacao": r.get("observacao", ""), "ok": ""})
        else:
            linhas.append({**x, "completo": r.get("completo", ""), "lixo": r.get("lixo", ""),
                           "titulo_ok": r.get("titulo_ok", ""), "noticia_video": "", "observacao": r.get("observacao", ""),
                           "ok": int(r.get("completo") == "sim" and r.get("lixo") == "nao")})
    faltam = sorted(set(por_item) - vistos)
    if faltam:
        erros.append(f"{len(faltam)} itens sem resposta: {', '.join(faltam[:10])}{'...' if len(faltam) > 10 else ''}")
    if erros:
        return {"erros": erros}
    linhas.sort(key=lambda r: r["item"])
    princ = [r for r in linhas if r["estrato"] == "principal"]
    n, k = len(princ), sum(r["ok"] for r in princ)
    li, ls = wilson(k, n)
    p = k / n if n else 0.0
    por_fonte = []
    for estrato in ("principal", "extra_decisao"):
        for f in sorted({r["fonte"] for r in linhas if r["estrato"] == estrato}):
            rs = [r for r in linhas if r["estrato"] == estrato and r["fonte"] == f]
            ok = sum(r["ok"] for r in rs)
            decisao = int(len(rs) - ok > MAX_FALHAS_REGRA) if estrato == "extra_decisao" else ""
            por_fonte.append({"fonte": f, "estrato": estrato, "n": len(rs), "ok": ok,
                              "incompleto": sum(r["completo"] == "nao" for r in rs),
                              "com_lixo": sum(r["lixo"] == "sim" for r in rs),
                              "nao_noticia": sum(r["completo"] == "nao_noticia" for r in rs),
                              "titulo_errado": sum(r["titulo_ok"] == "nao" for r in rs),
                              "proporcao_ok": round(ok / len(rs), 4), "com_noticia_video": "",
                              "volta_como_decisao": decisao})
    vid = [r for r in linhas if r["estrato"] == "video"]
    for f in sorted({r["fonte"] for r in vid}):
        rs = [r for r in vid if r["fonte"] == f]
        por_fonte.append({"fonte": f, "estrato": "video", "n": len(rs), "ok": "", "incompleto": "", "com_lixo": "",
                          "nao_noticia": "", "titulo_errado": "", "proporcao_ok": "",
                          "com_noticia_video": sum(r["noticia_video"] == "sim" for r in rs), "volta_como_decisao": ""})
    nv, kv = len(vid), sum(r["noticia_video"] == "sim" for r in vid)
    pv = kv / nv if nv else 0.0
    video = {"n": nv, "k": kv, "p": pv, "wilson": wilson(kv, nv) if nv else (0.0, 0.0),
             "l2c_volta": int(nv > 0 and pv > LIMIAR_VIDEO)}
    return {"erros": [], "linhas": linhas, "n": n, "k": k, "p": p, "wilson": (li, ls),
            "aprovada": int(n > 0 and p >= LIMIAR_P and li >= LIMIAR_WILSON), "por_fonte": por_fonte, "video": video,
            "decisoes": [f"{r['fonte']} ({r['estrato']}: {r['ok']} de {r['n']} ok)" for r in por_fonte
                         if r["volta_como_decisao"] == 1],
            "motivos": {"incompleto": sum(r["completo"] == "nao" for r in princ),
                        "com_lixo": sum(r["lixo"] == "sim" for r in princ),
                        "nao_noticia": sum(r["completo"] == "nao_noticia" for r in princ),
                        "titulo_errado": sum(r["titulo_ok"] == "nao" for r in princ)}}


def estimativa_ponderada(linhas: list[dict], alocacao: list[dict]) -> float | None:
    pesos = {r["fonte"]: float(r["peso_principal"] or 0) for r in alocacao}
    princ = [r for r in linhas if r["estrato"] == "principal"]
    tot = 0.0
    for f in {r["fonte"] for r in princ}:
        rs = [r for r in princ if r["fonte"] == f]
        tot += pesos.get(f, 0.0) * sum(r["ok"] for r in rs) / len(rs)
    return round(tot, 4) if princ else None


def texto_resumo(res: dict, pond: float | None) -> str:
    li, ls = res["wilson"]
    v = res["video"]
    out = [f"{VERSAO} {REVISAO} - V-N6c - {agora_utc()}", "",
           f"amostra principal: {res['k']} de {res['n']} paginas completas e sem lixo ({res['p']:.4f}); "
           f"Wilson 95%: {li:.4f} a {ls:.4f}",
           f"criterio (fixado antes): proporcao >= {LIMIAR_P} e Wilson inferior >= {LIMIAR_WILSON}",
           f"V-N6c: {'APROVADA' if res['aprovada'] else 'REPROVADA'}",
           f"extras que voltam como decisao (mais de {MAX_FALHAS_REGRA} nao ok em 5): {'; '.join(res['decisoes']) or 'nenhum'}",
           f"subcorpus video (descritivo): {v['k']} de {v['n']} paginas com noticia aproveitavel ({v['p']:.4f}); "
           f"Wilson 95%: {v['wilson'][0]:.4f} a {v['wilson'][1]:.4f}",
           f"regra fixada antes: mais de {LIMIAR_VIDEO:.0%} com noticia -> a L2c volta como decisao: "
           f"{'SIM, a L2c volta como decisao' if v['l2c_volta'] else 'nao'}",
           f"estimativa ponderada pelo volume das fontes (descritiva): {pond}",
           f"motivos na principal: {res['motivos']}", "", "Por fonte:"]
    for r in res["por_fonte"]:
        if r["estrato"] == "video":
            out.append(f"  [video] {r['fonte']}: {r['com_noticia_video']} de {r['n']} com noticia")
        else:
            out.append(f"  [{r['estrato']}] {r['fonte']}: {r['ok']} de {r['n']} ok; incompleto {r['incompleto']}; "
                       f"lixo {r['com_lixo']}; nao e noticia {r['nao_noticia']}; titulo errado {r['titulo_errado']}")
    return "\n".join(out) + "\n"


def executar_avaliar(a: argparse.Namespace) -> int:
    raiz = Path(a.root).resolve()
    pasta = raiz / a.amostra
    man_p = pasta / "cd07b_vn6_amostra_manifesto.json"
    if not man_p.exists():
        raise SystemExit(f"Amostra ausente: {pasta}. Rode antes o sortear --write.")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    for nome in ("cd07b_vn6_amostra.csv", "cd07b_vn6_alocacao.csv"):
        if sha256_arquivo(pasta / nome) != man["outputs_sha256"].get(nome):
            raise SystemExit(f"{nome} diferente do manifesto da amostra. Nada foi gravado.")
    if sha256_arquivo(pasta / "cd07b_vn6_amostra.csv") != man["amostra_sha256"]:
        raise SystemExit("A amostra nao confere com o sha256 registrado. Nada foi gravado.")
    itens = ler_csv(pasta / "cd07b_vn6_amostra.csv")
    alocacao = ler_csv(pasta / "cd07b_vn6_alocacao.csv")
    rot_p = Path(a.rotulos)
    if not rot_p.exists():
        raise SystemExit(f"CSV de respostas nao encontrado: {rot_p}")
    rotulos = ler_csv(rot_p)
    res = avaliar(itens, rotulos, man["amostra_sha256"])
    if res["erros"]:
        print("As respostas nao podem ser avaliadas. Nada foi gravado.")
        for e in res["erros"][:30]:
            print("  - " + e)
        return 2
    pond = estimativa_ponderada(res["linhas"], alocacao)
    texto = texto_resumo(res, pond)
    print(("PREVIA (nada foi gravado)\n" if not a.write else "") + texto)
    if not a.write:
        print("Para gravar: python scripts/cd07b_vn6.py avaliar --rotulos <csv> --write")
        return 0
    li, ls = res["wilson"]
    v = res["video"]
    vn6 = [{"validacao": "V-N6c", "estrato": "principal", "n": res["n"], "n_ok": res["k"], "proporcao": round(res["p"], 4),
            "wilson_inferior": round(li, 4), "wilson_superior": round(ls, 4), "limiar_proporcao": LIMIAR_P,
            "limiar_wilson": LIMIAR_WILSON, "aprovada": res["aprovada"], "estimativa_ponderada": pond,
            "l2c_volta_como_decisao": ""},
           {"validacao": "V-N6c", "estrato": "video (n_ok = com noticia)", "n": v["n"], "n_ok": v["k"],
            "proporcao": round(v["p"], 4), "wilson_inferior": round(v["wilson"][0], 4),
            "wilson_superior": round(v["wilson"][1], 4), "limiar_proporcao": LIMIAR_VIDEO, "limiar_wilson": "",
            "aprovada": "", "estimativa_ponderada": "", "l2c_volta_como_decisao": v["l2c_volta"]}]
    obs = [{"item": r["item"], "fonte": r["fonte"], "url": r["url"], "observacao": r["observacao"]}
           for r in res["linhas"] if r["observacao"].strip()]
    arquivos = {"cd07b_vn6_resultado.csv": csv_bytes(res["linhas"], CAMPOS_RESULTADO),
                "cd07b_vn6_por_fonte.csv": csv_bytes(res["por_fonte"], CAMPOS_POR_FONTE),
                "cd07b_vn6.csv": csv_bytes(vn6, list(vn6[0])),
                "cd07b_vn6_observacoes.csv": csv_bytes(obs, ["item", "fonte", "url", "observacao"]),
                "cd07b_vn6_resumo.txt": texto.encode("utf-8")}
    manifesto = {"versao": VERSAO, "revisao_script": REVISAO, "etapa": "avaliar", "criado_em_utc": agora_utc(),
                 "script_sha256": sha256_arquivo(Path(__file__).resolve()), "amostra_manifesto_sha256": sha256_arquivo(man_p),
                 "amostra_sha256": man["amostra_sha256"], "rotulos_sha256": sha256_arquivo(rot_p),
                 "rotulos_arquivo": rot_p.name, "aprovada": res["aprovada"],
                 "video_com_noticia": f"{v['k']} de {v['n']}", "l2c_volta_como_decisao": v["l2c_volta"],
                 "extras_decisao": res["decisoes"],
                 "observacoes_so_no_wsl": "cd07b_vn6_observacoes.csv (pode citar trechos das noticias)"}
    pub = publicar(raiz, a.saida or AVALIACAO_PADRAO, arquivos, manifesto, "cd07b_vn6_manifesto.json")
    print(f"Publicado em {pub.relative_to(raiz)}")
    return 0


# ----------------------------------------------------------------- self-test

def _registro_warc(url: str, corpo: bytes, ctype: str = "text/html; charset=utf-8", gz: bool = False) -> bytes:
    import gzip
    payload = gzip.compress(corpo) if gz else corpo
    http = (f"HTTP/1.1 200 OK\r\nContent-Type: {ctype}\r\n" + ("Content-Encoding: gzip\r\n" if gz else "")
            + "\r\n").encode("utf-8") + payload
    cab = (f"WARC/1.1\r\nWARC-Type: response\r\nWARC-Target-URI: {url}\r\nContent-Type: application/http; msgtype=response\r\n"
           f"Content-Length: {len(http)}\r\n\r\n").encode("utf-8")
    return gzip.compress(cab + http + b"\r\n\r\n")


def _self_test(raiz_real: Path, coletor_rel: str) -> None:
    import contextlib
    checks = 0

    def checa(cond: bool, msg: str) -> None:
        nonlocal checks
        if not cond:
            raise AssertionError(msg)
        checks += 1

    # 1) Wilson e criterio: 55 de 60 aprova, 54 de 60 reprova
    li55, _ = wilson(55, 60)
    li54, _ = wilson(54, 60)
    checa(li55 >= 0.80 > li54 and abs(li55 - 0.8189) < 0.001, f"Wilson 55/60 {li55}, 54/60 {li54}")
    # 2) alocacao
    al = alocar({"a": 1000, "b": 10, "c": 1, "d": 0})
    checa(sum(al.values()) == 60 and al["c"] == 1 and "d" not in al and al["b"] >= 1, f"alocacao {al}")
    al2 = alocar({f"f{i:02d}": n for i, n in enumerate([11148, 6393, 3858, 3304, 2882, 2731, 1896, 1484, 1476, 1098, 967,
                                                        815, 648, 559, 453, 431, 411, 305, 252, 236, 202, 191, 184, 166,
                                                        125, 100])})
    checa(sum(al2.values()) == 60 and min(al2.values()) == 1 and al2["f00"] == max(al2.values()), f"alocacao real {al2}")
    checa(al2 == alocar({f"f{i:02d}": n for i, n in enumerate([11148, 6393, 3858, 3304, 2882, 2731, 1896, 1484, 1476, 1098,
                                                              967, 815, 648, 559, 453, 431, 411, 305, 252, 236, 202, 191,
                                                              184, 166, 125, 100])}), "alocacao deterministica")
    al3 = alocar({"a": 2, "b": 2})
    checa(al3 == {"a": 2, "b": 2}, f"alocacao limitada ao tamanho {al3}")

    with tempfile.TemporaryDirectory() as td:
        raiz = Path(td) / "proj"
        (raiz / "scripts").mkdir(parents=True)
        shutil.copy2(raiz_real / coletor_rel, raiz / "scripts" / "cd07b_coletar_portais.py")
        textos = raiz / TEXTOS_PADRAO
        textos.mkdir(parents=True)
        warc_rel = "data/text_corpus/raw/portais/x/20261129/cd07b_fase2_t.warc.gz"
        (raiz / warc_rel).parent.mkdir(parents=True)
        meta, txt = [], []
        fontes = {"alfa": 70, "beta": 20, "gama": 3, "capitalizo": 40, "daytradebrasil": 25, "infomoney": 12,
                  "investidor10": 4}
        n_video = {"capitalizo": 20, "daytradebrasil": 15}
        with (raiz / warc_rel).open("wb") as w:
            for f, n in fontes.items():
                for i in range(n):
                    url = f"https://{f}.com.br/noticia-{i}/"
                    corpo_texto = f"Paragrafo da noticia {i} de {f}. " * 5
                    if f == "alfa" and i == 0:
                        corpo_texto += "</script><script>alert(1)</script> & <!-- fim"
                    html = (f"<html><head><title>T{i}</title><script>var x=1;</script>"
                            f"<meta http-equiv='refresh' content='0;url=https://x'></head><body><nav>menu</nav>"
                            f"<p>{htmllib.escape(corpo_texto)}</p><footer>rodape</footer></body></html>").encode("utf-8")
                    pos = w.tell()
                    reg = _registro_warc(url, html, gz=(i % 2 == 0))
                    w.write(reg)
                    janela = "dentro"
                    if f == "alfa" and i in (1, 2):
                        janela = "depois"
                    if f == "beta" and i == 3:
                        janela = "sem_data"
                    nao_html = "1" if (f == "alfa" and i == 5) else "0"
                    erro = "lxml:XMLSyntaxError" if (f == "alfa" and i == 6) else ""
                    video = i < n_video.get(f, 0)
                    meta.append({"url": url, "url_final": url, "fonte": f, "janela": janela, "nao_html": nao_html,
                                 "erro_extracao": erro, "data_publicacao_utc": "2024-01-02T10:00:00+00:00",
                                 "data_publicacao_origem": "api_wp", "n_chars": str(len(corpo_texto)),
                                 "marcada": "0", "regra_aplicada": "0", "molde_chars_removidos": "0",
                                 "com_video": "1" if video else "0", "l1_chars_removidos": "0", "l1_trava": "0",
                                 "escopo": "video" if video else "principal",
                                 "sha256_normalizado": sha256_bytes(url.encode()),
                                 "warc_arquivo": warc_rel, "warc_posicao": str(pos), "warc_tamanho": str(len(reg))})
                    txt.append({"url": url, "titulo": f"T{i}", "texto": corpo_texto})
        campos_meta = list(meta[0])
        (textos / "cd07b_textos_meta.csv").write_bytes(csv_bytes(meta, campos_meta))
        pd.DataFrame(txt).to_parquet(textos / "cd07b_textos.parquet", index=False)
        man_t = {"versao": VERSAO_TEXTOS, "revisao_script": "1.0.2", "ve2_aprovada": 1, "ve2d_aprovada": 1,
                 "regras_site": {"beta": {"conteudo": "div.x", "remover": []}},
                 "outputs_sha256": {p.name: sha256_arquivo(p) for p in textos.iterdir()}}
        (textos / "cd07b_textos_manifesto.json").write_bytes(json_bytes(man_t))
        # amostras anteriores (V-N6 e V-N6b): paginas que nao podem voltar
        ant1 = [f"https://alfa.com.br/noticia-{i}/" for i in range(10, 15)] + ["https://capitalizo.com.br/noticia-0/"]
        ant2 = [f"https://beta.com.br/noticia-{i}/" for i in range(0, 5)] + ["https://infomoney.com.br/noticia-0/"]
        for rel, urls in zip(AMOSTRAS_ANTERIORES, (ant1, ant2)):
            (raiz / rel).parent.mkdir(parents=True, exist_ok=True)
            (raiz / rel).write_bytes(csv_bytes([{"item": f"{k:03d}", "url": u} for k, u in enumerate(urls, 1)],
                                               ["item", "url"]))
        anteriores = set(ant1) | set(ant2)

        def ns(**kw):
            base = dict(root=str(raiz), coletor=COLETOR_PADRAO, textos=TEXTOS_PADRAO, saida=None, write=False,
                        amostra=AMOSTRA_PADRAO, rotulos="", _sem_sha=True)
            base.update(kw)
            return argparse.Namespace(**base)

        def roda(f, **kw) -> tuple[int, str]:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                try:
                    rc = f(ns(**kw))
                except SystemExit as e:
                    print(str(e))
                    rc = 99
            return rc, buf.getvalue()

        # 3) previa nao grava; populacao = principal, no corpus, fora das amostras anteriores
        rc, out = roda(executar_sortear)
        checa(rc == 0 and "PREVIA" in out and not (raiz / AMOSTRA_PADRAO).exists(), "previa do sortear gravou ou falhou")
        checa("fora das amostras anteriores): 124;" in out and "paginas de video no corpus: 35" in out
              and "excluidas por estarem na V-N6 ou na V-N6b: 12" in out, "populacao: " + out[:600])
        rc, out = roda(executar_sortear, _sem_sha=False)
        checa(rc == 0, "o coletor 1.2.0 (sha256 conferido) foi recusado: " + out[:200])
        # 3b) sem uma das amostras anteriores: recusa
        guarda = (raiz / AMOSTRAS_ANTERIORES[1]).read_bytes()
        (raiz / AMOSTRAS_ANTERIORES[1]).unlink()
        rc, out = roda(executar_sortear)
        checa(rc == 99 and "Amostra anterior nao encontrada" in out, "sorteou sem a amostra da V-N6b")
        (raiz / AMOSTRAS_ANTERIORES[1]).write_bytes(guarda)
        # 4) gravar
        rc, out = roda(executar_sortear, write=True)
        am = raiz / AMOSTRA_PADRAO
        checa(rc == 0 and (am / "cd07b_vn6_pagina.html").exists(), "sortear --write falhou: " + out[-400:])
        itens = ler_csv(am / "cd07b_vn6_amostra.csv")
        princ = [x for x in itens if x["estrato"] == "principal"]
        ext = [x for x in itens if x["estrato"] == "extra_decisao"]
        vid = [x for x in itens if x["estrato"] == "video"]
        checa(len(princ) == 60 and Counter(x["fonte"] for x in princ)["gama"] >= 1, "60 na principal, 1+ por fonte")
        checa(all(x["escopo"] == "principal" for x in princ + ext) and all(x["escopo"] == "video" for x in vid),
              "escopo dos estratos")
        cont_p = Counter(x["fonte"] for x in princ)
        pop_p = {"capitalizo": 20, "daytradebrasil": 10, "infomoney": 11, "investidor10": 4}
        cont_e = Counter(x["fonte"] for x in ext)
        checa(set(cont_e) <= set(FONTES_EXTRA) and all(cont_e[f] == min(5, pop_p[f] - cont_p[f]) for f in pop_p),
              f"extras de decisao: 5 de cada fonte (ou o que sobra) {dict(cont_e)} {dict(cont_p)}")
        checa(len(vid) == 30 and {x["fonte"] for x in vid} <= {"capitalizo", "daytradebrasil"}, "30 do subcorpus video")
        checa(len({x["url"] for x in itens}) == len(itens), "pagina repetida entre estratos")
        checa(not (anteriores & {x["url"] for x in itens}), "pagina de amostra anterior foi sorteada de novo")
        excl = {"https://alfa.com.br/noticia-1/", "https://alfa.com.br/noticia-2/", "https://alfa.com.br/noticia-5/",
                "https://alfa.com.br/noticia-6/"}
        checa(not (excl & {x["url"] for x in itens}), "paginas fora da janela, nao HTML ou com erro foram sorteadas")
        n_it = len(itens)
        checa(n_it == 60 + len(ext) + 30 and [x["item"] for x in itens] == [f"{i:03d}" for i in range(1, n_it + 1)],
              "itens numerados")
        fontes_ordem = [x["estrato"] for x in itens]
        checa(fontes_ordem != sorted(fontes_ordem), "ordem sorteada, nao agrupada por estrato")
        al = {r["fonte"]: r for r in ler_csv(am / "cd07b_vn6_alocacao.csv")}
        checa(al["capitalizo"]["escopo_video"] == "20" and al["alfa"]["excluidas_anteriores"] == "5"
              and al["capitalizo"]["populacao"] == "20" and al["alfa"]["populacao"] == "61"
              and sum(int(r["n_video"]) for r in al.values()) == 30, "tabela de alocacao")
        b_am = (am / "cd07b_vn6_amostra.csv").read_bytes()
        checa(b"Paragrafo da noticia" not in b_am and b"Paragrafo" not in (am / "cd07b_vn6_alocacao.csv").read_bytes(),
              "texto vazou para a amostra (D2)")
        man = json.loads((am / "cd07b_vn6_amostra_manifesto.json").read_text(encoding="utf-8"))
        checa(man["amostra_sha256"] == sha256_bytes(b_am) and man["n_principal"] == 60 and man["n_video"] == 30
              and man["semente"] == SEMENTE and set(man["amostras_anteriores_sha256"]) == set(AMOSTRAS_ANTERIORES),
              "manifesto da amostra")
        pag = (am / "cd07b_vn6_pagina.html").read_text(encoding="utf-8")
        checa(pag.count('type="application/json" id="d') == n_it and man["amostra_sha256"] in pag, "pagina com todos os itens")
        checa('id="lembrete"' in pag and "aviso legal depois de opinião ou análise" in pag
              and "cotações num resumo de mercado" in pag and "rótulo \"Publicidade\"" in pag,
              "lembrete com exemplos na pagina (L3a)")
        checa('name="noticia_video"' in pag and "cd07b_vn6c_rotulos.csv" in pag and '"cd07b_vn6c_"' in pag
              and "V-N6b" not in pag, "pergunta de video, nomes novos")
        esc = _json_script({"t": "</script><!-- & >"})
        checa("<" not in esc and ">" not in esc and json.loads(esc)["t"] == "</script><!-- & >", "escape do JSON")
        checa("</script><script>alert" not in pag, "texto sem escape na pagina")
        blocos = re.findall(r'<script type="application/json" id="(d\d+)">(.*?)</script>', pag, re.S)
        dados = {k: json.loads(v) for k, v in blocos}
        indice = json.loads(re.search(r'<script type="application/json" id="indice">(.*?)</script>', pag, re.S).group(1))
        checa(Counter(x["estrato"] for x in indice)["video"] == 30, "estrato no indice da pagina")
        um = dados["d001"]
        checa("<script" not in um["original"].lower() and "<base href=" in um["original"]
              and "refresh" not in um["original"].lower(), "original sem scripts, sem refresh e com base")
        checa("menu" in um["visivel"] and "Paragrafo da noticia" in um["visivel"] and "var x" not in um["visivel"],
              "texto visivel do original")
        checa(all(d["texto"].startswith("Paragrafo") for d in dados.values()), "texto extraido na pagina")
        js = re.findall(r"<script>(.*?)</script>", pag, re.S)
        checa(len(js) == 1 and '"use strict"' in js[0], "um script na pagina")
        node = shutil.which("node")
        if node:
            pjs = Path(td) / "pagina.js"
            pjs.write_text(js[0], encoding="utf-8")
            r = subprocess.run([node, "--check", str(pjs)], capture_output=True, text=True)
            checa(r.returncode == 0, "node --check reprovou o script da pagina: " + r.stderr[-400:])
            nota_node = "node --check feito"
        else:
            nota_node = "node ausente: node --check feito nos testes da entrega"
        # 5) deterministico
        rc, out2 = roda(executar_sortear, write=True, saida=AMOSTRA_PADRAO + "_b")
        checa(rc == 0 and (raiz / (AMOSTRA_PADRAO + "_b") / "cd07b_vn6_amostra.csv").read_bytes() == b_am,
              "sorteio nao deterministico")
        # 6) sem sobrescrita
        rc, out = roda(executar_sortear, write=True)
        checa(rc == 99 and "sem sobrescrita" in out, "sobrescreveu a amostra")
        # 7) avaliar
        sha = man["amostra_sha256"]

        def rotulos(n_ruins: int, extra_ruins: dict | None = None, video_sim: int = 0, **mod) -> Path:
            linhas = []
            ruins = 0
            er = dict(extra_ruins or {})
            vs = video_sim
            for x in itens:
                r = {"item": x["item"], "url": x["url"], "fonte": x["fonte"], "estrato": x["estrato"], "completo": "sim",
                     "lixo": "nao", "titulo_ok": "sim", "noticia_video": "", "observacao": "", "amostra_sha256": sha}
                if x["estrato"] == "video":
                    r.update(completo="", lixo="", titulo_ok="", noticia_video="sim" if vs > 0 else "nao")
                    vs -= 1
                if x["estrato"] == "principal" and ruins < n_ruins:
                    campo, valor = [("completo", "nao"), ("lixo", "sim"), ("completo", "nao_noticia")][ruins % 3]
                    r[campo] = valor
                    r["observacao"] = "corta no meio"
                    ruins += 1
                if x["estrato"] == "extra_decisao" and er.get(x["fonte"], 0) > 0:
                    r["lixo"] = "sim"
                    er[x["fonte"]] -= 1
                linhas.append(r)
            for k in mod:
                if k == "sem_ultimo":
                    linhas = linhas[:-1]
                elif k == "sha_errado":
                    linhas[0]["amostra_sha256"] = "0" * 64
                elif k == "vazio":
                    next(r for r in linhas if r["estrato"] == "principal")["lixo"] = ""
                elif k == "video_vazio":
                    next(r for r in linhas if r["estrato"] == "video")["noticia_video"] = ""
                elif k == "video_invalido":
                    next(r for r in linhas if r["estrato"] == "video")["noticia_video"] = "talvez"
                elif k == "repetido":
                    linhas.append(dict(linhas[0]))
            p = Path(td) / f"rot_{n_ruins}_{sorted((extra_ruins or {}).items())}_{video_sim}_{'_'.join(mod) or 'ok'}.csv"
            p.write_bytes(csv_bytes(linhas, CAMPOS_ROTULOS))
            return p

        rc, out = roda(executar_avaliar, rotulos=str(rotulos(5, {"capitalizo": 1}, video_sim=9)))
        checa(rc == 0 and "V-N6c: APROVADA" in out and "55 de 60" in out and not (raiz / AVALIACAO_PADRAO).exists(),
              "55/60 deveria aprovar, sem gravar: " + out[:300])
        checa("[extra_decisao] capitalizo: 4 de 5 ok" in out and out.split("voltam como decisao")[1].split("\n")[0]
              .endswith("nenhum"), "4 de 5 nas extras nao volta: " + out[:900])
        checa("9 de 30 paginas com noticia aproveitavel (0.3000)" in out and "a L2c volta como decisao: nao" in out,
              "30% exatos no video nao trazem a L2c de volta: " + out[:900])
        rc, out = roda(executar_avaliar, rotulos=str(rotulos(5, {"capitalizo": 2, "infomoney": 1}, video_sim=10)))
        dec = out.split("voltam como decisao")[1].split("\n")[0]
        checa("capitalizo (extra_decisao: 3 de 5 ok)" in dec and "infomoney" not in dec,
              "3 de 5 nas extras volta como decisao: " + dec)
        checa("10 de 30 paginas" in out and "SIM, a L2c volta como decisao" in out, "mais de 30% no video traz a L2c")
        rc, out = roda(executar_avaliar, rotulos=str(rotulos(6)))
        checa(rc == 0 and "V-N6c: REPROVADA" in out and "54 de 60" in out, "54/60 deveria reprovar")
        for mod in ("sem_ultimo", "sha_errado", "vazio", "repetido", "video_vazio", "video_invalido"):
            rc, out = roda(executar_avaliar, rotulos=str(rotulos(0, **{mod: 1})))
            checa(rc == 2 and "Nada foi gravado" in out, f"respostas invalidas aceitas: {mod}")
        rc, out = roda(executar_avaliar, rotulos=str(rotulos(5, {"capitalizo": 2}, video_sim=12)), write=True)
        av = raiz / AVALIACAO_PADRAO
        checa(rc == 0 and (av / "cd07b_vn6.csv").exists(), "avaliar --write falhou")
        vn6 = ler_csv(av / "cd07b_vn6.csv")
        checa(vn6[0]["aprovada"] == "1" and vn6[0]["n_ok"] == "55" and vn6[0]["validacao"] == "V-N6c"
              and vn6[1]["n_ok"] == "12" and vn6[1]["l2c_volta_como_decisao"] == "1", "tabela da V-N6c")
        pfb = ler_csv(av / "cd07b_vn6_por_fonte.csv")
        cap = [r for r in pfb if r["estrato"] == "extra_decisao" and r["fonte"] == "capitalizo"]
        checa(len(cap) == 1 and cap[0]["volta_como_decisao"] == "1" and cap[0]["ok"] == "3", "decisao na tabela por fonte")
        checa(sum(int(r["com_noticia_video"]) for r in pfb if r["estrato"] == "video") == 12, "video na tabela por fonte")
        res_l = ler_csv(av / "cd07b_vn6_resultado.csv")
        checa(all(r["ok"] == "" and r["completo"] == "" for r in res_l if r["estrato"] == "video"), "video fora do ok")
        checa(b"corta no meio" not in (av / "cd07b_vn6_resultado.csv").read_bytes()
              and b"corta no meio" in (av / "cd07b_vn6_observacoes.csv").read_bytes(), "observacoes separadas")
        man_av = json.loads((av / "cd07b_vn6_manifesto.json").read_text(encoding="utf-8"))
        checa(man_av["l2c_volta_como_decisao"] == 1 and man_av["video_com_noticia"] == "12 de 30", "manifesto da avaliacao")
        rc, out = roda(executar_avaliar, rotulos=str(rotulos(5)), write=True)
        checa(rc == 99 and "sem sobrescrita" in out, "sobrescreveu a avaliacao")
        # 8) amostra alterada depois de gravada
        (am / "cd07b_vn6_amostra.csv").write_bytes(b_am.replace(b"alfa", b"alfo", 1))
        rc, out = roda(executar_avaliar, rotulos=str(rotulos(5)), saida=AVALIACAO_PADRAO + "_c")
        checa(rc == 99 and "diferente do manifesto" in out, "amostra alterada aceita")
        # 9) textos alterados depois de publicados
        mp = textos / "cd07b_textos_meta.csv"
        mp.write_bytes(mp.read_bytes() + b"\r\n")
        rc, out = roda(executar_sortear, saida=AMOSTRA_PADRAO + "_d")
        checa(rc == 99 and "diferente do manifesto" in out, "textos alterados aceitos")
        # 9b) publicacao que nao e a limpeza 1.0.2 com a V-E2 e a V-E2d aprovadas
        mp.write_bytes(mp.read_bytes()[:-2])
        mt = json.loads((textos / "cd07b_textos_manifesto.json").read_text(encoding="utf-8"))
        for chave, valor in (("ve2_aprovada", 0), ("versao", "CD07b_v1"), ("revisao_script", "1.0.1"),
                             ("ve2d_aprovada", 0)):
            m2 = dict(mt, **{chave: valor})
            (textos / "cd07b_textos_manifesto.json").write_bytes(json_bytes(m2))
            rc, out = roda(executar_sortear, saida=AMOSTRA_PADRAO + "_e")
            checa(rc == 99 and "V-E2d aprovadas" in out, f"publicacao errada aceita ({chave})")
        # 9c) tabela sem a coluna escopo (limpeza sem a L2a): recusa
        orig_meta = mp.read_bytes()
        sem_esc = pd.read_csv(io.BytesIO(orig_meta), dtype=str, keep_default_na=False, encoding="utf-8-sig")
        mp.write_bytes(csv_bytes(sem_esc.drop(columns=["escopo"]).to_dict("records"),
                                 [c for c in sem_esc.columns if c != "escopo"]))
        m3 = dict(mt, outputs_sha256=dict(mt["outputs_sha256"], **{mp.name: sha256_arquivo(mp)}))
        (textos / "cd07b_textos_manifesto.json").write_bytes(json_bytes(m3))
        rc, out = roda(executar_sortear, saida=AMOSTRA_PADRAO + "_e")
        checa(rc == 99 and "coluna escopo" in out, "tabela sem escopo aceita")
        mp.write_bytes(orig_meta)
        (textos / "cd07b_textos_manifesto.json").write_bytes(json_bytes(mt))
        rc, out = roda(executar_sortear, saida=AMOSTRA_PADRAO + "_e")
        checa(rc == 0, "manifesto restaurado deveria ser aceito: " + out[-300:])
        # 10) coletor com outro sha256
        alt = raiz / "scripts" / "coletor_alterado.py"
        alt.write_bytes((raiz / "scripts" / "cd07b_coletar_portais.py").read_bytes() + b"\n# alterado\n")
        rc, out = roda(executar_sortear, _sem_sha=False, coletor="scripts/coletor_alterado.py")
        checa(rc == 99 and "sha256 inesperado" in out, "coletor diferente aceito")
    print(f"CD07b-VN6C-TESTE: APROVADO ({checks} verificacoes; {nota_node}; projeto real nao foi tocado)")


# ----------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    ap.add_argument("--coletor", default=COLETOR_PADRAO)
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="comando")
    so = sub.add_parser("sortear", help="sorteia a amostra e gera a pagina (previa sem --write)")
    so.add_argument("--textos", default=TEXTOS_PADRAO)
    so.add_argument("--saida", default=None, help=f"padrao {AMOSTRA_PADRAO}")
    so.add_argument("--write", action="store_true")
    av = sub.add_parser("avaliar", help="calcula a V-N6 a partir do CSV baixado da pagina (previa sem --write)")
    av.add_argument("--amostra", default=AMOSTRA_PADRAO)
    av.add_argument("--rotulos", required=True)
    av.add_argument("--saida", default=None, help=f"padrao {AVALIACAO_PADRAO}")
    av.add_argument("--write", action="store_true")
    a = ap.parse_args()
    a._sem_sha = False
    if a.self_test:
        _self_test(Path(a.root).resolve(), a.coletor)
        return 0
    if a.comando == "sortear":
        return executar_sortear(a)
    if a.comando == "avaliar":
        return executar_avaliar(a)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
