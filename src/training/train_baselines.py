from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

df = pd.read_csv("data/features.csv", index_col="timestamp_utc", parse_dates=True)
TARGETS = [c for c in df.columns if c.startswith("target_")]
FEATURES = [c for c in df.columns if not c.startswith("target_") and c != "wind_dir_deg"]
df = df.dropna(subset=TARGETS)

# Time-based split (never shuffled): the last 14 days are validation.
# A 24 h gap before them stops training targets from looking into the validation period.
split = df.index.max() - pd.Timedelta(days=14)
train = df[df.index <= split - pd.Timedelta(hours=24)]
val = df[df.index > split]
print("Train rows:", len(train), "| Validation rows:", len(val))
print("Validation period:", val.index.min(), "to", val.index.max())

MODELS = {
    "ridge": lambda: make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), Ridge(alpha=10.0)),
    "random_forest": lambda: make_pipeline(
        SimpleImputer(strategy="median"),
        RandomForestRegressor(n_estimators=150, max_depth=12, min_samples_leaf=3, n_jobs=-1, random_state=42),
    ),
}


def scores(y_true, y_pred):
    return {
        "RMSE": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "MAE": float(mean_absolute_error(y_true, y_pred)),
        "R2": float(r2_score(y_true, y_pred)),
    }


rows = []
for target in TARGETS:
    metric = target.replace("target_", "")
    y_tr, y_va = train[target], val[target]

    # Naive baseline: the value from 24 hours before the target time (= the value right now)
    rows.append({"metric": metric, "model": "naive_24h", **scores(y_va, val[metric])})

    for name, make in MODELS.items():
        model = make().fit(train[FEATURES], y_tr)
        rows.append({"metric": metric, "model": name, **scores(y_va, model.predict(val[FEATURES]))})
    print("done:", metric)

res = pd.DataFrame(rows)
Path("docs").mkdir(exist_ok=True)
res.to_csv("docs/model_results.csv", index=False)

print()
print("RMSE per model (lower is better):")
print(res.pivot(index="metric", columns="model", values="RMSE").round(3).to_string())
print()
print("R2 per model (higher is better):")
print(res.pivot(index="metric", columns="model", values="R2").round(3).to_string())