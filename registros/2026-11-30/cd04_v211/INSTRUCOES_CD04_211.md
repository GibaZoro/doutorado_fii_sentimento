# CD04 revisão 2.1.1: textos fora da memória (30/11/2026)

**Aprovação:** "ok" às 13h13 para a opção A (o texto vai para o disco em blocos, com o mesmo método e as mesmas tabelas da 2.1.0).

## Por que

Na prévia do `extrair` da 2.1.0, o roteiro estimou cerca de 28,1 GiB de memória contra 12,0 GiB disponíveis e parou antes do SIM. O processo principal da 2.1.0 guardava na memória o texto de todos os documentos e páginas até o fim.

## O que muda

Só a implementação muda. O método, as tabelas, as amostras e os critérios são os da 2.1.0.

- **`extrair`:**
  - o texto de cada documento e de cada página vai para um arquivo temporário assim que sai do processo filho;
  - as tabelas com texto (documentos, páginas e entrada do CD02) são gravadas em blocos;
  - um bloco fecha com 2.000 linhas ou com 4 milhões de caracteres de texto, o que vier primeiro;
  - o esquema de cada tabela vem da tabela inteira, sem o texto, e por isso os tipos e os metadados são os mesmos da 2.1.0.
- **`ocr`:**
  - lê a `cd04_v3` sem os textos;
  - o texto nativo é lido em blocos, só quando é preciso (V3 e reclassificação, documento a documento);
  - as páginas da `cd04_v4` são gravadas em blocos.
- **Ao fim de cada execução:** o script imprime a linha `MEMORIA: principal_kb=... filhos_kb=...`, com os picos do processo principal e dos processos filhos.
- **Roteiro:**
  - a estimativa de memória usa essa linha e a queda da memória livre medida durante a prévia;
  - o roteiro guarda a 2.1.0 instalada em `archive/CD04_R210_20261130/` (ou a 2.0.0 em `archive/CD04_R200_20261130/`) antes de instalar a 2.1.1;
  - a instalação também exige a conferência "textos em disco" do self-test.

## Testes (no contêiner do Claude)

- **Self-test:** aprovado. A parte nova, "textos em disco", confere:
  - que a gravação em blocos, por linhas e por caracteres, dá a mesma tabela que a gravação inteira (valores, tipos e metadados do pandas);
  - a ordem dos textos;
  - que a leitura leve e a reclassificação documento a documento dão o mesmo resultado da 2.1.0;
  - o texto de um documento lido da v1, com um marcador;
  - que uma página sem documento dá erro;
  - que a entrada do CD02 e a auditoria V2 levam o texto das tabelas.
- **Igualdade 2.1.0 × 2.1.1 no mesmo projeto sintético:**
  - roda o `extrair` e o `ocr` da escala 346 e do caminho do piloto: 6 publicações, 196 arquivos e 33 parquets;
  - todas as tabelas são iguais;
  - só diferem o tempo do OCR (coluna `segundos`) e os campos do manifesto que registram data, script e sha256 dos arquivos;
  - resultado: **IGUALDADE OK** (`testes/igualdade_210_211.txt`).
- **Memória do processo principal** (`testes/memoria_escala.txt`): projeto sintético com 100 e com 400 documentos novos de texto longo (5,5 e 22 milhões de caracteres).

  | Revisão | Prévia: 100 → 400 documentos | Gravação: 100 → 400 documentos |
  |---|---|---|
  | 2.1.0 | +47 MB | +152 MB |
  | 2.1.1 | +10 MB | +37 MB |

  O que sobra de crescimento na 2.1.1 são os metadados de documentos e páginas.
- **Mutações** (`testes/mutacoes_cd04_211.txt`): **14 de 14 pegas**, entre elas as dos limites dos blocos. Na primeira rodada, 4 escaparam:
  - texto do documento da v1 não lido;
  - página sem documento aceita;
  - auditoria V2 sem o texto;
  - entrada do CD02 com o texto vazio.

  O self-test ganhou as conferências que faltavam, e as 4 foram pegas na segunda rodada. Das 16 mutações da 2.1.0, 4 foram repetidas, todas pegas.
- **Ensaio do roteiro** (`testes/ensaio_roteiro_211.txt`): **35 de 35**. Cobre:
  - instalar sobre a 2.1.0 e sobre a 2.0.0;
  - prévia, SIM, auditoria, avaliação e OCR;
  - `parar` no meio;
  - V-E0 reprovada.

## Ordem

```bash
R="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-30/cd04_v211/rodar_cd04_346.sh"
bash "$R" instalar        # guarda a 2.1.0 em archive/ e roda os self-tests (alguns minutos)
bash "$R" extrair         # prévia com a V-E0 e as estimativas; SIM publica a cd04_v3
```

Depois, como na 2.1.0: `auditar v2`, `avaliar v2`, `ocr`, `auditar v5` e `avaliar v5`.

**Não rode a limpeza do CD07b ao mesmo tempo que a prévia do CD04.** A estimativa mede a queda da memória livre do sistema durante a prévia, e outro trabalho pesado faz a estimativa sair maior do que é.

## Arquivos

- `cd04_extrair_texto_fnet.py`: revisão 2.1.1;
- `rodar_cd04_346.sh`: o roteiro;
- `SHA256SUMS`;
- `diff_210_211.txt`;
- `testes/`: as saídas dos testes e os scripts.
