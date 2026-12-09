"""A LangChain agent carrying the ARC tools, run end to end.

The script runs three read-only turns, with no model key
required:

1. take_value fetches one Value from the Check API, which
   recomputes its digest before answering.
2. verify_filing checks the MCP door's own deploy-verification
   filing. The script first reads that filing back from the door
   to learn its digest, then asks the Check API to verify the
   receipt against the door log.
3. The vendored take_value tool from langchain_tools.py reads
   the same registry from the installed arc-values package, with
   no network call, and renders one failure family's Values.

In a deployed agent the same tool list binds to a model. The
build_agent function at the bottom shows that wiring for stacks
that have langchain installed with a configured chat model. The
tools do not change between the two shapes.

Run:
    pip install -r requirements.txt
    python example_agent.py
"""

from __future__ import annotations

import json
import os
import urllib.request

from arc_tools import build_tools

DOOR_URL = os.environ.get("ARC_DOOR_URL", "https://arc-filing-door.fly.dev")
DEMO_VALUE_ID = "pos-vina-count-reconciliation"
DEMO_FILING_ID = "arcf-mcp-2026-000001"


def read_door_filing(filing_id: str) -> dict:
    """Read one filing back from the door's public read-back route."""
    with urllib.request.urlopen(
        f"{DOOR_URL}/filings/{filing_id}", timeout=30
    ) as response:
        return json.loads(response.read().decode("utf-8"))


def main() -> None:
    tools = build_tools()
    by_name = {t.name: t for t in tools}
    print("Tools on the agent:", ", ".join(by_name))

    print(f"\n-- turn one, take_value {DEMO_VALUE_ID} --")
    print(by_name["take_value"].invoke({"value_id": DEMO_VALUE_ID}))

    print(f"\n-- turn two, verify_filing {DEMO_FILING_ID} --")
    record = read_door_filing(DEMO_FILING_ID)
    print(
        by_name["verify_filing"].invoke(
            {"filing_id": DEMO_FILING_ID, "digest": record["digest"]}
        )
    )

    print("\n-- turn three, the vendored take_value tool by family --")
    from langchain_tools import make_take_value_tool

    vendored = make_take_value_tool()
    print(
        vendored.invoke({"mode": "by_family", "query": "retry-idempotency-replay"})
    )


def build_agent(model):
    """The production wiring, for stacks with a chat model configured.

    The same three tools bind into a LangChain agent created with
    create_agent. Nothing about the tools changes; the model
    decides when to call them.
    """
    from langchain.agents import create_agent

    return create_agent(model, tools=build_tools())


if __name__ == "__main__":
    main()
