# Projeto Glaciano — Mestrado

Previsão explicável multi-horizonte de retornos em FIIs brasileiros
com painel semanal auditável.

**Pergunta científica:** quais blocos informacionais melhoram a previsão fora da
amostra de retornos de FIIs brasileiros?

## Documentos de referência

| Arquivo | Papel |
|---|---|
| `DESENHO_ESTRUTURA.md` | árvore, fluxo de dados e contrato dos scripts |
| `Arquitetura completa da seção de Resultados.md` | camada científica 17a_RM–17g_RM |
| `DICIONARIO_VARIAVEIS.md` | as 85 variáveis brutas — **gerado, não editar** |
| `config/config.yaml` | parâmetros — fonte única |

## Execução

Fase 1, na ordem — do 03 em diante exige o venv de `env/requirements.txt`:

```bash
python3 scripts/00_criar_estrutura_e_manifesto.py      # estrutura + manifesto
python3 scripts/01_coletar_dados_okanebox.py           # coleta bruta
python3 scripts/02_achatar_validar_dados_brutos.py     # CSVs, dicionário, validação
python3 scripts/02c_reconciliar_proventos_b3_cvm.py    # proventos contra B3 e CVM/FNET
python3 scripts/03_construir_painel_semanal_amplo.py   # painel semanal W-FRI
python3 scripts/04_auditar_painel_amplo.py             # cobertura, flags, chaves
python3 scripts/05_construir_painel_mercado_minimo.py  # universo operacional
python3 scripts/06_integrar_macro_financeiro.py        # bloco macro por divulgação
python3 scripts/07_gerar_features_temporais.py         # features, as-of para D/A/I
python3 scripts/08_definir_targets_horizontes.py       # targets multi-horizonte
python3 scripts/09_criar_splits_walk_forward.py        # janelas com embargo
python3 scripts/10_preprocessar_modelagem.py           # matrizes sem vazamento
```

Depois de alterar qualquer contrato, rode o teste da cadeia antes de regerar o
manifesto — ver abaixo.

## Fases

| Fase | Nome | Scripts |
|---:|---|---|
| 1 | Construção do corpus | `00`–`10` — **FECHADA em 03/09/2026** |
| 2 | Previsão fora da amostra | `11`–`13` — em curso |
| 3 | Contribuição dos blocos | `14` |
| 4 | Explicabilidade e inferência | `15`–`17` |
| 5 | Consolidação científica | `RM01`–`RM07` |
| 6 | Artigo e pacote final | `18`–`23` |

A fase organiza o trabalho; a numeração dos scripts permanece canônica.

Estado: Fase 1 fechada, corpus congelado em `archive/CONGELAMENTO_FASE1_20260903.json`.
Ver `MANIFESTO_SCRIPTS.md` para a cadeia completa e o detalhamento de cada fase.

Depois de alterar qualquer contrato em `src/glaciano/manifesto.py`:

```bash
python3 tests/test_pipeline_dependency_contract.py    # cadeia produtor → artefato → consumidor
python3 scripts/00_criar_estrutura_e_manifesto.py     # regenera o manifesto
```

Os scripts 12, 14 e 15 rodam em Colab; os demais, localmente.

## Regras invioláveis

1. `data/raw/` é imutável — só o script 01 escreve lá.
2. Anti-vazamento é estrutural: estatísticas ajustadas somente na janela de treino.
3. Nenhum resultado científico nasce nos scripts 18–21.
4. Todo número publicado existe antes num CSV da família `17a_RM`–`17g_RM`.
5. Nada é descartado em silêncio: exclusão sem registro é proibida.
6. Precisão integral até o script 19; arredondamento só em 20 e 21.
