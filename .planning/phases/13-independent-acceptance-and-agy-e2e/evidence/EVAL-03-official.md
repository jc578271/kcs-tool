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
