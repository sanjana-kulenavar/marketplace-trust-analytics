#!/usr/bin/env python3
"""Write a human-readable and machine-readable trust scorecard.

Also refreshes the generated "Key findings" block in README.md so the public
summary always matches the latest build.

Outputs:
    reports/trust_scorecard.md
    reports/trust_scorecard.json
    README.md (between the FINDINGS markers only)
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "marketplace_trust.duckdb"
REPORTS_DIR = ROOT / "reports"
README_PATH = ROOT / "README.md"
FINDINGS_START = "<!-- FINDINGS:START -->"
FINDINGS_END = "<!-- FINDINGS:END -->"

METRICS = [
    ("Reports per 1,000 listings", "reports_per_1000_listings", "reports_per_1000_listings_prev_30d",
     "Reports filed divided by listings created, times 1,000."),
    ("Action rate (%)", "action_rate_pct", "action_rate_pct_prev_30d",
     "Share of reports filed that ended with a meaningful moderation action."),
    ("Removal rate (%)", "removal_rate_pct", "removal_rate_pct_prev_30d",
     "Share of listings created that were later removed (cohort rate)."),
    ("Median hours to action", "median_hours_to_action", "median_hours_to_action_prev_30d",
     "Median hours from first report to first meaningful action."),
    ("Counterfeit share of reports (%)", "counterfeit_share_pct", "counterfeit_share_pct_prev_30d",
     "Counterfeit reports as a share of all reports."),
    ("High-risk listing share (%)", "high_risk_share_pct", "high_risk_share_pct_prev_30d",
     "Listings created with risk_score >= 70, as a share of listings created."),
]


def fmt(value) -> str:
    if value is None or pd.isna(value):
        return "n/a"
    if isinstance(value, (int, float)):
        return f"{value:,.2f}"
    return str(value)


def change(current, previous, suffix: str = "") -> str:
    if current is None or previous is None or pd.isna(current) or pd.isna(previous):
        return "n/a"
    return f"{current - previous:+.2f}{suffix}"


def update_readme_findings(score, category: pd.DataFrame, reasons: pd.DataFrame) -> None:
    """Replace the generated findings block without touching the rest of the README."""
    if not README_PATH.exists():
        return
    text = README_PATH.read_text()
    if FINDINGS_START not in text or FINDINGS_END not in text:
        return

    top_category = category.sort_values("removal_risk_rank").iloc[0]
    top_reason = reasons.iloc[0]
    as_of = score["as_of_date"]
    as_of = as_of.date().isoformat() if hasattr(as_of, "date") else str(as_of)

    bullets = [
        f"- **Incoming work:** {fmt(score['reports_per_1000_listings'])} reports per "
        f"1,000 new listings over the last 30 days "
        f"({change(score['reports_per_1000_listings'], score['reports_per_1000_listings_prev_30d'])} "
        "reports/1k vs the previous 30 days).",
        f"- **Moderation response:** {fmt(score['action_rate_pct'])}% of reports ended "
        f"in a meaningful action, with a median of "
        f"{fmt(score['median_hours_to_action'])} hours from report to first action "
        f"({change(score['action_rate_pct'], score['action_rate_pct_prev_30d'], ' pp')} "
        "vs the previous window).",
        f"- **Outcome:** {fmt(score['removal_rate_pct'])}% of listings created in the "
        f"window were eventually removed "
        f"({change(score['removal_rate_pct'], score['removal_rate_pct_prev_30d'], ' pp')} "
        "vs the previous window). Removal rate is a cohort metric, not same-day "
        "removals divided by same-day listings.",
        f"- **Where risk concentrates:** `{top_category['category']}` has the highest "
        f"90-day removal rate at {fmt(top_category['removal_rate_pct'])}%, and "
        f"**{top_reason['reason']}** is the most common report reason "
        f"({int(top_reason['reports']):,} reports).",
        f"- **Backlog:** {int(score['reports_open']):,} reports from the last 30 days "
        f"were still open at the data cut-off, and "
        f"{fmt(score['high_risk_share_pct'])}% of new listings scored high risk (70+).",
        "",
        f"_Generated from the dbt marts at the latest build; data as of "
        f"{as_of}. All figures are synthetic._",
    ]

    before, rest = text.split(FINDINGS_START, 1)
    _, after = rest.split(FINDINGS_END, 1)
    README_PATH.write_text(
        before + FINDINGS_START + "\n" + "\n".join(bullets) + "\n" + FINDINGS_END + after
    )


def main() -> None:
    if not DB_PATH.exists():
        sys.exit(
            f"Warehouse not found at {DB_PATH}. "
            "Run `python scripts/generate_data.py` and `make build` first."
        )

    con = duckdb.connect(str(DB_PATH), read_only=True)
    score = con.execute("select * from marts.mart_trust_scorecard").df().iloc[0]
    category = con.execute(
        "select * from marts.mart_category_risk order by removal_risk_rank"
    ).df()
    daily = con.execute(
        """
        select metric_date, listings_created, reports_filed,
               listings_removed_by_action, reports_per_1000_listings_28d,
               removal_rate_pct_28d, median_hours_to_action
        from marts.fct_trust_daily
        order by metric_date desc
        limit 14
        """
    ).df().sort_values("metric_date")
    risk_bands = con.execute(
        """
        select risk_band,
               count(*) as listings,
               round(100.0 * count(*) / sum(count(*)) over (), 2) as share_pct
        from marts.fct_listing_trust
        group by risk_band
        order by case risk_band
            when 'high' then 1 when 'medium' then 2 when 'low' then 3 else 4 end
        """
    ).df()
    reasons = con.execute(
        """
        select 'counterfeit' as reason, sum(counterfeit_reports) as reports from marts.fct_listing_trust
        union all
        select 'scam', sum(scam_reports) from marts.fct_listing_trust
        union all
        select 'prohibited item', sum(prohibited_reports) from marts.fct_listing_trust
        union all
        select 'wrong category', sum(wrong_category_reports) from marts.fct_listing_trust
        union all
        select 'spam', sum(spam_reports) from marts.fct_listing_trust
        union all
        select 'offensive content', sum(offensive_reports) from marts.fct_listing_trust
        union all
        select 'other', sum(other_reports) from marts.fct_listing_trust
        order by reports desc
        """
    ).df()
    con.close()

    summary = pd.DataFrame([
        {
            "Metric": label,
            "Current 30d": score[current],
            "Previous 30d": score[previous],
            "Definition": definition,
        }
        for label, current, previous, definition in METRICS
    ])

    category_view = category[
        [
            "removal_risk_rank", "category", "listings", "listings_reported",
            "listings_removed", "reports_filed", "removal_rate_pct",
            "reports_per_1000_listings", "counterfeit_share_pct",
            "median_hours_to_action",
        ]
    ].rename(
        columns={
            "removal_risk_rank": "Rank",
            "category": "Category",
            "listings": "Listings",
            "listings_reported": "Reported",
            "listings_removed": "Removed",
            "reports_filed": "Reports",
            "removal_rate_pct": "Removal %",
            "reports_per_1000_listings": "Reports / 1k",
            "counterfeit_share_pct": "Counterfeit %",
            "median_hours_to_action": "Median hours",
        }
    )

    daily_view = daily.rename(
        columns={
            "metric_date": "Date",
            "listings_created": "Listings created",
            "reports_filed": "Reports filed",
            "listings_removed_by_action": "Listings removed",
            "reports_per_1000_listings_28d": "Reports / 1k (28d)",
            "removal_rate_pct_28d": "Removal % (28d)",
            "median_hours_to_action": "Median hours",
        }
    )

    generated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    as_of = score["as_of_date"]
    as_of = as_of.date().isoformat() if hasattr(as_of, "date") else str(as_of)

    lines = [
        "# Marketplace Trust & Safety — Scorecard",
        "",
        f"Generated: **{generated_at}** · Data as of: **{as_of}** · "
        f"Window: **{int(score['days_observed'])} days**",
        "",
        "> Synthetic marketplace data. This report is generated from the dbt marts, "
        "not hand-typed, and is safe to share: no member-level PII is included.",
        "",
        "## 30-day scorecard",
        "",
        summary.to_markdown(index=False, floatfmt=".2f"),
        "",
        f"Highest removal-risk category (90d): **{score['top_removal_risk_category']}**. "
        f"Open reports in the last 30 days: **{int(score['reports_open']):,}**.",
        "",
        "## Category risk (last 90 days in data)",
        "",
        category_view.to_markdown(index=False, floatfmt=".2f"),
        "",
        "## Risk distribution (all listings)",
        "",
        risk_bands.to_markdown(index=False, floatfmt=".2f"),
        "",
        "## Report reasons (all listings)",
        "",
        reasons.to_markdown(index=False, floatfmt=".0f"),
        "",
        "## Daily operations (last 14 days in data)",
        "",
        daily_view.to_markdown(index=False, floatfmt=".2f"),
        "",
        "## Definitions",
        "",
        "- **Fact grain:** `fct_listing_trust` is one row per listing; "
        "`fct_trust_daily` is one row per calendar date.",
        "- **Risk score:** transparent 0–100 heuristic from report reasons and removal "
        "outcome. `high` is 70+, `medium` 40–69, `low` 1–39, `none` 0.",
        "- **Removal rate:** cohort metric — listings created in the window that were "
        "later removed. Daily operational removals are reported separately.",
        "- **Action rate:** reports filed in the window that ended with a meaningful "
        "moderation action (`warn_seller`, `remove_listing`, `suspend_seller`, `escalate`).",
        "- **SLA:** hours from first report to first meaningful action. `no_action` "
        "decisions are dismissals, not SLA stops.",
        "",
        "## Reproduce",
        "",
        "```bash",
        "make all          # generate data, dbt build + tests, write this report",
        "make dashboard    # Streamlit dashboard on the same marts",
        "```",
        "",
    ]

    REPORTS_DIR.mkdir(exist_ok=True)
    md_path = REPORTS_DIR / "trust_scorecard.md"
    json_path = REPORTS_DIR / "trust_scorecard.json"
    md_path.write_text("\n".join(lines))

    payload = {
        "project": "marketplace-trust-analytics",
        "generated_at": generated_at,
        "as_of_date": as_of,
        "window_days": int(score["days_observed"]),
        "scorecard": json.loads(
            pd.DataFrame([score]).to_json(orient="records", date_format="iso")
        )[0],
        "category_risk": json.loads(category.to_json(orient="records", date_format="iso")),
        "risk_bands": json.loads(risk_bands.to_json(orient="records")),
        "report_reasons": json.loads(reasons.to_json(orient="records")),
    }
    json_path.write_text(json.dumps(payload, indent=2) + "\n")
    update_readme_findings(score, category, reasons)

    print(f"Wrote {md_path.relative_to(ROOT)} and {json_path.relative_to(ROOT)}")
    print("Updated the generated findings block in README.md")
    print(
        f"30d: {fmt(score['reports_per_1000_listings'])} reports/1k · "
        f"{fmt(score['action_rate_pct'])}% actioned · "
        f"{fmt(score['median_hours_to_action'])} h median · "
        f"top risk category: {score['top_removal_risk_category']}"
    )


if __name__ == "__main__":
    main()
