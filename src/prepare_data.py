"""Reduz o charts.csv (Spotify Charts, Kaggle, ~3.5 GB) a uma tabela pequena.

Entrada : data/charts.csv  (26M linhas: title, rank, date, artist, url, region, chart, trend, streams)
Saida   : data/track_chart_summary.csv.gz
          uma linha por (region, chart, track_id) com a primeira e ultima data no chart,
          numero de dias no chart, melhor posicao e total de streams (so top200).

Uso: python src/prepare_data.py [caminho/para/charts.csv]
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
    # limpeza: o id da faixa e a ultima parte do url; nomes em falta ficam "Unknown"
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
# o mesmo (region, chart, track) pode aparecer em varios chunks: volta a agregar
df = df.groupby(KEYS).agg(
    title=("title", "first"), artist=("artist", "first"),
    first_date=("first_date", "min"), last_date=("last_date", "max"),
    days=("days", "sum"), best_rank=("best_rank", "min"), streams=("streams", "sum"),
).reset_index()
df.to_csv(OUT, index=False, compression="gzip")

pm = pd.concat(per_month).groupby(level=[0, 1]).sum().unstack(fill_value=0)
pm.index.name = "month"
pm.to_csv(STATS)

print(f"linhas lidas: {n_rows:,}")
print("valores em falta por coluna:\n", na.to_string())
print(f"linhas na tabela resumo: {len(df):,} -> {OUT}")
