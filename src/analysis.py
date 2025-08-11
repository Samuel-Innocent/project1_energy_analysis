import pandas as pd

def compute_daily_average(df, value_column):
    """
    Compute the daily average for a given column.
    """
    return df.groupby("Date")[value_column].mean().reset_index()

def get_correlation(weather_energy_df, col1, col2):
    """
    Compute correlation between two columns.
    """
    return weather_energy_df[[col1, col2]].corr().iloc[0, 1]
