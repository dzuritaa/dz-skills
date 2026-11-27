---
name: dz-diagnose
description: Diagnose reproducible software, automation, container, deployment, browser, game, COM, or hardware-integrated failures before proposing a fix. Use when a Dzurita project is broken, flaky, failing, or behaving unexpectedly.
---

# Diagnose a failure

Produce an evidence-backed root cause. Diagnosis alone does not authorize a fix.

1. Define the observed behavior, expected behavior, affected environment, and last known good state.
2. Establish the smallest safe reproduction. Preserve the original error and capture only non-sensitive evidence.
3. Form a short list of falsifiable hypotheses ranked by likelihood and impact.
4. Run the cheapest discriminating check for the leading hypothesis. Change one relevant variable at a time.
5. Trace the failing path through callers, configuration, data boundaries, runtime dependencies, and external services as needed.
6. State the root cause only when evidence distinguishes it from plausible alternatives. Otherwise report the remaining uncertainty and next discriminating check.
7. If the user also requested a fix, make the narrow root-cause change, add the smallest regression check, rerun the reproduction, and remove temporary instrumentation.

Adapt the loop to the environment:

- Windows and PowerShell: preserve exit codes, stderr, service state, execution policy, and resolved paths.
- Docker and databases: inspect compose configuration, health, logs, networks, migrations, and named volumes without resetting data.
- Railway or hosted services: distinguish local, build, deploy, DNS, certificate, and runtime failures.
- Excel COM, Citrix, MediaPipe, Godot, or physical devices: use a repeatable manual harness when automated testing cannot observe the behavior.

Never expose cookies, tokens, passwords, certificates, connection strings, personal records, or corporate directory data in logs or reports.

