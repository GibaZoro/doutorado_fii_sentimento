# CD07b — duplicatas entre notícias (item S), roteiro 1.0.1

**Situação (01/12/2026, 20h):** pronto e testado; **pode instalar e rodar o `calcular`.** As duas condições de antes foram cumpridas:
- a limpeza 1.0.3 foi validada: V-N6d APROVADA (29 de 30, etapa 1 do plano P3a, regra C);
- a decisão S3 saiu: **S3b**, com "ok S3b" às 19h58 de 01/12.

Aprovações:
- item S: `claude/proposta_paralelo_vn3_copia_dup_v1.md`, "ok" às 10h18 de 01/12 (S1 e S2a); pré-registro N5.3;
- entrada v5 e trava na V-N6d: `claude/proposta_cd07b_limpeza_103_v1.md`, item 6 ("ok P1a, P2a e P3a" às 18h42);
- lote: S3b ("ok S3b" às 19h58).

## O que mudou da 1.0.0 para a 1.0.1

Só o roteiro e os testes; o script `cd07b_dup.py` é o mesmo (1.0.0, sha 35cbdab9…).

| Linha do roteiro | 1.0.0 | 1.0.1 |
|---|---|---|
| `LOTE=` | `separado` (S3a) | `comparar` (S3b) |
| `ENTRADA=` | `cd07b_textos_v4` | `cd07b_textos_v5` |
| trava | `cd07b_vn6c/cd07b_vn6_resumo.txt` com `V-N6c: APROVADA` | `cd07b_vn6d/cd07b_vn6d_resumo.txt` com `V-N6d: APROVADA` |
| `calcular` | entrada padrão do script (v4) | `--entrada "$ENTRADA"` na prévia e na gravação |

O `sortear` e o `avaliar` leem a pasta de entrada do manifesto do cálculo; não precisaram mudar.

## Arquivos

| Arquivo | O que é |
|---|---|
| `cd07b_dup.py` | script 1.0.0, com os modos `calcular`, `sortear`, `avaliar` e `--self-test` |
| `rodar_cd07b_dup.sh` | roteiro 1.0.1, com os modos `instalar`, `calcular`, `sortear`, `abrir` e `avaliar` |
| `testes/` | saídas do self-test, das mutações e do ensaio, com os scripts que as geram |

## O que faz

1. **Comparação (`calcular`):**
   - shingles de 5 palavras do corpo da notícia, normalizado como nas famílias do CD02 (NFKC, minúsculas, dígitos trocados por 0);
   - MinHash com 128 funções e LSH com 32 faixas de 4;
   - Jaccard exato nos candidatos;
   - cada página só é comparada com as publicadas antes dela, separadamente em cada escopo (na v5: principal, secundário e vídeo);
   - **S3b:** as páginas publicadas no mesmo instante também são comparadas entre si; a original é a primeira pela ordem (fonte, endereço). Não há olhar para o futuro, porque as páginas de um lote ficam disponíveis no mesmo instante;
   - grava, sem texto, a tabela de pares com Jaccard ≥ 0,3 e as marcas de cada página nos limiares 0,5 e 0,7.
2. **Auditoria cega S2a (`sortear`):**
   - até 20 pares por faixa (0,3–0,5; 0,5–0,7; ≥ 0,7), sorteados do par anterior mais parecido de cada página do escopo principal, com semente 20261203;
   - a página mostra os dois textos lado a lado, com a ordem e o lado sorteados, sem site, data nem semelhança;
   - pergunta única: "são a mesma notícia?" (sim, não ou incerto).
3. **Decisão (`avaliar`):**
   - precisão ≥ 0,90 em cada faixa a partir do limiar; incerto conta como não;
   - se a faixa 0,5–0,7 falhar, o limiar sobe para 0,7;
   - se a faixa ≥ 0,7 também falhar, nenhum limiar é validado e as marcas não são publicadas.

O sinal conta só as originais. As quase duplicatas ficam no corpus, marcadas.

## Detalhes de implementação (para conferir)

- **MinHash:** usa (a·x + b) mod (2^61 − 1), com a e b sorteados em toda a faixa e o produto feito em duas partes, sem estourar 64 bits. Uma versão com a < 2^31 tinha desvio 1,5 vez o teórico. Esta bate com o teórico (√(J(1 − J)/128)), e o self-test confere isso.
- **Só o corpo da notícia:** o título fica de fora, porque os portais reescrevem títulos.
- **Escopos separados:** uma página de um escopo não vira original de uma página de outro. O ensaio confere isso com o escopo secundário novo da v5.
- **Mesmo site também:** cópias dentro de um mesmo site também são marcadas. O resumo separa "mesma fonte" de "outra fonte".
- **Cadeias:** cada página aponta para a anterior mais parecida. A original é a mais antiga da cadeia, e a semelhança com ela também é calculada.
- **Informação extra, só descritiva:** o Jaccard sem trocar os dígitos. O resumo conta as marcas que só existem por causa da troca de dígitos, como boletins diários iguais mas com outros números. A auditoria vai mostrar se isso é problema.
- **Pares do mesmo instante:** o resumo continua contando esses pares, agora com a etiqueta "comparados". Na v4, 24 dos 76 grupos de cópias exatas do escopo principal tinham todas as cópias no mesmo minuto; a contagem da v5 sai no resumo.
- **Trava:** o `calcular` só roda com a V-N6d gravada e aprovada. A V-N6c aprovada não basta.

## Testes

- self-test do script: 62 verificações (`testes/selftest_dup.txt`);
- mutações do script: 20 de 20 pegas (`testes/mutacoes_dup.txt`);
- mutações do roteiro: 6 de 6 pegas (lote, entrada, três formas de afrouxar a trava, `--entrada` fora da gravação) (`testes/mutacoes_roteiro.txt`);
- ensaio do roteiro num projeto falso: 23 de 23 (`testes/ensaio_dup.txt`). Os 4 itens novos conferem:
  - a V-N6c aprovada não libera o `calcular`;
  - os pares do mesmo instante saem "comparados";
  - o manifesto registra a v5 e o lote comparar, e a v4 não é lida;
  - o escopo secundário só é comparado dentro dele.
- da entrega 1.0.0, ainda valem: a página da auditoria aberta no Chromium (navegação, respostas guardadas depois de recarregar, CSV baixado, sem erro de JavaScript) e o tempo num corpus sintético de 41.298 páginas (cerca de 70 s por passada e 0,5 GB de memória).

## Passos

```bash
cd ~/projetos/Doutorado_Gilberto
E="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-01/cd07b_dup_v101"
bash "$E/rodar_cd07b_dup.sh" instalar
bash "$E/rodar_cd07b_dup.sh" calcular
bash "$E/rodar_cd07b_dup.sh" sortear
# rotular os pares na página e clicar em "Baixar respostas (CSV)"
bash "$E/rodar_cd07b_dup.sh" avaliar
```
