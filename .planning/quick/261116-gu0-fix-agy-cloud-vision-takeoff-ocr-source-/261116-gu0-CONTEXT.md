# Quick 261116-gu0 — OCR source location, AGY image interpretation

## Locked user intent

User: “fix lại cho tôi, dùng ocr để xác định nguồn, sau đó agy tự dùng ai model cloud để quét ảnh”. OCR is a source/navigation aid, NOT the engineering interpretation engine. AGY uses its already-configured cloud model to read actual page/crop images. KCS receives structured source-linked proposals, validates them and exports an unapproved ordinary XLSX using shared core conventions. No direct cloud SDK/client/key/model installation, nested MCP, second calculation engine, or new host configuration.

## Scope and preservation

- Existing checkout only; workflow.use_worktrees=false; sequential file writers.
- No stage, unstage, reset, restore, commit or push. Preserve staged blobs, unstaged changes, source PDFs, previous drafts and OCR caches.
- Observed staged-content fingerprint on 2026-11-16: 5255efd0c5d5c500c690a5751f0cc133b43ca8d4eeb26f9f089c4bbe5596ffee (git ls-files --stage | sha256sum).
- Effective workspace is workspaces/4. tra_linh/cong_tron, including its nested selection. Runtime artifacts stay inside it.
- Existing 233-page OCR cache is reusable; do not OCR the full document again. Old qv2 inferred asset/quantity data is NOT accepted; use cached raw tokens only for locating sources. Never use the reference XLSX as extracted answers.
- Preserve human approval gates and Decimal/golden rounding. No approved quantities, fabricated reviewer, automatic selection of conflict alternatives, or count-scope guesses.
- Read live files before edits; pipe_document.py and tests/test_pipe_takeoff.py changed after earlier reads.

## Observed capability and live blocker

- agy --version: 1.5.9. Verified print flags: --mode, --output-format, --print-timeout, --print.
- agy mcp list shows kcs enabled with command D:\cty566\kcs-tool\.venv\Scripts\python.exe -m kcs_mcp. Filesystem check confirms D:/cty566/kcs-tool does not exist; it is not a junction to this checkout.
- Read-only AGY capability probe returned SUCCESS, conversation f00f31e3-1c56-4f82-921b-c92e73aef5ad, duration 28.7752109 s, 1 turn. AGY self-reported Gemini 3.8 Flash (High reasoning); this is a self-report, not independently verified host telemetry.
- Exposed native image tool reported by AGY: read_file(Path: STRING; optional StartLine, EndLine, ByteOffset); accepts local images/PDF. No actual source image has been read in this task.
- AGY reported kcs absent from its live MCP roster and no image-packet/cloud-proposal tools exposed. Do NOT change host config, add servers, bypass permission/verification prompts, or silently substitute inline scripts in AGY. Repo functionality/offline tests may be implemented; live MCP execution must remain explicitly BLOCKED pending correct host setup and signature verification.

## Reuse evidence

- GEMINI.md is canonical AGY routing; docs/cong-tron.md is domain guide. Update these, not global instructions.
- src/kcs_core/pipe_document.py provides raw source/config/geometry-bound JSON cache with checksum, raw tokens and source/view coordinates. Do not call extract_document to produce engineering values in the new route.
- src/kcs_core/pipe_takeoff.py provides workspace/no-overwrite helpers and ordinary eight-sheet DRAFT exporter. Reuse safe parts; its _instance_row derives preview values, so do not accidentally admit ambiguous count scopes or multiply total counts by openings twice.
- src/kcs_core/pipe_scan.py annulus_volume is shared Decimal calculation. Do not invent a new quantity engine or mark proposals confirmed to use confirmed-row volume().
- Existing culvert region tools render preview overlays and require human region decisions; edit_fields patches existing OCR/vector proposals, it is not an authenticated cloud-vision ingress. Keep those APIs compatible.
- src/kcs_cli/main.py pipe --extract-pdf currently routes to rejected OCR-only implementation; replace its DEFAULT engineering route with explicit source-packet preparation/proposal import rather than silently falling back to regex quantities. Preserve old command families.
- All new CLI and MCP adapters must call the same ops/core implementation.

## Required acceptance

1. OCR/cache source inventory and image packets keep PDF hash, one-based page, exact image hash/geometry and local paths; OCR text is labelled navigation-only. Refuse stale/altered cache, source or packet artifacts and workspace escapes/overwrites.
2. Image-derived proposal schema includes host/model provenance (unknown if unavailable), packet identity, image citations, asset identity/context, raw observations, unit/count scope and material-table rows. Reject malformed/unbound citations and approval-shaped payloads. Unknown/contradictory values remain unresolved, never zero by default.
3. Source images and structured proposal ingestion can be used from actual KCS CLI/MCP. Workbook DRAFT contains details, material rows, source evidence and pending items, with no approved totals.
4. Minimal synthetic end-to-end checks cover packet -> proposal -> workbook plus tamper/locality/no-overwrite/approval/count-scope refusal. No job answers in shared tests/defaults.
5. Report live AGY execution as blocked, not accepted, while kcs is unavailable. No whole-document takeoff or accuracy claim from page/cache counts.
