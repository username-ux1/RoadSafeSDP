# RoadSafe — US Accidents Severity Dashboard

Interactive dashboard (Python + Flask backend, HTML/CSS/JS frontend) for the Kaggle
**US Accidents (2016–2023)** dataset.

## Run in PyCharm

1. Open this folder in PyCharm (`File → Open`).
2. Create an interpreter (`Python 3.10+`) and install deps:
   ```
   pip install -r requirements.txt
   ```
3. (Optional but recommended) Download the dataset from
   https://www.kaggle.com/datasets/sobhanmoosavi/us-accidents
   and drop `US_Accidents_March23.csv` into the `data/` folder.
   *Without it the app auto-generates a realistic demo sample so it still runs.*
4. Right-click `app.py` → **Run**, then open http://127.0.0.1:5000

## Features

- KPI cards: incidents, average severity, severe share, peak hour, top state
- Severity donut, monthly trend, hourly + weekday patterns
- Top states / cities / weather conditions
- Day × hour risk heatmap
- Interactive Leaflet map of incident locations, coloured by severity
- Filters: state, severity, year, day/night — all charts update live
- Dark/light theme toggle

## Config

`ROADSAFE_MAX_ROWS` env var caps rows loaded in memory (default 400,000) so the
7M-row CSV stays fast on a laptop.

## Structure

```
app.py             Flask routes + aggregation API
data_loader.py     CSV loading / synthetic fallback
templates/index.html
static/style.css
static/app.js
data/              put the Kaggle CSV here
```
