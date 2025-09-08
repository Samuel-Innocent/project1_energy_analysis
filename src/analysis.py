# src/analysis.py
import pandas as pd
from typing import Dict
import numpy as np

def compute_daily_average(df: pd.DataFrame, col: str) -> pd.DataFrame:
    if df.empty or col not in df.columns:
        return pd.DataFrame()
    return df.groupby("Date")[col].mean().reset_index()

def get_correlation(df: pd.DataFrame, col1: str, col2: str) -> float:
    if df.empty or col1 not in df.columns or col2 not in df.columns:
        return float("nan")
    return df[[col1, col2]].corr().iloc[0,1]

def data_quality_report(df: pd.DataFrame) -> Dict:
    if df.empty:
        return {"rows": 0, "missing_values": {}, "outliers_temp": 0, "outliers_energy": 0, "freshness": None}
    missing = df.isnull().sum().to_dict()
    out_temp = int(((df.get("AvgTemperature", pd.Series(dtype=float)) > 130) | (df.get("AvgTemperature", pd.Series(dtype=float)) < -50)).sum())
    out_energy = int((df.get("EnergyConsumption", pd.Series(dtype=float)) < 0).sum())
    freshness = str(df["Date"].max())
    return {"rows": len(df), "missing_values": missing, "outliers_temp": out_temp, "outliers_energy": out_energy, "freshness": freshness}
