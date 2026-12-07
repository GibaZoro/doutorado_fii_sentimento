# CD07b-A, diagnóstico r4, revisão 1.0.4: instalação, prévia e repetição dos 19 sites

Revisão 1.0.4 aprovada em 27/11/2026, 22h40 ("ok"). Corrige o que o `--write` da 1.0.3 mostrou:
- **F1:** endereços com acento ou "ç" são convertidos para a forma só com ASCII antes de cada pedido (RFC 3987). O fiifacil.com.br parou por isso.
- **F2:** antes do robots.txt, o script verifica se o nome do site ainda existe na internet (DNS), primeiro com e depois sem o `www.`. Sem DNS, o C5 fica "host_inexistente", que é site extinto. Com DNS e sem resposta, fica "host_inacessivel", que é falha temporária. A coluna nova `dns` registra a consulta.
- **F3:** a repetição só dos 19 sites que falharam por motivo técnico. Ela é publicada numa pasta nova, e o manifesto guarda o modo e a lista dos sites. O script não aceita gravar essa repetição na pasta do v1, que fica intacta.

O que você vai fazer, na ordem:
1. conferir e testar a 1.0.4 antes de instalar (bloco 1);
2. instalar, guardando a 1.0.3 em `archive/` (bloco 2);
3. rodar uma prévia em 3 dos 19 sites (bloco 3).

**Se der erro:** se algum bloco parar com `AssertionError`, `ERRO` ou `FAILED`, pare ali e me mande a saída.

---

## Bloco 1. Conferir e testar antes de instalar

```bash
cd ~/projetos/Doutorado_Gilberto
source .venv_gilberto/bin/activate
ESP="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-27/cd07b_A_diag_r4_104"
( cd "$ESP" && sha256sum -c SHA256SUMS )
python "$ESP/diag_candidatos_cd07b_r4.py" --coletor scripts/cd07b_coletar_portais.py --self-test 2>&1 | tee logs/cd07b_r4/selftest_104.txt | tail -3
```

- **`sha256sum -c`:** as duas linhas terminam em `OK`.
- **Self-test:**
  - `triagem real: 117 hosts ao diagnostico; sha256 confere; 108 grupos`
  - `CD01 real: 346 tickers`
  - `SELF-TEST OK: 120 verificacoes`

## Bloco 2. Instalar (só se o bloco 1 terminou em `SELF-TEST OK`)

O bloco confere que o script instalado é a 1.0.3 antes de copiar a 1.0.4. A 1.0.3 vai para `archive/`.

```bash
ESP="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-27/cd07b_A_diag_r4_104"
ARQ=archive/CD07bA_R4_R103_20261127
echo "35e5cd3b020007734ab8946ceacc3a98f06b87b1713280973177dbdca5758e46  scripts/diag_candidatos_cd07b_r4.py" | sha256sum -c - \
  && mkdir -p "$ARQ" && mv scripts/diag_candidatos_cd07b_r4.py "$ARQ/" \
  && cp "$ESP/diag_candidatos_cd07b_r4.py" scripts/ && cp "$ESP/INSTRUCOES_CD07b_r4_104.md" documentacao/ \
  && sha256sum scripts/diag_candidatos_cd07b_r4.py "$ARQ/diag_candidatos_cd07b_r4.py"
```

- **Primeira linha:** `scripts/diag_candidatos_cd07b_r4.py: OK`.
- **As duas últimas linhas devem começar com:**
  - script novo (1.0.4): `afec14ea7f743d4b54d2efccfe624e5b4bb0d28401a8c80caf9463321fddfc93`
  - script guardado em `archive/` (1.0.3): `35e5cd3b020007734ab8946ceacc3a98f06b87b1713280973177dbdca5758e46`

## Bloco 3. Prévia em 3 dos 19 sites

Os 3 sites representam os três tipos de falha:
- o fiifacil.com.br parou com o erro do "ç";
- o analisa.genialinvestimentos.com.br esgotou o tempo;
- o ticker11.com.br não respondeu.

A prévia não grava nada no projeto, só o log, e leva uns 5 minutos. A última linha copia o log para o espelho.

```bash
python scripts/diag_candidatos_cd07b_r4.py diagnosticar --hosts fiifacil.com.br,analisa.genialinvestimentos.com.br,ticker11.com.br 2>&1 | tee "logs/cd07b_r4/previa104_$(date +%Y%m%d_%H%M).txt"
cp logs/cd07b_r4/previa104_*.txt logs/cd07b_r4/selftest_104.txt "/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-27/cd07b_A_diag_r4_104/"
```

O que conferir:
- cada site tem uma linha `dns ...`;
- o fiifacil.com.br não mostra `ERRO_INTERNO`.

No fim, a prévia mostra uma estimativa de tempo para os 117 sites. Pode ignorar essa linha: a repetição roda só 19.

Quando terminar, me avise.

## Depois (não rode ainda)

A repetição dos 19 sites só roda depois que eu olhar a prévia. Ela leva uns 10 minutos e publica em `diagnosticos/cd07b_r4_v1_repeticao/`, com manifesto e sha256. A pasta `diagnosticos/cd07b_r4_v1/` não é tocada.

```bash
H19=analisa.genialinvestimentos.com.br,ativonabolsa.com.br,blog.genialinvestimentos.com.br,comoinvestir.thecap.com.br,diversificainvestimentos.com.br,ehtrend.com.br,exame.abril.com.br,fiifacil.com.br,hubinvestor.com.br,investidordefuturo.com.br,investimentosnapratica.com.br,investplus.com.br,lucandonabolsa.com.br,maisumextra.com.br,marketinsider.com.br,milionarioz.com.br,necton.com.br,ticker11.com.br,tlon.com.br
python scripts/diag_candidatos_cd07b_r4.py diagnosticar --write --hosts "$H19" --output-dir diagnosticos/cd07b_r4_v1_repeticao 2>&1 | tee "logs/cd07b_r4/write104_repeticao_$(date +%Y%m%d_%H%M).txt"
```

Em seguida vem a cópia para o espelho. Vão só as tabelas, o resumo, o manifesto e os logs. O WARC fica no WSL, porque os pedidos gravados nele levam o e-mail do contato.

```bash
DEST="/mnt/c/Users/Gilberto Junior/Documents/doutorado_espelho/registros/2026-11-27/cd07b_r4_v1_repeticao"
mkdir -p "$DEST"
cp diagnosticos/cd07b_r4_v1_repeticao/*.csv diagnosticos/cd07b_r4_v1_repeticao/*.txt diagnosticos/cd07b_r4_v1_repeticao/*.json "$DEST"/
cp logs/cd07b_r4/write104_repeticao_*.txt "$DEST"/
python - "$DEST" <<'PY'
import hashlib, json, pathlib, sys
d = pathlib.Path(sys.argv[1])
man = json.loads((d / "cd07b_r4_manifesto.json").read_text(encoding="utf-8"))
copiados = [k for k in man["outputs_sha256"] if "/" not in k]
ruins = [k for k in copiados if hashlib.sha256((d / k).read_bytes()).hexdigest() != man["outputs_sha256"][k]]
print(f"modo {man['modo']}; {man['n_hosts']} hosts; {len(copiados)} arquivos copiados;", "todos conferem" if not ruins else f"DIVERGEM: {ruins}")
PY
```

A última linha deve ser: `modo repeticao_parcial; 19 hosts; 9 arquivos copiados; todos conferem`.
