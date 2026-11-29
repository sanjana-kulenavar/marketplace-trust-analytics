# marketplace-trust-analytics

[![CI](https://github.com/sanjana-kulenavar/marketplace-trust-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/sanjana-kulenavar/marketplace-trust-analytics/actions/workflows/ci.yml)
[![scheduled report](https://github.com/sanjana-kulenavar/marketplace-trust-analytics/actions/workflows/schedule.yml/badge.svg)](https://github.com/sanjana-kulenavar/marketplace-trust-analytics/actions/workflows/schedule.yml)

**A small, working trust & safety analytics model for online marketplaces, built with synthetic data and free tools.**

Every day, marketplace trust teams receive reports about scam, counterfeit and prohibited listings. Before anyone can act on those reports, someone has to **collect the events, turn them into listing-level signals, check the data and publish models the trust team can rely on**. This project does that end to end, on a generated marketplace that behaves like a second-hand fashion platform.

1. **Generates** a marketplace: members, listings, orders, trust reports and moderation actions.
2. **Lands** the raw events in DuckDB, with the same shape as an ingestion landing zone.
3. **Cleans** five source tables in dbt staging and **drops PII** at the boundary.
4. **Builds** reusable listing-level trust features: report counts by reason, moderation outcomes, SLA hours and a risk score.
5. **Publishes** a star schema: `dim_members`, `dim_listings`, `fct_listing_trust`, plus a daily operational fact.
6. **Tests** 97 data rules, including business rules and a privacy guard that blocks PII from reaching a mart.
7. **Reports** the result as a dashboard and a generated Markdown/JSON scorecard.

---

## Key findings

These numbers are written automatically by the pipeline after every run. Nothing in this block is typed by hand.

<!-- FINDINGS:START -->
- **Incoming work:** 280.29 reports per 1,000 new listings over the last 30 days (+110.99 reports/1k vs the previous 30 days).
- **Moderation response:** 67.99% of reports ended in a meaningful action, with a median of 37.43 hours from report to first action (+4.80 pp vs the previous window).
- **Outcome:** 2.75% of listings created in the window were eventually removed (+0.42 pp vs the previous window). Removal rate is a cohort metric, not same-day removals divided by same-day listings.
- **Where risk concentrates:** `bags_accessories` has the highest 90-day removal rate at 8.08%, and **counterfeit** is the most common report reason (306 reports).
- **Backlog:** 106 reports from the last 30 days were still open at the data cut-off, and 1.38% of new listings scored high risk (70+).

_Generated from the dbt marts at the latest build; data as of 2026-11-28. All figures are synthetic._
<!-- FINDINGS:END -->

---

## How it works (architecture in plain words)

Think of it as an assembly line. Each station does one job and hands its output to the next.

```
  ┌──────────────┐   ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
  │ 1. GENERATE  │──▶│ 2. LAND      │──▶│ 3. CLEAN     │──▶│ 4. FEATURE   │
  │ marketplace  │   │ DuckDB raw   │   │ dbt staging  │   │ listing-level│
  │ events       │   │ tables       │   │ + drop PII   │   │ trust signals│
  └──────────────┘   └──────────────┘   └──────────────┘   └──────┬───────┘
                                                                  │
        ┌─────────────────────────────┬───────────────────────────┘
        ▼                             ▼
  ┌──────────────┐              ┌──────────────┐
  │ 5. MODEL     │─────────────▶│ 6. TEST      │
  │ dims, facts  │              │ 97 checks    │
  │ and marts    │              │ + PII guard  │
  └──────┬───────┘              └──────┬───────┘
         │                             │
         └──────────────┬──────────────┘
                        ▼
                 ┌──────────────┐
                 │ 7. REPORT    │──▶ dashboard
                 │ MD + JSON    │──▶ scorecard
                 └──────────────┘
```

### The stations, one by one

| # | Station | What it does, simply | Code |
|---|---|---|---|
| 1 | **Generate** | Creates a deterministic marketplace with realistic report patterns: luxury bags and electronics attract more reports, counterfeit reports cluster on high-end brands, and some reports sit in the backlog. | `scripts/generate_data.py` |
| 2 | **Land** | Writes five raw tables to DuckDB. Raw PII exists here on purpose, so the boundary is visible and testable. | `data/marketplace_trust.duckdb` |
| 3 | **Clean** | Renames, casts and normalises each source in its own staging view. No business logic, no cross-source joins, and `stg_members` deliberately does not select email or phone. | `dbt_project/models/staging/` |
| 4 | **Feature** | Aggregates reports and moderation actions to one row per listing. Computes report counts by reason, outcomes, SLA hours and a transparent risk score once, so facts and dimensions reuse the same definitions. | `dbt_project/models/intermediate/int_listing_trust_signals.sql` |
| 5 | **Model** | Publishes conformed dimensions, a listing-grain trust fact, a date-grain daily fact, and two reporting marts. Every model has a declared grain and a uniqueness test. | `dbt_project/models/marts/` |
| 6 | **Test** | Runs source-key tests, generic tests, singular business rules and a privacy guard. A failure stops the build before a dashboard consumer sees it. | `dbt_project/tests/`, YAML model files |
| 7 | **Report** | Writes the generated Markdown and JSON scorecard, and updates the *Key findings* block above. | `scripts/report.py` |
| 8 | **Dashboard** | A small Streamlit app with four tabs: overview, category risk, daily trend and listing explorer. It reads only published marts. | `dashboard/app.py` |

The whole line is driven by `make run` (or `make publish` to also commit and push the refreshed report). dbt documents the models and lineage; `make docs-serve` opens the docs UI.

### How the data looks inside

| Model | Layer | Grain | Why it exists |
|---|---|---|---|
| `stg_members` | staging | one row per member | typed, PII-free member attributes |
| `stg_listings` | staging | one row per listing | typed listing attributes + price band |
| `stg_orders` | staging | one row per order | typed checkout facts + total reconciliation |
| `stg_trust_reports` | staging | one row per report | normalised report reason/source/status |
| `stg_moderation_actions` | staging | one row per action | normalised action type and policy |
| `int_listing_trust_signals` | intermediate | one row per listing | report counts, outcomes, SLA, risk score |
| `dim_members` | mart | one row per member | seller history + risk tier |
| `dim_listings` | mart | one row per listing | listing + seller attributes |
| `fct_listing_trust` | mart | one row per listing | the trust fact for triage and features |
| `fct_trust_daily` | mart | one row per date | operational trends + 28-day rolling rates |
| `mart_category_risk` | mart | one row per category | 90-day risk prioritisation |
| `mart_trust_scorecard` | mart | one row per as-of date | 30-day KPI summary for humans/agents |

The design is deliberately layered:

- **Staging** does one job: rename, cast, normalise and remove PII.
- **Intermediate** is the reusable trust feature layer.
- **Marts** are the published, documented, tested tables. The dashboard and report read only these.

A new source — for example, account-security events — would add one staging model, one intermediate feature model if needed, and then join into the same dimensions or a new fact. The published interface stays stable.

### The risk score, simply

The listing risk score is a transparent 0–100 heuristic:

```text
counterfeit report   +40
scam report          +35
prohibited report    +25
offensive report     +10
every report          +5
listing removed      +20
capped at 100
```

Bands: `high` ≥ 70, `medium` 40–69, `low` 1–39, `none` 0. It is a prioritisation signal, not a validated fraud model, and it deliberately uses no sensitive member attributes.

### The quality rules in one glance

| Group | What it catches | Where |
|---|---|---|
| Source keys | duplicate or null primary keys at the raw boundary | `models/staging/_sources.yml` |
| Generic tests | duplicate keys, orphaned foreign keys, renamed enum values, null-heavy joins | model YAML files |
| Business rules | removed listing without a removal action; action before its report; reason buckets that do not add up; order totals that do not reconcile | `dbt_project/tests/` |
| Range checks | negative counts, risk score outside 0–100, rates outside 0–100 | `dbt_project/tests/` |
| Privacy guard | email, phone, address, IP or date-of-birth columns reaching a mart | `assert_no_pii_in_marts.sql` |

`dbt build` runs the models and all tests. A failed test stops the build.

---

## Run it yourself

You need Python 3.12 and [uv](https://docs.astral.sh/uv/). No cloud account, credentials or external data download.

```bash
make setup      # create .venv and install dbt-duckdb, pandas, streamlit
make run        # generate data, run dbt build + 97 tests, write the report
make publish    # same, then commit and push the refreshed report
make dashboard  # open the Streamlit dashboard
make docs-serve # open the dbt docs + lineage UI
```

Single stations can be run on their own:

```bash
make data        # regenerate the synthetic marketplace
make build       # dbt build: models + tests
make test        # dbt test only
make report      # write reports/trust_scorecard.{md,json} and refresh README
make docs        # generate the dbt docs catalog
make clean       # remove the local warehouse and dbt artefacts
```

Without `uv`:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/generate_data.py
cd dbt_project && dbt build --profiles-dir .
cd .. && python scripts/report.py
streamlit run dashboard/app.py
```

---

## Automation

There are two ways to run the pipeline without doing each step by hand.

**On demand.** One command runs the pipeline; a second command also publishes the
result:

```bash
make run       # generate → dbt build + tests → report
make publish   # the above, then commit README + report and push
```

`make publish` is safe to run repeatedly. It only creates a commit when the
generated report or README actually changed.

**On a schedule.** `.github/workflows/schedule.yml` runs every day at 02:30 UTC
(and can be started manually from the Actions tab). It:

1. generates the synthetic marketplace;
2. runs `dbt build`, including all 97 data tests;
3. writes `reports/trust_scorecard.md` and `.json` and refreshes the README
   findings;
4. uploads the report as a workflow artifact;
5. commits and pushes the refreshed report when it changed.

The generated Markdown/JSON scorecard is therefore versioned in Git. The DuckDB
warehouse and dbt artefacts are not; they are rebuilt on every run.

---

## What's in the folders

```text
scripts/
  generate_data.py      deterministic synthetic marketplace
  report.py             MD + JSON scorecard, updates the README findings
dashboard/
  app.py                Streamlit app over the marts
dbt_project/
  models/staging/       clean sources, drop PII
  models/intermediate/  reusable trust features
  models/marts/         dimensions, facts and reporting marts
  tests/                business-rule and privacy tests
  macros/               schema naming
docs/
  MODELING.md           star schema, grain and modelling choices
  METRICS.md            metric definitions and caveats
  DATA_QUALITY.md       test strategy, freshness and failure semantics
  PRIVACY.md            PII boundary and GDPR-oriented design
reports/                generated scorecard (committed after each run)
data/                   local DuckDB warehouse (gitignored)
```

The raw data and database are rebuilt on every run and are not kept in the
repository. The published scorecard is committed so its history is reviewable.

---

## Design choices

- **Listing grain for the trust fact.** A moderator triages listings, not reports. Reports and actions are one-to-many, so they are aggregated before they reach the fact; that avoids fan-out and gives one row per triage unit.
- **Cohort rates vs operational volume.** Removal rate answers “what share of listings created in this window were eventually removed?”. Removal workload answers “how many removals happened on this day?”. Mixing them can produce a rate above 100%, so the daily fact publishes both.
- **Tests as a published contract.** The important guarantees are executable: removal consistency, report-to-action ordering, reason reconciliation, order totals and the PII boundary.
- **PII stops at staging.** Raw contains synthetic email and phone on purpose. Staging drops them, and a test fails the build if a PII-shaped column reaches a mart.
- **DuckDB for reproducibility.** The whole project runs locally with one file, no warehouse credentials and no network dependency.

---

## Further reading

- [docs/MODELING.md](docs/MODELING.md): facts, dimensions, grain and how the model extends to adjacent trust domains.
- [docs/METRICS.md](docs/METRICS.md): metric definitions, the risk score, and how to read a change.
- [docs/DATA_QUALITY.md](docs/DATA_QUALITY.md): test layers, failure semantics and the production freshness plan.
- [docs/PRIVACY.md](docs/PRIVACY.md): the PII boundary, the privacy test and GDPR-oriented design choices.

## Data and limitations

- All data is synthetic. There are no real members, listings or reports, and the project is not affiliated with any marketplace.
- The risk score is a heuristic baseline, not a trained model. A real fraud model would be a separate, governed artifact.
- The project runs on a single DuckDB file. It shows the modelling and quality design, not warehouse clustering, incremental models or role-based access control.
- The generator is simplified: no returns, no multi-quantity orders, no post-sale reports and no slowly changing dimensions.
- There is no orchestration service. The `Makefile` and CI run the same sequence; a production deployment would add Airflow or Dagster, source freshness and data contracts.

Code licence: MIT.
