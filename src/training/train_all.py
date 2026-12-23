import json
import random
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from statsmodels.tsa.statespace.sarimax import SARIMAX
from torch import nn

warnings.filterwarnings("ignore")
torch.manual_seed(42)
np.random.seed(42)
random.seed(42)

df = pd.read_csv("data/features.csv", index_col="timestamp_utc", parse_dates=True)
TARGETS = [c for c in df.columns if c.startswith("target_")]
METRICS = [t.replace("target_", "") for t in TARGETS]
FEATURES = [c for c in df.columns if not c.startswith("target_") and c != "wind_dir_deg"]
INPUTS = ["temp_c", "humidity", "wind_speed_ms", "wind_sin", "wind_cos", "precip_mm",
          "rain_prob", "uv_index", "pm2_5", "pm10", "aqi",
          "hour_sin", "hour_cos", "month_sin", "month_cos"]
WINDOW = 48

# Time-based split: the last 14 days are validation, with a 24 h gap before them
split = df.index.max() - pd.Timedelta(days=14)
train_end = split - pd.Timedelta(hours=24)
train = df[df.index <= train_end].dropna(subset=TARGETS)
val = df[df.index > split].dropna(subset=TARGETS)
origins = val.index[::6]  # common forecast points (every 6 hours) used for SARIMAX
common = np.zeros(len(val), dtype=bool)
common[::6] = True
print("Train rows:", len(train), "| Validation rows:", len(val), "| Common points:", int(common.sum()))

Path("models").mkdir(exist_ok=True)
preds = {}

# 1. Naive baseline: the value from 24 hours before the target time
preds["naive_24h"] = val[METRICS].values

# 2. Ridge and Random Forest (one model per target)
MAKERS = {
    "ridge": lambda: make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), Ridge(alpha=10.0)),
    "random_forest": lambda: make_pipeline(
        SimpleImputer(strategy="median"),
        RandomForestRegressor(n_estimators=150, max_depth=12, min_samples_leaf=3, n_jobs=-1, random_state=42),
    ),
}
for name, make in MAKERS.items():
    out = np.zeros((len(val), len(TARGETS)))
    for j, (t, m) in enumerate(zip(TARGETS, METRICS)):
        mdl = make().fit(train[FEATURES], train[t])
        out[:, j] = mdl.predict(val[FEATURES])
        joblib.dump(mdl, f"models/{name}_{m}.joblib", compress=3)
    preds[name] = out
    print("done:", name)

# 3. LSTM (one multi-output model, 48 hour window)
x_mean, x_std = train[INPUTS].mean(), train[INPUTS].std().replace(0, 1)
y_mean, y_std = train[TARGETS].mean(), train[TARGETS].std().replace(0, 1)
X_all = ((df[INPUTS] - x_mean) / x_std).fillna(0).values.astype("float32")
Y_all = ((df[TARGETS] - y_mean) / y_std).values.astype("float32")
tp = df.index.get_indexer(train.index)
tp = tp[tp >= WINDOW - 1]
vp = df.index.get_indexer(val.index)


def make_windows(p):
    return torch.tensor(np.stack([X_all[i - WINDOW + 1:i + 1] for i in p])), torch.tensor(Y_all[p])


Xtr, Ytr = make_windows(tp)
Xva, Yva = make_windows(vp)


class Net(nn.Module):
    def __init__(self):
        super().__init__()
        self.lstm = nn.LSTM(len(INPUTS), 64, batch_first=True)
        self.head = nn.Linear(64, len(TARGETS))

    def forward(self, x):
        out, _ = self.lstm(x)
        return self.head(out[:, -1])


net = Net()
opt = torch.optim.Adam(net.parameters(), lr=1e-3)
loss_fn = nn.MSELoss()
for epoch in range(30):
    net.train()
    perm = torch.randperm(len(Xtr))
    for i in range(0, len(perm), 64):
        b = perm[i:i + 64]
        opt.zero_grad()
        loss_fn(net(Xtr[b]), Ytr[b]).backward()
        opt.step()
net.eval()
with torch.no_grad():
    preds["lstm"] = net(Xva).numpy() * y_std.values + y_mean.values
torch.save(net.state_dict(), "models/lstm.pt")
json.dump({"inputs": INPUTS, "targets": TARGETS, "window": WINDOW,
           "x_mean": x_mean.tolist(), "x_std": x_std.tolist(),
           "y_mean": y_mean.tolist(), "y_std": y_std.tolist()},
          open("models/lstm_scaler.json", "w"))
print("done: lstm")

# 4. SARIMAX (slow, so it only forecasts at the common points)
sar = np.full((len(val), len(TARGETS)), np.nan)
row_of = {t: i for i, t in enumerate(val.index)}
for j, m in enumerate(METRICS):
    s = df[m].astype(float).asfreq("h")
    try:
        fit = SARIMAX(s[:train_end], order=(1, 0, 1), seasonal_order=(1, 0, 1, 24),
                      enforce_stationarity=False, enforce_invertibility=False).fit(disp=False, maxiter=50)
        for t in origins:
            sar[row_of[t], j] = float(fit.apply(s[:t], refit=False).forecast(24).iloc[-1])
        print("done: sarimax", m)
    except Exception as e:
        print("FAILED: sarimax", m, type(e).__name__, str(e)[:100])
preds["sarimax"] = sar


# Scoring on identical points
def scores(y, p):
    return {"RMSE": float(np.sqrt(np.mean((y - p) ** 2))),
            "MAE": float(np.mean(np.abs(y - p))),
            "R2": float(1 - np.sum((y - p) ** 2) / np.sum((y - y.mean()) ** 2))}


rows = []
for model, P in preds.items():
    for j, m in enumerate(METRICS):
        for subset, mask in (("common_points", common), ("all_hourly", np.ones(len(val), dtype=bool))):
            y = val[TARGETS[j]].values[mask]
            p = P[mask, j]
            if np.isnan(p).any():
                continue
            rows.append({"metric": m, "model": model, "subset": subset, **scores(y, p)})

res = pd.DataFrame(rows)
Path("docs").mkdir(exist_ok=True)
res.to_csv("docs/model_comparison.csv", index=False)

for subset in ("common_points", "all_hourly"):
    sub = res[res.subset == subset]
    print()
    print(f"RMSE on {subset} (lower is better):")
    print(sub.pivot(index="metric", columns="model", values="RMSE").round(3).to_string())
    print(f"R2 on {subset} (higher is better):")
    print(sub.pivot(index="metric", columns="model", values="R2").round(3).to_string())

# Best deployable model per metric (Ridge, Random Forest or LSTM), judged on the common points
rmse = res[res.subset == "common_points"].pivot(index="metric", columns="model", values="RMSE")
best = {}
for m in METRICS:
    cand = rmse.loc[m, ["ridge", "random_forest", "lstm"]]
    best[m] = {"model": cand.idxmin(), "rmse": float(cand.min()),
               "naive_rmse": float(rmse.loc[m, "naive_24h"]),
               "beats_naive": bool(cand.min() < rmse.loc[m, "naive_24h"]),
               "best_overall": rmse.loc[m].idxmin()}
json.dump(best, open("docs/best_models.json", "w"), indent=2)
print()
print("Best deployable model per metric:")
for m, b in best.items():
    print(f"  {m}: {b['model']} (rmse {b['rmse']:.3f} vs naive {b['naive_rmse']:.3f}, best overall: {b['best_overall']})")