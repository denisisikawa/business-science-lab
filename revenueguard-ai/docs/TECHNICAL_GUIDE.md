[Voltar à explicação do projeto](../README.md) · [Guia visual e glossário](https://denisisikawa.github.io/business-science-lab/revenueguard-sandbox/guide.html)

# RevenueGuard AI
## Enterprise Finance Data Simulator & Revenue Assurance Lab

**Status: v0.1 — experimental sandbox.** Independent synthetic-data project. No employer data, infrastructure, claims of realized savings, or production deployment.

### Business problem
A fictional B2B technology provider sells recurring software licenses, managed support, and consumption-based cloud services. CRM, contracts, service fulfillment, billing and general ledger systems can disagree. Revenue assurance reconciles independent evidence and prioritizes exceptions for investigation.

### Objective
Build an auditable, reproducible financial control platform that detects revenue leakage, overbilling and reconciliation gaps; quantifies financial exposure; and uses AI to explain *verified* findings, not invent financial amounts.

### System design
```mermaid
flowchart LR
    C[CRM and contracts] --> E[Expected charges]
    U[Service delivery and usage] --> E
    P[Product and pricing catalog] --> E
    B[Billing system] --> R[Reconciliation controls]
    E --> R
    G[General ledger] --> R
    R --> M[Risk and evidence marts]
    M --> A[AI investigation agent - planned]
    M --> D[Dashboard - planned]
    A --> T[Telegram bot - planned]
    E -. simulator only .-> Q[Restricted ground truth]
    R --> V[Offline evaluation]
    Q --> V
```

### Current implementation
- Seeded Python generator using only the standard library; CSV output in a chosen local directory.
- Independent customer, product, contract, usage, invoice-item and simplified journal datasets.
- Three mutually exclusive injected billing defects: missing charge, underbilling and overbilling.
- Restricted evaluation labels and generation manifest.
- Integer minor-unit amounts (USD cents); deterministic output for fixed seed/configuration.
- No cloud account, credentials or paid service required for this version.
- Invoice-to-journal amount/period controls with split-posting support and source evidence.
- Read-only combined JSON report CLI; optional independent posting-defect demonstration in the browser.

### Quick start
From the repository root, using Python 3.10+:

```bash
cd revenueguard-ai
python simulator.py --customers 100 --months 12 --seed 42 --output data/generated
python -m unittest discover -s tests -v
```

The generator writes data locally. Do not commit generated datasets or credentials. The full-scale target is 10,000 customers, 12,000 contracts, 25,000 items and approximately one million total rows; this is a roadmap target, not a measured result. The initial generator uses two items per contract and one contract per customer.

### Input reliability before financial calculations

The billing control validates its six input datasets (customers, contracts,
products, contract items, usage and invoices) before building lookup dictionaries. Duplicate product/item keys, invoice IDs or item-period
keys fail explicitly instead of silently keeping the last CSV row. It also
checks required headers/attributes, CSV row shape, real YYYY-MM periods,
nonnegative integer quantities/charges, positive tariffs/committed quantities,
supported billing models, customer/contract/item/product references, contract
monthly validity and invoice-to-usage evidence.

Structural corruption raises `ValueError` before a result is returned. This is a
fail-closed local control, not a quarantine workflow. Missing invoices remain
valid business exceptions; a zero billed amount remains eligible for underbilling
analysis. The original expected/actual/exposure calculations are unchanged for
valid input. The Python engine bundled in the browser page is synchronized and
checked against the local module.

Contract start/end periods use valid YYYY-MM values and inclusive boundaries.
Reversed ranges and usage outside the linked contract window fail before financial
results are returned. A contract starting and ending in January permits January.
This is monthly validity, not daily proration, amendments or effective-dated prices.

`reconcile_all` and the browser additionally validate invoice-to-journal agreement
under the explicit same-month policy described below. Scope remains limited:
source completeness, multiple invoices per item-month, credits or multiple currencies require
separate contracts and controls. See the [detailed input boundary](data-model.md#runtime-input-boundary).

### External testing
- [Browser sandbox (GitHub Pages)](https://denisisikawa.github.io/business-science-lab/revenueguard-sandbox/) — standalone Python-in-browser demonstration, including posting controls and downloadable evidence.
- [Deployment and acceptance tests](external-testing.md) — optional Streamlit Community Cloud deployment and local testing.
- Deterministic financial controls now compare expected charges and invoice items, rank exceptions and evaluate against restricted synthetic labels. No AI inference is included yet.

### Technical documentation
- [Data contract and financial rules](data-model.md)
- [Architecture decisions and delivery roadmap](roadmap.md)

### Planned technology
Python, Parquet, DuckDB, dbt Core, deterministic SQL controls, optional anomaly detection, AI evidence retrieval, Telegram Bot API and a read-only dashboard. Local-first development; optional free-tier hosting evaluated separately.

### Evaluation
Measure control precision, recall, financial exposure coverage, false-positive costs and investigation evidence quality. Ground truth is isolated from analytical and AI runtime inputs. No accuracy or business impact claims until benchmarks are executed and documented.

This project is a work in progress and is not financial advice or a production accounting system.


### Processed-event count

`events` counts validated usage item-months processed by the billing control,
including a metered row with zero delivered quantity and no invoice. Such a row
has zero expected/billed amount and need not produce a discrepancy. A zero-value
invoice also counts once. This is observed processing volume, not completeness
against an independent contract calendar, invoice count or anomaly count.
The local and browser-embedded Python engines share this definition.

### Invoice-to-journal reconciliation — 2026-12-15

The new control closes a second break in the evidence chain:

**Control grain:** each `invoice` in this report is an `invoice_item_id`, a line
in the flattened billing extract. `invoice_count`, `matched_invoices` and
`exception_invoices` count these lines, not fiscal invoice headers. There is no
document-header grouping or distinct customer count implied by these metrics.

```mermaid
flowchart LR
    C[Contract and usage] --> E[Expected billing]
    I[Invoice items] --> B[Billing differences]
    E --> B
    I --> J[Invoice amount and period agreement]
    P[Revenue-only journal extract] --> J
    B --> R[Separate findings and source evidence]
    J --> R
```

`reconcile_all` validates all seven sources before returning a combined report;
`reconcile` retains the billing-only boundary for callers that need it. Journal
IDs must be unique and reference known invoices. Split postings with different
IDs are summed per invoice. Missing postings, under/overposting and wrong-period
postings are business findings. Duplicate IDs, malformed data and orphan references
are structural errors and fail closed, with no partial report.

Checks run per invoice, not just on monthly totals: +1 cent on one invoice and
−1 on another remain two findings even when both consolidated/monthly totals
match. Value and timing controls are separate; their amounts overlap and must
not be added as financial exposure. A zero-value invoice still needs posting
evidence in this synthetic contract. No invoices produces `NO_INVOICES`, not an
approval. See [rules, formulas and limits](data-model.md#invoice-to-journal-control).

To run against generated local CSV files, without changing them or reading labels:

```bash
python controls.py --input data/generated
python controls.py --input data/generated --fail-on-exceptions
```

The second command exits 0 for no findings with invoice evidence, 1 for business
exceptions or no invoice evidence (with a JSON
report), or 2 for input errors (without a partial JSON report). The report includes
invoice/item IDs, expected posting month, amounts, issue codes and individual
journal IDs/periods/amounts. The contract is `revenueguard-usd-same-period-v1`.

In the browser, open **Configurar simulação**, enable **Injetar falhas de lançamentos
(demo)** and rerun. Up to four distinct generated invoices receive a missing
posting, −1 cent, +1 cent or next-month posting. Only temporary journal data changes;
billing evidence and its benchmark stay the same. Small samples may have fewer
than four available invoices. **Fatura × lançamentos de receita** shows the findings
and downloads their JSON evidence. `run_scenario(..., journal_demo=True)` exposes
the same demonstration locally; the default is off.

Local regression: 43 RevenueGuard tests, including 18 new journal-control tests,
passed. The root suite passed 148 tests with one optional Spark skip. Coverage
includes split postings, compensation, zero amounts, missing data, timing, orphan
references, duplicate keys, source immutability, label independence and CLI exit
codes. Both embedded Python sources are checked for equality with local modules.
The local browser also executed the real Pyodide engine: clean default scenario,
four posting defects over 400 invoices, unchanged billing/benchmark, PT/EN,
downloaded evidence arithmetic and recovery after disabling the demo passed.
Desktop and 390px layouts were inspected. Browser checks are local evidence;
CI runs the Python suite, source parity and JavaScript syntax.

This is the demonstration's invoice-agreement policy, not an IFRS/ASC 606 engine,
double-entry balancing, a general-ledger connector or proof of source completeness.
Generated postings ordinarily derive from invoices: agreement alone does not
prove correct billing. Journal demo findings are not part of the billing benchmark.
dbt Finance Lab remains separate.
