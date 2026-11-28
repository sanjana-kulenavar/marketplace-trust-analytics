# Mapping to the Vinted Analytics Engineer (Protect & Support) JD

This is a portfolio project, not a claim of Vinted experience. The table maps each
relevant part of the job description to something concrete in the repository.

## Responsibilities

| JD responsibility | Evidence in this project |
|---|---|
| Build and maintain dbt models for Trust, Security and Frontend | Trust domain modelled end to end: 12 dbt models, 97 tests. The same staging → intermediate → mart pattern is documented for Security and Frontend in `docs/MODELING.md`. |
| Follow dimensional modelling and naming conventions | Conformed `dim_members` and `dim_listings`; listing- and date-grain facts; `stg_`/`int_`/`dim_`/`fct_`/`mart_` prefixes; grain table in `docs/MODELING.md`. |
| Model new data sources as backend services replace the legacy core | Staging is one model per source, with no cross-source joins. Adding a source is a contained change; the marts keep their contract. |
| Turn complex product data into models people and AI agents can use with confidence | `mart_trust_scorecard` is one row with explicit definitions; `reports/trust_scorecard.json` is machine-readable; every model and key column has a dbt description; ratios state their cohort. |
| Monitor data quality and freshness, fix issues | 97 tests: source keys, generic tests, business rules, privacy guard. Freshness design is documented in `docs/DATA_QUALITY.md`; it is not faked in local DuckDB. |
| Write tests and documentation for tables you ship | YAML descriptions/tests, singular SQL tests, dbt docs, README, five supporting docs. |
| Work with Decision Scientists and engineering teams to understand data needs | The trust feature layer exposes the signals a scientist or moderator needs (report counts by reason, removal outcome, SLA, risk score) at a stable listing grain. |
| Help Data Scientists create features for ML | `int_listing_trust_signals` is a feature-ready model; no PII; the risk score is documented as a baseline, not a model. |
| Code review, giving and receiving | Small commits, CI on every push/PR, SQL style consistent across models, definitions documented rather than implicit. |
| Estimate work and keep dependents up to date | The project is scoped small: one domain, one local warehouse, one dashboard. Limitations and next steps are explicit in the README. |

## Requirements

| JD requirement | Evidence |
|---|---|
| SQL proficiency: joins, window functions, CTEs | CTE-heavy staging/intermediate models; 28-day rolling windows in `fct_trust_daily`; `quantile_cont`/`median`; `filter` aggregates; multi-source joins. |
| Dimensional modelling basics (facts, dimensions, grain) | Two facts at declared grains, two conformed dimensions, a documented grain table, and a cohort-vs-operational metric discussion. |
| Git and pull requests | Git repository with conventional commit history; GitHub Actions workflow. |
| Care about data quality, ask when a number looks off | Reconciliation tests (report buckets, order totals), range tests, and metric caveats in `docs/METRICS.md`. |
| Comfortable with sensitive data and privacy | Raw-only PII, staging drop, executable privacy test, `docs/PRIVACY.md`. |
| Interest in online safety, fraud, trust and security | The domain model is entirely trust & safety: counterfeit, scam, prohibited listing, moderation outcome, seller risk. |
| Break a larger problem into smaller pieces and explain it in writing | The README walks from question → architecture → model → metric → quality → privacy; each layer has a doc. |
| Learn quickly, ask for feedback | The project documents trade-offs and what would change in production rather than presenting the demo as finished. |
| Excellent written English | README and docs are written for a reviewer who has five minutes. |

## Advantages

| Advantage | Status |
|---|---|
| dbt basics: models, tests, refs | Implemented throughout. |
| Airflow or similar orchestration | **Not implemented.** The `Makefile` and CI run the same sequence; `docs/MODELING.md` and the README describe where a DAG would sit. I chose depth in dbt/data quality over a shallow Airflow wrapper. |
| GDPR / privacy knowledge | `docs/PRIVACY.md` maps the design to minimisation, purpose limitation, retention and access control. |

## What I would add next

1. **Orchestration:** an Airflow or Dagster DAG with `dbt source freshness` →
   `dbt build` → exposure refresh, plus alerting.
2. **Source contracts and freshness:** `loaded_at` fields, freshness thresholds,
   schema-change detection.
3. **Incremental facts:** partition by `created_date`, merge on the natural key,
   and add late-arriving report handling.
4. **Security domain:** `stg_security_events` → `int_member_security_signals` →
   member-grain risk fact, reusing `dim_members`.
5. **Frontend domain:** experiment exposures and a fact at experiment × member
   grain, with a date dimension.
6. **Semantic layer / agent access:** dbt metrics or a governed semantic layer so
   an agent queries named metrics instead of raw tables.
7. **Privacy hardening:** column-level security, masking, retention jobs and a
   DPIA for a production trust dataset.
