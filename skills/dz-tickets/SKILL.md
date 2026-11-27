---
name: dz-tickets
description: Break an approved specification or plan into small vertical implementation tickets with dependencies and verifiable completion criteria. Use when the user asks to create a backlog, issues, tasks, or execution slices.
---

# Create implementation tickets

Start from an approved specification, decision record, or clearly bounded request. If key product decisions remain unresolved, identify them instead of hiding them inside engineering tickets.

For each ticket:

- Describe one independently reviewable user, operator, or system outcome.
- State the relevant context without copying the entire specification.
- Define scope and explicit exclusions.
- Include acceptance evidence and the smallest relevant regression check.
- Identify blocking dependencies, data or deployment sequencing, and rollback needs.
- Call out manual, hardware, provider, or stakeholder steps.

Prefer vertical slices that connect behavior through the necessary layers. Avoid tickets that only create speculative abstractions, generic infrastructure, or future flexibility without delivering an outcome.

Return a local Markdown backlog by default. Creating or updating GitHub issues, Jira tickets, milestones, labels, or assignments is an external mutation and requires explicit authorization. Before publishing, show the proposed ticket set and preserve existing tracker conventions.

