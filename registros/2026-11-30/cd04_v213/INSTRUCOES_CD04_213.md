# CD04 na escala dos 346: roteiro 2.1.3 (30/11/2026)

**Decisão:** Q2a, "ok" às 21h24 (Parte 9 do registro, seção 7.20).

**O que muda:** só a estimativa de memória do `ocr`, dentro do roteiro. Continuam iguais:
- o script do CD04 (revisão 2.1.1, sha256 c6fa428d…, já instalado no WSL);
- o monitor de memória;
- a trava de 85%;
- a trava ao vivo;
- o `extrair`, cuja saída é idêntica à da 2.1.2 (testado).

## Por que

A prévia do `ocr` das 21h11 parou com uma estimativa de 59,2 GiB. A estimativa estava errada:
- durante o OCR, o processo principal ficou estável, de 1,67 para 1,78 GiB nas 1.628 páginas;
- o aumento de 2,4 GiB veio depois do OCR, na reclassificação. Na prévia, ela já processa **todos** os 67.635 documentos da `cd04_v3`, ou seja, já tem o tamanho total;
- o estimador da 2.1.2 multiplicava também essa fase por 15,6.

## Como a 2.1.3 estima o `ocr`

- **Laço do OCR** (as medidas em que o progresso ainda não terminou): o acúmulo de memória é a mediana das 10 últimas medidas menos o início. Esse acúmulo é multiplicado por (razão − 1), com margem de 1,5.
- **Fase depois do laço:** entra uma vez, pelo pico medido.
- **Processo principal:** o maior pico medido mais o acúmulo multiplicado, e nunca menos que a carga inicial.
- **Com a curva de hoje:** cerca de 6,6 GiB no processo principal, 1,3 GiB nos filhos e **7,9 GiB no total**, contra o limite de 10,1 GiB.

## Comandos (no WSL)

Não precisa instalar nada. Rode o `ocr` **desta pasta nova**:

```bash
R="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-30/cd04_v213/rodar_cd04_346.sh"
bash "$R" ocr
```

- A prévia leva cerca de 7 min.
- Se aparecer **V-E0: APROVADA** e nenhum PARE, digite **SIM**. O OCR roda em segundo plano, por cerca de 2 h, com a trava ao vivo ligada. Deixe o computador ligado.
- Se aparecer PARE, digite NAO e me mande a tela.

**Auditoria V2':** pode usar esta pasta também (`bash "$R" auditar v2` e, depois, `bash "$R" avaliar v2`). Se você já começou a rotular a página aberta pela pasta `cd04_v212`, continue nela. As respostas ficam salvas no navegador para aquela página, e o `avaliar v2` funciona de qualquer uma das duas pastas.

## Arquivos

- `rodar_cd04_346.sh`: o roteiro 2.1.3;
- `monitor_memoria_cd04.py`: o mesmo da 2.1.2;
- `cd04_extrair_texto_fnet.py`: o mesmo da 2.1.1 (c6fa428d…);
- `diff_roteiro_212_213.txt`;
- `testes/`: testes do estimador com as curvas reais do WSL (só números, sem texto), mutações e ensaio do roteiro.
