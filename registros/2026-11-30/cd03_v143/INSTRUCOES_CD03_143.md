# CD03 revisão 1.4.3 — instalar e retomar a coleta (30/11/2026)

**O que aconteceu:** com as 29 decisões da K2a no registro, o `coletar` parou no passo `identidades` (código 3). A conferência exigia que a regra redigisse a mesma decisão para toda decisão registrada, e a regra, por definição, não redige nada nos pares R3. Os documentos dos 22 FIIs não baixaram. Nada foi gravado.

**Correção (só implementação; a regra J1a não muda):**
- decisão registrada **antes** da regra (KISU11 e TRXF11, de 11/11): precisa ser reproduzida, como antes;
- decisão registrada depois da regra num par R1 ou R2: precisa coincidir com a redigida, como antes;
- decisão registrada depois da regra num par R3: é a revisão manual prevista na J1a. Vai para a tabela como `manual_R3` e fica fora da conferência.

Nos dados reais: 12 de 12 reproduzidas (2 de 11/11 e 10 R2) e 19 manuais R3. A 1.4.2 dá 12 de 31 e para.

**Comandos (no WSL):**

```bash
R="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-30/cd03_v143/rodar_fnet_346.sh"
bash "$R" instalar && bash "$R" coletar
```

- `instalar`: confere os sha256, roda o self-test, guarda a 1.4.2 em `archive/CD03_V142_20261130/` e instala a 1.4.3;
- `coletar`: refaz as identidades (agora com `REPRODUCAO: OK (12 de 12; 19 decisoes manuais ...)`) e baixa os cerca de 5,3 mil documentos dos 22 FIIs, com a barra de progresso.

**Testes:** self-test com 14 + 13 grupos (o G27 é novo e reproduz o caso do WSL); 34 mutações, todas pegas; relógio parado; ensaio do roteiro com a instalação sobre a 1.4.2.
