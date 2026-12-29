"""Dashboard: streamlit run app.py"""
import duckdb, pydeck as pdk, streamlit as st

st.set_page_config(layout="wide")
st.title("Geospatial Sensor & Seismic Signals")
con = duckdb.connect("data/warehouse.duckdb", read_only=True)
quakes = con.execute("SELECT lat, lon, magnitude FROM silver_quakes").df()
anom = con.execute("SELECT station, lat, lon, sum(anomaly_hours) AS anomaly_hours FROM mart_station_daily GROUP BY ALL").df()
st.pydeck_chart(pdk.Deck(layers=[
    pdk.Layer("ScatterplotLayer", quakes, get_position="[lon, lat]", get_radius="magnitude*magnitude*8000",
              get_fill_color=[255, 80, 0, 90]),
    pdk.Layer("ScatterplotLayer", anom, get_position="[lon, lat]", get_radius="anomaly_hours*3000+60000",
              get_fill_color=[0, 120, 255, 160], pickable=True)],
    initial_view_state=pdk.ViewState(latitude=20, longitude=20, zoom=1), tooltip={"text": "{station}: {anomaly_hours}"}))
s = st.selectbox("Station", anom["station"])
st.line_chart(con.execute("SELECT day, pm25_mean, pm25_max FROM mart_station_daily WHERE station=? ORDER BY day", [s]).df(), x="day")
