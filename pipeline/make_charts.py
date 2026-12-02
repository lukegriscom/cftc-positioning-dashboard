"""
make_charts.py: the two before-and-after validation charts and the first-look chart.

Author: Luke Griscom (FA 550, A3). Code written with Claude (Opus 5.5); see amr_log.csv.

Run after pipeline.py, from the project root:   python pipeline/make_charts.py
Writes visualizations/validation_1_before.png ... validation_2_after.png, first_look.png.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402
import pipeline as P  # noqa: E402

# Categorical palette, fixed order, checked with a CVD validator. Three slots
# sit below 3:1 contrast on white, so every series also gets a direct label and
# its own marker or line style; color never carries identity alone.
INDEX_STYLE = {
    "S&P 500":      ("#2a78d6", "o", "-"),
    "Nasdaq-100":   ("#eb6834", "s", "--"),
    "Dow":          ("#1baf7a", "^", "-."),
    "Russell 2000": ("#eda100", "D", ":"),
}
INK, MUTED, GRID = "#1f1f1e", "#5f5e5a", "#e6e5e0"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#9a9993",
    "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
})


def titles(fig, title, subtitle, note):
    fig.text(0.07, 0.955, title, fontsize=14, fontweight="bold", color=INK, va="top")
    fig.text(0.07, 0.905, subtitle, fontsize=10, color=MUTED, va="top", linespacing=1.4)
    fig.text(0.07, 0.025, note, fontsize=8, color=MUTED, va="bottom", linespacing=1.45)


def save(fig, name):
    C.VIZ_DIR.mkdir(exist_ok=True)
    fig.savefig(C.VIZ_DIR / name, dpi=180, facecolor="white")
    plt.close(fig)
    print(f"[make_charts] wrote visualizations/{name}")


# ------------------------------------------------ validation 1: Russell stitch (cleaning)
def validation_1(raw, final):
    r = raw[raw["CFTC_Contract_Market_Code"].isin(["239742", "23977A"])].copy()
    r["report_date"] = pd.to_datetime(r["Report_Date_as_MM_DD_YYYY"])
    r["mult"] = r["Contract_Units"].map(P._multiplier)
    r["venue"] = r["CFTC_Contract_Market_Code"].map({"239742": "CME", "23977A": "ICE"})
    r["seg"] = r["venue"] + " $" + r["mult"].map("{:g}".format)
    segs = [("CME $100", "#2a78d6", "-"), ("ICE $100", "#eb6834", "-"),
            ("ICE $50", "#eb6834", "--"), ("CME $50", "#2a78d6", "--")]
    ylim = (0, 2.7)

    fig, ax = plt.subplots(figsize=(10, 6))
    fig.subplots_adjust(left=0.07, right=0.83, top=0.8, bottom=0.2)
    for seg, color, ls in segs:
        s = r[r["seg"] == seg].set_index("report_date")["Open_Interest_All"].sort_index() / 1e6
        ax.plot(s.index, s.values, color=color, ls=ls, lw=2)
        if seg == "ICE $50":   # short segment overlapping CME's start; label above
            ax.annotate(seg, (s.index[0], s.iloc[0]), xytext=(-10, 22), textcoords="offset points",
                        ha="center", color=INK, fontsize=9, fontweight="bold")
        else:
            ax.annotate(seg, (s.index[len(s) // 2], s.iloc[len(s) // 2]), xytext=(0, 12),
                        textcoords="offset points", ha="center", color=INK, fontsize=9, fontweight="bold")
    ax.set_ylim(*ylim); ax.set_ylabel("Open interest, millions of contracts as reported")
    ax.annotate("Dec 2016: ICE halves the contract size,\nso the same exposure reports as twice\nas many contracts",
                (pd.Timestamp("2016-12-06"), 0.72), xytext=(pd.Timestamp("2011-06-01"), 1.45),
                fontsize=8.5, color=INK, arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8))
    titles(fig, "Before: Russell 2000 futures open interest by venue, as reported",
           "Raw CFTC contract counts for the Russell 2000 E-mini and mini contracts. The index moves venue twice and changes\n"
           "contract size once, so raw counts are four disconnected series in two different units.",
           "Source: CFTC Commitments of Traders, Traders in Financial Futures, futures only, codes 239742 (CME) and 23977A (ICE). "
           "Author: Luke Griscom.")
    save(fig, "validation_1_before.png")

    f = final[final["index"] == "Russell 2000"].drop_duplicates("report_date").set_index("report_date").sort_index()
    oi = f["open_interest"] / 1e6
    fig, ax = plt.subplots(figsize=(10, 6))
    fig.subplots_adjust(left=0.07, right=0.83, top=0.8, bottom=0.2)
    ax.plot(oi.index, oi.values, color="#2a78d6", lw=2)
    roll = f[f["venue_roll_week"]]
    ax.scatter(roll.index, roll["open_interest"] / 1e6, s=60, facecolor="white", edgecolor=INK, lw=1.5, zorder=3)
    for d, v in zip(roll.index, roll["open_interest"] / 1e6):
        ax.annotate(f"Venue roll week {d:%b %Y}:\npositions held on both venues;\nweekly changes left blank",
                    (d, v), xytext=(14, 0), textcoords="offset points", fontsize=8.5, color=INK, va="center")
    ax.set_ylim(*ylim); ax.set_ylabel("Open interest, millions of $50-equivalent contracts")
    titles(fig, "After: one continuous Russell 2000 series in $50-equivalent contracts",
           "$100 contracts count as two, and weeks with two venues are summed. The Dec 2016 resize no longer shows as a jump;\n"
           "the two remaining spikes are the weeks traders held both the expiring and the new venue's contract.",
           "Validation check V4: outside the two roll weeks, open interest never moves more than 2x week over week\n"
           "(most extreme ratio 0.66). Source: CFTC TFF. Author: Luke Griscom.")
    save(fig, "validation_1_after.png")


# ------------------------------------------------ validation 2: normalization (transformation)
def validation_2(final):
    am = final[(final["trader_type"] == "Asset manager") & (final["index"] != "VIX")]
    for stage in ("before", "after"):
        fig, ax = plt.subplots(figsize=(10, 6))
        fig.subplots_adjust(left=0.09, right=0.83, top=0.8, bottom=0.2)
        col, scale = ("net", 1e3) if stage == "before" else ("net_pct_oi", 1)
        ends = {}
        for idx, (color, _, ls) in INDEX_STYLE.items():
            s = am[am["index"] == idx].set_index("report_date")[col].sort_index() / scale
            ax.plot(s.index, s.values, color=color, ls=ls, lw=1.6)
            ends[idx] = (s.index[-1], s.iloc[-1])
        if stage == "after":
            ax.set_ylim(-80, 80)
        # end labels, pushed apart so none overlap (minimum gap: 5% of the y range)
        lo, hi = ax.get_ylim(); gap_min = 0.05 * (hi - lo); last = None
        for idx, (x, y) in sorted(ends.items(), key=lambda kv: kv[1][1], reverse=True):
            ylab = y if last is None else min(y, last - gap_min); last = ylab
            ax.annotate(idx, (x, y), xytext=(x, ylab), textcoords="data", va="center",
                        fontsize=9, color=INK, fontweight="bold",
                        bbox=dict(boxstyle="square,pad=0", fc="none", ec="none"))
            ax.texts[-1].set_position((x, ylab)); ax.texts[-1].xyann = (8, 0)
            ax.texts[-1].set_anncoords("offset points"); ax.texts[-1].xy = (x, ylab)
        ax.axhline(0, color="#9a9993", lw=1)
        if stage == "before":
            ax.set_ylabel("Net position, thousands of contracts")
            titles(fig, "Before: asset managers' net position in contracts",
                   "Raw net long minus short. The S&P 500 E-mini is far larger than the other three contracts, and each contract\n"
                   "has a different dollar size, so the lines cannot be compared across indexes or across time.",
                   "Russell 2000 shown in $50-equivalent contracts after the stitch in validation 1. Source: CFTC TFF. Author: Luke Griscom.")
        else:
            ax.set_ylabel("Net position, percent of open interest")
            titles(fig, "After: asset managers' net position as a percent of open interest",
                   "Dividing by each contract's open interest puts all four indexes on one unit-free scale, so a change in\n"
                   "positioning means the same thing in a large contract and a small one.",
                   "Validation check V5: every value sits within -100 to +100 percent of open interest. Source: CFTC TFF. Author: Luke Griscom.")
        save(fig, f"validation_2_{stage}.png")


# ------------------------------------------------ first look
def first_look(final):
    """Spike-week gap in each trader type's activity (change in net contracts as a
    percent of last week's open interest), with a 95% interval on each gap."""
    import numpy as np
    col = "net_change_pct_prior_oi"
    eq = final[(final["index"] != "VIX")].dropna(subset=[col, "pct_d_vol"]).copy()
    eq["spike"] = eq.groupby("index")["pct_d_vol"].transform(lambda s: s >= s.quantile(0.9))
    rows = []
    for (tt, idx), d in eq.groupby(["trader_type", "index"]):
        a, b = d.loc[d["spike"], col], d.loc[~d["spike"], col]
        diff = a.mean() - b.mean()
        se = np.sqrt(a.var() / len(a) + b.var() / len(b))
        rows.append((tt, idx, diff, diff - 1.96 * se, diff + 1.96 * se))
    res = pd.DataFrame(rows, columns=["trader_type", "index", "gap", "lo", "hi"]).set_index(["trader_type", "index"])
    order = ["Asset manager", "Leveraged funds", "Dealer", "Other reportables", "Nonreportables"]
    n_spike = eq[eq["spike"]].groupby("index")["report_date"].nunique()

    fig, ax = plt.subplots(figsize=(10, 6.6))
    fig.subplots_adjust(left=0.2, right=0.96, top=0.78, bottom=0.22)
    offsets = {k: o for k, o in zip(INDEX_STYLE, (-0.24, -0.08, 0.08, 0.24))}
    for i, tt in enumerate(order):
        ax.axhspan(i - 0.42, i + 0.42, color="#f4f3ef" if i % 2 == 0 else "white", zorder=0)
        for idx, (color, mk, _) in INDEX_STYLE.items():
            r = res.loc[(tt, idx)]; y = i + offsets[idx]
            ax.plot([r["lo"], r["hi"]], [y, y], color=color, lw=1.4, alpha=0.8, zorder=2)
            ax.scatter(r["gap"], y, s=70, marker=mk, color=color, edgecolor="white", lw=1.2, zorder=3)
    ax.axvline(0, color="#9a9993", lw=1)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([o + (" (residual)" if o == "Nonreportables" else "") for o in order], color=INK)
    ax.set_ylim(len(order) - 0.5, -0.5)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Extra change in net contracts in spike weeks, percent of the prior week's open interest")
    for idx, (color, mk, _) in INDEX_STYLE.items():
        ax.scatter([], [], marker=mk, color=color, s=60, label=idx)
    ax.legend(loc="lower right", frameon=False, fontsize=9, ncol=4, bbox_to_anchor=(1, 1.0))
    a = res.loc["Asset manager"]
    ax.text(0.12, 0, "Asset managers sell in all four indexes;\nevery interval sits below zero. The intervals\noverlap, so the data cannot rank the indexes\n"
            f"(Russell {a.loc['Russell 2000','gap']:+.1f}, Nasdaq {a.loc['Nasdaq-100','gap']:+.1f}, "
            f"S&P {a.loc['S&P 500','gap']:+.1f}, Dow {a.loc['Dow','gap']:+.1f}).",
            fontsize=8.5, color=INK, va="center", bbox=dict(fc="#f4f3ef", ec="none", pad=2))
    titles(fig, "In weeks when implied volatility jumps, asset managers sell equity index futures",
           "Average weekly change in each trader type's net contracts, as a percent of the prior week's open interest, during each\n"
           "index's top 10% of weekly implied-volatility increases, minus the average in all other weeks. Lines show 95% intervals.",
           f"Spike weeks: {int(n_spike.min())} per index, defined on each index's own volatility index (VIX, VXN, VXD, RVX), June 2006 to September 2026.\n"
           "Dividing by the prior week's open interest keeps changes in market size from showing up as trading. Weeks next to a Russell\n"
           "venue roll are excluded. Nonreportables are open interest minus reportable positions. Sources: CFTC TFF; Cboe via FRED. Author: Luke Griscom.")
    save(fig, "first_look.png")
    return res.round(2), n_spike


if __name__ == "__main__":
    raw = P.load_cftc()
    final = pd.read_csv(C.OUT_DIR / "positioning_vol_weekly.csv", parse_dates=["report_date", "vol_date"])
    validation_1(raw, final)
    validation_2(final)
    gap, n = first_look(final)
    print(gap.to_string())
