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

# --- CONFIGURATION & SETUP ---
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
    page_title="US Energy Insights",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- ADAPTIVE CSS ---
# This CSS uses variables that change automatically with Light/Dark mode
st.markdown("""
    <style>
        .block-container {padding-top: 1.5rem; padding-bottom: 3rem;}
        
        /* KPI Cards: Use a semi-transparent background that works on both dark/light */
        [data-testid="stMetric"] {
            background-color: rgba(128, 128, 128, 0.1); 
            border: 1px solid rgba(128, 128, 128, 0.2);
            border-radius: 8px;
            padding: 15px;
        }
        
        /* Headers */
        h1 {font-size: 2.2rem;}
        h2 {font-size: 1.6rem; margin-top: 2.5rem; padding-bottom: 10px; border-bottom: 1px solid rgba(128, 128, 128, 0.2);}
        .stCaption {font-size: 0.9rem;}
    </style>
""", unsafe_allow_html=True)

# --- DATA LOADING ---
@st.cache_data(ttl=60)
def load_data():
    """Load the latest processed data file from the pipeline."""
    processed_dir = BASE_DIR / "data" / "processed"
    if not processed_dir.exists():
        st.error(f"Processed data directory not found: {processed_dir}")
        return pd.DataFrame(), ""

    csv_files = list(processed_dir.glob("combined_data_*.csv"))
    if not csv_files:
        st.warning("No data files found. Please run the pipeline first: `python -m src.pipeline`")
        return pd.DataFrame(), ""

    latest_file = max(csv_files, key=lambda p: p.stat().st_mtime)
    df = pd.read_csv(latest_file)
    df["Date"] = pd.to_datetime(df["Date"])
    
    # Convert Celsius (from API) to Fahrenheit
    df["AvgTemperature"] = (df["AvgTemperature"] * 9/5) + 32
    
    # Add lat/lon from config
    df["lat"] = df["City"].map(lambda c: CITY_META.get(c, {}).get("lat"))
    df["lon"] = df["City"].map(lambda c: CITY_META.get(c, {}).get("lon"))
    return df, latest_file.name

df_full, filename = load_data()

# --- SIDEBAR & FILTERS ---
st.sidebar.title("⚡ Control Panel")
st.sidebar.markdown("Filter data by date and location.")

if not df_full.empty:
    min_date = df_full["Date"].min().date()
    max_date = df_full["Date"].max().date()
    
    start_date = st.sidebar.date_input("Start date", min_date, min_value=min_date, max_value=max_date)
    end_date = st.sidebar.date_input("End date", max_date, min_value=min_date, max_value=max_date)
    
    city_options = sorted(df_full["City"].unique().tolist())
    selected_cities = st.sidebar.multiselect("Select Cities", city_options, default=city_options)
    
    # Apply Filters
    df = df_full[
        (df_full["City"].isin(selected_cities)) & 
        (df_full["Date"].dt.date >= start_date) & 
        (df_full["Date"].dt.date <= end_date)
    ]
else:
    df = pd.DataFrame()
    start_date, end_date = None, None
    selected_cities = []

st.sidebar.markdown("---")
st.sidebar.caption(f"Source File: `{filename}`")
st.sidebar.caption(f"Last Update: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")

# --- MAIN DASHBOARD ---
st.title("US Weather & Energy Analysis ⚡")
st.markdown("Analyze the correlation between temperature fluctuations and energy demand across major US regions.")

if df.empty:
    st.warning("No data available for the selected filters. Please adjust your selection.")
else:
    # 1. KEY METRICS ROW
    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    
    avg_temp = df["AvgTemperature"].mean()
    total_energy = df["EnergyConsumption"].sum() / 1e6  # Convert to GWh or Millions
    
    kpi1.metric("Avg Temperature", f"{avg_temp:.1f}°F")
    kpi2.metric("Total Energy Load", f"{total_energy:.1f}M MWh")
    kpi3.metric("Cities Tracked", len(selected_cities))
    kpi4.metric("Days of Data", (end_date - start_date).days + 1)

    # 2. GEOGRAPHIC OVERVIEW
    st.header("1. Geographic Overview")
    col_map, col_details = st.columns([3, 1])
    
    with col_map:
        latest = df.groupby("City").apply(lambda g: g.sort_values("Date").iloc[-1]).reset_index(drop=True)
        
        # Calculate % change
        df_full['YesterdayEnergy'] = df_full.groupby('City')['EnergyConsumption'].shift(1)
        df_full['pct_change'] = ((df_full['EnergyConsumption'] - df_full['YesterdayEnergy']) / df_full['YesterdayEnergy']) * 100
        latest = pd.merge(latest, df_full[['City', 'Date', 'pct_change']], on=['City', 'Date'], how='left').fillna(0)

        # Map Plot
        map_fig = px.scatter_mapbox(
            latest,
            lat="lat",
            lon="lon",
            color="EnergyConsumption",
            size="EnergyConsumption",
            hover_name="City",
            hover_data={
                "lat": False, "lon": False,
                "AvgTemperature": ":.1f",
                "EnergyConsumption": ":,.0f",
                "pct_change": ":.1f%"
            },
            zoom=2.5,
            center={"lat": 39.8283, "lon": -98.5795}, 
            color_continuous_scale="RdYlGn_r",
            size_max=40,
            height=600
        )
        map_fig.update_traces(marker=dict(sizemin=10))
        map_fig.update_layout(mapbox_style="carto-positron", margin={"r":0,"t":0,"l":0,"b":0})
        st.plotly_chart(map_fig, use_container_width=True)

    with col_details:
        st.markdown("### Live City Stats")
        st.markdown("Most recent reading per city:")
        stats_df = latest[["City", "AvgTemperature", "pct_change"]].copy()
        stats_df.columns = ["City", "Temp (°F)", "Vs Yesterday"]
        st.dataframe(
            stats_df.style.format({"Temp (°F)": "{:.1f}", "Vs Yesterday": "{:+.1f}%"})
            .background_gradient(subset=["Vs Yesterday"], cmap="RdYlGn_r"),
            hide_index=True,
            use_container_width=True,
            height=400
        )

    # 3. TIME SERIES
    st.header("2. Demand & Temperature Trends")
    ts_city = st.selectbox("Select City for Detailed Trend", ["All Cities"] + selected_cities)
    
    if ts_city == "All Cities":
        ts = df.groupby("Date").agg({"AvgTemperature": "mean", "EnergyConsumption": "sum"}).reset_index()
        title_text = "Aggregated View (All Selected Cities)"
    else:
        ts = df[df["City"] == ts_city].copy()
        title_text = f"{ts_city} Trends"

    fig_ts = go.Figure()
    
    # Temperature Line
    fig_ts.add_trace(go.Scatter(
        x=ts["Date"], y=ts["AvgTemperature"],
        name="Temperature (°F)", mode="lines",
        line=dict(color="#3b82f6", width=3)
    ))
    
    # Energy Line
    fig_ts.add_trace(go.Scatter(
        x=ts["Date"], y=ts["EnergyConsumption"],
        name="Energy Load", mode="lines",
        line=dict(color="#ef4444", width=3, dash="dot"),
        yaxis="y2"
    ))

    # Weekend Shading
    start, end = ts["Date"].min().date(), ts["Date"].max().date()
    cur = start
    shapes = []
    while cur <= end:
        if cur.weekday() >= 5:
            shapes.append(dict(
                type="rect", xref="x", yref="paper",
                x0=pd.Timestamp(cur), x1=pd.Timestamp(cur + timedelta(days=1)),
                y0=0, y1=1, fillcolor="gray", opacity=0.1, line_width=0
            ))
        cur += timedelta(days=1)

    fig_ts.update_layout(
        title=title_text,
        shapes=shapes,
        xaxis=dict(title="Date"),
        yaxis=dict(title="Temperature (°F)", showgrid=False),
        yaxis2=dict(title="Energy Consumption", overlaying="y", side="right", showgrid=True),
        legend=dict(orientation="h", y=1.1),
        hovermode="x unified",
        height=600
    )
    st.plotly_chart(fig_ts, use_container_width=True)

    # 4. CORRELATION ANALYSIS
    st.header("3. Correlation Analysis")
    corr_df = df.dropna(subset=["AvgTemperature", "EnergyConsumption"])
    
    if not corr_df.empty:
        scatter = px.scatter(
            corr_df, x="AvgTemperature", y="EnergyConsumption",
            color="City", opacity=0.7,
            trendline="ols",
            title="Temperature vs. Energy Demand",
            labels={"AvgTemperature": "Avg Temp (°F)", "EnergyConsumption": "Energy Load"},
            height=600
        )
        st.plotly_chart(scatter, use_container_width=True)
        
        try:
            model = ols("EnergyConsumption ~ AvgTemperature", data=corr_df).fit()
            st.info(f"R-Squared: **{model.rsquared:.3f}** (Indicator of correlation strength)")
        except:
            pass
    else:
        st.info("Insufficient data for correlation analysis.")

    # 5. USAGE HEATMAP
    st.header("4. Usage Heatmap")
    heat_city = st.selectbox("Filter Heatmap", ["All Cities"] + selected_cities)
    
    if heat_city == "All Cities":
        heat_df = df.copy()
    else:
        heat_df = df[df["City"] == heat_city].copy()

    if not heat_df.empty:
        heat_df["TempRange"] = pd.cut(
            heat_df["AvgTemperature"],
            bins=[-100, 50, 60, 70, 80, 90, 200],
            labels=["<50°F", "50-60°F", "60-70°F", "70-80°F", "80-90°F", ">90°F"]
        )
        heat_df["DayOfWeek"] = heat_df["Date"].dt.day_name()
        days_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        
        heatmap_data = heat_df.groupby(["TempRange", "DayOfWeek"], observed=False)["EnergyConsumption"].mean().unstack().reindex(columns=days_order).fillna(0)

        fig_heat = px.imshow(
            heatmap_data,
            labels=dict(x="Day", y="Temp Range", color="Avg Load"),
            x=days_order,
            color_continuous_scale="RdYlBu_r",
            aspect="auto",
            text_auto=".2s",  # Shows values like 2M, 500k
            height=600
        )
        fig_heat.update_layout(title=f"Avg Energy Load by Temp & Day ({heat_city})")
        st.plotly_chart(fig_heat, use_container_width=True)
    else:
        st.info("No data available for heatmap.")

    # 6. DATA QUALITY CHECKER
    with st.expander("🛠️ Data Quality Audit Log"):
        dq = data_quality_report(df)
        st.markdown(f"**Total Records Analyzed:** {dq['rows']}")
        st.markdown(f"**Data Freshness:** Data up to {dq['freshness']}")
        
        c1, c2, c3 = st.columns(3)
        c1.metric("Missing Values", sum(dq['missing_values'].values()))
        c2.metric("Temp Outliers", dq['outliers_temp'])
        c3.metric("Energy Outliers", dq['outliers_energy'])
        
        if sum(dq['missing_values'].values()) > 0:
            st.json(dq['missing_values'])
        else:
            st.success("✅ No missing values detected in the current view.")