import pandas as pd

def clean_weather_data(df):
    """
    Clean and transform weather data: rename columns, convert date format, and handle missing values.
    """
    df = df.rename(columns={'date': 'Date', 'value': 'AvgTemperature'})
    df['Date'] = pd.to_datetime(df['Date'])
    df = df.dropna()
    return df

def clean_energy_data(df):
    """
    Clean and transform energy data: ensure Date column is datetime type and drop nulls.
    """
    df['Date'] = pd.to_datetime(df['Date'])
    df = df.dropna()
    return df

def merge_datasets(weather_df, energy_df):
    """
    Merge weather and energy datasets on the Date column (using date only).
    """
    weather_df['Date'] = pd.to_datetime(weather_df['Date']).dt.date
    energy_df['Date'] = pd.to_datetime(energy_df['Date']).dt.date
    merged_df = pd.merge(weather_df, energy_df, on='Date')

    # Optional: log common dates for debugging
    print("✅ Weather dates:", weather_df['Date'].min(), "to", weather_df['Date'].max())
    print("✅ Energy dates:", energy_df['Date'].min(), "to", energy_df['Date'].max())
    print("✅ Common dates found:", len(set(weather_df['Date']).intersection(set(energy_df['Date']))))

    return merged_df
