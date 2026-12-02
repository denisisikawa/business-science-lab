# Série LinkedIn — Modernização com interfaces claras

Quatro rascunhos em português. Publicação exclusivamente manual, após revisão do PR. Sugestão editorial: dois por semana, na ordem abaixo, sem agendamento automático. O link de código usa a branch revisável; após merge, pode ser trocado por `main`. Não publicar um link de GitHub Pages antes de confirmar que a página foi disponibilizada.

## 1. Power Apps ou SPFx/React: a decisão começa pela manutenção

Uma tela mais personalizada também traz novas responsabilidades de engenharia.

Ao avaliar Power Apps e SPFx/React, eu começaria por algumas perguntas: quem vai manter a aplicação? Quais componentes precisam ser personalizados? Como serão feitos testes, revisão e distribuição? Que licenças e regras de governança entram na conta?

Power Apps pode atender bem a formulários e processos mantidos numa plataforma governada. SPFx/React pode fazer sentido quando a experiência dentro do SharePoint exige mais controle de interface e código. Migrar só faz sentido quando o benefício compensa o custo de manter essa escolha.

Preparei um laboratório independente com dados sintéticos: uma interface React para criar, consultar, editar e excluir solicitações antes do processamento. Ela roda localmente, sem tenant. A integração SPFx está documentada como próximo passo, sem apresentar a demo como um pacote já instalado.

O exemplo público de CRUD do PnP é uma boa referência de estudo. Para começar um projeto novo, também é necessário conferir a compatibilidade atual da toolchain SPFx; uma amostra antiga não define as dependências de hoje.

Qual critério mais pesa na sua decisão: experiência de uso, autonomia de manutenção ou governança?

Código e roteiro: https://github.com/denisisikawa/business-science-lab/tree/feat/independent-modernization-lab/modernization-lab

Referências:
https://github.com/pnp/sp-dev-fx-webparts/tree/main/samples/sharepoint-crud
https://learn.microsoft.com/en-us/sharepoint/dev/spfx/set-up-your-development-environment

#SharePoint #PowerApps #React #ArquiteturaDeSoftware

## 2. Serviços reutilizáveis precisam explicar como falham

Quando várias aplicações precisam de um mesmo serviço, padronizar a entrada é só o começo.

O contrato também precisa responder: o pedido foi apenas aceito ou já terminou? O que acontece se o cliente repetir a chamada? Como acompanhar uma falha? Quando parar de tentar?

No meu laboratório independente, a API aceita um pedido sintético, retorna HTTP 202 e informa onde consultar o estado. Uma chave evita criar o mesmo pedido duas vezes. A versão do registro detecta edição desatualizada. Falhas simuladas mostram o caminho até uma nova tentativa ou um estado terminal para investigação.

Isso permite discutir serviços reutilizáveis antes de conectar notificações reais. Power Automate pode integrar fluxos com listas SharePoint; a escolha precisa incluir controle de acesso, duplicatas e recuperação.

Uma lista pode registrar solicitações de baixo volume. Ela não oferece automaticamente as garantias de uma fila dedicada. A evolução desenhada no projeto usa um broker como opção de arquitetura, claramente separada do que foi executado localmente.

O resultado demonstrável aqui é o comportamento dos testes. Não há implantação empresarial ou ganho operacional atribuído à demo.

Como você investiga pedidos que foram aceitos, mas nunca chegaram a concluir?

Projeto: https://github.com/denisisikawa/business-science-lab/tree/feat/independent-modernization-lab/modernization-lab

Referências:
https://learn.microsoft.com/en-us/azure/architecture/patterns/asynchronous-request-reply
https://learn.microsoft.com/en-us/azure/architecture/patterns/queue-based-load-leveling
https://learn.microsoft.com/en-us/power-automate/sharepoint-overview

#PowerAutomate #SistemasDistribuidos #ArquiteturaDeSoftware

## 3. Integrar aplicações e dados exige um contrato pequeno e verificável

Um endpoint acessível ainda não é uma integração confiável.

No laboratório que preparei, a saída analítica contém apenas serviço, estado, tentativas e uma indicação explícita de dado sintético. Títulos e identificadores ficam fora desse conjunto. O objetivo é estudar o fluxo sem transportar detalhes desnecessários.

O adaptador de referência para Microsoft Graph cobre leitura paginada, validação de campos e resposta a throttling. Os testes usam transporte simulado. O notebook Databricks recebe um JSON sintético, aplica schema explícito e calcula contagens por serviço e estado.

Essa separação ajuda a localizar responsabilidades: autorização e token pertencem ao host; contrato e minimização pertencem à integração; regras analíticas pertencem à transformação. Marcar um campo como “sintético” não anonimiza uma fonte real: os dados precisam ser artificiais desde a origem.

VS Code e a CLI do Databricks entram como ferramentas de desenvolvimento e operação. O projeto documenta esse caminho, sem afirmar que houve execução em workspace ou acesso real ao Microsoft 365.

Qual falha você testa primeiro em uma integração: permissão negada, paginação incompleta ou limite de chamadas?

Código e limites: https://github.com/denisisikawa/business-science-lab/tree/feat/independent-modernization-lab/modernization-lab

Referências:
https://learn.microsoft.com/en-us/graph/api/resources/listitem?view=graph-rest-1.0
https://learn.microsoft.com/en-us/graph/throttling
https://docs.databricks.com/aws/en/dev-tools/vscode-ext/
https://docs.databricks.com/aws/en/dev-tools/cli/

#MicrosoftGraph #Databricks #EngenhariaDeDados #Integracao

## 4. Engenharia assistida por IA começa com critérios de revisão

Um pedido de alteração fica mais útil quando explica o contrato e o comportamento esperado em caso de falha.

No laboratório público, organizei instruções para o contexto do código: usar somente dados sintéticos, preservar deduplicação, evitar chamadas reais no worker e informar o que foi testado. Essas instruções foram escritas para a demonstração e podem ser examinadas junto com o código.

Um exemplo de tarefa seria: “Proponha uma alteração no serviço sintético. Descreva o contrato, preserve a chave de idempotência, adicione um teste que detecte duplicação e informe as limitações.”

O GitHub documenta custom instructions para fornecer contexto ao Copilot. O suporte varia conforme o cliente, e instruções não garantem que toda resposta seguirá as regras. Por isso, diff, testes e revisão humana continuam fazendo parte da entrega.

Neste projeto, a evidência é reproduzível: testes de concorrência e conflitos, tratamento de falhas e build da interface React. Não atribuo um percentual de produtividade à IA nem afirmo que o Copilot executou o trabalho.

Para mim, a pergunta útil é: consigo explicar e verificar a mudança que entrou no código?

Projeto e instruções: https://github.com/denisisikawa/business-science-lab/tree/feat/independent-modernization-lab/modernization-lab

Referência:
https://docs.github.com/en/copilot/concepts/prompting-and-context/custom-instructions

#GitHubCopilot #EngenhariaDeSoftware #IA #QualidadeDeSoftware

## Revisão editorial antes de publicar

Conferir que o texto descreve a demonstração; abrir os links; substituir links de branch somente após merge; revisar a imagem/diagrama junto com o texto; não adicionar métricas sem medição. Nenhum agradecimento nominal deve ser incluído sem confirmação do fato e consentimento para a redação e o canal. A série foi preparada como material educacional independente.
