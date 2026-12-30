"""Rebuild both studies from the same simulated source events."""

import json
from pathlib import Path

from denial_model.model import evaluate
from reporting.dashboard import render
from reporting.pipeline import build, export
from reporting.simulate import AS_OF, generate


def main():
    root = Path(__file__).resolve().parent
    out = root / "outputs"
    out.mkdir(exist_ok=True)
    tables = generate()
    ledger = build(tables)
    for name, df in tables.items():
        df.to_csv(out / f"{name}.csv", index=False)
    stats = {
        "snapshot": str(AS_OF.date()),
        "ledger": export(ledger, out),
        "model": evaluate(ledger, out),
    }
    (out / "metrics.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    render(ledger, stats, out)
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
