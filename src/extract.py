"""EXTRACT: pull raw data from public APIs and land it untouched as Parquet (bronze layer)."""
import datetime as dt
import pandas as pd
import requests
from config import RAW, STATIONS, PAST_DAYS, QUAKE_MIN_MAG


def extract_quakes() -> pd.DataFrame:
    end = dt.date.today()
    start = end - dt.timedelta(days=PAST_DAYS)
    r = requests.get(
        "https://earthquake.usgs.gov/fdsnws/event/1/query",
        params={"format": "csv", "starttime": start, "endtime": end,
                "minmagnitude": QUAKE_MIN_MAG, "orderby": "time"},
        timeout=60,
    )
    r.raise_for_status()
    path = RAW / "quakes.csv"
    path.write_text(r.text, encoding="utf-8")
    df = pd.read_csv(path)
    df.to_parquet(RAW / "quakes.parquet", index=False)
    return df


def extract_sensors() -> pd.DataFrame:
    frames = []
    for name, (lat, lon) in STATIONS.items():
        aq = requests.get(
            "https://air-quality-api.open-meteo.com/v1/air-quality",
            params={"latitude": lat, "longitude": lon, "past_days": PAST_DAYS,
                    "hourly": "pm2_5,pm10,nitrogen_dioxide,ozone", "timezone": "UTC"},
            timeout=60)
        aq.raise_for_status()
        a = pd.DataFrame(aq.json()["hourly"])
        wx = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={"latitude": lat, "longitude": lon, "past_days": min(PAST_DAYS, 92),
                    "forecast_days": 1, "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m,surface_pressure",
                    "timezone": "UTC"},
            timeout=60)
        wx.raise_for_status()
        w = pd.DataFrame(wx.json()["hourly"])
        df = a.merge(w, on="time", how="outer")
        df["station"], df["lat"], df["lon"] = name, lat, lon
        frames.append(df)
    out = pd.concat(frames, ignore_index=True)
    out.to_parquet(RAW / "sensors.parquet", index=False)
    return out
