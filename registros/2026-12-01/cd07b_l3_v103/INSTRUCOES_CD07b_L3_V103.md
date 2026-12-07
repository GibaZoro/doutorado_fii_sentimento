# CD07b L3: limpeza 1.0.3 e V-N6d em duas etapas (01/12/2026)

**Proposta:** `proposta_cd07b_limpeza_103_v1.md`, aprovada às 18h42 com "ok P1a, P2a e P3a".

**Diagnóstico:** gravado às 18h55 (`staging/cd07b_l3_diagnostico`). As 4 âncoras aceitas são:
- `acionista_estrategia`;
- `orion_carteira`;
- `infomoney_programa`;
- `chamada_mais_sobre`.

## Arquivos

| Arquivo | O que faz |
|---|---|
| `cd07b_limpar_v5.py` 1.0.3 | `cd07b_textos_v4` → `cd07b_textos_v5`. Aplica a P1a e as âncoras aceitas, com a V-E2e. A v4 não muda. |
| `cd07b_vn6d.py` 1.0.0 | V-N6d sobre a v5: 60 páginas novas do principal, em duas etapas de 30. |
| `rodar_cd07b_l3.sh` | Roteiro com os modos `instalar`, `limpar`, `sortear`, `abrir` e `avaliar`. |
| `testes/` | Self-tests, mutações, ensaio do roteiro e página conferida no Chromium. |

## Comandos (no WSL, um de cada vez)

```bash
cd ~/projetos/Doutorado_Gilberto
E="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-01/cd07b_l3_v103"
bash "$E/rodar_cd07b_l3.sh" instalar
bash "$E/rodar_cd07b_l3.sh" limpar
bash "$E/rodar_cd07b_l3.sh" sortear
```

1. **`limpar`** roda primeiro uma prévia, com a barra de %, e depois pede **SIM** para gravar a v5.
2. **`sortear`** pede **SIM** e abre a página da **etapa 1** (itens 001 a 030).
3. **Na página:**
   - rotule as 30;
   - clique em **Baixar respostas (CSV)**;
   - rode `bash "$E/rodar_cd07b_l3.sh" avaliar` e digite **SIM**.
4. **O resultado da etapa 1:**
   - **29 ou 30 ok:** APROVADA, e a conferência termina.
   - **6 ou mais falhas:** REPROVADA, e a conferência também termina.
   - **Nos outros casos:** CONTINUAR. A página da **etapa 2** (itens 031 a 060) abre. Rotule, baixe o CSV e rode `avaliar` de novo. O resultado vale para as 60 páginas e aprova com pelo menos 55 ok.
5. **Me mande a tela** de cada passo.

O texto das notícias fica só no WSL: o parquet, as linhas removidas, as páginas e as observações. No espelho entram só tabelas sem texto.

## Escolhas de implementação (para o registro)

1. **Trava por página.** A proposta fala de corte acima de 35%. A trava também age quando a página ficaria com menos de 200 caracteres, como na L1a e no diagnóstico já gravado. A V-E2e não publica nada se mais de 1/3 das páginas candidatas de uma fonte cair na trava, como na V-E2d.
2. **Séries de um único FII.** A proposta diz que elas nunca são cortadas. Para cumprir isso, a limpeza usa a lista de linhas protegidas da 1.0.1:
   - a lista é a `cd07b_molde_protegidas_COM_TEXTO.csv` da v3, conferida pelo sha256 do manifesto dela;
   - são 2 linhas, ambas do orionresearch.
   - **Efeito:** essas linhas nunca são removidas e nunca servem de início de corte.
   - **Relação com o diagnóstico:** ele não usou essa lista, então os cortes reais são iguais ou menores que os que ele mediu.
3. **V-E2e.** Conferências além das da V-E2d:
   - séries de um único FII mantidas;
   - nenhuma página alterada com corte acima de 35% ou com menos de 200 caracteres;
   - nenhuma âncora aceita sobrando fora das páginas na trava;
   - escopo mudado só pela P1a.
4. **Cobertura da P1a.** A proposta pede a cobertura por FII. A limpeza conta as páginas do principal por código no formato de FII (4 letras e 11 a 14), antes e depois da P1a, em `cd07b_p1a_cobertura_codigos.csv`. O formato também pega units de ações. É uma medida descritiva.
5. **Script da V-N6d.** A proposta falava em `cd07b_vn6.py` 1.3.0. O script é novo, `cd07b_vn6d.py`, para a V-N6c 1.2.0 continuar como foi usada. Ele mantém:
   - o critério;
   - o algoritmo de alocação (1 por fonte e o resto pelos maiores restos);
   - o lembrete e as instruções, sem as partes de vídeo.
6. **Sorteio.**
   - **Semente:** 20261204, fixada antes do sorteio.
   - **Fora da amostra:** as páginas da V-N6, da V-N6b e da V-N6c, de todos os estratos.
   - **Ordem:** as 60 são embaralhadas. A etapa 1 recebe os itens 001 a 030.
7. **Página da etapa 2.** Ela só é gerada quando a etapa 1 manda continuar, e a v5 é conferida de novo antes disso.
8. **Conferência do plano.** O self-test refaz a tabela de características operacionais da proposta e confere todas as linhas.

## Testes (contêiner do Claude)

| Teste | Resultado |
|---|---|
| Self-test da limpeza | 57 verificações |
| Self-test da V-N6d | 49 verificações |
| Mutações | 55 de 55 pegas |
| Ensaio do roteiro num projeto falso | 21 de 21 |
| Página no Chromium, etapas 1 e 2 | 20 de 20 |

O teste da página cobre a navegação, as respostas guardadas no navegador, o CSV baixado (que passa no `avaliar`), o texto mostrado sem rodar scripts e o quadro sem scripts.
