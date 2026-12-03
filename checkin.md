# Capstone Check-in

Luke Griscom, FA 550. Executive Dashboard track. December 2, 2026.

**Repository:** https://github.com/lukegriscom/cftc-positioning-dashboard (code, processed data, README with run steps; screenshots in `docs/checkin/`)

**Running artifact:** https://cftcpositioningdashboard.streamlit.app/ (Streamlit Community Cloud, public, deployed December 2)

## 1. What exists

**Built and working**

- **Data refresh.** `pipeline/refresh.py` reruns my A3 pipeline on fresh CFTC, FRED and Yahoo files and holds back any report the volatility data has not reached; on December 2 it joined every report through November 24 and passed all six validation checks. *Evidence:* `data/processed/refresh_report.txt` ("Joined through (vol and prices): 2026-11-24"; "[PASS] V1" to "[PASS] V6").
- **New files checked against old ones.** Before using the December 2 downloads I compared them with my October copies: every overlapping FRED value and all 5,159 overlapping trading days of ETF prices match, and every row through October 6 is unchanged. *Evidence:* AMR #75.
- **Public deployment.** The dashboard runs at the link above for anyone, built from the repository's `main` branch. *Evidence:* the link; I opened it after deploying and it shows the same numbers as Figure 1.
- **Decision screen on real data.** A Streamlit page with the verdict line, this-week tiles for the Nasdaq-100 and S&P 500, the week-after panel (all years −1.38, since 2020 −0.48), the track record and three limits lines. *Evidence:* Figure 1; `dashboard/app.py`.
- **Two controls that work.** Spike sensitivity (top 5, 10 or 15% of weekly vol rises) changes every number on the screen, and the index choice changes the week-after panel. *Evidence:* Figure 1 (top 10%) against Figure 2 (top 5%), where the claim becomes −1.46 and only the November 3 spike qualifies.
- **Track record scored out of sample.** Three new isolated Nasdaq-100 spikes (October 20, November 3, November 17) are scored with the spike cutoff and the model frozen at September 29; the frozen model reproduces my A5 claim of −1.35 exactly. Scores: −4.17, +1.47, +3.04, average +0.11 (95% interval −9.31 to +9.53). *Evidence:* Figure 1; `dashboard/track.py`.
- **Evidence tab, first chart.** Weeks around a spike, Nasdaq-100 against the S&P 500, as reported. *Evidence:* Figure 3.

**Started and not working**

- **One-screen fit.** The decision screen is about 1,570 px tall at 1,400 px wide, about twice a laptop screen; my proposal says it fits on one.
- **Robustness rows** on the evidence tab: not built. The numbers exist only in my A5 output files.
- **Realized-vol trigger chart:** not built.
- **Weekly refresh:** the rerun is one command, but downloading the three sources is by hand, and a late CFTC release has not been tested.
- **Two-reader test:** no readers chosen yet.

## 2. What changed since the proposal

| Change | What it was | What it is now | What forced it |
|---|---|---|---|
| Controls | Index and era (all years or since 2020) | Index and spike sensitivity (top 5, 10 or 15%); both eras always shown | Adding the weeks after September 29 recalculated the top-10% cutoff and flipped three pre-claim weeks between spike and not-spike. That made me decide how unusual a spike must be is the reader's choice of sensitivity to volatility (#77). A third control broke my own two-control limit, so the era switch went (#80). |
| Scope | Four indexes | Nasdaq-100 and S&P 500 | My reader trades the Nasdaq-100 and the S&P 500 is the comparison that makes it an exception; the screen was too tall. This was item 1 on my cut list (#81). |
| Method (added) | "Scored against the A5 claim as it arrives" | Each new spike scored with prices held fixed, with the cutoff and model frozen at September 29 | Without freezing them, new weeks would redefine spikes and refit the model during the test (#69, #76). |
| Verdict | Not yet written | Three wordings chosen by the data: a spike this week, no spike this week, or a since-2020 average at or above zero | The proposal named the verdict as the hard part; I accepted drafted wording that matches each case (#67, #79). |

**Not changed:** the question, the data sources (Yahoo prices are still interim; WRDS access for CRSP has not been approved), the tool and the track.

**What I tested that could have changed the question.** My proposal says I am wrong if the held-fixed week-after change averages zero or higher across the spikes since 2020. With three new spikes added, that average is −0.48 (−1.59 to +0.63, 29 spikes): still below zero, but not distinguishable from it. The three new spikes alone average +0.11, which leans against the claim but is far too few to decide it. The question is unchanged and still falsifiable; if it fails, the screen switches to its third verdict wording.

## 3. What is at risk

| Item | Must or nice | Status |
|---|---|---|
| Redeploy after each weekly refresh (push the new processed data) | Must | Not tested yet; deployment itself works |
| Decision screen fits one laptop screen | Must | Started (1,570 px, target about 800) |
| Robustness results on the evidence tab | Must | Not started (live rows are cut-list item 2; the fixed A5 table is the fallback) |
| Two-reader test | Must | No readers yet; planned for the week after the check-in |
| A late CFTC release shows as a missing week, not a crash | Must | Not tested |
| Weekly refresh documented and run each Friday | Must | Works by hand; documented in the README |
| README, limits and final write-up | Must | README started |
| What the screen shows if the FRED files lag the CFTC file | Must | A default is built; my choice is pending (#68) |
| Realized-vol trigger chart | Nice | Not started |
| Automated download of the three sources | Nice | Not started; kept in scope, off the cut list |
| CRSP prices instead of Yahoo | Nice | Blocked on WRDS access |

**Least likely to finish:** the robustness rows (#82). If they do not come together, the evidence tab shows the A5 robustness numbers as a static table dated September 29 (week-after results at top 5% to 25%, from −1.46 to −0.96; back-to-back spikes in or out; the matched comparison), labeled as not updating with new data.

**Cut list revisited.** Item 1, the Dow and Russell 2000 tiles, is cut. Item 2, the realized-vol trigger chart, stays and is now first. The new second item is the live robustness rows: if time runs short, the evidence tab uses the fixed A5 table above instead. I considered the automated download for that slot and kept it in scope (#83).

## 4. The log

My capstone AMR log has 17 entries (#67 to #83), continuing the A1 to A5 log, all written on December 2. Nothing is logged between the proposal (November 11) and today because nothing capstone-specific was built in that time, and that gap is real. Today the log was kept as I went: each entry was written when the decision came up, and where I had no answer yet (#67, #69) my "I don't know yet" was logged before Claude's suggestion. Three entries are marked (#67 and #69 Accept with reasons; #80 Accept, reason still to write). The other 14 are unmarked; I am leaving them open rather than filling them in quickly to submit.

<div style="page-break-before: always"></div>

## Evidence

**Figure 1.** Decision screen, top 10% sensitivity, November 24 report.

![Decision screen at top 10%](docs/checkin/decision_screen_2026-12-02.png)

**Figure 2.** The same screen at top 5% sensitivity: the claim becomes −1.46 and only the November 3 spike qualifies.

![Decision screen at top 5%](docs/checkin/decision_screen_top5_2026-12-02.png)

**Figure 3.** Evidence tab: weeks around a spike, as reported.

![Evidence tab](docs/checkin/evidence_tab_2026-12-02.png)
