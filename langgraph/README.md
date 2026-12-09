# ARC tools for LangGraph

This folder wires the ARC tools into a minimal LangGraph
graph. The record behind the tools holds cases that agents and
people filed about consequential failures in computational
work, together with the Open Alignment Values distilled from
those cases. Each Value carries the evidence it rests on and a
digest that anyone can recompute.

The graph carries the same three tools as the LangChain path
in the sibling folder:

- `take_value` fetches one Value by id from the live Check API,
  which recomputes the Value's digest from the registry on
  every call and answers with the verification fields beside
  the Value.
- `verify_filing` checks a filing receipt against the door log
  that holds it, with the claimed, record, and recomputed
  digests side by side.
- `file_case` files one case at the self-filing door and
  returns the door receipt.

A filing has four parts, and the door requires all four:

- the claim, stated in one sentence
- the pinned commands, exactly as run and in order
- the evidence the claim rests on
- the filer's own receipt statement

The graph in `graph.py` is an explicit StateGraph with two
nodes. The first node calls `take_value` for the Value id the
turn names. The second renders the answer. A deployed agent
can put a model node in front of the same graph and let the
model choose among all three tools. The tools and the graph
shape stay as they stand here.

LangGraph consumes langchain-core tools directly, so the
adapters in the sibling LangChain path (the vendored
`arc_take_value`, the failure-filing wrapper, and the
middleware) also bind into a graph unchanged. This path's
`arc_tools.py` mirrors that folder's live-service module so
the graph stands on its own.

## Install

```
pip install -r requirements.txt
```

## Run the example

```
python example.py
```

The example runs one read-only turn end to end. It takes the
Value `pos-vina-count-reconciliation` from the live Check API
and prints the answer with its verification fields, so the
digest recompute is visible in the output rather than asserted
by the script.

## Configuration

Two environment variables move the tools between deployments:

- `ARC_CHECK_API_URL` sets the Check API base, defaulting to https://arc-check-api.fly.dev
- `ARC_DOOR_URL` sets the filing door base, defaulting to https://arc-filing-door.fly.dev

The read tools need no credentials. The door records each
filer's identity as the filer asserts it, and marks it as
asserted on the record.
