"""
doc_numbers.py: every number quoted in the capstone documentation, computed from the processed data.

Author: Luke Griscom (FA 550, capstone). Code written with Claude (Opus 5.5).
Run from the project root:  python docs/doc_numbers.py  > docs/doc_numbers.txt
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "dashboard"))
import analysis as A  # noqa: E402
import track as T  # noqa: E402

AM = "Asset manager"
CUT = pd.Timestamp("2026-09-29")


def f(v):
    return f"{v:+.2f}"


df = A.load()
print("DATA")
print(f"  rows x columns: {len(df):,} x {df.shape[1]}")
print(f"  report dates: {df['report_date'].nunique():,}, {df['report_date'].min():%b %d, %Y} to {df['report_date'].max():%b %d, %Y}")
print(f"  indexes: {sorted(df['index'].unique())}; trader types: {sorted(df['trader_type'].unique())}")
eq = df[df["index"].isin(A.INDEXES)]
print(f"  equity-index rows: {len(eq):,}")

for top in [10, 5, 15]:
    print(f"\nTOP {top}%")
    fa = A.flag_spikes(df, top)
    sw = A.price_control(fa, AM, horizon=0)
    wa = A.price_control(fa, AM, horizon=1, drop_back_to_back=True)
    w20 = A.price_control(A.flag_spikes(df, top, start="2020-01-01"), AM, horizon=1, drop_back_to_back=True)
    for idx in ["Nasdaq-100", "S&P 500"]:
        s, w, z = sw.loc[idx], wa.loc[idx], w20.loc[idx]
        print(f"  {idx:11s} spike week: as reported {f(s.gap_raw)} ({f(s.lo_raw)} to {f(s.hi_raw)}), held fixed "
              f"{f(s.gap_ctrl)} ({f(s.lo_ctrl)} to {f(s.hi_ctrl)}), n={int(s.n_spike)}")
        print(f"  {idx:11s} week after, all years: as reported {f(w.gap_raw)}, held fixed {f(w.gap_ctrl)} "
              f"({f(w.lo_ctrl)} to {f(w.hi_ctrl)}), n={int(w.n_spike)}")
        print(f"  {idx:11s} week after, since 2020: held fixed {f(z.gap_ctrl)} ({f(z.lo_ctrl)} to {f(z.hi_ctrl)}), n={int(z.n_spike)}")
    claim = A.price_control(A.flag_spikes(df, top, end=CUT), AM, horizon=1, drop_back_to_back=True).loc["Nasdaq-100"]
    new, m = T.score_new_spikes(df, top, CUT)
    ra = T.running_average(new["score"])
    print(f"  claim as of Sep 29: {f(claim.gap_ctrl)} ({f(claim.lo_ctrl)} to {f(claim.hi_ctrl)}), n={int(claim.n_spike)}; "
          f"frozen VXN cutoff {m['cutoff']:.2f}%; model spike coef {f(m['coef'][1])}")
    for _, r in new.iterrows():
        print(f"    new spike {r.report_date:%b %d}: VXN +{r.pct_d_vol:.1f}%, spike week {f(r.net_change_pct_prior_oi)}, "
              f"week after {f(r.y) if pd.notna(r.y) else 'n/a'}, QQQ {r.r_now:+.1f}% , isolated {r.isolated}, "
              f"score {f(r.score) if pd.notna(r.score) else 'n/a'}")
    if ra["n"]:
        print(f"  running average: {f(ra['mean'])} ({f(ra['lo']) if ra['n'] > 1 else 'n/a'} to "
              f"{f(ra['hi']) if ra['n'] > 1 else 'n/a'}), n={ra['n']}")

print("\nROBUSTNESS (Nasdaq-100, week after, held fixed, all years)")
for top in [5, 10, 15, 20, 25]:
    w = A.price_control(A.flag_spikes(df, top), AM, horizon=1, drop_back_to_back=True).loc["Nasdaq-100"]
    print(f"  top {top}%: {f(w.gap_ctrl)} ({f(w.lo_ctrl)} to {f(w.hi_ctrl)}), n={int(w.n_spike)}")
w = A.price_control(A.flag_spikes(df, 10), AM, horizon=1, drop_back_to_back=False).loc["Nasdaq-100"]
print(f"  back-to-back kept, top 10%: {f(w.gap_ctrl)} ({f(w.lo_ctrl)} to {f(w.hi_ctrl)}), n={int(w.n_spike)}")

latest = A.latest_report(A.flag_spikes(df, 10), AM)
print("\nLATEST REPORT (top 10%)")
print(latest[["report_date", "pct_d_vol", "spike_cutoff", "is_spike", "activity", "activity_pctile"]].round(2).to_string())
