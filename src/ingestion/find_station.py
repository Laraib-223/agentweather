import os, requests
from dotenv import load_dotenv

load_dotenv()
T = os.getenv("AQICN_TOKEN")
BASE = "https://api.waqi.info"

def show(label, j):
    d = j.get("data")
    if j.get("status") == "ok" and isinstance(d, dict) and "aqi" in d:
        print(label, "-> AQI", d["aqi"], "| station:", d["city"]["name"], "| idx:", d.get("idx"))
    else:
        print(label, "-> no data:", d)

# 1. Nearest station to Rawalpindi coordinates
show("geo", requests.get(f"{BASE}/feed/geo:33.5651;73.0169/", params={"token": T}, timeout=10).json())

# 2. By city name
for name in ["rawalpindi", "islamabad"]:
    show(name, requests.get(f"{BASE}/feed/{name}/", params={"token": T}, timeout=10).json())

# 3. Search for stations by keyword
for kw in ["rawalpindi", "islamabad"]:
    j = requests.get(f"{BASE}/search/", params={"token": T, "keyword": kw}, timeout=10).json()
    print("search", kw, "->", j.get("status"))
    for s in (j.get("data") or [])[:8]:
        print("   uid", s["uid"], "| aqi", s["aqi"], "|", s["station"]["name"])