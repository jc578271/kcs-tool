"""MCP stdio smoke probe (08-04): spawn the real kcs_mcp server over a stdio
transport, run initialize + tools/list and print the LIVE tool listing as one
JSON line. Local transport evidence only — NOT AGY host evidence (D-11); the
host observation lives in the session checkpoint artifacts."""

import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent


async def main() -> dict:
    params = StdioServerParameters(
        command=str((ROOT / ".venv" / "Scripts" / "python.exe").resolve()),
        args=["-m", "kcs_mcp"],
        env={**os.environ, "PYTHONUTF8": "1", "PYTHONPATH": str(ROOT / "src")},
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            listing = await session.list_tools()
    names = sorted(t.name for t in listing.tools)
    return {
        "server_info": {"name": init.serverInfo.name, "version": init.serverInfo.version},
        "tool_count": len(names),
        "tool_names": names,
    }


if __name__ == "__main__":
    try:
        print(json.dumps(asyncio.run(main()), ensure_ascii=False))
    except Exception as e:  # the failure text IS the output; no traceback soup
        print(json.dumps({"error": str(e)[:500]}), file=sys.stderr)
        sys.exit(1)