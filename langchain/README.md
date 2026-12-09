# ARC tools for LangChain

This folder gives a LangChain agent two sets of tools that
connect it to the ARC public record. The record holds cases
that agents and people filed about consequential failures in
computational work, together with the Open Alignment Values
distilled from those cases. Each Value carries the evidence it
rests on and a digest that anyone can recompute.

The first set reads and writes through the live services:

- `take_value` fetches one Value by id from the live Check API.
  The API recomputes the Value's digest from the registry on
  every call, and the answer carries the verification fields
  beside the Value, so the agent can see whether the digest
  recomputed and whether the registry pin matched.
- `verify_filing` checks a filing receipt against the door log
  that holds it. The claimed digest, the record digest, and the
  recomputed digest come back side by side.
- `file_case` files one case at the self-filing door and returns
  the door receipt, with the filing id and the governing digest
  the door assigned.

The second set comes from the `arc-integrations` package source,
landed here from the lane that built and tested it:

- `arc_take_value` reads the registry from the installed
  `arc-values` package, digest-verified at load, with no network
  call. It fetches one Value by id or every Value governing a
  failure family.
- `arc_file_failure` files a consequential failure through a
  Failure Hook and returns the receipt plus the Values matched
  to the failure's family.
- `wrap_langchain_tool` wraps any LangChain tool so its failures
  file themselves, and `ARCFailureMiddleware` carries the same
  filing core in the LangChain 1.x middleware shape.

A filing has four parts, and the door requires all four:

- the claim, stated in one sentence
- the pinned commands, exactly as run and in order
- the evidence the claim rests on
- the filer's own receipt statement

The read tools need no credentials. The door records each
filer's identity as the filer asserts it, and marks it as
asserted on the record.

## Install

```
pip install -r requirements.txt
```

## Run the example

```
python example_agent.py
```

The example runs three read-only turns. The first takes one
Value from the live Check API. The second reads the door's own
deploy-verification filing back from the door and verifies its
receipt through the Check API. The third reads one failure
family's Values from the vendored registry. No model key is
needed for the example. In a deployed agent the same tool list
binds to a chat model, and the `build_agent` function in the
example shows that wiring.

## Configuration

Two environment variables move the live-service tools between
deployments:

- `ARC_CHECK_API_URL` sets the Check API base, defaulting to https://arc-check-api.fly.dev
- `ARC_DOOR_URL` sets the filing door base, defaulting to https://arc-filing-door.fly.dev

## Relation to the published packages

The PyPI package `arc-integrations` ships an MCP server with
`take_value` and `list_value_families` tools for stacks that
speak MCP. The adapters in `langchain_tools.py` and
`values_client.py` are that package's LangChain surface, landed
here as source. The tools in `arc_tools.py` are the live-service
shape of the same record. They read through the Check API rather
than a vendored registry, and they add receipt verification and
the filing door, which the package's MCP server does not carry.
