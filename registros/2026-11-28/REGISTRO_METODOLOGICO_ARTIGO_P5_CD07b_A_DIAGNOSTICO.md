# Registro metodológico para o artigo — Parte 5: diagnóstico r4 e lista final da CD07b-A (desde 27/11/2026)

- **Atualizado em:** 28/11/2026, 12h05 (N8aa: prévia da 1.0.3; N8ab: `--write` do r4; N8ac: revisão 1.0.4 e regras da lista final; N8ad: prévia da 1.0.4 e regra F7, aprovada às 23h07; N8ae: repetição dos 19 hosts e lista final provisória; N8af: E1 aprovada, lista v1 congelada e proposta da revisão 1.1.0 do coletor; N8ag: revisão 1.1.0 aprovada e entregue; N8ah: prévia da 1.1.0; N8ai: diagnóstico complementar entregue; N8aj: índice v2). **Continua na Parte 6** (`REGISTRO_METODOLOGICO_ARTIGO_P6_CD07b_A_LISTA_V1_1.md`, desde N8ak), separada em 28/11, às 12h05, porque esta parte ficou grande demais para ser lida inteira de uma vez.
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

## N8ae. Repetição dos 19 hosts e lista final provisória (28/11/2026)

**Repetição (F3), rodada pelo usuário no WSL em 28/11, às 9h26:**
- 19 hosts em 18 grupos, 123 pedidos, 0,22 h;
- publicada em `diagnosticos/cd07b_r4_v1_repeticao/`, com 29 arquivos e manifesto (sha256 025432b4…) em modo `repeticao_parcial`;
- os sha256 conferem no WSL; os 9 arquivos copiados para o espelho (`registros/2026-11-27/cd07b_r4_v1_repeticao/`) foram conferidos de novo aqui;
- log: `write104_repeticao_20261128_0926.txt`.

**Resultado da repetição:** nenhum dos 19 passou.
- DNS:
  - nome inexistente (−2): 9;
  - nome sem endereço (−5, `EAI_NODATA`): 4 (ehtrend, exame.abril, investimentosnapratica, marketinsider);
  - sem resposta (−3): 1 (ticker11).
- DNS ok, mas o site não respondeu: 4 (tlon, analisa.genialinvestimentos, blog.genialinvestimentos, necton).
- fiifacil.com.br: diagnóstico completo, C7 "nao" (74).
- exame.abril.com.br: as 2 URLs de evidência ficaram "indeterminado", porque o host não tem endereço. O histórico antigo da Exame só pode ser conferido pelo exame.com.

**Lista final provisória:** `registros/2026-11-28/cd07b_A_lista_provisoria_v1/`, com `SHA256SUMS`. No Projeto: `claude/lista_provisoria_cd07b_a_v1.md`.
- **Junção:** v1 (1.0.3) com a repetição (1.0.4) nos 19 hosts, pela F3.
- **Resultado dos 117:**
  - incluídos: 19;
  - indeterminados: 22;
  - excluídos: 76. São 32 por C5, 3 por C1 (o domínio passou a outro site), 1 duplicado (sunoresearch → Suno), 1 por C2 (br.advfn, 403) e 39 por C7.
- **Regras:**
  - **F4:** só o istoedinheiro (10 de 10 itens datados fora da janela; 962.475 itens).
  - **F5:** o valor.com.br segue a decisão do valor.globo.com.
  - **F6:** aplicada por método e por tipo de post. 342 endereços foram julgados pelo Claude, pelo endereço e pelo título (`cd07b_A_F6_conferencia_v1.csv`).
    - Leitura proposta: conteúdo educativo e páginas de dados (cotação, ficha, oferta, lista de segmento) não contam.
    - Ela não muda inclusões, só as contagens: fiis.com.br 10.655 (só "news"), fundsexplorer 1.338 (só "news"), investnews 689 (só "post").
    - Para estimativas com poucos itens, a lista informa o intervalo de 95% de Wilson. É só informação, não regra.
  - **F7:** aplicada.
  - **C3 nos hosts lidos pelo sitemap:** conferido pelos endereços, porque o sitemap não traz títulos.
  - **C5 "parcial":** empiricus e monitordomercado vetam a API do WordPress, mas a listagem pelo sitemap é permitida. Passam.
- **Os 19 incluídos:** fiis.com.br, daytradebrasil, monitordomercado, fundsexplorer, orionresearch, capitalizo, investnews, nordesteinvesting, exame.com, empiricus, nordinvestimentos, bpmoney, clubefiinews, mercadohoje.uai, borainvestir.b3, guiadoinvestidor, capitalist, forbes e neofeed.
  - As observações por veículo estão na lista.
  - Só a exame.com tem itens de 2010 a 2017.
- **Os 22 indeterminados**, em 6 grupos:
  - I1, sem contagem: 12. Entre eles Valor, Folha, Estadão, Bloomberg Línea e Valor Investe;
  - I2, estimativa entre 100 e 199: 3;
  - I3, contagem inválida ou fraca: 3;
  - I4, volume claro, mas C2 e C6 não verificados: acionista e statusinvest;
  - I5, tc.com.br → traders.com.br: 1;
  - I6, trademarketbrasil, com amostra pequena: 1.

**Decisões pedidas ao usuário:**
- **D1a (recomendada):** diagnóstico complementar só dos 22, com regras fixadas antes:
  - sitemaps aninhados até 2 níveis e uma lista fixa de nomes de sitemap;
  - contagem exata pela API quando couber;
  - amostra até 30 itens de FII;
  - 3 notícias abertas no acionista e no statusinvest;
  - diagnóstico do traders.com.br;
  - até 200 pedidos por host;
  - quem continuar sem contagem sai por C6 e entra no fluxo como "não recuperado".
- **D1b:** excluir os 22 agora.
- **D1c:** decidir um a um.
- **F8:** o código −5 passa a "dns_sem_endereco".
- **A leitura da F6** descrita acima.

**Fundamento da D1a:**
- Nível Information Sciences: nada achado (busca de 28/11).
- Nível Elsevier: [page2021prisma], que pede que o fluxo mostre os registros buscados e não recuperados.
- Outros:
  - [cochrane_handbook_v51]: o estudo cuja inclusão não pode ser decidida sem mais informação fica como "aguardando avaliação";
  - [cochrane_mecir], padrão C40: não excluir só pela forma como os dados foram relatados;
  - [schonfeld2009sitemaps]: sitemap e rastreamento por links se complementam.
- Preprints: nenhum.

**Limitações registradas:**
- recusas do robots.txt por portais grandes;
- tags de FII que cobrem itens só de passagem;
- contagem conservadora pelo R1;
- histórico da Suno perdido nos redirecionamentos;
- cobertura anterior a 2018 só na exame.com;
- F6 julgada por um só juiz.

**Bibliografia:** entram [schonfeld2009sitemaps], [cochrane_handbook_v51] e [cochrane_mecir]. O arquivo passa a ter 91 entradas.

**Situação:** aguardando o "ok" do usuário (D1a, F8 e a leitura da F6) ou outra escolha.

## N8af. E1 aprovada, lista v1 congelada e proposta da revisão 1.1.0 do coletor (28/11/2026)

**Pergunta do usuário (9h58):** quantas notícias já temos. Ele tem medo de muitas modificações e pouco avanço, e achava que só os 12 sem contagem e os 3 com 100 a 199 acrescentariam.

**Números apresentados** (calculados da tabela de decisões da lista provisória):
- fase 1 já coletada: 14.198 manchetes (Suno, InfoMoney e Money Times);
- os 19 incluídos: 24.278 itens de FII estimados pela C7, 44% deles do fiis.com.br; somados à fase 1, 38.476 (2,71 vezes a fase 1);
- dos 22 indeterminados, 6 têm estimativa válida: statusinvest 9.486 e acionista 3.253 (I4), trademarketbrasil 843 (I6) e os 3 do I2, com 360. Somam 13.942, mais 36,2% sobre os 38.476. São as estimativas mais frágeis:
  - a do statusinvest vem de 3 dos 31 arquivos do sitemap;
  - nenhuma notícia lida desses dois sites tinha data conferida;
- os 12 do I1: ganho desconhecido (grandes portais);
- pouco ou nada: fiibrasil.com (30), investidorinstitucional (3 notícias abertas), istoedinheiro (contagem inválida) e traders.com.br (não diagnosticado);
- limitação: são estimativas do diagnóstico, e pode haver a mesma notícia em mais de um site.

**Opções apresentadas:**
- **E1 (recomendada):**
  - congelar os 19 e começar a coleta deles;
  - os 22 ficam "aguardando classificação" e passam por uma única rodada do diagnóstico complementar, com as regras da D1a e sem correções depois;
  - quem continuar sem contagem sai como "não recuperado" (C6);
  - o que passar vira a lista v1.1.
- **E2:** rodar a D1a antes de congelar.
- **E3:** só o I1 e o I2, o que deixa de fora as duas maiores estimativas.
- **E4:** excluir os 22 agora.

**Fundamento da E1:**
- Information Sciences: nada;
- Elsevier: [page2021prisma], com os não recuperados informados no fluxo;
- outros: [cochrane_handbook_v51] e [cochrane_mecir], em que os estudos aguardando classificação são listados à parte e a revisão segue;
- preprints: nenhum.

**Aprovação (10h04):** "ok" para E1, F8 e a leitura da F6.

**Lista v1 congelada**, em `registros/2026-11-28/cd07b_descoberta_v1/`. No WSL, vai para `registry/cd07b_descoberta_v1/`.
- Arquivos (sha256 de cada um no `SHA256SUMS`):
  - `cd07b_lista_fontes_v1.yaml` (129812d5…);
  - `cd07b_decisoes_por_host_v1.csv`, com 117 linhas (d57bc0e6…);
  - `cd07b_fluxo_v1.md`, com o diagrama em Mermaid (7e39e0de…);
  - a conferência e o resumo da F6;
  - o manifesto (417b9f5c…).
- Entradas registradas no manifesto: o manifesto do r4 (4bba66b9…), o da repetição (025432b4…) e os arquivos da lista provisória.
- Contagens:
  - 19 incluir;
  - 22 aguardando_classificacao;
  - 76 excluir:
    - C5 32: robots recusado 13, robots veta 1, host_inexistente 9, dns_sem_endereco 4, dns_sem_resposta 1, host_inacessivel 4;
    - C7 39;
    - C1 3;
    - duplicado 1;
    - C2 1;
  - soma da C7 dos incluídos: 24.278.
- Fontes de notícias depois da v1: 3 + 19 = 22.
- O desenho do fluxo para o artigo sai com os números da lista v1.1.

**Proposta da revisão 1.1.0 do coletor** (`claude/proposta_cd07b_rev110_v1.md`; espelho `registros/2026-11-28/`):
- o coletor 1.0.1 já lê os 5 sites de sitemap, mas não lê várias tags, categorias nem tipos de post;
- **N1:** N1a (recomendada), tags e categorias com os ids congelados na configuração e conferidos antes da leitura; N1b, descoberta na hora;
- **N2:** N2a (recomendada), tipo de post com filtro de termo ou ticker, o mesmo predicado da C7 e da F6; N2b, todos os itens do tipo;
- **V-A4:** V-A4a (recomendada), a conferência entre coleta e diagnóstico é só relatada; V-A4b, exclusão posterior;
- saída em `registry/cd07b_indice_v2/`, só com as 19; cerca de 770 pedidos e cerca de 30 min;
- fundamento:
  - Information Sciences: nada;
  - Elsevier: [chakrabarti1999focused];
  - outros: [wp_rest_posts], [ford_corpress] e [nosek2018preregistration];
  - preprints: nenhum.

**Bibliografia:** entra [nosek2018preregistration], e a nota de [wp_rest_posts] foi atualizada (after, before, categories, tax_relation). O arquivo passa a ter 92 entradas.

**Situação:** aguardando o "ok" da revisão 1.1.0 (N1a, N2a e V-A4a). O diagnóstico complementar (D1a, já aprovado) vem depois do coletor.

## N8ag. Revisão 1.1.0 do coletor aprovada e entregue (28/11/2026, 10h15)

**Aprovação:** "ok" às 10h15 para N1a, N2a e V-A4a (`claude/proposta_cd07b_rev110_v1.md`).

**Como a 1.1.0 implementa as decisões** (os tipos da 1.0.1 não mudam):
- **Janela e ordem:** os pedidos dos tipos novos levam `after=2010-01-03T23:59:59` e `before=2026-08-11T00:00:00` (horário do site, como no r4) e vêm em ordem crescente de id. As regras de parada são as da F1a.
- **N1a, `wp_posts_termos`:**
  - os ids são os que o r4 usou nos pedidos da contagem C7 (`diag_r4_capturas.csv`). A tabela de termos do r4 tem mais termos marcados como FII do que os usados na contagem (no capitalizo, 87 tags marcadas e 17 usadas); vale o conjunto que decidiu a inclusão;
  - cada id é conferido no endpoint da taxonomia (`include`, até 100 por pedido). Id ausente ou com slug diferente fica de fora e aparece no relato;
  - há uma linha de resultado por taxonomia, para que a V-N9a valha em cada uma.
- **N2a, `wp_posts_tipo`:** entram os itens com termo de FII ou ticker no título, ou com ticker ou termo de FII no endereço. O item lido pelo tipo nunca é marcado como tema de FII.
- **V-A4:**
  - conta os itens relevantes da fonte com data na janela, mais os sem data (como no r4);
  - contagem exata: até 5% de diferença; estimativa: dentro do IC95% de Wilson, quando houver (fiis.com.br 9.963 a 11.214; fundsexplorer 1.243 a 1.422; investnews 317 a 1.480);
  - sai em `cd07b_va4_conferencia.csv`, no resumo e no manifesto. Fonte com menos de 100 fica marcada, sem reabrir a lista.

**Configuração v3** (`config/cd07b_fontes.yaml`, `versao_config: 3`):
- as 3 fontes antigas sem mudança, conferidas por comparação com a v2;
- as 19 novas, cada uma com `lista_v1` (n_c7, exata ou estimativa, IC95% quando houver):
  - 11 em `wp_posts_termos`, de 1 termo (exame, daytradebrasil) a 98 (orionresearch);
  - 3 em `wp_posts_tipo`: fiis.com.br ("news"), fundsexplorer ("news") e investnews ("posts", na API em `/inv-api/`);
  - 5 em sitemap: borainvestir (filhos de post, coluna e notícia), clubefiinews (urlset; as notícias ficam em www), nordinvestimentos (urlset do `/blog/`, sem web stories, como no R12), empiricus (filhos de post e notícia) e monitordomercado (filhos `posttype-post` e notícia).
- Os padrões de artigo foram conferidos na amostra do r4:
  - aceitam as 30 URLs contadas em 4 dos 5 sites de sitemap;
  - no nordinvestimentos, 28 de 30. As 2 de fora são web stories.
- **Observação:** no sitemap do monitordomercado há pares de arquivos com o mesmo número de entradas (20221 e 20226 com 13.692; 20211 e 20217 com 8.875), o que sugere arquivos repetidos. A estimativa do r4 (17 de 112 arquivos) pode estar inflada. O índice junta pela URL, e a V-A4 vai mostrar a diferença.

**Testes:**
- self-test com 28 verificações novas: 135 no contêiner e no VM do usuário (Python 3.10.12). No WSL, com o CD01 e o parquet, devem ser 137;
- **mutação:** 14 erros postos de propósito, e o self-test falhou em todos. Os erros foram:
  - tirar a janela;
  - aceitar slug diferente;
  - tirar o filtro da N2a;
  - marcar o tipo como tema de FII;
  - ler só tags;
  - despachar o tipo errado;
  - mudar o limite da V-A4;
  - não contar os sem data;
  - a prévia ler tudo;
  - contar os ids errado;
  - pedir em ordem decrescente;
  - aceitar id repetido;
  - aceitar IC invertido;
  - parar tudo quando uma taxonomia falha;
- prévia simulada com a configuração real e sem rede: as 19 fontes rodaram sem erro.

**Entrega:** espelho `registros/2026-11-28/cd07b_v110/`, com `SHA256SUMS`:
- `cd07b_coletar_portais.py` 1.1.0 (sha256 062a3fb4…, 2.636 linhas);
- `cd07b_fontes.yaml` v3 (ce6fb6ff…);
- `INSTRUCOES_CD07b_110.md` (f2fd47f5…).

**Instalação:**
- a 1.0.1 e a configuração v2 vão para `archive/CD07b_R101_20261128/`;
- o contato é copiado da v2 sem aparecer na tela;
- o r4 1.0.4 deixa de rodar, porque confere o sha256 do coletor 1.0.1. A revisão do r4 para a rodada única dos 22 vai conferir o 1.1.0.

**Saída do `--write`:** `data/text_corpus/registry/cd07b_indice_v2/`, só com as 19 fontes. O índice v1 fica como está.

**Situação:** aguardando o usuário rodar os blocos 1 a 3 (instalação, self-test e prévia das 19). O `--write` vem depois que o Claude conferir a prévia.

## N8ah. Instalação e prévia da revisão 1.1.0 (28/11/2026, 10h29)

**No WSL:**
- os sha256 conferem;
- a 1.0.1 e a configuração v2 foram para `archive/CD07b_R101_20261128/`, e a configuração v3 foi instalada com o contato;
- self-test com 137 verificações (CD01 real com 346 tickers e 549 nomes; parquet disponível). Log `selftest_110.txt` no espelho.

**Prévia das 19 fontes** (log `previa110_20261128_1029.txt`, 187 linhas, no espelho em `cd07b_v110/`):
- nenhuma parada. O robots.txt respondeu 200 em 18 sites; no clubefiinews deu 404, sem restrição;
- todos os ids de tags e categorias foram conferidos, sem diferença (98 de 98 no orionresearch);
- o `X-WP-Total` é igual às contagens do r4 nos 11 sites de termos (daytradebrasil 2.882; orionresearch 967; capitalizo 779 e 520; exame 615; e os demais) e aos totais dos tipos (fiis.com.br 12.938; fundsexplorer 1.800; investnews 33.895);
- **página 1 dos tipos:** itens com termo de FII ou ticker: fiis.com.br 70 de 100 (os posts mais antigos, de 2018); fundsexplorer 77 de 100; investnews 3 de 100;
- **sitemaps:**
  - nordinvestimentos: 431 relevantes. O r4 contou 495, com os web stories;
  - **clubefiinews:** 1.493 relevantes no urlset, contra 410 do r4. O r4 exigia sinal editorial no endereço (R9), e por isso as notícias das seções por segmento (`/lajes-corporativas/`, `/logisticos-industriais/`, `/shopping-centers/`, `/hibrido/`) ficaram de fora. Na amostra do r4, 10 dos 40 endereços de FII saíram por esse motivo, e os 8 conferidos são notícias de FII. O conjunto amplo do r4 tinha 1.655. **O r4 subestimou o clubefiinews**, e a V-A4 vai mostrar "fora_de_5%" para cima;
  - nos sites com índice de sitemap, a prévia lê só o primeiro e o último filho, e por isso a estimativa da prévia não é comparável.
- tempo estimado do `--write`: cerca de 0,5 h (o maior é o investnews, com 341 pedidos).

**Conclusão:** nenhum problema. `--write` liberado às 10h35.

## N8ai. Diagnóstico complementar dos 22 (D1a, rodada única): script entregue (28/11/2026, 11h45)

**Base:** D1a (regras fixadas antes, recomendada na lista provisória) e E1 ("ok", 10h04).

**Script novo:** `diag_complementar_cd07b_r4c.py` 1.0.0 (sha256 fc309ff5…, 1.063 linhas).
- Usa o coletor 1.1.0 e o r4 1.0.4 como bibliotecas, com sha256 conferido, e não muda nenhum dos dois.
- O r4 passa a usar o coletor 1.1.0 (as funções que ele chama não mudaram), com os limites da D1a: 200 pedidos por host e 50 filhos de sitemap.
- **Entradas conferidas por sha256:**
  - a lista v1 (129812d5…);
  - o manifesto do r4 (4bba66b9…);
  - as tabelas `diag_r4_hosts.csv`, `diag_r4_capturas.csv` e `diag_r4_amostra_urls.csv`, contra o manifesto.
- **Saída:** `diagnosticos/cd07b_r4c_v1/`, em pasta nova. Sem `--write`, é uma prévia de até 12 pedidos por host.

**Planos por host** (iguais ao `plano_d1a` da lista v1):
- **sitemaps (13):** declarados no robots.txt (até 10) e a lista fixa de 7 nomes; índice aninhado até 2 níveis (até 3 arquivos espaçados por índice aninhado); até 50 filhos (os com termo de FII e uma amostra espaçada dos de posts). A contagem segue a regra do r4 (R1, R9, janela ou sem data), sem repetir URL entre arquivos.
- **API exata:** clicagoias.
- **Categoria exata:** fiibrasil.com (categoria 15, tirada dos pedidos do r4).
- **Listagem exata:** fiibrasil.com.br.
- **Amostra até 30 itens de FII:**
  - trademarketbrasil e investidorinstitucional;
  - páginas lidas em ordem de bisseção, para cobrir a janela por igual;
  - IC95% de Wilson;
  - no investidorinstitucional, cada item é aberto e só contam os sem paywall.
- **3 notícias abertas:** acionista e statusinvest, sorteadas com semente fixa entre as URLs contadas pelo r4.
- **r4 padrão:** traders.com.br, destino do tc.com.br.
- **Segue:** valor.com.br segue o valor.globo.com (F5).

**Achados e regras novas, fixados antes da rodada:**
- **Erro do r4 nos sitemaps filhos:** o endereço do filho era normalizado antes do pedido, e o parâmetro `outputType=xml` era retirado. Os sitemaps Arc XP davam 404.
  - Foram afetados só 2 hosts (bloomberglinea e economia.estadao, 39 arquivos), os dois entre os 22. Nenhum dos 76 excluídos foi afetado.
  - No r4c, o filho é pedido como está no índice.
- **Data no endereço do filho:** um filho com data fora da janela do painel no endereço (ano-mês ou ano-mês-dia, com separador) fica de fora, como os sitemaps mensais na F2a do coletor.
- **Sem repetição de URL** entre arquivos. É uma melhoria, porque o r4 somava por arquivo.
- **Estimativa entre 100 e 199 no fim da rodada:** a regra vai como proposta junto com a lista v1.1.

**Testes:**
- self-test com 35 verificações, no contêiner e no VM do usuário (Python 3.10.12);
- **mutação:** 18 erros postos de propósito, e o self-test falhou em todos:
  - normalizar o filho;
  - tirar a lista fixa;
  - ignorar o índice aninhado;
  - ler todos os netos;
  - não deduplicar;
  - tirar o filtro de data;
  - comparar só o ano;
  - não parar a amostra em 30;
  - ignorar o paywall;
  - tirar os limites da D1a;
  - ler só a página 1 da listagem;
  - sorteio sem semente;
  - API sem R1;
  - categoria contando tudo;
  - lista sem sha256;
  - tabela sem sha256;
  - ignorar o robots.txt;
  - tirar a janela da API;
- **simulação sem rede com as entradas reais:** os 22 planos rodaram sem erro.

**Entrega:** espelho `registros/2026-11-28/cd07b_A_diag_r4c_100/`, com o script, `INSTRUCOES_CD07b_r4c_100.md` (7316ed3a…) e `SHA256SUMS`.

**Ordem:** instalação, self-test e prévia. A rodada única vem depois que o Claude conferir a prévia. A lista v1.1 vem em seguida, com as regras de decisão.

**Situação:** aguardando o `--write` da coleta das 19 fontes (bloco 4 da 1.1.0) e os blocos 1 a 3 do r4c.

## N8aj. Coleta da fase 1 nas 19 fontes novas: índice v2 (28/11/2026, 10h32 a 11h06)

**Execução:**
- 1.1.0 no WSL; 0,56 h; nenhuma parada;
- publicado em `data/text_corpus/registry/cd07b_indice_v2/`;
- cópia no espelho (`registros/2026-11-28/cd07b_indice_v2/`, sem o WARC), com os sha256 conferidos aqui (`SHA256SUMS_wsl.txt`; manifesto com `versao_config` 3);
- log: `write110_20261128_1032.txt`.

**Resultado:**
- 23.022 URLs no índice, das quais 22.808 relevantes na janela e 214 depois da janela. 14.111 têm ticker do U0;
- origem das datas: 20.103 da API (data de publicação do site), 2.916 do `lastmod` do sitemap e 3 do sitemap de notícias;
- relevantes por fonte:

| Fonte | Itens |
|---|---|
| fiis.com.br | 11.148 |
| daytradebrasil | 2.882 |
| fundsexplorer | 1.476 |
| clubefiinews | 1.349 |
| orionresearch | 967 |
| capitalizo | 817 |
| nordesteinvesting | 648 |
| exame | 615 |
| empiricus | 542 |
| nordinvestimentos | 418 |
| bpmoney | 411 |
| mercadohoje | 305 |
| investnews | 252 |
| monitordomercado | 233 |
| guiadoinvestidor | 191 |
| capitalist | 166 |
| borainvestir | 163 |
| forbes | 125 |
| neofeed | 100 |

- **V-N9a aprovada em todas as 19 leituras pela API** (ids distintos iguais ao `X-WP-Total`).
- **V-A4 (só relatada):**
  - **Dentro do esperado:**
    - as 10 contagens exatas pela API (daytradebrasil, orionresearch, capitalizo, nordesteinvesting, exame, bpmoney, mercadohoje, guiadoinvestidor, forbes, neofeed);
    - fiis.com.br, dentro do IC95%;
    - empiricus: 542 contra 548 estimados.
  - **Acima:**
    - clubefiinews: 1.349 contra 410 (o R9 do r4, N8ah);
    - capitalist: 166 contra 134. A coleta junta tags e categorias, enquanto a C7 usou a maior das duas;
    - fundsexplorer: 1.476 contra 1.338, acima do IC95% (1.243 a 1.422). O censo não aplica o R1.
  - **Abaixo:**
    - **investnews:** 252 contra 689, abaixo do IC95% (317 a 1.480). O censo dos 33.895 posts mostra 0,74% de FII; a amostra do r4 tinha 6 de 295 (2,0%);
    - nordinvestimentos: 418 contra 495, porque os web stories ficaram de fora;
    - borainvestir: 163 contra 202. O r4 somava por arquivo, e o news-sitemap foi lido duas vezes;
    - **monitordomercado:** 233 contra 2.787. Há dois motivos:
      - os arquivos do sitemap se repetem: houve 2.036 achados relevantes nos 84 arquivos lidos, mas só 233 URLs distintas. Isso confirma a suspeita da N8ag;
      - 27 dos 111 arquivos responderam 500 nas 3 tentativas. A coleta desse site está incompleta, e as datas são todas do `lastmod`.
  - Nenhuma fonte ficou abaixo de 100.
- **investnews:** 5 respostas 429, respeitadas pelo Retry-After; as 339 páginas foram lidas.

**Cobertura por FII:**
- **só o índice v2:**
  - 267 de 346 FIIs com pelo menos 1 notícia; mediana 6, máximo 803;
  - V-N1 preliminar: 45 de 346 FIIs com notícia em pelo menos 25% das semanas;
- **v1 + v2** (soma das URLs dos dois índices, sem repetição entre domínios, porque cada URL pertence a uma fonte):
  - 292 de 346 FIIs com notícia; mediana 10 (era 3 no v1), máximo 1.193;
  - 45 FIIs atingem a meta de 200 documentos, contando o FNET;
  - notícias associadas a FII: 7.116 no v1 e 17.820 no v2.
- **FNET:** só 20 FIIs têm famílias do FNET no CD05 (o piloto); 8 deles têm 200 ou mais. A meta de 200 depende sobretudo da escala do FNET para os 346 (pendência prioritária desde 20/11).
- **Limitação:** a mesma notícia pode estar em mais de um site, e a fase 1 não detecta isso entre domínios (fica para a fase 2, com o texto).

**Situação:** índice v2 conferido. O usuário roda os blocos 1 a 3 do diagnóstico complementar (r4c).
