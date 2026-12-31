"""Basic tests. Run:  python -m pytest -q   (or python tests/test_mulewatch.py)"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mulewatch.generate import generate  # noqa: E402
from mulewatch.scoring import evaluate, score_accounts, validate  # noqa: E402


def test_generator_is_deterministic():
    a, _ = generate(seed=42)
    b, _ = generate(seed=42)
    pd.testing.assert_frame_equal(a, b)


def test_scores_are_bounded_and_explained():
    tx, acc = generate(seed=42)
    s = score_accounts(tx)
    assert s["risk_score"].between(0, 100).all()
    high = s[s["risk_level"] == "high"]
    assert len(high) > 0
    assert (high["reason_codes"].str.len() > 0).all(), "every high-risk alert must carry a reason code"


def test_detects_main_patterns_on_demo_data():
    tx, acc = generate(seed=42)
    e = evaluate(score_accounts(tx), acc, ("high",))
    assert e["precision"] >= 0.6
    assert e["recall"] >= 0.6


def test_validation_rejects_missing_columns():
    try:
        validate(pd.DataFrame({"sender": ["a"], "receiver": ["b"]}))
    except ValueError:
        return
    raise AssertionError("missing columns should raise ValueError")


def test_minimal_columns_work():
    tx, _ = generate(seed=1)
    s = score_accounts(tx[["tx_id", "timestamp", "sender", "receiver", "amount"]])
    assert len(s) > 0


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("PASS", name)
