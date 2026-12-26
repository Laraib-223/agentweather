import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from llm import call_llm
from monitoring.ledger import get_project

STATE_DIR = Path("state")
STATE_FILE = STATE_DIR / "agent_state.json"


def load_state():
    try:
        return json.loads(STATE_FILE.read_text())
    except Exception:
        return {}


def signature(alerts):
    return sorted(f"{a['metric']}:{a['level']}" for a in alerts)


def compass(deg):
    names = ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"]
    return names[int((deg + 22.5) // 45) % 8]


def decide_node(state):
    """Run the report when the alert set has changed, or once per UTC day."""
    old = load_state()
    sig = signature(state.get("alerts", []))
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    new_alert = bool(sig) and sig != old.get("alert_signature", [])
    daily_due = old.get("last_report_date") != today
    reason = "new_alert" if new_alert else ("daily" if daily_due else "")
    print(f"Report check: new_alert={new_alert}, daily_due={daily_due}")
    return {"run_report": bool(reason), "reason": reason}


def facts_line(f):
    return (f"Temperature {f['temp_c']:.1f} C; humidity {f['humidity']:.0f} %; chance of rain {f['rain_prob']:.0f} %; "
            f"rain amount {f['precip_mm']:.1f} mm/h; UV index {f['uv_index']:.1f}; "
            f"wind {f['wind_speed_ms']:.1f} m/s from the {compass(f['wind_dir_deg'])}; AQI {f['aqi']:.0f}")


def template(f, alerts):
    extra = ""
    if alerts:
        extra = " Active alerts: " + "; ".join(f"{a['label']} ({a['level']})" for a in alerts) + "."
    return (f"HEADLINE: Rawalpindi forecast: {f['temp_c']:.0f} C and AQI {f['aqi']:.0f} over the next 24 hours\n"
            f"Over the next 24 hours temperatures are expected near {f['temp_c']:.1f} C with humidity around "
            f"{f['humidity']:.0f} percent. The chance of rain is {f['rain_prob']:.0f} percent, and winds are forecast at "
            f"{f['wind_speed_ms']:.1f} metres per second from the {compass(f['wind_dir_deg'])}.\n"
            f"Air quality is forecast at an AQI of {f['aqi']:.0f} and the UV index at {f['uv_index']:.1f}.{extra}")


def valid(text):
    lines = [ln for ln in text.strip().splitlines() if ln.strip()]
    return len(lines) >= 2 and lines[0].upper().startswith("HEADLINE:") and len(text) > 150


def report_node(state):
    f = {r["metric"]: r["forecast"] for r in state["forecasts"]}
    alerts = state.get("alerts", [])
    alert_text = "; ".join(f"{a['label']} ({a['level']})" for a in alerts) or "none"
    prompt = (
        "You are a news weather writer for Rawalpindi, Pakistan. Using ONLY the numbers below, write a short "
        "news-style weather report for the next 24 hours.\n"
        f"FORECAST: {facts_line(f)}\n"
        f"ALERTS: {alert_text}\n"
        "Format exactly: the first line is 'HEADLINE: ' followed by one headline, then two short paragraphs "
        "(about 120 words in total). Do not invent numbers or events that are not listed."
    )
    text, model = call_llm("report_agent", prompt, template(f, alerts), validate=valid)
    lines = text.strip().splitlines()
    headline = lines[0].split(":", 1)[1].strip()
    body = "\n".join(lines[1:]).strip()
    now = datetime.now(timezone.utc)
    report = {"report_id": uuid.uuid4().hex, "report_time": now, "reason": state.get("reason", ""),
              "headline": headline, "body": body, "model": model}

    df = pd.DataFrame([report])
    df["report_time"] = pd.to_datetime(df["report_time"], utc=True)
    fg = get_project().get_feature_store().get_or_create_feature_group(
        name="report_log", version=1,
        description="News-style weather reports written by the Weather Report Agent",
        primary_key=["report_id"], event_time="report_time", online_enabled=False)
    fg.insert(df, write_options={"wait_for_job": False})

    STATE_DIR.mkdir(exist_ok=True)
    plain = {**report, "report_time": str(now)}
    (STATE_DIR / "latest_report.json").write_text(json.dumps(plain, indent=2))
    print(f"Report Agent: wrote a report ({state.get('reason')}) via {model}")
    print("  HEADLINE:", headline)
    return {"report": plain}


def save_snapshots(state):
    """Remember what this run saw, and save the latest results for the dashboard."""
    STATE_DIR.mkdir(exist_ok=True)
    old = load_state()
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    new = {
        "alert_signature": signature(state.get("alerts", [])),
        "last_report_date": today if state.get("report") else old.get("last_report_date", ""),
    }
    STATE_FILE.write_text(json.dumps(new, indent=2))
    now = str(datetime.now(timezone.utc))
    (STATE_DIR / "latest_forecasts.json").write_text(
        json.dumps({"updated": now, "forecasts": state.get("forecasts", [])}, indent=2))
    (STATE_DIR / "latest_alerts.json").write_text(
        json.dumps({"updated": now, "alerts": state.get("alerts", [])}, indent=2))