# CD07b-A — diagnóstico complementar (D1a) dos 22 sites: rodada única

- **Data:** 28/11/2026.
- **Base:**
  - D1a, recomendada na lista provisória, com as regras fixadas antes;
  - E1 ("ok", 10h04): os 22 sites passam por **uma rodada só**, sem correções depois. Quem continuar sem contagem sai como "não recuperado".
- **Script novo:** `diag_complementar_cd07b_r4c.py`, revisão 1.0.0, 1.063 linhas.
  - Ele usa o coletor 1.1.0 e o diagnóstico r4 1.0.4 como bibliotecas e confere o sha256 dos dois.
  - Ele não muda nenhum dos dois arquivos.
- **Pacote novo:** nenhum.
- **Testes:**
  - self-test com 35 verificações, no contêiner e no VM (Python 3.10.12);
  - 18 erros postos de propósito, e o self-test falhou em todos;
  - os 22 planos rodaram sem erro com as entradas reais, numa simulação sem rede.

Rode os blocos em ordem no WSL. Se aparecer **PARE**, não siga: me mande a saída.

## Bloco 1 — conferir, levar a lista v1 ao projeto (se ainda não foi) e instalar

```bash
cd ~/projetos/Doutorado_Gilberto && source .venv_gilberto/bin/activate
ESP="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-28"
(cd "$ESP/cd07b_A_diag_r4c_100" && sha256sum -c SHA256SUMS) || echo "PARE: os arquivos da pasta nao conferem"
sha256sum -c - <<'EOF' || echo "PARE: coletor ou r4 instalados nao sao os esperados"
062a3fb4db6e9e891f139290f86d5503f37ff30d9c650501eadca626abc5eab8  scripts/cd07b_coletar_portais.py
afec14ea7f743d4b54d2efccfe624e5b4bb0d28401a8c80caf9463321fddfc93  scripts/diag_candidatos_cd07b_r4.py
EOF
if [ ! -e registry/cd07b_descoberta_v1 ]; then
  mkdir -p registry/cd07b_descoberta_v1 && cp "$ESP/cd07b_descoberta_v1"/* registry/cd07b_descoberta_v1/
fi
(cd registry/cd07b_descoberta_v1 && sha256sum -c SHA256SUMS) || echo "PARE: a lista v1 no projeto nao confere"
cp -n "$ESP/cd07b_A_diag_r4c_100/diag_complementar_cd07b_r4c.py" scripts/
sha256sum scripts/diag_complementar_cd07b_r4c.py
```

O último sha256 deve ser `fc309ff5…`, o mesmo do `SHA256SUMS`.

## Bloco 2 — self-test

```bash
mkdir -p logs/cd07b_r4
python scripts/diag_complementar_cd07b_r4c.py --self-test 2>&1 | tee logs/cd07b_r4/selftest_r4c_100.txt | tail -3
```

Esperado: `SELF-TEST OK: 35 verificacoes`.

## Bloco 3 — prévia (até 12 pedidos por site, nada gravado)

A prévia faz até cerca de 260 pedidos e leva alguns minutos. Ela pode rodar ao mesmo tempo que a coleta do bloco 4 do coletor, porque os sites são outros.

```bash
python scripts/diag_complementar_cd07b_r4c.py diagnosticar 2>&1 | tee logs/cd07b_r4/previa_r4c_$(date +%Y%m%d_%H%M).txt | tail -40
cp logs/cd07b_r4/previa_r4c_*.txt logs/cd07b_r4/selftest_r4c_100.txt "$ESP/cd07b_A_diag_r4c_100/"
```

Me avise quando terminar. Eu confiro a prévia antes do bloco 4.

## Bloco 4 — rodada única (só depois que eu conferir a prévia)

- Até 200 pedidos por site, com 6 s entre pedidos do mesmo site. Os sites rodam em paralelo (6 por vez).
- Leva até cerca de 1 h.
- Publica em `diagnosticos/cd07b_r4c_v1/`. Se a pasta já existir, o script para antes de fazer qualquer pedido.

```bash
cd ~/projetos/Doutorado_Gilberto && source .venv_gilberto/bin/activate
python scripts/diag_complementar_cd07b_r4c.py diagnosticar --write 2>&1 | tee logs/cd07b_r4/write_r4c_$(date +%Y%m%d_%H%M).txt | tail -40
DEST="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-28/cd07b_r4c_v1"
mkdir -p "$DEST"
cp diagnosticos/cd07b_r4c_v1/*.csv diagnosticos/cd07b_r4c_v1/*.txt diagnosticos/cd07b_r4c_v1/*.json logs/cd07b_r4/write_r4c_*.txt "$DEST/"
(cd diagnosticos/cd07b_r4c_v1 && sha256sum *.csv *.txt *.json) > "$DEST/SHA256SUMS_wsl.txt"
(cd "$DEST" && sha256sum -c SHA256SUMS_wsl.txt | tail -3)
```

O WARC fica só no WSL, porque os pedidos gravados nele levam o e-mail do contato.

## O que o script faz em cada site (as regras da D1a)

| Plano | Sites | O que faz |
|---|---|---|
| Sitemaps (13) | bloomberglinea, caminhoparariqueza, capitalaberto, correio.rac, economia.estadao, folha, inteligenciafinanceira, investidor10, uqbar, valor.globo.com, valorinveste, istoedinheiro, cnnbrasil | Lê os sitemaps declarados no robots.txt (até 10) e uma lista fixa de nomes (`/sitemap.xml`, `/sitemap_index.xml`, `/sitemap-index.xml`, `/wp-sitemap.xml`, `/news-sitemap.xml`, `/sitemap-news.xml`, `/post-sitemap.xml`). Segue índices aninhados até 2 níveis e lê até 50 arquivos filhos. Conta pela regra do r4, sem repetir o mesmo endereço em dois arquivos. |
| API exata | clicagoias | Lê todos os posts da janela pela API e conta os de FII com cara de notícia. |
| Categoria exata | fiibrasil.com | Lê todos os posts da categoria (ids dos pedidos do r4) e conta os com cara de notícia. |
| Listagem exata | fiibrasil.com.br | Lê todas as páginas da seção. |
| Amostra até 30 | trademarketbrasil, investidorinstitucional | Lê páginas espaçadas da API até achar 30 itens de FII e calcula o IC95% de Wilson. No investidorinstitucional, abre cada item e só conta os sem paywall. |
| 3 notícias | acionista, statusinvest | Abre 3 notícias sorteadas da amostra do r4, com semente fixa, para conferir o C2 (paywall) e o C6 (data). |
| r4 padrão | tc.com.br → traders.com.br | Faz o diagnóstico do r4 no site de destino. |
| Segue | valor.com.br | Segue a decisão do valor.globo.com (F5), sem pedidos. |

**Detalhes dos sitemaps:**
- **Correção em relação ao r4:** o r4 normalizava o endereço do sitemap filho e tirava o parâmetro `outputType=xml`. Por isso os sitemaps Arc XP do bloomberglinea e do economia.estadao davam 404.
  - Foi conferido que só esses 2 hosts foram afetados, e os dois estão entre os 22.
  - Nenhum dos 76 excluídos foi afetado.
- **Datas no endereço:** um sitemap filho com data fora da janela do painel no endereço (ano-mês ou ano-mês-dia) fica de fora, como os sitemaps mensais na F2a do coletor.

**A decisão não sai do script.** A lista v1.1 vem depois, com:
- a C7: pelo menos 100 itens por contagem exata ou 200 por estimativa;
- a F4 e a F6;
- a regra da rodada única: sem contagem, o site sai como "não recuperado".

O caso de uma estimativa entre 100 e 199 no fim da rodada vai como proposta junto com a lista v1.1.
