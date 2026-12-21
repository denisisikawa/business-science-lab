# Conferência do exemplo de FP&A publicado

O [exemplo interativo](https://denisisikawa.github.io/business-science-lab/fpa-variance/)
compara dois cenários com dados fictícios. Julho tem R$ 105,4 mil realizados,
R$ 46 mil de orçamento e R$ 59,4 mil de desvio. Retirar uma nota não muda os
lançamentos: reduz a parcela explicada para R$ 53,4 mil e deixa R$ 6 mil em aberto.

## O controle executável

Da raiz do repositório, com Python 3.11+ e sem credenciais:

```bash
python scripts/check_fpa_variance_evidence.py
python -m unittest discover -s tests -p 'test_fpa_variance_evidence.py'
```

O verificador lê o JSON embutido na página e uma
[cópia de referência](evidence-reference.json), obtida deste
[resultado imutável da fonte](https://github.com/denisisikawa/orcamento-ia-databricks/blob/bec5160083af0833b732df63859c71534833d73b/results/part-one.json).
Não consulta a internet nem executa um modelo de IA durante os testes.

São conferidos:

- Contrato de campos, versão, moeda, período e identificação da origem.
- Valores em centavos inteiros, sem booleanos, frações, nulos ou números fora
  do intervalo exato do JavaScript. O contrato é específico destes dois cenários.
- Realizado menos orçamento igual ao desvio; itens iguais aos subtotais;
  parcela explicada mais parcela em aberto igual ao desvio.
- Identificadores e itens sem duplicidade e sem classificação simultânea como
  explicado e em aberto. JSON com chaves duplicadas ou NaN é rejeitado.
- Concordância com a referência versionada e com expectativas financeiras
  declaradas separadamente no código. Reordenar os itens é permitido.
- Presença do link para a revisão exata da fonte, evitando trocar esse vínculo
  por uma referência mutável à branch principal.

Exemplo de teste negativo: aumentar R$ 0,01 no subtotal explicado e retirar
R$ 0,01 do saldo em aberto preserva o desvio total. Ainda assim, o controle
falha porque os itens não sustentam os novos subtotais.

## Alcance e manutenção

Este controle verifica o **snapshot local do seletor de evidências**. O registro
de comentário CFO gerado no Databricks é outra evidência; não é reexecutado nem
certificado por este teste. Traduções, narrativas, vídeo, comportamento no
navegador, completude das fontes e acerto de respostas futuras não são avaliados.

O workflow do site executa o verificador e os testes negativos. Uma falha gera
erro na CI; não configura rollback ou bloqueio automático do GitHub Pages,
cuja publicação tem workflow próprio. A revisão deve respeitar os resultados
antes de integrar uma mudança. Não há validação nova de Delta, Genie ou permissões.

Ao mudar o caso, revise a fonte e suas expectativas financeiras antes de atualizar
a referência e o contrato. Não regenere a referência a partir da página alterada
apenas para fazer o teste passar. A cópia não autentica a autoria dos dados.

**Glossário:** snapshot é uma cópia dos dados em uma revisão; conciliação é a
conferência entre itens, subtotais e total; linhagem é o vínculo com a fonte e
sua revisão; teste negativo provoca um erro para demonstrar sua detecção.
