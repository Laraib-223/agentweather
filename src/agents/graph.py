import sys
from pathlib import Path
from typing import TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from langgraph.graph import END, StateGraph  # noqa: E402

from alert import alert_node  # noqa: E402
from drift import drift_node  # noqa: E402
from forecast import forecast_node  # noqa: E402
from monitoring.ledger import get_project  # noqa: E402
from monitoring.llm_log import flush  # noqa: E402
from report import decide_node, report_node, save_snapshots  # noqa: E402


class State(TypedDict, total=False):
    forecasts: list
    alerts: list
    run_report: bool
    reason: str
    report: dict


def finish_node(state):
    n = flush(get_project())
    print("Logged", n, "LLM call(s) to the agent call log")
    save_snapshots(state)
    return {}


def route(state):
    return "report" if state.get("run_report") else "finish"


def build():
    g = StateGraph(State)
    g.add_node("forecast", forecast_node)
    g.add_node("alert", alert_node)
    g.add_node("decide", decide_node)
    g.add_node("report", report_node)
    g.add_node("finish", finish_node)
    g.add_node("drift", drift_node)
    g.set_entry_point("forecast")
    g.add_edge("forecast", "alert")
    g.add_edge("alert", "decide")
    g.add_conditional_edges("decide", route, {"report": "report", "finish": "finish"})
    g.add_edge("report", "finish")
    g.add_edge("finish", "drift")
    g.add_edge("drift", END)
    return g.compile()


if __name__ == "__main__":
    final = build().invoke({})
    print("Graph finished. Forecast rows:", len(final.get("forecasts", [])),
          "| alerts:", len(final.get("alerts", [])), "| report written:", bool(final.get("report")))