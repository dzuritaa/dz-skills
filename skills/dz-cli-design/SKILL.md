---
name: dz-cli-design
description: Design, implement, or review command-line interfaces intended for reliable use by people and coding agents. Use for project scripts, MCP helpers, migration tools, reports, setup utilities, or automation commands.
---

# Design an agent-friendly CLI

Prefer extending an existing script or using the standard library over adding a CLI framework.

Design for discovery and automation:

- Provide useful `--help`, examples, and clear parameter names.
- Support noninteractive flags for every operation that may run unattended.
- Accept pipeline input when it improves composition.
- Write normal results to stdout and diagnostics to stderr.
- Use stable exit codes and actionable errors that include the failed input and next safe action.
- Offer structured output such as JSON when another program will consume results.
- Make retries idempotent where practical.
- Add `--dry-run` before operations that change data, files, services, tickets, or remote systems.
- Never accept secrets as visible command-line arguments when environment variables, secure prompts, or secret stores are available.
- Resolve Windows paths safely and provide PowerShell examples for this portfolio.

For Excel COM, desktop applications, Citrix, cameras, or other GUI-bound tools, separate the scriptable validation from the manual step and report which part remains interactive.

Test help, one success case, one invalid input, the exit code, and structured output if present. Preserve backward-compatible arguments unless the user authorized a breaking change.

