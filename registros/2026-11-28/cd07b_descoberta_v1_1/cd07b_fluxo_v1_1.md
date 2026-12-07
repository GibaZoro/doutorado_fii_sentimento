# CD07b-A — fluxo da descoberta de fontes, lista v1.1 (28/11/2026)

Números finais do diagrama de fluxo, no formato do PRISMA 2020 [page2021prisma]. Substitui o fluxo da lista v1: os 22 sites que aguardavam classificação passaram pela rodada única do diagnóstico complementar (D1a) e pela conferência G1a.

## Identificação (quatro molduras)
- M1, Common Crawl: 36.755 URLs de 5.572 hosts; 238 hosts acima do corte.
- M2, buscador: 36 consultas fixas, 629 resultados, 164 hosts.
- M3, literatura e datasets: 12 hosts.
- M4, tabela da sondagem CD07a: 7 hosts.
- União, sem repetição: **388 hosts**.

## Triagem
- Excluídos: 268 (C1 236; C4 32).
- Já eram fontes: 3 (Suno, InfoMoney, Money Times).
- Para o diagnóstico r4: **117 hosts**.

## Diagnóstico (r4, repetição dos 19 com falha técnica, rodada única D1a e G1a)
- Excluídos: **94**
  - C5, acesso não permitido ou impossível: 32
    - robots.txt recusado (403, 522, 526): 13
    - robots.txt veta os caminhos necessários: 1
    - host_inexistente (DNS −2): 9
    - dns_sem_endereco (DNS −5): 4
    - dns_sem_resposta (DNS −3): 1
    - host_inacessivel: 4
  - C7, menos de 100 itens de FII na janela ou contagem não confirmada: 46
    - 39 da lista v1;
    - 7 da rodada única: bloomberglinea (75), cnnbrasil (66), fiibrasil.com (2), fiibrasil.com.br (9), traders.com.br (37); trademarketbrasil (F6 18 de 30); investidorinstitucional (107, entre 100 e 199, G2a)
  - não recuperado (C6), sem sitemap legível ou só parte do sitemap: 10
    - istoedinheiro, folha, valor.globo.com, valor.com.br (segue o valor.globo.com), valorinveste, capitalaberto, correio.rac, inteligenciafinanceira, uqbar, caminhoparariqueza
  - C1, domínio passou a outro site: 3
  - C2, acesso recusado ou paywall: 2 (br.advfn com 403; economia.estadao com paywall nas 3 notícias abertas)
  - duplicado de fonte já incluída: 1
- Incluídos: **23** (19 da lista v1; 4 da rodada única: statusinvest, acionista, investidor10, clicagoias)

## Fontes de notícias depois da lista v1.1
3 existentes + 23 novas = **26 fontes**.

```mermaid
flowchart TD
  A["M1 Common Crawl: 238 hosts"] --> U
  B["M2 buscador: 164 hosts"] --> U
  C["M3 literatura: 12 hosts"] --> U
  E["M4 CD07a: 7 hosts"] --> U
  U["União: 388 hosts"] --> T["Triagem"]
  T --> TX["Excluídos: 268 (C1 236; C4 32)"]
  T --> TF["Já eram fontes: 3"]
  T --> R["Diagnóstico: 117 hosts"]
  R --> RX["Excluídos: 94 (C5 32; C7 46; não recuperado 10; C1 3; C2 2; duplicado 1)"]
  R --> RI["Incluídos: 23"]
  TF --> F["Fontes da lista v1.1: 26"]
  RI --> F
```
