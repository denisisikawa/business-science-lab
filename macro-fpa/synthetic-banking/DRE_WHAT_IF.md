# DRE gerencial e What-if · Cost-to-Serve

## O que está implementado

[Abra a DRE](https://denisisikawa.github.io/business-science-lab/cost-to-serve-dre/).
Três abas: **DRE e simulações**, **Entenda o método** e **Arquitetura e cubo**. Produto → canal → DRE,
com abertura por área interna e por cliente fictício. Valores base/cenário/delta,
edição de premissas na tabela, retirada de produto/canal, restauração e exportação
CSV. As abas preservam o cenário em memória; recarregar restaura a base.

A aba educativa explica ABC, TBM, TDABC, taxas, tarifas, direcionadores, volume,
mix, capacidade, custos evitáveis e showback/chargeback. Um minilaboratório
independente permite alterar o mix de casos e observar consumo/sobrecarga.
Fontes primárias estão na própria aba. Não é uma implementação completa de TBM.

## De onde saem os números

| Camada | Origem / regra |
|---|---|
| Custos mensais | Resultado do motor de apropriação existente sobre os CSVs sintéticos |
| Área interna | Área dona da despesa original; não é uma nova classificação inferida |
| Canal identificado | Mantido quando o motor possui canal explícito |
| Custo sem canal medido | Dividido igualmente entre os canais do produto, como hipótese didática |
| Clientes | Três identificadores exclusivos por produto/canal; 21 no exemplo; não são cadastro de pessoas |
| Receita base | R$ 15 mil × peso 1, 2 ou 3 por cliente; valores arbitrários para explorar decisões |
| Custo por cliente | Rateio por pesos fictícios 1, 2 e 3; não representa medição individual |
| Corporativo, ociosidade e pendências | Mantidos fora do custo atribuído aos clientes, na visão central |

Não há dados observados de clientes ou receita. A nova camada não transforma
pesos ilustrativos em evidência de consumo nem produz rentabilidade real validada.
O motor original e seu rastreio de origem permanecem acessíveis no sandbox anterior.

## Regras dos cenários

### Retirar produto ou canal

- Receita e clientes ativos desse recorte tornam-se zero.
- Parcela variável torna-se zero na hipótese mensal simplificada.
- Parcela fixa permanece, salvo o percentual de custo fixo evitável declarado no
  produto (0% por padrão). O saldo aparece como custo remanescente.
- A divisão fixa/variável parte das parcelas do custo de origem, repartidas para
  cada linha alocada. Isso não comprova cancelamento ou redução contratual.
- Despesas centrais permanecem. Nenhum custo é redistribuído automaticamente para
  outros produtos. Custo por cliente com denominador zero aparece como traço.

Sem multa, migração, efeitos tributários, prazo de desligamento, canibalização,
transferência de clientes ou reaproveitamento de capacidade implementados.

### Investir em marketing

O campo é gasto incremental no canal, em BRL; a base de marketing é zero por
construção. Com fator de realização 0%, o investimento reduz o resultado sem
adicionar clientes. As premissas de aquisição são editáveis:

`novos clientes = floor(marketing incremental / CAC de referência × resposta% / 100)`

CAC é positivo; resposta varia de 0 a 100%. Aqui ela é um fator de realização da
hipótese, não uma taxa de conversão observada. Novos clientes formam uma coorte
separada; receita por novo cliente é a média das receitas de cenário dos três
clientes do canal. A parcela variável cresce pela razão entre clientes ativos
novos/existentes; o custo fixo permanece constante nessa faixa hipotética.

Essa relação não é modelo estatístico, receita prevista ou promessa de ROI.
Aquisição e receita são consideradas no mesmo mês; não há atraso, churn, retenção,
LTV, saturação, limite comercial ou degraus adicionais de capacidade. O motor
rejeita aquisição acima de 10 mil clientes por canal, sem cortar silenciosamente.

### Editar clientes

Receita de cenário e peso são editáveis. Peso deve ser inteiro positivo; ele
redistribui o custo do canal sem mudar sua soma. Custo da coorte nova considera
peso médio dos clientes existentes × quantidade adquirida. A base permanece
imutável. Custos remanescentes não são empurrados para clientes desativados.

### Resultado e arredondamento

`resultado consolidado = receita - servir - marketing - remanescentes - centrais`

Custo por cliente considera apenas servir/clientes ativos. O resultado não é
lucro contábil nem inclui funding, tributos, risco ou todas as despesas empresariais.
Somas são em centavos inteiros, com rateio por maiores restos e desempate estável;
as médias unitárias são apresentadas com duas casas e podem não somar exatamente
quando multiplicadas após o arredondamento visual. Resultados monetários e
parâmetros têm limites; entradas inválidas não substituem o último cenário válido.

## Validação e reprodução

```bash
node macro-fpa/synthetic-banking/test-cost-impact.cjs
node macro-fpa/synthetic-banking/test-dre.cjs
node --check docs/cost-to-serve-dre/app.js
python scripts/check_portfolio_site.py
```

- 576 comparações/simulações do motor anterior aprovadas localmente.
- 24 combinações mensais/cenários verificadas no novo motor: base, retirada,
  fixos evitáveis, marketing sem resposta/com aquisição, clientes e conciliação.
- Casos inválidos e distribuição de centavos verificados; base não é modificada.
- Navegador local: edições, marketing/aquisição, receita individual, CAC inválido,
  reset, retirada, download CSV, abas/teclado, preservação do cenário e exemplo de
  sobrecarga verificados. Layouts desktop e 390px inspecionados.
- CI executa os testes de cálculo e sintaxe; não executa o teste de navegador.

Amostra independente. Sem credenciais, backend persistente ou dados de empregador.


## Cubo explorável e arquitetura

A terceira aba permite trocar linhas/colunas entre produto, canal, área e cliente,
escolher métricas e filtrar produto/canal. Cada célula mostra base, cenário e delta.
O período é o selecionado na primeira aba. Exporta fatos longos em CSV, em centavos.

A projeção tem o grão cenário × período × produto × canal × área × cliente × tipo
financeiro. Custos, receitas, marketing, remanescentes e centrais têm classificações
separadas. Receita não é replicada em cada área: corte receita × área é bloqueado.
Custos centrais/remanescentes não são atribuídos a clientes inexistentes.

Uma matriz de rateio determinística preserva simultaneamente os totais por área e
os custos já atribuídos a cada cliente. A distribuição dentro da matriz continua
uma construção sintética, não evidência de consumo individual por área. Não se
somam contagens de clientes por linhas de custo; o cubo não oferece essa medida.

Testes com base, retirada e aquisição conferem totais do cubo por produto, área e
cliente em todos os 24 períodos/cenários, além de conferir custo individual.
Navegador: troca de eixos, filtro, atualização após retirada, bloqueio receita/área,
exportação e layout móvel verificados localmente. Não é cubo OLAP servidor.

A [arquitetura técnica](COST_TO_SERVE_ARCHITECTURE.md) distingue o protótipo da
esteira proposta. Ingestão real, Delta, warehouse, Power BI, cache persistente,
reprocessamento incremental e desempenho em escala não foram implementados ou
medidos neste laboratório.
