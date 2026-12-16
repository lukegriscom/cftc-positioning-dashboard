# Data dictionary: `data/processed/positioning_vol_weekly.csv`

One row per **report date x index x trader type**. Built by `pipeline/pipeline.py` (run through `pipeline/refresh.py`). Indexes: S&P 500, Nasdaq-100, Dow, Russell 2000, and VIX futures (kept by the pipeline, not used by the dashboard). Trader types: Dealer, Asset manager, Leveraged funds, Other reportables, Nonreportables.

| Column | Meaning | Unit or values |
|---|---|---|
| `report_date` | CFTC "as of" date: positions at Tuesday's close; published the following Friday | date |
| `index` | Index the futures contract tracks | text |
| `trader_type` | CFTC Traders in Financial Futures category | text |
| `is_residual` | True for Nonreportables, the residual below the CFTC reporting threshold | bool |
| `long`, `short`, `spread` | Positions held by this trader type (Russell 2000 in $50-multiplier equivalents) | contracts |
| `net` | `long` minus `short` | contracts |
| `open_interest` | Total open interest in the contract that week | contracts |
| `net_pct_oi` | `net` / `open_interest` x 100 | percent |
| `d_net_pct_oi` | Week-over-week change in `net_pct_oi` | percentage points |
| `net_change_pct_prior_oi` | Change in `net` since the previous report / previous report's `open_interest` x 100. **The activity measure used on the dashboard** | points of prior OI |
| `days_since_prev` | Days since the previous report for this index | days |
| `venue_roll_week` | Russell 2000 week with two venues each holding at least 25% of open interest | bool |
| `vol_series` | FRED series joined: VIXCLS (S&P 500, VIX), VXNCLS (Nasdaq-100), VXDCLS (Dow), RVXCLS (Russell 2000) | text |
| `vol_date` | Date of the volatility close used (latest on or before `report_date`) | date |
| `vol_level` | Implied volatility close | index points |
| `vol_staleness_days` | `report_date` minus `vol_date`; at most 4 | days |
| `d_vol` | Week-over-week change in `vol_level` | index points |
| `pct_d_vol` | Week-over-week change in `vol_level`. **Spikes are ranked on this** | percent |
| `vix3m_level` | 3-month VIX (VXVCLS) close, VIX rows from December 2007 | index points |
| `term_ratio` | `vol_level` / `vix3m_level` for VIX rows | ratio |
| `term_inverted` | `term_ratio` above 1 | bool |
| `source_codes` | CFTC contract codes summed into the row (Russell 2000 can have two) | text |
| `exchanges` | Exchanges of those contracts | text |
| `source_multipliers` | Contract multipliers before conversion | text |
| `etf` | ETF joined for prices: SPY, QQQ/QQQQ (QQQQ before 2011), DIA, IWM; blank for VIX rows | text |
| `etf_id` | Security identifier (ticker for Yahoo; PERMNO if a CRSP file is used) | text |
| `etf_source` | Price source: "Yahoo Finance (interim)", or CRSP if a CRSP file is present | text |
| `etf_date` | Date of the ETF close used (latest on or before `report_date`) | date |
| `etf_staleness_days` | `report_date` minus `etf_date`; at most 4 | days |
| `etf_ret_wk` | ETF price return from the previous report's close to this report's close | percent |

**Not redistributed.** The raw Yahoo Finance closes stay out of the repository; the processed file carries only the weekly returns derived from them. To rebuild, download the files listed in the README into `data/raw/` and run `python pipeline/refresh.py`.

**Related files.** `pending_positions.csv` holds reports whose volatility or price data has not arrived yet (same columns as the positions part above). `validation_report.txt` and `refresh_report.txt` record the result of checks V1 to V6 on the latest run.
