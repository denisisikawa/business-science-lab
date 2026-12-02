# Arquitetura de referência independente

Este documento distingue a demonstração executável do **desenho proposto para implementação**. O detalhamento de tecnologias e responsabilidades está em [solution-blueprint.md](solution-blueprint.md); a fundamentação crítica em [feasibility-and-evidence.md](feasibility-and-evidence.md). Nenhum diagrama representa uma implantação existente.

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

## Contexto completo proposto

```mermaid
flowchart TB
  USER[Solicitante de um resumo sintético] --> UI[Power Apps OU SharePoint SPFx / React]
  UI --> AUTH[Microsoft Entra ID]
  UI --> API[API de solicitações / Azure Functions]
  API --> SQL[(Azure SQL: pedidos / outbox / execuções)]
  SQL --> PUB[Publicador de outbox com lease]
  PUB --> BUS[Azure Service Bus: trabalho e eventos]
  BUS --> WK[Worker de serviços]
  WK --> JOB[Databricks Jobs API]
  JOB --> DATA[PySpark / Delta / Unity Catalog]
  GRAPH[Microsoft Graph: fonte sintética autorizada] --> DATA
  WK --> SQL
  REC[Reconciliador de execução e estado] --> JOB
  REC --> SQL
  BUS --> PA[Power Automate: fluxo pai / filho reutilizável]
  PA --> TEST[Notificação de teste / efeito controlado]
  PA --> LEDGER[Ledger de operação na API]
  LEDGER --> SQL
  BUS --> DLQ[DLQ / investigação / replay aprovado]
  DEV[GitHub / Copilot / VS Code / Databricks CLI] -. desenvolvimento e revisão .-> API
  DEV -. desenvolvimento e revisão .-> DATA
  MON[Monitoramento / correlação / Key Vault] -. controles transversais .-> API
```

O caminho acima usa mensageria dedicada. A alternativa Microsoft 365, de menor complexidade, está descrita no blueprint: utiliza SharePoint como registro e Power Automate como orquestrador, sem atribuir a uma lista garantias de broker. Identidade e observabilidade são controles transversais; as linhas pontilhadas não representam transporte de dados de negócio.

## Sequência de um processamento longo — proposta

```mermaid
sequenceDiagram
  actor U as Solicitante
  participant API as API autorizada
  participant DB as Banco / outbox
  participant P as Publicador
  participant Q as Service Bus
  participant W as Worker
  participant D as Databricks
  participant R as Reconciliador
  U->>API: POST pedido + chave
  API->>DB: Transação: pedido + evento
  DB-->>API: Commit
  API-->>U: 202 + Location
  P->>DB: Reservar evento pendente
  P->>Q: Publicar eventId estável
  P->>DB: Confirmar publicação
  Q->>W: Entrega Peek-Lock
  W->>DB: Reservar chave de execução
  W->>D: Disparar job com token estável
  D-->>W: runId
  W->>DB: Persistir runId / execução
  W->>Q: Complete da entrega
  Note over Q,D: Aceitação do job não é conclusão do pedido
  R->>D: Consultar runId
  D-->>R: Conclusão + resultado
  R->>DB: Resultado + evento de conclusão
  U->>API: GET estado
  API->>DB: Ler com autorização por pedido
  API-->>U: Estado e referência de resultado
```

As janelas de falha entre envio externo e persistência precisam dos ensaios descritos no plano. Não se pressupõe transação distribuída entre banco, broker, Power Automate e Databricks.

## Estados de negócio — proposta em nuvem

```mermaid
stateDiagram-v2
  [*] --> accepted
  accepted --> queued
  accepted --> cancelled: antes de efeito
  queued --> running
  running --> succeeded
  running --> retry_scheduled: falha recuperável e orçamento restante
  retry_scheduled --> queued
  running --> failed: rejeição definitiva / tentativas esgotadas
  running --> needs_review: efeito externo ambíguo
  needs_review --> succeeded: conclusão comprovada
  needs_review --> failed: falha comprovada
  needs_review --> queued: replay aprovado após reconciliação
```

Esses estados são uma proposta. O runtime local mantém seu vocabulário menor (`pending`, `retry`, `dead`, `succeeded`, `deleted`); alterar a documentação não adiciona esses recursos ao código.
