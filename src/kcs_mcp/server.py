"""KCS MCP server (RUN-01, D-09, D-10): typed FastMCP tools over kcs_core.ops.

One @mcp.tool per business op — no generic operation dispatcher (D-09), no
nested AutoCAD/Excel MCP. Tools return json.dumps(envelope, ensure_ascii=False)
so Decimal strings survive (GP-5); all logging goes to stderr because stdout is
the JSON-RPC session (T-06-05)."""

import json
import logging
import sys

from mcp.server.fastmcp import FastMCP

from kcs_core import ops

mcp = FastMCP("kcs")


def _dumps(envelope: dict) -> str:
    return json.dumps(envelope, ensure_ascii=False)


@mcp.tool()
def verify_golden(run: str) -> str:
    """Verify a run's tabular data against both committed golden fixtures
    (K95 + K98); returns the standard envelope, status blocked on mismatch."""
    return _dumps(ops.op_verify_golden(run))


@mcp.tool()
def audit_export(run: str) -> str:
    """Build the audit pack from persisted run artifacts (draft while any gate
    is unresolved); returns the standard envelope."""
    return _dumps(ops.op_audit_export(run))


def main() -> None:
    """Run the MCP server on stdio transport (stderr logging only)."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler(sys.stderr)],
    )
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
