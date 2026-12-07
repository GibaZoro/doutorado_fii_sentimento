# CD25 1.1.0: contagem por fundo (V-N8), notícias que repetem o FNET (V-N4) e V-N1

A revisão 1.1.0 acrescenta o modo `cobertura`, que completa a Parte C da proposta do script 25, aprovada com "ok Z0a a Z8a". As datas seguem a DT1 ("ok DT1", 14h19). Os modos `vincular`, `sortear` e `avaliar` não mudam: a página e o sorteio da V-N2 feitos com a 1.0.0 continuam valendo.

**Importante:** depois de instalar a 1.1.0, use o roteiro **desta pasta** (`cd25_v110`) também para o `avaliar` da V-N2. O roteiro da `cd25_v100` passa a recusar, porque o script instalado é outro.

## O que o `cobertura` faz

**Base das notícias:** os vínculos por código do escopo principal, dentro da janela do painel e da janela do fundo, sem as páginas "não é notícia" (S5) e sem as cópias entre portais (S4b).

**V-N4, notícias que repetem o FNET:**
- mede quanto da notícia está num documento do FNET do mesmo fundo;
- a medida é a fração dos trechos de 5 palavras do corpo da notícia que aparecem no documento (contenção). Os números viram 0, como no CD05;
- entram os documentos entregues de 7 dias antes até a publicação. Se a notícia foi atualizada, entram também os de 7 dias antes até a atualização;
- **Z6a:** a contagem alta tira as notícias com contenção de 0,8 ou mais, e a baixa tira as de 0,5 ou mais.

**V-N8, contagem por fundo (meta de 200):**
- **C1, a da meta:**
  - FNET: famílias de versões dos grupos G1, G2, G3 e G5, entregues dentro da janela do painel (pela data de Brasília);
  - notícias: a base sem as da V-N4;
  - sai em duas versões, alta e baixa. Os fundos que mudam de lado entre elas são listados;
- **C2:** só famílias do FNET com alguma frase narrativa, mais notícias com frase elegível;
- **C3:** o FNET da C1, mais só as notícias com o código no título ou no primeiro parágrafo;
- também a comparação entre os fundos que atingem a meta e os que não atingem, por ano de início no FNET.

**V-N1:** semanas-FII elegíveis do painel com pelo menos uma notícia. A semana é a W-FRI da data da DT1. O limiar é de 25%, com o recorte 2017–2026 para comparar.

**Índice da fase 1 × texto:** nas mesmas páginas, quantos pares fundo–página só o texto acha, quantos só o índice acha e quantos os dois acham. Era a conferência que tinha ficado pendente na 1.0.0.

## Testes feitos antes da entrega

- **Self-test:** 103 verificações (eram 65). Cobrem:
  - os trechos de 5 palavras contra o próprio CD05, em 200 textos e 300 trios: mesma contagem e mesma contenção;
  - números, maiúsculas e ligaduras normalizados como no CD05;
  - a janela de 7 dias, com o limite de 7 dias exatos e com o documento no instante da publicação;
  - a janela da atualização (DT1);
  - as fronteiras 0,5 e 0,8;
  - famílias de versões, G4 fora e a janela do painel pela data de Brasília (23h de 10/08 entra);
  - a contagem de C1, C2 e C3, a V-N1 e a comparação com o índice;
  - as travas: datas diferentes do manifesto, notícia sem data, entrada mudada depois do vínculo, painel ausente, índice alterado e sem sobrescrita.
- **Erros plantados:** todos pegos (veja o registro).
- **Ensaio do roteiro** num projeto de teste: 14 de 14. Instalação sobre a 1.0.0 (guardada em `archive/`), `cobertura` com prévia e gravação, cópia para o espelho sem texto e `avaliar` da V-N2 com o sorteio feito pela 1.0.0.
- **Escala sintética** (67.600 documentos do FNET com cerca de 1 bilhão de caracteres, 42 mil notícias e 150 mil vínculos): cerca de 1,5 min, com pico de memória de 2,6 GB.

## Passo 1: instalar

```bash
cd ~/projetos/Doutorado_Gilberto
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-03/cd25_v110/rodar_cd25.sh" instalar
```

Tem de aparecer `1.0.0 guardada em archive/CD25_R100_...` e `INSTALACAO OK`.

## Passo 2: cobertura (prévia, depois SIM)

```bash
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-03/cd25_v110/rodar_cd25.sh" cobertura
```

A prévia não grava nada e leva de 2 a 5 min. Não há critério de aprovação aqui: são contagens descritivas e pré-registradas. **Me mande a tela da prévia antes do SIM.**

## V-N2 (quando terminar de rotular)

```bash
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-03/cd25_v110/rodar_cd25.sh" avaliar
```

## Fica só no WSL

Os textos das notícias e do FNET, a página e a chave da V-N2 e o CSV rotulado. Ao espelho vão só tabelas sem texto: endereços, fundos, datas, números de documentos e contagens.
