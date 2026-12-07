# Proposta — coleta das evidências de data para todo o escopo principal (`cd07b_datas.py` 1.0.0), versão 1

- **Data:** 02/12/2026, 07h50.
- **Situação:** **aprovada com "U1 e B ok"** às 09h13 de 02/12 (registro P12, N8cf). **B = só a E1:** os trechos sobre a E2 abaixo não valem; a E2 fica fora, como desvio registrado. Entrega: `registros/2026-12-02/cd07b_datas_v100/`.
- **Origem:** "ok V1a, V2a e V3a" às 07h46 de 02/12 (registro P12, N8ce; proposta `claude/proposta_cd07b_vn3_datacao_v1.md`). A V1a manda datar a análise principal pela evidência independente. A V3a manda coletar a E1 por prefixo e a E2 só quando a E1 não confirma, com as regras da V-N3'.

## 1. O que o script faz

**População:** as 37.601 notícias do escopo principal da `cd07b_textos_v5`. Os escopos secundário e vídeo ficam fora, porque não entram na análise principal.

**E1, primeira captura da própria notícia** [waybackcdx_doc]:
- **modo prefixo:** uma consulta à CDX por prefixo (`matchType=prefix`, `collapse=urlkey`, `filter=statuscode:200`), paginada. Ela devolve a primeira captura de cada endereço sob o prefixo;
- **modo exato:** uma consulta por notícia, como na V-N3' (endereço e endereço final, só status 200);
- **escolha do modo, por regra fixada antes:**
  - os candidatos a prefixo são os 37 grupos host + primeira pasta com pelo menos 20 notícias, que cobrem 29.798 notícias. Para os sites com o nome da notícia direto na raiz (moneytimes, acionista, nordesteinvesting, capitalist e outros, 7.803 notícias), o candidato é o site inteiro;
  - a sonda pergunta à CDX o número de páginas de cada candidato (`showNumPages`, cerca de 30 pedidos);
  - usa o prefixo quando cada página cobre pelo menos 20 notícias do grupo; senão, usa o modo exato;
  - a regra só muda o número de pedidos, não o resultado. A conferência do item 3 garante isso;
- **correspondência:** cada linha da CDX é ligada à notícia pelo mesmo endereço normalizado da V-N3' (host sem `www`, caminho sem barra final). Linhas com parâmetros no endereço (`?`) ficam de fora, como no modo exato.

**E2, a notícia na listagem ou na página inicial** (só quando a E1 não confirma):
- **mesmas regras da V-N3':**
  - capturas de D − 1 a D + 7, uma por dia;
  - a listagem da configuração v5 antes da página inicial;
  - no máximo 3 capturas lidas por notícia;
  - procura o endereço da notícia entre os links;
- **diferença só de execução:** a lista de capturas por dia sai de uma consulta por página e por site para o período todo, e não de uma por notícia. A escolha das 3 capturas de cada notícia é refeita no computador, com o mesmo resultado. Cada captura baixada fica no cache e serve a todas as notícias que a usam;
- **sem a conferência do título:** na V-N3' ela era só descritiva, e no corpus inteiro pediria um download por notícia.

**Rede, igual à V-N3':**
- 1 pedido a cada 5 s;
- tempo-limite de 30 s, e de 120 s para as páginas de prefixo, que são maiores;
- 2 tentativas por pedido;
- um 429 faz pausa de 10 min; o segundo 429 encerra a rodada;
- 5 falhas seguidas encerram a rodada;
- robots.txt do Wayback lido a cada rodada;
- cache por pedido no WSL, com retomada sem repetir pedidos. O cache da V-N3' é lido, sem ser alterado;
- barra única de progresso;
- vai pelo roteador do celular, como na V-N3'.

**Prévia (`sondar`, sem `--write`):**
- robots.txt, sonda de prefixos e listas de capturas da E2;
- estimativa de pedidos, tempo e **megabytes** (a CDX informa o tamanho de cada captura). O tamanho importa por causa do plano de dados do celular;
- nada é gravado além do cache das consultas.

**Saída** (`registry/cd07b_datas_v1`, com manifesto; cópia sem texto no espelho):
- uma linha por notícia: URL, fonte, D, origem de D (API ou JSON-LD), T da E1, T da E2 e a origem dela, T, origem de T, classe (confirma, tardia, sem evidência, incompleta), `available_at_evidencia` = T + 7 dias, `available_at_declarada` = D + 7 dias e a marca de atualizada (decisão U);
- resumo por fonte e por ano, no mesmo formato da V-N3'.

## 2. Decisão U — "notícia atualizada" na sensibilidade pré-registrada

O pré-registro (CD07b v2, seção 5) prevê uma sensibilidade "sem as notícias com marca 'atualizado em'", porque o texto guardado pode ser uma versão posterior à da publicação [croushore2001realtime]. A marca nunca foi definida. Nos metadados v4 do principal:
- 78,1% têm data de atualização, quase sempre a `modified` do WordPress;
- 17,2% foram atualizadas mais de 1 h depois da publicação;
- 8,6% mais de 24 h depois;
- 3,9% mais de 30 dias depois.

Opções:
- **U1 (recomendada):** atualizada = data de atualização mais de 24 h depois da publicação (3.226 notícias). Ajustes do mesmo dia, como correção de digitação, não contam.
- **U2:** qualquer data de atualização (78%). Na prática, a sensibilidade quase não teria notícias.
- **U3:** só a marca visível "atualizado em" no texto da página. Pediria uma nova extração dos WARC, e o critério varia de site para site.

A definição é fixada agora, antes da coleta e antes de qualquer análise de retorno.

## 3. Testes e conferência

**No container do Claude:**
- self-test com um Wayback simulado: prefixo e exato com o mesmo resultado, paginação, `collapse`, endereços com `?`, E2 igual à função da V-N3' em casos sorteados, 429, falhas, retomada e D2 nas saídas;
- mutações;
- ensaio do roteiro num projeto falso.

**Conferência no WSL, antes de gravar:** a coleta refaz as notícias da amostra da V-N3' que estão no principal da v5 (191 de 200; capitalizo e daytradebrasil saíram). Para cada uma, T da E1, T da E2 e a classe têm de ser iguais aos gravados em `registry/cd07b_vn3_v1`. Se alguma diferir, o script para sem gravar e lista as diferenças.

## 4. Volume e tempo (a prévia dá os números certos)

- **E1:** cerca de 30 pedidos de sonda, mais as páginas de prefixo e as consultas exatas que sobrarem. Se os sites de raiz ficarem no modo exato, são cerca de 7.800 pedidos, cerca de 11 h.
- **E2:** até cerca de 14,5 mil capturas (pares fonte × dia), cerca de 20 h no pior caso. Deve ser menos, porque a E2 só entra quando a E1 não confirma, e muitos dias não têm captura.
- **Sessões:** várias, pelo celular. A rodada pode ser interrompida e continuada.

## 5. Fundamento

- **Information Sciences:** nada sobre coleta de evidência de data em arquivos da web (buscas de 02/12).
- **Elsevier:** [croushore2001realtime] (a versão guardada de um dado pode não ser a disponível na época).
- **Outros:** [waybackcdx_doc] (consulta por prefixo, `collapse` e paginação da CDX); [olston2010crawling] (ritmo e retomada da coleta).
- **Preprints:** nenhum.
- **Bibliografia:** nenhuma entrada nova.

## 6. Depois do "ok"

1. Script, roteiro e testes.
2. Você roda `instalar` e `sondar` e me manda a tela da prévia.
3. `coletar` em sessões pelo celular. A conferência com a V-N3' vem antes de gravar.
