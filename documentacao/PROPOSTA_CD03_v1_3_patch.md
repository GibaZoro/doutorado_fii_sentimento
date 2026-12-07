# Proposta — patch CD03 v1.3: conflito de ISIN na CVM e registro de decisões de identidade

- Data: 11/11/2026
- Script: `scripts/cd03_coletar_documentos_fnet.py`
- Base: v1.2 (sha256 `91e1bed0…`)
- Candidata: v1.3 (sha256 `937a9fdb…`)
- Situação: **aguarda aprovação**, tanto do patch quanto das duas decisões em `cd03_decisoes_identidade.csv`. Nada foi alterado no projeto.

## 1. Problema

A pré-visualização da v1.2 alertou dois pares. Os metadados mostram que os dois CNPJs "novos" são **outros fundos**, e não sucessores dos FIIs.

### KISU11 — CNPJ 65.923.811/0001-00

- Na CVM, esse CNPJ aparece como "FII RIVIERA RESIDENCIAL RESPONSABILIDADE LIMITADA".
- No FNET, ele é o "FUNDO DE INVESTIMENTO IMOBILIÁRIO RIVIERA RESIDENCIAL", com pregão "FII RRES".
- Foi constituído em 30/03/2026 (id 1147625) e tem oferta própria.
- O CNPJ 36.669.660/0001-07, do Kilima, **continua** informando o mesmo ISIN BRKISUCTF000 até 2026-09 e publicando no FNET até 15/10/2026.
- Os dois CNPJs se sobrepõem em 5 meses, de 2026-05 a 2026-09.

### TRXF11 — CNPJ 63.134.454/0001-75

- Na CVM e no FNET, esse CNPJ aparece como "LIQUIDEZ PROJETOS GD", uma classe sem nome de pregão.
- A primeira entrega no FNET foi em 29/10/2025 (instrumento de emissão de cotas, id 1023560).
- O CNPJ 28.548.288/0001-52, da TRX Real Estate, continua informando o ISIN BRTRXFCTF003 até 2026-09 e publicando até 06/11/2026.
- Os dois CNPJs se sobrepõem em 11 meses, de 2025-11 a 2026-09.

### Causa

- O campo `Codigo_ISIN` do informe mensal da CVM nem sempre é confiável: outro fundo pode declarar o ISIN de um FII listado.
- Na amostra piloto, isso ocorreu em 2 dos 20 FIIs.
- O estágio 0 aceitava qualquer CNPJ ligado ao ISIN. Por isso, os documentos desses outros fundos seriam atribuídos ao KISU11 e ao TRXF11.

### Scripts do núcleo do mestrado (conferência só de leitura)

- **02c:** fica com o primeiro CNPJ visto, a partir de 2021. Aqui, escolhe o certo.
- **03:** fica com o menor número de CNPJ entre os candidatos. Aqui, também escolhe o certo, mas por acaso.
- O comentário no próprio 03 registra 87 ISINs com mais de um CNPJ. Proponho registrar isso como pendência de auditoria. Este patch não altera esses scripts.

## 2. Alteração proposta

### 1. Estágio 0: detecção de sobreposição

Para cada FII, CNPJs distintos que informam o **mesmo ISIN no mesmo mês** são marcados como sobrepostos. Duas colunas novas registram isso: `cnpjs_sobrepostos` e `sobreposicao_isin`.

Uma sucessão legítima, em que o CNPJ antigo para e o novo começa, não gera marca.

### 2. Registro versionado de decisões

O arquivo `config/cd03_decisoes_identidade.csv` é um CSV em UTF-8 com as colunas:
- `FII`, `cnpj`, `decisao` (EXCLUIR ou MANTER);
- `motivo`, `evidencias`;
- `decidido_em` (AAAA-MM-DD), `aprovado_por`.

Regras de validação:
- Campos obrigatórios não podem estar vazios.
- Um mesmo par FII × CNPJ não pode aparecer repetido.
- Um arquivo inválido interrompe a execução.

### 3. Situação de atribuição por par FII × CNPJ

| Situação | Quando | Efeito |
|---|---|---|
| `ATRIBUIDO` | Sem sobreposição; ou decisão MANTER; ou todos os CNPJs sobrepostos foram excluídos | Inventário, download e publicação normais |
| `PENDENTE_CONFLITO` | Sobreposição com CNPJ não excluído e sem decisão | Metadados coletados para análise; documentos **não** atribuídos nem baixados; **publicação bloqueada** |
| `EXCLUIDO_DECISAO` | Decisão EXCLUIR | Não é consultado nem atribuído; metadados já coletados ficam na camada bruta, fora do inventário |

### 4. Publicação

- Nova saída: `cd03_decisoes_identidade.csv`, uma cópia do registro aplicado.
- O registro entra nos insumos do manifesto, com seu sha256.
- Novas contagens: `pares_conflito_pendente`, `pares_excluidos_decisao` e `decisoes_identidade`.
- A tabela de identidade ganha `situacao_atribuicao` e cobre os pares atribuídos e pendentes.

### 5. Linha de comando

- `--decisoes` passa o caminho do registro; o padrão é o arquivo acima.
- `VERSAO = "CD03_v1_3"`.

## 3. Decisões propostas (`cd03_decisoes_identidade.csv`)

| FII | CNPJ | Decisão | Base |
|---|---|---|---|
| KISU11 | 65.923.811/0001-00 | EXCLUIR | Riviera Residencial (FII RRES); Kilima ativo no mesmo período |
| TRXF11 | 63.134.454/0001-75 | EXCLUIR | Liquidez Projetos GD; TRX Real Estate ativo no mesmo período |

Os ids do FNET e os nomes na CVM estão no arquivo. **Copiar o arquivo para `config/` registra a sua aprovação**, e ele passa a ser uma entrada versionada do projeto.

Efeito esperado na amostra:
- 2 conflitos detectados (4 linhas marcadas);
- 2 pares excluídos;
- 0 pendentes;
- KISU11 e TRXF11 com um CNPJ cada;
- `pares_fii_cnpj_com_alerta_pregao` cai de 3 para 0.

## 4. Testes (self-test: 14 grupos)

- Os 12 grupos anteriores continuam.
- **Grupo novo: estágio 0 com o FII simulado EEEE11.**
  - O CNPJ 91 e o 92 informam o mesmo ISIN em 2025-04, então há sobreposição.
  - O CNPJ 93 sucede o 91 sem sobreposição.
  - Sem decisão: 91 e 92 ficam `PENDENTE_CONFLITO` e 93 fica `ATRIBUIDO`.
  - Com EXCLUIR para o 92: o 92 fica `EXCLUIDO_DECISAO` e o 91 fica `ATRIBUIDO`.
  - O CNPJ excluído não é consultado no FNET. O servidor simulado falharia se fosse.
  - Uma decisão sobre par inexistente gera aviso.
  - Cinco registros inválidos são recusados: decisão desconhecida, motivo vazio, data fora do formato, CNPJ curto e par repetido.
- **Grupo novo: publicação.**
  - Sem registro de decisões, a execução retorna o código 2 e não cria a pasta.
  - Com registro, publica; o manifesto traz `(1 excluído, 0 pendentes, 2 decisões)`.
  - O inventário publicado não contém o CNPJ excluído.
- Resultado no contêiner (Python 3.13, pandas 3.0.5) e na VM de apoio (Python 3.10, pandas 2.3.3): **APROVADO**.
- O self-test do projeto, com pyarrow, é a conferência definitiva.

## 5. Riscos

- **Sobreposição de um mês numa sucessão legítima** (os dois CNPJs entregam o informe do mês de transição) gera conflito e exige decisão MANTER. É conservador, mas visível.
- **Na escala de 346 FIIs** o número de conflitos é desconhecido. A detecção é automática, mas a resolução é manual e registrada. Se o volume for grande, uma regra automática com evidência do FNET pode ser proposta depois.
- **Originais na camada bruta:** se o download completo já tiver rodado com a v1.2, os originais D1 desses dois CNPJs (algumas dezenas, no máximo) ficam na camada bruta, guardados pelo número do documento. Eles não entram no inventário nem nos downloads publicados.

## 6. Instalação

- A v1.2 vai para `archive/CD03_R03_20261111/`.
- A v1.3 entra **somente se o self-test passar**.
- O registro de decisões vai para `config/` com `--update=none`, sem sobrescrever.
