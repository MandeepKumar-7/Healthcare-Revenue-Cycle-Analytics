"""Generate fictional device orders, claims and payment events in integer USD cents."""

import numpy as np
import pandas as pd

AS_OF = pd.Timestamp("2026-12-29")


def generate(n=24000, seed=802774):
    rng = np.random.default_rng(seed)

    def days(a):
        return pd.to_timedelta(a, unit="D")

    start = pd.Timestamp("2025-01-01")
    ordered = start + days(rng.integers(0, (AS_OF - start).days + 1, n))
    product = rng.choice(
        ["Pump", "Sensor kit", "Infusion set"], n, p=[0.13, 0.52, 0.35]
    )
    payer = rng.choice(
        ["Atlas", "Birch", "Cedar", "Delta"], n, p=[0.36, 0.27, 0.24, 0.13]
    )
    cents = np.select(
        [product == "Pump", product == "Sensor kit"], [350000, 28500], 16500
    )
    orders = pd.DataFrame(
        {
            "order_id": np.arange(1, n + 1),
            "ordered": ordered,
            "product": product,
            "payer": payer,
            "amount_cents": cents,
        }
    )
    ship = ordered + days(rng.integers(1, 6, n))
    submitted = ship + days(rng.integers(1, 7, n))
    doc = rng.binomial(1, 0.09, n)
    auth = (rng.random(n) < np.where(product == "Pump", 0.20, 0.06)).astype(int)
    coverage = rng.binomial(1, 0.08, n)
    new = rng.binomial(1, 0.30, n)
    # Assumptions of this simulation, never empirical payer behavior.
    logit = (
        -3.45
        + 2.1 * doc
        + 1.85 * auth
        + 1.5 * coverage
        + 0.44 * new
        + 0.38 * (payer == "Cedar")
        + 0.4 * (product == "Pump")
        + 0.5 * auth * (payer == "Birch")
        + 0.22 * (submitted >= "2026-08-01")
    )
    denied = rng.random(n) < 1 / (1 + np.exp(-logit))
    decided = submitted + days(rng.integers(2, 22, n))
    known = decided <= AS_OF
    claims = pd.DataFrame(
        {
            "order_id": orders.order_id,
            "shipped": ship,
            "submitted": submitted,
            "doc_gap": doc,
            "auth_gap": auth,
            "coverage_flag": coverage,
            "first_order": new,
            "decided": decided.where(known),
            "denied": pd.array(np.where(known, denied, np.nan), dtype="Int64"),
        }
    )
    claims = claims.loc[submitted <= AS_OF].copy()
    # A denial can be recovered after follow-up. Some balances stay unresolved.
    pay_day = decided + days(rng.integers(2, 29, n) + denied * rng.integers(16, 65, n))
    payable = rng.random(n) < np.where(denied, 0.68, 0.985)
    split = rng.random(n) < 0.19
    first = np.where(split, cents * 7 // 10, cents)
    second_day = pay_day + days(rng.integers(10, 41, n))
    receipts = []
    for d, amt in [(pay_day, first), (second_day, cents - first)]:
        mask = payable & (amt > 0) & (d <= AS_OF)
        receipts.append(
            pd.DataFrame(
                {
                    "order_id": orders.order_id[mask],
                    "paid_on": d[mask],
                    "paid_cents": amt[mask],
                }
            )
        )
    payments = pd.concat(receipts, ignore_index=True)
    payments.insert(0, "receipt_id", np.arange(1, len(payments) + 1))
    return {"orders": orders, "claims": claims, "payments": payments}
