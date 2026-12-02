# Modernização com interfaces claras — proposta de solução

**Estado: arquitetura de referência proposta.** O desenho seria implementado e validado em ambiente de desenvolvimento antes de qualquer avaliação de produção. A demonstração Python/React existente é uma prova local de comportamentos específicos, não a implementação da arquitetura em nuvem. Todos os cenários e dados são fictícios.

## 1. Contexto e objetivo

Uma organização fictícia mantém formulários, automações e análises que evoluem em ritmos diferentes. Um formulário precisa solicitar um processamento, acompanhar o resultado e avisar o usuário sem incorporar credenciais, integrações e regras de execução em cada tela.

A proposta seria separar experiência, catálogo de serviços, execução e dados. O primeiro caso seria **solicitar um resumo de capacidade sintético**, receber seu estado e consultar o resultado. Depois, uma notificação de teste poderia reutilizar a mesma infraestrutura. A composição é uma escolha deste estudo, fundamentada em capacidades públicas; não é descrita como solução inédita ou previamente implantada.

Critérios de sucesso a validar: nenhuma solicitação aceita sem registro persistente; duplicatas identificáveis; falhas recuperáveis sem repetição cega de efeitos; resultado rastreável até a entrada sintética; mudança de UI sem reescrever a regra de serviço. Não há meta de economia ou aceleração já medida.

## 2. Dois caminhos de implementação

| Dimensão | Caminho Microsoft 365, de menor complexidade | Caminho Azure, com mensageria dedicada |
| :-- | :-- | :-- |
| Interface | Power Apps **ou** SPFx + React + TypeScript | As mesmas alternativas, consumindo uma API |
| Registro autoritativo | Uma lista SharePoint exclusiva de demonstração | Azure SQL: solicitações, resultados e outbox na mesma base transacional |
| Entrada | Criar item com chave única e esquema validado | API Python em Azure Functions; API Management se houver necessidade de políticas centralizadas |
| Processamento | Power Automate com catálogo permitido e reconciliação agendada | Publicador da outbox → Azure Service Bus → workers Azure Functions |
| Reuso de automação | Fluxos pai/filho dentro de solução | Power Automate como consumidor de uma fila/subscrição própria de automações |
| Dados | Graph lê fonte sintética; Databricks processa e publica saída | Job Databricks disparado por adaptador; estado e execução reconciliados |
| Limite decisivo | Sem garantias de broker; recuperação e concorrência precisam ser comprovadas | Maior controle de entrega e falhas, com mais componentes e custo operacional |

Os caminhos são alternativas, não duas bases primárias sincronizadas. No caminho Azure, SharePoint seria experiência, catálogo ou projeção de resultados; não competiria com o banco de solicitações. No caminho Microsoft 365, o limite de escala, criticidade e recuperação seria um critério de saída para avaliar a alternativa com broker.

## 3. Tecnologias e responsabilidades

| Camada / tecnologia | Responsabilidade proposta | O que não deveria fazer |
| :-- | :-- | :-- |
| Power Apps | Formulários e processos quando a equipe puder mantê-los na plataforma | Ser considerado obsoleto apenas por ser low-code |
| SharePoint Online + SPFx/React/TypeScript | Experiência personalizada, componentes e navegação no contexto Microsoft 365 | Guardar segredos ou fazer autorização apenas no navegador |
| PnPjs | Adaptador de CRUD de listas dentro do contexto SPFx | Definir sozinho identidade, desenho de serviços ou garantia de entrega |
| Microsoft Entra ID | Identidade de usuário e de aplicação; autorização por escopo e recurso | Reutilizar um token entre APIs com audiências diferentes |
| API Python / Azure Functions | Validar pedido, autorizar serviço, persistir e devolver endereço de consulta | Bloquear a resposta HTTP até um job longo terminar |
| Azure SQL / outbox | Registrar solicitação e intenção de publicação atomicamente | Ser atualizado por cada consumidor com regras divergentes |
| Azure Service Bus | Desacoplar entrega, controlar consumo e separar mensagens problemáticas | Garantir que uma ação externa acontecerá exatamente uma vez |
| Worker Azure Functions | Encaminhar serviços permitidos, deduplicar operações e registrar execução | Aceitar URLs, código, destinatários ou comandos arbitrários do cliente |
| Power Automate | Orquestrar tarefas Microsoft 365 reutilizáveis por fluxos de solução | Duplicar a contagem de retries sem coordenação com o consumidor |
| Microsoft Graph | Acessar listas/arquivos especificamente autorizados | Fazer extração ilimitada ou contornar regras de acesso do tenant |
| Databricks / PySpark / Delta / Unity Catalog | Validar e transformar entradas sintéticas, gerar agregações e controlar acesso ao conjunto | Ser banco transacional da UI ou manter o lock da fila durante um job longo |
| VS Code + Databricks CLI | Desenvolver, revisar, validar e operar recursos de desenvolvimento | Provar que a arquitetura funciona apenas porque os comandos existem |
| GitHub + Copilot | Versionar código, interfaces, testes e instruções; apoiar alterações revisáveis | Aprovar sozinho alterações, usar material privado ou gerar métricas fictícias |
| Key Vault + Monitor / Application Insights | Proteger credenciais inevitáveis e acompanhar correlação, falhas e saúde | Registrar tokens, payload completo ou conteúdo sensível por padrão |

Compatibilidade de SPFx/Node/React/PnPjs deve ser resolvida a partir das versões suportadas pelo host. O React standalone deste repositório não é um pacote `.sppkg`; sua versão não deve ser copiada automaticamente para uma web part.

## 4. Interfaces de serviço e registro de dados

O catálogo proposto começaria com `capacity.summary.v1` e `notification.test.v1`. Cada serviço teria schema, proprietário, consumidores permitidos, tempo limite, classificação dos dados e política de efeitos. Os nomes são escolhas do estudo, não serviços já entregues pelo runtime local.

**Entrada proposta:** `POST /v1/requests`, token para a API, chave de idempotência, serviço, versão e referência de entrada sintética. Identidade de usuário/tenant e autorização seriam derivadas do token, nunca aceitas como verdade no JSON. A chave seria única por tenant, solicitante e serviço; conteúdo diferente com a mesma chave produziria conflito. A API limitaria campos, tamanho e destinos possíveis.

**Resposta proposta:** HTTP 202, `requestId`, estado inicial, `Location` e `Retry-After`. `GET /v1/requests/{id}` verificaria acesso ao pedido e devolveria versão, estado, timestamps e referência autorizada ao resultado. Um ID difícil de adivinhar não substituiria autorização. Edição/cancelamento só seriam aceitos antes de qualquer efeito, com controle de versão; exclusão de dado pessoal seria processo separado da exclusão lógica da UI.

**Envelope de mensagem:** `eventId`, `requestId`, `service`, `schemaVersion`, `correlationId`, `attemptBudget`, referência de entrada e data de criação. O broker receberia referências pequenas, sem tokens ou arquivos inteiros. A referência de entrada seria resolvida no servidor contra catálogo permitido, evitando download de URL arbitrária.

**Persistência proposta:**

- `requests`: chave de entrada, proprietário autorizado, serviço, estado, versão e prazo.
- `outbox`: evento a publicar, vínculo com solicitação, lease e confirmação de envio.
- `executions`: chave única de operação, estado, tentativa, lease, `runId` externo e evidência de conclusão.
- `results`: referência da saída, schema, versão de transformação, contagem de linhas e fingerprint do conjunto sintético.
- `audit_events`: alterações de estado, ator técnico e correlação; sem cópia integral do payload.

Um exemplo de interface e as invariantes estão em [cloud-interfaces.json](../specs/cloud-interfaces.json). São especificações futuras; a API local continua com os caminhos `/api/*` documentados no README.

## 5. Fluxo de solicitação e mensageria

1. SPFx obteria o acesso à API pelo cliente de autenticação suportado pelo host. Power Apps usaria uma conexão aprovada e schema equivalente.
2. A API autorizaria o solicitante e persistiria `request + outbox` em uma transação local do banco. Somente após commit responderia 202.
3. Um publicador com lease enviaria o evento ao Service Bus. Se falhasse antes de confirmar a outbox, poderia republicar o mesmo `eventId`; o consumidor teria de reconhecer a duplicata.
4. O worker receberia em Peek-Lock e registraria a chave de execução. Serviço desconhecido ou payload incompatível seria rejeitado/quarentenado; uma entrega repetida consultaria a execução existente.
5. Para cálculo curto e sem efeito externo, resultado e estado poderiam ser gravados juntos. Para job Databricks, o worker enviaria uma chave estável de idempotência ao endpoint de disparo e persistiria o `runId` antes de encerrar a entrega.
6. O ack significaria que a execução foi encaminhada com segurança, não que o cálculo acabou. Um reconciliador consultaria o job fora do lock da fila e atualizaria resultado/estado após a conclusão.
7. A conclusão geraria outro evento em outbox, destinado à notificação/projeção, sem reexecutar o processamento de dados.

O padrão de outbox é fundamentado em uma referência oficial implementada com Cosmos DB. A opção SQL deste estudo é uma adaptação de desenho que exigiria implementar e testar seu próprio publicador; não se afirma equivalência operacional com o exemplo publicado.

## 6. Reuso com Power Automate

No caminho Microsoft 365, um fluxo pai seria iniciado pela criação de item da lista sintética e encaminharia uma operação permitida a um fluxo filho da mesma solução. No caminho Azure, um fluxo pai poderia consumir uma subscrição/fila dedicada pelo conector Service Bus e então chamar o filho. Este conector é classificado como Premium na documentação consultada; licenciamento e disponibilidade precisam ser verificados no ambiente.

O filho de notificação receberia `requestId`, `operationKey`, `templateId` e `recipientGroupKey`. Template e grupo seriam resolvidos contra catálogo administrado, sem permitir destinatário livre. Referências de conexão e variáveis de ambiente ficariam na solução. Try/Catch/Finally e Configure run after organizariam os estados de falha; um canal de alerta operacional seria separado da ação que falhou para evitar recursão.

Antes de executar um efeito, o consumidor reservaria uma operação no ledger. Se a entrega externa pudesse ter ocorrido e a confirmação se perdesse, o estado seria **needs-review**, com reconciliação antes de qualquer replay. Ledger não torna transacional um envio externo sem suporte de idempotência do provedor. Os prazos de lock, renovação e conclusão do conector teriam de ser testados; jobs demorados não ficariam esperando dentro de uma entrega aberta.

## 7. Integração Graph + Databricks

Um job dedicado leria uma lista/arquivo criado para o laboratório por Graph, validando paginação, schema, tamanho e procedência artificial. Sua identidade teria somente as permissões necessárias ao recurso escolhido. Concessões Selected requerem tanto consentimento quanto atribuição explícita ao recurso; nenhum dos dois passos isoladamente basta.

A ingestão registraria `datasetId`, versão da fonte, instante da extração e fingerprint. **Bronze** preservaria somente a entrada sintética autorizada e seus metadados; **Silver** normalizaria tipos e rejeitaria duplicatas/estados inválidos; **Gold** agregaria por serviço/estado/período. As regras de unicidade e reconciliação seriam definidas por conjunto, não inferidas apenas de quantidade de linhas. Saídas inválidas ficariam em quarentena; o resultado anterior válido não seria substituído silenciosamente.

O job escreveria resultado no armazenamento governado do Databricks. A API retornaria uma referência permitida, sem expor paths ou credenciais. Uma eventual publicação de resumo no SharePoint seria outro adaptador, com chave de operação e permissões de escrita separadas da ingestão. Não haveria gravação simultânea em dois sistemas tratada como uma transação única.

O artigo de Stefan Koch demonstra uma combinação pública de Graph, SharePoint e Databricks, principalmente para arquivos. Ele não prova esta integração de listas nem o desenho completo. Suas etapas legadas de autenticação e permissões amplas não são adotadas; ver [análise das fontes](feasibility-and-evidence.md).

## 8. Identidade, rede e governança

Haveria identidades separadas para UI, API, publicador, execução, ingestão e publicação de resultado. O frontend não receberia client secret. A API validaria emissor, audiência, validade, escopo e acesso ao serviço/pedido. Identidades gerenciadas ou autenticação sem segredos seriam preferidas quando suportadas; credenciais inevitáveis teriam armazenamento seguro, rotação e dono. Não se pressupõe que todo conector aceite o mesmo mecanismo.

Ambientes de desenvolvimento, homologação e produção teriam recursos e permissões separados. Rede privada/egresso controlado seriam avaliados junto com a conectividade dos conectores SaaS, sem desenhar um endpoint privado inacessível ao fluxo. DLP, catálogo de serviços, retenção, revisão de acesso e classificação de dados seriam requisitos de implementação, não configurações existentes.

## 9. Operação e evolução

Métricas propostas: idade do pedido pendente, atraso da outbox, tentativas por serviço, mensagens em DLQ, execuções sem confirmação, duração de job e rejeições de qualidade. Cada métrica teria um dono e um limiar definido após ensaio de carga. `correlationId` conectaria API, mensagem, execução, fluxo e job sem transportar dados de negócio em log.

Decisões e plano de implantação estão em [implementation-roadmap.md](implementation-roadmap.md). A evidência pública sustenta a possibilidade dos componentes; somente uma implementação e seus testes poderiam sustentar desempenho, custo e prontidão de produção.
