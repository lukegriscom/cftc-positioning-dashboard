# Friday's CFTC report: is the selling over?

Luke Griscom, FA 550 capstone (Executive Dashboard track).

A decision screen for a Nasdaq-100 futures trader reading the CFTC Traders in Financial Futures report on a Friday after an implied-volatility spike. It shows whether asset managers' selling in the week after a spike, with both weeks' price moves held fixed, is still below zero, and scores every new spike against the claim made in A5 (−1.35 points of open interest, all years, top 10% of VXN rises, as of September 29, 2026).

**Live app:** https://cftcpositioningdashboard.streamlit.app/

## Run it

```
pip install -r dashboard/requirements.txt
cd dashboard
streamlit run app.py
```

The app reads `data/processed/positioning_vol_weekly.csv`, which is committed, so it runs without the raw files.

## Refresh the data (weekly)

1. Download into `data/raw/`: the CFTC 2026 file (`cftc/fut_fin_xls_2026.zip`, from cftc.gov, Traders in Financial Futures, Futures Only), the five FRED series VIXCLS, VXNCLS, VXDCLS, RVXCLS, VXVCLS (`fred/`), and the ETF closes (`etf_free/etf_close_yahoo.csv`, Yahoo Finance via yfinance with `auto_adjust=False`). The raw files are not in the repository.
2. Run `python pipeline/refresh.py`. It reruns the A3 pipeline unchanged, holds back any report the volatility or price files have not reached yet (`pending_positions.csv`), and reruns validation checks V1 to V6 on the rest. See `data/processed/refresh_report.txt`.

## Files

| Path | What it is |
|---|---|
| `dashboard/app.py` | The Streamlit screen: verdict line, this-week tiles, week-after panel, track record, limits, evidence tab |
| `dashboard/analysis.py` | A4 statistics (spike flags, event study, price control with HC1 intervals), unchanged |
| `dashboard/track.py` | Out-of-sample scoring of new spikes with the cutoff and model frozen at September 29, 2026 |
| `pipeline/` | The A3 pipeline and the capstone refresh step |
| `build_outline.md` | Every remaining item, must-have or nice-to-have, with status |
| `docs/checkin/` | Screenshots for the December 2 check-in |

Prices are interim (Yahoo Finance), not CRSP. Code written with Claude (Opus 5.5); decisions are logged in my AMR log (#67 on).
