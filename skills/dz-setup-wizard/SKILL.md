---
name: dz-setup-wizard
description: Create or run a safe, resumable setup workflow for local development, hosted services, credentials, DNS, certificates, containers, or third-party integrations. Use when a Dzurita project needs guided configuration or onboarding.
---

# Build or run a setup wizard

Treat setup as a sequence of observable, retryable steps.

1. Detect what is already installed or configured before asking the user to repeat work.
2. Separate automatable steps from manual-only steps and explain why each manual action is required.
3. Use the active host's native shell: PowerShell on Windows and the available shell on Linux. Use project-native tools for Docker, Railway, Supabase, Resend, Turnstile, payment providers, Google APIs, DNS, certificates, and similar services.
4. Identify the target environment and the actions already authorized in the session. Show a concrete action summary or dry-run before consequential changes, then carry out the authorized sequence without asking for the same permission again.
5. Ask only for missing access, a decision that materially changes the setup, or authorization for an action outside the agreed scope. Complete independent preparation first. Stop before a newly discovered destructive action such as deleting a database or replacing populated storage; ordinary setup approval does not authorize it.
6. When the host provides a private secret-input tool, use it and pass its secret reference directly to the consuming tool. Otherwise use a hidden prompt or provider secret store; persist secrets only in approved, ignored configuration. Never request secrets in chat or echo, log, or commit them.
7. Verify each completed step and save only non-sensitive progress so the wizard can resume safely.
8. End with a health check, remaining manual work, and rollback or cleanup instructions.

Do not assume successful login, DNS propagation, certificate issuance, email delivery, payment configuration, or deployment merely because a command succeeded. Do not reset Docker volumes, databases, or existing configuration as a setup shortcut.

If a step fails, inspect the error and current state before retrying. Reuse successfully created resources. Stop repeated failures when access, a provider outage, or a user decision is required; report the exact blocker and resume step instead of looping or restarting the whole setup.
