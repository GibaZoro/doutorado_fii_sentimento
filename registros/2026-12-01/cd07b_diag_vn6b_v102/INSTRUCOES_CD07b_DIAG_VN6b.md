# CD07b - diagnostico da V-N6b 1.0.2 (so leitura)

Aprovado pelo usuario em 01/12/2026 00:05 ("ok para N1a"), como passo N1a depois da V-N6b reprovada (47 de 60).
Revisao 1.0.1 aprovada em 01/12/2026 07:28 ("ok"): so a trava D2 muda.

Por que a 1.0.1: no WSL, a 1.0.0 foi barrada pela trava D2 (275 linhas; nada gravado). Linhas de noticia so com
numeros (tabelas como "0,0% 0,0% ...") batem por acaso com as tabelas de contagem do relatorio ("0 (0) 0 (0) ...").
Na 1.0.1 a trava conta so palavras (trechos com ao menos uma letra), dos dois lados; numeros soltos nao sao texto.
Linha curta (menos de 6 palavras) conta se tiver 20 ou mais caracteres nas palavras. A tela mostra quantas linhas a
regra 1.0.0 barraria (so numeros ou com letras) e, se a trava barrar, em que parte do relatorio, sem texto.
Revisao 1.0.2 aprovada em 01/12/2026 07:41 ("ok"). A 1.0.1 tambem foi barrada (275 linhas), e a tela mostrou
0 so com numeros e 275 linhas curtas inteiras com letras: a hipotese dos numeros estava errada. Causa provavel: a
parte G mostrava os primeiros trechos do endereco (ex.: "logisticos-industriais", 269 paginas do clubefiinews), que
tambem aparecem como linha de categoria dentro das paginas. Na 1.0.2 a parte G mostra so contagens, sem trechos do
endereco (o Claude analisa os trechos direto nos metadados do espelho). A trava nao muda; ela passa a dizer a parte
do relatorio tambem das linhas curtas inteiras. A regra dos numeros da 1.0.1 fica.
Diferencas: diff_diag_vn6b_101_102.txt (a 1.0.1 esta em ../cd07b_diag_vn6b_v101). O resto do diagnostico nao mudou.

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

Rodar (WSL, cerca de 3 minutos):

    cd ~/projetos/Doutorado_Gilberto
    E="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-01/cd07b_diag_vn6b_v102"
    ( cd "$E" && sha256sum -c SHA256SUMS ) && .venv_gilberto/bin/python -W ignore "$E/cd07b_diag_vn6b.py" --root . --saida "$E/diag_vn6b_$(date +%Y%m%d_%H%M%S).txt"

A tela mostra as partes A e B; o relatorio inteiro fica na mesma pasta do espelho.

Testes (projeto sintetico com resposta conhecida, no conteiner; Python 3.13, pandas 3.0.5, pyarrow 26.0.1,
trafilatura 2.4.0, limpeza 1.0.1 e coletor 1.2.0 reais):

- testes/teste_diag_vn6b.txt: 38 de 38 ok (padroes, trava com linhas so de numeros, palavras com numeros no meio,
  linha curta e parte do relatorio, as partes A a G com valores esperados, trava D2 com texto de
  pagina, de observacao e de menu do HTML, sem sobrescrita, inclusive arquivo criado durante a execucao, limpeza
  alterada, falta da 1a rodada, avaliacao de outra v3, WARC ilegivel numa pagina);
- testes/mutacoes_diag_vn6b.txt: 17 de 17 mutacoes pegas.
- O projeto sintetico tem uma tabela so de numeros numa pagina: a 1.0.0 barra o relatorio (2 linhas) e a 1.0.1 grava.
- O projeto sintetico tem tambem uma linha de categoria igual ao primeiro trecho do endereco de uma fonte: a 1.0.1
  barra o relatorio com a mesma tela vista no WSL (linhas curtas inteiras, parte '?') e a 1.0.2 grava.

Ensaio de escala: 8.036 paginas de cerca de 8 mil caracteres em 39 s no conteiner.
