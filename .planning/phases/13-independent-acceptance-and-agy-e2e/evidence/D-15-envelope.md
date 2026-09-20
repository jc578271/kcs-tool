# D-15 — the host-log envelope: engineer's decision

**Plan:** 13-11 (phase 13-independent-acceptance-and-agy-e2e)
**Task:** 1 of 13-11-PLAN.md — `checkpoint:decision`, `gate="blocking-human"`
**Recorded:** 2026-09-20
**Requirements:** AGY-02, RUN-02
**Decisions executed:** D-14, D-15

## Decision

The engineer's answer, quoted verbatim:

```
done apply-scan
```

**Decision: `apply-scan`.** The engineer authorised the forward scan in
`extract_host_log` before any further live AGY re-run. It was presented and decided
BEFORE any `src/` edit; `extract_host_log` was still unchanged at the end of Task 1.

The alternative on the table was to keep the gap — leave `extract_host_log` on the
adjacent object (`objects[position + 1]`) exactly as 13-07 left it, and carry the null
envelopes forward as the honest D-08 blocker. The engineer did not choose that option.

## What `apply-scan` authorises

`extract_host_log` (`src/kcs_core/eval.py`) may change so that, when the call object
carries no envelope, it walks forward from `position + 1` over that same step's
printable objects and takes the **first** dict carrying a `status` key — the first
status dict only, never a later one — instead of inspecting `objects[position + 1]`
alone. `mode=ro`, `extraction_kind`, the `db_sha256` field and the row shape
(`{idx, tool, arguments, envelope}`) are unchanged.

Scope boundary, per the option's own stated con: the scan stays inside that step's
printable objects and takes the first status dict only. A greedy scan that reached a
later object with a `status` key would be a different, unauthorised change.

## Error / impact / fix / retest — copied from `evidence/AGY-vector.md` section 2a

This is the 13-07 finding the plan requires be presented before any `src` edit
(D-15, D-14). It is copied from `AGY-vector.md` §2a ("Named finding — every `envelope`
is `null`, and the cause is exact"), which is its source of record:

> All 16 rows carry `"envelope": null`. This is a real limitation observed on a real
> store, not a test artefact.
>
> - **Error.** `extract_host_log` builds the envelope from `objects[position + 1]` when
>   that object has a `status` key (`src/kcs_core/eval.py`, `_json_objects` /
>   `extract_host_log`). In this host's payload the protobuf blob re-encodes
>   `Arguments` as a **string** between the call object and the returned envelope, so
>   the object directly after the call object is the re-encoded arguments
>   (`{"label": ..., "sources": [...]}`), which has no `status` — and the envelope one
>   object further along is never examined.
> - **Evidence the envelope is genuinely present in the payload.** In the sibling
>   conversation `1d0e09f3-6ccc-4ca5-927f-6a61aedbfd34.db`, step 76 (a
>   `pdf_calibration_approve` call on the same run) carries, verbatim:
>   `{"status": "ok", "data": null, "artifacts": ["runs\\20260909-162008-agy-01-tracer\\approvals.json"], "checkpoints": [], "errors": []}`.
>   So the host does log the returned envelope; the extractor is not finding it.
> - **Impact.** The host-log half of the D-08 parity input is incomplete:
>   `parity_table` compares `status/data/errors/checkpoints` per step, and a `null`
>   envelope has none of them. Any parity table built from this extract would compare
>   a CLI envelope against nothing and would report a divergence that is an artefact
>   of the extract, not a driver disagreement.
> - **Fix candidate.** Scan forward for the next printable object carrying a `status`
>   key instead of inspecting only `position + 1`.
> - **Retest.** Not run. **No `src/` change was made in this plan**, deliberately: the
>   plan requires EVAL-03/AGY-02 work to stop for D-15 before any source change, and
>   this is a source change with an acceptance consequence. It is presented here as
>   error / impact / fix / retest for the engineer to decide, exactly as D-14/D-15
>   require.

The retest the decision authorises is Task 2 of 13-11, and nothing broader: the
existing adjacent-envelope test `tests/test_eval.py:737
test_host_log_reads_the_host_own_call_line` must stay green (it is valid under
`apply-scan`, because the first status object may still be `position + 1`), plus a new
`test_host_log_scans_forward_for_status` fixture with an `Arguments` object sitting
between the call and the envelope.

## Boundaries this decision does not move

- It authorises an extractor patch only. It is **not** vector or scan coverage, and no
  AGY-02 cell is set by it (T-13-11-03, T-13-11-04).
- It does not authorise re-running the 13-07 Phase 08 earthwork extract as if it were a
  Phase 13 vector run.
- A live run that then fails still stops for a further D-15 before any extra `src`
  change (D-14).
- `validate_human_evidence` is not loosened and MCP `eval_lock` keeps its
  `(run, reviewer, ctx)` signature.
