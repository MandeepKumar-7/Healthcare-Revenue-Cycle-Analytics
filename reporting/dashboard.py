"""Embed only summarized metrics and follow-up rows into an offline report."""

import json
from pathlib import Path


def render(df, stats, out):
    cells = []
    for (payer, product), g in df.groupby(["payer", "product"]):
        aged = g[g.open_cents > 0].groupby("aging").open_cents.sum().to_dict()
        cells.append(
            {
                "p": payer,
                "d": product,
                "n": len(g),
                "b": int(g.billed_cents.sum()),
                "c": int(g.cash_cents.sum()),
                "open": int(g.open_cents.sum()),
                "known": int(g.denied.count()),
                "denied": int(g.denied.sum()),
                "ages": aged,
            }
        )
    queue = df[(df.age_days > 60) & (df.open_cents > 0)].sort_values(
        ["open_cents", "age_days", "order_id"], ascending=[False, False, True]
    )
    queue = queue[
        ["order_id", "payer", "product", "age_days", "open_cents", "next_action"]
    ]
    payload = dict(
        cells=cells, queue=json.loads(queue.to_json(orient="values")), **stats
    )
    template = Path(__file__).with_name("template.html").read_text(encoding="utf-8")
    (out / "Revenue_Cycle_Dashboard.html").write_text(
        template.replace("__DATA__", json.dumps(payload, separators=(",", ":"))),
        encoding="utf-8",
    )
