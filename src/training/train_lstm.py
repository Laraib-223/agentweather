import random
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch import nn

torch.manual_seed(42)
np.random.seed(42)
random.seed(42)

df = pd.read_csv("data/features.csv", index_col="timestamp_utc", parse_dates=True)
TARGETS = [c for c in df.columns if c.startswith("target_")]
INPUTS = ["temp_c", "humidity", "wind_speed_ms", "wind_sin", "wind_cos", "precip_mm",
          "rain_prob", "uv_index", "pm2_5", "pm10", "aqi",
          "hour_sin", "hour_cos", "month_sin", "month_cos"]
WINDOW = 48  # the model sees the last 48 hours

# Same time-based split as the other models: the last 14 days are validation
split = df.index.max() - pd.Timedelta(days=14)
train_end = split - pd.Timedelta(hours=24)

# Scaling statistics come from training rows only
tr = df[df.index <= train_end]
x_mean, x_std = tr[INPUTS].mean(), tr[INPUTS].std().replace(0, 1)
y_mean, y_std = tr[TARGETS].mean(), tr[TARGETS].std().replace(0, 1)

X_all = ((df[INPUTS] - x_mean) / x_std).fillna(0).values.astype("float32")
Y_all = ((df[TARGETS] - y_mean) / y_std).values.astype("float32")

pos = np.arange(len(df))
ok = (~np.isnan(Y_all).any(axis=1)) & (pos >= WINDOW - 1)
train_pos = pos[ok & (df.index <= train_end)]
val_pos = pos[ok & (df.index > split)]
print("Train windows:", len(train_pos), "| Validation windows:", len(val_pos))


def make(p):
    xs = np.stack([X_all[i - WINDOW + 1:i + 1] for i in p])
    return torch.tensor(xs), torch.tensor(Y_all[p])


Xtr, Ytr = make(train_pos)
Xva, Yva = make(val_pos)


class Net(nn.Module):
    def __init__(self):
        super().__init__()
        self.lstm = nn.LSTM(len(INPUTS), 64, batch_first=True)
        self.head = nn.Linear(64, len(TARGETS))

    def forward(self, x):
        out, _ = self.lstm(x)
        return self.head(out[:, -1])


model = Net()
opt = torch.optim.Adam(model.parameters(), lr=1e-3)
loss_fn = nn.MSELoss()

for epoch in range(30):
    model.train()
    perm = torch.randperm(len(Xtr))
    for i in range(0, len(perm), 64):
        b = perm[i:i + 64]
        opt.zero_grad()
        loss = loss_fn(model(Xtr[b]), Ytr[b])
        loss.backward()
        opt.step()
    if (epoch + 1) % 5 == 0:
        model.eval()
        with torch.no_grad():
            print(f"epoch {epoch + 1} | train loss {loss.item():.3f} | validation loss {loss_fn(model(Xva), Yva).item():.3f}")

model.eval()
with torch.no_grad():
    pred = model(Xva).numpy() * y_std.values + y_mean.values
truth = df[TARGETS].values[val_pos]


def scores(y, p):
    rmse = float(np.sqrt(np.mean((y - p) ** 2)))
    mae = float(np.mean(np.abs(y - p)))
    r2 = float(1 - np.sum((y - p) ** 2) / np.sum((y - y.mean()) ** 2))
    return {"RMSE": rmse, "MAE": mae, "R2": r2}


rows = []
for j, target in enumerate(TARGETS):
    m = target.replace("target_", "")
    naive = df[m].values[val_pos]  # value from 24 h before the target time
    rows.append({"metric": m, "model": "naive_24h", **scores(truth[:, j], naive)})
    rows.append({"metric": m, "model": "lstm", **scores(truth[:, j], pred[:, j])})

res = pd.DataFrame(rows)
Path("docs").mkdir(exist_ok=True)
res.to_csv("docs/model_results_lstm.csv", index=False)
Path("models").mkdir(exist_ok=True)
torch.save(model.state_dict(), "models/lstm.pt")

print()
print("LSTM vs naive (RMSE, lower is better):")
print(res.pivot(index="metric", columns="model", values="RMSE").round(3).to_string())
print()
print("R2:")
print(res.pivot(index="metric", columns="model", values="R2").round(3).to_string())