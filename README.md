# MEIC-MusicSeminars

Group project for the Computational Musicology seminar (FEUP, MEIC).

**Group 4:** Inês Soares (up202108852), Gonçalo Abreu (up202108703), Tiago Simões (up202108857).

**Topic:** virality vs. streaming success on Spotify, 2017-2021.

- **RQ1** Does virality (Viral 50) precede and help predict success (Top 200), or the other way round? Does it differ across countries?
- **RQ2** What share of viral tracks reaches the Top 200 in each country?
- **RQ3** Do viral tracks have distinctive characteristics (remixes, collaborations, tempo, duration...)?

## Data

*Spotify Charts* (Kaggle, user `dhruvildave`): all daily Top 200 and Viral 50 charts, 1 Jan 2017 - 31 Dec 2021, 70 regions, 26.2M rows.
Licence: Open Database License (ODbL) for the database; chart contents (c) Spotify. Used here for academic research, with attribution.

| File | In git | Made by | Content |
|---|---|---|---|
| `data/charts.csv` | no (3.5 GB) | download from Kaggle | raw charts |
| `data/track_chart_summary.csv.gz` | yes | `src/prepare_data.py` | one row per region, chart and track |
| `data/tracks.csv` | no (931 MB) | download from Zenodo (see below) | Spotify audio features |
| `data/raw_stats.csv` | yes | `src/prepare_data.py` | chart rows per month |
| `data/chart_dates.csv.gz` | yes | `src/extract_series.py` | days on which each chart was published, per region |
| `data/crossover_series.pkl` | no (260 MB) | `src/extract_series.py` | daily positions of tracks that were in both charts |
| `data/granger/*.csv` | yes | `src/granger.py` | Granger test results per track, 10 markets |

### Audio features (RQ3)

`notebooks/03_audio_features.ipynb` needs the *Almost a million Spotify tracks* dataset (Fostenko, 2024, CC BY 4.0):
download `tracks.csv` from https://zenodo.org/records/11453410 and save it as `data/tracks.csv`.
Note: in this file `duration_ms` is missing for about 99% of the tracks, so duration results are based on a small subset.

## Pipeline

```bash
pip install -r requirements.txt
python src/prepare_data.py data/charts.csv      # ~3-5 min
python src/extract_series.py data/charts.csv    # ~2-3 min
python src/granger.py                           # ~15 min (10 markets)
```

Then open the notebooks:

- `notebooks/01_exploration.ipynb` - dataset statistics, data quality, first results.
- `notebooks/02_causality_and_characteristics.ipynb` - crossover rate per region (RQ2), Granger causality (RQ1), title characteristics (RQ3).
- `notebooks/03_audio_features.ipynb` - Global chart track audio-feature coverage and comparisons (RQ3).

Tables used in the report are saved in `results/`, figures in `figures/`.
