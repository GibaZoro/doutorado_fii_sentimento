# CD03 revisão 1.4.2: FNET para os 346 FIIs

- **O que é:** a 1.4.1 (K1a, "ok" às 18h23 de 29/11/2026) com uma correção de implementação, sem mudança de método. No `aprovar`, a pasta que guarda o registro anterior tinha o nome só até o segundo. Duas aprovações no mesmo segundo davam erro: foi o que derrubou o self-test no WSL às 18h37, antes de instalar. Agora a segunda aprovação usa `_2`, sem sobrescrever nada (`diff_141_142.txt`).
- **Teste da correção:** `testes_vm/relogio_parado_vm.txt` roda o self-test com o relógio parado num único segundo. A 1.4.1 falha com o mesmo erro do WSL, e a 1.4.2 passa.
- **Pasta desta entrega (espelho):** `registros/2026-11-29/cd03_v142/`.

Rode num **terminal do WSL separado** do terminal das notícias:

```bash
R="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-29/cd03_v142/rodar_fnet_346.sh"
bash "$R" instalar && bash "$R" identidades
```

- O `instalar` guarda a 1.4.0 em `archive/CD03_V140_20261129/` e instala a 1.4.2.
- **Me mande a tela do `identidades`.** Se ela mostrar `REPRODUCAO: OK (2 de 2)`, já pode rodar a coleta:

```bash
bash "$R" coletar
```

Ctrl+C fecha só a barra; a coleta continua. Para parar de propósito: `bash "$R" parar`.
