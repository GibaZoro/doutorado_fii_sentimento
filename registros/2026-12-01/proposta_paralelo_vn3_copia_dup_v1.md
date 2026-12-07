# Proposta: cópia de segurança (C), V-N3' das datas (D) e duplicatas entre sites (S) — v1

**Data:** 01/12/2026, 10h15. **Contexto:** pedido do usuário às 10h00 ("outra coisa que pode ir rodando no WSL") e escolha às 10h05: V-N3', duplicatas entre sites e cópia de segurança para um **HD externo**.

**Para aprovar:** três itens independentes. Responda, por exemplo, "ok C, D e S" ou indique outra escolha em cada decisão. Nada roda antes do "ok".

| Item | Rede | Roda quando | Tempo estimado |
|---|---|---|---|
| C cópia | não | logo depois do "ok" e da letra do HD | ~1 a 3 h (depende do HD), em segundo plano |
| D V-N3' | sim (Wayback) | logo depois do "ok" e dos testes | ~1 a 1,5 h, em segundo plano |
| S duplicatas | não | depois da V-N6c (texto aprovado) | minutos |

C e D podem rodar juntos: um usa só o disco, o outro só a rede, com pouca CPU.

---

## C. Cópia de segurança para o HD externo (pendência 8)

**Por quê:** o disco virtual do WSL fica no `C:` (96 GB livres em 29/11). Hoje não existe cópia fora dele de cerca de 60 GB do FNET, do WARC das notícias e dos rótulos humanos.

**Decisão C1 — o que copiar:**
- **C1a (recomendada): o projeto inteiro**, menos o ambiente (`.venv*`), caches (`__pycache__`, `.cache`) e pastas temporárias. Entram: `data/text_corpus/raw/` (WARC, PDFs do FNET, zips do GDELT), `registry/` e `staging/` (versões publicadas, manifestos e **rótulos humanos**), `config/` (decisões aprovadas), `documentacao/`, `scripts/`, `src/` e `archive/`.
  - Os rótulos e as decisões não se refazem sem trabalho humano; as versões publicadas levam horas de processamento.
- **C1b:** só `data/text_corpus/raw/` (o pedido original).
- A prévia mostra o tamanho de cada pasta e o espaço livre no HD. Se não couber com 10% de folga, o roteiro para antes de copiar.

**Método** (só biblioteca padrão do Python; nenhum pacote novo):
- **Destino:** pasta nova a cada cópia, `/mnt/<letra>/doutorado_backup/<AAAAMMDD_HHMM>/`. Nunca sobrescreve outra cópia.
- **Cada arquivo:**
  - é lido uma vez, com sha256 calculado durante a cópia;
  - é gravado como `.parcial`, com `fsync`, e renomeado no fim;
  - é relido do destino, e o sha256 tem de bater. Se não bater, o arquivo é copiado de novo uma vez; se falhar de novo, fica na lista de falhas.
- **Arquivo alterado durante a cópia** (tamanho ou data mudou): copiado de novo no fim; se ainda mudar, fica listado como "em uso, não copiado".
- **Conferência com os sha256 já registrados** (só relato, não para a cópia): onde o projeto já guarda um sha256 (listas `SHA256SUMS`, manifestos `.json`), o arquivo de origem é comparado com ele. Isso pega corrupção que já exista no WSL.
- **Saída no HD:** `SHA256SUMS` (caminhos relativos ao projeto), `manifesto_copia.json` (origem, data, sha256 do script, contagens, bytes, duração, falhas) e o log. O manifesto e o log também vão para `documentacao/copias/` no WSL e para o espelho (só nomes de arquivo e sha256, sem texto).
- **Retomada:** se a cópia for interrompida, `copiar --retomar` continua na mesma pasta e pula o que já está conferido.
- **Modo `verificar`:** relê todo o HD e confere o `SHA256SUMS`. Recomendado rodar uma vez depois de desconectar e reconectar o HD, para a leitura vir do disco e não do cache.
- **Travas:** o destino tem de ser uma unidade montada em `/mnt/<letra>` diferente do `C:`; HD em FAT32 com arquivo maior que 4 GiB para antes de copiar; espaço livre ≥ total + 10%.
- **Progresso:** barra única com a porcentagem dos bytes e o tempo restante.

**Decisão C2 — textos de terceiros fora do WSL (regra D2):** a cópia leva os WARC e os parquets com texto de notícias para o HD. A D2 diz que esses textos ficam só em uso interno; um HD seu, desconectado e fora de nuvem, continua sendo uso interno. Condições: o HD não pode estar em pasta sincronizada (OneDrive, Google Drive) e nada dele vai para o espelho. Criptografar o HD com o BitLocker To Go do Windows é opcional, e recomendável se ele sair de casa. **Peço confirmação explícita no "ok" (C2).**

**O que você faz antes:** conectar o HD e me dizer a letra no Windows (por exemplo `E:`). No WSL, `ls /mnt/e` deve listar o HD; se não listar, o roteiro mostra o comando de montagem (`sudo mount -t drvfs E: /mnt/e`, que pede a sua senha do Linux).

---

## D. V-N3' — validação das datas (portão G2)

**O que já está fixado pelo pré-registro** (CD07b v2, seção 5): amostra de 200 notícias estratificada por fonte e ano; a evidência independente mais antiga de que a notícia existia (Wayback, CC-NEWS ou GDELT; da própria notícia ou de uma listagem que a contenha); critério: entre as que tiverem evidência, ≥ 90% com evidência até 7 dias depois da data declarada e limite inferior de Wilson ≥ 0,85 [wilson1927; brown2001interval]; se falhar, a análise principal usa só as notícias com evidência, datadas por ela.

**Por que 7 dias (leitura do Claude):** se a evidência mostra a notícia no ar em T, com T ≤ data declarada + 7 dias, então a publicação real foi até T, e o `available_at` (data declarada + 7 dias) nunca fica antes dela. O critério testa justamente a ausência de olhar para a frente.

**Decisões de implementação:**

**D1 — população:** as 38.668 páginas do escopo principal dentro da janela (v4; 26 fontes; 2010 a 2026; todas com data declarada). Páginas de vídeo ficam fora.

**D2 — alocação:** pelo menos 3 por fonte (78) e as outras 122 proporcionais ao volume (maiores restos); dentro de cada fonte, por ano, também proporcional; sorteio com semente 20261202. Resultado: de 38 (fiis) a 3 notícias por fonte, cobrindo 100 dos 181 estratos fonte × ano. O critério usa a amostra sem peso, como pré-registrado; a estimativa ponderada por estrato sai só como descrição.
- Limitação: só cerca de 4 notícias de 2010 a 2016, porque esse período é 2,3% do corpus.

**D3 — fontes de evidência:**
- **E1, Wayback, a própria notícia:** consulta CDX pela URL (e pela URL final, se diferente), só capturas com status 200; guarda a mais antiga, de qualquer data [waybackcdx_doc].
- **E2, Wayback, listagens:** só quando E1 não dá evidência até 7 dias. Para a página de listagem da fonte na configuração v5 (quando existe) e para a página inicial do portal: até 3 capturas (uma por dia, as mais antigas) entre 1 dia antes e 7 dias depois da data declarada. Cada captura é baixada no modo original (`id_`) e o script só verifica se o endereço da notícia aparece entre os links.
- **CC-NEWS e GDELT ficam fora** (o pré-registro diz "ou", então usar uma das três está dentro dele):
  - o CC-NEWS não tem índice por URL; seria preciso baixar os WARC de cada mês. Na sondagem CD07a, os portais de FII não apareceram nele;
  - no GDELT os portais especializados também não apareceram (CD07a), e a busca por URL exige varrer os arquivos ou usar o BigQuery.
- **Cobertura esperada:** parcial. Arquivos públicos guardam só parte da web, com grande variação entre sites [ainsworth2011archived]. Portais pequenos devem ter muitas notícias "sem evidência".

**D4 — classificação de cada notícia** (T = evidência mais antiga entre E1 e E2; D = data declarada):
- **confirma:** T − D ≤ 7 dias (inclui T antes de D);
- **tardia:** T − D > 7 dias;
- **sem evidência:** nenhuma captura;
- **critério:** confirma ÷ (confirma + tardia), como pré-registrado.
- **Só descrição:** pior caso (sem evidência contada como falha); estimativa ponderada; por fonte; distribuição de T − D; marca "anterior" (T mais de 1 dia antes de D, sinal de data errada ou de URL reaproveitada); com e sem data de atualização.
  - Atenção para a sensibilidade pré-registrada "sem as notícias com marca 'atualizado em'": 30.361 das 38.668 páginas (79%) têm data de atualização, quase sempre a data "modified" da API do WordPress, que não é a marca visível na página. Isso vai precisar de uma definição antes da análise final; não muda a V-N3'.

**D5 — conferência do conteúdo (só descrição; recomendada):** a captura mais antiga de E1 é baixada e o script verifica se ela contém o título que extraímos. Isso detecta páginas "não encontrada" servidas com status 200 e URLs reaproveitadas. O critério principal não muda. Custo: cerca de 150 pedidos (~13 min).

**D6 — segurança da rede** (lição da CD07a, quando todas as consultas ao Wayback esgotaram o tempo e 3,7 h se perderam):
- **sonda antes de tudo:** 5 consultas CDX com limite de 30 s; se 3 ou mais falharem, o roteiro para e avisa, sem tentar o resto;
- **ritmo:** 1 pedido a cada 5 s (12 por minuto), metade dos 24 por minuto que a biblioteca `wayback` adotou em 06/2026 para respeitar o limite do servidor [wayback_py_changelog]. O Internet Archive confirmou bloqueios por excesso de tráfego automático em 09/2026 [ia2026access];
- **identificação:** o mesmo user-agent da coleta, com o contato que você configurou na v5;
- **resposta 429 (excesso de pedidos):** para na hora e espera 10 min; na segunda, encerra a rodada;
- **falhas:** limite de 30 s, 2 tentativas por pedido; 5 falhas seguidas encerram a rodada;
- **retomada:** cada resposta fica num cache no WSL; rodar de novo continua de onde parou, sem repetir pedidos.

**D7 — o que fica gravado:**
- **tabela sem texto** (URL, fonte, ano, D, T de E1 e de E2, origem da evidência, classe, título confere) e resumo com o critério, em pasta nova de `registry/`, com manifesto, e cópia no espelho;
- **as páginas baixadas do Wayback** ficam só no cache do WSL (D2).

**Volume:** cerca de 200 consultas CDX, 150 páginas para D5 e até ~300 pedidos para E2, ou ~650 pedidos a 5 s: cerca de 1 h, mais as esperas.

---

## S. Duplicatas entre sites (N5.3, fase 3)

**Contagem exata, feita agora pelo espelho** (meta v4, sha256 43052edf… conferido; sem texto; tabelas em `registros/2026-12-01/dedup_previa/`):
- 38.668 páginas (escopo principal, dentro da janela) com 38.544 textos normalizados distintos;
- 76 grupos com o mesmo `sha256_normalizado`, somando 200 páginas: **124 cópias excedentes (0,32%)**;
- 75 grupos são dentro da mesma fonte (daytradebrasil 33 grupos e 113 páginas; infomoney 18 e 36; fundsexplorer 10 e 21). 15 desses grupos têm menos de 300 caracteres (páginas de modelo);
- **só 1 grupo entre fontes** (fiis e nordesteinvesting, mesmo dia, 4.143 caracteres);
- 73 dos 76 grupos têm todas as cópias em menos de 24 h; o maior intervalo é de 28 dias;
- 1 caso de dois endereços que redirecionam para a mesma página (nordinvestimentos);
- fora do escopo principal: as páginas de vídeo têm 50 grupos e 193 cópias excedentes.

**Indicador pela URL (não é texto):** o mesmo final de endereço (com pelo menos 5 palavras) aparece em 2 ou mais fontes em até 7 dias em **533 casos, com 1.289 páginas de 18 fontes**, e em nenhum deles o texto normalizado é idêntico. Os maiores pares são clicagoias + moneytimes (153; os endereços dos dois terminam com as mesmas siglas, como `-mtm` e `-jcav`) e combinações de suno, statusinvest, fundsexplorer e fiis. Isso indica republicação com diferenças de formatação, que o hash exato não pega. Mesmo final de endereço não prova mesmo texto: é só um indicador para dimensionar a etapa por trechos.

**Decisão S1 — método (pré-registrado em N5.3; aqui os detalhes):**
- 5-shingles de palavras sobre o texto normalizado (NFKC, minúsculas, dígitos trocados por 0), como nas famílias do CD02 [broder1997resemblance];
- candidatos por MinHash (128 funções) com LSH (32 faixas de 4) [broder2000minwise, Elsevier]; semelhança de Jaccard exata nos candidatos; implementado em numpy, sem pacote novo;
- **só com o passado:** cada notícia é comparada só com as publicadas antes dela; mesma data e hora formam um lote, como no CD02 [rodier2020neardup];
- o grupo guarda a mais antiga como original; as outras recebem a marca de quase duplicata, a fonte e a semelhança com o original. Ficam no corpus, marcadas; o sinal principal conta a original (N5.3);
- a remoção de menus e rodapés já feita na limpeza é o que torna a comparação justa entre portais [theobald2008spotsigs].

**Decisão S2 — limiar:**
- **S2a (recomendada):** Jaccard ≥ 0,5, o mesmo das famílias do CD02, com auditoria cega de 60 pares sorteados em três faixas (0,3–0,5; 0,5–0,7; ≥ 0,7), pergunta única "é a mesma notícia?". Critério: precisão ≥ 0,90 nas faixas ≥ 0,5. Se falhar, o limiar sobe para a faixa seguinte.
- **S2b:** 0,5 sem auditoria. Mais rápida, mas o limiar fica sem conferência no domínio de notícias.

**Quando:** o script fica pronto antes, mas roda só depois da V-N6c (e de qualquer revisão da limpeza que ela pedir), porque o texto muda os shingles.

---

## Fundamento, por nível

- **Information Sciences:** nada encontrado (buscas de 01/12 sobre quase duplicatas de notícias e sobre datação de páginas por arquivos da web).
- **Elsevier:**
  - [broder2000minwise] (Journal of Computer and System Sciences): base do MinHash;
  - já na bibliografia: [croushore2001realtime].
- **Outros:**
  - [ainsworth2011archived] (JCDL 2011): cobertura parcial e desigual dos arquivos da web;
  - [theobald2008spotsigs] (SIGIR 2008): quase duplicatas de notícias com partes repetidas do site;
  - já na bibliografia: [salaheldeen2013carbon], [waybackcdx_doc], [rodier2020neardup], [broder1997resemblance], [wilson1927], [brown2001interval].
- **Fontes técnicas, sem revisão por pares:** [wayback_py_changelog] (histórico de versões da biblioteca `wayback`, v0.5.1 de 19/06/2026) e [ia2026access] (blog do Internet Archive, 15/09/2026).
- **Preprints:** nenhum citado. A versão longa de [ainsworth2011archived] está no arXiv (1212.6177); cito a versão da conferência.

**Bibliografia:** 5 entradas novas em `referencias_corpus_textual_p2.bib` depois da aprovação (o DOI de [ainsworth2011archived] fica marcado "conferir").

## Para aprovar

Responda "ok" com as escolhas, por exemplo: **"ok C1a, C2, D (D1 a D6 como propostas) e S1 + S2a"**, mais a **letra do HD**. Depois do "ok", entrego primeiro a cópia (C), depois a V-N3' (D), cada uma com self-test e roteiro, e o script de S antes do fim da V-N6c.
