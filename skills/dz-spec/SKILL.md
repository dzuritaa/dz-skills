---
name: dz-spec
description: Turn an agreed idea or project request into a concise implementable specification with acceptance criteria, risks, and validation. Use after major product and architecture decisions are sufficiently resolved.
---

# Write an implementable specification

Read existing plans, research, audits, code, and decisions. Resolve consequential contradictions instead of silently choosing one source.

Include only sections that change implementation or acceptance:

- Objective and user or operator outcome.
- Current context and problem evidence.
- Functional requirements and important quality constraints.
- Explicit non-goals.
- User-visible states, error behavior, and edge cases.
- Data, API, integration, migration, deployment, security, and privacy impact where applicable.
- What works today and must not change: behavior, files, data, or integrations the implementer should leave alone.
- Rollback: how to undo the change, and the point after which undoing it loses data or needs a migration.
- Testable acceptance criteria and validation method.
- Dependencies, open questions, and decision owner.

Keep the specification proportional to the change. A small feature does not need a product requirements document. Separate requirements from suggested implementation so engineers can choose a simpler valid approach.

For visual, game, video, or hardware work, describe observable behavior and evidence rather than pretending every outcome is an automated assertion. For live systems, identify backward compatibility, data preservation, monitoring, and recovery.

Update the canonical project document when appropriate. Do not create tracker items, publish externally, or imply stakeholder approval without explicit authorization.

