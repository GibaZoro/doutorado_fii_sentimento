# CD07b: limpeza 1.0.2 e V-N6c (01/12/2026)

**Aprovação:** "ok" às 8h44 para a `proposta_cd07b_limpeza_102_v1.md`, com L1a, L2a e L3a.

## O que foi feito

- **`cd07b_limpar_v4.py` 1.0.2 (script novo):** lê a `cd07b_textos_v3` e grava a `cd07b_textos_v4`. A v3 não muda.
  - **L1a, regra de linhas:**
    - sai a linha que começa como chamada ("leia também", "veja mais", "notícias relacionadas"…), mesmo que seja única;
    - sai o rótulo de publicidade (a linha inteira é "Publicidade", "Anúncio"… ou "continua depois da publicidade");
    - sai a linha de newsletter, conta em corretora, material gratuito, redes sociais ou comentários, mas só se ela se repete em 2 ou mais páginas da mesma fonte;
    - aviso legal e cotações nunca saem;
    - trava por página: se a remoção tirar mais de 50% do texto ou deixar menos de 200 caracteres, a página fica como estava;
    - os padrões são os do diagnóstico da V-N6b, conferidos pelo sha256.
  - **L2a:** as páginas com vídeo do capitalizo e do daytradebrasil ganham `escopo = video`. As outras ficam com `escopo = principal`. Nada é apagado.
  - **V-E2d,** sem a qual nada é publicado:
    - as páginas da v3 e da v4 são as mesmas;
    - o texto da v4 é o da v3 menos as linhas removidas;
    - aviso legal e cotações ficaram;
    - toda linha da condição 3 tinha repetição;
    - a trava pega no máximo 1/3 das páginas candidatas de cada fonte;
    - os sha256 e tamanhos batem com o texto da v4. Nas páginas sem remoção, os sha256 são iguais aos da v3.
  - **D2:** o texto (parquet e `cd07b_l1_linhas_removidas_COM_TEXTO.csv`) fica só no WSL. O espelho recebe só as tabelas sem texto.
- **`cd07b_vn6.py` 1.2.0, V-N6c:**
  - lê a v4, conferida pelo manifesto, com a V-E2 e a V-E2d aprovadas;
  - 60 páginas novas na amostra principal, do escopo principal, sem as 70 da V-N6 e as 95 da V-N6b. O critério não muda: ≥ 0,90 e Wilson inferior ≥ 0,80;
  - 5 extras de cada uma destas fontes: capitalizo, daytradebrasil, infomoney e investidor10. Mais de 1 não ok em 5 volta como decisão;
  - 30 páginas do subcorpus vídeo, só com a pergunta "a página tem notícia aproveitável em texto?". Se mais de 30% tiverem, a L2c volta como decisão;
  - lembrete com exemplos, sempre visível no alto da página;
  - semente nova: 20261201.
- **Roteiro `rodar_cd07b_l1.sh`:** guarda a V-N6 1.1.1 em `archive/CD07b_VN6_R111_20261201/` antes de instalar. A limpeza 1.0.1 não é tocada.

## Duas mudanças em relação ao texto da proposta

1. **A proposta dizia "`cd07b_limpar_textos.py` 1.0.2". Fiz um script novo, o `cd07b_limpar_v4.py`.** Assim, o script que gerou a v3 (1.0.1) fica instalado e intacto, e a v3 continua reproduzível. A etapa, as regras e os critérios são os da proposta.
2. **Campos que dependem do texto são recalculados na v4,** como a 1.0.1 fez na v3: `n_chars`, `n_paragrafos`, `sha256_extraido`, `sha256_normalizado`, `marca_curto` e as marcas F4a (trecho repetido). Para isso, uso as funções do coletor 1.2.0, conferido pelo sha256. Os valores da v3 ficam nas colunas `*_v3`.
   - Sem isso, o sha256 publicado não seria o do texto da v4, e o pacote do Zenodo ficaria inconsistente.
   - No projeto de teste montado pelo pipeline real, os sha256 recalculados das 284 páginas sem remoção ficaram iguais aos da v3.

## Testes (no contêiner do Claude)

- **Self-test da limpeza v4:** 56 verificações. Cobre:
  - chamada única, rótulo de publicidade, linha com padrão repetida (sai) e única (fica), aviso legal e cotação (ficam);
  - as duas travas (50% e 200 caracteres), a V-E2d e o escopo vídeo;
  - sha256 e marcas F4a recalculados.
- **Self-test da V-N6c:** 64 verificações. Inclui o `node --check` do JavaScript da página, para não repetir o defeito das páginas do CD04.
- **Página testada no Chrome:** os itens foram respondidos com cliques, e o CSV foi baixado pelo botão. 87 verificações, sem erro de JavaScript. Imagens em `testes/`.
- **Mutações:** 21 de 21 pegas na limpeza v4 e 17 de 17 na V-N6c.
- **Ensaio do roteiro:** 25 de 25, no estado do WSL de hoje. Cobre:
  - instalação, com a V-N6 1.1.1 guardada;
  - prévia e SIM;
  - v4 publicada sem mudar a v3;
  - espelho sem texto;
  - sorteio sem as amostras anteriores;
  - página, avaliação e Ctrl+C no meio.
- **Tempo:** a prévia levou 16 s em 41.180 páginas sintéticas. No corpus real, os textos são maiores; espere alguns minutos.

## Ordem

```bash
R="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-01/cd07b_l1_v102/rodar_cd07b_l1.sh"
bash "$R" instalar
bash "$R" limpar
```

- Na prévia, confira:
  - a V-E2d;
  - as linhas removidas por condição;
  - as travas por fonte.
- Se a V-E2d passar, digite SIM.
- **Me mande a tela antes do `sortear`.** Vou conferir a tabela da v4 no espelho.

## Arquivos

- `cd07b_limpar_v4.py` (1.0.2, novo);
- `cd07b_vn6.py` (1.2.0);
- `rodar_cd07b_l1.sh`;
- `SHA256SUMS`;
- `diff_vn6_111_120.txt` e `diff_roteiro_m1_l1.txt`;
- `testes/`.
