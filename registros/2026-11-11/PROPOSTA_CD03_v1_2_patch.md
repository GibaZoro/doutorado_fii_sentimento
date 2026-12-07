# Proposta — patch CD03 v1.2 (correção da tabela de identidade + diagnóstico por nome de pregão)

Data: 11/11/2026 · Script: `scripts/cd03_coletar_documentos_fnet.py` · Base: v1.1 (sha256 `d5cfa809…`) · Candidata v1.2: sha256 `91e1bed0…`
Situação: **aguarda aprovação**. Nada foi alterado no projeto.

## 1. Problema

**P1 — o self-test da v1.1 falhou no ambiente do projeto.** Ele terminou com
`ValueError: invalid literal for int() with base 10: ''`.

- A falha está na linha 685 de `tabela_identidade`, em `int(com_codigo.sum())`. A posição do marcador `^^^` no traceback bate exatamente com essa expressão.
- Ela ocorre para um CNPJ **sem nenhum documento** (no self-test: MAGM11 60.395.755/0001-64) quando o pandas usa strings com armazenamento pyarrow.
- Nesse caso, a `Series` vazia mantém o tipo texto depois do `.map`, e `.sum()` devolve `''` em vez de `0`.
- No contêiner de desenvolvimento não havia pyarrow, e a falha não apareceu. Ela foi reproduzida com `StringDtype`: a série vazia `.map(...).sum()` devolve `''`.
- **Os dados reais não foram afetados.** Os 23 CNPJs da amostra têm documentos, e as execuções reais (estágios 0, 1 e a prévia da publicação) completaram corretamente. Mesmo assim, a v1.1 não está validada no ambiente do projeto.

**P2 — o alarme "código do FII no pregão < 50%" não discrimina.**

- O `nomePregao` do FNET é o nome de pregão abreviado da B3, por exemplo "FII OURINVES" (EDFO11) e "FII VALREIII" (VGIR11). Ele raramente contém o código.
- Resultado: 15 dos 23 pares foram alarmados, quase todos falsos.
- Os sinais que importam passaram despercebidos:
  - **KISU11**: o CNPJ antigo traz "FII KILIMA" (349 documentos); o CNPJ novo, 65.923.811/0001-00, traz **"FII RRES"** (35 documentos).
  - **TRXF11**: o CNPJ novo, 63.134.454/0001-75, tem **nomePregao vazio** nos 34 documentos.
- Observação: em cada CNPJ, todos os documentos repetem o mesmo `nomePregao`. Isso indica que o campo é o nome **atual** do CNPJ no FNET, e não um nome histórico.

## 2. Alteração proposta

1. **Correção (P1).** As contagens de `tabela_identidade` passam a usar listas Python (`_textos`, que converte ausente em `''`). Assim, elas não dependem do tipo de dado do pandas (object, str, pyarrow).
2. **Diagnóstico (P2).** A coluna `alerta_pregao` é preenchida por par FII × CNPJ:
   - `SEM_DOCUMENTOS`: CNPJ sem documento no inventário.
   - `SEM_PREGAO`: nenhum documento traz `nomePregao`.
   - `VARIOS_PREGOES`: mais de um `nomePregao` no mesmo CNPJ.
   - `PREGAO_DIFERE_ENTRE_CNPJS`: o pregão dominante do CNPJ não é dominante em nenhum outro CNPJ do mesmo FII. Os dois lados recebem o alerta.

   Novas colunas informativas: `n_pregoes_distintos`, `pregao_dominante`, `fundo_dominante` e `fundos_mais_frequentes` (de `descricaoFundo`), além de `primeira_entrega_utc` e `ultima_entrega_utc`.

   As colunas `n_com_codigo` e `prop_com_codigo` continuam, apenas como informação.

   **Nenhum documento é excluído:** os alertas pedem verificação documental.
3. `VERSAO = "CD03_v1_2"`, com `LIMITES` e cabeçalho atualizados.

## 3. Interfaces

| Item | v1.1 | v1.2 |
|---|---|---|
| `cd03_identidade.csv` | 8 colunas | 15 colunas: as 8 anteriores + 7 novas, incluindo `alerta_pregao` |
| Manifesto, `contagens` | `pares_fii_cnpj_codigo_abaixo_50pct` | `pares_fii_cnpj_com_alerta_pregao` |
| Manifesto, `versao_metodologica` | `CD03_v1_1` | `CD03_v1_2` |
| Estágios 0, 1 e 2, camada bruta, inventário, downloads, cobertura | — | **inalterados** |

Nada foi publicado com a v1.1. Portanto, a mudança do manifesto não afeta nenhuma saída existente.

## 4. Testes (self-test: 12 grupos)

- Os testes anteriores continuam.
- Os testes de identidade foram reescritos:
  - BBBB11 → `VARIOS_PREGOES`;
  - MAGM11 → `SEM_PREGAO` e `SEM_DOCUMENTOS`;
  - AAAA11 com o mesmo pregão nos 2 CNPJs → sem alerta;
  - uma variante em que um CNPJ passa a ter outro pregão → `PREGAO_DIFERE_ENTRE_CNPJS` nos dois CNPJs.
- Novo teste de **regressão de tipos**: a tabela de identidade deve ser idêntica com colunas de texto em `StringDtype("python")` e, se o pyarrow estiver instalado, em `StringDtype("pyarrow")`. Este último é o caminho que falhou no ambiente do projeto.
- O manifesto publicado deve trazer `pares_fii_cnpj_com_alerta_pregao == 3`.
- Resultado no contêiner (Python 3.13, pandas 3.0.5, sem pyarrow, parquet simulado): **APROVADO**.

## 5. Riscos

- `descricaoFundo` pode vir vazia no FNET real. Nesse caso, `fundo_dominante` fica `''`, sem efeito sobre os alertas.
- Mudança legítima de nome de pregão entre o fundo e a classe (RCVM 175) também gera `PREGAO_DIFERE_ENTRE_CNPJS`. Isso é desejado, porque é exatamente o caso a verificar.
- Na amostra real, a expectativa é de 3 pares alertados:
  - KISU11 × 2 (`PREGAO_DIFERE_ENTRE_CNPJS`);
  - TRXF11 63.134.454/0001-75 (`SEM_PREGAO`).

## 6. Instalação

- A v1.1 vai para `archive/CD03_R02_20261111/`.
- A v1.2 substitui `scripts/cd03_coletar_documentos_fnet.py` **somente se o self-test passar** (o bloco de comandos é condicional).
