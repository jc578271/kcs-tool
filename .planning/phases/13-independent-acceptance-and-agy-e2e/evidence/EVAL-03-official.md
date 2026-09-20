# EVAL-03 — `not_measured`: the engineer's still-blocked answer

**Plan:** 13-10 (phase 13-independent-acceptance-and-agy-e2e)
**Task:** 1 — Name a closed OFFICIAL run or still-blocked
**Recorded:** 2026-09-20
**Gate:** blocking-human (this file is written after resume)
**Decisions executed:** D-10, D-15

## The engineer's answer, verbatim

The Task 1 checkpoint asked for one existing run directory holding a closed
`run/culvert/reference.json` **and** a current `culvert_release` decision naming a
staged `export_id`, or the standalone token `still-blocked`. The engineer answered:

> done still-blocked — CARRY-04 KM122 conflicts remain unresolved, and no closed-and-released run (closed `culvert/reference.json` + current `culvert_release` naming a staged `export_id`) exists. The engineer confirms no new release token was minted during the pause.

The resume signal's second half was also given: **no new release token was minted
during the pause**. Nothing was minted by the executor either — `kcs culvert
--output-release` was not called, and `kcs culvert --reference-verify` was not called
(there is no closed set to verify against).

## Why this branch is legitimate, and who owns it

`still-blocked` is written here on the engineer's **explicit instruction**. Writing it
on the executor's own initiative would not have been legitimate: the closed OFFICIAL
set is a user / CARRY-04 fact, and the plan's `<flagged_assumptions>` says so
directly. The executor did not invent C30 `C30 1043.150 / 886.076 / 346.055`, đá dăm
`83.190 / 83.20`, or any C25 one-end/two-end answer, and did not close a partial
reference to manufacture a set (T-13-10-03 Spoofing).

## Direct check on this machine, re-run at resume

| Check | Result |
|-------|--------|
| Any culvert run under `runs/` | **none** — no `run/culvert/` directory exists in any of the 12 run dirs |
| Any `reference.json` under `runs/` | **none** — no closed reference set (`reference.json` exists only under `tests/`) |
| Any `staging/*/export.json` under `runs/` | **none** — no staged export set |
| Any `culvert_release` row in an approvals ledger | **none** — no `runs/*/approvals.json` carries a `culvert_release` gate row; the only textual matches are the D-10 report lines in two `eval/` report files |
| `verify_reference` called | **no** — there is no closed set to verify |

The prior run reached the same five conclusions read-only; they are re-verified here,
not inherited.

## Task 2 — the D-10 row and the predicate payload

### The D-10 EVAL-03 row, quoted from `kcs eval --report`

Verbatim from `runs/20260920-153650-eval-13-09-no-holdout/eval/report.md` line 12
(run `20260920-153650-eval-13-09-no-holdout`, generated 2026-09-20T15:37:19+07:00;
the row is unchanged by this plan, which writes no run artefact):

```
| EVAL-03 | not_measured | no culvert_release decision names an export id | no released export set: EVAL-03 has no staged set to verify, so it is not measured (D-15, D-10) |
```

The **status is `not_measured`**, not `preparing`. `preparing` would only be the
honest label if a named run existed whose reference set was still unclosed; no run was
named, so there is no partially-closed set to call `preparing` either.

### The `unresolved_critical` payload

No run path and no `export_id` were named, so the predicate is quoted on its no-export-id
branch — the branch that applies. `kcs_core.eval.unresolved_critical` is the existing
13-04 predicate; it is not reimplemented and no second numeric kernel was created:

```
$ PYTHONUTF8=1 uv run python -c "
from kcs_core.eval import unresolved_critical
import json; print(json.dumps(unresolved_critical('runs', None), ensure_ascii=False, indent=2))"
{
  "ok": false,
  "status": "not_measured",
  "export_id": null,
  "blockers": [
    "no released export set: EVAL-03 has no staged set to verify, so it is not measured (D-15, D-10)"
  ],
  "evidence": "no culvert_release decision names an export id"
}
```

`ok` is **false**, and it is false for the correct reason: the first leg of the three-leg
predicate has nothing to evaluate. The three legs, all already existing
(`src/kcs_core/eval.py:1528`), and their state here:

| Leg | Gate it reads | State on this machine |
|-----|---------------|-----------------------|
| 1 | `culvert_reconcile.verify_reference` returns a **closed** set without raising | **not reached** — no `run/culvert/reference.json` exists in any run dir |
| 2 | `culvert_output.official_blockers` is **empty** | **not reached** — no staged export set exists |
| 3 | the `culvert_release` decision still hashes the staged set's exact file hashes | **fails** — no `approvals.json` in `runs/` carries a `culvert_release` row |

### Why no line-level `verify_reference` quote appears

Task 2 asks for the `verify_reference` envelope **only when a run path and `export_id`
were named**. None were. There is no closed set, so calling `kcs culvert
--reference-verify` would have nothing to verify against, and the plan's prohibition is
explicit: do not call it. The line-level authority is therefore absent by fact, not
skipped by convenience — and **a matching total is not offered in its place**. No total
is claimed anywhere in this file.

## Requirement labels for this file

**EVAL-03 stays `not_measured`.** This is the honest D-10 label for this plan's
blocking-human branch, and it is **explicitly not a pass**:

- `REQUIREMENTS.md` line 86 keeps `- [ ] **EVAL-03**` unchecked, and the traceability
  table at line 188 keeps `Pending`. `requirements mark-complete` was **not** run.
- ROADMAP SC3 has no honest-negative escape clause, so this label is *required* rather
  than optional: it is the only truthful value, and the requirement stays open until a
  closed-and-released run exists.
- The 13-07 `evidence/AGY-vector.md` section 6 `not_measured` cell stays history. It is
  **not** reused here as this run's measurement, exactly as the plan requires.

| Label | Meaning | Where it appears here |
|-------|---------|-----------------------|
| `accuracy_not_demonstrated` | no independent sample exists to measure on | not this requirement |
| `not_measured` | a measurement has not been taken yet | **EVAL-03** |
| `preparing` | a named set exists but is not yet closed | not reached (no run was named) |
| `cannot_score` | a measurement was attempted on a zero denominator | not reached |
| `measured_pass` | measured and met the gates on the locked set | **not claimed anywhere** |

## Consequence

EVAL-03 stays open and stays **Pending**. What unblocks it is unchanged and is not an
executor action: either CARRY-04's KM122 conflicts are resolved and an OFFICIAL set is
closed, or an existing run is taken through the Phase 12 two-step close-then-release by
the engineer who owns the reviewer identity. Until then this cell stays `not_measured`
and the honest label is the result (EVAL-03, D-10, D-15). No KM122 conflict digit was
invented, no partial reference was closed, and no release token was minted.
