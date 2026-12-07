# Cópia de segurança para o HD externo (item C) — instruções

Proposta: `proposta_paralelo_vn3_copia_dup_v1.md`, item C. Aprovada com "ok" em 01/12/2026, 10h18 (C1a: o projeto inteiro, sem o ambiente; C2: os textos D2 podem ir para o seu HD, fora de nuvem e fora do espelho).

**Destino:** `D:\Arquivos Gilberto\doutorado_backup\`. Cada cópia vai para uma pasta nova dentro dele, por exemplo `20261201_113000_completa\`. Nenhuma cópia é sobrescrita.

**O que fica de fora:** `.venv_gilberto` (o ambiente se reinstala pelo lock), `__pycache__`, `.cache` e o próprio log da cópia (`logs/copia/`).

## 1. Conectar o HD e conferir no WSL

Conecte o HD e confira no Windows que ele aparece como `D:`. No terminal do WSL:

```bash
ls "/mnt/d/Arquivos Gilberto"
```

Se aparecer `No such file or directory`, monte o HD no WSL (o comando pede a sua senha do Linux):

```bash
sudo mkdir -p /mnt/d && sudo mount -t drvfs D: /mnt/d
ls "/mnt/d/Arquivos Gilberto"
```

## 2. Instalar (cerca de 20 s)

```bash
cd ~/projetos/Doutorado_Gilberto
E="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-12-01/copia_v100"
bash "$E/rodar_copia.sh" instalar
```

Ele confere os sha256 da pasta, roda o self-test (51 verificações) e instala `scripts/copia_seguranca.py`.

## 3. Copiar

```bash
bash "$E/rodar_copia.sh" copiar
```

1. A prévia mostra o tamanho de cada pasta, o espaço livre no HD e o sistema de arquivos dele (NTFS ou exFAT servem; em FAT32, um arquivo de mais de 4 GiB para a cópia antes de começar).
2. Digite `SIM`. A cópia roda em segundo plano, com a barra da porcentagem e do tempo restante. A barra conta a leitura e a releitura de cada arquivo.
3. `Ctrl+C` fecha só a barra. Para ver de novo: `bash "$E/rodar_copia.sh" acompanhar`.
4. Não desconecte o HD nem desligue o PC durante a cópia. Para parar: `bash "$E/rodar_copia.sh" parar`. Depois, `copiar` de novo retoma a mesma pasta, sem repetir o que já foi conferido.
5. No fim, me mande a tela. O manifesto vai para `documentacao/copias/` e para o espelho (só nomes de arquivo e sha256, sem texto).

**Pode rodar junto com a V-N3'.** Os arquivos que a V-N3' estiver gravando podem mudar durante a cópia. Eles aparecem como "em uso" e entram na próxima cópia incremental; isso não é falha.

## 4. Verificar (recomendado, uma vez)

Depois que a cópia terminar, desconecte e reconecte o HD (para a leitura vir do disco, e não da memória do Windows), monte de novo se precisar (passo 1) e rode:

```bash
bash "$E/rodar_copia.sh" verificar
```

Ele relê todos os arquivos do HD e confere o sha256 de cada um. O relatório fica na pasta da cópia, em `_copia/verificacao_*.txt`.

## 5. Mais tarde: cópia incremental

```bash
bash "$E/rodar_copia.sh" incremental
```

- Copia só o que é novo ou mudou desde a última cópia, numa pasta nova `*_incremental`.
- Os arquivos com o mesmo tamanho e a mesma data têm o sha256 recalculado no WSL. Se o conteúdo mudou sem mudar a data (sinal de corrupção), o arquivo é copiado de novo e relatado.
- O catálogo de cada cópia (`_copia/catalogo.csv`) lista todos os arquivos do projeto naquele momento e diz em que pasta do HD está a cópia de cada um. O `verificar` segue essa cadeia.
- **Para restaurar:** copiar a pasta completa e depois as incrementais, em ordem. Quando for preciso, eu preparo um script de restauração que segue o catálogo.

## O que fica em cada pasta de cópia (`_copia/`)

| Arquivo | Conteúdo |
|---|---|
| `catalogo.csv` | caminho, tamanho, data, sha256 e pasta do HD de cada arquivo |
| `SHA256SUMS` | os arquivos desta pasta; confere com `sha256sum -c _copia/SHA256SUMS` a partir da pasta da cópia |
| `manifesto_copia.json` | versão e sha256 do script, horários, contagens, falhas e conferência com os sha256 já registrados no projeto |
| `falhas.csv`, `removidos.csv`, `links.csv`, `registros_divergentes.csv` | listas para conferência |
| `feitos.csv`, `estado.json` | controle da retomada |

**Conferência com os sha256 já registrados:** quando um `SHA256SUMS` ou um manifesto `.json` do projeto registra o sha256 de um arquivo, a cópia compara. Divergências vão para `registros_divergentes.csv` e não param a cópia: elas podem ser legítimas (arquivo refeito depois do manifesto) ou indicar corrupção no WSL. Eu confiro a lista quando você me mandar a tela.
