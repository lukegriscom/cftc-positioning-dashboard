"""
app.py: the capstone decision screen (Executive Dashboard track).

Author: Luke Griscom (FA 550, capstone). Code written with Claude (Opus 5.5); see amr_log.csv (#67 on).
Statistics come from analysis.py (A4, unchanged); data from pipeline/refresh.py.

Run from this folder:  streamlit run app.py

Status: first working version (check-in). Items marked PENDING wait on a decision of
mine that is logged before Claude's view (capstone retrospective commitment).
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
SHOWN = ["Nasdaq-100", "S&P 500"]   # Dow and Russell 2000 cut (proposal cut list 1, AMR #81)
SENS = {"Extremes only (top 5%)": 5, "Extremes and uncommon moves (top 10%)": 10, "Broader (top 15%)": 15}  # AMR #77

st.set_page_config(page_title="Friday CFTC report: is the selling over?", layout="wide")


@st.cache_data
def load_all():
    df = A.load()
    pend = pd.read_csv(PENDING, parse_dates=["report_date"]) if PENDING.exists() else pd.DataFrame()
    return df, pend


@st.cache_data
def week_after(_df, era: str, top_pct: float = 10.0):
    start = "2020-01-01" if era == "Since 2020" else None
    f = A.flag_spikes(_df, top_pct, start=start)
    return A.price_control(f, AM, horizon=1, drop_back_to_back=True)


def fmt(v, d=2):
    return "n/a" if pd.isna(v) else f"{v:+.{d}f}".replace("-", "−")


df, pend = load_all()
joined_through = df["report_date"].max()

# ------------------------------------------------------------------ header
st.title("Friday's CFTC report: is the selling over?")
st.caption(f"Asset managers in E-mini equity index futures. Latest week with positions, volatility and prices: "
           f"**{joined_through:%B %d, %Y}**. Change in net position is in points of the prior week's open interest; "
           f"a spike week is a weekly rise in the index's own implied volatility in the top share of all weeks, "
           f"set by the sensitivity below.")

# Sensitivity to volatility: the reader picks how unusual a vol rise must be to count as a spike (AMR #77).
sens_label = st.radio("Spike sensitivity", list(SENS), index=1, horizontal=True,
                      help="Top 5%: only the most extreme vol jumps. Top 10%: extremes plus uncommon moves. "
                           "Top 15%: more common jumps count too. Changes the tiles, the panel, the track record and the evidence chart.")
TOP = SENS[sens_label]
f_all = A.flag_spikes(df, TOP)
latest = A.latest_report(f_all, AM)

if len(pend):
    weeks = sorted(pend["report_date"].dt.date.unique())
    st.warning(f"{len(weeks)} newer CFTC report(s) have positions but no volatility data yet: "
               f"{', '.join(w.strftime('%b %d') for w in weeks)}. They cannot be checked for spikes until the "
               f"FRED files are refreshed. Their asset-manager changes are listed below the tiles.")

tab1, tab2 = st.tabs(["Decision screen", "Evidence"])

with tab1:
    # ------------------------------------------------------------------ verdict (AMR #67, wording accepted Dec 2)
    nq_all = week_after(df, "All years", TOP).loc["Nasdaq-100"]
    nq_20 = week_after(df, "Since 2020", TOP).loc["Nasdaq-100"]
    size = f"{abs(nq_all['gap_ctrl']):.1f}"
    holds_20 = nq_20["hi_ctrl"] < 0          # added with the drafts' logic: the since-2020 interval entirely below zero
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

    # ------------------------------------------------------------------ this week
    st.subheader(f"This week ({joined_through:%b %d, %Y})")
    cols = st.columns(4)
    for k, idx in enumerate(SHOWN):          # two columns per index: volatility, then positioning
        r = latest.loc[idx]
        with cols[2 * k]:
            st.metric(f"{idx}: {r['vol_series'].replace('CLS', '')} weekly change", f"{fmt(r['pct_d_vol'], 1)}%",
                      help=f"Spike cutoff for this index at this sensitivity: +{r['spike_cutoff']:.1f}%")
            st.caption(f"Spike week: **{'yes' if r['is_spike'] else 'no'}** (cutoff +{r['spike_cutoff']:.1f}%)")
        with cols[2 * k + 1]:
            st.metric(f"{idx}: asset managers' change", fmt(r["activity"]),
                      help="Net change in points of last week's open interest")
            st.caption(f"Ranks above {r['activity_pctile']:.0f}% of weeks since 2006")

    if len(pend):
        p = pend[pend["trader_type"] == AM].pivot(index="report_date", columns="index", values="net_change_pct_prior_oi")
        p = p.reindex(columns=SHOWN)
        p.index = p.index.strftime("%b %d, %Y")
        st.caption("Newer reports, positions only (asset managers' change; spike status unknown until volatility is refreshed):")
        st.dataframe(p.apply(lambda c: c.map(fmt)), use_container_width=True)

    # ------------------------------------------------------------------ what usually comes next
    st.subheader("What usually comes next: the week after a spike")
    c1, c2 = st.columns([1, 2])
    with c1:
        idx = st.selectbox("Index", SHOWN, index=0)
        # The years switch was dropped (AMR #80): both periods are always shown, so the screen keeps two controls.
        w = week_after(df, "All years", TOP).loc[idx]
        w20 = week_after(df, "Since 2020", TOP).loc[idx]
        st.metric(f"{idx}, all years (prices held fixed)", fmt(w["gap_ctrl"]),
                  help="Week-after change against an ordinary week, with both weeks' price moves held fixed. Spikes "
                       "followed by another spike are left out, so the week after is never itself a spike week.")
        st.caption(f"95% interval {fmt(w['lo_ctrl'])} to {fmt(w['hi_ctrl'])}, {int(w['n_spike'])} spikes. "
                   f"As reported, without holding prices fixed: {fmt(w['gap_raw'])}.")
        st.markdown(f"**Since 2020: {fmt(w20['gap_ctrl'])}** ({fmt(w20['lo_ctrl'])} to {fmt(w20['hi_ctrl'])}, "
                    f"{int(w20['n_spike'])} spikes)")
    with c2:
        both = {e: week_after(df, e, TOP) for e in ["All years", "Since 2020"]}
        fig = go.Figure()
        ypos = {n: len(SHOWN) - 1 - k for k, n in enumerate(SHOWN)}   # Nasdaq-100 on top
        for e, off, color in [("All years", 0.15, "#2a78d6"), ("Since 2020", -0.15, "#86b6ef")]:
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
        fig.update_yaxes(tickvals=list(ypos.values()), ticktext=[f"{n}  " for n in ypos], range=[-0.6, 1.6], zeroline=False,
                         showgrid=False)
        fig.add_vline(x=0, line_color="#c3c2b7")
        fig.update_layout(height=220, margin=dict(l=10, r=10, t=30, b=40),
                          xaxis_title="Week-after change vs an ordinary week (pts), prices held fixed",
                          legend=dict(orientation="h", y=1.12), plot_bgcolor="white")
        fig.update_xaxes(gridcolor="#e1e0d9", zeroline=False)
        st.plotly_chart(fig, use_container_width=True)

    # ------------------------------------------------------------------ track record
    st.subheader("Track record: spikes since September 29, 2026")
    # Out-of-sample test (AMR #69, #76): the spike cutoff and the model's coefficients are frozen at the claim date,
    # so new weeks can neither redefine a spike nor refit the model they are scored against.
    claim = A.price_control(A.flag_spikes(df, TOP, end=CUTOFF), AM, horizon=1, drop_back_to_back=True).loc["Nasdaq-100"]
    new_spikes, model = T.score_new_spikes(df, TOP, CUTOFF)
    st.caption(f"Nasdaq-100 weeks where the VXN rose at least {model['cutoff']:.1f}% (the cutoff as of Sep 29, held fixed so "
               f"new data cannot redefine a spike). The A5 claim: with prices held fixed, the week after a spike averages "
               f"{fmt(claim['gap_ctrl'])} against an ordinary week ({fmt(claim['lo_ctrl'])} to {fmt(claim['hi_ctrl'])}, "
               f"{int(claim['n_spike'])} spikes through Sep 29 at this sensitivity). Each new spike's score is its week-after "
               f"change left over once both weeks' price moves are accounted for, using the model as of Sep 29.")
    if new_spikes.empty:
        st.caption(f"No new spikes through {joined_through:%b %d}.")
    else:
        tr = pd.DataFrame({
            "Spike report": new_spikes["report_date"].dt.strftime("%b %d, %Y"),
            "VXN rise": new_spikes["pct_d_vol"].map(lambda v: f"+{v:.1f}%"),
            "Spike week change": new_spikes["net_change_pct_prior_oi"].map(fmt),
            "Week after: change": new_spikes["y"].map(fmt),
            "Week after: QQQ return": new_spikes["r_now"].map(lambda v: "pending" if pd.isna(v) else f"{fmt(v, 1)}%"),
            "Isolated": new_spikes["isolated"],
            "Score, prices held fixed": new_spikes["score"].map(fmt),
        })
        st.dataframe(tr, hide_index=True, use_container_width=True)
        ra = T.running_average(new_spikes["score"])
        if ra["n"] >= 2:
            st.markdown(f"**Average of the {ra['n']} scored spikes: {fmt(ra['mean'])}** (95% interval {fmt(ra['lo'])} to "
                        f"{fmt(ra['hi'])}), against the claim's {fmt(claim['gap_ctrl'])}.")
        elif ra["n"] == 1:
            st.markdown(f"**One scored spike so far: {fmt(ra['mean'])}**, against the claim's {fmt(claim['gap_ctrl'])}.")
        st.caption(f"A handful of spikes cannot confirm or reject the claim; single weeks swing by several points. The test "
                   f"in my proposal is the since-2020 average in the panel above, which already includes these spikes "
                   f"(currently {fmt(nq_20['gap_ctrl'])}, {fmt(nq_20['lo_ctrl'])} to {fmt(nq_20['hi_ctrl'])}).")

    # ------------------------------------------------------------------ limits
    st.subheader("What this cannot tell you")
    st.markdown(
        "- **Why they sold.** Holding prices fixed shows the selling looks like ordinary down-week selling; it cannot show "
        "whether the selling caused the drop. \"Asset manager\" is a CFTC category, not a list of vol-targeting funds.\n"
        "- **When in the week.** Positions are Tuesday snapshots; about three trading days of the week after pass before "
        "Friday's release.\n"
        "- **Whether it still holds.** The Nasdaq-100 pattern rests mostly on 2006 to 2019; since 2020 the interval "
        "crosses zero. Prices are interim (Yahoo Finance), not CRSP.")

with tab2:
    st.subheader("Weeks around a spike: Nasdaq-100 against the S&P 500")
    st.caption("Asset managers' change in each week around a spike, minus an ordinary week, all years. "
               "As reported: prices are **not** held fixed here, so this is the raw pattern the decision screen corrects. "
               "Spikes followed by another spike are left out. Shaded bands are 95% intervals.")
    ev = A.event_study(f_all, AM, drop_back_to_back=True)
    fig2 = go.Figure()
    for idx2, color, fill in [("Nasdaq-100", "#2a78d6", "rgba(42,120,214,0.15)"),
                              ("S&P 500", "#6b6a63", "rgba(107,106,99,0.15)")]:
        e2 = ev[ev["index"] == idx2].sort_values("h")
        fig2.add_trace(go.Scatter(x=list(e2["h"]) + list(e2["h"])[::-1],
                                  y=list(e2["hi"]) + list(e2["lo"])[::-1], mode="lines", fill="toself", fillcolor=fill,
                                  line=dict(width=0), hoverinfo="skip", showlegend=False))
        fig2.add_trace(go.Scatter(x=e2["h"], y=e2["gap"], mode="lines+markers", name=idx2,
                                  line=dict(color=color, width=2), marker=dict(size=8, line=dict(color="white", width=2)),
                                  customdata=e2[["lo", "hi", "n"]],
                                  hovertemplate="Week %{x:+d}: %{y:+.2f} (95%: %{customdata[0]:+.2f} to "
                                                "%{customdata[1]:+.2f}, %{customdata[2]} spikes)<extra>" + idx2 + "</extra>"))
    fig2.add_hline(y=0, line_color="#c3c2b7")
    fig2.add_vline(x=0, line_dash="dot", line_color="#c3c2b7")
    fig2.update_layout(height=380, margin=dict(l=10, r=10, t=30, b=40), plot_bgcolor="white",
                       legend=dict(orientation="h", y=1.1),
                       xaxis=dict(title="Weeks from the spike (0 = the report you read that Friday)", tickmode="linear",
                                  dtick=1, gridcolor="#e1e0d9", zeroline=False),
                       yaxis=dict(title="Change vs an ordinary week (pts)", gridcolor="#e1e0d9", zeroline=False))
    st.plotly_chart(fig2, use_container_width=True)
    st.markdown("**Still to build here:** the robustness rows (spike cutoff, back-to-back spikes, matched comparison) "
                "and implied versus realized volatility as the trigger.")
