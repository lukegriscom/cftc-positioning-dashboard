"""
track.py: scoring new spikes against the A5 claim (capstone track record).

Author: Luke Griscom (FA 550, capstone). Code written with Claude (Opus 5.5); scoring rule accepted in AMR #69.

The claim is the spike coefficient b in the A4/A5 week-after model, fitted on data through the claim date:
    change(t+1) = a + b*spike(t) + c*return(t+1) + d*return(t+1)^2 + e*return(t)
Each new isolated spike is scored out of sample with the coefficients frozen at the claim date:
    score = actual change(t+1) - (a + c*return(t+1) + d*return(t+1)^2 + e*return(t))
that is, the week-after change left over once that week's and the spike week's price moves are accounted for,
measured against an ordinary week. A score near b agrees with the claim; a score near zero does not.
analysis.py (A4) is unchanged; this module reuses its spike flags and OLS.
"""
import numpy as np
import pandas as pd
from scipy import stats

import analysis as A

AM = "Asset manager"


def _frame(f: pd.DataFrame, index: str) -> pd.DataFrame:
    d = f[(f["trader_type"] == AM) & (f["index"] == index)].sort_values("report_date").reset_index(drop=True)
    d["y"] = d["net_change_pct_prior_oi"].shift(-1)
    d["r_now"] = d["etf_ret_wk"].shift(-1)
    d["r_spk"] = d["etf_ret_wk"]
    d["next_spike"] = d["spike"].shift(-1)
    return d


def claim_model(df: pd.DataFrame, top: float, cutoff, index: str = "Nasdaq-100") -> dict:
    """Fit the week-after model on data through the claim date, exactly as price_control(horizon=1,
    drop_back_to_back=True) does, and return its coefficients plus the spike cutoff in force then."""
    f = A.flag_spikes(df, top, end=cutoff)
    d = _frame(f, index)
    keep = (d["ordinary"] | d["spike"]) & ~(d["spike"] & d["next_spike"].fillna(False).astype(bool))
    d = d[keep].dropna(subset=["y", "r_now", "r_spk"])
    y = d["y"].to_numpy(float)
    s = d["spike"].astype(float).to_numpy()
    r, r0 = d["r_now"].to_numpy(float), d["r_spk"].to_numpy(float)
    X = np.column_stack([np.ones_like(y), s, r, r ** 2, r0])
    b, se = A._ols(y, X)
    return dict(coef=b, se=se, n=len(y), n_spike=int(s.sum()),
                cutoff=float(f.loc[f["index"] == index, "spike_cutoff"].iloc[0]))


def score_new_spikes(df: pd.DataFrame, top: float, cutoff, index: str = "Nasdaq-100") -> tuple:
    """Every spike after the claim date (cutoff frozen at the claim date), with its out-of-sample score.
    Returns (table, model). Spikes followed by another spike, or with no week after yet, get no score."""
    m = claim_model(df, top, cutoff, index)
    a, b, c, dq, e = m["coef"]
    d = df[(df["trader_type"] == AM) & (df["index"] == index)].sort_values("report_date").reset_index(drop=True)
    d["spike"] = d["pct_d_vol"] >= m["cutoff"]
    d["y"] = d["net_change_pct_prior_oi"].shift(-1)
    d["r_now"] = d["etf_ret_wk"].shift(-1)
    d["r_spk"] = d["etf_ret_wk"]
    d["next_spike"] = d["spike"].shift(-1)
    new = d[(d["report_date"] > pd.Timestamp(cutoff)) & d["spike"]].copy()
    expected = a + c * new["r_now"] + dq * new["r_now"] ** 2 + e * new["r_spk"]
    isolated = new["next_spike"].eq(False)
    new["isolated"] = np.where(new["next_spike"].isna(), "pending", np.where(isolated, "yes", "no"))
    new["score"] = (new["y"] - expected).where(isolated)
    return new, m


def running_average(scores: pd.Series) -> dict:
    """Mean of the scored new spikes with a t-based 95% interval (few spikes, so not the normal 1.96)."""
    v = scores.dropna().to_numpy(float)
    n = len(v)
    if n == 0:
        return dict(n=0, mean=np.nan, lo=np.nan, hi=np.nan)
    if n == 1:
        return dict(n=1, mean=v[0], lo=np.nan, hi=np.nan)
    half = stats.t.ppf(0.975, n - 1) * v.std(ddof=1) / np.sqrt(n)
    return dict(n=n, mean=v.mean(), lo=v.mean() - half, hi=v.mean() + half)
