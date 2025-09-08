# dashboards/app.py
import streamlit as st
from datetime import datetime, timedelta, timezone
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np
from statsmodels.formula.api import ols
from pathlib import Path
import sys
import yaml

# Add project root to the Python path to allow `src` imports
BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.append(str(BASE_DIR))

from src.analysis import data_quality_report

# load city config
cfg_path = BASE_DIR / "config" / "config.yaml"
if cfg_path.exists():
    with open(cfg_path) as f:
        raw_cfg = yaml.safe_load(f)
    CITY_META = raw_cfg.get("cities", {})
else:
    CITY_META = {
        "New York": {"station": "GHCND:USW00094728", "region": "NYIS", "lat": 40.7128, "lon": -74.0060},
        "Chicago": {"station": "GHCND:USW00094846", "region": "PJM", "lat": 41.8781, "lon": -87.6298},
        "Houston": {"station": "GHCND:USW00012960", "region": "ERCO", "lat": 29.7604, "lon": -95.3698},
        "Phoenix": {"station": "GHCND:USW00023183", "region": "AZPS", "lat": 33.4484, "lon": -112.0740},
        "Seattle": {"station": "GHCND:USW00024233", "region": "SCL", "lat": 47.6062, "lon": -122.3321},
    }

st.set_page_config(
    page_title="US Weather + Energy Dashboard",
    page_icon=":bar_chart:",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown(
    """
    <style>
    .main {background-color: #f5f7fa;}
    .css-18e3th9 {padding-top: 2rem;}
    </style>
    """,
    unsafe_allow_html=True
)

st.image("https://upload.wikimedia.org/wikipedia/commons/thumb/3/3a/US_energy_logo.png/320px-US_energy_logo.png", width=80)
st.title("US Weather + Energy Analysis Dashboard")
st.caption("Live trends and insights for 5 major US cities")
st.markdown("Combine NOAA weather (TMAX/TMIN) with EIA energy to analyze demand patterns.")

@st.cache_data(ttl=60)
def load_data():
    """Load the latest processed data file from the pipeline."""
    processed_dir = BASE_DIR / "data" / "processed"
    if not processed_dir.exists():
        st.error(f"Processed data directory not found: {processed_dir}")
        return pd.DataFrame()

    csv_files = list(processed_dir.glob("combined_data_*.csv"))
    if not csv_files:
        st.warning("No data files found. Please run the pipeline first: `python -m src.pipeline`")
        return pd.DataFrame()

    latest_file = max(csv_files, key=lambda p: p.stat().st_mtime)
    st.info(f"Loading data from: `{latest_file.name}`")
    df = pd.read_csv(latest_file)
    df["Date"] = pd.to_datetime(df["Date"])
    # Add lat/lon from config
    df["lat"] = df["City"].map(lambda c: CITY_META.get(c, {}).get("lat"))
    df["lon"] = df["City"].map(lambda c: CITY_META.get(c, {}).get("lon"))
    return df

df_full = load_data()

# Sidebar controls
st.sidebar.header("Filters")
if not df_full.empty:
    min_date = df_full["Date"].min().date()
    max_date = df_full["Date"].max().date()
    start_date = st.sidebar.date_input("Start date", min_date, min_value=min_date, max_value=max_date)
    end_date = st.sidebar.date_input("End date", max_date, min_value=min_date, max_value=max_date)
    city_options = df_full["City"].unique().tolist()
    selected_cities = st.sidebar.multiselect("Cities", city_options, default=city_options)
    # Filter data based on selection
    df = df_full[df_full["City"].isin(selected_cities) & (df_full["Date"].dt.date >= start_date) & (df_full["Date"].dt.date <= end_date)]
else:
    df = pd.DataFrame()

st.caption(f"Displaying data for: {start_date.isoformat() if not df.empty else 'N/A'} → {end_date.isoformat() if not df.empty else 'N/A'}  •  Last refresh: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} UTC")
st.markdown("---")

# Data quality
with st.expander("📋 Data Quality Report"):
    q = data_quality_report(df)
    st.json(q)
    st.markdown("**Checks explained**")
    st.write("- `missing_values`: how many nulls per column")
    st.write("- `outliers_temp`: temps >130°F or < -50°F (implausible)")
    st.write("- `outliers_energy`: negative consumption entries (invalid)")
    st.write("- `freshness`: most recent Date in dataset")

if df.empty or df_full.empty:
    st.warning("No data available for the selected filters.")
else:
    # --- Visualization 1: Map ---
    st.subheader("🗺️ Geographic Overview")
    latest = df.groupby("City").apply(lambda g: g.sort_values("Date").iloc[-1]).reset_index(drop=True)

    # Calculate pct_change from yesterday using the full, unfiltered dataframe for robustness
    df_full['YesterdayEnergy'] = df_full.groupby('City')['EnergyConsumption'].shift(1)
    df_full['pct_change'] = ((df_full['EnergyConsumption'] - df_full['YesterdayEnergy']) / df_full['YesterdayEnergy']) * 100

    # Merge the calculated pct_change into the 'latest' dataframe
    latest = pd.merge(latest, df_full[['City', 'Date', 'pct_change']], on=['City', 'Date'], how='left')
    latest['pct_change'] = latest['pct_change'].fillna(0.0)

    color_map = {
        "Normal": "green",
        "High": "red",
        "Low": "blue"
    }

    # Determine usage level for coloring
    latest["UsageLevel"] = pd.cut(latest["EnergyConsumption"],
                                   bins=[-1, 100, 500, 1000, float("inf")],
                                   labels=["Very Low", "Low", "High", "Very High"])

    # Restore: Use scatter_mapbox instead of scatter_map
    map_fig = px.scatter_mapbox(
        latest,
        lat="lat",
        lon="lon",
        color="EnergyConsumption",
        size="EnergyConsumption",
        hover_name="City",
        hover_data={
            "Current Temp (°F)": latest["AvgTemperature"],
            "Today's Usage": latest["EnergyConsumption"]
        },
        zoom=3,
        title="Current Temperature & Energy Usage by City",
        color_continuous_scale="YlOrRd"  # Yellow to Red, with Red as high usage
    )
    map_fig.update_layout(mapbox_style="open-street-map")
    st.plotly_chart(map_fig, use_container_width=True)
    st.markdown(
        "**Legend:** Color corresponds to energy consumption, with red indicating higher usage and yellow indicating lower usage."
    )

    # --- Visualization 2: Time series (dual axis) ---
    st.subheader("📈 Time Series Analysis")
    city_choice = st.selectbox("Choose city", ["All Cities"] + selected_cities)
    if city_choice == "All Cities":
        ts = df.groupby("Date").agg({"AvgTemperature": "mean", "EnergyConsumption": "sum"}).reset_index()
    else:
        ts = df[df["City"] == city_choice].copy()

    if ts.empty:
        st.info("No time series data to show.")
    else:
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=ts["Date"], y=ts["AvgTemperature"], name="Temperature (°F)", mode="lines", line=dict(width=2)))
        fig.add_trace(go.Scatter(x=ts["Date"], y=ts["EnergyConsumption"], name="Energy Consumption", mode="lines", line=dict(width=2, dash="dot"), yaxis="y2"))
        # weekend shading
        start = ts["Date"].min().date()
        end = ts["Date"].max().date()
        cur = start
        shapes = []
        while cur <= end:
            if cur.weekday() >= 5:
                shapes.append(dict(type="rect", xref="x", yref="paper", x0=pd.Timestamp(cur), x1=pd.Timestamp(cur + timedelta(days=1)),
                                   y0=0, y1=1, fillcolor="LightGrey", opacity=0.2, line_width=0))
            cur += timedelta(days=1)
        fig.update_layout(shapes=shapes)
        fig.update_layout(xaxis=dict(title="Date"),
                          yaxis=dict(title="Temperature (°F)"),
                          yaxis2=dict(title="Energy Consumption", overlaying="y", side="right"),
                          legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                          height=480)
        st.plotly_chart(fig, use_container_width=True)

    # --- Visualization 3: Correlation scatter + regression eqn + R^2 ---
    st.subheader("📊 Correlation Analysis")
    corr_df = df.dropna(subset=["AvgTemperature", "EnergyConsumption"])
    if corr_df.empty:
        st.info("Not enough data for correlation.")
    else:
        scatter = px.scatter(corr_df, x="AvgTemperature", y="EnergyConsumption", color="City", hover_data=["Date"], trendline="ols")
        st.plotly_chart(scatter, use_container_width=True)
        try:
            model = ols("EnergyConsumption ~ AvgTemperature", data=corr_df).fit()
            coef = model.params["AvgTemperature"]
            intercept = model.params["Intercept"]
            r2 = model.rsquared
            st.markdown(f"**Regression equation:** Energy = {coef:.3f} × Temp + {intercept:.3f}")
            st.markdown(f"**R-squared:** {r2:.3f}")
            # Pearson correlation
            pearson = corr_df["AvgTemperature"].corr(corr_df["EnergyConsumption"])
            st.markdown(f"**Pearson r:** {pearson:.3f}")
        except Exception as e:
            st.warning("Regression failed: %s", e)

    # --- Visualization 4: Heatmap (temp range × day of week) ---
    st.subheader("🔥 Usage Patterns Heatmap")
    heat_city = st.selectbox("Filter heatmap by city", ["All Cities"] + selected_cities, index=0)
    if heat_city == "All Cities":
        heat_df = df.copy()
    else:
        heat_df = df[df["City"] == heat_city].copy()
    if heat_df.empty:
        st.info("No data for heatmap.")
    else:
        # Restore: Remove observed=False from groupby
        df["TempRange"] = pd.cut(
            df["AvgTemperature"],
            bins=[-100, 50, 60, 70, 80, 90, 200],
            labels=["<50°F", "50-60°F", "60-70°F", "70-80°F", "80-90°F", ">90°F"]
        )
        df["DayOfWeek"] = pd.to_datetime(df["Date"]).dt.day_name()
        heatmap_df = df.groupby(["TempRange", "DayOfWeek"])["EnergyConsumption"].mean().unstack().fillna(0)

        heat_fig = px.imshow(
            heatmap_df.values,
            x=heatmap_df.columns,
            y=heatmap_df.index,
            color_continuous_scale=px.colors.diverging.RdYlBu[::-1],
            text_auto=True,
            aspect="auto",
            labels=dict(x="Day of Week", y="Temperature Range", color="Avg Usage"),
            title="Average Energy Usage by Temp Range & Day"
        )
        st.plotly_chart(heat_fig, use_container_width=True)

st.caption("Notes: Temperature is in °F. If the pipeline fails to fetch from an API, it may use a synthetic fallback dataset (check pipeline.log for details).")
