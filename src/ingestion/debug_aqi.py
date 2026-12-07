import os, requests
from dotenv import load_dotenv

load_dotenv()
r = requests.get(
    "https://api.waqi.info/feed/@11739/",
    params={"token": os.getenv("AQICN_TOKEN")},
    timeout=10,
).json()
d = r["data"]
print("AQI:", d["aqi"], "| dominant pollutant:", d.get("dominentpol"))
print("time:", d["time"]["iso"])
print("values:", {k: v["v"] for k, v in d["iaqi"].items()})