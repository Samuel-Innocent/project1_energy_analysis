# src/pipeline.py

import argparse
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
import yaml
import pandas as pd

# Use relative imports for modules within the same package
from .data_fetcher import fetch_weather_noaa, aggregate_tmax_tmin, fetch_energy_eia
from .data_processor import merge_on_date
from .analysis import data_quality_report

# Setup base/logs directory before any logging config
BASE_DIR = Path(__file__).resolve().parents[1]
LOGS_DIR = BASE_DIR / "logs"
LOGS_DIR.mkdir(parents=True, exist_ok=True)

# Remove all handlers associated with the root logger (prevents duplicate handlers in some environments)
for handler in logging.root.handlers[:]:
    logging.root.removeHandler(handler)

# Configure logging: both to console and to file (overwrite each run)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(LOGS_DIR / "pipeline.log", mode="w", encoding="utf-8"),
    ],
)
logger = logging.getLogger()  # Use root logger for consistency

PROCESSED_DIR = BASE_DIR / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def load_config(config_path=None):
    """Load city configuration from YAML file."""
    if config_path is None:
        config_path = BASE_DIR / "config" / "config.yaml"
    else:
        config_path = Path(config_path)

    if not config_path.exists():
        logger.error(f"Config file not found at {config_path}")
        return None

    try:
        with open(config_path, "r") as f:
            config = yaml.safe_load(f)
        logger.info(f"Loaded configuration from {config_path}")
        return config.get("cities", {})
    except Exception as e:
        logger.error(f"Failed to load or parse {config_path}: {e}")
        return None


def run_pipeline(args):
    """Main pipeline execution flow."""
    city_meta = load_config()
    if not city_meta:
        logger.error("Pipeline halting: No city configuration loaded.")
        return

    logger.info("Pipeline starting...")

    # Time window
    end_date = datetime.now(timezone.utc).date()
    start_date = end_date - timedelta(days=args.days)
    end_iso = end_date.isoformat()
    start_iso = start_date.isoformat()

    all_dfs = []

    # Fetch, process, and merge data for each city
    for city, meta in city_meta.items():
        logger.info(f"Processing {city} (Region: {meta.get('region')}, Station: {meta.get('station')})...")

        try:
            # Fetch and process weather data
            weather_raw = fetch_weather_noaa(meta["station"], start_iso, end_iso, datatypes="TMAX,TMIN")
            if weather_raw.empty:
                logger.warning(f"No weather data found for {city}. Skipping.")
                continue
            weather_df = aggregate_tmax_tmin(weather_raw)

            # Fetch energy data
            energy_df = fetch_energy_eia(meta["region"], start_iso, end_iso)
            if energy_df.empty:
                logger.warning(f"No energy data found for {city}. Skipping.")
                continue

            # Merge datasets
            merged_df = merge_on_date(weather_df, energy_df)
            if merged_df.empty:
                logger.warning(f"Merge resulted in empty dataframe for {city}. Skipping.")
                continue
            
            merged_df["City"] = city
            all_dfs.append(merged_df)

            logger.info(f"Successfully processed data for {city}")

        except KeyError as e:
            logger.error(f"Missing key {e} in config for city '{city}'. Skipping.")
        except Exception as e:
            logger.exception(f"An unexpected error occurred while processing {city}: {e}")

    # Combine all city data into a single DataFrame
    if not all_dfs:
        logger.warning("Pipeline finished, but no data was processed.")
        return

    combined_df = pd.concat(all_dfs, ignore_index=True)
    combined_df = combined_df.sort_values(["City", "Date"]).reset_index(drop=True)

    # Save the processed data
    output_filename = f"combined_data_{start_iso}_to_{end_iso}.csv"
    output_path = PROCESSED_DIR / output_filename
    combined_df.to_csv(output_path, index=False)
    logger.info(f"Saved combined dataset with {len(combined_df)} rows to {output_path}")

    # Run and print data quality report
    quality = data_quality_report(combined_df)
    logger.info(f"Data quality report: {quality}")
    logger.info("Pipeline finished successfully.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch, process, and combine weather and energy data.")
    parser.add_argument(
        "--days",
        type=int,
        default=90,
        help="Number of past days of data to fetch, process, and save.",
    )
    args = parser.parse_args()
    run_pipeline(args)
