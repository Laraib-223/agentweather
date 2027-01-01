from pathlib import Path

import pandas as pd

STATE = Path("state")
OUT = Path("docs/agent_performance.md")


def load(name):
    p = STATE / f"log_{name}.csv"
    return pd.read_csv(p) if p.exists() else pd.DataFrame()


def block(text):
    return ["    " + ln for ln in str(text).splitlines()]


calls = load("agent_call_log")
fails = load("failure_log")
alerts = load("alert_log")
reports = load("report_log")
drift = load("drift_log")
led = load("forecast_ledger")

out = ["# Agent performance (computed from the exported logs in state/)", ""]
out.append("The export keeps only the most recent rows of each log, so these numbers cover the recent period only.")
out.append("")

out.append("## LLM calls")
if calls.empty:
    out.append("No calls logged.")
else:
    ok = calls[calls["status"] == "ok"]
    out.append(f"- Calls in the export: {len(calls)}")
    out.append(f"- Successful: {len(ok)} ({100 * len(ok) / len(calls):.1f}%)")
    out.append(f"- Period: {calls['call_time'].min()} to {calls['call_time'].max()}")
    if len(ok):
        out.append(f"- Latency of successful calls: median {ok['latency_s'].median():.1f} s, "
                   f"95th percentile {ok['latency_s'].quantile(0.95):.1f} s")
    out.append("")
    out.append("Status counts:")
    out += block(calls["status"].value_counts().to_string())
    out.append("")
    out.append("Calls per agent and model, by status:")
    out += block(pd.crosstab([calls["agent"], calls["model"]], calls["status"]).to_string())
out.append("")

out.append("## Failed calls")
if fails.empty:
    out.append("No failed calls in the failure log.")
else:
    out.append(f"- Failed calls logged: {len(fails)}")
    out.append("By status:")
    out += block(fails["status"].value_counts().to_string())
    out.append("By model:")
    out += block(fails["model"].value_counts().to_string())
out.append("")

out.append("## Alerts")
if alerts.empty:
    out.append("No alerts logged.")
else:
    alerts = alerts.sort_values("alert_time")
    out.append(f"- Alerts written: {len(alerts)}")
    out.append("By level:")
    out += block(alerts["level"].value_counts().to_string())
    out.append("By metric:")
    out += block(alerts["metric"].value_counts().to_string())
    out.append("By writer (a Gemini model or the rule template):")
    out += block(alerts["model"].value_counts().to_string())
    out.append("")
    out.append("Earliest and latest alerts, to compare the wording:")
    for _, r in pd.concat([alerts.head(2), alerts.tail(3)]).iterrows():
        out.append(f"- {r['alert_time']} | {r['level']} | {r['label']} | written by {r['model']}")
        out.append(f"  - Public: {r['public']}")
        out.append(f"  - Sensitive: {r['sensitive']}")
        out.append(f"  - Workers: {r['outdoor_workers']}")
out.append("")

out.append("## Weather reports")
if reports.empty:
    out.append("No reports logged.")
else:
    out.append(f"- Reports written: {len(reports)}")
    out.append("By trigger:")
    out += block(reports["reason"].value_counts().to_string())
    out.append("By writer:")
    out += block(reports["model"].value_counts().to_string())
out.append("")

out.append("## Drift")
if drift.empty:
    out.append("No drift events logged.")
else:
    out.append(f"- Checks that found drift: {drift['event_time'].nunique()}")
    out.append(f"- Drifted metric rows logged: {len(drift)}")
    out.append("By drift type:")
    out += block(drift["drift_type"].value_counts().to_string())
    out.append("By metric:")
    out += block(drift["metric"].value_counts().to_string())
    out.append("Actions taken:")
    out += block(drift["action"].value_counts().to_string())
out.append("")

out.append("## Forecast ledger")
if led.empty:
    out.append("No forecasts logged.")
else:
    out.append(f"- Forecast rows in the export: {len(led)}")
    out.append(f"- Forecast runs: {led['forecast_time'].nunique()}")
    out.append(f"- Period: {led['forecast_time'].min()} to {led['forecast_time'].max()}")

text = "\n".join(out)
print(text)
OUT.write_text(text)
print("\nSaved", OUT)