# Vinted Trust Analytics

[![CI](https://github.com/sanjana-kulenavar/vinted-trust-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/sanjana-kulenavar/vinted-trust-analytics/actions/workflows/ci.yml)

A small, runnable analytics-engineering project for a marketplace **trust & safety** team:
how do you turn listing reports and moderation actions into trustworthy, documented
data models that a trust team — and an automated consumer — can act on?

This project was built around the **Vinted Analytics Engineer, Protect & Support**
job description. It focuses on the **Trust** domain: scam, counterfeit and
prohibited listings, moderation outcomes, and category-level risk.

> **Synthetic data.** This is an independent portfolio project, not affiliated with
> Vinted. All members, listings and reports are generated locally; no real user data
> is used.

---

## The question it answers

> *Where is listing fraud concentrated, how quickly does moderation respond, and
> which listings or sellers should the trust team look at first?*

The project turns raw marketplace events into:

- **`fct_listing_trust`** — one row per listing, with report counts by reason,
  moderation outcomes, SLA hours and a transparent risk score.
- **`fct_trust_daily`** — one row per day, with operational volume and 28-day
  rolling rates.
- **`dim_members` / `dim_listings`** — conformed dimensions with seller and
  listing attributes.
- **`mart_category_risk`** — category-level prioritisation for the trust team.
- **`mart_trust_scorecard`** — a one-row, agent-friendly 30-day scorecard with
  previous-period comparisons.

A small Streamlit dashboard and a generated Markdown/JSON report sit on top of the
same marts. There is no separate “reporting logic” to drift from the definitions.

---

## Quickstart

Requirements: Python 3.12 and [uv](https://docs.astral.sh/uv/) (or plain `venv`/`pip`).

```bash
make setup      # create .venv and install dbt-duckdb, pandas, streamlit
make all        # generate synthetic data, run dbt build + 97 tests, write report
make dashboard  # open the Streamlit dashboard
```

`make all` is the whole pipeline:

```text
scripts/generate_data.py  ->  data/vinted_trust.duckdb (raw schema)
        ->  dbt staging views
        ->  dbt intermediate feature model
        ->  dbt marts (dims, facts, scorecard)
        ->  reports/trust_scorecard.md + .json
```

Useful individual commands:

```bash
make data        # regenerate raw data (deterministic seed 42)
make build       # dbt build: models + 97 data tests
make test        # dbt test only
make report      # write reports/trust_scorecard.{md,json}
make docs        # generate the dbt docs catalog
make docs-serve  # serve the dbt docs + lineage UI (default http://localhost:8082)
make docs-serve DOCS_PORT=8083  # use another port if 8082 is busy
make clean       # remove local warehouse and dbt artefacts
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

## What is in the sample data

The generator is deterministic (`seed = 42`, as-of `2026-11-28`) and produces a
small marketplace that is realistic enough to model:

| Table | Rows | What it represents |
|---|---:|---|
| `raw.members` | 2,500 | marketplace members, with synthetic email/phone PII in raw only |
| `raw.listings` | 9,000 | fashion and lifestyle listings across 10 categories |
| `raw.orders` | 4,607 | completed checkouts for sold listings |
| `raw.trust_reports` | 1,497 | member, automated and partner reports |
| `raw.moderation_actions` | 814 | moderator decisions, including dismissals |

The data intentionally contains the patterns a trust team cares about: luxury
bags and electronics are reported more often, counterfeit reports cluster on
high-end brands, and some reports sit in the backlog without an action.

---

## Architecture

```mermaid
flowchart LR
    G["Synthetic generator<br/>scripts/generate_data.py"] --> R[("DuckDB<br/>raw schema")]
    R --> S["dbt staging<br/>stg_* views<br/>clean + drop PII"]
    S --> I["dbt intermediate<br/>int_listing_trust_signals<br/>report/action features"]
    I --> D["Dimensions<br/>dim_members<br/>dim_listings"]
    I --> F["Facts<br/>fct_listing_trust<br/>fct_trust_daily"]
    D --> F
    F --> M["Marts<br/>mart_category_risk<br/>mart_trust_scorecard"]
    M --> APP["Streamlit dashboard"]
    M --> REP["Markdown + JSON<br/>scorecard"]
```

The design is deliberately layered:

- **Staging** does one job: rename, cast, normalise, and **remove PII**. It has no
  business logic and no joins to other sources.
- **Intermediate** is the reusable trust feature layer. Report and action
  aggregation, SLA hours and the risk score live here once.
- **Marts** are the published, documented, tested tables. They are the only
  layer the dashboard and report read from.

A new data source (for example, an account-security event service) would add one
staging model, one intermediate feature model if needed, and then join into the
same dimensions or a new fact. The published interface stays stable.

---

## Data model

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

The full modelling rationale — why the fact is at listing grain, how the daily
fact differs, and what would change in production — is in
[`docs/MODELING.md`](docs/MODELING.md).

---

## Key metrics

| Metric | Definition | Notes |
|---|---|---|
| Reports per 1,000 listings | reports filed ÷ listings created × 1,000 | comparable across days and categories |
| Action rate | reports ending in a meaningful action ÷ reports filed | dismissals are not actions |
| Removal rate | listings removed ÷ listings created | **cohort** metric, not same-day volume |
| Median hours to action | median(first action − first report) | dismissals do not stop the SLA clock |
| Counterfeit share | counterfeit reports ÷ all reports | useful for brand/category triage |
| Risk score | 0–100 heuristic from report reasons + removal | transparent, testable, **not** a production ML model |
| High-risk listing share | listings with risk score ≥ 70 ÷ listings created | prioritisation signal |

The risk score is intentionally simple:

```text
counterfeit report   +40
scam report          +35
prohibited report    +25
offensive report     +10
every report          +5
listing removed      +20
capped at 100
```

Bands: `high` ≥ 70, `medium` 40–69, `low` 1–39, `none` 0. Full definitions and
caveats are in [`docs/METRICS.md`](docs/METRICS.md).

---

## Data quality

`dbt build` runs **97 data tests** across 12 models. The test suite has four layers:

1. **Source tests** — primary keys are unique and non-null at the raw boundary.
2. **Generic tests** — `unique`, `not_null`, `relationships`, `accepted_values`
   on every published model.
3. **Business-rule tests** — singular SQL tests for things a schema test cannot
   express:
   - a listing is removed **iff** a `remove_listing` action exists;
   - a removed listing is not also counted as sold;
   - moderation never happens before the triggering report;
   - report reason buckets add up to the total report count;
   - order totals reconcile to item + shipping + protection fee;
   - rates stay between 0 and 100;
   - no trust count or SLA duration is negative.
4. **Privacy guard** — `assert_no_pii_in_marts` scans
   `information_schema.columns` and fails the build if an email, phone, address,
   IP or date-of-birth column reaches the `marts` schema.

The quality strategy, failure semantics, and production freshness plan are in
[`docs/DATA_QUALITY.md`](docs/DATA_QUALITY.md).

---

## Privacy and sensitive data

- All data is synthetic. Emails use the reserved `.test` domain.
- `raw.members` contains fake email and phone columns on purpose: the project
  demonstrates that PII is **dropped in staging**, not accidentally carried into
  a mart.
- The privacy test makes that guarantee executable: if a PII-shaped column reaches
  a mart, CI fails.
- The dashboard and report only read marts; they expose no member identifiers.
- Production additions would include column-level access control, masking,
  retention rules and a DPIA. See [`docs/PRIVACY.md`](docs/PRIVACY.md).

---

## How this maps to the Vinted job description

| Job-description theme | Where it shows up |
|---|---|
| Build and maintain dbt models for Trust, Security, Frontend | Trust domain modelled in depth; the same staging → intermediate → mart pattern extends to Security/Frontend |
| Dimensional modelling and naming conventions | `dim_*`, `fct_*`, `mart_*`, documented grain; see `docs/MODELING.md` |
| Model new data sources as backend services replace legacy | staging isolates raw schemas; adding a source is a small, contained change |
| Turn complex product data into models humans and AI agents can use | one-row scorecard, JSON output, explicit metric definitions, documented grain |
| Monitor data quality and freshness, fix issues | 97 tests, privacy guard, reconciliation tests; freshness plan documented |
| Write tests and documentation | YAML model/column docs, dbt docs site, README, `docs/` |
| Work with Decision Scientists and engineers | reusable trust feature layer (`int_listing_trust_signals`) with report counts and risk signals |
| Help Data Scientists build fraud features | listing-level features available at a stable grain, with no PII |
| Complex SQL: joins, CTEs, window functions | CTE-heavy models; 28-day rolling windows in `fct_trust_daily` |
| Git and pull requests | small commits, CI workflow, conventional commit messages |
| Handle sensitive data and privacy seriously | PII dropped in staging + executable privacy test + privacy doc |
| Interest in trust, fraud and online safety | the entire domain model: counterfeit, scam, prohibited listings, moderation |
| dbt basics (models, tests, refs) | dbt Core project with sources, refs, generic/singular tests |
| Airflow or orchestration (advantage) | not included; `Makefile` + CI orchestrate the same steps, with the production path documented |

A more detailed mapping is in [`docs/JD_MAPPING.md`](docs/JD_MAPPING.md).

---

## Results from the sample run

From the generated data (`reports/trust_scorecard.md`):

- **280 reports per 1,000 listings** in the last 30 days (169 in the previous 30).
- **68% of reports end in a meaningful action**.
- **Median time from report to action: 37 hours**.
- **Bags & accessories** are the highest removal-risk category in the 90-day view,
  followed by electronics and shoes.
- **1.5% of all listings** are high-risk (score ≥ 70).

These are properties of a synthetic generator, not claims about Vinted. The point
is that the numbers are **reproducible, tested and defined in one place**.

---

## How to explain it in an interview

**60 seconds:** “I built a small trust & safety analytics model for a marketplace.
A generator lands synthetic members, listings, reports and moderation actions in
DuckDB. dbt turns them into staging views, a listing-level trust feature model,
two dimensions, a listing fact, a daily fact, and two reporting marts. The facts
have a documented grain and are tested — 97 tests including business rules like
‘a listing is removed iff a removal action exists’ and a privacy guard that fails
if PII reaches a mart. The dashboard and an agent-readable JSON scorecard read the
same marts, so metric definitions cannot drift.”

**Likely follow-ups:**

- *Why listing grain for the fact?* Reports and actions are attributes of a
  listing; the listing is the unit a moderator triages. Daily aggregates are a
  separate fact with a different grain.
- *Why is removal rate a cohort metric?* If you divide removals by listings created
  on the same day, backlog removals can exceed 100%. Cohort rates answer “what
  share of this cohort was removed?”; action-date counts answer “how much work did
  we do?” I model both.
- *Why not a real fraud model?* The brief is analytics engineering: trustworthy,
  documented features and models. A model would be a separate, governed artifact;
  the risk score is a transparent baseline a data scientist can improve.
- *What would you do next?* Add source freshness and data contracts, incremental
  fact models, an Airflow/Dagster DAG, exposures in dbt, column-level security, and
  a proper semantic layer for agent access.

---

## Repository structure

```text
vinted-trust-analytics/
├── Makefile
├── requirements.txt
├── .github/workflows/ci.yml
├── scripts/
│   ├── generate_data.py        deterministic synthetic marketplace
│   └── report.py               Markdown + JSON scorecard from the marts
├── dashboard/
│   └── app.py                  Streamlit dashboard (marts only)
├── dbt_project/
│   ├── dbt_project.yml
│   ├── profiles.yml            local DuckDB profile, no credentials
│   ├── macros/
│   ├── models/
│   │   ├── staging/            clean + drop PII
│   │   ├── intermediate/       reusable trust features
│   │   └── marts/              dims, facts, reporting marts
│   └── tests/                  business-rule and privacy tests
├── docs/
│   ├── MODELING.md
│   ├── DATA_QUALITY.md
│   ├── METRICS.md
│   ├── PRIVACY.md
│   └── JD_MAPPING.md
└── reports/                    generated scorecard (gitignored)
```

---

## Limitations

- Single-machine DuckDB, not a warehouse. The SQL is standard enough to port, but
  warehouse-specific features (clustering, incremental models, RBAC) are not shown.
- The generator is synthetic and simplified: no returns, no multi-quantity orders,
  no post-sale reports, no SCD history.
- There is no orchestration service; the `Makefile` and CI run the same steps.
- The risk score is a heuristic, not a validated model.
- No source freshness check, because the local extract has no ingestion timestamp.
  The production design is documented instead.
