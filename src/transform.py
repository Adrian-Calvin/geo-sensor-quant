"""TRANSFORM: clean, validate, geo-bin, and engineer quant features (silver/gold layers)."""
import numpy as np
import pandas as pd
from config import GRID_DEG


def clean_quakes(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns={"time": "event_time", "latitude": "lat", "longitude": "lon", "mag": "magnitude"})
    df["event_time"] = pd.to_datetime(df["event_time"], utc=True).dt.tz_localize(None)
    df = df.dropna(subset=["event_time", "lat", "lon", "magnitude"]).drop_duplicates("id")
    df = df[df["lat"].between(-90, 90) & df["lon"].between(-180, 180)]
    df = df[df["magnitude"].between(-1, 10)]
    df["cell_lat"] = (np.floor(df["lat"] / GRID_DEG) * GRID_DEG)
    df["cell_lon"] = (np.floor(df["lon"] / GRID_DEG) * GRID_DEG)
    return df[["id", "event_time", "lat", "lon", "depth", "magnitude", "place", "cell_lat", "cell_lon"]]


def clean_sensors(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["ts"] = pd.to_datetime(df["time"])
    df = df.drop(columns="time").drop_duplicates(["station", "ts"]).sort_values(["station", "ts"])
    now = pd.Timestamp.utcnow().tz_localize(None)
    df = df[df["ts"] <= now]  # drop forecast rows
    num = ["pm2_5", "pm10", "nitrogen_dioxide", "ozone", "temperature_2m",
           "relative_humidity_2m", "wind_speed_10m", "surface_pressure"]
    # physical-range validation -> NaN, then short-gap interpolation per station
    df.loc[~df["pm2_5"].between(0, 2000), "pm2_5"] = np.nan
    df.loc[~df["relative_humidity_2m"].between(0, 100), "relative_humidity_2m"] = np.nan
    df[num] = df.groupby("station")[num].transform(lambda s: s.interpolate(limit=3))
    return df


def build_features(df: pd.DataFrame, window: int = 24 * 7) -> pd.DataFrame:
    """Rolling robust z-score anomaly signal + momentum features per station."""
    def per_station(g):
        g = g.sort_values("ts").copy()
        p = g["pm2_5"]
        med = p.rolling(window, min_periods=48).median()
        mad = (p - med).abs().rolling(window, min_periods=48).median() * 1.4826
        g["pm25_robust_z"] = (p - med) / mad.replace(0, np.nan)
        g["pm25_ret_24h"] = p.pct_change(24).replace([np.inf, -np.inf], np.nan)
        g["pm25_ewm_6h"] = p.ewm(span=6).mean()
        g["pm25_vol_24h"] = p.rolling(24).std()
        g["wind_pm_corr_72h"] = g["wind_speed_10m"].rolling(72).corr(p)
        g["is_anomaly"] = g["pm25_robust_z"].abs() > 3.5
        return g
    return pd.concat([per_station(g) for _, g in df.groupby("station")], ignore_index=True)


def quality_report(df: pd.DataFrame, name: str) -> dict:
    return {"table": name, "rows": len(df), "null_pct": round(float(df.isna().mean().mean()) * 100, 2),
            "dupes": int(df.duplicated().sum())}
