from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from lime.lime_tabular import LimeTabularExplainer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

OUT = Path("docs/figures")
OUT.mkdir(parents=True, exist_ok=True)

df = pd.read_csv("data/features.csv", index_col="timestamp_utc", parse_dates=True)
TARGETS = [c for c in df.columns if c.startswith("target_")]
FEATURES = [c for c in df.columns if not c.startswith("target_") and c != "wind_dir_deg"]
df = df.dropna(subset=TARGETS)

split = df.index.max() - pd.Timedelta(days=14)
train = df[df.index <= split - pd.Timedelta(hours=24)]
val = df[df.index > split]

imp = SimpleImputer(strategy="median").fit(train[FEATURES])
Xtr = pd.DataFrame(imp.transform(train[FEATURES]), columns=FEATURES, index=train.index)
Xva = pd.DataFrame(imp.transform(val[FEATURES]), columns=FEATURES, index=val.index)

for metric in ["aqi", "wind_speed_ms", "temp_c"]:
    rf = RandomForestRegressor(n_estimators=100, max_depth=12, min_samples_leaf=3,
                               n_jobs=-1, random_state=42).fit(Xtr, train[f"target_{metric}"])
    sample = Xva.sample(min(200, len(Xva)), random_state=0)
    sv = shap.TreeExplainer(rf).shap_values(sample)
    plt.figure()
    shap.summary_plot(sv, sample, show=False, max_display=12)
    plt.title(f"SHAP: Random Forest, {metric} 24 h ahead")
    plt.savefig(OUT / f"shap_{metric}.png", dpi=110, bbox_inches="tight")
    plt.close()
    pd.DataFrame({"feature": FEATURES, "mean_abs_shap": np.abs(sv).mean(axis=0)}) \
        .sort_values("mean_abs_shap", ascending=False).to_csv(OUT / f"shap_{metric}.csv", index=False)
    print("saved SHAP for", metric)

# LIME for one validation hour, using Ridge on AQI
ridge = make_pipeline(StandardScaler(), Ridge(alpha=10.0)).fit(Xtr.values, train["target_aqi"])
lime = LimeTabularExplainer(Xtr.values, feature_names=FEATURES, mode="regression", random_state=0)
exp = lime.explain_instance(Xva.values[-1], ridge.predict, num_features=10)
fig = exp.as_pyplot_figure()
fig.suptitle("LIME: Ridge, AQI 24 h ahead (latest validation hour)")
fig.savefig(OUT / "lime_aqi.png", dpi=110, bbox_inches="tight")
print("saved LIME for aqi")