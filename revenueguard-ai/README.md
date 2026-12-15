# RevenueGuard · Do serviço ao registro da receita

**Um laboratório de conciliação com dados fictícios.** O RevenueGuard compara o
que deveria ser cobrado, o que foi faturado e o que aparece nos lançamentos de
receita. Quando algo difere, mostra o item, o valor, o período e as referências
para investigação.

[**Entenda a história e teste oito exemplos**](https://denisisikawa.github.io/business-science-lab/revenueguard-sandbox/guide.html)
· [**Abra o sandbox**](https://denisisikawa.github.io/business-science-lab/revenueguard-sandbox/)
· [**Consulte contratos e fórmulas**](docs/data-model.md)

## 1. O problema em um minuto

Uma analista fictícia precisa conferir o fechamento. Contrato e serviço indicam
**US$ 100** esperados. O item de fatura mostra **US$ 80**; o lançamento também
mostra **US$ 80**.

| Pergunta | Comparação | O que o controle encontra |
|---|---|---|
| Cobramos o esperado? | US$ 100 − US$ 80 | US$ 20 de diferença de faturamento a investigar |
| Registramos o que cobramos? | US$ 80 − US$ 80 | Valores e mês concordam entre esses registros |

A segunda conferência não elimina o problema encontrado na primeira. Por isso
o projeto mantém **dois controles independentes**, com evidências separadas.
Uma diferença não comprova recuperação de receita nem determina sozinha a correção.

```mermaid
flowchart LR
    C[Contrato e evidência de serviço] --> E[Valor esperado]
    E --> B{Esperado x faturado}
    I[Item de fatura] --> B
    I --> J{Faturado x lançado e mês}
    L[Lançamentos de receita] --> J
    B --> R[Diferenças e referências para investigar]
    J --> R
```

## 2. O total pode bater e os itens estarem errados

Dois itens deveriam ter US$ 100 lançados cada. O extrato mostra US$ 90 em A e US$ 110 em B.
O total continua US$ 200, mas há **US$ 10 a menos em A e US$ 10 a mais em B**.
O controle preserva os dois sentidos em vez de aprovar o saldo líquido zero.
Isso não autoriza declarar US$ 20 de prejuízo ou recuperação.

O [guia visual](https://denisisikawa.github.io/business-science-lab/revenueguard-sandbox/guide.html#caso-offset)
permite comparar esse caso com ausência de lançamento, diferença de competência
e parcelas válidas de US$ 60 + US$ 40. Os oito exemplos executam o motor real
em amostras pequenas de teste, com resultados esperados declarados separadamente.

## 3. O que funciona hoje

- **Faturamento:** tarifa e quantidade recompõem o esperado; ausência de cobrança,
  cobrança a menor e a maior aparecem com evidências.
- **Lançamentos:** parcelas são somadas por item; faltas, excessos e competência
  divergente são apontados separadamente.
- **Qualidade:** sete fontes CSV têm chaves, referências, períodos e valores
  validados. Corrupção estrutural impede o relatório combinado.
- **Investigação:** a tela em PT/EN mostra referências e exporta evidências em JSON.
  A linha de comando produz o relatório sem reescrever os arquivos recebidos.
- **Reprodução:** cenários usam sementes fixas; exemplos e fontes Python do
  navegador são conferidos pelas verificações automáticas do GitHub (CI).

O grão é **item de fatura (`invoice_item_id`)**, não documento fiscal completo.
A regra fictícia exige concordância no mesmo mês. É um extrato simplificado de
receita; políticas reais de reconhecimento, pagamentos, créditos, câmbio e
completude das fontes exigem outros controles. Não há inferência de IA neste fluxo.

## 4. Experimente ou reproduza

No [sandbox](https://denisisikawa.github.io/business-science-lab/revenueguard-sandbox/),
abra **Configurar simulação**, ative **Injetar falhas de lançamentos (demo)** e
execute novamente. O caso altera até quatro itens em dados temporários, sem
mudar o faturamento ou seu benchmark. Volte a desativar a opção para comparar.

Da raiz do repositório, com Python 3.10+ e sem conta de nuvem:

```bash
cd revenueguard-ai
python simulator.py --customers 100 --months 12 --seed 42 --output data/generated
python controls.py --input data/generated --fail-on-exceptions
python -m unittest discover -s tests -v
python scripts/check_guide_examples.py
```

O gerador padrão inclui falhas de faturamento. Portanto, o relatório pode sair
com código **1**, sinalizando investigação, mesmo quando a execução funciona.
No modo estrito: **0** = sem divergências e com evidência de itens de fatura;
**1** = divergências ou falta dessa evidência; **2** = erro estrutural, sem JSON
parcial. Os dados gerados ficam locais; as pequenas fixtures publicadas do guia
são exemplos didáticos deliberados.

## 5. Glossário para ler os números

| Conceito | Significado neste caso |
|---|---|
| Grão | O que uma linha representa: um item de fatura |
| Conciliação | Comparar registros no mesmo grão, unidade e período |
| Competência | Mês associado ao registro; pode divergir mesmo com valor igual |
| Diferença líquida | Saldo com sinais; pode ser zero e esconder erros opostos |
| Evidência | IDs, valores e períodos que permitem conferir a origem da diferença |
| Completude | Saber se todos os registros esperados chegaram; concordância entre os recebidos não prova isso |

O [glossário completo](https://denisisikawa.github.io/business-science-lab/revenueguard-sandbox/guide.html#glossario)
também explica faturado, lançado, parcelas, linhagem e gabarito de avaliação.

## 6. Evidências e aprofundamento

Em 15/12/2026, a suíte local passou com **43 testes do RevenueGuard**. A regressão
geral passou com **148 testes e um opcional ignorado**. Python real no navegador,
PT/EN e evidências baixadas foram verificados localmente. Isso documenta a amostra;
não é validação de um razão real, desempenho em escala ou benefício financeiro.

- [Exemplos executáveis e verificação dos números](scripts/check_guide_examples.py)
- [Guia técnico preservado: APIs, contratos, execução e limites](docs/TECHNICAL_GUIDE.md)
- [Modelo de dados e regras financeiras](docs/data-model.md)
- [Arquitetura e próximos passos](docs/roadmap.md)
- [Registro de validações](../DATA_RELIABILITY_VALIDATION.md)
- [Workflows e evidência atual de CI](https://github.com/denisisikawa/business-science-lab/actions/workflows/revenueguard-ci.yml)

Proposta independente, com dados fictícios e sem informações de empregadores.
O dbt Finance Lab e o pipeline Databricks permanecem projetos separados.
