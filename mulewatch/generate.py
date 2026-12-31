"""Synthetic payment-transaction generator for MuleWatch demos.

All data is artificial. Fraud patterns are injected on purpose so the
detectors can be demonstrated and measured. No real customer data is used.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

START = pd.Timestamp("2026-12-01 00:00:00")
DAYS = 30
COUNTRIES = ["UZ", "UZ", "UZ", "UZ", "KZ", "KG", "TR", "AE", "DE", "US"]
CHANNELS = ["card", "p2p", "bank_transfer", "wallet"]


def _ts(rng, day_lo=0.0, day_hi=DAYS, night_bias=False):
    day = rng.uniform(day_lo, day_hi)
    if night_bias and rng.random() < 0.6:
        hour = rng.choice([0, 1, 2, 3, 4, 23]) + rng.random()
    else:
        hour = float(np.clip(rng.normal(14, 4.5), 0, 23.99))
    d = int(day)
    return START + pd.Timedelta(days=d) + pd.Timedelta(hours=hour)


def generate(n_accounts: int = 600, seed: int = 42):
    """Return (transactions, accounts) DataFrames."""
    rng = np.random.default_rng(seed)
    accounts = []
    for i in range(n_accounts):
        accounts.append({
            "account_id": f"A{i:04d}",
            "country": rng.choice(COUNTRIES),
            "opened_days_before_start": int(rng.integers(60, 2000)),
            "primary_device": f"D{i:04d}",
            "label": "legit",
        })
    acc = pd.DataFrame(accounts)
    ids = acc["account_id"].tolist()
    dev = dict(zip(acc["account_id"], acc["primary_device"]))
    ctry = dict(zip(acc["account_id"], acc["country"]))
    merchants = [f"M{j:03d}" for j in range(40)]

    rows = []
    tid = 0

    def add(ts, sender, receiver, amount, channel, device, ip_country, label="legit", scenario=""):
        nonlocal tid
        tid += 1
        rows.append({
            "tx_id": f"T{tid:06d}",
            "timestamp": ts,
            "sender": sender,
            "receiver": receiver,
            "amount": round(float(amount), 2),
            "channel": channel,
            "device_id": device,
            "ip_country": ip_country,
            "is_fraud": int(label != "legit"),
            "scenario": scenario,
        })

    # Reserve accounts for injected patterns
    pool = list(rng.permutation(ids))
    reserved = {}
    plan = [
        ("mule_passthrough", 4, 3),   # (pattern, groups, accounts per group): victim-facing mule, cash-out, sink
        ("fan_in_collector", 3, 1),
        ("fan_out_splitter", 3, 1),
        ("structuring", 4, 1),
        ("account_takeover", 4, 1),
        ("device_farm", 2, 4),
    ]
    for name, groups, size in plan:
        reserved[name] = []
        for _ in range(groups):
            reserved[name].append([pool.pop() for _ in range(size)])
    legit_ids = pool
    labels = {}

    # Hard cases -------------------------------------------------------------
    hard = {"legit_lookalike": [pool.pop() for _ in range(14)],
            "fraud_subtle": [pool.pop() for _ in range(8)]}
    legit_ids = [a for a in legit_ids if a not in hard["legit_lookalike"]]

    # Legit lookalikes: behaviour that resembles fraud but is innocent.
    for i, a in enumerate(hard["legit_lookalike"]):
        kind = i % 4
        if kind == 0:
            # small seller / tutor: many different customers pay small amounts, money stays or is spent slowly
            t0 = _ts(rng, 14, 26)
            for v in rng.choice(pool, size=int(rng.integers(8, 12)), replace=False):
                add(t0 + pd.Timedelta(hours=float(rng.uniform(0, 44))), v, a, rng.uniform(15, 120),
                    rng.choice(["p2p", "card"]), dev[v], ctry[v], "legit", "lookalike_small_seller")
        elif kind == 1:
            # payroll / organiser: pays many people modest amounts within a day
            t0 = _ts(rng, 15, 28)
            for r in rng.choice(pool, size=int(rng.integers(8, 11)), replace=False):
                add(t0 + pd.Timedelta(hours=float(rng.uniform(0, 20))), a, r, rng.uniform(40, 300),
                    "bank_transfer", dev[a], ctry[a], "legit", "lookalike_payroll")
        elif kind == 2:
            # family device: 3 relatives use one tablet, normal amounts
            shared = f"DFAM{i}"
            fam = [a] + list(rng.choice(pool, size=2, replace=False))
            for m in fam:
                for _ in range(int(rng.integers(3, 6))):
                    add(_ts(rng, 2, 29), m, rng.choice(merchants), rng.lognormal(3.0, 0.6), "card", shared, ctry[m],
                        "legit", "lookalike_family_device")
        else:
            # travel: a few days abroad on a new phone, a handful of purchases, no burst
            t0 = _ts(rng, 16, 26)
            foreign = rng.choice(["TR", "AE", "DE"])
            for j in range(int(rng.integers(3, 6))):
                add(t0 + pd.Timedelta(hours=float(j * rng.uniform(5, 14))), a, rng.choice(merchants),
                    rng.uniform(20, 250), "card", f"DT{a[1:]}", foreign, "legit", "lookalike_travel")

    # Subtle fraud: weaker versions of the patterns, closer to normal behaviour.
    for i, a in enumerate(hard["fraud_subtle"]):
        kind = i % 4
        if kind == 0:
            # slow mule: forwards 50-70% of incoming, 8-30 hours later
            labels[a] = "mule_passthrough_subtle"
            for _ in range(int(rng.integers(2, 4))):
                victim = rng.choice(pool)
                amt = rng.uniform(600, 2500)
                t_in = _ts(rng, 14, 27)
                add(t_in, victim, a, amt, "p2p", dev[victim], ctry[victim], "mule_passthrough_subtle", "subtle_slow_mule")
                add(t_in + pd.Timedelta(hours=float(rng.uniform(8, 30))), a, rng.choice(pool), amt * rng.uniform(0.5, 0.7),
                    "bank_transfer", dev[a], ctry[a], "mule_passthrough_subtle", "subtle_slow_mule")
        elif kind == 1:
            # structuring with fewer transfers, some above the threshold
            labels[a] = "structuring_subtle"
            for _ in range(int(rng.integers(4, 7))):
                add(_ts(rng, 16, 29), a, rng.choice(pool), rng.uniform(880, 999), "bank_transfer", dev[a], ctry[a],
                    "structuring_subtle", "subtle_structuring")
            for _ in range(2):
                add(_ts(rng, 16, 29), a, rng.choice(pool), rng.uniform(1010, 1300), "bank_transfer", dev[a], ctry[a],
                    "structuring_subtle", "subtle_structuring")
        elif kind == 2:
            # small collector: 5-7 senders over 2 days, moderate amounts
            labels[a] = "fan_in_subtle"
            t0 = _ts(rng, 15, 27)
            for v in rng.choice(pool, size=int(rng.integers(5, 8)), replace=False):
                add(t0 + pd.Timedelta(hours=float(rng.uniform(0, 46))), v, a, rng.uniform(200, 700), "p2p",
                    dev[v], ctry[v], "fan_in_subtle", "subtle_collector")
        else:
            # takeover with a smaller burst from a new device in a foreign country
            labels[a] = "account_takeover_subtle"
            t0 = _ts(rng, 18, 28)
            for j in range(int(rng.integers(3, 5))):
                add(t0 + pd.Timedelta(minutes=float(j * rng.uniform(20, 50))), a, rng.choice(merchants + pool),
                    rng.uniform(150, 900), "card", f"DX{a[1:]}", rng.choice(["NG", "VN", "RO"]),
                    "account_takeover_subtle", "subtle_takeover")

    # Legit background activity
    for a in legit_ids:
        n = int(rng.poisson(28)) + 4
        for _ in range(n):
            ts = _ts(rng)
            if rng.random() < 0.55:  # purchase from merchant
                add(ts, a, rng.choice(merchants), rng.lognormal(3.2, 0.8), rng.choice(["card", "wallet"]),
                    dev[a] if rng.random() < 0.95 else f"D{a[1:]}x", ctry[a])
            elif rng.random() < 0.5:  # outgoing p2p
                add(ts, a, rng.choice(legit_ids), rng.lognormal(4.0, 0.9), rng.choice(CHANNELS), dev[a], ctry[a])
            else:  # incoming
                src = rng.choice(legit_ids)
                add(ts, src, a, rng.lognormal(4.0, 0.9), rng.choice(CHANNELS), dev[src], ctry[src])

    # Reserved accounts also have some normal history
    for groups in reserved.values():
        for grp in groups:
            for a in grp:
                for _ in range(int(rng.integers(5, 15))):
                    add(_ts(rng, 0, 12), a, rng.choice(merchants), rng.lognormal(3.0, 0.7), "card", dev[a], ctry[a])

    for a in hard["legit_lookalike"]:
        labels[a] = "legit"

    # 1. Mule pass-through: victim -> mule, mule forwards most of it within hours
    for k, (mule, cashout, sink) in enumerate(reserved["mule_passthrough"]):
        labels[mule] = "mule_passthrough"
        labels[cashout] = "mule_passthrough"
        labels[sink] = "cashout_endpoint"
        for _ in range(int(rng.integers(3, 6))):
            victim = rng.choice(legit_ids)
            amt = rng.uniform(800, 4000)
            t_in = _ts(rng, 14, 29, night_bias=True)
            add(t_in, victim, mule, amt, "p2p", dev[victim], ctry[victim], "mule_passthrough", "mule_passthrough")
            t_out = t_in + pd.Timedelta(minutes=float(rng.uniform(20, 240)))
            fwd = amt * rng.uniform(0.85, 0.97)
            add(t_out, mule, cashout, fwd, "bank_transfer", dev[mule], ctry[mule],
                "mule_passthrough", "mule_passthrough")
            add(t_out + pd.Timedelta(minutes=float(rng.uniform(15, 180))), cashout, sink, fwd * rng.uniform(0.85, 0.97),
                "bank_transfer", dev[cashout], ctry[cashout], "mule_passthrough", "mule_passthrough")

    # 2. Fan-in collector: many victims send to one collector in a short window, then lump sum out
    for (collector,) in reserved["fan_in_collector"]:
        labels[collector] = "fan_in_collector"
        t0 = _ts(rng, 15, 27)
        victims = rng.choice(legit_ids, size=int(rng.integers(9, 15)), replace=False)
        total = 0.0
        for v in victims:
            amt = rng.uniform(150, 900)
            total += amt
            add(t0 + pd.Timedelta(hours=float(rng.uniform(0, 30))), v, collector, amt, rng.choice(["p2p", "card"]),
                dev[v], ctry[v], "fan_in_collector", "fan_in_collector")
        add(t0 + pd.Timedelta(hours=float(rng.uniform(31, 40))), collector, rng.choice(legit_ids), total * 0.93,
            "bank_transfer", dev[collector], ctry[collector], "fan_in_collector", "fan_in_collector")

    # 3. Fan-out splitter: one account disperses a lump sum to many accounts quickly
    for (splitter,) in reserved["fan_out_splitter"]:
        labels[splitter] = "fan_out_splitter"
        t0 = _ts(rng, 15, 28)
        src = rng.choice(legit_ids)
        lump = rng.uniform(5000, 12000)
        add(t0, src, splitter, lump, "bank_transfer", dev[src], ctry[src], "fan_out_splitter", "fan_out_splitter")
        recips = rng.choice(legit_ids, size=int(rng.integers(8, 13)), replace=False)
        for r in recips:
            add(t0 + pd.Timedelta(hours=float(rng.uniform(0.5, 10))), splitter, r, lump / len(recips) * rng.uniform(0.8, 1.1),
                "p2p", dev[splitter], ctry[splitter], "fan_out_splitter", "fan_out_splitter")

    # 4. Structuring: many outgoing transfers just below a 1,000 reporting threshold
    for (s,) in reserved["structuring"]:
        labels[s] = "structuring"
        for _ in range(int(rng.integers(9, 16))):
            add(_ts(rng, 16, 29), s, rng.choice(legit_ids), rng.uniform(900, 999), "bank_transfer", dev[s], ctry[s],
                "structuring", "structuring")

    # 5. Account takeover: dormant-ish account, new device + foreign IP, burst of outgoing payments
    for (a,) in reserved["account_takeover"]:
        labels[a] = "account_takeover"
        t0 = _ts(rng, 18, 28, night_bias=True)
        foreign = rng.choice(["NG", "VN", "BR", "RO"])
        new_dev = f"DX{a[1:]}"
        for j in range(int(rng.integers(6, 11))):
            add(t0 + pd.Timedelta(minutes=float(j * rng.uniform(4, 15))), a, rng.choice(merchants + legit_ids),
                rng.uniform(200, 1500), rng.choice(["card", "wallet"]), new_dev, foreign,
                "account_takeover", "account_takeover")

    # 6. Device farm: several accounts operated from one device, cycling funds
    for gi, grp in enumerate(reserved["device_farm"]):
        shared = f"DFARM{gi}"
        for a in grp:
            labels[a] = "device_farm"
        for _ in range(int(rng.integers(10, 16))):
            s, r = rng.choice(grp, size=2, replace=False)
            add(_ts(rng, 15, 29), s, r, rng.uniform(300, 2500), "p2p", shared, ctry[s], "device_farm", "device_farm")
        for a in grp:
            src = rng.choice(legit_ids)
            add(_ts(rng, 14, 20), src, a, rng.uniform(1000, 3000), "p2p", dev[src], ctry[src], "device_farm", "device_farm")

    tx = pd.DataFrame(rows).sort_values("timestamp").reset_index(drop=True)
    tx["tx_id"] = [f"T{i:06d}" for i in range(1, len(tx) + 1)]
    acc["label"] = acc["account_id"].map(labels).fillna("legit")
    acc["opened_at"] = START - pd.to_timedelta(acc["opened_days_before_start"], unit="D")
    acc = acc.drop(columns=["opened_days_before_start"])
    return tx, acc


if __name__ == "__main__":
    import pathlib
    out = pathlib.Path(__file__).resolve().parents[1] / "data"
    out.mkdir(exist_ok=True)
    tx, acc = generate()
    tx.to_csv(out / "sample_transactions.csv", index=False)
    acc.to_csv(out / "sample_accounts.csv", index=False)
    print(len(tx), "transactions;", len(acc), "accounts;", int((acc.label != "legit").sum()), "fraud-labelled accounts")
