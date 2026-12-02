# Referências públicas

Verificadas em **1 de dezembro de 2026** por consulta às páginas públicas oficiais ou ao repositório PnP. Links servem de base para decisões; não comprovam implantação nem validam este laboratório em nuvem. Não foi copiado código das amostras. Versões de ferramentas devem ser confirmadas na documentação antes de configurar um ambiente.

| Fonte | Uso e limite |
| :-- | :-- |
| [Microsoft Learn — SPFx development environment](https://learn.microsoft.com/en-us/sharepoint/dev/spfx/set-up-your-development-environment) | Toolchain e compatibilidade; não assumir que amostras antigas usam o mesmo ambiente |
| [Microsoft Learn — PnPjs with SPFx](https://learn.microsoft.com/en-us/sharepoint/dev/spfx/web-parts/guidance/use-sp-pnp-js-with-spfx-web-parts) | Contexto para adaptar CRUD; não é código deste projeto |
| [PnP — SharePoint CRUD sample](https://github.com/pnp/sp-dev-fx-webparts/tree/main/samples/sharepoint-crud) | Exemplo comunitário com React e outras opções; consultar versão/licença antes de reutilizar |
| [Microsoft Learn — SharePoint and Power Automate](https://learn.microsoft.com/en-us/power-automate/sharepoint-overview) | Integração com fluxos; receita local não é solução importável |
| [Microsoft Learn — Graph listItem](https://learn.microsoft.com/en-us/graph/api/resources/listitem?view=graph-rest-1.0) | Recurso usado para o contrato de leitura |
| [Microsoft Learn — Create listItem](https://learn.microsoft.com/en-us/graph/api/listitem-create?view=graph-rest-1.0) | Escrita futura; adaptador entregue é somente leitura |
| [Microsoft Learn — Graph throttling](https://learn.microsoft.com/en-us/graph/throttling) | Tratamento de 429/Retry-After; agendamento real fica no host |
| [Databricks — IDE extension](https://docs.databricks.com/aws/en/dev-tools/vscode-ext/) | Desenvolvimento a partir do VS Code; execução requer workspace |
| [Databricks — CLI](https://docs.databricks.com/aws/en/dev-tools/cli/) | Operações de terminal; não implica execução neste trabalho |
| [GitHub Docs — Copilot custom instructions](https://docs.github.com/en/copilot/concepts/prompting-and-context/custom-instructions) | Instruções por contexto; suporte varia por cliente e elas não substituem revisão |
| [Azure Architecture Center — Asynchronous Request-Reply](https://learn.microsoft.com/en-us/azure/architecture/patterns/asynchronous-request-reply) | Contrato de aceitação e consulta de estado |
| [Azure Architecture Center — Queue-Based Load Leveling](https://learn.microsoft.com/en-us/azure/architecture/patterns/queue-based-load-leveling) | Referência para evolução com broker; lista SharePoint e SQLite não herdam essas garantias |

A [análise de viabilidade](feasibility-and-evidence.md) relaciona as fontes com cada decisão e revisita os artigos de Stefan Koch e Ethan Guyant, incluindo limitações de acesso e passos históricos que não seriam adotados. Fontes oficiais atuais orientam requisitos de API e segurança. Não se reivindica novidade ou originalidade por ausência de uma solução idêntica em buscas.

## Fontes adicionais da arquitetura proposta

- [SPFx / APIs protegidas por Entra ID](https://learn.microsoft.com/en-us/sharepoint/dev/spfx/use-aadhttpclient)
- [Power Automate / child flows](https://learn.microsoft.com/en-us/power-automate/create-child-flows)
- [Power Automate / tratamento de erros](https://learn.microsoft.com/en-us/power-automate/guidance/coding-guidelines/error-handling)
- [Service Bus / locks e confirmação de entrega](https://learn.microsoft.com/en-us/azure/service-bus-messaging/message-transfers-locks-settlement)
- [Service Bus / conector](https://learn.microsoft.com/en-us/connectors/servicebus/)
- [Outbox / referência oficial com Cosmos DB](https://learn.microsoft.com/en-us/azure/architecture/databases/guide/transactional-outbox-cosmos)
- [Graph / Selected permissions](https://learn.microsoft.com/en-us/graph/permissions-selected-overview)
- [SharePoint / aposentadoria de Add-Ins e ACS](https://learn.microsoft.com/en-us/sharepoint/dev/sp-add-ins/add-ins-and-azure-acs-retirements-faq)
- [Databricks / disparo de job](https://docs.databricks.com/api/jobs/v2/run-now)
- [VS Code / custom instructions](https://code.visualstudio.com/docs/agent-customization/custom-instructions)

As páginas Databricks de IDE/CLI já listadas são do conjunto AWS. O estudo não as apresenta como validação de configuração no Azure; a homologação deve consultar a documentação do ambiente selecionado.
