# Plano de implementação e validação

Todas as fases abaixo são **trabalho futuro proposto**. Os testes locais já existentes cobrem somente a demonstração descrita no README. Não há prazo, orçamento ou resultado empresarial prometido.

## Sequência com critérios de saída

| Fase | Construção proposta | Evidência necessária para avançar |
| :-- | :-- | :-- |
| 0 — Delimitar | Selecionar caminho Microsoft 365 ou Azure; criar catálogo sintético, donos e requisitos | Decisão registrada, permissões/licenças/custos avaliados e ambiente autorizado |
| 1 — Experiência | Formulário Power Apps ou web part SPFx/React; mesmas regras de entrada e estados | CRUD com acesso negado, conflito, campo inválido, teclado e layout mobile testados |
| 2 — Serviço | API e autorização no caminho Azure; lista e fluxo pai no caminho M365 | Pedido aceito é persistido, replay é detectado, outro usuário não lê o pedido |
| 3 — Execução | Outbox + Service Bus + worker, ou fluxo com reconciliação no caminho leve | Falha entre persistir/publicar não perde pedido; duplicata não dispara efeito indevido |
| 4 — Dados | Adaptador Graph e job Databricks com entrada/saída versionadas | Paginação completa, 403/429, schema inválido e preservação do resultado anterior testados |
| 5 — Automação | Filho de notificação de teste, catálogo e ledger de operação | Timeout ambíguo vai para investigação; replay aprovado é auditado |
| 6 — Operação | Monitoramento, runbooks, ensaio de carga, backup/restore e revisão de segurança | Limites medidos e aprovados; recuperação demonstrada; nenhum ganho declarado sem dados |

Não começar com todos os componentes simultaneamente. Uma única fatia vertical — pedir resumo → processar entrada artificial → devolver estado/resultado — permitiria validar as fronteiras antes de adicionar notificações e publicação de relatórios.

## Decisões arquiteturais propostas

| Decisão | Critério | Consequência / alternativa |
| :-- | :-- | :-- |
| Power Apps ou SPFx | Competências, personalização, manutenção, acessibilidade e governança | A migração é opção condicionada; coexistência pode fazer sentido |
| SharePoint ou banco+broker | Criticidade, volume, recuperação e custo operacional | Lista não é equivalente ao Service Bus; medir o limite do caminho leve |
| Fonte única de estado | Evitar atualizações concorrentes de bancos diferentes | SharePoint como fonte no caminho leve; Azure SQL como fonte no caminho com broker |
| Execução longa desacoplada | Job pode exceder HTTP e lock de mensagem | Persistir runId e reconciliar; não manter a entrega aberta até conclusão |
| Dados por referência | Tamanho, controle de acesso e minimização | Mensagem pequena; adaptador resolve somente datasets permitidos |
| Reuso por catálogo | Separar template, destinatário e execução | Custo de versionar schemas, aprovar novos serviços e gerir compatibilidade |
| Sem execução autônoma de IA | Mudanças precisam de critério e evidência | Copilot apoia PRs; humano aprova código, configuração e publicação |

## Ensaios de falha que realmente diferenciam o desenho

| Ensaio | Comportamento esperado | Evidência a guardar |
| :-- | :-- | :-- |
| API encerra antes do commit | Sem 202; nenhuma solicitação parcial | Estado do banco e resposta observada |
| API encerra após commit, antes de responder | Retry da mesma chave retorna o pedido persistido | Uma chave lógica, um registro de serviço |
| Publicador envia e cai antes da confirmação | Mesmo evento pode ser reenviado, consumidor deduplica | eventId e execução correlacionados |
| Worker perde lock após disparar job | Nova entrega recupera execução pelo token/runId, sem criação cega | IDs externos e estado persistido |
| Notificação pode ter sido enviada, resposta se perde | needs-review; investigação antes de repetir | Operação, evidência do provedor e decisão do operador |
| Graph nega acesso / limita chamadas | 403 exige correção; 429 agenda conforme Retry-After | Erro classificado, sem token ou corpo sensível no log |
| Entrada de dados viola schema | Quarentena; saída válida anterior não é substituída | Dataset, regra, contagem e versão rejeitadas |
| Job termina e callback se perde | Reconciliador recupera estado pela execução | Linha do tempo sem novo job duplicado |
| Consumidor recebe versão desconhecida | Rejeição controlada/DLQ, sem interpretar campos por suposição | Versão e motivo recuperável |

## Segurança, ambientes e entrega

Identidades separadas e menor privilégio por recurso; catálogo sem URLs/código/destinatários livres; validação de token e autorização por pedido; limites de corpo e frequência; dados artificiais desde a origem. Aplicar DLP e revisar cada conector, seu licenciamento e sua compatibilidade com a rede. Validar acesso negado e revogação, não apenas o caso de sucesso.

Código e definições de interface ficariam no GitHub. Pull requests executariam testes unitários, de schema e de segurança apropriados. A homologação acrescentaria integrações e ensaios de falha. A entrega em nuvem deveria usar identidade federada/sem segredos quando suportada, revisão de permissões e configuração por ambiente. Não existe pipeline de deploy cloud neste repositório; ele teria de ser construído na fase escolhida.

No VS Code, a extensão Databricks e a CLI seriam usadas com perfil de desenvolvimento. Custom instructions descreveriam interfaces, fronteiras e comandos de validação. Cada tarefa assistida por IA pediria hipótese, alteração proposta, casos negativos e limitações; instruções não substituiriam autorização nem testes. Nenhum prompt ou configuração privado seria usado.

## Operação, custo e responsabilidades

Antes de dimensionar, levantar pedidos por período, tamanho de entrada/saída, tempo de job, concorrência, retenção e quantidade de notificações. Estimar banco, broker, compute, Databricks, armazenamento, observabilidade e licenças Power Platform com preços/condições do ambiente. Não há orçamento calculado nem afirmação de que substituir Power Apps reduz custo.

| Responsável proposto | Decisão / operação |
| :-- | :-- |
| Aplicação | Interface, schema, experiência, autorização por serviço e compatibilidade |
| Automação | Solução Power Platform, conexões, DLP, efeitos e templates |
| Dados | Procedência artificial, transformação, qualidade, acesso e retenção |
| Plataforma / segurança | Identidade, rede, secrets inevitáveis, recursos, monitoramento e recuperação |
| Mantenedor/revisor | Aprovação dos PRs, evidências e texto público |

Runbook mínimo: identificar pedido por correlação; classificar falha; consultar execução externa; distinguir rejeição, transiente e efeito ambíguo; corrigir causa; aprovar replay com nova evidência; auditar resultado. DLQ não seria limpa automaticamente. Backup e restore teriam de provar que chaves/ledger não são perdidos a ponto de permitir efeitos duplicados.

Latência de aceitação, prazo de conclusão, disponibilidade, recuperação e retenção são objetivos a negociar e medir. O estudo não anuncia SLO/SLA atingido. A decisão de produção dependeria dessas evidências e de revisão de arquitetura, segurança e operação.
