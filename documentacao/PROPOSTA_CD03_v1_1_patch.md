# PROPOSTA CD03 v1.1 — patch do estágio 0 e verificação de identidade

**Data:** 11/11/2026 · **Estado:** para aprovação; código não alterado.

## Problema
RECD11 ficou `SEM_CNPJ`: seu ISIN validado em proventos (BRRECDCTF004) não aparece nos informes mensais da CVM. O ISIN declarado nos demonstrativos (BR0HV6CTF003) aparece, ligado ao CNPJ 53.260.548/0001-37 ("REC FUNDO DE CRI COTAS AMORTIZAVEIS - FII", 2024–2026). O mesmo nome foi usado pelo RECM11 em 2024, mas com CNPJ diferente (56.430.935/0001-62) — é o caso de nome compartilhado; o nome não pode decidir a identidade.

## Fundamento
- O 02c, já aprovado no núcleo, resolve o CNPJ pelo ISIN dos demonstrativos, priorizando o informe mais recente (fundos que mudaram de nome carregam ISIN antigo nos informes velhos — caso ALZC11).
- O FNET devolve `nomePregao` e `informacoesAdicionais` (ex.: "FII MGRI") em cada documento: evidência independente do CNPJ consultado para conferir a identidade.

## Alteração
1. **Estágio 0, reserva:** somente para FII sem CNPJ pelo caminho principal, usar o ISIN do demonstrativo **mais recente** (`data/raw/okanebox/<FII>/01_demonstrativos.json`) → CNPJ na CVM. Linhas marcadas `origem = cvm_inf_mensal_via_demonstrativo:<coluna>` e `status = RESERVA_ISIN_DEMONSTRATIVO`.
2. **Verificação de identidade (publicação e pré-visualização):** por FII × CNPJ, proporção de documentos cujo `nomePregao` ou `informacoesAdicionais` contém o código do FII sem o sufixo numérico (ex.: "RECD"). Apenas diagnóstico: nenhum documento é excluído. Nova tabela `cd03_identidade.csv`.

## Efeito nas interfaces
Somente o CD03. Saídas existentes inalteradas; uma tabela nova. Camada bruta já coletada continua válida (o estágio 1 só consulta o CNPJ novo).

## Testes (acrescentados ao `--self-test`)
- FII sem ISIN validado na CVM, com dois demonstrativos de ISINs diferentes → usa o mais recente; marca a origem de reserva.
- FII que já tem CNPJ pelo caminho principal → reserva não é usada.
- Verificação de identidade: documentos com e sem o código no `nomePregao` → proporção correta.

## Riscos
- ISIN de demonstrativo errado (dado de terceiro) → mitigado por usar só o mais recente, só como reserva, marcado, e pela verificação de identidade do item 2.
