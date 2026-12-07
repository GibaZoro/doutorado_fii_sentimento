# CD07b — H1a: repetição dos 23 arquivos de sitemap do acionista

- **Data:** 29/11/2026.
- **Aprovação:** H1a, com "ok" às 0h53 (registro P6, N8ap).
- **O que muda:** só a configuração. Ela passa à versão 5, em que o filtro `filhos` do acionista escolhe os 23 arquivos sem resposta no índice v3: 12, 67, 69, 79, 80 e 83 a 100.
- **O que não muda:**
  - o coletor (1.1.0, sha256 062a3fb4…);
  - as outras 25 fontes;
  - o índice v3.
- **Saída:** `data/text_corpus/registry/cd07b_indice_v3_rep/`.
- **Regra fixada antes:** a repetição é única. O que não vier fica como "não recuperado" no relato.
- **Testes feitos aqui:**
  - self-test com 135 verificações, com a configuração v5;
  - a função de escolha do coletor, num índice simulado de 109 arquivos, escolhe exatamente os 23 (a prévia lê o 12 e o 100);
  - o roteiro rodou de ponta a ponta com um coletor simulado;
  - Ctrl+C no acompanhamento não para a coleta, e rodar o roteiro de novo retoma;
  - o roteiro para antes de coletar quando a pasta não confere, quando o coletor não é o 1.1.0 ou quando a prévia não escolhe os 23.

## Um comando só

```bash
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-29/cd07b_cfg_v5/rodar_h1a_cd07b.sh"
```

**O roteiro faz, em ordem, e para com "PARE" se algo não conferir:**
1. confere os sha256, guarda a configuração v4 em `archive/CD07b_CFG4_20261129/` e instala a v5 com o contato da v4 (sem mostrar o contato);
2. roda o self-test (esperadas 137 verificações e 26 fontes);
3. faz a prévia do acionista (de 2 a 7 min, com uma linha a cada 15 s). Só segue se a prévia escolher os 23 arquivos;
4. inicia a coleta separada do terminal e mostra uma linha por minuto: arquivos lidos de 23, tempo passado, quanto falta e há quanto tempo chegou a última resposta. Deve levar cerca de 1 h;
5. copia o resultado para o espelho (`registros/2026-11-29/cd07b_indice_v3_rep/`), sem o WARC, e confere os sha256.

**Se fechar o terminal ou apertar Ctrl+C durante o passo 4:** a coleta continua. Rode o mesmo comando de novo. Ele vê que a coleta está rodando e volta a acompanhar; se ela já terminou, ele só faz a cópia.

O WARC fica só no WSL, porque os pedidos gravados nele levam o e-mail do contato.
