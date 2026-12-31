
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

NAVY = RGBColor(0x0F, 0x1E, 0x3D)
RED = RGBColor(0xE5, 0x48, 0x4D)
GREY = RGBColor(0x4B, 0x55, 0x63)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT = RGBColor(0xF3, 0xF5, 0xF9)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
S = "/workspace/earning-system/hackathons/beyondtomorrow/screenshots/"

def bg(slide, color):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color

def text(slide, s, x, y, w, h, size=20, bold=False, color=NAVY, align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    lines = s.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = line
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
        r.font.name = "Inter"
        p.space_after = Pt(6)
    return tb

def bullets(slide, items, x, y, w, h, size=20, color=NAVY):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = "•  " + it
        r.font.size = Pt(size)
        r.font.color.rgb = color
        r.font.name = "Inter"
        p.space_after = Pt(10)

def header(slide, title, sub=None):
    bg(slide, WHITE)
    bar = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(0.18), Inches(7.5))
    bar.fill.solid(); bar.fill.fore_color.rgb = RED; bar.line.fill.background()
    text(slide, title, 0.6, 0.35, 12, 0.9, 34, True, NAVY)
    if sub:
        text(slide, sub, 0.6, 1.15, 12, 0.6, 18, False, GREY)

# 1 Title
s = prs.slides.add_slide(BLANK); bg(s, NAVY)
text(s, "MuleWatch", 0.9, 2.0, 11, 1.3, 66, True, WHITE)
text(s, "Explainable detection of money-mule accounts and payment-fraud patterns", 0.9, 3.3, 11, 0.8, 26, False, RGBColor(0xC9, 0xD3, 0xE6))
text(s, "BeyondTomorrow Summit - Chapter 02  |  Track: FinTech\nUmar Akhmedov  |  Uzbekistan  |  github.com/akhmedov33", 0.9, 5.4, 11, 1.2, 18, False, RGBColor(0xC9, 0xD3, 0xE6))

# 2 Problem
s = prs.slides.add_slide(BLANK); header(s, "The problem", "Fraud losses increasingly move through money-mule accounts")
bullets(s, [
    "Scam and account-takeover proceeds are moved through mule accounts: money arrives and is forwarded within hours.",
    "Mules work in networks: collectors receive from many victims, splitters disperse funds, cash-out accounts receive the proceeds.",
    "Small banks, fintechs and payment providers often review alerts manually in spreadsheets.",
    "Black-box models are hard to justify to investigators and regulators; analysts need to know WHY an account is suspicious.",
], 0.7, 2.0, 12, 4.8, 22)

# 3 Solution
s = prs.slides.add_slide(BLANK); header(s, "The solution", "An analyst console that scores accounts and explains every alert")
bullets(s, [
    "Upload a transaction CSV (or use the built-in synthetic demo).",
    "Each account gets a 0-100 risk score from 9 transparent behavioural and network signals.",
    "Every alert carries reason codes in plain language.",
    "Account investigation view: signal strengths, money flow over time, full transaction history.",
    "Network view of money flows around alerted accounts.",
    "Alert queue export to CSV for case management.",
], 0.7, 2.0, 6.2, 5, 19)
s.shapes.add_picture(S + "01_overview.png", Inches(7.1), Inches(2.0), width=Inches(5.8))

# 4 How it works
s = prs.slides.add_slide(BLANK); header(s, "How it works", "Signals combined with noisy-OR: one strong signal can raise an alert, weak signals add up")
rows = [
    ("rapid_passthrough", "Incoming payment of 500+ forwarded onward (>=70%) within 6 hours"),
    ("fan_in / fan_out", "Many distinct senders in 48h / many distinct receivers in 24h"),
    ("structuring", "Repeated outgoing transfers just below a reporting threshold"),
    ("velocity_burst", "Sudden burst of transactions within one hour"),
    ("new_device_foreign_ip", "Burst from a never-seen device and a foreign IP country"),
    ("shared_device", "One device used by several accounts (device farm)"),
    ("linked_to_mule", "Repeated large transfers received from a pass-through account"),
    ("night_activity", "Unusual share of activity between 00:00 and 05:00"),
]
tbl = s.shapes.add_table(len(rows) + 1, 2, Inches(0.7), Inches(2.0), Inches(12), Inches(4.6)).table
tbl.columns[0].width = Inches(3.4); tbl.columns[1].width = Inches(8.6)
tbl.cell(0, 0).text = "Signal"; tbl.cell(0, 1).text = "What it looks for"
for i, (a, b) in enumerate(rows, start=1):
    tbl.cell(i, 0).text = a; tbl.cell(i, 1).text = b
for row in tbl.rows:
    for c in row.cells:
        for p in c.text_frame.paragraphs:
            for r in p.runs:
                r.font.size = Pt(15)
text(s, "Risk levels: high >= 70, medium >= 45. Built with Python, pandas, Streamlit, Plotly and NetworkX - no paid APIs.", 0.7, 6.75, 12, 0.5, 16, False, GREY)

# 5 Investigation
s = prs.slides.add_slide(BLANK); header(s, "Account investigation", "The analyst sees the score, the reasons and the money flow")
s.shapes.add_picture(S + "03_account.png", Inches(0.7), Inches(1.9), width=Inches(7.6))
bullets(s, [
    "Example: account A0507, score 85.5, HIGH.",
    "Reason: rapid_passthrough - funds forwarded onward within hours of arriving.",
    "5 pass-through events detected.",
    "Signal strengths show which rules fired.",
    "Timeline separates incoming and outgoing payments.",
], 8.6, 2.1, 4.4, 4.8, 18)

# 6 Network
s = prs.slides.add_slide(BLANK); header(s, "Network view", "Follow the money from victims to mules to cash-out accounts")
s.shapes.add_picture(S + "04_network.png", Inches(0.7), Inches(1.9), width=Inches(7.6))
bullets(s, [
    "Focus on one alerted account and its counterparties, or view all alerted accounts.",
    "Red = high risk, orange = medium, green = low.",
    "A second scoring pass links cash-out endpoints that repeatedly receive large transfers from pass-through accounts.",
], 8.6, 2.1, 4.4, 4.8, 18)

# 7 Evaluation
s = prs.slides.add_slide(BLANK); header(s, "Evaluation on synthetic data", "Honest numbers: synthetic labels only, with innocent look-alikes and subtle fraud")
s.shapes.add_picture(S + "05_evaluation.png", Inches(0.7), Inches(1.9), width=Inches(7.6))
bullets(s, [
    "Demo dataset: 600 accounts, 18,133 transactions, 42 fraud-labelled accounts.",
    "High-risk alerts: precision 0.83, recall 0.81, 7 false positives.",
    "Across 20 random seeds: average precision 0.81, recall 0.79.",
    "All classic patterns detected; deliberately subtle variants are mostly missed - a clear target for the next version.",
    "False positives are mostly innocent look-alikes: small sellers and payroll-like payouts.",
], 8.6, 2.0, 4.4, 5.2, 17)

# 8 Impact
s = prs.slides.add_slide(BLANK); header(s, "Impact and feasibility", "Designed for teams that cannot buy an enterprise fraud platform")
bullets(s, [
    "Target users: fraud and AML analysts at small banks, fintechs, e-wallets and payment providers.",
    "Runs locally on a laptop; open-source stack; no paid APIs or cloud services.",
    "Explainable by design: every alert can be reviewed, challenged and tuned.",
    "Decision support only: a human analyst makes the final call.",
    "Scales with pandas today; can move to DuckDB/Polars or a database for larger volumes.",
], 0.7, 2.0, 12, 4.8, 22)

# 9 Roadmap
s = prs.slides.add_slide(BLANK); header(s, "What's next")
bullets(s, [
    "Detect subtle patterns: slow mules, low-volume structuring, small collectors.",
    "Reduce false positives on small sellers and payroll accounts using account profiles.",
    "Add a supervised model (gradient boosting) alongside the rules once real labelled cases exist.",
    "Graph features: community detection and multi-hop flow tracing.",
    "Case management: analyst decisions fed back as labels.",
    "Pilot with anonymised real transaction data from a partner institution.",
], 0.7, 1.9, 12, 5, 22)

# 10 Thank you
s = prs.slides.add_slide(BLANK); bg(s, NAVY)
text(s, "Thank you", 0.9, 2.4, 11, 1.2, 60, True, WHITE)
text(s, "MuleWatch - explainable mule-account detection\nUmar Akhmedov  |  github.com/akhmedov33", 0.9, 3.9, 11, 1.2, 22, False, RGBColor(0xC9, 0xD3, 0xE6))

prs.save("/workspace/earning-system/hackathons/beyondtomorrow/MuleWatch_pitch_deck.pptx")
print("saved", len(prs.slides))
