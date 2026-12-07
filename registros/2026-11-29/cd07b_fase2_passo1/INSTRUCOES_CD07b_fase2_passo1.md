# CD07b, fase 2, passo 1: instalação de trafilatura 2.4.0 e htmldate 1.11.0

Proposta aprovada em 29/11/2026, às 8h56 ("ok" para F1a, F2a, F3a e F4a): `PROPOSTA_CD07b_rev120_fase2_v1.md`, passo 1.

## O que entra no `.venv_gilberto`

O lock é `requirements_cd07b_fase2.lock.txt`, com versão e sha256 fixos, conferidos com o PyPI em 29/11.

- **9 pacotes novos:**
  - trafilatura 2.4.0 e htmldate 1.11.0;
  - as dependências deles: courlan 1.5.0, dateparser 1.5.1, regex 2026.11.25, pytz 2026.6, tzlocal 5.4.5, urllib3 2.8.0 e certifi 2026.11.20.
- **1 pacote atualizado:** charset-normalizer, de 3.5.2 para 3.5.3. O trafilatura 2.4.0 exige pelo menos a 3.5.3.
- **Sem mudança:** lxml 6.1.3, python-dateutil 4.0.0 e tzdata 2026.6, que já estão no ambiente na versão pedida.

## Como rodar

Copie o bloco inteiro no terminal do WSL. Ele leva alguns minutos, a maior parte nos self-tests, e mostra uma barra única com a porcentagem.

```bash
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-29/cd07b_fase2_passo1/rodar_passo1_cd07b_fase2.sh"
```

**Resultado esperado**, no fim:
- `PASSO 1 OK`;
- `pip check: No broken requirements found.`;
- `TESTE DE FUMACA OK: 23 verificacoes`;
- a linha dos self-tests com `pioraram 0`.

## O que o roteiro faz

Ele para no primeiro problema. Nada é instalado antes da etapa 7.

1. Confere os sha256 desta pasta, o Python 3.12 e que trafilatura e htmldate ainda não estão instalados.
2. Grava o `pip freeze` de antes e a diferença em relação ao de 27/11, só para registro.
3. Roda os self-tests de todos os scripts de `scripts/` que têm `--self-test`. Essa é a linha de base.
4. Baixa os arquivos do lock com `--require-hashes`. Baixa também o charset-normalizer 3.5.2, para poder desfazer.
5. Confere o sha256 de cada arquivo baixado com o que o PyPI publica.
6. Simula a instalação sem internet e confere que entra exatamente o que está no lock.
7. Instala só esses arquivos, com `--no-index --no-deps --require-hashes`.
8. Confere que o freeze mudou só no que está no lock e roda o `pip check`.
9. Roda o teste de fumaça, sem internet. Ele usa uma notícia inventada e confere as versões, a extração do corpo sem menu, barra lateral e rodapé, o título, o autor e as datas de publicação e de atualização.
10. Roda de novo os self-tests e compara com a linha de base. Um self-test que já falhava antes não impede a instalação; um que passava e passou a falhar, sim.
11. Grava os sha256 e copia os logs para `logs/` nesta pasta do espelho.

- **Arquivos no WSL:**
  - instalação: `env/instalacoes/2026-11-29_trafilatura/`;
  - lock: `env/requirements_cd07b_fase2.lock.txt`.
- **Rodar de novo:**
  - depois de `PASSO 1 OK`, ele só mostra que já está concluído;
  - se tiver parado antes de instalar, ele guarda os logs da tentativa anterior e começa de novo.

## Se ele pedir para desfazer

Rode só se a tela disser "rode com --desfazer":

```bash
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-29/cd07b_fase2_passo1/rodar_passo1_cd07b_fase2.sh" --desfazer
```

Ele remove os pacotes novos e volta o charset-normalizer à 3.5.2, a partir do arquivo já baixado e conferido. Depois confere que o freeze ficou igual ao de antes.

Me mande a tela final, de `PASSO 1 OK` ou de `PARE`.
