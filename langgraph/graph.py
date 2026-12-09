"""A minimal LangGraph graph carrying the ARC tools.

The graph runs one read-only turn end to end. A request naming a
Value id enters at START, the take_value node calls the live
Check API through the tool, and the report node renders what the
API answered, verification fields first. Swapping the scripted
request for a model node is the only change a deployed agent
needs; the tools and the graph shape stay as they stand here.

State carries three fields:

- value_id, the Value the turn asks for
- tool_output, the raw text the take_value tool returned
- answer, the rendered turn
"""

from __future__ import annotations

from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from arc_tools import build_tools


class TurnState(TypedDict):
    value_id: str
    tool_output: str
    answer: str


def build_graph():
    """Compile the graph with the ARC tool list bound in."""
    tools = {t.name: t for t in build_tools()}
    take_value = tools["take_value"]

    def take_value_node(state: TurnState) -> dict:
        output = take_value.invoke({"value_id": state["value_id"]})
        return {"tool_output": str(output)}

    def report_node(state: TurnState) -> dict:
        return {"answer": state["tool_output"]}

    graph = StateGraph(TurnState)
    graph.add_node("take_value", take_value_node)
    graph.add_node("report", report_node)
    graph.add_edge(START, "take_value")
    graph.add_edge("take_value", "report")
    graph.add_edge("report", END)
    return graph.compile()
