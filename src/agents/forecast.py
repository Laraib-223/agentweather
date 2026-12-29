import json
import math
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch
from torch import nn

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from monitoring.ledger import get_project, log_forecasts  # noqa: E402

METRICS = ["aqi", "temp_c", "precip_mm", "rain_prob", "humidity", "uv_index",
           "wind_speed_ms", "wind_sin", "wind_cos"]
# No trained model beat "the current value" for rainfall, so that metric uses the naive forecast
NAIVE_METRICS = {"precip_mm"}
LIMITS = {"aqi": (0, 500), "precip_mm": (0, None), "rain_prob": (0, 100), "humidity": (0, 100),
          "uv_index": (0, None), "wind_speed_ms": (0, None), "wind_sin": (-1, 1), "wind_cos": (-1, 1)}
RAIN_PROB_CUTOFF = 20  # below this chance of rain, the forecast rain amount is set to zero


class Net(nn.Module):
    def __init__(self, n_in, n_out):
        super().__init__()
        self.lstm = nn.LSTM(n_in, 64, batch_first=True)
        self.head = nn.Linear(64, n_out)

    def forward(self, x):
        out, _ = self.lstm(x)
        return self.head(out[:, -1])


def clip(metric, v):
    lo, hi = LIMITS.get(metric, (None, None))
    if lo is not None:
        v = max(lo, v)
    if hi is not None:
        v = min(hi, v)
    return float(v)


def get_registered(mr, name):
    """Best model by validation RMSE; falls back to the newest version if that lookup fails."""
    try:
        m = mr.get_best_model(name, "rmse", "min")
        if m is not None:
            return m
    except Exception:
        pass
    return max(mr.get_models(name), key=lambda x: x.version)


def lstm_forecast(df, folder, metric):
    sc = json.load(open(next(folder.rglob("lstm_scaler.json"))))
    inputs, targets, window = sc["inputs"], sc["targets"], sc["window"]
    x = (df[inputs].tail(window).values - np.array(sc["x_mean"])) / np.array(sc["x_std"])
    x = np.nan_to_num(x).astype("float32")
    net = Net(len(inputs), len(targets))
    net.load_state_dict(torch.load(next(folder.rglob("lstm.pt")), map_location="cpu"))
    net.eval()
    with torch.no_grad():
        out = net(torch.tensor(x).unsqueeze(0)).numpy()[0]
    j = targets.index(f"target_{metric}")
    return float(out[j] * sc["y_std"][j] + sc["y_mean"][j])


def forecast_all(df, mr):
    features = [c for c in df.columns if not c.startswith("target_") and c != "wind_dir_deg"]
    t0 = df.index.max()  # the latest hour we have features for (UTC)
    last = df.loc[[t0]]
    made = pd.Timestamp.now(tz="UTC").floor("h")
    target_time = (t0 + pd.Timedelta(hours=24)).tz_localize("UTC")
    rows, values = [], {}

    for metric in METRICS:
        current = float(df.loc[t0, metric])
        model_name = "naive_24h"
        value = current
        if metric not in NAIVE_METRICS:
            try:
                folder = Path(get_registered(mr, f"weather_{metric}").download())
                if any(folder.rglob("lstm.pt")):
                    value, model_name = lstm_forecast(df, folder, metric), "lstm"
                else:
                    f = next(folder.rglob("*.joblib"))
                    value = float(joblib.load(f).predict(last[features])[0])
                    model_name = f.stem.replace(f"_{metric}", "")
            except Exception as e:
                print("MODEL FAILED:", metric, type(e).__name__, str(e)[:150], "-> using naive")
                value, model_name = current, "naive_fallback"
        value = clip(metric, value)
        values[metric] = value
        rows.append({"forecast_time": made, "target_time": target_time, "metric": metric,
                     "forecast": value, "model": model_name, "last_observed": current})

    # Consistency rule: no rain amount when the chance of rain is low
    if values["rain_prob"] < RAIN_PROB_CUTOFF:
        for r in rows:
            if r["metric"] == "precip_mm":
                r["forecast"] = 0.0
                r["model"] = "naive_24h+rain_prob_rule"
        values["precip_mm"] = 0.0

    # Wind direction is derived from the forecast sin and cos
    deg = math.degrees(math.atan2(values["wind_sin"], values["wind_cos"])) % 360
    rows.append({"forecast_time": made, "target_time": target_time, "metric": "wind_dir_deg",
                 "forecast": deg, "model": "derived", "last_observed": float(df.loc[t0, "wind_dir_deg"])})
    return rows


def forecast_node(state):
    project = get_project()
    mr = project.get_model_registry()
    df = pd.read_csv("data/features.csv", index_col="timestamp_utc", parse_dates=True)
    rows = forecast_all(df, mr)
    n = log_forecasts(project, rows)
    print(f"Logged {n} forecasts to the ledger")
    print(pd.DataFrame(rows)[["metric", "forecast", "last_observed", "model"]].round(3).to_string(index=False))
    plain = [{**r, "forecast_time": str(r["forecast_time"]), "target_time": str(r["target_time"])} for r in rows]
    return {"forecasts": plain}