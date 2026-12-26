import os

import pandas as pd

_project = None


def get_project():
    """Log in to Hopsworks once per run and reuse the connection."""
    global _project
    if _project is None:
        import hopsworks
        from dotenv import load_dotenv

        load_dotenv()
        _project = hopsworks.login(api_key_value=os.getenv("HOPSWORKS_API_KEY"))
    return _project


def log_forecasts(project, rows):
    """Append every forecast (time, metric, forecast) to the Forecast Ledger in the Feature Store."""
    fs = project.get_feature_store()
    df = pd.DataFrame(rows)
    df["forecast_time"] = pd.to_datetime(df["forecast_time"], utc=True)
    df["target_time"] = pd.to_datetime(df["target_time"], utc=True)
    df["forecast"] = df["forecast"].astype("float64")
    df["last_observed"] = df["last_observed"].astype("float64")
    fg = fs.get_or_create_feature_group(
        name="forecast_ledger",
        version=1,
        description="Every model forecast: when it was made, target time, metric, forecast value and model used",
        primary_key=["forecast_time", "metric"],
        event_time="forecast_time",
        online_enabled=False,
    )
    fg.insert(df, write_options={"wait_for_job": False})
    return len(df)