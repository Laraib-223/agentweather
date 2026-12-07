import os, time, requests
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()
AQ_TOKEN = os.getenv("AQICN_TOKEN")
OW_KEY = os.getenv("OPENWEATHER_API_KEY")
LAT, LON = 33.5651, 73.0169  # Rawalpindi

# A. AQICN with a wider box
r = requests.get(
    "https://api.waqi.info/map/bounds/",
    params={"token": AQ_TOKEN, "latlng": "33.0,72.5,34.0,73.5"},
    timeout=15,
).json()
data = r.get("data")
if isinstance(data, list):
    print("AQICN stations in wide box:", len(data))
    for s in data[:10]:
        print("  uid", s.get("uid"), "| aqi", s.get("aqi"), "|", s.get("station", {}).get("time"), "|", s.get("station", {}).get("name"))
else:
    print("AQICN wide box:", r)

# B. OpenWeather current air pollution
cur = requests.get(
    "https://api.openweathermap.org/data/2.5/air_pollution",
    params={"lat": LAT, "lon": LON, "appid": OW_KEY},
    timeout=10,
)
print("OpenWeather air pollution status:", cur.status_code)
if cur.ok:
    item = cur.json()["list"][0]
    print("  time:", datetime.fromtimestamp(item["dt"]))
    print("  index (1-5):", item["main"]["aqi"])
    print("  components:", item["components"])

# C. OpenWeather air pollution history (last 48 hours)
now = int(time.time())
hist = requests.get(
    "https://api.openweathermap.org/data/2.5/air_pollution/history",
    params={"lat": LAT, "lon": LON, "start": now - 48 * 3600, "end": now, "appid": OW_KEY},
    timeout=15,
)
print("OpenWeather history status:", hist.status_code)
if hist.ok:
    print("  hourly records returned:", len(hist.json().get("list", [])))