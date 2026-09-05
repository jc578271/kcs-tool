---
status: testing
phase: 06-audit-pack-and-one-core
source: [06-VERIFICATION.md]
started: 2026-09-05T14:05:00+07:00
updated: 2026-09-05T14:05:00+07:00
---

## Current Test

number: 1
name: Antigravity MCP round-trip — verify_golden + audit_export on a real run
expected: |
  Register the kcs stdio server in C:/Users/ngleh/.gemini/config/mcp_config.json
  (command = this repo .venv/Scripts/python.exe, args = ["-m", "kcs_mcp"]), then
  from Antigravity call verify_golden and audit_export once on a real run dir.
  Both tools return JSON with exactly keys status, data, artifacts, checkpoints,
  errors; verify_golden is ok or blocked (never a traceback); audit_export names
  audit-DRAFT.json or audit.json matching the pack kind.
awaiting: user response

## Tests

### 1. Antigravity MCP round-trip — verify_golden + audit_export on a real run
expected: |
  Register the kcs stdio server in C:/Users/ngleh/.gemini/config/mcp_config.json
  (command = this repo .venv/Scripts/python.exe, args = ["-m", "kcs_mcp"]), then
  from Antigravity call verify_golden and audit_export once on a real run dir.
  Both tools return JSON with exactly keys status, data, artifacts, checkpoints,
  errors; verify_golden is ok or blocked (never a traceback); audit_export names
  audit-DRAFT.json or audit.json matching the pack kind.
result: [pending]

## Summary

total: 1
passed: 0
issues: 0
pending: 1
skipped: 0
blocked: 0

## Gaps