# Registro metodológico para o artigo — Parte 5: diagnóstico r4 e lista final da CD07b-A (desde 27/11/2026)

- **Atualizado em:** 27/11/2026, 23h10 (N8aa: prévia da 1.0.3; N8ab: `--write` do r4; N8ac: revisão 1.0.4 e regras da lista final; N8ad: prévia da 1.0.4 e regra F7, aprovada às 23h07).
- **Relação com as outras partes:** a Parte 1 (`REGISTRO_METODOLOGICO_ARTIGO.md`) cobre o FNET (CD01–CD06); a Parte 2 (`REGISTRO_METODOLOGICO_ARTIGO_P2_NOTICIAS.md`), a frente de notícias até 19/11 e as pendências da frente (N9); a Parte 3 (`REGISTRO_METODOLOGICO_ARTIGO_P3_CD07b_PORTAIS.md`), a coleta nos portais (CD07b, N8h a N8m); a Parte 4 (`REGISTRO_METODOLOGICO_ARTIGO_P4_CD07b_A_DESCOBERTA.md`), a proposta CD07b-A, as molduras, a triagem e as revisões 1.0.0 a 1.0.3 do diagnóstico r4 (N8n a N8z). Esta Parte 5 continua a Parte 4, com a numeração mantida: prévia da 1.0.3, `--write` do r4, revisões seguintes e lista final. Foi separada da Parte 4 em 27/11, às 23h05, porque a Parte 4 ficou grande demais para ser lida inteira de uma vez. As cinco partes seguem as mesmas regras de governança (seção 1 da Parte 1).
- **Bibliografia:** a mesma das Partes 2 a 4, `referencias_corpus_textual_p2.bib`. Em LaTeX: `\bibliography{referencias_corpus_textual,referencias_corpus_textual_p2}`.
- **Citações:** no formato `[chave]`.

---

## N8aa. Prévia da revisão 1.0.3 (27/11/2026, 18h33)

A numeração continua depois de N8z como N8aa, N8ab e assim por diante, porque N9 já é usado na Parte 2.

**No WSL:** os sha256 conferem; self-test com 109 verificações; a 1.0.2 foi para `archive/CD07bA_R4_R102_20261127/`. A prévia fez 73 pedidos em 0,06 h. O log fica no espelho, em `cd07b_A_diag_r4_103/previa103_<data>.txt`.

**Resultados:**
- **fiis.com.br:**
  - tipos consultados: post, article, news e gestora. "news" vem antes de "gestora" (R12), e os web stories ficaram de fora;
  - C2 `sim_por_noticias` (R11): as 3 páginas abertas não têm paywall e trazem a data;
  - C7 "sim", com 10.802 pela amostra.
  - **Limitação:** artigos de FII com nome curto, como `/artigos/riscos-dos-fiis/` (2 hífens), não contam pelo R1. A contagem é conservadora.
- **investidor10.com.br:** o R9 funcionou.
  - Contam 1.143 URLs de FII com sinal editorial; os exemplos sorteados estão todos em `/noticias/`. Ficam de fora 409 sem sinal editorial (rankings e fichas de fundos de investimento) e 995 que não são notícia.
  - A estimativa é de 1.381, com 19 dos 23 arquivos do sitemap na amostra. C2 `sim_por_noticias`, com a data das notícias no JSON-LD.
  - A notícia datada mais antiga na janela é de 14/05/2026. Como o sitemap não traz datas, a profundidade do histórico fica para a lista final.
- **valor.globo.com:** "indeterminado", sem API, sitemap nem seção. Vai à decisão do usuário.
- **sunoresearch.com.br:** `nao_redireciona_para_outra_pagina` nas 2 URLs de evidência.

**Conclusão:** nenhum problema novo. Pelo combinado na N8z, segue o `--write` dos 117, com estimativa de 0,6 h.

**Situação:** aguardando o usuário rodar o `--write` no WSL e copiar as tabelas para o espelho.

## N8ab. `--write` do diagnóstico r4, revisão 1.0.3 (27/11/2026, 21h50 a 22h35)

**Execução:**
- **WSL:** de 00h50 a 01h35 UTC do dia 28/11; 117 hosts em 108 grupos; 1.593 pedidos; 0,80 h.
- **Publicação:** em `diagnosticos/cd07b_r4_v1/`, com 119 arquivos (manifesto sha256 4bba66b9…, com 109 WARC) e todos os sha256 conferidos no WSL. Os 9 arquivos copiados para o espelho (`registros/2026-11-27/cd07b_r4_v1/`) foram conferidos de novo aqui.
- **Log:** `write103_20261127_2150.txt`.

**Resultado provisório (regras da N8u a N8z):**
- **Parados no robots.txt:** 31 hosts.
  - Recusa: 13. São 11 com 403 (einvestidor, estadao, imoveis.estadao, economia.uol, conteudos.xpi, itau, master.clear, oespecialista.safra, riconnect.rico, cmcapital, willianrdg) e 2 com erro 5xx do Cloudflare (parmais 522, rodrigocolombo 526).
  - Host inacessível: 18. Foram 15 por `URLError` e 3 por `TimeoutError` (analisa.genialinvestimentos, blog.genialinvestimentos, necton).
- **Caminhos bloqueados pelo robots.txt:** spacemoney (C5 "nao").
- **Redirecionam para outro domínio:** 6.
  - 1bilhao → wa.me;
  - mercadonews → concursosmaster;
  - osmelhoresinvestimentos → raioxpreditivoacademy;
  - tc.com.br → traders.com.br;
  - sunoresearch → suno;
  - valor.com.br → valor.globo.com.
- **Erro interno:** 1 (fiifacil.com.br, `UnicodeEncodeError`). Um endereço com "ç" foi pedido sem codificação, e o diagnóstico do host parou depois de 11 pedidos. É falha do script.
- **Passam provisoriamente em C2, C5 e C7:** 23 hosts.
- **C7:** "indeterminado" em 23 e "nao" em 38.

**Problemas achados na conferência dos resultados:**
- **istoedinheiro.com.br:** C7 "sim" com 962.475 itens, valor impossível.
  - Os 20 títulos "de FII" são de outros assuntos (Macron, Timemania, Ibovespa), e todos têm data fora da janela, alguns de 27/11/2026.
  - A API devolveu todos os posts e ignorou os filtros de tag e de data.
  - É o único caso: no fundsexplorer, os 2 itens fora da janela (de 101) estão na borda do fuso horário.
- **investidor10.com.br:** o sitemap (`/sitemap.xml`) respondeu 200 na prévia das 18h29 e 404 no `--write`, cerca de 4 h depois. O site é instável para o coletor, e o C7 saiu "indeterminado".
- **valor.com.br:** a sondagem deu `nao_redireciona_para_outra_pagina`, mas o destino é o mesmo artigo, `valor.globo.com/empresas/noticia/2013/10/31/<mesmo nome>.ghtml`. A comparação do R5 não descontava a extensão `.ghtml`.
  - O rótulo automático está errado: o histórico de 2013–2014 do Valor está no valor.globo.com.

**Situação:** proposta de revisão 1.0.4 e de regras para a lista final enviada ao usuário.

## N8ac. Revisão 1.0.4 e regras da lista final aprovadas; script entregue (27/11/2026, 22h40)

**Aprovação:** "ok" às 22h40, da proposta feita na conversa depois do `--write` (N8ab). Ela tem duas partes.

**Parte 1, mudanças no script (revisão 1.0.4):**
- **F1:** endereços com acento ou "ç" são convertidos para a forma só com ASCII antes de cada pedido. É a conversão de IRI para URI da RFC 3987, seção 3.1 [rfc3987_iri].
- **F2:** antes do robots.txt, o script consulta o DNS, para separar site extinto ("host_inexistente") de falha temporária ("host_inacessivel").
- **F3:** repetição só dos 19 hosts que falharam por motivo técnico, publicada numa pasta nova.
  - **Regra da repetição:** só entram os hosts com falha técnica (`host_inacessivel` ou erro interno), nunca um host com resultado ruim.
  - Para esses hosts, o resultado da repetição substitui o do v1, e o v1 fica guardado sem mudança.

**Parte 2, regras da lista final**, aplicadas no passo 6 sem mudar o script:
- **F4:** uma contagem da API não vale se mais da metade dos itens com data estiver fora da janela, ou se o total passar de 3 vezes a soma das contagens dos termos de FII. É o caso do istoedinheiro.com.br (N8ab).
- **F5:** no domínio antigo, o redirecionamento leva ao mesmo artigo quando só a extensão muda. É o caso do valor.com.br, com `.ghtml`.
- **F6:** quando o C7 vem de estimativa, os 30 endereços sorteados (R10) são conferidos à mão.
  - A contagem só vale se pelo menos 24 dos 30 (80%) forem notícia ou análise de FII; se não, o C7 fica "indeterminado".
  - O limite de 80% é escolha de projeto.
- **investidor10.com.br:** "indeterminado", com as evidências da prévia (sitemap 200) e do `--write` (sitemap 404) levadas ao usuário.

**Como a 1.0.4 implementa as mudanças:**
- **F1:**
  - O caminho, a consulta e o fragmento vão em UTF-8 com `%XX`.
  - O nome do host vai em IDNA, pelo codec `idna` do Python, que segue a IDNA2003 [rfc3490_idna]. A norma foi substituída pela IDNA2008 (RFC 5890 e 5891), mas isso não tem efeito aqui, porque os 117 hosts têm nome em ASCII.
  - Um endereço já em ASCII sai igual, e os `%XX` que já existem são mantidos.
  - A conversão vale para todo pedido: robots.txt, páginas, API, sitemaps, sondagem dos domínios antigos e redirecionamentos, porque o coletor segue os redirecionamentos chamando a mesma função de pedido.
  - **Registro:** no WARC e nas tabelas, o endereço fica na forma IRI, com acento, em UTF-8. O pedido enviado usou a forma URI correspondente, e a conversão é determinística. O coletor da CD07b 1.0.1, que grava o WARC, não foi alterado.
- **F2:**
  - A consulta usa `socket.getaddrinfo`, primeiro no host e, se falhar, no `www.` do host.
  - A coluna nova `dns` guarda o resultado: "ok", "ok_www" ou "falha:" com o erro. A prévia e a linha de progresso também mostram o resultado.
  - O robots.txt continua sendo pedido, como antes.
  - C5: falha de rede no robots.txt com DNS em falha dá "host_inexistente"; com DNS ok, dá "host_inacessivel".
  - A consulta ao DNS não é pedido ao site, por isso não entra no intervalo de 6 s nem no limite de 60 pedidos.
  - **Limitação:** o DNS é o do momento da execução, e uma falha do resolvedor pode passar por site extinto.
- **F3:**
  - O `--write` aceita `--hosts` só com um `--output-dir` diferente de `diagnosticos/cd07b_r4_v1`. Na pasta do v1, o script para antes de qualquer pedido.
  - O manifesto guarda o modo (`repeticao_parcial` ou `completo`) e a lista dos hosts.
  - A sondagem dos domínios antigos roda só para os hosts da repetição. O exame.abril.com.br está entre eles, então as 2 URLs de evidência dele são pedidas de novo.

**Os 19 hosts**, conferidos aqui na tabela de hosts do v1 (`C5 = host_inacessivel` em 18 e erro interno em 1, de 117): analisa.genialinvestimentos.com.br, ativonabolsa.com.br, blog.genialinvestimentos.com.br, comoinvestir.thecap.com.br, diversificainvestimentos.com.br, ehtrend.com.br, exame.abril.com.br, fiifacil.com.br, hubinvestor.com.br, investidordefuturo.com.br, investimentosnapratica.com.br, investplus.com.br, lucandonabolsa.com.br, maisumextra.com.br, marketinsider.com.br, milionarioz.com.br, necton.com.br, ticker11.com.br e tlon.com.br. São 18 grupos.

**Entrega:** espelho `registros/2026-11-27/cd07b_A_diag_r4_104/`, com `SHA256SUMS`:
- `diag_candidatos_cd07b_r4.py`, revisão 1.0.4, sha256 afec14ea…, 2.211 linhas;
- `INSTRUCOES_CD07b_r4_104.md`.

**Ordem das instruções:**
- A instalação confere o sha256 da 1.0.3 antes de copiar a 1.0.4, e a 1.0.3 vai para `archive/CD07bA_R4_R103_20261127/`.
- Depois vem uma prévia em 3 dos 19 hosts, um de cada tipo de falha: fiifacil.com.br (erro do "ç"), analisa.genialinvestimentos.com.br (tempo esgotado) e ticker11.com.br (`URLError`).
- Depois que o Claude conferir a prévia, roda a repetição dos 19 em `diagnosticos/cd07b_r4_v1_repeticao/`. A cópia para o espelho vai sem o WARC.

**Testes:**
- **Self-test:** 118 verificações no contêiner; 119 com a triagem real, aqui e na VM do usuário (Python 3.10.12). No WSL, com o CD01, devem ser 120.
- **O site simulado agora recusa endereço fora do ASCII**, como o `http.client`. Antes ele aceitava, e por isso o self-test da 1.0.3 não pegou o erro do fiifacil.
- **Testes novos:**
  - casos da conversão: acento no caminho, na consulta e no fragmento; endereço já em ASCII; `%XX` que já existe; host com acento e porta;
  - um site parecido com o fiifacil, com sitemap e seção de endereços com acento: o diagnóstico termina sem erro interno, e as páginas são pedidas em ASCII;
  - o WARC é gravado com esses endereços;
  - um domínio antigo com acento na URL de evidência;
  - DNS simulado: um host sem DNS dá "host_inexistente"; um com DNS ok e tempo esgotado dá "host_inacessivel"; o caso em que só o `www.` resolve dá "ok_www";
  - a repetição é recusada na pasta do v1 sem nenhum pedido, e é publicada na pasta própria com o modo, a lista dos hosts e a coluna `dns`.
- **Mutação:** 12 erros postos de propósito, e o self-test falhou em todos. Os erros foram:
  - retirar a conversão no diagnóstico ou na sondagem dos domínios antigos;
  - a conversão devolver o endereço sem mudar;
  - o site simulado aceitar acento;
  - o C5 sempre "host_inacessivel" ou sempre "host_inexistente";
  - não tentar o `www.`;
  - não registrar o DNS;
  - não recusar a pasta do v1;
  - o `--write` ignorar `--hosts`;
  - o modo sempre "completo";
  - a prévia sem o DNS.

**Situação:** aguardando o usuário rodar os blocos 1 a 3 (teste, instalação e prévia em 3 hosts). A repetição dos 19 vem depois que o Claude olhar a prévia. Em seguida, o passo 6: a lista final, com as regras F4 a F6, para o "ok" do usuário.

## N8ad. Instalação e prévia da revisão 1.0.4 (27/11/2026, 22h55)

**No WSL:**
- os sha256 conferem;
- self-test com 120 verificações (log `selftest_104.txt` no espelho, conferido aqui);
- a 1.0.3 foi para `archive/CD07bA_R4_R103_20261127/`;
- a prévia rodou em 3 hosts, com 24 pedidos em 0,11 h, e não gravou nada. Log: `cd07b_A_diag_r4_104/previa104_20261127_2255.txt`.

**Resultados:**
- **fiifacil.com.br (F1):**
  - DNS ok; o diagnóstico foi até o fim, sem erro interno, em 12 pedidos;
  - endereços com acento foram contados no sitemap e abertos como notícia, como `/post/deva11-e-queda-dos-preços-pré-emissão` (status 200);
  - **sitemap:** foram lidos os 2 arquivos de posts. Os outros 2 arquivos ficaram de fora pela regra do r4, que não lê os de páginas e categorias. Nos 2 lidos havia 230 URLs: 74 notícias de FII com sinal editorial e 21 de FII que não são notícia. A contagem é exata;
  - C2 `sim_por_noticias`: as 3 notícias abertas não têm paywall e trazem a data em `article:published_time`;
  - C5 "sim"; C7 "nao" (74, abaixo de 100). A notícia mais antiga na janela é de 24/04/2021.
- **ticker11.com.br (F2):** o DNS falhou no host e no `www.`, com `gaierror -3`. C5: "host_inexistente".
  - **Achado:** o código −3 é `EAI_AGAIN`, falha temporária na resolução, e não `EAI_NONAME` (−2), nome inexistente. Os códigos foram conferidos no Python (glibc): −2, −3 e −4 são `EAI_NONAME`, `EAI_AGAIN` e `EAI_FAIL`.
  - Nos outros 2 hosts da mesma prévia o DNS respondeu. O problema é do domínio, por exemplo servidores de nome que não respondem, mas isso não prova que o nome deixou de existir.
  - A 1.0.4 dá "host_inexistente" a qualquer falha de DNS. A coluna `dns` guarda o código, então dá para separar os casos depois, sem mudar o script.
- **analisa.genialinvestimentos.com.br (F2):**
  - DNS ok;
  - o robots.txt não respondeu em https nem em http: 6 pedidos em 6,5 min, por tempo esgotado;
  - C5 "host_inacessivel". A falha do v1 se repetiu cerca de 4 h depois.

**Proposta F7, para o relato da lista final, feita na conversa:**
- "host_inexistente" fica só para o erro `EAI_NONAME` (−2);
- os erros `EAI_AGAIN` (−3) e `EAI_FAIL` (−4) passam a "dns_sem_resposta".

Nos dois casos o host sai por C5, então a lista não muda. Muda só o motivo da exclusão no diagrama de fluxo.

**Conclusão:** F1 e F2 funcionaram, e não apareceu problema novo no script. Segue a repetição dos 19 hosts (F3), que não depende da F7.

**F7 aprovada:** "ok" às 23h07 (27/11), com a frase do Claude "O site sai pelo C5 nos dois casos, então a lista não muda. Muda só o motivo da exclusão escrito no diagrama de fluxo." Vale no passo 6, junto com F4 a F6.

**Situação:** o usuário encerrou por hoje (23h07). Amanhã ele roda a repetição dos 19 hosts e a cópia para o espelho, e traz a saída. Depois vem o passo 6: juntar o v1 com a repetição, aplicar F4 a F7, conferir as amostras e montar a lista final para o "ok".
