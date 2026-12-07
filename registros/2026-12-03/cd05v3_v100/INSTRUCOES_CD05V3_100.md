# CD05 v3, revisão 1.0.0: Parte A do script 25 (FNET dos 346 FIIs em frases)

Entregue em 03/12/2026, às 11h05. Proposta: `claude/proposta_cd25_vinculo_fii_v1.md`, Parte A, aprovada com "ok Z0a a Z8a" às 10h29.

## O que faz

O script leva o FNET dos 346 FIIs (`cd04_v4`) às frases (`cd05_v3`):

- **Mesmas regras do CD05 2.1.0.** O script não copia as regras: importa o `scripts/cd05_selecionar_segmentar_fnet.py` instalado, conferido pelo sha256. Isso cobre grupos, versões, segmentação e as marcas A1 a A3. A 2.1.0 continua instalada.
- **Uma regra nova, a A4 (Z2a).** A unidade com 4 ou mais letras soltas em sequência ("P E R G U N T A S") recebe a marca `letras_espacadas` e sai da narrativa. A tabela de frases ganha essa coluna no fim; as outras colunas não mudam.
- **Escala.** A leitura é feita em blocos, a segmentação em 12 processos e as marcas do passado numa passada numérica. As versões são ligadas com os shingles guardados em hash. Na tela aparecem uma barra única com % e, nas fases sem %, um indicador girando com o tempo.

## Testes feitos antes da entrega

- **Self-test:** 369 verificações. A principal: a 2.1.0 inteira roda na mesma base sintética e o resultado é comparado coluna a coluna. Tudo fica igual, salvo as unidades A4.
- **Mutações:** 20 erros plantados de propósito (regra A4, data do "passado", 3 outros FIIs, critério 0,90, INCERTO, hash dos shingles, sorteio, sobrescrita, V-E0). O self-test pegou todos.
- **Ensaio do roteiro inteiro:** instalar, segmentar, sortear, página e avaliar. A página foi rotulada num Chromium automático: 0 erros, e o CSV baixado foi aceito pelo avaliar.
- **Escala sintética:** 80 mil documentos e 2,3 milhões de unidades em 100 s, com 2 processos. O pico foi de 1,16 GiB no processo principal.

## Passo 1: instalar (cerca de 1 min)

```bash
cd ~/projetos/Doutorado_Gilberto
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-03/cd05v3_v100/rodar_cd05v3.sh" instalar
```

Tem de terminar com `INSTALACAO OK`.

## Passo 2: segmentar (prévia, depois SIM)

```bash
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-03/cd05v3_v100/rodar_cd05v3.sh" segmentar
```

**A prévia não grava nada.** Ela faz três coisas:

1. refaz os 4.582 documentos do piloto sozinhos;
2. confere a **V-E0** contra a `cd05_v2`: mesmas unidades (texto, ordem, página) e mesmas marcas locais, salvo as unidades A4;
3. mostra a estimativa de unidades, tempo e memória da escala.

**Antes de digitar SIM:**

- Se aparecer `AVISO (descritivo, nao para)`, me mande a tela antes. O aviso é uma diferença do piloto fora do critério (por exemplo, um status novo no inventário do CD03 v2). Ela não bloqueia, mas eu quero ver.
- Se aparecer `PARE`, nada foi gravado. Me mande a tela.

**Com SIM:**

- o piloto e a V-E0 são refeitos;
- a escala roda e a `cd05_v3` é publicada;
- só as tabelas sem texto vão ao espelho: manifesto, resumos, tabela de seleção e V-E0. As frases ficam só no WSL.

**Me mande a tela final.** Eu confiro os números antes do sorteio.

## Passo 3: sortear e rotular (cerca de 25 min seus)

```bash
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-03/cd05v3_v100/rodar_cd05v3.sh" sortear
```

A amostra vem **só dos fundos novos**: documentos fora do piloto, com FII vinculado e sem nenhum dos 20 fundos do piloto. Com SIM, a página abre no navegador. Se ela não abrir, cole o endereço mostrado.

São duas perguntas:

- **V8' (30 itens, pergunta S):** a unidade em destaque está bem cortada?
  - OK, CORTADA, GRUDADAS, ILEGIVEL ou INCERTO;
  - só a fronteira importa, não o conteúdo;
  - INCERTO só em dúvida real, com observação.
- **V9' (30 itens, pergunta C):** a reapresentação (à direita) substitui a versão anterior (à esquerda)?
  - MESMO_DOCUMENTO, ARQUIVO_TROCADO, DOCUMENTO_DIFERENTE ou INCERTO.

Atalhos: as teclas numéricas escolhem o rótulo (1 a 5 na S, 1 a 4 na C) e as setas mudam de item. O progresso fica salvo no navegador. Para reabrir:

```bash
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-03/cd05v3_v100/rodar_cd05v3.sh" abrir
```

No fim, clique em **Baixar CSV rotulado**. O arquivo vai para a pasta Downloads.

## Passo 4: avaliar

```bash
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-03/cd05v3_v100/rodar_cd05v3.sh" avaliar
```

Os critérios são os aprovados (Z1a):

- V8': OK ≥ 0,90;
- V9': (MESMO_DOCUMENTO + ARQUIVO_TROCADO) ≥ 0,90;
- INCERTO conta como não. O Wilson é relatado.

Com SIM, o resultado é gravado. A chave do sorteio só vai ao espelho nesse momento. **Me mande a tela.** Se alguma auditoria for reprovada, isso volta como decisão: não há ajuste automático.

## O que fica só no WSL

As frases (`cd05_frases.parquet`), a planilha e a página da auditoria, e o CSV rotulado (pode ter observações com trechos).
