import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from monitoring.ledger import get_project  # noqa: E402

OUT = Path("state")
# group name: (time column, rows to keep)
GROUPS = {
    "forecast_ledger": ("forecast_time", 600),
    "alert_log": ("alert_time", 200),
    "report_log": ("report_time", 60),
    "agent_call_log": ("call_time", 300),
    "failure_log": ("call_time", 300),
    "drift_log": ("event_time", 300),
}

OUT.mkdir(exist_ok=True)
fs = get_project().get_feature_store()
for name, (time_col, keep) in GROUPS.items():
    try:
        df = fs.get_feature_group(name, version=1).read()
        df = df.sort_values(time_col).tail(keep)
        for c in df.columns:
            if df[c].dtype == object:
                df[c] = df[c].astype(str).str.slice(0, 400)
        df.to_csv(OUT / f"log_{name}.csv", index=False)
        print(f"exported {name}: {len(df)} rows, columns: {list(df.columns)}")
    except Exception as e:
        print(f"skipped {name}: {type(e).__name__} {str(e)[:100]}")