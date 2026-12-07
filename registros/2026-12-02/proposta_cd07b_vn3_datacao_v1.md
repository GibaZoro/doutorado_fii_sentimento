# Proposta — V-N3' reprovada: análise e opções para a datação das notícias, versão 1

- **Data:** 02/12/2026, 07h32.
- **Situação:** **aprovada** com "ok V1a, V2a e V3a" às 07h46 de 02/12 (registro P12, seção N8ce). A implementação tem proposta própria: `claude/proposta_cd07b_datas_impl_v1.md`.
- **Origem:** a V-N3' foi gravada às 07h02 de 02/12 como REPROVADA (registro P12, seção N8cc). A consequência pré-registrada (proposta CD07b v2, seção 5) é: "se o critério falhar, a análise principal usa só as notícias com evidência, datadas por ela".
- **Entradas da análise** (só tabelas sem texto, no ambiente de análise do Claude):
  - `cd07b_vn3.csv` do espelho (8b4fbfad…);
  - metadados v4 do espelho (`cd07b_textos_meta.csv`, 43052edf…), só as colunas de fonte, URL e datas.
- **Natureza:** a análise foi feita depois do resultado e não estava pré-registrada. Ela serve para entender a reprovação e escolher o caminho. Não muda o resultado da V-N3'.

## 1. Resultado da V-N3', em resumo

| | Notícias |
|---|---|
| confirma (primeira evidência até 7 dias depois da data declarada D) | 63 |
| tardia (primeira evidência mais de 7 dias depois de D) | 99 |
| sem evidência | 38 |

- Critério: 63 de 162 = 0,389 (Wilson 0,317 a 0,466), contra ≥ 0,90 com limite inferior ≥ 0,85. Reprovada.
- T − D entre as com evidência: mediana de 23,9 dias pelo script. Com interpolação linear, a mediana é 23,4 dias; a diferença vem só da definição de mediana.

## 2. Por que reprovou: o que as tabelas mostram

**2.1 As datas declaradas são coerentes entre as fontes do próprio site.** Nas 38.668 notícias da população da V-N3':
- 28.842 (75%) têm a data da API do WordPress, isto é, a data gravada no sistema do site;
- 9.810 (25%) têm a data do JSON-LD do artigo;
- 16 têm a data pelo htmldate;
- a data da API e a da página discordam em só 3 notícias.

Isso mostra que a extração está certa. Não prova que o site publicou na data que declara.

**2.2 Quase nenhuma evidência contradiz a data na direção perigosa.** Só 1 de 162 notícias teve evidência mais de 1 dia antes da data declarada. O título da captura mais antiga confere em 146 de 161.

**2.3 A página inicial mostra que a própria URL foi arquivada tarde.**
- 11 notícias foram confirmadas pela página inicial ou pela listagem (E2): o link já estava numa captura de até 7 dias depois de D.
- Para essas 11, a primeira captura da própria URL (E1) veio de 11 a 818 dias depois de D. Só com a E1, seriam 10 tardias e 1 sem evidência.
- É uma observação direta: nesses casos, "tardia" pela E1 é atraso do arquivo, não erro de data.
- A E2 só foi tentada quando a E1 não confirmava. Ela leu no máximo 3 capturas por notícia, começando 1 dia antes de D. Para 53 das 99 tardias não havia nenhuma captura da página inicial ou da listagem na janela, e essas ficam sem como separar os dois casos.

**2.4 Sites muito arquivados confirmam; pouco arquivados ficam tardios.**
- moneytimes: 11 de 15 confirmam, com mediana de 3 capturas da URL;
- infomoney: 10 de 12, com mediana de 5 capturas;
- fiis: 8 de 33, com mediana de 1,5 captura. É 30% do corpus;
- statusinvest: 0 de 8, com mediana de 1 captura.

A correlação de Spearman entre a mediana de capturas da fonte e a taxa de confirmação é 0,40 (p = 0,09; 19 fontes com pelo menos 3 notícias com evidência). A contagem de capturas é limitada a 5 pelo script.

**2.5 As tardias são, em geral, muito tardias.** Entre as 99 tardias, a mediana de T − D é 43 dias, e 20 passam de 1 ano. Erro de data declarada dessa ordem seria raro num site de notícias; atraso de arquivamento dessa ordem é comum.

**Literatura sobre o arquivo:**
- os arquivos públicos guardam só parte da web, com grande variação entre sites [ainsworth2011archived];
- a primeira captura num arquivo não serve sozinha para datar a criação de uma página: nem tudo é arquivado, e o arquivo pode chegar muito depois [salaheldeen2013carbon].

**Leitura do Claude:**
- a reprovação vem sobretudo de uma hipótese auxiliar do teste que se mostrou falsa: a de que o Wayback arquiva a notícia em até 7 dias;
- os dados não mostram datas erradas, mas também não provam que estão certas. Para 53 tardias e 38 sem evidência, este desenho não tem como saber.

## 3. O que a regra pré-registrada implica

**Sem olhar para a frente:** a evidência T é sempre igual ou posterior à publicação real. Datar por T nunca antecipa a notícia. A regra é válida.

**Custos** (estimativas ponderadas por fonte × ano da amostra):
- **cobertura:** 82,9% das notícias têm evidência. Ficam fora 17%, concentradas em poucas fontes; o acionista tem 10 de 12 sem evidência e é 6,9% do corpus;
- **atraso:** entre as com evidência, T − D tem p25 de 0,7 dia, mediana de 21 dias, p75 de 51 dias e p90 de 330 dias. Cerca de 59% delas mudam de semana no painel;
- **o atraso depende da fonte:** cai mais nas fontes pouco arquivadas. A data passa a refletir em parte o arquivamento, e não só a notícia;
- **efeito no teste:** incerteza na data do evento reduz o poder do teste, mas não cria efeito falso [ball1988eventdate]. O teste fica conservador: um efeito achado assim é crível, e a ausência de efeito fica ambígua.

**Coleta para todo o corpus:**
- **E1:** a API CDX aceita consulta por prefixo do endereço com `collapse=urlkey`, que devolve a primeira captura de cada URL [waybackcdx_doc]. Uma consulta paginada por fonte cobre milhares de notícias, então o total deve ficar em dezenas a centenas de pedidos. O número exato depende de uma sonda (`showNumPages`), com cerca de 26 pedidos;
- **E2:** são 14.503 pares fonte × dia na população. No máximo uma captura da página inicial por par dá até cerca de 14,5 mil downloads, cerca de 20 h a 1 pedido a cada 5 s, em várias sessões pelo celular. Deve ser menos, porque a E2 só é preciso quando a E1 não confirma.

## 4. Opções

**V1 — caminho da datação**

- **V1a (recomendada): seguir a regra pré-registrada.**
  - A análise principal usa só as notícias com evidência, com `available_at` = T + 7 dias, em que T é a evidência mais antiga entre E1 e E2. A defasagem de uma semana é a mesma usada hoje com a data declarada.
  - A data declarada fica no dataset, com a sua origem (API ou JSON-LD).
  - Uma análise com a data declarada entra como **sensibilidade não pré-registrada**, relatada numa tabela de desvios [willroth2024bestlaid].
  - É o caminho fiel ao pré-registro e o único sem risco de olhar para a frente. O custo é cobertura (17%) e poder.
- **V1b: desvio — data declarada na análise principal.**
  - A justificativa seria a hipótese auxiliar falseada (seção 2), um dos casos em que desviar do pré-registro pode ser legítimo [lakens2024deviate].
  - **Não é recomendada:** a decisão viria depois de ver o resultado. Para 53 tardias e 38 sem evidência, o risco de olhar para a frente continua sem medida.
- **V1c: validação nova (V-N3''), pré-registrada antes de coletar, como complemento da V1a.**
  - Amostra nova de 200, com semente nova e sem as 200 da V-N3'.
  - Evidência pela página inicial e pela listagem: todas as capturas de D a D + 7, uma por dia.
  - Mesmo critério (≥ 0,90; Wilson ≥ 0,85), calculado só nas notícias com captura da página inicial na janela.
  - Regra fixada antes: se passar, a data declarada vira a análise principal e a datação por T vira sensibilidade; se falhar, fica a V1a.
  - **Custo:** um script novo e cerca de 1.600 pedidos (2 a 3 h). As capturas servem também para a E2 da V1a.
  - **Limite:** vale só para notícias de sites com página inicial arquivada na semana. A página inicial mostra só as últimas notícias, então a ausência do link não é prova de data errada.
  - **Recomendação:** não fazer agora. Fica como opção se a V1a deixar a análise principal fraca demais.

**V2 — base do sorteio das frases de notícia do CD06**

- **V2a (recomendada):** todas as notícias do escopo principal, depois da S5 (páginas-casca), com ou sem evidência. O padrão-ouro mede se o modelo lê bem o sentimento de uma frase, e isso não depende da data. A marca de evidência entra como variável, e o sorteio do CD06 não espera a coleta da V1a.
- **V2b:** só as notícias com evidência. O padrão-ouro fica igual à base da análise principal, mas o CD06 espera a coleta de todo o corpus.

**V3 — escopo da coleta da V1a**

- **V3a (recomendada):** E1 por prefixo para todas as notícias e E2 só quando a E1 não confirma, como na V-N3'.
- **V3b:** só E1. É mais rápida (sem as cerca de 20 h da E2) e também não tem risco de olhar para a frente. Mas é um desvio na definição da evidência, e 11 de 162 notícias da amostra (6,8%) teriam evidência mais tardia ou nenhuma.

## 5. Se aprovada (V1a, V2a e V3a)

1. Script `cd07b_datas.py` 1.0.0, com proposta curta de implementação para "ok":
   - sonda (`showNumPages` por fonte);
   - E1 por prefixo;
   - E2 com cache por fonte × dia;
   - ritmo, robots.txt e paradas iguais aos da V-N3';
   - saída sem texto: URL, D, origem de D, T, origem de T e classe.
2. Conferência: a E1 por prefixo tem de reproduzir a E1 da V-N3' nas 200 notícias da amostra. Se não reproduzir, a coleta para.
3. Registro das definições ainda pendentes do pré-registro:
   - a sensibilidade "sem as notícias com marca 'atualizado em'": 79% das páginas têm data de atualização, quase sempre a `modified` do WordPress;
   - a tabela de desvios.

## 6. Fundamento

- **Information Sciences:** nada encontrado sobre datar notícias por arquivos da web (buscas de 02/12).
- **Elsevier:**
  - [ball1988eventdate] (Journal of Financial Economics): incerteza na data do evento reduz o poder dos testes de evento e pede métodos que a considerem;
  - já na bibliografia: [croushore2001realtime] (princípio das safras em tempo real).
- **Outros:**
  - [lakens2024deviate] (Collabra: Psychology): quando e como desviar de um pré-registro. Entre os casos estão as hipóteses auxiliares falseadas, e o desvio tem de ser relatado com o seu efeito na severidade do teste;
  - [willroth2024bestlaid] (Advances in Methods and Practices in Psychological Science): tabela padronizada para relatar desvios do pré-registro;
  - já na bibliografia: [salaheldeen2013carbon], [ainsworth2011archived], [waybackcdx_doc], [wilson1927] e [brown2001interval].
- **Preprints:** nenhum citado.

**Bibliografia:** 3 entradas novas em `referencias_corpus_textual_p2.bib`: [ball1988eventdate], [lakens2024deviate] e [willroth2024bestlaid].
