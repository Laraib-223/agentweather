import os

import hopsworks
import pandas as pd
from dotenv import load_dotenv

load_dotenv()
project = hopsworks.login(api_key_value=os.getenv("HOPSWORKS_API_KEY"))
fs = project.get_feature_store()

# fetch_all.py wrote this hour's row to data/hourly.csv; upload only the newest row
df = pd.read_csv("data/hourly.csv").tail(1).copy()
df["timestamp_utc"] = pd.to_datetime(df["timestamp_utc"], utc=True)

# Force every numeric column to float so the schema never changes between runs
# (a missing value would otherwise turn an integer column into a decimal one)
for c in df.columns:
    if c != "timestamp_utc":
        df[c] = pd.to_numeric(df[c], errors="coerce").astype("float64")

fg = fs.get_or_create_feature_group(
    name="raw_observations",
    version=2,
    description="Hourly raw and fused weather and air quality observations for Rawalpindi (all numeric columns are float)",
    primary_key=["timestamp_utc"],
    event_time="timestamp_utc",
    online_enabled=False,
)
fg.insert(df, write_options={"wait_for_job": False})
print("Uploaded row for", df["timestamp_utc"].iloc[0])