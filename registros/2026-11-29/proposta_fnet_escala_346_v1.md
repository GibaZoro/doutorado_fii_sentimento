# Proposta: escala do FNET para os 346 FIIs (CD03 revisão 1.4.0 e CD04 revisão 2.1.0)

- **Data:** 29/11/2026, 10h25
- **Pedido do usuário (10h00):** deixar a coleta do FNET rodando ao mesmo tempo que a das notícias, para aproveitar o tempo.
- **Situação:** aprovada com "ok" às 10h47 de 29/11 (J1a, J2a e J3a). O CD03 1.4.0 foi entregue às 14h10 (`registros/2026-11-29/cd03_v140/`; Parte 7, seção 7.3).
- **Espelho:** `registros/2026-11-29/proposta_fnet_escala_346_v1.md`.
- **Registro para o artigo:** Parte 7 (`claude/registro_metodologico_artigo_p7_fnet_escala.md`), seção 7.1.

---

## 1. Problema e ponto de partida

**Por que agora:**
- A meta de 200 documentos associados por FII depende sobretudo do FNET. No piloto, os grupos G1, G2, G3 e G5 somam 3.875 documentos, cerca de 190 por fundo antes de juntar versões. Nas notícias, pelo índice da fase 1, a mediana é de 12 por fundo.
- Hoje o FNET cobre só os 20 FIIs do piloto (PF00 v2). A escala para os 346 é a pendência 9 do estado, prioritária desde 20/11.

**O que já existe e foi aprovado:**
- **CD03 v1.3** (sha256 937a9fdb…): coletor do FNET em 4 estágios (`cnpjs` sem rede, `metadados`, `documentos`, `publicar`). Regras D1 a D4 e registro de decisões de identidade (seção 3.2 da Parte 1).
- **CD04 v2, revisão 2.0.0** (sha256 207e25d2…): texto nativo com o pdfium e OCR com Tesseract 5.3.4 `por`. Regras E1 a E4 e validações V1 a V5 (seções 3.3 e 3.4 da Parte 1).
- O CD03 já aceita qualquer lista de FIIs (`--amostra`), e o CD04 já aceita qualquer publicação do CD03 (`--cd03`).

**Volume esperado** (extrapolação simples do piloto, diário de 11/11):
- cerca de 80 mil documentos nas categorias D1;
- cerca de 60 GB de originais;
- cerca de 20 h de download, no ritmo do piloto (cerca de 65 documentos por minuto);
- cerca de 30 mil páginas de OCR, ou cerca de 2,5 h com 12 processos.

O piloto foi estratificado por segmento, coorte e liquidez, então a média pode ser outra. O número exato de documentos sai no fim do estágio de metadados, antes de qualquer download.

**Rodar ao mesmo tempo que as notícias:** não há interferência.
- O FNET é outro host (`fnet.bmfbovespa.com.br`), com processo, terminal, pastas e logs próprios.
- As regras de ritmo valem por host.
- Os dois juntos usam pouca CPU e pouca banda (cerca de 0,8 MB/s em média para o FNET).

**O que muda com a escala e exige decisão:**
1. **Conflitos de identidade.** No piloto, 2 dos 20 FIIs tinham outro fundo declarando o mesmo ISIN na CVM (KISU11 e TRXF11). A v1.3 detecta esses casos e bloqueia a publicação até cada um ter uma decisão registrada à mão. A própria proposta da v1.3 previu, nos riscos, uma regra automática para a escala. Pela proporção do piloto, seriam algo como 35 casos; o número real só sai na prévia.
2. **Limiar do OCR.** O limiar de confiança 87 foi calibrado no piloto (V3). O código atual recalibra o limiar a cada execução, então rodar nos 346 mudaria o limiar sem decisão.
3. **Validação nos fundos novos.** As auditorias V2, V4 e V5 foram feitas só com os 20 fundos do piloto. Os 326 novos têm outros administradores e outros modelos de PDF.
4. **Execução longa.** Faltam a barra única de progresso (convenção de 29/11), uma regra de parada para falhas seguidas e a conferência do espaço em disco.

## 2. O que não muda

- **D1:** as mesmas 7 categorias com download do original, com todas as versões e todas as situações. As demais categorias ficam só no inventário.
- **D2:** `available_at` = `dataEntrega`, lida em America/Sao_Paulo e convertida para UTC.
- **D4:** uma conexão por vez, pausa de 0,5 s, timeout de 15 s, até 6 tentativas e User-Agent acadêmico.
- **Identidade:** CNPJ pelo ISIN validado em proventos (CD01), cruzado com os informes mensais da CVM, e pela reserva do demonstrativo mais recente. A busca no FNET é só por CNPJ, sem busca por nome (diretriz 6 de 08/11). Um FII sem CNPJ resolvido fica sem FNET e é relatado.
- **Dados:** a camada bruta só recebe acréscimos; a publicação vai para pasta nova (`cd03_v2`); `cd03_v1`, `cd04_v1` e `cd04_v2` ficam como estão.
- **Os 20 do piloto:** os originais e os metadados já baixados são reaproveitados, sem novo pedido. Os metadados do piloto são de 11/11, depois do fim da janela do painel (10/08/2026), então nada da janela fica de fora.
- **CD04:** as regras E1 e E2, os parâmetros do Tesseract, as classes de documento e a entrega ao CD02.

## 3. Decisões pedidas

### J1. Conflitos de identidade (o mesmo ISIN declarado por dois CNPJs no mesmo mês)

**J1a (recomendada): regra fixada agora, antes de ver os conflitos, que só redige as decisões.** A aprovação continua sua, em lote, com a evidência de cada caso.

Para cada par de CNPJs em conflito num FII: o **incumbente** é o CNPJ que declarou o ISIN primeiro; o **entrante** é o outro.

| Regra | Quando | Decisão redigida |
|---|---|---|
| **R1, sucessão** | Sobreposição de no máximo 1 mês, e o incumbente para de declarar o ISIN até o mês da sobreposição | MANTER os dois (o mês duplo é a transição) |
| **R2, outro fundo** | Sobreposição de 2 meses ou mais, e o incumbente declara o ISIN em todos os meses da sobreposição e continua até o último mês do entrante | EXCLUIR o entrante |
| **R3, manual** | Todo o resto: empate no início, 3 CNPJs ou mais, padrão fora de R1 e R2 | Sem decisão redigida; vem para você com a tabela de evidência, como no piloto |

- **Evidência em cada linha:** meses de cada CNPJ na CVM, nomes na CVM, pregão e descrição do fundo no FNET, primeira e última entrega no FNET.
- **Conferência da regra:** ela precisa reproduzir as 2 decisões manuais do piloto (KISU11 e TRXF11 caem em R2, com EXCLUIR do entrante). Se não reproduzir, volta como decisão antes de qualquer uso.
- **Como a aprovação fica registrada:** o estágio `cnpjs` grava as decisões redigidas numa pasta nova e nunca escreve em `config/`. Depois do seu "ok", o roteiro guarda a versão atual de `config/cd03_decisoes_identidade.csv` em `archive/` e acrescenta as linhas aprovadas.
- **Fundamento:**
  - a regra de três saídas (ligar, não ligar, revisão manual) é a de Fellegi e Sunter [fellegi1969theory];
  - uma regra determinística pode igualar a probabilística se as discordâncias toleradas forem bem escolhidas [tromp2011linkage, Elsevier];
  - em simulação, a determinística teve vantagem no valor preditivo positivo, e a probabilística na sensibilidade [zhu2015linkage, Elsevier]. Aqui o erro mais caro é atribuir a um FII documentos de outro fundo, ou seja, um falso positivo;
  - o tempo como evidência de identidade, porque entidades mudam de registro ao longo do tempo [li2011temporal].

**J1b: todos os casos à mão, como no piloto.** Usa a mesma evidência, mas o critério não fica fixado antes, e cada caso leva mais tempo seu.

**J1c: tirar do FNET todo FII com conflito.** É simples, mas perde cobertura e favorece os fundos sem reestruturação, o que enviesa a amostra.

### J2. Limiar de confiança do OCR na escala

**J2a (recomendada): limiar fixo de 87, o do piloto, para os 346.**
- O piloto passa a ser a amostra de desenvolvimento, e os 326 fundos novos, a de validação, como na validação externa de modelos [collins2015tripod, Elsevier].
- A V3 roda de novo, só com páginas dos fundos novos, como diagnóstico: o limiar que ela acharia fica registrado, mas não substitui o 87.
- Se a validação nos fundos novos (J3) reprovar, o caso volta como decisão. Não há reajuste automático.
- **Motivo:** um limiar estimado numa amostra pode não valer em outra (mudança de distribuição) [morenotorres2012shift, Elsevier], e o ponto de corte de Youden estimado é variável [fluss2005youden]. Com o limiar fixo, os documentos do piloto saem idênticos aos da `cd04_v2`, o que também serve de conferência de reprodutibilidade.

**J2b: recalibrar nos 346 (V3 nova) e refazer o OCR de todos, inclusive do piloto.** O limiar sai de uma amostra mais ampla, mas passa a ser ajustado nos mesmos fundos em que é conferido, e o resultado publicado do piloto muda.

### J3. Auditoria manual nos fundos novos

**J3a (recomendada): repetir as auditorias com páginas só dos 326 fundos novos**, com as mesmas instruções e rótulos do piloto:
- **V2':** 60 páginas de texto nativo, 30 sorteadas e estratificadas por categoria mais 30 entre as de menor concordância entre pdfium e pypdf (V1). Critério fixado agora: proporção de COMPLETO nas 30 sorteadas ≥ 0,80, com o intervalo de Wilson relatado [wilson1927; brown2001interval]. No piloto, a V2 não tinha nota de corte e deu 0,867.
- **V4':** nas mesmas 60, revocação das marcas de qualidade ≥ 0,90, como no piloto.
- **V5':** 30 páginas aceitas pelo OCR, critério ≥ 0,80, como no piloto.
- **Custo:** cerca de 1,5 h de rotulagem sua, com a mesma página de auditoria do CD04.

**J3b: sem auditoria nova.** Mais rápido, mas os modelos de PDF dos 326 fundos novos ficam sem conferência humana.

## 4. Alterações (depois do "ok")

### CD03, revisão 1.4.0

- **Universo:** opção `--universo cd01`, que usa os 346 FIIs do cadastro do CD01. A lista entra no manifesto com sha256.
- **J1:** as regras R1, R2 e R3 no estágio `cnpjs`. Com `--write`, ele grava `cd03_decisoes_propostas.csv` e a tabela de evidência em `registry/cd03_v2_identidades/`, sem tocar em `config/`.
- **Parada:** o estágio para depois de 10 pedidos seguidos que falharam nas 6 tentativas, guardando o que já foi gravado. Rodar de novo retoma. No piloto houve 2 falhas isoladas em 4.554 downloads, e nenhuma na versão final.
- **Interrupção:** SIGINT e SIGTERM terminam o download em curso e param. A gravação já é atômica.
- **Progresso:** `logs/cd03_346/progresso.json` a cada segundo, com saída sem buffer (`python -u`). O roteiro mostra a barra única, atualizada no lugar.
- **Espaço em disco:** antes de baixar, o roteiro exige pelo menos 80 GB livres no disco do projeto e no `C:`, onde fica o disco virtual do WSL. Se não houver, para antes do primeiro download.
  - **Medido em 29/11, 10h44:** 923 GB livres no disco do WSL e 96 GB livres no `C:`. O limite real é o `C:`, porque o disco virtual do WSL cresce dentro dele.
  - **Depois dos metadados:** o roteiro estima o tamanho pela contagem real de documentos, com a média do piloto (cerca de 0,74 MB por original). Se não couber com 20 GB de folga no `C:`, para antes dos downloads.
  - **Durante os downloads:** o estágio para se o `C:` ficar com menos de 15 GB livres, guardando o que já foi gravado.
- **Publicação:** `data/text_corpus/registry/cd03_v2`, com os 346.

### CD04, revisão 2.1.0

- **Entrada e saída:** `--cd03 cd03_v2`. O texto nativo dos 346 vai para `cd04_v3`, e o OCR para `cd04_v4`.
- **J2:** opção `--limiar-fixo 87`. A V3 roda como diagnóstico e não muda o limiar.
- **J3:** os sorteios da V2', da V4' e da V5' só usam documentos dos fundos novos, com sementes novas, registradas no manifesto.
- **Conferência de reprodutibilidade (V-E0, limiar de 100%):** os 4.582 documentos do piloto precisam sair com o mesmo sha256 de texto da `cd04_v1` e da `cd04_v2`.
- **Progresso:** barra única, como no CD03.

### Roteiros

- **`rodar_fnet_346.sh`**, com etapas separadas:
  1. `instalar`: confere os sha256, roda os self-tests, guarda a v1.3 em `archive/` e instala a 1.4.0;
  2. `identidades`: estágio `cnpjs`, sem rede, em minutos. Mostra quantos FIIs têm CNPJ, quantos conflitos caem em R1, R2 e R3 e se a regra reproduz o piloto;
  3. `coletar`: metadados de todos os CNPJs e documentos dos pares sem conflito, em sessão separada do terminal (`setsid nohup`). Ctrl+C fecha só a barra, e rodar de novo volta a mostrá-la;
  4. `publicar`: só quando não houver par pendente.
- **O CD04** ganha roteiro próprio depois, com `extrair`, `ocr` e `auditar`.

## 5. Ordem e tempo

1. **`instalar` e `identidades`:** minutos, sem rede. Você manda a tela, e eu trago as decisões redigidas (R1 e R2) e os casos manuais (R3) para aprovação.
2. **`coletar`:** pode começar logo depois de `identidades`, sem esperar as decisões, porque os pares sem conflito não dependem delas. São cerca de 20 h, junto com a coleta das notícias. Os pares em decisão baixam depois da aprovação, rodando de novo o mesmo comando.
3. **`publicar` a `cd03_v2`.**
4. **CD04:** extração e OCR, de algumas horas, com bastante CPU. Convém não rodar ao mesmo tempo que o `extrair` das notícias. Depois vêm as auditorias V2', V4' e V5'.
5. **Próximas propostas:** CD05 e CD06 na escala (inclusive a amostra complementar do padrão-ouro com os fundos novos, pendência 1) e a entrada no CD02.

## 6. Testes

- **CD03 1.4.0, self-test:** os 14 grupos atuais, mais:
  - casos sintéticos de R1, R2 e R3: um parecido com o KISU11, um parecido com o TRXF11, uma sucessão com 1 mês duplo, empate no início e 3 CNPJs;
  - a regra nunca escreve em `config/`;
  - parada depois de 10 falhas seguidas, e retomada;
  - universo a partir do CD01;
  - conferência do espaço em disco;
  - SIGTERM no meio dos downloads;
  - arquivo de progresso.
- **CD04 2.1.0, self-test:** os testes atuais, mais o limiar fixo (a V3 não o muda), o sorteio só nos fundos novos e a V-E0.
- **Mutações:** erros postos de propósito em cada regra nova; o self-test precisa falhar em todos.
- **No WSL:** a etapa `identidades` precisa mostrar KISU11 e TRXF11 em R2, de acordo com as decisões já registradas.

## 7. Riscos

- **Volume:** a extrapolação vem de uma amostra estratificada. O número real sai nos metadados, antes dos downloads.
- **Bloqueio pela B3:** a regra de parada evita dias de tentativas inúteis, e a retomada continua de onde parou.
- **R2 com um sucessor verdadeiro:** se o antecessor de um sucessor legítimo ainda declarar o ISIN até o último mês, a regra redigiria EXCLUIR. Por isso a evidência vem em cada linha, e a aprovação é sua.
- **R1 com outro fundo:** um fundo que declare o ISIN por 1 mês, no mesmo mês em que o original para, pareceria uma sucessão. É raro, e também aparece na tabela.
- **Muitos casos R3:** se forem dezenas, eu trago um modo de revisão mais rápido antes de pedir que você olhe um por um.
- **FIIs sem CNPJ:** ficam sem FNET e entram na contagem da meta como limitação.
- **CPU:** o OCR do CD04 e o `extrair` das notícias disputam processador; rodar um de cada vez.
- **Cópia de segurança:** a camada bruta passa de cerca de 3,4 GB para cerca de 60 GB. A cópia fora do WSL (pendência 8) fica mais importante.

## 8. Fundamento, por nível

- **Information Sciences:** nada pertinente na busca de 29/11 (ligação de registros e validação de limiares).
- **Elsevier:**
  - [tromp2011linkage] (Journal of Clinical Epidemiology): regra determinística contra probabilística;
  - [zhu2015linkage] (Journal of Biomedical Informatics): quando usar cada uma;
  - [collins2015tripod] (Journal of Clinical Epidemiology): desenvolvimento e validação externa;
  - [morenotorres2012shift] (Pattern Recognition): mudança de distribuição entre amostras.
- **Outros:**
  - [fellegi1969theory] (JASA): teoria da ligação de registros e a revisão manual;
  - [li2011temporal] (PVLDB): ligação de registros com evidência temporal;
  - já na bibliografia: [fluss2005youden], [wilson1927], [brown2001interval].
- **Preprints:** nenhum.

**Bibliografia:** as 6 entradas novas vão para `referencias_corpus_textual.bib` (Parte 1, FNET), que passa de 81 para 87 entradas.

## 9. Para aprovar

Responda "ok" para J1a, J2a e J3a, ou indique outra escolha. Depois do "ok", entrego primeiro o CD03 1.4.0 com o roteiro (`instalar` e `identidades` primeiro), e o CD04 2.1.0 durante os downloads.
