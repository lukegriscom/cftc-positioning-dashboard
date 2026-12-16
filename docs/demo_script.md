# Demo script (target 6 to 7 minutes, then the two questions)

Before recording: open https://cftcpositioningdashboard.streamlit.app/ in a fresh browser window and wake it if it shows the sleep screen. Set the window to full screen. Start on the Decision screen at the default sensitivity (top 10%). Speak at a normal pace; the script runs about 1,000 words.

---

**[0:00, the whole screen]**
This is my FA 550 capstone, an executive dashboard for one reader: a Nasdaq-100 futures trader who opens the CFTC Traders in Financial Futures report at 3:30 on a Friday after implied volatility has jumped. The report shows asset managers sold that week. The trader's question is whether that selling is finished, or a sign of more next week. Everything on this screen is there to answer that, without me explaining it.

The data is twenty years of weekly CFTC positions, Cboe implied volatility from FRED, and ETF prices, refreshed through the December 14 report. It's deployed publicly, so anyone with the link can open it.

**[0:40, point at the verdict box]**
The first thing the trader reads is the verdict line. It's one sentence, and the data picks which of three versions appears. This week there was no Nasdaq-100 spike, so it says the pattern doesn't apply, and gives the reference number: about 1.4 points of extra selling after past spikes, weaker and uncertain since 2020. I chose a sentence instead of a green or red signal, because the evidence supports a lean, not a trade signal, and a color would claim more than that.

**[1:20, the sensitivity control]**
The one choice the reader makes is how big a volatility jump counts as a spike: the top 5, 10 or 15 percent of weekly rises in the index's own implied vol. I made it three named levels because "spike" is a judgment, and a free slider would invite hunting for the most dramatic number.

**[1:45, click "Extremes only (top 5%)"]**
Watch the verdict when I switch to only the most extreme spikes. It changes to "since 2020, the week after a spike has shown no extra selling once prices are accounted for." That's my own falsification test showing up on screen: for the most extreme spikes, the recent data no longer supports the pattern.

**[2:15, click back to top 10%; point at the four tiles]**
The tiles answer "is this week a spike, and is the selling unusual?" For each index, the left tile is the weekly change in its own implied volatility against the spike cutoff, and the right tile is asset managers' change in net position, in points of last week's open interest, with where it ranks since 2006. This week VXN rose 4 percent against a cutoff near 15, so no spike.

**[2:55, the week-after number and chart]**
This panel is the core of the project. After a Nasdaq-100 spike, asset managers sell about 1.37 points more than in an ordinary week the following week, and that's with both weeks' price moves held fixed, so it isn't just down-week selling. The 95 percent interval runs from about −2.1 to −0.6, across 93 spikes since 2006. As reported, without the price control, it's −1.74.

Directly under it is the since-2020 number, −0.51, with an interval that crosses zero. I put it right there so nobody reads the headline without its weaker recent version.

The chart shows the same estimates as dots with 95 percent intervals, for both indexes: filled dots for all years, hollow dots since 2020. I used dots and intervals rather than bars because in A3 a ranked chart without intervals made differences between indexes look real when they were noise. Here you can see at a glance that the S&P 500's interval touches zero: the follow-through is a Nasdaq-100 pattern.

**[4:05, the track record table]**
The track record is an out-of-sample test. My A5 claim was −1.35, as of September 29. Since then there have been three Nasdaq-100 spikes. Each one is scored with the spike cutoff and the model frozen at September 29, so new data can't redefine a spike or refit the model it's being tested against.

**[4:30, click "How the score works"]**
The score is the week-after change left over once that week's and the spike week's QQQ moves are accounted for. October 20 scored −4.17, in line with the claim. November 3 and November 17 scored +1.47 and +3.04, against it. The average is about zero, with a huge interval, because three spikes can't settle anything. That's why the verdict rests on the since-2020 estimate, which already includes them.

**[5:10, the limits line at the bottom]**
And the limits are always visible, because a limitation on another tab doesn't get read before a trade: this can't say why they sold; the positions are Tuesday snapshots, so about three trading days of the week after have passed before the report comes out; and the strong result rests mostly on 2006 to 2019.

**[5:35, click the Evidence tab]**
The evidence tab is for a skeptical reader. On the left is the raw pattern, as reported, for the weeks around a spike. Both indexes show heavy selling in the spike week; by the week after, the S&P 500 is close to normal while the Nasdaq-100 keeps selling.

**[6:00, the robustness table]**
On the right, the robustness table answers "does this depend on your choices?" The week-after selling stays below zero at every cutoff from the top 5 to the top 25 percent, and with back-to-back spikes kept. Since 2020 it's smaller and crosses zero, and the S&P 500 isn't clearly below zero. The last two rows are the spike week itself: −2.26 as reported becomes about zero once prices are held fixed. So most of the selling a trader sees in a spike week is just the price move. The part that isn't is the follow-through in the Nasdaq-100, and that's the part that's weakened since 2020.

**[6:40, close]**
So the dashboard's answer is: over twenty years, a Nasdaq-100 spike has been followed by extra selling the next week; since 2020 that isn't distinguishable from zero, and the screen says so. And if the since-2020 estimate reaches zero or above, the verdict line switches on its own.

---

**[Then answer the two questions in your own words, on the same recording or a second one.]**
