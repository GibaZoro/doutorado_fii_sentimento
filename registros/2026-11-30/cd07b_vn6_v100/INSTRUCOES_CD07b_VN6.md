# CD07b, V-N6: conferência da extração das notícias (cd07b_vn6.py 1.0.0)

**Base:** a F4a, aprovada com "ok" em 29/11/2026 às 8h56 (proposta da revisão 1.2.0 do coletor).

**Pasta no espelho:** `registros/2026-11-30/cd07b_vn6_v100/`.

## O que é

Você confere numa página do navegador se o texto que o trafilatura extraiu de cada notícia está completo e sem lixo. O texto extraído fica à esquerda e a página original guardada na coleta, à direita.

**Amostra:**
- 60 notícias: 1 de cada fonte, e as outras proporcionais ao volume da fonte;
- mais 10 de cada fonte com mais de 10% das páginas marcadas pela F4a, que vão num estrato à parte.

**Critério, fixado antes:** pelo menos 55 das 60 completas e sem lixo, com limite inferior de Wilson de pelo menos 0,80.

**Tempo:** cerca de 1 h.

## Passo 1: depois da extração

**Só siga** se a tela final do `extrair --write` mostrar `aprovada: 1` em todos os itens da V-N7. Se não mostrar, me mande a tela.

```bash
R="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-30/cd07b_vn6_v100/rodar_cd07b_vn6.sh"
bash "$R" instalar && bash "$R" sortear
```

**O que acontece:**
1. o `instalar` confere os sha256, roda o self-test (39 verificações) e instala `scripts/cd07b_vn6.py`;
2. o `sortear` mostra a prévia da amostra (quantas por fonte) e pergunta se pode gravar. Responda `SIM`;
3. o roteiro grava a amostra, gera a página e a abre no navegador. Se ela não abrir, o roteiro mostra o endereço para colar na barra do navegador.

## Passo 2: conferir no navegador

**Para cada notícia, responda:**
1. o texto extraído está completo?
2. tem lixo?
3. o título está certo?

As definições estão no link "instruções", no alto da página.

**Como usar a página:**
- **Navegar:** use os botões ou as setas ← → do teclado.
- **Respostas:** ficam guardadas no navegador. Pode fechar a página e voltar depois com `bash "$R" abrir`.
- **Página original ruim no quadro da direita:** use "Ver o texto da página original" ou "abrir no site".
- **No fim:** clique em **"Baixar respostas (CSV)"**. O arquivo vai para a pasta Downloads do Windows.

## Passo 3: avaliar

```bash
bash "$R" avaliar
```

**O que acontece:**
- o roteiro pega o `cd07b_vn6_rotulos*.csv` mais recente da pasta Downloads;
- confere se as respostas são desta amostra e se não falta nenhuma;
- mostra o resultado e pergunta se pode gravar. Responda `SIM`.

**Me mande a tela.**

## D2

- A página e o arquivo de observações têm texto das notícias e ficam só no WSL.
- O espelho recebe só as tabelas sem texto, em `registros/2026-11-30/cd07b_vn6_v1_amostra/` e `cd07b_vn6_v1/`.
