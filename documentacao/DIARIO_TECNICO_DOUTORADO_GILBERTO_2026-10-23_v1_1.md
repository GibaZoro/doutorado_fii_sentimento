# Diário técnico e metodológico — Doutorado_Gilberto

**Versão:** 1.1 — fechamento de 23/10/2026; ponto de retomada previsto para 24/10/2026  
**Natureza:** documento vivo; registro de proveniência, execução, decisões, incidentes, resultados de auditoria e próximos passos.  
**Estado da execução real:** script 01 concluído; script 02 concluído com 1 anomalia de unicidade diagnosticada; script 02c executado até CVM e B3; FNET e reconciliação pendentes; script 03 **não executado** nesta execução.  
**Objetivo de uso:** apoiar a escrita da tese/artigos, a reprodutibilidade computacional e a preparação para arguição. Não substitui os artefatos brutos, os manifestos de execução ou os documentos de decisão científica.

> **Convenção de evidências**  
> **[M] Manifesto/relatório recebido:** fato comprovado por artefato de execução enviado.  
> **[T] Terminal/inspeção informados:** saída ou inspeção relatada pelo pesquisador; evidência direta, mas sem arquivo de manifesto específico anexado.  
> **[C] Código/configuração:** capacidade ou regra confirmada no projeto, mas que não necessariamente foi executada sobre a base completa.  
> **[P] Planejamento/proposta:** decisão/ação futura ainda não executada ou não validada empiricamente.  
> **[H] Histórico do projeto:** síntese de decisões e implementações anteriores à atual rodada de coleta; não confundir com resultados de execução atual.

---

## 1. Contexto da pesquisa e separação das contribuições

**Núcleo herdado de Glaciano:** scripts 00–23, usados como fundamento metodológico e operacional. O objetivo do doutorado é obter **reprodutibilidade metodológica**, não obrigatoriamente reproduzir exatamente os valores numéricos da pesquisa original: a data da coleta, atualizações na API, revisões de dados e ambiente computacional podem provocar diferenças, que precisam ser documentadas.

**Contribuição própria do doutorado:** extensões planejadas nos scripts 24–42, contemplando informação textual/sentimento, modelos temporais, seleção metaexplicável, retreinamento finalista, alocação dinâmica, custos, liquidez, risco e regimes de mercado. Não confundir código implementado ou testes sintéticos com resultados empíricos do doutorado.

**Perguntas científicas em níveis diferentes:**
- Mestrado: quais blocos informacionais melhoram a previsão fora da amostra de retornos dos FIIs?
- Doutorado: previsões explicáveis e estáveis podem subsidiar alocação dinâmica com resultados econômicos após custos, risco e restrições de liquidez? Qual é o valor incremental dos sinais textuais e das decisões metaexplicáveis?

**Separação do repositório [H/C]:** `src/glaciano/` concentra a base herdada; `src/gilberto/` reúne extensões; scripts operacionais estão em `scripts/`; configurações científicas em `config/`.

### 1.1. Documentos de referência e conflito de recortes temporais

- Documento anterior `Artigo_Gilberto (2).pdf`: descrevia coleta e dados principalmente de **2016–2025**, 514 códigos e quatro blocos informacionais (cotações, demonstrativos, proventos e ativos); tabela com 836.032 registros, incluindo 439.169 de ativos. Este documento corresponde a uma versão anterior, **não** deve ser tratado automaticamente como o artigo final de Glaciano.
- Documento posterior `Artigo_Glaciano.pdf`: descreve painel semanal de **08/01/2010 a 07/08/2026**, 866 semanas, conforme resultados do artigo recebido.
- `config/config.yaml` do núcleo legado registra janela analítica de **04/01/2010 a 10/08/2026**. As datas do painel semanal e o limite da configuração não são necessariamente iguais porque o painel é semanal, `W-FRI`.

**Decisão de trabalho [H/C]:** preservar o intervalo analítico congelado do núcleo herdado como referência do experimento principal e identificar separadamente eventual avaliação posterior a agosto de 2026. Confirmar a versão definitiva do artigo de Glaciano antes da redação final e registrar formalmente qualquer modificação do protocolo. A coleta bruta mais ampla não altera por si só o período analítico.

### 1.2. Parâmetros metodológicos já registrados no núcleo [C]

- Frequência do painel: semanal com fechamento em sextas-feiras (`W-FRI`).
- Janelas walk-forward: treinamento expansivo com mínimo de 260 semanas; validação de 52 semanas; teste de 52 semanas; avanço de 52 semanas; testes sem sobreposição.
- Embargo entre partições: `h` semanas, conforme horizonte preditivo.
- Horizonte principal de interesse: 1, 4, 13 e 26 semanas; 12 semanas previsto para sensibilidade.
- Alvo principal: `retorno_total`; secundário: `retorno_preco`.
- Pré-processamento ajustado exclusivamente no treino (imputação, winsorização, padronização), segundo configuração herdada.
- Teste nunca participa da seleção de atributos, hiperparâmetros ou modelos.

**Importante:** estes são parâmetros de configuração/protocolo. **Não** representam comprovação de que o pipeline 03–42 já foi executado com os novos dados.

---

## 2. Histórico da preparação do pipeline [H/C]

1. Recebidos scripts e resultados metodológicos herdados do mestrado de Glaciano; construído o plano de continuação do doutorado a partir do núcleo, sem reiniciar a pesquisa do zero.
2. Reorganizada a arquitetura em legado (`glaciano`) e extensões (`gilberto`). Desenvolvidos/ajustados scripts adicionais, com execução empírica ainda pendente.
3. Integrados os scripts 28 e 30 à partição walk-forward definida no 09; adicionadas restrições de maturação dos alvos, embargo, seleção por validação e isolamento do TEST [H]. Testes sintéticos executados na fase de desenvolvimento não substituem teste com a base real.
4. Identificada incompatibilidade no arquivo de credencial: o exemplo de `config/credenciais.json` e o formato lido pelo script 01 eram diferentes; foi gerada versão do coletor que aceita os formatos apropriados. Credenciais são privadas e **não** devem constar em diários, manifestos compartilhados nem repositórios.
5. Diagnosticada no processamento real uma duplicação integral na fonte de cotações de RBVA11 em 05/06/2026. Foi preparado ajuste do script 03 para deduplicação estritamente idêntica com auditoria; o script 03 corrigido ainda **não foi executado nesta rodada**.

**Pacotes de código discutidos no histórico, para identificação (arquivos ZIP de trabalho; versões não são resultados de modelagem):**
- `Doutorado_Gilberto_walkforward_integrado_15_10_2026.zip`
- `Doutorado_Gilberto_corrigido_credencial_23_10_2026.zip`
- `Doutorado_Gilberto_ajuste_RBVA11_23_10_2026.zip`

Preservar uma cópia de segurança do projeto local antes de atualizar scripts e **não** sobrescrever pastas reais `data/`, `models/`, `outputs/`, `logs/` ao descompactar versões do código.

---

## 3. Linha do tempo da execução com dados reais

### 3.1. Piloto de coleta via API OkaneBox — 23/10/2026 [T]

**Motivação:** testar autenticação e estrutura dos endpoints antes de coletar os 514 FIIs. Autenticação realizada por e-mail Premium no cabeçalho Bearer, sem registrar aqui o identificador pessoal.

Comando empregado:

```powershell
python scripts/01_coletar_dados_okanebox.py --limite 3 --data-fim 20261023 --saida data/raw/okanebox_piloto_20261023
```

**Resultados relatados:** 3 fundos completos, 1.834 registros de cotações, 89 demonstrativos, 77 proventos. Total: 2.000 registros de respostas dos três endpoints. FIIs: ADSH11, AFHF11 e AFHI11.

**Conferência da estrutura aninhada [T]:**
- ADSH11: 15 ativos e 12 imóveis;
- AFHF11: 256 ativos e 0 imóveis;
- AFHI11: 3.062 ativos e 0 imóveis.

**Conclusão limitada:** a requisição de demonstrativos preserva também as listas `ativos` e `imoveis`. Três arquivos JSON por ticker podem gerar cinco blocos tabulares posteriormente; não significa que foram descartados os ativos. Contagens aninhadas são registros, não necessariamente instrumentos únicos. `0 imóveis` na lista não implica necessariamente ausência de exposição imobiliária indireta.

**Evidência adicional:** `01_inventario_coleta__parcial.csv` compartilhado na conversa.

### 3.2. Coleta completa do universo — 23/10/2026 [M]

Comando empregado:

```powershell
python scripts/01_coletar_dados_okanebox.py --data-fim 20261023 --saida data/raw/okanebox
```

**Manifesto:** `01_coletar_dados_okanebox__20261023T181628Z.json` (horário de identificação em UTC).  
**Inventário:** `data/raw/okanebox/01_inventario_coleta.csv`.  
**Lista de universo:** `data/external/fundosListados-18-02-26.csv`.  
**Ambiente:** Python 3.10.11.  
**Período solicitado ao endpoint de cotações:** 01/01/1990 a 23/10/2026.  
**Autenticação Premium:** validada (`credencial_validada: true`).  
**Paralelismo:** quatro workers; quatro tentativas por solicitação; sem `--force`.  
**Duração:** 451,1 segundos (~7 min 31 s).

| Resultado da coleta | Quantidade |
| --- | ---: |
| Fundos processados | 514 |
| Fundos `completo` (três blocos não vazios) | 392 |
| Fundos `parcial_vazio` | 111 |
| Fundos `sem_dados` | 11 |
| Registros de cotações | 439.425 |
| Registros de demonstrativos | 35.447 |
| Registros de proventos | 13.873 |
| Total de registros nas três respostas | 488.745 |

O inventário contabiliza os arquivos coletados com hashes SHA-256 e estados por endpoint. `Completo` refere-se a disponibilidade não vazia dos três endpoints, **não** a elegibilidade científica do FII. Os 122 fundos parcialmente vazios ou sem dados não são necessariamente falhas de rede.

**Problema de identificadores a auditar:** códigos `BGS1` e `SPG2` foram sinalizados porque a lógica de construção de símbolo acrescenta `11` a códigos que não terminam com esse sufixo. Conferir com a lista de origem antes de alterar mapeamento. Não excluir de forma arbitrária.

**Diferença perante coleta histórica:** o artigo anterior descrevia 2016–2025 e menor total dos blocos comparáveis. Não atribuir aumento de registros exclusivamente a melhoria de cobertura; a extração atual inclui datas diferentes e possivelmente revisões da fonte.

**Proveniência:** hash SHA-256 do inventário registrado no manifesto do script 02: `04cdaec28cd21016e579673844c9e365ef2b95c79bf18210441d97ed0d4b6f8b`.

### 3.3. Achatamento, normalização e validação — script 02 — 23/10/2026 [M]

Comando:

```powershell
python scripts/02_achatar_validar_dados_brutos.py
```

**Manifesto:** `02_achatar_validar_dados_brutos__20261023T205646Z.json`.  
**Tempo informado pelo terminal:** 34,6 segundos.  
**Entradas:** 1.542 arquivos JSON, relativos aos 514 fundos, três JSONs por ticker.  
**Saídas tabulares:** `data/interim/csv/02_cotacoes.csv`, `02_proventos.csv`, `02_demonstrativos.csv`, `02_ativos.csv`, `02_imoveis.csv` e `02_DICIONARIO_VARIAVEIS.md`.

| Bloco | Linhas | Variáveis de origem no resultado do script |
| --- | ---: | ---: |
| Cotações | 439.425 | 8 |
| Proventos | 13.873 | 8 |
| Demonstrativos | 35.447 | 41 |
| Ativos da carteira | 494.150 | 11 |
| Imóveis | 161.654 | 17 |
| **Total** | **1.144.549** | **85 definições de variáveis por bloco** |

**Validação:** 24 verificações, 23 aprovadas, uma falha (`duplicata_FII_x_data_pregao`, n=1); zero valores fora dos tipos declarados; nenhuma múltipla versão de ativo/imóvel na mesma data indicada pelo relatório. `02_duplicatas_versao.csv` sem registros. `02_exclusoes_fundos.csv` identifica 11 fundos sem dados, 79 sem preços e 1 sem demonstrativos, além de 423 sem motivo de exclusão nessa etapa. Essas categorias não substituem a elegibilidade operacional do script 05.

**Cobertura de variáveis:** `POBSE` (`OBSERVACOES` dos proventos) totalmente vazia; nove variáveis com preenchimento inferior a 5%, segundo relatório `02_validacao_blocos.csv`. Não imputar nem excluir automaticamente sem justificativa.

**Arquivos de auditoria recebidos:**
- `outputs/reports/02_validacao_blocos.csv`;
- `outputs/reports/02_validacao_chaves.csv`;
- `outputs/reports/02_duplicatas_versao.csv`;
- `outputs/reports/02_exclusoes_fundos.csv`.

**Nota temporal:** o manifesto do 02 registra janela analítica de 04/01/2010 a 10/08/2026. Nesta etapa, a camada bruta é transformada sem eliminar automaticamente todos os registros fora da janela; recorte metodológico ocorre mais adiante.

### 3.4. Incidente INC-001: duplicata idêntica em RBVA11 — diagnosticado 23/10/2026 [T/C]

**Origem:** relatório `02_validacao_chaves.csv` marcou `FALHA` para uma repetição de `(FII, CDATA)` em cotações.

**Registro envolvido:**
- FII: `RBVA11`; data de negociação `2026-06-05`;
- Linhas 328561 e 328562 do CSV (incluindo cabeçalho na numeração reportada);
- Preço de abertura `9.35`, máximo `9.35`, mínimo `9.26`, médio `9.29`, último `9.31`;
- Quantidade `229543`; volume financeiro `2133994.42`;
- Comparação integral dos campos: **idênticos (`True`)**;
- Dentro da janela analítica: **sim**.

**Risco:** caso ambos os registros fossem somados na agregação diária→semanal, quantidade e volume desse pregão seriam duplicados e a contagem de pregões seria inflada. Não se trata de evidência de dois negócios separados.

**Resolução preparada [C], ainda não validada na execução completa [P]:** ajustar o script 03 para remover somente repetições inteiramente idênticas, antes da agregação; preservar CSV e JSON originais; registrar ocorrências no relatório `03_cotacoes_duplicatas_identicas.csv`; abortar se mesma chave trouxer valores divergentes. O código atualizado foi entregue em `Doutorado_Gilberto_ajuste_RBVA11_23_10_2026.zip`.

**Regra de integridade:** a falha original do script 02 permanecerá corretamente documentada, enquanto a ação corretiva e a trilha de auditoria deverão aparecer no 03. O incidente somente será **encerrado após a execução e verificação do script 03**.

### 3.5. Reconciliação de proventos — estágio CVM do script 02c [T]

Comando:

```powershell
python scripts/02c_reconciliar_proventos_b3_cvm.py --estagio cvm
```

**Resultado informado:** 11/11 arquivos anuais da CVM processados (2016–2026), 1.504 ISINs mapeados, 494 dos 514 fundos com CNPJ resolvido (~96,1%). Os outros 20 permanecem sem correspondência nessa busca; isto não é justificativa automática para exclusão da amostra.

**Objetivo:** associar ISIN a CNPJ. A CVM atua como tabela de identidade, não como prova conclusiva de um evento de provento específico.

### 3.6. Reconciliação de proventos — estágio B3 do script 02c [T]

Comando:

```powershell
python scripts/02c_reconciliar_proventos_b3_cvm.py --estagio b3
```

**Progresso informado:** `[514/514] ZIFI11` — fim da passagem pelos 514 códigos, não garantia de payload válido para todos.

**Auditoria local do cache:** 514 arquivos `02a_b3_supplement.json`; 511 respostas não vazias; 3 `null` (`HSRE11`, `NAVT11`, `SHOP11`). Os três JSONs originais `null` foram preservados sob nome de backup e a consulta foi repetida somente para eles, mediante reutilização dos outros 511 caches; a segunda resposta continuou `null` para os três.

**Interpretação:** cobertura de arquivos em disco = 514/514; cobertura de respostas não nulas = 511/514. Uma resposta não vazia **não prova** presença de informação suficiente para todos os ISINs ou eventos. Sem evidência adicional, não atribuir `null` à ausência de proventos nem excluir FIIs automaticamente.

**Estado da etapa B3:** encerrada com ressalva documentada. Persistência da resposta nula deverá ser considerada nas estatísticas da reconciliação final.

### 3.7. Próxima etapa ainda não executada: metadados FNET [P]

Próximo comando, dentro da raiz do projeto:

```powershell
python scripts/02c_reconciliar_proventos_b3_cvm.py --estagio fnet
```

O código relê a tabela CVM em cache e busca metadados no FNET para os fundos com CNPJ resolvido. Depois, na sequência e mediante auditoria dos resultados:

```powershell
python scripts/02c_reconciliar_proventos_b3_cvm.py --estagio docs
python scripts/02c_reconciliar_proventos_b3_cvm.py --estagio recon
```

**Não executar 03 prematuramente:** ele depende de `data/interim/02c_proventos_reconciliados.csv` e `outputs/reports/02c_exclusoes_proventos.csv`, além dos arquivos brutos e metadados CVM. A política de adjudicação de ISIN, cotas principais, recibos de subscrição e eventos ambíguos deve seguir a configuração científica herdada.

---

## 4. Situação atual do pipeline (23/10/2026)

| Etapa | Status | Comprovação / bloqueio |
| --- | --- | --- |
| Preparação do repositório e versões | Realizada [H] | ZIPs fornecidos; conferir versão local ativa |
| 01 — Piloto da OkaneBox | Concluído [T] | 3 fundos, endpoints e listas aninhadas |
| 01 — Coleta completa | Concluído [M] | 514 FIIs, manifesto e inventário |
| 02 — Achatamento/validação | Executado com ressalva [M] | 1.144.549 linhas; 1 falha de chave |
| INC-001 RBVA11 | Diagnóstico fechado; correção preparada [T/C] | Confirmar resolução na execução real do 03 |
| 02c — CVM | Executado [T] | 1.504 ISINs, 494 CNPJs resolvidos |
| 02c — B3 | Executado com ressalva [T] | 511 respostas não nulas, 3 `null` persistentes |
| 02c — FNET metadados | Pendente [P] | Próximo comando `--estagio fnet` |
| 02c — FNET documentos | Pendente [P] | `--estagio docs` |
| 02c — Reconciliação final | Pendente [P] | `--estagio recon` e auditoria |
| 03 — Painel semanal | Pendente [P] | Aguardar reconciliação e conferir deduplicação |
| 04–10 — Auditoria, features, targets, splits | Pendentes [P] | Dependem do painel válido |
| 11–23 — Núcleo preditivo herdado nesta base | Pendente [P] | Não inventar métricas ou previsões |
| 24–27 — Sentimento/texto | Planejado/implementação parcial [H/P] | Exige corpus histórico, disponibilidade temporal e validação |
| 28–30 — Modelagem temporal/seleção/reajuste | Integrações de código realizadas [H/C] | Execução empírica e insumos de validação ainda pendentes |
| 31–42 — Carteiras, risco, inferência, apresentação | Parcialmente implementado [H/P] | Sem resultados reais da atual coleta |

---

## 5. Cuidados de integridade e decisões científicas

1. **Proveniência dos dados:** preservar JSONs brutos; registrar data exata de coleta, universo de tickers, hashes e fonte; não sobrescrever versões sem backup.
2. **Não confundir endpoint com bloco:** três respostas da API produzem cinco CSVs; ativos e imóveis são listas aninhadas aos demonstrativos.
3. **Sem vazamento temporal:** usar somente informações públicas e disponíveis à semana de previsão; exigir políticas explícitas para data de referência versus data de divulgação.
4. **Retorno total e proventos:** separar cotas de recibos de subscrição; eventos ambíguos não devem ser somados por conveniência. Registrar a resolução ou a contaminação do target.
5. **Universo operacional:** não retirar fundos simplesmente por ausência de um bloco no 01 ou 02; a exclusão deve ser atribuída à regra específica e ao estágio apropriado.
6. **Duplicações:** só deduplicar automaticamente observações idênticas sob a mesma chave; chave igual com conteúdo divergente exige investigação/bloqueio, não `keep=first` arbitrário.
7. **Configuração científica:** não modificar `config/config.yaml` do núcleo congelado de modo silencioso; qualquer sensibilidade ou extensão da amostra deve ser tratada como experimento distinto e documentado.
8. **Comparações entre artigos:** usar mesma amostra, mesmas regras e mesma métrica para comparações diretas; documentar diferença de vintage dos dados e distinguir reprodução metodológica de reprodução numérica.
9. **Variáveis textuais:** notícias/relatórios devem ter controle de disponibilidade e defasagens; ausência de texto não equivale a sentimento neutro.
10. **TEST isolado:** nunca usar conjunto de teste para ajustar modelos, selecionar variáveis ou escolher estratégias. Registrar antecipadamente critérios de avaliação econômica e custos.
11. **Credenciais:** não salvar, enviar ou publicar `config/credenciais.json`, endereços de e-mail de autenticação, tokens ou cookies; jamais incluí-los em arquivos para a banca.

---

## 6. Fontes e artefatos para rastreabilidade

### 6.1. Arquivos enviados e examinados nesta conversa

| Arquivo | Função probatória |
| --- | --- |
| `01_inventario_coleta__parcial.csv` | Piloto de três FIIs |
| `01_inventario_coleta.csv` | Auditoria de coleta de 514 FIIs |
| `01_coletar_dados_okanebox__20261023T181628Z.json` | Configuração, horário UTC e contagens do script 01 |
| `02_achatar_validar_dados_brutos__20261023T205646Z.json` | Configuração, contagens, hashes e validação do 02 |
| `02_validacao_blocos.csv` | Cobertura e tipos de 85 variáveis |
| `02_validacao_chaves.csv` | 24 checagens, incluindo a violação da chave de cotações |
| `02_duplicatas_versao.csv` | Controle de múltiplas versões dos blocos aninhados |
| `02_exclusoes_fundos.csv` | Situações documentadas dos 514 fundos no 02 |

### 6.2. Evidências somente no terminal (a complementar)

- Relação dos três FIIs e ativos/imóveis aninhados do piloto;
- Diagnóstico da duplicata `RBVA11`, 05/06/2026, linhas idênticas;
- Estágio CVM, 1.504 ISINs e 494 CNPJs identificados;
- Estágio B3, 511 caches não nulos e 3 `null` persistentes.

Para elevar a qualidade da prova, preservar quando possível os caches e relatórios pertinentes e gerar checksums. Uma informação relatada no terminal é útil, mas não deve ser citada na tese como análise independente quando não tiver suporte em artefato reprodutível.

---

## 7. Texto-base provisório para a seção de Metodologia (a adaptar)

> A construção da base empírica partiu de um universo de 514 códigos de fundos de investimento imobiliário constantes de uma listagem de referência da B3 de 18 de fevereiro de 2026. Em 23 de outubro de 2026, executou-se uma coleta automatizada por meio da API OkaneBox, utilizando consultas a históricos de cotação, demonstrativos financeiros e proventos. Foram obtidos 439.425 registros de cotação, 35.447 demonstrativos e 13.873 eventos de proventos, preservando-se as respostas originais em arquivos JSON organizados por fundo e tipo de informação. Na transformação posterior, as estruturas aninhadas de demonstrativos foram desdobradas em registros de ativos da carteira e imóveis, resultando em cinco blocos tabulares e 1.144.549 linhas ao todo. Foram conduzidas auditorias de chaves, formatos, preenchimento e cobertura dos registros. A identificação dos proventos correspondentes às cotas principais foi submetida a um processo específico de reconciliação com dados da CVM, B3 e FNET, ainda em andamento na versão atual deste diário. O intervalo principal de análise, conforme a configuração herdada, compreende de 4 de janeiro de 2010 a 10 de agosto de 2026; os filtros e a avaliação preditiva sobre essa nova extração ainda não foram concluídos.

**Aviso de uso:** este parágrafo descreve a coleta e transformação **efetivamente executadas**; não contém inferência sobre acurácia, ganho econômico, resultados de modelos ou etapas que ainda não ocorreram. Atualizar ao fim da reconciliação e do painel.

---

## 8. Questões para antecipar na defesa

**Por que coletar novamente se o mestrado já tinha dados?**  
Para validar a execução independente do pipeline no ambiente local, documentar a versão da API e assegurar reprodutibilidade metodológica. Diferenças numéricas podem ocorrer por novas datas e revisões das fontes e devem ser auditadas.

**Por que três JSONs e cinco blocos?**  
Porque o endpoint de demonstrativos devolve também listas de ativos da carteira e de imóveis, posteriormente expandidas em tabelas distintas.

**Por que não excluir os fundos sem dados ou sem preços já na coleta?**  
A disponibilidade de um endpoint não é o mesmo que elegibilidade. A exclusão segue regras de suporte e liquidez no estágio apropriado e deve manter rastreabilidade.

**Por que usar B3, CVM e FNET se os proventos já estão na OkaneBox?**  
Para atribuir cada evento ao instrumento correto (cota versus recibo), evitando dupla contabilização ou distorção do retorno total e suas features relacionadas.

**Por que deduplicar a cotação de RBVA11?**  
Porque a mesma chave tinha duas linhas absolutamente idênticas. Mantê-las distorceria métricas agregadas; eliminar a repetição, com relatório e preservação do original, corrige problema da fonte sem decidir arbitrariamente entre informações divergentes.

**Por que não avançar até outubro de 2026 no teste principal?**  
A configuração herdada está congelada até agosto de 2026 e usa janelas walk-forward completas com embargo por horizonte. Um período adicional demanda protocolo de validação separado, maturação dos alvos e teste fora da amostra sem reutilizar TEST para decisões.

**O doutorado será apenas uma repetição do mestrado?**  
Não. O núcleo é usado como ponto de partida e base de comparação; a contribuição é testar informação textual, estabilidade/seleção metaexplicável, modelos adicionais e utilidade econômica de decisões de portfólio sob fricções reais.

---

## 9. Protocolo para próximas atualizações deste diário

Após **cada script/estágio**, acrescentar um registro sem apagar o anterior:

```text
DATA/HORA (com fuso):
SCRIPT, VERSÃO DO CÓDIGO / COMMIT (se disponível):
COMANDO EXATO:
AMBIENTE (Python, bibliotecas relevantes, SO):
ENTRADAS E VERSÕES (arquivos + SHA-256):
CONFIGURAÇÃO CIENTÍFICA (arquivo + SHA-256):
SAÍDAS (caminhos + SHA-256):
RESUMO DO TERMINAL:
RESULTADOS NUMÉRICOS E CONTAGENS:
VALIDAÇÕES APROVADAS/FALHAS:
INCIDENTE E CORREÇÃO (se aplicável):
STATUS: concluído / concluído com ressalva / bloqueado / pendente
PRÓXIMO PASSO:
EVIDÊNCIA ANEXA:
```

**Regra de versionamento:** manter `DIARIO_TECNICO_DOUTORADO_GILBERTO.md` como arquivo mestre no computador, preferencialmente em `documentacao/`; fazer cópias por data ou commits Git para histórico. A cada nova rodada, enviar o arquivo mestre atualizado ou continuar nesta conversa com o manifesto/terminal para gerar **nova versão integral**. O assistente não modifica automaticamente o arquivo no Windows entre conversas nem monitora execuções em segundo plano.

**Próximo item a adicionar:** resultado de `python scripts/02c_reconciliar_proventos_b3_cvm.py --estagio fnet`.


---

## 10. Fechamento da jornada de 23/10/2026 e retomada do trabalho

**Registro:** fechamento do trabalho de 23/10/2026 (America/Sao_Paulo). [T/P]  
**Próxima sessão prevista:** 24/10/2026 (ou na próxima data em que o pesquisador retomar). [P]  
**Status na pausa:** etapas 01 e 02 executadas; 02c/CVM e 02c/B3 executados; **02c/FNET, documentos, reconciliação e 03 ainda não executados** nesta rodada.  
**Não há execução automática agendada.**

### 10.1. Último resultado confirmado antes da pausa

- [T] Etapa B3 concluída para 514 tickers, com 511 respostas JSON não vazias e 3 `null` (`HSRE11`, `NAVT11`, `SHOP11`).
- [T] Uma segunda tentativa específica para os três tickers continuou retornando `null`; os arquivos originais da primeira tentativa foram preservados com extensão `.null_backup`, conforme procedimento informado ao pesquisador. A preservação deverá ser confirmada diretamente na pasta local ao retomar.
- [T] CVM mapeou 1.504 ISINs e identificou CNPJ para 494/514 fundos; 20 fundos sem correspondência devem permanecer sinalizados, não excluídos automaticamente.
- [M/T] A saída do script 02 contém 1.144.549 registros em cinco blocos e uma duplicação integral da cotação de `RBVA11` em 05/06/2026. [C] O código atualizado do script 03 deve remover somente repetições idênticas e registrar auditoria; **esse comportamento ainda não foi comprovado em execução real**.

### 10.2. Primeiro comando a executar na retomada — etapa FNET

1. Abrir `C:\Projeto\Doutorado_Gilberto` no VS Code e confirmar que o terminal está na raiz do projeto. Não recriar nem sobrescrever `data/raw`.
2. Executar **somente** o estágio de busca de metadados do FNET:

```powershell
python scripts/02c_reconciliar_proventos_b3_cvm.py --estagio fnet
```

3. Registrar integralmente o terminal e conferir, após concluir, os arquivos de cache:

```powershell
(Get-ChildItem 'data/raw/fnet' -Recurse -Filter '02a_fnet_metadados.json' -File | Measure-Object).Count
```

O número de arquivos **não equivale** ao número de consultas bem-sucedidas: conferir também `null`, listas vazias, `recordsTotal` e quantidade de documentos retornados. O estágio FNET depende do vínculo ISIN→CNPJ obtido na CVM; não precisa de dados B3 válidos para 100% dos fundos.

4. **Interromper antes de `--estagio docs`** para avaliar o retorno, especialmente cobertura por fundo, erros e cache; compartilhar terminal e, se necessário, os relatórios/arquivos de amostra sem credenciais.

### 10.3. Sequência prevista depois de validar o FNET — ainda não realizada

```powershell
python scripts/02c_reconciliar_proventos_b3_cvm.py --estagio docs
python scripts/02c_reconciliar_proventos_b3_cvm.py --estagio recon
```

**Executar cada comando somente depois da auditoria do estágio anterior.** Ao finalizar a reconciliação, avaliar `02c_proventos_reconciliados.csv`, `02c_exclusoes_proventos.csv`, classificações VALIDADO/AMBIGUO/NAO_RESOLVIDO, impactos em retorno total e restrições do protocolo herdado. Apenas após esses controles executar `03_construir_painel_semanal_amplo.py` com a versão que registra o tratamento auditável das cotações duplicadas.

### 10.4. Materiais necessários para a próxima atualização

- Este arquivo mestre em formato Markdown, para conservar as versões e seções anteriores.
- Transcrição do terminal após `--estagio fnet`.
- Eventuais logs, relatórios e manifestos gerados na nova execução.
- Relato de correções de código ou configurações executadas no computador, com versão/arquivo afetado.

**Regra de continuidade:** a próxima atualização deve **acrescentar** um registro cronológico e atualizar o quadro de status, sem substituir retroativamente evidências ou marcar etapas planejadas como executadas. Manter o núcleo de Glaciano (00–23) cientificamente congelado, documentando eventuais correções técnicas e suas justificativas.
