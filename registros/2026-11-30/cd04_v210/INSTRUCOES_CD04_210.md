# CD04 revisão 2.1.0 — escala para os 346 FIIs (30/11/2026)

Aprovação: J2a, J3a e V-E0 ("ok" em 29/11/2026, 10h47; `proposta_fnet_escala_346_v1.md`).

## O que muda em relação à 2.0.0

- **`--escala346`:**
  - lê a `cd03_v2`;
  - publica a `cd04_v3` (texto nativo) e a `cd04_v4` (OCR);
  - as avaliações saem em `cd04_v3_auditoria` e `cd04_v4_auditoria_v5`.
- **V-E0:** os documentos do piloto precisam sair com o mesmo sha256 de texto da `cd04_v1` (extrair) e da `cd04_v2` (OCR), em 100% deles. Se algum diferir, nada é publicado (código 3).
- **J2a:** limiar de confiança do OCR fixo em 87, o do piloto. A V3 roda só como diagnóstico, só nos fundos novos.
- **J3a:**
  - as amostras V2', V4' e V5' saem só de documentos dos fundos novos;
  - semente nova: 20261130;
  - critérios fixados antes: V2' COMPLETO ≥ 0,80 nas sorteadas, V4' revocação ≥ 0,90 e V5' ≥ 0,80.
- **`extrair` em paralelo** (`--workers`):
  - cada documento é independente;
  - o resultado é o mesmo com 1 ou com 12 processos (conferido no self-test).
- **Progresso:** arquivo JSON para a barra única do roteiro.
- **Auditoria:** página HTML, como no piloto. O CSV rotulado vai para Downloads.
- **`parar`:** o SIGTERM interrompe sem deixar publicação pela metade.

## Ordem

Cada linha é um comando. Use o roteiro desta pasta:

```bash
R="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-30/cd04_v210/rodar_cd04_346.sh"
bash "$R" instalar        # depois que a cd03_v2 estiver publicada; os self-tests levam alguns minutos
bash "$R" extrair         # prévia só com o piloto (V-E0) e estimativas de memória e tempo; SIM publica a cd04_v3
bash "$R" auditar v2      # abre a página da V2'; rotule e clique em "Baixar CSV rotulado"
bash "$R" avaliar v2      # V2' e V4' com o CSV mais novo de Downloads; SIM publica a avaliação
bash "$R" ocr             # prévia só com o piloto (V-E0); SIM roda o OCR e publica a cd04_v4
bash "$R" auditar v5
bash "$R" avaliar v5
```

- Depois de publicada a `cd04_v3`, `auditar v2` e `ocr` podem correr em paralelo.
- `bash "$R" estado` mostra o que já foi publicado e se há trabalho rodando.
- `bash "$R" parar` interrompe o trabalho em segundo plano. Nada é publicado.

## Antes do SIM

Na prévia, o roteiro mostra:
- a V-E0;
- o pico de memória;
- a estimativa de memória e de tempo para todos os documentos.

Se a memória estimada passar de 85% da disponível, ele para antes do SIM. Nesse caso, rode com menos processos, por exemplo `CD04_WORKERS=6 bash "$R" extrair`, e me mande a tela.

## Espelho

O espelho recebe só o manifesto, as tabelas sem texto e a página de auditoria com as imagens. Os parquets com texto ficam só no WSL.

## Arquivos

- `cd04_extrair_texto_fnet.py`: revisão 2.1.0
- `rodar_cd04_346.sh`: o roteiro
- `SHA256SUMS`
- `diff_200_210.txt`
- `testes_vm/`:
  - `selftest_vm.txt`
  - `mutacoes_vm.txt`
  - `ensaio_roteiro_vm.txt`
  - os scripts dos testes
