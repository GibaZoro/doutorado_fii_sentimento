# Plano do doutorado: scripts 00–42 (documento do usuário)

- **Origem:** arquivo `Doutorado_Gilberto.txt`, enviado pelo usuário em 04/12/2026, 17h50, durante a conversa sobre meta-explicabilidade e a divisão dos artigos. Transcrito abaixo sem alteração.
- **Uso:** referência para as propostas dos scripts 26 a 29 e para a divisão dos artigos. Pontos que afetam o dataset estão anotados no estado (`claude/estado_corpus_textual.md`, pendência 4).

---

MESTRADO  : scripts 00–23
DOUTORADO : scripts 00–42

Regra:
scripts 00–23 do doutorado = exatamente o mesmo núcleo do mestrado.
scripts 24–42 do doutorado = continuidade natural.

2. Sequência do doutorado — 00 até 42

Título operacional sugerido:
Alocação dinâmica explicável em FIIs brasileiros com sentimento textual, seleção metaexplicável, custos, liquidez e regimes macroeconômicos

Contribuição científica:
o doutorado reaproveita integralmente o mestrado e avança para decisão econômica.

Parte A — repetição integral do mestrado
| Nº | Script                                       | Procedimento                                           | Ambiente |
| -: | -------------------------------------------- | ------------------------------------------------------ | -------- |
| 00 | `00_criar_estrutura_projeto.py`              | Mesmo script do mestrado                               | Local    |
| 01 | `01_coletar_dados_okanebox.py`               | Mesmo script do mestrado                               | Local    |
| 02 | `02_validar_dados_brutos.py`                 | Mesmo script do mestrado                               | Local    |
| 03 | `03_construir_painel_semanal_amplo.py`       | Mesmo script do mestrado                               | Local    |
| 04 | `04_auditar_painel_amplo.py`                 | Mesmo script do mestrado                               | Local    |
| 05 | `05_construir_painel_mercado_minimo.py`      | Mesmo script do mestrado                               | Local    |
| 06 | `06_integrar_macro_financeiro.py`            | Mesmo script do mestrado                               | Local    |
| 07 | `07_gerar_features_temporais.py`             | Mesmo script do mestrado                               | Local    |
| 08 | `08_definir_targets_horizontes.py`           | Mesmo script do mestrado                               | Local    |
| 09 | `09_criar_splits_walk_forward.py`            | Mesmo script do mestrado                               | Local    |
| 10 | `10_preprocessar_modelagem.py`               | Mesmo script do mestrado                               | Local    |
| 11 | `11_treinar_linhas_referencia.py`            | Mesmo script do mestrado                               | Local    |
| 12 | `12_treinar_modelos_arvores.py`              | Mesmo script do mestrado                               | Colab    |
| 13 | `13_avaliar_previsoes_oos.py`                | Mesmo script do mestrado                               | Local    |
| 14 | `14_testar_ablation_blocos.py`               | Mesmo script do mestrado                               | Colab    |
| 15 | `15_explicabilidade_shap.py`                 | Mesmo script do mestrado                               | Colab    |
| 16 | `16_estabilidade_explicativa.py`             | Mesmo script do mestrado                               | Local    |
| 17 | `17_testes_estatisticos_previsao.py`         | Mesmo script do mestrado                               | Local    |
| 18 | `18_consolidar_figdata_mestrado.py`          | Mesmo script do mestrado, usado como marco do artigo 1 | Local    |
| 19 | `19_consolidar_tabdata_mestrado.py`          | Mesmo script do mestrado, usado como marco do artigo 1 | Local    |
| 20 | `20_gerar_figuras_pdf_mestrado.py`           | Mesmo script do mestrado, usado como marco do artigo 1 | Local    |
| 21 | `21_gerar_tabelas_tex_mestrado.py`           | Mesmo script do mestrado, usado como marco do artigo 1 | Local    |
| 22 | `22_relatorio_reprodutibilidade_mestrado.py` | Mesmo script do mestrado, usado como marco do artigo 1 | Local    |
| 23 | `23_montar_pacote_artigo_mestrado.py`        | Mesmo script do mestrado, usado como marco do artigo 1 | Local    |

Parte B — continuidade do doutorado
| Nº | Script                                          | Procedimento                                                                        | Ambiente        |
| -: | ----------------------------------------------- | ----------------------------------------------------------------------------------- | --------------- |
| 24 | `24_coletar_corpus_textual_fii.py`              | Coletar notícias, comunicados, relatórios gerenciais e relatórios de análise        | Local           |
| 25 | `25_vincular_entidades_textuais.py`             | Associar textos a tickers, nomes dos FIIs e datas de referência                     | Local           |
| 26 | `26_classificar_sentimento_textual.py`          | Classificar polaridade, intensidade, dispersão e volume textual                     | Colab           |
| 27 | `27_integrar_sentimento_painel.py`              | Integrar sentimento semanal ao painel preditivo com lags contra vazamento           | Local           |
| 28 | `28_treinar_modelos_temporais_sensibilidade.py` | Avaliar MLP temporal, LSTM, TCN ou TFT apenas como sensibilidade                    | Colab ou RunPod |
| 29 | `29_selecao_metaexplicavel.py`                  | Selecionar variáveis por ganho preditivo, estabilidade SHAP e ausência de vazamento | Local           |
| 30 | `30_retreinar_modelos_finalistas.py`            | Retreinar modelos finalistas com variáveis selecionadas                             | Colab           |
| 31 | `31_gerar_previsoes_portfolio.py`               | Gerar matriz semanal de retornos esperados para alocação                            | Local           |
| 32 | `32_estimar_risco_covariancia.py`               | Estimar covariância, shrinkage, downside risk e CVaR                                | Local           |
| 33 | `33_otimizar_portfolios.py`                     | Otimizar carteiras com custos, liquidez, limite por ativo e turnover                | Local           |
| 34 | `34_avaliar_portfolios_oos.py`                  | Avaliar retorno líquido, Sharpe, Sortino, drawdown, turnover e tracking             | Local           |
| 35 | `35_testes_estatisticos_portfolio.py`           | Aplicar bootstrap, SPA, Newey-West e testes de retorno econômico                    | Local           |
| 36 | `36_analise_regimes_macroeconomicos.py`         | Avaliar juros altos, queda de juros, crise, recuperação e regimes alternativos      | Local           |
| 37 | `37_consolidar_figdata_doutorado.py`            | Consolidar dados finais de figuras do doutorado em `outputs/figdata/`               | Local           |
| 38 | `38_consolidar_tabdata_doutorado.py`            | Consolidar dados finais de tabelas do doutorado em `outputs/tabdata/`               | Local           |
| 39 | `39_gerar_figuras_pdf_doutorado.py`             | Gerar figuras PDF vetoriais finais do doutorado                                     | Local           |
| 40 | `40_gerar_tabelas_tex_doutorado.py`             | Gerar tabelas `.tex` finais do doutorado                                            | Local           |
| 41 | `41_relatorio_reprodutibilidade_doutorado.py`   | Gerar hashes, versões, parâmetros e relatório reprodutível completo                 | Local           |
| 42 | `42_montar_pacote_tese_artigos_repositorio.py`  | Montar pacote final da tese, artigos e repositório computacional                    | Local           |


Cenários do doutorado
R0-D — Reprodução do mestrado
Entradas: todos os artefatos dos scripts 00–23.
Finalidade: garantir continuidade metodológica.

R1-D — Sentimento textual e seleção metaexplicável
Entradas: painel do mestrado + sentimento textual.
Métodos: SHAP, estabilidade, seleção por ganho preditivo e estabilidade.
Finalidade: testar se texto e seleção metaexplicável agregam valor preditivo.

R2-D — Alocação dinâmica
Entradas: previsões finalistas + risco + custos + liquidez.
Métodos: otimização de carteiras e avaliação econômica líquida.
Finalidade: testar ganho econômico fora da amostra.

S-D — Sensibilidades
S1: sem sentimento.
S2: sem seleção metaexplicável.
S3: custos alternativos.
S4: limites alternativos de liquidez.
S5: restrição de turnover.
S6: regimes macroeconômicos alternativos.
S7: modelos temporais profundos versus árvores.



Resultado publicável do doutorado

O doutorado termina com pelo menos dois produtos:
Artigo 1 — já herdado do mestrado:
previsão explicável multi-horizonte em FIIs.

Artigo 2 — próprio do doutorado:
alocação dinâmica explicável com sentimento, seleção metaexplicável, custos, liquidez e regimes.

Possível Artigo 3:
valor incremental do sentimento textual e estabilidade explicativa em FIIs brasileiros.



Fronteira metodológica final
MESTRADO
00–23
Pergunta científica:
Quais blocos informacionais melhoram a previsão fora da amostra de FIIs?

DOUTORADO
00–42
Pergunta científica:
Previsões explicáveis e estáveis geram alocação dinâmica economicamente superior após custos, liquidez e regimes?
