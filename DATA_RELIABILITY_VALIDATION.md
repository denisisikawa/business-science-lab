# Data reliability corrections — 2026-11-22

All financial inputs and results below are synthetic. No live Databricks workspace,
JDBC source or Genie space was used. This is evidence for the documented demo
scope, not a production certification or employer result.

## Published FP&A snapshot checks — 2026-12-21

`scripts/check_fpa_variance_evidence.py` checks the two synthetic JSON scenarios
embedded in `docs/fpa-variance/index.html`. The reviewed reference is copied from
`denisisikawa/orcamento-ia-databricks`, commit
`bec5160083af0833b732df63859c71534833d73b`, `results/part-one.json`.
The copied object was compared with that immutable source before publication.
Tests run offline and do not refresh the reference from the page under test.

The contract checks exact integer cents, fixed financial scope, unique evidence,
line/subtotal/variance reconciliation, missing-note coverage, the immutable source
link and agreement with the reference. Independent financial expectations require
BRL 105,400 actual, BRL 46,000 budget and BRL 59,400 variance; missing a note leaves
BRL 6,000 unexplained without changing actual or budget. Item order is immaterial.
The Portfolio Site Check now runs the validator and its negative tests.

Focused local verification: 13 tests and 11 subtests passed. Cases include a
one-cent variance, compensating subtotal errors, missing evidence treated as zero,
duplicate evidence IDs, non-integer money, duplicate/nonfinite JSON, a mutable
source link and a silent one-time-to-recurring reclassification. Even changing
actual and budget together in both reference and page fails the independent
financial baseline. Normal item reordering is accepted.

Full local regression: 161 tests and 61 subtests passed, one optional Spark test
skipped. The focused tests above are included in that total. Portfolio HTML
passed with seven closed cards, one featured case, 410 translated elements,
13 anchors and 32 local resources. No browser interaction was rerun.

This checks the local illustrative selector's snapshot, not the separate recorded
native CFO model output. It does not validate prose, translation, video, browser
interaction, source completeness, AI responses, Databricks execution or effective
permissions. CI failure is not an atomic publication barrier: Pages has its own
workflow. No financial formulas, UI layout or existing model outputs changed.
See `docs/fpa-variance/README.md` for reproduction, limits and a short glossary.

## dbt monthly cost-center validity — 2026-12-17

An independent synthetic seed now declares permitted monthly intervals separately
from the current cost-center labels. Raw dates remain VARCHAR; the data test
requires canonical real month-start dates, a known center, unique starts, ordered
ends, no overlaps and exactly one interval for each staged transaction and each
independently expected reporting group. End dates are exclusive; NULL is open-ended.
Gaps without facts or declared scope are permitted. No financial formula changed.

Local environment: Python 3.11.9, dbt-core 1.12.7, dbt-duckdb 1.11.1, DuckDB 2.0.1.
`dbt build --full-refresh --profiles-dir .` passed all 33 nodes: 27 data tests,
two models and four seeds. `check_cost_center_validity_mutations.py` detected
20 invalid scenarios and accepted four valid scenarios against compiled SQL in
memory; the original database was attached read-only. Checks include canonical
dates, references, duplicate/overlapping intervals, start/end boundaries, a gap,
empty validity and independent future fact/scope use. Positive cases cover
adjacent intervals, an open end, a renamed current label and an unused future center.

In a temporary project, two real builds with identical inputs produced identical
18-group mart snapshots. Moving CC-100's exclusive end to March 1 made a real
build fail this test with exactly six diagnostics: three staged transactions and
three expected scope groups for March. Those overlapping diagnostics are not
six financial losses or six distinct mart groups. This proves same-input full
rebuild stability in the fixture; it does not establish incremental idempotency.

The test depends on staging. It may fail after models have been materialized;
it is not an in-query guard, transactional rollback or atomic publication barrier.
`dbt run` alone does not execute it. Publication must respect the complete build
result; governed promotion has not been implemented. This is validity policy,
not SCD attribute history, approval/authorship tracking or historical ingestion.
No Databricks or Power BI runtime was used. RevenueGuard remains separate.

Root regression: 148 tests passed, one optional Spark test skipped and 50 subtests
passed. These counts overlap earlier component suites and must not be added to
them. Portfolio HTML validation passed with nine closed cards, 431 translated
elements, 13 anchors and 28 local resources; no browser interaction was retested
for this text-only portfolio update.

## Forecast

`python -m pytest tests/test_it_cost_forecast.py`: 20 tests passed locally.
Tests cover temporal separation, baseline behavior, data coverage, malformed
inputs, zero denominators and reproducibility. Changing the last actual does not
change any earlier/current one-step prediction because it is never in its training
window. A separate 36-month demonstration regenerates the committed charts/CSVs.

For that synthetic run (six common one-step target months):

| Model | MAE BRL | Signed bias BRL | WAPE |
| --- | ---: | ---: | ---: |
| Last value | 53,220.55 | 14,790.96 | 3.23% |
| Linear regression | 161,857.49 | 138,775.26 | 9.82% |
| Seasonal naive | 93,183.83 | -93,183.83 | 5.65% |

These are fixture-specific measurements, not a ranking on real financial data.
Future six-month projections are not a measured six-month backtest. Full numeric
outputs are in images/forecast_metrics.json; no accuracy benefit is asserted.

## Pipeline

`python -m pytest tests/test_pipeline_contract.py`: 13 tests passed locally.
The local CSV example produces 5 input rows: 3 accepted, 1 rejected (unsupported
currency), 1 duplicate. Known BRL input amounts reconcile as 28,975 = 18,975 +
10,000 cents; the USD row is retained but excluded from BRL sums and marked as an
unknown BRL amount. Repeating the same command returns replayed=true without duplicating
current facts. Tests cover credits, late versions, source identity, conflicts and
atomic rollback. SQLite validates the small reference contract, not Delta I/O.

tests/test_pipeline_spark.py is an opt-in Spark transformation/parity test. The
Data Reliability workflow supplies Java 17 and Spark 3.5. Local execution skipped
this test because that runtime was not configured. Check the workflow result for
this revision before claiming a successful Spark execution. Delta MERGE, JDBC and
workspace permissions remain unverified even if the transformation test passes.

## Finance queries / Genie

`python -m pytest tests/test_genie_query_handler.py`: 26 tests passed locally.
Local totals for June 2024 (46,000,000 cents) and May 2025 (54,800,000 cents)
reconcile with the synthetic category records. Unsupported, ambiguous and missing
periods return no invented amount. HTTP shape, polling, failures, timeouts and
attachment retrieval use mocked responses. No live Genie answer is marked verified.

## Whole repository and documentation

`python -m pytest -q`: 72 passed, 1 optional Spark test skipped locally.
pytest.ini supplies the existing RevenueGuard import path for root-level test
discovery. No RevenueGuard business logic was changed.

The HTML semantic/translation checker passed: eight project cards, 308 translated
elements, twelve internal anchors. The extracted page JavaScript passed Node's
syntax check. Notebook launch cells use the adjacent tested scripts and clear old
outputs; scripts/sync_demo_notebooks.py maintains this relationship.

Local validation environment: Python 3.11, pandas 3.1.1, NumPy 2.4.6,
scikit-learn 1.9.1, requests 2.34.2 and pytest 9.2.0. Dependency ranges remain in
requirements.txt; the version list records this run rather than promising every
possible dependency combination was tested.

## dbt FP&A reconciliation — 2026-11-23

A new singular test reconciles staging to the monthly mart at month × cost center
× category grain using exact Decimal BRL sums and transaction counts. Full outer
join coverage detects missing and unexpected groups as well as mismatched or null
measures. Existing uniqueness/required-value tests remain complementary.

Local validation with Python 3.11, dbt-core 1.12.7, dbt-duckdb 1.11.1 and DuckDB
2.0.1: `dbt build --profiles-dir .` completed 18 nodes (one seed, two models and
15 data tests), with no errors or skips. The input remains 18 synthetic rows.
`python scripts/check_reconciliation_mutations.py` from dbt-finance-lab passed:
the unmodified build reconciled, all seven injected corruptions were detected,
and the baseline remained unchanged. Cases: missing group, unexpected group,
one-cent difference, wrong count, null amount, null count and offsetting errors
with unchanged grand total. Mutations run in isolated in-memory tables; the
original DuckDB file is attached read-only.

Root regression: 72 pytest tests passed, one optional Spark test skipped locally;
`node macro-fpa/synthetic-banking/test-cost-impact.cjs` passed 576 comparisons and
simulation checks. CI now runs the mutation check after dbt build; consult the
workflow result for this revision separately. No Databricks, JDBC, Genie or Power
BI execution is implied. RevenueGuard is not incorporated into this dbt project.

## Skills and engineering blueprint — 2026-11-23

The native Finance Evolution Lab library now has 16 SKILL.md entries: seven
engineering, three data guardrails, three FP&A and three transversal workflows.
All entries passed the skill-creator structural validator. The largest entry has
48 lines; details are bundled in references. Local reference checks covered 44
Markdown documents. These are structural checks, not a Genie behavior benchmark.

Engineering standards v1.0 choose local defaults for medallion responsibilities,
names, directories, transforms, jobs and evidence. Existing pipeline paths and
runtime behavior were not migrated. Unity Catalog names and future directories
are an explicitly proposed blueprint.

The new standard-library design-plan checker validates declarations against a
versioned local policy. Its 27 tests passed, including incompatible catalogs,
schemas, names, money types, null/key/grain rules, unsafe paths, missing fields,
duplicate objects/tasks, cycles and retry declarations. The example plan passed
with three objects and three tasks. No objects were created, no IAM was checked,
and no declaration of idempotence was accepted as runtime proof. The Data
Reliability workflow now runs the plan checker and these negative cases.

Root regression: 99 passed, one optional Spark test skipped locally. No live
Databricks, JDBC, Delta writes or Genie Code behavior was tested in this change.
There is no measured reduction of analyst time, token usage, cost or study needs.

## Independent reporting coverage — 2026-11-25

The dbt lab now declares an independent synthetic reporting scope: 18 month ×
cost-center × category groups for Jan–Mar 2026. Separate coverage and scope
validity tests detect missing/unexpected groups in staging and mart, invalid
month-starts, blank attributes and duplicate scope groups. Scope correctness
still requires business review; this is not a freshness/SLA implementation.

Local build with the previously recorded dbt/DuckDB environment passed all 24
nodes: 20 data tests, two models and two seeds. Seven coverage mutations and
three invalid-scope mutations passed in isolated memory, attaching the original
DB read-only. Removing February from both facts left the old reconciliation
passing but returned six failures in independent coverage. Emptying both facts
returned 18 missing groups. The previous seven reconciliation mutations and the
BRL 100,000 educational example also passed. CI now executes the new checker;
consult that revision's workflow before claiming remote success.

## RevenueGuard input contracts — 2026-11-27

The billing detector now validates its four consumed CSV datasets before building
lookup dictionaries: products, contract items, usage and invoice items. Duplicate
keys can no longer silently replace earlier records. Required headers/attributes,
CSV shape, month validity, integer money/quantity domains, billing-model domain,
product/item references and invoice-to-usage evidence fail explicitly when invalid.
Missing invoices and zero billed charges remain business findings, not structural
errors. Contract/customer validity, journal reconciliation, source completeness,
multi-currency, credits and multi-invoice billing grain remain out of scope.

Local RevenueGuard unittest suite: 15 tests passed (including ten new test
methods and parameterized subcases). Root pytest: 109 passed, one optional Spark
test skipped, 28 subtests passed. Banking: 576 simulation checks passed. Main
portfolio HTML checker passed with eight closed cards and 392 translated elements;
main and RevenueGuard JavaScript syntax checks passed. Local and browser-embedded
Python sources are equal. A live Pyodide/browser run was not performed in this
change. The generator/evaluation seed behavior remained covered by existing tests;
no new accuracy, scale or business savings claim is made.

Before this work, the clean checkout was fast-forwarded to 84309d4 to preserve
recent portfolio design changes. The patch changes no layout or visual assets.

## RevenueGuard references and monthly validity — 2026-11-29

The existing input gate now loads six datasets and validates customer → contract
→ item references in addition to product/usage/invoice constraints. Customer and
contract keys must be unique, IDs canonical, start/end actual YYYY-MM periods,
and start <= end. Usage must lie within its linked contract's inclusive monthly
window; invalid evidence fails before results are returned. A one-month contract
accepts its boundary month. This does not infer missing delivery, implement daily
proration/amendments/price history or validate journal/revenue-recognition policy.

Local RevenueGuard unittest: 23 methods passed, including eight new methods.
Root pytest: 117 passed, one optional Spark skip, 38 subtests passed. Banking:
576 simulation checks passed. Portfolio HTML validation and main/RevenueGuard
JavaScript syntax checks passed. Local and embedded Python source parity passed;
a live Pyodide session was not executed. The browser layout and portfolio design
were preserved. Consult the corresponding PR/merge workflow for CI results.

## dbt output contracts — 2026-12-01

Both SQL models declare complete enforced output contracts with native DuckDB
names and alias_types disabled. Monetary outputs remain DECIMAL(18,2). Two
additional not-null tests cover the mart's center and category dimensions.

Local dbt build: 26 successful nodes (22 data tests, 2 models, 2 seeds).
The isolated contract verifier runs dbt subprocesses and rejects a renamed
monetary column, DECIMAL-to-DOUBLE change and undeclared extra column. For each
rejection it compares the previously built 18-group mart with its baseline;
restored SQL builds successfully. All mutations occur in a temporary project.
Existing reconciliation (7 corruptions), reporting coverage (7 cases plus
3 invalid scopes) and the offsetting-errors example passed again locally.

These contracts do not validate source semantics, enforce every precision/scale
change across adapters or guarantee a pipeline-wide atomic publication. DuckDB
execution is not Databricks workspace validation. Consult this revision's workflow
for CI evidence; no production, savings or performance claim is made.

## dbt monthly transaction domains — 2026-12-02

A singular staging test now checks nonblank center/category/source after trim,
month-start periods and positive transaction IDs. These are explicit synthetic
monthly input conventions, not universal ledger rules. Types and not-null tests
alone do not exclude blank source labels. No vendor allowlist is invented.

Local build passed all 27 nodes (23 data tests, two models, two seeds). A new
compiled-SQL verifier detects seven isolated corruptions in memory and accepts
a nonblank new source label. The original database is attached read-only.
This is domain validation, not master-data correctness, source completeness,
pre-cast monetary precision validation or Databricks workspace evidence.
The workflow executes this verifier alongside existing financial controls.

The checkout was first synchronized to 641400d, preserving the independent
Modernization Lab and approved sculpted portfolio artwork. This patch changes
neither those assets nor the portfolio layout.

Additional local regression: root pytest 128 passed, one optional Spark skip,
38 subtests passed; Banking 576 comparisons passed; portfolio HTML check passed
with nine cards. The higher root count includes the pre-existing modernization
suite; it is not attributed to the new dbt test. No new live-platform test ran.

## Exact monetary input before conversion — 2026-12-04

DuckDB locally converted the unguarded string 1.005 to DECIMAL 1.01. Output types
alone did not prevent this. The seed monetary column is now explicitly VARCHAR;
a shared macro validates lexical decimal format before staging casts it. The
raw seed test blocks dbt build descendants; the staging expression also raises
an error when an invalid monetary value is evaluated. Creating a view alone is
not a data-validation guarantee. No silent repair/rounding is introduced.

Local dbt build with --full-refresh passed 28 nodes (24 data tests, two models,
two seeds). An existing seed table retained its old type under ordinary build;
full refresh was required and is documented for the synthetic local migration.
The compiled-SQL verifier detects nine invalid inputs and accepts four exact
values including a negative cent and the DECIMAL boundary. An isolated real dbt
build with a sub-cent CSV value fails the raw test and skips staging and mart.
Existing model-contract mutations, reconciliation, coverage and transaction-domain
verifiers passed again locally. Money syntax acceptance does not change the
positive-monthly-total policy, implement credits accounting or guarantee sums
cannot overflow. This is DuckDB evidence, not Databricks/Power BI validation.

The checkout was first synchronized to 0832165, preserving all new modernization
architecture, sources, maintenance-prompt documentation and portfolio changes.

Root regression: 128 passed, one optional Spark skip, 38 subtests passed.
Banking: 576 checks passed. Portfolio HTML: nine cards, 425 translated elements,
13 anchors and 27 local resources validated. No new browser/runtime deployment
test was executed locally; see this revision's CI for hosted workflow evidence.

## Independent cost-center references — 2026-12-08

A separate two-row fictional catalog now provides cost-center keys and labels.
A singular test validates catalog uniqueness/canonical nonblank keys and labels,
plus references from staging and the independent reporting scope. A shared
unknown key in both facts and scope is rejected rather than treated as authority.
The catalog is an independently declared reference, not inferred from facts.

Local dbt build: all 30 nodes passed (25 data tests, two models, three seeds).
Seven compiled-SQL mutations were detected in memory; a valid renamed label and
unused declared center were accepted. The source database was attached read-only.
Existing money-input and output-contract verifiers were run for compatibility.
An initial CSV newline-format error was corrected before the successful build.

This checks the current snapshot, not effective dates, financial ownership,
classification semantics, authorization, SCD history or a production foreign-key
constraint. An entirely empty source/catalog/scope needs separate completeness
policy. No Databricks runtime validation or employer data is involved.

Root regression: 128 passed, one optional Spark skip, 38 subtests passed.
Banking: 576 checks passed. Portfolio HTML validation passed with nine cards.
Output-contract verifier and monetary-input verifier both passed with the added
catalog seed. No portfolio visual or published employer-specific content changed.

## Cost-to-Serve DRE, education and cube — 2026-12-08

Added a scenario P&L over the existing synthetic allocation engine. Fictional
customers/revenues and explicit channel/customer allocation assumptions are
separate from source cost evidence. Product/channel removal preserves fixed
stranded cost by default; marketing response defaults to zero. Customer revenue,
relative weights, CAC and response are editable. Central amounts remain separate.

The in-memory cube preserves product/channel, area and customer margins in integer
cents. It blocks revenue-by-area queries because revenue has no such attribution.
A separate educational tab explains ABC/TBM and costing terms with an interactive
volume/mix/capacity example. Architecture material labels capture, medalion,
Databricks/Power BI, persistent versioning and scale optimizations as proposed.
No runtime/platform/performance/savings result is claimed for those components.

Local: existing 576 comparisons passed. New tests cover all 24 month/scenario
combinations for baseline, removal, avoidability, marketing/customer scenarios,
cent rounding, rejected inputs, immutability and cube reconciliation/grain.
Browser checks: scenario edits, invalid CAC, reset, product removal, CSV download,
tab state preservation, keyboard tabs, mix overload example, cube filters/axes,
scenario reflection, invalid revenue/area slice and cube export passed. Desktop
and 390px layouts visually inspected. Hosted CI tests calculation and syntax,
not browser interactions. Local artifacts are not committed as project inputs.

## Interactive allocation grid and product exclusion — 2026-12-09

The DRE now presents native accessible editors as spreadsheet-like numeric cells,
with BRL read formatting and immediate input-event recomputation. Right-click,
Shift+F10 and pause buttons freeze customer costs in integer cents. Only free
customers receive the remaining pool by weight; all-frozen/infeasible constraints
are rejected without replacing the last valid financial state. A channel total
can be fixed as a manual scenario budget, proportionally updating area totals.
Undo/redo, grouped typing history, keyboard navigation and transactional Excel/TSV
paste were added. These are local scenario controls, not source-data edits.

Per the user's explicit revised rule, removing a PRODUCT excludes all of its
scenario revenue and attributed service/marketing/stranded costs, and clears its
customer locks/manual budgets. It does not reallocate costs to other products or
remove unassigned central expenses. This is scenario-scope exclusion, not proof
of real-world savings. Partial CHANNEL shutdown still uses the fixed-cost
avoidability assumption and can leave stranded costs.

Local tests: 576 original comparisons passed; all 24 month/scenario cases passed,
including frozen allocations and cube margins. Additional zero/one-cent/full-lock,
conflict, changed weight/budget and removal-with-lock cases passed. Browser checks
passed for right-click/keyboard menus, live typing, static currency appearance,
constraint conflicts, grouped undo/redo, Enter/Tab/arrows, valid/invalid clipboard
batches and complete product zeroing with restoration by undo. Desktop/mobile
presentation inspected. CI exercises the calculation suites and syntax; browser
checks remain local. No throughput or latency benchmark is claimed.

## Shared monetary cell parser — 2026-12-09

Inspection reproduced two input-boundary defects: a single-cell BRL paste was
rejected while a malformed multi-cell value such as 1.2.3,45 was normalized to
123.45. Entry and single/multi-cell clipboard paths now share an explicit parser.
Brazilian grouping is validated before normalization; sub-cent, non-finite,
negative, exponential and ambiguous ungrouped three-decimal strings are rejected.
Conversion builds integer cents from text with BigInt, without rounding a hidden
fraction. Existing per-field scenario bounds remain authoritative.

Local checks passed: nine accepted money formats, fifteen rejected money formats,
integer/partial-entry cases; 24 month/scenario suites, locks and cube margins;
576 original comparisons; root pytest 128 passed, one optional Spark skip and
38 subtests passed. Portfolio HTML and JavaScript syntax checks passed.
Browser checks passed for single-cell BRL paste, grouped entry, malformed-batch
atomic rejection, valid BRL batch, batch undo, sub-cent rejection and preserved
frozen cost after a BRL pool paste. The interface and product-exclusion rule were
preserved. CI runs the calculation suite, not the browser interaction script.

## RevenueGuard observed event-count grain — 2026-12-10

A metered zero-quantity usage row without an invoice was valid and had no monetary
discrepancy, but the events counter omitted it. A regression test reproduced
7 reported versus 8 received usage rows. The counter now counts validated unique
item-month usage evidence directly. A zero-amount invoice is tested separately
and counts once. No expected-calendar or new billing-policy assumption is added;
financial amount and discrepancy formulas remain unchanged.

Local RevenueGuard unittest: 25 passed. Root pytest: 130 passed, one optional
Spark skip, 38 subtests passed. Banking: 576 checks passed. Cost-to-Serve's 24
month/scenario cases, locks/cube and monetary parser checks passed unchanged.
Portfolio HTML and RevenueGuard JavaScript syntax passed; local/embedded Python
source parity passed. A live Pyodide browser run was not performed. UI labels now
say processed events to distinguish received evidence from source completeness.
No production, financial recovery or accuracy claim is made.

## Exact transaction identifiers before conversion — 2026-12-15

An isolated build reproduced a silent identity change: CSV record_id 1.4 became
INTEGER 1 while all 30 previous dbt nodes passed. Financial amounts and monthly
reconciliation did not expose the changed key. The raw seed now keeps record_id
as VARCHAR. A shared lexical/range macro, raw data test and evaluated staging
guard reject noncanonical/nonpositive/out-of-range identifiers before conversion.
The contract is the existing positive INTEGER key, not a universal business-code
format. Text identifiers with significant leading zeros require another contract.

Local dbt build --full-refresh passed all 31 nodes: 26 data tests, two models and
three seeds. Compiled SQL rejected 13 invalid identifier representations and
accepted three exact keys including the INTEGER maximum. An actual isolated dbt
build with a fractional CSV identifier failed the raw test and skipped staging
and mart. Mutation fixtures use memory or disposable projects; the source database
is attached read-only. Existing synthetic seed databases need the documented type
migration; no production migration or global pipeline rollback is claimed.

All existing dbt verifiers passed again: monetary input and real negative build,
three output-contract rejections, seven reconciliation mutations, ten coverage/
scope cases, seven transaction-domain mutations, seven catalog/reference mutations
and the offsetting-errors example. Local environment: Python 3.11.9, dbt-core
1.12.7, dbt-duckdb 1.11.1 and DuckDB 2.0.1. A sandbox-specific temporary-directory
path was unsuitable for the adapter; using a workspace-local temp directory
resolved that local invocation issue before the successful isolated builds.

Root regression: 130 passed, one optional Spark skip and 38 subtests passed.
Portfolio HTML validation passed with nine cards, 427 translated elements,
13 anchors and 27 resources; JavaScript syntax passed. The landing page adds only
the verified pre-conversion input control, preserving layout and visual identity.
There is no new Databricks, Delta, Genie, Power BI, historical/SCD or incremental
reprocessing validation. dbt, RevenueGuard and the native pipeline stay separate.

## Reproducible Cost-to-Serve scenario files — 2026-12-15

The DRE now downloads assumptions and frozen costs as a versioned JSON file.
Opening validates schema, explicit rule version, selected period/cost basis and
SHA-256 fingerprint of the calculation base before reevaluating DRE and cube.
Incompatible files, invalid types/references, infeasible locks and hidden overrides
on removed products are rejected. Size is bounded at 128 KiB. No imported financial
results are trusted. Rule changes require an explicit RULE_VERSION update; the
fingerprint is compatibility evidence, not author authentication or approval.

Local Node tests passed: all 24 month/basis round-trips preserved DRE, cube and
locks; 23 incompatible/malformed files were rejected. An equal-total but differently
attributed base was rejected. Stable asynchronous export capture and base/state
immutability passed. Existing 24 scenario cases, parser/lock cases and 576 original
costing checks passed again. CI includes the new calculation/file suite.

Local browser checks passed for real JSON download, restored DRE/cube/frozen costs,
one-step undo/redo, restoration after reload, malformed/oversize/wrong-period file
rejection, empty-draft save rejection and recovery after a rejected input. During
testing, blur restored an empty draft to its prior number before save could reject
it; empty cells now retain an invalid marker and must be corrected or undone.
Desktop and 390px layouts were inspected. The browser check is local evidence;
hosted CI exercises computation and syntax. There is no autosave, shared scenario
database, server audit trail, production-platform or performance-scale validation.

## RevenueGuard invoice-to-journal evidence — 2026-12-15

Added a separate invoice-grain journal agreement control under a declared same-month
USD-cent policy. Seven source datasets are validated before the combined report is
returned. Journal keys/references/periods/amounts fail closed; split postings are
summed by invoice. Missing, under/over and wrong-period postings carry invoice/item
and individual journal evidence. Value gaps are not netted across invoices; timing
amounts overlap monetary gaps and are explicitly not additive exposure. Zero-value
invoices still require a posting row; absent invoice evidence yields NO_INVOICES.

Read-only CLI exit codes were tested: 0 no findings with invoice evidence,
1 business findings or no invoice evidence with JSON report,
2 input corruption without partial JSON. Unknown identifiers are not echoed in error
reasons. Source immutability, label independence, deterministic journal ordering,
monthly reconciliation and offsetting one-cent errors with equal monthly totals
were verified. An optional demo mutates up to four invoices' generated temporary
journals, preserving billing inputs and its benchmark; counts match the actual data.

Local RevenueGuard unittest: 43 passed, including 18 new journal-control tests.
Root pytest: 148 passed, one optional Spark skip, 50 subtests passed.
Both local Python modules are checked
against their embedded browser source. JavaScript syntax also enters the dedicated CI.

Real local browser/Pyodide execution passed: clean default 1,000-customer/12-month
scenario; 100-customer/two-month/zero-billing-defect fixture with four distinct
posting findings over 400 invoices; billing/benchmark invariance; PT/EN labels;
JSON download and independent cent-level evidence/monthly checks; recovery to clean
journals after disabling the demo. Desktop/390px layouts were inspected, and monetary
cards were adjusted to prevent broken amounts on narrow screens. These are local
browser results, not hosted CI browser automation or production validation.

No balanced double-entry ledger, IFRS/ASC 606 recognition, FX/credits, live source
freshness/completeness, GL connector or platform-scale benchmark is implemented.
The baseline generator's postings derive from invoices, and the journal demo is
not a new accuracy benchmark. dbt Finance Lab and native Databricks stay separate.

## RevenueGuard learning path with executable examples — 2026-12-15

The Portuguese README now introduces the business problem and two independent
comparisons before technical details. The previous technical content is preserved
in docs/TECHNICAL_GUIDE.md, with local links adjusted. A standalone concept guide
adds a fictional analyst story, a three-record flow, eight selectable examples,
interpretation/next-action explanations and a 15-term glossary. The guide needs
no Python/CDN runtime; its tables use small precomputed, explicitly fictional data.

scripts/check_guide_examples.py creates seven source CSVs in a temporary directory,
calls the real reconcile_all API and compares eight outcomes with independent
financial expectations: clean, underbilling with matching journal, missing posting,
under/overposting, wrong month, compensating errors and valid split postings.
It also reconciles the displayed item table with the control totals. Default mode
detects drift in the published JSON; --write regenerates it only after review.
All eight examples passed locally and enter the dedicated CI. This is executable
educational evidence, not a new accuracy, financial-recovery or performance metric.

The existing 43 RevenueGuard tests passed again. Portfolio HTML passed with nine
cards, 430 translated elements, 13 anchors and 28 local resources. Main sandbox
and guide JavaScript syntax and README/technical-guide local links passed.
Local browser checks passed for all eight case controls, correct independent
control states, evidence disclosure, keyboard activation, case deep links, glossary
navigation, missing-data error display/recovery and mobile page containment.
Desktop and 390px layouts were inspected. The example navigation's hash-change
handling was corrected during browser verification. Existing engine formulas,
input contracts, simulation and journal controls were not changed.
