from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DB = ROOT / "data" / "warehouse.duckdb"
RAW.mkdir(parents=True, exist_ok=True)

# "Sensor stations" = grid points; Open-Meteo returns model/sensor-assimilated hourly series
STATIONS = {
    "Delhi": (28.61, 77.21), "Dubai": (25.20, 55.27), "Beijing": (39.90, 116.40),
    "Los Angeles": (34.05, -118.24), "London": (51.51, -0.13), "Jakarta": (-6.21, 106.85),
    "Mexico City": (19.43, -99.13), "Tokyo": (35.68, 139.69), "Santiago": (-33.45, -70.67),
    "Istanbul": (41.01, 28.98),
}
PAST_DAYS = 60
QUAKE_MIN_MAG = 2.5
GRID_DEG = 2.0  # spatial cell size for geo-binning
