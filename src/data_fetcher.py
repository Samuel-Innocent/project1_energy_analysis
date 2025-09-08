# src/data_fetcher.py
import os
import json
import logging
import pandas as pd
import requests
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger("data_fetcher")
if not logger.handlers:
    logger.addHandler(logging.StreamHandler())

BASE_DIR = Path(__file__).resolve().parents[1]
CACHE_DIR = BASE_DIR / "cache"
RAW_DIR = BASE_DIR / "data" / "raw"
CACHE_DIR.mkdir(parents=True, exist_ok=True)
RAW_DIR.mkdir(parents=True, exist_ok=True)

NOAA_ENDPOINT = "https://www.ncei.noaa.gov/cdo-web/api/v2/data"
EIA_ENDPOINT = "https://api.eia.gov/v2/electricity/rto/daily-region-data/data/"

NOAA_API_KEY = os.getenv("NOAA_API_KEY")
EIA_API_KEY = os.getenv("EIA_API_KEY")


def fetch_weather_noaa(station_id: str, start_date: str, end_date: str, datatypes: str = "TMAX,TMIN") -> pd.DataFrame:
    """
    Fetch NOAA GHCND daily TMAX and TMIN for a station.
    Returns DataFrame columns: date, datatype, value
    """
    if not NOAA_API_KEY:
        logger.error("NOAA_API_KEY not set.")
        return pd.DataFrame()

    cache_file = CACHE_DIR / f"noaa_{station_id.replace(':', '_')}_{start_date}_{end_date}.json"
    cached = _load_cache(cache_file)
    if cached is not None:
        raw = cached
        logger.info("Loaded NOAA cache %s", cache_file.name)
    else:
        headers = {"token": NOAA_API_KEY}
        params = {
            "datasetid": "GHCND",
            "stationid": station_id,
            "datatypeid": datatypes,
            "startdate": start_date,
            "enddate": end_date,
            "limit": 1000,
            "units": "metric"
        }
        try:
            resp = requests.get(NOAA_ENDPOINT, headers=headers, params=params, timeout=30)
            resp.raise_for_status()
            raw = resp.json().get("results", [])
            _save_cache(cache_file, raw)
            logger.info("Fetched NOAA %d records for %s", len(raw), station_id)
        except requests.exceptions.RequestException as e:
            logger.error("Failed NOAA fetch for %s after retries: %s", station_id, e)
            return pd.DataFrame()
        except Exception as e:
            logger.exception("An unexpected error occurred during NOAA fetch for %s: %s", station_id, e)
            return pd.DataFrame()

    if not raw:
        return pd.DataFrame()
    df = pd.json_normalize(raw)
    # keep relevant columns
    df = df.rename(columns={"date": "date", "datatype": "datatype", "value": "value"})
    return df[["date", "datatype", "value"]]


def _save_cache(path: Path, payload):
    try:
        with open(path, "w") as f:
            json.dump(payload, f)
    except Exception:
        logger.exception("Failed to save cache %s", path)


def _load_cache(path: Path):
    if path.exists():
        try:
            with open(path, "r") as f:
                return json.load(f)
        except Exception:
            logger.exception("Failed to load cache %s", path)
    return None


def fetch_energy_eia(region_code: str, start_date: str, end_date: str) -> pd.DataFrame:
    """
    Fetch EIA daily electricity demand for a respondent (region).
    Returns DataFrame columns: Date, EnergyConsumption
    """
    params = {
        "api_key": EIA_API_KEY,
        "facets[respondent][]": region_code,
        "start": start_date,
        "end": end_date,
        "frequency": "daily",
        "data[0]": "value"
    }
    try:
        response = requests.get(EIA_ENDPOINT, params=params, timeout=30)
        response.raise_for_status()
        # Save raw response
        raw_path = RAW_DIR / f"eia_{region_code}_{start_date}_{end_date}.json"
        with open(raw_path, "w") as f:
            json.dump(response.json(), f)
        data = response.json().get("response", {}).get("data", [])
        if not data:
            logger.warning(f"No EIA data for {region_code} from {start_date} to {end_date}")
            return pd.DataFrame(columns=["Date", "EnergyConsumption"])
        df = pd.DataFrame(data)
        # Filter for actual demand and the most relevant timezone (e.g., 'Eastern')
        df = df[(df["type"] == "D") & (df["timezone"] == "Eastern")]
        if df.empty:
            logger.warning(f"No demand data for {region_code} in 'Eastern' timezone.")
            return pd.DataFrame(columns=["Date", "EnergyConsumption"])
        df = df[["period", "value"]].rename(columns={"period": "Date", "value": "EnergyConsumption"})
        df["EnergyConsumption"] = pd.to_numeric(df["EnergyConsumption"], errors="coerce")
        return df
    except Exception as e:
        logger.error(f"EIA API request failed for {region_code}: {e}")
        return pd.DataFrame(columns=["Date", "EnergyConsumption"])


def aggregate_tmax_tmin(df):
    """
    Aggregates TMAX and TMIN into a single dataframe with average temperature.
    Assumes df has columns: 'date', 'datatype', 'value'
    """
    if df.empty:
        return pd.DataFrame(columns=["Date", "TMAX", "TMIN", "AvgTemperature"])
    df_pivot = df.pivot_table(index="date", columns="datatype", values="value", aggfunc="mean").reset_index()
    df_pivot["AvgTemperature"] = (df_pivot["TMAX"] + df_pivot["TMIN"]) / 2
    df_pivot = df_pivot.rename(columns={"date": "Date"})
    return df_pivot
