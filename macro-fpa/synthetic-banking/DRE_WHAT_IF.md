# DRE gerencial e What-if · Cost-to-Serve

## O que está implementado

[Abra a DRE](https://denisisikawa.github.io/business-science-lab/cost-to-serve-dre/).
Três abas: **DRE e simulações**, **Entenda o método** e **Arquitetura e cubo**. Produto → canal → DRE,
com abertura por área interna e por cliente fictício. Valores base/cenário/delta,
edição de premissas na tabela, retirada de produto/canal, restauração e exportação
CSV. As abas preservam o cenário em memória; recarregar restaura a base.
Use **Salvar cenário** para guardar premissas e travas em JSON e **Abrir cenário**
para retomá-las depois de recarregar. O arquivo é conferido contra a base de
cálculo selecionada e seus resultados são recalculados.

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

### Excluir produto do cenário

Remover um produto elimina do cenário **todas as receitas e todos os custos
atribuídos a ele**: serviço, marketing e remanescentes tornam-se zero. Clientes
ativos e custos individuais também zeram. As travas desse produto e seu orçamento
manual são liberados ao aplicar a exclusão; Desfazer restaura o cenário anterior.
Nenhum custo é redistribuído para os outros produtos. Despesas centrais sem
atribuição a produto permanecem, identificadas separadamente.

Essa é uma exclusão de recorte para comparar cenários, conforme a regra solicitada;
não comprova redução da despesa real, cancelamento contratual ou viabilidade de
encerramento. A base de comparação permanece imutável e aparece como controle.

### Retirar somente um canal

No recorte de um canal, receita/clientes e custos variáveis tornam-se zero;
fixos permanecem salvo o percentual evitável informado no produto. O saldo fica
como remanescente. A divisão fixa/variável vem da despesa original; não demonstra
cancelamento contratual. Travas de clientes precisam ser liberadas se conflitarem
com esse encerramento parcial. Não são modelados multa, prazo de desligamento,
migração, canibalização ou realocação de capacidade.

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
node macro-fpa/synthetic-banking/test-scenario-files.cjs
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


## Grade editável com travas de rateio

- Edite o **custo cenário do cliente**: o valor digitado se torna alvo fixo e ganha
  o marcador **Ⅱ**. Botão direito ou botão circular também congela o valor atual.
- No menu, **Retomar cálculo automático** libera a célula. O botão de pausa também
  funciona por clique/toque; Shift+F10 abre o menu pelo teclado, Escape o fecha.
- O saldo do custo de servir do canal é rateado apenas entre clientes livres,
  proporcionalmente aos pesos. Congelado significa valor em centavos, não peso.
- O **total de custo do canal** também é editável. Isso cria um orçamento manual
  de cenário; ele é repartido pelas áreas nas proporções do cálculo anterior e
  depois pelos clientes, preservando as travas. Seu símbolo Ⅱ indica override.
  Retomar esse total remove o override e volta ao cálculo pelas premissas.
- Esse orçamento não altera a despesa da base nem comprova economia. Enquanto
  fixado, ele prevalece sobre a escala automática de custo de servir por aquisição.
- Se os congelados excederem o pool, ou todos estiverem congelados com saldo
  diferente, a edição é rejeitada. O último cenário válido permanece. No encerramento somente de canal, travas conflitantes também são rejeitadas. A exclusão completa de produto libera suas travas e zera o recorte.
- A coorte de aquisição continua livre; seu custo total é calculado pelo motor.
  Não há trava de subtotal de produto nem edição dos valores da base.

A atualização ocorre no evento de digitação, sem botão Aplicar ou temporizador de debounce. Os números aparecem como texto de tabela quando a célula não está ativa; ao focar, entram em edição. Tab percorre campos; Enter e setas verticais seguem para campos da mesma natureza. F2 seleciona o valor para editar; Escape desfaz a sessão de edição ativa.
Desfazer/Refazer guarda até 50 estados em memória; Ctrl+Z/Ctrl+Y (ou Ctrl+Shift+Z)
funciona na grade. Liberar rateio remove as travas de cliente, mantendo as demais
premissas. Restaurar base é reversível pelo histórico; trocar período limpa o
histórico para evitar reaplicar edições ao período errado.

A implementação de restrições conserva centavos e atualiza DRE e cubo. Testes
cobrem zero congelado, sobra de um centavo, todos congelados, conflitos, alteração
de peso/orçamento e preservação de custo por cliente/área no cubo. Interações de
menu, toque por botão, teclado e histórico foram verificadas localmente no browser.


### Interação de planilha

O componente mantém editores nativos acessíveis, visualmente integrados à tabela,
sem caixas/bordas de formulário em repouso. Valores monetários usam formatação
BRL no modo de leitura. A sessão de digitação em uma célula vira uma única etapa
de Desfazer, em vez de uma etapa por tecla.

É possível colar um intervalo TSV do Excel a partir de uma célula editável:
colunas percorrem os campos editáveis da linha e linhas percorrem os clientes.
Toda a colagem é validada e aplicada como uma transação única. Intervalos que
excedem a tabela, números inválidos e rateios impossíveis são rejeitados sem
aplicar parcialmente. Não há parser de fórmulas de planilha ou preenchimento por
arraste. Os exemplos de interação foram comparados com a documentação oficial de
[edição de células AG Grid](https://www.ag-grid.com/javascript-data-grid/cell-editing-start-stop/)
e [células protegidas Handsontable](https://handsontable.com/docs/javascript-data-grid/read-only-cells/).
Essas referências não significam que o projeto incorpora essas bibliotecas.


### Contrato monetário compartilhado — 09/12/2026

Digitação e colagem (célula única ou intervalo) agora usam o mesmo parser.
`R$ 1.234,56`, `1234,56` e `1234.56` representam exatamente 123456 centavos.
Agrupamento brasileiro exige grupos de três dígitos e vírgula decimal;
`1.2.3,45` é rejeitado, sem remover pontos para fabricar um valor válido.
`1.005` é rejeitado por ambiguidade/fração de centavo; para mil e cinco use
`1005` ou `1.005,00`. Notação científica, sinal negativo e valores não finitos
não são aceitos neste contrato. Pesos e percentuais exigem inteiros sem moeda.

A conversão usa partes textuais e BigInt para produzir centavos, sem arredondar
uma fração de centavo. O estado usa inteiros seguros; limites menores de cada
campo continuam sendo verificados pelo motor. Durante digitação, `12,` é um
estado parcial válido; colagem exige o valor completo.

São nove formatos monetários válidos, quinze exemplos rejeitados e verificações
de inteiros/entrada parcial na suíte. Isso não adiciona importação genérica de
planilhas, moedas estrangeiras ou fórmulas. O visual e a regra de exclusão de
produto foram preservados.

## Salvar e reabrir cenários — 15/12/2026

1. Edite receitas, pesos, marketing ou orçamento do canal; congele os custos
   desejados com Ⅱ. Clique em **Salvar cenário** para baixar o arquivo JSON.
2. Depois de recarregar, selecione a mesma competência e base de custos
   (realizado ou orçado). Clique em **Abrir cenário** e escolha o arquivo.
3. A DRE e o cubo são recalculados. Abrir um arquivo é uma única etapa de
   Desfazer/Refazer. Arquivos rejeitados preservam o último estado válido.

O contrato `cost-to-serve-scenario`, versão 1, guarda apenas premissas, período,
base de custos, versão explícita do motor e fingerprint SHA-256 da base de
cálculo. Não importa valores de resultado prontos. A representação usada no hash
ordena chaves de objetos e preserva a ordem dos arrays que participa do desempate
de centavos. Mesmo que o total mensal não mude, uma mudança de atribuição na base
impede a abertura do arquivo antigo. Mudanças de cálculo devem atualizar
`CTS.RULE_VERSION`; não há migração automática entre versões.

O limite é 128 KiB. Schema/versão incompatível, campos desconhecidos, referências
inexistentes, tipos incorretos, limites de negócio e travas inviáveis são
rejeitados. Produto excluído não pode guardar travas ou orçamento ocultos.
Uma célula vazia/inválida deve ser corrigida ou desfeita antes de salvar. Se o
período ou as premissas mudarem durante a leitura, a abertura é cancelada.

O arquivo permite retomar uma sessão local; não implementa banco de cenários,
autosave, colaboração, aprovação ou trilha de auditoria em servidor. O hash
identifica a base compatível; não autentica o autor nem aprova premissas.
Web Crypto é usado localmente em HTTPS/localhost, sem enviar o cenário a serviços.

Validação local: 24 combinações de mês/base preservaram premissas, DRE, cubo e
travas após ida e volta; 23 arquivos incompatíveis/malformados foram rejeitados,
além de uma base com mesmo total e atribuição diferente. Captura estável durante
operação assíncrona e imutabilidade da base foram verificadas. Os 24 cenários e
576 verificações anteriores passaram novamente. Navegador local: download real,
restauração após reload, Desfazer/Refazer, arquivo inválido/grande/de outro período,
célula vazia e recuperação após rejeição passaram. Desktop e 390px inspecionados.
A CI executa os testes do módulo/cálculo e sintaxe; as interações de navegador
foram verificadas localmente.
