# Friday's CFTC report: is the selling over?

Luke Griscom, FA 550 capstone (Executive Dashboard track).

**Live app:** https://cftcpositioningdashboard.streamlit.app/ (free Streamlit hosting: if it shows a sleep screen, click the button to wake it and wait about a minute)

A decision screen for a Nasdaq-100 futures trader reading the CFTC Traders in Financial Futures report on a Friday after an implied-volatility spike. It shows whether asset managers' selling in the week after a spike, with both weeks' price moves held fixed, is still below zero, and scores every new spike against the claim made in A5 (−1.35 points of open interest, top 10% of VXN rises, as of September 29, 2026). The full write-up is `docs/documentation.md`.

## Run it locally

```
pip install -r dashboard/requirements.txt
cd dashboard
streamlit run app.py
```

The app reads `data/processed/positioning_vol_weekly.csv`, which is committed, so it runs without the raw files.

## Rebuild the data from the sources

The raw downloads are not in the repository (Yahoo Finance prices are not redistributed). To rebuild:

1. Download into `data/raw/`:
   - `cftc/`: the CFTC Traders in Financial Futures, Futures Only, Excel files from https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalCompressed/index.htm: `fin_fut_xls_2006_2016.zip` and `fut_fin_xls_2017.zip` to `fut_fin_xls_2026.zip`.
   - `fred/`: VIXCLS, VXNCLS, VXDCLS, RVXCLS, VXVCLS as CSV, e.g. https://fred.stlouisfed.org/graph/fredgraph.csv?id=VXNCLS
   - `etf_free/etf_close_yahoo.csv`: run `python -c "import yfinance as yf; yf.download(['DIA','IWM','QQQ','SPY'], start='2006-05-01', auto_adjust=False, progress=False)['Close'].to_csv('data/raw/etf_free/etf_close_yahoo.csv')"`
2. Run `python pipeline/refresh.py` from the project root. It runs the pipeline, holds back any report the volatility or price files have not reached (`pending_positions.csv`), and reruns validation checks V1 to V6 on the rest. Results: `data/processed/refresh_report.txt`.
3. Run `python docs/doc_numbers.py` to recompute every number quoted in the documentation.

## Files

| Path | What it is |
|---|---|
| `dashboard/app.py` | The Streamlit app: verdict line, this-week tiles, week-after panel, track record, limits, evidence tab with robustness table |
| `dashboard/analysis.py` | A4 statistics (spike flags, event study, price control with HC1 intervals), unchanged |
| `dashboard/track.py` | Out-of-sample scoring of new spikes with the cutoff and model frozen at September 29, 2026 |
| `pipeline/` | The A3 pipeline (A4 revision) and the capstone refresh step |
| `data/processed/` | The analysis-ready data, its validation report and refresh report |
| `docs/documentation.md` | The capstone documentation (question, data, pipeline, design decisions, findings, limitations, falsifiability) |
| `docs/data_dictionary.md` | Every column of the processed data |
| `docs/doc_numbers.py`, `docs/doc_numbers.txt` | Recomputes every number in the documentation, and its latest output |
| `docs/demo_script.md`, `docs/questions_prep.md` | Script for the demo recording; prep notes for the two video questions |
| `decisions.md`, `CLAUDE.md` | My AMR log written by the assistant under the Week 11 rule, and the rule itself |
| `docs/checkin/`, `checkin.md`, `build_outline.md` | The December 2 check-in and the build outline from that point |

Prices are interim (Yahoo Finance), not CRSP. Code written with Claude (Opus 5.5).
