# Capstone build outline

Luke Griscom, FA 550. Executive Dashboard track. Status as of December 2, 2026 (evening, after the data refresh).

Every item is marked **Must** (the dashboard fails its track without it) or **Nice** (cut first if time runs short). The proposal's cut list was B1b, then C3; B1b was cut on December 2, so C3 is now first and the live robustness rows (C2) second, with the fixed A5 table as the fallback (#83). The automated download (A5) stays in scope. Status is **Done**, **Started** or **Not started**. "Waiting on me" means the item needs a decision of mine, logged before I ask Claude for a view.

## A. Data and refresh

| # | Item | Must or Nice | Status | What is left |
|---|---|---|---|---|
| A1 | Rerun the A3 pipeline on the new 2026 CFTC file | Must | Done | Ran December 2. A straight rerun failed V3 (100 rows with no volatility) because the CFTC file now runs to November 3 and my FRED files end October 6. |
| A2 | Refresh step that holds back weeks the vol data has not reached | Must | Done | `pipeline/refresh.py` runs the pipeline unchanged, keeps weeks through the last date with vol and prices (October 6), and writes the four newer reports to `pending_positions.csv`. V1 to V6 run unchanged on the kept weeks and all pass. It only trims trailing weeks; a gap in the middle still fails V3, as in A3. Data through September 29 is identical to A4's. |
| A3 | Fresh FRED files (VIXCLS, VXNCLS, VXDCLS, RVXCLS, VXVCLS) | Must | Done | Downloaded December 2, through December 1. Every value in the old files is unchanged in the new ones. |
| A4 | Yahoo price file past October 29 | Must | Done | Downloaded December 2 with `auto_adjust=False`, through December 2. All 5,159 overlapping days match the old file exactly, so A4 and A5 numbers do not move from the price side. The new 2026 CFTC file runs to November 24; the refresh now joins every week (nothing pending) and V1 to V6 pass. Rows through October 6 are unchanged. |
| A5 | Weekly refresh routine | Must | Started | The rerun is one command (`python pipeline/refresh.py`). Downloading the new CFTC file is still by hand. Nice, kept in scope and off the cut list (#83): automate the download. |
| A6 | A late CFTC release shows as a missing week, not a crash | Must | Not started | Test by removing the newest report and rerunning. |
| A7 | CRSP price stage | Nice | Blocked | WRDS access not approved. The stage exists from A4; the dashboard labels prices as interim. |

## B. Decision screen

| # | Item | Must or Nice | Status | What is left |
|---|---|---|---|---|
| B1a | This-week tiles, S&P 500 and Nasdaq-100 | Must | Done (second version) | Volatility tile and positioning tile side by side for each index: vol move, spike yes or no against the cutoff, asset managers' change and its rank since 2006. |
| B1b | This-week tiles, Dow and Russell 2000 | Nice (cut list 1) | Cut December 2 (#81) | Also removed from the index choice and the week-after chart. |
| B2 | Newer reports with no vol yet | Must | Done with a default | Not needed right now (every week through November 24 is joined); it only matters if the FRED files lag the CFTC file again. Waiting on me: tiles on the newest report flagged "vol pending", or tiles on the newest complete week with newer reports listed below (current default). |
| B3 | "What usually comes next" panel, Nasdaq-100 | Must | Done (second version) | All years large, since 2020 under it, both prices held fixed. Top 10% through November 24: −1.38 (−2.12 to −0.63, 93 spikes); since 2020 −0.48 (−1.59 to +0.63, 29 spikes). The years switch was dropped (#80), so the screen has two controls, sensitivity (#77) and index, as the proposal allows. |
| B4 | Verdict line | Must | Done | My accepted drafts (#67), filled from live numbers and shown at the top of the decision screen. Three cases: spike this week, no spike this week, since-2020 average at or above zero. Claude added a fourth wording for a since-2020 interval fully below zero (#79, for my mark). |
| B5 | Track-record table, spikes since September 29 | Must | Done (first version) | Scored with prices held fixed using the model as of September 29 (#69), cutoff frozen at that date (#76). Top 10%: −4.17, +1.47, +3.04; average +0.11 (−9.31 to +9.53) against the claim −1.35. Three spikes cannot settle it; the proposal's test is the since-2020 average, currently −0.48 (−1.59 to +0.63). |
| B6 | Three limits lines | Must | Done (draft) | Wording carried from A5 `limits.md`; I need to read and approve it. |
| B7 | Fits one laptop screen | Must | Started | After the cut (#81) the decision screen is about 1,570 px tall at 1,400 px wide, down from 1,750; a laptop shows about 800. Next: move the track-record method note and the limits into expanders, and shorten the header. |

## C. Evidence tab

| # | Item | Must or Nice | Status | What is left |
|---|---|---|---|---|
| C1 | Weeks-around-a-spike path, Nasdaq-100 against the S&P 500 | Must | Done (first version) | Raw (prices not held fixed), labeled as such. Week 0: −2.76 and −2.28; week +1: −1.77 and −0.44. |
| C2 | Robustness rows | Must | Not started; least likely to finish (#82) | Week-after result at other spike cutoffs (top 5% to 25%: −1.46 to −0.96), back-to-back spikes in or out, and the matched comparison for the spike week (−0.16, −0.96 to +0.65). The numbers exist in A5 `story_numbers.txt` and `steelman_checks.txt`; this is a table, not new analysis. Fallback: a static table of the A5 numbers, dated September 29. |
| C3 | Implied versus realized vol as the trigger | Nice (cut list 2) | Not started | If cut, one limits line notes the A5 realized-vol result. |

## D. Deployment, testing and write-up

| # | Item | Must or Nice | Status | What is left |
|---|---|---|---|---|
| D1 | Public deployment (Streamlit Community Cloud) | Must | Done | Live at https://cftcpositioningdashboard.streamlit.app/ from the `main` branch of github.com/lukegriscom/cftc-positioning-dashboard. Still to test: pushing refreshed data and seeing the app update. |
| D2 | Two-reader test | Must | Waiting on me | Two people who have not seen the project open it on the latest report and say what they would do. Passes if their answer matches the verdict line without me explaining. Needs B4 and D1 first. |
| D3 | README, limits and AMR log | Must | Started | `amr_log.csv` continues from A5 at #67. |

## Order from here

1. Cut the screen to one laptop height (B7).
2. Missing-vol display (B2), only if the FRED files lag again.
3. Add each Friday's report: re-download the CFTC and FRED files and rerun the refresh.
4. Robustness rows (C2).
5. Run the two-reader test on the live link (D2).
6. Late-release test (A6), then the write-up (D3). C3 only if everything above is done.
