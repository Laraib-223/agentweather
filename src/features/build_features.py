import numpy as np
import pandas as pd

# Columns coming out of the ingestion step (fused values)
BASE_COLS = ["temp_c", "humidity", "wind_speed_ms", "wind_dir_deg", "precip_mm",
             "rain_prob", "uv_index", "pm2_5", "pm10", "aqi"]

# Columns that get imputed. Wind direction becomes sin/cos so that 359 and 1 degrees are "close".
VALUE_COLS = ["temp_c", "humidity", "wind_speed_ms", "wind_sin", "wind_cos", "precip_mm",
              "rain_prob", "uv_index", "pm2_5", "pm10", "aqi"]

# What the models predict 24 hours ahead
TARGET_COLS = ["aqi", "temp_c", "precip_mm", "rain_prob", "humidity", "uv_index",
               "wind_speed_ms", "wind_sin", "wind_cos"]


def prepare(df):
    """Index by time and replace wind direction with sin/cos."""
    df = df.copy()
    df.index = pd.to_datetime(df.index)
    rad = np.radians(df["wind_dir_deg"])
    df["wind_sin"] = np.sin(rad)
    df["wind_cos"] = np.cos(rad)
    return df[VALUE_COLS]


def fill_short_gaps(s, max_gap=3):
    """Linear interpolation, but only for gaps of at most max_gap hours."""
    isna = s.isna()
    run_id = isna.ne(isna.shift(fill_value=False)).cumsum()
    run_len = isna.groupby(run_id).transform("sum")
    interp = s.interpolate(method="time", limit_area="inside")
    return s.where(~(isna & (run_len <= max_gap)), interp)


def impute(df):
    """
    Imputation strategy (documented for the report):
      1. Insert any missing hours so the series is complete.
      2. Gaps of 1-3 hours: linear interpolation.
      3. Longer gaps: copy the value from 24 hours earlier (same time yesterday).
      4. Anything still missing after that: forward-fill up to 6 hours.
      5. Flag every imputed row (was_imputed, n_imputed) so the model and report can see it.
    """
    df = df.sort_index()
    df = df[~df.index.duplicated(keep="last")]
    full = pd.date_range(df.index.min(), df.index.max(), freq="h")
    df = df.reindex(full)
    df.index.name = "timestamp_utc"

    before = df[VALUE_COLS].isna()
    for c in VALUE_COLS:
        s = df[c].astype(float)
        s = fill_short_gaps(s, max_gap=3)
        s = s.fillna(s.shift(24))
        s = s.ffill(limit=6)
        df[c] = s
    after = df[VALUE_COLS].isna()

    imputed = before & ~after
    df["was_imputed"] = imputed.any(axis=1).astype(int)
    df["n_imputed"] = imputed.sum(axis=1)
    df["wind_dir_deg"] = np.degrees(np.arctan2(df["wind_sin"], df["wind_cos"])) % 360
    return df


def add_features(df):
    """Time features and derived features (rate of change, rolling averages, lags)."""
    df = df.copy()
    idx = df.index
    df["hour"] = idx.hour
    df["day"] = idx.day
    df["dayofweek"] = idx.dayofweek
    df["month"] = idx.month
    df["hour_sin"] = np.sin(2 * np.pi * df["hour"] / 24)
    df["hour_cos"] = np.cos(2 * np.pi * df["hour"] / 24)
    df["month_sin"] = np.sin(2 * np.pi * df["month"] / 12)
    df["month_cos"] = np.cos(2 * np.pi * df["month"] / 12)

    for c in ["temp_c", "humidity", "pm2_5", "aqi", "wind_speed_ms"]:
        df[f"{c}_diff_1h"] = df[c].diff(1)
        df[f"{c}_diff_3h"] = df[c].diff(3)
        df[f"{c}_roll_mean_6h"] = df[c].rolling(6, min_periods=3).mean()
        df[f"{c}_roll_mean_24h"] = df[c].rolling(24, min_periods=12).mean()
        df[f"{c}_roll_std_24h"] = df[c].rolling(24, min_periods=12).std()
        df[f"{c}_lag_24h"] = df[c].shift(24)
    return df


def add_targets(df):
    """Target = the value 24 hours in the future. The newest 24 rows get no target (forecast only)."""
    df = df.copy()
    for c in TARGET_COLS:
        df[f"target_{c}"] = df[c].shift(-24)
    return df