# Unity Ontology pilot · IT finance close

One question: **Why was cloud OPEX above forecast in November?** Standalone
synthetic demonstration; no employer data, workspace deployment or AI output
is claimed. The key point: **the metric view calculates a number; the
governed Page explains the rules for interpreting it.** Approved evidence,
not a plausible story from an agent, establishes a cause.

| November 2026 (synthetic) | BRL | Treatment |
| --- | ---: | --- |
| Actual / forecast | 49,200 / 42,000 | Same month, scope and currency |
| Unfavourable variance | **7,200** | Actual minus forecast |
| Timing | 2,400 | EV-01; reverses in December |
| Recurring usage | 3,600 | EV-02; validate with the forecast owner before changing the forecast |
| Not yet explained | 1,200 | Hypothesis lacks approval; show the amount without attributing a cause |

## Reproduce locally

From the repository root, with Python 3 and its standard library:

```bash
python ai-agent-fpa-query/ontology-pilot/pilot.py local --period 2026-11
python -m unittest discover -s tests -p test_unity_ontology_pilot.py
```

The local handler executes a supplied SQL fixture in SQLite; it does not run
an LLM, use credentials or emulate Databricks. The CLI also generates
Databricks SQL from the same fixture, not a separate hand-copied dataset.

## Set up a Databricks sandbox (manual, not validated live)

1. Have a workspace owner select an approved **non-production** workspace,
   an existing scratch catalog and a dedicated empty schema prefixed `lab_`.
   Confirm the SQL warehouse supports [metric views using YAML 1.1](https://docs.databricks.com/aws/en/uc-semantics/metric-views/create).
   Check effective permissions before publishing anything.
2. Generate SQL locally, inspect it, then run the statements in the sandbox
   SQL editor. This command does not connect to Databricks. The statements create
   two uniquely prefixed views and refuse to overwrite existing objects.
   Substituting a production catalog is outside the pilot.

   ```bash
   python ai-agent-fpa-query/ontology-pilot/pilot.py emit-databricks-sql \
     --catalog sandbox --schema lab_finance_ontology > /tmp/unity-finance.sql
   ```

3. In Discover → Ontology, manually create a draft domain **IT FP&A Demo**.
   Create a [Page](https://docs.databricks.com/aws/en/uc-semantics/pages)
   using [Cloud OPEX variance](pages/cloud-opex-variance.md) as content.
   Link the two generated views, assign an explicit owner, then review before
   publishing to the sandbox audience. Don't use automated authoring with
   broad write/delete privileges. Do not connect corporate Power BI or other
   external sources; the [external-source visibility rules](https://docs.databricks.com/aws/en/unity-ontology#add-learned-knowledge-from-external-knowledge-sources)
   are different from the original source permissions.
4. Ask in **Genie One**, not the repo's legacy Genie Space API adapter:
   *“Why did cloud OPEX exceed forecast in November 2026? Show the BRL
   breakdown, cite the definition and metric asset, and list only approved
   evidence IDs. Don't infer a cause for the remainder.”*

### Acceptance checks with two sandbox identities

- **Authorized analyst:** numerical output equals the table above; cites the
  Page and relevant metric asset, and identifies EV-01 and EV-02. The unresolved
  BRL 1,200 must stay unresolved even if asked to guess. A December run should
  identify a negative timing reversal, not recurring savings. A month with no
  facts returns “no data”, not zero.
- **User without access to either view:** verify no row values or evidence references
  are disclosed, including via the approved Page. The Page intentionally contains rules only,
  not the underlying amounts or evidence IDs.
  Review effective privileges and test the actual Genie responses. A Page and a
  prompt are not authorization controls.
- **Compare answers before and after adding the Page** in separate sessions using
  the same synthetic SQL fixture and question. Check numerical reconciliation,
  evidence citations and refusal to invent. Review usage in [Ontology Manager](https://docs.databricks.com/aws/en/unity-ontology/ontology-manager);
  citation counts measure usage, not correctness.

## How this fits the portfolio

- **AI Agent FP&A Query:** this is an independent governed-context pilot;
  default local queries and the existing opted-in Genie Space adapter are unchanged.
- **Finance Evolution Lab:** the reconciled Gold data contract remains the
  source of truth. Publish finance-approved definitions and evidence on top of it;
  engineering Skills continue to describe how to maintain and test the pipeline.
  Neither the Page nor the local pilot writes back to the forecast.
- **Next candidate, not implemented:** RevenueGuard AI can reuse the pattern for
  “underbilling versus timing versus unreconciled”, with separate billing and
  posting evidence. Test this first pilot before opening another domain.

References: [Unity Ontology announcement](https://www.databricks.com/blog/introducing-unity-ontology-open-governed-context-layer-enterprise-ai),
[Unity Ontology documentation](https://docs.databricks.com/aws/en/unity-ontology),
[Ontology Manager](https://docs.databricks.com/aws/en/unity-ontology/ontology-manager).


[Parte 2: rascunho bilíngue e validação / Bilingual publication draft and validation](part-2-publication-draft.md)
