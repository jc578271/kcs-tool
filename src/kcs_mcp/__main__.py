"""python -m kcs_mcp: stdio entry for the KCS MCP server (RUN-01).

Antigravity registration: command = the project venv python, args = ["-m",
"kcs_mcp"]. All server logging goes to stderr; stdout is the JSON-RPC session
(T-06-05)."""

from kcs_mcp.server import main

if __name__ == "__main__":
    main()
