# Padrão-ouro com anotador humano e LLM: o que a literatura sustenta

02/12/2026, 19h55 a 20h15. Pergunta do usuário: o padrão-ouro do CD06 pode ser feito por ele e uma IA, ou por ele, pelo Claude e por outra IA, para não depender do colega B?

## Resposta

A literatura apoia o uso de LLMs na anotação desde que eles sejam validados contra rótulos humanos. Ela não apoia que LLMs formem o padrão-ouro que depois serve para avaliar um modelo de sentimento.

Nos estudos mais citados, os rótulos humanos são a referência que valida o LLM, e não o contrário. Em [Gilardi et al. 2023](https://doi.org/10.1073/pnas.2305016120), o ChatGPT superou os trabalhadores do MTurk em acurácia na maioria das tarefas, mas essa acurácia foi medida contra três anotadores treinados que codificaram de forma independente. [Pangakis et al. 2023](https://arxiv.org/abs/2306.00176) (preprint) replicaram 27 tarefas de 11 conjuntos de dados das ciências sociais com o GPT-4. O F1 variou de 0,06 a 0,97 conforme a tarefa, com mediana de 0,71. A recomendação dos autores é validar qualquer anotação feita por LLM contra rótulos humanos, de preferência de especialistas, com 250 a 1.250 itens.

## Trocar um anotador humano

Para trocar um anotador humano por um LLM existe um teste estatístico proposto, o alt-test de [Calderon et al. 2025](https://doi.org/10.18653/v1/2025.acl-long.782). Ele compara o LLM com um grupo de pelo menos três anotadores humanos, num subconjunto de 50 a 100 itens, deixando um anotador de fora de cada vez. No CD06 há dois humanos (A e B) e 40 itens de calibração, rotulados com as diretrizes v1, então o teste não se aplica.

## Ancoragem e circularidade

Quando o padrão-ouro serve para avaliar um modelo, deixar um LLM participar da construção dos rótulos infla o desempenho medido. [Schroeder et al. 2025](https://doi.org/10.18653/v1/2025.findings-acl.1323) fizeram um experimento pré-registrado com 410 anotadores. Quando os anotadores viam sugestões de um LLM, os rótulos se deslocavam na direção das sugestões. Usados como referência, esses rótulos elevaram o F1 do GPT-4 de cerca de 0,47 para cerca de 0,79. Os autores recomendam não construir a referência de avaliação com rótulos que viram sugestões do LLM, e desconfiar da concordância entre anotadores que viram as mesmas sugestões.

Num voto de maioria entre o autor e dois LLMs, o problema é ainda mais direto: os dois LLMs decidem o rótulo sempre que concordam entre si. E a concordância entre LLMs não garante acerto. Num preprint com 1.350 notícias financeiras, 14 LLMs concordaram entre si com coeficientes médios acima de 0,9, e a acurácia deles ficou entre 0,76 e 0,88 contra rótulos de referência, que naquele estudo não eram humanos [Megahed et al. 2025](https://arxiv.org/abs/2505.14918) (preprint).

## O caso do Claude como anotador

Há três obstáculos práticos, sem referência própria:
- os textos das notícias (D2) ficam só no WSL e não vêm para o Claude;
- a anotação feita no chat não tem versão de modelo nem instrução fixas que outro pesquisador consiga repetir;
- o Claude ajudou a escrever as diretrizes v2 e as decisões da reunião, então não é um anotador que trabalha só a partir das diretrizes.

## O que é defensável no CD06

Um desenho compatível com essas recomendações usa a IA para verificar os rótulos, e não para ser coautora deles:
- o padrão-ouro é só do autor (PA1), com o desvio declarado;
- um LLM local, de pesos abertos e versão fixa, rotula as mesmas frases com as diretrizes v2 como instrução, e os textos não saem do WSL;
- a concordância entre o autor e o LLM é relatada como concordância com um anotador automático independente, e não como confiabilidade entre humanos;
- as divergências voltam ao autor para revisão sem mostrar o rótulo do LLM, para evitar a ancoragem descrita por Schroeder et al.;
- o modelo de sentimento avaliado no passo 26 não pode ser o mesmo LLM.

## Por nível de periódico

- **Information Sciences:** nada encontrado sobre anotação com LLM. A busca foi feita por periódico no Crossref e na web.
- **Outros periódicos Elsevier:** só [Barbosa et al. 2026](https://doi.org/10.1016/j.is.2025.102660) (não lido na íntegra), em *Information Systems*, sobre colaboração entre humanos e LLMs na rotulagem de dados. Nem o resumo estava acessível, e o artigo não sustenta nenhuma conclusão acima.
- **Outros:** Gilardi et al. 2023 (*PNAS*), Calderon et al. 2025 (ACL) e Schroeder et al. 2025 (Findings of ACL). Preprints: Pangakis et al. 2023 e Megahed et al. 2025.

Coverage: os artigos foram lidos por um resumo automático do texto completo, e não pelo texto em si; confira cada número no artigo antes de citá-lo. O HILTS (Barbosa et al. 2026) não estava acessível, nem mesmo o resumo.
