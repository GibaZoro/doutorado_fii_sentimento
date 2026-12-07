# CD07b — duplicatas entre sites (S4b) e páginas-casca (S5), entrega 1.1.0

**Situação (02/12/2026, 7h45):** pronto e testado; **pode instalar e rodar.**
- **Aprovação:** "ok S4b e S5" às 6h51 de 02/12. O desenho, os detalhes de implementação e o fundamento estão em `claude/proposta_cd07b_dup_s4b_s5_v1.md`.
- **Origem:** a auditoria S2a de 01/12 não validou nenhum limiar (registro P12, seção N8ca).

## Arquivos

| Arquivo | O que é |
|---|---|
| `cd07b_dup.py` 1.1.0 | duplicatas com a nova opção `--regra entre_fontes` (S4b). Com a regra `todas`, o padrão, dá as mesmas saídas da 1.0.0 |
| `cd07b_casca.py` 1.0.0 | páginas-casca (S5): grupos de páginas iguais dentro de uma fonte, conferidos grupo a grupo |
| `rodar_cd07b_dup.sh` 1.1.0 | roteiro único, com os modos `instalar`, S4b (`calcular`, `sortear`, `abrir`, `avaliar`) e S5 (`casca_preparar`, `casca_abrir`, `casca_avaliar`) |
| `testes/` | saídas dos testes e os scripts que as geram, com a 1.0.0 de referência (`cd07b_dup_100.py`) |

## S4b — o que muda

- **Regra das marcas:** uma página só é marcada como quase duplicata de uma página anterior de **outra fonte**. Edições de uma série do mesmo site nunca são marcadas. O resto do método é o da 1.0.0, com a entrada v5 e o lote comparar.
- **Auditoria cega nova:**
  - 20 pares por faixa, só de fontes diferentes;
  - **semente 20261205**;
  - **sem nenhuma página que apareceu na S2a** (os 120 endereços dos 60 pares);
  - mesmo critério (≥ 0,90 em cada faixa a partir do limiar; 0,5 e, se falhar, 0,7);
  - mesma página cega. A página baixa `cd07b_dup_s4b_rotulos.csv`, e o `avaliar` só procura esse nome.
- **Reprodução:** a tabela de pares não depende da regra. Antes de gravar, o script confere que ela é idêntica, byte a byte, à do cálculo da S2a; se não for, para.
- **Pastas novas:** `staging/cd07b_dup_calculo_v2`, `staging/cd07b_dup_auditoria_v2` e `registry/cd07b_dup_v2`. No espelho, vão para `cd07b_dup_calculo_s4b`, `cd07b_dup_auditoria_s4b` e `cd07b_dup_s4b`. A S2a não é alterada.
- **Trava:** o `calcular` só roda com a V-N6d aprovada e com o resultado da S2a ("NENHUM LIMIAR VALIDADO") gravado.

## S5 — páginas-casca

- **Detecção** (só leitura das tabelas sem texto do cálculo da S2a):
  - escopo principal;
  - pares da mesma fonte com Jaccard **sem trocar dígitos** ≥ 0,95;
  - grupos ligados com 2 ou mais páginas.

  Pelas tabelas do espelho, devem ser cerca de 68 grupos e 182 páginas, a maioria do acionista.
- **Página de conferência:** só no WSL. Uma tela por grupo, com a fonte, o número de páginas, até 12 títulos e o texto da primeira página. A pergunta é "este texto é notícia?":
  - **não é notícia (casca):** bloqueio ou cadastro, página de erro, só menu ou molde;
  - **é notícia:** mesmo que repetida;
  - **incerto.**
- **Decisão:** só os grupos "não é notícia" saem do dataset de sentimento. O resultado fica em `registry/cd07b_casca_v1`, e no espelho em `cd07b_casca`, sem texto e sem as observações.

## Testes

| Teste | Resultado |
|---|---|
| self-test do `cd07b_dup.py` 1.1.0 | 102 verificações, todas aprovadas: as da 1.0.0 e as da S4b (marcas só entre fontes, série do mesmo site sem marca, amostra sem páginas da S2a, semente, pastas, reprodução dos pares, cálculo de outra regra, amostra da S2a alterada, página escapada e cega) |
| mutações do `cd07b_dup.py` | 32 de 32 pegas (20 da 1.0.0 e 12 da S4b) |
| igualdade 1.0.0 × 1.1.0 com a regra `todas` | 12 de 12: mesmos arquivos do `calcular`, do `sortear` e do `avaliar` |
| self-test do `cd07b_casca.py` | 21 de 21 |
| mutações do `cd07b_casca.py` | 14 de 14 pegas |
| página da S5 no Chromium sem tela | 10 de 10 (navegação, respostas guardadas, CSV baixado que passa no `avaliar`, texto sem rodar script) |
| ensaio do roteiro 1.1.0 num projeto falso | 31 de 31, partindo do estado de 01/12 (1.0.0 instalada e S2a gravada) |
| mutações do roteiro 1.1.0 | 10 de 10 pegas (regra, CSV da S2a, trava da S2a, guarda da 1.0.0, script desconhecido, casca sem conferir, pastas do espelho, gravação sem a regra, CSV qualquer na casca, página no espelho) |

## Passos

```bash
cd ~/projetos/Doutorado_Gilberto
E="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-02/cd07b_dup_v110"
bash "$E/rodar_cd07b_dup.sh" instalar
# S4b
bash "$E/rodar_cd07b_dup.sh" calcular        # prévia (~1 min); confira "Reproducao ... : igual"; SIM
bash "$E/rodar_cd07b_dup.sh" sortear         # SIM; abre a página da auditoria S4b
# rotule os pares e clique em "Baixar respostas (CSV)"
bash "$E/rodar_cd07b_dup.sh" avaliar         # me mande a tela da prévia ANTES de digitar SIM
# S5 (pode ser antes, depois ou entre os passos da S4b)
bash "$E/rodar_cd07b_dup.sh" casca_preparar  # SIM; abre a página dos grupos
bash "$E/rodar_cd07b_dup.sh" casca_avaliar   # me mande a tela da prévia ANTES de digitar SIM
```
