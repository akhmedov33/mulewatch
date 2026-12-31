"""Explainable, rule-and-statistics based account risk scoring.

Every alert carries human-readable reason codes, so an analyst can see
*why* an account was flagged. No paid APIs, no external models.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = ["tx_id", "timestamp", "sender", "receiver", "amount"]
REPORTING_THRESHOLD = 1000.0
PASSTHROUGH_MIN_AMOUNT = 500.0

# Weight of each signal in the 0-100 risk score.
# Strength of each signal (max contribution, in points). Signals are combined with
# noisy-OR: score = 100 * (1 - prod(1 - strength_k * signal_k)).
WEIGHTS = {
    "rapid_passthrough": 85,
    "fan_in": 80,
    "fan_out": 75,
    "structuring": 85,
    "velocity_burst": 45,
    "new_device_foreign_ip": 85,
    "shared_device": 75,
    "night_activity": 15,
    "linked_to_mule": 70,
}

REASON_TEXT = {
    "rapid_passthrough": "Funds forwarded onward within hours of arriving (pass-through / mule behaviour)",
    "fan_in": "Many different senders paid this account in a short window (collector)",
    "fan_out": "Money split out to many different receivers in a short window (splitter)",
    "structuring": "Repeated outgoing transfers just below the reporting threshold",
    "velocity_burst": "Sudden burst of transactions far above the account's normal pace",
    "new_device_foreign_ip": "Outgoing burst from a never-seen device and a foreign IP country",
    "shared_device": "Device shared with several other accounts (possible device farm)",
    "night_activity": "Unusually high share of activity between 00:00 and 05:00",
    "linked_to_mule": "Received repeated large transfers from an account flagged for pass-through (possible cash-out endpoint)",
}


def validate(tx: pd.DataFrame) -> pd.DataFrame:
    missing = [c for c in REQUIRED_COLUMNS if c not in tx.columns]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")
    tx = tx.copy()
    tx["timestamp"] = pd.to_datetime(tx["timestamp"])
    tx["amount"] = pd.to_numeric(tx["amount"], errors="coerce")
    tx = tx.dropna(subset=["timestamp", "amount", "sender", "receiver"])
    for col, default in [("channel", "unknown"), ("device_id", ""), ("ip_country", "")]:
        if col not in tx.columns:
            tx[col] = default
    tx["device_id"] = tx["device_id"].fillna("").astype(str)
    tx["ip_country"] = tx["ip_country"].fillna("").astype(str)
    return tx.sort_values("timestamp").reset_index(drop=True)


def _max_unique_in_window(times: np.ndarray, parties: np.ndarray, hours: float) -> int:
    """Max number of distinct counterparties inside any sliding window."""
    if len(times) == 0:
        return 0
    best = 0
    w = np.timedelta64(int(hours * 60), "m")
    j = 0
    for i in range(len(times)):
        while times[i] - times[j] > w:
            j += 1
        best = max(best, len(set(parties[j:i + 1])))
    return best


def _max_count_in_window(times: np.ndarray, hours: float) -> int:
    if len(times) == 0:
        return 0
    w = np.timedelta64(int(hours * 60), "m")
    j, best = 0, 0
    for i in range(len(times)):
        while times[i] - times[j] > w:
            j += 1
        best = max(best, i - j + 1)
    return best


EARLY_CUTOFF = None


def account_features(tx: pd.DataFrame) -> pd.DataFrame:
    global EARLY_CUTOFF
    tx = validate(tx)
    t_min, t_max = tx["timestamp"].min(), tx["timestamp"].max()
    EARLY_CUTOFF = t_min + (t_max - t_min) * 0.4
    accounts = pd.Index(sorted(set(tx["sender"]) | set(tx["receiver"])), name="account_id")
    # Only score customer accounts, not merchants (merchant ids start with "M" and never send).
    senders = set(tx["sender"])
    accounts = pd.Index([a for a in accounts if a in senders or not str(a).startswith("M")], name="account_id")

    # Home country / primary device: most frequent values where the account is the sender.
    home_country, primary_device = {}, {}
    for a, g in tx.groupby("sender"):
        early = g[g["timestamp"] <= EARLY_CUTOFF]
        if len(early):
            g = early  # baseline = behaviour before the later part of the period
        c = g.loc[g["ip_country"] != "", "ip_country"]
        home_country[a] = c.mode().iloc[0] if len(c) else ""
        d = g.loc[g["device_id"] != "", "device_id"]
        primary_device[a] = d.mode().iloc[0] if len(d) else ""

    device_accounts = (
        tx[tx["device_id"] != ""].groupby("device_id")["sender"].nunique().to_dict()
    )

    feats = []
    in_groups = dict(tuple(tx.groupby("receiver")))
    out_groups = dict(tuple(tx.groupby("sender")))

    for a in accounts:
        inc = in_groups.get(a, tx.iloc[0:0])
        out = out_groups.get(a, tx.iloc[0:0])
        f = {"account_id": a, "in_count": len(inc), "out_count": len(out),
             "in_amount": float(inc["amount"].sum()), "out_amount": float(out["amount"].sum())}

        # Rapid pass-through: incoming payment followed within 6h by outgoing >= 70% of it.
        passed, checked, dwell = 0, 0, []
        if len(inc) and len(out):
            ot = out["timestamp"].values
            oa = out["amount"].values
            for t_in, amt_in in zip(inc["timestamp"].values, inc["amount"].values):
                if amt_in < PASSTHROUGH_MIN_AMOUNT:
                    continue
                checked += 1
                mask = (ot > t_in) & (ot <= t_in + np.timedelta64(6, "h"))
                # a single onward transfer of at least 70% of the incoming amount
                if mask.any() and (oa[mask] >= 0.7 * amt_in).any():
                    passed += 1
                    first = ot[mask].min()
                    dwell.append((first - t_in) / np.timedelta64(1, "h"))
        f["passthrough_events"] = passed
        f["passthrough_ratio"] = passed / checked if checked else 0.0
        f["median_dwell_hours"] = float(np.median(dwell)) if dwell else np.nan

        f["max_unique_senders_48h"] = _max_unique_in_window(inc["timestamp"].values, inc["sender"].values, 48)
        peers = out[~out["receiver"].astype(str).str.startswith("M")]  # merchant purchases are not dispersion
        f["max_unique_receivers_24h"] = _max_unique_in_window(peers["timestamp"].values, peers["receiver"].values, 24)

        outs = out["amount"]
        near = outs[(outs >= 0.85 * REPORTING_THRESHOLD) & (outs < REPORTING_THRESHOLD)]
        f["near_threshold_count"] = int(len(near))

        allt = np.sort(np.concatenate([inc["timestamp"].values, out["timestamp"].values]))
        f["max_tx_1h"] = _max_count_in_window(allt, 1)
        f["tx_count"] = len(allt)

        # New device + foreign IP: outgoing payments from a device the account never
        # used in its earlier history (first 40% of the observation period), from an IP
        # country different from the account's usual one.
        nd = 0
        if len(out):
            hc = home_country.get(a, "")
            known = set(out.loc[out["timestamp"] <= EARLY_CUTOFF, "device_id"]) - {""}
            late = out[out["timestamp"] > EARLY_CUTOFF]
            burst = _max_count_in_window(late["timestamp"].values, 3)
            for d, c in zip(late["device_id"], late["ip_country"]):
                if d and d not in known and c and hc and c != hc:
                    nd += 1
            if burst < 4:
                nd = 0  # a new device alone is normal; it matters with a burst
        f["new_device_foreign_count"] = nd

        devs = set(out.loc[out["device_id"] != "", "device_id"])
        f["max_accounts_per_device"] = max([device_accounts.get(d, 1) for d in devs], default=1)

        hours = pd.to_datetime(pd.Series(allt)).dt.hour if len(allt) else pd.Series(dtype=int)
        f["night_share"] = float(((hours < 5)).mean()) if len(hours) else 0.0
        feats.append(f)
    return pd.DataFrame(feats)


def _scale(x, lo, hi):
    return float(np.clip((x - lo) / (hi - lo), 0, 1))


def score_accounts(tx: pd.DataFrame) -> pd.DataFrame:
    f = account_features(tx)
    rows = []
    for r in f.itertuples(index=False):
        s = {}
        s["rapid_passthrough"] = _scale(r.passthrough_events, 0, 2) * (1.0 if r.passthrough_ratio >= 0.5 else 0.4)
        s["fan_in"] = _scale(r.max_unique_senders_48h, 4, 9)
        s["fan_out"] = _scale(r.max_unique_receivers_24h, 4, 8)
        s["structuring"] = _scale(r.near_threshold_count, 3, 9)
        # burst relative to account size
        s["velocity_burst"] = _scale(r.max_tx_1h, 3, 7)
        s["new_device_foreign_ip"] = _scale(r.new_device_foreign_count, 1, 5)
        s["shared_device"] = _scale(r.max_accounts_per_device, 1, 4)
        s["night_activity"] = _scale(r.night_share, 0.25, 0.6) if r.tx_count >= 5 else 0.0

        prod = 1.0
        for k, v in s.items():
            prod *= 1.0 - (WEIGHTS[k] / 100.0) * v
        score = float(min(100.0, 100.0 * (1.0 - prod)))
        reasons = [k for k, v in sorted(s.items(), key=lambda kv: -WEIGHTS[kv[0]] * kv[1]) if v >= 0.34]
        level = "high" if score >= 70 else "medium" if score >= 45 else "low"
        rows.append({
            "account_id": r.account_id,
            "risk_score": round(score, 1),
            "risk_level": level,
            "reason_codes": "; ".join(reasons),
            "reasons": " | ".join(REASON_TEXT[k] for k in reasons),
            **{f"sig_{k}": round(v, 2) for k, v in s.items()},
            "in_count": r.in_count, "out_count": r.out_count,
            "in_amount": round(r.in_amount, 2), "out_amount": round(r.out_amount, 2),
            "passthrough_events": r.passthrough_events,
            "median_dwell_hours": None if np.isnan(r.median_dwell_hours) else round(r.median_dwell_hours, 2),
            "max_unique_senders_48h": r.max_unique_senders_48h,
            "max_unique_receivers_24h": r.max_unique_receivers_24h,
            "near_threshold_count": r.near_threshold_count,
            "max_tx_1h": r.max_tx_1h,
            "max_accounts_per_device": r.max_accounts_per_device,
        })
    res = pd.DataFrame(rows)

    # Second pass: network link. Accounts that receive >= 2 large transfers from an
    # account flagged for rapid pass-through are possible cash-out endpoints.
    txv = validate(tx)
    mules = set(res.loc[res["sig_rapid_passthrough"] >= 0.5, "account_id"])
    flows = txv[txv["sender"].isin(mules) & (txv["amount"] >= PASSTHROUGH_MIN_AMOUNT)]
    linked = flows.groupby("receiver").size()
    linked = set(linked[linked >= 2].index) - mules
    for i in res.index[res["account_id"].isin(linked)]:
        old = res.at[i, "risk_score"] / 100.0
        new = 1.0 - (1.0 - old) * (1.0 - WEIGHTS["linked_to_mule"] / 100.0)
        res.at[i, "risk_score"] = round(100.0 * new, 1)
        rc = [c for c in str(res.at[i, "reason_codes"]).split("; ") if c]
        res.at[i, "reason_codes"] = "; ".join(rc + ["linked_to_mule"])
        res.at[i, "reasons"] = " | ".join([REASON_TEXT[c] for c in rc + ["linked_to_mule"]])
        res.at[i, "sig_linked_to_mule"] = 1.0
    if "sig_linked_to_mule" not in res.columns:
        res["sig_linked_to_mule"] = 0.0
    res["sig_linked_to_mule"] = res["sig_linked_to_mule"].fillna(0.0)
    res["risk_level"] = res["risk_score"].map(lambda x: "high" if x >= 70 else "medium" if x >= 45 else "low")
    return res.sort_values("risk_score", ascending=False).reset_index(drop=True)


def evaluate(scores: pd.DataFrame, accounts: pd.DataFrame, alert_level=("high", "medium")) -> dict:
    """Account-level precision / recall against known labels (synthetic demo data only)."""
    m = scores.merge(accounts[["account_id", "label"]], on="account_id", how="left")
    m["label"] = m["label"].fillna("legit")
    pred = m["risk_level"].isin(alert_level)
    actual = m["label"] != "legit"
    tp = int((pred & actual).sum())
    fp = int((pred & ~actual).sum())
    fn = int((~pred & actual).sum())
    tn = int((~pred & ~actual).sum())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    by_pattern = (
        m[actual].assign(detected=pred[actual]).groupby("label")["detected"].agg(["sum", "count"])
        .rename(columns={"sum": "detected", "count": "total"}).reset_index()
    )
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": precision, "recall": recall, "f1": f1,
            "by_pattern": by_pattern, "merged": m}
