# Demo video script - MuleWatch (target length 2-3 minutes)

Narration is synthetic (Microsoft Edge neural TTS voice en-US-AndrewNeural), generated on the box.
Visuals: title card, screen recording of the local Streamlit app, closing card.

## 1. Title card (about 8 s)
Hi, I'm Umar Akhmedov, a Python developer from Uzbekistan. This is MuleWatch, an explainable tool for detecting money-mule accounts and payment-fraud patterns.

## 2. Overview (about 20 s)
MuleWatch is built for fraud analysts at smaller banks, fintechs and payment providers. The demo uses synthetic data only: six hundred accounts and about eighteen thousand transactions over thirty days. Fraud patterns were injected on purpose, together with innocent behaviour that can look similar. The overview shows how many accounts are high or medium risk, the score distribution, and the most common reason codes.

## 3. Alert queue (about 16 s)
The alert queue lists the accounts above the selected threshold. Each row has a risk score and reason codes written in plain language, so an analyst can see why the account was flagged. The queue can be downloaded as a CSV for case management.

## 4. Account investigation (about 23 s)
Here is account A0507, scored 85.5 and marked high risk. The reason is rapid pass-through: funds were forwarded onward within hours of arriving, five times. The signal strengths show which rules fired. Below, the timeline shows incoming payments, each followed quickly by an outgoing transfer of almost the same amount. That is classic mule behaviour.

## 5. Network (about 22 s)
The network view follows the money. Around one mule account we see its counterparties, including the cash-out account that received the forwarded funds. A second scoring pass links cash-out accounts that repeatedly receive large transfers from a pass-through account. Switching to all alerted accounts shows the wider picture.

## 6. Evaluation (about 20 s)
On this synthetic dataset, high-risk alerts reach a precision of 0.83 and a recall of 0.81. Across twenty random seeds, the averages are 0.81 precision and 0.79 recall. The classic patterns are detected, but deliberately subtle versions, such as slow mules, are mostly missed. That is the next thing to improve. These numbers describe synthetic data, not real-world performance.

## 7. How scoring works (about 16 s)
The scoring is transparent. Nine signals are scaled from zero to one and combined, so one strong signal can raise an alert and several weak signals add up. An analyst can read every reason, challenge it, and tune the thresholds. MuleWatch supports the analyst; it does not make the final decision about a customer.

## 8. Closing card (about 10 s)
MuleWatch is built with Python, pandas, Streamlit, Plotly and NetworkX, and uses no paid services. Next, I plan to detect subtle patterns, reduce false positives, and test on anonymised real data. Thank you for watching.
