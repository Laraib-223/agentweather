import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX

warnings.filterwarnings("ignore")

df = pd.read_csv("data/features.csv", index_col="timestamp_utc", parse_dates=True)
METRICS = [c.replace("target_", "") for c in df.columns if c.startswith("target_")]

# Same time-based split as the other models: the last 14 days are validation
split = df.index.max() - pd.Timedelta(days=14)
train_end = split - pd.Timedelta(hours=24)
last = df.index.max()
# Forecast origins every 6 hours; each forecast looks 24 hours ahead
origins = [t for t in df.index if t > split and t + pd.Timedelta(hours=24) <= last][::6]
print("Forecast origins:", len(origins))


def scores(y, p):
    y, p = np.asarray(y, float), np.asarray(p, float)
    rmse = float(np.sqrt(np.mean((y - p) ** 2)))
    mae = float(np.mean(np.abs(y - p)))
    r2 = float(1 - np.sum((y - p) ** 2) / np.sum((y - y.mean()) ** 2))
    return {"RMSE": rmse, "MAE": mae, "R2": r2}


rows = []
for m in METRICS:
    s = df[m].astype(float).asfreq("h")
    try:
        res = SARIMAX(
            s[:train_end], order=(1, 0, 1), seasonal_order=(1, 0, 1, 24),
            enforce_stationarity=False, enforce_invertibility=False,
        ).fit(disp=False, maxiter=50)
        truth, pred, naive = [], [], []
        for t in origins:
            r = res.apply(s[:t], refit=False)
            pred.append(float(r.forecast(24).iloc[-1]))
            truth.append(float(s[t + pd.Timedelta(hours=24)]))
            naive.append(float(s[t]))
        rows.append({"metric": m, "model": "sarimax", **scores(truth, pred)})
        rows.append({"metric": m, "model": "naive_same_points", **scores(truth, naive)})
        print("done:", m)
    except Exception as e:
        print("FAILED:", m, type(e).__name__, str(e)[:120])

res_df = pd.DataFrame(rows)
Path("docs").mkdir(exist_ok=True)
res_df.to_csv("docs/model_results_sarimax.csv", index=False)
print()
print("SARIMAX vs naive (RMSE, lower is better):")
print(res_df.pivot(index="metric", columns="model", values="RMSE").round(3).to_string())
print()
print("R2:")
print(res_df.pivot(index="metric", columns="model", values="R2").round(3).to_string())