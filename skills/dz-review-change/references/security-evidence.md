# Security findings: evidence rubric

Use this when a change touches authentication, authorization, input handling, secrets, webhooks, uploads, jobs, agent tools, or tenant and role boundaries.

## Report a supported finding only when all four hold

1. An attacker or untrusted input controls an entrypoint: route, form, webhook, upload, message, file, prompt, or CLI argument.
2. The data crosses a security boundary: role, tenant, account, filesystem, shell, database, network, or secret store.
3. The impact is concrete inside this project: data exposed or changed, privilege gained, money moved, or service lost.
4. You checked the protective controls along the path (middleware, decorators, validators, ORM scoping, CSRF, framework defaults) and they do not stop it.

Missing one of these makes it a candidate: report it as a question with the missing link named, not as a vulnerability.

## Keep three judgments separate

- **Severity:** realistic impact and attacker prerequisites in this application. A pattern name or CVSS score alone does not set it.
- **Confidence:** how strongly the evidence supports this exact claim, including counterevidence considered.
- **Evidence state:** `candidate` (hypothesis), `static` (traced in code), or `reproduced` (observed in a running local or test environment). Code tracing can support a finding; it cannot prove that a running service is exploitable or that a fix works.

## Habits

- An unguessable identifier is not authorization. Check ownership on every object lookup.
- After supporting one finding, search the same pattern at every other ingress and rate on the worst sibling.
- Do not dismiss development dependencies, denial of service, historical secrets in Git, or prompt injection through agent tools by category. Decide by attacker control and impact.
- Never test exploits against production, third-party services, or real accounts. Reproduce only locally or in an environment the user authorized.
- Report secret exposure by location and type; never print the secret value.
