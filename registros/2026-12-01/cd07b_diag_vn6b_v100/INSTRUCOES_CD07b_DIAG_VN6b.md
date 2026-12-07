# CD07b - diagnostico da V-N6b 1.0.0 (so leitura)

Aprovado pelo usuario em 01/12/2026 00:05 ("ok para N1a"), como passo N1a depois da V-N6b reprovada (47 de 60).

O que e: le os textos v1 e v3, o resultado e as observacoes da V-N6b, a 1a rodada da V-N6 (se existir), o WARC e a
limpeza 1.0.1 instalada (sha256 conferido). Mede, sem mudar nada:

- A: nas paginas da V-N6b, os tipos de lixo achados por padroes fixados antes de rodar, onde ficam no texto
  (inicio, meio, fim) e a tabela 2x2 rotulo de lixo x padrao; item por item nas paginas reprovadas;
- B: as suas observacoes, so contadas por tema (o texto delas nao sai);
- C: em que parte do HTML ficam as linhas com padrao, e quanto texto bom sairia junto se o bloco fosse removido por
  seletor;
- D: quantas paginas do corpus inteiro tem cada tipo, por fonte, na v3 e na v1;
- E: se essas linhas se repetem entre paginas da mesma fonte, abaixo do limite do molde ("quase molde");
- F: a 1a rodada (textos v1): a mesma 2x2, as paginas sorteadas nas duas rodadas e um cenario pessimista (deriva
  do avaliador);
- G: o endereco das paginas que nao sao noticia (primeiro trecho do caminho e palavras de conteudo educativo, sem URL).

Nada e gravado em data/. O relatorio nao tem texto de noticia, nem das observacoes, nem URL. A trava D2 confere:
6 palavras seguidas de qualquer linha dos textos v1 e v3, das observacoes ou dos blocos de HTML lidos barram a
gravacao (codigo 3). Por isso o relatorio pode ser enviado aqui.

Rodar (WSL, cerca de 1 minuto):

    cd ~/projetos/Doutorado_Gilberto
    E="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-01/cd07b_diag_vn6b_v100"
    ( cd "$E" && sha256sum -c SHA256SUMS ) && .venv_gilberto/bin/python -W ignore "$E/cd07b_diag_vn6b.py" --root . --saida "$E/diag_vn6b_$(date +%Y%m%d_%H%M%S).txt"

A tela mostra as partes A e B; o relatorio inteiro fica na mesma pasta do espelho.

Testes (projeto sintetico com resposta conhecida, no conteiner; Python 3.13, pandas 3.0.5, pyarrow 26.0.1,
trafilatura 2.4.0, limpeza 1.0.1 e coletor 1.2.0 reais):

- testes/teste_diag_vn6b.txt: 31 de 31 ok (padroes, as partes A a G com valores esperados, trava D2 com texto de
  pagina, de observacao e de menu do HTML, sem sobrescrita, inclusive arquivo criado durante a execucao, limpeza
  alterada, falta da 1a rodada, avaliacao de outra v3, WARC ilegivel numa pagina);
- testes/mutacoes_diag_vn6b.txt: 12 de 12 mutacoes pegas.

Ensaio de escala: 8.036 paginas de cerca de 8 mil caracteres em 39 s no conteiner.
