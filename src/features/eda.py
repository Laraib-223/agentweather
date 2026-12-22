from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

OUT = Path("docs/figures")
OUT.mkdir(parents=True, exist_ok=True)

df = pd.read_csv("data/features.csv", index_col="timestamp_utc", parse_dates=True)

METRICS = {
    "aqi": "AQI",
    "temp_c": "Temperature (C)",
    "precip_mm": "Precipitation (mm)",
    "rain_prob": "Rain probability (%)",
    "humidity": "Humidity (%)",
    "uv_index": "UV index",
    "wind_speed_ms": "Wind speed (m/s)",
    "wind_dir_deg": "Wind direction (deg)",
}

# 1. Summary table and missingness
summary = df[list(METRICS)].describe().T
summary["missing"] = df[list(METRICS)].isna().sum()
summary.to_csv(OUT / "eda_summary.csv")
print(summary.round(2).to_string())

# 2. Per metric: distribution, average day (UTC hours), autocorrelation
for col, label in METRICS.items():
    fig, ax = plt.subplots(1, 3, figsize=(15, 4))
    ax[0].hist(df[col].dropna(), bins=40)
    ax[0].set_title(f"{label}: distribution")
    df.groupby(df.index.hour)[col].mean().plot(ax=ax[1], marker="o")
    ax[1].set_title(f"{label}: average by hour (UTC)")
    ax[1].set_xlabel("hour")
    lags = range(1, 73)
    ax[2].bar(list(lags), [df[col].autocorr(l) for l in lags])
    ax[2].set_title(f"{label}: autocorrelation (1-72 h)")
    ax[2].set_xlabel("lag (hours)")
    fig.tight_layout()
    fig.savefig(OUT / f"eda_{col}.png", dpi=110)
    plt.close(fig)

# 3. Time series of the last 30 days
fig, axes = plt.subplots(len(METRICS), 1, figsize=(12, 2.2 * len(METRICS)), sharex=True)
recent = df.index.max() - pd.Timedelta(days=30)
for ax, (col, label) in zip(axes, METRICS.items()):
    df.loc[df.index > recent, col].plot(ax=ax)
    ax.set_ylabel(label, fontsize=8)
fig.tight_layout()
fig.savefig(OUT / "eda_last_30_days.png", dpi=100)
plt.close(fig)

# 4. Correlation heatmap
corr = df[list(METRICS)].corr()
fig, ax = plt.subplots(figsize=(8, 7))
im = ax.imshow(corr, vmin=-1, vmax=1, cmap="coolwarm")
ax.set_xticks(range(len(corr)))
ax.set_yticks(range(len(corr)))
ax.set_xticklabels(corr.columns, rotation=45, ha="right")
ax.set_yticklabels(corr.columns)
fig.colorbar(im)
ax.set_title("Correlation between metrics")
fig.tight_layout()
fig.savefig(OUT / "eda_correlation.png", dpi=110)
print("Saved figures to", OUT)