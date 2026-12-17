# Recording script: demo plus the two questions, one video (target 6.5 to 7.5 minutes, must be 5 to 8)

**Before you hit record**
- Open https://cftcpositioningdashboard.streamlit.app/ in Edge. If it shows "This app has gone to sleep", click the button and wait until the dashboard appears.
- Press F11 for full screen. Leave the sensitivity on the middle option (top 10%) and the index on Nasdaq-100.
- Start recording with Win+Alt+R (Xbox Game Bar records the Edge window; turn the microphone on with Win+Alt+M). Stop with Win+Alt+R. The file lands in Videos\Captures.
- Speak at a normal pace. The demo is about 5 minutes with the clicks and the questions about 2.3, so about 7.3 in total (limit 8). If a practice run goes over, drop the "bigger the spike I require" sentence in Question 1 first.

---

## Part 1: the demo (about 5 minutes)

**[0:00, the whole screen]**
This is my FA 550 capstone, an executive dashboard for one reader: a Nasdaq-100 futures trader who opens the CFTC Traders in Financial Futures report on a Friday afternoon after implied volatility has jumped. The report shows asset managers sold that week. The question is whether that selling is finished, or a sign of more next week. It runs on twenty years of weekly CFTC positions, Cboe volatility from FRED and ETF prices, refreshed through the December 14 report, and it's deployed publicly.

**[0:30, the blue verdict box]**
The trader reads this sentence first. The data picks which of three versions appears. This week there was no Nasdaq-100 spike, so it says the pattern doesn't apply, and gives the reference: about 1.4 points of extra selling after past spikes, weaker and uncertain since 2020. I used a sentence instead of a green or red signal, because the evidence supports a lean, not a trade signal.

**[1:00, the three sensitivity buttons]**
The reader chooses how big a volatility jump counts as a spike: the top 5, 10 or 15 percent of weekly rises. Three named levels, because "spike" is a judgment, and a free slider would invite hunting for the most dramatic number.

**[1:20, click "Extremes only (top 5%)", then point at the verdict]**
On the most extreme spikes, the verdict changes to "since 2020, the week after a spike has shown no extra selling." That's my own falsification test showing up on screen.

**[1:40, click back to "top 10%"; point at the two cards]**
Each card answers "is this week a spike, and is the selling unusual?" On the left, the weekly change in the index's own implied vol against the spike cutoff. On the right, asset managers' change in net position, in points of last week's open interest, with its rank since 2006. VXN rose 4 percent against a cutoff near 15, so no spike.

**[2:10, the large −1.37]**
This is the core result. In the week after a Nasdaq-100 spike, asset managers sell about 1.37 points more than in an ordinary week, with both weeks' price moves held fixed, so it isn't just down-week selling. The interval is about −2.1 to −0.6, across 93 spikes since 2006. Right under it is the since-2020 number, −0.51, with an interval that crosses zero, placed there so nobody reads the headline without it.

**[2:45, the dot chart]**
Filled dots are all years, hollow dots since 2020, each with a 95 percent interval. I used dots and intervals instead of bars because in A3 a ranked chart without intervals made index differences look real when they were noise. Here you can see the S&P 500's interval reaches zero: the follow-through is a Nasdaq-100 pattern.

**[3:10, the track record card]**
This is an out-of-sample test of my A5 claim of −1.35. Since September 29 there have been three spikes. Each is scored with the cutoff and the model frozen at that date, so new data can't move the goalposts. October 20 scored −4.17, with the claim; November 3 and 17 scored +1.47 and +3.04, against it. Three spikes can't settle anything, and the screen says so.

**[3:45, the line along the bottom]**
The limits stay on screen: this can't say why they sold; positions are snapshots, so about three trading days pass before the report comes out; and the strong result rests mostly on 2006 to 2019.

**[4:05, click the Evidence tab]**
The evidence tab is for a skeptic. On the left, the raw pattern around a spike: both indexes sell heavily in the spike week, but by the week after, the S&P 500 is close to normal while the Nasdaq-100 keeps selling.

**[4:25, the table on the right]**
The robustness table asks whether the result depends on my choices. It stays below zero at every cutoff from the top 5 to the top 25 percent. In the spike week itself, −2.26 as reported becomes about zero once prices are held fixed. So most of the selling a trader sees in a spike week is just the price move. The part that isn't is the Nasdaq-100 follow-through, and that's the part that has weakened since 2020.

**[4:55, click back to the Decision screen]**

---

## Part 2: the two questions (about 2.3 minutes)

**[Question 1: Who is this for, what question do they have, and does what you built answer it?]**
This is for E-mini futures traders, mainly Nasdaq-100, with the S&P 500 as the comparison, reading the CFTC report on a Friday afternoon. Their question: after a high-volatility week, does the report tell them whether asset managers will keep selling next week?

Does it answer it? Partly. As reported, the biggest selling is in the spike week itself, but most of that is just the price drop: once I hold prices fixed, the spike week is about zero. The week after is where the signal is: about 1.4 points of extra selling over twenty years, even with prices held fixed. The bigger the spike I require, the bigger that selling gets, from about −0.95 at the top 25 percent to −1.4 at the top 5. But since 2020 it isn't distinguishable from zero, so it's a lean, not a prediction.

Where my answer runs out: I don't know exactly why they sell. The selling is there even after accounting for which way the price moved, which goes against both buying at support and trading momentum. My guess is risk management, not wanting to hold into uncertainty, but the CFTC data can't show that. To find out, I would [PICK ONE: (a) check the monthly N-PORT holdings filings of the big mutual funds to see whether they cut equity futures in the weeks after spikes; (b) compare the selling with estimates of flows from volatility-targeting and risk-parity funds, which are built to cut exposure when volatility rises; (c) ask traders on asset-manager desks how their risk limits react to a volatility spike].

**[Question 2: If you built this for a different audience, what elements would remain the same?]**
For a different audience, I'd pick long-term index investors. Their question is different: should I cut my exposure around high-volatility events and buy back in when volatility settles down?

What I'd keep: the spike weeks. The investor's decision still centers on what to do during a high-volatility event, so the same definition of a spike applies. [OPTIONAL: And the sensitivity setting, because how big a spike has to be before you act depends on your risk tolerance.]

What I'd change: I'd drop the CFTC positioning. Most futures aren't held to expiry. They're traded on short time frames as leverage, and an E-mini S&P contract is 50 times the index while a micro is 5 times. So what futures traders did last week doesn't answer a long-term investor's question. In its place I'd add a test of selling at a volatility spike versus holding through it. A lot of the gains and losses happen in those high-volatility stretches, so the answer would depend on the investor's risk tolerance.

**[Stop recording: Win+Alt+R]**
