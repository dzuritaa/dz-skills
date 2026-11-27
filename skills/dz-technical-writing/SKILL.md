---
name: dz-technical-writing
description: Create or revise project documentation, runbooks, tutorials, decision records, stakeholder updates, and resumable work handoffs. Use for durable technical or operational writing, or when pausing or transferring unfinished Dzurita project work.
---

# Technical writing

Write for the reader's next action or decision.

For a work transfer or resume summary, read [references/handoff.md](references/handoff.md). Return it in chat when no file was requested; use the established handoff location when a durable file is requested.

1. Identify the audience, document type, language, and canonical destination.
2. Read the system or code sufficiently to verify commands, paths, configuration names, and behavior.
3. Choose the appropriate shape:
   - Tutorial for guided learning.
   - How-to for completing a task.
   - Reference for exact facts and interfaces.
   - Explanation for concepts and tradeoffs.
   - Runbook for an operational response.
   - Decision record for a consequential choice.
4. Lead with purpose, prerequisites, outcome, or decision. Keep instructions sequential where order matters.
5. Use concrete examples from the project, but never include live secrets or personal data.
6. Verify runnable commands and links when practical. Mark unverified or environment-specific steps.
7. Preserve repository terminology, formatting, and existing documentation hierarchy.

Use natural Latin American Spanish or clear English based on the audience. Keep accurate technical terms and define unfamiliar ones once. Avoid filler, marketing language, invented certainty, and excessive headings.
For the final prose pass, apply `dz-humanize` in write mode if available; reference
registers stay neutral.

Before creating a new file, locate existing README files, runbooks, audits, plans, and handoffs. Update the canonical document when that is clearer than creating another source of truth. Do not rewrite unrelated documentation or publish externally without authorization.

