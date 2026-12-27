import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from scipy import stats

from monitoring.ledger import get_project

STATE_DIR = Path("state")
DRIFT_STATE = STATE_DIR / "drift_state.json"
METRICS = ["aqi", "temp_c", "precip_mm", "rain_prob", "humidity", "uv_index",
           "wind_speed_ms", "wind_sin", "wind_cos"]
PSI_THRESHOLD = 0.25          # data drift: PSI at or above this
MODEL_RATIO_THRESHOLD = 1.5   # model drift: recent RMSE / validation RMSE at or above this
MIN_PAIRS = 12                # matched forecasts needed before judging model drift
CHECK_EVERY_HOURS = 6
COOLDOWN_HOURS = 24           # at most one retrain trigger per day
DATA_DRIFT_MIN_METRICS = 3    # data drift in this many metrics triggers a retrain


def load_state():
    try:
        return json.loads(DRIFT_STATE.read_text())
    except Exception:
        return {}


def hours_since(ts, now):
    if not ts:
        return float("inf")
    return (now - pd.Timestamp(ts).to_pydatetime()).total_seconds() / 3600


def psi(train, live, bins=10):
    """Population Stability Index of live data against training data (quantile bins)."""
    edges = np.unique(np.quantile(train, np.linspace(0, 1, bins + 1)))
    if len(edges) < 3:
        return 0.0
    inner = edges[1:-1]
    a = np.bincount(np.searchsorted(inner, train, side="right"), minlength=len(edges) - 1) / len(train)
    b = np.bincount(np.searchsorted(inner, live, side="right"), minlength=len(edges) - 1) / len(live)
    a, b = np.clip(a, 1e-4, None), np.clip(b, 1e-4, None)
    return float(np.sum((b - a) * np.log(b / a)))


def data_drift(df):
    latest = df.index.max()
    train = df[df.index <= latest - pd.Timedelta(days=15)]
    live = df[df.index > latest - pd.Timedelta(days=7)]
    out = []
    for m in METRICS:
        a, b = train[m].dropna().values, live[m].dropna().values
        score = psi(a, b)
        ks = stats.ks_2samp(a, b)
        out.append({"metric": m, "drift_type": "data", "score": score, "threshold": PSI_THRESHOLD,
                    "ks_stat": float(ks.statistic), "ks_p": float(ks.pvalue),
                    "drifted": bool(score >= PSI_THRESHOLD), "note": ""})
    return out


def model_drift(project, df):
    best = json.load(open("docs/best_models.json"))
    try:
        led = project.get_feature_store().get_feature_group("forecast_ledger", version=1).read()
    except Exception as e:
        return [], f"ledger read failed: {type(e).__name__} {str(e)[:120]}"
    led["target_time"] = pd.to_datetime(led["target_time"], utc=True).dt.tz_localize(None)
    led["forecast_time"] = pd.to_datetime(led["forecast_time"], utc=True)
    led = led.sort_values("forecast_time").drop_duplicates(["metric", "target_time"], keep="last")
    latest = df.index.max()
    out = []
    for m in METRICS:
        info = best.get(m)
        sub = led[(led["metric"] == m) & (led["target_time"] > latest - pd.Timedelta(days=7))
                  & (led["target_time"] <= latest)]
        actual = df[m].reindex(pd.DatetimeIndex(sub["target_time"])).values
        pred = sub["forecast"].values
        ok = ~np.isnan(actual)
        n = int(ok.sum())
        row = {"metric": m, "drift_type": "model", "score": None, "threshold": MODEL_RATIO_THRESHOLD,
               "n_pairs": n, "drifted": False, "note": ""}
        if info is None or n < MIN_PAIRS:
            row["note"] = f"not enough matched forecasts ({n} of {MIN_PAIRS})"
        else:
            recent = float(np.sqrt(np.mean((actual[ok] - pred[ok]) ** 2)))
            val = info["naive_rmse"] if m == "precip_mm" else info["rmse"]  # precip uses the naive forecast
            row.update({"recent_rmse": recent, "validation_rmse": float(val),
                        "score": float(recent / val) if val > 0 else None})
            row["drifted"] = bool(row["score"] is not None and row["score"] >= MODEL_RATIO_THRESHOLD)
        out.append(row)
    return out, ""


def github_post(path, payload):
    token, repo = os.getenv("GH_TOKEN"), os.getenv("GITHUB_REPOSITORY")
    if not token or not repo:
        return False, "no GH_TOKEN or GITHUB_REPOSITORY"
    try:
        r = requests.post(f"https://api.github.com/repos/{repo}{path}",
                          headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
                          json=payload, timeout=20)
        return r.status_code in (200, 201, 204), f"HTTP {r.status_code} {r.text[:150]}"
    except requests.exceptions.RequestException as e:
        return False, type(e).__name__


def drift_node(state):
    now = datetime.now(timezone.utc)
    ds = load_state()
    force = os.getenv("DRIFT_FORCE") == "1"
    if not force and hours_since(ds.get("last_check"), now) < CHECK_EVERY_HOURS:
        print("Drift Agent: skipped (last check was less than 6 hours ago)")
        return {}

    df = pd.read_csv("data/features.csv", index_col="timestamp_utc", parse_dates=True)
    project = get_project()
    results = data_drift(df)
    mres, note = model_drift(project, df)
    results += mres
    drifted = [r for r in results if r["drifted"]]
    data_n = sum(1 for r in drifted if r["drift_type"] == "data")
    model_n = sum(1 for r in drifted if r["drift_type"] == "model")

    should_retrain = model_n >= 1 or data_n >= DATA_DRIFT_MIN_METRICS
    cooldown_ok = hours_since(ds.get("last_retrain"), now) >= COOLDOWN_HOURS
    action = "logged_only"
    if should_retrain and not cooldown_ok:
        action = "cooldown_active"
    elif should_retrain:
        ok, msg = github_post("/dispatches", {"event_type": "drift-detected"})
        action = "retrain_triggered" if ok else f"retrain_dispatch_failed ({msg})"
        body = "\n".join(f"- {r['drift_type']} drift in {r['metric']}: score {r['score']:.3f} "
                         f"(threshold {r['threshold']})" for r in drifted)
        github_post("/issues", {"title": f"Drift detected ({data_n} data, {model_n} model)",
                                "body": f"The Drift Agent found drift at {now:%Y-%m-%d %H:%M} UTC.\n\n{body}\n\n"
                                        f"Action: {action}"})
        if ok:
            ds["last_retrain"] = now.isoformat()

    print(f"Drift Agent: data drift in {data_n} metric(s), model drift in {model_n} metric(s) | action: {action}")
    if note:
        print("  model drift skipped:", note)
    for r in results:
        score = "n/a" if r["score"] is None else f"{r['score']:.3f}"
        extra = f" ({r['note']})" if r["note"] else ""
        print(f"  {r['drift_type']:5s} {r['metric']:14s} score {score:>7s} threshold {r['threshold']} "
              f"{'DRIFT' if r['drifted'] else 'ok'}{extra}")

    if drifted:
        events = pd.DataFrame([{"drift_id": uuid.uuid4().hex, "event_time": now, "metric": r["metric"],
                                "drift_type": r["drift_type"], "score": float(r["score"]),
                                "threshold": float(r["threshold"]), "action": action} for r in drifted])
        events["event_time"] = pd.to_datetime(events["event_time"], utc=True)
        fg = project.get_feature_store().get_or_create_feature_group(
            name="drift_log", version=1,
            description="Drift events: time, metric, drift type, score, threshold and action taken",
            primary_key=["drift_id"], event_time="event_time", online_enabled=False)
        fg.insert(events, write_options={"wait_for_job": False})

    STATE_DIR.mkdir(exist_ok=True)
    ds["last_check"] = now.isoformat()
    DRIFT_STATE.write_text(json.dumps(ds, indent=2))
    (STATE_DIR / "latest_drift.json").write_text(json.dumps(
        {"checked": now.isoformat(), "action": action, "model_drift_note": note, "results": results}, indent=2))
    return {}