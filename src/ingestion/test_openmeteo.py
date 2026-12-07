import requests

LAT, LON = 33.5651, 73.0169  # Rawalpindi

# A. Weather: past 2 days + today (includes UV and rain probability)
w = requests.get(
    "https://api.open-meteo.com/v1/forecast",
    params={
        "latitude": LAT, "longitude": LON, "timezone": "Asia/Karachi",
        "hourly": "temperature_2m,relative_humidity_2m,precipitation,precipitation_probability,wind_speed_10m,wind_direction_10m,uv_index",
        "past_days": 2, "forecast_days": 1,
    },
    timeout=20,
)
print("weather status:", w.status_code)
if w.ok:
    h = w.json()["hourly"]
    print("  rows:", len(h["time"]))
    print("  first row:", {k: v[0] for k, v in h.items()})

# B. Air quality: past 2 days
a = requests.get(
    "https://air-quality-api.open-meteo.com/v1/air-quality",
    params={
        "latitude": LAT, "longitude": LON, "timezone": "Asia/Karachi",
        "hourly": "pm10,pm2_5,us_aqi", "past_days": 2, "forecast_days": 1,
    },
    timeout=20,
)
print("air quality status:", a.status_code)
if a.ok:
    h = a.json()["hourly"]
    print("  rows:", len(h["time"]))
    print("  first row:", {k: v[0] for k, v in h.items()})

# C. Historical archive (for the backfill)
x = requests.get(
    "https://archive-api.open-meteo.com/v1/archive",
    params={
        "latitude": LAT, "longitude": LON, "timezone": "Asia/Karachi",
        "start_date": "2026-11-01", "end_date": "2026-11-03",
        "hourly": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,wind_direction_10m",
    },
    timeout=20,
)
print("archive status:", x.status_code)
if x.ok:
    print("  rows:", len(x.json()["hourly"]["time"]))