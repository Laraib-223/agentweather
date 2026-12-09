import numpy as np
import pandas as pd

from build_features import BASE_COLS, add_features, add_targets, impute, prepare


def self_test(raw):
    """Punch artificial gaps into the data and check the imputation fills and flags them."""
    t = raw.copy()
    col = t.columns.get_loc("temp_c")
    t.iloc[100:102, col] = np.nan   # 2-hour gap  (interpolated)
    t.iloc[200:210, col] = np.nan   # 10-hour gap (copied from 24h earlier)
    out = impute(prepare(t))
    filled = out["temp_c"].iloc[[100, 101, 200, 205, 209]].notna().all()
    flagged = (out["was_imputed"].iloc[[100, 101, 200, 205, 209]] == 1).all()
    print("Self-test | gaps filled:", bool(filled), "| gaps flagged:", bool(flagged))


raw = pd.read_csv("data/history.csv", index_col="timestamp_utc", parse_dates=True)[BASE_COLS]
print("Raw rows:", len(raw))
print("Missing before imputation:", int(raw.isna().sum().sum()))

self_test(raw)

df = impute(prepare(raw))
print("Missing after imputation:", int(df.drop(columns=["wind_dir_deg"]).isna().sum().sum()))
print("Rows flagged as imputed:", int(df["was_imputed"].sum()))

df = add_targets(add_features(df))
print("Total columns:", df.shape[1], "| rows:", len(df))
print("Rows without a target (forecast-only):", int(df["target_aqi"].isna().sum()))

df.to_csv("data/features.csv")
print("Saved data/features.csv")