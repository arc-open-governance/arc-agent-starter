# arc-agent-starter

A LangChain agent template with ARC wired in from the first
commit: the Failure Hook wraps the tools, and the `arc_take_value`
tool is on the tool list. Consequential failures file themselves
at the ARC self-filing door and return the receipt plus the Open
Alignment Values for the failure family, inside the agent's own
context.

## Why a template

Agents do not adopt infrastructure by reading about it. They
adopt what their starting code already contains. Every project
scaffolded from this template is an agent whose failures route
to the record from its first run, and whose builder met the
Values before writing a line of their own logic.

## Run

```
pip install -r requirements.txt
python agent.py
```

The demo drives a wrapped tool into the classic production
failure (timeout after the write was accepted) and prints the
filing's return: outcome, matched Values, and the receipt
convention.

## Configuration

- `ARC_AGENT_ID`: the identity filings carry.
- No door configured: filings queue to `queue.jsonl` and flush
  when a transport is set. Filing never breaks the host program.

## Status

Published 2026-12-08 as a public repository under
arc-open-governance. The record it wires into is live: the ARC
Genesis register is issued and published
(https://arcopengovernance.org/arc-economy-earned-genesis) and
the machine marketplace is open at
https://arc-marketplace.fly.dev.

## Harness paths

Two starter paths carry the ARC tools into the frameworks where
agents are built. Each path stands on its own, with its own
requirements file and a runnable example:

- `langchain/` holds the LangChain surface in two sets. The
  live-service tools take a Value, verify a filing receipt, and
  file a case at the door. The landed `arc-integrations`
  adapters read the vendored registry, file failures through
  the Failure Hook, and wrap tools so failures file themselves.
  An example agent runs read-only turns against both sets.
- `langgraph/` holds the live-service tools wired into a
  minimal LangGraph StateGraph, with an example that runs one
  read-only turn end to end.

Both paths read through the live Check API, which recomputes
every digest it answers for, and both file through the same
door in the same four-part shape. The PyPI package
`arc-integrations` remains the MCP shape of the record for
stacks that speak that protocol.
