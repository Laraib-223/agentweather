from pathlib import Path

import pandas as pd
import requests

LAT, LON = 33.5651, 73.0169  # Rawalpindi
DAYS = 60


def fetch(url, hourly):
    r = requests.get(url, params={
        "latitude": LAT, "longitude": LON, "timezone": "GMT",
        "hourly": hourly, "past_days": DAYS, "forecast_days": 1,
    }, timeout=30)
    r.raise_for_status()
    df = pd.DataFrame(r.json()["hourly"])
    df["timestamp_utc"] = pd.to_datetime(df.pop("time"))
    return df.set_index("timestamp_utc")


weather = fetch(
    "https://api.open-meteo.com/v1/forecast",
    "temperature_2m,relative_humidity_2m,precipitation,precipitation_probability,"
    "wind_speed_10m,wind_direction_10m,uv_index",
)
air = fetch("https://air-quality-api.open-meteo.com/v1/air-quality", "pm10,pm2_5,us_aqi")

df = weather.join(air).rename(columns={
    "temperature_2m": "temp_c", "relative_humidity_2m": "humidity",
    "precipitation": "precip_mm", "precipitation_probability": "rain_prob",
    "wind_direction_10m": "wind_dir_deg", "us_aqi": "aqi",
})
df["wind_speed_ms"] = df.pop("wind_speed_10m") / 3.6  # km/h to m/s

# keep only hours that have already happened (drop the rest of today's forecast)
now = pd.Timestamp.now(tz="UTC").tz_localize(None).floor("h")
df = df[df.index <= now]

Path("data").mkdir(exist_ok=True)
df.to_csv("data/history.csv")
print("Saved", len(df), "rows from", df.index.min(), "to", df.index.max())
print("Missing values per column:")
print(df.isna().sum().to_string())