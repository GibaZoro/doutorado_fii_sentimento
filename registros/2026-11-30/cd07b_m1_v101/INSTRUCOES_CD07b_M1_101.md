# CD07b: limpeza 1.0.1 e V-N6 1.1.1 (30/11/2026)

**Aprovação:** "ok" às 14h44 para a `proposta_cd07b_limpeza_101_v2.md`, com R1a′, R2a e R3a.

## O que muda em relação à 1.0.0

- **R1a′, trava de cobertura (nas 5 fontes com regra):**
  - as linhas da v1 que estão dentro do recorte, já sem os blocos removidos, são procuradas no texto que a trafilatura tira do recorte;
  - as linhas de molde não entram nessa conta;
  - se a cobertura ficar abaixo de 80%, a regra não vale na página: fica o texto da v1, menos o molde, e a página recebe a marca `regra_cobertura_baixa`.
- **R2a, linhas de série:**
  - uma linha repetida não é molde quando todas as páginas do corpus em que ela aparece têm um único código de FII (de `abcd11` a `abcd14`, no endereço ou no título), o mesmo em todas;
  - um exemplo são as notas mensais do IRDM11;
  - a lista dessas linhas, com o texto, fica só no WSL: `cd07b_molde_protegidas_COM_TEXTO.csv`.
- **R3a:** a descrição de vídeo do daytradebrasil que fica fora do recorte é registrada como limitação. O código não muda.
- **V-E2c,** sem a qual nada é publicado:
  - onde a regra ficou, a cobertura é de 80% ou mais;
  - a trava pega no máximo 1/3 das páginas com regra de cada fonte;
  - cada linha protegida aparece só em páginas de um mesmo FII. Isso é conferido de forma independente.
- **Saída:** `staging/cd07b_textos_v3`. A `cd07b_textos_v2` fica como está.
- **Novidades na tabela sem texto e no resumo por fonte:**
  - colunas `regra_cobertura`, `regra_cobertura_baixa` e `molde_linhas_protegidas`;
  - no resumo, a cobertura baixa (com a mediana) e as protegidas (linhas, páginas e caracteres).
- **V-N6 1.1.1:** só o caminho dos textos muda, para a v3.
- **Roteiro:** antes de instalar a 1.0.1 e a 1.1.1, guarda a limpeza 1.0.0 em `archive/CD07b_LIMPEZA_R100_20261130/` e a V-N6 1.1.0 em `archive/CD07b_VN6_R110_20261130/`.

## Testes (no contêiner do Claude)

- **Self-test da limpeza:** 105 verificações. Cobre:
  - a trava com e sem molde;
  - a V-E2c;
  - uma série sintética do ABCD11 (protegida), uma linha com dois FIIs, uma em página sem código e uma em notas de dois fundos (as três são molde);
  - a conferência independente das protegidas.
- **Self-test da V-N6b:** 47 verificações.
- **Mutações:** 33 de 33 pegas (21 da 1.0.0 e 12 novas).
- **Ensaio do roteiro:** 22 de 22, no estado do WSL (1.0.0 e 1.1.0 instaladas e v2 publicada). Cobre:
  - instalação, com as duas versões antigas guardadas;
  - prévia e SIM;
  - a v3 publicada sem mudar a v2;
  - espelho sem texto;
  - sorteio a partir da v3;
  - avaliação;
  - Ctrl+C no meio.

## Ordem

```bash
R="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-30/cd07b_m1_v101/rodar_cd07b_m1.sh"
bash "$R" instalar
bash "$R" limpar
```

- Na prévia, confira:
  - a V-E2, que inclui a V-E2c;
  - as colunas "cobertura baixa" e "protegidas".
- Se a V-E2 passar, digite SIM.
- **Me mande a tela antes do `sortear`.** Vou conferir a tabela da v3 no espelho, como fiz com a v2.

## Arquivos

- `cd07b_limpar_textos.py` (1.0.1);
- `cd07b_vn6.py` (1.1.1);
- `rodar_cd07b_m1.sh`;
- `SHA256SUMS`;
- `diff_limpeza_100_101.txt`, `diff_vn6_110_111.txt` e `diff_roteiro_m1_101.txt`;
- `testes/`.
