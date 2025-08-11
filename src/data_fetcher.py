import os
import json
import logging
import requests
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv

# ✅ Load environment variables from .env
load_dotenv()

# ✅ Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# ✅ Create cache directory if it doesn't exist
os.makedirs("cache", exist_ok=True)

def fetch_weather_data(api_key, location_id, start_date, end_date):
    """
    Fetch daily average temperature data from NOAA API for a given location and date range.
    Caches results in a local JSON file to avoid repeated API calls.
    """
    if not api_key:
        logging.error("❌ NOAA API key not found. Please set NOAA_API_KEY in your .env file.")
        return pd.DataFrame()

    cache_filename = f"cache/weather_{location_id}_{start_date}_{end_date}.json"

    # Try to load from cache
    if os.path.exists(cache_filename):
        logging.info("📦 Loading weather data from cache: %s", cache_filename)
        with open(cache_filename, "r") as f:
            data = json.load(f)
    else:
        logging.info("🌐 Fetching weather data from NOAA API...")
        headers = {"token": api_key}
        endpoint = "https://www.ncei.noaa.gov/cdo-web/api/v2/data"

        params = {
            "datasetid": "GHCND",
            "datatypeid": "TAVG",
            "locationid": location_id,
            "startdate": start_date,
            "enddate": end_date,
            "limit": 1000,
            "units": "standard"
        }

        try:
            response = requests.get(endpoint, headers=headers, params=params)
            response.raise_for_status()
            data = response.json().get("results", [])
            logging.info("✅ Weather data fetched: %d records", len(data))

            # Save to cache
            with open(cache_filename, "w") as f:
                json.dump(data, f)

        except requests.exceptions.RequestException as e:
            logging.error("❌ Error fetching weather data: %s", e)
            return pd.DataFrame()

    return pd.DataFrame(data)

def fetch_energy_data(csv_path):
    """
    Load energy consumption data from a local CSV file.
    Logs the number of records loaded.
    """
    try:
        df = pd.read_csv(csv_path)
        logging.info("📄 Energy data loaded from %s (%d rows)", csv_path, len(df))
        return df
    except Exception as e:
        logging.error("❌ Error loading energy data: %s", e)
        return pd.DataFrame()

if __name__ == "__main__":
    API_KEY = os.getenv("NOAA_API_KEY")  # Loaded from .env
    LOCATION_ID = "FIPS:37"

    # ✅ Match energy data range: 2025-07-21 to 2025-07-25
    START_DATE = "2025-07-21"
    END_DATE = "2025-07-25"

    print("Fetching weather data...")
    df = fetch_weather_data(API_KEY, LOCATION_ID, START_DATE, END_DATE)
    print(df.head())
