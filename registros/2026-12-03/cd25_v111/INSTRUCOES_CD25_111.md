# CD25 1.1.1: regra mínima dos nomes (NM1a)

A revisão 1.1.1 corrige o erro do "59" do RBVA11 ("ok NM1a", 03/12/2026, 22h08). Um nome de fundo só entra no vínculo por nome (nível 2) se, depois de normalizado, tiver **pelo menos uma letra e 4 caracteres ou mais**. Nos 346 fundos, isso tira só o "59" do RBVA11, vindo do campo de nome do painel em 9 semanas de 2022 e 2023.

## O que muda

- **Só o nível 2 (nome).** Os vínculos por código, o FNET, as frases, a reprodução do CD06 e a cobertura não mudam.
- **Pastas novas, sem sobrescrever nada:**
  - o `vincular` grava em `cd25_v2` (a `cd25_v1` fica como está);
  - o `cobertura` grava em `cd25_cobertura_v2` (a `cd25_cobertura_v1` fica como está).
- **Conferência automática de igualdade, antes de gravar:**
  - no `vincular`, tudo fora do nível 2 tem de sair igual à `cd25_v1`, e só podem sumir vínculos por nome dos fundos com nome recusado pela regra;
  - no `cobertura`, as tabelas, a contenção da V-N4 e o resumo têm de sair iguais à `cd25_cobertura_v1`;
  - se algo diferir, o script para com código 3 e nada é publicado.
- **Por isso a V-N2, a V-N4, a V-N8 e a V-N1 continuam valendo**, sem rótulo novo. A V-N2 já gravada (`cd25_vn2`) não é refeita.
- O `instalar` guarda a 1.1.0 em `archive/CD25_R110_<data>`.

## Testes feitos antes da entrega

- **self-test:** 126 verificações (eram 103). As novas cobrem a regra, a lista dos nomes recusados, a igualdade com uma `cd25_v1` gravada pela regra antiga e as travas: nível 1 diferente, nome novo, nome sumido de outro fundo, tabela por fundo, frases do FNET, contagem principal, reprodução do CD06 e cobertura diferente;
- **erros plantados:** 23 de 23 pegos;
- **ensaio do roteiro num projeto falso:** 24 de 24. Tudo foi feito antes pela 1.1.0 (vínculo, V-N2 e cobertura), e depois a 1.1.1 foi instalada e rodada. A igualdade foi aprovada nos dois modos, os vínculos do nome inválido sumiram e a tabela por fundo da cobertura saiu idêntica byte a byte;
- **tempo da conferência,** com tabelas do tamanho real: alguns segundos.

## Passo 1: instalar

```bash
cd ~/projetos/Doutorado_Gilberto
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-03/cd25_v111/rodar_cd25.sh" instalar
```

Tem de aparecer `1.1.0 guardada em archive/CD25_R110_...` e `INSTALACAO OK. Proximo passo: ... vincular (grava a cd25_v2)`.

## Passo 2: vincular (cerca de 2 min)

```bash
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-03/cd25_v111/rodar_cd25.sh" vincular
```

Na prévia, confira duas linhas antes de digitar SIM:
- `sem letra ou com menos de 4 caracteres (NM1a) 1 (RBVA11: '59')`;
- `Igualdade com a data/text_corpus/registry/cd25_v1 (revisao 1.0.0): APROVADA`.

A `cd25_v1` foi gravada pela 1.0.0; as duas revisões fazem o mesmo vínculo.

## Passo 3: cobertura (cerca de 2 min)

```bash
bash "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-03/cd25_v111/rodar_cd25.sh" cobertura
```

Na prévia, confira `Igualdade com a data/text_corpus/registry/cd25_cobertura_v1 (revisao 1.1.0): APROVADA` antes do SIM. Me mande as telas.

## Fica só no WSL

Como antes, o espelho recebe só tabelas sem texto (`cd25_v2` e `cd25_cobertura_v2`, com o relatório da igualdade).
