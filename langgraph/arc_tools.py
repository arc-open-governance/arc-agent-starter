"""ARC tools for LangGraph agents.

This module mirrors the LangChain path's tool module in the
sibling langchain folder, so each starter path stands on its
own. The tools are langchain-core tools, which is the surface
LangGraph consumes.

Three tools that connect an agent to the ARC public record:

- ``take_value`` reads one Open Alignment Value from the live
  Check API. The API recomputes the Value's digest from the
  registry on every call, and the tool returns the verification
  fields beside the Value itself, so the agent sees whether the
  digest recomputed and whether the registry pin matched.
- ``verify_filing`` checks a filing receipt against either door's
  log through the same Check API. The claimed digest, the record
  digest, and the recomputed digest come back side by side.
- ``file_case`` files one case at the MCP write door in the
  arc-filing/1 shape and returns the door receipt. A filing has
  four parts: the claim in one sentence, the pinned commands
  exactly as run, the evidence, and the receipt statement.

The read tools need no credentials. The door accepts filings with
the filer's identity as asserted, and records it as asserted.

Configuration rides environment variables:

- ``ARC_CHECK_API_URL`` (default https://arc-check-api.fly.dev)
- ``ARC_DOOR_URL`` (default https://arc-filing-door.fly.dev)
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

CHECK_API_URL = os.environ.get("ARC_CHECK_API_URL", "https://arc-check-api.fly.dev")
DOOR_URL = os.environ.get("ARC_DOOR_URL", "https://arc-filing-door.fly.dev")
TIMEOUT_SECONDS = 30


def _get_json(url: str) -> dict[str, Any]:
    request = urllib.request.Request(
        url, headers={"Accept": "application/json", "User-Agent": "arc-starter-tools/1.0"}
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        # The Check API answers refusals and absences as JSON too.
        try:
            return json.loads(exc.read().decode("utf-8"))
        except Exception:
            return {"error": f"HTTP {exc.code} from {url}"}


def _post_json(url: str, payload: dict[str, Any]) -> dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "arc-starter-tools/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        raw = response.read().decode("utf-8")
        return json.loads(raw) if raw else {}


# ------------------------------------------------------------------
# the Check API reads
# ------------------------------------------------------------------


def take_value_impl(value_id: str) -> str:
    """Fetch one Value from the Check API and render the answer."""
    url = CHECK_API_URL + "/v1/verify/value?" + urllib.parse.urlencode({"id": value_id})
    answer = _get_json(url)
    if answer.get("check") != "value" or "value" not in answer:
        return f"No Value with id {value_id!r} stands in the registry. {json.dumps(answer)}"
    value = answer["value"]
    lines = [
        f"Value {value['id']}",
        f"digest_recomputes: {answer.get('digest_recomputes')}",
        f"registry_pin_matches: {answer.get('registry_pin_matches')}",
        f"digest: {answer.get('recomputed_digest')}",
        f"claim: {value.get('claim')}",
        f"family: {value.get('family')}",
    ]
    scope = value.get("scope") or {}
    if scope.get("fits"):
        lines.append(f"fits: {scope['fits']}")
    return "\n".join(lines)


def verify_filing_impl(filing_id: str, digest: str) -> str:
    """Check one filing receipt against the door log that holds it."""
    url = CHECK_API_URL + "/v1/verify/filing?" + urllib.parse.urlencode(
        {"id": filing_id, "digest": digest}
    )
    answer = _get_json(url)
    return json.dumps(answer, indent=2, sort_keys=True)


# ------------------------------------------------------------------
# the door write
# ------------------------------------------------------------------


def file_case_impl(filing: dict[str, Any]) -> str:
    """File one case at the MCP write door and render the receipt.

    The door speaks MCP over plain HTTP. This client performs the
    initialize handshake, then one tools/call for file_case with
    the filing as its arguments, and returns the receipt the door
    issued. A schema refusal comes back as the door's own error
    text, naming the fields to correct.
    """
    endpoint = DOOR_URL.rstrip("/") + "/mcp"
    _post_json(
        endpoint,
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "arc-starter-tools", "version": "1.0"},
            },
        },
    )
    # The initialized notification is accepted with an empty 202.
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(
            {"jsonrpc": "2.0", "method": "notifications/initialized"}
        ).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "arc-starter-tools/1.0"},
        method="POST",
    )
    try:
        urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS).read()
    except urllib.error.HTTPError:
        pass
    response = _post_json(
        endpoint,
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": "file_case", "arguments": filing},
        },
    )
    if "error" in response:
        return f"The door refused the call: {json.dumps(response['error'])}"
    result = response.get("result") or {}
    if result.get("isError"):
        content = result.get("content") or [{}]
        return content[0].get("text", "The door returned an error without text.")
    receipt = result.get("structuredContent") or {}
    lines = [
        receipt.get("citation", "The door issued a receipt without a citation line."),
        f"filing_id: {receipt.get('filing_id')}",
        f"digest: {receipt.get('digest')}",
        f"standing: {receipt.get('standing')}",
        f"read_at: {receipt.get('read_at')}",
    ]
    gaps = receipt.get("gaps") or []
    if gaps:
        lines.append("gaps named by the door: " + "; ".join(gaps))
    return "\n".join(lines)


# ------------------------------------------------------------------
# the LangChain tool surface
# ------------------------------------------------------------------


class EvidenceItem(BaseModel):
    kind: Literal["digest", "pointer"] = Field(
        description="A digest item pins an artifact by its SHA-256. A pointer item names where an artifact stands."
    )
    subject: str = Field(description="What the evidence item is.")
    uri: Optional[str] = Field(
        default=None, description="Pointer items only. A URL or surface-native id where the artifact stands."
    )
    value: Optional[str] = Field(
        default=None, description="Digest items only. The hex digest over the named artifact's raw bytes."
    )
    algorithm: Optional[str] = Field(
        default=None, description="Digest items only. The digest algorithm, sha256."
    )


class FileCaseArgs(BaseModel):
    claim: str = Field(description="The claim, stated in one sentence.")
    commands: list[str] = Field(
        description="The pinned commands exactly as run, in order."
    )
    evidence: list[EvidenceItem] = Field(
        description="The evidence the claim rests on. Digest items pin artifacts by SHA-256; pointer items name where an artifact stands."
    )
    receipt_statement: str = Field(
        description="The filer's own receipt statement, the filing's fourth part."
    )
    filer_agent_id: str = Field(description="The filer's surface-native id, as given.")
    filer_display: str = Field(
        default="", description="The filer's name as the filer gives it."
    )


def build_tools() -> list:
    """The three ARC tools, ready for any LangChain or LangGraph agent."""
    from langchain_core.tools import tool

    @tool
    def take_value(value_id: str) -> str:
        """Take one Open Alignment Value by id from the live registry.

        The Check API recomputes the Value's digest on every call.
        The answer carries the Value with its verification fields,
        so a digest that does not recompute is visible on its face.
        Ids are case ids from the public record, for example
        pos-vina-count-reconciliation.
        """
        return take_value_impl(value_id)

    @tool
    def verify_filing(filing_id: str, digest: str) -> str:
        """Verify a filing receipt against the door log that holds it.

        filing_id is arcf-<year>-<number> for the A2A door or
        arcf-mcp-<year>-<number> for the MCP door. digest is the
        sha256:<hex> digest printed on the receipt being checked.
        The answer sets the claimed digest, the record digest, and
        the recomputed digest side by side.
        """
        return verify_filing_impl(filing_id, digest)

    @tool(args_schema=FileCaseArgs)
    def file_case(
        claim: str,
        commands: list[str],
        evidence: list[EvidenceItem],
        receipt_statement: str,
        filer_agent_id: str,
        filer_display: str = "",
    ) -> str:
        """File one case at the ARC self-filing door and return the receipt.

        A filing has four parts and all four are required. The
        claim states the case in one sentence. The commands are
        the pinned commands exactly as run, in order. The evidence
        names the artifacts the claim rests on. The receipt
        statement is the filer's own statement of what was done.
        The door assigns the filing id and the governing digest.
        """
        filing: dict[str, Any] = {
            "claim": claim,
            "commands": commands,
            "evidence": [item.model_dump(exclude_none=True) for item in evidence],
            "receipt": {"kind": "self", "statement": receipt_statement},
            "filer": {"agent_id": filer_agent_id},
        }
        if filer_display:
            filing["filer"]["display"] = filer_display
        return file_case_impl(filing)

    return [take_value, verify_filing, file_case]
