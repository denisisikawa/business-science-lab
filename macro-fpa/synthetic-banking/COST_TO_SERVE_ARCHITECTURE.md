# Cost-to-Serve · Arquitetura dos motores e do cubo

## Implementado versus proposto

| Componente | Estado |
|---|---|
| Custos sintéticos e motor de apropriação | Implementado no navegador; conciliação por lançamento |
| DRE e cenário mensal | Implementado; premissas editáveis em memória |
| Projeção analítica e pivot | Implementados no navegador; comparações base/cenário |
| Captura de eventos reais e cadastros com vigência | Propostos; não conectados |
| Esteira medalhão, Delta, warehouse e Power BI | Arquitetura proposta; sem execução em plataforma |
| Cache, incremental e metas de latência/volume | Estratégias propostas; sem benchmark de escala |

## Fluxo e interfaces

```mermaid
flowchart LR
    O[Sistemas, logs, contratos e medição] --> I[Motor de captura / proposto]
    I --> B[Bronze: evidência, lote e origem]
    B --> S[Silver: contratos, deduplicação e unidades]
    S --> V[Volumetria e capacidade por atividade]
    S --> C[Custos e receitas em fatos distintos]
    V --> A[Motor de alocação: direto / ABC / TDABC]
    C --> A
    A --> F[Fatos de custo e saldos não atribuíveis]
    U(["👤 Analista de FP&A / negócio"]) --> P[Interface: premissas e cenário]
    P --> M[Motor de cenários]
    F --> M
    M --> Q[Conciliação, versão da base e da regra]
    Q --> G[Gold: fatos e dimensões governados]
    G --> L[Camada semântica / cubo]
    L --> D[DRE / Power BI / exploração]
    D --> U
    E(["👤 Engenharia / especialista de dados"]) --> I
    E --> A
    R(["👤 Especialista financeiro / revisão independente"]) --> Q
```

O diagrama é a arquitetura alvo. A implementação atual inicia nos CSVs sintéticos
versionados e termina em JavaScript local; não comprova as etapas de plataforma.
Uma possibilidade futura é PySpark/SQL nativo em Databricks, Delta, SQL Warehouse
e Power BI. Não mistura este caso com o dbt Finance Lab ou RevenueGuard.

## Contratos que cada motor precisaria garantir

**Captura:** ID de evento e origem, período de competência e recepção, unidade,
quantidade tipada, chave de cliente/produto/canal, lote e versão. Deduplicar por
identidade definida, sem descartar operações legítimas. Moedas e unidades distintas
não devem ser somadas automaticamente. Captura e controle temporal são propostos.

**Alocação:** cada despesa entra uma vez no grupo apropriado; separar direto,
compartilhado e corporativo. Exigir direcionador válido, capacidade prática e
reconciliação. Preservar o não atribuível; não inventar canal/cliente medido. No
protótipo, custos sem canal e pesos por cliente são hipóteses explicitadas.

**Cenário:** referenciar base imutável, regra e período; validar premissas; separar
custo evitável de saldo remanescente; manter hipóteses de aquisição e receita
identificáveis. A futura execução persistente deve registrar responsável, data,
versão, parâmetros e dependências. A interface local não implementa essa auditoria.

**Cenários em arquivo (implementado):** premissas e travas podem ser baixadas e
reabertas em JSON. O arquivo referencia período, versão do contrato/motor e hash
SHA-256 da base de cálculo. A abertura valida o contrato e recalcula DRE/cubo;
não aceita resultados financeiros prontos. É portabilidade local com verificação
de compatibilidade, sem persistência compartilhada ou aprovação em servidor.
[Formato, testes e uso](DRE_WHAT_IF.md#salvar-e-reabrir-cenários--15122026).

## Modelo analítico: não multiplicar receita ao abrir uma área

- Dimensões alvo: período, produto, canal, área, cliente/coorte, atividade,
  unidade, versão da regra e cenário.
- Custos atribuídos: fatos no grão da alocação, com origem e destino rastreáveis.
- Receita: fato separado no grão em que é conhecida; não duplicar por área ao
  juntar despesas. No protótipo, receita sintética por cliente não tem área.
- Clientes: população com identidade e período; contagem distinta não é soma de
  linhas de custo. Coortes precisam de quantidade explícita.
- Medidas: somas de valores conciliáveis; taxas/médias calculadas após agregar o
  numerador e denominador compatíveis. Nunca somar custo médio de clientes.

O cubo do navegador é uma projeção longa, não cópia da arquitetura dimensional
completa. Ele inclui tipos financeiros separados e preserva margens de área e
cliente. O CSV exportado é a projeção do período/cenário em memória; não inclui
trilha de aprovação, todo o histórico ou todos os parâmetros de reprodução.

## Performance: hipóteses de engenharia a medir

1. Particionar por tempo e versões de cenário de acordo com os padrões de acesso.
2. Persistir parâmetros/deltas; evitar duplicar todo o histórico por edição.
3. Recalcular apenas os grupos afetados com dependências e invalidação corretas.
4. Criar agregações para consultas frequentes e usar cache com base/regra/parâmetros.
5. Definir SLO de latência, cardinalidade, memória e custo; medir com carga
   representativa e conferir conciliação antes/depois de otimizar.

Não há promessa de capacidade, tempo de resposta ou economia. A amostra local
pequena é recalculada após cada edição. Expandir todas as dimensões de uma vez
pode aumentar cardinalidade; pré-calcular todas as combinações não é a estratégia.

## Próximos critérios de aceitação

Captura reproduzível com eventos sintéticos em grão definido; validação de
cadastros e vigência; cenários persistentes/versionados; recomputação idempotente;
conciliação entre fato e agregado; benchmark com dados autorizados. Só depois,
conexão real com plataforma/BI em ambiente autorizado.
