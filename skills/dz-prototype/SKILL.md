---
name: dz-prototype
description: Build the cheapest disposable prototype that answers a specific product, UX, game, video, automation, or technical feasibility question. Use when the user asks to prototype, explore variants, test an interaction, or reduce uncertainty before production work.
---

# Prototype a decision

Define the question before choosing the medium.

1. State the decision, target audience, assumptions, and observable learning criterion.
2. Choose the cheapest medium that can answer it: sketch or static HTML, existing React/Vite app, isolated Godot scene, short Remotion composition, command-line spike, or manual harness.
3. Reuse the project's installed stack and design language. Do not add production architecture, persistence, authentication, analytics, deployment, or abstractions unless the experiment requires them.
4. Keep the prototype isolated in the operating system temporary directory or an explicitly named project prototype location.
5. Run the smallest check that demonstrates the intended interaction or behavior.
6. Record what was learned, what remains unknown, and whether to discard, revise, or promote the prototype.

Label fake data, simulated integrations, and visual shortcuts. Do not connect a throwaway prototype to production credentials or data. A prototype is not production-ready evidence.

For hardware-dependent work, leave calibration controls that reflect real devices. For UI and games, prioritize the user-observable interaction over component completeness. For business concepts, prototype the decision surface rather than building a complete application.

