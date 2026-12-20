import requests
import pandas as pd

LATITUDE = 50.63
LONGITUDE = 3.06
TIMEZONE = "Europe/Paris"
FORECAST_DAYS = 7
CSV_FILE = "meteo_lille.csv"

WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

# Call the API and check that the response contains hourly data
def call_api(url, params):
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()
    data = response.json()
    if "hourly" not in data:
        raise ValueError(f"Unexpected response: {data}")
    return data

# Get hourly weather and daily sunrise & sunset times
def fetch_weather():
    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "timezone": TIMEZONE,
        "forecast_days": FORECAST_DAYS,
        "hourly": "temperature_2m,precipitation,precipitation_probability,wind_speed_10m",
        "daily": "sunrise,sunset",
    }
    return call_api(WEATHER_URL, params)

# Get hourly air quality (the API returns only 5 days by default)
def fetch_air_quality():
    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "timezone": TIMEZONE,
        "forecast_days": FORECAST_DAYS,
        "hourly": "european_aqi,pm2_5",
    }
    return call_api(AIR_QUALITY_URL, params)

# Merge weather and air quality into one table and add useful columns
def build_dataframe(weather_data, air_data):
    df_weather = pd.DataFrame(weather_data["hourly"])
    df_air = pd.DataFrame(air_data["hourly"])
    df = df_weather.merge(df_air, on="time", how="left")

    df["time"] = pd.to_datetime(df["time"])
    df["hour"] = df["time"].dt.hour
    df["weekday"] = df["time"].dt.day_name()
    df["date"] = df["time"].dt.date

    df_daily = pd.DataFrame(weather_data["daily"])
    df_daily["date"] = pd.to_datetime(df_daily["time"]).dt.date
    df_daily["sunrise"] = pd.to_datetime(df_daily["sunrise"])
    df_daily["sunset"] = pd.to_datetime(df_daily["sunset"])
    df = df.merge(df_daily[["date", "sunrise", "sunset"]], on="date", how="left")

    df["is_daylight"] = (df["time"] >= df["sunrise"]) & (df["time"] <= df["sunset"])
    return df

# Print the number of rows and of missing values, before filling the gaps
def check_data(df):
    expected_rows = FORECAST_DAYS * 24
    print(f"Rows: {len(df)} (expected {expected_rows})")

    missing_counts = df.isna().sum()
    missing_counts = missing_counts[missing_counts > 0]
    if missing_counts.empty:
        print("No missing values")
    else:
        print("Missing values per column:")
        print(missing_counts.to_string())

# Treat the missing values by filling gaps of up to 3 hours inside the data, then drop the hours with no air quality data
def fill_gaps(df):
    df["european_aqi"] = df["european_aqi"].interpolate(limit=3, limit_area="inside")
    df["pm2_5"] = df["pm2_5"].interpolate(limit=3, limit_area="inside")

    rows_before = len(df)
    df = df.dropna(subset=["european_aqi", "pm2_5"]).copy()
    print(f"Dropped {rows_before - len(df)} hours without air quality data")
    return df
    
# Keep only the days that have all 15 running hours
def keep_full_days(df):
    hours_per_day = df.groupby("date")["hour"].transform("count")
    return df[hours_per_day == 15].copy()

# Give each hour a score from 0 to 100 for running conditions
def running_score(row):
    score = 0

    temperature = row["temperature_2m"]
    if 8 <= temperature <= 18:
        score += 35
    elif 4 <= temperature < 8 or 18 < temperature <= 20:
        score += 22
    elif 0 <= temperature < 4 or 20 < temperature <= 25:
        score += 10

    precipitation = row["precipitation"]
    precipitation_probability = row["precipitation_probability"]
    # I don't like running in the rain
    if precipitation > 0.1:
        return 0
    if precipitation == 0 and precipitation_probability < 30:
        score += 25
    else:
        score += 12

    wind_speed = row["wind_speed_10m"]
    if wind_speed < 15:
        score += 15
    elif wind_speed < 25:
        score += 8

    air_quality = row["european_aqi"]
    if air_quality <= 20:
        score += 25
    elif air_quality <= 40:
        score += 18
    elif air_quality <= 60:
        score += 8

    if not row["is_daylight"]:
        score = score * 0.7
    return score

# Save the table as a CSV file to import into Power BI
def save_csv(df):
    df.to_csv(CSV_FILE, index=False, encoding="utf-8")
    print(f"File saved: {CSV_FILE}")
    
# Mark the best hour of each day (the first one if there are ties)
def mark_best_hours(df):
    best_index = df.groupby("date")["score"].idxmax()
    df["is_best_of_day"] = df.index.isin(best_index)
    return df

# Run all the steps in order
def main():
    weather_data = fetch_weather()
    air_data = fetch_air_quality()

    df = build_dataframe(weather_data, air_data)
    check_data(df)
    df = fill_gaps(df)
    df = df[df["hour"].between(7, 21)].copy() #Keep only the running hours from 7am to 21pm
    df = keep_full_days(df)
    df["score"] = df.apply(running_score, axis=1)
    df = mark_best_hours(df)

    save_csv(df)

if __name__ == "__main__":
    main()
