# MuleWatch

**Explainable detection of money-mule accounts and payment-fraud patterns.**

MuleWatch is a prototype analyst console. It reads a table of payment transactions, gives every account a
risk score from 0 to 100, and explains every alert with plain-language reason codes. It also shows the
money-flow network around alerted accounts.

Built for the BeyondTomorrow Summit hackathon (Chapter 02), FinTech track, by Umar Akhmedov.

> All demo data is **synthetic**. No real customer data is used. Scores are decision support for a human
> analyst, not automated decisions about customers.

## Features

- Built-in synthetic demo dataset, or upload your own transactions CSV.
- 9 transparent signals: rapid pass-through, fan-in, fan-out, structuring, velocity burst,
  new device + foreign IP, shared device, night activity, and links to flagged pass-through accounts.
- Reason codes for every alert, plus a per-account view of signal strengths and money flow over time.
- Network graph around one alerted account or all alerted accounts.
- Alert queue export to CSV.
- Evaluation tab with precision, recall and detection by pattern (when labels are available).
- Command-line mode for batch scoring.

## Quick start

~~~bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# optional: regenerate the synthetic demo data
python -m mulewatch.generate

# web app
streamlit run app.py

# command line
python -m mulewatch.cli --demo --out output/alerts.csv
python -m mulewatch.cli --input data/sample_transactions.csv --labels data/sample_accounts.csv
~~~

## Input format

Required columns: `tx_id, timestamp, sender, receiver, amount`

Optional columns: `channel, device_id, ip_country`

Merchant receivers can be marked with ids starting with `M`; they are ignored by the fan-out signal.
Labels for evaluation go in a separate CSV with columns `account_id, label` (`legit` or a fraud label).

## How scoring works

Each signal is scaled to 0-1. Signals are combined with noisy-OR:

`risk = 100 x (1 - product over k of (1 - strength_k x signal_k))`

So one strong, specific signal can raise an alert, and several weak signals add up.
Risk levels: high >= 70, medium >= 45, low otherwise.

A second pass links accounts that received at least two large transfers from an account flagged for
rapid pass-through (possible cash-out endpoints).

## Results on the synthetic demo data

Demo dataset (seed 42): 600 accounts, 18,133 transactions, 42 fraud-labelled accounts.
The generator also adds innocent look-alikes (small sellers, payroll-like payouts, family devices,
travel abroad) and deliberately subtle fraud variants.

| Alert level | Precision | Recall | TP | FP | FN |
|---|---|---|---|---|---|
| high | 0.83 | 0.81 | 34 | 7 | 8 |
| high + medium | 0.63 | 0.83 | 35 | 21 | 7 |

Across 20 random seeds (high alerts): average precision 0.81, average recall 0.79
(see `output/evaluation_20_seeds.csv`).

The classic patterns are detected. The subtle variants (slow mules, low-volume structuring,
small collectors, small takeovers) are mostly missed. Most false positives are innocent look-alikes.
These results describe synthetic data only; real-world performance must be measured on real,
investigated cases.

## Tests

~~~bash
python tests/test_mulewatch.py
~~~

## Project layout

~~~
app.py                     Streamlit analyst console
mulewatch/generate.py      synthetic data generator
mulewatch/scoring.py       features, signals, scoring, evaluation
mulewatch/cli.py           command-line runner
data/                      generated synthetic CSVs
tests/                     basic tests
screenshots/               app screenshots
MuleWatch_pitch_deck.pptx  pitch deck (also as MuleWatch_pitch_deck.pdf)
submission.md              Devpost submission text
demo_script.md             demo video script
demo.mp4                   demo video (screen recording + synthetic narration)
~~~

## Limitations

- Thresholds and signal strengths are hand-tuned on synthetic data.
- Device and IP signals need those columns; without them those signals stay at 0.
- No real data has been used or tested yet.

## Third-party components

Python, pandas, NumPy, Streamlit, Plotly, NetworkX (open source).
The demo video narration uses a synthetic text-to-speech voice (Microsoft Edge neural TTS).
Parts of the code, text and video production were prepared with AI assistance and reviewed for the submission.
