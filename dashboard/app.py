import html
import json
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "state"
DOCS = ROOT / "docs"
FIG = DOCS / "figures"

st.set_page_config(page_title="AgentWeather | Rawalpindi", page_icon="🌤️", layout="wide")

CSS = """
<style>
.block-container {padding-top: 1.4rem; max-width: 1200px;}
.hero {background: linear-gradient(120deg, #0f4c81 0%, #2a7fbf 55%, #5bb4e5 100%);
       color: white; padding: 26px 30px; border-radius: 18px; margin-bottom: 18px;}
.hero h1 {margin: 0; font-size: 2rem; color: white; padding: 0;}
.hero p {margin: 6px 0 0 0; opacity: .92; font-size: .95rem;}
.card {background: #ffffff; border: 1px solid #dfe6ef; border-radius: 14px; padding: 16px 18px;
       box-shadow: 0 1px 3px rgba(16, 24, 40, .06); margin-bottom: 14px;}
.card .label {font-size: .78rem; text-transform: uppercase; letter-spacing: .07em; color: #667085;}
.card .value {font-size: 1.9rem; font-weight: 700; color: #101828; line-height: 1.25;}
.card .sub {font-size: .82rem; color: #667085;}
.pill {display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: .75rem;
       font-weight: 600; color: white; margin-top: 4px;}
.alert {border-left: 6px solid; border-radius: 10px; padding: 12px 16px; margin-bottom: 10px;
        background: #ffffff; border-top: 1px solid #dfe6ef; border-right: 1px solid #dfe6ef;
        border-bottom: 1px solid #dfe6ef;}
.alert .title {font-weight: 700; font-size: 1rem;}
.alert .meta {font-size: .8rem; color: #667085; margin-bottom: 6px;}
.report {background: #ffffff; border: 1px solid #dfe6ef; border-radius: 16px; padding: 24px 28px;
         box-shadow: 0 1px 3px rgba(16, 24, 40, .06);}
.report h2 {margin-top: 0; color: #0f4c81;}
.footer {text-align: center; color: #98a2b3; font-size: .8rem; margin-top: 30px;}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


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


def pkt(ts):
    try:
        t = pd.to_datetime(ts, utc=True) + pd.Timedelta(hours=5)
        return t.strftime("%a %d %b, %H:%M") + " PKT"
    except Exception:
        return str(ts)[:16]


def compass(deg):
    names = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    return names[int((deg + 22.5) // 45) % 8]


def aqi_band(v):
    for limit, name, color in [(50, "Good", "#2e9e5b"), (100, "Moderate", "#d4a017"),
                               (150, "Unhealthy for sensitive groups", "#ee7d1a"),
                               (200, "Unhealthy", "#d92d20"), (300, "Very unhealthy", "#7a3fb0")]:
        if v <= limit:
            return name, color
    return "Hazardous", "#7a1b2d"


def uv_band(v):
    for limit, name, color in [(2.9, "Low", "#2e9e5b"), (5.9, "Moderate", "#d4a017"),
                               (7.9, "High", "#ee7d1a"), (10.9, "Very high", "#d92d20")]:
        if v <= limit:
            return name, color
    return "Extreme", "#7a3fb0"


def card(label, value, sub="", pill=None):
    badge = f'<div class="pill" style="background:{pill[1]}">{html.escape(pill[0])}</div>' if pill else ""
    return (f'<div class="card"><div class="label">{html.escape(label)}</div>'
            f'<div class="value">{html.escape(value)}</div>'
            f'<div class="sub">{html.escape(sub)}</div>{badge}</div>')


def change(r, unit=""):
    d = r["forecast"] - r["last_observed"]
    arrow = "▲" if d > 0.05 else ("▼" if d < -0.05 else "▶")
    return f"{arrow} {d:+.1f}{unit} vs now"


# ---------- header ----------
fc = read_json(str(STATE / "latest_forecasts.json"))
rows = fc.get("forecasts", [])
rec = {r["metric"]: r for r in rows}
target = pkt(rows[0]["target_time"]) if rows else "unknown"
st.markdown(
    f'<div class="hero"><h1>🌤️ AgentWeather</h1>'
    f'<p>24-hour weather and air quality forecast for Rawalpindi, Pakistan</p>'
    f'<p>Forecast for {html.escape(target)} &nbsp;|&nbsp; last agent run {html.escape(pkt(fc.get("updated", "")))}</p></div>',
    unsafe_allow_html=True)

tabs = st.tabs(["🌡️ Forecast", "📰 Weather report", "🤖 Agent activity", "📊 EDA",
                "🔍 Explainability", "📈 Drift", "🏆 Models"])

# ---------- forecast ----------
with tabs[0]:
    if not rec:
        st.info("No forecast available yet.")
    else:
        a = rec["aqi"]
        band = aqi_band(a["forecast"])
        uv = rec["uv_index"]
        wd = rec["wind_dir_deg"]
        items = [
            card("Air quality (AQI)", f"{a['forecast']:.0f}", change(a), band),
            card("Temperature", f"{rec['temp_c']['forecast']:.1f} °C", change(rec["temp_c"], " °C")),
            card("Humidity", f"{rec['humidity']['forecast']:.0f} %", change(rec["humidity"], " %")),
            card("Chance of rain", f"{rec['rain_prob']['forecast']:.0f} %", change(rec["rain_prob"], " %")),
            card("Rain amount", f"{rec['precip_mm']['forecast']:.1f} mm/h", "same as now (no model beat this rule)"),
            card("UV index", f"{uv['forecast']:.1f}", change(uv), uv_band(uv["forecast"])),
            card("Wind speed", f"{rec['wind_speed_ms']['forecast']:.1f} m/s", change(rec["wind_speed_ms"], " m/s")),
            card("Wind direction", f"{wd['forecast']:.0f}° {compass(wd['forecast'])}", f"now {wd['last_observed']:.0f}° {compass(wd['last_observed'])}"),
        ]
        for start in (0, 4):
            cols = st.columns(4)
            for col, item in zip(cols, items[start:start + 4]):
                col.markdown(item, unsafe_allow_html=True)
        used = ", ".join(f"{m}: {r['model']}" for m, r in rec.items() if m != "wind_dir_deg")
        st.caption("Models used: " + used)

    led = log("forecast_ledger")
    if not led.empty:
        st.subheader("Forecast history (from the Forecast Ledger)")
        led["target_time"] = pd.to_datetime(led["target_time"], errors="coerce", utc=True)
        pick = st.selectbox("Metric", ["aqi", "temp_c", "precip_mm", "rain_prob", "humidity",
                                       "uv_index", "wind_speed_ms", "wind_dir_deg"])
        sub = led[led["metric"] == pick].dropna(subset=["target_time"]).sort_values("target_time")
        st.area_chart(sub.set_index("target_time")["forecast"], color="#2a7fbf")
        st.caption(f"{len(led)} recent forecasts kept for this page.")

# ---------- report ----------
with tabs[1]:
    rep = read_json(str(STATE / "latest_report.json"))
    if rep:
        body = "".join(f"<p>{html.escape(p)}</p>" for p in str(rep.get("body", "")).split("\n") if p.strip())
        st.markdown(
            f'<div class="report"><h2>{html.escape(str(rep.get("headline", "")))}</h2>{body}'
            f'<div class="sub" style="color:#667085;font-size:.82rem">Written {html.escape(pkt(rep.get("report_time", "")))} '
            f'by {html.escape(str(rep.get("model", "")))} (trigger: {html.escape(str(rep.get("reason", "")))})</div></div>',
            unsafe_allow_html=True)
    else:
        st.info("No report yet.")
    hist = log("report_log")
    if not hist.empty:
        with st.expander("Earlier reports"):
            for _, r in hist.sort_values("report_time", ascending=False).iterrows():
                st.subheader(str(r.get("headline", "")))
                st.write(str(r.get("body", "")))
                st.caption(pkt(r.get("report_time", "")))

# ---------- agent activity ----------
with tabs[2]:
    st.subheader("Current alerts")
    alerts = read_json(str(STATE / "latest_alerts.json")).get("alerts", [])
    colors = {"severe": "#d92d20", "warning": "#ee7d1a", "advisory": "#d4a017"}
    if not alerts:
        st.success("No hazards forecast for the next 24 hours.")
    for al in alerts:
        c = colors.get(al.get("level"), "#2a7fbf")
        st.markdown(
            f'<div class="alert" style="border-left-color:{c}">'
            f'<div class="title">{html.escape(al["label"].capitalize())}</div>'
            f'<div class="meta">{html.escape(al["level"].upper())} | {html.escape(al["metric"])} = {al["value"]:.1f} | written by {html.escape(al["model"])}</div>'
            f'<div><b>Public:</b> {html.escape(al["public"])}</div>'
            f'<div><b>Sensitive groups:</b> {html.escape(al["sensitive"])}</div>'
            f'<div><b>Outdoor workers:</b> {html.escape(al["outdoor_workers"])}</div></div>',
            unsafe_allow_html=True)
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
        st.bar_chart(calls["status"].value_counts(), color="#2a7fbf")
        keep = [c for c in ["call_time", "agent", "model", "status", "latency_s", "fallback_used"] if c in calls.columns]
        st.dataframe(calls.sort_values("call_time", ascending=False)[keep])

    st.subheader("Failed agent calls")
    fails = log("failure_log")
    if fails.empty:
        st.success("No failed calls logged.")
    else:
        st.dataframe(fails.sort_values("call_time", ascending=False))

# ---------- EDA ----------
with tabs[3]:
    summ = read_csv(str(FIG / "eda_summary.csv"))
    if not summ.empty:
        st.subheader("Summary statistics (90 days of hourly data)")
        st.dataframe(summ)
    for p in sorted(FIG.glob("eda_*.png")):
        st.image(str(p), caption=p.stem.replace("eda_", "").replace("_", " "))

# ---------- explainability ----------
with tabs[4]:
    st.write("SHAP explains the Random Forest models. LIME explains the Ridge model for AQI.")
    for p in sorted(FIG.glob("shap_*.png")) + sorted(FIG.glob("lime_*.png")):
        st.image(str(p), caption=p.stem.replace("_", " "))
    if not list(FIG.glob("shap_*.png")):
        st.info("Explainability figures have not been generated yet.")

# ---------- drift ----------
with tabs[5]:
    d = read_json(str(STATE / "latest_drift.json"))
    if d:
        n_drift = sum(1 for r in d.get("results", []) if r.get("drifted"))
        c1, c2, c3 = st.columns(3)
        c1.metric("Checks with drift", n_drift)
        c2.metric("Action taken", str(d.get("action", "")).replace("_", " "))
        c3.metric("Last check", pkt(d.get("checked", "")))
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

# ---------- models ----------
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

st.markdown('<div class="footer">AgentWeather | LangGraph agents, Hopsworks Feature Store, GitHub Actions | '
            'Data: OpenWeather and Open-Meteo</div>', unsafe_allow_html=True)