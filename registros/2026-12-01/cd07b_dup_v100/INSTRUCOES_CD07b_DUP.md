# CD07b — duplicatas entre notícias (item S), entrega 1.0.0

**Situação (01/12/2026, 17h50):** pronto e testado. **Não instalar ainda.** Ele roda depois de duas coisas:
- a limpeza das notícias aceita (a V-N6c reprovou na prévia das 17h35);
- a decisão S3, sobre as páginas publicadas no mesmo instante.

Quando essas decisões saírem, só a linha `LOTE=` e a pasta de entrada ou a trava da V-N6c do roteiro podem mudar.

Aprovação: `claude/proposta_paralelo_vn3_copia_dup_v1.md`, item S, com "ok" às 10h18 de 01/12 (S1 e S2a). Pré-registro: N5.3.

## Arquivos

| Arquivo | O que é |
|---|---|
| `cd07b_dup.py` | script 1.0.0, com os modos `calcular`, `sortear`, `avaliar` e `--self-test` |
| `rodar_cd07b_dup.sh` | roteiro, com os modos `instalar`, `calcular`, `sortear`, `abrir` e `avaliar` |
| `testes/` | saída do self-test, mutações, ensaio do roteiro e gerador da entrada do ensaio |

## O que faz

1. **Comparação (`calcular`):**
   - shingles de 5 palavras do corpo da notícia, normalizado como nas famílias do CD02 (NFKC, minúsculas, dígitos trocados por 0);
   - MinHash com 128 funções e LSH com 32 faixas de 4;
   - Jaccard exato nos candidatos;
   - cada página só é comparada com as publicadas antes dela, separadamente nos escopos principal e vídeo;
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
- **Escopos separados:** a página do subcorpus vídeo não vira original de uma página do escopo principal, nem o contrário.
- **Mesmo site também:** cópias dentro de um mesmo site também são marcadas. O resumo separa "mesma fonte" de "outra fonte".
- **Cadeias:** cada página aponta para a anterior mais parecida. A original é a mais antiga da cadeia, e a semelhança com ela também é calculada.
- **Informação extra, só descritiva:** o Jaccard sem trocar os dígitos. O resumo conta as marcas que só existem por causa da troca de dígitos, como boletins diários iguais mas com outros números. A auditoria vai mostrar se isso é problema.
- **Trava:** o `calcular` só roda com a V-N6c gravada e aprovada.

## Decisão pendente S3: páginas publicadas no mesmo instante

O texto aprovado diz que páginas com a mesma data e hora formam um lote, como no CD02, e não são comparadas entre si. No escopo principal da v4, porém, **24 dos 76 grupos de cópias exatas têm todas as cópias no mesmo minuto**, e 433 páginas dividem o instante com outra.

- **S3a (como aprovado):** essas cópias ficam sem marca e contam em dobro no sinal.
- **S3b (recomendada):** compara também dentro do lote. A original é escolhida pela ordem (fonte, endereço). Não há olhar para o futuro, porque as páginas de um lote ficam disponíveis no mesmo instante.

O script faz as duas (`--lote separado` ou `--lote comparar`), e o resumo conta os pares do mesmo instante em qualquer caso.

## Testes

- self-test: 62 verificações (`testes/selftest_dup.txt`);
- mutações: 20 de 20 pegas (`testes/mutacoes_dup.txt`);
- ensaio do roteiro num projeto falso: 19 de 19 (`testes/ensaio_dup.txt`);
- página da auditoria aberta no Chromium: navegação, respostas guardadas depois de recarregar e CSV baixado, sem erro de JavaScript;
- tempo num corpus sintético de 41.298 páginas: cerca de 70 s por passada, com cerca de 0,5 GB de memória.

## Passos, quando liberado

```bash
cd ~/projetos/Doutorado_Gilberto
E="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-01/cd07b_dup_v100"
bash "$E/rodar_cd07b_dup.sh" instalar
bash "$E/rodar_cd07b_dup.sh" calcular
bash "$E/rodar_cd07b_dup.sh" sortear
# rotular os pares na página e clicar em "Baixar respostas (CSV)"
bash "$E/rodar_cd07b_dup.sh" avaliar
```
