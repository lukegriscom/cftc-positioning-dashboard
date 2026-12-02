"""
config.py: every setting the pipeline depends on, in one place.

Author: Luke Griscom (FA 550, A3). Code written with Claude (Opus 5.5); see amr_log.csv.

Change a setting here rather than editing pipeline.py. Paths are relative to the
project root (the folder that contains pipeline/ and data/), so the pipeline runs
from any copy of the project.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_CFTC = ROOT / "data" / "raw" / "cftc"      # yearly CFTC TFF zips, as downloaded
RAW_FRED = ROOT / "data" / "raw" / "fred"      # FRED CSVs, as downloaded
RAW_CRSP = ROOT / "data" / "raw" / "crsp"      # CRSP daily ETF file from WRDS, as downloaded (A4 revision)
RAW_ETF_FREE = ROOT / "data" / "raw" / "etf_free"  # interim free ETF closes (Yahoo Finance or Stooq), used only if no CRSP file
OUT_DIR = ROOT / "data" / "processed"
VIZ_DIR = ROOT / "visualizations"

# CFTC contract market codes kept, mapped to the index each one tracks.
# Codes stay stable when CFTC renames a market, so we filter on code, not name.
# Big contracts (e.g. 138741), Consolidated series (13874+, from 2010 only) and
# Micro E-minis (reported from 2020 to 2022) are excluded; see amr_log.csv.
CONTRACTS = {
    "13874A": "S&P 500",      # E-mini S&P 500, CME, $50 x index
    "209742": "Nasdaq-100",   # E-mini Nasdaq-100, CME, $20 x index
    "124603": "Dow",          # E-mini Dow, CBOT, $5 x index
    "239742": "Russell 2000", # E-mini Russell 2000, CME ($100 to 2008, $50 from 2017)
    "23977A": "Russell 2000", # Russell 2000 mini, ICE ($100 to Nov 2016, then $50)
    "1170E1": "VIX",          # VIX futures, CBOE Futures Exchange, $1000 x index
}

# Russell 2000 positions are converted to $50-multiplier equivalents so the
# series is comparable across the CME-to-ICE-to-CME moves and the 2016 resize.
RUSSELL_TARGET_MULTIPLIER = 50

# A week in which two Russell venues each hold at least this share of combined
# open interest is a cross-venue roll week (positions counted on both venues).
ROLL_WEEK_MIN_SHARE = 0.25

# FRED series and the index each one measures implied volatility for.
VOL_SERIES = {
    "S&P 500": "VIXCLS",
    "Nasdaq-100": "VXNCLS",
    "Dow": "VXDCLS",
    "Russell 2000": "RVXCLS",
    "VIX": "VIXCLS",   # VIX futures are joined to the VIX index itself
}
TERM_SERIES = "VXVCLS"  # 3-month VIX, for the VIX term structure (from Dec 2007)

# The as-of join may use a close at most this many calendar days before the
# report date. A Tuesday report normally uses Tuesday's close; 4 days covers a
# Monday holiday plus a weekend with room to spare. Anything staler fails validation.
MAX_VOL_STALENESS_DAYS = 4

# VIX futures are missing from the TFF files for these stretches. Each date is
# the first report after a gap longer than 10 days. Validation fails if the
# data shows any other gap, so a new gap cannot slip through unnoticed.
KNOWN_VIX_GAPS = ["2007-01-03", "2008-01-08", "2008-12-16", "2009-06-02", "2009-06-30"]

# Trader types in the TFF report, mapped from CFTC column prefixes.
TRADER_TYPES = {
    "Dealer": "Dealer",
    "Asset_Mgr": "Asset manager",
    "Lev_Money": "Leveraged funds",
    "Other_Rept": "Other reportables",
    "NonRept": "Nonreportables",
}

# ---- A4 revision: index ETF prices from CRSP (WRDS), for the price control.
# Each equity index maps to the ETF that tracks it. The Nasdaq-100 ETF traded
# as QQQQ from December 2004 to March 2011 and as QQQ otherwise; both tickers
# must resolve to one PERMNO (CRSP's permanent security ID), which validation
# check V6 confirms, so a reused ticker cannot splice in an unrelated security.
ETF_TICKERS = {
    "S&P 500": ("SPY",),
    "Nasdaq-100": ("QQQ", "QQQQ"),
    "Dow": ("DIA",),
    "Russell 2000": ("IWM",),
}
# Same tolerance as the volatility join (Decision #28): the latest close on or
# before the report date, at most 4 calendar days old.
MAX_PRICE_STALENESS_DAYS = 4
