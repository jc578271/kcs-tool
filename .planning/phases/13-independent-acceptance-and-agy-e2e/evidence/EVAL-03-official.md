# EVAL-03 — `not_measured` on the 13-15 resume: the engineer's still-blocked answer

**Plan:** 13-15 (phase 13-independent-acceptance-and-agy-e2e)
**Checkpoint:** Task 1 — resume EVAL-03: name a closed OFFICIAL run or confirm still-blocked
**Gate:** blocking-human
**Recorded:** 2026-09-21
**Resume of:** 13-10 (which already recorded still-blocked)

## The engineer's resume signal, verbatim

The engineer's complete reply to this resume of the EVAL-03 checkpoint was:

```
done still-blocked
```

The resume carried a second half that matters here: **no new release token was minted
during the pause**. The executor did not mint one either — `kcs culvert --output-release`
was not called in this plan, and neither was `kcs culvert --reference-verify` (there is
no closed set to verify against).

The engineer did not name a run path and did not name an `export_id`. The token is
recorded here as typed; no paraphrase of it is used anywhere in this plan.

## Decision — the selector this plan reads

```
this_resume_eval03: still-blocked
```

That line is the **only** selector this plan reads. Tasks 1 and 2 parse exactly the key
`this_resume_eval03` and nothing else. Because the answer is `still-blocked`, no run was
named, no `export_id` was named, and `TASK 2`'s quoted branch does not apply.

## Prior-answer history (NOT the selector — nothing is inherited)

- `prior_answer_history:` 13-10 (2026-09-20) answered `still-blocked` too. That is a
  history line, not this resume's decision, and it lives under a different key so a stale
  token left in this file can never be read as this resume's answer.

The two answers agree, but agreement is **not** inheritance. Each plan asked the question
separately, in its own checkpoint, and recorded only the answer it actually received.
This plan does not copy 13-10's token into `this_resume_eval03`; the engineer answered
this resume, and both the answer and the key are this resume's own.

## Independent re-check on this machine, run at this resume

The engineer asked the orchestrator to re-check the machine rather than name a run, so the
five checks below were re-run read-only on 2026-09-21 — not inherited from 13-10:

| Check | Result |
|-------|--------|
| `runs/*/culvert/` directories | **0** |
| `reference.json` under `runs/` | **0** |
| `export.json` under `runs/` | **0** |
| `culvert_release` rows in the five `runs/*/approvals.json` ledgers | **0** |
| `kcs culvert --output-release` calls in this pause | **none** — no new release token minted |

`CARRY-04` is still open in `.planning/milestones/v1.0-CARRYOVER.md`: BVTC C30 `1043.150` m³
against the bóc tách `886.076` m³, and đá dăm `83.190` m³ in `H16` against `83.20` m³ in the
`I16` note. Neither discrepancy has an engineer decision behind it, so no OFFICIAL set can be
closed on those pages. **No C30 / C25 / đá dăm digit was invented here**, no partial reference
was closed to manufacture a set, and no reviewer identity was assumed.

## Why this branch is legitimate, and who owns it

`still-blocked` is written here on the engineer's **explicit instruction**. Writing it on the
executor's own initiative would not have been legitimate: the closed OFFICIAL set is a user /
CARRY-04 fact, and the plan's flagged assumption says so directly. The remaining human facts
are unchanged — a closed `run/culvert/reference.json` for the whole mandatory scope, and a
current `culvert_release` decision naming a staged `export_id`.

## Consequence

**EVAL-03 stays `not_measured`** — the honest D-10 label for the blocking-human branch, and
explicitly not a pass. `REQUIREMENTS.md` line 86 keeps `- [ ] **EVAL-03**` unchecked and the
traceability table keeps `Pending`; `requirements mark-complete` is **not** run in this plan.
What unblocks it is unchanged and is not an executor action: either CARRY-04's KM122 conflicts
are settled and an OFFICIAL set is closed, or an existing run is taken through the Phase 12
two-step close-then-release by the engineer who owns the reviewer identity.

## Task 2 — the walk, on the still-blocked selector

```
this_resume_eval03_walk: skipped-still-blocked
```

The selector `this_resume_eval03` reads `still-blocked`, so the quoted branch does **not**
apply: no run path and no `export_id` were named, and there is nothing to verify against.
`kcs culvert --reference-verify` was therefore not called — it is skipped **by fact**, not by
convenience — and no line-level `verify_reference` envelope exists to quote. **A matching
total is not offered in its place**: no total is claimed anywhere in this file.

### The D-10 EVAL-03 row, quoted from `kcs eval --report`

Verbatim from `runs/20260921-102727-eval-13-14-no-holdout/eval/report.md` line 12 (the newest
existing report on this machine, generated 2026-09-21T10:27:57+07:00). This plan writes no run
artefact, so the row is unchanged by it:

```
| EVAL-03 | not_measured | no culvert_release decision names an export id | no released export set: EVAL-03 has no staged set to verify, so it is not measured (D-15, D-10) |
```

The status is **`not_measured`**. `preparing` would be the honest label only if a named run
existed whose reference set was still unclosed; no run was named, so there is no
partially-closed set to call `preparing` either.

### The `unresolved_critical` payload (mechanism only, not an EVAL-03 pass)

No `export_id` was named, so the predicate is quoted on its no-export-id branch — the branch
that applies. `kcs_core.eval.unresolved_critical` is the existing 13-04 predicate; it is not
reimplemented here and no second numeric kernel was created:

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

`ok` is **false** for the correct reason: the first leg of the three-leg predicate has nothing
to evaluate. The legs are all already existing (`src/kcs_core/eval.py:1642`) and their state
here is: leg 1 (closed `verify_reference`) **not reached** — no `run/culvert/reference.json`
exists in any run dir; leg 2 (`official_blockers` empty) **not reached** — no staged export
set exists; leg 3 (`culvert_release` still hashes the staged set) **fails** — no
`approvals.json` under `runs/` carries a `culvert_release` row.

### Requirement labels for this file

| Label | Meaning | Where it appears here |
|-------|---------|-----------------------|
| `not_measured` | a measurement has not been taken yet | **EVAL-03** |
| `preparing` | a named set exists but is not yet closed | not reached (no run was named) |
| `measured_pass` | measured and met the gates on the locked set | **not claimed anywhere** |

**EVAL-03 stays `not_measured`** — required, not optional: ROADMAP SC3 has no honest-negative
escape clause, and this label is the only truthful value until a closed-and-released run
exists. `requirements mark-complete` was not run, and `REQUIREMENTS.md` keeps EVAL-03
unchecked with `Pending` in the traceability table.
