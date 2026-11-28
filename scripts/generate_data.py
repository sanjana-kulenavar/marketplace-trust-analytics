#!/usr/bin/env python3
"""Create a deterministic, synthetic marketplace trust & safety dataset.

The data is intentionally fake: member emails use the reserved .test domain and
all identifiers are generated. It is shaped like a marketplace so the dbt models
have realistic grain, joins, late-arriving reports, and moderation outcomes.

Usage:
    python scripts/generate_data.py
"""

from __future__ import annotations

import random
from datetime import datetime, timedelta
from pathlib import Path

import duckdb

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

SEED = 42
AS_OF = datetime(2026, 11, 28, 12, 0, 0)
N_MEMBERS = 2_500
N_LISTINGS = 9_000

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "marketplace_trust.duckdb"

rng = random.Random(SEED)

COUNTRIES = [
    ("NL", 30), ("DE", 15), ("FR", 15), ("LT", 8), ("PL", 8),
    ("ES", 7), ("IT", 7), ("BE", 5), ("UK", 5),
]
AGE_BUCKETS = [("18-24", 18), ("25-34", 35), ("35-44", 25), ("45-54", 14), ("55+", 8)]
CHANNELS = [("organic", 45), ("referral", 20), ("paid_social", 25), ("influencer", 10)]
ACCOUNT_STATUSES = [("active", 90), ("restricted", 5), ("suspended", 3), ("closed", 2)]

CATEGORIES = [
    ("women_clothing", 22), ("men_clothing", 15), ("kids", 9), ("shoes", 14),
    ("bags_accessories", 12), ("electronics", 9), ("home", 7), ("beauty", 5),
    ("sports", 4), ("toys", 3),
]
CONDITIONS = [
    ("new_with_tags", 18), ("new_without_tags", 14), ("very_good", 30),
    ("good", 27), ("satisfactory", 11),
]

BRAND_TIERS = {
    "luxury": ["Gucci", "Chanel", "Prada", "Louis Vuitton", "Dior", "Hermès"],
    "premium": ["Nike", "Adidas", "Levi's", "Dr. Martens", "Ralph Lauren",
                "Tommy Hilfiger", "Apple", "Samsung"],
    "mid": ["Zara", "H&M", "COS", "Uniqlo", "Mango", "Weekday", "Garmin", "Sonos"],
    "value": ["Shein", "Primark", "Decathlon", "Hema", "No brand", "Vintage"],
}
TIER_WEIGHTS = {
    "bags_accessories": {"luxury": 35, "premium": 30, "mid": 20, "value": 15},
    "shoes": {"luxury": 15, "premium": 40, "mid": 30, "value": 15},
    "electronics": {"luxury": 5, "premium": 45, "mid": 30, "value": 20},
    "women_clothing": {"luxury": 5, "premium": 25, "mid": 40, "value": 30},
    "men_clothing": {"luxury": 5, "premium": 25, "mid": 40, "value": 30},
    "kids": {"luxury": 2, "premium": 15, "mid": 30, "value": 53},
    "home": {"luxury": 5, "premium": 20, "mid": 30, "value": 45},
    "beauty": {"luxury": 20, "premium": 25, "mid": 25, "value": 30},
    "sports": {"luxury": 3, "premium": 35, "mid": 25, "value": 37},
    "toys": {"luxury": 1, "premium": 10, "mid": 20, "value": 69},
}
TIER_PRICE_FACTOR = {"luxury": 6.0, "premium": 2.2, "mid": 1.2, "value": 0.75}
CATEGORY_BASE_PRICE = {
    "women_clothing": 18, "men_clothing": 20, "kids": 12, "shoes": 35,
    "bags_accessories": 45, "electronics": 80, "home": 25, "beauty": 15,
    "sports": 30, "toys": 12,
}
CONDITION_FACTOR = {
    "new_with_tags": 1.30, "new_without_tags": 1.15,
    "very_good": 1.00, "good": 0.80, "satisfactory": 0.60,
}

REASONS = ["counterfeit", "scam", "prohibited_item", "offensive_content",
           "spam", "wrong_category", "other"]
PAYMENT_STATUSES = [("paid", 92), ("refunded", 5), ("pending", 2), ("failed", 1)]
DELIVERY_STATUSES = [("delivered", 85), ("in_transit", 8), ("lost", 2), ("returned", 5)]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def pick(weighted_options: list[tuple[str, int]]) -> str:
    """Pick one value from [(value, weight), ...]."""
    values = [v for v, _ in weighted_options]
    weights = [w for _, w in weighted_options]
    return rng.choices(values, weights=weights, k=1)[0]


def random_datetime(start: datetime, end: datetime) -> datetime:
    """Uniform random timestamp in [start, end], or start if the window is empty."""
    if end <= start:
        return start
    seconds = int((end - start).total_seconds())
    return start + timedelta(seconds=rng.randint(0, max(seconds, 0)))


def round_money(value: float) -> float:
    return round(max(value, 0.5), 2)


# ---------------------------------------------------------------------------
# Generate members
# ---------------------------------------------------------------------------

def build_members() -> list[dict]:
    members = []
    for i in range(1, N_MEMBERS + 1):
        member_id = f"M{i:06d}"
        signup_at = random_datetime(
            AS_OF - timedelta(days=730), AS_OF - timedelta(days=2)
        )
        members.append({
            "member_id": member_id,
            "signup_at": signup_at,
            "country": pick(COUNTRIES),
            "age_bucket": pick(AGE_BUCKETS),
            "account_status": pick(ACCOUNT_STATUSES),
            "acquisition_channel": pick(CHANNELS),
            "is_verified": rng.random() < 0.62,
            # Deliberately synthetic PII, present only in raw. Staging drops it.
            "email": f"member{i:06d}@example.test",
            "phone": f"+316{rng.randint(10000000, 99999999)}",
        })
    return members


# ---------------------------------------------------------------------------
# Generate listings
# ---------------------------------------------------------------------------

def build_listings(members: list[dict]) -> list[dict]:
    listings = []
    for i in range(1, N_LISTINGS + 1):
        seller = rng.choice(members)
        earliest = max(
            seller["signup_at"] + timedelta(days=1),
            AS_OF - timedelta(days=540),
        )
        latest = AS_OF - timedelta(days=1)
        created_at = random_datetime(earliest, latest)

        category = pick(CATEGORIES)
        tier_weights = TIER_WEIGHTS[category]
        tier = pick([(t, w) for t, w in tier_weights.items()])
        brand = rng.choice(BRAND_TIERS[tier])
        condition = pick(CONDITIONS)

        base = CATEGORY_BASE_PRICE[category]
        noise = rng.lognormvariate(0, 0.45)
        price = round_money(
            base * TIER_PRICE_FACTOR[tier] * CONDITION_FACTOR[condition] * noise
        )

        age_days = (AS_OF - created_at).days
        if age_days > 365:
            status = pick([("sold", 72), ("expired", 20), ("active", 8)])
        elif age_days > 90:
            status = pick([("sold", 62), ("active", 25), ("expired", 13)])
        else:
            status = pick([("sold", 35), ("active", 55), ("expired", 10)])

        # For a sale, decide when it happened up front. Reports and moderation
        # can then be kept before the sale, so a removed listing is never "sold".
        planned_sale_at = None
        if status == "sold":
            planned_sale_at = random_datetime(
                created_at + timedelta(hours=2),
                min(created_at + timedelta(days=60), AS_OF - timedelta(hours=2)),
            )

        listings.append({
            "listing_id": f"L{i:07d}",
            "seller_id": seller["member_id"],
            "created_at": created_at,
            "category": category,
            "brand": brand,
            "brand_tier": tier,
            "condition": condition,
            "price_eur": price,
            "status": status,
            "sold_at": None,
            "planned_sale_at": planned_sale_at,
            "photo_count": rng.randint(1, 12),
            "description_length": rng.randint(0, 800),
            "is_authenticity_checked": (
                tier in {"luxury", "premium"} and rng.random() < 0.22
            ),
        })
    return listings


# ---------------------------------------------------------------------------
# Generate reports
# ---------------------------------------------------------------------------

def report_probability(listing: dict) -> float:
    base = {
        "bags_accessories": 0.18, "electronics": 0.16, "shoes": 0.10,
        "women_clothing": 0.08, "men_clothing": 0.08, "kids": 0.05,
        "beauty": 0.07, "home": 0.06, "sports": 0.06, "toys": 0.04,
    }[listing["category"]]
    if listing["brand_tier"] == "luxury":
        base += 0.15
    if listing["price_eur"] > 200:
        base += 0.05
    return min(base, 0.55)


def choose_reason(listing: dict) -> str:
    counterfeit = 0.04
    if listing["brand_tier"] == "luxury":
        counterfeit = 0.35
    elif listing["brand_tier"] == "premium":
        counterfeit = 0.12

    scam = 0.08
    if listing["category"] == "electronics":
        scam = 0.30
    elif listing["category"] in {"bags_accessories", "shoes"}:
        scam = 0.12

    weights = {
        "counterfeit": counterfeit,
        "scam": scam,
        "prohibited_item": 0.08,
        "offensive_content": 0.04,
        "spam": 0.08,
        "wrong_category": 0.10,
        "other": 0.10,
    }
    return pick([(r, int(w * 1000)) for r, w in weights.items()])


def choose_report_source(reason: str) -> str:
    if reason in {"counterfeit", "prohibited_item"}:
        return pick([("member", 55), ("automated", 40), ("partner", 5)])
    if reason == "spam":
        return pick([("member", 65), ("automated", 33), ("partner", 2)])
    return pick([("member", 82), ("automated", 15), ("partner", 3)])


def build_reports(listings: list[dict], members: list[dict]) -> list[dict]:
    reports = []
    report_number = 0
    member_ids = [m["member_id"] for m in members]

    for listing in listings:
        if rng.random() > report_probability(listing):
            continue

        # Reports must happen before the sale (if sold) and before "now".
        latest = listing["planned_sale_at"] or AS_OF
        start = listing["created_at"] + timedelta(hours=2)
        end = latest - timedelta(hours=1)
        if end <= start:
            continue

        n_reports = pick([("1", 70), ("2", 20), ("3", 7), ("4", 3)])
        for _ in range(int(n_reports)):
            report_number += 1
            reason = choose_reason(listing)
            reporter = rng.choice(member_ids)
            while reporter == listing["seller_id"]:
                reporter = rng.choice(member_ids)
            reports.append({
                "report_id": f"R{report_number:07d}",
                "listing_id": listing["listing_id"],
                "reporter_id": reporter,
                "reported_at": random_datetime(start, end),
                "reason": reason,
                "report_source": choose_report_source(reason),
                "status": "open",  # updated after moderation
                "details_length": rng.randint(0, 600),
            })

    reports.sort(key=lambda r: r["reported_at"])
    return reports


# ---------------------------------------------------------------------------
# Generate moderation actions
# ---------------------------------------------------------------------------

def choose_action_type(reasons: set[str]) -> str:
    if "counterfeit" in reasons:
        return pick([("remove_listing", 55), ("warn_seller", 15),
                     ("suspend_seller", 10), ("escalate", 20)])
    if "scam" in reasons:
        return pick([("remove_listing", 45), ("warn_seller", 25),
                     ("suspend_seller", 10), ("escalate", 20)])
    if "prohibited_item" in reasons:
        return pick([("remove_listing", 60), ("warn_seller", 15),
                     ("suspend_seller", 5), ("escalate", 20)])
    return pick([("warn_seller", 40), ("no_action", 30),
                 ("escalate", 20), ("remove_listing", 10)])


def build_actions(
    listings: list[dict], reports: list[dict]
) -> tuple[list[dict], dict[str, list[dict]]]:
    listing_by_id = {l["listing_id"]: l for l in listings}
    reports_by_listing: dict[str, list[dict]] = {}
    for report in reports:
        reports_by_listing.setdefault(report["listing_id"], []).append(report)

    actions = []
    action_number = 0

    for listing_id, listing_reports in reports_by_listing.items():
        listing = listing_by_id[listing_id]
        listing_reports.sort(key=lambda r: r["reported_at"])
        first_report = listing_reports[0]["reported_at"]
        reasons = {r["reason"] for r in listing_reports}

        # About one in five reported listings is still waiting for a moderator.
        if rng.random() > 0.78:
            continue

        action_type = choose_action_type(reasons)
        latest = listing["planned_sale_at"] or AS_OF
        latest = latest - timedelta(minutes=30)
        action_at = random_datetime(
            first_report + timedelta(hours=1),
            min(first_report + timedelta(days=14), latest),
        )

        # Not enough time before the sale/as-of date: leave it in the backlog.
        if action_at < first_report or action_at >= latest:
            continue

        action_number += 1
        actions.append({
            "action_id": f"A{action_number:07d}",
            "listing_id": listing_id,
            "moderator_id": f"MOD{rng.randint(1, 40):03d}",
            "action_at": action_at,
            "action_type": action_type,
            "policy": sorted(reasons)[0],
            "notes_length": rng.randint(0, 400),
        })

        if action_type == "remove_listing":
            listing["status"] = "removed"
            listing["sold_at"] = None
            listing["planned_sale_at"] = None

        new_status = "dismissed" if action_type == "no_action" else "actioned"
        for report in listing_reports:
            report["status"] = new_status

    actions.sort(key=lambda a: a["action_at"])
    return actions, reports_by_listing


# ---------------------------------------------------------------------------
# Generate orders
# ---------------------------------------------------------------------------

def build_orders(listings: list[dict], members: list[dict]) -> list[dict]:
    orders = []
    member_ids = [m["member_id"] for m in members]
    order_number = 0

    for listing in listings:
        if listing["status"] != "sold" or listing["planned_sale_at"] is None:
            continue

        order_number += 1
        buyer = rng.choice(member_ids)
        while buyer == listing["seller_id"]:
            buyer = rng.choice(member_ids)

        ordered_at = listing["planned_sale_at"]
        sold_at = min(
            ordered_at + timedelta(days=rng.randint(1, 10)),
            AS_OF - timedelta(hours=1),
        )
        sold_at = max(sold_at, ordered_at)
        listing["sold_at"] = sold_at

        item_price = listing["price_eur"]
        shipping_fee = rng.choice([2.99, 3.49, 3.99, 4.49, 4.99, 5.99])
        protection_fee = round(item_price * 0.05 + 0.70, 2)
        order_total = round(item_price + shipping_fee + protection_fee, 2)

        orders.append({
            "order_id": f"O{order_number:07d}",
            "listing_id": listing["listing_id"],
            "buyer_id": buyer,
            "ordered_at": ordered_at,
            "item_price_eur": item_price,
            "shipping_fee_eur": shipping_fee,
            "buyer_protection_fee_eur": protection_fee,
            "order_total_eur": order_total,
            "payment_status": pick(PAYMENT_STATUSES),
            "delivery_status": pick(DELIVERY_STATUSES),
        })

    return orders


# ---------------------------------------------------------------------------
# Load into DuckDB
# ---------------------------------------------------------------------------

def load(members, listings, orders, reports, actions) -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH))
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")

    for table in ["members", "listings", "orders", "trust_reports", "moderation_actions"]:
        con.execute(f"DROP TABLE IF EXISTS raw.{table}")

    con.execute("""
        CREATE TABLE raw.members (
            member_id VARCHAR PRIMARY KEY,
            signup_at TIMESTAMP,
            country VARCHAR,
            age_bucket VARCHAR,
            account_status VARCHAR,
            acquisition_channel VARCHAR,
            is_verified BOOLEAN,
            email VARCHAR,
            phone VARCHAR
        )
    """)
    con.execute("""
        CREATE TABLE raw.listings (
            listing_id VARCHAR PRIMARY KEY,
            seller_id VARCHAR,
            created_at TIMESTAMP,
            category VARCHAR,
            brand VARCHAR,
            condition VARCHAR,
            price_eur DECIMAL(10, 2),
            status VARCHAR,
            sold_at TIMESTAMP,
            photo_count INTEGER,
            description_length INTEGER,
            is_authenticity_checked BOOLEAN
        )
    """)
    con.execute("""
        CREATE TABLE raw.orders (
            order_id VARCHAR PRIMARY KEY,
            listing_id VARCHAR,
            buyer_id VARCHAR,
            ordered_at TIMESTAMP,
            item_price_eur DECIMAL(10, 2),
            shipping_fee_eur DECIMAL(10, 2),
            buyer_protection_fee_eur DECIMAL(10, 2),
            order_total_eur DECIMAL(10, 2),
            payment_status VARCHAR,
            delivery_status VARCHAR
        )
    """)
    con.execute("""
        CREATE TABLE raw.trust_reports (
            report_id VARCHAR PRIMARY KEY,
            listing_id VARCHAR,
            reporter_id VARCHAR,
            reported_at TIMESTAMP,
            reason VARCHAR,
            report_source VARCHAR,
            status VARCHAR,
            details_length INTEGER
        )
    """)
    con.execute("""
        CREATE TABLE raw.moderation_actions (
            action_id VARCHAR PRIMARY KEY,
            listing_id VARCHAR,
            moderator_id VARCHAR,
            action_at TIMESTAMP,
            action_type VARCHAR,
            policy VARCHAR,
            notes_length INTEGER
        )
    """)

    con.executemany(
        "INSERT INTO raw.members VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [(m["member_id"], m["signup_at"], m["country"], m["age_bucket"],
          m["account_status"], m["acquisition_channel"], m["is_verified"],
          m["email"], m["phone"]) for m in members],
    )
    con.executemany(
        "INSERT INTO raw.listings VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [(l["listing_id"], l["seller_id"], l["created_at"], l["category"],
          l["brand"], l["condition"], l["price_eur"], l["status"],
          l["sold_at"], l["photo_count"], l["description_length"],
          l["is_authenticity_checked"]) for l in listings],
    )
    con.executemany(
        "INSERT INTO raw.orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [(o["order_id"], o["listing_id"], o["buyer_id"], o["ordered_at"],
          o["item_price_eur"], o["shipping_fee_eur"],
          o["buyer_protection_fee_eur"], o["order_total_eur"],
          o["payment_status"], o["delivery_status"]) for o in orders],
    )
    con.executemany(
        "INSERT INTO raw.trust_reports VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [(r["report_id"], r["listing_id"], r["reporter_id"], r["reported_at"],
          r["reason"], r["report_source"], r["status"], r["details_length"])
         for r in reports],
    )
    con.executemany(
        "INSERT INTO raw.moderation_actions VALUES (?, ?, ?, ?, ?, ?, ?)",
        [(a["action_id"], a["listing_id"], a["moderator_id"], a["action_at"],
          a["action_type"], a["policy"], a["notes_length"]) for a in actions],
    )

    con.execute("CHECKPOINT")
    con.close()


def main() -> None:
    members = build_members()
    listings = build_listings(members)
    reports = build_reports(listings, members)
    actions, _ = build_actions(listings, reports)
    orders = build_orders(listings, members)
    load(members, listings, orders, reports, actions)

    print(f"Generated synthetic marketplace data at {DB_PATH}")
    print(f"  members:            {len(members):>6,}")
    print(f"  listings:           {len(listings):>6,}")
    print(f"  orders:             {len(orders):>6,}")
    print(f"  trust reports:      {len(reports):>6,}")
    print(f"  moderation actions: {len(actions):>6,}")
    print("  removed listings:   "
          f"{sum(1 for l in listings if l['status'] == 'removed'):>6,}")


if __name__ == "__main__":
    main()
