"""
profile_data.py: summary statistics for profile.md, from the raw files before any cleaning
and from the integrated output after it.

Author: Luke Griscom (FA 550, A3). Code written with Claude (Opus 5.5); see amr_log.csv.
Run from the project root after pipeline.py:   python pipeline/profile_data.py
Writes data/processed/profile_stats.txt
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402
import pipeline as P  # noqa: E402

out = []
p = out.append
pd.set_option("display.width", 200)

raw = P.load_cftc()
p("== CFTC TFF, kept contracts, raw ==")
p(f"rows {len(raw):,}, columns {raw.shape[1]}")
raw["report_date"] = pd.to_datetime(raw["Report_Date_as_MM_DD_YYYY"])
p(raw.groupby(["CFTC_Contract_Market_Code", "Market_and_Exchange_Names", "Contract_Units"])["report_date"]
     .agg(["size", "min", "max"]).to_string())
p("\nweekday of report date (0=Mon): " + str(raw["report_date"].dt.dayofweek.value_counts().to_dict()))
na = raw.isna().sum(); p("\ncolumns with blanks:\n" + na[na > 0].to_string())
tc = [c for c in raw.columns if c.startswith("Traders_") and raw[c].isna().any()]
p(f"\ntrader-count columns with blanks: {len(tc)}")
p("\nopen interest by contract (median, min, max):")
p(raw.groupby("CFTC_Contract_Market_Code")["Open_Interest_All"].agg(["median", "min", "max"]).to_string())

p("\n== FRED volatility series, raw ==")
for code in sorted(set(C.VOL_SERIES.values()) | {C.TERM_SERIES}):
    s = pd.read_csv(C.RAW_FRED / f"{code}.csv", parse_dates=["observation_date"]).set_index("observation_date")[code]
    v = pd.to_numeric(s, errors="coerce")
    p(f"{code}: {len(s):,} rows {s.index.min().date()} to {s.index.max().date()}; blanks {v.isna().sum()}; "
      f"min {v.min()} median {v.median()} max {v.max()}")

f = pd.read_csv(C.OUT_DIR / "positioning_vol_weekly.csv", parse_dates=["report_date"])
p("\n== Integrated output ==")
p(f"rows {len(f):,}, columns {f.shape[1]}")
p("net_pct_oi by trader type and index (mean):")
p(f.pivot_table(index="trader_type", columns="index", values="net_pct_oi", aggfunc="mean").round(1).to_string())
p("\nd_net_pct_oi standard deviation by trader type and index:")
p(f.pivot_table(index="trader_type", columns="index", values="d_net_pct_oi", aggfunc="std").round(2).to_string())
p("\nweekly % change in implied vol by index (describe):")
w = f.drop_duplicates(["report_date", "index"])
p(w.groupby("index")["pct_d_vol"].describe().round(2).to_string())
v = w[w["index"] == "VIX"]
p(f"\nVIX weeks with term ratio: {v['term_ratio'].notna().sum()}; inverted (VIX > 3-month): {int(v['term_inverted'].sum())}")
p("\nmissing values in the output:\n" + f.isna().sum()[f.isna().sum() > 0].to_string())

(C.OUT_DIR / "profile_stats.txt").write_text("\n".join(out) + "\n")
print("[profile_data] wrote data/processed/profile_stats.txt")
