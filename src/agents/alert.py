import uuid
from datetime import datetime, timezone

import pandas as pd

from llm import call_llm
from monitoring.ledger import get_project

UNITS = {"aqi": "", "temp_c": " C", "precip_mm": " mm/h", "rain_prob": " %",
         "humidity": " %", "uv_index": "", "wind_speed_ms": " m/s"}

# Fixed hazard rules, most severe first: (comparison, threshold, level, label)
RULES = {
    "aqi": [("ge", 301, "severe", "hazardous air quality"), ("ge", 201, "severe", "very unhealthy air quality"),
            ("ge", 151, "warning", "unhealthy air quality"),
            ("ge", 101, "advisory", "air quality unhealthy for sensitive groups")],
    "temp_c": [("ge", 40, "severe", "extreme heat"), ("ge", 35, "warning", "heat"),
               ("le", 0, "severe", "freezing temperatures"), ("le", 4, "warning", "cold")],
    "precip_mm": [("ge", 7.6, "severe", "heavy rain"), ("ge", 2.5, "warning", "moderate rain")],
    "rain_prob": [("ge", 70, "advisory", "a high chance of rain")],
    "humidity": [("ge", 90, "advisory", "very high humidity"), ("le", 20, "advisory", "very dry air")],
    "uv_index": [("ge", 11, "severe", "extreme UV"), ("ge", 8, "warning", "very high UV"),
                 ("ge", 6, "advisory", "high UV")],
    "wind_speed_ms": [("ge", 17, "severe", "gale-force wind"), ("ge", 14, "warning", "strong wind"),
                      ("ge", 10, "advisory", "windy conditions")],
}
PREFIXES = ["PUBLIC:", "SENSITIVE:", "WORKERS:"]


def parse(text):
    out = {}
    for line in text.splitlines():
        for p in PREFIXES:
            if line.strip().upper().startswith(p):
                out[p] = line.strip()[len(p):].strip()
    return out


def valid(text):
    got = parse(text)
    return all(len(got.get(p, "")) > 10 for p in PREFIXES)


def template(label, value, level):
    return (f"PUBLIC: {label.capitalize()} is forecast within 24 hours ({level}). Plan ahead and follow official advice.\n"
            f"SENSITIVE: Children, older adults and people with asthma or heart conditions should take extra care because of {label}.\n"
            f"WORKERS: Outdoor workers should limit exposure, take breaks and use protection because of {label}.")


def build_alert(metric, value, level, label):
    prompt = (
        "You write short public weather alerts for Rawalpindi, Pakistan.\n"
        f"Forecast for the next 24 hours: {label} ({metric} = {value:.1f}{UNITS.get(metric, '')}). Severity: {level}.\n"
        "Write exactly three lines. Each line is one calm sentence that gives a concrete action people should take "
        "(for example what to avoid, what to carry or wear, or when to stay indoors). "
        "Do not just repeat the number or the severity. No emojis.\n"
        "PUBLIC: action for the general public\n"
        "SENSITIVE: action for sensitive groups (children, older adults, people with asthma or heart disease)\n"
        "WORKERS: action for outdoor workers"
    )
    text, model = call_llm("alert_agent", prompt, template(label, value, level), validate=valid)
    got = parse(text)
    return {"alert_id": uuid.uuid4().hex, "alert_time": datetime.now(timezone.utc), "metric": metric,
            "level": level, "label": label, "value": float(value), "public": got["PUBLIC:"],
            "sensitive": got["SENSITIVE:"], "outdoor_workers": got["WORKERS:"], "model": model}


def alert_node(state):
    values = {r["metric"]: r["forecast"] for r in state["forecasts"]}
    alerts = []
    for metric, rules in RULES.items():
        v = values.get(metric)
        if v is None:
            continue
        for op, thr, level, label in rules:
            if (op == "ge" and v >= thr) or (op == "le" and v <= thr):
                alerts.append(build_alert(metric, v, level, label))
                break
    print(f"Alert Agent: {len(alerts)} alert(s)")
    for a in alerts:
        print(f"  [{a['level']}] {a['label']} ({a['metric']}={a['value']:.1f}) via {a['model']}")
        print("    public:", a["public"])
        print("    sensitive:", a["sensitive"])
        print("    workers:", a["outdoor_workers"])
    if alerts:
        df = pd.DataFrame(alerts)
        df["alert_time"] = pd.to_datetime(df["alert_time"], utc=True)
        fg = get_project().get_feature_store().get_or_create_feature_group(
            name="alert_log", version=1,
            description="Hazard alerts with text for the public, sensitive groups and outdoor workers",
            primary_key=["alert_id"], event_time="alert_time", online_enabled=False)
        fg.insert(df, write_options={"wait_for_job": False})
    plain = [{**a, "alert_time": str(a["alert_time"])} for a in alerts]
    return {"alerts": plain}