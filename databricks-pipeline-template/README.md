# Finance Evolution Lab · Native Databricks Pipeline

**Financial pipeline engineering with versioned Genie Code maintenance skills.**
This synthetic-data template combines Bronze/Silver/Gold processing with reusable
guidance for the next professional to evolve business rules and maintain code.
It uses native Python/PySpark patterns, without dbt.

## Start with the story: from numbers to decisions

Clara knows FP&A. Rafael knows data. A cost variance brings them together; a
convincing but incorrect AI suggestion teaches them to demand evidence. With
practice, reviewed skills and explicit guardrails, they explore an integrated
analyst role while business and data specialists deepen the shared knowledge.

![Four illustrated acts in a fictional finance team's learning journey](assets/finance-journey.svg)

**[Read the illustrated story and learning journey (PT-BR)](docs/FINANCE_EVOLUTION_STORY.md)**
— four acts, an illustrative timeline, a conceptual learning curve, changing roles
and practical competency gates. This is an independent fictional scenario, not an
employer implementation or a measured organizational outcome. The time ranges
are planning examples, not promises of proficiency or access.

The existing `databricks-pipeline-template` directory and runnable code paths are
preserved. The broader framing connects engineering artifacts to a proposed
financial operating model; it does not claim a deployed framework.

## Interface architecture and the integrated analyst

The proposed operating model combines business, FP&A and data skills in one
analyst, supported by Genie and by specialists who curate financial and data
engineering skills. Competency-based access and independent review of material
changes preserve accountability. Skills guide AI; platform and CI policies must
enforce boundaries.

```mermaid
flowchart LR
    A(["👤 Integrated analyst<br/>Business, FP&A and data"])
    A --> U[Power BI and analytical Genie - consumption]
    A --> D[Genie Code and notebooks - development]
    S(["👥 Business and data specialists"]) --> K[Versioned skills]
    K -. guides .-> D
    D --> R[Tests, reconciliation and independent review]
    R --> E[Authorized delivery workflow]
    E --> P[Native Bronze, Silver and Gold pipeline]
    P --> W[SQL Warehouse]
    W --> U
```

**Legend:** rounded capsules with 👤/👥 identify people or professional profiles;
rectangles identify tools, artifacts and process steps.

See the [interface, roles and guardrails architecture](docs/ARCHITECTURE_AND_ROLES.md)
for user/developer entry points, two specialist tracks, learning paths and the
distinction between guidance and executable controls. This diagram is a reference
design: remote interfaces, access policies and deployment gates are not deployed
or validated by the local demo.

## Engineering, data guardrails and FP&A knowledge

The repository now offers 16 focused skills: seven engineering, three data
guardrails, three FP&A, and three transversal implementation/maintenance/review
entry points. Each carries task-specific defaults, examples, checks and exceptions:

| Domain | Specialized skills |
| --- | --- |
| Engineering | Medallion; naming; project layout; PySpark/SQL; jobs/config; performance/cost; testing/observability |
| Data guardrails | Contracts and money precision; quality and access; replay and release |
| FP&A business knowledge | Planning and versions; variance and drivers; allocation and capacity |

Read the [skill catalog and evaluation cases](docs/SKILL_CATALOG.md) for the 16
entry points, bundled references, registration paths and the business-to-data
handover contract. Short `SKILL.md` files load detail only when needed. These are
knowledge assets, not newly deployed financial features or access controls. See the [versioned engineering standards](docs/ENGINEERING_STANDARDS.md)
and [example design plan](standards/example-plan.json). A local checker verifies
plan declarations and dependency safety; it does not deploy or prove runtime behavior.

## AI-assisted engineering and professional handover

Three transversal repository-owned skills support **Genie Code**, the Databricks coding
assistant. They capture the financial invariants, implementation entry points,
regression checks and evidence expected from a change:

| Skill | Purpose |
| --- | --- |
| [finance-business-rules](skills/finance-business-rules/SKILL.md) | Evolve financial rules with explicit contracts and reconciliation |
| [finance-pipeline-maintenance](skills/finance-pipeline-maintenance/SKILL.md) | Diagnose bugs and refactor without breaking versions, replay or totals |
| [finance-release-review](skills/finance-release-review/SKILL.md) | Review changes, test evidence and operational limits before delivery |

**The differentiator is maintainable engineering knowledge alongside code:** a
new professional can inspect the rules, ask Genie Code for a scoped change, and
review its tests and financial impact. Skills guide the assistant; executable
controls remain in the pipeline and its tests. Human review and the authorized
deployment workflow remain necessary.

See the [Genie Code onboarding and maintenance guide](docs/GENIE_CODE_HANDOVER.md)
for registration, example requests and validation steps. These are source skills,
not a deployed Genie integration: **workspace use has not been verified**. No
global installation or workspace registration is performed by this repository.
Genie Spaces for analytical questions are a separate capability.

## Verified local acceptance path

The dependency-free reference backend is SQLite, used to exercise ingestion
contracts and retries without cloud credentials. It is not a Delta emulator.

```bash
python databricks-pipeline-template/notebooks/cost_pipeline_bronze_silver_gold.py --csv databricks-pipeline-template/example.csv --database local-costs.db --batch-id example-1
# Repeat the same command: replay=true; Silver totals remain unchanged.
python -m pytest tests/test_pipeline_contract.py
```

Input fields are strings: source_system, transaction_id, updated_at (with timezone),
month (YYYY-MM-01), cost_center, category, vendor, currency and amount. Only BRL
is supported: no implicit currency conversion. Amounts have at most 16 integer
digits and two decimal places; local current facts use integer cents and the Spark
adapter uses Decimal(18,2). Negative credit entries are retained.

The transaction key is source_system × transaction_id. Distinct transactions with
the same month/category/vendor remain distinct. Highest UTC updated_at wins;
identical versions are duplicates; older versions are retained as superseded.
Conflicting payloads at the same version quarantine that transaction in the input.
A collision against persisted Silver fails the local transaction.

Every input row has a disposition and original record. Counts and known monetary
amounts reconcile across accepted, rejected, duplicate and superseded records.
Malformed monetary values and unsupported currencies remain explicit and are
counted as unknown BRL amounts, excluded from all BRL sums. No currency conversion
or complete monetary reconciliation is claimed for those rows. Stored lineage
includes batch ID and source row. Reusing a batch ID with changed input fails.
SQLite raw/audit/current-fact writes are atomic. Replaying or receiving an older
version does not duplicate or roll back current facts. Deletions are not modeled.

## Spark/Delta adapter boundary

The script also provides explicit JDBC ingestion, UTC and typed transformations,
rejected/discarded snapshots, Silver MERGE and reconciled monthly Gold totals.
Spark workers use the same pure row validator as local tests. The Spark job must
have access to the adjacent pipeline_contract.py file.

- JDBC url and driver must be configured; inject secrets privately.
- Bronze creates load_date, source table, ingestion time and batch ID. For retries,
  use the same Delta txnAppId/txnVersion for the same immutable source batch.
  A different source/table needs its own stable app ID; versions must increase for
  new batches. Never reuse a transaction version for changed input. Source
  extraction must use a consistent snapshot; this adapter does not create one.
- Silver uses the business transaction key and newest version. Quarantine and
  Gold are full snapshots. Delta writes across tables are not one atomic commit;
  a failed run must be retried before publishing its outputs to consumers.
- Cloud scale, scheduling, authentication, access policy and performance are not
  validated by local SQLite tests. No hosted Databricks workspace execution is claimed. Local open-source Delta
  integration runs separately from the Spark transformation test.

With Java 17 and the optional requirements installed:
`RUN_SPARK_TESTS=1 python -m pytest tests/test_pipeline_spark.py` (set the environment
variable using your shell). GitHub Actions defines this check on Linux.

### Data Reliability quality gate

[![Data Reliability](https://github.com/denisisikawa/business-science-lab/actions/workflows/data-reliability.yml/badge.svg)](https://github.com/denisisikawa/business-science-lab/actions/workflows/data-reliability.yml)

CI exercises SQLite replay, raw-row disposition and exact cent reconciliation;
checks Spark against the reference per transaction and monetary disposition; and
validates declared engineering policy against unsafe plans. The Spark report exposes
known BRL cents by disposition and counts unknown amounts separately. Required tests
cannot silently skip. Each run publishes a test summary and retains JUnit evidence
for 14 days. The Delta job also exports aggregate synthetic financial evidence
(`delta-quality.json`, schema 1.0.0) and renders the actual reconciliation, Gold
publication and blocked-release reason in the Actions summary; no source rows or
transaction IDs are exported. The job uses the last verified direct dependency versions and a timeout.
A separate OSS Delta integration job exercises local transaction-log writes,
MERGE, replay, revision, quarantine, and Silver/Gold publication gates. This does
not prove cloud availability, JDBC extraction, concurrent writers, or production SLAs.

The [versioned v1 financial contract](standards/financial-cost-contract.v1.json)
records required fields, grain, money type, and compatibility policy. Missing or
ambiguous headers and non-string Spark contract inputs fail before transformation;
JDBC extraction explicitly casts the source fields to strings. A persisted Silver
key with conflicting Bronze history blocks release; the previous Gold remains
unchanged if the caller stops on the error. Corrections require explicit review.

To reproduce local Delta integration (Java 17, Maven dependency access):

```bash
python -m pip install -r databricks-pipeline-template/requirements-delta.txt
RUN_DELTA_TESTS=1 python -m pytest tests/test_pipeline_delta.py -ra
```

### Operational release policy

Use `release_delta_snapshot` for a controlled Gold release, not the low-level
adapters directly. Pass an explicit `ReleasePolicy` with snapshot age in seconds,
minimum accepted rows, maximum rejection basis points (100 = 1%) and maximum
unknown amount rows. No universal business SLA is assumed. A rejected policy
raises `ReleaseBlocked` with structured decision evidence before writing Silver,
quarantine or Gold. Invalid or unreconciled reports fail closed.
The Delta integration verifies a stale snapshot leaves existing table versions
unchanged and a permitted snapshot retains correct Gold values.

Freshness measures the caller-provided UTC extraction completion timestamp, not
transaction age. It is not automatically attested and the caller must bind it
to the immutable Bronze snapshot and serialize writers; concurrent publication,
external scheduler enforcement, notifications and cross-table atomicity remain
out of scope. Low-level adapter functions do not require a release policy.

Compatibility reference: [Delta Lake release matrix](https://docs.delta.io/releases/).

References: [Delta idempotent writes](https://docs.delta.io/delta-batch/) and
[MERGE semantics](https://docs.delta.io/delta-update/).

A reusable Bronze/Silver/Gold pipeline template for financial cost data consolidation and reporting.

## Problem

Cost data from multiple sources must be ingested, cleansed, and transformed into a trusted analytics layer before FP&A can reliably report on it.

## Value delivered

- illustrates a structured Delta Lake pipeline approach for finance data
- demonstrates schema conformance, duplicate handling, and business-ready aggregates
- includes example management reporting outputs for cost analysis

## What it includes

- Bronze ingestion pattern for raw source data
- Silver transformation and standardization
- Gold layer aggregates suitable for FP&A reporting
- synthetic CSV and dependency-free local acceptance backend
- reconciled monthly Gold aggregates in the Spark adapter

## Stack

- Databricks
- PySpark
- Delta Lake
- Python

## Run locally

This code is designed as a notebook-style template and can be explored in Databricks or by reading the Python script.

Open the notebook:

- `databricks-pipeline-template/notebooks/cost_pipeline_bronze_silver_gold.ipynb`

## Notes

- The notebook presents reusable pipeline architecture without proprietary data.
- Use `pyspark` only if you want to run the pipeline template locally outside Databricks.

## Data confidentiality

This project is intentionally synthetic. **No real Bradesco data is included or published.** The code focuses on patterns and architecture rather than proprietary data.
