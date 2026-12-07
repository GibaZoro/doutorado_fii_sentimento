# CD07b-A: molduras de descoberta M2, M3 e M4 (27/11/2026)

São as listas de onde saem os portais candidatos, conforme a proposta CD07b-A v1.1 (aprovada com "ok" em 27/11/2026, 14h43), seção 3. A M1 (Common Crawl) é gerada no WSL pelo `cd07b_descobrir_cc.py`; as instruções estão em `INSTRUCOES_CD07b_M1.md`.

Nenhuma moldura decide inclusão. Todo host listado vai para a triagem (critérios C1 a C8), com decisão e motivo registrados.

## M2: buscador com consultas fixas

- **`m2_buscador.csv`:** uma linha por resultado, com as colunas `consulta_id`, `consulta`, `data`, `ferramenta`, `posicao`, `url` e `host`.
  - 36 consultas, 629 resultados, 164 hosts distintos;
  - G1 a G6 são as 6 consultas genéricas; T01 a T30 são as consultas "<TICKER> notícias".
- **Como foi feita:**
  - todas as consultas no mesmo dia (27/11/2026), com a ferramenta de busca do Claude (WebSearch, modo padrão);
  - a ferramenta busca a partir dos EUA, e a região não é configurável;
  - a lista guarda os resultados na ordem em que vieram, sem filtro.
- **Limitações:**
  - não é reproduzível, porque buscadores comerciais mudam sem aviso;
  - em 2 linhas da consulta G6 (endereços em `bdta.abcd.usp.br`), o nome do arquivo veio cortado na resposta da ferramenta e está marcado como tal. O host está correto;
  - nas consultas de tickers pouco citados, a maioria dos resultados não tem relação com o fundo (por exemplo, `namidia.fapesp.br`, sites de governo, esportes). Esses hosts saem na triagem pelos critérios C1 e C4.
- **`m2_tickers_sorteados.csv`:** os 30 tickers, na ordem do sorteio.
  - sorteio: `random.Random(20261127).sample(lista, 30)`, sobre os 346 tickers do U0 em ordem alfabética;
  - reproduzido duas vezes. O comando `sortear-m2` do script do M1 refaz o sorteio a partir do CD01.

## M3: literatura e datasets

- **`m3_literatura.csv`:** os veículos citados como fonte, 18 linhas e 12 hosts, cada um com a referência que o cita.
- **`m3_fontes_sem_veiculo.csv`:** as referências que não nomeiam veículos (januario2022 e meier2026). Ficam registradas para a busca ser completa.

## M4: domínios da CD07a

- **`m4_cd07a.csv`:** os 7 domínios de `cd07a_dominios_pt.csv` com ao menos uma URL ou um título com termo de FII ou ticker.
- O sha256 dos arquivos de entrada confere com o manifesto da CD07a.

## Arquivos e sha256

Os sha256 estão em `SHA256SUMS`, nesta pasta.
