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
tot = con.execute("SELECT station, sum(quakes_500km) AS n, max(max_mag_500km) AS mx FROM mart_signal GROUP BY station").df()
def grp(n):
    return "1 - High seismic activity" if n >= 100 else "2 - Moderate" if n >= 20 else "3 - Low" if n >= 1 else "4 - None nearby"
tot["group"] = tot["n"].apply(grp)o
tot = tot.sort_values(["group", "n"], ascending=[True, False])
label = {r.station: f"{r.group[4:]} | {r.station} ({int(r.n)} quakes)" for r in tot.itertuples()}
s = st.selectbox("Station (grouped by seismic activity within 500 km, last 60 days)", list(tot["station"]),
                 format_func=lambda x: label[x], key="station_select")
_t = tot[tot.station == s].iloc[0]
_d = con.execute("SELECT * FROM mart_signal WHERE station=?", [s]).df()
_q, _nq = _d[_d.quakes_500km > 0], _d[_d.quakes_500km == 0]
st.subheader(f"Summary: {s}")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Seismic group", _t.group[4:])
c2.metric("Quakes within 500 km", int(_t.n), help=f"Strongest: M{_t.mx:.1f}")
c3.metric("Mean PM2.5 (ug/m3)", f"{_d.pm25_mean.mean():.1f}", help="WHO 24h guideline is 15")
c4.metric("PM2.5 anomaly hours", int(_d.anomaly_hours.sum()))
_txt = (f"**{s}** is in the **{_t.group[4:].lower()}** group: {int(_t.n)} quakes (M2.5+) within 500 km over "
        f"{len(_d)} days" + (f", the strongest M{_t.mx:.1f}, on {len(_q)} different days. " if _t.n else ", so the orange bars stay empty. ")
        + f"Daily mean PM2.5 averaged {_d.pm25_mean.mean():.1f} ug/m3 ({_d.pm25_mean.mean()/15:.1f}x the WHO 24h guideline), "
        f"peaking at {_d.pm25_max.max():.0f}. ")
if len(_q) and len(_nq):
    _txt += (f"Mean PM2.5 was {_q.pm25_mean.mean():.1f} on quake days vs {_nq.pm25_mean.mean():.1f} on quiet days. "
             "This is an observed difference only. Across all stations our tests found no significant link between quakes and PM2.5; "
             "air quality is mainly driven by other factors such as traffic, industry, heating, wildfires/dust, wind, humidity and terrain.")
elif not len(_q):
    _txt += "With no quake days there is nothing to compare, so this station mainly shows pollution patterns."
st.info(_txt)
sig = con.execute("SELECT day, pm25_mean, pm25_max, anomaly_hours, quakes_500km, max_mag_500km FROM mart_signal WHERE station=? ORDER BY day", [s]).df()
import altair as alt
st.subheader(f"{s}: seismic activity (bars) overlaid on PM2.5 (line)")
base = alt.Chart(sig).encode(x=alt.X("day:T", title=None))
bars = base.mark_bar(color="#ff6a00", opacity=0.6).encode(
    y=alt.Y("quakes_500km:Q", title="Quakes within 500 km / day", axis=alt.Axis(titleColor="#ff6a00")),
    tooltip=["day:T", "quakes_500km", "max_mag_500km"])
line = base.mark_line(color="#1f77ff").encode(
    y=alt.Y("pm25_mean:Q", title="Mean PM2.5 (ug/m3)", axis=alt.Axis(titleColor="#1f77ff")),
    tooltip=["day:T", "pm25_mean", "pm25_max", "anomaly_hours"])
anoms = base.mark_point(color="red", size=80, filled=True).encode(
    y="pm25_mean:Q", tooltip=["day:T", "anomaly_hours"]).transform_filter("datum.anomaly_hours > 0")
st.altair_chart(alt.layer(bars, line + anoms).resolve_scale(y="independent"), width="stretch")
st.caption("Orange bars = quakes within 500 km. Blue line = PM2.5. Red dots = days with PM2.5 anomaly hours.")
st.subheader("Max magnitude within 500 km")
st.line_chart(sig, x="day", y="max_mag_500km", x_label="")
st.dataframe(sig[(sig.quakes_500km > 0) | (sig.anomaly_hours > 0)], width="stretch")
