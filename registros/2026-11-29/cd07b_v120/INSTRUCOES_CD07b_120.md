# CD07b, fase 2: coletor 1.2.0 (coleta e extração do texto das notícias)

Proposta aprovada em 29/11/2026, às 8h56 ("ok" para F1a, F2a, F3a e F4a): `PROPOSTA_CD07b_rev120_fase2_v1.md`. O passo 1 (trafilatura 2.4.0 e htmldate 1.11.0) foi instalado às 9h14.

## O que muda

O coletor ganha dois subcomandos. A fase 1 (`indexar`) e a configuração v5 não mudam.

- **`coletar`:** baixa para o WARC as 42.484 páginas do plano:
  - quais páginas (F1a): as da janela e as do `lastmod` "depois";
  - a ordem dentro de cada site (F2a): sorteada com semente fixa;
  - as regras de coleta da E7a: robots.txt, 5 s entre pedidos e paradas por site;
  - pode ser interrompida e retomada. As falhas ganham até 2 passadas a mais, cada uma pelo menos 12 h depois da anterior (F3a). Páginas com 404 ou 410 ficam como "removida".
- **`extrair`:** roda sem internet, a partir do WARC. Extrai texto e datas, calcula os três sha256, aplica as marcas automáticas (F4a) e faz a V-N7. Vem depois da coleta.

## Passo A: instalar e fazer a prévia (cerca de 2 min)

```bash
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-29/cd07b_v120/rodar_cd07b_fase2.sh" instalar
```

O roteiro faz, na ordem:
1. confere os sha256;
2. roda o self-test (202 verificações);
3. guarda a 1.1.0 em `archive/CD07b_R110_20261129/` e instala a 1.2.0;
4. roda o self-test de novo;
5. faz a prévia: 2 páginas de cada fonte, com o texto e a data extraídos. Nada é gravado.

**Esperado:** `INSTALACAO E PREVIA OK`, `42484 paginas` e cerca de 15,5 h para o site mais lento (fiis.com.br).

Me mande a tela. A coleta só começa depois que eu conferir a prévia.

## Passo B: coletar (cerca de 16 a 18 h)

```bash
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-29/cd07b_v120/rodar_cd07b_fase2.sh" coletar
```

- **Execução:** a coleta roda em segundo plano, separada do terminal. A barra mostra o progresso, por exemplo `[#####...............]  25%  10620 de 42484  4:10 h  faltam ~12.3 h`.
- **Ctrl+C ou fechar o terminal:** fecha só a barra. Rode o mesmo comando para voltar a vê-la.
- **Computador:** deixe ligado e sem suspensão. Se ele desligar, rode o comando de novo: a coleta continua de onde parou, sem repetir páginas.
- **No fim:** aparece o resumo da sessão, e os diários (sem texto) são copiados para `registros/2026-11-29/cd07b_fase2_coleta/`. Me mande a tela.
- **Páginas que falharem:** rode o mesmo comando de novo pelo menos 12 h depois. A tela mostra o horário em que a passada seguinte é liberada.

## Onde ficam os arquivos (no WSL)

- **WARC:** `data/text_corpus/raw/portais/<site>/<data>/cd07b_fase2_<carimbo>.warc.gz`. Fica só no WSL.
- **Plano e diários das sessões:** `data/text_corpus/raw/portais/_cd07b_fase2/`.
- **Progresso e logs:** `logs/cd07b_fase2/`.
- **Textos extraídos (passo C, depois):** `data/text_corpus/staging/cd07b_textos_v1/`. O texto fica só no WSL (D2).
