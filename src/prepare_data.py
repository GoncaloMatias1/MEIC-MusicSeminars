"""Reduce charts.csv (Spotify Charts, Kaggle, ~3.5 GB) to a small summary table.

Input : data/charts.csv  (26M rows: title, rank, date, artist, url, region, chart, trend, streams)
Output: data/track_chart_summary.csv.gz
          one row per (region, chart, track_id) with the first and last date on the chart,
          number of days on the chart, best position and total streams (Top 200 only).
        data/raw_stats.csv  chart rows per month

Usage: python src/prepare_data.py [path/to/charts.csv]
"""
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "charts.csv"
OUT = ROOT / "data" / "track_chart_summary.csv.gz"
STATS = ROOT / "data" / "raw_stats.csv"

KEYS = ["region", "chart", "track_id"]
parts, n_rows, na = [], 0, None
per_month = []

for chunk in pd.read_csv(SRC, chunksize=1_000_000, dtype={"streams": "float64"}):
    n_rows += len(chunk)
    na = chunk.isna().sum() if na is None else na + chunk.isna().sum()
    chunk["track_id"] = chunk["url"].str.rsplit("/", n=1).str[-1]
    chunk["title"] = chunk["title"].fillna("Unknown")
    chunk["artist"] = chunk["artist"].fillna("Unknown")
    per_month.append(chunk.groupby([chunk["date"].str[:7], "chart"]).size())
    g = chunk.groupby(KEYS).agg(
        title=("title", "first"), artist=("artist", "first"),
        first_date=("date", "min"), last_date=("date", "max"),
        days=("date", "nunique"), best_rank=("rank", "min"), streams=("streams", "sum"),
    )
    parts.append(g.reset_index())

df = pd.concat(parts)
# the same (region, chart, track) can appear in several chunks: aggregate again
df = df.groupby(KEYS).agg(
    title=("title", "first"), artist=("artist", "first"),
    first_date=("first_date", "min"), last_date=("last_date", "max"),
    days=("days", "sum"), best_rank=("best_rank", "min"), streams=("streams", "sum"),
).reset_index()
df.to_csv(OUT, index=False, compression="gzip")

pm = pd.concat(per_month).groupby(level=[0, 1]).sum().unstack(fill_value=0)
pm.index.name = "month"
pm.to_csv(STATS)

print(f"rows read: {n_rows:,}")
print("missing values per column:\n", na.to_string())
print(f"rows in summary table: {len(df):,} -> {OUT}")
