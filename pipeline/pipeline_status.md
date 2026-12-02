# Pipeline status

Luke Griscom, FA 550, A4.

This folder is the A3 pipeline, revised in A4. One stage and one check were added; nothing else changed.

- **Added:** stage 6b, `add_prices` in `pipeline.py`, with its settings in `config.py` (`ETF_TICKERS`, `MAX_PRICE_STALENESS_DAYS`, `RAW_CRSP`, `RAW_ETF_FREE`). It appends a weekly Tuesday-to-Tuesday return for each equity index's ETF: SPY, QQQ (QQQQ before 2011), DIA, IWM.
- **Added:** check V6, which requires one security per ETF, no equity week inside the price range missing a return, staleness within 4 days, and weekly returns within plus or minus 30%.
- **Unchanged:** stages 1 to 8 and checks V1 to V5. The first 26 output columns still hash to the A3 value (MD5 `95a0793b13f1da46c1e7ae99b07edce3`). With no price file in `data/raw/crsp/` or `data/raw/etf_free/`, the output is the A3 file byte for byte.
- **Reproducibility:** a fresh-folder run of the A4 version gives the full 32-column output with MD5 `3b38be64bbc33b1affcabaedc3a1b534`, matching `data/processed/positioning_vol_weekly.csv` in this submission.
- **Source order:** a CRSP daily file in `data/raw/crsp/` if present (the source my instructor named), otherwise the interim Yahoo Finance closes in `data/raw/etf_free/`.

Run from the project root: `pip install -r pipeline/requirements.txt`, then `python pipeline/run_all.py`. Why the revision was needed, and what it showed, is in `a3_validation.md`, section 5 (Decisions #46 and #47).
