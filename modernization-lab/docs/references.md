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

Foram priorizadas fontes primárias; artigos de terceiros citados em conversas anteriores não são evidência necessária para esta implementação. Não há conclusão sobre novidade ou originalidade baseada na ausência de uma solução idêntica em buscas.

## Artigos e guias complementares — consultados em 2 de dezembro de 2026

- [Ethan Guyant — Elevate Power Automate Error Handling with Centralized Failure Notifications](https://ethanguyant.com/2024/10/28/elevate-power-automate-error-handling-with-centralized-failure-notifications/): notificações reutilizáveis e cadastro centralizado; não é origem do código.
- [Stefan Koch — From SharePoint to Databricks – and Back](https://www.stefanko.ch/p/databricks-sharepoint-integration/): integração de arquivos via Graph; não é uma fila de solicitações.
- [Microsoft Learn — Employ robust error handling](https://learn.microsoft.com/en-us/power-automate/guidance/coding-guidelines/error-handling): diagnóstico e notificações.
- [VS Code — The Coding Harness Behind GitHub Copilot in VS Code](https://code.visualstudio.com/blogs/2026/05/15/agent-harnesses-github-copilot-vscode/): contexto, ferramentas de edição e terminal.
- [VS Code — Set up a context engineering flow](https://code.visualstudio.com/docs/agents/guides/context-engineering-guide): instruções e contexto reutilizáveis.
- [VS Code — Use prompt files](https://code.visualstudio.com/docs/agent-customization/prompt-files): prompts estruturados.

A redução da barreira técnica para alterações rotineiras é um objetivo do framework, não um resultado mensurado nem uma dispensa de revisão especializada.
