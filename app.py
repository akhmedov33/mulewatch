"""MuleWatch - Streamlit analyst console.

Run:  streamlit run app.py
"""
from __future__ import annotations

import io

import networkx as nx
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from mulewatch.generate import generate
from mulewatch.scoring import REASON_TEXT, evaluate, score_accounts, validate

st.set_page_config(page_title="MuleWatch", page_icon="🛡️", layout="wide")

LEVEL_COLORS = {"high": "#e5484d", "medium": "#f5a524", "low": "#3aa675"}

st.markdown(
    """
    <style>
    .block-container {padding-top: 4.2rem;}
    .mw-title {font-size: 2.1rem; font-weight: 700; margin-bottom: 0;}
    .mw-sub {color: #6b7280; margin-top: 0;}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def demo_data():
    return generate()


@st.cache_data(show_spinner="Scoring accounts...")
def run_scoring(tx: pd.DataFrame) -> pd.DataFrame:
    return score_accounts(tx)


st.markdown('<p class="mw-title">🛡️ MuleWatch</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="mw-sub">Explainable detection of money-mule accounts and payment-fraud patterns</p>',
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Data")
    source = st.radio("Transaction source", ["Built-in synthetic demo", "Upload CSV"])
    accounts = None
    if source == "Upload CSV":
        up = st.file_uploader("Transactions CSV", type=["csv"])
        st.caption("Required columns: tx_id, timestamp, sender, receiver, amount. "
                   "Optional: channel, device_id, ip_country.")
        labels_up = st.file_uploader("Optional labels CSV (account_id, label)", type=["csv"])
        if up is None:
            st.info("Upload a file, or switch to the built-in demo.")
            st.stop()
        try:
            tx = validate(pd.read_csv(up))
        except Exception as e:  # noqa: BLE001
            st.error(f"Could not read the file: {e}")
            st.stop()
        if labels_up is not None:
            accounts = pd.read_csv(labels_up)
    else:
        tx, accounts = demo_data()
        st.caption("600 synthetic accounts, 30 days of payments, with injected fraud patterns "
                   "and innocent look-alike behaviour. No real customer data.")
    st.header("Alert threshold")
    levels = st.multiselect("Treat as alert", ["high", "medium"], default=["high"])
    st.header("About")
    st.caption("Prototype for the BeyondTomorrow Summit hackathon. "
               "Scores support analysts; they are not automated decisions about customers.")

scores = run_scoring(tx)
tx = validate(tx)

alerts = scores[scores["risk_level"].isin(levels)] if levels else scores.iloc[0:0]

tab_overview, tab_queue, tab_account, tab_network, tab_eval, tab_rules = st.tabs(
    ["Overview", "Alert queue", "Account investigation", "Network", "Evaluation", "How scoring works"]
)

with tab_overview:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Transactions", f"{len(tx):,}")
    c2.metric("Accounts scored", f"{len(scores):,}")
    c3.metric("High risk", int((scores["risk_level"] == "high").sum()))
    c4.metric("Medium risk", int((scores["risk_level"] == "medium").sum()))

    left, right = st.columns([3, 2])
    with left:
        fig = px.histogram(scores, x="risk_score", nbins=40, color="risk_level",
                           color_discrete_map=LEVEL_COLORS, title="Risk score distribution")
        fig.update_layout(bargap=0.05, height=380)
        st.plotly_chart(fig, width="stretch")
    with right:
        rc = (alerts["reason_codes"].str.split("; ").explode())
        rc = rc[rc != ""].value_counts().rename_axis("reason").reset_index(name="accounts")
        fig2 = px.bar(rc, x="accounts", y="reason", orientation="h", title="Reason codes among alerts",
                      color_discrete_sequence=["#4f6bed"])
        fig2.update_layout(height=380, yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig2, width="stretch")

    daily = tx.assign(day=tx["timestamp"].dt.date).groupby("day").size().reset_index(name="transactions")
    fig3 = px.line(daily, x="day", y="transactions", title="Transaction volume per day")
    fig3.update_layout(height=280)
    st.plotly_chart(fig3, width="stretch")

with tab_queue:
    st.subheader(f"{len(alerts)} accounts in the alert queue")
    show_cols = ["account_id", "risk_score", "risk_level", "reason_codes", "reasons",
                 "in_amount", "out_amount", "passthrough_events"]
    st.dataframe(alerts[show_cols], width="stretch", hide_index=True, height=480)
    buf = io.StringIO()
    alerts[show_cols].to_csv(buf, index=False)
    st.download_button("Download alert queue (CSV)", buf.getvalue(), "mulewatch_alerts.csv", "text/csv")

with tab_account:
    options = alerts["account_id"].tolist() or scores["account_id"].tolist()
    mules = alerts.loc[alerts["reason_codes"].str.contains("rapid_passthrough"), "account_id"].tolist()
    default_idx = options.index(mules[0]) if mules and mules[0] in options else 0
    chosen = st.selectbox("Account", options, index=default_idx)
    row = scores[scores["account_id"] == chosen].iloc[0]
    c1, c2, c3 = st.columns(3)
    c1.metric("Risk score", f"{row['risk_score']:.1f} / 100")
    c2.metric("Risk level", row["risk_level"].upper())
    c3.metric("Pass-through events", int(row["passthrough_events"]))

    st.markdown("**Why this account was flagged**")
    if row["reason_codes"]:
        for code in row["reason_codes"].split("; "):
            st.markdown(f"- {code} — {REASON_TEXT.get(code, code)}")
    else:
        st.markdown("- No rule fired.")

    sig_cols = [c for c in scores.columns if c.startswith("sig_")]
    sig = pd.DataFrame({"signal": [c[4:] for c in sig_cols], "strength": [row[c] for c in sig_cols]})
    sig = sig.sort_values("strength", ascending=False).reset_index(drop=True)
    st.markdown("**Signal strengths (0-1)**")
    st.dataframe(sig, hide_index=True, width="stretch",
                 column_config={"strength": st.column_config.ProgressColumn("strength", min_value=0, max_value=1,
                                                                            format="%.2f")})

    hist = tx[(tx["sender"] == chosen) | (tx["receiver"] == chosen)].copy()
    hist["direction"] = ["out" if s == chosen else "in" for s in hist["sender"]]
    hist["counterparty"] = hist["receiver"].where(hist["direction"] == "out", hist["sender"])
    st.markdown("**Money flow over time**")
    figt = px.scatter(hist, x="timestamp", y="amount", color="direction", symbol="direction",
                      hover_data=["counterparty", "channel", "device_id", "ip_country"],
                      color_discrete_map={"in": "#3aa675", "out": "#e5484d"})
    figt.update_traces(marker={"size": 10})
    figt.update_layout(height=340)
    st.plotly_chart(figt, width="stretch")
    st.dataframe(hist[["tx_id", "timestamp", "direction", "counterparty", "amount", "channel",
                       "device_id", "ip_country"]], width="stretch", hide_index=True, height=300)

with tab_network:
    st.subheader("Money-flow network around alerted accounts")
    view = st.radio("View", ["One alerted account and its counterparties", "All alerted accounts"], horizontal=True)
    focus = alerts["account_id"].tolist()
    if view.startswith("One") and focus:
        mules_n = alerts.loc[alerts["reason_codes"].str.contains("rapid_passthrough"), "account_id"].tolist()
        pick = st.selectbox("Account to inspect", focus, index=focus.index(mules_n[0]) if mules_n else 0, key="net_pick")
        direct = set(tx.loc[tx["sender"] == pick, "receiver"]) | set(tx.loc[tx["receiver"] == pick, "sender"])
        focus = [pick] + [x for x in direct if x in set(alerts["account_id"])]
    if not focus:
        st.info("No alerts at the current threshold.")
    else:
        if view.startswith("One"):
            edges = tx[(tx["sender"].isin(focus)) | (tx["receiver"].isin(focus))]
            edges = edges[(edges["amount"] >= 100) | edges["sender"].isin(focus) | edges["receiver"].isin(focus)]
        else:
            edges = tx[tx["sender"].isin(focus) | tx["receiver"].isin(focus)]
        edges = edges[~edges["receiver"].astype(str).str.startswith("M")]
        g = nx.DiGraph()
        for r in edges.itertuples(index=False):
            if g.has_edge(r.sender, r.receiver):
                g[r.sender][r.receiver]["amount"] += r.amount
            else:
                g.add_edge(r.sender, r.receiver, amount=r.amount)
        if g.number_of_edges() > 250:
            st.caption("Large network: showing the 250 highest-volume connections.")
            top = sorted(g.edges(data=True), key=lambda e: -e[2]["amount"])[:250]
            g = nx.DiGraph()
            for u, v, d in top:
                g.add_edge(u, v, **d)
        pos = nx.spring_layout(g, seed=7, k=0.6)
        ex, ey = [], []
        for u, v in g.edges():
            ex += [pos[u][0], pos[v][0], None]
            ey += [pos[u][1], pos[v][1], None]
        level_map = dict(zip(scores["account_id"], scores["risk_level"]))
        score_map = dict(zip(scores["account_id"], scores["risk_score"]))
        nx_, ny_, colors, texts, sizes = [], [], [], [], []
        for n in g.nodes():
            nx_.append(pos[n][0])
            ny_.append(pos[n][1])
            lvl = level_map.get(n, "low")
            colors.append(LEVEL_COLORS.get(lvl, "#9ca3af"))
            sizes.append(22 if lvl == "high" else 14)
            texts.append(f"{n}<br>score {score_map.get(n, 0):.1f} ({lvl})")
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=ex, y=ey, mode="lines", line={"width": 0.7, "color": "#9ca3af"}, hoverinfo="none"))
        node_text = [n if (level_map.get(n, "low") != "low" or view.startswith("One")) else "" for n in g.nodes()]
        fig.add_trace(go.Scatter(x=nx_, y=ny_, mode="markers+text", text=node_text,
                                 textposition="top center", textfont={"size": 9},
                                 marker={"size": sizes, "color": colors, "line": {"width": 1, "color": "white"}},
                                 hovertext=texts, hoverinfo="text"))
        fig.update_layout(showlegend=False, height=650, xaxis={"visible": False}, yaxis={"visible": False},
                          margin={"l": 10, "r": 10, "t": 10, "b": 10})
        st.plotly_chart(fig, width="stretch")
        st.caption("Red = high risk, orange = medium, green = low. Edges are transfers between accounts.")

with tab_eval:
    if accounts is None or "label" not in accounts.columns:
        st.info("Evaluation needs known labels (account_id, label). The built-in demo includes them.")
    else:
        st.warning("Evaluation uses synthetic labels. Real-world performance must be measured on real, "
                   "investigated cases before any production use.")
        e = evaluate(scores, accounts, tuple(levels) or ("high",))
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Precision", f"{e['precision']:.2f}")
        c2.metric("Recall", f"{e['recall']:.2f}")
        c3.metric("F1", f"{e['f1']:.2f}")
        c4.metric("False positives", e["fp"])
        cm = pd.DataFrame([[e["tp"], e["fn"]], [e["fp"], e["tn"]]],
                          index=["Actually fraud", "Actually legit"], columns=["Alerted", "Not alerted"])
        left, right = st.columns(2)
        left.markdown("**Confusion matrix (account level)**")
        left.dataframe(cm, width="stretch")
        right.markdown("**Detection by pattern**")
        right.dataframe(e["by_pattern"], width="stretch", hide_index=True)

with tab_rules:
    st.markdown(
        """
Each account gets a set of behavioural signals. Every signal is scaled from 0 to 1 and combined
with a noisy-OR, so one strong, specific signal can raise an alert and several weak signals add up:

**risk = 100 x (1 - product over k of (1 - strength_k x signal_k))**

| Signal | What it looks for |
|---|---|
"""
        + "\n".join(f"| {k} | {v} |" for k, v in REASON_TEXT.items())
        + """

**Risk levels:** high >= 70, medium >= 45, low otherwise.

The rules are transparent on purpose: an analyst can read every reason code, challenge it,
and tune thresholds. A supervised model can be added later once real labelled cases exist.
"""
    )
