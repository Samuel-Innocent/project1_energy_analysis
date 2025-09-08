# src/data_processor.py
import pandas as pd
from pathlib import Path
from datetime import datetime, timezone
import logging

logger = logging.getLogger("data_processor")
BASE_DIR = Path(__file__).resolve().parents[1]
PROCESSED_DIR = BASE_DIR / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def clean_weather_df(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    df = df.copy()
    if "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"]).dt.date
    if "AvgTemperature" in df.columns:
        df["AvgTemperature"] = pd.to_numeric(df["AvgTemperature"], errors="coerce")
    # Keep only Date, TMAX, TMIN, AvgTemperature
    cols = [c for c in ["Date", "TMAX", "TMIN", "AvgTemperature"] if c in df.columns]
    return df[cols]


def clean_energy_df(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    df = df.copy()
    if "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"]).dt.date
    if "EnergyConsumption" in df.columns:
        df["EnergyConsumption"] = pd.to_numeric(df["EnergyConsumption"], errors="coerce")
    return df[["Date", "EnergyConsumption"]]


def merge_on_date(weather_df: pd.DataFrame, energy_df: pd.DataFrame) -> pd.DataFrame:
    if weather_df.empty or energy_df.empty:
        return pd.DataFrame()
    w = clean_weather_df(weather_df)
    e = clean_energy_df(energy_df)
    merged = pd.merge(w, e, on="Date", how="inner")
    merged["ProcessedAt"] = datetime.now(timezone.utc)
    return merged
