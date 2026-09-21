# EVAL-01 — Scoring catalogue: paused `accuracy_not_demonstrated`

**Plan:** 13-14 (phase 13-independent-acceptance-and-agy-e2e)
**Task:** 2 — end-to-end EVAL-01 catalog: designate one named hold-out through blank gold, or honest none
**Recorded:** 2026-09-21
**Run:** `runs/20260921-102727-eval-13-14-no-holdout` (gitignored; artifact bytes stay out of git)

## Why there is nothing designated

`this_resume_d01` in `D-01-sources.md` is `none` for this plan — the engineer's own
answer to this resume's checkpoint, not an inherited prior-answer. With no
engineer-named independent sample there is nothing to designate:
`kcs eval --designate` and `kcs eval --gold-sheet` were **not run**, no answer sheet
exists, and **lock was not run**. The catalogue was written and read back, and that is
the whole task.

## The run

| Field | Value |
|-------|-------|
| run id | `20260921-102727-eval-13-14-no-holdout` |
| run status | `active` |
| command | `kcs start --source "<KM122+000 BVTC PDF>" --role development --label eval-13-14-no-holdout` |
| run source role | `development` — the KM122 development set, never an independent scoring sample (DEV-SET.md) |
| run source sha256 | `93b1ab862eb2fafa72e4c46598705d50375863c51f890f1420f8353ac016dafc` |
| run source size | 11 939 650 bytes, `PDF` |

The run carries that source as **provenance only**, with role `development`. It is
*not* a designated independent sample: `catalog.sources` is empty below, and the
catalogue list is the engineer's decision recorded by `--designate` — a run.json source
is never promoted into it.

## catalogue — `run/eval/catalog.json`

Command: `kcs eval --run runs/20260921-102727-eval-13-14-no-holdout --catalog`
Result: **`paused`**, exit code **2** (a waiting catalogue is never `ok`).

| Field | Value |
|-------|-------|
| `status` | `accuracy_not_demonstrated` |
| `version` | `accuracy_not_demonstrated-1bab25f2ba37` |
| `sources` | `[]` — no independent sample designated |
| `regions` | `[]` — no scored field seeded, because there is no sample to seed from |
| `matching_rules_version` | `requirements-v1.1-acceptance-contract` |
| `extractor_version` | `0.1.0` |
| `config_version` | `v1.1` |
| `reviewer` | `null` — no lock was run, so nobody reviewed anything |
| `recheck` | `null` — the D-04 recheck never happened, because nothing was filled |
| `gold_sheet` | `null` — no blank answer sheet was written |
| `gold` | `[]` — no answer exists, and none was filled or invented |
| `catalog.json` sha256 | `f9268c12ef747f97705394d10318414e755c3e671bd799a295ad3c012313f834` |
| `catalog.json` size | 575 bytes |

The `version` string is byte-identical to the one plans 13-06 and 13-09 recorded
(`accuracy_not_demonstrated-1bab25f2ba37`), and so is the `catalog.json` sha256. That is
the expected result, not a stale artefact: with no designated source the catalogue
content is the same content-addressed object every time, and the version is derived from
that content. It also confirms that nothing was quietly designated in this run.

### Blocker text (verbatim, as reported by the CLI)

```
unresolved: no independent hold-out sources designated: EVAL-01 stays accuracy_not_demonstrated and is never a measured pass; the engineer designates vector and real-scan documents before scoring (D-01, D-10)
```

This is the same string stored in `catalog.json` `blockers[0]`. It is the D-10
`not_measured`-family label for a catalogue that has nothing to measure on — not a
failure of the mechanism, and not a green zero.

## What was deliberately NOT done

- **No `--designate`.** Nothing was picked for the engineer; no KM122 path, raster twin
  or PNG render was substituted for an independent sample (T-13-14-01).
- **No `--gold-sheet`.** There is no sample to answer from, so a blank workbook would be
  a form with no source behind it. No answer cell exists to fill.
- **No `--lock` and no `--score`.** Lock was not run: locking an empty catalogue would
  manufacture a version nobody answered, and no reviewer string was invented
  (T-13-14-02). Scoring it would be a zero denominator. `gold.json` and `scores.json`
  are both absent from the run tree, which is the mechanical proof that neither ran.
- **No `requirements mark-complete`.** EVAL-01 is not flipped Complete for a waiting
  catalogue (D-10).
- **No source bytes in git.** `runs/` is gitignored; this file quotes sha256 values only,
  never the PDF, a gold workbook or the run tree (T-13-14-03).

## The pytest mechanism check

`PYTHONUTF8=1 uv run python -m pytest tests/test_eval.py::test_catalog_unlocked_accuracy_not_demonstrated -q`
passes. That is the mechanism being exercised, **not** EVAL-01 pass: the requirement is
about an independent hold-out, and this plan has none.

## Status of the requirements this touches

| Requirement | Status after this task | Why |
|-------------|------------------------|-----|
| EVAL-01 | `accuracy_not_demonstrated` | the catalogue has no designated independent hold-out |
| EVAL-02 | `not_measured` | nothing was locked and nothing was scored (Task 3) |

Missing samples block requirement closure. The waiting label is the correct outcome of
this plan, not a blocker to work around (D-01, D-10).
