# Prep sheet for the two video questions

These answers are the graded part of the presentation, so they have to be mine. This sheet holds the facts to draw on and the prompts the spec gives. Write each answer in a sentence or two before recording, then say it in your own words.

## Question 1: Who is this for, what question do they have, and does what you built answer it?

The spec wants a **named reader** and a **named question**, not a topic.

**Facts from my own proposal and the build:**
- Proposal: "a Nasdaq-100 futures trader reading the CFTC report at 3:30 on a Friday after an implied-volatility spike, deciding whether the reported selling is finished or a sign of more to come."
- What the screen gives them: the verdict line; this week's vol move against the spike cutoff; asset managers' change and its rank; the week-after estimate (−1.37 all years, −0.51 since 2020, interval crosses zero); the track record (three spikes, average about zero); the limits.
- What it cannot give them: why the asset managers sold; anything about the three trading days that pass before the report comes out; a reliable answer for the market since 2020.
- Not yet done: the two-person test from my proposal (two readers open it on the latest report and say what they would do). If I run it before recording, I can say what they said.

**Write down before recording:**
1. My reader, in one sentence:
2. Their question, in one sentence:
3. Does it answer it? Yes, partly, or no, and the specific reason:
4. Where my answer runs out, using the sentence "I do not know, but here is how I would find out":

## Question 2: If you built this for a different audience, what elements would remain the same?

The spec wants a **named other audience** with **different expectations and questions**, then both halves: what stays, what changes, and why.

**Some audiences to choose from** (pick one, or your own):
- A risk manager or CIO at a pension fund or insurer, the kind of institution inside the CFTC's "asset manager" category, who wants to know how their peers trade around volatility.
- A portfolio manager at a volatility-targeting fund, checking whether its own selling shows up in the data.
- A CFTC or Federal Reserve economist studying whether institutional selling amplifies volatility.
- A financial journalist writing a Friday story about "who sold the dip."

**Parts of the build to sort into "stays" and "changes":**
- The data and pipeline (CFTC, FRED, Yahoo; the six validation checks; the weekly refresh)
- The activity measure (change in net position in points of last week's open interest)
- The spike definition and the sensitivity control
- Holding prices fixed, and the dots with 95% intervals
- The verdict line and its wording
- The track record and the falsification test
- The single index (Nasdaq-100) and the single trader type (asset managers)
- The weekly, Friday-afternoon timing and the one-screen layout
- The limits lines

**Write down before recording:**
1. The other audience, and the question they would bring:
2. What I would keep, and why:
3. What I would change, and why:

## The boundary sentence

"I do not know, but here is how I would find out." The spec says a stated boundary scores and a confident wrong answer does not. One place it fits naturally: whether the pattern since 2020 is real or noise.
