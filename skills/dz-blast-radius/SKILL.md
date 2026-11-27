---
name: dz-blast-radius
description: Assess the real downstream impact and rollback needs of a proposed code, schema, infrastructure, data, integration, or operational change. Use before consequential migrations, removals, renames, deployments, resets, or contract changes.
---

# Assess blast radius

Remain read-only unless the user separately authorizes implementation.

1. State the proposed change, affected environment, irreversible effects, and failure boundary.
2. Find direct references, then trace runtime and operational consumers beyond text search.
3. Inspect applicable contracts: APIs, database schemas and migrations, Docker volumes, environment variables, webhooks, scheduled tasks, queues, files, certificates, DNS, email, payments, identity providers, and deployment configuration.
4. Identify affected users, services, data, historical records, development environments, and external teams.
5. Determine compatibility, sequencing, monitoring, backup, rollback, and recovery requirements.
6. Prove at least one important safety fact with evidence beyond grep, such as a database query, dependency graph, runtime request, dry-run, schema inspection, container inventory, or provider configuration check.
7. Return a recommendation: proceed, proceed with controls, split the change, or stop pending evidence.

For database-backed projects, distinguish source files from named volumes and real records. For tools tied to a corporate directory, account for certificates, DNS, scheduled tasks, and downstream consumers such as VDI or Citrix. For hosted web products, include hosted services, email, webhooks, commerce, storage, and authentication integrations.

Never reset a volume, run a migration, rotate credentials, change DNS, deploy, or modify external consumers during the assessment.

