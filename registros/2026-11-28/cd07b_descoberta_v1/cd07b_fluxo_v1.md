# CD07b-A — fluxo da descoberta de fontes, lista v1 (28/11/2026)

Números do diagrama de fluxo, no formato do PRISMA 2020 [page2021prisma]. O desenho final do artigo sai com os números da lista v1.1, depois da rodada única do diagnóstico complementar.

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

## Diagnóstico r4 (com a repetição dos 19 hosts com falha técnica)
- Excluídos: **76**
  - C5, acesso não permitido ou impossível: 32
    - robots.txt recusado (403, 522, 526): 13
    - robots.txt veta os caminhos necessários: 1
    - host_inexistente (DNS −2): 9
    - dns_sem_endereco (DNS −5): 4
    - dns_sem_resposta (DNS −3): 1
    - host_inacessivel: 4
  - C7, menos de 100 itens de FII na janela: 39
  - C1, domínio passou a outro site: 3
  - duplicado de fonte já incluída: 1
  - C2, acesso recusado: 1
- Aguardando classificação (rodada única do diagnóstico complementar): **22**
- Incluídos: **19**

## Fontes de notícias depois da lista v1
3 existentes + 19 novas = **22 fontes**.

```mermaid
flowchart TD
  A["M1 Common Crawl: 238 hosts"] --> U
  B["M2 buscador: 164 hosts"] --> U
  C["M3 literatura: 12 hosts"] --> U
  E["M4 CD07a: 7 hosts"] --> U
  U["União: 388 hosts"] --> T["Triagem"]
  T --> TX["Excluídos: 268 (C1 236; C4 32)"]
  T --> TF["Já eram fontes: 3"]
  T --> R["Diagnóstico r4: 117 hosts"]
  R --> RX["Excluídos: 76 (C5 32; C7 39; C1 3; duplicado 1; C2 1)"]
  R --> RA["Aguardando classificação: 22"]
  R --> RI["Incluídos: 19"]
  TF --> F["Fontes da lista v1: 22"]
  RI --> F
```
