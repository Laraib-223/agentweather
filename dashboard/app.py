import html
import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "state"
DOCS = ROOT / "docs"
FIG = DOCS / "figures"

st.set_page_config(page_title="AgentWeather | Rawalpindi", page_icon="🌤️", layout="wide")

CSS = """
<style>
.block-container {padding-top: 3.4rem; max-width: 1200px;}
.hero {display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 20px;
       background: linear-gradient(120deg, #0b3d6b 0%, #1f6fb2 55%, #4aa8e0 100%);
       color: white; padding: 28px 32px; border-radius: 20px; margin-bottom: 8px;
       box-shadow: 0 8px 24px rgba(15, 76, 129, .25);}
.hero-kicker {font-size: .8rem; text-transform: uppercase; letter-spacing: .12em; opacity: .85;}
.hero-main {display: flex; align-items: center; gap: 14px; margin: 6px 0;}
.hero-icon {font-size: 3.4rem; line-height: 1;}
.hero-temp {font-size: 4.2rem; font-weight: 800; line-height: 1;}
.hero-sub {font-size: .95rem; opacity: .92;}
.chips {display: flex; flex-wrap: wrap; gap: 10px;}
.chip {background: rgba(255, 255, 255, .15); border: 1px solid rgba(255, 255, 255, .3);
       padding: 10px 16px; border-radius: 14px; min-width: 118px;}
.chip .k {font-size: .7rem; text-transform: uppercase; letter-spacing: .09em; opacity: .85;}
.chip .v {font-size: 1.35rem; font-weight: 700;}
.chip .s {font-size: .72rem; opacity: .9;}
.updated {color: #667085; font-size: .8rem; margin: 6px 4px 14px 4px;}
.section {font-size: 1.15rem; font-weight: 700; color: #0f4c81; margin: 22px 0 8px 0;}
.card {background: #ffffff; border: 1px solid #dfe6ef; border-radius: 16px; padding: 16px 18px;
       box-shadow: 0 1px 3px rgba(16, 24, 40, .06); margin-bottom: 14px; min-height: 150px;}
.card .label {font-size: .74rem; text-transform: uppercase; letter-spacing: .08em; color: #667085;}
.card .value {font-size: 2rem; font-weight: 700; color: #101828; line-height: 1.25;}
.card .sub {font-size: .82rem; color: #667085;}
.pill {display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: .74rem;
       font-weight: 600; color: white; margin-top: 6px;}
.mini {background: #ffffff; border: 1px solid #dfe6ef; border-radius: 14px; padding: 12px 16px; text-align: center;}
.mini .k {font-size: .72rem; text-transform: uppercase; letter-spacing: .08em; color: #667085;}
.mini .v {font-size: 1.4rem; font-weight: 700; color: #0f4c81;}
.scalewrap {background: #ffffff; border: 1px solid #dfe6ef; border-radius: 16px; padding: 16px 20px;
            box-shadow: 0 1px 3px rgba(16, 24, 40, .06);}
.scale {position: relative; margin: 14px 0 4px 0;}
.scalebar {display: flex; height: 14px; border-radius: 999px; overflow: hidden;}
.marker {position: absolute; top: -6px; width: 4px; height: 26px; background: #101828; border-radius: 3px;
         transform: translateX(-2px);}
.ticks {display: flex; justify-content: space-between; font-size: .7rem; color: #667085; margin-top: 4px;}
.alert {border-left: 6px solid; border-radius: 12px; padding: 14px 18px; margin-bottom: 12px;
        background: #ffffff; border-top: 1px solid #dfe6ef; border-right: 1px solid #dfe6ef;
        border-bottom: 1px solid #dfe6ef; box-shadow: 0 1px 3px rgba(16, 24, 40, .06);}
.alert .title {font-weight: 700; font-size: 1.05rem;}
.alert .meta {font-size: .78rem; color: #667085; margin-bottom: 8px;}
.alert div {margin-bottom: 3px;}
.report {background: #ffffff; border: 1px solid #dfe6ef; border-radius: 18px; padding: 26px 32px;
         box-shadow: 0 1px 3px rgba(16, 24, 40, .06);}
.report h2 {margin-top: 0; color: #0f4c81; font-size: 1.7rem;}
.report p {line-height: 1.65; font-size: 1.02rem;}
.report .byline {color: #667085; font-size: .82rem; margin-top: 14px;}
.footer {text-align: center; color: #98a2b3; font-size: .8rem; margin-top: 34px;}
@media (max-width: 640px) {
  .hero-temp {font-size: 3rem;} .hero-icon {font-size: 2.4rem;} .hero {padding: 20px;}
}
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


def weather_icon(rain_prob, uv):
    if rain_prob >= 60:
        return "🌧️"
    if rain_prob >= 30:
        return "🌦️"
    if uv >= 3:
        return "☀️"
    return "⛅"


def card(label, value, sub="", pill=None):
    badge = f'<div class="pill" style="background:{pill[1]}">{html.escape(pill[0])}</div>' if pill else ""
    return (f'<div class="card"><div class="label">{html.escape(label)}</div>'
            f'<div class="value">{html.escape(value)}</div>'
            f'<div class="sub">{html.escape(sub)}</div>{badge}</div>')


def mini(label, value):
    return (f'<div class="mini"><div class="k">{html.escape(label)}</div>'
            f'<div class="v">{html.escape(str(value))}</div></div>')


def change(r, unit=""):
    d = r["forecast"] - r["last_observed"]
    arrow = "▲" if d > 0.05 else ("▼" if d < -0.05 else "▶")
    return f"{arrow} {d:+.1f}{unit} vs now"


def aqi_scale(v):
    pos = min(max(v / 300.0, 0), 1) * 100
    segs = [(50, "#2e9e5b"), (50, "#d4a017"), (50, "#ee7d1a"), (50, "#d92d20"), (100, "#7a3fb0")]
    bar = "".join(f'<div style="flex:{w};background:{c}"></div>' for w, c in segs)
    return (f'<div class="scalewrap"><b>Air quality scale</b> (US AQI)'
            f'<div class="scale"><div class="scalebar">{bar}</div>'
            f'<div class="marker" style="left:{pos}%"></div></div>'
            f'<div class="ticks"><span>0 Good</span><span>50</span><span>100 Moderate</span>'
            f'<span>150 Sensitive</span><span>200 Unhealthy</span><span>300+</span></div></div>')


def history_chart(sub, label):
    base = alt.Chart(sub).encode(
        x=alt.X("when:T", title=None, axis=alt.Axis(format="%d %b %H:%M", labelAngle=-30)),
        y=alt.Y("forecast:Q", title=label, scale=alt.Scale(zero=False)),
        tooltip=[alt.Tooltip("when:T", title="Time (PKT)", format="%d %b %H:%M"),
                 alt.Tooltip("forecast:Q", title=label, format=".1f")],
    )
    line = base.mark_line(color="#1f6fb2", strokeWidth=2.5)
    pts = base.mark_point(color="#1f6fb2", filled=True, size=40)
    return (line + pts).properties(height=320)


# ---------- data ----------
fc = read_json(str(STATE / "latest_forecasts.json"))
rows = fc.get("forecasts", [])
rec = {r["metric"]: r for r in rows}


def val(key, default=0.0):
    return float(rec[key]["forecast"]) if key in rec else default


# ---------- hero ----------
if rec:
    band = aqi_band(val("aqi"))
    chips = [
        ("AQI", f"{val('aqi'):.0f}", band[0]),
        ("Humidity", f"{val('humidity'):.0f}%", ""),
        ("Rain chance", f"{val('rain_prob'):.0f}%", ""),
        ("Wind", f"{val('wind_speed_ms'):.1f} m/s", compass(val("wind_dir_deg"))),
    ]
    chip_html = "".join(
        f'<div class="chip"><div class="k">{html.escape(k)}</div><div class="v">{html.escape(v)}</div>'
        f'<div class="s">{html.escape(s)}</div></div>' for k, v, s in chips)
    st.markdown(
        f'<div class="hero"><div>'
        f'<div class="hero-kicker">Rawalpindi, Pakistan | 24-hour outlook</div>'
        f'<div class="hero-main"><span class="hero-icon">{weather_icon(val("rain_prob"), val("uv_index"))}</span>'
        f'<span class="hero-temp">{val("temp_c"):.1f}°C</span></div>'
        f'<div class="hero-sub">Forecast for {html.escape(pkt(rows[0]["target_time"]))}</div></div>'
        f'<div class="chips">{chip_html}</div></div>'
        f'<div class="updated">Last agent run: {html.escape(pkt(fc.get("updated", "")))} '
        f'| Data: OpenWeather and Open-Meteo</div>',
        unsafe_allow_html=True)
else:
    st.markdown('<div class="hero"><div><div class="hero-kicker">Rawalpindi, Pakistan</div>'
                '<div class="hero-main"><span class="hero-temp">AgentWeather</span></div>'
                '<div class="hero-sub">No forecast available yet.</div></div></div>', unsafe_allow_html=True)

tabs = st.tabs(["🌡️ Forecast", "📰 Weather report", "🤖 Agent activity", "📊 EDA",
                "🔍 Explainability", "📈 Drift", "🏆 Models"])

# ---------- forecast ----------
with tabs[0]:
    if rec:
        a, uv, wd = rec["aqi"], rec["uv_index"], rec["wind_dir_deg"]
        items = [
            card("Air quality (AQI)", f"{a['forecast']:.0f}", change(a), aqi_band(a["forecast"])),
            card("Temperature", f"{rec['temp_c']['forecast']:.1f} °C", change(rec["temp_c"], " °C")),
            card("Humidity", f"{rec['humidity']['forecast']:.0f} %", change(rec["humidity"], " %")),
            card("Chance of rain", f"{rec['rain_prob']['forecast']:.0f} %", change(rec["rain_prob"], " %")),
            card("Rain amount", f"{rec['precip_mm']['forecast']:.1f} mm/h", "same as now (no model beat this rule)"),
            card("UV index", f"{uv['forecast']:.1f}", change(uv), uv_band(uv["forecast"])),
            card("Wind speed", f"{rec['wind_speed_ms']['forecast']:.1f} m/s", change(rec["wind_speed_ms"], " m/s")),
            card("Wind direction", f"{wd['forecast']:.0f}° {compass(wd['forecast'])}",
                 f"now {wd['last_observed']:.0f}° {compass(wd['last_observed'])}"),
        ]
        for start in (0, 4):
            cols = st.columns(4)
            for col, item in zip(cols, items[start:start + 4]):
                col.markdown(item, unsafe_allow_html=True)
        st.markdown(aqi_scale(a["forecast"]), unsafe_allow_html=True)
        with st.expander("How these forecasts were made"):
            st.write("Each metric uses the best model registered in the Hopsworks Model Registry. "
                     "Rain amount uses the current value because no trained model beat that rule.")
            st.write({m: r["model"] for m, r in rec.items() if m != "wind_dir_deg"})
    else:
        st.info("No forecast available yet.")

    st.markdown('<div class="section">System status</div>', unsafe_allow_html=True)
    led = log("forecast_ledger")
    calls = log("agent_call_log")
    alerts_now = read_json(str(STATE / "latest_alerts.json")).get("alerts", [])
    drift = read_json(str(STATE / "latest_drift.json"))
    ok_rate = f"{100 * (calls['status'] == 'ok').mean():.0f}%" if not calls.empty else "n/a"
    s = st.columns(4)
    s[0].markdown(mini("Forecasts in ledger", len(led)), unsafe_allow_html=True)
    s[1].markdown(mini("Active alerts", len(alerts_now)), unsafe_allow_html=True)
    s[2].markdown(mini("LLM call success", ok_rate), unsafe_allow_html=True)
    s[3].markdown(mini("Last drift action", str(drift.get("action", "n/a")).replace("_", " ")),
                  unsafe_allow_html=True)

    if not led.empty:
        st.markdown('<div class="section">Forecast history (Forecast Ledger)</div>', unsafe_allow_html=True)
        names = {"aqi": "AQI", "temp_c": "Temperature (°C)", "precip_mm": "Rain amount (mm/h)",
                 "rain_prob": "Rain probability (%)", "humidity": "Humidity (%)", "uv_index": "UV index",
                 "wind_speed_ms": "Wind speed (m/s)", "wind_dir_deg": "Wind direction (°)"}
        pick = st.selectbox("Metric", list(names), format_func=lambda k: names[k])
        sub = led[led["metric"] == pick].copy()
        sub["target_time"] = pd.to_datetime(sub["target_time"], errors="coerce", utc=True)
        if "forecast_time" in sub.columns:
            sub = sub.sort_values("forecast_time")
        sub = sub.dropna(subset=["target_time"]).drop_duplicates("target_time", keep="last")
        sub["when"] = sub["target_time"].dt.tz_convert("Asia/Karachi").dt.tz_localize(None)
        if len(sub):
            st.altair_chart(history_chart(sub.sort_values("when"), names[pick]), use_container_width=True)
        st.caption(f"{len(led)} recent forecasts kept for this page. Each point is the latest forecast for that hour.")

# ---------- report ----------
with tabs[1]:
    rep = read_json(str(STATE / "latest_report.json"))
    if rep:
        body = "".join(f"<p>{html.escape(p)}</p>" for p in str(rep.get("body", "")).split("\n") if p.strip())
        st.markdown(
            f'<div class="report"><h2>{html.escape(str(rep.get("headline", "")))}</h2>{body}'
            f'<div class="byline">Written {html.escape(pkt(rep.get("report_time", "")))} '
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
    st.markdown('<div class="section">Current alerts</div>', unsafe_allow_html=True)
    colors = {"severe": "#d92d20", "warning": "#ee7d1a", "advisory": "#d4a017"}
    if not alerts_now:
        st.success("No hazards forecast for the next 24 hours.")
    for al in alerts_now:
        c = colors.get(al.get("level"), "#2a7fbf")
        st.markdown(
            f'<div class="alert" style="border-left-color:{c}">'
            f'<div class="title">{html.escape(al["label"].capitalize())}</div>'
            f'<div class="meta">{html.escape(al["level"].upper())} | {html.escape(al["metric"])} = {al["value"]:.1f} '
            f'| written by {html.escape(al["model"])}</div>'
            f'<div><b>Public:</b> {html.escape(al["public"])}</div>'
            f'<div><b>Sensitive groups:</b> {html.escape(al["sensitive"])}</div>'
            f'<div><b>Outdoor workers:</b> {html.escape(al["outdoor_workers"])}</div></div>',
            unsafe_allow_html=True)
    ahist = log("alert_log")
    if not ahist.empty:
        with st.expander("Alert history"):
            st.dataframe(ahist.sort_values("alert_time", ascending=False))

    st.markdown('<div class="section">LLM calls</div>', unsafe_allow_html=True)
    if calls.empty:
        st.info("No LLM calls logged yet.")
    else:
        ok = int((calls["status"] == "ok").sum())
        c1, c2, c3 = st.columns(3)
        c1.markdown(mini("Calls logged", len(calls)), unsafe_allow_html=True)
        c2.markdown(mini("Succeeded", f"{ok} ({100 * ok / len(calls):.0f}%)"), unsafe_allow_html=True)
        c3.markdown(mini("Median latency", f"{calls['latency_s'].median():.1f} s"), unsafe_allow_html=True)
        st.bar_chart(calls["status"].value_counts(), color="#2a7fbf")
        keep = [c for c in ["call_time", "agent", "model", "status", "latency_s", "fallback_used"] if c in calls.columns]
        st.dataframe(calls.sort_values("call_time", ascending=False)[keep])

    st.markdown('<div class="section">Failed agent calls</div>', unsafe_allow_html=True)
    fails = log("failure_log")
    if fails.empty:
        st.success("No failed calls logged.")
    else:
        st.dataframe(fails.sort_values("call_time", ascending=False))

# ---------- EDA ----------
with tabs[3]:
    summ = read_csv(str(FIG / "eda_summary.csv"))
    if not summ.empty:
        st.markdown('<div class="section">Summary statistics (90 days of hourly data)</div>', unsafe_allow_html=True)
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
    if drift:
        n_drift = sum(1 for r in drift.get("results", []) if r.get("drifted"))
        c1, c2, c3 = st.columns(3)
        c1.markdown(mini("Checks with drift", n_drift), unsafe_allow_html=True)
        c2.markdown(mini("Action taken", str(drift.get("action", "")).replace("_", " ")), unsafe_allow_html=True)
        c3.markdown(mini("Last check", pkt(drift.get("checked", ""))), unsafe_allow_html=True)
        res = pd.DataFrame(drift.get("results", []))
        if not res.empty:
            res["status"] = res["drifted"].map({True: "🔴 drift", False: "🟢 ok"})
            res["score"] = pd.to_numeric(res["score"], errors="coerce").round(3)
            keep = [c for c in ["metric", "drift_type", "score", "threshold", "status", "note"] if c in res.columns]
            st.dataframe(res[keep])
        st.caption("Data drift: PSI of the last 7 days against training data (threshold 0.25). "
                   "Model drift: recent forecast RMSE divided by validation RMSE (threshold 1.5).")
    else:
        st.info("No drift check has run yet.")
    st.markdown('<div class="section">Drift events</div>', unsafe_allow_html=True)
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
        piv = sub.pivot(index="metric", columns="model", values="RMSE")
        if "naive_24h" in piv.columns:
            skill = (1 - piv.div(piv["naive_24h"], axis=0)).drop(columns=["naive_24h"])
            long = skill.reset_index().melt(id_vars="metric", var_name="model", value_name="improvement").dropna()
            st.markdown('<div class="section">Improvement over "same as yesterday" (higher is better)</div>',
                        unsafe_allow_html=True)
            chart = alt.Chart(long).mark_bar().encode(
                x=alt.X("metric:N", title=None, axis=alt.Axis(labelAngle=-30)),
                y=alt.Y("improvement:Q", title="RMSE improvement", axis=alt.Axis(format="%")),
                color=alt.Color("model:N", title="Model"),
                xOffset="model:N",
                tooltip=["metric", "model", alt.Tooltip("improvement:Q", format=".1%")],
            ).properties(height=340)
            st.altair_chart(chart, use_container_width=True)
            st.caption("Bars above zero beat the naive baseline; bars below zero are worse than it.")
        st.markdown('<div class="section">Validation RMSE on all hours (lower is better)</div>', unsafe_allow_html=True)
        st.dataframe(piv.round(3))
        st.markdown('<div class="section">Validation R2 (higher is better)</div>', unsafe_allow_html=True)
        st.dataframe(sub.pivot(index="metric", columns="model", values="R2").round(3))
    best = read_json(str(DOCS / "best_models.json"))
    if best:
        st.markdown('<div class="section">Registered model per metric</div>', unsafe_allow_html=True)
        st.dataframe(pd.DataFrame(best).T)

st.markdown('<div class="footer">AgentWeather | LangGraph agents, Hopsworks Feature Store, GitHub Actions | '
            'Data: OpenWeather and Open-Meteo</div>', unsafe_allow_html=True)