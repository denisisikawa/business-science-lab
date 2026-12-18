# Parte 2 / Part 2 · Unity Ontology no FP&A de tecnologia

**Rascunho editorial / Editorial draft.** Publicação pretendida: segunda-feira, 21/12/2026. Não é autorização para publicar ou mesclar o PR. O caso é sintético. O laboratório local é reproduzível; não há resultado de workspace ou de Genie One registrado aqui.

## PT · Mensagem e demo

**Título:** Se o número é o mesmo, por que fechamento, forecast e IA ainda discutem o significado?

**Gancho:** Em novembro, Cloud ficou R$ 7,2 mil acima do forecast. Se alguém carregar o desvio inteiro para dezembro, vai transformar uma diferença de competência em uma mudança de gasto recorrente.

| Dado de novembro | Resultado esperado | Decisão |
|---|---:|---|
| Realizado vs. forecast | R$ 49,2 mil vs. R$ 42 mil | Desvio desfavorável: R$ 7,2 mil |
| Competência / timing | R$ 2,4 mil, EV-01 | Não carregar para a base recorrente; confirmar a reversão |
| Uso recorrente validado | R$ 3,6 mil, EV-02 | Validar a persistência com o responsável pelo forecast antes de incorporá-lo |
| Ainda sem causa aprovada | R$ 1,2 mil | Reconciliar o lançamento; não publicar hipótese como causa |

A **Metric View** define e calcula a medida de forma reutilizável. A **Page** documenta o significado e as regras de interpretação, com dono e links para os ativos. O **Genie One** é uma forma de consumir e citar esse contexto; as permissões efetivas continuam no **Unity Catalog**. A Page não é um controle de acesso, não contém os valores do lançamento e não autoriza alteração de forecast. O `ai_query` da Parte 1 não passa a consultar a ontologia só porque ela existe.

**Roteiro visual:** 1. Pergunta do CFO e três decisões bem diferentes a partir do mesmo desvio. 2. A definição saindo do prompt e indo para a camada governada. 3. Fechamento, forecast e Genie reutilizando a definição com o recorte correto. 4. Caso com nota pendente e teste de permissão, exibindo apenas o que realmente for verificado. 5. Fecho: “Não é um prompt melhor. É uma regra de negócio que pode ser reutilizada e verificada.”

**Texto do post se o teste nativo não estiver disponível:**  
Em novembro, o gasto de cloud ficou R$ 7,2 mil acima do forecast. Mas não são R$ 7,2 mil para carregar na projeção: R$ 2,4 mil são diferença de competência, R$ 3,6 mil têm evidência de uso recorrente e R$ 1,2 mil ainda não têm causa aprovada. Na Parte 2, montei um piloto com dados sintéticos para mostrar onde a Unity Ontology entra: a Metric View calcula a medida e a Page registra como interpretá-la. A proposta é reutilizar a mesma regra no fechamento, na revisão do forecast e na análise assistida por IA. A reconciliação foi testada localmente; a consulta e as permissões no Databricks ainda precisam de teste no workspace.

## EN · Story and fallback post

**Title:** The number is the same. Why do close, forecast, and AI still disagree about what it means?

November cloud spending was BRL 7.2k over forecast. That is not BRL 7.2k to carry forward: BRL 2.4k was timing, BRL 3.6k had approved evidence of recurring usage, and BRL 1.2k had no approved cause. In Part 2, I built a synthetic pilot to show where Unity Ontology fits. The Metric View computes the measure; the Page records how to interpret it. The goal is to reuse the same business definition across close, forecast review, and AI-assisted investigation. The reconciliation was tested locally. Databricks retrieval and permissions still need workspace testing.

## Roteiro de validação / Verification scorecard

- **Baseline vs. governed context:** freeze the synthetic dataset, metric asset, question and scope. Use separate clean conversations with the same authorized test identity, language and model/configuration where controllable. Run a baseline where the Page is not available to that session, then an otherwise comparable session with the approved Page linked. Run the baseline first and record any shared learned context or differences in configuration; if those cannot be controlled, call it a side-by-side demo, not a causal A/B experiment.
- **Question:** “Why was November 2026 cloud OPEX over forecast, and what should change in December’s recurring forecast? Show the amounts, cite the definition and source, and distinguish an unapproved hypothesis from a documented cause.”
- **Score what matters:** correct total and three reconciled components; approved evidence only, plus Page and metric citations where available; timing reversal stays out of the run rate; recurring usage is a review candidate, not an approved revision; no cause claimed for the BRL 1.2k; no data must not appear as zero.
- **Second sandbox identity:** no access to the two views or to sensitive context. Verify it does not receive restricted amounts or evidence IDs; review permissions and captured responses. Do not infer effective row security from an unauthenticated demo, a Page, or a prompt.
- **Capture:** keep native screenshot or recording, question, as-of date and asset/version references. Do not claim faster work, ROI, fewer errors, or verified permissions without a measurement or a live test. If the workspace cannot expose the required features, label all local footage as a prototype and use the fallback text above.

Official references / Referências oficiais: [Unity Ontology](https://docs.databricks.com/aws/en/unity-ontology/), [Databricks product announcement](https://www.databricks.com/blog/introducing-unity-ontology-open-governed-context-layer-enterprise-ai), [Databricks starter workflow](https://docs.databricks.com/aws/en/getting-started/starter-journey/genie-ontology/), [Free Edition limitations](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations).
