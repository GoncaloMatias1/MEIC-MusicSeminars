"""Granger causality between virality (Viral 50) and success (Top 200), per track and region.

Follows Oliveira et al. (2025): each chart position is turned into a rank score
(Viral 50: 51 - rank, Top 200: 201 - rank, 0 when the track is not on the chart),
giving two daily time series per track. For each series pair we
  1. keep only days on which both charts were published in that region,
  2. use the window from the first to the last day the track appears in either chart,
  3. skip short or flat series (fewer than MIN_DAYS days on each chart, window < MIN_WINDOW),
  4. difference both series if an ADF test says either is non-stationary,
  5. pick the VAR lag order by AIC (1..MAX_LAG) and run Granger F-tests in both directions.

Input : data/crossover_series.pkl, data/chart_dates.csv.gz   (from extract_series.py)
Output: data/granger/<region>.csv  one row per tested track
Usage : python src/granger.py [region ...]     (default: the regions in DEFAULT_REGIONS)
"""
import sys, warnings, time
from pathlib import Path
from multiprocessing import Pool
import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import adfuller
from statsmodels.tsa.api import VAR

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "granger"
DEFAULT_REGIONS = ["Global", "Portugal", "Spain", "Brazil", "Mexico", "United States",
                   "United Kingdom", "Germany", "France", "Italy"]
MIN_DAYS, MIN_WINDOW, MAX_LAG, ALPHA = 14, 60, 14, 0.05
TOP = {"viral50": 50, "top200": 200}


def test_pair(args):
    track_id, v, t = args
    row = {"track_id": track_id, "n_days": len(v), "days_viral": int((v > 0).sum()), "days_top": int((t > 0).sum())}
    data = pd.DataFrame({"viral": v, "top": t}).astype(float)
    try:
        nonstat = adfuller(data.viral, autolag="AIC")[1] > ALPHA or adfuller(data.top, autolag="AIC")[1] > ALPHA
        if nonstat:
            data = data.diff().dropna()
        if data.viral.std() == 0 or data.top.std() == 0:
            return {**row, "status": "flat"}
        lag = max(1, VAR(data).select_order(maxlags=min(MAX_LAG, len(data) // 5)).aic)
        res = VAR(data).fit(lag)
        p_v2t = res.test_causality("top", ["viral"], kind="f").pvalue
        p_t2v = res.test_causality("viral", ["top"], kind="f").pvalue
        return {**row, "status": "ok", "differenced": nonstat, "lag": lag, "p_viral_to_top": p_v2t, "p_top_to_viral": p_t2v}
    except Exception as e:
        return {**row, "status": f"error: {type(e).__name__}"}


def build_pairs(region, series, dates):
    s = series[series.region == region]
    both = set(dates[(dates.region == region) & (dates.chart == "viral50")].date) & \
           set(dates[(dates.region == region) & (dates.chart == "top200")].date)
    days = pd.DatetimeIndex(sorted(both))
    pairs, skipped = [], 0
    for tid, g in s.groupby("track_id", observed=True):
        start, end = g.date.min(), g.date.max()
        idx = days[(days >= start) & (days <= end)]
        series_ = {}
        for chart, n in TOP.items():
            c = g[g.chart == chart].set_index("date")["rank"]
            series_[chart] = (n + 1 - c).reindex(idx).fillna(0).to_numpy()
        v, t = series_["viral50"], series_["top200"]
        if len(idx) < MIN_WINDOW or (v > 0).sum() < MIN_DAYS or (t > 0).sum() < MIN_DAYS:
            skipped += 1
            continue
        pairs.append((tid, v, t))
    return pairs, skipped


def classify(df):
    v, t = df.p_viral_to_top < ALPHA, df.p_top_to_viral < ALPHA
    return np.select([v & t, v & ~t, ~v & t], ["bidirectional", "viral -> top", "top -> viral"], "none")


if __name__ == "__main__":
    regions = sys.argv[1:] or DEFAULT_REGIONS
    OUT.mkdir(exist_ok=True)
    series = pd.read_pickle(ROOT / "data" / "crossover_series.pkl")
    dates = pd.read_csv(ROOT / "data" / "chart_dates.csv.gz", parse_dates=["date"])
    for region in regions:
        t0 = time.time()
        pairs, skipped = build_pairs(region, series, dates)
        with Pool() as pool:
            rows = pool.map(test_pair, pairs, chunksize=20)
        df = pd.DataFrame(rows)
        df.insert(0, "region", region)
        ok = df.status == "ok"
        df.loc[ok, "relation"] = classify(df[ok])
        df.to_csv(OUT / f"{region.replace(' ', '_')}.csv", index=False)
        print(f"{region}: {len(pairs)} tested, {skipped} too short, {ok.sum()} ok, "
              f"{time.time() - t0:.0f}s ->", df.loc[ok, "relation"].value_counts().to_dict())
