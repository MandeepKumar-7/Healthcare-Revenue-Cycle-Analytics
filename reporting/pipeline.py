"""Build an as-of snapshot and stop publication on invalid ledger data."""

import sqlite3
from pathlib import Path

import pandas as pd

from .simulate import AS_OF


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def build(tables):
    orders, claims, payments = (tables[k] for k in ("orders", "claims", "payments"))
    for df, key in [
        (orders, "order_id"),
        (claims, "order_id"),
        (payments, "receipt_id"),
    ]:
        check(df[key].notna().all() and df[key].is_unique, f"invalid key {key}")
    check(claims.order_id.isin(orders.order_id).all(), "orphan claim")
    check(payments.order_id.isin(claims.order_id).all(), "orphan payment")
    check(
        orders.ordered.notna().all() and (orders.ordered <= AS_OF).all(),
        "invalid order date",
    )
    for amounts in [orders.amount_cents, payments.paid_cents]:
        check(
            pd.api.types.is_integer_dtype(amounts) and amounts.notna().all(),
            "amounts must be integer cents",
        )
    check(claims.denied.dropna().isin([0, 1]).all(), "invalid outcome")
    check(
        (orders.amount_cents > 0).all() and (payments.paid_cents > 0).all(),
        "invalid amount",
    )
    c = claims.merge(orders, on="order_id")
    check(
        (
            (c.ordered <= c.shipped)
            & (c.shipped <= c.submitted)
            & (c.submitted <= AS_OF)
        ).all(),
        "invalid fulfillment timeline",
    )
    check((c.denied.isna() == c.decided.isna()).all(), "unknown outcome mismatch")
    check(
        (c.decided.isna() | ((c.submitted <= c.decided) & (c.decided <= AS_OF))).all(),
        "bad decision date",
    )
    p = payments.merge(claims, on="order_id")
    check(((p.paid_on >= p.decided) & (p.paid_on <= AS_OF)).all(), "bad receipt date")
    with sqlite3.connect(":memory:") as db:
        for name, df in tables.items():
            raw = df.copy()
            for col in raw.select_dtypes("datetime"):
                raw[col] = raw[col].dt.strftime("%Y-%m-%d")
            raw.to_sql(name, db, index=False)
        sql = Path(__file__).with_name("ledger.sql").read_text()
        df = pd.read_sql_query(sql, db, params={"as_of": AS_OF.date().isoformat()})
    check(
        df.order_id.is_unique and len(df) == len(orders), "duplicate order after join"
    )
    check((df.open_cents >= 0).all(), "overpayment")
    check(df.billed_cents.sum() == c.amount_cents.sum(), "charge mismatch")
    check(df.cash_cents.sum() == payments.paid_cents.sum(), "receipt mismatch")
    check(
        df.billed_cents.sum() == df.cash_cents.sum() + df.open_cents.sum(),
        "ledger out of balance",
    )
    for col in (
        "denied",
        "first_order",
        "coverage_flag",
        "doc_gap",
        "auth_gap",
        "age_days",
    ):
        df[col] = df[col].astype("Int64")
    return df


def export(df, out):
    df.to_csv(out / "ledger.csv", index=False)
    queue = df[(df.age_days > 60) & (df.open_cents > 0)].sort_values(
        ["open_cents", "age_days", "order_id"], ascending=[False, False, True]
    )
    queue[
        [
            "order_id",
            "payer",
            "product",
            "submitted",
            "open_cents",
            "age_days",
            "next_action",
        ]
    ].to_csv(out / "follow_up.csv", index=False)
    return {
        "orders": len(df),
        "claims": int(df.submitted.count()),
        "decided": int(df.denied.count()),
        "denied": int(df.denied.sum()),
        "billed": int(df.billed_cents.sum()),
        "cash": int(df.cash_cents.sum()),
        "outstanding": int(df.open_cents.sum()),
        "overdue": int(queue.open_cents.sum()),
        "followups": len(queue),
    }
