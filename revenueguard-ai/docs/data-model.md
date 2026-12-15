# Data model and simulation contract

## Scope and grain
All entities are synthetic. USD integer cents avoid floating point currency errors. Monthly billing periods use YYYY-MM; UTC dates and real accounting calendars will be introduced in a future version. V0.1 models fully delivered recurring services or measured cloud usage under contracts active for the entire simulation horizon. Tax, foreign exchange, credits, late-arriving records and contract amendments are out of scope.

| Dataset | Grain / primary key | Main relationships |
|---|---|---|
| customers.csv | customer_id | segment |
| products.csv | product_id | billing_model, unit_price_cents |
| contracts.csv | contract_id | customer_id, first and last billing month |
| contract_items.csv | item_id | contract_id, product_id, price and committed quantity |
| service_usage.csv | item_id + period | delivered quantity |
| invoice_items.csv | invoice_item_id | item_id + period, actual charge |
| journal_entries.csv | journal_id | invoice_item_id, period, recognized revenue |
| evaluation/ground_truth.csv | anomaly_id | item_id + period, defect and signed exposure |
| manifest.json | simulation run | seed, parameters, row counts |

Invoice items are a deliberately flattened billing extract; invoice headers and receivables follow in v0.2. Journal records are revenue-only extracts, not balanced double-entry journals.

## Expected billing
- Recurring charge = contracted quantity × negotiated unit price if delivery is active.
- Metered charge = delivered usage × negotiated unit price.
- V0.1 invoices and journal entries derive from billed amounts. A missing billing event produces no invoice or matching journal.
- Exposure = expected cents − actual cents. Positive means underbilling; negative means potential overbilling. Never offset one category against the other for reporting.
- The expected amount is reconstructed from contracts and usage by controls, never read from ground truth.

## Injected defects
Default per item-month probabilities are 1% missing billing, 2% underbilling (20% reduction, rounded down), and 0.5% overbilling (25% addition, rounded down). These are design assumptions, not estimates of real enterprise incidence. One defect at most per item-month. The remaining records are clean. All generated tariffs are positive and large enough for injected adjustments to be nonzero.

| ID | Mutation | Expected control |
|---|---|---|
| MISSING_BILLING | omit billing event | active/delivered item-month without invoice |
| UNDERBILLING | reduce actual charge | expected > actual on existing invoice |
| OVERBILLING | increase actual charge | expected < actual on existing invoice |

Each defect is labeled only in the restricted evaluation directory with correct expected amount, actual amount and signed exposure. The label file is not an ingestion source. Never use labels to tune or execute production-like detection; evaluate on held-out seeds and keep development/benchmark splits separate.

## Data quality
Validate unique primary keys, foreign keys, item-month uniqueness, period coverage, nonnegative money, and invoice-to-ledger agreement. Intentional defects are business failures, not structural corruption. Posting-period shifts are now covered by the invoice-to-journal control and optional demo below. Future scenarios include duplicate invoices, missed indexation, unauthorized discounts, cancellations and meter failures.

## Privacy
No real customer names, identifiers, documents, contracts, bank information or employer data. IDs are generated from counters. Dataset is reproducible by seed and configuration.

## Runtime input boundary

Before reconciliation, the sandbox validates `customers`, `contracts`, `products`,
`contract_items`, `service_usage` and `invoice_items`. Customer and contract data
provide independent references and monthly validity for billing evidence:

| Input | Required uniqueness | Additional checks |
|---|---|---|
| Customers | customer_id | Nonblank segment; canonical identifier |
| Contracts | contract_id | Known customer; valid start/end YYYY-MM; start <= end |
| Products | product_id | Name/model present; model recurring or metered; positive integer catalog tariff |
| Contract items | item_id | Known contract and product; positive integer price and committed quantity |
| Usage | item_id × period | Known item; valid YYYY-MM inside the linked contract window; nonnegative integer delivered quantity |
| Invoice items | invoice_item_id AND item_id × period | Known item; matching usage evidence; nonnegative integer billed cents |

All required attributes must be nonblank. Identity/reference fields must not
contain surrounding whitespace. Required/matching CSV headers must exist even
for an empty file; duplicate headers, missing row values or extra row cells fail.
Additional named columns are permitted but do not become business rules.

Errors identify dataset, row position and reason without echoing raw payloads.
Input validation rejects structural corruption; it does not deduplicate it using
an arbitrary winner. Reconciliation produces no returned result on such failure.
There is no persistent quarantine/audit implementation in this sandbox.

A missing invoice is a legitimate MISSING_BILLING finding, not a schema error.
An existing invoice billed at zero is valid input and may produce UNDERBILLING.
An invoice without service-usage evidence raises an explicit input error instead
of disappearing from totals. Multiple invoices per item-period are unsupported
by this flattened model, even if they might be legitimate in another billing
system; supporting them needs a different grain and aggregation policy.

Customer, contract and item references are validated, including unreferenced
records in those input files. Contract bounds are inclusive monthly periods;
usage before/after the linked contract fails explicitly. Invoice period is already
linked to valid usage. The combined control additionally checks the journal agreement
described below; the billing-only `reconcile` entry point keeps its six-source scope.
The manifest's currency is a synthetic scenario declaration,
not a multi-currency parser. No source completeness or freshness is inferred from
the rows received. Ground truth remains evaluation-only and is not read by the
billing detector.

Tests deliberately corrupt keys, references, periods, numeric domains, attributes
and CSV shape, preserve the missing/zero-billing business cases, and check equality
of local and browser-embedded Python source. This source parity check is not a
fresh execution of Pyodide or a production browser integration test.

### Contract-window examples

- Contract 2025-01 to 2025-02: usage in either January or February is valid.
- Contract 2025-01 to 2025-01: January is valid; February is outside the window.
- Start after end or malformed periods: structural error before calculation.
- Item linked to an unknown contract, or contract linked to an unknown customer:
  explicit referential-integrity error, not a missing-billing finding.

The control checks only received usage against a contract window. It does not
expand all active contracts into an expected delivery calendar, infer missing
usage or implement daily proration, cancellations, amendments or price history.
Do not interpret a passed window check as source completeness or revenue recognition
compliance. Ground truth is still evaluation-only.


### Observed event-count grain

`events = count(validated service_usage rows)`, whose enforced key is item × month.
The counter includes zero-consumption metered evidence even without an invoice;
with no expected charge, that event does not become a missing-billing exception.
Counting invoices plus missing-invoice exceptions previously omitted this allowed
case. New tests reproduce the old 7-versus-8 mismatch and preserve the zero-invoice
variant without double counting. Financial amount and discrepancy formulas are
unchanged. Received-row count does not prove that every expected item-month was
delivered: independent completeness/calendar controls remain unimplemented.

## Invoice-to-journal control

The exact control grain is **invoice_item_id**: one flattened invoice line.
The API's `invoice`, `invoice_count`, `matched_invoices` and `exception_invoices`
refer to those lines. Invoice headers are not modeled, so these counts must not
be presented as distinct fiscal documents. In the formulas below, invoice `i`
means this invoice-line key.

This control enforces **invoice agreement in the same month**, a declared policy
of this synthetic data model. It does not decide when revenue should be recognized
under an accounting standard. The journal dataset is a revenue-only extract, not
a balanced debit/credit ledger.

`reconcile_all` loads the six billing inputs once and validates the seventh source
before returning either result. Billing and journal findings remain separate.
`reconcile_journal` is also available as a standalone read-only API. Neither reads
ground-truth labels. CSV reads are local file reads, not a transactional snapshot
of a live source system; callers must supply a stable batch.

| Journal input | Contract |
|---|---|
| journal_id | Required, canonical and unique; duplicates fail before aggregation |
| invoice_item_id | Required canonical reference to an existing validated invoice |
| period | Real YYYY-MM; a different month is a business finding, not a repaired date |
| recognized_cents | Nonnegative integer USD cents; no decimal, negative, exponent or NaN |
| Posting grain | Multiple distinct journal IDs may legitimately reference one invoice |

For invoice `i`, `B_i` is the billed amount and `P_i` is the sum of its received
postings across periods. `gap_i = B_i - P_i`.

- **MISSING_POSTING:** no posting row, including for a zero-value invoice.
- **UNDERPOSTING / OVERPOSTING:** received postings sum below / above the invoice.
- **POSTING_PERIOD_MISMATCH:** one or more postings have another period, even if
  total amounts match or the off-period row has zero value.
- **NO_INVOICES:** explicitly empty evidence; it is not a reconciled approval.

Each exception invoice appears once, with all applicable issue codes and its
journal IDs, periods and amounts. Repeated monetary values under different IDs
are summed, so an actual duplicate posting appears as overposting; repeated IDs
are structural corruption and fail closed. A recognized amount of zero is valid
evidence, distinct from an absent row.

Totals satisfy `billed - posted = unposted - excess_posted`, where
`unposted = Σ max(gap_i, 0)` and `excess_posted = Σ max(-gap_i, 0)`. Opposing
differences never cancel in those metrics. Monthly totals are supplementary:
+1 cent and −1 cent on different invoices in the same month still produce two
invoice findings even though that month's net difference is zero.

`off_period` sums postings outside their invoice month. It overlaps value gaps
and is **not additive** with unposted/excess amounts. A moved posting is reported
once at invoice grain; the monthly projection shows both period effects without
declaring their sum a loss or recoverable exposure. `off_period_entries` preserves
zero-valued timing exceptions. Detail and monthly ordering are deterministic.

The CLI `controls.py --input <directory> --fail-on-exceptions` emits the combined
JSON report, exits 1 on business findings or no invoice evidence and 2 on structural errors. Structural
errors emit no partial JSON report and do not echo private identifiers in error
reasons. The control never rewrites the CSV inputs.

The browser's optional journal demonstration changes at most four distinct
invoices in generated temporary data only: omit a posting, subtract one cent,
add one cent and move a posting to the next month. Billing data, rates and its
ground-truth evaluation remain unchanged. Small fixtures may have fewer affected
invoices. The default generator still posts billed amounts in the invoice month;
this is not independent real-world ledger evidence or a journal accuracy benchmark.

Credit/reversal accounting, deferred revenue, FX, fiscal calendars, multiple
currencies, source completeness/freshness, live GL integration, balanced journals
and platform-scale execution remain outside this contract.
