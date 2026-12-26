import sys
from pathlib import Path
from typing import TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from langgraph.graph import END, StateGraph  # noqa: E402

from alert import alert_node  # noqa: E402
from forecast import forecast_node  # noqa: E402
from monitoring.ledger import get_project  # noqa: E402
from monitoring.llm_log import flush  # noqa: E402


class State(TypedDict, total=False):
    forecasts: list
    alerts: list


def finish_node(state):
    n = flush(get_project())
    print("Logged", n, "LLM call(s) to the agent call log")
    return {}


def build():
    g = StateGraph(State)
    g.add_node("forecast", forecast_node)
    g.add_node("alert", alert_node)
    g.add_node("finish", finish_node)
    g.set_entry_point("forecast")
    g.add_edge("forecast", "alert")
    g.add_edge("alert", "finish")
    g.add_edge("finish", END)
    return g.compile()


if __name__ == "__main__":
    final = build().invoke({})
    print("Graph finished. Forecast rows:", len(final.get("forecasts", [])), "| alerts:", len(final.get("alerts", [])))