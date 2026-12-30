import sqlite3
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from denial_model.model import FEATURES, evaluate, split
from reporting.pipeline import build, export
from reporting.simulate import generate


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = generate()
        cls.df = build(cls.tables)

    def test_reconcile_to_sources(self):
        d = self.df
        self.assertEqual(len(d), 24000)
        self.assertTrue(d.order_id.is_unique)
        self.assertEqual(d.cash_cents.sum(), self.tables["payments"].paid_cents.sum())
        self.assertEqual(d.billed_cents.sum(), d.open_cents.sum() + d.cash_cents.sum())
        self.assertEqual(d.loc[d.submitted.isna(), "open_cents"].sum(), 0)

    def test_duplicate(self):
        tables = generate(500)
        tables["orders"] = pd.concat([tables["orders"]] * 2)
        with self.assertRaisesRegex(ValueError, "invalid key"):
            build(tables)

    def test_orphan_payment(self):
        t = generate(500)
        t["payments"].loc[0, "order_id"] = -1
        with self.assertRaisesRegex(ValueError, "orphan payment"):
            build(t)

    def test_invalid_date(self):
        t = generate(500)
        t["payments"].loc[0, "paid_on"] = pd.Timestamp("2024-01-01")
        with self.assertRaisesRegex(ValueError, "bad receipt date"):
            build(t)

    def test_overpayment(self):
        t = generate(500)
        t["payments"].loc[0, "paid_cents"] = 99999999
        with self.assertRaisesRegex(ValueError, "overpayment"):
            build(t)

    def test_age_cutoff(self):
        with tempfile.TemporaryDirectory() as td:
            export(self.df, Path(td))
            actual = pd.read_csv(Path(td) / "follow_up.csv")
            eligible = self.df.query(
                "age_days > 60 and open_cents > 0", engine="python"
            )
            self.assertEqual(set(actual.order_id), set(eligible.order_id))
            self.assertEqual(len(actual), 996)

    def test_sql_port_matches_ledger(self):
        with sqlite3.connect(":memory:") as db:
            for name, table in self.tables.items():
                table.to_sql(name, db, index=False)
            sql = (
                Path(__file__).resolve().parents[1] / "integrations/databricks.sql"
            ).read_text()
            agg = pd.read_sql_query(sql, db)
        self.assertEqual(len(agg), 12)
        for row in agg.itertuples():
            d = self.df[
                (self.df.payer == row.payer) & (self.df["product"] == row.product)
            ]
            self.assertEqual(d.denied.count(), row.decisions)
            self.assertEqual(d.open_cents.sum(), row.open_cents)
            self.assertEqual(
                d.loc[d.age_days > 60, "open_cents"].sum(), row.over_60_cents
            )

    def test_future_leakage(self):
        train, test = split(self.df)
        self.assertLess(train.decided.max(), test.submitted.min())
        self.assertFalse(set(train.order_id) & set(test.order_id))
        self.assertEqual(
            set(FEATURES),
            {"doc_gap", "auth_gap", "coverage_flag", "first_order", "payer", "product"},
        )

    def test_model_at_equal_capacity(self):
        with tempfile.TemporaryDirectory() as td:
            result = evaluate(self.df, Path(td))
            self.assertEqual(result["test"], 3079)
            self.assertAlmostEqual(result["auc"], 0.768, places=3)
            r = result["capacity"][1]
            self.assertEqual((r["review"], r["found"], r["rule"]), (307, 121, 103))

    def test_invalid_outcome(self):
        t = generate(500)
        t["claims"].loc[t["claims"].index[0], "denied"] = 2
        with self.assertRaisesRegex(ValueError, "invalid outcome"):
            build(t)

    def test_fractional_cents(self):
        t = generate(500)
        t["orders"]["amount_cents"] = t["orders"].amount_cents + 0.5
        with self.assertRaisesRegex(ValueError, "integer cents"):
            build(t)

    def test_future_order(self):
        t = generate(500)
        t["orders"].loc[0, "ordered"] = pd.Timestamp("2027-01-01")
        with self.assertRaisesRegex(ValueError, "invalid order date"):
            build(t)

    def test_missing_holdout(self):
        with self.assertRaisesRegex(ValueError, "training and test periods"):
            split(self.df.loc[self.df.submitted < "2026-07-01"])

    def test_delayed_label(self):
        d = self.df.copy()
        i = d.index[d.submitted < "2026-07-01"][0]
        d.loc[i, "decided"] = "2026-08-15"
        with self.assertRaisesRegex(ValueError, "Training labels"):
            split(d)
