# Data quality

## Philosophy

The tests are not there to prove the synthetic generator is perfect. They are there
to make the **published contract** enforceable: if a future change breaks the grain,
the business rules, the privacy boundary or a metric’s range, the build fails before
a dashboard consumer sees it.

`dbt build` runs the models and all tests. A failed test stops the build.

## Test layers

### 1. Source tests

The raw boundary checks primary keys:

- `raw.members.member_id`
- `raw.listings.listing_id`
- `raw.orders.order_id`
- `raw.trust_reports.report_id`
- `raw.moderation_actions.action_id`

These are the cheapest possible signals that the extract is not duplicated. They
are declared in `models/staging/_sources.yml`.

### 2. Generic tests on staging and marts

Every staging and mart model has:

- `unique` + `not_null` on its primary key;
- `relationships` from foreign keys to the referenced dimension or staging model;
- `accepted_values` for categorical fields (status, reason, source, action type,
  risk band, seller risk tier, payment/delivery status);
- `not_null` on measures that must always exist.

This catches the common analytics-engineering failure modes: duplicate keys,
orphaned foreign keys, renamed enum values and null-heavy joins.

### 3. Business-rule tests

Singular SQL tests live in `dbt_project/tests/`. They return rows only when the
rule is violated.

| Test | Rule |
|---|---|
| `assert_removal_consistency` | A listing is removed **iff** a `remove_listing` action exists; a removed listing is not also sold. |
| `assert_action_after_report` | The first meaningful action cannot precede the first report. |
| `assert_report_counts_reconcile` | The reason buckets sum to `report_count`. |
| `assert_order_totals_reconcile` | `order_total = item + shipping + buyer protection fee` within one cent. |
| `assert_trust_measures_non_negative` | Report counts, action counts, risk score and SLA hours are non-negative; risk score ≤ 100. |
| `assert_daily_rates_in_range` | Removal rate, action rate and reports per 1,000 are within valid bounds. |

These are the tests that encode domain knowledge. A generic schema test cannot
express “a moderation action must follow its report” or “removed listings must not
also be sold”.

### 4. Privacy guard

`assert_no_pii_in_marts` queries `information_schema.columns` for PII-shaped
column names in the `marts` schema. If an email, phone, address, IP or date of
birth ever reaches a published table, the build fails.

This is deliberately a **test**, not a convention. It turns a privacy promise into
an executable check that runs in CI.

## What a failure means

| Failure | Likely cause | First place to look |
|---|---|---|
| `unique_*` | duplicate source extract or a bad join fan-out | the upstream `stg_` model and its join keys |
| `relationships_*` | orphaned key, late-arriving dimension, wrong join | the fact’s foreign key vs the dimension |
| `accepted_values_*` | a new status/reason from a source system | the staging normalisation and the downstream `case` logic |
| `assert_removal_consistency` | moderation and listing status disagree | `int_listing_trust_signals`, then the action mapping |
| `assert_report_counts_reconcile` | a new report reason was added without updating the bucket | `int_listing_trust_signals` |
| `assert_no_pii_in_marts` | a column was selected through staging by mistake | the `stg_` select list and the mart |

## Freshness

This demo does not configure dbt source freshness. The local extract is generated
on demand and has no ingestion timestamp. In production I would:

1. add `loaded_at_field` and `freshness` thresholds to each source;
2. run `dbt source freshness` before the models in the orchestrator;
3. alert on `warn`/`error` and block downstream publication on `error`;
4. add a data-contract check for schema changes at the source boundary.

The project shows the quality half and documents the freshness design rather than
pretending a local DuckDB file has meaningful ingestion SLAs. In a production
pipeline, freshness and quality are both published signals, not just tests.

## CI

`.github/workflows/ci.yml` runs on every push and pull request:

```text
python -m py_compile scripts/*.py dashboard/app.py
python scripts/generate_data.py
cd dbt_project && dbt build --profiles-dir .
python scripts/report.py
```

The generated scorecard is uploaded as an artifact. A failing test fails the
workflow.

`.github/workflows/schedule.yml` runs the same sequence every day at 02:30 UTC
and on manual dispatch. After a successful build it uploads the scorecard and,
if the report or README changed, commits both back to the branch. The auto-commit
is guarded by `git diff --cached --quiet`, so a no-op run does not create an empty
commit. The local equivalents are `make run` and `make publish`.

## Known gaps

- No snapshot/SCD tests, because `dim_members` is Type 1.
- No source freshness, as explained above.
- The generator is deterministic, so CI does not exercise late-arriving or
  duplicate data. I would add a small “dirty data” fixture and a staging
  deduplication test for a production ingestion path.
- No anomaly detection on metric drift; that would sit above dbt (Monte Carlo,
  elementary, or a scheduled reconciliation query).
