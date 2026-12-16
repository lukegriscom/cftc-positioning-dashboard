"""
app.py: the capstone decision screen (Executive Dashboard track).

Author: Luke Griscom (FA 550, capstone). Code written with Claude (Opus 5.5).
Decisions: amr_log.csv #67 to #83 (December 2 session) and decisions.md (from December 16).
Statistics come from analysis.py (A4, unchanged) and track.py; data from pipeline/refresh.py.

Run from this folder:  streamlit run app.py
"""
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import analysis as A
import track as T

ROOT = Path(__file__).resolve().parent.parent
PENDING = ROOT / "data" / "processed" / "pending_positions.csv"
AM = "Asset manager"
CUTOFF = pd.Timestamp("2026-09-29")       # last report in the A5 analysis; the track record starts after it
SHOWN = ["Nasdaq-100", "S&P 500"]         # Dow and Russell 2000 cut (cut list item 1, AMR #81)
SENS = {"Extremes only (top 5%)": 5, "Extremes and uncommon moves (top 10%)": 10, "Broader (top 15%)": 15}  # AMR #77
BLUE, LIGHT_BLUE, GREY = "#2a78d6", "#86b6ef", "#6b6a63"

st.set_page_config(page_title="Friday CFTC report: is the selling over?", layout="wide")
# Tighter spacing so the decision screen fits one laptop screen (proposal: one screen, no scrolling to decide).
st.markdown("""<style>
.block-container {padding-top: 2.9rem; padding-bottom: 1rem;}
h1 {font-size: 1.7rem !important; padding-bottom: 0 !important;}
h3 {font-size: 1.05rem !important; padding: 0.2rem 0 0.1rem 0 !important;}
[data-testid="stMetricValue"] {font-size: 1.55rem;}
[data-testid="stMetricLabel"] p {font-size: 0.85rem;}
[data-testid="stVerticalBlock"] {gap: 0.55rem;}
</style>""", unsafe_allow_html=True)


@st.cache_data
def load_all():
    df = A.load()
    pend = pd.read_csv(PENDING, parse_dates=["report_date"]) if PENDING.exists() else pd.DataFrame()
    return df, pend


@st.cache_data
def week_after(_df, era: str, top_pct: float = 10.0, back_to_back: bool = False):
    start = "2020-01-01" if era == "Since 2020" else None
    f = A.flag_spikes(_df, top_pct, start=start)
    return A.price_control(f, AM, horizon=1, drop_back_to_back=not back_to_back)


@st.cache_data
def spike_week(_df, top_pct: float = 10.0):
    return A.price_control(A.flag_spikes(_df, top_pct), AM, horizon=0)


def fmt(v, d=2):
    return "n/a" if pd.isna(v) else f"{v:+.{d}f}".replace("-", "−")


df, pend = load_all()
joined_through = df["report_date"].max()

# ------------------------------------------------------------------ header and controls (one row)
st.title("Friday's CFTC report: is the selling over?")
st.caption(f"Asset managers in E-mini Nasdaq-100 and S&P 500 futures · report of **{joined_through:%B %d, %Y}** "
           f"(positions as of {joined_through:%A}'s close) · changes in points of the prior week's open interest")
cc1, cc2 = st.columns([3, 1])
with cc1:
    sens_label = st.radio("Spike sensitivity: how big a weekly rise in the index's own implied vol counts as a spike",
                          list(SENS), index=1, horizontal=True,
                          help="Top 5%: only the most extreme vol jumps. Top 10%: extremes plus uncommon moves. "
                               "Top 15%: more common jumps count too. Changes every number on both tabs.")
with cc2:
    idx = st.selectbox("Index for the week-after number", SHOWN, index=0)
TOP = SENS[sens_label]
f_all = A.flag_spikes(df, TOP)
latest = A.latest_report(f_all, AM)

if len(pend):
    weeks = sorted(pend["report_date"].dt.date.unique())
    st.warning(f"{len(weeks)} newer CFTC report(s) have positions but no volatility data yet: "
               f"{', '.join(w.strftime('%b %d') for w in weeks)}. The screen shows the newest complete week; "
               f"the newer positions are listed on the Evidence tab.")

tab1, tab2 = st.tabs(["Decision screen", "Evidence"])

with tab1:
    # ------------------------------------------------------------------ verdict (AMR #67, wording accepted Dec 2)
    nq_all = week_after(df, "All years", TOP).loc["Nasdaq-100"]
    nq_20 = week_after(df, "Since 2020", TOP).loc["Nasdaq-100"]
    size = f"{abs(nq_all['gap_ctrl']):.1f}"
    holds_20 = nq_20["hi_ctrl"] < 0          # the since-2020 interval entirely below zero (AMR #79)
    if nq_20["gap_ctrl"] >= 0:
        verdict = ("Since 2020, the week after a spike has shown no extra selling once prices are accounted for, "
                   "so this report adds little to what the price already told you.")
    elif latest.loc["Nasdaq-100", "is_spike"]:
        since = ("Since 2020 the pattern is weaker and could be zero" if not holds_20
                 else f"Since 2020 it still holds, at about {abs(nq_20['gap_ctrl']):.1f} points")
        verdict = (f"After past Nasdaq-100 spikes, asset managers sold about {size} points more than usual the following "
                   f"week, even after accounting for price. {since}, and three trading days of that week pass before "
                   f"Friday's report: a lean toward more selling, not a signal.")
    else:
        since = "weaker and uncertain since 2020" if not holds_20 else "and it still holds since 2020"
        verdict = (f"No Nasdaq-100 spike this week, so the week-after pattern does not apply. For reference, past spikes "
                   f"were followed by about {size} points of extra selling, {since}.")
    with st.container(border=True):
        st.markdown(f"**For Nasdaq-100 traders ({joined_through:%b %d} report):** {verdict}")

    # ------------------------------------------------------------------ this week: two tiles per index
    st.subheader(f"This week ({joined_through:%b %d, %Y})")
    outer = st.columns(2, gap="large")
    for col, name in zip(outer, SHOWN):
        r = latest.loc[name]
        with col:
            v1, v2 = st.columns(2)
            with v1:
                st.metric(f"{name}: {r['vol_series'].replace('CLS', '')}, week", f"{fmt(r['pct_d_vol'], 1)}%",
                          help=f"Weekly change in the index's own implied volatility. Spike cutoff at this sensitivity: "
                               f"+{r['spike_cutoff']:.1f}%")
                st.caption(f"Spike: **{'yes' if r['is_spike'] else 'no'}** (cutoff +{r['spike_cutoff']:.1f}%)")
            with v2:
                st.metric(f"{name}: asset managers", fmt(r["activity"]),
                          help="Change in asset managers' net position, in points of last week's open interest")
                st.caption(f"Above {r['activity_pctile']:.0f}% of weeks since 2006")

    # ------------------------------------------------------------------ what usually comes next + track record
    b1, b2, b3 = st.columns([1.05, 1.5, 1.75], gap="medium")
    with b1:
        st.subheader("The week after a spike")
        w = week_after(df, "All years", TOP).loc[idx]
        w20 = week_after(df, "Since 2020", TOP).loc[idx]
        st.metric(f"{idx}, all years, prices held fixed", fmt(w["gap_ctrl"]),
                  help="Asset managers' change in the week after a spike, against an ordinary week, with both weeks' "
                       "price moves held fixed. Spikes followed by another spike are left out.")
        st.caption(f"95% interval {fmt(w['lo_ctrl'])} to {fmt(w['hi_ctrl'])}, {int(w['n_spike'])} spikes. "
                   f"As reported, without holding prices fixed: {fmt(w['gap_raw'])}.")
        st.markdown(f"**Since 2020: {fmt(w20['gap_ctrl'])}** ({fmt(w20['lo_ctrl'])} to {fmt(w20['hi_ctrl'])}, "
                    f"{int(w20['n_spike'])} spikes)")
    with b2:
        both = {e: week_after(df, e, TOP) for e in ["All years", "Since 2020"]}
        fig = go.Figure()
        ypos = {n: len(SHOWN) - 1 - k for k, n in enumerate(SHOWN)}   # Nasdaq-100 on top
        for e, off, color in [("All years", 0.15, BLUE), ("Since 2020", -0.15, LIGHT_BLUE)]:
            t = both[e]
            names = [n for n in SHOWN if n in t.index]
            fig.add_trace(go.Scatter(
                x=t.loc[names, "gap_ctrl"], y=[ypos[n] + off for n in names], mode="markers", name=e,
                marker=dict(size=10, color=color, line=dict(color="white", width=2)),
                error_x=dict(type="data", symmetric=False, thickness=2, width=0, color=color,
                             array=(t.loc[names, "hi_ctrl"] - t.loc[names, "gap_ctrl"]),
                             arrayminus=(t.loc[names, "gap_ctrl"] - t.loc[names, "lo_ctrl"])),
                customdata=list(zip(names, t.loc[names, "lo_ctrl"], t.loc[names, "hi_ctrl"], t.loc[names, "n_spike"])),
                hovertemplate="%{customdata[0]}: %{x:+.2f} (95%: %{customdata[1]:+.2f} to %{customdata[2]:+.2f}, "
                              "%{customdata[3]} spikes)<extra>" + e + "</extra>"))
        fig.update_yaxes(tickvals=list(ypos.values()), ticktext=[f"{n}  " for n in ypos], range=[-0.6, 1.6],
                         zeroline=False, showgrid=False)
        fig.add_vline(x=0, line_color="#c3c2b7")
        fig.update_layout(height=215, margin=dict(l=10, r=10, t=28, b=36), plot_bgcolor="white", paper_bgcolor="rgba(0,0,0,0)",
                          xaxis_title="Week after vs an ordinary week (pts), prices held fixed",
                          legend=dict(orientation="h", y=1.18, x=0), font=dict(size=12))
        fig.update_xaxes(gridcolor="#e1e0d9", zeroline=False)
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    with b3:
        st.subheader("Track record since Sep 29")
        # Out-of-sample test (AMR #69, #76): the spike cutoff and the model's coefficients are frozen at the claim
        # date, so new weeks can neither redefine a spike nor refit the model they are scored against.
        claim = A.price_control(A.flag_spikes(df, TOP, end=CUTOFF), AM, horizon=1, drop_back_to_back=True).loc["Nasdaq-100"]
        new_spikes, model = T.score_new_spikes(df, TOP, CUTOFF)
        if new_spikes.empty:
            st.caption(f"No new Nasdaq-100 spikes through {joined_through:%b %d} at this sensitivity.")
        else:
            tr = pd.DataFrame({
                "Spike": new_spikes["report_date"].dt.strftime("%b %d"),
                "VXN": new_spikes["pct_d_vol"].map(lambda v: f"+{v:.1f}%"),
                "Week after": new_spikes["y"].map(fmt),
                "QQQ": new_spikes["r_now"].map(lambda v: "pending" if pd.isna(v) else f"{fmt(v, 1)}%"),
                "Score": new_spikes["score"].map(fmt),
            })
            st.dataframe(tr, hide_index=True, use_container_width=True)
            ra = T.running_average(new_spikes["score"])
            if ra["n"] >= 2:
                st.caption(f"**Average score {fmt(ra['mean'])}** ({fmt(ra['lo'])} to {fmt(ra['hi'])}, {ra['n']} spikes) "
                           f"against the claim's {fmt(claim['gap_ctrl'])}. Too few spikes to settle it; the since-2020 "
                           f"number already includes them.")
            elif ra["n"] == 1:
                st.caption(f"**One scored spike: {fmt(ra['mean'])}** against the claim's {fmt(claim['gap_ctrl'])}.")
        with st.popover("How the score works"):
            st.markdown(
                f"A spike here is a week the VXN rose at least **{model['cutoff']:.1f}%**, the cutoff as of Sep 29, held "
                f"fixed so new data cannot redefine a spike. The A5 claim: with prices held fixed, the week after a spike "
                f"averages **{fmt(claim['gap_ctrl'])}** against an ordinary week ({fmt(claim['lo_ctrl'])} to "
                f"{fmt(claim['hi_ctrl'])}, {int(claim['n_spike'])} spikes through Sep 29). Each new spike's **score** is "
                f"its week-after change left over once both weeks' QQQ moves are accounted for, using the model as of "
                f"Sep 29. A score near the claim agrees with it; a score near zero does not. Spikes followed by another "
                f"spike are not scored.")

    # ------------------------------------------------------------------ limits
    st.caption(
        "**What this cannot tell you.** **Why they sold:** holding prices fixed shows the selling looks like ordinary "
        "down-week selling, not whether it caused the drop; \"asset manager\" is a CFTC category, not a list of "
        "vol-targeting funds. **When in the week:** positions are Tuesday snapshots, and about three trading days of the "
        "week after pass before Friday's release. **Whether it still holds:** the Nasdaq-100 pattern rests mostly on "
        "2006 to 2019; since 2020 the interval crosses zero. Prices are Yahoo Finance closes, not CRSP.")

with tab2:
    e1, e2 = st.columns([1.35, 1], gap="large")
    with e1:
        st.subheader("Weeks around a spike: Nasdaq-100 against the S&P 500, as reported")
        st.caption("Asset managers' change in each week around a spike, minus an ordinary week, all years. Prices are "
                   "**not** held fixed here: this is the raw pattern a trader sees in the report, which the decision "
                   "screen corrects for price. Spikes followed by another spike are left out. Bands are 95% intervals.")
        ev = A.event_study(f_all, AM, drop_back_to_back=True)
        fig2 = go.Figure()
        for idx2, color, fill in [("Nasdaq-100", BLUE, "rgba(42,120,214,0.15)"),
                                  ("S&P 500", GREY, "rgba(107,106,99,0.15)")]:
            e2_ = ev[ev["index"] == idx2].sort_values("h")
            fig2.add_trace(go.Scatter(x=list(e2_["h"]) + list(e2_["h"])[::-1],
                                      y=list(e2_["hi"]) + list(e2_["lo"])[::-1], mode="lines", fill="toself",
                                      fillcolor=fill, line=dict(width=0), hoverinfo="skip", showlegend=False))
            fig2.add_trace(go.Scatter(x=e2_["h"], y=e2_["gap"], mode="lines+markers", name=idx2,
                                      line=dict(color=color, width=2), marker=dict(size=8, line=dict(color="white", width=2)),
                                      customdata=e2_[["lo", "hi", "n"]],
                                      hovertemplate="Week %{x:+d}: %{y:+.2f} (95%: %{customdata[0]:+.2f} to "
                                                    "%{customdata[1]:+.2f}, %{customdata[2]} spikes)<extra>" + idx2 + "</extra>"))
        fig2.add_hline(y=0, line_color="#c3c2b7")
        fig2.add_vline(x=0, line_dash="dot", line_color="#c3c2b7")
        fig2.update_layout(height=360, margin=dict(l=10, r=10, t=30, b=40), plot_bgcolor="white", paper_bgcolor="rgba(0,0,0,0)",
                           legend=dict(orientation="h", y=1.1),
                           xaxis=dict(title="Weeks from the spike (0 = the report you read that Friday)", tickmode="linear",
                                      dtick=1, gridcolor="#e1e0d9", zeroline=False),
                           yaxis=dict(title="Change vs an ordinary week (pts)", gridcolor="#e1e0d9", zeroline=False))
        st.plotly_chart(fig2, use_container_width=True, config={"displayModeBar": False})
    with e2:
        st.subheader("Does the result depend on my choices?")
        st.caption("Nasdaq-100 asset managers, the week after a spike against an ordinary week, both weeks' prices held "
                   "fixed, unless the row says otherwise. Computed live from the same data as the decision screen.")
        rows = []
        for top in [5, 10, 15, 20, 25]:
            r = week_after(df, "All years", top).loc["Nasdaq-100"]
            rows.append((f"Spike = top {top}% of vol rises" + (" (screen default)" if top == 10 else ""),
                         r["gap_ctrl"], r["lo_ctrl"], r["hi_ctrl"], r["n_spike"]))
        r = week_after(df, "All years", TOP, back_to_back=True).loc["Nasdaq-100"]
        rows.append((f"Back-to-back spikes kept (top {TOP}%)", r["gap_ctrl"], r["lo_ctrl"], r["hi_ctrl"], r["n_spike"]))
        r = week_after(df, "Since 2020", TOP).loc["Nasdaq-100"]
        rows.append((f"Since 2020 only (top {TOP}%)", r["gap_ctrl"], r["lo_ctrl"], r["hi_ctrl"], r["n_spike"]))
        r = week_after(df, "All years", TOP).loc["S&P 500"]
        rows.append((f"S&P 500 instead (top {TOP}%)", r["gap_ctrl"], r["lo_ctrl"], r["hi_ctrl"], r["n_spike"]))
        r = spike_week(df, TOP).loc["Nasdaq-100"]
        rows.append((f"Spike week itself, as reported (top {TOP}%)", r["gap_raw"], r["lo_raw"], r["hi_raw"], r["n_spike"]))
        rows.append((f"Spike week itself, prices held fixed (top {TOP}%)", r["gap_ctrl"], r["lo_ctrl"], r["hi_ctrl"],
                     r["n_spike"]))
        rb = pd.DataFrame(rows, columns=["Check", "Estimate", "Low", "High", "Spikes"])
        st.dataframe(pd.DataFrame({
            "Check": rb["Check"], "Estimate": rb["Estimate"].map(fmt),
            "95% interval": [f"{fmt(a)} to {fmt(b)}" for a, b in zip(rb["Low"], rb["High"])],
            "Spikes": rb["Spikes"].astype(int)}), hide_index=True, use_container_width=True)
        cut = rb.iloc[:5]
        allneg = bool((cut["High"] < 0).all())
        sp = rb.iloc[7]
        sw_raw, sw_fix = rb.iloc[8], rb.iloc[9]
        st.caption(
            ("The week-after selling stays below zero at every cutoff over all years" if allneg else
             "The week-after selling is not below zero at every cutoff over all years") +
            f". Since 2020 it is smaller ({fmt(rb.iloc[6]['Estimate'])}) and its interval " +
            ("crosses zero" if rb.iloc[6]["High"] >= 0 else "stays below zero") +
            f". The S&P 500 shows {fmt(sp['Estimate'])}, " +
            ("not clearly below zero" if sp["High"] >= 0 else "also below zero") +
            f". In the spike week itself, {fmt(sw_raw['Estimate'])} as reported becomes {fmt(sw_fix['Estimate'])} "
            f"once prices are held fixed.")
    if len(pend):
        p = pend[pend["trader_type"] == AM].pivot(index="report_date", columns="index", values="net_change_pct_prior_oi")
        p = p.reindex(columns=SHOWN)
        p.index = p.index.strftime("%b %d, %Y")
        st.caption("Newer reports, positions only (asset managers' change; spike status unknown until volatility is refreshed):")
        st.dataframe(p.apply(lambda c: c.map(fmt)), use_container_width=True)
