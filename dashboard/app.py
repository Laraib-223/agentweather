import json
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "state"
DOCS = ROOT / "docs"
FIG = DOCS / "figures"

METRICS = [
    ("aqi", "AQI", ""),
    ("temp_c", "Temperature", "°C"),
    ("precip_mm", "Precipitation", "mm/h"),
    ("rain_prob", "Rain probability", "%"),
    ("humidity", "Humidity", "%"),
    ("uv_index", "UV index", ""),
    ("wind_speed_ms", "Wind speed", "m/s"),
    ("wind_dir_deg", "Wind direction", "°"),
]

st.set_page_config(page_title="AgentWeather: Rawalpindi", layout="wide")


@st.cache_data(ttl=300)
def read_json(path):
    try:
        return json.loads(Path(path).read_text())
    except Exception:
        return {}


@st.cache_data(ttl=300)
def read_csv(path):
    try:
        return pd.read_csv(path)
    except Exception:
        return pd.DataFrame()


def log(name):
    return read_csv(str(STATE / f"log_{name}.csv"))


fc = read_json(str(STATE / "latest_forecasts.json"))
st.title("AgentWeather: 24-hour forecast for Rawalpindi")
st.caption(f"Last agent run (UTC): {str(fc.get('updated', 'unknown'))[:19]} | "
           "Data: OpenWeather and Open-Meteo | All times are UTC")

tabs = st.tabs(["Forecast", "Weather report", "Agent activity", "EDA",
                "Explainability", "Drift", "Models"])

# 1. Forecast
with tabs[0]:
    rows = fc.get("forecasts", [])
    if not rows:
        st.info("No forecast available yet.")
    else:
        st.subheader(f"Forecast for {str(rows[0].get('target_time', ''))[:16]} UTC (24 hours ahead)")
        rec = {r["metric"]: r for r in rows}
        cols = st.columns(4)
        for i, (key, label, unit) in enumerate(METRICS):
            r = rec.get(key)
            if not r:
                continue
            delta = None if key == "wind_dir_deg" else f"{r['forecast'] - r['last_observed']:+.1f} vs now"
            with cols[i % 4]:
                st.metric(label, f"{r['forecast']:.1f} {unit}".strip(), delta, delta_color="off")
                st.caption(f"model: {r['model']}")
    led = log("forecast_ledger")
    if not led.empty:
        led["target_time"] = pd.to_datetime(led["target_time"], errors="coerce", utc=True)
        pick = st.selectbox("Forecast history from the ledger", [m[0] for m in METRICS])
        sub = led[led["metric"] == pick].dropna(subset=["target_time"]).sort_values("target_time")
        st.line_chart(sub.set_index("target_time")["forecast"])
        st.caption(f"{len(led)} forecasts in the ledger (latest {len(led)} kept for this page).")

# 2. Weather report
with tabs[1]:
    rep = read_json(str(STATE / "latest_report.json"))
    if rep:
        st.header(rep.get("headline", ""))
        st.write(rep.get("body", ""))
        st.caption(f"Written {str(rep.get('report_time', ''))[:19]} UTC by {rep.get('model', '')} "
                   f"(trigger: {rep.get('reason', '')})")
    else:
        st.info("No report yet.")
    hist = log("report_log")
    if not hist.empty:
        with st.expander("Earlier reports"):
            for _, r in hist.sort_values("report_time", ascending=False).iterrows():
                st.subheader(str(r.get("headline", "")))
                st.write(str(r.get("body", "")))
                st.caption(str(r.get("report_time", ""))[:19])

# 3. Agent activity
with tabs[2]:
    st.subheader("Current alerts")
    alerts = read_json(str(STATE / "latest_alerts.json")).get("alerts", [])
    if not alerts:
        st.success("No hazards forecast.")
    for a in alerts:
        box = {"severe": st.error, "warning": st.warning}.get(a.get("level"), st.info)
        box(f"**{a['label'].capitalize()}** ({a['level']}, {a['metric']} = {a['value']:.1f}), written by {a['model']}")
        st.markdown(f"- **Public:** {a['public']}\n- **Sensitive groups:** {a['sensitive']}\n"
                    f"- **Outdoor workers:** {a['outdoor_workers']}")
    ahist = log("alert_log")
    if not ahist.empty:
        with st.expander("Alert history"):
            st.dataframe(ahist.sort_values("alert_time", ascending=False))

    st.subheader("LLM calls")
    calls = log("agent_call_log")
    if calls.empty:
        st.info("No LLM calls logged yet.")
    else:
        ok = int((calls["status"] == "ok").sum())
        c1, c2, c3 = st.columns(3)
        c1.metric("Calls logged", len(calls))
        c2.metric("Succeeded", f"{ok} ({100 * ok / len(calls):.0f}%)")
        c3.metric("Median latency", f"{calls['latency_s'].median():.1f} s")
        st.bar_chart(calls["status"].value_counts())
        keep = [c for c in ["call_time", "agent", "model", "status", "latency_s", "fallback_used"] if c in calls.columns]
        st.dataframe(calls.sort_values("call_time", ascending=False)[keep])

    st.subheader("Failed agent calls")
    fails = log("failure_log")
    if fails.empty:
        st.success("No failed calls logged.")
    else:
        st.dataframe(fails.sort_values("call_time", ascending=False))

# 4. EDA
with tabs[3]:
    summ = read_csv(str(FIG / "eda_summary.csv"))
    if not summ.empty:
        st.subheader("Summary statistics (90 days of hourly data)")
        st.dataframe(summ)
    for p in sorted(FIG.glob("eda_*.png")):
        st.image(str(p), caption=p.stem)

# 5. Explainability
with tabs[4]:
    st.write("SHAP explains the Random Forest models; LIME explains the Ridge model for AQI.")
    for p in sorted(FIG.glob("shap_*.png")) + sorted(FIG.glob("lime_*.png")):
        st.image(str(p), caption=p.stem)
    if not list(FIG.glob("shap_*.png")):
        st.info("Explainability figures have not been generated yet.")

# 6. Drift
with tabs[5]:
    d = read_json(str(STATE / "latest_drift.json"))
    if d:
        st.write(f"Last check: {str(d.get('checked', ''))[:19]} UTC | action: **{d.get('action', '')}**")
        res = pd.DataFrame(d.get("results", []))
        if not res.empty:
            keep = [c for c in ["metric", "drift_type", "score", "threshold", "drifted", "note"] if c in res.columns]
            st.dataframe(res[keep])
    else:
        st.info("No drift check has run yet.")
    st.subheader("Drift events")
    ev = log("drift_log")
    if ev.empty:
        st.info("No drift events logged.")
    else:
        st.dataframe(ev.sort_values("event_time", ascending=False))

# 7. Models
with tabs[6]:
    mc = read_csv(str(DOCS / "model_comparison.csv"))
    if not mc.empty:
        sub = mc[mc["subset"] == "all_hourly"]
        st.subheader("Validation RMSE on all hours (lower is better)")
        st.dataframe(sub.pivot(index="metric", columns="model", values="RMSE").round(3))
        st.subheader("Validation R2 (higher is better)")
        st.dataframe(sub.pivot(index="metric", columns="model", values="R2").round(3))
    best = read_json(str(DOCS / "best_models.json"))
    if best:
        st.subheader("Registered model per metric")
        st.dataframe(pd.DataFrame(best).T)