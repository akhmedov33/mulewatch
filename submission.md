# Devpost submission draft - BeyondTomorrow Summit (Chapter 02)

Status: draft, not submitted. Nothing has been registered, published or submitted.

## Hackathon facts (checked 31 Dec 2026)

- Devpost deadline: Jan 3, 2027, 5:00 pm EST = Jan 4, 2027, 03:00 Tashkent (UTC+5).
- Eligibility text: "Both individual and team participation are permitted. Teams must consist of 1 to 5 members."
  The Devpost sidebar says "Team required", which conflicts with that text (see notes at the end).
- Countries: "All countries/territories, excluding standard exceptions". Devpost's standard exceptions are
  Brazil, Quebec, Cuba, Iran, North Korea, Crimea, Russia and other OFAC-designated countries. Uzbekistan is not listed.
- Mandatory materials: project title and team details; problem statement; project description and solution overview;
  key features; technology stack; GitHub repository or source-code link; demo video; presentation or pitch deck;
  screenshots or product images.
- Rules: original work; open-source tools and public APIs allowed; third-party resources must be acknowledged.
  No explicit rule on AI-tool use or disclosure was found. A disclosure is included below anyway.
- Rounds: Round 1 review Jan 5-20; shortlisted teams present live online Jan 21-25; results Jan 30, 2027.
- Prizes: $1,000 / $500 / $250 cash. The payout method is not stated on the hackathon pages. If Devpost
  administers prizes, winners claim through Devpost (PayPal, Payoneer or Wise depending on country, plus a W-8BEN
  for international individuals). Whether Payoneer payouts work for Uzbekistan was not verified.

## Project name

MuleWatch

## Tagline

Explainable detection of money-mule accounts and payment-fraud patterns for small fraud teams.

## Track

FinTech

## Problem statement

Money from scams and account takeovers is usually moved through money-mule accounts: funds arrive and are
forwarded within hours, often through networks of collectors, splitters and cash-out accounts. Large
institutions buy enterprise fraud platforms, but smaller banks, fintechs, e-wallets and payment providers
often review suspicious activity by hand in spreadsheets. Black-box model scores are also hard to justify:
an investigator needs to know why an account is suspicious before acting on it.

## Inspiration

I spent about five years in fraud prevention in banking and payments, and much of that work came down to
the same questions: did money arrive and leave quickly, who paid whom, and does the device or location
make sense? I wanted a tool that turns those analyst questions into transparent, repeatable checks that a
small team can run on its own data without paid services.

## What it does

MuleWatch takes a table of payment transactions and scores every account from 0 to 100.

- It checks 9 behavioural and network signals: rapid pass-through, fan-in (collector), fan-out (splitter),
  structuring below a reporting threshold, velocity bursts, bursts from a new device and foreign IP,
  devices shared by several accounts, unusual night activity, and links to flagged pass-through accounts
  (possible cash-out endpoints).
- Every alert comes with reason codes in plain language.
- The account investigation view shows signal strengths, the money flow over time and the transaction history.
- The network view shows money flows around one alerted account or all alerted accounts.
- The alert queue can be downloaded as CSV.
- An evaluation tab reports precision, recall and detection by pattern when labels are available.

The demo runs on synthetic data: 600 accounts, 18,133 transactions over 30 days, with injected fraud
patterns and innocent look-alike behaviour. No real customer data is used.

## How we built it

- Python and pandas for data generation, feature engineering and scoring.
- Streamlit for the analyst console, Plotly for charts, NetworkX for the money-flow graph.
- A synthetic data generator that creates normal activity, six fraud patterns, innocent look-alikes
  (small sellers, payroll-like payouts, family devices, travel) and deliberately subtle fraud variants.
- Signals are scaled to 0-1 and combined with noisy-OR, so one strong signal can raise an alert and
  several weak signals add up.
- A command-line runner and basic tests are included.
- Everything runs locally with free, open-source tools. No paid APIs or services are used.

## Challenges we ran into

- Avoiding false positives. Early versions flagged ordinary accounts that received money and spent it
  within hours, or paid many merchants. I fixed this by requiring a single large onward transfer for
  pass-through and by ignoring merchant purchases in the fan-out signal.
- Finding cash-out accounts. They only receive money, so behaviour rules miss them. A second scoring pass
  links accounts that repeatedly receive large transfers from flagged pass-through accounts.
- Keeping the evaluation honest. A first synthetic dataset was too clean and gave near-perfect scores, so I
  added innocent look-alikes and subtle fraud variants to make the results more realistic.

## Accomplishments that we're proud of

- A working end-to-end prototype: data upload, scoring, explanations, investigation view, network view,
  export and evaluation.
- Every alert is explainable with reason codes an analyst can check.
- On the synthetic demo data, high-risk alerts reach precision 0.83 and recall 0.81; across 20 random
  seeds the averages are precision 0.81 and recall 0.79.
- The prototype is honest about its limits: subtle fraud variants are mostly missed, and the results are
  clearly labelled as synthetic.

## What we learned

- Explainability is a feature, not an afterthought: reason codes make alerts usable for investigators.
- Evaluation data matters as much as the detector. Clean synthetic data hides false positives.
- Network context helps where account behaviour alone is not enough, for example for cash-out accounts.

## What's next for MuleWatch

- Detect subtle patterns: slow mules, low-volume structuring and small collectors.
- Reduce false positives on small sellers and payroll-like accounts using account profiles.
- Add graph features such as community detection and multi-hop flow tracing.
- Add a supervised model next to the rules once real labelled cases exist.
- Add case management where analyst decisions become labels.
- Pilot on anonymised real transaction data with a partner institution.

## Built with

python, pandas, numpy, streamlit, plotly, networkx

## Links (to be filled in before submission)

- GitHub repository: [not created yet - needs a public repo under github.com/akhmedov33]
- Demo video: [not uploaded yet - demo.mp4 needs to go on YouTube or another public video host]
- Live demo (optional): [not deployed - free option: Streamlit Community Cloud connected to the public repo]

## Disclosure of third-party components and AI assistance

- Open-source libraries: Python, pandas, NumPy, Streamlit, Plotly, NetworkX.
- The demo dataset is synthetic and generated by the project itself.
- The demo video narration is a synthetic text-to-speech voice.
- AI assistance was used to help write code, documentation and submission text, and to produce the demo
  video. The project idea, fraud-domain logic and final review are the entrant's responsibility.
  (The hackathon rules do not explicitly require this disclosure; it is included for transparency.)

## Team details

- Umar Akhmedov, Uzbekistan (solo entrant, if solo entry is accepted - see note below)
