import os
import requests
from dotenv import load_dotenv

load_dotenv()
OW_KEY = os.getenv("OPENWEATHER_API_KEY")
AQ_TOKEN = os.getenv("AQICN_TOKEN")
LAT, LON = 33.5651, 73.0169  # Rawalpindi

ow = requests.get(
    "https://api.openweathermap.org/data/2.5/weather",
    params={"lat": LAT, "lon": LON, "appid": OW_KEY, "units": "metric"},
    timeout=10,
)
print("OpenWeather status:", ow.status_code)
if ow.ok:
    d = ow.json()
    print("temp:", d["main"]["temp"], "humidity:", d["main"]["humidity"], "wind:", d["wind"]["speed"])
else:
    print(ow.text)

aq = requests.get(
    "https://api.waqi.info/feed/@541381/",
    params={"token": AQ_TOKEN},
    timeout=10,
)
j = aq.json()
print("AQICN status:", j["status"])
if j["status"] == "ok":
    print("AQI:", j["data"]["aqi"], "station:", j["data"]["city"]["name"])
else:
    print(j)