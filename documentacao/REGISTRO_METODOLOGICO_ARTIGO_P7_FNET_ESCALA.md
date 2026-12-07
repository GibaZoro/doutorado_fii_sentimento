# Registro metodológico para o artigo — Parte 7: escala do FNET para os 346 FIIs (desde 29/11/2026)

- **Atualizado em:** 30/11/2026, 10h00 (7.8: coleta do FNET concluída, com 57.751 documentos e 0 falhas; evidência do FNET nos 48 pares; decisão K2 pedida para as 29 exclusões; 7.7: 1.4.2 instalada no WSL e identidades dos 346 com a reprodução de 2 de 2; 7.6: self-test da 1.4.1 falhou no WSL por um erro de implementação no `aprovar`, CD03 revisão 1.4.2 entregue; 7.5: K1a aprovada e CD03 revisão 1.4.1 entregue; 7.4: instalação no WSL e estágio `identidades`; a conferência da regra falhou no KISU11, decisão K1 pedida; 7.3: CD03 revisão 1.4.0 entregue; 7.2: J1a, J2a e J3a aprovadas; 7.1: proposta da escala, espaço em disco medido e travas acrescentadas).
- **Relação com as outras partes:** continua a frente do FNET da Parte 1 (`REGISTRO_METODOLOGICO_ARTIGO.md`, seções 3.1 a 3.9: CD01 a CD06 no piloto de 20 FIIs). As Partes 2 a 6 tratam das notícias. Esta parte foi aberta à parte porque a Parte 1 é grande demais para uma leitura inteira. As sete partes seguem as mesmas regras de governança (seção 1 da Parte 1).
- **Bibliografia:** `referencias_corpus_textual.bib` (Parte 1, FNET), que recebe as entradas desta parte. Em LaTeX: `\bibliography{referencias_corpus_textual,referencias_corpus_textual_p2}`.
- **Citações:** no formato `[chave]`.

---

## 7.1 Proposta da escala do FNET: CD03 revisão 1.4.0 e CD04 revisão 2.1.0 (29/11/2026, 10h00 a 10h25)

**Pedido do usuário (10h00):** rodar a coleta do FNET ao mesmo tempo que a coleta da fase 2 das notícias (iniciada às 9h56), para aproveitar o tempo. A frente do FNET estava pausada desde 20/11; a escala para os 346 era a pendência 9 do estado, prioritária.

**Proposta:** `claude/proposta_fnet_escala_346_v1.md` (espelho `registros/2026-11-29/`).

**Ponto de partida** (conferido no espelho, nos scripts e nos logs de 11/11 e 12/11):
- **CD03 v1.3** (sha256 937a9fdb…): já aceita qualquer lista de FIIs (`--amostra`). O CNPJ vem do ISIN validado em proventos (CD01), cruzado com os informes mensais da CVM, com a reserva do demonstrativo mais recente. A sobreposição (dois CNPJs declarando o mesmo ISIN no mesmo mês) deixa o par pendente e bloqueia a publicação até haver decisão registrada.
- **CD04 v2, revisão 2.0.0** (sha256 207e25d2…): já aceita qualquer publicação do CD03 (`--cd03`). O estágio de OCR recalibra o limiar de confiança pela V3 a cada execução.
- **Piloto:** 20 FIIs, 21 CNPJs atribuídos, 9.973 documentos no inventário, 4.582 em D1, 3,39 GB; 2 conflitos de identidade em 20 FIIs (KISU11 e TRXF11), decididos à mão em 11/11.
- **Extrapolação do piloto** (diário de 11/11): cerca de 80 mil documentos em D1, cerca de 60 GB e cerca de 20 h no ritmo de 65 por minuto; cerca de 30 mil páginas de OCR (cerca de 2,5 h com 12 processos).

**Por que rodar junto com as notícias não interfere:** outro host (`fnet.bmfbovespa.com.br`), processo e pastas próprios; as regras de ritmo valem por host; uso baixo de CPU e de banda.

**O que não muda:** D1 (categorias, versões e situações), D2 (`available_at`), D4 (ritmo), a busca só por CNPJ (sem busca por nome), a camada bruta só com acréscimos, a publicação em pasta nova (`cd03_v2`), as regras E1 e E2 e os parâmetros do Tesseract. Os 20 do piloto são reaproveitados sem novo pedido; os metadados deles são de 11/11, depois do fim da janela (10/08/2026).

**Decisões pedidas:**
- **J1, conflitos de identidade:**
  - **J1a (recomendada):** regra fixada antes de ver os conflitos, que só redige as decisões; a aprovação é do usuário, em lote, com a evidência de cada caso. Incumbente = CNPJ que declarou o ISIN primeiro; entrante = o outro.
    - R1, sucessão: sobreposição de no máximo 1 mês, com o incumbente parando de declarar até esse mês → MANTER os dois;
    - R2, outro fundo: sobreposição de 2 meses ou mais, com o incumbente declarando em todos os meses dela e até o último mês do entrante → EXCLUIR o entrante;
    - R3: o resto → revisão manual com a tabela de evidência.
    - Conferência pré-registrada: a regra precisa reproduzir as 2 decisões do piloto (KISU11 e TRXF11 em R2).
  - **J1b:** todos os casos à mão, como no piloto.
  - **J1c:** tirar do FNET os FIIs com conflito (perde cobertura e enviesa).
- **J2, limiar do OCR:**
  - **J2a (recomendada):** limiar fixo de 87, o do piloto; a V3 roda nos fundos novos só como diagnóstico; reprovação na validação volta como decisão, sem reajuste automático. O piloto vira a amostra de desenvolvimento e os 326 fundos novos, a de validação.
  - **J2b:** recalibrar nos 346 e refazer o OCR de todos, inclusive do piloto.
- **J3, auditoria manual nos fundos novos:**
  - **J3a (recomendada):** V2' (60 páginas de texto nativo, 30 sorteadas e 30 de baixa concordância; critério novo, fixado antes: COMPLETO ≥ 0,80 nas 30 sorteadas, com Wilson), V4' (revocação das marcas ≥ 0,90) e V5' (30 páginas de OCR, ≥ 0,80), só com páginas dos 326 fundos novos. Cerca de 1,5 h de rotulagem.
  - **J3b:** sem auditoria nova.

**Alterações previstas, depois do "ok":**
- **CD03 1.4.0:** universo dos 346 a partir do CD01 (lista com sha256 no manifesto); regras R1 a R3 no estágio `cnpjs`, gravando as decisões redigidas numa pasta nova, sem escrever em `config/`; parada depois de 10 pedidos seguidos com falha nas 6 tentativas, com retomada; SIGINT e SIGTERM depois do download em curso; arquivo de progresso e barra única no roteiro; exigência de 80 GB livres no disco do projeto e no `C:`; publicação em `cd03_v2`.
- **CD04 2.1.0:** `--limiar-fixo 87`; saídas `cd04_v3` (texto nativo) e `cd04_v4` (OCR); sorteios das auditorias só nos fundos novos, com sementes novas; conferência de reprodutibilidade V-E0 (os 4.582 documentos do piloto com o mesmo sha256 de texto da `cd04_v1` e da `cd04_v2`, limiar de 100%).
- **Roteiro `rodar_fnet_346.sh`:** `instalar`, `identidades` (sem rede), `coletar` (em sessão separada do terminal) e `publicar`. Os downloads dos pares sem conflito podem começar antes da aprovação das decisões redigidas.

**Riscos registrados:** volume extrapolado de amostra estratificada; bloqueio pela B3 (coberto pela regra de parada); R2 aplicada a um sucessor legítimo cujo antecessor ainda declara o ISIN, e R1 aplicada a outro fundo com 1 mês de sobreposição (os dois casos aparecem na tabela de evidência revisada pelo usuário); FIIs sem CNPJ ficam sem FNET; disputa de CPU entre o OCR e o `extrair` das notícias; a camada bruta passa a cerca de 60 GB, o que aumenta a importância da cópia de segurança.

**Fundamento:**
- Information Sciences: nada pertinente na busca de 29/11;
- Elsevier:
  - [tromp2011linkage]: a regra determinística pode igualar a probabilística se as discordâncias toleradas forem bem escolhidas;
  - [zhu2015linkage]: a determinística tem vantagem no valor preditivo positivo, e a probabilística na sensibilidade;
  - [collins2015tripod]: desenvolvimento e validação externa;
  - [morenotorres2012shift]: mudança de distribuição entre amostras;
- outros:
  - [fellegi1969theory]: teoria da ligação de registros, com a revisão manual como terceira saída;
  - [li2011temporal]: ligação de registros com evidência temporal;
  - já na bibliografia: [fluss2005youden], [wilson1927], [brown2001interval];
- preprints: nenhum.

**Bibliografia:** as 6 entradas novas entraram em `referencias_corpus_textual.bib`, que passa de 81 para 87 entradas (182 no total das duas).

**Espaço em disco (medido pelo usuário às 10h44):** 923 GB livres no disco do WSL e 96 GB livres no `C:`, onde fica o disco virtual do WSL. Com cerca de 60 GB do FNET e cerca de 1,9 GB do WARC das notícias, sobram cerca de 30 GB no `C:`. Por isso, a proposta ganhou duas travas: depois dos metadados, o roteiro estima o tamanho pela contagem real (média do piloto, cerca de 0,74 MB por original) e para se não couber com 20 GB de folga; durante os downloads, para se o `C:` ficar com menos de 15 GB livres. A cópia de segurança da camada bruta (pendência 8) terá de ir para um disco externo.

**Situação:** aprovada às 10h47 (seção 7.2).

## 7.2 J1a, J2a e J3a aprovadas (29/11/2026, 10h47)

**Aprovação:** "ok" às 10h47 para J1a, J2a e J3a, já com as travas de disco acrescentadas às 10h45.

## 7.3 CD03 revisão 1.4.0 entregue (29/11/2026, 10h50 a 14h10)

**Arquivos** (`registros/2026-11-29/cd03_v140/`):
- `cd03_coletar_documentos_fnet.py` 1.4.0 (sha256 90893986…, 2.250 linhas);
- `rodar_fnet_346.sh` (cd39be0a…), com `instalar`, `identidades`, `coletar`, `aprovar`, `publicar` e `parar`;
- `INSTRUCOES_CD03_140.md` (5b336c08…);
- `testes_vm/`, com o self-test, as mutações e o ensaio do roteiro.

**O que muda em relação à v1.3:**
- **Universo:** `--universo cd01` lê os FIIs do cadastro do CD01; o sha256 da lista vai para o manifesto.
- **Estágio 0:** uma coluna nova, `meses_isin_cnpj`, com todos os meses em que o CNPJ declarou o ISIN, juntando as duas colunas de CNPJ dos informes (até 2020 e desde 2021).
- **Estágio `identidades` (sem rede):** aplica a regra J1a e grava, numa subpasta nova de `registry/cd03_v2_identidades/`, as tabelas `cd03_pares_conflito.csv`, `cd03_decisoes_propostas.csv`, `cd03_reproducao_registro.csv`, `cd03_fiis_sem_cnpj.csv` e `cd03_cnpjs_fii.csv`, com manifesto. Nunca escreve em `config/`. Se a regra não reproduzir alguma decisão já registrada sobre um par em conflito, para com o código 3 e nada é gravado. Depois dos metadados, a tabela dos pares ganha a evidência do FNET (pregão, descrição, número de documentos, primeira e última entrega).
- **Estágio `aprovar`:** recebe um CSV de decisões aprovadas pelo usuário. Confere o arquivo pelo manifesto da pasta, quando há um. Valida o conjunto antigo mais o novo com as regras do registro (campos, datas, par repetido) e preenche `decidido_em` e `aprovado_por`. Guarda o registro anterior em `archive/CD03_DECISOES_<carimbo>/` e grava o novo de forma atômica.
- **Paradas:** depois de 10 CNPJs (metadados) ou 10 documentos seguidos com falha nas 6 tentativas, com o código 4. Um sucesso zera a contagem.
- **Interrupção:** SIGINT e SIGTERM terminam o pedido em curso e param, com o código 130.
- **Progresso:** `logs/cd03_346/progresso.json`, regravado no lugar, no máximo 1 vez por segundo. Inclui a conferência dos sha256 dos originais já baixados, que antecede os downloads.
- **Disco:** antes dos downloads, a estimativa é o número de documentos que faltam vezes a média dos originais já baixados (os do piloto). O estágio para com o código 5 se, em algum disco conferido (o do projeto e `--disco-extra`, no WSL `/mnt/c`), sobrarem menos de 20 GiB. Durante os downloads, a cada 25 documentos, para com o código 5 abaixo de 15 GiB livres.
- **Publicação:** o padrão passa a ser `data/text_corpus/registry/cd03_v2`.

**Detalhes da regra J1a decididos na implementação** (refinamentos, comunicados ao usuário na entrega):
- **R2:** a condição aprovada ("o incumbente declara o ISIN em todos os meses da sobreposição e continua até o último mês do entrante") foi implementada como "todos os meses em que o entrante declara o ISIN são meses em que o incumbente também declara". A sobreposição é, por definição, o conjunto de meses em que os dois declaram, então a leitura literal seria sempre verdadeira; a implementação dá conteúdo à condição e já garante que o incumbente continua até o último mês do entrante. Lacunas do incumbente fora do período do entrante não contam. No piloto, o KISU11 tem 67 de 69 meses no período desde 2021, e as lacunas ficam fora do período do entrante (os 5 meses do entrante são todos de sobreposição).
- **R3, caso a mais:** um entrante que R2 excluiria, mas que também está ligado ao FII por outro ISIN (ou pelo cadastro do CD01), vai para revisão manual. A exclusão vale para o par FII × CNPJ inteiro, e excluir esse CNPJ tiraria também documentos legítimos do outro ISIN. É uma escolha conservadora: só manda mais casos para a revisão manual.
- **Incumbente:** é escolhido pela data do primeiro mês, nunca pela ordem do número do CNPJ (há teste para isso).

**Testes:**
- **Ambiente:** o contêiner do Claude, com Python 3.13.18, pandas 3.0.5 e pyarrow 26.0.1. O VM de apoio não tem pyarrow, e a instalação de um Python 3.12 nele foi bloqueada pela verificação automática de segurança. O self-test no WSL (Python 3.12 do `.venv_gilberto`) é a conferência definitiva.
- **Self-test:** os 14 grupos da v1.3, mais 12 novos (G15 a G26), num projeto sintético com 10 FIIs, 20 CNPJs e um FII sem CNPJ. Os casos novos:
  - KKKK11, parecido com o KISU11, com 2 lacunas do incumbente fora do período do entrante → R2;
  - TTTT11, parecido com o TRXF11, com o entrante de CNPJ de número menor → R2;
  - SSSS11, uma sucessão com 1 mês duplo → R1;
  - empate no início, 3 CNPJs, lacuna do incumbente no período do entrante, incumbente que para antes do fim do entrante, entrante ligado por outro ISIN e 1 mês de sobreposição com o incumbente continuando → R3;
  - reprodução do registro e a falha dela;
  - aprovação (prévia, gravação, par repetido, arquivo alterado);
  - paradas por falhas nos metadados e nos documentos;
  - espaço em disco antes e durante os downloads;
  - SIGTERM no meio dos downloads;
  - publicação bloqueada com par pendente e liberada depois das decisões manuais.
- **Mutações:** 26 erros postos de propósito; o self-test falhou em todos (`testes_vm/mutacoes_vm.txt`).
- **Ensaio do roteiro, sem rede** (`testes_vm/ensaio_roteiro_vm.txt`):
  - com o CD03 1.4.0 real num projeto sintético: `instalar` (e de novo), `identidades`, `aprovar` com "nao" e com "SIM", aprovação repetida e `publicar` bloqueado;
  - com um CD03 simulado: `coletar` antes de `identidades`, espaço insuficiente, Ctrl+C num terminal (pty) fechando só a barra com a coleta seguindo, `coletar` de novo até o fim, `parar` no meio (código 130), parada por falhas nos documentos e nos metadados (sem seguir para os documentos).

**Fica para depois:** o CD04 revisão 2.1.0 (J2a e J3a), a entregar durante os downloads.

**Situação:** instalada e com o estágio `identidades` rodado em 29/11, às 18h13 (seção 7.4).

## 7.4 Instalação no WSL e identidades dos 346: a conferência da regra falhou no KISU11 (29/11/2026, 18h13 a 18h25)

**Instalação** (log no espelho, `cd03_v140/logs/`): `INSTALACAO OK`; Python 3.12.3, pandas 3.0.5 e pyarrow 25.0.1; v1.3 guardada em `archive/CD03_V13_20261129/`; self-test aprovado (14 + 12 grupos).

**Estágio `identidades`** (sem rede, 4 s; log `identidades_20261129_181350.txt`):
- 346 FIIs, todos com CNPJ (nenhum SEM_CNPJ); 371 CNPJs distintos;
- 24 FIIs com conflito, 48 pares: R1 0, R2 10, R3 38;
- R3 por motivo:
  - 9 pares em que o entrante declara o ISIN em um único mês e o incumbente continua (BLUE11, BTHI11, CXTL11, FAMB11, IBCR11, LASC11, LRDI11, RBRY11 e SNEL11);
  - 27 pares em FIIs com 3 CNPJs ou mais (PQDP11 e TVRI11, com 3 cada; SPTW11, com 7 CNPJs e 21 pares);
  - 2 pares em que o entrante declara em meses sem o incumbente (KISU11 e HUSC11).
- **Conferência pré-registrada: falhou.** TRXF11 reproduziu (R2, EXCLUIR), mas o KISU11 caiu em R3. O estágio parou com o código 3 e nada foi gravado, como previsto.

**Causa:** a sobreposição do KISU11 é de 3 meses, e não de 5. O entrante (65.923.811/0001-00) declara o ISIN de 2026-05 a 2026-09, e o incumbente (Kilima, 36.669.660/0001-07) não tem informe em 2 desses meses (são os 2 meses que faltam nos 67 de 69 desde 2021). A implementação da R2 exigia que todos os meses do entrante fossem também do incumbente (seção 7.3), mais estrita que o texto aprovado. Pelo texto aprovado (sobreposição de 2 meses ou mais, e o incumbente continua até o último mês do entrante), o KISU11 cai em R2 e reproduz. A anotação da proposta da v1.3, de "5 meses de sobreposição", estava errada: eram 5 meses do entrante, com 3 de sobreposição. A afirmação da seção 7.3 de que as lacunas do KISU11 ficam fora do período do entrante também estava errada: ela foi tirada dessa anotação, sem conferência nos informes.

**Leitura:** o erro é da implementação, não do texto aprovado. A conferência pré-registrada cumpriu o papel dela: pegou a diferença antes de qualquer uso.

**Decisão pedida (K1):**
- **K1a (recomendada):** implementar a R2 exatamente como no texto aprovado: sobreposição de 2 meses ou mais, e o último mês do incumbente não anterior ao último mês do entrante. As lacunas do incumbente (informes que faltam) não impedem a R2.
  - Efeito, calculado na tabela do log: KISU11 e HUSC11 passam de R3 para R2; a conferência dá 2 de 2; R2 12 e R3 36 (em 12 FIIs); 10 decisões redigidas novas.
  - O HUSC11 tem 38 meses de sobreposição em 46 do entrante (08.696.175/0001-97, desde 2022-12), com 8 meses sem o incumbente. Ele vai destacado na revisão, porque é o tipo de caso do risco "R2 com um sucessor verdadeiro".
  - É uma volta ao texto aprovado, decidida depois de ver a conferência falhar. Por isso fica relatada como desvio [nosek2018preregistration].
- **K1b:** manter a versão estrita. Pela regra pré-registrada, a J1a não pode ser usada, e os 48 pares vão todos para a revisão manual (J1b).
- **K1c:** versão estrita com uma tolerância de lacunas (por exemplo, até 2 meses). O parâmetro seria escolhido depois de ver os dados; não recomendada.

**Consequência para a coleta:** sem uma pasta de identidades gravada, o `coletar` não começa; nada foi baixado.

**Situação:** K1a aprovada às 18h23 (seção 7.5).

## 7.5 K1a aprovada e CD03 revisão 1.4.1 entregue (29/11/2026, 18h23 a 18h45)

**Aprovação:** "ok" às 18h23 para a K1a.

**Arquivos** (`registros/2026-11-29/cd03_v141/`):
- `cd03_coletar_documentos_fnet.py` 1.4.1 (sha256 32acd14f…, 2.266 linhas);
- `rodar_fnet_346.sh` (f606d9c1…);
- `INSTRUCOES_CD03_141.md` (78ff56aa…);
- `diff_140_141.txt` e `diff_roteiro_140_141.txt`, com as diferenças em relação à 1.4.0;
- `testes_vm/`.

**O que muda em relação à 1.4.0:**
- **R2:** a condição passa a ser a do texto aprovado: sobreposição de 2 meses ou mais, com o último mês do incumbente não anterior ao último mês do entrante. As lacunas de informe do incumbente não impedem mais a R2. Todo par que era R2 na 1.4.0 continua R2, porque a condição antiga implica a nova.
- **R3:** o motivo do par que não cumpre a R2 passa a ser "o incumbente para de declarar o ISIN antes do último mês do entrante".
- **Texto da regra** (`REGRA_J1A`, gravado no manifesto das identidades): passa a citar a revisão 1.4.1 e a decisão K1a.
- **Manifestos:** os das identidades e da publicação ganham o campo `revisao_script`, e o cabeçalho do log mostra a revisão.
- **Roteiro:** aceita como instalada a 1.4.0 ou a v1.3. Guarda a 1.4.0 em `archive/CD03_V140_20261129/`, ou a v1.3 em `archive/CD03_V13_20261129/`, e só então instala a 1.4.1. Nenhuma outra mudança no roteiro.

**Testes** (contêiner do Claude, Python 3.13.18):
- **Self-test:** os mesmos 14 + 12 grupos, com 2 cenários alterados:
  - KKKK11 passa a ser como o KISU11 real: o incumbente não tem informe em 2 dos 5 meses do entrante, e a sobreposição é de 3 meses. O caso vai para R2 e reproduz a decisão registrada;
  - WWWW11 passa a ser o caso de borda: o incumbente para 1 mês antes do fim do entrante, e o caso vai para R3.
  - O self-test passou a conferir também o `revisao_script` e a citação da K1a no manifesto.
- **Mutações:** 28 erros postos de propósito, todos pegos (`testes_vm/mutacoes_vm.txt`). Quatro tratam da R2:
  - sem a condição do fim do entrante;
  - com 1 mês de sobreposição;
  - a versão estrita da 1.4.0;
  - com a desigualdade estrita (incumbente que passa do fim do entrante).
- **Ensaio do roteiro, sem rede** (`testes_vm/ensaio_roteiro_vm.txt`):
  - A0: com a 1.4.0 instalada, o projeto sintético reproduz a falha do WSL (código 3; KKKK11 em R3);
  - A0b e A1: `instalar` sobre a v1.3 e sobre a 1.4.0, cada versão guardada na sua pasta;
  - A3: `identidades` com a 1.4.1 dá a reprodução de 1 de 1;
  - os demais passos da 1.4.0 (`aprovar`, `publicar` bloqueado e a parte B do `coletar`) passam como antes.

**Esperado nos dados reais**, pela tabela do log de 18h13: a reprodução dá 2 de 2; R2 passa a 12 (com o KISU11 e o HUSC11) e R3 a 36. A conferência só sai no WSL. Se o entrante do HUSC11 estiver ligado ao FII por outro ISIN, o HUSC11 fica em R3.

**Situação:** a instalação no WSL falhou no self-test (seção 7.6); a 1.4.1 não foi instalada.

## 7.6 Self-test da 1.4.1 falhou no WSL; CD03 revisão 1.4.2 entregue (29/11/2026, 18h37 a 18h55)

**O que aconteceu (18h37):** o `instalar` parou no self-test da cópia do espelho, e nada foi instalado. A 1.4.0 continuou no lugar, e o `identidades` recusou rodar. O log está em `cd03_v141/logs/selftest_141_espelho_20261129_183715.txt`. Os grupos G15 a G25, inclusive os testes novos da R2, passaram no Python 3.12.3 do `.venv_gilberto`. O erro veio no G26: `FileExistsError` ao criar `archive/CD03_DECISOES_<carimbo>`.

**Causa:** erro de implementação no estágio `aprovar`, já presente na 1.4.0 e independente da K1a. A pasta que guarda o registro anterior tem o nome só até o segundo e é criada sem reaproveitar uma pasta existente. No self-test, duas aprovações (G19 e G26) caíram no mesmo segundo, porque o WSL rodou o teste em cerca de 4 s. No contêiner, que leva cerca de 9 s, isso não aconteceu, e às 18h13 a 1.4.0 passou por acaso. No uso real, duas aprovações no mesmo segundo são improváveis, mas possíveis.

**Correção (revisão 1.4.2; correção de implementação, sem mudança de método):**
- uma função nova, `pasta_nova`: se a pasta já existe, usa `<carimbo>_2`, `_3` e assim por diante, sempre numa pasta nova e sem sobrescrever;
- a regra J1a e o resto ficam como na 1.4.1;
- o roteiro só muda os textos de 1.4.1 para 1.4.2.

**Arquivos** (`registros/2026-11-29/cd03_v142/`):
- `cd03_coletar_documentos_fnet.py` 1.4.2 (sha256 39bdb0d9…, 2.289 linhas);
- `rodar_fnet_346.sh` (2b317ad6…);
- `INSTRUCOES_CD03_142.md`;
- `diff_141_142.txt` e `diff_roteiro_141_142.txt`;
- `testes_vm/`.

**Testes:**
- **Self-test:** a G19 ganhou a conferência de três pastas pedidas com o mesmo nome (base, `_2` e `_3`).
- **Relógio parado** (`testes_vm/relogio_parado.py`): o self-test roda inteiro com o relógio parado num único segundo, a condição do WSL. A 1.4.1 falha com o mesmo `FileExistsError`, e a 1.4.2 passa.
- **Mutações:** 29, todas pegas. A nova é uma pasta reaproveitada no mesmo segundo.
- **Ensaio do roteiro:** igual ao da 1.4.1, com a instalação da 1.4.2 sobre a 1.4.0 e sobre a v1.3.

**Lição:** um teste que passa só porque o relógio andou não basta. A conferência com o relógio parado passa a entrar nas próximas entregas que criam pastas com carimbo de tempo.

**Situação:** instalada no WSL às 18h42 (seção 7.7).

## 7.7 CD03 1.4.2 instalada e identidades dos 346 gravadas (29/11/2026, 18h42)

**Instalação:** `INSTALACAO OK`; Python 3.12.3, pandas 3.0.5 e pyarrow 25.0.1. A 1.4.0 foi guardada em `archive/CD03_V140_20261129/` e a 1.4.2 instalada. O self-test passou no WSL, com 14 + 12 grupos.

**Estágio `identidades`** (sem rede, 4 s):
- log: `logs/cd03_346/identidades_20261129_184248.txt`;
- pasta: `registry/cd03_v2_identidades/20261129T214252Z_7bc12c/`;
- cópia das tabelas, sem texto: espelho `cd03_v142/identidades/20261129T214252Z_7bc12c/`.

Resultados:
- 346 FIIs, todos com CNPJ; 371 CNPJs distintos;
- 24 FIIs com conflito, 48 pares: R1 0, R2 12, R3 36, como previsto na seção 7.5;
- 4 CNPJs em conflito já com metadados do FNET (os do piloto);
- **conferência pré-registrada: OK, 2 de 2.** KISU11 × 65.923.811/0001-00 e TRXF11 × 63.134.454/0001-75 saíram em R2 (EXCLUIR), iguais ao registro de 11/11.

**Decisões redigidas pela regra** (10, todas R2 EXCLUIR, aguardando a aprovação do usuário com a evidência do FNET):

| FII | CNPJ do entrante |
|---|---|
| APTO11 | 41.081.356/0001-84 |
| DAMT11 | 40.054.838/0001-82 |
| EDGA11 | 32.667.306/0001-92 |
| HCTR11 | 30.578.239/0001-04 |
| HSAF11 | 67.149.599/0001-09 |
| HUSC11 | 08.696.175/0001-97 |
| PATL11 | 34.081.637/0001-71 |
| SEQR11 | 38.456.508/0001-71 |
| XPML11 | 07.583.627/0001-61 |
| ZAGH11 | 63.034.711/0001-05 |

O HUSC11 vai destacado na revisão (seção 7.4).

**Os 36 pares R3** (revisão manual, como na seção 7.4):
- 9 pares com 1 mês de sobreposição e o incumbente continuando;
- 27 pares em FIIs com 3 CNPJs ou mais: PQDP11, TVRI11 e SPTW11, este com 7 CNPJs.

**Próximo passo:** `coletar`, em segundo plano. Os pares com conflito ficam com os documentos pendentes até a aprovação, e o resto baixa já.

**Situação:** `coletar` iniciado pelo usuário às 18h44 de 29/11 (seção 7.8).

## 7.8 Coleta do FNET concluída; evidência do FNET nos pares em conflito; decisão K2 pedida (29/11/2026, 18h44, a 30/11/2026, 10h00)

**Execução** (`coletar`, em segundo plano; log `logs/cd03_346/coletar_20261129_184422.txt`):
- **duração:** 14,78 h, de 18h44 de 29/11 a cerca de 9h30 de 30/11, ao mesmo tempo que a coleta das notícias (Parte 8);
- **espaço em disco:**
  - no início: 921 GiB livres no disco do projeto e 106 GiB no `C:`;
  - no fim: 103,1 GiB livres no `C:`;
  - nenhuma das travas foi acionada;
- **metadados:** 348 CNPJs consultados, de 369. Os outros 21 já tinham coleta completa, do piloto. Os 369 são os 371 CNPJs menos os 2 excluídos pelo registro de 11/11;
- **inventário:** 138.332 documentos distintos, dos quais 62.333 nas categorias com download (D1);
- **downloads:**
  - 4.582 já estavam baixados (piloto);
  - 57.751 baixados agora: **ok 57.751, falha 0, alerta de identidade 0**;
  - estimativa antes dos downloads: 39,6 GiB, pela média do piloto (0,74 MB por original).

**Identidades com a evidência do FNET:**
- **pasta:** `registry/cd03_v2_identidades/20261129T215625Z_efacb8/` (manifesto sha256 d0d828fa…);
- **cópia no espelho:** `cd03_v142/identidades/20261129T215625Z_efacb8/`. Os 6 arquivos foram conferidos aqui pelo `SHA256SUMS_wsl.txt`;
- **resultados:**
  - reprodução OK, 2 de 2;
  - R1 0, R2 12 e R3 36, os mesmos números da seção 7.7;
  - 55 CNPJs em conflito com metadados do FNET: os 24 dos próprios FIIs e os 31 outros.

**Ponto importante: 22 FIIs ainda estão sem nenhum documento do FNET.**
- Pela regra da v1.3, um par em conflito sem decisão (`PENDENTE_CONFLITO`) não entra no inventário nem nos downloads. Isso vale para os 22 FIIs com conflito, isto é, todos menos KISU11 e TRXF11.
- No FNET, os CNPJs desses 22 FIIs somam 11.410 documentos em todas as categorias.
- Pela fração de D1 do inventário (45%), devem ser cerca de 5,1 mil documentos a baixar depois da decisão.

**O que a evidência do FNET mostra:**
- **Nos 22 FIIs:** o CNPJ que declarou o ISIN primeiro continua declarando até 2026-09 na CVM. O pregão e o nome do fundo no FNET correspondem ao FII.
- **Nos 29 outros CNPJs:** o nome na CVM e no FNET é sempre de outro fundo.
- **CNPJs de outros FIIs do universo:** 7 desses 29 são o CNPJ atribuído a outro FII (BIME11, FIIP11, BTLG11, BLMG11, HGIC11, BBFI11 e RBRI11). A exclusão vale só para o par e não muda esses FIIs.
- **As 10 R2 redigidas:** o FNET confirma que o entrante é outro fundo. No HUSC11, destacado na seção 7.4, o entrante é o RB Capital Renda I (pregão "FII RB CAP I", FIIP11), presente no FNET desde 2016.
- **R3 com 1 mês de sobreposição** (9 pares):
  - o FII continua declarando o ISIN depois do mês duplo;
  - por isso o par não cai na R1, que exige que o incumbente pare, nem na R2, que exige 2 meses ou mais;
  - todos os entrantes são outros fundos:
    - BLUE11: ARX Chillon Recebíveis;
    - BTHI11: Riza Fortix Pré-Fixado;
    - CXTL11: BTG Pactual Logística (BTLG11, 935 documentos no FNET);
    - FAMB11: JS Opportunities;
    - IBCR11: NM KSM Log;
    - LASC11: Nova Iguaçu;
    - LRDI11: Leblon Realty Desenvolvimento II;
    - RBRY11: SPX Galpões Logísticos;
    - SNEL11: Projetos Maduros Energias Limpas.
- **R3 com 3 CNPJs ou mais:**
  - PQDP11: PDP Investment Fund e PDP Allos, 2 meses cada;
  - TVRI11: BB Progressivo (BBFI11, 4 meses) e RBR Desenvolvimento III (RBRI11, 5 meses). O CNPJ do FII é o do antigo BB Progressivo II, hoje Tivio Renda Imobiliária;
  - SPTW11: 6 outros fundos (SF, BFC, JK 1455, MS, FL Square e FLFC), com 14 a 26 meses. Os 21 pares entre esses 6 se resolvem com a exclusão dos 6.

**Decisão pedida (K2): as decisões de identidade dos 22 FIIs.**
- **K2a (recomendada):** aprovar as 29 exclusões:
  - as 10 R2 redigidas pela regra;
  - os 19 entrantes R3, revistos com o mesmo critério da R2: o CNPJ do FII declara o ISIN até o último mês, e o outro CNPJ tem nome de outro fundo na CVM e no FNET, duas fontes independentes.
  - **Arquivo:** `registros/2026-11-30/cd03_k2/cd03_decisoes_k2.csv` (sha256 c96cb4d9…). São 29 linhas, cada uma com o motivo e a evidência da CVM e do FNET.
  - **Conferência no contêiner,** com as próprias funções da 1.4.2 e as 2 decisões já registradas:
    - `ler_decisoes`: 31 decisões válidas, nenhum par repetido e nenhum par ausente do estágio 0;
    - `aplicar_decisoes`: 0 pares pendentes, 347 pares atribuídos e 31 excluídos. Cada um dos 22 FIIs fica com exatamente 1 CNPJ atribuído.
- **K2b:** aprovar só as 10 R2 e rever os R3 um a um. A publicação fica bloqueada para os 12 FIIs do R3 até lá.
- **K2c:** tirar do FNET os 12 FIIs do R3, como a J1c. Perde cobertura e favorece os fundos sem reestruturação.
- **Fundamento:**
  - Information Sciences: nada novo;
  - Elsevier: [tromp2011linkage], porque o critério da revisão é o da regra determinística; [zhu2015linkage], porque o erro mais caro é atribuir a um FII documentos de outro fundo (falso positivo);
  - outros: [fellegi1969theory], com o R3 como a zona de revisão manual, e [li2011temporal], com o tempo como evidência;
  - preprints: nenhum.

**Próximo passo, depois do "ok":**
1. `aprovar` com o arquivo da K2 (prévia e SIM);
2. `coletar` de novo, que baixa só os documentos dos 22 FIIs (cerca de 5,1 mil, por volta de 1h30);
3. `publicar` a `cd03_v2`.

O CD04 2.1.0 é preparado durante esse `coletar`.

**Situação:** aguardando o "ok" para a K2a, ou outra escolha.
