# CD07b — configuração v4 e coleta das 4 fontes novas da lista v1.1

- **Data:** 28/11/2026.
- **Base:**
  - lista de fontes v1.1, congelada em 28/11 (`registros/2026-11-28/cd07b_descoberta_v1_1/`);
  - E1: o que entrar na v1.1 é coletado com o mesmo coletor.
- **Não muda:** o coletor continua o 1.1.0 (sha256 062a3fb4…); só a configuração muda.
- **A configuração v4 tem:**
  - as 22 fontes da v3, sem mudança;
  - 4 fontes novas, nos tipos de leitura que já existem:
    - clicagoias: `wp_posts_tipo`, com os posts filtrados por termo de FII ou ticker;
    - acionista: sitemap, com 100 arquivos de posts;
    - statusinvest: o sitemap de notícias e os arquivos `post-sitemap` listados no host sem www (os que não existirem dão 404 e ficam no relato);
    - investidor10: os sitemaps `/noticias/sitemap.xml` e `/sitemap-news.xml`.
- **Testes:**
  - self-test com 135 verificações aqui (137 esperadas no WSL), com a configuração v4 conferida;
  - os padrões de endereço aceitam as 30 URLs contadas no diagnóstico de cada uma das 3 fontes de sitemap.

## Bloco 1 — conferir, guardar a v3, instalar a v4 e levar a lista v1.1 ao projeto

```bash
cd ~/projetos/Doutorado_Gilberto && source .venv_gilberto/bin/activate
ESP="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-28"
(cd "$ESP/cd07b_cfg_v4" && sha256sum -c SHA256SUMS) || echo "PARE: os arquivos da pasta nao conferem"
(cd "$ESP/cd07b_descoberta_v1_1" && sha256sum -c SHA256SUMS) || echo "PARE: a lista v1.1 nao confere"
if [ ! -e registry/cd07b_descoberta_v1_1 ]; then mkdir -p registry/cd07b_descoberta_v1_1 && cp "$ESP/cd07b_descoberta_v1_1"/* registry/cd07b_descoberta_v1_1/; fi
mkdir -p archive/CD07b_CFG3_20261128 && cp -n config/cd07b_fontes.yaml archive/CD07b_CFG3_20261128/
python3 - "$ESP/cd07b_cfg_v4/cd07b_fontes.yaml" <<'PY'
import sys, yaml
from pathlib import Path
antigo = yaml.safe_load(Path("archive/CD07b_CFG3_20261128/cd07b_fontes.yaml").read_text(encoding="utf-8"))
contato = str(antigo.get("contato") or "").strip()
novo = Path(sys.argv[1]).read_text(encoding="utf-8")
if not contato or novo.count('contato: ""\n') != 1:
    raise SystemExit("PARE: contato nao encontrado na configuracao v3")
Path("config/cd07b_fontes.yaml").write_text(novo.replace('contato: ""\n', f'contato: "{contato}"\n'), encoding="utf-8")
cfg = yaml.safe_load(Path("config/cd07b_fontes.yaml").read_text(encoding="utf-8"))
print("configuracao v4 instalada:", cfg["versao_config"], len(cfg["fontes"]), "fontes; contato copiado da v3")
PY
```

## Bloco 2 — self-test e prévia das 4 fontes

A prévia não grava nada e faz poucos pedidos por fonte.

```bash
python scripts/cd07b_coletar_portais.py --self-test 2>&1 | tee logs/cd07b/selftest_cfg4.txt | tail -3
python scripts/cd07b_coletar_portais.py indexar --fontes clicagoias,acionista,statusinvest,investidor10 2>&1 | tee logs/cd07b/previa_cfg4_$(date +%Y%m%d_%H%M).txt | tail -30
mkdir -p "$ESP/cd07b_cfg_v4/logs" && cp logs/cd07b/previa_cfg4_*.txt logs/cd07b/selftest_cfg4.txt "$ESP/cd07b_cfg_v4/logs/"
```

Esperado no self-test:
- `Configuracao real conferida: config/cd07b_fontes.yaml (26 fontes)`;
- `SELF-TEST OK: 137 verificacoes`.

## Bloco 3 — `--write` das 4 fontes (só depois que eu conferir a prévia)

Leva cerca de 10 min. O maior é o acionista, com cerca de 100 arquivos de sitemap.

```bash
cd ~/projetos/Doutorado_Gilberto && source .venv_gilberto/bin/activate
python scripts/cd07b_coletar_portais.py indexar --fontes clicagoias,acionista,statusinvest,investidor10 \
  --output-dir data/text_corpus/registry/cd07b_indice_v3 --write 2>&1 | tee logs/cd07b/write_cfg4_$(date +%Y%m%d_%H%M).txt | tail -40
DEST="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-28/cd07b_indice_v3"
mkdir -p "$DEST"
cp data/text_corpus/registry/cd07b_indice_v3/*.csv data/text_corpus/registry/cd07b_indice_v3/*.txt \
   data/text_corpus/registry/cd07b_indice_v3/*.json logs/cd07b/write_cfg4_*.txt "$DEST/"
(cd data/text_corpus/registry/cd07b_indice_v3 && sha256sum *.csv *.txt *.json) > "$DEST/SHA256SUMS_wsl.txt"
(cd "$DEST" && sha256sum -c SHA256SUMS_wsl.txt | tail -3)
```

O WARC fica só no WSL, porque os pedidos gravados nele levam o e-mail do contato.
