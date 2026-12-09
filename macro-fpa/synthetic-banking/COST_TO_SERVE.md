# Cost-to-Serve

**Quanto custa servir produtos, canais e atividades — e por quê?**

Demonstração autoral independente com dados fictícios. Antes apresentado como
Banking Cost Intelligence, o projeto passa a se organizar em torno de
**Cost-to-Serve**, preservando o motor financeiro e os endereços publicados. A proposta é multissetorial; a demonstração executável atual continua usando dados bancários fictícios.

## A decisão de negócio

Uma equipe financeira fictícia percebe aumento de despesa. Reduzir tudo pelo
mesmo percentual esconderia diferenças entre produtos que consomem mais recursos,
contratos que mudaram de tarifa e capacidade que ficou ociosa.

O objetivo é tornar essas diferenças investigáveis: conectar despesa, consumo,
atividade e destino para discutir desenho de serviço, capacidade e orçamento.
Os usuários são FP&A, gestores de TI, operações e responsáveis pelos produtos.
Os efeitos calculados orientam investigação; não comprovam causas operacionais
nem demonstram economia realizada.

## Nova camada: DRE what-if

A [DRE interativa](https://denisisikawa.github.io/business-science-lab/cost-to-serve-dre/) acrescenta cenários por produto/canal, abertura por área e clientes fictícios. Receitas e pesos são premissas ilustrativas, não dados observados. [Consulte regras, testes e limites](DRE_WHAT_IF.md). Há uma aba educativa exclusiva para ABC, TBM e o glossário.

## O que o laboratório entrega hoje

| Componente | Implementação e decisão apoiada |
|---|---|
| Apropriação direta | Destina despesas identificáveis ao produto correspondente |
| Recursos compartilhados | Distribui custo por consumo de computação, licenças, links ou área ocupada |
| TDABC de contestação | Usa capacidade prática e tempo ativo; evidencia custo atribuído e capacidade ociosa |
| Visão corporativa | Mantém despesas corporativas separadas na visão gerencial |
| Cost Impact Explorer | Compara orçamento/realizado e períodos; permite drill-down e simulação de premissas |
| Rastreabilidade | Liga valores alocados a custos, contratos, direcionadores e capacidade de origem |
| Conciliação | Verifica os totais por lançamento em centavos inteiros de BRL |

O escopo não é exclusivamente TI: inclui tecnologia, pessoal operacional,
telecom, aluguel e facilities conforme as regras da massa fictícia. As dimensões
são produto, área dona, categoria, natureza, direcionador, canal e evento, quando
atribuíveis. Um custo compartilhado sem medição específica não recebe canal ou
cliente inventado.

## Arquitetura de custo de servir

```mermaid
flowchart LR
    F(["👤 FP&A e gestores de produtos"]) --> Q[Definir decisão, escopo e premissas]
    T(["👤 TI e operações"]) --> S[Custos, contratos, consumo e capacidade sintéticos]
    Q --> R[Regras explícitas de apropriação]
    S --> R
    R --> D[Apropriação direta]
    R --> A[Consumo compartilhado]
    R --> B[TDABC de atividades]
    D --> P[Custo atribuído a produtos e atividades]
    A --> P
    B --> P
    R --> C[Corporativo e capacidade não atribuída separados]
    P --> V[Conciliação e evidências em centavos]
    C --> V
    V --> X[Explorer: variação, origem e cenários]
    X --> F
    P -. "Planejado: consumo identificado por cliente" .-> N[Cost-to-Serve por cliente]
    N -. "Planejado: receitas e políticas conciliadas" .-> M[Contribuição e rentabilidade por cliente]
```

As interfaces atuais são a demonstração no navegador e o código/dados no GitHub.
O diagrama representa o laboratório; não uma arquitetura implantada em empregador.

## Como interpretar os números

- **Custo atribuído ao produto:** parcelas diretas e compartilhadas segundo regras
  declaradas. Não equivale automaticamente ao custo completo de cada cliente.
- **Custo por unidade:** exige um denominador homogêneo no mesmo período e escopo.
  Não some autorizações, pagamentos e contestações como se fossem o mesmo serviço.
  Uma média de produto não constitui custo individual de cliente.
- **Capacidade ociosa:** deve permanecer identificada, em vez de ser distribuída
  automaticamente para aparentar maior custo do atendimento consumido.
- **Despesas corporativas:** precisam ser identificadas separadamente; uma visão
  fully loaded exigiria regra adicional explícita.
- **Variação de custo:** pode refletir volume, mix, tarifa, tempo ou capacidade;
  aumento de custo não comprova ineficiência.

O motor histórico não calcula receita ou margem. A DRE adicional calcula resultado gerencial com receitas fictícias; não valida rentabilidade real. Não inclui custo de funding, risco de crédito, perdas de fraude ou tributos. Não há cobrança interna implementada.

## Aplicação em diferentes setores

O nome descreve a decisão financeira, sem restringir a proposta a bancos. Os
exemplos abaixo orientam possíveis adaptações; não são novas demonstrações
implementadas ou motores setoriais já validados.

| Setor ilustrativo | Objeto de custo | Consumo a medir antes de adaptar |
|---|---|---|
| Serviços financeiros — demo atual | Produto e atividade; cliente como evolução | Processamento, atendimento e tempo operacional |
| Varejo e distribuição — planejado | Pedido, cliente ou canal | Separação, entrega, devolução e atendimento |
| Software e serviços — planejado | Conta, contrato ou serviço | Computação, suporte, implantação e licenças |
| Indústria — planejado | Cliente, pedido ou família de produtos | Preparação, processamento, logística e pós-venda |

Adaptar exige novos contratos de dados, direcionadores, capacidade e critérios de
conciliação próprios. Não basta trocar os nomes dos produtos da massa bancária.
Os caminhos `synthetic-banking` e `banking-cost-sandbox` permanecem estáveis para
preservar links; identificam a amostra histórica, não o alcance da proposta.

## Próxima etapa: chegar ao cliente com evidência

| Entrega planejada | Critério de aceitação antes de anunciar a funcionalidade |
|---|---|
| Clientes e consumo | Identificadores fictícios estáveis; grão cliente × atividade × período; referências válidas |
| Atribuição individual | Consumo identificado por cliente; regras versionadas; resíduos e não atribuíveis explícitos |
| Validação financeira | Soma por cliente reconcilia com o custo atribuível do produto; sem dupla contagem |
| Histórico | Vigência de critérios e cadastros; reprocessamento determinístico e auditável |
| Rentabilidade | Receitas conciliadas no mesmo grão/período e política explícita de custos incluídos |

Até esses critérios serem implementados e testados, o nome descreve a direção e
as entregas por produto/atividade. A camada de cenário mostra custos atribuídos a clientes fictícios por pesos; não reivindica custo observado ou rentabilidade real por cliente.

## Executar e revisar

- [Abrir o sandbox](https://denisisikawa.github.io/business-science-lab/banking-cost-sandbox/)
- [Dados sintéticos e relações](README.md)
- [Motor, metodologia do explorer e testes](COST_IMPACT_EXPLORER.md)
- [Metodologia de custeio e TDABC](../BANKING_COSTING.md)

```bash
node macro-fpa/synthetic-banking/test-cost-impact.cjs
```

O reposicionamento altera a apresentação e a história do caso; preserva os
cálculos, as fontes sintéticas e os caminhos existentes. Nenhuma nova métrica de
resultado empresarial é atribuída a essa mudança.
