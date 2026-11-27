---
name: dz-tdd-slice
description: Implement a small behavior change through a red-green-refactor loop using the cheapest existing test seam. Use when the user asks for TDD or when a code change benefits from an executable regression test.
---

# Implement one TDD slice

Use the project's existing test framework and public behavior boundary.

1. Define one user-observable behavior and choose the cheapest stable seam that can prove it.
2. Fill the test value card below. If an existing test or table already covers the behavior, extend it instead of adding a near-duplicate.
3. Write the smallest test that fails for the intended reason. Run it and preserve the red evidence. A failure from an import, fixture, or missing service is a broken test, not red evidence.
4. Implement the minimum production change that makes the test pass.
5. Run the focused test, then the relevant surrounding suite.
6. Refactor only duplication or confusion introduced or exposed by this slice while keeping tests green.
7. Report the behavior, test seam, value card, red result, green result, and remaining gap.

## Test value card

Write one line before adding a test:

`Value: protects=<behavior or contract>; fails_when=<credible regression>; why_new=<why existing coverage misses it>; seam=<none or the hook added>; no_claim=<what passing does not prove>`

Example: `Value: protects=waitlist rejects a duplicate email; fails_when=the uniqueness check is removed; why_new=tests cover only the happy path; seam=none; no_claim=Resend delivery (mocked email backend)`.

Drop or rewrite the test when it cannot name a credible regression, when it would break under a behavior-preserving refactor (unless exact output is the contract), or when it needs an export, flag, or wrapper that no production caller uses. Test at the real boundary instead.

Prefer HTTP endpoints, public functions, UI behavior, CLI output, or game-state transitions over private implementation details. Do not introduce interfaces, dependency injection, mocks, or a new test framework solely to satisfy the ritual.

For React, Django, .NET, Next.js, and deterministic game logic, use existing test commands and conventions. For Godot visuals, MediaPipe/camera behavior, Excel COM, Citrix, or physical hardware, use a deterministic extracted seam when one naturally exists; otherwise create a repeatable manual harness and say why strict automated TDD is not appropriate.

Preserve unrelated user changes and never weaken a valid test to obtain green.
