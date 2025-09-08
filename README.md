# US Weather + Energy Analysis Pipeline

This project fetches weather and energy usage data for 5 major US cities, processes it, and visualizes trends and correlations using a Streamlit dashboard.

# Project Structure

project1-energy-analysis/
├── README.md                 # Business-focused project summary
├── AI_USAGE.md              # AI assistance documentation
├── pyproject.toml           # Dependencies (using uv)
├── config/
│   └── config.yaml          # API keys, cities list
├── src/
│   ├── data_fetcher.py      # API interaction module
│   ├── data_processor.py    # Cleaning and transformation
│   ├── analysis.py          # Statistical analysis
│   └── pipeline.py          # Main orchestration
├── dashboards/
│   └── app.py               # Streamlit application
├── logs/
│   └── pipeline.log         # Execution logs
├── data/
│   ├── raw/                 # Original API responses
│   └── processed/           # Clean, analysis-ready data
├── notebooks/
│   └── exploration.ipynb    # Initial analysis (optional)
├── tests/
│   └── test_pipeline.py     # Basic unit tests
└── video_link.md            # Link to your presentation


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
5. Run the pipeline: `python -m src.pipeline`
6. Launch the dashboard: `streamlit run dashboards/app.py`

## Cities Covered

- New York
- Chicago
- Houston
- Phoenix
- Seattle

how to run the pipeline from the command line:
python -m src.pipeline

how to run the dashboard:
streamlit run dashboards/app.py