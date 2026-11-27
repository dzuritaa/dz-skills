# Sources and local adaptation

Reviewed and adapted on 2026-10-29. The entrypoint and workflow references are
rewritten local adaptations, not a copy of an upstream plugin. No upstream hooks,
connectors, registry runtime, or automated publishing machinery is installed.

## Adaptation

Replaces SaaS-first launch assumptions with project-stage and capacity decisions. Uses existing context, separates confirmed facts from budget/target scenarios, and supports proportional pilots and authorized production.

## Pinned sources

### coreyhaines31/marketingskills

- Revision: `0cd9b3a0ef4c411a1d690419ce843f2a1da32cce`.
- License: MIT; full upstream text: [corey.txt](licenses/corey.txt).
- [skills/launch/SKILL.md](https://github.com/coreyhaines31/marketingskills/blob/0cd9b3a0ef4c411a1d690419ce843f2a1da32cce/skills/launch/SKILL.md).

### anthropics/knowledge-work-plugins

- Revision: `2574e29377c7173d0cecffef29a6ecbd7f8ccb5d`.
- License: Apache-2.0; full upstream text: [anthropic.txt](licenses/anthropic.txt).
- [marketing/skills/campaign-plan/SKILL.md](https://github.com/anthropics/knowledge-work-plugins/blob/2574e29377c7173d0cecffef29a6ecbd7f8ccb5d/marketing/skills/campaign-plan/SKILL.md).

Project documents supply brand and product facts at runtime and remain authoritative
in their own repositories. Review changing platform rules at the time of use.
Keep these source and license notices with redistributed adaptations. Validate
behavior before updating upstream methods; a new release is not automatically better.
