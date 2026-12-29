import sys, numpy as np, pandas as pd
sys.path.insert(0, "src")
from transform import build_features


def test_anomaly_detected():
    ts = pd.date_range("2024-01-01", periods=400, freq="h")
    pm = np.random.default_rng(1).normal(20, 2, 400); pm[-1] = 200
    df = pd.DataFrame({"station": "A", "ts": ts, "pm2_5": pm, "wind_speed_10m": 3.0})
    out = build_features(df)
    assert out["is_anomaly"].iloc[-1]
    assert out["is_anomaly"].iloc[200:399].mean() < 0.02  # low false-positive rate
