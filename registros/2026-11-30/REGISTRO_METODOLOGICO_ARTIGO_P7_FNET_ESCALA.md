# Registro metodológico para o artigo — Parte 7: escala do FNET para os 346 FIIs (desde 29/11/2026)

- **Atualizado em:** 30/11/2026, 16h25 (desde a seção 7.15, o registro continua na **Parte 9**, `claude/registro_metodologico_artigo_p9_cd04_escala.md`, com a numeração mantida, porque esta parte passou do tamanho de uma leitura inteira; 7.14: CD04 2.1.0 instalada; a prévia do `extrair` aprovou a V-E0 com 4.582 de 4.582, mas a trava de memória parou antes do SIM, com estimativa de 28,1 GiB, depois vista como inflada (Parte 9, seção 7.15); revisão 2.1.1, com o texto em disco, entregue às 15h43; 7.13: `cd03_v2` publicada às 12h24, com 346 FIIs, 347 CNPJs, 31 decisões e os 67.635 documentos de D1 baixados; 7.12: coleta dos 22 FIIs concluída; 7.11: CD04 revisão 2.1.0 entregue; 7.10: CD03 revisão 1.4.3; 7.9: K2a aprovada; 7.8: coleta do FNET concluída, com 57.751 documentos e 0 falhas, e decisão K2 pedida; 7.7: identidades dos 346 com a reprodução de 2 de 2; 7.6: CD03 revisão 1.4.2; 7.5: K1a e CD03 revisão 1.4.1; 7.4: a conferência da regra falhou no KISU11; 7.3: CD03 revisão 1.4.0; 7.2: J1a, J2a e J3a aprovadas; 7.1: proposta da escala).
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

**Situação:** K2a aprovada às 10h03 (seção 7.9).

## 7.9 K2a aprovada e registrada (30/11/2026, 10h03)

**Aprovação:** "ok" às 10h03 para a K2a.

**Registro** (roteiro `aprovar`, com prévia e SIM):
- 29 decisões acrescentadas a `config/cd03_decisoes_identidade.csv`, todas EXCLUIR, com data de 2026-11-30 e aprovadas por Gilberto de Melo Júnior;
- o registro tem agora 31 decisões (sha256 1829ebd2…): as 29 novas e as 2 de 11/11 (KISU11 e TRXF11);
- o registro anterior foi guardado em `archive/CD03_DECISOES_20261130T130308Z/`;
- a cópia no espelho (`cd03_v142/config_aprovado/cd03_decisoes_identidade_20261130_100249.csv`) foi conferida aqui: o sha256 bate, e há 31 linhas, 29 de 2026-11-30 e 2 de 2026-11-11.

**Próximo passo:**
1. `coletar` de novo, para os documentos dos 22 FIIs (cerca de 5,1 mil);
2. `publicar` a `cd03_v2`;
3. o CD04 2.1.0, preparado durante a coleta.

**Situação:** `coletar` liberado às 10h05.

## 7.10 O `coletar` parou na conferência do registro; CD03 revisão 1.4.3 entregue (30/11/2026, 10h14 a cerca de 10h30)

**O que aconteceu (10h14, log `coletar_20261130_101420.txt`):**
- os metadados já estavam completos: 0 CNPJs consultados, de 347;
- inventário com os pares agora atribuídos: 149.742 documentos, 67.635 em D1, ou seja, 5.302 a mais;
- o passo `identidades` parou com o código 3 ("a regra J1a NÃO reproduz as decisões já registradas"): 31 decisões conferidas e 12 reproduzidas. Nada foi gravado, e os documentos dos 22 FIIs não baixaram;
- espaço livre: 871 GiB no disco do projeto e 89 GiB no `C:`.

**Causa:** erro de implementação da conferência do registro (seção 7.3).
- Ela exigia que a regra redigisse a mesma decisão para toda decisão registrada sobre par em conflito.
- Nos pares R3 a regra, por definição, não redige nada (revisão manual), então as 19 decisões manuais da K2a nunca poderiam "concordar".
- O self-test e o ensaio não tinham decisão manual de par R3 seguida de um novo `identidades`. O G26 aprovava decisões manuais e publicava, sem rodar o `identidades` de novo.

**Correção (revisão 1.4.3; só implementação, a regra J1a não muda):**
- **decisão registrada antes da regra** (`decidido_em` anterior a 2026-11-29; é a conferência pré-registrada, com KISU11 e TRXF11): precisa ser reproduzida, mesmo que o par caia em R3. Assim, o caso da 1.4.0 continua parando;
- **decisão registrada depois da regra, em par R1 ou R2:** precisa coincidir com a redigida;
- **decisão registrada depois da regra, em par R3:** é a revisão manual prevista na J1a. Entra na tabela como `manual_R3` e fica fora da conferência;
- a contagem ganha `decisoes_manuais_r3`, e a tabela `cd03_reproducao_registro.csv` ganha `decidido_em` e `tipo`.

**Conferência com o registro real** (no contêiner, com as funções das duas revisões):
- a 1.4.2 dá 12 de 31 e falha, como no WSL;
- a 1.4.3 dá 12 de 12 (2 pré-registradas e 10 da regra) e 19 manuais R3.

**Arquivos** (`registros/2026-11-30/cd03_v143/`):
- `cd03_coletar_documentos_fnet.py` 1.4.3 (sha256 c7ce88d8…, 2.350 linhas);
- `rodar_fnet_346.sh` (95cedd4a…), que guarda a 1.4.2 em `archive/CD03_V142_20261130/`;
- `INSTRUCOES_CD03_143.md`, os diffs em relação à 1.4.2 e `testes_vm/`.

**Testes:**
- **self-test:** 14 + 13 grupos. O G27 é novo:
  - uma decisão manual de par R3, posterior à regra, é aceita;
  - a mesma decisão com data anterior à regra para o estágio (código 3);
  - uma decisão posterior que contradiz a R2 também para;
  - nas recusas, nada é gravado;
- **mutações:** 34, todas pegas; 5 são novas, da 1.4.3;
- **relógio parado:** aprovado. Na primeira versão, o G27 escolhia a pasta nova pela ordem do nome, que depende do relógio; passou a usar a diferença entre as pastas de antes e de depois;
- **ensaio do roteiro:** num projeto sintético com a 1.4.2 instalada, a 1.4.2 para (código 3) com uma decisão manual R3, como no WSL. O `instalar` guarda a 1.4.2 e instala a 1.4.3, e o `identidades` dá "REPRODUCAO: OK (1 de 1; 1 decisões manuais de pares R3)".

**Lição:** a conferência que protege a regra precisa distinguir as decisões que a regra deveria reproduzir das que ela, por desenho, deixa para a revisão manual. Nos testes, o ciclo completo (aprovar e depois rodar de novo) precisa ser exercitado.

**Situação:** entregue antes das 10h32, quando o usuário a instalou (seção 7.12). O horário de 10h45 escrito antes era uma estimativa e foi corrigido. O usuário rodou `instalar` e `coletar`, com cerca de 5,3 mil documentos.

## 7.11 CD04 revisão 2.1.0 preparada durante a coleta e entregue (30/11/2026, 10h20 a 12h30)

**O que a 2.1.0 implementa** (J2a, J3a e V-E0, seção 7.2; o método do piloto não muda):
- **`--escala346`:** lê a `cd03_v2` e publica a `cd04_v3` (texto nativo) e a `cd04_v4` (OCR); as avaliações vão para `cd04_v3_auditoria` e `cd04_v4_auditoria_v5`;
- **V-E0:** os documentos do piloto precisam sair com o mesmo sha256 de texto da `cd04_v1` (extrair) e da `cd04_v2` (OCR), em 100% deles. A referência é conferida pelo sha256 do manifesto dela. Se um documento difere ou falta, nada é publicado (código 3), também na prévia;
- **J2a:** limiar de confiança fixo em 87. A V3 roda só como diagnóstico, só com páginas dos fundos novos (semente 20261133). O limiar que ela acharia e o status dela ficam no manifesto;
- **J3a:** as amostras V2', V4' e V5' saem só de documentos fora da publicação do piloto (sementes 20261130 e 20261135). Os critérios fixados antes ficam no manifesto: V2' COMPLETO ≥ 0,80 nas sorteadas (com Wilson), V4' revocação ≥ 0,90 e V5' ≥ 0,80;
- **`extrair` em paralelo** (`--workers`, processos *spawn*, resultado na ordem do id). Cada documento é independente, então o resultado não depende do número de processos. O self-test confere isso: com 1 e com 2 processos, as tabelas saem iguais;
- **arquivo de progresso** (JSON) para a barra única do roteiro;
- **página HTML de auditoria**, como a do piloto. O CSV rotulado é baixado para a pasta Downloads;
- **SIGTERM vira interrupção:** a pasta temporária da publicação é apagada e nada fica publicado pela metade (código 130).

**Roteiro `rodar_cd04_346.sh`** (`instalar`, `extrair`, `auditar`, `avaliar`, `ocr`, `estado` e `parar`):
- o `instalar` guarda a 2.0.0 em `archive/CD04_R200_20261130/`. Os dois self-tests precisam passar, com o OCR, a escala 346 e o contrato com o CD02;
- `extrair` e `ocr` fazem primeiro uma prévia só com os documentos do piloto (V-E0). A prévia mede o pico de memória e estima a memória e o tempo da execução completa: parte fixa do Python + (pico − parte fixa) × razão de volume × 2. Se a estimativa passar de 85% da memória disponível, o roteiro para antes do SIM. A trava existe porque a escala é de 67.635 documentos em D1, 14,8 vezes o piloto;
- com SIM, o trabalho roda em segundo plano, separado do terminal, com a barra única;
- o espelho recebe só o manifesto, as tabelas sem texto e a página de auditoria com as imagens. Os parquets com texto ficam no WSL.

**Testes:**
- **self-test:** os grupos da 2.0.0 mais a escala 346:
  - V-E0 com 17 de 17;
  - V2', V3 e V5' só com fundos novos;
  - 1 e 2 processos dão o mesmo resultado;
  - limiar fixo; outro limiar reprova a V-E0;
  - página HTML com escape;
  - referência adulterada dá código 2 e referência falsa, código 3;
  - o `--so-piloto` não publica;
- **mutações:** 16 regras novas mudadas de propósito, todas pegas: amostras com o piloto, V-E0 sempre aprovada ou ignorando ausentes, publicação com V-E0 reprovada, limiar fixo ignorado, ordem dos processos, critério e semente da V2', HTML sem escape, referência sem conferência e evidência do CD02 com `cd03_v1` fixo. Foram rodadas de novo depois do acréscimo do SIGTERM;
- **ensaio do roteiro**, com 31 verificações, num projeto sintético:
  - o projeto tem a 2.0.0 instalada e as referências `cd04_v1` e `cd04_v2` publicadas pelo mesmo código;
  - o fluxo inteiro: `instalar` (duas vezes), `extrair` (prévia, NAO, SIM), `auditar`, `avaliar v2` e `avaliar v5` (o CSV mais novo de Downloads), `ocr`, `estado` e `parar`;
  - um `parar` no meio da extração: código 130, nada publicado e nenhuma pasta temporária;
  - uma V-E0 reprovada para antes do SIM;
  - a primeira rodada achou 1 falha: o `parar` matava também o bash do segundo plano, que não chegava a registrar o código. Foi corrigido: o bash espera o Python terminar e registra o código.

**Arquivos** (`registros/2026-11-30/cd04_v210/`):
- `cd04_extrair_texto_fnet.py` 2.1.0;
- `rodar_cd04_346.sh`;
- `INSTRUCOES_CD04_210.md`;
- `diff_200_210.txt`;
- `testes_vm/`.

**Situação:** entregue às 12h30, com `sha256sum -c` conferido no espelho. O CD04 só roda depois do `publicar` da `cd03_v2`.

## 7.12 CD03 1.4.3 instalada; coleta dos 22 FIIs concluída (30/11/2026, 10h32 a 11h51)

**Instalação** (log no espelho, `cd03_v143/logs/`):
- 1.4.2 guardada em `archive/CD03_V142_20261130/`;
- self-tests aprovados;
- Python 3.12.3, pandas 3.0.5, pyarrow 25.0.1.

**`coletar`** (`logs/cd03_346/coletar_20261130_103227.txt`; 1h18):
- **metadados:** completos, com 0 de 347 CNPJs a consultar;
- **identidades:** REPRODUÇÃO OK, com 12 de 12 conferidas (2 pré-registradas e 10 da regra) e 19 decisões manuais de pares R3 fora da conferência;
  - 346 FIIs, todos com CNPJ;
  - 371 CNPJs;
  - 24 FIIs com conflito, em 48 pares (R2 12 e R3 36);
  - 0 decisões novas redigidas;
- **documentos:** **5.302 de 5.302 baixados, 0 falhas,** 0 alertas de identidade. A estimativa era de 4,4 GiB;
- **inventário:** 149.742 documentos distintos, 67.635 em D1, **todos baixados** (62.333 antes e 5.302 agora);
- **espaço livre:** 871,5 GiB no disco do projeto e 89,7 GiB no `C:`;
- identidades com a evidência do FNET copiadas para o espelho: `identidades/20261130T133302Z_8e1350/`.

**Situação:** coleta do FNET encerrada. O próximo passo é o `publicar` da `cd03_v2`.

## 7.13 `cd03_v2` publicada (30/11/2026, 12h20 a 12h24)

**Comando:** `rodar_fnet_346.sh publicar`, com a 1.4.3 (log `logs/cd03_346/publicar_20261130_122042.txt`; cópia no espelho em `registros/2026-11-30/cd03_v143/logs/`). Publicado em `data/text_corpus/registry/cd03_v2` (manifesto de 15:24:53 UTC).

**Contagens do manifesto:**
- 346 FIIs, 0 sem CNPJ;
- 347 CNPJs atribuídos, 0 sem coleta completa;
- 0 pares em conflito pendentes; 31 pares excluídos por decisão (registro de 31 decisões, sha256 1829ebd2…);
- inventário com 149.742 documentos; **67.635 em D1, todos baixados**, com 0 falhas e 0 pendentes;
- 0 alertas de identidade, 0 datas de entrega inválidas, 0 divergências de metadados e 0 pares FII–CNPJ com alerta de pregão;
- 48 avisos, os mesmos do `identidades` (47 no log de 29/11, 18h42, mais 1 resumo):
  - 47 de "CNPJ obtido pela reserva" (ISIN do demonstrativo de 2026-09-01);
  - 1 com os 17 FIIs sem ISIN validado no CD01 (APXR11, BLUE11, BSLT11, EGDB11, EGYR11, FIVN11, GCDL11, GSRF11, HCST11, HOMS11, PABY11, RCFA11, STYI11, TRPL11, TRUE11, VPPR11 e VVCO11), que são os 17 de 346 do `cd01_v1` (329 com ISIN validado).

**Arquivos publicados** (sha256 no manifesto): `cd03_inventario_fnet.parquet`, `cd03_downloads.parquet`, `cd03_cnpjs_fii.parquet`, `cd03_identidade.csv`, `cd03_cobertura.csv` e `cd03_decisoes_identidade.csv`. O espelho recebeu o manifesto e os três CSV (`cd03_v143/cd03_v2/`); o `sha256sum -c` da lista do WSL deu OK nos 4 arquivos, conferido pelo Claude às 12h40.

**Situação:** a camada de documentos do FNET para os 346 está fechada. O próximo passo é o CD04 2.1.0: `instalar` e `extrair` (prévia da V-E0 com o piloto, estimativa de memória e tempo, e só então o SIM).

## 7.14 CD04 2.1.0 instalada; prévia parada pela memória; revisão 2.1.1 com o texto em disco (30/11/2026, 13h07 a 15h45)

**Execução da 2.1.0 no WSL** (tela colada pelo usuário às 13h07):
- `instalar`: self-test aprovado (2.1.0), 12 processos, 12,2 GiB de memória disponível;
- `extrair`, prévia só com o piloto: **V-E0 aprovada, 4.582 de 4.582**; pico de 1,1 GiB; estimativa de cerca de 102 min e 867 GiB livres no disco;
- **estimativa de memória para os 67.635 documentos: cerca de 28,1 GiB, contra 12,0 GiB disponíveis.** A trava de 85% parou antes do SIM, e nada foi publicado;
- a sugestão impressa pelo roteiro (`CD04_WORKERS=6`) não resolvia: a memória crescia no processo principal, que guardava o texto de todos os documentos e páginas até o fim. O Claude avisou o usuário.

**Decisão (13h13, "ok"): opção A, revisão 2.1.1.**
- O texto vai para o disco em blocos, com o mesmo método e as mesmas tabelas da 2.1.0.
- Um teste novo confere, num projeto sintético, que a 2.1.1 publica as mesmas tabelas que a 2.1.0.
- A mesma mudança vale para o OCR.

**O que a 2.1.1 muda** (só implementação):
- **`extrair`:**
  - o texto de cada documento e de cada página vai para um parquet temporário assim que sai do processo filho;
  - as tabelas com texto (documentos, páginas e entrada do CD02) são gravadas em blocos;
  - o esquema de cada tabela vem da tabela inteira sem o texto, e por isso tipos e metadados do pandas são os mesmos da 2.1.0;
- **`ocr`:**
  - a `cd04_v3` é lida sem os textos;
  - o texto nativo é lido em blocos só quando é preciso (V3 e reclassificação, documento a documento);
  - as páginas da `cd04_v4` são gravadas em blocos;
- **ao fim:** a linha `MEMORIA: principal_kb=... filhos_kb=...`. O roteiro estima com ela e com a queda da memória livre medida durante a prévia;
- **roteiro:**
  - guarda a 2.1.0 em `archive/CD04_R210_20261130/` (ou a 2.0.0 em `CD04_R200`);
  - exige também a conferência "textos em disco" do self-test.

**Achado nos testes do Claude (memória):**
- **primeira versão:** os blocos fechavam só por linhas (2.000). Num projeto sintético com 100 e 400 documentos longos, ela não reduzia a memória: na gravação, o crescimento era de +291 MB, contra +154 MB na 2.1.0. Com documentos longos, um bloco de 2.000 linhas junta texto demais;
- **correção, antes da entrega:** o bloco fecha com 2.000 linhas ou com 4 milhões de caracteres de texto, o que vier primeiro. A leitura passou a ser em lotes de 256 linhas;
- **medida depois da correção** (`testes/memoria_escala.txt`; pico do processo principal, de 100 para 400 documentos novos, com 5,5 e 22 milhões de caracteres):
  - 2.1.0: prévia +47 MB e gravação +152 MB;
  - 2.1.1: prévia +10 MB e gravação +37 MB;
  - o que sobra são os metadados de documentos e páginas.

**Testes** (contêiner do Claude; desde as 14h30, com 2 núcleos):
- **self-test:** aprovado. A parte "textos em disco" confere:
  - a gravação em blocos, por linhas e por caracteres, contra a tabela inteira;
  - a ordem dos textos e a leitura leve igual à da 2.1.0;
  - a reclassificação documento a documento;
  - o texto de documento lido da v1 (com um marcador);
  - página sem documento como erro;
  - a entrada do CD02 e a auditoria V2 com o texto das tabelas;
- **igualdade 2.1.0 × 2.1.1 no mesmo projeto sintético** (`testes/igualdade_210_211.txt`):
  - `extrair` e `ocr` da escala 346 e do caminho do piloto: 6 publicações, 196 arquivos e 33 parquets;
  - todas as tabelas iguais (valores, tipos, esquema e metadados);
  - só diferem o tempo do OCR (coluna `segundos`) e os campos do manifesto de data, script e sha256;
  - **IGUALDADE OK**;
- **mutações** (`testes/mutacoes_cd04_211.txt`): as 14 da 2.1.1, todas pegas.
  - Rodaram em 3 partes, por causa dos reinícios do contêiner: 1 a 3; 4 a 14; e 4, 6, 8 e 9 de novo.
  - Na parte 2, 4 escaparam: texto do documento da v1 não lido, página sem documento aceita, auditoria V2 sem o texto e entrada do CD02 com o texto vazio. O self-test ganhou as conferências que faltavam, e as 4 foram pegas na parte 3.
  - A linha de resumo da parte 2 ("pegas: 7; escaparam: 7") conta como escapadas as 3 mutações que não rodaram nela (as da parte 1). Valem as linhas de cada mutação: 7 pegas e 4 escapadas na parte 2.
  - As 16 da 2.1.0 tinham sido pegas na entrega da 2.1.0; 4 delas foram repetidas aqui, todas pegas;
- **ensaio do roteiro** (`testes/ensaio_roteiro_211.txt`): **35 de 35 verificações**, em projetos sintéticos:
  - projeto A, com a 2.1.0 instalada: `instalar` (a 2.1.0 guardada em `archive/CD04_R210_20261130/`; de novo, já instalada), `extrair` (prévia com a V-E0, as estimativas de memória e tempo e os picos medidos; NAO não publica; SIM publica em segundo plano; de novo, nada refeito), `auditar`, `avaliar v2`, `ocr`, `avaliar v5`, `estado` e `parar` sem trabalho. No espelho, só manifestos e tabelas sem texto; nenhuma pasta temporária de textos fica para trás;
  - projeto B: `parar` no meio da extração, com o código 130, nada publicado e nenhuma pasta temporária;
  - projeto C: V-E0 reprovada na prévia, que para antes do SIM;
  - projeto D: `instalar` sobre a 2.0.0 (guardada em `CD04_R200`) e sobre um CD04 desconhecido (para);
  - a primeira rodada parou num erro do roteiro (`LOGS: unbound variable`): o arquivo da memória da prévia era definido antes da pasta de logs. A linha foi movida para depois, antes da entrega.

**Limitação de ambiente registrada:** o contêiner do Claude foi reiniciado duas vezes durante os testes (de 16 para 2 núcleos). Os testes longos passaram a rodar em partes, e os resultados parciais estão guardados em `testes/`.

**Entrega** (`registros/2026-11-30/cd04_v211/`; `sha256sum -c` conferido no espelho às 15h43):
- `cd04_extrair_texto_fnet.py` 2.1.1 (sha256 c6fa428d…, 3.450 linhas);
- `rodar_cd04_346.sh` (10c62255…);
- `INSTRUCOES_CD04_211.md` (2d64c869…);
- `diff_210_211.txt` (46fc56c6…);
- `testes/`, com o self-test, a igualdade, a memória, as mutações e o ensaio.

**Comandos passados ao usuário:** `instalar` e `extrair`, só depois do fim do `limpar` da limpeza 1.0.1 das notícias (Parte 8), para os dois não disputarem memória. Na primeira vez, responder NAO na prévia e mandar a tela (V-E0 e estimativas).

**Situação:** entregue às 15h43. Instalada às 15h57; a prévia parou na trava de memória (seção 7.15, na Parte 9).
