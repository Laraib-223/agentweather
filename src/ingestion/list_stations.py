import os, requests
from dotenv import load_dotenv

load_dotenv()
r = requests.get(
    "https://api.waqi.info/map/bounds/",
    params={"token": os.getenv("AQICN_TOKEN"), "latlng": "33.45,72.85,33.85,73.30"},
    timeout=15,
).json()

print("status:", r.get("status"))
for s in r.get("data", []):
    st = s.get("station", {})
    print("uid", s.get("uid"), "| aqi", s.get("aqi"), "|", st.get("time"), "|", st.get("name"))