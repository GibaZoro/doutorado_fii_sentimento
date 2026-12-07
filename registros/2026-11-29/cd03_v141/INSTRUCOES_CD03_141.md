# CD03 revisão 1.4.1: FNET para os 346 FIIs

- **Aprovação:** "ok" em 29/11/2026, às 18h23, para a K1a (registro P7, seção 7.4). A proposta e as decisões J1a, J2a e J3a são as da 1.4.0 ("ok" às 10h47).
- **Pasta desta entrega (espelho):** `registros/2026-11-29/cd03_v141/`.
- **O que muda em relação à 1.4.0:** só a R2 da regra J1a, agora como no texto aprovado. A condição é sobreposição de 2 meses ou mais, com o incumbente continuando até o último mês do entrante. As lacunas de informe do incumbente não impedem mais a R2, e isso faz o KISU11 voltar a reproduzir a decisão do piloto. O resto é igual (`diff_140_141.txt`).

Rode num **terminal novo do WSL**, separado do terminal das notícias. Não precisa entrar no `.venv_gilberto`.

```bash
R="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-29/cd03_v141/rodar_fnet_346.sh"
```

1. **Instalar** (cerca de 1 min, sem rede):
   ```bash
   bash "$R" instalar
   ```
   Confere os sha256, roda o self-test, guarda a 1.4.0 em `archive/CD03_V140_20261129/` e instala a 1.4.1.

2. **Identidades** (segundos, sem rede):
   ```bash
   bash "$R" identidades
   ```
   O esperado é a reprodução dar 2 de 2. **Me mande esta tela.**

3. **Coletar** (cerca de 20 h, em segundo plano), logo depois do passo 2 se a reprodução der OK:
   ```bash
   bash "$R" coletar
   ```
   **Ctrl+C fecha só a barra**; a coleta continua. Para ver a barra de novo, rode `coletar` outra vez. Para parar de propósito: `bash "$R" parar`.

Os passos `aprovar` e `publicar` ficam para depois, como na 1.4.0.
