# Integrações opcionais em ambiente de desenvolvimento

O [blueprint da solução](solution-blueprint.md) define responsabilidades e alternativas de implantação. Esta página complementa o desenho com passos de integração.

Nenhum passo abaixo foi executado em tenant ou workspace. Use apenas recursos próprios/autorizados e dados fictícios. Credenciais não entram no Git, nos argumentos de comandos, em prompts ou em logs.

## SPFx / React / PnP

O React executável deste projeto usa HTTP local. Não é uma web part SPFx nem uma cópia do exemplo PnP. Para portar:

1. Gere um projeto SPFx React limpo seguindo a [documentação atual do ambiente](https://learn.microsoft.com/en-us/sharepoint/dev/spfx/set-up-your-development-environment). Consulte a matriz de compatibilidade para combinar SPFx, React, Node e toolchain. Não copie o `package.json` do laboratório para o host SPFx.
2. Separe o componente de apresentação de `createRoot`, CSS e transporte. Use o ciclo de renderização definido pelo host SPFx e a versão de React que ele suporta.
3. Para CRUD de uma lista de demonstração, implemente o transporte com [PnPjs e contexto SPFx](https://learn.microsoft.com/en-us/sharepoint/dev/spfx/web-parts/guidance/use-sp-pnp-js-with-spfx-web-parts). Leia o [exemplo CRUD PnP](https://github.com/pnp/sp-dev-fx-webparts/tree/main/samples/sharepoint-crud) como referência conceitual: versões antigas de amostras não são uma recomendação de dependências atuais.
4. Defina campos e nomes internos estáveis; use ETags/controle de concorrência no adaptador em vez de assumir que o inteiro `version` local protege uma lista remota. Valide autorização no serviço, não apenas na UI.
5. Faça testes de criar, ler, alterar, excluir, acesso negado, conflito e acessibilidade no tenant. Gere e revise o `.sppkg` com a toolchain correspondente antes de disponibilizar no catálogo.

## Power Automate — receita, não exportação importável

Cenário alternativo pequeno: registrar um pedido sintético numa lista e simular uma notificação. Campos sugeridos, criados somente numa lista nova:

| Nome interno sugerido | Tipo | Papel |
| :-- | :-- | :-- |
| Title | Texto | Descrição fictícia |
| RequestKey | Texto com valor único | Deduplicação de entrada |
| Service | Escolha | Somente `summary` |
| Status | Escolha | pending, processing, succeeded, retry, dead |
| Attempts | Número inteiro | Limite de três tentativas |
| Synthetic | Sim/Não | Sempre Sim |
| CorrelationId | Texto | Diagnóstico sem payload |

Receita manual: criar uma solução em ambiente de desenvolvimento, usar variáveis de ambiente/referências de conexão, adicionar gatilho SharePoint “When an item is created”, validar `Synthetic` e `Service`, registrar estado inicial e chamar somente uma ação de teste. Use escopos Try/Catch/Finally e Configure run after para classificar falhas; registre estado final e correlação sem tokens. Defina explicitamente política de retry das ações e concorrência do gatilho. Um fluxo de reconciliação agendado pode detectar pedidos parados.

O gatilho “created” evita um ciclo causado pelas próprias atualizações, mas não resolve entrega duplicada. Concorrência igual a um também não garante idempotência de efeitos. Para enviar uma notificação real, mantenha um ledger de operação e trate a janela em que a ação conclui e o status não é gravado; pode exigir reconciliação. Não combinar retries automáticos de conectores com o contador local sem um orçamento comum. O laboratório não fornece esse ledger remoto.

Teste em desenvolvimento: entrada válida, serviço desconhecido, Synthetic falso, duplicata, acesso negado, throttling, timeout após possível efeito, falha de gravação do estado e pedido parado. Verifique DLP, licenças de conectores, proprietários, conexões e histórico de execução. A referência oficial de [SharePoint com Power Automate](https://learn.microsoft.com/en-us/power-automate/sharepoint-overview) cobre a integração; o contrato e os estados acima são escolhas deste laboratório.

## Microsoft Graph

`graph_adapter.py` demonstra leitura e minimização com transporte injetado. O host é responsável por obter token via mecanismo autorizado, renovar credenciais e chamar HTTPS com timeout; o módulo não autentica nem acessa rede sozinho. Não acrescente um token fixo ao código.

Mapeamento esperado: campos `Synthetic` booleano, `Status` e `Attempts`. A coluna Synthetic é uma barreira de contrato, não anonimização: uma fonte real não se torna sintética por marcar um campo. Só aceite uma lista criada com dados artificiais. O retorno omite títulos, IDs e campos desconhecidos. Paginação segue apenas HTTPS no host Graph, detecta repetição e falha ao exceder o limite; não publica resultado parcial. Em 429, o chamador recebe `Throttled.retry_after` e deve agendar retry conforme Retry-After; 403 exige corrigir autorização, não repetir indefinidamente. Em produção, use SDK e políticas de timeout/backoff adequadas; o validador simplificado não é um conector completo.

Escolha o menor escopo de leitura compatível com o endpoint e cenário. Permissões Selected exigem tanto consentimento quanto concessão explícita sobre o recurso e não devem ser presumidas equivalentes a permissão ampla. Valide a [referência de listItem](https://learn.microsoft.com/en-us/graph/api/resources/listitem?view=graph-rest-1.0) e a configuração do tenant. O [endpoint de criação](https://learn.microsoft.com/en-us/graph/api/listitem-create?view=graph-rest-1.0) é referência para uma futura escrita; não é chamado por este adaptador e uma escrita não deve ser repetida cegamente após timeout.

## Databricks / VS Code / CLI

No laboratório, salve o conteúdo de `/api/export` como `synthetic-export.json` (ignorado pelo Git). Em workspace de desenvolvimento, use um Unity Catalog Volume autorizado para fazer upload desse JSON. O notebook `databricks/synthetic_summary.py` lê um array multilinha com schema explícito, rejeita linhas fora do contrato e agrega contagem/tentativas por serviço e estado. Não cria tabelas, jobs ou recursos automaticamente.

No VS Code, abra o projeto e siga a [extensão oficial](https://docs.databricks.com/aws/en/dev-tools/vscode-ext/) para selecionar workspace, autenticação e execução. Para a [CLI oficial](https://docs.databricks.com/aws/en/dev-tools/cli/), confirme a versão instalada com `databricks version`; configure um perfil de desenvolvimento por autenticação aprovada e use `databricks current-user me --profile <perfil-dev>` apenas nesse ambiente. Revise custos/permissões antes de executar o notebook. O CLI, o upload e o PySpark não foram validados em nuvem nesta entrega.
