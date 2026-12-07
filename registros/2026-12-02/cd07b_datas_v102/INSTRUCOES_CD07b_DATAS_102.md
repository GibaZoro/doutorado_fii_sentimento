# CD07b datas: revisão 1.0.2 (proposta R1)

- **Data:** 02/12/2026.
- **Situação:** só instale depois do "ok R1".
- **Motivo:** a coleta da 1.0.1, iniciada às 17h53, previa cerca de 20 h (registro, Parte 12, N8ci e N8cj).

## O que muda (o método e o resultado não mudam)

1. **Sonda:**
   - falha de rede ou 5xx é repetida até 3 vezes; se continuar, a coleta para com o erro, em vez de passar o grupo para o modo individual. Era o caso do `infomoney.com.br/mercados/`, com 621 notícias;
   - resposta 4xx continua valendo "sem paginação";
   - resposta que não é 200 não é lida do cache.
2. **Até 3 pedidos em andamento,** com o início de cada um espaçado de 5 s. O ritmo para o Wayback é o mesmo: 12 por minuto.
3. **Previsão de tempo** pelo ritmo dos últimos 10 min.
4. **Mensagens de parada** com o código do erro.

**Estimativa:** cerca de 1.050 pedidos, cerca de 2 h, de 30 a 60 MB. O cache da 1.0.1 é aproveitado.

## Comandos (no WSL, com o notebook no roteador do celular)

```bash
cd ~/projetos/Doutorado_Gilberto
E="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-02/cd07b_datas_v102"
bash "$E/rodar_cd07b_datas.sh" parar
bash "$E/rodar_cd07b_datas.sh" instalar
bash "$E/rodar_cd07b_datas.sh" coletar
```

- **`parar`:** só é necessário se a 1.0.1 estiver rodando. Se não estiver, mostra "Nada em execucao".
- **`instalar`:** guarda a 1.0.1 em `archive/CD07b_DATAS_R101_<data>/`.
- **`coletar`:**
  - faz a prévia (cerca de 1 min);
  - com "PREVIA OK", responda SIM;
  - durante a sonda, cada prefixo aparece numa linha no log;
  - se uma sonda continuar falhando, a coleta para e diz qual foi. Rode `coletar` de novo mais tarde.
- **`acompanhar`:** volta a mostrar a barra.
- **`avaliar`:** grava as datas no fim.

## Testes (`testes/`)

| Teste | Resultado |
|---|---|
| self-test | 62 de 62 |
| ensaio do roteiro | 17 de 17 |
| ensaio do roteiro com a instalação sobre a 1.0.1 | 18 de 18 |
| mutações no script | 33 de 34 pegas na rodada completa |
| mutações no roteiro | 8 de 8 pegas |

**A mutação que escapou:** "cache grava página com erro". Na 1.0.2 a leitura já ignora o que não é 200, então essa mutação não mudava o resultado. Foi acrescentado o teste "página com erro não é guardada no cache". Com ele, a mutação passou a ser pega (`mutacao_cache_reconferida.txt`).
