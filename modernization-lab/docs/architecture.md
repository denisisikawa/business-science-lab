# Arquitetura de referência independente

## Executado localmente

```mermaid
flowchart LR
  U[Pessoa com dados fictícios] --> R[React CRUD]
  R -->|POST + chave| A[API Python local]
  A -->|202 + Location| R
  A --> S[(SQLite: jobs + events)]
  R -->|GET estado| A
  W[Worker manual: uma etapa] -->|transação exclusiva| S
  S --> X[Exportação JSON minimizada]
  X -. upload opcional .-> D[Notebook de referência Databricks]
```

A transação `BEGIN IMMEDIATE` serializa alteração e processamento. O cálculo sintético e a gravação de resultado/estado/evento acontecem na mesma transação. Se o processo termina antes do commit, o SQLite reverte a etapa; não há efeito externo a reconciliar. Isso é uma propriedade limitada ao laboratório: enviar e-mail ou chamar um serviço fora da transação muda o problema.

```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> pending: edição com versão
  pending --> deleted: excluir antes de processar
  pending --> succeeded: cálculo concluiu
  pending --> retry: falha simulada
  retry --> retry: falha e tentativas restantes
  retry --> succeeded: nova tentativa concluiu
  retry --> dead: terceira falha
```

`deleted` preserva a chave original; o replay não recria o trabalho. `dead` exige investigação; o laboratório não oferece replay automático. `version` muda em cada alteração/processamento. `events` registra estados, sem título ou credenciais. Tempos são segundos UTC Unix. A interface é manual; não há escalonador em segundo plano.

## Possível evolução em nuvem — não implementada

```mermaid
flowchart LR
  C[Power Apps ou SPFx/React] --> API[API autenticada + autorização]
  API -->|aceitar + status| DB[(Solicitações + outbox)]
  DB --> PUB[Publicador da outbox]
  PUB --> Q[Azure Service Bus]
  Q --> WK[Worker idempotente]
  WK --> DLQ[Falhas definitivas / DLQ]
  WK --> PA[Adaptador de automação / Power Automate]
  WK --> ST[(Resultados + trilha)]
  G[Microsoft Graph / SharePoint de demonstração] --> IN[Ingestão paginada autorizada]
  IN --> LAKE[Databricks: dados sintéticos]
```

Outbox, broker, autenticação e worker distribuído são decisões propostas, não recursos deste código. Cada consumidor precisa de deduplicação persistente por operação, timeout, política de retry e compensação quando cabível. A aceitação e publicação não devem deixar uma janela de perda silenciosa; outbox e reconciliação são opções a avaliar. Não se promete exactly-once para efeitos externos.

Uma lista SharePoint pode registrar solicitações de baixo volume em uma experiência Microsoft 365. Não substitui um broker com entrega, locks, dead-letter e controle de pressão próprios. Compare limites e necessidade de recuperação antes de escolher o mecanismo. O laboratório local também não implementa o padrão completo de Queue-Based Load Leveling; ele permite observar parte do ciclo de estados.

As duas figuras distinguem evidência executável de desenho futuro. Elas não descrevem sistema de empregador e não sustentam estimativas de escala ou disponibilidade.
