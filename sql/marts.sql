-- Daily station signal mart
CREATE OR REPLACE TABLE mart_station_daily AS
SELECT station, lat, lon, date_trunc('day', ts) AS day,
       avg(pm2_5) AS pm25_mean, max(pm2_5) AS pm25_max,
       avg(pm25_robust_z) AS z_mean,
       sum(CASE WHEN is_anomaly THEN 1 ELSE 0 END) AS anomaly_hours
FROM gold_sensor_features
GROUP BY ALL;

-- Seismic activity per 2-degree grid cell per day
CREATE OR REPLACE TABLE mart_quake_cells AS
SELECT cell_lat, cell_lon, date_trunc('day', event_time) AS day,
       count(*) AS n_events, max(magnitude) AS max_mag,
       sum(power(10, 1.5 * magnitude)) AS energy_proxy
FROM silver_quakes
GROUP BY ALL;

-- Spatial-temporal join: sensors vs. quakes within ~500 km (haversine) the same day
CREATE OR REPLACE TABLE mart_sensor_quake_proximity AS
WITH st AS (SELECT DISTINCT station, lat, lon FROM gold_sensor_features),
pairs AS (
  SELECT st.station, date_trunc('day', q.event_time) AS day, q.magnitude,
         2 * 6371 * asin(sqrt(
           power(sin(radians(q.lat - st.lat) / 2), 2) +
           cos(radians(st.lat)) * cos(radians(q.lat)) * power(sin(radians(q.lon - st.lon) / 2), 2)
         )) AS dist_km
  FROM st CROSS JOIN silver_quakes q)
SELECT station, day, count(*) AS quakes_500km, max(magnitude) AS max_mag_500km
FROM pairs WHERE dist_km <= 500 GROUP BY ALL;

-- Signal table: do anomalous days coincide with nearby seismic activity? (hypothesis test input)
CREATE OR REPLACE TABLE mart_signal AS
SELECT d.*, coalesce(p.quakes_500km, 0) AS quakes_500km, coalesce(p.max_mag_500km, 0) AS max_mag_500km
FROM mart_station_daily d LEFT JOIN mart_sensor_quake_proximity p USING (station, day);
