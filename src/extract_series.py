"""Extract the daily chart positions of every crossover track (in both charts of the same region).

Input : data/charts.csv                    (raw Kaggle file, 26M rows)
        data/track_chart_summary.csv.gz    (from prepare_data.py)
Output: data/crossover_series.pkl          region, track_id, date, chart, rank  (~15M rows, not in git)
        data/chart_dates.csv.gz            region, chart, date  (days on which each chart was published)

Usage: python src/extract_series.py [path/to/charts.csv]
       python src/extract_series.py [path/to/charts.csv] --part I --nparts N   (process a slice, then --merge N)
"""
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
args = [a for a in sys.argv[1:]]
SRC = Path(args[0]) if args and not args[0].startswith("--") else ROOT / "data" / "charts.csv"
OUT_SERIES = ROOT / "data" / "crossover_series.pkl"
OUT_DATES = ROOT / "data" / "chart_dates.csv.gz"
TOTAL_ROWS = 26_173_514
NAMES = ["title", "rank", "date", "artist", "url", "region", "chart", "trend", "streams"]


def crossover_keys():
    s = pd.read_csv(ROOT / "data" / "track_chart_summary.csv.gz", usecols=["region", "chart", "track_id"])
    n = s.groupby(["region", "track_id"]).chart.nunique()
    return set(n[n == 2].index)


def process(skip=0, nrows=None):
    keys = crossover_keys()
    series, dates = [], []
    reader = pd.read_csv(SRC, chunksize=1_000_000, skiprows=1 + skip, nrows=nrows, names=NAMES,
                         header=None, usecols=["rank", "date", "url", "region", "chart"])
    for ch in reader:
        ch["track_id"] = ch["url"].str.rsplit("/", n=1).str[-1]
        dates.append(ch[["region", "chart", "date"]].drop_duplicates())
        idx = pd.MultiIndex.from_frame(ch[["region", "track_id"]])
        keep = ch[idx.isin(keys)]
        series.append(compact(keep[["region", "track_id", "date", "chart", "rank"]]))
    return pd.concat(series), pd.concat(dates).drop_duplicates()


def compact(df):
    df = df.copy()
    for c in ["region", "track_id", "chart"]:
        df[c] = df[c].astype("category")
    df["date"] = pd.to_datetime(df["date"])
    df["rank"] = df["rank"].astype("int16")
    return df


def save(series, dates):
    series = compact(series).sort_values(["region", "track_id", "chart", "date"]).reset_index(drop=True)
    series.to_pickle(OUT_SERIES)
    dates.drop_duplicates().sort_values(["region", "chart", "date"]).to_csv(OUT_DATES, index=False, compression="gzip")
    print(f"series rows: {len(series):,}  tracks x region: {series.groupby(['region','track_id'], observed=True).ngroups:,}")


if "--merge" in args:
    n = int(args[args.index("--merge") + 1])
    s = pd.concat([compact(pd.read_pickle(ROOT / "data" / f"_series_{i}.pkl")) for i in range(n)])
    d = pd.concat(pd.read_pickle(ROOT / "data" / f"_dates_{i}.pkl") for i in range(n))
    save(s, d)
elif "--part" in args:
    i, n = int(args[args.index("--part") + 1]), int(args[args.index("--nparts") + 1])
    size = -(-TOTAL_ROWS // n)
    s, d = process(skip=i * size, nrows=size)
    s.to_pickle(ROOT / "data" / f"_series_{i}.pkl"); d.to_pickle(ROOT / "data" / f"_dates_{i}.pkl")
    print(f"part {i}: {len(s):,} rows")
else:
    save(*process())
