"""Command-line runner: score a CSV and write the alert queue.

Examples:
  python -m mulewatch.cli --demo
  python -m mulewatch.cli --input my_transactions.csv --out alerts.csv
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from mulewatch.generate import generate
from mulewatch.scoring import evaluate, score_accounts, validate


def main() -> None:
    p = argparse.ArgumentParser(description="MuleWatch account risk scoring")
    p.add_argument("--demo", action="store_true", help="use the built-in synthetic dataset")
    p.add_argument("--input", type=Path, help="transactions CSV")
    p.add_argument("--labels", type=Path, help="optional accounts CSV with labels for evaluation")
    p.add_argument("--out", type=Path, default=Path("alerts.csv"))
    p.add_argument("--levels", nargs="+", default=["high"], choices=["high", "medium", "low"])
    a = p.parse_args()

    accounts = None
    if a.demo or not a.input:
        tx, accounts = generate()
    else:
        tx = validate(pd.read_csv(a.input))
        if a.labels:
            accounts = pd.read_csv(a.labels)

    scores = score_accounts(tx)
    alerts = scores[scores["risk_level"].isin(a.levels)]
    alerts.to_csv(a.out, index=False)
    print(f"Transactions: {len(tx):,} | Accounts scored: {len(scores):,} | Alerts ({'/'.join(a.levels)}): {len(alerts)}")
    print(alerts[["account_id", "risk_score", "risk_level", "reason_codes"]].head(15).to_string(index=False))
    print(f"Saved: {a.out}")
    if accounts is not None:
        e = evaluate(scores, accounts, tuple(a.levels))
        print(f"Evaluation on synthetic labels: precision={e['precision']:.3f} recall={e['recall']:.3f} "
              f"f1={e['f1']:.3f} (tp={e['tp']} fp={e['fp']} fn={e['fn']} tn={e['tn']})")
        print(e["by_pattern"].to_string(index=False))


if __name__ == "__main__":
    main()
