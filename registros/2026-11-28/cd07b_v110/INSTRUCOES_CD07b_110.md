# CD07b — instalação da revisão 1.1.0 do coletor e coleta das 19 fontes novas

- **Data:** 28/11/2026.
- **Aprovação:** "ok" às 10h15 para N1a, N2a e V-A4a (`PROPOSTA_CD07b_rev110_fontes_lista_v1.md`).
- **Nesta pasta:**
  - `cd07b_coletar_portais.py`, revisão 1.1.0;
  - `cd07b_fontes.yaml`, configuração v3, com as 3 fontes antigas sem mudança e as 19 novas;
  - `SHA256SUMS`.

Rode os blocos em ordem no WSL. Se aparecer **PARE**, não siga: me mande a saída.

---

## Bloco 1 — conferir, guardar a 1.0.1 e instalar

```bash
cd ~/projetos/Doutorado_Gilberto
source .venv_gilberto/bin/activate
ESP="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-28/cd07b_v110"
(cd "$ESP" && sha256sum -c SHA256SUMS) || echo "PARE: os arquivos da pasta nao conferem"
echo "ac9d05b6f85bd0d8cfe9b7a79c49b57668ef2ce80c5260844337512c585e6115  scripts/cd07b_coletar_portais.py" | sha256sum -c - \
  || echo "PARE: o coletor instalado nao e o 1.0.1"
mkdir -p archive/CD07b_R101_20261128
cp -n scripts/cd07b_coletar_portais.py config/cd07b_fontes.yaml archive/CD07b_R101_20261128/
cp "$ESP/cd07b_coletar_portais.py" scripts/cd07b_coletar_portais.py
python3 - "$ESP/cd07b_fontes.yaml" <<'EOF'
import sys, yaml
from pathlib import Path
antigo = yaml.safe_load(Path("archive/CD07b_R101_20261128/cd07b_fontes.yaml").read_text(encoding="utf-8"))
contato = str(antigo.get("contato") or "").strip()
novo = Path(sys.argv[1]).read_text(encoding="utf-8")
if not contato or novo.count('contato: ""\n') != 1:
    raise SystemExit("PARE: contato nao encontrado na configuracao antiga")
Path("config/cd07b_fontes.yaml").write_text(novo.replace('contato: ""\n', f'contato: "{contato}"\n'), encoding="utf-8")
cfg = yaml.safe_load(Path("config/cd07b_fontes.yaml").read_text(encoding="utf-8"))
print("configuracao v3 instalada:", cfg["versao_config"], len(cfg["fontes"]), "fontes; contato copiado da versao 2")
EOF
```

- O contato é copiado da configuração antiga e não aparece na tela.
- **Atenção:** depois desta instalação, o diagnóstico r4 1.0.4 não roda mais, porque ele confere o sha256 do coletor 1.0.1. A revisão do r4 para a rodada única dos 22 sites vai conferir o coletor 1.1.0.

## Bloco 2 — self-test

```bash
mkdir -p logs/cd07b
python scripts/cd07b_coletar_portais.py --self-test 2>&1 | tee logs/cd07b/selftest_110.txt | tail -5
```

Esperado:
- `Configuracao real conferida: config/cd07b_fontes.yaml (22 fontes)`;
- `SELF-TEST OK: 137 verificacoes`. Aqui e no VM deram 135, porque o CD01 real e o parquet não estão aqui.

## Bloco 3 — prévia das 19 fontes novas

A prévia não grava nada. Ela lê o robots.txt, confere os ids das tags e categorias e lê só a página 1 de cada leitura. São cerca de 70 pedidos, em poucos minutos.

```bash
FONTES=fiis,daytradebrasil,monitordomercado,fundsexplorer,orionresearch,capitalizo,investnews,nordesteinvesting,exame,empiricus,nordinvestimentos,bpmoney,clubefiinews,mercadohoje,borainvestir,guiadoinvestidor,capitalist,forbes,neofeed
python scripts/cd07b_coletar_portais.py indexar --fontes "$FONTES" 2>&1 | tee logs/cd07b/previa110_$(date +%Y%m%d_%H%M).txt | tail -30
cp logs/cd07b/previa110_*.txt logs/cd07b/selftest_110.txt "$ESP/"
```

Me avise quando terminar. Eu confiro a prévia no espelho antes do bloco 4.

## Bloco 4 — `--write` (só depois que eu conferir a prévia)

Leva cerca de 30 min. Os sites rodam em paralelo, com uma conexão por site.

```bash
cd ~/projetos/Doutorado_Gilberto && source .venv_gilberto/bin/activate
FONTES=fiis,daytradebrasil,monitordomercado,fundsexplorer,orionresearch,capitalizo,investnews,nordesteinvesting,exame,empiricus,nordinvestimentos,bpmoney,clubefiinews,mercadohoje,borainvestir,guiadoinvestidor,capitalist,forbes,neofeed
python scripts/cd07b_coletar_portais.py indexar --fontes "$FONTES" \
  --output-dir data/text_corpus/registry/cd07b_indice_v2 --write 2>&1 | tee logs/cd07b/write110_$(date +%Y%m%d_%H%M).txt | tail -60
```

**Cópia para o espelho:** vão as tabelas, o resumo, o manifesto e o log. O WARC fica no WSL, porque os pedidos gravados nele levam o e-mail do contato.

```bash
DEST="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-28/cd07b_indice_v2"
mkdir -p "$DEST"
cp data/text_corpus/registry/cd07b_indice_v2/*.csv data/text_corpus/registry/cd07b_indice_v2/*.txt \
   data/text_corpus/registry/cd07b_indice_v2/*.json logs/cd07b/write110_*.txt "$DEST/"
(cd data/text_corpus/registry/cd07b_indice_v2 && sha256sum *.csv *.txt *.json) > "$DEST/SHA256SUMS_wsl.txt"
(cd "$DEST" && sha256sum -c SHA256SUMS_wsl.txt | tail -3)
```

## O que a 1.1.0 muda

- **Tipos novos de leitura pela API**, sem mudar os da 1.0.1:
  - `wp_posts_termos` (N1a): os ids das tags e categorias de FII estão na configuração. São os mesmos que o diagnóstico r4 usou na contagem.
    - Cada id é conferido antes da leitura. Se estiver ausente ou com outro nome, fica de fora e aparece no relato.
    - Tags e categorias vão em pedidos separados, só na janela do painel.
  - `wp_posts_tipo` (N2a): lê todos os itens do tipo de post na janela. Entram no índice só os que têm termo de FII ou ticker no título ou no endereço.
- **V-A4 (só relatada):** o arquivo `cd07b_va4_conferencia.csv` e o resumo comparam, por fonte, os itens de FII coletados na janela com a contagem C7 da lista v1.
  - Contagem exata: diferença de até 5%.
  - Estimativa: dentro do IC95% de Wilson, quando houver.
  - Itens sem data contam, como no r4.
- **Sites lidos pelo sitemap:** no nordinvestimentos, os web stories ficam de fora, como no R12.
- **Testes:**
  - 28 verificações novas no self-test;
  - 14 erros postos de propósito, e o self-test falhou em todos;
  - uma prévia simulada com a configuração real (sem rede) rodou nas 19 fontes sem erro.
