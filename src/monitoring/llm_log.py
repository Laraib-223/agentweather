import uuid
from datetime import datetime, timezone

import pandas as pd

CALLS = []


def record(agent, model, prompt, response, latency_s, status, fallback_used=""):
    CALLS.append({
        "call_id": uuid.uuid4().hex,
        "call_time": datetime.now(timezone.utc),
        "agent": agent,
        "model": model,
        "prompt": prompt,
        "response": response or "",
        "latency_s": float(latency_s),
        "status": status,
        "fallback_used": fallback_used,
    })


def flush(project):
    """Write every LLM call to agent_call_log and every non-ok call to failure_log."""
    if not CALLS:
        return 0
    fs = project.get_feature_store()
    df = pd.DataFrame(CALLS)
    df["call_time"] = pd.to_datetime(df["call_time"], utc=True)
    fg = fs.get_or_create_feature_group(
        name="agent_call_log",
        version=1,
        description="Prompt, response, latency and status of every LLM call",
        primary_key=["call_id"],
        event_time="call_time",
        online_enabled=False,
    )
    fg.insert(df, write_options={"wait_for_job": False})

    bad = df[df["status"] != "ok"]
    if len(bad):
        fail = bad[["call_id", "call_time", "agent", "model", "status", "response", "fallback_used"]]
        fail = fail.rename(columns={"response": "error"})
        fg2 = fs.get_or_create_feature_group(
            name="failure_log",
            version=1,
            description="Failed LLM calls and which fallback was used next",
            primary_key=["call_id"],
            event_time="call_time",
            online_enabled=False,
        )
        fg2.insert(fail, write_options={"wait_for_job": False})
    n = len(df)
    CALLS.clear()
    return n