"""
RoadSafe – data loading layer.

Looks for the Kaggle "US Accidents (2016–2023)" CSV inside ./data/.
Download it from:
    https://www.kaggle.com/datasets/sobhanmoosavi/us-accidents
and place the file (e.g. US_Accidents_March23.csv) in the data/ folder.

If no CSV is found, a realistic synthetic sample is generated so the
dashboard still runs out of the box.
"""

from __future__ import annotations

import glob
import os

import numpy as np
import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

USE_COLS = [
    "Severity",
    "Start_Time",
    "Start_Lat",
    "Start_Lng",
    "State",
    "City",
    "Weather_Condition",
    "Temperature(F)",
    "Visibility(mi)",
    "Sunrise_Sunset",
]

# Cap rows kept in memory so PyCharm / laptops stay responsive.
MAX_ROWS = int(os.environ.get("ROADSAFE_MAX_ROWS", "400000"))


def _find_csv() -> str | None:
    matches = sorted(glob.glob(os.path.join(DATA_DIR, "*.csv")))
    return matches[0] if matches else None


def _read_csv(path: str) -> pd.DataFrame:
    header = pd.read_csv(path, nrows=0)
    cols = [c for c in USE_COLS if c in header.columns]
    chunks, total = [], 0
    for chunk in pd.read_csv(path, usecols=cols, chunksize=200_000, low_memory=False):
        chunks.append(chunk)
        total += len(chunk)
        if total >= MAX_ROWS:
            break
    df = pd.concat(chunks, ignore_index=True)
    if len(df) > MAX_ROWS:
        df = df.sample(MAX_ROWS, random_state=42).reset_index(drop=True)
    return df


def _synthetic(n: int = 60_000) -> pd.DataFrame:
    rng = np.random.default_rng(7)
    states = ["CA", "FL", "TX", "SC", "NY", "NC", "PA", "VA", "MN", "OR", "AZ", "IL", "GA", "WA", "OH"]
    weights = np.array([28, 12, 10, 6, 6, 5, 5, 4, 4, 4, 4, 4, 3, 3, 2], dtype=float)
    weights /= weights.sum()
    weather = ["Clear", "Fair", "Cloudy", "Overcast", "Light Rain", "Rain", "Snow", "Fog", "Haze"]
    wweights = np.array([26, 22, 16, 12, 9, 6, 4, 3, 2], dtype=float)
    wweights /= wweights.sum()

    start = pd.Timestamp("2016-02-08")
    days = rng.integers(0, 2880, n)
    # Bimodal commute-hour peaks.
    hours = np.clip(
        np.where(rng.random(n) < 0.5, rng.normal(8, 2.2, n), rng.normal(17, 2.4, n)), 0, 23
    ).astype(int)
    ts = start + pd.to_timedelta(days, unit="D") + pd.to_timedelta(hours, unit="h")

    st = rng.choice(states, n, p=weights)
    centers = {
        "CA": (36.7, -119.4), "FL": (28.0, -81.7), "TX": (31.5, -98.5), "SC": (33.8, -80.9),
        "NY": (42.9, -75.5), "NC": (35.5, -79.4), "PA": (40.9, -77.8), "VA": (37.5, -78.8),
        "MN": (46.0, -94.3), "OR": (44.0, -120.5), "AZ": (34.2, -111.6), "IL": (40.0, -89.2),
        "GA": (32.7, -83.4), "WA": (47.4, -120.4), "OH": (40.3, -82.8),
    }
    lat = np.array([centers[s][0] for s in st]) + rng.normal(0, 1.1, n)
    lng = np.array([centers[s][1] for s in st]) + rng.normal(0, 1.3, n)

    return pd.DataFrame(
        {
            "Severity": rng.choice([1, 2, 3, 4], n, p=[0.02, 0.68, 0.26, 0.04]),
            "Start_Time": ts,
            "Start_Lat": lat,
            "Start_Lng": lng,
            "State": st,
            "City": rng.choice(["Los Angeles", "Miami", "Houston", "Charlotte", "Austin",
                                "Dallas", "Orlando", "Raleigh", "Phoenix", "Portland"], n),
            "Weather_Condition": rng.choice(weather, n, p=wweights),
            "Temperature(F)": np.round(rng.normal(62, 17, n), 1),
            "Visibility(mi)": np.round(np.clip(rng.normal(9, 2.4, n), 0, 12), 1),
            "Sunrise_Sunset": rng.choice(["Day", "Night"], n, p=[0.68, 0.32]),
        }
    )


def load_data() -> tuple[pd.DataFrame, dict]:
    path = _find_csv()
    if path:
        df = _read_csv(path)
        source = {"mode": "kaggle", "file": os.path.basename(path)}
    else:
        df = _synthetic()
        source = {"mode": "sample", "file": "synthetic demo data"}

    df["Start_Time"] = pd.to_datetime(df["Start_Time"], errors="coerce", format="mixed")
    df = df.dropna(subset=["Start_Time", "Severity"])
    df["Severity"] = df["Severity"].astype(int)
    df["Year"] = df["Start_Time"].dt.year
    df["Month"] = df["Start_Time"].dt.to_period("M").astype(str)
    df["Hour"] = df["Start_Time"].dt.hour
    df["DayOfWeek"] = df["Start_Time"].dt.dayofweek
    for col in ("State", "City", "Weather_Condition", "Sunrise_Sunset"):
        if col not in df.columns:
            df[col] = "Unknown"
        df[col] = df[col].fillna("Unknown").astype(str)
    source["rows"] = int(len(df))
    return df.reset_index(drop=True), source
