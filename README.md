# Geospatial & Sensor Signal Pipeline (Quant Research)

ETL pipeline: USGS earthquakes (geospatial events) + Open-Meteo air-quality/weather (hourly sensor time series, 10 global stations) → DuckDB warehouse (bronze/silver/gold + SQL marts) → anomaly signals → hypothesis test → Streamlit map.

## Setup
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python pipeline.py
pytest
streamlit run app.py
```

## Data (all free, no API key, downloaded by `extract.py`)
- USGS Earthquake Catalog: https://earthquake.usgs.gov/fdsnws/event/1/
- Open-Meteo Air Quality: https://open-meteo.com/en/docs/air-quality-api
- Open-Meteo Weather: https://open-meteo.com/en/docs

## Quant methods
- Range validation, dedupe, gap interpolation (data quality)
- Rolling median/MAD robust z-score anomaly detection, EWM, volatility, rolling correlation with wind
- Haversine spatial-temporal join (500 km) in SQL
- Fisher exact + permutation test; honest null-result reporting

## Extension ideas for the interview
Swap in real sensor feeds (OpenAQ, NASA FIRMS, Sentinel), H3 indexing, Kalman filtering, Airflow/Prefect scheduling, walk-forward evaluation of predictive signals.

## Results
![PM2.5](reports/pm25.png)

Full output: [reports/findings.txt](reports/findings.txt). Anomaly days showed no significant association with quakes within 500 km (Fisher p=1.0, permutation p=0.14), a null result. Caveats: autocorrelated station-days, a 60-day window, and multiple tests.
