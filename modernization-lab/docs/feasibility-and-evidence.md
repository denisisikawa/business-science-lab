# Viabilidade e leitura crítica das referências

Revisão em **1 de dezembro de 2026**. “Há documentação para essa capacidade” é diferente de “a solução completa foi construída e validada”. O projeto formula uma possibilidade técnica e um plano para testá-la. Não descreve experiência interna, autoria de solução empresarial ou resultado operacional.

## O que cada fonte realmente sustenta

| Bloco / referência | O que pode fundamentar | O que continua dependendo deste projeto |
| :-- | :-- | :-- |
| [PnP — SharePoint CRUD](https://github.com/pnp/sp-dev-fx-webparts/tree/main/samples/sharepoint-crud) | Amostra pública de CRUD, inclusive React, no ecossistema SPFx | Modernizar a UI, escolher versões compatíveis, autorização e testes no tenant |
| [SPFx com API protegida por Entra ID](https://learn.microsoft.com/en-us/sharepoint/dev/spfx/use-aadhttpclient) | Integração suportada do cliente SPFx com APIs protegidas | Criar a API, aprovar permissões e verificar autorização por pedido |
| [Power Automate com SharePoint](https://learn.microsoft.com/en-us/power-automate/sharepoint-overview) e [child flows](https://learn.microsoft.com/en-us/power-automate/create-child-flows) | Gatilhos e tarefas reutilizáveis dentro de solução | Projetar catálogo, estados, ledger, reconciliação e operação |
| [Tratamento de erros em fluxos](https://learn.microsoft.com/en-us/power-automate/guidance/coding-guidelines/error-handling) | Encaminhar falha, timeout e ações subsequentes | Evitar duplicação de efeito e recursão de alertas |
| [Asynchronous Request-Reply](https://learn.microsoft.com/en-us/azure/architecture/patterns/asynchronous-request-reply) | Separar aceitação HTTP de acompanhamento da conclusão | Implementar armazenamento, segurança, workers e tempos de consulta |
| [Queue-Based Load Leveling](https://learn.microsoft.com/en-us/azure/architecture/patterns/queue-based-load-leveling) | Fundamentar desacoplamento por fila | Dimensionar consumo, retenção e limite de pressão para o cenário |
| [Service Bus: locks e settlement](https://learn.microsoft.com/en-us/azure/service-bus-messaging/message-transfers-locks-settlement) | Entendimento do ciclo de entrega e confirmação | Deduplicação de efeito, recuperação e acompanhamento de job longo |
| [Outbox oficial com Cosmos DB](https://learn.microsoft.com/en-us/azure/architecture/databases/guide/transactional-outbox-cosmos) | Referência do problema entre persistir e publicar | A opção SQL proposta é adaptação; não é o mesmo código ou mecanismo de change feed |
| [Conector Service Bus](https://learn.microsoft.com/en-us/connectors/servicebus/) | Possibilidade de conectar Power Automate a mensagens; categoria Premium consultada | Validar autenticação, locks, região, limites, licença e conexões do ambiente |
| [Graph listItem](https://learn.microsoft.com/en-us/graph/api/resources/listitem?view=graph-rest-1.0), [Selected permissions](https://learn.microsoft.com/en-us/graph/permissions-selected-overview) e [throttling](https://learn.microsoft.com/en-us/graph/throttling) | Acesso a itens, concessão por recurso e tratamento de limites | Aprovar recursos específicos, mapear schema, paginar e testar negativa de acesso |
| [Jobs API run-now](https://docs.databricks.com/api/jobs/v2/run-now) | Disparar job com token de idempotência documentado | Persistir runId, consultar conclusão e deduplicar publicação do resultado |
| [Extensão Databricks](https://docs.databricks.com/aws/en/dev-tools/vscode-ext/) e [CLI](https://docs.databricks.com/aws/en/dev-tools/cli/) | Fluxo de desenvolvimento e operação a partir do terminal/editor | Configurar autenticação do ambiente escolhido e executar testes de integração; as páginas citadas são da documentação AWS e não validam configuração Azure |
| [GitHub custom instructions](https://docs.github.com/en/copilot/concepts/prompting-and-context/custom-instructions) e [VS Code](https://code.visualstudio.com/docs/agent-customization/custom-instructions) | Disponibilizar convenções e contexto à assistência de IA | Verificar suporte no cliente, avaliar alterações e impedir entrada de material privado |

## Artigos identificados na pesquisa inicial

### Stefan Koch — integração SharePoint / Databricks

[From SharePoint to Databricks – and Back](https://www.stefanko.ch/p/databricks-sharepoint-integration/), publicado em 28/05/2025. O autor descreve leitura/escrita de arquivos usando Graph e Databricks. É uma evidência pública da combinação tecnológica, não do fluxo completo proposto neste estudo.

A leitura crítica é necessária: o texto inclui configuração legada em `appinv.aspx` e permissões abrangentes. O projeto **não adota esses passos**. A [FAQ oficial de aposentadoria de Add-Ins/ACS](https://learn.microsoft.com/en-us/sharepoint/dev/sp-add-ins/add-ins-and-azure-acs-retirements-faq) registra o encerramento desses mecanismos no SharePoint Online em 02/04/2026. A implementação proposta usaria identidade Entra e concessões atuais por recurso, verificadas com a administração do ambiente.

### Ethan Guyant — notificações de falhas centralizadas

[Elevate Power Automate Error Handling with Centralized Failure Notifications](https://medium.com/microsoft-power-automate/elevate-power-automate-error-handling-with-centralized-failure-notifications-a1a1de0b0155), publicado em 28/10/2024. O trecho público apresenta contatos de notificação centralizados em SharePoint e fluxos reutilizáveis. O texto integral é restrito a membros; a análise se limita ao conteúdo publicamente acessível, sem supor detalhes ocultos.

O artigo inspira a separação entre destinatários, templates e execução. Não comprova uma lista como fila universal, um ledger de efeitos ou o tratamento de todas as janelas de falha. Para o mecanismo de reuso e erro, o desenho também se apoia na documentação oficial de child flows e tratamento de falhas.

Artigos de terceiros são contexto histórico e inspiração creditada. Requisitos de API, suporte e segurança são verificados em fontes oficiais atuais. Nenhuma fonte foi copiada como implementação própria.

## Escada de evidência

1. **Documentado publicamente:** capacidades isoladas e padrões das fontes acima.
2. **Proposto neste estudo:** seleção de componentes, dois caminhos de implantação, interfaces, estados e responsabilidades.
3. **Exercitado localmente:** React CRUD, API/SQLite, deduplicação, versão, retry e leitura Graph simulada.
4. **Ainda a validar:** SPFx instalado, fluxo real, permissões, mensagem/lock, job Databricks, segurança, carga, custos e recuperação.

A viabilidade é uma hipótese fundamentada com critérios de teste. Compatibilidade de serviços não equivale a comprovação de desempenho, SLA, economia ou prontidão para produção.
