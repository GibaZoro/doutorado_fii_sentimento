# CD07b - diagnostico da regra M1a 1.0.0 (so leitura)

Aprovado pelo usuario em 30/11/2026 13:46 ("ok"), como passo 1 da proposta de correcao da M1a.

O que e: le a cd07b_textos_v2 (meta, sem texto), o WARC e a limpeza 1.0.0 instalada (sha256 conferido) e mostra,
para ate 8 paginas ruins (v2 < 20% da v1) e 8 boas (>= 60%) de cada fonte com regra de site, onde o texto da v1 fica
no HTML e o que a trafilatura perde no recorte. Nada e gravado em data/. O relatorio nao tem texto de noticia
(trava D2: 6 palavras seguidas de qualquer linha das paginas lidas barram a gravacao).

Rodar (WSL):

    cd ~/projetos/Doutorado_Gilberto
    E="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-30/cd07b_diag_m1a_v100"
    ( cd "$E" && sha256sum -c SHA256SUMS ) && .venv_gilberto/bin/python -W ignore "$E/cd07b_diag_m1a.py" --root . --saida "$E/diag_m1a_$(date +%Y%m%d_%H%M%S).txt"

Testes (projeto sintetico, no conteiner): testes/teste_diag.txt - 13 de 13 ok.
