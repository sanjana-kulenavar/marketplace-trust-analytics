"""Small Streamlit dashboard over the dbt marts.

Run from the repository root:
    .venv/bin/python -m streamlit run dashboard/app.py
"""

from __future__ import annotations

import os
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path(
    os.environ.get(
        "MARKETPLACE_TRUST_DUCKDB_PATH", ROOT / "data" / "marketplace_trust.duckdb"
    )
)

st.set_page_config(
    page_title="Marketplace Trust Analytics",
    page_icon="🛍️",
    layout="wide",
)


@st.cache_data(ttl=60)
def query(sql: str) -> pd.DataFrame:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        return con.execute(sql).df()
    finally:
        con.close()


def fmt_num(value: float, suffix: str = "") -> str:
    if pd.isna(value):
        return "n/a"
    return f"{value:,.2f}{suffix}"


def fmt_delta(current: float, previous: float, suffix: str = "") -> str | None:
    if pd.isna(current) or pd.isna(previous):
        return None
    return f"{current - previous:+.2f}{suffix}"


if not DB_PATH.exists():
    st.error(
        "Warehouse not found. Run `make all` (or `python scripts/generate_data.py` "
        "and `cd dbt_project && dbt build --profiles-dir .`) first."
    )
    st.stop()

score = query("select * from marts.mart_trust_scorecard").iloc[0]
category = query(
    "select * from marts.mart_category_risk order by removal_risk_rank"
)
daily = query("select * from marts.fct_trust_daily order by metric_date")
reasons = query(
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
)

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------

st.title("Marketplace Trust Analytics")
st.caption(
    f"Synthetic marketplace data · listing trust & moderation · "
    f"data as of {score['as_of_date']} · all figures are generated, not real marketplace data"
)

# ---------------------------------------------------------------------------
# KPI row
# ---------------------------------------------------------------------------

st.subheader("Last 30 days")

kpi1, kpi2, kpi3 = st.columns(3)
with kpi1:
    st.metric(
        "Reports per 1,000 listings",
        fmt_num(score["reports_per_1000_listings"]),
        delta=fmt_delta(
            score["reports_per_1000_listings"],
            score["reports_per_1000_listings_prev_30d"],
        ),
        delta_color="inverse",
        help="Reports filed in the last 30 days, normalised by listings created in the same window.",
    )
with kpi2:
    st.metric(
        "Reports actioned",
        fmt_num(score["action_rate_pct"], "%"),
        delta=fmt_delta(score["action_rate_pct"], score["action_rate_pct_prev_30d"], "%"),
        help="Share of reports filed in the window that ended in a meaningful moderation action.",
    )
with kpi3:
    st.metric(
        "Removal rate",
        fmt_num(score["removal_rate_pct"], "%"),
        delta=fmt_delta(
            score["removal_rate_pct"], score["removal_rate_pct_prev_30d"], "%"
        ),
        delta_color="off",
        help="Cohort removal rate: listings created in the window that were later removed.",
    )

kpi4, kpi5, kpi6 = st.columns(3)
with kpi4:
    st.metric(
        "Median hours to action",
        fmt_num(score["median_hours_to_action"], " h"),
        delta=fmt_delta(
            score["median_hours_to_action"],
            score["median_hours_to_action_prev_30d"],
            " h",
        ),
        delta_color="inverse",
        help="Median hours from first report to first meaningful moderation action.",
    )
with kpi5:
    st.metric(
        "High-risk listing share",
        fmt_num(score["high_risk_share_pct"], "%"),
        delta=fmt_delta(
            score["high_risk_share_pct"], score["high_risk_share_pct_prev_30d"], "%"
        ),
        delta_color="inverse",
        help="Share of listings created in the window with risk_score >= 70.",
    )
with kpi6:
    st.metric(
        "Counterfeit share of reports",
        fmt_num(score["counterfeit_share_pct"], "%"),
        delta=fmt_delta(
            score["counterfeit_share_pct"],
            score["counterfeit_share_pct_prev_30d"],
            "%",
        ),
        delta_color="inverse",
        help="Counterfeit reports as a share of all reports filed in the window.",
    )

st.info(
    f"Highest removal-risk category in the last 90 days: "
    f"**{score['top_removal_risk_category']}**. "
    f"Open reports in the last 30 days: **{int(score['reports_open']):,}**."
)

# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------

overview_tab, category_tab, trend_tab, explorer_tab = st.tabs(
    ["Overview", "Category risk", "Daily trend", "Listing explorer"]
)

with overview_tab:
    left, right = st.columns([1.1, 1])

    with left:
        st.markdown("#### What changed vs the previous 30 days")
        summary = pd.DataFrame(
            [
                {
                    "Metric": "Reports per 1,000 listings",
                    "Current": score["reports_per_1000_listings"],
                    "Previous 30d": score["reports_per_1000_listings_prev_30d"],
                    "Direction": "lower is better",
                },
                {
                    "Metric": "Action rate (%)",
                    "Current": score["action_rate_pct"],
                    "Previous 30d": score["action_rate_pct_prev_30d"],
                    "Direction": "higher is better",
                },
                {
                    "Metric": "Removal rate (%)",
                    "Current": score["removal_rate_pct"],
                    "Previous 30d": score["removal_rate_pct_prev_30d"],
                    "Direction": "context dependent",
                },
                {
                    "Metric": "Median hours to action",
                    "Current": score["median_hours_to_action"],
                    "Previous 30d": score["median_hours_to_action_prev_30d"],
                    "Direction": "lower is better",
                },
                {
                    "Metric": "Counterfeit share of reports (%)",
                    "Current": score["counterfeit_share_pct"],
                    "Previous 30d": score["counterfeit_share_pct_prev_30d"],
                    "Direction": "lower is better",
                },
                {
                    "Metric": "High-risk listing share (%)",
                    "Current": score["high_risk_share_pct"],
                    "Previous 30d": score["high_risk_share_pct_prev_30d"],
                    "Direction": "lower is better",
                },
            ]
        )
        st.dataframe(
            summary,
            hide_index=True,
            width="stretch",
            column_config={
                "Current": st.column_config.NumberColumn(format="%.2f"),
                "Previous 30d": st.column_config.NumberColumn(format="%.2f"),
            },
        )

    with right:
        st.markdown("#### Report reasons")
        st.bar_chart(reasons.set_index("reason")["reports"], height=300)
        st.caption(
            "All reports in the dataset, grouped by the reason recorded on the listing fact. "
            "A listing can have several reports."
        )

    with st.expander("Agent-ready scorecard (one row, JSON)"):
        st.caption(
            "The same mart is written to `reports/trust_scorecard.json` by `make report`, "
            "so a human and an automated consumer read identical definitions."
        )
        st.dataframe(score.to_frame().T, hide_index=True, width="stretch")
        st.download_button(
            "Download scorecard JSON",
            score.to_frame().T.to_json(orient="records", date_format="iso", indent=2),
            file_name="trust_scorecard.json",
            mime="application/json",
        )

    with st.expander("How the risk score works"):
        st.markdown(
            """
            `risk_score` is a deliberately transparent 0–100 heuristic, not a
            production fraud model:

            - counterfeit report: **+40**
            - scam report: **+35**
            - prohibited-item report: **+25**
            - offensive-content report: **+10**
            - every report: **+5**
            - listing removed: **+20**
            - capped at **100**

            Bands: `none` = 0, `low` = 1–39, `medium` = 40–69, `high` = 70+.
            The point is to give trust teams a consistent prioritisation signal
            while keeping the logic easy to review and test.
            """
        )

with category_tab:
    st.markdown("#### Where listing risk concentrates (last 90 days)")
    metric = st.selectbox(
        "Chart metric",
        options=[
            "removal_rate_pct",
            "reports_per_1000_listings",
            "counterfeit_share_pct",
            "median_hours_to_action",
        ],
        format_func=lambda m: {
            "removal_rate_pct": "Removal rate (%)",
            "reports_per_1000_listings": "Reports per 1,000 listings",
            "counterfeit_share_pct": "Counterfeit share of reports (%)",
            "median_hours_to_action": "Median hours to action",
        }[m],
    )
    st.bar_chart(
        category.set_index("category")[metric].sort_values(ascending=False),
        height=340,
    )

    display = category[
        [
            "removal_risk_rank",
            "category",
            "listings",
            "listings_reported",
            "listings_removed",
            "reports_filed",
            "removal_rate_pct",
            "reports_per_1000_listings",
            "counterfeit_share_pct",
            "median_hours_to_action",
            "high_risk_share_pct",
        ]
    ].rename(
        columns={
            "removal_risk_rank": "rank",
            "listings": "listings",
            "listings_reported": "reported",
            "listings_removed": "removed",
            "reports_filed": "reports",
            "removal_rate_pct": "removal %",
            "reports_per_1000_listings": "reports / 1k",
            "counterfeit_share_pct": "counterfeit %",
            "median_hours_to_action": "median hours",
            "high_risk_share_pct": "high-risk %",
        }
    )
    st.dataframe(display, hide_index=True, width="stretch")
    st.caption(
        "Ranking uses the cohort removal rate. Counts are listings created in the "
        "last 90 days; reports are all reports attached to those listings."
    )

with trend_tab:
    st.markdown("#### Daily trust operations")

    min_date = daily["metric_date"].min().date()
    max_date = daily["metric_date"].max().date()
    date_range = st.date_input(
        "Date range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )
    if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
        start, end = date_range
        trend = daily[
            (daily["metric_date"].dt.date >= start)
            & (daily["metric_date"].dt.date <= end)
        ]
    else:
        trend = daily

    st.markdown("**28-day rolling rates**")
    rate_view = trend.set_index("metric_date")[
        ["reports_per_1000_listings_28d", "removal_rate_pct_28d"]
    ].rename(
        columns={
            "reports_per_1000_listings_28d": "Reports per 1k listings (28d)",
            "removal_rate_pct_28d": "Removal rate % (28d)",
        }
    )
    st.line_chart(rate_view, height=300)

    st.markdown("**Daily volume**")
    volume_view = trend.set_index("metric_date")[
        ["listings_created", "reports_filed", "listings_removed_by_action"]
    ].rename(
        columns={
            "listings_created": "Listings created",
            "reports_filed": "Reports filed",
            "listings_removed_by_action": "Listings removed",
        }
    )
    st.line_chart(volume_view, height=300)

    st.markdown("**Median hours from report to action**")
    sla_view = trend.set_index("metric_date")[["median_hours_to_action"]].rename(
        columns={"median_hours_to_action": "Median hours"}
    )
    st.line_chart(sla_view, height=220)

with explorer_tab:
    st.markdown("#### Listing-level trust view")
    listings = query(
        """
        select
            f.listing_id,
            f.category,
            f.brand,
            f.status,
            f.price_band,
            f.report_count,
            f.counterfeit_reports,
            f.scam_reports,
            f.risk_score,
            f.risk_band,
            f.is_actioned,
            f.needs_review,
            round(f.hours_to_first_action, 1) as hours_to_action,
            m.risk_tier as seller_risk_tier,
            f.is_removed
        from marts.fct_listing_trust f
        left join marts.dim_members m on f.seller_id = m.member_id
        order by f.risk_score desc, f.report_count desc
        """
    )

    f1, f2, f3 = st.columns([1.2, 1, 1])
    with f1:
        categories = st.multiselect(
            "Category",
            sorted(listings["category"].unique()),
            default=sorted(listings["category"].unique()),
        )
    with f2:
        bands = st.multiselect(
            "Risk band",
            ["high", "medium", "low", "none"],
            default=["high", "medium"],
        )
    with f3:
        min_score = st.slider("Minimum risk score", 0, 100, 40)

    filtered = listings[
        listings["category"].isin(categories)
        & listings["risk_band"].isin(bands)
        & (listings["risk_score"] >= min_score)
    ].head(500)

    st.caption(
        f"{len(filtered):,} listings shown (max 500). No member identifiers or raw PII are exposed here."
    )
    st.dataframe(
        filtered,
        hide_index=True,
        width="stretch",
        column_config={
            "price_band": "price band",
            "risk_score": st.column_config.ProgressColumn(
                "risk score", min_value=0, max_value=100, format="%d"
            ),
            "hours_to_action": st.column_config.NumberColumn(format="%.1f h"),
        },
    )
    st.download_button(
        "Download filtered listings CSV",
        filtered.to_csv(index=False),
        file_name="marketplace_trust_listings.csv",
        mime="text/csv",
    )

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    st.header("About this demo")
    st.write(
        "A small dbt + DuckDB analytics project about listing trust, "
        "moderation outcomes and operational trends on a synthetic marketplace."
    )
    st.markdown("**Stack**")
    st.write("dbt Core · DuckDB · SQL · Streamlit")
    st.markdown("**Data**")
    st.write(
        f"{int(score['listings_created']):,} listings created in the last 30 days "
        f"and {int(score['reports_filed']):,} reports filed. Synthetic only."
    )
    st.markdown("**Refresh**")
    st.code("make all\nmake dashboard", language="bash")
    st.markdown("**Privacy**")
    st.caption(
        "Raw synthetic email/phone fields stay in the raw layer. A dbt test "
        "fails the build if PII-shaped columns reach a mart."
    )
