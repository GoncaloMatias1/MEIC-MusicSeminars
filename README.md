# MEIC-MusicSeminars

Group project for the Computational Musicology seminar (FEUP, MEIC).

**Research question:** do songs that go viral reach the top of the streaming charts?

## Data

*Spotify Charts* (Kaggle, user `dhruvildave`): all daily Top 200 and Viral 50 charts, 2017-2021, 70 regions, 26.2M rows.

- `data/track_chart_summary.csv.gz` - one row per (region, chart, track), built from the raw file. In the repo; enough to run the notebooks.
- `data/raw_stats.csv` - chart rows per month.
- `data/charts.csv` - raw file (3.5 GB), **not in the repo**. Only needed to rebuild the summary: download it from Kaggle ("Spotify Charts" by dhruvildave), put it in `data/` and run `python src/prepare_data.py`.

## Structure

- `src/prepare_data.py` - cleaning and reduction of the raw file.
- `notebooks/01_exploration.ipynb` - dataset statistics and first results.
- `figures/` - plots exported by the notebook (for the slides).

## Requirements

`pip install pandas numpy matplotlib jupyter`
