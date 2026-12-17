# Is the selling over? A decision screen for the Friday CFTC report

Luke Griscom, FA 550 capstone, Executive Dashboard track. December 2026.

**Live dashboard:** https://cftcpositioningdashboard.streamlit.app/ · **Code and data:** https://github.com/lukegriscom/cftc-positioning-dashboard

The reader is a Nasdaq-100 futures trader opening the CFTC Traders in Financial Futures report at 3:30 on a Friday after implied volatility jumped. The report shows asset managers sold. The trader's question is whether that selling is finished or a sign of more to come next week. The dashboard answers it on one screen, without me in the room.

## 1. The question

**Final form.** In the week after a Nasdaq-100 implied-volatility spike, do asset managers sell more E-mini Nasdaq-100 futures than in an ordinary week, once that week's and the spike week's price moves are held fixed, and is that still true in the spikes since 2020?

**What would show it was wrong.** The held-fixed week-after change averaging zero or higher across the spikes since 2020. If that happens, the report adds nothing the price has not already told the trader, and the dashboard's verdict line switches to say so.

**How it moved since the proposal.** Three changes, none to the core test. I dropped "once CRSP prices replace my interim price file" because my WRDS access was never approved, so the answer rests on Yahoo Finance closes. I narrowed four indexes to the Nasdaq-100, with the S&P 500 as the comparison, because that is what my reader trades (cut list item 1). And I added an out-of-sample track record, because new spikes kept arriving after my A5 claim and the fair test was to score them against it rather than refit.

## 2. The data

| Source | What and how big | Coverage | Fields used |
|---|---|---|---|
| CFTC Traders in Financial Futures, futures only, yearly zips from cftc.gov | 1,071 weekly reports; 21,420 rows for the four equity index contracts (4 indexes x 5 trader types) | June 13, 2006 to December 14, 2026 | Report date, contract code, open interest, long, short and spread positions for dealers, asset managers, leveraged funds, other reportables and nonreportables |
| Cboe implied volatility from FRED: VIXCLS, VXNCLS, VXDCLS, RVXCLS, VXVCLS | One daily close per series | 2006 to December 15, 2026 | Close |
| ETF closes for SPY, QQQ, DIA and IWM from Yahoo Finance (`auto_adjust=False`) | 5,191 trading days | May 1, 2006 to December 16, 2026 | Close, turned into Tuesday-to-Tuesday weekly returns |

**How it was collected.** The CFTC builds the report from positions that clearing members and brokers must report for every trader above a size threshold, as of Tuesday's close, and publishes it the following Friday. The CFTC, not the trader, assigns each account to a category, so "asset manager" means the CFTC's asset manager/institutional class (pension funds, endowments, insurers, mutual funds and similar), not a list of named funds. Cboe computes the volatility indexes from option prices; FRED republishes the daily close. Yahoo's closes (with `auto_adjust=False`) are adjusted for splits but not dividends, so weekly returns are price returns. Before each refresh I compare the new downloads with the old: on December 16 every overlapping Yahoo close matched, and FRED had revised 16 closes from November 18 to December 1 (mostly the Russell's RVX), which changed one week of Russell 2000 data and nothing on screen. The newest CFTC report is dated Monday, December 14, not the usual Tuesday; I kept it as published.

**Join keys.** Each report joins to its index's volatility close and its ETF on the report's Tuesday date, taking the latest close on or before it, at most 4 calendar days back. Every report date has a match; the only 4-day-old closes are the October 30, 2012 reports (Hurricane Sandy). Contracts are kept by CFTC contract code, not name, because names change: 13874A (E-mini S&P 500), 209742 (E-mini Nasdaq-100), 124603 (E-mini Dow), 239742 and 23977A (Russell 2000 on CME and ICE).

## 3. What I did to it

The pipeline is my A3 build, revised in A4 and refreshed for the capstone. In order:

1. **Load** the yearly CFTC zips as downloaded and keep the five equity contract codes (and VIX futures, which the capstone does not use).
2. **Clean.** Parse dates, exchange and contract multiplier. The Russell 2000 moved from CME to ICE and back and changed size in 2016, so its positions are converted to $50-multiplier equivalents and the venues summed into one series; weeks where both venues hold at least 25% of open interest are flagged as roll weeks.
3. **Reshape** to one row per report date x index x trader type, with net position = long minus short.
4. **Activity measure.** The change in net position since last week, divided by last week's open interest, in percentage points (`net_change_pct_prior_oi`). Dividing by the prior week's open interest stops a shrinking market from looking like selling, which was the A3 self-interrogation finding.
5. **Load volatility** from FRED and remove isolated bad prints (six in the VXD).
6. **As-of join** of volatility and ETF closes to each report (rule above), then weekly percentage changes in volatility and Tuesday-to-Tuesday ETF returns.
7. **Validate** with six checks, and stop if any fails: V1 positions add up to open interest; V2 one row per key, all five trader types, no gap over 10 days; V3 every row has a volatility close no older than 4 days; V4 the Russell stitch has no jump over 2x; V5 net position stays within plus or minus 100% of open interest; V6 one security per ETF and no missing weekly return.
8. **Refresh** (`pipeline/refresh.py`, added for the capstone). The CFTC file often runs ahead of the FRED and Yahoo files, so the refresh keeps weeks through the last date with both volatility and prices, holds newer reports in `pending_positions.csv`, and reruns V1 to V6 unchanged. It never loosens a check.

**Analysis.** A spike week is one in the top 10% of weekly percentage rises in the index's own implied volatility (VXN for the Nasdaq-100); the reader can switch to 5% or 15%. Ordinary weeks are every other week with a known volatility change. The week-after estimate comes from one regression per index, with HC1 standard errors and spikes followed by another spike left out:

change(t+1) = a + b x spike(t) + c x return(t+1) + d x return(t+1)^2 + e x return(t)

b is the number on the screen: extra selling in the week after a spike, against an ordinary week with the same price moves. The spike-week version drops the t+1 terms. **Track record:** for spikes after September 29, 2026 (my A5 claim date), the cutoff and the coefficients are frozen at that date, and each new spike's score is its actual week-after change minus what the frozen model predicts for an ordinary week with the same returns. `docs/doc_numbers.py` recomputes every number in this document.

## 4. Design decisions

| View | Encoding chosen | Why not the alternative |
|---|---|---|
| Verdict line | One sentence at the top, picked by the data from three wordings (spike this week; no spike; since-2020 average at or above zero) | A green or red signal would claim more than intervals that cross zero since 2020 allow; leaving the reader to interpret the numbers alone fails the "without me in the room" test. |
| Spike sensitivity | Three named levels (top 5, 10, 15%) as radio buttons | A fixed cutoff hides that "spike" is a judgment, and a free slider invites hunting for the most dramatic number; three named levels match how a trader describes a move. |
| Index choice | One dropdown that changes only the big number | I dropped the all-years/since-2020 switch because the chart always shows both, which kept the screen at two controls. |
| This week, 4 tiles | Two big numbers per index: the vol move against its cutoff, and asset managers' change with its rank since 2006 | A table of all five trader types, like my A4 week explorer, buries the two facts the trader needs: is this a spike, and is the selling unusual. |
| The week after, 1 number | The all-years estimate large, with its interval, the as-reported value and the since-2020 estimate under it | A chart alone makes the reader estimate the value the verdict rests on; the since-2020 number sits directly under it so the headline is never read without its weaker recent version. |
| Week-after chart | Dot with 95% interval on one shared axis with zero marked, both indexes and both periods | In A3 a ranked chart without intervals made index differences look real when they were noise; a dot and interval shows at a glance whether zero is inside. |
| Track record | A small table of each new spike with its score, the average, and the method in a pop-up | Three spikes are too few for a chart, and each needs its exact numbers; scoring with prices held fixed rather than as reported tests the claim I actually made. |
| Limits | Three short lines, always visible under the screen | A limitation on another tab is not read before a trade. |
| Evidence: weeks around a spike | Lines with 95% bands for weeks −2 to +4, Nasdaq-100 against the S&P 500, as reported | Showing it held fixed would hide the raw pattern the trader sees in the report, which is the thing the decision screen corrects. |
| Evidence: robustness | One table of checks (cutoffs from 5 to 25%, back-to-back spikes kept, since 2020, S&P 500, spike week raw and held fixed) | Each row answers a different question, so a single chart would imply a series that is not there. |

![Figure 1. The decision screen for the December 14, 2026 report, top-10% sensitivity.](final/decision_screen_2026-12-14.png)

*Figure 1. The decision screen for the December 14, 2026 report, top-10% sensitivity, in the default dark theme.*

![Figure 2. The evidence tab: the raw weeks-around-a-spike path and the robustness table.](final/evidence_screen_2026-12-14.png)

*Figure 2. The evidence tab: the raw weeks-around-a-spike path and the robustness table.*

Colors and theme: blue for the Nasdaq-100 and gray for the S&P 500, so the comparison recedes. The period is shown by fill (filled dot all years, hollow dot since 2020) instead of a paler second blue, which falls below 3:1 contrast on a light background. The app opens in a dark theme and the viewer can switch to light in the menu; every mark color keeps at least 3:1 contrast on both. Layout: the decision screen fits a 1440 x 900 laptop display with the browser in full screen, with no scrolling. To get there I cut the Dow and Russell 2000 tiles (cut list item 1) and moved the track record's method note into a pop-up. The realized-vol trigger chart planned for the evidence tab was cut; the robustness table was built in its place.

## 5. What I found

Numbers are for asset managers at the top-10% cutoff, through the December 14, 2026 report, in points of the prior week's open interest.

1. **In the spike week, the reported selling is mostly the price move.** Nasdaq-100: −2.26 as reported, −0.04 (−0.96 to +0.88) with prices held fixed. S&P 500: −2.32 as reported, −0.68 held fixed.
2. **In the week after a Nasdaq-100 spike, asset managers keep selling, beyond what prices explain.** −1.37 (−2.11 to −0.62) against an ordinary week, 93 spikes from 2006 to 2026. It stays below zero at every cutoff from top 5% (−1.40) to top 25% (−0.95), and with back-to-back spikes kept (−1.42).
3. **The S&P 500 shows no clear week-after selling.** −0.39 (−0.83 to +0.05). The follow-through is a Nasdaq-100 pattern.
4. **Since 2020 the Nasdaq-100 pattern is weaker and not distinguishable from zero.** −0.51 (−1.58 to +0.56), 30 spikes. For the most extreme spikes (top 5%) it is +0.02, so on that setting the verdict line already says the report adds little. The honest answer to my question: below zero over 20 years, not shown in the last six.
5. **Out of sample, the three spikes since my claim do not support it yet.** October 20, November 3 and November 17 scored −4.17, +1.47 and +3.04, an average of +0.11 (−9.31 to +9.53) against the claim's −1.35. The December 1, 8 and 14 reports were not spikes. Three spikes cannot settle it, which is why the verdict line rests on the since-2020 estimate, which already includes them.

## 6. Limitations

1. **It cannot say why they sold.** Holding prices fixed shows the week-after selling is not just down-week selling, but weekly data cannot separate a fund reacting to volatility from one reacting to something else that week, and the CFTC category is broad. I describe it as follow-through, not vol targeting.
2. **The timing works against the reader.** Positions are Tuesday snapshots released Friday, so about three trading days of the "week after" have passed before the trader sees the report. The verdict says so in its own sentence.
3. **The strong result is mostly history.** The all-years estimate rests largely on 2006 to 2019; since 2020 the interval crosses zero, and prices are Yahoo closes, not CRSP.

**What the dashboard could mislead a reader about, and what I did.** The headline −1.37 could be read as a current trading signal, and the sensitivity control could be used to pick whichever cutoff gives the biggest number. To reduce that, the verdict calls it "a lean toward more selling, not a signal" and names the since-2020 weakness in the same sentence; the since-2020 estimate sits directly under the headline; and the evidence tab shows every cutoff side by side, so no single choice can be presented alone.

## 7. The falsifiability line

My central claim is that Nasdaq-100 asset managers sell more in the week after a spike than in an ordinary week, with both weeks' price moves held fixed. It is overturned if the held-fixed week-after estimate for the spikes since 2020, at the top-10% cutoff, comes out at zero or above: today it is −0.51 (−1.58 to +0.56, 30 spikes). Each new isolated spike enters that estimate automatically on the next refresh, and if it crosses zero the verdict line switches to "this report adds little to what the price already told you."

## How AI was used

I built this with Claude (Opus 5.5). The submitted log is `decisions.md`, which the assistant writes under the Week 11 rule in `CLAUDE.md`: date and time, what was suggested, my verdict, and my reason. I set the rule up on December 16, so it covers the final build; decisions from the December 2 check-in session were logged in my semester AMR log before that and are not part of this log. Where I picked a reason from options the assistant offered, the entry says so.
