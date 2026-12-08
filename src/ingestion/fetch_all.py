import os
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import requests
import pandas as pd
from dotenv import load_dotenv

load_dotenv()
OW_KEY = os.getenv("OPENWEATHER_API_KEY")
LAT, LON = 33.5651, 73.0169  # Rawalpindi
RAW_DIR = Path("data/raw")
CSV_PATH = Path("data/hourly.csv")


def get_json(url, params):
    """Fetch JSON. Returns None on failure. Never prints the URL (it holds the key)."""
    try:
        r = requests.get(url, params=params, timeout=15)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        print(f"WARNING: request failed ({type(e).__name__}) for {url.split('?')[0]}")
        return None


def fetch_ow_weather():
    j = get_json("https://api.openweathermap.org/data/2.5/weather",
                 {"lat": LAT, "lon": LON, "appid": OW_KEY, "units": "metric"})
    if not j:
        return {}
    return {
        "ow_temp_c": j["main"]["temp"],
        "ow_humidity": j["main"]["humidity"],
        "ow_pressure_hpa": j["main"]["pressure"],
        "ow_wind_speed_ms": j["wind"].get("speed"),
        "ow_wind_deg": j["wind"].get("deg"),
        "ow_rain_1h_mm": j.get("rain", {}).get("1h", 0.0),
    }


def fetch_ow_air():
    j = get_json("https://api.openweathermap.org/data/2.5/air_pollution",
                 {"lat": LAT, "lon": LON, "appid": OW_KEY})
    if not j:
        return {}
    c = j["list"][0]["components"]
    return {
        "ow_pm2_5": c.get("pm2_5"), "ow_pm10": c.get("pm10"),
        "ow_no2": c.get("no2"), "ow_o3": c.get("o3"),
        "ow_so2": c.get("so2"), "ow_co": c.get("co"),
    }


def pick_hour(j, hour_str):
    """From an Open-Meteo response, return the row for the given hour."""
    if not j or hour_str not in j["hourly"]["time"]:
        return {}
    i = j["hourly"]["time"].index(hour_str)
    return {k: v[i] for k, v in j["hourly"].items() if k != "time"}


def fetch_om_weather(hour_str):
    j = get_json("https://api.open-meteo.com/v1/forecast", {
        "latitude": LAT, "longitude": LON, "timezone": "GMT",
        "hourly": "temperature_2m,relative_humidity_2m,precipitation,"
                  "precipitation_probability,wind_speed_10m,wind_direction_10m,uv_index",
        "past_days": 1, "forecast_days": 1,
    })
    row = pick_hour(j, hour_str)
    return {
        "om_temp_c": row.get("temperature_2m"),
        "om_humidity": row.get("relative_humidity_2m"),
        "om_precip_mm": row.get("precipitation"),
        "om_rain_prob": row.get("precipitation_probability"),
        "om_wind_speed_kmh": row.get("wind_speed_10m"),
        "om_wind_deg": row.get("wind_direction_10m"),
        "om_uv_index": row.get("uv_index"),
    } if row else {}


def fetch_om_air(hour_str):
    j = get_json("https://air-quality-api.open-meteo.com/v1/air-quality", {
        "latitude": LAT, "longitude": LON, "timezone": "GMT",
        "hourly": "pm10,pm2_5,us_aqi", "past_days": 1, "forecast_days": 1,
    })
    row = pick_hour(j, hour_str)
    return {
        "om_pm2_5": row.get("pm2_5"), "om_pm10": row.get("pm10"),
        "om_us_aqi": row.get("us_aqi"),
    } if row else {}


def mean_of(*vals):
    v = [x for x in vals if x is not None]
    return sum(v) / len(v) if v else None


def circular_mean_deg(*degs):
    d = [x for x in degs if x is not None]
    if not d:
        return None
    s = sum(math.sin(math.radians(x)) for x in d)
    c = sum(math.cos(math.radians(x)) for x in d)
    return math.degrees(math.atan2(s, c)) % 360


def fuse(row):
    """Fusion strategy: keep every source's raw column, and add fused columns."""
    om_wind_ms = row["om_wind_speed_kmh"] / 3.6 if row.get("om_wind_speed_kmh") is not None else None
    row["om_wind_speed_ms"] = om_wind_ms
    row["temp_c"] = mean_of(row.get("ow_temp_c"), row.get("om_temp_c"))
    row["humidity"] = mean_of(row.get("ow_humidity"), row.get("om_humidity"))
    row["wind_speed_ms"] = mean_of(row.get("ow_wind_speed_ms"), om_wind_ms)
    row["wind_dir_deg"] = circular_mean_deg(row.get("ow_wind_deg"), row.get("om_wind_deg"))
    row["precip_mm"] = row["om_precip_mm"] if row.get("om_precip_mm") is not None else row.get("ow_rain_1h_mm")
    row["rain_prob"] = row.get("om_rain_prob")
    row["uv_index"] = row.get("om_uv_index")
    row["pm2_5"] = mean_of(row.get("ow_pm2_5"), row.get("om_pm2_5"))
    row["pm10"] = mean_of(row.get("ow_pm10"), row.get("om_pm10"))
    row["aqi"] = row.get("om_us_aqi")
    return row


def main():
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    hour_str = now.strftime("%Y-%m-%dT%H:00")

    row = {"timestamp_utc": now.strftime("%Y-%m-%d %H:00:00")}
    for part in (fetch_ow_weather(), fetch_ow_air(), fetch_om_weather(hour_str), fetch_om_air(hour_str)):
        row.update(part)

    # make sure every column exists even when a source failed
    for col in ["ow_temp_c", "ow_humidity", "ow_wind_speed_ms", "ow_wind_deg", "ow_rain_1h_mm",
                "ow_pm2_5", "ow_pm10", "om_temp_c", "om_humidity", "om_precip_mm", "om_rain_prob",
                "om_wind_speed_kmh", "om_wind_deg", "om_uv_index", "om_pm2_5", "om_pm10", "om_us_aqi"]:
        row.setdefault(col, None)

    row = fuse(row)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    (RAW_DIR / f"{now.strftime('%Y%m%dT%H')}.json").write_text(json.dumps(row, indent=2))

    df_new = pd.DataFrame([row])
    if CSV_PATH.exists():
        df = pd.concat([pd.read_csv(CSV_PATH), df_new], ignore_index=True)
        df = df.drop_duplicates(subset="timestamp_utc", keep="last")
    else:
        df = df_new
    df.to_csv(CSV_PATH, index=False)

    print("Saved row for", row["timestamp_utc"], "| total rows:", len(df))
    for k in ["temp_c", "humidity", "wind_speed_ms", "wind_dir_deg", "precip_mm",
              "rain_prob", "uv_index", "pm2_5", "pm10", "aqi"]:
        print(f"  {k}: {row[k]}")


if __name__ == "__main__":
    main()