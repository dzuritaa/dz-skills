---
name: dz-review-change
description: Review code or configuration changes for concrete correctness, regression, security, data, and maintainability problems. Use when the user asks for a code review, diff review, pull-request review, or pre-merge assessment.
---

# Review a change

Remain read-only unless the user explicitly asks to apply fixes or publish review actions.

1. Identify the review boundary: working tree, staged diff, commit range, pull request, or named files.
2. Read repository instructions and the best available specification: user request, issue, plan, audit, handoff, acceptance criteria, or existing behavior.
3. Check scope before quality. Compare the stated intent with the changed files: name unrelated changes that widen the blast radius, and requirements or tests the change leaves missing.
4. Trace changed behavior through callers, data flow, configuration, tests, deployment, and external contracts where relevant.
5. For each candidate finding, search for the same pattern at sibling call sites, entrypoints, and commands outside the diff. Rate severity on the worst sibling and list the others.
6. Report only actionable findings supported by evidence. Rank them by user or operational impact.
7. For each finding, give the location, failure mode, conditions that trigger it, and the smallest credible correction.
8. State what was checked and any important area that could not be validated.

## Evidence and confidence

Quote the file, line, and code that motivates each finding. For generated or framework behavior, quote the model, migration, decorator, schema, or configuration that produces it; a failed grep does not prove absence. A finding without a quotable line is unverified: present it only as a medium-confidence question, never as a defect.

Mark findings that remain plausible but unproven as such. Do not pad the review with low-confidence speculation; mention it only when the possible impact is severe, such as data loss or credential exposure.

Prioritize correctness, data loss, security boundaries, broken contracts, migrations, concurrency, error handling, and missing regression coverage. Do not fill the review with stylistic preferences already handled by formatters or repository conventions.

When changed behavior is documented in a README, runbook, handoff, or user guide that the change did not update, report the stale document as a minor finding.

For new or changed tests, apply the test value card from the `dz-tdd-slice` skill when a test looks redundant or tied to implementation details. For authentication, authorization, input handling, secrets, webhooks, uploads, or tenant boundaries, read [references/security-evidence.md](references/security-evidence.md).

Do not require subagents, a ticket system, a clean worktree, or a particular hosting service. Preserve unrelated user changes. Never approve, request changes, comment on a pull request, or modify an issue without explicit authorization.
