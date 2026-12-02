"""
pipeline.py: builds the cleaned, integrated A3 dataset from the raw downloads.

Author: Luke Griscom (FA 550, A3). Code written with Claude (Opus 5.5); see amr_log.csv.

Run from the project root:   python pipeline/pipeline.py
Output:  data/processed/positioning_vol_weekly.csv  (one row per report date x index x trader type)
         data/processed/validation_report.txt       (result of every validation check)

Stages, in order (each is one function below):
  1. load_cftc      read the 11 yearly CFTC zips, keep the 6 contract codes
  2. clean_cftc     parse dates, exchange and contract multiplier; stitch the
                    Russell 2000 venues into one series in $50-equivalent contracts
  3. to_long        reshape trader-type column groups into rows; derive net
                    position and net position as a percent of open interest
  4. load_vol       read the 5 FRED series and null out isolated bad prints
  5. integrate      as-of join: each report gets the latest close on or before its date
  6. add_changes    week-over-week changes in positioning and in implied volatility
  7. validate       five checks; the pipeline stops if any fails
  8. export         write the CSV and the validation report

A4 revision (FA 550 A4, Decision log in amr_log.csv): stage 6b, add_prices,
joins each equity index's ETF (SPY, QQQ, DIA, IWM) from a CRSP daily file in
data/raw/crsp/ (or, until WRDS access comes through, free closes in
data/raw/etf_free/), as a weekly return over the same Tuesday-to-Tuesday window as
the positioning changes, and check V6 validates it. If data/raw/crsp/ holds no
file in either folder, the stage is skipped and the output is the A3 output, byte for byte.
"""
import io
import re
import sys
import zipfile

import numpy as np
import pandas as pd

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import config as C  # noqa: E402

POSITION_COLS = [
    f"{p}_Positions_{s}_All"
    for p in ["Dealer", "Asset_Mgr", "Lev_Money", "Other_Rept"]
    for s in ["Long", "Short", "Spread"]
] + ["NonRept_Positions_Long_All", "NonRept_Positions_Short_All",
     "Tot_Rept_Positions_Long_All", "Tot_Rept_Positions_Short_All", "Open_Interest_All"]


# ---------------------------------------------------------------- 1. load
def load_cftc() -> pd.DataFrame:
    """Read every yearly zip as downloaded; keep only the contracts in config."""
    frames = []
    zips = sorted(C.RAW_CFTC.glob("*.zip"))
    if not zips:
        raise FileNotFoundError(f"No CFTC zips found in {C.RAW_CFTC}")
    for z in zips:
        with zipfile.ZipFile(z) as zf:
            name = zf.namelist()[0]                     # each zip holds one .xls
            df = pd.read_excel(io.BytesIO(zf.read(name)))
        df["source_file"] = z.name
        frames.append(df)
    raw = pd.concat(frames, ignore_index=True)
    keep = raw[raw["CFTC_Contract_Market_Code"].isin(C.CONTRACTS)].copy()
    print(f"[load_cftc] {len(raw):,} raw rows across {len(zips)} files; "
          f"{len(keep):,} rows for the {len(C.CONTRACTS)} kept contract codes")
    return keep


# ---------------------------------------------------------------- 2. clean
def _multiplier(units: str) -> float:
    """'"(RUSSELL 2000 INDEX X $100.00)"' -> 100.0. Quotes appear in pre-2017 files."""
    m = re.search(r"\$\s*([\d.]+)", str(units))
    if not m:
        raise ValueError(f"Could not parse a multiplier from {units!r}")
    return float(m.group(1))


def clean_cftc(df: pd.DataFrame) -> pd.DataFrame:
    """Standardize fields, then put the Russell 2000 venues on one footing."""
    df = df.copy()
    df["report_date"] = pd.to_datetime(df["Report_Date_as_MM_DD_YYYY"])
    df["index"] = df["CFTC_Contract_Market_Code"].map(C.CONTRACTS)
    df["exchange"] = df["Market_and_Exchange_Names"].str.split(" - ").str[-1].str.strip().str.upper()
    df["multiplier"] = df["Contract_Units"].map(_multiplier)

    # Russell 2000: convert every position column to $50-multiplier equivalents.
    # A $100 contract carries twice the index exposure of a $50 contract, so it
    # counts as 2. All other contracts keep a factor of 1 (one multiplier each).
    is_r = df["index"].eq("Russell 2000")
    df["unit_factor"] = 1.0
    df.loc[is_r, "unit_factor"] = df.loc[is_r, "multiplier"] / C.RUSSELL_TARGET_MULTIPLIER
    for c in POSITION_COLS:
        df[c] = df[c] * df["unit_factor"]

    # Venue share of open interest, to spot a cross-venue roll: the week when
    # traders still hold the old venue's contract and already hold the new one.
    df["oi50"] = df["Open_Interest_All"]
    df["venue_share"] = df["oi50"] / df.groupby(["report_date", "index"])["oi50"].transform("sum")

    # Sum across venues for the same index and week. Only the Russell 2000 has
    # more than one code in a week (overlaps: Jul-Sep 2008 and Aug 2017-Jun 2018).
    agg = {c: "sum" for c in POSITION_COLS}
    agg.update({"CFTC_Contract_Market_Code": lambda s: "+".join(sorted(s)),
                "exchange": lambda s: "+".join(sorted(set(s))),
                "multiplier": lambda s: "+".join(f"{v:g}" for v in sorted(set(s))),
                "venue_share": "min"})
    out = (df.groupby(["report_date", "index"], as_index=False).agg(agg)
             .rename(columns={"CFTC_Contract_Market_Code": "source_codes",
                              "exchange": "exchanges",
                              "multiplier": "source_multipliers",
                              "venue_share": "min_venue_share"}))
    # A roll week: two venues each holding at least a quarter of the combined
    # open interest. Positions that week are counted on both venues at once, so
    # the summed total overstates exposure and its percentages are not comparable.
    out["venue_roll_week"] = (out["source_codes"].str.contains(r"\+")
                              & out["min_venue_share"].ge(C.ROLL_WEEK_MIN_SHARE))
    n_multi = (out["source_codes"].str.contains(r"\+")).sum()
    print(f"[clean_cftc] {len(df):,} contract rows -> {len(out):,} index-weeks; "
          f"{n_multi} Russell weeks combine two venues; roll weeks: "
          f"{[str(d.date()) for d in out.loc[out.venue_roll_week, 'report_date']]}")
    return out


# ---------------------------------------------------------------- 3. reshape
def to_long(df: pd.DataFrame) -> pd.DataFrame:
    """One row per report date x index x trader type."""
    rows = []
    for prefix, label in C.TRADER_TYPES.items():
        part = df[["report_date", "index", "source_codes", "exchanges",
                   "source_multipliers", "venue_roll_week", "Open_Interest_All"]].copy()
        part["trader_type"] = label
        part["long"] = df[f"{prefix}_Positions_Long_All"]
        part["short"] = df[f"{prefix}_Positions_Short_All"]
        # Nonreportables have no spread column; CFTC computes them as a residual.
        part["spread"] = df.get(f"{prefix}_Positions_Spread_All", 0.0)
        part["is_residual"] = prefix == "NonRept"
        rows.append(part)
    long = pd.concat(rows, ignore_index=True).rename(columns={"Open_Interest_All": "open_interest"})
    long["net"] = long["long"] - long["short"]
    long["net_pct_oi"] = 100 * long["net"] / long["open_interest"]
    long = long.sort_values(["index", "trader_type", "report_date"]).reset_index(drop=True)
    print(f"[to_long] {len(df):,} index-weeks x {len(C.TRADER_TYPES)} trader types = {len(long):,} rows")
    return long


# ---------------------------------------------------------------- 4. volatility
def load_vol() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Read each FRED CSV, drop blank (holiday) rows, null out isolated bad prints.

    An isolated bad print is a close that sits more than 40% away from the
    median of the two closes before it and the two after it, while VIX that day
    sits less than 15% away from its own neighbors' median. The median keeps one
    bad print from making its neighbors look bad too. A real volatility shock moves VIX too; a
    single-series typo does not. Flagged closes are set to missing, so the
    as-of join falls back to the previous day's close.
    """
    series = {}
    for code in sorted(set(C.VOL_SERIES.values()) | {C.TERM_SERIES}):
        s = pd.read_csv(C.RAW_FRED / f"{code}.csv", parse_dates=["observation_date"])
        s = s.set_index("observation_date")[code]
        series[code] = pd.to_numeric(s, errors="coerce").dropna()
    vix = series["VIXCLS"]
    flagged = []
    for code, s in series.items():
        if code == "VIXCLS":
            continue
        nb = pd.concat([s.shift(k) for k in (2, 1, -1, -2)], axis=1).median(axis=1)
        v = vix.reindex(s.index)
        vnb = pd.concat([v.shift(k) for k in (2, 1, -1, -2)], axis=1).median(axis=1)
        bad = ((s / nb - 1).abs() > 0.40) & ((v / vnb - 1).abs() < 0.15)
        for d in s.index[bad]:
            flagged.append({"series": code, "date": d.date(), "value": s[d],
                            "neighbor_median": round(nb[d], 2), "vix": v[d]})
        series[code] = s[~bad]
    flags = pd.DataFrame(flagged)
    print(f"[load_vol] {len(series)} series; {len(flags)} isolated bad prints set to missing")
    return series, flags


# ---------------------------------------------------------------- 5. integrate
def integrate(long: pd.DataFrame, series: dict) -> pd.DataFrame:
    """As-of join: each report row gets its index's latest close on or before the report date."""
    tol = pd.Timedelta(days=C.MAX_VOL_STALENESS_DAYS)
    parts = []
    for idx, code in C.VOL_SERIES.items():
        sub = long[long["index"] == idx].sort_values("report_date")
        vol = series[code].rename("vol_level").reset_index().rename(columns={"observation_date": "vol_date"})
        j = pd.merge_asof(sub, vol, left_on="report_date", right_on="vol_date",
                          direction="backward", tolerance=tol)
        j["vol_series"] = code
        if idx == "VIX":   # term structure for VIX futures only
            term = series[C.TERM_SERIES].rename("vix3m_level").reset_index().rename(
                columns={"observation_date": "vix3m_date"})
            j = pd.merge_asof(j.sort_values("report_date"), term, left_on="report_date",
                              right_on="vix3m_date", direction="backward", tolerance=tol)
            j["term_ratio"] = j["vol_level"] / j["vix3m_level"]
            # Missing before Dec 2007 (no 3-month VIX yet), not False.
            j["term_inverted"] = (j["term_ratio"] > 1).astype("boolean").mask(j["term_ratio"].isna())
        parts.append(j)
    out = pd.concat(parts, ignore_index=True)
    out["vol_staleness_days"] = (out["report_date"] - out["vol_date"]).dt.days
    print(f"[integrate] {len(out):,} rows; {out['vol_level'].isna().sum()} without a volatility value")
    return out


# ---------------------------------------------------------------- 6. changes
def add_changes(df: pd.DataFrame) -> pd.DataFrame:
    """Week-over-week changes within each index x trader type.

    A change is only computed between consecutive reports no more than 10 days
    apart; a longer gap (none expected) would make a 'weekly' change span more
    than one week, so it is left missing instead.
    """
    df = df.sort_values(["index", "trader_type", "report_date"]).copy()
    g = df.groupby(["index", "trader_type"])
    gap = g["report_date"].diff().dt.days
    ok = gap.le(10)
    df["days_since_prev"] = gap
    # Changes into or out of a venue roll week compare against a double-counted
    # week, so they are left missing as well.
    roll = df["venue_roll_week"] | g["venue_roll_week"].shift(1, fill_value=False)
    df["d_net_pct_oi"] = g["net_pct_oi"].diff().where(ok & ~roll)
    # Activity measure: the change in net contracts as a percent of LAST week's
    # open interest. Holding the denominator fixed means a change in market size
    # cannot show up as trading. d_net_pct_oi (stance) minus this is the part of
    # the stance change that came from open interest moving (Decision #34).
    df["net_change_pct_prior_oi"] = (100 * g["net"].diff() / g["open_interest"].shift(1)).where(ok & ~roll)
    df["d_vol"] = g["vol_level"].diff().where(ok)
    df["pct_d_vol"] = (100 * g["vol_level"].pct_change(fill_method=None)).where(ok)
    return df.reset_index(drop=True)


# ---------------------------------------------------------------- 6b. prices (A4)
def _pick(cols: list[str], *names: str) -> str:
    """First column whose lower-cased name is in names (CRSP's legacy and v2 files name fields differently)."""
    low = {c.lower(): c for c in cols}
    for n in names:
        if n in low:
            return low[n]
    raise KeyError(f"None of {names} in CRSP columns {cols}")


def load_prices() -> pd.DataFrame | None:
    """Daily price-only level for each index's ETF, one row per index per trading day.

    Source, in order of preference:
      1. data/raw/crsp/      a CRSP daily file from WRDS (the source the instructor named);
      2. data/raw/etf_free/  interim closes from Yahoo Finance (one wide file, a column per
                             ticker) or Stooq (one file per ticker), used until the WRDS
                             account is approved.
    Price-only returns match what the futures track: the index level, not the
    index plus dividends. CRSP gives them directly (RETX / DlyRetx). Yahoo's
    unadjusted 'Close' is split-adjusted but not dividend-adjusted, which is the
    same basis. The level is built from returns, so a split cannot show up as a crash.
    """
    crsp = sorted(C.RAW_CRSP.glob("*.csv")) if C.RAW_CRSP.exists() else []
    free = sorted(C.RAW_ETF_FREE.glob("*.csv")) if C.RAW_ETF_FREE.exists() else []
    if crsp:
        return _load_crsp(crsp)
    if free:
        return _load_free(free)
    print("[load_prices] no price file in data/raw/crsp/ or data/raw/etf_free/; price stage skipped (A3 output)")
    return None


def _finish(daily: pd.DataFrame, source: str) -> pd.DataFrame:
    """daily: index, date, retx, etf_id. Adds the ETF label, source and cumulative level."""
    parts = []
    for idx, sub in daily.groupby("index"):
        sub = sub.drop_duplicates("date").sort_values("date").copy()
        sub["etf"] = "/".join(C.ETF_TICKERS[idx])
        sub["etf_source"] = source
        sub["level"] = (1 + sub["retx"].fillna(0)).cumprod()
        sub.loc[sub["retx"].isna() & (sub.index != sub.index[0]), "level"] = np.nan   # no usable close that day
        parts.append(sub)
    px = pd.concat(parts, ignore_index=True)
    ids = px.groupby("index")["etf_id"].agg(lambda x: sorted(set(map(str, x))))
    print(f"[load_prices] {source}: " + "; ".join(f"{i} -> {v}" for i, v in ids.items())
          + f"; {px['date'].min().date()} to {px['date'].max().date()}")
    return px


def _load_crsp(files) -> pd.DataFrame:
    if len(files) > 1:
        raise ValueError(f"Expected one CRSP file in {C.RAW_CRSP}, found {[f.name for f in files]}")
    raw = pd.read_csv(files[0], low_memory=False)
    cols = list(raw.columns)
    d = pd.DataFrame({
        "date": pd.to_datetime(raw[_pick(cols, "date", "dlycaldt", "caldt")].astype(str), format="mixed"),
        "permno": raw[_pick(cols, "permno")].astype("Int64"),
        "ticker": raw[_pick(cols, "ticker", "tsymbol", "dlyticker", "ticker_sym")].astype(str).str.strip().str.upper(),
        # Legacy CRSP marks a missing return with a letter code (B, C); those become missing here.
        "retx": pd.to_numeric(raw[_pick(cols, "retx", "dlyretx")], errors="coerce"),
    })
    tick_to_idx = {t: idx for idx, ts in C.ETF_TICKERS.items() for t in ts}
    # Map tickers to PERMNOs, then take each PERMNO's whole history, so the
    # QQQQ years come with QQQ even on dates when the ticker field differs.
    perm_idx = d.assign(index=d["ticker"].map(tick_to_idx)).dropna(subset=["index"]).groupby("permno")["index"].first()
    d = d[d["permno"].isin(perm_idx.index)].copy()
    d["index"] = d["permno"].map(perm_idx)
    d["etf_id"] = "PERMNO " + d["permno"].astype(str)
    return _finish(d[["index", "date", "retx", "etf_id"]], "CRSP via WRDS")


def _load_free(files) -> pd.DataFrame:
    tick_to_idx = {t: idx for idx, ts in C.ETF_TICKERS.items() for t in ts}
    rows = []
    for f in files:
        raw = pd.read_csv(f)
        cols = [str(c).strip() for c in raw.columns]
        raw.columns = cols
        if {"Date", "Close"} <= set(cols):                      # Stooq: one ticker per file, e.g. spy_us_d.csv
            t = f.name.split("_")[0].split(".")[0].upper()
            rows.append(pd.DataFrame({"date": raw["Date"], "ticker": t, "close": raw["Close"]}))
        else:                                                    # Yahoo via yfinance: Date, then one column per ticker
            long = raw.melt(id_vars=cols[0], var_name="ticker", value_name="close").rename(columns={cols[0]: "date"})
            rows.append(long)
    d = pd.concat(rows, ignore_index=True)
    d["date"] = pd.to_datetime(d["date"], errors="coerce", utc=True).dt.tz_localize(None).dt.normalize()
    d["close"] = pd.to_numeric(d["close"], errors="coerce")
    d["ticker"] = d["ticker"].astype(str).str.strip().str.upper()
    d["index"] = d["ticker"].map(tick_to_idx)
    d = d.dropna(subset=["date", "index", "close"]).sort_values(["index", "date"])
    d["retx"] = d.groupby("index")["close"].pct_change(fill_method=None)
    d["etf_id"] = d["ticker"]
    src = "Stooq (interim)" if any("_us_" in f.name.lower() for f in files) else "Yahoo Finance (interim)"
    return _finish(d[["index", "date", "retx", "etf_id"]], src)


def add_prices(df: pd.DataFrame, px: pd.DataFrame | None) -> pd.DataFrame:
    """Weekly ETF return over the same window as each positioning change.

    Each report takes the latest ETF level on or before its date (at most 4
    days old, the Decision #28 rule), and the weekly return is that level over
    the previous report's level, minus 1, in percent. The same 10-day rule as
    add_changes applies, so a 'weekly' return never spans a gap. VIX-futures
    rows have no ETF and stay missing.
    """
    if px is None:
        return df
    tol = pd.Timedelta(days=C.MAX_PRICE_STALENESS_DAYS)
    out = []
    for idx, sub in df.groupby("index", sort=False):
        sub = sub.sort_values("report_date")
        if idx not in C.ETF_TICKERS:
            out.append(sub)
            continue
        p = px[px["index"] == idx].dropna(subset=["level"])[["date", "level", "etf", "etf_id", "etf_source"]]
        wk = sub.drop_duplicates("report_date")[["report_date"]]
        j = pd.merge_asof(wk, p, left_on="report_date", right_on="date", direction="backward", tolerance=tol)
        gap = j["report_date"].diff().dt.days
        j["etf_ret_wk"] = (100 * (j["level"] / j["level"].shift(1) - 1)).where(gap.le(10))
        j["etf_staleness_days"] = (j["report_date"] - j["date"]).dt.days
        j = j.rename(columns={"date": "etf_date"})[["report_date", "etf", "etf_id", "etf_source", "etf_date",
                                                    "etf_staleness_days", "etf_ret_wk"]]
        out.append(sub.merge(j, on="report_date", how="left"))
    res = pd.concat(out, ignore_index=True)
    n = res.loc[res["index"].isin(C.ETF_TICKERS), "etf_ret_wk"].notna().sum()
    print(f"[add_prices] {n:,} equity-index rows with a weekly ETF return")
    return res


def validate_prices(df: pd.DataFrame, px: pd.DataFrame) -> tuple[str, bool]:
    """V6. Every ETF resolves to exactly one security (one PERMNO in CRSP, one ticker
    in the interim file); every equity report inside
    the CRSP date range has a weekly return; no level is staler than allowed;
    weekly returns sit inside a plausible -30% to +30% band."""
    one_perm = bool(df.dropna(subset=["etf_id"]).groupby("index")["etf_id"].nunique().eq(1).all())
    eq = df[df["index"].isin(C.ETF_TICKERS)].drop_duplicates(["index", "report_date"]).sort_values(["index", "report_date"])
    lo, hi = px["date"].min(), px["date"].max()
    prev = eq.groupby("index")["report_date"].shift(1)
    # A weekly return needs this report and the previous one inside the price range, at most 10 days apart.
    inside = eq[(prev >= lo) & (eq["report_date"] <= hi) & (eq["report_date"] - prev).dt.days.le(10)]
    n_miss = int(inside["etf_ret_wk"].isna().sum())
    stale = eq["etf_staleness_days"].max()
    rng = eq["etf_ret_wk"].dropna()
    ok = one_perm and n_miss == 0 and stale <= C.MAX_PRICE_STALENESS_DAYS and rng.between(-30, 30).all()
    src = df["etf_source"].dropna().iloc[0]
    line = (f"[{'PASS' if ok else 'FAIL'}] V6 price join (A4, {src}): one security per ETF ({'yes' if one_perm else 'no'}); "
            f"{n_miss} equity index-weeks inside {lo.date()} to {hi.date()} missing a weekly return; "
            f"max staleness {int(stale)} days (allowed {C.MAX_PRICE_STALENESS_DAYS}); "
            f"weekly returns span {rng.min():.1f}% to {rng.max():.1f}%")
    return line, ok


# ---------------------------------------------------------------- 7. validate
def validate(df: pd.DataFrame, flags: pd.DataFrame) -> list[str]:
    """Five checks. Each returns a line for the report; any failure stops the run."""
    lines, failures = [], []

    def record(name, passed, detail):
        lines.append(f"[{'PASS' if passed else 'FAIL'}] {name}: {detail}")
        if not passed:
            failures.append(name)

    # V1. Position accounting. Within each report, every long (and every short)
    # in the market belongs to some trader type, so longs + spreads summed over
    # all five types must equal open interest, and so must shorts + spreads.
    wk = df.groupby(["report_date", "index"]).agg(
        L=("long", "sum"), S=("short", "sum"), SP=("spread", "sum"),
        OI=("open_interest", "first"), N=("net", "sum"))
    bad_l = ((wk.L + wk.SP) - wk.OI).abs().gt(0.5).sum()
    bad_s = ((wk.S + wk.SP) - wk.OI).abs().gt(0.5).sum()
    bad_n = wk.N.abs().gt(0.5).sum()
    record("V1 position accounting", bad_l == bad_s == bad_n == 0,
           f"{len(wk):,} index-weeks; longs+spreads != OI in {bad_l}, "
           f"shorts+spreads != OI in {bad_s}, net positions not summing to zero in {bad_n}")

    # V2. Grain and coverage. Exactly one row per date x index x trader type,
    # all five trader types present each week, and no gap between consecutive
    # reports longer than 10 days for any index.
    dup = df.duplicated(["report_date", "index", "trader_type"]).sum()
    types = df.groupby(["report_date", "index"])["trader_type"].nunique()
    wk1 = df.drop_duplicates(["index", "report_date"]).sort_values(["index", "report_date"]).copy()
    wk1["gap"] = wk1.groupby("index")["report_date"].diff().dt.days
    eq_gap = wk1.loc[wk1["index"] != "VIX", "gap"].max()
    vix_gaps = {str(d.date()) for d in wk1.loc[(wk1["index"] == "VIX") & (wk1["gap"] > 10), "report_date"]}
    unexpected = vix_gaps ^ set(C.KNOWN_VIX_GAPS)
    weeks = wk1.groupby("index").size().to_dict()
    record("V2 grain and coverage", dup == 0 and types.eq(5).all() and eq_gap <= 10 and not unexpected,
           f"{dup} duplicate keys; {(~types.eq(5)).sum()} index-weeks missing a trader type; "
           f"longest gap in the four equity contracts {int(eq_gap)} days; VIX gaps over 10 days "
           f"match the {len(C.KNOWN_VIX_GAPS)} documented ones ({'yes' if not unexpected else 'no: ' + str(sorted(unexpected))}); "
           f"weeks per index {weeks}")

    # V3. Join integrity. Every row has a volatility close, none older than the
    # allowed staleness, all inside a plausible 5-100 range. VIX rows from
    # Dec 2007 on (when VXV starts) also need a term-structure ratio.
    miss = df["vol_level"].isna().sum()
    stale = df["vol_staleness_days"].max()
    out_rng = (~df["vol_level"].between(5, 100)).sum()
    vixr = df[(df["index"] == "VIX") & (df["report_date"] >= "2007-12-04")]
    term_miss = vixr["term_ratio"].isna().sum()
    record("V3 join integrity", miss == 0 and stale <= C.MAX_VOL_STALENESS_DAYS and out_rng == 0 and term_miss == 0,
           f"{miss} rows missing volatility; max staleness {int(stale)} days "
           f"(allowed {C.MAX_VOL_STALENESS_DAYS}); {out_rng} values outside 5-100; "
           f"{term_miss} VIX rows after Dec 2007 missing a term ratio; "
           f"{len(flags)} bad prints removed before the join")

    # V4. Russell 2000 stitch continuity. After converting to $50 equivalents and
    # summing venues, week-over-week open interest should never jump by more
    # than 2x in either direction. Unconverted, the Dec 2016 resize alone would
    # double the count overnight; a failure here means the stitch is wrong.
    rr = (df[df["index"] == "Russell 2000"].drop_duplicates("report_date")
            .sort_values("report_date").set_index("report_date"))
    r = rr["open_interest"]
    near_roll = rr["venue_roll_week"] | rr["venue_roll_week"].shift(1, fill_value=False)
    ratio = (r / r.shift(1))[~near_roll].dropna()
    worst = ratio.loc[(np.log(ratio)).abs().idxmax()]
    record("V4 Russell stitch continuity", ratio.between(0.5, 2.0).all(),
           f"{len(ratio)} week-over-week open-interest ratios outside the "
           f"{int(rr['venue_roll_week'].sum())} venue roll week(s); most extreme {worst:.2f} "
           f"on {(np.log(ratio)).abs().idxmax().date()}")

    # V5. Range sanity. A net position can never exceed open interest, so net
    # as a percent of OI must sit within -100 to +100.
    rng = df["net_pct_oi"]
    record("V5 net position range", rng.between(-100, 100).all(),
           f"net_pct_oi spans {rng.min():.1f} to {rng.max():.1f}")

    if failures:
        print("\n".join(lines))
        raise AssertionError(f"Validation failed: {failures}")
    return lines


# ---------------------------------------------------------------- 8. export
COLUMNS = ["report_date", "index", "trader_type", "is_residual", "long", "short", "spread",
           "net", "open_interest", "net_pct_oi", "d_net_pct_oi", "net_change_pct_prior_oi", "days_since_prev", "venue_roll_week",
           "vol_series", "vol_date", "vol_level", "vol_staleness_days", "d_vol", "pct_d_vol",
           "vix3m_level", "term_ratio", "term_inverted",
           "source_codes", "exchanges", "source_multipliers"]


PRICE_COLUMNS = ["etf", "etf_id", "etf_source", "etf_date", "etf_staleness_days", "etf_ret_wk"]   # A4 revision


def export(df: pd.DataFrame, lines: list[str], flags: pd.DataFrame) -> None:
    C.OUT_DIR.mkdir(parents=True, exist_ok=True)
    cols = COLUMNS + [c for c in PRICE_COLUMNS if c in df.columns]   # A3 columns first, unchanged
    out = df[cols].sort_values(["report_date", "index", "trader_type"])
    out.to_csv(C.OUT_DIR / "positioning_vol_weekly.csv", index=False, float_format="%.6g")
    report = ["Validation report", "=" * 17, *lines, "",
              "Volatility closes removed as isolated bad prints:",
              flags.to_string(index=False) if len(flags) else "(none)"]
    (C.OUT_DIR / "validation_report.txt").write_text("\n".join(report) + "\n")
    print(f"[export] {len(out):,} rows x {len(cols)} columns -> "
          f"{(C.OUT_DIR / 'positioning_vol_weekly.csv').relative_to(C.ROOT)}")


def run() -> pd.DataFrame:
    raw = load_cftc()
    wide = clean_cftc(raw)
    long = to_long(wide)
    series, flags = load_vol()
    joined = integrate(long, series)
    final = add_changes(joined)
    px = load_prices()                       # A4 revision
    final = add_prices(final, px)
    lines = validate(final, flags)
    if px is not None:
        line, ok = validate_prices(final, px)
        lines.append(line)
        if not ok:
            print("\n".join(lines))
            raise AssertionError("Validation failed: ['V6 price join']")
    print("\n".join(lines))
    export(final, lines, flags)
    return final


if __name__ == "__main__":
    run()
