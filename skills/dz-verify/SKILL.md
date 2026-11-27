---
name: dz-verify
description: Verify a concrete technical or product claim with a baseline, treatment, observable evidence, and an explicit verdict. Use when the user asks to prove that a fix, migration, feature, performance change, or setup actually works.
---

# Verify a claim

Turn the claim into a falsifiable statement before running checks.

1. State the claim, environment, observable signal, and pass threshold.
2. Capture a baseline when comparison is meaningful.
3. Apply or identify the treatment being evaluated.
4. Collect the smallest reliable evidence that can distinguish success from failure.
5. Check important negative or regression behavior, not only the happy path.
6. Return exactly one verdict: `VERIFIED`, `NOT VERIFIED`, or `INCONCLUSIVE`.
7. Cite commands, tests, screenshots, logs, or artifacts needed to reproduce the verdict. State limitations.

Use project-native checks first. Evidence may include tests, HTTP responses, build output, container health, database queries, rendered frames, browser interaction, or a documented manual procedure. A command returning zero is not sufficient if it does not observe the claim.

Keep temporary evidence outside source control, preferably under the operating system temporary directory. If evidence must remain in the repository, use an existing ignored artifacts directory or ask before creating one. Redact secrets, personal information, corporate records, cookies, and connection strings.

Do not claim production verification from local evidence. Distinguish build success, deployment success, service health, and end-user behavior.

