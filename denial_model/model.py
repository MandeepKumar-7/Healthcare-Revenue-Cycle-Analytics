"""Evaluate a submission-time classifier with a fixed review capacity."""

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder

CATEGORIES = ["payer", "product"]
FLAGS = ["doc_gap", "auth_gap", "coverage_flag", "first_order"]
FEATURES = CATEGORIES + FLAGS


def split(ledger):
    submitted = pd.to_datetime(ledger.submitted)
    train = ledger.loc[(submitted < "2026-07-01") & ledger.denied.notna()].copy()
    test = ledger.loc[(submitted >= "2026-08-01") & (submitted < "2026-11-01")].copy()
    if train.empty or test.empty:
        raise ValueError("Both training and test periods must contain claims")
    if not ((train.decided.max() < test.submitted.min()) and test.denied.notna().all()):
        raise ValueError(
            "Training labels must be available before scoring and test outcomes complete"
        )
    return train, test


def evaluate(ledger, out):
    train, test = split(ledger)
    pipeline = make_pipeline(
        ColumnTransformer(
            [
                ("groups", OneHotEncoder(handle_unknown="ignore"), CATEGORIES),
                ("flags", "passthrough", FLAGS),
            ]
        ),
        LogisticRegression(max_iter=500),
    )
    pipeline.fit(train[FEATURES], train.denied.astype(int))
    score = pipeline.predict_proba(test[FEATURES])[:, 1]
    y = test.denied.to_numpy(dtype=int)
    # Rule-based benchmark breaks equal counts with a seeded lottery.
    rng = np.random.default_rng(87)
    rule = test[FLAGS[:3]].sum(axis=1).to_numpy(dtype=float)
    tie = rng.random(len(test))
    ranking = np.lexsort((tie, -score))
    benchmark = np.lexsort((tie, -rule))
    queue = test[["order_id", "submitted"] + FEATURES + ["denied"]].copy()
    queue["risk"] = score.round(8)
    queue["rank"] = np.argsort(ranking) + 1
    queue["rule_rank"] = np.argsort(benchmark) + 1
    queue.sort_values("rank").to_csv(out / "test_scores.csv", index=False)
    capacity = []
    for pct in [5, 10, 15, 20, 25, 30]:
        k = int(len(y) * pct / 100)
        found = int(y[ranking[:k]].sum())
        baseline = int(y[benchmark[:k]].sum())
        capacity.append(
            {
                "pct": pct,
                "review": k,
                "found": found,
                "rule": baseline,
                "precision": found / k,
                "recall": found / int(y.sum()),
                "lift": (found / k) / float(y.mean()),
            }
        )
    pd.DataFrame(capacity).to_csv(out / "capacity.csv", index=False)
    names = pipeline[0].get_feature_names_out()
    pd.DataFrame({"feature": names, "coefficient": pipeline[1].coef_[0]}).sort_values(
        "coefficient", ascending=False
    ).to_csv(out / "coefficients.csv", index=False)
    # Resample by row, keeping labels and scores paired. Conditional on the fitted model.
    aucs = []
    for _ in range(500):
        i = rng.integers(0, len(y), len(y))
        if np.unique(y[i]).size == 2:
            aucs.append(roc_auc_score(y[i], score[i]))
    return {
        "training": len(train),
        "test": len(y),
        "positives": int(y.sum()),
        "prevalence": float(y.mean()),
        "auc": float(roc_auc_score(y, score)),
        "ci": np.quantile(aucs, [0.025, 0.975]).tolist(),
        "ap": float(average_precision_score(y, score)),
        "brier": float(brier_score_loss(y, score)),
        "capacity": capacity,
    }
