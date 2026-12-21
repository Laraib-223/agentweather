import os

import hopsworks
import pandas as pd
from dotenv import load_dotenv

load_dotenv()
project = hopsworks.login(api_key_value=os.getenv("HOPSWORKS_API_KEY"))
fs = project.get_feature_store()

df = pd.read_csv("data/features.csv")
df["timestamp_utc"] = pd.to_datetime(df["timestamp_utc"], utc=True)

# Force every numeric column to float so the schema never changes between runs
for c in df.columns:
    if c != "timestamp_utc":
        df[c] = pd.to_numeric(df[c], errors="coerce").astype("float64")

fg = fs.get_or_create_feature_group(
    name="weather_features",
    version=1,
    description="Hourly fused weather and air quality features and 24h targets for Rawalpindi",
    primary_key=["timestamp_utc"],
    event_time="timestamp_utc",
    online_enabled=False,
)
fg.insert(df, write_options={"wait_for_job": True})
print("Inserted", len(df), "rows into weather_features v1")