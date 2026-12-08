# Marketplace Trust & Safety — Scorecard

Generated: **2026-12-08T13:31:01+00:00** · Data as of: **2026-11-28** · Window: **30 days**

> Synthetic marketplace data. This report is generated from the dbt marts, not hand-typed, and is safe to share: no member-level PII is included.

## 30-day scorecard

| Metric                           |   Current 30d |   Previous 30d | Definition                                                              |
|:---------------------------------|--------------:|---------------:|:------------------------------------------------------------------------|
| Reports per 1,000 listings       |        280.29 |         169.30 | Reports filed divided by listings created, times 1,000.                 |
| Action rate (%)                  |         67.99 |          63.19 | Share of reports filed that ended with a meaningful moderation action.  |
| Removal rate (%)                 |          2.75 |           2.33 | Share of listings created that were later removed (cohort rate).        |
| Median hours to action           |         37.43 |         100.15 | Median hours from first report to first meaningful action.              |
| Counterfeit share of reports (%) |         22.43 |          18.13 | Counterfeit reports as a share of all reports.                          |
| High-risk listing share (%)      |          1.38 |           1.40 | Listings created with risk_score >= 70, as a share of listings created. |

Highest removal-risk category (90d): **bags_accessories**. Open reports in the last 30 days: **106**.

## Category risk (last 90 days in data)

|   Rank | Category         |   Listings |   Reported |   Removed |   Reports |   Removal % |   Reports / 1k |   Counterfeit % |   Median hours |
|-------:|:-----------------|-----------:|-----------:|----------:|----------:|------------:|---------------:|----------------:|---------------:|
|      1 | bags_accessories |        421 |        107 |        34 |    162.00 |        8.08 |         384.80 |           24.69 |         102.55 |
|      2 | electronics      |        296 |         51 |        17 |     80.00 |        5.74 |         270.27 |           16.25 |          95.63 |
|      3 | shoes            |        511 |         77 |        16 |    100.00 |        3.13 |         195.69 |           24.00 |          70.15 |
|      4 | beauty           |        159 |         17 |         4 |     27.00 |        2.52 |         169.81 |           25.93 |         107.88 |
|      5 | women_clothing   |        769 |         61 |        15 |     81.00 |        1.95 |         105.33 |           22.22 |          82.25 |
|      6 | kids             |        332 |         18 |         5 |     27.00 |        1.51 |          81.33 |            3.70 |         101.13 |
|      7 | men_clothing     |        543 |         28 |         8 |     43.00 |        1.47 |          79.19 |           20.93 |         120.02 |
|      8 | toys             |        109 |          3 |         1 |      5.00 |        0.92 |          45.87 |           20.00 |         169.28 |
|      9 | home             |        236 |         16 |         2 |     23.00 |        0.85 |          97.46 |           13.04 |          24.53 |
|     10 | sports           |        134 |          9 |         1 |     10.00 |        0.75 |          74.63 |            0.00 |          59.28 |

## Risk distribution (all listings)

| risk_band   |   listings |   share_pct |
|:------------|-----------:|------------:|
| high        |        139 |        1.54 |
| medium      |        408 |        4.53 |
| low         |        490 |        5.44 |
| none        |       7963 |       88.48 |

## Report reasons (all listings)

| reason            |   reports |
|:------------------|----------:|
| counterfeit       |       306 |
| scam              |       266 |
| wrong category    |       235 |
| other             |       211 |
| spam              |       203 |
| prohibited item   |       173 |
| offensive content |       103 |

## Daily operations (last 14 days in data)

| Date                |   Listings created |   Reports filed |   Listings removed |   Reports / 1k (28d) |   Removal % (28d) |   Median hours |
|:--------------------|-------------------:|----------------:|-------------------:|---------------------:|------------------:|---------------:|
| 2026-11-15 00:00:00 |                 49 |              13 |                  1 |               205.76 |              2.63 |         137.33 |
| 2026-11-16 00:00:00 |                 46 |              19 |                  6 |               215.86 |              2.70 |         174.93 |
| 2026-11-17 00:00:00 |                 51 |              11 |                  5 |               217.39 |              2.66 |          96.26 |
| 2026-11-18 00:00:00 |                 66 |              16 |                  1 |               224.88 |              2.63 |          75.40 |
| 2026-11-19 00:00:00 |                 43 |              11 |                  2 |               227.24 |              2.77 |         115.91 |
| 2026-11-20 00:00:00 |                 60 |              11 |                  4 |               228.68 |              2.56 |          82.29 |
| 2026-11-21 00:00:00 |                 66 |              19 |                  3 |               228.57 |              2.71 |          71.12 |
| 2026-11-22 00:00:00 |                 61 |              24 |                  6 |               236.80 |              2.64 |          88.29 |
| 2026-11-23 00:00:00 |                 51 |              17 |                  2 |               245.63 |              2.55 |         105.51 |
| 2026-11-24 00:00:00 |                 79 |              18 |                  1 |               246.08 |              2.71 |         126.73 |
| 2026-11-25 00:00:00 |                 67 |              22 |                  6 |               249.12 |              2.74 |          95.63 |
| 2026-11-26 00:00:00 |                 99 |              29 |                  6 |               250.68 |              2.78 |          42.64 |
| 2026-11-27 00:00:00 |                 51 |              37 |                  9 |               271.68 |              2.71 |          56.83 |
| 2026-11-28 00:00:00 |                  0 |              21 |                  7 |               290.48 |              2.78 |          11.68 |

## Definitions

- **Fact grain:** `fct_listing_trust` is one row per listing; `fct_trust_daily` is one row per calendar date.
- **Risk score:** transparent 0–100 heuristic from report reasons and removal outcome. `high` is 70+, `medium` 40–69, `low` 1–39, `none` 0.
- **Removal rate:** cohort metric — listings created in the window that were later removed. Daily operational removals are reported separately.
- **Action rate:** reports filed in the window that ended with a meaningful moderation action (`warn_seller`, `remove_listing`, `suspend_seller`, `escalate`).
- **SLA:** hours from first report to first meaningful action. `no_action` decisions are dismissals, not SLA stops.

## Reproduce

```bash
make all          # generate data, dbt build + tests, write this report
make dashboard    # Streamlit dashboard on the same marts
```
