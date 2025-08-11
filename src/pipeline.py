import os
from dotenv import load_dotenv
from data_fetcher import fetch_weather_data, fetch_energy_data
from data_processor import clean_weather_data, clean_energy_data, merge_datasets
from analysis import compute_daily_average, get_correlation

load_dotenv()

def run_pipeline():
    """
    Main pipeline to fetch, clean, merge, and analyze weather and energy data.
    """
    NOAA_API_KEY = os.getenv("NOAA_API_KEY")
    LOCATION_ID = os.getenv("LOCATION_ID", "FIPS:37")  # Default: North Carolina
    ENERGY_DATA_PATH = "data/raw/energy.csv"
    OUTPUT_PATH = "data/processed/combined_data.csv"

    # ✅ Updated date range to match energy data
    START_DATE = "2025-07-21"
    END_DATE = "2025-07-25"

    weather_df = fetch_weather_data(NOAA_API_KEY, LOCATION_ID, START_DATE, END_DATE)
    energy_df = fetch_energy_data(ENERGY_DATA_PATH)

    weather_df = clean_weather_data(weather_df)
    energy_df = clean_energy_data(energy_df)

    merged_df = merge_datasets(weather_df, energy_df)
    merged_df.to_csv(OUTPUT_PATH, index=False)

    print(merged_df.head())
    print(merged_df[["AvgTemperature", "EnergyConsumption"]].describe())

    print("Correlation:", get_correlation(merged_df, "AvgTemperature", "EnergyConsumption"))

if __name__ == "__main__":
    run_pipeline()
