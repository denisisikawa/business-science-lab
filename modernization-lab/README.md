# Modernization Lab

**Arquitetura de referência proposta · dados sintéticos · Power Apps / SPFx / React · Power Automate · Graph · Databricks · engenharia assistida por IA.**

Uma equipe fictícia precisa solicitar resumos de capacidade, acompanhar falhas e reaproveitar serviços. Este laboratório explora essa decisão com interfaces pequenas e comportamento verificável. Não representa uma implantação empresarial, produto Microsoft/PnP ou resultado de cliente. Código, regras e instruções foram escritos para esta demonstração a partir de conceitos públicos; nenhum sistema privado foi usado como fonte.

## Explorar a proposta completa

A arquitetura é apresentada como algo que **seria construído e validado**, sem alegar aplicação prévia. A demo local é evidência de uma parte dos comportamentos, não uma implantação da solução completa.

| Material | O que permite avaliar |
| :-- | :-- |
| [Blueprint da solução](docs/solution-blueprint.md) | Dois caminhos de implantação, stack, componentes, interfaces e fluxos |
| [Diagramas de arquitetura](docs/architecture.md) | Contexto, sequência, estados locais e estados futuros |
| [Viabilidade e fontes](docs/feasibility-and-evidence.md) | Capacidades documentadas, artigos históricos, ressalvas e lacunas de validação |
| [Plano de implementação](docs/implementation-roadmap.md) | Fases, decisões, segurança, custo, operação e ensaios de falha |
| [Exemplos de interfaces futuras](specs/cloud-interfaces.json) | Envelope e invariantes propostos; não são endpoints implementados pela demo |

## Executar em poucos minutos

Requisitos: Python 3.11+ e Node.js 22. Em um terminal na raiz deste repositório:

```sh
cd modernization-lab
npm ci --ignore-scripts --no-audit --no-fund
npm test
npm run build
python -m unittest discover -s tests -v
python lab.py
```

Abra **http://127.0.0.1:8765**. O SQLite `lab.sqlite` é criado localmente e ignorado pelo Git. Não use dados reais. O servidor é deliberadamente local, sem autenticação, e não deve ser exposto em rede. Para uma base nova, pare o servidor e escolha outro arquivo: `python lab.py --db second-demo.sqlite`.

Roteiro: crie um resumo, edite seu título, processe uma etapa e inspecione o resultado. Crie outro pedido e exclua antes de processar. Experimente `retry-demo`: a primeira etapa falha; depois de dois segundos, a segunda conclui. `fail-demo` chega a `dead` após três tentativas, respeitando os intervalos de dois e quatro segundos. A tela não executa worker automaticamente; isso torna as transições observáveis.

## O que está implementado e o que é referência

| Entrega | Estado e evidência |
| :-- | :-- |
| React CRUD + API Python + SQLite | Executável localmente; build reproduzível e testes HTTP/domínio |
| Idempotência, concorrência, versão, retry, dead e auditoria | Implementados para cálculo local transacional; testes positivos e negativos |
| Exportação analítica JSON | Implementada; somente kind, status, attempts e synthetic |
| Adaptador Graph somente leitura | Código com transporte injetado; paginação/429/403 testados com simulações; sem autenticação ou chamada real |
| Notebook Databricks | Referência PySpark com contrato explícito; execução em workspace não validada |
| SPFx/PnP e Power Automate | Guias de integração e decisões; não são pacote `.sppkg` nem solução Power Platform importável |
| Copilot | Instruções públicas específicas deste laboratório; nenhuma medição de produtividade atribuída à IA |

## Decisão e consequência

Power Apps pode ser a escolha adequada quando a equipe precisa manter formulários, regras e conectores em uma plataforma governada. SPFx/React pode fazer sentido para uma experiência SharePoint mais personalizada e um ciclo de engenharia com testes e empacotamento. Não existe obrigação de migrar: avaliar custo de manutenção, acessibilidade, licenciamento, competências e suporte ao longo do tempo. A UI deste laboratório é React independente para permitir avaliação sem tenant; portá-la para SPFx é uma etapa adicional.

Separar a solicitação do processamento cria um novo compromisso: aceitar não significa concluir. Por isso, o contrato expõe estado, tentativas e um endereço consultável. A evidência observável é a execução e os testes; não há alegação de redução de custo, prazo ou incidentes.

## Contrato da API local

| Método e caminho | Entrada | Resultado |
| :-- | :-- | :-- |
| POST `/api/requests` | JSON `{title, kind}`; cabeçalho `Idempotency-Key` | 202 + Location + Retry-After; replay com mesma chave/conteúdo retorna 200; conteúdo diferente retorna 409 |
| GET `/api/requests` | — | Lista sem excluídos |
| GET `/api/requests/{id}` | — | Estado; 404 se inexistente |
| PATCH `/api/requests/{id}` | `{version, payload: {title, kind}}` | Edição só antes da primeira tentativa; 409 para versão desatualizada |
| DELETE `/api/requests/{id}` | `{version}` | Exclusão lógica só antes de processar; chave e trilha preservadas |
| POST `/api/worker` | `{}` | Uma etapa elegível; não é endpoint de produção |
| GET `/api/export` | — | JSON sintético sem títulos e IDs |

Serviços permitidos: `summary`, `retry-demo`, `fail-demo`. Títulos têm 1–100 caracteres; requisições têm até 4 KB. JSON inválido retorna 400; tipo de conteúdo inadequado, 415. Solicitações novas sempre começam pendentes. O resultado fictício usa `units: 42`, sem unidade financeira ou KPI real.

## Navegação

- [Arquitetura e diagramas](docs/architecture.md)
- [Integrações SPFx, Power Automate, Graph e Databricks](docs/integrations.md)
- [Governança, ameaças e limitações](docs/governance.md)
- [Referências públicas verificadas](docs/references.md)
- [Quatro publicações para LinkedIn](content/linkedin-series.md)
- [Verificação e escopo dos testes](docs/validation.md)

Próxima iteração: escolher um único ambiente de desenvolvimento autorizado, implementar e testar seu adaptador antes de avaliar qualquer uso real. Para uma conversa técnica, o ponto de partida é discutir qual requisito justifica cada integração.
