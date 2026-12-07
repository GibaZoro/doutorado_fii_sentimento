# V-N3' — validação das datas com o Wayback Machine — instruções

Pré-registro: `proposta_cd07b_coleta_portais_v2.md`, seção 5 (E4a). Implementação: `proposta_paralelo_vn3_copia_dup_v1.md`, item D, aprovada com "ok" em 01/12/2026, 10h18 (D1 a D6 como propostos).

**Critério (pré-registrado, sem mudança):** entre as notícias com evidência, pelo menos 90% com evidência até 7 dias depois da data declarada, e limite inferior de Wilson (95%) de pelo menos 0,85. Se falhar, a análise principal usa só as notícias com evidência, datadas por ela.

## Passos (no WSL)

```bash
cd ~/projetos/Doutorado_Gilberto
E="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-01/cd07b_vn3_v100"
bash "$E/rodar_cd07b_vn3.sh" instalar     # sha256, self-test (44 verificações, ~40 s) e instalação
bash "$E/rodar_cd07b_vn3.sh" sortear      # prévia da amostra de 200; digite SIM
bash "$E/rodar_cd07b_vn3.sh" coletar      # robots.txt e sonda (~30 s); digite SIM; a coleta roda em segundo plano
```

- Durante a coleta, `Ctrl+C` fecha só a barra. Para ver de novo: `bash "$E/rodar_cd07b_vn3.sh" acompanhar`.
- Para parar: `bash "$E/rodar_cd07b_vn3.sh" parar`. Rodar `coletar` de novo continua pelo cache, sem repetir pedidos.
- Quando a barra chegar a 100%, rode:

```bash
bash "$E/rodar_cd07b_vn3.sh" avaliar      # prévia do resultado; digite SIM
```

e me mande a tela.

**Conferência da amostra:** o sorteio é determinístico. Pela cópia dos metadados da v4 no espelho (sha256 43052edf…), o Claude obteve uma amostra cujo `cd07b_vn3_amostra.csv` tem sha256 começando por `97283f62`. O do WSL tem de ser igual; eu confiro no espelho depois do `sortear`.

## O que o script faz

1. **Amostra (D1, D2):** 200 notícias do escopo principal, dentro da janela, da `cd07b_textos_v4`. Pelo menos 3 por fonte e o resto proporcional ao volume (maiores restos); dentro de cada fonte, proporcional ao ano; semente 20261202. A ordem da coleta também é sorteada.
2. **robots.txt do Wayback:** lido a cada rodada, sem cache. Se proibir `/cdx/`, nada é consultado (código 5). Se proibir só `/web/`, a evidência por listagem e a conferência do título ficam de fora e são relatadas.
3. **Sonda:** 5 consultas CDX. Com 3 ou mais falhas, a coleta não começa (código 4).
4. **E1, a própria notícia:** consulta CDX da URL (e da URL final, se for diferente), só capturas com status 200, as 5 mais antigas. Vale a mais antiga.
5. **D5, título (só descrição):** a captura mais antiga de E1 é baixada no modo original (`id_`), e o script verifica se o título que extraímos aparece nela.
6. **E2, listagens:** só quando E1 não dá evidência até 7 dias. Consulta CDX da página de listagem da fonte na configuração v5 (quando existe) e da página inicial, de 1 dia antes a 7 dias depois da data declarada, uma captura por dia. Lê no máximo 3 capturas por notícia, a listagem primeiro, e verifica se o endereço da notícia está entre os links.
7. **Rede:** 1 pedido a cada 5 s; limite de 30 s; 2 tentativas por pedido; uma resposta 429 faz uma pausa de 10 min, e a segunda encerra a rodada; 5 falhas seguidas encerram a rodada. O user-agent é o da coleta, com o contato da configuração.
8. **Avaliação (D4):** confirma (T − D ≤ 7 dias), tardia (> 7 dias), sem evidência ou incompleta (algum pedido falhou e não houve evidência). O critério usa confirma ÷ (confirma + tardia). Saem também, só como descrição: pior caso, estimativa ponderada por fonte × ano, notícias sem data de atualização, marca "anterior" (evidência mais de 1 dia antes da data declarada), origem da evidência e resultado da conferência do título.

**Detalhes de implementação que a proposta não fixava (explicados na entrega):**
- **E2 lê no máximo 3 capturas por notícia** (somando listagem e página inicial), para manter o volume perto do previsto.
- **robots.txt do Wayback respeitado,** como a coleta dos portais (E7a).
- **Notícias incompletas:** ficam fora do denominador, como as sem evidência, e contam como falha no pior caso. Com mais de 10 (5%), o resultado não é gravado: é preciso rodar `coletar` de novo.

## Onde fica cada coisa

| Pasta | Conteúdo | Espelho? |
|---|---|---|
| `staging/cd07b_vn3_amostra/` | amostra (URL, fonte, ano, data), alocação, manifesto | sim |
| `staging/cd07b_vn3_cache/` | respostas do Wayback (inclui páginas baixadas: D2) | não; só `coleta_resultado.csv` e `coleta_estado.json` |
| `registry/cd07b_vn3_v1/` | tabela por notícia, por fonte, resumo e manifesto (sem texto) | sim |
