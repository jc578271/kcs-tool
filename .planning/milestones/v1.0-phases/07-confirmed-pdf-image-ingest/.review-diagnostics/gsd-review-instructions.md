## Review Instructions

**Verify against source — do not review the plan text in isolation.** The plans reference real files, tests, and commits in this repo.
1. Open the referenced files and check each claim against the actual code.
2. For every strength or concern, cite concrete `path/to/file:line` evidence plus the mechanism.
3. When a plan asserts a mechanism works (a guard, a token gate, a test that exercises a path), trace whether it actually does what is claimed — do not take the plan's word for it.
4. If you cannot read the repo (no file access), say so and downgrade that finding to an open question rather than asserting it.

Findings citing `file:line` evidence are weighted far more heavily than impressionistic ones; a review that only restates the plan's own claims has low value.

Note: this phase is already implemented (plans 07-01..07-05 executed; see git log). Review the implemented code against the plans' must_haves, prohibitions, and threat-model mitigations, plus the phase goal.

Analyze each plan and provide:

1. **Summary** — One-paragraph assessment
2. **Strengths** — What's well-designed (bullet points)
3. **Concerns** — Potential issues, gaps, risks (bullet points with severity: HIGH/MEDIUM/LOW)
4. **Suggestions** — Specific improvements (bullet points)
5. **Risk Assessment** — Overall risk level (LOW/MEDIUM/HIGH) with justification

Focus on:
- Missing edge cases or error handling
- Whether confirm/token gates (calibration_token, geometry_token, named reviewer) are actually enforced in code
- Whether unconfirmed pixels/drafts can produce paid m² (they must not)
- Scope creep or over-engineering
- Security considerations (source bytes read-only, Decimal not float, no builtin round)
- Whether the plans actually achieve the phase goals

Output your review in markdown format.
