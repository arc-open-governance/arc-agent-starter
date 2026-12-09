"""Run one read-only LangGraph turn against the live Check API.

The turn takes one Value by id. The Check API recomputes the
Value's digest from the registry before answering, and the
graph prints the answer with its verification fields, so a
reader can see the digest recompute rather than take the
script's word for it.

Run:
    pip install -r requirements.txt
    python example.py
"""

from __future__ import annotations

from graph import build_graph

DEMO_VALUE_ID = "pos-vina-count-reconciliation"


def main() -> None:
    app = build_graph()
    result = app.invoke({"value_id": DEMO_VALUE_ID, "tool_output": "", "answer": ""})
    print(result["answer"])


if __name__ == "__main__":
    main()
