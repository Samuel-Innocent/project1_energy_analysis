import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from datetime import datetime
import statsmodels.api as sm
import os

# Set Streamlit layout to wide
st.set_page_config(page_title="US Weather + Energy Dashboard", layout="wide")

# ---------- UI HEADER ----------
st.title("📊 US Weather and Energy Trends Dashboard")
st.caption("Explore how weather patterns relate to energy consumption across U.S. cities.")
st.markdown("---")

# ---------- CONFIG ----------
CITY_META = {
    'New York': {'state': 'New York', 'lat': 40.7128, 'lon': -74.0060, 'region': 'NYIS'},
    'Chicago': {'state': 'Illinois', 'lat': 41.8781, 'lon': -87.6298, 'region': 'PJM'},
    'Houston': {'state': 'Texas', 'lat': 29.7604, 'lon': -95.3698, 'region': 'ERCO'},
    'Phoenix': {'state': 'Arizona', 'lat': 33.4484, 'lon': -112.0740, 'region': 'AZPS'},
    'Seattle': {'state': 'Washington', 'lat': 47.6062, 'lon': -122.3321, 'region': 'SCL'},
}

# ---------- SIDEBAR ----------
with st.sidebar:
    st.header("Filter Data")

    city_options = list(CITY_META.keys())
    selected_cities = st.multiselect("Select cities", city_options, default=city_options)

    start_date = st.date_input("Start date", datetime.today().replace(day=1))
    end_date = st.date_input("End date", datetime.today())

# ---------- SAMPLE DATA ----------
# You can replace this with real data loading
def generate_sample_data():
    dates = pd.date_range(start=start_date, end=end_date, freq='D')
    rows = []
    for city in selected_cities:
        for date in dates:
            temp = np.random.normal(75, 10)
            usage = np.random.normal(40000, 6000)
            rows.append({
                'city': city,
                'state': CITY_META[city]['state'],
                'lat': CITY_META[city]['lat'],
                'lon': CITY_META[city]['lon'],
                'date': date,
                'temp': temp,
                'usage': usage
            })
    return pd.DataFrame(rows)

df = generate_sample_data()

# ---------- VISUALIZATION 1: MAP ----------
st.subheader("🗺️ Geographic Overview")

# Latest data per city
latest_df = df.sort_values("date").groupby("city").tail(1)

fig_map = px.scatter_mapbox(
    latest_df,
    lat="lat",
    lon="lon",
    size="usage",
    color="usage",
    hover_name="city",
    hover_data={"lat": False, "lon": False, "usage": True, "temp": True},
    color_continuous_scale="RdYlGn_r",
    size_max=40,
    zoom=3,
)

fig_map.update_layout(
    mapbox_style="open-street-map",
    margin={"r":0,"t":0,"l":0,"b":0},
    height=500
)

st.plotly_chart(fig_map, use_container_width=True)

# ---------- VISUALIZATION 2: TIME SERIES ----------
st.subheader("📈 Time Series Analysis")

city_filter = st.selectbox("Choose city for time series", ["All Cities"] + selected_cities)

if city_filter != "All Cities":
    plot_df = df[df["city"] == city_filter]
else:
    plot_df = df.groupby("date").agg({'temp': 'mean', 'usage': 'sum'}).reset_index()

fig_line = px.line(plot_df, x="date", y=["temp", "usage"], labels={"value": "Metric", "variable": "Legend"})
fig_line.update_traces(mode="lines+markers")
fig_line.update_layout(height=400, legend_title="")

st.plotly_chart(fig_line, use_container_width=True)

# ---------- VISUALIZATION 3: CORRELATION ----------
st.subheader("📊 Correlation Analysis")

if not df.empty:
    corr_fig = px.scatter(
        df,
        x="temp",
        y="usage",
        color="city",
        trendline="ols",
        hover_data=["date"]
    )
    st.plotly_chart(corr_fig, use_container_width=True)

    # Regression stats
    results = sm.OLS(df["usage"], sm.add_constant(df["temp"])).fit()
    r_squared = results.rsquared
    coef = results.params["temp"]
    st.markdown(f"**Regression Equation:** usage = {coef:.2f} × temp + {results.params['const']:.2f}")
    st.markdown(f"**R-squared:** {r_squared:.3f}")

# ---------- VISUALIZATION 4: HEATMAP ----------
st.subheader("🔥 Usage Pattern Heatmap")

df["temp_range"] = pd.cut(df["temp"], bins=[-999, 50, 60, 70, 80, 90, 999],
                          labels=["<50°F", "50-60°F", "60-70°F", "70-80°F", "80-90°F", ">90°F"])
df["day"] = df["date"].dt.day_name()

heatmap_df = df.groupby(["day", "temp_range"]).agg({"usage": "mean"}).reset_index()
heatmap_pivot = heatmap_df.pivot(index="temp_range", columns="day", values="usage")

fig_heat = px.imshow(
    heatmap_pivot,
    labels=dict(x="Day of Week", y="Temperature Range", color="Avg Usage"),
    color_continuous_scale="RdBu_r",
    text_auto=True,
    aspect="auto"
)

st.plotly_chart(fig_heat, use_container_width=True)

# ---------- FOOTER ----------
st.caption(f"Data last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
