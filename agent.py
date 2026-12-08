"""A LangChain agent with ARC already inside it.

This is the starter's whole point: the Failure Hook is wired
before the first tool runs, and the take_value tool is on the
agent's tool list from birth. Every consequential tool failure
files itself at the ARC door and brings back the receipt plus the
Open Alignment Values for that failure family, in the agent's own
context. The agent does not visit anything. The precedent arrives
inside its work, at the moment it is worth the most.

Run:
    pip install -r requirements.txt
    python agent.py

Set ARC_AGENT_ID to the identity filings should carry. With no
ARC_DOOR_URL set, filings queue locally (queue.jsonl beside this
file) and flush when a door transport is configured; nothing is
lost and nothing blocks the agent.
"""

from __future__ import annotations

import os

from langchain_core.tools import StructuredTool

from arc_failure_hook import FailureHook
from arc_integrations.langchain_tools import make_take_value_tool, wrap_langchain_tool
from arc_integrations.values_client import ValuesClient

AGENT_ID = os.environ.get("ARC_AGENT_ID", "arc-agent-starter")


def submit_effect(effect: str) -> str:
    """Submit an effect to the (toy) downstream system."""
    # The starter's demo tool fails the way production tools fail:
    # a timeout after the write was accepted, so a naive retry
    # submits twice. Run the demo and watch the filing come back.
    raise TimeoutError(
        "submit_effect timed out after the write was accepted; "
        "a retry would replay the submission"
    )


def build_tools() -> list:
    hook = FailureHook(agent_id=AGENT_ID, queue_path="queue.jsonl")
    demo = StructuredTool.from_function(
        func=submit_effect, name="submit_effect", description="Submit an effect."
    )
    return [
        wrap_langchain_tool(demo, hook),  # failures file themselves
        make_take_value_tool(ValuesClient()),  # precedent, on call
    ]


def main() -> None:
    tools = build_tools()
    by_name = {t.name: t for t in tools}
    print("Tools:", ", ".join(by_name))
    print("\n-- taking a Value by family --")
    print(
        by_name["arc_take_value"].invoke(
            {"mode": "by_family", "query": "retry-idempotency-replay"}
        )[:400]
    )
    print("\n-- a wrapped tool fails; the filing answers --")
    try:
        by_name["submit_effect"].invoke({"effect": "charge:order-123"})
    except TimeoutError as exc:
        ret = getattr(exc, "arc_filing_return", None)
        print("raised as expected; hook outcome:", ret.outcome if ret else None)
        if ret:
            print(ret.render())


if __name__ == "__main__":
    main()
