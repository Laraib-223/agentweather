import sys
from pathlib import Path
from typing import TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from langgraph.graph import END, StateGraph  # noqa: E402

from forecast import forecast_node  # noqa: E402


class State(TypedDict, total=False):
    forecasts: list


def build():
    g = StateGraph(State)
    g.add_node("forecast", forecast_node)
    g.set_entry_point("forecast")
    g.add_edge("forecast", END)
    return g.compile()


if __name__ == "__main__":
    final = build().invoke({})
    print("Graph finished. Forecast rows:", len(final.get("forecasts", [])))