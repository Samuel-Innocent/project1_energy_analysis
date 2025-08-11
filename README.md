# US Weather + Energy Analysis Pipeline

This project fetches weather and energy usage data for 5 major US cities, processes it, and visualizes trends and correlations using a Streamlit dashboard.

## Features

- Automated daily data collection
- Error handling and logging
- Cleaned, merged datasets
- Interactive dashboard with 4 visualizations
- AI-assisted development log

## Setup Instructions

1. Clone the repo
2. Create and activate a virtual environment
3. Install dependencies via `uv` or `pip`
4. Add API keys in `.env`
5. Run the pipeline: `python src/pipeline.py`
6. Launch the dashboard: `streamlit run dashboards/app.py`

## Cities Covered

- New York
- Chicago
- Houston
- Phoenix
- Seattle

how to run pipeline.py from the command line:
python3 src/pipeline.py

how to run the dashboard:
streamlit run dashboards/app.py