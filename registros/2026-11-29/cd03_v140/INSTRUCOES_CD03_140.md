# CD03 revisão 1.4.0: FNET para os 346 FIIs

- **Aprovação:** "ok" em 29/11/2026, às 10h47, para J1a, J2a e J3a.
- **Proposta:** `proposta_fnet_escala_346_v1.md`.
- **Pasta desta entrega (espelho):** `registros/2026-11-29/cd03_v140/`.

Rode tudo num **terminal novo do WSL**, separado do terminal das notícias. Não precisa entrar no `.venv_gilberto`, porque o roteiro já usa esse ambiente.

```bash
R="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-29/cd03_v140/rodar_fnet_346.sh"
```

## Ordem

1. **Instalar** (cerca de 1 min, sem rede):
   ```bash
   bash "$R" instalar
   ```
   Confere os sha256, roda o self-test (14 grupos da v1.3 + 12 novos), guarda a v1.3 em `archive/CD03_V13_20261129/` e instala a 1.4.0.

2. **Identidades** (minutos, sem rede):
   ```bash
   bash "$R" identidades
   ```
   Acha os CNPJs dos 346 FIIs e aplica a regra J1a nos conflitos. A regra **só redige** as decisões, numa pasta nova (`registry/cd03_v2_identidades/`). Ela precisa reproduzir as decisões do piloto (KISU11 e TRXF11); se não reproduzir, o roteiro para. **Me mande esta tela.**

3. **Coletar** (cerca de 20 h, em segundo plano):
   ```bash
   bash "$R" coletar
   ```
   - Pode começar logo depois do passo 2, sem esperar as decisões: os pares sem conflito não dependem delas.
   - Antes, exige 80 GiB livres no disco do WSL e no `C:`.
   - Roda três etapas: metadados de todos os CNPJs, identidades de novo (agora com a evidência do FNET) e documentos dos pares sem conflito.
   - **Ctrl+C ou fechar o terminal fecha só a barra**; a coleta continua. Para voltar a ver a barra, rode `coletar` de novo.
   - Se a coleta já tiver terminado ou parado, `coletar` retoma o que falta, sem baixar de novo o que já está gravado.
   - Para parar de propósito: `bash "$R" parar` (termina o documento em curso e para).
   - **Paradas automáticas:** 10 pedidos seguidos com falha (rode de novo mais tarde) e espaço livre no `C:` abaixo de 15 GiB.
   - **No fim, me mande a tela.**

4. **Aprovar as decisões de identidade**, depois que eu trouxer a lista e você der "ok":
   ```bash
   bash "$R" aprovar "<caminho do CSV que eu indicar>"
   ```
   O roteiro mostra as linhas e pede que você digite `SIM`. Antes de registrar, guarda o registro anterior em `archive/`. Depois, rode `coletar` de novo para baixar os pares aprovados.

5. **Publicar** `data/text_corpus/registry/cd03_v2` (minutos, sem rede):
   ```bash
   bash "$R" publicar
   ```
   Só publica quando não houver par em conflito sem decisão.

## Regra J1a (resumo)

- **Incumbente:** o CNPJ que declarou o ISIN primeiro na CVM.
- **Entrante:** o outro CNPJ do par.

As três saídas da regra:
- **R1, sucessão:** sobreposição de no máximo 1 mês, e o incumbente para de declarar até esse mês. A regra redige MANTER para os dois.
- **R2, outro fundo:** sobreposição de 2 meses ou mais, e o incumbente declara o ISIN em todos os meses em que o entrante declara. A regra redige EXCLUIR para o entrante.
- **R3, o resto:** vai para revisão manual, com a tabela de evidência. Entra aqui, por exemplo:
  - empate no início;
  - 3 CNPJs ou mais;
  - entrante ligado ao FII por outro ISIN.

## Onde ficam os arquivos

**No WSL:**
- logs: `logs/cd03_346/`;
- identidades: `data/text_corpus/registry/cd03_v2_identidades/<execução>/`;
- originais: `data/text_corpus/raw/fnet/`, só com acréscimos.

**Copiado para o espelho, sem originais:**
- `logs/`;
- `identidades/<execução>/`;
- `config_aprovado/`;
- `cd03_v2/` (manifesto e tabelas CSV).
