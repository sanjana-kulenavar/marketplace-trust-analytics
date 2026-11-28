# Modelling notes

## The shape of the model

```text
raw.members ─┐
raw.listings ─┼─> stg_* ─> int_listing_trust_signals ─┬─> dim_members
raw.orders ──┤                                        ├─> dim_listings
raw.reports ─┤                                        └─> fct_listing_trust
raw.actions ─┘                                                   │
                                                                 ├─> fct_trust_daily
                                                                 ├─> mart_category_risk
                                                                 └─> mart_trust_scorecard
```

`int_listing_trust_signals` is the hinge. It aggregates reports and moderation
actions to one row per listing and computes the trust features once. The
dimensions and facts reuse those definitions instead of each re-deriving report
counts in slightly different ways.

## Grain, stated explicitly

| Model | Grain | Primary key |
|---|---|---|
| `stg_trust_reports` | one report | `report_id` |
| `stg_moderation_actions` | one action | `action_id` |
| `int_listing_trust_signals` | one listing | `listing_id` |
| `dim_members` | one member | `member_id` |
| `dim_listings` | one listing | `listing_id` |
| `fct_listing_trust` | one listing | `listing_id` |
| `fct_trust_daily` | one calendar date | `metric_date` |
| `mart_category_risk` | one category | `category` |
| `mart_trust_scorecard` | one as-of date | `as_of_date` |

Every published model has a uniqueness test on its primary key.

## Why `fct_listing_trust` is at listing grain

A moderator triages **listings**, not reports. The questions the trust team asks
are listing-shaped:

- Which listings have the most reports?
- Was a counterfeit report acted on, and how quickly?
- Is this listing still active, sold or removed?
- Which seller owns it and what is their history?

Putting the fact at listing grain means one row per triage unit and no fan-out
when joining reports and actions. Reports and actions are one-to-many, so they are
aggregated in the intermediate layer before they reach the fact. If a downstream
consumer needs report-level detail, `stg_trust_reports` remains available and can
be exposed as its own fact or a drill-through table.

## Why there is a second fact

`fct_trust_daily` answers a different question: **how did operations change over
time?** It is a date-grain aggregate used for trends, not triage. Mixing it into
the listing fact would create a second grain and force every metric to state which
grain it uses.

The daily fact contains:

- additive counts: listings created, reports filed, reports actioned, removals;
- derived same-day rates: action rate, reports per 1,000 listings;
- 28-day rolling rates to smooth day-of-week noise;
- SLA summaries for actions that happened that day.

## Cohort rates vs operational volume

Two similar-sounding metrics are deliberately kept separate:

| Metric | Grain | Question |
|---|---|---|
| `listings_removed_cohort` | listing creation date | Of listings created that day, how many were eventually removed? |
| `listings_removed_by_action` | action date | How many listings did moderators remove that day? |

If you divide same-day removals by same-day listings created, a backlog day can
produce a removal rate above 100%. That is why **removal rate is a cohort metric**
and removal workload is a separate count. This distinction is documented in the
metric definitions and tested (rates stay between 0 and 100).

## Dimensions

`dim_members` is a Type 1 dimension: it holds the current seller risk tier and
lifetime history. In production I would add a Type 2 version if the business needed
to answer “what did we believe about this seller at the time of the report?”.
That requires valid-from/valid-to dates and a point-in-time join; it is out of
scope for a small demo.

`dim_listings` denormalises `seller_country` and `seller_risk_tier` for convenient
filtering. That is a deliberate trade-off: it makes the dashboard simpler, at the
cost of updating more rows if seller attributes change. In a warehouse, a view
over the dimensions or a BI-layer join would remove the duplication.

## Naming conventions

| Prefix | Meaning |
|---|---|
| `stg_` | cleaned source model, one per source table, no business logic |
| `int_` | reusable intermediate logic, not published to stakeholders |
| `dim_` | conformed dimension, one row per entity |
| `fct_` | fact at a declared grain |
| `mart_` | stakeholder-facing aggregate or scorecard |

All identifiers are snake_case, all timestamps are explicit about time zone at the
source boundary, and every model has a description in its YAML file.

## Extending to adjacent domains

The same pattern applies when the trust dataset is joined by account-security or
product-experiment data:

- **Security:** add `stg_security_events` (login failures, device changes, payment
  attempts), an `int_member_security_signals` feature model, and either a
  member-grain fact or a daily fact. Reuse `dim_members`.
- **Frontend:** add `stg_experiments` / `stg_frontend_events`, an
  `int_experiment_exposures` model, and a fact at experiment × user grain. Reuse
  `dim_members` and a date dimension.

The important part is not the number of models; it is that each domain has a clear
grain, conformed dimensions and a small published interface.

## Porting to a warehouse

The SQL uses CTEs, `date_diff`, `date_trunc`, `filter`, `median` and window
functions. DuckDB supports all of them; Snowflake and BigQuery need minor syntax
changes (`date_diff` argument order, `quantile_cont`, identifier quoting). The
modelling decisions — grain, dimensions, cohort versus operational metrics,
PII boundary — are portable. In a warehouse I would also add:

- incremental materialisations for large facts;
- clustering/partitioning by `created_date`;
- source freshness and data contracts;
- a date dimension and role-playing date keys;
- column-level security and masking policies.
