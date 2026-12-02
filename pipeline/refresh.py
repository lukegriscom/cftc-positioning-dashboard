"""
refresh.py: the weekly refresh for the capstone dashboard.

Author: Luke Griscom (FA 550, capstone). Code written with Claude (Opus 5.5); see amr_log.csv (#67 on).

It runs the A3/A4 pipeline stages unchanged on whatever is in data/raw/, then handles
the normal state of a weekly refresh: the CFTC file is usually newer than the volatility
and price files. Instead of failing, it

  1. finds the newest report date on which every row has a volatility close and every
     equity index has a weekly ETF return ("joined through"),
  2. holds back only the report dates after that, and only if they are all at the end
     of the sample (a gap in the middle still fails, as in A3),
  3. runs every A3/A4 validation check, unchanged, on the weeks it keeps,
  4. writes the held-back weeks' positions to data/processed/pending_positions.csv so the
     dashboard can show the newest report as "positions only, volatility pending", and
  5. writes data/processed/refresh_report.txt saying what is joined, what is pending and why.

From the project root:  python pipeline/refresh.py
"""
import hashlib
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import config as C          # noqa: E402
import pipeline as P        # noqa: E402

EQUITY = ["S&P 500", "Nasdaq-100", "Dow", "Russell 2000"]


def complete_by_date(df: pd.DataFrame) -> pd.Series:
    """True for report dates where every row has a vol close and every equity index has an ETF return
    (the first week of an index has no return by construction, so only dates after the first are checked)."""
    has_vol = df.groupby("report_date")["vol_level"].apply(lambda s: s.notna().all())
    eq = df[df["index"].isin(EQUITY)]
    if "etf_ret_wk" in eq.columns:
        first = eq["report_date"].min()
        has_px = eq.groupby("report_date")["etf_ret_wk"].apply(lambda s: s.notna().all())
        has_px.loc[first] = True
    else:
        has_px = has_vol & True
    return (has_vol & has_px.reindex(has_vol.index, fill_value=False)).sort_index()


def main() -> None:
    raw = P.load_cftc()
    wide = P.clean_cftc(raw)
    long = P.to_long(wide)
    series, flags = P.load_vol()
    final = P.add_changes(P.integrate(long, series))
    px = P.load_prices()
    final = P.add_prices(final, px)

    ok = complete_by_date(final)
    latest_positions = ok.index.max()
    incomplete = ok[~ok]
    joined_through = ok[ok].index.max()
    trailing = incomplete.index[incomplete.index > joined_through]
    middle = incomplete.index[incomplete.index <= joined_through]
    # A missing week in the middle of the sample is a real data problem: keep it in, so V3/V6 fail as in A3.
    keep = final[final["report_date"] <= joined_through].copy()
    pending = final[final["report_date"].isin(trailing)].copy()

    lines = P.validate(keep, flags)
    if px is not None:
        line, passed = P.validate_prices(keep, px)
        lines.append(line)
        if not passed:
            print("\n".join(lines))
            raise AssertionError("Validation failed: ['V6 price join']")
    print("\n".join(lines))
    P.export(keep, lines, flags)

    cols = ["report_date", "index", "trader_type", "long", "short", "net", "open_interest",
            "net_pct_oi", "net_change_pct_prior_oi", "days_since_prev", "venue_roll_week"]
    pending[cols].sort_values(["report_date", "index", "trader_type"]).to_csv(
        C.OUT_DIR / "pending_positions.csv", index=False, float_format="%.6g")

    vol_last = {k: str(v.dropna().index.max().date()) for k, v in series.items() if hasattr(v, "dropna")} \
        if isinstance(series, dict) else {}
    out_csv = C.OUT_DIR / "positioning_vol_weekly.csv"
    md5 = hashlib.md5(out_csv.read_bytes()).hexdigest()
    rep = [
        "Refresh report", "=" * 14,
        f"CFTC files: {', '.join(sorted(p.name for p in C.RAW_CFTC.glob('*.zip')))}",
        f"Newest CFTC report (positions):  {latest_positions.date()}",
        f"Joined through (vol and prices): {joined_through.date()}",
        f"Held back as pending (positions only): {[str(d.date()) for d in trailing] or 'none'}",
        f"Incomplete weeks inside the sample (left in, so validation decides): {[str(d.date()) for d in middle] or 'none'}",
        f"Last volatility close per series: {vol_last or 'see validation_report.txt'}",
        f"Last ETF close in the price file: {px['date'].max().date() if px is not None else 'no price file'}",
        "",
        *lines,
        "",
        f"positioning_vol_weekly.csv: {len(keep):,} rows, MD5 {md5}",
        f"pending_positions.csv: {len(pending):,} rows",
    ]
    (C.OUT_DIR / "refresh_report.txt").write_text("\n".join(rep) + "\n")
    print("\n".join(rep[:8]))


if __name__ == "__main__":
    main()
