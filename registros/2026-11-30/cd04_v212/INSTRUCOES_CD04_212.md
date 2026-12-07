# CD04 na escala dos 346: roteiro 2.1.2 (30/11/2026)

**Decisão:** Q1a, "ok" às 16h12 (Parte 9 do registro, seções 7.15 e 7.16).

**O que muda:** só o roteiro. O script do CD04 continua na revisão 2.1.1 (o mesmo sha256, c6fa428d…, já instalado no WSL às 15h57).

## Por que

A prévia de 16h00 parou na trava de memória com uma estimativa de 21,6 GiB. A estimativa estava errada:
- o pico da prévia (1,1 GiB) acontece na leitura do inventário do CD03, que já é do tamanho total;
- o estimador multiplicava esse pico por 14,8.

## O que o roteiro 2.1.2 faz

1. **Na prévia**, um monitor (`monitor_memoria_cd04.py`) lê a memória a cada 0,5 s:
   - a do processo principal do CD04;
   - a soma dos processos que extraem;
   - a memória livre (RAM + swap).

   A curva fica em `logs/cd04_346/memoria_previa_extrair_<data>.csv`, sem nenhum texto, e vai também para o espelho.
2. **Estimativa:**
   - **carga:** o pico do processo principal antes da extração;
   - **crescimento:** o quanto o processo principal cresce durante a extração, vezes 14,8;
   - **tamanho dos metadados:** cerca de 2 KiB por documento e 1,15 KiB por página, medidos em Python;
   - vale o maior dos dois (crescimento ou metadados), com margem de 1,5;
   - os processos que extraem também entram com margem de 1,5.

   Se o total passar de 85% da memória disponível, o roteiro para antes do SIM, como antes.
3. **Trava ao vivo durante o SIM e a prévia:** se a memória livre cair abaixo de 1,5 GiB, o trabalho é parado (código 130). Nada é publicado e nenhuma pasta temporária fica para trás. A tela final mostra "PARADO PELA TRAVA DE MEMORIA" e o motivo.

## Comandos (no WSL)

Não precisa instalar de novo: a 2.1.1 já está instalada. Rode o `extrair` **desta pasta nova**:

```bash
R="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-30/cd04_v212/rodar_cd04_346.sh"
bash "$R" extrair
```

- A prévia leva cerca de 6 min.
- Responda **NAO** e me mande a tela. Eu confiro a curva de memória no espelho, e só então rodamos de novo com SIM.

O `extrair` confere o sha256 do CD04 instalado e o do monitor desta pasta. Se algum não bater, ele para.

## Arquivos

- `rodar_cd04_346.sh`: o roteiro 2.1.2;
- `monitor_memoria_cd04.py`: o monitor (só lê `/proc` e o arquivo de progresso);
- `cd04_extrair_texto_fnet.py`: o mesmo 2.1.1 (c6fa428d…);
- `diff_roteiro_211_212.txt`;
- `testes/`.
