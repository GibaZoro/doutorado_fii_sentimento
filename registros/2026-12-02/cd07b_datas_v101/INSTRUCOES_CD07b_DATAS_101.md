# CD07b — evidência de data para todo o escopo principal (`cd07b_datas.py` 1.0.1)

**Decisões:**
- "ok V1a, V2a e V3a" (02/12/2026, 07h46);
- "U1 e B ok" (02/12/2026, 09h13): só a E1, sem a E2, como desvio registrado; "atualizada" quer dizer atualizada mais de 24 h depois da publicação;
- "ok O1" (02/12/2026, 17h20): prévia curta e nova regra do modo.

**O que mudou da 1.0.0 para a 1.0.1:**
- A prévia faz só 3 pedidos, cerca de 1 min: robots.txt, a sonda de `fiis.com.br/noticias/` e a página 0 dela. Ela mede o tempo de resposta e o tamanho reais.
- A sonda dos 48 prefixos foi para dentro da coleta. Ela mostra uma linha por prefixo e a barra, e as respostas ficam no cache.
- **Regra do modo:** o script usa o prefixo sempre que o número de páginas não passa do número de notícias do grupo. Na 1.0.0 cada página tinha de cobrir 20 notícias. Isso evita que moneytimes e acionista caiam em milhares de consultas individuais. O resultado não muda.
- A sonda espera no máximo 60 s por resposta.
- O `instalar` guarda a 1.0.0 em `archive/CD07b_DATAS_R100_<data>/`.

Propostas: `claude/proposta_cd07b_vn3_datacao_v1.md` e `claude/proposta_cd07b_datas_impl_v1.md`.

## O que faz

Para cada uma das 37.601 notícias do escopo principal da `cd07b_textos_v5`, o script busca no Wayback a captura mais antiga da própria notícia com status 200 (E1). É a mesma busca da V-N3', agora sem a página inicial (E2).

**Como busca:**
- **por prefixo:** uma consulta paginada por pasta do site (por exemplo `fiis.com.br/noticias/`) ou pelo site inteiro, nos sites com a notícia na raiz. Ela traz as capturas de milhares de notícias de uma vez;
- **exata:** uma consulta por notícia, igual à da V-N3';
- **escolha:** uma sonda conta as páginas de cada prefixo. O script usa o prefixo quando o número de páginas não passa do número de notícias do grupo; senão, usa a consulta exata. A regra só muda o número de pedidos, não o resultado.

**Classes:**
- **confirma:** a captura veio até 7 dias depois da data declarada;
- **tardia:** veio mais de 7 dias depois;
- **sem evidência:** não há captura;
- **incompleta:** um pedido falhou.

A análise principal usa as notícias "confirma" e "tardia", com `available_at_evidencia` = data da captura + 7 dias.

**Conferência antes de gravar:** as notícias da amostra da V-N3' que estão no principal da v5 (191) têm de ter a mesma E1 gravada na V-N3'. Se alguma for diferente, o `avaliar` para sem gravar e lista as diferenças. Há uma exceção: o índice paginado do Wayback pode estar alguns dias atrasado. Uma captura da V-N3' posterior ao horizonte desse índice é só listada; não reprova.

**D2:** o script não lê títulos nem textos. As saídas e o espelho têm só URL, datas, contagens e marcas.

## Como rodar (no WSL, com o notebook no roteador do celular)

```bash
cd ~/projetos/Doutorado_Gilberto
E="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-02/cd07b_datas_v101"
bash "$E/rodar_cd07b_datas.sh" instalar
bash "$E/rodar_cd07b_datas.sh" coletar
```

**Sobre o `coletar`:**
- **Prévia (cerca de 1 min):** robots.txt, uma sonda e uma página de teste. Mostra o tempo de resposta do Wayback, o tamanho de uma página (para estimar os megabytes do celular) e as estimativas da sonda e das consultas individuais.
- **Me mande a tela da prévia antes de digitar SIM.**
- **Depois do SIM:** a coleta roda em segundo plano, com a barra. Primeiro vem a sonda dos 48 prefixos (cerca de 10 min se o Wayback responder em 10 s), depois as páginas e as consultas individuais, com o tempo restante. Pode fechar o terminal; mantenha o notebook ligado e no celular.
- **Comandos de apoio:** `acompanhar` mostra a barra de novo. `parar` interrompe. Rodar `coletar` de novo continua do ponto em que parou, sem repetir pedidos.

Quando a coleta terminar:

```bash
bash "$E/rodar_cd07b_datas.sh" avaliar
```

O `avaliar` mostra a prévia com as classes por fonte e a conferência com a V-N3'. **Me mande essa tela antes de digitar SIM.** Depois do SIM, grava `registry/cd07b_datas_v1` e copia as tabelas sem texto para o espelho (`cd07b_datas/`).

**Paradas:**
- dois 429 do Wayback (excesso de pedidos) ou 5 falhas seguidas encerram a rodada. Espere e rode `coletar` de novo;
- o `avaliar` não grava com mais de 20 notícias incompletas nem com diferença na conferência.

## Testes (no container do Claude, com um Wayback simulado)

| Teste | Resultado |
|---|---|
| self-test | 51 de 51 (`testes/selftest_datas.txt`) |
| mutações no script | 26 de 26 pegas (`testes/mutacoes_datas.txt`) |
| ensaio do roteiro num projeto falso, com a instalação sobre a 1.0.0 | 18 de 18 (`testes/ensaio_datas.txt`) |
| mutações no roteiro | 7 de 7 pegas (`testes/mutacoes_roteiro_datas.txt`) |

O que o self-test cobre:
- prefixo e exato dão o mesmo resultado em todas as notícias;
- capturas com status diferente de 200, versões com parâmetros, endereço final, paginação, servidor sem paginação, gzip;
- 429 e falhas seguidas;
- retomada pelo cache e SIGTERM;
- página com erro, que deixa o grupo incompleto sem guardar o erro no cache;
- conferência com a V-N3', com o caso do horizonte do índice;
- U1 e não sobrescrever.
