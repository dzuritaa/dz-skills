---
name: dz-project-readiness
description: Audit whether a repository is understandable and safely operable by another coding agent or developer. Use when assessing onboarding, handoff quality, startup instructions, validation, deployment knowledge, or agent readiness.
---

# Assess project readiness

Perform one evidence-based pass. Do not modify the repository unless the user separately asks for improvements.

Check the areas that apply:

- Purpose, status, ownership, and canonical documentation.
- Repository instructions and boundaries for agents and developers.
- Local startup, environment variables, sample configuration, dependencies, and supported operating system.
- Tests, linting, build, deterministic validation, and manual validation procedures.
- CI and deployment configuration, environments, health checks, monitoring, and rollback.
- Database migrations, backups, Docker volumes, seeds, and destructive reset warnings.
- External services, credentials, certificates, DNS, webhooks, scheduled tasks, and access requirements without exposing secret values.
- Worktree health, generated files, archives, duplicated repositories, and vendor content.
- Current handoff, blockers, known risks, and exact next action.

Run safe read-only checks where practical instead of grading documentation by appearance. Report each important area as ready, partial, missing, not applicable, or not verified, with supporting evidence and the smallest useful improvement.

Do not use an arbitrary aggregate score. Prioritize blockers that could cause data loss, unsafe deployment, inability to start the project, false verification, or repeated rediscovery.

