# Metric definitions

Metrics are defined in dbt models, not in the dashboard. The dashboard and the
report read the same marts, so a definition change happens once.

## Listing-level metrics (`fct_listing_trust`)

| Field | Definition | Notes |
|---|---|---|
| `report_count` | number of reports against the listing | includes member, automated and partner reports |
| `distinct_reporters` | distinct members who reported the listing | automated/partner reports have a synthetic reporter in this demo |
| `counterfeit_reports` | reports with `reason = counterfeit` | |
| `scam_reports` | reports with `reason = scam` | |
| `prohibited_reports` | reports with `reason = prohibited_item` | |
| `open_reports` | reports still `open` | backlog signal |
| `moderation_action_count` | meaningful actions (`warn`, `remove`, `suspend`, `escalate`) | dismissals are excluded |
| `is_actioned` | at least one meaningful action | |
| `hours_to_first_action` | first meaningful action − first report, in hours | null if either timestamp is missing |
| `actioned_within_24h_of_report` | `hours_to_first_action <= 24` | boolean convenience flag |
| `risk_score` | 0–100 heuristic described below | not a model probability |
| `risk_band` | `none` (0), `low` (1–39), `medium` (40–69), `high` (70+) | |
| `needs_review` | open reports exist and no meaningful action | operational triage flag |

### Risk score

```text
risk_score = min(100,
     40 * (counterfeit_reports > 0)
   + 35 * (scam_reports > 0)
   + 25 * (prohibited_reports > 0)
   + 10 * (offensive_reports > 0)
   +  5 * report_count
   + 20 * is_removed
)
```

This is a transparent prioritisation heuristic, not a validated fraud model. It is
easy to explain to a moderator, easy to test, and easy for a data scientist to
replace with a calibrated model later. It deliberately does not use sensitive
member attributes.

## Daily metrics (`fct_trust_daily`)

| Field | Definition | Caveat |
|---|---|---|
| `listings_created` | listings created that day | |
| `reports_filed` | reports filed that day | report-arrival grain |
| `reports_actioned` | of reports filed that day, how many ended actioned | cohort of reports, not actions that day |
| `reports_open` | of reports filed that day, how many are still open | |
| `listings_removed_cohort` | listings created that day that were eventually removed | cohort |
| `listings_removed_by_action` | removals performed that day | operational workload |
| `removal_rate_pct` | `listings_removed_cohort / listings_created * 100` | 0–100 |
| `reports_per_1000_listings` | `reports_filed / listings_created * 1000` | can be noisy on low-volume days |
| `action_rate_pct` | `reports_actioned / reports_filed * 100` | 0–100 |
| `median_hours_to_action` | median SLA for actions that happened that day | |
| `*_28d` | 28-day rolling sums/rates | smoothes day-of-week noise |

### Cohort vs operational

The most important definitional choice: **removal rate is a cohort metric.** A
listing created on Monday might be removed three weeks later. Dividing removals on
a day by listings created that day would mix two different cohorts and can exceed
100%. The daily fact publishes both:

- `listings_removed_cohort` for “what share of this cohort was removed?”;
- `listings_removed_by_action` for “how much removal work happened?”.

## Category metrics (`mart_category_risk`)

Window: the last 90 days of listing creation in the data, as of the latest date in
`fct_trust_daily`.

| Field | Definition |
|---|---|
| `listings` | listings created in the window |
| `listings_reported` | listings with at least one report |
| `listings_removed` | listings removed |
| `reports_filed` | all reports on those listings |
| `reported_rate_pct` | reported listings ÷ listings |
| `removal_rate_pct` | removed listings ÷ listings |
| `reports_per_1000_listings` | reports ÷ listings × 1,000 |
| `counterfeit_share_pct` | counterfeit reports ÷ reports |
| `median_hours_to_action` | median SLA for those listings |
| `high_risk_share_pct` | high-risk listings ÷ listings |
| `removal_risk_rank` | rank by `removal_rate_pct` descending |

## Scorecard (`mart_trust_scorecard`)

One row for the latest data date, covering the last 30 days, with the previous
30 days alongside for comparison.

| Field | Definition |
|---|---|
| `reports_per_1000_listings` | reports filed ÷ listings created × 1,000 |
| `action_rate_pct` | actioned reports ÷ reports filed |
| `removal_rate_pct` | cohort removals ÷ listings created |
| `median_hours_to_action` | median report-to-action hours |
| `p90_hours_to_action` | 90th percentile report-to-action hours |
| `counterfeit_share_pct` | counterfeit reports ÷ reports |
| `high_risk_share_pct` | high-risk listings ÷ listings created |
| `reports_open` | reports filed in the window still open |
| `top_removal_risk_category` | category with rank 1 in the 90-day category mart |
| `*_prev_30d` | same metric for the previous 30-day window |

## How to read a change

- **Reports per 1,000 up, action rate flat or down** → more incoming work, same
  moderation capacity: backlog risk.
- **Reports per 1,000 up, removal rate up, counterfeit share up** → a specific
  counterfeit wave; check the luxury/bags slice.
- **Median hours up while action rate flat** → queue is aging, even if the same
  share eventually gets actioned.
- **High-risk share up but removal rate flat** → risk scoring is identifying more
  listings than moderation is acting on; inspect `needs_review`.

## Adding a metric

1. Add the measure to the correct grain (listing, day, category, scorecard).
2. Add a `not_null`/range test and a description in the model YAML.
3. Add the definition to this document.
4. Add it to the report and dashboard only if it answers a real question.
5. If it is used for decisions, add a reconciliation test against its components.
