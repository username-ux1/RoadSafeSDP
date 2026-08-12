"""
RoadSafe – US traffic accident severity dashboard.

Run:
    pip install -r requirements.txt
    python app.py
Then open http://127.0.0.1:5000
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from flask import Flask, jsonify, render_template, request

from data_loader import load_data

app = Flask(__name__)

DF, SOURCE = load_data()
DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def filtered() -> pd.DataFrame:
    df = DF
    state = request.args.get("state", "ALL")
    severity = request.args.get("severity", "ALL")
    year = request.args.get("year", "ALL")
    daynight = request.args.get("daynight", "ALL")

    if state != "ALL":
        df = df[df["State"] == state]
    if severity != "ALL":
        df = df[df["Severity"] == int(severity)]
    if year != "ALL":
        df = df[df["Year"] == int(year)]
    if daynight != "ALL":
        df = df[df["Sunrise_Sunset"] == daynight]
    return df


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/meta")
def meta():
    return jsonify(
        {
            "source": SOURCE,
            "states": sorted(DF["State"].unique().tolist()),
            "years": sorted(int(y) for y in DF["Year"].unique()),
            "severities": sorted(int(s) for s in DF["Severity"].unique()),
        }
    )


@app.route("/api/dashboard")
def dashboard():
    df = filtered()
    if df.empty:
        return jsonify({"empty": True})

    sev_counts = df["Severity"].value_counts().sort_index()
    severe = int(df[df["Severity"] >= 3].shape[0])
    monthly = df.groupby("Month").size().sort_index()
    hourly = df.groupby("Hour").size().reindex(range(24), fill_value=0)
    dow = df.groupby("DayOfWeek").size().reindex(range(7), fill_value=0)
    states = df["State"].value_counts().head(12)
    weather = df["Weather_Condition"].value_counts().head(8)
    cities = df["City"].value_counts().head(10)

    heat = (
        df.groupby(["DayOfWeek", "Hour"]).size().reset_index(name="n")
        .assign(day=lambda d: d["DayOfWeek"].map(lambda i: DAY_NAMES[int(i)]))
    )

    sample = df.sample(min(4000, len(df)), random_state=1)
    points = [
        [round(float(r.Start_Lat), 4), round(float(r.Start_Lng), 4), int(r.Severity)]
        for r in sample.itertuples()
        if pd.notna(r.Start_Lat) and pd.notna(r.Start_Lng)
    ]

    table = (
        df.groupby("State")
        .agg(incidents=("Severity", "size"), avg_severity=("Severity", "mean"),
             severe=("Severity", lambda s: int((s >= 3).sum())))
        .sort_values("incidents", ascending=False)
        .head(10)
        .reset_index()
    )
    table["avg_severity"] = table["avg_severity"].round(2)
    table["severe_pct"] = (table["severe"] / table["incidents"] * 100).round(1)

    return jsonify(
        {
            "empty": False,
            "kpis": {
                "total": int(len(df)),
                "avg_severity": round(float(df["Severity"].mean()), 2),
                "severe": severe,
                "severe_pct": round(severe / len(df) * 100, 1),
                "peak_hour": int(hourly.idxmax()),
                "top_state": str(states.index[0]),
                "states_covered": int(df["State"].nunique()),
            },
            "severity": {"labels": [f"Severity {i}" for i in sev_counts.index],
                         "values": [int(v) for v in sev_counts.values]},
            "monthly": {"labels": monthly.index.tolist(), "values": [int(v) for v in monthly.values]},
            "hourly": {"labels": [f"{h:02d}:00" for h in hourly.index],
                       "values": [int(v) for v in hourly.values]},
            "dow": {"labels": DAY_NAMES, "values": [int(v) for v in dow.values]},
            "states": {"labels": states.index.tolist(), "values": [int(v) for v in states.values]},
            "weather": {"labels": weather.index.tolist(), "values": [int(v) for v in weather.values]},
            "cities": {"labels": cities.index.tolist(), "values": [int(v) for v in cities.values]},
            "heatmap": [{"x": int(r.Hour), "y": r.day, "v": int(r.n)} for r in heat.itertuples()],
            "points": points,
            "table": table.to_dict(orient="records"),
        }
    )


if __name__ == "__main__":
    print(f"RoadSafe -> {SOURCE['mode']} data ({SOURCE['rows']:,} rows) from {SOURCE['file']}")
    app.run(debug=True, port=5000)
