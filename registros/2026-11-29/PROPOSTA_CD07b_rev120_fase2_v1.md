# PROPOSTA CD07b — revisão 1.2.0 do coletor: fase 2 (texto das notícias)

- **Data:** 29/11/2026, 9h.
- **Situação:** proposta. Nada foi implementado. Só vale com "aprovado" ou "ok".
- **Base:** a proposta CD07b v2, aprovada em 20/11 (`claude/proposta_cd07b_coleta_portais_v2.md`), e a fase 1 encerrada em 29/11 (registro P6, N8ar).
- **Citações:** chaves `[chave]` de `referencias_corpus_textual.bib` e `referencias_corpus_textual_p2.bib`. Níveis: [IS] Information Sciences, [Elsevier], [outro], [preprint].

---

## 1. O que já está decidido (v2, aprovada em 20/11) e não volta a ser pedido

- **Quem entra:** notícias com ticker de um dos 346 FIIs no título ou na URL, ou numa seção ou tag de FIIs. Todas as 43.133 URLs dos índices v1, v2, v3 e da repetição atendem a isso.
- **Cada página:** é guardada em WARC (pedido, resposta e horário UTC) [warc_iso28500] e recebe três sha256: original, texto extraído e texto normalizado.
- **Extração (E3b):** trafilatura para o texto e htmldate para as datas, com versões travadas num lock e instalação num passo próprio [barbaresi2021trafilatura; barbaresi2020htmldate; bevendorff2023extraction].
- **Data de disponibilidade (E4a):** data de publicação declarada, mais 1 semana de defasagem. Ela é validada depois pela V-N3', com evidência independente.
- **Boas práticas (E7a):** respeitar o robots.txt; uma conexão por site; pelo menos 5 s entre pedidos; parar o site depois de 5 respostas 429 ou 403 seguidas, ou de 10 timeouts seguidos.
- **D2:** os textos ficam só no WSL. O espelho recebe tabelas sem texto.
- **Portão G2:** V-N2, V-N6 e V-N7 aprovadas antes de qualquer publicação interna.

## 2. O que a fase 1 deixou

| | Páginas |
|---|---|
| URLs únicas nos 4 índices | 43.133 |
| Com data na janela (04/01/2010 a 10/08/2026) | 41.473 |
| Com data só pelo `lastmod` do sitemap, marcada "depois" da janela | 1.011 |
| Com data de publicação real fora da janela (629 depois, 20 antes) | 649 |

**Maiores fontes:**
- fiis.com.br: 11.148;
- Suno: 6.393;
- Money Times: 3.858;
- InfoMoney: 3.304;
- daytradebrasil: 2.882;
- acionista: 2.731;
- statusinvest: 1.896;
- clubefiinews: 1.488;
- fundsexplorer: 1.476;
- as outras 17: de 100 a 1.099 cada.

**Tempo:** com 5 s por pedido e os sites em paralelo, o tempo total é o do maior site. O fiis.com.br sozinho leva cerca de 16 a 18 h. A Suno leva cerca de 9 h, o Money Times 5,5 h, o InfoMoney 5 h, e as outras fontes menos de 4 h.

**Espaço:** cerca de 1,5 GB de WARC.

## 3. Plano em passos separados

Cada passo roda sozinho e só depende do anterior. A coleta (a parte longa) começa logo; a extração é feita depois, **sem rede**, a partir do WARC. Assim, se uma regra de extração precisar mudar, não é preciso baixar nada de novo.

1. **Instalação de trafilatura 2.4.0 e htmldate 1.11.0** (cerca de 5 min):
   - são as versões mais recentes no PyPI em 29/11, ambas com licença Apache-2.0 e Python ≥ 3.10;
   - lock com todas as dependências e os sha256;
   - `pip freeze` antes e depois e `pip check`;
   - self-tests dos scripts já instalados.
2. **Coletor 1.2.0, subcomando `coletar`:**
   - só baixa as páginas para o WARC, com o robots.txt e o ritmo da E7;
   - mostra uma barra de progresso;
   - prévia de 2 páginas por fonte (cerca de 1 min);
   - depois, a coleta de 16 a 18 h, que pode ser dividida em mais de uma noite.
3. **Subcomando `extrair`** (sem rede; cerca de 30 a 60 min, com barra de progresso):
   - extrai texto e datas e calcula os três sha256;
   - aplica as marcas automáticas;
   - saída em `data/text_corpus/staging/cd07b_textos_v1/`, fora do CD02 até o portão G2.
4. **Conferências:**
   - **V-N7, automática:** integridade dos arquivos e dos hashes;
   - **V-N6:** você confere a qualidade da extração numa página HTML, com o texto extraído ao lado da página original. Leva cerca de 1 h.

**Fica para a revisão seguinte, com proposta própria:** o vínculo no corpo do texto (V-N2) e a validação das datas (V-N3'). Elas dependem de ver os textos reais.

## 4. Decisões pedidas

### F1 — Quais páginas baixar

- **F1a (recomendada):** **42.484** páginas: as 41.473 com data na janela e as 1.011 com data só pelo `lastmod` e marcada "depois".
  - O `lastmod` é a data da última modificação da página, não a da publicação [sitemaps_protocol]. Uma notícia de 2025 corrigida em setembro de 2026 aparece como "depois", mas foi publicada dentro da janela.
  - A data de publicação vem da própria página na extração; a que cair fora da janela sai ali.
  - As 649 páginas com data de publicação real fora da janela não são baixadas.
- **F1b:** só as 41.473 com data na janela. Perde até 1.011 notícias (cerca de 2%).
- **F1c:** só as ligadas a um FII pelo ticker no título ou na URL (cerca de 23 mil). Perde as notícias setoriais (IFIX, segmentos), que sustentam o caminho setorial da V-N1.

### F2 — Ordem dos pedidos dentro de cada site

- **F2a (recomendada):** ordem sorteada com semente fixa.
  - Se um site parar no meio (bloqueio ou falhas seguidas), o que já foi baixado é uma amostra aleatória de todo o período do site, e não só dos anos mais antigos.
  - A ordem dos pedidos decide o que se obtém quando a coleta não chega ao fim [cho1998ordering, Elsevier].
- **F2b:** ordem cronológica, das mais antigas para as mais novas. Um corte deixa de fora justamente o período mais recente, como aconteceu no acionista.

### F3 — Falhas e retomada

- **F3a (recomendada):**
  - A coleta pode ser interrompida e retomada: rodar o mesmo comando de novo continua só o que falta.
  - A regra de parada da E7 continua valendo dentro de cada sessão.
  - As páginas que falharem, ou que ficarem sem pedido depois de uma parada, ganham **até 2 sessões a mais**, cada uma pelo menos 12 h depois da anterior. O que não vier depois disso fica como "não recuperado", com o motivo.
  - Página que responde 404 ou 410 (retirada pelo site) não é pedida de novo e fica como "removida".
  - Isso respeita o ritmo do site e evita perder um site inteiro por um período ruim, como no acionista [olston2010crawling, outro].
- **F3b:** uma sessão só, como na H1a. O que falhar fica como "não recuperado".

### F4 — Leitura da V-N6 (qualidade da extração)

O texto aprovado ("60 notícias por fonte estratificada") admite duas leituras.

- **F4a (recomendada):**
  - **60 páginas no total, estratificadas por fonte:** 1 de cada uma das 26 fontes e as outras 34 proporcionais ao volume.
  - **Marcas automáticas em todas as páginas,** com limites fixados agora (escolha de projeto):
    - texto com menos de 300 caracteres;
    - sem título;
    - um mesmo trecho de 200 caracteres ou mais em 20% ou mais das páginas da fonte, o que indica sobra de menu ou rodapé;
    - sem data de publicação.
  - A fonte com mais de 10% das páginas marcadas ganha regra própria de extração, como já previsto na E3b, e mais 10 páginas na conferência.
  - **Critério da V-N6, sem mudança:** pelo menos 90% de textos completos e sem lixo, com limite inferior de Wilson de pelo menos 0,80 [wilson1927; brown2001interval]. Na prática, 55 de 60.
- **F4b:** 60 páginas por fonte, 1.560 no total, com cerca de 25 h de conferência.

## 5. Regras fixadas agora (não pedem decisão, mas você pode contestar)

- **Data de publicação declarada,** na ordem:
  1. data da API do site (`date_gmt` do WordPress), quando a fonte é API;
  2. `datePublished` do JSON-LD da página;
  3. `article:published_time`;
  4. htmldate, data original no modo extensivo.

  Todas as datas achadas ficam guardadas, com a fonte da escolhida. A data de atualização fica num campo separado (P4). Uma diferença de mais de 1 dia entre a API e a página fica marcada.
- **Normalização para o terceiro hash:** a da v2 (Unicode NFC, espaços colapsados, sem HTML, título e corpo separados por uma linha).
- **Páginas com paywall ou sem texto:** ficam no WARC e marcadas. A manchete continua no índice.
- **Redirecionamento para outra URL:** a URL final é guardada junto com a original.

## 6. Testes

- **Self-test offline, com páginas de exemplo:** notícia comum, paywall, página sem texto, "atualizado em", JSON-LD com duas datas, 404, 410, 429 e timeouts.
- **Retomada:** interromper no meio e rodar de novo não repete nenhum pedido feito.
- **Ordem:** a mesma semente dá a mesma ordem.
- **Hashes:** os três se reproduzem a partir do WARC.
- **Mutação:** erros postos de propósito, que o self-test tem que pegar.
- **Prévia real:** 2 páginas por fonte, com o texto e a data extraídos de cada uma.

## 7. Riscos

- **Termos de uso:** a Suno e o Money Times proíbem reprodução, e o Money Times também proíbe coleta automatizada [moneytimes_termos2023]. Mitigação: ritmo baixo, nenhum texto redistribuído e parada ao primeiro pedido expresso. A decisão de coletar é de 20/11.
- **Páginas que mudaram desde a fase 1** (removidas ou redirecionadas): ficam registradas.
- **Duração:** de 16 a 18 h, num computador que precisa ficar ligado e sem suspensão. A F3a permite dividir a coleta.

## 8. Referências, por nível

- **Information Sciences:** nada novo sobre extração de texto da web ou ordem de coleta (busca de 29/11). Vale a busca da v2.
- **Elsevier:** [cho1998ordering].
- **Outros:**
  - [olston2010crawling], [sitemaps_protocol];
  - [wilson1927], [brown2001interval];
  - [barbaresi2021trafilatura], [barbaresi2020htmldate], [bevendorff2023extraction];
  - [warc_iso28500], [moneytimes_termos2023].
- **Preprints:** nenhum.

## 9. Resumo das decisões

| Código | Decisão | Recomendação |
|---|---|---|
| F1 | Quais páginas baixar | F1a: 42.484 (janela e `lastmod` "depois") |
| F2 | Ordem dos pedidos | F2a: sorteada com semente fixa |
| F3 | Falhas e retomada | F3a: retomável; até 2 sessões a mais, com 12 h de intervalo |
| F4 | Leitura da V-N6 | F4a: 60 no total, estratificadas, com marcas automáticas em todas |

Com o "ok", entrego primeiro o passo 1 (instalação). Depois vêm o coletor 1.2.0, com self-test e prévia, e em seguida a coleta.
