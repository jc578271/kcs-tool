---
status: testing
phase: 01-immutable-kcs-run
source: 01-01-SUMMARY.md, 01-02-SUMMARY.md
started: 2026-08-28T16:55:00Z
updated: 2026-08-28T16:55:00Z
---

## Current Test

[testing complete — all deliverables auto-tested via CLI; 1 issue found (WR-07: CLI stdout cp1252 crash on Vietnamese run dir)]

## Tests

### 1. uv package with kcs console script (D1)
expected: uv package with kcs console script, pytest/ruff dev deps, zero runtime deps
result: pass
source: automated
coverage_id: D1

### 2. Station parser grammar (D2)
expected: parse_station handles Km30+087/Km30087/30763.93/comma-dot decimals, named pegs, preserves original, empty is Unparseable
result: pass
source: automated
coverage_id: D2

### 3. Ambiguous 30.087 flagged (D3)
expected: parse_station('30.087') returns Ambiguous with 30.087 m and 30087 m; never auto-resolved
result: pass
source: automated
coverage_id: D3

### 4. Unique run dir per start (D4)
expected: start_run creates a unique dir under cwd/runs on every start; second start never writes into the first
result: pass
source: automated
coverage_id: D4

### 5. Sources byte-identical (D5)
expected: sources stay byte-identical after start (hash and size unchanged)
result: pass
source: automated
coverage_id: D5

### 6. run.json manifest shape (D6)
expected: run.json records schema_version 1, source path/size/sha256/file_type/role, and run dir contains only run.json
result: pass
source: automated
coverage_id: D6

### 7. Default vs override label (D7)
expected: default run label is cwd dir name; --label overrides it in the manifest
result: pass
source: automated
coverage_id: D7

### 8. Ambiguous station refuses start (D8)
expected: start_run refuses an ambiguous station (30.087), raises StartRunError, creates no run dir
result: pass
source: automated
coverage_id: D8

### 9. Unambiguous station recorded (D9)
expected: unambiguous station Km30+087 recorded as original + metres string 30087 + canonical_id
result: pass
source: automated
coverage_id: D9

### 10. Collect-all validation (01-02 D7)
expected: collect-all validation and empty-source failure create no run
result: pass
source: automated
coverage_id: D7

### 11. Path-dedup (01-02 D8)
expected: path-dedup by normcase abspath; same-hash distinct paths kept
result: pass
source: automated
coverage_id: D8

### 12. Ambiguous resolution via --resolve-station (D10)
expected: Ambiguous resolved only with matching --resolve-station; metres not auto-picked
result: pass
source: automated
coverage_id: D10

### 13. NamedPeg metres from resolve only (D11)
expected: NamedPeg metres come only from --resolve-station, never the label
result: pass
source: automated
coverage_id: D11

### 14. Shared canonical_id (D12)
expected: different spellings share canonical_id; originals preserved
result: pass
source: automated
coverage_id: D12

### 15. verify_sources recomputes hash (D13)
expected: verify_sources recomputes sha256 per recorded path before deciding active
result: pass
source: automated
coverage_id: D13

### 16. Content change locks run (D14)
expected: content change locks run; sha256 never re-baselined
result: pass
source: automated
coverage_id: D14

### 17. Renamed source locks run (D15)
expected: renamed/missing source locks run; no hash-search relink
result: pass
source: automated
coverage_id: D15

### 18. Vietnamese round-trip (ING06-encoding)
expected: Vietnamese path/label round-trip; ensure_ascii False; empty label stays empty
result: pass
source: automated
coverage_id: ING06-encoding

### 19. CLI `kcs start` prints run dir path without crashing (WR-07)
expected: kcs start prints the created run directory path and exits 0 even when the run dir slug contains Vietnamese diacritics
result: pass
source: automated
coverage_id: WR-07
note: "Fixed by reconfiguring stdout/stderr to UTF-8 once in main() (_reconfigure_utf8); verified by regression test tests/test_cli.py + end-to-end repro without PYTHONUTF8 (exit 0, run.json intact)"

## Summary

total: 19
passed: 19
issues: 0
pending: 0
skipped: 0
blocked: 0

## Gaps

- gap_id: G-01-19
  truth: "kcs start prints the run directory path and exits 0 even when the slug contains Vietnamese diacritics"
  status: resolved
  reason: "User reported (auto-test): CLI crashes on print(str(run_dir)) with UnicodeEncodeError on cp1252 stdout when the run dir name contains Vietnamese characters (e.g. --label 'Dự án Km30+087'); run.json is written correctly but the command exits 1. Requires PYTHONUTF8=1 to avoid."
  severity: major
  test: 19
  artifacts:
    - path: "src/kcs_cli/main.py"
      issue: "print(str(run_dir)) to cp1252 stdout raised UnicodeEncodeError on Vietnamese chars"
  missing:
    - "Reconfigure stdout/stderr to UTF-8 once in main() so every subcommand prints Vietnamese safely"
  root_cause: "src/kcs_cli/main.py _cmd_start prints str(run_dir) to sys.stdout whose encoding is the console codepage (cp1252 on this Windows box); run_dir slug preserves the Vietnamese label (ING-06 ensure_ascii False) so the char 'ự' cannot be encoded."
  debug_session: ""
  resolved_by: "gap fix in src/kcs_cli/main.py (_reconfigure_utf8 in main())"
  resolved_at: 2026-08-28

