# CD06 — calibração A × B: análise descritiva (30/11/2026)

**Situação:** análise preliminar feita pelo Claude no ambiente de análise dele, para a reunião de calibração. Não é a saída oficial. A revisão 1.1.0 do CD06 (`avaliar-calibracao`) vai reproduzir estes números no WSL antes de qualquer uso no artigo.

## Entradas

| Arquivo | sha256 |
|---|---|
| `cd06_calibracao_A_rotulado.csv` (A, o autor; diretrizes `v1:b98e57c7`) | `510b260e1b94914ec3bbc747d4ada9ad0ec70435bc68fbc00fdf165b97495254` |
| `cd06_calibracao_B_rotulado.csv` (B, o colega) | `4165c4e51ba1a5ab139ae08549902a01dd8e87462478354b81fa89f24ac38997` |

- Os textos vêm da página `2026-11-14/cd06_calibracao/rotulagem_calibracao_A.html`.
- A e B são ligados pelo código de verificação, os 10 primeiros caracteres hexadecimais do sha256 do texto. Os números de item são diferentes nas duas páginas.

## Medidas (as pré-registradas na proposta do CD06)

- Concordância observada, κ de Cohen, α de Krippendorff nominal e a matriz A × B.
- IC de 95% por bootstrap de itens: 2.000 reamostragens, semente 20261119 (escolhida pelo Claude).
- **Q1** usa os 40 itens. **Q2 a Q5** usam só os 36 itens em que A e B marcaram Q1 = OK.
- INCERTO conta como categoria e também é contado à parte.

## Arquivos

| Arquivo | Conteúdo | sha256 |
|---|---|---|
| `cd06_calibracao_concordancia.csv` | medidas por pergunta | `0b39345302a8939662efe5688b8af6f32ff705fd2727c1dac3c834ddc97b6636` |
| `cd06_calibracao_matrizes.txt` | matrizes A (linhas) × B (colunas) | `b35d56d9b60ebab5f8b2461b7abac727a47ea2df546f79f6a470ce2f9862f108` |
| `cd06_calibracao_divergencias.csv` | os 40 itens, dos mais divergentes para os menos, com texto, respostas e colunas para a reunião | `35a2647b7a7a3e32fb5cae3be8a6bf270b0130734d82ab9146bea8116edd8a32` |
| `cd06_calibracao_divergencias_planilha.csv` | o mesmo, com as colunas na ordem da planilha da reunião | `c941f703f7584a42e55b9e19fa91f8bd41ea772b697ec8fcf76ce3b5a9308b43` |

**Planilha da reunião** (artefato privado): "CD06 calibração: divergências A × B", https://claude.ai/artifact/3TcupnLmD4vbmhANbumHBZ

## Resultado

| Pergunta | n | Concordância | κ [IC 95%] | α [IC 95%] |
|---|---|---|---|---|
| Q1 segmentação | 40 | 0,925 | 0,375 [−0,031; 1,000] | 0,378 [−0,053; 1,000] |
| Q2 tipo de conteúdo | 36 | 0,611 | 0,171 [−0,024; 0,364] | 0,167 [−0,056; 0,357] |
| Q3 subjetividade | 36 | 0,694 | 0,303 [0,079; 0,556] | 0,238 [−0,109; 0,548] |
| Q4 polaridade | 36 | 0,500 | 0,158 [−0,015; 0,348] | 0,068 [−0,204; 0,312] |
| Q5 orientação temporal | 36 | 0,889 | 0,647 [0,250; 0,916] | 0,650 [0,252; 0,917] |

Em Q1, 1.969 das 2.000 reamostragens deram um κ definido.
