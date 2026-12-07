# CD05 v3, revisão 1.0.1: memória (opção M1)

Aprovada com "ok M1" em 03/12/2026, às 11h20. Os passos são os mesmos da 1.0.0 (`INSTRUCOES_CD05V3_100.md`), com esta pasta (`cd05v3_v101`).

## O que mudou (só a forma de rodar; método e resultados iguais)

1. **O `segmentar` roda num processo filho vigiado.** O processo que você vê na tela confere a memória disponível a cada 0,25 s, em todas as fases. Se ela cair abaixo de 1,5 GiB, ou se o Linux encerrar o filho, o script para, não publica nada e apaga a pasta temporária. Ctrl+C faz o mesmo.
2. **O texto das frases vai direto para o disco**, gravado pelos processos de segmentação. O processo principal guarda só números, e as marcas do passado e os resumos usam inteiros menores e tabelas mais estreitas.
3. **A previsão de memória ficou realista.** Numa base sintética do tamanho real (15,4 milhões de frases), o processo principal usou cerca de 190 bytes por frase. O teto agora é 250 bytes por frase, com margem de 25%; antes era 500. A medida do próprio piloto também aparece na tela, mas só é usada quando fica abaixo do teto, porque inclui custos fixos (leitura e alocação). Na sua prévia, a conta passa de cerca de 7,2 GiB para cerca de 4,5 GiB. A trava ao vivo protege o resto.
4. **O `instalar` guarda a 1.0.0** em `archive/CD05V3_R100_<data>/` antes de instalar a 1.0.1. A 1.0.0 não publicou nada.

## Testes feitos antes da entrega

- **Self-test:** 375 verificações. Entre as novas: o filho morto numa fase tardia (como pelo Linux), o Ctrl+C e a trava, todos parando sem publicar e sem pasta temporária.
- **Erros plantados:** 24 de 24 pegos.
- **Igualdade com a 1.0.0:** numa base sintética de 80 mil documentos e 2,3 milhões de frases, as tabelas de frases e de seleção, os resumos e a V-E0 saíram idênticos.
- **Ensaio parecido com o real**, com a 2.1.0 gerando um piloto de 4.634 documentos e 740 mil frases, mais 62 mil documentos novos:
  - a V-E0 foi aprovada;
  - a escala de 10,7 milhões de frases foi publicada em 4 min, com 2 processos;
  - a memória disponível mínima ficou em 5,3 de 7,0 GiB.
- **Base de 15,4 milhões de frases:** pico de 3,3 GiB no processo principal.
- **Roteiro:** ensaio inteiro, inclusive a instalação sobre a 1.0.0, com a página rotulada num Chromium automático, sem erros.

## Passo 1: instalar

```bash
cd ~/projetos/Doutorado_Gilberto
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-03/cd05v3_v101/rodar_cd05v3.sh" instalar
```

Tem de terminar com `INSTALACAO OK`.

## Passo 2: prévia (não grava nada)

```bash
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-03/cd05v3_v101/rodar_cd05v3.sh" segmentar
```

Antes de digitar SIM, me mande a tela. A coleta das datas pode continuar rodando ao mesmo tempo.
